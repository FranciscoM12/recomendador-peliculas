# Demo del recomendador "por dentro": plan de construcción

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Objetivo:** una página local que lee el historial y las calificaciones de Netflix, recomienda con el sistema elegido en `docs/02_diseno.md` y muestra cada paso por dentro, con el Tinder de 5 tarjetas y parámetros que se mueven en vivo.

**Arquitectura:**
- `demo/motor.py` tiene toda la lógica en funciones puras de numpy y pandas, con pruebas.
- `demo/app.py` es la página de Streamlit: solo dibuja y llama al motor.
- Dos scripts preparan los datos una vez: títulos en castellano de TMDB y el modelo de la demo en `data/demo/`.
- Un script comprueba que el motor da las mismas listas que `scripts/prototipos/lista.py` con el mismo EASE.

**Herramientas:** Python 3.13, numpy, pandas, scipy, requests (ya instalados); Streamlit y pytest (nuevos, en `requirements-demo.txt`).

**Diseño:** `docs/superpowers/specs/2026-12-18-demo-recomendador-design.md`. Quien construye lee los dos.

## Reglas para todas las tareas

- **Sin commits ni push:** lo pide `CLAUDE.md`. Las tareas no tienen paso de commit; todo queda sin commitear.
- **Datos personales:** `data/raw/netflix_personal/` no se copia a otra carpeta, no se sube y no sale de la computadora. Streamlit corre con `server.address = "localhost"` y `browser.gatherUsageStats = false`.
- **La clave de TMDB:** está en `.env` y nunca se imprime, ni siquiera en un error.
- **Nada de 2023 se mide.** La demo aprende de todo MovieLens (hasta el 13/10/2023) solo para recomendar. Los scripts nuevos no importan `scripts/prototipos/comun.py`, que traba 2023; solo el script de comprobación de la Tarea 3 lo usa, con 2022.
- **Comandos:** desde la carpeta del proyecto, en PowerShell, con `$env:PYTHONUTF8 = 1` y `.venv\Scripts\python`. Las pruebas: `.venv\Scripts\python -m pytest tests -v`.
- **Textos de la página:** en castellano simple. Los números escritos, con coma decimal: helper `num(x, d=4)` en `app.py`.
- **Valores fijos del diseño:**
  - λ = 1.000;
  - "me encanta" vale 2, "me gusta" 1, "no me gusta" 0 y lo visto sin calificar 1;
  - exponente de popularidad 2;
  - de 1 a 4 estrenos, con previa 5 y los últimos 20 gustos;
  - estreno al verla = 2 años o menos entre la película y la fecha en que la viste;
  - ventana de estrenos de 3 años (2021 a 2023);
  - popularidad = notas de 4 o más de los últimos 90 días, + 1;
  - P(no me gusta) = (notas de 3,5 o menos + 1) / (notas + 2);
  - usuario nuevo: γ = 3 y 2 estrenos;
  - las 5 fijas, en este orden: Inception 79132, Interstellar 109487, The Dark Knight 58559, The Matrix 2571 y Fight Club 2959.

## Para revisar con cuidado

Casos que el diseño no nombra y que probablemente le pasen a quien use la demo:
1. **El archivo de Netflix viene con otra forma:** fechas día/mes (`28/12/23`), año de 4 cifras o marca BOM al principio. Tiene que leerse igual. Pruebas en la Tarea 2.
2. **Títulos de películas con ":" y "Parte" o "Volumen"** (*Kill Bill: Volumen 1*, *Harry Potter y las reliquias de la muerte: Parte 2*). No pueden marcarse como episodios. Prueba en la Tarea 2.
3. **Historial sin películas reconocidas, o un CSV sin las columnas esperadas.** La página tiene que mostrar un aviso claro y la lista de "sin gustos" (popularidad y estrenos), sin romperse. Pruebas en las Tareas 2 y 3.
4. **La misma película vista varias veces, o vista y calificada.** Tiene que quedar una sola fila, y la calificación gana. Pruebas en las Tareas 2 y 3.
5. **Solo catálogo argentino con pocos estrenos** (en la demo hay 5) y un mínimo de estrenos mayor que los disponibles. La lista usa los que hay, no repite y no muestra lo ya visto, aunque quede más corta. Prueba en la Tarea 3.

---

### Task 1: Títulos en castellano de TMDB

**Archivos:**
- Crear: `scripts/05_descargar_titulos_es.py`, `requirements-demo.txt`, `tests/conftest.py`, `tests/test_titulos.py`

**Interfaces:**
- Usa: `leer_clave()` de `scripts/03_descargar_sinopsis.py`, importado con `importlib.import_module("03_descargar_sinopsis")`. Ese script tiene `if __name__ == "__main__"`, así que importarlo no lo corre.
- Produce: `data/raw/tmdb_titulos/titulos_es.csv` con columnas `movieId, tmdbId, titulo, origen`, una fila por título distinto. `origen` es `es-AR`, `alt-AR`, `es-MX`, `es-ES` u `original`.
- Produce: `titulos_de(datos: dict) -> list[tuple[str, str]]`, pares (título, origen) sin repetir el mismo texto. Si un texto aparece en dos orígenes, queda el primero en este orden: es-AR, alt-AR, es-MX, es-ES, original. Los títulos vacíos se descartan.

- [ ] **Paso 1: instalar lo nuevo y fijar versiones.** Correr `.venv\Scripts\python -m pip install streamlit pytest`. Escribir `requirements-demo.txt` con las versiones exactas que quedaron (`pip show streamlit pytest`), con un comentario arriba: "Solo para la demo (demo/app.py). Instalar después de requirements.txt."

- [ ] **Paso 2: escribir `tests/conftest.py`.** Agrega `demo/` y `scripts/` a `sys.path` para que las pruebas importen `motor` y `05_descargar_titulos_es`.

- [ ] **Paso 3: escribir la prueba que falla.**

```python
import importlib
titulos = importlib.import_module("05_descargar_titulos_es")

def test_titulos_de_castellano_argentino_y_original():
    datos = {"title": "The Shawshank Redemption", "original_title": "The Shawshank Redemption",
             "translations": {"translations": [
                 {"iso_639_1": "es", "iso_3166_1": "MX", "data": {"title": "Sueños de libertad"}},
                 {"iso_639_1": "es", "iso_3166_1": "ES", "data": {"title": "Cadena perpetua"}},
                 {"iso_639_1": "es", "iso_3166_1": "AR", "data": {"title": ""}},
                 {"iso_639_1": "fr", "iso_3166_1": "FR", "data": {"title": "Les Évadés"}}]},
             "alternative_titles": {"titles": [{"iso_3166_1": "AR", "title": "Sueños de fuga"},
                                               {"iso_3166_1": "US", "title": "Shawshank"}]}}
    assert titulos.titulos_de(datos) == [("Sueños de fuga", "alt-AR"), ("Sueños de libertad", "es-MX"),
                                         ("Cadena perpetua", "es-ES"), ("The Shawshank Redemption", "original")]

def test_titulos_de_sin_traducciones():
    assert titulos.titulos_de({"title": "X", "original_title": "X"}) == [("X", "original")]
```

- [ ] **Paso 4: comprobar que falla.** Correr `.venv\Scripts\python -m pytest tests/test_titulos.py -v`. Tiene que fallar porque el módulo no existe.

- [ ] **Paso 5: escribir el script.** `scripts/05_descargar_titulos_es.py` con:
  - `titulos_de(datos)`;
  - `bajar(tmdb_id, clave) -> dict`: pide `GET /movie/{id}` con `append_to_response=translations,alternative_titles` y `language=en-US`. Usa los mismos reintentos que `bajar()` de `03_descargar_sinopsis.py`: 429 y 5xx con espera, 404 da lista vacía, 401 corta, y los errores no muestran la URL;
  - `main()` con `--limite N`, avance en `data/raw/tmdb_titulos/avance.jsonl` para retomar después de Ctrl+C, y 8 hilos.

  Las películas son las 4.000 con más notas de todo MovieLens: `ratings.csv` entero, `movieId.value_counts().index[:4000]`. Es la misma regla que usa la Tarea 5. El tmdbId sale de `links.csv`, y las que no tienen tmdbId se saltean. Al final imprime cuántas películas tienen al menos un título en castellano, con porcentaje.

- [ ] **Paso 6: comprobar que pasa.** Correr `.venv\Scripts\python -m pytest tests/test_titulos.py -v`. Tiene que dar PASS en las 2.

- [ ] **Paso 7: prueba chica contra TMDB.** Correr `.venv\Scripts\python scripts/05_descargar_titulos_es.py --limite 20`. Tiene que terminar sin errores y escribir el CSV con filas de las 20.

- [ ] **Paso 8: descarga completa.** Correr `.venv\Scripts\python scripts/05_descargar_titulos_es.py` (en segundo plano: tarda unos minutos). Después, comprobar en el CSV:
  - 79132 tiene "El origen";
  - 296 tiene "Tiempos violentos";
  - 318 tiene "Sueños de fuga";
  - el resumen da más del 95% con título en castellano.

---

### Task 2: Motor, leer y reconocer

**Archivos:**
- Crear: `demo/motor.py` (primera parte), `tests/test_motor.py`

**Interfaces:**
- `normalizar(t: str) -> str`: lo mismo que `limpio()` de `scripts/04_chequear_cruce.py`. Saca "’" y "'", acentos y signos; pasa a minúsculas; cambia "&" por "and"; junta los espacios.
- `variantes_ml(titulo: str) -> list[str]`: lo mismo que `candidatos()` de `04_chequear_cruce.py`. Saca el año, separa los "(a.k.a. …)" y pasa el artículo final adelante. Usa la misma lista `ARTICULOS`.
- `leer_historial(archivo: str | Path | bytes | IO[bytes]) -> pd.DataFrame` con columnas `titulo` (str) y `fecha` (Timestamp).
  - Columnas aceptadas: "Title"/"Date" (Netflix) o "titulo"/"fecha".
  - Decodifica con `utf-8-sig` y, si falla, con `latin-1`.
  - Fechas: prueba en orden `%m/%d/%y`, `%d/%m/%y`, `%m/%d/%Y` y `%d/%m/%Y`, y se queda con el primero que lee todas las fechas no vacías; si ninguno, `pd.to_datetime(errors="coerce")`.
  - Si falta la columna de título: `ValueError("No encontré la columna del título …")`.
- `es_episodio(titulos: pd.Series) -> np.ndarray[bool]`, con la regla del diseño: las palabras `Temporada|Capítulo|Episodio|Miniserie|Serie limitada|Season|Episode|Chapter` después de un ":", o el prefijo antes del primer ":" repetido en 3 o más líneas.
- `@dataclass Indice: por_titulo: dict[str, list[int]]`: título normalizado → movieIds, cada lista ya ordenada por preferencia.
- `construir_indice(nombres: pd.DataFrame, items: np.ndarray) -> Indice`.
  - `nombres` tiene las columnas `movieId, titulo, origen, n_notas, en_ar`.
  - Si el origen es `movielens`, se usan las `variantes_ml`; si no, `normalizar`.
  - Orden de preferencia: `en_ar` primero, después estar en `items`, después `n_notas`.
- `reconocer(hist: pd.DataFrame, indice: Indice, items: np.ndarray) -> pd.DataFrame`.
  - Agrega a `hist` las columnas `estado`, `movieId` (Int64, NA si no hay), `idx` (int, −1 si no está en `items`) y `opciones` (int).
  - `estado` puede ser `reconocida`, `dudosa` (más de una opción), `fuera del modelo`, `episodio` o `no reconocida`.
  - Orden de la regla: título entero → episodio → prefijo antes de ":".
- `peliculas_vistas(rec: pd.DataFrame) -> pd.DataFrame` con columnas `idx, movieId, titulo, fecha`: una fila por `idx >= 0` (solo `reconocida` y `dudosa`), con la fecha más reciente.
- `leer_calificaciones(archivo, indice: Indice, items: np.ndarray) -> pd.DataFrame` con columnas `titulo, fecha, calificacion, estado, movieId, idx`.
  - `calificacion` es `me_encanta`, `me_gusta` o `no_me_gusta`.
  - Formato propio: columnas `titulo_netflix`, `calificacion`, `fecha` y, si vienen, `tipo` (las filas `serie` se saltean) y `movieId` (si viene, manda sobre el título).
  - Formato Netflix: columnas `Title Name`, `Thumbs Value` (1, 2 o 3; el 0 se saltea) y `Event Utc Ts`.
  - Sin columna de título o de calificación: `ValueError`.

- [ ] **Paso 1: escribir las pruebas que fallan.** Va en `tests/test_motor.py`, con un `nombres` de prueba como fixture.

```python
NOMBRES = pd.DataFrame([  # movieId, titulo, origen, n_notas, en_ar
    (79132, "Inception (2010)", "movielens", 50000, False), (79132, "El origen", "es-MX", 50000, False),
    (112552, "Whiplash (2014)", "movielens", 20000, False),
    (261, "Little Women (1994)", "movielens", 9000, False), (261, "Mujercitas", "es-MX", 9000, False),
    (209315, "Little Women (2019)", "movielens", 3000, True), (209315, "Mujercitas", "es-MX", 3000, True),
    (999, "Obscure Film (1950)", "movielens", 5, False),
    (260, "Star Wars: Episodio IV - Una nueva esperanza", "es-MX", 80000, False),
], columns=["movieId", "titulo", "origen", "n_notas", "en_ar"])
ITEMS = np.array([79132, 112552, 261, 209315, 260])     # 999 queda fuera del modelo

def test_normalizar():
    assert normalizar("Sueños de fuga") == "suenos de fuga"
    assert normalizar("tick, tick...BOOM!") == "tick tick boom"
    assert normalizar("Daddy’s Home") == "daddys home"
    assert normalizar("Romeo & Julieta") == "romeo and julieta"

def test_variantes_ml():
    assert variantes_ml("Shawshank Redemption, The (1994)") == ["the shawshank redemption"]
    assert variantes_ml("Léon: The Professional (a.k.a. The Professional) (Léon) (1994)") == [
        "leon the professional", "the professional", "leon"]

def test_leer_historial_mes_primero():
    h = leer_historial(b'Title,Date\n"Klaus","12/28/23"\n"El origen","3/26/20"\n')
    assert list(h["fecha"]) == [pd.Timestamp("2023-12-28"), pd.Timestamp("2020-03-26")]

def test_leer_historial_sin_columna_de_titulo():
    with pytest.raises(ValueError, match="título"):
        leer_historial(b"a,b\n1,2\n")

def test_leer_historial_dia_primero_y_bom():
    h = leer_historial(b'\xef\xbb\xbfTitle,Date\n"Klaus","28/12/23"\n"El origen","26/3/20"\n')
    assert list(h["titulo"]) == ["Klaus", "El origen"]
    assert list(h["fecha"]) == [pd.Timestamp("2023-12-28"), pd.Timestamp("2020-03-26")]

def test_episodios_sin_confundir_peliculas():
    t = pd.Series(["Fantasmas: Temporada 1: Piloto", "Gambito de dama: Miniserie: Aberturas", "Dark: Capítulo 1",
                   "Kill Bill: Volumen 1", "Harry Potter y las reliquias de la muerte: Parte 2",
                   "Harry Potter y las reliquias de la muerte: Parte 1", "Klaus",
                   "Show X: Uno", "Show X: Dos", "Show X: Tres"])
    assert list(es_episodio(t)) == [True, True, True, False, False, False, False, True, True, True]

def test_reconocer():
    ind = construir_indice(NOMBRES, ITEMS)
    hist = pd.DataFrame({"titulo": ["El origen", "Whiplash: Música y obsesión", "Fantasmas: Temporada 1: Piloto",
                                    "No existe", "Mujercitas", "Obscure Film", "Star Wars: Episodio IV - Una nueva esperanza"],
                         "fecha": pd.Timestamp("2022-01-01")})
    r = reconocer(hist, ind, ITEMS)
    assert list(r["estado"]) == ["reconocida", "reconocida", "episodio", "no reconocida", "dudosa", "fuera del modelo", "reconocida"]
    assert list(r["movieId"].fillna(-1)) == [79132, 112552, -1, -1, 209315, 999, 260]   # dudosa: gana la del catálogo argentino
    assert list(r["idx"]) == [0, 1, -1, -1, 3, -1, 4]

def test_vista_repetida_queda_una_vez_con_la_ultima_fecha():
    ind = construir_indice(NOMBRES, ITEMS)
    hist = pd.DataFrame({"titulo": ["El origen", "El origen"], "fecha": pd.to_datetime(["2020-01-01", "2023-05-01"])})
    v = peliculas_vistas(reconocer(hist, ind, ITEMS))
    assert len(v) == 1 and v["fecha"].iloc[0] == pd.Timestamp("2023-05-01")

def test_leer_calificaciones_formato_propio():
    csv = (b"fecha,titulo_netflix,netflix_id,calificacion,tipo,movieId\n"
           b"2023-12-28,Whiplash,1,me_encanta,pelicula,112552\n2023-01-01,Seinfeld,2,me_encanta,serie,\n"
           b"2020-03-26,El origen,3,me_gusta,pelicula,\n")
    c = leer_calificaciones(csv, construir_indice(NOMBRES, ITEMS), ITEMS)
    assert list(c["calificacion"]) == ["me_encanta", "me_gusta"] and list(c["movieId"]) == [112552, 79132]

def test_leer_calificaciones_formato_netflix():
    csv = (b"Profile Name,Title Name,Thumbs Value,Event Utc Ts\nF,Whiplash,3,2023-12-28 10:00:00\n"
           b"F,El origen,1,2020-03-26 10:00:00\nF,Whiplash,0,2021-01-01 10:00:00\n")
    c = leer_calificaciones(csv, construir_indice(NOMBRES, ITEMS), ITEMS)
    assert list(c["calificacion"]) == ["me_encanta", "no_me_gusta"]

def test_leer_calificaciones_sin_columnas():
    with pytest.raises(ValueError, match="título"):
        leer_calificaciones(b"a,b\n1,2\n", construir_indice(NOMBRES, ITEMS), ITEMS)
```

- [ ] **Paso 2: comprobar que fallan.** Correr `.venv\Scripts\python -m pytest tests/test_motor.py -v`. Tiene que dar FAIL (no existe `motor`).

- [ ] **Paso 3: escribir esta parte de `demo/motor.py`.** Arriba, un docstring corto que diga qué es y de dónde sale cada regla.

- [ ] **Paso 4: comprobar que pasan.** Correr `.venv\Scripts\python -m pytest tests -v`. Tiene que dar PASS en todas.

---

### Task 3: Motor, gustos y lista (igual que `lista.py`)

**Archivos:**
- Modificar: `demo/motor.py`, `tests/test_motor.py`
- Crear: `scripts/prototipos/25_demo_igual_que_lista.py`

**Interfaces:**
- Usa: `peliculas_vistas` y `leer_calificaciones` (Tarea 2).
- `@dataclass Modelo`, con un elemento por película en el orden de G:

| Campo | Qué es |
|---|---|
| `items` | movieIds |
| `titulo` | título de MovieLens, con el año |
| `anio` | año de la película (float) |
| `generos` | géneros |
| `p90` | popularidad de los últimos 90 días |
| `vistas` | cantidad de notas |
| `p_no` | P(no me gusta) |
| `en_ar` | está hoy en Netflix Argentina (bool) |
| `G` | XᵀX, o `None` |
| `media_estrenos` | parte media de estrenos en los últimos 20 gustos |
| `anio_datos` | último año de datos (int) |
| `fecha_fin` | último día de datos (str) |
| `n_usuarios` | usuarios de los que aprendió EASE |
| `fijas` | las 5 tarjetas del usuario nuevo, como índices (lista de int) |
| `nombres` | la tabla de títulos, o `None` |

  Tiene además la propiedad `col: dict[int, int]` (movieId → índice).
- `ease(G: np.ndarray, lam: float) -> np.ndarray`: la misma fórmula que `comun.ease`, en float64 y devuelta en float32.
- `gustos(vistas: pd.DataFrame, calif: pd.DataFrame, peso_encanta=2.0, peso_visto=1.0) -> pd.DataFrame` con columnas `idx, fecha, origen, peso`.
  - Una fila por `idx >= 0`.
  - `origen` es `me encanta`, `me gusta`, `no me gusta` o `vista`.
  - Si hay calificación, manda la calificación; `fecha` es la más reciente de las dos.
- `vector(g: pd.DataFrame, n: int) -> np.ndarray` (float32, `x[idx] = peso`).
- `lugares_estreno(g, m: Modelo, lo=1, hi=4, previa=5, ultimos=20) -> dict` con claves:
  - `ultimos`: DataFrame de los últimos gustos de peso > 0, con la columna `estreno_al_verla`;
  - `n`, `estrenos`, `media` y `parte`;
  - `lugares`, que es `clip(rint(10 × parte), lo, hi)`.

  `parte = (estrenos + previa × media) / (n + previa)`. `estreno_al_verla = fecha.year − anio <= 2`.
- `reciente(m, ventana=3) -> np.ndarray[bool]`: `m.anio >= m.anio_datos − ventana + 1`.
- `recomendar(m, B, x, conocidas: np.ndarray[bool], n_est: int, exp_pop=2.0, ventana=3, solo_ar=False, k=10) -> pd.DataFrame` con columnas `idx, fuente, puntaje`.
  - `fuente` es `estreno` o `EASE`.
  - Estrenos: `reciente & ~conocidas` (y `& en_ar` con `solo_ar`), ordenados por `max(x@B, 1e-6) × p90**exp_pop`, los primeros `min(n_est, disponibles)`.
  - El resto: `x@B + 1e-6 × p90 / p90.max()`, sin conocidas ni los estrenos ya puestos.
  - Si no hay `k` candidatas, la lista queda más corta.
- `rival(m, conocidas, solo_ar=False, k=10) -> np.ndarray[int]`: lo de mayor `p90` sin conocidas.
- `explicar(m, B, x, j: int) -> pd.DataFrame` con columnas `idx, aporte` (`x[i] × B[i, j]`), solo las `x != 0`, de mayor a menor. La suma de `aporte` da `(x@B)[j]`.
- `parecidas(m, B, i: int, k=10) -> pd.DataFrame` con columnas `idx, peso` (`B[i, j]`), sin `i`, de mayor a menor.

- [ ] **Paso 1: escribir las pruebas que fallan.** Usan un modelo de 6 películas como fixture.

```python
@pytest.fixture
def m():
    X = np.array([[1,1,0,0,0,1],[1,1,1,0,0,0],[0,1,1,1,0,0],[0,0,1,1,1,0],[1,0,0,1,1,1],[1,1,0,0,1,0]], float)
    return Modelo(items=np.array([10,20,30,40,50,60]), titulo=np.array(list("ABCDEF")),
                  anio=np.array([1999,2000,2022,2023,1995,2021.]), generos=np.array([""]*6),
                  p90=np.array([5,4,10,8,1,2.]), vistas=np.array([100,80,50,40,30,20.]),
                  p_no=np.array([.1,.2,.3,.4,.5,.6]), en_ar=np.array([1,1,0,1,0,1], bool), G=X.T @ X,
                  media_estrenos=0.2, anio_datos=2023, fecha_fin="2023-10-13", n_usuarios=6, fijas=[0,1,2,3,4], nombres=None)

def g_de(filas):  # [(idx, fecha, peso)]
    return pd.DataFrame(filas, columns=["idx", "fecha", "peso"]).assign(fecha=lambda d: pd.to_datetime(d["fecha"]), origen="vista")

def test_ease_diagonal_cero_y_formula(m):
    B = ease(m.G, 2.0); P = np.linalg.inv(m.G + 2 * np.eye(6))
    assert np.allclose(np.diag(B), 0) and np.allclose(B[0, 1], -P[0, 1] / P[1, 1], atol=1e-6)

def test_gustos_calificacion_gana_a_vista():
    vistas = pd.DataFrame({"idx": [0, 1], "fecha": pd.to_datetime(["2020-01-01", "2020-02-01"])})
    calif = pd.DataFrame({"idx": [0, 2], "fecha": pd.to_datetime(["2021-01-01", "2019-01-01"]),
                          "calificacion": ["no_me_gusta", "me_encanta"]})
    g = gustos(vistas, calif, peso_encanta=2, peso_visto=1).set_index("idx")
    assert g.loc[0, "peso"] == 0 and g.loc[0, "origen"] == "no me gusta" and g.loc[0, "fecha"] == pd.Timestamp("2021-01-01")
    assert g.loc[1, "peso"] == 1 and g.loc[1, "origen"] == "vista" and g.loc[2, "peso"] == 2

def test_gustos_vacios_dan_vector_cero():
    g = gustos(pd.DataFrame(columns=["idx", "fecha"]), pd.DataFrame(columns=["idx", "fecha", "calificacion"]))
    assert len(g) == 0 and not vector(g, 6).any()

def test_lugares_estreno(m):
    # 5 gustos; C (2022) y D (2023) vistas en 2023 son estrenos al verlas
    g = g_de([(0,"2020-01-01",1),(1,"2020-02-01",1),(4,"2020-03-01",1),(2,"2023-01-01",1),(3,"2023-02-01",1),(5,"2023-03-01",0)])
    assert lugares_estreno(g, m)["lugares"] == 3                      # (2 + 5×0,2) / (5 + 5) = 0,3
    assert lugares_estreno(g, m, ultimos=2)["lugares"] == 4           # (2 + 1) / (2 + 5) = 0,43
    assert lugares_estreno(g.iloc[:0], m)["lugares"] == 2             # sin gustos: la media, 0,2

def test_recomendar_no_repite_ni_muestra_conocidas(m):
    con = np.isin(np.arange(6), [0, 4]); x = np.zeros(6, "float32"); x[0] = 1
    l = recomendar(m, ease(m.G, 2.0), x, con, n_est=1, k=4)
    assert len(l) == 4 and l["idx"].is_unique and not set(l["idx"]) & {0, 4}
    assert l["fuente"].iloc[0] == "estreno" and m.anio[l["idx"].iloc[0]] >= 2021

def test_recomendar_con_pocos_estrenos_disponibles(m):
    l = recomendar(m, ease(m.G, 2.0), np.zeros(6, "float32"), np.isin(np.arange(6), [0]), n_est=4, solo_ar=True, k=4)
    assert list(l["fuente"]).count("estreno") == 2 and set(l["idx"]) == {1, 3, 5}    # quedan 3 en el catálogo

def test_recomendar_sin_gustos_es_popularidad(m):
    l = recomendar(m, ease(m.G, 2.0), np.zeros(6, "float32"), np.zeros(6, bool), n_est=1, k=3)
    assert list(l["idx"]) == [2, 3, 0]

def test_rival(m):
    assert list(rival(m, np.isin(np.arange(6), [2]), k=3)) == [3, 0, 1]

def test_explicar_suma_el_puntaje(m):
    B = ease(m.G, 2.0); x = np.array([1, 2, 0, 0, 0, 0], "float32")
    e = explicar(m, B, x, 2)
    assert set(e["idx"]) == {0, 1} and e["aporte"].is_monotonic_decreasing and np.isclose(e["aporte"].sum(), (x @ B)[2])

def test_parecidas(m):
    p = parecidas(m, ease(m.G, 2.0), 0, k=3)
    assert len(p) == 3 and 0 not in set(p["idx"]) and p["peso"].is_monotonic_decreasing
```

- [ ] **Paso 2: comprobar que fallan.** Correr `.venv\Scripts\python -m pytest tests/test_motor.py -v`. Las pruebas nuevas tienen que fallar.

- [ ] **Paso 3: escribir esta parte en `demo/motor.py`.**

- [ ] **Paso 4: comprobar que pasan.** Correr `.venv\Scripts\python -m pytest tests -v`. Tiene que dar PASS en todas.

- [ ] **Paso 5: escribir la comprobación contra `lista.py`.** En `scripts/prototipos/25_demo_igual_que_lista.py` (2022, 50.000 usuarios, como los otros prototipos):
  - importa `comun` y `lista`, y agrega `demo/` a `sys.path`;
  - arma `B = ease(gram(ENTRADAS["solo >= 4"]), 1000)` y las listas de referencia como en `10_estrenos_segun_historial.py` (`listas(...)` y `armar(P, lugares(1, 4))`);
  - toma 500 usuarios evaluados al azar (semilla 0) y les arma un `Modelo` con `items`, `anio=lista.estreno`, `p90=lista.p90`, `media_estrenos=lista.d["nueva"].mean()`, `anio_datos=ANIO − 1` y `en_ar=catalogo_argentino()`, con `G=None`, `nombres=None` y el resto de los campos con relleno (no se usan);
  - a cada usuario: gustos = sus notas de 4 o más (peso 1, fecha = la de la nota), conocidas = todo lo que calificó, `lugares_estreno(g, m)["lugares"]` y `recomendar(m, B, x, conocidas, n_est)`;
  - imprime cuántos usuarios tienen igual la cantidad de estrenos, cuántos la lista idéntica, y el NDCG@10 medio de las dos versiones (`ndcg` con `rel`).

- [ ] **Paso 6: correr la comprobación.** Correr `.venv\Scripts\python scripts/prototipos/25_demo_igual_que_lista.py` (unos 3 minutos). Tiene que dar:
  - la cantidad de estrenos igual en 500 de 500;
  - la lista idéntica en al menos 495 de 500 (solo cambian los empates exactos);
  - NDCG@10 igual hasta el cuarto decimal.

  Si no da, buscar la diferencia antes de seguir.

---

### Task 4: Motor, Tinder

**Archivos:**
- Modificar: `demo/motor.py`, `tests/test_motor.py`

**Interfaces:**
- Usa: `Modelo`, `ease`, `recomendar`, `gustos` y `reciente` (Tarea 3).
- `utilidad_tarjetas(m, B, lista_idx: np.ndarray, candidatas: np.ndarray, k=10) -> pd.DataFrame` con columnas `idx, sostiene, p_no, utilidad`.
  - `sostiene = B[c, lista_idx].sum()`.
  - `utilidad = sostiene × p_no[c]`.
  - Ordenada de mayor a menor, las primeras `k`.
- `siguiente_tarjeta(m, B, lista_idx, candidatas, ya: set[int]) -> int | None`: la de mayor utilidad que no está en `ya`; `None` si no queda ninguna.
- `respuestas_a_calificaciones(respuestas: dict[int, str], vistas: pd.DataFrame) -> pd.DataFrame` con columnas `idx, fecha, calificacion`.
  - Las respuestas son `me_encanta`, `me_gusta`, `no_me_gusta` o `no_la_vi`.
  - `no_la_vi` no genera fila (es saltear).
  - La fecha es la de `vistas` para ese idx.
- `lista_nuevo(m, B, respuestas: dict[int, str], gamma=3.0, peso_encanta=2.0, n_est=2, ventana=3, solo_ar=False, k=10) -> pd.DataFrame` con columnas `idx, fuente, puntaje`.
  - `x[idx]` vale `peso_encanta` (me encanta) o 1 (me gusta).
  - Conocidas: me encanta, me gusta y no me gusta.
  - Estrenos por `p90`.
  - El resto por `log(p90) + gamma × (x@B)`, con `fuente = "popular + EASE"`.

- [ ] **Paso 1: escribir las pruebas que fallan.**

```python
def test_utilidad_tarjetas(m):
    B = ease(m.G, 2.0); u = utilidad_tarjetas(m, B, np.array([2, 3]), np.array([0, 1, 4]))
    c = u["idx"].iloc[0]
    assert np.isclose(u["utilidad"].iloc[0], B[c, [2, 3]].sum() * m.p_no[c]) and u["utilidad"].is_monotonic_decreasing

def test_siguiente_tarjeta_salta_las_ya_preguntadas(m):
    B = ease(m.G, 2.0); cand = np.array([0, 1, 4])
    primera = siguiente_tarjeta(m, B, np.array([2, 3]), cand, set())
    assert siguiente_tarjeta(m, B, np.array([2, 3]), cand, {primera}) not in (primera, None)
    assert siguiente_tarjeta(m, B, np.array([2, 3]), cand, {0, 1, 4}) is None

def test_respuestas_a_calificaciones_saltea_no_la_vi():
    vistas = pd.DataFrame({"idx": [0, 1, 4], "fecha": pd.to_datetime(["2020-01-01", "2021-01-01", "2022-01-01"])})
    c = respuestas_a_calificaciones({0: "no_me_gusta", 1: "no_la_vi", 4: "me_encanta"}, vistas)
    assert list(c["idx"]) == [0, 4] and list(c["calificacion"]) == ["no_me_gusta", "me_encanta"]

def test_lista_nuevo_sin_respuestas_es_popularidad(m):
    assert list(lista_nuevo(m, ease(m.G, 2.0), {}, n_est=1, k=3)["idx"]) == [2, 3, 0]

def test_lista_nuevo_excluye_lo_visto(m):
    l = lista_nuevo(m, ease(m.G, 2.0), {0: "me_encanta", 3: "no_me_gusta", 1: "no_la_vi"}, n_est=1, k=4)
    assert not {0, 3} & set(l["idx"]) and l["idx"].is_unique
```

- [ ] **Paso 2: comprobar que fallan.** Correr `.venv\Scripts\python -m pytest tests/test_motor.py -v`. Las 5 nuevas tienen que fallar.

- [ ] **Paso 3: escribirlas en `demo/motor.py`.**

- [ ] **Paso 4: comprobar que pasan.** Correr `.venv\Scripts\python -m pytest tests -v`. Tiene que dar PASS en todas.

---

### Task 5: Preparar el modelo de la demo

**Archivos:**
- Crear: `scripts/06_preparar_demo.py`
- Modificar: `demo/motor.py` (agregar `guardar_modelo` y `cargar_modelo`), `tests/test_motor.py`

**Interfaces:**
- Usa: `Modelo` y `variantes_ml` (Tareas 2 y 3), y `data/raw/tmdb_titulos/titulos_es.csv` (Tarea 1).
- `guardar_modelo(m: Modelo, carpeta: Path) -> None`. Escribe:
  - `G.npy` en float32;
  - `peliculas.csv` (`movieId, titulo, anio, generos, p90, vistas, p_no, en_ar`, en el orden de G);
  - `nombres.csv`;
  - `meta.json` (`media_estrenos, anio_datos, fecha_fin, n_usuarios, fijas` como movieIds).
- `cargar_modelo(carpeta: Path) -> Modelo`: lee lo anterior y pasa G a float64.

- [ ] **Paso 1: escribir la prueba que falla.**

```python
def test_guardar_y_cargar_modelo(m, tmp_path):
    m.nombres = NOMBRES
    guardar_modelo(m, tmp_path); m2 = cargar_modelo(tmp_path)
    assert np.array_equal(m2.items, m.items) and np.allclose(m2.G, m.G) and m2.fijas == m.fijas
    assert m2.media_estrenos == m.media_estrenos and list(m2.en_ar) == list(m.en_ar) and len(m2.nombres) == len(NOMBRES)
```

- [ ] **Paso 2: comprobar que falla.** Correr `.venv\Scripts\python -m pytest tests/test_motor.py::test_guardar_y_cargar_modelo -v`. Tiene que dar FAIL.

- [ ] **Paso 3: escribir `guardar_modelo` y `cargar_modelo`.**

- [ ] **Paso 4: comprobar que pasa.** Correr `.venv\Scripts\python -m pytest tests -v`. Tiene que dar PASS en todas.

- [ ] **Paso 5: escribir `scripts/06_preparar_demo.py`.** Arma el `Modelo` con todo `ratings.csv` y lo guarda en `data/demo/` con `guardar_modelo`. Reglas:
  - `items` = `movieId.value_counts().index[:4000]` (la misma regla que en la Tarea 1).
  - Usuarios = los que tienen 20 notas o más.
  - G = XᵀX, con X dispersa de sus notas de 4 o más en `items` (`scipy.sparse`).
  - `vistas` y `p_no` salen de todas las notas.
  - `p90` = notas de 4 o más con fecha ≥ la última fecha − 90 días, + 1.
  - `media_estrenos`: los últimos 20 gustos (4 o más) de cada usuario en `items`, por fecha, y la parte que fue estreno al verlos.
  - `anio` sale del título; `en_ar` de `links.csv` y `data/raw/tmdb/netflix_ar_movies.csv`.
  - `nombres`: todas las películas de `movies.csv` (origen `movielens`) más `titulos_es.csv`, con `n_notas` y `en_ar`.
  - `fijas`: los 5 movieIds de las reglas, con un `assert` de que están en `items`.

  Al final imprime:
  - usuarios, notas, fecha final y `media_estrenos`;
  - cuántos estrenos (ventana 3) hay en total y en el catálogo argentino;
  - el porcentaje de las 4.000 con título en castellano;
  - el tiempo que tardó.

- [ ] **Paso 6: correrlo.** Correr `.venv\Scripts\python scripts/06_preparar_demo.py`. Tiene que:
  - terminar sin errores;
  - dejar `data/demo/` con `G.npy` (unos 64 MB), `peliculas.csv` (4.000 filas), `nombres.csv` y `meta.json`;
  - imprimir unos 200.000 usuarios y una fecha final del 13/10/2023.

- [ ] **Paso 7: prueba de humo con datos reales.** Con un `python -c` que use `cargar_modelo` y el motor, comprobar tres cosas:
  1. Alguien a quien le encantan *Toy Story* (1) y *Toy Story 2* (3114) recibe *Toy Story 3* (78499) entre sus 10.
  2. `reconocer` lleva "El origen" a 79132, "Tiempos violentos" a 296 y "Sueños de fuga" a 318.
  3. Cambiar λ de 1.000 a 5.000 tarda menos de 10 segundos.

---

### Task 6: La página

**Archivos:**
- Crear: `demo/app.py`, `.streamlit/config.toml`, `tests/test_app.py`

**Interfaces:**
- Usa: todo lo público de `demo/motor.py` (Tareas 2 a 5) y `data/demo/`.
- `.streamlit/config.toml`:

```toml
[server]
address = "localhost"
headless = true
[browser]
gatherUsageStats = false
```

- [ ] **Paso 1: escribir las pruebas de la página que fallan.** Usan `streamlit.testing.v1.AppTest` y se saltean si falta `data/demo/meta.json`.
  - `test_app_arranca_sin_errores`: `AppTest.from_file("demo/app.py", default_timeout=120).run()` y `not at.exception`.
  - `test_app_usuario_nuevo_responde_una_tarjeta`: elige el modo "Usuario nuevo" en el selector de la barra lateral, toca el botón "Me encanta" y comprueba que no hay excepción y que la tabla de la lista sigue ahí.
  - `test_app_con_archivos_de_ejemplo`: se saltea si no está `data/raw/netflix_personal/`. Toca "Usar los archivos de ejemplo" y comprueba que no hay excepción y que el paso 1 muestra un número de películas reconocidas mayor que 0.

- [ ] **Paso 2: comprobar que fallan.** Correr `.venv\Scripts\python -m pytest tests/test_app.py -v`. Tiene que dar FAIL (no existe `app.py`).

- [ ] **Paso 3: escribir `demo/app.py`.** Va con el orden y el contenido del diseño (sección "La página"). Decisiones fijas:
  - **Cachés:**
    - `cargar_modelo` con `st.cache_resource`;
    - `ease(m.G, lam)` con `st.cache_resource(max_entries=3)`;
    - `construir_indice` con `st.cache_resource`.
  - **Barra lateral:**
    - modo (`"Con mi historial"` / `"Usuario nuevo"`);
    - dos `file_uploader` y el botón "Usar los archivos de ejemplo", que solo aparece si existen los dos archivos de `data/raw/netflix_personal/`;
    - λ con `select_slider` entre `[200, 500, 1000, 2000, 5000, 10000]`;
    - "me encanta" de 1 a 3, paso 0,5;
    - visto sin calificar de 0 a 1, paso 0,1;
    - exponente de 0 a 4, paso 0,5;
    - estrenos mínimo y máximo con un `slider` de rango 0 a 10;
    - ventana de 1 a 5 años;
    - solo catálogo argentino;
    - γ de 0 a 10 (solo en usuario nuevo).
  - **Estado del Tinder:** en `st.session_state["respuestas"]` (idx → respuesta). Se borra al cambiar de modo o de archivos.
    - Cuatro botones: "Me encanta", "Me gusta", "No me gusta", "No la vi / no me acuerdo".
    - Con historial: las respuestas entran a `gustos` con `respuestas_a_calificaciones`.
    - Después de cada respuesta se muestra qué entró y qué salió de la lista.
  - **Errores de lectura** (`ValueError`): `st.error` con el mensaje. La página sigue con la lista sin gustos.
  - **Cada número** lleva, en una línea, de dónde sale: por ejemplo, "popularidad = notas de 4 o más en los últimos 90 días de MovieLens, hasta el 13/10/2023".
  - **Nada de datos personales en la consola** ni en archivos: solo en la página.

- [ ] **Paso 4: comprobar que pasan.** Correr `.venv\Scripts\python -m pytest tests -v`. Tiene que dar PASS en todas.

---

### Task 7: Probarla con los archivos de Francisco y dejar las instrucciones

**Archivos:**
- Crear: `.claude/launch.json`
- Modificar: `CLAUDE.md`

- [ ] **Paso 1: configurar el arranque.** Crear `.claude/launch.json` con una configuración `demo`: `.venv\Scripts\python -m streamlit run demo/app.py` en el puerto 8501. Abrirla con `preview_start`.

- [ ] **Paso 2: recorrerla con "Usar los archivos de ejemplo".** Comprobar en la página:
  - el paso 1 muestra los episodios separados y cientos de películas reconocidas, con *El origen* → *Inception*;
  - el Tinder con historial elige películas vistas y sin calificar, y la tabla de utilidad tiene sus dos factores;
  - la cuenta de estrenos da un número entre 1 y 4 con la fórmula a la vista;
  - mover λ, el exponente y "solo catálogo argentino" cambia la lista;
  - el modo "Usuario nuevo" muestra *Inception* primero.

  Revisar la consola del navegador sin errores y sacar una captura.

- [ ] **Paso 3: anotar las instrucciones en `CLAUDE.md`.** Agregar una sección "Demo" con:
  - los comandos: instalar `requirements-demo.txt`, correr `05_descargar_titulos_es.py` y `06_preparar_demo.py` una vez, y `.venv\Scripts\python -m streamlit run demo/app.py`;
  - que abre en `http://localhost:8501`;
  - que lee los datos personales desde la computadora y no los sube.

  Agregar también una línea en "Dónde quedó".

- [ ] **Paso 4: verificación final.** Correr `.venv\Scripts\python -m pytest tests -v` (todas PASS) y `git status`: `data/demo/`, `data/raw/tmdb_titulos/` y `data/raw/netflix_personal/` no tienen que aparecer.
