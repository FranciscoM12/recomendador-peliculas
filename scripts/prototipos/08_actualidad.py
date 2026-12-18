"""Prototipo de diseño: ¿cómo sumarle actualidad al modelo, y qué se pierde?

Tres formas:
  1. Por fuera: puntaje de EASE × popularidad de los últimos 90 días^g.
  2. Por dentro: EASE aprende qué películas van juntas solo con notas recientes.
  3. Por lugares: los primeros m de 10 salen de la lista actual y el resto, de EASE solo.
Para cada una: acierto contra el rival fuerte (notas >= 4 de los últimos 90 días),
cobertura, y si la lista se sigue adaptando a lo conocido de los gustos de cada usuario.

  python scripts/prototipos/08_actualidad.py
"""
from pathlib import Path

import numpy as np
import pandas as pd

from comun import CORTE, ENTRADAS, N_ITEMS, bloque, e as notas, ease, ent, eval_u, gram, ic, items, ndcg, top, v, vi, vu

n_u = len(eval_u)
rel = np.zeros((n_u, N_ITEMS), dtype=bool)
m = v["rating"].to_numpy() >= 4
rel[vu[m], vi[m]] = True
con_acierto = rel.sum(1) > 0


def cuenta(dias, solo_gusto):
    d = ent[ent["timestamp"] >= CORTE - dias * 86400]
    d = d[d["rating"] >= 4] if solo_gusto else d
    return d["movieId"].value_counts().reindex(items).fillna(0).to_numpy() + 1


p90, p365 = cuenta(90, True), cuenta(365, False)
nov = -np.log2(p365 / ent.loc[ent["timestamp"] >= CORTE - 365 * 86400, "userId"].nunique())
top100 = np.isin(np.arange(N_ITEMS), np.argsort(-p365)[:100])

w = ENTRADAS["solo >= 4"]
gustos = np.vstack([bloque(w, d, min(d + 2000, n_u)) for d in range(0, n_u, 2000)])
n_g = gustos.sum(1); rasgo = (gustos @ nov) / np.maximum(n_g, 1)
U = np.flatnonzero(con_acierto & (n_g >= 5))
grupo = np.full(n_u, -1); grupo[U] = pd.qcut(rasgo[U], 5, labels=False)
corr = lambda a, b: np.corrcoef(pd.Series(a).rank(), pd.Series(b).rank())[0, 1]

rival = top(lambda a, b: np.tile(p90, (b - a, 1)))
x_rival = ndcg(rival, rel)
pos = np.full(n_u, -1); pos[con_acierto] = np.arange(con_acierto.sum())


def fila(nombre, l):
    x = ndcg(l, rel); d = x - x_rival
    por_g = [d[pos[grupo == g]].mean() for g in range(5)]
    print(f"{nombre:34s} {x.mean():.4f} | vs rival {ic(d)} | cobertura {len(np.unique(l)) / N_ITEMS:5.1%} | top100 {top100[l].sum(1).mean():.1f} "
          f"{[round(float(top100[l[grupo == g]].sum(1).mean()), 1) for g in range(5)]} | adaptación {corr(rasgo[U], nov[l].mean(1)[U]) if nombre != 'Rival' else 0:.2f} | vs rival por grupo {[round(float(z), 3) for z in por_g]}")
    return x


print(f"{con_acierto.sum()} usuarios. Grupos de 1 (gustos más populares) a 5 (menos conocidos)\n")
fila("Rival", rival)
print("\nPor fuera")
B = ease(gram(w), 1000)
for g in (0, 0.5, 1, 1.5, 2, 3, 5):
    fila(f"EASE × popularidad^{g}", top(lambda a, b: np.maximum(bloque(w, a, b) @ B, 1e-6) * p90**g))
print("\nPor dentro")
t = notas["timestamp"].to_numpy()
mejores = {}
for anios in (1, 2, 3, 5):
    G = gram(w * (t >= CORTE - anios * 365 * 86400))
    for lam in (100, 300, 1000):
        Br = ease(G, lam)
        x = fila(f"EASE de {anios} años, lambda {lam}", top(lambda a, b: bloque(w, a, b) @ Br))
        if x.mean() > mejores.get("x", 0):
            mejores = {"x": x.mean(), "B": Br, "n": f"{anios} años, lambda {lam}"}
print(f"\nLas dos juntas (EASE de {mejores['n']})")
for g in (0.3, 0.5, 1, 1.5):
    fila(f"reciente × popularidad^{g}", top(lambda a, b: np.maximum(bloque(w, a, b) @ mejores["B"], 1e-6) * p90**g))

print("\nPor lugares: los primeros m, de EASE × popularidad^2; el resto, de EASE solo")


def mixta(actual, personal, m):
    """Los m primeros de `actual` y después los mejores de `personal` que no estén."""
    out = actual.copy()
    for u in range(len(out)):
        cabeza = actual[u, :m]
        out[u, m:] = personal[u][~np.isin(personal[u], cabeza)][:out.shape[1] - m]
    return out


actual = top(lambda a, b: np.maximum(bloque(w, a, b) @ B, 1e-6) * p90**2)
personal = top(lambda a, b: bloque(w, a, b) @ B)
for m in (9, 8, 7, 6, 5, 4, 3):
    fila(f"{m} actuales + {10 - m} personales", mixta(actual, personal, m))

# Control: lo mismo, recomendando y evaluando solo dentro del catálogo de Netflix Argentina
RAW = Path(__file__).resolve().parents[2] / "data" / "raw"
cat = pd.read_csv(RAW / "tmdb/netflix_ar_movies.csv")["tmdbId"]
links = pd.read_csv(RAW / "movielens/links.csv")
ar = np.isin(items, links["movieId"][links["tmdbId"].isin(cat)])
rel_ar = rel & ar
dentro = lambda S: np.where(ar, S, -np.inf)
print(f"\nControl, catálogo argentino: {ar.sum()} de las {N_ITEMS} películas, {(rel_ar.sum(1) > 0).sum()} usuarios")
L = {"Rival": top(lambda a, b: np.tile(dentro(p90), (b - a, 1)))}
for g in (0, 1, 2):
    L[f"EASE × popularidad^{g}"] = top(lambda a, b: dentro(np.maximum(bloque(w, a, b) @ B, 1e-6) * p90**g))
for m in (7, 5):
    L[f"{m} actuales + {10 - m} personales"] = mixta(L["EASE × popularidad^2"], L["EASE × popularidad^0"], m)
for n, l in L.items():
    x = ndcg(l, rel_ar)
    print(f"{n:34s} {x.mean():.4f} | vs rival {ic(x - ndcg(L['Rival'], rel_ar))} | cobertura {len(np.unique(l)) / ar.sum():.1%}")
