# Recomendador de películas para Netflix Argentina

Trabajo final (opción B) de Taller de Resolución de Problemas 2, Universidad Austral. Hay que recomendar mejor que "lo más popular". El repositorio se comparte con otra persona.

**Leer primero:** `docs/02_diseno.md` (decisiones, evidencia y lo descartado). Los datos: `docs/01_datos.md` y los chequeos del cruce, `docs/03_cruce.md`. Las ideas sin decidir están en `docs/ideas.md`: se anotan, no se implementan salvo pedido.

## Qué se está haciendo

Diseñar el recomendador **de a una decisión por vez**. El resultado es `docs/02_diseno.md`, no el sistema terminado. Solo películas.

En cada paso:
- Responder en español simple, con 2 o 3 opciones y qué se pierde con cada una.
- Si un experimento puede resolverlo, no preguntar: hacer el prototipo más chico que alcance, mostrar los números con su intervalo de confianza y recomendar según lo observado.
- Si depende de una preferencia o del producto, hacer UNA pregunta por vez y esperar.
- Cuestionar la respuesta si contradice los datos o la consigna.
- Anotar decisión, evidencia y alternativa descartada.

Consigna mínima (decir qué punto cubre cada decisión): 1) cruce MovieLens-IMDb-TMDB con reporte de chequeos; 2) modelo propio o mejora clara de uno de la clase; 3) tabla con popularidad, precision, recall, NDCG, cobertura, novedad e intervalo de la métrica principal; 4) arranque en frío de títulos y usuarios nuevos; 5) diseño de A/B test: métrica principal, guardrails, duración y tamaño; 6) limitaciones.

## Reglas que no se rompen

- **2023 no se toca.** Es la prueba final y se usa una sola vez: ya se usó el 18/12/2026, así que no se vuelve a correr ni se ajusta nada mirándolo. Se elige con 2022 y se repite en 2021 (`ANIO=2021`). El año es el de la nota, no el de estreno.
- **Datos personales:** `data/raw/netflix_personal/` es solo un caso de estudio y no se sube a git.
- **`.env`** tiene la clave de TMDB: no mostrarla ni subirla.
- No hacer commit ni push sin que lo pidan.
- TMDB autorizó usar sus sinopsis con modelos de ML para este proyecto, y también sus títulos y pósters (confirmado el 18/12/2026, para la demo). Si se amplía el uso, preguntar si el permiso lo cubre.

## Dónde quedó (18/12/2026)

Lista de 10: de 1 a 4 estrenos según el historial, y el resto de EASE. NDCG@10 de 0,1916 en 2022 contra 0,1500 del rival (popularidad de 90 días).

Queda EASE solo. Combinarlo con ALS no suma (+0,0011 en 2022 y +0,0006 sin diferencia clara en 2021), y ALS con 512 ejes empata (0,1916, 56 minutos de entrenamiento). En el sistema final, EASE aprende de todos los usuarios (unos 190.000): mismo acierto y 5 puntos más de cobertura. Los prototipos siguen con 50.000 para comparar con lo anterior; `N_USUARIOS=todos` usa a todos.

Las sinopsis (TF-IDF y dos embeddings) no suman a EASE en películas con notas: la decisión 6 está cerrada. Se bajaron las de las 4.081 películas de MovieLens (`03_descargar_sinopsis.py --movielens`) y los embeddings quedaron en `data/raw/tmdb_sinopsis/emb_*.npy` para el arranque en frío. Para correr `15_sinopsis.py` hace falta `requirements-sinopsis.txt`.

Lo que sigue, en orden:
4. Decisión 7, arranque en frío: ya medida (títulos con `17_frio_titulos.py`, usuarios con `19_tinder.py` y `22_tinder_5.py`). Decidida: el Tinder entra con 5 tarjetas que se pueden saltear, y los estrenos sin ninguna señal esperan a tenerla (Top 10 de Argentina, vistas o notas).
5. Decisión 8: decidida (dos grupos, 28 días, 60 mil cuentas por grupo para ver +10%; métrica: películas recomendadas que termina de ver sin marcar "no me gusta"), con `23_ab_tamano.py`. Las limitaciones están escritas. El cruce MovieLens-IMDb-TMDB (punto 1) está hecho: `scripts/04_chequear_cruce.py` escribe `docs/03_cruce.md`. La tabla final (punto 3) está hecha con 2022 y 2021: `24_tabla_final.py` con `N_USUARIOS=todos` (lista 0,1914 contra 0,1501 del rival en 2022; 0,1701 contra 0,1197 en 2021).
6. Confirmación única con 2023: **hecha el 18/12/2026, no se vuelve a correr** (salida en `docs/resultados/prueba_final_2023.txt`). La lista da 0,1889 contra 0,1408 del rival (+0,048): se confirma. En el catálogo argentino queda debajo de EASE solo, porque hay solo 5 estrenos candidatos.
7. Demo para la presentación: hecha (ver la sección "Demo").

## Demo: el recomendador por dentro

Una página local que lee un historial de Netflix y muestra cada paso del sistema elegido, con el Tinder y parámetros en vivo. Es para presentar, no un producto. Diseño en `docs/superpowers/specs/2026-12-18-demo-recomendador-design.md`. La primera vez, después de preparar la PC:

```powershell
.venv\Scripts\python -m pip install -r requirements-demo.txt
.venv\Scripts\python scripts/05_descargar_titulos_es.py
.venv\Scripts\python scripts/06_preparar_demo.py
.venv\Scripts\python scripts/07_descargar_posters.py
```

- `05` baja de TMDB los títulos en castellano de todos los países de habla hispana para 16.000 películas (pide la clave; unos 11 minutos) y `06` arma `data/demo/` (unos 30 segundos). Ninguno de los dos se sube a git. Si `data/demo/` es de antes del 18/12/2026 a la noche, hay que correr los dos de nuevo: con los títulos viejos quedaban 206 títulos sin reconocer en vez de 96.
- `07` baja los pósters de TMDB de las 4.000 películas del modelo a `data/demo/posters/` (pide la clave; unos 200 MB, no se suben). Sin pósters la demo funciona igual: muestra el título en su lugar.
- Para abrirla: `.venv\Scripts\python -m streamlit run demo/app.py`, y en el navegador `http://localhost:8501`.
- Corre solo en la computadora y Streamlit no manda estadísticas (`demo/.streamlit/config.toml`, vale desde cualquier carpeta). Los archivos de Netflix se leen ahí y no se suben.
- El botón "Usar los archivos de ejemplo" aparece solo si están los de `data/raw/netflix_personal/`.
- Pruebas: `.venv\Scripts\python -m pytest tests -v`. `scripts/prototipos/25_demo_igual_que_lista.py` comprueba que el motor de la demo da las mismas listas que `lista.py` (500 de 500 en 2022).
- La demo aprende de todo MovieLens, incluido 2023, solo para recomendar: no mide nada.
- "Vida media de tus gustos" arranca apagada (el sistema validado). Pesar lo reciente se midió después de la prueba final (`26_peso_reciente.py`): con 4 a 8 años suma +0,002 a +0,003 a la lista en 2022 y 2021, y queda solo en la demo.

## Preparar la PC con Windows

Con Python 3.13, en PowerShell y desde la carpeta del proyecto:

```powershell
py -3.13 -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
$env:PYTHONUTF8 = 1
.venv\Scripts\python scripts/prototipos/10_estrenos_segun_historial.py
```

- La última línea comprueba que todo quedó bien: "estrenos 1 a 4, 0 populares" tiene que dar cerca de **0.1916**.
- `PYTHONUTF8` evita errores con los acentos y símbolos de algunos scripts.
- `.venv` no se copia entre computadoras: se crea de nuevo.
- Si git muestra archivos modificados que nadie tocó: `git config core.filemode false`.
- En Windows, OpenBLAS con muchos hilos hacía ALS 17 veces más lento: `modelos.py` resuelve ese paso con 1 hilo. ALS de 256 ejes tarda unos 10 minutos en esta PC (Ryzen 9 5900X, 16 GB de RAM, RTX 3070 de 8 GB).
- Los scripts usan solo el procesador. Para usar la placa de video hay que adaptar ALS: antes, ver el modelo y la memoria con `nvidia-smi`.
- Los archivos de datos que no están en git son MovieLens, IMDb, Netflix Top 10 (`scripts/01_descargar_datos.py`), sinopsis (`scripts/03_descargar_sinopsis.py`, pide clave de TMDB) y `netflix_personal` (solo se copia a mano).
