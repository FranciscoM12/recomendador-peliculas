# Paso 1c: el cruce MovieLens - IMDb - TMDB y sus chequeos

Generado por `scripts/04_chequear_cruce.py`. Cubre el punto 1 de la consigna. Las notas de 2023 no se leen: son la prueba final.

**Cómo se unen:** cada película de MovieLens tiene en `links.csv` su código de IMDb (`imdbId`) y de TMDB (`tmdbId`). El catálogo de Netflix Argentina viene de TMDB y se une por `tmdbId`. El Top 10 de Netflix trae solo el título, así que se une al catálogo por texto. **Las 4.000 del modelo** son las películas más calificadas antes de 2022, las que usa EASE; los chequeos se miran para todas y para esas.

## Resumen

| Chequeo | Resultado | Veredicto |
|---|---|---|
| MovieLens: notas repetidas, fuera de rango o de películas inexistentes | 0 / 0 / 0 | OK |
| MovieLens: películas con el mismo código de IMDb o TMDB | 0 y 72 filas; entre las 4.000: 2, sin copia dentro del modelo | OK, no afecta |
| MovieLens - IMDb: encontradas | 99,7% de todas; 100,0% de las 4.000 | OK |
| MovieLens - IMDb: mismo año (a 1 año o menos) | 99,9% de las 4.000 | OK |
| MovieLens - IMDb: nota media parecida (correlación) | 0,92 | OK |
| MovieLens - TMDB: mismo año (a 1 año o menos) | 99,9% de las sinopsis; 99,7% del catálogo | OK |
| IMDb - TMDB entre sí: mismo año (a 1 año o menos) | 99,9% de las sinopsis | OK |
| Top 10 Argentina - catálogo: unidas por título | 62,0% (66,2% desde 2025) | OK, con límites: las que faltan ya no están en el catálogo |
| Top 10 Argentina - catálogo: homónimos con fecha imposible | 2, descartados por la regla | OK |
| Sospechosas entre las 4.000, revisadas a mano | 9 revisadas; 0 mal unidas | OK |

## 1. MovieLens por dentro

- 31.206.150 notas hasta 2022 (de 32.000.204 en el archivo), de 197.529 usuarios sobre 79.684 películas.
- Notas repetidas (mismo usuario y película): **0**. Notas fuera de 0,5 a 5 en pasos de 0,5: **ninguna**. Notas de películas que no están en `movies.csv`: **0**.
- `movies.csv`: 87.585 películas, `movieId` único. Sin año en el título: 616 (4 entre las 4.000 del modelo). Sin géneros: 7.080 (6 entre las 4.000).
- `links.csv`: 87.585 filas, `movieId` único. Sin `imdbId`: 0. Sin `tmdbId`: 124 (1 entre las 4.000).
- **Dos `movieId` con el mismo código:** `imdbId` repetido en 0 filas y `tmdbId` en 72. Entre las 4.000 del modelo: 0 y 2. Si la misma película aparece dos veces, sus notas quedan partidas en dos.

Películas con `tmdbId` repetido (las de más notas):

| movieId | title | imdbId | tmdbId | notas |
|---|---|---|---|---|
| 6003 | Confessions of a Dangerous Mind (2002) | 290538 | 4912 | 3.610 |
| 33154 | Enron: The Smartest Guys in the Room (2005) | 413845 | 13020 | 1.794 |
| 6776 | Lagaan: Once Upon a Time in India (2001) | 282674 | 19666 | 938 |
| 5264 | Clockstoppers (2002) | 250305 | 15028 | 836 |
| 7396 | Scenes From a Marriage (Scener ur ett äktenskap) (1973) | 70644 | 133919 | 771 |
| 4241 | Pokémon 3: The Movie (2001) | 266860 | 10991 | 748 |
| 114342 | Force Majeure (Turist) (2014) | 3630276 | 265189 | 633 |
| 5672 | Pokemon 4 Ever (a.k.a. Pokémon 4: The Movie) (2002) | 313487 | 12600 | 574 |
| 203218 | Good Boys (2019) | 7343762 | 521777 | 525 |
| 144606 | Confessions of a Dangerous Mind (2002) | 270288 | 4912 | 393 |
| 175813 | Force Majeure (2014) | 2121382 | 265189 | 377 |
| 204294 | The Great Hack (2019) | 9358204 | 566222 | 170 |
- Entre las 4.000 del modelo hay 2 con una copia afuera: *Confessions of a Dangerous Mind (2002)*, *Enron: The Smartest Guys in the Room (2005)*. El modelo usa solo la copia de las 4.000, así que la película no aparece dos veces; se pierden las 497 notas de la otra copia. No se juntan: es menos del 0,01% de las notas.

## 2. MovieLens - IMDb (por `imdbId`)

**Todas:** 87.351 de 87.585 se encuentran en IMDb (99,7%); cubren el 99,9% de sus notas.
**Las 4.000 del modelo:** 3.998 de 4.000 se encuentran en IMDb (100,0%); cubren el 100,0% de sus notas.

Tipo de título en IMDb:

| tipo | todas | las 4.000 |
|---|---|---|
| movie | 71.217 | 3.955 |
| tvMovie | 6.048 | 11 |
| short | 5.248 | 18 |
| video | 2.317 | 2 |
| tvSpecial | 897 | 4 |
| tvEpisode | 764 | 1 |
| tvMiniSeries | 538 | 6 |
| tvShort | 186 | 0 |
| tvSeries | 134 | 1 |
| videoGame | 2 | 0 |

Las 2 de las 4.000 que no se encuentran tienen un código que ya no está en IMDb: *Wallace & Gromit: The Best of Aardman Animation (1996)*, *Confessions of a Dangerous Mind (2002)*. *Confessions of a Dangerous Mind* tiene en MovieLens otra copia con un código vigente. La única de las 4.000 sin `tmdbId` es *Dune (2000)*: es una miniserie, y TMDB la tiene como serie.

Entre las 4.000 del modelo, 43 no figuran como `movie`: *Wallace & Gromit: The Wrong Trousers (1993)* (short), *Wallace & Gromit: A Close Shave (1995)* (short), *Grand Day Out with Wallace and Gromit, A (1989)* (short), *Animatrix, The (2003)* (video), *Dr. Horrible's Sing-Along Blog (2008)* (tvMiniSeries), *Paperman (2012)* (short), *Cold Comfort Farm (1995)* (tvMovie), *Winnie the Pooh and the Blustery Day (1968)* (short). Son películas para TV, videos o especiales: para el recomendador cuentan igual, porque se califican como cualquier película.

Coincidencia de año y título (el año de MovieLens sale del título; el título se compara sin acentos ni signos, con el artículo adelante y probando los títulos alternativos):

- **Todas:** mismo año en 92,2%, a 1 año o menos en 98,8%, más de 1 año de diferencia en 1.024. Título parecido (0,6 o más, de 0 a 1) en 95,9%.
- **Las 4.000 del modelo:** mismo año en 98,6%, a 1 año o menos en 99,9%, más de 1 año de diferencia en 4. Título parecido (0,6 o más, de 0 a 1) en 99,7%.
- **Géneros:** comparten al menos un género en 97,3% de las que tienen géneros en las dos fuentes (99,0% entre las 4.000). "Children" se toma como "Family".
- **Si es la misma película, las notas tienen que parecerse:** en 15.322 películas con 50 notas o más en MovieLens y 1.000 votos o más en IMDb, la correlación entre la nota media de MovieLens y la de IMDb es **0,92**, y entre la cantidad de notas y de votos (en logaritmo), **0,77**. Si muchas estuvieran mal unidas, la correlación sería baja.

## 3. MovieLens - TMDB (por `tmdbId`)

**Las películas de las sinopsis** (4.080: las 4.000 más calificadas antes de 2021, 2022 o 2023). Para cada una se pidió a TMDB su título y año al bajar la sinopsis. 13 no existen como película en TMDB (son series o miniseries).

- **MovieLens - TMDB:** mismo año en 97,0%, a 1 año o menos en 99,9%, más de 1 año de diferencia en 6. Título parecido (0,6 o más, de 0 a 1) en 99,5%.

**El catálogo de Netflix Argentina** (4.986 películas, foto del 2026-12-11): `tmdbId` único; 2.522 están en MovieLens (50,6%), 262 entre las 4.000 del modelo. 3 tienen dos `movieId` en MovieLens; se tomó el de más notas.

- **Catálogo - MovieLens:** mismo año en 97,8%, a 1 año o menos en 99,7%, más de 1 año de diferencia en 8. Título parecido (0,6 o más, de 0 a 1) en 98,6%.

## 4. Los tres juntos: IMDb - TMDB

MovieLens dice qué código de IMDb y de TMDB tiene cada película. Si las tres fuentes describen la misma película, IMDb y TMDB tienen que coincidir entre sí, sin pasar por MovieLens:

- **Películas de las sinopsis:** año igual en IMDb y TMDB en 97,5%, a 1 año o menos en 99,9%; título parecido en 99,7%.
- **Catálogo de Netflix Argentina que está en MovieLens:** año igual en 97,4%, a 1 año o menos en 99,8%.
- Películas donde TMDB discrepa a la vez con MovieLens y con IMDb (más de 1 año): **3**, revisadas a mano: *Evil Dead, The (1981)* (correcta: estreno en 1981, en cines de Estados Unidos en 1983); *Fall, The (2006)* (correcta: festival en 2006, cines en 2008); *Hamilton (2020)* (correcta: mismo título y película; TMDB usa una fecha de estreno posterior).
- Al bajar las sinopsis también se revisaron a mano las 26 con más de 1 año de diferencia con MovieLens o título muy distinto: todas estaban bien unidas (títulos alternativos o año de estreno de otro país).

## 5. Top 10 de Netflix Argentina - catálogo de TMDB (por título)

El Top 10 trae solo el título. De las 1.431 películas que pasaron por el Top 10 de Argentina (2021-07-04 a 2026-12-13):

Regla de unión: el título (sin acentos ni signos) tiene que coincidir con el título o el título original de una película del catálogo, y esa película no puede haberse estrenado después de entrar al Top 10.

- **Unidas a una sola película:** 868 (60,7%).
- **El título coincide con varias** (remakes, títulos genéricos) y se desempata con la de estreno más reciente que cumple la regla: 19. Este desempate puede fallar con una película vieja del mismo nombre.
- **Descartadas por fecha imposible:** 2: *Accused* (en el Top 10 en 2023, la del catálogo es de 2026), *Alpha* (en el Top 10 en 2021, la del catálogo es de 2026). Son homónimos: la original ya no está en el catálogo.
- **No se encuentran:** 542 (37,9%). La mayoría ya no está en el catálogo: la foto es de diciembre de 2026 y el Top 10 empieza en 2021.
- **En total se unen** 887 (62,0%); entre las que entraron al Top 10 desde 2025, 66,2%. Lo reciente es lo que importa para la señal de estrenos, y es lo que más sigue en el catálogo.
- **También están en MovieLens:** 449 (31,4%). Casi todo lo que entra al Top 10 es posterior a MovieLens (termina en 2023); por eso el Top 10 es la señal de "popular ahora" para los estrenos (decisión 7).

- **Títulos casi iguales:** 34 de las que no se encuentran tienen en el catálogo un título muy parecido (0,85 o más). Revisadas a mano, casi todas son otra película: secuelas (*Despicable Me 3* y *Despicable Me 4*) o títulos parecidos (*Old* y *Gold*). Unas pocas son la misma con otro título (*Bordertown: Mural Murders*, *Demon Slayer: Kimetsu no Yaiba Infinity Castle I*, *Ice Age 5: Collision Course*, *Through My Window 2: Across the Sea*), igual que *Dr. Seuss' The Grinch*, que en el catálogo es *The Grinch*. No se unen solas: una regla por parecido uniría secuelas distintas. En el sistema real alcanza con una lista corta de equivalencias.
Las que más semanas estuvieron en el Top 10 y no se encuentran (salvo *The Grinch*, no están en el catálogo actual): *The Secret Life of Pets 2* (13 semanas), *Dr. Seuss' The Grinch* (10 semanas), *Despicable Me 3* (8 semanas), *Hotel Transylvania 3: Summer Vacation* (8 semanas), *The Boss Baby* (7 semanas), *The Super Mario Bros. Movie* (7 semanas).

## 6. Casos sospechosos entre las 4.000 del modelo, revisados a mano

Sospechosa = más de 1 año de diferencia con IMDb o título poco parecido (menos de 0,5). Son **9**:

| movieId | MovieLens | IMDb | año IMDb | notas | parecido | veredicto |
|---|---|---|---|---|---|---|
| 122914 | Avengers: Infinity War - Part II (2019) | Avengers: Endgame | 2019 | 10.612 | 0,49 | correcta: Endgame se anunció como Infinity War parte II |
| 71379 | Paranormal Activity (2009) | Paranormal Activity | 2007 | 3.561 | 1,00 | correcta: festivales en 2007, cines en 2009 |
| 130490 | Insurgent (2015) | The Divergent Series: Insurgent | 2015 | 3.066 | 0,46 | correcta: el mismo título con el nombre de la saga |
| 1924 | Plan 9 from Outer Space (1959) | Plan 9 from Outer Space | 1957 | 2.509 | 1,00 | correcta: terminada en 1957, estrenada en 1959 |
| 6857 | Ninja Scroll (Jûbei ninpûchô) (1995) | Ninja Scroll | 1993 | 2.287 | 1,00 | correcta: Japón 1993, Estados Unidos 1995 |
| 205383 | El Camino: A Breaking Bad Movie (2019) | El Camino | 2019 | 1.867 | 0,46 | correcta: título corto |
| 40851 | Zathura (2005) | Zathura: A Space Adventure | 2005 | 1.722 | 0,44 | correcta: título con subtítulo |
| 135141 | Allegiant: Part 1 (2016) | The Divergent Series: Allegiant | 2016 | 1.419 | 0,39 | correcta: el mismo título con el nombre de la saga |
| 26150 | Andrei Rublev (Andrey Rublyov) (1969) | Andrei Rublev | 1966 | 1.264 | 1,00 | correcta: terminada en 1966, exhibida afuera en 1969 |

## 7. Qué se usa de cada fuente

- **MovieLens:** las notas (qué le gustó a cada usuario), los géneros y el año de estreno, que define qué es un estreno.
- **TMDB:** las sinopsis (no sumaron al modelo, decisión 6), qué películas hay hoy en Netflix Argentina (para medir en el catálogo argentino) y el puente del Top 10 al catálogo.
- **IMDb:** solo para chequear el cruce. El modelo no usa sus datos: los géneros de MovieLens alcanzan, y su nota media es la de otro público.
- **Netflix Top 10 de Argentina:** la señal de "popular ahora" para los estrenos en el sistema real (decisión 7). No se pudo usar para medir, porque MovieLens termina en 2023.
