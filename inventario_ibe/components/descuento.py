"""Diálogo de descuento de consumo para un reactivo (RF-17, RF-18).

Muestra la unidad del registro y la cantidad disponible, pide la cantidad a
descontar con validación en vivo y delega la escritura transaccional en el
estado. Usa variables CSS de la paleta de tema, nombres accesibles en español
y controles táctiles de 44×44 px.
"""

from __future__ import annotations

from typing import Any

import reflex as rx

from inventario_ibe.estado import EstadoConsulta

_TEXTO_TITULO = "Descontar consumo"
_TEXTO_BOTON_CONFIRMAR = "Confirmar"
_TEXTO_BOTON_CANCELAR = "Cancelar"
_TEXTOS_SIN_UNIDAD = "Sin unidad"

_VAR_SUPERFICIE = "var(--tema-superficie, #FFFFFF)"
_VAR_TEXTO_PRINCIPAL = "var(--tema-texto-principal, #111827)"
_VAR_TEXTO_SECUNDARIO = "var(--tema-texto-secundario, #4B5563)"
_VAR_BORDE = "var(--tema-borde, #D1D5DB)"
_VAR_BORDE_FUERTE = "var(--tema-borde-fuerte, #6B7280)"
_VAR_ACENTO = "var(--tema-acento, #1D4ED8)"
_VAR_TEXTO_SOBRE_ACENTO = "var(--tema-texto-sobre-acento, #FFFFFF)"
_VAR_ANILLO_FOCO = "var(--tema-anillo-foco, #1D4ED8)"
_VAR_ERROR_TEXTO = "var(--tema-estado-error-texto, #7F1D1D)"
_VAR_PORTAL_FONDO = "var(--tema-portal-fondo, #FFFFFF)"

ESTILOS_DESCUENTO = """
.rt-BaseDialogOverlay.rt-DialogOverlay::before {
  background-color: var(--tema-overlay, rgba(17, 24, 39, 0.45));
}
.descuento-cerrar:focus-visible,
.descuento-boton:focus-visible,
.descuento-campo:focus-visible {
  outline: 2px solid var(--tema-anillo-foco, #1D4ED8);
  outline-offset: 2px;
}
.descuento-campo::placeholder,
.descuento-campo input::placeholder,
.descuento-campo .rt-TextFieldInput::placeholder {
  color: var(--tema-texto-atenuado, #6B7280);
  opacity: 1;
}
"""


def _elegir(condicion: Any, verdadero: Any, falso: Any) -> Any:
    if isinstance(condicion, rx.Var):
        return rx.cond(condicion, verdadero, falso)
    return verdadero if bool(condicion) else falso


def descuento() -> rx.Component:
    """Diálogo modal para descontar consumo de un reactivo (RF-17)."""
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
                "font_size": "0.875rem",
                "font_weight": "600",
                "line_height": "1.3",
                "min_width": "0",
                "overflow_wrap": "anywhere",
            },
        ),
        rx.fragment(),
    )

    return rx.dialog.root(
        rx.dialog.content(
            rx.el.style(ESTILOS_DESCUENTO),
            rx.el.div(
                rx.dialog.title(
                    _TEXTO_TITULO,
                    style={
                        "margin": "0",
                        "color": _VAR_TEXTO_PRINCIPAL,
                        "font_size": "1.0625rem",
                        "font_weight": "700",
                        "line_height": "1.3",
                        "min_width": "0",
                        "overflow_wrap": "anywhere",
                    },
                ),
                rx.dialog.close(
                    rx.el.button(
                        "Cerrar",
                        type="button",
                        class_name="descuento-cerrar",
                        custom_attrs={"aria-label": "Cerrar descuento de consumo"},
                        style={
                            "min_height": "2.75rem",
                            "min_width": "2.75rem",
                            "flex_shrink": 0,
                            "padding": "0.5rem 0.9rem",
                            "border": f"1px solid {_VAR_BORDE_FUERTE}",
                            "border_radius": "8px",
                            "background_color": _VAR_SUPERFICIE,
                            "color": _VAR_TEXTO_PRINCIPAL,
                            "font_family": "inherit",
                            "font_size": "0.875rem",
                            "font_weight": "600",
                            "cursor": "pointer",
                        },
                    )
                ),
                style={
                    "display": "flex",
                    "align_items": "flex-start",
                    "justify_content": "space-between",
                    "gap": "0.75rem",
                    "width": "100%",
                    "min_width": "0",
                },
            ),
            rx.dialog.description(
                "Indica la cantidad consumida en la unidad del registro.",
                style={
                    "margin": "0 0 0.5rem",
                    "color": _VAR_TEXTO_SECUNDARIO,
                    "font_size": "0.875rem",
                    "line_height": "1.35",
                    "min_width": "0",
                    "overflow_wrap": "anywhere",
                },
            ),
            rx.el.div(
                rx.el.p(
                    "Registro: " + _elegir(
                        EstadoConsulta.descuento_nombre,
                        EstadoConsulta.descuento_nombre,
                        "Sin dato",
                    ),
                    style={
                        "margin": "0",
                        "color": _VAR_TEXTO_PRINCIPAL,
                        "font_size": "0.875rem",
                        "font_weight": "600",
                        "min_width": "0",
                        "overflow_wrap": "anywhere",
                    },
                ),
                rx.el.p(
                    "Unidad: " + unidad_visible,
                    style={
                        "margin": "0",
                        "color": _VAR_TEXTO_SECUNDARIO,
                        "font_size": "0.8125rem",
                        "min_width": "0",
                        "overflow_wrap": "anywhere",
                    },
                ),
                rx.el.p(
                    "Disponible: " + EstadoConsulta.descuento_disponible_texto,
                    style={
                        "margin": "0",
                        "color": _VAR_TEXTO_SECUNDARIO,
                        "font_size": "0.8125rem",
                        "min_width": "0",
                        "overflow_wrap": "anywhere",
                    },
                ),
                style={
                    "display": "flex",
                    "flex_direction": "column",
                    "gap": "0.2rem",
                    "min_width": "0",
                    "margin_bottom": "0.5rem",
                },
            ),
            rx.el.label(
                "Cantidad a descontar",
                html_for="descuento-cantidad",
                style={
                    "color": _VAR_TEXTO_PRINCIPAL,
                    "font_size": "0.875rem",
                    "font_weight": "600",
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
                    "min_height": "2.75rem",
                    "border": f"1px solid {_VAR_BORDE_FUERTE}",
                    "border_radius": "8px",
                    "padding": "0 0.6rem",
                    "box_sizing": "border-box",
                    "font_size": "0.875rem",
                    "color": _VAR_TEXTO_PRINCIPAL,
                    "background_color": _VAR_SUPERFICIE,
                },
            ),
            error_visible,
            rx.el.div(
                rx.dialog.close(
                    rx.el.button(
                        _TEXTO_BOTON_CANCELAR,
                        type="button",
                        class_name="descuento-boton",
                        custom_attrs={"aria-label": "Cancelar descuento"},
                        style={
                            "min_height": "2.75rem",
                            "min_width": "2.75rem",
                            "padding": "0.5rem 1rem",
                            "border": f"1px solid {_VAR_BORDE_FUERTE}",
                            "border_radius": "8px",
                            "background_color": _VAR_SUPERFICIE,
                            "color": _VAR_TEXTO_PRINCIPAL,
                            "font_family": "inherit",
                            "font_size": "0.875rem",
                            "font_weight": "600",
                            "cursor": "pointer",
                        },
                    )
                ),
                rx.el.button(
                    _TEXTO_BOTON_CONFIRMAR,
                    type="button",
                    class_name="descuento-boton",
                    on_click=EstadoConsulta.aplicar_descuento_ui,
                    custom_attrs={"aria-label": "Confirmar descuento de consumo"},
                    style={
                        "min_height": "2.75rem",
                        "min_width": "2.75rem",
                        "padding": "0.5rem 1.1rem",
                        "border": f"1px solid {_VAR_ACENTO}",
                        "border_radius": "8px",
                        "background_color": _VAR_ACENTO,
                        "color": _VAR_TEXTO_SOBRE_ACENTO,
                        "font_family": "inherit",
                        "font_size": "0.875rem",
                        "font_weight": "600",
                        "cursor": "pointer",
                    },
                ),
                style={
                    "display": "flex",
                    "justify_content": "flex-end",
                    "align_items": "center",
                    "gap": "0.5rem",
                    "flex_wrap": "wrap",
                    "width": "100%",
                    "min_width": "0",
                    "margin_top": "0.25rem",
                },
            ),
            custom_attrs={
                "role": "dialog",
                "aria-modal": "true",
                "aria-label": "Descontar consumo",
            },
            style={
                "width": "min(92vw, 30rem)",
                "max_width": "92vw",
                "min_width": "0",
                "max_height": "85vh",
                "overflow_y": "auto",
                "overflow_x": "hidden",
                "overflow_wrap": "anywhere",
                "box_sizing": "border-box",
                "padding": "1rem",
                "display": "flex",
                "flex_direction": "column",
                "gap": "0.5rem",
                "border": f"1px solid {_VAR_BORDE}",
                "border_radius": "10px",
                "background_color": _VAR_SUPERFICIE,
                "color": _VAR_TEXTO_PRINCIPAL,
            },
        ),
        open=EstadoConsulta.descuento_abierto,
        on_open_change=EstadoConsulta.cancelar_descuento,
    )
