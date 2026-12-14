"""Controles reutilizables."""
import streamlit as st

from finanzas import convenciones as cv


def selector_convencion(etiqueta: str, key: str, default: str = cv.CONTINUA, ayuda: str | None = None) -> tuple[str, int]:
    """Radio simple / compuesta / continua; si es compuesta, pide la frecuencia m."""
    c1, c2 = st.columns([2, 1])
    conv = c1.radio(etiqueta, cv.CONVENCIONES, index=cv.CONVENCIONES.index(default), horizontal=True, key=key, help=ayuda)
    m = 1
    if conv == cv.COMPUESTA:
        etiqueta_m = c2.selectbox("Frecuencia", list(cv.FRECUENCIAS), key=f"{key}_m")
        m = cv.FRECUENCIAS[etiqueta_m]
    return conv, m


def latex_factor(R: str, t: str, conv: str, m: int) -> str:
    """Factor de capitalización en LaTeX para la convención elegida."""
    if conv == cv.SIMPLE:
        return rf"\left(1 + {R}\,{t}\right)"
    if conv == cv.COMPUESTA:
        return rf"\left(1 + \tfrac{{{R}}}{{{m}}}\right)^{{{m}\,{t}}}"
    return rf"e^{{{R}\,{t}}}"
