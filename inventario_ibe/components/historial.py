"""Lista paginada de la bitácora de cambios (RF-7, RF-8).

Componente reutilizable y aislado: recibe las filas ya preparadas, el estado de
carga/error, la página y los handlers de paginación por argumento; no importa
modelos, estado ni datos del inventario. La bitácora es de solo lectura aquí:
no expone controles de modificación. Usa las variables CSS de la paleta con
reserva clara, textos accesibles en español y controles táctiles de 44×44 px.
"""

from __future__ import annotations

from typing import Any

import reflex as rx

#: Valor visible cuando un campo de la entrada está ausente (RNF-5).
SIN_DATO = "Sin dato"

#: Textos visibles y accesibles en español (RNF-5).
MENSAJE_VACIO_HISTORIAL = "No hay movimientos registrados en el historial."
MENSAJE_ERROR_HISTORIAL = "No se pudo cargar el historial de cambios."
TEXTO_CARGANDO_HISTORIAL = "Cargando el historial de cambios…"
TEXTO_ANTERIOR = "Anterior"
TEXTO_SIGUIENTE = "Siguiente"

# Variables CSS de la paleta de tema con reserva clara (RNF-4).
_VAR_SUPERFICIE = "var(--tema-superficie, #FFFFFF)"
_VAR_SUPERFICIE_ALTERNA = "var(--tema-superficie-alterna, #F9FAFB)"
_VAR_TEXTO_PRINCIPAL = "var(--tema-texto-principal, #111827)"
_VAR_TEXTO_SECUNDARIO = "var(--tema-texto-secundario, #4B5563)"
_VAR_BORDE = "var(--tema-borde, #D1D5DB)"
_VAR_BORDE_FUERTE = "var(--tema-borde-fuerte, #6B7280)"
_VAR_ANILLO_FOCO = "var(--tema-anillo-foco, #1D4ED8)"
_VAR_ESTADO_VACIO_FONDO = "var(--tema-estado-vacio-fondo, #F9FAFB)"
_VAR_ESTADO_VACIO_BORDE = "var(--tema-estado-vacio-borde, #6B7280)"
_VAR_ESTADO_VACIO_TEXTO = "var(--tema-estado-vacio-texto, #111827)"
_VAR_ERROR_FONDO = "var(--tema-estado-error-fondo, #FEF2F2)"
_VAR_ERROR_BORDE = "var(--tema-estado-error-borde, #B91C1C)"
_VAR_ERROR_TEXTO = "var(--tema-estado-error-texto, #7F1D1D)"
_VAR_ACENTO = "var(--tema-acento, #1D4ED8)"
_VAR_TEXTO_SOBRE_ACENTO = "var(--tema-texto-sobre-acento, #FFFFFF)"
_VAR_DESHABILITADO_FONDO = "var(--tema-deshabilitado-fondo, #F3F4F6)"
_VAR_DESHABILITADO_TEXTO = "var(--tema-deshabilitado-texto, #9CA3AF)"
_VAR_DESHABILITADO_BORDE = "var(--tema-deshabilitado-borde, #D1D5DB)"

#: Reglas de foco, tarjetas y botones de paginación (RNF-3, RNF-4).
ESTILOS_HISTORIAL = """
.historial-entrada {
  background-color: var(--tema-superficie, #FFFFFF);
  border: 1px solid var(--tema-borde, #D1D5DB);
  border-left: 4px solid var(--tema-acento, #1D4ED8);
  border-radius: 8px;
  padding: 0.75rem;
  min-width: 0;
  overflow-wrap: anywhere;
}
.historial-entrada:nth-child(even) {
  background-color: var(--tema-superficie-alterna, #F9FAFB);
}
.historial-paginacion-boton:focus-visible {
  outline: 2px solid var(--tema-anillo-foco, #1D4ED8);
  outline-offset: 2px;
}
.historial-paginacion-boton:disabled {
  opacity: 0.45;
  cursor: not-allowed;
}
"""


def _elegir(condicion: Any, verdadero: Any, falso: Any) -> Any:
    """Elige entre dos valores o componentes, sea condición `Var` o booleana."""
    if isinstance(condicion, rx.Var):
        return rx.cond(condicion, verdadero, falso)
    return verdadero if bool(condicion) else falso


def _a_texto(valor: Any) -> Any:
    """Convierte un valor primitivo o `Var` en texto para mostrar."""
    if isinstance(valor, rx.Var):
        return valor.to(str)
    return str(valor)


def _texto_o_sin_dato(valor: Any) -> Any:
    """Texto visible de un campo; nulo o vacío se muestra como «Sin dato»."""
    if isinstance(valor, rx.Var):
        texto = valor.to(str).strip()
        vacio = _elegir(valor.is_none(), True, texto.length() == 0)
        return _elegir(vacio, SIN_DATO, texto)
    if valor is None:
        return SIN_DATO
    texto = str(valor).strip()
    return texto or SIN_DATO


def _campo(etiqueta: str, valor: Any) -> rx.Component:
    """Un campo etiqueta/valor de una entrada del historial."""
    return rx.el.div(
        rx.el.dt(
            etiqueta,
            style={
                "margin": "0",
                "color": _VAR_TEXTO_SECUNDARIO,
                "font_size": "0.75rem",
                "font_weight": "600",
                "line_height": "1.25",
                "min_width": "0",
                "overflow_wrap": "anywhere",
            },
        ),
        rx.el.dd(
            _texto_o_sin_dato(valor),
            style={
                "margin": "0",
                "color": _VAR_TEXTO_PRINCIPAL,
                "font_size": "0.875rem",
                "font_weight": "500",
                "line_height": "1.35",
                "min_width": "0",
                "overflow_wrap": "anywhere",
                "word_break": "break-word",
                "white_space": "pre-wrap",
            },
        ),
        style={
            "display": "flex",
            "flex_direction": "column",
            "gap": "0.1rem",
            "min_width": "0",
            "overflow_wrap": "anywhere",
        },
    )


def _entrada_historial(entrada: Any) -> rx.Component:
    """Tarjeta de una entrada de bitácora con sus cinco datos legibles (RF-7)."""
    return rx.el.li(
        rx.el.dl(
            _campo("Fecha y hora", entrada["fecha_hora"]),
            _campo("Responsable", entrada["responsable"]),
            _campo("Tipo de acción", entrada["tipo_accion"]),
            _campo("Registro", entrada["registro"]),
            _campo("Impacto", entrada["impacto"]),
            style={
                "display": "flex",
                "flex_direction": "column",
                "gap": "0.5rem",
                "margin": "0",
                "min_width": "0",
                "overflow_wrap": "anywhere",
            },
        ),
        class_name="historial-entrada",
        style={
            "min_width": "0",
            "overflow_wrap": "anywhere",
            "list_style_type": "none",
        },
    )


def _boton_pagina(
    texto: str,
    etiqueta_accesible: str,
    deshabilitado: Any,
    on_click: Any,
) -> rx.Component:
    """Botón de paginación del historial con tamaño táctil de 44 px (RNF-3)."""
    props: dict[str, Any] = {
        "type": "button",
        "disabled": deshabilitado,
        "class_name": "historial-paginacion-boton",
        "custom_attrs": {"aria-label": etiqueta_accesible},
        "style": {
            "min_height": "2.75rem",
            "min_width": "2.75rem",
            "padding": "0.45rem 0.8rem",
            "border": "1px solid",
            "border_color": _elegir(
                deshabilitado,
                _VAR_DESHABILITADO_BORDE,
                _VAR_BORDE_FUERTE,
            ),
            "border_radius": "6px",
            "background_color": _elegir(
                deshabilitado,
                _VAR_DESHABILITADO_FONDO,
                _VAR_SUPERFICIE,
            ),
            "color": _elegir(
                deshabilitado,
                _VAR_DESHABILITADO_TEXTO,
                _VAR_TEXTO_PRINCIPAL,
            ),
            "font_family": "inherit",
            "font_size": "0.8125rem",
            "font_weight": "600",
            "cursor": "pointer",
        },
    }
    if on_click is not None:
        props["on_click"] = on_click
    return rx.el.button(texto, **props)


def _resumen_por_defecto(total: Any) -> Any:
    """Resumen legible si el llamador no entrega uno calculado."""
    if isinstance(total, rx.Var):
        return _elegir(total == 0, "0 resultados", "Total de " + _a_texto(total))
    if total == 0:
        return "0 resultados"
    return f"Total de {total}"


def historial(
    filas: Any,
    *,
    cargado: Any = True,
    error: Any = None,
    pagina: Any = 1,
    total_paginas: Any = 1,
    total: Any = None,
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
    """Lista paginada de la bitácora, de la más reciente a la más antigua (RF-7).

    Args:
        filas: Entradas visibles ya formateadas (lista o `Var` de lista).
        cargado: Indica si la lectura terminó (`False` muestra «Cargando…»).
        error: Mensaje en español de error de lectura o `None`.
        pagina: Página actual (1-indexada).
        total_paginas: Número total de páginas.
        total: Total de entradas de la bitácora.
        resumen: Texto de resumen de resultados ya calculado.
        hay_anterior / hay_siguiente: Habilitan los botones de paginación.
        on_anterior / on_siguiente: Handlers de los botones de paginación.
        on_reintentar: Handler opcional del botón «Reintentar» ante error.
        mensaje_vacio / mensaje_error / texto_cargando: Textos en español.
        texto_anterior / texto_siguiente: Rótulos de los botones.
        etiqueta_lista: Nombre accesible de la lista de entradas.
    """
    es_vacio = _elegir(
        _elegir(total is not None, total == 0, False),
        True,
        _elegir(
            isinstance(filas, rx.Var),
            filas.length() == 0,
            len(filas) == 0 if not isinstance(filas, rx.Var) else True,
        ),
    )

    lista_o_vacio = _elegir(
        es_vacio,
        rx.el.p(
            mensaje_vacio,
            role="status",
            style={
                "margin": "0",
                "padding": "1rem",
                "color": _VAR_ESTADO_VACIO_TEXTO,
                "font_size": "0.9375rem",
                "background_color": _VAR_ESTADO_VACIO_FONDO,
                "border": f"1px dashed {_VAR_ESTADO_VACIO_BORDE}",
                "border_radius": "8px",
                "overflow_wrap": "anywhere",
            },
        ),
        rx.el.ol(
            rx.foreach(filas, _entrada_historial),
            custom_attrs={"aria-label": etiqueta_lista},
            style={
                "display": "flex",
                "flex_direction": "column",
                "gap": "0.75rem",
                "margin": "0",
                "padding": "0",
                "width": "100%",
                "min_width": "0",
                "list_style_type": "none",
            },
        ),
    )

    resumen_visible = resumen if resumen is not None else _resumen_por_defecto(total)
    barra_paginacion = rx.el.div(
        rx.el.p(
            resumen_visible,
            role="status",
            custom_attrs={"aria-live": "polite"},
            style={
                "margin": "0",
                "color": _VAR_TEXTO_SECUNDARIO,
                "font_size": "0.8125rem",
                "min_width": "0",
                "overflow_wrap": "anywhere",
            },
        ),
        rx.el.div(
            _boton_pagina(
                texto_anterior,
                "Página anterior",
                _elegir(hay_anterior, False, True),
                on_anterior,
            ),
            rx.el.span(
                "Página " + _a_texto(pagina) + " de " + _a_texto(total_paginas),
                style={
                    "color": _VAR_TEXTO_PRINCIPAL,
                    "font_size": "0.8125rem",
                    "font_weight": "600",
                    "min_width": "0",
                    "overflow_wrap": "anywhere",
                },
            ),
            _boton_pagina(
                texto_siguiente,
                "Página siguiente",
                _elegir(hay_siguiente, False, True),
                on_siguiente,
            ),
            style={
                "display": "flex",
                "align_items": "center",
                "gap": "0.5rem",
                "flex_wrap": "wrap",
                "min_width": "0",
            },
        ),
        style={
            "display": "flex",
            "align_items": "center",
            "justify_content": "space-between",
            "gap": "0.75rem",
            "flex_wrap": "wrap",
            "width": "100%",
            "min_width": "0",
            "margin_top": "0.75rem",
        },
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
                    "font_size": "0.9375rem",
                    "font_weight": "600",
                    "overflow_wrap": "anywhere",
                },
            ),
            *(
                [
                    rx.el.button(
                        "Reintentar",
                        type="button",
                        class_name="historial-paginacion-boton",
                        custom_attrs={"aria-label": "Reintentar carga del historial"},
                        on_click=on_reintentar,
                        style={
                            "min_height": "2.75rem",
                            "min_width": "2.75rem",
                            "padding": "0.5rem 1rem",
                            "border": f"1px solid {_VAR_ACENTO}",
                            "border_radius": "8px",
                            "background_color": _VAR_ACENTO,
                            "color": _VAR_TEXTO_SOBRE_ACENTO,
                            "font_family": "inherit",
                            "font_size": "0.875rem",
                            "font_weight": "600",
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
                "gap": "0.75rem",
                "width": "100%",
                "min_width": "0",
                "padding": "1rem",
                "background_color": _VAR_ERROR_FONDO,
                "border": f"1px solid {_VAR_ERROR_BORDE}",
                "border_radius": "8px",
            },
        ),
        _elegir(
            cargado,
            rx.el.div(
                lista_o_vacio,
                barra_paginacion,
                style={
                    "display": "flex",
                    "flex_direction": "column",
                    "width": "100%",
                    "min_width": "0",
                },
            ),
            rx.el.p(
                texto_cargando,
                role="status",
                custom_attrs={"aria-live": "polite"},
                style={
                    "margin": "0",
                    "color": _VAR_TEXTO_SECUNDARIO,
                    "font_size": "0.9375rem",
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
            "gap": "0.75rem",
            "width": "100%",
            "max_width": "100%",
            "min_width": "0",
            "overflow_wrap": "anywhere",
        },
    )
