"""Prototipo de diseño: ¿cómo separar entrenamiento y prueba?

A. ¿La forma de separar cambia qué modelo gana?
B. ¿Cuánto infla el resultado entrenar con datos posteriores al corte? Mismos
   usuarios y misma prueba; solo cambia qué se suma al entrenamiento.
C. ¿Qué cambia si solo se puede recomendar el catálogo de Netflix Argentina?

2023 no se usa.
  python scripts/prototipos/06_separacion.py
"""
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import sparse
from sklearn.decomposition import TruncatedSVD
from sklearn.preprocessing import normalize

from metricas import K, ic, ndcg

RAW = Path(__file__).resolve().parents[2] / "data" / "raw"
seg = lambda f: pd.Timestamp(f).timestamp()
N_ITEMS, N_USU, N_EVAL = 4000, 50_000, 6000
rng = np.random.default_rng(0)

r = pd.read_csv(RAW / "movielens/ratings.csv", dtype={"userId": "int32", "movieId": "int32", "rating": "float32", "timestamp": "int64"})
r = r[r.timestamp < seg("2023-01-01")].sort_values(["userId", "timestamp"], kind="stable").reset_index(drop=True)
fin = r.groupby("userId").cumcount(ascending=False).to_numpy()
i5 = np.flatnonzero(fin == 5)                # la última de entrenamiento; la fila siguiente es la primera de prueba
a, b = r.timestamp.to_numpy()[i5], r.timestamp.to_numpy()[i5 + 1]
print(f"Usuarios cuya prueba y entrenamiento se tocan en el mismo segundo: {(a == b).mean():.1%}")


def modelos(ent, eval_u, items=None, desde_reciente=None, filtro=None, con_clase=True):
    """Entrena y devuelve {modelo: top K de cada usuario evaluado} y las películas usadas."""
    if items is None:
        items = ent.movieId.value_counts().index[:N_ITEMS].to_numpy()
    col = pd.Series(np.arange(len(items)), index=items)
    usu = np.concatenate([eval_u, np.setdiff1d(ent.userId.unique(), eval_u)])
    fila = pd.Series(np.arange(len(usu)), index=usu)
    e = ent[ent.movieId.isin(col.index)]
    M = lambda d: sparse.csr_matrix((np.ones(len(d), "float32"), (fila.loc[d.userId], col.loc[d.movieId])), shape=(len(usu), len(items)))
    X, G = M(e), M(e[e.rating >= 4])
    ne = len(eval_u); vistos = X[:ne].toarray() > 0

    def top(S):
        S = np.array(S, dtype="float32"); S[vistos] = -np.inf
        if filtro is not None:
            S[:, ~np.isin(items, filtro)] = -np.inf
        t = np.argpartition(-S, K, axis=1)[:, :K]
        return np.take_along_axis(t, np.argsort(-np.take_along_axis(S, t, 1), axis=1), 1)

    L = {"Popularidad histórica": top(np.tile(np.asarray(X.sum(0)).ravel(), (ne, 1)))}
    if desde_reciente:
        L["Popularidad último año"] = top(np.tile(np.asarray(M(e[e.timestamp >= desde_reciente]).sum(0)).ravel(), (ne, 1)))
    if con_clase:
        Xn = normalize(X, axis=0); S = (Xn.T @ Xn).toarray(); np.fill_diagonal(S, 0)
        L["Ítem-ítem (clase)"] = top(X[:ne] @ S)
        svd = TruncatedSVD(n_components=50, random_state=0).fit(X)
        L["SVD (clase)"] = top(svd.transform(X[:ne]) @ svd.components_)
    P = np.linalg.inv((G.T @ G).toarray().astype("float64") + 1000 * np.eye(len(items)))
    W = -P / np.diag(P); np.fill_diagonal(W, 0)
    L["EASE (notas >= 4)"] = top(G[:ne] @ W.astype("float32"))
    return L, items


def medir(L, items, pru, eval_u, filtro=None):
    col = pd.Series(np.arange(len(items)), index=items); fila = pd.Series(np.arange(len(eval_u)), index=eval_u)
    p = pru[(pru.rating >= 4) & pru.movieId.isin(items if filtro is None else np.intersect1d(items, filtro)) & pru.userId.isin(eval_u)]
    R = np.zeros((len(eval_u), len(items)), dtype=bool); R[fila.loc[p.userId], col.loc[p.movieId]] = True
    return {n: ndcg(l, R) for n, l in L.items()}


def mostrar(titulo, x, base):
    print(f"\n{titulo} ({len(x[base])} usuarios evaluados)")
    for n, v in x.items():
        print(f"  {n:24s} {v.mean():.4f}" + ("" if n == base else f" | vs {base.lower()} {v.mean() / x[base].mean():.2f} veces, {ic(v - x[base])}"))


# --- A. Tres separaciones
n_por_u = r.groupby("userId").size()
muestra = rng.choice(n_por_u.index[n_por_u >= 25], N_USU, replace=False)
s = r[r.userId.isin(muestra)].copy(); s["fin"] = fin[s.index]
s["azar"] = pd.Series(rng.random(len(s)), index=s.index).groupby(s.userId).rank()
ev = np.sort(rng.choice(muestra, N_EVAL, replace=False))
for titulo, es_prueba in (("A1. Al azar: 5 calificaciones de cada usuario", s.azar <= 5), ("A2. Clase: las últimas 5 de cada usuario", s.fin < 5)):
    L, items = modelos(s[~es_prueba], ev)
    mostrar(titulo, medir(L, items, s[es_prueba], ev), "Popularidad histórica")

antes, en22 = r[r.timestamp < seg("2022-01-01")], r[r.timestamp >= seg("2022-01-01")]
n_antes = antes.groupby("userId").size(); con_hist = n_antes.index[n_antes >= 20].to_numpy()
ev22 = np.intersect1d(en22.userId.unique(), con_hist)
otros = rng.permutation(np.setdiff1d(con_hist, ev22))
relleno, extra = otros[:N_USU - len(ev22)], otros[N_USU - len(ev22):]
ent22 = antes[antes.userId.isin(np.concatenate([ev22, relleno]))]
L, items = modelos(ent22, ev22, desde_reciente=seg("2021-01-01"))
x_limpio = medir(L, items, en22, ev22)
mostrar("A3. Misma fecha para todos: hasta 2021 se entrena, 2022 se prueba", x_limpio, "Popularidad último año")

# --- B. Filtrar el futuro: sumar lo que calificaron en 2022 usuarios nuevos
nuevos = en22[~en22.userId.isin(n_antes.index)]
acum = antes[antes.userId.isin(extra)]
tam = acum.userId.map(n_antes); orden = acum.userId.map(pd.Series(np.arange(len(extra)), index=extra))
acum = acum.iloc[np.argsort(orden.to_numpy(), kind="stable")[:len(nuevos)]]
print(f"\nB. Se suman {len(nuevos):,} calificaciones de {nuevos.userId.nunique():,} usuarios nuevos de 2022 (futuro) o, como control, {len(acum):,} de antes de 2022")
for nombre, suma in (("con futuro", nuevos), ("control sin futuro", acum)):
    L2, _ = modelos(pd.concat([ent22, suma]), ev22, items=items, con_clase=False, desde_reciente=seg("2021-01-01"))
    x2 = medir(L2, items, en22, ev22)
    for n in x2:
        print(f"  {nombre:20s} {n:24s} {x2[n].mean():.4f} | cambio {ic(x2[n] - x_limpio[n])} ({x2[n].mean() / x_limpio[n].mean() - 1:+.1%})")

# --- C. Solo catálogo de Netflix Argentina
cat = pd.read_csv(RAW / "tmdb/netflix_ar_movies.csv").tmdbId
links = pd.read_csv(RAW / "movielens/links.csv")
ar = links.movieId[links.tmdbId.isin(cat)].to_numpy()
todas = np.union1d(items, np.intersect1d(ar, antes.movieId.value_counts().loc[lambda v: v >= 50].index))
L3, i3 = modelos(ent22, ev22, items=todas, desde_reciente=seg("2021-01-01"), filtro=ar)
print(f"\nC. {np.isin(todas, ar).sum()} películas del catálogo argentino con 50 o más calificaciones antes de 2022")
mostrar("   Se recomienda y se evalúa solo dentro del catálogo", medir(L3, i3, en22, ev22, filtro=ar), "Popularidad último año")
