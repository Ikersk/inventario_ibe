"""Diálogo modal de confirmación segura (RF-16).

Componente reutilizable y aislado basado en `rx.alert_dialog` de Radix Themes:
exige una acción explícita antes de confirmar, con un botón de cancelación
secundario y un botón de confirmación primario con tratamiento de peligro
(relleno rojo), Escape y clic fuera cancelan sin cambios. Usa variables CSS de
la paleta de tema con reserva clara, foco visible y áreas táctiles de 44×44 px.
"""

from __future__ import annotations

import json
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
@media (max-width: 768px) {
  .dialogo-confirmacion-boton {
    min-height: var(--tema-altura-control-movil, 44px) !important;
  }
}
"""


#: Guardan y devuelven el foco al control que abrió el diálogo (RF-8, RNF-4).
#: Radix no conoce el disparador cuando la apertura se controla desde el estado.
#: Se ignora `body` como origen y, si el elemento capturado ya no está en el
#: DOM (por ejemplo, un botón de un popover que se desmonta al abrir el
#: diálogo), se usa el selector de respaldo recibido, como el chip de
#: responsable.
_JS_GUARDAR_FOCO_DIALOGO = (
    "(() => {"
    " const el = document.activeElement;"
    " window.__focoPrevioDialogo ="
    " (el && el !== document.body) ? el : null;"
    "})()"
)


def _js_devolver_foco(foco_respaldo: str = "") -> str:
    """Devuelve el foco al origen capturado o al selector de respaldo (RNF-4).

    Solo devuelve al origen si sigue en el DOM y es distinto de `body`; si no,
    enfoca el primer elemento visible que coincida con el selector de respaldo.
    """
    selector = json.dumps(foco_respaldo) if foco_respaldo else "null"
    return (
        "setTimeout(() => {"
        " const el = window.__focoPrevioDialogo;"
        " window.__focoPrevioDialogo = null;"
        " if (el && el !== document.body && document.contains(el)"
        " && typeof el.focus === 'function') {"
        "   el.focus();"
        "   if (document.activeElement === el) { return; }"
        " }"
        f" const respaldo = {selector};"
        " if (!respaldo) { return; }"
        " const nodos = document.querySelectorAll(respaldo);"
        " for (let i = 0; i < nodos.length; i += 1) {"
        "   const nodo = nodos[i];"
        "   if (nodo && nodo.getBoundingClientRect().width > 0) {"
        "     nodo.focus();"
        "     return;"
        "   }"
        " }"
        "}, 60);"
    )


def _elegir(condicion: Any, verdadero: Any, falso: Any) -> Any:
    if isinstance(condicion, rx.Var):
        return rx.cond(condicion, verdadero, falso)
    return verdadero if bool(condicion) else falso


def _accion_confirmar(on_confirmar: Any) -> Any:
    """Evita que Radix cierre el diálogo antes de validar en el servidor (RF-8).

    El botón de confirmación vive dentro de `rx.alert_dialog.action`, que
    cierra el diálogo al hacer clic. Detener la propagación permite que el
    estado mantenga el diálogo abierto y anuncie el error de validación; el
    propio estado lo cierra cuando la operación termina correctamente.
    """
    if hasattr(on_confirmar, "stop_propagation"):
        return on_confirmar.stop_propagation
    return on_confirmar


def dialogo_confirmacion(
    abierto: Any,
    titulo: str,
    mensaje: Any,
    on_confirmar: Any,
    on_cancelar: Any,
    *,
    error: Any = None,
    contenido: Any = None,
    texto_confirmar: str = TEXTO_CONFIRMAR_POR_DEFECTO,
    texto_cancelar: str = TEXTO_CANCELAR_POR_DEFECTO,
    etiqueta_confirmar: str = "Confirmar eliminación",
    etiqueta_cancelar: str = "Cancelar eliminación",
    foco_respaldo: str = "",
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
        contenido: Nodo opcional insertado entre la descripción y el error
            (por ejemplo, campos y valores de los diálogos de gestión).
        texto_confirmar: Rótulo del botón de confirmación.
        texto_cancelar: Rótulo del botón de cancelación.
        etiqueta_confirmar / etiqueta_cancelar: Nombres accesibles de los botones.
        foco_respaldo: Selector CSS opcional al que devolver el foco cuando el
            control que abrió el diálogo ya no está en el DOM.
    """
    contenido_visible = rx.fragment() if contenido is None else contenido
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
            contenido_visible,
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
                        on_click=_accion_confirmar(on_confirmar),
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
            on_open_auto_focus=rx.call_script(_JS_GUARDAR_FOCO_DIALOGO),
            on_close_auto_focus=rx.call_script(_js_devolver_foco(foco_respaldo)),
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
