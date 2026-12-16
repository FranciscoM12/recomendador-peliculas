"""Paso 1: descargar todos los datos crudos a data/raw/.

Fuentes:
  1. MovieLens 32M       — ratings por usuario (GroupLens)
  2. IMDb                — títulos, directores/guionistas, rating (datasets.imdbws.com)
  3. Netflix Top 10      — ranking semanal por país y global (netflix.com/tudum/top10)
  4. TMDB                — películas disponibles hoy en Netflix Argentina (necesita .env)

Si un archivo ya existe no se vuelve a bajar. Correr desde la raíz del proyecto:
  python scripts/01_descargar_datos.py
"""
import time
import zipfile
from datetime import date
from pathlib import Path
import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
BROWSER_UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
              "(KHTML, like Gecko) Chrome/131.0 Safari/537.36")


def download(url, dest, headers=None):
    if dest.exists():
        print(f"  ya existe: {dest.relative_to(ROOT)}")
        return
    dest.parent.mkdir(parents=True, exist_ok=True)
    print(f"  bajando {url}")
    with requests.get(url, stream=True, timeout=60, headers=headers or {}) as r:
        r.raise_for_status()
        tmp = dest.with_suffix(dest.suffix + ".part")
        with open(tmp, "wb") as f:
            for chunk in r.iter_content(1 << 20):
                f.write(chunk)
        tmp.rename(dest)


# 1. MovieLens 32M
print("1. MovieLens 32M")
ml_dir = RAW / "movielens"
if not (ml_dir / "ratings.csv").exists():
    zip_path = RAW / "ml-32m.zip"
    download("https://files.grouplens.org/datasets/movielens/ml-32m.zip", zip_path)
    with zipfile.ZipFile(zip_path) as z:
        for name in z.namelist():
            if not name.endswith("/"):
                (ml_dir / Path(name).name).parent.mkdir(parents=True, exist_ok=True)
                (ml_dir / Path(name).name).write_bytes(z.read(name))
    zip_path.unlink()
else:
    print("  ya existe: data/raw/movielens/")

# 2. IMDb
print("2. IMDb")
for f in ["title.basics", "title.crew", "title.ratings"]:
    download(f"https://datasets.imdbws.com/{f}.tsv.gz", RAW / "imdb" / f"{f}.tsv.gz")

# 3. Netflix Top 10 (el sitio rechaza pedidos sin User-Agent de navegador)
print("3. Netflix Top 10")
for f in ["all-weeks-countries", "all-weeks-global"]:
    download(f"https://www.netflix.com/tudum/top10/data/{f}.tsv",
             RAW / "netflix_top10" / f"{f}.tsv", headers={"User-Agent": BROWSER_UA})

# 4. TMDB: catálogo de películas de Netflix Argentina
print("4. TMDB — catálogo Netflix AR")
out = RAW / "tmdb" / "netflix_ar_movies.csv"
if out.exists():
    print(f"  ya existe: {out.relative_to(ROOT)}")
else:
    env = {}
    for line in (ROOT / ".env").read_text(encoding="utf-8").splitlines():
        if "=" in line and not line.strip().startswith("#"):
            k, v = line.split("=", 1)
            env[k.strip()] = v.strip()
    key = env.get("TMDB_API_KEY")
    if not key:
        raise SystemExit("Falta TMDB_API_KEY en .env")

    def get(path, **params):
        for _ in range(5):
            r = requests.get(f"https://api.themoviedb.org/3{path}", timeout=30,
                             params={"api_key": key, **params})
            if r.status_code == 429:
                time.sleep(int(r.headers.get("Retry-After", 2)))
                continue
            r.raise_for_status()
            return r.json()
        r.raise_for_status()

    # 8 = Netflix, 1796 = Netflix con anuncios; flatrate = incluido en la suscripción
    query = dict(watch_region="AR", with_watch_providers="8|1796",
                 with_watch_monetization_types="flatrate", include_adult="false",
                 sort_by="popularity.desc")
    first = get("/discover/movie", page=1, **query)
    results = first["results"]
    for p in range(2, min(first["total_pages"], 500) + 1):
        results += get("/discover/movie", page=p, **query)["results"]
    if first["total_pages"] > 500:
        print("  AVISO: más de 500 páginas, el catálogo quedó incompleto")
    out.parent.mkdir(parents=True, exist_ok=True)
    (pd.DataFrame(results)
     .rename(columns={"id": "tmdbId"})
     [["tmdbId", "title", "original_title", "original_language", "release_date",
       "popularity", "vote_average", "vote_count", "genre_ids"]]
     .drop_duplicates("tmdbId")
     .assign(fetched_on=date.today().isoformat())
     .to_csv(out, index=False))
    print(f"  {len(results):,} películas → {out.relative_to(ROOT)}")

print("\nListo.")
