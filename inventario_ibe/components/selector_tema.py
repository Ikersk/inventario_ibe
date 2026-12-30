"""Selector de tema accesible y reutilizable (RF-1, RF-6, RF-14 a RF-18).

Ofrece dos variantes del mismo grupo `role="radiogroup"` con tres opciones
`role="radio"` en orden Claro, Oscuro y Sistema:

- completa (`compacto=False`): texto visible en escritorio;
- compacta (`compacto=True`): iconos Lucide de sol, luna y monitor con
  `aria-hidden="true"`, `title` y nombre accesible en español para móvil.

La preferencia se sincroniza con el proveedor de color mode de Reflex
(`rx.color_mode` / `set_color_mode`), que persiste en `localStorage["theme"]`.
Incluye roving tabindex, flechas para mover foco y seleccionar, foco visible
con el token `anillo_foco`, dos señales visuales para la opción activa (borde,
fondo y marca) y anuncio del modo efectivo en «Sistema». No lee datos del
inventario: solo usa variables CSS de la paleta con reserva clara.
"""

from __future__ import annotations

from typing import Any

import reflex as rx
from reflex_base.style import set_color_mode

_ETIQUETA_GRUPO = "Tema de la interfaz"
_TEXTO_MODO_CLARO = "Modo activo: claro"
_TEXTO_MODO_OSCURO = "Modo activo: oscuro"

#: (valor de preferencia, etiqueta accesible, icono Lucide) en orden RF-1.
_PREFERENCIAS_TEMA: tuple[tuple[str, str, str], ...] = (
    ("light", "Claro", "sun"),
    ("dark", "Oscuro", "moon"),
    ("system", "Sistema", "monitor"),
)

_VAR_SUPERFICIE = "var(--tema-superficie, #FFFFFF)"
_VAR_TEXTO_PRINCIPAL = "var(--tema-texto-principal, #111827)"
_VAR_TEXTO_SECUNDARIO = "var(--tema-texto-secundario, #4B5563)"
_VAR_BORDE_FUERTE = "var(--tema-borde-fuerte, #6B7280)"
_VAR_ACENTO = "var(--tema-acento, #1D4ED8)"
_VAR_ACENTO_FUERTE = "var(--tema-acento-fuerte, #1E3A8A)"
_VAR_ACENTO_SUAVE = "var(--tema-acento-suave, #DBEAFE)"

#: Navegación con flechas entre radios del grupo; no intercepta Enter/Espacio.
_JS_TECLAS_SELECTOR = (
    "(event) => {"
    " var tecla = event.key;"
    " if (tecla !== 'ArrowLeft' && tecla !== 'ArrowRight'"
    " && tecla !== 'ArrowUp' && tecla !== 'ArrowDown') { return; }"
    " event.preventDefault();"
    " var grupo = event.currentTarget.closest('[role=\"radiogroup\"]');"
    " if (!grupo) { return; }"
    " var opciones = Array.prototype.slice.call("
    "grupo.querySelectorAll('[role=\"radio\"]'));"
    " var indice = opciones.indexOf(event.currentTarget);"
    " if (indice < 0) { return; }"
    " var paso = (tecla === 'ArrowRight' || tecla === 'ArrowDown') ? 1 : -1;"
    " var destino = opciones[(indice + paso + opciones.length) % opciones.length];"
    " if (destino) { destino.focus(); destino.click(); }"
    "}"
)

#: Estilos del selector con variables CSS de tema y reservas claras.
ESTILOS_SELECTOR_TEMA = """
.rx-selector-tema {
  position: relative;
}
.rx-selector-tema-grupo {
  display: flex;
  align-items: center;
  gap: 0.25rem;
  width: 100%;
  max-width: 100%;
  min-width: 0;
}
.rx-selector-tema--compacto .rx-selector-tema-grupo {
  width: auto;
  flex-wrap: nowrap;
}
.rx-selector-tema-opcion {
  box-sizing: border-box;
  align-items: center;
  justify-content: center;
  gap: 0.25rem;
  min-height: 2.75rem;
  min-width: 2.75rem;
  border-radius: 8px;
  font-family: inherit;
  line-height: 1.1;
  cursor: pointer;
  position: relative;
}
.rx-selector-tema-opcion:focus-visible {
  outline: 2px solid var(--tema-anillo-foco, #1D4ED8);
  outline-offset: 2px;
}
.rx-selector-tema-marca {
  visibility: hidden;
  position: absolute;
  top: 0.15rem;
  right: 0.25rem;
  font-size: 0.6rem;
  font-weight: 700;
  line-height: 1;
  pointer-events: none;
}
.rx-selector-tema-opcion[aria-checked="true"] .rx-selector-tema-marca {
  visibility: visible;
}
.rx-selector-tema-estado {
  color: var(--tema-texto-secundario, #4B5563);
  font-size: 0.75rem;
  line-height: 1.2;
  min-width: 0;
  overflow-wrap: anywhere;
}
.rx-selector-tema-sr {
  position: absolute;
  width: 1px;
  height: 1px;
  padding: 0;
  margin: -1px;
  overflow: hidden;
  clip: rect(0, 0, 0, 0);
  white-space: nowrap;
  border: 0;
}
"""


def fijar_modo(modo: str) -> Any:
    """Ayudante aislado que fija el modo en el proveedor de Reflex (RF-5, RF-6).

    Acepta únicamente ``"light"``, ``"dark"`` o ``"system"`` y devuelve el evento
    ``set_color_mode`` del proveedor, sin leer ni escribir datos del inventario.
    """
    if modo not in ("light", "dark", "system"):
        raise ValueError(f"Modo de tema no reconocido: {modo!r}")
    return set_color_mode(modo)


def _elegir(condicion: Any, verdadero: Any, falso: Any) -> Any:
    if isinstance(condicion, rx.Var):
        return rx.cond(condicion, verdadero, falso)
    return verdadero if bool(condicion) else falso


def _opcion_tema(
    preferencia: str,
    etiqueta: str,
    icono: str,
    *,
    compacto: bool,
) -> rx.Component:
    activa = rx.color_mode == preferencia
    estilo: dict[str, Any] = {
        "display": "inline-flex",
        "align_items": "center",
        "justify_content": "center",
        "gap": "0.25rem",
        "min_height": "2.75rem",
        "min_width": "2.75rem",
        "border": "1px solid",
        "border_color": _elegir(activa, _VAR_ACENTO, _VAR_BORDE_FUERTE),
        "border_radius": "8px",
        "background_color": _elegir(activa, _VAR_ACENTO_SUAVE, _VAR_SUPERFICIE),
        "color": _elegir(activa, _VAR_ACENTO_FUERTE, _VAR_TEXTO_PRINCIPAL),
        "font_family": "inherit",
        "font_size": "0.75rem",
        "font_weight": _elegir(activa, "700", "600"),
        "line_height": "1.1",
        "cursor": "pointer",
        "position": "relative",
        "box_sizing": "border-box",
    }
    if compacto:
        estilo.update(
            {
                "width": "2.75rem",
                "flex": "0 0 auto",
                "padding": "0",
            }
        )
        contenido: Any = rx.icon(
            icono,
            size=20,
            stroke_width=2,
            custom_attrs={"aria-hidden": "true"},
        )
    else:
        estilo.update(
            {
                "flex": "1 1 0",
                "padding": "0.4rem 0.35rem",
                "overflow_wrap": "anywhere",
            }
        )
        contenido = rx.el.span(
            etiqueta,
            style={
                "min_width": "0",
                "overflow_wrap": "anywhere",
                "white_space": "nowrap",
            },
        )

    marca = rx.el.span(
        "✓",
        class_name="rx-selector-tema-marca",
        custom_attrs={"aria-hidden": "true"},
    )
    atributos: dict[str, Any] = {
        "aria-label": etiqueta,
        "aria-checked": _elegir(activa, "true", "false"),
        "onKeyDown": rx.Var(_js_expr=_JS_TECLAS_SELECTOR),
    }
    if compacto:
        atributos["title"] = etiqueta

    return rx.el.button(
        contenido,
        marca,
        type="button",
        role="radio",
        class_name="rx-selector-tema-opcion",
        tab_index=_elegir(activa, 0, -1),
        on_click=fijar_modo(preferencia),
        custom_attrs=atributos,
        style=estilo,
    )


def selector_tema(
    *,
    compacto: bool = False,
    class_name: str | None = None,
) -> rx.Component:
    """Selector de tema segmentado de tres estados (RF-1, RF-14 a RF-18).

    Args:
        compacto: Si es ``True``, renderiza la variante compacta de móvil con
            iconos sol/luna/monitor; si es ``False``, la variante completa de
            escritorio con texto visible.
        class_name: Clase CSS opcional para el contenedor exterior.
    """
    opciones = [
        _opcion_tema(preferencia, etiqueta, icono, compacto=compacto)
        for preferencia, etiqueta, icono in _PREFERENCIAS_TEMA
    ]

    grupo = rx.el.div(
        *opciones,
        role="radiogroup",
        class_name="rx-selector-tema-grupo",
        custom_attrs={"aria-label": _ETIQUETA_GRUPO},
    )

    texto_estado = _elegir(
        rx.color_mode == "system",
        rx.color_mode_cond(light=_TEXTO_MODO_CLARO, dark=_TEXTO_MODO_OSCURO),
        "",
    )
    estado = rx.el.span(
        texto_estado,
        role="status",
        class_name=(
            "rx-selector-tema-estado rx-selector-tema-sr"
            if compacto
            else "rx-selector-tema-estado"
        ),
        custom_attrs={"aria-live": "polite"},
    )

    clases = [
        "rx-selector-tema",
        "rx-selector-tema--compacto" if compacto else "rx-selector-tema--completo",
    ]
    if class_name:
        clases.append(class_name)

    return rx.el.div(
        rx.el.style(ESTILOS_SELECTOR_TEMA),
        grupo,
        estado,
        class_name=" ".join(clases),
        style={
            "display": "flex",
            "flex_direction": "column",
            "align_items": "stretch" if not compacto else "flex-start",
            "gap": "0.25rem",
            "width": "auto" if compacto else "100%",
            "max_width": "100%",
            "min_width": "0",
            "position": "relative",
        },
    )
