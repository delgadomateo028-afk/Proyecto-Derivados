"""Controles reutilizables."""
import streamlit as st

from finanzas import convenciones as cv


def selector_convencion(etiqueta: str, key: str, default: str = cv.CONTINUA, ayuda: str | None = None) -> tuple[str, int]:
    """Radio simple / compuesta / continua; si es compuesta, pide la frecuencia m."""
    c1, c2 = st.columns([2, 1])
    conv = c1.radio(etiqueta, cv.CONVENCIONES, horizontal=True, key=clave(key, default), help=ayuda)
    m = 1
    if conv == cv.COMPUESTA:
        etiqueta_m = c2.selectbox("Frecuencia", list(cv.FRECUENCIAS), key=clave(f"{key}_m", list(cv.FRECUENCIAS)[0]))
        m = cv.FRECUENCIAS[etiqueta_m]
    return conv, m


def latex_factor(R: str, t: str, conv: str, m: int) -> str:
    """Factor de capitalización en LaTeX para la convención elegida."""
    if conv == cv.SIMPLE:
        return rf"\left(1 + {R}\,{t}\right)"
    if conv == cv.COMPUESTA:
        return rf"\left(1 + \tfrac{{{R}}}{{{m}}}\right)^{{{m}\,{t}}}"
    return rf"e^{{{R}\,{t}}}"


# --------------------------------------------------------------------------- #
# Persistencia entre páginas
# --------------------------------------------------------------------------- #
# Streamlit borra el estado de un widget cuando su página deja de mostrarse.
# Todos los campos usan claves que empiezan con "in_"; app.py las vuelve a
# asignar en cada ejecución, lo que impide ese borrado.
PREFIJO = "in_"


def clave(nombre: str, default):
    """Clave persistente para un widget, inicializada con su valor por defecto."""
    k = f"{PREFIJO}{nombre}"
    if k not in st.session_state:
        st.session_state[k] = default
    return k


def editor_persistente(nombre: str, df_inicial, version: int = 0, **kwargs):
    """st.data_editor cuyas ediciones sobreviven al cambio de página."""
    guardado, base, key = f"df_{nombre}", f"base_{nombre}", f"ed_{nombre}_{version}"
    if guardado not in st.session_state:
        st.session_state[guardado] = df_inicial
    if key not in st.session_state:  # recién montado: parte desde lo último guardado
        st.session_state[base] = st.session_state[guardado]
    df = st.data_editor(st.session_state[base], key=key, **kwargs)
    st.session_state[guardado] = df
    return df
