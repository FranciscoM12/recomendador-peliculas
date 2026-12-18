"""Prototipo de diseño: ¿EASE acierta más si aprende de todos los usuarios y no de 50.000?

Se corre con N_USUARIOS=todos. Dentro del mismo proceso se arman dos EASE:
  - con los primeros 50.000 de entren_u (los evaluados más una muestra al azar, como hasta ahora);
  - con todos los usuarios con 20 o más notas previas.
Los usuarios evaluados, los estrenos de la lista y el rival son los mismos para los dos.
Con más datos el mejor λ puede subir, así que se prueban varios. λ se elige en 2022 y se
usa sin cambios en 2021.

  En PowerShell:  $env:N_USUARIOS="todos"; python scripts/prototipos/13_todos_los_usuarios.py
  Para 2021:      $env:ANIO=2021; (lo mismo)
"""
import json
import os
import time
from pathlib import Path

import numpy as np

from comun import ANIO, N_ITEMS, bloque, ease, entren_u, ic, ndcg, top
from lista import armar, catalogo_argentino, lugares, p90, reciente, rel

assert os.environ.get("N_USUARIOS") == "todos", "Correr con N_USUARIOS=todos"
from modelos import G as G_todos, w  # noqa: E402  (con N_USUARIOS=todos, G usa a todos)

LAMBDA = Path(__file__).with_name("13_lambda_elegido.json")
N_MUESTRA = 50_000
print(f"Usuarios para entrenar: {len(entren_u)} (muestra de {N_MUESTRA})", flush=True)

G_50 = np.zeros((N_ITEMS, N_ITEMS), dtype="float64")
for d in range(0, N_MUESTRA, 5000):
    X = bloque(w, d, d + 5000)
    G_50 += X.T @ X

B0 = ease(G_50, 1000)                                  # los estrenos de la lista, como hasta ahora
estrenos_con = lambda mas: top(lambda a, b: np.where(mas & reciente, np.maximum(bloque(w, a, b) @ B0, 1e-6) * p90**2, -1e9))
n_est = lugares(1, 4)


def lista(G, lam, mas, estrenos):
    B = ease(G, lam)
    s = top(lambda a, b: np.where(mas, bloque(w, a, b) @ B, -1e9))
    return s, armar({"estrenos": estrenos, "personal": s}, n_est)


todas = np.ones(N_ITEMS, bool)
est_todas = estrenos_con(todas)
if ANIO == 2022:
    print("\nNDCG@10 de la lista según λ, 2022\n  λ       50.000   todos")
    res = {}
    for lam in (500, 1000, 2000, 3000, 5000, 10000):
        t = time.time()
        res[lam] = [ndcg(lista(G, lam, todas, est_todas)[1], rel).mean() for G in (G_50, G_todos)]
        print(f"  {lam:<6d}  {res[lam][0]:.4f}   {res[lam][1]:.4f}   ({time.time() - t:.0f} s)", flush=True)
    elegido = {"50.000": max(res, key=lambda l: res[l][0]), "todos": max(res, key=lambda l: res[l][1])}
    LAMBDA.write_text(json.dumps(elegido))
elif LAMBDA.exists():
    elegido = {k: int(v) for k, v in json.loads(LAMBDA.read_text()).items()}
else:
    raise SystemExit("Falta el λ elegido: correr primero 2022")
print(f"\nλ elegido en 2022: {elegido}")

for titulo, mas in (("Todas las películas", todas), ("Catálogo argentino", catalogo_argentino())):
    r = rel & mas
    U = np.flatnonzero(r.sum(1) > 0)
    rival = ndcg(top(lambda a, b: np.tile(np.where(mas, p90, -1e9), (b - a, 1))), r)
    est = est_todas if mas.all() else estrenos_con(mas)
    L = {"50.000": lista(G_50, elegido["50.000"], mas, est), "todos": lista(G_todos, elegido["todos"], mas, est)}
    print(f"\n=== {titulo}, {ANIO}: {len(U)} usuarios | rival {rival.mean():.4f} ===")
    for i, forma in enumerate(("solo", "lista")):
        x0 = ndcg(L["50.000"][i], r)
        for n, l in L.items():
            x = ndcg(l[i], r); hits = np.take_along_axis(r, l[i], 1)[U].sum(1)
            print(f"{forma:5s} {n:6s} {x.mean():.4f} | vs rival {ic(x - rival)} | vs 50.000 {ic(x - x0)} | precision {hits.mean() / 10:.4f} | "
                  f"recall {(hits / r[U].sum(1)).mean():.4f} | cobertura {len(np.unique(l[i][U])) / mas.sum():.1%}", flush=True)
