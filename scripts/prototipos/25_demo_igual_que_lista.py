"""Comprobación: el motor de la demo (demo/motor.py) arma la misma lista que lista.py.

Con el mismo EASE (2022, 50.000 usuarios, λ = 1.000), a 500 usuarios evaluados al azar se les
arma la lista de dos formas: con lista.py (como 10_estrenos_segun_historial.py, estrenos 1 a 4)
y con el motor de la demo, que recibe sus notas de 4 o más como gustos. Tienen que coincidir la
cantidad de estrenos, las listas (salvo empates exactos) y el NDCG@10.

  python scripts/prototipos/25_demo_igual_que_lista.py
"""
import sys

import numpy as np
import pandas as pd

from comun import ANIO, ENTRADAS, N_ITEMS, ROOT, bloque, e, ease, gram, ii, ini, items, ndcg, nota, top
import lista
from lista import armar, catalogo_argentino, lugares, n_u, p90, reciente, rel

sys.path.insert(0, str(ROOT / "demo"))
import motor  # noqa: E402

w = ENTRADAS["solo >= 4"]
B = ease(gram(w), 1000)
pop = lambda a, b: np.maximum(bloque(w, a, b) @ B, 1e-6) * p90**2
P = {"estrenos": top(lambda a, b: np.where(reciente, pop(a, b), -1e9)),
     "personal": top(lambda a, b: bloque(w, a, b) @ B)}
n_ref = lugares(1, 4)
ref = armar(P, n_ref)

vacio = np.array([""] * N_ITEMS)
m = motor.Modelo(items=items, titulo=vacio, anio=lista.estreno, generos=vacio, p90=p90,
                 vistas=np.zeros(N_ITEMS), p_no=np.zeros(N_ITEMS), en_ar=catalogo_argentino(), G=None,
                 media_estrenos=float(lista.d["nueva"].mean()), anio_datos=ANIO - 1, fecha_fin="",
                 n_usuarios=0, fijas=[], nombres=None)

U = np.sort(np.random.default_rng(0).choice(np.flatnonzero(rel.sum(1) > 0), 500, replace=False))
ts = e["timestamp"].to_numpy()
mias, igual_n = [], 0
for u in U:
    s = slice(ini[u], ini[u + 1])
    gusta = nota[s] >= 4
    g = pd.DataFrame({"idx": ii[s][gusta], "fecha": pd.to_datetime(ts[s][gusta], unit="s"),
                      "peso": 1.0, "origen": "me gusta"})
    conocidas = np.zeros(N_ITEMS, bool)
    conocidas[ii[s]] = True
    n_est = motor.lugares_estreno(g, m)["lugares"]
    igual_n += n_est == n_ref[u]
    mias.append(motor.recomendar(m, B, motor.vector(g, N_ITEMS), conocidas, n_est)["idx"].to_numpy())
mias = np.array(mias)

identicas = (mias == ref[U]).all(1)
print(f"\n{ANIO}, {len(U)} usuarios evaluados al azar")
print(f"  cantidad de estrenos igual: {igual_n} de {len(U)}")
print(f"  lista idéntica:             {identicas.sum()} de {len(U)}")
print(f"  NDCG@10 lista.py {ndcg(ref[U], rel[U]).mean():.4f} | motor de la demo {ndcg(mias, rel[U]).mean():.4f}")
for u in U[~identicas][:5]:
    k = int(np.searchsorted(U, u))
    print(f"  distinta (usuario {u}): lista.py {ref[u].tolist()} | motor {mias[k].tolist()}")
