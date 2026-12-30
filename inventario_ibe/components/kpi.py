"""Tarjetas KPI clicables con estado activo accesible (RF-10 a RF-18).

Componente desacoplado del inventario: recibe la etiqueta, el conteo, el
estado activo y el evento de clic como primitivos o `Var` de Reflex. La
tarjeta activa se distingue con dos señales visuales (borde y fondo) además de
mayor peso tipográfico, y expone su estado con `aria-pressed`.
"""

from __future__ import annotations

from typing import Any

import reflex as rx

AUSENTE = "—"

# Tokens de la paleta de tema con reserva clara (RF-19, RF-21).
_TEMA_TEXTO_PRINCIPAL = "var(--tema-texto-principal, #111827)"
_TEMA_ACENTO = "var(--tema-acento, #1D4ED8)"
_TEMA_ACENTO_FUERTE = "var(--tema-acento-fuerte, #1E3A8A)"
_TEMA_ACENTO_SUAVE = "var(--tema-acento-suave, #DBEAFE)"
_TEMA_SUPERFICIE = "var(--tema-superficie, #FFFFFF)"
_TEMA_BORDE_FUERTE = "var(--tema-borde-fuerte, #6B7280)"

#: Reglas de foco visibles para las tarjetas KPI (RNF-4).
ESTILOS_KPI = """
.kpi-tarjeta:focus-visible {
  outline: 2px solid var(--tema-anillo-foco, #1D4ED8);
  outline-offset: 2px;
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


def tarjeta_kpi(
    etiqueta: Any,
    conteo: Any,
    activa: Any,
    *,
    on_click: Any,
) -> rx.Component:
    """Tarjeta KPI clicable con estado activo visual y accesible (RF-15).

    Args:
        etiqueta: Texto visible de la tarjeta.
        conteo: Conteo global (int o Var) o `None`/Var opcional para `—`.
        activa: Booleano o `Var` que indica si la tarjeta está activa.
        on_click: Evento de clic que aplica el filtro correspondiente.
    """
    estilo = {
        "display": "flex",
        "align_items": "center",
        "justify_content": "space-between",
        "gap": "0.5rem",
        "width": "100%",
        "min_width": "0",
        "min_height": "2.75rem",
        "padding": "0.65rem 0.8rem",
        "border": "1px solid",
        "border_radius": "8px",
        "box_sizing": "border-box",
        "border_color": _elegir(activa, _TEMA_ACENTO, _TEMA_BORDE_FUERTE),
        "background_color": _elegir(activa, _TEMA_ACENTO_SUAVE, _TEMA_SUPERFICIE),
        "color": _elegir(activa, _TEMA_ACENTO_FUERTE, _TEMA_TEXTO_PRINCIPAL),
        "font_family": "inherit",
        "font_size": "0.8125rem",
        "font_weight": _elegir(activa, "700", "600"),
        "text_align": "left",
        "cursor": "pointer",
        "overflow_wrap": "anywhere",
    }

    return rx.el.button(
        rx.el.span(
            etiqueta,
            style={
                "flex": "1 1 auto",
                "min_width": "0",
                "line_height": "1.25",
                "overflow_wrap": "anywhere",
            },
        ),
        rx.el.span(
            _conteo_legible(conteo),
            style={
                "flex_shrink": 0,
                "font_size": "1.0625rem",
                "font_weight": "700",
                "font_variant_numeric": "tabular-nums",
                "line_height": "1.1",
            },
        ),
        type="button",
        class_name="kpi-tarjeta",
        on_click=on_click,
        custom_attrs={
            "aria-pressed": _elegir(activa, "true", "false"),
        },
        style=estilo,
    )
