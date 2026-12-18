"""Prototipo de diseño: ¿conviene una perilla acierto/descubrimiento por usuario?

La perilla es beta (ver 02): el puntaje se divide por popularidad^beta.
Rasgo de cada usuario: qué tan poco conocidas son las películas que le gustaron
antes de 2022 (promedio de -log2 de la proporción de usuarios que las vio en 2021).

  python scripts/prototipos/03_perilla_por_usuario.py
"""
import numpy as np
import pandas as pd

from comun import ENTRADAS, K, N_ITEMS, bloque, ease, ent, eval_u, gram, ic, items, ini, popularidad, top, v, vi, vu, idcg, desc

n_u = len(eval_u)
rel = np.zeros((n_u, N_ITEMS), dtype=bool)
m = v["rating"].to_numpy() >= 4
rel[vu[m], vi[m]] = True

reciente = ent[ent["timestamp"] >= pd.Timestamp("2021-01-01").timestamp()]
pop = reciente["movieId"].value_counts().reindex(items).fillna(0).to_numpy() + 1
nov = -np.log2(pop / reciente["userId"].nunique())      # novedad de cada película

w = ENTRADAS["solo >= 4"]
B = ease(gram(w), 1000)
BETAS = np.array([-0.2, -0.1, 0, 0.1, 0.2, 0.3, 0.4, 0.5])
L = np.stack([top(lambda d, h: np.maximum(bloque(w, d, h) @ B, 0) / pop**b) for b in BETAS])   # beta × usuario × K

n_rel = rel.sum(1)
gustos = np.vstack([bloque(w, d, min(d + 2000, n_u)) for d in range(0, n_u, 2000)]) > 0
n_gustos = gustos.sum(1)
ok = (n_rel > 0) & (n_gustos >= 5)
rasgo = (gustos @ nov) / np.maximum(n_gustos, 1)
futuro = (rel @ nov) / np.maximum(n_rel, 1)


def spearman(a, b):
    return np.corrcoef(pd.Series(a).rank(), pd.Series(b).rank())[0, 1]


def ndcg_u(lista):
    return (np.take_along_axis(rel, lista, 1) * desc).sum(1) / idcg[np.clip(n_rel, 1, K)]


N = np.stack([ndcg_u(l) for l in L])                    # beta × usuario
NOV = nov[L].mean(2)
U = np.flatnonzero(ok)
print(f"{len(U)} usuarios (5 o más gustos previos y al menos un acierto posible en 2022)")

# 1. ¿El rasgo es estable? Si no lo fuera, personalizar no tendría sentido.
muchos = U[n_rel[U] >= 5]
print(f"\n1. Correlación (Spearman) entre rasgo antes de 2022 y en 2022: "
      f"{spearman(rasgo[U], futuro[U]):.2f}; con 5 o más aciertos posibles: "
      f"{spearman(rasgo[muchos], futuro[muchos]):.2f}")

# 2. ¿A cada grupo le sirve una perilla distinta?
q = pd.Series(np.nan, index=range(n_u)); q[U] = pd.qcut(rasgo[U], 5, labels=False)
q = q.to_numpy()
print("\n2. NDCG@10 por grupo (1 = gustos más populares, 5 = menos conocidos) y beta")
print(pd.DataFrame({f"grupo {g+1}": N[:, q == g].mean(1) for g in range(5)}, index=BETAS).T.round(4).to_string())
print("novedad media de sus gustos:", [round(float(rasgo[q == g].mean()), 2) for g in range(5)])

i0 = int(np.flatnonzero(BETAS == 0)[0])
en100 = np.isin(L[i0], np.argsort(-pop)[:100]).sum(1)
print("\nSin perilla (beta 0), ¿el modelo ya se adapta a cada grupo?")
print("novedad media de lo recomendado:", [round(float(NOV[i0, q == g].mean()), 2) for g in range(5)])
print("de cada 10, entre las 100 más vistas:", [round(float(en100[q == g].mean()), 1) for g in range(5)])
print(f"correlación entre el rasgo y la novedad de lo recomendado: {spearman(rasgo[U], NOV[i0, U]):.2f}")
base = popularidad(pd.Timestamp("2021-01-01").timestamp())
print("popularidad de 2021, NDCG@10 por grupo:", [round(float(ndcg_u(base)[q == g].mean()), 4) for g in range(5)])
for b in (0.1, 0.2):
    j = int(np.flatnonzero(BETAS == b)[0])
    print(f"pérdida de NDCG por grupo con beta {b}:", [f"{N[j, q == g].mean() / N[i0, q == g].mean() - 1:+.0%}" for g in range(5)])


# 3. Políticas
def elegir(idx):
    """idx: índice de beta para cada usuario -> (ndcg, listas)"""
    u = np.arange(n_u)
    return N[idx, u], L[idx, u]


def resumen(nombre, idx):
    x, l = elegir(idx)
    nv = nov[l[U]].mean()
    curva = NOV[:, U].mean(1)                            # crece con beta
    assert (np.diff(curva) > 0).all()
    igual = np.interp(nv, curva, np.arange(len(BETAS)))
    a, f = int(np.floor(igual)), igual % 1               # perilla única con la misma novedad media
    ref = N[a] * (1 - f) + N[min(a + 1, len(BETAS) - 1)] * f
    print(f"{nombre:34s} NDCG {x[U].mean():.4f} | novedad {nv:.2f} | cobertura {len(np.unique(l[U]))/N_ITEMS:.1%}"
          f" | vs perilla única con igual novedad {ic((x - ref)[U])}")
    return x


print("\n3. Perilla única")
for b in (0, 0.1, 0.2, 0.3, 0.4):
    resumen(f"beta={b} para todos", np.full(n_u, np.flatnonzero(BETAS == b)[0]))

pct = np.zeros(n_u); pct[U] = pd.Series(rasgo[U]).rank(pct=True).to_numpy()
lineal = i0 + np.clip(np.round(pct * 4), 0, 4).astype(int)         # de 0 a 0,4 según el rasgo
objetivo = np.abs(NOV - rasgo[None, :])
calibrada = objetivo.argmin(0)                                     # la lista que más se parece a sus gustos
rng = np.random.default_rng(1)


def mezclar(idx):
    z = idx.copy(); z[U] = rng.permutation(idx[U]); return z


print("\n4. Perilla por usuario")
xl = resumen("según rasgo (0 a 0,4)", lineal)
xm = resumen("CONTROL: la misma, al azar", mezclar(lineal))
xi = resumen("CONTROL: al revés", i0 + (4 - (lineal - i0)))
xc = resumen("calibrada a sus gustos", calibrada)
xcm = resumen("CONTROL: calibrada, al azar", mezclar(calibrada))
print("según rasgo - al azar:", ic((xl - xm)[U]), "| calibrada - al azar:", ic((xc - xcm)[U]))
print("según rasgo - beta 0,2 para todos:", ic((xl - N[i0 + 2])[U]))
print("betas de la calibrada:", dict(zip(BETAS.tolist(), np.bincount(calibrada[U], minlength=len(BETAS)).tolist())))

# 5. Regla aprendida: mejor beta de cada grupo en la mitad de los usuarios, medida en la otra mitad
difs = []
for s in range(20):
    mitad = np.random.default_rng(s).permutation(U); A, T = mitad[:len(U)//2], mitad[len(U)//2:]
    mejor_g = [N[:, A[q[A] == g]].mean(1).argmax() for g in range(5)]
    mejor_1 = N[:, A].mean(1).argmax()
    difs.append(np.mean([N[mejor_g[int(q[u])], u] - N[mejor_1, u] for u in T]))
print(f"\n5. Solo por acierto: perilla por grupo - perilla única, en usuarios no usados para elegir: "
      f"{np.mean(difs):+.4f} (20 particiones, de {min(difs):+.4f} a {max(difs):+.4f})")
