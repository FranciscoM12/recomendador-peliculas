"""Prototipo de diseño: arranque en frío de películas. ¿Cómo elegir estrenos que nadie calificó?

Los estrenos de la prueba (hasta 2 años de estrenados) se tratan como nuevos: se borran sus
notas del entrenamiento, salvo las de sus primeros D días en MovieLens (desde su primera nota).
Así una película que arranca con mucho público junta más notas que una que no. Se borran para todos,
también del historial de cada usuario, porque una película nueva no la vio nadie todavía.
Con eso se entrena EASE, se calcula la popularidad de 90 días y se arma la lista
(1 a 4 estrenos según el historial y el resto de EASE). Cambia solo cómo se ordenan los estrenos:
  - al azar (piso);
  - por parecido de contenido con lo que le gustó al usuario (géneros, TF-IDF, embeddings);
  - con D días: EASE × popularidad^2 (la regla actual), solo popularidad, y contenido × popularidad^2.
    La popularidad de un estreno es cuántas notas de 4 o más juntó en esos D días.
Referencia: la lista actual, con todas las notas.

  python scripts/prototipos/17_frio_titulos.py
  En PowerShell, para 2021:  $env:ANIO=2021; python scripts/prototipos/17_frio_titulos.py
"""
import numpy as np

from comun import ANIO, CORTE, ENTRADAS, N_ITEMS, bloque, e, ease, ent, gram, ic, items, ndcg, top
from contenido import PARECIDO
from lista import armar, lugares, reciente, rel, titulos

rng = np.random.default_rng(3)
w = ENTRADAS["solo >= 4"]
n_est = lugares(1, 4)
est_ids = items[reciente]
U = np.flatnonzero(rel.sum(1) > 0)

dias = ((ent["timestamp"] - ent.groupby("movieId")["timestamp"].transform("min")) / 86400).to_numpy()   # desde su primera nota
es_est = ent["movieId"].isin(est_ids).to_numpy()
pos_e = ent.index.get_indexer(e.index)                 # filas de e (los 50.000 usuarios) dentro de ent

mas_popular = np.flatnonzero(reciente)[np.argmax([(ent["movieId"] == m).sum() for m in est_ids])]
print(f"{reciente.sum()} estrenos entre las {N_ITEMS} | el más calificado: {titulos[items[mas_popular]]}")


def mundo(D):
    """EASE, popularidad y lista personal cuando cada estreno tiene solo sus primeros D días de notas."""
    queda = ~es_est | (dias < D)
    w_N = w * queda[pos_e]
    B = ease(gram(w_N), 1000)
    gusta = (ent["rating"] >= 4).to_numpy()
    d90 = ent[queda & (ent["timestamp"] >= CORTE - 90 * 86400).to_numpy() & gusta]
    p90 = d90["movieId"].value_counts().reindex(items).fillna(0).to_numpy() + 1
    if np.isfinite(D):                                 # estrenos: lo que juntaron en sus primeros D días
        p_est = ent[queda & es_est & gusta]["movieId"].value_counts().reindex(items).fillna(0).to_numpy() + 1
        p90 = np.where(reciente, p_est, p90)
    personal = top(lambda a, b: bloque(w_N, a, b) @ B)
    return w_N, B, p90, personal


def evaluar(nombre, estrenos, personal, ref=None, azar=None, cuantos=None):
    cuantos = n_est if cuantos is None else cuantos
    l = armar({"estrenos": estrenos, "personal": personal}, cuantos)
    x = ndcg(l, rel)
    lug = [rel[u, estrenos[u, :cuantos[u]]].sum() for u in U]
    sin = [rel[u, [i for i in estrenos[u, :cuantos[u]] if i != mas_popular]].sum() for u in U]
    linea = f"  {nombre:32s} {x.mean():.4f} | aciertos en lugares de estreno {np.mean(lug):.3f} (sin el más calificado {np.mean(sin):.3f})"
    if azar is not None:
        linea += f" | vs azar {ic(x - azar)}"
    if ref is not None:
        linea += f" | vs con todas las notas {ic(x - ref)}"
    print(linea, flush=True)
    return x


solo_est = lambda S: np.where(reciente, S, -1e9)
print(f"\n=== {ANIO}: {len(U)} usuarios | NDCG@10 de la lista y aciertos por usuario en los lugares de estreno ===")
_, B, p90, personal = mundo(np.inf)
ref = evaluar("Con todas las notas (actual)", top(lambda a, b: solo_est(np.maximum(bloque(w, a, b) @ B, 1e-6) * p90**2)), personal)

for N in (0, 7, 30):
    w_N, B, p90, personal = mundo(N)
    print(f"\nCada estreno con sus primeros {N} días de notas ({(p90[reciente] - 1).sum():.0f} notas de 4 o más entre los {reciente.sum()})")
    azar = np.mean([ndcg(armar({"estrenos": top(lambda a, b: solo_est(rng.random((b - a, N_ITEMS)))), "personal": personal}, n_est), rel)
                    for _ in range(5)], axis=0)
    print(f"  {'Al azar (5 sorteos)':32s} {azar.mean():.4f}")
    riv = ndcg(top(lambda a, b: np.tile(p90.astype(float), (b - a, 1))), rel)
    print(f"  {'Rival que tampoco los conoce':32s} {riv.mean():.4f} | vs azar {ic(riv - azar)}")
    evaluar("Sin lugares de estreno (todo EASE)", top(lambda a, b: solo_est(rng.random((b - a, N_ITEMS)))), personal, ref, azar, np.zeros_like(n_est))
    for n in ("géneros", "TF-IDF"):
        S = PARECIDO[n]
        evaluar(f"1 estreno para todos: {n}", top(lambda a, b: solo_est(bloque(w_N, a, b) @ S)), personal, ref, azar, np.ones_like(n_est))
    for n, S in PARECIDO.items():
        evaluar(f"Contenido: {n}", top(lambda a, b: solo_est(bloque(w_N, a, b) @ S)), personal, ref, azar)
    if N:
        evaluar("Solo popularidad", top(lambda a, b: np.tile(solo_est(p90.astype(float)), (b - a, 1))), personal, ref, azar)
        evaluar("EASE × popularidad^2 (regla)", top(lambda a, b: solo_est(np.maximum(bloque(w_N, a, b) @ B, 1e-6) * p90**2)), personal, ref, azar)
        for n in ("TF-IDF", "embedding chico"):
            S = PARECIDO[n]
            evaluar(f"Contenido ({n}) × pop^2", top(lambda a, b: solo_est(np.maximum(bloque(w_N, a, b) @ S, 1e-6) * p90**2)), personal, ref, azar)
