"""Sección «Historial de Cambios» (RF-7, RF-8).

Muestra la bitácora de la base de datos paginada de 25 en 25, de la más
reciente a la más antigua. La barra de acciones ofrece «Exportar .xlsx» y la
limpieza confirmada del historial (RF-8, RF-9); la lectura y el estado viven en
`EstadoConsulta` y la presentación de la tabla en `components/historial.py`.
"""

from __future__ import annotations

import reflex as rx

from inventario_ibe.components.esqueleto import esqueleto_historial
from inventario_ibe.components.filtros import ESTILOS_FILTROS
from inventario_ibe.components.historial import (
    MENSAJE_ERROR_HISTORIAL,
    MENSAJE_VACIO_HISTORIAL,
    historial,
)
from inventario_ibe.components.layout import titulo_seccion
from inventario_ibe.estado import EstadoConsulta

_TEMA_TEXTO_PRINCIPAL = "var(--tema-texto-principal, #0F172A)"
_TEMA_SUPERFICIE = "var(--tema-superficie, #F8FAFC)"
_TEMA_BORDE_FUERTE = "var(--tema-borde-fuerte, #56657A)"
_TEMA_ERROR_TEXTO = "var(--tema-estado-error-texto, #7F1D1D)"


def _barra_acciones() -> rx.Component:
    """Barra de acciones del historial con exportación y limpieza secundarias (RF-8)."""
    return rx.el.div(
        rx.el.button(
            rx.icon(
                "download",
                size=16,
                stroke_width=2,
                custom_attrs={"aria-hidden": "true"},
                style={"flex_shrink": 0},
            ),
            "Exportar .xlsx",
            type="button",
            class_name="filtro-boton",
            on_click=EstadoConsulta.exportar_historial,
            style={
                "display": "inline-flex",
                "align_items": "center",
                "justify_content": "center",
                "gap": "var(--tema-espaciado-8, 8px)",
                "min_height": "var(--tema-altura-control-escritorio, 36px)",
                "min_width": "2.75rem",
                "padding": "var(--tema-espaciado-8, 8px) var(--tema-espaciado-16, 16px)",
                "border": f"1px solid {_TEMA_BORDE_FUERTE}",
                "border_radius": "var(--tema-radio-control, 6px)",
                "box_sizing": "border-box",
                "background_color": _TEMA_SUPERFICIE,
                "color": _TEMA_TEXTO_PRINCIPAL,
                "font_family": "inherit",
                "font_size": "var(--tema-texto-nivel-3, 14px)",
                "font_weight": "var(--tema-peso-medio, 500)",
                "cursor": "pointer",
            },
        ),
        rx.el.button(
            rx.icon(
                "trash-2",
                size=16,
                stroke_width=2,
                custom_attrs={"aria-hidden": "true"},
                style={"flex_shrink": 0},
            ),
            "Limpiar historial",
            id="boton-limpiar-historial",
            type="button",
            class_name="filtro-boton",
            on_click=EstadoConsulta.abrir_limpieza_historial,
            disabled=~EstadoConsulta.puede_limpiar_historial,
            custom_attrs={"aria-label": "Limpiar historial de cambios"},
            style={
                "display": "inline-flex",
                "align_items": "center",
                "justify_content": "center",
                "gap": "var(--tema-espaciado-8, 8px)",
                "min_height": "var(--tema-altura-control-escritorio, 36px)",
                "min_width": "2.75rem",
                "padding": "var(--tema-espaciado-8, 8px) var(--tema-espaciado-16, 16px)",
                "border": f"1px solid {_TEMA_BORDE_FUERTE}",
                "border_radius": "var(--tema-radio-control, 6px)",
                "box_sizing": "border-box",
                "background_color": _TEMA_SUPERFICIE,
                "color": _TEMA_TEXTO_PRINCIPAL,
                "font_family": "inherit",
                "font_size": "var(--tema-texto-nivel-3, 14px)",
                "font_weight": "var(--tema-peso-medio, 500)",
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
                    "font_size": "var(--tema-texto-nivel-4, 12px)",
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
            "gap": "var(--tema-espaciado-8, 8px)",
            "flex_wrap": "wrap",
            "width": "100%",
            "min_width": "0",
            "margin": "0 0 var(--tema-espaciado-12, 12px)",
        },
    )


def _vista_historial() -> rx.Component:
    """Título, acciones, anuncio y lista real del historial."""
    return rx.fragment(
        titulo_seccion("Historial de Cambios", id_elemento="historial-titulo"),
        _barra_acciones(),
        rx.cond(
            EstadoConsulta.historial_anuncio != "",
            rx.el.p(
                EstadoConsulta.historial_anuncio,
                role="status",
                custom_attrs={"aria-live": "polite"},
                style={
                    "margin": "0 0 var(--tema-espaciado-12, 12px)",
                    "color": _TEMA_TEXTO_PRINCIPAL,
                    "font_size": "var(--tema-texto-nivel-3, 14px)",
                    "font_weight": "var(--tema-peso-medio, 500)",
                    "min_width": "0",
                    "overflow_wrap": "anywhere",
                },
            ),
            rx.fragment(),
        ),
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
        ),
    )


def contenido() -> rx.Component:
    """Contenido de la sección «Historial de Cambios»."""
    return rx.el.div(
        rx.el.style(ESTILOS_FILTROS),
        rx.cond(
            EstadoConsulta.historial_error,
            _vista_historial(),
            rx.cond(
                EstadoConsulta.historial_cargado,
                _vista_historial(),
                esqueleto_historial(),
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
