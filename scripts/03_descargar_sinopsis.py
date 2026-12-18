"""Descargar de TMDB la sinopsis de cada película del catálogo de Netflix AR.

Usa las películas de data/raw/tmdb/netflix_ar_movies.csv y escribe
data/raw/tmdb_sinopsis/sinopsis.csv (tmdbId, title, overview_en, overview_es).
Esa carpeta no se sube a GitHub. Necesita TMDB_API_KEY en .env.

Con --movielens baja en cambio las 4.000 películas más calificadas de MovieLens antes de
cada corte (2021, 2022 y 2023; solo se miran notas anteriores al corte) y escribe
data/raw/tmdb_sinopsis/sinopsis_movielens.csv (movieId, tmdbId, title, overview_en, overview_es).
Las dos formas comparten avance.jsonl, así que no se baja dos veces la misma película.

Se puede cortar con Ctrl+C y volver a correr: sigue desde donde quedó.
  python scripts/03_descargar_sinopsis.py
  python scripts/03_descargar_sinopsis.py --movielens
  python scripts/03_descargar_sinopsis.py --limite 20    # prueba rápida
"""
import argparse
import json
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[1]
CATALOGO = ROOT / "data" / "raw" / "tmdb" / "netflix_ar_movies.csv"
OUT_DIR = ROOT / "data" / "raw" / "tmdb_sinopsis"
AVANCE = OUT_DIR / "avance.jsonl"
OUT = OUT_DIR / "sinopsis.csv"
API = "https://api.themoviedb.org/3"
HILOS = 8


def leer_clave():
    env = ROOT / ".env"
    if env.exists():
        for linea in env.read_text(encoding="utf-8").splitlines():
            if linea.strip().startswith("TMDB_API_KEY="):
                clave = linea.split("=", 1)[1].strip().strip("\"'")
                if clave:
                    return clave
    raise SystemExit("Falta TMDB_API_KEY: copiá .env.example como .env y completá la clave.")


def elegir_sinopsis(datos):
    """Sinopsis en inglés (o en el idioma que haya) y en español (latino si existe)."""
    por_idioma = {}
    for t in datos.get("translations", {}).get("translations", []):
        texto = (t["data"].get("overview") or "").strip()
        if texto:
            por_idioma.setdefault(t["iso_639_1"], {})[t["iso_3166_1"]] = texto
    es = por_idioma.get("es", {})
    en = por_idioma.get("en", {})
    return {
        "overview_en": (datos.get("overview") or "").strip() or next(iter(en.values()), ""),
        "overview_es": es.get("AR") or es.get("MX") or next(iter(es.values()), ""),
    }


def bajar(tmdb_id, clave):
    # Los errores no muestran la URL porque incluye la clave.
    for intento in range(6):
        try:
            r = requests.get(f"{API}/movie/{tmdb_id}", timeout=30, params={
                "api_key": clave, "language": "en-US", "append_to_response": "translations"})
        except requests.RequestException:
            time.sleep(2 ** intento)
            continue
        if r.status_code == 401:
            raise SystemExit("TMDB rechazó la clave (401). Revisá TMDB_API_KEY en .env.")
        if r.status_code == 404:  # la película ya no existe en TMDB
            return {"tmdbId": tmdb_id, "overview_en": "", "overview_es": ""}
        if r.status_code == 429 or r.status_code >= 500:
            espera = r.headers.get("Retry-After", "")
            time.sleep(int(espera) if espera.isdigit() else 2 ** intento)
            continue
        if r.status_code != 200:
            raise RuntimeError(f"TMDB respondió {r.status_code}")
        return {"tmdbId": tmdb_id, **elegir_sinopsis(r.json())}
    raise RuntimeError("sin respuesta después de 6 intentos")


def peliculas_movielens():
    """Unión de las 4.000 más calificadas antes de cada corte, con su tmdbId."""
    ml = ROOT / "data" / "raw" / "movielens"
    r = pd.read_csv(ml / "ratings.csv", usecols=["movieId", "timestamp"])
    elegidas = set()
    for anio in (2021, 2022, 2023):
        corte = pd.Timestamp(f"{anio}-01-01").timestamp()
        elegidas |= set(r.loc[r["timestamp"] < corte, "movieId"].value_counts().index[:4000])
    links = pd.read_csv(ml / "links.csv").dropna(subset=["tmdbId"])
    titulos = pd.read_csv(ml / "movies.csv")[["movieId", "title"]]
    tabla = links[links["movieId"].isin(elegidas)].merge(titulos, on="movieId")
    tabla["tmdbId"] = tabla["tmdbId"].astype(int)
    print(f"MovieLens: {len(elegidas):,} películas, {len(tabla):,} con tmdbId")
    return tabla[["movieId", "tmdbId", "title"]]


def leer_avance():
    filas = {}
    if AVANCE.exists():
        for linea in AVANCE.read_text(encoding="utf-8").splitlines():
            try:
                fila = json.loads(linea)
            except json.JSONDecodeError:  # línea a medio escribir por un corte
                continue
            filas[fila["tmdbId"]] = fila
    return filas


def main():
    parser = argparse.ArgumentParser(description="Descargar sinopsis de TMDB")
    parser.add_argument("--limite", type=int, help="bajar solo las primeras N películas")
    parser.add_argument("--movielens", action="store_true",
                        help="las 4.000 más calificadas de MovieLens en vez del catálogo")
    args = parser.parse_args()

    if args.movielens:
        catalogo = peliculas_movielens().head(args.limite)
        out = OUT_DIR / "sinopsis_movielens.csv"
    else:
        catalogo, out = pd.read_csv(CATALOGO).head(args.limite), OUT
    clave = leer_clave()
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    hechas = leer_avance()
    pendientes = [i for i in catalogo.tmdbId.tolist() if i not in hechas]
    print(f"{len(catalogo):,} películas; faltan {len(pendientes):,}")

    errores = 0
    pool = ThreadPoolExecutor(HILOS)
    with open(AVANCE, "a", encoding="utf-8") as f:
        # Si la corrida anterior se cortó a mitad de una línea, empezar en una nueva.
        if AVANCE.stat().st_size and not AVANCE.read_bytes().endswith(b"\n"):
            f.write("\n")
        tareas = {pool.submit(bajar, i, clave): i for i in pendientes}
        try:
            for n, tarea in enumerate(as_completed(tareas), 1):
                try:
                    fila = tarea.result()
                except RuntimeError as e:
                    errores += 1
                    print(f"  {tareas[tarea]}: {e}")
                    continue
                f.write(json.dumps(fila, ensure_ascii=False) + "\n")
                f.flush()
                hechas[fila["tmdbId"]] = fila
                if n % 250 == 0:
                    print(f"  {n:,} de {len(pendientes):,}")
        except KeyboardInterrupt:
            raise SystemExit("\nCortado. Volvé a correr el script para seguir desde acá.")
        finally:
            pool.shutdown(wait=True, cancel_futures=True)

    columnas = ["tmdbId", "overview_en", "overview_es"]
    claves = [c for c in ("movieId", "tmdbId", "title") if c in catalogo]
    tabla = catalogo[claves].merge(
        pd.DataFrame(list(hechas.values()), columns=columnas), on="tmdbId")
    tabla.to_csv(out, index=False)

    print(f"\n{len(tabla):,} películas → {out.relative_to(ROOT)}")
    for col in columnas[1:]:
        con_texto = tabla[tabla[col] != ""]
        palabras = con_texto[col].str.split().str.len().median() if len(con_texto) else 0
        print(f"  {col}: {len(con_texto):,} con texto ({len(con_texto) / max(len(tabla), 1):.1%}), "
              f"mediana {palabras:.0f} palabras")
    if errores:
        print(f"  {errores:,} fallaron: volvé a correr el script para reintentarlas")


if __name__ == "__main__":
    main()
