"""Paso 1c: chequeos del cruce MovieLens - IMDb - TMDB (punto 1 de la consigna).

Escribe docs/03_cruce.md. Correr desde la raíz del proyecto:
  python scripts/04_chequear_cruce.py

Usa solo archivos locales: MovieLens, IMDb, el catálogo de Netflix Argentina bajado de TMDB, el Top 10
de Netflix y el chequeo de títulos de TMDB que dejó la descarga de sinopsis
(data/raw/tmdb_sinopsis/chequeo_cruce_movielens.csv). Las notas de 2023 no se leen: son la prueba final.
Tarda unos 2 minutos.
"""
import csv
import re
import unicodedata
from difflib import SequenceMatcher, get_close_matches
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
OUT = ROOT / "docs" / "03_cruce.md"
CORTE_MODELO = pd.Timestamp("2022-01-01").timestamp()   # las 4.000 del modelo: las más calificadas antes de 2022
FIN = pd.Timestamp("2023-01-01").timestamp()            # 2023 no se toca

# Casos sospechosos revisados a mano entre las 4.000 del modelo (movieId: veredicto).
REVISADOS = {
    122914: "correcta: Endgame se anunció como Infinity War parte II",
    71379: "correcta: festivales en 2007, cines en 2009",
    130490: "correcta: el mismo título con el nombre de la saga",
    1924: "correcta: terminada en 1957, estrenada en 1959",
    6857: "correcta: Japón 1993, Estados Unidos 1995",
    205383: "correcta: título corto",
    40851: "correcta: título con subtítulo",
    135141: "correcta: el mismo título con el nombre de la saga",
    26150: "correcta: terminada en 1966, exhibida afuera en 1969",
}
# Del Top 10 sin unir, las que sí están en el catálogo con otro título (revisadas a mano entre las de título parecido).
MISMA_T10 = ["Bordertown: Mural Murders", "Demon Slayer: Kimetsu no Yaiba Infinity Castle I", "Ice Age 5: Collision Course",
             "Through My Window 2: Across the Sea"]
# Películas donde TMDB discrepa a la vez con MovieLens y con IMDb, revisadas a mano.
REVISADOS_TMDB = {
    4105: "correcta: estreno en 1981, en cines de Estados Unidos en 1983",
    59387: "correcta: festival en 2006, cines en 2008",
    217655: "correcta: mismo título y película; TMDB usa una fecha de estreno posterior",
}

lines = []
md = lambda t="": lines.append(t)
num = lambda n: f"{n:,.0f}".replace(",", ".")
pct = lambda x: f"{100 * x:.1f}%".replace(".", ",")
resumen = []          # (chequeo, resultado, veredicto)


def tabla(df):
    df = df.astype(str)
    return "\n".join(["| " + " | ".join(df.columns) + " |", "|" + "---|" * len(df.columns),
                      *["| " + " | ".join(r) + " |" for r in df.to_numpy()]])


# ---------------------------------------------------------------- títulos comparables
ARTICULOS = r"The|A|An|La|Le|Les|L'|El|Los|Las|Il|Lo|Gli|I|Der|Die|Das|Den|Det|De|Het|O|Os|As|Un|Une|Ein|Eine"


def limpio(t):
    t = str(t).replace("’", "").replace("'", "")          # "Daddy’s" y "Daddy's" -> "daddys"
    t = unicodedata.normalize("NFKD", t).encode("ascii", "ignore").decode().lower().replace("&", "and")
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9 ]", " ", t)).strip()


def candidatos(titulo):
    """'City of Lost Children, The (Cité des enfants perdus, La) (1995)' -> los dos títulos, con el artículo adelante."""
    t = re.sub(r"\s*\(\d{4}[^()]*\)\s*$", "", titulo).strip()
    out = []
    for p in [t.split(" (")[0]] + re.findall(r"\(([^()]*)\)", t):
        p = re.sub(r"^a\.k\.a\.\s*", "", p.strip(), flags=re.I)
        m = re.match(rf"^(.*), ({ARTICULOS})$", p)
        out.append(limpio(f"{m.group(2)} {m.group(1)}" if m else p))
    return [c for c in out if c]


def parecido(cands, *otros):
    otros = [limpio(o) for o in otros if isinstance(o, str) and o]
    return max((SequenceMatcher(None, a, b).ratio() for a in cands for b in otros), default=np.nan)


# ---------------------------------------------------------------- MovieLens por dentro
print("MovieLens…")
ml = RAW / "movielens"
movies = pd.read_csv(ml / "movies.csv")
links = pd.read_csv(ml / "links.csv", dtype={"imdbId": "Int64", "tmdbId": "Int64"})
r = pd.read_csv(ml / "ratings.csv", dtype={"userId": "int32", "movieId": "int32", "rating": "float32", "timestamp": "int64"})
n_total = len(r)
r = r[r["timestamp"] < FIN]
clave = r["userId"].to_numpy().astype(np.int64) * 1_000_000 + r["movieId"].to_numpy()
clave.sort()
duplicadas = int((clave[1:] == clave[:-1]).sum())
del clave
notas_validas = np.isin(r["rating"].unique(), np.arange(1, 11) / 2).all()
sin_pelicula = (~r["movieId"].isin(movies["movieId"])).sum()
por_peli = r.groupby("movieId").size()
items = r[r["timestamp"] < CORTE_MODELO]["movieId"].value_counts().index[:4000]
movies["anio"] = pd.to_numeric(movies["title"].str.extract(r"\((\d{4})[^()]*\)\s*$")[0], errors="coerce")
movies["n_notas"] = movies["movieId"].map(por_peli).fillna(0)
movies["modelo"] = movies["movieId"].isin(items)

md("# Paso 1c: el cruce MovieLens - IMDb - TMDB y sus chequeos")
md("Generado por `scripts/04_chequear_cruce.py`. Cubre el punto 1 de la consigna. Las notas de 2023 no se leen: son la prueba final.")
md()
md("**Cómo se unen:** cada película de MovieLens tiene en `links.csv` su código de IMDb (`imdbId`) y de TMDB (`tmdbId`). "
   "El catálogo de Netflix Argentina viene de TMDB y se une por `tmdbId`. El Top 10 de Netflix trae solo el título, "
   "así que se une al catálogo por texto. **Las 4.000 del modelo** son las películas más calificadas antes de 2022, "
   "las que usa EASE; los chequeos se miran para todas y para esas.")
md()
md("## 1. MovieLens por dentro")
md()
md(f"- {num(len(r))} notas hasta 2022 (de {num(n_total)} en el archivo), de {num(r['userId'].nunique())} usuarios "
   f"sobre {num(r['movieId'].nunique())} películas.")
md(f"- Notas repetidas (mismo usuario y película): **{num(duplicadas)}**. Notas fuera de 0,5 a 5 en pasos de 0,5: "
   f"**{'ninguna' if notas_validas else 'hay'}**. Notas de películas que no están en `movies.csv`: **{num(sin_pelicula)}**.")
md(f"- `movies.csv`: {num(len(movies))} películas, `movieId` {'único' if movies['movieId'].is_unique else 'repetido'}. "
   f"Sin año en el título: {num(movies['anio'].isna().sum())} ({num(movies.loc[movies['modelo'], 'anio'].isna().sum())} entre las 4.000 del modelo). "
   f"Sin géneros: {num((movies['genres'] == '(no genres listed)').sum())} "
   f"({num(((movies['genres'] == '(no genres listed)') & movies['modelo']).sum())} entre las 4.000).")
resumen.append(("MovieLens: notas repetidas, fuera de rango o de películas inexistentes",
                f"{num(duplicadas)} / {'0' if notas_validas else 'hay'} / {num(sin_pelicula)}",
                "OK" if duplicadas == 0 and notas_validas and sin_pelicula == 0 else "Revisar"))

# links: llaves faltantes y repetidas
L = links.merge(movies[["movieId", "title", "anio", "genres", "n_notas", "modelo"]], on="movieId", how="left")
dup_imdb = L[L["imdbId"].notna() & L.duplicated("imdbId", keep=False)].sort_values("imdbId")
dup_tmdb = L[L["tmdbId"].notna() & L.duplicated("tmdbId", keep=False)].sort_values("tmdbId")
md(f"- `links.csv`: {num(len(L))} filas, `movieId` {'único' if L['movieId'].is_unique else 'repetido'}. "
   f"Sin `imdbId`: {num(L['imdbId'].isna().sum())}. Sin `tmdbId`: {num(L['tmdbId'].isna().sum())} "
   f"({num((L['tmdbId'].isna() & L['modelo']).sum())} entre las 4.000).")
md(f"- **Dos `movieId` con el mismo código:** `imdbId` repetido en {num(len(dup_imdb))} filas y `tmdbId` en {num(len(dup_tmdb))}. "
   f"Entre las 4.000 del modelo: {num(dup_imdb['modelo'].sum())} y {num(dup_tmdb['modelo'].sum())}. "
   "Si la misma película aparece dos veces, sus notas quedan partidas en dos.")
if len(dup_tmdb):
    md()
    md("Películas con `tmdbId` repetido (las de más notas):")
    md()
    d = dup_tmdb.copy()
    d["notas"] = d["n_notas"].map(num)
    md(tabla(d.sort_values("n_notas", ascending=False).head(12)[["movieId", "title", "imdbId", "tmdbId", "notas"]]))
dobles4 = dup_tmdb[dup_tmdb["tmdbId"].isin(dup_tmdb.loc[dup_tmdb["modelo"], "tmdbId"])]
perdidas = dobles4.loc[~dobles4["modelo"], "n_notas"].sum()
md(f"- Entre las 4.000 del modelo hay {num(dup_tmdb['modelo'].sum())} con una copia afuera: "
   + ", ".join(f"*{t}*" for t in dup_tmdb.loc[dup_tmdb["modelo"], "title"])
   + f". El modelo usa solo la copia de las 4.000, así que la película no aparece dos veces; se pierden las {num(perdidas)} notas de la otra copia. "
   "No se juntan: es menos del 0,01% de las notas.")
resumen.append(("MovieLens: películas con el mismo código de IMDb o TMDB",
                f"{num(len(dup_imdb))} y {num(len(dup_tmdb))} filas; entre las 4.000: {num(dup_tmdb['modelo'].sum())}, sin copia dentro del modelo",
                "OK, no afecta"))
md()

# ---------------------------------------------------------------- MovieLens - IMDb
print("IMDb…")
L["tconst"] = "tt" + L["imdbId"].astype("string").str.zfill(7)
quiero = set(L["tconst"].dropna())
partes = []
for ch in pd.read_csv(RAW / "imdb/title.basics.tsv.gz", sep="\t", dtype=str, na_values="\\N", quoting=csv.QUOTE_NONE,
                      usecols=["tconst", "titleType", "primaryTitle", "originalTitle", "startYear", "genres"], chunksize=2_000_000):
    partes.append(ch[ch["tconst"].isin(quiero)])
imdb = pd.concat(partes).rename(columns={"genres": "i_genres"})
imdb["startYear"] = pd.to_numeric(imdb["startYear"], errors="coerce")
ir = pd.read_csv(RAW / "imdb/title.ratings.tsv.gz", sep="\t", dtype={"tconst": str}, na_values="\\N", quoting=csv.QUOTE_NONE)
L = L.merge(imdb, on="tconst", how="left").merge(ir, on="tconst", how="left")
en_imdb = L["titleType"].notna()
peso = lambda m: L.loc[m, "n_notas"].sum() / L["n_notas"].sum()
print("  títulos…", flush=True)
L["cands"] = L["title"].fillna("").map(candidatos)
L["dif_imdb"] = (L["startYear"] - L["anio"]).abs()
L["par_imdb"] = [parecido(c, a, b) if e else np.nan for c, a, b, e in zip(L["cands"], L["primaryTitle"], L["originalTitle"], en_imdb)]
MAPA = {"children": "family", "musical": "music"}
def generos_ml(g): return {MAPA.get(x.lower(), x.lower()) for x in str(g).split("|")} - {"(no genres listed)", "imax"}
def generos_imdb(g): return {x.lower().replace("musical", "music") for x in str(g).split(",")} if isinstance(g, str) else set()
gm, gi = L["genres"].map(generos_ml), L["i_genres"].map(generos_imdb)
con_g = en_imdb & (gm.map(len) > 0) & (gi.map(len) > 0)
comparte = pd.Series([len(a & b) > 0 for a, b in zip(gm, gi)], index=L.index)

md("## 2. MovieLens - IMDb (por `imdbId`)")
md()
for nombre, m in (("Todas", pd.Series(True, index=L.index)), ("Las 4.000 del modelo", L["modelo"])):
    e = en_imdb & m
    md(f"**{nombre}:** {num(e.sum())} de {num(m.sum())} se encuentran en IMDb ({pct(e.sum() / m.sum())}); "
       f"cubren el {pct(peso(e & m) / peso(m))} de sus notas.")
md()
tipos = L.loc[en_imdb, "titleType"].value_counts()
tipos4 = L.loc[en_imdb & L["modelo"], "titleType"].value_counts()
md("Tipo de título en IMDb:")
md()
md(tabla(pd.DataFrame({"tipo": tipos.index, "todas": tipos.map(num).values,
                       "las 4.000": [num(tipos4.get(t, 0)) for t in tipos.index]})))
md()
otros4 = L[en_imdb & L["modelo"] & ~L["titleType"].isin(["movie"])]
faltan4 = L[L["modelo"] & ~en_imdb]
md(f"Las {num(len(faltan4))} de las 4.000 que no se encuentran tienen un código que ya no está en IMDb: "
   + ", ".join(f"*{t}*" for t in faltan4["title"]) + ". *Confessions of a Dangerous Mind* tiene en MovieLens otra copia con un código vigente. "
   f"La única de las 4.000 sin `tmdbId` es *{L.loc[L['modelo'] & L['tmdbId'].isna(), 'title'].iloc[0]}*: es una miniserie, y TMDB la tiene como serie.")
md()
md(f"Entre las 4.000 del modelo, {num(len(otros4))} no figuran como `movie`: "
   + ", ".join(f"*{t}* ({tt})" for t, tt in otros4.sort_values("n_notas", ascending=False).head(8)[["title", "titleType"]].to_numpy())
   + ". Son películas para TV, videos o especiales: para el recomendador cuentan igual, porque se califican como cualquier película.")
md()


def acuerdo(m, dif, par, nombre):
    ok = m & dif.notna()
    md(f"- **{nombre}:** mismo año en {pct((dif[ok] == 0).mean())}, a 1 año o menos en {pct((dif[ok] <= 1).mean())}, "
       f"más de 1 año de diferencia en {num((dif[ok] > 1).sum())}. Título parecido (0,6 o más, de 0 a 1) en {pct((par[m] >= 0.6).mean())}.")


md("Coincidencia de año y título (el año de MovieLens sale del título; el título se compara sin acentos ni signos, con el artículo adelante y probando los títulos alternativos):")
md()
acuerdo(en_imdb, L["dif_imdb"], L["par_imdb"], "Todas")
acuerdo(en_imdb & L["modelo"], L["dif_imdb"], L["par_imdb"], "Las 4.000 del modelo")
md(f"- **Géneros:** comparten al menos un género en {pct(comparte[con_g].mean())} de las que tienen géneros en las dos fuentes "
   f"({pct(comparte[con_g & L['modelo']].mean())} entre las 4.000). \"Children\" se toma como \"Family\".")
v = L[en_imdb & (L["n_notas"] >= 50) & (L["numVotes"] >= 1000)]
media_ml = r.groupby("movieId")["rating"].mean()
v = v.assign(media_ml=v["movieId"].map(media_ml))
corr_nota = v[["media_ml", "averageRating"]].corr().iloc[0, 1]
corr_votos = np.corrcoef(np.log(v["n_notas"]), np.log(v["numVotes"]))[0, 1]
md(f"- **Si es la misma película, las notas tienen que parecerse:** en {num(len(v))} películas con 50 notas o más en MovieLens y 1.000 votos o más en IMDb, "
   f"la correlación entre la nota media de MovieLens y la de IMDb es **{corr_nota:.2f}**, y entre la cantidad de notas y de votos (en logaritmo), **{corr_votos:.2f}**. "
   .replace("0.", "0,") + "Si muchas estuvieran mal unidas, la correlación sería baja.")
md()
sosp = L[en_imdb & L["modelo"] & ((L["dif_imdb"] > 1) | (L["par_imdb"] < 0.5))].sort_values("n_notas", ascending=False)
resumen.append(("MovieLens - IMDb: encontradas", f"{pct(en_imdb.mean())} de todas; {pct((en_imdb & L['modelo']).sum() / L['modelo'].sum())} de las 4.000", "OK"))
resumen.append(("MovieLens - IMDb: mismo año (a 1 año o menos)",
                f"{pct((L.loc[en_imdb & L['modelo'] & L['dif_imdb'].notna(), 'dif_imdb'] <= 1).mean())} de las 4.000", "OK"))
resumen.append(("MovieLens - IMDb: nota media parecida (correlación)", f"{corr_nota:.2f}".replace(".", ","), "OK" if corr_nota > 0.7 else "Revisar"))

# ---------------------------------------------------------------- MovieLens - TMDB
print("TMDB…")
chk = pd.read_csv(RAW / "tmdb_sinopsis/chequeo_cruce_movielens.csv", keep_default_na=False, na_values=[""])
chk = chk.merge(L[["movieId", "startYear", "primaryTitle", "originalTitle", "cands", "modelo"]], on="movieId", how="left")
existe = chk["t_title"].notna()
chk["dif_tmdb"] = (pd.to_numeric(chk["t_anio"], errors="coerce") - pd.to_numeric(chk["ml_anio"], errors="coerce")).abs()
chk["par_tmdb"] = [parecido(c, a, b) if e else np.nan for c, a, b, e in zip(chk["cands"], chk["t_title"], chk["t_orig"], existe)]
chk["dif_it"] = (pd.to_numeric(chk["t_anio"], errors="coerce") - chk["startYear"]).abs()
chk["par_it"] = [parecido([limpio(a), limpio(b)], c, d) if e and isinstance(a, str) else np.nan
                 for a, b, c, d, e in zip(chk["primaryTitle"], chk["originalTitle"], chk["t_title"], chk["t_orig"], existe)]

cat = pd.read_csv(RAW / "tmdb/netflix_ar_movies.csv")
cat["t_anio"] = pd.to_numeric(cat["release_date"].str[:4], errors="coerce")
# Un tmdbId repetido en MovieLens uniría dos veces la misma película del catálogo: queda la de más notas
L1 = L.dropna(subset=["tmdbId"]).sort_values("n_notas", ascending=False).drop_duplicates("tmdbId").astype({"tmdbId": "int64"})
dup_cat = cat["tmdbId"].isin(dup_tmdb["tmdbId"].astype("int64")).sum()
C = cat.merge(L1[["movieId", "tmdbId", "title", "anio", "cands", "startYear", "primaryTitle", "originalTitle", "modelo"]],
              on="tmdbId", how="left", suffixes=("", "_ml"))
assert len(C) == len(cat)
en_ml = C["movieId"].notna()
C["dif_ml"] = (C["t_anio"] - C["anio"]).abs()
C["par_ml"] = [parecido(c, a, b) if e else np.nan for c, a, b, e in zip(C["cands"], C["title"], C["original_title"], en_ml)]
C["dif_it"] = (C["t_anio"] - C["startYear"]).abs()

md("## 3. MovieLens - TMDB (por `tmdbId`)")
md()
md(f"**Las películas de las sinopsis** ({num(len(chk))}: las 4.000 más calificadas antes de 2021, 2022 o 2023). Para cada una se pidió a TMDB su título y año "
   f"al bajar la sinopsis. {num((~existe).sum())} no existen como película en TMDB (son series o miniseries).")
md()
acuerdo(existe, chk["dif_tmdb"], chk["par_tmdb"], "MovieLens - TMDB")
md()
md(f"**El catálogo de Netflix Argentina** ({num(len(cat))} películas, foto del {cat['fetched_on'].iloc[0]}): "
   f"`tmdbId` {'único' if cat['tmdbId'].is_unique else 'repetido'}; {num(en_ml.sum())} están en MovieLens ({pct(en_ml.mean())}), "
   f"{num((en_ml & (C['modelo'] == True)).sum())} entre las 4.000 del modelo. {num(dup_cat)} tienen dos `movieId` en MovieLens; se tomó el de más notas.")
md()
acuerdo(en_ml, C["dif_ml"], C["par_ml"], "Catálogo - MovieLens")
md()
resumen.append(("MovieLens - TMDB: mismo año (a 1 año o menos)",
                f"{pct((chk.loc[existe & chk['dif_tmdb'].notna(), 'dif_tmdb'] <= 1).mean())} de las sinopsis; "
                f"{pct((C.loc[en_ml & C['dif_ml'].notna(), 'dif_ml'] <= 1).mean())} del catálogo", "OK"))

# ---------------------------------------------------------------- los tres juntos
md("## 4. Los tres juntos: IMDb - TMDB")
md()
md("MovieLens dice qué código de IMDb y de TMDB tiene cada película. Si las tres fuentes describen la misma película, "
   "IMDb y TMDB tienen que coincidir entre sí, sin pasar por MovieLens:")
md()
ok_it = existe & chk["dif_it"].notna()
md(f"- **Películas de las sinopsis:** año igual en IMDb y TMDB en {pct((chk.loc[ok_it, 'dif_it'] == 0).mean())}, "
   f"a 1 año o menos en {pct((chk.loc[ok_it, 'dif_it'] <= 1).mean())}; título parecido en {pct((chk.loc[existe, 'par_it'] >= 0.6).mean())}.")
ok_c = en_ml & C["dif_it"].notna()
md(f"- **Catálogo de Netflix Argentina que está en MovieLens:** año igual en {pct((C.loc[ok_c, 'dif_it'] == 0).mean())}, "
   f"a 1 año o menos en {pct((C.loc[ok_c, 'dif_it'] <= 1).mean())}.")
tres = existe & (chk["dif_tmdb"] > 1) & (chk["dif_it"] > 1)
md(f"- Películas donde TMDB discrepa a la vez con MovieLens y con IMDb (más de 1 año): **{num(tres.sum())}**, revisadas a mano: "
   + "; ".join(f"*{t}* ({REVISADOS_TMDB.get(i, 'sin revisar')})" for i, t in chk.loc[tres, ["movieId", "title"]].to_numpy()) + ".")
md("- Al bajar las sinopsis también se revisaron a mano las 26 con más de 1 año de diferencia con MovieLens o título muy distinto: todas estaban bien unidas "
   "(títulos alternativos o año de estreno de otro país).")
md()
resumen.append(("IMDb - TMDB entre sí: mismo año (a 1 año o menos)", f"{pct((chk.loc[ok_it, 'dif_it'] <= 1).mean())} de las sinopsis", "OK"))

# ---------------------------------------------------------------- Top 10 - catálogo
print("Top 10…")
t10 = pd.read_csv(RAW / "netflix_top10/all-weeks-countries.tsv", sep="\t")
t10 = t10[(t10["country_iso2"] == "AR") & (t10["category"] == "Films")]
pelis10 = t10.groupby("show_title").agg(primera=("week", "min"), semanas=("week", "nunique")).reset_index()
pelis10["primera_anio"] = pelis10["primera"].str[:4].astype(int)
indice = pd.concat([cat[["tmdbId", "title", "t_anio"]].assign(k=cat["title"].map(limpio)),
                    cat[["tmdbId", "title", "t_anio"]].assign(k=cat["original_title"].map(limpio))]).drop_duplicates(["k", "tmdbId"])
por_k = indice.groupby("k")["tmdbId"].nunique()
pelis10["k"] = pelis10["show_title"].map(limpio)
# Regla: la película no puede estrenarse después de entrar al Top 10. Entre las que cumplen, la de estreno más reciente.
cand = pelis10[["show_title", "k", "primera_anio"]].merge(indice[["k", "tmdbId", "t_anio"]], on="k")
cand["valida"] = ~(cand["t_anio"] > cand["primera_anio"])
pelis10["n_cands"] = pelis10["show_title"].map(cand.groupby("show_title")["tmdbId"].nunique()).fillna(0).astype(int)
pelis10["n_validas"] = pelis10["show_title"].map(cand[cand["valida"]].groupby("show_title")["tmdbId"].nunique()).fillna(0).astype(int)
eleg = cand[cand["valida"]].sort_values("t_anio").groupby("show_title").tail(1).set_index("show_title")
pelis10["tmdbId"] = pelis10["show_title"].map(eleg["tmdbId"])
directa = (pelis10["n_cands"] == 1) & (pelis10["n_validas"] == 1)
desempate = (pelis10["n_cands"] > 1) & (pelis10["n_validas"] >= 1)
descartada = (pelis10["n_cands"] >= 1) & (pelis10["n_validas"] == 0)
unida = directa | desempate
imposible = descartada.sum()
en_ml10 = pelis10["tmdbId"].isin(L["tmdbId"].dropna().astype("int64"))
recientes = pelis10["primera_anio"] >= 2025
md("## 5. Top 10 de Netflix Argentina - catálogo de TMDB (por título)")
md()
md(f"El Top 10 trae solo el título. De las {num(len(pelis10))} películas que pasaron por el Top 10 de Argentina "
   f"({pelis10['primera'].min()} a {t10['week'].max()}):")
md()
md("Regla de unión: el título (sin acentos ni signos) tiene que coincidir con el título o el título original de una película del catálogo, "
   "y esa película no puede haberse estrenado después de entrar al Top 10.")
md()
md(f"- **Unidas a una sola película:** {num(directa.sum())} ({pct(directa.mean())}).")
md(f"- **El título coincide con varias** (remakes, títulos genéricos) y se desempata con la de estreno más reciente que cumple la regla: {num(desempate.sum())}. "
   "Este desempate puede fallar con una película vieja del mismo nombre.")
md(f"- **Descartadas por fecha imposible:** {num(descartada.sum())}: "
   + ", ".join(f"*{t}* (en el Top 10 en {a}, la del catálogo es de {int(y)})" for t, a, y in
               cand[cand["show_title"].isin(pelis10.loc[descartada, "show_title"])].drop_duplicates("show_title")[["show_title", "primera_anio", "t_anio"]].to_numpy())
   + ". Son homónimos: la original ya no está en el catálogo.")
md(f"- **No se encuentran:** {num((pelis10['n_cands'] == 0).sum())} ({pct((pelis10['n_cands'] == 0).mean())}). "
   "La mayoría ya no está en el catálogo: la foto es de diciembre de 2026 y el Top 10 empieza en 2021.")
md(f"- **En total se unen** {num(unida.sum())} ({pct(unida.mean())}); entre las que entraron al Top 10 desde 2025, {pct(unida[recientes].mean())}. "
   "Lo reciente es lo que importa para la señal de estrenos, y es lo que más sigue en el catálogo.")
md(f"- **También están en MovieLens:** {num(en_ml10.sum())} ({pct(en_ml10.mean())}). Casi todo lo que entra al Top 10 es posterior a MovieLens (termina en 2023); "
   "por eso el Top 10 es la señal de \"popular ahora\" para los estrenos (decisión 7).")
md()
faltan = pelis10[pelis10["n_cands"] == 0]
todos_k = list(por_k.index)
cerca = [(t, m[0]) for t, m in ((t, get_close_matches(k, todos_k, n=1, cutoff=0.85)) for t, k in faltan[["show_title", "k"]].to_numpy()) if m]
md(f"- **Títulos casi iguales:** {num(len(cerca))} de las que no se encuentran tienen en el catálogo un título muy parecido (0,85 o más). "
   "Revisadas a mano, casi todas son otra película: secuelas (*Despicable Me 3* y *Despicable Me 4*) o títulos parecidos (*Old* y *Gold*). "
   f"Unas pocas son la misma con otro título ({', '.join('*' + t + '*' for t in MISMA_T10)}), igual que *Dr. Seuss' The Grinch*, que en el catálogo es *The Grinch*. "
   "No se unen solas: una regla por parecido uniría secuelas distintas. En el sistema real alcanza con una lista corta de equivalencias.")
ejemplos = faltan.sort_values("semanas", ascending=False).head(6)
md("Las que más semanas estuvieron en el Top 10 y no se encuentran (salvo *The Grinch*, no están en el catálogo actual): "
   + ", ".join(f"*{t}* ({s} semanas)" for t, s in ejemplos[["show_title", "semanas"]].to_numpy()) + ".")
md()
resumen.append(("Top 10 Argentina - catálogo: unidas por título", f"{pct(unida.mean())} ({pct(unida[recientes].mean())} desde 2025)",
                "OK, con límites: las que faltan ya no están en el catálogo"))
resumen.append(("Top 10 Argentina - catálogo: homónimos con fecha imposible", f"{num(imposible)}, descartados por la regla", "OK"))

# ---------------------------------------------------------------- casos sospechosos
md("## 6. Casos sospechosos entre las 4.000 del modelo, revisados a mano")
md()
md(f"Sospechosa = más de 1 año de diferencia con IMDb o título poco parecido (menos de 0,5). Son **{num(len(sosp))}**:")
md()
s = sosp.assign(notas=sosp["n_notas"].map(num), parecido=sosp["par_imdb"].map(lambda x: f"{x:.2f}".replace(".", ",")), veredicto=sosp["movieId"].map(REVISADOS).fillna("sin revisar"))
md(tabla(s[["movieId", "title", "primaryTitle", "startYear", "notas", "parecido", "veredicto"]]
         .rename(columns={"title": "MovieLens", "primaryTitle": "IMDb", "startYear": "año IMDb"}).astype({"año IMDb": "Int64"})))
md()
mal = s["veredicto"].str.startswith("ERROR").sum()
resumen.append(("Sospechosas entre las 4.000, revisadas a mano", f"{num(len(sosp))} revisadas; {num(mal)} mal unidas",
                "OK" if mal == 0 and len(REVISADOS) >= len(sosp) else "Revisar"))

# ---------------------------------------------------------------- resumen arriba
md("## 7. Qué se usa de cada fuente")
md()
md("- **MovieLens:** las notas (qué le gustó a cada usuario), los géneros y el año de estreno, que define qué es un estreno.")
md("- **TMDB:** las sinopsis (no sumaron al modelo, decisión 6), qué películas hay hoy en Netflix Argentina (para medir en el catálogo argentino) "
   "y el puente del Top 10 al catálogo.")
md("- **IMDb:** solo para chequear el cruce. El modelo no usa sus datos: los géneros de MovieLens alcanzan, y su nota media es la de otro público.")
md("- **Netflix Top 10 de Argentina:** la señal de \"popular ahora\" para los estrenos en el sistema real (decisión 7). No se pudo usar para medir, porque MovieLens termina en 2023.")
cuerpo = lines[:]
lines.clear()
md(cuerpo[0]); md(); md(cuerpo[1]); md(); md(cuerpo[3]); md()
md("## Resumen")
md()
md(tabla(pd.DataFrame(resumen, columns=["Chequeo", "Resultado", "Veredicto"])))
md()
lines.extend(cuerpo[5:])
OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
print(f"Escrito {OUT}")
print("Sin IMDb entre las 4.000:", L[L["modelo"] & ~en_imdb][["movieId", "title", "imdbId", "n_notas"]].to_string())
print("Sin tmdbId entre las 4.000:", L[L["modelo"] & L["tmdbId"].isna()][["movieId", "title", "n_notas"]].to_string())
print(f"Sospechosas: {len(sosp)}")
print(sosp[["movieId", "title", "primaryTitle", "originalTitle", "startYear", "titleType", "n_notas", "par_imdb"]].to_string())
print("\nTop 10 sin unir (más semanas):", ejemplos[["show_title", "semanas", "primera"]].to_string())
print("\nTítulos casi iguales:", *cerca, sep="\n  ")
print("\nTop 10 desempatadas por fecha:\n", pelis10[desempate][["show_title", "primera", "n_cands"]].head(15).to_string())
print("\nDuplicados de imdbId entre las 4.000:\n", dup_imdb[dup_imdb["modelo"]][["movieId", "title", "imdbId"]].to_string())
print("\nDuplicados de tmdbId entre las 4.000:\n", dup_tmdb[dup_tmdb["modelo"]][["movieId", "title", "tmdbId"]].to_string())
print("\nTMDB discrepa con MovieLens e IMDb:\n", chk[tres][["movieId", "title", "t_title", "t_anio", "startYear"]].to_string())
