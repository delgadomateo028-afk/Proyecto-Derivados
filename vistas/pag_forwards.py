import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from finanzas import forwards as fw
from vistas.graficos import SERIE, estilo
from vistas.widgets import clave, editor_persistente

st.title("Forwards: valorización y réplica")

CASOS = [
    "Activo sin dividendos",
    "Activo con dividend yield (q)",
    "Activo con dividendos discretos",
    "Commodity",
]
caso = st.radio("Tipo de subyacente", CASOS, horizontal=True, key=clave("fw_caso", CASOS[0]))

# ----------------------------- Parámetros ----------------------------- #
st.subheader("Parámetros")
c1, c2, c3 = st.columns(3)
S = c1.number_input("Precio spot S", min_value=0.0001, step=1.0, format="%.4f", key=clave("fw_S", 100.0))
r = c2.number_input("Tasa libre de riesgo r (% continua)", key=clave("fw_r", 5.0), step=0.25, format="%.4f") / 100
T = c3.number_input("Plazo remanente T (años)", min_value=0.0001, key=clave("fw_T", 1.0), step=0.25, format="%.4f")

kwargs: dict = {}
if caso == CASOS[1]:
    q = st.number_input("Dividend yield q (% continuo, del período remanente)", key=clave("fw_q", 2.0), step=0.25, format="%.4f") / 100
    kwargs = {"q": q}
elif caso == CASOS[2]:
    st.markdown("**Dividendos** (t en años desde hoy). Edita, agrega o borra filas.")
    df_div = editor_persistente(
        "dividendos",
        pd.DataFrame({"t (años)": [0.25, 0.75], "Monto D": [1.0, 1.0]}),
        num_rows="dynamic",
        width="stretch",
    )
    divs = [
        (float(t), float(d))
        for t, d in zip(df_div["t (años)"], df_div["Monto D"])
        if pd.notna(t) and pd.notna(d)
    ]
    kwargs = {"dividendos": divs}
elif caso == CASOS[3]:
    k1, k2, k3 = st.columns(3)
    u = k1.number_input("Almacenamiento proporcional u (% continuo)", key=clave("fw_u", 1.0), step=0.25, format="%.4f") / 100
    U = k2.number_input("Almacenamiento fijo en VP (U)", min_value=0.0, key=clave("fw_U", 0.0), step=0.5, format="%.4f")
    y = k3.number_input("Convenience yield y (% continuo)", key=clave("fw_y", 0.0), step=0.25, format="%.4f") / 100
    es_consumo = st.toggle("Es un commodity de consumo (no de inversión)", key=clave("fw_consumo", True))
    kwargs = {"u": u, "U": U, "y": y}

funciones = {
    CASOS[0]: fw.forward_sin_dividendos,
    CASOS[1]: fw.forward_dividend_yield,
    CASOS[2]: fw.forward_dividendos_discretos,
    CASOS[3]: fw.forward_commodity,
}
funcion = funciones[caso]

st.markdown("**Contrato existente (opcional).** Para valorizar un forward pactado antes, ingresa su K.")
v1, v2 = st.columns(2)
usar_K = v1.toggle("Tengo un contrato con precio de entrega K", key=clave("fw_usarK", True))
K = v2.number_input("Precio de entrega K", key=clave("fw_K", 100.0), step=1.0, format="%.4f", disabled=not usar_K)

try:
    res = funcion(S=S, r=r, T=T, K=K if usar_K else None, **kwargs)
except ValueError as e:
    st.error(str(e))
    st.stop()

for nota in res.notas:
    st.info(nota)

# ----------------------------- Resultados ----------------------------- #
st.subheader("Resultados")
m1, m2, m3, m4 = st.columns(4)
m1.metric("Precio forward justo F", f"{res.F:,.4f}")
etiqueta_neto = {
    CASOS[0]: "S",
    CASOS[1]: "S·e^(−qT)",
    CASOS[2]: "S − I",
    CASOS[3]: "S + U",
}[caso]
m2.metric(f"Spot ajustado ({etiqueta_neto})", f"{res.spot_neto:,.4f}")
if res.f_largo is not None:
    m3.metric("Valor f — posición larga", f"{res.f_largo:,.4f}")
    m4.metric("Valor f — posición corta", f"{res.f_corto:,.4f}")
if caso == CASOS[2]:
    st.caption(f"I = VP de los dividendos dentro del plazo = {S - res.spot_neto:,.4f}")
if caso == CASOS[3]:
    st.caption(f"C.A. = y − u = {(kwargs['y'] - kwargs['u']) * 100:.4f} %")

st.markdown("**Tabla de réplica de un forward largo** (cash-and-carry)")
tabla_rep = pd.DataFrame(res.tabla_replica).map(lambda v: f"{v:,.4f}" if isinstance(v, (int, float)) else v)
st.dataframe(tabla_rep, hide_index=True, width="stretch")
st.caption(
    "La réplica cuesta 0 hoy y entrega S_T − F en T. Si el contrato tiene K ≠ F, su valor es la diferencia "
    "en valor presente: f = (F − K)·e^(−rT)."
)

# ----------------------------- Arbitraje ----------------------------- #
with st.expander("Detectar arbitraje con un F de mercado", expanded=False):
    F_mkt = st.number_input("F observado en el mercado", format="%.4f", key=clave("fw_Fmkt", round(res.F * 1.01, 4)))
    out = fw.analizar_arbitraje(F_mkt, res.F, r, T, es_consumo=(caso == CASOS[3] and es_consumo))
    if out["ganancia_T"] == 0:
        st.success(out["estrategia"])
    else:
        (st.warning if out["hay_arbitraje"] else st.info)(out["estrategia"])
        a1, a2 = st.columns(2)
        a1.metric("Ganancia por unidad en T", f"{out['ganancia_T']:,.4f}")
        a2.metric("Ganancia en valor presente", f"{out['ganancia_VP']:,.4f}")
    if caso == CASOS[3]:
        y_imp = fw.convenience_yield_implicito(F_mkt, S, r, T, u=kwargs["u"], U=kwargs["U"])
        st.caption(f"Convenience yield implícito en el F de mercado: y = {y_imp * 100:.4f} %")

# ----------------------------- Gráficos ----------------------------- #
st.subheader("Gráficos")
g1, g2 = st.columns(2)

with g1:
    plazos = np.linspace(max(T / 50, 0.01), max(2 * T, 1.0), 80)
    F_curva = fw.curva_F_vs_plazo(funcion, list(plazos), S=S, r=r, **kwargs)
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=plazos, y=F_curva, name="F(T)", line=dict(color=SERIE[0]),
                             hovertemplate="T = %{x:.2f}<br>F = %{y:,.4f}<extra></extra>"))
    fig.add_hline(y=S, line=dict(color="gray", dash="dot", width=1), annotation_text="S hoy")
    fig.add_trace(go.Scatter(x=[T], y=[res.F], mode="markers", name="Tu plazo",
                             marker=dict(size=10, color=SERIE[0], line=dict(color="white", width=2))))
    estilo(fig, "Plazo T (años)", "Precio forward F")
    st.markdown("**Precio forward según el plazo**")
    st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})
    if caso == CASOS[2]:
        st.caption("Los saltos en la curva aparecen cuando el plazo pasa por la fecha de un dividendo.")

with g2:
    K_pago = K if usar_K else res.F
    ST = np.linspace(0.5 * K_pago, 1.5 * K_pago, 101)
    fig2 = go.Figure()
    fig2.add_trace(go.Scatter(x=ST, y=ST - K_pago, name="Largo: S_T − K", line=dict(color=SERIE[0]),
                              hovertemplate="%{y:,.2f}<extra>Largo</extra>"))
    fig2.add_trace(go.Scatter(x=ST, y=K_pago - ST, name="Corto: K − S_T", line=dict(color=SERIE[1]),
                              hovertemplate="%{y:,.2f}<extra>Corto</extra>"))
    fig2.add_hline(y=0, line=dict(color="gray", width=1))
    estilo(fig2, "Precio spot al vencimiento S_T", "Pago al vencimiento")
    st.markdown(f"**Pago en T con K = {K_pago:,.2f}**")
    st.plotly_chart(fig2, width="stretch", config={"displayModeBar": False})
