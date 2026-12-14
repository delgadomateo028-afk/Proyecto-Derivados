"""Tasas forward a partir de una curva spot (cero cupón) con capitalización continua.

    R_F(T1, T2) = (R2·T2 − R1·T1) / (T2 − T1)

Equivalente:  R_F = R2 + (R2 − R1) · T1 / (T2 − T1)
→ si la curva es creciente, la forward queda SOBRE la spot del plazo largo;
  si es decreciente (invertida), queda BAJO ella.
"""
from __future__ import annotations

import math
from bisect import bisect_left


def forward_entre(R1: float, T1: float, R2: float, T2: float) -> float:
    if T2 <= T1:
        raise ValueError("Se requiere T2 > T1.")
    if T1 < 0:
        raise ValueError("T1 no puede ser negativo.")
    return (R2 * T2 - R1 * T1) / (T2 - T1)


def factor_descuento(R: float, T: float) -> float:
    return math.exp(-R * T)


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


def forwards_consecutivas(plazos: list[float], tasas: list[float]) -> list[dict]:
    """Forward de cada tramo [T_{i-1}, T_i]; el primer tramo parte en 0 (= tasa spot)."""
    ts, rs = _ordenar(plazos, tasas)
    filas = []
    T_prev, R_prev = 0.0, 0.0
    for T, R in zip(ts, rs):
        Rf = R if T_prev == 0 else forward_entre(R_prev, T_prev, R, T)
        filas.append(
            {
                "Desde (años)": T_prev,
                "Hasta (años)": T,
                "Spot R(T)": R,
                "Forward del tramo": Rf,
                "Factor descuento e^(−RT)": factor_descuento(R, T),
            }
        )
        T_prev, R_prev = T, R
    return filas


def forward_instantanea(plazos: list[float], tasas: list[float], t: float, h: float = 1e-4) -> float:
    """f(t) = R(t) + t·R'(t), con derivada numérica sobre la curva interpolada."""
    ts, _ = _ordenar(plazos, tasas)
    a = max(t - h, 1e-8)
    b = t + h
    if b > ts[-1] and a < ts[-1]:
        b = ts[-1]
    Ra, Rb = interpolar(plazos, tasas, a), interpolar(plazos, tasas, b)
    return (Rb * b - Ra * a) / (b - a)


# Curvas de ejemplo (ilustrativas, no son datos de mercado)
CURVAS_EJEMPLO = {
    "Creciente (normal)": ([0.25, 0.5, 1, 2, 3, 5], [0.040, 0.042, 0.045, 0.048, 0.050, 0.052]),
    "Invertida": ([0.25, 0.5, 1, 2, 3, 5], [0.060, 0.058, 0.055, 0.050, 0.047, 0.045]),
    "Plana": ([0.25, 0.5, 1, 2, 3, 5], [0.050, 0.050, 0.050, 0.050, 0.050, 0.050]),
    "Con joroba": ([0.25, 0.5, 1, 2, 3, 5], [0.040, 0.046, 0.052, 0.054, 0.050, 0.047]),
    "Ejemplo Hull cap. 4 (tasas forward)":([1, 2, 3, 4, 5], [0.030, 0.040, 0.046, 0.050, 0.053]),
}
