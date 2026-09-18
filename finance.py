"""
Motor financiero del Plan de Negocios.

Convenciones principales
------------------------
- Horizonte configurable entre 3 y 7 anos.
- Estados anuales completos con detalle mensual para el primer ano.
- VAN y TIR: calculados sobre el flujo libre del proyecto antes de financiacion.
- Flujo de caja: incorpora capital, deuda y servicio de deuda.
- Balance: aproximacion operativa con cartera, inventario, cuentas por pagar y deuda.
"""

from __future__ import annotations

from dataclasses import dataclass
import re
from typing import Dict

import numpy as np
import numpy_financial as npf
import pandas as pd


@dataclass(frozen=True)
class ProductLine:
    name: str
    monthly_units: float
    unit_price: float
    unit_variable_cost: float
    # Proporción anual aplicada como (1 + tasa) ** (año - 1): 0.05 equivale a 5 %.
    annual_growth_rate: float
    unit_of_measure: str = "unidad"
    sales_vat_category: str = "IVA 15%"
    sales_vat_rate: float = 0.15
    input_vat_category: str = "IVA 15%"
    input_vat_rate: float = 0.15
    min_monthly_units: float = 0.0
    max_monthly_units: float = 0.0
    min_unit_price: float = 0.0
    max_unit_price: float = 0.0


@dataclass(frozen=True)
class TeamRole:
    role: str
    headcount: float
    monthly_cost: float
    # Proporción anual aplicada como (1 + tasa) ** (año - 1): 0.05 equivale a 5 %.
    annual_growth_rate: float
    reserve_fund_start_year: int = 2


@dataclass(frozen=True)
class ExpenseItem:
    name: str
    monthly_amount: float
    # Proporción anual aplicada como (1 + tasa) ** (año - 1): 0.05 equivale a 5 %.
    annual_growth_rate: float


@dataclass(frozen=True)
class InvestmentItem:
    name: str
    amount: float
    useful_life_years: int
    year_acquired: int = 1


@dataclass(frozen=True)
class BusinessInputs:
    company_name: str
    years: int
    loan_amount: float
    annual_interest_rate: float
    loan_term_months: int
    annual_discount_rate: float
    income_tax_rate: float
    collection_days: int
    inventory_days: int
    payable_days: int
    product_lines: tuple[ProductLine, ...]
    team_roles: tuple[TeamRole, ...]
    expense_items: tuple[ExpenseItem, ...]
    investment_items: tuple[InvestmentItem, ...]
    unified_basic_salary: float = 482.0
    annual_sbu_growth_rate: float = 0.03
    # IESS patronal puro. La interfaz usa 12.15 % (11.15 % IESS + 1 % SECAP/IECE).
    employer_iess_rate: float = 0.1115
    employee_iess_rate: float = 0.0945
    thirteenth_salary_rate: float = 1 / 12
    vacation_provision_rate: float = 1 / 24
    reserve_fund_rate: float = 1 / 12
    apply_ecuador_labor_benefits: bool = True
    # Participación de trabajadores sobre la utilidad antes de participación e impuesto a la renta.
    worker_profit_sharing_rate: float = 0.15
    # Apropiación anual de utilidades a reserva legal (no es gasto: reclasifica patrimonio).
    legal_reserve_rate: float = 0.10
    # Tope acumulado de la reserva legal como proporción del capital suscrito.
    legal_reserve_capital_cap_ratio: float = 0.20
    # Capital suscrito para el tope de reserva legal. Si es 0 se usa el aporte de capital calculado.
    subscribed_capital: float = 0.0
    vat_enabled: bool = True
    operating_expense_vat_rate: float = 0.15
    investment_vat_rate: float = 0.15
    operating_expense_vat_category: str = "IVA 15%"
    investment_vat_category: str = "IVA 15%"


def validate_inputs(inputs: BusinessInputs) -> list[str]:
    """Devuelve errores que impedirían producir estados financieros fiables."""
    errors: list[str] = []
    if not inputs.product_lines:
        errors.append("Debe existir al menos una línea de negocio.")
    for product in inputs.product_lines:
        if not product.unit_of_measure.strip():
            errors.append(f"La línea '{product.name}' debe tener una unidad de medida.")
        if product.monthly_units < 0 or product.unit_price < 0 or product.unit_variable_cost < 0:
            errors.append(f"La línea '{product.name}' contiene unidades, precio o costo negativos.")
        if product.annual_growth_rate <= -1:
            errors.append(f"El crecimiento de '{product.name}' debe ser mayor que -100%.")
        if not 0 <= product.sales_vat_rate <= 1 or not 0 <= product.input_vat_rate <= 1:
            errors.append(f"Las tasas de IVA de '{product.name}' deben estar entre 0% y 100%.")
    for role in inputs.team_roles:
        if role.headcount < 0 or role.monthly_cost < 0:
            errors.append(f"El rol '{role.role}' contiene personas o costo negativos.")
        if role.annual_growth_rate <= -1:
            errors.append(f"El crecimiento del rol '{role.role}' debe ser mayor que -100%.")
        if role.reserve_fund_start_year < 1:
            errors.append(f"El inicio del fondo de reserva de '{role.role}' debe ser al menos el año 1.")
    for expense in inputs.expense_items:
        if expense.monthly_amount < 0:
            errors.append(f"El gasto '{expense.name}' no puede ser negativo.")
        if expense.annual_growth_rate <= -1:
            errors.append(f"El crecimiento del gasto '{expense.name}' debe ser mayor que -100%.")
    for investment in inputs.investment_items:
        if investment.amount < 0:
            errors.append(f"La inversión '{investment.name}' no puede ser negativa.")
        if investment.useful_life_years < 1:
            errors.append(f"La vida útil de '{investment.name}' debe ser al menos un año.")
        if not 1 <= investment.year_acquired <= inputs.years:
            errors.append(
                f"El año de adquisición de '{investment.name}' debe estar entre 1 y {inputs.years}."
            )
    if inputs.unified_basic_salary < 0:
        errors.append("El salario básico unificado no puede ser negativo.")
    labor_rates = {
        "IESS patronal": inputs.employer_iess_rate,
        "IESS personal": inputs.employee_iess_rate,
        "décimo tercero": inputs.thirteenth_salary_rate,
        "vacaciones": inputs.vacation_provision_rate,
        "fondo de reserva": inputs.reserve_fund_rate,
    }
    for label, rate in labor_rates.items():
        if not 0 <= rate <= 1:
            errors.append(f"La tasa de {label} debe estar entre 0% y 100%.")
    for label, rate in {
        "participación de trabajadores": inputs.worker_profit_sharing_rate,
        "reserva legal": inputs.legal_reserve_rate,
        "tope de reserva legal sobre el capital": inputs.legal_reserve_capital_cap_ratio,
    }.items():
        if not 0 <= rate <= 1:
            errors.append(f"La tasa de {label} debe estar entre 0% y 100%.")
    if inputs.subscribed_capital < 0:
        errors.append("El capital suscrito no puede ser negativo.")
    for label, rate in {
        "IVA de gastos operativos": inputs.operating_expense_vat_rate,
        "IVA de inversiones": inputs.investment_vat_rate,
    }.items():
        if not 0 <= rate <= 1:
            errors.append(f"La tasa de {label} debe estar entre 0% y 100%.")
    return errors


def monthly_rate(annual_rate: float) -> float:
    """Convierte una tasa efectiva anual a tasa efectiva mensual."""
    if annual_rate <= -1:
        raise ValueError("La tasa anual debe ser mayor que -100%.")
    return (1 + annual_rate) ** (1 / 12) - 1


def _growth_factor(annual_growth_rate: float, year_number: int) -> float:
    """Factor acumulado de crecimiento.

    ``annual_growth_rate`` se expresa como proporción (0.05 = 5 %), igual que en las
    tablas de captura de la interfaz.
    """
    return (1 + annual_growth_rate) ** (year_number - 1)


def _safe_irr(cash_flows: list[float]) -> float:
    irr = float(npf.irr(cash_flows))
    return irr if np.isfinite(irr) else np.nan


def build_amortization_schedule(
    principal: float,
    annual_interest_rate: float,
    term_months: int,
) -> pd.DataFrame:
    """Genera una tabla de amortización bajo sistema francés."""
    columns = [
        "Mes",
        "Año",
        "Saldo inicial",
        "Cuota",
        "Interés",
        "Abono a capital",
        "Saldo final",
    ]

    if principal <= 0 or term_months <= 0:
        return pd.DataFrame(columns=columns)

    # La interfaz solicita una tasa efectiva anual; se convierte de forma
    # equivalente para que las doce capitalizaciones reproduzcan esa tasa.
    rate = monthly_rate(annual_interest_rate)
    if rate == 0:
        payment = principal / term_months
    else:
        payment = principal * (
            rate * (1 + rate) ** term_months
        ) / ((1 + rate) ** term_months - 1)

    rows = []
    balance = principal

    for month in range(1, term_months + 1):
        interest = balance * rate
        principal_payment = payment - interest
        ending_balance = max(balance - principal_payment, 0.0)

        if month == term_months:
            principal_payment = balance
            payment = principal_payment + interest
            ending_balance = 0.0

        rows.append(
            {
                "Mes": month,
                "Año": ((month - 1) // 12) + 1,
                "Saldo inicial": balance,
                "Cuota": payment,
                "Interés": interest,
                "Abono a capital": principal_payment,
                "Saldo final": ending_balance,
            }
        )
        balance = ending_balance

    return pd.DataFrame(rows, columns=columns)


def _build_annual_sales(
    inputs: BusinessInputs,
    revenue_multiplier: float,
) -> pd.DataFrame:
    columns = ["Linea", "Unidad", "IVA ventas", "IVA costos"] + [f"Año {year}" for year in range(1, inputs.years + 1)]
    rows: list[dict[str, float | str]] = []

    for product in inputs.product_lines:
        row: dict[str, float | str] = {
            "Linea": product.name,
            "Unidad": product.unit_of_measure,
            "IVA ventas": product.sales_vat_category,
            "IVA costos": product.input_vat_category,
        }
        for year in range(1, inputs.years + 1):
            units = product.monthly_units * 12 * _growth_factor(product.annual_growth_rate, year)
            row[f"Año {year}"] = units * product.unit_price * revenue_multiplier
        rows.append(row)

    total_row: dict[str, float | str] = {
        "Linea": "Totales",
        "Unidad": "-",
        "IVA ventas": "-",
        "IVA costos": "-",
    }
    for year in range(1, inputs.years + 1):
        total_row[f"Año {year}"] = sum(float(row[f"Año {year}"]) for row in rows)
    rows.append(total_row)

    return pd.DataFrame(rows, columns=columns)


def _build_investments_table(inputs: BusinessInputs) -> pd.DataFrame:
    rows = [
        {
            "Concepto": item.name,
            "Importe": item.amount,
            "Amortización": f"{item.useful_life_years} años",
            "Año adquisición": item.year_acquired,
        }
        for item in inputs.investment_items
    ]
    if not rows:
        return pd.DataFrame(columns=["Concepto", "Importe", "Amortización", "Año adquisición"])
    return pd.DataFrame(rows)


def _build_annual_depreciation(inputs: BusinessInputs) -> list[float]:
    depreciation = [0.0] * inputs.years
    for item in inputs.investment_items:
        annual_amount = item.amount / max(item.useful_life_years, 1)
        last_year = min(inputs.years, item.year_acquired + item.useful_life_years - 1)
        for year in range(item.year_acquired, last_year + 1):
            depreciation[year - 1] += annual_amount
    return depreciation


def _build_annual_payroll(inputs: BusinessInputs) -> pd.DataFrame:
    """Desglosa el costo patronal proyectado bajo parámetros laborales editables."""
    rows: list[dict[str, float | int]] = []
    opening_iess_payable = 0.0
    for year in range(1, inputs.years + 1):
        base_salary = sum(
            role.monthly_cost
            * role.headcount
            * 12
            * _growth_factor(role.annual_growth_rate, year)
            for role in inputs.team_roles
        )
        headcount = sum(role.headcount for role in inputs.team_roles)
        apply_benefits = inputs.apply_ecuador_labor_benefits
        employer_iess = base_salary * inputs.employer_iess_rate if apply_benefits else 0.0
        employee_iess = base_salary * inputs.employee_iess_rate if apply_benefits else 0.0
        thirteenth_salary = base_salary * inputs.thirteenth_salary_rate if apply_benefits else 0.0
        vacation_provision = base_salary * inputs.vacation_provision_rate if apply_benefits else 0.0
        sbu_year = inputs.unified_basic_salary * _growth_factor(
            inputs.annual_sbu_growth_rate, year
        )
        fourteenth_salary = headcount * sbu_year if apply_benefits else 0.0
        reserve_fund = sum(
            role.monthly_cost
            * role.headcount
            * 12
            * _growth_factor(role.annual_growth_rate, year)
            * inputs.reserve_fund_rate
            for role in inputs.team_roles
            if apply_benefits and year >= role.reserve_fund_start_year
        )
        total_employer_cost = (
            base_salary
            + employer_iess
            + thirteenth_salary
            + fourteenth_salary
            + vacation_provision
            + reserve_fund
        )
        closing_iess_payable = (employer_iess + employee_iess) / 12
        iess_paid = opening_iess_payable + employer_iess + employee_iess - closing_iess_payable
        labor_cash_payment = total_employer_cost + opening_iess_payable - closing_iess_payable
        rows.append(
            {
                "Año": year,
                "Personas": headcount,
                "Salarios base": base_salary,
                "IESS personal retenido": employee_iess,
                "Salario neto antes de IR": base_salary - employee_iess,
                "IESS patronal": employer_iess,
                "Décimo tercero": thirteenth_salary,
                "Décimo cuarto": fourteenth_salary,
                "Vacaciones": vacation_provision,
                "Fondo de reserva": reserve_fund,
                "Costo patronal total": total_employer_cost,
                "IESS pagado en el año": iess_paid,
                "IESS por pagar al cierre": closing_iess_payable,
                "Pago laboral de tesorería": labor_cash_payment,
            }
        )
        opening_iess_payable = closing_iess_payable
    return pd.DataFrame(rows)


def _build_vat_schedules(
    inputs: BusinessInputs,
    revenue_multiplier: float,
    annual_capex: dict[int, float],
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Liquida IVA mensual, arrastra crédito y paga la obligación al mes siguiente."""
    monthly_rows: list[dict[str, float | int]] = []
    previous_payable = 0.0
    credit_balance = 0.0

    for year in range(1, inputs.years + 1):
        growth_sales_vat = sum(
            product.monthly_units
            * product.unit_price
            * revenue_multiplier
            * _growth_factor(product.annual_growth_rate, year)
            * product.sales_vat_rate
            for product in inputs.product_lines
        ) if inputs.vat_enabled else 0.0
        variable_input_vat = sum(
            product.monthly_units
            * product.unit_variable_cost
            * revenue_multiplier
            * _growth_factor(product.annual_growth_rate, year)
            * product.input_vat_rate
            for product in inputs.product_lines
        ) if inputs.vat_enabled else 0.0
        opex_input_vat = sum(
            item.monthly_amount
            * _growth_factor(item.annual_growth_rate, year)
            * inputs.operating_expense_vat_rate
            for item in inputs.expense_items
        ) if inputs.vat_enabled else 0.0

        for month_of_year in range(1, 13):
            opening_credit = credit_balance
            output_vat = growth_sales_vat
            input_vat = variable_input_vat + opex_input_vat
            if month_of_year == 1 and inputs.vat_enabled:
                input_vat += annual_capex[year] * inputs.investment_vat_rate

            net_before_credit = output_vat - input_vat - opening_credit
            generated_payable = max(net_before_credit, 0.0)
            credit_balance = max(-net_before_credit, 0.0)
            paid = previous_payable
            previous_payable = generated_payable
            global_month = (year - 1) * 12 + month_of_year
            monthly_rows.append(
                {
                    "Mes global": global_month,
                    "Año": year,
                    "Mes": month_of_year,
                    "IVA ventas": output_vat,
                    "IVA compras / crédito generado": input_vat,
                    "Crédito inicial": opening_credit,
                    "IVA causado": generated_payable,
                    "IVA pagado": paid,
                    "IVA por pagar": generated_payable,
                    "Crédito tributario al cierre": credit_balance,
                }
            )

    monthly = pd.DataFrame(monthly_rows)
    annual_rows: list[dict[str, float | int]] = []
    for year in range(1, inputs.years + 1):
        year_rows = monthly[monthly["Año"] == year]
        annual_rows.append(
            {
                "Año": year,
                "IVA ventas": float(year_rows["IVA ventas"].sum()),
                "IVA compras / crédito generado": float(
                    year_rows["IVA compras / crédito generado"].sum()
                ),
                "IVA causado": float(year_rows["IVA causado"].sum()),
                "IVA pagado": float(year_rows["IVA pagado"].sum()),
                "IVA por pagar al cierre": float(year_rows.iloc[-1]["IVA por pagar"]),
                "Crédito tributario al cierre": float(
                    year_rows.iloc[-1]["Crédito tributario al cierre"]
                ),
            }
        )
    return pd.DataFrame(annual_rows), monthly[monthly["Año"] == 1].reset_index(drop=True)


def calculate_scenario(
    inputs: BusinessInputs,
    revenue_multiplier: float = 1.0,
) -> Dict[str, object]:
    """Calcula ventas, estados financieros, balance y KPIs para un escenario."""
    annual_sales = _build_annual_sales(inputs, revenue_multiplier)
    investments = _build_investments_table(inputs)
    annual_depreciation = _build_annual_depreciation(inputs)
    annual_payroll = _build_annual_payroll(inputs)
    payroll_year1 = annual_payroll.iloc[0]
    monthly_payroll_rows: list[dict[str, float | int]] = []
    previous_iess_generated = 0.0
    for month in range(1, 13):
        personal_iess_month = payroll_year1["IESS personal retenido"] / 12
        employer_iess_month = payroll_year1["IESS patronal"] / 12
        iess_generated = personal_iess_month + employer_iess_month
        iess_paid = previous_iess_generated
        other_benefits = (
            payroll_year1["Décimo tercero"]
            + payroll_year1["Décimo cuarto"]
            + payroll_year1["Vacaciones"]
            + payroll_year1["Fondo de reserva"]
        ) / 12
        net_salary = payroll_year1["Salario neto antes de IR"] / 12
        monthly_payroll_rows.append(
            {
                "Mes": month,
                "Personas": payroll_year1["Personas"],
                "Salarios base": payroll_year1["Salarios base"] / 12,
                "IESS personal retenido": personal_iess_month,
                "Salario neto antes de IR": net_salary,
                "IESS patronal": payroll_year1["IESS patronal"] / 12,
                "Décimo tercero": payroll_year1["Décimo tercero"] / 12,
                "Décimo cuarto": payroll_year1["Décimo cuarto"] / 12,
                "Vacaciones": payroll_year1["Vacaciones"] / 12,
                "Fondo de reserva": payroll_year1["Fondo de reserva"] / 12,
                "Costo patronal total": payroll_year1["Costo patronal total"] / 12,
                "IESS generado": iess_generated,
                "IESS pagado": iess_paid,
                "IESS por pagar": iess_generated,
                "Pago laboral de tesorería": net_salary + other_benefits + iess_paid,
            }
        )
        previous_iess_generated = iess_generated
    monthly_payroll = pd.DataFrame(monthly_payroll_rows)
    amortization = build_amortization_schedule(
        inputs.loan_amount,
        inputs.annual_interest_rate,
        inputs.loan_term_months,
    )

    annual_rows: list[dict[str, float | int]] = []
    annual_cash_rows: list[dict[str, float | int]] = []
    monthly_rows: list[dict[str, float | int]] = []
    monthly_cash_rows: list[dict[str, float | int]] = []

    cumulative_cash = 0.0
    project_cash_flows: list[float] = []
    previous_working_capital = 0.0
    previous_iess_payable = 0.0
    previous_vat_payable = 0.0
    previous_vat_credit = 0.0
    annual_capex = {
        year: sum(
            item.amount
            for item in inputs.investment_items
            if item.year_acquired == year
        )
        for year in range(1, inputs.years + 1)
    }
    initial_capex = float(annual_capex[1])
    annual_vat, monthly_vat = _build_vat_schedules(
        inputs, revenue_multiplier, annual_capex
    )
    initial_capex_vat = (
        initial_capex * inputs.investment_vat_rate if inputs.vat_enabled else 0.0
    )

    annual_interest = amortization.groupby("Año")["Interés"].sum().to_dict() if not amortization.empty else {}
    annual_principal = amortization.groupby("Año")["Abono a capital"].sum().to_dict() if not amortization.empty else {}

    monthly_interest_map = amortization.set_index("Mes")["Interés"].to_dict() if not amortization.empty else {}
    monthly_principal_map = amortization.set_index("Mes")["Abono a capital"].to_dict() if not amortization.empty else {}
    monthly_balance_map = amortization.set_index("Mes")["Saldo final"].to_dict() if not amortization.empty else {}

    first_year_revenue = float(annual_sales.loc[annual_sales["Linea"] == "Totales", "Año 1"].iloc[0])
    first_year_cogs = sum(
        product.monthly_units * 12 * product.unit_variable_cost * revenue_multiplier
        for product in inputs.product_lines
    )
    first_year_payroll = float(annual_payroll.iloc[0]["Costo patronal total"])
    first_year_opex = sum(item.monthly_amount * 12 for item in inputs.expense_items)

    first_year_receivables = first_year_revenue * inputs.collection_days / 365
    first_year_inventory = first_year_cogs * inputs.inventory_days / 365
    first_year_payables = first_year_cogs * inputs.payable_days / 365
    initial_working_capital = first_year_receivables + first_year_inventory - first_year_payables
    initial_funding_need = initial_capex + initial_capex_vat + initial_working_capital
    equity_contribution = max(initial_funding_need - inputs.loan_amount, 0.0)

    # Capital base del tope de reserva legal y acumulado de la apropiación anual.
    subscribed_capital = (
        inputs.subscribed_capital if inputs.subscribed_capital > 0 else equity_contribution
    )
    legal_reserve_cap = (
        subscribed_capital * inputs.legal_reserve_capital_cap_ratio
        if inputs.apply_ecuador_labor_benefits
        else 0.0
    )
    accumulated_legal_reserve = 0.0

    for year in range(1, inputs.years + 1):
        revenue = float(annual_sales.loc[annual_sales["Linea"] == "Totales", f"Año {year}"].iloc[0])
        cogs = sum(
            product.monthly_units
            * 12
            * _growth_factor(product.annual_growth_rate, year)
            * product.unit_variable_cost
            * revenue_multiplier
            for product in inputs.product_lines
        )
        payroll = float(
            annual_payroll.loc[annual_payroll["Año"] == year, "Costo patronal total"].iloc[0]
        )
        payroll_row = annual_payroll.loc[annual_payroll["Año"] == year].iloc[0]
        iess_payable = float(payroll_row["IESS por pagar al cierre"])
        payroll_liability_change = iess_payable - previous_iess_payable
        payroll_cash_payment = float(payroll_row["Pago laboral de tesorería"])
        vat_row = annual_vat.loc[annual_vat["Año"] == year].iloc[0]
        vat_payable = float(vat_row["IVA por pagar al cierre"])
        vat_credit = float(vat_row["Crédito tributario al cierre"])
        vat_payable_change = vat_payable - previous_vat_payable
        vat_credit_change = vat_credit - previous_vat_credit
        operating_expenses = sum(
            item.monthly_amount * 12 * _growth_factor(item.annual_growth_rate, year)
            for item in inputs.expense_items
        )
        gross_margin = revenue - cogs
        ebitda = gross_margin - payroll - operating_expenses
        depreciation = annual_depreciation[year - 1]
        ebit = ebitda - depreciation
        interest = float(annual_interest.get(year, 0.0))
        profit_before_participation = ebit - interest
        worker_profit_sharing = (
            max(profit_before_participation, 0.0) * inputs.worker_profit_sharing_rate
            if inputs.apply_ecuador_labor_benefits
            else 0.0
        )
        profit_before_tax = profit_before_participation - worker_profit_sharing
        income_tax = max(profit_before_tax, 0.0) * inputs.income_tax_rate
        net_income = profit_before_tax - income_tax
        legal_reserve = 0.0
        if net_income > 0 and legal_reserve_cap > 0:
            legal_reserve = min(
                net_income * inputs.legal_reserve_rate,
                max(legal_reserve_cap - accumulated_legal_reserve, 0.0),
            )
            accumulated_legal_reserve += legal_reserve

        receivables = revenue * inputs.collection_days / 365
        inventory = cogs * inputs.inventory_days / 365
        payables = cogs * inputs.payable_days / 365
        working_capital = receivables + inventory - payables
        working_capital_change = working_capital - previous_working_capital

        operating_cash_flow = (
            net_income + depreciation - working_capital_change + payroll_liability_change
            + vat_payable_change - vat_credit_change
        )
        capex = float(annual_capex[year])
        principal_payment = float(annual_principal.get(year, 0.0))
        financing_cash_flow = (inputs.loan_amount + equity_contribution if year == 1 else 0.0) - principal_payment
        net_cash_flow = operating_cash_flow - capex + financing_cash_flow
        cumulative_cash += net_cash_flow

        # CAPEX y capital de trabajo inicial pertenecen al periodo cero para
        # VAN/TIR. En años posteriores solo se descuentan nuevas inversiones y
        # variaciones incrementales del capital de trabajo.
        project_working_capital_change = 0.0 if year == 1 else working_capital_change
        project_capex = 0.0 if year == 1 else capex
        project_cash_flow = (
            net_income
            + depreciation
            - project_working_capital_change
            + payroll_liability_change
            + vat_payable_change
            - vat_credit_change
            - project_capex
        )
        project_cash_flows.append(project_cash_flow)
        previous_working_capital = working_capital
        previous_iess_payable = iess_payable
        previous_vat_payable = vat_payable
        previous_vat_credit = vat_credit

        annual_rows.append(
            {
                "Año": year,
                "Ventas": revenue,
                "Coste de ventas": cogs,
                "Margen bruto": gross_margin,
                "Personal": payroll,
                "Gastos generales": operating_expenses,
                "EBITDA": ebitda,
                "Amortizaciones": depreciation,
                "EBIT": ebit,
                "Resultados financieros": interest,
                "Utilidad antes de participación e impuestos": profit_before_participation,
                "Participación trabajadores (15%)": worker_profit_sharing,
                "Beneficio antes de impuestos": profit_before_tax,
                "Impuestos": income_tax,
                "Beneficio después de impuestos": net_income,
                "Reserva legal (apropiación)": legal_reserve,
            }
        )

        annual_cash_rows.append(
            {
                "Año": year,
                "Cobros": revenue,
                "Pagos operativos": cogs + payroll_cash_payment + operating_expenses,
                "Pago laboral": payroll_cash_payment,
                "IESS por pagar al cierre": iess_payable,
                "IVA ventas": float(vat_row["IVA ventas"]),
                "IVA pagado": float(vat_row["IVA pagado"]),
                "IVA por pagar al cierre": vat_payable,
                "Crédito IVA al cierre": vat_credit,
                "Variación capital de trabajo": working_capital_change,
                "Flujo operativo": operating_cash_flow,
                "Inversiones": capex,
                "Préstamos recibidos": inputs.loan_amount if year == 1 else 0.0,
                "Aportación de capital": equity_contribution if year == 1 else 0.0,
                "Pago principal deuda": principal_payment,
                "Pago intereses": interest,
                "Participación trabajadores": worker_profit_sharing,
                "Flujo neto año": net_cash_flow,
                "Cash-Flow acumulado": cumulative_cash,
            }
        )

        if year == 1:
            monthly_revenue = revenue / 12
            monthly_cogs = cogs / 12
            monthly_personnel_cost = payroll / 12
            monthly_opex = operating_expenses / 12
            monthly_depreciation = depreciation / 12
            monthly_cumulative_cash = 0.0

            for month in range(1, 13):
                monthly_payroll_row = monthly_payroll.iloc[month - 1]
                monthly_vat_row = monthly_vat.iloc[month - 1]
                monthly_labor_cash = float(monthly_payroll_row["Pago laboral de tesorería"])
                monthly_iess_change = float(
                    monthly_payroll_row["IESS generado"] - monthly_payroll_row["IESS pagado"]
                )
                previous_month_vat_payable = (
                    0.0 if month == 1 else float(monthly_vat.iloc[month - 2]["IVA por pagar"])
                )
                previous_month_vat_credit = (
                    0.0
                    if month == 1
                    else float(monthly_vat.iloc[month - 2]["Crédito tributario al cierre"])
                )
                monthly_vat_payable_change = (
                    float(monthly_vat_row["IVA por pagar"]) - previous_month_vat_payable
                )
                monthly_vat_credit_change = (
                    float(monthly_vat_row["Crédito tributario al cierre"])
                    - previous_month_vat_credit
                )
                interest_month = float(monthly_interest_map.get(month, 0.0))
                principal_month = float(monthly_principal_map.get(month, 0.0))
                gross_margin_month = monthly_revenue - monthly_cogs
                ebitda_month = gross_margin_month - monthly_personnel_cost - monthly_opex
                ebit_month = ebitda_month - monthly_depreciation
                profit_before_participation_month = ebit_month - interest_month
                sharing_month = (
                    max(profit_before_participation_month, 0.0) * inputs.worker_profit_sharing_rate
                    if inputs.apply_ecuador_labor_benefits
                    else 0.0
                )
                profit_before_tax_month = profit_before_participation_month - sharing_month
                tax_month = max(profit_before_tax_month, 0.0) * inputs.income_tax_rate
                net_income_month = profit_before_tax_month - tax_month

                working_capital_month = initial_working_capital if month == 1 else 0.0
                capex_month = initial_capex if month == 1 else 0.0
                financing_month = 0.0
                if month == 1:
                    financing_month = inputs.loan_amount + equity_contribution

                operating_cash_month = (
                    net_income_month
                    + monthly_depreciation
                    - working_capital_month
                    + monthly_iess_change
                    + monthly_vat_payable_change
                    - monthly_vat_credit_change
                )
                net_cash_month = operating_cash_month - capex_month + financing_month - principal_month
                monthly_cumulative_cash += net_cash_month

                monthly_rows.append(
                    {
                        "Mes": month,
                        "Ingresos": monthly_revenue,
                        "Costos variables": monthly_cogs,
                        "Margen bruto": gross_margin_month,
                        "Personal": monthly_personnel_cost,
                        "Gastos generales": monthly_opex,
                        "EBITDA": ebitda_month,
                        "Depreciación": monthly_depreciation,
                        "EBIT": ebit_month,
                        "Intereses": interest_month,
                        "Utilidad antes de participación e impuestos": profit_before_participation_month,
                        "Participación trabajadores": sharing_month,
                        "Resultado antes de impuestos": profit_before_tax_month,
                        "Impuesto a la renta": tax_month,
                        "Utilidad neta": net_income_month,
                    }
                )

                monthly_cash_rows.append(
                    {
                        "Mes": month,
                        "Cobros": monthly_revenue,
                        "Pagos operativos": monthly_cogs + monthly_labor_cash + monthly_opex,
                        "Pago laboral": monthly_labor_cash,
                        "IESS pagado": float(monthly_payroll_row["IESS pagado"]),
                        "IESS por pagar": float(monthly_payroll_row["IESS por pagar"]),
                        "IVA ventas": float(monthly_vat_row["IVA ventas"]),
                        "IVA pagado": float(monthly_vat_row["IVA pagado"]),
                        "IVA por pagar": float(monthly_vat_row["IVA por pagar"]),
                        "Crédito IVA": float(monthly_vat_row["Crédito tributario al cierre"]),
                        "Variación capital de trabajo": working_capital_month,
                        "Inversiones": capex_month,
                        "Préstamos recibidos": inputs.loan_amount if month == 1 else 0.0,
                        "Aportación de capital": equity_contribution if month == 1 else 0.0,
                        "Pago intereses": interest_month,
                        "Pago principal": principal_month,
                        "Flujo neto mes": net_cash_month,
                        "Flujo de caja acumulado": monthly_cumulative_cash,
                    }
                )

    annual_pnl = pd.DataFrame(annual_rows)
    annual_cash_flow = pd.DataFrame(annual_cash_rows)
    monthly_pnl = pd.DataFrame(monthly_rows)
    monthly_cash_flow = pd.DataFrame(monthly_cash_rows)

    balance_rows = []
    cumulative_depreciation = 0.0
    for year in range(1, inputs.years + 1):
        cumulative_depreciation += annual_depreciation[year - 1]
        fixed_assets = max(
            sum(item.amount for item in inputs.investment_items if item.year_acquired <= year) - cumulative_depreciation,
            0.0,
        )
        pnl_row = annual_pnl.loc[annual_pnl["Año"] == year].iloc[0]
        cash_row = annual_cash_flow.loc[annual_cash_flow["Año"] == year].iloc[0]
        revenue = float(pnl_row["Ventas"])
        cogs = float(pnl_row["Coste de ventas"])
        receivables = revenue * inputs.collection_days / 365
        inventory = cogs * inputs.inventory_days / 365
        payables = cogs * inputs.payable_days / 365
        iess_payable = float(
            annual_payroll.loc[annual_payroll["Año"] == year, "IESS por pagar al cierre"].iloc[0]
        )
        vat_payable = float(
            annual_vat.loc[annual_vat["Año"] == year, "IVA por pagar al cierre"].iloc[0]
        )
        vat_credit = float(
            annual_vat.loc[
                annual_vat["Año"] == year, "Crédito tributario al cierre"
            ].iloc[0]
        )
        current_month = min(year * 12, inputs.loan_term_months)
        remaining_debt = float(monthly_balance_map.get(current_month, 0.0)) if current_month else 0.0
        next_principal = 0.0
        if not amortization.empty:
            next_principal = float(
                amortization[
                    (amortization["Mes"] > current_month)
                    & (amortization["Mes"] <= current_month + 12)
                ]["Abono a capital"].sum()
            )
        equity_total = equity_contribution + float(annual_pnl[annual_pnl["Año"] <= year]["Beneficio después de impuestos"].sum())
        reserves_to_date = float(
            annual_pnl[annual_pnl["Año"] <= year]["Reserva legal (apropiación)"].sum()
        )
        capital_component = subscribed_capital
        retained_component = equity_total - capital_component - reserves_to_date
        current_assets = (
            receivables + inventory + vat_credit + float(cash_row["Cash-Flow acumulado"])
        )
        total_assets = fixed_assets + current_assets
        total_liabilities = payables + iess_payable + vat_payable + remaining_debt

        balance_rows.append(
            {
                "Año": year,
                "Activo fijo neto": fixed_assets,
                "Clientes": receivables,
                "Inventario": inventory,
                "Crédito tributario IVA": vat_credit,
                "Tesorería": float(cash_row["Cash-Flow acumulado"]),
                "TOTAL ACTIVO": total_assets,
                "Proveedores": payables,
                "IESS por pagar": iess_payable,
                "IVA por pagar": vat_payable,
                "Deuda corto plazo": next_principal,
                "Deuda largo plazo": max(remaining_debt - next_principal, 0.0),
                "Capital": capital_component,
                "Reservas": reserves_to_date,
                "Resultados acumulados": retained_component,
                "Fondos propios": equity_total,
                "TOTAL PASIVO + PATRIMONIO": total_liabilities + equity_total,
            }
        )

    balance_sheet = pd.DataFrame(balance_rows)

    funding_needs = pd.DataFrame(
        [
            {"Concepto": "Inversión inicial", "Importe": initial_capex},
            {"Concepto": "IVA de inversión inicial", "Importe": initial_capex_vat},
            {"Concepto": "Capital de trabajo inicial", "Importe": initial_working_capital},
            {"Concepto": "Necesidades de financiación", "Importe": initial_funding_need},
            {"Concepto": "Aportación de capital", "Importe": equity_contribution},
            {"Concepto": "Financiación terceros", "Importe": inputs.loan_amount},
        ]
    )

    contribution_margin_ratio = (first_year_revenue - first_year_cogs) / first_year_revenue if first_year_revenue else 0.0
    annual_fixed_cost_base = first_year_payroll + first_year_opex
    break_even_sales_annual = annual_fixed_cost_base / contribution_margin_ratio if contribution_margin_ratio > 0 else np.inf
    break_even_sales_monthly = break_even_sales_annual / 12 if np.isfinite(break_even_sales_annual) else np.inf

    investment_cash_flows = [-initial_funding_need, *project_cash_flows]
    npv = float(npf.npv(inputs.annual_discount_rate, investment_cash_flows))
    irr_annual = _safe_irr(investment_cash_flows)

    payback_year = None
    cumulative_project = -initial_funding_need
    for year, cash_flow in enumerate(project_cash_flows, start=1):
        cumulative_project += cash_flow
        if cumulative_project >= 0:
            payback_year = year
            break

    annual_revenue = float(annual_pnl.loc[annual_pnl["Año"] == 1, "Ventas"].iloc[0])
    annual_ebitda = float(annual_pnl.loc[annual_pnl["Año"] == 1, "EBITDA"].iloc[0])
    annual_net_income = float(annual_pnl.loc[annual_pnl["Año"] == 1, "Beneficio después de impuestos"].iloc[0])
    ending_cash = float(annual_cash_flow["Cash-Flow acumulado"].iloc[-1])

    return {
        "monthly_pnl": monthly_pnl,
        "monthly_cash_flow": monthly_cash_flow,
        "annual_pnl": annual_pnl,
        "annual_cash_flow": annual_cash_flow,
        "balance_sheet": balance_sheet,
        "annual_sales": annual_sales,
        "annual_payroll": annual_payroll,
        "monthly_payroll": monthly_payroll,
        "annual_vat": annual_vat,
        "monthly_vat": monthly_vat,
        "investments": investments,
        "funding_needs": funding_needs,
        "amortization": amortization,
        "project_cash_flows": project_cash_flows,
        "investment_cash_flows": investment_cash_flows,
        "break_even_sales_annual": break_even_sales_annual,
        "break_even_sales_monthly": break_even_sales_monthly,
        "contribution_margin_ratio": contribution_margin_ratio,
        "npv": npv,
        "irr_annual": irr_annual,
        "annual_revenue": annual_revenue,
        "annual_ebitda": annual_ebitda,
        "annual_net_income": annual_net_income,
        "annual_worker_profit_sharing": float(
            annual_pnl["Participación trabajadores (15%)"].sum()
        ),
        "annual_legal_reserve": float(annual_pnl["Reserva legal (apropiación)"].sum()),
        "subscribed_capital": subscribed_capital,
        "legal_reserve_cap": legal_reserve_cap,
        "ending_cash": ending_cash,
        "equity_contribution": equity_contribution,
        "initial_funding_need": initial_funding_need,
        "payback_year": payback_year,
    }


def calculate_all_scenarios(inputs: BusinessInputs) -> Dict[str, Dict[str, object]]:
    """Calcula escenarios Base, Optimista y Pesimista."""
    return {
        "Base": calculate_scenario(inputs, 1.00),
        "Optimista": calculate_scenario(inputs, 1.20),
        "Pesimista": calculate_scenario(inputs, 0.70),
    }


@dataclass(frozen=True)
class SectionFeedback:
    title: str
    score: float
    status: str  # "excelente", "adecuado", "requiere_atencion", "deficiente"
    word_count: int
    char_count: int
    critical_issues: tuple[str, ...]
    warnings: tuple[str, ...]
    passed_checks: tuple[str, ...]


@dataclass(frozen=True)
class NarrativeEvaluation:
    overall_score: float
    quality_label: str  # "Excelente", "Adecuado", "Requiere Atención", "Deficiente"
    sections_feedback: dict[str, SectionFeedback]
    global_critical_issues: tuple[str, ...]
    global_warnings: tuple[str, ...]
    global_passed_checks: tuple[str, ...]


def evaluate_narrative_quality(
    sections: dict[str, str],
    inputs: BusinessInputs,
    base_result: dict[str, object],
    monte_carlo_result: MonteCarloResult | None = None,
) -> NarrativeEvaluation:
    """Realiza una evaluacion cualitativa y cuantitativa de consistencia entre la redaccion y el modelo financiero."""
    sections_feedback: dict[str, SectionFeedback] = {}

    all_critical: list[str] = []
    all_warnings: list[str] = []
    all_passed: list[str] = []

    funding_need = float(base_result.get("initial_funding_need", 0.0))
    loan = float(inputs.loan_amount)

    # 1. Resumen Ejecutivo
    summary_text = sections.get("Resumen Ejecutivo", "")
    s_chars = len(summary_text.strip())
    s_words = len(summary_text.strip().split())
    s_crit: list[str] = []
    s_warn: list[str] = []
    s_pass: list[str] = []
    s_score = 100.0

    if s_chars < 180:
        s_crit.append("El Resumen Ejecutivo es demasiado breve (< 180 caracteres) para un plan profesional.")
        s_score -= 30.0
    elif s_chars < 280:
        s_warn.append("El Resumen Ejecutivo podría ser más exhaustivo en la descripción del negocio.")
        s_score -= 10.0
    else:
        s_pass.append("Extensión adecuada para el Resumen Ejecutivo.")

    summary_lower = summary_text.lower()
    if not any(k in summary_lower for k in ["capital", "financi", "préstamo", "prestamo", "deuda", "aporte"]):
        s_warn.append("Falta indicar explícitamente las necesidades de capital o fuentes de financiación.")
        s_score -= 15.0
    else:
        s_pass.append("Menciona fuentes de capital o financiación.")

    if not any(k in summary_lower for k in ["ventas", "ingres", "ebitda", "utilidad", "van", "tir", "rentab"]):
        s_warn.append("Falta explicar el modelo de monetización o retorno financiero esperados.")
        s_score -= 15.0
    else:
        s_pass.append("Menciona retorno o monetización esperados.")

    if funding_need <= loan and loan > 0:
        s_warn.append("La deuda configurada cubre el 100% de la necesidad inicial. Verifique si requiere aporte de capital propio.")
        s_score -= 10.0

    s_status = "excelente" if s_score >= 85 else ("adecuado" if s_score >= 70 else ("requiere_atencion" if s_score >= 50 else "deficiente"))
    sections_feedback["Resumen Ejecutivo"] = SectionFeedback(
        title="Resumen Ejecutivo",
        score=max(0.0, s_score),
        status=s_status,
        word_count=s_words,
        char_count=s_chars,
        critical_issues=tuple(s_crit),
        warnings=tuple(s_warn),
        passed_checks=tuple(s_pass),
    )

    # 2. Descripción de la Empresa y Equipo Operativo
    company_text = sections.get("Descripción de la Empresa y Equipo Operativo", "")
    c_chars = len(company_text.strip())
    c_words = len(company_text.strip().split())
    c_crit: list[str] = []
    c_warn: list[str] = []
    c_pass: list[str] = []
    c_score = 100.0

    if c_chars < 180:
        c_warn.append("Sección breve: profundice en la historia, estructura legal y roles del equipo.")
        c_score -= 20.0
    else:
        c_pass.append("Extensión suficiente en descripción corporativa.")

    company_lower = company_text.lower()
    if not any(k in company_lower for k in ["equipo", "rol", "personal", "cargo", "direcc", "liderazgo"]):
        c_warn.append("No se detallan los roles o capacidades clave del equipo operativo.")
        c_score -= 15.0
    else:
        c_pass.append("Se detallan roles o capacidades del equipo.")

    if not any(k in company_lower for k in ["hito", "etapa", "fase", "cronogram", "despliegue"]):
        c_warn.append("Falta especificar los hitos o cronograma por etapas del proyecto.")
        c_score -= 10.0
    else:
        c_pass.append("Menciona hitos o cronograma operativo.")

    c_status = "excelente" if c_score >= 85 else ("adecuado" if c_score >= 70 else ("requiere_atencion" if c_score >= 50 else "deficiente"))
    sections_feedback["Descripción de la Empresa y Equipo Operativo"] = SectionFeedback(
        title="Descripción de la Empresa y Equipo Operativo",
        score=max(0.0, c_score),
        status=c_status,
        word_count=c_words,
        char_count=c_chars,
        critical_issues=tuple(c_crit),
        warnings=tuple(c_warn),
        passed_checks=tuple(c_pass),
    )

    # 3. Análisis de Mercado y Competencia
    market_text = sections.get("Análisis de Mercado y Competencia", "")
    m_chars = len(market_text.strip())
    m_words = len(market_text.strip().split())
    m_crit: list[str] = []
    m_warn: list[str] = []
    m_pass: list[str] = []
    m_score = 100.0

    if m_chars < 180:
        m_crit.append("Sección de mercado incompleta: se requiere dimensionar la demanda y competidores.")
        m_score -= 25.0

    market_lower = market_text.lower()
    if not any(k in market_lower for k in ["tam", "sam", "som", "mercado potencial", "tamaño"]):
        m_warn.append("No se incluye la cuantificación del mercado (TAM / SAM / SOM).")
        m_score -= 15.0
    else:
        m_pass.append("Incluye métricas de dimensionamiento de mercado.")

    if not any(k in market_lower for k in ["compet", "sustituto", "rival", "oferta"]):
        m_warn.append("Falta el análisis explícito de competidores directos o bienes sustitutos.")
        m_score -= 15.0
    else:
        m_pass.append("Analiza competidores o sustitutos.")

    if not any(k in market_lower for k in ["cliente", "segmento", "nicho", "b2b", "b2c", "comprador"]):
        m_warn.append("Falta definir con claridad el perfil del cliente objetivo.")
        m_score -= 10.0
    else:
        m_pass.append("Define el cliente objetivo.")

    m_status = "excelente" if m_score >= 85 else ("adecuado" if m_score >= 70 else ("requiere_atencion" if m_score >= 50 else "deficiente"))
    sections_feedback["Análisis de Mercado y Competencia"] = SectionFeedback(
        title="Análisis de Mercado y Competencia",
        score=max(0.0, m_score),
        status=m_status,
        word_count=m_words,
        char_count=m_chars,
        critical_issues=tuple(m_crit),
        warnings=tuple(m_warn),
        passed_checks=tuple(m_pass),
    )

    # 4. Productos o Servicios
    prod_text = sections.get("Productos o Servicios", "")
    p_chars = len(prod_text.strip())
    p_words = len(prod_text.strip().split())
    p_crit: list[str] = []
    p_warn: list[str] = []
    p_pass: list[str] = []
    p_score = 100.0

    if p_chars < 180:
        p_crit.append("Sección de productos demasiado breve.")
        p_score -= 25.0

    prod_lower = prod_text.lower()
    unmentioned_products = []
    for line in inputs.product_lines:
        first_word = line.name.split()[0].lower()
        if first_word not in prod_lower:
            unmentioned_products.append(line.name)

    if unmentioned_products and len(inputs.product_lines) > 0:
        p_warn.append(f"Líneas de negocio no citadas explícitamente: {', '.join(unmentioned_products)}.")
        p_score -= 15.0
    else:
        p_pass.append("Todas las líneas de negocio principales están citadas en el texto.")

    if len(inputs.product_lines) < 3:
        p_warn.append("El modelo cuenta con menos de 3 líneas de negocio.")
        p_score -= 10.0

    p_status = "excelente" if p_score >= 85 else ("adecuado" if p_score >= 70 else ("requiere_atencion" if p_score >= 50 else "deficiente"))
    sections_feedback["Productos o Servicios"] = SectionFeedback(
        title="Productos o Servicios",
        score=max(0.0, p_score),
        status=p_status,
        word_count=p_words,
        char_count=p_chars,
        critical_issues=tuple(p_crit),
        warnings=tuple(p_warn),
        passed_checks=tuple(p_pass),
    )

    # 5. Estrategia de Marketing y Ventas
    mkt_text = sections.get("Estrategia de Marketing y Ventas", "")
    k_chars = len(mkt_text.strip())
    k_words = len(mkt_text.strip().split())
    k_crit: list[str] = []
    k_warn: list[str] = []
    k_pass: list[str] = []
    k_score = 100.0

    if k_chars < 180:
        k_warn.append("Sección breve: incorpore canales de adquisición y estrategias de precio.")
        k_score -= 20.0

    mkt_lower = mkt_text.lower()
    if not any(w in mkt_lower for w in ["canal", "distribu", "venta", "comercial", "digital", "físico", "fisico"]):
        k_warn.append("No se detallan los canales comerciales o rutas de venta.")
        k_score -= 15.0
    else:
        k_pass.append("Especifica canales comerciales y rutas de venta.")

    if not any(w in mkt_lower for w in ["precio", "tarifa", "descuento", "estrategia de precio", "costo"]):
        k_warn.append("No se aclara la política o estrategia de fijación de precios.")
        k_score -= 10.0
    else:
        k_pass.append("Detalla estrategia de precios.")

    k_status = "excelente" if k_score >= 85 else ("adecuado" if k_score >= 70 else ("requiere_atencion" if k_score >= 50 else "deficiente"))
    sections_feedback["Estrategia de Marketing y Ventas"] = SectionFeedback(
        title="Estrategia de Marketing y Ventas",
        score=max(0.0, k_score),
        status=k_status,
        word_count=k_words,
        char_count=k_chars,
        critical_issues=tuple(k_crit),
        warnings=tuple(k_warn),
        passed_checks=tuple(k_pass),
    )

    # 6. Plan de Operaciones y Logística
    ops_text = sections.get("Plan de Operaciones y Logística", "")
    o_chars = len(ops_text.strip())
    o_words = len(ops_text.strip().split())
    o_crit: list[str] = []
    o_warn: list[str] = []
    o_pass: list[str] = []
    o_score = 100.0

    if o_chars < 180:
        o_warn.append("Sección breve: describa la cadena de suministros, activos operativos y logística.")
        o_score -= 20.0

    ops_lower = ops_text.lower()
    if not any(w in ops_lower for w in ["proveedor", "abastecimiento", "logística", "logistica", "inventario", "materia prima"]):
        o_warn.append("Falta detallar la estrategia de abastecimiento, proveedores o logística.")
        o_score -= 15.0
    else:
        o_pass.append("Describe abastecimiento o logística.")

    if not any(w in ops_lower for w in ["capacidad", "proceso", "calidad", "instalad", "mantenimiento", "activo"]):
        o_warn.append("Falta justificar la capacidad instalada o el proceso de control operativo.")
        o_score -= 10.0
    else:
        o_pass.append("Detalla capacidad instalada o procesos operativos.")

    o_status = "excelente" if o_score >= 85 else ("adecuado" if o_score >= 70 else ("requiere_atencion" if o_score >= 50 else "deficiente"))
    sections_feedback["Plan de Operaciones y Logística"] = SectionFeedback(
        title="Plan de Operaciones y Logística",
        score=max(0.0, o_score),
        status=o_status,
        word_count=o_words,
        char_count=o_chars,
        critical_issues=tuple(o_crit),
        warnings=tuple(o_warn),
        passed_checks=tuple(o_pass),
    )

    # 7. Proyecciones Financieras
    fin_text = sections.get("Proyecciones Financieras", "")
    f_chars = len(fin_text.strip())
    f_words = len(fin_text.strip().split())
    f_crit: list[str] = []
    f_warn: list[str] = []
    f_pass: list[str] = []
    f_score = 100.0

    if f_chars < 180:
        f_crit.append("Sección financiera breve: debe respaldar la viabilidad con las métricas del modelo.")
        f_score -= 25.0

    fin_lower = fin_text.lower()
    if not any(w in fin_lower for w in ["van", "tir", "flujo", "balance", "caja", "ebitda", "equilibrio"]):
        f_warn.append("Debe mencionar indicadores financieros como VAN, TIR, EBITDA, flujo de caja o punto de equilibrio.")
        f_score -= 20.0
    else:
        f_pass.append("Cita indicadores financieros del modelo.")

    if not any(w in fin_lower for w in ["riesgo", "sensibilidad", "mitigació", "mitigacio"]):
        f_warn.append("Incorpore una breve mención sobre riesgos financieros o escenarios de sensibilidad.")
        f_score -= 10.0
    else:
        f_pass.append("Considera riesgos o sensibilidad financiera.")

    if monte_carlo_result is not None:
        f_pass.append(f"Simulación Montecarlo activa ({monte_carlo_result.iterations:,} iteraciones): Probabilidad de éxito {monte_carlo_result.success_probability:.1f}%.")
        if monte_carlo_result.success_probability >= 80.0:
            f_pass.append(f"Alta certidumbre comercial basada en muestreo triangular (VAN P50: ${monte_carlo_result.p50_npv:,.2f}).")
        elif monte_carlo_result.success_probability < 50.0:
            f_warn.append(f"Riesgo elevado: solo {monte_carlo_result.success_probability:.1f}% de las iteraciones obtienen VAN > 0.")
            f_score -= 10.0

    f_status = "excelente" if f_score >= 85 else ("adecuado" if f_score >= 70 else ("requiere_atencion" if f_score >= 50 else "deficiente"))
    sections_feedback["Proyecciones Financieras"] = SectionFeedback(
        title="Proyecciones Financieras",
        score=max(0.0, f_score),
        status=f_status,
        word_count=f_words,
        char_count=f_chars,
        critical_issues=tuple(f_crit),
        warnings=tuple(f_warn),
        passed_checks=tuple(f_pass),
    )

    total_scores = [sec_fb.score for sec_fb in sections_feedback.values()]
    overall_score = sum(total_scores) / len(total_scores) if total_scores else 0.0

    if overall_score >= 85:
        quality_label = "Excelente"
    elif overall_score >= 70:
        quality_label = "Adecuado"
    elif overall_score >= 50:
        quality_label = "Requiere Atención"
    else:
        quality_label = "Deficiente"

    for sec_fb in sections_feedback.values():
        all_critical.extend(sec_fb.critical_issues)
        all_warnings.extend(sec_fb.warnings)
        all_passed.extend(sec_fb.passed_checks)


    return NarrativeEvaluation(
        overall_score=round(overall_score, 1),
        quality_label=quality_label,
        sections_feedback=sections_feedback,
        global_critical_issues=tuple(all_critical),
        global_warnings=tuple(all_warnings),
        global_passed_checks=tuple(all_passed),
    )


@dataclass(frozen=True)
class MonteCarloResult:
    iterations: int
    npv_array: np.ndarray
    irr_array: np.ndarray
    success_probability: float
    p10_npv: float
    p50_npv: float
    p90_npv: float
    p10_irr: float
    p50_irr: float
    p90_irr: float
    var_95_npv: float
    mean_npv: float
    std_npv: float


def run_monte_carlo_simulation(
    inputs: BusinessInputs,
    iterations: int = 5000,
    seed: int | None = 42,
) -> MonteCarloResult:
    """Ejecuta simulación Montecarlo de 5,000 iteraciones muestreando distribuciones triangulares para las líneas de negocio."""
    if seed is not None:
        np.random.seed(seed)

    n_lines = len(inputs.product_lines)
    if n_lines == 0:
        empty_arr = np.zeros(iterations)
        return MonteCarloResult(
            iterations=iterations,
            npv_array=empty_arr,
            irr_array=empty_arr,
            success_probability=0.0,
            p10_npv=0.0,
            p50_npv=0.0,
            p90_npv=0.0,
            p10_irr=0.0,
            p50_irr=0.0,
            p90_irr=0.0,
            var_95_npv=0.0,
            mean_npv=0.0,
            std_npv=0.0,
        )

    base_calc = calculate_scenario(inputs)
    initial_funding = base_calc["initial_funding_need"]
    discount_rate = inputs.annual_discount_rate
    years = inputs.years

    units_matrix = np.zeros((iterations, n_lines))
    price_matrix = np.zeros((iterations, n_lines))
    cost_vector = np.zeros(n_lines)

    for i, prod in enumerate(inputs.product_lines):
        mode_units = max(0.01, float(prod.monthly_units))
        min_units = float(prod.min_monthly_units) if prod.min_monthly_units > 0 else mode_units * 0.8
        max_units = float(prod.max_monthly_units) if prod.max_monthly_units > 0 else mode_units * 1.2
        if min_units >= mode_units:
            min_units = mode_units * 0.9
        if max_units <= mode_units:
            max_units = mode_units * 1.1

        mode_price = max(0.01, float(prod.unit_price))
        min_price = float(prod.min_unit_price) if prod.min_unit_price > 0 else mode_price * 0.85
        max_price = float(prod.max_unit_price) if prod.max_unit_price > 0 else mode_price * 1.15
        if min_price >= mode_price:
            min_price = mode_price * 0.95
        if max_price <= mode_price:
            max_price = mode_price * 1.05

        units_matrix[:, i] = np.random.triangular(min_units, mode_units, max_units, size=iterations)
        price_matrix[:, i] = np.random.triangular(min_price, mode_price, max_price, size=iterations)
        cost_vector[i] = max(0.0, float(prod.unit_variable_cost))

    rev_y1_sim = np.sum(units_matrix * price_matrix * 12, axis=1)
    cost_y1_sim = np.sum(units_matrix * cost_vector * 12, axis=1)
    margin_y1_sim = rev_y1_sim - cost_y1_sim

    annual_pnl = base_calc["annual_pnl"]
    base_rev_y1 = float(base_calc["annual_revenue"])
    base_ebitda_y1 = float(base_calc["annual_ebitda"])
    base_margin_y1 = float(annual_pnl.loc[annual_pnl["Año"] == 1, "Margen bruto"].iloc[0])
    fixed_opex_y1 = base_margin_y1 - base_ebitda_y1

    ebitda_y1_sim = margin_y1_sim - fixed_opex_y1

    cash_flows = np.zeros((iterations, years + 1))
    cash_flows[:, 0] = -initial_funding

    annual_ebitda_base = annual_pnl["EBITDA"].values
    # Se evita dividir por cero cuando el plan todavía no genera EBITDA: sin este guardia
    # numpy emite "invalid value encountered in divide" con el plan en blanco.
    if base_ebitda_y1 != 0:
        ebitda_ratio = ebitda_y1_sim / base_ebitda_y1
    else:
        ebitda_ratio = np.ones_like(ebitda_y1_sim)

    for y in range(1, years + 1):
        sim_ebitda_y = annual_ebitda_base[y - 1] * ebitda_ratio
        sim_tax_y = np.maximum(0.0, sim_ebitda_y * inputs.income_tax_rate)
        cash_flows[:, y] = sim_ebitda_y - sim_tax_y

    npv_array = np.zeros(iterations)
    for y in range(years + 1):
        npv_array += cash_flows[:, y] / ((1.0 + discount_rate) ** y)

    irr_array = np.zeros(iterations)
    for idx in range(iterations):
        try:
            val = float(npf.irr(cash_flows[idx, :]))
            irr_array[idx] = val if not np.isnan(val) and not np.isinf(val) else 0.0
        except Exception:
            irr_array[idx] = 0.0

    p10_npv = float(np.percentile(npv_array, 10))
    p50_npv = float(np.percentile(npv_array, 50))
    p90_npv = float(np.percentile(npv_array, 90))
    p10_irr = float(np.percentile(irr_array, 10))
    p50_irr = float(np.percentile(irr_array, 50))
    p90_irr = float(np.percentile(irr_array, 90))
    var_95_npv = float(np.percentile(npv_array, 5))
    success_probability = float(np.mean(npv_array > 0) * 100.0)

    return MonteCarloResult(
        iterations=iterations,
        npv_array=npv_array,
        irr_array=irr_array,
        success_probability=round(success_probability, 1),
        p10_npv=p10_npv,
        p50_npv=p50_npv,
        p90_npv=p90_npv,
        p10_irr=p10_irr,
        p50_irr=p50_irr,
        p90_irr=p90_irr,
        var_95_npv=var_95_npv,
        mean_npv=float(np.mean(npv_array)),
        std_npv=float(np.std(npv_array)),
    )
