"""Valorización de un FRA (Forward Rate Agreement) en cualquier convención de tasas.

Contrato: sobre un nocional L, para el período [T1, T2] (τ = T2 − T1), una parte
paga la tasa fija R_K y la otra la tasa de mercado R_M que se observa en T1.
Sea A(R, τ) el factor de capitalización de la convención del FRA:
    simple: 1 + R·τ      compuesta: (1 + R/m)^(m·τ)      continua: e^(R·τ)

Pago en T2 para quien RECIBE la fija (posición vendedora/prestamista):
    L·[A(R_K, τ) − 1] − L·[A(R_M, τ) − 1] = L·[A(R_K, τ) − A(R_M, τ)]
    (los "−1" son el mismo nocional y se cancelan)

Réplica con bonos cero cupón (P1 = factor de descuento a T1, P2 = a T2):
    V_recibe_fija = L·A(R_K, τ)·P2 − L·P1
                  = L·[A(R_K, τ) − A(R_F, τ)]·P2,   con A(R_F, τ) = P1 / P2
    V_paga_fija   = −V_recibe_fija

Con tasas SIMPLES, A(R, τ) = 1 + R·τ y la fórmula queda en la forma de Hull:
    V = L·(R_K − R_F)·τ·P2
"""
from __future__ import annotations

from dataclasses import dataclass

from . import convenciones as cv

PAGA_FIJA = "Paga fija / recibe variable (comprador, largo)"
RECIBE_FIJA = "Recibe fija / paga variable (vendedor, corto)"


@dataclass
class ResultadoFRA:
    R_F: float                # tasa forward en la convención del FRA
    tau: float
    P1: float                 # factor de descuento a T1
    P2: float                 # factor de descuento a T2
    valor: float
    flujo_T1: float           # flujo de la réplica (visto por quien recibe la fija)
    flujo_T2: float
    vp_flujo_T1: float
    vp_flujo_T2: float
    signo: int                # +1 recibe fija, −1 paga fija
    R_F_equivalentes: dict    # R_F expresada en las otras convenciones


def valorizar_fra(
    L: float,
    R_K: float,
    T1: float,
    T2: float,
    R1: float,
    R2: float,
    posicion: str = PAGA_FIJA,
    conv_spot: str = cv.CONTINUA,
    m_spot: int = 1,
    conv_fra: str = cv.CONTINUA,
    m_fra: int = 1,
) -> ResultadoFRA:
    """R1, R2: tasas spot (cero cupón) a T1 y T2 en conv_spot.
    R_K: tasa fija del FRA en conv_fra (para el período τ)."""
    if L <= 0:
        raise ValueError("El nocional L debe ser positivo.")
    if T1 < 0 or T2 <= T1:
        raise ValueError("Se requiere 0 ≤ T1 < T2.")
    tau = T2 - T1
    P1 = cv.descuento(R1, T1, conv_spot, m_spot)
    P2 = cv.descuento(R2, T2, conv_spot, m_spot)
    A_F = P1 / P2
    R_F = cv.tasa_desde_factor(A_F, tau, conv_fra, m_fra)
    signo = 1 if posicion == RECIBE_FIJA else -1

    flujo_T1 = -L
    flujo_T2 = L * cv.factor(R_K, tau, conv_fra, m_fra)
    vp1 = flujo_T1 * P1
    vp2 = flujo_T2 * P2

    equivalentes = {
        "Simple": cv.tasa_desde_factor(A_F, tau, cv.SIMPLE),
        f"Compuesta (m = {m_fra})": cv.tasa_desde_factor(A_F, tau, cv.COMPUESTA, m_fra),
        "Continua": cv.tasa_desde_factor(A_F, tau, cv.CONTINUA),
    }
    return ResultadoFRA(
        R_F=R_F,
        tau=tau,
        P1=P1,
        P2=P2,
        valor=signo * (vp1 + vp2),
        flujo_T1=flujo_T1,
        flujo_T2=flujo_T2,
        vp_flujo_T1=vp1,
        vp_flujo_T2=vp2,
        signo=signo,
        R_F_equivalentes=equivalentes,
    )


def liquidacion(
    L: float,
    R_K: float,
    R_M: float,
    tau: float,
    posicion: str = PAGA_FIJA,
    en_T1: bool = True,
    conv: str = cv.CONTINUA,
    m: int = 1,
) -> float:
    """Pago del FRA una vez conocida R_M (en T1), con R_K y R_M en la misma convención.

    en_T1=True: liquidación anticipada en T1 (práctica de mercado), descontando el pago de T2 a R_M.
    """
    A_K = cv.factor(R_K, tau, conv, m)
    A_M = cv.factor(R_M, tau, conv, m)
    signo = 1 if posicion == RECIBE_FIJA else -1
    pago = signo * L * (A_K - A_M)
    return pago / A_M if en_T1 else pago
