"""Prototipo de diseño: el usuario nuevo y la pantalla tipo Tinder (idea 1 de docs/ideas.md).

Los usuarios evaluados se tratan como nuevos. EASE se entrena sin ellos. Su historial real
anterior al corte decide qué responderían a cada tarjeta:
  nota >= 4 -> "me gustó" | nota <= 2,5 -> "no me gustó" | 3 o 3,5 -> sin señal | sin nota -> "no la vi".

Dos escenarios:
  1. Usuario totalmente nuevo: las tarjetas salen de las 4.000 películas. Solo sabemos qué vio
     por lo que responde.
  2. Usuario con historial de visionado en Netflix pero sin notas (la idea 1 tal cual): las
     tarjetas salen de lo que ya vio, y sabemos todo lo que vio (no se le recomienda de nuevo).
Orden de las tarjetas: más populares, al azar, más informativas (muy vistas y que dividen
opiniones) y, en el escenario 2, las vistas más recientes.

La lista es la de siempre (1 a 4 estrenos y el resto de EASE). La cantidad de estrenos sale de
las respuestas (con pocas, se acerca a la media). El rival sabe lo mismo que nuestra lista sobre
qué vio el usuario. "Me gustó"/"no me gustó" usan el alfa de 18_notas_bajas.py si existe.

  python scripts/prototipos/19_tinder.py
  En PowerShell, para 2021:  $env:ANIO=2021; python scripts/prototipos/19_tinder.py
"""
import json
import os
from pathlib import Path

import numpy as np
import pandas as pd

from comun import ANIO, K, N_ITEMS, bloque, e, ease, entren_u, ic, ii, ndcg, nota, ui
from lista import estreno, n_u, p90, reciente, rel

rng = np.random.default_rng(5)
archivo_alfa = Path(__file__).with_name("18_alfa_elegido.json")
alfa = json.loads(archivo_alfa.read_text())[0] if archivo_alfa.exists() else 0
alfa = float(os.environ.get("ALFA", alfa))              # ALFA=0 ignora los "no me gustó"
CANTIDADES = (5, 10, 20, 40)
MIN_GUSTOS = int(os.environ.get("MIN_GUSTOS", 20))       # con menos gustos, los estrenos son los más populares

# --- EASE sin los usuarios evaluados (son las primeras n_u filas)
pos = (nota >= 4).astype("float32")
G = np.zeros((N_ITEMS, N_ITEMS))
for d in range(n_u, len(entren_u), 5000):
    X = bloque(pos, d, min(d + 5000, len(entren_u)))
    G += X.T @ X
B = ease(G, 1000)

# --- Lo que sabemos de cada usuario evaluado (para simular sus respuestas)
m = ui < n_u
R = np.zeros((n_u, N_ITEMS), "float32"); R[ui[m], ii[m]] = nota[m]
T = np.zeros((n_u, N_ITEMS)); T[ui[m], ii[m]] = e["timestamp"].to_numpy()[m]
anio_nota = pd.to_datetime(e["timestamp"].to_numpy()[m], unit="s").year.to_numpy()
NUEVA = np.zeros((n_u, N_ITEMS), bool); NUEVA[ui[m], ii[m]] = anio_nota - estreno[ii[m]] <= 2
vio = R > 0
gusto, disgusto = R >= 4, (R > 0) & (R <= 2.5)
media_nuevas = NUEVA[gusto].mean()
U = np.flatnonzero(rel.sum(1) > 0)

# --- Orden de las tarjetas, igual para todos
vistas = np.zeros(N_ITEMS); gustos = np.zeros(N_ITEMS); bajas = np.zeros(N_ITEMS)
for d in range(n_u, len(entren_u), 5000):
    h = min(d + 5000, len(entren_u))
    vistas += (bloque(np.ones_like(nota), d, h) > 0).sum(0)
    gustos += (bloque(pos, d, h) > 0).sum(0)
    bajas += (bloque((nota <= 2.5).astype("float32"), d, h) > 0).sum(0)
q = (gustos + 1) / (gustos + bajas + 2)                  # de los que opinan, cuántos dicen "me gustó"
divide = -(q * np.log(q) + (1 - q) * np.log(1 - q))     # máxima cuando la opinión está partida
PUNTAJE = {"populares": vistas, "al azar": rng.random(N_ITEMS), "informativas": vistas * divide}


def lista(X, conocido):
    """Lista final con el historial X (respuestas) y sin las películas que sabemos que vio."""
    S = X @ B
    # Cantidad de estrenos: parte de estrenos en sus últimos 20 gustos (con pocos, se acerca a la media)
    orden_g = np.argsort(-np.where(X > 0, T, -np.inf), 1)[:, :20]
    ult = np.take_along_axis(X > 0, orden_g, 1)
    n_g = ult.sum(1)
    rasgo = ((np.take_along_axis(NUEVA, orden_g, 1) & ult).sum(1) + 5 * media_nuevas) / (n_g + 5)
    n_est = np.clip(np.rint(10 * rasgo), 1, 4).astype(int)
    # Estrenos: la regla con 20 gustos o más; con menos, los más populares
    pocos = ((X > 0).sum(1) < MIN_GUSTOS)[:, None]
    est = np.where(reciente & ~conocido, np.where(pocos, p90**2, np.maximum(S, 1e-6) * p90**2), -np.inf)
    per = np.where(conocido, -np.inf, S + 1e-6 * p90 / p90.max())      # si EASE no distingue, desempata la popularidad
    E = np.argsort(-est, 1)[:, :4]
    P = np.argpartition(-per, 2 * K, 1)[:, :2 * K]
    P = np.take_along_axis(P, np.argsort(-np.take_along_axis(per, P, 1), 1), 1)
    out = np.empty((n_u, K), int)
    for u in range(n_u):
        l = list(E[u, :n_est[u]])
        out[u] = l + [i for i in P[u] if i not in l][:K - len(l)]
    return out


def rival(conocido):
    return np.argsort(-np.where(conocido, -np.inf, p90.astype(float)), 1)[:, :K]


def respuestas(tarjetas):
    """Historial que deja el Tinder: +1 me gustó, -alfa no me gustó, sobre las tarjetas mostradas."""
    M = np.zeros((n_u, N_ITEMS), bool)
    np.put_along_axis(M, tarjetas, True, 1)
    X = (gusto & M).astype("float32") - alfa * (disgusto & M)
    return X, M


def linea(nombre, l, riv, ref, extra=""):
    x, xr = ndcg(l, rel), ndcg(riv, rel)
    print(f"  {nombre:34s} {x.mean():.4f} | vs rival {ic(x - xr)} | vs historial completo {ic(x - ref)}{extra}", flush=True)


print(f"\n{ANIO}: {len(U)} usuarios evaluados, entrenando con los otros {len(entren_u) - n_u} | alfa de 'no me gustó' {alfa}")
ref = ndcg(lista(np.where(gusto, 1, 0).astype("float32") - alfa * disgusto, vio), rel)
print(f"Con su historial completo de notas: {ref.mean():.4f} | rival sabiendo todo lo que vio: {ndcg(rival(vio), rel).mean():.4f}")

print("\n=== Escenario 1: usuario totalmente nuevo (tarjetas del catálogo) ===")
nada = np.zeros((n_u, N_ITEMS), bool)
linea("Sin tarjetas (lista = popularidad)", lista(np.zeros((n_u, N_ITEMS), "float32"), nada), rival(nada), ref)
for orden, P in PUNTAJE.items():
    tarjetas_g = np.argsort(-P)
    for n in CANTIDADES:
        X, M = respuestas(np.tile(tarjetas_g[:n], (n_u, 1)))
        conocido = M & vio                               # solo sabemos qué vio por lo que respondió
        extra = f" | respondió 'la vi' a {(M & vio).sum(1).mean():.1f}, le gustaron {(X > 0).sum(1).mean():.1f}"
        linea(f"{orden}, {n} tarjetas", lista(X, conocido), rival(conocido), ref, extra)

print("\n=== Escenario 2: con historial de visionado, sin notas (tarjetas de lo que vio) ===")
print("Todo lo visto vale +1; las tarjetas lo corrigen: me gustó +1, 3 o 3,5 -> 0, no me gustó -> -alfa")
l0 = lista(vio.astype("float32"), vio)
linea("Sin tarjetas: todo lo visto vale +1", l0, rival(vio), ref)
base = ndcg(l0, rel)
for orden, P in {**PUNTAJE, "más recientes": None}.items():
    puntaje = T if P is None else np.tile(P, (n_u, 1))
    elegibles = np.where(vio, puntaje, -np.inf)
    for n in CANTIDADES + (100,):
        M = np.zeros((n_u, N_ITEMS), bool)
        np.put_along_axis(M, np.argsort(-elegibles, 1)[:, :n], True, 1)
        M &= vio
        X = np.where(M, gusto.astype("float32") - alfa * disgusto, vio.astype("float32"))
        l = lista(X, vio)
        linea(f"{orden}, {n} tarjetas", l, rival(vio), ref,
              f" | vs sin tarjetas {ic(ndcg(l, rel) - base)} | corrigió {(M & ~gusto).sum(1).mean():.1f} de {vio.sum(1).mean():.0f} vistas")
