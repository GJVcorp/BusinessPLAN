from __future__ import annotations

import sys
from pathlib import Path

from pypdf import PdfReader

FILES = [
    r"C:\dsh\.dsh-drops\2026-09-13T22-50-48-811Z-0190102459001_2025_Estado_de_Resultado_Integral.pdf",
    r"C:\dsh\.dsh-drops\2026-09-13T22-50-48-811Z-0190102459001_2025_Balance_Estado_de_Situacion_Financiera.pdf",
]

out_dir = Path(r"C:\dsh\supercias_extract")
out_dir.mkdir(exist_ok=True)

for path in FILES:
    reader = PdfReader(path)
    name = Path(path).stem
    print(f"### {name}: {len(reader.pages)} pages")
    for mode in ("plain", "layout"):
        chunks: list[str] = []
        for index, page in enumerate(reader.pages, start=1):
            try:
                text = page.extract_text(extraction_mode=mode) if mode == "layout" else page.extract_text()
            except Exception as exc:  # noqa: BLE001
                text = f"<<extraction error: {exc}>>"
            chunks.append(f"\n===== PAGE {index} =====\n{text or ''}")
        target = out_dir / f"{name}.{mode}.txt"
        target.write_text("".join(chunks), encoding="utf-8")
        print(f"  wrote {target} ({target.stat().st_size} bytes)")

print("done")
