# CHANGELOG GJVcorp_BusinessPLAN

Todos los cambios relevantes del proyecto deben registrarse aquí.

---

## v0.63 - 2026-08-22

### Motor de Simulación Montecarlo & Interpretación por IA en Vivo
- **Dictamen Financiero por IA (`ai_auditor.py`)**: Implementación de `generate_monte_carlo_interpretation()` potenciado por **Gemini 2.5 Flash** (con fallback local bancario de respaldo) que emite análisis cualitativo estocástico en 3 secciones estructuradas.
- **Visualización Dividida en Pestaña 4 (`GJVbp.py`)**:
  - Columna izquierda con tarjetas KPI de riesgo (font-size `1.3rem` libre de truncamiento `...`), histograma estocástico Plotly y tabla de percentiles a **ancho completo de pantalla (100%)**.
  - Columna derecha con contenedor vivo *`📊 Interpretación Ejecutiva del Análisis`* animado con `fade-in`.
- **Viñeta / Pos-it Neón en Hover Puro (CSS)**:
  - Ocultamiento de icono `(?)` y diseño de tooltip flotante en hover al pasar sobre el texto **`Semilla determinista (Seed 42)`** sin necesidad de hacer clic ni errores de desmarcado.
- **Botón Simétrico de Exportación**:
  - Reubicación del botón `🖨️ Descargar Informe MONTECARLO (PDF)` en la columna de control con el mismo ancho y alineación que `🎲 Ejecutar Simulación Montecarlo`.

### Reporte Institucional Montecarlo en PDF (`exporters.py`)
- **Visualización de Campana de Gauss**: Renderizado estático en alta resolución (150 DPI) con matplotlib del histograma de probabilidades incrustado en la primera página.
- **Branding Multi-página**: Definición de `header(self)` institucional en `MonteCarloInterpPDF` que proyecta la barra azul oscuro y el **logotipo oficial enmarcado de Rentabilidad ECUADOR** en la esquina superior derecha de **todas las páginas**.
- **Unificación de Descargas**: Sincronización entre Pestaña 4 y Pestaña 7 para exportar el mismo archivo `Interpretacion_Financiera_Montecarlo.pdf` con pie de página interactivo.

### Datos por Defecto & Ajuste Corporativo
- Razón Social: `GJVrecycle S.A. - División PLÁSTICOS Y POLÍMEROS`.
- Modelo de Operación: Planta industrial de 600 m² en Zona Industrial de Manta con subestación eléctrica de 150 kVA, 51 Tn/mes de capacidad y 7 empleados bajo régimen IESS.
- Estructura Patrimonial: $95,100.00 USD en aportación de capital en especie del promotor (maquinaria 0% IVA Art. 54 LRTI + permisos).

---

## v0.55 - 2026-08-22

### Auditoría AI Autónoma & Dictamen del Consultor Senior
- Integración de 3 motores de IA (`Gemini 2.5 Flash`, `Llama 3.1`, `Gemma 2`) en `ai_auditor.py` con total autonomía interpretativa sobre el plan global.
- Inclusión del **Dictamen y Opinión del Consultor Senior (300 a 400 palabras)** con tono motivacional y profesional, contrastando el plan con información del sector e internet.
- Implementación de pre-validación de datos suficientes antes de permitir la ejecución de la auditoría.
- Limpieza reactiva instantánea del resultado previa al cambiar de modelo (`on_change=reset_ai_audit_results`) o al presionar `Ejecutar Auditoría AI`.

### Branding Institucional & 5 Entregables PDF
- Generación de **5 PDFs Entregables + 1 Excel**:
  1. `OnePager Ejecutivo (PDF A4 Vertical 1 Pág)`
  2. `Análisis Montecarlo de Riesgos (PDF A4 Vertical 1 Pág)`
  3. `Investment Business Report (PDF A4 Horizontal 20 Págs)`
  4. `Anexo Técnico-Financiero Auditor (PDF A4 Vertical)`
  5. `Informe de Auditoría AI (PDF Letter Vertical)`
- Incorporación del **Logo Enmarcado Institucional** (`Rentabilidad ECUADOR / Holding GJVcorp`) en la esquina superior derecha de todas las hojas de todos los PDFs.
- Integración del **Pie de Página Oficial con enlace interactivo de clic directo** (`Business Plan Studio · powered by rentabilidadECUADOR` -> `https://www.youtube.com/shorts/hdSugISiGcE`).

---

## v012 - 2026-08-21

### Renovación Ejecutiva del Reporte de Inversión (Investment Business Report 20 Páginas A4 Horizontal)
- Se desarrolló el generador `InvestmentDeckPDF` en `exporters.py` que reemplaza el informe contable en prosa de 3 páginas por un **Investment Deck de 20 Páginas A4 Horizontal (297mm x 210mm)**.
- Implementación de la metodología *"Answer First"* con conclusiones ejecutivas en la cabecera de cada página.
- Desglose documental por página: Portada, Resumen en 30 Segundos (6 KPIs gigantes), Oportunidad de Mercado, Tesis de Inversión en 4 Pilares Defensivos, Proceso Operativo, Portafolio de Productos, Origen de Ingresos, Mercado B2B, Matriz Competitiva, Infraestructura & Activos Fijos, Economía Unitaria (*Unit Economics* por $/unidad), Embudo Go-To-Market, Gráficos de Ventas/EBITDA a 5 años, Análisis de Sensibilidad (3 Escenarios), Asignación de Capital, Estructura Patrimonial (Aporte Propio vs Deuda), Matriz ROI & VAN/TIR, Matriz de Riesgos & Roadmap.

---

## v001 a v007 - 2026-07-22 / 2026-08-21

### Base del sistema
- Creación de la interfaz Streamlit, motor financiero multi-anual, escenarios, tabla de amortización sistema francés, balance de situación y respaldos versionados en ZIP.
