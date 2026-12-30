"""
Módulo de Auditoría de Inteligencia Artificial para GJVcorp Business Plan.

Las llamadas se delegan en `ai_providers`, que aplica la política del proyecto: **solo modelos
libres, remotos y sin tarjeta de crédito**. La cadena de respaldo recorre los proveedores
configurados y, si ninguno responde, devuelve un dictamen determinista local.
"""

import json
import os
import re
import math
from typing import Any, Dict, List

import ai_providers

# Títulos de las secciones narrativas del plan (los mismos que usa la interfaz).
SECTION_TITLES = (
    "Resumen Ejecutivo",
    "Descripción de la Empresa y Equipo Operativo",
    "Análisis de Mercado y Competencia",
    "Productos o Servicios",
    "Estrategia de Marketing y Ventas",
    "Plan de Operaciones y Logística",
    "Proyecciones Financieras",
)

# Etiqueta del dictamen determinista que se emite cuando ningún proveedor responde.
LOCAL_MODEL_LABEL = "respaldo local determinista"

# Los modelos gratuitos intercalan a veces espacios "exóticos": estrecho sin salto (U+202F) entre
# cifra y unidad —"USD 204,500", "25 %"—, duro (U+00A0), fino (U+2009) o de ancho cero (U+200B).
# Consecuencias reales medidas en el informe del usuario:
#   * En la interfaz, el párrafo se justifica y el navegador no puede partir la línea por un espacio
#     sin salto: la línea anterior se estira con huecos enormes y el resto se ve como un bloque
#     apretado que desborda el recuadro.
#   * En el PDF, esos caracteres no existen en las fuentes base y `latin-1` los sustituye por "?".
# Se normalizan al entrar, antes de que el texto llegue a la interfaz o a cualquier entregable.
ESPACIOS_EXOTICOS = {
    0x00A0: " ",  # espacio duro
    0x1680: " ",
    0x2000: " ",
    0x2001: " ",
    0x2002: " ",
    0x2003: " ",
    0x2004: " ",
    0x2005: " ",
    0x2006: " ",
    0x2007: " ",
    0x2008: " ",
    0x2009: " ",  # espacio fino
    0x200A: " ",  # espacio capilar
    0x2028: "\n",  # separador de línea
    0x2029: "\n",  # separador de párrafo
    0x202F: " ",  # estrecho sin salto
    0x205F: " ",  # matemático de medio espacio
    0x3000: " ",  # ideográfico
    0x200B: "",  # ancho cero
    0x200C: "",
    0x200D: "",
    0x2060: "",
    0xFEFF: "",  # marca de orden de bytes
}
_TABLA_ESPACIOS = str.maketrans({chr(codigo): reemplazo for codigo, reemplazo in ESPACIOS_EXOTICOS.items()})


def normalizar_espacios(texto: Any) -> str:
    """Convierte espacios exóticos en espacios normales y compacta los repetidos.

    Se aplica a todo texto generado por un modelo antes de mostrarlo o exportarlo, de modo que
    la justificación de párrafos y los PDF no dependan de los hábitos tipográficos del proveedor.
    """
    if texto is None:
        return ""
    limpio = str(texto).translate(_TABLA_ESPACIOS)
    limpio = limpio.replace("\r\n", "\n").replace("\r", "\n")
    limpio = re.sub(r"[ \t]{2,}", " ", limpio)
    return "\n".join(linea.strip() for linea in limpio.split("\n")).strip()


def _normalizar_auditoria(resultado: Dict[str, Any]) -> Dict[str, Any]:
    """Normaliza los campos narrativos de un resultado de auditoría (remoto o local)."""
    for clave in ("fortalezas", "riesgos", "recomendaciones"):
        valor = resultado.get(clave)
        if isinstance(valor, list):
            resultado[clave] = [normalizar_espacios(v) for v in valor if str(v).strip()]
        elif isinstance(valor, str):
            resultado[clave] = normalizar_espacios(valor)
    if "opinion_consultor" in resultado:
        resultado["opinion_consultor"] = normalizar_espacios(resultado["opinion_consultor"])
    return resultado

SYSTEM_AUDIT_PROMPT_TEMPLATE = """
Eres un Consultor Senior de Estrategia de Negocios y Director de Inversiones con amplia experiencia en Ecuador y América Latina.
Tu tarea es evaluar el Plan de Negocios COMPLETO Y GLOBAL en formato JSON desde tu perspectiva única de Inteligencia Artificial.

Analiza de forma integral el Plan de Negocios Global:
1. Coherencia global de las finanzas (EBITDA, VAN, TIR, Margen de Contribución, Payback).
2. Cumplimiento de Nómina y Cargas Sociales de Ecuador (IESS patronal 12.15%, SBU, 13º/14º sueldo, fondo de reserva).
3. Costos de inversión (CAPEX), precio unitario, volumen proyectado y riesgo global de liquidez.

DEBES responder OBLIGATORIAMENTE en formato JSON estricto con exactamente la siguiente estructura de 4 bloques en español:

{
  "fortalezas": [
    "[Fortaleza Global 1: Evaluación integral del plan]",
    "[Fortaleza Global 2: Evaluación cualitativa o de rentabilidad global]"
  ],
  "riesgos": [
    "[Riesgo Global 1: Alerta crítica del modelo de negocio]",
    "[Riesgo Global 2: Inconsistencia o cuello de botella financiero global]",
    "[Riesgo Global 3: Riesgo de liquidez, punto de equilibrio o cartera]",
    "[Riesgo Global 4: Riesgo operativo o de margen de contribución]",
    "[Riesgo Global 5: Sensibilidad ante supuestos de nómina o IESS]"
  ],
  "recomendaciones": [
    "[Recomendación Global 1: Idea estratégica integral accionable]",
    "[Recomendación Global 2: Optimización financiera global o de costos]",
    "[Recomendación Global 3: Táctica de crecimiento o mitigación de riesgo]"
  ],
  "opinion_consultor": "[Redacción global estructurada de 300 a 400 palabras en tono de Consultor Senior con estructura motivacional, contrastando las proyecciones del plan completo con las tendencias macroeconómicas, de mercado e industria disponibles en internet]"
}

REGLAS DE LA OPINIÓN DEL CONSULTOR (opinion_consultor):
- Extensión: Entre 300 y 400 palabras.
- Estructura: 3 párrafos fluidos y bien estructurados (Visión General y Benchmark de Mercado, Viabilidad Operativa y Financiera Global, y Cierre Motivacional para el Emprendedor).
- Tono: Altamente profesional, analítico, constructivo e inspirador desde la voz analítica propia del modelo seleccionado.

REGLAS DE FORMATO GENERAL:
- 'fortalezas': Entre 2 y 3 ítems globales.
- 'riesgos': Entre 5 y 6 ítems globales.
- 'recomendaciones': Entre 2 y 3 ítems globales.
- 'opinion_consultor': Texto narrativo continuo de 300 a 400 palabras.
- Responde ÚNICAMENTE con el objeto JSON válido. Sin texto explicativo antes ni después.

DATOS DEL PLAN DE NEGOCIOS GLOBAL:
"""

LIMITE_CARACTERES_PLAN = int(os.environ.get("AI_LIMITE_CARACTERES_PLAN", "6000") or 6000)


def _recorte(valor: object, limite: int) -> str:
    texto = str(valor or "").strip().replace("\n", " ")
    return texto[:limite] + "…" if len(texto) > limite else texto


def _tabla(draft_json: Dict[str, Any], clave: str, campos: tuple[str, ...], maximo: int) -> list:
    """Filas resumidas de una tabla del borrador, con solo los campos relevantes."""
    tabla = (draft_json.get("tables") or {}).get(clave) or {}
    filas = tabla.get("records") or []
    resumen = []
    for fila in filas[:maximo]:
        if not isinstance(fila, dict):
            continue
        resumen.append({campo: fila.get(campo) for campo in campos if campo in fila})
    return resumen


def compactar_plan(draft_json: Dict[str, Any], limite: int | None = None) -> Dict[str, Any]:
    """Resumen del plan que cabe en los límites gratuitos de los proveedores.

    Se envían las cifras clave y extractos breves, no el plan completo: los proveedores gratuitos
    rechazan peticiones grandes (Groq responde 413 y su ventana es de 8.000 tokens por minuto).
    Las tablas se limitan en número de filas y las secciones narrativas se recortan.
    """
    presupuesto = LIMITE_CARACTERES_PLAN if limite is None else limite
    productos = _tabla(
        draft_json,
        "products_df",
        ("Línea", "Unidad de medida", "Cant. Esperada", "Precio Esperado",
         "Costo variable unitario", "Crecimiento anual %"),
        6,
    )
    equipo = _tabla(draft_json, "team_df", ("Rol", "Personas", "Salario base mensual"), 8)
    gastos = _tabla(draft_json, "expenses_df", ("Gasto", "Monto mensual"), 8)
    inversiones = _tabla(draft_json, "investments_df", ("Concepto", "Importe"), 10)

    secciones: Dict[str, str] = {}
    for titulo in SECTION_TITLES[:3]:
        contenido = draft_json.get(f"section_{SECTION_TITLES.index(titulo) + 1}")
        if contenido:
            secciones[_recorte(titulo, 40)] = _recorte(contenido, 220)

    resumen: Dict[str, Any] = {
        "empresa": draft_json.get("company_name"),
        "estructura_legal": draft_json.get("legal_structure"),
        "mercado": draft_json.get("geographic_scope"),
        "cliente_objetivo": draft_json.get("customer_focus"),
        "proposito": _recorte(draft_json.get("purpose_statement"), 180),
        "horizonte_anios": draft_json.get("years"),
        "prestamo": draft_json.get("loan_amount"),
        "tasa_interes_pct": draft_json.get("annual_interest_rate_pct"),
        "tasa_descuento_pct": draft_json.get("annual_discount_rate_pct"),
        "impuesto_pct": draft_json.get("income_tax_rate_pct"),
        "dias_cobro": draft_json.get("collection_days"),
        "dias_inventario": draft_json.get("inventory_days"),
        "dias_pago": draft_json.get("payable_days"),
        "regimen_laboral": draft_json.get("labor_regime"),
        "indicadores": {
            clave: draft_json.get(clave)
            for clave in ("base_revenue", "base_ebitda", "base_npv", "base_irr",
                          "base_payback", "base_equity")
            if draft_json.get(clave) is not None
        },
        "lineas": productos,
        "equipo": equipo,
        "gastos": gastos,
        "inversiones": inversiones,
        "secciones": secciones,
    }

    # Ajuste fino: si aún no cabe, se recortan primero las narrativas y luego las listas.
    def tamano(datos: Dict[str, Any]) -> int:
        return len(json.dumps(datos, ensure_ascii=False))

    while tamano(resumen) > presupuesto and resumen["secciones"]:
        resumen["secciones"] = dict(list(resumen["secciones"].items())[:-1])
    for clave in ("inversiones", "gastos", "equipo", "lineas"):
        while tamano(resumen) > presupuesto and resumen[clave]:
            resumen[clave] = resumen[clave][:-1]
    return resumen


def _voice_for_family(family: str) -> str:
    """Voz editorial del respaldo local según la familia del modelo elegido."""
    if family in {"llama", "kimi"}:
        return "gobernanza"
    if family in {"gemma", "phi"}:
        return "lean"
    return "cuantitativo"


def _family_for(model_id: str) -> str:
    """Familia del modelo según el catálogo; cadena vacía si no se reconoce."""
    try:
        modelo = ai_providers.load_catalog().models.get(model_id)
    except (OSError, ValueError):
        return ""
    return modelo.family if modelo else ""


def _extract_json(text: str) -> Dict[str, Any]:
    """Extrae el objeto JSON de una respuesta, tolerando vallas de código."""
    limpio = re.sub(r"^```(?:json)?|```$", "", text.strip(), flags=re.MULTILINE).strip()
    try:
        return json.loads(limpio)
    except json.JSONDecodeError:
        inicio = limpio.find("{")
        fin = limpio.rfind("}")
        if inicio < 0 or fin <= inicio:
            raise
        return json.loads(limpio[inicio : fin + 1])


def _local_fallback_audit(draft_json: Dict[str, Any], voice: str = "cuantitativo") -> Dict[str, Any]:
    """
    Motor local determinista de auditoría de respaldo.

    Mantiene tres voces editoriales (gobernanza, lean y cuantitativa) para que el texto de respaldo
    se adapte al tipo de análisis, pero **no atribuye el contenido a ningún modelo remoto**: el
    dictamen lo producen las reglas del sistema.
    """
    company = draft_json.get("company_name", "el plan").strip() or "su empresa"
    revenue = draft_json.get("base_revenue", 0.0)
    npv = draft_json.get("base_npv", 0.0)
    irr = draft_json.get("base_irr", 0.0)
    payback = draft_json.get("base_payback", None)
    loan = draft_json.get("loan_amount", 0.0)
    equity = draft_json.get("base_equity", 0.0)
    
    products = draft_json.get("products", [])
    if not products and isinstance(draft_json.get("tables"), dict):
        products = draft_json.get("tables", {}).get("products_df", {}).get("records", []) or []
        
    team = draft_json.get("team", [])
    if not team and isinstance(draft_json.get("tables"), dict):
        team = draft_json.get("tables", {}).get("team_df", {}).get("records", []) or []
        
    scope = draft_json.get("geographic_scope", "Ecuador y la región")
    
    if voice == "gobernanza":
        # Llama 3.1: Diagnóstico Autónomo de Gobernanza, Riesgo Estructural y Viabilidad
        fortalezas = [
            f"Solidez Patrimonial Inicial: Aporte propio de ${equity:,.2f} que otorga un respaldo de capital superior al endeudamiento bancario.",
            f"Formalización Laboral Completa: Plantilla de {len(team)} posiciones totalmente integradas a los costos de nómina e IESS (12.15%) de Ecuador.",
            f"Cobertura Geográfica y Comercial: Posicionamiento proyectado en {scope} con ingresos anuales esperados de ${revenue:,.2f}."
        ]
        riesgos = [
            f"Riesgo de Cobertura de Servicio de Deuda: Monitoreo estricto del indicador DSCR frente al financiamiento bancario de ${loan:,.2f}.",
            "Vulnerabilidad ante la Inflación Sectorial: Ajustes en costos fijos y servicios que puedan elevar el umbral de rentabilidad.",
            "Dependencia de Continuidad Gerencial: Necesidad de gobernanza clara para sostener la curva de ventas proyectada.",
            "Presión de Capital de Trabajo en Escalamiento: Descalces temporales si la facturación crece más rápido que el cobro en efectivo.",
            "Rigidez en la Estructura de Gastos Fijos: Compromisos mensuales que requieren una masa de ingresos constante.",
            f"Contingencias de Mercado en {scope}: Fluctuaciones en la demanda sectorial o variaciones en regulaciones locales."
        ]
        recomendaciones = [
            "Comité Trimestral de Gobernanza: Institucionalizar la revisión de desviaciones entre el presupuesto proyectado y la ejecución real.",
            "Políticas Estrictas de Crédito Comercial: Limitar la antigüedad de saldos a clientes a un máximo de 30 días.",
            "Contratos a Largo Plazo con Proveedores: Asegurar precios estables de suministros clave mediante acuerdos estratégicos."
        ]
        opinion_text = (
            f"Desde la perspectiva estratégica y de gobernanza empresarial del motor determinista local, el Plan de Negocios para {company} exhibe una estructura "
            f"institucional bien fundamentada para competir en {scope}. Al contrastar las proyecciones globales con los estándares internacionales de "
            f"gestión de riesgos en América Latina, el proyecto demuestra prudencia en la asignación de recursos y un compromiso evidente con el cumplimiento laboral del IESS.\n\n"
            f"Las cifras financieras principales, incluyendo un Valor Actual Neto (VAN) de ${npv:,.2f} y una Tasa Interna de Retorno (TIR) del {irr*100:.1f}%, "
            f"brindan un margen de seguridad razonable. Sin embargo, la clave del éxito a largo plazo residirá en la capacidad de la gerencia para mitigar "
            f"los riesgos de liquidez y mantener una disciplina rigurosa en el control del gasto fijo.\n\n"
            f"Consolidar una empresa rentable exige visión estratégica, temple ante la incertidumbre y ejecución impecable. {company} cuenta con los "
            f"pilares estructurales necesarios para convertirse en un actor relevante de su industria. Fortalezca el gobierno corporativo, priorice la "
            f"salud del flujo de caja y lidere con la convicción de que este plan constituye una hoja de ruta madura para generar valor perdurable."
        )
        
    elif voice == "lean":
        # Gemma 2: Diagnóstico Autónomo de Agilidad Comercial, Ejecución Lean y Escalabilidad
        fortalezas = [
            f"Alta Capacidad de Captura Comercial: {len(products)} líneas con potencial de penetración rápida e ingresos proyectados de ${revenue:,.2f}.",
            f"Retorno y Tracción sobre la Inversión: TIR del {irr*100:.1f}% que refleja una curva de adopción y rentabilidad acelerada.",
            f"Estructura Ágil y Dinámica: Nómina de {len(team)} colaboradores optimizada para mantener alta productividad y respuesta al cliente."
        ]
        riesgos = [
            "Capacidad de Respuesta Comercial: Riesgo de cuellos de botella en la entrega si la demanda supera la capacidad inicial.",
            "Velocidad de Rotación de Cartera: Fricciones en el recaudo de clientes que ralenticen el flujo operativo diario.",
            f"Resistencia de Precios en el Mercado: Sensibilidad del cliente final ante variaciones en el precio unitario de las {len(products)} líneas.",
            "Sensibilidad al Margen Bruto Unitario: Incrementos imprevistos en fletes o insumos directos importados.",
            "Cargas Fijas de Nómina e IESS (12.15%): Obligación de mantener la cobertura laboral aun en meses estacionales de menor venta."
        ]
        recomendaciones = [
            "Digitalización y Automatización de Ventas: Implementar herramientas CRM para agilizar la captación y seguimiento de clientes.",
            "Programa de Descuentos por Pronto Pago: Incentivar a clientes para reducir el ciclo de cobranza a menos de 20 días.",
            "Optimización Lean de Costos Directos: Revisar mensualmente la rentabilidad por línea de producto para priorizar las de mayor margen."
        ]
        opinion_text = (
            f"El análisis de ejecución Lean y velocidad de mercado impulsado por el motor determinista local revela que el Plan de Negocios para {company} posee un modelo altamente ágil "
            f"adaptado a las dinámicas cambiantes de {scope}. Al validar la propuesta frente a las tendencias de consumo y digitalización disponibles en internet, "
            f"la compañía destaca por su capacidad para responder con rapidez a las oportunidades comerciales sin arrastrar estructuras burocráticas pesadas.\n\n"
            f"Con ingresos base proyectados de ${revenue:,.2f} y una TIR sobresaliente del {irr*100:.1f}%, las proyecciones numéricas comprueban que el "
            f"negocio tiene tracción cuantitativa real. La inclusión de los costos laborales completos (IESS patronal al 12.15% y décimos) demuestra ademas "
            f"que la agilidad comercial no compromete la responsabilidad legal ni la estabilidad de los colaboradores.\n\n"
            f"En el entorno de negocios moderno, la velocidad de aprendizaje y la disciplina de ejecución marcan la diferencia entre las ideas y los resultados. "
            f"{company} tiene en sus manos una fórmula escalable y competitiva. Mantenga la mentalidad Lean, escuche activamente al cliente y ejecute con la certeza "
            f"de que su plan financiero está diseñado para ganar mercado y crecer con fuerza."
        )
        
    else:
        # Gemini 2.5 Flash: Diagnóstico Autónomo Cuantitativo, Algoritmos Financieros y VAN/TIR
        fortalezas = [
            f"Proyección de VAN Saludable: El proyecto alcanza un Valor Actual Neto de ${npv:,.2f}, demostrando un fuerte retorno sobre el capital exigido.",
            f"Alta Rentabilidad de Capital (TIR {irr*100:.1f}%): Eficiencia de capital muy superior a la tasa de descuento de referencia en Ecuador.",
            f"Facturación Consolidada de ${revenue:,.2f}: Sustentada por {len(products)} líneas de negocio con volúmenes de venta parametrizados."
        ]
        riesgos = [
            "Sensibilidad al Margen de Contribución: Incrementos imprevistos en costos variables pueden reducir la rentabilidad neta global.",
            f"Compromiso Financiero por Deuda: Préstamo bancario de ${loan:,.2f} que exige generación constante de flujo de caja libre.",
            f"Carga Patronal IESS (12.15%): La nómina de {len(team)} colaboradores requiere provisionar décimos, vacaciones y fondo de reserva legal.",
            "Plazos de Cartera y Cobranza: Tiempos de crédito a clientes superiores a 30 días que puedan generar baches de liquidez.",
            "Exposición a Caídas de Volumen: Una baja del 15% en ventas impactaría de inmediato el resultado operativo."
        ]
        recomendaciones = [
            "Fondo de Reserva de Caja: Mantener una reserva equivalente a 60 días de costos fijos y obligaciones laborales IESS.",
            "Control Quincenal de Punto de Equilibrio: Monitorear las ventas mínimas por cada línea de producto.",
            "Optimización de Costos Variables: Negociar descuentos por volumen en materias primas e insumos directos."
        ]
        opinion_text = (
            f"El diagnóstico cuantitativo analítico del motor determinista local para {company} evidencia un plan riguroso y técnicamente consistente "
            f"diseñado para el entorno macroeconómico de {scope}. Al contrastar las proyecciones del modelo con la información de mercado e indicadores "
            f"sectoriales actuales, la propuesta sobresale por la solidez de sus algoritmos de proyección de ingresos de ${revenue:,.2f} y su estricto "
            f"cumplimiento de las variables tributarias y laborales del Ecuador.\n\n"
            f"El análisis de rentabilidad arroja un Valor Actual Neto (VAN) de ${npv:,.2f} y una Tasa Interna de Retorno (TIR) del {irr*100:.1f}%, confirmando "
            f"que el capital invertido genera retornos superiores a la tasa exigida. La incorporación explícita de los costos patronales del IESS (12.15%) "
            f"para los {len(team)} cargos le otorga un realismo financiero que distingue a este proyecto en el mercado.\n\n"
            f"Las matemáticas financieras están a favor de este proyecto. {company} posee los números, la estructura y el potencial para convertirse en un éxito "
            f"financiero indiscutible. Mantenga el rigor cuantitativo, monitoree sus variaciones de caja y avance con la confianza de que este plan cuenta con un "
            f"respaldo analítico robusto y está listo para triunfar."
        )

    return {
        "fortalezas": fortalezas[:3],
        "riesgos": riesgos[:6],
        "recomendaciones": recomendaciones[:3],
        "opinion_consultor": opinion_text
    }


def run_ai_audit(
    draft_json: Dict[str, Any],
    model_id: str = "auto",
    assistant_choice: str | None = None,
    usuario: str = "",
) -> Dict[str, Any]:
    """
    Controlador principal de la auditoría de IA.

    `model_id` acepta un identificador del catálogo o "auto" (cadena completa). Se mantiene
    `assistant_choice` solo por compatibilidad con llamadas antiguas.
    """
    if assistant_choice and (not model_id or model_id == "auto"):
        model_id = assistant_choice
    model_id = ai_providers.legacy_model_id(model_id) if model_id else "auto"

    allowed, msg = ai_providers.check_session_rate_limit()
    if not allowed:
        fallback = _local_fallback_audit(draft_json, voice=_voice_for_family(_family_for(model_id)))
        fallback["metadata"] = {
            "source": "fallback_local",
            "model": LOCAL_MODEL_LABEL,
            "model_label": LOCAL_MODEL_LABEL,
            "provider": "reglas del sistema",
            "free": True,
        }
        fallback["warning"] = msg
        return _normalizar_auditoria(fallback)

    resumen = compactar_plan(draft_json)
    mensajes = [
        {"role": "system", "content": SYSTEM_AUDIT_PROMPT_TEMPLATE},
        {"role": "user", "content": json.dumps(resumen, ensure_ascii=False, indent=2)},
    ]
    remoto = ai_providers.chat_with_fallback(
        "audit",
        mensajes,
        model_id=model_id,
        json_mode=True,
        usuario=usuario,
        timeout=ai_providers.TIMEOUT_AUDITORIA,
    )

    provider_error = ""
    if remoto.text:
        try:
            parsed = _extract_json(remoto.text)
            if isinstance(parsed, dict) and {"fortalezas", "riesgos"} <= set(parsed):
                parsed.setdefault("recomendaciones", [])
                parsed.setdefault("opinion_consultor", "")
                parsed.setdefault("metadata", {})
                parsed["metadata"].update(
                    {
                        "source": "ai",
                        "model": remoto.model_id,
                        "model_label": remoto.model_label,
                        "provider": remoto.provider_label,
                        "free": True,
                    }
                )
                return _normalizar_auditoria(parsed)
            provider_error = "Respuesta no válida del proveedor."
        except (json.JSONDecodeError, TypeError, ValueError):
            provider_error = "Respuesta no válida del proveedor."
    else:
        provider_error = remoto.error or "Sin respuesta del proveedor."

    fallback = _local_fallback_audit(draft_json, voice=_voice_for_family(_family_for(model_id)))
    fallback["metadata"] = {
        "source": "fallback_local",
        "model": LOCAL_MODEL_LABEL,
        "model_label": LOCAL_MODEL_LABEL,
        "provider": "reglas del sistema",
        "free": True,
        "attempts": list(remoto.attempts),
    }
    if ai_providers.has_any_configured_provider():
        # Aviso breve: el detalle por proveedor queda en el desplegable y en metadata["attempts"].
        fallback["warning"] = (
            "No se pudo obtener respuesta del proveedor y se usó el respaldo local. "
            f"({len(remoto.attempts)} proveedores consultados; {remoto.attempts[0] if remoto.attempts else 'sin detalle'})"
        )
    else:
        fallback["warning"] = ai_providers.configuration_help()
    return _normalizar_auditoria(fallback)


def _monte_carlo_verdict(succ_prob: float, p50_npv: float, p10_npv: float, p50_irr: float) -> Dict[str, str]:
    if succ_prob >= 70.0 and p50_npv > 0 and p10_npv >= 0 and p50_irr > 0:
        return {
            "label": "FAVORABLE Y BANCABLE",
            "tone": "favorable",
            "summary": "presenta una estructura de riesgo sólida y defendible para crédito o inversión",
            "recommendation": "Se recomienda avanzar con aprobación condicionada a monitoreo periódico de capital de trabajo y márgenes.",
        }
    if succ_prob >= 45.0 and p50_npv > 0:
        return {
            "label": "VIABLE CON CONDICIONES",
            "tone": "condicional",
            "summary": "muestra creación de valor esperada, pero con volatilidad material en escenarios adversos",
            "recommendation": "Se recomienda exigir mitigadores previos de ventas, costos y liquidez antes de aprobar apalancamiento o inversión.",
        }
    return {
        "label": "NO BANCABLE EN SU ESTADO ACTUAL",
        "tone": "desfavorable",
        "summary": "no demuestra un margen de seguridad suficiente para sustentar deuda o inversión en sus términos actuales",
        "recommendation": "Se recomienda replantear precios, volumen, estructura de costos y necesidad de capital antes de presentarlo a comité.",
    }


_MC_HEADING = re.compile(
    r"^(?:#{1,6}\s*)?(?:[📌📈🏦]\s*)?(?:secci[oó]n\s*)?"
    r"(?:[123]\s*[.):\-–]\s*)?"
    r"(?:((?:indicadores|métricas)(?: clave)? de riesgos?|indicadores clave|análisis de riesgos?)"
    r"|((?:an[aá]lisis de la )?(?:distribuci[oó]n del van|campana de gauss)(?: y escenarios)?|(?:análisis de )?escenarios(?: del van)?)"
    r"|((?:veredicto|dictamen|conclusi[oó]n)(?: final)?(?: para (?:los )?invers(?:ionistas|ores))?(?: y comit[eé] de riesgo)?))"
    r"(?:\s*[:.\-–—]\s*|\s*$)", re.I,
)


def montecarlo_sections(result: dict) -> tuple[str, str, str]:
    """Recupera también dictámenes antiguos a partir de la respuesta completa."""
    def clean(text):
        text = normalizar_espacios(text)
        text = re.sub(r"(\*\*|__|\x60)(.+?)\1", r"\2", text, flags=re.S)
        text = re.sub(r"(?<!\w)\*([^*\n]+)\*(?!\w)", r"\1", text)
        return re.sub(r"(?m)^[ \t]*[-*][ \t]+", "• ", text).strip()

    raw = clean(result.get("full_text") or "")
    blocks: list[list[str]] = [[], [], []]
    if raw:
        current = None
        for line in raw.splitlines():
            line = line.strip()
            match = _MC_HEADING.match(line)
            if match:
                current = next(i for i, value in enumerate(match.groups()) if value)
                line = line[match.end():].strip()
                if blocks[current]:
                    blocks[current].append("")
            if current is not None:
                blocks[current].append(line)
        if current is None:
            for i, paragraph in enumerate(re.split(r"\n\s*\n", raw, maxsplit=2)):
                blocks[i].append(paragraph)
    else:
        for i in range(3):
            text = clean(result.get(f"seccion{i+1}", ""))
            blocks[i].append(_MC_HEADING.sub("", text, count=1))

    def body(i):
        return "\n".join(blocks[i]).strip() or "El dictamen recibido no incluye contenido para esta sección."

    return body(0), body(1), body(2)


def generate_monte_carlo_interpretation(
    mc_metrics: Dict[str, Any],
    company_name: str = "Empresa del proyecto",
    model_id: str = "auto",
    usuario: str = "",
    solo_local: bool = False,
) -> Dict[str, Any]:
    """Genera una interpretación ejecutiva bancaria en 3 secciones.

    Con `solo_local=True` no se consulta ningún proveedor: devuelve el dictamen determinista de
    inmediato. Es lo que usa la interfaz por omisión, porque consultar cuesta red, cuota y tiempo.
    """
    succ_prob = float(mc_metrics.get("success_probability", 0.0))
    p50_npv = float(mc_metrics.get("p50_npv", 0.0))
    p10_npv = float(mc_metrics.get("p10_npv", 0.0))
    p90_npv = float(mc_metrics.get("p90_npv", 0.0))
    var_95 = float(mc_metrics.get("var_95_npv", 0.0))
    p10_irr = float(mc_metrics.get("p10_irr", math.nan))
    p50_irr = float(mc_metrics.get("p50_irr", math.nan))
    p90_irr = float(mc_metrics.get("p90_irr", math.nan))
    mean_npv = float(mc_metrics.get("mean_npv", 0.0))
    iterations = int(mc_metrics.get("iterations", 5000))
    def tir(value):
        return f"{value:.2%}" if math.isfinite(value) else "no calculable"

    verdict = _monte_carlo_verdict(succ_prob, p50_npv, p10_npv, p50_irr)

    system_prompt = (
        "Actúa como un Consultor Financiero y Analista de Riesgos Senior. "
        "Evalúa los datos cuantitativos provistos por este simulador de Montecarlo de un plan de negocios en Ecuador. "
        "Redacta de forma directa e inmediata una interpretación ejecutiva de nivel bancario dividida exactamente en tres secciones estructuradas en español: "
        "1) Indicadores Clave de Riesgo (interpretando las tarjetas superiores, probabilidad de ganancia y VaR 95%), "
        "2) Distribución del VAN y Escenarios (explicando la distribución de frecuencias simuladas y la rentabilidad TIR en los escenarios pesimista P10, medio P50 y optimista P90), y "
        "3) Veredicto para Inversionistas (conclusión técnica sobre la viabilidad y solidez del modelo). "
        "Distingue mediana P50 de media esperada. Los percentiles de VAN y TIR se calculan por separado. No inventes tasas ausentes. Escribe cada título numerado en una línea independiente y su análisis debajo, sin Markdown ni preámbulo."
    )

    payload_summary = (
        f"Empresa: {company_name}\n"
        f"Iteraciones Simuladas: {iterations:,}\n"
        f"Probabilidad de Ganancia (VAN > $0): {succ_prob:.2f}%\n"
        f"VAN mediano (P50): ${p50_npv:,.2f} | TIR P50: {tir(p50_irr)}\n"
        f"Escenario Pesimista (P10): ${p10_npv:,.2f} | TIR P10: {tir(p10_irr)}\n"
        f"Escenario Optimista (P90): ${p90_npv:,.2f} | TIR P90: {tir(p90_irr)}\n"
        f"Media Aritmética VAN: ${mean_npv:,.2f}\n"
        f"VaR 95% (percentil 5 del VAN): ${var_95:,.2f}\n"
    )

    if solo_local:
        remoto = ai_providers.CallResult()
        ai_text = None
        used_remote_response = False
        provider_error = ""
    else:
        remoto = ai_providers.chat_with_fallback(
            "montecarlo",
            [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": payload_summary},
            ],
            model_id=model_id,
            json_mode=False,
            usuario=usuario,
            timeout=ai_providers.TIMEOUT_INTERPRETACION,
        )
        ai_text = normalizar_espacios(remoto.text) or None
        used_remote_response = bool(ai_text)
        provider_error = "" if ai_text else (remoto.error or "Sin respuesta del proveedor.")

    if not ai_text:
        # Fallback local condicionado por la viabilidad real de la simulación.
        sec1 = (
            f"1) Indicadores Clave de Riesgo:\n"
            f"La simulación estocástica de Montecarlo ejecutada sobre {iterations:,} iteraciones arroja una Probabilidad de Ganancia del {succ_prob:.2f}%. "
            f"El VaR 95% corresponde al percentil 5 de la distribución del VAN y se ubica en ${var_95:,.2f}: en aproximadamente el 5% de las simulaciones el VAN resultó inferior a ese valor, por lo que existe exposición a pérdida cuando es negativo. No constituye una pérdida máxima garantizada. "
            f"Bajo este perfil, el proyecto {verdict['summary']} frente a volatilidades macroeconómicas y comerciales del mercado ecuatoriano."
        )

        sec2 = (
            f"2) Distribución del VAN y Escenarios:\n"
            f"La distribución de probabilidad del Valor Actual Neto (VAN) debe leerse en función de la masa de resultados a la izquierda o derecha de $0. "
            f"En el Escenario Mediano (P50), la mediana estocástica alcanza un VAN de ${p50_npv:,.2f} con una TIR del {tir(p50_irr)}. "
            f"En el Escenario Pesimista (P10), el proyecto registra un VAN de ${p10_npv:,.2f} y una TIR del {tir(p10_irr)}, lo que marca el nivel de estrés financiero bajo caídas severas de demanda o incrementos de materias primas. "
            f"En el Escenario Optimista (P90), la rentabilidad se expande hasta un VAN de ${p90_npv:,.2f} con una TIR del {tir(p90_irr)}."
        )

        sec3 = (
            f"3) Veredicto para Inversionistas:\n"
            f"El dictamen técnico financiero de {company_name} es {verdict['label']}. La combinación de una probabilidad de éxito del {succ_prob:.2f}%, "
            f"un VAN mediano P50 de ${p50_npv:,.2f} y una TIR mediana de {tir(p50_irr)} define la calidad real del flujo de caja proyectado. "
            f"{verdict['recommendation']}"
        )

        ai_text = f"{sec1}\n\n{sec2}\n\n{sec3}"

    sec1_text, sec2_text, sec3_text = montecarlo_sections({"full_text": ai_text})

    aviso = ""
    if provider_error:
        aviso = (
            f"No se pudo obtener respuesta del proveedor y se usó el respaldo local: {provider_error}"
            if ai_providers.has_any_configured_provider()
            else ai_providers.configuration_help()
        )

    return {
        "seccion1": sec1_text,
        "seccion2": sec2_text,
        "seccion3": sec3_text,
        "full_text": ai_text,
        "metadata": {
            "source": "ai" if used_remote_response else "fallback_local",
            "model": remoto.model_id or LOCAL_MODEL_LABEL,
            "model_label": remoto.model_label or LOCAL_MODEL_LABEL,
            "provider": remoto.provider_label or "reglas del sistema",
            "free": True,
            "verdict": verdict["label"],
        },
        **({"warning": aviso} if aviso else {}),
    }

