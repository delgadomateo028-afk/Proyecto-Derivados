import streamlit as st

st.title("Forwards y FRA: valorización y réplica")
st.caption("Todas las tasas están en capitalización continua y los plazos en años.")

st.markdown(
    """
Esta app tiene tres módulos:

1. **Forwards.** Precio forward justo **F**, valor de un contrato existente **f** y la tabla de réplica
   (cash-and-carry) para los cuatro casos: activo sin dividendos, con dividend yield *q*,
   con dividendos discretos y commodity. Si ingresas un F de mercado, detecta el arbitraje.
2. **Tasas forward.** A partir de una curva spot (cero cupón) calcula las tasas forward implícitas
   y las grafica junto a la curva.
3. **FRA.** Valoriza tu posición (pagas o recibes la tasa fija) replicándola con bonos cero cupón,
   y muestra cómo cambia el pago según la tasa que se observe en T1.
"""
)

st.subheader("Notación")
st.markdown(
    r"""
| Símbolo | Significado |
|---|---|
| $S$ | precio spot hoy |
| $K$ | precio de entrega pactado en el contrato |
| $F$ | precio forward justo (el $K$ que hace que el contrato valga 0 hoy) |
| $f$ | valor hoy de un contrato forward **ya existente** |
| $r$ | tasa libre de riesgo (continua) |
| $q$ | dividend yield continuo (o la tasa extranjera en monedas) |
| $I$ | valor presente de los dividendos discretos |
| $u,\;U$ | costo de almacenamiento proporcional / en valor presente |
| $y$ | convenience yield; $C.A. = y - u$ |
| $T$ | plazo **remanente** al vencimiento |
"""
)

st.subheader("Fórmulas")
c1, c2 = st.columns(2)
with c1:
    st.markdown("**Precio forward justo**")
    st.latex(r"\text{Sin dividendos: } F = S\,e^{rT}")
    st.latex(r"\text{Dividend yield: } F = S\,e^{(r-q)T}")
    st.latex(r"\text{Dividendos discretos: } F = (S - I)\,e^{rT},\quad I=\sum D_i e^{-r t_i}")
    st.latex(r"\text{Commodity: } F = (S+U)\,e^{(r - C.A.)T},\quad C.A. = y-u")
with c2:
    st.markdown("**Valor de un contrato existente (largo)**")
    st.latex(r"f = (F - K)\,e^{-rT}")
    st.markdown("**Tasa forward entre $T_1$ y $T_2$**")
    st.latex(r"R_F = \frac{R_2 T_2 - R_1 T_1}{T_2 - T_1}")
    st.markdown("**FRA (recibe fija $R_K$)**")
    st.latex(r"V = L\left(e^{R_K\tau} - e^{R_F\tau}\right)e^{-R_2T_2},\quad \tau = T_2 - T_1")
