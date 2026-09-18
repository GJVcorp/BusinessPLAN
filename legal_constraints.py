"""Restricciones legales aplicables a los documentos que genera la aplicación.

Una proyección de estados financieros **no** es una presentación ante la Superintendencia de
Compañías, Valores y Seguros (SCVS). Los fragmentos listados abajo pertenecen a la declaración
jurada del formulario oficial de la SCVS (Ley de Compañías, artículos 20, 445 y 460; Código
Orgánico Integral Penal, artículo 270) y **no deben reproducirse** en ningún entregable de esta
aplicación, porque afirmarían bajo juramento hechos que no han sido presentados ni auditados.

Cualquier entregable que reproduzca el formato oficial debe identificarse como proyección.
"""

from __future__ import annotations

__all__ = [
    "FORBIDDEN_DECLARATION_MARKERS",
    "PROJECTION_FOOTER_TAG",
    "PROJECTION_NOTICE",
]

# Fragmentos que delatan la declaración jurada del formulario. Se comparan en minúsculas.
FORBIDDEN_DECLARATION_MARKERS = (
    "declaración de responsabilidad",
    "declaro voluntariamente bajo juramento",
    "debido apercibido de las penas de perjurio",
    "civil, penal y administrativamente responsable",
    "esta superintendencia no tiene responsabilidad",
)

# Etiqueta corta para el pie de página de los PDF.
PROJECTION_FOOTER_TAG = "PROYECCIÓN"

# Aviso extenso para documentos que imitan un formato oficial de presentación.
PROJECTION_NOTICE = (
    "PROYECCIÓN — documento de trabajo no presentado ante la Superintendencia de Compañías, "
    "Valores y Seguros. No constituye una declaración jurada ni un estado financiero auditado."
)
