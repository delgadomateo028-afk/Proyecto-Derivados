"""Valorización de un FRA (Forward Rate Agreement) con capitalización continua.

Contrato: sobre un nocional L, para el período [T1, T2] (τ = T2 − T1), una parte
paga la tasa fija R_K y la otra la tasa de mercado R_M que se observa en T1.

Pago en T2 para quien RECIBE la fija (posición "vendedora"/prestamista):
    L · (e^{R_K·τ} − e^{R_M·τ})

Valor hoy (réplica exacta con bonos cero cupón):
    V_recibe_fija = L·e^{R_K·τ}·e^{−R2·T2} − L·e^{−R1·T1}
                  = L·(e^{R_K·τ} − e^{R_F·τ})·e^{−R2·T2}
    V_paga_fija   = −V_recibe_fija

Aproximación lineal de Hull (correcta si las tasas se expresan con capitalización τ):
    V ≈ L·(R_K − R_F)·τ·e^{−R2·T2}
"""
from __future__ import annotations

import math
from dataclasses import dataclass

from .tasas import forward_entre

PAGA_FIJA = "Paga fija / recibe variable (comprador, largo)"
RECIBE_FIJA = "Recibe fija / paga variable (vendedor, corto)"


@dataclass
class ResultadoFRA:
    R_F: float
    tau: float
    valor: float
    valor_aprox_hull: float
    flujo_T1: float           # flujo (en T1) de la réplica, visto por quien recibe la fija
    flujo_T2: float           # flujo (en T2) de la réplica, visto por quien recibe la fija
    vp_flujo_T1: float
    vp_flujo_T2: float
    signo: int                # +1 recibe fija, −1 paga fija


def valorizar_fra(
    L: float,
    R_K: float,
    T1: float,
    T2: float,
    R1: float,
    R2: float,
    posicion: str = PAGA_FIJA,
) -> ResultadoFRA:
    if L <= 0:
        raise ValueError("El nocional L debe ser positivo.")
    if T1 < 0 or T2 <= T1:
        raise ValueError("Se requiere 0 ≤ T1 < T2.")
    tau = T2 - T1
    R_F = forward_entre(R1, T1, R2, T2) if T1 > 0 else R2
    signo = 1 if posicion == RECIBE_FIJA else -1

    flujo_T1 = -L
    flujo_T2 = L * math.exp(R_K * tau)
    vp1 = flujo_T1 * math.exp(-R1 * T1)
    vp2 = flujo_T2 * math.exp(-R2 * T2)
    v_recibe = vp1 + vp2
    aprox = L * (R_K - R_F) * tau * math.exp(-R2 * T2)

    return ResultadoFRA(
        R_F=R_F,
        tau=tau,
        valor=signo * v_recibe,
        valor_aprox_hull=signo * aprox,
        flujo_T1=flujo_T1,
        flujo_T2=flujo_T2,
        vp_flujo_T1=vp1,
        vp_flujo_T2=vp2,
        signo=signo,
    )


def tasa_fra_justa(R1: float, T1: float, R2: float, T2: float) -> float:
    """R_K que hace V = 0: la tasa forward."""
    return forward_entre(R1, T1, R2, T2) if T1 > 0 else R2


def liquidacion(L: float, R_K: float, R_M: float, tau: float, posicion: str = PAGA_FIJA, en_T1: bool = True) -> float:
    """Pago del FRA una vez conocida R_M (en T1).

    en_T1=True: liquidación anticipada en T1 (práctica de mercado), descontando el pago de T2 a R_M.
    """
    pago_T2_recibe = L * (math.exp(R_K * tau) - math.exp(R_M * tau))
    signo = 1 if posicion == RECIBE_FIJA else -1
    pago = signo * pago_T2_recibe
    return pago * math.exp(-R_M * tau) if en_T1 else pago
