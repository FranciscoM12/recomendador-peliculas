"""Prototipo de diseño: ¿qué hace cada posición del selector?

Selector: A lo seguro / Automático / Sorprendeme. "Automático" es el modelo sin
perilla (beta 0). Para las otras dos se busca una beta que cambie la lista lo
suficiente como para que se note, sin que el acierto caiga por debajo de
"lo más popular" en ningún grupo de usuarios.

  python scripts/prototipos/04_selector.py
"""
import numpy as np
import pandas as pd

from comun import ENTRADAS, K, N_ITEMS, bloque, desc, ease, ent, eval_u, gram, ic, idcg, items, popularidad, top, v, vi, vu

n_u = len(eval_u)
rel = np.zeros((n_u, N_ITEMS), dtype=bool)
m = v["rating"].to_numpy() >= 4
rel[vu[m], vi[m]] = True
n_rel = rel.sum(1)

desde = pd.Timestamp("2021-01-01").timestamp()
reciente = ent[ent["timestamp"] >= desde]
pop = reciente["movieId"].value_counts().reindex(items).fillna(0).to_numpy() + 1
nov = -np.log2(pop / reciente["userId"].nunique())
es_top100 = np.isin(np.arange(N_ITEMS), np.argsort(-pop)[:100])

w = ENTRADAS["solo >= 4"]
gustos = np.vstack([bloque(w, d, min(d + 2000, n_u)) for d in range(0, n_u, 2000)])
n_gustos = gustos.sum(1)
U = np.flatnonzero((n_rel > 0) & (n_gustos >= 5))
rasgo = (gustos @ nov) / np.maximum(n_gustos, 1)
q = np.full(n_u, -1); q[U] = pd.qcut(rasgo[U], 5, labels=False)


def ndcg_u(lista):
    return (np.take_along_axis(rel, lista, 1) * desc).sum(1) / idcg[np.clip(n_rel, 1, K)]


B = ease(gram(w), 1000)
lista = lambda b: top(lambda d, h: np.maximum(bloque(w, d, h) @ B, 0) / pop**b)
auto, base = lista(0), popularidad(desde)
x_auto, x_base = ndcg_u(auto), ndcg_u(base)
nuevas = lambda l: np.array([K - len(np.intersect1d(a, c)) for a, c in zip(l, auto)])

print(f"{len(U)} usuarios, en 5 grupos: 1 = gustos más populares, 5 = menos conocidos")
for b in (-1, -0.5, -0.3, -0.2, 0, 0.1, 0.2, 0.25, 0.3, 0.35, 0.4):
    l = lista(b); x = ndcg_u(l); cambian = nuevas(l)
    print(f"\nbeta {b}: NDCG {x[U].mean():.4f} | vs automático {ic((x - x_auto)[U])} | vs popularidad {ic((x - x_base)[U])}")
    print("  películas de 10 que cambian vs automático:", round(float(cambian[U].mean()), 1), [round(float(cambian[q == g].mean()), 1) for g in range(5)])
    print("  de 10, entre las 100 más vistas:          ", round(float(es_top100[l].sum(1)[U].mean()), 1), [round(float(es_top100[l].sum(1)[q == g].mean()), 1) for g in range(5)])
    print("  vs popularidad por grupo:", " | ".join(ic((x - x_base)[q == g]) for g in range(5)))

# Con una beta fija, el cambio se nota poco en unos usuarios y demasiado en otros.
# Alternativa: para cada usuario, la menor fuerza que cambia al menos N de sus 10 películas.
print("\n== Fuerza ajustada a cada usuario: cambiar al menos N de 10 ==")


def ajustada(n, betas):
    elegida, beta_u = auto.copy(), np.zeros(n_u)
    falta = np.ones(n_u, dtype=bool)
    for b in betas:
        l = lista(b)
        listo = falta & (nuevas(l) >= n)
        elegida[listo], beta_u[listo] = l[listo], b
        falta &= ~listo
    elegida[falta], beta_u[falta] = l[falta], betas[-1]      # los que no llegan: la más fuerte
    return elegida, beta_u, falta


for nombre, betas, enes in (("Sorprendeme", np.arange(0.05, 1.01, 0.05), (3, 4, 5)),
                            ("Más conocidas", -np.arange(0.1, 2.01, 0.1), (3,))):
    for n in enes:
        l, beta_u, falta = ajustada(n, betas); x = ndcg_u(l); c = nuevas(l)
        print(f"\n{nombre}, N={n}: NDCG {x[U].mean():.4f} ({x[U].mean() / x_auto[U].mean() - 1:+.0%}) | vs automático {ic((x - x_auto)[U])} | vs popularidad {ic((x - x_base)[U])} | no llegan a N: {falta[U].mean():.1%}")
        print("  beta mediana por grupo:", [round(float(np.median(beta_u[q == g])), 2) for g in range(5)], "| cambian:", [round(float(c[q == g].mean()), 1) for g in range(5)])
        print("  de 10, entre las 100 más vistas:", round(float(es_top100[l].sum(1)[U].mean()), 1), [round(float(es_top100[l].sum(1)[q == g].mean()), 1) for g in range(5)], f"| cobertura {len(np.unique(l[U])) / N_ITEMS:.0%}")
        print("  NDCG vs automático por grupo:", [f"{x[q == g].mean() / x_auto[q == g].mean() - 1:+.0%}" for g in range(5)])
        print("  vs popularidad por grupo:", " | ".join(ic((x - x_base)[q == g]) for g in range(5)))
