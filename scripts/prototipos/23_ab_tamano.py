"""Prototipo de diseño: cuántos usuarios y cuánto tiempo necesita el A/B test (decisión 8).

Métrica principal elegida: películas de la fila que el usuario termina de ver y no marca "no me gusta".
MovieLens no tiene reproducciones, así que se aproxima con las notas de los primeros D días después
del corte: una película de la lista que el usuario calificó con 4 o más en esos días es un éxito
(variante más amplia: 3 o más, por si "no marcó no me gusta" incluye las que le dieron igual).
Se cuenta por usuario, entre los que calificaron algo en esos días (los que "entraron" a la plataforma).

Para cada brazo (nuestra lista y el rival) se mide la media y el ruido de la métrica, y de ahí cuántos
usuarios por brazo hacen falta para detectar la diferencia con 95% de confianza y 80% de potencia:
    n = (1,96 + 0,84)² × (varianza nuestra + varianza rival) / efecto²
Lo que se ve sin conexión suele ser más que lo que se ve en el producto, así que se calcula también para
mejoras chicas: +5%, +10% y +25% de éxitos sobre el rival. CUPED: se descuenta lo que explica la actividad de cada usuario
en los D días anteriores al corte (el producto la conoce antes de empezar el test).

  python scripts/prototipos/23_ab_tamano.py
  En PowerShell, para 2021:  $env:ANIO=2021; python scripts/prototipos/23_ab_tamano.py
"""
import numpy as np

from comun import ANIO, CORTE, ENTRADAS, N_ITEMS, bloque, col, ease, ent, eval_u, fila, gram, ic, ndcg, top, val
from lista import armar, lugares, n_u, p90, reciente, rel

Z2 = (1.959964 + 0.841621) ** 2          # 95% de confianza (dos colas) y 80% de potencia
w = ENTRADAS["solo >= 4"]
B = ease(gram(w), 1000)
P = {"estrenos": top(lambda a, b: np.where(reciente, np.maximum(bloque(w, a, b) @ B, 1e-6) * p90**2, -1e9)),
     "personal": top(lambda a, b: bloque(w, a, b) @ B)}
nuestra, rival = armar(P, lugares(1, 4)), top(lambda a, b: np.tile(p90.astype(float), (b - a, 1)))
print(f"Control: NDCG@10 de todo {ANIO}, nuestra {ndcg(nuestra, rel).mean():.4f} | rival {ndcg(rival, rel).mean():.4f}")

dias_v = (val["timestamp"].to_numpy() - CORTE) / 86400
dias_e = (CORTE - ent["timestamp"].to_numpy()) / 86400
es_eval_v, es_eval_e = val["userId"].isin(eval_u).to_numpy(), ent["userId"].isin(eval_u).to_numpy()
miles = lambda n: f"{n / 1000:,.0f} mil".replace(",", ".") if n >= 10_000 else f"{n:,.0f}".replace(",", ".")


def tamano(y1, y0, efecto):
    return Z2 * (y1.var(ddof=1) + y0.var(ddof=1)) / efecto**2


MEJORAS = (0.05, 0.10, 0.25)
print(f"\n{ANIO}: usuarios por brazo para detectar el efecto observado | +5% / +10% / +25% sobre el rival "
      "(95% de confianza, 80% de potencia)")
for D in (7, 14, 28):
    vD = val[es_eval_v & (dias_v < D)]
    act = fila.loc[vD["userId"].unique()].to_numpy()
    eD = ent[es_eval_e & (dias_e <= D)]
    for umbral in (4, 3):
        s = vD[(vD["rating"] >= umbral) & vD["movieId"].isin(col.index)]
        R = np.zeros((n_u, N_ITEMS), bool)
        R[fila.loc[s["userId"]].to_numpy(), col.loc[s["movieId"]].to_numpy()] = True
        y1 = np.take_along_axis(R, nuestra, 1).sum(1)[act].astype(float)
        y0 = np.take_along_axis(R, rival, 1).sum(1)[act].astype(float)
        efecto = y1.mean() - y0.mean()
        # CUPED con la actividad previa: películas con esa nota en los D días anteriores
        antes = eD[eD["rating"] >= umbral]["userId"].value_counts().reindex(eval_u[act]).fillna(0).to_numpy()
        x = np.concatenate([antes, antes]); y = np.concatenate([y1, y0])
        rho = np.corrcoef(x, y)[0, 1]
        theta = np.cov(x, y)[0, 1] / x.var(ddof=1)
        a1, a0 = y1 - theta * (antes - antes.mean()), y0 - theta * (antes - antes.mean())
        deltas = [efecto] + [m * y0.mean() for m in MEJORAS]
        n = [tamano(y1, y0, d) for d in deltas]
        nc = [tamano(a1, a0, d) for d in deltas]
        print(f"\n  {D:2d} días, nota >= {umbral}: {len(act)} usuarios activos | éxitos por usuario: nuestra {y1.mean():.3f}, "
              f"rival {y0.mean():.3f} | efecto {ic(y1 - y0)} ({efecto / y0.mean():+.0%})")
        fmt = lambda ns: f"{miles(ns[0])} | " + " / ".join(miles(k) for k in ns[1:])
        print(f"     sin CUPED: {fmt(n)} || con CUPED (correlación {rho:.2f}): {fmt(nc)}")
        if umbral == 4:
            b1, b0 = (y1 > 0).astype(float), (y0 > 0).astype(float)
            print(f"     variante sí/no (al menos un éxito): nuestra {b1.mean():.1%}, rival {b0.mean():.1%} | "
                  + fmt([tamano(b1, b0, d) for d in [b1.mean() - b0.mean()] + [m * b0.mean() for m in MEJORAS]]))
