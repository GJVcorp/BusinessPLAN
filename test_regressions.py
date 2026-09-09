import unittest
from unittest.mock import patch
import requests
import ai_auditor

class RegressionTests(unittest.TestCase):
    def test_http_errors_do_not_expose_credentials(self):
        def failure(url, **kwargs):
            response = requests.Response()
            response.status_code = 403
            response.url = url
            return response
        with patch.dict("os.environ", {"GEMINI_API_KEY": "FAKE_SECRET", "GROQ_API_KEY": "FAKE"}), patch("ai_auditor.requests.post", side_effect=failure):
            for result in (ai_auditor.generate_monte_carlo_interpretation({}), ai_auditor.run_ai_audit({})):
                self.assertEqual(result["metadata"]["source"], "fallback_local")
                self.assertNotIn("FAKE_SECRET", str(result))
                self.assertNotIn("?key=", str(result))
                self.assertIn("respaldo local", result["warning"])

    def test_empty_and_successful_remote_response(self):
        for response, source in (("", "fallback_local"), ("1) Indicadores clave: respuesta remota", "ai")):
            with self.subTest(source=source), patch.dict("os.environ", {"GEMINI_API_KEY": "FAKE"}), patch("ai_auditor.call_gemini_api", return_value=response):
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
