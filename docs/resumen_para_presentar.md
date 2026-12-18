# Resumen para presentar: qué hicimos, qué decidimos y cómo funciona

Machete para la exposición. Sigue el orden de `docs/presentacion/presentacion.html` (20 diapositivas). El detalle y todos los intervalos están en `docs/02_diseno.md`.

---

## La idea en 30 segundos

- **Problema:** recomendar a cada persona 10 películas que le gusten más que "lo más popular" (opción B del trabajo final).
- **Qué armamos:** una lista de 10 que mezcla **de 1 a 4 estrenos**, según cuánto le gustan los estrenos a cada uno, y **el resto personal con EASE**, un modelo que aprende qué películas le gustan a la misma gente.
- **Resultado:** NDCG@10 de **0,1889 contra 0,1408** del rival en la prueba final con 2023 (**+0,048, +34%**, IC 95% [+0,043; +0,053]). La prueba se corrió una sola vez y no se tocó nada después.
- **Cómo trabajamos:** de a una decisión por vez. Cada una tiene evidencia, intervalo de confianza y lo que se descartó. Se eligió con 2022, se repitió con 2021 y se confirmó una sola vez con 2023.

---

## 1. Los datos y el cruce (punto 1 de la consigna)

**Qué decir:** "Unimos cuatro fuentes por código y verificamos el cruce."

- **MovieLens 32M:** 32 millones de notas de 200 mil usuarios, hasta octubre de 2023. Es lo que dice qué le gustó a cada uno.
- **IMDb:** de qué es cada película (géneros, directores, nota).
- **TMDB:** sinopsis y títulos en castellano (TMDB autorizó el uso).
- **Netflix:** el catálogo de Argentina y el Top 10 semanal.
- **Chequeos** (`docs/03_cruce.md`): de las 4.000 películas del modelo, el 100% está en IMDb y el 99,9% coincide en el año con IMDb y TMDB. La nota de MovieLens y la de IMDb tienen correlación de 0,92. Las 9 sospechosas se revisaron a mano y estaban bien unidas. El Top 10 se une por título en el 62% de los casos.
- **Dato incómodo de entrada:** la mitad del catálogo de Netflix Argentina (49,5%) no tiene ninguna nota en MovieLens, y ninguna película estrenada desde 2024 llega a 50 notas.

## 2. Cómo se evalúa (decisión 4)

**Qué decir:** "Entrenamos con el pasado y probamos con el futuro, con la misma fecha de corte para todos."

- **Cambio respecto de la clase:** la clase usaba "las últimas 5 notas de cada usuario a prueba". Verificamos que eso casi no separa en el tiempo: en el 93% de los usuarios, la prueba llega a menos de una hora del entrenamiento, porque mucha gente carga todo de una vez.
- **Separación elegida:** se entrena hasta 2021 y se mide con 2022, que es donde se elige todo. Se repite entero con 2021. **2023 queda guardado para una sola prueba final.**
- **Métrica principal:** NDCG@10 (premia acertar y acertar arriba), con "acierto" = nota de 4 o más. Secundarias: precision, recall, cobertura y novedad. Intervalo de 95% por bootstrap de usuarios.
- **Comprobamos que el código mide bien:** reproduce los resultados de la clase con su mismo protocolo, salvo el híbrido (probablemente porque no tenemos el elenco).

## 3. El rival (decisión 5): el cambio más importante

**Qué decir:** "Elegimos el rival más difícil. Con el de la clase, cualquier modelo parece bueno."

- Al principio comparábamos contra la popularidad de todo un año: EASE le ganaba por mucho (+0,05).
- **Cuando cambiamos a "lo más popular de los últimos 90 días", EASE solo empataba.** Ese fue el giro del trabajo: obligó a buscar de dónde salía una mejora real.
- Se probaron 30, 90, 180 y 365 días. 30 y 90 rinden igual; se eligió 90 (más tiempo para juntar notas).
- **Por qué empata:** EASE sabe qué va con tus gustos, pero no sabe qué es actual.

## 4. Qué cuenta como "le gustó" (decisión 2)

**Qué decir:** "El modelo aprende solo de las notas de 4 o más, no de todo lo visto."

- Como en la clase, acierto = nota de 4 o más (la conclusión no cambia con otras cinco definiciones).
- Lo que sí medimos: **qué historial recibe el modelo.** Darle solo lo que le gustó sube el NDCG de 0,120 a 0,146 frente a darle todo lo visto (que trata igual una película amada y una odiada).

## 5. Sin perilla de "sorprendeme" (decisión 3)

**Qué decir:** "Probamos dejar que el usuario elija entre acierto y descubrimiento, y no hacía falta: el modelo ya se adapta solo."

- Una perilla igual para todos les cuesta 18% de acierto a quienes tienen gustos menos conocidos.
- Una perilla por usuario no mejora: el modelo ya recomienda cosas menos conocidas a quien le gustan cosas menos conocidas (correlación 0,78).
- Un selector "Más conocidas / Automático / Sorprendeme" no acierta más y no se puede probar si la gente lo usaría. **Queda una sola lista, "Automático".**

## 6. El modelo (decisión 6)

**Qué decir:** "Para la parte personal, EASE. La mejora sobre el rival viene de sumar estrenos según el gusto de cada uno."

**Por qué EASE:** comparamos EASE, ALS y el SVD de la clase con los mismos datos.

| Modelo | En la lista, 2022 | Entrenamiento |
|---|---|---|
| **EASE** | **0,1916** | 3 segundos |
| ALS (256 ejes) | 0,1904 | 7 minutos |
| ALS (512 ejes) | 0,1916 (empata) | 56 minutos |
| SVD de la clase | 0,1779 | 1 segundo |

EASE acierta igual o más, tiene un solo ajuste (λ = 1.000) y entrena en segundos. **Es la mejora clara sobre el modelo de la clase (punto 2):** dentro de la lista, cambiar SVD por EASE suma 0,014 en los dos años.

**Cómo evolucionó la lista** (esto cuenta bien "los cambios que fuimos haciendo"):

1. **EASE solo:** empata con el rival (0,146 contra 0,150).
2. **5 populares de ahora + 5 personales:** 0,185. Funciona porque las dos listas aciertan en películas distintas. Pero descubrimos que "popular ahora" no era "estreno": incluía Matrix y Sueños de libertad.
3. **1 estreno para todos + 9 personales:** 0,189.
4. **De 1 a 4 estrenos según el historial (la elegida):** 0,1916. A quien le gustan más estrenos le tocan más. El gusto por los estrenos se mantiene en el tiempo (correlación 0,40).

**La regla final:** de los 10 lugares, los estrenos (hasta 2 años) son la misma proporción que en los últimos 20 gustos del usuario, con mínimo 1 y máximo 4. Los estrenos se ordenan por EASE × popularidad². El resto es EASE.

**Aprender de todos:** los prototipos usaban 50.000 usuarios para correr rápido. En el sistema final EASE aprende de los ~190.000: mismo acierto y 5 puntos más de cobertura.

## 7. Lo que probamos y no sumó

**Qué decir:** "Más complejidad no siempre suma. Todo esto empató con EASE solo, así que quedó lo simple."

- **Combinar EASE con ALS:** +0,001, solo en 2022 (el año donde se eligió el peso). La regla fijada antes de correrlo era "si no mejora en los dos años, queda EASE".
- **Sinopsis (TF-IDF y dos embeddings):** solas aciertan muy poco (0,01 contra 0,15). Mezcladas, no suman de forma repetible. Saber de qué trata una película dice mucho menos que saber a quién más le gustó.
- **Notas bajas como "no me gustó":** con peso chico no cambia nada; con peso grande, empeora.
- **Perilla por usuario y selector:** ver decisión 3.

## 8. Arranque en frío (decisión 7, punto 4)

Son dos problemas distintos.

**Películas nuevas (sin notas):**
- **Qué decir:** "Un estreno sin señal de popularidad espera: el contenido no alcanza."
- Simulamos estrenos sin notas. Elegirlos por parecido (géneros, sinopsis, embeddings) es mejor que el azar, pero **no le gana a dejarle ese lugar a EASE** en los dos años. Ni un mes de notas alcanza.
- La ventaja de los estrenos viene de saber qué es popular **ahora**, y eso no está en MovieLens. **Decisión:** un estreno entra a la lista recién cuando tiene una señal (Top 10 de Argentina, vistas o notas).
- **Lo que se pierde:** no se ayuda a descubrir un estreno chico.

**Usuarios nuevos: el "Tinder" de 5 tarjetas que se pueden saltear:**
- **Con historial y sin notas** (como un usuario de Netflix): el historial de visionado solo ya le gana al rival. Las 5 tarjetas preguntan por películas que ya vio, elegidas de a una: las que **más sostienen su lista × probabilidad de que no le guste**. Respuestas: me encanta (vale 2), me gusta (1), no me gusta (sale de los gustos), no la vi. Suma +0,004 a +0,005, lo mismo que 40 tarjetas al azar.
- **Hallazgo:** preguntar por las películas "más dudosas" encuentra casi 4 "no me gusta" de 5 y no mejora nada. Lo que importa es que la película pese en tu lista.
- **Usuario totalmente nuevo:** 5 tarjetas fijas (Inception, The Dark Knight, The Matrix, Fight Club, Interstellar), elegidas con datos. Ayudan sobre todo a saber qué famosas ya vio. Un árbol adaptativo tipo "20 preguntas" no les ganó.
- **Error que encontramos y corregimos:** en la primera corrida, la búsqueda "hizo trampa" eligiendo películas de 1995 que nadie vio, para no bajar la cantidad de estrenos. Se corrigió dándole 2 estrenos fijos a todo usuario nuevo.

## 9. Resultados (punto 3)

**Qué decir:** "La lista le gana al rival en todas las métricas y en los dos años de validación."

Todas las películas (4.000 más calificadas):

| | NDCG@10 2022 | NDCG@10 2021 | **NDCG@10 2023 (final)** |
|---|---|---|---|
| Popularidad histórica (la de la clase) | 0,0594 | 0,0610 | 0,0599 |
| **Rival: popular 90 días** | 0,1501 | 0,1197 | **0,1408** |
| SVD de la clase | 0,1189 | 0,1276 | 0,1281 |
| EASE solo | 0,1454 | 0,1550 | 0,1563 |
| **Lista elegida** | **0,1914** | **0,1701** | **0,1889** |
| Diferencia con el rival | +0,041 | +0,050 | **+0,048 [+0,043; +0,053]** |

- **Acierta más y recomienda menos obvio:** en 2023, precision 0,121 contra 0,084, recall 0,165 contra 0,124, cobertura 39% contra 7% (unas 1.570 películas distintas contra 270), novedad 3,66 contra 3,24.
- **No quedó acomodado a 2022:** de 0,1914 pasa a 0,1889 en 2023.
- **Por usuario (2022):** gana en el 29%, empata en el 61% (casi siempre 0 contra 0, gente que califica poco) y pierde en el 10%.
- **Recomendaciones con sentido:** si te gustó Toy Story, sube Toy Story 2 y 3, Aladdin y El rey león. Nadie le dijo los géneros: lo aprende de quién calificó qué.

**Lo que no salió bien, y hay que decirlo:** en el catálogo argentino de 2023 la lista le gana al rival (+0,033), pero **queda debajo de EASE solo** (0,285 contra 0,328). La causa: ese año hay solo 5 estrenos candidatos en el catálogo (contra 15 en los otros años), así que todos reciben los mismos. No se cambió nada, porque 2023 se usa una sola vez. Queda como mejora: no dar más lugares de estreno que estrenos con señal.

## 10. A/B test (decisión 8, punto 5)

**Qué decir:** "Dos grupos, 28 días, 60 mil cuentas por grupo."

- **Grupo A:** lo más popular de 90 días. **Grupo B:** nuestra lista con el Tinder.
- **Se sortea por cuenta**, no por perfil: comparten el televisor y se cancela por cuenta.
- **Métrica principal:** películas de la fila que termina de ver sin marcar "no me gusta". Es lo más parecido a "nota de 4 o más". Descartadas: horas totales (mucho ruido), clics (premian el póster) y retención (tarda meses).
- **Guardrails (no pueden empeorar):** horas totales vistas, cancelaciones, cuentas que cierran la app sin ver nada (la molestia del Tinder) y "no me gusta" sobre lo recomendado.
- **Tamaño:** sin conexión la mejora es de +47%, pero en el producto suele ser menor; se diseña para ver **+10%**. Eso pide 20 mil cuentas por grupo en 28 días; con margen ×3, porque en Netflix se ven menos películas que en MovieLens, **60 mil**. Es menos del 2% de las cuentas estimadas de Argentina.
- **Reglas:** se revisa el tamaño a la semana sin mirar quién gana; se analiza una sola vez al día 28; se lanza si la métrica mejora con claridad y ningún guardrail empeora.
- **Descartado:** un tercer grupo sin Tinder (pediría cerca del 40% de las cuentas del país para ver su aporte).

## 11. Limitaciones (punto 6)

**Qué decir:** "Lo que estos datos no pueden decir."

- Los usuarios de MovieLens son cinéfilos (unas 400 notas cada uno), no usuarios de Netflix Argentina. El A/B test es lo que lo pone a prueba.
- "Le gustó" es una nota, no una reproducción.
- La mitad del catálogo argentino no tiene notas, y MovieLens termina en 2023.
- Solo películas; en Netflix las series pesan mucho.
- Los ajustes se eligieron con 2022, por eso se repitió en 2021 y se confirmó con 2023.
- Los estrenos chicos no reciben ayuda, y que el Top 10 reemplace a la popularidad de MovieLens es una suposición sin probar.
- El Tinder se simuló con notas viejas.
- El caso personal (nuestro historial de Netflix) es una sola persona: sirve para ejemplos, no como prueba.

## 12. La demo: el recomendador por dentro

**Para qué:** mostrar el mecanismo con un historial real de Netflix, no un producto.

**Cómo abrirla:**

```powershell
.venv\Scripts\python -m streamlit run demo/app.py
```

y en el navegador `http://localhost:8501`. Corre solo en la computadora; los archivos de Netflix no salen de ahí.

**Qué muestra, paso a paso (modo "Con mi historial"):**
1. **Lectura del historial:** cuántas líneas, cuáles son episodios de series, qué películas reconoció y cuáles no.
2. **Tus gustos:** el peso de cada película (me encanta 2, me gusta 1, no me gusta 0, vista sin calificar 1).
3. **Tinder:** la tarjeta, los cuatro botones y la tabla de por qué eligió esa (cuánto sostiene tu lista × probabilidad de que no te guste). La lista se recalcula con cada respuesta.
4. **¿Cuántos estrenos?:** la cuenta con tus últimos 20 gustos.
5. **La lista** contra el rival, con el porqué de cada recomendación (qué películas tuyas la empujaron).
6. **Debajo del capó:** las películas más parecidas a una que elijas, la fórmula de EASE y lo que queda afuera.

En la barra lateral se mueven en vivo λ, el peso de "me encanta", el exponente de popularidad, la cantidad de estrenos y el filtro "solo catálogo argentino". También hay un modo "Usuario nuevo" con las 5 tarjetas fijas.

**Para defenderla:** la demo da exactamente las mismas listas que el código que se midió (500 de 500 en 2022, `25_demo_igual_que_lista.py`). Aprende de todo MovieLens, incluido 2023, pero solo para recomendar: no mide nada.

---

## Tres ideas para cerrar

1. **Un rival honesto.** Con la popularidad de la clase, cualquier modelo gana. Con la de 90 días, el nuestro empataba, y eso obligó a buscar la mejora real.
2. **Personal + actual.** EASE sabe qué va con tus gustos; los lugares de estreno saben qué es actual. Juntos: +34% en una prueba que se usó una sola vez.
3. **Simple cuando empata.** ALS, sinopsis, embeddings, notas bajas y combinaciones no sumaron de forma repetible. Queda lo que se puede explicar.

**Lo que sigue:** el A/B test en Netflix Argentina; no dar más lugares de estreno que estrenos con señal; usar el Top 10 como señal de "popular ahora"; y algún día, series.

---

## Preguntas que pueden hacer

- **"¿Por qué no usaron deep learning / embeddings?"** Los probamos (dos embeddings de sinopsis y TF-IDF): no suman a EASE en películas con notas, y para estrenos sin notas tampoco le ganan a dejarle el lugar a EASE.
- **"¿Qué es EASE?"** Un modelo ítem-ítem: aprende, para cada par de películas, cuánto que te guste una predice que te guste la otra, con una regularización (λ) que evita sobreajustar. Tiene solución exacta, por eso entrena en segundos.
- **"¿No se sobreajustó a 2022?"** Por eso se repitió todo con 2021 sin tocar nada, y se confirmó una sola vez con 2023: 0,1914 en 2022 y 0,1889 en 2023.
- **"¿Por qué no ganan en todos los usuarios?"** El 61% empata, casi siempre 0 contra 0: califica pocas películas en el año y ninguna de las dos listas acierta.
- **"¿Funciona en Netflix de verdad?"** No lo sabemos: los usuarios de MovieLens no son los de Netflix. Por eso el A/B test.
- **"¿Por qué popularidad al cuadrado en los estrenos?"** Fue el mejor exponente probado en 2022. Le da mucho peso a qué es popular ahora, sin perder del todo el gusto de cada uno.
