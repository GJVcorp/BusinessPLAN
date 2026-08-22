# 🚀 GJVcorp Business Plan Platform (v0.63)

Aplicación local en Python + Streamlit para estructurar, simular con Montecarlo & IA en vivo, auditar autónomamente con Inteligencia Artificial y exportar **planes de negocio ejecutivos de nivel bancario e inversionista**.

---

## 📦 Entregables Principales Generados

1. 📌 **OnePager Ejecutivo — Investment Teaser (PDF 1 Página):** Hoja resumen en 4 cuadrantes con propuesta de valor, rentabilidad y contactos.
2. 🎲 **Análisis de Riesgo Montecarlo & Dictamen IA (PDF Multi-Página):** Evaluación estocástica en 5,000 iteraciones con Campana de Gauss en alta resolución, matriz de percentiles, VaR 95% e interpretación ejecutiva por **Gemini 2.5 Flash**.
3. 📄 **Investment Business Report (PDF 20 Páginas A4 Horizontal):** Presentación ejecutiva visual estilo *Pitch Deck* ("Answer First") con KPIs gigantes, gráficos, 4 pilares estratégicos defensivos y análisis de sensibilidad.
4. 📑 **Anexo Técnico-Financiero Auditor (PDF A4 Vertical):** Dossier contable completo con P&L proyectado a 5 años, flujo mensual/anual de caja, balance de situación cuadrado, liquidación de IVA, nómina IESS y tablas de amortización.
5. 🧠 **Informe de Auditoría AI del Plan de Negocios (PDF Letter Vertical):** Evaluación cualitativa y cuantitativa autónoma emitida por asistentes AI (`Gemini 2.5 Flash`, `Llama 3.1`, `Gemma 2`) con fortalezas, riesgos, tácticas y Dictamen del Consultor Senior (300-400 palabras).
6. 📊 **Modelo Financiero Completo en Excel (`.xlsx`):** Hoja de cálculo dinámica multipestaña con fórmulas auditables, desglose de nómina, depreciaciones y amortización.

---

## 🎲 Simulación Montecarlo & Interpretación en Vivo

- **Layout Dividido**: Visualización estocástica con Campana de Gauss a la izquierda y panel vivo de dictamen bancario por IA a la derecha.
- **Tabla de Escenarios a Ancho Completo**: Visualización desplegada al 100% de ancho de pantalla.
- **Viñeta Neón en Hover (CSS)**: Tooltip informativo emergente al pasar el ratón sobre *Semilla determinista (Seed 42)* sin icono `(?)` ni errores al hacer clic.

---

## 🎨 Branding Institucional Enmarcado

Todos los PDFs entregables cuentan con:
- **Logo Enmarcado:** `Rentabilidad ECUADOR / Holding GJVcorp` ubicado en la esquina superior derecha de **todas las páginas** enmarcado en contenedor blanco.
- **Pie de Página Interactivo:** `Business Plan Studio · powered by rentabilidadECUADOR` con enlace interactivo directo al hacer clic dentro del PDF.

---

## 💻 Instalación y Ejecución Local

```powershell
# 1. Crear entorno virtual
python -m venv .venv

# 2. Activar entorno virtual
.\.venv\Scripts\Activate.ps1

# 3. Instalar dependencias
pip install -r requirements.txt

# 4. Ejecutar la aplicación
streamlit run GJVbp.py
```

La aplicación se abrirá automáticamente en tu navegador en `http://localhost:8501`.

---

## 🧪 Pruebas Unitarias

```powershell
.\.venv\Scripts\python.exe -m unittest test_finance.py
```

Las pruebas verifican:
- Cuadre contable del balance de situación en todos los años.
- Conversión de tasa efectiva anual y amortización sistema francés.
- Generación limpia y sin errores de los 5 entregables PDF y el modelo Excel.
- Motores de auditoría financiera e Inteligencia Artificial.

---

## 📦 Estructura del Proyecto

```text
GJVcorp_BusinessPLAN/
├── GJVbp.py                 # Interfaz Streamlit y experiencia de usuario
├── finance.py               # Motor financiero multi-anual, Montecarlo y auditoría
├── ai_auditor.py            # Motor de Auditoría AI e Interpretación por IA
├── exporters.py             # Generador de los 5 PDFs y del modelo Excel
├── test_finance.py          # Suite de pruebas unitarias
├── requirements.txt         # Dependencias Python
├── 00 backup GJVcorp_BusinessPLAN.bat # Respaldo versionado en ZIP
└── assets/                  # Documentación oficial y recursos gráficos
    ├── MANUAL_USUARIO.md    # Manual oficial del usuario detallado
    ├── README.md            # Guía del proyecto
    ├── 00 CHANGELOG GJVcorp_BusinessPLAN.md # Trazabilidad de cambios
    └── logo-rentabilidad-ecuador.png
```

---

*GJVcorp Business Plan Platform v0.63 — Powered by rentabilidadECUADOR.*
