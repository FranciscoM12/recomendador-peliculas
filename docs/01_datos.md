# Paso 1 — Datos recolectados
Generado por `scripts/02_explorar_datos.py`. Datos crudos en `data/raw/`.

## 1. MovieLens 32M — qué le gustó a cada usuario
Fuente: https://grouplens.org/datasets/movielens/ · `data/raw/movielens/`

| archivo | tamaño |
|---|---|
| README.txt | 0.0 MB |
| checksums.txt | 0.0 MB |
| links.csv | 2.0 MB |
| movies.csv | 4.2 MB |
| ratings.csv | 877.1 MB |
| tags.csv | 72.4 MB |

- **32,000,204 ratings** de **200,948 usuarios** sobre **84,432 películas** (de 87,585 en `movies.csv`).
- Fechas: 09/01/1995 a 13/10/2023.
- Ratings de 0,5 a 5 estrellas; promedio 3.54. Cada usuario calificó al menos 20 películas (mediana 73).
- `links.csv` (el puente): 100.0% tiene `imdbId` y 99.9% tiene `tmdbId`.
- `tags.csv`: 2,000,072 etiquetas libres puestas por usuarios (p. ej. "twist ending").

Distribución de ratings:

| rating | % de ratings |
|---|---|
| 0.5 | 1.6 |
| 1.0 | 3.0 |
| 1.5 | 1.7 |
| 2.0 | 6.3 |
| 2.5 | 5.3 |
| 3.0 | 18.9 |
| 3.5 | 13.4 |
| 4.0 | 26.1 |
| 4.5 | 9.3 |
| 5.0 | 14.4 |

Ejemplo `ratings.csv` + `movies.csv` + `links.csv`:

| userId | movieId | rating | timestamp | title | genres | imdbId | tmdbId |
|---|---|---|---|---|---|---|---|
| 1 | 17 | 4.0 | 944249077 | Sense and Sensibility (1995) | Drama|Romance | 114388 | 4584.0 |
| 1 | 25 | 1.0 | 944250228 | Leaving Las Vegas (1995) | Drama|Romance | 113627 | 451.0 |
| 1 | 29 | 2.0 | 943230976 | City of Lost Children, The (Cité des enfants  | Adventure|Drama|Fantasy|Mystery|Sci-Fi | 112682 | 902.0 |
| 1 | 30 | 5.0 | 944249077 | Shanghai Triad (Yao a yao yao dao waipo qiao) | Crime|Drama | 115012 | 37557.0 |
| 1 | 32 | 5.0 | 943228858 | Twelve Monkeys (a.k.a. 12 Monkeys) (1995) | Mystery|Sci-Fi|Thriller | 114746 | 63.0 |

## 2. IMDb — de qué es cada película
Fuente: https://datasets.imdbws.com/ (se actualiza todos los días) · `data/raw/imdb/`

| archivo | tamaño |
|---|---|
| title.basics.tsv.gz | 232.3 MB |
| title.crew.tsv.gz | 84.7 MB |
| title.ratings.tsv.gz | 8.8 MB |

- `title.basics`: **13,076,469 títulos** de todo tipo; 764,046 son películas. Columnas: tipo, título, año, duración, géneros.
- `title.crew`: directores y guionistas de 13,075,277 títulos (como códigos `nm…`).
- `title.ratings`: rating promedio y cantidad de votos de 1,743,884 títulos.
- **Cruce con MovieLens:** 87,351 de 87,585 películas de MovieLens (99.7%) se encuentran en IMDb vía `links.csv`.

Títulos por tipo (los 6 más comunes):

| tipo | títulos |
|---|---|
| tvEpisode | 10,130,507 |
| short | 1,176,033 |
| movie | 764,046 |
| video | 335,097 |
| tvSeries | 310,529 |
| tvMovie | 157,486 |

Ejemplo `title.basics` (películas):

| tconst | titleType | primaryTitle | originalTitle | isAdult | startYear | runtimeMinutes | genres |
|---|---|---|---|---|---|---|---|
| tt0000009 | movie | Miss Jerry | Miss Jerry | 0 | 1894 | 45 | Romance |
| tt0000147 | movie | The Corbett-Fitzsimmons Fight | The Corbett-Fitzsimmons Fight | 0 | 1897 | 100 | Documentary,News,Sport |
| tt0000574 | movie | The Story of the Kelly Gang | The Story of the Kelly Gang | 0 | 1906 | 70 | Action,Adventure,Biography |
| tt0000591 | movie | The Prodigal Son | L'enfant prodigue | 0 | 1907 | 90 | Drama |
| tt0000615 | movie | Robbery Under Arms | Robbery Under Arms | 0 | 1907 | nan | Drama |

Ejemplo `title.crew` y `title.ratings`:

| tconst | directors | writers |
|---|---|---|
| tt0000001 | nm0005690 | nan |
| tt0000002 | nm0721526 | nan |
| tt0000003 | nm0721526 | nm0721526 |

| tconst | averageRating | numVotes |
|---|---|---|
| tt0000001 | 5.7 | 2247 |
| tt0000002 | 5.4 | 330 |
| tt0000003 | 6.4 | 2423 |

## 3. Netflix Top 10 — qué se ve en la plataforma
Fuente: https://www.netflix.com/tudum/top10 · `data/raw/netflix_top10/`

| archivo | tamaño |
|---|---|
| all-weeks-countries.tsv | 33.8 MB |
| all-weeks-global.tsv | 0.9 MB |

- `all-weeks-countries`: Top 10 semanal de películas y series en **94 países**, 2021-07-04 a 2026-12-13. No trae horas vistas, solo la posición.
- **Argentina:** 285 semanas; **1,431 películas** y 686 series distintas pasaron por el Top 10.
- `all-weeks-global`: Top 10 mundial con **horas vistas** y vistas, separado en Films (English), Films (Non-English), TV (English), TV (Non-English); 2021-07-04 a 2026-12-13.

Películas con más semanas en el Top 10 de Argentina:

| película | semanas en Top 10 |
|---|---|
| KPop Demon Hunters | 39 |
| The Secret Life of Pets 2 | 13 |
| Sing 2 | 12 |
| Dr. Seuss' The Grinch | 10 |
| Swapped | 9 |
| Despicable Me 3 | 8 |
| Hotel Transylvania 3: Summer Vacation | 8 |
| All Quiet on the Western Front | 7 |
| Minions: The Rise of Gru | 7 |
| Society of the Snow | 7 |

Ejemplo `all-weeks-countries` (Argentina, última semana):

| country_name | country_iso2 | week | category | weekly_rank | show_title | season_title | cumulative_weeks_in_top_10 |
|---|---|---|---|---|---|---|---|
| Argentina | AR | 2026-12-13 | Films | 1 | Proxies | nan | 1 |
| Argentina | AR | 2026-12-13 | Films | 2 | Bad Day | nan | 1 |
| Argentina | AR | 2026-12-13 | Films | 3 | In a Holidaze | nan | 2 |
| Argentina | AR | 2026-12-13 | Films | 4 | Real Steel | nan | 2 |
| Argentina | AR | 2026-12-13 | Films | 5 | Nobody | nan | 3 |

Ejemplo `all-weeks-global`:

| week | category | weekly_rank | show_title | season_title | weekly_hours_viewed | runtime | weekly_views | cumulative_weeks_in_top_10 |
|---|---|---|---|---|---|---|---|---|
| 2026-12-13 | Films (English) | 1 | Bad Day | nan | 40400000 | 1.7167 | 23500000.0 | 1 |
| 2026-12-13 | Films (English) | 2 | Dr. Seuss' The Grinch | nan | 24600000 | 1.4333 | 17200000.0 | 19 |
| 2026-12-13 | Films (English) | 3 | In a Holidaze | nan | 20500000 | 1.7833 | 11500000.0 | 2 |

## 4. TMDB — qué películas hay hoy en Netflix Argentina
Fuente: API de TMDB (`/discover/movie`, región AR, proveedor Netflix; datos de JustWatch) · `data/raw/tmdb/`

| archivo | tamaño |
|---|---|
| netflix_ar_movies.csv | 0.5 MB |

- **4,986 películas** disponibles en Netflix AR el 2026-12-11 (es una foto de hoy; el catálogo cambia).
- Estrenos de 1941 a 2026; 38% son de 2023 o después.
- **Cruce con MovieLens:** 2,522 (50.6%) están en MovieLens vía `tmdbId`.

Idioma original:

| idioma | % |
|---|---|
| en | 45.6 |
| es | 11.1 |
| hi | 9.2 |
| ja | 3.8 |
| id | 2.7 |
| te | 2.5 |

Ejemplo (las más populares hoy en TMDB):

| tmdbId | title | original_title | original_language | release_date | popularity | vote_average | vote_count |
|---|---|---|---|---|---|---|---|
| 1402181 | Scene | சீன் | ta | 2026-11-05 | 162.8662 | 7.61 | 41 |
| 1379537 | The Gallerist | The Gallerist | en | 2026-12-04 | 74.552 | 6.204 | 93 |
| 278 | The Shawshank Redemption | The Shawshank Redemption | en | 1994-09-23 | 61.6243 | 8.736 | 32078 |
| 1595124 | Steps | Steps | en | 2026-11-20 | 55.5192 | 7.4 | 227 |
| 129 | Spirited Away | 千と千尋の神隠し | ja | 2001-07-20 | 48.7226 | 8.537 | 19384 |

Atribución: *This product uses the TMDB API but is not endorsed or certified by TMDB.* Datos de plataformas: JustWatch.

## Cómo se conectan

```
MovieLens ratings ── movieId ── links.csv ──┬── imdbId → IMDb (tconst "tt" + 7 dígitos)
                                            └── tmdbId → TMDB catálogo Netflix AR
Netflix Top 10 AR ── título (texto) → hay que buscarlo en TMDB para unirlo
```