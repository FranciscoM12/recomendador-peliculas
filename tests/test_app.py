"""Pruebas de la página (demo/app.py) con los datos reales de data/demo/. Se saltean si no están preparados."""
from pathlib import Path

import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[1]
APP = str(ROOT / "demo" / "app.py")
pytestmark = pytest.mark.skipif(not (ROOT / "data/demo/meta.json").exists(),
                                reason="falta correr scripts/06_preparar_demo.py")


def boton(at, etiqueta):
    return next(b for b in list(at.button) + list(at.sidebar.button) if b.label == etiqueta)


def test_app_arranca_sin_errores():
    at = AppTest.from_file(APP, default_timeout=120).run()
    assert not at.exception


def test_app_usuario_nuevo_responde_una_tarjeta():
    at = AppTest.from_file(APP, default_timeout=120).run()
    at.sidebar.radio[0].set_value("Usuario nuevo").run()
    boton(at, "Me encanta").click().run()
    assert not at.exception and len(at.dataframe) > 0


@pytest.mark.skipif(not (ROOT / "data/raw/netflix_personal/calificaciones.csv").exists(), reason="sin archivos de ejemplo")
def test_app_con_archivos_de_ejemplo():
    at = AppTest.from_file(APP, default_timeout=120).run()
    boton(at, "Usar los archivos de ejemplo").click().run()
    assert not at.exception
    reconocidas = next(x for x in at.metric if x.label == "Películas reconocidas")
    assert int(reconocidas.value.replace(".", "")) > 0


@pytest.mark.skipif(not (ROOT / "data/raw/netflix_personal/calificaciones.csv").exists(), reason="sin archivos de ejemplo")
def test_app_quitar_los_archivos_de_ejemplo():
    at = AppTest.from_file(APP, default_timeout=120).run()
    boton(at, "Usar los archivos de ejemplo").click().run()
    boton(at, "Quitar los archivos de ejemplo").click().run()
    assert not at.exception
    assert next(x for x in at.metric if x.label == "Películas reconocidas").value == "0"


@pytest.mark.skipif(not (ROOT / "data/raw/netflix_personal/calificaciones.csv").exists(), reason="sin archivos de ejemplo")
def test_app_gustos_ordenados_por_fecha():
    at = AppTest.from_file(APP, default_timeout=120).run()
    boton(at, "Usar los archivos de ejemplo").click().run()
    tabla = next(d.value for d in at.dataframe if "Origen" in d.value.columns)
    fechas = pd.to_datetime(tabla["Fecha"], format="%d/%m/%Y")
    assert fechas.is_monotonic_decreasing


def test_app_aviso_del_tinder_se_borra_al_mover_parametros():
    at = AppTest.from_file(APP, default_timeout=120).run()
    at.sidebar.radio[0].set_value("Usuario nuevo").run()
    boton(at, "Me encanta").click().run()
    assert any("Con tu última respuesta" in i.value for i in at.info)
    at.sidebar.select_slider[0].set_value(5000).run()
    assert not any("Con tu última respuesta" in i.value for i in at.info)


@pytest.mark.skipif(not (ROOT / "data/raw/netflix_personal/calificaciones.csv").exists(), reason="sin archivos de ejemplo")
def test_app_vida_media_de_los_gustos():
    at = AppTest.from_file(APP, default_timeout=120).run()
    boton(at, "Usar los archivos de ejemplo").click().run()
    vida = next(s for s in at.select_slider if s.label.startswith("Vida media"))
    assert vida.value == "apagada"                                    # arranca con el sistema validado
    vida.set_value(4).run()
    assert not at.exception
    pesos = next(d.value for d in at.dataframe if "Origen" in d.value.columns)["Peso"]
    assert not set(pesos) <= {"0,0", "1,0", "2,0", "0,00", "1,00", "2,00"}     # lo viejo ahora pesa menos
