"""Botón compacto de alternancia binaria de tema claro/oscuro (RF-21 a RF-25).

Componente de aplicación con un único botón que alterna entre modo claro y
modo oscuro usando `set_color_mode` del proveedor de Reflex, sin estado
intermedio ni recarga de la página. El icono de destino (luna al pasar a oscuro
y sol al pasar a claro) y su texto accesible se derivan de las funciones puras
de `tema.py`; la transición CSS de rotación, escala y fundido dura 275 ms y se
desactiva con `prefers-reduced-motion`.
"""

from __future__ import annotations

from typing import Any

import reflex as rx
from reflex_base.style import set_color_mode

from inventario_ibe import tema

# Variables CSS de la paleta de tema con reserva clara.
_VAR_SUPERFICIE = "var(--tema-superficie, #F8FAFC)"
_VAR_SUPERFICIE_HOVER = "var(--tema-superficie-hover, #E2E8F0)"
_VAR_TEXTO_PRINCIPAL = "var(--tema-texto-principal, #0F172A)"
_VAR_BORDE_FUERTE = "var(--tema-borde-fuerte, #56657A)"
_VAR_ANILLO_FOCO = "var(--tema-anillo-foco, #1D4E89)"
_VAR_RADIO_CONTROL = "var(--tema-radio-control, 6px)"
_VAR_ALTURA_ESCRITORIO = "var(--tema-altura-control-escritorio, 36px)"
_VAR_ALTURA_MOVIL = "var(--tema-altura-control-movil, 44px)"

ESTILOS_BOTON_TEMA = """
.boton-tema {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  flex: 0 0 auto;
  width: var(--tema-altura-control-escritorio, 36px);
  height: var(--tema-altura-control-escritorio, 36px);
  min-width: var(--tema-altura-control-escritorio, 36px);
  min-height: var(--tema-altura-control-escritorio, 36px);
  padding: 0;
  box-sizing: border-box;
  border: 1px solid var(--tema-borde-fuerte, #56657A);
  border-radius: var(--tema-radio-control, 6px);
  background-color: var(--tema-superficie, #F8FAFC);
  color: var(--tema-texto-principal, #0F172A);
  cursor: pointer;
}
.boton-tema:hover {
  background-color: var(--tema-superficie-hover, #E2E8F0);
}
.boton-tema:focus-visible {
  outline: 2px solid var(--tema-anillo-foco, #1D4E89);
  outline-offset: 2px;
}
.boton-tema-iconos {
  position: relative;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 20px;
  height: 20px;
}
.boton-tema-icono {
  position: absolute;
  inset: 0;
  transition: transform 275ms ease, opacity 275ms ease;
}
.boton-tema-icono-sol {
  opacity: 0;
  transform: rotate(-90deg) scale(0.6);
}
.boton-tema-icono-luna {
  opacity: 1;
  transform: rotate(0deg) scale(1);
}
.boton-tema[data-modo="dark"] .boton-tema-icono-sol {
  opacity: 1;
  transform: rotate(0deg) scale(1);
}
.boton-tema[data-modo="dark"] .boton-tema-icono-luna {
  opacity: 0;
  transform: rotate(90deg) scale(0.6);
}
@media (max-width: 768px) {
  .boton-tema {
    width: var(--tema-altura-control-movil, 44px) !important;
    height: var(--tema-altura-control-movil, 44px) !important;
    min-width: var(--tema-altura-control-movil, 44px) !important;
    min-height: var(--tema-altura-control-movil, 44px) !important;
  }
}
@media (prefers-reduced-motion: reduce) {
  .boton-tema-icono {
    transition: none;
  }
}
"""


def _etiqueta_destino(es_oscuro: Any) -> Any:
    """Texto accesible y tooltip del modo destino según el modo activo (RF-22)."""
    if isinstance(es_oscuro, rx.Var):
        return rx.cond(
            es_oscuro,
            tema.texto_boton_tema("dark"),
            tema.texto_boton_tema("light"),
        )
    return tema.texto_boton_tema("dark" if es_oscuro else "light")


def _icono_destino(es_oscuro: Any) -> Any:
    """Icono Lucide del modo destino derivado de la función pura del tema."""
    if isinstance(es_oscuro, rx.Var):
        return rx.cond(
            es_oscuro,
            tema.icono_boton_tema("dark"),
            tema.icono_boton_tema("light"),
        )
    return tema.icono_boton_tema("dark" if es_oscuro else "light")


def boton_tema(*, id_prefijo: str = "boton-tema") -> rx.Component:
    """Botón compacto sol/luna que alterna el modo de forma binaria (RF-21, RF-22).

    Args:
        id_prefijo: Identificador HTML único del botón en cada instancia.
    """
    es_oscuro = rx.color_mode == "dark"
    etiqueta = _etiqueta_destino(es_oscuro)
    icono_destino = _icono_destino(es_oscuro)

    return rx.fragment(
        rx.el.style(ESTILOS_BOTON_TEMA),
        rx.el.button(
            rx.el.span(
                rx.icon("sun", size=18, stroke_width=2, class_name="boton-tema-icono boton-tema-icono-sol", custom_attrs={"aria-hidden": "true"}),
                rx.icon("moon", size=18, stroke_width=2, class_name="boton-tema-icono boton-tema-icono-luna", custom_attrs={"aria-hidden": "true"}),
                class_name="boton-tema-iconos",
                custom_attrs={"aria-hidden": "true"},
                style={
                    "position": "relative",
                    "display": "inline-flex",
                    "align_items": "center",
                    "justify_content": "center",
                    "width": "20px",
                    "height": "20px",
                },
            ),
            id=id_prefijo,
            type="button",
            class_name="boton-tema",
            on_click=set_color_mode(rx.cond(rx.color_mode == "dark", "light", "dark")),
            custom_attrs={
                "aria-label": etiqueta,
                "title": etiqueta,
                "data-modo": rx.cond(es_oscuro, "dark", "light"),
                "data-icono": icono_destino,
            },
            style={
                "display": "inline-flex",
                "align_items": "center",
                "justify_content": "center",
                "flex": "0 0 auto",
                "width": _VAR_ALTURA_ESCRITORIO,
                "height": _VAR_ALTURA_ESCRITORIO,
                "min_width": _VAR_ALTURA_ESCRITORIO,
                "min_height": _VAR_ALTURA_ESCRITORIO,
                "padding": "0",
                "box_sizing": "border-box",
                "border": f"1px solid {_VAR_BORDE_FUERTE}",
                "border_radius": _VAR_RADIO_CONTROL,
                "background_color": _VAR_SUPERFICIE,
                "color": _VAR_TEXTO_PRINCIPAL,
                "font_weight": "var(--tema-peso-medio, 500)",
                "cursor": "pointer",
            },
        ),
    )
