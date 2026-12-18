"""Métricas vectorizadas de los prototipos. 05_reproducir_clase.py las compara con las de la clase."""
import numpy as np

K = 10
rng = np.random.default_rng(0)
desc = 1 / np.log2(np.arange(K) + 2)
idcg = np.concatenate([[0], np.cumsum(desc)])


def ndcg(lista, rel):
    n = rel.sum(1)
    ok = n > 0
    dcg = (np.take_along_axis(rel, lista, 1) * desc).sum(1)
    return dcg[ok] / idcg[np.minimum(n[ok], K)]


def ic(x):
    m = x[rng.integers(0, len(x), (1000, len(x)))].mean(1)
    return f"{x.mean():+.4f} [{np.percentile(m, 2.5):+.4f}; {np.percentile(m, 97.5):+.4f}]"
