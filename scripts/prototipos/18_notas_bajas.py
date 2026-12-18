"""Prototipo de diseño: ¿las notas bajas, usadas como "no me gustó", mejoran a EASE?

En la decisión 2, tratar todas las notas como "la vio" empeoraba. Acá las notas bajas entran
como señal en contra: nota >= 4 vale +1, nota <= 2,5 vale -alfa y las del medio (3 y 3,5) valen 0.
Con alfa = 0 es el EASE actual. La misma entrada se usa para aprender y para el historial de
cada usuario. alfa y λ se eligen en 2022 y se usan sin cambios en 2021. Es lo que juntaría
la pantalla tipo Tinder (idea 1): "me gustó" y "no me gustó".

  python scripts/prototipos/18_notas_bajas.py
  En PowerShell, para 2021:  $env:ANIO=2021; python scripts/prototipos/18_notas_bajas.py
"""
import json
from pathlib import Path

import numpy as np

from comun import ANIO, N_ITEMS, bloque, ease, gram, ic, ndcg, nota, top, ui
from lista import armar, catalogo_argentino, lugares, n_u, p90, reciente, rel

ELEGIDO = Path(__file__).with_name("18_alfa_elegido.json")
positivo = (nota >= 4).astype("float32")
negativo = (nota <= 2.5).astype("float32")
print(f"Notas de entrenamiento: {positivo.mean():.1%} de 4 o más, {negativo.mean():.1%} de 2,5 o menos | "
      f"usuarios evaluados con alguna nota baja: {np.mean(np.bincount(ui[negativo > 0], minlength=n_u)[:n_u] > 0):.1%}")

B0 = ease(gram(positivo), 1000)                         # los estrenos, como siempre
n_est = lugares(1, 4)
solo = lambda S, m: np.where(m, S, -1e9)


def listas(alfa, lam, mas):
    entrada = positivo - alfa * negativo
    B = ease(gram(entrada), lam)
    estrenos = top(lambda a, b: solo(np.maximum(bloque(positivo, a, b) @ B0, 1e-6) * p90**2, mas & reciente))
    s = top(lambda a, b: solo(bloque(entrada, a, b) @ B, mas))
    return {"solo": s, "lista": armar({"estrenos": estrenos, "personal": s}, n_est)}


todas = np.ones(N_ITEMS, bool)
if ANIO == 2022:
    print("\nNDCG@10 de la lista, 2022\n  alfa   λ=500   λ=1000  λ=2000")
    res = {}
    for alfa in (0, 0.1, 0.25, 0.5, 1):
        fila = []
        for lam in (500, 1000, 2000):
            res[alfa, lam] = ndcg(listas(alfa, lam, todas)["lista"], rel).mean()
            fila.append(res[alfa, lam])
        print(f"  {alfa:<5}  " + "  ".join(f"{x:.4f}" for x in fila), flush=True)
    alfa, lam = max(res, key=res.get)
    ELEGIDO.write_text(json.dumps([alfa, lam]))
elif ELEGIDO.exists():
    alfa, lam = json.loads(ELEGIDO.read_text())
else:
    raise SystemExit("Falta el alfa elegido: correr primero 2022")
print(f"\nElegido en 2022: alfa {alfa}, λ {lam}")

for titulo, mas in (("Todas las películas", todas), ("Catálogo argentino", catalogo_argentino())):
    r = rel & mas
    U = np.flatnonzero(r.sum(1) > 0)
    rival = ndcg(top(lambda a, b: np.tile(solo(p90, mas), (b - a, 1))), r)
    L0, L = listas(0, 1000, mas), listas(alfa, lam, mas)
    print(f"\n=== {titulo}, {ANIO}: {len(U)} usuarios | rival {rival.mean():.4f} ===")
    for forma in ("solo", "lista"):
        x0, x = ndcg(L0[forma], r), ndcg(L[forma], r)
        print(f"{forma:5s} EASE actual {x0.mean():.4f} | con notas bajas {x.mean():.4f} | diferencia {ic(x - x0)} | "
              f"cobertura {len(np.unique(L[forma][U])) / mas.sum():.1%} (actual {len(np.unique(L0[forma][U])) / mas.sum():.1%})", flush=True)
