"""Pruebas de scripts/05_descargar_titulos_es.py (sin conectarse a TMDB)."""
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


def test_titulos_de_todos_los_paises_de_habla_hispana():
    datos = {"original_title": "Anchorman: The Legend of Ron Burgundy",
             "translations": {"translations": [
                 {"iso_639_1": "es", "iso_3166_1": "MX", "data": {"title": "El Reportero"}},
                 {"iso_639_1": "es", "iso_3166_1": "CO", "data": {"title": "El periodista"}},
                 {"iso_639_1": "es", "iso_3166_1": "ES", "data": {"title": "El reportero"}}]},
             "alternative_titles": {"titles": [{"iso_3166_1": "ES", "title": "Al diablo con las noticias"},
                                               {"iso_3166_1": "MX", "title": "La leyenda de Ron Burgundy"},
                                               {"iso_3166_1": "CL", "title": "Ron Burgundy"},
                                               {"iso_3166_1": "FR", "title": "Présentateur vedette"}]}}
    assert titulos.titulos_de(datos) == [
        ("El Reportero", "es-MX"), ("La leyenda de Ron Burgundy", "alt-MX"), ("El periodista", "es-latam"),
        ("Ron Burgundy", "alt-latam"), ("El reportero", "es-ES"), ("Al diablo con las noticias", "alt-ES"),
        ("Anchorman: The Legend of Ron Burgundy", "original")]
