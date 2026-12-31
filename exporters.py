"""Funciones de exportación a Excel y PDF."""

from __future__ import annotations

import re
from io import BytesIO
from pathlib import Path
from typing import Dict

import numpy as np
import pandas as pd
from fpdf import FPDF
from functools import lru_cache

import niif_mapping
import ai_auditor

REPORT_API = 3
from gjv_finance import BusinessInputs
from legal_constraints import PROJECTION_FOOTER_TAG, PROJECTION_NOTICE


ACCENT = "#1F4E78"


ONEPAGER_THEMES = {
    "Reciclaje Industrial": {
        "frame": (11, 74, 135),
        "panel_fill": (247, 250, 253),
        "panel_border": (174, 202, 227),
        "highlight_fill": (226, 240, 250),
        "highlight_border": (116, 169, 211),
        "title": (11, 61, 106),
        "text": (48, 66, 82),
    },
    "Combustible Ecológico": {
        "frame": (213, 169, 72),
        "panel_fill": (255, 252, 242),
        "panel_border": (228, 186, 87),
        "highlight_fill": (248, 198, 76),
        "highlight_border": (225, 172, 39),
        "title": (34, 59, 88),
        "text": (66, 58, 37),
    },
    "Manufactura Ejecutiva": {
        "frame": (122, 151, 173),
        "panel_fill": (247, 250, 252),
        "panel_border": (163, 186, 204),
        "highlight_fill": (196, 220, 234),
        "highlight_border": (152, 184, 202),
        "title": (29, 48, 66),
        "text": (58, 72, 84),
    },
    "Agroindustria Escalable": {
        "frame": (130, 156, 76),
        "panel_fill": (248, 251, 242),
        "panel_border": (175, 196, 118),
        "highlight_fill": (223, 234, 180),
        "highlight_border": (174, 193, 121),
        "title": (52, 79, 28),
        "text": (75, 89, 52),
    },
    "Pequeña Industria": {
        "frame": (169, 128, 92),
        "panel_fill": (251, 247, 243),
        "panel_border": (198, 160, 127),
        "highlight_fill": (233, 204, 176),
        "highlight_border": (203, 168, 136),
        "title": (84, 57, 36),
        "text": (95, 74, 60),
    },
    "Servicios Profesionales": {
        "frame": (90, 129, 171),
    },
    "Combustible Ecológico": {
        "frame": (213, 169, 72),
        "panel_fill": (255, 252, 242),
        "panel_border": (228, 186, 87),
        "highlight_fill": (248, 198, 76),
        "highlight_border": (225, 172, 39),
        "title": (34, 59, 88),
        "text": (66, 58, 37),
    },
    "Manufactura Ejecutiva": {
        "frame": (122, 151, 173),
        "panel_fill": (247, 250, 252),
        "panel_border": (163, 186, 204),
        "highlight_fill": (196, 220, 234),
        "highlight_border": (152, 184, 202),
        "title": (29, 48, 66),
        "text": (58, 72, 84),
    },
    "Agroindustria Escalable": {
        "frame": (130, 156, 76),
        "panel_fill": (248, 251, 242),
        "panel_border": (175, 196, 118),
        "highlight_fill": (223, 234, 180),
        "highlight_border": (174, 193, 121),
        "title": (52, 79, 28),
        "text": (75, 89, 52),
    },
    "Pequeña Industria": {
        "frame": (169, 128, 92),
        "panel_fill": (251, 247, 243),
        "panel_border": (198, 160, 127),
        "highlight_fill": (233, 204, 176),
        "highlight_border": (203, 168, 136),
        "title": (84, 57, 36),
        "text": (95, 74, 60),
    },
    "Servicios Profesionales": {
        "frame": (90, 129, 171),
        "panel_fill": (244, 248, 252),
        "panel_border": (145, 178, 209),
        "highlight_fill": (203, 223, 240),
        "highlight_border": (160, 194, 222),
        "title": (35, 67, 98),
        "text": (61, 83, 106),
    },
    "Comercial y Distribución": {
        "frame": (185, 116, 70),
        "panel_fill": (252, 247, 242),
        "panel_border": (216, 157, 119),
        "highlight_fill": (240, 205, 179),
        "highlight_border": (220, 175, 141),
        "title": (96, 54, 24),
        "text": (103, 72, 53),
    },
}


def _safe_number(value: Any) -> float | str:
    val = float(value) if value is not None else 0.0
    return "No calculable" if not np.isfinite(val) else val


def _money(value: Any) -> str:
    val = float(value) if value is not None else 0.0
    return f"$ {val:,.2f}"


def _percentage(value: Any) -> str:
    val = float(value) if value is not None else 0.0
    return "No calculable" if not np.isfinite(val) else f"{val:.2%}"


def _transpose_year_table(df: pd.DataFrame, index_col: str) -> pd.DataFrame:
    if df.empty:
        return pd.DataFrame()
    transposed = df.set_index(index_col).T.reset_index()
    transposed = transposed.rename(columns={"index": "Concepto"})
    return transposed


BRAND_URL = "https://dataempresas.com/dataplan/"
BRAND_MARK = "dataempresas.com/dataplan/"
BRAND_CREDIT = "Generado con dataPLAN (software de GJVcorp · Gabriel Jiménez Villavicencio)"
BRAND_DISCLAIMER = "— Contenido y cifras de responsabilidad exclusiva del usuario."
BRAND_LOGO = Path(__file__).parent / "assets" / "logo-rentabilidad-ecuador.png"


@lru_cache(maxsize=8)
def _brand_png(kind: str) -> bytes:
    """Recursos generados en memoria, sin rutas de fuentes dependientes de Windows."""
    from PIL import Image, ImageDraw, ImageFont
    from matplotlib import get_data_path

    fonts = Path(get_data_path()) / "fonts" / "ttf"
    def font(size, bold=False):
        return ImageFont.truetype(str(fonts / ("DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf")), size)

    if kind in ("logo", "print-logo"):
        with Image.open(BRAND_LOGO) as src:
            img = src.convert("RGBA")
        img.thumbnail((150, 68) if kind == "print-logo" else (300, 138), Image.Resampling.LANCZOS)
    elif kind == "credit":
        img = Image.new("RGB", (1200, 150), "#eaf2f9")
        draw = ImageDraw.Draw(img)
        draw.rectangle((0, 0, 1200, 49), fill="#0a2546")
        for y, text, color in [(25, BRAND_CREDIT, "white"), (74, BRAND_DISCLAIMER, "#0a2546"),
                               (121, BRAND_MARK, "#1264af")]:
            draw.text((600, y), text, font=font(24, y != 74), fill=color, anchor="mm")
    else:
        # El fondo de hoja no se imprime en Excel. La cabecera repite la marca en papel.
        print_mode = kind.startswith("print")
        landscape = kind.endswith("wide")
        width = 560 if print_mode else 720
        height = (375 if landscape else 510) if print_mode else 490
        img = Image.new("RGBA", (width * 2, height * 2))
        mark = Image.new("RGBA", (width * 2, 150))
        draw = ImageDraw.Draw(mark)
        draw.text((width, 75), BRAND_MARK, font=font(68 if print_mode else 78, True),
                  fill=(15, 72, 126, 26), anchor="mm")
        mark = mark.rotate(26, expand=True, resample=Image.Resampling.BICUBIC)
        center = height * 2 - mark.height // 2 if print_mode else height
        img.alpha_composite(mark, (width - mark.width // 2, center - mark.height // 2))
    out = BytesIO()
    if kind == "screen":
        img = img.resize((width, height), Image.Resampling.LANCZOS)
    img.save(out, format="PNG", dpi=(192, 192) if kind.startswith("print") else (96, 96))
    return out.getvalue()


def _excel_book(sheets):
    """Una ruta para tablas, modelo integral y estados NIIF. Los datos quedan editables."""
    import math
    from xlsxwriter import Workbook

    output = BytesIO()
    with Workbook(output, {"in_memory": True, "strings_to_formulas": False,
                           "strings_to_urls": False, "nan_inf_to_errors": False}) as book:
        book.set_properties({"author": "GJVcorp", "comments": BRAND_URL})
        heading = book.add_format({"bold": True, "font_color": "white", "bg_color": "#12385d",
                                   "valign": "bottom", "text_wrap": True, "font_size": 10})
        section = book.add_format({"bold": True, "font_color": "#125b89", "bg_color": "#eaf2f9"})
        text = book.add_format({"locked": False, "valign": "top", "text_wrap": True, "font_size": 10})
        number = book.add_format({"locked": False, "valign": "top", "num_format": '#,##0.00', "font_size": 10})
        percent = book.add_format({"locked": False, "valign": "top", "num_format": "0.00%", "font_size": 10})
        for title, blocks in sheets:
            ws = book.add_worksheet(title)
            ws.hide_gridlines(2)
            cols = max(1, max(len(df.columns) for _, df in blocks))
            widths = [14] * cols
            for _, frame in blocks:
                for j, name in enumerate(frame.columns):
                    sizes = [len(str(v)) for v in frame.iloc[:, j] if isinstance(v, str)]
                    widths[j] = max(widths[j], min(max([len(str(name)) + 3] + sizes) + 2,
                                                  90 if cols <= 2 else 64 if cols <= 4 else 32))
            if cols == 1:
                widths[0] = max(widths[0], 80)
            if sum(widths) < 75:
                widths[widths.index(max(widths))] += 75 - sum(widths)
            for j, width in enumerate(widths):
                ws.set_column(j, j, width)
            wide = sum(widths) > 102
            ws.set_paper(9)
            if wide:
                ws.set_landscape()
            ws.fit_to_pages(1, 0)
            ws.center_horizontally()
            ws.set_margins(.3, .3, .56, .84)
            ws.set_background(BytesIO(_brand_png("screen")))
            ws.set_header('&L&"Calibri,Bold"&10&K125B89dataPLAN  /  &A&C&G&R&G',
                          {"margin": .10, "scale_with_doc": False,
                           "image_center": "marca.png",
                           "image_data_center": BytesIO(_brand_png("print-wide" if wide else "print")),
                           "image_right": "logo.png", "image_data_right": BytesIO(_brand_png("print-logo"))})
            ws.set_footer('&C&"Calibri,Bold"&8&K0A2546' + BRAND_CREDIT +
                          '\n&"Calibri,Regular"&8' + BRAND_DISCLAIMER +
                          '\n&K1264AF' + BRAND_MARK + '&R&8&P / &N',
                          {"margin": .20, "scale_with_doc": False})
            # La fila de columnas continúa en A1 para los lectores de ESF y ERI.
            row = 0
            for label, frame in blocks:
                if label:
                    ws.merge_range(row, 0, row, cols-1, label, section)
                    ws.set_row(row, 21)
                    row += 1
                head_h = max([21] + [15 * math.ceil((len(str(n))+2)/widths[j]) for j,n in enumerate(frame.columns)])
                ws.set_row(row, head_h)
                for j, name in enumerate(frame.columns):
                    ws.write_string(row, j, str(name), heading)
                row += 1
                for record in frame.itertuples(index=False, name=None):
                    lines = 1
                    for j, v in enumerate(record):
                        if pd.isna(v):
                            ws.write_blank(row, j, None, text)
                        elif isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v):
                            rate = str(frame.columns[j]) == "TIR anual" or (
                                title == "Resumen" and j == 1 and str(record[0]) in {
                                    "TIR anual", "Margen de contribución", "Fondo de reserva",
                                    "Interés anual", "Tasa anual de descuento", "Tasa de impuesto",
                                    "Crecimiento anual del SBU", "IESS patronal", "IESS personal retenido",
                                    "Provisión décimo tercero", "Provisión décimo cuarto", "Provisión vacaciones"})
                            ws.write_number(row, j, v, percent if rate else number)
                        else:
                            val = str(v)
                            ws.write_string(row, j, val, text)
                            lines = max(lines, sum(max(1, math.ceil(len(t)/(widths[j]*.93))) for t in val.splitlines()))
                    ws.set_row(row, min(408, lines * 15 + 4))
                    row += 1
                row += 1
            freeze = 2 if blocks[0][0] else 1
            ws.freeze_panes(freeze, 0)
            ws.repeat_rows(0, freeze-1)
            # La firma en pantalla es un dibujo, no filas contables. En papel se repite en el pie.
            ws.print_area(0, 0, max(0, row-2), cols-1)
            ws.insert_image(row, 0, "firma.png", {"image_data": BytesIO(_brand_png("credit")),
                "x_scale": .42, "y_scale": .42, "url": BRAND_URL, "description": BRAND_CREDIT})
            ws.insert_image(row+4, 0, "logo.png", {"image_data": BytesIO(_brand_png("logo")),
                "x_scale": .38, "y_scale": .38, "url": BRAND_URL, "description": "GJVcorp"})
            ws.protect("", {"select_unlocked_cells": True, "select_locked_cells": True,
                            "format_columns": True, "format_rows": True, "autofilter": True})
    return output.getvalue()


def _build_assumptions_df(inputs: BusinessInputs) -> pd.DataFrame:
    return pd.DataFrame(
        [
            ("Empresa", inputs.company_name),

            ("Horizonte (años)", inputs.years),
            ("Préstamo", inputs.loan_amount),
            ("Interés anual", inputs.annual_interest_rate),
            ("Plazo del préstamo (meses)", inputs.loan_term_months),
            ("Tasa anual de descuento", inputs.annual_discount_rate),
            ("Tasa de impuesto", inputs.income_tax_rate),
            ("Días de cobro", inputs.collection_days),
            ("Días de inventario", inputs.inventory_days),
            ("Días de pago", inputs.payable_days),
            ("Salario Básico Unificado", inputs.unified_basic_salary),
            ("Crecimiento anual del SBU", inputs.annual_sbu_growth_rate),
            ("IESS patronal", inputs.employer_iess_rate),
            ("IESS personal retenido", inputs.employee_iess_rate),
            ("Provisión décimo tercero", inputs.thirteenth_salary_rate),
            ("Provisión vacaciones", inputs.vacation_provision_rate),
            ("Fondo de reserva", inputs.reserve_fund_rate),
            ("Aplicar IVA", "Sí" if inputs.vat_enabled else "No"),
            ("IVA gastos operativos", inputs.operating_expense_vat_category),
            ("IVA inversiones", inputs.investment_vat_category),
            (
                "Régimen laboral",
                "Ecuador - cargas sociales"
                if inputs.apply_ecuador_labor_benefits
                else "Genérico - solo salario base",
            ),
            ("Líneas de negocio", len(inputs.product_lines)),
            ("Cargos de equipo", len(inputs.team_roles)),
            ("Rubros de gasto", len(inputs.expense_items)),
            ("Activos / inversiones", len(inputs.investment_items)),
        ],
        columns=["Supuesto", "Valor"],
    )


def create_table_excel(df: pd.DataFrame, sheet_name: str = "Tabla") -> bytes:
    """Genera un XLSX independiente para descargar cualquier tabla visible."""
    name = re.sub(r"[\\/*?:\[\]]", "_", sheet_name or "Tabla")[:31].strip("'") or "Tabla"
    return _excel_book([(name, [(None, df)])])


def create_excel_report(
    inputs: BusinessInputs,
    base_result: Dict[str, object],
    scenarios: Dict[str, Dict[str, object]],
    narrative_sections: Dict[str, str],
    writing_feedback: list[str],
) -> bytes:
    """Crea un Excel en memoria con narrativa y estados financieros."""
    assumptions = _build_assumptions_df(inputs)
    scenario_summary = pd.DataFrame(
        [
            {
                "Escenario": name,
                "Ventas año 1": result["annual_revenue"],
                "EBITDA año 1": result["annual_ebitda"],
                "Utilidad año 1": result["annual_net_income"],
                "Caja final": result["ending_cash"],
                "VAN": result["npv"],
                "TIR anual": result["irr_annual"],
            }
            for name, result in scenarios.items()
        ]
    )
    kpis = pd.DataFrame(
        [
            ("Necesidad inicial de financiación", base_result["initial_funding_need"]),
            ("Aportación de capital", base_result["equity_contribution"]),
            ("Punto de equilibrio anual", _safe_number(base_result["break_even_sales_annual"])),
            ("Punto de equilibrio mensual", _safe_number(base_result["break_even_sales_monthly"])),
            ("Margen de contribución", _safe_number(base_result["contribution_margin_ratio"])),
            ("VAN del proyecto", base_result["npv"]),
            ("TIR anual", _safe_number(base_result["irr_annual"])),
            ("Payback (años)", base_result["payback_year"] or "Más de horizonte"),
        ],
        columns=["Indicador", "Resultado"],
    )
    narrative_df = pd.DataFrame(
        [{"Sección": title, "Contenido": content} for title, content in narrative_sections.items()]
    )
    feedback_df = pd.DataFrame({"Observación": writing_feedback or ["Sin observaciones automáticas."]})

    return _excel_book([
        ("Resumen", [("SUPUESTOS DEL MODELO", assumptions),
                     ("INDICADORES CLAVE", kpis),
                     ("COMPARACIÓN DE ESCENARIOS", scenario_summary)]),
        ("Ventas Anuales", [(None, base_result["annual_sales"])]),
        ("P&L Anual", [(None, base_result["annual_pnl"])]),
        ("Costo Patronal", [(None, base_result["annual_payroll"])]),
        ("IVA Anual", [(None, base_result["annual_vat"])]),
        ("Tesorería Anual", [(None, base_result["annual_cash_flow"])]),
        ("Balance", [(None, base_result["balance_sheet"])]),
        ("Inversiones", [(None, base_result["investments"])]),
        ("Financiación", [(None, base_result["funding_needs"])]),
        ("P&L Mensual A1", [(None, base_result["monthly_pnl"])]),
        ("Nómina Mensual A1", [(None, base_result["monthly_payroll"])]),
        ("IVA Mensual A1", [(None, base_result["monthly_vat"])]),
        ("Tesorería Mensual A1", [(None, base_result["monthly_cash_flow"])]),
        ("Amortización", [(None, base_result["amortization"])]),
        ("Plan Narrativo", [(None, narrative_df)]),
        ("Validación", [(None, feedback_df)]),
    ])


PDF_TEXT_REPLACEMENTS = str.maketrans(
    {
        "•": "-",
        "–": "-",
        "—": "-",
        "‘": "'",
        "’": "'",
        "“": '"',
        "”": '"',
        "…": "...",
        "€": "EUR",
        "\u00a0": " ",
        # Espacios exóticos que intercalan los modelos y que las fuentes base no tienen: sin este
        # mapa, `latin-1` los sustituye por "?" dentro del PDF (por ejemplo "USD?204,500").
        "\u1680": " ",
        "\u2000": " ",
        "\u2001": " ",
        "\u2002": " ",
        "\u2003": " ",
        "\u2004": " ",
        "\u2005": " ",
        "\u2006": " ",
        "\u2007": " ",
        "\u2008": " ",
        "\u2009": " ",
        "\u200a": " ",
        "\u202f": " ",
        "\u205f": " ",
        "\u3000": " ",
        "\u200b": "",
        "\u200c": "",
        "\u200d": "",
        "\u2060": "",
        "\ufeff": "",
    }
)


def _pdf_safe_text(value: object) -> str:
    """Adapta Unicode a los caracteres admitidos por las fuentes PDF base."""
    text = str(value).translate(PDF_TEXT_REPLACEMENTS)
    return text.encode("latin-1", errors="replace").decode("latin-1")


def _draw_pdf_logo_framed(pdf: FPDF, x: float, y: float, w: float = 40.0, h: float = 14.0) -> None:
    """Dibuja el logo oficial de Rentabilidad ECUADOR enmarcado en la parte superior derecha."""
    logo_path = Path(__file__).parent / "assets" / "logo-rentabilidad-ecuador.png"
    if not logo_path.exists():
        return
    
    pdf.set_fill_color(255, 255, 255)
    pdf.set_draw_color(203, 213, 225)
    pdf.rect(x, y, w, h, style="DF")
    
    try:
        pdf.image(str(logo_path), x=x + 1.2, y=y + 1.2, w=w - 2.4, h=h - 2.4, keep_aspect_ratio=True, link=BRAND_URL)
    except Exception:
        pass


def _draw_pdf_footer(
    pdf: FPDF,
    report_title: str = "Business Plan Studio",
    current_page: int = 1,
    total_pages: int = 1,
    dark_mode: bool = False,
) -> None:
    """Una sola firma por página, incluidas las páginas NIIF medidas en puntos."""
    unit = (72 / 25.4) / pdf.k
    left = max(7 * unit, pdf.l_margin)
    right = pdf.w - max(7 * unit, pdf.r_margin)
    width = right - left
    cx, cy = pdf.w / 2, pdf.h / 2
    with pdf.local_context(fill_opacity=.10):
        pdf.set_text_color(*((216, 238, 255) if dark_mode else (16, 75, 133)))
        pdf.set_font("Helvetica", "B", 36)
        size = 36 * min(pdf.w * .91, pdf.h * 1.04) / pdf.get_string_width(BRAND_MARK)
        pdf.set_font("Helvetica", "B", size)
        with pdf.rotation(32, cx, cy):
            pdf.text(cx - pdf.get_string_width(BRAND_MARK)/2, cy, BRAND_MARK)

    y = pdf.h - 11.2 * unit
    pdf.set_draw_color(*((73, 90, 110) if dark_mode else (186, 205, 223)))
    pdf.set_line_width(.2 * unit)
    pdf.line(left, y, right, y)
    pdf.set_font("Helvetica", "B", 7.6)
    pdf.set_text_color(*((224, 240, 255) if dark_mode else (10, 37, 70)))
    pdf.text(left, y + 3.6 * unit, BRAND_CREDIT)
    pdf.set_font("Helvetica", "", 7.4)
    # Helvetica estándar usa WinAnsi para el guion largo (0x97).
    pdf.text(left, y + 7.2 * unit, BRAND_DISCLAIMER.replace("—", "\x97"))
    pdf.set_text_color(*((107, 213, 255) if dark_mode else (18, 93, 157)))
    pdf.set_font("Helvetica", "B", 7.5)
    pdf.text(right - pdf.get_string_width(BRAND_MARK), y + 3.6 * unit, BRAND_MARK)
    pdf.link(left, y + .4 * unit, width, 4 * unit, BRAND_URL)
    pdf.set_font("Helvetica", "", 7.2)
    pages = f"Pág. {current_page}" + (f" de {total_pages}" if total_pages > 1 else "")
    label = f"{PROJECTION_FOOTER_TAG}  |  {pages}"
    pdf.text(right - pdf.get_string_width(label), y + 7.2 * unit, label)


class _StatementPDF(FPDF):
    def footer(self):
        _draw_pdf_footer(self, current_page=self.page_no())


class BusinessPlanPDF(FPDF):
    def normalize_text(self, text: str) -> str:
        return super().normalize_text(_pdf_safe_text(text))

    def header(self):
        _draw_pdf_logo_framed(self, x=self.w - 48.0, y=4.0, w=40.0, h=14.0)

    def footer(self):
        _draw_pdf_footer(self, report_title=self.title or "Plan de Negocios", current_page=self.page_no())


class OnePagerPDF(BusinessPlanPDF):
    """Lienzo sin encabezado automático para aprovechar una sola página."""

    def header(self):
        pass

    def footer(self):
        pass


def _section_title(pdf: FPDF, title: str) -> None:
    pdf.set_text_color(31, 78, 120)
    pdf.set_font("Helvetica", "B", 13)
    pdf.cell(0, 8, title, new_x="LMARGIN", new_y="NEXT")
    pdf.set_text_color(0, 0, 0)


def _body_text(pdf: FPDF, text: str) -> None:
    pdf.set_font("Helvetica", size=10)
    pdf.set_x(pdf.l_margin)
    pdf.multi_cell(
        pdf.w - pdf.l_margin - pdf.r_margin,
        5.5,
        text.strip() or "Pendiente de redacción.",
        new_x="LMARGIN",
        new_y="NEXT",
    )
    pdf.ln(1)


def _bullet_list(pdf: FPDF, items: list[str]) -> None:
    pdf.set_font("Helvetica", size=10)
    for item in items:
        pdf.set_x(pdf.l_margin)
        pdf.multi_cell(
            pdf.w - pdf.l_margin - pdf.r_margin,
            5.2,
            f"- {item}",
            new_x="LMARGIN",
            new_y="NEXT",
        )


def _render_compact_table(pdf: FPDF, df: pd.DataFrame, title: str, max_rows: int | None = None) -> None:
    _section_title(pdf, title)
    if df.empty:
        _body_text(pdf, "Sin información disponible.")
        return

    render_df = df.copy()
    if max_rows is not None:
        render_df = render_df.head(max_rows)

    columns = list(render_df.columns)
    table_width = pdf.w - pdf.l_margin - pdf.r_margin
    widths = []
    first_col_width = min(62, table_width * 0.30)
    remaining_width = (table_width - first_col_width) / max(len(columns) - 1, 1)
    for index, _ in enumerate(columns):
        widths.append(first_col_width if index == 0 else remaining_width)

    pdf.set_font("Helvetica", "B", 8)
    for column, width in zip(columns, widths):
        pdf.cell(width, 7, str(column)[:28], border=1, align="C")
    pdf.ln()

    pdf.set_font("Helvetica", size=7)
    for _, row in render_df.iterrows():
        for value, width in zip(row.tolist(), widths):
            if isinstance(value, (int, float, np.floating)):
                text = f"{value:,.0f}" if abs(float(value)) >= 1000 else f"{float(value):,.2f}"
            else:
                text = str(value)
            pdf.cell(width, 6.2, text[:28], border=1)
        pdf.ln()
    pdf.ln(2)


def _clean_excerpt(text: str, max_length: int) -> str:
    compact = " ".join((text or "").split())
    if len(compact) <= max_length:
        return compact
    truncated = compact[: max_length - 3].rsplit(" ", 1)[0]
    return f"{truncated}..."


def _draw_panel(
    pdf: FPDF,
    x: float,
    y: float,
    w: float,
    h: float,
    title: str,
    body_lines: list[str],
    *,
    fill_color: tuple[int, int, int],
    border_color: tuple[int, int, int],
    title_color: tuple[int, int, int] = (40, 40, 40),
    text_color: tuple[int, int, int] = (50, 50, 50),
) -> None:
    padding = 5
    pdf.set_draw_color(*border_color)
    pdf.set_fill_color(*fill_color)
    pdf.rect(x, y, w, h, style="DF")

    pdf.set_xy(x + padding, y + 4)
    pdf.set_text_color(*title_color)
    pdf.set_font("Helvetica", "B", 10)
    pdf.multi_cell(w - (padding * 2), 4.8, title, new_x="LEFT", new_y="NEXT")

    pdf.set_text_color(*text_color)
    pdf.set_font("Helvetica", size=8)
    body_y = pdf.get_y() + 1.5
    for line in body_lines:
        if body_y > y + h - 7:
            break
        pdf.set_xy(x + padding, body_y)
        pdf.multi_cell(
            w - (padding * 2),
            4.15,
            _clean_excerpt(str(line), 190),
            new_x="LEFT",
            new_y="NEXT",
        )
        body_y = pdf.get_y() + 0.6
    pdf.set_text_color(0, 0, 0)


CHART_COLORS = [(31, 78, 120), (54, 142, 93), (192, 77, 62)]


def _compact_axis_value(value: float) -> str:
    absolute = abs(value)
    if absolute >= 1_000_000:
        return f"{value / 1_000_000:.1f}M"
    if absolute >= 1_000:
        return f"{value / 1_000:.0f}k"
    return f"{value:.0f}"


def _draw_line_chart(
    pdf: FPDF,
    x: float,
    y: float,
    w: float,
    h: float,
    title: str,
    labels: list[str],
    series: dict[str, list[float]],
) -> None:
    """Dibuja un gráfico vectorial compatible con las fuentes base de FPDF."""
    values = [float(value) for items in series.values() for value in items]
    if not values or not labels:
        return
    minimum = min(0.0, min(values))
    maximum = max(0.0, max(values))
    if maximum == minimum:
        maximum = minimum + 1.0

    pdf.set_draw_color(170, 178, 185)
    pdf.set_fill_color(250, 251, 252)
    pdf.rect(x, y, w, h, style="DF")
    pdf.set_xy(x + 3, y + 2)
    pdf.set_text_color(45, 55, 65)
    pdf.set_font("Helvetica", "B", 8)
    pdf.cell(w - 6, 4, title)

    left, top, right, bottom = x + 16, y + 9, x + w - 4, y + h - 10
    chart_w, chart_h = right - left, bottom - top
    pdf.set_font("Helvetica", size=6)
    for step in range(3):
        ratio = step / 2
        value = maximum - (maximum - minimum) * ratio
        line_y = top + chart_h * ratio
        pdf.set_draw_color(220, 224, 228)
        pdf.line(left, line_y, right, line_y)
        pdf.set_xy(x + 1, line_y - 2)
        pdf.set_text_color(90, 95, 100)
        pdf.cell(14, 4, _compact_axis_value(value), align="R")

    point_count = max(len(labels), 1)
    for series_index, (name, items) in enumerate(series.items()):
        color = CHART_COLORS[series_index % len(CHART_COLORS)]
        pdf.set_draw_color(*color)
        previous = None
        for index, value in enumerate(items):
            point_x = left + (chart_w * index / max(point_count - 1, 1))
            point_y = top + (maximum - float(value)) / (maximum - minimum) * chart_h
            if previous is not None:
                pdf.line(previous[0], previous[1], point_x, point_y)
            pdf.set_fill_color(*color)
            pdf.ellipse(point_x - 0.8, point_y - 0.8, 1.6, 1.6, style="F")
            previous = (point_x, point_y)
        legend_x = left + series_index * max(chart_w / max(len(series), 1), 22)
        pdf.set_xy(legend_x, y + h - 7)
        pdf.set_text_color(*color)
        pdf.cell(3, 3, "-")
        pdf.cell(max(chart_w / max(len(series), 1) - 3, 15), 3, name[:18])

    pdf.set_text_color(80, 80, 80)
    for index, label in enumerate(labels):
        point_x = left + (chart_w * index / max(point_count - 1, 1))
        pdf.set_xy(point_x - 6, bottom + 1)
        pdf.cell(12, 3, label[:8], align="C")
    pdf.set_text_color(0, 0, 0)


def _draw_bar_chart(
    pdf: FPDF,
    x: float,
    y: float,
    w: float,
    h: float,
    title: str,
    categories: list[str],
    values: list[float],
) -> None:
    """Dibuja un gráfico de barras vectorial para líneas de negocio o categorías."""
    if not categories or not values:
        return
    clean_vals = [float(v) for v in values]
    max_val = max(max(clean_vals, default=1.0), 1.0)

    pdf.set_draw_color(170, 178, 185)
    pdf.set_fill_color(250, 251, 252)
    pdf.rect(x, y, w, h, style="DF")
    pdf.set_xy(x + 3, y + 2)
    pdf.set_text_color(45, 55, 65)
    pdf.set_font("Helvetica", "B", 8)
    pdf.cell(w - 6, 4, title)

    left, top, right, bottom = x + 16, y + 9, x + w - 4, y + h - 10
    chart_w, chart_h = right - left, bottom - top

    count = len(categories)
    gap = chart_w / max(count, 1)
    bar_width = min(14.0, gap * 0.55)

    pdf.set_font("Helvetica", size=6)
    for step in range(3):
        ratio = step / 2
        val = max_val * (1 - ratio)
        line_y = top + chart_h * ratio
        pdf.set_draw_color(220, 224, 228)
        pdf.line(left, line_y, right, line_y)
        pdf.set_xy(x + 1, line_y - 2)
        pdf.set_text_color(90, 95, 100)
        pdf.cell(14, 4, _compact_axis_value(val), align="R")

    for i, (cat, val) in enumerate(zip(categories, clean_vals)):
        bx = left + (i * gap) + (gap - bar_width) / 2
        bh = (val / max_val) * chart_h
        by = bottom - bh

        color = CHART_COLORS[i % len(CHART_COLORS)]
        pdf.set_fill_color(*color)
        pdf.set_draw_color(*color)
        pdf.rect(bx, by, bar_width, bh, style="F")

        pdf.set_xy(left + (i * gap), bottom + 1)
        pdf.set_text_color(60, 65, 70)
        pdf.cell(gap, 4, _clean_excerpt(str(cat), 14), align="C")
    pdf.set_text_color(0, 0, 0)



def _try_draw_image(pdf: FPDF, path_value: str, x: float, y: float, w: float, h: float) -> bool:
    if not path_value:
        return False
    path = Path(path_value)
    if not path.exists() or not path.is_file():
        return False
    try:
        pdf.image(str(path), x=x, y=y, w=w, h=h, keep_aspect_ratio=True)
        return True
    except Exception:
        return False


def _executive_conclusion(inputs: BusinessInputs, base_result: Dict[str, object]) -> str:
    viable_npv = base_result["npv"] > 0
    viable_irr = np.isfinite(base_result["irr_annual"]) and base_result["irr_annual"] > inputs.annual_discount_rate
    profitable = base_result["annual_net_income"] > 0

    if viable_npv and viable_irr and profitable:
        return (
            "El escenario base muestra viabilidad económica: el proyecto genera utilidad, crea valor y la rentabilidad supera la tasa mínima requerida. "
            "La prioridad de gestión debe centrarse en ejecutar la curva comercial, sostener márgenes y controlar capital de trabajo e inversiones."
        )
    if profitable:
        return (
            "El proyecto muestra rentabilidad contable, pero todavía no cumple de forma simultánea todos los criterios de creación de valor. "
            "La recomendación es ajustar mezcla comercial, estructura de costos y calendario de financiación antes de escalar la operación."
        )
    return (
        "El escenario base todavía no alcanza un nivel aceptable de rentabilidad para justificar la inversión en sus términos actuales. "
        "Se requiere rediseñar ventas, margen, gastos o estructura de capital antes de presentar este plan como versión definitiva."
    )


def _draw_kpi_card(
    pdf: FPDF,
    x: float,
    y: float,
    w: float,
    h: float,
    label: str,
    main_val: str,
    sub_val: str,
    *,
    fill_color: tuple[int, int, int],
    border_color: tuple[int, int, int],
    title_color: tuple[int, int, int],
    val_color: tuple[int, int, int],
    sub_color: tuple[int, int, int] = (80, 90, 100),
) -> None:
    """Dibuja una tarjeta KPI estilizada para la banda ejecutiva."""
    pdf.set_draw_color(*border_color)
    pdf.set_fill_color(*fill_color)
    pdf.rect(x, y, w, h, style="DF")

    # Barra superior de acento (1.2 mm)
    pdf.set_fill_color(*val_color)
    pdf.rect(x, y, w, 1.2, style="F")

    # Etiqueta
    pdf.set_xy(x + 2, y + 2.2)
    pdf.set_text_color(*title_color)
    pdf.set_font("Helvetica", "B", 6.2)
    pdf.cell(w - 4, 3.2, _clean_excerpt(label.upper(), 30), align="C")

    # Valor Principal
    pdf.set_xy(x + 2, y + 5.6)
    pdf.set_text_color(*val_color)
    pdf.set_font("Helvetica", "B", 9.5)
    pdf.cell(w - 4, 4.8, _clean_excerpt(main_val, 24), align="C")

    # Subtexto / Detalle
    pdf.set_xy(x + 1, y + 10.8)
    pdf.set_text_color(*sub_color)
    pdf.set_font("Helvetica", size=5.8)
    pdf.cell(w - 2, 3.2, _clean_excerpt(sub_val, 34), align="C")
    pdf.set_text_color(0, 0, 0)


def _draw_quadrant_card(
    pdf: FPDF,
    x: float,
    y: float,
    w: float,
    h: float,
    title: str,
    *,
    frame_color: tuple[int, int, int],
    border_color: tuple[int, int, int],
    fill_color: tuple[int, int, int] = (255, 255, 255),
) -> float:
    """Dibuja el marco y cabecera de un cuadrante. Retorna la coordenada Y para el contenido."""
    pdf.set_draw_color(*border_color)
    pdf.set_fill_color(*fill_color)
    pdf.rect(x, y, w, h, style="DF")

    header_h = 5.8
    pdf.set_fill_color(*frame_color)
    pdf.rect(x, y, w, header_h, style="F")

    pdf.set_xy(x + 4, y + 1.2)
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("Helvetica", "B", 7.8)
    pdf.cell(w - 8, 3.8, _clean_excerpt(title.upper(), 45))
    pdf.set_text_color(0, 0, 0)
    return y + header_h + 2.0


def create_onepager_report(
    inputs: BusinessInputs,
    base_result: Dict[str, object],
    narrative_sections: Dict[str, str],
    onepager_config: Dict[str, object],
) -> bytes:
    """Genera un OnePager ejecutivo (Investment Teaser) del plan de negocios."""
    pdf = OnePagerPDF(format="A4")
    pdf.set_auto_page_break(auto=False)
    pdf.set_title(f"OnePager - {inputs.company_name}")
    pdf.add_page()

    theme_name = str(onepager_config.get("theme", "Reciclaje Industrial"))
    theme = ONEPAGER_THEMES.get(theme_name, ONEPAGER_THEMES["Reciclaje Industrial"])

    page_x = 10.0
    page_y = 10.0
    page_w = 190.0

    # -------------------------------------------------------------
    # 1. CABECERA EJECUTIVA (Y: 10mm -> 36mm | Altura: 26mm)
    # -------------------------------------------------------------
    pdf.set_draw_color(*theme["frame"])
    pdf.set_fill_color(*theme["frame"])
    pdf.rect(page_x, page_y, page_w, 26, style="F")

    brand_name = str(onepager_config.get("brand_name", inputs.company_name))
    headline = str(onepager_config.get("headline", "PLAN DE NEGOCIOS & INVERSIÓN"))
    subheadline = str(onepager_config.get("subheadline", "Propuesta de inversión, mercado y retorno ejecutivo."))
    slogan = str(onepager_config.get("slogan", ""))

    logo_path = str(onepager_config.get("logo_path", ""))
    logo_drawn = _try_draw_image(pdf, logo_path, page_x + page_w - 46, page_y + 2, 40, 10)

    header_text_w = page_w - (52 if logo_drawn else 48)

    # Supertag
    pdf.set_xy(page_x + 6, page_y + 3)
    pdf.set_text_color(255, 198, 76)
    pdf.set_font("Helvetica", "B", 7.2)
    pdf.cell(header_text_w, 3.5, "GJVCORP  |  EXECUTIVE INVESTMENT TEASER")

    # Nombre de Marca / Empresa
    pdf.set_xy(page_x + 6, page_y + 6.8)
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("Helvetica", "B", 16)
    pdf.cell(header_text_w, 7.5, _clean_excerpt(brand_name, 38))

    # Titular
    pdf.set_xy(page_x + 6, page_y + 14.8)
    pdf.set_font("Helvetica", "B", 8.8)
    pdf.set_text_color(240, 245, 250)
    pdf.cell(header_text_w, 4.2, _clean_excerpt(headline, 65))

    # Subtítulo / Slogan
    pdf.set_xy(page_x + 6, page_y + 19.4)
    pdf.set_font("Helvetica", size=7.2)
    pdf.set_text_color(210, 230, 245)
    pdf.cell(header_text_w, 3.8, _clean_excerpt(slogan if slogan else subheadline, 85))

    # 2. BANDA DE KPIS PRINCIPALES (Y: 38.5mm -> 55.5mm | Altura: 17mm)
    # -------------------------------------------------------------
    kpi_y = 38.5
    kpi_h = 16.5
    kpi_gap = 3.5
    kpi_w = (page_w - (3 * kpi_gap)) / 4.0  # 44.87 mm

    # Card 1: Inversión Total
    _draw_kpi_card(
        pdf,
        page_x + (0 * (kpi_w + kpi_gap)),
        kpi_y,
        kpi_w,
        kpi_h,
        "Inversión Requerida",
        _money(base_result["initial_funding_need"]),
        f"CAPEX + CT Inicial",
        fill_color=theme["panel_fill"],
        border_color=theme["panel_border"],
        title_color=theme["title"],
        val_color=theme["frame"],
    )

    # Card 2: Estructura de Capital
    _draw_kpi_card(
        pdf,
        page_x + (1 * (kpi_w + kpi_gap)),
        kpi_y,
        kpi_w,
        kpi_h,
        "Aporte vs Deuda",
        f"Eq: {_money(base_result['equity_contribution'])}",
        f"Deuda: {_money(inputs.loan_amount)}",
        fill_color=theme["panel_fill"],
        border_color=theme["panel_border"],
        title_color=theme["title"],
        val_color=theme["frame"],
    )

    # Card 3: Rentabilidad (VAN / TIR)
    irr_text = _percentage(base_result["irr_annual"])
    _draw_kpi_card(
        pdf,
        page_x + (2 * (kpi_w + kpi_gap)),
        kpi_y,
        kpi_w,
        kpi_h,
        "VAN & Retorno (TIR)",
        f"VAN: {_money(base_result['npv'])}",
        f"TIR Estimada: {irr_text}",
        fill_color=theme["highlight_fill"],
        border_color=theme["highlight_border"],
        title_color=theme["title"],
        val_color=theme["title"],
    )

    # Card 4: Eficiencia y Retorno
    payback_text = f"Año {base_result['payback_year']}" if base_result["payback_year"] else "> Horizonte"
    _draw_kpi_card(
        pdf,
        page_x + (3 * (kpi_w + kpi_gap)),
        kpi_y,
        kpi_w,
        kpi_h,
        "Payback & Margen",
        f"Payback: {payback_text}",
        f"Margen Contrib: {_percentage(base_result['contribution_margin_ratio'])}",
        fill_color=theme["panel_fill"],
        border_color=theme["panel_border"],
        title_color=theme["title"],
        val_color=theme["frame"],
    )

    # -------------------------------------------------------------
    # CUADRANTES PRINCIPALES (2 Filas x 2 Columnas)
    # -------------------------------------------------------------
    col_gap = 4.0
    col_w = (page_w - col_gap) / 2.0  # 93.0 mm
    left_x = page_x
    right_x = page_x + col_w + col_gap

    row1_y = 57.5
    row1_h = 113.0

    row2_y = 173.5
    row2_h = 112.5

    padding = 3.5
    inner_w = col_w - (padding * 2)

    # Extraer textos y defaults
    summary_excerpt = _clean_excerpt(narrative_sections.get("Resumen Ejecutivo", ""), 220)
    market_excerpt = _clean_excerpt(narrative_sections.get("Análisis de Mercado y Competencia", ""), 180)
    product_excerpt = _clean_excerpt(narrative_sections.get("Productos o Servicios", ""), 180)
    operations_excerpt = _clean_excerpt(narrative_sections.get("Plan de Operaciones y Logística", ""), 160)

    opportunity_title = str(onepager_config.get("opportunity_title", "1. OPORTUNIDAD & PROPUESTA DE VALOR"))
    market_title = str(onepager_config.get("market_title", "2. MERCADO & MODELO COMERCIAL"))
    pricing_title = str(onepager_config.get("pricing_title", "3. DESEMPEÑO FINANCIERO PROYECTADO"))
    value_box_title = str(onepager_config.get("value_box_title", "4. USO DE FONDOS, HITOS & CONTACTO"))
    value_box_text = str(onepager_config.get("value_box_text", product_excerpt))

    opportunity_bullets = list(onepager_config.get("opportunity_bullets", []))
    market_bullets = list(onepager_config.get("market_bullets", []))
    pricing_bullets = list(onepager_config.get("pricing_bullets", []))

    # =============================================================
    # CUADRANTE 1: OPORTUNIDAD & PROPUESTA DE VALOR (Top-Left)
    # =============================================================
    cur_y = _draw_quadrant_card(
        pdf, left_x, row1_y, col_w, row1_h,
        opportunity_title,
        frame_color=theme["frame"],
        border_color=theme["panel_border"],
    )

    # Bloque 1: Problema / Oportunidad
    pdf.set_xy(left_x + padding, cur_y)
    pdf.set_font("Helvetica", "B", 7.2)
    pdf.set_text_color(*theme["title"])
    pdf.cell(inner_w, 3.5, "A. Problema u Oportunidad Detectada")
    cur_y += 3.8
    pdf.set_xy(left_x + padding, cur_y)
    pdf.set_font("Helvetica", size=6.8)
    pdf.set_text_color(*theme["text"])
    prob_text = opportunity_bullets[0] if opportunity_bullets else summary_excerpt
    pdf.multi_cell(inner_w, 3.4, _clean_excerpt(prob_text, 170), new_x="LEFT", new_y="NEXT")
    cur_y = pdf.get_y() + 2.0

    # Bloque 2: Solución y Propuesta de Valor
    pdf.set_xy(left_x + padding, cur_y)
    pdf.set_font("Helvetica", "B", 7.2)
    pdf.set_text_color(*theme["title"])
    pdf.cell(inner_w, 3.5, "B. Solución & Propuesta de Valor")
    cur_y += 3.8
    pdf.set_xy(left_x + padding, cur_y)
    pdf.set_font("Helvetica", size=6.8)
    pdf.set_text_color(*theme["text"])
    sol_text = value_box_text if value_box_text else product_excerpt
    pdf.multi_cell(inner_w, 3.4, _clean_excerpt(sol_text, 180), new_x="LEFT", new_y="NEXT")
    cur_y = pdf.get_y() + 2.0

    # Bloque 3: Ventajas Diferenciales / Impacto
    pdf.set_xy(left_x + padding, cur_y)
    pdf.set_font("Helvetica", "B", 7.2)
    pdf.set_text_color(*theme["title"])
    pdf.cell(inner_w, 3.5, "C. Factores Clave de Éxito")
    cur_y += 3.8
    pdf.set_font("Helvetica", size=6.6)
    pdf.set_text_color(*theme["text"])

    diff_bullets = opportunity_bullets[1:] if len(opportunity_bullets) > 1 else [
        f"Modelo escalable con horizonte a {inputs.years} años.",
        f"Estructuración técnica y financiera validada en escenario base.",
    ]
    for bullet in diff_bullets[:2]:
        if cur_y > row1_y + row1_h - 18:
            break
        pdf.set_xy(left_x + padding, cur_y)
        pdf.multi_cell(inner_w, 3.3, f"* {_clean_excerpt(bullet, 100)}", new_x="LEFT", new_y="NEXT")
        cur_y = pdf.get_y() + 1.0

    # Cita o Frase destacada al pie del cuadrante 1
    quote = str(onepager_config.get("quote", ""))
    if quote:
        quote_h = 10.5
        quote_y = row1_y + row1_h - quote_h - 2.5
        pdf.set_draw_color(*theme["highlight_border"])
        pdf.set_fill_color(*theme["panel_fill"])
        pdf.rect(left_x + padding, quote_y, inner_w, quote_h, style="DF")
        pdf.set_xy(left_x + padding + 2, quote_y + 1.5)
        pdf.set_font("Helvetica", "I", 6.3)
        pdf.set_text_color(*theme["title"])
        pdf.multi_cell(inner_w - 4, 3.2, f'"{_clean_excerpt(quote, 115)}"', align="C")

    # =============================================================
    # CUADRANTE 2: MERCADO & MODELO COMERCIAL (Top-Right)
    # =============================================================
    cur_y_r = _draw_quadrant_card(
        pdf, right_x, row1_y, col_w, row1_h,
        market_title,
        frame_color=theme["frame"],
        border_color=theme["panel_border"],
    )

    # Bloque 1: Mercado Objetivo & Demanda
    pdf.set_xy(right_x + padding, cur_y_r)
    pdf.set_font("Helvetica", "B", 7.2)
    pdf.set_text_color(*theme["title"])
    pdf.cell(inner_w, 3.5, "A. Cliente Objetivo & Mercado")
    cur_y_r += 3.8
    pdf.set_xy(right_x + padding, cur_y_r)
    pdf.set_font("Helvetica", size=6.8)
    pdf.set_text_color(*theme["text"])
    mkt_summary = market_bullets[0] if market_bullets else market_excerpt
    pdf.multi_cell(inner_w, 3.4, _clean_excerpt(mkt_summary, 160), new_x="LEFT", new_y="NEXT")
    cur_y_r = pdf.get_y() + 2.0

    # Bloque 2: Líneas de Negocio Clave
    pdf.set_xy(right_x + padding, cur_y_r)
    pdf.set_font("Helvetica", "B", 7.2)
    pdf.set_text_color(*theme["title"])
    pdf.cell(inner_w, 3.5, "B. Líneas de Negocio Principales (Año 1)")
    cur_y_r += 4.0

    product_rows = base_result["annual_sales"].copy()
    product_rows = product_rows[product_rows["Linea"] != "Totales"].head(3)

    for _, row in product_rows.iterrows():
        p_name = str(row["Linea"])
        p_sales = _money(float(row["Año 1"]))
        
        pdf.set_draw_color(*theme["panel_border"])
        pdf.set_fill_color(250, 252, 255)
        pdf.rect(right_x + padding, cur_y_r, inner_w, 6.2, style="DF")

        pdf.set_xy(right_x + padding + 1.5, cur_y_r + 1.2)
        pdf.set_font("Helvetica", "B", 6.8)
        pdf.set_text_color(*theme["title"])
        pdf.cell(inner_w * 0.58, 3.8, _clean_excerpt(p_name, 26))

        pdf.set_font("Helvetica", size=6.2)
        pdf.set_text_color(*theme["text"])
        pdf.cell(inner_w * 0.38, 3.8, f"Ventas A1: {p_sales}", align="R")
        cur_y_r += 7.0

    # Bloque 3: Estrategia de Ventas y Canales
    cur_y_r += 1.0
    pdf.set_xy(right_x + padding, cur_y_r)
    pdf.set_font("Helvetica", "B", 7.2)
    pdf.set_text_color(*theme["title"])
    pdf.cell(inner_w, 3.5, "C. Canales y Estrategia Comercial")
    cur_y_r += 3.8
    pdf.set_font("Helvetica", size=6.8)
    pdf.set_text_color(*theme["text"])

    c_bullets = pricing_bullets if pricing_bullets else [operations_excerpt]
    for bullet in c_bullets[:2]:
        if cur_y_r > row1_y + row1_h - 10:
            break
        pdf.set_xy(right_x + padding, cur_y_r)
        pdf.multi_cell(inner_w, 3.3, f"* {_clean_excerpt(bullet, 110)}", new_x="LEFT", new_y="NEXT")
        cur_y_r = pdf.get_y() + 1.0

    # =============================================================
    # CUADRANTE 3: DESEMPEÑO FINANCIERO & GRÁFICO (Bottom-Left)
    # =============================================================
    cur_y_f = _draw_quadrant_card(
        pdf, left_x, row2_y, col_w, row2_h,
        "3. DESEMPEÑO FINANCIERO PROYECTADO",
        frame_color=theme["frame"],
        border_color=theme["panel_border"],
    )

    # Gráfico Vectorial de Ventas Multi-anuales
    total_sales_row = base_result["annual_sales"].loc[
        base_result["annual_sales"]["Linea"] == "Totales"
    ].iloc[0]
    onepager_year_columns = [
        col for col in base_result["annual_sales"].columns
        if col not in {"Linea", "Unidad", "IVA ventas", "IVA costos"}
    ]

    chart_w = inner_w
    chart_h = 32.0
    _draw_line_chart(
        pdf,
        left_x + padding,
        cur_y_f,
        chart_w,
        chart_h,
        "EVOLUCIÓN DE VENTAS PROYECTADAS",
        [col.replace("Año ", "A") for col in onepager_year_columns],
        {"Ventas": [float(total_sales_row[col]) for col in onepager_year_columns]},
    )
    cur_y_f += chart_h + 3.0

    # Grid de Métricas Financieras Clave (2 columnas)
    grid_w = inner_w / 2.0 - 1.5
    metrics_left = [
        ("Ingresos Año 1", _money(base_result["annual_revenue"])),
        ("EBITDA Año 1", _money(base_result["annual_ebitda"])),
        ("Utilidad Neta A1", _money(base_result["annual_net_income"])),
    ]
    metrics_right = [
        ("P. Equilibrio Mensual", _money(base_result["break_even_sales_monthly"])),
        ("Margen Contribución", _percentage(base_result["contribution_margin_ratio"])),
        ("Caja Final del Plan", _money(base_result["ending_cash"])),
    ]

    for idx, ((lbl_l, val_l), (lbl_r, val_r)) in enumerate(zip(metrics_left, metrics_right)):
        m_y = cur_y_f + (idx * 5.4)

        # Columna Izquierda
        pdf.set_draw_color(225, 232, 240)
        pdf.set_fill_color(248, 250, 253)
        pdf.rect(left_x + padding, m_y, grid_w, 4.8, style="DF")
        pdf.set_xy(left_x + padding + 1.5, m_y + 0.9)
        pdf.set_font("Helvetica", size=5.8)
        pdf.set_text_color(*theme["title"])
        pdf.cell(grid_w * 0.55, 3.0, lbl_l)
        pdf.set_font("Helvetica", "B", 6.4)
        pdf.set_text_color(*theme["frame"])
        pdf.cell(grid_w * 0.40, 3.0, val_l, align="R")

        # Columna Derecha
        r_x_pos = left_x + padding + grid_w + 3.0
        pdf.rect(r_x_pos, m_y, grid_w, 4.8, style="DF")
        pdf.set_xy(r_x_pos + 1.5, m_y + 0.9)
        pdf.set_font("Helvetica", size=5.8)
        pdf.set_text_color(*theme["title"])
        pdf.cell(grid_w * 0.55, 3.0, lbl_r)
        pdf.set_font("Helvetica", "B", 6.4)
        pdf.set_text_color(*theme["frame"])
        pdf.cell(grid_w * 0.40, 3.0, val_r, align="R")

    cur_y_f += (len(metrics_left) * 5.4) + 2.0

    # Dictamen Ejecutivo de Viabilidad
    conc_h = row2_y + row2_h - cur_y_f - 2.5
    if conc_h > 10.0:
        pdf.set_draw_color(*theme["panel_border"])
        pdf.set_fill_color(*theme["panel_fill"])
        pdf.rect(left_x + padding, cur_y_f, inner_w, conc_h, style="DF")
        pdf.set_xy(left_x + padding + 2, cur_y_f + 1.5)
        pdf.set_font("Helvetica", "B", 6.2)
        pdf.set_text_color(*theme["title"])
        pdf.cell(inner_w - 4, 3.0, "DICTAMEN DE VIABILIDAD:")
        pdf.set_xy(left_x + padding + 2, cur_y_f + 4.6)
        pdf.set_font("Helvetica", size=5.8)
        pdf.set_text_color(*theme["text"])
        pdf.multi_cell(inner_w - 4, 2.9, _clean_excerpt(_executive_conclusion(inputs, base_result), 180))

    # =============================================================
    # CUADRANTE 4: USO DE FONDOS, HITOS & CONTACTO (Bottom-Right)
    # =============================================================
    cur_y_u = _draw_quadrant_card(
        pdf, right_x, row2_y, col_w, row2_h,
        "4. USO DE FONDOS & CONTACTO EJECUTIVO",
        frame_color=theme["frame"],
        border_color=theme["panel_border"],
    )

    # Bloque 1: Uso de Fondos
    pdf.set_xy(right_x + padding, cur_y_u)
    pdf.set_font("Helvetica", "B", 7.2)
    pdf.set_text_color(*theme["title"])
    pdf.cell(inner_w, 3.5, "A. Destino de la Inversión")
    cur_y_u += 3.8
    pdf.set_xy(right_x + padding, cur_y_u)
    pdf.set_font("Helvetica", size=6.8)
    pdf.set_text_color(*theme["text"])

    inv_lines = len(inputs.investment_items)
    roles_cnt = len(inputs.team_roles)
    use_text = (
        f"Inversión de {_money(base_result['initial_funding_need'])} destinada a {inv_lines} activos estructurados, "
        f"equipo de {roles_cnt} cargos y capital de trabajo inicial para puesta en marcha."
    )
    pdf.multi_cell(inner_w, 3.3, _clean_excerpt(use_text, 160), new_x="LEFT", new_y="NEXT")
    cur_y_u = pdf.get_y() + 2.0

    # Bloque 2: Hitos Clave y Retorno
    pdf.set_xy(right_x + padding, cur_y_u)
    pdf.set_font("Helvetica", "B", 7.2)
    pdf.set_text_color(*theme["title"])
    pdf.cell(inner_w, 3.5, "B. Hitos de Ejecución y Retorno")
    cur_y_u += 3.8
    pdf.set_font("Helvetica", size=6.6)
    pdf.set_text_color(*theme["text"])

    milestones_bullets = [
        f"Financiación: Aporte propio {_money(base_result['equity_contribution'])} + Deuda {_money(inputs.loan_amount)}.",
        f"Creación de valor: Retorno de capital proyectado en {payback_text} con VAN de {_money(base_result['npv'])}.",
    ]
    for bullet in milestones_bullets:
        if cur_y_u > row2_y + row2_h - 34:
            break
        pdf.set_xy(right_x + padding, cur_y_u)
        pdf.multi_cell(inner_w, 3.2, f"* {_clean_excerpt(bullet, 110)}", new_x="LEFT", new_y="NEXT")
        cur_y_u = pdf.get_y() + 1.0

    # Bloque 3: Tarjeta de Contacto Ejecutivo (Fondo destacado)
    contact_name = str(onepager_config.get("contact_name", "")).strip() or inputs.company_name
    contact_role = str(onepager_config.get("contact_role", "")).strip()
    contact_email = str(onepager_config.get("contact_email", "")).strip()
    contact_phone = str(onepager_config.get("contact_phone", "")).strip()
    contact_city = str(onepager_config.get("contact_city", "")).strip()
    contact_website = str(onepager_config.get("contact_website", "")).strip()

    card_contact_h = 28.0
    card_contact_y = row2_y + row2_h - card_contact_h - 2.5

    pdf.set_draw_color(*theme["frame"])
    pdf.set_fill_color(*theme["highlight_fill"])
    pdf.rect(right_x + padding, card_contact_y, inner_w, card_contact_h, style="DF")

    # Header de Contacto
    pdf.set_xy(right_x + padding + 3, card_contact_y + 1.8)
    pdf.set_font("Helvetica", "B", 7.0)
    pdf.set_text_color(*theme["title"])
    pdf.cell(inner_w - 6, 3.2, "INFORMACIÓN DE CONTACTO / PRESENTACIÓN")

    # Nombre y Cargo
    pdf.set_xy(right_x + padding + 3, card_contact_y + 5.5)
    pdf.set_font("Helvetica", "B", 7.8)
    pdf.set_text_color(*theme["frame"])
    contact_headline = f"{contact_name}" + (f" - {contact_role}" if contact_role else "")
    pdf.cell(inner_w - 6, 3.8, _clean_excerpt(contact_headline, 40))

    # Filas de datos
    pdf.set_font("Helvetica", size=6.4)
    pdf.set_text_color(*theme["text"])

    line1_parts = [p for p in [contact_email, contact_phone] if p]
    if line1_parts:
        pdf.set_xy(right_x + padding + 3, card_contact_y + 10.0)
        pdf.cell(inner_w - 6, 3.2, _clean_excerpt("  |  ".join(line1_parts), 45))

    line2_parts = [p for p in [contact_city, contact_website] if p]
    if line2_parts:
        pdf.set_xy(right_x + padding + 3, card_contact_y + 14.2)
        pdf.cell(inner_w - 6, 3.2, _clean_excerpt("  |  ".join(line2_parts), 45))

    _draw_pdf_logo_framed(pdf, x=page_x + page_w - 46.0, y=page_y + (13 if logo_drawn else 4.5),
                          w=42.0, h=11.0 if logo_drawn else 16.0)

    pdf.set_xy(right_x + padding + 3, card_contact_y + 19.5)
    pdf.set_font("Helvetica", "I", 5.6)
    pdf.set_text_color(90, 100, 110)
    pdf.cell(inner_w - 6, 3.0, "Documento estrictamente confidencial para fines de inversión y financiamiento.", align="C")

    _draw_pdf_footer(pdf, f"OnePager Ejecutivo - {_clean_excerpt(inputs.company_name, 25)}", 1, 1)

    return bytes(pdf.output())


class InvestmentDeckPDF(BusinessPlanPDF):
    """Lienzo A4 Horizontal (Landscape 16:9) para el Investment Business Report (20 Páginas)."""

    def header(self):
        pass


    deck_dark = True
    deck_pages = 20

    def footer(self):
        _draw_pdf_footer(self, "Investment Report", self.page_no(), self.deck_pages, dark_mode=self.deck_dark)


def _draw_deck_header(
    pdf: FPDF,
    page_num: int,
    total_pages: int,
    supertag: str,
    title_conclusion: str,
    dark_mode: bool = False,
) -> float:
    """Dibuja la cabecera ejecutiva estilo 'Answer First' para las páginas del deck."""
    if dark_mode:
        pdf.set_fill_color(26, 26, 26)
        pdf.rect(0, 0, 297, 210, style="F")
        pdf.set_fill_color(0, 184, 148)
        pdf.rect(0, 0, 6, 210, style="F")

        pdf.set_xy(12, 8)
        pdf.set_text_color(0, 184, 148)
        pdf.set_font("Helvetica", "B", 7.5)
        pdf.cell(200, 4, _pdf_safe_text(supertag.upper()))

        pdf.set_xy(12, 12.5)
        pdf.set_text_color(255, 255, 255)
        pdf.set_font("Helvetica", "B", 13)
        pdf.cell(220, 6, _pdf_safe_text(title_conclusion))

        pdf.set_xy(235, 8)
        pdf.set_text_color(160, 170, 180)
        pdf.set_font("Helvetica", "B", 8)
        pdf.cell(50, 4, f"PÁG {page_num} / {total_pages}", align="R")

        _draw_pdf_logo_framed(pdf, x=242.0, y=3.5, w=48.0, h=16.0)
        pdf.deck_dark = dark_mode
        return 22.0

    # Modo Claro (Default)
    pdf.set_fill_color(255, 255, 255)
    pdf.rect(0, 0, 297, 210, style="F")
    
    # Barra superior de acento
    pdf.set_fill_color(11, 74, 135)
    pdf.rect(12, 8, 225, 1.5, style="F")

    pdf.set_xy(12, 11)
    pdf.set_text_color(11, 74, 135)
    pdf.set_font("Helvetica", "B", 7.5)
    pdf.cell(200, 4, _pdf_safe_text(supertag.upper()))

    pdf.set_xy(12, 15.5)
    pdf.set_text_color(20, 30, 40)
    pdf.set_font("Helvetica", "B", 12.5)
    pdf.multi_cell(225, 5.5, _pdf_safe_text(title_conclusion), new_x="LEFT", new_y="NEXT")

    pdf.set_xy(235, 11)
    pdf.set_text_color(120, 130, 140)
    pdf.set_font("Helvetica", "B", 8)
    pdf.cell(50, 4, f"PÁG {page_num} / {total_pages}", align="R")

    # Línea separadora
    pdf.set_draw_color(220, 226, 232)
    pdf.line(12, 25, 237, 25)

    _draw_pdf_logo_framed(pdf, x=242.0, y=3.5, w=48.0, h=16.0)
    pdf.deck_dark = dark_mode
    return 28.0


def create_investment_report_pdf(
    inputs: BusinessInputs,
    base_result: Dict[str, object],
    scenarios: Dict[str, Dict[str, object]],
    narrative_sections: Dict[str, str],
    onepager_config: Dict[str, object],
) -> bytes:
    """Genera el Investment Business Report de 20 páginas A4 Horizontal (Landscape 16:9)."""
    pdf = InvestmentDeckPDF(orientation="L", unit="mm", format="A4")
    pdf.set_auto_page_break(auto=False)
    pdf.set_title(f"Investment Report - {inputs.company_name}")

    total_pages = pdf.deck_pages
    funding_need = float(base_result.get("initial_funding_need", 0.0))
    equity_contrib = float(base_result.get("equity_contribution", 0.0))
    equity_ratio = (equity_contrib / funding_need) if funding_need > 0 else 0.0
    payback_text = f"Año {base_result['payback_year']}" if base_result.get("payback_year") else "> Horizonte"
    irr_val = float(base_result.get("irr_annual", 0.0))

    # =========================================================================
    # PÁGINA 1: PORTADA CINEMATOGRÁFICA (Oscuro Grafito)
    # =========================================================================
    pdf.add_page()
    pdf.set_fill_color(26, 26, 26)
    pdf.rect(0, 0, 297, 210, style="F")
    pdf.set_fill_color(0, 184, 148)
    pdf.rect(0, 0, 10, 210, style="F")
    _draw_pdf_logo_framed(pdf, 242, 8, 48, 20)

    pdf.set_xy(22, 35)
    pdf.set_text_color(0, 184, 148)
    pdf.set_font("Helvetica", "B", 11)
    pdf.cell(200, 6, "GJVCORP  |  EXECUTIVE INVESTMENT MEMORANDUM")

    pdf.set_xy(22, 46)
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("Helvetica", "B", 30)
    pdf.cell(250, 14, _pdf_safe_text(inputs.company_name))

    pdf.set_xy(22, 62)
    pdf.set_text_color(0, 184, 148)
    pdf.set_font("Helvetica", "B", 15)
    pdf.cell(250, 8, "Transformamos recursos en nuevas oportunidades industriales")

    pdf.set_xy(22, 74)
    pdf.set_text_color(180, 190, 200)
    pdf.set_font("Helvetica", size=10)
    summary_text = narrative_sections.get("Resumen Ejecutivo", "")
    pdf.multi_cell(220, 5.2, _clean_excerpt(summary_text, 320))

    # Tarjeta inferior de datos en portada
    pdf.set_draw_color(50, 55, 60)
    pdf.set_fill_color(36, 38, 42)
    pdf.rect(22, 145, 253, 40, style="DF")

    pdf.set_xy(28, 151)
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("Helvetica", "B", 10)
    pdf.cell(100, 5, "DATOS DE LA OPORTUNIDAD")

    pdf.set_xy(28, 160)
    pdf.set_text_color(180, 190, 200)
    pdf.set_font("Helvetica", size=8.5)
    pdf.cell(120, 5, f"Inversión Requerida: {_money(funding_need)}  |  Aporte Promotor: {_percentage(equity_ratio)}")
    pdf.set_xy(28, 166)
    pdf.cell(120, 5, f"Ventas Proyectadas A1: {_money(base_result['annual_revenue'])}  |  EBITDA A1: {_money(base_result['annual_ebitda'])}")
    pdf.set_xy(28, 172)
    pdf.cell(120, 5, f"VAN Estimado ({_percentage(inputs.annual_discount_rate)}): {_money(base_result['npv'])}  |  TIR Anual: {_percentage(irr_val)}")

    geographic_scope = str(onepager_config.get("contact_city", "Ecuador")).strip() or "Ecuador"
    pdf.cell(105, 5, f"Ubicación: {geographic_scope}", align="R")
    pdf.set_xy(160, 166)
    pdf.set_text_color(180, 190, 200)
    pdf.set_font("Helvetica", size=8.5)
    pdf.cell(105, 5, "Horizonte: 5 Años  |  Documento Confidencial", align="R")

    # =========================================================================
    # PÁGINA 2: RESUMEN EJECUTIVO EN 30 SEGUNDOS (6 KPIs Gigantes)
    # =========================================================================
    pdf.add_page()
    _draw_deck_header(
        pdf, 2, total_pages,
        f"{inputs.company_name.upper()} EN 30 SEGUNDOS",
        "El proyecto combina alta rentabilidad, resiliencia operativa y retorno acelerado del capital."
    )

    kpi_cards = [
        ("INVERSIÓN TOTAL", _money(funding_need), f"CAPEX + Capital de Trabajo Inicial"),
        ("APORTE PROMOTOR", _percentage(equity_ratio), f"Aporte Patrimonial: {_money(equity_contrib)}"),
        ("VENTAS AÑO 1", _money(base_result["annual_revenue"]), "Facturación Base Proyectada"),
        ("EBITDA AÑO 1", _money(base_result["annual_ebitda"]), f"Margen EBITDA: {_percentage(base_result['annual_ebitda'] / base_result['annual_revenue'] if base_result['annual_revenue'] > 0 else 0)}"),
        ("VALOR ACTUAL NETO (VAN)", _money(base_result["npv"]), f"Tasa Descuento Exigida: {_percentage(inputs.annual_discount_rate)}"),
        ("TIR & PAYBACK", _percentage(irr_val), f"Recuperación del Capital: {payback_text}"),
    ]

    card_w, card_h = 85.0, 68.0
    for idx, (label, main_v, sub_v) in enumerate(kpi_cards):
        col = idx % 3
        row = idx // 3
        cx = 12.0 + col * (card_w + 9.0)
        cy = 34.0 + row * (card_h + 10.0)

        pdf.set_draw_color(210, 218, 226)
        pdf.set_fill_color(248, 250, 253)
        pdf.rect(cx, cy, card_w, card_h, style="DF")

        pdf.set_fill_color(0, 184, 148)
        pdf.rect(cx, cy, card_w, 3.0, style="F")

        pdf.set_xy(cx + 4, cy + 8)
        pdf.set_text_color(11, 74, 135)
        pdf.set_font("Helvetica", "B", 9)
        pdf.cell(card_w - 8, 4, label)

        pdf.set_xy(cx + 4, cy + 22)
        pdf.set_text_color(0, 184, 148)
        pdf.set_font("Helvetica", "B", 18)
        pdf.cell(card_w - 8, 10, main_v)

        pdf.set_xy(cx + 4, cy + 46)
        pdf.set_text_color(90, 100, 110)
        pdf.set_font("Helvetica", size=8.5)
        pdf.multi_cell(card_w - 8, 4.2, sub_v)

    # =========================================================================
    # PÁGINA 3: LA OPORTUNIDAD INDUSTRIAL Y DE MERCADO
    # =========================================================================
    pdf.add_page()
    _draw_deck_header(
        pdf, 3, total_pages,
        "LA OPORTUNIDAD DE MERCADO",
        "Atención a la demandainsatisfecha mediante una estructura de costos y entrega altamente eficiente."
    )

    col_w, col_h = 86.0, 155.0
    op_cols = [
        ("1. EL PROBLEMA EN EL MERCADO", [
            "Inadecuada atención de requerimientos específicos de clientes.",
            "Volatilidad de costos e inestabilidad en cadena de suministro.",
            "Inestabilidad en especificaciones técnicas de proveedores tradicionales.",
            "Altos costos operativos y rigidez en tiempos de entrega."
        ], (253, 242, 242), (230, 180, 180), (180, 40, 40)),
        (f"2. LA SOLUCIÓN {inputs.company_name.upper()[:14]}", [
            "Operación integrada con tecnología de transformación optimizada.",
            "Garantía de calidad con estándares y homogenización de servicio.",
            "Abastecimiento continuo a precios altamente competitivos.",
            "Trazabilidad operativa y cumplimiento de estándares del sector."
        ], (242, 250, 246), (170, 220, 195), (0, 140, 110)),
        ("3. EL VALOR CREADO", [
            "Validar el costo para el cliente frente a otras ofertas.",
            f"Generación de EBITDA superior a {_percentage(base_result['annual_ebitda'] / base_result['annual_revenue'] if base_result['annual_revenue'] > 0 else 0.25)} en Año 1.",
            "Contratos recurrentes con clientes clave e institucionales.",
            "Fosa defensiva sustentada en eficiencia de escala y servicio."
        ], (242, 246, 252), (180, 205, 230), (11, 74, 135)),
    ]

    for idx, (col_title, items, fill_c, border_c, text_c) in enumerate(op_cols):
        cx = 12.0 + idx * (col_w + 7.5)
        cy = 34.0

        pdf.set_draw_color(*border_c)
        pdf.set_fill_color(*fill_c)
        pdf.rect(cx, cy, col_w, col_h, style="DF")

        pdf.set_xy(cx + 5, cy + 6)
        pdf.set_text_color(*text_c)
        pdf.set_font("Helvetica", "B", 10)
        pdf.cell(col_w - 10, 5, _pdf_safe_text(col_title))

        iy = cy + 18
        pdf.set_font("Helvetica", size=8.5)
        pdf.set_text_color(40, 50, 60)
        for item in items:
            pdf.set_xy(cx + 5, iy)
            pdf.multi_cell(col_w - 10, 4.8, f"* {_pdf_safe_text(item)}")
            iy = pdf.get_y() + 4.0

    # =========================================================================
    # PÁGINA 4: TESIS DE INVERSIÓN (4 Pilares Defensivos)
    # =========================================================================
    pdf.add_page()
    _draw_deck_header(
        pdf, 4, total_pages,
        "TESIS DE INVERSIÓN",
        "4 pilares estratégicos que aseguran la rentabilidad, resiliencia y fosa defensiva del capital."
    )

    inv_total_mach = float(base_result["investments"]["Importe"].sum()) if not base_result["investments"].empty else 0.0
    ebitda_pct_str = _percentage(base_result['annual_ebitda'] / base_result['annual_revenue'] if base_result['annual_revenue'] > 0 else 0.25)
    ebitda_val_str = _money(base_result['annual_ebitda'])

    pilares = [
        ("1. ESTRUCTURA DE COSTOS OPTIMIZADA", "Adquisición de insumos y recursos clave a costos preferenciales, garantizando margen bruto superior desde el inicio de operaciones."),
        ("2. CAPACIDAD INSTALADA MODULAR & ESCALABLE", f"Inversión de {_money(inv_total_mach)} en {len(inputs.investment_items)} activos fijos clave que soportan la demanda proyectada sin estrangulamientos."),
        ("3. MARGEN EBITDA DEL " + ebitda_pct_str + " & SALUD DE TESORERÍA", f"Estructura operativa ligera que genera {ebitda_val_str} de EBITDA en el Año 1 con días de cobro promedio de {inputs.collection_days} días."),
        ("4. DEMANDA RECURRENTE DIVERSIFICADA", f"Portafolio comercial con {len(inputs.product_lines)} líneas activas que atienden múltiples segmentos, reduciendo la dependencia individual."),
    ]

    for idx, (title, desc) in enumerate(pilares):
        cy = 34.0 + idx * 39.0
        pdf.set_draw_color(215, 222, 230)
        pdf.set_fill_color(248, 250, 253)
        pdf.rect(12, cy, 273, 34, style="DF")

        pdf.set_fill_color(11, 74, 135)
        pdf.rect(12, cy, 3.5, 34, style="F")

        pdf.set_xy(20, cy + 4)
        pdf.set_text_color(11, 74, 135)
        pdf.set_font("Helvetica", "B", 10.5)
        pdf.cell(255, 5, _pdf_safe_text(title))

        pdf.set_xy(20, cy + 11)
        pdf.set_text_color(60, 70, 80)
        pdf.set_font("Helvetica", size=8.8)
        pdf.multi_cell(255, 4.5, _pdf_safe_text(desc))

    # =========================================================================
    # PÁGINA 5: EL MODELO OPERATIVO DE TRANSFORMACIÓN
    # =========================================================================
    pdf.add_page()
    _draw_deck_header(
        pdf, 5, total_pages,
        "EL MODELO OPERATIVO DE TRANSFORMACIÓN",
        "Integración vertical continua desde el insumo base hasta la comercialización final."
    )

    steps = [
        ("1. INSUMOS", "Recepción y control de calidad de insumos y materias primas en origen."),
        ("2. PREPARACIÓN", "Acondicionamiento y procesamiento inicial de insumos."),
        ("3. TRANSFORMACIÓN", "Procesamiento central con homogenización de especificaciones."),
        ("4. CONTROL CALIDAD", "Inspección técnica y pruebas de homologación del producto."),
        ("5. EMPAQUE / ACABADO", "Empacado comercial y etiquetado con trazabilidad."),
        ("6. DESPACHO B2B", "Distribución y entrega comercial a clientes finales."),
    ]

    sw, sh = 41.0, 110.0
    for idx, (stitle, sdesc) in enumerate(steps):
        sx = 12.0 + idx * 45.5
        sy = 45.0

        pdf.set_draw_color(200, 210, 220)
        pdf.set_fill_color(245, 248, 252) if idx % 2 == 0 else pdf.set_fill_color(235, 244, 240)
        pdf.rect(sx, sy, sw, sh, style="DF")

        pdf.set_fill_color(0, 184, 148) if idx >= 4 else pdf.set_fill_color(11, 74, 135)
        pdf.rect(sx, sy, sw, 5.0, style="F")

        pdf.set_xy(sx + 2, sy + 8)
        pdf.set_text_color(11, 74, 135)
        pdf.set_font("Helvetica", "B", 8.2)
        pdf.multi_cell(sw - 4, 3.8, _pdf_safe_text(stitle))

        pdf.set_xy(sx + 2, sy + 28)
        pdf.set_text_color(60, 70, 80)
        pdf.set_font("Helvetica", size=7.8)
        pdf.multi_cell(sw - 4, 4.0, _pdf_safe_text(sdesc))

        if idx < 5:
            pdf.set_font("Helvetica", "B", 14)
            pdf.set_text_color(0, 184, 148)
            pdf.set_xy(sx + sw + 0.5, sy + 50)
            pdf.cell(4, 6, "->", align="C")

    # =========================================================================
    # PÁGINA 6: PORTAFOLIO DE PRODUCTOS (6 Tarjetas Visuales)
    # =========================================================================
    prod_df = base_result["annual_sales"].copy()
    prod_df = prod_df[prod_df["Linea"] != "Totales"].head(6)

    pdf.add_page()
    _draw_deck_header(
        pdf, 6, total_pages,
        "PORTAFOLIO DE PRODUCTOS",
        f"{min(6, len(prod_df))} líneas de producto diseñadas para equilibrar margen unitario y volumen."
    )

    pw, ph = 130.0, 48.0
    for idx, (_, row) in enumerate(prod_df.iterrows()):
        col = idx % 2
        r_idx = idx // 2
        px = 12.0 + col * (pw + 13.0)
        py = 34.0 + r_idx * (ph + 8.0)

        pdf.set_draw_color(210, 220, 230)
        pdf.set_fill_color(250, 252, 255)
        pdf.rect(px, py, pw, ph, style="DF")

        pdf.set_fill_color(11, 74, 135)
        pdf.rect(px, py, pw, 3.0, style="F")

        pdf.set_xy(px + 4, py + 5)
        pdf.set_text_color(11, 74, 135)
        pdf.set_font("Helvetica", "B", 10)
        pdf.cell(pw - 8, 5, _pdf_safe_text(str(row["Linea"])))

        pdf.set_xy(px + 4, py + 14)
        pdf.set_text_color(60, 70, 80)
        pdf.set_font("Helvetica", size=8.5)
        vol_a1 = float(row["Año 1"])
        pdf.cell(pw - 8, 4.5, f"Ventas proyectadas Año 1: {_money(vol_a1)}")

        pdf.set_xy(px + 4, py + 22)
        pdf.set_text_color(0, 184, 148)
        pdf.set_font("Helvetica", "B", 9)
        pdf.cell(pw - 8, 4.5, f"Unidad: {row.get('Unidad', 'unidad')}  |  Contribución Positiva al Mix")

        pdf.set_xy(px + 4, py + 32)
        pdf.set_text_color(100, 110, 120)
        pdf.set_font("Helvetica", "I", 7.8)
        pdf.cell(pw - 8, 4, "Especificación técnica homologada para clientes del sector.")

    # =========================================================================
    # PÁGINA 7: ORIGEN DE LOS INGRESOS Y MARGEN POR LÍNEA
    # =========================================================================
    pdf.add_page()
    _draw_deck_header(
        pdf, 7, total_pages,
        "ORIGEN DE LOS INGRESOS",
        "Mix comercial diversificado impulsado por líneas de alto valor agregado."
    )

    prod_names = prod_df["Linea"].tolist()
    prod_vals = [float(v) for v in prod_df["Año 1"].tolist()]
    _draw_bar_chart(pdf, 12, 34, 130, 155, "VENTAS AÑO 1 POR LÍNEA ($)", prod_names, prod_vals)

    pdf.set_xy(148, 34)
    pdf.set_font("Helvetica", "B", 10)
    pdf.set_text_color(11, 74, 135)
    pdf.cell(137, 5, "DESGLOSE Y MARGEN POR LÍNEA")

    pdf.set_xy(148, 42)
    pdf.set_font("Helvetica", "B", 8)
    pdf.set_fill_color(11, 74, 135)
    pdf.set_text_color(255, 255, 255)
    pdf.cell(65, 6, "Línea de Negocio", border=1, align="C", fill=True)
    pdf.cell(38, 6, "Ventas A1 ($)", border=1, align="C", fill=True)
    pdf.cell(34, 6, "% Participación", border=1, align="C", fill=True)
    pdf.ln()

    tot_rev = sum(prod_vals) or 1.0
    pdf.set_font("Helvetica", size=7.8)
    pdf.set_text_color(40, 50, 60)
    ty = 48
    for name, val in zip(prod_names, prod_vals):
        pdf.set_xy(148, ty)
        pdf.cell(65, 5.5, _pdf_safe_text(name[:24]), border=1)
        pdf.cell(38, 5.5, _money(val), border=1, align="R")
        pdf.cell(34, 5.5, _percentage(val / tot_rev), border=1, align="R")
        ty += 5.5

    # =========================================================================
    # PÁGINA 8: MERCADO OBJETIVO Y SEGMENTACIÓN B2B
    # =========================================================================
    pdf.add_page()
    _draw_deck_header(
        pdf, 8, total_pages,
        "MERCADO OBJETIVO B2B",
        f"{inputs.company_name} atiende segmentos clave con demanda recurrente y contratos de suministro."
    )

    mkt_sectors = [
        ("SECTOR PRINCIPAL", "Líneas de mayor volumen", "Empresas corporativas y mayoristas.", "Alta demanda por expansión de mercado."),
        ("SECTOR SECUNDARIO", "Líneas especializadas", "Productores e industrias regionales.", "Requerimiento continuo de abastecimiento."),
        ("TRANSFORMADORES", "Insumos e intermedios", "Industrias de procesamiento continuo.", "Sustitución directa de insumos tradicionales."),
        ("DISTRIBUIDORES", "Productos empacados terminados", "Redes de distribución y venta final.", "Rotación rápida en canales comerciales."),
    ]

    sec_w = 64.0
    for idx, (sname, sprod, sclient, sreq) in enumerate(mkt_sectors):
        sx = 12.0 + idx * 68.5
        sy = 34.0

        pdf.set_draw_color(200, 210, 220)
        pdf.set_fill_color(248, 250, 253)
        pdf.rect(sx, sy, sec_w, 155, style="DF")

        pdf.set_fill_color(11, 74, 135)
        pdf.rect(sx, sy, sec_w, 6.0, style="F")

        pdf.set_xy(sx + 3, sy + 1.2)
        pdf.set_text_color(255, 255, 255)
        pdf.set_font("Helvetica", "B", 8.5)
        pdf.cell(sec_w - 6, 4, _pdf_safe_text(sname))

        pdf.set_xy(sx + 3, sy + 12)
        pdf.set_text_color(0, 184, 148)
        pdf.set_font("Helvetica", "B", 8)
        pdf.cell(sec_w - 6, 4, "PRODUCTOS CLAVE:")
        pdf.set_xy(sx + 3, sy + 17)
        pdf.set_text_color(50, 60, 70)
        pdf.set_font("Helvetica", size=7.8)
        pdf.multi_cell(sec_w - 6, 4.0, _pdf_safe_text(sprod))

        pdf.set_xy(sx + 3, sy + 45)
        pdf.set_text_color(11, 74, 135)
        pdf.set_font("Helvetica", "B", 8)
        pdf.cell(sec_w - 6, 4, "CLIENTE TIPO:")
        pdf.set_xy(sx + 3, sy + 50)
        pdf.set_text_color(50, 60, 70)
        pdf.set_font("Helvetica", size=7.8)
        pdf.multi_cell(sec_w - 6, 4.0, _pdf_safe_text(sclient))

        pdf.set_xy(sx + 3, sy + 85)
        pdf.set_text_color(11, 74, 135)
        pdf.set_font("Helvetica", "B", 8)
        pdf.cell(sec_w - 6, 4, "DRIVERS DE DEMANDA:")
        pdf.set_xy(sx + 3, sy + 90)
        pdf.set_text_color(50, 60, 70)
        pdf.set_font("Helvetica", size=7.8)
        pdf.multi_cell(sec_w - 6, 4.0, _pdf_safe_text(sreq))

    # =========================================================================
    # PÁGINA 9: VENTAJA COMPETITIVA & FOSA DEFENSIVA
    # =========================================================================
    pdf.add_page()
    _draw_deck_header(
        pdf, 9, total_pages,
        "VENTAJA COMPETITIVA",
        "Liderazgo en estructura de costos y tiempos de respuesta frente a competidores tradicionales."
    )

    pdf.set_xy(12, 34)
    pdf.set_font("Helvetica", "B", 8.5)
    pdf.set_fill_color(11, 74, 135)
    pdf.set_text_color(255, 255, 255)
    pdf.cell(75, 7, "Criterio de Evaluación", border=1, align="C", fill=True)
    pdf.cell(66, 7, _pdf_safe_text(inputs.company_name[:20]), border=1, align="C", fill=True)
    pdf.cell(66, 7, "Oferta Tradicional / Informal", border=1, align="C", fill=True)
    pdf.cell(66, 7, "Insumos Importados", border=1, align="C", fill=True)
    pdf.ln()

    matrix_rows = [
        ("Costo unitario de producción", "Por validar", "Variable / Inestable", "Alto (Aranceles / Flete)"),
        ("Estabilidad de especificación", "Homologada y auditada", "Sin control de calidad", "Alta"),
        ("Tiempo de entrega regional", "Inmediato / Local", "Variable", "30 a 60 días de flete"),
        ("Trazabilidad y Sostenibilidad", "Por verificar", "Nula", "Alta huella de carbono"),
        ("Flexibilidad en lotes", "Alta adaptación B2B", "Baja", "Exige grandes volúmenes"),
    ]

    pdf.set_font("Helvetica", size=8)
    pdf.set_text_color(40, 50, 60)
    for crit, gjv, trad, imp in matrix_rows:
        pdf.set_x(12)
        pdf.cell(75, 8, _pdf_safe_text(crit), border=1)
        pdf.set_text_color(0, 140, 110)
        pdf.set_font("Helvetica", "B", 8)
        pdf.cell(66, 8, _pdf_safe_text(gjv), border=1, align="C")
        pdf.set_text_color(80, 90, 100)
        pdf.set_font("Helvetica", size=8)
        pdf.cell(66, 8, _pdf_safe_text(trad), border=1, align="C")
        pdf.cell(66, 8, _pdf_safe_text(imp), border=1, align="C")
        pdf.ln()

    # =========================================================================
    # PÁGINA 10: PLANTA E INFRAESTRUCTURA INDUSTRIAL
    # =========================================================================
    pdf.add_page()
    _draw_deck_header(
        pdf, 10, total_pages,
        "INFRAESTRUCTURA Y ACTIVOS CLAVE",
        f"{_money(inv_total_mach)} convierten capital de inversión en capacidad instalada de alto rendimiento."
    )

    inv_list = inputs.investment_items
    def investment_group(items):
        labels = [f"{item.name}: {_money(item.amount)}" for item in items[:4]]
        if len(items) > 4:
            labels[-1] = f"Otros {len(items)-3} activos: {_money(sum(i.amount for i in items[3:]))}"
        return labels or ["Sin activos registrados"], sum(i.amount for i in items)

    b1_items, sum_b1 = investment_group(inv_list[:3])
    b2_items, sum_b2 = investment_group(inv_list[3:6])
    b3_items, sum_b3 = investment_group(inv_list[6:])

    plant_blocks = [
        (f"1. ACTIVOS CORE ({_money(sum_b1)})", b1_items, (240, 248, 245)),
        (f"2. AUXILIARES ({_money(sum_b2)})", b2_items, (245, 248, 252)),
        (f"3. INFRAESTRUCTURA ({_money(sum_b3)})", b3_items, (248, 245, 252)),
    ]

    bx_w = 86.0
    for idx, (btitle, bitems, bfill) in enumerate(plant_blocks):
        bx = 12.0 + idx * 93.5
        by = 34.0

        pdf.set_draw_color(200, 210, 220)
        pdf.set_fill_color(*bfill)
        pdf.rect(bx, by, bx_w, 155, style="DF")

        pdf.set_fill_color(11, 74, 135)
        pdf.rect(bx, by, bx_w, 6.0, style="F")

        pdf.set_xy(bx + 3, by + 1.2)
        pdf.set_text_color(255, 255, 255)
        pdf.set_font("Helvetica", "B", 8.5)
        pdf.cell(bx_w - 6, 4, _pdf_safe_text(btitle))

        iy = by + 14
        pdf.set_font("Helvetica", size=8.5)
        pdf.set_text_color(40, 50, 60)
        for item in bitems:
            pdf.set_xy(bx + 4, iy)
            pdf.multi_cell(bx_w - 8, 4.5, f"* {_pdf_safe_text(item)}")
            iy = pdf.get_y() + 3.0

    # =========================================================================
    # PÁGINA 11: ECONOMÍA UNITARIA (Unit Economics)
    # =========================================================================
    pdf.add_page()
    _draw_deck_header(
        pdf, 11, total_pages,
        "ECONOMÍA UNITARIA (UNIT ECONOMICS)",
        "Rentabilidad sólida por unidad comercializada con un bajo punto de equilibrio volumétrico."
    )

    main_uom = inputs.product_lines[0].unit_of_measure if inputs.product_lines else "unidad"
    avg_price = (sum(p.unit_price for p in inputs.product_lines) / len(inputs.product_lines)) if inputs.product_lines else 1.85
    avg_vc = (sum(p.unit_variable_cost for p in inputs.product_lines) / len(inputs.product_lines)) if inputs.product_lines else 1.05
    avg_margin = avg_price - avg_vc
    margin_pct = (avg_margin / avg_price) if avg_price > 0 else 0.432

    ue_metrics = [
        (f"PRECIO PROMEDIO / {main_uom.upper()}", f"$ {avg_price:.2f} / {main_uom}", "Valor de venta promedio ponderado"),
        (f"COSTO VARIABLE / {main_uom.upper()}", f"$ {avg_vc:.2f} / {main_uom}", "Insumos directos + energía + mano de obra directa"),
        (f"MARGEN BRUTO / {main_uom.upper()}", f"$ {avg_margin:.2f} / {main_uom} ({_percentage(margin_pct)})", "Contribución directa a costos fijos y EBITDA"),
        ("PUNTO EQUILIBRIO MENSUAL", _money(base_result["break_even_sales_monthly"]), "Ventas mínimas requeridas para cubrir costos fijos"),
    ]

    uew, ueh = 130.0, 68.0
    for idx, (label, val, sub) in enumerate(ue_metrics):
        col = idx % 2
        row = idx // 2
        ux = 12.0 + col * (uew + 13.0)
        uy = 34.0 + row * (ueh + 10.0)

        pdf.set_draw_color(210, 220, 230)
        pdf.set_fill_color(248, 250, 253)
        pdf.rect(ux, uy, uew, ueh, style="DF")

        pdf.set_fill_color(0, 184, 148)
        pdf.rect(ux, uy, uew, 3.0, style="F")

        pdf.set_xy(ux + 5, uy + 8)
        pdf.set_text_color(11, 74, 135)
        pdf.set_font("Helvetica", "B", 10)
        pdf.cell(uew - 10, 5, _pdf_safe_text(label))

        pdf.set_xy(ux + 5, uy + 22)
        pdf.set_text_color(0, 184, 148)
        pdf.set_font("Helvetica", "B", 18)
        pdf.cell(uew - 10, 10, _pdf_safe_text(val))

        pdf.set_xy(ux + 5, uy + 46)
        pdf.set_text_color(90, 100, 110)
        pdf.set_font("Helvetica", size=8.5)
        pdf.multi_cell(uew - 10, 4.2, _pdf_safe_text(sub))

    # =========================================================================
    # PÁGINA 12: ESTRATEGIA GO-TO-MARKET & TRACCIÓN COMERCIAL
    # =========================================================================
    pdf.add_page()
    _draw_deck_header(
        pdf, 12, total_pages,
        "ESTRATEGIA GO-TO-MARKET",
        "Conversión de capacidad industrial en contratos B2B recurrentes a largo plazo."
    )

    funnel = [
        ("ETAPA 1: PROSPECCIÓN & VALIDACIÓN TÉCNICA", "Validar las características de la oferta y el precio con compradores potenciales."),
        ("ETAPA 2: CONTRATOS ANCLA DE SUMINISTRO", "Formalización de acuerdos marco anuales con volumen y precio preferencial para estabilizar caja."),
        ("ETAPA 3: RED DE DISTRIBUCIÓN REGIONAL", "Evaluar los canales de venta según su alcance, costo y plazo de cobro."),
    ]

    for idx, (ftitle, fdesc) in enumerate(funnel):
        fy = 34.0 + idx * 52.0
        pdf.set_draw_color(210, 220, 230)
        pdf.set_fill_color(245, 248, 252)
        pdf.rect(12, fy, 273, 44, style="DF")

        pdf.set_fill_color(11, 74, 135)
        pdf.rect(12, fy, 4.0, 44, style="F")

        pdf.set_xy(20, fy + 6)
        pdf.set_text_color(11, 74, 135)
        pdf.set_font("Helvetica", "B", 11)
        pdf.cell(250, 5, _pdf_safe_text(ftitle))

        pdf.set_xy(20, fy + 15)
        pdf.set_text_color(60, 70, 80)
        pdf.set_font("Helvetica", size=9)
        pdf.multi_cell(250, 5.0, _pdf_safe_text(fdesc))

    # =========================================================================
    # PÁGINA 13: TRAYECTORIA DE VENTAS (HORIZONTE CONFIGURADO)
    # =========================================================================
    pnl_base = base_result["annual_pnl"]
    base_revenue_series = [float(value) for value in pnl_base["Ventas"].tolist()]
    revenue_year_1 = base_revenue_series[0] if base_revenue_series else 0.0
    revenue_last_year = base_revenue_series[-1] if base_revenue_series else 0.0
    pdf.add_page()
    _draw_deck_header(
        pdf, 13, total_pages,
        f"TRAYECTORIA DE VENTAS ({inputs.years} AÑOS)",
        f"Crecimiento proyectado desde {_money(revenue_year_1)} en el Año 1 hasta {_money(revenue_last_year)} en el Año {inputs.years}."
    )

    year_labels = [f"Año {y}" for y in range(1, inputs.years + 1)]
    revenue_series = {
        name: [float(value) for value in result["annual_pnl"]["Ventas"].tolist()]
        for name, result in scenarios.items()
    }

    _draw_line_chart(pdf, 12, 34, 273, 155, "EVOLUCIÓN MULTI-ANUAL DE INGRESOS POR ESCENARIO ($)", year_labels, revenue_series)

    # =========================================================================
    # PÁGINA 14: PERFIL DE RENTABILIDAD Y EBITDA
    # =========================================================================
    base_ebitda_series = [float(value) for value in pnl_base["EBITDA"].tolist()]
    ebitda_margins = [
        (ebitda / revenue) if revenue > 0 else 0.0
        for ebitda, revenue in zip(base_ebitda_series, base_revenue_series)
    ]
    margin_min = min(ebitda_margins) if ebitda_margins else 0.0
    margin_max = max(ebitda_margins) if ebitda_margins else 0.0
    pdf.add_page()
    _draw_deck_header(
        pdf, 14, total_pages,
        "PERFIL DE RENTABILIDAD & EBITDA",
        f"Margen de EBITDA sobre ventas entre {_percentage(margin_min)} y {_percentage(margin_max)} en el horizonte proyectado."
    )

    ebitda_series = {
        name: [float(value) for value in result["annual_pnl"]["EBITDA"].tolist()]
        for name, result in scenarios.items()
    }

    _draw_line_chart(pdf, 12, 34, 273, 155, "TRAYECTORIA DE EBITDA ($) POR ESCENARIO", year_labels, ebitda_series)

    # =========================================================================
    # PÁGINA 15: ANÁLISIS DE SENSIBILIDAD & ESCENARIOS
    # =========================================================================
    pdf.add_page()
    _draw_deck_header(
        pdf, 15, total_pages,
        "ANÁLISIS DE SENSIBILIDAD Y ESCENARIOS",
        "El proyecto preserva flujo de caja positivo en todos los escenarios evaluados."
    )

    scen_cols = [
        ("ESCENARIO PESIMISTA (-10% PRECIO)", scenarios.get("Pesimista", {}), (253, 242, 242), (230, 180, 180)),
        ("ESCENARIO BASE (PROYECTADO)", scenarios.get("Base", base_result), (242, 250, 246), (170, 220, 195)),
        ("ESCENARIO OPTIMISTA (+10% PRECIO)", scenarios.get("Optimista", {}), (242, 246, 252), (180, 205, 230)),
    ]

    sc_w = 86.0
    for idx, (stitle, sdata, sfill, sborder) in enumerate(scen_cols):
        scx = 12.0 + idx * 93.5
        scy = 34.0

        pdf.set_draw_color(*sborder)
        pdf.set_fill_color(*sfill)
        pdf.rect(scx, scy, sc_w, 155, style="DF")

        pdf.set_fill_color(11, 74, 135)
        pdf.rect(scx, scy, sc_w, 6.0, style="F")

        pdf.set_xy(scx + 3, scy + 1.2)
        pdf.set_text_color(255, 255, 255)
        pdf.set_font("Helvetica", "B", 8.2)
        pdf.cell(sc_w - 6, 4, stitle)

        if sdata:
            s_rev = float(sdata.get("annual_revenue", 0.0))
            s_ebitda = float(sdata.get("annual_ebitda", 0.0))
            s_net = float(sdata.get("annual_net_income", 0.0))
            s_cash = float(sdata.get("ending_cash", 0.0))
            s_npv = float(sdata.get("npv", 0.0))
            s_irr = float(sdata.get("irr_annual", 0.0))

            metrics_s = [
                ("Ventas Año 1", _money(s_rev)),
                ("EBITDA Año 1", _money(s_ebitda)),
                ("Utilidad Neta A1", _money(s_net)),
                ("Caja Final Acumulada", _money(s_cash)),
                ("VAN del Proyecto", _money(s_npv)),
                ("TIR Anual Estimada", _percentage(s_irr)),
            ]

            sy_pos = scy + 14
            for mlbl, mval in metrics_s:
                pdf.set_xy(scx + 4, sy_pos)
                pdf.set_text_color(11, 74, 135)
                pdf.set_font("Helvetica", "B", 8)
                pdf.cell(sc_w - 8, 4, mlbl)

                pdf.set_xy(scx + 4, sy_pos + 4.5)
                pdf.set_text_color(0, 184, 148)
                pdf.set_font("Helvetica", "B", 10)
                pdf.cell(sc_w - 8, 5, mval)

                sy_pos += 22

    # =========================================================================
    # PÁGINA 16: ASIGNACIÓN DE CAPITAL (Uso de Fondos)
    # =========================================================================
    pdf.add_page()
    _draw_deck_header(
        pdf, 16, total_pages,
        "ASIGNACIÓN DE CAPITAL (USO DE FONDOS)",
        f"Despliegue de {_money(funding_need)} en activos fijos, capital de trabajo y puesta en marcha."
    )

    pdf.set_xy(12, 34)
    pdf.set_font("Helvetica", "B", 9)
    pdf.set_fill_color(11, 74, 135)
    pdf.set_text_color(255, 255, 255)
    pdf.cell(100, 7, "Categoría de Inversión", border=1, align="C", fill=True)
    pdf.cell(86, 7, "Monto ($)", border=1, align="C", fill=True)
    pdf.cell(87, 7, "% del Total", border=1, align="C", fill=True)
    pdf.ln()

    inv_total_mach = float(base_result["investments"]["Importe"].sum()) if not base_result["investments"].empty else 0.0
    working_cap = funding_need - inv_total_mach

    fund_rows = [
        ("Maquinaria e Infraestructura Industrial", inv_total_mach),
        ("Capital de Trabajo & Operaciones Iniciales", max(0.0, working_cap)),
        ("Total Necesidad de Financiación", funding_need),
    ]

    pdf.set_font("Helvetica", size=8.5)
    pdf.set_text_color(40, 50, 60)
    for cat, amt in fund_rows:
        pdf.set_x(12)
        pdf.cell(100, 8, _pdf_safe_text(cat), border=1)
        pdf.cell(86, 8, _money(amt), border=1, align="R")
        pdf.cell(87, 8, _percentage(amt / funding_need if funding_need > 0 else 0), border=1, align="R")
        pdf.ln()

    # =========================================================================
    # PÁGINA 17: ESTRUCTURA FINANCIERA Y CAPITAL
    # =========================================================================
    pdf.add_page()
    _draw_deck_header(
        pdf, 17, total_pages,
        "ESTRUCTURA FINANCIERA Y CAPITAL",
        f"Esquema de financiamiento con {_percentage(equity_ratio)} de aporte propio del promotor y {_percentage(max(0.0, 1.0 - equity_ratio))} de deuda."
    )

    cw, ch = 130.0, 155.0
    # Tarjeta Izquierda: Aporte Promotor
    pdf.set_draw_color(170, 220, 195)
    pdf.set_fill_color(242, 250, 246)
    pdf.rect(12, 34, cw, ch, style="DF")

    pdf.set_fill_color(0, 184, 148)
    pdf.rect(12, 34, cw, 6.0, style="F")

    pdf.set_xy(16, 35.2)
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("Helvetica", "B", 9)
    pdf.cell(cw - 8, 4, "APORTE PATRIMONIAL DEL PROMOTOR (EQUITY)")

    pdf.set_xy(18, 50)
    pdf.set_text_color(0, 184, 148)
    pdf.set_font("Helvetica", "B", 22)
    pdf.cell(cw - 12, 10, _money(equity_contrib))

    pdf.set_xy(18, 64)
    pdf.set_text_color(11, 74, 135)
    pdf.set_font("Helvetica", "B", 12)
    pdf.cell(cw - 12, 6, f"Participación: {_percentage(equity_ratio)}")

    pdf.set_xy(18, 76)
    pdf.set_text_color(60, 70, 80)
    pdf.set_font("Helvetica", size=9)
    pdf.multi_cell(cw - 12, 4.8, "Capital propio comprometido directamente para adquisición de activos fijos e infraestructura de planta.")

    # Tarjeta Derecha: Deuda Bancaria
    pdf.set_draw_color(180, 205, 230)
    pdf.set_fill_color(242, 246, 252)
    pdf.rect(155, 34, cw, ch, style="DF")

    pdf.set_fill_color(11, 74, 135)
    pdf.rect(155, 34, cw, 6.0, style="F")

    pdf.set_xy(159, 35.2)
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("Helvetica", "B", 9)
    pdf.cell(cw - 8, 4, "DEUDA BANCARIA DE LARGO PLAZO (LOAN)")

    pdf.set_xy(161, 50)
    pdf.set_text_color(11, 74, 135)
    pdf.set_font("Helvetica", "B", 22)
    pdf.cell(cw - 12, 10, _money(inputs.loan_amount))

    pdf.set_xy(161, 64)
    pdf.set_text_color(0, 184, 148)
    pdf.set_font("Helvetica", "B", 12)
    pdf.cell(cw - 12, 6, f"Tasa Interés: {_percentage(inputs.annual_interest_rate)}  |  Plazo: {inputs.loan_term_months} meses")

    pdf.set_xy(161, 76)
    pdf.set_text_color(60, 70, 80)
    pdf.set_font("Helvetica", size=9)
    pdf.multi_cell(cw - 12, 4.8, "Financiamiento bancario estructurado a largo plazo para cobertura de capital de trabajo y escalamiento.")

    # =========================================================================
    # PÁGINA 18: RETORNO DE INVERSIÓN (Página Oscura Grafito)
    # =========================================================================
    pdf.add_page()
    _draw_deck_header(
        pdf, 18, total_pages,
        "RETORNO DE INVERSIÓN Y CREACIÓN DE VALOR",
        (
            f"El proyecto genera {_money(base_result['npv'])} de VAN con una TIR de {_percentage(irr_val)} y "
            + (
                f"recuperación de capital en el Año {base_result['payback_year']}."
                if base_result.get("payback_year")
                else "recuperación de capital más allá del horizonte proyectado."
            )
        ),
        dark_mode=True
    )

    dark_kpis = [
        ("VALOR ACTUAL NETO (VAN)", _money(base_result["npv"]), f"Tasa Descuento: {_percentage(inputs.annual_discount_rate)}"),
        ("TASA INTERNA RETORNO (TIR)", _percentage(irr_val), "Retorno superior a la tasa mínima requerida"),
        ("PERIODO DE RECUPERACIÓN", payback_text, "Payback acelerado sobre el capital invertido"),
        ("PUNTO DE EQUILIBRIO ANUAL", _money(base_result["break_even_sales_annual"]), f"Equivalente a {_money(base_result['break_even_sales_monthly'])}/mes"),
    ]

    dkw, dkh = 130.0, 68.0
    for idx, (label, val, sub) in enumerate(dark_kpis):
        col = idx % 2
        row = idx // 2
        dx = 12.0 + col * (dkw + 13.0)
        dy = 34.0 + row * (dkh + 10.0)

        pdf.set_draw_color(50, 55, 60)
        pdf.set_fill_color(36, 38, 42)
        pdf.rect(dx, dy, dkw, dkh, style="DF")

        pdf.set_fill_color(0, 184, 148)
        pdf.rect(dx, dy, dkw, 3.0, style="F")

        pdf.set_xy(dx + 5, dy + 8)
        pdf.set_text_color(0, 184, 148)
        pdf.set_font("Helvetica", "B", 10)
        pdf.cell(dkw - 10, 5, label)

        pdf.set_xy(dx + 5, dy + 22)
        pdf.set_text_color(255, 255, 255)
        pdf.set_font("Helvetica", "B", 20)
        pdf.cell(dkw - 10, 10, val)

        pdf.set_xy(dx + 5, dy + 46)
        pdf.set_text_color(160, 170, 180)
        pdf.set_font("Helvetica", size=8.5)
        pdf.multi_cell(dkw - 10, 4.2, sub)

    # =========================================================================
    # PÁGINA 19: MATRIZ DE RIESGOS & MITIGACIÓN
    # =========================================================================
    pdf.add_page()
    _draw_deck_header(
        pdf, 19, total_pages,
        "MATRIZ DE RIESGOS Y MITIGACIÓN",
        "Mitigación proactiva de variables críticas operativas, comerciales y de liquidez."
    )

    pdf.set_xy(12, 34)
    pdf.set_font("Helvetica", "B", 8.5)
    pdf.set_fill_color(11, 74, 135)
    pdf.set_text_color(255, 255, 255)
    pdf.cell(65, 7, "Categoría de Riesgo", border=1, align="C", fill=True)
    pdf.cell(45, 7, "Nivel de Impacto", border=1, align="C", fill=True)
    pdf.cell(163, 7, "Estrategia de Mitigación / Cobertura", border=1, align="C", fill=True)
    pdf.ln()

    risk_rows = [
        ("Suministro de Materia Prima", "Medio", "Acuerdos directos con proveedores clave y almacenamiento de stock de seguridad de inventario."),
        ("Volatilidad de Precio en Mercado", "Bajo", "Esquema de precios basado en valor percibido y margen de contribución objetivo."),
        ("Ejecución y Mantenimiento de Planta", "Medio", "Programa de mantenimiento preventivo y margen de seguridad en capacidad instalada."),
        ("Riesgo de Cartera y Cobro", "Bajo", "Política de crédito a 30 días con evaluación de solvencia y clientes B2B ancla."),
    ]

    pdf.set_font("Helvetica", size=8)
    pdf.set_text_color(40, 50, 60)
    for rcat, rimp, rmit in risk_rows:
        pdf.set_x(12)
        pdf.cell(65, 8, _pdf_safe_text(rcat), border=1)
        pdf.set_text_color(180, 40, 40) if rimp == "Medio" else pdf.set_text_color(0, 140, 110)
        pdf.set_font("Helvetica", "B", 8)
        pdf.cell(45, 8, _pdf_safe_text(rimp), border=1, align="C")
        pdf.set_text_color(40, 50, 60)
        pdf.set_font("Helvetica", size=8)
        pdf.cell(163, 8, _pdf_safe_text(rmit), border=1)
        pdf.ln()

    # =========================================================================
    # PÁGINA 20: ROADMAP 2026–2030 & CIERRE DE INVERSIÓN
    # =========================================================================
    pdf.add_page()
    _draw_deck_header(
        pdf, 20, total_pages,
        "ETAPAS PROPUESTAS Y CIERRE DE INVERSIÓN",
        "Cronograma de ejecución listo para inicio de operaciones y apertura de capital."
    )

    roadmap_steps = [
        ("Etapa 1", "Cierre de Financiación", "Firma de acuerdos patrimoniales y desembolso del crédito bancario."),
        ("Etapa 2", "Adquisición e Instalación", "Verificar los recursos necesarios y realizar pruebas antes del inicio de operaciones."),
        ("Etapa 3", "Inicio de Operaciones", "Puesta en marcha de planta y entrega de primeros pedidos B2B."),
        ("Etapa 4", "Punto de Equilibrio", "Consolidación de ventas mensuales por sobre el umbral de equilibrio."),
        ("Etapa 5", "Escalamiento & Retorno", "Expansión de cuota de mercado regional y distribución de dividendos."),
    ]

    rx, ry = 12.0, 34.0
    rw = 273.0
    for rperiod, rname, rdesc in roadmap_steps:
        pdf.set_draw_color(210, 220, 230)
        pdf.set_fill_color(248, 250, 253)
        pdf.rect(rx, ry, rw, 16.0, style="DF")

        pdf.set_fill_color(0, 184, 148)
        pdf.rect(rx, ry, 35.0, 16.0, style="F")

        pdf.set_xy(rx + 2, ry + 5)
        pdf.set_text_color(255, 255, 255)
        pdf.set_font("Helvetica", "B", 8.5)
        pdf.cell(31, 5, _pdf_safe_text(rperiod), align="C")

        pdf.set_xy(rx + 40, ry + 2.5)
        pdf.set_text_color(11, 74, 135)
        pdf.set_font("Helvetica", "B", 9.5)
        pdf.cell(225, 4.5, _pdf_safe_text(rname))

        pdf.set_xy(rx + 40, ry + 7.8)
        pdf.set_text_color(60, 70, 80)
        pdf.set_font("Helvetica", size=8.2)
        pdf.cell(225, 4.5, _pdf_safe_text(rdesc))

        ry += 19.0

    # Tarjeta final de llamado a la acción
    pdf.set_draw_color(0, 184, 148)
    pdf.set_fill_color(242, 250, 246)
    pdf.rect(12, 135, 273, 40, style="DF")

    pdf.set_xy(18, 142)
    pdf.set_text_color(11, 74, 135)
    pdf.set_font("Helvetica", "B", 12)
    pdf.cell(260, 6, "CONFIRMACIÓN DE PARTICIPACIÓN & CONTACTO DE INVERSIÓN")

    pdf.set_xy(18, 150)
    pdf.set_text_color(50, 60, 70)
    pdf.set_font("Helvetica", size=9)
    pdf.cell(260, 5, f"Empresa: {inputs.company_name}  |  Base de Operaciones: {geographic_scope}")

    pdf.set_xy(18, 158)
    pdf.set_font("Helvetica", "I", 8.5)
    pdf.set_text_color(90, 100, 110)
    pdf.cell(260, 5, "Para coordinar presentaciones a comités de inversión o auditoría técnica, contactar al equipo directivo.")

    return bytes(pdf.output())


def create_pdf_report_impl(
    inputs: BusinessInputs,
    base_result: Dict[str, object],
    scenarios: Dict[str, Dict[str, object]],
    narrative_sections: Dict[str, str],
    writing_feedback: list[str],
) -> bytes:
    """Genera un informe PDF completo y contable del plan de negocios (Anexo Financiero)."""
    pdf = BusinessPlanPDF(format="A4")
    pdf.set_top_margin(22)
    pdf.set_auto_page_break(auto=True, margin=14)
    pdf.set_title(f"Plan de Negocios - {inputs.company_name}")
    pdf.add_page()

    pdf.set_y(22.0)
    pdf.set_font("Helvetica", "B", 18)
    pdf.set_text_color(15, 23, 42)
    pdf.multi_cell(0, 7.5, _pdf_safe_text(inputs.company_name), align="C")
    pdf.ln(1)
    pdf.set_font("Helvetica", "B", 13)
    pdf.set_text_color(31, 78, 120)
    pdf.cell(0, 7, "ANEXO TÉCNICO-FINANCIERO & AUDITORÍA", align="C", new_x="LMARGIN", new_y="NEXT")
    pdf.set_text_color(0, 0, 0)
    pdf.set_font("Helvetica", size=9.5)
    pdf.multi_cell(0, 5, _pdf_safe_text("Documento de soporte auditado con desglose contable completo. Incluye estados financieros multi-anuales, P&L, liquidación de IVA, balance de situación, nómina y amortización de inversiones."))
    pdf.ln(3)

    ordered_sections = [
        "Resumen Ejecutivo",
        "Descripción de la Empresa y Equipo Operativo",
        "Análisis de Mercado y Competencia",
        "Productos o Servicios",
        "Estrategia de Marketing y Ventas",
        "Plan de Operaciones y Logística",
        "Proyecciones Financieras",
    ]
    for index, title in enumerate(ordered_sections, start=1):
        _section_title(pdf, f"{index}. {title}")
        _body_text(pdf, narrative_sections.get(title, ""))

    pdf.add_page()
    _section_title(pdf, "8. Dashboard financiero")
    year_labels = [f"A{year}" for year in range(1, inputs.years + 1)]
    revenue_series = {
        name: [float(value) for value in result["annual_pnl"]["Ventas"].tolist()]
        for name, result in scenarios.items()
    }
    cash_series = {
        name: [
            float(value)
            for value in result["annual_cash_flow"]["Cash-Flow acumulado"].tolist()
        ]
        for name, result in scenarios.items()
    }
    prod_sales = base_result["annual_sales"].copy()
    prod_sales = prod_sales[prod_sales["Linea"] != "Totales"]
    prod_names = prod_sales["Linea"].tolist()
    prod_vals = [float(v) for v in prod_sales["Año 1"].tolist()]

    chart_w = pdf.w - pdf.l_margin - pdf.r_margin
    _draw_line_chart(
        pdf,
        pdf.l_margin,
        34,
        chart_w,
        68,
        "1. Evolución de ventas por escenario",
        year_labels,
        revenue_series,
    )
    _draw_line_chart(
        pdf,
        pdf.l_margin,
        108,
        chart_w,
        68,
        "2. Caja acumulada por escenario",
        year_labels,
        cash_series,
    )
    _draw_bar_chart(
        pdf,
        pdf.l_margin,
        182,
        chart_w,
        68,
        "3. Ventas del Año 1 por línea de negocio",
        prod_names,
        prod_vals,
    )

    scenario_summary = pd.DataFrame(
        [
            {
                "Escenario": name,
                "Ventas A1": result["annual_revenue"],
                "EBITDA A1": result["annual_ebitda"],
                "Utilidad A1": result["annual_net_income"],
                "VAN": result["npv"],
                "TIR": result["irr_annual"],
            }
            for name, result in scenarios.items()
        ]
    )

    _render_compact_table(pdf, scenario_summary, "9. Comparación de escenarios")
    _render_compact_table(pdf, base_result["annual_sales"], "10. Ventas anuales por línea")
    _render_compact_table(pdf, _transpose_year_table(base_result["annual_pnl"], "Año"), "11. Cuenta de resultados")
    _render_compact_table(pdf, _transpose_year_table(base_result["annual_payroll"], "Año"), "12. Costo patronal y cargas sociales")
    _render_compact_table(pdf, _transpose_year_table(base_result["annual_vat"], "Año"), "13. Liquidación de IVA")
    _render_compact_table(pdf, _transpose_year_table(base_result["annual_cash_flow"], "Año"), "14. Tesorería y cash-flow")
    _render_compact_table(pdf, _transpose_year_table(base_result["balance_sheet"], "Año"), "15. Balance de situación")
    _render_compact_table(pdf, base_result["investments"], "16. Inversiones en inmovilizado")
    _render_compact_table(pdf, base_result["funding_needs"], "17. Necesidades de financiación")

    _section_title(pdf, "18. Conclusión ejecutiva")
    _body_text(pdf, _executive_conclusion(inputs, base_result))

    _section_title(pdf, "19. Validación automática")
    _bullet_list(pdf, writing_feedback or ["Sin observaciones automáticas de coherencia."])

    return bytes(pdf.output())


def create_financial_annex_report(
    inputs: BusinessInputs,
    base_result: Dict[str, object],
    scenarios: Dict[str, Dict[str, object]],
    narrative_sections: Dict[str, str],
    writing_feedback: list[str],
) -> bytes:
    """Genera el Anexo Técnico-Financiero Auditor (PDF A4 Vertical de 20-40 Páginas)."""
    return create_pdf_report_impl(inputs, base_result, scenarios, narrative_sections, writing_feedback)


def create_montecarlo_onepager_report(
    inputs: BusinessInputs,
    base_result: Dict[str, object],
    mc_result: object,
    onepager_config: Dict[str, object] | None = None,
    ai_interpretation: Dict[str, object] | None = None,
) -> bytes:
    """Genera el Informe Institucional Completo de Montecarlo con Interpretación Ejecutiva por IA y distribución del VAN."""
    company_name = getattr(inputs, "company_name", "Empresa del proyecto")
    mc_metrics_payload = {
        "success_probability": getattr(mc_result, "success_probability", 0.0),
        "p50_npv": getattr(mc_result, "p50_npv", 0.0),
        "p10_npv": getattr(mc_result, "p10_npv", 0.0),
        "p90_npv": getattr(mc_result, "p90_npv", 0.0),
        "var_95_npv": getattr(mc_result, "var_95_npv", 0.0),
        "p10_irr": getattr(mc_result, "p10_irr", 0.0),
        "p50_irr": getattr(mc_result, "p50_irr", 0.0),
        "p90_irr": getattr(mc_result, "p90_irr", 0.0),
        "mean_npv": getattr(mc_result, "mean_npv", 0.0),
        "iterations": getattr(mc_result, "iterations", 5000),
    }
    if ai_interpretation:
        ai_interp = dict(ai_interpretation)
    else:
        # Generar un PDF no debe consultar proveedores: si no se recibe la interpretación, se usa la
        # determinista. Antes esta línea hacía una llamada de red en cada clic de la aplicación.
        ai_interp = ai_auditor.generate_monte_carlo_interpretation(
            mc_metrics_payload, company_name=company_name, solo_local=True
        )
    return create_montecarlo_interpretation_pdf(inputs, base_result, mc_result, ai_interp, onepager_config)



create_pdf_report = create_financial_annex_report


def _ajustar_una_linea(
    pdf: FPDF,
    texto: str,
    ancho_util: float,
    tamano_max: float = 14.0,
    tamano_min: float = 10.0,
    estilo: str = "B",
) -> str:
    """Devuelve `texto` en una sola línea que quepa en `ancho_util`.

    Conserva `tamano_max` cuando cabe —de modo que los casos habituales no cambian de tamaño—,
    reduce de medio punto en medio punto hasta `tamano_min` y, como último recurso, recorta con
    puntos suspensivos. El encabezado reserva 145 mm a la izquierda del recuadro del logo.
    """
    tamano = tamano_max
    pdf.set_font("Helvetica", estilo, tamano)
    while tamano > tamano_min and pdf.get_string_width(texto) > ancho_util:
        tamano -= 0.5
        pdf.set_font("Helvetica", estilo, tamano)
    if pdf.get_string_width(texto) <= ancho_util:
        return texto
    recortado = texto
    while recortado and pdf.get_string_width(recortado + "...") > ancho_util:
        recortado = recortado[:-1]
    return recortado.rstrip() + "..."


def _titulo_auditoria_ajustado(pdf: FPDF, titulo: str, ancho_util: float) -> str:
    """Ajusta el título del encabezado para que no invada el recuadro del logo."""
    return _ajustar_una_linea(pdf, titulo, ancho_util, tamano_max=14.0, tamano_min=10.0, estilo="B")


def _motor_declarado(audit_result: dict, assistant_name: str | None = None) -> str:
    """Nombre del modelo que **realmente** produjo el análisis.

    `assistant_name` refleja lo elegido en el selector, que puede ser "Auto (mejor disponible)".
    El modelo efectivo lo decide la cadena de respaldo y queda en `metadata`, así que ese dato
    tiene prioridad para que el informe impreso no atribuya el texto a un modelo que no lo generó.
    """
    metadatos = (audit_result or {}).get("metadata") or {}
    real = metadatos.get("model_label") or metadatos.get("model")
    if real:
        etiqueta = str(real)
        proveedor = str(metadatos.get("provider") or "").strip()
        # Las etiquetas del catálogo ya citan el proveedor ("GPT-OSS 120B — Groq"): no se repite.
        if proveedor and proveedor.lower() not in etiqueta.lower():
            return f"{etiqueta} ({proveedor})"
        return etiqueta
    return str(assistant_name or "modelo configurado")


def build_ai_audit_pdf(company_name: str, audit_result: dict, assistant_name: str = "") -> bytes:
    """Genera un PDF listo para imprimir con la Auditoría AI del Plan de Negocios."""
    clean_comp = _pdf_safe_text(company_name or "Empresa")

    class AuditPDF(BusinessPlanPDF):
        def footer(self):
            _draw_pdf_footer(self, f"Auditoría AI - {clean_comp}", self.page_no(), 1)

    pdf = AuditPDF(format="letter")
    pdf.set_top_margin(22)
    pdf.set_auto_page_break(auto=True, margin=18)
    pdf.add_page()
    
    pdf.set_fill_color(15, 23, 42)
    pdf.rect(0, 0, 216, 28, "F")
    
    pdf.set_xy(10, 6)
    pdf.set_font("Helvetica", "B", 14)
    pdf.set_text_color(255, 255, 255)
    titulo = _titulo_auditoria_ajustado(pdf, _pdf_safe_text(f"INFORME DE AUDITORIA AI - {clean_comp.upper()}"), 145.0)
    pdf.cell(145, 7, titulo, align="L", new_x="LMARGIN", new_y="NEXT")
    
    pdf.set_font("Helvetica", "", 9.0)
    pdf.set_text_color(203, 213, 225)
    import datetime
    today_str = datetime.date.today().strftime("%Y-%m-%d")
    subtitulo = f"Motor AI: {_motor_declarado(audit_result, assistant_name)}  |  Fecha: {today_str}  |  Evaluación Global del Plan"
    # Sin este saneado, la etiqueta del catálogo ("GPT-OSS 120B — Groq") rompe el PDF: las fuentes
    # base no tienen el guion largo y fpdf2 aborta con FPDFUnicodeEncodingException.
    subtitulo = _pdf_safe_text(subtitulo)
    subtitulo = _ajustar_una_linea(pdf, subtitulo, 145.0, tamano_max=9.0, tamano_min=7.0, estilo="")
    pdf.cell(145, 5, subtitulo, align="L", new_x="LMARGIN", new_y="NEXT")
    
    _draw_pdf_logo_framed(pdf, x=160.0, y=4.0, w=44.0, h=16.0)
    
    pdf.ln(12)
    
    fortalezas = audit_result.get("fortalezas", [])
    riesgos = audit_result.get("riesgos", [])
    recoms = audit_result.get("recomendaciones", [])
    
    if fortalezas:
        pdf.set_fill_color(16, 185, 129)
        pdf.set_font("Helvetica", "B", 11)
        pdf.set_text_color(255, 255, 255)
        pdf.cell(0, 7, "  FORTALEZAS DETECTADAS EN EL MODELO", fill=True, new_x="LMARGIN", new_y="NEXT")
        pdf.ln(2)
        pdf.set_font("Helvetica", "", 9.5)
        pdf.set_text_color(30, 41, 59)
        for f in fortalezas:
            safe_f = _pdf_safe_text(f)
            pdf.multi_cell(0, 5.5, f"* {safe_f}")
            pdf.ln(1)
        pdf.ln(3)
        
    if riesgos:
        pdf.set_fill_color(239, 68, 68)
        pdf.set_font("Helvetica", "B", 11)
        pdf.set_text_color(255, 255, 255)
        pdf.cell(0, 7, "  RIESGOS DE OPERACION Y SENSIBILIDAD", fill=True, new_x="LMARGIN", new_y="NEXT")
        pdf.ln(2)
        pdf.set_font("Helvetica", "", 9.5)
        pdf.set_text_color(30, 41, 59)
        for r in riesgos:
            safe_r = _pdf_safe_text(r)
            pdf.multi_cell(0, 5.5, f"* {safe_r}")
            pdf.ln(1)
        pdf.ln(3)
        
    if recoms:
        pdf.set_fill_color(139, 92, 246)
        pdf.set_font("Helvetica", "B", 11)
        pdf.set_text_color(255, 255, 255)
        pdf.cell(0, 7, "  RECOMENDACIONES DE CRECIMIENTO Y MITIGACION", fill=True, new_x="LMARGIN", new_y="NEXT")
        pdf.ln(2)
        pdf.set_font("Helvetica", "", 9.5)
        pdf.set_text_color(30, 41, 59)
        for rec in recoms:
            safe_rec = _pdf_safe_text(rec)
            pdf.multi_cell(0, 5.5, f"* {safe_rec}")
            pdf.ln(1)
        pdf.ln(3)

    opinion = audit_result.get("opinion_consultor", "").strip()
    if opinion:
        pdf.set_fill_color(30, 58, 138)
        pdf.set_font("Helvetica", "B", 11)
        pdf.set_text_color(255, 255, 255)
        pdf.cell(0, 7, "  DICTAMEN Y OPINION DEL CONSULTOR SENIOR", fill=True, new_x="LMARGIN", new_y="NEXT")
        pdf.ln(3)
        pdf.set_font("Helvetica", "", 9.5)
        pdf.set_text_color(30, 41, 59)
        safe_op = _pdf_safe_text(opinion)
        pdf.multi_cell(0, 5.5, safe_op)
        pdf.ln(2)
            
    return bytes(pdf.output())


def _render_gauss_histogram_image(mc_result: object) -> str | None:
    """Genera una imagen PNG temporal del histograma de distribución del VAN para el reporte PDF."""
    try:
        import os
        import uuid
        import tempfile
        import numpy as np
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        import matplotlib.ticker as ticker

        npv_arr = getattr(mc_result, "npv_array", None)
        if npv_arr is None or (hasattr(npv_arr, "__len__") and len(npv_arr) == 0):
            p10_val = float(getattr(mc_result, "p10_npv", 10000.0))
            p50_val = float(getattr(mc_result, "p50_npv", 140000.0))
            p90_val = float(getattr(mc_result, "p90_npv", 270000.0))
            std_est = max((p90_val - p10_val) / 2.56, 1000.0)
            npv_arr = np.random.normal(p50_val, std_est, 5000)
        else:
            npv_arr = np.asarray(npv_arr)

        fig, ax = plt.subplots(figsize=(9, 3.8), dpi=150)
        fig.patch.set_facecolor('#0f172a')
        ax.set_facecolor('#0f172a')

        # Split gain/loss
        loss_data = npv_arr[npv_arr < 0]
        gain_data = npv_arr[npv_arr >= 0]

        n_bins = 45
        if len(loss_data) > 0:
            ax.hist(loss_data, bins=n_bins, color='#ef4444', alpha=0.85, label='Zona de Pérdida (VAN < $0)')
        if len(gain_data) > 0:
            ax.hist(gain_data, bins=n_bins, color='#10b981', alpha=0.85, label='Zona de Ganancia (VAN ≥ $0)')

        # Lines P10, P50, P90
        p10 = float(getattr(mc_result, "p10_npv", np.percentile(npv_arr, 10)))
        p50 = float(getattr(mc_result, "p50_npv", np.percentile(npv_arr, 50)))
        p90 = float(getattr(mc_result, "p90_npv", np.percentile(npv_arr, 90)))

        ax.axvline(0, color='#f43f5e', linestyle='-', linewidth=1.8)
        ax.axvline(p10, color='#eab308', linestyle='--', linewidth=1.6, label=f'P10 (Pesimista): ${p10:,.0f}')
        ax.axvline(p50, color='#38bdf8', linestyle='-', linewidth=2.2, label=f'P50 (Mediana): ${p50:,.0f}')
        ax.axvline(p90, color='#34d399', linestyle='--', linewidth=1.6, label=f'P90 (Optimista): ${p90:,.0f}')

        ax.set_title(f"Distribución Estocástica del VAN ({getattr(mc_result, 'iterations', 5000):,} Iteraciones Montecarlo)", color='#f8fafc', fontsize=10.5, fontweight='bold', pad=8)
        ax.set_xlabel("Valor Actual Neto (VAN en USD)", color='#94a3b8', fontsize=8.5)
        ax.set_ylabel("Frecuencia (Iteraciones)", color='#94a3b8', fontsize=8.5)
        ax.tick_params(colors='#94a3b8', labelsize=8)
        ax.xaxis.set_major_formatter(ticker.StrMethodFormatter('${x:,.0f}'))
        ax.grid(True, color='#1e293b', linestyle=':', alpha=0.6)
        ax.legend(facecolor='#1e293b', edgecolor='#334155', labelcolor='#f8fafc', fontsize=7.5, loc='upper right')

        plt.tight_layout()

        temp_dir = tempfile.gettempdir()
        file_path = os.path.join(temp_dir, f"mc_gauss_chart_{uuid.uuid4().hex[:8]}.png")
        plt.savefig(file_path, format="png", facecolor=fig.get_facecolor(), edgecolor='none', bbox_inches='tight')
        plt.close(fig)
        return file_path
    except Exception as e:
        print(f"Error rendering Gauss image: {e}")
        return None


def create_montecarlo_interpretation_pdf(
    inputs: BusinessInputs,
    base_result: Dict[str, object],
    mc_result: object,
    ai_interp: Dict[str, str],
    onepager_config: Dict[str, object] | None = None,
) -> bytes:
    """Genera el Informe Institucional de Interpretación Ejecutiva de Montecarlo en PDF."""
    import os
    if mc_result is None or not hasattr(mc_result, "p50_npv"):
        import gjv_finance as finance
        mc_result = finance.run_monte_carlo_simulation(inputs)

    company_name = getattr(inputs, "company_name", "Empresa del proyecto")
    clean_comp = _pdf_safe_text(company_name or "Empresa")

    class MonteCarloInterpPDF(BusinessPlanPDF):
        def header(self):
            self.set_fill_color(15, 23, 42)
            self.rect(0, 0, 216, 23, "F")

            self.set_xy(10, 4)
            self.set_font("Helvetica", "B", 11)
            self.set_text_color(255, 255, 255)
            self.cell(145, 5, "INFORME DE INTERPRETACIÓN EJECUTIVA DE MONTECARLO", align="L", new_x="LMARGIN", new_y="NEXT")

            self.set_font("Helvetica", "B", 8)
            self.set_text_color(56, 189, 248)
            from datetime import date
            today_str = date.today().strftime("%d/%m/%Y")
            self.cell(145, 4, f"{clean_comp.upper()}  |  FECHA: {today_str}", align="L", new_x="LMARGIN", new_y="NEXT")

            _draw_pdf_logo_framed(self, x=162.0, y=3.0, w=44.0, h=17.0)
            self.set_y(27.0)

        def footer(self):
            _draw_pdf_footer(self, f"Análisis Montecarlo - {_clean_excerpt(clean_comp, 30)}", self.page_no(), 1)

    pdf = MonteCarloInterpPDF(format="letter")
    pdf.set_auto_page_break(auto=True, margin=16)
    pdf.add_page()

    page_w = 196.0  # content width (216 - 20)

    # 2. INYECCIÓN VISUAL DEL HISTOGRAMA DE DISTRIBUCIÓN DEL VAN (CENTRADA)
    pdf.set_y(26.0)
    gauss_img_path = _render_gauss_histogram_image(mc_result)
    if gauss_img_path and os.path.exists(gauss_img_path):
        try:
            img_w = 180.0
            img_x = (216.0 - img_w) / 2.0
            start_y = pdf.get_y()
            pdf.image(gauss_img_path, x=img_x, y=start_y, w=img_w, h=62.0)
            pdf.set_y(start_y + 64.0)
            try:
                os.remove(gauss_img_path)
            except Exception:
                pass
        except Exception as err:
            print(f"Error embedding Gauss image in PDF: {err}")
            pdf.ln(4)
    else:
        print(f"Gauss image path missing or invalid: {gauss_img_path}")
        pdf.ln(4)

    # 3. TABLA CUADRADA DE PERCENTILES (CIFRAS DERECHA)
    pdf.set_fill_color(30, 41, 59)
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("Helvetica", "B", 9)
    pdf.cell(page_w, 6, "  TABLA CUANTITATIVA DE PERCENTILES Y ESTADÍSTICA DE RIESGO", fill=True, new_x="LMARGIN", new_y="NEXT")

    col_w = [86.0, 55.0, 55.0]
    pdf.set_fill_color(226, 232, 240)
    pdf.set_text_color(15, 23, 42)
    pdf.set_font("Helvetica", "B", 8)
    pdf.cell(col_w[0], 5.5, " Escenario / Percentil", border=1, fill=True)
    pdf.cell(col_w[1], 5.5, "Valor Actual Neto (VAN $) ", border=1, align="R", fill=True)
    pdf.cell(col_w[2], 5.5, "TIR (%) ", border=1, align="R", fill=True)
    pdf.ln()

    npv_arr = getattr(mc_result, 'npv_array', [0])
    irr_arr = np.asarray(getattr(mc_result, 'irr_array', []), dtype=float)
    valid_irr = irr_arr[np.isfinite(irr_arr)]

    def irr_label(percentile=None):
        if not valid_irr.size:
            return "No calculable"
        value = np.mean(valid_irr) if percentile is None else np.percentile(valid_irr, percentile)
        return f"{value:.2%}"


    p10_n = getattr(mc_result, 'p10_npv', 0.0)
    p50_n = getattr(mc_result, 'p50_npv', 0.0)
    p90_n = getattr(mc_result, 'p90_npv', 0.0)
    var_95_n = getattr(mc_result, 'var_95_npv', 0.0)

    rows = [
        ("P10 (Escenario pesimista)", f"${p10_n:,.2f}", irr_label(10)),
        ("P25 (Cuartil Inferior)", f"${float(np.percentile(npv_arr, 25)):,.2f}", irr_label(25)),
        ("P50 (Mediana)", f"${p50_n:,.2f}", irr_label(50)),
        ("P75 (Cuartil Superior)", f"${float(np.percentile(npv_arr, 75)):,.2f}", irr_label(75)),
        ("P90 (Escenario Optimista - Top 10%)", f"${p90_n:,.2f}", irr_label(90)),
        ("Media (valor esperado)", f"${getattr(mc_result, 'mean_npv', 0.0):,.2f}", irr_label()),
        ("VaR 95% (percentil 5 del VAN)", f"${var_95_n:,.2f}", irr_label(5)),
    ]

    pdf.set_font("Helvetica", "", 7.5)
    for idx, (p_label, p_van, p_tir) in enumerate(rows):
        bg = (248, 250, 252) if idx % 2 == 0 else (255, 255, 255)
        pdf.set_fill_color(*bg)
        pdf.set_text_color(30, 41, 59)
        pdf.cell(col_w[0], 5, f" {p_label}", border=1, fill=True)
        pdf.cell(col_w[1], 5, f"{p_van} ", border=1, align="R", fill=True)
        pdf.cell(col_w[2], 5, f"{p_tir} ", border=1, align="R", fill=True)
        pdf.ln()

    pdf.ln(5)

    pdf.set_x(pdf.l_margin)
    positive = int(np.count_nonzero(np.asarray(npv_arr) > 0))
    pdf.multi_cell(page_w, 4, (
        f"VAN positivo en {positive} de {len(npv_arr)} simulaciones ({positive / max(1, len(npv_arr)):.2%}). "
        f"TIR calculable en {valid_irr.size} de {irr_arr.size} simulaciones. "
        "Los percentiles de VAN y TIR se calculan por separado."
    ))
    pdf.set_x(pdf.l_margin)
    # 4. INTERPRETACIÓN NARRATIVA IA (FLUJO Y PAGINACIÓN INTELIGENTE EN 3 SECCIONES)
    risk, scenarios, verdict = ai_auditor.montecarlo_sections(ai_interp)
    sections = [
        ("1. INDICADORES CLAVE DE RIESGO", risk, (2, 132, 199)),
        ("2. DISTRIBUCIÓN DEL VAN Y ESCENARIOS", scenarios, (16, 185, 129)),
        ("3. VEREDICTO PARA INVERSIONISTAS Y COMITÉ DE RIESGO", verdict, (15, 23, 42)),
    ]

    for title, text_content, color_tuple in sections:
        if not text_content:
            continue

        clean_text = _pdf_safe_text(text_content)

        # Smart Page Break Calculation: Ensure header + text start don't get cut orphan at bottom
        if pdf.get_y() > 220.0:
            pdf.add_page()

        pdf.set_fill_color(*color_tuple)
        pdf.set_font("Helvetica", "B", 9.5)
        pdf.set_text_color(255, 255, 255)
        pdf.cell(page_w, 6.5, f"  {title}", fill=True, new_x="LMARGIN", new_y="NEXT")
        pdf.ln(2)

        pdf.set_font("Helvetica", "", 9.0)
        pdf.set_text_color(30, 41, 59)
        pdf.multi_cell(page_w, 5.0, clean_text)
        pdf.ln(4)

    return bytes(pdf.output())







# =========================================================================
# EEFF EN EL FORMATO DE LA SCVS — DOS DOCUMENTOS (BALANCE Y RESULTADO)
# =========================================================================
# Medidas tomadas de la especificación del formato oficial y contrastadas con los PDF de
# referencia: A4 (595 × 842 pt), márgenes de 21 pt, bloque de identificación de 179/90/282 pt con
# filas de 13 pt, tabla de datos de 371/90/90 pt con filas de 12 pt, Helvetica 6 pt (la columna
# CUENTA a 5,5 pt), azul SCVS RGB(23, 66, 150), rejilla azul en la identificación y negra de 0,6 pt
# en la tabla. El documento se decide por la PRIMERA CIFRA del casillero, nunca por su posición.

SCVS_AZUL = (23 / 255, 66 / 255, 150 / 255)
SCVS_MARGEN = 21.0
SCVS_ALTO_UTIL = 800.0
SCVS_COLUMNAS_ENCABEZADO = (179.0, 90.0, 282.0)
SCVS_COLUMNAS_DATOS = (371.0, 90.0, 90.0)
SCVS_ALTO_FILA_ENCABEZADO = 13.0
SCVS_ALTO_FILA_DATOS = 12.0
SCVS_NO_DISPONIBLE = "NO DISPONIBLE"
SCVS_FECHA_JUNTA = "FECHA DE LA JUNTA QUE APROBÓ LOS ESTADOS FINANCIEROS (DD/MM/AAA)"

SCVS_DOCUMENTOS = {
    "balance": {
        "titulo": "ESTADO DE SITUACIÓN FINANCIERA",
        "iniciales": ("1", "2", "3"),
        "frame": "esf_frame_formulario",
    },
    "resultado": {
        "titulo": "ESTADO DE RESULTADO INTEGRAL",
        "iniciales": ("4", "5", "6", "7", "8"),
        "frame": "eri_frame_formulario",
    },
}

# Bloque de cierre. No se reproduce la declaración jurada del formulario oficial ni la certificación
# de la SCVS: afirmarían algo que una proyección no puede emitir (ver `legal_constraints`).
SCVS_CIERRE_FIRMANTES = (
    "REPRESENTANTE(S) LEGAL(ES) / CONTADOR: "
    "[ Datos no incluidos por protección de datos personales ]"
)
SCVS_CIERRE_DATOS = (
    "Los datos de identificación de los firmantes (nombres y números de documento) no se incluyen en "
    "este documento, en aplicación del derecho a la protección de datos personales (Constitución del "
    "Ecuador, art. 66 numeral 19) y del principio de minimización del tratamiento (Ley Orgánica de "
    "Protección de Datos Personales, art. 7)."
)
SCVS_CIERRE_NOTA = (
    "NOTA ACLARATORIA: Este documento es una PROYECCIÓN de estados financieros elaborada por el "
    "promotor a partir de su plan de negocio. No es un estado financiero presentado ni auditado, "
    "carece de validez legal, no contiene firmas de responsabilidad y no reemplaza la documentación "
    "certificada de la Superintendencia de Compañías, Valores y Seguros."
)


NIIF_DOWNLOADS = {
    "balance": "Estado_Situacion_Financiera.pdf",
    "resultado": "Estado_Resultado_Integral.pdf",
    "excel": "EEFF_NIIF.xlsx",
}


def download_name(report: str, project="", company="", *, ruc="", year="") -> str:
    """Nombre portable para todas las descargas del plan activo."""
    import unicodedata

    def clean(value):
        text = unicodedata.normalize("NFC", str(value or ""))
        text = re.sub(r"[^\w-]+", "_", text)
        return re.sub(r"_+", "_", text).strip("_-")[:96].rstrip("_-")

    prefix = clean(project) or clean(company) or "Proyecto"
    if report in NIIF_DOWNLOADS:
        identifier = re.sub(r"[^0-9]", "", str(ruc or ""))
        period = re.sub(r"[^0-9]", "", str(year or ""))
        if len(identifier) == 13:
            prefix = identifier + " " + prefix
        if len(period) == 4:
            prefix += "_" + period
        report = NIIF_DOWNLOADS[report]
    stem, ext = Path(report).stem, Path(report).suffix.lower()
    if not ext or not clean(stem) or not re.fullmatch(r"\.[a-z0-9]+", ext):
        raise ValueError("Documento sin nombre o extensión válida")
    return f"{prefix}_{clean(stem)}{ext}"


def _scvs_datos(statements: Dict[str, object], documento: str) -> list[tuple[str, str, float]]:
    """Casilleros del documento, en el orden físico del catálogo y con las filas en cero incluidas."""
    configuracion = SCVS_DOCUMENTOS.get(documento) or SCVS_DOCUMENTOS["balance"]
    frame = statements.get(configuracion["frame"])
    if frame is None or not len(frame):  # type: ignore[arg-type]
        return []
    columna = str(frame.columns[-1])  # type: ignore[union-attr]  # único ejercicio informado
    return [
        (str(registro["Código"]), str(registro["Cuenta"]), float(registro[columna] or 0.0))
        for registro in frame.to_dict("records")  # type: ignore[union-attr]
        if str(registro["Código"])[:1] in configuracion["iniciales"]
    ]


def _scvs_campos(inputs: BusinessInputs, documento: str, company_meta: Dict[str, object] | None) -> list[tuple[str, str]]:
    """Campos del bloque de identificación. Lo que no se conoce se imprime «NO DISPONIBLE»."""
    meta = company_meta or {}

    def dato(clave: str) -> str:
        return str(meta.get(clave, "") or "").strip() or SCVS_NO_DISPONIBLE

    expediente = dato("expediente")
    anio = dato("anio")
    if expediente != SCVS_NO_DISPONIBLE and anio != SCVS_NO_DISPONIBLE:
        formulario = f"SCV.NIIF.{expediente}.{anio}.1"
    else:
        formulario = SCVS_NO_DISPONIBLE
    return [
        ("RAZÓN SOCIAL", str(inputs.company_name or "").strip() or SCVS_NO_DISPONIBLE),
        ("DIRECCIÓN", dato("direccion")),
        ("EXPEDIENTE", expediente),
        ("RUC", dato("ruc")),
        ("AÑO", anio),
        ("FORMULARIO", formulario),
    ]


def _draw_scvs_encabezado(
    pdf: FPDF,
    campos: list[tuple[str, str]],
    con_fecha_junta: bool,
    fecha_junta: str,
) -> float:
    """Dibuja el bloque de identificación (con el logo en la primera columna) y devuelve su alto."""
    col_a, col_b, col_c = SCVS_COLUMNAS_ENCABEZADO
    alto_fila = SCVS_ALTO_FILA_ENCABEZADO
    filas = len(campos) + (1 if con_fecha_junta else 0)
    alto = filas * alto_fila
    x0, y0 = SCVS_MARGEN, SCVS_MARGEN

    pdf.set_draw_color(*SCVS_AZUL)
    pdf.set_line_width(0.5)
    pdf.set_text_color(*SCVS_AZUL)
    pdf.set_font("Helvetica", "", 6)

    for indice in range(filas):
        y = y0 + indice * alto_fila
        pdf.rect(x0, y, col_a + col_b + col_c, alto_fila)
        pdf.line(x0 + col_a, y, x0 + col_a, y + alto_fila)
        pdf.line(x0 + col_a + col_b, y, x0 + col_a + col_b, y + alto_fila)

    for indice, (etiqueta, valor) in enumerate(campos):
        y = y0 + indice * alto_fila + (alto_fila - 6.0) / 2.0
        pdf.set_xy(x0 + col_a + 2.0, y)
        pdf.cell(col_b - 4.0, 6.0, _pdf_safe_text(etiqueta))
        pdf.set_xy(x0 + col_a + col_b + 2.0, y)
        pdf.cell(col_c - 4.0, 6.0, _pdf_safe_text(valor)[:120])

    if con_fecha_junta:
        y = y0 + len(campos) * alto_fila + (alto_fila - 6.0) / 2.0
        # Esta fila va unida a todo el ancho: el rótulo ocupa las dos primeras columnas.
        pdf.set_xy(x0 + 2.0, y)
        pdf.cell(col_a + col_b - 4.0, 6.0, _pdf_safe_text(SCVS_FECHA_JUNTA))
        pdf.set_xy(x0 + col_a + col_b + 2.0, y)
        pdf.cell(col_c - 4.0, 6.0, _pdf_safe_text(fecha_junta)[:120])

    logo = Path(__file__).parent / "assets" / "logo-rentabilidad-ecuador.png"
    if logo.exists():
        try:
            from PIL import Image as _PILImage

            with _PILImage.open(logo) as imagen:
                ancho_px, alto_px = imagen.size
                escala = min((col_a - 6.0) / ancho_px, (alto - 4.0) / alto_px)
                # El logo original tiene 1525 × 704 px y 1,4 MB; se imprime a unos 173 × 87 pt, así
                # que se reduce a lo que se ve (×3 para impresión) y el PDF pasa de ~1,2 MB a decenas
                # de KB sin pérdida apreciable.
                objetivo = (
                    max(1, int(ancho_px * escala * 3)),
                    max(1, int(alto_px * escala * 3)),
                )
                reducida = imagen.convert("RGBA").resize(objetivo, _PILImage.LANCZOS)
            pdf.image(
                reducida,
                x=x0 + 3.0,
                y=y0 + 2.0,
                w=ancho_px * escala,
                h=alto_px * escala, link=BRAND_URL,
            )
        except Exception:
            pass
    return alto


def _draw_scvs_tabla(pdf: FPDF, filas: list[tuple[str, str, float]], y_inicial: float) -> None:
    """Dibuja la tabla de casilleros: CUENTA | CÓDIGO | VALOR (En USD$)."""
    col_cuenta, col_codigo, col_valor = SCVS_COLUMNAS_DATOS
    alto = SCVS_ALTO_FILA_DATOS
    pdf.set_line_width(0.6)
    pdf.set_draw_color(0, 0, 0)
    pdf.set_text_color(*SCVS_AZUL)

    pdf.set_font("Helvetica", "", 6)
    pdf.set_xy(SCVS_MARGEN, y_inicial)
    pdf.cell(col_cuenta, alto, "CUENTA", border=1)
    pdf.cell(col_codigo, alto, "CÓDIGO", border=1, align="R")
    pdf.cell(col_valor, alto, "VALOR (En USD$) ", border=1, align="R")

    y = y_inicial + alto
    for codigo, descripcion, valor in filas:
        pdf.set_xy(SCVS_MARGEN, y)
        # La descripción se dibuja en UNA sola línea: la columna está dimensionada para 99 caracteres
        # a 5,5 pt, de modo que un extractor posterior nunca pierda el casillero.
        pdf.set_font("Helvetica", "", 5.5)
        pdf.cell(col_cuenta, alto, _pdf_safe_text(descripcion), border=1)
        pdf.set_font("Helvetica", "", 6)
        pdf.cell(col_codigo, alto, f" {codigo}", border=1, align="R")
        # Dos decimales con punto, sin separador de miles; el cero también se imprime.
        pdf.cell(col_valor, alto, f"{valor:.2f} ", border=1, align="R")
        y += alto


def create_scvs_eeff_pdf(
    inputs: BusinessInputs,
    result: Dict[str, object],
    projection: Dict[str, object] | None = None,
    documento: str = "balance",
    company_meta: Dict[str, object] | None = None,
) -> bytes:
    """Genera uno de los dos documentos de EEFF en el formato de la SCVS (proyección del Año 1).

    `documento` es `"balance"` (casilleros 1, 2 y 3) o `"resultado"` (casilleros 4 a 8). El bloque de
    identificación, el título y la cabecera de la tabla se repiten en todas las páginas, y la última
    página contiene el bloque de cierre.
    """
    import niif_mapping

    configuracion = SCVS_DOCUMENTOS.get(documento) or SCVS_DOCUMENTOS["balance"]
    statements = projection or niif_mapping.build_projection(inputs, result)
    filas = _scvs_datos(statements, documento)
    con_fecha_junta = documento == "balance"
    campos = _scvs_campos(inputs, documento, company_meta)
    meta = company_meta or {}
    fecha_junta = str(meta.get("fecha_junta", "") or "").strip() or SCVS_NO_DISPONIBLE
    anio = str(meta.get("anio", "") or "").strip()

    pdf = _StatementPDF(orientation="P", unit="pt", format="A4")
    pdf.set_margins(SCVS_MARGEN, SCVS_MARGEN, SCVS_MARGEN)
    pdf.set_auto_page_break(auto=False)
    pdf.set_title(f"{configuracion['titulo']} {anio or ''}".strip())
    pdf.set_author("GJVcorp Business Plan — proyección")

    alto_bloque = SCVS_ALTO_FILA_ENCABEZADO * (len(campos) + (1 if con_fecha_junta else 0))
    disponible = SCVS_ALTO_UTIL - alto_bloque - 6.0 - 10.0 - 3.0 - 30.0
    por_pagina = max(1, int(disponible / SCVS_ALTO_FILA_DATOS) - 1)

    for inicio in range(0, max(len(filas), 1), por_pagina):
        pdf.add_page()
        alto = _draw_scvs_encabezado(pdf, campos, con_fecha_junta, fecha_junta)
        pdf.set_font("Helvetica", "", 8)
        pdf.set_text_color(*SCVS_AZUL)
        pdf.set_xy(SCVS_MARGEN, SCVS_MARGEN + alto + 6.0)
        pdf.cell(sum(SCVS_COLUMNAS_ENCABEZADO), 10.0, _pdf_safe_text(configuracion["titulo"]), align="C")
        _draw_scvs_tabla(pdf, filas[inicio:inicio + por_pagina], SCVS_MARGEN + alto + 6.0 + 10.0 + 3.0)

    # Página de cierre: dos párrafos azules de 6 pt y la nota aclaratoria en negro de 7,5 pt.
    pdf.add_page()
    pdf.set_text_color(*SCVS_AZUL)
    pdf.set_font("Helvetica", "", 6)
    _draw_pdf_logo_framed(pdf, pdf.w - 120, 16, 98, 42)
    pdf.set_xy(SCVS_MARGEN, 65)
    pdf.multi_cell(0, 8.0, _pdf_safe_text(SCVS_CIERRE_FIRMANTES), new_x="LMARGIN", new_y="NEXT")
    pdf.ln(2.0)
    pdf.multi_cell(0, 8.0, _pdf_safe_text(SCVS_CIERRE_DATOS), new_x="LMARGIN", new_y="NEXT")
    pdf.ln(6.0)
    pdf.set_text_color(0, 0, 0)
    pdf.set_font("Helvetica", "", 7.5)
    pdf.multi_cell(0, 10.5, _pdf_safe_text(SCVS_CIERRE_NOTA), new_x="LMARGIN", new_y="NEXT")
    return bytes(pdf.output())

def create_niif_projection_excel(
    inputs: BusinessInputs,
    result: Dict[str, object],
    projection: Dict[str, object] | None = None,
) -> bytes:
    """Genera el Excel con la estructura completa del formulario, lista para transcribir."""
    import niif_mapping

    statements = projection or niif_mapping.build_projection(inputs, result)
    anio_informado = int(statements.get("anio_informado", 1))

    # El formulario informa un único ejercicio: el Excel de transcripción lleva esa sola columna.
    esf_frame = statements["esf_frame_formulario"]
    eri_frame = statements["eri_frame_formulario"]
    checks_frame = pd.DataFrame(statements["checks"])  # type: ignore[arg-type]
    clasificacion_frame = pd.DataFrame(statements["clasificacion"])  # type: ignore[arg-type]
    notas_frame = pd.DataFrame({"Notas metodológicas": list(statements["avisos"])})  # type: ignore[arg-type]

    return _excel_book([
        ("ESF", [(None, esf_frame)]), ("ERI", [(None, eri_frame)]),
        ("Cuadre", [(None, checks_frame)]), ("Clasificación", [(None, clasificacion_frame)]),
        ("Notas", [(None, notas_frame)]),
    ])
