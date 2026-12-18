"""Prototipo de diseño: ¿qué "lo más popular" es el rival más difícil?

Cambia la ventana de tiempo y quiénes cuentan: todos, o solo quienes ya usaban
MovieLens antes de esa ventana (un usuario nuevo carga de golpe películas viejas).

  python scripts/prototipos/07_baseline.py
"""
import numpy as np
import pandas as pd

from comun import CORTE, ENTRADAS, N_ITEMS, bloque, ease, ent, eval_u, gram, ic, items, ndcg, top, v, vi, vu

rel = np.zeros((len(eval_u), N_ITEMS), dtype=bool)
m = v["rating"].to_numpy() >= 4
rel[vu[m], vi[m]] = True
primera = ent.groupby("userId")["timestamp"].min()
alta = ent["userId"].map(primera)

x = {}
for dias in (30, 90, 180, 365, 730):
    desde = CORTE - dias * 86400
    rec = ent[ent["timestamp"] >= desde]
    for quien, d in (("todos", rec), ("con historial previo", rec[alta.loc[rec.index] < desde])):
        for que, dd in (("vistas", d), ("notas >= 4", d[d["rating"] >= 4])):
            n = dd["movieId"].value_counts().reindex(items).fillna(0).to_numpy()
            x[f"{dias:>3} días, {quien}, {que}"] = ndcg(top(lambda a, b: np.tile(n, (b - a, 1))), rel)
w = ENTRADAS["solo >= 4"]
B = ease(gram(w), 1000)
e = ndcg(top(lambda a, b: bloque(w, a, b) @ B), rel)
print(f"EASE: {e.mean():.4f}")
for n, p in sorted(x.items(), key=lambda t: -t[1].mean()):
    print(f"{n:46s} {p.mean():.4f} | EASE - este {ic(e - p)} ({e.mean() / p.mean():.2f} veces)")

# ¿La personalización suma algo por encima de la actualidad? puntaje de EASE × popularidad reciente^g
rec = ent[(ent["timestamp"] >= CORTE - 90 * 86400) & (ent["rating"] >= 4)]
p90 = rec["movieId"].value_counts().reindex(items).fillna(0).to_numpy() + 1
fuerte = x[" 90 días, todos, notas >= 4"]
print("\nEASE × popularidad de 90 días^g (g = 0 es EASE solo)")
mezcla = {}
for g in (0, 0.1, 0.2, 0.3, 0.5, 0.7, 1, 1.5):
    mezcla[g] = ndcg(top(lambda a, b: np.maximum(bloque(w, a, b) @ B, 1e-6) * p90**g), rel)
    print(f"  g={g:<4} {mezcla[g].mean():.4f} | vs EASE {ic(mezcla[g] - e)} | vs popularidad 90 días {ic(mezcla[g] - fuerte)} ({mezcla[g].mean() / fuerte.mean():.2f} veces)")

# g elegido con la mitad de los usuarios y medido en la otra mitad
difs = []
for s in range(20):
    u = np.random.default_rng(s).permutation(len(e)); A, T = u[:len(u) // 2], u[len(u) // 2:]
    g = max(mezcla, key=lambda k: mezcla[k][A].mean())
    difs.append((g, mezcla[g][T].mean() / fuerte[T].mean()))
print("  g elegido en una mitad y medido en la otra:", pd.Series([d[0] for d in difs]).value_counts().to_dict(),
      f"| veces la popularidad de 90 días: {min(d[1] for d in difs):.2f} a {max(d[1] for d in difs):.2f}")
