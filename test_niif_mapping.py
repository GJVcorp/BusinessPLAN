"""Pruebas del mapeo a los estados financieros NIIF de la Superintendencia de Compañías."""

import re
import unittest
from dataclasses import replace

import pandas as pd

from finance import calculate_scenario
from legal_constraints import FORBIDDEN_DECLARATION_MARKERS
from niif_mapping import (
    build_projection,
    classify_expense,
    classify_investment,
    classify_product,
    load_catalog,
    load_classification,
    statements_to_frame,
)
from test_finance import sample_inputs
from test_integridad import texto_dibujado


class NiifMappingTests(unittest.TestCase):
    def setUp(self):
        self.inputs = replace(sample_inputs(), subscribed_capital=1_000.0)
        self.result = calculate_scenario(self.inputs)
        self.projection = build_projection(self.inputs, self.result)

    def test_catalog_sequence_and_labels_are_preserved(self):
        for kind, key in (("esf", "esf"), ("eri", "eri")):
            catalog = load_catalog(kind)
            self.assertEqual(
                [row["code"] for row in self.projection[key]],
                [row["code"] for row in catalog],
            )
            self.assertEqual(
                [row["label"] for row in self.projection[key]],
                [row["label"] for row in catalog],
            )
        self.assertEqual(len(self.projection["esf"]), 376)
        self.assertEqual(len(self.projection["eri"]), 246)

    def test_every_emitted_code_belongs_to_the_official_catalog(self):
        for key, kind in (("esf", "esf"), ("eri", "eri")):
            catalog = {row["code"] for row in load_catalog(kind)}
            for row in self.projection[key]:
                self.assertIn(row["code"], catalog)

    def test_validation_checks_pass(self):
        self.assertEqual(len(self.projection["checks"]), 8)
        for check in self.projection["checks"]:
            self.assertTrue(check["ok"], f"{check['codigo']}: {check['desviacion']}")
        self.assertTrue(self.projection["cuadre"]["ok"])
        self.assertLess(self.projection["cuadre"]["descuadre_maximo"], 0.01)

    def test_esf_matches_engine_balance(self):
        esf = {row["code"]: row["values"] for row in self.projection["esf"]}
        balance = self.result["balance_sheet"].set_index("Año")
        for year in self.projection["years"]:
            self.assertAlmostEqual(esf["1"][year], float(balance.loc[year, "TOTAL ACTIVO"]), places=2)
            self.assertAlmostEqual(
                esf["1010103"][year], float(balance.loc[year, "Tesorería"]), places=2
            )
            self.assertAlmostEqual(
                esf["10102050201"][year], float(balance.loc[year, "Clientes"]), places=2
            )
            self.assertAlmostEqual(
                esf["1010301"][year], float(balance.loc[year, "Inventario"]), places=2
            )
            self.assertAlmostEqual(
                esf["201030102"][year], float(balance.loc[year, "Proveedores"]), places=2
            )
            self.assertAlmostEqual(esf["30101"][year], float(balance.loc[year, "Capital"]), places=2)
            self.assertAlmostEqual(esf["30401"][year], float(balance.loc[year, "Reservas"]), places=2)

    def test_eri_matches_engine_results(self):
        eri = {row["code"]: row["values"] for row in self.projection["eri"]}
        pnl = self.result["annual_pnl"].set_index("Año")
        for year in self.projection["years"]:
            self.assertAlmostEqual(eri["401"][year], float(pnl.loc[year, "Ventas"]), places=2)
            self.assertAlmostEqual(eri["501"][year], float(pnl.loc[year, "Coste de ventas"]), places=2)
            self.assertAlmostEqual(
                eri["502"][year],
                float(pnl.loc[year, "Personal"])
                + float(pnl.loc[year, "Gastos generales"])
                + float(pnl.loc[year, "Amortizaciones"])
                + float(pnl.loc[year, "Resultados financieros"]),
                places=2,
            )
            self.assertAlmostEqual(
                eri["600"][year],
                float(pnl.loc[year, "Utilidad antes de participación e impuestos"]),
                places=2,
            )
            self.assertAlmostEqual(
                eri["601"][year],
                float(pnl.loc[year, "Participación trabajadores (15%)"]),
                places=2,
            )
            self.assertAlmostEqual(eri["603"][year], float(pnl.loc[year, "Impuestos"]), places=2)
            self.assertAlmostEqual(
                eri["707"][year],
                float(pnl.loc[year, "Beneficio después de impuestos"]),
                places=2,
            )

    def test_inventory_movement_reconstructs_cost_of_sales(self):
        eri = {row["code"]: row["values"] for row in self.projection["eri"]}
        for year in self.projection["years"]:
            reconstruido = (
                eri["5010105"][year] + eri["5010106"][year] + eri["5010108"][year]
            )
            self.assertAlmostEqual(reconstruido, eri["50101"][year], places=2)

    def test_accumulated_depreciation_grows_over_time(self):
        esf = {row["code"]: row["values"] for row in self.projection["esf"]}
        acumulada = [abs(esf["1020112"][year]) for year in self.projection["years"]]
        for anterior, siguiente in zip(acumulada, acumulada[1:]):
            self.assertGreater(siguiente, anterior)
        # El neto de propiedad, planta y equipo debe coincidir con el balance del motor.
        balance = self.result["balance_sheet"].set_index("Año")
        for year in self.projection["years"]:
            self.assertAlmostEqual(
                esf["10201"][year] + esf["10204"][year],
                float(balance.loc[year, "Activo fijo neto"]),
                places=2,
            )

    def test_result_of_the_year_is_split_between_306_and_307(self):
        esf = {row["code"]: row["values"] for row in self.projection["esf"]}
        eri = {row["code"]: row["values"] for row in self.projection["eri"]}
        balance = self.result["balance_sheet"].set_index("Año")
        for year in self.projection["years"]:
            self.assertAlmostEqual(esf["307"][year], eri["707"][year], places=2)
            self.assertAlmostEqual(
                esf["306"][year],
                float(balance.loc[year, "Resultados acumulados"]) - eri["707"][year],
                places=2,
            )

    def test_default_classification_rules(self):
        classification = load_classification()
        inversiones = {
            "Terreno e Inmueble Galpón Industrial Manta (600 m²)": "1020101",
            "Extrusora de fundas COVEMA 1100": "1020106",
            "Subestación Eléctrica 150 kVA Trifásica (CNEL)": "1020104",
            "Montaje, Instalación Electromecánica y Puesta en Marcha": "1020104",
            "Vehículo Utilitario de Carga Usado (Camión 3.5 T)": "1020109",
            "Equipos de Logística, Balanzas, Transpaletas y EPPs": "1020110",
            "Licencia Ambiental MAATE, Permisos Bomberos & Constitución Legal": "1020403",
            "Stock Inicial Repuestos, Cuchillas y Aceite Hidráulico": "1020111",
            "Tecnología, Muebles y Equipos Administrativos": "1020108",
            "Aglutinadora de plástico 40 HP": "1020106",
        }
        for name, code in inversiones.items():
            self.assertEqual(classify_investment(name, classification)[0], code, name)

        gastos = {
            "Energía Eléctrica Industrial 150 kVA (CNEL Manabí)": "5020218",
            "Agua Potable y Lavado Industrial (EAPAM Manta)": "5020218",
            "Marketing B2B, Prospección Comercial y Viáticos": "5020111",
            "Combustible Flota (Camión 3.5T + Camioneta 4x4)": "5020112",
            "Internet Fibra Dedicada & GPS Flota": "5020218",
            "Seguros Industriales (Póliza Todo Riesgo Manta)": "5020214",
            "Mantenimiento, Repuestos y Cuchillas de Molino": "5020208",
        }
        for name, code in gastos.items():
            self.assertEqual(classify_expense(name, classification), code, name)

        self.assertEqual(
            classify_product("Plástico PP Pellet Procesado", "kg", classification), "bien"
        )
        self.assertEqual(
            classify_product("Asesoría ambiental", "servicio", classification), "servicio"
        )

    def test_frames_have_one_column_per_year(self):
        frame = statements_to_frame(self.projection["esf"], self.projection["years"])
        self.assertEqual(list(frame.columns), ["Código", "Cuenta", "Año 1", "Año 2", "Año 3"])
        self.assertEqual(len(frame), 376)
        reducido = statements_to_frame(
            self.projection["eri"], self.projection["years"], only_with_values=True
        )
        self.assertLess(len(reducido), 246)
        self.assertGreater(len(reducido), 0)

    def test_el_formulario_informa_un_solo_ejercicio(self):
        """El formulario de la Supercias se presenta por un único ejercicio: el Año 1."""
        from niif_mapping import ANIO_INFORMADO

        self.assertEqual(self.projection["anio_informado"], ANIO_INFORMADO)
        for clave, esperado in (("esf_frame_formulario", 376), ("eri_frame_formulario", 246)):
            tabla = self.projection[clave]
            with self.subTest(tabla=clave):
                self.assertEqual(list(tabla.columns), ["Código", "Cuenta", f"Año {ANIO_INFORMADO}"])
                self.assertEqual(len(tabla), esperado)

        # En pantalla se muestran solo las cuentas con movimiento, también de un único ejercicio.
        for clave in ("esf_frame_con_movimiento", "eri_frame_con_movimiento"):
            tabla = self.projection[clave]
            with self.subTest(tabla=clave):
                self.assertEqual(list(tabla.columns), ["Código", "Cuenta", f"Año {ANIO_INFORMADO}"])
                self.assertGreater(len(tabla), 0)

        # El motor no pierde nada: la salida multi-anual sigue disponible y validada.
        self.assertEqual(
            list(self.projection["esf_frame"].columns),
            ["Código", "Cuenta", *[f"Año {y}" for y in self.projection["years"]]],
        )
        self.assertTrue(self.projection["cuadre"]["ok"])
        self.assertIn("un único ejercicio", " ".join(self.projection["avisos"]))

    def test_el_pdf_y_el_excel_informan_solo_el_ano_1(self):
        from exporters import create_niif_projection_excel, create_scvs_eeff_pdf

        inputs = sample_inputs()
        base = calculate_scenario(inputs)
        proyeccion = build_projection(inputs, base)
        meta = {"ruc": "0990327610001", "expediente": "6196", "anio": "2026"}

        for documento in ("balance", "resultado"):
            dibujado = " ".join(
                texto_dibujado(create_scvs_eeff_pdf(inputs, base, proyeccion, documento, meta))
            )
            with self.subTest(documento=documento):
                for otro in ("Año 2", "Año 3", "Año 4"):
                    self.assertNotIn(otro, dibujado, "el formulario no informa varios años")
                self.assertIn("VALOR (En USD$)", dibujado)
                self.assertIn("SCV.NIIF.6196.2026.1", dibujado)

        excel_bytes = create_niif_projection_excel(inputs, base, proyeccion)
        from io import BytesIO

        hojas = pd.read_excel(BytesIO(excel_bytes), sheet_name=None)
        for nombre in ("ESF", "ERI"):
            with self.subTest(hoja=nombre):
                self.assertEqual(list(hojas[nombre].columns), ["Código", "Cuenta", "Año 1"])

    def test_los_dos_documentos_scvs_cumplen_el_formato(self):
        """Formato de la SCVS: 8 páginas el balance, 6 el resultado, con todos los casilleros.

        Los 376 casilleros del balance y los 246 del resultado se imprimen **incluidos los ceros**:
        el extractor posterior debe poder leer cada código, por eso el documento no puede omitir filas
        ni partir una descripción en dos líneas.
        """
        from exporters import create_scvs_eeff_pdf, nombre_archivo_scvs

        inputs = sample_inputs()
        base = calculate_scenario(inputs)
        proyeccion = build_projection(inputs, base)
        meta = {"ruc": "0990327610001", "expediente": "6196", "anio": "2026"}
        esperado = {
            "balance": {"paginas": 8, "casilleros": 376, "titulo": "ESTADO DE SITUACIÓN FINANCIERA"},
            "resultado": {"paginas": 6, "casilleros": 246, "titulo": "ESTADO DE RESULTADO INTEGRAL"},
        }

        for documento, referencia in esperado.items():
            pdf_bytes = create_scvs_eeff_pdf(inputs, base, proyeccion, documento, meta)
            textos = [t.strip() for t in texto_dibujado(pdf_bytes)]
            with self.subTest(documento=documento):
                self.assertEqual(len(re.findall(rb"/Type\s*/Page[^s]", pdf_bytes)), referencia["paginas"])
                self.assertIn(referencia["titulo"], textos)

                # Todos los casilleros, con su valor de dos decimales (el cero también se imprime).
                codigos = {
                    t for t in textos if re.fullmatch(r"\d{1,12}", t) and t not in {"6196", "2026"}
                }
                self.assertEqual(len(codigos & set(proyeccion[f"{'esf' if documento == 'balance' else 'eri'}"][i]["code"] for i in range(referencia["casilleros"]))), referencia["casilleros"])
                valores = [t for t in textos if re.fullmatch(r"-?\d+\.\d{2}", t)]
                self.assertEqual(len(valores), referencia["casilleros"])
                self.assertIn("0.00", valores, "las filas en cero no se omiten")

                # La descripción más larga (98 caracteres) se dibuja en una sola línea.
                larga = max(proyeccion[f"{'esf' if documento == 'balance' else 'eri'}"], key=lambda r: len(r["label"]))
                if len(larga["label"]) > 90:
                    self.assertIn(larga["label"], textos)

                # Cabecera, cierre y ausencia de la declaración jurada del formulario oficial.
                unido = " ".join(textos).lower()
                for rotulo in ("RAZÓN SOCIAL", "DIRECCIÓN", "EXPEDIENTE", "RUC", "AÑO", "FORMULARIO"):
                    self.assertIn(rotulo, textos)
                self.assertIn("NOTA ACLARATORIA", " ".join(textos))
                self.assertIn("protección de datos personales", " ".join(textos))
                for prohibido in FORBIDDEN_DECLARATION_MARKERS:
                    self.assertNotIn(prohibido, unido)

        # El nombre del archivo es el oficial.
        self.assertEqual(
            nombre_archivo_scvs("balance", "0990327610001", "2026"),
            "0990327610001_2026_Balance_Estado_de_Situacion_Financiera.pdf",
        )
        self.assertEqual(
            nombre_archivo_scvs("resultado", "0990327610001", "2026"),
            "0990327610001_2026_Estado_de_Resultado_Integral.pdf",
        )
        # Sin datos de identificación, el nombre y la cabecera no inventan nada.
        self.assertIn("SIN_RUC", nombre_archivo_scvs("balance", "", ""))
        sin_datos = " ".join(
            texto_dibujado(create_scvs_eeff_pdf(inputs, base, proyeccion, "balance", {}))
        )
        self.assertIn("NO DISPONIBLE", sin_datos)

    def test_generic_country_mode_without_vat_still_balances(self):
        inputs = replace(
            sample_inputs(), apply_ecuador_labor_benefits=False, vat_enabled=False
        )
        projection = build_projection(inputs, calculate_scenario(inputs))
        for check in projection["checks"]:
            self.assertTrue(check["ok"], f"{check['codigo']}: {check['desviacion']}")


if __name__ == "__main__":
    unittest.main()
