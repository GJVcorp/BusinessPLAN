import unittest
from unittest.mock import patch
import requests
import ai_auditor
import ai_providers

def setUpModule():
    """Aísla esta suite del entorno real: sin .env y con contador de cuota en memoria."""
    import ai_providers
    from ai_quota import QuotaBudget

    ai_providers.ENV_AUTOLOAD = False
    ai_providers.BUDGET = QuotaBudget()

class RegressionTests(unittest.TestCase):
    def test_http_errors_do_not_expose_credentials(self):
        def failure(url, **kwargs):
            response = requests.Response()
            response.status_code = 403
            response.url = url
            return response
        ai_providers.reset_all_limits()
        with patch.dict("os.environ", {"GEMINI_API_KEY": "FAKE_SECRET", "GROQ_API_KEY": "FAKE"}), patch("ai_providers.requests.post", side_effect=failure):
            for result in (ai_auditor.generate_monte_carlo_interpretation({}), ai_auditor.run_ai_audit({})):
                self.assertEqual(result["metadata"]["source"], "fallback_local")
                self.assertNotIn("FAKE_SECRET", str(result))
                self.assertNotIn("?key=", str(result))
                self.assertIn("respaldo local", result["warning"])

    def test_empty_and_successful_remote_response(self):
        for response, source in (("", "fallback_local"), ("1) Indicadores clave: respuesta remota", "ai")):
            with self.subTest(source=source), patch.dict("os.environ", {"GEMINI_API_KEY": "FAKE"}), patch("ai_providers.chat", return_value=response):
                result = ai_auditor.generate_monte_carlo_interpretation({})
                self.assertEqual(result["metadata"]["source"], source)
                self.assertEqual("warning" in result, source == "fallback_local")

    def test_pdf_header_uses_generation_date(self):
        from datetime import date
        from exporters import create_montecarlo_interpretation_pdf
        from test_finance import sample_inputs
        from finance import calculate_scenario, run_monte_carlo_simulation
        from fpdf import FPDF
        inputs = sample_inputs()
        cells = []
        original = FPDF.cell
        def capture(pdf, *args, **kwargs):
            cells.append(str(args))
            return original(pdf, *args, **kwargs)
        with patch.object(FPDF, "cell", capture):
            create_montecarlo_interpretation_pdf(inputs, calculate_scenario(inputs), run_monte_carlo_simulation(inputs, iterations=10), {})
        self.assertTrue(any("FECHA: " + date.today().strftime("%d/%m/%Y") in text for text in cells))

    def test_generated_documents_do_not_reproduce_the_sworn_declaration(self):
        """Una proyección no reproduce la declaración jurada del formulario de la SCVS."""
        from pathlib import Path

        from legal_constraints import FORBIDDEN_DECLARATION_MARKERS

        for source_name in ("exporters.py", "GJVbp.py", "niif_mapping.py"):
            source_path = Path(__file__).with_name(source_name)
            if not source_path.exists():
                continue
            lowered = source_path.read_text(encoding="utf-8").lower()
            for marker in FORBIDDEN_DECLARATION_MARKERS:
                self.assertNotIn(
                    marker.lower(),
                    lowered,
                    f"{source_name} reproduce la declaración jurada: {marker}",
                )
