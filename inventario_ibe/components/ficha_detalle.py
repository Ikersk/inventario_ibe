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

from inventario_ibe.components.alerta_stock import alerta_stock

# Tokens de la paleta de tema con reserva clara (RF-19, RF-20, RF-21).
_TEMA_SUPERFICIE = "var(--tema-superficie, #FFFFFF)"
_TEMA_TEXTO_PRINCIPAL = "var(--tema-texto-principal, #111827)"
_TEMA_TEXTO_SECUNDARIO = "var(--tema-texto-secundario, #4B5563)"
_TEMA_BORDE = "var(--tema-borde, #D1D5DB)"
_TEMA_BORDE_FUERTE = "var(--tema-borde-fuerte, #6B7280)"
_TEMA_ACENTO = "var(--tema-acento, #1D4ED8)"
_TEMA_ACENTO_FUERTE = "var(--tema-acento-fuerte, #1E3A8A)"
_TEMA_ACENTO_SUAVE = "var(--tema-acento-suave, #DBEAFE)"
_TEMA_TEXTO_SOBRE_ACENTO = "var(--tema-texto-sobre-acento, #FFFFFF)"
_TEMA_ANILLO_FOCO = "var(--tema-anillo-foco, #1D4ED8)"
_TEMA_ERROR_FONDO = "var(--tema-alerta-rojo-fondo, #FEE2E2)"
_TEMA_ERROR_BORDE = "var(--tema-alerta-rojo-borde, #B91C1C)"
_TEMA_ERROR_TEXTO = "var(--tema-alerta-rojo-texto, #7F1D1D)"

#: Reglas de foco y overlay de la ficha modal (RF-20, RNF-4).
ESTILOS_FICHA = """
.rt-BaseDialogOverlay.rt-DialogOverlay::before {
  background-color: var(--tema-overlay, rgba(17, 24, 39, 0.45));
}
.ficha-cerrar:focus-visible,
.ficha-descontar:focus-visible,
.ficha-editar:focus-visible,
.ficha-eliminar:focus-visible {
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
    alerta: Any = None,
    on_descontar: Any = None,
    on_editar: Any = None,
    on_eliminar: Any = None,
    texto_cerrar: str = "Cerrar",
    texto_descontar: str = "Descontar consumo",
    texto_editar: str = "Editar",
    texto_eliminar: str = "Eliminar",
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
        alerta: Estado de alerta de stock (`"stock_bajo"`, `"agotado"` o `None`).
        on_descontar: Handler opcional del botón «Descontar consumo» (RF-17).
        on_editar: Handler opcional del botón «Editar» (RF-15).
        on_eliminar: Handler opcional del botón «Eliminar» (RF-16).
        texto_cerrar: Rótulo visible del botón de cierre.
        texto_descontar: Rótulo visible del botón de descuento.
        texto_editar: Rótulo visible del botón de edición.
        texto_eliminar: Rótulo visible del botón de eliminación.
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

    acciones: list[rx.Component] = []
    if on_descontar is not None:
        acciones.append(
            rx.el.button(
                texto_descontar,
                type="button",
                class_name="ficha-descontar",
                on_click=on_descontar,
                custom_attrs={"aria-label": "Descontar consumo del reactivo"},
                style={
                    "min_height": "2.75rem",
                    "min_width": "2.75rem",
                    "padding": "0.5rem 1rem",
                    "border": f"1px solid {_TEMA_ACENTO}",
                    "border_radius": "8px",
                    "background_color": _TEMA_ACENTO_SUAVE,
                    "color": _TEMA_ACENTO_FUERTE,
                    "font_family": "inherit",
                    "font_size": "0.875rem",
                    "font_weight": "600",
                    "cursor": "pointer",
                },
            )
        )
    if on_editar is not None:
        acciones.append(
            rx.el.button(
                texto_editar,
                type="button",
                class_name="ficha-editar",
                on_click=on_editar,
                custom_attrs={"aria-label": "Editar registro"},
                style={
                    "min_height": "2.75rem",
                    "min_width": "2.75rem",
                    "padding": "0.5rem 1rem",
                    "border": f"1px solid {_TEMA_ACENTO}",
                    "border_radius": "8px",
                    "background_color": _TEMA_ACENTO,
                    "color": _TEMA_TEXTO_SOBRE_ACENTO,
                    "font_family": "inherit",
                    "font_size": "0.875rem",
                    "font_weight": "600",
                    "cursor": "pointer",
                },
            )
        )
    if on_eliminar is not None:
        acciones.append(
            rx.el.button(
                texto_eliminar,
                type="button",
                class_name="ficha-eliminar",
                on_click=on_eliminar,
                custom_attrs={"aria-label": "Eliminar registro"},
                style={
                    "min_height": "2.75rem",
                    "min_width": "2.75rem",
                    "padding": "0.5rem 1rem",
                    "border": f"1px solid {_TEMA_ERROR_BORDE}",
                    "border_radius": "8px",
                    "background_color": _TEMA_ERROR_FONDO,
                    "color": _TEMA_ERROR_TEXTO,
                    "font_family": "inherit",
                    "font_size": "0.875rem",
                    "font_weight": "700",
                    "cursor": "pointer",
                },
            )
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
            *(
                [
                    rx.el.div(
                        alerta_stock(alerta),
                        style={
                            "display": "flex",
                            "justify_content": "flex-start",
                            "width": "100%",
                            "min_width": "0",
                            "margin_bottom": "0.5rem",
                        },
                    )
                ]
                if alerta is not None
                else []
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
            *(
                [
                    rx.el.div(
                        *acciones,
                        style={
                            "display": "flex",
                            "justify_content": "flex-end",
                            "align_items": "center",
                            "gap": "0.5rem",
                            "flex_wrap": "wrap",
                            "width": "100%",
                            "min_width": "0",
                            "margin_top": "0.75rem",
                        },
                    )
                ]
                if acciones
                else []
            ),
            **props_contenido,
        ),
        open=abierta,
        on_open_change=on_open_change,
    )
