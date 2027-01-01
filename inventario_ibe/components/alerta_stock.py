"""Etiqueta reutilizable de alerta de stock (RF-24, RF-25).

Componente aislado y parametrizado por estado (`"stock_bajo"` o `"agotado"`):
muestra una etiqueta textual en español con nombre accesible y colores ámbar o
rojo tomados de los tokens de tema con reserva clara. No importa modelos, estado
ni datos del inventario.
"""

from __future__ import annotations

from typing import Any

import reflex as rx

#: Textos visibles y accesibles por defecto en español (RNF-5).
TEXTO_STOCK_BAJO = "Stock bajo"
TEXTO_AGOTADO = "Agotado"

ESTILOS_ALERTA_STOCK = """
.alerta-stock {
  display: inline-flex;
  align-items: center;
  min-height: 1.5rem;
  max-width: 100%;
  padding: var(--tema-espaciado-8, 8px) var(--tema-espaciado-8, 8px);
  border: 1px solid;
  border-radius: 999px;
  font-family: inherit;
  font-size: var(--tema-texto-nivel-4, 12px);
  font-weight: var(--tema-peso-medio, 500);
  line-height: 1.2;
  min-width: 0;
  overflow-wrap: anywhere;
}
.alerta-stock--bajo {
  background-color: var(--tema-alerta-ambar-fondo, #FEF3C7);
  color: var(--tema-alerta-ambar-texto, #78350F);
  border-color: var(--tema-alerta-ambar-borde, #B45309);
}
.alerta-stock--agotado {
  background-color: var(--tema-alerta-rojo-fondo, #FEE2E2);
  color: var(--tema-alerta-rojo-texto, #7F1D1D);
  border-color: var(--tema-alerta-rojo-borde, #B91C1C);
}
"""


def _elegir(condicion: Any, verdadero: Any, falso: Any) -> Any:
    if isinstance(condicion, rx.Var):
        return rx.cond(condicion, verdadero, falso)
    return verdadero if bool(condicion) else falso


def _etiqueta(
    texto: str,
    clase: str,
    *,
    estado_valor: str,
) -> rx.Component:
    return rx.el.span(
        texto,
        role="status",
        class_name=f"alerta-stock {clase}",
        custom_attrs={
            "aria-label": texto,
            "data-estado": estado_valor,
        },
        style={
            "display": "inline-flex",
            "align_items": "center",
            "max_width": "100%",
            "min_width": "0",
            "overflow_wrap": "anywhere",
        },
    )


def alerta_stock(
    estado: Any,
    *,
    texto_stock_bajo: str = TEXTO_STOCK_BAJO,
    texto_agotado: str = TEXTO_AGOTADO,
) -> rx.Component:
    """Etiqueta «Stock bajo» (ámbar) o «Agotado» (rojo) para un estado de alerta.

    Args:
        estado: `"stock_bajo"`, `"agotado"`, `None` o una `Var` con ese valor.
        texto_stock_bajo: Texto visible/accesible de «Stock bajo».
        texto_agotado: Texto visible/accesible de «Agotado».
    """
    agotado = _etiqueta(
        texto_agotado,
        "alerta-stock--agotado",
        estado_valor="agotado",
    )
    bajo = _etiqueta(
        texto_stock_bajo,
        "alerta-stock--bajo",
        estado_valor="stock_bajo",
    )
    contenido = (
        rx.cond(
            estado == "agotado",
            agotado,
            rx.cond(estado == "stock_bajo", bajo, rx.fragment()),
        )
        if isinstance(estado, rx.Var)
        else (
            agotado
            if estado == "agotado"
            else bajo
            if estado == "stock_bajo"
            else rx.fragment()
        )
    )
    return rx.el.span(
        rx.el.style(ESTILOS_ALERTA_STOCK),
        contenido,
        style={
            "display": "inline-flex",
            "align_items": "center",
            "max_width": "100%",
            "min_width": "0",
        },
    )
