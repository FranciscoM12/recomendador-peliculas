"""Pruebas del motor de la demo (demo/motor.py) con datos chicos inventados."""
import numpy as np
import pandas as pd
import pytest

from motor import (Modelo, archivos_a_usar, pesar_por_antiguedad, cargar_modelo, construir_indice, posteriores, series_del_historial, ease, es_episodio, explicar, guardar_modelo, gustos, leer_calificaciones,
                   leer_historial, lista_nuevo, lugares_estreno, normalizar, parecidas, peliculas_vistas, recomendar,
                   reconocer, respuestas_a_calificaciones, rival, siguiente_tarjeta, utilidad_tarjetas, variantes_ml,
                   vector)

NOMBRES = pd.DataFrame([  # movieId, titulo, origen, n_notas, en_ar
    (79132, "Inception (2010)", "movielens", 50000, False), (79132, "El origen", "es-MX", 50000, False),
    (112552, "Whiplash (2014)", "movielens", 20000, False),
    (261, "Little Women (1994)", "movielens", 9000, False), (261, "Mujercitas", "es-MX", 9000, False),
    (209315, "Little Women (2019)", "movielens", 3000, True), (209315, "Mujercitas", "es-MX", 3000, True),
    (999, "Obscure Film (1950)", "movielens", 5, False),
    (260, "Star Wars: Episodio IV - Una nueva esperanza", "es-MX", 80000, False),
], columns=["movieId", "titulo", "origen", "n_notas", "en_ar"])
ITEMS = np.array([79132, 112552, 261, 209315, 260])     # 999 queda fuera del modelo


# ---------------------------------------------------------------- leer y reconocer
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


# ---------------------------------------------------------------- gustos y lista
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
    assert list(l["fuente"]) == ["estreno", "popularidad", "popularidad"]   # sin gustos no es EASE


def test_rival(m):
    assert list(rival(m, np.isin(np.arange(6), [2]), k=3)) == [3, 0, 1]


def test_explicar_suma_el_puntaje(m):
    B = ease(m.G, 2.0); x = np.array([1, 2, 0, 0, 0, 0], "float32")
    e = explicar(m, B, x, 2)
    assert set(e["idx"]) == {0, 1} and e["aporte"].is_monotonic_decreasing and np.isclose(e["aporte"].sum(), (x @ B)[2])


def test_parecidas(m):
    p = parecidas(m, ease(m.G, 2.0), 0, k=3)
    assert len(p) == 3 and 0 not in set(p["idx"]) and p["peso"].is_monotonic_decreasing


# ---------------------------------------------------------------- Tinder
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


# ---------------------------------------------------------------- guardar y cargar
def test_guardar_y_cargar_modelo(m, tmp_path):
    m.nombres = NOMBRES
    guardar_modelo(m, tmp_path); m2 = cargar_modelo(tmp_path)
    assert np.array_equal(m2.items, m.items) and np.allclose(m2.G, m.G) and m2.fijas == m.fijas
    assert m2.media_estrenos == m.media_estrenos and list(m2.en_ar) == list(m.en_ar) and len(m2.nombres) == len(NOMBRES)
    assert m2.nombres["en_ar"].dtype == bool and m2.nombres["n_notas"].max() == 80000   # el índice ordena con estos


# ---------------------------------------------------------------- revisión final
def test_historial_sin_filas_no_rompe():
    r = reconocer(leer_historial(b"Title,Date\n"), construir_indice(NOMBRES, ITEMS), ITEMS)
    assert len(r) == 0 and {"estado", "movieId", "idx"} <= set(r.columns) and len(peliculas_vistas(r)) == 0


def test_calificaciones_sin_filas_validas_no_rompen():
    csv = b"Profile Name,Title Name,Thumbs Value,Event Utc Ts\nF,Whiplash,0,2021-01-01 10:00:00\n"
    c = leer_calificaciones(csv, construir_indice(NOMBRES, ITEMS), ITEMS)
    assert len(c) == 0 and {"calificacion", "idx"} <= set(c.columns)


def test_calificaciones_de_series_del_historial_se_descartan():
    ind = construir_indice(NOMBRES, ITEMS)
    hist = pd.DataFrame({"titulo": ["Whiplash: Temporada 1: Piloto", "El origen"], "fecha": pd.Timestamp("2022-01-01")})
    series = series_del_historial(reconocer(hist, ind, ITEMS))
    assert series == {"whiplash"}
    csv = b"Profile Name,Title Name,Thumbs Value,Event Utc Ts\nF,Whiplash,3,2023-12-28 10:00:00\nF,El origen,2,2020-03-26 10:00:00\n"
    c = leer_calificaciones(csv, ind, ITEMS, series=series)
    assert list(c["movieId"]) == [79132]                    # "Whiplash" es la serie de ese historial, no la película


def test_archivos_a_usar():
    assert archivos_a_usar(None, None, None) == (b"", b"")
    assert archivos_a_usar(None, None, (b"h", b"c")) == (b"h", b"c")
    assert archivos_a_usar(b"mio", None, (b"h", b"c")) == (b"mio", b"")    # subir uno apaga el ejemplo en los dos


def test_posteriores_cuenta_solo_lo_no_reconocido():
    rec = pd.DataFrame({"titulo": ["Nueva", "El origen", "Serie: Temporada 1: x", "Vieja", "Nueva"],
                        "fecha": pd.to_datetime(["2024-01-01", "2024-01-01", "2024-01-01", "2020-01-01", "2025-01-01"]),
                        "estado": ["no reconocida", "reconocida", "episodio", "no reconocida", "no reconocida"]})
    assert posteriores(rec, "2023-10-13") == 1


# ---------------------------------------------------------------- títulos de Netflix Argentina
SUELTOS = pd.DataFrame([  # títulos de TMDB que Netflix Argentina escribe un poco distinto
    (318, "Sueño de fuga", "es-MX"), (6548, "Dos policías rebeldes II", "es-ES"),
    (5283, "La herencia del Sr. Deeds", "es-MX"), (95167, "Lórax: En Busca De La Trúfula Perdida", "es-MX"),
    (3948, "Irene, Yo y Mi Otro Yo", "es-MX"), (86332, "Piratas del Caribe 4: Navegando Aguas Misteriosas", "es-MX"),
    (6957, "El huésped", "es-ES"), (48516, "Los infiltrados", "es-MX"), (7001, "La noche más larga", "es-MX"),
    (7002, "Amor y odio", "es-MX"), (7003, "Chicas pesadas", "es-MX"),
    (7004, "Historias: El camino del héroe", "es-MX"), (7005, "Leyendas: El camino del héroe", "es-MX"),
    (541, "Blade Runner (1982)", "movielens"), (7006, "Pink Floyd: The Final Cut (1983)", "movielens"),
    (1975, "Mi primer beso", "es-ES"), (1991, "Mi primer beso", "es-MX"),        # España no le gana a México
    (2002, "Noches blancas", "alt-AR"), (2019, "Noches blancas", "es-MX"),       # el de Netflix Latinoamérica gana
    (1930, "Sin novedad en el frente", "es-MX"), (2022, "Sin novedad en el frente", "alt-AR"),
], columns=["movieId", "titulo", "origen"]).assign(n_notas=100, en_ar=False)
SUELTOS.loc[SUELTOS["movieId"].isin([1975, 2022]), "en_ar"] = True       # en el catálogo argentino hoy
SUELTOS.loc[SUELTOS["movieId"].isin([2002, 1930]), "n_notas"] = 9999     # más notas no alcanza
ITEMS_SUELTOS = SUELTOS["movieId"].to_numpy()


def reconocidas(titulos):
    rec = reconocer(pd.DataFrame({"titulo": titulos, "fecha": pd.NaT}), construir_indice(SUELTOS, ITEMS_SUELTOS), ITEMS_SUELTOS)
    return {t: (e, None if pd.isna(m) else int(m), c) for t, e, m, c in rec[["titulo", "estado", "movieId", "como"]].itertuples(index=False)}


def test_reconoce_plural_numero_romano_y_abreviatura():
    r = reconocidas(["Sueños de fuga", "Dos policías rebeldes 2", "La herencia del señor Deeds"])
    assert r == {"Sueños de fuga": ("reconocida", 318, "plural, número o abreviatura"),
                 "Dos policías rebeldes 2": ("reconocida", 6548, "plural, número o abreviatura"),
                 "La herencia del señor Deeds": ("reconocida", 5283, "plural, número o abreviatura")}


def test_reconoce_articulo_de_mas_pero_no_cambia_uno_por_otro():
    r = reconocidas(["El Lórax: En busca de la trúfula perdida", "El noche más larga", "La huésped", "El infiltrado"])
    assert r["El Lórax: En busca de la trúfula perdida"] == ("reconocida", 95167, "artículo")
    assert r["El noche más larga"][0] == "no reconocida"       # "la" no se cambia por "el"
    assert r["La huésped"][0] == "no reconocida"               # títulos cortos: solo el título exacto
    assert r["El infiltrado"][0] == "no reconocida"


def test_reconoce_mismas_palabras_y_subtitulo_unico():
    r = reconocidas(["Irene y yo... y mi otro yo", "Odio y amor", "Piratas del Caribe: Navegando aguas misteriosas",
                     "Otra saga: El camino del héroe", "Blade Runner: The Final Cut"])
    assert r["Irene y yo... y mi otro yo"] == ("reconocida", 3948, "mismas palabras")
    assert r["Odio y amor"][0] == "no reconocida"              # con menos de 4 palabras distintas, no
    assert r["Piratas del Caribe: Navegando aguas misteriosas"] == ("reconocida", 86332, "número de saga")
    assert r["Otra saga: El camino del héroe"][0] == "no reconocida"   # mismo subtítulo, otra saga
    assert r["Blade Runner: The Final Cut"] == ("reconocida", 541, "antes de \":\"")   # no es Pink Floyd: The Final Cut


def test_si_un_titulo_lleva_a_varias_gana_el_titulo_mas_argentino():
    r = reconocidas(["Mi primer beso", "Noches blancas", "Sin novedad en el frente"])
    assert r["Mi primer beso"] == ("dudosa", 1991, "título exacto")   # está en el catálogo, pero con el título de España
    assert r["Sin novedad en el frente"] == ("dudosa", 2022, "título exacto")   # en el catálogo con título latinoamericano
    assert r["Noches blancas"] == ("dudosa", 2019, "título exacto")   # el alternativo argentino suele ser el del cine


def test_piloto_y_el_resto_de_la_serie_son_episodios():
    assert list(es_episodio(["Punto ciego: Piloto", "Punto ciego: Un grito perdido", "Kill Bill: Volumen 1",
                             "Billions: Pilot"])) == [True, True, False, True]


def test_la_secuela_no_se_confunde_y_el_titulo_exacto_dice_como():
    r = reconocidas(["Chicas pesadas 2", "Chicas pesadas", "Amor y odio: Parte 1"])
    assert r["Chicas pesadas 2"][0] == "no reconocida"
    assert r["Chicas pesadas"] == ("reconocida", 7003, "título exacto")
    assert r["Amor y odio: Parte 1"] == ("reconocida", 7002, "antes de \":\"")


# ---------------------------------------------------------------- vida media de los gustos
def test_pesar_por_antiguedad():
    g = pd.DataFrame({"idx": [0, 1, 2, 3, 4],
                      "fecha": pd.to_datetime(["2026-01-01", "2022-01-01", "2018-01-01", None, "2018-01-01"]),
                      "origen": "vista", "peso": [1.0, 1.0, 2.0, 1.0, 0.0]})
    assert pesar_por_antiguedad(g, None)["peso"].tolist() == [1.0, 1.0, 2.0, 1.0, 0.0]      # apagada: el sistema validado
    assert pesar_por_antiguedad(g, 4)["peso"].round(3).tolist() == [1.0, 0.5, 0.5, 1.0, 0.0]
    # 4 años: la mitad; 8 años: un cuarto de 2; sin fecha: sin cambio; "no me gusta" sigue en 0
    assert pesar_por_antiguedad(g, 4, hasta="2030-01-01")["peso"].round(3).tolist()[:3] == [0.5, 0.25, 0.25]
    assert pesar_por_antiguedad(g, 4, al_dia={2})["peso"].tolist()[2] == 2.0                  # respondida hoy en el Tinder
    assert g["peso"].tolist() == [1.0, 1.0, 2.0, 1.0, 0.0]                                     # no cambia el original
