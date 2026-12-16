# Trabajo Final: recomendador de películas para Netflix Argentina

Taller de Resolución de Problemas 2, Universidad Austral.

**Consigna elegida (opción B):** construir un recomendador y demostrar que recomienda mejor que "lo más popular".

**Entregables:** bases de datos utilizadas, documento con hallazgos, código y presentación.

## Estado

- [x] Paso 1: recolectar y describir los datos ([docs/01_datos.md](docs/01_datos.md))
- [ ] Paso 2: limpiar y unir las fuentes en una tabla de películas

## Cómo empezar

Hace falta Python 3.10 o superior y unos 1,5 GB libres.

```
git clone https://github.com/FranciscoM12/recomendador-peliculas.git
cd recomendador-peliculas
pip install -r requirements.txt
python scripts/01_descargar_datos.py
```

La descarga tarda unos 5 minutos. Los datos crudos no están en el repositorio porque pesan demasiado para GitHub.

La excepción es `data/raw/tmdb/netflix_ar_movies.csv`, el catálogo de Netflix Argentina del 11/12/2026. Está incluido para que todos usemos la misma versión, y por eso no hace falta una clave de TMDB para empezar.

Solo para volver a bajar ese catálogo: copiar `.env.example` como `.env`, completar una clave propia de TMDB y borrar el CSV. El archivo `.env` no se sube nunca.

## Estructura

| Carpeta | Contenido |
|---|---|
| `data/raw/` | Datos descargados, sin modificar |
| `scripts/` | Código, numerado en el orden en que se corre |
| `docs/` | Informes y hallazgos |

## Fuentes

| Fuente | Qué aporta |
|---|---|
| [MovieLens 32M](https://grouplens.org/datasets/movielens/) | Qué le gustó a cada usuario |
| [IMDb](https://datasets.imdbws.com/) | Género, año, directores y rating de cada película |
| [Netflix Top 10](https://www.netflix.com/tudum/top10) | Qué se ve cada semana, por país |
| [TMDB](https://developer.themoviedb.org/) | Qué películas hay en Netflix Argentina |

IMDb y Netflix se actualizan seguido, así que dos descargas en días distintos pueden diferir un poco.

## Cómo trabajamos

1. Antes de empezar: `git pull`
2. Una rama por tarea: `git switch -c nombre-de-la-tarea`
3. Guardar y subir: `git add .`, `git commit -m "qué cambié"`, `git push -u origin nombre-de-la-tarea`
4. Abrir un pull request en GitHub para que la otra persona lo mire antes de unirlo a `main`

## Atribución

This product uses the TMDB API but is not endorsed or certified by TMDB. Datos de plataformas: JustWatch.
