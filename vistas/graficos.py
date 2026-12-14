"""Estilo común para los gráficos (Plotly)."""
import plotly.graph_objects as go

# Orden categórico fijo (no se recicla): azul, naranjo, aqua, amarillo
SERIE = ["#257de0", "#f47230", "#00b894", "#f2a600"]


def estilo(fig: go.Figure, titulo_x: str, titulo_y: str, formato_y: str | None = None) -> go.Figure:
    fig.update_layout(
        margin=dict(l=10, r=10, t=30, b=10),
        hovermode="x unified",
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0),
        xaxis=dict(title=titulo_x, showgrid=False, zeroline=False),
        yaxis=dict(title=titulo_y, gridcolor="rgba(128,128,128,0.15)", zeroline=False, tickformat=formato_y),
        height=380,
    )
    fig.update_traces(line=dict(width=2), selector=dict(type="scatter"))
    return fig
