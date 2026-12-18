"""Prototipo de diseño: ¿qué cuenta como "le gustó"?

Dos preguntas distintas:
  1. Objetivo: qué consideramos un acierto (es una definición; acá solo se mira
     cuánto cambia el problema y si cambia el modelo ganador).
  2. Entrada: qué parte del historial conviene darle al modelo (se puede medir).

Entrena con todo lo anterior a 2022 y valida con 2022. El año 2023 NO se toca:
queda reservado para la prueba final.

  python scripts/prototipos/01_que_es_gustar.py
"""
import numpy as np
import pandas as pd

from comun import (DEFINICIONES, ENTRADAS, LAMBDAS, N_ITEMS, bloque, ease, ent, eval_u, gram,
                   ic, ndcg, popularidad, top, v, vi, vu)

# --- 1a. Cuánto varía cada definición entre usuarios
print("== % de las notas de cada usuario que cuentan como 'le gustó' (entrenamiento) ==")
for nombre, f in DEFINICIONES.items():
    p = f(ent).groupby(ent["userId"]).mean() * 100
    print(f"{nombre:26s} p10 {p.quantile(.1):4.0f}% | mediana {p.median():4.0f}% | p90 {p.quantile(.9):4.0f}%"
          f" | usuarios con 0%: {(p == 0).mean():.1%} | con 100%: {(p == 100).mean():.1%}")
a, b = ent["rating"] >= 4, ent["rating"] > ent["media"]
print(f"'>= 4' y 'sobre su promedio' coinciden en {(a == b).mean():.1%} de las notas")

listas = {"Popularidad histórica": popularidad(0),
          "Popularidad de 2021": popularidad(pd.Timestamp("2021-01-01").timestamp())}
rel4 = np.zeros((len(eval_u), N_ITEMS), dtype=bool)
m4 = v["rating"].to_numpy() >= 4
rel4[vu[m4], vi[m4]] = True
print("\n== NDCG@10 (acierto = nota >= 4) según lambda ==")
for nombre, w in ENTRADAS.items():
    G, pruebas = gram(w), {}
    for lam in LAMBDAS:
        B = ease(G, lam)
        pruebas[lam] = top(lambda d, h: bloque(w, d, h) @ B)
    puntos = {lam: ndcg(l, rel4).mean() for lam, l in pruebas.items()}
    mejor = max(puntos, key=puntos.get)
    print(f"{nombre:24s}", "  ".join(f"{lam}: {x:.4f}" for lam, x in puntos.items()), f" -> {mejor}")
    listas[f"EASE, {nombre}"] = pruebas[mejor]

tabla, usuarios_por = {}, {}
for nombre, f in DEFINICIONES.items():
    rel = np.zeros((len(eval_u), N_ITEMS), dtype=bool)
    m = f(v).to_numpy()
    rel[vu[m], vi[m]] = True
    tabla[nombre] = {k: ndcg(l, rel) for k, l in listas.items()}
    usuarios_por[nombre] = (rel.sum(1) > 0).sum()
print("\n== NDCG@10 en 2022. Filas: modelo. Columnas: qué cuenta como acierto ==")
print(pd.DataFrame({n: {k: x.mean() for k, x in t.items()} for n, t in tabla.items()}).round(4).to_string())
print("usuarios evaluados:", usuarios_por)

t = tabla["Nota >= 4"]
print("\n== Diferencias con IC 95%, acierto = nota >= 4 ==")
ref = t["EASE, todo lo visto"]
print("EASE todo lo visto - Popularidad de 2021:", ic(ref - t["Popularidad de 2021"]))
for k in ["EASE, solo >= 4", "EASE, sobre su promedio", "EASE, todo, pesado por nota"]:
    print(f"{k} - EASE todo lo visto:", ic(t[k] - ref))

g = t["EASE, sobre su promedio"] - t["EASE, solo >= 4"]
print("EASE sobre su promedio - EASE solo >= 4:", ic(g))
