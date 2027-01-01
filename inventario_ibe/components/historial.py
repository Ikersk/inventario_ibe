"""Tabla compacta paginada de la bitácora de cambios (RF-5, RF-7, RF-8).

Componente reutilizable y aislado: recibe las filas ya preparadas, el estado de
carga/error, la página y los handlers de paginación por argumento; no importa
modelos, estado ni datos del inventario. Reutiliza el componente aislado
`data_table_shell` para cabeceras, celdas de una línea con elipsis, estado
vacío y paginación. La bitácora es de solo lectura aquí: no expone controles de
modificación. Usa las variables CSS de la paleta con reserva clara, textos
accesibles en español y controles táctiles de 44×44 px.
"""

from __future__ import annotations

from typing import Any

import reflex as rx

from inventario_ibe.components.data_table_shell import ColumnaTabla, data_table_shell

#: Valor visible cuando un campo de la entrada está ausente (RF-19).
AUSENTE = "—"

#: Textos visibles y accesibles en español (RNF-5).
MENSAJE_VACIO_HISTORIAL = "No hay movimientos registrados en el historial."
MENSAJE_ERROR_HISTORIAL = "No se pudo cargar el historial de cambios."
TEXTO_CARGANDO_HISTORIAL = "Cargando el historial de cambios…"
TEXTO_ANTERIOR = "Anterior"
TEXTO_SIGUIENTE = "Siguiente"

# Variables CSS de la paleta de tema con reserva clara (RNF-4).
_VAR_SUPERFICIE = "var(--tema-superficie, #F8FAFC)"
_VAR_TEXTO_PRINCIPAL = "var(--tema-texto-principal, #0F172A)"
_VAR_TEXTO_SECUNDARIO = "var(--tema-texto-secundario, #475569)"
_VAR_BORDE_FUERTE = "var(--tema-borde-fuerte, #56657A)"
_VAR_ERROR_FONDO = "var(--tema-estado-error-fondo, #FEF2F2)"
_VAR_ERROR_BORDE = "var(--tema-estado-error-borde, #B91C1C)"
_VAR_ERROR_TEXTO = "var(--tema-estado-error-texto, #7F1D1D)"

#: Reglas de foco del botón de reintento (RNF-3, RNF-4).
ESTILOS_HISTORIAL = """
.historial-reintentar:focus-visible {
  outline: 2px solid var(--tema-anillo-foco, #1D4E89);
  outline-offset: 2px;
}
"""

#: Cinco columnas de la tabla compacta de la bitácora, en orden (RF-5, RF-19).
COLUMNAS_HISTORIAL = [
    ColumnaTabla(
        clave="fecha_hora",
        etiqueta="Fecha y hora",
        prioritaria_movil=True,
        tabular=True,
        una_linea=True,
        proporcion="16%",
        ancho_minimo="7rem",
    ),
    ColumnaTabla(
        clave="responsable",
        etiqueta="Responsable",
        prioritaria_movil=True,
        proporcion="16%",
        ancho_minimo="7rem",
    ),
    ColumnaTabla(
        clave="tipo_accion",
        etiqueta="Acción",
        prioritaria_movil=True,
        proporcion="12%",
        ancho_minimo="6rem",
    ),
    ColumnaTabla(
        clave="registro",
        etiqueta="Registro",
        prioritaria_movil=True,
        proporcion="26%",
        ancho_minimo="10rem",
    ),
    ColumnaTabla(
        clave="impacto",
        etiqueta="Impacto",
        prioritaria_movil=True,
        proporcion="30%",
        ancho_minimo="10rem",
    ),
]


def _elegir(condicion: Any, verdadero: Any, falso: Any) -> Any:
    """Elige entre dos valores o componentes, sea condición `Var` o booleana."""
    if isinstance(condicion, rx.Var):
        return rx.cond(condicion, verdadero, falso)
    return verdadero if bool(condicion) else falso


def _texto_o_ausente(valor: Any) -> Any:
    """Texto visible de un campo; nulo o vacío se muestra como «—» (RF-19)."""
    if isinstance(valor, rx.Var):
        texto = valor.to_string(use_json=False).strip()
        vacio = rx.cond(valor.is_none(), True, texto.length() == 0)
        return rx.cond(vacio, AUSENTE, texto)
    if valor is None:
        return AUSENTE
    texto = str(valor).strip()
    return texto or AUSENTE


def _render_celda_historial(columna: ColumnaTabla, fila: Any) -> rx.Component:
    """Celda de una línea con elipsis y valor completo accesible (RF-5, RF-19)."""
    texto = _texto_o_ausente(fila[columna.clave])
    estilo: dict[str, Any] = {
        "display": "block",
        "width": "100%",
        "max_width": "100%",
        "min_width": "0",
        "white_space": "nowrap",
        "overflow": "hidden",
        "text_overflow": "ellipsis",
    }
    if columna.tabular:
        estilo.update({"font_variant_numeric": "tabular-nums"})
    return rx.el.span(
        texto,
        custom_attrs={"title": texto},
        style=estilo,
    )


def historial(
    filas: Any,
    *,
    cargado: Any = True,
    error: Any = None,
    pagina: Any = 1,
    total_paginas: Any = 1,
    total: Any = None,
    tamano_pagina: int = 25,
    resumen: Any = None,
    hay_anterior: Any = False,
    hay_siguiente: Any = False,
    on_anterior: Any = None,
    on_siguiente: Any = None,
    on_reintentar: Any = None,
    mensaje_vacio: str = MENSAJE_VACIO_HISTORIAL,
    mensaje_error: str = MENSAJE_ERROR_HISTORIAL,
    texto_cargando: str = TEXTO_CARGANDO_HISTORIAL,
    texto_anterior: str = TEXTO_ANTERIOR,
    texto_siguiente: str = TEXTO_SIGUIENTE,
    etiqueta_lista: str = "Historial de cambios",
) -> rx.Component:
    """Tabla compacta paginada de la bitácora, de la más reciente a la más antigua.

    Args:
        filas: Entradas visibles ya formateadas (lista o `Var` de lista).
        cargado: Indica si la lectura terminó (`False` muestra «Cargando…»).
        error: Mensaje en español de error de lectura o `None`.
        pagina: Página actual (1-indexada).
        total_paginas: Número total de páginas.
        total: Número de entradas de la bitácora.
        resumen: Texto de resumen de resultados ya calculado.
        hay_anterior / hay_siguiente: Habilitan los botones de paginación.
        on_anterior / on_siguiente: Handlers de los botones de paginación.
        on_reintentar: Handler opcional del botón «Reintentar» ante error.
        mensaje_vacio / mensaje_error / texto_cargando: Textos en español.
        texto_anterior / texto_siguiente: Rótulos de los botones.
        etiqueta_lista: Nombre accesible de la tabla de entradas.
    """
    tabla = data_table_shell(
        columnas=COLUMNAS_HISTORIAL,
        filas=filas,
        clave_id="id",
        on_row_click=None,
        render_celda=_render_celda_historial,
        mensaje_vacio=mensaje_vacio,
        pagina=pagina,
        total_paginas=total_paginas,
        total=total,
        tamano_pagina=tamano_pagina,
        resumen=resumen,
        on_pagina_anterior=on_anterior,
        on_pagina_siguiente=on_siguiente,
        texto_anterior=texto_anterior,
        texto_siguiente=texto_siguiente,
        etiqueta_tabla=etiqueta_lista,
    )

    contenido = _elegir(
        error,
        rx.el.div(
            rx.el.p(
                error,
                role="alert",
                style={
                    "margin": "0",
                    "color": _VAR_ERROR_TEXTO,
                    "font_size": "var(--tema-texto-nivel-3, 14px)",
                    "font_weight": "var(--tema-peso-medio, 500)",
                    "overflow_wrap": "anywhere",
                },
            ),
            *(
                [
                    rx.el.button(
                        "Reintentar",
                        type="button",
                        class_name="historial-reintentar",
                        custom_attrs={"aria-label": "Reintentar carga del historial"},
                        on_click=on_reintentar,
                        style={
                            "min_height": "var(--tema-altura-control-escritorio, 36px)",
                            "min_width": "2.75rem",
                            "padding": "var(--tema-espaciado-8, 8px) var(--tema-espaciado-16, 16px)",
                            "border": f"1px solid {_VAR_BORDE_FUERTE}",
                            "border_radius": "var(--tema-radio-control, 6px)",
                            "background_color": _VAR_SUPERFICIE,
                            "color": _VAR_TEXTO_PRINCIPAL,
                            "font_family": "inherit",
                            "font_size": "var(--tema-texto-nivel-3, 14px)",
                            "font_weight": "var(--tema-peso-medio, 500)",
                            "cursor": "pointer",
                        },
                    )
                ]
                if on_reintentar is not None
                else []
            ),
            style={
                "display": "flex",
                "flex_direction": "column",
                "align_items": "flex-start",
                "gap": "var(--tema-espaciado-12, 12px)",
                "width": "100%",
                "min_width": "0",
                "padding": "var(--tema-espaciado-16, 16px)",
                "background_color": _VAR_ERROR_FONDO,
                "border": f"1px solid {_VAR_ERROR_BORDE}",
                "border_radius": "var(--tema-radio-control, 6px)",
            },
        ),
        _elegir(
            cargado,
            tabla,
            rx.el.p(
                texto_cargando,
                role="status",
                custom_attrs={"aria-live": "polite"},
                style={
                    "margin": "0",
                    "color": _VAR_TEXTO_SECUNDARIO,
                    "font_size": "var(--tema-texto-nivel-3, 14px)",
                },
            ),
        ),
    )

    return rx.el.div(
        rx.el.style(ESTILOS_HISTORIAL),
        contenido,
        class_name="historial-lista",
        style={
            "display": "flex",
            "flex_direction": "column",
            "gap": "var(--tema-espaciado-12, 12px)",
            "width": "100%",
            "max_width": "100%",
            "min_width": "0",
            "overflow_wrap": "anywhere",
        },
    )
