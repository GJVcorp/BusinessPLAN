from __future__ import annotations

from html import escape as escape_html
import base64
import hashlib
import inspect
import json
import time
import uuid
import os
from datetime import datetime
from pathlib import Path
from typing import Any, cast

import numpy as np
import pandas as pd
import plan_text
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from streamlit.errors import StreamlitAPIException

import ai_auditor
import exporters
import gjv_finance as finance
from ui_helpers import (
    auditoria_bloqueada,
    build_monte_carlo_histogram,
    clic_repetido as _clic_repetido,
    build_monte_carlo_signature,
    descripcion_origen,
    invalidate_monte_carlo_cache,
    money,
    percentage,
    style_df,
)
import ai_providers
from niif_mapping import build_projection as build_niif_projection
from version import APP_NAME, APP_VERSION_LABEL

def _compatible_engine(module):
    result_type = getattr(module, "MonteCarloResult", None)
    return (hasattr(result_type, "valid_irr_count")
            and callable(getattr(result_type, "irr_stat", None))
            and callable(getattr(module, "_simulation_flows", None)))


@st.cache_resource(show_spinner=False)
def _deployed_engine(path: str, digest: str):
    """Carga aislada cuando un proceso de Streamlit conserva el motor anterior."""
    import importlib.util
    import sys

    name = "_gjv_engine_" + digest
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise ImportError("No se encontró el motor financiero publicado.")
    module = importlib.util.module_from_spec(spec)
    # Las dataclasses consultan el registro de módulos durante su definición.
    sys.modules[name] = module
    try:
        spec.loader.exec_module(module)
        if not _compatible_engine(module):
            raise ImportError("Motor financiero incompatible con Montecarlo.")
    except Exception:
        sys.modules.pop(name, None)
        raise
    return module


if not _compatible_engine(finance):
    _engine_path = Path(__file__).resolve().with_name("gjv_finance.py")
    try:
        finance = _deployed_engine(str(_engine_path), hashlib.sha256(_engine_path.read_bytes()).hexdigest())
    except (ImportError, OSError, SyntaxError):
        st.error("El motor publicado no es compatible. Verifique gjv_finance.py en la rama desplegada y reinicie la aplicación.")
        st.stop()


def _reports_compatible(auditor, reports):
    return (callable(getattr(auditor, "montecarlo_sections", None))
            and getattr(reports, "REPORT_API", None) == 3
            and getattr(reports, "ai_auditor", None) is auditor)


@st.cache_resource(show_spinner=False)
def _report_modules(folder: str, digest: str):
    """Carga el par de informes aislado sin cambiar módulos de otras sesiones."""
    import importlib.util

    def load(name):
        path = Path(folder) / (name + ".py")
        spec = importlib.util.spec_from_file_location("_gjv_" + name + "_" + digest, path)
        if spec is None or spec.loader is None:
            raise ImportError(name)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module

    auditor = load("ai_auditor")
    reports = load("exporters")
    reports.ai_auditor = auditor
    if not _reports_compatible(auditor, reports):
        raise ImportError("Módulos de informes incompatibles")
    return auditor, reports


if not _reports_compatible(ai_auditor, exporters):
    _folder = Path(__file__).resolve().parent
    try:
        _digest = hashlib.sha256()
        for _file in ("ai_auditor.py", "exporters.py"):
            _digest.update((_folder / _file).read_bytes())
        ai_auditor, exporters = _report_modules(str(_folder), _digest.hexdigest())
    except (ImportError, OSError, SyntaxError):
        st.error("Publicación incompleta. Verifique ai_auditor.py y exporters.py de la misma versión de BusinessPLAN.")
        st.stop()


BusinessInputs = finance.BusinessInputs
ExpenseItem = finance.ExpenseItem
InvestmentItem = finance.InvestmentItem
ProductLine = finance.ProductLine
TeamRole = finance.TeamRole
calculate_all_scenarios = finance.calculate_all_scenarios
validate_inputs = finance.validate_inputs


SECTION_TITLES = [
    "Resumen Ejecutivo",
    "Descripción de la Empresa y Equipo Operativo",
    "Análisis de Mercado y Competencia",
    "Productos o Servicios",
    "Estrategia de Marketing y Ventas",
    "Plan de Operaciones y Logística",
    "Proyecciones Financieras",
]

ONEPAGER_THEME_OPTIONS = [
    "Reciclaje Industrial",
    "Combustible Ecológico",
    "Manufactura Ejecutiva",
    "Agroindustria Escalable",
    "Pequeña Industria",
    "Servicios Profesionales",
    "Comercial y Distribución",
    "Construcción e Infraestructura",
    "Transporte y Logística",
    "Tecnología y Software",
    "Salud y Bienestar",
    "Educación y Capacitación",
    "Alimentos y Bebidas",
    "Proyecto General",
]

ONEPAGER_PRESETS = {
    "Reciclaje Industrial": {
        "headline": "MONETIZACIÓN Y VALORIZACIÓN DE PASIVOS AMBIENTALES",
        "subheadline": "Transformación industrial de alto margen: Retorno acelerado, demanda B2B cautiva y ventaja competitiva sostenida.",
        "slogan": "Convertimos pasivos industriales en activos financieros sostenibles con EBITDA de alto impacto.",
        "quote": "La rentabilidad industrial superior nace al capturar residuos como insumo a costo optimizado para atender mercados cautivos.",
        "value_title": "TESIS DE VALOR & DIFERENCIACIÓN",
        "opportunity_title": "RETORNO DE CAPITAL & CAPEX",
        "market_title": "MERCADO OBJETIVO & DEMANDA B2B",
        "pricing_title": "ESTRATEGIA GO-TO-MARKET & RENTABILIDAD",
    },
    "Combustible Ecológico": {
        "headline": "TRANSICIÓN ENERGÉTICA & VALORIZACIÓN INDUSTRIAL",
        "subheadline": "Modelo de producción continua de bioenergía y subproductos con margen operativo blindado.",
        "slogan": "Independencia energética sustentada en valorización de residuos y demanda industrial garantizada.",
        "quote": "El futuro de la energía industrial pertenece a proyectos con costo de suministro optimizado y clientes ancla.",
        "value_title": "SOLUCIÓN ENERGÉTICA DISRUPTIVA",
        "opportunity_title": "CAPEX, TIR & ESTRUCTURA FINANCIERA",
        "market_title": "MERCADO ENERGÉTICO ANCLA",
        "pricing_title": "MECANISMO DE PRECIOS & MONETIZACIÓN",
    },
    "Manufactura Ejecutiva": {
        "headline": "MANUFACTURA INDUSTRIAL DE ALTA EFICIENCIA",
        "subheadline": "Capacidad instalada optimizada, disciplina en costos unitarios y escalamiento comercial acelerado.",
        "slogan": "Excelencia productiva impulsada por tecnología, control de margen y fosa competitiva.",
        "quote": "La ventaja industrial sostenible surge de alinear capacidad de planta con absorción comercial inmediata.",
        "value_title": "ARQUITECTURA DE PRODUCCIÓN",
        "opportunity_title": "EFICIENCIA DE CAPITAL & TIR",
        "market_title": "DIVERSIFICACIÓN COMERCIAL B2B",
        "pricing_title": "ESTRATEGIA DE MARGEN UNITARIO",
    },
    "Agroindustria Escalable": {
        "headline": "AGROINDUSTRIA DE EXPORTACIÓN Y VALOR AGREGADO",
        "subheadline": "Industrialización del origen, trazabilidad total y captura de mercados de alto margen.",
        "slogan": "Transformación agroindustrial con estándares internacionales y rentabilidad por hectárea/tonelada.",
        "quote": "El potencial agroindustrial se maximiza convirtiendo materia prima primaria en productos procesados de valor.",
        "value_title": "PROPUESTA DE VALOR AGREGADO",
        "opportunity_title": "DESPLIEGUE DE CAPITAL & RETORNO",
        "market_title": "MERCADOS RECURRENTES & CONVENIOS",
        "pricing_title": "OPTIMIZACIÓN DE MARGEN OPERATIVO",
    },
    "Pequeña Industria": {
        "headline": "PRODUCCIÓN ESPECIALIZADA DE ALTO RENDIMIENTO",
        "subheadline": "Operación ágil de respuesta rápida, costos fijos estructurados y captura de nichos rentables.",
        "slogan": "Flexibilidad operativa, máxima rotación de inventarios y retornos superiores sobre activos.",
        "quote": "La pequeña industria compite y vence mediante velocidad de ejecución, calidad constante y disciplina de caja.",
        "value_title": "VENTAJA PRODUCTIVA Y FLEXIBILIDAD",
        "opportunity_title": "OPORTUNIDAD Y EFICIENCIA EN CAJA",
        "market_title": "NICHO DE MERCADO & CLIENTES CLAVE",
        "pricing_title": "ESTRATEGIA DE PRECIOS & MARGEN",
    },
    "Servicios Profesionales": {
        "headline": "SERVICIOS ESTRATÉGICOS & CONSULTORÍA DE ALTO IMPACTO",
        "subheadline": "Modelo de ingresos recurrentes B2B, escalabilidad basada en metodologías propietarias.",
        "slogan": "Soluciones ejecutivas de alto valor que transforman la eficiencia del cliente y aseguran permanencia.",
        "quote": "El crecimiento en servicios profesionales proviene de institucionalizar la metodología y aumentar el valor por cliente.",
        "value_title": "METODOLOGÍA PROPIETARIA & VALOR B2B",
        "opportunity_title": "RECURRENCIA & ESCALABILIDAD",
        "market_title": "SEGMENTO CORPORATIVO ANCLA",
        "pricing_title": "MODELO DE RETAINERS & RENTABILIDAD",
    },
    "Comercial y Distribución": {
        "headline": "RED DE DISTRIBUCIÓN Y LOGÍSTICA COMERCIAL B2B",
        "subheadline": "Dominio de canales, alta rotación de capital de trabajo y relaciones exclusivas de suministro.",
        "slogan": "Cobertura regional, velocidad en cartera y margen financiero consolidado.",
        "quote": "La distribución rentable no es vender más, es acelerar la rotación del capital con riesgo controlado.",
        "value_title": "VENTAJA EN RED Y COBERTURA",
        "opportunity_title": "OPTIMIZACIÓN DE WORKING CAPITAL",
        "market_title": "CANALES DE ALTA ROTACIÓN",
        "pricing_title": "ESQUEMA DE MARGEN & CRÉDITO",
    },
    "Construcción e Infraestructura": {
        "headline": "DESARROLLO DE INFRAESTRUCTURA & EJECUCIÓN DE OBRAS",
        "subheadline": "Gestión de contratos de alto valor, control presupuestario estricto y rentabilidad por hito.",
        "slogan": "Capacidad técnica, disciplina financiera en obra y adjudicación estratégica de proyectos.",
        "quote": "En construcción, el beneficio real se asegura desde la licitación y la gestión rigurosa del flujo de caja.",
        "value_title": "CAPACIDAD TÉCNICA Y DE EJECUCIÓN",
        "opportunity_title": "ESTRUCTURA DE FINANCIACIÓN & MARGEN",
        "market_title": "CARTERA DE PROYECTOS & LICITACIONES",
        "pricing_title": "CONTROL DE COSTOS & FLUJO DE OBRA",
    },
    "Transporte y Logística": {
        "headline": "LOGÍSTICA INTEGRAL & OPERACIÓN DE FLOTA ESCALABLE",
        "subheadline": "Optimización de rutas, máxima utilización de activos y contratos a largo plazo.",
        "slogan": "Conectividad estratégica, trazabilidad en tiempo real y costos por kilómetro minimizados.",
        "quote": "La logística rentable maximiza el factor de carga útil y reduce al mínimo el tiempo muerto del activo.",
        "value_title": "EFICIENCIA OPERATIVA & TRAZABILIDAD",
        "opportunity_title": "CAPEX EN FLOTA & AMORTIZACIÓN",
        "market_title": "CONTRATOS DE TRANSPORTE ANCLA",
        "pricing_title": "MARGEN POR RUTA & KILÓMETRO",
    },
    "Tecnología y Software": {
        "headline": "PLATAFORMA TECNOLÓGICA DE INGRESOS ESCALABLES",
        "subheadline": "Solución digital propietaria con economía unitaria sólida (LTV/CAC) y alto valor retenido.",
        "slogan": "Escalamiento exponencial sin fricción operativa y recurrencia de ingresos SaaS/B2B.",
        "quote": "La tecnología transforma mercados cuando resuelve dolor operativo con bajos costos marginales de distribución.",
        "value_title": "VENTAJA TECNOLÓGICA PROPIETARIA",
        "opportunity_title": "ESCALAMIENTO & ECONOMÍA UNITARIA",
        "market_title": "MERCADO ATRIBUIBLE & ATTRITION",
        "pricing_title": "MODELO DE MONETIZACIÓN RECURRENTE",
    },
    "Salud y Bienestar": {
        "headline": "SERVICIOS DE SALUD ESPECIALIZADA & MODELO PREVENTIVO",
        "subheadline": "Atención de alta complejidad, infraestructura acreditada y modelo de retención médica/paciente.",
        "slogan": "Excelencia clínica, estándares internacionales de calidad y sostenibilidad financiera.",
        "quote": "En el sector salud, la rentabilidad de largo plazo es consecuencia directa de la confianza y la precisión operativa.",
        "value_title": "PROPUESTA CLÍNICA DE ALTO VALOR",
        "opportunity_title": "INVERSIÓN EN EQUIPAMIENTO & TIR",
        "market_title": "DEMANDA PACIENTES & CONVENIOS INSTITUCIONALES",
        "pricing_title": "TARIFARIO Y COBERTURA DE MARGEN",
    },
    "Educación y Capacitación": {
        "headline": "INSTITUCIÓN EDUCATIVA & FORMACIÓN EJECUTIVA CONTINUA",
        "subheadline": "Programas de alto valor percibido, empleabilidad directa y escalamiento híbrido/digital.",
        "slogan": "Formación de impacto, prestigio institucional y alta tasa de retención estudiantil.",
        "quote": "El modelo educativo rentable transforma el conocimiento aplicable en un activo recurrente de por vida.",
        "value_title": "ARQUITECTURA PEDAGÓGICA Y EMPLEABILIDAD",
        "opportunity_title": "ESCALA OPERATIVA & RETORNO DE INVERSIÓN",
        "market_title": "DEMANDA FORMATIVA CORPORATIVA Y PROFESIONAL",
        "pricing_title": "ESTRATEGIA DE MATRÍCULA Y RECURRENCIA",
    },
    "Alimentos y Bebidas": {
        "headline": "MARCA INDUSTRIAL DE ALIMENTOS & CADENA DE EXPANSIÓN",
        "subheadline": "Formatos de alto margen, recetas/procesos estandarizados y penetración en consumo masivo/HORECA.",
        "slogan": "Estandarización de calidad, rotación acelerada en anaquel y marca de preferencia.",
        "quote": "En alimentos, la rentabilidad exige dominio de la cadena de frío, control de merma y volumen comercial.",
        "value_title": "PROPUESTA GASTRONÓMICA E INDUSTRIAL",
        "opportunity_title": "CAPEX EN PLANTA Y EXPANSIÓN COMERCIAL",
        "market_title": "CANALES HORECA Y CONSUMO MASIVO",
        "pricing_title": "ROTACIÓN DE INVENTARIO Y MARGEN BRUTO",
    },
    "Proyecto General": {
        "headline": "TESIS DE NEGOCIO Y OPORTUNIDAD ESTRATÉGICA",
        "subheadline": "Plan integral de captura de mercado, estructuración operativa y retorno financiero acelerado.",
        "slogan": "Ejecución disciplinada, barreras de entrada defensibles y creación sostenida de valor para accionistas.",
        "quote": "Un proyecto extraordinario combina oportunidad clara de mercado, liderazgo de ejecución y métricas financieras imbatibles.",
        "value_title": "PROPUESTA DE VALOR Y DIFERENCIACIÓN",
        "opportunity_title": "TESIS DE INVERSIÓN Y RETORNO FINANCIERO",
        "market_title": "MERCADO OBJETIVO Y ESTRATEGIA GO-TO-MARKET",
        "pricing_title": "MODELO DE MONETIZACIÓN Y MARGEN OPERATIVO",
    },
}

EXAMPLE_FILE = Path(__file__).resolve().with_name("BusinessPlan_Ejemplo.json")


_license_view = st.query_params.get("licencia") == "uso"
st.set_page_config(
    page_title="Licencia de uso · dataPLAN" if _license_view else "GJVcorp Business Plan",
    page_icon="📘",
    layout="wide",
    initial_sidebar_state="collapsed" if _license_view else "expanded",
)

if _license_view:
    st.html("""
<style>
.bp-license {background:#fff;color:#203550;margin:0 auto 30px;max-width:830px;border-radius:15px;overflow:hidden;padding:0 clamp(18px,4vw,44px) 28px;font:16px/1.6 "Segoe UI",sans-serif;overflow-wrap:anywhere}
.bp-license .bp-license-top {background:linear-gradient(115deg,#0d4e91,#082947);color:white;padding:26px clamp(18px,4vw,44px);margin:0 calc(-1 * clamp(18px,4vw,44px)) 24px}
.bp-license .bp-license-top span {color:#ffca63;font-weight:700}
.bp-license h1 {font-size:clamp(22px,3vw,30px);line-height:1.2;color:white;padding:8px 0;margin:0}
.bp-license h2 {color:#0a508a;font-size:18px;margin:24px 0 6px;padding:0;break-after:avoid}
.bp-license a {color:#005ca8}
.bp-license p,.bp-license li {color:inherit;font:inherit;margin:6px 0 12px}
.bp-license .bp-license-top p {margin:2px 0 0}
@media print {
    .bp-license,.bp-license .bp-license-top {background:white;color:black;font-size:11pt}
    .bp-license h1,.bp-license .bp-license-top span {color:black}
    [data-testid="stHeader"],[data-testid="stToolbar"] {display:none}
}
</style>
<article class="bp-license" lang="es">
<div class="bp-license-top"><span>dataPLAN · GJVcorp</span>
<h1>Términos y Condiciones de Uso — Licencia Freeware Propietaria</h1>
<p><b>Última actualización:</b> Diciembre de 2026</p></div>
<p><b>Titular de los derechos:</b> <strong>GJVcorp</strong> (Creado y desarrollado por <strong>Gabriel Jiménez Villavicencio</strong>)</p>
<p><b>Plataforma oficial:</b> <a href="https://dataempresas.com/dataplan/" target="_blank" rel="noopener noreferrer">https://dataempresas.com/dataplan/</a></p>
<p>El acceso y uso de la herramienta <strong>dataPLAN</strong> (en adelante, "la Plataforma") y de sus archivos, plantillas y reportes asociados son de carácter gratuito (<strong>Freeware</strong>) bajo los siguientes términos obligatorios:</p>
<h2>1. Uso Permitido</h2>
<p>Se concede al usuario una licencia gratuita, no exclusiva e intransferible para utilizar la Plataforma con fines personales, académicos, de emprendimiento o para la elaboración de planes de negocios propios o de sus clientes finales.</p>
<h2>2. Atribución Obligatoria e Integridad de Marca</h2>
<p>Como condición esencial para el uso gratuito de la Plataforma, el usuario acepta mantener intactos los créditos de autoría, enlaces, logotipos y marcas de agua generados automáticamente por el sistema en todos los entregables (archivos PDF, hojas de cálculo Excel, reportes impresos o digitales). <strong>No está permitido eliminar, ocultar, recortar ni alterar</strong> la mención a <strong>dataPLAN</strong>, <strong>GJVcorp</strong> o la dirección oficial de la plataforma en los documentos resultantes.</p>
<h2>3. Prohibición de Reventa, Clonación e Ingeniería Inversa</h2>
<p>El carácter gratuito de la herramienta no cede derechos de propiedad intelectual ni el código fuente. Queda estrictamente prohibido:</p>
<ul>
<li>Cobrar a terceros por el acceso directo o indirecto a la Plataforma o a sus plantillas originales.</li>
<li>Copiar, clonar, redistribuir en otros sitios web o empaquetar esta herramienta dentro de otro software, curso pago o servicio comercial sin autorización previa y por escrito de <strong>GJVcorp</strong>.</li>
<li>Realizar ingeniería inversa o alterar la lógica, fórmulas bloqueadas o estructura interna del sistema.</li>
</ul>
<h2>4. Acceso Directo Oficial</h2>
<p>Para garantizar la integridad de los cálculos y versiones actualizadas, el acceso oficial a la herramienta se realiza exclusivamente a través de su portal web oficial.</p>
<h2>5. Exención de Responsabilidad</h2>
<p>Los cálculos, estructuras, proyecciones financieras e indicadores generados por <strong>dataPLAN</strong> tienen un carácter estrictamente referencial, educativo y de apoyo a la gestión. No constituyen asesoría financiera, tributaria, contable ni legal garantizada, ni aseguran la aprobación de créditos, inversiones o trámites ante terceros. <strong>GJVcorp</strong> y <strong>Gabriel Jiménez Villavicencio</strong> no se hacen responsables por decisiones comerciales o pérdidas derivadas del uso de los resultados sin la debida validación profesional.</p>
</article>
    """)
    st.stop()

CUSTOM_CSS = """
<style>
    :root {
        --gjv-blue: #0b4a87;
        --gjv-blue-bright: #1268c4;
        --gjv-navy: #092f5a;
        --gjv-gold: #ffbd24;
        --gjv-sky: #eaf3fc;
    }
    .block-container {
        max-width: 1500px;
        padding-top: 3rem;
        padding-bottom: 2.5rem;
    }
    .bp-banner-container {container-type:inline-size}
    .bp-banner {margin:auto;color:white;font:14px "Segoe UI",sans-serif;position:relative;overflow:hidden;border-radius:19px;background:radial-gradient(ellipse at top left,#135cac,transparent 78%),linear-gradient(120deg,#0b4380,#072547);border:1px solid #285c8f;padding:22px 28px}
    .bp-banner a {color:inherit;text-decoration:none}
    .bp-banner a:hover {text-decoration:underline}
    .bp-banner nav, .bp-banner .bp-links, .bp-banner .tags {display:flex;align-items:center;gap:10px;flex-wrap:wrap}
    .bp-banner nav {font-size:15px;font-weight:700}
    .bp-banner nav b {color:#ffb638}
    .bp-banner nav i {color:#85b5dc;font-style:normal;font-weight:400}
    .bp-banner small {font-size:10.5px;letter-spacing:1.25px;text-transform:uppercase;color:#c3e6ff}
    .bp-banner h1 {padding:0;color:white;font-size:36px;letter-spacing:-1.4px;margin:11px 0 4px;line-height:1.22}
    .bp-banner p {margin:0 0 17px;line-height:1.52;color:#e2efff;max-width:570px;font-size:15px}
    .bp-banner strong {color:#ffca63}
    .bp-banner .bp-links {justify-content:space-between;gap:9px}
    .bp-banner .bp-links a {color:#b7d4f3;font-size:11px}
    .bp-banner .tags {gap:6px}
    .bp-banner .tags span {font-weight:600;font-size:11.6px;border:1px solid #4982b766;background:#031e3a70;border-radius:7px;padding:5px 9px}
    .bp-banner .bp-actions {position:absolute;right:28px;top:63px;display:grid;gap:6px;text-align:center}
    .bp-banner .bp-license-link {color:#e3f1ff;font:500 12px/1.5 "Segoe UI",sans-serif;text-decoration:underline;text-underline-offset:3px}
    .bp-banner .bp-license-link:hover {color:#ffcf73}
    .bp-banner .cta {background:#ffae20;color:#081e35;padding:10px 15px;border-radius:8px;font-size:13px;font-weight:700}
    .bp-banner .cta:hover {background:#ffce6a;text-decoration:none}
    .bp-banner svg {position:absolute;right:0;top:0;pointer-events:none}
    .bp-banner nav, .bp-banner .bp-links, .bp-banner h1, .bp-banner p {position:relative}
    .bp-banner .cta {color:#081e35;text-decoration:none}
    .bp-banner a:focus-visible,.bp-studio summary:focus-visible {outline:2px solid #ffbf57;outline-offset:3px}
    @container (max-width:840px) {
        .bp-banner .bp-actions {position:relative;display:grid;max-width:100%;width:fit-content;top:auto;right:auto;margin-bottom:15px}
        .bp-banner {padding:19px}
        .bp-banner h1 {font-size:29px}
        .bp-banner small {width:100%}
        .bp-banner nav i:last-of-type {display:none}
    }
    .brand-card {
        min-height: 184px;
        border-radius: 1.15rem;
        padding: .85rem 1rem .8rem;
        background: linear-gradient(145deg, #ffffff, #edf4fb);
        border: 1px solid #cfdfef;
        box-shadow: 0 14px 32px rgba(7, 54, 101, .10);
        display: flex;
        flex-direction: column;
        justify-content: center;
        text-align: center;
        transition: transform .2s ease, box-shadow .2s ease, border-color .2s ease;
    }
    .brand-card:hover {
        transform: translateY(-3px);
        border-color: #67a6dc;
        box-shadow: 0 18px 34px rgba(7, 54, 101, .18);
    }
    .brand-card-link,
    .brand-card-link:hover {
        color: inherit !important;
        text-decoration: none !important;
    }
    .brand-card img {
        width: 100%;
        max-height: 112px;
        object-fit: contain;
    }
    .hero-bottom-space {
        height: 1.35rem;
    }
    div[data-testid="stMetric"] {
        background: linear-gradient(180deg, var(--secondary-background-color), rgba(234, 243, 252, .45));
        color: var(--text-color);
        border: 1px solid rgba(41, 100, 151, 0.24);
        border-top: 4px solid var(--gjv-blue-bright);
        border-radius: .9rem;
        padding: .9rem 1rem;
        box-shadow: 0 5px 15px rgba(8, 61, 108, .07);
    }
    div[data-testid="stMetric"] [data-testid="stMetricLabel"],
    div[data-testid="stMetric"] [data-testid="stMetricValue"] {
        color: var(--text-color) !important;
        opacity: 1 !important;
    }
    div[data-testid="stMetric"] [data-testid="stMetricLabel"] p {
        color: var(--text-color) !important;
    }
    div[data-testid="stTabs"] button {
        border-radius: .65rem .65rem 0 0;
        font-weight: 650;
    }
    button[kind="primary"], button[data-testid="baseButton-primary"] {
        background: linear-gradient(135deg, #1268C4, #0B4A87) !important;
        color: #ffffff !important;
        border: none !important;
        font-weight: 750 !important;
        border-radius: 0.65rem !important;
        box-shadow: 0 4px 14px rgba(18, 104, 196, 0.38) !important;
        transition: all 0.2s ease !important;
    }
    button[kind="primary"]:hover, button[data-testid="baseButton-primary"]:hover {
        background: linear-gradient(135deg, #1d77da, #11579c) !important;
        box-shadow: 0 6px 18px rgba(18, 104, 196, 0.5) !important;
        transform: translateY(-1px) !important;
    }
    div[data-testid="stSidebar"] {
        border-right: 1px solid rgba(11, 74, 135, .18);
    }
    div[data-testid="stSidebar"] h2 {
        color: var(--gjv-blue-bright);
    }
    div[data-testid="stSidebar"] details:first-of-type {
        border: 1.5px solid #4b5563 !important;
        border-radius: 0.85rem !important;
        overflow: hidden !important;
        background: #111827 !important;
        box-shadow: 0 10px 25px rgba(0, 0, 0, 0.45), 0 0 1px rgba(255, 255, 255, 0.1) !important;
        margin-bottom: 1.2rem !important;
    }
    div[data-testid="stSidebar"] details:first-of-type summary {
        background: #1f2937 !important;
        color: #f9fafb !important;
        font-weight: 800 !important;
        letter-spacing: 0.02em !important;
        border-bottom: 1px solid #374151 !important;
        padding: 0.65rem 0.85rem !important;
    }
    div[data-testid="stSidebar"] details:first-of-type summary:hover {
        background: #374151 !important;
    }
    div[data-testid="stSidebar"] details:first-of-type > div {
        background: #111827 !important;
        padding: 0.75rem !important;
    }
    .draft-intro {
        margin: .1rem 0 .65rem;
        color: #d1d5db !important;
        font-size: .81rem;
        line-height: 1.45;
    }
    .draft-section-label {
        margin: .85rem 0 .35rem;
        color: #9ca3af !important;
        font-size: .7rem;
        font-weight: 800;
        letter-spacing: .09em;
        text-transform: uppercase;
    }
    div[data-testid="stSidebar"] details:first-of-type div[data-testid="stFileUploaderDropzone"] {
        padding: .7rem;
        border: 1px dashed #4b5563 !important;
        border-radius: .7rem;
        background: #1f2937 !important;
        color: #f3f4f6 !important;
    }
    div[data-testid="stSidebar"] details:first-of-type button {
        min-height: 2.55rem;
        border-radius: .65rem;
        font-weight: 700;
    }
    div[data-testid="stSidebar"] details:first-of-type div[data-testid="stAlert"] {
        border-radius: .7rem;
        background: rgba(30, 41, 59, 0.9) !important;
        border-left: 4px solid #38bdf8 !important;
        color: #e2e8f0 !important;
        font-size: .78rem;
    }
    div[data-testid="stDownloadButton"] button {
        background: linear-gradient(135deg, var(--gjv-blue-bright), var(--gjv-blue));
        color: white;
        border: 0;
        font-weight: 700;
    }
    div[data-testid="stDownloadButton"] button:hover {
        color: white;
        box-shadow: 0 7px 18px rgba(11, 74, 135, .22);
    }
    hr { border-color: rgba(11, 74, 135, .16) !important; }
    .bp-studio {
        --ice:#38bdf8; --ink:#f1f7ff; --muted:#bdcfe6; --line:#304863;
        color:var(--ink); border:1px solid var(--line); border-radius:16px;
        background:radial-gradient(ellipse at 100% 0%,#104777,transparent 62%),#0f172a;
        padding:15px; font:500 13px/1.4 "Segoe UI",sans-serif; container-type:inline-size;
    }
    .bp-studio .bp-head,.bp-studio .bp-status,.bp-studio .bp-foot {
        display:flex; align-items:center; justify-content:space-between; gap:6px; flex-wrap:wrap;
    }
    .bp-studio .bp-maker {font-weight:750; letter-spacing:.055em; color:var(--ice)}
    .bp-studio .bp-release {font:12px Consolas,monospace; color:var(--ink); border:1px solid #50769a; border-radius:6px; padding:3px 7px}
    .bp-studio .bp-name {font-size:clamp(16px,9cqw,22px); font-weight:700; letter-spacing:-.035em; margin:8px 0 15px}
    .bp-studio .bp-status {padding-top:12px; border-top:1px solid var(--line); color:var(--muted); font-size:12px}
    .bp-studio .bp-signal {display:flex;align-items:center;gap:6px;color:#65e7be}
    .bp-studio .bp-signal.off {color:#ffcf71}
    .bp-studio .bp-signal::before {content:"";width:7px;height:7px;border-radius:50%;background:currentColor}
    .bp-studio .bp-counts {display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,82px),1fr));gap:14px;margin:10px 0 16px}
    .bp-studio .bp-metric {color:var(--muted);font-size:12px}
    .bp-studio .bp-value {font:600 24px/1.35 "Segoe UI",sans-serif;color:var(--ink);font-variant-numeric:tabular-nums}
    .bp-studio .bp-total {color:var(--muted);font-size:14px;font-weight:400}
    .bp-studio .bp-track {height:4px;background:var(--line);border-radius:4px;overflow:hidden;margin-top:7px}
    .bp-studio .bp-fill {height:100%;background:var(--ice)}
    .bp-studio .bp-metric:last-child .bp-fill {background:#65e7be}
    .bp-studio .bp-foot {border-top:1px solid var(--line);padding-top:12px;color:var(--muted);font-size:12px}
    .bp-studio .bp-foot img {width:100px;max-width:100%;background:white;padding:4px 8px;border-radius:7px;box-sizing:border-box}
    .bp-studio .bp-name{margin:5px 0 10px;font-size:19px}
    .bp-studio details{border-top:1px solid #304863;padding:9px 0}
    .bp-studio summary{display:flex;align-items:center;gap:8px;font:600 13px "Segoe UI";cursor:pointer;min-height:24px;color:#76d9ff;list-style:none}
    .bp-studio details+details summary{color:#75ebc9}
    .bp-studio summary:after{flex:none;content:"";margin-left:auto;width:6px;height:6px;border:solid #92aecd;border-width:0 1.5px 1.5px 0;transform:rotate(45deg)}
    .bp-studio details[open] summary:after{transform:rotate(225deg)}
    .bp-studio details div{margin:6px 0 1px;font:400 12.5px/1.42 "Segoe UI";color:#d3e1f2}
    .bp-studio .bp-counts{margin:6px 0 10px}
    .bp-studio .bp-track{margin-top:3px}
    .bp-studio .bp-status,.bp-studio .bp-foot{padding-top:9px}
    .bp-studio summary svg {flex:none}
    .bp-studio summary::-webkit-details-marker {display:none}
    @media (hover:hover) and (pointer:fine) {
        .bp-studio details:not([data-ready]):hover::details-content {content-visibility:visible}
    }
</style>
"""
st.markdown(CUSTOM_CSS, unsafe_allow_html=True)
BRAND_LOGO_DATA = base64.b64encode(
    (Path(__file__).parent / "assets" / "logo-rentabilidad-ecuador.png").read_bytes()
).decode("ascii")

hero_main, hero_brand = st.columns([3.5, 1.05], gap="medium")
with hero_main:
    _banner = """
<div class="bp-banner-container"><div class="bp-banner">
<svg width="285" height="180" viewBox="0 0 285 180"><g fill="none" stroke="#6fc9ff" opacity=".16"><circle cx="237" cy="0" r="91" stroke-width="28"/><circle cx="237" cy="0" r="125"/><circle cx="237" cy="0" r="148"/></g><path d="M0 132L73 65 112 79 179 25 213 40 285 5" fill="none" stroke="#62cdfd" stroke-width="2" opacity=".24"/><g fill="#7ccdf9" opacity=".55"><circle cx="73" cy="65" r="3"/><circle cx="112" cy="79" r="3"/><circle cx="179" cy="25" r="3"/><circle cx="213" cy="40" r="3"/></g></svg>
<nav><a target="_blank" rel="noopener noreferrer" href="https://dataempresas.com/">DataEmpresas</a><i>›</i><a target="_blank" rel="noopener noreferrer" href="https://dataempresas.com/dataplan/">Data<b>Plan</b></a><i> / </i><small>Planificación de negocios con IA</small></nav>
<h1>Business Plan Studio</h1>
<p><strong>Antes de invertir, haz los números.</strong> Calcula cuánto capital necesitas, compara escenarios y descubre bajo qué condiciones tu proyecto es viable.</p>
<div class="bp-actions"><a class="cta" target="_blank" rel="noopener noreferrer" href="https://dataempresas.com/dataplan/#incluye">Qué incluye DataPlan　↗</a>
<a class="bp-license-link" href="?licencia=uso" target="_blank" rel="noopener noreferrer">Licencia y términos de uso ↗</a></div>
<div class="bp-links"><div class="tags"><span>Auditoría con IA</span><span>Montecarlo</span><span>EEFF NIIF</span><span>Informes PDF</span><span>Modelo Excel</span><span>Panel 3D</span></div><a target="_blank" rel="noopener noreferrer" href="https://www.youtube.com/shorts/hdSugISiGcE">GJVcorp toolBOX · <b>rentabilidadECUADOR</b></a></div>
</div></div>
    """
    if "unsafe_allow_javascript" in inspect.signature(st.html).parameters:
        st.html(_banner + """
<script>
(() => {
    for (const link of document.querySelectorAll('.bp-banner a[target="_blank"]:not([data-window])')) {
        link.dataset.window = 'new';
        link.addEventListener('click', event => {
            if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey || event.button !== 0) return;
            const popup = window.open('about:blank', '_blank', 'popup=yes,width=1120,height=840,resizable=yes,scrollbars=yes');
            if (!popup) return;
            popup.opener = null;
            popup.location.replace(link.href);
            event.preventDefault();
        });
    }
})();
</script>""", unsafe_allow_javascript=True)
    else:
        st.html(_banner)
with hero_brand:
    st.markdown(
        f"""
        <div class="brand-card">
            <img src="data:image/png;base64,{BRAND_LOGO_DATA}" alt="Rentabilidad Ecuador">
        </div>
        """,
        unsafe_allow_html=True,
    )
    hero_brand_button_slot = st.container()
st.markdown('<div class="hero-bottom-space"></div>', unsafe_allow_html=True)


def report_name(report: str) -> str:
    return exporters.download_name(
        report, st.session_state.get("project_short_name"), st.session_state.get("company_name"),
        ruc=st.session_state.get("niif_ruc"), year=st.session_state.get("niif_anio"),
    )


def excel_table_download(
    df: pd.DataFrame,
    *,
    label: str,
    file_name: str,
    key: str,
) -> None:
    st.download_button(
        label=label,
        data=exporters.create_table_excel(df, file_name.removesuffix(".xlsx")),
        file_name=report_name(file_name),
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        key=key,
        width="stretch",
    )


def _anio_sugerido() -> int:
    """Año sugerido para el ejercicio informado: el año en curso.

    El Año 1 de la proyección se presenta en el ejercicio en que se elabora el plan; el usuario puede
    cambiarlo en la sección de EEFF NIIF.
    """
    return datetime.now().year


def init_state() -> None:
    if "products_df" not in st.session_state:
        try:
            restore_draft(json.loads(EXAMPLE_FILE.read_text(encoding="utf-8-sig")))
        except (OSError, ValueError, TypeError):
            clear_draft()
            st.warning("No se pudo abrir el ejemplo. Puede empezar en blanco o importar un plan.")
    for key, value in _blank_parameters().items():
        st.session_state.setdefault(key, value)
    st.session_state.setdefault("ai_model_id", "auto")
    st.session_state.setdefault("ai_usuario", f"sesion-{uuid.uuid4().hex[:8]}")
    # Migra sesiones creadas antes de incorporar unidades de medida.
    if "Unidad de medida" not in st.session_state["products_df"].columns:
        products_df = st.session_state["products_df"].copy()
        products_df.insert(1, "Unidad de medida", "unidad")
        st.session_state["products_df"] = products_df
    products_df = st.session_state["products_df"].copy()
    if "Cant. Esperada" not in products_df.columns:
        if "Unidades mensuales" in products_df.columns:
            products_df["Cant. Esperada"] = products_df["Unidades mensuales"]
            products_df["Cant. Mínima"] = products_df["Unidades mensuales"].apply(lambda v: round(as_float(v) * 0.8, 1))
            products_df["Cant. Máxima"] = products_df["Unidades mensuales"].apply(lambda v: round(as_float(v) * 1.25, 1))
            products_df = products_df.drop(columns=["Unidades mensuales"])
        else:
            products_df["Cant. Esperada"] = 1000.0
            products_df["Cant. Mínima"] = 800.0
            products_df["Cant. Máxima"] = 1250.0

    if "Precio Esperado" not in products_df.columns:
        if "Precio unitario" in products_df.columns:
            products_df["Precio Esperado"] = products_df["Precio unitario"]
            products_df["Precio Mínimo"] = products_df["Precio unitario"].apply(lambda v: round(as_float(v) * 0.85, 2))
            products_df["Precio Máximo"] = products_df["Precio unitario"].apply(lambda v: round(as_float(v) * 1.15, 2))
            products_df = products_df.drop(columns=["Precio unitario"])
        else:
            products_df["Precio Esperado"] = 10.0
            products_df["Precio Mínimo"] = 8.5
            products_df["Precio Máximo"] = 11.5

    if "IVA ventas" not in products_df.columns:
        products_df["IVA ventas"] = "IVA 15%"
    if "IVA costos %" in products_df.columns:
        products_df["IVA costos"] = products_df["IVA costos %"].apply(
            lambda value: "IVA 15%" if as_float(value) == 15 else "IVA 0%"
        )
        products_df = products_df.drop(columns=["IVA costos %"])
    if "IVA costos" not in products_df.columns:
        products_df["IVA costos"] = "IVA 15%"
    st.session_state["products_df"] = products_df
    # Migra la nómina anterior, donde el campo se llamaba costo mensual.
    team_df = st.session_state["team_df"].copy()
    if "Costo mensual por persona" in team_df.columns:
        team_df = team_df.rename(
            columns={"Costo mensual por persona": "Salario base mensual"}
        )
    st.session_state["team_df"] = team_df


DRAFT_VERSION = 1
BLANK_COLUMNS = {
    "products_df": [
        "Línea",
        "Unidad de medida",
        "Cant. Mínima",
        "Cant. Esperada",
        "Cant. Máxima",
        "Precio Mínimo",
        "Precio Esperado",
        "Precio Máximo",
        "Costo variable unitario",
        "IVA ventas",
        "IVA costos",
        "Crecimiento anual %"
    ],
    "team_df": [
        "Rol",
        "Personas",
        "Salario base mensual",
        "Crecimiento anual %",
        "Fondo reserva desde año"
    ],
    "expenses_df": [
        "Gasto",
        "Monto mensual",
        "Crecimiento anual %"
    ],
    "investments_df": [
        "Concepto",
        "Importe",
        "Vida útil (años)",
        "Año adquisición"
    ]
}
DRAFT_DATAFRAME_KEYS = {
    "products_df",
    "team_df",
    "expenses_df",
    "investments_df",
}
DRAFT_SCALAR_KEYS = {
    "project_short_name",
    "company_name", "legal_structure", "geographic_scope", "customer_focus",
    "purpose_statement", "years", "loan_amount", "annual_interest_rate_pct",
    "loan_term_months", "annual_discount_rate_pct", "income_tax_rate_pct",
    "collection_days", "inventory_days", "payable_days", "labor_regime",
    "unified_basic_salary", "annual_sbu_growth_rate_pct", "employer_iess_rate_pct",
    "employee_iess_rate_pct", "thirteenth_salary_rate_pct",
    "vacation_provision_rate_pct", "reserve_fund_rate_pct",
    "worker_profit_sharing_rate_pct", "legal_reserve_rate_pct", "ai_model_id", "vat_enabled",
    "vat_options_text", "operating_expense_vat_category",
    "investment_vat_category", "onepager_theme", "onepager_brand_name",
    "onepager_headline", "onepager_subheadline", "onepager_slogan",
    "onepager_quote", "onepager_value_title", "onepager_value_text",
    "onepager_logo_path", "onepager_hero_image_path",
    "onepager_opportunity_title", "onepager_opportunity_bullets",
    "onepager_market_title", "onepager_market_bullets", "onepager_pricing_title",
    "onepager_pricing_bullets", "onepager_contact_name", "onepager_contact_role",
    "onepager_contact_email", "onepager_contact_phone", "onepager_contact_city",
    "onepager_contact_website", "company_stage", "founding_background",
    "problem_statement", "solution_summary", "target_customer_detail",
    "tam_sam_som", "competition_overview", "commercial_strategy",
    "pricing_strategy", "operational_capacity", "suppliers_and_logistics",
    "use_of_funds", "milestones", "key_risks",
    # Datos de identificación del formulario de la SCVS: viajan con el borrador.
    "niif_ruc", "niif_expediente", "niif_anio",
    *(f"section_{index}" for index in range(1, len(SECTION_TITLES) + 1)),
}
# Claves de estado que NO forman parte del plan y por tanto no viajan en el borrador:
# identifican la sesión para el control de cuota de IA.
STATE_KEYS_NO_PORTABLES = {
    "ai_usuario",
}
DRAFT_WIDGET_KEYS = {
    "_generated_defaults", "_previous_metrics", "_previous_inputs",
    "products_editor", "team_editor", "expenses_editor", "investments_editor",
    *(f"text_area_{index}" for index in range(1, len(SECTION_TITLES) + 1)),
    "tab_theme_select", "tab_brand_name", "tab_headline", "tab_subheadline",
    "tab_slogan", "tab_quote", "tab_logo_path", "tab_opp_title", "tab_opp_bullets",
    "tab_val_text", "tab_mkt_title", "tab_mkt_bullets", "tab_prc_bullets",
    "tab_contact_name", "tab_contact_email", "tab_contact_city", "tab_contact_role",
    "tab_contact_phone", "tab_contact_web",
    "mc_result", "mc_interp_res", "ai_audit_result", "ai_audit_results", "ai_audit_assistant",
}


def collect_draft() -> dict[str, object]:
    """Crea una copia JSON portable de todos los datos editables del plan."""
    values = {
        key: st.session_state[key]
        for key in DRAFT_SCALAR_KEYS
        if key in st.session_state
    }
    tables = {
        key: {
            "columns": list(st.session_state[key].columns),
            "records": st.session_state[key].where(pd.notna(st.session_state[key]), None).to_dict("records"),
        }
        for key in DRAFT_DATAFRAME_KEYS
        if isinstance(st.session_state.get(key), pd.DataFrame)
    }
    return {
        "format": "GJVcorp Business Plan",
        "version": DRAFT_VERSION,
        "saved_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "values": values,
        "tables": tables,
    }


def restore_draft(draft: dict[str, object]) -> None:
    if not isinstance(draft, dict) or draft.get("format") != "GJVcorp Business Plan":
        raise ValueError("El archivo no corresponde a GJVcorp Business Plan.")
    if as_int(draft.get("version"), 0) > DRAFT_VERSION:
        raise ValueError("El borrador fue creado con una versión más reciente.")
    values = draft.get("values")
    tables = draft.get("tables")
    if not isinstance(values, dict) or not isinstance(tables, dict):
        raise ValueError("El borrador no contiene una estructura válida.")

    # Preparar las cuatro tablas antes de tocar el único plan activo.
    frames = {}
    for key in DRAFT_DATAFRAME_KEYS:
        payload = tables.get(key)
        if not isinstance(payload, dict):
            raise ValueError(f"Falta la tabla {key} o su formato es incorrecto.")
        columns = payload.get("columns")
        records = payload.get("records")
        if not isinstance(columns, list) or not isinstance(records, list):
            raise ValueError(f"La tabla '{key}' no es válida.")
        frames[key] = pd.DataFrame(records, columns=columns)

    # Los editores mantienen su propio valor aunque cambie el texto inicial.
    for key in DRAFT_WIDGET_KEYS | DRAFT_SCALAR_KEYS:
        st.session_state.pop(key, None)
    st.session_state.update({k: v for k, v in values.items() if k in DRAFT_SCALAR_KEYS})
    st.session_state.update(frames)


def _blank_parameters() -> dict[str, object]:
    return {
        "project_short_name": "", "company_name": "", "legal_structure": "Sociedad Anónima",
        "geographic_scope": "", "customer_focus": "", "purpose_statement": "",
        "niif_anio": str(_anio_sugerido()), "niif_ruc": "", "niif_expediente": "",
        "years": 3,
        "loan_amount": 0.0,
        "annual_interest_rate_pct": 0.0,
        "loan_term_months": 1,
        "annual_discount_rate_pct": 0.0,
        "income_tax_rate_pct": 0.0,
        "collection_days": 0,
        "inventory_days": 0,
        "payable_days": 0,
        "labor_regime": "Otro país - solo salario base",
        "unified_basic_salary": finance.SBU_ECUADOR_2027,
        "annual_sbu_growth_rate_pct": 0.0,
        "employer_iess_rate_pct": 0.0,
        "employee_iess_rate_pct": 0.0,
        "thirteenth_salary_rate_pct": 0.0,
        "vacation_provision_rate_pct": 0.0,
        "reserve_fund_rate_pct": 0.0,
        "worker_profit_sharing_rate_pct": 0.0,
        "legal_reserve_rate_pct": 0.0,
        "vat_enabled": False,
        "vat_options_text": "IVA 15%=15\nIVA 0%=0\nExento=0\nNo objeto=0",
        "operating_expense_vat_category": "IVA 0%",
        "investment_vat_category": "IVA 0%",
        "onepager_theme": "Proyecto General",
    }


def clear_draft() -> None:
    current_upload_key = f"draft_import_file_{st.session_state.get('_draft_uploader_generation', 0)}"
    for key in DRAFT_SCALAR_KEYS | DRAFT_DATAFRAME_KEYS | DRAFT_WIDGET_KEYS | {current_upload_key}:
        st.session_state.pop(key, None)
    blank_values: dict[str, object] = {
        key: "" for key in DRAFT_SCALAR_KEYS
    }

    blank_values.update(_blank_parameters())
    st.session_state.update(blank_values)
    st.session_state["products_df"] = pd.DataFrame(
        [["Nueva línea", "unidad", 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, "IVA 0%", "IVA 0%", 0.0]],
        columns=BLANK_COLUMNS["products_df"],
    )
    st.session_state["team_df"] = pd.DataFrame(columns=BLANK_COLUMNS["team_df"])
    st.session_state["expenses_df"] = pd.DataFrame(columns=BLANK_COLUMNS["expenses_df"])
    st.session_state["investments_df"] = pd.DataFrame(columns=BLANK_COLUMNS["investments_df"])
    st.session_state["_draft_uploader_generation"] = (
        st.session_state.get("_draft_uploader_generation", 0) + 1
    )
    st.session_state["_draft_status"] = "Sistema limpiado. Nuevo plan en blanco listo para trabajar."


def import_uploaded_draft() -> None:
    upload_key = f"draft_import_file_{st.session_state.get('_draft_uploader_generation', 0)}"
    uploaded = st.session_state.get(upload_key)
    if uploaded is None:
        return
    try:
        draft = json.loads(uploaded.getvalue().decode("utf-8-sig"))
        restore_draft(draft)
        st.session_state["_draft_status"] = f"Borrador importado: {uploaded.name}"
    except (UnicodeDecodeError, json.JSONDecodeError, TypeError, ValueError) as error:
        st.session_state["_draft_status"] = f"No se pudo importar el borrador: {error}"


def as_float(value: object) -> float:
    try:
        if value is None or value == "":
            return 0.0
        return float(value)
    except (TypeError, ValueError):
        return 0.0


def as_int(value: object, default: int = 0) -> int:
    try:
        if value is None or value == "":
            return default
        return int(float(value))
    except (TypeError, ValueError):
        return default


def clean_text(value: object) -> str:
    return str(value).strip() if value is not None else ""


def parse_vat_options(raw_text: str) -> dict[str, float]:
    """Convierte líneas Etiqueta=porcentaje en opciones válidas para productos."""
    options: dict[str, float] = {}
    for raw_line in raw_text.splitlines():
        if "=" not in raw_line:
            continue
        label, percentage = raw_line.split("=", 1)
        label = label.strip()
        try:
            rate = float(percentage.strip().replace(",", ".")) / 100
        except ValueError:
            continue
        if label and 0 <= rate <= 1:
            options[label] = rate
    return options or {"IVA 15%": 0.15, "IVA 0%": 0.0, "Exento": 0.0}


def build_inputs(
    company_name: str,
    years: int,
    loan_amount: float,
    annual_interest_rate: float,
    loan_term_months: int,
    annual_discount_rate: float,
    income_tax_rate: float,
    collection_days: int,
    inventory_days: int,
    payable_days: int,
    unified_basic_salary: float,
    annual_sbu_growth_rate: float,
    employer_iess_rate: float,
    employee_iess_rate: float,
    thirteenth_salary_rate: float,
    vacation_provision_rate: float,
    reserve_fund_rate: float,
    worker_profit_sharing_rate: float,
    legal_reserve_rate: float,
    apply_ecuador_labor_benefits: bool,
    vat_options: dict[str, float],
    vat_enabled: bool,
    operating_expense_vat_rate: float,
    investment_vat_rate: float,
    operating_expense_vat_category: str,
    investment_vat_category: str,
) -> BusinessInputs:
    product_lines: list[ProductLine] = []
    for _, row in st.session_state["products_df"].iterrows():
        name = clean_text(row.get("Línea"))
        if not name:
            continue
        exp_units = as_float(row.get("Cant. Esperada", row.get("Unidades mensuales", 0.0)))
        min_units = as_float(row.get("Cant. Mínima", exp_units * 0.8))
        max_units = as_float(row.get("Cant. Máxima", exp_units * 1.25))

        exp_price = as_float(row.get("Precio Esperado", row.get("Precio unitario", 0.0)))
        min_price = as_float(row.get("Precio Mínimo", exp_price * 0.85))
        max_price = as_float(row.get("Precio Máximo", exp_price * 1.15))

        product_lines.append(
            ProductLine(
                name=name,
                unit_of_measure=clean_text(row.get("Unidad de medida")) or "unidad",
                monthly_units=exp_units,
                unit_price=exp_price,
                unit_variable_cost=as_float(row.get("Costo variable unitario")),
                annual_growth_rate=as_float(row.get("Crecimiento anual %")),
                sales_vat_category=clean_text(row.get("IVA ventas")) or "IVA 15%",
                sales_vat_rate=vat_options.get(
                    clean_text(row.get("IVA ventas")), 0.0
                ),
                min_monthly_units=min_units,
                max_monthly_units=max_units,
                min_unit_price=min_price,
                max_unit_price=max_price,
            )
        )

    team_roles: list[TeamRole] = []
    for _, row in st.session_state["team_df"].iterrows():
        role = clean_text(row.get("Rol"))
        if not role:
            continue
        team_roles.append(
            TeamRole(
                role=role,
                headcount=as_float(row.get("Personas")),
                monthly_cost=as_float(row.get("Salario base mensual")),
                annual_growth_rate=as_float(row.get("Crecimiento anual %")),
                reserve_fund_start_year=max(
                    as_int(row.get("Fondo reserva desde año"), 2), 1
                ),
            )
        )

    expense_items: list[ExpenseItem] = []
    for _, row in st.session_state["expenses_df"].iterrows():
        name = clean_text(row.get("Gasto"))
        if not name:
            continue
        expense_items.append(
            ExpenseItem(
                name=name,
                monthly_amount=as_float(row.get("Monto mensual")),
                annual_growth_rate=as_float(row.get("Crecimiento anual %")),
            )
        )

    investment_items: list[InvestmentItem] = []
    for _, row in st.session_state["investments_df"].iterrows():
        name = clean_text(row.get("Concepto"))
        if not name:
            continue
        investment_items.append(
            InvestmentItem(
                name=name,
                amount=as_float(row.get("Importe")),
                useful_life_years=max(as_int(row.get("Vida útil (años)"), 5), 1),
                year_acquired=max(as_int(row.get("Año adquisición"), 1), 1),
            )
        )

    return BusinessInputs(
        company_name=company_name,
        years=years,
        loan_amount=loan_amount,
        annual_interest_rate=annual_interest_rate,
        loan_term_months=loan_term_months,
        annual_discount_rate=annual_discount_rate,
        income_tax_rate=income_tax_rate,
        collection_days=collection_days,
        inventory_days=inventory_days,
        payable_days=payable_days,
        product_lines=tuple(product_lines),
        team_roles=tuple(team_roles),
        expense_items=tuple(expense_items),
        investment_items=tuple(investment_items),
        unified_basic_salary=unified_basic_salary,
        annual_sbu_growth_rate=annual_sbu_growth_rate,
        employer_iess_rate=employer_iess_rate,
        employee_iess_rate=employee_iess_rate,
        thirteenth_salary_rate=thirteenth_salary_rate,
        vacation_provision_rate=vacation_provision_rate,
        reserve_fund_rate=reserve_fund_rate,
        worker_profit_sharing_rate=worker_profit_sharing_rate,
        legal_reserve_rate=legal_reserve_rate,
        apply_ecuador_labor_benefits=apply_ecuador_labor_benefits,
        vat_enabled=vat_enabled,
        operating_expense_vat_rate=operating_expense_vat_rate,
        investment_vat_rate=investment_vat_rate,
        operating_expense_vat_category=operating_expense_vat_category,
        investment_vat_category=investment_vat_category,
    )




def build_onepager_defaults(
    company_name: str,
    geographic_scope: str,
    customer_focus: str,
    purpose_statement: str,
    inputs: BusinessInputs,
    base_result: dict[str, object],
    business_context: dict[str, str],
) -> dict[str, str]:
    theme = st.session_state.get("onepager_theme", ONEPAGER_THEME_OPTIONS[0])
    preset = ONEPAGER_PRESETS.get(theme, ONEPAGER_PRESETS[ONEPAGER_THEME_OPTIONS[0]])
    product_focus = ", ".join(product.name for product in inputs.product_lines) or "líneas de negocio priorizadas"
    return {
        "onepager_theme": theme,
        "onepager_brand_name": company_name,
        "onepager_headline": preset["headline"],
        "onepager_subheadline": preset["subheadline"],
        "onepager_slogan": preset["slogan"],
        "onepager_quote": preset["quote"],
        "onepager_value_title": preset["value_title"],
        "onepager_value_text": business_context["solution_summary"],
        "onepager_opportunity_title": preset["opportunity_title"],
        "onepager_opportunity_bullets": "\n".join(
            [
                f"Necesidad inicial de financiación: {money(base_result['initial_funding_need'])}",
                f"Capital requerido del promotor: {money(base_result['equity_contribution'])}",
                business_context["use_of_funds"],
            ]
        ),
        "onepager_market_title": preset["market_title"],
        "onepager_market_bullets": "\n".join(
            [
                f"Clientes objetivo: {business_context['target_customer_detail']}",
                business_context["tam_sam_som"],
                business_context["competition_overview"],
            ]
        ),
        "onepager_pricing_title": preset["pricing_title"],
        "onepager_pricing_bullets": "\n".join(
            [
                business_context["commercial_strategy"],
                business_context["pricing_strategy"],
                f"Productos y servicios: {product_focus}",
                f"Ventas anuales de {money(base_result['annual_revenue'])} y EBITDA de {money(base_result['annual_ebitda'])}.",
            ]
        ),
        "onepager_contact_name": "",
        "onepager_contact_role": "",
        "onepager_contact_email": "",
        "onepager_contact_phone": "",
        "onepager_contact_city": geographic_scope,
        "onepager_contact_website": "",
        "onepager_logo_path": "",
        "onepager_hero_image_path": "",
    }


def build_business_context_defaults(
    company_name: str,
    legal_structure: str,
    geographic_scope: str,
    customer_focus: str,
    purpose_statement: str,
    inputs: BusinessInputs,
    base_result: dict[str, object],
) -> dict[str, str]:
    product_focus = ", ".join(p.name for p in inputs.product_lines)
    return {
        "company_stage": "Etapa del proyecto por confirmar.",
        "founding_background": f"{company_name} proyecta operar en {geographic_scope} bajo la figura de {legal_structure}.",
        "problem_statement": purpose_statement,
        "solution_summary": f"La oferta para {customer_focus} incluye {product_focus}.",
        "target_customer_detail": customer_focus,
        "tam_sam_som": "Pendiente de cuantificar el mercado total, accesible y alcanzable.",
        "competition_overview": "Contrastar precios, plazos y garantías con competidores y sustitutos.",
        "commercial_strategy": f"El plan considera un cobro medio a {inputs.collection_days} días.",
        "pricing_strategy": "Las tarifas y los costos unitarios corresponden al escenario base.",
        "operational_capacity": f"Se proyectan ventas anuales de {money(base_result['annual_revenue'])}. Validar la capacidad por línea.",
        "suppliers_and_logistics": f"Se presupuestan {inputs.inventory_days} días de inventario y {inputs.payable_days} días de pago a proveedores.",
        "use_of_funds": (
            f"La inversión total es {money(base_result['initial_funding_need'])}. "
            f"El aporte patrimonial es {money(base_result['equity_contribution'])} y el crédito es {money(inputs.loan_amount)}."
        ),
        "milestones": "Validar demanda, cotizar inversiones y comprobar la capacidad antes de iniciar operaciones.",
        "key_risks": "Medir el impacto de retrasos en cobros, menor demanda y aumentos de costo.",
    }


def build_narrative_defaults(
    inputs: BusinessInputs,
    base_result: dict[str, object],
    legal_structure: str,
    geographic_scope: str,
    customer_focus: str,
    purpose_statement: str,
    business_context: dict[str, str],
) -> dict[str, str]:
    funding_need = float(base_result.get("initial_funding_need", 0.0))
    equity_contrib = float(base_result.get("equity_contribution", 0.0))
    equity_ratio = (equity_contrib / funding_need) if funding_need > 0 else 0.0
    payback_text = f"Año {base_result['payback_year']}" if base_result.get("payback_year") else "superior al horizonte de proyección"
    labor_context = (
        "Régimen laboral y tributario de Ecuador (IESS patronal "
        f"{percentage(inputs.employer_iess_rate)}, décimo tercero, décimo cuarto, vacaciones, "
        f"fondo de reserva, participación de trabajadores {percentage(inputs.worker_profit_sharing_rate)} "
        f"y reserva legal {percentage(inputs.legal_reserve_rate)})"
        if inputs.apply_ecuador_labor_benefits
        else "Régimen laboral genérico internacional (salarios base, sin cargas sociales de Ecuador)"
    )
    catalog = "\n".join(plan_text.product_row(p) for p in plan_text.metrics(inputs, base_result)["products"])
    return {
        "Resumen Ejecutivo": (
            f"{inputs.company_name} requiere una inversión total de {money(base_result['initial_funding_need'])}. "
            f"El aporte patrimonial de {money(equity_contrib)} cubre el {percentage(equity_ratio)}. "
            f"El crédito proyectado es {money(inputs.loan_amount)}.\n"
            f"El primer año proyecta ventas de {money(base_result['annual_revenue'])}, EBITDA de {money(base_result['annual_ebitda'])} "
            f"y utilidad neta de {money(base_result['annual_net_income'])}.\n"
            f"El VAN al {percentage(inputs.annual_discount_rate)} es {money(base_result['npv'])} y la TIR es {percentage(base_result['irr_annual'])}. "
            f"El plazo de recuperación estimado es {payback_text}."
        ),
        "Descripción de la Empresa y Equipo Operativo": (
            f"{business_context['founding_background']}\n{business_context['company_stage']}\n"
            f"Se presupuestan {sum(r.headcount for r in inputs.team_roles):g} personas. {labor_context}.\n"
            f"Hitos del proyecto. {business_context['milestones']}"
        ),
        "Análisis de Mercado y Competencia": (
            f"Mercado objetivo en {geographic_scope}\n{business_context['target_customer_detail']}\n"
            f"TAM / SAM / SOM\n{business_context['tam_sam_som']}\n"
            f"Competidores y sustitutos\n{business_context['competition_overview']}"
        ),
        "Productos o Servicios": (
            f"{business_context['solution_summary']}\n\nVENTAS MENSUALES PROYECTADAS SIN IVA\n{catalog}"
        ),
        "Estrategia de Marketing y Ventas": (
            f"{business_context['commercial_strategy']}\n{business_context['pricing_strategy']}\n"
            f"El modelo prevé cobro a {inputs.collection_days} días y ventas anuales de {money(base_result['annual_revenue'])}."
        ),
        "Plan de Operaciones y Logística": (
            f"{business_context['operational_capacity']}\n{business_context['suppliers_and_logistics']}\n"
            f"Inventario promedio de {inputs.inventory_days} días y pago a proveedores a {inputs.payable_days} días.\n"
            f"{business_context['key_risks']}"
        ),
        "Proyecciones Financieras": (
            f"El horizonte de proyección es de {inputs.years} años. La tasa de descuento es {percentage(inputs.annual_discount_rate)} "
            f"y el impuesto a la renta presupuestado es {percentage(inputs.income_tax_rate)}.\n"
            f"Fuentes de financiación y uso de fondos\n{business_context['use_of_funds']}\n"
            f"Punto de equilibrio anual de {money(base_result['break_even_sales_annual'])} y mensual de {money(base_result['break_even_sales_monthly'])}.\n"
            f"El VAN es {money(base_result['npv'])} y la TIR es {percentage(base_result['irr_annual'])}. "
            f"La posición final de caja es {money(base_result['ending_cash'])}."
        ),
    }


def seed_business_context_state(defaults: dict[str, str], overwrite: bool = False) -> None:
    for key, value in defaults.items():
        if overwrite or key not in st.session_state:
            st.session_state[key] = value


def get_business_context() -> dict[str, str]:
    keys = [
        "company_stage",
        "founding_background",
        "problem_statement",
        "solution_summary",
        "target_customer_detail",
        "tam_sam_som",
        "competition_overview",
        "commercial_strategy",
        "pricing_strategy",
        "operational_capacity",
        "suppliers_and_logistics",
        "use_of_funds",
        "milestones",
        "key_risks",
    ]
    return {key: st.session_state.get(key, "") for key in keys}


def build_onepager_config(
    company_name: str,
    geographic_scope: str,
    customer_focus: str,
    purpose_statement: str,
    inputs: BusinessInputs,
    base_result: dict[str, object],
    business_context: dict[str, str],
) -> dict[str, object]:
    defaults = build_onepager_defaults(
        company_name,
        geographic_scope,
        customer_focus,
        purpose_statement,
        inputs,
        base_result,
        business_context,
    )
    return {
        "theme": st.session_state.get("onepager_theme", defaults["onepager_theme"]),
        "brand_name": st.session_state.get("onepager_brand_name", defaults["onepager_brand_name"]),
        "headline": st.session_state.get("onepager_headline", defaults["onepager_headline"]),
        "subheadline": st.session_state.get("onepager_subheadline", defaults["onepager_subheadline"]),
        "slogan": st.session_state.get("onepager_slogan", defaults["onepager_slogan"]),
        "quote": st.session_state.get("onepager_quote", defaults["onepager_quote"]),
        "value_box_title": st.session_state.get("onepager_value_title", defaults["onepager_value_title"]),
        "value_box_text": st.session_state.get("onepager_value_text", defaults["onepager_value_text"]),
        "opportunity_title": st.session_state.get("onepager_opportunity_title", defaults["onepager_opportunity_title"]),
        "opportunity_bullets": [
            bullet.strip()
            for bullet in st.session_state.get(
                "onepager_opportunity_bullets",
                defaults["onepager_opportunity_bullets"],
            ).splitlines()
            if bullet.strip()
        ],
        "market_title": st.session_state.get("onepager_market_title", defaults["onepager_market_title"]),
        "market_bullets": [
            bullet.strip()
            for bullet in st.session_state.get(
                "onepager_market_bullets",
                defaults["onepager_market_bullets"],
            ).splitlines()
            if bullet.strip()
        ],
        "pricing_title": st.session_state.get("onepager_pricing_title", defaults["onepager_pricing_title"]),
        "pricing_bullets": [
            bullet.strip()
            for bullet in st.session_state.get(
                "onepager_pricing_bullets",
                defaults["onepager_pricing_bullets"],
            ).splitlines()
            if bullet.strip()
        ],
        "contact_name": st.session_state.get("onepager_contact_name", defaults["onepager_contact_name"]),
        "contact_role": st.session_state.get("onepager_contact_role", defaults["onepager_contact_role"]),
        "contact_email": st.session_state.get("onepager_contact_email", defaults["onepager_contact_email"]),
        "contact_phone": st.session_state.get("onepager_contact_phone", defaults["onepager_contact_phone"]),
        "contact_city": st.session_state.get("onepager_contact_city", defaults["onepager_contact_city"]),
        "contact_website": st.session_state.get("onepager_contact_website", defaults["onepager_contact_website"]),
        "logo_path": st.session_state.get("onepager_logo_path", defaults["onepager_logo_path"]),
        "hero_image_path": st.session_state.get("onepager_hero_image_path", defaults["onepager_hero_image_path"]),
    }


ONEPAGER_WIDGETS = {
    "onepager_brand_name": "tab_brand_name",
    "onepager_headline": "tab_headline",
    "onepager_subheadline": "tab_subheadline",
    "onepager_slogan": "tab_slogan",
    "onepager_quote": "tab_quote",
    "onepager_logo_path": "tab_logo_path",
    "onepager_opportunity_title": "tab_opp_title",
    "onepager_opportunity_bullets": "tab_opp_bullets",
    "onepager_value_text": "tab_val_text",
    "onepager_market_title": "tab_mkt_title",
    "onepager_market_bullets": "tab_mkt_bullets",
    "onepager_pricing_bullets": "tab_prc_bullets",
    "onepager_contact_name": "tab_contact_name",
    "onepager_contact_email": "tab_contact_email",
    "onepager_contact_city": "tab_contact_city",
    "onepager_contact_role": "tab_contact_role",
    "onepager_contact_phone": "tab_contact_phone",
    "onepager_contact_website": "tab_contact_web",
}


def seed_onepager_state(defaults: dict[str, Any], overwrite: bool = False) -> None:
    for key, value in defaults.items():
        if key == "onepager_theme":
            continue
        if overwrite or key not in st.session_state:
            try:
                if overwrite and key in ONEPAGER_WIDGETS:
                    st.session_state.pop(ONEPAGER_WIDGETS[key], None)
                st.session_state[key] = value
            except Exception:
                pass


def build_writing_feedback(
    sections: dict[str, str],
    inputs: BusinessInputs,
    base_result: dict[str, object],
    monte_carlo_result: finance.MonteCarloResult | None = None,
) -> list[str]:
    eval_res = finance.evaluate_narrative_quality(sections, inputs, base_result, monte_carlo_result)
    issues = list(eval_res.global_critical_issues) + list(eval_res.global_warnings)
    return issues


def init_narrative_state(defaults: dict[str, str]) -> None:
    for index, title in enumerate(SECTION_TITLES, start=1):
        key = f"section_{index}"
        if key not in st.session_state:
            try:
                st.session_state.pop(f"text_area_{index}", None)
                st.session_state[key] = defaults[title]
            except Exception:
                pass


def seed_narrative_state(defaults: dict[str, str], overwrite: bool = False) -> None:
    for index, title in enumerate(SECTION_TITLES, start=1):
        key = f"section_{index}"
        if overwrite or key not in st.session_state:
            try:
                st.session_state.pop(f"text_area_{index}", None)
                st.session_state[key] = defaults[title]
            except Exception:
                pass


def image_hint(path_value: str) -> str:
    if not path_value:
        return "Sin archivo configurado"
    path = Path(path_value)
    return "Archivo encontrado" if path.exists() and path.is_file() else "Ruta no válida"


def build_3d_sales_chart(sales_df: pd.DataFrame) -> go.Figure:
    fig = go.Figure()
    years = [col for col in sales_df.columns if col.startswith("Año")]
    lines = [l for l in sales_df["Linea"].unique() if l != "Totales"]
    colors = ["#0284c7", "#2563eb", "#ec4899", "#ef4444", "#10b981", "#06b6d4", "#8b5cf6", "#f59e0b"]
    color_map = {line: colors[idx % len(colors)] for idx, line in enumerate(lines)}
    
    year_indices = {yr: i + 1 for i, yr in enumerate(years)}
    y_step = 1.8
    line_y_vals = {line: (idx + 1) * y_step for idx, line in enumerate(lines)}
    line_tick_labels = {line: (line if len(line) <= 14 else line[:12] + "..") for line in lines}
    
    grid_style = dict(
        showgrid=True,
        gridcolor="rgba(148, 163, 184, 0.45)",
        gridwidth=1.5,
        showbackground=True,
        backgroundcolor="rgba(15, 23, 42, 0.7)",
        zerolinecolor="rgba(56, 189, 248, 0.7)",
        zerolinewidth=2,
    )

    dx, dy = 0.42, 0.55
    for line_idx, line in enumerate(lines):
        y0 = line_y_vals[line]
        first_trace = True
        for yr_idx, yr in enumerate(years, start=1):
            row = sales_df[(sales_df["Linea"] == line)]
            if row.empty:
                continue
            val = float(row[yr].values[0])
            if val <= 0:
                continue
            x0 = yr_idx
            z0 = 0.0
            dz = val

            x = [x0-dx/2, x0+dx/2, x0+dx/2, x0-dx/2, x0-dx/2, x0+dx/2, x0+dx/2, x0-dx/2]
            y = [y0-dy/2, y0-dy/2, y0+dy/2, y0+dy/2, y0-dy/2, y0-dy/2, y0+dy/2, y0+dy/2]
            z = [z0, z0, z0, z0, z0+dz, z0+dz, z0+dz, z0+dz]

            i = [0, 0, 4, 4, 0, 0, 1, 1, 2, 2, 3, 3]
            j = [1, 2, 6, 7, 4, 5, 5, 6, 6, 7, 7, 4]
            k = [2, 3, 5, 6, 5, 1, 6, 2, 7, 3, 4, 0]

            # Cuerpo de la columna 3D
            fig.add_trace(go.Mesh3d(
                x=x, y=y, z=z, i=i, j=j, k=k,
                color=color_map[line], opacity=0.92, flatshading=True,
                name=line, showlegend=first_trace, showscale=False,
                hovertext=f"Línea: {line}<br>Año: {yr}<br>Ventas: ${val:,.2f}",
                hoverinfo="text",
            ))
            first_trace = False

            # Marco negro fino alrededor de la columna (Wireframe Edges)
            edge_x = [
                x[0], x[1], x[2], x[3], x[0], None,
                x[4], x[5], x[6], x[7], x[4], None,
                x[0], x[4], None,
                x[1], x[5], None,
                x[2], x[6], None,
                x[3], x[7], None
            ]
            edge_y = [
                y[0], y[1], y[2], y[3], y[0], None,
                y[4], y[5], y[6], y[7], y[4], None,
                y[0], y[4], None,
                y[1], y[5], None,
                y[2], y[6], None,
                y[3], y[7], None
            ]
            edge_z = [
                z[0], z[1], z[2], z[3], z[0], None,
                z[4], z[5], z[6], z[7], z[4], None,
                z[0], z[4], None,
                z[1], z[5], None,
                z[2], z[6], None,
                z[3], z[7], None
            ]
            fig.add_trace(go.Scatter3d(
                x=edge_x, y=edge_y, z=edge_z,
                mode="lines",
                line=dict(color="#0f172a", width=2.5),
                showlegend=False,
                hoverinfo="none",
            ))

    fig.update_layout(
        title="Ventas anuales por línea de negocio (Matriz 3D)",
        scene=dict(
            xaxis=dict(title="Año", tickvals=list(year_indices.values()), ticktext=list(year_indices.keys()), **grid_style),
            yaxis=dict(title="Línea", tickvals=[line_y_vals[l] for l in lines], ticktext=[line_tick_labels[l] for l in lines], **grid_style),
            zaxis=dict(title="Ventas ($)", tickprefix="$ ", **grid_style),
            camera=dict(eye=dict(x=2.2, y=-2.2, z=1.6)),
        ),
        legend=dict(
            title="Líneas de Negocio",
            orientation="v",
            yanchor="top",
            y=0.9,
            xanchor="left",
            x=1.02,
        ),
        margin=dict(l=0, r=0, b=0, t=40),
        height=540,
    )
    return fig


def build_3d_cash_chart(scenarios: dict[str, dict[str, pd.DataFrame]], base: dict[str, pd.DataFrame]) -> go.Figure:
    fig = go.Figure()
    scen_data = [
        ("Base", base["annual_cash_flow"], "#0284c7", 1),
        ("Optimista", scenarios["Optimista"]["annual_cash_flow"], "#10b981", 2),
        ("Pesimista", scenarios["Pesimista"]["annual_cash_flow"], "#ef4444", 3),
    ]
    
    grid_style = dict(
        showgrid=True,
        gridcolor="rgba(148, 163, 184, 0.45)",
        gridwidth=1.5,
        showbackground=True,
        backgroundcolor="rgba(15, 23, 42, 0.7)",
        zerolinecolor="rgba(56, 189, 248, 0.7)",
        zerolinewidth=2,
    )

    for name, df, color, y_pos in scen_data:
        x_vals = list(range(1, len(df) + 1))
        years = list(df["Año"])
        y_vals = [y_pos] * len(df)
        z_vals = list(df["Cash-Flow acumulado"])
        
        fig.add_trace(go.Scatter3d(
            x=x_vals, y=y_vals, z=z_vals,
            mode="lines+markers",
            name=name,
            line=dict(color=color, width=8),
            marker=dict(size=7, color=color),
            hovertext=[f"Escenario: {name}<br>{yr}<br>Caja: ${val:,.2f}" for yr, val in zip(years, z_vals)],
            hoverinfo="text",
        ))
        
    fig.update_layout(
        title="Caja acumulada por escenario (Vista 3D)",
        scene=dict(
            xaxis=dict(title="Año", tickvals=[1,2,3,4,5], ticktext=['Año 1','Año 2','Año 3','Año 4','Año 5'], **grid_style),
            yaxis=dict(title="Escenarios", tickvals=[1,2,3], ticktext=['Base','Optimista','Pesimista'], **grid_style),
            zaxis=dict(title="Caja ($)", tickprefix="$ ", **grid_style),
            camera=dict(eye=dict(x=1.8, y=-1.8, z=1.4)),
        ),
        margin=dict(l=0, r=0, b=0, t=40),
        height=520,
    )
    return fig


init_state()

st.markdown(
    """
    <style>
    /* =========================================================================
       SISTEMA GLOBAL DE BOTONES CON EFECTO 3D Y ALTA VISIBILIDAD (CLICKABLE)
       ========================================================================= */

    /* 1. Botones Primarios (Electric Blue 3D) */
    div.stButton > button[kind="primary"], 
    button[data-testid="baseButton-primary"] {
        background: linear-gradient(180deg, #0284c7 0%, #0369a1 100%) !important;
        color: #ffffff !important;
        font-weight: 700 !important;
        font-size: 13.5px !important;
        border: 1px solid #38bdf8 !important;
        border-bottom: 3.5px solid #075985 !important;
        border-radius: 8px !important;
        box-shadow: 0px 4px 10px rgba(2, 132, 199, 0.4), inset 0px 1px 0px rgba(255, 255, 255, 0.25) !important;
        transition: all 0.15s ease-in-out !important;
        text-shadow: 0px 1px 2px rgba(0, 0, 0, 0.3) !important;
    }
    div.stButton > button[kind="primary"]:hover, 
    button[data-testid="baseButton-primary"]:hover {
        background: linear-gradient(180deg, #0369a1 0%, #075985 100%) !important;
        box-shadow: 0px 6px 16px rgba(2, 132, 199, 0.65), inset 0px 1px 0px rgba(255, 255, 255, 0.35) !important;
        border-color: #7dd3fc !important;
        border-bottom: 3.5px solid #0369a1 !important;
        transform: translateY(-2px) !important;
    }
    div.stButton > button[kind="primary"]:active, 
    button[data-testid="baseButton-primary"]:active {
        transform: translateY(1px) !important;
        border-bottom: 1.5px solid #075985 !important;
        box-shadow: 0px 2px 4px rgba(2, 132, 199, 0.3) !important;
    }

    /* 2. Botones Secundarios Globales (Cobalt Executive 3D) */
    div.stButton > button[kind="secondary"],
    div.stButton > button:not([kind="primary"]) {
        background: linear-gradient(180deg, #1e293b 0%, #0f172a 100%) !important;
        color: #38bdf8 !important;
        font-weight: 700 !important;
        font-size: 13px !important;
        border: 1.5px solid #2563eb !important;
        border-bottom: 3.5px solid #1d4ed8 !important;
        border-radius: 8px !important;
        box-shadow: 0px 4px 10px rgba(15, 23, 42, 0.6), inset 0px 1px 0px rgba(255, 255, 255, 0.15) !important;
        transition: all 0.15s ease-in-out !important;
        text-shadow: 0px 1px 2px rgba(0, 0, 0, 0.4) !important;
    }
    div.stButton > button[kind="secondary"]:hover,
    div.stButton > button:not([kind="primary"]):hover {
        background: linear-gradient(180deg, #2563eb 0%, #1d4ed8 100%) !important;
        color: #ffffff !important;
        border-color: #60a5fa !important;
        border-bottom: 3.5px solid #1e40af !important;
        box-shadow: 0px 6px 16px rgba(37, 99, 235, 0.55), inset 0px 1px 0px rgba(255, 255, 255, 0.3) !important;
        transform: translateY(-2px) !important;
    }
    div.stButton > button[kind="secondary"]:active,
    div.stButton > button:not([kind="primary"]):active {
        transform: translateY(1px) !important;
        border-bottom: 1.5px solid #1d4ed8 !important;
        box-shadow: 0px 2px 4px rgba(15, 23, 42, 0.4) !important;
    }

    /* 3. Botones de Descarga (Emerald Executive 3D) */
    div.stDownloadButton > button {
        background: linear-gradient(180deg, #0284c7 0%, #0369a1 100%) !important;
        color: #ffffff !important;
        font-weight: 700 !important;
        font-size: 13px !important;
        border: 1.5px solid #38bdf8 !important;
        border-bottom: 3.5px solid #075985 !important;
        border-radius: 8px !important;
        box-shadow: 0px 4px 12px rgba(2, 132, 199, 0.45), inset 0px 1px 0px rgba(255, 255, 255, 0.25) !important;
        transition: all 0.15s ease-in-out !important;
    }
    div.stDownloadButton > button:hover {
        background: linear-gradient(180deg, #0369a1 0%, #075985 100%) !important;
        color: #ffffff !important;
        border-color: #7dd3fc !important;
        border-bottom: 3.5px solid #0369a1 !important;
        box-shadow: 0px 6px 18px rgba(2, 132, 199, 0.65), inset 0px 1px 0px rgba(255, 255, 255, 0.35) !important;
        transform: translateY(-2px) !important;
    }
    /* 4. Scrollbars visibles, gruesas y cómodas para stDataEditor */
    [data-testid="stDataEditor"] {
        border-radius: 8px !important;
        margin-bottom: 16px !important;
        padding-bottom: 8px !important;
    }
    [data-testid="stDataEditor"] ::-webkit-scrollbar {
        height: 14px !important;
        width: 14px !important;
    }
    [data-testid="stDataEditor"] ::-webkit-scrollbar-track {
        background: rgba(15, 23, 42, 0.85) !important;
        border-radius: 8px !important;
        margin: 4px !important;
    }
    [data-testid="stDataEditor"] ::-webkit-scrollbar-thumb {
        background: linear-gradient(180deg, #0284c7 0%, #0369a1 100%) !important;
        border-radius: 8px !important;
        border: 2.5px solid rgba(15, 23, 42, 0.85) !important;
    }
    [data-testid="stDataEditor"] ::-webkit-scrollbar-thumb:hover {
        background: linear-gradient(180deg, #38bdf8 0%, #0284c7 100%) !important;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

with st.sidebar:
    st.header("Configuración del plan")
    

    with st.expander("Borrador", expanded=True):
        st.markdown(
            '<div class="draft-intro">Conserve una copia en su equipo y continúe el trabajo cuando lo necesite.</div>',
            unsafe_allow_html=True,
        )
        draft_slot = st.empty()
        st.markdown('<div class="draft-section-label">Recuperar trabajo</div>', unsafe_allow_html=True)
        draft_upload_key = f"draft_import_file_{st.session_state.get('_draft_uploader_generation', 0)}"
        st.file_uploader(
            "Seleccionar borrador JSON", type=["json"], key=draft_upload_key,
            on_change=import_uploaded_draft,
            help="Seleccione un plan JSON guardado con esta versión o una anterior.",
        )
        st.button(
            "Limpiar y comenzar de nuevo", on_click=clear_draft,
            width="stretch", key="draft_clear_button",
        )
        st.info(st.session_state.get(
            "_draft_status",
            "Privacidad: el sistema no almacena borradores. El archivo se guarda solamente en su equipo.",
        ))


    with st.expander("Datos generales", expanded=True):
        st.text_input("Nombre corto del proyecto", key="project_short_name", max_chars=96,
                      help="Identifica todas las descargas. Si queda vacío, se usa el nombre de la empresa.")
        company_name = st.text_input("Empresa", key="company_name")
        legal_structure = st.text_input("Estructura legal", key="legal_structure")
        geographic_scope = st.text_input("Mercado inicial", key="geographic_scope")
        customer_focus = st.text_input("Cliente objetivo", key="customer_focus")
        purpose_statement = st.text_area(
            "Propósito del negocio",
            height=90,
            key="purpose_statement",
        )

    with st.expander("Horizonte y financiación", expanded=False):
        years = st.slider("Horizonte del plan (años)", min_value=3, max_value=7, key="years")
        loan_amount = st.number_input("Monto del préstamo", min_value=0.0, step=5_000.0, format="%.2f", key="loan_amount")
        annual_interest_rate_pct = st.number_input("Interés efectivo anual del préstamo (%)", min_value=0.0, max_value=100.0, step=0.25, key="annual_interest_rate_pct")
        loan_term_months = st.number_input("Plazo del préstamo (meses)", min_value=1, max_value=120, step=1, key="loan_term_months")

    with st.expander("Supuestos financieros", expanded=False):
        annual_discount_rate_pct = st.number_input("Tasa anual de descuento (%)", min_value=0.0, max_value=100.0, step=0.25, key="annual_discount_rate_pct")
        income_tax_rate_pct = st.number_input("Tasa de impuesto (%)", min_value=0.0, max_value=100.0, step=1.0, key="income_tax_rate_pct")
        collection_days = st.number_input("Días promedio de cobro", min_value=0, max_value=365, step=5, key="collection_days")
        inventory_days = st.number_input("Días promedio de inventario", min_value=0, max_value=365, step=5, key="inventory_days")
        payable_days = st.number_input("Días promedio de pago a proveedores", min_value=0, max_value=365, step=5, key="payable_days")

    with st.expander("Cargas sociales y nómina", expanded=False):
        labor_regime = st.selectbox(
            "Régimen laboral del análisis",
            ["Ecuador - cargas sociales", "Otro país - solo salario base"],
            key="labor_regime",
            help="Ecuador aplica IESS patronal, décimos, vacaciones y fondo de reserva. El modo genérico calcula únicamente salarios base.",
        )
        apply_ecuador_labor_benefits = labor_regime.startswith("Ecuador")
        unified_basic_salary = st.number_input(
            "Salario Básico Unificado (SBU)",
            min_value=0.0,
            step=1.0,
            key="unified_basic_salary",
            disabled=not apply_ecuador_labor_benefits,
        )
        annual_sbu_growth_rate_pct = st.number_input(
            "Crecimiento anual proyectado del SBU (%)",
            min_value=0.0,
            max_value=100.0,
            step=0.25,
            key="annual_sbu_growth_rate_pct",
            disabled=not apply_ecuador_labor_benefits,
        )
        employer_iess_rate_pct = st.number_input(
            "IESS patronal (%)", min_value=0.0, max_value=100.0, step=0.05, key="employer_iess_rate_pct",
            disabled=not apply_ecuador_labor_benefits,
            help="12,15 % = 11,15 % de IESS patronal + 1 % de SECAP/IECE. El valor por defecto del motor es 11,15 % (solo IESS).",
        )
        employee_iess_rate_pct = st.number_input(
            "IESS personal retenido (%)",
            min_value=0.0,
            max_value=100.0,
            step=0.05,
            key="employee_iess_rate_pct",
            disabled=not apply_ecuador_labor_benefits,
            help="Se descuenta del salario del trabajador y se paga al IESS junto con el aporte patronal del mes anterior.",
        )
        thirteenth_salary_rate_pct = st.number_input(
            "Provisión décimo tercero (%)", min_value=0.0, max_value=100.0, step=0.01, key="thirteenth_salary_rate_pct",
            disabled=not apply_ecuador_labor_benefits,
        )
        vacation_provision_rate_pct = st.number_input(
            "Provisión vacaciones (%)", min_value=0.0, max_value=100.0, step=0.01, key="vacation_provision_rate_pct",
            disabled=not apply_ecuador_labor_benefits,
        )
        reserve_fund_rate_pct = st.number_input(
            "Fondo de reserva (%)", min_value=0.0, max_value=100.0, step=0.01, key="reserve_fund_rate_pct",
            disabled=not apply_ecuador_labor_benefits,
        )
        worker_profit_sharing_rate_pct = st.number_input(
            "Participación de trabajadores (% de la utilidad)",
            min_value=0.0,
            max_value=100.0,
            step=0.5,
            key="worker_profit_sharing_rate_pct",
            disabled=not apply_ecuador_labor_benefits,
            help="En Ecuador: 15 % de la utilidad antes de participación e impuesto a la renta.",
        )
        legal_reserve_rate_pct = st.number_input(
            "Reserva legal (% de la utilidad neta)",
            min_value=0.0,
            max_value=100.0,
            step=0.5,
            key="legal_reserve_rate_pct",
            disabled=not apply_ecuador_labor_benefits,
            help="Apropiación anual de utilidades. La Ley de Compañías fija 10 % hasta alcanzar el 20 % del capital.",
        )

    with st.expander("IVA y tesorería", expanded=False):
        vat_enabled = st.toggle(
            "Aplicar IVA en el análisis",
            key="vat_enabled",
            help="Activa IVA en ventas, crédito tributario de compras, pago al mes siguiente y saldos en balance.",
        )
        vat_options_text = st.text_area(
            "Opciones de IVA para productos",
            help="Una opción por línea con formato Nombre=porcentaje. Puede modificar o agregar categorías.",
            disabled=not vat_enabled,
            key="vat_options_text",
        )
        vat_options = parse_vat_options(vat_options_text)
        operating_expense_vat_category = st.selectbox(
            "IVA en gastos operativos",
            options=list(vat_options.keys()),
            key="operating_expense_vat_category",
            disabled=not vat_enabled,
        )
        investment_vat_category = st.selectbox(
            "IVA en inversiones",
            options=list(vat_options.keys()),
            key="investment_vat_category",
            disabled=not vat_enabled,
        )
        operating_expense_vat_rate = vat_options.get(
            operating_expense_vat_category, 0.0
        )
        investment_vat_rate = vat_options.get(investment_vat_category, 0.0)

    with st.expander("Plantilla de OnePager", expanded=False):
        st.selectbox(
            "Tipo de negocio / plantilla",
            ONEPAGER_THEME_OPTIONS,
            key="onepager_theme",
            help="Aplica una línea visual y una propuesta base de texto orientada al sector del negocio.",
        )

        apply_onepager_template = st.button("Aplicar plantilla sugerida", width="stretch")
        refresh_onepager_from_model = st.button("Rellenar OnePager desde el modelo actual", width="stretch")

    st.divider()
    _resumen_ia = ai_providers.catalog_summary()
    _proveedores_ok = sum(1 for p in _resumen_ia["proveedores"] if p["configurado"])
    _modelos_ok = _resumen_ia["modelos_disponibles"]
    _metrics = []
    for _label, _count, _total in (
        ("Proveedores", _proveedores_ok, len(_resumen_ia["proveedores"])),
        ("Modelos", _modelos_ok, _resumen_ia["total_modelos"]),
    ):
        _pct = min(100, 100 * _count / _total) if _total else 0
        _metrics.append(
            f'<div class="bp-metric">{_label}<div class="bp-value">{_count}'
            f'<span class="bp-total"> / {_total}</span></div>'
            f'<div class="bp-track" aria-hidden="true"><div class="bp-fill" style="width:{_pct:.2f}%"></div></div></div>'
        )
    _studio_card = f"""<div class="bp-studio" aria-label="{APP_NAME}">
        <div class="bp-head"><span class="bp-maker">GJVcorp</span><span class="bp-release">{APP_VERSION_LABEL}</span></div>
        <div class="bp-name">Business Plan Studio</div>
        <details><summary><svg aria-hidden="true" viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linejoin="round" stroke-linecap="round"><path d="M2 20h20M2 16C8 16 7 4 12 4s4 12 10 12M12 9v2m0 3v2"/></svg>Simulación Montecarlo</summary><div>Ponemos a prueba la viabilidad financiera de tu proyecto bajo miles de escenarios de riesgo y auditamos los resultados con IA.</div></details>
        <details><summary><svg aria-hidden="true" viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linejoin="round" stroke-linecap="round"><rect x="5" y="5" width="14" height="14" rx="3"/><path d="M9 2v3m6-3v3M9 19v3m6-3v3M2 9h3m-3 6h3m14-6h3m-3 6h3M9 9h6v6H9z"/></svg>Inteligencia Artificial</summary><div>Integramos IA en las distintas etapas del proceso para que cuentes con un analista de negocios experto que audita tu plan, evalúa su redacción y proyecciones financieras, e identifica riesgos y oportunidades de mejora.</div></details>
        <div class="bp-status">IA gratuita<span class="bp-signal{'' if _modelos_ok else ' off'}">{'Disponible' if _modelos_ok else 'Solo local'}</span></div>
        <div class="bp-counts">{''.join(_metrics)}</div>
        <div class="bp-foot">Tecnología de<img src="data:image/png;base64,{BRAND_LOGO_DATA}" alt="Rentabilidad Ecuador"></div>
        </div>"""
    # Solo contenido propio de la tarjeta. Los planes y respuestas de IA no se interpolan.
    if "unsafe_allow_javascript" in inspect.signature(st.html).parameters:
        st.html(_studio_card + """
<script>
(() => {
    for (const panel of document.querySelectorAll('.bp-studio details:not([data-ready])')) {
        const label = panel.querySelector('summary');
        panel.dataset.ready = '1';
        let preview = false;
        label.addEventListener('pointerenter', event => {
            if (event.pointerType !== 'mouse' || panel.open) return;
            preview = true;
            panel.open = true;
        });
        panel.addEventListener('pointerleave', () => {
            if (preview) panel.open = false;
            preview = false;
        });
        label.addEventListener('click', event => {
            if (preview) event.preventDefault();
            preview = false;
        });
        panel.addEventListener('keydown', event => {
            if (event.key === 'Escape') {
                preview = false;
                panel.open = false;
            }
        });
    }
})();
</script>""", unsafe_allow_javascript=True)
    else:
        st.html(_studio_card)
    with st.expander("Límites y cuota de IA", expanded=False):
        _cuota = ai_providers.quota_snapshot(st.session_state.get("ai_usuario", ""))
        st.caption(
            f"Cuota compartida por todos los usuarios · su consumo hoy: "
            f"{_cuota['usadas_por_usuario']} de {_cuota['tope_por_usuario']} consultas"
        )
        st.dataframe(pd.DataFrame(_cuota["proveedores"]), hide_index=True, width="stretch")
        st.caption(
            "Si un proveedor se queda sin cuota, el sistema usa el siguiente disponible y, si no queda "
            "ninguno, responde con el análisis determinista sin consumir cuota."
        )
    if _proveedores_ok == 0:
        st.caption("Añada una clave gratuita en `.env` para activar el dictamen con IA.")
inputs = build_inputs(
    company_name=company_name,
    years=int(years),
    loan_amount=loan_amount,

    annual_interest_rate=annual_interest_rate_pct / 100,
    loan_term_months=int(loan_term_months),
    annual_discount_rate=annual_discount_rate_pct / 100,
    income_tax_rate=income_tax_rate_pct / 100,
    collection_days=int(collection_days),
    inventory_days=int(inventory_days),
    payable_days=int(payable_days),
    unified_basic_salary=unified_basic_salary,
    annual_sbu_growth_rate=annual_sbu_growth_rate_pct / 100,
    employer_iess_rate=employer_iess_rate_pct / 100,
    employee_iess_rate=employee_iess_rate_pct / 100,
    thirteenth_salary_rate=thirteenth_salary_rate_pct / 100,
    vacation_provision_rate=vacation_provision_rate_pct / 100,
    reserve_fund_rate=reserve_fund_rate_pct / 100,
    worker_profit_sharing_rate=worker_profit_sharing_rate_pct / 100,
    legal_reserve_rate=legal_reserve_rate_pct / 100,
    apply_ecuador_labor_benefits=apply_ecuador_labor_benefits,
    vat_options=vat_options,
    vat_enabled=vat_enabled,
    operating_expense_vat_rate=operating_expense_vat_rate,
    investment_vat_rate=investment_vat_rate,
    operating_expense_vat_category=operating_expense_vat_category,
    investment_vat_category=investment_vat_category,
)

input_errors = validate_inputs(inputs)
if input_errors:
    for input_error in input_errors:
        st.error(input_error)
    st.stop()

_growth_alerts: list[str] = []
for _table_label, _table_frame in (
    ("líneas de negocio", st.session_state.get("products_df")),
    ("equipo y nómina", st.session_state.get("team_df")),
    ("gastos operativos", st.session_state.get("expenses_df")),
):
    if isinstance(_table_frame, pd.DataFrame) and "Crecimiento anual %" in _table_frame.columns:
        _growth_values = pd.to_numeric(_table_frame["Crecimiento anual %"], errors="coerce").fillna(0.0)
        if bool((_growth_values > 1.0).any()):
            _growth_alerts.append(_table_label)
if _growth_alerts:
    st.warning(
        "Revise el crecimiento anual en: " + ", ".join(_growth_alerts) + ". "
        "En las tablas el valor es una proporción: **0.05 = 5 %**. "
        "Un valor mayor que 1 implica crecimientos superiores al 100 % anual y puede inflar la proyección."
    )

scenarios = calculate_all_scenarios(inputs)
base = scenarios["Base"]
previous_metrics = st.session_state.get("_previous_metrics")
current_metrics = plan_text.metrics(inputs, base)
if (st.session_state.get("_previous_inputs") != inputs
        or type(st.session_state.get("mc_result")) not in (type(None), finance.MonteCarloResult)):
    st.session_state.pop("mc_result_signature", None)
    for result_key in ("mc_result", "mc_interp_res", "ai_audit_result", "ai_audit_results"):
        st.session_state.pop(result_key, None)
st.session_state["_previous_inputs"] = inputs
business_context_defaults = build_business_context_defaults(
    company_name,
    legal_structure,
    geographic_scope,
    customer_focus,
    purpose_statement,
    inputs,
    base,
)
plan_text.synchronize(st.session_state, business_context_defaults, {}, previous_metrics, current_metrics)
business_context = get_business_context()
onepager_defaults = build_onepager_defaults(
    company_name,
    geographic_scope,
    customer_focus,
    purpose_statement,
    inputs,
    base,
    business_context,
)
if apply_onepager_template:
    seed_onepager_state(onepager_defaults, overwrite=True)
    st.rerun()
if refresh_onepager_from_model:
    seed_onepager_state(onepager_defaults, overwrite=True)
    st.rerun()
plan_text.synchronize(st.session_state, onepager_defaults, ONEPAGER_WIDGETS, previous_metrics, current_metrics)
default_sections = build_narrative_defaults(
    inputs,
    base,
    legal_structure,
    geographic_scope,
    customer_focus,
    purpose_statement,
    business_context,
)
if "_align_section" in st.session_state:
    st.session_state.pop(f"text_area_{st.session_state.pop('_align_section')}", None)
section_defaults = {f"section_{n}": default_sections[title] for n, title in enumerate(SECTION_TITLES, 1)}
section_widgets = {f"section_{n}": f"text_area_{n}" for n in range(1, len(SECTION_TITLES)+1)}
plan_text.synchronize(st.session_state, section_defaults, section_widgets, previous_metrics, current_metrics)
st.session_state["_previous_metrics"] = current_metrics
onepager_config = build_onepager_config(
    company_name,
    geographic_scope,
    customer_focus,
    purpose_statement,
    inputs,
    base,
    business_context,
)

narrative_sections: dict[str, str] = {}
for index, title in enumerate(SECTION_TITLES, start=1):
    narrative_sections[title] = st.session_state[f"section_{index}"]
mc_result_global = st.session_state.get("mc_result")
writing_feedback = build_writing_feedback(narrative_sections, inputs, base, mc_result_global)

def reset_ai_audit_results() -> None:
    st.session_state.pop("ai_audit_result", None)
    st.session_state.pop("_auditoria_estado", None)


def _marcar_auditoria_en_curso() -> None:
    """Callback del botón: se ejecuta antes de redibujar.

    Gracias a eso el botón ya aparece bloqueado en la misma pasada en que se pulsó, sin necesidad
    de una pasada intermedia, y el navegador deja de enviar clics mientras la consulta corre.
    """
    st.session_state["_auditoria_estado"] = "en_curso"


def _redibujar_dialogo(permitir_completo: bool = True) -> None:
    """Redibuja solo el diálogo para liberar el botón en cuanto termina la consulta.

    Un `@st.dialog` es un fragmento: `st.rerun(scope="fragment")` lo reejecuta sin cerrarlo, así que
    el botón vuelve a quedar disponible de inmediato. Si el redibujado parcial no fuera posible se
    recurre al completo —el botón se libera igual, aunque haya que reabrir el diálogo—; la
    autocuración usa `permitir_completo=False` para no cerrar el diálogo recién abierto.
    """
    try:
        st.rerun(scope="fragment")
    except StreamlitAPIException:
        if permitir_completo:
            st.rerun()

_NIIF_CACHE: dict[str, tuple] = {}
_NIIF_DOC_CACHE: dict[tuple, bytes] = {}


def _niif_artifacts(signature: str, inputs, base):
    """Proyección NIIF y sus entregables, memorizados por firma del plan.

    Sin esta caché, los PDF y el Excel se regeneraban en cada interacción y multiplicaban por cuatro
    el tiempo de respuesta de la aplicación.

    Los dos documentos del formulario (balance y resultado) se generan aquí, sin los datos de
    cabecera: la RUC, el expediente y el año se añaden al descargar, porque el usuario puede
    cambiarlos sin alterar las cifras del plan.
    """
    if signature not in _NIIF_CACHE:
        proyeccion = build_niif_projection(inputs, base)
        _NIIF_CACHE[signature] = (
            proyeccion,
            exporters.create_niif_projection_excel(inputs, base, proyeccion),
        )
        while len(_NIIF_CACHE) > 3:
            _NIIF_CACHE.pop(next(iter(_NIIF_CACHE)))
    return _NIIF_CACHE[signature]


def _niif_documento(signature: str, inputs, base, proyeccion, documento: str, meta: dict) -> bytes:
    """Devuelve el PDF del documento pedido y su nombre oficial, con la cabecera indicada.

    Se memoriza por firma del plan y datos de identificación: generar los dos documentos cuesta más
    de un segundo y sin esta caché se repetiría en cada interacción con la pestaña abierta.
    """
    clave = (
        signature,
        documento,
        str(meta.get("ruc", "")),
        str(meta.get("expediente", "")),
        str(meta.get("anio", "")),
    )
    if clave not in _NIIF_DOC_CACHE:
        pdf_bytes = exporters.create_scvs_eeff_pdf(
            inputs, base, proyeccion, documento=documento, company_meta=meta
        )
        _NIIF_DOC_CACHE[clave] = pdf_bytes
        while len(_NIIF_DOC_CACHE) > 4:
            _NIIF_DOC_CACHE.pop(next(iter(_NIIF_DOC_CACHE)))
    return _NIIF_DOC_CACHE[clave]


def _plan_signature(inputs) -> str:
    """Firma estable y barata del plan, para invalidar la caché solo cuando cambia."""
    return hashlib.sha256(repr(inputs).encode("utf-8")).hexdigest()


def clic_repetido(clave: str, segundos: float = 25.0) -> bool:
    """Antirrebote sobre el estado de la sesión (ver `ui_helpers.clic_repetido`)."""
    return _clic_repetido(st.session_state, clave, segundos)


def show_ai_origin(metadata: dict | None, warning: str | None) -> None:
    """Indica qué modelo produjo el análisis y, si hubo respaldo, el detalle técnico plegado."""
    st.caption(descripcion_origen(metadata))
    if warning:
        st.info(warning)
    intentos = (metadata or {}).get("attempts") or []
    if intentos:
        with st.expander("Detalle técnico de los proveedores consultados", expanded=False):
            for intento in intentos:
                st.caption(f"• {intento}")


@st.dialog("Auditoría AI del Plan de Negocios", width="large")
def show_ai_audit_modal():
    st.markdown("""
    <div style="background: #0f172a; border: 1px solid #334155; border-radius: 12px; padding: 14px; margin-bottom: 16px;">
        <div style="font-weight: 800; font-size: 15px; color: #38bdf8;">Auditoría de Inteligencia Artificial</div>
        <div style="font-size: 13px; color: #94a3b8; margin-top: 4px; line-height: 1.4;">
            Diagnóstico inteligente de solvencia financiera, estructura salarial IESS (Ecuador), punto de equilibrio y matriz de riesgos.
        </div>
    </div>
    """, unsafe_allow_html=True)
    
    col_sel, col_btn = st.columns([2.5, 2])
    with col_sel:
        _catalogo_ia = ai_providers.load_catalog()
        _modelos_ia = ai_providers.available_models(_catalogo_ia)
        _etiquetas_ia = ["🔄 Auto (mejor disponible)"] + [modelo.label for modelo in _modelos_ia]
        _ids_ia = ["auto"] + [modelo.id for modelo in _modelos_ia]
        _guardado_ia = st.session_state.get("ai_model_id", "auto")
        _indice_ia = _ids_ia.index(_guardado_ia) if _guardado_ia in _ids_ia else 0
        _seleccion_ia = st.selectbox(
            "Asistente gratuito",
            _etiquetas_ia,
            index=_indice_ia,
            on_change=reset_ai_audit_results,
        )
        assistant_choice = _ids_ia[_etiquetas_ia.index(_seleccion_ia)]
        st.session_state["ai_model_id"] = assistant_choice
        if not _modelos_ia:
            st.caption(
                "Sin claves configuradas se usará el respaldo local determinista. "
                "Las claves gratuitas se definen en el archivo .env."
            )
        elif assistant_choice in _catalogo_ia.models:
            _proveedor_ia = _catalogo_ia.providers[_catalogo_ia.models[assistant_choice].provider]
            if _proveedor_ia.trains_on_data and _proveedor_ia.privacy_note:
                st.caption(f"⚠️ {_proveedor_ia.privacy_note}")
            elif _proveedor_ia.privacy_note:
                st.caption(f"ℹ️ {_proveedor_ia.privacy_note}")
    with col_btn:
        st.write("")
        st.write("")
        # El bloqueo dura exactamente lo que dura la consulta. `on_click` se ejecuta antes de
        # redibujar, así que el botón ya sale deshabilitado en la misma pasada en que se pulsó (el
        # navegador no envía más clics) y al terminar se libera con un redibujado del diálogo.
        _estado_ia = st.session_state.get("_auditoria_estado", "lista")
        _en_curso = auditoria_bloqueada(_estado_ia)
        run_ai_btn = st.button(
            "Ejecutar Auditoría AI",
            type="primary",
            width="stretch",
            key="btn_run_ai_audit_modal",
            disabled=_en_curso,
            on_click=_marcar_auditoria_en_curso,
            help="Puede tardar varios minutos según el proveedor. Un segundo clic no adelanta nada.",
        )
        st.caption(
            "⏳ Un solo clic basta. Mientras la auditoría se ejecuta, este botón queda bloqueado."
            if _en_curso
            else "Un solo clic basta: la auditoría puede tardar varios minutos."
        )

    _aviso_ia = st.session_state.pop("_aviso_auditoria", "")
    if _aviso_ia:
        st.warning(_aviso_ia)

    if _estado_ia == "completada":
        with st.status("Auditoría completada", state="complete", expanded=False):
            st.caption("Resultados listos. Puede volver a ejecutarla o cambiar de modelo.")

    if _estado_ia == "en_curso" and not run_ai_btn:
        # Autocuración: quedó el estado a medias sin consulta en marcha (recarga del navegador,
        # diálogo cerrado a mitad). Se libera el botón en vez de dejarlo bloqueado para siempre.
        st.session_state["_auditoria_estado"] = "lista"
        _redibujar_dialogo(permitir_completo=False)

    if run_ai_btn and clic_repetido("auditoria_ia"):
        # Clic encolado de una consulta que ya se está ejecutando: no se lanza otra.
        st.session_state["_aviso_auditoria"] = (
            "La auditoría ya está en curso. Cada ejecución consulta a un proveedor y consume cuota: "
            "espere a que termine para volver a lanzarla."
        )
        st.session_state["_auditoria_estado"] = (
            "completada" if st.session_state.get("ai_audit_result") else "lista"
        )
        _redibujar_dialogo()

    if run_ai_btn:
        current_snapshot = collect_draft()
        
        prod_df = st.session_state.get("products_df")
        has_configured_products = isinstance(prod_df, pd.DataFrame) and len(prod_df) > 0
        annual_rev = base.get("annual_revenue", 0.0) if isinstance(base, dict) else 0.0
        
        has_products = (annual_rev > 0) or has_configured_products

        if not has_products:
            # El aviso se muestra en la pasada siguiente, ya con el botón liberado.
            st.session_state["_aviso_auditoria"] = (
                "Para ejecutar la Auditoría AI del Plan de Negocios es necesario ingresar datos suficientes "
                "en las 3 primeras pestañas/secciones del plan (Datos Generales, Modelo Estructurado con líneas de negocio "
                "y Perfil/Redacción del proyecto). Por favor configure al menos 1 línea de negocio con ventas proyectadas."
            )
            st.session_state["_auditoria_estado"] = "lista"
        else:
            st.session_state.pop("ai_audit_result", None)
            try:
                with st.status(
                    "Auditoría en curso · no hace falta volver a pulsar", expanded=True
                ) as _estado_auditoria:
                    st.write("1/2 · Resumiendo el plan: cifras clave, tablas y extractos.")
                    st.write("2/2 · Consultando el proveedor gratuito (puede tardar varios minutos).")
                    enriched_snapshot = dict(current_snapshot)
                    enriched_snapshot["company_name"] = st.session_state.get("company_name", "") or "Empresa"
                    enriched_snapshot["geographic_scope"] = st.session_state.get("geographic_scope", "") or "Ecuador"
                    enriched_snapshot["customer_focus"] = st.session_state.get("customer_focus", "") or ""
                    enriched_snapshot["purpose_statement"] = st.session_state.get("purpose_statement", "") or ""
                    enriched_snapshot["base_revenue"] = base.get("annual_revenue", 0.0)
                    enriched_snapshot["base_ebitda"] = base.get("annual_ebitda", 0.0)
                    enriched_snapshot["base_npv"] = base.get("npv", 0.0)
                    enriched_snapshot["base_irr"] = base.get("irr_annual", 0.0)
                    enriched_snapshot["loan_amount"] = getattr(inputs, "loan_amount", 0.0)
                    enriched_snapshot["base_equity"] = base.get("equity_contribution", 0.0)

                    audit_res = ai_auditor.run_ai_audit(
                        enriched_snapshot,
                        model_id=assistant_choice,
                        usuario=st.session_state.get("ai_usuario", ""),
                    )
                    _estado_auditoria.update(
                        label="Auditoría completada", state="complete", expanded=False
                    )
                    st.session_state["ai_audit_result"] = audit_res
                    st.session_state["ai_audit_assistant"] = assistant_choice
            finally:
                # Pase lo que pase —incluso si el proveedor revienta— la consulta ya terminó: el
                # botón debe quedar libre y el diálogo se redibuja para reflejarlo.
                st.session_state["_auditoria_estado"] = "completada"
        _redibujar_dialogo()
        return

    if "ai_audit_result" in st.session_state:
        res = st.session_state["ai_audit_result"]
        # Primero el modelo que realmente respondió; "Auto" es la intención del selector, no un modelo.
        chosen_ast = (
            res.get("metadata", {}).get("model_label")
            or st.session_state.get("ai_audit_assistant")
            or "modelo configurado"
        )

        if "error" in res:
            st.warning(res["error"])
        else:
            show_ai_origin(res.get("metadata"), res.get("warning"))
            fortalezas = res.get("fortalezas", [])
            if fortalezas:
                st.markdown("""
                <div style="background: rgba(16, 185, 129, 0.12); border-left: 5px solid #10b981; border-radius: 12px; padding: 16px; margin-top: 14px; margin-bottom: 14px;">
                    <div style="font-weight: 800; color: #10b981; font-size: 15.5px; margin-bottom: 8px; text-transform: uppercase; letter-spacing: 0.04em;">Fortalezas del Modelo</div>
                    <ul style="margin: 0; padding-left: 20px; font-size: 13.5px; color: #f1f5f9; line-height: 1.6;">
                """ + "".join(f"<li style='margin-bottom:6px;'>{item}</li>" for item in fortalezas) + """
                    </ul>
                </div>
                """, unsafe_allow_html=True)

            riesgos = res.get("riesgos", [])
            if riesgos:
                st.markdown("""
                <div style="background: rgba(239, 68, 68, 0.12); border-left: 5px solid #ef4444; border-radius: 12px; padding: 16px; margin-top: 14px; margin-bottom: 14px;">
                    <div style="font-weight: 800; color: #f87171; font-size: 15.5px; margin-bottom: 8px; text-transform: uppercase; letter-spacing: 0.04em;">Riesgos Detectados</div>
                    <ul style="margin: 0; padding-left: 20px; font-size: 13.5px; color: #fca5a5; line-height: 1.6;">
                """ + "".join(f"<li style='margin-bottom:6px;'>{item}</li>" for item in riesgos) + """
                    </ul>
                </div>
                """, unsafe_allow_html=True)

            recoms = res.get("recomendaciones", [])
            if recoms:
                st.markdown("""
                <div style="background: rgba(139, 92, 246, 0.12); border-left: 5px solid #8b5cf6; border-radius: 12px; padding: 16px; margin-top: 14px; margin-bottom: 14px;">
                    <div style="font-weight: 800; color: #a78bfa; font-size: 15.5px; margin-bottom: 8px; text-transform: uppercase; letter-spacing: 0.04em;">Recomendaciones de Crecimiento</div>
                    <ul style="margin: 0; padding-left: 20px; font-size: 13.5px; color: #ddd6fe; line-height: 1.6;">
                """ + "".join(f"<li style='margin-bottom:6px;'>{item}</li>" for item in recoms) + """
                    </ul>
                </div>
                """, unsafe_allow_html=True)

            opinion = res.get("opinion_consultor", "").strip()
            if opinion:
                st.markdown("""
                <div style="background: rgba(56, 189, 248, 0.08); border-left: 5px solid #38bdf8; border-radius: 12px; padding: 18px; margin-top: 14px; margin-bottom: 14px;">
                    <div style="font-weight: 800; color: #38bdf8; font-size: 16px; margin-bottom: 10px; text-transform: uppercase; letter-spacing: 0.04em;">Dictamen y Opinión del Consultor Senior</div>
                    <div style="font-size: 13.5px; color: #e2e8f0; line-height: 1.7; text-align: justify; white-space: pre-line;">
                """ + opinion + """
                    </div>
                </div>
                """, unsafe_allow_html=True)

            st.divider()
            
            c_name = st.session_state.get("company_name", "Empresa") or "Empresa"
            pdf_bytes = exporters.build_ai_audit_pdf(c_name, res, chosen_ast)
            
            btn_pdf_col, btn_print_col = st.columns(2)
            with btn_pdf_col:
                st.download_button(
                    label="Descargar Informe AI (PDF)",
                    data=pdf_bytes,
                    file_name=report_name("Auditoria_IA.pdf"),
                    mime="application/pdf",
                    width="stretch",
                    key="dl_ai_pdf_modal",
                )
            with btn_print_col:
                st.markdown("""
                <button onclick="window.print()" style="width:100%; height:40px; background: linear-gradient(135deg, #374151, #1f2937); color: white; font-weight: 700; border: 1px solid #4b5563; border-radius: 8px; cursor: pointer; display: flex; align-items: center; justify-content: center; gap: 6px;">
                    Imprimir Análisis AI
                </button>
                """, unsafe_allow_html=True)


with hero_brand_button_slot:
    st.markdown('<div style="height: 6px;"></div>', unsafe_allow_html=True)
    if st.button("Auditoría AI del Plan de Negocios", type="primary", width="stretch", key="btn_open_ai_modal_header"):
        show_ai_audit_modal()

summary_col1, summary_col2, summary_col3, summary_col4, summary_col5 = st.columns(5)
summary_col1.metric("Ventas año 1", money(base["annual_revenue"]))
summary_col2.metric("EBITDA año 1", money(base["annual_ebitda"]))
summary_col3.metric("Necesidad inicial", money(base["initial_funding_need"]))
summary_col4.metric("Capital requerido", money(base["equity_contribution"]))
summary_col5.metric("TIR anual", percentage(base["irr_annual"]))

st.divider()

tab_model, tab_profile, tab_narrative, tab_montecarlo, tab_onepager, tab_dashboard, tab_reports = st.tabs(
    [
        "1. Modelo estructurado",
        "2. Perfil del proyecto",
        "3. Redacción del plan",
        "4. Análisis Montecarlo",
        "5. OnePager Ejecutivo",
        "6. Dashboard ejecutivo",
        "7. Estados y exportación",
    ]
)

model_frames = {k: st.session_state[k].copy() for k in DRAFT_DATAFRAME_KEYS}
with tab_model:
    st.subheader("Modelo estructurado del negocio")
    st.caption("Este bloque reemplaza el esquema plano anterior. Aquí se capturan líneas de negocio, equipo, gastos e inversiones comparables a un plan industrial real.")
    st.caption(
        "Convención de crecimiento: en estas tablas el valor es una **proporción anual** → escriba **0.05 para 5 %**, no 5. "
        "En la barra lateral, en cambio, los campos de porcentaje se escriben como **12 para 12 %**."
    )

    info_col1, info_col2 = st.columns(2)
    with info_col1:
        st.markdown("#### Líneas de negocio")
        st.caption(
            "Indique la unidad comercial de cada línea (kg, lb, unidad, tonelada, litro, servicio, etc.). "
            "Cantidad, precio y costo deben usar siempre la misma unidad. Seleccione el tratamiento IVA de ventas y la tasa soportada en costos."
        )
        st.session_state["products_df"] = st.data_editor(
            st.session_state["products_df"],
            num_rows="fixed",
            hide_index=True,
            width="stretch",
            key="products_editor",
            column_config={
                "Unidad de medida": st.column_config.TextColumn(
                    "Unidad de medida",
                    help="Ejemplos: kg, lb, unidad, tonelada, litro, metro, caja o servicio.",
                    required=True,
                ),
                "Cant. Mínima": st.column_config.NumberColumn(
                    "Cant. Mínima", min_value=0.0, help="Límite inferior para la simulación Montecarlo"
                ),
                "Cant. Esperada": st.column_config.NumberColumn(
                    "Cant. Esperada", min_value=0.0, help="Valor base o más probable"
                ),
                "Cant. Máxima": st.column_config.NumberColumn(
                    "Cant. Máxima", min_value=0.0, help="Límite superior para la simulación Montecarlo"
                ),
                "Precio Mínimo": st.column_config.NumberColumn(
                    "Precio Mínimo", min_value=0.0, format="%.2f"
                ),
                "Precio Esperado": st.column_config.NumberColumn(
                    "Precio Esperado", min_value=0.0, format="%.2f", help="Precio base o más probable"
                ),
                "Precio Máximo": st.column_config.NumberColumn(
                    "Precio Máximo", min_value=0.0, format="%.2f"
                ),
                "Costo variable unitario": st.column_config.NumberColumn(
                    "Costo por unidad", min_value=0.0, format="%.2f"
                ),
                "IVA ventas": st.column_config.SelectboxColumn(
                    "IVA ventas",
                    options=list(vat_options.keys()),
                    required=True,
                    help="Las opciones se administran en IVA y tesorería, en la barra lateral.",
                ),
                "IVA costos": st.column_config.SelectboxColumn(
                    "IVA costos",
                    options=list(vat_options.keys()),
                    required=True,
                    help="Seleccione una categoría configurada; no escriba la tasa manualmente.",
                ),
                "Crecimiento anual %": st.column_config.NumberColumn(
                    "Crecimiento anual (0.05 = 5 %)",
                    format="%.4f",
                    help="Proporción anual, no porcentaje: 0.05 equivale a 5 %.",
                ),
            },
        )
        btn_prod_col1, btn_prod_col2 = st.columns(2)
        with btn_prod_col1:
            if st.button("➕ Añadir línea de negocio", key="btn_add_prod_row", width="stretch"):
                new_row = pd.DataFrame([{
                    "Línea": f"Nueva Línea {len(st.session_state['products_df']) + 1}",
                    "Unidad de medida": "unidad",
                    "Cant. Mínima": 80.0,
                    "Cant. Esperada": 100.0,
                    "Cant. Máxima": 125.0,
                    "Precio Mínimo": 8.5,
                    "Precio Esperado": 10.0,
                    "Precio Máximo": 11.5,
                    "Costo variable unitario": 5.0,
                    "IVA ventas": list(vat_options.keys())[0] if vat_options else "Default",
                    "IVA costos": list(vat_options.keys())[0] if vat_options else "Default",
                    "Crecimiento anual %": 0.05,
                }])
                st.session_state["products_df"] = pd.concat([st.session_state["products_df"], new_row], ignore_index=True)
                st.rerun()
        with btn_prod_col2:
            if st.button("🗑️ Eliminar última línea", key="btn_del_prod_row", width="stretch"):
                if len(st.session_state["products_df"]) > 1:
                    st.session_state["products_df"] = st.session_state["products_df"].iloc[:-1].reset_index(drop=True)
                    st.rerun()
        excel_table_download(
            st.session_state["products_df"],
            label="Descargar líneas de negocio en Excel",
            file_name="Lineas_Negocio.xlsx",
            key="download_products_excel",
        )

    with info_col2:
        st.markdown("#### Equipo y nómina")
        if apply_ecuador_labor_benefits:
            st.caption(
                "Régimen Ecuador: ingrese el salario base. El sistema añade IESS patronal, "
                "décimos, vacaciones y fondo de reserva desde el año indicado."
            )
        else:
            st.caption(
                "Régimen genérico: se proyecta únicamente salario base y crecimiento anual; "
                "no se aplican cargas sociales de Ecuador."
            )
        st.session_state["team_df"] = st.data_editor(
            st.session_state["team_df"],
            num_rows="fixed",
            hide_index=True,
            width="stretch",
            key="team_editor",
            column_config={
                "Personas": st.column_config.NumberColumn(
                    "Personas", min_value=0.0, step=1.0
                ),
                "Salario base mensual": st.column_config.NumberColumn(
                    "Salario base mensual", min_value=0.0, format="%.2f"
                ),
                "Fondo reserva desde año": st.column_config.NumberColumn(
                    "Fondo reserva desde año",
                    min_value=1,
                    max_value=years,
                    step=1,
                    help="Use 1 para personal que ya tiene derecho; use 2 para una contratación nueva.",
                ),
                "Crecimiento anual %": st.column_config.NumberColumn(
                    "Crecimiento anual (0.05 = 5 %)",
                    format="%.4f",
                    help="Proporción anual, no porcentaje: 0.05 equivale a 5 %.",
                ),
            },
        )
        btn_team_col1, btn_team_col2 = st.columns(2)
        with btn_team_col1:
            if st.button("➕ Añadir cargo al equipo", key="btn_add_team_row", width="stretch"):
                new_row = pd.DataFrame([{
                    "Cargo": f"Nuevo Cargo {len(st.session_state['team_df']) + 1}",
                    "Personas": 1.0,
                    "Salario base mensual": 600.0,
                    "Fondo reserva desde año": 1,
                }])
                st.session_state["team_df"] = pd.concat([st.session_state["team_df"], new_row], ignore_index=True)
                st.rerun()
        with btn_team_col2:
            if st.button("🗑️ Eliminar último cargo", key="btn_del_team_row", width="stretch"):
                if len(st.session_state["team_df"]) > 1:
                    st.session_state["team_df"] = st.session_state["team_df"].iloc[:-1].reset_index(drop=True)
                    st.rerun()
        excel_table_download(
            st.session_state["team_df"],
            label="Descargar equipo en Excel",
            file_name="Equipo_Nomina.xlsx",
            key="download_team_excel",
        )

    ops_col1, ops_col2 = st.columns(2)
    with ops_col1:
        st.markdown("#### Gastos operativos")
        st.session_state["expenses_df"] = st.data_editor(
            st.session_state["expenses_df"],
            num_rows="fixed",
            hide_index=True,
            width="stretch",
            key="expenses_editor",
            column_config={
                "Monto mensual": st.column_config.NumberColumn(
                    "Monto mensual", min_value=0.0, format="%.2f"
                ),
                "Crecimiento anual %": st.column_config.NumberColumn(
                    "Crecimiento anual (0.05 = 5 %)",
                    format="%.4f",
                    help="Proporción anual, no porcentaje: 0.05 equivale a 5 %.",
                ),
            },
        )
        btn_exp_col1, btn_exp_col2 = st.columns(2)
        with btn_exp_col1:
            if st.button("➕ Añadir gasto operativo", key="btn_add_exp_row", width="stretch"):
                new_row = pd.DataFrame([{
                    "Concepto": f"Nuevo Gasto {len(st.session_state['expenses_df']) + 1}",
                    "Monto mensual": 150.0,
                }])
                st.session_state["expenses_df"] = pd.concat([st.session_state["expenses_df"], new_row], ignore_index=True)
                st.rerun()
        with btn_exp_col2:
            if st.button("🗑️ Eliminar último gasto", key="btn_del_exp_row", width="stretch"):
                if len(st.session_state["expenses_df"]) > 1:
                    st.session_state["expenses_df"] = st.session_state["expenses_df"].iloc[:-1].reset_index(drop=True)
                    st.rerun()
        excel_table_download(
            st.session_state["expenses_df"],
            label="Descargar gastos en Excel",
            file_name="Gastos_Operativos.xlsx",
            key="download_expenses_excel",
        )

    with ops_col2:
        st.markdown("#### Inversiones iniciales")
        st.session_state["investments_df"] = st.data_editor(
            st.session_state["investments_df"],
            num_rows="fixed",
            hide_index=True,
            width="stretch",
            key="investments_editor",
        )
        btn_inv_col1, btn_inv_col2 = st.columns(2)
        with btn_inv_col1:
            if st.button("➕ Añadir inversión inicial", key="btn_add_inv_row", width="stretch"):
                new_row = pd.DataFrame([{
                    "Concepto": f"Nueva Inversión {len(st.session_state['investments_df']) + 1}",
                    "Monto": 500.0,
                }])
                st.session_state["investments_df"] = pd.concat([st.session_state["investments_df"], new_row], ignore_index=True)
                st.rerun()
        with btn_inv_col2:
            if st.button("🗑️ Eliminar última inversión", key="btn_del_inv_row", width="stretch"):
                if len(st.session_state["investments_df"]) > 1:
                    st.session_state["investments_df"] = st.session_state["investments_df"].iloc[:-1].reset_index(drop=True)
                    st.rerun()
        excel_table_download(
            st.session_state["investments_df"],
            label="Descargar inversiones en Excel",
            file_name="Inversiones_Iniciales.xlsx",
            key="download_investments_excel",
        )

    st.divider()
    if any(not df.equals(st.session_state[k]) for k, df in model_frames.items()):
        st.rerun()
    st.markdown("#### Resumen financiero inicial")
    funding_col1, funding_col2, funding_col3 = st.columns(3)
    funding_col1.metric("Inversión + capital de trabajo", money(base["initial_funding_need"]))
    funding_col2.metric("Aporte propio estimado", money(base["equity_contribution"]))
    funding_col3.metric("Punto de equilibrio mensual", money(base["break_even_sales_monthly"]))

    st.dataframe(style_df(base["funding_needs"]), hide_index=True, width="stretch")
    excel_table_download(
        base["funding_needs"],
        label="Descargar financiación en Excel",
        file_name="Financiacion_Inicial.xlsx",
        key="download_funding_excel",
    )

    st.markdown("#### Costo patronal proyectado")
    st.dataframe(style_df(base["annual_payroll"]), hide_index=True, width="stretch")
    excel_table_download(
        base["annual_payroll"],
        label="Descargar costo patronal en Excel",
        file_name="Costo_Patronal_Proyectado.xlsx",
        key="download_payroll_excel",
    )

with tab_profile:
    st.subheader("Formulario del plan y del OnePager")
    st.caption("Aquí el usuario carga los datos cualitativos y comerciales que luego alimentan la redacción del plan y los bloques del OnePager.")

    profile_col1, profile_col2 = st.columns(2)
    with profile_col1:
        st.session_state["company_stage"] = st.text_input("Etapa del proyecto", value=st.session_state.get("company_stage", ""))
        st.session_state["founding_background"] = st.text_area("Antecedentes de la empresa", value=st.session_state.get("founding_background", ""), height=120)
        st.session_state["problem_statement"] = st.text_area("Problema u oportunidad a resolver", value=st.session_state.get("problem_statement", ""), height=120)
        st.session_state["solution_summary"] = st.text_area("Solución / propuesta de valor", value=st.session_state.get("solution_summary", ""), height=120)
        st.session_state["target_customer_detail"] = st.text_area("Cliente objetivo detallado", value=st.session_state.get("target_customer_detail", ""), height=110)
        st.session_state["tam_sam_som"] = st.text_area("TAM / SAM / SOM", value=st.session_state.get("tam_sam_som", ""), height=100)
        st.session_state["competition_overview"] = st.text_area("Competencia y sustitutos", value=st.session_state.get("competition_overview", ""), height=110)
    with profile_col2:
        st.session_state["commercial_strategy"] = st.text_area("Estrategia comercial y canales", value=st.session_state.get("commercial_strategy", ""), height=110)
        st.session_state["pricing_strategy"] = st.text_area("Estrategia de precios", value=st.session_state.get("pricing_strategy", ""), height=100)
        st.session_state["operational_capacity"] = st.text_area("Capacidad operativa / productiva", value=st.session_state.get("operational_capacity", ""), height=110)
        st.session_state["suppliers_and_logistics"] = st.text_area("Proveedores y logística", value=st.session_state.get("suppliers_and_logistics", ""), height=110)
        st.session_state["use_of_funds"] = st.text_area("Uso de fondos", value=st.session_state.get("use_of_funds", ""), height=100)
        st.session_state["milestones"] = st.text_area("Hitos del proyecto", value=st.session_state.get("milestones", ""), height=100)
        st.session_state["key_risks"] = st.text_area("Riesgos clave y mitigación", value=st.session_state.get("key_risks", ""), height=100)

    form_col1, form_col2 = st.columns(2)
    with form_col1:
        if st.button("Regenerar y reemplazar las siete secciones", width="stretch"):
            refreshed_context = get_business_context()
            refreshed_sections = build_narrative_defaults(
                inputs,
                base,
                legal_structure,
                geographic_scope,
                customer_focus,
                purpose_statement,
                refreshed_context,
            )
            seed_narrative_state(refreshed_sections, overwrite=True)
            st.rerun()
    with form_col2:
        if st.button("Regenerar y reemplazar el OnePager", width="stretch"):
            refreshed_context = get_business_context()
            refreshed_onepager = build_onepager_defaults(
                company_name,
                geographic_scope,
                customer_focus,
                purpose_statement,
                inputs,
                base,
                refreshed_context,
            )
            seed_onepager_state(refreshed_onepager, overwrite=True)
            st.rerun()

if business_context != get_business_context():
    st.rerun()

with tab_narrative:
    st.subheader("Redacción y Validación del Plan de Negocios")
    st.caption("Las cifras vinculadas se actualizan al recalcular. Revise las estimaciones escritas a mano. Regenerar una sección sustituye su texto.")

    eval_result = finance.evaluate_narrative_quality(narrative_sections, inputs, base)

    score_col1, score_col2, score_col3, score_col4 = st.columns([1.2, 1, 1, 1])
    score_col1.metric("Puntuación de Calidad", f"{eval_result.overall_score:.1f}%", help="Calculado en base a profundidad, mención de supuestos y consistencia con el modelo.")
    score_col2.metric("Nivel Documental", eval_result.quality_label)
    total_words = sum(sf.word_count for sf in eval_result.sections_feedback.values())

    score_col3.metric("Total Palabras", f"{total_words:,}")
    score_col4.metric("Observaciones", len(eval_result.global_critical_issues) + len(eval_result.global_warnings))

    st.progress(max(0.0, min(1.0, eval_result.overall_score / 100.0)))

    rules_col, quality_col = st.columns([1, 1.1])
    with rules_col:
        st.markdown("#### Reglas de redacción")
        st.info("Objetividad absoluta: cada afirmación relevante debe apoyarse en cifra, proceso, capacidad o fuente concreta.")
        st.info("Primera página: el lector debe entender empresa, capital requerido, líneas de negocio y retorno esperado en menos de un minuto.")
        st.info("Consistencia numérica: ventas, inversiones, deuda, marketing y balance deben contar la misma historia.")
    with quality_col:
        st.markdown("#### Contenido esperado")
        for title in SECTION_TITLES:
            st.write(f"- {title}")

    st.divider()
    for index, title in enumerate(SECTION_TITLES, start=1):
        sf = eval_result.sections_feedback.get(title)
        badge_status = "🟢 Excelente" if sf and sf.status == "excelente" else ("🟡 Adecuado" if sf and sf.status == "adecuado" else "🔴 Requiere Atención")
        score_val = sf.score if sf else 0.0
        words_val = sf.word_count if sf else 0

        sec_col1, sec_col2 = st.columns([3, 1])
        with sec_col1:
            st.markdown(f"#### {index}. {title}")
        with sec_col2:
            st.caption(f"Estado: **{badge_status}** ({score_val:.0f} pts | {words_val} palabras)")


        sec_text = st.text_area(
            title,
            value=st.session_state.get(f"section_{index}", default_sections.get(title, "")),
            key=f"text_area_{index}",
            height=200,
            label_visibility="collapsed",
        )
        st.session_state[f"section_{index}"] = sec_text
        narrative_sections[title] = sec_text


        with st.expander(f"🔍 Auditoría y Alineación Financiera — {title}", expanded=False):
            if sf:
                exp_col1, exp_col2 = st.columns(2)
                with exp_col1:
                    st.markdown("**Verificaciones Aprobadas:**")
                    if sf.passed_checks:
                        for p in sf.passed_checks:
                            st.markdown(f"- 🟢 {p}")
                    else:
                        st.caption("Ninguna verificación superada aún.")
                with exp_col2:
                    st.markdown("**Observaciones & Inconsistencias:**")
                    if sf.critical_issues or sf.warnings:
                        for c in sf.critical_issues:
                            st.markdown(f"- 🔴 **Crítico:** {c}")
                        for w in sf.warnings:
                            st.markdown(f"- 🟡 **Advertencia:** {w}")
                    else:
                        st.markdown("- 🟢 *Sección completamente alineada.*")

            if st.button(
                f"⚡ Insertar/Alinear datos financieros en {title}",
                key=f"btn_align_sec_{index}",
                type="primary",
                width="stretch",
            ):
                default_sec = build_narrative_defaults(
                    inputs,
                    base,
                    legal_structure,
                    geographic_scope,
                    customer_focus,
                    purpose_statement,
                    business_context,
                )
                st.session_state["_align_section"] = index
                st.session_state[f"section_{index}"] = default_sec[title]
                st.rerun()
        st.divider()

    writing_feedback = build_writing_feedback(narrative_sections, inputs, base, st.session_state.get("mc_result"))
    st.markdown("#### Resumen global de revisión automática")
    if writing_feedback:
        for issue in writing_feedback:
            st.warning(issue)
    else:
        st.success("No se detectaron incoherencias en el plan. El documento está listo para su exportación.")


with tab_onepager:
    st.subheader("OnePager Ejecutivo — Investment Teaser")
    st.caption("Personalice la propuesta de valor, los 4 cuadrantes ejecutivos y visualice en tiempo real el documento de 1 sola página para inversores y entidades financieras.")

    one_col_left, one_col_right = st.columns([1, 1.25], gap="large")

    with one_col_left:
        st.markdown("#### ⚙️ Personalización del Documento")

        def _on_onepager_theme_change():
            st.session_state["onepager_theme"] = st.session_state["tab_theme_select"]

        selected_theme = st.selectbox(
            "Sector / Plantilla temática",
            ONEPAGER_THEME_OPTIONS,
            index=ONEPAGER_THEME_OPTIONS.index(st.session_state.get("onepager_theme", ONEPAGER_THEME_OPTIONS[0]))
            if st.session_state.get("onepager_theme") in ONEPAGER_THEME_OPTIONS else 0,
            key="tab_theme_select",
            on_change=_on_onepager_theme_change,
        )


        sync_btn_col1, sync_btn_col2 = st.columns(2)
        with sync_btn_col1:
            if st.button("🔄 Aplicar plantilla del sector", width="stretch", key="btn_apply_theme_in_tab"):
                for widget_key in ONEPAGER_WIDGETS.values():
                    st.session_state.pop(widget_key, None)
                preset = ONEPAGER_PRESETS.get(selected_theme, ONEPAGER_PRESETS[ONEPAGER_THEME_OPTIONS[0]])
                st.session_state["onepager_headline"] = preset["headline"]
                st.session_state["onepager_subheadline"] = preset["subheadline"]
                st.session_state["onepager_slogan"] = preset["slogan"]
                st.session_state["onepager_quote"] = preset["quote"]
                st.session_state["onepager_value_title"] = preset["value_title"]
                st.session_state["onepager_opportunity_title"] = preset["opportunity_title"]
                st.session_state["onepager_market_title"] = preset["market_title"]
                st.session_state["onepager_pricing_title"] = preset["pricing_title"]
                st.rerun()
        with sync_btn_col2:
            if st.button("📋 Sincronizar con Perfil", width="stretch", key="btn_sync_profile_in_tab"):
                refreshed_context = get_business_context()
                refreshed_onepager = build_onepager_defaults(
                    company_name,
                    geographic_scope,
                    customer_focus,
                    purpose_statement,
                    inputs,
                    base,
                    refreshed_context,
                )
                seed_onepager_state(refreshed_onepager, overwrite=True)
                st.rerun()

        with st.expander("1. Cabecera e Identidad de Marca", expanded=True):
            st.session_state["onepager_brand_name"] = st.text_input(
                "Nombre visible de la Marca",
                value=st.session_state.get("onepager_brand_name", company_name),
                key="tab_brand_name",
            )
            st.session_state["onepager_headline"] = st.text_input(
                "Titular principal",
                value=st.session_state.get("onepager_headline", ""),
                key="tab_headline",
            )
            st.session_state["onepager_subheadline"] = st.text_input(
                "Subtítulo de la propuesta",
                value=st.session_state.get("onepager_subheadline", ""),
                key="tab_subheadline",
            )
            st.session_state["onepager_slogan"] = st.text_input(
                "Eslogan o Tagline comercial",
                value=st.session_state.get("onepager_slogan", ""),
                key="tab_slogan",
            )
            st.session_state["onepager_quote"] = st.text_area(
                "Frase destacada / Cita",
                value=st.session_state.get("onepager_quote", ""),
                height=70,
                key="tab_quote",
            )
            st.session_state["onepager_logo_path"] = st.text_input(
                "Ruta local del Logotipo (PNG/JPG)",
                value=st.session_state.get("onepager_logo_path", ""),
                help="Ruta local a un PNG o JPG en esta máquina.",
                key="tab_logo_path",
            )
            st.caption(f"Logo detectado: {image_hint(st.session_state['onepager_logo_path'])}")

        with st.expander("2. Cuadrante 1: Oportunidad & Propuesta de Valor", expanded=False):
            st.session_state["onepager_opportunity_title"] = st.text_input(
                "Título del Cuadrante 1",
                value=st.session_state.get("onepager_opportunity_title", "1. OPORTUNIDAD & PROPUESTA DE VALOR"),
                key="tab_opp_title",
            )
            st.session_state["onepager_opportunity_bullets"] = st.text_area(
                "Puntos clave de Oportunidad / Problema (un punto por línea)",
                value=st.session_state.get("onepager_opportunity_bullets", ""),
                height=100,
                key="tab_opp_bullets",
            )
            st.session_state["onepager_value_text"] = st.text_area(
                "Propuesta de Valor y Solución",
                value=st.session_state.get("onepager_value_text", ""),
                height=100,
                key="tab_val_text",
            )

        with st.expander("3. Cuadrante 2: Mercado & Modelo Comercial", expanded=False):
            st.session_state["onepager_market_title"] = st.text_input(
                "Título del Cuadrante 2",
                value=st.session_state.get("onepager_market_title", "2. MERCADO & MODELO COMERCIAL"),
                key="tab_mkt_title",
            )
            st.session_state["onepager_market_bullets"] = st.text_area(
                "Mercado objetivo y segmentación (un punto por línea)",
                value=st.session_state.get("onepager_market_bullets", ""),
                height=100,
                key="tab_mkt_bullets",
            )
            st.session_state["onepager_pricing_bullets"] = st.text_area(
                "Estrategia comercial y canales (un punto por línea)",
                value=st.session_state.get("onepager_pricing_bullets", ""),
                height=100,
                key="tab_prc_bullets",
            )

        with st.expander("4. Cuadrante 4: Uso de Fondos & Contacto Ejecutivo", expanded=False):
            contact_c1, contact_c2 = st.columns(2)
            with contact_c1:
                st.session_state["onepager_contact_name"] = st.text_input(
                    "Nombre de contacto",
                    value=st.session_state.get("onepager_contact_name", ""),
                    key="tab_contact_name",
                )
                st.session_state["onepager_contact_email"] = st.text_input(
                    "Correo electrónico",
                    value=st.session_state.get("onepager_contact_email", ""),
                    key="tab_contact_email",
                )
                st.session_state["onepager_contact_city"] = st.text_input(
                    "Ciudad / Cobertura",
                    value=st.session_state.get("onepager_contact_city", geographic_scope),
                    key="tab_contact_city",
                )
            with contact_c2:
                st.session_state["onepager_contact_role"] = st.text_input(
                    "Cargo",
                    value=st.session_state.get("onepager_contact_role", ""),
                    key="tab_contact_role",
                )
                st.session_state["onepager_contact_phone"] = st.text_input(
                    "Teléfono",
                    value=st.session_state.get("onepager_contact_phone", ""),
                    key="tab_contact_phone",
                )
                st.session_state["onepager_contact_website"] = st.text_input(
                    "Sitio Web / Enlace",
                    value=st.session_state.get("onepager_contact_website", ""),
                    key="tab_contact_web",
                )

    with one_col_right:
        st.markdown("#### 📄 Vista Previa en Tiempo Real")

        # Generar OnePager PDF con la configuración actual
        live_onepager_config = build_onepager_config(
            company_name,
            geographic_scope,
            customer_focus,
            purpose_statement,
            inputs,
            base,
            business_context,
        )
        live_onepager_bytes = exporters.create_onepager_report(
            inputs, base, narrative_sections, live_onepager_config
        )

        st.download_button(
            label="📥 Descargar OnePager PDF Actualizado",
            data=live_onepager_bytes,
            file_name=report_name("OnePager.pdf"),
            mime="application/pdf",
            width="stretch",
            key="btn_download_onepager_in_tab",
        )

        # Maqueta HTML/CSS ejecutiva directa
        theme_dict = exporters.ONEPAGER_THEMES.get(
            live_onepager_config["theme"],
            exporters.ONEPAGER_THEMES["Reciclaje Industrial"]
        )
        frame_rgb = f"rgb{theme_dict['frame']}"
        title_rgb = f"rgb{theme_dict['title']}"
        fill_rgb = f"rgb{theme_dict['panel_fill']}"
        border_rgb = f"rgb{theme_dict['panel_border']}"
        hl_fill_rgb = f"rgb{theme_dict['highlight_fill']}"

        top_products = base["annual_sales"].copy()
        top_products = top_products[top_products["Linea"] != "Totales"].head(3)
        prod_items_html = "".join(
            f'<div style="display:flex; justify-content:space-between; background:rgba(255,255,255,0.7); padding:4px 8px; border-radius:4px; margin-bottom:4px; font-size:12px; border:1px solid {border_rgb};">'
            f'<strong>{row["Linea"]}</strong><span>Ventas A1: {money(float(row["Año 1"]))}</span></div>'
            for _, row in top_products.iterrows()
        )

        html_mockup = f"""
        <div style="font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; background: #ffffff; color: #1e293b; border: 2px solid {border_rgb}; border-radius: 10px; padding: 18px; box-shadow: 0 10px 15px -3px rgba(0,0,0,0.08);">
            <!-- Header -->
            <div style="background: {frame_rgb}; color: white; padding: 16px 20px; border-radius: 8px; margin-bottom: 12px;">
                <div style="font-size: 11px; font-weight: 700; color: #facc15; letter-spacing: 0.05em; text-transform: uppercase;">GJVCORP | EXECUTIVE INVESTMENT TEASER</div>
                <div style="font-size: 24px; font-weight: 800; margin: 4px 0;">{live_onepager_config['brand_name']}</div>
                <div style="font-size: 13px; font-weight: 600; color: #e2e8f0;">{live_onepager_config['headline']}</div>
                <div style="font-size: 11px; color: #93c5fd; margin-top: 2px;">{live_onepager_config['slogan'] or live_onepager_config['subheadline']}</div>
            </div>

            <!-- KPI Ribbon -->
            <div style="display: grid; grid-template-columns: repeat(4, 1fr); gap: 8px; margin-bottom: 14px;">
                <div style="background: {fill_rgb}; border: 1px solid {border_rgb}; border-top: 3px solid {frame_rgb}; padding: 8px 10px; border-radius: 6px; text-align: center;">
                    <div style="font-size: 9px; font-weight: 700; color: {title_rgb}; text-transform: uppercase;">Inversión Total</div>
                    <div style="font-size: 14px; font-weight: 800; color: {frame_rgb}; margin: 2px 0;">{money(base['initial_funding_need'])}</div>
                    <div style="font-size: 9px; color: #64748b;">CAPEX + CT Inicial</div>
                </div>
                <div style="background: {fill_rgb}; border: 1px solid {border_rgb}; border-top: 3px solid {frame_rgb}; padding: 8px 10px; border-radius: 6px; text-align: center;">
                    <div style="font-size: 9px; font-weight: 700; color: {title_rgb}; text-transform: uppercase;">Aporte Propio</div>
                    <div style="font-size: 14px; font-weight: 800; color: {frame_rgb}; margin: 2px 0;">{money(base['equity_contribution'])}</div>
                    <div style="font-size: 9px; color: #64748b;">Deuda: {money(inputs.loan_amount)}</div>
                </div>
                <div style="background: {hl_fill_rgb}; border: 1px solid {border_rgb}; border-top: 3px solid {title_rgb}; padding: 8px 10px; border-radius: 6px; text-align: center;">
                    <div style="font-size: 9px; font-weight: 700; color: {title_rgb}; text-transform: uppercase;">VAN & Retorno</div>
                    <div style="font-size: 14px; font-weight: 800; color: {title_rgb}; margin: 2px 0;">{money(base['npv'])}</div>
                    <div style="font-size: 9px; font-weight: 600; color: {title_rgb};">TIR: {percentage(base['irr_annual'])}</div>
                </div>
                <div style="background: {fill_rgb}; border: 1px solid {border_rgb}; border-top: 3px solid {frame_rgb}; padding: 8px 10px; border-radius: 6px; text-align: center;">
                    <div style="font-size: 9px; font-weight: 700; color: {title_rgb}; text-transform: uppercase;">Payback & Margen</div>
                    <div style="font-size: 14px; font-weight: 800; color: {frame_rgb}; margin: 2px 0;">Año {base['payback_year'] or '> Horiz'}</div>
                    <div style="font-size: 9px; color: #64748b;">Margen: {percentage(base['contribution_margin_ratio'])}</div>
                </div>
            </div>

            <!-- 4 Quadrants Grid -->
            <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 12px;">
                <!-- Q1 -->
                <div style="border: 1px solid {border_rgb}; border-radius: 6px; overflow: hidden; background: #fafafa;">
                    <div style="background: {frame_rgb}; color: white; padding: 6px 10px; font-size: 11px; font-weight: 700; text-transform: uppercase;">{live_onepager_config['opportunity_title']}</div>
                    <div style="padding: 10px; font-size: 11.5px; line-height: 1.4;">
                        <div style="font-weight: 700; color: {title_rgb}; margin-bottom: 2px;">Problema & Solución:</div>
                        <p style="margin: 0 0 6px 0; color: #334155;">{live_onepager_config['value_box_text'] or 'Solución y propuesta de valor estructurada.'}</p>
                        <div style="font-style: italic; background: {fill_rgb}; border-left: 3px solid {frame_rgb}; padding: 4px 8px; border-radius: 4px; font-size: 10.5px; color: {title_rgb};">"{live_onepager_config['quote']}"</div>
                    </div>
                </div>

                <!-- Q2 -->
                <div style="border: 1px solid {border_rgb}; border-radius: 6px; overflow: hidden; background: #fafafa;">
                    <div style="background: {frame_rgb}; color: white; padding: 6px 10px; font-size: 11px; font-weight: 700; text-transform: uppercase;">{live_onepager_config['market_title']}</div>
                    <div style="padding: 10px; font-size: 11.5px;">
                        <div style="font-weight: 700; color: {title_rgb}; margin-bottom: 4px;">Líneas Clave Año 1:</div>
                        {prod_items_html}
                        <div style="font-size: 10.5px; color: #475569; margin-top: 6px;"><strong>Mercado:</strong> {geographic_scope}</div>
                    </div>
                </div>

                <!-- Q3 -->
                <div style="border: 1px solid {border_rgb}; border-radius: 6px; overflow: hidden; background: #fafafa;">
                    <div style="background: {frame_rgb}; color: white; padding: 6px 10px; font-size: 11px; font-weight: 700; text-transform: uppercase;">3. Desempeño Financiero</div>
                    <div style="padding: 10px; font-size: 11.5px;">
                        <div style="display:grid; grid-template-columns: 1fr 1fr; gap:6px; margin-bottom: 8px;">
                            <div style="background: white; padding: 4px 6px; border-radius: 4px; border: 1px solid #e2e8f0;">
                                <div style="font-size: 9px; color:#64748b;">Ventas A1:</div>
                                <div style="font-weight: 700; color:{frame_rgb};">{money(base['annual_revenue'])}</div>
                            </div>
                            <div style="background: white; padding: 4px 6px; border-radius: 4px; border: 1px solid #e2e8f0;">
                                <div style="font-size: 9px; color:#64748b;">EBITDA A1:</div>
                                <div style="font-weight: 700; color:{frame_rgb};">{money(base['annual_ebitda'])}</div>
                            </div>
                            <div style="background: white; padding: 4px 6px; border-radius: 4px; border: 1px solid #e2e8f0;">
                                <div style="font-size: 9px; color:#64748b;">Utilidad Neta A1:</div>
                                <div style="font-weight: 700; color:{frame_rgb};">{money(base['annual_net_income'])}</div>
                            </div>
                            <div style="background: white; padding: 4px 6px; border-radius: 4px; border: 1px solid #e2e8f0;">
                                <div style="font-size: 9px; color:#64748b;">Caja Final:</div>
                                <div style="font-weight: 700; color:{frame_rgb};">{money(base['ending_cash'])}</div>
                            </div>
                        </div>
                        <div style="background: {fill_rgb}; border: 1px solid {border_rgb}; padding: 6px; border-radius: 4px; font-size: 10px; color: {title_rgb};">
                            <strong>Punto de Equilibrio:</strong> {money(base['break_even_sales_monthly'])} / mes
                        </div>
                    </div>
                </div>

                <!-- Q4 -->
                <div style="border: 1px solid {border_rgb}; border-radius: 6px; overflow: hidden; background: #fafafa;">
                    <div style="background: {frame_rgb}; color: white; padding: 6px 10px; font-size: 11px; font-weight: 700; text-transform: uppercase;">4. Fondos & Contacto</div>
                    <div style="padding: 10px; font-size: 11.5px;">
                        <div style="font-size: 11px; margin-bottom: 6px; color: #334155;">
                            <strong>Uso de Capital:</strong> {len(inputs.investment_items)} activos estructurados y equipo base de {len(inputs.team_roles)} cargos.
                        </div>
                        <div style="background: {hl_fill_rgb}; border: 1px solid {border_rgb}; border-radius: 6px; padding: 8px;">
                            <div style="font-weight: 800; color: {frame_rgb}; font-size: 12px;">{live_onepager_config['contact_name']} {f"- {live_onepager_config['contact_role']}" if live_onepager_config['contact_role'] else ""}</div>
                            <div style="font-size: 10.5px; color: #334155; margin-top: 2px;">{live_onepager_config['contact_email']} | {live_onepager_config['contact_phone']}</div>
                            <div style="font-size: 10px; color: #64748b;">{live_onepager_config['contact_city']} {f"| {live_onepager_config['contact_website']}" if live_onepager_config['contact_website'] else ""}</div>
                        </div>
                    </div>
                </div>
            </div>
        </div>
        """
        clean_html_mockup = "\n".join(line.strip() for line in html_mockup.splitlines())
        st.markdown(clean_html_mockup, unsafe_allow_html=True)

with tab_dashboard:
    st.subheader("Dashboard ejecutivo")

    dash_head_col1, dash_head_col2 = st.columns([2, 1])
    with dash_head_col1:
        top_col1, top_col2, top_col3 = st.columns(3)
        top_col1.metric("VAN", money(base["npv"]))
        top_col2.metric("Caja final del plan", money(base["ending_cash"]))
        top_col3.metric("Payback", f"Año {base['payback_year']}" if base["payback_year"] else "Más de horizonte")
    with dash_head_col2:
        chart_view_mode = st.radio(
            "Modo de gráficos:",
            ["🧊 3D Interactivo", "📊 2D Estándar"],
            horizontal=True,
            key="dashboard_chart_view_mode",
        )

    chart_col1, chart_col2 = st.columns(2)

    if chart_view_mode == "🧊 3D Interactivo":
        with chart_col1:
            fig_sales_3d = build_3d_sales_chart(base["annual_sales"])
            st.plotly_chart(fig_sales_3d, width="stretch", config={"displayModeBar": False})
        with chart_col2:
            fig_cash_3d = build_3d_cash_chart(scenarios, base)
            st.plotly_chart(fig_cash_3d, width="stretch", config={"displayModeBar": False})
    else:
        with chart_col1:
            sales_chart = base["annual_sales"].copy()
            sales_chart = sales_chart[sales_chart["Linea"] != "Totales"]
            sales_chart = sales_chart.melt(
                id_vars=["Linea", "Unidad", "IVA ventas", "IVA costos"],
                var_name="Año",
                value_name="Ventas",
            )
            fig_sales = px.bar(
                sales_chart,
                x="Año",
                y="Ventas",
                color="Linea",
                title="Ventas anuales por línea de negocio (Barras Agrupadas)",
                barmode="group",
            )
            fig_sales.update_yaxes(tickprefix="$ ", tickformat=",.0f")
            st.plotly_chart(fig_sales, width="stretch", config={"displayModeBar": False})

        with chart_col2:
            cash_chart = pd.DataFrame(
                {
                    "Año": base["annual_cash_flow"]["Año"],
                    "Escenario Base": base["annual_cash_flow"]["Cash-Flow acumulado"],
                    "Escenario Optimista": scenarios["Optimista"]["annual_cash_flow"]["Cash-Flow acumulado"],
                    "Escenario Pesimista": scenarios["Pesimista"]["annual_cash_flow"]["Cash-Flow acumulado"],
                }
            ).melt(id_vars="Año", var_name="Escenario", value_name="Caja acumulada")
            fig_cash = px.line(
                cash_chart,
                x="Año",
                y="Caja acumulada",
                color="Escenario",
                markers=True,
                title="Caja acumulada por escenario",
            )
            fig_cash.update_yaxes(tickprefix="$ ", tickformat=",.0f")
            st.plotly_chart(fig_cash, width="stretch", config={"displayModeBar": False})

    st.markdown("#### Comparación de escenarios")
    comparison_df = pd.DataFrame(
        [
            {
                "Escenario": name,
                "Ventas año 1": result["annual_revenue"],
                "EBITDA año 1": result["annual_ebitda"],
                "Utilidad año 1": result["annual_net_income"],
                "Caja final": result["ending_cash"],
                "VAN": result["npv"],
                "TIR anual": result["irr_annual"],
            }
            for name, result in scenarios.items()
        ]
    )
    st.dataframe(style_df(comparison_df), hide_index=True, width="stretch")
    excel_table_download(
        comparison_df,
        label="Descargar comparación en Excel",
        file_name="Comparacion_Escenarios.xlsx",
        key="download_comparison_excel",
    )

with tab_montecarlo:
    st.subheader("Simulación de Escenarios y Análisis de Riesgo")

    mc_head_col1, mc_head_col2 = st.columns([3, 2])
    with mc_head_col1:
        st.markdown(
            """
            <div style="background: linear-gradient(135deg, rgba(15, 23, 42, 0.95) 0%, rgba(30, 41, 59, 0.9) 100%); border: 1.5px solid #0284c7; border-left: 6px solid #38bdf8; border-radius: 12px; padding: 14px 20px; box-shadow: 0px 8px 24px rgba(2, 132, 199, 0.25); height: 205px; display: flex; flex-direction: column; justify-content: space-between; box-sizing: border-box;">
                <div>
                    <h4 style="color: #38bdf8; margin-top: 0; margin-bottom: 6px; font-size: 17.5px; font-weight: 700; display: flex; align-items: center; gap: 8px;">
                        🎲 Simulación de Escenarios y Análisis de Riesgo
                    </h4>
                    <p style="color: #e2e8f0; font-size: 13px; line-height: 1.45; margin-bottom: 8px;">
                        Ponemos a prueba tu plan ejecutando <b>5,000 cálculos automáticos</b>. Combinamos tus estimaciones de ventas y precios para evaluar la rentabilidad real de tu proyecto.
                    </p>
                </div>
                <ul style="color: #cbd5e1; font-size: 12.5px; line-height: 1.4; margin-bottom: 0; padding-left: 18px;">
                    <li><b>Probabilidad de Ganancia:</b> Porcentaje de escenarios que generan ganancias netas ($VAN > $0).</li>
                    <li><b>Resultados Pesimista vs. Optimista (P10 - P90):</b> Ganancia proyectada en el 10% más exigente y en el 10% más favorable.</li>
                    <li><b>Percentil 5 del VAN (VaR 95%):</b> en cerca del 5 % de las simulaciones el VAN quedó por debajo de este valor. No es una pérdida máxima garantizada.</li>
                </ul>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with mc_head_col2:
        mc_video_path = os.path.join("src", "assets", "videos", "montecarlo_explainer.mp4")
        if not os.path.exists(mc_video_path):
            mc_video_path = os.path.join("assets", "montecarlo_explainer.mp4")

        video_src_uri = ""
        if os.path.exists(mc_video_path):
            try:
                with open(mc_video_path, "rb") as vf:
                    mc_vbytes = vf.read()
                video_b64 = base64.b64encode(mc_vbytes).decode("utf-8")
                video_src_uri = f"data:video/mp4;base64,{video_b64}"
            except Exception:
                video_src_uri = ""

        video_html = f"""
        <!DOCTYPE html>
        <html>
        <head>
        <meta charset="utf-8">
        <style>
          * {{ box-sizing: border-box; margin: 0; padding: 0; }}
          body {{ background: transparent; font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; overflow: hidden; }}
          .video-card {{
            background: linear-gradient(135deg, #0f172a 0%, #1e293b 100%);
            border: 1.5px solid #334155;
            border-radius: 12px;
            box-shadow: 0px 10px 25px -5px rgba(0, 0, 0, 0.5), 0px 4px 10px -2px rgba(15, 23, 42, 0.6);
            position: relative;
            width: 100%;
            height: 205px;
            display: flex;
            align-items: center;
            justify-content: center;
            overflow: hidden;
          }}
          video {{
            display: block;
            width: 100%;
            height: 205px;
            object-fit: contain;
            border-radius: 12px;
          }}
          .mute-btn {{
            position: absolute;
            bottom: 10px;
            right: 10px;
            background: rgba(15, 23, 42, 0.85);
            color: #38bdf8;
            border: 1.5px solid #0284c7;
            border-radius: 20px;
            padding: 5px 12px;
            font-size: 11.5px;
            font-weight: 700;
            cursor: pointer;
            display: flex;
            align-items: center;
            gap: 5px;
            box-shadow: 0px 4px 12px rgba(0, 0, 0, 0.5);
            backdrop-filter: blur(6px);
            z-index: 10;
            user-select: none;
            transition: all 0.2s ease;
          }}
          .mute-btn:hover {{
            transform: scale(1.05);
            background: #0284c7;
            color: #ffffff;
          }}
        </style>
        </head>
        <body>
          <div class="video-card">
            <video id="mc_explainer_video" autoplay muted playsinline>
              <source src="{video_src_uri}" type="video/mp4">
              Su navegador no soporta reproducción directa.
            </video>
            <button class="mute-btn" id="mute_btn">
              <span id="mute_icon">🔇</span> <span id="mute_text">Silenciado</span>
            </button>
          </div>
          <script>
            const video = document.getElementById('mc_explainer_video');
            const btn = document.getElementById('mute_btn');
            const icon = document.getElementById('mute_icon');
            const text = document.getElementById('mute_text');

            let soundLoopCount = 0;
            const maxSoundLoops = 2;

            function setMutedState(isMuted) {{
              video.muted = isMuted;
              if (isMuted) {{
                icon.textContent = '🔇';
                text.textContent = 'Silenciado';
                btn.style.borderColor = '#0284c7';
                btn.style.color = '#38bdf8';
              }} else {{
                icon.textContent = '🔊';
                text.textContent = 'Sonido Activado';
                btn.style.borderColor = '#10b981';
                btn.style.color = '#34d399';
              }}
            }}

            video.addEventListener('ended', function() {{
              if (!video.muted) {{
                soundLoopCount++;
                if (soundLoopCount >= maxSoundLoops) {{
                  setMutedState(true);
                }}
              }}
              video.currentTime = 0;
              video.play().catch(function(err) {{ console.log(err); }});
            }});

            btn.addEventListener('click', function(e) {{
              e.preventDefault();
              if (video.muted) {{
                soundLoopCount = 0;
                setMutedState(false);
                video.volume = 1.0;
                video.play().catch(function(err) {{ console.log(err); }});
              }} else {{
                setMutedState(true);
              }}
            }});
          </script>
        </body>
        </html>
        """
        st.video(mc_video_path)

    ctrl_col1, ctrl_col2, ctrl_col3 = st.columns([2, 1, 1.3])
    with ctrl_col1:
        num_sim_iterations = st.slider(
            "Número de iteraciones aleatorias (máximo 5,000):",
            min_value=500,
            max_value=5000,
            value=5000,
            step=500,
            key="mc_sim_iterations_slider",
        )
    with ctrl_col2:
        st.markdown(
            """
            <style>
            /* La viñeta pertenece SOLO a la casilla de la semilla (clave `mc_seed_checkbox`).
               Antes estas reglas apuntaban a `div[data-testid="stCheckbox"]` sin acotar, así que el
               mensaje de la semilla aparecía al pasar el ratón por CUALQUIER otra casilla —por
               ejemplo la de EEFF NIIF— y además ocultaba el icono de ayuda de todas. */
            :is(.st-key-mc_seed_checkbox, div[data-testid="stElementContainer"]:has(input[aria-label="Semilla determinista (Seed 42)"])) [data-testid="stTooltipIcon"] {
                display: none !important;
            }

            :is(.st-key-mc_seed_checkbox, div[data-testid="stElementContainer"]:has(input[aria-label="Semilla determinista (Seed 42)"])) label {
                position: relative !important;
            }
            :is(.st-key-mc_seed_checkbox, div[data-testid="stElementContainer"]:has(input[aria-label="Semilla determinista (Seed 42)"])) label p {
                color: #38bdf8 !important;
                font-weight: 600 !important;
                text-decoration: underline dotted #0284c7 !important;
                cursor: pointer !important;
            }

            /* Posit / Viñeta emergente en HOVER puro al pasar el mouse por el texto */
            :is(.st-key-mc_seed_checkbox, div[data-testid="stElementContainer"]:has(input[aria-label="Semilla determinista (Seed 42)"])) label::after {
                content: "📌 ¿Qué significa?\\A La semilla determinista (Seed 42) congela la secuencia estocástica para que las 5,000 iteraciones produzcan métricas 100% idénticas en cada simulación (ideal para auditorías e informes bancarios).\\A\\A ❓ ¿Por qué desmarcarlo?\\A Desmárcala si deseas explorar fluctuaciones totalmente aleatorias en tiempo real al presionar 'Ejecutar Simulación Montecarlo'.";
                white-space: pre-wrap;
                position: absolute;
                bottom: 125%;
                left: -10px;
                width: 330px;
                background: linear-gradient(135deg, #0f172a 0%, #1e293b 100%);
                border: 1.5px solid #38bdf8;
                box-shadow: 0px 10px 30px rgba(56, 189, 248, 0.5);
                border-radius: 10px;
                color: #f8fafc;
                font-size: 0.82rem;
                font-weight: normal;
                line-height: 1.5;
                padding: 14px 16px;
                opacity: 0;
                visibility: hidden;
                transition: opacity 0.22s ease-in-out, transform 0.22s ease-in-out;
                transform: translateY(8px);
                pointer-events: none;
                z-index: 999999;
            }

            :is(.st-key-mc_seed_checkbox, div[data-testid="stElementContainer"]:has(input[aria-label="Semilla determinista (Seed 42)"])) label:hover::after {
                opacity: 1;
                visibility: visible;
                transform: translateY(0);
            }
            </style>
            """,
            unsafe_allow_html=True,
        )
        use_fixed_seed = st.checkbox(
            "Semilla determinista (Seed 42)",
            value=True,
            key="mc_seed_checkbox",
        )
    with ctrl_col3:
        st.write("")
        run_sim_btn = st.button(
            "🎲 Ejecutar Simulación Montecarlo",
            type="primary",
            width="stretch",
            key="btn_run_monte_carlo",
        )

    current_mc_signature = APP_VERSION_LABEL + ":" + str(build_monte_carlo_signature(inputs, num_sim_iterations, use_fixed_seed))
    invalidate_monte_carlo_cache(st.session_state, current_mc_signature)

    if "mc_result" not in st.session_state or run_sim_btn:
        seed_val = 42 if use_fixed_seed else None
        st.session_state["mc_result"] = finance.run_monte_carlo_simulation(inputs, iterations=num_sim_iterations, seed=seed_val)
        
        mc_res_calc: finance.MonteCarloResult = st.session_state["mc_result"]
        mc_metrics_payload = {
            "success_probability": mc_res_calc.success_probability,
            "p50_npv": mc_res_calc.p50_npv,
            "p10_npv": mc_res_calc.p10_npv,
            "p90_npv": mc_res_calc.p90_npv,
            "var_95_npv": mc_res_calc.var_95_npv,
            "p10_irr": mc_res_calc.p10_irr,
            "p50_irr": mc_res_calc.p50_irr,
            "p90_irr": mc_res_calc.p90_irr,
            "mean_npv": mc_res_calc.mean_npv,
            "iterations": mc_res_calc.iterations,
        }
        # Dictamen determinista e inmediato: el remoto se pide con el botón, para no gastar cuota
        # ni bloquear la interfaz al recalcular la simulación.
        st.session_state["mc_interp_res"] = ai_auditor.generate_monte_carlo_interpretation(
            mc_metrics_payload,
            company_name=inputs.company_name,
            solo_local=True,
        )

    mc_res: finance.MonteCarloResult = st.session_state["mc_result"]
    _mc_payload = {
        "success_probability": mc_res.success_probability,
        "p50_npv": mc_res.p50_npv,
        "p10_npv": mc_res.p10_npv,
        "p90_npv": mc_res.p90_npv,
        "var_95_npv": mc_res.var_95_npv,
        "p10_irr": mc_res.p10_irr,
        "p50_irr": mc_res.p50_irr,
        "p90_irr": mc_res.p90_irr,
        "mean_npv": mc_res.mean_npv,
        "iterations": mc_res.iterations,
    }
    mc_interp = st.session_state.get("mc_interp_res")
    if mc_interp is None:
        # Por omisión, dictamen determinista: inmediato y sin consumir cuota ni red.
        mc_interp = ai_auditor.generate_monte_carlo_interpretation(
            _mc_payload, company_name=inputs.company_name, solo_local=True
        )
    _pide_dictamen_ia = st.button(
        "🤖 Generar dictamen con IA (consume cuota de los proveedores gratuitos)",
        key="btn_mc_dictamen_ia",
        width="stretch",
    )
    if _pide_dictamen_ia and clic_repetido("dictamen_ia"):
        st.info(
            "El dictamen ya se está generando o se generó hace unos segundos. Espere antes de repetirlo."
        )
    elif _pide_dictamen_ia:
        with st.status(
            "Dictamen en curso · no hace falta volver a pulsar", expanded=True
        ) as _estado_dictamen:
            st.write("Consultando el proveedor gratuito (puede tardar varios minutos).")
            mc_interp = ai_auditor.generate_monte_carlo_interpretation(
                _mc_payload,
                company_name=inputs.company_name,
                model_id=st.session_state.get("ai_model_id", "auto"),
                usuario=st.session_state.get("ai_usuario", ""),
            )
        _estado_dictamen.update(label="Dictamen listo", state="complete", expanded=False)
        st.session_state["mc_interp_res"] = mc_interp

    # Botón de exportación a PDF colocado dentro de ctrl_col3 para tener idéntico ancho
    mc_interp_pdf_bytes = exporters.create_montecarlo_interpretation_pdf(
        inputs, base, mc_res, mc_interp, onepager_config
    )
    
    with ctrl_col3:
        st.download_button(
            label="🖨️ Descargar Informe MONTECARLO (PDF)",
            data=mc_interp_pdf_bytes,
            file_name=report_name("Montecarlo.pdf"),
            mime="application/pdf",
            width="stretch",
            key="btn_download_mc_interp_pdf_main",
        )

    st.divider()

    # LAYOUT DIVIDIDO PARA INTERPRETACIÓN DIRECTA (DOS COLUMNAS RESPONSIVAS)
    mc_col_left, mc_col_right = st.columns([1, 1])

    with mc_col_left:
        st.markdown(
            """
            <style>
            div[data-testid="stMetricValue"] {
                font-size: 1.3rem !important;
                font-weight: 700 !important;
                white-space: nowrap !important;
                overflow: visible !important;
            }
            div[data-testid="stMetricLabel"] {
                font-size: 0.82rem !important;
            }
            </style>
            """,
            unsafe_allow_html=True,
        )
        st.markdown("#### Resultados de la Simulación de Riesgo")

        mc_kpi_col1, mc_kpi_col2, mc_kpi_col3 = st.columns(3)
        mc_kpi_col1.metric("Probabilidad Ganancia", f"{mc_res.success_probability:.2f}%", help="Porcentaje de escenarios que generan ganancia (VAN > $0)")
        mc_kpi_col2.metric("VAN mediano (P50)", money(mc_res.p50_npv), help="Mediana de los VAN simulados. El valor esperado se estima con la media.")
        mc_kpi_col3.metric("VaR 95% (percentil 5 del VAN)", money(mc_res.var_95_npv), help="En el 5 % de las simulaciones el VAN resultó inferior a este valor. No es un límite de pérdida garantizado.")

        mc_sub_col1, mc_sub_col2 = st.columns(2)
        mc_sub_col1.metric("Pesimista (P10)", money(mc_res.p10_npv), help="Escenario exigente")
        mc_sub_col2.metric("Optimista (P90)", money(mc_res.p90_npv), help="Escenario favorable")

        fig_mc_hist = build_monte_carlo_histogram(mc_res)
        st.plotly_chart(fig_mc_hist, width="stretch", config={"displayModeBar": False})
        st.caption(
            "Cada trayectoria usa el flujo del proyecto antes de deuda, con inversiones, IVA, "
            "impuestos y capital de trabajo. Precios y cantidades se sortean de forma independiente. "
            f"VAN positivo en {int(np.count_nonzero(mc_res.npv_array > 0))} de {mc_res.iterations} simulaciones. "
            f"TIR calculable en {mc_res.valid_irr_count} de {mc_res.iterations} simulaciones. "
            "Los percentiles de VAN y TIR se calculan por separado."
        )

    with mc_col_right:
        st.markdown("#### 📊 Interpretación Ejecutiva del Análisis")
        show_ai_origin(mc_interp.get("metadata"), mc_interp.get("warning"))
        st.markdown(
            """
            <style>
            @keyframes mcFadeIn {
                0% { opacity: 0; transform: translateY(14px); }
                100% { opacity: 1; transform: translateY(0); }
            }
            .mc-interp-container {
                animation: mcFadeIn 0.65s cubic-bezier(0.16, 1, 0.3, 1) forwards;
                background: linear-gradient(135deg, rgba(15, 23, 42, 0.96) 0%, rgba(30, 41, 59, 0.92) 100%);
                border: 1.5px solid #0284c7;
                border-radius: 12px;
                padding: 20px 22px;
                box-shadow: 0px 10px 28px rgba(2, 132, 199, 0.22);
            }
            .mc-sec-badge {
                display: inline-block;
                background: rgba(2, 132, 199, 0.25);
                color: #38bdf8;
                border: 1px solid #0284c7;
                border-radius: 6px;
                padding: 4px 10px;
                font-size: 11.5px;
                font-weight: 700;
                margin-bottom: 8px;
            }
            .mc-sec-badge-green {
                background: rgba(16, 185, 129, 0.25);
                color: #34d399;
                border: 1px solid #10b981;
            }
            .mc-sec-badge-dark {
                background: rgba(99, 102, 241, 0.25);
                color: #a5b4fc;
                border: 1px solid #6366f1;
            }
            .mc-text-body {
                color: #e2e8f0;
                font-size: 13px;
                line-height: 1.55;
                margin-bottom: 16px;
            }
            </style>
            """,
            unsafe_allow_html=True,
        )

        sec1_clean, sec2_clean, sec3_clean = (
            escape_html(text).replace("\n", "<br>")
            for text in ai_auditor.montecarlo_sections(mc_interp)
        )

        st.markdown(
            f"""
            <div class="mc-interp-container">
                <div style="display: flex; align-items: center; justify-content: space-between; margin-bottom: 14px; border-bottom: 1px solid #334155; padding-bottom: 10px;">
                    <span style="color: #38bdf8; font-weight: 700; font-size: 14px;">🤖 Dictamen Financiero por IA ({mc_interp.get('metadata', {}).get('model_label') or mc_interp.get('metadata', {}).get('model', 'modelo configurado')})</span>
                    <span style="color: #94a3b8; font-size: 11px;">{('Respaldo local' if mc_interp.get('metadata', {}).get('source') == 'fallback_local' else 'En vivo')} • {mc_interp.get('metadata', {}).get('verdict', 'Nivel Bancario')}</span>
                </div>
                <div>
                    <span class="mc-sec-badge">📌 1. INDICADORES CLAVE DE RIESGO</span>
                    <p class="mc-text-body">{sec1_clean}</p>
                </div>
                <div>
                    <span class="mc-sec-badge mc-sec-badge-green">📈 2. DISTRIBUCIÓN DEL VAN Y ESCENARIOS</span>
                    <p class="mc-text-body">{sec2_clean}</p>
                </div>
                <div>
                    <span class="mc-sec-badge mc-sec-badge-dark">🏦 3. VEREDICTO PARA INVERSIONISTAS</span>
                    <p class="mc-text-body" style="margin-bottom: 0;">{sec3_clean}</p>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    # TABLA DE PERCENTILES EN ANCHO COMPLETO DE PANTALLA
    st.divider()
    st.markdown("#### Tabla Detallada de Escenarios y Proyecciones")
    percentiles_data = pd.DataFrame([
        {"Percentil": "P10 (Percentil inferior)", "VAN ($)": money(mc_res.p10_npv), "TIR (%)": percentage(mc_res.p10_irr)},
        {"Percentil": "P25 (Cuartil Inferior)", "VAN ($)": money(float(np.percentile(mc_res.npv_array, 25))), "TIR (%)": percentage(mc_res.irr_stat(25))},
        {"Percentil": "P50 (Mediana)", "VAN ($)": money(mc_res.p50_npv), "TIR (%)": percentage(mc_res.p50_irr)},
        {"Percentil": "P75 (Cuartil Superior)", "VAN ($)": money(float(np.percentile(mc_res.npv_array, 75))), "TIR (%)": percentage(mc_res.irr_stat(75))},
        {"Percentil": "P90 (Optimista - 10% más alto)", "VAN ($)": money(mc_res.p90_npv), "TIR (%)": percentage(mc_res.p90_irr)},
        {"Percentil": "Media aritmética (valor esperado)", "VAN ($)": money(mc_res.mean_npv), "TIR (%)": percentage(mc_res.irr_stat())},
        {"Percentil": "VaR 95% (percentil 5 del VAN)", "VAN ($)": money(mc_res.var_95_npv), "TIR (%)": percentage(mc_res.irr_stat(5))},
    ])
    st.dataframe(
        percentiles_data,
        hide_index=True,
        width="stretch",
        column_config={
            "Percentil": st.column_config.TextColumn("Percentil", width="large"),
            "VAN ($)": st.column_config.TextColumn("VAN ($)", width="medium"),
            "TIR (%)": st.column_config.TextColumn("TIR (%)", width="medium"),
        },
    )
    excel_table_download(
        percentiles_data,
        label="Descargar simulación Montecarlo en Excel",
        file_name="Montecarlo_Percentiles.xlsx",
        key="download_mc_percentiles_excel",
    )


with tab_reports:
    st.subheader("Estados financieros y exportación")

    table_options = {
        "Ventas anuales": base["annual_sales"],
        "Cuenta de resultados anual": base["annual_pnl"],
        "Costo patronal anual": base["annual_payroll"],
        "Liquidación IVA anual": base["annual_vat"],
        "Tesorería anual": base["annual_cash_flow"],
        "Balance": base["balance_sheet"],
        "Inversiones": base["investments"],
        "Financiación": base["funding_needs"],
        "P&L mensual año 1": base["monthly_pnl"],
        "Costo patronal mensual año 1": base["monthly_payroll"],
        "Liquidación IVA mensual año 1": base["monthly_vat"],
        "Tesorería mensual año 1": base["monthly_cash_flow"],
        "Amortización": base["amortization"],
    }
    selected_table = st.radio("Seleccione una tabla", list(table_options.keys()), horizontal=True)
    st.dataframe(style_df(table_options[selected_table]), hide_index=True, width="stretch", height=520)
    
    selected_file_name = {
        "Ventas anuales": "Ventas_Anuales",
        "Cuenta de resultados anual": "Resultados_Anuales",
        "Costo patronal anual": "Costo_Patronal_Anual",
        "Liquidación IVA anual": "IVA_Anual",
        "Tesorería anual": "Tesoreria_Anual",
        "Balance": "Balance",
        "Inversiones": "Inversiones",
        "Financiación": "Financiacion",
        "P&L mensual año 1": "Resultados_Mensuales_A1",
        "Costo patronal mensual año 1": "Costo_Patronal_Mensual_A1",
        "Liquidación IVA mensual año 1": "IVA_Mensual_A1",
        "Tesorería mensual año 1": "Tesoreria_Mensual_A1",
        "Amortización": "Amortizacion",
    }[selected_table]
    excel_table_download(
        table_options[selected_table],
        label=f"Descargar {selected_table} en Excel",
        file_name=f"{selected_file_name}.xlsx",
        key=f"download_selected_{selected_file_name}",
    )

    st.divider()
    st.markdown("#### EEFF proyectados — formato NIIF Supercias")
    _generar_niif = st.checkbox(
        "Generar los estados financieros proyectados (Supercias NIIF)",
        key="generar_eeff_niif",
        help="Solo se calculan cuando lo solicita: generarlos cuesta unos segundos.",
    )
    if not _generar_niif:
        st.caption(
            "Active la casilla para proyectar el Estado de Situación Financiera y el Estado de "
            "Resultado Integral con los códigos y el orden del formulario de la Superintendencia "
            "de Compañías, Valores y Seguros."
        )
    else:
        st.divider()
        # El encabezado de la sección ya se dibujó junto a la casilla: no se repite aquí.
        st.caption(
            "Estado de Situación Financiera y Estado de Resultado Integral proyectados con los códigos y "
            "las etiquetas del formulario de la Superintendencia de Compañías, Valores y Seguros. "
            "**El formulario informa un solo ejercicio: se presenta el Año 1.** La proyección de los "
            f"{inputs.years} años se conserva en las demás tablas del plan y en el Anexo Técnico-Financiero."
        )
        st.markdown("##### Datos de identificación del documento")
        st.caption(
            "Se imprimen en la cabecera de los dos documentos y en el nombre del archivo. "
            "Lo que deje vacío sale como «NO DISPONIBLE», igual que la dirección y la fecha de la junta."
        )
        niif_dato1, niif_dato2, niif_dato3 = st.columns([1.2, 1, 1])
        with niif_dato1:
            st.text_input("RUC", key="niif_ruc", placeholder="13 dígitos")
        with niif_dato2:
            st.text_input("Expediente SCVS", key="niif_expediente", placeholder="Número de expediente")
        with niif_dato3:
            st.text_input("Año del ejercicio", key="niif_anio", placeholder=str(_anio_sugerido()))

        niif_meta = {
            "ruc": st.session_state.get("niif_ruc", ""),
            "expediente": st.session_state.get("niif_expediente", ""),
            "anio": st.session_state.get("niif_anio", "") or str(_anio_sugerido()),
            # La dirección y la fecha de la junta no se recogen en el plan: el formato las imprime
            # como «NO DISPONIBLE», igual que hace la herramienta de referencia.
            "direccion": "",
            "fecha_junta": "",
        }
        niif_projection, _niif_excel_bytes = _niif_artifacts(
            _plan_signature(inputs), inputs, base
        )
        _niif_firma = _plan_signature(inputs)
        niif_col1, niif_col2, niif_col3 = st.columns(3)
        with niif_col1:
            st.metric(
                "Cuadre del formulario",
                "Correcto" if niif_projection["cuadre"]["ok"] else "Con diferencias",
                help=(
                    "Verifica activo = pasivo + patrimonio y la cadena completa de resultados. "
                    "Se comprueba en todos los años proyectados, aunque el formulario informe el Año 1."
                ),
            )
        with niif_col2:
            st.metric("Descuadre máximo", money(niif_projection["cuadre"]["descuadre_maximo"]))
        with niif_col3:
            st.metric(
                f"Cuentas con movimiento (Año {niif_projection['anio_informado']})",
                f"{len(niif_projection['esf_frame_con_movimiento'])} ESF · {len(niif_projection['eri_frame_con_movimiento'])} ERI",
            )

        niif_tab_esf, niif_tab_eri, niif_tab_cuadre = st.tabs(
            ["Estado de Situación Financiera", "Estado de Resultado Integral", "Cuadre y notas"]
        )
        with niif_tab_esf:
            st.dataframe(
                niif_projection["esf_frame_con_movimiento"],
                hide_index=True,
                width="stretch",
                height=420,
            )
        with niif_tab_eri:
            st.dataframe(
                niif_projection["eri_frame_con_movimiento"],
                hide_index=True,
                width="stretch",
                height=420,
            )
        with niif_tab_cuadre:
            st.dataframe(
                pd.DataFrame(niif_projection["checks"]),
                hide_index=True,
                width="stretch",
            )
            for _aviso in niif_projection["avisos"]:
                st.caption(f"• {_aviso}")

        st.markdown("##### Descargar los dos documentos")
        _balance_bytes = _niif_documento(
            _niif_firma, inputs, base, niif_projection, "balance", niif_meta
        )
        _resultado_bytes = _niif_documento(
            _niif_firma, inputs, base, niif_projection, "resultado", niif_meta
        )
        niif_dl1, niif_dl2, niif_dl3 = st.columns([1, 1, 1])
        with niif_dl1:
            st.download_button(
                label="Estado de Situación Financiera (PDF)",
                data=_balance_bytes,
                file_name=report_name("balance"),
                mime="application/pdf",
                width="stretch",
                key="download_btn_niif_balance",
            )
            st.caption("📑 Balance con los **376 casilleros** del formulario y la etiqueta PROYECCIÓN.")
        with niif_dl2:
            st.download_button(
                label="Estado de Resultado Integral (PDF)",
                data=_resultado_bytes,
                file_name=report_name("resultado"),
                mime="application/pdf",
                width="stretch",
                key="download_btn_niif_resultado",
            )
            st.caption("📑 Resultado con los **246 casilleros** del formulario y la etiqueta PROYECCIÓN.")
        with niif_dl3:
            st.download_button(
                label="EEFF NIIF (Excel)",
                data=_niif_excel_bytes,
                file_name=report_name("excel"),
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                width="stretch",
                key="download_btn_niif_excel",
            )
            st.caption("📊 **Estructura completa** del formulario para transcribir al portal.")
    st.divider()
    st.markdown("#### Descargas Ejecutivas & Contables")

    if "mc_result" not in st.session_state:
        st.session_state["mc_result"] = finance.run_monte_carlo_simulation(inputs, iterations=5000, seed=42)
    mc_res_download = st.session_state["mc_result"]

    onepager_bytes = exporters.create_onepager_report(inputs, base, narrative_sections, onepager_config)
    mc_onepager_bytes = exporters.create_montecarlo_onepager_report(
        inputs,
        base,
        mc_res_download,
        onepager_config,
        ai_interpretation=st.session_state.get("mc_interp_res"),
    )
    investment_report_bytes = exporters.create_investment_report_pdf(inputs, base, scenarios, narrative_sections, onepager_config)
    financial_annex_bytes = exporters.create_financial_annex_report(inputs, base, scenarios, narrative_sections, writing_feedback)
    excel_bytes = exporters.create_excel_report(inputs, base, scenarios, narrative_sections, writing_feedback)

    download_col1, download_col2, download_col3, download_col4, download_col5 = st.columns(5)
    with download_col1:
        st.download_button(
            label="OnePager (PDF)",
            data=onepager_bytes,
            file_name=report_name("OnePager.pdf"),
            mime="application/pdf",
            width="stretch",
            key="download_btn_onepager_pdf",
        )
        st.caption(
            "📌 **OnePager (1 Pág):** Resumen ejecutivo en 1 página."
        )
    with download_col2:
        st.download_button(
            label="Análisis Montecarlo (PDF)",
            data=mc_onepager_bytes,
            file_name=report_name("Montecarlo.pdf"),
            mime="application/pdf",
            width="stretch",
            key="download_btn_mc_onepager_pdf",
        )
        st.caption(
            "🎲 **Informe Montecarlo (PDF):** Reporte ejecutivo de interpretación por IA y análisis de riesgo con la distribución del VAN."
        )
    with download_col3:
        st.download_button(
            label="Investment Deck (PDF)",
            data=investment_report_bytes,
            file_name=report_name("Investment_Report.pdf"),
            mime="application/pdf",
            width="stretch",
            key="download_btn_investment_deck",
        )
        st.caption(
            "📄 **Investment Deck (20 Págs):** Presentación para inversores."
        )
    with download_col4:
        st.download_button(
            label="Anexo Financiero (PDF)",
            data=financial_annex_bytes,
            file_name=report_name("Anexo_Tecnico_Financiero.pdf"),
            mime="application/pdf",
            width="stretch",
            key="download_btn_financial_annex",
        )
        st.caption(
            "📑 **Anexo Contable:** Dossier técnico completo de 5 años."
        )
    with download_col5:
        st.download_button(
            label="Modelo Completo (Excel)",
            data=excel_bytes,
            file_name=report_name("Plan_Negocios.xlsx"),
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            width="stretch",
            key="download_btn_excel_report",
        )
        st.caption(
            "📊 **Modelo Excel (.xlsx):** Libro multi-pestaña con las tablas calculadas del modelo "
            "(resultados, no fórmulas editables)."
        )


# Construir la descarga después de procesar todos los editores.
with draft_slot.container():
    export_snapshot = collect_draft()
    st.download_button(
        "Guardar borrador en mi equipo",
        data=json.dumps(export_snapshot, ensure_ascii=False, indent=2),
        file_name=report_name("BusinessPlan.json"),
        mime="application/json",
        width="stretch",
        key="draft_export_button",
    )
