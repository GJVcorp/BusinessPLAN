"""Pruebas de la capa de proveedores de IA: política de gratuidad, adaptadores y respaldo."""

from __future__ import annotations

import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import ai_providers
from ai_providers import (
    LOCAL_SENTINEL,
    ProviderError,
    QuotaBudget,
    available_models,
    catalog_summary,
    chat,
    chat_with_fallback,
    describe_providers,
    legacy_model_id,
    list_provider_models,
    load_catalog,
    provider_is_configured,
    resolve_chain,
    verify_catalog,
)


def setUpModule():
    """Aísla esta suite del entorno real: sin .env y con contador de cuota en memoria."""
    import ai_providers
    from ai_quota import QuotaBudget

    ai_providers.ENV_AUTOLOAD = False
    ai_providers.BUDGET = QuotaBudget()

class FakeResponse:
    def __init__(self, status_code: int = 200, payload: dict | None = None) -> None:
        self.status_code = status_code
        self._payload = payload if payload is not None else {}

    def json(self) -> dict:
        return self._payload


def escribe_catalogo(proveedores: dict, modelos: list, cadenas: dict) -> Path:
    archivo = Path(tempfile.mkdtemp()) / "catalogo.json"
    archivo.write_text(
        json.dumps(
            {
                "catalog_version": 1,
                "providers": proveedores,
                "models": modelos,
                "chains": cadenas,
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    return archivo


class CatalogoPoliticaTests(unittest.TestCase):
    def test_catalogo_real_solo_admite_proveedores_gratuitos_y_remotos(self):
        catalog = load_catalog()
        self.assertTrue(catalog.providers, "el catálogo debe tener proveedores")
        for provider in catalog.providers.values():
            self.assertTrue(provider.free, provider.id)
            self.assertFalse(provider.card_required, provider.id)
            self.assertFalse(getattr(provider, "local", False), provider.id)
        self.assertNotIn("github", catalog.providers)
        self.assertNotIn("ollama", catalog.providers)
        for model in catalog.models.values():
            self.assertNotIn("github/", model.id)
            self.assertNotIn("ollama/", model.id)

    def test_catalogo_incluye_deepseek_por_vias_gratuitas(self):
        catalog = load_catalog()
        deepseek = [m for m in catalog.models.values() if m.family == "deepseek"]
        self.assertTrue(deepseek, "DeepSeek debe seguir disponible en vías gratuitas")
        proveedores = {m.provider for m in deepseek}
        self.assertTrue(proveedores <= {"cloudflare", "openrouter", "ovhcloud"}, proveedores)
        self.assertIn("cloudflare/@cf/deepseek-ai/deepseek-r1-distill-qwen-32b",
                      {m.id for m in deepseek})

    def test_catalogo_rechaza_proveedor_de_pago(self):
        archivo = escribe_catalogo(
            {"pago": {"label": "Pago", "protocol": "openai", "base_url": "http://x", "env_key": "K",
                      "free": False, "card_required": False}},
            [],
            {},
        )
        with self.assertRaises(ValueError):
            load_catalog(archivo)

    def test_catalogo_rechaza_proveedor_con_tarjeta(self):
        archivo = escribe_catalogo(
            {"tarjeta": {"label": "Tarjeta", "protocol": "openai", "base_url": "http://x",
                         "env_key": "K", "free": True, "card_required": True}},
            [],
            {},
        )
        with self.assertRaises(ValueError):
            load_catalog(archivo)

    def test_catalogo_rechaza_proveedor_local(self):
        archivo = escribe_catalogo(
            {"local": {"label": "Local", "protocol": "openai", "base_url": "http://x",
                       "env_key": "K", "free": True, "card_required": False, "local": True}},
            [],
            {},
        )
        with self.assertRaises(ValueError):
            load_catalog(archivo)

    def test_catalogo_rechaza_modelo_de_proveedor_inexistente(self):
        archivo = escribe_catalogo(
            {"ok": {"label": "OK", "protocol": "openai", "base_url": "http://x", "env_key": "K",
                    "free": True, "card_required": False}},
            [{"id": "otro/modelo", "provider": "inexistente", "model": "m", "label": "M"}],
            {"audit": ["otro/modelo"]},
        )
        with self.assertRaises(ValueError):
            load_catalog(archivo)

    def test_catalogo_rechaza_cadena_con_modelo_inexistente(self):
        archivo = escribe_catalogo(
            {"ok": {"label": "OK", "protocol": "openai", "base_url": "http://x", "env_key": "K",
                    "free": True, "card_required": False}},
            [{"id": "ok/m", "provider": "ok", "model": "m", "label": "M"}],
            {"audit": ["ok/m", "ok/fantasma"]},
        )
        with self.assertRaises(ValueError):
            load_catalog(archivo)

    def test_toda_cadena_termina_en_el_centinela_local(self):
        catalog = load_catalog()
        for tarea, cadena in catalog.chains.items():
            self.assertEqual(cadena[-1], LOCAL_SENTINEL, tarea)

    def test_resolve_chain_anade_centinela_si_falta(self):
        archivo = escribe_catalogo(
            {"ok": {"label": "OK", "protocol": "openai", "base_url": "http://x", "env_key": "K",
                    "free": True, "card_required": False}},
            [{"id": "ok/m", "provider": "ok", "model": "m", "label": "M"}],
            {"audit": ["ok/m"]},
        )
        catalog = load_catalog(archivo)
        self.assertEqual(resolve_chain("audit", catalog), ["ok/m", LOCAL_SENTINEL])


class DisponibilidadTests(unittest.TestCase):
    def test_sin_credenciales_quedan_los_proveedores_sin_registro(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            modelos = available_models()
        self.assertTrue(modelos, "debe quedar al menos un proveedor sin registro")
        self.assertEqual({m.provider for m in modelos}, {"ovhcloud", "kilocode"})

    def test_con_credenciales_se_suman_sus_modelos(self):
        with mock.patch.dict(os.environ, {"GROQ_API_KEY": "x"}, clear=True):
            proveedores = {m.provider for m in available_models()}
        self.assertIn("groq", proveedores)
        self.assertIn("ovhcloud", proveedores)

    def test_cloudflare_exige_cuenta_y_token(self):
        catalog = load_catalog()
        proveedor = catalog.providers["cloudflare"]
        with mock.patch.dict(os.environ, {"CLOUDFLARE_API_TOKEN": "t"}, clear=True):
            self.assertFalse(provider_is_configured(proveedor))
        with mock.patch.dict(
            os.environ, {"CLOUDFLARE_API_TOKEN": "t", "CLOUDFLARE_ACCOUNT_ID": "a"}, clear=True
        ):
            self.assertTrue(provider_is_configured(proveedor))

    def test_describe_providers_marca_entrenamiento_con_datos(self):
        filas = {fila["proveedor"]: fila for fila in describe_providers()}
        self.assertTrue(any(fila["entrena_con_datos"] for fila in filas.values()))
        self.assertTrue(all(fila["gratuito"] for fila in filas.values()))

    def test_identificadores_antiguos_se_traducen(self):
        self.assertEqual(legacy_model_id("Gemini 2.5 Flash"), "google/gemini-2.5-flash")
        self.assertEqual(legacy_model_id("Llama 3.1"), "groq/openai/gpt-oss-120b")
        self.assertEqual(legacy_model_id("Gemma 2"), "google/gemma-4-31b-it")
        self.assertEqual(legacy_model_id("ya/es-un-id"), "ya/es-un-id")


class AdaptadoresTests(unittest.TestCase):
    def setUp(self) -> None:
        self.catalog = load_catalog()
        self.mensajes = [
            {"role": "system", "content": "eres un auditor"},
            {"role": "user", "content": "evalúa el plan"},
        ]

    def test_adaptador_openai_construye_la_peticion(self):
        with mock.patch.dict(os.environ, {"GROQ_API_KEY": "clave-secreta"}, clear=True), mock.patch(
            "ai_providers.requests.post",
            return_value=FakeResponse(200, {"choices": [{"message": {"content": "hola"}}]}),
        ) as post:
            texto = chat("groq/openai/gpt-oss-120b", self.mensajes, catalog=self.catalog)
        self.assertEqual(texto, "hola")
        url = post.call_args.args[0]
        kwargs = post.call_args.kwargs
        self.assertTrue(url.endswith("/chat/completions"), url)
        self.assertEqual(kwargs["headers"]["Authorization"], "Bearer clave-secreta")
        self.assertEqual(kwargs["json"]["model"], "openai/gpt-oss-120b")
        self.assertEqual(kwargs["json"]["messages"], self.mensajes)

    def test_adaptador_gemini_construye_la_peticion(self):
        with mock.patch.dict(os.environ, {"GEMINI_API_KEY": "clave-secreta"}, clear=True), mock.patch(
            "ai_providers.requests.post",
            return_value=FakeResponse(
                200, {"candidates": [{"content": {"parts": [{"text": "listo"}]}}]}
            ),
        ) as post:
            texto = chat("google/gemini-2.5-flash", self.mensajes, catalog=self.catalog)
        self.assertEqual(texto, "listo")
        self.assertIn(":generateContent", post.call_args.args[0])
        payload = post.call_args.kwargs["json"]
        self.assertEqual(payload["systemInstruction"]["parts"][0]["text"], "eres un auditor")
        self.assertEqual(len(payload["contents"]), 1)
        self.assertNotIn("clave-secreta", post.call_args.args[0])

    def test_adaptador_cloudflare_construye_la_peticion(self):
        entorno = {"CLOUDFLARE_API_TOKEN": "t", "CLOUDFLARE_ACCOUNT_ID": "cuenta-123"}
        modelo = "cloudflare/@cf/deepseek-ai/deepseek-r1-distill-qwen-32b"
        with mock.patch.dict(os.environ, entorno, clear=True), mock.patch(
            "ai_providers.requests.post",
            return_value=FakeResponse(200, {"result": {"response": "dictamen"}}),
        ) as post:
            texto = chat(modelo, self.mensajes, catalog=self.catalog)
        self.assertEqual(texto, "dictamen")
        url = post.call_args.args[0]
        self.assertIn("/accounts/cuenta-123/ai/run/@cf/deepseek-ai/deepseek-r1-distill-qwen-32b", url)
        self.assertEqual(post.call_args.kwargs["json"]["messages"], self.mensajes)

    def test_error_http_no_expone_credenciales(self):
        with mock.patch.dict(
            os.environ, {"OPENROUTER_API_KEY": "secreto-123"}, clear=True
        ), mock.patch("ai_providers.requests.post", return_value=FakeResponse(403, {})):
            with self.assertRaises(ProviderError) as contexto:
                chat(
                    "openrouter/openai/gpt-oss-20b:free",
                    self.mensajes,
                    catalog=self.catalog,
                )
        mensaje = str(contexto.exception)
        self.assertNotIn("secreto-123", mensaje)
        self.assertNotIn("?key=", mensaje)
        self.assertIn("403", mensaje)

    def test_listado_de_modelos_del_proveedor(self):
        respuesta = FakeResponse(200, {"data": [{"id": "gpt-oss-120b"}, {"id": "otro-modelo"}]})
        with mock.patch.dict(os.environ, {}, clear=True), mock.patch(
            "ai_providers.requests.get", return_value=respuesta
        ):
            modelos = list_provider_models("ovhcloud")
        self.assertEqual(modelos, ["gpt-oss-120b", "otro-modelo"])

    def test_verificacion_detecta_modelos_ausentes_en_el_proveedor(self):
        respuesta = FakeResponse(200, {"data": [{"id": "gpt-oss-120b"}]})
        with mock.patch.dict(os.environ, {}, clear=True), mock.patch(
            "ai_providers.requests.get", return_value=respuesta
        ):
            informe = verify_catalog()
        ovh = informe["ovhcloud"]
        self.assertEqual(ovh["estado"], "ok")
        self.assertIn("gpt-oss-120b", ovh["en_catalogo"])
        self.assertIn("Qwen3.6-27B", ovh["en_catalogo_ausentes_en_proveedor"])
        self.assertEqual(informe["groq"]["estado"], "sin credenciales")

    def test_verificacion_marca_proveedores_sin_listado(self):
        with mock.patch.dict(
            os.environ, {"CLOUDFLARE_API_TOKEN": "t", "CLOUDFLARE_ACCOUNT_ID": "a"}, clear=True
        ):
            informe = verify_catalog()
        self.assertEqual(informe["cloudflare"]["estado"], "sin listado público")

    def test_protocolo_desconocido_falla(self):
        archivo = escribe_catalogo(
            {"raro": {"label": "Raro", "protocol": "soap", "base_url": "http://x", "env_key": "K",
                      "free": True, "card_required": False}},
            [{"id": "raro/m", "provider": "raro", "model": "m", "label": "M"}],
            {"audit": ["raro/m"]},
        )
        catalog = load_catalog(archivo)
        with mock.patch.dict(os.environ, {"K": "x"}, clear=True):
            with self.assertRaises(ProviderError):
                chat("raro/m", self.mensajes, catalog=catalog)


class CadenaDeRespaldoTests(unittest.TestCase):
    def setUp(self) -> None:
        self.catalog = load_catalog()
        self.mensajes = [{"role": "user", "content": "evalúa"}]
        self.entorno = {
            "CEREBRAS_API_KEY": "c",
            "GROQ_API_KEY": "g",
            "GEMINI_API_KEY": "m",
            "OPENROUTER_API_KEY": "o",
            "CLOUDFLARE_API_TOKEN": "t",
            "CLOUDFLARE_ACCOUNT_ID": "a",
        }

    def test_avanza_al_siguiente_proveedor_si_el_primero_falla(self):
        primero = "groq/openai/gpt-oss-120b"

        def falso_chat(model_id, messages, **kwargs):
            if model_id == primero:
                raise ProviderError("Error HTTP 500 del proveedor Groq.")
            return "respuesta de respaldo"

        with mock.patch.dict(os.environ, self.entorno, clear=True), mock.patch(
            "ai_providers.chat", side_effect=falso_chat
        ):
            resultado = chat_with_fallback("audit", self.mensajes, budget=QuotaBudget())
        self.assertEqual(resultado.source, "ai")
        self.assertEqual(resultado.text, "respuesta de respaldo")
        self.assertEqual(resultado.model_id, "cerebras/gpt-oss-120b")
        self.assertTrue(resultado.attempts)

    def test_respuesta_vacia_avanza_al_siguiente(self):
        with mock.patch.dict(os.environ, self.entorno, clear=True), mock.patch(
            "ai_providers.chat", side_effect=["", "   "] + ["buena"] * 10
        ):
            resultado = chat_with_fallback("audit", self.mensajes, budget=QuotaBudget())
        self.assertEqual(resultado.text, "buena")
        self.assertEqual(resultado.source, "ai")

    def test_si_todo_falla_queda_el_respaldo_local(self):
        with mock.patch.dict(os.environ, self.entorno, clear=True), mock.patch(
            "ai_providers.chat", side_effect=ProviderError("caído")
        ):
            resultado = chat_with_fallback("audit", self.mensajes, budget=QuotaBudget())
        self.assertEqual(resultado.source, "fallback_local")
        self.assertEqual(resultado.text, "")
        self.assertTrue(resultado.error)
        self.assertIn("caído", resultado.error)

    def test_sin_claves_se_intenta_el_proveedor_anonimo(self):
        with mock.patch.dict(os.environ, {}, clear=True), mock.patch(
            "ai_providers.chat", return_value="ok"
        ) as falso:
            resultado = chat_with_fallback("audit", self.mensajes, budget=QuotaBudget())
        self.assertEqual(falso.call_args.args[0], "ovhcloud/gpt-oss-120b")
        self.assertEqual(resultado.source, "ai")

    def test_sin_claves_y_sin_proveedor_anonimo_informa_el_motivo(self):
        archivo = escribe_catalogo(
            {"solo_clave": {"label": "Solo clave", "protocol": "openai", "base_url": "http://x",
                            "env_key": "K", "requires_key": True, "free": True,
                            "card_required": False}},
            [{"id": "solo_clave/m", "provider": "solo_clave", "model": "m", "label": "M"}],
            {"audit": ["solo_clave/m"]},
        )
        catalogo = load_catalog(archivo)
        with mock.patch.dict(os.environ, {}, clear=True), mock.patch("ai_providers.chat") as falso:
            resultado = chat_with_fallback(
                "audit", self.mensajes, budget=QuotaBudget(), catalog=catalogo
            )
        falso.assert_not_called()
        self.assertEqual(resultado.source, "fallback_local")
        self.assertIn("sin credenciales", resultado.error)

    def test_modelo_elegido_se_intenta_primero(self):
        with mock.patch.dict(os.environ, self.entorno, clear=True), mock.patch(
            "ai_providers.chat", return_value="ok"
        ) as falso:
            resultado = chat_with_fallback(
                "audit",
                self.mensajes,
                model_id="google/gemini-2.5-flash",
                budget=QuotaBudget(),
            )
        self.assertEqual(falso.call_args.args[0], "google/gemini-2.5-flash")
        self.assertEqual(resultado.model_id, "google/gemini-2.5-flash")

    def test_modelo_desconocido_usa_la_cadena_automatica(self):
        with mock.patch.dict(os.environ, self.entorno, clear=True), mock.patch(
            "ai_providers.chat", return_value="ok"
        ):
            resultado = chat_with_fallback(
                "audit", self.mensajes, model_id="inventado/xyz", budget=QuotaBudget()
            )
        self.assertEqual(resultado.source, "ai")
        self.assertIn("no está en el catálogo", resultado.error)


class PresupuestoTests(unittest.TestCase):
    def test_tope_diario_bloquea_el_proveedor(self):
        catalog = load_catalog()
        proveedor = catalog.providers["openrouter"]
        presupuesto = QuotaBudget()
        for _ in range(proveedor.rpd):
            presupuesto.consume(proveedor.id)
        permitido, motivo = presupuesto.allows(proveedor)
        self.assertFalse(permitido)
        self.assertIn("tope diario", motivo)

    def test_tope_por_minuto_bloquea_el_proveedor(self):
        catalog = load_catalog()
        proveedor = catalog.providers["cerebras"]
        presupuesto = QuotaBudget()
        for _ in range(proveedor.rpm):
            presupuesto.consume(proveedor.id)
        permitido, motivo = presupuesto.allows(proveedor)
        self.assertFalse(permitido)
        self.assertIn("tope por minuto", motivo)

    def test_retry_after_pone_el_proveedor_en_espera(self):
        catalog = load_catalog()
        proveedor = catalog.providers["groq"]
        presupuesto = QuotaBudget()
        presupuesto.block_for(proveedor.id, 30)
        permitido, motivo = presupuesto.allows(proveedor)
        self.assertFalse(permitido)
        self.assertIn("en espera", motivo)

    def test_reset_limpia_el_presupuesto(self):
        presupuesto = QuotaBudget()
        presupuesto.consume("x")
        presupuesto.block_for("x", 10)
        presupuesto.reset()
        self.assertEqual(presupuesto.snapshot(), {})

    def test_reset_all_limits_limpia_sesion_y_presupuesto(self):
        ai_providers.BUDGET.consume("cerebras")
        ai_providers.check_session_rate_limit()
        ai_providers.reset_all_limits()
        self.assertEqual(ai_providers.BUDGET.snapshot(), {})
        permitido, _ = ai_providers.check_session_rate_limit()
        self.assertTrue(permitido)
        ai_providers.reset_session_rate_limit()

    def test_limite_de_sesion(self):
        ai_providers._SESSION_TIMESTAMPS.clear()
        for _ in range(ai_providers.MAX_REQUESTS_PER_MINUTE):
            permitido, _ = ai_providers.check_session_rate_limit()
            self.assertTrue(permitido)
        permitido, motivo = ai_providers.check_session_rate_limit()
        self.assertFalse(permitido)
        self.assertIn("Límite de tasa", motivo)
        ai_providers._SESSION_TIMESTAMPS.clear()


class AuditoriaExtremoAExtremoTests(unittest.TestCase):
    """Valida el camino completo: selección de modelo, petición, parseo y metadatos."""

    def setUp(self):
        ai_providers.reset_all_limits()

    def test_auditoria_con_respuesta_remota_simulada(self):
        import ai_auditor

        texto_llm = (
            "```json\n"
            '{"fortalezas": ["F1", "F2"], "riesgos": ["R1"], '
            '"recomendaciones": ["C1"], "opinion_consultor": "Dictamen de prueba."}'
            "\n```"
        )
        respuesta = {"candidates": [{"content": {"parts": [{"text": texto_llm}]}}]}
        with mock.patch.dict(os.environ, {"GEMINI_API_KEY": "clave"}, clear=True), mock.patch(
            "ai_providers.requests.post", return_value=FakeResponse(200, respuesta)
        ):
            resultado = ai_auditor.run_ai_audit({"company_name": "Demo"})

        self.assertEqual(resultado["metadata"]["source"], "ai")
        self.assertEqual(resultado["metadata"]["model"], "google/gemini-2.5-flash")
        self.assertEqual(resultado["metadata"]["provider"], "Google AI Studio")
        self.assertEqual(resultado["fortalezas"], ["F1", "F2"])
        self.assertEqual(resultado["opinion_consultor"], "Dictamen de prueba.")
        self.assertNotIn("warning", resultado)

    def test_interpretacion_montecarlo_con_respuesta_remota_simulada(self):
        import ai_auditor

        partes = [
            {"text": "1) Indicadores Clave de Riesgo: analisis uno."},
            {"text": "2) Distribución del VAN y Escenarios: analisis dos."},
            {"text": "3) Veredicto para Inversionistas: analisis tres."},
        ]
        respuesta = {"candidates": [{"content": {"parts": partes}}]}
        with mock.patch.dict(os.environ, {"GEMINI_API_KEY": "clave"}, clear=True), mock.patch(
            "ai_providers.requests.post", return_value=FakeResponse(200, respuesta)
        ):
            resultado = ai_auditor.generate_monte_carlo_interpretation({"success_probability": 80.0})

        self.assertEqual(resultado["metadata"]["source"], "ai")
        self.assertIn("analisis uno", resultado["seccion1"])
        self.assertIn("analisis dos", resultado["seccion2"])
        self.assertIn("analisis tres", resultado["seccion3"])
        self.assertNotIn("warning", resultado)


class ResumenDelPlanTests(unittest.TestCase):
    """El plan completo no cabe en los limites gratuitos: se envia un resumen acotado."""

    def _plan_grande(self) -> dict:
        return {
            "company_name": "Empresa de prueba",
            "legal_structure": "S.A.",
            "geographic_scope": "Ecuador",
            "customer_focus": "industria",
            "purpose_statement": "proposito " * 200,
            "years": 5,
            "loan_amount": 290000.0,
            "base_revenue": 847800.0,
            "base_ebitda": 216474.38,
            "base_npv": 766886.0,
            "base_irr": 0.908,
            "base_payback": 2,
            "base_equity": 204254.38,
            "tables": {
                "products_df": {"records": [{"Línea": f"L{i}", "Cant. Esperada": 1000, "ruido": "x" * 500} for i in range(10)]},
                "team_df": {"records": [{"Rol": f"C{i}", "Personas": 1, "Salario base mensual": 600} for i in range(12)]},
                "expenses_df": {"records": [{"Gasto": f"G{i}", "Monto mensual": 500} for i in range(12)]},
                "investments_df": {"records": [{"Concepto": f"A{i}", "Importe": 15000} for i in range(25)]},
            },
            **{f"section_{i}": "contenido narrativo extenso " * 300 for i in range(1, 8)},
        }

    def test_el_resumen_cabe_en_el_presupuesto(self):
        import ai_auditor

        plan = self._plan_grande()
        grande = len(json.dumps(plan, ensure_ascii=False))
        for limite in (6000, 3000, 1500):
            resumen = ai_auditor.compactar_plan(plan, limite=limite)
            enviado = len(json.dumps(resumen, ensure_ascii=False))
            self.assertLessEqual(enviado, limite, f"límite {limite}: se enviarían {enviado}")
            self.assertLess(enviado, grande)

    def test_el_resumen_conserva_las_cifras_clave(self):
        import ai_auditor

        resumen = ai_auditor.compactar_plan(self._plan_grande())
        self.assertEqual(resumen["empresa"], "Empresa de prueba")
        self.assertEqual(resumen["indicadores"]["base_npv"], 766886.0)
        self.assertEqual(resumen["indicadores"]["base_irr"], 0.908)
        self.assertTrue(resumen["lineas"], "debe conservar las líneas de negocio")
        self.assertTrue(resumen["inversiones"], "debe conservar las inversiones")

    def test_el_resumen_no_arrastra_campos_irrelevantes(self):
        import ai_auditor

        resumen = ai_auditor.compactar_plan(self._plan_grande())
        self.assertNotIn("ruido", json.dumps(resumen, ensure_ascii=False))

    def test_un_plan_pequeno_no_se_altera(self):
        import ai_auditor

        plan = {"company_name": "Pequeña", "base_npv": 10.0, "tables": {}}
        resumen = ai_auditor.compactar_plan(plan, limite=6000)
        self.assertEqual(resumen["empresa"], "Pequeña")
        self.assertEqual(resumen["indicadores"]["base_npv"], 10.0)


class AvisoDeConfiguracionTests(unittest.TestCase):
    def setUp(self):
        ai_providers.reset_all_limits()

    def test_sin_claves_sigue_habiendo_proveedor_anonimo(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            self.assertTrue(ai_providers.has_any_configured_provider())
            modelos = available_models()
            self.assertTrue(ai_providers.has_any_configured_provider())
        self.assertEqual({m.provider for m in modelos}, {"ovhcloud", "kilocode"})

    def test_el_texto_de_ayuda_indica_donde_obtener_claves(self):
        ayuda = ai_providers.configuration_help()
        self.assertIn(".env", ayuda)
        self.assertIn("aistudio.google.com", ayuda)
        self.assertIn("gratuitas", ayuda)
        self.assertNotIn("?key=", ayuda)

    def test_con_una_clave_hay_proveedor_configurado(self):
        with mock.patch.dict(os.environ, {"GROQ_API_KEY": "x"}, clear=True):
            self.assertTrue(ai_providers.has_any_configured_provider())

    def test_sin_claves_se_usa_el_proveedor_sin_registro(self):
        """Sin ninguna clave configurada la app debe seguir obteniendo dictamen remoto."""
        import ai_auditor

        respuesta = {"choices": [{"message": {"content": '{"fortalezas": ["F"], "riesgos": ["R"]}'}}]}
        with mock.patch.dict(os.environ, {}, clear=True), mock.patch(
            "ai_providers.requests.post", return_value=FakeResponse(200, respuesta)
        ):
            resultado = ai_auditor.run_ai_audit({})
        self.assertEqual(resultado["metadata"]["source"], "ai")
        self.assertTrue(resultado["metadata"]["model"].startswith("ovhcloud/"))
        self.assertNotIn("warning", resultado)

    def test_sin_claves_y_con_el_proveedor_anonimo_caido_se_usa_el_respaldo(self):
        import ai_auditor

        with mock.patch.dict(os.environ, {}, clear=True), mock.patch(
            "ai_providers.requests.post", return_value=FakeResponse(503, {})
        ):
            resultado = ai_auditor.run_ai_audit({})
        self.assertEqual(resultado["metadata"]["source"], "fallback_local")
        self.assertIn("respaldo local", resultado["warning"])
        self.assertTrue(resultado["metadata"]["attempts"])

    def test_con_proveedor_configurado_pero_caido_el_aviso_es_tecnico(self):
        import ai_auditor

        with mock.patch.dict(os.environ, {"GROQ_API_KEY": "x"}, clear=True):
            with mock.patch("ai_providers.chat", side_effect=ProviderError("caído")):
                resultado = ai_auditor.run_ai_audit({})
        self.assertEqual(resultado["metadata"]["source"], "fallback_local")
        self.assertIn("respaldo local", resultado["warning"])
        self.assertIn("caído", resultado["warning"])


class ResumenTests(unittest.TestCase):
    def test_catalog_summary_es_serializable_y_coherente(self):
        resumen = catalog_summary()
        json.dumps(resumen, ensure_ascii=False)  # debe ser serializable
        self.assertGreater(resumen["total_modelos"], 0)
        self.assertTrue(resumen["proveedores"])
        self.assertTrue(all(p["gratuito"] for p in resumen["proveedores"]))
        self.assertIn("SOLO MODELOS LIBRES", resumen["politica"])


if __name__ == "__main__":
    unittest.main()
