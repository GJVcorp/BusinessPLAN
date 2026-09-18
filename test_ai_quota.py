"""Pruebas de la gestión de cuotas: persistencia, límites por usuario y Retry-After."""

from __future__ import annotations

import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import ai_providers
from ai_providers import ProviderError, chat_with_fallback, load_catalog, quota_snapshot
from ai_quota import (
    WINDOW_DAY,
    WINDOW_MINUTE,
    QuotaBudget,
    QuotaStore,
)


def setUpModule():
    """Aísla esta suite del entorno real: sin .env y con contador de cuota en memoria."""
    import ai_providers
    from ai_quota import QuotaBudget

    ai_providers.ENV_AUTOLOAD = False
    ai_providers.BUDGET = QuotaBudget()

class FakeResponse:
    def __init__(self, status_code: int = 200, payload: dict | None = None, headers: dict | None = None):
        self.status_code = status_code
        self._payload = payload if payload is not None else {}
        self.headers = headers or {}

    def json(self) -> dict:
        return self._payload


def catalogo_temporal(limites: dict, usuarios: dict | None = None) -> Path:
    archivo = Path(tempfile.mkdtemp()) / "catalogo.json"
    archivo.write_text(
        json.dumps(
            {
                "catalog_version": 1,
                "providers": {
                    "uno": {
                        "label": "Proveedor Uno",
                        "protocol": "openai",
                        "base_url": "http://uno",
                        "env_key": "CLAVE_UNO",
                        "requires_key": True,
                        "free": True,
                        "card_required": False,
                        **limites.get("uno", {}),
                    },
                    "dos": {
                        "label": "Proveedor Dos",
                        "protocol": "openai",
                        "base_url": "http://dos",
                        "env_key": "CLAVE_DOS",
                        "requires_key": True,
                        "free": True,
                        "card_required": False,
                        **limites.get("dos", {}),
                    },
                },
                "models": [
                    {"id": "uno/m1", "provider": "uno", "model": "m1", "label": "Uno M1"},
                    {"id": "dos/m2", "provider": "dos", "model": "m2", "label": "Dos M2"},
                ],
                "chains": {"audit": ["uno/m1", "dos/m2", "local"]},
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    return archivo


class QuotaStoreTests(unittest.TestCase):
    def setUp(self) -> None:
        self.ruta = Path(tempfile.mkdtemp()) / "cuota.sqlite3"
        self.store = QuotaStore(self.ruta)

    def test_la_cuota_sobrevive_al_reinicio_del_proceso(self):
        self.store.reservar("groq", "ana")
        self.store.reservar("groq", "ana")
        otra_instancia = QuotaStore(self.ruta)
        self.assertEqual(otra_instancia.contar("groq", WINDOW_DAY), 2)
        self.assertEqual(otra_instancia.contar("groq", WINDOW_DAY, "ana"), 2)
        self.assertEqual(otra_instancia.contar("groq", WINDOW_DAY, "luis"), 0)

    def test_cuenta_por_ventana(self):
        self.store.reservar("groq", "ana")
        self.assertEqual(self.store.contar("groq", WINDOW_MINUTE), 1)
        self.assertEqual(self.store.contar("groq", WINDOW_DAY), 1)

    def test_bloqueo_persistente_y_no_se_acorta(self):
        self.store.bloquear("groq", 30)
        primero = self.store.bloqueado_hasta("groq")
        self.assertGreater(primero, 0)
        # Un bloqueo más corto no debe adelantar el vigente.
        self.store.bloquear("groq", 5)
        self.assertGreaterEqual(self.store.bloqueado_hasta("groq"), primero - 0.001)
        # El bloqueo sobrevive a una instancia nueva.
        self.assertGreater(QuotaStore(self.ruta).bloqueado_hasta("groq"), 0)

    def test_resumen_por_proveedor_y_usuario(self):
        self.store.reservar("groq", "ana")
        self.store.reservar("cerebras", "luis")
        self.assertEqual(self.store.total_por_proveedor(), {"groq": 1, "cerebras": 1})
        self.assertEqual(self.store.total_por_usuario(), {"ana": 1, "luis": 1})

    def test_marcar_fallo_y_limpieza(self):
        self.store.reservar("groq", "ana")
        self.store.marcar_fallo("groq", "ana")
        with self.store._connect() as conexion:
            exito = conexion.execute("SELECT exito FROM consumo").fetchone()[0]
        self.assertEqual(exito, 0)
        self.assertEqual(self.store.limpiar(antiguedad=-1), 1)


class QuotaBudgetTests(unittest.TestCase):
    def setUp(self) -> None:
        self.ruta = Path(tempfile.mkdtemp()) / "cuota.sqlite3"
        self.budget = QuotaBudget(store=QuotaStore(self.ruta), user_daily_cap=2)
        self.catalogo = load_catalog()

    def test_tope_diario_del_proveedor(self):
        proveedor = self.catalogo.providers["openrouter"]
        for _ in range(proveedor.rpd):
            self.budget.consume(proveedor.id)
        permitido, motivo = self.budget.allows(proveedor)
        self.assertFalse(permitido)
        self.assertIn("tope diario", motivo)

    def test_tope_por_minuto_del_proveedor(self):
        proveedor = self.catalogo.providers["cerebras"]
        for _ in range(proveedor.rpm):
            self.budget.consume(proveedor.id)
        permitido, motivo = self.budget.allows(proveedor)
        self.assertFalse(permitido)
        self.assertIn("tope por minuto", motivo)

    def test_tope_personal_protege_la_cuota_compartida(self):
        proveedor = self.catalogo.providers["cerebras"]
        self.budget.consume(proveedor.id, usuario="ana")
        self.budget.consume(proveedor.id, usuario="ana")
        permitido, motivo = self.budget.allows(proveedor, usuario="ana")
        self.assertFalse(permitido)
        self.assertIn("tope personal", motivo)
        # Otro usuario sigue teniendo cuota: el tope es por persona, no global.
        permitido_otro, _ = self.budget.allows(proveedor, usuario="luis")
        self.assertTrue(permitido_otro)

    def test_cuota_restante(self):
        proveedor = self.catalogo.providers["openrouter"]
        inicial = self.budget.remaining(proveedor)
        self.budget.consume(proveedor.id)
        self.assertEqual(self.budget.remaining(proveedor), inicial - 1)
        sin_tope = self.catalogo.providers["cloudflare"]
        self.assertEqual(self.budget.remaining(sin_tope), sin_tope.rpd)

    def test_bloqueo_y_reinicio(self):
        proveedor = self.catalogo.providers["groq"]
        self.budget.block_for(proveedor.id, 30)
        permitido, motivo = self.budget.allows(proveedor)
        self.assertFalse(permitido)
        self.assertIn("en espera", motivo)
        self.budget.reset()
        self.assertTrue(self.budget.allows(proveedor)[0])

    def test_uso_por_usuario(self):
        self.budget.consume("groq", usuario="ana")
        self.budget.consume("groq", usuario="ana")
        self.budget.consume("cerebras", usuario="luis")
        self.assertEqual(self.budget.user_usage("ana"), 2)
        self.assertEqual(self.budget.user_usage("luis"), 1)
        self.assertEqual(self.budget.user_usage(""), 0)


class IntegracionCuotaTests(unittest.TestCase):
    def setUp(self) -> None:
        ai_providers.reset_all_limits()
        self.entorno = {"CLAVE_UNO": "1", "CLAVE_DOS": "2"}

    def test_la_cadena_salta_al_proveedor_con_cuota_disponible(self):
        archivo = catalogo_temporal({"uno": {"rpd": 1}, "dos": {"rpd": 10}})
        catalogo = load_catalog(archivo)
        presupuesto = QuotaBudget(store=QuotaStore(Path(tempfile.mkdtemp()) / "q.sqlite3"))
        presupuesto.consume("uno", usuario="ana")  # agota el proveedor uno

        with mock.patch.dict(os.environ, self.entorno, clear=True), mock.patch(
            "ai_providers.chat", return_value="ok"
        ) as falso:
            resultado = chat_with_fallback(
                "audit", [{"role": "user", "content": "x"}], budget=presupuesto, catalog=catalogo
            )
        self.assertEqual(resultado.model_id, "dos/m2")
        self.assertEqual(falso.call_args.args[0], "dos/m2")

    def test_sin_cuota_en_ningun_proveedor_se_usa_el_respaldo(self):
        archivo = catalogo_temporal({"uno": {"rpd": 1}, "dos": {"rpd": 1}})
        catalogo = load_catalog(archivo)
        presupuesto = QuotaBudget(store=QuotaStore(Path(tempfile.mkdtemp()) / "q.sqlite3"))
        presupuesto.consume("uno")
        presupuesto.consume("dos")

        with mock.patch.dict(os.environ, self.entorno, clear=True), mock.patch(
            "ai_providers.chat"
        ) as falso:
            resultado = chat_with_fallback(
                "audit", [{"role": "user", "content": "x"}], budget=presupuesto, catalog=catalogo
            )
        falso.assert_not_called()
        self.assertEqual(resultado.source, "fallback_local")
        self.assertIn("tope diario", resultado.error)

    def test_retry_after_bloquea_el_proveedor(self):
        archivo = catalogo_temporal({"uno": {"rpd": 50}, "dos": {"rpd": 50}})
        catalogo = load_catalog(archivo)
        presupuesto = QuotaBudget(store=QuotaStore(Path(tempfile.mkdtemp()) / "q.sqlite3"))

        def falso_post(url, **kwargs):
            return FakeResponse(429, {}, headers={"Retry-After": "45"})

        with mock.patch.dict(os.environ, self.entorno, clear=True), mock.patch(
            "ai_providers.requests.post", side_effect=falso_post
        ):
            resultado = chat_with_fallback(
                "audit", [{"role": "user", "content": "x"}], budget=presupuesto, catalog=catalogo
            )
        self.assertEqual(resultado.source, "fallback_local")
        # Ambos proveedores quedaron bloqueados por el 429 y el consumo se contabilizó.
        self.assertGreater(presupuesto._store.bloqueado_hasta("uno"), 0)
        self.assertGreater(presupuesto._store.bloqueado_hasta("dos"), 0)
        self.assertEqual(presupuesto.snapshot(), {"uno": 1, "dos": 1})

    def test_el_consumo_se_registra_por_usuario(self):
        archivo = catalogo_temporal({"uno": {"rpd": 50}, "dos": {"rpd": 50}})
        catalogo = load_catalog(archivo)
        presupuesto = QuotaBudget(store=QuotaStore(Path(tempfile.mkdtemp()) / "q.sqlite3"))
        with mock.patch.dict(os.environ, self.entorno, clear=True), mock.patch(
            "ai_providers.chat", return_value="ok"
        ):
            chat_with_fallback(
                "audit",
                [{"role": "user", "content": "x"}],
                budget=presupuesto,
                catalog=catalogo,
                usuario="ana",
            )
        self.assertEqual(presupuesto.user_usage("ana"), 1)


class RotacionDeClavesTests(unittest.TestCase):
    """Cada clave es una cuenta distinta: si una da 429, se usa la siguiente."""

    def setUp(self) -> None:
        ai_providers.reset_all_limits()
        self.presupuesto = QuotaBudget(store=QuotaStore(Path(tempfile.mkdtemp()) / "q.sqlite3"))

    def test_se_leen_las_claves_numeradas(self):
        with mock.patch.dict(
            os.environ, {"CLAVE_UNO": "a", "CLAVE_UNO_2": "b", "CLAVE_UNO_3": "c"}, clear=True
        ):
            catalogo = load_catalog(catalogo_temporal({}))
            credenciales = ai_providers.provider_credentials(catalogo.providers["uno"])
        self.assertEqual([indice for indice, _, _ in credenciales], [0, 1, 2])
        self.assertEqual([clave for _, clave, _ in credenciales], ["a", "b", "c"])

    def test_rota_a_la_segunda_clave_tras_un_429(self):
        catalogo = load_catalog(catalogo_temporal({"uno": {"rpd": 5}}))
        vistas: list[str] = []

        def falso_post(url, **kwargs):
            autorizacion = str(kwargs.get("headers", {}).get("Authorization", ""))
            vistas.append(autorizacion)
            if autorizacion.endswith("primera"):
                return FakeResponse(429, {}, headers={"Retry-After": "30"})
            return FakeResponse(200, {"choices": [{"message": {"content": "ok"}}]})

        entorno = {"CLAVE_UNO": "primera", "CLAVE_UNO_2": "segunda"}
        with mock.patch.dict(os.environ, entorno, clear=True), mock.patch(
            "ai_providers.requests.post", side_effect=falso_post
        ):
            resultado = chat_with_fallback(
                "audit", [{"role": "user", "content": "x"}], budget=self.presupuesto, catalog=catalogo
            )

        self.assertEqual(resultado.source, "ai")
        self.assertIn("Bearer primera", vistas)
        self.assertIn("Bearer segunda", vistas)
        # La primera cuenta queda bloqueada por el 429; la segunda registra el consumo correcto.
        self.assertGreater(self.presupuesto._store.bloqueado_hasta("uno"), 0)
        self.assertEqual(self.presupuesto.snapshot().get("uno#1"), 1)

    def test_si_todas_las_claves_fallan_se_usa_el_respaldo(self):
        catalogo = load_catalog(catalogo_temporal({"uno": {"rpd": 5}}))
        entorno = {"CLAVE_UNO": "a", "CLAVE_UNO_2": "b"}
        with mock.patch.dict(os.environ, entorno, clear=True), mock.patch(
            "ai_providers.requests.post", return_value=FakeResponse(429, {}, headers={"Retry-After": "30"})
        ):
            resultado = chat_with_fallback(
                "audit", [{"role": "user", "content": "x"}], budget=self.presupuesto, catalog=catalogo
            )
        self.assertEqual(resultado.source, "fallback_local")
        self.assertTrue(self.presupuesto._store.bloqueado_hasta("uno"))
        self.assertTrue(self.presupuesto._store.bloqueado_hasta("uno#1"))

    def test_el_panel_muestra_las_claves(self):
        with mock.patch.dict(
            os.environ, {"CLAVE_UNO": "a", "CLAVE_UNO_2": "b"}, clear=True
        ), mock.patch("ai_providers.load_catalog", return_value=load_catalog(catalogo_temporal({}))):
            resumen = quota_snapshot()
        fila = next(f for f in resumen["proveedores"] if "Uno" in f["Proveedor"])
        self.assertEqual(fila["Claves"], "2")
        self.assertGreaterEqual(resumen["claves_totales"], 2)


class SnapshotTests(unittest.TestCase):
    def test_quota_snapshot_describe_la_situacion(self):
        resumen = quota_snapshot()
        self.assertIn("proveedores", resumen)
        self.assertIn("tope_por_usuario", resumen)
        self.assertTrue(resumen["proveedores"])
        for fila in resumen["proveedores"]:
            for campo in ("Proveedor", "Claves", "Usadas hoy", "Restantes", "Disponible ahora"):
                self.assertIn(campo, fila)
        json.dumps(resumen, ensure_ascii=False)

    def test_quota_snapshot_refleja_el_tope_personal(self):
        presupuesto = QuotaBudget(user_daily_cap=1)
        presupuesto.consume("groq", usuario="ana")
        permitido, motivo = presupuesto.allows(
            load_catalog().providers["groq"], usuario="ana"
        )
        self.assertFalse(permitido)
        self.assertIn("tope personal", motivo)


if __name__ == "__main__":
    unittest.main()
