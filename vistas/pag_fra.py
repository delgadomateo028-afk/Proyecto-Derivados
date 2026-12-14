import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from finanzas import convenciones as cv
from finanzas import fra
from finanzas import tasas as ts
from vistas.graficos import SERIE, estilo
from vistas.widgets import clave, latex_factor, selector_convencion

st.title("Valorización de un FRA")
st.caption(
    "Nocional L, tasa fija R_K, período [T1, T2]. La tasa variable R_M se observa en T1. "
    "T1 y T2 se miden desde HOY (fecha de valorización), en años."
)

# ----------------------------- Contrato ----------------------------- #
st.subheader("Tu posición")
posicion = st.radio("Posición", [fra.PAGA_FIJA, fra.RECIBE_FIJA], horizontal=True, key=clave("fra_pos", fra.PAGA_FIJA))
conv_fra, m_fra = selector_convencion(
    "Convención de la tasa del FRA (R_K y R_M)",
    key="conv_fra",
    default=cv.SIMPLE,
    ayuda="En el mercado los FRA se cotizan con tasa simple del período (ej. Act/360).",
)
c1, c2, c3, c4 = st.columns(4)
L = c1.number_input("Nocional L", min_value=1.0, key=clave("fra_L", 100_000_000.0), step=1_000_000.0, format="%.0f")
R_K = c2.number_input(f"Tasa fija R_K (% {cv.nombre(conv_fra, m_fra)})", step=0.05, format="%.4f", key=clave("fra_RK", 5.80)) / 100
T1 = c3.number_input("T1: inicio del período (años)", min_value=0.0, key=clave("fra_T1", 1.5), step=0.25, format="%.4f")
T2 = c4.number_input("T2: fin del período (años)", min_value=0.0001, key=clave("fra_T2", 2.0), step=0.25, format="%.4f")

if T2 <= T1:
    st.error("T2 debe ser mayor que T1.")
    st.stop()

# ----------------------------- Tasas de mercado ----------------------------- #
st.subheader("Tasas spot de hoy (cero cupón)")
hay_curva = "curva" in st.session_state
fuente = st.radio(
    "¿De dónde saco R1 y R2?",
    ["Ingresarlas a mano", "Interpolar desde la curva de la página de tasas forward"],
    horizontal=True,
    key=clave("fra_fuente", "Ingresarlas a mano"),
)
if fuente.startswith("Interpolar"):
    if not hay_curva:
        st.warning("Primero abre la página «Tasas forward desde la curva spot» para definir una curva.")
        st.stop()
    plazos, tasas, conv_spot, m_spot = st.session_state["curva"]
    R1 = ts.interpolar(plazos, tasas, T1) if T1 > 0 else 0.0
    R2 = ts.interpolar(plazos, tasas, T2)
    st.caption(
        f"R1 = R({T1:g}) = {R1*100:.4f} %   ·   R2 = R({T2:g}) = {R2*100:.4f} %   "
        f"(interpolación lineal; la curva está en convención {cv.nombre(conv_spot, m_spot)})"
    )
else:
    conv_spot, m_spot = selector_convencion("Convención de R1 y R2", key="conv_spot_fra")
    k1, k2 = st.columns(2)
    R1 = k1.number_input("R1: tasa spot a T1 (%)", key=clave("fra_R1", 5.00), step=0.05, format="%.4f", disabled=T1 == 0) / 100
    R2 = k2.number_input("R2: tasa spot a T2 (%)", key=clave("fra_R2", 5.30), step=0.05, format="%.4f") / 100

try:
    res = fra.valorizar_fra(L, R_K, T1, T2, R1, R2, posicion, conv_spot, m_spot, conv_fra, m_fra)
except ValueError as e:
    st.error(str(e))
    st.stop()

# ----------------------------- Resultados ----------------------------- #
st.subheader("Resultado")
m1, m2, m3 = st.columns(3)
m1.metric(f"Tasa forward R_F ({cv.nombre(conv_fra, m_fra)})", f"{res.R_F*100:.4f} %")
m2.metric("Valor de tu posición", f"{res.valor:,.2f}")
m3.metric("R_K − R_F", f"{(R_K - res.R_F)*1e4:+.1f} pb")

if res.valor > 0:
    st.success("Tu posición tiene valor positivo: la tasa fija que pactaste te favorece frente a la forward de hoy.")
elif res.valor < 0:
    st.error("Tu posición tiene valor negativo: la tasa fija que pactaste te perjudica frente a la forward de hoy.")

AK, AF = latex_factor("R_K", r"\tau", conv_fra, m_fra), latex_factor("R_F", r"\tau", conv_fra, m_fra)
st.latex(
    rf"V_{{\text{{recibe fija}}}} = L\left[\left({AK} - 1\right) - \left({AF} - 1\right)\right]P_2"
    rf"= L\left[{AK} - {AF}\right]P_2"
)
st.caption(
    f"τ = {res.tau:g} · P1 = {res.P1:.6f} · P2 = {res.P2:.6f} · "
    f"A(R_F, τ) = P1 / P2 = {res.P1 / res.P2:.6f}. "
    "Los «−1» de los intereses fijo y variable corresponden al mismo nocional, por eso se cancelan."
)
if conv_fra == cv.SIMPLE:
    st.caption("Con tasa simple, A(R, τ) = 1 + R·τ y la fórmula queda en la forma de Hull: V = L·(R_K − R_F)·τ·P2.")

st.markdown("**La misma tasa forward en cada convención** (para el período τ)")
st.dataframe(
    pd.DataFrame(
        {"Convención": list(res.R_F_equivalentes), "R_F": [f"{v*100:.4f} %" for v in res.R_F_equivalentes.values()]}
    ),
    hide_index=True,
)
st.caption("Son la misma tasa: todas producen el factor P1 / P2. Por eso R_K solo se puede comparar con la R_F de su misma convención.")

# ----------------------------- Réplica ----------------------------- #
st.subheader("Réplica con bonos cero cupón")
s = res.signo
etiqueta = "recibe" if s == 1 else "paga"
tabla = pd.DataFrame(
    [
        {
            "Instrumento": f"{'Prestar' if s == 1 else 'Pedir prestado'} L en T1",
            "Flujo en T1": s * res.flujo_T1,
            "Flujo en T2": 0.0,
            "VP hoy": s * res.vp_flujo_T1,
        },
        {
            "Instrumento": f"{'Recibir' if s == 1 else 'Pagar'} L·A(R_K, τ) en T2",
            "Flujo en T1": 0.0,
            "Flujo en T2": s * res.flujo_T2,
            "VP hoy": s * res.vp_flujo_T2,
        },
        {"Instrumento": "Total = valor del FRA", "Flujo en T1": s * res.flujo_T1, "Flujo en T2": s * res.flujo_T2, "VP hoy": res.valor},
    ]
)
st.dataframe(
    tabla.style.format({"Flujo en T1": "{:,.2f}", "Flujo en T2": "{:,.2f}", "VP hoy": "{:,.2f}"}),
    hide_index=True,
    width="stretch",
)
st.caption(
    f"Quien {etiqueta} la fija queda, en términos económicos, "
    f"{'prestando' if s == 1 else 'endeudándose'} L entre T1 y T2 a la tasa R_K. "
    "El flujo de T1 se descuenta con P1 y el de T2 con P2."
)

# ----------------------------- Gráficos ----------------------------- #
st.subheader("Sensibilidad")
g1, g2 = st.columns(2)

with g1:
    RM = np.linspace(max(res.R_F - 0.03, -0.01), res.R_F + 0.03, 121)
    liq_T1 = [fra.liquidacion(L, R_K, x, res.tau, posicion, True, conv_fra, m_fra) for x in RM]
    liq_T2 = [fra.liquidacion(L, R_K, x, res.tau, posicion, False, conv_fra, m_fra) for x in RM]
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=RM * 100, y=liq_T2, name="Pago en T2", line=dict(color=SERIE[0]),
                             hovertemplate="%{y:,.0f}<extra>Pago en T2</extra>"))
    fig.add_trace(go.Scatter(x=RM * 100, y=liq_T1, name="Liquidado en T1 (descontado a R_M)", line=dict(color=SERIE[1]),
                             hovertemplate="%{y:,.0f}<extra>Liquidado en T1</extra>"))
    fig.add_hline(y=0, line=dict(color="gray", width=1))
    fig.add_vline(x=R_K * 100, line=dict(color="gray", dash="dot", width=1), annotation_text="R_K")
    estilo(fig, f"Tasa de mercado en T1, R_M (% {cv.nombre(conv_fra, m_fra)})", "Pago")
    st.markdown("**Pago del FRA según R_M**")
    st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})

with g2:
    shifts = np.linspace(-200, 200, 81)  # puntos base
    valores = [
        fra.valorizar_fra(L, R_K, T1, T2, R1 + d / 1e4, R2 + d / 1e4, posicion, conv_spot, m_spot, conv_fra, m_fra).valor
        for d in shifts
    ]
    fig2 = go.Figure()
    fig2.add_trace(go.Scatter(x=shifts, y=valores, name="Valor del FRA", line=dict(color=SERIE[0]),
                              hovertemplate="%{x:+.0f} pb → %{y:,.0f}<extra></extra>"))
    fig2.add_trace(go.Scatter(x=[0], y=[res.valor], mode="markers", name="Hoy",
                              marker=dict(size=10, color=SERIE[0], line=dict(color="white", width=2))))
    fig2.add_hline(y=0, line=dict(color="gray", width=1))
    estilo(fig2, "Desplazamiento paralelo de la curva spot (pb)", "Valor hoy")
    fig2.update_layout(showlegend=False)
    st.markdown("**Valor ante un shock paralelo de tasas**")
    st.plotly_chart(fig2, width="stretch", config={"displayModeBar": False})

st.caption("Quien paga fija gana cuando las tasas suben, porque sube la forward R_F contra la que se compara R_K.")
