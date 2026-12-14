"""Valorización de opciones: Black-Scholes-Merton y árbol binomial (Cox-Ross-Rubinstein).

Notación (Hull):
    S  : precio spot hoy          K : precio de ejercicio        T : plazo en años
    r  : tasa libre de riesgo (continua)                         σ : volatilidad anual
    q  : dividend yield continuo (en divisas, la tasa extranjera r_f; en futuros, q = r)
    c, p : call y put europeas    C, P : call y put americanas

Dividendos discretos (Hull): se trabaja con S* = S − VP(dividendos dentro de la vida de la opción),
y en el árbol el precio de cada nodo es S*_nodo + VP en ese nodo de los dividendos que faltan.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np

CALL, PUT = "Call", "Put"
EUROPEA, AMERICANA = "Europea", "Americana"


# --------------------------------------------------------------------------- #
# Utilidades
# --------------------------------------------------------------------------- #
def N(x: float) -> float:
    """Distribución normal estándar acumulada."""
    return 0.5 * (1 + math.erf(x / math.sqrt(2)))


def n_pdf(x: float) -> float:
    return math.exp(-0.5 * x * x) / math.sqrt(2 * math.pi)


def vp_dividendos(dividendos: list[tuple[float, float]], r: float, T: float, desde: float = 0.0) -> float:
    """VP, en t = desde, de los dividendos con fecha en [desde, T].

    Un nodo que cae justo en la fecha de un dividendo se trata como "justo antes" del pago
    (precio con dividendo), que es el momento en que puede convenir ejercer una call americana.
    """
    tol = 1e-9
    return sum(D * math.exp(-r * (t - desde)) for t, D in dividendos if desde - tol <= t <= T + tol and t > 0)


def _validar(S: float, K: float, T: float, sigma: float) -> None:
    if S <= 0 or K <= 0:
        raise ValueError("S y K deben ser positivos.")
    if T <= 0:
        raise ValueError("El plazo T debe ser positivo.")
    if sigma <= 0:
        raise ValueError("La volatilidad σ debe ser positiva.")


# --------------------------------------------------------------------------- #
# Black-Scholes-Merton (europeas)
# --------------------------------------------------------------------------- #
@dataclass
class ResultadoBSM:
    precio: float
    d1: float
    d2: float
    N_d1: float
    N_d2: float
    S_ajustado: float  # S neto de dividendos discretos
    griegas: dict


def bsm(
    S: float,
    K: float,
    T: float,
    r: float,
    sigma: float,
    q: float = 0.0,
    tipo: str = CALL,
    dividendos: list[tuple[float, float]] | None = None,
) -> ResultadoBSM:
    _validar(S, K, T, sigma)
    S_aj = S - vp_dividendos(dividendos or [], r, T)
    if S_aj <= 0:
        raise ValueError("El VP de los dividendos no puede ser mayor que S.")
    raiz = sigma * math.sqrt(T)
    d1 = (math.log(S_aj / K) + (r - q + sigma**2 / 2) * T) / raiz
    d2 = d1 - raiz
    eq, er = math.exp(-q * T), math.exp(-r * T)
    if tipo == CALL:
        precio = S_aj * eq * N(d1) - K * er * N(d2)
        delta = eq * N(d1)
        theta = -S_aj * n_pdf(d1) * sigma * eq / (2 * math.sqrt(T)) + q * S_aj * N(d1) * eq - r * K * er * N(d2)
        rho = K * T * er * N(d2)
    else:
        precio = K * er * N(-d2) - S_aj * eq * N(-d1)
        delta = eq * (N(d1) - 1)
        theta = -S_aj * n_pdf(d1) * sigma * eq / (2 * math.sqrt(T)) - q * S_aj * N(-d1) * eq + r * K * er * N(-d2)
        rho = -K * T * er * N(-d2)
    gamma = n_pdf(d1) * eq / (S_aj * raiz)
    vega = S_aj * math.sqrt(T) * n_pdf(d1) * eq
    griegas = {
        "Delta": delta,
        "Gamma": gamma,
        "Vega (por 1 % de σ)": vega / 100,
        "Theta (por día)": theta / 365,
        "Rho (por 1 % de r)": rho / 100,
    }
    return ResultadoBSM(precio, d1, d2, N(d1), N(d2), S_aj, griegas)


# --------------------------------------------------------------------------- #
# Árbol binomial CRR (europeas y americanas)
# --------------------------------------------------------------------------- #
@dataclass
class ResultadoBinomial:
    precio: float
    u: float
    d: float
    p: float
    dt: float
    griegas: dict
    arbol_S: list[np.ndarray] = field(default_factory=list)       # precios del activo por paso
    arbol_V: list[np.ndarray] = field(default_factory=list)       # valor de la opción por paso
    arbol_ejercicio: list[np.ndarray] = field(default_factory=list)  # True donde conviene ejercer


def binomial(
    S: float,
    K: float,
    T: float,
    r: float,
    sigma: float,
    n: int = 100,
    q: float = 0.0,
    tipo: str = CALL,
    estilo: str = EUROPEA,
    dividendos: list[tuple[float, float]] | None = None,
    guardar_arbol: bool = False,
) -> ResultadoBinomial:
    _validar(S, K, T, sigma)
    if n < 1:
        raise ValueError("El árbol necesita al menos 1 paso.")
    divs = dividendos or []
    dt = T / n
    u = math.exp(sigma * math.sqrt(dt))
    d = 1 / u
    a = math.exp((r - q) * dt)
    p = (a - d) / (u - d)
    if not 0 < p < 1:
        raise ValueError(f"Probabilidad neutral al riesgo fuera de (0, 1): p = {p:.4f}. Aumenta los pasos o revisa σ.")
    desc = math.exp(-r * dt)

    S_estrella = S - vp_dividendos(divs, r, T)
    if S_estrella <= 0:
        raise ValueError("El VP de los dividendos no puede ser mayor que S.")

    def precios(i: int) -> np.ndarray:
        j = np.arange(i + 1)
        base = S_estrella * u ** (i - 2 * j)  # j = número de bajadas
        return base + vp_dividendos(divs, r, T, desde=i * dt)

    def ejercicio(St: np.ndarray) -> np.ndarray:
        return np.maximum(St - K, 0.0) if tipo == CALL else np.maximum(K - St, 0.0)

    ST = precios(n)
    V = ejercicio(ST)
    arbol_S, arbol_V, arbol_ex = [], [], []
    if guardar_arbol:
        arbol_S.append(ST)
        arbol_V.append(V.copy())
        arbol_ex.append(V > 0)
    guardados = {n: (ST.copy(), V.copy())} if n <= 2 else {}
    for i in range(n - 1, -1, -1):
        cont = desc * (p * V[:-1] + (1 - p) * V[1:])
        Si = precios(i)
        if estilo == AMERICANA:
            inmediato = ejercicio(Si)
            ex = inmediato > cont + 1e-12
            V = np.where(ex, inmediato, cont)
        else:
            ex = np.zeros(i + 1, dtype=bool)
            V = cont
        if i <= 2:
            guardados[i] = (Si.copy(), V.copy())
        if guardar_arbol:
            arbol_S.append(Si)
            arbol_V.append(V.copy())
            arbol_ex.append(ex)

    griegas = {}
    if n >= 2:
        (S1, V1), (S2, V2) = guardados[1], guardados[2]
        delta = (V1[0] - V1[1]) / (S1[0] - S1[1])
        delta_u = (V2[0] - V2[1]) / (S2[0] - S2[1])
        delta_d = (V2[1] - V2[2]) / (S2[1] - S2[2])
        gamma = (delta_u - delta_d) / (0.5 * (S2[0] - S2[2]))
        theta = (V2[1] - V[0]) / (2 * dt)
        griegas = {"Delta": delta, "Gamma": gamma, "Theta (por día)": theta / 365}

    if guardar_arbol:
        arbol_S.reverse()
        arbol_V.reverse()
        arbol_ex.reverse()
    return ResultadoBinomial(float(V[0]), u, d, p, dt, griegas, arbol_S, arbol_V, arbol_ex)


def convergencia(pasos: list[int], **kwargs) -> list[float]:
    return [binomial(n=k, **kwargs).precio for k in pasos]


# --------------------------------------------------------------------------- #
# Volatilidad implícita y paridad put-call
# --------------------------------------------------------------------------- #
def cotas(S: float, K: float, T: float, r: float, q: float = 0.0, tipo: str = CALL, dividendos=None) -> tuple[float, float]:
    """Cotas de no arbitraje para una opción europea."""
    S_aj = (S - vp_dividendos(dividendos or [], r, T)) * math.exp(-q * T)
    VK = K * math.exp(-r * T)
    if tipo == CALL:
        return max(S_aj - VK, 0.0), S_aj
    return max(VK - S_aj, 0.0), VK


def vol_implicita(
    precio: float, S: float, K: float, T: float, r: float, q: float = 0.0, tipo: str = CALL, dividendos=None
) -> float:
    """σ tal que BSM = precio de mercado (Newton-Raphson con respaldo de bisección)."""
    lo_c, hi_c = cotas(S, K, T, r, q, tipo, dividendos)
    if not lo_c < precio < hi_c:
        raise ValueError(f"El precio debe estar entre las cotas de no arbitraje ({lo_c:.4f}, {hi_c:.4f}).")

    def f(s):
        return bsm(S, K, T, r, s, q, tipo, dividendos).precio - precio

    sigma = 0.3
    for _ in range(50):
        res = bsm(S, K, T, r, sigma, q, tipo, dividendos)
        vega = res.griegas["Vega (por 1 % de σ)"] * 100
        if vega < 1e-8:
            break
        nuevo = sigma - (res.precio - precio) / vega
        if not 1e-4 < nuevo < 5:
            break
        if abs(nuevo - sigma) < 1e-10:
            return nuevo
        sigma = nuevo
    lo, hi = 1e-4, 5.0
    for _ in range(200):
        mid = (lo + hi) / 2
        if f(mid) > 0:
            hi = mid
        else:
            lo = mid
    return (lo + hi) / 2


def paridad_put_call(
    c: float, p: float, S: float, K: float, T: float, r: float, q: float = 0.0, dividendos=None
) -> dict:
    """c + K·e^(−rT) = p + S·e^(−qT) − VP(div)."""
    D = vp_dividendos(dividendos or [], r, T)
    S_aj = (S - D) * math.exp(-q * T)
    izq = c + K * math.exp(-r * T)
    der = p + S_aj
    dif = izq - der
    if abs(dif) < 1e-6:
        estrategia = "Se cumple la paridad: no hay arbitraje."
    elif dif > 0:
        estrategia = (
            "c + K·e^(−rT) > p + S: el lado de la call está caro. VENDER la call, COMPRAR la put, "
            "COMPRAR el activo y pedir prestado K·e^(−rT). Al vencimiento la posición se cierra en 0."
        )
    else:
        estrategia = (
            "c + K·e^(−rT) < p + S: el lado de la put está caro. COMPRAR la call, VENDER la put, "
            "VENDER CORTO el activo e invertir K·e^(−rT). Al vencimiento la posición se cierra en 0."
        )
    if D > 0 and abs(dif) >= 1e-6:
        if dif > 0:
            estrategia += (
                f" Dividendos: como tienes la acción, los recibes; úsalos para pagar la parte del préstamo que vence en "
                f"cada fecha de dividendo (en total pides prestado K·e^(−rT) + VP(div) = {K * math.exp(-r * T) + D:,.4f})."
            )
        else:
            estrategia += (
                f" Dividendos: como vendiste corto la acción, debes pagarlos tú; invierte hoy VP(div) = {D:,.4f} "
                f"en depósitos que venzan en cada fecha de dividendo."
            )
    return {"izquierda": izq, "derecha": der, "diferencia": dif, "ganancia_hoy": abs(dif), "estrategia": estrategia, "vp_div": D}


def pago(ST: np.ndarray, K: float, tipo: str = CALL) -> np.ndarray:
    return np.maximum(ST - K, 0.0) if tipo == CALL else np.maximum(K - ST, 0.0)
