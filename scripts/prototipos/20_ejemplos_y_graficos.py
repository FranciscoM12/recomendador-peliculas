"""Resultados para mirar: películas parecidas, aciertos por usuario y gráficos de las decisiones.

Escribe en docs/resultados/:
  - similares.md: para películas conocidas, las más parecidas según EASE (a quién más le gustó)
    y según la sinopsis (embedding grande). EASE: fila de B, cuánto sube cada película si te gustó esa.
  - similares.png: los pesos de EASE de tres de esas películas.
  - aciertos_por_usuario.png: cuántas de las 10 acertó cada usuario en ANIO, lista contra rival.
  - decisiones.png: los números de docs/02_diseno.md (copiados a mano, no se recalculan).

  python scripts/prototipos/20_ejemplos_y_graficos.py
"""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from comun import ANIO, ENTRADAS, ROOT, bloque, ease, gram, items, ndcg, top
from lista import RAW, armar, lugares, p90, reciente, rel, titulos

OUT = ROOT / "docs" / "resultados"
OUT.mkdir(parents=True, exist_ok=True)
AZUL, NARANJA, GRIS, TEXTO, TEXTO2 = "#257de0", "#f47230", "#9a9a9a", "#191919", "#666666"
plt.rcParams.update({"font.size": 10, "axes.edgecolor": "#cccccc", "axes.labelcolor": TEXTO2,
                     "xtick.color": TEXTO2, "ytick.color": TEXTO2, "axes.spines.top": False,
                     "axes.spines.right": False, "axes.grid": True, "grid.color": "#ececec",
                     "grid.linewidth": 0.8, "axes.axisbelow": True})

w = ENTRADAS["solo >= 4"]
B = ease(gram(w), 1000)
tit = titulos.reindex(items).fillna("?").to_numpy()

# ---------- 1. Películas parecidas
sin = pd.read_csv(RAW / "tmdb_sinopsis/sinopsis_movielens.csv", keep_default_na=False)
E = pd.DataFrame(np.load(RAW / "tmdb_sinopsis/emb_grande.npy"), index=sin["movieId"]).reindex(items).fillna(0).to_numpy("float32")
E /= np.maximum(np.linalg.norm(E, axis=1, keepdims=True), 1e-9)

BUSCAR = ["Toy Story (1995)", "Matrix, The (1999)", "Godfather, The (1972)", "Pulp Fiction (1994)",
          "Shrek (2001)", "Notebook, The (2004)", "Spirited Away (Sen to Chihiro no kamikakushi) (2001)",
          "Inception (2010)", "Get Out (2017)", "Mad Max: Fury Road (2015)", "Coco (2017)", "Parasite (2019)"]
pos = {t: int(np.flatnonzero(tit == t)[0]) for t in BUSCAR if (tit == t).any()}
N = 8
md = [f"# Películas parecidas (entrenado hasta {ANIO - 1})\n",
      "**EASE:** las que más suben en tu lista si te gustó esa película (aprendido de quién le puso 4 o más a qué). "
      "**Sinopsis:** las de argumento más parecido (embedding bge-large de la sinopsis en inglés de TMDB).\n"]
for t, i in pos.items():
    ease_v = np.argsort(-B[i])[:N]
    sim = E @ E[i]; sim[i] = -1
    sin_v = np.argsort(-sim)[:N]
    md += [f"\n## {t}\n", "| # | EASE (gente con el mismo gusto) | Sinopsis (argumento parecido) |", "|---|---|---|"]
    md += [f"| {k + 1} | {tit[a]} | {tit[b]} |" for k, (a, b) in enumerate(zip(ease_v, sin_v))]
    comun_ = len(set(ease_v) & set(sin_v))
    md.append(f"\nEn común entre las dos listas: {comun_} de {N}.")
(OUT / "similares.md").write_text("\n".join(md), encoding="utf-8")
print(f"Películas parecidas: {OUT / 'similares.md'}")
for t in list(pos)[:3]:
    print(f"  {t}: " + "; ".join(tit[j] for j in np.argsort(-B[pos[t]])[:5]))

ejemplos = [t for t in ["Toy Story (1995)", "Matrix, The (1999)", "Notebook, The (2004)"] if t in pos]
fig, axs = plt.subplots(1, len(ejemplos), figsize=(5.2 * len(ejemplos), 3.6))
for ax, t in zip(np.atleast_1d(axs), ejemplos):
    v = np.argsort(-B[pos[t]])[:N][::-1]
    ax.barh(range(N), B[pos[t], v], color=AZUL, height=0.6)
    ax.set_yticks(range(N), [tit[j][:34] for j in v], fontsize=8.5, color=TEXTO)
    ax.set_title(f"Si te gustó {t}", fontsize=10, color=TEXTO, loc="left")
    ax.set_xlabel("peso en EASE"); ax.grid(axis="y", visible=False)
fig.suptitle("Las películas que EASE más sube según una que te gustó", x=0.01, ha="left", color=TEXTO, fontsize=12)
fig.tight_layout(); fig.savefig(OUT / "similares.png", dpi=150); plt.close(fig)

# ---------- 2. Aciertos por usuario: lista elegida contra el rival
n_est = lugares(1, 4)
personal = top(lambda a, b: bloque(w, a, b) @ B)
estrenos = top(lambda a, b: np.where(reciente, np.maximum(bloque(w, a, b) @ B, 1e-6) * p90 ** 2, -np.inf))
lista = armar({"estrenos": estrenos, "personal": personal}, n_est)
rival = top(lambda a, b: np.tile(p90.astype("float32"), (b - a, 1)))
h_l = np.take_along_axis(rel, lista, 1).sum(1)
h_r = np.take_along_axis(rel, rival, 1).sum(1)
n_l, n_r = ndcg(lista, rel), ndcg(rival, rel)
print(f"\nNDCG@10 {ANIO}: lista {n_l.mean():.4f} | rival {n_r.mean():.4f} | "
      f"usuarios donde gana la lista {np.mean(n_l > n_r):.1%}, empata {np.mean(n_l == n_r):.1%}, pierde {np.mean(n_l < n_r):.1%}")
print(f"Aciertos promedio en 10: lista {h_l.mean():.2f} | rival {h_r.mean():.2f}")

fig, axs = plt.subplots(1, 2, figsize=(11, 3.8), gridspec_kw={"width_ratios": [1.4, 1]})
x = np.arange(0, 11)
cl = np.bincount(h_l, minlength=11)[:11] / len(h_l)
cr = np.bincount(h_r, minlength=11)[:11] / len(h_r)
axs[0].bar(x - 0.2, cr * 100, 0.38, color=GRIS, label="Rival: popular 90 días")
axs[0].bar(x + 0.2, cl * 100, 0.38, color=AZUL, label="Lista elegida")
axs[0].set_xticks(x); axs[0].set_xlabel(f"películas de las 10 que le gustaron en {ANIO}")
axs[0].set_ylabel("% de usuarios"); axs[0].legend(frameon=False); axs[0].grid(axis="x", visible=False)
axs[0].set_title(f"Aciertos por usuario ({len(h_l):,} usuarios)".replace(",", "."), loc="left", color=TEXTO)
dif = h_l - h_r
vals, cnt = np.unique(np.clip(dif, -4, 4), return_counts=True)
axs[1].bar(vals, cnt / len(dif) * 100, 0.7, color=[NARANJA if v < 0 else GRIS if v == 0 else AZUL for v in vals])
axs[1].set_xticks(range(-4, 5), ["≤-4", "-3", "-2", "-1", "0", "+1", "+2", "+3", "≥+4"])
axs[1].set_xlabel("aciertos de la lista menos los del rival"); axs[1].grid(axis="x", visible=False)
axs[1].set_title(f"Gana en {np.mean(dif > 0):.0%}, empata en {np.mean(dif == 0):.0%}, pierde en {np.mean(dif < 0):.0%}",
                 loc="left", color=TEXTO)
fig.tight_layout(); fig.savefig(OUT / "aciertos_por_usuario.png", dpi=150); plt.close(fig)

# ---------- 3. Decisiones (números de docs/02_diseno.md)
fig, axs = plt.subplots(2, 2, figsize=(12.5, 8.5))


def bosque(ax, filas, titulo, xlabel):
    """Diferencias con su IC 95%: azul si no toca el cero, gris si lo incluye."""
    for k, (nombre, m, lo, hi) in enumerate(filas[::-1]):
        c = AZUL if lo > 0 else NARANJA if hi < 0 else GRIS
        ax.plot([lo, hi], [k, k], color=c, lw=2, solid_capstyle="round")
        ax.plot(m, k, "o", color=c, ms=7, mec="white", mew=1.5)
        ax.text(hi, k + 0.28, f" {m:+.4f}", fontsize=8, color=TEXTO2, va="center")
    ax.axvline(0, color="#888888", lw=1)
    ax.set_yticks(range(len(filas)), [f[0] for f in filas[::-1]], fontsize=8.5, color=TEXTO)
    ax.set_title(titulo, loc="left", color=TEXTO, fontsize=10.5); ax.set_xlabel(xlabel); ax.grid(axis="y", visible=False)


bosque(axs[0, 0], [
    ("1 a 4 estrenos (2022)", .0416, .0374, .0460), ("1 a 4 estrenos (2021)", .0494, .0447, .0538),
    ("1 estreno + 9 EASE (2022)", .0390, .0346, .0434), ("1 estreno + 9 EASE (2021)", .0445, .0404, .0490),
    ("5 populares + 5 EASE (2022)", .0350, .0316, .0387), ("5 populares + 5 EASE (2021)", .0342, .0303, .0379),
    ("EASE solo (2022)", -.0039, -.0116, .0034), ("EASE solo (2021)", .0357, .0306, .0413)],
    "Mejora sobre el rival (popular 90 días)", "diferencia de NDCG@10, IC 95%")

bosque(axs[0, 1], [
    ("+ ALS mitad y mitad (2022)", .0011, .0002, .0020), ("+ ALS mitad y mitad (2021)", .0006, -.0003, .0014),
    ("+ TF-IDF sinopsis (2022)", .0009, .0003, .0015), ("+ TF-IDF sinopsis (2021)", -.0001, -.0007, .0005),
    ("+ embedding grande (2022)", .0001, -.0006, .0010), ("+ embedding grande (2021)", -.0004, -.0011, .0003),
    ("+ notas bajas en contra (2022)", .0001, -.0006, .0008), ("+ notas bajas en contra (2021)", -.0002, -.0009, .0005),
    ("Todos los usuarios (2022)", .0004, -.0008, .0016), ("Todos los usuarios (2021)", .0016, .0004, .0027)],
    "Lo que se probó sumar a la lista (frente a EASE solo)", "diferencia de NDCG@10, IC 95%")
axs[0, 1].set_xticks([-0.001, 0, 0.001, 0.002, 0.003])

ax = axs[1, 0]
beta = [0, .1, .2, .3, .4, .5]
nd = [.1462, .1431, .1358, .1235, .1041, .0789]
cob = [39.2, 46.9, 55.5, 62.8, 69.5, 73.5]
ax.plot(cob, nd, "-o", color=AZUL, lw=2, ms=7, mec="white", mew=1.5)
for b, c_, n_ in zip(beta, cob, nd):
    ax.annotate(f"beta {b}", (c_, n_), textcoords="offset points", xytext=(6, 4), fontsize=8, color=TEXTO2)
ax.plot(8.0, .0927, "o", color=GRIS, ms=7); ax.annotate("Popularidad 2021", (8, .0927), xytext=(6, 4), textcoords="offset points", fontsize=8, color=TEXTO2)
ax.set_xlabel("cobertura del catálogo (%)"); ax.set_ylabel("NDCG@10 (2022)")
ax.set_title("Acierto o descubrimiento: cuanto más beta, menos obvias y menos aciertos", loc="left", color=TEXTO, fontsize=10.5)

ax = axs[1, 1]
mods = ["SVD (clase)", "ALS 256", "EASE"]
for k, (y, c) in enumerate([("2022", AZUL), ("2021", NARANJA)]):
    v = [.1779, .1904, .1916] if y == "2022" else [.1556, .1679, .1691]
    ax.barh(np.arange(3) + (0.2 if k == 0 else -0.2), v, 0.36, color=c, label=y)
    for j, val in enumerate(v):
        ax.text(val, j + (0.2 if k == 0 else -0.2), f" {val:.4f}", va="center", fontsize=8, color=TEXTO2)
ax.axvline(.1500, color=GRIS, lw=1, ls="--"); ax.text(.1500, 2.55, " rival 2022", fontsize=8, color=TEXTO2); ax.set_ylim(-0.6, 2.75)
ax.set_yticks(range(3), [f"{m}\n{t}" for m, t in zip(mods, ["1 s", "7 min", "3 s"])], color=TEXTO)
ax.set_xlim(.14, .2); ax.set_xlabel("NDCG@10 de la lista (1 a 4 estrenos + modelo)"); ax.legend(frameon=False, loc="lower right")
ax.set_title("Modelo de la parte personal (y tiempo de entrenamiento)", loc="left", color=TEXTO, fontsize=10.5)
ax.grid(axis="y", visible=False)

fig.tight_layout(); fig.savefig(OUT / "decisiones.png", dpi=150); plt.close(fig)
print(f"\nGráficos en {OUT}")
