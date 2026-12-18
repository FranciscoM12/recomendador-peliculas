"""Prototipo de diseño: ¿saber de qué trata cada película mejora a EASE?

Cada película se describe de cuatro formas, de la más simple a la más elaborada:
  - géneros de MovieLens (control: lo que ya usaba la clase);
  - TF-IDF de la sinopsis en inglés (palabras, con más peso a las poco comunes);
  - embedding chico: all-MiniLM-L6-v2 (90 MB);
  - embedding grande: bge-large-en-v1.5 (1,3 GB).
El puntaje de contenido de una película para un usuario es su parecido promedio con las
películas que le gustaron (nota >= 4) antes del corte. Se mide cada forma sola y mezclada
con EASE, como en 12_combinar.py: (1 - peso) * EASE + peso * contenido, los dos llevados a
la misma escala para cada usuario. El peso se elige en 2022 y se usa sin cambios en 2021.

Control de popularidad: los modelos de lenguaje leyeron internet y quizás "saben" qué
películas son famosas. Por eso también se mide el acierto solo en películas poco conocidas
(fuera de las 1.000 más vistas del último año).

Necesita requirements-sinopsis.txt. Los embeddings se calculan una vez y se guardan en
data/raw/tmdb_sinopsis/emb_*.npy (también los usará el arranque en frío).

  python scripts/prototipos/15_sinopsis.py
  En PowerShell, para 2021:  $env:ANIO=2021; python scripts/prototipos/15_sinopsis.py
"""
import json
import time
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import CountVectorizer, TfidfVectorizer

from comun import ANIO, CORTE, N_ITEMS, bloque, ease, ent, ic, items, ndcg, top
from lista import RAW, armar, catalogo_argentino, lugares, p90, reciente, rel
from modelos import G, w

SIN = RAW / "tmdb_sinopsis"
PESOS = Path(__file__).with_name("15_pesos_elegidos.json")
MODELOS_LM = {"embedding chico": "sentence-transformers/all-MiniLM-L6-v2",
              "embedding grande": "BAAI/bge-large-en-v1.5"}

# --- Texto de cada película (las 4.081 bajadas), en el orden de items
sinopsis = pd.read_csv(SIN / "sinopsis_movielens.csv", keep_default_na=False)
texto = sinopsis.set_index("movieId")["overview_en"].reindex(items).fillna("").to_numpy()
generos = pd.read_csv(RAW / "movielens/movies.csv").set_index("movieId")["genres"].reindex(items).fillna("")
print(f"Películas sin sinopsis entre las {N_ITEMS}: {(texto == '').sum()}", flush=True)


def embeddings(nombre):
    """Calcula (una sola vez) el embedding de las 4.081 sinopsis y lo devuelve en el orden de items."""
    archivo = SIN / f"emb_{nombre.split()[-1]}.npy"
    if not archivo.exists():
        from sentence_transformers import SentenceTransformer
        t = time.time()
        m = SentenceTransformer(MODELOS_LM[nombre], device="cpu")
        E = m.encode(sinopsis["overview_en"].tolist(), batch_size=64, normalize_embeddings=True, show_progress_bar=False)
        np.save(archivo, E.astype("float32"))
        print(f"  {nombre}: {E.shape[1]} números por película, {time.time() - t:.0f} s", flush=True)
    E = pd.DataFrame(np.load(archivo), index=sinopsis["movieId"]).reindex(items).fillna(0).to_numpy("float32")
    E[texto == ""] = 0                                 # sin sinopsis: no se parece a nada
    return E


def normalizar(V):
    n = np.sqrt(np.asarray(V.multiply(V).sum(1)).ravel()) if hasattr(V, "multiply") else np.linalg.norm(V, axis=1)
    n[n == 0] = 1
    return (V.multiply(1 / n[:, None]).tocsr() if hasattr(V, "multiply") else V / n[:, None])


repr_ = {
    "géneros": CountVectorizer(tokenizer=lambda s: s.split("|"), token_pattern=None, binary=True).fit_transform(generos),
    "TF-IDF": TfidfVectorizer(stop_words="english", min_df=2, sublinear_tf=True).fit_transform(texto),
    **{n: embeddings(n) for n in MODELOS_LM},
}
PARECIDO = {}
for n, V in repr_.items():                             # parecido coseno entre películas, sin la diagonal
    Vn = normalizar(V)
    S = (Vn @ Vn.T)
    S = (S.toarray() if hasattr(S, "toarray") else S).astype("float32")
    np.fill_diagonal(S, 0)
    PARECIDO[n] = S

B = ease(G, 1000)
f_ease = lambda a, b: bloque(w, a, b) @ B
escala = lambda S: (S - S.mean(1, keepdims=True)) / np.maximum(S.std(1, keepdims=True), 1e-9)
n_est = lugares(1, 4)

# Películas poco conocidas: fuera de las 1.000 más vistas del último año
p365 = ent[ent["timestamp"] >= CORTE - 365 * 86400]["movieId"].value_counts().reindex(items).fillna(0).to_numpy()
poco = ~np.isin(np.arange(N_ITEMS), np.argsort(-p365)[:1000])


def listas(mas, n, pesos):
    solo = lambda S, m: np.where(m, S, -1e9)
    estrenos = top(lambda a, b: solo(np.maximum(f_ease(a, b), 1e-6) * p90**2, mas & reciente))
    S = PARECIDO[n]
    out = {}
    for p in pesos:
        punt = (lambda a, b: bloque(w, a, b) @ S) if p == 1 else \
               (lambda a, b, p=p: (1 - p) * escala(f_ease(a, b)) + p * escala(bloque(w, a, b) @ S))
        s = top(lambda a, b: solo(punt(a, b), mas))
        out[p] = {"solo": s, "lista": armar({"estrenos": estrenos, "personal": s}, n_est)}
    return out


todas = np.ones(N_ITEMS, bool)
if ANIO == 2022:
    grilla = [0, 0.05, 0.1, 0.2, 0.3, 0.5, 1]
    elegidos = {}
    print("\nNDCG@10 de la lista según el peso del contenido, 2022 (0 = EASE solo, 1 = contenido solo)")
    print("  " + " ".join(f"{p:>7}" for p in grilla))
    for n in PARECIDO:
        L = listas(todas, n, grilla)
        x = {p: ndcg(L[p]["lista"], rel).mean() for p in grilla}
        elegidos[n] = max(grilla[:-1], key=x.get)       # el contenido solo no es candidato a reemplazar a EASE
        print(f"  {' '.join(f'{x[p]:.4f}' for p in grilla)}  {n}", flush=True)
    PESOS.write_text(json.dumps(elegidos, ensure_ascii=False))
elif PESOS.exists():
    elegidos = json.loads(PESOS.read_text())
else:
    raise SystemExit("Faltan los pesos elegidos: correr primero 2022")
print(f"\nPeso del contenido elegido en 2022: {elegidos}")

for titulo, mas in (("Todas las películas", todas), ("Catálogo argentino", catalogo_argentino())):
    r = rel & mas
    U = np.flatnonzero(r.sum(1) > 0)
    rp = r & poco
    rival = ndcg(top(lambda a, b: np.tile(np.where(mas, p90, -1e9), (b - a, 1))), r)
    print(f"\n=== {titulo}, {ANIO}: {len(U)} usuarios ({(rp.sum(1) > 0).sum()} con aciertos en poco conocidas) | rival {rival.mean():.4f} ===")
    base = listas(mas, "géneros", [0])[0]
    e0 = {f: ndcg(base[f], r) for f in ("solo", "lista")}
    e0p = ndcg(base["lista"], rp)
    print(f"EASE solo: {e0['solo'].mean():.4f} | en la lista: {e0['lista'].mean():.4f} | lista, poco conocidas: {e0p.mean():.4f}")
    for n, p in elegidos.items():
        L = listas(mas, n, [1] + ([p] if p else []))
        x1 = ndcg(L[1]["solo"], r)
        linea = f"{n:17s} solo {x1.mean():.4f} (vs EASE {ic(x1 - e0['solo'])})"
        if p:
            xl, xp = ndcg(L[p]["lista"], r), ndcg(L[p]["lista"], rp)
            l = L[p]["lista"]
            linea += (f" | mezcla {p}: lista {xl.mean():.4f}, vs EASE {ic(xl - e0['lista'])} | poco conocidas vs EASE {ic(xp - e0p)} | "
                      f"cobertura {len(np.unique(l[U])) / mas.sum():.1%} (EASE {len(np.unique(base['lista'][U])) / mas.sum():.1%})")
        else:
            linea += " | ninguna mezcla mejora a EASE en 2022"
        print(linea, flush=True)
