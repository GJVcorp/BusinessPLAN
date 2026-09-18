# 🚀 GJVcorp Business Plan Platform (v0.81)

Aplicación local en Python + Streamlit para estructurar, simular con Montecarlo e IA bajo demanda, auditar autónomamente con Inteligencia Artificial y exportar **planes de negocio ejecutivos de nivel bancario e inversionista**.

---

## 📦 Entregables Principales Generados

1. 📌 **OnePager Ejecutivo — Investment Teaser (PDF 1 Página):** Hoja resumen en 4 cuadrantes con propuesta de valor, rentabilidad y contactos.
2. 🎲 **Análisis de Riesgo Montecarlo & Dictamen IA (PDF Multi-Página):** Evaluación estocástica en 5,000 iteraciones con la distribución del VAN en alta resolución, matriz de percentiles, VaR 95 % (percentil 5 del VAN) e interpretación ejecutiva por **modelos gratuitos de varios proveedores**, con respaldo determinista local identificado cuando ninguno responde. La pantalla declara siempre qué modelo generó el texto y si fue en vivo o de respaldo.
3. 📄 **Investment Business Report (PDF 20 Páginas A4 Horizontal):** Presentación ejecutiva visual estilo *Pitch Deck* ("Answer First") con KPIs gigantes, gráficos, 4 pilares estratégicos defensivos y análisis de sensibilidad.
4. 📑 **Anexo Técnico-Financiero Auditor (PDF A4 Vertical):** Dossier contable completo con P&L proyectado a 5 años, flujo mensual/anual de caja, balance de situación cuadrado, liquidación de IVA, nómina IESS y tablas de amortización.
5. 🧠 **Informe de Auditoría AI del Plan de Negocios (PDF Letter Vertical):** Evaluación cualitativa y cuantitativa autónoma emitida por **modelos gratuitos de varios proveedores** (DeepSeek, GPT-OSS, Gemini, Llama, Gemma, Qwen, GLM, Kimi) con fortalezas, riesgos, tácticas y Dictamen del Consultor Senior (300-400 palabras). El catálogo vive en `ai_catalog.json` y solo admite proveedores con capa gratuita permanente, sin tarjeta y remotos.
6. 📊 **Modelo Financiero Completo en Excel (`.xlsx`):** Libro multipestaña con tablas calculadas del modelo, desglose de nómina, depreciaciones y amortización listo para análisis y auditoría. El exportador no promete fórmulas embebidas; entrega resultados calculados y consistentes con la app.
7. 📑 **Estado de Situación Financiera proyectado (PDF, formato SCVS):** los **376 casilleros** del formulario oficial (códigos 1, 2 y 3) con el Año 1 de la proyección, la cabecera de identificación (RUC, expediente, año) y el bloque de cierre. **El formulario informa un solo ejercicio.**
8. 📑 **Estado de Resultado Integral proyectado (PDF, formato SCVS):** los **246 casilleros** del formulario (códigos 4 a 8), con la misma cabecera y el mismo cierre.
9. 📊 **EEFF NIIF (Excel):** estructura completa del formulario con la columna del Año 1, más las hojas de cuadre, clasificación y notas metodológicas, para transcribir al portal.

Los nombres de archivo de los dos documentos son los oficiales: `RUC_ANIO_Balance_Estado_de_Situacion_Financiera.pdf` y `RUC_ANIO_Estado_de_Resultado_Integral.pdf`.

---

## 🎲 Simulación Montecarlo & Interpretación en Vivo

- **Layout Dividido**: Visualización de la distribución estocástica del VAN a la izquierda y panel vivo de dictamen bancario por IA a la derecha.
- **Tabla de Escenarios a Ancho Completo**: Visualización desplegada al 100% de ancho de pantalla.
- **Viñeta Neón en Hover (CSS)**: Tooltip informativo emergente al pasar el ratón sobre *Semilla determinista (Seed 42)* sin icono `(?)` ni errores al hacer clic.
- **Dictamen Coherente con el Riesgo**: El veredicto Montecarlo ya no aprueba proyectos con métricas persistentemente negativas.
- **Invalidación de Caché por Firma**: Al cambiar entradas financieras o parámetros de la simulación, los resultados Montecarlo y su interpretación se regeneran para evitar datos obsoletos.
- **IA Bajo Demanda**: La interpretación Montecarlo y la auditoría AI no disparan consultas ansiosas; sólo se ejecutan cuando corresponde al flujo del usuario.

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
.\.venv\Scripts\python.exe -m unittest discover -s . -p "test_*.py"
```

Las pruebas verifican:
- Cuadre contable del balance de situación en todos los años, incluidos el 15 % de participación de trabajadores y la reserva legal.
- Conversión de tasa efectiva anual y amortización sistema francés.
- Generación limpia y sin errores de los entregables: 7 PDF y 2 Excel, incluidos los dos documentos del formulario SCVS (376 y 246 casilleros, 8 y 6 páginas).
- Cuadre del formulario NIIF Supercias (activo = pasivo + patrimonio y cadena de resultados).
- Política de gratuidad del catálogo de IA, adaptadores, cadenas de respaldo, cuota compartida y rotación de claves.
- Que ningún PDF escriba «?» en lugar de la tipografía del modelo y que la interfaz no prometa un tiempo de espera que no controla.
- Ciclo del bloqueo del botón de auditoría: bloqueado mientras corre, libre al terminar.

---

## 💾 Respaldo Versionado del Proyecto

Para generar un respaldo ZIP incremental del código y la documentación:

```powershell
& ".\00 backup GJVcorp_BusinessPLAN.bat"
```

El batch:
- Copia carpetas y archivos útiles del proyecto a una carpeta temporal.
- Excluye `.venv`, `.git`, cachés, tooling y ZIPs ya generados.
- Crea automáticamente el siguiente archivo versionado con formato `vNNN GJVcorp_BusinessPLAN.zip`.

---

## 📦 Estructura del Proyecto

```text
GJVcorp_BusinessPLAN/
├── GJVbp.py                 # Interfaz Streamlit y experiencia de usuario
├── finance.py               # Motor financiero multi-anual, Montecarlo y KPIs
├── ai_auditor.py            # Auditoría e interpretación por IA
├── ai_providers.py          # Proveedores gratuitos, cadenas y credenciales
├── ai_quota.py              # Cuota compartida (SQLite) por proveedor y usuario
├── ai_catalog.json          # Catálogo declarativo de modelos y cadenas
├── niif_mapping.py          # Mapeo NIIF Supercias y validaciones de cuadre
├── legal_constraints.py     # Etiqueta PROYECCIÓN y textos prohibidos
├── exporters.py             # 7 PDF, 2 Excel y los dos documentos del formulario SCVS
├── ui_helpers.py            # Utilidades puras: formato, caché Montecarlo, histograma
├── version.py               # Versión única de la aplicación (fuente de verdad)
├── test_*.py                # Suites: finanzas, regresiones, integridad, NIIF, IA y cuota
├── tools/                   # Verificación del catálogo de IA contra los proveedores
├── requirements.txt         # Dependencias Python
├── .env.example             # Plantilla de claves gratuitas (copiar a .env)
├── 00 backup GJVcorp_BusinessPLAN.bat # Respaldo versionado en ZIP
└── assets/                  # Documentación oficial y recursos gráficos
    ├── MANUAL_OPERATIVO_USUARIO.md    # Manual operativo y oficial de uso
    ├── index.md             # Índice del sistema y de la documentación
    ├── README.md            # Guía del proyecto
    ├── 00 GJVcorp Sistema Business Plan.md # Descriptivo del sistema
    ├── 00 CHANGELOG GJVcorp_BusinessPLAN.md # Trazabilidad de cambios
    ├── 00 PLAN IMPLEMENTACION IA + EEFF NIIF.md # Plan de los dos hilos
    ├── niif/                # Catálogo NIIF Supercias (ESF y ERI) y scripts
    ├── logo-rentabilidad-ecuador.png
    └── montecarlo_explainer.mp4
```

---

*GJVcorp Business Plan Platform v0.81 — Powered by rentabilidadECUADOR.*
