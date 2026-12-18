"""Tabla final de la validación (punto 3 de la consigna).

Filas: la popularidad histórica (la de la clase), la popularidad de los últimos 90 días (el rival elegido),
el SVD de la clase ajustado, EASE solo y la lista elegida (1 a 4 estrenos según el historial y el resto de EASE).
Columnas, como en la clase: precision@10, recall@10, NDCG@10 con su intervalo de 95% (bootstrap de usuarios),
la diferencia con el rival usuario por usuario, cobertura (parte de las películas candidatas que aparece en
alguna lista) y novedad (-log2 de la parte de usuarios de entrenamiento que vio cada película, promedio de la lista).
Se mide con todas las películas y, como control, solo con el catálogo de Netflix Argentina.

Es la configuración final: EASE aprende de todos los usuarios. Se elige con 2022 y se repite con 2021.
2023 es la prueba final y se corrió una sola vez, con PRUEBA_FINAL=1 (salida en docs/resultados/prueba_final_2023.txt).

  En PowerShell:  $env:N_USUARIOS="todos"; python scripts/prototipos/24_tabla_final.py
  Para 2021:      $env:N_USUARIOS="todos"; $env:ANIO=2021; python scripts/prototipos/24_tabla_final.py
"""
import os

import numpy as np

from comun import ANIO, K, N_ITEMS, bloque, ease, ent, entren_u, ic, ii, items, ndcg, top
from lista import armar, catalogo_argentino, lugares, p90, reciente, rel
from modelos import G, MODELOS, w

rng = np.random.default_rng(3)
coma = lambda x, d=4: f"{x:.{d}f}".replace(".", ",")
B = ease(G, 1000)
svd = MODELOS["SVD"](32)
personal = lambda a, b: bloque(w, a, b) @ B
historica = ent["movieId"].value_counts().reindex(items).fillna(0).to_numpy()
novedad = -np.log2(np.maximum(np.bincount(ii, minlength=N_ITEMS), 1) / len(entren_u))   # ii: una fila por usuario y película


def listas(m):
    solo = lambda S: np.where(m, S, -1e9)
    P = {"estrenos": top(lambda a, b: solo(np.where(reciente, np.maximum(personal(a, b), 1e-6) * p90**2, -1e9))),
         "personal": top(lambda a, b: solo(personal(a, b)))}
    return {"Popularidad histórica (clase)": top(lambda a, b: np.tile(solo(historica), (b - a, 1))),
            "**Popularidad de los últimos 90 días (rival)**": top(lambda a, b: np.tile(solo(p90.astype(float)), (b - a, 1))),
            "SVD de la clase, 32 ejes": top(lambda a, b: solo(svd(a, b))),
            "EASE solo": P["personal"],
            "**Lista elegida: estrenos según el historial + EASE**": armar(P, lugares(1, 4))}


def intervalo(x):
    m = x[rng.integers(0, len(x), (1000, len(x)))].mean(1)
    return f"{coma(x.mean())} [{coma(np.percentile(m, 2.5))}; {coma(np.percentile(m, 97.5))}]"


def tabla(titulo, m):
    r = rel & m
    U = r.sum(1) > 0
    L = listas(m)
    riv = ndcg(L["**Popularidad de los últimos 90 días (rival)**"], r)
    print(f"\n#### {titulo}, {ANIO}: {U.sum()} usuarios, {m.sum()} películas candidatas, EASE con {len(entren_u)} usuarios\n")
    print("| | Precision@10 | Recall@10 | NDCG@10 [IC 95%] | Diferencia con el rival [IC 95%] | Cobertura | Novedad |")
    print("|---|---|---|---|---|---|---|")
    for nombre, l in L.items():
        aciertos = np.take_along_axis(r, l, 1).sum(1)[U]
        x = ndcg(l, r)
        dif = "—" if "rival" in nombre else ic(x - riv).replace(".", ",")
        print(f"| {nombre} | {coma(aciertos.mean() / K)} | {coma((aciertos / r.sum(1)[U]).mean())} | {intervalo(x)} | {dif} | "
              f"{coma(100 * len(np.unique(l[U])) / m.sum(), 1)}% | {coma(novedad[l[U]].mean(), 2)} |", flush=True)


print(f"N_USUARIOS={os.environ.get('N_USUARIOS', '50.000')}")
tabla("Todas las películas (las 4.000 más calificadas)", np.ones(N_ITEMS, bool))
tabla("Solo el catálogo de Netflix Argentina", catalogo_argentino())
