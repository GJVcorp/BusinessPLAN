# CHANGELOG GJVcorp_BusinessPLAN

Todos los cambios relevantes del proyecto deben registrarse aquí.

---

## v0.81 - 2026-09-17

### Cierre: verificación con la herramienta de la especificación y limpieza

- **Verificación de compatibilidad con `pdfplumber`** (la herramienta que exige el criterio de
  aceptación del formato), sobre los documentos generados aquí y sobre los del generador de
  referencia de la misma empresa-año: **8 y 6 páginas**, **376 y 246 casilleros legibles** en ambos,
  los seis rótulos de cabecera, el código de formulario, el título y el bloque de cierre, sin
  declaración jurada. Criterio completo sobre lo nuestro: **0 diferencias y 0 filas ausentes**.
- **`pdfplumber` es solo para verificar**: no es dependencia de la aplicación (el generador usa
  `fpdf2`) ni se declara en `requirements.txt`.
- **Limpieza de temporales**: se eliminaron `debug.log` (registro de WebGL del 09/09, sin uso en el
  código), la carpeta `scratch/` con archivos de prueba de sesiones anteriores y todas las carpetas
  `__pycache__`. El proyecto queda sin archivos temporales (0).
- **Documentación al día**: el índice y los documentos citan la versión vigente; el hallazgo del
  centavo de redondeo queda registrado con su causa, el intento de corrección y su reversión.

---

## v0.80 - 2026-09-17

### EEFF en el formato exacto de la SCVS: dos documentos, no uno

- **Referencia aportada por el usuario**: la especificación del formato de la SCVS (constantes medidas
  sobre los PDF originales) y dos documentos de muestra generados con su herramienta.
- **Antes**: un solo PDF en A4 horizontal con ESF + ERI, una columna por año y un panel de cuadre.
- **Ahora**: los **dos documentos oficiales**, cada uno con su formulario:
  - `create_scvs_eeff_pdf(documento="balance")` → 376 casilleros (códigos 1, 2 y 3), **8 páginas**.
  - `create_scvs_eeff_pdf(documento="resultado")` → 246 casilleros (códigos 4 a 8), **6 páginas**.
  - El reparto se decide por la **primera cifra del casillero**, nunca por la posición en la lista.
- **Medidas reproducidas**: A4 (595 × 842 pt), márgenes de 21 pt, bloque de identificación de
  179/90/282 pt con filas de 13 pt (logo en la primera columna, unida en vertical, y la fila de la
  fecha de la junta unida a todo el ancho solo en el balance), título centrado a 8 pt, tabla de datos
  de 371/90/90 pt con filas de 12 pt, Helvetica 6 pt (columna CUENTA a 5,5 pt), azul SCVS
  RGB(23, 66, 150), rejilla azul en la identificación y negra de 0,6 pt en la tabla, cabecera
  `CUENTA | CÓDIGO | VALOR (En USD$)` repetida en cada página.
- **Valores**: dos decimales con punto y sin separador de miles; **las filas en cero también se
  imprimen** (342 en el balance y 220 en el resultado con un plan de prueba) y cada descripción ocupa
  una sola línea, de modo que un extractor posterior nunca pierda un casillero (el caso crítico es el
  código 1020602, de 98 caracteres).
- **Bloque de cierre** de tres párrafos: corte de firmantes por protección de datos personales, la
  justificación legal y la nota aclaratoria. Este documento **no** reproduce la declaración jurada ni
  la certificación de la SCVS: se identifica como PROYECCIÓN.
- **Datos de identificación**: tres campos nuevos en la sección NIIF (RUC, expediente y año, con el
  año prellenado) que se guardan en el borrador. Lo que falte se imprime «NO DISPONIBLE», igual que
  la dirección y la fecha de la junta. El nombre del archivo es el oficial `RUC_ANIO_…`.
- **Rendimiento**: los dos PDF se memorizan por firma del plan y datos de identificación (generarlos
  cuesta ~1,2 s). Además el logo se reduce a la resolución de impresión: cada documento pasó de
  ~1,2 MB a ~190 KB.
- **Pruebas**: `test_los_dos_documentos_scvs_cumplen_el_formato` verifica el número exacto de páginas,
  que los 376/246 casilleros estén presentes con su valor, que las filas en cero no se omitan, que la
  descripción más larga quede en una línea, la cabecera, el cierre y la ausencia de la declaración
  jurada. Total del proyecto: **157 pruebas**.

### Índice del sistema

- **`assets/index.md`**: mapa del sistema y de la documentación —puesta en marcha, entregables,
  pestañas, IA gratuita, formato SCVS, versiones y respaldos, pruebas y límites declarados— con
  enlaces a cada documento.
- **Afirmaciones corregidas**: el README y el descriptivo del sistema anunciaban «5 entregables PDF +
  1 Excel»; tras separar el formulario en dos documentos el inventario real es **7 PDF + 2 Excel**, y
  la estructura de archivos ya incluye el índice.

---

### Hallazgo abierto: un centavo de redondeo en el formulario impreso

- **Comparación con el generador de referencia** (`GJVcorp superCIAS generaPDF`) sobre documentos
  reales de la misma empresa-año: los dos sistemas producen la misma estructura —8 y 6 páginas, 376 y
  246 casilleros legibles con pdfplumber, los seis rótulos de cabecera, el código de formulario, el
  título y el bloque de cierre— y ninguna declaración jurada.
- **Diferencia medida**: en el documento de referencia **todas** las identidades impresas cuadran a
  `0.00`; en el nuestro `1 = 2 + 3` (activo = pasivo + patrimonio) difería **0.01**.
- **Causa**: el motor calcula con precisión completa y cada casillero se redondea por separado al
  imprimir, mientras que los subtotales se agregaban con los valores sin redondear.
- **Intento de corrección y reversión**: agregar los subtotales desde los valores ya redondeados
  arreglaba esa identidad pero **rompía otras dos** —`307 = 707` por un centavo y una validación V en
  rojo—, porque las líneas de resultado se derivan por otra vía. Se revirtió: el cálculo exacto queda
  como estaba (V1-V8 en verde, descuadre 0,000000) y la reconciliación de centavos queda como
  **decisión contable pendiente**: elegir qué casillero absorbe el redondeo en los dos estados a la
  vez, para que todo el formulario impreso cuadre sin romper ninguna otra identidad.
- La nota quedó documentada en `niif_mapping._aggregate()` para que nadie repita el intento a ciegas.

---

## v0.79 - 2026-09-17

### Mensajes y encabezados fuera de su sitio (defectos reportados)

- **La viñeta de «Semilla determinista» aparecía en casillas ajenas.** Su CSS estaba escrito como
  `div[data-testid="stCheckbox"] …` **sin acotar**, así que se aplicaba a **todas** las casillas del
  sistema: al pasar el ratón por la casilla de los EEFF NIIF (u otra cualquiera) salía el mensaje de
  la semilla de Montecarlo. Además, la misma regla ocultaba el icono de ayuda `(?)` de **todas** las
  casillas, incluida la de NIIF.
  - **Corrección**: las cinco reglas se acotan a su propia casilla con
    `:is(.st-key-mc_seed_checkbox, div[data-testid="stElementContainer"]:has(input[aria-label="Semilla determinista (Seed 42)"]))`.
    Se usan las dos vías —la clase `st-key-<clave>` que genera Streamlit y el selector por etiqueta—
    para que funcione aunque cambie el anidamiento del DOM. Si el navegador no soportara `:has()`, la
    viñeta simplemente no se muestra: nunca aparece en la casilla equivocada.
- **La sección NIIF dibujaba su encabezado dos veces** cuando la casilla estaba activada: había un
  `st.markdown("#### EEFF proyectados — formato NIIF Supercias")` antes de la casilla y otro repetido
  dentro de la rama activa. Se eliminó el segundo.
- **Pruebas**: `test_integridad.InterfazSinFugasTests` (2 pruebas) falla si vuelve una regla CSS sin
  acotar o si el encabezado de la sección NIIF se repite. Total del proyecto: **156 pruebas**.

---

## v0.78 - 2026-09-17

### El formulario NIIF informa un solo ejercicio: el Año 1

- **Corrección de alcance indicada por el usuario**: el formulario de la Superintendencia de Compañías
  se presenta por **un único ejercicio**, así que la proyección no debe informar varios años.
- **Antes**: el PDF y el Excel del formulario llevaban **una columna por año** del horizonte (Año 1 a
  Año N, hasta siete), lo que no corresponde a la presentación oficial y dificultaba la transcripción.
- **Ahora**: se informa **solo el Año 1**. `niif_mapping.ANIO_INFORMADO = 1` es la única fuente de esa
  decisión y `build_projection` publica tablas separadas:
  - `esf_frame_formulario` / `eri_frame_formulario`: catálogo completo (376 ESF · 246 ERI) con la
    columna del Año 1.
  - `esf_frame_con_movimiento` / `eri_frame_con_movimiento`: cuentas con movimiento **del Año 1**,
    que es lo que ve la pestaña 7.
  - `esf_frame` / `eri_frame`: se conserva la salida multi-anual del motor, de modo que **nada se
    pierde** y el cuadre se sigue validando año por año.
- **Encabezado del PDF**: «EJERCICIO INFORMADO: Año 1 (proyección)» y «HORIZONTE DEL MODELO: N años
  (en las demás tablas del plan)», en lugar de «Año 1 a Año N». Las tablas se rotulan
  «PROYECCIÓN · EJERCICIO AÑO 1».
- **Nota metodológica nueva** (visible en pantalla, en el PDF y en la hoja *Notas* del Excel): el
  formulario informa un único ejercicio y la proyección multi-anual se conserva en las demás tablas y
  en el Anexo Técnico-Financiero.
- **Pruebas**: `test_el_formulario_informa_un_solo_ejercicio` (una sola columna, catálogo completo,
  salida multi-anual preservada) y `test_el_pdf_y_el_excel_informan_solo_el_ano_1` (lee el texto
  realmente dibujado en el PDF y comprueba que **no aparece «Año 2» ni «Año 3»**, y que las hojas ESF
  y ERI del Excel traen una única columna). El lector de PDF de las pruebas ahora deshace los escapes
  de paréntesis del formato. Total del proyecto: **154 pruebas**.

---

## v0.77 - 2026-09-17

### Fuera la precisión falsa en el tiempo de espera

- Se retiró el anuncio «puede tardar hasta 5 minutos y 39 segundos» de los **cuatro** lugares donde
  aparecía: la ayuda del botón, el aviso bajo el botón y los dos mensajes de progreso (auditoría y
  dictamen Montecarlo).
- **Por qué no era real**: ese número era el techo interno de la cadena de respaldo, no una
  estimación del proveedor. En condiciones normales la consulta tarda segundos; solo se acerca a ese
  tope si la cuota gratuita obliga a recorrer varios proveedores. Anunciarlo como tiempo de espera
  prometía una precisión que el sistema no controla.
- **Ahora dice**: «Un solo clic basta: la auditoría puede tardar varios minutos», y en el progreso
  «Consultando el proveedor gratuito (puede tardar varios minutos)».
- **El techo real se mantiene**: `AI_TIEMPO_TOTAL_MAXIMO` (339 s) sigue acotando la cadena completa,
  porque no prometer una cifra no significa esperar sin límite.
- **Pruebas**: la que ataba el texto de la interfaz a la constante pasa a exigir que la interfaz no
  anuncie **ninguna** cifra de minutos (`\d+\s*minutos` ausente de `GJVbp.py`) y que el motor
  conserve el techo. Total del proyecto: **152 pruebas**.

### Revisión de integridad y documentación (misma versión)

- **Auditoría de entregables**: se generaron y validaron los 8 archivos (OnePager, Montecarlo con y sin
  IA, interpretación Montecarlo, Investment Deck de 20 páginas, Anexo técnico, Informe de Auditoría AI,
  modelo Excel y EEFF NIIF en PDF y Excel): todos con firma válida, `%%EOF` presente y cuadre NIIF
  correcto (descuadre 0,000000, validaciones V1-V8 en verde, sin declaración jurada). `pip check` sin
  dependencias rotas.
- **Documentación corregida** (tenía deriva real respecto al sistema entregado):
  - `README.md` y `00 GJVcorp Sistema Business Plan.md` seguían describiendo **3 motores cableados**
    (`Gemini 2.5 Flash`, `Llama 3.1`, `Gemma 2`) y **Gemini 2.5 Flash API** en la pila tecnológica.
    Ahora describen el catálogo de proveedores gratuitos, los módulos nuevos y el comando único de
    pruebas.
  - `00 PLAN IMPLEMENTACION IA + EEFF NIIF.md` marcaba el **Hilo A como «Pendiente»** y citaba
    v0.71, además de recomendar GitHub Models y modelos locales, **descartados por decisión del
    proyecto**. Estado, versión y decisión quedaron corregidos.
  - `MANUAL_OPERATIVO_USUARIO.md`: edición y versión actualizadas, y se documenta lo que ahora hace el
    sistema (un solo clic, tiempo «varios minutos», bloqueo del botón y su liberación, línea que
    declara el modelo y el proveedor efectivos) con dos casos nuevos de solución de problemas.
- **Hallazgo pendiente de decisión**: el respaldo ZIP incluye `.env` (con las claves reales),
  `debug.log` y `ai_quota.sqlite3`. Si un respaldo se comparte, las claves viajan con él.

---

## v0.76 - 2026-09-17

### El botón de auditoría se bloquea solo mientras la consulta corre

- **Defecto reportado**: terminada la auditoría, el botón seguía bloqueado; querer cambiar de modelo
  o relanzarla era imposible. Peor aún: al estar deshabilitado, hacer clic sobre él no provocaba el
  redibujado que lo habría liberado, así que el usuario quedaba atrapado en ese estado.
- **Causa**: la bandera `_auditoria_en_curso` se leía con `pop`, de modo que el bloqueo se dibujaba
  en una pasada que ya no tenía ninguna consulta en marcha y solo se liberaba si el usuario
  interactuaba con algún otro control.
- **Corrección**: `ui_helpers.auditoria_bloqueada()` fija la regla —**solo** el estado `en_curso`
  bloquea; cualquier estado terminal o la ausencia de estado libera— y `st.button(on_click=...)`
  marca ese estado **antes** del redibujado, de modo que el botón ya sale bloqueado en la misma
  pasada en que se pulsa (el navegador deja de enviar clics) y el clic se sigue informando. Al
  terminar, un `finally` deja el estado en `completada` y un `st.rerun(scope="fragment")` redibuja
  el diálogo con el botón libre. Los avisos (datos insuficientes, clic duplicado) se muestran en la
  pasada siguiente, ya con el botón disponible.
- **Redibujado del diálogo**: `st.rerun(scope="fragment")` reejecuta solo el diálogo sin cerrarlo;
  si no fuera posible se recurre al redibujado completo, y la autocuración usa `permitir_completo=False`
  para no cerrar el diálogo recién abierto.
- **Verificación**: 4 pruebas nuevas. Una de ellas comprueba el ciclo en la **interfaz real**
  (AppTest: bloqueado en `en_curso`, libre en `completada`) y otra fija el mecanismo del que depende
  todo el diseño: que un botón dibujado `disabled` sigue informando el clic que disparó su
  `on_click`. Total del proyecto: **152 pruebas**.

---

## v0.75 - 2026-09-16

### Revisión de los cambios anteriores: dos defectos residuales corregidos

- **Los PDF escribían «?» en lugar de la tipografía del modelo.** El informe de auditoría y el
  dictamen Montecarlo eran los dos únicos caminos que usaban `encode('latin-1', 'replace')` en vez
  del saneado del proyecto: el guion largo, las comillas curvas y los puntos suspensivos —que los
  modelos escriben de forma habitual— salían como `?`. Medido: **9 interrogantes** en un informe de
  prueba con «—», comillas curvas y «…». Los 8 usos inseguros de `exporters.py` pasan a
  `_pdf_safe_text()`, que los convierte en `-`, `"` y `...` en vez de destruirlos. Ya no queda ninguno.
- **El techo de tiempo anunciado no estaba activo.** La interfaz prometía «hasta 5 minutos y 39
  segundos», pero `chat_with_fallback()` recibía `limite_segundos=None` de sus dos llamadores, de
  modo que el valor era infinito y la cadena podía encadenar hasta 8 intentos de 150 s. Ahora el
  parámetro vale por omisión `TIEMPO_TOTAL_MAXIMO` (339 s), así que el texto de la interfaz y el
  comportamiento real coinciden. La prueba `test_el_tiempo_prometido_en_la_interfaz_es_el_que_aplica_el_motor`
  lee los segundos del propio texto de `GJVbp.py` y los compara con la constante: si alguien cambia
  uno sin el otro, la suite falla.
- **Pruebas**: `test_integridad.SaneadoDePdfTests` (5 pruebas) lee el texto **realmente dibujado** en
  los PDF (descomprimiendo sus flujos) para verificar que no hay «?», que la cadena se corta al
  agotarse el tiempo y que ningún PDF vuelve al saneado inseguro. Total del proyecto: **148 pruebas**.
- **Verificado en la interfaz real** con `AppTest`: con una auditoría de Groq en el estado, el modal
  muestra «🤖 Análisis elaborado por GPT-OSS 120B — Groq, proveedor gratuito en vivo», y el dictamen
  Montecarlo, que por omisión es determinista local, muestra «🧮 … ningún proveedor de IA respondió».

---

## v0.74 - 2026-09-16

### Saber qué modelo hizo el análisis

- **Interfaz**: bajo el resultado, la auditoría y el dictamen Montecarlo ahora declaran el modelo
  efectivo, no la intención del selector: «🤖 Análisis elaborado por GPT-OSS 120B — Groq, proveedor
  gratuito en vivo», o «🧮 respaldo local determinista … no se consumió cuota» cuando ningún
  proveedor respondió. Se oculta la frase de origen si no hay dato de origen.
- **Informe PDF**: el encabezado decía «Motor AI: auto» porque se rotulaba con lo elegido en el
  selector. Ahora `exporters._motor_declarado()` da prioridad a `metadata.model_label`, es decir al
  modelo que realmente respondió; «auto» ya no puede aparecer como si fuera un modelo.
- **Defecto grave detectado por las propias pruebas**: al incorporar la etiqueta del catálogo al
  encabezado, fpdf2 abortaba con `FPDFUnicodeEncodingException` porque el guion largo «—» de las
  etiquetas («GPT-OSS 120B — Groq») no existe en las fuentes base. El subtítulo se sanea con
  `_pdf_safe_text()` antes de dibujarse; la prueba `test_el_informe_se_genera_con_una_etiqueta_real_del_catalogo`
  genera el informe completo y verifica el encabezado y la ausencia de «?».
- **Encabezado robusto**: `_ajustar_una_linea()` ajusta también el subtítulo (9 pt, mínimo 7 pt) para
  que ni el título ni la línea de motor puedan invadir el recuadro del logo.

---

## v0.73 - 2026-09-16

### Párrafo del dictamen colapsado en pantalla y caracteres raros en el PDF (defecto real)

- **Causa medida, no supuesta**: `openai/gpt-oss-120b` (Groq) escribe espacios tipográficos en lugar
  de espacios normales: `USD\u202f204,500`, `25\u202f%`, `12\u202f%`. Se comprobó en vivo — 5 a 8
  ocurrencias de **U+202F (espacio estrecho sin salto)** por dictamen de 350 palabras.
- **Efecto en la interfaz**: el dictamen se muestra con `text-align: justify`; como U+202F **no permite
  salto de línea**, el navegador no podía partir el texto: la línea anterior se estiraba con huecos
  enormes y el resto se veía como un bloque apelmazado que desbordaba el recuadro.
- **Efecto en el PDF**: U+202F no existe en las fuentes base y `latin-1` lo sustituía por `?`.
- **Corrección**: `ai_auditor.normalizar_espacios()` convierte 18 espacios/separadores exóticos
  (U+00A0, U+202F, U+2009, U+200B, U+FEFF…) en espacios normales y compacta los repetidos. Se aplica
  a todo texto de modelo **al entrar**, antes de la interfaz y de cualquier entregable, tanto en la
  auditoría como en el dictamen Montecarlo. `exporters.PDF_TEXT_REPLACEMENTS` cubre el mismo conjunto.

### Encabezado del Informe de Auditoría AI

- Con una razón social larga (`GJVrecycle S.A. - División PLÁSTICOS Y POLÍMEROS`) el título se dibujaba
  **encima del recuadro del logo**. El código de dibujo era idéntico al original: el defecto aparecía
  con cualquier nombre que superara los 145 mm reservados a la izquierda del logo.
- **`_titulo_auditoria_ajustado()`**: conserva el cuerpo de 14 pt cuando el título cabe —de modo que
  las razones sociales habituales no cambian de tamaño—, lo reduce hasta 10 pt si hace falta y, como
  último recurso, recorta con puntos suspensivos. Ningún título puede invadir el logo.

### Catálogo de IA

- **Retirado `groq/qwen/qwen3.6-27b`**: Groq ya no lo ofrece y devolvía HTTP 404, gastando un eslabón
  de la cadena Montecarlo. La cadena usa ahora `groq/qwen/qwen3.8-27b`, verificado vigente con
  `tools/verificar_catalogo_ia.py`.
- **Pruebas**: `test_integridad.EspaciosExoticosTests` (6 pruebas) cubre la normalización, la ausencia
  de `?` en los PDF, el ajuste del título y que toda cadena use solo modelos existentes del catálogo.

---

## v0.72 - 2026-09-13

### Hilo A: IA multi-modelo, gratuita y actualizable

- **`ai_catalog.json`**: catálogo declarativo de proveedores, modelos y cadenas de respaldo. Añadir,
  retirar o cambiar de modelo es edición de datos, no de código.
- **Política de gratuidad codificada**: la carga del catálogo **falla** si algún proveedor declara
  `free` distinto de verdadero, exige tarjeta de crédito o es local. Quedan fuera, por decisión del
  proyecto, **GitHub Models** y los **modelos locales**.
- **Proveedores incluidos** (todos con capa gratuita permanente y sin tarjeta): Cloudflare Workers AI,
  Cerebras, Groq, Google AI Studio y OpenRouter en sus variantes `:free`.
- **DeepSeek por vías gratuitas**: `DeepSeek R1 Distill Qwen 32B` en Cloudflare Workers AI y
  `deepseek/deepseek-v4-flash:free` en OpenRouter. La API oficial de DeepSeek, que es de pago, no se usa.
- **`ai_providers.py`**: registro, tres adaptadores de protocolo (OpenAI-compatible, Gemini nativo y
  Cloudflare Workers AI), presupuesto de cuota por proveedor con respeto de `Retry-After`, cadenas de
  respaldo y degradación garantizada al dictamen determinista local.
- **`ai_auditor.py`**: se eliminan los clientes HTTP propios; la auditoría y la interpretación de
  Montecarlo pasan por la capa de proveedores. El respaldo local mantiene sus tres voces editoriales
  pero **ya no atribuye el texto a un modelo** que no lo generó.
- **Interfaz**: el selector se construye desde el catálogo y muestra solo los proveedores con clave
  configurada, con aviso de privacidad cuando el proveedor entrena con los datos. La elección se guarda
  en el borrador.
- **Pruebas**: `test_ai_providers.py` con 31 pruebas (política de gratuidad, adaptadores, cadenas,
  presupuesto, credenciales nunca expuestas) y reapuntado de los parches de red de las suites previas.

### Gestión de límites para uso multiusuario

- **`ai_quota.py`**: la cuota deja de vivir en memoria y pasa a **SQLite** (`ai_quota.sqlite3`), con
  reserva atómica (`BEGIN IMMEDIATE`) para que dos usuarios simultáneos no consuman la misma última
  solicitud, y con trazabilidad por proveedor y por usuario.
- **Tope por usuario**: 20 consultas de IA al día por sesión (`AI_LIMITE_USUARIO_DIA` evita que unos
  pocos agoten la cuota compartida). Se puede ajustar sin tocar código.
- **`Retry-After`**: un 429 bloquea ese proveedor el tiempo que indique (60 s por defecto) y la cadena
  continúa con el siguiente.
- **Panel «Límites y cuota de IA»** en la barra lateral: consumo del día, tope y restante por proveedor,
  y consumo personal.
- **Kilo Code** se incorpora como proveedor gratuito **sin registro** (verificado en vivo: HTTP 200 sin
  clave), lo que permite obtener dictámenes con IA sin configurar nada.
- **Pruebas**: `test_ai_quota.py` cubre persistencia entre instancias, topes por minuto, día y usuario,
  respeto de `Retry-After`, salto al proveedor con cuota y degradación al respaldo determinista.

### Catálogo de modelos corregido y verificable

- **Groq**: se retiraron `llama-3.3-70b-versatile`, `qwen3-32b` y `kimi-k2`, que Groq ya no ofrece
  (el primero se apagó el 16/08/2026). El catálogo usa ahora `openai/gpt-oss-120b`, `openai/gpt-oss-20b`,
  `qwen/qwen3.6-27b`, `qwen/qwen3.8-27b` y `groq/compound`, verificados contra la consola de Groq.
- **Proveedor nuevo sin registro**: OVHcloud AI Endpoints, con capa gratuita anónima (2 solicitudes por
  minuto por IP, sin cuenta ni clave). La aplicación obtiene dictámenes con IA **sin configurar nada**.
- **Google** actualizado a `gemini-2.5-flash`, `gemini-3.5-flash`, `gemini-2.5-flash-lite` y
  `gemma-4-31b-it`; **OpenRouter** a las variantes `:free` vigentes.
- **`tools/verificar_catalogo_ia.py`**: contrasta el catálogo con la lista real de modelos de cada
  proveedor y señala los identificadores que ya no existen. Los catálogos gratuitos rotan, así que esta
  herramienta es la forma de mantenerlo al día sin tocar código.
- La disponibilidad sin claves cambia el mensaje de la interfaz: ahora informa cuántos proveedores están
  **listos**, no cuántos tienen clave.

### Aviso de configuración de la IA

- Cuando no hay ninguna clave configurada, el mensaje ya no es un volcado técnico: explica que el
  dictamen con IA está inactivo, dónde obtener cada clave gratuita y cómo activarla en `.env`. El
  detalle por proveedor queda en un desplegable secundario y en `metadata["attempts"]`.
- La barra lateral muestra cuántos proveedores tienen clave y cuántos modelos están disponibles.
- El limitador de sesión (5 análisis por minuto) se puede reiniciar desde las pruebas.

### Ajustes de integridad

- **Montecarlo**: guardia contra la división por cero que provocaba el aviso de numpy con el plan en
  blanco.
- **Adaptador de Gemini**: las partes de la respuesta se unían sin separador, de modo que las tres
  secciones de la interpretación ejecutiva llegaban pegadas y el analizador no podía dividirlas. Ahora
  se unen con doble salto de línea.
- **Límites en pruebas**: el presupuesto de cuota es global y persistía entre pruebas (Google AI Studio
  admite 5 solicitudes por minuto), lo que hacía fallar las pruebas de extremo a extremo según el orden
  de ejecución. Se añadió `reset_all_limits()` y la suite pasa en cualquier orden.
- **Respaldo versionado**: se excluye `scratch/` del ZIP, que había pasado de 8 MB a 24 MB por las
  capturas del manual.

---

## v0.71 - 2026-09-13

### Integridad

- **Borrador JSON**: las tasas de participación de trabajadores y reserva legal no formaban parte del
  esquema `DRAFT_SCALAR_KEYS`, por lo que un plan guardado las perdía al reabrirse y volvían a 15 % y 10 %.
  Corregido.
- **Suite de integridad nueva** (`test_integridad.py`): verifica en seis configuraciones del plan
  (base, sin régimen de Ecuador, sin IVA, horizonte de 7 años, inversión en el año 2 y plan con pérdida)
  el cuadre del balance, las identidades del P&L, el tope de la reserva legal, el VAN/TIR/payback
  recalculados desde los flujos, la coherencia del Montecarlo, el cuadre del formulario NIIF, la
  fidelidad del catálogo, la higiene del código, el esquema del borrador y la alineación de la versión.
- **Alineación de versión**: README y descripción del sistema declaraban `v0.70` con la aplicación en
  `v0.71`; ahora coinciden con `version.py`. La propia suite detecta esta desalineación.
- **`clear_draft` (`GJVbp.py`)**: al pulsar *Limpiar y comenzar de nuevo*, las dos tasas nuevas quedaban
  como cadena vacía y el control numérico fallaba con `'<' not supported between instances of 'str' and
  'float'`. Se reinician ahora en `0.0`, y una prueba estática impide que vuelva a ocurrir con cualquier
  clave tipada futura.

### Nuevo entregable: EEFF proyectados en formato NIIF Supercias

- **`niif_mapping.py`**: traduce la proyección financiera a las cuentas del formulario `SCV.NIIF`.
  Sólo asigna importes a cuentas hoja y calcula todos los subtotales y totales sumando los hijos según
  la jerarquía del catálogo, de modo que el formulario sea internamente consistente.
- **Formato oficial**: se conservan código, etiqueta y **orden físico** de las 376 cuentas del Estado de
  Situación Financiera y las 246 del Estado de Resultado Integral extraídas de los formularios reales.
- **`assets/niif/niif_clasificacion.json`**: reglas editables de clasificación de inversiones (clase de
  propiedad, planta y equipo o intangible), gastos (cuenta NIIF) y líneas de negocio (bien o servicio).
  Añadir una regla no requiere tocar código.
- **Exportadores** (`exporters.py`): `create_niif_projection_pdf` (A4 horizontal, con bloque de
  identificación, tablas ESF y ERI y panel de validaciones) y `create_niif_projection_excel`
  (hojas `ESF`, `ERI`, `Cuadre`, `Clasificación` y `Notas`).
- **Interfaz** (pestaña 7): panel de cuadre, pestañas ESF/ERI/cuadre y dos descargas nuevas.
- **Depreciación por clase**: se abre la propiedad, planta y equipo por rubro y se separan los
  intangibles (`1020403` y `1020405`).
- **Costo de ventas reconstruido**: la variación de inventario se reporta en `5010105`, `5010106` y
  `5010108`, de forma que `50101` coincida exactamente con el costo de ventas del motor.
- **Validaciones V1 a V8**: activo = pasivo + patrimonio, cadena de resultados, resultado del ejercicio
  contra la ganancia neta y desglose patrimonial. Se muestran en pantalla y en el PDF.
- **Pruebas**: `test_niif_mapping.py` con 11 pruebas, incluida la fidelidad del catálogo, el cuadre, la
  coincidencia con el balance y el resultado del motor, y el funcionamiento sin IVA y sin régimen de Ecuador.

### Simplificaciones declaradas del mapeo

- El inventario del motor se reporta como materia prima (`1010301`).
- La nómina completa va a gastos administrativos (`5020201` y `5020202`): el motor no distingue mano de
  obra directa de indirecta.
- La participación de trabajadores y el impuesto a la renta se liquidan en el mismo ejercicio, por lo que
  `2010702` y `2010705` quedan en cero.

---

## v0.70 - 2026-09-13

### Corrección de las 10 inconsistencias confirmadas en la auditoría técnica

1. **Investment Deck — subtítulos dinámicos (`exporters.py`)**: los pies de las páginas 13, 14, 16, 17 y 18
   contenían cifras literales del plan de ejemplo (`$1,50M`, `26 %`, `$333.429`, `56,7 %`, `$766.886`,
   `TIR 90,8 %`, `2 años`). Ahora se calculan a partir del modelo real. El título de la página 13 usa el
   horizonte configurado en lugar de la leyenda fija "5 AÑOS".
2. **Código muerto eliminado (`GJVbp.py`)**: se retiraron las definiciones duplicadas y sombreadas de
   `build_business_context_defaults` y `build_onepager_config`. La versión muerta conservaba el texto
   específico de reciclaje como valor por defecto.
3. **Versión única (`version.py`)**: se creó la fuente de verdad `APP_VERSION = "0.70"`, se muestra en la
   barra lateral y se alineó la documentación, que declaraba `v0.64` mientras los respaldos llegaban a `v069`.
4. **Descripción del Excel (`GJVbp.py`)**: la leyenda prometía "supuestos y fórmulas"; ahora informa que el
   libro contiene tablas calculadas (resultados, no fórmulas editables).
5. **Formatos de página documentados**: la documentación declaraba "Letter" para el OnePager y el Anexo,
   cuando el código genera A4 (y A4 horizontal en el deck). Corregido en los tres documentos.
6. **Montecarlo — metodología explícita (`GJVbp.py`)**: se añadió la advertencia de que el histograma muestra
   frecuencias simuladas sin presuponer normalidad, y que la simulación aproxima el flujo por EBITDA e impuesto.
7. **VaR 95 % precisado (`GJVbp.py`, `ai_auditor.py`, `exporters.py`)**: se describe como percentil 5 del VAN y
   se elimina la expresión "pérdida máxima probable".
8. **Convención de crecimiento anual (`GJVbp.py`, `finance.py`)**: las etiquetas y ayudas de las tres tablas
   indican `0.05 = 5 %`, se añadió una advertencia automática cuando un crecimiento supera 1.0 y la proporción
   quedó documentada en los dataclasses y en `_growth_factor`.
9. **`requirements.txt` saneado**: se declaró `requests` (usado por `ai_auditor.py` sin declarar) y se fijaron
   rangos compatibles con el entorno verificado.
10. **Recarga de módulos eliminada (`GJVbp.py`)**: se retiró `importlib.reload` de `ai_auditor`, `exporters` y
    `finance` en cada rerun, que recompilaba los tres módulos en cada interacción.

### Brechas del motor financiero (habilitantes del entregable NIIF)

1. **Participación de trabajadores (15 %)**: el motor no la calculaba. Ahora se descuenta de la utilidad
   antes de participación e impuestos, la base del impuesto a la renta se reduce en consecuencia y el
   resultado neto refleja la obligación. Configurable en `Cargas sociales y nómina`; se aplica solo en el
   régimen de Ecuador. El P&L expone `Utilidad antes de participación e impuestos` y
   `Participación trabajadores (15%)`.
2. **Reserva legal**: se incorpora la apropiación anual del 10 % de la utilidad neta con tope del 20 % del
   capital suscrito. Es una reclasificación patrimonial, no un gasto: no altera el resultado ni el cuadre
   del balance. El balance desglosa ahora `Capital`, `Reservas` y `Resultados acumulados`.
3. **Liquidación en el mismo ejercicio**: la participación y el impuesto se registran en el año en que se
   devengan, igual que el tratamiento previo del impuesto a la renta.

### Restricción legal en los entregables

- Nuevo `legal_constraints.py` con los fragmentos de la **declaración jurada** del formulario de la SCVS
  (Ley de Compañías, arts. 20, 445 y 460; COIP art. 270) que no deben reproducirse en ninguna proyección.
- Todos los PDF incorporan ahora la etiqueta `PROYECCIÓN` en el pie de página.
- Prueba de regresión nueva: `test_generated_documents_do_not_reproduce_the_sworn_declaration`.

### Obsolescencia de Streamlit

- `components.html(video_html)` (API retirada después de 2026-06-01) se reemplazó por `st.video()`.

### Aclaración documental

- El motor aplica 11,15 % de IESS patronal y la interfaz usa 12,15 % (11,15 % + 1 % de SECAP/IECE). Esa
  diferencia entre código y documentación queda ahora explicada en ambos lugares.

### Documentación
- Nuevo `assets/niif/` con el catálogo oficial de cuentas de la Superintendencia de Compañías
  (376 cuentas del Estado de Situación Financiera y 246 del Estado de Resultado Integral), los scripts de
  extracción y su README.
- README y descripción del sistema actualizados con la estructura real del proyecto.

---

## v0.64 - 2026-09-09

### Correcciones Funcionales y de Consistencia
- **Veredicto Montecarlo realista (`ai_auditor.py`)**: El fallback local ya no puede emitir una aprobación favorable cuando la probabilidad de éxito, el VAN y la TIR simulados son persistentemente negativos.
- **Consultas IA bajo demanda (`GJVbp.py`)**: Se eliminó la evaluación ansiosa que provocaba llamadas innecesarias a la interpretación Montecarlo durante lecturas del estado de sesión.
- **Invalidación de caché Montecarlo (`ui_helpers.py`, `GJVbp.py`)**: La app invalida resultados e interpretación cuando cambian entradas financieras, iteraciones o semilla, evitando reutilizar simulaciones obsoletas.
- **Modelo Gemini alineado (`ai_auditor.py`)**: La implementación efectiva queda sincronizada con el modelo mostrado en interfaz, `Gemini 2.5 Flash`.
- **Fallback trazable de IA (`ai_auditor.py`)**: Cuando falla el proveedor externo, la respuesta local ahora informa metadatos y advertencia visible en lugar de parecer una respuesta remota normal.

### Exportación, Dependencias y Limpieza Técnica
- **Dependencia declarada (`requirements.txt`)**: Se agregó `matplotlib` como dependencia explícita para soportar la generación del histograma Montecarlo en PDF.
- **PDFs compatibles con fpdf2 (`exporters.py`)**: Se reemplazó el uso obsoleto de `ln=True` por `new_x/new_y` y se añadió cobertura de prueba para el PDF institucional Montecarlo.
- **Helpers puros reutilizables (`ui_helpers.py`)**: Se extrajeron utilidades de formato, firma de simulación e histograma para reducir acoplamiento con Streamlit y simplificar pruebas.

### Documentación y Respaldo
- **Manual único vigente (`assets/MANUAL_OPERATIVO_USUARIO.md`)**: Se consolida la guía de uso en el manual operativo y se retira `MANUAL_USUARIO.md` para evitar duplicidad y deriva documental.
- **Documentación corregida (`assets/*.md`)**: El Excel queda descrito como libro de tablas calculadas, no como archivo con fórmulas embebidas; también se documenta el fallback local y la invalidez de caché Montecarlo.
- **Respaldo versionado (`00 backup GJVcorp_BusinessPLAN.bat`)**: Se actualizó la guía de uso del batch de respaldo incremental del proyecto para generar ZIPs versionados antes de cambios posteriores.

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
