from __future__ import annotations

import json
import time
from typing import Any, MutableMapping, cast

import numpy as np
import pandas as pd
import plotly.graph_objects as go

from finance import BusinessInputs, MonteCarloResult


def clic_repetido(
    estado: MutableMapping[str, Any],
    clave: str,
    segundos: float = 25.0,
    ahora: float | None = None,
) -> bool:
    """True si ese botón ya se pulsó hace menos de `segundos`.

    Evita que varios clics seguidos —mientras la pantalla sigue ocupada— lancen consultas
    duplicadas a los proveedores de IA y consuman cuota dos veces. La primera pulsación siempre
    devuelve False y registra el instante.
    """
    momento = time.time() if ahora is None else ahora
    marca = f"_ultimo_clic_{clave}"
    try:
        ultimo = float(estado.get(marca, 0.0) or 0.0)
    except (TypeError, ValueError):
        ultimo = 0.0
    if momento - ultimo < segundos:
        return True
    estado[marca] = momento
    return False


def auditoria_bloqueada(estado: str | None) -> bool:
    """El botón de auditoría se bloquea **solo** mientras hay una auditoría en curso.

    Regla explícita para no repetir el defecto de dejar el botón bloqueado después de terminar:
    cualquier estado terminal —o la ausencia de estado— lo habilita de nuevo, de modo que el
    usuario pueda relanzar la auditoría o cambiar de modelo cuando quiera.
    """
    return estado == "en_curso"


def descripcion_origen(metadata: dict | None) -> str:
    """Frase que identifica **qué modelo** produjo el análisis.

    El selector de la interfaz puede estar en "Auto (mejor disponible)", que es una intención, no
    un modelo: el proveedor real se conoce recién al responder la cadena de respaldo y queda en
    `metadata`. Esta frase informa el modelo y el proveedor efectivos, y distingue el respaldo
    determinista local de una respuesta en vivo.
    """
    datos = metadata or {}
    modelo = str(datos.get("model_label") or datos.get("model") or "modelo no identificado").strip()
    proveedor = str(datos.get("provider") or "proveedor no identificado").strip()
    # Las etiquetas del catálogo ya citan el proveedor ("GPT-OSS 120B — Groq"): no se repite.
    referencia = modelo if proveedor.lower() in modelo.lower() else f"{modelo} ({proveedor})"
    if datos.get("source") == "fallback_local":
        return (
            f"🧮 Análisis elaborado por {referencia}: "
            "ningún proveedor de IA respondió, no se consumió cuota."
        )
    if datos.get("source") == "ai":
        return f"🤖 Análisis elaborado por {referencia}, proveedor gratuito en vivo."
    # Sin dato de origen no se afirma que hubo una consulta en vivo.
    return f"Origen del análisis: {referencia}."


def money(value: Any) -> str:
    val = float(value) if value is not None else 0.0
    return f"$ {val:,.2f}"


def percentage(value: Any) -> str:
    val = float(value) if value is not None else 0.0
    return "No calculable" if not np.isfinite(val) else f"{val:.2%}"


def style_df(df: pd.DataFrame):
    numeric_columns = [column for column in df.columns if pd.api.types.is_numeric_dtype(df[column])]
    percentage_columns = [column for column in numeric_columns if "%" in column or "TIR" in column]
    currency_columns = [
        column for column in numeric_columns
        if column not in percentage_columns and column not in {"Año", "Mes", "Personas", "Vida útil (años)", "Año adquisición"}
    ]
    format_rules = {column: "$ {:,.2f}" for column in currency_columns}
    format_rules.update({column: "{:.2%}" for column in percentage_columns})
    format_rules.update({"Año": "{:.0f}", "Mes": "{:.0f}"})
    return df.style.format(cast(Any, format_rules), na_rep="No calculable")


def build_monte_carlo_signature(
    inputs: BusinessInputs,
    iterations: int,
    use_fixed_seed: bool,
) -> str:
    """Construye una firma estable del estado que alimenta la simulación Montecarlo."""
    return json.dumps(
        {
            "inputs": repr(inputs),
            "iterations": iterations,
            "seed": 42 if use_fixed_seed else None,
        },
        ensure_ascii=False,
        sort_keys=True,
    )


def monte_carlo_cache_is_stale(previous_signature: str | None, current_signature: str) -> bool:
    """Indica si el resultado Montecarlo almacenado corresponde a otro estado financiero."""
    return previous_signature != current_signature


def invalidate_monte_carlo_cache(session_state: dict[str, object], current_signature: str) -> bool:
    """Limpia resultados Montecarlo cuando cambia la firma de entradas."""
    previous_signature = cast(str | None, session_state.get("mc_result_signature"))
    if not monte_carlo_cache_is_stale(previous_signature, current_signature):
        return False
    session_state.pop("mc_result", None)
    session_state.pop("mc_interp_res", None)
    session_state["mc_result_signature"] = current_signature
    return True


def build_monte_carlo_histogram(mc_result: MonteCarloResult) -> go.Figure:
    """Construye el histograma Montecarlo con pérdida en rojo y ganancia en verde."""
    npv_data = mc_result.npv_array
    loss_data = npv_data[npv_data < 0]
    profit_data = npv_data[npv_data >= 0]

    fig = go.Figure()

    all_min = float(np.min(npv_data))
    all_max = float(np.max(npv_data))
    bin_size = (all_max - all_min) / 45 if all_max > all_min else 1000.0

    if len(loss_data) > 0:
        fig.add_trace(go.Histogram(
            x=loss_data,
            xbins=dict(start=all_min, end=0, size=bin_size),
            name="Zona de Pérdida (VAN < $0)",
            marker=dict(
                color="rgba(239, 68, 68, 0.65)",
                line=dict(color="#dc2626", width=1.5)
            ),
            hovertemplate="Intervalo VAN: %{x}<br>Iteraciones: %{y}<extra></extra>",
        ))

    if len(profit_data) > 0:
        fig.add_trace(go.Histogram(
            x=profit_data,
            xbins=dict(start=0, end=all_max, size=bin_size),
            name="Zona de Ganancia (VAN ≥ $0)",
            marker=dict(
                color="rgba(16, 185, 129, 0.75)",
                line=dict(color="#059669", width=1.5)
            ),
            hovertemplate="Intervalo VAN: %{x}<br>Iteraciones: %{y}<extra></extra>",
        ))

    fig.add_vline(x=0, line_dash="solid", line_color="#f87171", line_width=3, annotation_text="VAN = $0 (Punto Neutro)", annotation_position="top left", annotation_font=dict(color="#f87171", size=12))
    fig.add_vline(x=mc_result.p10_npv, line_dash="dash", line_color="#fbbf24", line_width=2, annotation_text=f"P10 (Pesimista): ${mc_result.p10_npv:,.0f}", annotation_position="top left", annotation_font=dict(color="#fbbf24", size=11))
    fig.add_vline(x=mc_result.p50_npv, line_dash="solid", line_color="#38bdf8", line_width=2.5, annotation_text=f"P50 (Mediana): ${mc_result.p50_npv:,.0f}", annotation_position="top right", annotation_font=dict(color="#38bdf8", size=12))
    fig.add_vline(x=mc_result.p90_npv, line_dash="dash", line_color="#34d399", line_width=2, annotation_text=f"P90 (Optimista): ${mc_result.p90_npv:,.0f}", annotation_position="top right", annotation_font=dict(color="#34d399", size=11))

    fig.update_layout(
        title=dict(
            text=f"Distribución Estocástica del VAN ({mc_result.iterations:,} Iteraciones Montecarlo)",
            font=dict(size=18, color="#f8fafc")
        ),
        barmode="overlay",
        paper_bgcolor="rgba(15, 23, 42, 0.85)",
        plot_bgcolor="rgba(15, 23, 42, 0.95)",
        xaxis=dict(
            title=dict(text="Valor Actual Neto (VAN en $)", font=dict(color="#e2e8f0")),
            tickprefix="$ ",
            gridcolor="rgba(148, 163, 184, 0.15)",
            zerolinecolor="#38bdf8",
            tickformat=",.0f",
            tickfont=dict(color="#cbd5e1")
        ),
        yaxis=dict(
            title=dict(text="Frecuencia (Iteraciones Simuladas)", font=dict(color="#e2e8f0")),
            gridcolor="rgba(148, 163, 184, 0.15)",
            tickfont=dict(color="#cbd5e1")
        ),
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="right",
            x=1,
            font=dict(color="#f8fafc")
        ),
        margin=dict(l=40, r=40, t=80, b=40),
        height=520,
    )
    return fig