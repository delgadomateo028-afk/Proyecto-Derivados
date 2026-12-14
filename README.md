# Proyecto Derivados: forwards, tasas forward y FRA

App en **Python + Streamlit** para:

1. **Forwards:** precio forward justo **F**, valor **f** de un contrato ya existente y tabla de réplica (cash-and-carry) para:
   - activo sin dividendos
   - activo con dividend yield continuo *q*
   - activo con dividendos discretos
   - commodity (almacenamiento *u*, *U* y convenience yield *y*)

   Si ingresas un F de mercado, detecta el arbitraje y calcula el convenience yield implícito.
2. **Tasas forward:** a partir de una curva spot cero cupón calcula las forwards de cada tramo y entre dos plazos cualquiera, y las grafica.
3. **FRA:** valoriza tu posición (pagas o recibes la fija), muestra la réplica con bonos cero cupón y la sensibilidad a tasas.

Todas las tasas están en **capitalización continua** y los plazos en **años**.

## Cómo correrla en VS Code

```bash
git clone https://github.com/delgadomateo028-afk/Proyecto-Derivados.git
cd Proyecto-Derivados
python -m venv .venv
# Windows: .venv\Scripts\activate    ·    Mac/Linux: source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

También puedes usar **Run and Debug → "Streamlit: app.py"** (ya viene configurado en `.vscode/launch.json`).

Para correr las pruebas: `pytest`

## Estructura

```
app.py                 # punto de entrada y navegación
finanzas/              # motor de cálculo (sin Streamlit, testeable)
  forwards.py          #   4 casos + réplica + arbitraje
  tasas.py             #   tasas forward desde la curva spot
  fra.py               #   valorización y liquidación de FRA
vistas/                # páginas de la app
tests/                 # pruebas: ejemplos de Hull + humo de cada página
```

## Fórmulas

| | |
|---|---|
| Sin dividendos | F = S·e^(rT) |
| Dividend yield | F = S·e^((r−q)T) |
| Dividendos discretos | F = (S − I)·e^(rT), con I = Σ Dᵢ·e^(−r·tᵢ) |
| Commodity | F = (S + U)·e^((r − C.A.)T), con C.A. = y − u |
| Valor de un forward largo | f = (F − K)·e^(−rT) |
| Tasa forward | R_F = (R₂T₂ − R₁T₁) / (T₂ − T₁) |
| FRA (recibe fija) | V = L·(e^(R_K·τ) − e^(R_F·τ))·e^(−R₂T₂), τ = T₂ − T₁ |

## Publicarla

Puedes publicarla gratis en [Streamlit Community Cloud](https://streamlit.io/cloud): **New app → este repo → `app.py`**.
