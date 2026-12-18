"""EASE, SVD y ALS entrenados con las notas >= 4. Los usan los prototipos 11 en adelante."""
import numpy as np
from scipy import sparse
from threadpoolctl import threadpool_limits

from comun import ENTRADAS, N_ITEMS, bloque, ease, entren_u, gram, ii, ui
from lista import n_u

w = ENTRADAS["solo >= 4"]
s = w > 0
X = sparse.csr_matrix((np.ones(s.sum(), "float32"), (ui[s], ii[s])), shape=(len(entren_u), N_ITEMS))
G = gram(w)


# --- Cada modelo devuelve una función (desde, hasta) -> puntajes de esos usuarios
def modelo_ease(lam):
    B = ease(G, lam)
    return lambda a, b: bloque(w, a, b) @ B


_, V = np.linalg.eigh(G)                           # los vectores de la SVD de X, de menor a mayor
V = V[:, ::-1].astype("float32")


def modelo_svd(d):
    return lambda a, b: (bloque(w, a, b) @ V[:, :d]) @ V[:, :d].T


def mitad_als(M, F, a0, reg):
    """Ajusta una fila por vez con F fijo (iALS de Rendle et al., 2021)."""
    d = F.shape[1]
    base, out = a0 * (F.T @ F), np.zeros((M.shape[0], d), "float32")
    for x in range(0, M.shape[0], 1000):
        h = min(x + 1000, M.shape[0])
        A, c = np.empty((h - x, d, d), "float32"), np.empty((h - x, d, 1), "float32")
        for k in range(x, h):
            Fk = F[M.indices[M.indptr[k]:M.indptr[k + 1]]]
            A[k - x] = base + Fk.T @ Fk
            A[k - x].flat[::d + 1] += reg * (len(Fk) + a0 * len(F))
            c[k - x, :, 0] = Fk.sum(0)
        # Con muchos hilos, OpenBLAS (Windows) resuelve estos sistemas chicos 17 veces más lento
        with threadpool_limits(1):
            out[x:h] = np.linalg.solve(A, c)[:, :, 0]
    return out


Xt = X.T.tocsr()


def modelo_als(d, a0, reg, vueltas=12):
    I = (np.random.default_rng(0).normal(0, 0.1 / np.sqrt(d), (N_ITEMS, d))).astype("float32")
    for _ in range(vueltas):
        Us = mitad_als(X, I, a0, reg)
        I = mitad_als(Xt, Us, a0, reg)
    Us = mitad_als(X[:n_u], I, a0, reg)
    return lambda a, b: Us[a:b] @ I.T


MODELOS = {"EASE": modelo_ease, "SVD": modelo_svd, "ALS": modelo_als}
