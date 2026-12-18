"""EASE paso a paso con 6 películas, para entender qué hace. Mismas cuentas que ease() de comun.py.

Usa las notas de 4 o más anteriores a 2022 (igual que la validación), pero solo de estas 6 películas
y de todos los usuarios. No toca 2022 ni 2023.

  python scripts/prototipos/21_ejemplo_chico.py
"""
from pathlib import Path

import numpy as np
import pandas as pd

RAW = Path(__file__).resolve().parents[2] / "data" / "raw"
LAMBDA = 1000
pelis = {1: "Toy Story", 3114: "Toy Story 2", 4306: "Shrek", 2571: "Matrix", 2959: "Fight Club", 8533: "Notebook"}
cortos = list(pelis.values())
pd.set_option("display.width", 140)

r = pd.read_csv(RAW / "movielens/ratings.csv", usecols=["userId", "movieId", "rating", "timestamp"])
r = r[(r["timestamp"] < pd.Timestamp("2022-01-01").timestamp()) & (r["rating"] >= 4) & r["movieId"].isin(pelis)]

# Paso 1: X, usuarios x películas, 1 si le puso 4 o más
X = pd.crosstab(r["userId"], r["movieId"]).reindex(columns=list(pelis)).fillna(0).clip(0, 1).to_numpy("float64")
print(f"Paso 1. X tiene {X.shape[0]:,} usuarios x {X.shape[1]} películas. Ejemplo de 5 filas:")
print(pd.DataFrame(X[[0, 1, 2, 3, 4]].astype(int), columns=cortos).to_string(), "\n")

# Paso 2: G = X'X, a cuántos les gustaron las dos
G = X.T @ X
print("Paso 2. G = X'X: a cuántos usuarios les gustaron las dos (diagonal: a cuántos les gustó esa)")
print(pd.DataFrame(G.astype(int), index=cortos, columns=cortos).to_string(), "\n")

# Paso 3: P = (G + lambda I)^-1 ;  B = -P / diag(P), diagonal 0
P = np.linalg.inv(G + LAMBDA * np.eye(len(pelis)))
B = -P / np.diag(P)
np.fill_diagonal(B, 0)
print(f"Paso 3. B (lambda = {LAMBDA}). Fila = te gustó esa; columna = cuánto sube esta otra")
print(pd.DataFrame(B, index=cortos, columns=cortos).round(3).to_string(), "\n")

# Comparación: contar coincidencias (ítem-ítem clásico) en proporción
print("Comparación: de los que les gustó la fila, qué % gustó también la columna (contar coincidencias)")
print(pd.DataFrame(G / np.diag(G)[:, None] * 100, index=cortos, columns=cortos).round(0).astype(int).to_string(), "\n")

# Paso 4: recomendar a un usuario inventado
for gusto in (["Toy Story", "Matrix"], ["Shrek"]):
    x = np.array([1.0 if c in gusto else 0.0 for c in cortos])
    s = x @ B
    print(f"Paso 4. Usuario al que le gustaron {' y '.join(gusto)}:")
    for k in np.argsort(-s):
        if x[k] == 0:
            partes = " + ".join(f"{B[cortos.index(g), k]:.3f} ({g})" for g in gusto)
            print(f"   {cortos[k]:12s} puntaje {s[k]:.3f} = {partes}")
    print()
