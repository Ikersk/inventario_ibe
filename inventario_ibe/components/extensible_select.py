"""Desplegable extensible reutilizable (RF-20 a RF-22).

Componente aislado: recibe las opciones ya preparadas, el valor seleccionado, la
etiqueta y los handlers por argumento; no importa modelos, estado ni datos del
inventario. Ofrece la opción «+ Agregar nuevo…» en un desplegable nativo
accesible que abre un campo de texto inline, con validación delegada en el
padre/estado mediante `gestion.catalogos`. Usa variables CSS del tema con reserva
clara y controles táctiles de al menos 44×44 px.
"""

from __future__ import annotations

from typing import Any

import reflex as rx

#: Valor centinela de «sin selección» (Radix Select no admite cadena vacía).
VALOR_SIN_SELECCION = "__sin_seleccion__"

#: Textos visibles y accesibles en español (RNF-5).
TEXTO_AGREGAR_NUEVO = "+ Agregar nuevo…"
TEXTO_BOTON_AGREGAR = "Agregar"
PLACEHOLDER_ENTRADA = "Escribe el valor nuevo"
MENSAJE_ERROR_POR_DEFECTO = "El valor no puede estar vacío."

# Variables CSS de la paleta de tema con reserva clara (RNF-4).
_VAR_SUPERFICIE = "var(--tema-superficie, #F8FAFC)"
_VAR_TEXTO_PRINCIPAL = "var(--tema-texto-principal, #0F172A)"
_VAR_TEXTO_SECUNDARIO = "var(--tema-texto-secundario, #475569)"
_VAR_TEXTO_ATENUADO = "var(--tema-texto-atenuado, #56657A)"
_VAR_BORDE_FUERTE = "var(--tema-borde-fuerte, #56657A)"
_VAR_ACENTO = "var(--tema-acento, #1D4E89)"
_VAR_ACENTO_FUERTE = "var(--tema-acento-fuerte, #1C4A82)"
_VAR_ACENTO_SUAVE = "var(--tema-acento-suave, #DDE4ED)"
_VAR_TEXTO_SOBRE_ACENTO = "var(--tema-texto-sobre-acento, #F8FAFC)"
_VAR_PORTAL_FONDO = "var(--tema-portal-fondo, #F8FAFC)"
_VAR_ERROR_TEXTO = "var(--tema-estado-error-texto, #7F1D1D)"
_VAR_ANILLO_FOCO = "var(--tema-anillo-foco, #1D4E89)"

#: Reglas de foco, portal Radix y desplegable inline (RNF-3, RNF-4).
ESTILOS_EXTENSIBLE_SELECT = """
.extensible-select-trigger:focus-visible,
.extensible-select-entrada:focus-visible,
.extensible-select-boton:focus-visible,
.extensible-select-resumen:focus-visible {
  outline: 2px solid var(--tema-anillo-foco, #1D4E89);
  outline-offset: 2px;
}
.extensible-select-entrada::placeholder,
.extensible-select-entrada input::placeholder,
.extensible-select-entrada .rt-TextFieldInput::placeholder {
  color: var(--tema-texto-atenuado, #56657A);
  opacity: 1;
}
.extensible-select-content {
  background-color: var(--tema-portal-fondo, #F8FAFC) !important;
  color: var(--tema-texto-principal, #0F172A) !important;
  border: 1px solid var(--tema-borde-fuerte, #56657A);
  box-shadow: 0 10px 24px color-mix(in srgb, var(--tema-texto-principal, #0F172A) 16%, transparent);
}
.extensible-select-content .rt-SelectItem {
  color: var(--tema-texto-principal, #0F172A) !important;
}
.extensible-select-content .rt-SelectItem[data-highlighted] {
  background-color: var(--tema-acento-suave, #DDE4ED) !important;
  color: var(--tema-acento-fuerte, #1C4A82) !important;
}
.extensible-select-content .rt-SelectItem[data-state="checked"] {
  color: var(--tema-acento-fuerte, #1C4A82) !important;
  font-weight: var(--tema-peso-medio, 500);
}
.extensible-select-content .rt-SelectItemIndicator {
  color: var(--tema-acento, #1D4E89) !important;
}
.extensible-select-resumen {
  min-height: var(--tema-altura-control-escritorio, 36px);
  display: flex;
  align-items: center;
  cursor: pointer;
}
.extensible-select-boton:disabled {
  opacity: 0.45;
  cursor: not-allowed;
}
@media (max-width: 768px) {
  .extensible-select-trigger,
  .extensible-select-entrada,
  .extensible-select-boton,
  .extensible-select-resumen {
    min-height: var(--tema-altura-control-movil, 44px) !important;
  }
}
"""


def _elegir(condicion: Any, verdadero: Any, falso: Any) -> Any:
    """Elige entre dos valores o componentes, sea condición `Var` o booleana."""
    if isinstance(condicion, rx.Var):
        return rx.cond(condicion, verdadero, falso)
    return verdadero if bool(condicion) else falso


def _opcion_catalogo(opcion: Any) -> rx.Component:
    """Opción individual del catálogo abierto."""
    return rx.select.item(opcion, value=opcion)


def _valor_para_select(valor: Any, centinela: str) -> Any:
    """Convierte `None` o cadena vacía al valor centinela que exige Radix Select."""
    if isinstance(valor, rx.Var):
        return _elegir(
            valor == None,  # noqa: E711 - comparación con Var de Reflex
            centinela,
            _elegir(valor == "", centinela, valor),
        )
    if valor is None or valor == "":
        return centinela
    return valor


def _error_visible(error: Any) -> rx.Component:
    """Muestra el mensaje de validación en español con `role="alert"`."""
    return _elegir(
        error,
        rx.el.p(
            error,
            role="alert",
            class_name="extensible-select-error",
            style={
                "margin": "0",
                "color": _VAR_ERROR_TEXTO,
                "font_size": "var(--tema-texto-nivel-4, 12px)",
                "line_height": "1.25",
                "min_width": "0",
                "overflow_wrap": "anywhere",
            },
        ),
        rx.fragment(),
    )


def extensible_select(
    opciones: Any,
    valor: Any,
    etiqueta: str,
    on_cambio: Any,
    on_agregar: Any,
    placeholder: str = "Selecciona una opción",
    *,
    entrada: Any = "",
    on_cambiar_entrada: Any = None,
    error: Any = None,
    valor_sin_seleccion: str = VALOR_SIN_SELECCION,
    texto_agregar_nuevo: str = TEXTO_AGREGAR_NUEVO,
    texto_boton_agregar: str = TEXTO_BOTON_AGREGAR,
    placeholder_entrada: str = PLACEHOLDER_ENTRADA,
    id_prefijo: str = "extensible",
) -> rx.Component:
    """Desplegable extensible parametrizado por opciones, valor y etiqueta.

    Args:
        opciones: Valores no vacíos del catálogo (lista o `Var` de lista).
        valor: Valor seleccionado o sentinel de sin selección.
        etiqueta: Texto visible y nombre accesible del campo.
        on_cambio: Handler que recibe la opción seleccionada.
        on_agregar: Handler del botón «Agregar» para el valor nuevo.
        placeholder: Texto de ayuda cuando no hay selección.
        entrada: Texto del campo inline para agregar un valor nuevo.
        on_cambiar_entrada: Handler del cambio de texto del campo nuevo.
        error: Mensaje en español de validación del valor nuevo o `None`.
        valor_sin_seleccion: Centinela de la opción sin selección.
        texto_agregar_nuevo: Rótulo de la opción desplegable de alta.
        texto_boton_agregar: Rótulo del botón de alta.
        placeholder_entrada: Texto de ayuda del campo de alta.
        id_prefijo: Prefijo único de los `id` HTML de esta instancia.
    """
    id_select = f"{id_prefijo}-select"
    id_entrada = f"{id_prefijo}-entrada"
    props_entrada: dict[str, Any] = {
        "id": id_entrada,
        "value": entrada,
        "placeholder": placeholder_entrada,
        "auto_complete": "off",
        "class_name": "extensible-select-entrada",
        "custom_attrs": {"aria-label": f"{etiqueta}: {placeholder_entrada}"},
        "style": {
            "flex": "1 1 8rem",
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
    }
    if on_cambiar_entrada is not None:
        props_entrada["on_change"] = on_cambiar_entrada

    return rx.el.div(
        rx.el.style(ESTILOS_EXTENSIBLE_SELECT),
        rx.el.div(
            rx.el.label(
                etiqueta,
                html_for=id_select,
                style={
                    "color": _VAR_TEXTO_SECUNDARIO,
                    "font_size": "var(--tema-texto-nivel-4, 12px)",
                    "font_weight": "var(--tema-peso-medio, 500)",
                    "min_width": "0",
                    "overflow_wrap": "anywhere",
                },
            ),
            rx.select.root(
                rx.select.trigger(
                    id=id_select,
                    placeholder=placeholder,
                    class_name="extensible-select-trigger",
                    custom_attrs={"aria-label": etiqueta},
                    style={
                        "width": "100%",
                        "max_width": "100%",
                        "min_width": "0",
                        "min_height": "var(--tema-altura-control-escritorio, 36px)",
                        "border": f"1px solid {_VAR_BORDE_FUERTE}",
                        "border_radius": "var(--tema-radio-control, 6px)",
                        "padding": "0 var(--tema-espaciado-12, 12px)",
                        "box_sizing": "border-box",
                        "font_size": "var(--tema-texto-nivel-3, 14px)",
                        "color": _VAR_TEXTO_PRINCIPAL,
                        "background_color": _VAR_SUPERFICIE,
                    },
                ),
                rx.select.content(
                    rx.select.item(placeholder, value=valor_sin_seleccion),
                    rx.foreach(opciones, _opcion_catalogo),
                    position="popper",
                    class_name="extensible-select-content",
                ),
                value=_valor_para_select(valor, valor_sin_seleccion),
                on_change=on_cambio,
                style={
                    "width": "100%",
                    "max_width": "100%",
                    "min_width": "0",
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
        ),
        rx.el.details(
            rx.el.summary(
                texto_agregar_nuevo,
                class_name="extensible-select-resumen",
                style={
                    "min_height": "var(--tema-altura-control-escritorio, 36px)",
                    "display": "flex",
                    "align_items": "center",
                    "padding": "var(--tema-espaciado-8, 8px) var(--tema-espaciado-8, 8px)",
                    "color": _VAR_ACENTO_FUERTE,
                    "font_size": "var(--tema-texto-nivel-4, 12px)",
                    "font_weight": "var(--tema-peso-medio, 500)",
                    "cursor": "pointer",
                    "min_width": "0",
                    "overflow_wrap": "anywhere",
                },
            ),
            rx.el.div(
                rx.input(**props_entrada),
                rx.el.button(
                    texto_boton_agregar,
                    type="button",
                    class_name="extensible-select-boton",
                    on_click=on_agregar,
                    style={
                        "min_height": "var(--tema-altura-control-escritorio, 36px)",
                        "min_width": "2.75rem",
                        "padding": "var(--tema-espaciado-8, 8px) var(--tema-espaciado-12, 12px)",
                        "border": f"1px solid {_VAR_ACENTO}",
                        "border_radius": "var(--tema-radio-control, 6px)",
                        "background_color": _VAR_ACENTO,
                        "color": _VAR_TEXTO_SOBRE_ACENTO,
                        "font_family": "inherit",
                        "font_size": "var(--tema-texto-nivel-4, 12px)",
                        "font_weight": "var(--tema-peso-medio, 500)",
                        "cursor": "pointer",
                        "flex_shrink": 0,
                    },
                ),
                _error_visible(error),
                style={
                    "display": "flex",
                    "flex_wrap": "wrap",
                    "align_items": "center",
                    "gap": "var(--tema-espaciado-8, 8px)",
                    "width": "100%",
                    "min_width": "0",
                },
            ),
            style={
                "width": "100%",
                "min_width": "0",
                "overflow_wrap": "anywhere",
            },
        ),
        class_name="extensible-select",
        style={
            "display": "flex",
            "flex_direction": "column",
            "gap": "var(--tema-espaciado-8, 8px)",
            "width": "100%",
            "max_width": "100%",
            "min_width": "0",
            "overflow_wrap": "anywhere",
            "color": _VAR_TEXTO_PRINCIPAL,
        },
    )
