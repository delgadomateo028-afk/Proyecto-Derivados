"""Pruebas de humo: cada página corre sin excepciones (streamlit.testing)."""
import pytest
from streamlit.testing.v1 import AppTest

def _app(pagina):
    at = AppTest.from_file("../app.py", default_timeout=30).run()
    at.switch_page(pagina).run()
    return at


CASOS = [
    "Activo sin dividendos",
    "Activo con dividend yield (q)",
    "Activo con dividendos discretos",
    "Commodity",
]


@pytest.mark.parametrize("caso", CASOS)
def test_pagina_forwards(caso):
    at = _app("vistas/pag_forwards.py")
    at.radio[0].set_value(caso).run()
    assert not at.exception
    assert at.metric[0].label == "Precio forward justo F"


def test_pagina_tasas_y_fra_comparten_curva():
    at = _app("vistas/pag_tasas.py")
    assert not at.exception
    assert "curva" in at.session_state
    at.switch_page("vistas/pag_fra.py").run()
    assert not at.exception


def test_pagina_fra_manual():
    at = _app("vistas/pag_fra.py")
    assert not at.exception
    labels = [m.label for m in at.metric]
    assert "Valor de tu posición" in labels


def test_inicio():
    at = _app("vistas/inicio.py")
    assert not at.exception


@pytest.mark.parametrize("conv", ["Simple", "Compuesta", "Continua"])
def test_convenciones_en_tasas_y_fra(conv):
    at = _app("vistas/pag_tasas.py")
    at.radio(key="conv_curva").set_value(conv).run()
    assert not at.exception
    at.switch_page("vistas/pag_fra.py").run()
    at.radio(key="conv_fra").set_value(conv).run()
    assert not at.exception
    assert any(m.label == "Valor de tu posición" for m in at.metric)
