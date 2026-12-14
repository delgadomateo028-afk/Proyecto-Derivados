"""Pruebas del módulo de opciones contra ejemplos de Hull e identidades de no arbitraje."""
import math

import pytest

from finanzas import opciones as op


def test_bsm_hull_ejemplo_basico():
    # S = 42, K = 40, r = 10 %, σ = 20 %, T = 0,5 → c ≈ 4,76 ; p ≈ 0,81
    assert op.bsm(42, 40, 0.5, 0.10, 0.20, tipo=op.CALL).precio == pytest.approx(4.76, abs=0.01)
    assert op.bsm(42, 40, 0.5, 0.10, 0.20, tipo=op.PUT).precio == pytest.approx(0.81, abs=0.01)


def test_griegas_hull():
    # S = 49, K = 50, r = 5 %, σ = 20 %, T = 20 semanas: c ≈ 2,40, Δ ≈ 0,522, Γ ≈ 0,066,
    # vega ≈ 12,1 (por 1,00 de σ), Θ ≈ −4,31 por año, ρ ≈ 8,91 (por 1,00 de r)
    res = op.bsm(49, 50, 0.3846, 0.05, 0.20, tipo=op.CALL)
    g = res.griegas
    assert res.precio == pytest.approx(2.40, abs=0.01)
    assert g["Delta"] == pytest.approx(0.522, abs=0.001)
    assert g["Gamma"] == pytest.approx(0.066, abs=0.001)
    assert g["Vega (por 1 % de σ)"] * 100 == pytest.approx(12.1, abs=0.1)
    assert g["Theta (por día)"] * 365 == pytest.approx(-4.31, abs=0.01)
    assert g["Rho (por 1 % de r)"] * 100 == pytest.approx(8.91, abs=0.01)


def test_bsm_dividendos_discretos_hull():
    # S = 40, K = 40, r = 9 %, σ = 30 %, T = 0,5, dividendos de 0,5 en 2 y 5 meses → c ≈ 3,67
    divs = [(2 / 12, 0.5), (5 / 12, 0.5)]
    assert op.bsm(40, 40, 0.5, 0.09, 0.30, tipo=op.CALL, dividendos=divs).precio == pytest.approx(3.67, abs=0.01)


def test_black_opcion_sobre_futuro_hull():
    # Put europea sobre futuro: F = 20, K = 20, r = 9 %, σ = 25 %, T = 4 meses → p ≈ 1,12 (q = r)
    assert op.bsm(20, 20, 4 / 12, 0.09, 0.25, q=0.09, tipo=op.PUT).precio == pytest.approx(1.12, abs=0.01)


def test_binomial_put_americana_hull():
    # S = 50, K = 50, r = 10 %, σ = 40 %, T = 5 meses, 5 pasos → P ≈ 4,49
    res = op.binomial(50, 50, 5 / 12, 0.10, 0.40, n=5, tipo=op.PUT, estilo=op.AMERICANA)
    assert res.precio == pytest.approx(4.49, abs=0.01)


@pytest.mark.parametrize("tipo", [op.CALL, op.PUT])
def test_binomial_converge_a_bsm(tipo):
    b = op.binomial(42, 40, 0.5, 0.10, 0.20, n=1000, q=0.02, tipo=tipo).precio
    assert b == pytest.approx(op.bsm(42, 40, 0.5, 0.10, 0.20, q=0.02, tipo=tipo).precio, abs=0.005)


def test_binomial_dividendos_discretos_converge_a_bsm():
    divs = [(2 / 12, 0.5), (5 / 12, 0.5)]
    b = op.binomial(40, 40, 0.5, 0.09, 0.30, n=800, dividendos=divs).precio
    assert b == pytest.approx(3.67, abs=0.01)


def test_call_americana_sin_dividendos_igual_europea():
    e = op.binomial(50, 45, 1, 0.05, 0.3, n=200, tipo=op.CALL, estilo=op.EUROPEA).precio
    a = op.binomial(50, 45, 1, 0.05, 0.3, n=200, tipo=op.CALL, estilo=op.AMERICANA).precio
    assert a == pytest.approx(e, abs=1e-10)


def test_put_americana_vale_mas_que_europea():
    e = op.binomial(50, 50, 1, 0.10, 0.3, n=200, tipo=op.PUT).precio
    a = op.binomial(50, 50, 1, 0.10, 0.3, n=200, tipo=op.PUT, estilo=op.AMERICANA).precio
    assert a > e


def test_griegas_binomiales_cercanas_a_bsm():
    b = op.binomial(49, 50, 0.3846, 0.05, 0.20, n=1000).griegas
    assert b["Delta"] == pytest.approx(0.522, abs=0.005)
    assert b["Gamma"] == pytest.approx(0.066, abs=0.002)


def test_paridad_put_call_con_bsm():
    c = op.bsm(42, 40, 0.5, 0.10, 0.20, q=0.03, tipo=op.CALL).precio
    p = op.bsm(42, 40, 0.5, 0.10, 0.20, q=0.03, tipo=op.PUT).precio
    out = op.paridad_put_call(c, p, 42, 40, 0.5, 0.10, q=0.03)
    assert out["diferencia"] == pytest.approx(0, abs=1e-10)


def test_paridad_detecta_arbitraje():
    out = op.paridad_put_call(3.0, 1.0, 31, 30, 0.25, 0.10)
    # Hull: c = 3, p = 2,25 cumple; con p = 1 la put está barata → vender call, comprar put
    assert out["diferencia"] > 0
    assert "VENDER la call" in out["estrategia"]


@pytest.mark.parametrize("tipo", [op.CALL, op.PUT])
def test_vol_implicita_recupera_sigma(tipo):
    precio = op.bsm(21, 20, 0.25, 0.10, 0.235, tipo=tipo).precio
    assert op.vol_implicita(precio, 21, 20, 0.25, 0.10, tipo=tipo) == pytest.approx(0.235, abs=1e-6)


def test_vol_implicita_fuera_de_cotas():
    with pytest.raises(ValueError):
        op.vol_implicita(0.5, 21, 20, 0.25, 0.10)  # menor que S − K·e^(−rT)


def test_arbol_guardado_tiene_forma_correcta():
    res = op.binomial(50, 50, 5 / 12, 0.10, 0.40, n=5, tipo=op.PUT, estilo=op.AMERICANA, guardar_arbol=True)
    assert [len(x) for x in res.arbol_S] == [1, 2, 3, 4, 5, 6]
    assert res.arbol_V[0][0] == pytest.approx(res.precio)
    assert any(ex.any() for ex in res.arbol_ejercicio[:-1])  # hay ejercicio anticipado


@pytest.mark.parametrize("n", [1, 2, 3])
def test_arboles_pequenos(n):
    res = op.binomial(50, 50, 1, 0.05, 0.3, n=n, tipo=op.PUT, estilo=op.AMERICANA)
    assert res.precio > 0
    assert ("Delta" in res.griegas) == (n >= 2)


def test_paridad_con_dividendos_menciona_dividendos():
    divs = [(2 / 12, 0.6), (5 / 12, 0.6)]
    out = op.paridad_put_call(3, 5, 38, 40, 0.5, 0.09, dividendos=divs)
    assert out["diferencia"] < 0
    assert "Dividendos" in out["estrategia"]
    assert out["vp_div"] == pytest.approx(0.6 * math.exp(-0.09 * 2 / 12) + 0.6 * math.exp(-0.09 * 5 / 12))


def test_ejercicio_anticipado_solo_antes_del_ultimo_dividendo():
    # Guía ej. 2: D = 0,6 en meses 2 y 5, K = 40, r = 9 %.
    # Condición de Hull: conviene ejercer antes de t_i solo si D > K(1 − e^(−r(t_{i+1} − t_i))):
    # mes 2: 0,6 < 0,89 → no ; mes 5: 0,6 > 0,30 → puede convenir
    divs = [(2 / 12, 0.6), (5 / 12, 0.6)]
    for n in (6, 12, 60):
        res = op.binomial(38, 40, 0.5, 0.09, 0.30, n=n, tipo=op.CALL, estilo=op.AMERICANA, dividendos=divs, guardar_arbol=True)
        tiempos = [round(i * res.dt, 4) for i, e in enumerate(res.arbol_ejercicio[:-1]) if e.any()]
        assert tiempos == [round(5 / 12, 4)]
