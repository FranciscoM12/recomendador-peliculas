"""Motor de la demo: lee el historial de Netflix, reconoce las películas y recomienda.

Es el mismo sistema que se eligió en docs/02_diseno.md, escrito para una sola persona:
  - EASE (λ = 1.000) aprende de las notas de 4 o más de MovieLens;
  - la lista tiene de 1 a 4 estrenos según la parte de estrenos en los últimos 20 gustos
    (como scripts/prototipos/lista.py), y el resto es EASE;
  - el Tinder de 5 tarjetas es el de scripts/prototipos/22_tinder_5.py.
La normalización de títulos es la de scripts/04_chequear_cruce.py.
Funciones puras de numpy y pandas: la página (demo/app.py) solo dibuja.
"""
import io
import json
import re
import unicodedata
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

# ---------------------------------------------------------------- títulos
ARTICULOS = r"The|A|An|La|Le|Les|L'|El|Los|Las|Il|Lo|Gli|I|Der|Die|Das|Den|Det|De|Het|O|Os|As|Un|Une|Ein|Eine"
EPISODIO = re.compile(r"\b(temporada|capitulo|episodio|miniserie|serie limitada|season|episode|chapter)\b")
MIN_REPETICIONES = 3          # un comienzo antes de ":" en 3 títulos distintos o más es una serie
FORMATOS = ["%m/%d/%y", "%d/%m/%y", "%m/%d/%Y", "%d/%m/%Y"]
CALIFICACIONES = ("me_encanta", "me_gusta", "no_me_gusta")
PULGARES = {1: "no_me_gusta", 2: "me_gusta", 3: "me_encanta"}   # "Thumbs Value" de Netflix


def _sin_acentos(t):
    return unicodedata.normalize("NFKD", str(t)).encode("ascii", "ignore").decode().lower()


def normalizar(t):
    """Igual que limpio() de 04_chequear_cruce.py: sin apóstrofos, acentos ni signos."""
    t = str(t).replace("’", "").replace("'", "")
    t = _sin_acentos(t).replace("&", "and")
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9 ]", " ", t)).strip()


def variantes_ml(titulo):
    """'City of Lost Children, The (Cité des enfants perdus, La) (1995)' -> los dos títulos, con el artículo adelante."""
    t = re.sub(r"\s*\(\d{4}[^()]*\)\s*$", "", str(titulo)).strip()
    out = []
    for p in [t.split(" (")[0]] + re.findall(r"\(([^()]*)\)", t):
        p = re.sub(r"^a\.k\.a\.\s*", "", p.strip(), flags=re.I)
        m = re.match(rf"^(.*), ({ARTICULOS})$", p)
        out.append(normalizar(f"{m.group(2)} {m.group(1)}" if m else p))
    return [c for c in out if c]


# ---------------------------------------------------------------- archivos
def _leer_csv(archivo):
    """CSV desde una ruta, bytes o un archivo subido; con o sin BOM, en UTF-8 o Latin-1."""
    if isinstance(archivo, (str, Path)):
        datos = Path(archivo).read_bytes()
    elif isinstance(archivo, bytes):
        datos = archivo
    else:
        datos = archivo.getvalue() if hasattr(archivo, "getvalue") else archivo.read()
    try:
        texto = datos.decode("utf-8-sig")
    except UnicodeDecodeError:
        texto = datos.decode("latin-1")
    return pd.read_csv(io.StringIO(texto), dtype=str, keep_default_na=False)


def _columna(df, opciones):
    return next((c for c in opciones if c in df.columns), None)


def _fechas(serie):
    """Netflix escribe mes/día/año, pero según el país puede ser día/mes: se usa el primer formato que lee todas."""
    s = serie.fillna("").astype(str).str.strip()
    llenas = s[s != ""]
    for fmt in FORMATOS:
        if pd.to_datetime(llenas, format=fmt, errors="coerce").notna().all():
            return pd.to_datetime(s, format=fmt, errors="coerce")
    return pd.to_datetime(s, errors="coerce")


def leer_historial(archivo):
    """NetflixViewingHistory.csv -> titulo, fecha."""
    df = _leer_csv(archivo)
    col_t, col_f = _columna(df, ["Title", "titulo"]), _columna(df, ["Date", "fecha"])
    if col_t is None:
        raise ValueError("No encontré la columna del título (Title o titulo) en el historial.")
    fechas = _fechas(df[col_f]) if col_f else pd.Series(pd.NaT, index=df.index)
    return pd.DataFrame({"titulo": df[col_t].str.strip(), "fecha": fechas})


def es_episodio(titulos):
    """Episodio de serie: después de ":" dice Temporada, Capítulo, etc., o el comienzo se repite en 3 títulos o más."""
    t = pd.Series(titulos).astype(str).reset_index(drop=True)
    prefijo = t.str.split(":").str[0].str.strip().where(t.str.contains(":"))
    cuenta = prefijo[~t.duplicated()].value_counts()        # títulos distintos: volver a ver una película no la hace serie
    palabra = t.map(lambda x: ":" in x and bool(EPISODIO.search(_sin_acentos(x.split(":", 1)[1]))))
    return (palabra | prefijo.map(cuenta).fillna(0).ge(MIN_REPETICIONES)).to_numpy()


@dataclass
class Indice:
    por_titulo: dict          # título normalizado -> movieIds, ordenados por preferencia


def construir_indice(nombres, items):
    """Todos los títulos de cada película. Si un título lleva a varias, primero la que está hoy
    en Netflix Argentina, después la que está entre las películas del modelo y después la de más notas."""
    en_modelo = set(np.asarray(items).tolist())
    datos = nombres.groupby("movieId").agg(en_ar=("en_ar", "max"), n_notas=("n_notas", "max"))
    por_titulo = {}
    for movie_id, titulo, origen in nombres[["movieId", "titulo", "origen"]].itertuples(index=False):
        claves = variantes_ml(titulo) if origen == "movielens" else [normalizar(titulo)]
        for c in claves:
            if c:
                por_titulo.setdefault(c, set()).add(int(movie_id))
    orden = lambda m: (not bool(datos.at[m, "en_ar"]), m not in en_modelo, -datos.at[m, "n_notas"])
    return Indice({c: sorted(ms, key=orden) for c, ms in por_titulo.items()})


def reconocer(hist, indice, items):
    """Agrega estado, movieId, idx y opciones a cada línea. Primero el título entero, después
    si es episodio y por último lo que va antes del primer ":"."""
    pos = {int(m): i for i, m in enumerate(np.asarray(items))}
    unicos = hist["titulo"].astype(str).drop_duplicates()
    episodio = dict(zip(unicos, es_episodio(unicos)))
    resultado = {}
    for t in unicos:
        cands = indice.por_titulo.get(normalizar(t))
        if cands is None and episodio[t]:
            resultado[t] = ("episodio", pd.NA, -1, 0)
            continue
        if cands is None and ":" in t:
            cands = indice.por_titulo.get(normalizar(t.split(":")[0]))
        if cands is None:
            resultado[t] = ("no reconocida", pd.NA, -1, 0)
            continue
        m = cands[0]
        estado = "fuera del modelo" if m not in pos else ("dudosa" if len(cands) > 1 else "reconocida")
        resultado[t] = (estado, m, pos.get(m, -1), len(cands))
    out = hist.copy()
    filas = [resultado[t] for t in out["titulo"].astype(str)]
    out["estado"] = pd.Series([f[0] for f in filas], index=out.index, dtype=object)
    out["movieId"] = pd.array([f[1] for f in filas], dtype="Int64")
    out["idx"] = np.array([f[2] for f in filas], dtype=int)
    out["opciones"] = np.array([f[3] for f in filas], dtype=int)
    return out


def series_del_historial(rec):
    """Nombres (normalizados) de las series del historial: lo que va antes del primer ":" en cada episodio."""
    episodios = rec.loc[rec["estado"] == "episodio", "titulo"].astype(str)
    return {normalizar(t.split(":")[0]) for t in episodios}


def posteriores(rec, fecha_fin):
    """Títulos sin reconocer vistos después del final de MovieLens: probablemente películas que el modelo no conoce."""
    nuevas = (rec["estado"] == "no reconocida") & (pd.to_datetime(rec["fecha"]) > pd.Timestamp(fecha_fin))
    return int(rec.loc[nuevas, "titulo"].nunique())


def archivos_a_usar(hist_subido, calif_subido, ejemplo):
    """Bytes del historial y de las calificaciones. Si se subió algún archivo, el ejemplo no se usa en ninguno de los dos."""
    if hist_subido is not None or calif_subido is not None:
        return hist_subido or b"", calif_subido or b""
    return ejemplo if ejemplo else (b"", b"")


def peliculas_vistas(rec):
    """Una fila por película del modelo, con la fecha más reciente en que se vio."""
    v = rec[rec["idx"] >= 0].sort_values("fecha", kind="stable")
    return v.groupby("idx", as_index=False).last()[["idx", "movieId", "titulo", "fecha"]]


def leer_calificaciones(archivo, indice, items, series=frozenset()):
    """calificaciones.csv (propio) o Ratings.csv (exportación de Netflix) -> titulo, fecha, calificacion, estado, movieId, idx.
    `series`: nombres de series del historial (series_del_historial). Una calificación sin movieId con ese nombre
    es de la serie, no de una película homónima (Fargo, Daredevil)."""
    df = _leer_csv(archivo)
    col_t = _columna(df, ["titulo_netflix", "Title Name", "titulo", "title"])
    if col_t is None:
        raise ValueError("No encontré la columna del título (titulo_netflix o Title Name) en las calificaciones.")
    if "calificacion" in df.columns:
        calif = df["calificacion"].str.strip()
    elif "Thumbs Value" in df.columns:
        calif = pd.to_numeric(df["Thumbs Value"], errors="coerce").map(PULGARES)
    else:
        raise ValueError("No encontré la columna de la calificación (calificacion o Thumbs Value).")
    col_f = _columna(df, ["fecha", "Event Utc Ts", "Date"])
    sub = pd.DataFrame({"titulo": df[col_t].str.strip(), "calificacion": calif,
                        "fecha": _fechas(df[col_f]) if col_f else pd.NaT})
    if "tipo" in df.columns:
        sub = sub[df["tipo"].str.strip().str.lower() != "serie"]
    mid = pd.to_numeric(df["movieId"], errors="coerce").reindex(sub.index) if "movieId" in df.columns else None
    sub = sub[sub["calificacion"].isin(CALIFICACIONES)]
    if series:
        sin_id = mid.reindex(sub.index).isna() if mid is not None else pd.Series(True, index=sub.index)
        sub = sub[~(sin_id & sub["titulo"].map(normalizar).isin(series))]
    out = reconocer(sub, indice, items)
    if mid is not None:
        dado = mid.reindex(out.index).notna()
        pos = {int(m): i for i, m in enumerate(np.asarray(items))}
        ids = mid.reindex(out.index)[dado].astype(int)
        out.loc[dado, "movieId"] = ids.astype("Int64")
        out.loc[dado, "idx"] = ids.map(lambda m: pos.get(m, -1))
        out.loc[dado, "estado"] = np.where(out.loc[dado, "idx"] >= 0, "reconocida", "fuera del modelo")
        out.loc[dado, "opciones"] = 1
    return out[["titulo", "fecha", "calificacion", "estado", "movieId", "idx"]].reset_index(drop=True)


# ---------------------------------------------------------------- modelo
@dataclass
class Modelo:
    """Todo lo que la demo sabe de cada película, en el orden de las filas y columnas de G."""
    items: np.ndarray          # movieIds
    titulo: np.ndarray         # título de MovieLens, con el año
    anio: np.ndarray           # año de la película
    generos: np.ndarray
    p90: np.ndarray            # notas de 4 o más en los últimos 90 días, + 1
    vistas: np.ndarray         # cantidad de notas
    p_no: np.ndarray           # P(no me gusta) = (notas de 3,5 o menos + 1) / (notas + 2)
    en_ar: np.ndarray          # está hoy en Netflix Argentina
    G: np.ndarray | None       # XᵀX con las notas de 4 o más
    media_estrenos: float      # parte media de estrenos en los últimos 20 gustos
    anio_datos: int            # último año con datos
    fecha_fin: str             # último día con datos
    n_usuarios: int            # usuarios de los que aprendió EASE
    fijas: list                # las 5 tarjetas del usuario nuevo (índices)
    nombres: pd.DataFrame | None   # todos los títulos de cada película, para reconocer el historial

    @property
    def col(self):
        return {int(m): i for i, m in enumerate(self.items)}


def ease(G, lam):
    """B = −P / diag(P) con P = (G + λI)⁻¹ y la diagonal en 0 (igual que comun.ease)."""
    P = np.linalg.inv(np.asarray(G, dtype="float64") + lam * np.eye(len(G)))
    B = -P / np.diag(P)
    np.fill_diagonal(B, 0)
    return B.astype("float32")


def guardar_modelo(m, carpeta):
    """data/demo/: G.npy, peliculas.csv (en el orden de G), nombres.csv y meta.json."""
    carpeta = Path(carpeta)
    carpeta.mkdir(parents=True, exist_ok=True)
    np.save(carpeta / "G.npy", np.asarray(m.G, dtype="float32"))
    pd.DataFrame({"movieId": m.items, "titulo": m.titulo, "anio": m.anio, "generos": m.generos, "p90": m.p90,
                  "vistas": m.vistas, "p_no": m.p_no, "en_ar": m.en_ar}).to_csv(carpeta / "peliculas.csv", index=False)
    if m.nombres is not None:
        m.nombres.to_csv(carpeta / "nombres.csv", index=False)
    meta = {"media_estrenos": float(m.media_estrenos), "anio_datos": int(m.anio_datos), "fecha_fin": m.fecha_fin,
            "n_usuarios": int(m.n_usuarios), "fijas": [int(m.items[i]) for i in m.fijas]}
    (carpeta / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")


def cargar_modelo(carpeta):
    carpeta = Path(carpeta)
    p = pd.read_csv(carpeta / "peliculas.csv", keep_default_na=False, na_values={"anio": [""]})
    meta = json.loads((carpeta / "meta.json").read_text(encoding="utf-8"))
    nombres = pd.read_csv(carpeta / "nombres.csv", keep_default_na=False, dtype={"titulo": str}) if (carpeta / "nombres.csv").exists() else None
    items = p["movieId"].to_numpy(int)
    col = {int(x): i for i, x in enumerate(items)}
    return Modelo(items=items, titulo=p["titulo"].astype(str).to_numpy(), anio=p["anio"].to_numpy(float),
                  generos=p["generos"].astype(str).to_numpy(), p90=p["p90"].to_numpy(float),
                  vistas=p["vistas"].to_numpy(float), p_no=p["p_no"].to_numpy(float),
                  en_ar=p["en_ar"].astype(str).str.lower().eq("true").to_numpy(),
                  G=np.load(carpeta / "G.npy").astype("float64"), media_estrenos=meta["media_estrenos"],
                  anio_datos=meta["anio_datos"], fecha_fin=meta["fecha_fin"], n_usuarios=meta["n_usuarios"],
                  fijas=[col[x] for x in meta["fijas"]], nombres=nombres)


# ---------------------------------------------------------------- gustos
ORIGEN = {"me_encanta": "me encanta", "me_gusta": "me gusta", "no_me_gusta": "no me gusta"}
DESEMPATE = 1e-9       # solo separa empates exactos, por popularidad


def gustos(vistas, calif, peso_encanta=2.0, peso_visto=1.0):
    """Un peso por película del modelo: si la calificaste manda la calificación; si solo la viste, peso_visto."""
    cols = ["idx", "fecha", "origen", "peso"]
    v = vistas.loc[pd.to_numeric(vistas["idx"]) >= 0, ["idx", "fecha"]].assign(
        origen="vista", peso=float(peso_visto), prioridad=0)
    c = calif.loc[pd.to_numeric(calif["idx"]) >= 0, ["idx", "fecha", "calificacion"]]
    pesos = {"me_encanta": float(peso_encanta), "me_gusta": 1.0, "no_me_gusta": 0.0}
    c = c.assign(origen=c["calificacion"].map(ORIGEN), peso=c["calificacion"].map(pesos).astype(float),
                 prioridad=1).drop(columns="calificacion")
    partes = [d for d in (v, c) if len(d)]
    if not partes:
        return pd.DataFrame(columns=cols)
    todo = pd.concat(partes, ignore_index=True)
    todo["idx"] = todo["idx"].astype(int)
    todo["fecha"] = pd.to_datetime(todo["fecha"])
    fecha = todo.groupby("idx")["fecha"].max()
    mejor = todo.sort_values(["prioridad", "fecha"], kind="stable").drop_duplicates("idx", keep="last")
    out = mejor.set_index("idx")[["origen", "peso"]].assign(fecha=fecha).reset_index()
    return out.sort_values("idx", kind="stable").reset_index(drop=True)[cols]


def vector(g, n):
    x = np.zeros(n, dtype="float32")
    if len(g):
        x[g["idx"].to_numpy(int)] = g["peso"].to_numpy(float)
    return x


def lugares_estreno(g, m, lo=1, hi=4, previa=5, ultimos=20):
    """Lugares de estreno: la parte de estrenos en tus últimos gustos, acercada a la media (como lista.py)."""
    pos = g[pd.to_numeric(g["peso"]) > 0].copy()
    pos["fecha"] = pd.to_datetime(pos["fecha"])
    pos = pos.sort_values("fecha", kind="stable").tail(ultimos)
    pos["estreno_al_verla"] = (pos["fecha"].dt.year.to_numpy() - m.anio[pos["idx"].to_numpy(int)]) <= 2
    n, e = len(pos), int(pos["estreno_al_verla"].sum())
    parte = (e + previa * m.media_estrenos) / (n + previa)
    return {"ultimos": pos, "n": n, "estrenos": e, "media": m.media_estrenos, "parte": parte,
            "lugares": int(np.clip(np.rint(10 * parte), lo, hi))}


# ---------------------------------------------------------------- lista
def reciente(m, ventana=3):
    """Estreno = de los últimos `ventana` años con datos (con 2023 y 3 años: 2021, 2022 y 2023)."""
    return m.anio >= m.anio_datos - ventana + 1


def _mejores(puntaje, k):
    orden = np.argsort(-puntaje, kind="stable")[:max(k, 0)]
    return orden[np.isfinite(puntaje[orden])]


def recomendar(m, B, x, conocidas, n_est, exp_pop=2.0, ventana=3, solo_ar=False, k=10):
    """n_est estrenos por máx(EASE; 0,000001) × popularidad^exp_pop, y el resto por EASE (como lista.py)."""
    S = x @ B
    ok = ~conocidas & (m.en_ar if solo_ar else True)
    cand = ok & reciente(m, ventana)
    E = _mejores(np.where(cand, np.maximum(S, 1e-6) * m.p90 ** exp_pop, -np.inf), min(n_est, int(cand.sum()), k))
    per = np.where(ok, S + DESEMPATE * m.p90 / m.p90.max(), -np.inf)
    per[E] = -np.inf
    P = _mejores(per, k - len(E))
    idx = np.concatenate([E, P]).astype(int)
    resto = "EASE" if x.any() else "popularidad"          # sin gustos, EASE da 0 y ordena el desempate
    return pd.DataFrame({"idx": idx, "fuente": ["estreno"] * len(E) + [resto] * len(P), "puntaje": S[idx]})


def rival(m, conocidas, solo_ar=False, k=10):
    """Lo más popular de los últimos 90 días, sin lo que ya viste."""
    ok = ~conocidas & (m.en_ar if solo_ar else True)
    return _mejores(np.where(ok, m.p90.astype(float), -np.inf), k)


def explicar(m, B, x, j):
    """Cuánto empuja cada película tuya a la recomendada j: peso × B[tuya, j]. La suma es su puntaje."""
    nz = np.flatnonzero(x)
    e = pd.DataFrame({"idx": nz, "aporte": x[nz].astype(float) * B[nz, j]})
    return e.sort_values("aporte", ascending=False, kind="stable").reset_index(drop=True)


def parecidas(m, B, i, k=10):
    """Las películas que más sube que te guste la película i (fila i de B)."""
    w = B[i].astype(float).copy()
    w[i] = -np.inf
    j = _mejores(w, k)
    return pd.DataFrame({"idx": j, "peso": w[j]})


# ---------------------------------------------------------------- Tinder (22_tinder_5.py)
RESPUESTAS = {"me_encanta": "Me encanta", "me_gusta": "Me gusta", "no_me_gusta": "No me gusta",
              "no_la_vi": "No la vi / no me acuerdo"}


def utilidad_tarjetas(m, B, lista_idx, candidatas, k=10):
    """Con historial: cuánto sostiene cada película vista a tu lista actual × la probabilidad de que no te guste."""
    candidatas = np.asarray(candidatas, dtype=int)
    sostiene = B[np.ix_(candidatas, np.asarray(lista_idx, dtype=int))].sum(1).astype(float)
    u = pd.DataFrame({"idx": candidatas, "sostiene": sostiene, "p_no": m.p_no[candidatas]})
    u["utilidad"] = u["sostiene"] * u["p_no"]
    return u.sort_values("utilidad", ascending=False, kind="stable").head(k).reset_index(drop=True)


def siguiente_tarjeta(m, B, lista_idx, candidatas, ya):
    """La tarjeta más útil que todavía no se preguntó (None si no queda ninguna)."""
    quedan = np.array([c for c in np.asarray(candidatas, dtype=int) if int(c) not in ya], dtype=int)
    if len(quedan) == 0:
        return None
    return int(utilidad_tarjetas(m, B, lista_idx, quedan, k=1)["idx"].iloc[0])


def respuestas_a_calificaciones(respuestas, vistas):
    """Las respuestas del Tinder como calificaciones. "No la vi / no me acuerdo" es saltear: no cambia nada."""
    fecha = vistas.set_index("idx")["fecha"]
    filas = [(int(i), fecha.get(i, pd.NaT), r) for i, r in respuestas.items() if r != "no_la_vi"]
    return pd.DataFrame(filas, columns=["idx", "fecha", "calificacion"])


def lista_nuevo(m, B, respuestas, gamma=3.0, peso_encanta=2.0, n_est=2, ventana=3, solo_ar=False, k=10):
    """Usuario nuevo: n_est estrenos por popularidad y el resto por log(popularidad) + γ × EASE(respuestas)."""
    x = np.zeros(len(m.items), dtype="float32")
    conocidas = np.zeros(len(m.items), dtype=bool)
    for i, r in respuestas.items():
        if r != "no_la_vi":
            conocidas[i] = True
            x[i] = {"me_encanta": peso_encanta, "me_gusta": 1.0}.get(r, 0.0)
    puntaje = np.log(m.p90) + gamma * (x @ B)
    ok = ~conocidas & (m.en_ar if solo_ar else True)
    cand = ok & reciente(m, ventana)
    E = _mejores(np.where(cand, m.p90.astype(float), -np.inf), min(n_est, int(cand.sum()), k))
    per = np.where(ok, puntaje, -np.inf)
    per[E] = -np.inf
    P = _mejores(per, k - len(E))
    idx = np.concatenate([E, P]).astype(int)
    return pd.DataFrame({"idx": idx, "fuente": ["estreno"] * len(E) + ["popular + EASE"] * len(P),
                         "puntaje": puntaje[idx]})
