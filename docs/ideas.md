# Ideas para el recomendador

Lista de ideas, en el orden en que aparecieron. Que una idea esté acá no significa que esté decidida.

| # | Idea | Fecha | Estado |
|---|---|---|---|
| 1 | [Tinder de películas ya vistas](#1-tinder-de-películas-ya-vistas) | 17/12/2026 | Probada en la decisión 7 de `02_diseno.md`, también con 5 tarjetas |
| 2 | [Variedad según el usuario](#2-variedad-según-el-usuario) | 17/12/2026 | Anotada |

## 1. Tinder de películas ya vistas

**La idea.** Una pantalla estilo Tinder que muestra, de a una, películas que el usuario ya vio en Netflix y le pide calificarlas:

- Me gustó
- No me gustó
- No me acuerdo

Además mide cuánto tarda el usuario en responder y lo guarda como un dato más.

### Notas (agregadas por Claude, a revisar)

**Para qué serviría.** La gente suele calificar por su cuenta sobre todo lo que le gustó, y con solo calificaciones positivas es difícil aprender qué no le gusta a alguien. Esta pantalla juntaría los "no me gustó" que faltan.

**De dónde salen las películas.** Del historial de visionado que cada usuario puede descargar de Netflix. Ese archivo mezcla películas con episodios de series, así que primero hay que separarlos.

**Cuidados con el tiempo de respuesta.**

- Es ambiguo: tardar puede ser duda, pero también distracción o leer el título. Conviene tratarlo como una hipótesis a probar, no como certeza.
- Cada persona tiene su ritmo: comparar contra el tiempo típico del mismo usuario, no en segundos absolutos.
- Empezar a contar cuando el póster terminó de cargar, y descartar tiempos muy largos.
- MovieLens no trae este dato, así que no sirve para entrenar el modelo general. Sí podría ajustar cuánto pesa cada respuesta en el perfil del usuario.

**"No me acuerdo" no es "no me gustó".** Guardarlo aparte, como sin opinión o señal débil.

**Preguntas abiertas.**

- ¿Es parte del trabajo final o un extra para la demo?
- ¿Solo películas, o también series? MovieLens casi no tiene series.
- ¿En qué orden se muestran: al azar, las más recientes o las que más información aportan?

### Versión refinada (17/12/2026)

**La idea.** Solo 5 tarjetas, elegidas a propósito, con cuatro respuestas: me encanta, me gusta, no me gusta y no la vi / no me acuerdo.

- **Usuario con historial:** las 5 películas que vio que más pesan en lo que el recomendador le va a mostrar.
- **Usuario nuevo:** las 5 películas más decisivas para conocer a alguien.

**Notas (agregadas por Claude, a revisar).**

*Con historial.* Se puede calcular para cada usuario y en el momento. Para cada película vista se mira cuánto sostiene su lista actual y se multiplica por la probabilidad de que no le haya gustado (la tasa general de notas bajas de esa película). Se pregunta por las que más dan. En el ejemplo de tres usuarios de MovieLens, en dos de ellos 4 de las 5 elegidas así resultaron no gustarle (contra 1 de 5 al azar). Al usuario 4012, por ejemplo, le preguntaría por *Matrix Reloaded* (le puso 3): es la que hace que le recomiende *Matrix Revolutions*. Al tercer usuario le gustaron las 5: las tarjetas confirman, no corrigen. El techo medido es +0,013 de NDCG@10 (corregir todo el historial); 5 tarjetas al azar dan +0,0011.

*Usuario nuevo.* Las 5 se eligen con usuarios del pasado, buscando la combinación que mejor predice qué les va a gustar después. Hay dos versiones:
- las mismas 5 para todos, que es más simple;
- adaptativa, como el juego de las 20 preguntas: la segunda tarjeta depende de lo que respondió en la primera. Con 4 respuestas y 5 tarjetas hay 1.024 caminos posibles, así que cada camino tiene menos usuarios para aprender.

"No la vi" también informa: no haber visto *Star Wars* dice algo de la persona. Con tan pocas respuestas, la lista tendría que partir de la popularidad y reordenarla según las respuestas. En la prueba del 17/12, armarla solo con las respuestas no le ganó a la popularidad.

*Lo que MovieLens no permite medir:* distinguir "no la vi" de "no me acuerdo" (las dos son "sin nota"), ni el tiempo de respuesta. "Me encanta" se aproximaría con notas de 4,5 y 5, "me gusta" con 4, y "no me gusta" con 3,5 o menos. Esa equivalencia es una suposición.

**Resultado (18/12/2026, `22_tinder_5.py`, detalle en la decisión 7 de `02_diseno.md`).** Con historial, 5 tarjetas elegidas suman +0,004 y +0,005 de NDCG@10 (2022 y 2021), lo mismo que 40 al azar; 5 al azar no se distinguen de cero. Para el usuario nuevo, 5 fijas elegidas por los datos suman +0,009 y +0,010 y les ganan a las 5 más vistas; sobre todo sirven para saber qué famosas ya vio. El árbol adaptativo no les gana a las fijas.

## 2. Variedad según el usuario

**La idea.** Adaptar qué tan variadas son las recomendaciones a lo variado que es cada usuario:

- A quien mira películas muy parecidas entre sí (por ejemplo, todas las de Marvel), recomendarle películas muy parecidas.
- A quien mira mucha variedad, recomendarle más variedad.

### Notas (agregadas por Claude, a revisar)

**No es lo mismo que acierto o descubrimiento.** Aquello mide qué tan *conocidas* son las películas; esto, qué tan *parecidas entre sí*. Alguien que solo ve cine iraní ve películas poco conocidas, pero nada variadas.

**Cómo funcionaría.**

1. Medir la variedad de cada usuario: el parecido promedio entre las películas que le gustaron, según género, director y sinopsis.
2. El modelo base propone unas 100 candidatas.
3. Reordenarlas para que la lista tenga una variedad similar a la del usuario (*re-ranking*, sección 8 de la clase). Técnicas conocidas: MMR y recomendaciones calibradas.

**Contras y cómo contrarrestarlas.**

| Contra | Cómo contrarrestarla |
|---|---|
| **El modelo base quizás ya lo hace solo**, como pasó con la perilla de descubrimiento | Medir primero si la variedad de lo que recomienda ya sigue a la del usuario. Si la sigue, no agregar nada e informarlo como hallazgo |
| **Burbuja de filtro:** al fan de Marvel le llega solo Marvel | Reservar 1 o 2 lugares de cada 10 para algo distinto pero cercano a sus gustos, y medir cuánto acierto cuesta |
| **Quedarse sin películas parecidas** en el catálogo de Netflix Argentina | Exigir un parecido mínimo y, si no alcanzan, completar con las siguientes del modelo base |
| **Historiales cortos:** con pocas películas, la variedad se mide mal | Acercar la medida al promedio general cuando hay pocas películas, y darle más peso propio a medida que se suman |
| **Confundir variedad con azar** | Cubrir los gustos que el usuario ya mostró, en proporción a su historial, sin sumar géneros que nunca vio |
| **Que ver poco variado no sea un gusto**, sino falta de opciones o una etapa | Dar más peso a lo reciente y dejar que el usuario lo corrija con un control en la pantalla |
| **El parecido depende de cómo se describe cada película:** solo con géneros es muy grueso | Comparar géneros solos contra géneros, director y sinopsis, y revisar casos a mano |

**Cómo se probaría.** Contra tres alternativas: el modelo base, la misma variedad para todos y la variedad repartida al azar entre usuarios. Solo sirve si supera a las tres.

**Cuándo.** Después de elegir el modelo base, porque se aplica encima de él.

**Preguntas abiertas.**

- ¿Cuántos lugares reservar para salir de la burbuja?
- Si funciona, ¿es el "modelo propio" que pide la consigna?
