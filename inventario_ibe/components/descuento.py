"""Cuerpo de descuento de consumo de un reactivo (RF-2, RF-7, RF-17, RF-18).

Componente incrustable en la raíz modal de la ficha (sin raíz modal propia):
muestra la unidad del registro y la cantidad disponible, pide la cantidad a
descontar con validación en vivo y delega la escritura transaccional en el
estado. Usa variables CSS de la paleta de tema, nombres accesibles en español
y controles táctiles de 44×44 px.
"""

from __future__ import annotations

from typing import Any

import reflex as rx

from inventario_ibe.estado import EstadoConsulta

_TEXTO_BOTON_APLICAR = "Aplicar"
_TEXTO_BOTON_CANCELAR = "Cancelar"
_TEXTOS_SIN_UNIDAD = "Sin unidad"

_VAR_SUPERFICIE = "var(--tema-superficie, #F8FAFC)"
_VAR_TEXTO_PRINCIPAL = "var(--tema-texto-principal, #0F172A)"
_VAR_TEXTO_SECUNDARIO = "var(--tema-texto-secundario, #475569)"
_VAR_BORDE = "var(--tema-borde, #7C8AA0)"
_VAR_BORDE_FUERTE = "var(--tema-borde-fuerte, #56657A)"
_VAR_ACENTO = "var(--tema-acento, #1D4E89)"
_VAR_TEXTO_SOBRE_ACENTO = "var(--tema-texto-sobre-acento, #F8FAFC)"
_VAR_ANILLO_FOCO = "var(--tema-anillo-foco, #1D4E89)"
_VAR_ERROR_TEXTO = "var(--tema-estado-error-texto, #7F1D1D)"
_VAR_PORTAL_FONDO = "var(--tema-portal-fondo, #F8FAFC)"

ESTILOS_DESCUENTO = """
.descuento-boton:focus-visible,
.descuento-campo:focus-visible {
  outline: 2px solid var(--tema-anillo-foco, #1D4E89);
  outline-offset: 2px;
}
.descuento-campo::placeholder,
.descuento-campo input::placeholder,
.descuento-campo .rt-TextFieldInput::placeholder {
  color: var(--tema-texto-atenuado, #56657A);
  opacity: 1;
}
"""


def _elegir(condicion: Any, verdadero: Any, falso: Any) -> Any:
    if isinstance(condicion, rx.Var):
        return rx.cond(condicion, verdadero, falso)
    return verdadero if bool(condicion) else falso


def cuerpo_descuento() -> rx.Component:
    """Cuerpo del descuento de consumo para incrustar en la ficha (RF-2, RF-7, RF-17)."""
    unidad_visible = _elegir(
        EstadoConsulta.descuento_unidad,
        EstadoConsulta.descuento_unidad,
        _TEXTOS_SIN_UNIDAD,
    )
    error_visible = _elegir(
        EstadoConsulta.descuento_error,
        rx.el.p(
            EstadoConsulta.descuento_error,
            role="alert",
            style={
                "margin": "0",
                "color": _VAR_ERROR_TEXTO,
                "font_size": "var(--tema-texto-nivel-3, 14px)",
                "font_weight": "var(--tema-peso-medio, 500)",
                "line_height": "1.3",
                "min_width": "0",
                "overflow_wrap": "anywhere",
            },
        ),
        rx.fragment(),
    )

    return rx.el.div(
        rx.el.style(ESTILOS_DESCUENTO),
        rx.el.div(
            rx.el.p(
                "Registro: "
                + _elegir(
                    EstadoConsulta.descuento_nombre,
                    EstadoConsulta.descuento_nombre,
                    "—",
                ),
                style={
                    "margin": "0",
                    "color": _VAR_TEXTO_PRINCIPAL,
                    "font_size": "var(--tema-texto-nivel-3, 14px)",
                    "font_weight": "var(--tema-peso-medio, 500)",
                    "min_width": "0",
                    "overflow_wrap": "anywhere",
                },
            ),
            rx.el.p(
                "Unidad: " + unidad_visible,
                style={
                    "margin": "0",
                    "color": _VAR_TEXTO_SECUNDARIO,
                    "font_size": "var(--tema-texto-nivel-4, 12px)",
                    "min_width": "0",
                    "overflow_wrap": "anywhere",
                },
            ),
            rx.el.p(
                "Disponible: " + EstadoConsulta.descuento_disponible_texto,
                style={
                    "margin": "0",
                    "color": _VAR_TEXTO_SECUNDARIO,
                    "font_size": "var(--tema-texto-nivel-4, 12px)",
                    "min_width": "0",
                    "overflow_wrap": "anywhere",
                },
            ),
            style={
                "display": "flex",
                "flex_direction": "column",
                "gap": "var(--tema-espaciado-8, 8px)",
                "min_width": "0",
                "margin_bottom": "var(--tema-espaciado-8, 8px)",
            },
        ),
        rx.el.label(
            "Cantidad a descontar",
            html_for="descuento-cantidad",
            style={
                "color": _VAR_TEXTO_SECUNDARIO,
                "font_size": "var(--tema-texto-nivel-4, 12px)",
                "font_weight": "var(--tema-peso-medio, 500)",
                "min_width": "0",
            },
        ),
        rx.input(
            id="descuento-cantidad",
            value=EstadoConsulta.descuento_cantidad,
            on_change=EstadoConsulta.cambiar_cantidad_descuento,
            placeholder="Ej.: 2,5 o 1e3",
            auto_complete="off",
            class_name="descuento-campo",
            custom_attrs={"aria-label": "Cantidad a descontar"},
            style={
                "width": "100%",
                "max_width": "100%",
                "min_width": "0",
                "min_height": "var(--tema-altura-control-escritorio, 36px)",
                "border": f"1px solid {_VAR_BORDE_FUERTE}",
                "border_radius": "var(--tema-radio-control, 6px)",
                "padding": "0 var(--tema-espaciado-8, 8px)",
                "box_sizing": "border-box",
                "font_size": "var(--tema-texto-nivel-3, 14px)",
                "color": _VAR_TEXTO_PRINCIPAL,
                "background_color": _VAR_SUPERFICIE,
            },
        ),
        error_visible,
        rx.el.div(
            rx.el.button(
                _TEXTO_BOTON_CANCELAR,
                type="button",
                class_name="descuento-boton",
                on_click=EstadoConsulta.cancelar_accion,
                custom_attrs={"aria-label": "Cancelar descuento"},
                style={
                    "min_height": "var(--tema-altura-control-escritorio, 36px)",
                    "min_width": "2.75rem",
                    "padding": "var(--tema-espaciado-8, 8px) var(--tema-espaciado-16, 16px)",
                    "border": f"1px solid {_VAR_BORDE_FUERTE}",
                    "border_radius": "var(--tema-radio-control, 6px)",
                    "background_color": _VAR_SUPERFICIE,
                    "color": _VAR_TEXTO_PRINCIPAL,
                    "font_family": "inherit",
                    "font_size": "var(--tema-texto-nivel-3, 14px)",
                    "font_weight": "var(--tema-peso-medio, 500)",
                    "cursor": "pointer",
                },
            ),
            rx.el.button(
                _TEXTO_BOTON_APLICAR,
                type="button",
                class_name="descuento-boton",
                on_click=EstadoConsulta.aplicar_descuento_ui,
                custom_attrs={"aria-label": "Aplicar descuento de consumo"},
                style={
                    "min_height": "var(--tema-altura-control-escritorio, 36px)",
                    "min_width": "2.75rem",
                    "padding": "var(--tema-espaciado-8, 8px) var(--tema-espaciado-16, 16px)",
                    "border": f"1px solid {_VAR_ACENTO}",
                    "border_radius": "var(--tema-radio-control, 6px)",
                    "background_color": _VAR_ACENTO,
                    "color": _VAR_TEXTO_SOBRE_ACENTO,
                    "font_family": "inherit",
                    "font_size": "var(--tema-texto-nivel-3, 14px)",
                    "font_weight": "var(--tema-peso-medio, 500)",
                    "cursor": "pointer",
                },
            ),
            style={
                "display": "flex",
                "justify_content": "flex-end",
                "align_items": "center",
                "gap": "var(--tema-espaciado-8, 8px)",
                "flex_wrap": "wrap",
                "width": "100%",
                "min_width": "0",
                "margin_top": "var(--tema-espaciado-8, 8px)",
            },
        ),
        style={
            "display": "flex",
            "flex_direction": "column",
            "gap": "var(--tema-espaciado-8, 8px)",
            "width": "100%",
            "min_width": "0",
            "overflow_wrap": "anywhere",
        },
    )
