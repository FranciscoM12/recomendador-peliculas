"""Prototipo de diseño: ¿conviene que pesen más las películas vistas hace poco?

Idea de Francisco (18/12/2026): lo que vio hace años quizás hoy no le gusta tanto
("Rápidos y furiosos la vi hace mucho"). Se prueba sin tocar el modelo: EASE aprende igual
(notas de 4 o más, λ = 1.000) y solo cambia el vector de cada usuario al recomendar.
Cada gusto pesa 0,5 ^ (antigüedad / vida media): con vida media de 2 años, un gusto de hace
2 años vale la mitad y uno de hace 4, un cuarto. "Sin vida media" es la lista elegida.

Se mide EASE solo y la lista entera (1 a 4 estrenos y el resto EASE), y aparte los usuarios
cuyos gustos abarcan más de 3 años, que son los que más podrían cambiar.
Cuidado: en MovieLens la fecha es la de la nota, no la de cuando la vio.

  python scripts/prototipos/26_peso_reciente.py
  ANIO=2021 python scripts/prototipos/26_peso_reciente.py
"""
import numpy as np
import pandas as pd

from comun import ANIO, CORTE, ENTRADAS, bloque, e, ease, gram, ic, ndcg, top, ui
from lista import armar, lugares, n_u, p90, reciente, rel

w = ENTRADAS["solo >= 4"]
B = ease(gram(w), 1000)
ts = e["timestamp"].to_numpy()
edad = (CORTE - ts) / (365.25 * 86400)                       # años entre el gusto y el 1 de enero de ANIO

# Cuántos años abarcan los gustos de cada usuario evaluado (fechas de las notas)
g = (w > 0) & (ui < n_u)
d = pd.DataFrame({"u": ui[g], "ts": ts[g]}).groupby("u")["ts"].agg(["min", "max"])
lapso = np.zeros(n_u)
lapso[d.index] = (d["max"] - d["min"]) / (365.25 * 86400)
U = np.flatnonzero(rel.sum(1) > 0)                            # los que ndcg() cuenta, en el mismo orden
largo = lapso[U] > 3
print(f"Usuarios evaluados: {len(U)} | con gustos que abarcan más de 3 años: {largo.mean():.1%} | "
      f"antigüedad mediana de un gusto: {np.median(edad[g]):.1f} años")


def listas(pesos):
    personal = top(lambda a, b: bloque(pesos, a, b) @ B)
    estrenos = top(lambda a, b: np.where(reciente, np.maximum(bloque(pesos, a, b) @ B, 1e-6) * p90**2, -1e9))
    return ndcg(personal, rel), ndcg(armar({"estrenos": estrenos, "personal": personal}, lugares(1, 4)), rel)


base_ease, base_lista = listas(w)
print(f"\n=== {ANIO} | sin vida media: EASE solo {base_ease.mean():.4f}, lista {base_lista.mean():.4f} ===")
print(f"{'vida media':12s} {'EASE solo':>8s}  {'dif. EASE solo':28s} {'lista':>7s}  {'dif. lista':28s} dif. lista, gustos de más de 3 años")
for h in (8, 4, 2, 1, 0.5):
    x_ease, x_lista = listas((w * 0.5 ** (edad / h)).astype("float32"))
    print(f"{h:>5} años   {x_ease.mean():.4f}  {ic(x_ease - base_ease):28s} {x_lista.mean():.4f}  "
          f"{ic(x_lista - base_lista):28s} {ic((x_lista - base_lista)[largo])}")
