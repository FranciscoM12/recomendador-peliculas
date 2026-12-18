"""Parecido entre películas según su contenido (géneros, TF-IDF y embeddings de la sinopsis).

Lo usan los prototipos 17 en adelante. Los embeddings los calcula 15_sinopsis.py una sola vez
(data/raw/tmdb_sinopsis/emb_*.npy); acá solo se leen.
"""
import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import CountVectorizer, TfidfVectorizer

from comun import items
from lista import RAW

SIN = RAW / "tmdb_sinopsis"
sinopsis = pd.read_csv(SIN / "sinopsis_movielens.csv", keep_default_na=False)
texto = sinopsis.set_index("movieId")["overview_en"].reindex(items).fillna("").to_numpy()
generos = pd.read_csv(RAW / "movielens/movies.csv").set_index("movieId")["genres"].reindex(items).fillna("")


def _emb(nombre):
    E = pd.DataFrame(np.load(SIN / f"emb_{nombre}.npy"), index=sinopsis["movieId"]).reindex(items).fillna(0).to_numpy("float32")
    E[texto == ""] = 0
    return E


def _coseno(V):
    if hasattr(V, "multiply"):
        n = np.sqrt(np.asarray(V.multiply(V).sum(1)).ravel()); n[n == 0] = 1
        Vn = V.multiply(1 / n[:, None]).tocsr()
        S = (Vn @ Vn.T).toarray()
    else:
        n = np.linalg.norm(V, axis=1); n[n == 0] = 1
        Vn = V / n[:, None]
        S = Vn @ Vn.T
    S = S.astype("float32")
    np.fill_diagonal(S, 0)
    return S


REPRESENTACIONES = {
    "géneros": lambda: CountVectorizer(tokenizer=lambda s: s.split("|"), token_pattern=None, binary=True).fit_transform(generos),
    "TF-IDF": lambda: TfidfVectorizer(stop_words="english", min_df=2, sublinear_tf=True).fit_transform(texto),
    "embedding chico": lambda: _emb("chico"),
    "embedding grande": lambda: _emb("grande"),
}
PARECIDO = {n: _coseno(f()) for n, f in REPRESENTACIONES.items()}
