import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from finanzas import opciones as op
from vistas.graficos import SERIE, estilo
from vistas.widgets import clave, editor_persistente

st.title("Valorización de opciones")
st.caption("Black-Scholes-Merton y árbol binomial (Cox-Ross-Rubinstein). Tasas continuas, plazos en años.")

SUBY = [
    "Acción sin dividendos",
    "Acción con dividend yield (q)",
    "Acción con dividendos discretos",
    "Divisa (q = tasa extranjera)",
    "Futuro (modelo de Black)",
]

# ----------------------------- Contrato ----------------------------- #
st.subheader("Contrato")
suby = st.radio("Subyacente", SUBY, horizontal=True, key=clave("op_suby", SUBY[0]))
a1, a2, a3 = st.columns(3)
tipo = a1.radio("Tipo", [op.CALL, op.PUT], horizontal=True, key=clave("op_tipo", op.CALL))
estilo_op = a2.radio("Estilo", [op.EUROPEA, op.AMERICANA], horizontal=True, key=clave("op_estilo", op.EUROPEA))
posicion = a3.radio("Tu posición", ["Larga (compras)", "Corta (vendes)"], horizontal=True, key=clave("op_pos", "Larga (compras)"))

etiqueta_S = {SUBY[3]: "Tipo de cambio spot S", SUBY[4]: "Precio futuro F₀"}.get(suby, "Precio spot S")
c1, c2, c3, c4, c5 = st.columns(5)
S = c1.number_input(etiqueta_S, min_value=0.0001, step=1.0, format="%.4f", key=clave("op_S", 42.0))
K = c2.number_input("Precio de ejercicio K", min_value=0.0001, step=1.0, format="%.4f", key=clave("op_K", 40.0))
T = c3.number_input("Plazo T (años)", min_value=0.0001, step=0.25, format="%.4f", key=clave("op_T", 0.5))
r = c4.number_input("Tasa r (% continua)", step=0.25, format="%.4f", key=clave("op_r", 10.0)) / 100
sigma = c5.number_input("Volatilidad σ (% anual)", min_value=0.01, step=1.0, format="%.4f", key=clave("op_sigma", 20.0)) / 100

q, divs = 0.0, []
if suby == SUBY[1]:
    q = st.number_input("Dividend yield q (% continuo)", step=0.25, format="%.4f", key=clave("op_q", 3.0)) / 100
elif suby == SUBY[2]:
    st.markdown("**Dividendos** (t en años desde hoy):")
    df_div = editor_persistente(
        "div_op", pd.DataFrame({"t (años)": [2 / 12, 5 / 12], "Monto D": [0.5, 0.5]}), num_rows="dynamic", width="stretch"
    )
    divs = [(float(t), float(d)) for t, d in zip(df_div["t (años)"], df_div["Monto D"]) if pd.notna(t) and pd.notna(d)]
elif suby == SUBY[3]:
    q = st.number_input("Tasa libre de riesgo extranjera r_f (% continua)", step=0.25, format="%.4f", key=clave("op_rf", 3.0)) / 100
elif suby == SUBY[4]:
    q = r
    st.caption("En una opción sobre futuros, el futuro se comporta como un activo con q = r: comprarlo no cuesta nada hoy.")

n = st.slider("Pasos del árbol binomial", 1, 500, key=clave("op_n", 100))
divs_t = tuple(divs)
signo = 1 if posicion.startswith("Larga") else -1


@st.cache_data(show_spinner=False)
def _binomial(S, K, T, r, sigma, n, q, tipo, estilo, divs_t, guardar=False):
    return op.binomial(S, K, T, r, sigma, n, q, tipo, estilo, list(divs_t), guardar)


try:
    res_bsm = op.bsm(S, K, T, r, sigma, q, tipo, divs)
    res_bin = _binomial(S, K, T, r, sigma, n, q, tipo, estilo_op, divs_t)
    res_bin_eur = _binomial(S, K, T, r, sigma, n, q, tipo, op.EUROPEA, divs_t)
except ValueError as e:
    st.error(str(e))
    st.stop()

precio = res_bsm.precio if estilo_op == op.EUROPEA else res_bin.precio

# ----------------------------- Resultados ----------------------------- #
st.subheader("Resultado")
m1, m2, m3, m4 = st.columns(4)
if estilo_op == op.EUROPEA:
    m1.metric(f"{tipo} europea — BSM", f"{res_bsm.precio:,.4f}")
    m2.metric(f"Binomial ({n} pasos)", f"{res_bin.precio:,.4f}", delta=f"{res_bin.precio - res_bsm.precio:+.4f} vs BSM", delta_color="off")
else:
    m1.metric(f"{tipo} americana — binomial ({n} pasos)", f"{res_bin.precio:,.4f}")
    m2.metric("Misma opción europea (BSM)", f"{res_bsm.precio:,.4f}")
    m3.metric("Prima por ejercicio anticipado", f"{res_bin.precio - res_bin_eur.precio:,.4f}",
              help="Americana − europea, ambas con el mismo árbol.")
valor_intr = float(op.pago(np.array([S]), K, tipo)[0])
m4.metric("Valor intrínseco hoy", f"{valor_intr:,.4f}", help="Lo que pagaría si se ejerciera hoy (sobre S, sin descontar dividendos).")
st.caption(
    f"Valor de tu posición ({posicion.split()[0].lower()}): {signo * precio:,.4f} por unidad. "
    + ("Recibes la prima al vender, pero asumes la obligación." if signo == -1 else "Pagas la prima al comprar.")
)

if estilo_op == op.AMERICANA and tipo == op.CALL and suby in (SUBY[0],):
    st.info("Una call americana sobre una acción sin dividendos nunca conviene ejercerla antes: vale lo mismo que la europea.")

with st.expander("Fórmulas y parámetros", expanded=False):
    f1, f2 = st.columns(2)
    with f1:
        st.markdown("**Black-Scholes-Merton**")
        if tipo == op.CALL:
            st.latex(r"c = S_0e^{-qT}N(d_1) - Ke^{-rT}N(d_2)")
        else:
            st.latex(r"p = Ke^{-rT}N(-d_2) - S_0e^{-qT}N(-d_1)")
        st.latex(r"d_1 = \frac{\ln(S_0/K) + (r - q + \sigma^2/2)T}{\sigma\sqrt{T}},\quad d_2 = d_1 - \sigma\sqrt{T}")
        st.markdown(
            f"d₁ = {res_bsm.d1:.4f} · d₂ = {res_bsm.d2:.4f} · N(d₁) = {res_bsm.N_d1:.4f} · N(d₂) = {res_bsm.N_d2:.4f}"
        )
        if divs:
            st.caption(f"Con dividendos discretos se usa S₀ − VP(div) = {res_bsm.S_ajustado:,.4f} en vez de S₀.")
    with f2:
        st.markdown("**Árbol binomial CRR**")
        st.latex(r"u = e^{\sigma\sqrt{\Delta t}},\quad d = \frac{1}{u},\quad p = \frac{e^{(r-q)\Delta t} - d}{u - d}")
        st.markdown(f"Δt = {res_bin.dt:.6f} · u = {res_bin.u:.6f} · d = {res_bin.d:.6f} · p = {res_bin.p:.6f}")
        st.latex(r"f = e^{-r\Delta t}\left[p\,f_u + (1-p)\,f_d\right]")
        if estilo_op == op.AMERICANA:
            st.caption("En cada nodo: valor = máx(valor de mantener, valor de ejercer).")

# ----------------------------- Griegas ----------------------------- #
st.subheader("Griegas")
filas = []
for nombre, v in res_bsm.griegas.items():
    vb = res_bin.griegas.get(nombre)
    filas.append({
        "Griega": nombre,
        "BSM (europea)": f"{v:.4f}",
        f"Binomial ({estilo_op.lower()})": "—" if vb is None else f"{vb:.4f}",
    })
st.dataframe(pd.DataFrame(filas), hide_index=True, width="stretch")
st.caption(
    "Griegas de una posición larga en 1 opción (para la corta, cambia el signo). "
    "Del árbol se obtienen delta, gamma y theta con los primeros nodos; vega y rho requieren recalcular el árbol."
)

# ----------------------------- Pestañas ----------------------------- #
t_arbol, t_conv, t_pago, t_sens, t_iv = st.tabs(
    ["Árbol binomial", "Convergencia", "Pago y P&L", "Sensibilidad", "Vol. implícita y paridad"]
)

with t_arbol:
    n_dib = st.slider("Pasos a dibujar", 1, 10, key=clave("op_n_dib", 4))
    arb = _binomial(S, K, T, r, sigma, n_dib, q, tipo, estilo_op, divs_t, True)
    fig = go.Figure()
    xs_l, ys_l = [], []
    for i in range(n_dib):
        for j in range(i + 1):
            for jj in (j, j + 1):
                xs_l += [i * arb.dt, (i + 1) * arb.dt, None]
                ys_l += [arb.arbol_S[i][j], arb.arbol_S[i + 1][jj], None]
    fig.add_trace(go.Scatter(x=xs_l, y=ys_l, mode="lines", line=dict(color="rgba(128,128,128,0.4)", width=1),
                             hoverinfo="skip", showlegend=False))
    xn, yn, vn, en = [], [], [], []
    for i in range(n_dib + 1):
        for j in range(i + 1):
            xn.append(i * arb.dt)
            yn.append(arb.arbol_S[i][j])
            vn.append(arb.arbol_V[i][j])
            en.append(bool(arb.arbol_ejercicio[i][j]) and i < n_dib)
    xn, yn, vn, en = map(np.array, (xn, yn, vn, en))
    texto = [f"{v:.2f}" for v in vn] if n_dib <= 6 else None
    fig.add_trace(go.Scatter(
        x=xn[~en], y=yn[~en], mode="markers+text" if texto else "markers", name="Nodo",
        text=[t for t, e in zip(texto, en) if not e] if texto else None, textposition="top center",
        marker=dict(size=10, color=SERIE[0], line=dict(color="white", width=2)),
        customdata=vn[~en], hovertemplate="t = %{x:.4f}<br>S = %{y:.4f}<br>Opción = %{customdata:.4f}<extra></extra>",
    ))
    if en.any():
        fig.add_trace(go.Scatter(
            x=xn[en], y=yn[en], mode="markers+text" if texto else "markers", name="Conviene ejercer antes",
            text=[t for t, e in zip(texto, en) if e] if texto else None, textposition="top center",
            marker=dict(size=12, color=SERIE[1], symbol="diamond", line=dict(color="white", width=2)),
            customdata=vn[en], hovertemplate="t = %{x:.4f}<br>S = %{y:.4f}<br>Opción = %{customdata:.4f}<extra>Ejercicio</extra>",
        ))
    fig.add_hline(y=K, line=dict(color="gray", dash="dot", width=1), annotation_text="K")
    estilo(fig, "Tiempo (años)", "Precio del subyacente")
    fig.update_layout(hovermode="closest", height=460)
    st.markdown(f"**Árbol de {n_dib} pasos** — valor de la opción: {arb.precio:,.4f}")
    st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})
    st.caption("Cada nodo muestra el valor de la opción; la posición vertical es el precio del subyacente.")
    if estilo_op == op.AMERICANA and not en.any():
        st.caption("En este árbol no hay ningún nodo donde convenga ejercer antes del vencimiento.")

with t_conv:
    pasos = list(range(1, 151))
    conv = [_binomial(S, K, T, r, sigma, k, q, tipo, estilo_op, divs_t).precio for k in pasos]
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=pasos, y=conv, name=f"Binomial ({estilo_op.lower()})", line=dict(color=SERIE[0]),
                             hovertemplate="%{x} pasos: %{y:.4f}<extra></extra>"))
    fig.add_hline(y=res_bsm.precio, line=dict(color=SERIE[1], width=2),
                  annotation_text=f"BSM europea = {res_bsm.precio:.4f}")
    estilo(fig, "Número de pasos", "Precio de la opción")
    st.markdown("**Convergencia del árbol binomial**")
    st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})
    st.caption(
        "El precio oscila entre pasos pares e impares y se acerca a BSM a medida que Δt → 0. "
        + ("En la americana converge a un valor mayor o igual que la europea." if estilo_op == op.AMERICANA else "")
    )

with t_pago:
    ST = np.linspace(max(0.0, 0.4 * K), 1.6 * K, 201)
    pagos = signo * op.pago(ST, K, tipo)
    pnl = pagos - signo * precio * np.exp(r * T)
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=ST, y=pagos, name="Pago al vencimiento", line=dict(color=SERIE[0]),
                             hovertemplate="%{y:,.4f}<extra>Pago</extra>"))
    fig.add_trace(go.Scatter(x=ST, y=pnl, name="P&L (neto de la prima capitalizada)", line=dict(color=SERIE[1]),
                             hovertemplate="%{y:,.4f}<extra>P&L</extra>"))
    fig.add_hline(y=0, line=dict(color="gray", width=1))
    be = K + precio * np.exp(r * T) if tipo == op.CALL else K - precio * np.exp(r * T)
    fig.add_vline(x=be, line=dict(color="gray", dash="dot", width=1), annotation_text=f"Equilibrio {be:,.2f}")
    estilo(fig, "Precio del subyacente al vencimiento S_T", "Por unidad")
    st.markdown(f"**{tipo} {posicion.split()[0].lower()} con K = {K:,.2f}**")
    st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})
    st.caption("El P&L resta la prima capitalizada a r hasta T, para comparar flujos en la misma fecha. "
               "Si la opción es americana, el gráfico supone que se mantiene hasta el vencimiento.")

with t_sens:
    var = st.radio("Variable", ["Precio del subyacente S", "Volatilidad σ", "Plazo T"], horizontal=True,
                   key=clave("op_sens_var", "Precio del subyacente S"))
    if var.startswith("Precio"):
        xs = np.linspace(max(0.01, 0.5 * K), 1.5 * K, 61)
        args = [dict(S=x) for x in xs]
        etiqueta_x = "S"
    elif var.startswith("Vol"):
        xs = np.linspace(0.05, 0.8, 61)
        args = [dict(sigma=x) for x in xs]
        etiqueta_x = "σ"
    else:
        xs = np.linspace(max(T / 20, 0.01), 2 * T, 61)
        args = [dict(T=x) for x in xs]
        etiqueta_x = "T (años)"
    base = dict(S=S, K=K, T=T, r=r, sigma=sigma, q=q if suby != SUBY[4] else r)
    precios, deltas = [], []
    for a in args:
        kw = {**base, **a}
        if suby == SUBY[4]:
            kw["q"] = kw["r"]
        try:
            if estilo_op == op.EUROPEA:
                rb = op.bsm(kw["S"], K, kw["T"], r, kw["sigma"], kw["q"], tipo, divs)
                precios.append(rb.precio)
                deltas.append(rb.griegas["Delta"])
            else:
                rbin = _binomial(kw["S"], K, kw["T"], r, kw["sigma"], 100, kw["q"], tipo, estilo_op, divs_t)
                precios.append(rbin.precio)
                deltas.append(rbin.griegas.get("Delta", np.nan))
        except ValueError:
            precios.append(np.nan)
            deltas.append(np.nan)
    xs_plot = xs * 100 if var.startswith("Vol") else xs
    actual = {"Precio": S, "Volatilidad": sigma * 100, "Plazo": T}[var.split()[0]]
    s1, s2 = st.columns(2)
    with s1:
        fig = go.Figure()
        fig.add_trace(go.Scatter(x=xs_plot, y=precios, name="Valor de la opción", line=dict(color=SERIE[0]),
                                 hovertemplate="%{y:.4f}<extra>Valor</extra>"))
        if var.startswith("Precio"):
            fig.add_trace(go.Scatter(x=xs, y=op.pago(xs, K, tipo), name="Valor intrínseco",
                                     line=dict(color=SERIE[1], dash="dash"), hovertemplate="%{y:.4f}<extra>Intrínseco</extra>"))
        fig.add_vline(x=actual, line=dict(color="gray", dash="dot", width=1), annotation_text="hoy")
        estilo(fig, etiqueta_x + (" (%)" if var.startswith("Vol") else ""), "Precio")
        st.markdown(f"**Valor de la {tipo.lower()} según {etiqueta_x}**")
        st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})
    with s2:
        fig = go.Figure()
        fig.add_trace(go.Scatter(x=xs_plot, y=deltas, name="Delta", line=dict(color=SERIE[2]),
                                 hovertemplate="%{y:.4f}<extra>Delta</extra>"))
        fig.add_vline(x=actual, line=dict(color="gray", dash="dot", width=1), annotation_text="hoy")
        estilo(fig, etiqueta_x + (" (%)" if var.startswith("Vol") else ""), "Delta")
        fig.update_layout(showlegend=False)
        st.markdown(f"**Delta según {etiqueta_x}**")
        st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})
    if var.startswith("Precio"):
        st.caption("La diferencia entre el valor de la opción y el intrínseco es el valor tiempo.")

with t_iv:
    st.markdown("**Volatilidad implícita** — el σ que hace que BSM iguale el precio de mercado")
    p_mkt = st.number_input(f"Precio de mercado de la {tipo.lower()}", min_value=0.0, format="%.4f",
                            key=clave("op_pmkt", round(res_bsm.precio, 4)))
    try:
        iv = op.vol_implicita(p_mkt, S, K, T, r, q, tipo, divs)
        st.metric("Volatilidad implícita", f"{iv*100:.4f} %", delta=f"{(iv - sigma)*100:+.2f} pp vs tu σ", delta_color="off")
    except ValueError as e:
        st.warning(str(e))
    if estilo_op == op.AMERICANA:
        st.caption("Ojo: la volatilidad implícita se calcula con BSM (opción europea). Para una americana es una aproximación.")

    st.divider()
    st.markdown("**Paridad put-call** (opciones europeas, mismo K y T)")
    st.latex(r"c + Ke^{-rT} = p + S_0e^{-qT} \;\; (- \text{VP div})")
    c_bsm = op.bsm(S, K, T, r, sigma, q, op.CALL, divs).precio
    p_bsm = op.bsm(S, K, T, r, sigma, q, op.PUT, divs).precio
    k1, k2 = st.columns(2)
    c_mkt = k1.number_input("Precio de mercado de la call c", min_value=0.0, format="%.4f", key=clave("op_cmkt", round(c_bsm, 4)))
    p_mk2 = k2.number_input("Precio de mercado de la put p", min_value=0.0, format="%.4f", key=clave("op_pmkt2", round(p_bsm, 4)))
    out = op.paridad_put_call(c_mkt, p_mk2, S, K, T, r, q, divs)
    j1, j2, j3 = st.columns(3)
    j1.metric("c + K·e^(−rT)", f"{out['izquierda']:,.4f}")
    j2.metric("p + S − VP(div)" if divs else "p + S·e^(−qT)", f"{out['derecha']:,.4f}")
    j3.metric("Ganancia de arbitraje hoy", f"{out['ganancia_hoy']:,.4f}")
    (st.success if out["ganancia_hoy"] < 1e-6 else st.warning)(out["estrategia"])
    if divs:
        st.caption(f"VP de los dividendos = {out['vp_div']:,.4f}. Forma equivalente del curso: c + D + K·e^(−rT) = p + S₀.")
    if estilo_op == op.AMERICANA:
        st.caption("Para opciones americanas la paridad es una desigualdad: S·e^(−qT) − K ≤ C − P ≤ S − K·e^(−rT) (sin dividendos).")
