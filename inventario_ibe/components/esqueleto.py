"""Patrón único de esqueleto de carga para las vistas (RF-12, RF-18).

Componente reutilizable y aislado: no importa modelos, estado, datos del
inventario ni el módulo de tema. Usa las variables CSS de la paleta con
reserva clara y reproduce la estructura final de cada vista para que el
intercambio esqueleto→datos no desplace el contenido. Sin animaciones ni
decoración: bloques neutros y un anuncio accesible solo para lectores de
pantalla.
"""

from __future__ import annotations

from typing import Any

import reflex as rx

#: Anuncios accesibles en español para el estado de carga (RNF-5).
TEXTO_CARGANDO_INVENTARIO = "Cargando el inventario…"
TEXTO_CARGANDO_HISTORIAL = "Cargando el historial de cambios…"

#: Reglas del anuncio solo para lectores de pantalla.
ESTILOS_ESQUELETO = """
.esqueleto-sr {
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

# Tokens de la paleta de tema con reserva clara (RF-19, RF-21).
_TEMA_SUPERFICIE = "var(--tema-superficie, #FFFFFF)"
_TEMA_SUPERFICIE_ALTERNA = "var(--tema-superficie-alterna, #F9FAFB)"
_TEMA_SUPERFICIE_HOVER = "var(--tema-superficie-hover, #EFF6FF)"
_TEMA_BORDE = "var(--tema-borde, #D1D5DB)"


def _anuncio(texto: str) -> rx.Component:
    """Anuncio accesible sr-only del estado de carga (RNF-4, RNF-5)."""
    return rx.el.span(
        texto,
        class_name="esqueleto-sr sr-only",
        role="status",
        custom_attrs={"aria-live": "polite"},
    )


def _bloque(
    *,
    ancho: str = "100%",
    alto: str = "0.9rem",
    min_height: str | None = None,
    radio: str = "6px",
) -> rx.Component:
    """Bloque neutro reservando el espacio de un elemento real (RF-12)."""
    estilo: dict[str, Any] = {
        "width": ancho,
        "height": alto,
        "background_color": _TEMA_SUPERFICIE_ALTERNA,
        "border": f"1px solid {_TEMA_BORDE}",
        "border_radius": radio,
        "box_sizing": "border-box",
        "min_width": "0",
        "flex_shrink": 0,
    }
    if min_height is not None:
        estilo["min_height"] = min_height
    return rx.el.div(class_name="esqueleto-bloque", style=estilo)


def _fila_kpis_esqueleto() -> rx.Component:
    """Cuatro bloques de KPI con la misma rejilla que la fila real (RF-18)."""
    return rx.el.div(
        *[_bloque(alto="2.75rem") for _ in range(4)],
        class_name="esqueleto-kpis",
        style={
            "display": "grid",
            "grid_template_columns": "repeat(auto-fit, minmax(min(100%, 9rem), 1fr))",
            "gap": "0.5rem",
            "width": "100%",
            "max_width": "100%",
            "min_width": "0",
        },
    )


def _campo_filtro_esqueleto(ancho_etiqueta: str = "5rem") -> rx.Component:
    return rx.el.div(
        _bloque(ancho=ancho_etiqueta, alto="1.3125rem"),
        _bloque(alto="2.75rem"),
        style={
            "display": "flex",
            "flex_direction": "column",
            "gap": "0.35rem",
            "width": "100%",
            "min_width": "0",
        },
    )


def _filtros_esqueleto() -> rx.Component:
    """Bloque de filtros con las mismas rejillas y márgenes que el real (RF-18)."""
    return rx.el.div(
        rx.el.div(
            _campo_filtro_esqueleto("7rem"),
            style={
                "width": "100%",
                "max_width": "34rem",
                "min_width": "0",
            },
        ),
        rx.el.div(
            _campo_filtro_esqueleto("5rem"),
            _bloque(alto="2.75rem"),
            style={
                "display": "grid",
                "grid_template_columns": "repeat(auto-fit, minmax(min(100%, 14rem), 1fr))",
                "gap": "0.75rem",
                "align_items": "end",
                "width": "100%",
                "max_width": "100%",
                "min_width": "0",
            },
        ),
        class_name="esqueleto-filtros",
        style={
            "display": "flex",
            "flex_direction": "column",
            "gap": "0.75rem",
            "width": "100%",
            "max_width": "100%",
            "min_width": "0",
            "margin": "0.75rem 0",
        },
    )


def _tabla_esqueleto() -> rx.Component:
    """Panel de tabla con cabecera y primeras filas reservadas (RF-12, RF-18)."""
    return rx.el.div(
        rx.el.div(
            *[_bloque(alto="1.4rem") for _ in range(5)],
            style={
                "display": "grid",
                "grid_template_columns": "repeat(5, minmax(0, 1fr))",
                "gap": "0.5rem",
                "width": "100%",
                "min_width": "0",
            },
        ),
        rx.el.div(
            *[
                rx.el.div(
                    *[_bloque(alto="1.1rem") for _ in range(5)],
                    style={
                        "display": "grid",
                        "grid_template_columns": "repeat(5, minmax(0, 1fr))",
                        "gap": "0.5rem",
                        "width": "100%",
                        "min_width": "0",
                    },
                )
                for _ in range(6)
            ],
            style={
                "display": "flex",
                "flex_direction": "column",
                "gap": "0.65rem",
                "width": "100%",
                "min_width": "0",
            },
        ),
        rx.el.div(
            _bloque(ancho="8rem", alto="2.75rem"),
            _bloque(ancho="7rem", alto="2.75rem"),
            style={
                "display": "flex",
                "justify_content": "space-between",
                "align_items": "center",
                "gap": "0.75rem",
                "margin_top": "0.5rem",
                "width": "100%",
                "min_width": "0",
            },
        ),
        class_name="esqueleto-panel-tabla",
        style={
            "display": "flex",
            "flex_direction": "column",
            "gap": "0.75rem",
            "width": "100%",
            "max_width": "100%",
            "min_width": "0",
            "min_height": "18rem",
            "padding": "0.5rem",
            "border": f"1px solid {_TEMA_BORDE}",
            "border_radius": "10px",
            "background_color": _TEMA_SUPERFICIE,
            "box_sizing": "border-box",
        },
    )


def esqueleto_inventario() -> rx.Component:
    """Esqueleto único de Reactivos/Biblioteca: título, acciones, KPIs, filtros y tabla."""
    return rx.el.div(
        rx.el.style(ESTILOS_ESQUELETO),
        _anuncio(TEXTO_CARGANDO_INVENTARIO),
        rx.el.div(
            _bloque(ancho="18rem", alto="1.65rem"),
            style={"margin": "0 0 0.75rem", "min_width": "0"},
        ),
        rx.el.div(
            _bloque(ancho="6.5rem", alto="2.75rem"),
            _bloque(ancho="7.5rem", alto="2.75rem"),
            _bloque(ancho="7rem", alto="2.75rem"),
            class_name="esqueleto-acciones",
            style={
                "display": "flex",
                "justify_content": "flex-end",
                "align_items": "center",
                "gap": "0.5rem",
                "flex_wrap": "wrap",
                "width": "100%",
                "min_width": "0",
                "margin": "0 0 0.75rem",
            },
        ),
        _fila_kpis_esqueleto(),
        _filtros_esqueleto(),
        _tabla_esqueleto(),
        class_name="esqueleto-inventario",
        style={
            "display": "flex",
            "flex_direction": "column",
            "width": "100%",
            "max_width": "100%",
            "min_width": "0",
        },
    )


def _tabla_historial_esqueleto() -> rx.Component:
    """Panel de tabla compacta del historial con cinco columnas (RF-18, RF-19)."""
    return rx.el.div(
        rx.el.div(
            *[_bloque(alto="1.4rem") for _ in range(5)],
            style={
                "display": "grid",
                "grid_template_columns": "minmax(0, 16fr) minmax(0, 16fr) minmax(0, 12fr) minmax(0, 26fr) minmax(0, 30fr)",
                "gap": "0.5rem",
                "width": "100%",
                "min_width": "0",
            },
        ),
        rx.el.div(
            *[_fila_historial_esqueleto() for _ in range(6)],
            style={
                "display": "flex",
                "flex_direction": "column",
                "gap": "0.65rem",
                "width": "100%",
                "min_width": "0",
            },
        ),
        rx.el.div(
            _bloque(ancho="8rem", alto="2.75rem"),
            _bloque(ancho="7rem", alto="2.75rem"),
            style={
                "display": "flex",
                "justify_content": "space-between",
                "align_items": "center",
                "gap": "0.75rem",
                "margin_top": "0.5rem",
                "width": "100%",
                "min_width": "0",
            },
        ),
        class_name="esqueleto-panel-tabla",
        style={
            "display": "flex",
            "flex_direction": "column",
            "gap": "0.75rem",
            "width": "100%",
            "max_width": "100%",
            "min_width": "0",
            "min_height": "18rem",
            "padding": "0.5rem",
            "border": f"1px solid {_TEMA_BORDE}",
            "border_radius": "10px",
            "background_color": _TEMA_SUPERFICIE,
            "box_sizing": "border-box",
        },
    )


def _fila_historial_esqueleto() -> rx.Component:
    """Fila del esqueleto del historial con cinco celdas (RF-18)."""
    return rx.el.div(
        *[_bloque(alto="1.1rem") for _ in range(5)],
        style={
            "display": "grid",
            "grid_template_columns": "minmax(0, 16fr) minmax(0, 16fr) minmax(0, 12fr) minmax(0, 26fr) minmax(0, 30fr)",
            "gap": "0.5rem",
            "width": "100%",
            "min_width": "0",
        },
    )


def esqueleto_historial() -> rx.Component:
    """Esqueleto único de Historial: título, acciones y tabla compacta."""
    return rx.el.div(
        rx.el.style(ESTILOS_ESQUELETO),
        _anuncio(TEXTO_CARGANDO_HISTORIAL),
        rx.el.div(
            _bloque(ancho="16rem", alto="1.65rem"),
            style={"margin": "0 0 0.75rem", "min_width": "0"},
        ),
        rx.el.div(
            _bloque(ancho="7.5rem", alto="2.75rem"),
            class_name="esqueleto-acciones",
            style={
                "display": "flex",
                "justify_content": "flex-end",
                "align_items": "center",
                "width": "100%",
                "min_width": "0",
                "margin": "0 0 0.75rem",
            },
        ),
        _tabla_historial_esqueleto(),
        class_name="esqueleto-historial",
        style={
            "display": "flex",
            "flex_direction": "column",
            "width": "100%",
            "max_width": "100%",
            "min_width": "0",
        },
    )
