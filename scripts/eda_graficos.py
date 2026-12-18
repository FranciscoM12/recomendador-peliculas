"""Análisis exploratorio con gráficos.

Imprime un resumen en la terminal y guarda seis gráficos en docs/eda_graficos.png.
Necesita los datos de 01_descargar_datos.py. Correr desde la raíz del proyecto:
  python scripts/eda_graficos.py
"""
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.ticker import FuncFormatter, PercentFormatter

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
OUT = ROOT / "docs" / "eda_graficos.png"

AZUL, NARANJA = "#257de0", "#f47230"
TINTA, GRIS, GRILLA, EJE = "#191919", "#666666", "#e7e7e7", "#c2c2c2"
plt.rcParams.update({
    "font.family": "sans-serif", "font.size": 10, "text.color": TINTA,
    "axes.edgecolor": EJE, "axes.labelcolor": GRIS, "xtick.color": GRIS, "ytick.color": GRIS,
    "axes.spines.top": False, "axes.spines.right": False, "axes.spines.left": False,
    "axes.axisbelow": True, "grid.color": GRILLA, "grid.linewidth": 0.8,
    "xtick.major.size": 0, "ytick.major.size": 0,
})


def titulo(ax, texto, detalle):
    ax.set_title(texto, loc="left", fontsize=12, fontweight="bold", pad=24)
    ax.text(0, 1.03, detalle, transform=ax.transAxes, color=GRIS, fontsize=9.5)


# ---------------------------------------------------------------- datos
print("Leyendo datos (los ratings son 32 millones de filas, tarda un poco)…")
ratings = pd.read_csv(RAW / "movielens" / "ratings.csv",
                      dtype={"userId": "int32", "movieId": "int32", "rating": "float32"})
movies = pd.read_csv(RAW / "movielens" / "movies.csv")
links = pd.read_csv(RAW / "movielens" / "links.csv")
catalogo = pd.read_csv(RAW / "tmdb" / "netflix_ar_movies.csv")
top10 = pd.read_csv(RAW / "netflix_top10" / "all-weeks-countries.tsv", sep="\t")

dist = ratings.rating.value_counts(normalize=True).sort_index()
anio = pd.to_datetime(ratings.timestamp, unit="s").dt.year
por_anio = anio.value_counts().sort_index()
por_usuario = ratings.groupby("userId").size()
por_pelicula = ratings.groupby("movieId").size().sort_values(ascending=False)
acumulado = por_pelicula.cumsum().to_numpy() / len(ratings)
pct_peliculas = np.arange(1, len(por_pelicula) + 1) / len(por_pelicula)
top1 = acumulado[int(len(por_pelicula) * 0.01) - 1]
top10pct = acumulado[int(len(por_pelicula) * 0.10) - 1]

catalogo["anio"] = pd.to_datetime(catalogo.release_date, errors="coerce").dt.year
catalogo["en_ml"] = catalogo.tmdbId.isin(links.tmdbId.dropna().astype(int))
cortes = [0, 1999, 2009, 2014, 2019, 2022, 9999]
tramos = ["Hasta 1999", "2000-2009", "2010-2014", "2015-2019", "2020-2022", "2023 o después"]
catalogo["tramo"] = pd.cut(catalogo.anio, cortes, labels=tramos)
cruce = catalogo.groupby(["tramo", "en_ml"], observed=False).size().unstack(fill_value=0)

ar = top10[(top10.country_iso2 == "AR") & (top10.category == "Films")]
semanas = ar.groupby("show_title").week.nunique().sort_values(ascending=False).head(10)

# ---------------------------------------------------------------- resumen
faltantes = {"ratings": ratings, "movies": movies, "links": links,
             "catálogo Netflix AR": catalogo.drop(columns=["anio", "en_ml", "tramo"])}
print("\n=== Tamaño y faltantes ===")
for nombre, df in faltantes.items():
    nulos = df.isna().sum()
    nulos = ", ".join(f"{c}: {n:,}" for c, n in nulos[nulos > 0].items()) or "ninguno"
    print(f"{nombre:<20} {len(df):>12,} filas × {df.shape[1]} columnas | faltantes: {nulos}")

print("\n=== Ratings ===")
print(f"Promedio {ratings.rating.mean():.2f}, mediana {ratings.rating.median():.1f}")
densidad = len(ratings) / (por_usuario.size * por_pelicula.size)
print(f"Matriz usuario-película llena al {densidad:.2%}")
print(f"Ratings por usuario: mediana {por_usuario.median():.0f}, máximo {por_usuario.max():,}")
print(f"Ratings por película: mediana {por_pelicula.median():.0f}, máximo {por_pelicula.max():,}")
print(f"El 1% de películas más calificadas junta el {top1:.0%} de los ratings; el 10%, el {top10pct:.0%}")

print("\n=== Las 10 películas más calificadas ===")
stats = (ratings.groupby("movieId").rating.agg(cantidad="size", promedio="mean")
         .nlargest(10, "cantidad").join(movies.set_index("movieId").title))
print(stats[["title", "cantidad", "promedio"]].round(2).to_string(index=False))

print("\n=== Catálogo Netflix AR: ¿está en MovieLens? ===")
resumen = pd.DataFrame({"películas": cruce.sum(axis=1), "en MovieLens": cruce[True]})
resumen["%"] = (100 * resumen["en MovieLens"] / resumen["películas"]).round(1)
print(resumen.to_string())

# ---------------------------------------------------------------- gráficos
fig, axes = plt.subplots(3, 2, figsize=(14, 16))
(a, b), (c, d), (e, f) = axes
entero = FuncFormatter(lambda v, _: f"{v:,.0f}".replace(",", "."))

a.bar(dist.index, dist.values, width=0.36, color=AZUL)
a.set_xticks(dist.index, [f"{x:g}".replace(".", ",") for x in dist.index])
a.yaxis.set_major_formatter(PercentFormatter(1, decimals=0))
a.grid(axis="y")
a.set_xlabel("Estrellas")
titulo(a, "Distribución de los ratings", "% de los ratings de MovieLens")

b.bar(por_anio.index, por_anio.values / 1e6, width=0.7, color=AZUL)
b.set_yticks([0, 0.5, 1, 1.5, 2])
b.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:.1f}".replace(".", ",")))
b.grid(axis="y")
titulo(b, "Ratings por año", "Millones de ratings de MovieLens (1995 y 2023, incompletos)")

c.plot(pct_peliculas, acumulado, color=AZUL, linewidth=2)
c.plot([0.10], [top10pct], "o", color=AZUL, markersize=9, markeredgecolor="white", markeredgewidth=2)
c.annotate(f"El 10% de las películas junta\nel {top10pct:.0%} de los ratings", (0.10, top10pct),
           xytext=(0.17, top10pct - 0.10), va="center", color=TINTA,
           bbox={"facecolor": "white", "edgecolor": "none", "pad": 2})
c.xaxis.set_major_formatter(PercentFormatter(1, decimals=0))
c.yaxis.set_major_formatter(PercentFormatter(1, decimals=0))
c.set_ylim(0, 1.03)
c.set_xlim(0, 1)
c.grid(axis="y")
c.set_xlabel("% de películas, de la más a la menos calificada")
titulo(c, "Concentración en las películas populares", "% acumulado de los ratings")

bins = np.geomspace(por_usuario.min(), por_usuario.max(), 35)
d.hist(por_usuario, bins=bins, color=AZUL, edgecolor="white", linewidth=1.5)
d.set_xscale("log")
d.set_xticks([20, 50, 100, 500, 1000, 5000, 20000])
d.xaxis.set_major_formatter(entero)
d.xaxis.set_minor_formatter(FuncFormatter(lambda *_: ""))
d.tick_params(which="minor", length=0)
d.yaxis.set_major_formatter(entero)
d.axvline(por_usuario.median(), color=GRIS, linewidth=1.5, linestyle=(0, (6, 4)))
d.text(por_usuario.median() * 1.08, d.get_ylim()[1] * 0.96, f"Mediana: {por_usuario.median():.0f}", va="top")
d.grid(axis="y")
d.set_xlabel("Películas calificadas por el usuario (escala logarítmica)")
titulo(d, "Actividad de los usuarios", "Cantidad de usuarios")

y = np.arange(len(tramos))
e.barh(y, cruce[True], height=0.55, color=AZUL, edgecolor="white", linewidth=1.5, label="Está en MovieLens")
e.barh(y, cruce[False], left=cruce[True], height=0.55, color=NARANJA, edgecolor="white", linewidth=1.5,
       label="No está")
for i, t in enumerate(tramos):
    total = cruce.loc[t].sum()
    e.text(total + 20, i, f"{cruce.loc[t, True] / total:.0%} está", va="center")
e.set_yticks(y, tramos)
e.invert_yaxis()
e.set_xlim(0, cruce.sum(axis=1).max() * 1.15)
e.xaxis.set_major_formatter(entero)
e.grid(axis="x")
e.legend(facecolor="white", edgecolor="none", framealpha=1, loc="upper right")
titulo(e, "Catálogo de Netflix Argentina", "Películas por año de estreno")

f.barh(range(len(semanas)), semanas.values, height=0.55, color=AZUL)
for i, v in enumerate(semanas.values):
    f.text(v + semanas.max() * 0.01, i, str(v), va="center")
f.set_yticks(range(len(semanas)), [t if len(t) <= 34 else t[:33] + "…" for t in semanas.index])
f.invert_yaxis()
f.set_xticks([])
f.spines["bottom"].set_visible(False)
titulo(f, "Más semanas en el Top 10 de Argentina", "Semanas en el Top 10 de películas (hay empates)")

fig.tight_layout(h_pad=3, w_pad=3)
OUT.parent.mkdir(parents=True, exist_ok=True)
fig.savefig(OUT, dpi=130, facecolor="white")
print(f"\nGráficos guardados en {OUT.relative_to(ROOT)}")
