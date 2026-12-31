"""Selector de responsable activo con alta de nombre nuevo (RF-1 a RF-4).

Componente reutilizable y aislado: recibe la lista de responsables, el valor
activo, el texto de entrada, el error y los handlers por argumento; no importa
modelos, estado, datos del inventario ni el módulo de tema. Usa las variables
CSS de la paleta con reserva clara, controles táctiles de al menos 44×44 px y
nombres accesibles en español.
"""

from __future__ import annotations

from typing import Any

import reflex as rx

#: Textos visibles y accesibles en español (RNF-5).
ETIQUETA_RESPONSABLE = "Responsable activo"
TEXTO_SIN_SELECCION = "Sin responsable seleccionado"
TEXTO_OPCION_SIN_RESPONSABLE = "Sin responsable"
PLACEHOLDER_SELECT = "Selecciona un responsable"
PLACEHOLDER_ENTRADA = "Nombre del responsable"
TEXTO_BOTON_AGREGAR = "Agregar"

# Variables CSS de la paleta de tema con reserva clara (RNF-4).
_VAR_SUPERFICIE = "var(--tema-superficie, #FFFFFF)"
_VAR_TEXTO_PRINCIPAL = "var(--tema-texto-principal, #111827)"
_VAR_TEXTO_SECUNDARIO = "var(--tema-texto-secundario, #4B5563)"
_VAR_TEXTO_ATENUADO = "var(--tema-texto-atenuado, #6B7280)"
_VAR_BORDE_FUERTE = "var(--tema-borde-fuerte, #6B7280)"
_VAR_ACENTO = "var(--tema-acento, #1D4ED8)"
_VAR_ACENTO_FUERTE = "var(--tema-acento-fuerte, #1E3A8A)"
_VAR_ACENTO_SUAVE = "var(--tema-acento-suave, #DBEAFE)"
_VAR_TEXTO_SOBRE_ACENTO = "var(--tema-texto-sobre-acento, #FFFFFF)"
_VAR_PORTAL_FONDO = "var(--tema-portal-fondo, #FFFFFF)"
_VAR_ERROR_TEXTO = "var(--tema-estado-error-texto, #7F1D1D)"

#: Reglas de foco, portal y tamaño táctil mínimo (RNF-3, RNF-4).
ESTILOS_SELECTOR_RESPONSABLE = """
.selector-responsable-trigger:focus-visible,
.selector-responsable-entrada:focus-visible,
.selector-responsable-boton:focus-visible {
  outline: 2px solid var(--tema-anillo-foco, #1D4ED8);
  outline-offset: 2px;
}
.selector-responsable-entrada::placeholder,
.selector-responsable-entrada input::placeholder,
.selector-responsable-entrada .rt-TextFieldInput::placeholder {
  color: var(--tema-texto-atenuado, #6B7280);
  opacity: 1;
}
.selector-responsable-content {
  position: relative !important;
  z-index: 60 !important;
  background-color: var(--tema-portal-fondo, #FFFFFF) !important;
  color: var(--tema-texto-principal, #111827) !important;
  border: 1px solid var(--tema-borde-fuerte, #6B7280);
  box-shadow: 0 10px 24px color-mix(in srgb, var(--tema-texto-principal, #111827) 16%, transparent);
}
.selector-responsable-content .rt-SelectItem {
  color: var(--tema-texto-principal, #111827) !important;
}
.selector-responsable-content .rt-SelectItem[data-highlighted] {
  background-color: var(--tema-acento-suave, #DBEAFE) !important;
  color: var(--tema-acento-fuerte, #1E3A8A) !important;
}
.selector-responsable-content .rt-SelectItem[data-state="checked"] {
  color: var(--tema-acento-fuerte, #1E3A8A) !important;
  font-weight: 600;
}
.selector-responsable-content .rt-SelectItemIndicator {
  color: var(--tema-acento, #1D4ED8) !important;
}
"""


def _elegir(condicion: Any, verdadero: Any, falso: Any) -> Any:
    """Elige entre dos valores o componentes, sea condición `Var` o booleana."""
    if isinstance(condicion, rx.Var):
        return rx.cond(condicion, verdadero, falso)
    return verdadero if bool(condicion) else falso


def _opcion_responsable(nombre: Any) -> rx.Component:
    """Opción individual de responsable en el selector."""
    return rx.select.item(nombre, value=nombre)


def selector_responsable(
    responsables: Any,
    valor: Any,
    on_seleccionar: Any,
    entrada: Any,
    on_cambiar_entrada: Any,
    on_agregar: Any,
    error: Any = None,
    *,
    valor_sin_seleccion: str = "__sin_responsable__",
    etiqueta: str = ETIQUETA_RESPONSABLE,
    placeholder_select: str = PLACEHOLDER_SELECT,
    placeholder_entrada: str = PLACEHOLDER_ENTRADA,
    texto_agregar: str = TEXTO_BOTON_AGREGAR,
    id_prefijo: str = "responsable",
) -> rx.Component:
    """Selector de responsable activo y alta de un nombre nuevo (RF-1, RF-2, RF-4).

    Args:
        responsables: Lista de nombres conocidos (o `Var` con la lista).
        valor: Nombre activo o el valor centinela de «Sin responsable».
        on_seleccionar: Handler que recibe el nombre elegido en el selector.
        entrada: Texto del campo para agregar un nombre nuevo.
        on_cambiar_entrada: Handler del cambio de texto del campo nuevo.
        on_agregar: Handler del botón «Agregar».
        error: Mensaje en español de validación o `None`.
        valor_sin_seleccion: Valor centinela de la opción sin responsable.
        etiqueta: Texto visible y nombre accesible del selector.
        placeholder_select: Texto de ayuda del selector sin valor.
        placeholder_entrada: Texto de ayuda del campo de nombre nuevo.
        texto_agregar: Texto del botón de alta.
        id_prefijo: Prefijo único para los `id` HTML de la variante montada.
    """
    id_select = f"{id_prefijo}-select"
    id_entrada = f"{id_prefijo}-entrada"

    texto_estado = _elegir(
        valor == valor_sin_seleccion,
        TEXTO_SIN_SELECCION,
        valor,
    )
    error_visible = _elegir(
        error,
        rx.el.p(
            error,
            role="alert",
            class_name="selector-responsable-error",
            style={
                "margin": "0",
                "color": _VAR_ERROR_TEXTO,
                "font_size": "0.8125rem",
                "line_height": "1.25",
                "min_width": "0",
                "overflow_wrap": "anywhere",
            },
        ),
        rx.fragment(),
    )

    return rx.el.div(
        rx.el.style(ESTILOS_SELECTOR_RESPONSABLE),
        rx.el.div(
            rx.el.label(
                etiqueta,
                html_for=id_select,
                style={
                    "color": _VAR_TEXTO_PRINCIPAL,
                    "font_size": "0.8125rem",
                    "font_weight": "700",
                    "min_width": "0",
                    "overflow_wrap": "anywhere",
                },
            ),
            rx.select.root(
                rx.select.trigger(
                    id=id_select,
                    placeholder=placeholder_select,
                    class_name="selector-responsable-trigger",
                    custom_attrs={"aria-label": etiqueta},
                    style={
                        "width": "100%",
                        "max_width": "100%",
                        "min_width": "0",
                        "min_height": "2.75rem",
                        "border": f"1px solid {_VAR_BORDE_FUERTE}",
                        "border_radius": "8px",
                        "padding": "0 0.75rem",
                        "box_sizing": "border-box",
                        "font_size": "0.875rem",
                        "color": _VAR_TEXTO_PRINCIPAL,
                        "background_color": _VAR_SUPERFICIE,
                    },
                ),
                rx.select.content(
                    rx.select.item(
                        TEXTO_OPCION_SIN_RESPONSABLE,
                        value=valor_sin_seleccion,
                    ),
                    rx.foreach(responsables, _opcion_responsable),
                    position="popper",
                    class_name="selector-responsable-content",
                ),
                value=valor,
                on_change=on_seleccionar,
                style={
                    "width": "100%",
                    "max_width": "100%",
                    "min_width": "0",
                },
            ),
            rx.el.span(
                texto_estado,
                role="status",
                class_name="selector-responsable-estado",
                custom_attrs={"aria-live": "polite"},
                style={
                    "color": _VAR_TEXTO_SECUNDARIO,
                    "font_size": "0.75rem",
                    "line_height": "1.2",
                    "min_width": "0",
                    "overflow_wrap": "anywhere",
                },
            ),
            error_visible,
            style={
                "display": "flex",
                "flex_direction": "column",
                "gap": "0.25rem",
                "width": "100%",
                "min_width": "0",
                "overflow_wrap": "anywhere",
            },
        ),
        rx.el.div(
            rx.el.label(
                "Agregar responsable",
                html_for=id_entrada,
                style={
                    "color": _VAR_TEXTO_PRINCIPAL,
                    "font_size": "0.75rem",
                    "font_weight": "600",
                    "min_width": "0",
                    "overflow_wrap": "anywhere",
                },
            ),
            rx.el.div(
                rx.input(
                    id=id_entrada,
                    value=entrada,
                    on_change=on_cambiar_entrada,
                    placeholder=placeholder_entrada,
                    auto_complete="off",
                    class_name="selector-responsable-entrada",
                    custom_attrs={"aria-label": "Nombre del responsable nuevo"},
                    style={
                        "flex": "1 1 7rem",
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
                rx.el.button(
                    texto_agregar,
                    type="button",
                    class_name="selector-responsable-boton",
                    on_click=on_agregar,
                    style={
                        "min_height": "2.75rem",
                        "min_width": "2.75rem",
                        "padding": "0.5rem 0.75rem",
                        "border": f"1px solid {_VAR_ACENTO}",
                        "border_radius": "8px",
                        "background_color": _VAR_ACENTO,
                        "color": _VAR_TEXTO_SOBRE_ACENTO,
                        "font_family": "inherit",
                        "font_size": "0.8125rem",
                        "font_weight": "600",
                        "cursor": "pointer",
                        "flex_shrink": 0,
                    },
                ),
                style={
                    "display": "flex",
                    "flex_wrap": "wrap",
                    "align_items": "center",
                    "gap": "0.4rem",
                    "width": "100%",
                    "min_width": "0",
                },
            ),
            style={
                "display": "flex",
                "flex_direction": "column",
                "gap": "0.25rem",
                "width": "100%",
                "min_width": "0",
                "overflow_wrap": "anywhere",
            },
        ),
        class_name="selector-responsable",
        style={
            "display": "flex",
            "flex_direction": "column",
            "gap": "0.6rem",
            "width": "100%",
            "max_width": "100%",
            "min_width": "0",
            "overflow_wrap": "anywhere",
            "color": _VAR_TEXTO_PRINCIPAL,
        },
    )
