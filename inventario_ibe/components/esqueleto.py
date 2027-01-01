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
TEXTO_CARGANDO_CATALOGOS = "Cargando los catálogos…"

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
.esqueleto-control {
  height: var(--tema-altura-control-escritorio, 36px);
}
.esqueleto-interruptores {
  display: flex;
  flex-direction: row;
  flex-wrap: wrap;
  align-items: center;
  gap: var(--tema-espaciado-8, 8px);
  width: 100%;
  min-width: 0;
}
.esqueleto-interruptor {
  width: 8.5rem;
  max-width: 100%;
  height: var(--tema-altura-control-escritorio, 36px);
}
.esqueleto-catalogo-pestana {
  height: 2.5rem;
  max-width: 100%;
  min-width: 0;
}
@media (max-width: 768px) {
  .esqueleto-control {
    height: var(--tema-altura-control-movil, 44px) !important;
  }
  .esqueleto-kpis > .esqueleto-bloque {
    height: 3.5rem !important;
    min-height: 3.5rem !important;
  }
  .esqueleto-interruptores {
    flex-direction: column;
    align-items: flex-start;
  }
  .esqueleto-interruptor {
    width: 100%;
    height: var(--tema-altura-control-movil, 44px) !important;
  }
}
"""

# Tokens de la paleta de tema con reserva clara (RF-19, RF-21).
_TEMA_SUPERFICIE = "var(--tema-superficie, #F8FAFC)"
_TEMA_SUPERFICIE_ALTERNA = "var(--tema-superficie-alterna, #EEF2F6)"
_TEMA_SUPERFICIE_HOVER = "var(--tema-superficie-hover, #E2E8F0)"
_TEMA_BORDE = "var(--tema-borde, #7C8AA0)"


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
    radio: str = "var(--tema-radio-control, 6px)",
    class_name: str = "esqueleto-bloque",
    flex: str | None = None,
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
    if flex is not None:
        estilo["flex"] = flex
    return rx.el.div(class_name=class_name, style=estilo)


def _fila_kpis_esqueleto() -> rx.Component:
    """Cuatro bloques de KPI con la misma rejilla que la fila real (RF-18)."""
    return rx.el.div(
        *[_bloque(alto="3rem") for _ in range(4)],
        class_name="esqueleto-kpis",
        style={
            "display": "grid",
            "grid_template_columns": "repeat(auto-fit, minmax(min(100%, 9rem), 1fr))",
            "gap": "var(--tema-espaciado-12, 12px)",
            "width": "100%",
            "max_width": "100%",
            "min_width": "0",
        },
    )


def _campo_filtro_esqueleto(ancho_etiqueta: str = "5rem") -> rx.Component:
    return rx.el.div(
        _bloque(ancho=ancho_etiqueta, alto="1.125rem"),
        _bloque(
            alto="var(--tema-altura-control-escritorio, 36px)",
            class_name="esqueleto-bloque esqueleto-control",
        ),
        style={
            "display": "flex",
            "flex_direction": "column",
            "gap": "var(--tema-espaciado-8, 8px)",
            "width": "100%",
            "min_width": "0",
        },
    )


def _interruptores_esqueleto() -> rx.Component:
    """Grupo de dos interruptores: en fila en escritorio y apilado en móvil (RF-18)."""
    return rx.el.div(
        _bloque(
            alto="var(--tema-altura-control-escritorio, 36px)",
            class_name="esqueleto-bloque esqueleto-control esqueleto-interruptor",
        ),
        _bloque(
            alto="var(--tema-altura-control-escritorio, 36px)",
            class_name="esqueleto-bloque esqueleto-control esqueleto-interruptor",
        ),
        class_name="esqueleto-interruptores",
        style={
            "display": "flex",
            "flex_direction": "row",
            "flex_wrap": "wrap",
            "align_items": "center",
            "gap": "var(--tema-espaciado-8, 8px)",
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
            _interruptores_esqueleto(),
            style={
                "display": "grid",
                "grid_template_columns": "repeat(auto-fit, minmax(min(100%, 14rem), 1fr))",
                "gap": "var(--tema-espaciado-12, 12px)",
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
            "gap": "var(--tema-espaciado-12, 12px)",
            "width": "100%",
            "max_width": "100%",
            "min_width": "0",
            "margin": "var(--tema-espaciado-12, 12px) 0",
        },
    )


def _tabla_esqueleto() -> rx.Component:
    """Panel de tabla con cabecera y primeras filas reservadas (RF-12, RF-18)."""
    return rx.el.div(
        rx.el.div(
            *[_bloque(alto="1.125rem") for _ in range(5)],
            style={
                "display": "grid",
                "grid_template_columns": "repeat(5, minmax(0, 1fr))",
                "gap": "var(--tema-espaciado-8, 8px)",
                "width": "100%",
                "min_width": "0",
            },
        ),
        rx.el.div(
            *[
                rx.el.div(
                    *[_bloque(alto="1.25rem") for _ in range(5)],
                    style={
                        "display": "grid",
                        "grid_template_columns": "repeat(5, minmax(0, 1fr))",
                        "gap": "var(--tema-espaciado-8, 8px)",
                        "width": "100%",
                        "min_width": "0",
                    },
                )
                for _ in range(6)
            ],
            style={
                "display": "flex",
                "flex_direction": "column",
                "gap": "var(--tema-espaciado-12, 12px)",
                "width": "100%",
                "min_width": "0",
            },
        ),
        rx.el.div(
            _bloque(
                ancho="8rem",
                alto="var(--tema-altura-control-escritorio, 36px)",
                class_name="esqueleto-bloque esqueleto-control",
            ),
            _bloque(
                ancho="7rem",
                alto="var(--tema-altura-control-escritorio, 36px)",
                class_name="esqueleto-bloque esqueleto-control",
            ),
            style={
                "display": "flex",
                "justify_content": "space-between",
                "align_items": "center",
                "gap": "var(--tema-espaciado-12, 12px)",
                "margin_top": "var(--tema-espaciado-8, 8px)",
                "width": "100%",
                "min_width": "0",
            },
        ),
        class_name="esqueleto-panel-tabla",
        style={
            "display": "flex",
            "flex_direction": "column",
            "gap": "var(--tema-espaciado-12, 12px)",
            "width": "100%",
            "max_width": "100%",
            "min_width": "0",
            "min_height": "18rem",
            "padding": "var(--tema-espaciado-12, 12px)",
            "border": f"1px solid {_TEMA_BORDE}",
            "border_radius": "var(--tema-radio-control, 6px)",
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
            style={"margin": "0 0 var(--tema-espaciado-12, 12px)", "min_width": "0"},
        ),
        rx.el.div(
            _bloque(
                ancho="6.5rem",
                alto="var(--tema-altura-control-escritorio, 36px)",
                class_name="esqueleto-bloque esqueleto-control",
            ),
            _bloque(
                ancho="7.5rem",
                alto="var(--tema-altura-control-escritorio, 36px)",
                class_name="esqueleto-bloque esqueleto-control",
            ),
            _bloque(
                ancho="7rem",
                alto="var(--tema-altura-control-escritorio, 36px)",
                class_name="esqueleto-bloque esqueleto-control",
            ),
            class_name="esqueleto-acciones",
            style={
                "display": "flex",
                "justify_content": "flex-end",
                "align_items": "center",
                "gap": "var(--tema-espaciado-8, 8px)",
                "flex_wrap": "wrap",
                "width": "100%",
                "min_width": "0",
                "margin": "0 0 var(--tema-espaciado-12, 12px)",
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
            *[_bloque(alto="1.125rem") for _ in range(5)],
            style={
                "display": "grid",
                "grid_template_columns": "minmax(0, 16fr) minmax(0, 16fr) minmax(0, 12fr) minmax(0, 26fr) minmax(0, 30fr)",
                "gap": "var(--tema-espaciado-8, 8px)",
                "width": "100%",
                "min_width": "0",
            },
        ),
        rx.el.div(
            *[_fila_historial_esqueleto() for _ in range(6)],
            style={
                "display": "flex",
                "flex_direction": "column",
                "gap": "var(--tema-espaciado-12, 12px)",
                "width": "100%",
                "min_width": "0",
            },
        ),
        rx.el.div(
            _bloque(
                ancho="8rem",
                alto="var(--tema-altura-control-escritorio, 36px)",
                class_name="esqueleto-bloque esqueleto-control",
            ),
            _bloque(
                ancho="7rem",
                alto="var(--tema-altura-control-escritorio, 36px)",
                class_name="esqueleto-bloque esqueleto-control",
            ),
            style={
                "display": "flex",
                "justify_content": "space-between",
                "align_items": "center",
                "gap": "var(--tema-espaciado-12, 12px)",
                "margin_top": "var(--tema-espaciado-8, 8px)",
                "width": "100%",
                "min_width": "0",
            },
        ),
        class_name="esqueleto-panel-tabla",
        style={
            "display": "flex",
            "flex_direction": "column",
            "gap": "var(--tema-espaciado-12, 12px)",
            "width": "100%",
            "max_width": "100%",
            "min_width": "0",
            "min_height": "18rem",
            "padding": "var(--tema-espaciado-12, 12px)",
            "border": f"1px solid {_TEMA_BORDE}",
            "border_radius": "var(--tema-radio-control, 6px)",
            "background_color": _TEMA_SUPERFICIE,
            "box_sizing": "border-box",
        },
    )


def _fila_historial_esqueleto() -> rx.Component:
    """Fila del esqueleto del historial con cinco celdas (RF-18)."""
    return rx.el.div(
        *[_bloque(alto="1.25rem") for _ in range(5)],
        style={
            "display": "grid",
            "grid_template_columns": "minmax(0, 16fr) minmax(0, 16fr) minmax(0, 12fr) minmax(0, 26fr) minmax(0, 30fr)",
            "gap": "var(--tema-espaciado-8, 8px)",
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
            style={"margin": "0 0 var(--tema-espaciado-12, 12px)", "min_width": "0"},
        ),
        rx.el.div(
            _bloque(
                ancho="7.5rem",
                alto="var(--tema-altura-control-escritorio, 36px)",
                class_name="esqueleto-bloque esqueleto-control",
            ),
            class_name="esqueleto-acciones",
            style={
                "display": "flex",
                "justify_content": "flex-end",
                "align_items": "center",
                "width": "100%",
                "min_width": "0",
                "margin": "0 0 var(--tema-espaciado-12, 12px)",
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


_ANCHOS_PESTANAS_CATALOGO = (
    "4.75rem",
    "6.75rem",
    "11.875rem",
    "16.75rem",
    "6.95rem",
    "9.95rem",
    "10.6rem",
    "12.95rem",
)


def _pestanas_catalogo_esqueleto() -> rx.Component:
    """Barra de pestañas del esqueleto con ocho disparadores de altura real (RF-2, RF-5)."""
    return rx.el.div(
        *[
            _bloque(
                ancho=_ANCHOS_PESTANAS_CATALOGO[_],
                alto="2.5rem",
                class_name=(
                    "esqueleto-bloque esqueleto-control esqueleto-catalogo-pestana"
                ),
            )
            for _ in range(8)
        ],
        class_name="esqueleto-catalogo-pestanas",
        style={
            "display": "flex",
            "flex_wrap": "wrap",
            "align_items": "center",
            "gap": "var(--tema-espaciado-8, 8px)",
            "width": "100%",
            "max_width": "100%",
            "min_width": "0",
            "padding": "0 0 var(--tema-espaciado-8, 8px)",
            "border_bottom": f"1px solid {_TEMA_BORDE}",
            "box_sizing": "border-box",
            "margin_bottom": "var(--tema-espaciado-12, 12px)",
        },
    )


def _fila_catalogo_esqueleto() -> rx.Component:
    """Fila compacta de valor de catálogo con conteo y botón reservados (RF-2, RF-5)."""
    return rx.el.div(
        _bloque(ancho="60%", alto="1.125rem", flex="1 1 0"),
        _bloque(ancho="4.5rem", alto="0.9rem"),
        _bloque(
            ancho="6rem",
            alto="var(--tema-altura-control-escritorio, 36px)",
            class_name="esqueleto-bloque esqueleto-control",
        ),
        class_name="esqueleto-catalogo-fila",
        style={
            "display": "flex",
            "flex_wrap": "nowrap",
            "align_items": "center",
            "justify_content": "space-between",
            "gap": "var(--tema-espaciado-8, 8px)",
            "width": "100%",
            "min_width": "0",
            "padding": "var(--tema-espaciado-8, 8px) 0",
            "border_bottom": f"1px solid {_TEMA_BORDE}",
            "box_sizing": "border-box",
        },
    )


def _panel_catalogo_esqueleto() -> rx.Component:
    """Panel del catálogo activo con la misma caja y filas compactas que el real."""
    return rx.el.div(
        rx.el.div(
            _bloque(ancho="45%", alto="1.125rem"),
            class_name="esqueleto-catalogo-titulo",
            style={
                "width": "100%",
                "min_width": "0",
                "padding_bottom": "var(--tema-espaciado-8, 8px)",
                "border_bottom": f"1px solid {_TEMA_BORDE}",
                "box_sizing": "border-box",
            },
        ),
        rx.el.div(
            _fila_catalogo_esqueleto(),
            _fila_catalogo_esqueleto(),
            _fila_catalogo_esqueleto(),
            class_name="esqueleto-catalogo-lista",
            style={
                "display": "flex",
                "flex_direction": "column",
                "width": "100%",
                "min_width": "0",
            },
        ),
        class_name="esqueleto-catalogo-panel",
        style={
            "display": "flex",
            "flex_direction": "column",
            "gap": "var(--tema-espaciado-8, 8px)",
            "width": "100%",
            "max_width": "100%",
            "min_width": "0",
            "padding": "var(--tema-espaciado-12, 12px)",
            "border": f"1px solid {_TEMA_BORDE}",
            "border_radius": "var(--tema-radio-control, 6px)",
            "background_color": _TEMA_SUPERFICIE,
            "box_sizing": "border-box",
        },
    )


def esqueleto_catalogos() -> rx.Component:
    """Esqueleto de «Catálogos»: título, barra de pestañas y panel con filas compactas."""
    return rx.el.div(
        rx.el.style(ESTILOS_ESQUELETO),
        _anuncio(TEXTO_CARGANDO_CATALOGOS),
        rx.el.div(
            _bloque(ancho="12rem", alto="1.65rem"),
            style={"margin": "0 0 var(--tema-espaciado-12, 12px)", "min_width": "0"},
        ),
        _pestanas_catalogo_esqueleto(),
        _panel_catalogo_esqueleto(),
        class_name="esqueleto-catalogos",
        style={
            "display": "flex",
            "flex_direction": "column",
            "width": "100%",
            "max_width": "100%",
            "min_width": "0",
        },
    )
