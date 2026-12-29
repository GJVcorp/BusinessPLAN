"""Sincronización local de redacción. No se serializa estado auxiliar en el JSON."""
import math
import re


def es(x, digits=2):
    return f"{x:,.{digits}f}".translate(str.maketrans(".,", ",."))


def metrics(inputs, base):
    products = [(p.name, p.monthly_units, p.unit_price, p.unit_variable_cost, p.unit_of_measure)
                for p in inputs.product_lines]
    amounts = base["funding_needs"]["Importe"]
    sales = base["annual_revenue"] / 12
    cost = sum(q*c for _, q, _, c, _ in products)
    in_kind = sum(x.amount for x in inputs.investment_items if x.year_acquired == 1 and "especie" in x.name.lower())
    extra = cost*12*max(0,45-inputs.inventory_days)/365
    return {
        "cash_equity": max(0, base["equity_contribution"]-in_kind),
        "receivable": sales*12*inputs.collection_days/365,
        "margin": (sales-cost)*100/sales if sales else 0,
        "inventory_value": cost*12*inputs.inventory_days/365, "extra": extra,
        "exposure": inputs.loan_amount+extra, "funding_peak": amounts.iloc[2]+extra,
        **{k: base[k] for k in ("annual_revenue", "annual_net_income", "annual_ebitda", "npv",
                                "initial_funding_need", "equity_contribution", "ending_cash",
                                "break_even_sales_annual", "break_even_sales_monthly")},
        "irr": base["irr_annual"] * 100, "discount": inputs.annual_discount_rate * 100,
        "interest": inputs.annual_interest_rate * 100, "loan": inputs.loan_amount,
        "term": inputs.loan_term_months, "collection": inputs.collection_days,
        "inventory": inputs.inventory_days, "payable": inputs.payable_days,
        "payment": base["amortization"]["Cuota"].iloc[0] if not base["amortization"].empty else 0,
        "wc": amounts.iloc[2], "vat": amounts.iloc[1], "sales": sales, "cost": cost,
        "contribution": sales-cost, "payroll": base["annual_pnl"]["Personal"].iloc[0]/12,
        "expenses": sum(x.monthly_amount for x in inputs.expense_items),
        "products": products,
        "annual": [(n+1, row["Ventas"], row["EBITDA"], row["Beneficio después de impuestos"],
                    base["annual_cash_flow"]["Cash-Flow acumulado"].iloc[n])
                   for n, (_, row) in enumerate(base["annual_pnl"].iterrows())],
    }


def product_row(p):
    name, q, price, cost, unit = p
    return (f"{name} | {q:.12g} ({unit}) | precio USD {price:.12g} | costo USD {cost:.12g} "
            f"| venta USD {es(q*price)}")


# Solo cifras con una etiqueta conocida y el importe anterior verificable.
LABELS = {
    "annual_revenue": r"ventas(?: anuales)?|ingresos (?:brutos|anuales)|facturación anual",
    "annual_ebitda": r"EBITDA(?: anual)?",
    "annual_net_income": r"utilidad neta(?: anual)?|beneficio neto",
    "discount": r"VAN al|tasa de descuento",
    "npv": r"VAN(?: al [\d.,]+ ?%)?|\(VAN\)",
    "irr": r"TIR|\(TIR\)",
    "initial_funding_need": r"presupuesto|inversión total|necesidad inicial de financiación",
    "equity_contribution": r"capital requerido del promotor|aporte patrimonial(?: directo del promotor)?",
    "loan": r"crédito(?: bancario| proyectado)?|préstamo|apalancamiento estratégico",
    "payment": r"cuota(?: mensual)?", "wc": r"capital de trabajo(?: inicial)?",
    "vat": r"IVA (?:estimado|presupuestado)", "sales": r"ventas mensuales",
    "cost": r"costos variables(?: mensuales)?", "contribution": r"contribución",
    "cash_equity": r"aporte de efectivo pendiente|aporte monetario",
    "receivable": r"cartera a \d+ días",
    "inventory_value": r"inventario medio y proveedores a [\d]+ días,",
    "funding_peak": r"capital de trabajo sube a", "exposure": r"exposición máxima sería",
    "extra": r"reservar acceso a", "margin": r"margen de contribución",
    "expenses": r"gastos generales", "payroll": r"nómina mensual media con cargas en el primer año",
    "collection": r"cobro(?: medio| promedio)? a|cartera a|política de crédito controlada a",
    "inventory": r"rotación de inventarios|inventario promedio|cobertura promedio",
    "payable": r"pago a proveedores|pago a|plazos de pago a proveedores",
    "break_even_sales_annual": r"punto de equilibrio anual",
    "break_even_sales_monthly": r"punto de equilibrio mensual",
    "ending_cash": r"posición final de caja",
    "interest": r"crédito(?: proyectado)? (?:de )?(?:USD |\$ ?)[\d.,]+ al",
    "term": r"(?:al|tasa de) [\d.,]+ ?% (?:por|durante)",
}


def pattern(keys):
    return re.compile(
        r"(?<!\w)(?:" + "|".join(f"(?P<{k}>{v})" for k,v in LABELS.items() if k in keys) +
        r")(?: es| de|:| del| a| sería)*[ (]*(?:USD\s*|\$\s*)?"
        r"(?P<value>[-−]?\d+(?:[.,]\d+)*)(?!\w|[.,]\d)(?P<suffix> ?(?:%|días|meses))?", re.I
    )


PATTERNS = [pattern(keys) for keys in ({"term", "receivable"}, {"interest"}, set(LABELS)-{"interest","term","discount","receivable"}, {"discount"})]


def number(token, old, new=None):
    if not math.isfinite(old) or old == new:
        return token
    for digits in (2, 0, 1, 3, 4, 5, 6):
        for intl in (False, True):
            for grouping in (True, False):
                def fmt(x):
                    raw = format(x, ("," if grouping else "") + f".{digits}f")
                    return raw if intl else raw.translate(str.maketrans(".,", ",."))
                if token.replace("−", "-") == fmt(old):
                    if new is None:
                        return True
                    if not math.isfinite(new):
                        return "N/D"
                    if digits < 2 and round(new, digits) != round(new, 2):
                        return es(new)
                    return fmt(new)
    return token


def update_labels(text, old, new):
    def change(match):
        key = next(k for k in LABELS if match.groupdict().get(k) is not None)
        suffix = (match["suffix"] or "").strip().lower()
        expected = ("%" if key in ("discount", "interest", "irr", "margin") else
                    "días" if key in ("collection", "payable", "inventory") else
                    "meses" if key == "term" else "")
        if key in {"funding_peak","exposure","extra","inventory_value"} and "45 días" not in text:
            return match[0]
        if suffix != expected:
            return match[0]
        # No alterar cifras históricas, comparativas o escenarios hipotéticos.
        prefix = text[max(0,match.start()-90):match.start()]
        if re.search(r"\b(histórico|anterior|real|si|escenario alternativo|20\d\d)\b[^.!?\n]*$", prefix, re.I):
            return match[0]
        token = match["value"]
        result = number(token, old[key], new[key])
        # Los borradores anteriores al cambio a tasa efectiva usaban la tasa nominal.
        if key == "payment" and old[key] != new[key] and result == token:
            rate = old["interest"]/1200
            if rate > 0 and old["term"] > 0:
                nominal = old["loan"] * rate / (1 - (1+rate)**(-old["term"]))
                result = number(token, nominal, new[key])
        return match[0][:match.start("value")-match.start()] + result + (match["suffix"] or "")
    for regex in PATTERNS:
        text = regex.sub(change, text)
    return text


def refresh_rows(text, old, new):
    lines = text.split("\n")
    for index, header in enumerate(lines):
        annual = header.startswith("Año | Ventas | EBITDA |")
        r1 = header.startswith("Mes de operación plena | Unidades |")
        if not (annual or r1 or header == "VENTAS MENSUALES PROYECTADAS SIN IVA"):
            continue
        field = "annual" if annual else "products"
        before, after = old[field], new[field]
        if before == after:
            continue
        start = index+1
        rows = lines[start:start+len(before)]
        if len(rows) != len(before):
            continue
        def values(row):
            if annual:
                return list(row[1:])
            _, q, price, cost, _ = row
            return [q,price,cost,q*price] + ([q*(price-cost)] if r1 else [])
        def matches(line, row):
            title, sep, data = line.partition(" | ")
            if not sep:
                return False
            if title != str(row[0]):
                # Un título abreviado es válido si conserva el código y todos los importes.
                code = re.match(r"^L\d+(?:\.\d+)?(?=\s)", title)
                if annual or not code or not str(row[0]).startswith(code[0]+" "):
                    return False
            data = re.sub(r"\([^)]*\)", "", data)
            tokens = re.findall(r"-?\d+(?:[.,]\d+)*", data)
            nums = values(row)
            return len(tokens)==len(nums) and all(
                number(t, x) is True for t,x in zip(tokens,nums))
        if not all(matches(line,row) for line,row in zip(rows,before)):
            continue
        def render(n, row):
            if n < len(before) and not annual and before[n][0] == row[0]:
                row = (rows[n].split(" | ", 1)[0], *row[1:])
            if annual:
                return str(row[0])+" | "+" | ".join(es(x) for x in values(row))
            if r1:
                return row[0]+f" | {row[1]:g} | "+" | ".join(es(x) for x in values(row)[1:])
            return product_row(row)
        lines[start:start+len(before)] = [
            rows[n] if n < len(before) and before[n] == row else render(n, row)
            for n,row in enumerate(after)
        ]
        break
    return "\n".join(lines)


def synchronize(state, defaults, widgets, old, new):
    """Reemplaza la plantilla intacta y conserva la prosa editada."""
    previous = state.get("_generated_defaults", {})
    for key, proposal in defaults.items():
        widget = widgets.get(key)
        current = state.get(widget, state.get(key, proposal)) if widget else state.get(key, proposal)
        prior = previous.get(key)
        updated = current
        if prior is not None and current == prior:
            updated = proposal
        elif old and old != new and isinstance(current, str) and key not in ("onepager_logo_path", "onepager_hero_image_path") and not key.startswith("onepager_contact_"):
            updated = refresh_rows(current, old, new)
            updated = update_labels(updated, old, new)
            if old.get("products") != new.get("products") and key in ("solution_summary", "section_4", "onepager_value_text", "onepager_pricing_bullets"):
                names = ", ".join(row[0] for row in old["products"])
                if names and len(old["products"]) >= 2:
                    updated = updated.replace(names, ", ".join(row[0] for row in new["products"]))
        if widget and current != updated:
            state.pop(widget, None)
        if state.get(key) != updated:
            state[key] = updated
        previous[key] = proposal
    state["_generated_defaults"] = previous
