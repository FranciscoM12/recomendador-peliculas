"""Paso 1b: describir los datos crudos (filas, columnas, fechas, ejemplos).

Escribe docs/01_datos.md. Correr desde la raíz del proyecto:
  python scripts/02_explorar_datos.py
"""
import csv
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
OUT = ROOT / "docs" / "01_datos.md"
lines = []


def md(text=""):
    lines.append(text)


def mb(path):
    return f"{path.stat().st_size / 1e6:,.1f} MB"


def table(df, max_width=45):
    df = df.astype(str).apply(lambda c: c.str.slice(0, max_width))
    head = "| " + " | ".join(df.columns) + " |"
    sep = "|" + "---|" * len(df.columns)
    rows = ["| " + " | ".join(r) + " |" for r in df.to_numpy()]
    return "\n".join([head, sep, *rows])


def files_table(folder):
    return table(pd.DataFrame([{"archivo": f.name, "tamaño": mb(f)}
                               for f in sorted(folder.iterdir()) if f.is_file()]))


def read_imdb(name, usecols=None, chunksize=None):
    return pd.read_csv(RAW / "imdb" / f"{name}.tsv.gz", sep="\t", dtype=str, na_values="\\N",
                       quoting=csv.QUOTE_NONE, usecols=usecols, chunksize=chunksize)


md("# Paso 1 — Datos recolectados")
md(f"Generado por `scripts/02_explorar_datos.py`. Datos crudos en `data/raw/`.")
md()

# ---------------------------------------------------------------- MovieLens
print("MovieLens…")
ml = RAW / "movielens"
ratings = pd.read_csv(ml / "ratings.csv")
movies = pd.read_csv(ml / "movies.csv")
links = pd.read_csv(ml / "links.csv")
tags = pd.read_csv(ml / "tags.csv")
dates = pd.to_datetime(ratings.timestamp, unit="s")
per_user = ratings.groupby("userId").size()

md("## 1. MovieLens 32M — qué le gustó a cada usuario")
md("Fuente: https://grouplens.org/datasets/movielens/ · `data/raw/movielens/`")
md()
md(files_table(ml))
md()
md(f"- **{len(ratings):,} ratings** de **{ratings.userId.nunique():,} usuarios** sobre "
   f"**{ratings.movieId.nunique():,} películas** (de {len(movies):,} en `movies.csv`).")
md(f"- Fechas: {dates.min():%d/%m/%Y} a {dates.max():%d/%m/%Y}.")
md(f"- Ratings de 0,5 a 5 estrellas; promedio {ratings.rating.mean():.2f}. "
   f"Cada usuario calificó al menos {per_user.min()} películas (mediana {per_user.median():.0f}).")
md(f"- `links.csv` (el puente): {links.imdbId.notna().mean():.1%} tiene `imdbId` y "
   f"{links.tmdbId.notna().mean():.1%} tiene `tmdbId`.")
md(f"- `tags.csv`: {len(tags):,} etiquetas libres puestas por usuarios (p. ej. \"twist ending\").")
md()
dist = ratings.rating.value_counts(normalize=True).sort_index()
md("Distribución de ratings:")
md()
md(table(pd.DataFrame({"rating": dist.index, "% de ratings": (dist.values * 100).round(1)})))
md()
md("Ejemplo `ratings.csv` + `movies.csv` + `links.csv`:")
md()
md(table(ratings.head(5).merge(movies, on="movieId").merge(links, on="movieId")))
md()

# ---------------------------------------------------------------- IMDb
print("IMDb…")
imdb = RAW / "imdb"
type_counts, sample_movies = pd.Series(dtype=int), None
for chunk in read_imdb("title.basics", chunksize=1_000_000):
    type_counts = type_counts.add(chunk.titleType.value_counts(), fill_value=0)
    if sample_movies is None:
        sample_movies = chunk[(chunk.titleType == "movie") & chunk.genres.notna()].head(5)
crew = read_imdb("title.crew")
imdb_ratings = read_imdb("title.ratings")
ml_tconst = set("tt" + links.imdbId.astype(int).astype(str).str.zfill(7))
basics_ids = set()
for chunk in read_imdb("title.basics", usecols=["tconst"], chunksize=2_000_000):
    basics_ids |= set(chunk.tconst) & ml_tconst

md("## 2. IMDb — de qué es cada película")
md("Fuente: https://datasets.imdbws.com/ (se actualiza todos los días) · `data/raw/imdb/`")
md()
md(files_table(imdb))
md()
md(f"- `title.basics`: **{int(type_counts.sum()):,} títulos** de todo tipo; "
   f"{int(type_counts.get('movie', 0)):,} son películas. Columnas: tipo, título, año, duración, géneros.")
md(f"- `title.crew`: directores y guionistas de {len(crew):,} títulos (como códigos `nm…`).")
md(f"- `title.ratings`: rating promedio y cantidad de votos de {len(imdb_ratings):,} títulos.")
md(f"- **Cruce con MovieLens:** {len(basics_ids):,} de {len(links):,} películas de MovieLens "
   f"({len(basics_ids) / len(links):.1%}) se encuentran en IMDb vía `links.csv`.")
md()
md("Títulos por tipo (los 6 más comunes):")
md()
tc = type_counts.sort_values(ascending=False).head(6).astype(int)
md(table(pd.DataFrame({"tipo": tc.index, "títulos": tc.map("{:,}".format).values})))
md()
md("Ejemplo `title.basics` (películas):")
md()
md(table(sample_movies.drop(columns=["endYear"])))
md()
md("Ejemplo `title.crew` y `title.ratings`:")
md()
md(table(crew.head(3)))
md()
md(table(imdb_ratings.head(3)))
md()

# ---------------------------------------------------------------- Netflix Top 10
print("Netflix Top 10…")
t10 = RAW / "netflix_top10"
countries = pd.read_csv(t10 / "all-weeks-countries.tsv", sep="\t")
glob = pd.read_csv(t10 / "all-weeks-global.tsv", sep="\t")
ar = countries[countries.country_iso2 == "AR"]
ar_films = ar[ar.category == "Films"]

md("## 3. Netflix Top 10 — qué se ve en la plataforma")
md("Fuente: https://www.netflix.com/tudum/top10 · `data/raw/netflix_top10/`")
md()
md(files_table(t10))
md()
md(f"- `all-weeks-countries`: Top 10 semanal de películas y series en "
   f"**{countries.country_name.nunique()} países**, {countries.week.min()} a {countries.week.max()}. "
   "No trae horas vistas, solo la posición.")
md(f"- **Argentina:** {ar.week.nunique()} semanas; "
   f"**{ar_films.show_title.nunique():,} películas** y "
   f"{ar[ar.category == 'TV'].show_title.nunique():,} series distintas pasaron por el Top 10.")
md(f"- `all-weeks-global`: Top 10 mundial con **horas vistas** y vistas, separado en "
   f"{', '.join(sorted(glob.category.unique()))}; {glob.week.min()} a {glob.week.max()}.")
md()
top_ar = (ar_films.groupby("show_title").week.nunique().sort_values(ascending=False).head(10))
md("Películas con más semanas en el Top 10 de Argentina:")
md()
md(table(pd.DataFrame({"película": top_ar.index, "semanas en Top 10": top_ar.values})))
md()
md("Ejemplo `all-weeks-countries` (Argentina, última semana):")
md()
md(table(ar_films[ar_films.week == ar_films.week.max()].head(5)))
md()
md("Ejemplo `all-weeks-global`:")
md()
md(table(glob.head(3)))
md()

# ---------------------------------------------------------------- TMDB
print("TMDB…")
cat = pd.read_csv(RAW / "tmdb" / "netflix_ar_movies.csv")
in_ml = cat.tmdbId.isin(links.tmdbId.dropna().astype(int))
years = pd.to_datetime(cat.release_date, errors="coerce").dt.year

md("## 4. TMDB — qué películas hay hoy en Netflix Argentina")
md("Fuente: API de TMDB (`/discover/movie`, región AR, proveedor Netflix; datos de JustWatch) · "
   "`data/raw/tmdb/`")
md()
md(files_table(RAW / "tmdb"))
md()
md(f"- **{len(cat):,} películas** disponibles en Netflix AR el {cat.fetched_on.iloc[0]} "
   "(es una foto de hoy; el catálogo cambia).")
md(f"- Estrenos de {int(years.min())} a {int(years.max())}; "
   f"{(years >= 2023).mean():.0%} son de 2023 o después.")
md(f"- **Cruce con MovieLens:** {in_ml.sum():,} ({in_ml.mean():.1%}) están en MovieLens vía `tmdbId`.")
md()
lang = cat.original_language.value_counts(normalize=True).head(6)
md("Idioma original:")
md()
md(table(pd.DataFrame({"idioma": lang.index, "%": (lang.values * 100).round(1)})))
md()
md("Ejemplo (las más populares hoy en TMDB):")
md()
md(table(cat.head(5).drop(columns=["genre_ids", "fetched_on"])))
md()
md("Atribución: *This product uses the TMDB API but is not endorsed or certified by TMDB.* "
   "Datos de plataformas: JustWatch.")
md()

# ---------------------------------------------------------------- resumen
md("## Cómo se conectan")
md()
md("```")
md("MovieLens ratings ── movieId ── links.csv ──┬── imdbId → IMDb (tconst \"tt\" + 7 dígitos)")
md("                                            └── tmdbId → TMDB catálogo Netflix AR")
md("Netflix Top 10 AR ── título (texto) → hay que buscarlo en TMDB para unirlo")
md("```")

OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text("\n".join(lines), encoding="utf-8")
print(f"Escrito {OUT}")
