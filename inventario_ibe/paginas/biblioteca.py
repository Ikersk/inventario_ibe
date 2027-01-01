"""Sección «Biblioteca» (RF-1, RF-5, RF-9, RF-16 a RF-18, RF-21, RF-24, RF-26 a RF-42).

Incluye la tarjeta «Total» y una tarjeta dinámica por cada
categoría presente en el inventario vigente, búsqueda en tiempo real con
debounce, tabla paginada de 25 filas y ficha modal accesible. No muestra
selector de ubicación ni interruptor de riesgo alto.
"""

from __future__ import annotations

from typing import Any

import reflex as rx

from inventario_ibe.components.data_table_shell import ColumnaTabla, data_table_shell
from inventario_ibe.components.esqueleto import esqueleto_inventario
from inventario_ibe.components.ficha_detalle import ficha_detalle
from inventario_ibe.components.formulario import (
    cuerpo_formulario,
    dialogo_formulario,
)
from inventario_ibe.components.filtros import (
    ESTILOS_FILTROS,
    barra_busqueda,
    boton_limpiar_filtros,
)
from inventario_ibe.components.kpi import ESTILOS_KPI, tarjeta_kpi
from inventario_ibe.components.layout import titulo_seccion
from inventario_ibe.estado import EstadoConsulta

TEXTO_INVENTARIO_VACIO_BIBLIOTECA = (
    "No hay materiales bibliográficos registrados."
)
TEXTO_ERROR_BIBLIOTECA = "No se pudo cargar el inventario de Biblioteca."
TEXTO_SIN_RESULTADOS_BIBLIOTECA = (
    "No hay materiales bibliográficos que coincidan con los filtros seleccionados."
)

# Tokens de la paleta de tema con reserva clara (RF-19, RF-21, RF-23).
_TEMA_TEXTO_PRINCIPAL = "var(--tema-texto-principal, #0F172A)"
_TEMA_TEXTO_SECUNDARIO = "var(--tema-texto-secundario, #475569)"
_TEMA_TEXTO_SOBRE_ACENTO = "var(--tema-texto-sobre-acento, #F8FAFC)"
_TEMA_SUPERFICIE = "var(--tema-superficie, #F8FAFC)"
_TEMA_BORDE_FUERTE = "var(--tema-borde-fuerte, #56657A)"
_TEMA_ACENTO = "var(--tema-acento, #1D4E89)"
_TEMA_ESTADO_VACIO_FONDO = "var(--tema-estado-vacio-fondo, #EEF2F6)"
_TEMA_ESTADO_VACIO_BORDE = "var(--tema-estado-vacio-borde, #56657A)"
_TEMA_ESTADO_VACIO_TEXTO = "var(--tema-estado-vacio-texto, #0F172A)"
_TEMA_ESTADO_ERROR_FONDO = "var(--tema-estado-error-fondo, #FEF2F2)"
_TEMA_ESTADO_ERROR_BORDE = "var(--tema-estado-error-borde, #B91C1C)"
_TEMA_ESTADO_ERROR_TEXTO = "var(--tema-estado-error-texto, #7F1D1D)"

#: Columnas de la tabla de Biblioteca (RF-5, RF-40). En móvil Título y Estado de préstamo.
COLUMNAS_BIBLIOTECA = [
    ColumnaTabla(
        clave="titulo",
        etiqueta="Título",
        prioritaria_movil=True,
        principal=True,
        proporcion="32%",
        ancho_minimo="10rem",
    ),
    ColumnaTabla(
        clave="autor",
        etiqueta="Autor",
        proporcion="21%",
        ancho_minimo="8rem",
    ),
    ColumnaTabla(
        clave="categoria",
        etiqueta="Categoría",
        proporcion="17%",
        ancho_minimo="10rem",
    ),
    ColumnaTabla(
        clave="codigo",
        etiqueta="Código",
        monoespaciada=True,
        proporcion="11%",
        ancho_minimo="6rem",
    ),
    ColumnaTabla(
        clave="estado_prestamo",
        etiqueta="Estado de préstamo",
        prioritaria_movil=True,
        proporcion="15%",
        ancho_minimo="8rem",
    ),
]


def _estado_vacio(mensaje: str) -> rx.Component:
    """Mensaje en español cuando la sección no tiene registros (RF-46)."""
    return rx.el.p(
        mensaje,
        role="status",
        style={
            "margin": "var(--tema-espaciado-16, 16px) 0",
            "padding": "var(--tema-espaciado-16, 16px)",
            "color": _TEMA_ESTADO_VACIO_TEXTO,
            "font_size": "var(--tema-texto-nivel-3, 14px)",
            "background_color": _TEMA_ESTADO_VACIO_FONDO,
            "border": f"1px dashed {_TEMA_ESTADO_VACIO_BORDE}",
            "border_radius": "var(--tema-radio-control, 6px)",
        },
    )


def _icono_accion(nombre: str) -> rx.Component:
    """Icono Lucide decorativo para los botones de la barra de acciones (RF-3)."""
    return rx.icon(
        nombre,
        size=16,
        stroke_width=2,
        custom_attrs={"aria-hidden": "true"},
        style={"flex_shrink": 0},
    )


def _boton_accion(
    texto: str,
    icono: str,
    on_click: Any,
    *,
    primario: bool = False,
) -> rx.Component:
    """Botón de acción primario o secundario con icono decorativo (RF-2, RF-3)."""
    borde = _TEMA_ACENTO if primario else _TEMA_BORDE_FUERTE
    fondo = _TEMA_ACENTO if primario else _TEMA_SUPERFICIE
    color = _TEMA_TEXTO_SOBRE_ACENTO if primario else _TEMA_TEXTO_PRINCIPAL
    return rx.el.button(
        _icono_accion(icono),
        texto,
        type="button",
        class_name="filtro-boton",
        on_click=on_click,
        style={
            "display": "inline-flex",
            "align_items": "center",
            "justify_content": "center",
            "gap": "var(--tema-espaciado-8, 8px)",
            "min_height": "var(--tema-altura-control-escritorio, 36px)",
            "min_width": "2.75rem",
            "padding": "var(--tema-espaciado-8, 8px) var(--tema-espaciado-16, 16px)",
            "border": f"1px solid {borde}",
            "border_radius": "var(--tema-radio-control, 6px)",
            "box_sizing": "border-box",
            "background_color": fondo,
            "color": color,
            "font_family": "inherit",
            "font_size": "var(--tema-texto-nivel-3, 14px)",
            "font_weight": "var(--tema-peso-medio, 500)",
            "cursor": "pointer",
        },
    )


def _estado_error(mensaje: Any, on_reintentar: Any) -> rx.Component:
    """Mensaje de error en español con «Reintentar» secundario (RF-2, RF-47)."""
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
                "font_size": "var(--tema-texto-nivel-3, 14px)",
                "font_weight": "var(--tema-peso-medio, 500)",
            },
        ),
        rx.el.button(
            "Reintentar",
            type="button",
            class_name="filtro-boton",
            on_click=on_reintentar,
            style={
                "min_height": "var(--tema-altura-control-escritorio, 36px)",
                "min_width": "2.75rem",
                "padding": "var(--tema-espaciado-8, 8px) var(--tema-espaciado-16, 16px)",
                "border": f"1px solid {_TEMA_BORDE_FUERTE}",
                "border_radius": "var(--tema-radio-control, 6px)",
                "background_color": _TEMA_SUPERFICIE,
                "color": _TEMA_TEXTO_PRINCIPAL,
                "font_family": "inherit",
                "font_size": "var(--tema-texto-nivel-3, 14px)",
                "font_weight": "var(--tema-peso-medio, 500)",
                "cursor": "pointer",
            },
        ),
        style={
            "display": "flex",
            "flex_direction": "column",
            "align_items": "flex-start",
            "gap": "var(--tema-espaciado-12, 12px)",
            "width": "100%",
            "min_width": "0",
            "margin": "var(--tema-espaciado-16, 16px) 0",
            "padding": "var(--tema-espaciado-16, 16px)",
            "background_color": _TEMA_ESTADO_ERROR_FONDO,
            "border": f"1px solid {_TEMA_ESTADO_ERROR_BORDE}",
            "border_radius": "var(--tema-radio-control, 6px)",
        },
    )


def _kpi_biblioteca(kpi: Any) -> rx.Component:
    """Tarjeta KPI de Biblioteca; icono y nombre accesible por `es_total` (RF-1, RF-2, RF-4)."""
    def _tarjeta(icono: str | None) -> rx.Component:
        return tarjeta_kpi(
            kpi["etiqueta"],
            kpi["conteo"],
            kpi["activa"],
            on_click=EstadoConsulta.aplicar_tarjeta_categoria(kpi["categoria"]),
            icono=icono,
            etiqueta_accesible=kpi["etiqueta_accesible"],
        )

    return rx.cond(kpi["es_total"], _tarjeta("book-open"), _tarjeta(None))


def _fila_kpis() -> rx.Component:
    """Fila responsive de tarjetas KPI de Biblioteca (RF-16, RF-18, RNF-3)."""
    return rx.el.div(
        rx.foreach(EstadoConsulta.kpis_biblioteca, _kpi_biblioteca),
        role="group",
        custom_attrs={"aria-label": "Tarjetas de conteo de Biblioteca"},
        style={
            "display": "grid",
            "grid_template_columns": "repeat(auto-fit, minmax(min(100%, 9rem), 1fr))",
            "gap": "var(--tema-espaciado-12, 12px)",
            "width": "100%",
            "max_width": "100%",
            "min_width": "0",
        },
    )


def _barra_acciones() -> rx.Component:
    """Barra de acciones de Biblioteca con primario único «Nuevo» con icono (RF-2, RF-3)."""
    return rx.el.div(
        _boton_accion(
            "Nuevo",
            "plus",
            EstadoConsulta.abrir_formulario_nuevo("biblioteca"),
            primario=True,
        ),
        _boton_accion(
            "Importar .xlsx",
            "upload",
            EstadoConsulta.abrir_importacion,
        ),
        _boton_accion(
            "Exportar .xlsx",
            "download",
            EstadoConsulta.exportar_biblioteca,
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
                    "font_size": "var(--tema-texto-nivel-4, 12px)",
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
            "gap": "var(--tema-espaciado-8, 8px)",
            "flex_wrap": "wrap",
            "width": "100%",
            "min_width": "0",
            "margin": "0 0 var(--tema-espaciado-12, 12px)",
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
        rx.cond(
            EstadoConsulta.hay_filtros_biblioteca,
            rx.el.div(
                boton_limpiar_filtros(
                    EstadoConsulta.limpiar_filtros_biblioteca,
                    habilitado=EstadoConsulta.hay_filtros_biblioteca,
                    etiqueta_accesible="Limpiar filtros de Biblioteca",
                ),
                style={
                    "display": "flex",
                    "justify_content": "flex-start",
                    "align_items": "center",
                    "width": "100%",
                    "min_width": "0",
                },
            ),
            rx.fragment(),
        ),
        role="group",
        custom_attrs={"aria-label": "Filtros de Biblioteca"},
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
        accion_vacio=rx.cond(
            EstadoConsulta.hay_filtros_biblioteca,
            boton_limpiar_filtros(
                EstadoConsulta.limpiar_filtros_biblioteca,
                etiqueta_accesible="Limpiar filtros del estado vacío de Biblioteca",
            ),
            rx.fragment(),
        ),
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
    """Ficha modal única con detalle y edición dentro de la misma raíz (RF-7)."""
    return ficha_detalle(
        rx.cond(
            EstadoConsulta.eliminacion_abierto,
            False,
            EstadoConsulta.ficha_abierta,
        ),
        EstadoConsulta.ficha_modo,
        EstadoConsulta.ficha_secciones,
        titulo=rx.cond(
            EstadoConsulta.ficha_modo == "detalle",
            rx.cond(
                EstadoConsulta.ficha_origen == "reactivos",
                "Detalle del reactivo",
                "Detalle del material",
            ),
            EstadoConsulta.ficha_titulo_accesible,
        ),
        etiqueta_accesible=EstadoConsulta.ficha_titulo_accesible,
        on_open_change=EstadoConsulta.cancelar_accion,
        id_foco=EstadoConsulta.ficha_dom_id,
        resumen=EstadoConsulta.ficha_resumen,
        aviso=EstadoConsulta.aviso_responsable_modal,
        contenido_editar=cuerpo_formulario("biblioteca", on_cancelar=EstadoConsulta.cancelar_accion),
        on_editar=EstadoConsulta.abrir_formulario_editar_ficha,
        on_eliminar=EstadoConsulta.pedir_eliminacion_ficha,
    )


def contenido() -> rx.Component:
    """Contenido de la sección «Biblioteca»."""
    return rx.el.div(
        rx.el.style(ESTILOS_KPI),
        rx.el.style(ESTILOS_FILTROS),
        rx.cond(
            EstadoConsulta.biblioteca_en_carga,
            esqueleto_inventario(),
            rx.fragment(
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
        ),
        _ficha_biblioteca(),
        dialogo_formulario("biblioteca"),
        style={
            "width": "100%",
            "max_width": "100%",
            "min_width": "0",
            "padding": "var(--tema-espaciado-16, 16px)",
            "box_sizing": "border-box",
            "overflow_wrap": "anywhere",
        },
    )
