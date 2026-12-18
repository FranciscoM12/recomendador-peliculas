"""Ejemplos concretos: qué le gustaba a un usuario, qué le recomienda cada lista y qué le gustó en 2022.

Elige tres usuarios al azar, uno por cada nivel de gusto por los estrenos (1, 2 o 3, y 4 lugares).
Solo mira el pasado para recomendar; las notas de 2022 se muestran para ver los aciertos.

  python scripts/prototipos/16_ejemplos.py
"""
import numpy as np

from comun import ANIO, K, N_ITEMS, bloque, e, ease, gram, ii, items, nota, ui, ENTRADAS
from lista import lugares, p90, rasgo, reciente, rel, titulos

w = ENTRADAS["solo >= 4"]
B = ease(gram(w), 1000)
n_est = lugares(1, 4)
rng = np.random.default_rng(7)
ts = e["timestamp"].to_numpy()
tit = lambda i: titulos[items[i]]


def primeros(S, k=K):
    return list(np.argsort(-S)[:k])


def ejemplo(u):
    S = (bloque(w, u, u + 1) @ B)[0]
    visto = bloque(np.ones_like(nota), u, u + 1)[0] > 0
    S[visto] = -np.inf
    estrenos = primeros(np.where(reciente & ~visto, np.maximum(S, 1e-6) * p90**2, -np.inf), n_est[u])
    lista = estrenos + [i for i in primeros(S, 2 * K) if i not in estrenos][:K - len(estrenos)]
    rival = primeros(np.where(visto, -np.inf, p90.astype(float)))

    mios = np.flatnonzero((ui == u) & (nota >= 4))
    ultimos = ii[mios[np.argsort(ts[mios])][-8:][::-1]]
    gusto = np.flatnonzero(rel[u])
    print(f"\n{'=' * 90}\nUsuario {u}: {len(mios)} películas con nota >= 4 antes de {ANIO} | "
          f"estrenos en sus últimos 20 gustos: {rasgo[u]:.0%} -> {n_est[u]} lugar(es) de estreno")
    print("Últimas que le gustaron:", "; ".join(tit(i) for i in ultimos))
    print(f"\n{'Lista nuestra':58s} {'Rival (popular 90 días)'}")
    for n, (a, b) in enumerate(zip(lista, rival), 1):
        marca = lambda i: ("✓ " if rel[u, i] else "  ") + tit(i)
        tipo = "[estreno] " if n <= len(estrenos) else ""
        print(f"{n:2d}. {(tipo + marca(a))[:54]:56s} {marca(b)[:50]}")
    aciertos = lambda l: sum(rel[u, i] for i in l)
    print(f"\nAciertos: nuestra {aciertos(lista)} de 10 | rival {aciertos(rival)} de 10 | "
          f"le gustaron {len(gusto)} de las {N_ITEMS} en {ANIO}")
    no_vistas = [tit(i) for i in gusto if i not in lista][:6]
    print("Otras que le gustaron en", ANIO, "y ninguna lista mostró:", "; ".join(no_vistas))


cand = np.flatnonzero((rel.sum(1) >= 5) & (np.bincount(ui[nota >= 4], minlength=len(rasgo))[:len(rasgo)] >= 30))
for grupo in ([1], [2, 3], [4]):
    ejemplo(rng.choice(cand[np.isin(n_est[cand], grupo)]))
