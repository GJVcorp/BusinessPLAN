"""Versión única de la aplicación.

Fuente de verdad para la versión mostrada en la interfaz y citada en la documentación.
Mantenga este valor sincronizado con el número del último respaldo versionado
(``vNNN GJVcorp_BusinessPLAN.zip``) generado por el batch de respaldo.
"""

from __future__ import annotations

__all__ = ["APP_NAME", "APP_VERSION", "APP_VERSION_LABEL"]

APP_NAME = "GJVcorp Business Plan"
APP_VERSION = "0.81"
APP_VERSION_LABEL = f"v{APP_VERSION}"
