"""Sección «Catálogos» del inventario (RF-1, RF-5, RF-7, RNF-3 a RNF-5).

Muestra el título de la sección, el patrón de carga mientras las fuentes de los
catálogos no han terminado de cargarse y, una vez disponibles o ante error,
monta `components.catalogo.seccion_catalogos` con las variables y handlers de
`EstadoConsulta`: los ocho catálogos en orden fijo, sus valores presentes con
la grafía representativa y el conteo, el estado vacío por catálogo, el error
con «Reintentar» y la acción «Renombrar» conectada a
`EstadoConsulta.abrir_renombrado_catalogo`.
"""

from __future__ import annotations

import reflex as rx

from inventario_ibe.components.catalogo import seccion_catalogos
from inventario_ibe.components.esqueleto import esqueleto_catalogos
from inventario_ibe.components.layout import titulo_seccion
from inventario_ibe.estado import EstadoConsulta


def _vista_catalogos() -> rx.Component:
    """Título y sección de catálogos con los datos y handlers del estado (RF-1, RF-2)."""
    return rx.fragment(
        titulo_seccion("Catálogos"),
        seccion_catalogos(
            EstadoConsulta.catalogos_vista,
            cargado=EstadoConsulta.catalogos_cargado,
            error=EstadoConsulta.catalogos_error,
            on_reintentar=EstadoConsulta.reintentar_catalogos,
            on_renombrar=EstadoConsulta.abrir_renombrado_catalogo,
        ),
    )


def contenido() -> rx.Component:
    """Contenido de la sección «Catálogos» (RF-1, RF-5)."""
    return rx.el.div(
        rx.cond(
            EstadoConsulta.catalogos_error,
            _vista_catalogos(),
            rx.cond(
                EstadoConsulta.catalogos_cargado,
                _vista_catalogos(),
                esqueleto_catalogos(),
            ),
        ),
        style={
            "width": "100%",
            "max_width": "100%",
            "min_width": "0",
            "padding": "var(--tema-espaciado-16, 16px)",
            "box_sizing": "border-box",
            "overflow_wrap": "anywhere",
        },
    )
