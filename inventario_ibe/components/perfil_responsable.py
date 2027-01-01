"""Chip de perfil del responsable con popover no modal (RF-15 a RF-20).

Componente de aplicación que sustituye al formulario fijo de responsable:
muestra un chip compacto con avatar (inicial o icono de usuario), nombre y
chevron, y abre un popover Radix controlado con la lista de responsables
(el activo marcado con icono y peso, no solo color), un divisor fino y el alta
apilada (campo «Nombre del responsable» a ancho completo y botón «Agregar»
secundario debajo). Cada fila de responsable deja el nombre seleccionable a la
izquierda y las acciones compactas de icono «Renombrar» y «Eliminar» en la
misma línea a la derecha (RF-27). Todo se apoya en los tokens del sistema de
diseño con reserva clara (`var(--tema-..., ...)`).
"""

from __future__ import annotations

import json
from typing import Any

import reflex as rx

#: Textos visibles y accesibles en español (RNF-5).
TEXTO_SIN_RESPONSABLE = "Sin responsable"
PREFIJO_RESPONSABLE_ACTIVO = "Responsable activo: "
PLACEHOLDER_ENTRADA = "Nombre del responsable"
ETIQUETA_ENTRADA = "Nombre del responsable nuevo"
TEXTO_BOTON_AGREGAR = "Agregar"
ETIQUETA_LISTA_RESPONSABLES = "Responsables"
TEXTO_ACCION_RENOMBRAR = "Renombrar"
TEXTO_ACCION_ELIMINAR = "Eliminar"
PREFIJO_RENOMBRAR_RESPONSABLE = "Renombrar responsable "
PREFIJO_ELIMINAR_RESPONSABLE = "Eliminar responsable "

# Variables CSS de la paleta y del sistema de diseño con reserva clara.
_VAR_SUPERFICIE = "var(--tema-superficie, #F8FAFC)"
_VAR_SUPERFICIE_HOVER = "var(--tema-superficie-hover, #E2E8F0)"
_VAR_TEXTO_PRINCIPAL = "var(--tema-texto-principal, #0F172A)"
_VAR_TEXTO_SECUNDARIO = "var(--tema-texto-secundario, #475569)"
_VAR_TEXTO_ATENUADO = "var(--tema-texto-atenuado, #5B6B80)"
_VAR_BORDE = "var(--tema-borde, #7C8AA0)"
_VAR_BORDE_FUERTE = "var(--tema-borde-fuerte, #56657A)"
_VAR_PORTAL_FONDO = "var(--tema-portal-fondo, #F8FAFC)"
_VAR_ACENTO_SUAVE = "var(--tema-acento-suave, #DDE4ED)"
_VAR_ACENTO_FUERTE = "var(--tema-acento-fuerte, #1C4A82)"
_VAR_ANILLO_FOCO = "var(--tema-anillo-foco, #1D4E89)"
_VAR_ERROR_TEXTO = "var(--tema-estado-error-texto, #7F1D1D)"
_VAR_RADIO_CONTROL = "var(--tema-radio-control, 6px)"
_VAR_ALTURA_ESCRITORIO = "var(--tema-altura-control-escritorio, 36px)"
_VAR_ALTURA_MOVIL = "var(--tema-altura-control-movil, 44px)"

ESTILOS_PERFIL_RESPONSABLE = """
.perfil-responsable-chip {
  display: flex;
  align-items: center;
  gap: var(--tema-espaciado-8, 8px);
  width: 100%;
  max-width: 100%;
  min-width: 0;
  min-height: 36px;
  height: var(--tema-altura-control-escritorio, 36px);
  padding: 0 var(--tema-espaciado-8, 8px);
  box-sizing: border-box;
  border: 1px solid var(--tema-borde-fuerte, #56657A);
  border-radius: var(--tema-radio-control, 6px);
  background-color: var(--tema-superficie, #F8FAFC);
  color: var(--tema-texto-principal, #0F172A);
  font-family: inherit;
  font-size: var(--tema-texto-nivel-3, 14px);
  font-weight: var(--tema-peso-medio, 500);
  line-height: 1.2;
  text-align: left;
  cursor: pointer;
}
.perfil-responsable-chip:hover {
  background-color: var(--tema-superficie-hover, #E2E8F0);
}
.perfil-responsable-chip:focus-visible,
.perfil-responsable-opcion:focus-visible,
.perfil-responsable-accion:focus-visible,
.perfil-responsable-boton:focus-visible,
.perfil-responsable-entrada:focus-within {
  outline: 2px solid var(--tema-anillo-foco, #1D4E89);
  outline-offset: 2px;
}
.perfil-responsable-avatar {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 1.5rem;
  height: 1.5rem;
  flex: 0 0 auto;
  overflow: hidden;
  border-radius: 9999px;
  background-color: var(--tema-superficie-hover, #E2E8F0);
  color: var(--tema-texto-secundario, #475569);
  font-size: var(--tema-texto-nivel-4, 12px);
  font-weight: var(--tema-peso-medio, 500);
  line-height: 1;
}
.perfil-responsable-nombre {
  flex: 1 1 auto;
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  color: var(--tema-texto-principal, #0F172A);
  font-size: var(--tema-texto-nivel-3, 14px);
  font-weight: var(--tema-peso-medio, 500);
}
.perfil-responsable-chevron {
  flex: 0 0 auto;
  color: var(--tema-texto-secundario, #475569);
}
.perfil-responsable-popover {
  z-index: 60 !important;
  width: min(20rem, calc(100vw - 1.5rem)) !important;
  min-width: min(260px, calc(100vw - 1.5rem)) !important;
  max-width: calc(100vw - 1.5rem) !important;
  max-height: min(70vh, 24rem);
  overflow-y: auto;
  box-sizing: border-box;
  padding: var(--tema-espaciado-16, 16px);
  border: 1px solid var(--tema-borde, #7C8AA0);
  border-radius: var(--tema-radio-control, 6px);
  background-color: var(--tema-portal-fondo, #F8FAFC) !important;
  color: var(--tema-texto-principal, #0F172A) !important;
  box-shadow: 0 10px 24px color-mix(in srgb, var(--tema-texto-principal, #0F172A) 16%, transparent);
}
.perfil-responsable-opciones {
  display: flex;
  flex-direction: column;
  gap: var(--tema-espaciado-8, 8px);
  min-width: 0;
  max-height: 12rem;
  overflow-y: auto;
}
.perfil-responsable-fila {
  display: flex;
  flex-wrap: nowrap;
  align-items: center;
  gap: var(--tema-espaciado-8, 8px);
  width: 100%;
  min-width: 0;
}
.perfil-responsable-opcion {
  display: flex;
  align-items: center;
  gap: var(--tema-espaciado-8, 8px);
  flex: 1 1 auto;
  width: auto;
  max-width: 100%;
  min-width: 0;
  min-height: 36px;
  padding: 0 var(--tema-espaciado-8, 8px);
  box-sizing: border-box;
  border: 1px solid transparent;
  border-radius: var(--tema-radio-control, 6px);
  background-color: transparent;
  color: var(--tema-texto-principal, #0F172A);
  font-family: inherit;
  font-size: var(--tema-texto-nivel-3, 14px);
  line-height: 1.2;
  text-align: left;
  cursor: pointer;
}
.perfil-responsable-opcion:hover {
  background-color: var(--tema-superficie-hover, #E2E8F0);
}
.perfil-responsable-opcion[aria-selected="true"] {
  background-color: var(--tema-acento-suave, #DDE4ED);
  color: var(--tema-acento-fuerte, #1C4A82);
}
.perfil-responsable-opcion-nombre {
  flex: 1 1 auto;
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.perfil-responsable-divisor {
  width: 100%;
  height: 1px;
  margin: var(--tema-espaciado-8, 8px) 0;
  border: 0;
  background-color: var(--tema-borde, #7C8AA0);
}
.perfil-responsable-alta {
  display: flex;
  flex-direction: column;
  align-items: stretch;
  gap: var(--tema-espaciado-8, 8px);
  width: 100%;
  min-width: 0;
}
.perfil-responsable-entrada {
  flex: 1 1 auto;
  width: 100%;
  max-width: 100%;
  min-width: 0;
  min-height: 36px;
  height: var(--tema-altura-control-escritorio, 36px);
  padding: 0 var(--tema-espaciado-8, 8px);
  box-sizing: border-box;
  border: 1px solid var(--tema-borde-fuerte, #56657A);
  border-radius: var(--tema-radio-control, 6px);
  background-color: var(--tema-superficie, #F8FAFC);
  color: var(--tema-texto-principal, #0F172A);
  font-family: inherit;
  font-size: var(--tema-texto-nivel-3, 14px);
}
.perfil-responsable-entrada input {
  width: 100%;
  max-width: 100%;
  min-width: 0;
  height: 100%;
  padding: 0;
  box-sizing: border-box;
  border: 0;
  border-radius: 0;
  background-color: transparent;
  color: var(--tema-texto-principal, #0F172A);
  font-family: inherit;
  font-size: var(--tema-texto-nivel-3, 14px);
  outline: none;
  box-shadow: none;
}
.perfil-responsable-entrada input::placeholder {
  color: var(--tema-texto-atenuado, #5B6B80);
  opacity: 1;
}
.perfil-responsable-boton {
  flex: 0 0 auto;
  min-height: 36px;
  height: var(--tema-altura-control-escritorio, 36px);
  min-width: 44px;
  padding: 0 var(--tema-espaciado-12, 12px);
  box-sizing: border-box;
  border: 1px solid var(--tema-borde-fuerte, #56657A);
  border-radius: var(--tema-radio-control, 6px);
  background-color: var(--tema-superficie, #F8FAFC);
  color: var(--tema-texto-principal, #0F172A);
  font-family: inherit;
  font-size: var(--tema-texto-nivel-3, 14px);
  font-weight: var(--tema-peso-medio, 500);
  cursor: pointer;
}
.perfil-responsable-boton:hover {
  background-color: var(--tema-superficie-hover, #E2E8F0);
}
.perfil-responsable-accion {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  flex: 0 0 auto;
  width: 32px;
  height: 32px;
  min-width: 32px;
  min-height: 32px;
  padding: 0;
  box-sizing: border-box;
  border: 1px solid transparent;
  border-radius: var(--tema-radio-control, 6px);
  background-color: transparent;
  color: var(--tema-texto-secundario, #475569);
  font-family: inherit;
  line-height: 1;
  cursor: pointer;
}
.perfil-responsable-accion:hover {
  background-color: var(--tema-superficie-hover, #E2E8F0);
  color: var(--tema-texto-principal, #0F172A);
}
.perfil-responsable-accion-eliminar {
  color: var(--tema-estado-error-texto, #7F1D1D);
}
.perfil-responsable-error {
  margin: var(--tema-espaciado-8, 8px) 0 0;
  color: var(--tema-estado-error-texto, #7F1D1D);
  font-size: var(--tema-texto-nivel-4, 12px);
  line-height: 1.25;
  min-width: 0;
  overflow-wrap: anywhere;
}
@media (max-width: 768px) {
  .perfil-responsable-chip,
  .perfil-responsable-opcion,
  .perfil-responsable-entrada,
  .perfil-responsable-boton {
    min-height: 44px !important;
    height: var(--tema-altura-control-movil, 44px) !important;
  }
  .perfil-responsable-accion {
    width: 44px !important;
    min-width: 44px !important;
    min-height: 44px !important;
    height: var(--tema-altura-control-movil, 44px) !important;
  }
  .perfil-responsable-popover {
    width: min(20rem, calc(100vw - 1.5rem)) !important;
    min-width: min(260px, calc(100vw - 1.5rem)) !important;
    max-width: calc(100vw - 1.5rem) !important;
  }
}
"""


def texto_chip(nombre: object) -> str:
    """Devuelve el texto visible del chip: el nombre o «Sin responsable» (RF-15)."""
    if isinstance(nombre, str):
        limpio = nombre.strip()
        if limpio:
            return limpio
    return TEXTO_SIN_RESPONSABLE


def inicial_avatar(nombre: object) -> str:
    """Devuelve la inicial en mayúscula del nombre; vacío si no hay nombre (RF-15)."""
    if isinstance(nombre, str):
        limpio = nombre.strip()
        if limpio:
            return limpio[0].upper()
    return ""


def nombre_accesible_chip(nombre: object) -> str:
    """Devuelve el nombre accesible en español del chip (RF-20)."""
    return f"{PREFIJO_RESPONSABLE_ACTIVO}{texto_chip(nombre)}"


def _elegir(condicion: Any, verdadero: Any, falso: Any) -> Any:
    """Elige entre dos valores o componentes, sea condición `Var` o booleana."""
    if isinstance(condicion, rx.Var):
        return rx.cond(condicion, verdadero, falso)
    return verdadero if bool(condicion) else falso


def _texto_limpio_valor(valor: Any) -> Any:
    """Texto recortado y seguro para `None` a partir de un literal o una `Var`."""
    if isinstance(valor, rx.Var):
        return valor.to_string(use_json=False).strip()
    return ("" if valor is None else str(valor)).strip()


def _texto_chip_valor(nombre: Any) -> Any:
    if isinstance(nombre, rx.Var):
        texto = _texto_limpio_valor(nombre)
        return rx.cond(texto, texto, TEXTO_SIN_RESPONSABLE)
    return texto_chip(nombre)


def _inicial_valor(nombre: Any) -> Any:
    if isinstance(nombre, rx.Var):
        texto = _texto_limpio_valor(nombre)
        return rx.cond(texto, texto[0].upper(), "")
    return inicial_avatar(nombre)


def _activo_valor(nombre: Any) -> Any:
    if isinstance(nombre, rx.Var):
        return _texto_limpio_valor(nombre) != ""
    return isinstance(nombre, str) and bool(nombre.strip())


def _sin_responsable_valor(nombre: Any) -> Any:
    if isinstance(nombre, rx.Var):
        return _texto_limpio_valor(nombre) == ""
    return not (isinstance(nombre, str) and bool(nombre.strip()))


def _nombre_accesible_valor(nombre: Any) -> Any:
    if isinstance(nombre, rx.Var):
        return PREFIJO_RESPONSABLE_ACTIVO + _texto_chip_valor(nombre)
    return nombre_accesible_chip(nombre)


def _coincide_valor(actual: Any, opcion: Any) -> Any:
    return _texto_limpio_valor(actual) == _texto_limpio_valor(opcion)


def etiqueta_renombrar_responsable(nombre: Any) -> Any:
    """Nombre accesible de la acción «Renombrar» con el responsable (RF-27)."""
    if isinstance(nombre, rx.Var):
        return PREFIJO_RENOMBRAR_RESPONSABLE + _texto_limpio_valor(nombre)
    return f"{PREFIJO_RENOMBRAR_RESPONSABLE}{_texto_limpio_valor(nombre)}"


def etiqueta_eliminar_responsable(nombre: Any) -> Any:
    """Nombre accesible de la acción «Eliminar» con el responsable (RF-27)."""
    if isinstance(nombre, rx.Var):
        return PREFIJO_ELIMINAR_RESPONSABLE + _texto_limpio_valor(nombre)
    return f"{PREFIJO_ELIMINAR_RESPONSABLE}{_texto_limpio_valor(nombre)}"


def _script_enfocar(id_elemento: str) -> str:
    return (
        "setTimeout(() => {"
        f" var el = document.getElementById({json.dumps(id_elemento)});"
        " if (el) { el.focus(); }"
        " }, 0);"
    )


def _opcion_responsable(
    etiqueta: Any,
    valor: Any,
    activa: Any,
    on_seleccionar: Any,
) -> rx.Component:
    """Opción de la lista de responsables con dos señales de activo (RF-17)."""
    return rx.el.button(
        rx.icon(
            "check",
            size=14,
            custom_attrs={"aria-hidden": "true"},
            style={
                "flex_shrink": "0",
                "visibility": _elegir(activa, "visible", "hidden"),
                "color": _VAR_ACENTO_FUERTE,
            },
        ),
        rx.el.span(
            etiqueta,
            class_name="perfil-responsable-opcion-nombre",
            style={
                "flex": "1 1 auto",
                "min_width": "0",
                "overflow": "hidden",
                "text_overflow": "ellipsis",
                "white_space": "nowrap",
            },
        ),
        type="button",
        role="option",
        class_name="perfil-responsable-opcion",
        on_click=on_seleccionar(valor),
        custom_attrs={
            "aria-selected": _elegir(activa, "true", "false"),
            "title": etiqueta,
        },
        style={
            "flex": "1 1 auto",
            "min_width": "0",
            "background_color": _elegir(activa, _VAR_ACENTO_SUAVE, "transparent"),
            "color": _elegir(activa, _VAR_ACENTO_FUERTE, _VAR_TEXTO_PRINCIPAL),
            "font_weight": "var(--tema-peso-medio, 500)",
        },
    )


def _opcion_sin_responsable(
    nombre: Any,
    on_seleccionar: Any,
) -> rx.Component:
    return _opcion_responsable(
        TEXTO_SIN_RESPONSABLE,
        "",
        _sin_responsable_valor(nombre),
        on_seleccionar,
    )


def _boton_accion_responsable(
    icono: str,
    etiqueta_accesible: Any,
    on_click: Any,
    *,
    clase: str,
    es_eliminar: bool = False,
) -> rx.Component:
    """Acción compacta de icono sobre un responsable (RF-27).

    El texto visible se sustituye por un icono decorativo; el nombre accesible
    y el `title` en español incluyen el responsable.
    """
    return rx.el.button(
        rx.icon(
            icono,
            size=16,
            custom_attrs={"aria-hidden": "true"},
        ),
        type="button",
        class_name=f"perfil-responsable-accion {clase}",
        on_click=on_click,
        custom_attrs={
            "aria-label": etiqueta_accesible,
            "title": etiqueta_accesible,
        },
        style={
            "display": "inline-flex",
            "align_items": "center",
            "justify_content": "center",
            "flex": "0 0 auto",
            "width": "32px",
            "height": "32px",
            "min_width": "32px",
            "min_height": "32px",
            "padding": "0",
            "box_sizing": "border-box",
            "border": "1px solid transparent",
            "border_radius": _VAR_RADIO_CONTROL,
            "background_color": "transparent",
            "color": _VAR_ERROR_TEXTO if es_eliminar else _VAR_TEXTO_SECUNDARIO,
            "font_family": "inherit",
            "line_height": "1",
            "cursor": "pointer",
        },
    )


def _fila_opcion_responsable(
    etiqueta: Any,
    valor: Any,
    activa: Any,
    on_seleccionar: Any,
    *,
    on_renombrar: Any = None,
    on_eliminar: Any = None,
) -> rx.Component:
    """Fila de responsable con la selección y las acciones opcionales (RF-27).

    Sin callbacks se devuelve solo la opción, conservando el comportamiento
    anterior del popover.
    """
    acciones: list[rx.Component] = []
    if on_renombrar is not None:
        acciones.append(
            _boton_accion_responsable(
                "pencil",
                etiqueta_renombrar_responsable(etiqueta),
                on_renombrar(valor),
                clase="perfil-responsable-accion-renombrar",
            )
        )
    if on_eliminar is not None:
        acciones.append(
            _boton_accion_responsable(
                "trash",
                etiqueta_eliminar_responsable(etiqueta),
                on_eliminar(valor),
                clase="perfil-responsable-accion-eliminar",
                es_eliminar=True,
            )
        )
    if not acciones:
        return _opcion_responsable(etiqueta, valor, activa, on_seleccionar)
    return rx.el.div(
        _opcion_responsable(etiqueta, valor, activa, on_seleccionar),
        *acciones,
        class_name="perfil-responsable-fila",
        style={
            "display": "flex",
            "flex_wrap": "nowrap",
            "align_items": "center",
            "gap": "var(--tema-espaciado-8, 8px)",
            "width": "100%",
            "min_width": "0",
        },
    )


def _entrada_alta(
    *,
    id_entrada: str,
    entrada: Any,
    on_cambiar_entrada: Any,
    descrita_por: str | None,
) -> rx.Component:
    """Campo de alta apilado del popover; asocia el error solo si existe (RF-18)."""
    attrs: dict[str, Any] = {"aria-label": ETIQUETA_ENTRADA}
    if descrita_por:
        attrs["aria-describedby"] = descrita_por
    return rx.input(
        id=id_entrada,
        value=entrada,
        on_change=on_cambiar_entrada,
        placeholder=PLACEHOLDER_ENTRADA,
        auto_complete="off",
        class_name="perfil-responsable-entrada",
        custom_attrs=attrs,
        style={
            "flex": "0 0 auto",
            "width": "100%",
            "max_width": "100%",
            "min_width": "0",
            "min_height": "36px",
            "height": _VAR_ALTURA_ESCRITORIO,
            "padding": "0 var(--tema-espaciado-8, 8px)",
            "box_sizing": "border-box",
            "border": f"1px solid {_VAR_BORDE_FUERTE}",
            "border_radius": _VAR_RADIO_CONTROL,
            "background_color": _VAR_SUPERFICIE,
            "color": _VAR_TEXTO_PRINCIPAL,
            "font_family": "inherit",
            "font_size": "var(--tema-texto-nivel-3, 14px)",
        },
    )


def perfil_responsable(
    *,
    nombre: Any,
    responsables: Any,
    entrada: Any,
    error: Any,
    abierto: Any,
    on_abrir: Any,
    on_cerrar: Any,
    on_seleccionar: Any,
    on_cambiar_entrada: Any,
    on_agregar: Any,
    on_renombrar: Any = None,
    on_eliminar: Any = None,
    id_prefijo: str = "perfil-responsable",
) -> rx.Component:
    """Chip de perfil con popover controlado del responsable (RF-15 a RF-20, RF-27).

    Args:
        nombre: Nombre del responsable activo (o `None` si no hay).
        responsables: Lista de nombres conocidos.
        entrada: Texto del campo corto de alta.
        error: Mensaje en español de validación o `None`.
        abierto: Booleano o `Var` que controla la apertura del popover.
        on_abrir: Handler del cambio de apertura del popover (abrir/cerrar).
        on_cerrar: Handler de cierre (Escape o clic fuera).
        on_seleccionar: Handler que recibe el nombre elegido en la lista.
        on_cambiar_entrada: Handler del cambio de texto del campo de alta.
        on_agregar: Handler del botón «Agregar».
        on_renombrar: Handler opcional que recibe el responsable a renombrar;
            sin él no se muestran las acciones de la lista.
        on_eliminar: Handler opcional que recibe el responsable a eliminar;
            sin él no se muestran las acciones de la lista.
        id_prefijo: Prefijo único para los `id` HTML de cada instancia.
    """
    id_chip = f"{id_prefijo}-chip"
    id_entrada = f"{id_prefijo}-entrada"
    id_error = f"{id_prefijo}-error"
    texto_visible = _texto_chip_valor(nombre)
    inicial = _inicial_valor(nombre)
    activo = _activo_valor(nombre)
    etiqueta_accesible = _nombre_accesible_valor(nombre)

    avatar = _elegir(
        activo,
        rx.el.span(
            inicial,
            class_name="perfil-responsable-inicial",
            custom_attrs={"aria-hidden": "true"},
        ),
        rx.icon(
            "user",
            size=14,
            custom_attrs={"aria-hidden": "true"},
        ),
    )

    opciones = rx.el.div(
        _opcion_sin_responsable(nombre, on_seleccionar),
        rx.foreach(
            responsables,
            lambda opcion: _fila_opcion_responsable(
                opcion,
                opcion,
                _coincide_valor(nombre, opcion),
                on_seleccionar,
                on_renombrar=on_renombrar,
                on_eliminar=on_eliminar,
            ),
        ),
        role="listbox",
        custom_attrs={"aria-label": ETIQUETA_LISTA_RESPONSABLES},
        class_name="perfil-responsable-opciones",
        style={
            "display": "flex",
            "flex_direction": "column",
            "gap": "var(--tema-espaciado-8, 8px)",
            "min_width": "0",
        },
    )

    error_visible = _elegir(
        error,
        rx.el.p(
            error,
            id=id_error,
            role="alert",
            class_name="perfil-responsable-error",
            style={
                "margin": "var(--tema-espaciado-8, 8px) 0 0",
                "color": _VAR_ERROR_TEXTO,
                "font_size": "var(--tema-texto-nivel-4, 12px)",
                "line_height": "1.25",
                "min_width": "0",
                "overflow_wrap": "anywhere",
            },
        ),
        rx.fragment(),
    )

    return rx.fragment(
        rx.el.style(ESTILOS_PERFIL_RESPONSABLE),
        rx.popover.root(
            rx.popover.trigger(
                rx.el.button(
                    rx.el.span(
                        avatar,
                    class_name="perfil-responsable-avatar",
                    style={
                        "display": "inline-flex",
                        "align_items": "center",
                        "justify_content": "center",
                        "width": "1.5rem",
                        "height": "1.5rem",
                        "flex": "0 0 auto",
                        "overflow": "hidden",
                        "border_radius": "9999px",
                        "background_color": _VAR_SUPERFICIE_HOVER,
                        "color": _VAR_TEXTO_SECUNDARIO,
                        "font_size": "var(--tema-texto-nivel-4, 12px)",
                        "font_weight": "var(--tema-peso-medio, 500)",
                    },
                ),
                rx.el.span(
                    texto_visible,
                    class_name="perfil-responsable-nombre",
                    style={
                        "flex": "1 1 auto",
                        "min_width": "0",
                        "overflow": "hidden",
                        "text_overflow": "ellipsis",
                        "white_space": "nowrap",
                        "color": _VAR_TEXTO_PRINCIPAL,
                        "font_size": "var(--tema-texto-nivel-3, 14px)",
                        "font_weight": "var(--tema-peso-medio, 500)",
                    },
                ),
                    rx.icon(
                        "chevron-down",
                        size=14,
                        custom_attrs={"aria-hidden": "true"},
                        style={
                            "flex": "0 0 auto",
                            "color": _VAR_TEXTO_SECUNDARIO,
                        },
                    ),
                    type="button",
                ),
                id=id_chip,
                class_name="perfil-responsable-chip",
                custom_attrs={
                    "aria-label": etiqueta_accesible,
                    "aria-expanded": _elegir(abierto, "true", "false"),
                    "title": texto_visible,
                },
                style={
                    "display": "flex",
                    "align_items": "center",
                    "gap": "var(--tema-espaciado-8, 8px)",
                    "width": "100%",
                    "max_width": "100%",
                    "min_width": "0",
                    "min_height": "36px",
                    "height": _VAR_ALTURA_ESCRITORIO,
                    "padding": "0 var(--tema-espaciado-8, 8px)",
                    "box_sizing": "border-box",
                    "border": f"1px solid {_VAR_BORDE_FUERTE}",
                    "border_radius": _VAR_RADIO_CONTROL,
                    "background_color": _VAR_SUPERFICIE,
                    "color": _VAR_TEXTO_PRINCIPAL,
                    "font_family": "inherit",
                    "font_size": "var(--tema-texto-nivel-3, 14px)",
                    "font_weight": "var(--tema-peso-medio, 500)",
                    "line_height": "1.2",
                    "text_align": "left",
                    "cursor": "pointer",
                },
            ),
            rx.popover.content(
                rx.el.div(
                    opciones,
                    rx.el.hr(
                        class_name="perfil-responsable-divisor",
                        style={
                            "width": "100%",
                            "height": "1px",
                            "margin": "var(--tema-espaciado-8, 8px) 0",
                            "border": "0",
                            "background_color": _VAR_BORDE,
                        },
                    ),
                    rx.el.div(
                        _elegir(
                            error,
                            _entrada_alta(
                                id_entrada=id_entrada,
                                entrada=entrada,
                                on_cambiar_entrada=on_cambiar_entrada,
                                descrita_por=id_error,
                            ),
                            _entrada_alta(
                                id_entrada=id_entrada,
                                entrada=entrada,
                                on_cambiar_entrada=on_cambiar_entrada,
                                descrita_por=None,
                            ),
                        ),
                        rx.el.button(
                            TEXTO_BOTON_AGREGAR,
                            type="button",
                            class_name="perfil-responsable-boton",
                            on_click=on_agregar,
                            style={
                                "flex": "0 0 auto",
                                "width": "100%",
                                "min_height": "36px",
                                "height": _VAR_ALTURA_ESCRITORIO,
                                "min_width": "44px",
                                "padding": "0 var(--tema-espaciado-12, 12px)",
                                "box_sizing": "border-box",
                                "border": f"1px solid {_VAR_BORDE_FUERTE}",
                                "border_radius": _VAR_RADIO_CONTROL,
                                "background_color": _VAR_SUPERFICIE,
                                "color": _VAR_TEXTO_PRINCIPAL,
                                "font_family": "inherit",
                                "font_size": "var(--tema-texto-nivel-3, 14px)",
                                "font_weight": "var(--tema-peso-medio, 500)",
                                "cursor": "pointer",
                            },
                        ),
                        class_name="perfil-responsable-alta",
                        style={
                            "display": "flex",
                            "flex_direction": "column",
                            "align_items": "stretch",
                            "gap": "var(--tema-espaciado-8, 8px)",
                            "width": "100%",
                            "min_width": "0",
                        },
                    ),
                    error_visible,
                    style={
                        "display": "flex",
                        "flex_direction": "column",
                        "min_width": "0",
                    },
                ),
                side="top",
                align="start",
                side_offset=8,
                collision_padding=12,
                avoid_collisions=True,
                class_name="perfil-responsable-popover",
                custom_attrs={
                    "onOpenAutoFocus": rx.Var(
                        _js_expr=(
                            f"(event) => {{ event.preventDefault(); "
                            f"var el = document.getElementById({json.dumps(id_chip)}); "
                            f"if (el) {{ el.focus(); }} }}"
                        )
                    ),
                    "onCloseAutoFocus": rx.Var(
                        _js_expr=(
                            f"(event) => {{ event.preventDefault(); "
                            f"setTimeout(() => {{ "
                            f"if (document.querySelector('[aria-modal=\"true\"]')) "
                            f"{{ return; }} "
                            f"var el = document.getElementById({json.dumps(id_chip)}); "
                            f"if (el) {{ el.focus(); }} }}, 0); }}"
                        )
                    ),
                },
                on_escape_key_down=on_cerrar,
                on_pointer_down_outside=on_cerrar,
                style={
                    "z_index": 60,
                    "background_color": _VAR_PORTAL_FONDO,
                    "color": _VAR_TEXTO_PRINCIPAL,
                    "border": f"1px solid {_VAR_BORDE}",
                    "border_radius": _VAR_RADIO_CONTROL,
                    "width": "min(20rem, calc(100vw - 1.5rem))",
                    "min_width": "min(260px, calc(100vw - 1.5rem))",
                    "max_width": "calc(100vw - 1.5rem)",
                    "overflow_y": "auto",
                    "box_sizing": "border-box",
                    "padding": "var(--tema-espaciado-16, 16px)",
                },
            ),
            open=abierto,
            on_open_change=on_abrir,
        ),
    )
