"""Prototipo de diseño: ¿conviene que la cantidad de lugares actuales dependa del historial?

Idea: a quien le gustan más películas actuales, más lugares actuales, y al revés,
siempre con un mínimo y un máximo.

"Actual" puede querer decir dos cosas, y se prueban las dos como lugares de la lista:
  - popular ahora: muchas notas >= 4 en los últimos 90 días (incluye clásicos);
  - estreno: hasta 2 años de estrenada.
Y tres formas de medir el historial (rasgo). Cada política se compara con la mejor
cantidad fija, con los mismos lugares repartidos al azar y con hacer lo contrario.

  python scripts/prototipos/09_lugares_por_usuario.py
"""
from pathlib import Path

import numpy as np
import pandas as pd

from comun import CORTE, ENTRADAS, K, N_ITEMS, bloque, e, ease, ent, eval_u, gram, ic, ii, items, ndcg, nota, top, ui, v, val, vi, vu

RAW = Path(__file__).resolve().parents[2] / "data" / "raw"
n_u = len(eval_u)
rng = np.random.default_rng(1)
titulos = pd.read_csv(RAW / "movielens/movies.csv").set_index("movieId")["title"]
estrenos = titulos.str.extract(r"\((\d{4})\)\s*$")[0].astype(float)
estreno = estrenos.reindex(items).to_numpy()
anio = lambda ts: pd.to_datetime(ts, unit="s").dt.year.to_numpy()
spearman = lambda a, b: np.corrcoef(pd.Series(a).rank(), pd.Series(b).rank())[0, 1]

rel = np.zeros((n_u, N_ITEMS), dtype=bool)
gusto_v = v["rating"].to_numpy() >= 4
rel[vu[gusto_v], vi[gusto_v]] = True
U = np.flatnonzero(rel.sum(1) > 0)                 # ndcg() devuelve estos usuarios, en este orden
idx = np.arange(len(U))

d90 = ent[(ent["timestamp"] >= CORTE - 90 * 86400) & (ent["rating"] >= 4)]
p90 = d90["movieId"].value_counts().reindex(items).fillna(0).to_numpy() + 1
reciente = 2021 - estreno <= 2
top100 = np.isin(np.arange(N_ITEMS), np.argsort(-p90)[:100])

# --- Rasgos: parte de los gustos previos que es "actual"
g = (nota >= 4) & (ui < n_u)
gustos = pd.DataFrame({"u": ui[g], "i": ii[g], "ts": e["timestamp"].to_numpy()[g]})
gustos["nueva"] = anio(gustos["ts"]) - estreno[gustos["i"]] <= 2      # al momento de calificarla
gustos["popular"] = top100[gustos["i"]]


def parte(d, c):
    """Con pocos gustos, se acerca a la media."""
    n, s = np.bincount(d["u"], minlength=n_u), np.bincount(d["u"], d[c], minlength=n_u)
    return (s + 5 * d[c].mean()) / (n + 5)


ult20 = gustos.sort_values("ts", kind="stable").groupby("u").tail(20)
RASGOS = {"estrenos, todo el historial": parte(gustos, "nueva"),
          "estrenos, últimos 20 gustos": parte(ult20, "nueva"),
          "populares ahora": parte(gustos, "popular")}

# ¿El rasgo se mantiene? En 2022 se miran todas las películas, no solo las 4.000
t = val[val["userId"].isin(eval_u) & (val["rating"] >= 4)]
t = pd.DataFrame({"u": np.searchsorted(eval_u, t["userId"]), "popular": t["movieId"].isin(items[top100]).to_numpy(),
                  "nueva": anio(t["timestamp"]) - t["movieId"].map(estrenos).to_numpy() <= 2})
n_t = np.bincount(t["u"], minlength=n_u)
f5 = np.flatnonzero(n_t >= 5)
print(f"{len(U)} usuarios evaluados. Correlación entre el rasgo previo y el de 2022 ({len(f5)} usuarios con 5 o más gustos en 2022):")
for n, x in RASGOS.items():
    c = "popular" if "populares" in n else "nueva"
    fut = np.bincount(t["u"], t[c], minlength=n_u)[f5] / n_t[f5]
    print(f"  {n:30s} {spearman(x[f5], fut):.2f} | percentiles 10, 50 y 90 del rasgo: {np.percentile(x[U], [10, 50, 90]).round(2)} | media en 2022 {fut.mean():.0%}")

# --- Listas con m = 0..10 lugares actuales
w = ENTRADAS["solo >= 4"]
B = ease(gram(w), 1000)
con_pop = lambda a, b: np.maximum(bloque(w, a, b) @ B, 1e-6) * p90**2
personal = top(lambda a, b: bloque(w, a, b) @ B)
CABEZAS = {"populares ahora": top(con_pop), "estrenos": top(lambda a, b: np.where(reciente, con_pop(a, b), 0))}
x_rival = ndcg(top(lambda a, b: np.tile(p90, (b - a, 1))), rel)
print(f"\nPelículas estrenadas en 2019-2021 entre las 4.000: {reciente.sum()}. Las 10 más populares de los últimos 90 días:")
print("  " + " | ".join(titulos.reindex(items[np.argsort(-p90)[:10]])))

for cabeza, actual in CABEZAS.items():
    L = np.stack([actual] * (K + 1))               # L[m, usuario] = lista con m actuales
    for m in range(K):
        for u in range(n_u):
            L[m, u, m:] = personal[u][~np.isin(personal[u], actual[u, :m])][:K - m]
    X = np.stack([ndcg(l, rel) for l in L])        # [m, usuario de U]
    R = (reciente if cabeza == "estrenos" else top100)[L].mean(2)[:, U]
    mejor = X.mean(1).argmax()
    print(f"\n=== Lugares actuales = {cabeza} ===")
    print("m de 0 a 10, NDCG@10:  " + " ".join(f"{x:.4f}" for x in X.mean(1)) + f" | rival {x_rival.mean():.4f}")
    print("parte de la lista que es estreno: " + " ".join(f"{reciente[l[U]].mean():.0%}" for l in L))
    print(f"mejor fijo: m={mejor}, vs rival {ic(X[mejor] - x_rival)}, vs 5 {ic(X[mejor] - X[5])}")

    for rasgo_n, rasgo in RASGOS.items():
        r = rasgo[U]
        orden = (pd.Series(r).rank(method="average").to_numpy() - 0.5) / len(U)
        grupo = np.minimum((orden * 5).astype(int), 4)
        print(f"\n  Rasgo: {rasgo_n} | mejor m por grupo, de menos a más: {[int(X[:, grupo == q].mean(1).argmax()) for q in range(5)]}")
        for lo, hi in ((3, 7), (2, 8), (1, 5)):
            m = np.rint(lo + orden * (hi - lo)).astype(int)
            x, fijo = X[m, idx], X[(lo + hi) // 2]
            azar = np.mean([X[rng.permutation(m), idx] for _ in range(200)], axis=0)
            print(f"    {lo} a {hi}: {x.mean():.4f} | vs {(lo + hi) // 2} fijo {ic(x - fijo)} | vs al azar {ic(x - azar)} | "
                  f"al revés vs fijo {ic(X[lo + hi - m, idx] - fijo)} | adaptación {spearman(r, R[(lo + hi) // 2]):.2f} -> {spearman(r, R[m, idx]):.2f} | "
                  f"cobertura {len(np.unique(L[(lo + hi) // 2, U])) / N_ITEMS:.1%} -> {len(np.unique(L[m, U])) / N_ITEMS:.1%}")
            if (lo, hi) == (3, 7):
                print(f"            por grupo vs 5 fijo: {[round(float((x - fijo)[grupo == q].mean()), 4) for q in range(5)]}")
        dif = []                                   # techo: el mejor m de cada grupo, medido en usuarios no usados para elegirlo
        for _ in range(200):
            a = rng.random(len(U)) < 0.5
            mg = np.array([X[:, a & (grupo == q)].mean(1).argmax() for q in range(5)])
            dif.append((X[mg[grupo[~a]], idx[~a]] - X[X[:, a].mean(1).argmax(), idx[~a]]).mean())
        print(f"    mejor m por grupo vs mejor m único, en otros usuarios: {np.mean(dif):+.4f}")
