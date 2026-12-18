"""Prototipo de diseño: la regla concreta de estrenos según el historial.

La lista de 10 se arma en tres partes: estrenos, populares ahora y personales.
La cantidad de estrenos es la parte de estrenos en los últimos 20 gustos del usuario
(3 de 10 -> 3 lugares), con un mínimo y un máximo. Se prueba además:
  - en otro año (ANIO=2021), porque los ajustes se miraron en 2022;
  - sin contar el estreno más popular, por si todo depende de un solo éxito;
  - dentro del catálogo de Netflix Argentina.

  python scripts/prototipos/10_estrenos_segun_historial.py
  ANIO=2021 python scripts/prototipos/10_estrenos_segun_historial.py
"""
import numpy as np
import pandas as pd

from comun import ANIO, CORTE, ENTRADAS, K, N_ITEMS, bloque, ease, ent, gram, ic, ii, items, ndcg, top, ui
from lista import armar, catalogo_argentino, g, lugares, n_u, p90, rasgo, reciente, rel, titulos

rng = np.random.default_rng(1)
w = ENTRADAS["solo >= 4"]
B = ease(gram(w), 1000)


def listas(mascara):
    solo = lambda S, m: np.where(m, S, -1e9)
    pop = lambda a, b: np.maximum(bloque(w, a, b) @ B, 1e-6) * p90**2
    return {"rival": top(lambda a, b: np.tile(solo(p90, mascara), (b - a, 1))),
            "estrenos": top(lambda a, b: solo(pop(a, b), mascara & reciente)),
            "populares": top(lambda a, b: solo(pop(a, b), mascara)),
            "personal": top(lambda a, b: solo(bloque(w, a, b) @ B, mascara))}


def evaluar(P, rel, titulo, politicas, n_peliculas=N_ITEMS):
    U = np.flatnonzero(rel.sum(1) > 0)
    grupo = pd.qcut(pd.Series(rasgo[U]).rank(method="first"), 5, labels=False).to_numpy()
    riv = ndcg(P["rival"], rel)
    print(f"\n=== {titulo}: {len(U)} usuarios | rival {riv.mean():.4f} ===")
    base = ndcg(armar(P, np.zeros(n_u, int), 5), rel)
    uno = ndcg(armar(P, np.ones(n_u, int), 0), rel)
    for nombre, (n_est, n_pop) in politicas.items():
        l = armar(P, n_est, n_pop); x = ndcg(l, rel)
        azar = "" if np.ptp(n_est) == 0 else " | vs al azar " + ic(x - np.mean([ndcg(armar(P, rng.permutation(n_est), n_pop), rel) for _ in range(5)], axis=0))
        print(f"{nombre:38s} {x.mean():.4f} | vs rival {ic(x - riv)} | vs 5+5 {ic(x - base)} | vs 1 estreno fijo {ic(x - uno)} | cobertura {len(np.unique(l[U])) / n_peliculas:.1%} | "
              f"estrenos en la lista {[round(float(reciente[l[U][grupo == q]].sum(1).mean()), 1) for q in range(5)]} | vs rival por grupo {[round(float((x - riv)[grupo == q].mean()), 3) for q in range(5)]}{azar}")


fijo = lambda m: np.full(n_u, m)
politicas = {"5 + 5 (lo que había)": (fijo(0), 5)}
for n_pop in (0, 2, 3, 4):
    for nombre, n_est in {"1 estreno fijo": fijo(1), "2 estrenos fijos": fijo(2), "3 estrenos fijos": fijo(3),
                          "estrenos 0 a 4": lugares(0, 4), "estrenos 1 a 3": lugares(1, 3), "estrenos 1 a 4": lugares(1, 4), "estrenos 1 a 5": lugares(1, 5)}.items():
        politicas[f"{nombre}, {n_pop} populares"] = (n_est, n_pop)

P = listas(np.ones(N_ITEMS, dtype=bool))
print(f"Estrenos entre las 4.000: {reciente.sum()} | lugares con 1 a 4: {np.bincount(lugares(1, 4))[1:]} usuarios con 1, 2, 3 y 4")
mas = np.where(reciente, p90, 0).argmax()
evaluar(P, rel, f"Todas las películas, {ANIO}", politicas)

clave = {k: politicas[k] for k in politicas if k.startswith("5 + 5") or k.endswith((" 0 populares", " 3 populares"))}
sin = np.arange(N_ITEMS) != mas
evaluar(listas(sin), rel & sin, f"Sin {titulos[items[mas]]}", clave)

ar = catalogo_argentino()
print(f"\nCatálogo argentino: {ar.sum()} películas, {(ar & reciente).sum()} estrenos")
if (ar & reciente).sum() >= K:
    evaluar(listas(ar), rel & ar, "Catálogo argentino", clave, ar.sum())

# ¿La lista se sigue adaptando a lo conocidos que son los gustos? (decisión 3, misma medida que 08_actualidad.py)
p365 = ent[ent["timestamp"] >= CORTE - 365 * 86400]["movieId"].value_counts().reindex(items).fillna(0).to_numpy() + 1
nov, top100 = -np.log2(p365), np.isin(np.arange(N_ITEMS), np.argsort(-p365)[:100])
n_g = np.bincount(ui[g], minlength=n_u)
conocido = np.bincount(ui[g], nov[ii[g]], minlength=n_u) / np.maximum(n_g, 1)
U = np.flatnonzero((rel.sum(1) > 0) & (n_g >= 5))
grupo = pd.qcut(conocido[U], 5, labels=False)
rango = lambda a: pd.Series(a).rank()
x_riv = ndcg(P["rival"], rel)
pos = np.searchsorted(np.flatnonzero(rel.sum(1) > 0), U)
print("\nAdaptación a lo conocidos que son los gustos")
for nombre in ("5 + 5 (lo que había)", "estrenos 1 a 4, 0 populares"):
    l = armar(P, *politicas[nombre]); dif = (ndcg(l, rel) - x_riv)[pos]
    print(f"{nombre:30s} correlación {np.corrcoef(rango(conocido[U]), rango(nov[l[U]].mean(1)))[0, 1]:.2f} | entre las 100 más vistas {top100[l[U]].sum(1).mean():.1f} | "
          f"vs rival por grupo {[round(float(dif[grupo == q].mean()), 3) for q in range(5)]}")
