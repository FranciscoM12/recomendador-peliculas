"""Verifica los dos hechos de los que parte el diseño (docs/02_diseno.md).

  python scripts/prototipos/00_verificar_hechos.py
"""
from pathlib import Path

import numpy as np
import pandas as pd

RAW = Path(__file__).resolve().parents[2] / "data" / "raw"
N_PRUEBA = 5

r = pd.read_csv(RAW / "movielens/ratings.csv", usecols=["userId", "movieId", "timestamp"],
                dtype={"userId": "int32", "movieId": "int32", "timestamp": "int64"})
r = r.sort_values(["userId", "timestamp"], kind="stable")

# Hecho 1: ¿cuánto tiempo separa a "los últimos 5" del resto del historial?
desde_el_final = r.groupby("userId").cumcount(ascending=False)
ultima_entreno = r[desde_el_final == N_PRUEBA].set_index("userId")["timestamp"]
primera_prueba = r[desde_el_final == N_PRUEBA - 1].set_index("userId")["timestamp"]
horas = (primera_prueba - ultima_entreno) / 3600
g = r.groupby("userId")["timestamp"]
duracion = (g.max() - g.min()) / 3600
print(f"HECHO 1 ({len(horas):,} usuarios)")
print(f"  prueba a menos de 1 minuto del entrenamiento: {(horas < 1/60).mean():.1%}")
print(f"  prueba a menos de 1 hora del entrenamiento:   {(horas < 1).mean():.1%}")
print(f"  prueba a menos de 1 día del entrenamiento:    {(horas < 24).mean():.1%}")
print(f"  todo su historial en menos de 1 hora:         {(duracion < 1).mean():.1%}")

# Hecho 2: ¿cuánto del catálogo de Netflix AR tiene calificaciones?
cat = pd.read_csv(RAW / "tmdb/netflix_ar_movies.csv")
links = pd.read_csv(RAW / "movielens/links.csv").dropna(subset=["tmdbId"])
por_pelicula = r["movieId"].value_counts()
links["n"] = links["movieId"].map(por_pelicula).fillna(0)
cat["n"] = cat["tmdbId"].map(links.groupby("tmdbId")["n"].max()).fillna(0)
anio = pd.to_datetime(cat["release_date"], errors="coerce").dt.year
print(f"HECHO 2 ({len(cat):,} películas; tmdbId repetidos en el catálogo: {cat['tmdbId'].duplicated().sum()})")
for minimo in (1, 5, 50, 1000):
    print(f"  con {minimo:>4} o más calificaciones: {(cat['n'] >= minimo).sum():>5,} ({(cat['n'] >= minimo).mean():.1%})")
print(f"  sin ninguna: {(cat['n'] == 0).sum():,}")
print(f"  estrenadas desde 2024: {(anio >= 2024).sum():,}, de las cuales con 50 o más: {((anio >= 2024) & (cat['n'] >= 50)).sum()}")
