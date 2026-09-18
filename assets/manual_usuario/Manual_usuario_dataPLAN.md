# Manual operativo del usuario dataPLAN
Edición 17 de septiembre de 2026 · Aplicación v0.81

## 01 Empieza por la decisión
dataPLAN te ayuda a convertir una idea, una ampliación o una inversión en un modelo que puedes revisar y ajustar. La ventaja está en descubrir qué condiciones necesita tu negocio para funcionar antes de comprometer dinero.

![Empieza por la decisión](../../manual_dataplan/capturas/01_inicio.png)

1. Escribe la decisión que quieres evaluar: abrir una sucursal, comprar una máquina o lanzar un producto.
2. Reúne precios, cantidades mensuales, costos, personal, inversiones y condiciones del préstamo.
3. Abre Iniciar_App_Localhost.bat y conserva abierta la ventana de inicio. Si el navegador no abre, utiliza la dirección local que indica esa ventana, normalmente localhost:8501.

Las pantallas de esta edición todavía muestran Business Plan Studio y GJVcorp Business Plan. Corresponden al sistema que comercialmente se denomina dataPLAN. Los importes de las capturas son ejemplos de la aplicación, no recomendaciones para tu negocio.

## 02 Encuentra tu ruta de trabajo
No necesitas completar todo de una vez. Empieza por los números que conoces, identifica lo que falta y mejora los supuestos con evidencia.

1. Configura la empresa y los supuestos en el panel lateral.
2. En 1. Modelo estructurado registra ventas, equipo, gastos e inversiones.
3. En 2. Perfil del proyecto explica qué harás y cómo. En 3. Redacción del plan revisa que el relato coincida con las cifras.
4. Consulta 6. Dashboard ejecutivo para comparar resultados y 4. Análisis Montecarlo para explorar incertidumbre.
5. Prepara 5. OnePager Ejecutivo, solicita la auditoría AI si la necesitas y descarga desde 7. Estados y exportación.
6. Guarda siempre el borrador JSON antes de cerrar o cambiar de proyecto.

Tu primer logro es tener una base que puedas explicar. Un supuesto pendiente no se resuelve inventando un número: anótalo, busca una cotización o una referencia comercial y actualiza el modelo.

## 03 Guarda y recupera tu trabajo
El borrador JSON es tu archivo de continuidad: permite recuperar datos y textos para seguir editando. Un PDF sirve para leer y compartir; no sustituye al borrador.

![Guarda y recupera tu trabajo](../../manual_dataplan/capturas/02_borrador.png)

1. En Borrador pulsa Guardar borrador en mi equipo. Comprueba que el archivo se descargó.
2. Conserva revisiones con nombres claros, por ejemplo dataPLAN_Sucursal_Base_2026-09-17.json.
3. Para continuar, usa Seleccionar borrador JSON y elige una copia del sistema. Revisa empresa, productos, préstamo y textos después de cargarla.
4. Antes de pulsar Limpiar y comenzar de nuevo, guarda lo que quieras conservar. Ese botón reemplaza el plan de la sesión.

Cada descarga guarda el estado de ese momento. Si cambias datos, descarga una nueva copia. Al limpiar, vuelve a revisar tasas, régimen laboral e IVA; algunos parámetros quedan en cero o desactivados.

## 04 Identifica el negocio que vas a evaluar
Una identidad clara evita mezclar proyectos y ayuda a que los informes expliquen a quién sirven tus productos.

![Identifica el negocio que vas a evaluar](../../manual_dataplan/capturas/03_datos.png)

1. Abre Datos generales en el panel lateral.
2. Completa Empresa y Estructura legal con la información del proyecto.
3. En Mercado inicial delimita la zona donde empezarás. En Cliente objetivo describe quién compra y por qué.
4. En Propósito del negocio explica la decisión y el resultado que buscas, con una frase concreta.

Ejemplo ilustrativo: “Evaluar una segunda sucursal para atender comercios de la zona norte”. Es más útil que “ser líderes del mercado”. Puedes refinarlo a medida que avances.

## 05 Define el plazo y el préstamo
Esta configuración te permite evaluar el esfuerzo de financiar la inversión a lo largo del tiempo.

![Define el plazo y el préstamo](../../manual_dataplan/capturas/04_financiacion.png)

1. Abre Horizonte y financiación. Elige un horizonte de 3 a 7 años.
2. Ingresa el monto del préstamo que estás evaluando.
3. Escribe el interés efectivo anual como porcentaje: 12 significa 12 %. No ingreses una tasa mensual en ese campo.
4. Completa el plazo del préstamo en meses. Después revisa Amortización y Tesorería en la pestaña 7.

Prueba distintas condiciones de financiación en copias del borrador. Una cuota menor puede aliviar la caja, pero debes revisar también plazo, intereses y capital propio necesario.

## 06 Haz visibles tus supuestos financieros
Cobrar una venta y registrar una venta son momentos diferentes. Los días de cobro, inventario y pago ayudan a mostrar cuánto dinero queda comprometido en la operación.

![Haz visibles tus supuestos financieros](../../manual_dataplan/capturas/05_supuestos.png)

1. Abre Supuestos financieros.
2. Revisa tasa de descuento e impuesto con el responsable del análisis. En estos campos porcentuales escribe 12 para 12 %.
3. Indica días de cobro a clientes, permanencia del inventario y pago a proveedores.
4. Comprueba el efecto en necesidad inicial y tesorería. Si tus clientes tardan más en pagar, vuelve a evaluar la caja.

La tasa de descuento expresa el rendimiento requerido para evaluar el proyecto. Conserva junto al borrador la fuente y la fecha de cada supuesto importante.

## 07 Considera el costo completo del equipo
Planificar solo el salario puede dejar costos fuera. Esta sección permite incluir las cargas del régimen seleccionado.

![Considera el costo completo del equipo](../../manual_dataplan/capturas/06_nomina.png)

1. Abre Cargas sociales y nómina y selecciona el régimen que corresponda.
2. En Ecuador revisa SBU, aportes, provisiones y demás parámetros habilitados con tu asesor.
3. Revisa participación de trabajadores y reserva legal cuando apliquen.
4. En la pestaña 7 consulta Costo patronal mensual año 1 y Costo patronal anual para comprobar el resultado.

Otro país – solo salario base utiliza un tratamiento distinto al régimen Ecuador. La reserva legal reclasifica patrimonio; no equivale a un gasto operativo adicional. Valida los parámetros para tu caso antes de presentar el plan.

## 08 Separa el IVA de la operación
Ver el IVA por separado te ayuda a distinguir rentabilidad y movimientos de tesorería.

![Separa el IVA de la operación](../../manual_dataplan/capturas/07_iva.png)

1. Abre IVA y tesorería y revisa si corresponde activarlo para el análisis.
2. Configura las categorías disponibles. La lista usa una categoría por línea con formato Nombre=porcentaje.
3. Selecciona la categoría aplicable en las tablas de productos, gastos e inversiones.
4. Consulta Liquidación IVA y Tesorería en la pestaña 7 para revisar su efecto.

Evita sumar el mismo IVA dos veces: revisa si tus cotizaciones incluyen el impuesto antes de ingresar importes base. Las categorías de ejemplo no determinan el tratamiento tributario de tu actividad.

## 09 Construye las ventas por producto
Separar las líneas de negocio permite entender de dónde vienen los ingresos y cuáles supuestos sostienen el proyecto.

![Construye las ventas por producto](../../manual_dataplan/capturas/09_ventas.png)

1. En 1. Modelo estructurado usa Añadir línea de negocio y escribe el nombre del producto o servicio.
2. Define una unidad comercial: unidad, kg, litro, servicio u otra. Cantidad, precio y costo deben usar esa misma unidad.
3. Ingresa cantidades mensuales mínima, esperada y máxima; completa también los precios y el costo variable unitario.
4. Desplaza la tabla hacia la derecha para ver IVA y crecimiento. Termina la edición con Enter o saliendo de la celda.

Ejemplo: 100 unidades al mes × $10 = $1.000 de ventas mensuales antes de IVA. Si el costo unitario es $4, el costo variable mensual es $400. No ingreses la cantidad anual como si fuera mensual.

## 10 Evita errores al editar las tablas
Un modelo confiable comienza con unidades y períodos consistentes. Estas comprobaciones toman poco tiempo y evitan conclusiones engañosas.

![Evita errores al editar las tablas](../../manual_dataplan/capturas/10_equipo.png)

1. En Equipo y nómina registra un cargo por fila, el número de personas y el salario mensual por persona.
2. Revisa Fondo reserva desde año cuando corresponda al régimen seleccionado.
3. En las columnas de crecimiento de las tablas escribe 0.05 para 5 %. No escribas 5: la tabla trabaja con proporciones.
4. Los botones Eliminar última línea o Eliminar último cargo actúan sobre la última fila, no sobre la celda seleccionada.

En el panel lateral los porcentajes se escriben como 12 para 12 %, pero en crecimiento de tablas se usa 0.12 para 12 %. Si una proyección crece de forma desproporcionada, revisa esta diferencia primero.

## 11 Registra los gastos de cada mes
Los gastos recurrentes muestran el esfuerzo que debe sostener el negocio incluso cuando las ventas bajan.

![Registra los gastos de cada mes](../../manual_dataplan/capturas/11_gastos.png)

1. En Gastos operativos pulsa Añadir gasto operativo.
2. Registra conceptos como alquiler, servicios, mantenimiento o administración con su monto mensual.
3. Revisa crecimiento y tratamiento de IVA en las columnas disponibles.
4. Comprueba que no hayas repetido personal ya registrado en nómina o costos incluidos en el costo variable de un producto.

Usa presupuestos y contratos cuando los tengas. Si un gasto es anual, conviértelo al criterio mensual que solicita la tabla y deja anotado cómo calculaste el importe.

## 12 Distingue inversión y gasto
Separar lo que necesitas para empezar de lo que pagarás cada mes hace más clara la necesidad de dinero del proyecto.

![Distingue inversión y gasto](../../manual_dataplan/capturas/12_inversion.png)

1. En Inversiones iniciales registra los desembolsos previstos: maquinaria, equipos u otros conceptos del proyecto.
2. Completa monto, vida útil y demás columnas que muestre cada fila.
3. Revisa el tratamiento de IVA de la inversión.
4. Contrasta las cifras con cotizaciones y evita registrar la compra completa de un activo también como gasto mensual.

No te limites al precio de la máquina: revisa qué otros desembolsos requiere ponerla en funcionamiento y dónde corresponde registrarlos en tu modelo. Si no estás seguro del tratamiento de una partida, consúltalo con tu asesor.

## 13 Comprueba cuánto capital necesitas
Esta vista reúne la inversión y el capital de trabajo para ayudarte a evaluar el aporte que todavía debe cubrirse.

![Comprueba cuánto capital necesitas](../../manual_dataplan/capturas/13_capital.png)

1. Revisa Resumen financiero inicial al final de la pestaña 1.
2. Compara Inversión + capital de trabajo con el préstamo configurado.
3. Observa Aporte propio estimado y los indicadores de la cabecera.
4. Consulta Financiación y Tesorería en la pestaña 7 para entender el detalle y los períodos con falta de caja.

Tener utilidad proyectada no asegura disponer de efectivo cuando debes pagar. Antes de comprometer la inversión, comprueba tanto rentabilidad como capacidad de cubrir las obligaciones.

## 14 Explica cómo funcionará tu negocio
El perfil conecta las cifras con una historia verificable: a quién venderás, cómo entregarás y por qué podrían elegirte.

![Explica cómo funcionará tu negocio](../../manual_dataplan/capturas/14_perfil.png)

1. En 2. Perfil del proyecto describe etapa, antecedentes, problema y propuesta de valor.
2. Completa clientes, competencia, canales, precios, capacidad y proveedores con hechos concretos.
3. En TAM / SAM / SOM distingue mercado total, mercado que puedes atender y parte que esperas captar. Sustenta las estimaciones.
4. Define uso de fondos, hitos y riesgos. Después puedes regenerar la redacción o el OnePager desde los botones del formulario.

Regenerar reemplaza contenidos existentes. Guarda un borrador antes de usar estos botones si ya personalizaste los textos. Una buena descripción señala evidencia y pendientes sin prometer ventas que todavía no has validado.

## 15 Alinea el texto con los números
Un plan gana claridad cuando el relato y las proyecciones cuentan la misma historia.

![Alinea el texto con los números](../../manual_dataplan/capturas/15_redaccion.png)

1. En 3. Redacción del plan revisa las siete secciones, desde Resumen Ejecutivo hasta Proyecciones Financieras.
2. Abre Auditoría y Alineación Financiera debajo de cada sección.
3. Atiende las observaciones y contrasta ventas, inversión y deuda con el modelo actual.
4. Si utilizas Insertar/Alinear datos financieros, vuelve a leer el texto completo y conserva tus afirmaciones solo cuando puedas sustentarlas.

La alineación puede reconstruir contenido, no solo cambiar un número. Guarda antes una copia. Después de modificar ventas o inversión, revisa otra vez los textos para evitar que queden cifras anteriores.

## 16 Lee el tablero para tomar decisiones
El Dashboard ejecutivo reúne indicadores y gráficos para identificar qué parte del plan merece una revisión.

![Lee el tablero para tomar decisiones](../../manual_dataplan/capturas/21_dashboard.png)

1. Abre 6. Dashboard ejecutivo. Empieza por VAN, Caja final del plan y Payback.
2. Selecciona 2D Estándar para una lectura sencilla de ventas y caja por escenario.
3. Observa tendencias y períodos de caja débil; no evalúes el proyecto por un único indicador.
4. Si necesitas explorar la vista espacial, cambia a 3D Interactivo. Los datos pertenecen al mismo modelo.

VAN positivo indica valor sobre la tasa de descuento usada. Payback muestra cuándo se recupera la inversión según el cálculo del modelo; “Más de horizonte” significa que no se recupera dentro del período proyectado.

## 17 Compara antes de elegir
Ver Base, Optimista y Pesimista juntos permite reconocer cuánto depende el resultado de tus supuestos.

![Compara antes de elegir](../../manual_dataplan/capturas/22_escenarios.png)

1. En el Dashboard baja hasta Comparación de escenarios.
2. Contrasta ventas, EBITDA, utilidad, caja final, VAN y TIR anual.
3. Descarga la comparación en Excel si vas a discutirla con un socio o asesor.
4. Anota qué condición vuelve frágil el proyecto y qué acción podría mejorarla: precio, volumen, costos o financiación.

Una alternativa atractiva en ventas puede dejar menos caja. Revisa conjuntamente los indicadores. Los escenarios dependen de los datos ingresados; sus nombres no equivalen a probabilidades de ocurrencia.

## 18 Prueba una caída de ventas del 20 por ciento
Este ejercicio convierte el modelo en una herramienta de decisión. El objetivo es descubrir cuánto margen de maniobra tienes.

1. Guarda el borrador Base y anota VAN, caja final y capital requerido.
2. Para una prueba de menor volumen, multiplica por 0.80 las cantidades mensuales mínima, esperada y máxima de las líneas que quieras afectar. Mantén los precios si deseas aislar ese cambio.
3. Revisa Dashboard, Tesorería y Financiación. Guarda otra copia como Ventas_menos_20.
4. Carga de nuevo Base antes de probar un aumento de costos del 15 %. En esa prueba multiplica los costos elegidos por 1.15 y guarda una tercera revisión.
5. Compara los resultados y escribe qué harías si ocurre cada situación.

No existe en esta guía un botón automático para aplicar estos porcentajes. Se cambian los supuestos y se conservan borradores separados. Si cambias volumen y precio al mismo tiempo, estarás probando un escenario combinado.

## 19 Explora el riesgo con Montecarlo
Montecarlo combina variaciones dentro de los rangos del modelo y muestra una distribución de resultados. Te ayuda a ver lo que un solo escenario no revela.

![Explora el riesgo con Montecarlo](../../manual_dataplan/capturas/16_montecarlo.png)

1. Antes de abrir 4. Análisis Montecarlo, revisa mínimos, valores esperados y máximos de cantidades y precios.
2. Usa rangos coherentes y sustentados. Cuando exista variación, mínimo debe ser menor que esperado y esperado menor que máximo.
3. Elige el número de simulaciones y ejecuta el cálculo.
4. Lee los resultados como escenarios condicionados a tus supuestos. Ajusta los rangos cuando consigas mejor información.

La simulación aproxima el flujo con EBITDA e impuesto; no recalcula en cada iteración IVA, capital de trabajo ni servicio de deuda. Complementa esta vista con la tesorería del modelo completo.

## 20 Repite y documenta la simulación
Poder repetir una prueba facilita explicar por qué un resultado cambió y comparar ajustes del plan.

![Repite y documenta la simulación](../../manual_dataplan/capturas/17_simulacion.png)

1. Activa Semilla determinista si quieres repetir el cálculo con la misma secuencia aleatoria y los mismos supuestos.
2. Pulsa Ejecutar Simulación Montecarlo y espera el resultado.
3. Lee el dictamen local disponible. Si necesitas la interpretación externa, pulsa Generar dictamen con IA; esa consulta usa cuota.
4. Descarga el informe Montecarlo y guarda también el borrador que utilizaste.

Cambiar los datos puede cambiar el resultado aunque mantengas la semilla. El dictamen externo se solicita con su botón; el cálculo inicial usa interpretación local sin consumir cuota de proveedores.

## 21 Interpreta la distribución del VAN
La forma del gráfico muestra cómo se reparten los resultados simulados. La zona negativa merece atención aunque el promedio sea favorable.

![Interpreta la distribución del VAN](../../manual_dataplan/capturas/18_riesgo.png)

1. Revisa la proporción de simulaciones con VAN mayor que cero: es la probabilidad mostrada dentro de este modelo.
2. P50 es la mediana: aproximadamente la mitad de los resultados queda a cada lado.
3. P10 y P90 ayudan a leer un rango central de resultados; no son mínimo y máximo.
4. El percentil 5 del VAN, rotulado VaR 95 %, deja aproximadamente un 5 % de simulaciones por debajo de ese valor.

Estos porcentajes no garantizan lo que ocurrirá en el mercado. Usa el resultado para preguntar qué supuestos debes validar, qué reserva de caja necesitas evaluar y qué riesgos conviene reducir.

## 22 Prepara tu presentación de una página
El OnePager resume la oportunidad para iniciar una conversación con un socio, asesor o financiador.

![Prepara tu presentación de una página](../../manual_dataplan/capturas/19_onepager.png)

1. En 5. OnePager Ejecutivo selecciona el sector o plantilla temática.
2. Revisa la cabecera: marca, titular, propuesta y frase destacada.
3. Completa oportunidad, mercado, uso de fondos y contacto en los grupos desplegables.
4. Si configuras un logotipo, usa un archivo PNG o JPG accesible para el sistema. Revisa la vista previa antes de descargar.

Aplicar plantilla o Sincronizar con Perfil puede reemplazar textos. Guarda antes tus cambios. La marca de tu negocio en el OnePager es distinta de dataPLAN, que es la herramienta con la que preparas el análisis.

## 23 Revisa el OnePager antes de compartir
Una presentación breve funciona mejor cuando la propuesta y las cifras se entienden sin una explicación larga.

![Revisa el OnePager antes de compartir](../../manual_dataplan/capturas/20_vista_onepager.png)

1. Comprueba que el nombre del negocio y el titular se lean completos.
2. Revisa que oportunidad, clientes y uso de fondos sean concretos.
3. Verifica cifras, datos de contacto y coherencia con el modelo actualizado.
4. Descarga el PDF y ábrelo para revisar la composición final antes de compartirlo.

No inventes clientes, acuerdos ni experiencia para llenar un espacio. Una propuesta clara con evidencia disponible y próximos pasos es más útil que un texto extenso lleno de afirmaciones genéricas.

## 24 Solicita una segunda lectura con IA
La auditoría AI ayuda a revisar el plan y detectar aspectos que merecen atención. Tú conservas la responsabilidad de validar datos y decisiones.

![Solicita una segunda lectura con IA](../../manual_dataplan/capturas/27_auditoria.png)

1. Completa primero el modelo y la redacción. Guarda un borrador.
2. Pulsa Auditoría AI del Plan de Negocios en la cabecera.
3. Revisa las opciones y el modelo seleccionado. Auto permite usar la cadena disponible.
4. Ejecuta una vez y espera: el proveedor puede tardar varios minutos. Revisa las observaciones y descarga el informe cuando esté disponible.

El resultado indica qué proveedor y modelo respondieron, o si se utilizó respaldo local determinista. Una consulta externa envía información del plan al proveedor configurado. La auditoría no es aprobación de crédito ni certificación del proyecto.

## 25 Entiende la disponibilidad de IA
El panel de cuota permite comprender por qué una consulta puede esperar, cambiar de proveedor o recurrir al respaldo local.

![Entiende la disponibilidad de IA](../../manual_dataplan/capturas/08_cuota.png)

1. Abre Límites y cuota de IA en el panel lateral.
2. Revisa disponibilidad y consumo. Las cuotas se comparten entre las sesiones del sistema.
3. Si hay un aviso de límite, evita pulsar repetidamente. Espera lo indicado o continúa revisando los datos.
4. Para claves y configuración de proveedores, solicita ayuda al responsable técnico. No pegues claves en la descripción del negocio.

El catálogo está diseñado para proveedores gratuitos, pero disponibilidad y límites dependen de cada servicio. Los cálculos, la simulación y las exportaciones pueden seguir utilizándose sin solicitar IA externa.

## 26 Consulta el detalle de los resultados
Las tablas permiten pasar del indicador general a la explicación del resultado.

![Consulta el detalle de los resultados](../../manual_dataplan/capturas/23_estados.png)

1. En 7. Estados y exportación elige una tabla en Seleccione una tabla.
2. Revisa ventas y cuenta de resultados para entender ingresos y utilidad.
3. Consulta tesorería mensual del Año 1, IVA, costo patronal, balance y amortización según tu pregunta.
4. Usa Descargar [tabla] en Excel para conservar una vista específica.

La tabla mensual del primer año ayuda a detectar tensiones que el total anual puede ocultar. El Excel exporta resultados calculados; no sustituye el borrador ni es un modelo de fórmulas editables.

## 27 Genera las proyecciones NIIF
La nueva sección organiza los estados proyectados con códigos y etiquetas del formato Supercias, facilitando su revisión con el asesor.

![Genera las proyecciones NIIF](../../manual_dataplan/capturas/24_niif.png)

1. En la pestaña 7 activa Generar los estados financieros proyectados (Supercias NIIF).
2. Completa RUC, Expediente SCVS y Año del ejercicio. Verifica estos datos antes de descargar.
3. Revisa Estado de Situación Financiera y Estado de Resultado Integral.
4. Comprueba que el año y la empresa correspondan al proyecto. Los datos faltantes se imprimen como NO DISPONIBLE.

El formulario presenta solamente el Año 1 de la proyección. Los demás años siguen disponibles en las tablas generales y el Anexo Financiero. Son documentos identificados como PROYECCIÓN, no estados presentados ni certificados ante la SCVS.

## 28 Comprueba el cuadre y descarga los estados
El cuadre ayuda a revisar que las relaciones del modelo sean consistentes antes de utilizar sus estados.

![Comprueba el cuadre y descarga los estados](../../manual_dataplan/capturas/25_cuadre.png)

1. Consulta Cuadre del formulario y Descuadre máximo.
2. Abre la pestaña de comprobaciones y revisa los controles y avisos.
3. Descarga por separado Estado de Situación Financiera (PDF) y Estado de Resultado Integral (PDF). También puedes descargar EEFF NIIF (Excel).
4. Abre los documentos y revisa identificación, año y valores antes de entregarlos para revisión.

Límite conocido de esta versión: el redondeo de casilleros impresos puede producir una diferencia de un centavo aunque el cálculo interno cuadre. Si necesitas conciliación exacta de los importes impresos, solicita revisión contable; no ajustes cifras sin sustento.

## 29 Elige el documento que necesitas
Cada salida tiene un propósito. Seleccionar la adecuada hace más sencilla la conversación con quien revisará tu proyecto.

![Elige el documento que necesitas](../../manual_dataplan/capturas/26_descargas.png)

1. OnePager PDF: primera presentación en una página. Investment Deck PDF: presentación más extensa.
2. Análisis Montecarlo PDF: distribución de resultados y lectura del riesgo. Informe de Auditoría AI: se descarga desde la ventana de auditoría.
3. Anexo Financiero PDF: detalle financiero del horizonte configurado. Modelo Completo Excel: tablas calculadas del modelo.
4. Los dos PDF NIIF y EEFF NIIF Excel: revisión de estados proyectados del Año 1. Guarda además el JSON para seguir editando.

Antes de enviar, abre cada archivo. Comprueba empresa, fecha, supuestos, textos y resultados. Algunos rótulos de la interfaz mencionan cinco años; el horizonte real es el que hayas configurado para el plan.

## 30 Resuelve los problemas más comunes
Empieza por estas comprobaciones antes de volver a ingresar información.

1. No encuentro una columna: desplaza horizontalmente la tabla. Si un dato no cambia, termina la edición con Enter y espera el recálculo.
2. Las ventas son demasiado grandes: revisa cantidades mensuales, unidad comercial y crecimiento. Recuerda 0.05 para 5 % en tablas.
3. Perdí la sesión: abre el sistema y carga el último borrador JSON. Los cambios posteriores a esa copia deben ingresarse otra vez.
4. La IA tarda o muestra respaldo local: revisa cuota y el proveedor que figura en el resultado; no repitas clics durante una consulta.
5. El gráfico 3D no se ve bien: cambia a 2D Estándar.
6. La aplicación no inicia o un archivo no se importa: entrega al responsable técnico el mensaje visible y los pasos que realizaste.

Para pedir ayuda, indica la versión, la pestaña, qué esperabas y qué ocurrió. Comparte una captura sin claves ni información que no quieras revelar.

## 31 Reconoce los indicadores esenciales
No necesitas memorizar fórmulas para empezar. Relaciona cada indicador con una pregunta del negocio.

1. Ventas: cuánto ingreso se proyecta por los productos y cantidades definidos.
2. EBITDA: resultado operativo antes de intereses, impuestos, depreciación y amortización. No equivale al efectivo disponible.
3. Utilidad: resultado después de los conceptos que incorpora el modelo. Puede diferir de caja por los plazos de cobro y pago.
4. VAN: valor de los flujos evaluados a la tasa de descuento, considerando la inversión. TIR: tasa de rendimiento implícita de esos flujos; debe leerse junto con el VAN y los supuestos.
5. Payback: momento de recuperación estimada. Capital de trabajo: recursos comprometidos en la operación. Caja: efectivo según cobros y pagos proyectados.
6. Punto de equilibrio: nivel en que los ingresos cubren los costos considerados. Si utilizas este concepto en el relato, comprueba su cálculo y sus unidades.

Ningún indicador por sí solo decide la inversión. La lectura más útil combina rentabilidad, liquidez, financiación, riesgo y evidencia comercial.

## 32 Convierte el análisis en próximos pasos
Has construido una base para conversar y decidir con más claridad. Ahora identifica qué información o acción puede mejorar el proyecto.

1. Antes de cerrar: revisa supuestos, elimina duplicaciones y comprueba que los textos coincidan con los números.
2. Antes de invertir: compara el caso base con una caída de ventas y un aumento de costos. Define qué condición te haría ajustar o posponer la decisión.
3. Antes de compartir: revisa los archivos descargados y distingue proyecciones de hechos confirmados.
4. Para continuar: guarda el JSON con fecha y una nota de los cambios realizados. Conserva las fuentes de tus supuestos.
5. Al obtener nueva evidencia: carga el borrador, actualiza el modelo y compara con la revisión anterior.

dataPLAN es una solución del ecosistema dataempresas.com. Su valor crece con la calidad de la información que incorporas y con las preguntas que haces antes de comprometer capital. Antes de invertir, haz los números.
