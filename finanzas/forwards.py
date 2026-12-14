"""Valorización y replicación de contratos forward (capitalización continua).

Notación del curso (Derivados I):
    S  : precio spot hoy
    K  : precio de entrega pactado
    F  : precio forward justo (el K que hace que el contrato valga 0 hoy)
    f  : valor hoy de un contrato forward largo ya existente
    r  : tasa libre de riesgo (continua)
    q  : dividend yield continuo
    T  : plazo REMANENTE al vencimiento, en años

Regla general para cualquier subyacente:
    f_largo = (F - K) * e^{-rT}
    f_corto = -f_largo
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field


@dataclass
class ResultadoForward:
    caso: str
    F: float                      # precio forward justo
    spot_neto: float              # S neto de ingresos/costos en valor presente
    f_largo: float | None = None  # valor del contrato largo dado K
    tabla_replica: list[dict] = field(default_factory=list)
    notas: list[str] = field(default_factory=list)

    @property
    def f_corto(self) -> float | None:
        return None if self.f_largo is None else -self.f_largo


def _validar(S: float, T: float) -> None:
    if S <= 0:
        raise ValueError("El precio spot S debe ser positivo.")
    if T <= 0:
        raise ValueError("El plazo T debe ser positivo.")


def valor_contrato(F: float, K: float, r: float, T: float) -> float:
    """Valor hoy de un forward largo con precio de entrega K: f = (F - K) e^{-rT}."""
    return (F - K) * math.exp(-r * T)


# --------------------------------------------------------------------------- #
# Caso 1: activo sin dividendos
# --------------------------------------------------------------------------- #
def forward_sin_dividendos(S: float, r: float, T: float, K: float | None = None) -> ResultadoForward:
    _validar(S, T)
    F = S * math.exp(r * T)
    tabla = [
        {"Operación": "Comprar 1 unidad del activo", "t = 0": -S, "t = T": "+S_T"},
        {"Operación": f"Pedir prestado S = {S:,.4f} a tasa r", "t = 0": S, "t = T": -F},
        {"Operación": "Total = forward largo sintético", "t = 0": 0.0, "t = T": f"S_T − {F:,.4f}"},
    ]
    res = ResultadoForward("Activo sin dividendos", F, S, tabla_replica=tabla)
    if K is not None:
        res.f_largo = valor_contrato(F, K, r, T)  # = S - K e^{-rT}
    return res


# --------------------------------------------------------------------------- #
# Caso 2: activo que paga dividend yield continuo q
# --------------------------------------------------------------------------- #
def forward_dividend_yield(S: float, r: float, q: float, T: float, K: float | None = None) -> ResultadoForward:
    _validar(S, T)
    unidades = math.exp(-q * T)
    spot_neto = S * unidades
    F = S * math.exp((r - q) * T)
    tabla = [
        {
            "Operación": f"Comprar e^(−qT) = {unidades:.6f} unidades y reinvertir dividendos",
            "t = 0": -spot_neto,
            "t = T": "+S_T (termina con 1 unidad)",
        },
        {"Operación": f"Pedir prestado S·e^(−qT) = {spot_neto:,.4f}", "t = 0": spot_neto, "t = T": -F},
        {"Operación": "Total = forward largo sintético", "t = 0": 0.0, "t = T": f"S_T − {F:,.4f}"},
    ]
    notas = [
        "q debe ser el dividend yield promedio del período REMANENTE (de hoy a T), "
        "no el del período original del contrato.",
    ]
    res = ResultadoForward("Activo con dividend yield (q)", F, spot_neto, tabla_replica=tabla, notas=notas)
    if K is not None:
        res.f_largo = valor_contrato(F, K, r, T)  # = S e^{-qT} - K e^{-rT}
    return res


# --------------------------------------------------------------------------- #
# Caso 3: activo con dividendos discretos conocidos
# --------------------------------------------------------------------------- #
def forward_dividendos_discretos(
    S: float,
    r: float,
    T: float,
    dividendos: list[tuple[float, float]],
    K: float | None = None,
) -> ResultadoForward:
    """dividendos: lista de (t_i en años desde hoy, monto D_i)."""
    _validar(S, T)
    notas: list[str] = []
    validos = []
    for t_i, D_i in dividendos:
        if t_i <= 0 or t_i > T:
            notas.append(f"Dividendo de {D_i} en t = {t_i} se ignora: está fuera de (0, T].")
            continue
        validos.append((t_i, D_i))

    vp = [(t_i, D_i, D_i * math.exp(-r * t_i)) for t_i, D_i in validos]
    I = sum(x[2] for x in vp)
    spot_neto = S - I
    if spot_neto <= 0:
        raise ValueError("El VP de los dividendos (I) no puede ser mayor o igual a S.")
    F = spot_neto * math.exp(r * T)

    tabla = [{"Operación": "Comprar 1 unidad del activo", "t = 0": -S, "t_i (dividendos)": "+D_i", "t = T": "+S_T"}]
    for t_i, D_i, pv in vp:
        tabla.append(
            {
                "Operación": f"Préstamo a t = {t_i:g} por VP(D) = {pv:,.4f}",
                "t = 0": pv,
                "t_i (dividendos)": f"−{D_i:,.4f} (se paga con el dividendo)",
                "t = T": 0.0,
            }
        )
    tabla.append(
        {
            "Operación": f"Préstamo a T por S − I = {spot_neto:,.4f}",
            "t = 0": spot_neto,
            "t_i (dividendos)": 0.0,
            "t = T": -F,
        }
    )
    tabla.append(
        {"Operación": "Total = forward largo sintético", "t = 0": 0.0, "t_i (dividendos)": 0.0, "t = T": f"S_T − {F:,.4f}"}
    )
    res = ResultadoForward("Activo con dividendos discretos", F, spot_neto, tabla_replica=tabla, notas=notas)
    if K is not None:
        res.f_largo = valor_contrato(F, K, r, T)  # = S - I - K e^{-rT}
    return res


# --------------------------------------------------------------------------- #
# Caso 4: commodity
# --------------------------------------------------------------------------- #
def forward_commodity(
    S: float,
    r: float,
    T: float,
    u: float = 0.0,
    y: float = 0.0,
    U: float = 0.0,
    K: float | None = None,
) -> ResultadoForward:
    """F = (S + U) e^{(r + u - y)T}

    u : costo de almacenamiento proporcional (continuo)
    U : valor presente de costos de almacenamiento fijos
    y : convenience yield (continuo)
    C.A. = y - u : beneficio neto de mantener el commodity, que se resta de r.
    """
    _validar(S, T)
    CA = y - u
    base = S + U
    F = base * math.exp((r - CA) * T)
    cota_superior = base * math.exp((r + u) * T)  # costo de carry sin convenience yield
    unidades = math.exp(u * T)

    tabla = [
        {
            "Operación": f"Comprar e^(uT) = {unidades:.6f} unidades (una fracción paga el almacenamiento)",
            "t = 0": -S * unidades,
            "t = T": "+S_T (queda 1 unidad)",
        },
    ]
    if U:
        tabla.append({"Operación": f"Pagar hoy costos fijos de almacenamiento (VP) U = {U:,.4f}", "t = 0": -U, "t = T": 0.0})
    tabla.append(
        {"Operación": f"Pedir prestado {S * unidades + U:,.4f}", "t = 0": S * unidades + U, "t = T": -cota_superior}
    )
    tabla.append(
        {"Operación": "Total (sin convenience yield)", "t = 0": 0.0, "t = T": f"S_T − {cota_superior:,.4f}"}
    )
    notas = [
        "La tabla replica el costo de carry SIN convenience yield: entrega la cota superior "
        f"F ≤ (S+U)·e^((r+u)T) = {cota_superior:,.4f}.",
        "El convenience yield y no es un flujo de caja replicable: es el beneficio implícito de tener "
        "el commodity físico. Por eso, para commodities de consumo, sólo se cumple la cota superior "
        "(el arbitraje inverso exige vender el físico, y quien lo usa no quiere hacerlo).",
    ]
    res = ResultadoForward("Commodity", F, base, tabla_replica=tabla, notas=notas)
    if K is not None:
        res.f_largo = valor_contrato(F, K, r, T)
    return res


def convenience_yield_implicito(F_mercado: float, S: float, r: float, T: float, u: float = 0.0, U: float = 0.0) -> float:
    """Despeja y de F = (S+U) e^{(r+u-y)T}."""
    _validar(S, T)
    return r + u - math.log(F_mercado / (S + U)) / T


# --------------------------------------------------------------------------- #
# Arbitraje
# --------------------------------------------------------------------------- #
def analizar_arbitraje(F_mercado: float, F_teorico: float, r: float, T: float, es_consumo: bool = False) -> dict:
    """Detecta arbitraje entre el forward de mercado y el teórico."""
    dif = F_mercado - F_teorico
    if abs(dif) < 1e-9:
        return {"hay_arbitraje": False, "estrategia": "Sin arbitraje: F de mercado = F teórico.", "ganancia_T": 0.0, "ganancia_VP": 0.0}
    if dif > 0:
        estrategia = (
            "Cash-and-carry: VENDER el forward de mercado, COMPRAR el activo hoy financiado con deuda "
            "(la réplica del forward largo). Al vencimiento entregas el activo a F de mercado y pagas la deuda."
        )
        factible = True
    else:
        estrategia = (
            "Cash-and-carry inverso: COMPRAR el forward de mercado, VENDER CORTO el activo hoy e invertir "
            "lo recibido a r. Al vencimiento recibes el activo a F de mercado y cierras la venta corta."
        )
        factible = not es_consumo
    out = {
        "hay_arbitraje": factible,
        "estrategia": estrategia,
        "ganancia_T": abs(dif),
        "ganancia_VP": abs(dif) * math.exp(-r * T),
    }
    if not factible:
        out["estrategia"] += (
            " En un commodity de consumo esta estrategia normalmente NO es ejecutable: la diferencia "
            "se explica por el convenience yield."
        )
    return out


def curva_F_vs_plazo(funcion, plazos: list[float], **kwargs) -> list[float]:
    """Evalúa F para distintos plazos manteniendo el resto de los parámetros."""
    salida = []
    for T in plazos:
        try:
            salida.append(funcion(T=T, **kwargs).F)
        except ValueError:
            salida.append(float("nan"))
    return salida
