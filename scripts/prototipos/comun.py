"""Datos, modelos y métricas que comparten los prototipos de diseño.

Entrena con todo lo anterior a 2022 y valida con 2022. El año 2023 se descarta
al leer los datos: queda reservado para la prueba final.

Con ANIO=2021 entrena hasta 2020 y valida con 2021, para ver si un resultado se repite.
ANIO=2023 con PRUEBA_FINAL=1 es la prueba final: se usó una sola vez, con 24_tabla_final.py.
"""
import os
from pathlib import Path

import numpy as np
import pandas as pd

from metricas import desc, ic, idcg, ndcg  # noqa: F401  (los usan los prototipos)

ROOT = Path(__file__).resolve().parents[2]
ANIO = int(os.environ.get("ANIO", 2022))
# 2023 es la prueba final: solo con PRUEBA_FINAL=1 y una sola vez (ya se usó el 18/12/2026, ver docs/02_diseno.md)
assert ANIO <= 2022 or (ANIO == 2023 and os.environ.get("PRUEBA_FINAL") == "1"), "2023 está reservado para la prueba final"
CORTE, FIN = pd.Timestamp(f"{ANIO}-01-01").timestamp(), pd.Timestamp(f"{ANIO + 1}-01-01").timestamp()
N_ITEMS, N_USUARIOS, MIN_HISTORIAL, K = 4000, 50_000, 20, 10
LAMBDAS = [200, 500, 1000, 2000, 5000, 10000]   # cada entrada se compara con su mejor lambda
rng = np.random.default_rng(0)

r = pd.read_csv(ROOT / "data/raw/movielens/ratings.csv",
                dtype={"userId": "int32", "movieId": "int32", "rating": "float32", "timestamp": "int64"})
r = r[r["timestamp"] < FIN]                       # 2023 queda afuera desde el principio
media_u = r[r["timestamp"] < CORTE].groupby("userId")["rating"].mean()   # solo con el pasado
r["media"] = r["userId"].map(media_u).astype("float32")
ent, val = r[r["timestamp"] < CORTE], r[r["timestamp"] >= CORTE]

DEFINICIONES = {
    "La vio (cualquier nota)": lambda d: d["rating"] > 0,
    "Nota >= 3,5": lambda d: d["rating"] >= 3.5,
    "Nota >= 4": lambda d: d["rating"] >= 4,
    "Nota >= 4,5": lambda d: d["rating"] >= 4.5,
    "Sobre su propio promedio": lambda d: d["rating"] > d["media"],
}

# --- Datos para los modelos
items = ent["movieId"].value_counts().index[:N_ITEMS].to_numpy()
col = pd.Series(np.arange(N_ITEMS), index=items)
historial = ent.groupby("userId").size()
con_hist = historial.index[historial >= MIN_HISTORIAL]
eval_u = np.intersect1d(val["userId"].unique(), con_hist)
resto = np.setdiff1d(con_hist, eval_u)
if os.environ.get("N_USUARIOS") == "todos":       # entrenar con todos los que tienen historial suficiente
    N_USUARIOS = len(con_hist)
entren_u = np.concatenate([eval_u, rng.choice(resto, N_USUARIOS - len(eval_u), replace=False)])
print(f"\n{len(eval_u)} usuarios con historial y notas en {ANIO} | {N_ITEMS} películas | "
      f"{val['movieId'].isin(items).mean():.1%} de las notas de {ANIO} caen en esas películas")

fila = pd.Series(np.arange(len(entren_u)), index=entren_u)
e = ent[ent["userId"].isin(fila.index) & ent["movieId"].isin(col.index)]
ui, ii = fila.loc[e["userId"]].to_numpy(), col.loc[e["movieId"]].to_numpy()
orden = np.argsort(ui, kind="stable"); ui, ii, e = ui[orden], ii[orden], e.iloc[orden]
ini = np.searchsorted(ui, np.arange(len(entren_u) + 1))
nota, media = e["rating"].to_numpy(), e["media"].to_numpy()

ENTRADAS = {
    "todo lo visto": np.ones_like(nota),
    "solo >= 4": (nota >= 4).astype("float32"),
    "sobre su promedio": (nota > media).astype("float32"),
    "todo, pesado por nota": nota / 5,
}


def bloque(pesos, desde, hasta):
    X = np.zeros((hasta - desde, N_ITEMS), dtype="float32")
    s = slice(ini[desde], ini[hasta])
    X[ui[s] - desde, ii[s]] = pesos[s]
    return X


def gram(pesos):
    G = np.zeros((N_ITEMS, N_ITEMS), dtype="float64")
    for d in range(0, len(entren_u), 5000):
        X = bloque(pesos, d, min(d + 5000, len(entren_u)))
        G += X.T @ X
    return G


def ease(G, lam):
    P = np.linalg.inv(G + lam * np.eye(N_ITEMS))
    B = -P / np.diag(P)
    np.fill_diagonal(B, 0)
    return B.astype("float32")


def top(puntaje_de_bloque):
    """Top K por usuario evaluado, sin lo ya visto (eval_u son las primeras filas)."""
    out = []
    for d in range(0, len(eval_u), 2000):
        h = min(d + 2000, len(eval_u))
        S = puntaje_de_bloque(d, h).astype("float32").copy()
        S[bloque(np.ones_like(nota), d, h) > 0] = -np.inf
        t = np.argpartition(-S, K, axis=1)[:, :K]
        out.append(np.take_along_axis(t, np.argsort(-np.take_along_axis(S, t, 1), axis=1), 1))
    return np.vstack(out)


def popularidad(desde):
    n = ent[ent["timestamp"] >= desde]["movieId"].value_counts().reindex(items).fillna(0).to_numpy()
    return top(lambda d, h: np.tile(n, (h - d, 1)))


# --- NDCG@10 de cada modelo según cada objetivo
v = val[val["userId"].isin(eval_u) & val["movieId"].isin(items)]
vu, vi = fila.loc[v["userId"]].to_numpy(), col.loc[v["movieId"]].to_numpy()
