"""Suite de integridad: verifica funcionamiento y coherencia de todo el sistema.

Complementa a `test_finance.py`, `test_regressions.py` y `test_niif_mapping.py` con
verificaciones cruzadas sobre varias configuraciones del plan:
identidades del motor, coherencia del Montecarlo, cuadre del formulario NIIF,
esquema del borrador JSON, higiene del código y alineación de la versión.
"""

from __future__ import annotations

import ast
import json
import re
import time
import unittest
import zlib
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

import numpy as np
import numpy_financial as npf

from finance import (
    InvestmentItem,
    ProductLine,
    calculate_all_scenarios,
    calculate_scenario,
    run_monte_carlo_simulation,
)
from niif_mapping import build_projection, load_catalog
from test_finance import sample_inputs

ROOT = Path(__file__).resolve().parent

CONFIGURACIONES = {
    "base": {},
    "sin_regimen_ecuador": {"apply_ecuador_labor_benefits": False},
    "sin_iva": {"vat_enabled": False},
    "horizonte_7": {"years": 7},
    "inversion_en_anio_2": {
        "investment_items": (InvestmentItem("Equipo", 10_000, 5, 2),),
    },
    "con_perdida": {
        "product_lines": (ProductLine("Producto", 200, 2.0, 4.0, 0.10, "kg"),),
    },
}


def configuracion(nombre: str):
    return replace(sample_inputs(), **CONFIGURACIONES[nombre])


class FinancialIntegrityTests(unittest.TestCase):
    def test_balance_balances_in_every_scenario_and_configuration(self):
        for nombre in CONFIGURACIONES:
            inputs = configuracion(nombre)
            for escenario, result in calculate_all_scenarios(inputs).items():
                balance = result["balance_sheet"]
                for _, row in balance.iterrows():
                    self.assertAlmostEqual(
                        row["TOTAL ACTIVO"],
                        row["TOTAL PASIVO + PATRIMONIO"],
                        places=6,
                        msg=f"{nombre}/{escenario} año {row['Año']}",
                    )

    def test_profit_and_loss_identities(self):
        for nombre in CONFIGURACIONES:
            inputs = configuracion(nombre)
            for escenario, result in calculate_all_scenarios(inputs).items():
                pnl = result["annual_pnl"]
                for _, row in pnl.iterrows():
                    contexto = f"{nombre}/{escenario} año {row['Año']}"
                    self.assertAlmostEqual(
                        row["EBITDA"],
                        row["Margen bruto"] - row["Personal"] - row["Gastos generales"],
                        places=6,
                        msg=contexto,
                    )
                    self.assertAlmostEqual(
                        row["EBIT"], row["EBITDA"] - row["Amortizaciones"], places=6, msg=contexto
                    )
                    self.assertAlmostEqual(
                        row["Utilidad antes de participación e impuestos"],
                        row["EBIT"] - row["Resultados financieros"],
                        places=6,
                        msg=contexto,
                    )
                    base = row["Utilidad antes de participación e impuestos"]
                    esperado_participacion = (
                        max(base, 0.0) * inputs.worker_profit_sharing_rate
                        if inputs.apply_ecuador_labor_benefits
                        else 0.0
                    )
                    self.assertAlmostEqual(
                        row["Participación trabajadores (15%)"],
                        esperado_participacion,
                        places=6,
                        msg=contexto,
                    )
                    self.assertAlmostEqual(
                        row["Beneficio antes de impuestos"],
                        base - esperado_participacion,
                        places=6,
                        msg=contexto,
                    )
                    self.assertAlmostEqual(
                        row["Impuestos"],
                        max(row["Beneficio antes de impuestos"], 0.0) * inputs.income_tax_rate,
                        places=6,
                        msg=contexto,
                    )
                    self.assertAlmostEqual(
                        row["Beneficio después de impuestos"],
                        row["Beneficio antes de impuestos"] - row["Impuestos"],
                        places=6,
                        msg=contexto,
                    )
                    self.assertGreaterEqual(row["Reserva legal (apropiación)"], 0.0, msg=contexto)

    def test_equity_breakdown_sums_to_equity(self):
        for nombre in CONFIGURACIONES:
            inputs = configuracion(nombre)
            result = calculate_scenario(inputs)
            for _, row in result["balance_sheet"].iterrows():
                self.assertAlmostEqual(
                    row["Capital"] + row["Reservas"] + row["Resultados acumulados"],
                    row["Fondos propios"],
                    places=6,
                    msg=f"{nombre} año {row['Año']}",
                )

    def test_legal_reserve_respects_capital_cap(self):
        for nombre in CONFIGURACIONES:
            inputs = configuracion(nombre)
            result = calculate_scenario(inputs)
            capital = result["subscribed_capital"]
            tope = capital * inputs.legal_reserve_capital_cap_ratio
            if not inputs.apply_ecuador_labor_benefits:
                tope = 0.0
            self.assertLessEqual(
                result["annual_legal_reserve"], tope + 1e-6, msg=f"{nombre}: tope {tope}"
            )

    def test_npv_irr_and_payback_are_reproducible(self):
        for nombre in CONFIGURACIONES:
            inputs = configuracion(nombre)
            result = calculate_scenario(inputs)
            flujos = result["investment_cash_flows"]
            self.assertEqual(flujos[0], -result["initial_funding_need"])
            self.assertAlmostEqual(
                result["npv"],
                float(npf.npv(inputs.annual_discount_rate, flujos)),
                places=6,
                msg=nombre,
            )
            tir = npf.irr(flujos)
            if np.isfinite(tir):
                self.assertAlmostEqual(result["irr_annual"], float(tir), places=9, msg=nombre)
            acumulado = flujos[0]
            payback = None
            for indice, flujo in enumerate(flujos[1:], start=1):
                acumulado += flujo
                if acumulado >= 0:
                    payback = indice
                    break
            self.assertEqual(result["payback_year"], payback, msg=nombre)

    def test_monthly_totals_match_annual_totals(self):
        for nombre in ("base", "horizonte_7"):
            inputs = configuracion(nombre)
            result = calculate_scenario(inputs)
            self.assertAlmostEqual(
                float(result["monthly_pnl"]["Utilidad neta"].sum()),
                float(result["annual_pnl"].loc[0, "Beneficio después de impuestos"]),
                places=6,
                msg=nombre,
            )
            self.assertAlmostEqual(
                float(result["monthly_cash_flow"]["Flujo neto mes"].sum()),
                float(result["annual_cash_flow"].loc[0, "Flujo neto año"]),
                places=6,
                msg=nombre,
            )

    def test_loss_making_plan_has_no_participation_nor_tax(self):
        inputs = configuracion("con_perdida")
        result = calculate_scenario(inputs)
        perdidas = result["annual_pnl"][result["annual_pnl"]["Beneficio antes de impuestos"] < 0]
        if not perdidas.empty:
            self.assertTrue((perdidas["Participación trabajadores (15%)"] == 0).all())
            self.assertTrue((perdidas["Impuestos"] == 0).all())


class MonteCarloIntegrityTests(unittest.TestCase):
    def test_metrics_are_coherent_and_reproducible(self):
        inputs = configuracion("base")
        primera = run_monte_carlo_simulation(inputs, iterations=500, seed=42)
        segunda = run_monte_carlo_simulation(inputs, iterations=500, seed=42)
        np.testing.assert_allclose(primera.npv_array, segunda.npv_array)
        self.assertEqual(len(primera.npv_array), 500)
        self.assertEqual(len(primera.irr_array), 500)
        self.assertLessEqual(primera.p10_npv, primera.p50_npv)
        self.assertLessEqual(primera.p50_npv, primera.p90_npv)
        self.assertAlmostEqual(
            primera.var_95_npv, float(np.percentile(primera.npv_array, 5)), places=6
        )
        self.assertAlmostEqual(
            primera.success_probability,
            round(float(np.mean(primera.npv_array > 0) * 100.0), 1),
            places=6,
        )
        self.assertAlmostEqual(primera.mean_npv, float(np.mean(primera.npv_array)), places=6)
        self.assertAlmostEqual(primera.std_npv, float(np.std(primera.npv_array)), places=6)


class NiifIntegrityTests(unittest.TestCase):
    def test_form_checks_pass_in_every_scenario_and_configuration(self):
        for nombre in CONFIGURACIONES:
            inputs = configuracion(nombre)
            for escenario, result in calculate_all_scenarios(inputs).items():
                projection = build_projection(inputs, result)
                for check in projection["checks"]:
                    self.assertTrue(
                        check["ok"],
                        f"{nombre}/{escenario} {check['codigo']}: desviación {check['desviacion']}",
                    )
                self.assertTrue(projection["cuadre"]["ok"], f"{nombre}/{escenario}")

    def test_form_totals_match_the_engine(self):
        for nombre in CONFIGURACIONES:
            inputs = configuracion(nombre)
            result = calculate_scenario(inputs)
            projection = build_projection(inputs, result)
            esf = {row["code"]: row["values"] for row in projection["esf"]}
            eri = {row["code"]: row["values"] for row in projection["eri"]}
            balance = result["balance_sheet"].set_index("Año")
            pnl = result["annual_pnl"].set_index("Año")
            for year in projection["years"]:
                self.assertAlmostEqual(
                    esf["1"][year], float(balance.loc[year, "TOTAL ACTIVO"]), places=2, msg=nombre
                )
                self.assertAlmostEqual(
                    esf["3"][year], float(balance.loc[year, "Fondos propios"]), places=2, msg=nombre
                )
                self.assertAlmostEqual(
                    eri["401"][year], float(pnl.loc[year, "Ventas"]), places=2, msg=nombre
                )
                self.assertAlmostEqual(
                    eri["707"][year],
                    float(pnl.loc[year, "Beneficio después de impuestos"]),
                    places=2,
                    msg=nombre,
                )
                self.assertAlmostEqual(
                    esf["307"][year], eri["707"][year], places=2, msg=nombre
                )

    def test_catalogs_are_complete_ordered_and_unique(self):
        for kind, esperado in (("esf", 376), ("eri", 246)):
            catalogo = load_catalog(kind)
            self.assertEqual(len(catalogo), esperado, kind)
            codigos = [row["code"] for row in catalogo]
            self.assertEqual(len(codigos), len(set(codigos)), f"{kind}: códigos duplicados")
            existentes = set(codigos)
            for row in catalogo:
                padre = row.get("parent") or ""
                if padre:
                    self.assertIn(padre, existentes, f"{kind}: padre ausente de {row['code']}")
                self.assertTrue(str(row["label"]).strip(), f"{kind}: etiqueta vacía en {row['code']}")


class AntirreboteTests(unittest.TestCase):
    """El segundo clic no debe lanzar otra consulta de IA."""

    def setUp(self) -> None:
        self.estado: dict[str, object] = {}

    def test_el_primer_clic_pasa_y_el_segundo_no(self):
        from ui_helpers import clic_repetido

        self.assertFalse(clic_repetido(self.estado, "auditoria", ahora=1000.0))
        self.assertTrue(clic_repetido(self.estado, "auditoria", ahora=1000.5))
        self.assertTrue(clic_repetido(self.estado, "auditoria", ahora=1020.0))

    def test_pasada_la_ventana_el_clic_vuelve_a_pasar(self):
        from ui_helpers import clic_repetido

        clic_repetido(self.estado, "auditoria", segundos=25.0, ahora=1000.0)
        self.assertFalse(clic_repetido(self.estado, "auditoria", segundos=25.0, ahora=1030.0))

    def test_claves_distintas_no_se_estorban(self):
        from ui_helpers import clic_repetido

        self.assertFalse(clic_repetido(self.estado, "auditoria", ahora=1000.0))
        self.assertFalse(clic_repetido(self.estado, "dictamen", ahora=1000.1))

    def test_estado_previo_corrupto_no_rompe(self):
        from ui_helpers import clic_repetido

        self.estado["_ultimo_clic_auditoria"] = "no es un numero"
        self.assertFalse(clic_repetido(self.estado, "auditoria", ahora=1000.0))


class SourceHygieneTests(unittest.TestCase):
    def _tree(self, nombre: str) -> ast.Module:
        return ast.parse((ROOT / nombre).read_text(encoding="utf-8"))

    def test_no_duplicate_top_level_functions(self):
        for nombre in ("GJVbp.py", "finance.py", "exporters.py", "ai_auditor.py", "niif_mapping.py"):
            nombres = [
                node.name
                for node in self._tree(nombre).body
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))
            ]
            duplicados = {item for item in nombres if nombres.count(item) > 1}
            self.assertFalse(duplicados, f"{nombre}: definiciones duplicadas {duplicados}")

    def test_removed_apis_are_not_used(self):
        fuente = (ROOT / "GJVbp.py").read_text(encoding="utf-8")
        self.assertNotIn("importlib.reload", fuente)
        self.assertNotIn("components.", fuente)
        self.assertNotIn("components.v1", fuente)

    def test_forbidden_declaration_is_absent_from_documents(self):
        from legal_constraints import FORBIDDEN_DECLARATION_MARKERS

        for nombre in ("exporters.py", "GJVbp.py", "niif_mapping.py"):
            ruta = ROOT / nombre
            if not ruta.exists():
                continue
            contenido = ruta.read_text(encoding="utf-8").lower()
            for marcador in FORBIDDEN_DECLARATION_MARKERS:
                self.assertNotIn(marcador.lower(), contenido, f"{nombre}: {marcador}")

    def test_growth_columns_document_the_proportion_convention(self):
        fuente = (ROOT / "GJVbp.py").read_text(encoding="utf-8")
        self.assertIn("Crecimiento anual (0.05 = 5 %)", fuente)
        self.assertIn("proporción anual", fuente)

    def test_every_seeded_state_key_is_either_portable_or_declared_transient(self):
        fuente = (ROOT / "GJVbp.py").read_text(encoding="utf-8")
        tree = ast.parse(fuente)
        sembradas = {
            node.args[0].value
            for node in ast.walk(tree)
            if isinstance(node, ast.Call)
            and isinstance(node.func, ast.Attribute)
            and node.func.attr == "setdefault"
            and node.args
            and isinstance(node.args[0], ast.Constant)
            and isinstance(node.args[0].value, str)
        }
        conjuntos: dict[str, set[str]] = {}
        for node in tree.body:
            if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name):
                nombre = node.targets[0].id
                if nombre.startswith("DRAFT_") and isinstance(node.value, ast.Set):
                    conjuntos[nombre] = {
                        element.value
                        for element in node.value.elts
                        if isinstance(element, ast.Constant) and isinstance(element.value, str)
                    }
        no_portables: set[str] = set()
        for node in tree.body:
            if (
                isinstance(node, ast.Assign)
                and isinstance(node.targets[0], ast.Name)
                and node.targets[0].id == "STATE_KEYS_NO_PORTABLES"
                and isinstance(node.value, ast.Set)
            ):
                no_portables = {
                    element.value
                    for element in node.value.elts
                    if isinstance(element, ast.Constant) and isinstance(element.value, str)
                }
        cubiertas = set().union(*conjuntos.values()) | no_portables
        faltantes = sorted(key for key in sembradas if key not in cubiertas)
        self.assertFalse(
            faltantes,
            f"claves de estado que no se guardan en el borrador: {faltantes}",
        )

    def test_clear_draft_resets_typed_keys_with_valid_values(self):
        """Tras 'Limpiar y comenzar de nuevo' ninguna clave numérica o booleana puede quedar en ''."""
        tree = self._tree("GJVbp.py")
        tipadas: set[str] = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
                if node.func.attr in {
                    "number_input",
                    "slider",
                    "toggle",
                    "checkbox",
                    "selectbox",
                    "radio",
                    "select_slider",
                }:
                    for kw in node.keywords:
                        if (
                            kw.arg == "key"
                            and isinstance(kw.value, ast.Constant)
                            and isinstance(kw.value.value, str)
                        ):
                            tipadas.add(kw.value.value)

        reinicio_valido: set[str] = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.FunctionDef) and node.name == "clear_draft":
                for sub_nodo in ast.walk(node):
                    if isinstance(sub_nodo, ast.Dict):
                        for clave, valor in zip(sub_nodo.keys, sub_nodo.values):
                            if not (
                                isinstance(clave, ast.Constant) and isinstance(clave.value, str)
                            ):
                                continue
                            # Solo la cadena vacia es invalida: un selectbox si admite texto.
                            es_vacio = (
                                isinstance(valor, ast.Constant) and valor.value == ""
                            )
                            if not es_vacio:
                                reinicio_valido.add(clave.value)

        escalares: set[str] = set()
        for node in tree.body:
            if (
                isinstance(node, ast.Assign)
                and isinstance(node.targets[0], ast.Name)
                and node.targets[0].id == "DRAFT_SCALAR_KEYS"
                and isinstance(node.value, ast.Set)
            ):
                escalares = {
                    element.value
                    for element in node.value.elts
                    if isinstance(element, ast.Constant) and isinstance(element.value, str)
                }

        riesgos = sorted(tipadas & escalares - reinicio_valido)
        self.assertFalse(
            riesgos,
            f"claves tipadas que clear_draft deja en '' y romperian el widget: {riesgos}",
        )

    def test_version_is_aligned_across_code_docs_and_backups(self):
        import version

        actual = version.APP_VERSION
        self.assertRegex(actual, r"^\d+\.\d+$")
        for documento in (
            "assets/README.md",
            "assets/00 GJVcorp Sistema Business Plan.md",
            "assets/00 CHANGELOG GJVcorp_BusinessPLAN.md",
        ):
            contenido = (ROOT / documento).read_text(encoding="utf-8")
            self.assertIn(f"v{actual}", contenido, f"{documento} no menciona v{actual}")
        respaldos = sorted(
            int(match.group(1))
            for ruta in ROOT.glob("v[0-9][0-9][0-9] GJVcorp_BusinessPLAN.zip")
            if (match := re.match(r"v(\d{3})", ruta.name))
        )
        if respaldos:
            ultimo = respaldos[-1]
            respaldo = (ultimo // 100, ultimo % 100)
            declarada = tuple(int(part) for part in actual.split("."))
            # El respaldo puede ir por delante (es un contador), pero no se puede declarar una
            # versión que ningún respaldo contiene todavía.
            self.assertGreaterEqual(
                respaldo,
                declarada,
                f"version.py declara {actual} y el último respaldo es v{ultimo:03d}",
            )


def texto_dibujado(pdf_bytes: bytes) -> list[str]:
    """Cadenas que un PDF dibuja de verdad, leídas de sus páginas de texto.

    Sin librerías de PDF: se descomprimen los flujos (FlateDecode) y se leen los operadores Tj/TJ,
    que es exactamente lo que verá el lector. Se deshacen además los escapes propios del formato
    (`\\(`, `\\)` y `\\\\`), que fpdf2 aplica a los paréntesis del texto. Permite comprobar el contenido
    real —y no solo la intención del código— de los informes generados.
    """

    def desescapar(crudo: bytes) -> str:
        texto = crudo.decode("latin-1")
        return texto.replace("\\(", "(").replace("\\)", ")").replace("\\\\", "\\")

    dibujadas: list[str] = []
    for coincidencia in re.finditer(rb"stream\r?\n", pdf_bytes):
        inicio = coincidencia.end()
        fin = pdf_bytes.find(b"endstream", inicio)
        if fin == -1:
            continue
        try:
            flujo = zlib.decompress(pdf_bytes[inicio:fin])
        except zlib.error:
            continue
        if b"BT" not in flujo or b"Tj" not in flujo:
            continue
        dibujadas += [
            desescapar(texto)
            for texto in re.findall(rb"\(((?:[^()\\]|\\.)*)\)\s*(?:Tj|TJ)", flujo)
        ]
    return dibujadas


class EspaciosExoticosTests(unittest.TestCase):
    """Los modelos intercalan espacios tipográficos que rompían el párrafo y el PDF.

    Medido en el informe del usuario: `openai/gpt-oss-120b` escribe "USD\\u202f204,500" y
    "25\\u202f%". U+202F es un espacio *sin salto*, así que en la interfaz justificada la línea
    anterior se estiraba con huecos enormes y el resto se veía como un bloque apelmazado que
    desbordaba el recuadro; en el PDF, `latin-1` lo convertía en "?".
    """

    def test_se_convierten_en_espacios_normales(self):
        from ai_auditor import normalizar_espacios

        self.assertEqual(normalizar_espacios("USD\u202f204,500"), "USD 204,500")
        self.assertEqual(normalizar_espacios("EBITDA del 25\u202f%"), "EBITDA del 25 %")
        self.assertEqual(normalizar_espacios("a\u00a0b\u2009c\u2007d"), "a b c d")
        self.assertEqual(normalizar_espacios("ancho\u200bcero"), "anchocero")
        self.assertEqual(normalizar_espacios("linea1\r\nlinea2"), "linea1\nlinea2")
        self.assertEqual(normalizar_espacios("  muchos    espacios  "), "muchos espacios")
        self.assertEqual(normalizar_espacios("\ufefftexto"), "texto")
        self.assertEqual(normalizar_espacios(None), "")

    def test_ningun_espacio_exotico_sobrevive(self):
        from ai_auditor import ESPACIOS_EXOTICOS, normalizar_espacios

        texto = "".join(f"palabra{chr(codigo)}siguiente " for codigo in ESPACIOS_EXOTICOS)
        limpio = normalizar_espacios(texto)
        for codigo, reemplazo in ESPACIOS_EXOTICOS.items():
            if reemplazo == "\n":
                continue
            with self.subTest(codigo=hex(codigo)):
                self.assertNotIn(chr(codigo), limpio)

    def test_la_auditoria_normaliza_todos_los_campos(self):
        from ai_auditor import _normalizar_auditoria

        resultado = _normalizar_auditoria(
            {
                "fortalezas": ["Uno\u202fdos", "   "],
                "riesgos": ["Tres\u00a0cuatro"],
                "recomendaciones": ["Cinco\u2009seis"],
                "opinion_consultor": "USD\u202f204,500 y 25\u202f%",
            }
        )
        self.assertEqual(resultado["fortalezas"], ["Uno dos"])
        self.assertEqual(resultado["riesgos"], ["Tres cuatro"])
        self.assertEqual(resultado["recomendaciones"], ["Cinco seis"])
        self.assertEqual(resultado["opinion_consultor"], "USD 204,500 y 25 %")

    def test_el_pdf_nunca_sustituye_estos_espacios_por_interrogantes(self):
        from exporters import _pdf_safe_text

        # Los espacios tipográficos pasan a espacio normal; los de ancho cero desaparecen.
        esperado = {
            "\u202f": "USD 204,500",
            "\u00a0": "USD 204,500",
            "\u2009": "USD 204,500",
            "\u2007": "USD 204,500",
            "\u200a": "USD 204,500",
            "\u3000": "USD 204,500",
            "\u200b": "USD204,500",
            "\ufeff": "USD204,500",
        }
        for caracter, resultado in esperado.items():
            with self.subTest(caracter=hex(ord(caracter))):
                self.assertEqual(_pdf_safe_text(f"USD{caracter}204,500"), resultado)

    def test_el_titulo_del_informe_no_invade_el_logo(self):
        from fpdf import FPDF

        from exporters import _titulo_auditoria_ajustado

        pdf = FPDF(format="letter")
        pdf.add_page()
        corto = "INFORME DE AUDITORIA AI - GJVRECYCLE S.A."
        self.assertEqual(_titulo_auditoria_ajustado(pdf, corto, 145.0), corto)
        self.assertEqual(pdf.font_size_pt, 14.0, "una razón social normal no debe cambiar de cuerpo")

        largo = "INFORME DE AUDITORIA AI - " + "EMPRESA DE SERVICIOS INTEGRALES " * 4
        ajustado = _titulo_auditoria_ajustado(pdf, largo, 145.0)
        self.assertLessEqual(pdf.get_string_width(ajustado), 145.0)
        self.assertTrue(ajustado.endswith("..."))

    def test_las_cadenas_solo_usan_modelos_del_catalogo(self):
        datos = json.loads((ROOT / "ai_catalog.json").read_text(encoding="utf-8"))
        identificadores = [modelo["id"] for modelo in datos["models"]]
        self.assertEqual(
            len(identificadores), len(set(identificadores)), "hay identificadores de modelo repetidos"
        )
        for tarea, cadena in datos["chains"].items():
            for eslabon in cadena:
                if eslabon == "local":
                    continue
                with self.subTest(tarea=tarea, eslabon=eslabon):
                    self.assertIn(eslabon, identificadores)


class MotorDeclaradoTests(unittest.TestCase):
    """El informe y la pantalla deben decir qué modelo analizó, no qué se eligió en el selector."""

    def test_manda_el_modelo_que_respondio_y_no_el_selector(self):
        from exporters import _motor_declarado

        resultado = {"metadata": {"model_label": "GPT-OSS 120B — Groq", "provider": "Groq"}}
        # El selector estaba en "auto": no puede ser lo que declare el informe.
        self.assertEqual(_motor_declarado(resultado, "auto"), "GPT-OSS 120B — Groq")

    def test_el_proveedor_se_cita_si_la_etiqueta_no_lo_menciona(self):
        from exporters import _motor_declarado

        resultado = {"metadata": {"model_label": "Respaldo local determinista", "provider": "reglas del sistema"}}
        self.assertEqual(
            _motor_declarado(resultado, "auto"), "Respaldo local determinista (reglas del sistema)"
        )

    def test_sin_metadatos_no_atribuye_el_texto_a_un_modelo(self):
        from exporters import _motor_declarado

        self.assertEqual(_motor_declarado({}, ""), "modelo configurado")

    def test_la_frase_de_origen_distingue_vivo_de_respaldo(self):
        from ui_helpers import descripcion_origen

        vivo = descripcion_origen({"source": "ai", "model_label": "GPT-OSS 120B — Groq", "provider": "Groq"})
        self.assertIn("GPT-OSS 120B — Groq", vivo)
        self.assertIn("en vivo", vivo)

        respaldo = descripcion_origen(
            {"source": "fallback_local", "model_label": "respaldo local determinista", "provider": "reglas del sistema"}
        )
        self.assertIn("respaldo local determinista", respaldo)
        self.assertIn("no se consumió cuota", respaldo)

        self.assertIn("modelo no identificado", descripcion_origen(None))
        self.assertNotIn("en vivo", descripcion_origen(None))

    def test_el_subtitulo_del_informe_tampoco_invade_el_logo(self):
        from fpdf import FPDF

        from exporters import _ajustar_una_linea, _pdf_safe_text

        pdf = FPDF(format="letter")
        pdf.add_page()
        largo = "Motor AI: Modelo Gratuito Con Un Nombre Extraordinariamente Largo — Proveedor  |  Fecha: 2026-09-16  |  Evaluación Global del Plan"
        ajustado = _ajustar_una_linea(pdf, _pdf_safe_text(largo), 145.0, tamano_max=9.0, tamano_min=7.0, estilo="")
        self.assertLessEqual(pdf.get_string_width(ajustado), 145.0)
        self.assertEqual(pdf.font_size_pt, 7.0)

    def test_el_informe_se_genera_con_una_etiqueta_real_del_catalogo(self):
        """Las etiquetas del catálogo llevan guion largo: el PDF no puede abortar por eso."""
        from exporters import build_ai_audit_pdf

        resultado = {
            "fortalezas": ["Una fortaleza."],
            "riesgos": ["Un riesgo."],
            "recomendaciones": ["Una recomendación."],
            "opinion_consultor": "Dictamen breve.",
            "metadata": {"source": "ai", "model_label": "GPT-OSS 120B — Groq", "provider": "Groq"},
        }
        pdf_bytes = build_ai_audit_pdf("GJVrecycle S.A.", resultado, "auto")
        self.assertTrue(pdf_bytes.startswith(b"%PDF"))

        encabezado = " ".join(texto_dibujado(pdf_bytes))
        self.assertIn("Motor AI: GPT-OSS 120B - Groq", encabezado)
        self.assertNotIn("?", encabezado)


class SaneadoDePdfTests(unittest.TestCase):
    """Ningún PDF puede escribir "?" en lugar de la tipografía que envía el modelo.

    El informe de auditoría y el dictamen Montecarlo usaban `encode('latin-1', 'replace')`: el guion
    largo, las comillas curvas y los puntos suspensivos que escriben los modelos salían como "?".
    """

    def test_el_informe_de_auditoria_no_escribe_interrogantes(self):
        from exporters import build_ai_audit_pdf

        resultado = {
            "fortalezas": ["Margen EBITDA del 25% — superior al promedio."],
            "riesgos": ["El préstamo de USD 290,000 —sin tasa— presiona el flujo…"],
            "recomendaciones": ["Negociar “tasa fija” con períodos de gracia."],
            "opinion_consultor": "El proyecto es viable — con disciplina — y el IRR lo confirma…",
            "metadata": {"source": "ai", "model_label": "GPT-OSS 120B — Groq", "provider": "Groq"},
        }
        unido = " ".join(texto_dibujado(build_ai_audit_pdf("GJVrecycle S.A.", resultado, "auto")))
        self.assertNotIn("?", unido)
        self.assertIn("25% - superior", unido)
        self.assertIn('"tasa fija"', unido)
        self.assertIn("confirma...", unido)

    def test_el_dictamen_montecarlo_tampoco_escribe_interrogantes(self):
        from exporters import create_montecarlo_interpretation_pdf
        from finance import calculate_scenario, run_monte_carlo_simulation
        from test_finance import sample_inputs

        inputs = sample_inputs()
        interpretacion = {
            "seccion1": "Indicadores — riesgo moderado…",
            "seccion2": "Distribución del VAN — “P50” positivo…",
            "seccion3": "Veredicto: viable — con condiciones.",
        }
        pdf_bytes = create_montecarlo_interpretation_pdf(
            inputs,
            calculate_scenario(inputs),
            run_monte_carlo_simulation(inputs, iterations=10),
            interpretacion,
        )
        unido = " ".join(texto_dibujado(pdf_bytes))
        self.assertNotIn("?", unido)
        self.assertIn("riesgo moderado...", unido)

    def test_ningun_pdf_usa_el_saneado_inseguro(self):
        fuente = (ROOT / "exporters.py").read_text(encoding="utf-8")
        self.assertNotIn(
            "encode('latin-1'",
            fuente,
            "use _pdf_safe_text(): latin-1 sustituye la tipografía del modelo por '?'",
        )

    def test_la_interfaz_no_promete_una_cifra_exacta_y_el_motor_si_tiene_techo(self):
        import inspect

        import ai_providers

        fuente = (ROOT / "GJVbp.py").read_text(encoding="utf-8")
        # Anunciar "5 minutos y 39 segundos" era precisión falsa: el tiempo real depende de la cuota
        # del proveedor gratuito. La interfaz solo debe decir que puede tardar varios minutos.
        self.assertIsNone(
            re.search(r"\d+\s*minutos", fuente),
            "la interfaz no puede anunciar un tiempo exacto que no depende del sistema",
        )
        self.assertIn("puede tardar varios minutos", fuente)

        # Aunque no se prometa una cifra, el motor conserva un techo real para no esperar sin fin.
        self.assertGreater(ai_providers.TIEMPO_TOTAL_MAXIMO, 0)
        firma = inspect.signature(ai_providers.chat_with_fallback)
        self.assertEqual(firma.parameters["limite_segundos"].default, ai_providers.TIEMPO_TOTAL_MAXIMO)

    def test_la_cadena_se_corta_cuando_se_agota_el_tiempo(self):
        import ai_providers
        from ai_quota import QuotaBudget

        catalogo = ai_providers.load_catalog()
        elegidos: list = []
        for modelo in catalogo.models.values():
            if modelo.provider not in {m.provider for m in elegidos}:
                elegidos.append(modelo)
            if len(elegidos) == 3:
                break
        identificadores = [m.id for m in elegidos]

        vistos: list = []

        def chat_lento(*args, **kwargs):
            vistos.append(kwargs.get("timeout"))
            time.sleep(1.2)
            raise ai_providers.ProviderError("fallo simulado del proveedor")

        with (
            patch.object(ai_providers, "resolve_chain", return_value=identificadores),
            patch.object(ai_providers, "model_is_available", return_value=True),
            patch.object(ai_providers, "provider_credentials", return_value=[(0, "clave-falsa", None)]),
            patch.object(ai_providers, "chat", side_effect=chat_lento),
        ):
            inicio = time.monotonic()
            resultado = ai_providers.chat_with_fallback(
                "audit",
                [{"role": "user", "content": "prueba"}],
                model_id="auto",
                budget=QuotaBudget(),
                limite_segundos=2.0,
            )
            transcurrido = time.monotonic() - inicio

        self.assertEqual(resultado.source, "fallback_local")
        self.assertEqual(len(vistos), 1, "debería dejar de intentar proveedores al agotarse el tiempo")
        # Sin techo se habrían intentado los 3 candidatos: 3 x 1,2 s.
        self.assertLess(transcurrido, 2.4)
        self.assertTrue(any("Tiempo máximo" in motivo for motivo in resultado.attempts))


class BloqueoBotonAuditoriaTests(unittest.TestCase):
    """El botón se bloquea mientras la auditoría corre y se libera al terminar.

    Defecto reportado: tras completarse la auditoría el botón seguía bloqueado y el usuario no podía
    ni cambiar de modelo ni relanzarla; al estar deshabilitado, hacer clic en él tampoco provocaba un
    redibujado que lo liberara.
    """

    def test_solo_el_estado_en_curso_bloquea(self):
        from ui_helpers import auditoria_bloqueada

        self.assertTrue(auditoria_bloqueada("en_curso"))
        for terminal in ("completada", "lista", "", None, "EN_CURSO"):
            with self.subTest(estado=terminal):
                self.assertFalse(
                    auditoria_bloqueada(terminal),
                    f"el estado {terminal!r} no puede dejar el botón bloqueado",
                )

    def test_la_aplicacion_solo_bloquea_con_esa_regla(self):
        fuente = (ROOT / "GJVbp.py").read_text(encoding="utf-8")
        presentes = {
            "disabled=_en_curso": "disabled=_en_curso" in fuente,
            "on_click=_marcar_auditoria_en_curso": "on_click=_marcar_auditoria_en_curso" in fuente,
            "estado terminal al terminar": 'st.session_state["_auditoria_estado"] = "completada"' in fuente,
            "liberación garantizada (finally)": "finally:" in fuente,
        }
        for descripcion, presente in presentes.items():
            with self.subTest(comprobacion=descripcion):
                self.assertTrue(presente, f"falta en GJVbp.py: {descripcion}")

        # La clave antigua se asignaba y nunca se liberaba: no debe volver.
        assert_antiguo = 'st.session_state["_auditoria_en_curso"]'
        assert_antiguo_pop = 'st.session_state.pop("_auditoria_en_curso"'
        self.assertTrue(
            assert_antiguo not in fuente and assert_antiguo_pop not in fuente,
            "reapareció la clave '_auditoria_en_curso', que dejaba el botón bloqueado para siempre",
        )

    def test_el_clic_llega_aunque_el_boton_se_dibuje_bloqueado(self):
        """Sostiene todo el diseño: `on_click` corre antes del redibujado y el clic se informa.

        Se comprueba con una app mínima y AppTest, porque de esto depende que la auditoría se lance
        en la misma pasada en que el botón aparece ya bloqueado.
        """
        import tempfile

        from streamlit.testing.v1 import AppTest

        codigo = (
            "import streamlit as st\n"
            "def marcar():\n"
            "    st.session_state['estado'] = 'en_curso'\n"
            "estado = st.session_state.get('estado', 'lista')\n"
            "bloqueado = estado == 'en_curso'\n"
            "clic = st.button('avanzar', disabled=bloqueado, on_click=marcar)\n"
            "st.write(f'RESULTADO clic={clic} estado={estado} bloqueado={bloqueado}')\n"
        )
        with tempfile.TemporaryDirectory() as carpeta:
            ruta = Path(carpeta) / "app_minima.py"
            ruta.write_text(codigo, encoding="utf-8")
            at = AppTest.from_file(str(ruta), default_timeout=120)
            at.run()
            [boton] = [b for b in at.button if b.label == "avanzar"]
            self.assertFalse(boton.disabled)
            boton.click()
            at.run()

        salida = [str(m.value) for m in at.markdown if "RESULTADO" in str(m.value)]
        self.assertTrue(salida, "la app mínima no informó el resultado")
        self.assertIn("clic=True", salida[0], "el clic debe llegar en la pasada en que se bloquea")
        self.assertIn("estado=en_curso", salida[0])
        self.assertIn("bloqueado=True", salida[0], "el botón debe quedar bloqueado en esa misma pasada")


    def test_en_la_interfaz_el_boton_se_bloquea_y_se_libera(self):
        """Ciclo completo en la app real: en curso -> bloqueado; terminada -> libre otra vez."""
        from streamlit.testing.v1 import AppTest

        at = AppTest.from_file(str(ROOT / "GJVbp.py"), default_timeout=600)

        def abrir_modal() -> None:
            [b for b in at.button if "Auditoría AI" in (b.label or "")][0].click()
            at.run()

        def boton_ejecutar():
            encontrados = [b for b in at.button if (b.label or "") == "Ejecutar Auditoría AI"]
            return encontrados[0] if encontrados else None

        def aviso_del_clic() -> str:
            return next(
                (str(c.value) for c in at.caption if "clic" in str(c.value).lower()),
                "",
            )

        at.session_state["_auditoria_estado"] = "en_curso"
        at.run()
        abrir_modal()
        en_curso, aviso_curso = boton_ejecutar(), aviso_del_clic()
        self.assertIsNotNone(en_curso, "no se encontró el botón de la auditoría")
        self.assertTrue(en_curso.disabled, "mientras la auditoría corre el botón debe estar bloqueado")
        self.assertIn("bloqueado", aviso_curso.lower())

        at.session_state["_auditoria_estado"] = "completada"
        abrir_modal()
        terminada, aviso_final = boton_ejecutar(), aviso_del_clic()
        self.assertIsNotNone(terminada)
        self.assertFalse(
            terminada.disabled,
            "al terminar la auditoría el botón debe quedar libre para relanzarla o cambiar de modelo",
        )
        self.assertIn("varios minutos", aviso_final)
        self.assertEqual(len(at.exception), 0)


class InterfazSinFugasTests(unittest.TestCase):
    """Defectos reportados por el usuario: mensajes y encabezados fuera de su sitio.

    1. La viñeta de «Semilla determinista» (pestaña Montecarlo) se dibujaba al pasar el ratón por
       **cualquier** casilla del sistema, porque su CSS no estaba acotado: aparecía, por ejemplo,
       sobre la casilla de los EEFF NIIF, y además ocultaba el icono de ayuda de todas.
    2. El encabezado de la sección NIIF se dibujaba dos veces cuando la casilla estaba activada.
    """

    def test_la_vineta_es_solo_de_su_casilla(self):
        fuente = (ROOT / "GJVbp.py").read_text(encoding="utf-8")
        self.assertIn("st-key-mc_seed_checkbox", fuente, "la viñeta debe acotarse por la clave")
        self.assertIn('input[aria-label="Semilla determinista (Seed 42)"]', fuente)
        for regla in (
            'div[data-testid="stCheckbox"] label::after {',
            'div[data-testid="stCheckbox"] label p {',
            'div[data-testid="stCheckbox"] label {',
            'div[data-testid="stCheckbox"] [data-testid="stTooltipIcon"] {',
        ):
            with self.subTest(regla=regla):
                self.assertNotIn(
                    regla,
                    fuente,
                    "una regla sin acotar afecta a todas las casillas del sistema",
                )

    def test_la_seccion_niif_tiene_un_solo_encabezado(self):
        fuente = (ROOT / "GJVbp.py").read_text(encoding="utf-8")
        self.assertEqual(
            fuente.count("#### EEFF proyectados — formato NIIF Supercias"),
            1,
            "el encabezado de la sección NIIF no puede repetirse",
        )


if __name__ == "__main__":
    unittest.main()
