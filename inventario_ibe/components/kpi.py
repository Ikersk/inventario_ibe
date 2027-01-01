"""Tarjetas KPI clicables con estado activo accesible (RF-1, RF-3, RF-4, RF-12, RF-13).

Componente desacoplado del inventario: recibe la etiqueta, el conteo, el
estado activo, un icono opcional y el evento de clic como primitivos o `Var`
de Reflex. Las tarjetas usan el nivel 3 de superficie (`superficie_tarjeta`)
con borde fino; la tarjeta activa añade relleno suave y borde completo sin
cambiar el peso tipográfico, y expone su estado con `aria-pressed`.
"""

from __future__ import annotations

from typing import Any

import reflex as rx

AUSENTE = "—"

# Tokens de la paleta de tema con reserva clara (RF-19, RF-21).
_TEMA_TEXTO_PRINCIPAL = "var(--tema-texto-principal, #0F172A)"
_TEMA_TEXTO_SECUNDARIO = "var(--tema-texto-secundario, #475569)"
_TEMA_ACENTO = "var(--tema-acento, #1D4E89)"
_TEMA_ACENTO_FUERTE = "var(--tema-acento-fuerte, #1C4A82)"
_TEMA_ACENTO_SUAVE = "var(--tema-acento-suave, #DDE4ED)"
_TEMA_SUPERFICIE_TARJETA = "var(--tema-superficie-tarjeta, #F8FAFC)"
_TEMA_BORDE_FUERTE = "var(--tema-borde-fuerte, #56657A)"

#: Reglas de foco visibles para las tarjetas KPI (RNF-4).
ESTILOS_KPI = """
.kpi-tarjeta:focus-visible {
  outline: 2px solid var(--tema-anillo-foco, #1D4E89);
  outline-offset: 2px;
}
.kpi-tarjeta {
  transition: background-color 120ms ease, border-color 120ms ease;
}
"""


def _elegir(condicion: Any, verdadero: Any, falso: Any) -> Any:
    if isinstance(condicion, rx.Var):
        return rx.cond(condicion, verdadero, falso)
    return verdadero if bool(condicion) else falso


def _conteo_legible(conteo: Any) -> Any:
    """Muestra el conteo global o `—` cuando es `None` (RF-34, RF-47)."""
    if isinstance(conteo, rx.Var):
        texto = conteo.to(str)
        return rx.cond(conteo.is_none(), AUSENTE, texto)
    return AUSENTE if conteo is None else str(conteo)


def _icono_kpi(icono: str) -> rx.Component:
    """Icono decorativo discreto de la tarjeta KPI (RF-3)."""
    return rx.icon(
        icono,
        size=16,
        stroke_width=2,
        custom_attrs={"aria-hidden": "true"},
        style={
            "flex_shrink": 0,
            "color": _TEMA_TEXTO_SECUNDARIO,
        },
    )


def tarjeta_kpi(
    etiqueta: Any,
    conteo: Any,
    activa: Any,
    *,
    on_click: Any,
    icono: str | None = None,
    etiqueta_accesible: Any = None,
) -> rx.Component:
    """Tarjeta KPI clicable con estado activo visual y accesible (RF-1, RF-4).

    Args:
        etiqueta: Texto visible de la tarjeta.
        conteo: Conteo global (int o Var) o `None`/Var opcional para `—`.
        activa: Booleano o `Var` que indica si la tarjeta está activa.
        on_click: Evento de clic que aplica el filtro correspondiente.
        icono: Nombre de icono Lucide opcional, decorativo (no lo anuncia el
            lector de pantalla).
        etiqueta_accesible: Nombre accesible opcional de la tarjeta; si es
            `None` se usa el del contenido visible.
    """
    estilo = {
        "display": "flex",
        "align_items": "center",
        "justify_content": "space-between",
        "gap": "var(--tema-espaciado-8, 8px)",
        "width": "100%",
        "min_width": "0",
        "min_height": "var(--tema-altura-control-escritorio, 36px)",
        "padding": "var(--tema-espaciado-12, 12px)",
        "border": "1px solid",
        "border_radius": "var(--tema-radio-control, 6px)",
        "box_sizing": "border-box",
        "border_color": _elegir(activa, _TEMA_ACENTO, _TEMA_BORDE_FUERTE),
        "background_color": _elegir(
            activa, _TEMA_ACENTO_SUAVE, _TEMA_SUPERFICIE_TARJETA
        ),
        "color": _elegir(activa, _TEMA_ACENTO_FUERTE, _TEMA_TEXTO_PRINCIPAL),
        "font_family": "inherit",
        "font_size": "var(--tema-texto-nivel-4, 12px)",
        "font_weight": "var(--tema-peso-medio, 500)",
        "text_align": "left",
        "cursor": "pointer",
        "overflow_wrap": "anywhere",
        "transition": "background-color 120ms ease, border-color 120ms ease",
    }

    etiqueta_hijos: list[rx.Component] = []
    if icono is not None:
        etiqueta_hijos.append(_icono_kpi(icono))
    etiqueta_hijos.append(
        rx.el.span(
            etiqueta,
            style={
                "min_width": "0",
                "line_height": "1.25",
                "overflow_wrap": "anywhere",
            },
        )
    )

    atributos: dict[str, Any] = {
        "aria-pressed": _elegir(activa, "true", "false"),
    }
    if etiqueta_accesible is not None:
        atributos["aria-label"] = etiqueta_accesible

    return rx.el.button(
        rx.el.span(
            *etiqueta_hijos,
            style={
                "display": "flex",
                "align_items": "center",
                "gap": "var(--tema-espaciado-8, 8px)",
                "flex": "1 1 auto",
                "min_width": "0",
            },
        ),
        rx.el.span(
            _conteo_legible(conteo),
            style={
                "flex_shrink": 0,
                "font_size": "var(--tema-texto-nivel-2, 20px)",
                "font_weight": "var(--tema-peso-semi, 600)",
                "font_variant_numeric": "tabular-nums",
                "line_height": "1.1",
            },
        ),
        type="button",
        class_name="kpi-tarjeta",
        on_click=on_click,
        custom_attrs=atributos,
        style=estilo,
    )
