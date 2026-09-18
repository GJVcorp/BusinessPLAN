# Manual operativo del usuario

Manual vigente y único de uso para la operación funcional de la plataforma.

**GJVcorp Business Plan · Rentabilidad ECUADOR**  
Edición: 17 de septiembre de 2026 · Aplicación v0.81 · Basado en la aplicación local revisada en esta fecha.

Este manual explica cómo preparar un plan, revisar sus resultados, conservar el trabajo y descargar los documentos. Está dirigido al promotor del proyecto y al personal que ingresa y revisa la información. No requiere conocimientos de programación. Sustituye al anterior MANUAL_USUARIO.md como referencia oficial de uso.

Para saber qué hace cada archivo del proyecto y qué documento leer para cada tarea, consulte el
[`index.md`](index.md).

## 1. Ruta rápida de trabajo

1. Abra el sistema y recupere su borrador, o inicie un plan en blanco.
2. Complete la configuración lateral: empresa, financiación, impuestos, nómina e IVA.
3. Ingrese ventas, equipo, gastos e inversiones en **1. Modelo estructurado**.
4. Describa el negocio en **2. Perfil del proyecto**.
5. Revise y ajuste los textos en **3. Redacción del plan**.
6. Revise el riesgo en **4. Análisis Montecarlo**.
7. Personalice **5. OnePager Ejecutivo** y consulte **6. Dashboard ejecutivo**.
8. Ejecute la auditoría AI cuando las cifras y los textos estén completos.
9. Revise las tablas y descargue los informes en **7. Estados y exportación**.
10. Guarde el borrador JSON antes de cerrar.

**El borrador JSON permite continuar editando el plan. Los PDF y el Excel son documentos de salida; no reemplazan el borrador.**

## 2. Información que debe preparar

| Grupo | Información necesaria |
|---|---|
| Empresa | Nombre, estructura legal, mercado inicial, cliente objetivo y propósito |
| Ventas | Productos o servicios, unidad comercial, cantidades mensuales y precios mínimo, esperado y máximo |
| Costos | Costo variable por unidad, gastos mensuales y crecimiento previsto |
| Personal | Cargos, número de personas, salario mensual, cargas sociales y supuestos de participación de trabajadores y reserva legal |
| Inversión | Activos o desembolsos, monto y demás campos que muestre la tabla |
| Financiación | Préstamo, interés efectivo anual, plazo y horizonte del plan |
| Tesorería | Días de cobro, inventario y pago a proveedores |
| Perfil | Experiencia del equipo, diferenciación, canales, operación, hitos y riesgos |
| Presentación | Marca, propuesta de valor y datos de contacto |

Conserve las cotizaciones y fuentes de los supuestos. Los valores iniciales del sistema son datos de ejemplo o parámetros configurados; revíselos para su proyecto. Use los parámetros tributarios y laborales que haya validado el responsable del análisis.

## 3. Abrir y cerrar el sistema

### Abrir

1. Abra la carpeta `C:\codeDESARROLLO\GJVcorp_BusinessPLAN`.
2. Haga doble clic en **Iniciar_App_Localhost.bat**.
3. Espere a que se abra el navegador. Si no se abre, consulte la dirección indicada en la ventana de inicio; normalmente es `http://localhost:8501`.
4. Mantenga abierta la ventana que inició la aplicación mientras trabaja.

Si el sistema no inicia, entregue al responsable técnico el mensaje que aparece en esa ventana. La instalación del entorno corresponde al responsable técnico.

### Cerrar

1. Termine la edición de la última celda y espere a que se actualicen los resultados.
2. Descargue el borrador JSON y compruebe que existe en su equipo.
3. Descargue los informes que necesite conservar.
4. Cierre el navegador y la ventana de ejecución cuando haya terminado.

No confíe en que una pestaña abierta conserve el trabajo después de un reinicio o una interrupción de la sesión.

## 4. Guardar, recuperar y comenzar otro plan

Estas acciones están en **Configuración del plan → Borrador**, en el panel lateral.

### Guardar el trabajo

1. Pulse **Guardar borrador en mi equipo**.
2. Busque el archivo `BusinessPlan_<empresa>.json` en la ubicación de descargas del navegador.
3. Conserve una copia con fecha y revisión. Ejemplo: `BusinessPlan_Empresa_2026-09-09_rev01.json`.
4. Repita el guardado al terminar cada bloque importante y antes de reemplazar textos o cargar otro plan.

La descarga conserva una copia del estado del plan en ese momento. Los cambios posteriores requieren una nueva descarga. El sistema indica que no almacena borradores de forma permanente: la copia de continuidad queda en su equipo.

### Recuperar un borrador

1. Guarde primero el plan que tenga abierto si desea conservarlo.
2. Pulse **Seleccionar borrador JSON**.
3. Elija un archivo descargado anteriormente desde el sistema.
4. Espere la importación y revise el mensaje de estado.
5. Compruebe empresa, préstamo, productos y textos antes de continuar.

No cargue PDF ni Excel en este control. Si el archivo corresponde a una versión más reciente o tiene una estructura inválida, el sistema puede rechazarlo.

### Iniciar un plan en blanco

Pulse **Limpiar y comenzar de nuevo** solamente después de guardar lo que desea conservar. El botón reemplaza el trabajo de la sesión por un plan vacío; no elimina los JSON ya descargados.

Después de limpiar, vuelva a configurar el régimen laboral, impuestos, tasas e IVA. El reinicio deja varios parámetros en cero, el IVA desactivado y el régimen genérico de salario base.

## 5. Configuración del plan

Abra cada grupo del panel lateral y complete sus campos.

| Grupo | Qué debe hacer |
|---|---|
| **Datos generales** | Complete Empresa, Estructura legal, Mercado inicial, Cliente objetivo y Propósito del negocio |
| **Horizonte y financiación** | Seleccione de 3 a 7 años; ingrese monto del préstamo, interés efectivo anual y plazo en meses |
| **Supuestos financieros** | Defina tasa de descuento, tasa de impuesto y días de cobro, inventario y pago |
| **Cargas sociales y nómina** | Seleccione el régimen y revise los parámetros que se habilitan |
| **IVA y tesorería** | Decida si aplicará IVA; revise categorías para productos, gastos e inversiones |
| **Plantilla de OnePager** | Seleccione una propuesta de presentación y aplíquela cuando corresponda |

En los campos laterales que indican porcentaje, escriba el porcentaje: por ejemplo, **12** para 12 %. El préstamo solicita una tasa **efectiva anual**, no una tasa mensual.

**Atención a las tablas:** los campos de crecimiento llamados **Crecimiento anual %** se utilizan actualmente como proporciones en el cálculo. Ingrese **0.05 para 5 %**, no 5. Esta diferencia respecto de los campos laterales es importante para evitar proyecciones exageradas. El nombre de la columna en pantalla indica la convención y el sistema muestra una advertencia si detecta un crecimiento mayor que 1.0 (100 % anual).

En el régimen **Ecuador - cargas sociales**, revise SBU, crecimiento del SBU, aportes, provisiones, participación de trabajadores y reserva legal. El régimen **Otro país - solo salario base** no agrega las cargas sociales de Ecuador ni la participación o la reserva. En el régimen de Ecuador el sistema descuenta la **participación de trabajadores** (15 % por defecto) de la utilidad antes de participación e impuestos, y registra la **apropiación a reserva legal** (10 % de la utilidad neta, con tope del 20 % del capital). La reserva no reduce el resultado: solo reclasifica el patrimonio entre reservas y resultados acumulados.

Las categorías de IVA se configuran con una opción por línea en formato `Nombre=porcentaje`. Por ejemplo, `Categoría de ejemplo=15`. Después seleccione las categorías apropiadas en las tablas. El modelo calcula el IVA por separado; evite duplicarlo dentro de los importes base.

## 6. Pestaña 1 · Modelo estructurado

Edite las celdas de las cuatro tablas. Termine cada edición con Enter o saliendo de la celda y espere a que se actualice la pantalla. Desplace horizontalmente las tablas si no ve todas sus columnas.

### Líneas de negocio

1. Identifique el producto o servicio.
2. Indique su unidad: kg, tonelada, unidad, servicio u otra.
3. Ingrese cantidades **mensuales** mínima, esperada y máxima.
4. Ingrese precios por la misma unidad: mínimo, esperado y máximo.
5. Complete costo variable unitario, tratamiento de IVA y crecimiento.
6. Verifique que mínimo < esperado < máximo cuando defina un rango de variación.

**Ejemplo de captura, solamente ilustrativo:** una línea vende 100 unidades mensuales a $10 por unidad y cuesta $4 por unidad. Su venta base es $1,000 al mes antes de IVA; su costo variable es $400 al mes. No ingrese 1,200 unidades como cantidad mensual si esa cifra corresponde a todo el año.

Cantidad, precio y costo deben usar la misma unidad. No combine cantidad en toneladas con precio por kilogramo sin convertirlos.

### Equipo y nómina

1. Registre un cargo por fila.
2. Ingrese número de personas y salario base mensual **por persona**.
3. Revise crecimiento y el campo **Fondo reserva desde año**, cuando corresponda.
4. Consulte el costo patronal calculado en las tablas de salida.

No agregue por segunda vez en gastos operativos una nómina que ya está ingresada en esta tabla.

### Gastos operativos

Registre conceptos recurrentes, como alquiler, servicios y administración, con su monto **mensual**. Revise el crecimiento de cada fila. Evite repetir costos incluidos en el costo variable de los productos.

### Inversiones iniciales

Registre los desembolsos de inversión en la tabla correspondiente y complete las columnas que presente el sistema. Separe la compra de activos de los gastos mensuales de operación.

Los botones **Añadir** incorporan filas con valores iniciales que debe revisar. Los botones **Eliminar última…** actúan sobre la última fila de su tabla, no sobre cualquier celda seleccionada. Compruebe el resultado antes de continuar.

Al finalizar, revise la necesidad de financiación y el aporte propio estimado. Si una fila nueva aparece con columnas adicionales o un importe no se refleja en el resultado, guarde el borrador y comuníquelo al responsable técnico.

## 7. Pestaña 2 · Perfil del proyecto

Describa la etapa del proyecto, equipo promotor, propuesta de valor, mercado, canales, operación, hitos y mitigación de riesgos en los campos disponibles. Use hechos concretos: ubicación, capacidad, clientes, experiencia y fechas previstas.

Después puede utilizar:

- **Regenerar redacción del plan desde este formulario:** reconstruye la redacción a partir del perfil y las cifras.
- **Regenerar OnePager desde este formulario:** reconstruye los contenidos del resumen ejecutivo.

**Estas acciones reemplazan contenidos existentes.** Guarde un borrador antes si ha redactado textos que quiere conservar. Lea los textos generados y corrija cualquier afirmación que no corresponda a su negocio.

## 8. Pestaña 3 · Redacción del plan

Revise las siete secciones: Resumen Ejecutivo; Descripción de la Empresa y Equipo Operativo; Análisis de Mercado y Competencia; Productos o Servicios; Estrategia de Marketing y Ventas; Plan de Operaciones y Logística; y Proyecciones Financieras.

1. Lea y edite cada texto.
2. Abra **Auditoría y Alineación Financiera** de la sección.
3. Atienda primero las observaciones críticas y después las advertencias.
4. Compare ventas, inversión, deuda y resultados mencionados con las cifras actuales.
5. Si utiliza **Insertar/Alinear datos financieros**, revise nuevamente el contenido.

El botón de alineación **reemplaza el texto de esa sección por una versión generada**. No se limita a corregir números dentro de su redacción personalizada.

La puntuación de coherencia es una ayuda de revisión. Un texto bien puntuado aún necesita fuentes y comprobación por parte del usuario.

## 9. Pestaña 4 · Análisis Montecarlo

Este bloque simula variaciones de cantidades y precios para mostrar cómo cambian los resultados bajo los supuestos configurados.

1. Revise previamente los rangos de cada producto.
2. Seleccione el número de iteraciones disponible en el control.
3. Mantenga **Semilla determinista (Seed 42)** para comparar simulaciones con la misma secuencia aleatoria.
4. Pulse **Ejecutar Simulación Montecarlo** y espere.
5. Revise indicadores, histograma, percentiles y las tres secciones de interpretación.
6. Descargue **Informe MONTECARLO (PDF)** para conservar el resultado revisado en esta pestaña.

La aplicación también puede recalcular automáticamente cuando no tiene un resultado válido. Cambiar entradas financieras, iteraciones o semilla invalida la simulación anterior. Con la misma semilla, los resultados solo son reproducibles si las entradas y el número de iteraciones también coinciden; el texto remoto de IA puede variar.

| Indicador | Lectura operativa |
|---|---|
| Probabilidad de Ganancia | Porcentaje de simulaciones con VAN mayor que cero; depende de los supuestos introducidos |
| P10 | Resultado del extremo desfavorable: aproximadamente 10 % de los VAN quedan por debajo |
| P50 | Mediana: aproximadamente la mitad de los VAN queda a cada lado |
| P90 | Resultado alto: aproximadamente 90 % de los VAN queda por debajo |
| VaR 95 % | En esta implementación es el percentil 5 del VAN; no es un límite absoluto de pérdida |
| TIR | Indicador de retorno de los flujos simulados; revíselo junto con VAN y caja |

El histograma representa frecuencias de simulación: no presuponga que todos los resultados siguen una distribución normal.

La simulación usa una aproximación de flujos basada en EBITDA e impuesto; no reproduce en cada iteración todas las partidas del flujo financiero completo. Revise también tesorería, inversiones y deuda en la pestaña 7.

Si aparece **Respaldo local**, la interpretación fue elaborada con reglas del sistema. Si aparece **En vivo**, proviene de una respuesta del proveedor. Un dictamen favorable es una salida del análisis, no una aprobación de un banco.

## 10. Pestaña 5 · OnePager Ejecutivo

El OnePager es el resumen breve para presentar el proyecto.

1. Elija la plantilla del sector, si desea utilizarla.
2. Complete identidad, titular, propuesta de valor, mercado y modelo comercial.
3. Revise uso de fondos y datos de contacto.
4. Compruebe la vista previa y descargue el PDF.

**Aplicar plantilla del sector**, **Sincronizar con Perfil** y las opciones de regeneración pueden reemplazar contenidos. Aplique estas acciones antes de realizar los últimos ajustes de redacción.

Use textos breves y verifique teléfono, correo y nombre del contacto. Si introduce una ruta de logo, debe apuntar a una imagen accesible desde el equipo donde se ejecuta la aplicación.

## 11. Pestaña 6 · Dashboard ejecutivo

Utilice los gráficos para explorar resultados, evolución del negocio y relaciones entre indicadores. Pase el cursor para consultar valores y use los controles de cada gráfico cuando estén disponibles.

Si identifica un resultado extraño, vuelva a sus datos de origen en la configuración o en el modelo estructurado. Los gráficos se alimentan de esos datos; no se corrigen editando el gráfico.

## 12. Auditoría AI del Plan de Negocios

1. Complete primero el modelo y la redacción.
2. Pulse **Auditoría AI del Plan de Negocios** en la cabecera.
3. En la ventana, elija el asistente en la lista de modelos gratuitos (o deje *Auto*).
4. Pulse **Ejecutar Auditoría AI**.
5. Lea fortalezas, riesgos, recomendaciones y opinión del consultor.
6. Descargue el informe desde esa ventana cuando esté disponible.

**Un solo clic basta.** La consulta puede tardar varios minutos: el tiempo depende de la cuota del proveedor gratuito y no del sistema, por lo que la aplicación no promete una cifra exacta. Mientras corre, el botón **queda bloqueado** y el aviso bajo el botón lo indica; al terminar se libera solo, sin necesidad de recargar la página, y puede volver a ejecutarla o cambiar de modelo. Un segundo clic durante la consulta no adelanta nada: no lanza una segunda consulta ni consume cuota dos veces.

**La aplicación declara quién analizó.** Bajo el resultado aparece una línea con el modelo y el proveedor efectivos, por ejemplo «🤖 Análisis elaborado por GPT-OSS 120B — Groq, proveedor gratuito en vivo» o «🧮 Análisis elaborado por respaldo local determinista: ningún proveedor de IA respondió, no se consumió cuota». Deje el selector en *Auto* para que la cadena elija el mejor proveedor disponible, o fíjelo si necesita un modelo concreto; en ambos casos la línea indica el que realmente respondió.

La disponibilidad de una respuesta externa depende de la configuración y del proveedor. Si falla, el sistema puede utilizar respaldo local e informar el motivo. No es necesario ingresar claves en los textos del plan; la configuración del proveedor corresponde al responsable técnico. El catálogo solo contiene **modelos gratuitos, remotos y sin tarjeta**; se administra en `ai_catalog.json` y la lista muestra únicamente los proveedores con clave configurada.

Las consultas externas transmiten información del plan al proveedor configurado. El guardado local de borradores no significa que una consulta de IA sea local.

Si modifica cifras o textos después de auditar, **ejecute nuevamente la auditoría** antes de entregar su PDF. La selección de otro asistente limpia el resultado anterior. Si aparece un límite de solicitudes, espere el tiempo indicado.

La opinión generada no acredita por sí misma una consulta de fuentes actuales en internet ni una aprobación crediticia. Compruebe por separado las afirmaciones de mercado que vaya a presentar como hechos.

## 13. Pestaña 7 · Estados y exportación

Seleccione una tabla para revisar ventas, resultados, nómina, IVA, tesorería, balance, inversiones, financiación o amortización. Las tablas mensuales identificadas como año 1 corresponden al primer año; las anuales permiten revisar el horizonte configurado.

Puede descargar la tabla seleccionada en Excel o utilizar las descargas generales:

| Documento | Para qué usarlo | Dónde descargarlo |
|---|---|---|
| OnePager PDF | Primera presentación del proyecto | Pestaña 5 o 7 |
| Análisis Montecarlo PDF | Resultados e interpretación de riesgo | Pestaña 4 o 7 |
| Investment Deck PDF | Presentación extensa para revisión del proyecto | Pestaña 7 |
| Anexo Financiero PDF | Revisión detallada de estados y cálculos | Pestaña 7 |
| Modelo Completo Excel | Análisis de las tablas calculadas | Pestaña 7 |
| Auditoría AI PDF | Conservar la evaluación ejecutada | Ventana de auditoría AI |
| Borrador JSON | Reabrir y seguir editando el plan | Panel lateral, Borrador |
| EEFF NIIF — Estado de Situación Financiera (PDF) | Balance proyectado en el formato de la Superintendencia de Compañías (376 casilleros) | Pestaña 7 |
| EEFF NIIF — Estado de Resultado Integral (PDF) | Resultados proyectados en el mismo formato (246 casilleros) | Pestaña 7 |
| EEFF NIIF (Excel) | Transcribir las cuentas al formulario de la SCVS | Pestaña 7 |

**El Excel contiene resultados calculados, no un modelo de fórmulas que recalcule todo al editarlo.** Para cambiar supuestos, hágalo en el sistema y vuelva a exportar. Todos los PDF llevan la etiqueta **PROYECCIÓN** en el pie: son documentos de trabajo y no constituyen una presentación ni una declaración jurada ante la Superintendencia de Compañías, Valores y Seguros.

El informe Montecarlo de la pestaña 7 puede generar nuevamente la interpretación. Sus cifras pueden coincidir con la simulación de la pestaña 4 y su texto diferir. Para conservar la interpretación que acaba de revisar en pantalla, use la descarga de la pestaña 4.

### Proyección de estados financieros en formato NIIF (Supercias)

La pestaña 7 incluye **EEFF proyectados — formato NIIF Supercias**: el Estado de Situación Financiera
y el Estado de Resultado Integral con los códigos, las etiquetas y el orden del formulario de la
Superintendencia de Compañías, Valores y Seguros.

**El formulario informa un único ejercicio: se presenta el Año 1.** No se informan varios años, porque
el formulario oficial se presenta por un ejercicio. El sistema sigue proyectando todo el horizonte
(tres a siete años) y lo valida año por año, pero esa proyección multi-anual vive en las demás tablas
del plan y en el Anexo Técnico-Financiero, no en el formulario.

1. Complete los **datos de identificación** del documento: RUC, expediente de la SCVS y año del
   ejercicio. Se imprimen en la cabecera y en el nombre del archivo; lo que deje vacío sale como
   «NO DISPONIBLE», igual que la dirección y la fecha de la junta, que el sistema no recoge.
2. Revise el panel de cuadre: activo = pasivo + patrimonio y la cadena de resultados. El cuadre se
   comprueba en todos los años proyectados, aunque el formulario informe solo el Año 1.
3. Consulte las cuentas con movimiento del Año 1 en pantalla; el Excel trae la estructura completa
   del formulario con esa misma columna.
4. Descargue los **dos documentos** por separado —Estado de Situación Financiera y Estado de
   Resultado Integral— o el Excel para transcribir al portal.

Los dos PDF siguen el formato de la Superintendencia: A4 vertical, bloque de identificación con el
logo, la tabla de casilleros con los códigos y el orden oficiales (376 en el balance y 246 en el
resultado, **incluidas las filas en cero**), y una última página de cierre. El nombre del archivo es
`RUC_ANIO_Balance_Estado_de_Situacion_Financiera.pdf` y `RUC_ANIO_Estado_de_Resultado_Integral.pdf`.

El documento lleva la etiqueta **PROYECCIÓN** y no reproduce la declaración jurada del formulario
oficial. La clasificación de inversiones y gastos se administra en `assets/niif/niif_clasificacion.json`,
que puede editarse sin tocar el programa.

**Simplificaciones declaradas:** el inventario se reporta como materia prima; toda la nómina se
registra en gastos administrativos; y la participación de trabajadores y el impuesto a la renta se
liquidan en el mismo ejercicio. Si necesita separar mano de obra directa o inventario de producto
terminado, ajuste la clasificación y revise las cuentas afectadas.

### Límites de uso de la IA

Las capas gratuitas tienen topes que la aplicación contabiliza en `ai_quota.sqlite3`, un registro
**compartido por todos los usuarios** del sistema (no por sesión):

- **Tope por proveedor**: solicitudes por minuto y por día según cada proveedor.
- **Tope por usuario**: desactivado por defecto. Se activa con `AI_LIMITE_USUARIO_DIA` y solo tiene
  sentido en un despliegue con usuarios autenticados.
- **Varias cuentas por proveedor**: añada `GROQ_API_KEY_2`, `_3`, ... para repartir la carga. Cada
  cuenta aporta su propia cuota diaria; si una responde «límite alcanzado», se pasa a la siguiente.
- **Espera del proveedor**: si un proveedor responde con límite alcanzado, se respeta el tiempo que
  indique (`Retry-After`) y se pasa al siguiente.
- **Sin cuota disponible**: el sistema responde con el análisis determinista, que no consume cuota
  y siempre está disponible.

Consulte el panel **Límites y cuota de IA** en la barra lateral para ver el consumo del día, el tope
de cada proveedor y cuántas consultas quedan.

Con cientos de usuarios, las capas gratuitas pueden no bastar ni estar autorizadas para un servicio
multiusuario. Revise las condiciones de cada proveedor antes de exponer el sistema.

### Activar el dictamen con IA

El sistema obtiene dictámenes con IA **sin configurar nada**, porque incluye un proveedor gratuito
que no pide registro (OVHcloud AI Endpoints, 2 solicitudes por minuto). Si además configura **al menos
una** clave gratuita, se suman cuota y velocidad (ninguna pide tarjeta):

| Proveedor | Dónde obtener la clave gratuita | Variable en `.env` |
|---|---|---|
| Google AI Studio | `https://aistudio.google.com` | `GEMINI_API_KEY` |
| Groq | `https://console.groq.com` | `GROQ_API_KEY` |
| Cerebras | `https://cloud.cerebras.ai` | `CEREBRAS_API_KEY` |
| OpenRouter (solo `:free`) | `https://openrouter.ai` | `OPENROUTER_API_KEY` |
| Cloudflare Workers AI | `https://dash.cloudflare.com` | `CLOUDFLARE_API_TOKEN` y `CLOUDFLARE_ACCOUNT_ID` |

1. Abra el archivo `.env` de la carpeta del proyecto y pegue la clave junto al nombre correspondiente.
2. Guarde el archivo y vuelva a ejecutar la auditoría.
3. La barra lateral indica cuántos proveedores tienen clave y cuántos modelos quedan disponibles.

Si el dictamen indica **Respaldo local**, revise el detalle técnico plegado: explica qué proveedor
falló y por qué. La aplicación nunca deja de responder.

### Control antes de entregar

- Compruebe nombre de empresa, contacto y horizonte.
- Revise que cantidades sean mensuales y los costos utilicen la misma unidad que los precios.
- Compruebe préstamo, aporte propio y necesidades de financiación.
- Revise tesorería además de la utilidad: tener utilidad no garantiza disponibilidad de caja.
- Confirme que los textos corresponden a la última versión de las cifras.
- Ejecute nuevamente la auditoría si hizo cambios y revise el origen de la interpretación.
- Abra cada archivo descargado: revise títulos, tablas, textos y legibilidad.
- Conserve juntos el JSON y los informes de la misma revisión.

## 14. Solución de problemas frecuentes

| Situación | Qué hacer |
|---|---|
| No abre la aplicación | Revise que la ventana de inicio siga abierta y consulte su dirección local; comunique el error al responsable técnico |
| Las ventas son demasiado altas | Revise unidades, cantidades mensuales y crecimiento; en las tablas 0.05 representa 5 % |
| El resultado no cambia al editar | Termine la celda con Enter, espere la actualización y compruebe la tabla de origen |
| No aparecen cargas sociales | Revise el régimen laboral; después de limpiar queda el modo de salario base |
| No se calcula IVA | Revise el interruptor y las categorías de productos, gastos e inversiones |
| Desapareció un texto personalizado | Revise si usó regenerar, plantilla o alinear; recupere el JSON anterior si lo conservó |
| Se informa respaldo local | Revise el resultado y su advertencia; solicite al responsable técnico revisar la configuración si necesita respuesta externa |
| El botón «Ejecutar Auditoría AI» está bloqueado | Hay una consulta en curso y el aviso bajo el botón lo confirma: se libera solo al terminar. Si no hay ninguna consulta en marcha y aun así aparece bloqueado, cambie el modelo seleccionado (eso limpia el resultado anterior) o cierre y vuelva a abrir la ventana |
| La auditoría tarda más de lo esperado | Es normal: depende de la cuota del proveedor gratuito. No pulse varias veces; un segundo clic no lanza otra consulta. Si tarda demasiado y no necesita IA, use el respaldo determinista |
| Los resultados varían al repetir | Mantenga la semilla fija y confirme las mismas entradas e iteraciones; la redacción de IA puede variar |
| El borrador no carga | Seleccione el JSON original descargado; conserve el archivo y comunique el mensaje de rechazo |
| El archivo descargado no aparece | Revise Descargas y el historial de descargas del navegador |
| Se cerró la sesión | Abra el sistema y cargue el último JSON guardado; los cambios sin descarga pueden haberse perdido |
| Una fila añadida no se calcula correctamente | Revise nombres de columnas e importes; conserve el borrador y reporte el caso antes de entregar informes |

Para reportar un problema indique pestaña, acción realizada, resultado esperado y mensaje mostrado. Adjunte una captura cuando ayude, evitando incluir credenciales.

## 15. Rutina de cierre de una sesión

1. Revise las últimas cifras y textos.
2. Guarde un nuevo JSON y compruebe el archivo.
3. Descargue los entregables de esa misma revisión.
4. Guárdelos en una carpeta identificada por empresa, fecha y revisión.
5. Cierre la aplicación.

Ejemplo de organización: `Empresa / 2026-09-09_rev01 /` con el borrador y sus informes. Esta organización es una recomendación para sus archivos; el sistema no crea esa carpeta automáticamente.
