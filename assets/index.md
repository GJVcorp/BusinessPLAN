# Índice del sistema y de la documentación
## GJVcorp Business Plan Platform · v0.81

Este archivo es el **mapa**: qué hace el sistema, dónde está cada cosa y qué documento leer para
cada tarea. No repite el contenido de los demás documentos; los ordena y los enlaza.

**Manual visual dataPLAN actualizado (17 de septiembre de 2026):**
[PDF](manual_usuario/Manual_usuario_dataPLAN.pdf) ·
[Word editable](manual_usuario/Manual_usuario_dataPLAN.docx) ·
[Fuente de contenido](manual_usuario/Manual_usuario_dataPLAN.md).
Guía para usuarios con 34 páginas, 27 capturas reales, recorridos por tarea y
ejercicios de escenarios. Incorpora la identidad dataPLAN del ecosistema dataempresas.com.
Las capturas conservan los rótulos que muestra la aplicación v0.81.

---

## 1. Qué es el sistema

Aplicación **local** en Python + Streamlit para construir un plan de negocio con enfoque financiero
bancario: captura de supuestos, motor multi-anual (3 a 7 años), tres escenarios, simulación
Montecarlo, auditoría e interpretación con **modelos de IA gratuitos**, y exportación de los
entregables en PDF y Excel, incluida la **proyección de estados financieros en el formato de la
Superintendencia de Compañías, Valores y Seguros (SCVS)**.

- Descripción completa del sistema → [`00 GJVcorp Sistema Business Plan.md`](00%20GJVcorp%20Sistema%20Business%20Plan.md)
- Guía de proyecto y estructura de carpetas → [`README.md`](README.md)

---

## 2. Puesta en marcha

| Paso | Qué hacer |
|---|---|
| 1 | Doble clic en `Iniciar_App_Localhost.bat` (abre el navegador en la dirección local) |
| 2 | Opcional: pegar una clave gratuita en `.env` (plantilla en `.env.example`) para sumar cuota de IA |
| 3 | Cerrar la ventana de la consola para detener la aplicación |

La aplicación **no** necesita internet para calcular, simular ni exportar; solo lo usa si se pide un
dictamen con IA. Detalle de uso diario → [`MANUAL_OPERATIVO_USUARIO.md`](MANUAL_OPERATIVO_USUARIO.md) §3.

---

## 3. Los entregables

Se descargan desde la **pestaña 7** (salvo los indicados). En total: **7 PDF + 2 Excel**.

| Documento | Dónde | Para qué sirve |
|---|---|---|
| OnePager Ejecutivo (PDF) | Pestañas 5 y 7 | Primera presentación del proyecto |
| Análisis Montecarlo (PDF) | Pestañas 4 y 7 | Riesgo, percentiles del VAN y dictamen |
| Investment Deck 20 págs (PDF) | Pestaña 7 | Presentación extensa para inversores |
| Anexo Técnico-Financiero (PDF) | Pestaña 7 | Dossier contable multi-anual |
| Informe de Auditoría AI (PDF) | Ventana de auditoría | Evaluación AI del plan |
| **Estado de Situación Financiera (PDF)** | Pestaña 7 · EEFF NIIF | Balance proyectado, formato SCVS |
| **Estado de Resultado Integral (PDF)** | Pestaña 7 · EEFF NIIF | Resultados proyectados, formato SCVS |
| Modelo Financiero Completo (Excel) | Pestaña 7 | Tablas calculadas del modelo |
| EEFF NIIF (Excel) | Pestaña 7 · EEFF NIIF | Estructura del formulario para transcribir |

---

## 4. Las pestañas

| Pestaña | Contenido |
|---|---|
| 1 · Modelo estructurado | Líneas de negocio, equipo y nómina, gastos, inversiones, financiación |
| 2 · Perfil del proyecto | Textos de identidad, mercado y estrategia |
| 3 · Redacción del plan | Secciones narrativas con auditoría de consistencia |
| 4 · Análisis Montecarlo | Simulación, distribución del VAN y dictamen |
| 5 · OnePager Ejecutivo | Personalización y vista previa del OnePager |
| 6 · Dashboard ejecutivo | Indicadores y gráficos del plan |
| 7 · Estados y exportación | Tablas, EEFF NIIF, descargas y respaldo de datos |

---

## 5. Inteligencia artificial gratuita

- **Catálogo**: `ai_catalog.json` (proveedores, modelos y cadenas de respaldo por tarea). Añadir o
  cambiar un modelo es edición de datos, no de código.
- **Política**: solo proveedores **remotos, gratuitos y sin tarjeta**. La carga del catálogo falla si
  alguno declara lo contrario. Quedan fuera GitHub Models y los modelos locales.
- **Verificación**: `tools/verificar_catalogo_ia.py` contrasta el catálogo con lo que publica cada
  proveedor.
- **Cuota**: `ai_quota.py` (SQLite, compartida entre sesiones). Panel «Límites y cuota de IA» en la
  barra lateral. Varias cuentas por proveedor: `GROQ_API_KEY_2`, `_3`…
- **Trazabilidad**: la pantalla declara **qué modelo y proveedor** produjeron el texto, y si fue en
  vivo o respaldo determinista local.
- **Tiempo**: un solo clic basta; puede tardar varios minutos según la cuota del proveedor. El botón
  se bloquea mientras corre y se libera al terminar.

Detalle operativo → [`MANUAL_OPERATIVO_USUARIO.md`](MANUAL_OPERATIVO_USUARIO.md) §12 y §13.

---

## 6. EEFF en el formato de la SCVS

Dos documentos, uno por formulario, con el **Año 1** de la proyección (el formulario se presenta por
un único ejercicio):

| Documento | Casilleros | Páginas |
|---|---:|---:|
| Estado de Situación Financiera (códigos 1, 2 y 3) | 376 | 8 |
| Estado de Resultado Integral (códigos 4 a 8) | 246 | 6 |

- **Medidas del formato**: A4 (595 × 842 pt), márgenes de 21 pt, bloque de identificación de
  179/90/282 pt con filas de 13 pt, tabla de datos de 371/90/90 pt con filas de 12 pt, Helvetica 6 pt
  (columna CUENTA a 5,5 pt), azul SCVS RGB(23, 66, 150).
- **Datos de identificación**: RUC, expediente y año se escriben en la propia sección y viajan en el
  borrador. Lo que falte se imprime «NO DISPONIBLE» (igual que la dirección y la fecha de la junta).
- **Nombre del archivo**: `RUC_ANIO_Balance_Estado_de_Situacion_Financiera.pdf` y
  `RUC_ANIO_Estado_de_Resultado_Integral.pdf`.
- **Se imprimen todas las filas**, incluidas las de valor `0.00`, y cada descripción ocupa una sola
  línea, de modo que un extractor posterior nunca pierda un casillero.
- **Sin declaración jurada**: el documento se identifica como PROYECCIÓN y el bloque de cierre lo
  explica (`legal_constraints.py`).
- **Catálogo oficial**: `assets/niif/supercias_catalogo_esf.json` (376) y `..._eri.json` (246);
  clasificación editable en `assets/niif/niif_clasificacion.json`.
- **Código**: `niif_mapping.py` (mapeo y cuadre) y `create_scvs_eeff_pdf()` en `exporters.py`.

---

## 7. Documentación disponible

| Archivo | Para qué sirve |
|---|---|
| [`index.md`](index.md) | **Este archivo**: mapa del sistema y de la documentación |
| [`README.md`](README.md) | Guía del proyecto: entregables, instalación, estructura, pruebas |
| [`MANUAL_OPERATIVO_USUARIO.md`](MANUAL_OPERATIVO_USUARIO.md) | Manual de uso: pestaña por pestaña, IA, NIIF, problemas frecuentes |
| [`00 GJVcorp Sistema Business Plan.md`](00%20GJVcorp%20Sistema%20Business%20Plan.md) | Descriptivo técnico del sistema |
| [`00 CHANGELOG GJVcorp_BusinessPLAN.md`](00%20CHANGELOG%20GJVcorp_BusinessPLAN.md) | Trazabilidad de cambios, versión por versión |
| [`00 PLAN IMPLEMENTACION IA + EEFF NIIF.md`](00%20PLAN%20IMPLEMENTACION%20IA%20+%20EEFF%20NIIF.md) | Plan de los dos hilos (IA gratuita y EEFF NIIF) y su estado |
| [`niif/README.md`](niif/README.md) | Catálogo NIIF de la SCVS y scripts de extracción |

---

## 8. Versiones, cambios y respaldos

| Elemento | Dónde |
|---|---|
| Versión vigente (fuente de verdad) | `version.py` → `APP_VERSION` |
| Historial de cambios | [`00 CHANGELOG GJVcorp_BusinessPLAN.md`](00%20CHANGELOG%20GJVcorp_BusinessPLAN.md) |
| Respaldos versionados | `vNNN GJVcorp_BusinessPLAN.zip` en la raíz del proyecto |
| Crear un respaldo | `00 backup GJVcorp_BusinessPLAN.bat` (numera solo, sin sobrescribir) |

Cada versión del código tiene su sección en el CHANGELOG y su respaldo ZIP. El respaldo incluye el
código, la documentación, `.env` y el estado de cuota: **si se comparte un ZIP, viajan las claves que
contenga**.

---

## 9. Pruebas

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s . -p "test_*.py"
```

**157 pruebas** que cubren: identidades del motor financiero, conversión de tasas y amortización,
cuadre del balance en todas las configuraciones, coherencia del Montecarlo, mapeo y cuadre del
formulario NIIF (incluido el formato SCVS de los dos documentos), política de gratuidad del catálogo
de IA, cuota y rotación de claves, higiene del código, alineación de la versión con la documentación
y los respaldos, y los detalles de interfaz (bloqueo del botón de auditoría, tipografía de los PDF y
encabezados únicos).

---

## 10. Límites y simplificaciones declaradas

- **NIIF**: el inventario se reporta como materia prima; toda la nómina va a gastos administrativos;
  la participación de trabajadores y el impuesto a la renta se liquidan en el mismo ejercicio. El
  formulario informa **solo el Año 1**.
- **Montecarlo**: aproxima el flujo por EBITDA e impuesto y no recalcula en cada iteración el IVA, el
  capital de trabajo ni el servicio de deuda.
- **IA**: las capas gratuitas tienen topes; con cientos de usuarios pueden no bastar ni estar
  autorizadas para un servicio multiusuario. La aplicación nunca deja de responder: usa el respaldo
  determinista local.
- **Los documentos son proyecciones**: no son presentaciones ante la SCVS, no llevan firmas y no
  sustituyen a la documentación certificada.
- **Problemas frecuentes y su solución** → [`MANUAL_OPERATIVO_USUARIO.md`](MANUAL_OPERATIVO_USUARIO.md) §14.

---

*GJVcorp Business Plan Platform v0.81 — Business Plan Studio powered by rentabilidadECUADOR.*
