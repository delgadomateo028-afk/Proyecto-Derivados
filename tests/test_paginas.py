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
    at.radio(key="in_conv_curva").set_value(conv).run()
    assert not at.exception
    at.switch_page("vistas/pag_fra.py").run()
    at.radio(key="in_conv_fra").set_value(conv).run()
    assert not at.exception
    assert any(m.label == "Valor de tu posición" for m in at.metric)


def test_valores_se_mantienen_al_cambiar_de_pagina():
    at = _app("vistas/pag_fra.py")
    at.number_input(key="in_fra_L").set_value(2000.0).run()
    at.number_input(key="in_fra_RK").set_value(8.5).run()
    at.radio(key="in_conv_fra").set_value("Continua").run()
    at.switch_page("vistas/pag_tasas.py").run()
    at.number_input(key="in_tas_T1").set_value(3.0).run()
    at.switch_page("vistas/pag_forwards.py").run()
    at.switch_page("vistas/pag_fra.py").run()
    assert not at.exception
    assert at.number_input(key="in_fra_L").value == 2000.0
    assert at.number_input(key="in_fra_RK").value == 8.5
    assert at.radio(key="in_conv_fra").value == "Continua"
    at.switch_page("vistas/pag_tasas.py").run()
    assert at.number_input(key="in_tas_T1").value == 3.0


def test_ejercicio_fra_guia():
    """Ejercicio: FRA de 2000 MM, pedir prestado entre años 3 y 5; se valoriza un año después."""
    at = _app("vistas/pag_fra.py")
    at.radio(key="in_conv_fra").set_value("Continua").run()
    for k, v in {"in_fra_L": 2000.0, "in_fra_RK": 8.5, "in_fra_T1": 2.0, "in_fra_T2": 4.0,
                 "in_fra_R1": 5.5, "in_fra_R2": 6.5}.items():
        at.number_input(key=k).set_value(v).run()
    assert not at.exception
    valor = next(m.value for m in at.metric if m.label == "Valor de tu posición")
    assert valor == "-36.19"


SUBY_OP = [
    "Acción sin dividendos",
    "Acción con dividend yield (q)",
    "Acción con dividendos discretos",
    "Divisa (q = tasa extranjera)",
    "Futuro (modelo de Black)",
]


@pytest.mark.parametrize("suby", SUBY_OP)
@pytest.mark.parametrize("estilo", ["Europea", "Americana"])
@pytest.mark.parametrize("tipo", ["Call", "Put"])
def test_pagina_opciones(suby, estilo, tipo):
    at = _app("vistas/pag_opciones.py")
    at.radio(key="in_op_suby").set_value(suby).run()
    at.radio(key="in_op_estilo").set_value(estilo).run()
    at.radio(key="in_op_tipo").set_value(tipo).run()
    assert not at.exception
    assert len(at.metric) >= 3


@pytest.mark.parametrize("var", ["Volatilidad σ", "Plazo T"])
def test_opciones_sensibilidad(var):
    at = _app("vistas/pag_opciones.py")
    at.radio(key="in_op_estilo").set_value("Americana").run()
    at.radio(key="in_op_sens_var").set_value(var).run()
    assert not at.exception


def test_opciones_ejemplo_hull_en_pagina():
    at = _app("vistas/pag_opciones.py")
    # Valores por defecto: S = 42, K = 40, r = 10 %, σ = 20 %, T = 0,5 → c ≈ 4,7594
    assert at.metric[0].value == "4.7594"
