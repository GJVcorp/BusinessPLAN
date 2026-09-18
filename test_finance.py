import math
import unittest
from unittest import mock
from dataclasses import replace

import numpy_financial as npf

import ai_auditor
from exporters import (
    create_excel_report,
    create_montecarlo_interpretation_pdf,
    create_onepager_report,
    create_pdf_report,
    create_table_excel,
)
from finance import (
    BusinessInputs,
    ExpenseItem,
    InvestmentItem,
    ProductLine,
    TeamRole,
    build_amortization_schedule,
    calculate_all_scenarios,
    calculate_scenario,
    evaluate_narrative_quality,
    run_monte_carlo_simulation,
    validate_inputs,
)
from ui_helpers import (
    build_monte_carlo_histogram,
    build_monte_carlo_signature,
    invalidate_monte_carlo_cache,
    style_df,
)



def sample_inputs(*, investment_year: int = 1) -> BusinessInputs:
    return BusinessInputs(
        company_name="Empresa de prueba",
        years=3,
        loan_amount=5_000.0,
        annual_interest_rate=0.12,
        loan_term_months=24,
        annual_discount_rate=0.10,
        income_tax_rate=0.25,
        collection_days=30,
        inventory_days=15,
        payable_days=30,
        product_lines=(ProductLine("Producto", 200, 10, 4, 0.10, "kg"),),
        team_roles=(TeamRole("Operación", 1, 500, 0.05),),
        expense_items=(ExpenseItem("Administración", 100, 0.03),),
        investment_items=(InvestmentItem("Equipo", 10_000, 5, investment_year),),
    )


def setUpModule():
    """Aísla esta suite del entorno real: sin .env y con contador de cuota en memoria."""
    import ai_providers
    from ai_quota import QuotaBudget

    ai_providers.ENV_AUTOLOAD = False
    ai_providers.BUDGET = QuotaBudget()

class FinanceTests(unittest.TestCase):
    def test_effective_annual_rate_is_used_in_amortization(self):
        schedule = build_amortization_schedule(10_000, 0.12, 12)
        monthly_rate = (1.12 ** (1 / 12)) - 1
        expected_payment = 10_000 * monthly_rate * (1 + monthly_rate) ** 12 / (
            (1 + monthly_rate) ** 12 - 1
        )
        self.assertAlmostEqual(schedule.iloc[0]["Cuota"], expected_payment, places=6)
        self.assertAlmostEqual(schedule.iloc[-1]["Saldo final"], 0.0, places=6)

    def test_future_investment_is_paid_and_recognized_in_its_year(self):
        result = calculate_scenario(sample_inputs(investment_year=2))
        cash_flow = result["annual_cash_flow"].set_index("Año")
        balance = result["balance_sheet"].set_index("Año")
        self.assertEqual(cash_flow.loc[1, "Inversiones"], 0.0)
        self.assertEqual(cash_flow.loc[2, "Inversiones"], 10_000.0)
        self.assertEqual(balance.loc[1, "Activo fijo neto"], 0.0)
        self.assertGreater(balance.loc[2, "Activo fijo neto"], 0.0)
        for _, row in balance.iterrows():
            self.assertAlmostEqual(
                row["TOTAL ACTIVO"], row["TOTAL PASIVO + PATRIMONIO"], places=6
            )

    def test_npv_and_irr_include_period_zero(self):
        result = calculate_scenario(sample_inputs())
        flows = result["investment_cash_flows"]
        self.assertLess(flows[0], 0)
        self.assertAlmostEqual(result["npv"], float(npf.npv(0.10, flows)), places=6)
        expected_irr = float(npf.irr(flows))
        if math.isfinite(expected_irr):
            self.assertAlmostEqual(result["irr_annual"], expected_irr, places=6)

    def test_invalid_structured_values_are_rejected(self):
        inputs = sample_inputs(investment_year=4)
        errors = validate_inputs(inputs)
        self.assertTrue(any("año de adquisición" in error for error in errors))

    def test_unit_of_measure_is_propagated_to_sales(self):
        result = calculate_scenario(sample_inputs())
        product_row = result["annual_sales"].iloc[0]
        self.assertEqual(product_row["Unidad"], "kg")
        self.assertEqual(product_row["Linea"], "Producto")

    def test_social_charges_feed_profit_and_cash_flow(self):
        result = calculate_scenario(sample_inputs())
        payroll = result["annual_payroll"].set_index("Año")
        base_salary_year1 = 500.0 * 12
        expected_year1 = (
            base_salary_year1
            + base_salary_year1 * 0.1115
            + base_salary_year1 / 12
            + 482.0
            + base_salary_year1 / 24
        )
        self.assertAlmostEqual(
            payroll.loc[1, "Costo patronal total"], expected_year1, places=2
        )
        self.assertEqual(payroll.loc[1, "Fondo de reserva"], 0.0)
        self.assertGreater(payroll.loc[2, "Fondo de reserva"], 0.0)
        self.assertAlmostEqual(
            result["annual_pnl"].iloc[0]["Personal"], expected_year1, places=2
        )
        self.assertAlmostEqual(
            result["annual_cash_flow"].iloc[0]["Pagos operativos"],
            result["annual_pnl"].iloc[0]["Coste de ventas"]
            + expected_year1
            - (base_salary_year1 * (0.1115 + 0.0945) / 12)
            + result["annual_pnl"].iloc[0]["Gastos generales"],
            places=2,
        )
        self.assertAlmostEqual(
            result["monthly_payroll"]["Costo patronal total"].sum(),
            expected_year1,
            places=2,
        )
        monthly = result["monthly_payroll"]
        self.assertEqual(monthly.iloc[0]["IESS pagado"], 0.0)
        self.assertAlmostEqual(
            monthly.iloc[1]["IESS pagado"], monthly.iloc[0]["IESS generado"], places=2
        )
        self.assertAlmostEqual(
            result["balance_sheet"].iloc[0]["IESS por pagar"],
            monthly.iloc[-1]["IESS por pagar"],
            places=2,
        )

    def test_generic_country_mode_uses_only_base_salary(self):
        inputs = replace(
            sample_inputs(), apply_ecuador_labor_benefits=False
        )
        result = calculate_scenario(inputs)
        payroll = result["annual_payroll"].iloc[0]
        self.assertEqual(payroll["Salarios base"], 6_000.0)
        self.assertEqual(payroll["Costo patronal total"], 6_000.0)
        for column in [
            "IESS patronal",
            "Décimo tercero",
            "Décimo cuarto",
            "Vacaciones",
            "Fondo de reserva",
        ]:
            self.assertEqual(payroll[column], 0.0)

    def test_vat_is_assigned_by_product_and_paid_next_month(self):
        inputs = sample_inputs()
        product = replace(
            inputs.product_lines[0],
            sales_vat_category="IVA 15%",
            sales_vat_rate=0.15,
            input_vat_rate=0.0,
        )
        inputs = replace(
            inputs,
            product_lines=(product,),
            expense_items=(),
            investment_items=(),
            operating_expense_vat_rate=0.0,
            investment_vat_rate=0.0,
        )
        result = calculate_scenario(inputs)
        vat = result["monthly_vat"]
        self.assertAlmostEqual(vat.iloc[0]["IVA ventas"], 300.0, places=2)
        self.assertEqual(vat.iloc[0]["IVA pagado"], 0.0)
        self.assertAlmostEqual(vat.iloc[1]["IVA pagado"], 300.0, places=2)
        self.assertAlmostEqual(
            result["balance_sheet"].iloc[0]["IVA por pagar"], 300.0, places=2
        )
        self.assertAlmostEqual(
            result["monthly_cash_flow"].iloc[-1]["Flujo de caja acumulado"],
            result["annual_cash_flow"].iloc[0]["Cash-Flow acumulado"],
            places=2,
        )

    def test_vat_can_be_disabled(self):
        result = calculate_scenario(replace(sample_inputs(), vat_enabled=False))
        self.assertEqual(result["annual_vat"]["IVA ventas"].sum(), 0.0)
        self.assertEqual(result["annual_vat"]["IVA pagado"].sum(), 0.0)

    def test_all_reports_are_generated(self):
        inputs = sample_inputs()
        scenarios = calculate_all_scenarios(inputs)
        base = scenarios["Base"]
        narrative = {
            "Resumen Ejecutivo": "• Contenido — inversión “circular” ♻ " * 30
        }
        onepager_config = {
            "opportunity_bullets": ["Expansión • regional ♻"],
            "market_bullets": ["Mercado — industrial"],
            "pricing_bullets": ["Precio “competitivo”"],
        }
        self.assertGreater(len(create_excel_report(inputs, base, scenarios, narrative, [])), 1_000)
        self.assertGreater(len(create_table_excel(base["annual_pnl"], "Resultados")), 1_000)
        self.assertGreater(
            len(create_onepager_report(inputs, base, narrative, onepager_config)), 1_000
        )
        self.assertGreater(len(create_pdf_report(inputs, base, scenarios, narrative, [])), 1_000)

    def test_narrative_quality_evaluation_detects_short_and_missing_sections(self):
        inputs = sample_inputs()
        base = calculate_scenario(inputs)
        incomplete_sections = {
            "Resumen Ejecutivo": "Breve",
            "Descripción de la Empresa y Equipo Operativo": "Empresa",
            "Análisis de Mercado y Competencia": "Mercado",
            "Productos o Servicios": "Producto",
            "Estrategia de Marketing y Ventas": "Ventas",
            "Plan de Operaciones y Logística": "Operaciones",
            "Proyecciones Financieras": "Finanzas",
        }
        eval_res = evaluate_narrative_quality(incomplete_sections, inputs, base)
        self.assertLess(eval_res.overall_score, 75.0)
        self.assertIn("Resumen Ejecutivo", eval_res.sections_feedback)
        self.assertIn(eval_res.quality_label, ("Requiere Atención", "Deficiente"))

    def test_narrative_quality_evaluation_passes_well_formed_narrative(self):
        inputs = sample_inputs()
        base = calculate_scenario(inputs)
        good_sections = {
            "Resumen Ejecutivo": (
                "Empresa de prueba es una iniciativa para ofrecer productos. "
                "Requiere capital y préstamos de financiación por $ 5,000.00. "
                "Se proyectan ventas del año 1 y retorno con VAN y TIR positivos."
            ),
            "Descripción de la Empresa y Equipo Operativo": (
                "La empresa cuenta con un equipo y liderazgo para desarrollar la operación. "
                "Se han definido roles y personal administrativo, con un cronograma por hitos y etapas."
            ),
            "Análisis de Mercado y Competencia": (
                "El análisis cuantifica el mercado con TAM, SAM y SOM para el cliente objetivo. "
                "Se evaluaron competidores directos y sustitutos."
            ),
            "Productos o Servicios": (
                "La oferta incluye Producto con proceso de calidad y especificaciones. "
                "Cada línea cuenta con costo variable y margen definido."
            ),
            "Estrategia de Marketing y Ventas": (
                "La estrategia comercial utiliza canales directos y digitales. "
                "Se define la política de precios y promociones para captación de clientes."
            ),
            "Plan de Operaciones y Logística": (
                "La logística abarca proveedores, abastecimiento e inventarios. "
                "Se respalda la capacidad instalada y procesos de mantenimiento."
            ),
            "Proyecciones Financieras": (
                "El plan financiero proyecta flujo de caja, balance, VAN, TIR y EBITDA. "
                "Se consideran escenarios de riesgo y sensibilidad."
            ),
        }
        eval_res = evaluate_narrative_quality(good_sections, inputs, base)
        self.assertGreaterEqual(eval_res.overall_score, 75.0)
        self.assertIn(eval_res.quality_label, ("Excelente", "Adecuado"))

    def test_monte_carlo_simulation_runs_5000_iterations(self):
        inputs = sample_inputs()
        mc_res = run_monte_carlo_simulation(inputs, iterations=5000, seed=42)
        self.assertEqual(mc_res.iterations, 5000)
        self.assertEqual(len(mc_res.npv_array), 5000)
        self.assertEqual(len(mc_res.irr_array), 5000)
        self.assertGreaterEqual(mc_res.success_probability, 0.0)
        self.assertLessEqual(mc_res.success_probability, 100.0)
        self.assertLessEqual(mc_res.p10_npv, mc_res.p50_npv)
        self.assertLessEqual(mc_res.p50_npv, mc_res.p90_npv)

    def test_monte_carlo_fallback_verdict_is_not_favorable_with_negative_metrics(self):
        with mock.patch("ai_providers.chat", return_value=""):
            result = ai_auditor.generate_monte_carlo_interpretation(
                {
                    "success_probability": 0.0,
                    "p50_npv": -25_000.0,
                    "p10_npv": -80_000.0,
                    "p90_npv": 5_000.0,
                    "var_95_npv": -95_000.0,
                    "p10_irr": -0.30,
                    "p50_irr": -0.12,
                    "p90_irr": 0.02,
                    "mean_npv": -30_000.0,
                    "iterations": 5_000,
                },
                company_name="Empresa de prueba",
            )

        self.assertIn("NO BANCABLE EN SU ESTADO ACTUAL", result["seccion3"])
        self.assertEqual(result["metadata"]["source"], "fallback_local")

    def test_run_ai_audit_reports_fallback_warning_when_provider_fails(self):
        import ai_providers

        ai_providers.reset_all_limits()
        draft = {
            "company_name": "Empresa de prueba",
            "base_revenue": 100_000.0,
            "base_npv": 15_000.0,
            "base_irr": 0.18,
            "loan_amount": 5_000.0,
            "base_equity": 8_000.0,
        }

        with mock.patch.dict("os.environ", {"GEMINI_API_KEY": "fake-key"}, clear=False):
            with mock.patch("ai_providers.requests.post", side_effect=RuntimeError("fallo proveedor")):
                result = ai_auditor.run_ai_audit(draft, assistant_choice="Gemini 2.5 Flash")

        self.assertEqual(result["metadata"]["source"], "fallback_local")
        self.assertIn("respaldo local", result.get("warning", ""))

    def test_monte_carlo_histogram_builds_valid_plotly_figure(self):
        inputs = sample_inputs()
        mc_res = run_monte_carlo_simulation(inputs, iterations=100, seed=42)
        fig = build_monte_carlo_histogram(mc_res)
        self.assertIsNotNone(fig)
        self.assertTrue(hasattr(fig, "to_dict"))

    def test_monte_carlo_interpretation_pdf_is_generated(self):
        inputs = sample_inputs()
        base = calculate_scenario(inputs)
        mc_res = run_monte_carlo_simulation(inputs, iterations=100, seed=42)
        ai_interp = {
            "seccion1": "1) Indicadores Clave de Riesgo:\nPrueba de riesgo.",
            "seccion2": "2) Análisis de la Campana de Gauss y Escenarios:\nPrueba de escenarios.",
            "seccion3": "3) Veredicto para Inversionistas:\nPrueba de veredicto.",
        }

        pdf_bytes = create_montecarlo_interpretation_pdf(inputs, base, mc_res, ai_interp)

        self.assertGreater(len(pdf_bytes), 1_000)
        self.assertTrue(pdf_bytes.startswith(b"%PDF"))

    def test_monte_carlo_cache_is_invalidated_when_signature_changes(self):
        session_state = {
            "mc_result_signature": "firma-anterior",
            "mc_result": object(),
            "mc_interp_res": {"seccion1": "texto"},
        }

        changed = invalidate_monte_carlo_cache(session_state, "firma-nueva")

        self.assertTrue(changed)
        self.assertNotIn("mc_result", session_state)
        self.assertNotIn("mc_interp_res", session_state)
        self.assertEqual(session_state["mc_result_signature"], "firma-nueva")

    def test_monte_carlo_cache_is_preserved_when_signature_matches(self):
        mc_result = object()
        mc_interp_res = {"seccion1": "texto"}
        session_state = {
            "mc_result_signature": "firma-actual",
            "mc_result": mc_result,
            "mc_interp_res": mc_interp_res,
        }

        changed = invalidate_monte_carlo_cache(session_state, "firma-actual")

        self.assertFalse(changed)
        self.assertIs(session_state["mc_result"], mc_result)
        self.assertIs(session_state["mc_interp_res"], mc_interp_res)

    def test_monte_carlo_signature_changes_with_financial_inputs(self):
        base_inputs = sample_inputs()
        changed_inputs = replace(base_inputs, loan_amount=7_500.0)

        sig_base = build_monte_carlo_signature(base_inputs, 5000, True)
        sig_changed = build_monte_carlo_signature(changed_inputs, 5000, True)

        self.assertNotEqual(sig_base, sig_changed)


    def test_style_df_formats_gross_margin_as_currency(self):
        import pandas as pd
        df = pd.DataFrame({"Año": [1], "Ventas": [847800.0], "Margen bruto": [344040.0]})
        styled = style_df(df)
        html = styled.to_html()
        self.assertIn("$ 344,040.00", html)
        self.assertNotIn("%", html)


    def test_annual_pnl_has_positive_financial_results(self):
        inputs = sample_inputs()
        base = calculate_scenario(inputs)
        pnl = base["annual_pnl"]
        self.assertGreater(pnl["Resultados financieros"].iloc[0], 0)

    def test_worker_participation_and_legal_reserve_are_applied(self):
        inputs = replace(sample_inputs(), subscribed_capital=1_000.0)
        result = calculate_scenario(inputs)
        pnl = result["annual_pnl"].set_index("Año")
        for _, row in pnl.iterrows():
            base = row["Utilidad antes de participación e impuestos"]
            expected_sharing = max(base, 0.0) * 0.15
            self.assertAlmostEqual(
                row["Participación trabajadores (15%)"], expected_sharing, places=6
            )
            self.assertAlmostEqual(
                row["Beneficio antes de impuestos"], base - expected_sharing, places=6
            )
            self.assertAlmostEqual(
                row["Impuestos"],
                max(base - expected_sharing, 0.0) * inputs.income_tax_rate,
                places=6,
            )
            self.assertAlmostEqual(
                row["Beneficio después de impuestos"],
                row["Beneficio antes de impuestos"] - row["Impuestos"],
                places=6,
            )
        # La reserva legal es una apropiación: no altera el resultado ni descuadra el balance.
        self.assertLessEqual(
            pnl["Reserva legal (apropiación)"].sum(), 1_000.0 * 0.20 + 1e-6
        )
        self.assertAlmostEqual(
            result["annual_legal_reserve"],
            pnl["Reserva legal (apropiación)"].sum(),
            places=6,
        )
        balance = result["balance_sheet"]
        for _, row in balance.iterrows():
            self.assertAlmostEqual(
                row["TOTAL ACTIVO"], row["TOTAL PASIVO + PATRIMONIO"], places=6
            )
            self.assertAlmostEqual(
                row["Capital"] + row["Reservas"] + row["Resultados acumulados"],
                row["Fondos propios"],
                places=6,
            )

    def test_legal_reserve_stops_at_capital_cap(self):
        inputs = replace(
            sample_inputs(), subscribed_capital=200.0, legal_reserve_rate=0.50
        )
        result = calculate_scenario(inputs)
        reserve_total = result["annual_pnl"]["Reserva legal (apropiación)"].sum()
        self.assertGreater(reserve_total, 0.0)
        self.assertAlmostEqual(reserve_total, 200.0 * 0.20, places=6)

    def test_participation_and_reserve_are_disabled_outside_ecuador_regime(self):
        inputs = replace(sample_inputs(), apply_ecuador_labor_benefits=False)
        result = calculate_scenario(inputs)
        self.assertEqual(
            result["annual_pnl"]["Participación trabajadores (15%)"].sum(), 0.0
        )
        self.assertEqual(
            result["annual_pnl"]["Reserva legal (apropiación)"].sum(), 0.0
        )


if __name__ == "__main__":
    unittest.main()

