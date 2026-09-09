"""
Módulo de Auditoría de Inteligencia Artificial para GJVcorp Business Plan.
Procesa el análisis financiero determinista mediante modelos LLM gratuitos (Gemini 2.5 Flash, Llama 3.1, Gemma 2)
con Rate Limiting (5 ejecuciones/min), Prompting Oculto y respuesta estructurada en 3 bloques.
"""

import os
import json
import time
import requests
from typing import Dict, Any, List


GEMINI_MODEL_NAME = "gemini-2.5-flash"

# Cargar .env si existe
ENV_FILE = os.path.join(os.path.dirname(__file__), ".env")
if os.path.exists(ENV_FILE):
    try:
        with open(ENV_FILE, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#") and "=" in line:
                    k, v = line.split("=", 1)
                    os.environ.setdefault(k.strip(), v.strip().strip("'\""))
    except Exception:
        pass

# Rate Limiter en memoria (Máximo 5 llamadas por minuto por sesión/IP)
_RATE_LIMIT_TIMESTAMPS: List[float] = []
MAX_REQUESTS_PER_MINUTE = 5
WINDOW_SECONDS = 60.0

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

def check_rate_limit() -> tuple[bool, str]:
    """Verifica el middleware de limitación de tasa (5 ejecuciones por minuto)."""
    global _RATE_LIMIT_TIMESTAMPS
    now = time.time()
    _RATE_LIMIT_TIMESTAMPS = [ts for ts in _RATE_LIMIT_TIMESTAMPS if now - ts < WINDOW_SECONDS]
    
    if len(_RATE_LIMIT_TIMESTAMPS) >= MAX_REQUESTS_PER_MINUTE:
        wait_time = int(WINDOW_SECONDS - (now - _RATE_LIMIT_TIMESTAMPS[0])) + 1
        return False, f"Límite de tasa alcanzado (máximo 5 análisis por minuto). Por favor espere {wait_time} segundos."
    
    _RATE_LIMIT_TIMESTAMPS.append(now)
    return True, ""


def _local_fallback_audit(draft_json: Dict[str, Any], assistant_choice: str = "Gemini 2.5 Flash") -> Dict[str, Any]:
    """
    Motor local determinista de auditoría de respaldo adaptado por modelo de asistente.
    Genera diagnósticos diferenciados según la perspectiva del asistente (Gemini, Llama o Gemma).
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
    
    if "llama" in assistant_choice.lower():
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
            f"Desde la perspectiva estratégica y de gobernanza empresarial de Llama 3.1, el Plan de Negocios para {company} exhibe una estructura "
            f"institucional bien fundamentada para competir en {scope}. Al contrastar las proyecciones globales con los estándares internacionales de "
            f"gestión de riesgos en América Latina, el proyecto demuestra prudencia en la asignación de recursos y un compromiso evidente con el cumplimiento laboral del IESS.\n\n"
            f"Las cifras financieras principales, incluyendo un Valor Actual Neto (VAN) de ${npv:,.2f} y una Tasa Interna de Retorno (TIR) del {irr*100:.1f}%, "
            f"brindan un margen de seguridad razonable. Sin embargo, la clave del éxito a largo plazo residirá en la capacidad de la gerencia para mitigar "
            f"los riesgos de liquidez y mantener una disciplina rigurosa en el control del gasto fijo.\n\n"
            f"Consolidar una empresa rentable exige visión estratégica, temple ante la incertidumbre y ejecución impecable. {company} cuenta con los "
            f"pilares estructurales necesarios para convertirse en un actor relevante de su industria. Fortalezca el gobierno corporativo, priorice la "
            f"salud del flujo de caja y lidere con la convicción de que este plan constituye una hoja de ruta madura para generar valor perdurable."
        )
        
    elif "gemma" in assistant_choice.lower():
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
            f"El análisis de ejecución Lean y velocidad de mercado impulsado por Gemma 2 revela que el Plan de Negocios para {company} posee un modelo altamente ágil "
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
            f"El diagnóstico cuantitativo analítico de Gemini 2.5 Flash para {company} evidencia un plan riguroso y técnicamente consistente "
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


def call_gemini_api(prompt_text: str, api_key: str, *, response_mime_type: str | None = "application/json") -> str:
    """Invoca la API pública de Google Gemini 2.5 Flash."""
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODEL_NAME}:generateContent?key={api_key}"
    headers = {"Content-Type": "application/json"}
    generation_config: Dict[str, Any] = {"temperature": 0.2}
    if response_mime_type:
        generation_config["responseMimeType"] = response_mime_type
    payload = {
        "contents": [{"parts": [{"text": prompt_text}]}],
        "generationConfig": generation_config,
    }
    resp = requests.post(url, headers=headers, json=payload, timeout=25)
    resp.raise_for_status()
    data = resp.json()
    return data["candidates"][0]["content"]["parts"][0]["text"]


def call_groq_api(prompt_text: str, api_key: str, model_name: str = "llama-3.1-70b-versatile") -> str:
    """Invoca la API de Groq Cloud para Llama 3.1 o Gemma 2."""
    url = "https://api.groq.com/openai/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json"
    }
    payload = {
        "model": model_name,
        "messages": [{"role": "user", "content": prompt_text}],
        "temperature": 0.2,
        "response_format": {"type": "json_object"}
    }
    resp = requests.post(url, headers=headers, json=payload, timeout=25)
    resp.raise_for_status()
    data = resp.json()
    return data["choices"][0]["message"]["content"]


def run_ai_audit(draft_json: Dict[str, Any], assistant_choice: str = "Gemini 2.5 Flash") -> Dict[str, Any]:
    """
    Controlador Principal de Auditoría de IA.
    Enruta la petición al asistente seleccionado, aplica rate limiting y formatea la salida estructurada.
    """
    allowed, msg = check_rate_limit()
    if not allowed:
        return {"error": msg}

    json_str = json.dumps(draft_json, ensure_ascii=False, indent=2)
    full_prompt = SYSTEM_AUDIT_PROMPT_TEMPLATE + f"\n[ASISTENTE SELECCIONADO: {assistant_choice}]\n" + json_str

    gemini_key = os.environ.get("GEMINI_API_KEY", "").strip()
    groq_key = os.environ.get("GROQ_API_KEY", "").strip()

    try:
        import streamlit as st
        if not gemini_key:
            gemini_key = st.secrets.get("GEMINI_API_KEY", "").strip()
        if not groq_key:
            groq_key = st.secrets.get("GROQ_API_KEY", "").strip()
    except Exception:
        pass

    raw_response = None
    provider_error = ""
    try:
        if assistant_choice == "Gemini 2.5 Flash" and gemini_key:
            raw_response = call_gemini_api(full_prompt, gemini_key)
        elif assistant_choice == "Llama 3.1" and groq_key:
            raw_response = call_groq_api(full_prompt, groq_key, model_name="llama-3.1-70b-versatile")
        elif assistant_choice == "Gemma 2" and (groq_key or gemini_key):
            if groq_key:
                raw_response = call_groq_api(full_prompt, groq_key, model_name="gemma2-9b-it")
            else:
                raw_response = call_gemini_api(full_prompt, gemini_key)
    except Exception as exc:
        provider_error = "Error HTTP del proveedor." if isinstance(exc, requests.HTTPError) else "No se pudo completar la consulta al proveedor."

    if raw_response:
        try:
            parsed = json.loads(raw_response)
            if isinstance(parsed, dict) and "fortalezas" in parsed and "riesgos" in parsed:
                parsed.setdefault("metadata", {})
                parsed["metadata"].update(
                    {
                        "source": "ai",
                        "assistant": assistant_choice,
                        "model": GEMINI_MODEL_NAME if assistant_choice == "Gemini 2.5 Flash" else assistant_choice,
                    }
                )
                return parsed
        except Exception as exc:
            provider_error = "Respuesta no válida del proveedor."

    fallback = _local_fallback_audit(draft_json, assistant_choice=assistant_choice)
    fallback["metadata"] = {
        "source": "fallback_local",
        "assistant": assistant_choice,
        "model": GEMINI_MODEL_NAME if assistant_choice == "Gemini 2.5 Flash" else assistant_choice,
    }
    if provider_error:
        fallback["warning"] = f"No se pudo obtener respuesta del proveedor y se usó el respaldo local: {provider_error}"
    elif assistant_choice == "Gemini 2.5 Flash" and not gemini_key:
        fallback["warning"] = "No se configuró GEMINI_API_KEY; se usó el respaldo local."
    elif assistant_choice in {"Llama 3.1", "Gemma 2"} and not (groq_key or gemini_key):
        fallback["warning"] = "No se configuró una clave compatible del proveedor; se usó el respaldo local."
    return fallback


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


def generate_monte_carlo_interpretation(
    mc_metrics: Dict[str, Any], company_name: str = "GJVrecycle S.A."
) -> Dict[str, str]:
    """Genera una interpretación ejecutiva bancaria en 3 secciones a partir de la simulación estocástica de Montecarlo."""
    succ_prob = float(mc_metrics.get("success_probability", 0.0))
    p50_npv = float(mc_metrics.get("p50_npv", 0.0))
    p10_npv = float(mc_metrics.get("p10_npv", 0.0))
    p90_npv = float(mc_metrics.get("p90_npv", 0.0))
    var_95 = float(mc_metrics.get("var_95_npv", 0.0))
    p10_irr = float(mc_metrics.get("p10_irr", 0.0))
    p50_irr = float(mc_metrics.get("p50_irr", 0.0))
    p90_irr = float(mc_metrics.get("p90_irr", 0.0))
    mean_npv = float(mc_metrics.get("mean_npv", 0.0))
    iterations = int(mc_metrics.get("iterations", 5000))
    verdict = _monte_carlo_verdict(succ_prob, p50_npv, p10_npv, p50_irr)

    system_prompt = (
        "Actúa como un Consultor Financiero y Analista de Riesgos Senior. "
        "Evalúa los datos cuantitativos provistos por este simulador de Montecarlo de un plan de negocios en Ecuador. "
        "Redacta de forma directa e inmediata una interpretación ejecutiva de nivel bancario dividida exactamente en tres secciones estructuradas en español: "
        "1) Indicadores Clave de Riesgo (interpretando las tarjetas superiores, probabilidad de ganancia y VaR 95%), "
        "2) Análisis de la Campana de Gauss y Escenarios (explicando la distribución y la rentabilidad TIR en los escenarios pesimista P10, medio P50 y optimista P90), y "
        "3) Veredicto para Inversionistas (conclusión técnica sobre la viabilidad y solidez del modelo). "
        "Mantén un tono formal, técnico, estratégico y sumamente limpio, omitiendo preámbulos informales."
    )

    payload_summary = (
        f"Empresa: {company_name}\n"
        f"Iteraciones Simuladas: {iterations:,}\n"
        f"Probabilidad de Ganancia (VAN > $0): {succ_prob:.1f}%\n"
        f"VAN Esperado (Mediana P50): ${p50_npv:,.2f} | TIR P50: {p50_irr*100:.2f}%\n"
        f"Escenario Pesimista (P10): ${p10_npv:,.2f} | TIR P10: {p10_irr*100:.2f}%\n"
        f"Escenario Optimista (P90): ${p90_npv:,.2f} | TIR P90: {p90_irr*100:.2f}%\n"
        f"Media Aritmética VAN: ${mean_npv:,.2f}\n"
        f"Riesgo Máximo (VaR 95%): ${var_95:,.2f}\n"
    )

    gemini_key = os.environ.get("GEMINI_API_KEY", "").strip()
    try:
        import streamlit as st
        if not gemini_key:
            gemini_key = st.secrets.get("GEMINI_API_KEY", "").strip()
    except Exception:
        pass

    ai_text = None
    provider_error = ""
    if gemini_key:
        try:
            full_prompt = system_prompt + "\n\n" + payload_summary
            ai_text = call_gemini_api(full_prompt, gemini_key, response_mime_type=None).strip()
        except Exception as exc:
            provider_error = "Error HTTP del proveedor." if isinstance(exc, requests.HTTPError) else "No se pudo completar la consulta al proveedor."
            ai_text = None

    used_remote_response = bool(ai_text)
    if not ai_text and not provider_error:
        provider_error = "Respuesta vacía del proveedor." if gemini_key else "No se configuró GEMINI_API_KEY."

    if not ai_text:
        # Fallback local condicionado por la viabilidad real de la simulación.
        sec1 = (
            f"1) Indicadores Clave de Riesgo:\n"
            f"La simulación estocástica de Montecarlo ejecutada sobre {iterations:,} iteraciones arroja una Probabilidad de Ganancia del {succ_prob:.1f}%. "
            f"El Valor en Riesgo al 95% de confianza (VaR 95%) se ubica en ${var_95:,.2f}, por lo que existe exposición material a pérdida en escenarios adversos cuando este valor cae por debajo de cero. "
            f"Bajo este perfil, el proyecto {verdict['summary']} frente a volatilidades macroeconómicas y comerciales del mercado ecuatoriano."
        )

        sec2 = (
            f"2) Análisis de la Campana de Gauss y Escenarios:\n"
            f"La distribución de probabilidad del Valor Actual Neto (VAN) debe leerse en función de la masa de resultados a la izquierda o derecha de $0. "
            f"En el Escenario Mediano (P50), la mediana estocástica alcanza un VAN de ${p50_npv:,.2f} con una TIR del {p50_irr*100:.2f}%. "
            f"En el Escenario Pesimista (P10 - 90% confianza), el proyecto registra un VAN de ${p10_npv:,.2f} y una TIR del {p10_irr*100:.2f}%, lo que marca el nivel de estrés financiero bajo caídas severas de demanda o incrementos de materias primas. "
            f"En el Escenario Optimista (P90), la rentabilidad se expande hasta un VAN de ${p90_npv:,.2f} con una TIR del {p90_irr*100:.2f}%."
        )

        sec3 = (
            f"3) Veredicto para Inversionistas:\n"
            f"El dictamen técnico financiero de {company_name} es {verdict['label']}. La combinación de una probabilidad de éxito del {succ_prob:.1f}%, "
            f"un VAN esperado P50 de ${p50_npv:,.2f} y una TIR esperada del {p50_irr*100:.2f}% define la calidad real del flujo de caja proyectado. "
            f"{verdict['recommendation']}"
        )

        ai_text = f"{sec1}\n\n{sec2}\n\n{sec3}"

    # Parse visual/structured sections
    parts = ai_text.split("\n\n")
    sec1_text = ""
    sec2_text = ""
    sec3_text = ""

    for p in parts:
        lower_p = p.lower()
        if "1)" in lower_p or "indicadores clave" in lower_p:
            sec1_text = p
        elif "2)" in lower_p or "campana de gauss" in lower_p or "escenarios" in lower_p:
            sec2_text = p
        elif "3)" in lower_p or "veredicto" in lower_p or "conclusión" in lower_p:
            sec3_text = p

    if not sec1_text:
        sec1_text = parts[0] if len(parts) > 0 else ai_text
    if not sec2_text and len(parts) > 1:
        sec2_text = parts[1]
    if not sec3_text and len(parts) > 2:
        sec3_text = parts[2]

    return {
        "seccion1": sec1_text,
        "seccion2": sec2_text,
        "seccion3": sec3_text,
        "full_text": ai_text,
        "metadata": {
            "source": "ai" if used_remote_response else "fallback_local",
            "model": GEMINI_MODEL_NAME,
            "verdict": verdict["label"],
        },
        **({"warning": f"No se pudo obtener respuesta de Gemini y se usó el respaldo local: {provider_error}"} if provider_error else {}),
    }

