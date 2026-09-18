"""Contrasta ai_catalog.json con la lista real de modelos de cada proveedor.

Uso:
    .\.venv\Scripts\python.exe tools\verificar_catalogo_ia.py

Salida: por cada proveedor disponible, los modelos del catálogo que el proveedor ya no ofrece y
los que el proveedor ofrece y no están catalogados. Código de salida 1 si hay modelos ausentes,
de modo que sirva como verificación previa a un respaldo.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import ai_providers  # noqa: E402


def main() -> int:
    informe = ai_providers.verify_catalog()
    ausentes_totales = 0

    print("=" * 78)
    print(" VERIFICACIÓN DEL CATÁLOGO DE IA GRATUITA")
    print("=" * 78)
    for proveedor, datos in informe.items():
        estado = datos["estado"]
        print(f"\n[{proveedor}] {estado}")
        if estado == "sin credenciales":
            print("   (configure la clave para verificarlo)")
            continue
        if estado.startswith("error"):
            continue
        if estado == "sin listado público":
            print(f"   {datos.get('nota', '')}")
            print(f"   catálogo: {', '.join(datos['en_catalogo']) or '—'}")
            continue
        ausentes = datos.get("en_catalogo_ausentes_en_proveedor", [])
        no_catalogados = datos.get("en_proveedor_no_catalogados", [])
        ausentes_totales += len(ausentes)
        print(f"   modelos en el proveedor: {datos.get('total_en_proveedor', 0)}")
        print(f"   en el catálogo y vigentes: {len(datos['en_catalogo']) - len(ausentes)}")
        if ausentes:
            print(f"   ⚠ YA NO EXISTEN en el proveedor ({len(ausentes)}): {', '.join(ausentes)}")
        if no_catalogados:
            print(f"   + disponibles y no catalogados ({len(no_catalogados)}): {', '.join(no_catalogados)}")

    print("\n" + "=" * 78)
    if ausentes_totales:
        print(f"RESULTADO: {ausentes_totales} identificadores del catálogo ya no existen.")
        print("Corrija ai_catalog.json con los identificadores listados arriba.")
        return 1
    print("RESULTADO: el catálogo coincide con lo que publican los proveedores consultados.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
