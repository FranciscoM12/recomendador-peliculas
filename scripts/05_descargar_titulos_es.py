"""Descargar de TMDB los títulos en castellano de las películas que usa la demo.

Las películas son las 16.000 con más notas de todo MovieLens (50 notas o más): las 4.000
del modelo y las demás, para que la demo diga "fuera del modelo" y no "sin reconocer".
Para cada una baja los títulos en español y los alternativos de todos los países de habla
hispana (Netflix Argentina usa títulos que TMDB a veces guarda como de México, de otro
país latinoamericano o como alternativos), más el título original, y escribe
data/raw/tmdb_titulos/titulos_es.csv (movieId, tmdbId, titulo, origen). Con esos títulos
la demo reconoce el historial de Netflix, que viene en castellano ("El origen" = Inception).
Esa carpeta no se sube a GitHub. Necesita TMDB_API_KEY en .env.

Se puede cortar con Ctrl+C y volver a correr: sigue desde donde quedó.
  python scripts/05_descargar_titulos_es.py
  python scripts/05_descargar_titulos_es.py --limite 20    # prueba rápida
"""
import argparse
import importlib
import json
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[1]
ML = ROOT / "data" / "raw" / "movielens"
OUT_DIR = ROOT / "data" / "raw" / "tmdb_titulos"
AVANCE = OUT_DIR / "avance_v2.jsonl"      # v2: todos los países de habla hispana
OUT = OUT_DIR / "titulos_es.csv"
API = "https://api.themoviedb.org/3"
HILOS = 16
N_ITEMS = 16000
# Si un título se repite, queda el primer origen: lo más parecido a Netflix Argentina va primero.
ORIGENES = ["es-AR", "alt-AR", "es-MX", "alt-MX", "es-latam", "alt-latam", "es-ES", "alt-ES", "original"]
LATAM = {"CO", "CL", "PE", "VE", "UY", "EC", "BO", "PY", "CR", "GT", "HN", "NI", "PA", "SV", "DO", "PR", "CU", "US"}  # US: español de EE. UU.


def _origen(tipo, pais):
    """'es' o 'alt' según venga de translations o de alternative_titles; país AR, MX, ES o el resto de Latinoamérica."""
    if pais in ("AR", "MX", "ES"):
        return f"{tipo}-{pais}"
    return f"{tipo}-latam" if pais in LATAM else None

leer_clave = importlib.import_module("03_descargar_sinopsis").leer_clave


def titulos_de(datos):
    """Pares (título, origen) de una respuesta de TMDB, sin repetir el mismo texto."""
    por_origen = {o: [] for o in ORIGENES}
    for t in datos.get("translations", {}).get("translations", []):
        origen = _origen("es", t.get("iso_3166_1")) if t.get("iso_639_1") == "es" else None
        if origen:
            por_origen[origen].append((t.get("data") or {}).get("title") or "")
    for t in datos.get("alternative_titles", {}).get("titles", []):
        pais = t.get("iso_3166_1")
        origen = None if pais == "US" else _origen("alt", pais)     # los alternativos de EE. UU. están en inglés
        if origen:
            por_origen[origen].append(t.get("title") or "")
    por_origen["original"].append(datos.get("original_title") or "")
    vistos, out = set(), []
    for origen in ORIGENES:
        for titulo in por_origen[origen]:
            titulo = titulo.strip()
            if titulo and titulo not in vistos:
                vistos.add(titulo)
                out.append((titulo, origen))
    return out


def bajar(tmdb_id, clave):
    # Los errores no muestran la URL porque incluye la clave.
    for intento in range(6):
        try:
            r = requests.get(f"{API}/movie/{tmdb_id}", timeout=30, params={
                "api_key": clave, "language": "en-US", "append_to_response": "translations,alternative_titles"})
        except requests.RequestException:
            time.sleep(2 ** intento)
            continue
        if r.status_code == 401:
            raise SystemExit("TMDB rechazó la clave (401). Revisá TMDB_API_KEY en .env.")
        if r.status_code == 404:  # la película ya no existe en TMDB
            return {"tmdbId": tmdb_id, "titulos": []}
        if r.status_code == 429 or r.status_code >= 500:
            espera = r.headers.get("Retry-After", "")
            time.sleep(int(espera) if espera.isdigit() else 2 ** intento)
            continue
        if r.status_code != 200:
            raise RuntimeError(f"TMDB respondió {r.status_code}")
        return {"tmdbId": tmdb_id, "titulos": titulos_de(r.json())}
    raise RuntimeError("sin respuesta después de 6 intentos")


def peliculas():
    """Las 16.000 con más notas de todo MovieLens, con su tmdbId."""
    items = pd.read_csv(ML / "ratings.csv", usecols=["movieId"])["movieId"].value_counts().index[:N_ITEMS]
    links = pd.read_csv(ML / "links.csv").dropna(subset=["tmdbId"])
    tabla = links[links["movieId"].isin(items)][["movieId", "tmdbId"]].astype(int)
    print(f"MovieLens: {N_ITEMS:,} películas, {len(tabla):,} con tmdbId")
    return tabla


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
    parser = argparse.ArgumentParser(description="Descargar títulos en castellano de TMDB")
    parser.add_argument("--limite", type=int, help="bajar solo las primeras N películas")
    args = parser.parse_args()

    tabla = peliculas().head(args.limite)
    clave = leer_clave()
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    hechas = leer_avance()
    pendientes = [i for i in tabla["tmdbId"].tolist() if i not in hechas]
    print(f"{len(tabla):,} películas; faltan {len(pendientes):,}")

    errores = 0
    pool = ThreadPoolExecutor(HILOS)
    with open(AVANCE, "a", encoding="utf-8") as f:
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
                if n % 500 == 0:
                    print(f"  {n:,} de {len(pendientes):,}", flush=True)
        except KeyboardInterrupt:
            raise SystemExit("\nCortado. Volvé a correr el script para seguir desde acá.")
        finally:
            pool.shutdown(wait=True, cancel_futures=True)

    filas = [(m, t, titulo, origen) for m, t in tabla.itertuples(index=False) if t in hechas
             for titulo, origen in hechas[t]["titulos"]]
    out = pd.DataFrame(filas, columns=["movieId", "tmdbId", "titulo", "origen"])
    out.to_csv(OUT, index=False)
    con_es = out[out["origen"] != "original"]["movieId"].nunique()
    print(f"\n{len(out):,} títulos de {out['movieId'].nunique():,} películas → {OUT.relative_to(ROOT)}")
    print(f"  con al menos un título en castellano: {con_es:,} de {len(tabla):,} ({con_es / max(len(tabla), 1):.1%})")
    if errores:
        print(f"  {errores:,} fallaron: volvé a correr el script para reintentarlas")


if __name__ == "__main__":
    main()
