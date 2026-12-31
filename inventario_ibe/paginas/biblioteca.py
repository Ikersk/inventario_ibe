"""Sección «Biblioteca» (RF-1, RF-5, RF-9, RF-16 a RF-18, RF-21, RF-24, RF-26 a RF-42).

Incluye la tarjeta «Total de Biblioteca» y una tarjeta dinámica por cada
categoría presente en el inventario vigente, búsqueda en tiempo real con
debounce, tabla paginada de 25 filas y ficha modal accesible. No muestra
selector de ubicación ni interruptor de riesgo alto.
"""

from __future__ import annotations

from typing import Any

import reflex as rx

from inventario_ibe.components.data_table_shell import ColumnaTabla, data_table_shell
from inventario_ibe.components.ficha_detalle import ficha_detalle
from inventario_ibe.components.formulario import formulario_biblioteca
from inventario_ibe.components.filtros import (
    ESTILOS_FILTROS,
    barra_busqueda,
    boton_limpiar_filtros,
)
from inventario_ibe.components.kpi import ESTILOS_KPI, tarjeta_kpi
from inventario_ibe.components.layout import titulo_seccion
from inventario_ibe.estado import EstadoConsulta

TEXTO_CARGANDO = "Cargando el inventario…"
TEXTO_INVENTARIO_VACIO_BIBLIOTECA = (
    "No hay materiales bibliográficos registrados."
)
TEXTO_ERROR_BIBLIOTECA = "No se pudo cargar el inventario de Biblioteca."
TEXTO_SIN_RESULTADOS_BIBLIOTECA = (
    "No hay materiales bibliográficos que coincidan con los filtros seleccionados."
)

# Tokens de la paleta de tema con reserva clara (RF-19, RF-21, RF-23).
_TEMA_TEXTO_PRINCIPAL = "var(--tema-texto-principal, #111827)"
_TEMA_TEXTO_SECUNDARIO = "var(--tema-texto-secundario, #4B5563)"
_TEMA_TEXTO_SOBRE_ACENTO = "var(--tema-texto-sobre-acento, #FFFFFF)"
_TEMA_SUPERFICIE = "var(--tema-superficie, #FFFFFF)"
_TEMA_BORDE_FUERTE = "var(--tema-borde-fuerte, #6B7280)"
_TEMA_ACENTO = "var(--tema-acento, #1D4ED8)"
_TEMA_ESTADO_VACIO_FONDO = "var(--tema-estado-vacio-fondo, #F9FAFB)"
_TEMA_ESTADO_VACIO_BORDE = "var(--tema-estado-vacio-borde, #6B7280)"
_TEMA_ESTADO_VACIO_TEXTO = "var(--tema-estado-vacio-texto, #111827)"
_TEMA_ESTADO_ERROR_FONDO = "var(--tema-estado-error-fondo, #FEF2F2)"
_TEMA_ESTADO_ERROR_BORDE = "var(--tema-estado-error-borde, #B91C1C)"
_TEMA_ESTADO_ERROR_TEXTO = "var(--tema-estado-error-texto, #7F1D1D)"

#: Columnas de la tabla de Biblioteca (RF-40). En móvil solo Título y Estado de préstamo.
COLUMNAS_BIBLIOTECA = [
    ColumnaTabla(clave="titulo", etiqueta="Título", prioritaria_movil=True),
    ColumnaTabla(clave="autor", etiqueta="Autor"),
    ColumnaTabla(clave="categoria", etiqueta="Categoría"),
    ColumnaTabla(clave="codigo", etiqueta="Código"),
    ColumnaTabla(
        clave="estado_prestamo",
        etiqueta="Estado de préstamo",
        prioritaria_movil=True,
    ),
]


def _estado_cargando() -> rx.Component:
    """Aviso discreto mientras se lee el inventario (RF-47)."""
    return rx.el.p(
        TEXTO_CARGANDO,
        role="status",
        custom_attrs={"aria-live": "polite"},
        style={
            "margin": "1rem 0",
            "color": _TEMA_TEXTO_SECUNDARIO,
            "font_size": "0.9375rem",
        },
    )


def _estado_vacio(mensaje: str) -> rx.Component:
    """Mensaje en español cuando la sección no tiene registros (RF-46)."""
    return rx.el.p(
        mensaje,
        role="status",
        style={
            "margin": "1rem 0",
            "padding": "1rem",
            "color": _TEMA_ESTADO_VACIO_TEXTO,
            "font_size": "0.9375rem",
            "background_color": _TEMA_ESTADO_VACIO_FONDO,
            "border": f"1px dashed {_TEMA_ESTADO_VACIO_BORDE}",
            "border_radius": "8px",
        },
    )


def _estado_error(mensaje: Any, on_reintentar: Any) -> rx.Component:
    """Mensaje de error en español sin traza y botón «Reintentar» (RF-47)."""
    if isinstance(mensaje, rx.Var):
        mensaje_visible = rx.cond(
            mensaje.is_none(), TEXTO_ERROR_BIBLIOTECA, mensaje
        )
    else:
        mensaje_visible = mensaje or TEXTO_ERROR_BIBLIOTECA
    return rx.el.div(
        rx.el.p(
            mensaje_visible,
            role="alert",
            style={
                "margin": "0",
                "color": _TEMA_ESTADO_ERROR_TEXTO,
                "font_size": "0.9375rem",
                "font_weight": "600",
            },
        ),
        rx.el.button(
            "Reintentar",
            type="button",
            class_name="filtro-boton",
            on_click=on_reintentar,
            style={
                "min_height": "2.75rem",
                "min_width": "2.75rem",
                "padding": "0.5rem 1rem",
                "border": f"1px solid {_TEMA_ACENTO}",
                "border_radius": "8px",
                "background_color": _TEMA_ACENTO,
                "color": _TEMA_TEXTO_SOBRE_ACENTO,
                "font_family": "inherit",
                "font_size": "0.875rem",
                "font_weight": "600",
                "cursor": "pointer",
            },
        ),
        style={
            "display": "flex",
            "flex_direction": "column",
            "align_items": "flex-start",
            "gap": "0.75rem",
            "width": "100%",
            "min_width": "0",
            "margin": "1rem 0",
            "padding": "1rem",
            "background_color": _TEMA_ESTADO_ERROR_FONDO,
            "border": f"1px solid {_TEMA_ESTADO_ERROR_BORDE}",
            "border_radius": "8px",
        },
    )


def _kpi_biblioteca(kpi: Any) -> rx.Component:
    """Tarjeta KPI de Biblioteca enlazada a `aplicar_tarjeta_categoria` (RF-16, RF-17)."""
    return tarjeta_kpi(
        kpi["etiqueta"],
        kpi["conteo"],
        kpi["activa"],
        on_click=EstadoConsulta.aplicar_tarjeta_categoria(kpi["categoria"]),
    )


def _fila_kpis() -> rx.Component:
    """Fila responsive de tarjetas KPI de Biblioteca (RF-16, RF-18, RNF-3)."""
    return rx.el.div(
        rx.foreach(EstadoConsulta.kpis_biblioteca, _kpi_biblioteca),
        role="group",
        custom_attrs={"aria-label": "Tarjetas de conteo de Biblioteca"},
        style={
            "display": "grid",
            "grid_template_columns": "repeat(auto-fit, minmax(min(100%, 9rem), 1fr))",
            "gap": "0.5rem",
            "width": "100%",
            "max_width": "100%",
            "min_width": "0",
        },
    )


def _barra_acciones() -> rx.Component:
    """Barra de acciones de Biblioteca con «+ Nuevo» y «Exportar .xlsx» (RF-9, RF-28)."""
    return rx.el.div(
        rx.el.button(
            "+ Nuevo",
            type="button",
            class_name="filtro-boton",
            on_click=EstadoConsulta.abrir_formulario_nuevo("biblioteca"),
            style={
                "min_height": "2.75rem",
                "min_width": "2.75rem",
                "padding": "0.5rem 1rem",
                "border": f"1px solid {_TEMA_ACENTO}",
                "border_radius": "8px",
                "box_sizing": "border-box",
                "background_color": _TEMA_ACENTO,
                "color": _TEMA_TEXTO_SOBRE_ACENTO,
                "font_family": "inherit",
                "font_size": "0.875rem",
                "font_weight": "600",
                "cursor": "pointer",
            },
        ),
        rx.el.button(
            "Importar .xlsx",
            type="button",
            class_name="filtro-boton",
            on_click=EstadoConsulta.abrir_importacion,
            style={
                "min_height": "2.75rem",
                "min_width": "2.75rem",
                "padding": "0.5rem 1rem",
                "border": f"1px solid {_TEMA_BORDE_FUERTE}",
                "border_radius": "8px",
                "box_sizing": "border-box",
                "background_color": _TEMA_SUPERFICIE,
                "color": _TEMA_TEXTO_PRINCIPAL,
                "font_family": "inherit",
                "font_size": "0.875rem",
                "font_weight": "600",
                "cursor": "pointer",
            },
        ),
        rx.el.button(
            "Exportar .xlsx",
            type="button",
            class_name="filtro-boton",
            on_click=EstadoConsulta.exportar_biblioteca,
            style={
                "min_height": "2.75rem",
                "min_width": "2.75rem",
                "padding": "0.5rem 1rem",
                "border": f"1px solid {_TEMA_BORDE_FUERTE}",
                "border_radius": "8px",
                "box_sizing": "border-box",
                "background_color": _TEMA_SUPERFICIE,
                "color": _TEMA_TEXTO_PRINCIPAL,
                "font_family": "inherit",
                "font_size": "0.875rem",
                "font_weight": "600",
                "cursor": "pointer",
            },
        ),
        rx.cond(
            EstadoConsulta.exportacion_error,
            rx.el.p(
                EstadoConsulta.exportacion_error,
                role="alert",
                style={
                    "margin": "0",
                    "flex_basis": "100%",
                    "text_align": "right",
                    "color": _TEMA_ESTADO_ERROR_TEXTO,
                    "font_size": "0.8125rem",
                    "min_width": "0",
                    "overflow_wrap": "anywhere",
                },
            ),
            rx.fragment(),
        ),
        role="group",
        custom_attrs={"aria-label": "Acciones de Biblioteca"},
        style={
            "display": "flex",
            "align_items": "center",
            "justify_content": "flex-end",
            "gap": "0.5rem",
            "flex_wrap": "wrap",
            "width": "100%",
            "min_width": "0",
            "margin": "0 0 0.75rem",
        },
    )


def _panel_filtros() -> rx.Component:
    """Búsqueda de Biblioteca por título, autor o código (RF-21, RF-24)."""
    return rx.el.div(
        barra_busqueda(
            EstadoConsulta.b_busqueda,
            EstadoConsulta.cambiar_busqueda_biblioteca,
            etiqueta="Buscar en Biblioteca",
            placeholder="Buscar por título, autor o código…",
            id_input="busqueda-biblioteca",
        ),
        role="group",
        custom_attrs={"aria-label": "Filtros de Biblioteca"},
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


def _abrir_ficha_biblioteca(id_fila: Any) -> Any:
    """Evento que abre la ficha del material bibliográfico indicado (RF-38)."""
    return EstadoConsulta.abrir_ficha(id_fila, "biblioteca")


def _tabla_biblioteca() -> rx.Component:
    """Tabla paginada de Biblioteca con 25 filas y estado sin resultados (RF-26 a RF-40)."""
    return data_table_shell(
        columnas=COLUMNAS_BIBLIOTECA,
        filas=EstadoConsulta.filas_biblioteca_vista,
        clave_id="id",
        on_row_click=_abrir_ficha_biblioteca,
        mensaje_vacio=TEXTO_SIN_RESULTADOS_BIBLIOTECA,
        accion_vacio=boton_limpiar_filtros(EstadoConsulta.limpiar_filtros_biblioteca),
        pagina=EstadoConsulta.pagina_biblioteca,
        total_paginas=EstadoConsulta.total_paginas_biblioteca,
        total=EstadoConsulta.total_resultados_biblioteca,
        resumen=EstadoConsulta.resumen_biblioteca,
        on_pagina_anterior=EstadoConsulta.pagina_anterior_biblioteca,
        on_pagina_siguiente=EstadoConsulta.pagina_siguiente_biblioteca,
        etiqueta_tabla="Tabla de Biblioteca",
        prefijo_id_fila="fila-biblioteca-",
    )


def _ficha_biblioteca() -> rx.Component:
    """Ficha modal accesible de un material bibliográfico (RF-38 a RF-42)."""
    return ficha_detalle(
        rx.cond(
            EstadoConsulta.eliminacion_abierto,
            False,
            EstadoConsulta.ficha_abierta,
        ),
        EstadoConsulta.ficha_bloques,
        titulo=rx.cond(
            EstadoConsulta.ficha_origen == "reactivos",
            "Detalle del reactivo",
            "Detalle del material bibliográfico",
        ),
        etiqueta_accesible=EstadoConsulta.ficha_titulo,
        descripcion="Datos completos del material bibliográfico seleccionado.",
        on_open_change=EstadoConsulta.cerrar_ficha,
        id_foco=EstadoConsulta.ficha_dom_id,
        on_editar=EstadoConsulta.abrir_formulario_editar_ficha,
        on_eliminar=EstadoConsulta.pedir_eliminacion_ficha,
    )


def contenido() -> rx.Component:
    """Contenido de la sección «Biblioteca»."""
    return rx.el.div(
        rx.el.style(ESTILOS_KPI),
        rx.el.style(ESTILOS_FILTROS),
        titulo_seccion("Biblioteca"),
        _barra_acciones(),
        _fila_kpis(),
        rx.cond(
            EstadoConsulta.hay_error_biblioteca,
            _estado_error(
                EstadoConsulta.biblioteca_error,
                EstadoConsulta.reintentar_biblioteca,
            ),
            rx.cond(
                EstadoConsulta.biblioteca_en_carga,
                _estado_cargando(),
                rx.cond(
                    EstadoConsulta.total_biblioteca == 0,
                    _estado_vacio(TEXTO_INVENTARIO_VACIO_BIBLIOTECA),
                    rx.el.div(
                        _panel_filtros(),
                        _tabla_biblioteca(),
                        style={
                            "width": "100%",
                            "min_width": "0",
                        },
                    ),
                ),
            ),
        ),
        _ficha_biblioteca(),
        formulario_biblioteca(),
        style={
            "width": "100%",
            "max_width": "100%",
            "min_width": "0",
            "padding": "1rem",
            "box_sizing": "border-box",
            "overflow_wrap": "anywhere",
        },
    )
