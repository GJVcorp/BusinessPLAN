"""Versión única de la aplicación.

Fuente de verdad para la versión mostrada en la interfaz y citada en la documentación.
El proyecto usa el esquema B (semver X.Y.Z); el respaldo conserva su propio contador
``vNNN`` y la correspondencia vive en el CHANGELOG.
"""

from __future__ import annotations

__all__ = ["APP_NAME", "APP_VERSION", "APP_VERSION_LABEL"]

APP_NAME = "GJVcorp Business Plan"
APP_VERSION = "0.83.2"
APP_VERSION_LABEL = f"v{APP_VERSION}"
