"""Proyección de estados financieros en el formato NIIF de la Superintendencia de Compañías (SCVS).

Traduce el resultado de `finance.calculate_scenario` a las cuentas oficiales del formulario
`SCV.NIIF` — Estado de Situación Financiera (ESF) y Estado de Resultado Integral (ERI) —
respetando código, etiqueta y orden físico del formulario.

Reglas de mapeo (explícitas y verificables):

- Sólo se asignan importes a cuentas **hoja**; los subtotales y totales se calculan sumando los
  hijos según la jerarquía del catálogo, de modo que el formulario sea internamente consistente.
- El inventario del motor se interpreta como **materia prima** (``1010301``) y su variación se
  refleja en el costo de ventas (``5010105`` inventario inicial, ``5010106`` compras netas locales,
  ``5010108`` menos inventario final), de forma que ``50101`` coincida con el costo de ventas.
- La depreciación se abre por clase de propiedad, planta y equipo según la clasificación de cada
  inversión; los intangibles se reportan en ``1020403`` con su amortización acumulada en ``1020405``.
- La nómina se registra en gastos administrativos (``5020201`` sueldos y ``5020202`` aportes y
  beneficios) porque el motor no distingue mano de obra directa de indirecta.
- La participación de trabajadores y el impuesto a la renta se liquidan en el mismo ejercicio en que
  se devengan, por lo que no generan pasivo al cierre (``2010702`` y ``2010705`` quedan en cero).
- Los resultados acumulados del balance incluyen el resultado del ejercicio; el formulario los separa
  en ``306`` (ejercicios anteriores) y ``307`` (ejercicio actual).
- Una proyección **no** es una presentación oficial: ver ``legal_constraints.PROJECTION_NOTICE``.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Iterable

import pandas as pd

from finance import BusinessInputs

NIIF_DIR = Path(__file__).resolve().parent / "assets" / "niif"
ESF_CATALOG_PATH = NIIF_DIR / "supercias_catalogo_esf.json"
ERI_CATALOG_PATH = NIIF_DIR / "supercias_catalogo_eri.json"
CLASSIFICATION_PATH = NIIF_DIR / "niif_clasificacion.json"

# Cuentas hoja del ESF alimentadas por el balance del motor.
ESF_LEAF_MAP: dict[str, str] = {
    "Tesorería": "1010103",
    "Clientes": "10102050201",
    "Inventario": "1010301",
    "Crédito tributario IVA": "1010501",
    "Proveedores": "201030102",
    "Deuda corto plazo": "2010401",
    "IVA por pagar": "2010701",
    "IESS por pagar": "2010703",
    "Deuda largo plazo": "202020101",
    "Capital": "30101",
    "Reservas": "30401",
}

CUENTA_VENTA_BIENES = "40101"
CUENTA_SERVICIOS = "4010204"
CUENTA_INTANGIBLE = "1020403"
CUENTA_AMORTIZACION_INTANGIBLE = "1020405"
CUENTA_DEPRECIACION_ACUMULADA = "1020112"
CUENTA_SUELDOS = "5020201"
CUENTA_APORTES = "5020202"
CUENTA_DEPRECIACION_GASTO = "502022101"
CUENTA_INTERESES = "502030101"
CUENTA_INVENTARIO_INICIAL = "5010105"
CUENTA_COMPRAS_MATERIA_PRIMA = "5010106"
CUENTA_INVENTARIO_FINAL = "5010108"

# El formulario de la Superintendencia se presenta por **un solo ejercicio**: la proyección se
# informa con el Año 1, aunque el motor calcule y valide todos los años del horizonte.
ANIO_INFORMADO = 1

AVISOS_METODOLOGICOS = (
    "El formulario informa un único ejercicio: se expone el Año 1. La proyección multi-anual del "
    "modelo se conserva en las demás tablas y en el Anexo Técnico-Financiero.",
    "El inventario del motor se reporta como materia prima (1010301) y su variación se refleja en "
    "el costo de ventas (5010105, 5010106 y 5010108).",
    "La nómina completa se reporta en gastos administrativos (5020201 y 5020202): el motor no "
    "distingue mano de obra directa de indirecta.",
    "La participación de trabajadores y el impuesto a la renta se liquidan en el mismo ejercicio, por "
    "lo que 2010702 y 2010705 quedan en cero.",
    "La clasificación de inversiones y gastos proviene de assets/niif/niif_clasificacion.json y es "
    "editable sin tocar código.",
)


def _load_json(path: Path) -> dict[str, Any] | None:
    if not path.exists():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None


def load_catalog(kind: str) -> list[dict[str, Any]]:
    """Devuelve las cuentas del catálogo oficial en su orden físico."""
    path = ESF_CATALOG_PATH if kind == "esf" else ERI_CATALOG_PATH
    payload = _load_json(path)
    if not payload or "accounts" not in payload:
        raise FileNotFoundError(
            f"No se encontró el catálogo NIIF '{kind}' en {path}. "
            "Ejecute assets/niif/build_supercias_catalog.py para regenerarlo."
        )
    return list(payload["accounts"])


def load_classification() -> dict[str, Any]:
    """Carga las reglas de clasificación; si el archivo no existe usa reglas mínimas."""
    payload = _load_json(CLASSIFICATION_PATH)
    if payload:
        return payload
    return {
        "productos": {"reglas": [], "por_defecto": "bien"},
        "inversiones": {"reglas": [], "por_defecto": {"niif_code": "1020110", "clase": "otros_ppe"}},
        "gastos": {"reglas": [], "por_defecto": "5020229"},
    }


def _first_match(name: str, rules: Iterable[dict[str, Any]]) -> dict[str, Any] | None:
    lowered = (name or "").lower()
    for rule in rules:
        for word in rule.get("palabras", []):
            if str(word).lower() in lowered:
                return rule
    return None


def classify_product(name: str, unit_of_measure: str, classification: dict[str, Any]) -> str:
    """Devuelve 'bien' o 'servicio' para una línea de negocio."""
    section = classification.get("productos", {})
    rules = section.get("reglas", [])
    rule = _first_match(name, rules) or _first_match(unit_of_measure, rules)
    if rule is not None:
        return str(rule.get("naturaleza", section.get("por_defecto", "bien")))
    return str(section.get("por_defecto", "bien"))


def classify_investment(name: str, classification: dict[str, Any]) -> tuple[str, str]:
    """Devuelve (código NIIF, clase) para una inversión."""
    section = classification.get("inversiones", {})
    rule = _first_match(name, section.get("reglas", [])) or section.get("por_defecto", {}) or {}
    return str(rule.get("niif_code", "1020110")), str(rule.get("clase", "otros_ppe"))


def classify_expense(name: str, classification: dict[str, Any]) -> str:
    """Devuelve el código NIIF del gasto operativo."""
    section = classification.get("gastos", {})
    rule = _first_match(name, section.get("reglas", []))
    if rule is None:
        return str(section.get("por_defecto", "5020229"))
    return str(rule.get("niif_code", section.get("por_defecto", "5020229")))


def build_niif_statements(
    inputs: BusinessInputs,
    result: dict[str, Any],
    classification: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Construye el ESF y el ERI proyectados, año por año, en el formato oficial."""
    classification = classification or load_classification()
    years = list(range(1, inputs.years + 1))
    balance = result["balance_sheet"].set_index("Año")
    pnl = result["annual_pnl"].set_index("Año")
    payroll = result["annual_payroll"].set_index("Año")
    sales = result["annual_sales"]

    esf: dict[str, dict[int, float]] = {}
    eri: dict[str, dict[int, float]] = {}
    trazas: list[dict[str, str]] = []
    vistos: set[tuple[str, str]] = set()

    def trazar(tipo: str, concepto: str, destino: str) -> None:
        key = (tipo, concepto)
        if key in vistos:
            return
        vistos.add(key)
        trazas.append({"tipo": tipo, "concepto": concepto, "destino": destino})

    def add(target: dict[str, dict[int, float]], code: str, year: int, value: float) -> None:
        series = target.setdefault(code, {y: 0.0 for y in years})
        series[year] += float(value)

    # ------------------------------------------------------------------ PP&E
    # El valor de cada año es el BRUTO y la DEPRECIACIÓN ACUMULADA a esa fecha; para lograrlo se
    # recorren los años en orden manteniendo acumuladores, igual que el motor de cálculo.
    activos: list[dict[str, float | int | str | bool]] = []
    for item in inputs.investment_items:
        code, clase = classify_investment(item.name, classification)
        trazar("inversión", item.name, f"{code} · {clase}")
        useful_life = max(int(item.useful_life_years), 1)
        activos.append(
            {
                "code": code,
                "intangible": code == CUENTA_INTANGIBLE,
                "amount": float(item.amount),
                "annual": float(item.amount) / useful_life,
                "acquired": int(item.year_acquired),
                "last": min(inputs.years, int(item.year_acquired) + useful_life - 1),
            }
        )

    bruto_por_clase: dict[str, float] = {}
    depreciacion_por_clase: dict[str, float] = {}
    bruto_intangible = 0.0
    amortizacion_intangible = 0.0

    for year in years:
        for activo in activos:
            if activo["acquired"] == year:
                if activo["intangible"]:
                    bruto_intangible += float(activo["amount"])
                else:
                    clave = str(activo["code"])
                    bruto_por_clase[clave] = bruto_por_clase.get(clave, 0.0) + float(activo["amount"])
            if activo["acquired"] <= year <= activo["last"]:
                if activo["intangible"]:
                    amortizacion_intangible += float(activo["annual"])
                else:
                    clave = str(activo["code"])
                    depreciacion_por_clase[clave] = depreciacion_por_clase.get(clave, 0.0) + float(
                        activo["annual"]
                    )
        for clave, bruto in bruto_por_clase.items():
            add(esf, clave, year, bruto)
        add(esf, CUENTA_DEPRECIACION_ACUMULADA, year, -sum(depreciacion_por_clase.values()))
        add(esf, CUENTA_INTANGIBLE, year, bruto_intangible)
        add(esf, CUENTA_AMORTIZACION_INTANGIBLE, year, -amortizacion_intangible)

    # --------------------------------------------------------------- balance
    for year in years:
        row = balance.loc[year]
        for column, code in ESF_LEAF_MAP.items():
            add(esf, code, year, float(row.get(column, 0.0)))
        resultado_ejercicio = float(pnl.loc[year, "Beneficio después de impuestos"])
        acumulados_previos = float(row.get("Resultados acumulados", 0.0)) - resultado_ejercicio
        add(esf, "30601" if acumulados_previos >= 0 else "30602", year, acumulados_previos)
        add(esf, "30701" if resultado_ejercicio >= 0 else "30702", year, resultado_ejercicio)

    # ------------------------------------------------------------------- ERI
    for _, row in sales.iterrows():
        line_name = str(row["Linea"])
        if line_name == "Totales":
            continue
        naturaleza = classify_product(line_name, str(row.get("Unidad", "")), classification)
        code = CUENTA_VENTA_BIENES if naturaleza == "bien" else CUENTA_SERVICIOS
        trazar("producto", line_name, f"{code} · {naturaleza}")
        for year in years:
            add(eri, code, year, float(row[f"Año {year}"]))

    for item in inputs.expense_items:
        trazar("gasto", item.name, classify_expense(item.name, classification))

    inventario_previo = 0.0
    for year in years:
        cogs = float(pnl.loc[year, "Coste de ventas"])
        inventario_actual = float(balance.loc[year].get("Inventario", 0.0))
        add(eri, CUENTA_INVENTARIO_INICIAL, year, inventario_previo)
        add(eri, CUENTA_COMPRAS_MATERIA_PRIMA, year, cogs - inventario_previo + inventario_actual)
        add(eri, CUENTA_INVENTARIO_FINAL, year, -inventario_actual)
        inventario_previo = inventario_actual

        for item in inputs.expense_items:
            monto = (
                float(item.monthly_amount)
                * 12
                * (1 + float(item.annual_growth_rate)) ** (year - 1)
            )
            add(eri, classify_expense(item.name, classification), year, monto)

        add(eri, CUENTA_SUELDOS, year, float(payroll.loc[year, "Salarios base"]))
        add(
            eri,
            CUENTA_APORTES,
            year,
            float(payroll.loc[year, "Costo patronal total"]) - float(payroll.loc[year, "Salarios base"]),
        )
        add(eri, CUENTA_DEPRECIACION_GASTO, year, float(pnl.loc[year, "Amortizaciones"]))
        add(eri, CUENTA_INTERESES, year, float(pnl.loc[year, "Resultados financieros"]))
        add(eri, "601", year, float(pnl.loc[year, "Participación trabajadores (15%)"]))
        add(eri, "603", year, float(pnl.loc[year, "Impuestos"]))

    # ------------------------------------------- agregación y líneas de cierre
    esf_rows = _aggregate(load_catalog("esf"), esf, years)
    eri_rows = _aggregate(load_catalog("eri"), eri, years)
    _fill_eri_results(eri_rows, years)

    checks = validate_niif(esf_rows, eri_rows, years)

    return {
        "years": years,
        "esf": esf_rows,
        "eri": eri_rows,
        "checks": checks,
        "clasificacion": trazas,
        "avisos": list(AVISOS_METODOLOGICOS),
        "cuadre": {
            "descuadre_maximo": max(
                (abs(check["desviacion"]) for check in checks if check["codigo"] == "V3"),
                default=0.0,
            ),
            "ok": all(check["ok"] for check in checks),
        },
    }


def _aggregate(
    catalog: list[dict[str, Any]],
    values: dict[str, dict[int, float]],
    years: list[int],
) -> list[dict[str, Any]]:
    """Calcula los subtotales sumando los hijos y devuelve todas las cuentas en orden oficial.

    Nota de precisión: la suma se hace con la precisión completa del motor y cada casillero se
    redondea al imprimirse. Por eso la suma de lo impreso puede diferir un centavo de un total
    impreso (medido: el activo quedaba 0,01 sobre pasivo + patrimonio). Agregar desde los valores ya
    redondeados se probó y **rompe otras dos identidades validadas** —307 frente a 707 y una
    validación V—, así que se mantiene el cálculo exacto; la reconciliación de centavos es una
    decisión contable pendiente (ver CHANGELOG v0.80).
    """
    children: dict[str, list[str]] = {}
    for row in catalog:
        parent = row.get("parent") or ""
        if parent:
            children.setdefault(parent, []).append(row["code"])

    explicit = set(values)
    for row in sorted(catalog, key=lambda item: len(item["code"]), reverse=True):
        code = row["code"]
        kids = children.get(code)
        if kids and code not in explicit:
            values[code] = {
                year: sum(values.get(child, {}).get(year, 0.0) for child in kids) for year in years
            }

    return [
        {
            "code": row["code"],
            "label": row["label"],
            "level": int(row.get("level", len(row["code"]))),
            "parent": row.get("parent") or "",
            "values": {year: float(values.get(row["code"], {}).get(year, 0.0)) for year in years},
        }
        for row in catalog
    ]


def _lookup(rows: list[dict[str, Any]]) -> dict[str, dict[int, float]]:
    return {row["code"]: row["values"] for row in rows}


def _fill_eri_results(eri_rows: list[dict[str, Any]], years: list[int]) -> None:
    """Completa las líneas de resultado del ERI a partir de las cuentas ya agregadas."""
    values = _lookup(eri_rows)

    def total(code: str, year: int) -> float:
        return float(values.get(code, {}).get(year, 0.0))

    results: dict[str, dict[int, float]] = {}
    for year in years:
        ganancia_bruta = total("401", year) - total("501", year)
        antes_participacion = ganancia_bruta + total("403", year) - total("502", year)
        antes_impuestos = antes_participacion - total("601", year)
        continuadas = antes_impuestos - total("603", year)
        results.setdefault("402", {})[year] = ganancia_bruta
        results.setdefault("600", {})[year] = antes_participacion
        results.setdefault("602", {})[year] = antes_impuestos
        results.setdefault("604", {})[year] = continuadas
        results.setdefault("605", {})[year] = 0.0
        results.setdefault("606", {})[year] = 0.0
        results.setdefault("607", {})[year] = continuadas
        results.setdefault("707", {})[year] = continuadas
        # Otro resultado integral: la proyección no incluye revaluaciones ni conversión de moneda.
        results.setdefault("800", {})[year] = 0.0
        results.setdefault("801", {})[year] = continuadas
        results.setdefault("80101", {})[year] = continuadas
        results.setdefault("80102", {})[year] = 0.0

    for row in eri_rows:
        if row["code"] in results:
            row["values"] = {year: float(results[row["code"]][year]) for year in years}


def validate_niif(
    esf_rows: list[dict[str, Any]],
    eri_rows: list[dict[str, Any]],
    years: list[int],
) -> list[dict[str, Any]]:
    """Verificaciones de integridad del formulario proyectado."""
    esf = _lookup(esf_rows)
    eri = _lookup(eri_rows)

    def e(code: str, year: int) -> float:
        return float(esf.get(code, {}).get(year, 0.0))

    def r(code: str, year: int) -> float:
        return float(eri.get(code, {}).get(year, 0.0))

    checks: list[dict[str, Any]] = []

    def add(code: str, descripcion: str, desviacion: float) -> None:
        checks.append(
            {
                "codigo": code,
                "descripcion": descripcion,
                "desviacion": float(desviacion),
                "ok": abs(desviacion) <= 0.01,
            }
        )

    add(
        "V1",
        "Activo corriente + no corriente = Activo total",
        max(abs(e("101", y) + e("102", y) - e("1", y)) for y in years),
    )
    add(
        "V2",
        "Pasivo corriente + no corriente = Pasivo total",
        max(abs(e("201", y) + e("202", y) - e("2", y)) for y in years),
    )
    add(
        "V3",
        "Activo total = Pasivo total + Patrimonio neto",
        max(abs(e("1", y) - (e("2", y) + e("3", y))) for y in years),
    )
    add(
        "V4",
        "Resultado del ejercicio (307) = Ganancia neta del periodo (707)",
        max(abs(e("307", y) - r("707", y)) for y in years),
    )
    add(
        "V5",
        "Ganancia bruta (402) = Ingresos (401) - Costo de ventas (501)",
        max(abs(r("402", y) - (r("401", y) - r("501", y))) for y in years),
    )
    add(
        "V6",
        "Resultado neto (707) = 402 + 403 - 502 - 601 - 603",
        max(
            abs(
                r("707", y)
                - (
                    r("402", y)
                    + r("403", y)
                    - r("502", y)
                    - r("601", y)
                    - r("603", y)
                    + r("606", y)
                    - r("605", y)
                )
            )
            for y in years
        ),
    )
    add(
        "V7",
        "Resultado integral total (801) = 707 + 800",
        max(abs(r("801", y) - (r("707", y) + r("800", y))) for y in years),
    )
    add(
        "V8",
        "Patrimonio neto = Capital + Reservas + Resultados acumulados + Resultado del ejercicio",
        max(abs(e("3", y) - (e("301", y) + e("304", y) + e("306", y) + e("307", y))) for y in years),
    )
    return checks


def statements_to_frame(
    rows: list[dict[str, Any]],
    years: list[int],
    only_with_values: bool = False,
) -> pd.DataFrame:
    """Convierte las cuentas en una tabla con una columna por año."""
    selected = rows
    if only_with_values:
        selected = [
            row for row in rows if any(abs(row["values"].get(year, 0.0)) > 0.004 for year in years)
        ]
    payload = [
        {
            "Código": row["code"],
            "Cuenta": row["label"],
            **{f"Año {year}": round(row["values"].get(year, 0.0), 2) for year in years},
        }
        for row in selected
    ]
    return pd.DataFrame(payload, columns=["Código", "Cuenta", *[f"Año {y}" for y in years]])


def build_projection(
    inputs: BusinessInputs,
    result: dict[str, Any],
    classification: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Construye la proyección y añade las tablas listas para interfaz y exportación.

    El motor proyecta y valida **todos** los años del horizonte (el cuadre se comprueba año por año),
    pero el formulario de la Superintendencia se presenta por **un solo ejercicio**: las tablas de
    informe —las que ve el usuario y las que salen en el PDF y el Excel— exponen únicamente el Año 1.
    """
    statements = build_niif_statements(inputs, result, classification)
    years = statements["years"]
    informados = [ANIO_INFORMADO] if ANIO_INFORMADO in years else list(years[:1])
    statements["anio_informado"] = informados[0]
    statements["anios_informados"] = informados

    # Salida del motor: todos los años (respaldo del cálculo y de las validaciones).
    statements["esf_frame"] = statements_to_frame(statements["esf"], years)
    statements["eri_frame"] = statements_to_frame(statements["eri"], years)

    # Salida del formulario: un único ejercicio.
    statements["esf_frame_formulario"] = statements_to_frame(statements["esf"], informados)
    statements["eri_frame_formulario"] = statements_to_frame(statements["eri"], informados)
    statements["esf_frame_con_movimiento"] = statements_to_frame(
        statements["esf"], informados, only_with_values=True
    )
    statements["eri_frame_con_movimiento"] = statements_to_frame(
        statements["eri"], informados, only_with_values=True
    )
    return statements
