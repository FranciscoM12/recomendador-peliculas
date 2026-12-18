"""¿Nuestro código mide bien? Reproduce la tabla de la clase 3 con ml-latest-small.

Mismo protocolo que clase_3_recomendadores.ipynb (secciones 15 a 17). Única
diferencia: el contenido usa géneros y directores, sin elenco, porque no bajamos
title.principals de IMDb. Afecta solo a "Contenido" y a "Híbrido".

Baja ml-latest-small (1 MB, GroupLens) si no está. No se sube a GitHub.
  python scripts/prototipos/05_reproducir_clase.py
"""
import io
import math
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd
import requests
from scipy import sparse
from sklearn.decomposition import TruncatedSVD
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.preprocessing import normalize

import metricas

RAW = Path(__file__).resolve().parents[2] / "data" / "raw"
ML = RAW / "ml-latest-small"
if not ML.exists():
    z = requests.get("https://files.grouplens.org/datasets/movielens/ml-latest-small.zip", timeout=60)
    z.raise_for_status()
    with zipfile.ZipFile(io.BytesIO(z.content)) as f:
        ML.mkdir()
        for n in ("ratings.csv", "movies.csv", "links.csv", "README.txt"):
            (ML / n).write_bytes(f.read(f"ml-latest-small/{n}"))

N_PRUEBA, UMBRAL, MIN_VISTAS, K, ALFA = 5, 4.0, 5, 10, 0.7
r, pelis = pd.read_csv(ML / "ratings.csv"), pd.read_csv(ML / "movies.csv").set_index("movieId")["title"]
links = pd.read_csv(ML / "links.csv", dtype={"imdbId": str})
links["tconst"] = "tt" + links["imdbId"].str.zfill(7)
print(f"{len(r):,} ratings | {r.userId.nunique()} usuarios | {r.movieId.nunique():,} películas")

# Separación de la clase: últimas 5 calificaciones de cada usuario
r = r.sort_values(["userId", "timestamp"])
fin = r.groupby("userId").cumcount(ascending=False)
ent, pru = r[fin >= N_PRUEBA], r[fin < N_PRUEBA]
vistas = ent.groupby("movieId").size()
cand = np.array(sorted(vistas[vistas >= MIN_VISTAS].index)); ii = {m: j for j, m in enumerate(cand)}
usu = np.array(sorted(ent.userId.unique())); iu = {u: i for i, u in enumerate(usu)}
ent = ent[ent.movieId.isin(ii)]


def matriz(d):
    return sparse.csr_matrix((np.ones(len(d)), (d.userId.map(iu), d.movieId.map(ii))), shape=(len(usu), len(cand)))


X, G = matriz(ent), matriz(ent[ent.rating >= UMBRAL])
rel = pru[(pru.rating >= UMBRAL) & pru.movieId.isin(ii)].groupby("userId")["movieId"].apply(set)
print(f"{len(usu)} usuarios | {len(cand)} candidatas | {len(rel)} usuarios evaluados (la clase dice 526)")

# Contenido: géneros y directores de IMDb
ids = set(links.tconst)
leer = lambda n, c: pd.concat(t[t.tconst.isin(ids)] for t in pd.read_csv(
    RAW / "imdb" / n, sep="\t", usecols=["tconst", c], na_values="\\N", quoting=3, chunksize=1_000_000, dtype=str))
meta = links.merge(leer("title.basics.tsv.gz", "genres"), how="left").merge(leer("title.crew.tsv.gz", "directors"), how="left")
tok = lambda s, p: s.fillna("").map(lambda x: " ".join(f"{p}_{t.strip().lower()}" for t in x.split(",") if t.strip()))
meta["doc"] = tok(meta.genres, "gen") + " " + tok(meta.directors, "dir")
F = normalize(TfidfVectorizer(token_pattern=r"\S+", min_df=2).fit_transform(meta.set_index("movieId").reindex(cand)["doc"].fillna("")))

pop = np.asarray(X.sum(0)).ravel()
Xn = normalize(X, axis=0); sim = (Xn.T @ Xn).toarray(); np.fill_diagonal(sim, 0)
svd = TruncatedSVD(n_components=50, random_state=0); svd_p = svd.fit_transform(X) @ svd.components_
cont = (normalize(G @ F) @ F.T).toarray()


def esc(M):
    a, b = M.min(1, keepdims=True), M.max(1, keepdims=True)
    return (M - a) / np.where(b > a, b - a, 1)


modelos = {"Popularidad": np.tile(pop, (len(usu), 1)), "Contenido*": cont, "Ítem-ítem": X @ sim,
           "SVD": svd_p, "Híbrido*": ALFA * esc(svd_p) + (1 - ALFA) * esc(cont)}
vistos = X.tolil().rows


def top_k(M, i):
    f = M[i].astype(float).copy(); f[vistos[i]] = -np.inf
    m = np.argpartition(-f, K)[:K]
    return list(cand[m[np.argsort(-f[m])]])


def ndcg(l, t):
    return sum(1 / math.log2(p + 2) for p, m in enumerate(l) if m in t) / sum(1 / math.log2(p + 2) for p in range(min(len(t), K)))


filas, por_u, listas = {}, {}, {}
for n, M in modelos.items():
    L = {u: top_k(M, iu[u]) for u in rel.index}; listas[n] = L
    por_u[n] = np.array([ndcg(L[u], t) for u, t in rel.items()])
    filas[n] = {"precision": np.mean([len(set(L[u]) & t) / K for u, t in rel.items()]),
                "recall": np.mean([len(set(L[u]) & t) / len(t) for u, t in rel.items()]), "NDCG": por_u[n].mean(),
                "cobertura": len(set().union(*L.values())) / len(cand),
                "novedad": np.mean([np.mean([-math.log2(max(pop[ii[m]] / len(usu), 1e-9)) for m in l]) for l in L.values()])}
print(pd.DataFrame(filas).T.round(3).to_string())
# Las métricas rápidas que usan los demás prototipos tienen que dar lo mismo
R = np.zeros((len(rel), len(cand)), dtype=bool)
for f, t in enumerate(rel):
    R[f, [ii[m] for m in t]] = True
for n in modelos:
    rapida = metricas.ndcg(np.array([[ii[m] for m in listas[n][u]] for u in rel.index]), R)
    assert np.allclose(rapida, por_u[n]), n
print("Métricas rápidas = métricas de la clase, usuario por usuario: sí")
B = np.random.default_rng(0).integers(0, len(rel), (1000, len(rel)))


def ic(d):
    m = d[B].mean(1); return f"{d.mean():+.4f} [{np.percentile(m, 2.5):+.4f}; {np.percentile(m, 97.5):+.4f}]"


print("SVD - Popularidad       ", ic(por_u["SVD"] - por_u["Popularidad"]), "| clase: no incluye el 0")
print("Ítem-ítem - Popularidad ", ic(por_u["Ítem-ítem"] - por_u["Popularidad"]), "| clase: apenas mayor, incluye el 0")
print("Híbrido* - SVD          ", ic(por_u["Híbrido*"] - por_u["SVD"]), "| clase: no incluye el 0")
print("\nUsuario", rel.index[0])
for n in modelos:
    print(f"  {n:12s}", " | ".join(pelis[m] for m in listas[n][rel.index[0]][:5]))
