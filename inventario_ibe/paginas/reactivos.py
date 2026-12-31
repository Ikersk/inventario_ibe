"""Sección «Reactivos y Muestras» (RF-1, RF-5, RF-8, RF-10 a RF-42, RNF-3 a RNF-5).

Incluye las cuatro tarjetas KPI clicables con conteos globales, búsqueda en
tiempo real con debounce, selector de ubicación agrupado por zona, interruptor
«Riesgo alto NFPA 704», tabla paginada de 25 filas con los formatos exactos de
RF-30 a RF-36, ficha modal accesible y estados de carga, error, vacío y sin
resultados.
"""

from __future__ import annotations

from typing import Any

import reflex as rx

from inventario_ibe.components.alerta_stock import alerta_stock
from inventario_ibe.components.data_table_shell import ColumnaTabla, data_table_shell
from inventario_ibe.components.descuento import descuento
from inventario_ibe.components.ficha_detalle import ficha_detalle
from inventario_ibe.components.formulario import formulario_reactivo
from inventario_ibe.components.filtros import (
    ESTILOS_FILTROS,
    barra_busqueda,
    boton_limpiar_filtros,
    interruptor_riesgo_alto,
    interruptor_solo_stock_bajo,
    selector_ubicacion,
)
from inventario_ibe.components.kpi import ESTILOS_KPI, tarjeta_kpi
from inventario_ibe.components.layout import titulo_seccion
from inventario_ibe.components.nfpa_badge import nfpa_badge
from inventario_ibe.estado import VALOR_TODAS_UBICACIONES, EstadoConsulta

TEXTO_CARGANDO = "Cargando el inventario…"
TEXTO_INVENTARIO_VACIO_REACTIVOS = "No hay reactivos ni muestras registrados."
TEXTO_ERROR_REACTIVOS = "No se pudo cargar el inventario de reactivos."
TEXTO_SIN_RESULTADOS_REACTIVOS = (
    "No hay reactivos que coincidan con los filtros seleccionados."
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

#: Columnas de la tabla de Reactivos (RF-30). En móvil solo Nombre y NFPA.
COLUMNAS_REACTIVOS = [
    ColumnaTabla(clave="nombre", etiqueta="Nombre", prioritaria_movil=True),
    ColumnaTabla(clave="formula", etiqueta="Fórmula", monoespaciada=True),
    ColumnaTabla(clave="zona_ubicacion", etiqueta="Zona y ubicación"),
    ColumnaTabla(clave="stock", etiqueta="Stock", prioritaria_movil=True),
    ColumnaTabla(clave="nfpa", etiqueta="NFPA 704", prioritaria_movil=True),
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
            mensaje.is_none(), TEXTO_ERROR_REACTIVOS, mensaje
        )
    else:
        mensaje_visible = mensaje or TEXTO_ERROR_REACTIVOS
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


def _kpi_reactivo(kpi: Any) -> rx.Component:
    """Tarjeta KPI de Reactivos enlazada a `aplicar_tarjeta_zona` (RF-10 a RF-13)."""
    return tarjeta_kpi(
        kpi["etiqueta"],
        kpi["conteo"],
        kpi["activa"],
        on_click=EstadoConsulta.aplicar_tarjeta_zona(kpi["zona"]),
    )


def _fila_kpis() -> rx.Component:
    """Fila responsive de tarjetas KPI de Reactivos (RF-10, RF-18, RNF-3)."""
    return rx.el.div(
        rx.foreach(EstadoConsulta.kpis_reactivos, _kpi_reactivo),
        role="group",
        custom_attrs={"aria-label": "Tarjetas de conteo de Reactivos"},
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
    """Barra de acciones de Reactivos con «+ Nuevo» y «Exportar .xlsx» (RF-9, RF-27)."""
    return rx.el.div(
        rx.el.button(
            "+ Nuevo",
            type="button",
            class_name="filtro-boton",
            on_click=EstadoConsulta.abrir_formulario_nuevo("reactivos"),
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
            on_click=EstadoConsulta.exportar_reactivos,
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
        custom_attrs={"aria-label": "Acciones de Reactivos y Muestras"},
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
    """Búsqueda, ubicación y riesgo alto NFPA de Reactivos (RF-13 a RF-24)."""
    return rx.el.div(
        barra_busqueda(
            EstadoConsulta.r_busqueda,
            EstadoConsulta.cambiar_busqueda_reactivos,
            etiqueta="Buscar en Reactivos y Muestras",
            placeholder="Buscar por nombre, fórmula o etiqueta…",
            id_input="busqueda-reactivos",
        ),
        rx.el.div(
            selector_ubicacion(
                EstadoConsulta.grupos_ubicacion_reactivos,
                EstadoConsulta.r_ubicacion_selector,
                EstadoConsulta.seleccionar_ubicacion_reactivos,
                valor_todas=VALOR_TODAS_UBICACIONES,
                etiqueta="Ubicación",
                placeholder="Todas las ubicaciones",
                id_select="filtro-ubicacion-reactivos",
            ),
            interruptor_riesgo_alto(
                EstadoConsulta.r_riesgo_alto,
                EstadoConsulta.establecer_riesgo_alto_reactivos,
                etiqueta="Riesgo alto NFPA 704",
                id_switch="filtro-riesgo-alto-reactivos",
            ),
            interruptor_solo_stock_bajo(
                EstadoConsulta.r_solo_stock_bajo,
                EstadoConsulta.establecer_solo_stock_bajo_reactivos,
                etiqueta="Solo stock bajo",
                id_switch="filtro-solo-stock-bajo-reactivos",
            ),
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
        role="group",
        custom_attrs={"aria-label": "Filtros de Reactivos y Muestras"},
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


def _abrir_ficha_reactivo(id_fila: Any) -> Any:
    """Evento que abre la ficha del reactivo indicado (RF-38)."""
    return EstadoConsulta.abrir_ficha(id_fila, "reactivos")


def _render_celda_reactivo(columna: ColumnaTabla, fila: Any) -> Any:
    """Renderiza celdas de Reactivos: Nombre+etiqueta y NFPA (RF-30, RF-35)."""
    clave = columna.clave
    if clave == "nfpa":
        return nfpa_badge(
            fila["nfpa_salud"],
            fila["nfpa_inflamabilidad"],
            fila["nfpa_reactividad"],
            fila["nfpa_especifico"],
        )
    if clave == "stock":
        return rx.el.div(
            rx.el.span(
                fila["stock"],
                style={
                    "min_width": "0",
                    "overflow_wrap": "anywhere",
                },
            ),
            alerta_stock(fila["estado_alerta"]),
            style={
                "display": "flex",
                "flex_direction": "column",
                "align_items": "flex-start",
                "gap": "0.2rem",
                "min_width": "0",
                "overflow_wrap": "anywhere",
            },
        )
    if clave == "nombre":
        return rx.el.div(
            rx.el.span(
                fila["nombre_visible"],
                style={
                    "min_width": "0",
                    "overflow_wrap": "anywhere",
                    "font_weight": "600",
                },
            ),
            rx.cond(
                fila["etiqueta"] == "",
                rx.fragment(),
                rx.el.span(
                    fila["etiqueta"],
                    style={
                        "font_size": "0.75rem",
                        "font_weight": "500",
                        "color": _TEMA_TEXTO_SECUNDARIO,
                        "min_width": "0",
                        "overflow_wrap": "anywhere",
                    },
                ),
            ),
            style={
                "display": "flex",
                "flex_direction": "column",
                "gap": "0.1rem",
                "min_width": "0",
                "overflow_wrap": "anywhere",
            },
        )
    return fila[clave]


def _tabla_reactivos() -> rx.Component:
    """Tabla paginada de Reactivos con 25 filas y estado sin resultados (RF-26 a RF-36)."""
    return data_table_shell(
        columnas=COLUMNAS_REACTIVOS,
        filas=EstadoConsulta.filas_reactivos_vista,
        clave_id="id",
        on_row_click=_abrir_ficha_reactivo,
        render_celda=_render_celda_reactivo,
        mensaje_vacio=TEXTO_SIN_RESULTADOS_REACTIVOS,
        accion_vacio=boton_limpiar_filtros(EstadoConsulta.limpiar_filtros_reactivos),
        pagina=EstadoConsulta.pagina_reactivos,
        total_paginas=EstadoConsulta.total_paginas_reactivos,
        total=EstadoConsulta.total_resultados_reactivos,
        resumen=EstadoConsulta.resumen_reactivos,
        on_pagina_anterior=EstadoConsulta.pagina_anterior_reactivos,
        on_pagina_siguiente=EstadoConsulta.pagina_siguiente_reactivos,
        etiqueta_tabla="Tabla de Reactivos y Muestras",
        prefijo_id_fila="fila-reactivo-",
    )


def _ficha_reactivo() -> rx.Component:
    """Ficha modal accesible de un reactivo (RF-38 a RF-42)."""
    return ficha_detalle(
        rx.cond(
            EstadoConsulta.eliminacion_abierto,
            False,
            EstadoConsulta.ficha_abierta,
        ),
        EstadoConsulta.ficha_bloques,
        titulo=rx.cond(
            EstadoConsulta.ficha_origen == "biblioteca",
            "Detalle del material bibliográfico",
            "Detalle del reactivo",
        ),
        etiqueta_accesible=EstadoConsulta.ficha_titulo,
        descripcion="Datos completos del reactivo seleccionado.",
        on_open_change=EstadoConsulta.cerrar_ficha,
        id_foco=EstadoConsulta.ficha_dom_id,
        alerta=EstadoConsulta.ficha_alerta,
        on_descontar=EstadoConsulta.abrir_descuento_ficha,
        on_editar=EstadoConsulta.abrir_formulario_editar_ficha,
        on_eliminar=EstadoConsulta.pedir_eliminacion_ficha,
    )


def contenido() -> rx.Component:
    """Contenido de la sección «Reactivos y Muestras»."""
    return rx.el.div(
        rx.el.style(ESTILOS_KPI),
        rx.el.style(ESTILOS_FILTROS),
        titulo_seccion("Reactivos y Muestras"),
        _barra_acciones(),
        _fila_kpis(),
        rx.cond(
            EstadoConsulta.hay_error_reactivos,
            _estado_error(
                EstadoConsulta.reactivos_error,
                EstadoConsulta.reintentar_reactivos,
            ),
            rx.cond(
                EstadoConsulta.reactivos_en_carga,
                _estado_cargando(),
                rx.cond(
                    EstadoConsulta.total_reactivos == 0,
                    _estado_vacio(TEXTO_INVENTARIO_VACIO_REACTIVOS),
                    rx.el.div(
                        _panel_filtros(),
                        _tabla_reactivos(),
                        style={
                            "width": "100%",
                            "min_width": "0",
                        },
                    ),
                ),
            ),
        ),
        _ficha_reactivo(),
        formulario_reactivo(),
        descuento(),
        style={
            "width": "100%",
            "max_width": "100%",
            "min_width": "0",
            "padding": "1rem",
            "box_sizing": "border-box",
            "overflow_wrap": "anywhere",
        },
    )
