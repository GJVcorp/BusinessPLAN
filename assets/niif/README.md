# Catálogo NIIF — Superintendencia de Compañías, Valores y Seguros (SCVS)

Estructura oficial de los formularios de presentación de estados financieros, extraída de documentos reales
del ejercicio 2025 y convertida a JSON legible por máquina.

## Origen

| Campo | Valor |
|---|---|
| Formulario | `SCV.NIIF.6196.2025.1` |
| Expediente | 6196 |
| Año | 2025 |
| Compañía del documento de muestra | LA POSTA S.A. — RUC 0190102459001 |
| Documentos fuente | `..._2025_Estado_de_Resultado_Integral.pdf` (6 págs.) · `..._2025_Balance_Estado_de_Situacion_Financiera.pdf` (8 págs.) |
| Método de extracción | `pypdf`, `extraction_mode="layout"`, reparación de mojibake latin-1 → utf-8 |

## Contenido

| Archivo | Cuentas | Duplicados | Raíces |
|---|---|---|---|
| `supercias_catalogo_esf.json` | **376** | 0 | `1` ACTIVO · `2` PASIVO · `3` PATRIMONIO NETO |
| `supercias_catalogo_eri.json` | **246** | 0 | `401` · `402` · `403` · `501` · `502` · `600`-`607` · `700`-`707` · `800` · `801` |

Cada cuenta conserva:

```json
{
  "code": "1010103",
  "label": "INSTITUCIONES FINANCIERAS PRIVADAS",
  "level": 7,
  "parent": "10101",
  "sample_2025": 29264.09
}
```

- `level` = longitud del código.
- `parent` = prefijo existente más largo (vacío en las raíces).
- `sample_2025` = valor del documento de muestra, **solo como referencia**; no es un dato del plan de negocio.
- **El orden del arreglo es el orden físico del formulario** y debe respetarse al exportar, para que la
  transcripción al portal de la SCVS no se desalinee.

> Nota: en el ERI, `402 GANANCIA BRUTA` y `403 OTROS INGRESOS` aparecen **antes** de `501 COSTO DE VENTAS Y
> PRODUCCIÓN` y `502 GASTOS`. Es el orden del formulario, no un error de extracción.

## Reproducir o actualizar el catálogo

Si la SCVS publica una nueva versión del formulario, reemplazar los PDF en `scratch/niif_fuente/` y ejecutar:

```powershell
# 1. Extraer texto en modo plano y layout
.\.venv\Scripts\python.exe assets\niif\extract_supercias_text.py

# 2. Construir los catálogos JSON
.\.venv\Scripts\python.exe assets\niif\build_supercias_catalog.py
```

Ambos scripts usan rutas absolutas al inicio del archivo (`SRC`, `FILES`); ajustarlas antes de reejecutar.
`extract_supercias_text.py` requiere `pypdf` (no está en `requirements.txt` porque es una herramienta de
mantenimiento, no una dependencia de ejecución de la aplicación).

## Advertencia de uso

Estos catálogos describen **la estructura del formulario**, no constituyen una declaración ante la SCVS.
Las proyecciones que genere la aplicación deben identificarse siempre como **PROYECCIÓN** y no reproducir la
*Declaración de Responsabilidad* jurada del formulario oficial.
