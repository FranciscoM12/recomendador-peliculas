# Paso 2: diseño del recomendador

Documento vivo: cada decisión se agrega cuando se toma, con su evidencia y lo que se descartó. Los números salen de `scripts/prototipos/`.

**Objetivo del trabajo:** recomendar mejor que "lo más popular" (Track B). **Límite:** solo películas.

## Estado

| # | Decisión | Estado | Punto de la consigna |
|---|---|---|---|
| 1 | Para quién es | Decidida | 4, 6 |
| 2 | Qué cuenta como "le gustó" | Resuelta con datos | 2, 3 |
| 3 | Cuánto priorizar acierto o descubrimiento | Decidida | 3, 5 |
| 4 | Cómo se evalúa | Decidida | 3 |
| 5 | Baseline | Resuelta con datos | 3 |
| 6 | Modelo | Resuelta con datos: estrenos según el historial + EASE solo | 2 |
| 7 | Arranque en frío | Decidida: los estrenos esperan una señal de popularidad; Tinder de 5 tarjetas salteables | 4 |
| 8 | A/B test y limitaciones | Decidida: dos grupos, 28 días, 60 mil cuentas por grupo, para ver +10%; limitaciones escritas | 5, 6 |

**Punto 1, el cruce MovieLens-IMDb-TMDB:** hecho, con su reporte de chequeos en `docs/03_cruce.md` (`scripts/04_chequear_cruce.py`). Entre las 4.000 películas del modelo, el 100% se encuentra en IMDb y el 99,9% coincide en el año (a 1 año o menos) con IMDb y con TMDB. La nota media de MovieLens y la de IMDb tienen una correlación de 0,92. Las 9 sospechosas se revisaron a mano y estaban bien unidas. El Top 10 de Argentina se une al catálogo por título en el 62% de los casos (66% desde 2025); lo que falta ya no está en el catálogo o figura con otro título.

**Punto 3, la tabla final:** hecha con 2022 y 2021, más abajo. La lista elegida da 0,1914 de NDCG@10 en 2022, contra 0,1501 del rival (+0,0413 [+0,0371; +0,0456]), y 0,1701 contra 0,1197 en 2021. **Prueba final con 2023 (una sola vez):** la lista da 0,1889 contra 0,1408 del rival (+0,0481 [+0,0434; +0,0533]): se confirma. En el catálogo argentino le gana al rival pero queda debajo de EASE solo, porque ese año hay solo 5 estrenos candidatos.

## Hechos de partida, verificados

Script: `scripts/prototipos/00_verificar_hechos.py`.

**"Los últimos 5 a prueba" casi no separa en el tiempo.** Es la separación que usa la clase. En MovieLens 32M, la primera de las 5 calificaciones de prueba llega a menos de 1 hora de la última de entrenamiento para el **93,2%** de los usuarios, y a menos de 1 minuto para el 77,9%. El 46,5% cargó todo su historial en menos de 1 hora.

**La mayor parte del catálogo de Netflix Argentina tiene poco o ningún historial en MovieLens.**

| Calificaciones en MovieLens | Películas del catálogo | % de 4.986 |
|---|---|---|
| Ninguna | 2.470 | 49,5% |
| 1 o más | 2.516 | 50,5% |
| 50 o más | 948 | 19,0% |
| 1.000 o más | 296 | 5,9% |

De las 1.368 estrenadas desde 2024, ninguna llega a 50: MovieLens 32M termina en octubre de 2023.

## Decisión 1: el recomendador es para un usuario con historial

**Elegida por:** preferencia (17/12/2026).

**Por qué:** es donde más se puede personalizar, y MovieLens tiene miles de casos para medirlo.

**Descartadas como foco principal:**
- *Usuario nuevo:* se resuelve aparte, en la decisión 7.
- *Uno de los autores:* una sola persona no permite demostrar que funciona. Queda como caso de estudio.

**Limitación que arrastra:** los usuarios de MovieLens son cinéfilos que se anotaron para calificar. Suponer que se parecen a un usuario con historial de Netflix Argentina se declara en las limitaciones y se pone a prueba en el A/B test.

## Decisión 2: "le gustó" es una nota de 4 o más, y el modelo aprende solo de esas notas

Script: `scripts/prototipos/01_que_es_gustar.py`. Entrena con todo lo anterior a 2022 y valida con 2022, sobre 5.830 usuarios con 20 o más notas previas y las 4.000 películas más calificadas. **2023 no se usó:** queda para la prueba final.

Son dos decisiones distintas:

**a) Qué se cuenta como acierto: nota de 4 o más.** Es una definición, así que no se elige la que da el número más alto. Se eligió porque:
- la conclusión no depende de ella: con las cinco definiciones probadas, todas las variantes de EASE superan a la popularidad;
- coincide en el 85,7% de las notas con la alternativa "por encima del promedio de cada usuario";
- es la de la clase, y es más simple de explicar.

**b) Qué historial recibe el modelo: solo las notas de 4 o más.** Esto sí se midió. Modelo: EASE (ítem-ítem con regularización), cada variante con su mejor λ entre seis valores.

| Historial que recibe | NDCG@10 | Diferencia con "todo lo visto" (IC 95%) |
|---|---|---|
| Todo lo visto (como en la clase) | 0,1202 | |
| Todo, pesado por nota | 0,1404 | +0,0202 [+0,0181; +0,0224] |
| Sobre el promedio del usuario | 0,1445 | +0,0243 [+0,0211; +0,0278] |
| **Solo notas de 4 o más** | **0,1462** | **+0,0260 [+0,0228; +0,0295]** |

**Descartadas:**
- *Todo lo visto:* trata igual una película amada y una odiada.
- *Sobre el promedio del usuario:* empata con la elegida (diferencia de -0,0017, IC 95% [-0,0040; +0,0010]) y es más difícil de explicar.

**Cuidados:**
- λ se eligió con los mismos datos de 2022, así que los valores absolutos pueden ser algo optimistas.
- El 26,6% de las notas de 2022 cae en películas fuera de las 4.000 evaluadas, y esta prueba no las mide.
- Se evaluó sobre películas de MovieLens, todavía sin filtrar por el catálogo de Netflix Argentina.

**Corrección:** la popularidad usada acá (todo 2021) resultó un rival débil. Contra la de los últimos 90 días, EASE solo empata: ver la decisión 5. La elección de qué historial recibe el modelo no cambia, porque compara variantes de EASE entre sí.

## Decisión 3: solo "Automático", sin perilla ni selector

**Elegida por:** preferencia (17/12/2026), después de ver las pruebas de abajo.

El usuario ve una sola lista y no elige nada. Es el modelo sin perilla (beta 0): el que más acierta de los probados junto con "Más conocidas", y ya se adapta a lo conocidas que son las películas que le gustan a cada uno.

**Descartadas:**
- *Una perilla de equilibrio para todos (beta 0,2):* les cuesta un 18% de acierto a los usuarios de gustos menos conocidos.
- *Una perilla automática por usuario:* no mejora.
- *Un selector en la pantalla (Más conocidas, Automático, Sorprendeme):* no mejora el acierto, y MovieLens no permite probar si la gente lo usaría. Sin él, el A/B test también queda más simple: "Automático" contra "lo más popular".

> **Corrección:** en las pruebas de esta decisión, "popularidad" es la de todo 2021, un rival débil (ver la decisión 5). Las comparaciones entre variantes del modelo valen; "supera a la popularidad" vale solo contra ese rival.

### Costo de cada nivel de descubrimiento

Script: `scripts/prototipos/02_acierto_o_descubrimiento.py`. Misma validación. El puntaje de EASE se divide por popularidad^beta: más beta, recomendaciones menos obvias.

| Variante | NDCG@10 | Diferencia con popularidad (IC 95%) | Cobertura | De cada 10, entre las 100 más vistas |
|---|---|---|---|---|
| Popularidad de 2021 | 0,0927 | | 8,0% | 9,7 |
| EASE, beta 0 | 0,1462 | +0,0535 [+0,0482; +0,0589] | 39,2% | 4,3 |
| EASE, beta 0,1 | 0,1431 | +0,0504 [+0,0451; +0,0561] | 46,9% | 3,6 |
| EASE, beta 0,2 | 0,1358 | +0,0431 [+0,0377; +0,0487] | 55,5% | 2,9 |
| EASE, beta 0,3 | 0,1235 | +0,0308 [+0,0250; +0,0362] | 62,8% | 2,2 |
| EASE, beta 0,4 | 0,1041 | +0,0114 [+0,0059; +0,0166] | 69,5% | 1,5 |
| EASE, beta 0,5 | 0,0789 | -0,0138 [-0,0190; -0,0086] | 73,5% | 0,9 |

### ¿Y una perilla distinta para cada usuario?

Idea del 17/12/2026: que cada usuario sea más "acierto" o más "descubrimiento" según lo que ya le gustó. Script: `scripts/prototipos/03_perilla_por_usuario.py`, con 5.095 usuarios (5 o más gustos previos y algún acierto posible en 2022). El rasgo de cada usuario es qué tan poco conocidas son las películas que le gustaron antes de 2022.

**La intuición es correcta: el rasgo existe y se mantiene.** La correlación entre los gustos previos y los de 2022 es 0,44 (0,57 en quienes tienen 5 o más aciertos posibles).

**Pero el modelo ya se adapta solo, sin perilla (beta 0).** La correlación entre el rasgo y la novedad de lo que recomienda es 0,78.

| Grupo de usuarios (quintos) | De cada 10 recomendadas, entre las 100 más vistas | Pérdida de NDCG con beta 0,1 | Con beta 0,2 |
|---|---|---|---|
| 1, gustos más populares | 7,0 | 0% | -3% |
| 2 | 5,5 | 0% | -4% |
| 3 | 4,3 | -1% | -3% |
| 4 | 3,3 | -5% | -11% |
| 5, gustos menos conocidos | 1,9 | -7% | -18% |

**Agregar una perilla por usuario no mejora.** Cada política se compara con una perilla única que da la misma novedad media:

| Política | Diferencia de NDCG@10 (IC 95%) |
|---|---|
| Más beta cuanto menos conocidos sus gustos | +0,0001 [-0,0013; +0,0017] |
| Beta que iguala la novedad de sus gustos previos | -0,0026 [-0,0044; -0,0009] |
| Control: más beta cuanto más populares sus gustos | -0,0019 [-0,0034; -0,0005] |

Elegir la mejor perilla de cada grupo solo por acierto tampoco ayuda: -0,0010 en promedio, medido en usuarios no usados para elegirla.

**Por qué:** a quien ya recibe títulos poco conocidos, la perilla lo empuja todavía más lejos, hacia películas que no llega a calificar.

**Qué no responde esta prueba:** si a la persona le *gustaría* descubrir más. Los datos muestran lo que calificó, no lo que querría. Solo se puede saber preguntando o con un A/B test.

### Alternativa descartada: el selector

Script: `scripts/prototipos/04_selector.py`, con los mismos 5.095 usuarios y cinco grupos.

**Una fuerza igual para todos no sirve.** Con beta 0,25, "Sorprendeme" cambia 1,7 de las 10 películas a los usuarios de gustos más populares y 5,1 a los de gustos menos conocidos. Casi no se nota en quienes más margen tienen para descubrir.

**La fuerza se ajusta a cada usuario:** la menor que cambia al menos N de sus 10 películas respecto de "Automático". Acá sí hace falta personalizar la perilla.

| Posición | N | NDCG@10 | Frente a "Automático" | De cada 10, entre las 100 más vistas | Grupos que superan a la popularidad (IC 95%) |
|---|---|---|---|---|---|
| Más conocidas | 3 | 0,1441 | -1%, sin diferencia clara | 6,7 | 5 de 5 |
| **Automático** | | **0,1461** | | 4,4 | 5 de 5 |
| Sorprendeme, suave | 3 | 0,1287 | -12% | 2,3 | 5 de 5 |
| Sorprendeme, media | 4 | 0,1170 | -20% | 1,7 | 4 de 5 (el grupo 1 empata) |
| Sorprendeme, fuerte | 5 | 0,1040 | -29% | 1,2 | 4 de 5 (el grupo 1 queda por debajo) |

**El nombre "A lo seguro" sería engañoso.** Esa posición no acierta más que "Automático" (-0,0020, IC 95% [-0,0045; +0,0003]): solo muestra películas más conocidas. Nombres propuestos: **Más conocidas · Automático · Sorprendeme**.

Si más adelante se retoma, el nivel defendible para "Sorprendeme" es N = 3: es el único de los probados en el que los cinco grupos siguen superando a "lo más popular".

## Decisión 4: se entrena con el pasado y se prueba con el futuro, con la misma fecha de corte para todos

Scripts: `scripts/prototipos/05_reproducir_clase.py` y `scripts/prototipos/06_separacion.py`.

**Cómo queda:**

| Etapa | Se entrena con | Se mide con | Uso |
|---|---|---|---|
| Validación | Hasta 2021 | 2022 | Elegir modelos y ajustes, las veces que haga falta |
| Prueba final | Hasta 2022 | 2023 (enero a octubre) | Una sola vez, al final |

- **Métrica principal:** NDCG@10, con acierto = nota de 4 o más.
- **Secundarias:** precision@10, recall@10, cobertura y novedad.
- **Incertidumbre:** intervalo de 95% por bootstrap de usuarios, sobre la diferencia usuario por usuario.

### El código mide bien: reproduce la clase

Con ml-latest-small y el protocolo de la clase. El cuaderno no guarda los números de su tabla, así que se compara con lo que dice su texto:

| Chequeo | Clase | Nuestro código |
|---|---|---|
| Usuarios evaluados | 526 | 526 |
| Cobertura de la popularidad | 3% | 3,1% |
| SVD frente a popularidad | Mejor, el intervalo no incluye el 0 | +0,0156 [+0,0031; +0,0289] |
| Ítem-ítem frente a popularidad | Apenas mejor, incluye el 0 | +0,0037 [-0,0101; +0,0171] |
| Contenido | Por debajo de la popularidad, la novedad más alta | Igual |
| Híbrido frente a SVD | Mejor, no incluye el 0 | **No se reproduce:** +0,0039 [-0,0031; +0,0108] |

El contenido y el híbrido usan géneros y directores, sin elenco, porque `title.principals` de IMDb no está descargado. Es la causa probable de la diferencia en el híbrido, sin comprobar.

Las métricas rápidas de los demás prototipos (`metricas.py`) dan lo mismo que las de la clase, usuario por usuario.

### Por qué no las otras separaciones

NDCG@10 sobre MovieLens 32M. Los valores absolutos no se comparan entre columnas, porque cambia la prueba.

| Modelo | Al azar | Últimas 5 (clase) | Misma fecha (elegida) |
|---|---|---|---|
| Popularidad histórica | 0,0812 | 0,0368 | 0,0610 |
| Popularidad del último año | no se puede calcular bien | no se puede calcular bien | 0,1136 |
| Ítem-ítem (clase) | 0,1510 | 0,0583 | 0,0707 |
| SVD (clase) | 0,2311 | 0,0721 | 0,1060 |
| EASE, notas de 4 o más | 0,2703 | 0,1035 | 0,1411 |

- **El orden entre los modelos personalizados no cambia** con la separación.
- **Lo que cambia es el rival.** Sin una fecha común no existe "lo más popular ahora", y con ella el SVD de la clase queda por debajo: -0,0076 [-0,0132; -0,0021].
- **Entrenar con datos posteriores al corte infla el resultado, aunque poco:** +2,1% en EASE y +3,8% en la popularidad. Sumar la misma cantidad de datos anteriores al corte casi no cambia nada (-0,2% y +0,7%).
- En el 15,4% de los usuarios, la última nota de entrenamiento y la primera de prueba de la clase caen en el mismo segundo. El orden entre ellas es arbitrario.

### Sobre qué películas se mide: todas

**Elegida por:** preferencia (17/12/2026). El resultado principal usa las 4.000 películas más calificadas, que permiten evaluar a más usuarios. El catálogo de Netflix Argentina se informa al lado, como control: es lo único que Netflix puede recomendar de verdad.

| | Todas (4.000 más calificadas) | Solo catálogo de Netflix Argentina |
|---|---|---|
| Películas | 4.000 | 787 con 50 o más notas antes de 2022 |
| Usuarios evaluados | 5.195 | 3.184 |
| EASE frente a popularidad del último año | +0,0274 [+0,0220; +0,0330] | +0,0368 [+0,0273; +0,0460] |

El catálogo es una foto de diciembre de 2026 aplicada a 2022, así que no es lo que Netflix ofrecía en ese momento.

## Decisión 5: el rival es la popularidad de los últimos 90 días

Script: `scripts/prototipos/07_baseline.py`. Misma validación que la decisión 2.

| "Lo más popular" según | NDCG@10 | EASE menos ese rival (IC 95%) |
|---|---|---|
| Notas de 4 o más, 30 días | 0,1514 | -0,0052 [-0,0121; +0,0017] |
| **Notas de 4 o más, 90 días** | **0,1500** | **-0,0039 [-0,0116; +0,0034]** |
| Vistas, 180 días | 0,1448 | +0,0014 [-0,0058; +0,0083] |
| Vistas, 365 días (el usado hasta ahora) | 0,0927 | +0,0535 [+0,0484; +0,0585] |

**Por qué 90 días y no 30:** rinden casi igual, y con 90 hay el triple de tiempo para juntar notas. Se elige el rival más difícil entre los razonables, para que la mejora sea creíble.

**Descartadas:** la popularidad histórica (0,0594) y la del último año (0,0927). Son rivales débiles: contra ellos casi cualquier modelo parece bueno.

**EASE solo no supera a este rival en 2022: empata.** Aprende qué películas van juntas, pero no cuáles son actuales.

## Decisión 6: el modelo

### Cómo queda la lista: estrenos según el historial, y el resto personal

Idea del 17/12/2026: que a quien le gustan más películas actuales le lleguen más, y al revés, sin llegar a un extremo. Scripts: `scripts/prototipos/09_lugares_por_usuario.py` y `scripts/prototipos/10_estrenos_segun_historial.py`.

**La regla:** de los 10 lugares, los estrenos son la misma parte que en los últimos 20 gustos del usuario, con un **mínimo de 1 y un máximo de 4**. Si 3 de cada 10 eran estrenos, recibe 3. Los demás lugares son de EASE solo.

- *Estreno:* hasta 2 años de estrenada. En el historial se mira la edad de la película cuando la calificó.
- *Qué estrenos:* los primeros según EASE × popularidad^2.
- Con pocos gustos, la parte del usuario se acerca al promedio general.

**Corrección: los "actuales" del 5 + 5 no eran estrenos.** Eran películas populares ahora, y eso incluye clásicos: entre las 10 más populares de los últimos 90 días, la única estrenada en 2019-2021 es Dune; también están Matrix y Sueños de libertad. La idea funciona con estrenos de verdad. Con "populares ahora", ajustar la cantidad a cada usuario no mejora (+0,0006 [-0,0001; +0,0013]).

**El gusto por los estrenos existe y se mantiene:** la correlación entre el historial y 2022 es 0,40 (3.857 usuarios con 5 o más gustos en 2022).

| Lista | NDCG@10 en 2022 | Frente al rival (IC 95%) | NDCG@10 en 2021 | Frente al rival (IC 95%) |
|---|---|---|---|---|
| Rival | 0,1500 | | 0,1197 | |
| 5 populares ahora + 5 personales | 0,1850 | +0,0350 [+0,0316; +0,0387] | 0,1539 | +0,0342 [+0,0303; +0,0379] |
| 1 estreno para todos + 9 personales | 0,1890 | +0,0390 [+0,0346; +0,0434] | 0,1642 | +0,0445 [+0,0404; +0,0490] |
| **1 a 4 estrenos según el historial** | **0,1916** | **+0,0416 [+0,0374; +0,0460]** | **0,1691** | **+0,0494 [+0,0447; +0,0538]** |

2021 es una repetición entera: entrena hasta 2020 y valida con 2021.

**Cuánto aporta personalizar la cantidad** (diferencia de NDCG@10 de la regla, IC 95%):

| Comparada con | 2022 | 2021 |
|---|---|---|
| 5 + 5 | +0,0066 [+0,0037; +0,0099] | +0,0152 [+0,0115; +0,0189] |
| Las mismas cantidades, repartidas al azar | +0,0042 [+0,0029; +0,0056] | +0,0068 [+0,0054; +0,0083] |
| 1 estreno para todos | +0,0026 [+0,0010; +0,0042] | +0,0049 [+0,0030; +0,0067] |
| 1 estreno para todos, sin contar el estreno más popular | -0,0011 [-0,0025; +0,0003] | +0,0028 [+0,0010; +0,0046] |

**La lista se adapta más que antes:** correlación con lo conocidos que son los gustos de 0,74 (0,69 con 5 + 5), cobertura de 34,6% (31,2%) y 4,6 de cada 10 entre las 100 más vistas (5,7). Los cinco grupos quedan por encima del rival, con mejoras de entre 0,038 y 0,045. La decisión 3 se mantiene.

**Por qué esos límites:** un máximo de 3, 4 o 5 da casi lo mismo. El mínimo de 1 es una elección de producto: bajar a 0 ayuda en 2021 y empeora en 2022, donde el resultado depende de Dune.

**Lo que no está a favor:**
- Sin el estreno más popular, personalizar no le gana a "1 estreno para todos" en 2022. En 2021 sí.
- **En el catálogo de Netflix Argentina la regla supera al rival, pero no al 5 + 5:** -0,0096 [-0,0192; -0,0004] en 2022 y +0,0069 [-0,0014; +0,0149] en 2021. Ahí hay solo 15 estrenos para elegir, porque el catálogo es de 2026 y las notas terminan en 2023. Esta prueba no puede decir qué pasaría con los estrenos que Netflix tiene hoy.
- La regla se eligió mirando 2022 y 2021. Se confirma una sola vez con 2023.

**Consecuencia para la decisión 7:** los estrenos más nuevos no tienen notas en MovieLens, así que esos lugares dependen de cómo se resuelva el arranque en frío.

### Qué modelo arma la parte personal: EASE

Script: `scripts/prototipos/11_modelos.py`. Los tres reciben los mismos 50.000 usuarios, las mismas 4.000 películas y solo las notas de 4 o más. Los ajustes se eligieron en 2022 y se usaron sin cambios en 2021. En la lista, los estrenos son los mismos para los tres.

| Modelo | Ajuste elegido | Solo, 2022 | En la lista, 2022 | En la lista, 2021 | Cobertura de la lista, 2022 | Tiempo de entrenamiento |
|---|---|---|---|---|---|---|
| **EASE** | λ = 1.000 | **0,1462** | **0,1916** | **0,1691** | **34,6%** | 3 segundos |
| ALS | 256 ejes, peso de lo no visto 0,3, regularización 0,005 | 0,1434 | 0,1904 | 0,1679 | 34,0% | 7 minutos |
| SVD (el de la clase, ajustado) | 32 ejes | 0,1268 | 0,1779 | 0,1556 | 23,4% | 1 segundo, sin contar un paso previo común a todos los ajustes |

Diferencia de NDCG@10 con EASE dentro de la lista (IC 95%):

| | 2022 | 2021 | Catálogo argentino, 2022 | Catálogo argentino, 2021 |
|---|---|---|---|---|
| ALS | -0,0012 [-0,0029; +0,0004] | -0,0012 [-0,0026; +0,0004] | -0,0040 [-0,0072; -0,0008] | -0,0029 [-0,0058; -0,0002] |
| SVD | -0,0137 [-0,0156; -0,0116] | -0,0135 [-0,0154; -0,0115] | -0,0197 [-0,0246; -0,0147] | -0,0211 [-0,0252; -0,0166] |

**Elegido: EASE.** Con todas las películas, ALS empata dentro de la lista; en el catálogo argentino, EASE queda apenas arriba en los dos años. Con un acierto igual o mejor, EASE tiene un solo ajuste, entrena en segundos y no depende de un punto de partida al azar.

**Descartados:**
- *SVD:* acierta menos en todas las pruebas, también con su mejor ajuste y los mismos datos que EASE.
- *ALS:* es una alternativa válida, pero más lenta y con tres ajustes, sin ventaja en el acierto.

**Cuidados:**
- ALS es muy sensible a sus ajustes: entre las 35 combinaciones probadas fue de 0,071 a 0,143. Siguió mejorando al pasar de 128 a 256 ejes. **Con 512 ejes alcanza a EASE, pero no lo supera** (`scripts/prototipos/14_als_512.py`, 2022, mismos pesos): solo, 0,1465 (+0,0004 [-0,0017; +0,0026]); en la lista, 0,1916, igual que EASE (-0,0000 [-0,0015; +0,0016]); en el catálogo argentino, -0,0021 [-0,0054; +0,0010]. Entrenar tarda 56 minutos, contra 3 segundos de EASE. No se repitió en 2021: aunque empatara también ahí, quedaría EASE por ser más simple.
- Se entrenó con una muestra de 50.000 usuarios y un solo punto de partida de ALS.
- EASE solo empata con el rival en 2022, pero en 2021 lo supera: +0,0357 [+0,0306; +0,0413].

### ¿Y combinar EASE con ALS? No: queda EASE solo

Script: `scripts/prototipos/12_combinar.py`, con los ajustes elegidos de cada modelo (ALS de 256 ejes). Los puntajes de cada uno se llevan a la misma escala para cada usuario (media 0, desvío 1) y se promedian: (1 − peso) × EASE + peso × ALS. El peso se eligió en 2022 y se usó sin cambios en 2021.

**El peso casi no importa.** Dentro de la lista, cualquier peso entre 0,1 y 0,8 da entre 0,1919 y 0,1927, contra 0,1916 de EASE solo. El mejor fue 0,5, mitad y mitad.

Diferencia de NDCG@10 de la combinación con EASE solo, dentro de la lista (IC 95%):

| | 2022 | 2021 |
|---|---|---|
| Todas las películas | +0,0011 [+0,0002; +0,0020] | +0,0006 [-0,0003; +0,0014] |
| Catálogo argentino | +0,0012 [-0,0009; +0,0034] | +0,0003 [-0,0014; +0,0022] |
| NDCG@10 de la lista combinada (todas) | 0,1927 | 0,1697 |
| Cobertura (EASE solo) | 34,2% (34,6%) | 33,9% (34,4%) |

**Elegido: EASE solo**, que era la regla fijada antes de correr la prueba ("si la mejora no es clara en los dos años, queda EASE"). La combinación sube el NDCG@10 en 0,001, alrededor de 0,6%. Solo en 2022 queda fuera del cero, y 2022 es el año en que se eligió el peso. En 2021 y en el catálogo argentino el intervalo incluye el cero. A cambio, sumaría 10 minutos de entrenamiento, cuatro ajustes en lugar de uno y un punto de partida al azar, y bajaría un poco la cobertura.

**Descartada:** *combinar mitad y mitad.* Si en algún momento hiciera falta exprimir una milésima, es la primera opción, pero no se defiende con estos datos.

**Cuidados:**
- En 2021 apareció un aviso de división por cero al llevar los puntajes a la misma escala: algún usuario recibe el mismo puntaje en todas las películas, probablemente porque no tiene notas de 4 o más entre las 4.000. Ese usuario recibe una lista arbitraria con cualquier modelo; no cambia la conclusión.
- En Windows, ALS tardaba horas: OpenBLAS repartía cada cuenta chica entre los 24 hilos del procesador. `modelos.py` ahora resuelve ese paso con 1 hilo (17 veces más rápido, mismo resultado): EASE da 0,1916 igual que antes.

### ¿Aprender de todos los usuarios y no de 50.000? Sí, en el sistema final

Script: `scripts/prototipos/13_todos_los_usuarios.py`. Los dos EASE se arman en el mismo proceso: uno con 50.000 usuarios, como hasta ahora, y otro con todos los que tienen 20 o más notas previas (193.438 en 2022 y 187.686 en 2021). Se evalúan los mismos usuarios, con los mismos estrenos y el mismo rival. Se probaron seis valores de λ en 2022, y el mejor siguió siendo 1.000 para los dos.

| Lista final, diferencia con 50.000 usuarios (IC 95%) | 2022 | 2021 |
|---|---|---|
| Todas las películas | +0,0004 [-0,0008; +0,0016] | +0,0016 [+0,0004; +0,0027] |
| Catálogo argentino | -0,0018 [-0,0046; +0,0013] | -0,0006 [-0,0030; +0,0019] |
| Cobertura, todas (50.000) | 39,4% (34,7%) | 39,0% (34,6%) |
| EASE solo, catálogo argentino | -0,0082 [-0,0127; -0,0042] | -0,0085 [-0,0125; -0,0045] |

**Elegido: todos los usuarios.** En la lista, el acierto queda igual en 2022 y apenas mejor en 2021, y la cobertura sube unos 5 puntos en los dos años: recomienda más películas distintas sin perder acierto. Además, es lo natural en el sistema real, porque la muestra de 50.000 era solo para que los prototipos corrieran rápido. Entrenar sigue tardando segundos.

**Descartado:** *seguir con 50.000.* No acierta más en la lista y recomienda menos variedad.

**Lo que no está a favor:** EASE solo, dentro del catálogo argentino, acierta menos con todos los usuarios en los dos años (-0,008). En la lista final esa diferencia desaparece porque los estrenos ocupan los primeros lugares, pero conviene revisarla en la prueba con 2023.

**Para comparar con lo anterior, los prototipos siguen con 50.000** (`N_USUARIOS=todos` activa a todos). Con dos muestras distintas de 50.000, la lista va de 0,1916 a 0,1920: ese es el tamaño del ruido por la muestra.

### Paso anterior: mitad popular, mitad personal (reemplazado)

> Lo que acá se llama "actual" es "popular ahora", no estreno. Los intervalos cambian en el último decimal respecto de la sección de arriba, porque el bootstrap es al azar.

Script: `scripts/prototipos/08_actualidad.py`. Misma validación (5.102 usuarios en 2022), contra el rival de la decisión 5. "Adaptación" es la correlación entre lo conocidos que son los gustos previos de cada usuario y lo conocida que es su lista.

| Variante | NDCG@10 | Frente al rival (IC 95%) | Cobertura | De cada 10, entre las 100 más vistas | Adaptación |
|---|---|---|---|---|---|
| Rival: popularidad de 90 días | 0,1500 | | 7,5% | 8,9 | |
| EASE solo | 0,1462 | -0,0039 [-0,0116; +0,0034] | 39,2% | 4,3 | 0,78 |
| EASE aprendido solo con los últimos 2 años | 0,1515 | +0,0014 [-0,0057; +0,0089] | 23,5% | 5,4 | 0,70 |
| EASE × popularidad^2 (el mejor exponente probado) | 0,1747 | +0,0247 [+0,0215; +0,0279] | 9,2% | 8,4 | 0,33 |
| 7 actuales + 3 personales | 0,1829 | +0,0329 [+0,0294; +0,0366] | 28,2% | 6,7 | 0,61 |
| **5 actuales + 5 personales** | **0,1850** | **+0,0350 [+0,0313; +0,0386]** | **33,1%** | **5,7** | **0,69** |
| 3 actuales + 7 personales | 0,1856 | +0,0356 [+0,0313; +0,0397] | 36,1% | 4,9 | 0,74 |

**Elegida en ese momento: 5 + 5.** Los primeros 5 lugares salen de EASE × popularidad^2 y los otros 5, de EASE solo, sin repetir. Con 3, 4 o 5 actuales el acierto es prácticamente el mismo; 5 y 5 es lo más simple de explicar.

**Por qué funciona:** las dos listas aciertan en películas distintas. Multiplicar los puntajes obliga a cada película a ser actual y personal a la vez; repartir los lugares deja entrar las que cumplen una sola condición.

**Descartadas:**
- *Multiplicar por la popularidad:* acierta menos y casi pierde la variedad (cobertura de 9,2%).
- *Aprender solo con notas recientes:* no supera al rival.

**Revisión de la decisión 3:** se mantiene "Automático". Con 5 + 5, la lista se sigue adaptando a cada usuario (0,69 frente a 0,78 de EASE solo) y los cinco grupos quedan por encima del rival, con mejoras de entre 0,032 y 0,039.

**Control, catálogo de Netflix Argentina** (262 de las 4.000 películas, 2.454 usuarios):

| Variante | NDCG@10 | Frente al rival (IC 95%) | Cobertura |
|---|---|---|---|
| Rival | 0,2762 | | 47,7% |
| EASE solo | 0,3308 | +0,0546 [+0,0419; +0,0678] | 92,0% |
| **5 actuales + 5 personales** | **0,3403** | **+0,0641 [+0,0568; +0,0716]** | **88,2%** |

La conclusión es la misma.

**Cuidado:** el exponente y la cantidad de lugares se eligieron mirando 2022. La mejora real se confirma una sola vez con 2023.

### Sinopsis de las películas de MovieLens

Script: `scripts/03_descargar_sinopsis.py --movielens`. Al principio solo estaban las del catálogo de Netflix Argentina, y de ellas solo 262 entran entre las 4.000 películas evaluadas. Por eso se bajaron de TMDB las de la unión de las 4.000 más calificadas antes de 2021, de 2022 y de 2023: 4.081 películas. Para el corte de 2023 solo se miran notas anteriores, así que no toca la prueba final. TMDB autorizó este uso.

**Chequeo del cruce** (sirve para el punto 1). Para cada película se comparó el título y el año de TMDB con los de MovieLens (`data/raw/tmdb_sinopsis/chequeo_cruce_movielens.csv`):

| Chequeo | Resultado |
|---|---|
| Con ID de TMDB en `links.csv` | 4.080 de 4.081 |
| Con sinopsis en inglés / en español | 4.067 (99,7%) / 4.053 (99,3%) |
| Sin sinopsis | 13: el ID corresponde a una serie o miniserie (Band of Brothers, Planet Earth, Pride and Prejudice de 1995) o no existe como película |
| Mismo año / a 1 año o menos | 96,9% / 99,8% |
| Revisadas a mano por título muy distinto o más de 1 año de diferencia | 26, todas correctas: títulos alternativos (X2 por X2: X-Men United, Pirate Radio por The Boat That Rocked) o año de estreno según el país |

**Ninguna sinopsis es de otra película.** La mediana es de 44 palabras en inglés.

### ¿Suman las sinopsis a EASE? No, en las películas que ya tienen notas

Script: `scripts/prototipos/15_sinopsis.py` (necesita `requirements-sinopsis.txt`). Cada película se describe de cuatro formas: géneros de MovieLens (control, como en la clase), TF-IDF de la sinopsis en inglés, y dos embeddings calculados en esta PC, uno chico (all-MiniLM-L6-v2) y uno grande (bge-large-en-v1.5). El puntaje de contenido es el parecido promedio con las películas que le gustaron al usuario. Se mezcla con EASE igual que ALS: misma escala y peso elegido en 2022, que se repite sin cambios en 2021.

**Solo, el contenido acierta muy poco:** entre 0,007 y 0,014 de NDCG@10, contra 0,146 de EASE. Saber de qué trata una película dice mucho menos que saber a quién más le gustó.

Lista final, mezcla con el mejor peso de 2022 contra EASE solo (IC 95%):

| Forma | Peso | 2022 | 2021 | Catálogo argentino, 2022 | Catálogo argentino, 2021 |
|---|---|---|---|---|---|
| Géneros | ninguno mejora | | | | |
| TF-IDF | 0,1 | +0,0009 [+0,0003; +0,0015] | -0,0001 [-0,0007; +0,0005] | +0,0004 [-0,0012; +0,0023] | -0,0001 [-0,0015; +0,0012] |
| Embedding chico | 0,2 | +0,0006 [-0,0002; +0,0015] | -0,0006 [-0,0014; +0,0002] | -0,0010 [-0,0033; +0,0014] | -0,0011 [-0,0031; +0,0009] |
| Embedding grande | 0,2 | +0,0001 [-0,0006; +0,0010] | -0,0004 [-0,0011; +0,0003] | -0,0013 [-0,0033; +0,0010] | -0,0011 [-0,0030; +0,0008] |

**Elegido: EASE solo para la parte personal, sin sinopsis.** La única mejora fuera del cero es la de TF-IDF en 2022, el año en que se eligió el peso, y desaparece en 2021. Tampoco hay mejora en las películas poco conocidas (fuera de las 1.000 más vistas del año), ni cambia la cobertura más de un punto.

**TF-IDF contra embeddings:** para esto, empatan; ninguno suma. El embedding grande no rinde más que el chico, y tarda 5 minutos en calcularse contra 27 segundos.

**Descartadas:** *mezclar EASE con TF-IDF o con embeddings.* Agregan un modelo de lenguaje, o un vocabulario, y un ajuste más, sin una mejora que se repita.

**Lo que esta prueba no responde:** si las sinopsis sirven para películas **sin** notas. Ahí EASE no puede hacer nada y el contenido es lo único que hay. Es la decisión 7, y los embeddings quedan guardados para esa prueba (`data/raw/tmdb_sinopsis/emb_*.npy`). El temor de que los modelos de lenguaje "sepan" qué películas son famosas no se pudo ver acá, porque no suman.

### ¿Y las notas bajas como "no me gustó"? Tampoco suman

Idea del 17/12/2026, ligada al Tinder (idea 1 de `docs/ideas.md`). Script: `scripts/prototipos/18_notas_bajas.py`. En la decisión 2, tratar todas las notas como "la vio" empeoraba; acá las bajas entran como señal en contra: nota de 4 o más vale +1, de 2,5 o menos vale −alfa, y 3 y 3,5 valen 0. Se usa lo mismo para aprender y para el historial del usuario. El 17% de las notas son de 2,5 o menos, y el 94% de los usuarios evaluados tiene alguna.

| alfa (λ = 1.000) | 0 (actual) | 0,1 | 0,25 | 0,5 | 1 |
|---|---|---|---|---|---|
| NDCG@10 de la lista, 2022 | 0,1916 | 0,1915 | 0,1917 | 0,1909 | 0,1879 |

Con el mejor de 2022 (alfa 0,25), contra EASE actual (IC 95%):

| | 2022 | 2021 |
|---|---|---|
| Lista, todas las películas | +0,0001 [-0,0006; +0,0008] | -0,0002 [-0,0009; +0,0005] |
| Lista, catálogo argentino | -0,0007 [-0,0024; +0,0011] | -0,0003 [-0,0016; +0,0011] |

**Elegido: seguir sin las notas bajas.** Con un peso chico no cambia nada; con uno grande, empeora. Lo que importa es qué le gusta a cada uno: saber qué no le gusta no agrega, porque EASE ya baja las películas que no se parecen a sus gustos.

**Descartada:** *"no me gustó" con peso negativo.* Agrega un ajuste sin mejora. Lo que esta prueba no responde: si sirve cuando hay muy pocas respuestas, como en un usuario nuevo. Eso se mide en la decisión 7.

### ¿Pesan más los gustos recientes? Un poco (medido después de la prueba final)

Idea de Francisco del 18/12/2026, al probar la demo: lo que vio hace años quizás hoy no le gusta tanto. Script: `scripts/prototipos/26_peso_reciente.py`. EASE aprende igual (notas de 4 o más, λ = 1.000); solo cambia el vector de cada usuario al recomendar: cada gusto pesa 0,5 ^ (antigüedad / vida media). Con vida media de 4 años, un gusto de hace 4 años vale la mitad y uno de hace 8, un cuarto. En MovieLens la antigüedad mediana de un gusto es de 4 años, y el 40% de los usuarios evaluados tiene gustos que abarcan más de 3 años.

Diferencia contra no pesar por antigüedad (NDCG@10, IC 95%):

| Vida media | EASE solo, 2022 | EASE solo, 2021 | Lista, 2022 | Lista, 2021 | Lista, gustos de más de 3 años, 2022 |
|---|---|---|---|---|---|
| 8 años | +0,0062 [+0,0044; +0,0079] | +0,0075 [+0,0057; +0,0091] | +0,0028 [+0,0015; +0,0041] | +0,0019 [+0,0008; +0,0030] | +0,0062 [+0,0035; +0,0091] |
| 4 años | +0,0072 [+0,0048; +0,0098] | +0,0098 [+0,0073; +0,0122] | +0,0026 [+0,0009; +0,0044] | +0,0022 [+0,0007; +0,0036] | +0,0053 [+0,0011; +0,0092] |
| 2 años | +0,0064 [+0,0033; +0,0097] | +0,0103 [+0,0068; +0,0136] | +0,0004 [-0,0019; +0,0026] | +0,0007 [-0,0013; +0,0026] | -0,0000 [-0,0049; +0,0050] |
| 1 año | +0,0014 [-0,0024; +0,0049] | +0,0069 [+0,0030; +0,0108] | -0,0046 [-0,0072; -0,0021] | -0,0043 [-0,0068; -0,0019] | -0,0115 [-0,0170; -0,0056] |
| 6 meses | -0,0094 [-0,0135; -0,0050] | -0,0022 [-0,0065; +0,0024] | -0,0139 [-0,0165; -0,0108] | -0,0117 [-0,0148; -0,0088] | -0,0242 [-0,0302; -0,0184] |

Sin vida media, la lista da 0,1916 en 2022 y 0,1691 en 2021 (50.000 usuarios), y EASE solo da 0,1462 y 0,1554.

**Lo que muestra:**
- **Pesar suave lo reciente ayuda, y se repite en los dos años.** Con 4 a 8 años de vida media, EASE solo mejora entre 0,006 y 0,010, y la lista entre 0,002 y 0,003. En los usuarios con gustos repartidos en más de 3 años, la mejora de la lista se duplica.
- **En la lista suma menos que en EASE solo**, porque los lugares de estreno ya le dan lugar a lo actual.
- **Pesar fuerte empeora:** con vida media de 1 año o menos, la lista pierde, porque casi descarta todo lo de antes.
- Cuidado: en MovieLens la fecha es la de la nota, y mucha gente carga notas viejas de una vez. En Netflix la fecha es la de cuando la vio, así que el efecto podría ser mayor, pero no se puede medir con estos datos.
- Se midió después de usar 2023, así que la prueba final no cubre este cambio.

**Decidido (18/12/2026): solo en la demo, apagado al empezar.** El sistema validado queda igual, porque la prueba final con 2023 no cubre este cambio y no se puede volver a correr. La demo tiene un control "Vida media de tus gustos" (apagada, 8, 4, 2 o 1 año) para mostrar el efecto en vivo. Con el historial de ejemplo y 4 años, *Rápido y furioso* (2001) sale de la lista y cambian 4 de las 10; los gustos de 2015 y 2016 de la saga pasan a pesar entre 0,14 y 0,17. Lo respondido en el Tinder cuenta como de hoy.

**Descartada:** *adoptarlo en el sistema con 4 años.* Suma +0,002 a +0,003 en la lista, pero el número de la prueba final dejaría de corresponder al sistema presentado. Queda como primera mejora para medir en el A/B test o en una próxima validación.

- Nada en esta decisión: la parte personal es EASE solo, entrenado con todos los usuarios.

## Decisión 7: arranque en frío

Son dos problemas distintos: **películas nuevas**, que nadie calificó, y **usuarios nuevos**, que no calificaron nada.

### Películas nuevas: los estrenos sin notas

Script: `scripts/prototipos/17_frio_titulos.py`. Los estrenos de la prueba (44 en 2022, 60 en 2021) se tratan como nuevos: se borran sus notas del entrenamiento, también del historial de cada usuario, salvo las de sus primeros D días en MovieLens. Así una película que arranca con mucho público junta más notas que una que no. La lista es la de siempre; cambia cómo se eligen los estrenos.

NDCG@10 de la lista:

| Cómo se eligen los estrenos | 2022 | 2021 |
|---|---|---|
| Con todas sus notas (la lista actual, referencia) | 0,1916 | 0,1691 |
| **Sin notas:** no mostrar estrenos, todo EASE | **0,1401** | **0,1492** |
| Sin notas: al azar | 0,1102 | 0,1126 |
| Sin notas: parecido por géneros | 0,1432 | 0,1195 |
| Sin notas: parecido por géneros, 1 estreno para todos | 0,1442 | 0,1236 |
| Sin notas: parecido por TF-IDF de la sinopsis | 0,1322 | 0,1246 |
| Sin notas: parecido por embedding chico | 0,1228 | 0,1140 |
| Sin notas: parecido por embedding grande | 0,1608 | 0,1125 |
| 7 días de notas: la regla (EASE × popularidad²) | 0,1379 | 0,1215 |
| 7 días: TF-IDF × popularidad² | 0,1604 | 0,1229 |
| 30 días de notas: la regla | 0,1385 | 0,1298 |
| 30 días: solo popularidad | 0,1249 | 0,1302 |

**Lo que muestra:**
- **El contenido elige mejor que el azar** (por ejemplo, géneros: +0,033 [+0,029; +0,037] en 2022 y +0,007 [+0,005; +0,009] en 2021), **pero no alcanza para que valga la pena ocupar el lugar.** En 2021, cualquier forma de elegir estrenos sin notas acierta menos que no mostrarlos y dejar ese lugar a EASE. La única que gana con claridad en 2022, el embedding grande, empata con el azar en 2021: depende de pocas películas.
- **Ni siquiera un mes de notas alcanza.** La ventaja de los lugares de estreno (0,19 contra 0,14) viene de saber cuáles son populares **ahora**, en los 90 días antes del corte. Una película nueva no tiene esa señal en MovieLens.
- **Consecuencia:** para un estreno real, la señal de "popular ahora" tiene que venir de afuera de MovieLens. Los candidatos son el Top 10 semanal de Netflix Argentina, que ya está descargado, o las vistas de la propia plataforma. Esta prueba no puede medirlos, porque MovieLens no tiene esos datos.

### Usuarios nuevos: la pantalla tipo Tinder (idea 1)

Script: `scripts/prototipos/19_tinder.py`. Los usuarios evaluados se tratan como nuevos, y EASE se entrena sin ellos. Por eso la referencia con el historial completo da 0,171 (2022) y 0,162 (2021), y no 0,1916. Sus notas reales deciden qué responderían: nota de 4 o más es "me gustó", de 2,5 o menos es "no me gustó", y sin nota es "no la vi". Con menos de 20 gustos, sus estrenos son los más populares, porque la regla de EASE × popularidad² necesita historial.

**Escenario 1, usuario totalmente nuevo (las tarjetas salen del catálogo).** Mostrar entre 5 y 40 tarjetas no personaliza lo suficiente. Comparada con un rival que también sabe qué películas dijo haber visto, la lista queda por debajo o empata en 2022 (con 20 populares: −0,003 [−0,005; −0,000]) y apenas arriba en 2021 (+0,010 [+0,006; +0,012]). Las tarjetas sirven sobre todo para saber qué películas famosas ya vio, y eso también le sirve al rival. **Lo que sí le gana al rival es la lista sin tarjetas:** popularidad más los lugares de estreno, +0,010 [+0,008; +0,012] en 2022 y +0,028 [+0,025; +0,031] en 2021.

**Escenario 2, tiene historial de visionado pero ninguna nota (la idea 1 tal cual).**

| | 2022 | 2021 |
|---|---|---|
| Solo el historial de visionado, todo vale como "le gustó" | 0,1579 | 0,1490 |
| Frente al rival | +0,008 [+0,002; +0,013] | +0,029 [+0,025; +0,034] |
| El historial completo de notas (techo) | 0,1712 | 0,1617 |

Las tarjetas corrigen ese historial: "me gustó" se mantiene y "no me gustó" o una nota de 3 lo sacan de los gustos. Diferencia con no mostrar tarjetas (IC 95%):

| Tarjetas | 2022 | 2021 |
|---|---|---|
| 20 al azar | +0,0015 [+0,0001; +0,0028] | +0,0015 [+0,0006; +0,0025] |
| 40 al azar | +0,0036 [+0,0020; +0,0056] | +0,0024 [+0,0010; +0,0036] |
| 40 informativas | +0,0031 [+0,0013; +0,0049] | +0,0038 [+0,0024; +0,0052] |
| 40 más recientes | +0,0022 [+0,0001; +0,0042] | +0,0026 [+0,0009; +0,0043] |
| 40 más populares | +0,0018 [+0,0002; +0,0034] | +0,0028 [+0,0015; +0,0042] |
| 100 al azar | +0,0069 [+0,0047; +0,0090] | +0,0063 [+0,0046; +0,0080] |
| Todas (el techo) | +0,0134 | +0,0127 |

**Lo que muestra:**
- **El historial de visionado solo ya le gana al rival**, y queda a 0,013 de tener todas las notas.
- **El Tinder suma poco y de a poco:** con 40 tarjetas recupera entre un cuarto y un tercio de esa distancia, y con 100, la mitad. El orden casi no importa; las más populares rinden un poco menos, porque casi siempre son "me gustó" y no corrigen nada.
- **"No me gustó" con peso negativo no cambia nada** (100 al azar: 0,1650 con peso 0,25 contra 0,1648 sin peso). Lo que sirve es sacar la película de los gustos.
- El tiempo de respuesta no se puede probar: MovieLens no lo tiene.

**Cuidado:** los usuarios de MovieLens calificaron unas 400 películas cada uno; un usuario de Netflix tiene bastante menos historial de películas. Con historiales cortos, cada tarjeta corrige una parte mayor, así que la ganancia del Tinder podría ser algo mayor que acá.

### Tinder de 5 tarjetas elegidas a propósito (versión refinada de la idea 1)

Script: `scripts/prototipos/22_tinder_5.py` (unos 7 minutos por año). Idea del 17/12/2026: pocas tarjetas, pero elegidas, con cuatro respuestas. Se simulan con las notas reales anteriores al corte: "me encanta" es 4,5 o 5, "me gusta" es 4, "no me gusta" es 3,5 o menos, y "no la vi / no me acuerdo" es sin nota. "No me gusta" saca la película de los gustos. EASE se entrena sin los usuarios evaluados, igual que antes.

**Con historial y sin notas.** Se parte de todo lo visto como "le gustó" y se pregunta por películas que vio. "Me encanta" vale el doble que "me gusta": se eligió en 2022 y en 2021 también es mejor. Diferencia con no mostrar tarjetas (IC 95%):

| Tarjetas | 2022 | 2021 | "No me gusta" encontrados, de 5 |
|---|---|---|---|
| 5 al azar | +0,0006 [−0,0005; +0,0017] | +0,0004 [−0,0004; +0,0012] | 2,2 |
| 5 más dudosas (a mucha gente no le gustaron) | +0,0002 [−0,0007; +0,0010] | +0,0000 [−0,0006; +0,0006] | 3,8 |
| 5 que más sostienen su lista | +0,0034 [+0,0021; +0,0048] | +0,0037 [+0,0024; +0,0049] | 1,8 |
| 5 más útiles (sostienen la lista × probabilidad de que no le guste) | +0,0035 [+0,0023; +0,0048] | +0,0041 [+0,0028; +0,0053] | 2,2 |
| **5 más útiles, de a una** (se recalcula la lista después de cada respuesta) | **+0,0038 [+0,0024; +0,0052]** | **+0,0048 [+0,0037; +0,0060]** | 2,2 |
| 10 al azar | +0,0020 [+0,0005; +0,0035] | +0,0026 [+0,0015; +0,0038] | |
| 10 más útiles, de a una | +0,0047 [+0,0031; +0,0065] | +0,0061 [+0,0045; +0,0076] | |
| Todas respondidas (techo) | +0,0156 | +0,0150 | |

- **5 elegidas recuperan entre un cuarto y un tercio del techo**, lo mismo que costaba 40 tarjetas al azar en la prueba anterior. Contra 5 al azar: +0,0031 [+0,0018; +0,0048] en 2022 y +0,0045 [+0,0031; +0,0058] en 2021.
- **Lo que importa es que la película pese en la lista, no que sea dudosa.** Las más dudosas encuentran casi 4 "no me gusta" de 5 y no mejoran nada: son películas que no cambian lo que se le recomienda.
- **"Me encanta" aporta.** Parte de la ganancia viene de confirmar con fuerza lo que sostiene la lista, no solo de encontrar lo que no le gustó. Con "me encanta" igual a "me gusta", las 5 de a una dan menos: +0,0027 [+0,0017; +0,0039] y +0,0037 [+0,0027; +0,0047].
- Pasar de 5 a 10 tarjetas suma poco: +0,001.
- La cuenta es instantánea con EASE: alcanza con las 10 filas de la lista actual.

**Usuario nuevo, sin historial.** La lista parte de lo popular y las respuestas la reordenan: 2 estrenos (los más populares) y 8 lugares ordenados por log(popularidad) + γ × EASE(respuestas). Para no elegir con los mismos usuarios con que se mide, se dividieron en dos mitades: con una se eligen γ, el peso de "me encanta" y las tarjetas, y con la otra (2.551 usuarios en 2022, 2.742 en 2021) se mide.

| Lista | 2022 | 2021 |
|---|---|---|
| Rival, sin preguntar nada | 0,0947 | 0,0377 |
| Sin tarjetas: popularidad y 2 estrenos | 0,1035 | 0,0657 |
| 5 más vistas | 0,1097 | 0,0728 |
| 5 informativas (de `19_tinder.py`) | 0,1052 | 0,0704 |
| **5 fijas elegidas por los datos** | **0,1123** | **0,0761** |
| 5 adaptativas (árbol, como las 20 preguntas) | 0,1108 | 0,0752 |

- **Las 5 fijas son casi las mismas en los dos años:** *Inception*, *The Dark Knight*, *The Matrix*, *Fight Club* e *Interstellar* (2022) o *Shawshank Redemption* (2021). En promedio la persona vio 3,7 y le gustan 3.
- **Ayudan, y más que las más vistas:** contra no mostrar tarjetas, +0,0087 [+0,0076; +0,0099] y +0,0104 [+0,0091; +0,0117]; contra las 5 más vistas, +0,0025 [+0,0013; +0,0038] y +0,0033 [+0,0026; +0,0040].
- **Pero lo que más aportan es saber qué famosas ya vio**, para no recomendárselas. Un rival que también preguntara ganaría casi lo mismo: la ventaja sobre él es +0,0017 [−0,0000; +0,0034] en 2022 y +0,0124 [+0,0089; +0,0158] en 2021. Con 5 respuestas, los gustos reordenan poco: en la mitad de elegir, γ entre 0,3 y 3 cambia el NDCG en 0,002.
- **El árbol adaptativo no le gana a las fijas** (queda abajo en los dos años). Después de 3 respuestas, cada rama tiene menos de 60 usuarios y aprende ruido. Las fijas son más simples y rinden igual o más.
- Frente al rival real, que no pregunta nada: +0,0175 [+0,0151; +0,0200] y +0,0384 [+0,0344; +0,0416]. Esa ventaja mezcla los estrenos, saber qué vio y los gustos.

**Cuidados:**
- En la primera corrida, la cantidad de estrenos del usuario nuevo dependía de sus respuestas, y la búsqueda encontró un atajo: elegía películas de 1995 que casi nadie vio, para que nadie dijera "me gusta" a una película vieja y no bajaran los estrenos. Se corrigió dándole 2 estrenos a todo usuario nuevo: que le guste una película vieja no dice nada de su gusto por los estrenos.
- Un usuario nuevo de Netflix vio menos cine que uno de MovieLens: va a responder "no la vi" más seguido, y las tarjetas le van a servir menos.
- Se supone que la persona responde lo mismo que la nota que puso en su momento, y que "me encanta" y "me gusta" equivalen a 4,5–5 y 4.

### Decidido: el Tinder entra con 5 tarjetas que se pueden saltear (18/12/2026)

- **Quien tiene historial** ve 5 películas que ya vio: las más útiles, elegidas de a una (sostienen su lista × probabilidad de que no le guste). La lista se recalcula después de cada respuesta.
- **El usuario nuevo** ve las mismas 5 fijas, elegidas con usuarios del pasado. Su lista es la popularidad reordenada por las respuestas, con 2 estrenos.
- **Respuestas:** me encanta (vale 2), me gusta (vale 1), no me gusta (sale de los gustos) y no la vi / no me acuerdo. En el producto, "no la vi" y "no me acuerdo" se guardan por separado, aunque MovieLens no permita distinguirlos.
- **Se pueden saltear:** quien no responde recibe la lista sin tarjetas, que ya le gana al rival.
- **Evidencia:** con historial, +0,0038 y +0,0048 de NDCG@10 (2022 y 2021); usuario nuevo, +0,0087 y +0,0104 contra no mostrar tarjetas.
- **Descartado:** solo para usuarios nuevos (pierde +0,004 a +0,005 en quienes tienen historial), sin tarjetas (pierde todo lo anterior), 10 tarjetas (+0,001 más por el doble de preguntas) y el árbol adaptativo (no les gana a las fijas y es más difícil de explicar).
- **Para el A/B test (decisión 8):** cuánta gente saltea o abandona la pantalla es un guardrail; acá no se puede medir.

### Decidido: los estrenos sin ninguna señal esperan (18/12/2026)

Un estreno entra en los lugares de estreno de la lista recién cuando tiene una señal de "popular ahora": aparece en el Top 10 semanal de Netflix Argentina, junta vistas en la plataforma o recibe notas. Hasta entonces, ese lugar es de EASE.

- **Evidencia:** sin esa señal, ninguna forma de elegir estrenos le gana con claridad a dejarle el lugar a EASE en los dos años. Con géneros, 1 estreno para todos: +0,004 en 2022 y −0,026 en 2021, contra no mostrar estrenos.
- **Descartado:** un lugar fijo para estrenos sin señal, elegido por parecido (le resta acierto en 2021), y una fila aparte de "Nuevos" fuera de la lista de 10 (ocupa otra parte de la pantalla y no se puede evaluar con estos datos).
- **Lo que se pierde:** el recomendador no ayuda a que se descubra un estreno chico. Los que ya arrancan populares se ven antes. Va en las limitaciones (decisión 8).
- **Cuidado:** en el sistema real, la señal del Top 10 reemplaza a la popularidad de 90 días de MovieLens en la regla EASE × popularidad². Esa equivalencia no se puede probar con estos datos.

## Tabla final de la validación (punto 3)

Script: `scripts/prototipos/24_tabla_final.py` (40 segundos por año, con `N_USUARIOS=todos`). Es la configuración final: EASE aprende de todos los usuarios con historial. Columnas como en la clase:
- **precision@10:** de las 10 recomendadas, cuántas le gustaron;
- **recall@10:** de las que le gustaron ese año, qué parte estaba en la lista;
- **NDCG@10:** la métrica principal, que además premia que los aciertos estén arriba;
- **cobertura:** qué parte de las películas candidatas aparece en alguna lista;
- **novedad:** −log2 de la parte de los usuarios que vio cada película recomendada. Más alta quiere decir menos obvia: 2,85 son películas que vio el 14% de los usuarios, y 3,53, el 9%.

**Todas las películas (las 4.000 más calificadas), 2022.** 5.102 usuarios evaluados; EASE aprende de 193.438.

| | Precision@10 | Recall@10 | NDCG@10 [IC 95%] | Diferencia con el rival [IC 95%] | Cobertura | Novedad |
|---|---|---|---|---|---|---|
| Popularidad histórica (la de la clase) | 0,0452 | 0,0377 | 0,0594 [0,0560; 0,0632] | −0,0906 [−0,0969; −0,0847] | 7,6% | 1,61 |
| **Popularidad de los últimos 90 días (rival)** | 0,0848 | 0,1182 | 0,1501 [0,1441; 0,1565] | — | 6,8% | 2,85 |
| SVD de la clase, 32 ejes | 0,0910 | 0,0846 | 0,1189 [0,1139; 0,1238] | −0,0312 [−0,0378; −0,0241] | 23,2% | 2,82 |
| EASE solo | 0,1082 | 0,1090 | 0,1454 [0,1401; 0,1510] | −0,0047 [−0,0117; +0,0029] | 42,6% | 3,15 |
| **Lista elegida: estrenos según el historial + EASE** | **0,1223** | **0,1557** | **0,1914 [0,1856; 0,1977]** | **+0,0413 [+0,0371; +0,0456]** | 39,3% | 3,53 |

**Todas las películas, 2021** (la repetición: nada se eligió mirando este año). 5.483 usuarios evaluados; EASE aprende de 187.686.

| | Precision@10 | Recall@10 | NDCG@10 [IC 95%] | Diferencia con el rival [IC 95%] | Cobertura | Novedad |
|---|---|---|---|---|---|---|
| Popularidad histórica (la de la clase) | 0,0471 | 0,0357 | 0,0610 [0,0574; 0,0644] | −0,0588 [−0,0629; −0,0547] | 7,8% | 1,60 |
| **Popularidad de los últimos 90 días (rival)** | 0,0865 | 0,0896 | 0,1197 [0,1143; 0,1248] | — | 6,8% | 2,68 |
| SVD de la clase, 32 ejes | 0,0986 | 0,0826 | 0,1276 [0,1220; 0,1324] | +0,0078 [+0,0025; +0,0128] | 23,4% | 2,79 |
| EASE solo | 0,1175 | 0,1066 | 0,1550 [0,1496; 0,1607] | +0,0353 [+0,0299; +0,0409] | 42,0% | 3,13 |
| **Lista elegida: estrenos según el historial + EASE** | **0,1273** | **0,1303** | **0,1701 [0,1643; 0,1757]** | **+0,0504 [+0,0461; +0,0549]** | 39,0% | 3,44 |

**Control: solo el catálogo de Netflix Argentina** (262 películas candidatas en 2022 y 256 en 2021; 2.454 y 2.986 usuarios). Con tan pocas candidatas, los valores absolutos son más altos y no se comparan con las tablas de arriba.

| | NDCG@10, 2022 | Diferencia con el rival | NDCG@10, 2021 | Diferencia con el rival | Cobertura, 2022 |
|---|---|---|---|---|---|
| **Popularidad de los últimos 90 días (rival)** | 0,2765 | — | 0,2918 | — | 26,7% |
| SVD de la clase, 32 ejes | 0,2813 | +0,0048 [−0,0070; +0,0166] | 0,2717 | −0,0201 [−0,0319; −0,0097] | 60,7% |
| EASE solo | 0,3235 | +0,0470 [+0,0349; +0,0600] | 0,3168 | +0,0250 [+0,0125; +0,0379] | 87,8% |
| **Lista elegida** | **0,3275** | **+0,0510 [+0,0401; +0,0631]** | **0,3500** | **+0,0581 [+0,0485; +0,0680]** | 86,6% |

**Lo que muestra:**
- **La lista elegida le gana al rival en las cuatro comparaciones**, siempre con el intervalo lejos del cero: +28% de NDCG@10 en 2022 y +42% en 2021, con todas las películas. Mejora también la precision y el recall.
- **Acierta más y recomienda menos obvio:** la novedad sube de 2,85 a 3,53 y la cobertura de 7% a 39%. Lo popular repite las mismas 270 películas para todos; la lista usa unas 1.570 distintas.
- **EASE solo empata con el rival en 2022.** La mejora viene de juntar los dos: EASE sabe qué va con los gustos de cada uno, y los lugares de estreno saben qué es actual.
- **El SVD de la clase queda por debajo del rival en 2022** y apenas arriba en 2021. Contra la popularidad histórica de la clase cualquier modelo parece bueno (0,0594); por eso se eligió un rival más difícil (decisión 5).
- **Punto 2 de la consigna:** la mejora sobre el modelo de la clase es clara. Dentro de la lista, cambiar SVD por EASE suma 0,014 en los dos años (decisión 6); contra el SVD solo, la lista suma 0,07 en 2022 y 0,04 en 2021.
- La prueba con 2023, una sola vez y con este mismo script, está en la sección siguiente.

## Prueba final con 2023 (una sola vez, 18/12/2026)

El mismo script, con `ANIO=2023`, `PRUEBA_FINAL=1` y `N_USUARIOS=todos`; la salida quedó en `docs/resultados/prueba_final_2023.txt`. Se entrena con todo lo anterior a 2023 (EASE aprende de 197.415 usuarios) y se mide con las notas de enero a octubre de 2023 de 4.567 usuarios. Todo quedó como se eligió con 2022: no se cambió nada antes ni después de verla.

**Todas las películas (las 4.000 más calificadas), 2023:**

| | Precision@10 | Recall@10 | NDCG@10 [IC 95%] | Diferencia con el rival [IC 95%] | Cobertura | Novedad |
|---|---|---|---|---|---|---|
| Popularidad histórica (la de la clase) | 0,0442 | 0,0406 | 0,0599 [0,0564; 0,0640] | −0,0809 [−0,0870; −0,0748] | 8,3% | 1,62 |
| **Popularidad de los últimos 90 días (rival)** | 0,0840 | 0,1235 | 0,1408 [0,1349; 0,1466] | — | 7,3% | 3,24 |
| SVD de la clase, 32 ejes | 0,0916 | 0,0964 | 0,1281 [0,1227; 0,1334] | −0,0127 [−0,0196; −0,0053] | 23,4% | 2,82 |
| EASE solo | 0,1093 | 0,1225 | 0,1563 [0,1500; 0,1625] | +0,0155 [+0,0086; +0,0234] | 42,3% | 3,17 |
| **Lista elegida: estrenos según el historial + EASE** | **0,1212** | **0,1648** | **0,1889 [0,1821; 0,1955]** | **+0,0481 [+0,0434; +0,0533]** | 39,0% | 3,66 |

**Frente a la validación:**

| NDCG@10 | 2021 | 2022 (donde se eligió) | 2023 (prueba final) |
|---|---|---|---|
| Rival | 0,1197 | 0,1501 | 0,1408 |
| Lista elegida | 0,1701 | 0,1914 | 0,1889 |
| Diferencia | +0,050 [+0,046; +0,055] | +0,041 [+0,037; +0,046] | **+0,048 [+0,043; +0,053]** |

**Control: solo el catálogo de Netflix Argentina, 2023** (267 películas candidatas, 2.137 usuarios):

| | NDCG@10 | Diferencia con el rival [IC 95%] | Cobertura |
|---|---|---|---|
| **Popularidad de los últimos 90 días (rival)** | 0,2515 | — | 25,8% |
| SVD de la clase, 32 ejes | 0,2865 | +0,0350 [+0,0223; +0,0481] | 55,8% |
| EASE solo | 0,3280 | +0,0766 [+0,0632; +0,0890] | 85,0% |
| **Lista elegida** | **0,2848** | **+0,0333 [+0,0204; +0,0467]** | 98,5% |

**Lo que muestra:**
- **Se confirma el resultado principal:** con todas las películas, la lista le gana al rival por +0,048 [+0,043; +0,053] (+34%), entre los dos años de validación. Su NDCG@10 casi no baja respecto de 2022 (0,1914 a 0,1889): lo elegido mirando 2022 no quedó acomodado a ese año.
- **También se confirma que acierta más y recomienda menos obvio:** precision 0,121 contra 0,084, recall 0,165 contra 0,124, cobertura 39% contra 7% y novedad 3,66 contra 3,24.
- **Lo que no se confirma: en el catálogo argentino, los lugares de estreno restan.** La lista le gana al rival (+0,033), pero EASE solo acierta más (0,3280 contra 0,2848). En 2021 y 2022 pasaba lo contrario (0,3500 contra 0,3168, y 0,3275 contra 0,3235).
- **La causa probable se ve sin mirar las notas de 2023:** en el catálogo argentino hay solo 5 estrenos candidatos en 2023 (*The Gentlemen*, *The Trial of the Chicago 7*, *Don't Look Up*, *Bo Burnham: Inside* y *Nobody*), contra 15 en 2021 y en 2022. Con 1 a 4 lugares y 5 candidatos, casi todos reciben los mismos estrenos, les vayan o no. Entre todas las películas también bajan (24 estrenos candidatos, contra 60 y 44), pero alcanzan. Era el riesgo anotado en la decisión 6.
- **No se cambia nada:** 2023 se usa una sola vez, y ajustar ahora haría que deje de ser una prueba limpia. Queda como mejora para probar con datos nuevos: no dar más lugares de estreno que estrenos candidatos con señal suficiente. En Netflix el problema debería ser menor, porque el Top 10 trae estrenos nuevos todas las semanas, pero no está medido.

## Decisión 8: A/B test y limitaciones

El A/B test compara dos grupos de usuarios elegidos al azar: uno ve nuestra lista ("Automático", con el Tinder de 5 tarjetas) y el otro, lo más popular. Cubre el punto 5 de la consigna; las limitaciones, el 6.

### Métrica principal: películas recomendadas que termina de ver y no marca "no me gusta" (18/12/2026)

Por usuario: cuántas películas de la fila terminó de ver y no marcó con "no me gusta". Es lo más parecido a "le gustó" (nota de 4 o más), que es lo que mide el NDCG@10 sin conexión.

- **Descartadas como principal:** las horas totales de películas (mucho ruido: hacen falta muchos más usuarios o semanas para ver el mismo efecto), los clics en la fila (premian un póster llamativo, no que la película haya gustado) y la retención (tarda meses en moverse).
- **Lo que no ve:** si la gente solo cambia de dónde elige (ve lo mismo, pero desde nuestra fila). Para eso, las horas totales van como guardrail.

### Tamaño y duración

Script: `scripts/prototipos/23_ab_tamano.py` (20 segundos por año). MovieLens no tiene reproducciones, así que la métrica se aproxima con las notas de los primeros D días después del corte: una película de la lista que el usuario calificó con 4 o más en esos días es un éxito. Se cuenta por usuario, entre los que calificaron algo en esos días. De ahí salen la media y el ruido de cada brazo, y los usuarios por brazo para detectar una mejora con 95% de confianza y 80% de potencia: n = (1,96 + 0,84)² × (varianza de un brazo + varianza del otro) / mejora².

**Lo que se ve sin conexión, en 28 días:** nuestra lista da 0,39 éxitos por usuario y el rival 0,27 en 2022 (+47%, +0,125 [+0,102; +0,150]); en 2021, 0,39 contra 0,25 (+60%). Con ese efecto bastarían 700 usuarios por brazo. Pero lo que se ve sin conexión suele ser más que lo que pasa en el producto, así que el test se diseña para una mejora bastante menor.

Usuarios por brazo según la mejora a detectar (más éxitos que el rival):

| Duración | 2022: +5% / +10% / +25% | 2021: +5% / +10% / +25% |
|---|---|---|
| 7 días | 98 mil / 25 mil / 3,9 mil | 141 mil / 35 mil / 5,6 mil |
| 14 días | 79 mil / 20 mil / 3,2 mil | 101 mil / 25 mil / 4,0 mil |
| **28 días** | **58 mil / 14 mil / 2,3 mil** | **80 mil / 20 mil / 3,2 mil** |

- **Más días, menos usuarios:** en 28 días cada usuario ve más películas, y la diferencia crece más que el ruido. Además, 4 semanas completas cubren el ciclo semanal (fines de semana) y permiten ver semana por semana si el efecto se desinfla cuando pasa la novedad.
- **Contar "nota de 3 o más" en lugar de "4 o más"** cambia poco: en 28 días, 44 mil / 11 mil / 1,8 mil (2022). La conclusión no depende del umbral.
- **CUPED con la actividad previa no ayuda acá:** la actividad de los 28 días anteriores casi no se relaciona con los éxitos (correlación entre 0,04 y 0,12), porque los usuarios de MovieLens califican en rachas. En Netflix, el consumo previo de cada usuario probablemente sí se relacione; vale la pena intentarlo en el test real.
- **Los usuarios no son el límite, el tiempo sí.** Netflix no publica cuántas cuentas tiene en Argentina; las estimaciones de prensa rondan 4,5 a 5 millones. Detectar +10% en 28 días pide 20 mil usuarios por brazo, menos del 1% de las cuentas.

**Cuidado:** un usuario de Netflix ve menos películas que uno de MovieLens. Con menos éxitos por usuario, hacen falta más usuarios: con un tercio de los éxitos, alrededor del triple. Por eso conviene un margen, y revisar el tamaño después de la primera semana con el ruido real, sin mirar todavía qué brazo va ganando.

**Decidido (18/12/2026): 28 días, para detectar +10% de éxitos sobre el rival.** Son 20 mil usuarios por grupo (el mayor de los dos años) y, con el margen por ver menos películas que en MovieLens, 60 mil por grupo. El tamaño se revisa al terminar la primera semana con el ruido real, sin mirar qué grupo va ganando. El análisis se hace una sola vez, al día 28: mirar antes y frenar cuando "ya da" aumenta los falsos positivos.

- **Descartado:** +5% (80 mil por grupo, 240 mil con margen, y más gente con la versión que pierda) y +25% (3 mil por grupo, pero si la mejora real fuera de 10% o 15%, probablemente no se vería).

### Guardrails: lo que no puede empeorar

Se acordaron al elegir la métrica principal. Se comparan entre los dos grupos; si alguno empeora con claridad, no se lanza aunque la métrica principal mejore.

- **Horas totales vistas por usuario** (películas y series): que nuestra fila no le saque minutos al resto de la plataforma.
- **Cancelaciones en los 28 días.**
- **Usuarios que cierran la app sin ver nada.** Así se mide la molestia del Tinder: el grupo de control no tiene Tinder, y por eso no se puede comparar directamente cuánta gente lo saltea. Cuánta gente lo saltea o lo abandona se sigue igual, como dato del producto.
- **"No me gusta" sobre las películas recomendadas que empezó a ver:** que la lista no muestre más películas que molestan, aunque se terminen más.

**Regla de decisión:** se lanza si la métrica principal mejora con claridad (el intervalo del efecto no incluye el cero) y ningún guardrail empeora con claridad.

### Grupos: dos, y se sortea por cuenta (18/12/2026)

- **Grupo A (control):** lo más popular de los últimos 90 días, la fila de siempre.
- **Grupo B (prueba):** nuestra lista, con el Tinder de 5 tarjetas que se pueden saltear.
- **Se sortea por cuenta, no por perfil:** los perfiles de una cuenta comparten el televisor, y las cancelaciones son por cuenta. Los tamaños de arriba se leen como cuentas. Una cuenta con varios perfiles ve más películas, así que, si algo, alcanzarían menos.
- **Descartado:** un tercer grupo con la lista sin Tinder. Lo que aporta el Tinder a quien tiene historial es chico (+2,4% y +3,2% sin conexión), y verlo pediría entre 580 y 730 mil cuentas por grupo con margen, cerca del 40% de las cuentas de Argentina. También dos tests seguidos (el segundo, igual de grande).
- **Lo que se pierde:** si el grupo B gana, no se sabe cuánto aportó el Tinder. Queda para un test posterior, si hace falta.

### Limitaciones (punto 6)

**De los datos**
- **Los usuarios de MovieLens no son los de Netflix Argentina.** Son cinéfilos que se anotaron para calificar, unas 400 películas cada uno. El A/B test es lo que pone a prueba esta suposición (decisión 1).
- **"Le gustó" es una nota de 4 o más, no una reproducción.** Además, solo se ven las notas de las películas que cada uno eligió ver y calificar: lo que nunca vio no dice si le habría gustado.
- **La mitad del catálogo de Netflix Argentina no tiene notas en MovieLens** (49,5%), y MovieLens termina en octubre de 2023: ninguna de las 1.368 películas estrenadas desde 2024 llega a 50 notas. El modelo trabaja con las 4.000 películas más calificadas.
- **Solo películas.** MovieLens casi no tiene series, y en Netflix las series son una parte grande de lo que se ve.
- **El cruce tiene pocos errores, pero no cero** (`docs/03_cruce.md`). Hay 36 pares de `movieId` con el mismo código de TMDB; dos tocan a las 4.000 del modelo y se pierden 497 notas de sus copias. 13 de las 4.081 películas de las sinopsis no existen como película en TMDB (son series o miniseries).
- **El Top 10 se une al catálogo solo por título:** se une el 62%. Los homónimos se filtran con la fecha, pero cuando un título coincide con varias películas el desempate puede fallar, y algunas figuran con otro título (*Dr. Seuss' The Grinch* es *The Grinch*). En el sistema real hace falta una lista corta de equivalencias.

**De la evaluación**
- **Los ajustes se eligieron mirando 2022** (λ de EASE, la cantidad de estrenos, el exponente de popularidad, el peso de "me encanta"). Por eso los números de 2022 pueden ser algo optimistas. Se repitieron en 2021, y la confirmación final es una sola vez con 2023.
- **En el catálogo argentino la evidencia es más débil.** Hay solo 15 estrenos para elegir, porque el catálogo es de 2026 y las notas terminan en 2023. Ahí la regla de estrenos no le gana a "5 populares + 5 personales" en 2022 (−0,0096), y EASE solo, aprendiendo de todos los usuarios, acierta 0,008 menos.
- **Los prototipos usan 50.000 usuarios;** el sistema final, todos. Se comprobó que da el mismo acierto y 5 puntos más de cobertura.
- **En la prueba con 2023, dentro del catálogo argentino, los lugares de estreno restaron:** la lista quedó debajo de EASE solo (0,2848 contra 0,3280), con solo 5 estrenos candidatos ese año. Con todas las películas la mejora se confirmó. La regla de estrenos depende de que haya suficientes estrenos para elegir.

**Del arranque en frío**
- **Los estrenos chicos no reciben ayuda.** Un estreno espera a tener señal de popularidad, y el orden usa popularidad al cuadrado: lo que ya es popular se ve más y se vuelve más popular.
- **Que el Top 10 de Argentina reemplace a la popularidad de 90 días de MovieLens es una suposición** que no se pudo probar.
- **El Tinder se simuló con notas viejas:** se supone que la persona respondería igual. "No la vi" y "no me acuerdo" no se distinguen, "me encanta" y "me gusta" se aproximan con 4,5–5 y 4, y el tiempo de respuesta no se puede medir. Un usuario de Netflix vio menos cine y va a responder "no la vi" más seguido.

**Del A/B test**
- **El tamaño se calculó con una aproximación:** las notas de los primeros días en lugar de "terminó de verla". El margen de tres veces es una suposición; por eso se revisa después de la primera semana.
- **La cantidad de cuentas de Netflix en Argentina es una estimación de prensa** (4,5 a 5 millones), no un dato oficial.
- **28 días no muestran el largo plazo:** si el efecto dura meses, o si cambia cuánta gente cancela a lo largo del año.
- **Con dos grupos no se separa el aporte de la lista y el del Tinder.**

**Del caso personal**
- **Los datos de Netflix de uno de los autores son una sola persona.** Sirven para mostrar ejemplos, no para demostrar que el sistema funciona.

