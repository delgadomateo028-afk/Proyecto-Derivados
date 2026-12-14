"""Punto de entrada: streamlit run app.py"""
import streamlit as st

st.set_page_config(page_title="Forwards y FRA", page_icon="📈", layout="wide")

# Mantener lo ingresado al cambiar de página: Streamlit borra el estado de los
# widgets que no se muestran; reasignarlo aquí lo convierte en estado propio.
for _k in [k for k in st.session_state if str(k).startswith("in_")]:
    st.session_state[_k] = st.session_state[_k]

paginas = st.navigation(
    [
        st.Page("vistas/inicio.py", title="Inicio", icon="🏠", default=True),
        st.Page("vistas/pag_forwards.py", title="Forwards: valorización y réplica", icon="⚖️"),
        st.Page("vistas/pag_tasas.py", title="Tasas forward desde la curva spot", icon="📈"),
        st.Page("vistas/pag_fra.py", title="Valorización de un FRA", icon="🏦"),
        st.Page("vistas/pag_opciones.py", title="Valorización de opciones", icon="🎯"),
    ]
)
paginas.run()
