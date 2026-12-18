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
