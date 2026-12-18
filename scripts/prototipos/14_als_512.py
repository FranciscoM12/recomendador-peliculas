"""Prototipo de diseño: ¿ALS con 512 ejes alcanza o supera a EASE?

En 11_modelos.py, ALS mejoró al pasar de 128 a 256 ejes y no se probó más allá.
Acá se prueba 512 con los mismos pesos (0,3 y 0,005), con los 50.000 usuarios de siempre
para que se compare con lo anterior. Se mira solo y dentro de la lista.
Si en 2022 no supera claramente a EASE, no hace falta repetirlo en 2021.

  python scripts/prototipos/14_als_512.py            (cerca de una hora en un Ryzen 9 5900X)
"""
import time

import numpy as np

from comun import ANIO, N_ITEMS, bloque, ic, ndcg, top
from lista import armar, catalogo_argentino, lugares, p90, reciente, rel
from modelos import modelo_als, modelo_ease

F = {"EASE": modelo_ease(1000)}
for d in (512,):                                       # 256 ya está medido en 11_modelos.py
    t = time.time()
    F[f"ALS {d}"] = modelo_als(d, 0.3, 0.005)
    print(f"ALS {d} entrenado en {time.time() - t:.0f} s", flush=True)

n_est = lugares(1, 4)
for titulo, mas in (("Todas las películas", np.ones(N_ITEMS, bool)), ("Catálogo argentino", catalogo_argentino())):
    r = rel & mas
    U = np.flatnonzero(r.sum(1) > 0)
    solo = lambda S, m: np.where(m, S, -1e9)
    rival = ndcg(top(lambda a, b: np.tile(solo(p90, mas), (b - a, 1))), r)
    f0 = F["EASE"]
    estrenos = top(lambda a, b: solo(np.maximum(f0(a, b), 1e-6) * p90**2, mas & reciente))
    L = {}
    for n, f in F.items():
        L[n, "solo"] = top(lambda a, b: solo(f(a, b), mas))
        L[n, "lista"] = armar({"estrenos": estrenos, "personal": L[n, "solo"]}, n_est)
    print(f"\n=== {titulo}, {ANIO}: {len(U)} usuarios | rival {rival.mean():.4f} ===")
    for forma in ("solo", "lista"):
        e0 = ndcg(L["EASE", forma], r)
        for n in F:
            l = L[n, forma]; x = ndcg(l, r)
            print(f"{forma:5s} {n:7s} {x.mean():.4f} | vs rival {ic(x - rival)} | vs EASE {ic(x - e0)} | "
                  f"cobertura {len(np.unique(l[U])) / mas.sum():.1%}", flush=True)
