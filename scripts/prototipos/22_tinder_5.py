"""Prototipo de diseño: el Tinder de 5 tarjetas elegidas a propósito (versión refinada de la idea 1).

Cuatro respuestas, simuladas con las notas reales anteriores al corte:
  me encanta (4,5 o 5) | me gusta (4) | no me gusta (3,5 o menos) | no la vi / no me acuerdo (sin nota).
"Me encanta" vale PESO_ENCANTA, "me gusta" 1, y "no me gusta" saca la película de los gustos (0).
EASE se entrena sin los usuarios evaluados, que se simulan como si llegaran recién.

A. Usuario con historial de visionado y sin notas (todo lo visto vale como "le gustó").
   Se le pregunta por 5 o 10 películas que vio, elegidas:
     - al azar;
     - las más dudosas (a más gente no le gustaron);
     - las que más sostienen su lista actual;
     - las más útiles: sostienen la lista × probabilidad de que no le haya gustado;
     - las más útiles de a una: después de cada respuesta se recalcula la lista.
B. Usuario nuevo, sin historial. La lista parte de lo popular y las respuestas la reordenan:
   puntaje = log(popularidad) + gamma × EASE(respuestas). Las tarjetas:
     - las 5 más vistas; las 5 "informativas" de 19_tinder.py (vistas × opinión dividida);
     - las 5 elegidas por los datos, iguales para todos (se elige de a una la que más mejora la lista);
     - adaptativas: la siguiente tarjeta depende de lo que respondió (como las 20 preguntas).
   Los usuarios se dividen en dos mitades: con una se eligen gamma y las tarjetas, con la otra se mide.

  python scripts/prototipos/22_tinder_5.py
  En PowerShell, para 2021:  $env:ANIO=2021; python scripts/prototipos/22_tinder_5.py
  PRUEBA=1 corre una versión chica para ver que funcione. SOLO_B=1 corre solo la parte B.
"""
import os
import time

import numpy as np
import pandas as pd

from comun import ANIO, K, N_ITEMS, bloque, e, ease, entren_u, ic, ii, items, ndcg, nota, ui
from lista import estreno, n_u, p90, reciente, rel, titulos

PRUEBA = os.environ.get("PRUEBA") == "1"
rng = np.random.default_rng(11)
tit = lambda i: titulos[items[i]]
N_CAND = 40 if PRUEBA else 200                          # candidatas para el usuario nuevo (las más vistas)
MIN_NODO = 60                                           # en el árbol, un grupo más chico usa las tarjetas fijas
t0 = time.time()

# --- EASE y estadísticas generales, sin los usuarios evaluados (son las primeras n_u filas)
pos = (nota >= 4).astype("float32")
G = np.zeros((N_ITEMS, N_ITEMS))
vistas, bajas, gustos = np.zeros(N_ITEMS), np.zeros(N_ITEMS), np.zeros(N_ITEMS)
for d in range(n_u, len(entren_u), 5000):
    h = min(d + 5000, len(entren_u))
    X = bloque(pos, d, h)
    G += X.T @ X
    vistas += (bloque(np.ones_like(nota), d, h) > 0).sum(0)
    bajas += (bloque((nota <= 3.5).astype("float32"), d, h) > 0).sum(0)
    gustos += (X > 0).sum(0)
B = ease(G, 1000)
p_no = (bajas + 1) / (vistas + 2)                      # probabilidad de "no me gusta" entre los que la vieron
q = (gustos + 1) / (vistas + 2)
informativa = vistas * -(q * np.log(q) + (1 - q) * np.log(1 - q))
logpop = np.log(p90)

# --- Respuestas posibles de cada usuario evaluado
m = ui < n_u
R = np.zeros((n_u, N_ITEMS), "float32"); R[ui[m], ii[m]] = nota[m]
T = np.zeros((n_u, N_ITEMS)); T[ui[m], ii[m]] = e["timestamp"].to_numpy()[m]
anio = pd.to_datetime(e["timestamp"].to_numpy()[m], unit="s").year.to_numpy()
NUEVA = np.zeros((n_u, N_ITEMS), bool); NUEVA[ui[m], ii[m]] = anio - estreno[ii[m]] <= 2
vio = R > 0
CAT = np.select([R >= 4.5, R >= 4, vio], [3, 2, 1], 0).astype(np.int8)   # 3 encanta, 2 gusta, 1 no gusta, 0 no la vi
media_nuevas = NUEVA[R >= 4].mean()
U = np.flatnonzero(rel.sum(1) > 0)
if PRUEBA:
    U = rng.choice(U, 1200, replace=False)
print(f"\n{ANIO}: {len(U)} usuarios evaluados | EASE con los otros {len(entren_u) - n_u} | {time.time() - t0:.0f} s", flush=True)


def top_ordenado(M, k):
    t = np.argpartition(-M, k, 1)[:, :k]
    return np.take_along_axis(t, np.argsort(-np.take_along_axis(M, t, 1), 1), 1)


def cantidad_estrenos(ng, nn):
    return np.clip(np.rint(10 * (nn + 5 * media_nuevas) / (ng + 5)), 1, 4).astype(int)


def armar(S, conocido, n_est, pocos, gamma=None, extra=None):
    """Lista final: n_est estrenos y el resto personal, sin lo que sabemos que vio."""
    est = np.where(reciente & ~conocido, np.where(pocos[:, None], p90**2, np.maximum(S, 1e-6) * p90**2), -np.inf)
    per = S + 1e-6 * p90 / p90.max() if gamma is None else gamma * S + logpop
    per = np.where(conocido, -np.inf, per)
    if extra is not None:                               # una tarjeta más que dijo haber visto
        c, filas = extra
        est[filas, c] = -np.inf; per[filas, c] = -np.inf
    n_est = np.minimum(n_est, np.isfinite(est).sum(1))
    E, P = top_ordenado(est, 4), top_ordenado(per, K + 4)
    Ev = np.where(np.arange(4) < n_est[:, None], E, -1)
    dup = (P[:, :, None] == Ev[:, None, :]).any(2)
    P = np.take_along_axis(P, np.argsort(dup, 1, kind="stable"), 1)
    j = np.arange(K)[None, :]
    return np.where(j < n_est[:, None], np.take_along_axis(E, np.minimum(j, 3).repeat(len(E), 0), 1),
                    np.take_along_axis(P, np.clip(j - n_est[:, None], 0, K + 3), 1))


def rival(conocido):
    return top_ordenado(np.where(conocido, -np.inf, p90.astype(float)), K)


# ======================= A. Usuario con historial =======================
def lista_historial(X, f):
    gusta = X > 0
    o = np.argsort(-np.where(gusta, T[f], -np.inf), 1)[:, :20]
    ult = np.take_along_axis(gusta, o, 1)
    n_est = cantidad_estrenos(ult.sum(1), (np.take_along_axis(NUEVA[f], o, 1) & ult).sum(1))
    return armar(X @ B, vio[f], n_est, gusta.sum(1) < 20)


def historial(peso_encanta):
    w = np.array([0, 0, 1, peso_encanta], "float32")
    f, r = U, rel[U]
    X0 = vio[f].astype("float32")
    l0 = lista_historial(X0, f)
    base = ndcg(l0, r)
    print(f"\n=== A. Con historial, sin notas | 'me encanta' vale {peso_encanta} | sin tarjetas {base.mean():.4f} | "
          f"techo (todo respondido) {ndcg(lista_historial(np.where(vio[f], w[CAT[f]], 0), f), r).mean():.4f} ===", flush=True)
    en_lista = np.zeros((len(f), N_ITEMS), "float32")
    np.put_along_axis(en_lista, l0, 1, 1)
    sostiene = (en_lista @ B.T) * vio[f]                # cuánto aporta cada película vista a su lista actual
    puntajes = {"al azar": rng.random((len(f), N_ITEMS)), "las más dudosas": np.tile(p_no, (len(f), 1)),
                "las que más sostienen la lista": sostiene, "las más útiles": sostiene * p_no}
    for n in (5, 10):
        azar = None
        for nombre, P in puntajes.items():
            cartas = np.zeros((len(f), N_ITEMS), bool)
            np.put_along_axis(cartas, top_ordenado(np.where(vio[f], P, -np.inf), n), True, 1)
            x = ndcg(lista_historial(np.where(cartas, w[CAT[f]], X0), f), r)
            azar = x if azar is None else azar
            print(f"  {n} tarjetas, {nombre:31s} {x.mean():.4f} | vs sin tarjetas {ic(x - base)} | vs al azar {ic(x - azar)} | "
                  f"encontró {((CAT[f] == 1) & cartas).sum(1).mean():.1f} que no le gustaron", flush=True)
        X, preg = X0.copy(), np.zeros((len(f), N_ITEMS), bool)  # de a una, recalculando la lista
        for _ in range(n):
            en_lista[:] = 0
            np.put_along_axis(en_lista, lista_historial(X, f), 1, 1)
            util = np.where(vio[f] & ~preg, (en_lista @ B.T) * p_no, -np.inf)
            c = util.argmax(1)
            preg[np.arange(len(f)), c] = True
            X[np.arange(len(f)), c] = w[CAT[f, c]]
        x = ndcg(lista_historial(X, f), r)
        print(f"  {n} tarjetas, {'las más útiles, de a una':31s} {x.mean():.4f} | vs sin tarjetas {ic(x - base)} | vs al azar {ic(x - azar)} | "
              f"encontró {((CAT[f] == 1) & preg).sum(1).mean():.1f} que no le gustaron", flush=True)


for pe in ((1, 2) if os.environ.get("SOLO_B") != "1" else ()):
    historial(pe)
print(f"({time.time() - t0:.0f} s)", flush=True)

# ======================= B. Usuario nuevo =======================
# Cantidad de estrenos del usuario nuevo: la de un usuario promedio. Las tarjetas no la cambian:
# que le guste una película vieja en una tarjeta no dice nada de su gusto por los estrenos.
N_EST_NUEVO = int(cantidad_estrenos(np.zeros(1), np.zeros(1))[0])
mitad = rng.permutation(U)
A_, B_ = np.sort(mitad[: len(U) // 2]), np.sort(mitad[len(U) // 2:])
cand = np.argsort(-vistas)[:N_CAND]


class Estado:
    """Lo que el sistema sabe de un grupo de usuarios nuevos después de algunas tarjetas."""
    def __init__(self, f):
        self.f, self.S = f, np.zeros((len(f), N_ITEMS), "float32")
        self.con = np.zeros((len(f), N_ITEMS), bool)
        self.ng, self.nn = np.zeros(len(f)), np.zeros(len(f))

    def con_tarjeta(self, c, w):
        s = Estado.__new__(Estado)
        wc = w[CAT[self.f, c]]
        s.f, s.S = self.f, self.S + wc[:, None] * B[c]
        s.con = self.con.copy(); s.con[:, c] |= vio[self.f, c]
        s.ng, s.nn = self.ng + (wc > 0), self.nn + ((wc > 0) & NUEVA[self.f, c])
        return s

    def sub(self, filas):
        s = Estado.__new__(Estado)
        s.f, s.S, s.con, s.ng, s.nn = self.f[filas], self.S[filas], self.con[filas], self.ng[filas], self.nn[filas]
        return s

    def lista(self, gamma, extra=None):
        return armar(self.S, self.con, np.full(len(self.f), N_EST_NUEVO), np.ones(len(self.f), bool), gamma, extra)

    def probar(self, c, w, gamma):
        """NDCG medio si se agrega la tarjeta c (sin copiar todo el estado)."""
        wc = w[CAT[self.f, c]]
        S = self.S + wc[:, None] * B[c]
        l = armar(S, self.con, np.full(len(self.f), N_EST_NUEVO), np.ones(len(self.f), bool), gamma, (c, vio[self.f, c]))
        return ndcg(l, rel[self.f]).mean()


def con_tarjetas(f, tarjetas, w):
    s = Estado(f)
    for c in tarjetas:
        s = s.con_tarjeta(c, w)
    return s


# gamma y peso de "me encanta", elegidos en la mitad A con las 5 más vistas
grilla = [(g, pe) for g in (0.3, 1, 3, 10, 30, 100) for pe in (1, 2)]
res = {(g, pe): ndcg(con_tarjetas(A_, cand[:5], np.array([0, 0, 1, pe], "float32")).lista(g), rel[A_]).mean() for g, pe in grilla}
gamma, pe = max(res, key=res.get)
w = np.array([0, 0, 1, pe], "float32")
print(f"\n=== B. Usuario nuevo | {N_EST_NUEVO} estrenos para todos | gamma elegido {gamma}, 'me encanta' vale {pe} (mitad A, {len(A_)} usuarios) | {time.time() - t0:.0f} s ===")
print("  NDCG@10 en la mitad A según gamma (peso 1): " + ", ".join(f"{g}: {res[g, 1]:.4f}" for g in (0.3, 1, 3, 10, 30, 100)), flush=True)

# Las 5 fijas: de a una, la que más mejora la lista de la mitad A
s, fijas = Estado(A_), []
for _ in range(5):
    c = max((c for c in cand if c not in fijas), key=lambda c: s.probar(c, w, gamma))
    fijas.append(c); s = s.con_tarjeta(c, w)
print("  Las 5 fijas elegidas: " + " | ".join(tit(c) for c in fijas), flush=True)

# Adaptativas: un árbol de preguntas (cada respuesta lleva a la siguiente tarjeta)
arbol = {}


def crecer(s, camino):
    if len(camino) == 5:
        return
    usadas = [arbol[camino[:i]] for i in range(len(camino))]
    if len(s.f) < MIN_NODO:
        c = next(c for c in fijas + list(cand) if c not in usadas)
    else:
        c = max((c for c in cand[:N_CAND // 2] if c not in usadas), key=lambda c: s.probar(c, w, gamma))
    arbol[camino] = c
    s2 = s.con_tarjeta(c, w)
    resp = CAT[s.f, c]
    for a in range(4):
        if (resp == a).any():
            crecer(s2.sub(np.flatnonzero(resp == a)), camino + (a,))


crecer(Estado(A_), ())
NOMBRE = {3: "me encanta", 2: "me gusta", 1: "no me gusta", 0: "no la vi"}
print(f"  Árbol: {len(arbol)} preguntas distintas | primera: {tit(arbol[()])}")
for a in (3, 2, 1, 0):
    if (a,) in arbol:
        print(f"    si responde '{NOMBRE[a]}', la segunda es: {tit(arbol[(a,)])}")
print(f"  ({time.time() - t0:.0f} s)", flush=True)


def adaptativas(f):
    s = Estado(f)
    caminos, usadas = [()] * len(f), [[] for _ in f]
    for _ in range(5):
        siguiente = []
        for cam, us in zip(caminos, usadas):
            c = arbol.get(cam)
            if c is None or c in us:                    # camino que el árbol no vio: sigue con las fijas
                c = next(c for c in fijas + list(cand) if c not in us)
            us.append(c); siguiente.append(c)
        siguiente = np.array(siguiente)
        wc = w[CAT[f, siguiente]]
        s.S += wc[:, None] * B[siguiente]
        s.con[np.arange(len(f)), siguiente] |= vio[f, siguiente]
        s.ng += wc > 0; s.nn += (wc > 0) & NUEVA[f, siguiente]
        caminos = [cam + (int(CAT[f[k], siguiente[k]]),) for k, cam in enumerate(caminos)]
    return s


# --- Medición en la mitad B
r = rel[B_]
variantes = {"Sin tarjetas (popularidad + estrenos)": Estado(B_),
             "5 más vistas": con_tarjetas(B_, cand[:5], w),
             "5 informativas": con_tarjetas(B_, np.argsort(-informativa)[:5], w),
             "5 fijas elegidas por los datos": con_tarjetas(B_, fijas, w),
             "5 adaptativas (árbol)": adaptativas(B_)}
print(f"\n  Mitad B, {len(B_)} usuarios:")
base = pop5 = None
xr0 = ndcg(rival(np.zeros((len(B_), N_ITEMS), bool)), r)
print(f"  Rival sin preguntar nada (lo más popular): {xr0.mean():.4f}")
for nombre, s in variantes.items():
    x, xr = ndcg(s.lista(gamma), r), ndcg(rival(s.con), r)
    print(f"  {'':38s} vs rival sin preguntar {ic(x - xr0)}")
    base = x if base is None else base
    pop5 = x if nombre == "5 más vistas" else pop5
    extra = "" if pop5 is None or nombre == "5 más vistas" else f" | vs 5 más vistas {ic(x - pop5)}"
    print(f"  {nombre:38s} {x.mean():.4f} | vs rival que sabe lo mismo {ic(x - xr)} | vs sin tarjetas {ic(x - base)}{extra} | "
          f"le gustaron {s.ng.mean():.1f}, dijo haber visto {s.con.sum(1).mean():.1f}", flush=True)
print(f"({time.time() - t0:.0f} s)")
