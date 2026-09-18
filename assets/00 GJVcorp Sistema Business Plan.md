# GJVcorp BUSINESS PLAN — v0.81

> Sistema local para estructurar, simular, auditar por IA y exportar planes de negocio ejecutivos.
> Aplicación en Python con Streamlit para capturar supuestos financieros, simular riesgos estocásticos con Montecarlo, auditar autónomamente por IA y generar 5 entregables en PDF + 1 Excel.

---

## Descripción

GJVcorp BUSINESS PLAN v0.81 es una plataforma tecnológica local desarrollada en Python para construir planes de negocio con enfoque financiero, operativo y ejecutivo de nivel bancario.

El sistema permite cargar líneas de negocio, estructura de equipo, gastos operativos, inversiones, deuda y supuestos de capital de trabajo; calcular indicadores clave como punto de equilibrio, VAN, TIR, payback y caja acumulada; ejecutar 5,000 iteraciones de simulación Montecarlo con dictamen por IA y respaldo local trazable; auditar la propuesta con **modelos gratuitos de varios proveedores** (catálogo declarativo en `ai_catalog.json`: Cloudflare Workers AI, Cerebras, Groq, Google AI Studio, OpenRouter `:free`, OVHcloud y Kilo Code); y exportar el resultado en 5 PDFs entregables con branding oficial, 1 modelo Excel y la proyección de estados financieros en formato NIIF Supercias.

---

### Características Principales (v0.81)

- **Interfaz Web Ejecutiva Local con Streamlit**: Biseles 3D, esquema oscuro neón y visualización responsiva.
- **Modelo Financiero Multi-anual (3 a 7 Años)**: P&L anual, flujo de caja libre, balance de situación cuadrado con desglose de patrimonio (capital, reservas y resultados acumulados), liquidación de IVA, nómina IESS Ecuador (12,15 % patronal + décimos + reserva), participación de trabajadores (15 % de la utilidad antes de participación e impuestos) y reserva legal (10 % de la utilidad neta con tope del 20 % del capital).
- **Simulación Montecarlo con IA en Vivo**: 5,000 iteraciones estocásticas con la distribución del VAN en alta resolución, matriz de percentiles P10-P90, VaR 95 % (percentil 5 del VAN, no una pérdida máxima garantizada) y dictamen por **el modelo gratuito que responda de la cadena** —la pantalla declara cuál fue y si es en vivo o respaldo local— con respaldo determinista si falla el proveedor.
- **Consistencia Operativa de Montecarlo**: Invalidación de caché por firma de entradas y veredicto no favorable cuando las métricas simuladas son persistentemente negativas.
- **Ejecución AI Bajo Demanda**: La interpretación Montecarlo y la auditoría AI evitan consultas innecesarias al leer estado previo del flujo.
- **Controles Interactivos de Precisión**: Casilla *Semilla determinista (Seed 42)* con viñeta emergente tipo Pos-it en **HOVER puro por CSS** (sin icono `(?)` ni errores al hacer clic).
- **Auditoría AI Autónoma con Catálogo de Modelos Gratuitos**: Evaluación de fortalezas, riesgos, tácticas de crecimiento y **Dictamen del Consultor Senior de 300 a 400 palabras**. El sistema declara el modelo y el proveedor que generaron el texto, y un solo clic basta: el botón se bloquea mientras la consulta corre y se libera al terminar.
- **Branding Institucional Enmarcado**: Logo oficial enmarcado de **Rentabilidad ECUADOR / Holding GJVcorp** y pie de página interactivo en **todas las páginas de todos los PDFs**.
- **7 Entregables PDF + 2 Excel**:
  1. `OnePager Ejecutivo (PDF A4 Vertical 1 Pág)`
  2. `Análisis Montecarlo de Riesgos (PDF Letter Vertical Multi-pág)`
  3. `Investment Business Report (PDF A4 Horizontal 20 Págs)`
  4. `Anexo Técnico-Financiero Auditor (PDF A4 Vertical Multi-pág)`
  5. `Informe de Auditoría AI (PDF Letter Vertical Multi-pág)`
  6. `Estado de Situación Financiera proyectado (PDF A4, formato SCVS, 376 casilleros, 8 páginas)`
  7. `Estado de Resultado Integral proyectado (PDF A4, formato SCVS, 246 casilleros, 6 páginas)`
  8. `Modelo Financiero Completo (Excel .xlsx Multi-pestaña)`
  9. `EEFF NIIF (Excel, estructura completa del formulario con el Año 1)`

  El formulario informa **un solo ejercicio** (Año 1) y los dos documentos PDF llevan el nombre
  oficial `RUC_ANIO_…`.
- **Respaldo Automático de Código**: Script batch local `00 backup GJVcorp_BusinessPLAN.bat` con incremento de versión automático (`vNNN GJVcorp_BusinessPLAN.zip`).

---

## Tecnologías Utilizadas

- Python 3.11+
- Streamlit
- Pandas & NumPy
- Matplotlib & Plotly
- FPDF2 & OpenPyXL
- **Modelos gratuitos por HTTP** (`requests`): OVHcloud AI Endpoints, Kilo Code, Cloudflare Workers AI, Cerebras, Groq, Google AI Studio y OpenRouter `:free`
- Cuotas en SQLite (`ai_quota.py`) y catálogo declarativo (`ai_catalog.json`)
- Batch `.bat` para respaldos de código

---

## Estructura del Proyecto

```text
GJVcorp_BusinessPLAN/
|-- 00 backup GJVcorp_BusinessPLAN.bat
|-- GJVbp.py                 # Interfaz principal Streamlit y pestañas de trabajo
|-- finance.py               # Motor financiero, simulación Montecarlo y KPIs
|-- ai_auditor.py            # Auditoría e interpretación por IA (normaliza el texto del modelo)
|-- ai_providers.py          # Adaptadores de proveedores gratuitos, cadenas y credenciales
|-- ai_quota.py              # Cuota compartida (SQLite) por proveedor y por usuario
|-- ai_catalog.json          # Catálogo de proveedores, modelos y cadenas de respaldo
|-- niif_mapping.py          # Mapeo a cuentas NIIF Supercias y validaciones de cuadre
|-- legal_constraints.py     # Etiqueta PROYECCIÓN y textos prohibidos en proyecciones
|-- exporters.py             # 7 PDF, 2 Excel y los dos documentos del formulario SCVS
|-- ui_helpers.py            # Utilidades puras: formato, caché Montecarlo, histograma
|-- version.py               # Versión única de la aplicación (fuente de verdad)
|-- test_finance.py          # Pruebas unitarias de rigor financiero
|-- test_regressions.py      # Pruebas de regresión
|-- test_integridad.py       # Integridad cruzada y higiene del código
|-- test_niif_mapping.py     # Cuadre y validaciones del formulario NIIF
|-- test_ai_providers.py     # Política de gratuidad, adaptadores y cadenas
|-- test_ai_quota.py         # Cuota persistente y rotación de claves
|-- tools/                   # Utilidades de verificación (catálogo de IA)
|-- assets/
|   |-- 00 CHANGELOG GJVcorp_BusinessPLAN.md
|   |-- 00 GJVcorp Sistema Business Plan.md
|   |-- MANUAL_OPERATIVO_USUARIO.md
|   |-- README.md
|   |-- niif/                # Catálogo NIIF Supercias (ESF y ERI) y scripts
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

*GJVcorp Business Plan Platform v0.81 — Desarrollado por Business Plan Studio powered by rentabilidadECUADOR.*
