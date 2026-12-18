"""La lista elegida: 1 a 4 estrenos según el historial y el resto personales. La usan los prototipos 10 en adelante."""
from pathlib import Path

import numpy as np
import pandas as pd

from comun import ANIO, CORTE, K, N_ITEMS, e, ent, eval_u, ii, items, nota, ui, v, vi, vu

RAW = Path(__file__).resolve().parents[2] / "data" / "raw"
n_u = len(eval_u)
titulos = pd.read_csv(RAW / "movielens/movies.csv").set_index("movieId")["title"]
estreno = titulos.str.extract(r"\((\d{4})\)\s*$")[0].astype(float).reindex(items).to_numpy()
reciente = ANIO - 1 - estreno <= 2
gusto_v = v["rating"].to_numpy() >= 4
rel = np.zeros((n_u, N_ITEMS), dtype=bool)
rel[vu[gusto_v], vi[gusto_v]] = True

d90 = ent[(ent["timestamp"] >= CORTE - 90 * 86400) & (ent["rating"] >= 4)]
p90 = d90["movieId"].value_counts().reindex(items).fillna(0).to_numpy() + 1

# Rasgo: parte de estrenos en los últimos 20 gustos (con pocos gustos, se acerca a la media)
g = (nota >= 4) & (ui < n_u)
d = pd.DataFrame({"u": ui[g], "ts": e["timestamp"].to_numpy()[g], "i": ii[g]})
d["nueva"] = pd.to_datetime(d["ts"], unit="s").dt.year - estreno[d["i"]] <= 2
d = d.sort_values("ts", kind="stable").groupby("u").tail(20)
rasgo = (np.bincount(d["u"], d["nueva"], minlength=n_u) + 5 * d["nueva"].mean()) / (np.bincount(d["u"], minlength=n_u) + 5)


def lugares(lo, hi):
    return np.clip(np.rint(10 * rasgo), lo, hi).astype(int)


def armar(P, n_est, n_pop=0):
    """n_est[u] estrenos, después n_pop populares ahora y el resto personales, sin repetir."""
    out = np.empty((n_u, K), dtype=int)
    for u in range(n_u):
        l = list(P["estrenos"][u, :n_est[u]])
        for fuente, hasta in (("populares", n_est[u] + n_pop), ("personal", K)):
            if fuente in P:
                l += [x for x in P[fuente][u] if x not in l][:min(hasta, K) - len(l)]
        out[u] = l
    return out


def catalogo_argentino():
    cat = pd.read_csv(RAW / "tmdb/netflix_ar_movies.csv")["tmdbId"]
    links = pd.read_csv(RAW / "movielens/links.csv")
    return np.isin(items, links["movieId"][links["tmdbId"].isin(cat)])
