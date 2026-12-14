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
4. **Opciones:** Black-Scholes-Merton y árbol binomial CRR (europeas y americanas) sobre acciones (con dividend yield o dividendos discretos), divisas y futuros. Incluye griegas, árbol con nodos de ejercicio anticipado, convergencia, pago y P&L, sensibilidad, volatilidad implícita y paridad put-call.

En las páginas de **tasas forward** y **FRA** puedes elegir la convención de tasas: **simple**, **compuesta** (m = 1, 2, 4 o 12) o **continua**. La página de forwards usa capitalización continua (r, q, u, y). Los plazos están en **años**.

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
  convenciones.py      #   simple / compuesta / continua y conversiones
  opciones.py          #   BSM, binomial, griegas, vol. implícita, paridad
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
| Tasa forward (cualquier convención) | A(R₂, T₂) = A(R₁, T₁)·A(R_F, T₂ − T₁) |
| FRA (recibe fija) | V = L·[A(R_K, τ) − A(R_F, τ)]·P₂, τ = T₂ − T₁ |
| BSM call | c = S·e^(−qT)·N(d₁) − K·e^(−rT)·N(d₂) |
| BSM put | p = K·e^(−rT)·N(−d₂) − S·e^(−qT)·N(−d₁) |
| Binomial CRR | u = e^(σ√Δt), d = 1/u, p = (e^((r−q)Δt) − d)/(u − d) |
| Paridad put-call | c + K·e^(−rT) = p + S·e^(−qT) |
| Factor A(R, t) | simple 1 + R·t · compuesta (1 + R/m)^(m·t) · continua e^(R·t) |

## Publicarla

Puedes publicarla gratis en [Streamlit Community Cloud](https://streamlit.io/cloud): **New app → este repo → `app.py`**.
