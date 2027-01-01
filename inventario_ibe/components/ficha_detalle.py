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
from inventario_ibe.components.nfpa_badge import nfpa_badge

# Tokens de la paleta de tema con reserva clara (RF-19, RF-20, RF-21).
_TEMA_SUPERFICIE = "var(--tema-superficie, #F8FAFC)"
_TEMA_TEXTO_PRINCIPAL = "var(--tema-texto-principal, #0F172A)"
_TEMA_TEXTO_SECUNDARIO = "var(--tema-texto-secundario, #475569)"
_TEMA_BORDE = "var(--tema-borde, #7C8AA0)"
_TEMA_BORDE_FUERTE = "var(--tema-borde-fuerte, #56657A)"
_TEMA_ANILLO_FOCO = "var(--tema-anillo-foco, #1D4E89)"
_TEMA_FUENTE_MONO = (
    'var(--tema-fuente-mono, "JetBrains Mono", ui-monospace, '
    "SFMono-Regular, Menlo, Consolas, monospace)"
)

#: Rótulo de la sección que contiene la alerta de stock (RF-8, RF-10).
_TITULO_STOCK_UBICACION = "Stock y ubicación"

#: Etiquetas cuyo valor literal se muestra en monoespaciada (RF-6).
_ETIQUETAS_MONO = ("Fórmula", "Etiqueta", "Código")

#: Reglas de foco, overlay, resumen y cuadrícula de la ficha (RF-20, RF-28 a RF-30).
ESTILOS_FICHA = """
.rt-BaseDialogOverlay.rt-DialogOverlay::before {
  background-color: var(--tema-overlay, rgba(15, 23, 42, 0.45));
}
.ficha-cerrar:focus-visible,
.ficha-descontar:focus-visible,
.ficha-editar:focus-visible,
.ficha-eliminar:focus-visible {
  outline: 2px solid var(--tema-anillo-foco, #1D4E89);
  outline-offset: 2px;
}
.ficha-resumen {
  display: flex;
  flex-direction: column;
  gap: var(--tema-espaciado-12, 12px);
  width: 100%;
  min-width: 0;
  padding-bottom: var(--tema-espaciado-12, 12px);
}
.ficha-cuadricula {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  column-gap: var(--tema-espaciado-24, 24px);
  row-gap: var(--tema-espaciado-8, 8px);
  margin: 0;
  width: 100%;
  min-width: 0;
}
.ficha-bloque {
  border-bottom: 1px solid var(--tema-borde, #7C8AA0);
  padding: var(--tema-espaciado-8, 8px) 0;
  min-width: 0;
}
.ficha-seccion {
  border: 0;
  background-color: transparent;
}
.ficha-aviso-responsable:focus-visible {
  outline: 2px solid var(--tema-anillo-foco, #1D4E89);
  outline-offset: 2px;
}
@media (max-width: 768px) {
  .ficha-cuadricula {
    grid-template-columns: minmax(0, 1fr);
  }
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


def _es_etiqueta_mono(etiqueta: Any) -> Any:
    """Indica si el valor literal del bloque va en monoespaciada (RF-6)."""
    if isinstance(etiqueta, rx.Var):
        return (
            (etiqueta == "Fórmula")
            | (etiqueta == "Etiqueta")
            | (etiqueta == "Código")
        )
    return str(etiqueta) in _ETIQUETAS_MONO


def _es_bloque_nfpa(etiqueta: Any) -> Any:
    """Indica si el bloque corresponde al indicador NFPA 704 (RF-26)."""
    if isinstance(etiqueta, rx.Var):
        return etiqueta == "NFPA 704"
    return str(etiqueta) == "NFPA 704"


def _bloque_detalle(
    bloque: Any,
    nfpa_salud: Any = None,
    nfpa_inflamabilidad: Any = None,
    nfpa_reactividad: Any = None,
    nfpa_especifico: Any = None,
) -> rx.Component:
    """Un bloque etiqueta/valor dentro de su sección (RF-8, RF-39, RF-40).

    «Fórmula», «Etiqueta» y «Código» muestran solo su valor literal en
    monoespaciada (RF-6); el bloque «NFPA 704» muestra el indicador uniforme
    de cuatro bloques de 20×20 px (RF-26, RF-27). El resto de valores y todas
    las etiquetas usan la sans-serif del sistema.
    """
    etiqueta = bloque[0]
    valor = bloque[1]
    es_mono = _es_etiqueta_mono(etiqueta)
    contenido_valor = _elegir(
        _es_bloque_nfpa(etiqueta),
        nfpa_badge(
            nfpa_salud,
            nfpa_inflamabilidad,
            nfpa_reactividad,
            nfpa_especifico,
        ),
        rx.el.span(
            valor,
            class_name="ficha-valor",
            style={
                "font_family": _elegir(es_mono, _TEMA_FUENTE_MONO, "inherit"),
                "min_width": "0",
                "overflow_wrap": "anywhere",
                "word_break": "break-word",
            },
        ),
    )
    return rx.el.div(
        rx.el.dt(
            etiqueta,
            style={
                "margin": "0",
                "color": _TEMA_TEXTO_SECUNDARIO,
                "font_size": "var(--tema-texto-nivel-4, 12px)",
                "font_weight": "var(--tema-peso-medio, 500)",
                "line_height": "1.25",
                "min_width": "0",
                "overflow_wrap": "anywhere",
            },
        ),
        rx.el.dd(
            contenido_valor,
            style={
                "margin": "0",
                "color": _TEMA_TEXTO_PRINCIPAL,
                "font_size": "var(--tema-texto-nivel-3, 14px)",
                "font_weight": "var(--tema-peso-medio, 500)",
                "line_height": "1.35",
                "min_width": "0",
                "overflow_wrap": "anywhere",
                "word_break": "break-word",
            },
        ),
        class_name="ficha-bloque",
        style={
            "display": "flex",
            "flex_direction": "column",
            "gap": "var(--tema-espaciado-8, 8px)",
            "min_width": "0",
            "padding": "var(--tema-espaciado-8, 8px) 0",
            "border_bottom": f"1px solid {_TEMA_BORDE}",
            "overflow_wrap": "anywhere",
        },
    )


def _aviso_responsable(aviso: Any) -> rx.Component:
    """Aviso enfocable dentro de la ficha cuando falta responsable (RF-17, RF-20)."""
    return _elegir(
        aviso,
        rx.el.div(
            aviso,
            id="ficha-aviso-responsable",
            role="alert",
            tab_index=0,
            class_name="ficha-aviso-responsable",
            style={
                "padding": "var(--tema-espaciado-8, 8px) var(--tema-espaciado-12, 12px)",
                "border": "1px solid var(--tema-estado-error-borde, #B91C1C)",
                "border_radius": "var(--tema-radio-control, 6px)",
                "background_color": "var(--tema-estado-error-fondo, #FEF2F2)",
                "color": "var(--tema-estado-error-texto, #7F1D1D)",
                "font_size": "var(--tema-texto-nivel-3, 14px)",
                "font_weight": "var(--tema-peso-medio, 500)",
                "min_width": "0",
                "overflow_wrap": "anywhere",
            },
        ),
        rx.fragment(),
    )


def _seccion_detalle(
    seccion: Any,
    alerta: Any,
    nfpa_salud: Any = None,
    nfpa_inflamabilidad: Any = None,
    nfpa_reactividad: Any = None,
    nfpa_especifico: Any = None,
) -> rx.Component:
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
                "font_size": "var(--tema-texto-nivel-4, 12px)",
                "font_weight": "var(--tema-peso-medio, 500)",
                "line_height": "1.3",
                "min_width": "0",
                "overflow_wrap": "anywhere",
            },
        ),
        contenido_alerta,
        rx.el.dl(
            rx.foreach(
                seccion["bloques"],
                lambda bloque: _bloque_detalle(
                    bloque,
                    nfpa_salud,
                    nfpa_inflamabilidad,
                    nfpa_reactividad,
                    nfpa_especifico,
                ),
            ),
            class_name="ficha-cuadricula",
            style={
                "display": "grid",
                "grid_template_columns": "repeat(2, minmax(0, 1fr))",
                "column_gap": "var(--tema-espaciado-24, 24px)",
                "row_gap": "var(--tema-espaciado-8, 8px)",
                "margin": "0",
                "width": "100%",
                "min_width": "0",
            },
        ),
        class_name="ficha-seccion",
        style={
            "display": "flex",
            "flex_direction": "column",
            "gap": "var(--tema-espaciado-8, 8px)",
            "min_width": "0",
            "padding": "var(--tema-espaciado-12, 12px) 0",
        },
    )


def _es_etiqueta_nombre(etiqueta: Any) -> Any:
    if isinstance(etiqueta, rx.Var):
        limpio = etiqueta.to_string(use_json=False).strip()
        return (limpio == "Nombre") | (limpio == "Título")
    return str(etiqueta) in ("Nombre", "Título")


def _item_resumen(item: Any) -> rx.Component:
    """Un dato del resumen rápido con su tipografía y alerta si aplica (RF-28)."""
    es_nombre = _es_etiqueta_nombre(item["etiqueta"])
    insignia = _elegir(
        item["alerta"],
        alerta_stock(item["alerta"]),
        rx.fragment(),
    )
    return rx.el.div(
        rx.el.span(
            item["etiqueta"],
            class_name="ficha-resumen-etiqueta",
            style={
                "color": _TEMA_TEXTO_SECUNDARIO,
                "font_size": "var(--tema-texto-nivel-4, 12px)",
                "font_weight": "var(--tema-peso-medio, 500)",
                "line_height": "1.25",
                "min_width": "0",
                "overflow_wrap": "anywhere",
            },
        ),
        rx.el.div(
            rx.el.span(
                item["valor"],
                class_name="ficha-resumen-valor",
                style={
                    "color": _TEMA_TEXTO_PRINCIPAL,
                    "font_size": _elegir(
                        es_nombre,
                        "var(--tema-texto-nivel-1, 22px)",
                        "var(--tema-texto-nivel-3, 14px)",
                    ),
                    "font_weight": _elegir(
                        es_nombre,
                        "var(--tema-peso-semi, 600)",
                        "var(--tema-peso-medio, 500)",
                    ),
                    "font_family": _elegir(item["mono"], _TEMA_FUENTE_MONO, "inherit"),
                    "letter_spacing": _elegir(es_nombre, "-0.02em", "normal"),
                    "font_variant_numeric": _elegir(
                        item["tabular"], "tabular-nums", "normal"
                    ),
                    "line_height": "1.25",
                    "min_width": "0",
                    "overflow_wrap": "anywhere",
                },
            ),
            insignia,
            style={
                "display": "flex",
                "align_items": "center",
                "flex_wrap": "wrap",
                "gap": "var(--tema-espaciado-8, 8px)",
                "min_width": "0",
            },
        ),
        class_name="ficha-resumen-item",
        style={
            "display": "flex",
            "flex_direction": "column",
            "gap": "var(--tema-espaciado-8, 8px)",
            "min_width": "0",
        },
    )


def _resumen_rapido(resumen: Any) -> rx.Component:
    """Franja inicial de resumen rápido de la ficha (RF-28, RF-29)."""
    return rx.el.div(
        rx.foreach(resumen, _item_resumen),
        class_name="ficha-resumen",
        style={
            "display": "flex",
            "flex_direction": "column",
            "gap": "var(--tema-espaciado-12, 12px)",
            "width": "100%",
            "min_width": "0",
            "padding_bottom": "var(--tema-espaciado-12, 12px)",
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
            "min_height": "var(--tema-altura-control-escritorio, 36px)",
            "min_width": "2.75rem",
            "padding": "var(--tema-espaciado-8, 8px) var(--tema-espaciado-16, 16px)",
            "border": f"1px solid {_TEMA_BORDE_FUERTE}",
            "border_radius": "var(--tema-radio-control, 6px)",
            "background_color": _TEMA_SUPERFICIE,
            "color": _TEMA_TEXTO_PRINCIPAL,
            "font_family": "inherit",
            "font_size": "var(--tema-texto-nivel-3, 14px)",
            "font_weight": "var(--tema-peso-medio, 500)",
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
    resumen: Any = None,
    aviso: Any = None,
    nfpa_salud: Any = None,
    nfpa_inflamabilidad: Any = None,
    nfpa_reactividad: Any = None,
    nfpa_especifico: Any = None,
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
        resumen: Items del resumen rápido devueltos por
            `formato.resumen_rapido_ficha` (nombre, fórmula y stock o título y
            campo secundario).
        aviso: Mensaje opcional en español dentro de la ficha (p. ej. falta de
            responsable al bloquear una escritura), anunciado con `role="alert"`.
        nfpa_salud / nfpa_inflamabilidad / nfpa_reactividad / nfpa_especifico:
            Valores NFPA 704 del registro para el indicador uniforme de la ficha.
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
            "padding": "var(--tema-espaciado-24, 24px)",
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
        return _seccion_detalle(
            seccion,
            alerta,
            nfpa_salud,
            nfpa_inflamabilidad,
            nfpa_reactividad,
            nfpa_especifico,
        )

    cuerpo_detalle = rx.el.div(
        _aviso_responsable(aviso),
        _resumen_rapido(resumen) if resumen is not None else rx.fragment(),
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
                        "gap": "var(--tema-espaciado-8, 8px)",
                        "flex_wrap": "wrap",
                        "width": "100%",
                        "min_width": "0",
                        "margin_top": "var(--tema-espaciado-12, 12px)",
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
                        "font_size": "var(--tema-texto-nivel-1, 22px)",
                        "font_weight": "var(--tema-peso-semi, 600)",
                        "letter_spacing": "-0.02em",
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
                            "min_height": "var(--tema-altura-control-escritorio, 36px)",
                            "min_width": "2.75rem",
                            "flex_shrink": 0,
                            "padding": "var(--tema-espaciado-8, 8px) var(--tema-espaciado-16, 16px)",
                            "border": "1px solid",
                            "border_color": _TEMA_BORDE_FUERTE,
                            "border_radius": "var(--tema-radio-control, 6px)",
                            "background_color": _TEMA_SUPERFICIE,
                            "color": _TEMA_TEXTO_PRINCIPAL,
                            "font_family": "inherit",
                            "font_size": "var(--tema-texto-nivel-3, 14px)",
                            "font_weight": "var(--tema-peso-medio, 500)",
                            "cursor": "pointer",
                        },
                    )
                ),
                style={
                    "display": "flex",
                    "align_items": "flex-start",
                    "justify_content": "space-between",
                    "gap": "var(--tema-espaciado-12, 12px)",
                    "width": "100%",
                    "min_width": "0",
                    "margin_bottom": "var(--tema-espaciado-8, 8px)",
                },
            ),
            cuerpo,
            **props_contenido,
        ),
        open=abierta,
        on_open_change=on_open_change,
    )
