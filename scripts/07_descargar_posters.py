"""Descargar de TMDB los pósters de las 4.000 películas del modelo de la demo.

Para cada película pide a TMDB su póster (el de Latinoamérica si hay, si no el original)
y lo guarda en data/demo/posters/<movieId>.jpg, de 342 píxeles de ancho (unos 50 KB; 200 MB en total).
Esa carpeta no se sube a git. Necesita TMDB_API_KEY en .env y haber corrido antes
06_preparar_demo.py. TMDB autorizó usar sus pósters en la demo (18/12/2026).

Se puede cortar con Ctrl+C y volver a correr: saltea los que ya están.
  python scripts/07_descargar_posters.py
  python scripts/07_descargar_posters.py --limite 20    # prueba rápida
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
DEMO = ROOT / "data" / "demo"
OUT = DEMO / "posters"
SIN_POSTER = OUT / "sin_poster.json"
API = "https://api.themoviedb.org/3"
IMG = "https://image.tmdb.org/t/p/w342"
HILOS = 16

leer_clave = importlib.import_module("03_descargar_sinopsis").leer_clave


def _get(url, params=None):
    # Los errores no muestran la URL porque incluye la clave.
    for intento in range(6):
        try:
            r = requests.get(url, params=params, timeout=30)
        except requests.RequestException:
            time.sleep(2 ** intento)
            continue
        if r.status_code == 401:
            raise SystemExit("TMDB rechazó la clave (401). Revisá TMDB_API_KEY en .env.")
        if r.status_code == 404:
            return None
        if r.status_code == 429 or r.status_code >= 500:
            espera = r.headers.get("Retry-After", "")
            time.sleep(int(espera) if espera.isdigit() else 2 ** intento)
            continue
        if r.status_code != 200:
            raise RuntimeError(f"TMDB respondió {r.status_code}")
        return r
    raise RuntimeError("sin respuesta después de 6 intentos")


def bajar(movie_id, tmdb_id, clave):
    """True si guardó el póster, False si TMDB no tiene."""
    r = _get(f"{API}/movie/{tmdb_id}", {"api_key": clave, "language": "es-MX"})
    ruta = r.json().get("poster_path") if r is not None else None
    if not ruta:                                   # sin póster latino: el de cualquier idioma
        r = _get(f"{API}/movie/{tmdb_id}", {"api_key": clave})
        ruta = r.json().get("poster_path") if r is not None else None
    if not ruta:
        return False
    img = _get(IMG + ruta)
    if img is None:
        return False
    destino = OUT / f"{movie_id}.jpg"
    tmp = destino.with_suffix(".tmp")
    tmp.write_bytes(img.content)
    tmp.replace(destino)                           # un corte no deja un jpg a medias
    return True


def main():
    parser = argparse.ArgumentParser(description="Descargar pósters de TMDB para la demo")
    parser.add_argument("--limite", type=int, help="bajar solo las primeras N películas")
    args = parser.parse_args()
    if not (DEMO / "peliculas.csv").exists():
        raise SystemExit("Falta data/demo/: corré antes scripts/06_preparar_demo.py.")

    items = pd.read_csv(DEMO / "peliculas.csv", usecols=["movieId"])["movieId"].head(args.limite)
    links = pd.read_csv(ROOT / "data/raw/movielens/links.csv").dropna(subset=["tmdbId"])
    tmdb = links.set_index("movieId")["tmdbId"].astype(int)
    OUT.mkdir(parents=True, exist_ok=True)
    sin = set(json.loads(SIN_POSTER.read_text())) if SIN_POSTER.exists() else set()
    pendientes = [m for m in items if m in tmdb.index and m not in sin and not (OUT / f"{m}.jpg").exists()]
    sin |= {int(m) for m in items if m not in tmdb.index}
    clave = leer_clave()
    print(f"{len(items):,} películas; faltan {len(pendientes):,}")

    errores = 0
    with ThreadPoolExecutor(HILOS) as pool:
        tareas = {pool.submit(bajar, m, tmdb[m], clave): m for m in pendientes}
        try:
            for n, tarea in enumerate(as_completed(tareas), 1):
                try:
                    if not tarea.result():
                        sin.add(int(tareas[tarea]))
                except RuntimeError as e:
                    errores += 1
                    print(f"  {tareas[tarea]}: {e}")
                if n % 500 == 0:
                    print(f"  {n:,} de {len(pendientes):,}", flush=True)
        except KeyboardInterrupt:
            pool.shutdown(wait=False, cancel_futures=True)
            SIN_POSTER.write_text(json.dumps(sorted(sin)))
            raise SystemExit("\nCortado. Volvé a correr el script para seguir desde acá.")
    SIN_POSTER.write_text(json.dumps(sorted(sin)))

    hay = sum((OUT / f"{m}.jpg").exists() for m in items)
    peso = sum(p.stat().st_size for p in OUT.glob("*.jpg")) / 1e6
    print(f"\nCon póster: {hay:,} de {len(items):,} ({peso:.0f} MB) → {OUT.relative_to(ROOT)}")
    print(f"  TMDB no tiene póster de {len(sin):,}")
    if errores:
        print(f"  {errores:,} fallaron: volvé a correr el script para reintentarlas")


if __name__ == "__main__":
    main()
