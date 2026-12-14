"""Pruebas contra ejemplos conocidos (Hull) e identidades de no arbitraje."""
import math

import pytest

from finanzas import forwards as fw
from finanzas import tasas as ts
from finanzas import fra


# ---------------------------- Forwards ---------------------------- #
def test_sin_dividendos_hull():
    # S = 40, r = 5 %, T = 3 meses → F ≈ 40,50
    res = fw.forward_sin_dividendos(40, 0.05, 0.25)
    assert res.F == pytest.approx(40.50, abs=0.01)


def test_valor_contrato_mitad_de_vida_hull():
    # Contrato largo, K = 24, S = 25, r = 10 %, quedan 6 meses → f ≈ 2,17
    res = fw.forward_sin_dividendos(25, 0.10, 0.5, K=24)
    assert res.f_largo == pytest.approx(2.17, abs=0.01)
    assert res.f_corto == pytest.approx(-res.f_largo)


def test_dividend_yield_hull():
    # S = 25, r = 10 %, q = 4 %, T = 6 meses → F ≈ 25,76
    res = fw.forward_dividend_yield(25, 0.10, 0.04, 0.5)
    assert res.F == pytest.approx(25.76, abs=0.01)


def test_dividendos_discretos_hull():
    # S = 50, r = 8 %, T = 10 meses, dividendos de 0,75 en 3, 6 y 9 meses → F ≈ 51,14
    divs = [(3 / 12, 0.75), (6 / 12, 0.75), (9 / 12, 0.75)]
    res = fw.forward_dividendos_discretos(50, 0.08, 10 / 12, divs)
    assert 50 - res.spot_neto == pytest.approx(2.162, abs=0.001)
    assert res.F == pytest.approx(51.14, abs=0.01)


def test_dividendo_fuera_de_plazo_se_ignora():
    res = fw.forward_dividendos_discretos(50, 0.08, 0.5, [(0.75, 1.0)])
    assert res.F == pytest.approx(50 * math.exp(0.04))
    assert res.notas


def test_commodity_y_convenience_implicito():
    S, r, T, u, y, U = 100, 0.05, 1.0, 0.02, 0.03, 1.5
    res = fw.forward_commodity(S, r, T, u=u, y=y, U=U)
    assert res.F == pytest.approx((S + U) * math.exp((r + u - y) * T))
    assert fw.convenience_yield_implicito(res.F, S, r, T, u=u, U=U) == pytest.approx(y)


def test_valor_cero_cuando_K_igual_F():
    res = fw.forward_dividend_yield(100, 0.06, 0.02, 2)
    res2 = fw.forward_dividend_yield(100, 0.06, 0.02, 2, K=res.F)
    assert res2.f_largo == pytest.approx(0, abs=1e-10)


def test_arbitraje_cash_and_carry():
    out = fw.analizar_arbitraje(F_mercado=43, F_teorico=40.50, r=0.05, T=0.25)
    assert out["hay_arbitraje"]
    assert out["ganancia_T"] == pytest.approx(2.5)
    assert "VENDER el forward" in out["estrategia"]


def test_arbitraje_inverso_no_factible_en_consumo():
    out = fw.analizar_arbitraje(F_mercado=95, F_teorico=100, r=0.05, T=1, es_consumo=True)
    assert not out["hay_arbitraje"]


# ---------------------------- Tasas forward ---------------------------- #
def test_forwards_hull_cap4():
    plazos, tasas = ts.CURVAS_EJEMPLO["Ejemplo Hull cap. 4 (tasas forward)"]
    filas = ts.forwards_consecutivas(plazos, tasas)
    esperadas = [0.030, 0.050, 0.058, 0.062, 0.065]
    for fila, esp in zip(filas, esperadas):
        assert fila["Forward del tramo"] == pytest.approx(esp, abs=1e-9)


def test_interpolacion_y_extrapolacion():
    assert ts.interpolar([1, 2], [0.03, 0.05], 1.5) == pytest.approx(0.04)
    assert ts.interpolar([1, 2], [0.03, 0.05], 0.5) == pytest.approx(0.03)
    assert ts.interpolar([1, 2], [0.03, 0.05], 3) == pytest.approx(0.05)


def test_forward_instantanea_curva_plana():
    assert ts.forward_instantanea([1, 2, 3], [0.05, 0.05, 0.05], 1.7) == pytest.approx(0.05)


# ---------------------------- Convenciones ---------------------------- #
from finanzas import convenciones as cv


@pytest.mark.parametrize("conv,m", [(cv.SIMPLE, 1), (cv.COMPUESTA, 1), (cv.COMPUESTA, 4), (cv.CONTINUA, 1)])
def test_ida_y_vuelta(conv, m):
    R, t = 0.06, 1.75
    assert cv.tasa_desde_factor(cv.factor(R, t, conv, m), t, conv, m) == pytest.approx(R)


def test_equivalencias_conocidas():
    # 10 % continua = e^0,1 − 1 = 10,517 % efectiva anual
    assert cv.convertir(0.10, 1, cv.CONTINUA, cv.COMPUESTA, m_a=1) == pytest.approx(math.exp(0.1) - 1)
    # A un año, simple = compuesta anual
    assert cv.convertir(0.08, 1, cv.SIMPLE, cv.COMPUESTA, m_a=1) == pytest.approx(0.08)


def test_forward_simple():
    # (1 + R2·T2) = (1 + R1·T1)(1 + R_F·τ)
    RF = ts.forward_entre(0.04, 0.5, 0.05, 1.0, cv.SIMPLE)
    assert (1 + 0.05) == pytest.approx((1 + 0.04 * 0.5) * (1 + RF * 0.5))


def test_forward_no_depende_de_la_convencion():
    # Misma curva expresada en dos convenciones → misma forward (en factor)
    R1c, R2c, T1, T2 = 0.04, 0.05, 1, 3
    R1s, R2s = cv.convertir(R1c, T1, cv.CONTINUA, cv.SIMPLE), cv.convertir(R2c, T2, cv.CONTINUA, cv.SIMPLE)
    RFc = ts.forward_entre(R1c, T1, R2c, T2)
    RFs = ts.forward_entre(R1s, T1, R2s, T2, cv.SIMPLE)
    assert cv.factor(RFc, 2) == pytest.approx(cv.factor(RFs, 2, cv.SIMPLE))


# ---------------------------- FRA ---------------------------- #
@pytest.mark.parametrize("conv,m", [(cv.SIMPLE, 1), (cv.COMPUESTA, 2), (cv.CONTINUA, 1)])
def test_fra_vale_cero_a_tasa_forward(conv, m):
    base = fra.valorizar_fra(1e6, 0.05, 1, 2, 0.03, 0.04, fra.RECIBE_FIJA, conv_fra=conv, m_fra=m)
    res = fra.valorizar_fra(1e6, base.R_F, 1, 2, 0.03, 0.04, fra.RECIBE_FIJA, conv_fra=conv, m_fra=m)
    assert res.valor == pytest.approx(0, abs=1e-6)


def test_fra_continuo_igual_formula_cerrada():
    L, R_K, T1, T2, R1, R2 = 100e6, 0.058, 1.5, 2.0, 0.05, 0.053
    res = fra.valorizar_fra(L, R_K, T1, T2, R1, R2, fra.RECIBE_FIJA)
    cerrada = L * (math.exp(R_K * res.tau) - math.exp(res.R_F * res.tau)) * math.exp(-R2 * T2)
    assert res.valor == pytest.approx(cerrada, rel=1e-12)
    assert res.valor == pytest.approx(-185_363, abs=1)


def test_fra_simple_es_la_formula_de_hull():
    L, R_K, T1, T2, R1, R2 = 100e6, 0.058, 1.5, 2.0, 0.05, 0.053
    res = fra.valorizar_fra(L, R_K, T1, T2, R1, R2, fra.RECIBE_FIJA, conv_fra=cv.SIMPLE)
    hull = L * (R_K - res.R_F) * res.tau * math.exp(-R2 * T2)
    assert res.valor == pytest.approx(hull, rel=1e-12)


def test_fra_misma_tasa_en_distintas_convenciones_mismo_valor():
    # R_K continua convertida a simple del período → el FRA vale lo mismo
    args = (100e6, 0.058, 1.5, 2.0, 0.05, 0.053, fra.RECIBE_FIJA)
    cont = fra.valorizar_fra(*args)
    RK_s = cv.convertir(0.058, 0.5, cv.CONTINUA, cv.SIMPLE)
    simp = fra.valorizar_fra(100e6, RK_s, 1.5, 2.0, 0.05, 0.053, fra.RECIBE_FIJA, conv_fra=cv.SIMPLE)
    assert simp.valor == pytest.approx(cont.valor, rel=1e-12)


def test_fra_posiciones_opuestas():
    a = fra.valorizar_fra(1e6, 0.05, 0.5, 1, 0.04, 0.045, fra.PAGA_FIJA)
    b = fra.valorizar_fra(1e6, 0.05, 0.5, 1, 0.04, 0.045, fra.RECIBE_FIJA)
    assert a.valor == pytest.approx(-b.valor)


@pytest.mark.parametrize("conv", cv.CONVENCIONES)
def test_liquidacion_signo(conv):
    # Si la tasa de mercado sube sobre la fija, gana quien paga fija
    assert fra.liquidacion(1e6, 0.05, 0.06, 0.5, fra.PAGA_FIJA, conv=conv) > 0
    assert fra.liquidacion(1e6, 0.05, 0.06, 0.5, fra.RECIBE_FIJA, conv=conv) < 0
