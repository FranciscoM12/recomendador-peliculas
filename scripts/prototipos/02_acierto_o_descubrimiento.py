"""Prototipo de diseño: ¿cuánto acierto cuesta recomendar cosas menos conocidas?

Toma el mejor modelo de 01 (EASE con las notas >= 4) y divide su puntaje por
popularidad^beta: más beta, recomendaciones menos obvias.

  python scripts/prototipos/02_acierto_o_descubrimiento.py
"""
import numpy as np
import pandas as pd

from comun import ENTRADAS, K, N_ITEMS, bloque, ease, ent, eval_u, gram, ic, items, ndcg, popularidad, top, v, vi, vu

rel = np.zeros((len(eval_u), N_ITEMS), dtype=bool)
m = v["rating"].to_numpy() >= 4
rel[vu[m], vi[m]] = True

reciente = ent[ent["timestamp"] >= pd.Timestamp("2021-01-01").timestamp()]
pop = reciente["movieId"].value_counts().reindex(items).fillna(0).to_numpy() + 1
top100 = np.argsort(-pop)[:100]
share = pop / reciente["userId"].nunique()

w = ENTRADAS["solo >= 4"]
B = ease(gram(w), 1000)
base = popularidad(pd.Timestamp("2021-01-01").timestamp())
listas = {"Popularidad de 2021": base}
for beta in (0, 0.1, 0.2, 0.3, 0.4, 0.5):
    listas[f"EASE, beta={beta}"] = top(lambda d, h: np.maximum(bloque(w, d, h) @ B, 0) / pop**beta)

x_base = ndcg(base, rel)
for nombre, l in listas.items():
    x = ndcg(l, rel)
    print(f"{nombre:20s} NDCG@10 {x.mean():.4f} | vs popularidad {ic(x - x_base)} | "
          f"cobertura {len(np.unique(l)) / N_ITEMS:.1%} | novedad {-np.log2(share[l]).mean():.2f} | "
          f"entre las 100 más vistas: {np.isin(l, top100).sum(1).mean():.1f} de {K}")
