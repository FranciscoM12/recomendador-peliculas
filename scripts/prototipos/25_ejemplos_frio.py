"""Ejemplos concretos del arranque en frío (decisión 7), con los mismos tres usuarios de 16_ejemplos.py.

A. Películas nuevas: los estrenos de ANIO se tratan como si nadie los hubiera calificado
   (se borran sus notas del entrenamiento, como en 17_frio_titulos.py con 0 días).
   - Para cada estreno: quién lo empuja en EASE con notas, y a qué se parece por sinopsis sin notas.
   - Para cada usuario: sus estrenos con notas (la regla), sin notas por sinopsis, y sin estrenos.
B. Usuarios nuevos (como 22_tinder_5.py): EASE se entrena sin los usuarios evaluados.
   - Totalmente nuevo: responde las 5 tarjetas fijas; la lista es 2 estrenos + popularidad reordenada.
   - Con historial y sin notas: 5 tarjetas "más útiles, de a una" sobre lo que ya vio.
   Las respuestas salen de sus notas reales anteriores a ANIO; los ✓ son lo que le gustó en ANIO.

Escribe docs/resultados/frio_ejemplos.md y docs/resultados/frio.png (este con números de docs/02_diseno.md).

  python scripts/prototipos/25_ejemplos_frio.py
"""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from comun import ANIO, ENTRADAS, K, N_ITEMS, ROOT, bloque, e, ease, entren_u, gram, ii, items, ndcg, nota, ui
from lista import RAW, estreno, lugares, n_u, p90, reciente, rel, titulos

USUARIOS = [5582, 3835, 4012]          # los de 16_ejemplos.py
OUT = ROOT / "docs" / "resultados"
tit = titulos.reindex(items).fillna("?").to_numpy()
md = []


def say(s=""):
    print(s, flush=True); md.append(s)


def top(S, k, fuera=None):
    S = np.where(fuera, -np.inf, S) if fuera is not None else S
    return [int(i) for i in np.argsort(-S)[:k] if np.isfinite(S[i])]


def tabla(u, columnas):
    """Columnas: {nombre: lista}. Marca ✓ si le gustó en ANIO."""
    say("| # | " + " | ".join(columnas) + " |")
    say("|---|" + "---|" * len(columnas))
    for k in range(K):
        celdas = []
        for l in columnas.values():
            celdas.append(("✓ " if rel[u, l[k]] else "") + tit[l[k]] if k < len(l) else "")
        say(f"| {k + 1} | " + " | ".join(celdas) + " |")
    say("| **aciertos** | " + " | ".join(f"**{sum(rel[u, i] for i in l)}**" for l in columnas.values()) + " |")


w = ENTRADAS["solo >= 4"]
n_est = lugares(1, 4)

# =============================== A. Películas nuevas ===============================
say(f"# Arranque en frío: ejemplos ({ANIO})\n")
say("Los ✓ marcan películas que al usuario le gustaron (nota de 4 o más) en " + str(ANIO) + ". "
    "Todo lo demás sale solo de lo anterior.\n")
say("## A. Películas nuevas: estrenos que nadie calificó todavía\n")
say(f"Se borran del entrenamiento todas las notas de los {reciente.sum()} estrenos (hasta 2 años de estrenados). "
    "EASE ya no puede recomendarlos: no sabe a quién le gustan. Lo único que queda es su contenido.\n")

B = ease(gram(w), 1000)
w_N = w * (~reciente[ii]).astype("float32")
B_N = ease(gram(w_N), 1000)

sin = pd.read_csv(RAW / "tmdb_sinopsis/sinopsis_movielens.csv", keep_default_na=False)
E = pd.DataFrame(np.load(RAW / "tmdb_sinopsis/emb_grande.npy"), index=sin["movieId"]).reindex(items).fillna(0).to_numpy("float32")
E /= np.maximum(np.linalg.norm(E, axis=1, keepdims=True), 1e-9)
SIM = E @ E.T
np.fill_diagonal(SIM, 0)
generos = pd.read_csv(RAW / "movielens/movies.csv").set_index("movieId")["genres"].reindex(items).fillna("").to_numpy()

notas_est = np.bincount(ii, w, minlength=N_ITEMS)
say("### Qué sabe el sistema de cada estreno, con y sin notas\n")
say("| Estreno | Notas de 4+ (muestra) | Con notas: las que más lo empujan en EASE | Sin notas: sinopsis más parecida |")
say("|---|---|---|---|")
for j in np.flatnonzero(reciente)[np.argsort(-notas_est[reciente])][:6]:
    empuja = top(B[:, j], 4)
    parecida = top(SIM[j], 4, reciente)
    say(f"| **{tit[j]}** ({generos[j].replace('|', ', ')}) | {notas_est[j]:.0f} | "
        f"{'; '.join(tit[i] for i in empuja)} | {'; '.join(tit[i] for i in parecida)} |")
say("\n*Con notas*, EASE sabe qué público tuvo. *Sin notas*, el parecido de la sinopsis es todo lo que hay.\n")

say("### Qué recibe cada usuario\n")
say("- **Con notas (lista actual):** sus estrenos salen de EASE × popularidad², y el resto de EASE.\n"
    "- **Sin notas, por sinopsis:** los mismos lugares de estreno, elegidos por parecido de la sinopsis con lo que le gustó.\n"
    "- **Sin notas, esperar (lo decidido):** no se muestran estrenos hasta que tengan señal; los 10 lugares son de EASE.\n")
for u in USUARIOS:
    visto = bloque(np.ones_like(nota), u, u + 1)[0] > 0
    x, x_N = bloque(w, u, u + 1)[0], bloque(w_N, u, u + 1)[0]
    S, S_N = x @ B, x_N @ B_N
    est = top(np.maximum(S, 1e-6) * p90**2, n_est[u], visto | ~reciente)
    ref = est + [i for i in top(S, 2 * K, visto) if i not in est][:K - len(est)]
    est_c = top(x_N @ SIM, n_est[u], visto | ~reciente)
    per_N = top(S_N, 2 * K, visto | reciente)
    cont = est_c + [i for i in per_N if i not in est_c][:K - len(est_c)]
    esperar = per_N[:K]
    mios = np.flatnonzero((ui == u) & (nota >= 4))
    ult = ii[mios[np.argsort(e["timestamp"].to_numpy()[mios])]][-5:]
    say(f"#### Usuario {u}: {n_est[u]} lugar(es) de estreno\n")
    say("Últimas que le gustaron: " + "; ".join(tit[i] for i in ult[::-1]) + "\n")
    tabla(u, {"Con notas (actual)": ref, "Sin notas: sinopsis": cont, "Sin notas: esperar": esperar})
    say("")

# =============================== B. Usuarios nuevos ===============================
say("## B. Usuarios nuevos\n")
say("EASE se entrena **sin** estos usuarios, como si llegaran recién. Sus respuestas a las tarjetas se simulan con "
    "sus notas reales: 4,5 o 5 = me encanta, 4 = me gusta, 3,5 o menos = no me gusta, sin nota = no la vi.\n")
pos = (nota >= 4).astype("float32")
G = np.zeros((N_ITEMS, N_ITEMS)); vistas = np.zeros(N_ITEMS); bajas = np.zeros(N_ITEMS)
for d in range(n_u, len(entren_u), 5000):
    h = min(d + 5000, len(entren_u))
    X = bloque(pos, d, h); G += X.T @ X
    vistas += (bloque(np.ones_like(nota), d, h) > 0).sum(0)
    bajas += (bloque((nota <= 3.5).astype("float32"), d, h) > 0).sum(0)
B0 = ease(G, 1000)
p_no = (bajas + 1) / (vistas + 2)
logpop = np.log(p90)
PESO = np.array([0, 0, 1, 2], "float32")     # no la vi, no me gusta, me gusta, me encanta (vale 2)
NOMBRE = {3: "me encanta", 2: "me gusta", 1: "no me gusta", 0: "no la vi"}

m = ui < n_u
R = np.zeros((n_u, N_ITEMS), "float32"); R[ui[m], ii[m]] = nota[m]
T = np.zeros((n_u, N_ITEMS)); T[ui[m], ii[m]] = e["timestamp"].to_numpy()[m]
anio_nota = pd.to_datetime(e["timestamp"].to_numpy()[m], unit="s").year.to_numpy()
NUEVA = np.zeros((n_u, N_ITEMS), bool); NUEVA[ui[m], ii[m]] = anio_nota - estreno[ii[m]] <= 2
CAT = np.select([R >= 4.5, R >= 4, R > 0], [3, 2, 1], 0).astype(np.int8)
media_nuevas = NUEVA[R >= 4].mean()

FIJAS_T = ["Inception (2010)", "Dark Knight, The (2008)", "Matrix, The (1999)", "Fight Club (1999)", "Interstellar (2014)"]
fijas = [int(np.flatnonzero(tit == t)[0]) for t in FIJAS_T]


def lista_nueva(S, con, gamma):
    """Usuario nuevo: 2 estrenos populares y 8 por log(popularidad) + gamma × EASE(respuestas)."""
    est = np.where(reciente & ~con, p90**2, -np.inf)
    E2 = np.argsort(-est, 1)[:, :2]
    per = np.where(con, -np.inf, gamma * S + logpop)
    np.put_along_axis(per, E2, -np.inf, 1)
    return np.hstack([E2, np.argsort(-per, 1)[:, :K - 2]])


# gamma: el mejor de la grilla de 22_tinder_5.py, sin contar a los tres usuarios del ejemplo
Sc = PESO[CAT[:, fijas]] @ B0[fijas]
con = np.zeros((n_u, N_ITEMS), bool); con[:, fijas] = R[:, fijas] > 0
otros = np.setdiff1d(np.flatnonzero(rel.sum(1) > 0), USUARIOS)
grilla = {g: ndcg(lista_nueva(Sc[otros], con[otros], g), rel[otros]).mean() for g in (0.3, 1, 3, 10, 30, 100)}
gamma = max(grilla, key=grilla.get)

say("### B1. Totalmente nuevo: las 5 tarjetas fijas\n")
say(f"Las 5 fijas de la decisión 7: {', '.join(FIJAS_T)}. "
    f"La lista es 2 estrenos (los más populares) y 8 lugares por log(popularidad) + {gamma} × EASE(respuestas). "
    "Lo que dice haber visto no se le recomienda.\n")
for u in USUARIOS:
    resp = ", ".join(f"{tit[c].split(' (')[0]}: **{NOMBRE[int(CAT[u, c])]}**" for c in fijas)
    say(f"#### Usuario {u}\n\nRespuestas: {resp}\n")
    l_t = lista_nueva(Sc[[u]], con[[u]], gamma)[0]
    l_0 = lista_nueva(np.zeros((1, N_ITEMS), "float32"), np.zeros((1, N_ITEMS), bool), gamma)[0]
    riv = np.argsort(-p90)[:K]
    tabla(u, {"Con 5 tarjetas": list(l_t), "Sin tarjetas (popular + 2 estrenos)": list(l_0), "Rival (popular 90 días)": list(riv)})
    say("")


def lista_hist(x, u):
    """Con historial: la lista de siempre con el historial x (todo lo visto vale 1 hasta que lo corrija)."""
    vio = R[u] > 0
    S = x @ B0
    g = np.flatnonzero(x > 0)
    ult = g[np.argsort(-T[u, g])][:20]
    ne = int(np.clip(np.rint(10 * (NUEVA[u, ult].sum() + 5 * media_nuevas) / (len(ult) + 5)), 1, 4))
    est = top(p90**2 if len(g) < 20 else np.maximum(S, 1e-6) * p90**2, ne, vio | ~reciente)
    return est + [i for i in top(S + 1e-6 * p90 / p90.max(), 2 * K, vio) if i not in est][:K - len(est)]


say("### B2. Vio películas pero nunca calificó: 5 tarjetas de lo que ya vio\n")
say("Al principio, todo lo que vio cuenta como \"le gustó\". En cada paso se le pregunta por la película vista que más "
    "**sostiene su lista** × la probabilidad de que **no** le haya gustado (según cuánta gente le puso 3,5 o menos). "
    "\"No me gusta\" la saca de los gustos; \"me encanta\" vale el doble. La lista se recalcula después de cada respuesta.\n")
for u in USUARIOS:
    vio = R[u] > 0
    x = vio.astype("float32")
    l0 = lista_hist(x, u)
    preg = np.zeros(N_ITEMS, bool)
    say(f"#### Usuario {u}: vio {vio.sum()} películas de las {N_ITEMS}, le gustaron {(R[u] >= 4).sum()}\n")
    say("| Tarjeta | Su respuesta (de su nota real) | Por qué se la pregunta |")
    say("|---|---|---|")
    for _ in range(5):
        l = lista_hist(x, u)
        util = np.where(vio & ~preg, B0[:, l].sum(1) * p_no, -np.inf)
        c = int(util.argmax())
        empuja = l[int(np.argmax(B0[c, l]))]
        preg[c] = True
        x[c] = PESO[CAT[u, c]]
        say(f"| {tit[c]} | {NOMBRE[int(CAT[u, c])]} (nota {R[u, c]:g}) | sostiene *{tit[empuja]}* en su lista; "
            f"a {p_no[c]:.0%} no le gustó |")
    say("")
    tabla(u, {"Antes de las tarjetas": l0, "Después de 5 tarjetas": lista_hist(x, u)})
    cambio = [tit[i] for i in l0 if i not in lista_hist(x, u)]
    say(f"\nSalieron de la lista: {'; '.join(cambio) if cambio else 'ninguna'}\n")

(OUT / "frio_ejemplos.md").write_text("\n".join(md), encoding="utf-8")
print(f"\nEjemplos en {OUT / 'frio_ejemplos.md'}")

# =============================== Gráfico (números de docs/02_diseno.md, decisión 7) ===============================
AZUL, NARANJA, GRIS, TEXTO, TEXTO2 = "#257de0", "#f47230", "#9a9a9a", "#191919", "#666666"
plt.rcParams.update({"font.size": 10, "axes.edgecolor": "#cccccc", "axes.labelcolor": TEXTO2, "xtick.color": TEXTO2,
                     "ytick.color": TEXTO2, "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True,
                     "grid.color": "#ececec", "axes.axisbelow": True})
fig, axs = plt.subplots(1, 2, figsize=(13, 5.2))


def barras(ax, filas, titulo, refs):
    y = np.arange(len(filas))[::-1]
    for k, (anio, c, dy) in enumerate([("2022", AZUL, 0.19), ("2021", NARANJA, -0.19)]):
        v = [f[1 + k] for f in filas]
        ax.barh(y + dy, v, 0.36, color=c, label=anio)
        for yy, vv in zip(y, v):
            ax.text(vv, yy + dy, f" {vv:.3f}", va="center", fontsize=7.5, color=TEXTO2)
    for nombre, x, c in refs:
        ax.axvline(x, color=c, lw=1, ls="--")
    ax.set_yticks(y, [f[0] for f in filas], fontsize=8.5, color=TEXTO)
    ax.set_title(titulo, loc="left", color=TEXTO, fontsize=10.5, pad=26); ax.set_xlabel("NDCG@10")
    ax.grid(axis="y", visible=False); ax.set_xlim(0, max(max(f[1:]) for f in filas) * 1.15)


barras(axs[0], [("Con todas sus notas (referencia)", .1916, .1691), ("Sin notas: esperar, todo EASE (elegido)", .1401, .1492),
                ("Sin notas: al azar", .1102, .1126), ("Sin notas: géneros", .1432, .1195),
                ("Sin notas: TF-IDF sinopsis", .1322, .1246), ("Sin notas: embedding grande", .1608, .1125),
                ("7 días de notas: la regla", .1379, .1215), ("30 días de notas: la regla", .1385, .1298)],
       "Películas nuevas: cómo elegir estrenos sin notas", [])
barras(axs[1], [("Rival, sin preguntar nada", .0947, .0377), ("Sin tarjetas: popular + 2 estrenos", .1035, .0657),
                ("5 más vistas", .1097, .0728), ("5 informativas", .1052, .0704),
                ("5 fijas elegidas por los datos (elegido)", .1123, .0761), ("5 adaptativas (árbol)", .1108, .0752)],
       "Usuarios totalmente nuevos: 5 tarjetas", [])
axs[0].legend(frameon=False, loc="lower left", bbox_to_anchor=(0.0, 1.02), ncol=2)
fig.text(0.01, 0.01, "Números de docs/02_diseno.md, decisión 7 (17_frio_titulos.py y 22_tinder_5.py).", fontsize=8, color=TEXTO2)
fig.tight_layout(rect=(0, 0.03, 1, 1)); fig.savefig(OUT / "frio.png", dpi=150); plt.close(fig)
print(f"Gráfico en {OUT / 'frio.png'}")
