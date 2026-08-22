# 📘 MANUAL OFICIAL DEL USUARIO — v0.63
# Sistema de Modelación Financiera, Simulación Montecarlo & Auditoría AI de Planes de Negocio

---

## 📑 ÍNDICE GENERAL

1. [Visión General & Objetivos del Sistema](#-1-visión-general--objetivos-del-sistema)
2. [Los 5 Entregables PDF + 1 Excel de Salida](#-2-los-5-entregables-pdf--1-excel-de-salida)
3. [Navegación e Interfaz Principal](#-3-navegación-e-interfaz-principal)
   - [Hero Header & Botón de Auditoría AI](#hero-header--botón-de-auditoría-ai)
   - [Banda de Métricas KPI a Ancho Completo (100% Width)](#banda-de-métricas-kpi-a-ancho-completo-100-width)
   - [Menú Lateral (Sidebar) — Parámetros Globales & Borradores](#menú-lateral-sidebar--parámetros-globales--borradores)
4. [Guía Paso a Paso por Pestañas de Trabajo](#-4-guía-paso-a-paso-por-pestañas-de-trabajo)
   - [Paso 1: Pestaña 1 — Modelo Estructurado (Ingreso de Cifras)](#paso-1-pestaña-1--modelo-estructurado-ingreso-de-cifras)
   - [Paso 2: Pestaña 2 — Perfil del Proyecto (Formulario Cualitativo & Plantillas)](#paso-2-pestaña-2--perfil-del-proyecto-formulario-cualitativo--plantillas)
   - [Paso 3: Pestaña 3 — Redacción & Auditoría Narrativa Coherente](#paso-3-pestaña-3--redacción--auditoría-narrativa-coherente)
   - [Paso 4: Pestaña 4 — Simulación Montecarlo & Interpretación por IA](#paso-4-pestaña-4--simulación-montecarlo--interpretación-por-ia)
   - [Paso 5: Pestaña 5 — Personalización del OnePager Teaser](#paso-5-pestaña-5--personalización-del-onepager-teaser)
   - [Paso 6: Pestaña 6 — Dashboard 3D Tridimensional Interactivo](#paso-6-pestaña-6--dashboard-3d-tridimensional-interactivo)
   - [Paso 7: Pestaña 7 — Centro de Descargas Ejecutivas & Contables](#paso-7-pestaña-7--centro-de-descargas-ejecutivas--contables)
5. [Motor de Simulación Montecarlo & Dictamen por IA](#-5-motor-de-simulación-montecarlo--dictamen-por-ia)
   - [Layout Dividido & Tarjetas KPI de Tamaño Optimizado](#layout-dividido--tarjetas-kpi-de-tamaño-optimizado)
   - [Panel Vivo de Interpretación Ejecutiva (Gemini 2.5 Flash)](#panel-vivo-de-interpretación-ejecutiva-gemini-25-flash)
   - [Viñeta / Pos-it Emergente Neón en Hover Puro (CSS)](#viñeta--pos-it-emergente-neón-en-hover-puro-css)
   - [Reporte Institucional Montecarlo en PDF](#reporte-institucional-montecarlo-en-pdf)
6. [Auditoría AI Autónoma con 3 Motores Inteligentes](#-6-auditoría-ai-autónoma-con-3-motores-inteligentes)
   - [Asistentes AI Disponibles (Gemini 2.5 Flash, Llama 3.1, Gemma 2)](#asistentes-ai-disponibles)
   - [Requisito de Validación Mínima de Datos](#requisito-de-validación-mínima-de-datos)
   - [Estructura del Dictamen & Opinión del Consultor Senior](#estructura-del-dictamen--opinión-del-consultor-senior)
7. [Branding Oficial & Estándares Visuales en PDFs](#-7-branding-oficial--estándares-visuales-en-pdfs)
   - [Logo Enmarcado Institucional (Todas las Páginas)](#logo-enmarcado-institucional-todas-las-páginas)
   - [Pie de Página Oficial con Link Interactivo Directo](#pie-de-página-oficial-con-link-interactivo-directo)
8. [Preguntas Frecuentes & Resolución de Problemas](#-8-preguntas-frecuentes--resolución-de-problemas)

---

## 📌 1. Visión General & Objetivos del Sistema

El **Sistema de Modelación Financiera y Planes de Negocio Ejecutivos (GJVcorp Business Plan Platform v0.63)** es un entorno tecnológico integral de escritorio en Python + Streamlit, diseñado para estructurar, auditar, simular y exportar propuestas de inversión de nivel bancario e institucional.

El sistema combina:
- **Motor Financiero Multi-anual:** Cálculo determinista a 3, 4, 5, 6 o 7 años con estados financieros completos (P&L, Flujo de Caja, Balance de Situación cuadrado, IVA, amortizaciones e IESS de Ecuador).
- **Motor de Simulación Montecarlo con IA en Vivo:** 5,000 iteraciones estocásticas para evaluar el riesgo de volatilidad en precios y volúmenes, combinadas con un panel vivo de interpretación ejecutiva impulsado por **Gemini 2.5 Flash**.
- **Auditoría AI Autónoma:** Tres asistentes de Inteligencia Artificial (`Gemini 2.5 Flash`, `Llama 3.1`, `Gemma 2`) que interpretan globalmente el proyecto para dictaminar Fortalezas, Riesgos, Recomendaciones y una redacción motivacional de **300 a 400 palabras** como Consultor Senior.
- **Branding Institucional Enmarcado:** Incorporación automática del logo oficial de **Rentabilidad ECUADOR / Holding GJVcorp** enmarcado en la parte superior derecha y pie de página con enlace interactivo en **todas las páginas de todos los PDFs entregables**.

---

## 🔬 Integración de Modelos Estadísticos & Inteligencia Artificial

La plataforma combina dos pilares analíticos avanzados para blindar la factibilidad y resiliencia del plan de negocios:

1. **Modelos Estadísticos Estocásticos (Simulación Montecarlo - 5,000 Iteraciones):**
   - Ejecuta 5,000 iteraciones analíticas simulando simultáneamente variaciones en cantidades vendidas y precios unitarios dentro de rangos pesimistas, esperados y optimistas.
   - Genera la curva de distribución de frecuencias (Campana de Gauss) del Valor Actual Neto (VAN).
   - Calcula métricas clave de resiliencia: Probabilidad de Ganancia (VAN > $0), Percentil P10 (Escenario Pesimista), Percentil P50 (Mediana), Percentil P90 (Escenario Optimista) y el Valor en Riesgo (VaR 95%).

2. **Dictamen Ejecutivo de Montecarlo por IA (Gemini 2.5 Flash):**
   - Redacta autónomamente un panel estructurado en 3 bloques:
     1. *Indicadores Clave de Riesgo*
     2. *Análisis de la Campana de Gauss y Escenarios*
     3. *Veredicto para Inversionistas y Comité de Riesgo*

---

## 📦 2. Los 5 Entregables PDF + 1 Excel de Salida

El sistema genera automáticamente **6 archivos independientes** para cubrir distintos perfiles de audiencia:

| Entregable | Formato / Orientación | Extensión | Audiencia & Propósito |
| :--- | :--- | :--- | :--- |
| **📌 1. OnePager Ejecutivo** | PDF Letter Vertical | 1 Página | **Prospectos & Comités Rápidos:** Resumen ejecutivo de 1 página en 4 cuadrantes con propuesta de valor, KPIs y datos de contacto. |
| **🎲 2. Análisis Montecarlo** | PDF Letter Vertical | Multi-página | **Comités de Riesgo & Inversionistas:** Reporte de resiliencia estocástica con gráfica de Campana de Gauss, matriz de percentiles e interpretación IA en vivo. |
| **📄 3. Investment Deck** | PDF Letter Horizontal | 20 Páginas | **Inversionistas & Fondos de Capital:** Documento visual estilo *Pitch Deck* con conclusiones *"Answer First"*, KPIs gigantes y 4 pilares defensivos. |
| **📑 4. Anexo Financiero** | PDF Letter Vertical | Paginación Dinámica | **Bancos, Contadores & Auditores:** Dossier contable completo con P&L, flujo mensual/anual, balance de situación cuadrado, liquidación de IVA y nómina IESS. |
| **🧠 5. Auditoría AI del Plan** | PDF Letter Vertical | Multi-página | **Directorio & Promotores:** Evaluación integral emitida por la IA con fortalezas, riesgos, tácticas de crecimiento y Dictamen del Consultor Senior. |
| **📊 6. Modelo Completo Excel** | Hoja de Cálculo (`.xlsx`) | Multipestaña | **Analistas Financieros:** Hoja de trabajo dinámica con fórmulas auditables, desglose de nómina, depreciaciones y tablas de amortización. |

---

## 🖥️ 3. Navegación e Interfaz Principal

### Hero Header & Botón de Auditoría AI

📍 **Elementos clave:**
1. **Tarjeta de Marca Institucional:** Tarjeta estilizada con el logo oficial de **Rentabilidad ECUADOR / Holding GJVcorp**.
2. **Sub-contenedor de Auditoría AI:**
   - **Desplegable de Selección de Asistente:** Permite elegir entre `Gemini 2.5 Flash`, `Llama 3.1` y `Gemma 2`.
   - **Botón 3D `Auditoría AI del Plan de Negocios`:** Dispara la evaluación ejecutiva en ventana modal (`dialog`).
   - **Limpieza Instantánea:** Al cambiar el modelo en el desplegable o re-ejecutar, la auditoría anterior se actualiza automáticamente.

---

### Banda de Métricas KPI a Ancho Completo (100% Width)

📍 **Indicadores mostrados:**
- **`Ingresos Año 1 ($)`**: Facturación bruta proyectada en el primer año.
- **`EBITDA Año 1 ($)`**: Utilidad antes de intereses, impuestos, depreciaciones y amortizaciones.
- **`Inversión Requerida ($)`**: Suma de inversión en activos fijos (CAPEX) más capital de trabajo inicial.
- **`VAN Estimado ($)`**: Valor Actual Neto calculado a la tasa de descuento fijada (ej. 12%).
- **`TIR Anual (%)`**: Tasa Interna de Retorno comparada contra el costo de capital.

---

### Menú Lateral (*Sidebar*) — Parámetros Globales & Borradores

📍 **Controles disponibles:**
1. **Datos Generales:** Razón social, figura jurídica, alcance geográfico, enfoque del cliente y propósito del negocio.
2. **Financiación y Deuda:** Horizonte de proyección (3 a 7 años), monto del préstamo, tasa de interés y plazo.
3. **Supuestos Financieros & IVA:** Tasa de descuento, régimen laboral IESS (12.15% patronal), impuesto a la renta y gestión de IVA.
4. **Gestión de Borradores JSON:** `💾 Guardar borrador`, `📂 Cargar borrador` y `🗑️ Limpiar todo`.

---

## 📝 4. Guía Paso a Paso por Pestañas de Trabajo

### Paso 1: Pestaña 1 — Modelo Estructurado (Ingreso de Cifras)
Ingreso de cifras numéricas a través de 4 tablas interactivas (Líneas de negocio, Nómina, Gastos OPEX e Inversiones CAPEX).

### Paso 2: Pestaña 2 — Perfil del Proyecto (Formulario Cualitativo & Plantillas)
Redacción de la memoria descriptiva con 14 plantillas temáticas profesionales (*Reciclaje Industrial, Agroindustria, Software SaaS, Manufactura, etc.*).

### Paso 3: Pestaña 3 — Redacción & Auditoría Narrativa Coherente
Inspección de consistencia entre textos y números con semáforos de coherencia y botón ⚡ `Insertar/Alinear datos financieros`.

### Paso 4: Pestaña 4 — Simulación Montecarlo & Interpretación por IA
- **Entorno Dividido**: Gráfica estocástica de la Campana de Gauss a la izquierda y panel vivo de dictamen IA a la derecha.
- **Tabla de Percentiles a Ancho Completo (100%)**: Visualización cómoda de todos los escenarios P10, P25, P50, P75, P90 y VaR 95%.
- **Viñeta Neón en Hover (CSS)**: Explicación de la *Semilla determinista (Seed 42)* al pasar el cursor sobre el texto.
- **Botón Simétrico de Exportación**: `🖨️ Descargar Informe MONTECARLO (PDF)` en la columna de control.

### Paso 5: Pestaña 5 — Personalización del OnePager Teaser
Configuración del resumen de 1 página con cuadrantes, frase inspiradora y datos de contacto.

### Paso 6: Pestaña 6 — Dashboard 3D Tridimensional Interactivo
Panel de visualización tridimensional en 360° para P&L, cascada de flujo de caja y punto de equilibrio.

### Paso 7: Pestaña 7 — Centro de Descargas Ejecutivas & Contables
Punto central para exportar todos los entregables (OnePager, Análisis Montecarlo, Investment Deck, Anexo Financiero y Modelo Excel).

---

## 🎲 5. Motor de Simulación Montecarlo & Dictamen por IA

### Layout Dividido & Tarjetas KPI de Tamaño Optimizado
- Tarjetas `st.metric` con tipografía ajustada a `1.3rem` para mostrar números de 6 cifras completos y sin truncamientos `...`.
- Columna izquierda con métricas de riesgo e histograma estocástico Plotly.
- Columna derecha con panel de interpretación por **Gemini 2.5 Flash** con animación *fade-in*.

### Viñeta / Pos-it Emergente Neón en Hover Puro (CSS)
- Oculta el icono predeterminado `(?)` y aplica un resplandor neón cian (`#38bdf8`) con fondo azul oscuro (`#0f172a`).
- Se activa fluidamente al pasar el mouse por el texto **`Semilla determinista (Seed 42)`** sin necesidad de hacer clic ni desmarcar la casilla por error.

### Reporte Institucional Montecarlo en PDF
- Renderiza la Campana de Gauss en alta resolución centrada en la página 1.
- Mantiene el encabezado oscuro con logo enmarcado en **todas las páginas**.
- Descarga con el nombre estandarizado `Interpretacion_Financiera_Montecarlo.pdf`.

---

## 🎨 6. Branding Oficial & Estándares Visuales en PDFs

### Logo Enmarcado Institucional (Todas las Páginas)
- Marco protector blanco con borde fino (`DF`) en la esquina superior derecha (`x=162, y=3`).
- Renderizado de `assets/logo-rentabilidad-ecuador.png` (**Rentabilidad ECUADOR / Holding GJVcorp**).
- Presente automáticamente en **todas las páginas** de los 5 entregables PDF.

### Pie de Página Oficial con Link Interactivo Directo
- Presente en la parte inferior de todas las páginas de todos los PDFs.
- Enlace interactivo a la derecha: **`Business Plan Studio · powered by rentabilidadECUADOR`**.

---

## ❓ 7. Preguntas Frecuentes & Troubleshooting

### 1. ¿Cómo funciona la Semilla determinista (Seed 42)?
La semilla fija congela el generador aleatorio para reproducir exactamente las mismas 5,000 iteraciones en cada simulación. Esto garantiza consistencia en auditorías e informes bancarios. Para explorar variaciones aleatorias libres en tiempo real, simplemente desmarca la casilla antes de ejecutar la simulación.

### 2. ¿Los informes descargados en la Pestaña 4 y Pestaña 7 son idénticos?
**Sí.** Ambos botones descargan el mismo reporte institucional de Montecarlo con gráfica de Gauss, tabla de percentiles e interpretación por IA, guardando el archivo bajo el nombre `Interpretacion_Financiera_Montecarlo.pdf`.

---

*GJVcorp Business Plan Platform v0.63 — Desarrollado por Business Plan Studio powered by rentabilidadECUADOR.*
