# GJVcorp BUSINESS PLAN — v0.63

> Sistema local para estructurar, simular, auditar por IA y exportar planes de negocio ejecutivos.
> Aplicación en Python con Streamlit para capturar supuestos financieros, simular riesgos estocásticos con Montecarlo, auditar autónomamente por IA y generar 5 entregables en PDF + 1 Excel.

---

## Descripción

GJVcorp BUSINESS PLAN v0.63 es una plataforma tecnológica local desarrollada en Python para construir planes de negocio con enfoque financiero, operativo y ejecutivo de nivel bancario.

El sistema permite cargar líneas de negocio, estructura de equipo, gastos operativos, inversiones, deuda y supuestos de capital de trabajo; calcular indicadores clave como punto de equilibrio, VAN, TIR, payback y caja acumulada; ejecutar 5,000 iteraciones de simulación Montecarlo con dictamen vivo por IA; auditar la propuesta con 3 motores de IA (`Gemini 2.5 Flash`, `Llama 3.1`, `Gemma 2`); y exportar el resultado en 5 PDFs entregables con branding oficial y 1 modelo Excel auditables.

---

### Características Principales (v0.63)

- **Interfaz Web Ejecutiva Local con Streamlit**: Biseles 3D, esquema oscuro neón y visualización responsiva.
- **Modelo Financiero Multi-anual (3 a 7 Años)**: P&L anual, flujo de caja libre, balance de situación cuadrado, liquidación de IVA y nómina IESS Ecuador (12.15% patronal + décimos + reserva).
- **Simulación Montecarlo con IA en Vivo**: 5,000 iteraciones estocásticas con Campana de Gauss en alta resolución, matriz de percentiles P10-P90, VaR 95% y dictamen vivo por **Gemini 2.5 Flash**.
- **Controles Interactivos de Precisión**: Casilla *Semilla determinista (Seed 42)* con viñeta emergente tipo Pos-it en **HOVER puro por CSS** (sin icono `(?)` ni errores al hacer clic).
- **Auditoría AI Autónoma con 3 Motores**: Evaluación de fortalezas, riesgos, tácticas de crecimiento y **Dictamen del Consultor Senior de 300 a 400 palabras**.
- **Branding Institucional Enmarcado**: Logo oficial enmarcado de **Rentabilidad ECUADOR / Holding GJVcorp** y pie de página interactivo en **todas las páginas de todos los PDFs**.
- **5 Entregables PDF + 1 Excel**:
  1. `OnePager Ejecutivo (PDF Letter Vertical 1 Pág)`
  2. `Análisis Montecarlo de Riesgos (PDF Letter Vertical Multi-pág)`
  3. `Investment Business Report (PDF Letter Horizontal 20 Págs)`
  4. `Anexo Técnico-Financiero Auditor (PDF Letter Vertical Multi-pág)`
  5. `Informe de Auditoría AI (PDF Letter Vertical Multi-pág)`
  6. `Modelo Financiero Completo (Excel .xlsx Multi-pestaña)`
- **Respaldo Automático de Código**: Script batch local `00 backup GJVcorp_BusinessPLAN.bat` con incremento de versión automático (`v063.zip`).

---

## Tecnologías Utilizadas

- Python 3.11+
- Streamlit
- Pandas & NumPy
- Matplotlib & Plotly
- FPDF2 & OpenPyXL
- Google Gemini 2.5 Flash API
- Batch `.bat` para respaldos de código

---

## Estructura del Proyecto

```text
GJVcorp_BusinessPLAN/
|-- 00 backup GJVcorp_BusinessPLAN.bat
|-- GJVbp.py                 # Interfaz principal Streamlit y pestañas de trabajo
|-- finance.py               # Motor financiero, simulación Montecarlo y KPIs
|-- ai_auditor.py            # Motor de auditoría e interpretación por IA (Gemini/Llama/Gemma)
|-- exporters.py             # Generador de 5 PDFs institucionales y Excel auditables
|-- test_finance.py          # Pruebas unitarias de rigor financiero
|-- assets/
|   |-- 00 CHANGELOG GJVcorp_BusinessPLAN.md
|   |-- 00 GJVcorp Sistema Business Plan.md
|   |-- MANUAL_USUARIO.md
|   |-- README.md
|   |-- logo-rentabilidad-ecuador.png
|   `-- montecarlo_explainer.mp4
`-- v0XX GJVcorp_BusinessPLAN.zip
```

---

## Respaldo del Proyecto

El sistema incluye un script de respaldo local versionado:

```powershell
& ".\00 backup GJVcorp_BusinessPLAN.bat"
```

Genera automáticamente el archivo ZIP comprimido incrementando la versión (ej. `v063 GJVcorp_BusinessPLAN.zip`).

---

*GJVcorp Business Plan Platform v0.63 — Desarrollado por Business Plan Studio powered by rentabilidadECUADOR.*
