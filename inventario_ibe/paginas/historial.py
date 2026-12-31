"""Sección «Historial de Cambios» (RF-7, RF-8).

Muestra la bitácora de la base de datos paginada de 25 en 25, de la más
reciente a la más antigua, sin acciones de modificación ni requisito de
responsable activo. La lectura y el estado viven en `EstadoConsulta`; la
presentación en `components/historial.py`.
"""

from __future__ import annotations

import reflex as rx

from inventario_ibe.components.filtros import ESTILOS_FILTROS
from inventario_ibe.components.historial import (
    MENSAJE_ERROR_HISTORIAL,
    MENSAJE_VACIO_HISTORIAL,
    TEXTO_CARGANDO_HISTORIAL,
    historial,
)
from inventario_ibe.components.layout import titulo_seccion
from inventario_ibe.estado import EstadoConsulta

_TEMA_TEXTO_PRINCIPAL = "var(--tema-texto-principal, #111827)"
_TEMA_SUPERFICIE = "var(--tema-superficie, #FFFFFF)"
_TEMA_BORDE_FUERTE = "var(--tema-borde-fuerte, #6B7280)"
_TEMA_ERROR_TEXTO = "var(--tema-estado-error-texto, #7F1D1D)"


def _barra_acciones() -> rx.Component:
    """Barra de acciones del historial con la única acción «Exportar .xlsx» (RF-8, RF-29)."""
    return rx.el.div(
        rx.el.button(
            "Exportar .xlsx",
            type="button",
            class_name="filtro-boton",
            on_click=EstadoConsulta.exportar_historial,
            style={
                "min_height": "2.75rem",
                "min_width": "2.75rem",
                "padding": "0.5rem 1rem",
                "border": f"1px solid {_TEMA_BORDE_FUERTE}",
                "border_radius": "8px",
                "box_sizing": "border-box",
                "background_color": _TEMA_SUPERFICIE,
                "color": _TEMA_TEXTO_PRINCIPAL,
                "font_family": "inherit",
                "font_size": "0.875rem",
                "font_weight": "600",
                "cursor": "pointer",
            },
        ),
        rx.cond(
            EstadoConsulta.exportacion_error,
            rx.el.p(
                EstadoConsulta.exportacion_error,
                role="alert",
                style={
                    "margin": "0",
                    "flex_basis": "100%",
                    "text_align": "right",
                    "color": _TEMA_ERROR_TEXTO,
                    "font_size": "0.8125rem",
                    "min_width": "0",
                    "overflow_wrap": "anywhere",
                },
            ),
            rx.fragment(),
        ),
        role="group",
        custom_attrs={"aria-label": "Acciones del Historial de Cambios"},
        style={
            "display": "flex",
            "align_items": "center",
            "justify_content": "flex-end",
            "gap": "0.5rem",
            "flex_wrap": "wrap",
            "width": "100%",
            "min_width": "0",
            "margin": "0 0 0.75rem",
        },
    )


def contenido() -> rx.Component:
    """Contenido de la sección «Historial de Cambios»."""
    return rx.el.div(
        rx.el.style(ESTILOS_FILTROS),
        titulo_seccion("Historial de Cambios"),
        _barra_acciones(),
        historial(
            EstadoConsulta.historial_filas_vista,
            cargado=EstadoConsulta.historial_cargado,
            error=EstadoConsulta.historial_error,
            pagina=EstadoConsulta.pagina_historial,
            total_paginas=EstadoConsulta.total_paginas_historial,
            total=EstadoConsulta.total_resultados_historial,
            resumen=EstadoConsulta.resumen_historial,
            hay_anterior=EstadoConsulta.hay_anterior_historial,
            hay_siguiente=EstadoConsulta.hay_siguiente_historial,
            on_anterior=EstadoConsulta.h_anterior,
            on_siguiente=EstadoConsulta.h_siguiente,
            on_reintentar=EstadoConsulta.reintentar_historial,
            mensaje_vacio=MENSAJE_VACIO_HISTORIAL,
            mensaje_error=MENSAJE_ERROR_HISTORIAL,
            texto_cargando=TEXTO_CARGANDO_HISTORIAL,
        ),
        style={
            "width": "100%",
            "max_width": "100%",
            "min_width": "0",
            "padding": "1rem",
            "box_sizing": "border-box",
            "overflow_wrap": "anywhere",
        },
    )
