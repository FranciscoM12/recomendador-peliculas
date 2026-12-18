"""El recomendador por dentro: demo para mostrar qué hace el sistema con un historial de Netflix.

No es la app: es el mismo sistema que se eligió en docs/02_diseno.md, abierto paso a paso.
Corre solo en esta computadora; los archivos se leen acá y no se suben a ningún lado.

  .venv\\Scripts\\python -m streamlit run demo/app.py      (abre en http://localhost:8501)
"""
import base64
import re
import sys
from html import escape
from pathlib import Path

import numpy as np
import pandas as pd
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent))
import motor  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
DATOS = ROOT / "data" / "demo"
PERSONAL = ROOT / "data" / "raw" / "netflix_personal"
EJEMPLO = (PERSONAL / "NetflixViewingHistory.csv", PERSONAL / "calificaciones.csv")
LAMBDAS = [200, 500, 1000, 2000, 5000, 10000]
N_TARJETAS, PREVIA, N_EST_NUEVO = 5, 5, 2

st.set_page_config(page_title="El recomendador por dentro", layout="wide")


def num(x, d=4):
    """Número con coma decimal y punto de miles."""
    return f"{x:,.{d}f}".replace(",", "_").replace(".", ",").replace("_", ".")


def miles(n):
    return f"{int(n):,}".replace(",", ".")


def numl(x, d=4):
    """num() para LaTeX: la coma va entre llaves para que no deje un espacio."""
    return num(x, d).replace(",", "{,}")


# ---------------------------------------------------------------- datos (se cargan una vez)
@st.cache_resource
def modelo():
    return motor.cargar_modelo(DATOS)


@st.cache_resource(max_entries=3)
def matriz(lam):
    return motor.ease(modelo().G, lam)


@st.cache_resource
def indice():
    m = modelo()
    return motor.construir_indice(m.nombres, m.items)


@st.cache_resource
def titulo_ml():
    n = modelo().nombres
    return n[n["origen"] == "movielens"].drop_duplicates("movieId").set_index("movieId")["titulo"]


@st.cache_data
def leer(hist_bytes, calif_bytes):
    """Lee los dos archivos. Devuelve historial reconocido, calificaciones reconocidas y los errores."""
    m, ind, errores = modelo(), indice(), []
    rec = pd.DataFrame(columns=["titulo", "fecha", "estado", "movieId", "idx", "opciones", "como"])
    calif = pd.DataFrame(columns=["titulo", "fecha", "calificacion", "estado", "movieId", "idx"])
    if hist_bytes:
        try:
            rec = motor.reconocer(motor.leer_historial(hist_bytes), ind, m.items)
        except Exception as e:          # cualquier archivo raro se informa en la página, sin romperla
            errores.append(f"No pude leer el historial: {e}")
    if calif_bytes:
        try:
            calif = motor.leer_calificaciones(calif_bytes, ind, m.items, motor.series_del_historial(rec))
        except Exception as e:
            errores.append(f"No pude leer las calificaciones: {e}")
    return rec, calif, errores


if not (DATOS / "meta.json").exists():
    st.error("Faltan los datos de la demo. Corré una vez `scripts/05_descargar_titulos_es.py` y "
             "`scripts/06_preparar_demo.py`.")
    st.stop()
m = modelo()
estado = st.session_state
estado.setdefault("respuestas", {})
estado.setdefault("ejemplo", False)


def nombre(i):
    return str(m.titulo[i])


# ---------------------------------------------------------------- pósters (scripts/07_descargar_posters.py)
POSTERS = DATOS / "posters"
PREFERENCIA = ["es-MX", "alt-AR", "alt-MX", "alt-latam", "es-ES", "alt-ES", "original"]


@st.cache_resource
def titulos_es():
    """Un título para mostrar por película: el de Latinoamérica si hay, si no el original de TMDB."""
    n = m.nombres[m.nombres["origen"].isin(PREFERENCIA)]
    n = n.assign(orden=n["origen"].map(PREFERENCIA.index)).sort_values("orden", kind="stable")
    return n.drop_duplicates("movieId").set_index("movieId")["titulo"].to_dict()


def titulo_lindo(i):
    t = titulos_es().get(int(m.items[i]))
    if t:
        return t
    t = re.sub(r"\s*\(\d{4}[^()]*\)\s*$", "", nombre(i))          # "Matrix, The (1999)" -> "The Matrix"
    return re.sub(r"^(.*), (The|A|An|La|El|Le|Les|Il|Der|Die|Das)$", r"\2 \1", t)


@st.cache_data(max_entries=200)
def poster_b64(movie_id):
    p = POSTERS / f"{movie_id}.jpg"
    return base64.b64encode(p.read_bytes()).decode() if p.exists() else None


def _poster(i, clase):
    b = poster_b64(int(m.items[i]))
    if b:
        return f'<img class="{clase}" src="data:image/jpeg;base64,{b}" alt="{escape(titulo_lindo(i))}">'
    return f'<div class="{clase} rp-falta">{escape(titulo_lindo(i))}</div>'


def _anio(i):
    return "" if np.isnan(m.anio[i]) else str(int(m.anio[i]))


CSS = """<style>
.rp-sala{background:#14213D;border-radius:14px;padding:22px 22px 8px;color:#F5F1E8;
  font-family:Bahnschrift,'DIN Alternate','Arial Narrow',sans-serif}
.rp-grilla{display:grid;grid-template-columns:repeat(5,1fr);gap:26px 18px}
.rp-num.rp-diez{font-size:66px;letter-spacing:-7px;left:-40px}
.rp-peli{position:relative;padding-left:30px}
.rp-cuadro{position:relative}
.rp-num{position:absolute;left:-34px;bottom:-4px;font-size:92px;font-weight:700;line-height:.8;color:#14213D;
  -webkit-text-stroke:2px #F5F1E8;z-index:0;letter-spacing:-4px}
.rp-img{position:relative;z-index:1;width:100%;aspect-ratio:2/3;object-fit:cover;border-radius:8px;display:block;
  box-shadow:0 10px 24px rgba(0,0,0,.45)}
.rp-falta{display:flex;align-items:center;justify-content:center;text-align:center;padding:12px;font-size:18px;
  background:linear-gradient(160deg,#2B3F6B,#0E1830)}
.rp-fuente{position:absolute;z-index:2;top:8px;left:8px;font-size:12px;font-weight:700;padding:3px 9px;
  border-radius:20px;color:#14213D}
.rp-estreno{background:#F2B134}.rp-ease{background:#2EC4B6}.rp-pop{background:#C9CED8}
.rp-tit{font-size:17px;font-weight:600;line-height:1.15;margin:10px 0 2px}
.rp-meta{font-size:13px;color:#AEB7C9}
.rp-porque{font-size:13px;color:#2EC4B6;margin-top:4px;line-height:1.25}
.rp-ar{color:#F2B134}
.rp-rival{display:grid;grid-template-columns:repeat(10,1fr);gap:10px;margin-top:6px}
.rp-rival figure{margin:0;font-family:Bahnschrift,'Arial Narrow',sans-serif;font-size:12px;line-height:1.15;opacity:.75}
.rp-rival .rp-img{filter:grayscale(1);box-shadow:none;border-radius:5px}
.rp-rival .rp-falta{font-size:11px;color:#F5F1E8}
.rp-rival figcaption{margin-top:4px}
.rp-comun .rp-img{filter:none}
@media (max-width:900px){.rp-rival,.rp-grilla{grid-template-columns:repeat(3,1fr)}}
</style>"""


def lista_visual(l, x=None, B=None):
    """La lista como pósters: puesto, fuente, título, año y qué películas tuyas la empujaron."""
    fuentes = {"estreno": ("rp-estreno", "Estreno"), "EASE": ("rp-ease", "Para vos"),
               "popular + EASE": ("rp-ease", "Para vos"), "popularidad": ("rp-pop", "Popular")}
    tarjetas = []
    for pos, (i, fuente) in enumerate(l[["idx", "fuente"]].itertuples(index=False), 1):
        clase, etiqueta = fuentes.get(fuente, ("rp-pop", fuente))
        porque = ""
        if x is not None:
            e = motor.explicar(m, B, x, i)
            top = [titulo_lindo(j) for j in e.loc[e["aporte"] > 0, "idx"].head(2)]
            if top:
                porque = f'<div class="rp-porque">Porque viste {escape(" y ".join(top))}</div>'
        ar = ' · <span class="rp-ar">en Netflix AR</span>' if m.en_ar[i] else ""
        tarjetas.append(f'<div class="rp-peli"><div class="rp-cuadro"><span class="rp-num{' rp-diez' if pos >= 10 else ''}">{pos}</span>{_poster(i, "rp-img")}'
                        f'<span class="rp-fuente {clase}">{etiqueta}</span></div>'
                        f'<div class="rp-tit">{escape(titulo_lindo(i))}</div>'
                        f'<div class="rp-meta">{_anio(i)}{ar}</div>{porque}</div>')
    st.html(CSS + f'<div class="rp-sala"><div class="rp-grilla">{"".join(tarjetas)}</div><br></div>')


def rival_visual(r, nuestra):
    """El rival en chico y en gris; en color las que también están en nuestra lista."""
    figuras = "".join(f'<figure class="{"rp-comun" if i in nuestra else ""}">{_poster(i, "rp-img")}'
                      f'<figcaption>{pos}. {escape(titulo_lindo(i))}</figcaption></figure>'
                      for pos, i in enumerate(r, 1))
    st.html(CSS + f'<div class="rp-rival">{figuras}</div>')


def poster_tarjeta(i):
    p = POSTERS / f"{int(m.items[i])}.jpg"
    if p.exists():
        st.image(str(p), width="stretch")


def tabla_lista(l, x=None, B=None):
    """La lista con su fuente, su puntaje y qué películas tuyas la empujaron."""
    filas = []
    for pos, (i, fuente, puntaje) in enumerate(l[["idx", "fuente", "puntaje"]].itertuples(index=False), 1):
        fila = {"#": pos, "Película": nombre(i), "Fuente": fuente, "Puntaje": num(puntaje),
                "Popularidad (90 días)": int(m.p90[i] - 1), "En Netflix AR hoy": "sí" if m.en_ar[i] else "no"}
        if x is not None:
            e = motor.explicar(m, B, x, i)
            fila["Porque te gustó (aporte)"] = " · ".join(
                f"{m.titulo[j]} ({num(a, 3)})" for j, a in e[e["aporte"] > 0].head(3).itertuples(index=False))
        filas.append(fila)
    return pd.DataFrame(filas)


def tabla_rival(r):
    return pd.DataFrame({"#": np.arange(1, len(r) + 1), "Película": [nombre(i) for i in r],
                         "Popularidad (90 días)": (m.p90[r] - 1).astype(int)})


def responder(i, respuesta, lista_actual):
    estado["respuestas"][int(i)] = respuesta
    estado["previa"] = list(lista_actual)


def cambio_de_lista(lista_actual):
    """Después de una respuesta: qué entró y qué salió de la lista."""
    previa = estado.pop("previa", None)
    if previa is not None:
        entro = [nombre(i) for i in lista_actual if i not in previa]
        salio = [nombre(i) for i in previa if i not in lista_actual]
        movidas = sorted(((previa.index(i), lista_actual.index(i), nombre(i)) for i in lista_actual if i in previa),
                         key=lambda t: -abs(t[1] - t[0]))
        movidas = [f"{n} {'bajó' if b > a else 'subió'} del {a + 1}.º al {b + 1}.º" for a, b, n in movidas[:3] if a != b]
        estado["cambio"] = (f"Con tu última respuesta entraron {len(entro)} y salieron {len(salio)}."
                            + (f" Entró: {', '.join(entro)}." if entro else "")
                            + (f" Salió: {', '.join(salio)}." if salio else "")
                            + (f" Lo que más se movió: {'; '.join(movidas)}." if movidas else ""))
    if estado.get("cambio"):
        st.info(estado["cambio"])


def tarjeta(i, lista_actual, clave):
    """Una tarjeta del Tinder con sus cuatro botones."""
    with st.container(border=True):
        izq, der = st.columns([1, 4], vertical_alignment="center")
        with izq:
            poster_tarjeta(i)
        der.markdown(f"### {titulo_lindo(i)}")
        der.caption(f"{_anio(i)} · {m.generos[i]} · {miles(m.vistas[i])} notas en MovieLens")
        columnas = der.columns(4)
        for col, (r, etiqueta) in zip(columnas, motor.RESPUESTAS.items()):
            col.button(etiqueta, key=f"{clave}_{i}_{r}", on_click=responder, args=(i, r, lista_actual), width="stretch")


def debajo_del_capo(B, gustadas, numero):
    st.header(f"{numero}. Debajo del capó")
    st.markdown(f"EASE aprendió de **{miles(m.n_usuarios)} usuarios** de MovieLens y de las **{miles(len(m.items))} películas** "
                f"con más notas, con datos hasta el **{pd.Timestamp(m.fecha_fin):%d/%m/%Y}**. Solo usa las notas de 4 o más.")
    st.latex(r"P = (X^\top X + \lambda I)^{-1} \qquad B_{ij} = -\frac{P_{ij}}{P_{jj}},\; B_{jj} = 0 "
             r"\qquad \text{puntaje}_j = \sum_i x_i \, B_{ij}")
    st.caption("X tiene una fila por usuario y una columna por película (1 si le puso 4 o más). "
               "B[i, j] dice cuánto sube la película j que te guste la i. λ más grande = recomendaciones más prudentes y populares.")
    opciones = list(dict.fromkeys(list(gustadas) + list(np.argsort(-m.vistas)[:300])))
    i = st.selectbox("Películas que más sube que te guste…", opciones, format_func=nombre, key="parecidas")
    p = motor.parecidas(m, B, int(i), k=10)
    st.dataframe(pd.DataFrame({"Película": [nombre(j) for j in p["idx"]], "B[i, j]": [num(w) for w in p["peso"]]}),
                 hide_index=True, width="stretch")


# ---------------------------------------------------------------- barra lateral
st.sidebar.title("El recomendador por dentro")
modo = st.sidebar.radio("Modo", ["Con mi historial", "Usuario nuevo"])
hist_file = calif_file = None
if modo == "Con mi historial":
    hist_file = st.sidebar.file_uploader("Historial de Netflix (NetflixViewingHistory.csv)", type="csv")
    calif_file = st.sidebar.file_uploader("Calificaciones (calificaciones.csv o Ratings.csv de Netflix)", type="csv")
    if hist_file is not None or calif_file is not None:
        estado["ejemplo"] = False            # un archivo subido reemplaza al ejemplo en los dos
    if estado["ejemplo"]:
        st.sidebar.info("Usando los archivos de ejemplo.")
        st.sidebar.button("Quitar los archivos de ejemplo", on_click=lambda: estado.update(ejemplo=False))
    elif hist_file is None and calif_file is None and all(p.exists() for p in EJEMPLO):
        st.sidebar.button("Usar los archivos de ejemplo", on_click=lambda: estado.update(ejemplo=True))
st.sidebar.header("Parámetros")
lam = st.sidebar.select_slider("λ de EASE", LAMBDAS, value=1000, help="Elegido: 1.000. Más grande = más prudente.")
peso_encanta = st.sidebar.slider("Peso de \"me encanta\"", 1.0, 3.0, 2.0, 0.5)
if modo == "Con mi historial":
    peso_visto = st.sidebar.slider("Peso de lo visto sin calificar", 0.0, 1.0, 1.0, 0.1)
    exp_pop = st.sidebar.slider("Exponente de popularidad (estrenos)", 0.0, 4.0, 2.0, 0.5)
    lo, hi = st.sidebar.slider("Lugares de estreno (mínimo y máximo)", 0, 10, (1, 4))
    vida = st.sidebar.select_slider(
        "Vida media de tus gustos (años)", ["apagada", 8, 4, 2, 1], value="apagada",
        help="Cuánto pierde una película con los años desde que la viste: con 4, lo de hace 4 años vale la mitad y "
             "lo de hace 8, un cuarto. Apagada = el sistema validado. Se probó después de la prueba final: en "
             "MovieLens, 4 a 8 años mejora un poco la lista (+0,002 a +0,003 en 2022 y 2021) y 1 año o menos empeora.")
else:
    gamma = st.sidebar.slider("γ: cuánto pesan tus respuestas", 0.0, 10.0, 3.0, 0.5)
    vida = "apagada"
vida_media = None if vida == "apagada" else float(vida)
ventana = st.sidebar.slider("Ventana de estreno (años)", 1, 5, 3)
solo_ar = st.sidebar.checkbox("Solo lo que hay hoy en Netflix Argentina")
st.sidebar.caption("Los valores iniciales son los elegidos en docs/02_diseno.md.")

# Las respuestas del Tinder valen para un modo y unos archivos: si cambian, se empieza de nuevo.
origen_datos = (modo, estado["ejemplo"], getattr(hist_file, "file_id", None), getattr(calif_file, "file_id", None))
if estado.get("origen_datos") != origen_datos:
    estado["origen_datos"], estado["respuestas"], estado["cambio"] = origen_datos, {}, ""
# "Con tu última respuesta…" habla de la lista de ese momento: si se mueve un parámetro, deja de valer.
parametros = (lam, peso_encanta, ventana, solo_ar, vida, *((peso_visto, exp_pop, lo, hi) if modo == "Con mi historial" else (gamma,)))
if estado.get("parametros") != parametros:
    estado["parametros"], estado["cambio"] = parametros, ""

B = matriz(lam)
st.title("El recomendador por dentro")
st.caption("No es la app de Netflix: es el recomendador abierto, para ver qué hace con un historial. "
           f"Modelo: EASE con λ = {miles(lam)} sobre MovieLens; rival: lo más popular de los últimos 90 días.")
fin = pd.Timestamp(m.fecha_fin)
respuestas = estado["respuestas"]

# ================================================================ usuario nuevo
if modo == "Usuario nuevo":
    st.header("1. Tinder de 5 tarjetas fijas")
    st.markdown("Alguien sin historial responde 5 tarjetas. Son las mismas para todos: se eligieron con usuarios de 2022, "
                "de a una, la que más mejoraba la lista (`22_tinder_5.py`). \"No la vi\" no cambia nada.")
    lista = motor.lista_nuevo(m, B, respuestas, gamma=gamma, peso_encanta=peso_encanta, n_est=N_EST_NUEVO,
                              ventana=ventana, solo_ar=solo_ar)
    pendientes = [i for i in m.fijas if i not in respuestas]
    if pendientes:
        st.caption(f"Tarjeta {len(respuestas) + 1} de {N_TARJETAS}")
        tarjeta(pendientes[0], lista["idx"].tolist(), "nuevo")
    else:
        st.success("Listo: respondió las 5.")
    if respuestas:
        st.dataframe(pd.DataFrame({"Tarjeta": [nombre(i) for i in respuestas],
                                   "Respuesta": [motor.RESPUESTAS[r] for r in respuestas.values()]}), hide_index=True)
        if st.button("Empezar de nuevo"):
            estado["respuestas"], estado["cambio"] = {}, ""
            st.rerun()
    cambio_de_lista(lista["idx"].tolist())

    st.header("2. La lista")
    st.markdown(f"**{N_EST_NUEVO} estrenos**, los más populares, y el resto ordenado por "
                f"**log(popularidad) + γ × EASE(respuestas)**, con γ = {num(gamma, 1)}. Sin respuestas, es la popularidad.")
    conocidas = np.zeros(len(m.items), bool)
    conocidas[[i for i, r in respuestas.items() if r != "no_la_vi"]] = True
    r = motor.rival(m, conocidas, solo_ar)
    lista_visual(lista)
    st.subheader("Rival: lo más popular")
    rival_visual(r, set(lista["idx"]))
    with st.expander("Ver los números"):
        c1, c2 = st.columns([3, 2])
        c1.dataframe(tabla_lista(lista), hide_index=True, width="stretch")
        c2.dataframe(tabla_rival(r), hide_index=True, width="stretch")
    debajo_del_capo(B, [i for i, r in respuestas.items() if r in ("me_encanta", "me_gusta")], 3)
    st.stop()

# ================================================================ con historial
fuente_hist, fuente_calif = motor.archivos_a_usar(
    hist_file.getvalue() if hist_file else None, calif_file.getvalue() if calif_file else None,
    tuple(p.read_bytes() for p in EJEMPLO) if estado["ejemplo"] else None)
rec, calif, errores = leer(fuente_hist, fuente_calif)
for e in errores:
    st.error(e)
if not fuente_hist and not fuente_calif:
    st.info("Subí tu historial y tus calificaciones en la barra de la izquierda (o usá los archivos de ejemplo). "
            "Mientras tanto, abajo se ve la lista de alguien sin gustos: popularidad y estrenos.")

# ---- 1. Lectura
st.header("1. Lectura del historial")
vistas = motor.peliculas_vistas(rec)
cuenta = rec["estado"].value_counts()
c = st.columns(5)
c[0].metric("Líneas del historial", miles(len(rec)))
c[1].metric("Episodios de series", miles(cuenta.get("episodio", 0)))
c[2].metric("Películas reconocidas", miles(len(vistas)))
c[3].metric("Fuera del modelo", miles(rec.loc[rec["estado"] == "fuera del modelo", "movieId"].nunique()))
c[4].metric("Sin reconocer", miles(rec.loc[rec["estado"] == "no reconocida", "titulo"].nunique()))
st.caption("Reconocida = el título (en castellano de TMDB, de cualquier país de habla hispana, o en inglés de "
           "MovieLens) lleva a una de las 4.000 películas del modelo. Fuera del modelo = existe en MovieLens pero tiene "
           "pocas notas. Dudosa = el título lleva a varias. Gana la que está hoy en Netflix Argentina con ese título "
           "latinoamericano; si no hay, la que lo tiene como título de México en TMDB (el que suele usar Netflix), "
           "después como alternativo de Argentina o México, del resto de Latinoamérica, el original y por último de "
           "España.")
st.caption("Netflix Argentina escribe algunos títulos distinto que TMDB. Si no está tal cual, se prueba, en orden: "
           "plural, número romano o abreviatura (\"Sueños de fuga\" = \"Sueño de fuga\"); un artículo de más o de menos, "
           "nunca uno por otro; las mismas palabras en otro orden; el número de saga que Netflix no escribe (\"Piratas del "
           "Caribe 4: …\"), si es una sola película; y lo que va antes de \":\". Las reglas sueltas piden 3 palabras o más "
           "y el mismo número de secuela.")
if len(rec):
    ver = st.multiselect("Mostrar", ["reconocida", "dudosa", "fuera del modelo", "no reconocida", "episodio"],
                         default=["reconocida", "dudosa", "fuera del modelo", "no reconocida"])
    r = rec[rec["estado"].isin(ver)].drop_duplicates("titulo")
    st.dataframe(pd.DataFrame({"Título en Netflix": r["titulo"], "Visto": r["fecha"].dt.strftime("%d/%m/%Y"),
                               "Estado": r["estado"], "Cómo": r["como"],
                               "Película en MovieLens": r["movieId"].map(lambda x: titulo_ml().get(x, "") if pd.notna(x) else "")}),
                 hide_index=True, width="stretch", height=250)
if len(calif):
    st.markdown(f"**Calificaciones:** {len(calif)} de películas (las de series no cuentan: se descartan por la "
                f"columna tipo o porque el nombre es el de una serie de tu historial); "
                f"{int((calif['idx'] >= 0).sum())} son de películas del modelo.")

# ---- 2. Gustos
extra = motor.respuestas_a_calificaciones(respuestas, vistas)
todas = pd.concat([d for d in (calif[calif["idx"] >= 0][["idx", "fecha", "calificacion"]], extra) if len(d)] or
                  [pd.DataFrame(columns=["idx", "fecha", "calificacion"])], ignore_index=True)
g = motor.gustos(vistas, todas, peso_encanta, peso_visto)
hasta = pd.to_datetime(rec["fecha"]).max() if len(rec) else None
hasta = None if hasta is None or pd.isna(hasta) else hasta
respondidas = {i for i, r in respuestas.items() if r != "no_la_vi"}        # opinión de hoy: no envejece
g = motor.pesar_por_antiguedad(g, vida_media, hasta, respondidas)
x = motor.vector(g, len(m.items))
conocidas = np.zeros(len(m.items), bool)
conocidas[g["idx"].to_numpy(int)] = True
st.header("2. Tus gustos")
st.markdown(f"Cada película tuya recibe un peso: **me encanta = {num(peso_encanta, 1)}**, **me gusta = 1**, "
            f"**no me gusta = 0** y **vista sin calificar = {num(peso_visto, 1)}**. Si la calificaste, manda la calificación. "
            f"Esos pesos forman el vector **x** de {miles(len(m.items))} números que recibe EASE.")
if vida_media:
    desde = f"lo último que viste ({hasta:%d/%m/%Y})" if hasta is not None else "lo último que viste"
    st.markdown(f"**Vida media de {num(vida_media, 0)} años:** cada peso se multiplica por "
                f"0,5 ^ (años desde que la viste / {num(vida_media, 0)}), contando desde {desde}. Lo de hace "
                f"{num(vida_media, 0)} años vale la mitad y lo de hace {num(2 * vida_media, 0)}, un cuarto. Lo que "
                "respondiste en el Tinder cuenta como de hoy.")
if len(g):
    resumen = g["origen"].value_counts()
    st.caption(" · ".join(f"{k}: {v}" for k, v in resumen.items()))
    gg = g.assign(fecha=pd.to_datetime(g["fecha"])).sort_values("fecha", ascending=False, kind="stable")
    st.dataframe(pd.DataFrame({"Película": [nombre(i) for i in gg["idx"]], "Origen": gg["origen"],
                               "Peso": [num(p, 2 if vida_media else 1) for p in gg["peso"]],
                               "Fecha": gg["fecha"].dt.strftime("%d/%m/%Y")}),
                 hide_index=True, width="stretch", height=250)

# ---- 4 (se calcula antes porque el Tinder usa la lista actual)
L = motor.lugares_estreno(g, m, lo, hi, PREVIA)
lista = motor.recomendar(m, B, x, conocidas, L["lugares"], exp_pop, ventana, solo_ar)

# ---- 3. Tinder con historial
st.header("3. Tinder: 5 tarjetas elegidas para vos")
st.markdown("Pregunta por películas que viste y no calificaste. Elige la que **más sostiene tu lista actual** "
            "(suma de B[película, recomendadas]) **× la probabilidad de que no te haya gustado** "
            "(notas de 3,5 o menos en MovieLens). Después de cada respuesta recalcula la lista y elige la siguiente.")
candidatas = g.loc[g["origen"] == "vista", "idx"].to_numpy(int)
candidatas = np.union1d(candidatas, np.array([i for i, r in respuestas.items() if r == "no_la_vi"], int))
ya = set(respuestas)
if len(candidatas) == 0:
    st.info("No hay películas vistas sin calificar para preguntar.")
elif len(respuestas) < N_TARJETAS:
    siguiente = motor.siguiente_tarjeta(m, B, lista["idx"].to_numpy(), candidatas, ya)
    if siguiente is not None:
        st.caption(f"Tarjeta {len(respuestas) + 1} de {N_TARJETAS}")
        tarjeta(siguiente, lista["idx"].tolist(), "hist")
        u = motor.utilidad_tarjetas(m, B, lista["idx"].to_numpy(), [c for c in candidatas if c not in ya])
        with st.expander("Por qué esta tarjeta: las 10 candidatas más útiles"):
            st.dataframe(pd.DataFrame({"Película": [nombre(i) for i in u["idx"]], "Sostiene tu lista": [num(v) for v in u["sostiene"]],
                                       "P(no me gusta)": [num(v, 3) for v in u["p_no"]], "Utilidad": [num(v, 5) for v in u["utilidad"]]}),
                         hide_index=True, width="stretch")
else:
    st.success("Listo: respondiste las 5.")
if respuestas:
    st.dataframe(pd.DataFrame({"Tarjeta": [nombre(i) for i in respuestas],
                               "Respuesta": [motor.RESPUESTAS[r] for r in respuestas.values()]}), hide_index=True)
    if st.button("Empezar de nuevo"):
        estado["respuestas"], estado["cambio"] = {}, ""
        st.rerun()
cambio_de_lista(lista["idx"].tolist())

# ---- 4. Lugares de estreno
st.header("4. ¿Cuántos estrenos?")
disponibles = int((motor.reciente(m, ventana) & ~conocidas & (m.en_ar if solo_ar else True)).sum())
st.markdown(
    f"De tus últimos **{L['n']}** gustos, **{L['estrenos']}** fueron estrenos cuando los viste "
    f"(la película tenía 2 años o menos). Se acerca a la media de MovieLens ({num(L['media'], 3)}) con un peso de {PREVIA}:")
st.latex(rf"\text{{parte}} = \frac{{{L['estrenos']} + {PREVIA} \times {numl(L['media'], 3)}}}{{{L['n']} + {PREVIA}}} "
         rf"= {numl(L['parte'], 3)} \quad\Rightarrow\quad 10 \times {numl(L['parte'], 3)} = {numl(10 * L['parte'], 2)}")
st.markdown(f"Redondeado y entre {lo} y {hi}: **{L['lugares']} {'lugar' if L['lugares'] == 1 else 'lugares'} de estreno**. "
            f"Estrenos disponibles ({m.anio_datos - ventana + 1} a {m.anio_datos}, sin los que ya viste): {disponibles}. "
            f"Se ordenan por máx(EASE; 0,000001) × popularidad^{num(exp_pop, 1)}.")
if L["n"]:
    with st.expander("Tus últimos gustos"):
        u = L["ultimos"]
        st.dataframe(pd.DataFrame({"Película": [nombre(i) for i in u["idx"]], "Fecha": u["fecha"].dt.strftime("%d/%m/%Y"),
                                   "Estreno al verla": np.where(u["estreno_al_verla"], "sí", "no")}).iloc[::-1],
                     hide_index=True, width="stretch")

# ---- 5. Lista
st.header("5. La lista")
st.markdown("Arriba los estrenos; el resto, por **puntaje de EASE** (suma de los aportes de tus películas). "
            "Abajo, el rival: lo más popular de los últimos 90 días de MovieLens.")
if not x.any():
    st.info("No hay gustos reconocidos: es la lista de alguien sin gustos. Los estrenos van por popularidad y el resto "
            "también (fuente \"popularidad\"): EASE da 0 a todas.")
r = motor.rival(m, conocidas, solo_ar)
lista_visual(lista, x if x.any() else None, B)
st.subheader("Rival: lo más popular")
rival_visual(r, set(lista["idx"]))
st.caption(f"En común: {len(set(lista['idx']) & set(r))} de 10 (en color). Popularidad = notas de 4 o más en los "
           f"últimos 90 días de MovieLens, hasta el {fin:%d/%m/%Y}.")
with st.expander("Ver los números: fuente, puntaje, popularidad y aportes"):
    c1, c2 = st.columns([3, 2])
    c1.dataframe(tabla_lista(lista, x, B), hide_index=True, width="stretch")
    c2.dataframe(tabla_rival(r), hide_index=True, width="stretch")
if len(lista) and x.any():
    j = st.selectbox("Ver todos los aportes de", lista["idx"].tolist(), format_func=nombre)
    e = motor.explicar(m, B, x, int(j))
    top = pd.concat([e.head(10), e.tail(5)]).drop_duplicates("idx")
    st.bar_chart(pd.DataFrame({"Película": [m.titulo[i] for i in top["idx"]], "Aporte": top["aporte"]}),
                 x="Película", y="Aporte", horizontal=True, sort="-Aporte")
    st.caption(f"Puntaje = suma de todos los aportes = {num(e['aporte'].sum())} "
               f"({len(e)} películas tuyas; se muestran las que más suman y las que más restan).")

# ---- 6. Debajo del capó
debajo_del_capo(B, g.loc[g["peso"] > 0].sort_values("peso", ascending=False)["idx"].to_numpy(int)[:50], 6)
st.subheader("Lo que el modelo no puede ver")
despues = motor.posteriores(rec, m.fecha_fin)
st.markdown(f"- MovieLens termina el **{fin:%d/%m/%Y}**: de lo que no se reconoció, **{despues}** títulos (sin contar "
            "episodios) los viste después; muchos serán películas nuevas, que el modelo no conoce.\n"
            "- Las películas **fuera del modelo** existen en MovieLens pero tienen pocas notas para aprender de ellas.\n"
            "- Lo **sin reconocer** suele ser series sin \"Temporada\" en el título, especiales o películas que no están en MovieLens.")
