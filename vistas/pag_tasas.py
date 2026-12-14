import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from finanzas import convenciones as cv
from finanzas import tasas as ts
from vistas.graficos import SERIE, estilo
from vistas.widgets import clave, editor_persistente, latex_factor, selector_convencion

st.title("Tasas forward desde la curva spot")
st.caption("Tasas cero cupón. La curva queda guardada para usarla en la página del FRA.")

conv, m = selector_convencion(
    "Convención de las tasas (curva ingresada y forwards calculadas)",
    key="conv_curva",
    ayuda="Las forwards se expresan en la misma convención que la curva.",
)

# ----------------------------- Curva ----------------------------- #
ejemplo = st.selectbox(
    "Partir desde una curva de ejemplo (ilustrativa)", list(ts.CURVAS_EJEMPLO), key=clave("tas_ejemplo", list(ts.CURVAS_EJEMPLO)[0])
)
plazos0, tasas0 = ts.CURVAS_EJEMPLO[ejemplo]
df_ejemplo = pd.DataFrame({"Plazo (años)": plazos0, "Tasa spot (%)": [x * 100 for x in tasas0]})

# Al elegir otro ejemplo se reemplaza la curva; volver a la página NO la reemplaza
if st.session_state.get("ejemplo_actual") != ejemplo:
    if "ejemplo_actual" in st.session_state:
        st.session_state["df_curva"] = df_ejemplo
        st.session_state["version_curva"] = st.session_state.get("version_curva", 0) + 1
    st.session_state["ejemplo_actual"] = ejemplo

st.markdown("**Curva spot** — edita, agrega o borra puntos:")
df = editor_persistente(
    "curva", df_ejemplo, version=st.session_state.get("version_curva", 0), num_rows="dynamic", width="stretch"
)
df = df.dropna()

try:
    plazos = df["Plazo (años)"].astype(float).tolist()
    tasas = (df["Tasa spot (%)"].astype(float) / 100).tolist()
    filas = ts.forwards_consecutivas(plazos, tasas, conv, m)
except (ValueError, KeyError) as e:
    st.error(f"Revisa la curva: {e}")
    st.stop()

st.session_state["curva"] = (plazos, tasas, conv, m)

# ----------------------------- Tabla ----------------------------- #
tabla = pd.DataFrame(filas)
tabla_fmt = tabla.copy()
for col in ["Spot R(T)", "Forward del tramo"]:
    tabla_fmt[col] = (tabla_fmt[col] * 100).map("{:.4f} %".format)
tabla_fmt["Factor de descuento"] = tabla_fmt["Factor de descuento"].map("{:.6f}".format)
st.markdown("**Forwards de cada tramo consecutivo**")
st.dataframe(tabla_fmt, hide_index=True, width="stretch")

# ----------------------------- Forward a medida ----------------------------- #
st.subheader("Forward entre dos plazos cualquiera")
t_max = max(plazos)
c1, c2 = st.columns(2)
T1 = c1.number_input("T1 (años)", min_value=0.0, step=0.25, key=clave("tas_T1", min(1.0, t_max / 2)))
T2 = c2.number_input("T2 (años)", min_value=0.0001, step=0.25, key=clave("tas_T2", min(2.0, t_max)))

if T2 <= T1:
    st.error("T2 debe ser mayor que T1.")
    st.stop()

R1 = ts.interpolar(plazos, tasas, T1) if T1 > 0 else 0.0
R2 = ts.interpolar(plazos, tasas, T2)
RF = ts.forward_entre(R1, T1, R2, T2, conv, m) if T1 > 0 else R2
m1, m2, m3 = st.columns(3)
m1.metric("R(T1)", f"{R1 * 100:.4f} %")
m2.metric("R(T2)", f"{R2 * 100:.4f} %")
m3.metric("Forward R_F(T1, T2)", f"{RF * 100:.4f} %", delta=f"{(RF - R2) * 1e4:+.1f} pb vs R(T2)", delta_color="off")
st.latex(
    latex_factor("R_2", "T_2", conv, m) + "=" + latex_factor("R_1", "T_1", conv, m)
    + r"\cdot" + latex_factor("R_F", "(T_2-T_1)", conv, m)
)
if conv == cv.CONTINUA:
    st.latex(
        rf"R_F = \frac{{R_2T_2 - R_1T_1}}{{T_2-T_1}} = \frac{{{R2*100:.4f}\% \cdot {T2:g} - {R1*100:.4f}\% \cdot {T1:g}}}{{{T2:g} - {T1:g}}} = {RF*100:.4f}\%"
    )
else:
    A = cv.factor(R2, T2, conv, m) / cv.factor(R1, T1, conv, m)
    st.latex(
        latex_factor("R_F", f"{T2 - T1:g}", conv, m)
        + rf"= \frac{{{cv.factor(R2, T2, conv, m):.6f}}}{{{cv.factor(R1, T1, conv, m):.6f}}} = {A:.6f}"
        + rf"\;\Rightarrow\; R_F = {RF*100:.4f}\%"
    )
eq = {c: cv.convertir(RF, T2 - T1, conv, c, m, m) for c in cv.CONVENCIONES}
st.caption(
    "Misma forward en otras convenciones (plazo T2 − T1): "
    + " · ".join(f"{cv.nombre(c, m)}: {v*100:.4f} %" for c, v in eq.items())
)
if T2 > t_max or T1 < min(plazos):
    st.caption("Uno de los plazos está fuera de la curva: se usó extrapolación plana (supuesto fuerte).")

# ----------------------------- Gráfico ----------------------------- #
st.subheader("Gráfico")
mostrar_inst = st.toggle("Mostrar forward instantánea f(t) = −d ln P(t)/dt (siempre en continua)", key=clave("tas_inst", False))

ts_sorted = sorted(zip(plazos, tasas))
xs_step, ys_step = [], []
T_prev = 0.0
for fila in filas:
    xs_step += [fila["Desde (años)"], fila["Hasta (años)"]]
    ys_step += [fila["Forward del tramo"] * 100] * 2

fig = go.Figure()
fig.add_trace(go.Scatter(x=[p for p, _ in ts_sorted], y=[r * 100 for _, r in ts_sorted], name="Curva spot R(T)",
                         mode="lines+markers", line=dict(color=SERIE[0]), marker=dict(size=8),
                         hovertemplate="%{y:.4f} %<extra>Spot</extra>"))
fig.add_trace(go.Scatter(x=xs_step, y=ys_step, name="Forward por tramo", line=dict(color=SERIE[1], shape="hv"),
                         hovertemplate="%{y:.4f} %<extra>Forward tramo</extra>"))
if mostrar_inst:
    grid = np.linspace(min(plazos) / 2, t_max, 200)
    fig.add_trace(go.Scatter(x=grid, y=[ts.forward_instantanea(plazos, tasas, g, conv, m) * 100 for g in grid],
                             name="Forward instantánea", line=dict(color=SERIE[2], dash="dot"),
                             hovertemplate="%{y:.4f} %<extra>Instantánea</extra>"))
fig.add_shape(type="line", x0=T1, x1=T2, y0=RF * 100, y1=RF * 100, line=dict(color=SERIE[3], width=4))
fig.add_annotation(x=(T1 + T2) / 2, y=RF * 100, text=f"R_F({T1:g},{T2:g}) = {RF*100:.2f} %", showarrow=False, yshift=14)
estilo(fig, "Plazo (años)", "Tasa (%)")
st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})
if conv == cv.CONTINUA:
    st.caption(
        "En continua, R_F = R2 + (R2 − R1)·T1/(T2 − T1): si la curva sube, la forward queda sobre la spot; "
        "si baja, queda bajo ella."
    )
else:
    st.caption(
        f"Ojo: en convención {cv.nombre(conv, m)} esa regla no siempre se cumple. Una tasa simple a 5 años no capitaliza, "
        "así que una curva simple «creciente» puede implicar forwards que bajan. Compara contra la misma curva en continua."
    )
st.caption("La interpolación es lineal sobre las tasas en la convención elegida; por eso la forward instantánea se ve quebrada.")
