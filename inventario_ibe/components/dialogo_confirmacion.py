"""Diálogo modal de confirmación segura (RF-16).

Componente reutilizable y aislado basado en `rx.alert_dialog` de Radix Themes:
exige una acción explícita antes de confirmar, con un botón de cancelación
secundario y un botón de confirmación primario con tratamiento de peligro
(relleno rojo), Escape y clic fuera cancelan sin cambios. Usa variables CSS de
la paleta de tema con reserva clara, foco visible y áreas táctiles de 44×44 px.
"""

from __future__ import annotations

from typing import Any

import reflex as rx

#: Textos visibles y accesibles en español (RNF-5).
TEXTO_CONFIRMAR_POR_DEFECTO = "Eliminar"
TEXTO_CANCELAR_POR_DEFECTO = "Cancelar"

# Variables CSS de la paleta de tema con reserva clara (RNF-4).
_VAR_SUPERFICIE = "var(--tema-superficie, #F8FAFC)"
_VAR_TEXTO_PRINCIPAL = "var(--tema-texto-principal, #0F172A)"
_VAR_TEXTO_SECUNDARIO = "var(--tema-texto-secundario, #475569)"
_VAR_BORDE = "var(--tema-borde, #7C8AA0)"
_VAR_BORDE_FUERTE = "var(--tema-borde-fuerte, #56657A)"
_VAR_ANILLO_FOCO = "var(--tema-anillo-foco, #1D4E89)"
_VAR_TEXTO_SOBRE_ACENTO = "var(--tema-texto-sobre-acento, #F8FAFC)"
_VAR_ERROR_FONDO = "var(--tema-alerta-rojo-fondo, #FEE2E2)"
_VAR_ERROR_BORDE = "var(--tema-alerta-rojo-borde, #B91C1C)"
_VAR_ERROR_TEXTO = "var(--tema-alerta-rojo-texto, #7F1D1D)"

ESTILOS_DIALOGO_CONFIRMACION = """
.rt-BaseDialogOverlay.rt-AlertDialogOverlay::before,
.rt-BaseDialogOverlay.rt-DialogOverlay::before {
  background-color: var(--tema-overlay, rgba(15, 23, 42, 0.45));
}
.dialogo-confirmacion-boton:focus-visible {
  outline: 2px solid var(--tema-anillo-foco, #1D4E89);
  outline-offset: 2px;
}
"""


def _elegir(condicion: Any, verdadero: Any, falso: Any) -> Any:
    if isinstance(condicion, rx.Var):
        return rx.cond(condicion, verdadero, falso)
    return verdadero if bool(condicion) else falso


def dialogo_confirmacion(
    abierto: Any,
    titulo: str,
    mensaje: Any,
    on_confirmar: Any,
    on_cancelar: Any,
    *,
    error: Any = None,
    texto_confirmar: str = TEXTO_CONFIRMAR_POR_DEFECTO,
    texto_cancelar: str = TEXTO_CANCELAR_POR_DEFECTO,
    etiqueta_confirmar: str = "Confirmar eliminación",
    etiqueta_cancelar: str = "Cancelar eliminación",
) -> rx.Component:
    """Diálogo de confirmación con `rx.alert_dialog` (RF-16).

    Args:
        abierto: Booleano o `Var` que controla la apertura del diálogo.
        titulo: Título visible y nombre accesible del diálogo.
        mensaje: Texto explicativo que nombra el registro y advierte que la
            eliminación es definitiva.
        on_confirmar: Handler de la acción destructiva confirmada.
        on_cancelar: Handler de cancelación/Escape/clic fuera.
        error: Mensaje opcional en español si la operación falla.
        texto_confirmar: Rótulo del botón de confirmación.
        texto_cancelar: Rótulo del botón de cancelación.
        etiqueta_confirmar / etiqueta_cancelar: Nombres accesibles de los botones.
    """
    error_visible = _elegir(
        error,
        rx.el.p(
            error,
            role="alert",
            style={
                "margin": "0",
                "padding": "var(--tema-espaciado-8, 8px) var(--tema-espaciado-12, 12px)",
                "color": _VAR_ERROR_TEXTO,
                "background_color": _VAR_ERROR_FONDO,
                "border": f"1px solid {_VAR_ERROR_BORDE}",
                "border_radius": "var(--tema-radio-control, 6px)",
                "font_size": "var(--tema-texto-nivel-3, 14px)",
                "font_weight": "var(--tema-peso-medio, 500)",
                "min_width": "0",
                "overflow_wrap": "anywhere",
            },
        ),
        rx.fragment(),
    )

    return rx.alert_dialog.root(
        rx.alert_dialog.content(
            rx.el.style(ESTILOS_DIALOGO_CONFIRMACION),
            rx.alert_dialog.title(
                titulo,
                style={
                    "margin": "0",
                    "color": _VAR_TEXTO_PRINCIPAL,
                    "font_size": "var(--tema-texto-nivel-1, 22px)",
                    "font_weight": "var(--tema-peso-semi, 600)",
                    "letter_spacing": "-0.02em",
                    "line_height": "1.3",
                    "min_width": "0",
                    "overflow_wrap": "anywhere",
                },
            ),
            rx.alert_dialog.description(
                mensaje,
                style={
                    "margin": "var(--tema-espaciado-8, 8px) 0 0",
                    "color": _VAR_TEXTO_SECUNDARIO,
                    "font_size": "var(--tema-texto-nivel-3, 14px)",
                    "line_height": "1.4",
                    "min_width": "0",
                    "overflow_wrap": "anywhere",
                },
            ),
            error_visible,
            rx.el.div(
                rx.alert_dialog.cancel(
                    rx.el.button(
                        texto_cancelar,
                        type="button",
                        class_name="dialogo-confirmacion-boton",
                        custom_attrs={"aria-label": etiqueta_cancelar},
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
                    )
                ),
                rx.alert_dialog.action(
                    rx.el.button(
                        texto_confirmar,
                        type="button",
                        class_name="dialogo-confirmacion-boton",
                        on_click=on_confirmar,
                        custom_attrs={"aria-label": etiqueta_confirmar},
                        style={
                            "min_height": "var(--tema-altura-control-escritorio, 36px)",
                            "min_width": "2.75rem",
                            "padding": "var(--tema-espaciado-8, 8px) var(--tema-espaciado-16, 16px)",
                            "border": f"1px solid {_VAR_ERROR_BORDE}",
                            "border_radius": "var(--tema-radio-control, 6px)",
                            "background_color": _VAR_ERROR_BORDE,
                            "color": _VAR_TEXTO_SOBRE_ACENTO,
                            "font_family": "inherit",
                            "font_size": "var(--tema-texto-nivel-3, 14px)",
                            "font_weight": "var(--tema-peso-medio, 500)",
                            "cursor": "pointer",
                        },
                    )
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
            custom_attrs={
                "role": "alertdialog",
                "aria-modal": "true",
                "aria-label": titulo,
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
                "padding": "var(--tema-espaciado-16, 16px)",
                "display": "flex",
                "flex_direction": "column",
                "gap": "var(--tema-espaciado-12, 12px)",
                "border": f"1px solid {_VAR_BORDE}",
                "border_radius": "var(--tema-radio-control, 6px)",
                "background_color": _VAR_SUPERFICIE,
                "color": _VAR_TEXTO_PRINCIPAL,
            },
        ),
        open=abierto,
        on_open_change=on_cancelar,
    )
