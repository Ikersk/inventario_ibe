"""Contenedor de tabla reutilizable (RF-26, RF-28, RF-30, RF-34, RF-37, RF-43).

Componente autónomo: solo depende de `reflex` y de la biblioteca estándar.
Recibe columnas, filas ya preparadas (primitivos o componentes), estado vacío,
paginación y callbacks por argumento; no conoce los modelos, el estado, los
datos de consulta ni las páginas del inventario.

Incluye un panel contenedor de nivel 2, cabeceras estilizadas, filas enfocables
y activables con Enter/Espacio (sin desplazar la página), chevron estático de
pista, celdas de una línea con elipsis y valor completo accesible, prioridad de
columnas en móvil (≤768 px), estado vacío, paginación con botones deshabilitados
en extremos, página actual y resumen «Mostrando X–Y de N» o «0 resultados».
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from decimal import Decimal
from typing import Any

import reflex as rx

AUSENTE = "—"
RESUMEN_VACIO = "0 resultados"
MENSAJE_VACIO_POR_DEFECTO = "No hay resultados para mostrar."

_FUENTE_MONOESPACIADA = "var(--tema-fuente-mono, \"JetBrains Mono\", ui-monospace, SFMono-Regular, Menlo, Consolas, monospace)"

# Tokens de la paleta de tema con reserva clara; el componente no conoce `tema` (RF-22).
_TEMA_SUPERFICIE = "var(--tema-superficie, #F8FAFC)"
_TEMA_SUPERFICIE_ALTERNA = "var(--tema-superficie-alterna, #EEF2F6)"
_TEMA_SUPERFICIE_HOVER = "var(--tema-superficie-hover, #E2E8F0)"
_TEMA_TEXTO_PRINCIPAL = "var(--tema-texto-principal, #0F172A)"
_TEMA_TEXTO_SECUNDARIO = "var(--tema-texto-secundario, #475569)"
_TEMA_BORDE = "var(--tema-borde, #7C8AA0)"
_TEMA_BORDE_FUERTE = "var(--tema-borde-fuerte, #56657A)"
_TEMA_ANILLO_FOCO = "var(--tema-anillo-foco, #1D4E89)"
_TEMA_ESTADO_VACIO_FONDO = "var(--tema-estado-vacio-fondo, #EEF2F6)"
_TEMA_ESTADO_VACIO_BORDE = "var(--tema-estado-vacio-borde, #56657A)"
_TEMA_ESTADO_VACIO_TEXTO = "var(--tema-estado-vacio-texto, #0F172A)"
_TEMA_DESHABILITADO_FONDO = "var(--tema-deshabilitado-fondo, #E2E8F0)"
_TEMA_DESHABILITADO_TEXTO = "var(--tema-deshabilitado-texto, #64748B)"
_TEMA_DESHABILITADO_BORDE = "var(--tema-deshabilitado-borde, #7C8AA0)"

_JS_ACTIVAR_FILA = (
    "(event) => {"
    " if (event.key === 'Enter' || event.key === ' ' || event.key === 'Spacebar') {"
    " event.preventDefault();"
    " event.currentTarget.click();"
    " }"
    "}"
)

_ESTILOS_TABLA = """
.rx-dt-panel {
  background-color: var(--tema-superficie, #F8FAFC);
  border: 1px solid var(--tema-borde, #7C8AA0);
  border-radius: var(--tema-radio-control, 6px);
  padding: var(--tema-espaciado-12, 12px);
  box-sizing: border-box;
}
.rx-dt-tabla {
  width: 100%;
  max-width: 100%;
  border-collapse: collapse;
  table-layout: auto;
}
.rx-dt-tabla th {
  text-transform: none;
}
.rx-dt-una-linea {
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.rx-dt-pista {
  width: 4%;
  min-width: 2.5rem;
  white-space: nowrap;
  text-align: right;
}
.rx-dt-fila-interactiva {
  cursor: pointer;
}
.rx-dt-fila-interactiva:hover {
  background-color: var(--tema-superficie-hover, #E2E8F0) !important;
}
.rx-dt-fila-interactiva:hover td {
  background-color: transparent;
}
.rx-dt-fila-interactiva:focus-visible {
  outline: 2px solid var(--tema-anillo-foco, #1D4E89);
  outline-offset: -2px;
}
.rx-dt-boton:disabled {
  opacity: 0.45;
  cursor: not-allowed;
}
.rx-dt-boton:focus-visible {
  outline: 2px solid var(--tema-anillo-foco, #1D4E89);
  outline-offset: 2px;
}
@media (max-width: 768px) {
  .rx-dt-tabla .rx-dt-opcional {
    display: none;
  }
  .rx-dt-pista {
    display: table-cell !important;
  }
  .rx-dt-boton {
    min-height: var(--tema-altura-control-movil, 44px) !important;
  }
}
"""


@dataclass(frozen=True)
class ColumnaTabla:
    """Definición primitiva de una columna de `data_table_shell`."""

    clave: str
    etiqueta: str
    monoespaciada: bool = False
    prioritaria_movil: bool = False
    ancho: str | None = None
    proporcion: str | None = None
    ancho_minimo: str | None = None
    una_linea: bool = True
    principal: bool = False
    tabular: bool = False


def _es_var(valor: Any) -> bool:
    return isinstance(valor, rx.Var)


def _es_componente(valor: Any) -> bool:
    return isinstance(valor, rx.Component)


def _elegir(condicion: Any, verdadero: Any, falso: Any) -> Any:
    if isinstance(condicion, rx.Var):
        return rx.cond(condicion, verdadero, falso)
    return verdadero if bool(condicion) else falso


def _numero_a_texto(valor: int | float) -> str:
    decimal = Decimal(str(valor))
    if decimal == 0:
        return "0"
    texto = format(decimal, "f")
    if "." in texto:
        texto = texto.rstrip("0").rstrip(".")
    return texto


def _texto_celda(valor: Any) -> Any:
    """Convierte un valor primitivo (o Var) en texto visible para la celda."""
    if _es_componente(valor):
        return valor
    if _es_var(valor):
        limpio = rx.cond(valor.is_none(), "", valor.to_string().strip('"'))
        ausente = rx.cond(valor.is_none(), True, limpio.length() == 0)
        return rx.cond(ausente, AUSENTE, limpio)
    if valor is None:
        return AUSENTE
    if isinstance(valor, bool):
        return "Sí" if valor else "No"
    if isinstance(valor, (int, float)):
        return _numero_a_texto(valor)
    texto = str(valor).strip()
    return texto or AUSENTE


def _valor_celda(fila: Any, clave: str) -> Any:
    if isinstance(fila, Mapping):
        return fila.get(clave)
    return fila[clave]


def _a_texto(valor: Any) -> Any:
    return valor.to(str) if _es_var(valor) else str(valor)


def _clase_celda(columna: ColumnaTabla) -> str:
    clases = ["rx-dt-celda"]
    if columna.prioritaria_movil:
        clases.append("rx-dt-prioritaria")
    else:
        clases.append("rx-dt-opcional")
    if columna.una_linea:
        clases.append("rx-dt-una-linea")
    if columna.principal:
        clases.append("rx-dt-principal")
    return " ".join(clases)


def _estilo_celda(
    columna: ColumnaTabla,
    *,
    cabecera: bool = False,
    es_principal: bool = False,
) -> dict[str, Any]:
    estilo: dict[str, Any] = {
        "padding": "var(--tema-espaciado-8, 8px) var(--tema-espaciado-12, 12px)",
        "text_align": "left",
        "vertical_align": "middle",
        "min_width": columna.ancho_minimo or "0",
        "line_height": "1.35",
    }
    if columna.una_linea:
        estilo.update(
            {
                "white_space": "nowrap",
                "overflow": "hidden",
                "text_overflow": "ellipsis",
                "max_width": "0",
            }
        )
    else:
        estilo.update(
            {
                "overflow_wrap": "anywhere",
                "word_break": "break-word",
            }
        )
    if cabecera:
        estilo.update(
            {
                "background_color": _TEMA_SUPERFICIE_ALTERNA,
                "color": _TEMA_TEXTO_SECUNDARIO,
                "font_size": "var(--tema-texto-nivel-4, 12px)",
                "font_weight": "var(--tema-peso-medio, 500)",
                "text_transform": "none",
                "border_bottom": f"1px solid {_TEMA_BORDE}",
            }
        )
    else:
        estilo.update(
            {
                "color": _TEMA_TEXTO_PRINCIPAL,
                "font_size": "var(--tema-texto-nivel-3, 14px)",
                "font_weight": (
                    "var(--tema-peso-medio, 500)"
                    if columna.principal
                    else "var(--tema-peso-regular, 400)"
                ),
                "border_bottom": f"1px solid {_TEMA_BORDE}",
            }
        )
    if columna.monoespaciada and not cabecera:
        estilo["font_family"] = _FUENTE_MONOESPACIADA
    if columna.tabular:
        estilo["font_variant_numeric"] = "tabular-nums"
    if columna.proporcion:
        estilo["width"] = columna.proporcion
    elif columna.ancho:
        estilo["width"] = columna.ancho
    return estilo


def _estilo_fila(interactiva: bool, indice: Any = 0) -> dict[str, Any]:
    fondo = _elegir(indice % 2 == 1, _TEMA_SUPERFICIE_ALTERNA, _TEMA_SUPERFICIE)
    estilo: dict[str, Any] = {
        "background_color": fondo,
        "transition": "background-color 120ms ease",
    }
    if interactiva:
        estilo["cursor"] = "pointer"
    return estilo


def _resolver_evento(callback: Any) -> Any:
    if callback is None:
        return None
    if isinstance(callback, rx.EventHandler):
        return callback
    if callable(callback):
        return callback()
    return callback


def _nombre_accesible_por_defecto(
    fila: Any, columna: ColumnaTabla | None, clave_id: str
) -> Any:
    valor = _valor_celda(fila, columna.clave if columna is not None else clave_id)
    if valor is None or _es_componente(valor):
        return "Abrir detalle del registro"
    if _es_var(valor):
        limpio = rx.cond(valor.is_none(), "", valor.to_string().strip('"'))
        ausente = rx.cond(valor.is_none(), True, limpio.length() == 0)
        return rx.cond(
            ausente,
            "Abrir detalle del registro",
            "Abrir detalle de " + limpio,
        )
    texto = str(valor).strip()
    if not texto:
        return "Abrir detalle del registro"
    return f"Abrir detalle de {texto}"


def _resumen_pagina(
    filas: Any,
    pagina: Any,
    total: Any,
    tamano_pagina: int,
    resumen: Any,
) -> Any:
    if resumen is not None:
        return resumen

    total_efectivo = total
    if total_efectivo is None:
        if _es_var(filas):
            total_efectivo = filas.length()
        else:
            total_efectivo = len(filas)

    if _es_var(total_efectivo):
        es_cero = total_efectivo == 0
    else:
        es_cero = total_efectivo <= 0

    inicio = (pagina - 1) * tamano_pagina + 1
    fin_potencial = pagina * tamano_pagina
    fin = _elegir(total_efectivo < fin_potencial, total_efectivo, fin_potencial)

    mostrado = (
        "Mostrando "
        + _a_texto(inicio)
        + "–"
        + _a_texto(fin)
        + " de "
        + _a_texto(total_efectivo)
    )
    return _elegir(es_cero, RESUMEN_VACIO, mostrado)


def _texto_pagina(pagina: Any, total_paginas: Any) -> Any:
    if _es_var(pagina) or _es_var(total_paginas):
        return (
            "Página "
            + _a_texto(pagina)
            + " de "
            + _a_texto(total_paginas)
        )
    return f"Página {pagina} de {total_paginas}"


def _esta_deshabilitado_anterior(pagina: Any) -> Any:
    return pagina <= 1


def _esta_deshabilitado_siguiente(pagina: Any, total_paginas: Any) -> Any:
    if _es_var(pagina) or _es_var(total_paginas):
        return rx.cond(
            total_paginas <= 1,
            True,
            pagina >= total_paginas,
        )
    return total_paginas <= 1 or pagina >= total_paginas


def _boton_pagina(
    texto: str,
    etiqueta_accesible: str,
    deshabilitado: Any,
    callback: Any,
) -> rx.Component:
    evento = _resolver_evento(callback)
    if evento is None:
        deshabilitado_efectivo = True
    else:
        deshabilitado_efectivo = deshabilitado

    props: dict[str, Any] = {
        "type": "button",
        "disabled": deshabilitado_efectivo,
        "class_name": "rx-dt-boton",
        "style": {
            "min_height": "var(--tema-altura-control-escritorio, 36px)",
            "min_width": "2.75rem",
            "padding": "var(--tema-espaciado-8, 8px) var(--tema-espaciado-12, 12px)",
            "border": "1px solid",
            "border_color": _elegir(
                deshabilitado_efectivo,
                _TEMA_DESHABILITADO_BORDE,
                _TEMA_BORDE_FUERTE,
            ),
            "border_radius": "var(--tema-radio-control, 6px)",
            "background_color": _elegir(
                deshabilitado_efectivo,
                _TEMA_DESHABILITADO_FONDO,
                _TEMA_SUPERFICIE,
            ),
            "color": _elegir(
                deshabilitado_efectivo,
                _TEMA_DESHABILITADO_TEXTO,
                _TEMA_TEXTO_PRINCIPAL,
            ),
            "font_size": "var(--tema-texto-nivel-3, 14px)",
            "font_weight": "var(--tema-peso-medio, 500)",
            "cursor": "pointer",
        },
        "custom_attrs": {"aria-label": etiqueta_accesible},
    }
    if evento is not None:
        props["on_click"] = evento
    return rx.el.button(texto, **props)


def _crear_estado_vacio(
    mensaje_vacio: str, accion_vacio: rx.Component | None
) -> rx.Component:
    hijos: list[Any] = [
        rx.el.p(
            mensaje_vacio,
            style={
                "margin": "0",
                "color": _TEMA_ESTADO_VACIO_TEXTO,
                "font_size": "var(--tema-texto-nivel-3, 14px)",
                "font_weight": "var(--tema-peso-medio, 500)",
            },
        )
    ]
    if accion_vacio is not None:
        hijos.append(accion_vacio)
    return rx.el.div(
        *hijos,
        role="status",
        style={
            "display": "flex",
            "flex_direction": "column",
            "align_items": "center",
            "justify_content": "center",
            "gap": "var(--tema-espaciado-12, 12px)",
            "width": "100%",
            "min_width": "0",
            "padding": "var(--tema-espaciado-24, 24px) var(--tema-espaciado-16, 16px)",
            "background_color": _TEMA_ESTADO_VACIO_FONDO,
            "border": f"1px dashed {_TEMA_ESTADO_VACIO_BORDE}",
            "border_radius": "var(--tema-radio-control, 6px)",
            "text_align": "center",
        },
    )


def _celda_pista(cabecera: bool = False) -> rx.Component:
    """Celda estrecha con el chevron estático de pista de fila clicable (RF-6)."""
    estilo: dict[str, Any] = {
        "width": "4%",
        "min_width": "2.5rem",
        "padding": "var(--tema-espaciado-8, 8px) var(--tema-espaciado-12, 12px)",
        "text_align": "right",
        "vertical_align": "middle",
        "border_bottom": f"1px solid {_TEMA_BORDE}",
    }
    if cabecera:
        estilo.update(
            {
                "background_color": _TEMA_SUPERFICIE_ALTERNA,
                "border_bottom": f"1px solid {_TEMA_BORDE}",
            }
        )
    return (
        rx.el.th(
            "",
            class_name="rx-dt-celda rx-dt-pista rx-dt-prioritaria",
            style=estilo,
            custom_attrs={"aria-hidden": "true"},
        )
        if cabecera
        else rx.el.td(
            rx.icon(
                "chevron-right",
                size=16,
                stroke_width=2,
                custom_attrs={"aria-hidden": "true"},
                style={
                    "color": _TEMA_TEXTO_SECUNDARIO,
                    "display": "block",
                    "margin_left": "auto",
                    "flex_shrink": 0,
                },
            ),
            class_name="rx-dt-celda rx-dt-pista rx-dt-prioritaria",
            style=estilo,
        )
    )


def data_table_shell(
    columnas: Sequence[ColumnaTabla],
    filas: Any,
    *,
    clave_id: str = "id",
    on_row_click: Callable[[Any], Any] | None = None,
    nombre_accesible_fila: Callable[[Any], Any] | None = None,
    render_celda: Callable[[ColumnaTabla, Any], Any] | None = None,
    mensaje_vacio: str = MENSAJE_VACIO_POR_DEFECTO,
    accion_vacio: rx.Component | None = None,
    pagina: Any = 1,
    total_paginas: Any = 1,
    total: Any = None,
    tamano_pagina: int = 25,
    resumen: Any = None,
    on_pagina_anterior: Any = None,
    on_pagina_siguiente: Any = None,
    texto_anterior: str = "Anterior",
    texto_siguiente: str = "Siguiente",
    etiqueta_tabla: str | None = None,
    prefijo_id_fila: str | None = None,
    mostrar_cabecera: bool = True,
    pista_estatica: bool = True,
    class_name: str | None = None,
) -> rx.Component:
    """Tabla paginada reutilizable.

    Args:
        columnas: Definiciones primitivas de las columnas; las marcadas con
            `prioritaria_movil=True` siguen visibles a ≤768 px.
        filas: Secuencia de mapeos con valores primitivos o componentes, o un
            `Var` de lista cuando la tabla se alimenta del estado.
        clave_id: Clave del identificador de fila usado en `on_row_click`.
        on_row_click: Callback que recibe el identificador de la fila y
            devuelve el evento de apertura/acción; si se indica, la fila es
            enfocable y activable con Enter y Espacio sin scroll.
        nombre_accesible_fila: Callable opcional que recibe la fila y devuelve
            el nombre accesible (por ejemplo «Abrir detalle de …»).
        render_celda: Callable opcional `(columna, fila) -> primitivo|Component`
            para celdas personalizadas como el indicador NFPA.
        mensaje_vacio: Texto en español cuando no hay filas.
        accion_vacio: Componente opcional de acción dentro del estado vacío.
        pagina: Página actual (1-indexada).
        total_paginas: Número total de páginas.
        total: Total de resultados; si se omite y `resumen` es `None`, se usa
            la longitud de las filas mostradas.
        tamano_pagina: Filas por página (25 por defecto) para calcular el rango.
        resumen: Texto listo para mostrar (por ejemplo el de `paginar`); si se
            entrega, tiene prioridad sobre el cálculo interno.
        on_pagina_anterior / on_pagina_siguiente: Callbacks de paginación.
        texto_anterior / texto_siguiente: Rótulos de los botones.
        etiqueta_tabla: `aria-label` opcional de la tabla.
        prefijo_id_fila: Prefijo opcional para el atributo `id` de cada fila
            (`prefijo + id`); permite devolver el foco a la fila que abrió un
            diálogo externo.
        mostrar_cabecera: Si es `True`, muestra la fila de cabecera.
        pista_estatica: Si es `True` y la fila es clicable, añade el chevron
            estático decorativo de pista al final de la fila.
        class_name: Clase CSS opcional para el contenedor.
    """
    if not columnas:
        raise ValueError("data_table_shell requiere al menos una columna.")

    indice_principal = next(
        (indice for indice, columna in enumerate(columnas) if columna.principal),
        0,
    )
    mostrar_pista = pista_estatica and on_row_click is not None

    def _render_fila(fila: Any, indice: int = 0) -> rx.Component:
        celdas: list[rx.Component] = []
        for indice_columna, columna in enumerate(columnas):
            if render_celda is not None:
                valor = render_celda(columna, fila)
            else:
                valor = _valor_celda(fila, columna.clave)
            contenido = valor if _es_componente(valor) else _texto_celda(valor)
            attrs_celda: dict[str, Any] = {}
            if columna.una_linea and not _es_componente(contenido):
                attrs_celda["title"] = contenido
            celdas.append(
                rx.el.td(
                    contenido,
                    class_name=_clase_celda(columna),
                    style=_estilo_celda(
                        columna,
                        es_principal=indice_columna == indice_principal,
                    ),
                    custom_attrs=attrs_celda or None,
                )
            )
        if mostrar_pista:
            celdas.append(_celda_pista())

        id_fila = _valor_celda(fila, clave_id)
        evento = None
        if on_row_click is not None:
            evento = on_row_click(id_fila)

        attrs_fila: dict[str, Any] = {}
        props_fila: dict[str, Any] = {}
        if prefijo_id_fila is not None:
            attrs_fila["id"] = prefijo_id_fila + _a_texto(id_fila)
        if evento is not None:
            if nombre_accesible_fila is not None:
                etiqueta_fila = nombre_accesible_fila(fila)
            else:
                etiqueta_fila = _nombre_accesible_por_defecto(
                    fila, columnas[0], clave_id
                )
            attrs_fila["aria-label"] = etiqueta_fila
            attrs_fila["onKeyDown"] = rx.Var(_js_expr=_JS_ACTIVAR_FILA)
            props_fila["on_click"] = evento
            props_fila["tab_index"] = 0
            props_fila["role"] = "button"

        return rx.el.tr(
            *celdas,
            class_name=(
                "rx-dt-fila rx-dt-fila-interactiva"
                if evento is not None
                else "rx-dt-fila"
            ),
            style=_estilo_fila(evento is not None, indice),
            custom_attrs=attrs_fila or None,
            **props_fila,
        )

    def _crear_tabla() -> rx.Component:
        partes: list[Any] = []
        if mostrar_cabecera:
            cabeceras = [
                rx.el.th(
                    columna.etiqueta,
                    class_name=_clase_celda(columna),
                    style=_estilo_celda(
                        columna,
                        cabecera=True,
                        es_principal=indice_columna == indice_principal,
                    ),
                    custom_attrs={"scope": "col"},
                )
                for indice_columna, columna in enumerate(columnas)
            ]
            if mostrar_pista:
                cabeceras.append(_celda_pista(cabecera=True))
            partes.append(rx.el.thead(rx.el.tr(*cabeceras)))

        if _es_var(filas):
            cuerpo = rx.el.tbody(rx.foreach(filas, _render_fila))
        else:
            cuerpo = rx.el.tbody(
                *[_render_fila(fila, indice) for indice, fila in enumerate(filas)]
            )
        partes.append(cuerpo)

        attrs_tabla: dict[str, Any] | None = None
        if etiqueta_tabla is not None:
            attrs_tabla = {"aria-label": etiqueta_tabla}

        return rx.el.table(
            *partes,
            class_name="rx-dt-tabla",
            style={
                "width": "100%",
                "max_width": "100%",
                "border_collapse": "collapse",
                "table_layout": "auto",
            },
            custom_attrs=attrs_tabla,
        )

    tabla = _crear_tabla()
    estado_vacio = _crear_estado_vacio(mensaje_vacio, accion_vacio)

    if _es_var(filas):
        contenido = _elegir(filas.length() > 0, tabla, estado_vacio)
    else:
        contenido = tabla if len(filas) > 0 else estado_vacio

    resumen_texto = _resumen_pagina(
        filas,
        pagina,
        total,
        tamano_pagina,
        resumen,
    )
    texto_pagina = _texto_pagina(pagina, total_paginas)

    anterior_deshabilitado = _esta_deshabilitado_anterior(pagina)
    siguiente_deshabilitado = _esta_deshabilitado_siguiente(pagina, total_paginas)

    boton_anterior = _boton_pagina(
        texto_anterior,
        "Página anterior",
        anterior_deshabilitado,
        on_pagina_anterior,
    )
    boton_siguiente = _boton_pagina(
        texto_siguiente,
        "Página siguiente",
        siguiente_deshabilitado,
        on_pagina_siguiente,
    )

    barra_paginacion = rx.el.div(
        rx.el.p(
            resumen_texto,
            role="status",
            custom_attrs={"aria-live": "polite"},
            style={
                "margin": "0",
                "color": _TEMA_TEXTO_SECUNDARIO,
                "font_size": "var(--tema-texto-nivel-4, 12px)",
                "font_variant_numeric": "tabular-nums",
            },
        ),
        rx.el.div(
            boton_anterior,
            rx.el.span(
                texto_pagina,
                style={
                    "color": _TEMA_TEXTO_PRINCIPAL,
                    "font_size": "var(--tema-texto-nivel-4, 12px)",
                    "font_weight": "var(--tema-peso-medio, 500)",
                    "font_variant_numeric": "tabular-nums",
                },
            ),
            boton_siguiente,
            style={
                "display": "flex",
                "align_items": "center",
                "gap": "var(--tema-espaciado-8, 8px)",
                "flex_wrap": "wrap",
            },
        ),
        style={
            "display": "flex",
            "align_items": "center",
            "justify_content": "space-between",
            "gap": "var(--tema-espaciado-12, 12px)",
            "flex_wrap": "wrap",
            "width": "100%",
            "min_width": "0",
            "margin_top": "var(--tema-espaciado-8, 8px)",
        },
    )

    clases_panel = "rx-dt-panel" + (f" {class_name}" if class_name else "")
    return rx.el.div(
        rx.el.style(_ESTILOS_TABLA),
        contenido,
        barra_paginacion,
        class_name=clases_panel,
        style={
            "width": "100%",
            "max_width": "100%",
            "min_width": "0",
            "background_color": _TEMA_SUPERFICIE,
            "border": f"1px solid {_TEMA_BORDE}",
            "border_radius": "var(--tema-radio-control, 6px)",
            "padding": "var(--tema-espaciado-12, 12px)",
            "box_sizing": "border-box",
            "overflow_x": "auto",
        },
    )
