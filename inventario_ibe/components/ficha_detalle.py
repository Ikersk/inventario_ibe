"""Ficha de detalle modal accesible con secciones (RF-7, RF-8, RF-9, RF-11, RF-38 a RF-42).

Componente desacoplado del inventario: recibe una lista de secciones
`{titulo, bloques: [(etiqueta, valor), …]}` ya formateada, el modo activo
(`detalle`, `editar` o `descontar`), el estado de apertura y los handlers. Usa
`rx.dialog` (Radix Dialog modal) para obtener `role="dialog"`, foco inicial
dentro del contenido, foco atrapado mientras está abierto y cierre con Escape
o clic fuera. El foco se devuelve a la fila que abrió la ficha mediante
`on_close_auto_focus`. La alerta de stock se muestra como insignia dentro de la
sección «Stock y ubicación»; las tres acciones de la ficha usan variantes
neutras y el peligro solo aparece en la confirmación de eliminación.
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
_TEMA_ANILLO_FOCO = "var(--tema-anillo-foco, #1D4ED8)"

#: Rótulo de la sección que contiene la alerta de stock (RF-8, RF-10).
_TITULO_STOCK_UBICACION = "Stock y ubicación"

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


def _elegir(condicion: Any, verdadero: Any, falso: Any) -> Any:
    if isinstance(condicion, rx.Var):
        return rx.cond(condicion, verdadero, falso)
    return verdadero if bool(condicion) else falso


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
    """Un bloque etiqueta/valor dentro de su sección (RF-8, RF-39, RF-40)."""
    return rx.el.div(
        rx.el.dt(
            bloque[0],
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
            bloque[1],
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
            "padding": "0.4rem 0",
            "overflow_wrap": "anywhere",
        },
    )


def _seccion_detalle(seccion: Any, alerta: Any) -> rx.Component:
    """Sección de la ficha con rótulo y, si procede, la alerta de stock (RF-8)."""
    contenido_alerta = (
        _elegir(
            seccion["titulo"] == _TITULO_STOCK_UBICACION,
            alerta_stock(alerta),
            rx.fragment(),
        )
        if alerta is not None
        else rx.fragment()
    )
    return rx.el.section(
        rx.el.h3(
            seccion["titulo"],
            style={
                "margin": "0",
                "color": _TEMA_TEXTO_PRINCIPAL,
                "font_size": "0.875rem",
                "font_weight": "700",
                "line_height": "1.3",
                "min_width": "0",
                "overflow_wrap": "anywhere",
            },
        ),
        contenido_alerta,
        rx.el.dl(
            rx.foreach(seccion["bloques"], _bloque_detalle),
            style={
                "display": "grid",
                "grid_template_columns": "repeat(auto-fit, minmax(min(100%, 13rem), 1fr))",
                "column_gap": "1rem",
                "margin": "0",
                "width": "100%",
                "min_width": "0",
            },
        ),
        style={
            "display": "flex",
            "flex_direction": "column",
            "gap": "0.35rem",
            "min_width": "0",
            "padding": "0.75rem 0",
            "border_bottom": f"1px solid {_TEMA_BORDE}",
        },
    )


def _boton_accion(
    texto: str,
    *,
    class_name: str,
    etiqueta: str,
    on_click: Any,
) -> rx.Component:
    """Botón neutro de acción de la ficha, sin acento ni color de peligro (RF-2, RF-11)."""
    return rx.el.button(
        texto,
        type="button",
        class_name=class_name,
        on_click=on_click,
        custom_attrs={"aria-label": etiqueta},
        style={
            "min_height": "2.75rem",
            "min_width": "2.75rem",
            "padding": "0.5rem 1rem",
            "border": f"1px solid {_TEMA_BORDE_FUERTE}",
            "border_radius": "8px",
            "background_color": _TEMA_SUPERFICIE,
            "color": _TEMA_TEXTO_PRINCIPAL,
            "font_family": "inherit",
            "font_size": "0.875rem",
            "font_weight": "600",
            "cursor": "pointer",
        },
    )


def ficha_detalle(
    abierta: Any,
    modo: Any = "detalle",
    secciones: Any = None,
    *,
    titulo: Any,
    etiqueta_accesible: Any,
    on_open_change: Any,
    id_foco: Any = None,
    alerta: Any = None,
    contenido_editar: Any = None,
    contenido_descontar: Any = None,
    on_editar: Any = None,
    on_descontar: Any = None,
    on_eliminar: Any = None,
    texto_cerrar: str = "Cerrar",
    texto_descontar: str = "Descontar consumo",
    texto_editar: str = "Editar",
    texto_eliminar: str = "Eliminar",
) -> rx.Component:
    """Ficha modal accesible por secciones y modos (RF-7, RF-8, RF-9, RF-11).

    Args:
        abierta: Booleano o `Var` que controla la apertura del diálogo.
        modo: `"detalle"`, `"editar"` o `"descontar"` (texto o `Var`).
        secciones: Lista de secciones `{titulo, bloques: [(etiqueta, valor)]}`.
        titulo: Título visible del diálogo.
        etiqueta_accesible: Valor de `aria-label` para el diálogo; cambia por modo.
        on_open_change: Handler del cambio de apertura (Escape, clic fuera o
            cierre del diálogo).
        id_foco: Identificador DOM de la fila que abrió la ficha; si se indica,
            al cerrarse se devuelve el foco a ese elemento.
        alerta: Estado de alerta de stock (`"stock_bajo"`, `"agotado"` o `None`).
        contenido_editar: Contenido alternativo del modo edición en la misma raíz.
        contenido_descontar: Contenido alternativo del modo descuento.
        on_editar: Handler opcional del botón «Editar».
        on_descontar: Handler opcional del botón «Descontar consumo».
        on_eliminar: Handler opcional del botón «Eliminar».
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
            _boton_accion(
                texto_descontar,
                class_name="ficha-descontar",
                etiqueta="Descontar consumo del reactivo",
                on_click=on_descontar,
            )
        )
    if on_editar is not None:
        acciones.append(
            _boton_accion(
                texto_editar,
                class_name="ficha-editar",
                etiqueta="Editar registro",
                on_click=on_editar,
            )
        )
    if on_eliminar is not None:
        acciones.append(
            _boton_accion(
                texto_eliminar,
                class_name="ficha-eliminar",
                etiqueta="Eliminar registro",
                on_click=on_eliminar,
            )
        )

    def _seccion_con_alerta(seccion: Any) -> rx.Component:
        return _seccion_detalle(seccion, alerta)

    cuerpo_detalle = rx.el.div(
        (
            rx.foreach(secciones, _seccion_con_alerta)
            if secciones is not None
            else rx.fragment()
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
        style={
            "display": "flex",
            "flex_direction": "column",
            "min_width": "0",
            "width": "100%",
        },
    )

    cuerpo = cuerpo_detalle
    if isinstance(modo, rx.Var):
        if contenido_editar is not None and contenido_descontar is not None:
            cuerpo = rx.cond(
                modo == "editar",
                contenido_editar,
                rx.cond(modo == "descontar", contenido_descontar, cuerpo_detalle),
            )
        elif contenido_editar is not None:
            cuerpo = rx.cond(modo == "editar", contenido_editar, cuerpo_detalle)
        elif contenido_descontar is not None:
            cuerpo = rx.cond(modo == "descontar", contenido_descontar, cuerpo_detalle)
    elif modo == "editar" and contenido_editar is not None:
        cuerpo = contenido_editar
    elif modo == "descontar" and contenido_descontar is not None:
        cuerpo = contenido_descontar

    return rx.dialog.root(
        rx.dialog.content(
            rx.el.style(ESTILOS_FICHA),
            rx.el.div(
                rx.dialog.title(
                    titulo,
                    custom_attrs={
                        "id": "ficha-titulo",
                        "tab_index": 0,
                    },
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
            cuerpo,
            **props_contenido,
        ),
        open=abierta,
        on_open_change=on_open_change,
    )
