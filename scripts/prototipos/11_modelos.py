"""Prototipo de diseño: EASE, SVD o ALS para la parte personal de la lista.

Los tres reciben los mismos 50.000 usuarios, 4.000 películas y solo las notas >= 4.
Con ANIO=2022 prueba ajustes de cada uno y guarda los mejores. Con ANIO=2021 usa esos
mismos ajustes, así que 2021 no participó en la elección. Cada modelo se mide solo y
dentro de la lista (1 a 4 estrenos, iguales para los tres, y el resto personales).

  python scripts/prototipos/11_modelos.py
  ANIO=2021 python scripts/prototipos/11_modelos.py
"""
import json
import time
from pathlib import Path

import numpy as np

from comun import ANIO, N_ITEMS, bloque, ease, ic, ndcg, top
from lista import armar, catalogo_argentino, lugares, p90, reciente, rel
from modelos import G, MODELOS, w

ELEGIDOS = Path(__file__).with_name("11_ajustes_elegidos.json")


def probar(nombre, *ajuste):
    t = time.time(); f = MODELOS[nombre](*ajuste); l = top(f); x = ndcg(l, rel).mean()
    print(f"  {nombre} {ajuste}: {x:.4f} ({time.time() - t:.0f} s)", flush=True)
    return x


if ANIO == 2022 and not ELEGIDOS.exists():        # borrar el archivo para repetir la búsqueda (más de una hora)
    print("Ajustes, NDCG@10 de cada modelo solo")
    mejor = {}
    for nombre, grilla in {"EASE": [(x,) for x in (200, 500, 1000, 2000, 5000)],
                           "SVD": [(x,) for x in (8, 16, 32, 64, 128, 256, 512)]}.items():
        mejor[nombre] = max(grilla, key=lambda a: probar(nombre, *a))
    # ALS tiene tres ajustes: primero los dos pesos con d=64, después el tamaño y otra vez la regularización
    a0, reg = max([(a, r) for a in (0.03, 0.1, 0.3, 1.0) for r in (0.003, 0.01, 0.03, 0.1)], key=lambda p: probar("ALS", 64, *p))
    mejor["ALS"] = max([(d, a0, r) for d in (32, 128, 256) for r in (reg / 2, reg, reg * 2)] + [(64, a0, reg)], key=lambda a: probar("ALS", *a))
    # El mejor quedó en el borde (a0 = 1): se prueba más allá, y las otras zonas buenas con más tamaño
    extra = [(128, *p) for p in ((0.1, 0.005), (0.1, 0.01), (0.3, 0.005), (3.0, 0.001), (3.0, 0.002), (10.0, 0.0005),
                                  (0.2, 0.006), (0.5, 0.004))] + [(256, 0.3, 0.005), (256, 0.1, 0.01)]
    mejor["ALS"] = max(extra + [mejor["ALS"]], key=lambda a: probar("ALS", *a))
    ELEGIDOS.write_text(json.dumps(mejor))
elegidos = json.loads(ELEGIDOS.read_text())
print(f"\nAjustes elegidos en 2022: {elegidos}")

ar = catalogo_argentino()
F = {n: MODELOS[n](*a) for n, a in elegidos.items()}
B = ease(G, 1000)
est = lambda a, b: np.maximum(bloque(w, a, b) @ B, 1e-6) * p90**2
n_est = lugares(1, 4)
for titulo, mas in (("Todas las películas", np.ones(N_ITEMS, bool)), ("Catálogo argentino", ar)):
    r = rel & mas
    U = np.flatnonzero(r.sum(1) > 0)
    solo = lambda S, m: np.where(m, S, -1e9)
    rival = ndcg(top(lambda a, b: np.tile(solo(p90, mas), (b - a, 1))), r)
    estrenos = top(lambda a, b: solo(est(a, b), mas & reciente))
    L = {}
    for n, f in F.items():
        L[n, "solo"] = top(lambda a, b: solo(f(a, b), mas))
        L[n, "lista"] = armar({"estrenos": estrenos, "personal": L[n, "solo"]}, n_est)
    print(f"\n=== {titulo}, {ANIO}: {len(U)} usuarios | rival {rival.mean():.4f} ===")
    for forma in ("solo", "lista"):
        e0 = ndcg(L["EASE", forma], r)
        for n in F:
            l = L[n, forma]; x = ndcg(l, r); hits = np.take_along_axis(r, l, 1)[U].sum(1)
            print(f"{forma:5s} {n:4s} {x.mean():.4f} | vs rival {ic(x - rival)} | vs EASE {ic(x - e0)} | precision {hits.mean() / 10:.4f} | "
                  f"recall {(hits / r[U].sum(1)).mean():.4f} | cobertura {len(np.unique(l[U])) / mas.sum():.1%}", flush=True)
