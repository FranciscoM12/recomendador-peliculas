# Diseño: demo del recomendador "por dentro" (18/12/2026)

## Para qué

Una demo para la presentación del trabajo final. Francisco la proyecta y explica, paso a paso, qué hace el recomendador con un historial real de Netflix: el suyo. **No es un producto terminado.** Tiene que mostrar el mecanismo: qué se leyó, qué cuenta como gusto, por qué aparece cada recomendación, cómo cambia la lista al mover un parámetro y cómo elige el Tinder sus tarjetas.

## Objetivos

- Leer el historial de Netflix (`NetflixViewingHistory.csv`) y las calificaciones: el archivo ya procesado `calificaciones.csv` o el `Ratings.csv` crudo de Netflix.
- Reconocer las películas del historial entre las 4.000 que conoce el modelo, mostrando cuáles se reconocieron y cuáles no.
- Recomendar con el sistema elegido en `docs/02_diseno.md`: de 1 a 4 estrenos según el historial, ordenados por EASE × popularidad², y el resto de EASE (λ = 1.000).
- Mostrar al lado lo que daría el rival, la popularidad de los últimos 90 días.
- Incluir el Tinder de 5 tarjetas tal como se decidió:
  - con historial, las más útiles de a una (sostienen la lista × probabilidad de que no le guste);
  - para un usuario nuevo, las 5 fijas;
  - respuestas: me encanta (2), me gusta (1), no me gusta (sale de los gustos) y no la vi / no me acuerdo.
- Parámetros que se puedan mover en vivo, con la lista recalculada al instante.
- Explicar cada recomendación: qué películas tuyas la empujaron y cuánto.

## No objetivos

- No es la app de Netflix ni un producto: no hay cuentas ni diseño "de marca". Los pósters entraron el 18/12/2026 a pedido de Francisco: la lista se muestra con pósters de TMDB (`scripts/07_descargar_posters.py`, permiso confirmado ese día) y títulos en castellano, y los números siguen en "Ver los números".
- No se vuelve a medir nada: los números de acierto son los de `02_diseno.md`.
- No se agregan películas posteriores a MovieLens (octubre de 2023) al modelo.

## Lo que la haría fallar aunque funcione

- Que parezca una caja negra: una lista linda sin el porqué.
- Que dé otra cosa que el modelo medido, por ejemplo por usar una versión simplificada.
- Que los datos personales salgan de la computadora o terminen en git.

## Restricciones

- Los datos personales (`data/raw/netflix_personal/`) no se suben y no se publican. La demo corre en la computadora y lee los archivos desde ahí.
- La clave de TMDB está en `.env` y no se muestra.
- TMDB autorizó usar sus datos para el proyecto, incluidos los títulos y los pósters (confirmado el 18/12/2026).
- 2023 ya se usó como prueba final. Para la demo, el modelo puede aprender de todo MovieLens: no se mide nada con 2023, solo se recomienda.
- Windows, Python 3.13, `.venv`.
- Streamlit corre solo en la computadora (`localhost`) y sin mandar estadísticas de uso.
- La demo tiene que dar la misma lista que `scripts/prototipos/lista.py` cuando usa el mismo EASE: se comprueba con un script.

## Enfoques considerados

| Enfoque | Qué gana | Qué pierde |
|---|---|---|
| **Página local con Streamlit (elegido)** | Usa el mismo código y la misma matriz EASE que se midió. Recalcula EASE al mover λ en pocos segundos y se ve como un laboratorio. | Hay que instalar Streamlit y correr un comando. |
| Página HTML estática con datos precalculados | Se abre con doble clic. | Habría que reescribir el modelo en JavaScript y recortar la matriz EASE: podría dar otra cosa que lo medido. λ no se podría mover. |
| Cuaderno de Jupyter | Muestra el código. | Menos claro para proyectar; los controles en vivo son torpes. |

Elegido por Claude (Francisco habló del resultado, no de la herramienta): Streamlit.

## Cómo funciona

### Datos que se preparan una vez

1. **Títulos en castellano** (`scripts/05_descargar_titulos_es.py`). Para las 16.000 películas con más notas de MovieLens (las 4.000 del modelo y las demás, para que se reconozcan como "fuera del modelo") baja de TMDB los títulos en español y los alternativos de todos los países de habla hispana, y el título original (cambio del 18/12/2026: con solo México, Argentina y España y 4.000 películas, 206 títulos del historial de ejemplo quedaban sin reconocer; ahora son 96). Escribe `data/raw/tmdb_titulos/titulos_es.csv` (movieId, tmdbId, titulo, origen). Se puede cortar y retomar, como el de sinopsis.
2. **El modelo de la demo** (`scripts/06_preparar_demo.py`). Aprende de todo MovieLens: las 4.000 películas más calificadas y todos los usuarios con historial, solo con las notas de 4 o más. Guarda en `data/demo/` (sin subir a git):
   - la matriz G = XᵀX, para recalcular EASE con cualquier λ;
   - por película: título, año, géneros, popularidad de los últimos 90 días de MovieLens, cantidad de vistas, probabilidad de "no me gusta" ((notas de 3,5 o menos + 1) / (vistas + 2)) y si está hoy en Netflix Argentina;
   - la parte media de estrenos entre los últimos 20 gustos de los usuarios;
   - las 5 tarjetas fijas del usuario nuevo: *Inception*, *Interstellar*, *The Dark Knight*, *The Matrix* y *Fight Club* (resultado de `22_tinder_5.py` en 2022).

### Motor (`demo/motor.py`, sin Streamlit, con pruebas)

- **Reconocer títulos:** se normalizan (sin acentos, signos ni apóstrofos, con el artículo adelante) y se buscan entre todos los títulos de cada película.
  - Un título que coincide entero con una película es esa película.
  - Si no, es episodio de serie cuando después de ":" dice "Temporada", "Capítulo", "Episodio", "Miniserie", "Serie limitada" o "Piloto" (o "Season", "Episode", "Chapter", "Pilot"), cuando otro título con el mismo comienzo antes de ":" lo dice (*Punto ciego: Piloto* hace episodio a *Punto ciego: Un grito perdido*), o cuando ese comienzo se repite en 3 títulos distintos o más. "Parte" y "Volumen" no cuentan: aparecen en películas (*Kill Bill: Volumen 1*).
  - Si no, reglas sueltas, porque Netflix Argentina escribe algunos títulos un poco distinto que TMDB. Solo con títulos de 3 palabras o más, y el número de secuela tiene que coincidir (*Chicas pesadas 2* nunca es *Chicas pesadas*):
    - plural, número romano o abreviatura (*Sueños de fuga* = *Sueño de fuga*, *Dos policías rebeldes 2* = *II*, *señor* = *Sr.*);
    - un artículo de más o de menos al comienzo, nunca uno por otro (*El Lórax: …* = *Lórax: …*);
    - las mismas palabras en otro orden, con 4 palabras distintas o más (*Irene y yo... y mi otro yo*);
    - el número de saga que Netflix no escribe, si lleva a una sola película (*Piratas del Caribe: Navegando aguas misteriosas* = *Piratas del Caribe 4: …*).
  - Si no, se prueba con lo que va antes del primer ":" (*Whiplash: Música y obsesión* → *Whiplash*).
  - Si coincide con varias películas, la demo la marca como "dudosa" y gana: la que está hoy en el catálogo argentino con ese título latinoamericano (*Sin novedad en el frente* de 2022); si no hay, la del título más cercano a Netflix Argentina (el de México en TMDB, que es el latinoamericano que usa Netflix; después los alternativos de Argentina y México, el resto de Latinoamérica, el original y por último España: *Mi primer beso* es *My Girl* y no el título español de *The Kissing Booth*); después la del catálogo, la que está entre las 4.000 y la de más notas.
  - La página muestra con qué regla se reconoció cada título.
  - Del archivo de calificaciones se usa el `movieId` si ya viene. Se aceptan dos formatos: el de `calificaciones.csv` y el `Ratings.csv` de la exportación de Netflix (columnas "Title Name" y "Thumbs Value": 1 no me gusta, 2 me gusta, 3 me encanta).
- **Gustos:** por película reconocida, un peso:
  - "me encanta" vale `peso_encanta` (2);
  - "me gusta" vale 1;
  - "no me gusta" vale 0;
  - vista sin calificar vale `peso_visto` (1).
  Si hay calificación, manda la calificación. Las películas vistas no se recomiendan.
- **Lugares de estreno:** se toman los últimos 20 gustos por fecha. Se calcula qué parte de ellos fue estreno (la película tenía 2 años o menos cuando la viste) y se acerca a la media con un peso de 5. Los lugares son 10 × esa parte, redondeado y limitado entre el mínimo y el máximo (1 y 4). Los estrenos se ordenan por máx(EASE; 0,000001) × popularidad^exponente, igual que en `lista.py`: sin gustos, queda solo la popularidad.
- **Lista:** los estrenos (2021 a 2023, ventana ajustable) ordenados por EASE × popularidad^exponente (2), y el resto por EASE. Con el filtro de catálogo, solo lo que hay hoy en Netflix Argentina.
- **Rival:** lo más popular de los últimos 90 días de MovieLens, sin lo ya visto.
- **Por qué:** para cada recomendada, el aporte de cada película tuya (peso × B[tuya, recomendada]) y las 3 que más aportan.
- **Tinder con historial:** pregunta solo por películas vistas y sin calificar. Utilidad = cuánto sostiene la lista actual (suma de B[película, recomendadas]) × probabilidad de "no me gusta". Muestra la tabla de las 10 candidatas con los dos factores. Después de cada respuesta se recalcula la lista. "No la vi / no me acuerdo" no cambia nada: es saltear la tarjeta.
- **Tinder de usuario nuevo:** las 5 fijas. La lista es log(popularidad) + 3 × EASE(respuestas), con 2 estrenos por popularidad.

### La página (`demo/app.py`)

- **Barra lateral:**
  - modo (con historial o usuario nuevo);
  - carga de los dos archivos, más un botón "usar los archivos de ejemplo" si existen en `data/raw/netflix_personal/`;
  - parámetros: λ (500 a 10.000), peso de "me encanta", peso de lo visto sin calificar, exponente de popularidad, mínimo y máximo de estrenos, vida media de los gustos (apagada al empezar; ver "¿Pesan más los gustos recientes?" en `docs/02_diseno.md`), ventana de estreno en años, solo catálogo argentino.
- **Pasos numerados, de arriba hacia abajo:**
  1. Lectura: cuántas líneas, episodios, películas reconocidas y no reconocidas, y la tabla.
  2. Tus gustos: la tabla de pesos.
  3. Tinder: tarjeta, cuatro botones, la tabla de utilidad y el cambio de la lista después de cada respuesta.
  4. La cuenta de los lugares de estreno, con números.
  5. La lista contra el rival, con el porqué de cada una.
  6. "Debajo del capó":
     - las películas más parecidas a una que elijas, según EASE;
     - la fórmula de EASE;
     - qué quedó afuera por MovieLens.
- Cada número que aparece dice de dónde sale, en una línea.

## Lo que queda a criterio de quien construye

- El orden exacto de las secciones, los textos de ayuda y los gráficos, siempre que se vea el mecanismo.
- Cómo guardar la matriz G (npy) y los cachés de Streamlit.
- Las pruebas: el motor tiene pruebas con datos chicos inventados (reconocer títulos, pesos, lugares de estreno y que la lista no repita ni muestre lo visto).
