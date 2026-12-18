"""Prototipo de diseño: ¿combinar EASE y ALS acierta más que EASE solo?

Los puntajes de cada modelo están en escalas distintas, así que primero se llevan a la
misma escala para cada usuario (media 0, desvío 1) y después se promedian:
  (1 - peso) * EASE + peso * ALS
El peso se elige en 2022 y se usa sin cambios en 2021. Correr primero 2022.

  python scripts/prototipos/12_combinar.py --prueba     # ALS chico, menos de 2 minutos, no guarda nada
  python scripts/prototipos/12_combinar.py              # 2022
Para 2021, en PowerShell:  $env:ANIO=2021; python scripts/prototipos/12_combinar.py; Remove-Item Env:ANIO
En Mac o Linux:            ANIO=2021 python scripts/prototipos/12_combinar.py
"""
import json
import sys
import time
from pathlib import Path

import numpy as np

from comun import ANIO, N_ITEMS, bloque, ease, ic, ndcg, top
from lista import armar, catalogo_argentino, lugares, p90, reciente, rel
from modelos import G, modelo_als, modelo_ease, w

PRUEBA = "--prueba" in sys.argv
AQUI = Path(__file__).parent
PESO = AQUI / "12_peso_elegido.json"
elegidos = json.loads((AQUI / "11_ajustes_elegidos.json").read_text())

t = time.time()
f_ease = modelo_ease(*elegidos["EASE"])
f_als = modelo_als(32, 0.3, 0.005, vueltas=3) if PRUEBA else modelo_als(*elegidos["ALS"])
print(f"Entrenar los dos: {time.time() - t:.0f} s", flush=True)

ar, todas = catalogo_argentino(), np.ones(N_ITEMS, bool)
B = ease(G, 1000)
n_est = lugares(1, 4)
escala = lambda S: (S - S.mean(1, keepdims=True)) / S.std(1, keepdims=True)


def listas(mas, pesos):
    """Para cada peso, la lista del modelo solo y la lista final con estrenos."""
    solo = lambda S, m: np.where(m, S, -1e9)
    estrenos = top(lambda a, b: solo(np.maximum(bloque(w, a, b) @ B, 1e-6) * p90**2, mas & reciente))
    out = {}
    for p in pesos:
        s = top(lambda a, b: solo((1 - p) * escala(f_ease(a, b)) + p * escala(f_als(a, b)), mas))
        out[p] = {"solo": s, "lista": armar({"estrenos": estrenos, "personal": s}, n_est)}
    return out


if ANIO == 2022:
    pesos = [round(x / 10, 1) for x in range(11)]
    L = listas(todas, pesos)
    print("\nPeso de ALS (0 = solo EASE, 1 = solo ALS), NDCG@10 en 2022\n peso   solo    lista")
    for p in pesos:
        print(f"  {p:.1f}  {ndcg(L[p]['solo'], rel).mean():.4f}  {ndcg(L[p]['lista'], rel).mean():.4f}")
    peso = max(pesos, key=lambda p: ndcg(L[p]["lista"], rel).mean())
    if not PRUEBA:
        PESO.write_text(json.dumps(peso))
elif PESO.exists():
    peso = json.loads(PESO.read_text())
else:
    raise SystemExit("Falta el peso elegido: correr primero sin ANIO (2022)")

print(f"\nPeso de ALS elegido en 2022: {peso}")
for titulo, mas in (("Todas las películas", todas), ("Catálogo argentino", ar)):
    r = rel & mas
    U = np.flatnonzero(r.sum(1) > 0)
    rival = ndcg(top(lambda a, b: np.tile(np.where(mas, p90, -1e9), (b - a, 1))), r)
    L = listas(mas, sorted({0, peso, 1}))
    print(f"\n=== {titulo}, {ANIO}: {len(U)} usuarios | rival {rival.mean():.4f} ===")
    for forma in ("solo", "lista"):
        e0 = ndcg(L[0][forma], r)
        for p, l in L.items():
            x = ndcg(l[forma], r)
            nombre = {0: "EASE", 1: "ALS"}.get(p, "combinado")
            print(f"{forma:5s} {nombre:9s} {x.mean():.4f} | vs rival {ic(x - rival)} | vs EASE {ic(x - e0)} | "
                  f"cobertura {len(np.unique(l[forma][U])) / mas.sum():.1%}", flush=True)
