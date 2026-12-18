"""La demo escucha solo en la computadora y no manda estadísticas, desde cualquier carpeta en que se abra."""
from pathlib import Path

from streamlit import config

APP = Path(__file__).resolve().parents[1] / "demo" / "app.py"


def test_privacidad_sin_importar_la_carpeta(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)                                   # abierta desde otra carpeta
    monkeypatch.setattr(config, "_main_script_path", str(APP))
    try:
        config.get_config_options(force_reparse=True)
        assert config.get_option("server.address") == "localhost"
        assert config.get_option("browser.gatherUsageStats") is False
    finally:
        monkeypatch.undo()
        config.get_config_options(force_reparse=True)
