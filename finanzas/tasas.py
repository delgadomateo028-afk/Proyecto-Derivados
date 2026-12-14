"""Tasas forward a partir de una curva spot (cero cupón).

Regla general (cualquier convención): invertir hasta T2 = invertir hasta T1 y renovar a la forward
    A(R2, T2) = A(R1, T1) · A(R_F, T2 − T1)

En capitalización continua queda:
    R_F(T1, T2) = (R2·T2 − R1·T1) / (T2 − T1)

Equivalente:  R_F = R2 + (R2 − R1) · T1 / (T2 − T1)
→ si la curva es creciente, la forward queda SOBRE la spot del plazo largo;
  si es decreciente (invertida), queda BAJO ella.
"""
from __future__ import annotations

import math
from bisect import bisect_left

from . import convenciones as cv


def forward_entre(R1: float, T1: float, R2: float, T2: float, conv: str = cv.CONTINUA, m: int = 1) -> float:
    """Tasa forward entre T1 y T2, expresada en la misma convención que R1 y R2."""
    if T2 <= T1:
        raise ValueError("Se requiere T2 > T1.")
    if T1 < 0:
        raise ValueError("T1 no puede ser negativo.")
    if conv == cv.CONTINUA:
        return (R2 * T2 - R1 * T1) / (T2 - T1)
    A = cv.factor(R2, T2, conv, m) / cv.factor(R1, T1, conv, m)
    return cv.tasa_desde_factor(A, T2 - T1, conv, m)


def factor_descuento(R: float, T: float, conv: str = cv.CONTINUA, m: int = 1) -> float:
    return cv.descuento(R, T, conv, m)


def _ordenar(plazos: list[float], tasas: list[float]) -> tuple[list[float], list[float]]:
    pares = sorted((float(t), float(r)) for t, r in zip(plazos, tasas) if t is not None and r is not None and t > 0)
    if not pares:
        raise ValueError("La curva necesita al menos un punto con plazo > 0.")
    ts, rs = zip(*pares)
    if len(set(ts)) != len(ts):
        raise ValueError("Hay plazos repetidos en la curva.")
    return list(ts), list(rs)


def interpolar(plazos: list[float], tasas: list[float], t: float) -> float:
    """Interpolación lineal en tasas; extrapolación plana fuera del rango."""
    ts, rs = _ordenar(plazos, tasas)
    if t <= ts[0]:
        return rs[0]
    if t >= ts[-1]:
        return rs[-1]
    i = bisect_left(ts, t)
    if ts[i] == t:
        return rs[i]
    t0, t1, r0, r1 = ts[i - 1], ts[i], rs[i - 1], rs[i]
    return r0 + (r1 - r0) * (t - t0) / (t1 - t0)


def forwards_consecutivas(plazos: list[float], tasas: list[float], conv: str = cv.CONTINUA, m: int = 1) -> list[dict]:
    """Forward de cada tramo [T_{i-1}, T_i]; el primer tramo parte en 0 (= tasa spot)."""
    ts, rs = _ordenar(plazos, tasas)
    filas = []
    T_prev, R_prev = 0.0, 0.0
    for T, R in zip(ts, rs):
        Rf = R if T_prev == 0 else forward_entre(R_prev, T_prev, R, T, conv, m)
        filas.append(
            {
                "Desde (años)": T_prev,
                "Hasta (años)": T,
                "Spot R(T)": R,
                "Forward del tramo": Rf,
                "Factor de descuento": factor_descuento(R, T, conv, m),
            }
        )
        T_prev, R_prev = T, R
    return filas


def forward_instantanea(
    plazos: list[float], tasas: list[float], t: float, conv: str = cv.CONTINUA, m: int = 1, h: float = 1e-4
) -> float:
    """f(t) = −d ln P(t) / dt (siempre en continua). En continua equivale a R(t) + t·R'(t)."""
    ts, _ = _ordenar(plazos, tasas)
    a = max(t - h, 1e-8)
    b = t + h
    if b > ts[-1] and a < ts[-1]:
        b = ts[-1]
    lnA_a = math.log(cv.factor(interpolar(plazos, tasas, a), a, conv, m))
    lnA_b = math.log(cv.factor(interpolar(plazos, tasas, b), b, conv, m))
    return (lnA_b - lnA_a) / (b - a)


# Curvas de ejemplo (ilustrativas, no son datos de mercado)
CURVAS_EJEMPLO = {
    "Creciente (normal)": ([0.25, 0.5, 1, 2, 3, 5], [0.040, 0.042, 0.045, 0.048, 0.050, 0.052]),
    "Invertida": ([0.25, 0.5, 1, 2, 3, 5], [0.060, 0.058, 0.055, 0.050, 0.047, 0.045]),
    "Plana": ([0.25, 0.5, 1, 2, 3, 5], [0.050, 0.050, 0.050, 0.050, 0.050, 0.050]),
    "Con joroba": ([0.25, 0.5, 1, 2, 3, 5], [0.040, 0.046, 0.052, 0.054, 0.050, 0.047]),
    "Ejemplo Hull cap. 4 (tasas forward)":([1, 2, 3, 4, 5], [0.030, 0.040, 0.046, 0.050, 0.053]),
}
