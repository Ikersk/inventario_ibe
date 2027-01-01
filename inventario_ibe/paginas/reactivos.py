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
from inventario_ibe.components.descuento import cuerpo_descuento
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
    grupo_interruptores,
    selector_ubicacion,
)
from inventario_ibe.components.kpi import ESTILOS_KPI, tarjeta_kpi
from inventario_ibe.components.layout import titulo_seccion
from inventario_ibe.components.nfpa_badge import nfpa_badge
from inventario_ibe.estado import VALOR_TODAS_UBICACIONES, EstadoConsulta

TEXTO_INVENTARIO_VACIO_REACTIVOS = "No hay reactivos ni muestras registrados."
TEXTO_ERROR_REACTIVOS = "No se pudo cargar el inventario de reactivos."
TEXTO_SIN_RESULTADOS_REACTIVOS = (
    "No hay reactivos que coincidan con los filtros seleccionados."
)
TEXTO_NFPA_SIN_DATOS = "NFPA 704 sin datos"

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
_TEMA_FUENTE_MONO = (
    'var(--tema-fuente-mono, "JetBrains Mono", ui-monospace, '
    "SFMono-Regular, Menlo, Consolas, monospace)"
)

#: Columnas de la tabla de Reactivos (RF-5, RF-30). En móvil Nombre, Stock y NFPA.
COLUMNAS_REACTIVOS = [
    ColumnaTabla(
        clave="nombre",
        etiqueta="Nombre",
        prioritaria_movil=True,
        principal=True,
        proporcion="32%",
        ancho_minimo="10rem",
    ),
    ColumnaTabla(
        clave="formula",
        etiqueta="Fórmula",
        monoespaciada=True,
        proporcion="14%",
        ancho_minimo="6rem",
    ),
    ColumnaTabla(
        clave="zona_ubicacion",
        etiqueta="Zona y ubicación",
        proporcion="26%",
        ancho_minimo="10rem",
    ),
    ColumnaTabla(clave="stock", etiqueta="Stock", prioritaria_movil=True, tabular=True, proporcion="12%", ancho_minimo="6.5rem"),
    ColumnaTabla(
        clave="nfpa",
        etiqueta="NFPA 704",
        prioritaria_movil=True,
        proporcion="12%",
        ancho_minimo="11rem",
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


def _kpi_reactivo(kpi: Any) -> rx.Component:
    """Tarjeta KPI de Reactivos; icono y nombre accesible por `es_total` (RF-1, RF-2, RF-4)."""
    def _tarjeta(icono: str | None) -> rx.Component:
        return tarjeta_kpi(
            kpi["etiqueta"],
            kpi["conteo"],
            kpi["activa"],
            on_click=EstadoConsulta.aplicar_tarjeta_zona(kpi["zona"]),
            icono=icono,
            etiqueta_accesible=kpi["etiqueta_accesible"],
        )

    return rx.cond(
        kpi["es_total"],
        _tarjeta("flask-conical"),
        rx.cond(
            kpi["zona"] == "Estantes",
            _tarjeta("package"),
            rx.cond(
                kpi["zona"] == "Nevera",
                _tarjeta("snowflake"),
                rx.cond(
                    kpi["zona"] == "Mesón 3 central",
                    _tarjeta("table"),
                    _tarjeta(None),
                ),
            ),
        ),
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
            "gap": "var(--tema-espaciado-12, 12px)",
            "width": "100%",
            "max_width": "100%",
            "min_width": "0",
        },
    )


def _barra_acciones() -> rx.Component:
    """Barra de acciones de Reactivos con primario único «Nuevo» con icono (RF-2, RF-3)."""
    return rx.el.div(
        _boton_accion(
            "Nuevo",
            "plus",
            EstadoConsulta.abrir_formulario_nuevo("reactivos"),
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
            EstadoConsulta.exportar_reactivos,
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
        custom_attrs={"aria-label": "Acciones de Reactivos y Muestras"},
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
            grupo_interruptores(
                EstadoConsulta.r_riesgo_alto,
                EstadoConsulta.establecer_riesgo_alto_reactivos,
                EstadoConsulta.r_solo_stock_bajo,
                EstadoConsulta.establecer_solo_stock_bajo_reactivos,
                etiqueta_riesgo="Riesgo alto NFPA 704",
                etiqueta_stock="Solo stock bajo",
                id_riesgo="filtro-riesgo-alto-reactivos",
                id_stock="filtro-solo-stock-bajo-reactivos",
            ),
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
        rx.cond(
            EstadoConsulta.hay_filtros_reactivos,
            rx.el.div(
                boton_limpiar_filtros(
                    EstadoConsulta.limpiar_filtros_reactivos,
                    habilitado=EstadoConsulta.hay_filtros_reactivos,
                    etiqueta_accesible="Limpiar filtros de Reactivos",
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
        custom_attrs={"aria-label": "Filtros de Reactivos y Muestras"},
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


def _abrir_ficha_reactivo(id_fila: Any) -> Any:
    """Evento que abre la ficha del reactivo indicado (RF-38)."""
    return EstadoConsulta.abrir_ficha(id_fila, "reactivos")


def _render_celda_reactivo(columna: ColumnaTabla, fila: Any) -> Any:
    """Renderiza celdas de Reactivos: Nombre+etiqueta, Stock y NFPA (RF-5, RF-10)."""
    clave = columna.clave
    if clave == "nfpa":
        return rx.cond(
            fila["nfpa_presente"],
            nfpa_badge(
                fila["nfpa_salud"],
                fila["nfpa_inflamabilidad"],
                fila["nfpa_reactividad"],
                fila["nfpa_especifico"],
            ),
            rx.el.span(
                "—",
                role="img",
                custom_attrs={"aria-label": TEXTO_NFPA_SIN_DATOS},
                style={
                    "color": _TEMA_TEXTO_SECUNDARIO,
                    "font_size": "var(--tema-texto-nivel-3, 14px)",
                    "line_height": "1",
                },
            ),
        )
    if clave == "stock":
        return rx.el.div(
            rx.el.span(
                fila["stock"],
                custom_attrs={"title": fila["stock"]},
                style={
                    "display": "block",
                    "max_width": "100%",
                    "min_width": "0",
                    "white_space": "nowrap",
                    "overflow": "hidden",
                    "text_overflow": "ellipsis",
                    "font_variant_numeric": "tabular-nums",
                },
            ),
            alerta_stock(fila["estado_alerta"]),
            style={
                "display": "flex",
                "flex_direction": "column",
                "align_items": "flex-start",
                "gap": "var(--tema-espaciado-8, 8px)",
                "min_width": "0",
                "max_width": "100%",
                "overflow": "hidden",
            },
        )
    if clave == "nombre":
        return rx.el.div(
            rx.el.span(
                fila["nombre_visible"],
                custom_attrs={"title": fila["nombre_visible"]},
                style={
                    "display": "block",
                    "max_width": "100%",
                    "min_width": "0",
                    "white_space": "nowrap",
                    "overflow": "hidden",
                    "text_overflow": "ellipsis",
                    "font_weight": "var(--tema-peso-medio, 500)",
                },
            ),
            rx.cond(
                fila["etiqueta"] == "",
                rx.fragment(),
                rx.el.span(
                    fila["etiqueta"],
                    custom_attrs={"title": fila["etiqueta"]},
                    style={
                        "display": "block",
                        "font_family": _TEMA_FUENTE_MONO,
                        "font_size": "var(--tema-texto-nivel-4, 12px)",
                        "font_weight": "var(--tema-peso-medio, 500)",
                        "color": _TEMA_TEXTO_SECUNDARIO,
                        "max_width": "100%",
                        "min_width": "0",
                        "white_space": "nowrap",
                        "overflow": "hidden",
                        "text_overflow": "ellipsis",
                    },
                ),
            ),
            style={
                "display": "flex",
                "flex_direction": "column",
                "gap": "var(--tema-espaciado-8, 8px)",
                "width": "100%",
                "min_width": "0",
                "max_width": "100%",
                "overflow": "hidden",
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
        accion_vacio=rx.cond(
            EstadoConsulta.hay_filtros_reactivos,
            boton_limpiar_filtros(
                EstadoConsulta.limpiar_filtros_reactivos,
                etiqueta_accesible="Limpiar filtros del estado vacío de Reactivos",
            ),
            rx.fragment(),
        ),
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
    """Ficha modal única con detalle, edición y descuento dentro de la misma raíz (RF-7)."""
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
                EstadoConsulta.ficha_origen == "biblioteca",
                "Detalle del material",
                "Detalle del reactivo",
            ),
            EstadoConsulta.ficha_titulo_accesible,
        ),
        etiqueta_accesible=EstadoConsulta.ficha_titulo_accesible,
        on_open_change=EstadoConsulta.cancelar_accion,
        id_foco=EstadoConsulta.ficha_dom_id,
        alerta=EstadoConsulta.ficha_alerta,
        resumen=EstadoConsulta.ficha_resumen,
        aviso=EstadoConsulta.aviso_responsable_modal,
        nfpa_salud=EstadoConsulta.ficha_nfpa_salud,
        nfpa_inflamabilidad=EstadoConsulta.ficha_nfpa_inflamabilidad,
        nfpa_reactividad=EstadoConsulta.ficha_nfpa_reactividad,
        nfpa_especifico=EstadoConsulta.ficha_nfpa_especifico,
        contenido_editar=cuerpo_formulario("reactivos", on_cancelar=EstadoConsulta.cancelar_accion),
        contenido_descontar=cuerpo_descuento(),
        on_descontar=EstadoConsulta.abrir_descuento_ficha,
        on_editar=EstadoConsulta.abrir_formulario_editar_ficha,
        on_eliminar=EstadoConsulta.pedir_eliminacion_ficha,
    )


def contenido() -> rx.Component:
    """Contenido de la sección «Reactivos y Muestras»."""
    return rx.el.div(
        rx.el.style(ESTILOS_KPI),
        rx.el.style(ESTILOS_FILTROS),
        rx.cond(
            EstadoConsulta.reactivos_en_carga,
            esqueleto_inventario(),
            rx.fragment(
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
        ),
        _ficha_reactivo(),
        dialogo_formulario("reactivos"),
        style={
            "width": "100%",
            "max_width": "100%",
            "min_width": "0",
            "padding": "var(--tema-espaciado-16, 16px)",
            "box_sizing": "border-box",
            "overflow_wrap": "anywhere",
        },
    )
