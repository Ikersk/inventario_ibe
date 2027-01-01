"""Controles de búsqueda y filtros combinados (RF-13, RF-14, RF-19 a RF-25).

Componentes desacoplados del inventario: reciben valores y handlers por
argumento. La búsqueda usa el debounce nativo de `rx.input` (250 ms, por debajo
del límite de 300 ms), el selector de ubicación se construye con el API de bajo
nivel de `rx.select` para agrupar las opciones por zona con etiquetas propias y
el interruptor de riesgo alto usa `rx.switch` con su estado `aria-checked`.
"""

from __future__ import annotations

from typing import Any

import reflex as rx

#: Tiempo de debounce en milisegundos para la búsqueda en tiempo real (RNF-2).
DEBOUNCE_MS = 250

# Tokens de la paleta de tema con reserva clara (RF-19, RF-20, RF-21).
_TEMA_TEXTO_PRINCIPAL = "var(--tema-texto-principal, #0F172A)"
_TEMA_TEXTO_SECUNDARIO = "var(--tema-texto-secundario, #475569)"
_TEMA_TEXTO_ATENUADO = "var(--tema-texto-atenuado, #56657A)"
_TEMA_TEXTO_SOBRE_ACENTO = "var(--tema-texto-sobre-acento, #F8FAFC)"
_TEMA_ACENTO = "var(--tema-acento, #1D4E89)"
_TEMA_ACENTO_FUERTE = "var(--tema-acento-fuerte, #1C4A82)"
_TEMA_ACENTO_SUAVE = "var(--tema-acento-suave, #DDE4ED)"
_TEMA_SUPERFICIE = "var(--tema-superficie, #F8FAFC)"
_TEMA_PORTAL_FONDO = "var(--tema-portal-fondo, #F8FAFC)"
_TEMA_BORDE_FUERTE = "var(--tema-borde-fuerte, #56657A)"
_TEMA_ANILLO_FOCO = "var(--tema-anillo-foco, #1D4E89)"

#: Reglas de foco, contraste, placeholder y portal para filtros (RNF-2, RNF-4).
ESTILOS_FILTROS = """
.filtro-boton {
  height: var(--tema-altura-control-escritorio, 36px);
  min-height: var(--tema-altura-control-escritorio, 36px);
  line-height: 1.2;
}
.filtro-boton:focus-visible,
.filtro-select-trigger:focus-visible {
  outline: 2px solid var(--tema-anillo-foco, #1D4E89);
  outline-offset: 2px;
}
.filtro-boton:disabled {
  opacity: 0.45;
  cursor: not-allowed !important;
}
.filtro-busqueda:focus-visible {
  outline: 2px solid var(--tema-anillo-foco, #1D4E89);
  outline-offset: 2px;
}
.filtro-busqueda::placeholder,
.filtro-busqueda input::placeholder,
.filtro-busqueda .rt-TextFieldInput::placeholder {
  color: var(--tema-texto-atenuado, #56657A);
  opacity: 1;
}
.filtro-switch.rt-SwitchRoot::before {
  background-color: var(--tema-borde-fuerte, #56657A) !important;
  background-image: none !important;
}
.filtro-switch.rt-SwitchRoot[data-state="checked"]::before {
  background-color: var(--tema-acento, #1D4E89) !important;
}
.filtro-switch.rt-SwitchRoot:where(:focus-visible)::before {
  outline: 2px solid var(--tema-anillo-foco, #1D4E89);
  outline-offset: 2px;
}
.filtro-switch .rt-SwitchThumb {
  background-color: var(--tema-superficie, #F8FAFC) !important;
}
.filtro-select-content {
  background-color: var(--tema-portal-fondo, #F8FAFC) !important;
  color: var(--tema-texto-principal, #0F172A) !important;
  border: 1px solid var(--tema-borde-fuerte, #56657A);
  box-shadow: 0 10px 24px color-mix(in srgb, var(--tema-texto-principal, #0F172A) 16%, transparent);
}
.filtro-select-content .rt-SelectItem {
  color: var(--tema-texto-principal, #0F172A) !important;
}
.filtro-select-content .rt-SelectItem[data-highlighted] {
  background-color: var(--tema-acento-suave, #DDE4ED) !important;
  color: var(--tema-acento-fuerte, #1C4A82) !important;
}
.filtro-select-content .rt-SelectItem[data-state="checked"] {
  color: var(--tema-acento-fuerte, #1C4A82) !important;
  font-weight: var(--tema-peso-medio, 500);
}
.filtro-select-content .rt-SelectLabel {
  background-color: var(--tema-portal-fondo, #F8FAFC) !important;
  color: var(--tema-texto-secundario, #475569) !important;
}
.filtro-select-content .rt-SelectItemIndicator {
  color: var(--tema-acento, #1D4E89) !important;
}
.filtro-grupo-interruptores {
  display: flex;
  flex-direction: row;
  flex-wrap: wrap;
  align-items: center;
  justify-content: flex-start;
  gap: var(--tema-espaciado-8, 8px);
  width: 100%;
  min-width: 0;
}
.filtro-grupo-interruptores > * {
  display: flex;
  align-items: center;
  flex: 0 0 auto;
  min-width: 0;
  min-height: var(--tema-altura-control-escritorio, 36px);
  box-sizing: border-box;
}
@media (max-width: 768px) {
  .filtro-busqueda,
  .filtro-select-trigger,
  .filtro-boton,
  .filtro-switch {
    height: var(--tema-altura-control-movil, 44px) !important;
    min-height: var(--tema-altura-control-movil, 44px) !important;
  }
  .filtro-grupo-interruptores {
    flex-direction: column;
    align-items: flex-start;
  }
  .filtro-grupo-interruptores > * {
    min-height: var(--tema-altura-control-movil, 44px) !important;
  }
}
"""


def _elegir(condicion: Any, verdadero: Any, falso: Any) -> Any:
    if isinstance(condicion, rx.Var):
        return rx.cond(condicion, verdadero, falso)
    return verdadero if bool(condicion) else falso


def barra_busqueda(
    valor: Any,
    on_change: Any,
    *,
    etiqueta: str,
    placeholder: str,
    id_input: str,
) -> rx.Component:
    """Campo de búsqueda en tiempo real con debounce de 250 ms (RF-19, RF-21).

    Args:
        valor: Valor actual del campo (normalmente una `Var` del estado).
        on_change: Handler que recibe el texto de búsqueda.
        etiqueta: Texto visible y nombre accesible del campo.
        placeholder: Texto de ayuda dentro del campo.
        id_input: Identificador HTML para asociar la etiqueta.
    """
    return rx.el.div(
        rx.el.label(
            etiqueta,
            html_for=id_input,
            style={
                "color": _TEMA_TEXTO_SECUNDARIO,
                "font_size": "var(--tema-texto-nivel-4, 12px)",
                "font_weight": "var(--tema-peso-medio, 500)",
            },
        ),
        rx.input(
            id=id_input,
            value=valor,
            on_change=on_change,
            placeholder=placeholder,
            debounce_timeout=DEBOUNCE_MS,
            auto_complete="off",
            class_name="filtro-busqueda",
            custom_attrs={"aria-label": etiqueta},
            style={
                "width": "100%",
                "max_width": "100%",
                "min_width": "0",
                "min_height": "var(--tema-altura-control-escritorio, 36px)",
                "border": f"1px solid {_TEMA_BORDE_FUERTE}",
                "border_radius": "var(--tema-radio-control, 6px)",
                "box_sizing": "border-box",
                "font_size": "var(--tema-texto-nivel-3, 14px)",
                "color": _TEMA_TEXTO_PRINCIPAL,
                "background_color": _TEMA_SUPERFICIE,
            },
        ),
        style={
            "display": "flex",
            "flex_direction": "column",
            "gap": "var(--tema-espaciado-8, 8px)",
            "width": "100%",
            "max_width": "34rem",
            "min_width": "0",
            "overflow_wrap": "anywhere",
        },
    )


def _opcion_ubicacion(opcion: Any) -> rx.Component:
    """Opción individual de ubicación con su etiqueta visible (RF-14)."""
    return rx.select.item(
        opcion["etiqueta"],
        value=opcion["ubicacion"],
    )


def _grupo_ubicacion(grupo: Any) -> rx.Component:
    """Grupo de ubicaciones bajo el nombre de su zona (RF-14)."""
    return rx.select.group(
        rx.select.label(
            grupo["zona"],
            style={
                "color": _TEMA_TEXTO_SECUNDARIO,
                "font_size": "var(--tema-texto-nivel-4, 12px)",
                "font_weight": "var(--tema-peso-medio, 500)",
            },
        ),
        rx.foreach(grupo["ubicaciones"], _opcion_ubicacion),
    )


def selector_ubicacion(
    grupos: Any,
    valor: Any,
    on_change: Any,
    *,
    valor_todas: str = "__todas__",
    etiqueta: str = "Ubicación",
    placeholder: str = "Todas las ubicaciones",
    id_select: str = "filtro-ubicacion",
) -> rx.Component:
    """Selector único de ubicación agrupado por zona (RF-13, RF-14).

    Args:
        grupos: Lista de grupos `{zona, ubicaciones: [{ubicacion, etiqueta}]}`.
        valor: `Var` de cadena con la ubicación seleccionada.
        on_change: Handler que recibe la ubicación seleccionada.
        valor_todas: Valor centinela de la opción sin filtro; Radix Select no
            admite valores de opción vacíos.
        etiqueta: Texto visible y nombre accesible del selector.
        placeholder: Texto de la opción sin filtro.
        id_select: Identificador HTML para asociar la etiqueta.
    """
    return rx.el.div(
        rx.el.label(
            etiqueta,
            html_for=id_select,
            style={
                "color": _TEMA_TEXTO_SECUNDARIO,
                "font_size": "var(--tema-texto-nivel-4, 12px)",
                "font_weight": "var(--tema-peso-medio, 500)",
            },
        ),
        rx.select.root(
            rx.select.trigger(
                id=id_select,
                placeholder=placeholder,
                class_name="filtro-select-trigger",
                custom_attrs={"aria-label": etiqueta},
                style={
                    "width": "100%",
                    "min_width": "0",
                    "min_height": "var(--tema-altura-control-escritorio, 36px)",
                    "border": f"1px solid {_TEMA_BORDE_FUERTE}",
                    "border_radius": "var(--tema-radio-control, 6px)",
                    "padding": "0 var(--tema-espaciado-12, 12px)",
                    "box_sizing": "border-box",
                    "font_size": "var(--tema-texto-nivel-3, 14px)",
                    "color": _TEMA_TEXTO_PRINCIPAL,
                    "background_color": _TEMA_PORTAL_FONDO,
                },
            ),
            rx.select.content(
                rx.select.item(placeholder, value=valor_todas),
                rx.foreach(grupos, _grupo_ubicacion),
                position="popper",
                class_name="filtro-select-content",
            ),
            value=valor,
            on_change=on_change,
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
    )


def interruptor_riesgo_alto(
    activo: Any,
    on_change: Any,
    *,
    etiqueta: str = "Riesgo alto NFPA 704",
    id_switch: str = "filtro-riesgo-alto",
) -> rx.Component:
    """Interruptor «Riesgo alto NFPA 704» con `aria-checked` (RF-22, RNF-4).

    Args:
        activo: Booleano o `Var` con el estado del filtro.
        on_change: Handler que recibe el nuevo estado booleano.
        etiqueta: Texto visible del interruptor.
        id_switch: Identificador HTML para asociar la etiqueta.
    """
    aria_checked = _elegir(activo, "true", "false")
    return rx.el.div(
        rx.switch(
            id=id_switch,
            checked=activo,
            on_change=on_change,
            class_name="filtro-switch",
            custom_attrs={
                "aria-label": etiqueta,
                "aria-checked": aria_checked,
            },
            style={
                "min_width": "2.75rem",
                "min_height": "var(--tema-altura-control-escritorio, 36px)",
                "flex_shrink": 0,
                "cursor": "pointer",
            },
        ),
        rx.el.label(
            etiqueta,
            html_for=id_switch,
            style={
                "color": _TEMA_TEXTO_SECUNDARIO,
                "font_size": "var(--tema-texto-nivel-4, 12px)",
                "font_weight": "var(--tema-peso-medio, 500)",
                "min_width": "0",
                "overflow_wrap": "anywhere",
                "cursor": "pointer",
            },
        ),
        style={
            "display": "flex",
            "align_items": "center",
            "gap": "var(--tema-espaciado-8, 8px)",
            "width": "100%",
            "min_width": "0",
            "min_height": "var(--tema-altura-control-escritorio, 36px)",
            "overflow_wrap": "anywhere",
        },
    )


def interruptor_solo_stock_bajo(
    activo: Any,
    on_change: Any,
    *,
    etiqueta: str = "Solo stock bajo",
    id_switch: str = "filtro-solo-stock-bajo",
) -> rx.Component:
    """Interruptor «Solo stock bajo» con `aria-checked` (RF-26, RNF-4).

    Args:
        activo: Booleano o `Var` con el estado del filtro.
        on_change: Handler que recibe el nuevo estado booleano.
        etiqueta: Texto visible del interruptor.
        id_switch: Identificador HTML para asociar la etiqueta.
    """
    aria_checked = _elegir(activo, "true", "false")
    return rx.el.div(
        rx.switch(
            id=id_switch,
            checked=activo,
            on_change=on_change,
            class_name="filtro-switch",
            custom_attrs={
                "aria-label": etiqueta,
                "aria-checked": aria_checked,
            },
            style={
                "min_width": "2.75rem",
                "min_height": "var(--tema-altura-control-escritorio, 36px)",
                "flex_shrink": 0,
                "cursor": "pointer",
            },
        ),
        rx.el.label(
            etiqueta,
            html_for=id_switch,
            style={
                "color": _TEMA_TEXTO_SECUNDARIO,
                "font_size": "var(--tema-texto-nivel-4, 12px)",
                "font_weight": "var(--tema-peso-medio, 500)",
                "min_width": "0",
                "overflow_wrap": "anywhere",
                "cursor": "pointer",
            },
        ),
        style={
            "display": "flex",
            "align_items": "center",
            "gap": "var(--tema-espaciado-8, 8px)",
            "width": "100%",
            "min_width": "0",
            "min_height": "var(--tema-altura-control-escritorio, 36px)",
            "overflow_wrap": "anywhere",
        },
    )


def grupo_interruptores(
    riesgo: Any,
    on_riesgo: Any,
    stock: Any,
    on_stock: Any,
    *,
    etiqueta_riesgo: str = "Riesgo alto NFPA 704",
    etiqueta_stock: str = "Solo stock bajo",
    id_riesgo: str = "filtro-riesgo-alto",
    id_stock: str = "filtro-solo-stock-bajo",
) -> rx.Component:
    """Contenedor horizontal con los dos interruptores del mismo tamaño (RF-16).

    En anchos de 375 px el grupo se reorganiza en vertical sin desplazamiento
    horizontal y conserva áreas táctiles de 44×44 px.
    """
    return rx.el.div(
        rx.el.div(
            interruptor_riesgo_alto(
                riesgo,
                on_riesgo,
                etiqueta=etiqueta_riesgo,
                id_switch=id_riesgo,
            ),
            class_name="filtro-grupo-interruptor",
        ),
        rx.el.div(
            interruptor_solo_stock_bajo(
                stock,
                on_stock,
                etiqueta=etiqueta_stock,
                id_switch=id_stock,
            ),
            class_name="filtro-grupo-interruptor",
        ),
        class_name="filtro-grupo-interruptores",
        role="group",
        custom_attrs={"aria-label": "Interruptores de filtros de Reactivos"},
        style={
            "display": "flex",
            "flex_direction": "row",
            "flex_wrap": "wrap",
            "align_items": "center",
            "justify_content": "flex-start",
            "gap": "var(--tema-espaciado-8, 8px)",
            "width": "100%",
            "min_width": "0",
        },
    )


def boton_limpiar_filtros(
    on_click: Any,
    *,
    etiqueta: str = "Limpiar filtros",
    habilitado: Any = True,
    etiqueta_accesible: Any = None,
) -> rx.Component:
    """Botón secundario para restablecer todos los filtros de una sección (RF-26).

    Args:
        on_click: Handler que restablece los filtros de la sección.
        etiqueta: Texto visible del botón.
        habilitado: Booleano o `Var`; en falso el botón queda deshabilitado con
            el atributo nativo `disabled` y estilo atenuado con tokens.
        etiqueta_accesible: Nombre accesible único (`aria-label`) para
            distinguir la barra de filtros del estado vacío; si se omite, se
            usa el texto visible `etiqueta`.
    """
    aria_label = etiqueta if etiqueta_accesible is None else etiqueta_accesible
    props_extra: dict[str, Any] = {}
    if isinstance(habilitado, rx.Var):
        props_extra["disabled"] = habilitado == False  # noqa: E712
    elif not bool(habilitado):
        props_extra["disabled"] = True
    return rx.el.button(
        etiqueta,
        type="button",
        class_name="filtro-boton",
        on_click=on_click,
        custom_attrs={"aria-label": aria_label},
        style={
            "min_height": "var(--tema-altura-control-escritorio, 36px)",
            "min_width": "2.75rem",
            "padding": "var(--tema-espaciado-8, 8px) var(--tema-espaciado-16, 16px)",
            "border": f"1px solid {_TEMA_BORDE_FUERTE}",
            "border_radius": "var(--tema-radio-control, 6px)",
            "box_sizing": "border-box",
            "background_color": _TEMA_SUPERFICIE,
            "color": _TEMA_TEXTO_PRINCIPAL,
            "font_family": "inherit",
            "font_size": "var(--tema-texto-nivel-3, 14px)",
            "font_weight": "var(--tema-peso-medio, 500)",
            "cursor": "pointer",
        },
        **props_extra,
    )
