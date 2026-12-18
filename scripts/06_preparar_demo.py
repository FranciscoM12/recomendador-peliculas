"""Preparar el modelo de la demo (demo/app.py) en data/demo/. Se corre una vez.

Aprende de todo MovieLens (hasta el 13/10/2023): no mide nada, solo recomienda. La prueba
final con 2023 ya se usó (docs/02_diseno.md) y este script no la toca.
  - películas: las 4.000 con más notas (05_descargar_titulos_es.py baja los títulos de las 16.000 con más notas,
    para que las demás se reconozcan como "fuera del modelo");
  - EASE: G = XᵀX con las notas de 4 o más de los usuarios con 20 notas o más;
  - popularidad: notas de 4 o más en los últimos 90 días, + 1;
  - P(no me gusta) = (notas de 3,5 o menos + 1) / (notas + 2);
  - parte media de estrenos en los últimos 20 gustos de cada usuario;
  - títulos: los de MovieLens de todas las películas y los de TMDB en castellano
    de todos los países de habla hispana (data/raw/tmdb_titulos/titulos_es.csv, de 05_descargar_titulos_es.py);
  - las 5 tarjetas fijas del usuario nuevo (22_tinder_5.py, 2022).

  python scripts/06_preparar_demo.py
"""
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import sparse

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "demo"))
import motor  # noqa: E402

RAW = ROOT / "data" / "raw"
OUT = ROOT / "data" / "demo"
N_ITEMS, MIN_HISTORIAL, ULTIMOS = 4000, 20, 20
FIJAS = [79132, 109487, 58559, 2571, 2959]      # Inception, Interstellar, The Dark Knight, The Matrix, Fight Club

t0 = time.time()
r = pd.read_csv(RAW / "movielens/ratings.csv",
                dtype={"userId": "int32", "movieId": "int32", "rating": "float32", "timestamp": "int64"})
items = r["movieId"].value_counts().index[:N_ITEMS].to_numpy()
col = pd.Series(np.arange(N_ITEMS), index=items)
movies = pd.read_csv(RAW / "movielens/movies.csv").set_index("movieId")
anio = movies["title"].str.extract(r"\((\d{4})\)\s*$")[0].astype(float).reindex(items).to_numpy()

# EASE: notas de 4 o más de los usuarios con historial suficiente
n_por_u = r["userId"].value_counts()
usuarios = n_por_u.index[n_por_u >= MIN_HISTORIAL]
g4 = r[(r["rating"] >= 4) & r["movieId"].isin(items) & r["userId"].isin(usuarios)]
fila = pd.factorize(g4["userId"])[0]
X = sparse.csr_matrix((np.ones(len(g4), "float32"), (fila, col.loc[g4["movieId"]].to_numpy())),
                      shape=(fila.max() + 1, N_ITEMS))
G = (X.T @ X).toarray().astype("float64")
print(f"G: {X.shape[0]:,} usuarios, {X.nnz:,} notas de 4 o más | {time.time() - t0:.0f} s", flush=True)

# Estadísticas por película
en = r[r["movieId"].isin(items)]
vistas = en["movieId"].value_counts().reindex(items).fillna(0).to_numpy()
bajas = en.loc[en["rating"] <= 3.5, "movieId"].value_counts().reindex(items).fillna(0).to_numpy()
fin = int(r["timestamp"].max())
d90 = r[(r["timestamp"] >= fin - 90 * 86400) & (r["rating"] >= 4)]
p90 = d90["movieId"].value_counts().reindex(items).fillna(0).to_numpy() + 1

# Parte media de estrenos en los últimos 20 gustos (como lista.py)
ult = g4.sort_values("timestamp", kind="stable").groupby("userId").tail(ULTIMOS)
nueva = pd.to_datetime(ult["timestamp"], unit="s").dt.year.to_numpy() - anio[col.loc[ult["movieId"]].to_numpy()] <= 2
media_estrenos = float(nueva.mean())

# Catálogo de Netflix Argentina y títulos
links = pd.read_csv(RAW / "movielens/links.csv")
catalogo = pd.read_csv(RAW / "tmdb/netflix_ar_movies.csv")["tmdbId"]
en_ar_ids = set(links.loc[links["tmdbId"].isin(catalogo), "movieId"])
es = pd.read_csv(RAW / "tmdb_titulos/titulos_es.csv", keep_default_na=False, dtype={"titulo": str})
nombres = pd.concat([movies["title"].rename("titulo").reset_index().assign(origen="movielens"),
                     es[["movieId", "titulo", "origen"]]], ignore_index=True)
n_notas = r["movieId"].value_counts()
nombres["n_notas"] = nombres["movieId"].map(n_notas).fillna(0).astype(int)
nombres["en_ar"] = nombres["movieId"].isin(en_ar_ids)

assert all(f in col.index for f in FIJAS), "una de las 5 tarjetas fijas no está entre las 4.000"
fecha_fin = pd.to_datetime(fin, unit="s")
m = motor.Modelo(items=items, titulo=movies["title"].reindex(items).to_numpy(), anio=anio,
                 generos=movies["genres"].reindex(items).str.replace("|", ", ").to_numpy(),
                 p90=p90, vistas=vistas, p_no=(bajas + 1) / (vistas + 2), en_ar=np.isin(items, list(en_ar_ids)),
                 G=G, media_estrenos=media_estrenos, anio_datos=fecha_fin.year,
                 fecha_fin=fecha_fin.strftime("%Y-%m-%d"), n_usuarios=X.shape[0],
                 fijas=[int(col[f]) for f in FIJAS], nombres=nombres)
motor.guardar_modelo(m, OUT)

rec = motor.reciente(m)
con_es = es.loc[es["origen"] != "original", "movieId"].isin(items).groupby(es["movieId"]).any().sum()
print(f"\n{len(r):,} notas, {m.n_usuarios:,} usuarios para EASE, datos hasta el {m.fecha_fin}")
print(f"Parte media de estrenos en los últimos {ULTIMOS} gustos: {media_estrenos:.3f}")
print(f"Estrenos ({m.anio_datos - 2} a {m.anio_datos}): {rec.sum()} entre las {N_ITEMS:,}, "
      f"{(rec & m.en_ar).sum()} en el catálogo argentino ({m.en_ar.sum()} películas del catálogo)")
print(f"Con título en castellano: {con_es:,} de {N_ITEMS:,} ({con_es / N_ITEMS:.1%})")
print(f"→ {OUT.relative_to(ROOT)} | {time.time() - t0:.0f} s")
