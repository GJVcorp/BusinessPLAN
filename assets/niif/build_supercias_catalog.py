"""Fase 0: convierte la extraccion de los PDF Supercias en un catalogo NIIF machine-readable.

Entrada : C:\\dsh\\supercias_extract\\*.layout.txt  (pypdf, extraction_mode="layout")
Salida  : C:\\dsh\\supercias_extract\\supercias_catalogo_{esf,eri}.json

Reglas:
- Repara mojibake latin-1 -> utf-8 (el PDF codifica en CP1252 y pypdf lo decodifica como latin-1).
- Cada fila del formulario es: ETIQUETA <2+ espacios> CODIGO <2+ espacios> VALOR
- El codigo es puramente numerico; el valor es numerico con decimales.
- Se reconstruye el arbol por prefijo de codigo (padre = prefijo mas largo existente).
"""

from __future__ import annotations

import json
import re
from pathlib import Path

SRC = Path(r"C:\dsh\supercias_extract")
ROW = re.compile(
    r"^(?P<label>.*?)\s{2,}(?P<code>\d{1,12})\s{2,}(?P<value>-?[\d.,]+)\s*$"
)

FILES = {
    "esf": "2026-09-13T22-50-48-811Z-0190102459001_2025_Balance_Estado_de_Situacion_Financiera.layout.txt",
    "eri": "2026-09-13T22-50-48-811Z-0190102459001_2025_Estado_de_Resultado_Integral.layout.txt",
}


def fix_mojibake(text: str) -> str:
    try:
        return text.encode("latin-1").decode("utf-8")
    except (UnicodeEncodeError, UnicodeDecodeError):
        return text


def parse(path: Path) -> list[dict[str, object]]:
    rows: list[dict[str, object]] = []
    for raw in fix_mojibake(path.read_text(encoding="utf-8")).splitlines():
        match = ROW.match(raw)
        if not match:
            continue
        label = " ".join(match.group("label").split())
        code = match.group("code")
        if not label:
            continue
        value = float(match.group("value").replace(",", ""))
        rows.append({"code": code, "label": label, "value": value})
    return rows


def build_tree(rows: list[dict[str, object]]) -> list[dict[str, object]]:
    codes = {row["code"] for row in rows}
    out: list[dict[str, object]] = []
    for row in rows:
        code = str(row["code"])
        parent = ""
        for cut in range(len(code) - 1, 0, -1):
            if code[:cut] in codes:
                parent = code[:cut]
                break
        out.append(
            {
                "code": code,
                "label": row["label"],
                "level": len(code),
                "parent": parent,
                "sample_2025": row["value"],
            }
        )
    return out


summary: dict[str, object] = {}
for name, filename in FILES.items():
    path = SRC / filename
    flat = parse(path)
    tree = build_tree(flat)
    duplicates = len(flat) - len({row["code"] for row in flat})
    payload = {
        "source": filename,
        "form": "SCV.NIIF.6196.2025.1",
        "sample_company": "LA POSTA S.A. (RUC 0190102459001)",
        "catalog_total_rows": len(tree),
        "duplicate_codes": duplicates,
        "accounts": tree,
    }
    target = SRC / f"supercias_catalogo_{name}.json"
    target.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    summary[name] = {
        "rows": len(tree),
        "duplicates": duplicates,
        "json": str(target),
        "roots": [row["code"] for row in tree if row["parent"] == ""],
    }

print(json.dumps(summary, ensure_ascii=False, indent=2))

for name in FILES:
    payload = json.loads((SRC / f"supercias_catalogo_{name}.json").read_text(encoding="utf-8"))
    print(f"\n=== {name.upper()} (primeros 12 y ultimos 6) ===")
    accounts = payload["accounts"]
    for row in accounts[:12] + accounts[-6:]:
        print(f"  L{row['level']:<2} {row['code']:<12} padre={row['parent'] or '-':<6} {row['label'][:60]}")
