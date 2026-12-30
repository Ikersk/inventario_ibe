"""Ficha de detalle modal accesible (RF-38 a RF-42).

Componente desacoplado del inventario: recibe una lista de bloques
`{etiqueta, valor}` ya formateada, el estado de apertura y los handlers. Usa
`rx.dialog` (Radix Dialog modal) para obtener `role="dialog"`, foco inicial
dentro del contenido, foco atrapado mientras está abierto y cierre con Escape
o clic fuera. El foco se devuelve a la fila que abrió la ficha mediante
`on_close_auto_focus`.
"""

from __future__ import annotations

from typing import Any

import reflex as rx

# Tokens de la paleta de tema con reserva clara (RF-19, RF-20, RF-21).
_TEMA_SUPERFICIE = "var(--tema-superficie, #FFFFFF)"
_TEMA_TEXTO_PRINCIPAL = "var(--tema-texto-principal, #111827)"
_TEMA_TEXTO_SECUNDARIO = "var(--tema-texto-secundario, #4B5563)"
_TEMA_BORDE = "var(--tema-borde, #D1D5DB)"
_TEMA_BORDE_FUERTE = "var(--tema-borde-fuerte, #6B7280)"
_TEMA_ANILLO_FOCO = "var(--tema-anillo-foco, #1D4ED8)"

#: Reglas de foco y overlay de la ficha modal (RF-20, RNF-4).
ESTILOS_FICHA = """
.rt-BaseDialogOverlay.rt-DialogOverlay::before {
  background-color: var(--tema-overlay, rgba(17, 24, 39, 0.45));
}
.ficha-cerrar:focus-visible {
  outline: 2px solid var(--tema-anillo-foco, #1D4ED8);
  outline-offset: 2px;
}
"""


def _script_foco_fila(id_foco: Any) -> Any:
    """Script cliente que devuelve el foco a la fila origen (RF-42)."""
    if isinstance(id_foco, rx.Var):
        return (
            "var fila = document.getElementById('"
            + id_foco.to(str)
            + "'); if (fila) { fila.focus(); }"
        )
    return (
        "var fila = document.getElementById('"
        + str(id_foco)
        + "'); if (fila) { fila.focus(); }"
    )


def _bloque_detalle(bloque: Any) -> rx.Component:
    """Un bloque etiqueta/valor de la ficha en orden (RF-39, RF-40)."""
    return rx.el.div(
        rx.el.dt(
            bloque["etiqueta"],
            style={
                "margin": "0",
                "color": _TEMA_TEXTO_SECUNDARIO,
                "font_size": "0.75rem",
                "font_weight": "600",
                "line_height": "1.25",
                "min_width": "0",
                "overflow_wrap": "anywhere",
            },
        ),
        rx.el.dd(
            bloque["valor"],
            style={
                "margin": "0",
                "color": _TEMA_TEXTO_PRINCIPAL,
                "font_size": "0.9375rem",
                "font_weight": "500",
                "line_height": "1.35",
                "min_width": "0",
                "overflow_wrap": "anywhere",
                "word_break": "break-word",
            },
        ),
        style={
            "display": "flex",
            "flex_direction": "column",
            "gap": "0.15rem",
            "min_width": "0",
            "padding": "0.5rem 0",
            "border_bottom": f"1px solid {_TEMA_BORDE}",
            "overflow_wrap": "anywhere",
        },
    )


def ficha_detalle(
    abierta: Any,
    bloques: Any,
    *,
    titulo: Any,
    etiqueta_accesible: Any,
    descripcion: str,
    on_open_change: Any,
    id_foco: Any = None,
    texto_cerrar: str = "Cerrar",
) -> rx.Component:
    """Ficha modal accesible con bloques primitivos en orden (RF-38 a RF-42).

    Args:
        abierta: Booleano o `Var` que controla la apertura del diálogo.
        bloques: Lista de diccionarios `{etiqueta, valor}` a mostrar en orden.
        titulo: Título visible del diálogo.
        etiqueta_accesible: Valor de `aria-label` para el diálogo (nombre o
            título del registro).
        descripcion: Texto descriptivo del diálogo en español.
        on_open_change: Handler del cambio de apertura (Escape, clic fuera o
            cierre del diálogo).
        id_foco: Identificador DOM de la fila que abrió la ficha; si se indica,
            al cerrarse se devuelve el foco a ese elemento.
        texto_cerrar: Rótulo visible del botón de cierre.
    """
    props_contenido: dict[str, Any] = {
        "custom_attrs": {
            "role": "dialog",
            "aria-modal": "true",
            "aria-label": etiqueta_accesible,
        },
        "style": {
            "width": "min(90vw, 40rem)",
            "max_width": "90vw",
            "min_width": "0",
            "max_height": "85vh",
            "overflow_y": "auto",
            "overflow_x": "hidden",
            "overflow_wrap": "anywhere",
            "box_sizing": "border-box",
            "padding": "1rem",
            "border": "1px solid",
            "border_color": _TEMA_BORDE,
            "background_color": _TEMA_SUPERFICIE,
            "color": _TEMA_TEXTO_PRINCIPAL,
        },
    }
    if id_foco is not None:
        props_contenido["on_close_auto_focus"] = rx.call_script(
            _script_foco_fila(id_foco)
        )

    return rx.dialog.root(
        rx.dialog.content(
            rx.el.style(ESTILOS_FICHA),
            rx.el.div(
                rx.dialog.title(
                    titulo,
                    style={
                        "margin": "0",
                        "color": _TEMA_TEXTO_PRINCIPAL,
                        "font_size": "1.0625rem",
                        "font_weight": "700",
                        "line_height": "1.3",
                        "min_width": "0",
                        "overflow_wrap": "anywhere",
                    },
                ),
                rx.dialog.close(
                    rx.el.button(
                        texto_cerrar,
                        type="button",
                        class_name="ficha-cerrar",
                        custom_attrs={"aria-label": "Cerrar ficha de detalle"},
                        style={
                            "min_height": "2.75rem",
                            "min_width": "2.75rem",
                            "flex_shrink": 0,
                            "padding": "0.5rem 0.9rem",
                            "border": "1px solid",
                            "border_color": _TEMA_BORDE_FUERTE,
                            "border_radius": "8px",
                            "background_color": _TEMA_SUPERFICIE,
                            "color": _TEMA_TEXTO_PRINCIPAL,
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
                    "margin_bottom": "0.25rem",
                },
            ),
            rx.dialog.description(
                descripcion,
                style={
                    "margin": "0 0 0.75rem",
                    "color": _TEMA_TEXTO_SECUNDARIO,
                    "font_size": "0.875rem",
                    "line_height": "1.35",
                    "min_width": "0",
                    "overflow_wrap": "anywhere",
                },
            ),
            rx.el.dl(
                rx.foreach(bloques, _bloque_detalle),
                style={
                    "display": "grid",
                    "grid_template_columns": "repeat(auto-fit, minmax(min(100%, 13rem), 1fr))",
                    "column_gap": "1rem",
                    "margin": "0",
                    "width": "100%",
                    "min_width": "0",
                },
            ),
            **props_contenido,
        ),
        open=abierta,
        on_open_change=on_open_change,
    )
