"""Convenciones de capitalización: simple, compuesta (m veces al año) y continua.

Factor de capitalización de 1 peso invertido a tasa R durante t años:
    simple     : 1 + R·t
    compuesta  : (1 + R/m)^(m·t)
    continua   : e^(R·t)

Dos tasas son EQUIVALENTES si producen el mismo factor en el mismo plazo.
Ojo: la equivalencia simple ↔ continua depende del plazo t (la simple no capitaliza).
"""
from __future__ import annotations

import math

SIMPLE = "Simple"
COMPUESTA = "Compuesta"
CONTINUA = "Continua"
CONVENCIONES = [SIMPLE, COMPUESTA, CONTINUA]

FRECUENCIAS = {"Anual (m = 1)": 1, "Semestral (m = 2)": 2, "Trimestral (m = 4)": 4, "Mensual (m = 12)": 12}


def factor(R: float, t: float, conv: str = CONTINUA, m: int = 1) -> float:
    """Factor de capitalización (valor futuro de 1)."""
    if t == 0:
        return 1.0
    if conv == SIMPLE:
        f = 1 + R * t
    elif conv == COMPUESTA:
        base = 1 + R / m
        if base <= 0:
            raise ValueError("Con capitalización compuesta se requiere R > −m.")
        f = base ** (m * t)
    elif conv == CONTINUA:
        f = math.exp(R * t)
    else:
        raise ValueError(f"Convención desconocida: {conv}")
    if f <= 0:
        raise ValueError("La tasa produce un factor de capitalización no positivo.")
    return f


def descuento(R: float, t: float, conv: str = CONTINUA, m: int = 1) -> float:
    """Factor de descuento (valor presente de 1 pagado en t)."""
    return 1.0 / factor(R, t, conv, m)


def tasa_desde_factor(f: float, t: float, conv: str = CONTINUA, m: int = 1) -> float:
    """Tasa (en la convención pedida) que genera el factor f en t años."""
    if t <= 0:
        raise ValueError("El plazo debe ser positivo.")
    if f <= 0:
        raise ValueError("El factor debe ser positivo.")
    if conv == SIMPLE:
        return (f - 1) / t
    if conv == COMPUESTA:
        return m * (f ** (1 / (m * t)) - 1)
    if conv == CONTINUA:
        return math.log(f) / t
    raise ValueError(f"Convención desconocida: {conv}")


def convertir(R: float, t: float, de: str, a: str, m_de: int = 1, m_a: int = 1) -> float:
    """Tasa equivalente en otra convención para el plazo t."""
    if t <= 0:
        return R
    return tasa_desde_factor(factor(R, t, de, m_de), t, a, m_a)


def nombre(conv: str, m: int = 1) -> str:
    if conv == COMPUESTA:
        return f"compuesta m = {m}"
    return conv.lower()
