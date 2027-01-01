"""Sección «Catálogos»: ocho pestañas con valores, conteo y renombrado (RF-1 a RF-8).

Componente reutilizable y aislado: recibe los catálogos ya calculados, el estado
de carga/error y los handlers por argumento; no importa modelos, estado ni el
módulo de tema. Muestra una barra de pestañas con los ocho catálogos en el orden
recibido (orden fijo de la spec calculado en el estado), con «Zona» activa por
defecto y solo el panel del catálogo activo; dentro de cada panel, una fila
compacta por valor representativo con su conteo total de registros y la acción
«Renombrar» a la derecha, con un nombre accesible que incluye valor y catálogo,
estado vacío en español por catálogo y estado de error con «Reintentar». No
existe ninguna acción de borrado de valores de catálogo.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

import reflex as rx

from inventario_ibe.components.esqueleto import esqueleto_catalogos

#: Textos visibles y accesibles en español (RNF-5).
TEXTO_RENOMBRAR = "Renombrar"
TEXTO_REINTENTAR = "Reintentar"
MENSAJE_VACIO_CATALOGO = "Sin valores presentes."
MENSAJE_ERROR_CATALOGOS = (
    "No se pudieron cargar los catálogos. Inténtalo de nuevo."
)
ETIQUETA_SECCION_CATALOGOS = "Catálogos"
ETIQUETA_REINTENTAR_CATALOGOS = "Reintentar carga de los catálogos"

#: Nombres legibles y únicos de los ocho catálogos en orden fijo (RF-2),
#: coherentes con las etiquetas de los catálogos del estado y de la bitácora.
ETIQUETAS_CATALOGO: dict[str, str] = {
    "zona": "Zona",
    "ubicacion": "Ubicación",
    "categoria_reactivo": "Categoría de reactivos",
    "categoria_biblioteca": "Categoría de material bibliográfico",
    "recipiente": "Recipiente",
    "nfpa_especifico": "Peligro específico",
    "unidad_cantidad": "Unidad de cantidad",
    "unidad_concentracion": "Unidad de concentración",
}
CLAVES_CATALOGOS = tuple(ETIQUETAS_CATALOGO)

# Variables CSS de la paleta de tema con reserva clara (RNF-4).
_VAR_SUPERFICIE = "var(--tema-superficie, #F8FAFC)"
_VAR_SUPERFICIE_ALTERNA = "var(--tema-superficie-alterna, #EDF1F6)"
_VAR_SUPERFICIE_HOVER = "var(--tema-superficie-hover, #E2E8F0)"
_VAR_TEXTO_PRINCIPAL = "var(--tema-texto-principal, #0F172A)"
_VAR_TEXTO_SECUNDARIO = "var(--tema-texto-secundario, #475569)"
_VAR_TEXTO_ATENUADO = "var(--tema-texto-atenuado, #586779)"
_VAR_BORDE = "var(--tema-borde, #7C8AA0)"
_VAR_BORDE_FUERTE = "var(--tema-borde-fuerte, #56657A)"
_VAR_ANILLO_FOCO = "var(--tema-anillo-foco, #1D4E89)"
_VAR_ACENTO = "var(--tema-acento, #1D4E89)"
_VAR_ACENTO_SUAVE = "var(--tema-acento-suave, #DDE4ED)"
_VAR_ACENTO_FUERTE = "var(--tema-acento-fuerte, #1C4A82)"
_VAR_ERROR_FONDO = "var(--tema-estado-error-fondo, #FEF2F2)"
_VAR_ERROR_BORDE = "var(--tema-estado-error-borde, #B91C1C)"
_VAR_ERROR_TEXTO = "var(--tema-estado-error-texto, #7F1D1D)"
_VAR_VACIO_FONDO = "var(--tema-estado-vacio-fondo, #EEF2F6)"
_VAR_VACIO_BORDE = "var(--tema-estado-vacio-borde, #64748B)"
_VAR_VACIO_TEXTO = "var(--tema-estado-vacio-texto, #0F172A)"

#: Reglas de foco, pestañas, botones secundarios y áreas táctiles de 44×44 px (RNF-3, RNF-4).
ESTILOS_CATALOGO = """
.catalogo-pestanas {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: flex-start;
  gap: var(--tema-espaciado-8, 8px);
  width: 100%;
  max-width: 100%;
  min-width: 0;
  padding: 0 0 var(--tema-espaciado-8, 8px);
  border-bottom: 1px solid var(--tema-borde, #7C8AA0);
  box-sizing: border-box;
}
.catalogo-pestanas .catalogo-pestana {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  min-height: var(--tema-altura-control-escritorio, 36px);
  max-width: 100%;
  min-width: 0;
  padding: var(--tema-espaciado-8, 8px) var(--tema-espaciado-12, 12px);
  border: 1px solid transparent;
  border-bottom: 3px solid transparent;
  border-radius: var(--tema-radio-control, 6px) var(--tema-radio-control, 6px) 0 0;
  background-color: transparent;
  color: var(--tema-texto-principal, #0F172A);
  font-family: inherit;
  font-size: var(--tema-texto-nivel-3, 14px);
  font-weight: var(--tema-peso-regular, 400);
  line-height: 1.25;
  text-align: left;
  white-space: normal;
  overflow-wrap: anywhere;
  box-sizing: border-box;
  cursor: pointer;
}
.catalogo-pestanas .catalogo-pestana:hover {
  background-color: var(--tema-superficie-hover, #E2E8F0);
}
.catalogo-pestanas .catalogo-pestana:focus-visible {
  outline: 2px solid var(--tema-anillo-foco, #1D4E89);
  outline-offset: 2px;
}
.catalogo-pestanas .catalogo-pestana[data-state="active"] {
  border-color: var(--tema-acento, #1D4E89);
  border-bottom-color: var(--tema-acento, #1D4E89);
  background-color: var(--tema-acento-suave, #DDE4ED);
  color: var(--tema-acento-fuerte, #1C4A82);
  font-weight: var(--tema-peso-medio, 500);
}
html.dark .catalogo-pestanas .catalogo-pestana[data-state="active"] {
  background-color: var(--tema-superficie-hover, #334155);
  color: var(--tema-texto-principal, #F8FAFC);
}
.catalogo-boton-renombrar:focus-visible,
.catalogo-reintentar:focus-visible {
  outline: 2px solid var(--tema-anillo-foco, #1D4E89);
  outline-offset: 2px;
}
.catalogo-boton-renombrar:hover,
.catalogo-reintentar:hover {
  background-color: var(--tema-superficie-hover, #E2E8F0);
}
.catalogo-boton-renombrar,
.catalogo-reintentar {
  min-height: var(--tema-altura-control-escritorio, 36px);
  min-width: 44px;
  box-sizing: border-box;
}
@media (max-width: 768px) {
  .catalogo-pestanas .catalogo-pestana,
  .catalogo-boton-renombrar,
  .catalogo-reintentar {
    min-height: var(--tema-altura-control-movil, 44px) !important;
  }
}
"""


def _elegir(condicion: Any, verdadero: Any, falso: Any) -> Any:
    """Elige entre dos valores o componentes, sea condición `Var` o booleana."""
    if isinstance(condicion, rx.Var):
        return rx.cond(condicion, verdadero, falso)
    return verdadero if bool(condicion) else falso


def _texto_valor(valor: Any) -> Any:
    """Convierte un valor o `Var` a texto para props de pestaña."""
    if isinstance(valor, rx.Var):
        return valor.to(str)
    return str(valor)


def texto_conteo_registros(total: Any) -> Any:
    """Texto en español del conteo de registros con singular y plural (RF-2)."""
    if isinstance(total, rx.Var):
        return rx.cond(total == 1, "1 registro", total.to(str) + " registros")
    if isinstance(total, bool) or total is None:
        numero = 0
    else:
        try:
            numero = int(total)
        except (TypeError, ValueError):
            numero = 0
    if numero < 0:
        numero = 0
    if numero == 1:
        return "1 registro"
    return f"{numero} registros"


def nombre_catalogo(catalogo: Any) -> Any:
    """Nombre legible y único del catálogo para títulos y nombres accesibles (RF-2)."""
    if isinstance(catalogo, rx.Var):
        clave = catalogo["clave"]
        etiqueta = catalogo["etiqueta"]
        return rx.cond(
            clave == "categoria_reactivo",
            ETIQUETAS_CATALOGO["categoria_reactivo"],
            rx.cond(
                clave == "categoria_biblioteca",
                ETIQUETAS_CATALOGO["categoria_biblioteca"],
                etiqueta,
            ),
        )
    if isinstance(catalogo, Mapping):
        clave = str(catalogo.get("clave") or "")
        etiqueta = str(catalogo.get("etiqueta") or "")
        return ETIQUETAS_CATALOGO.get(clave) or etiqueta
    clave = str(catalogo or "")
    return ETIQUETAS_CATALOGO.get(clave, clave)


def etiqueta_renombrar_boton(valor: Any, catalogo: Any) -> Any:
    """Nombre accesible único de «Renombrar»: nombra valor y catálogo (RF-7)."""
    if isinstance(valor, rx.Var) or isinstance(catalogo, rx.Var):
        texto_valor = valor.to(str) if isinstance(valor, rx.Var) else str(valor)
        texto_catalogo = (
            catalogo.to(str) if isinstance(catalogo, rx.Var) else str(catalogo)
        )
        return "Renombrar " + texto_valor + " en " + texto_catalogo
    return f"Renombrar {valor} en {catalogo}"


def _estado_vacio_catalogo() -> rx.Component:
    return rx.el.p(
        MENSAJE_VACIO_CATALOGO,
        class_name="catalogo-vacio",
        style={
            "margin": "0",
            "padding": "var(--tema-espaciado-8, 8px) var(--tema-espaciado-12, 12px)",
            "border": f"1px solid {_VAR_VACIO_BORDE}",
            "border_radius": "var(--tema-radio-control, 6px)",
            "background_color": _VAR_VACIO_FONDO,
            "color": _VAR_VACIO_TEXTO,
            "font_size": "var(--tema-texto-nivel-3, 14px)",
            "font_weight": "var(--tema-peso-regular, 400)",
            "line_height": "1.35",
            "min_width": "0",
            "overflow_wrap": "anywhere",
        },
    )


def _boton_renombrar(
    catalogo: Any, valor: Any, on_renombrar: Any
) -> rx.Component:
    evento = (
        on_renombrar(catalogo["clave"], valor["representativa"])
        if on_renombrar is not None
        else None
    )
    return rx.el.button(
        TEXTO_RENOMBRAR,
        type="button",
        class_name="catalogo-boton-renombrar",
        on_click=evento,
        custom_attrs={"aria-label": etiqueta_renombrar_boton(valor["representativa"], nombre_catalogo(catalogo))},
        style={
            "min_height": "var(--tema-altura-control-escritorio, 36px)",
            "min_width": "44px",
            "padding": "0 var(--tema-espaciado-12, 12px)",
            "border": f"1px solid {_VAR_BORDE}",
            "border_radius": "var(--tema-radio-control, 6px)",
            "background_color": "transparent",
            "color": _VAR_TEXTO_PRINCIPAL,
            "font_family": "inherit",
            "font_size": "var(--tema-texto-nivel-4, 12px)",
            "font_weight": "var(--tema-peso-medio, 500)",
            "line_height": "1.2",
            "cursor": "pointer",
            "box_sizing": "border-box",
            "flex": "0 0 auto",
        },
    )


def _fila_valor(catalogo: Any, valor: Any, on_renombrar: Any) -> rx.Component:
    return rx.el.div(
        rx.el.span(
            valor["representativa"],
            class_name="catalogo-valor",
            style={
                "flex": "1 1 0",
                "min_width": "0",
                "color": _VAR_TEXTO_PRINCIPAL,
                "font_size": "var(--tema-texto-nivel-3, 14px)",
                "font_weight": "var(--tema-peso-regular, 400)",
                "line_height": "1.35",
                "overflow_wrap": "anywhere",
            },
        ),
        rx.el.span(
            texto_conteo_registros(valor["total"]),
            class_name="catalogo-conteo",
            style={
                "flex": "0 0 auto",
                "color": _VAR_TEXTO_SECUNDARIO,
                "font_size": "var(--tema-texto-nivel-4, 12px)",
                "font_weight": "var(--tema-peso-regular, 400)",
                "font_variant_numeric": "tabular-nums",
                "line_height": "1.35",
                "white_space": "nowrap",
            },
        ),
        _boton_renombrar(catalogo, valor, on_renombrar),
        class_name="catalogo-fila",
        style={
            "display": "flex",
            "flex_wrap": "nowrap",
            "align_items": "center",
            "justify_content": "space-between",
            "gap": "var(--tema-espaciado-8, 8px)",
            "width": "100%",
            "min_width": "0",
            "padding": "var(--tema-espaciado-8, 8px) 0",
            "border_bottom": f"1px solid {_VAR_BORDE}",
        },
    )


def _lista_valores(catalogo: Any, on_renombrar: Any) -> rx.Component:
    valores = catalogo["valores"]
    estilo_lista = {
        "display": "flex",
        "flex_direction": "column",
        "width": "100%",
        "min_width": "0",
    }
    if isinstance(valores, rx.Var):
        valores_tipados = valores.to(list[dict[str, Any]])
        return rx.cond(
            valores_tipados.length() > 0,
            rx.el.div(
                rx.foreach(
                    valores_tipados,
                    lambda valor: _fila_valor(catalogo, valor, on_renombrar),
                ),
                style=estilo_lista,
            ),
            _estado_vacio_catalogo(),
        )
    if valores:
        return rx.el.div(
            *[_fila_valor(catalogo, valor, on_renombrar) for valor in valores],
            style=estilo_lista,
        )
    return _estado_vacio_catalogo()


def _panel_catalogo(catalogo: Any, on_renombrar: Any) -> rx.Component:
    nombre = nombre_catalogo(catalogo)
    return rx.el.div(
        rx.el.h2(
            nombre,
            class_name="catalogo-titulo",
            style={
                "margin": "0",
                "padding_bottom": "var(--tema-espaciado-8, 8px)",
                "border_bottom": f"1px solid {_VAR_BORDE}",
                "color": _VAR_TEXTO_PRINCIPAL,
                "font_size": "var(--tema-texto-nivel-3, 14px)",
                "font_weight": "var(--tema-peso-medio, 500)",
                "line_height": "1.3",
                "min_width": "0",
                "overflow_wrap": "anywhere",
            },
        ),
        _lista_valores(catalogo, on_renombrar),
        class_name="catalogo-panel-contenido",
        style={
            "display": "flex",
            "flex_direction": "column",
            "gap": "var(--tema-espaciado-8, 8px)",
            "width": "100%",
            "max_width": "100%",
            "min_width": "0",
        },
    )


def _estilo_panel_catalogo() -> dict[str, Any]:
    return {
        "width": "100%",
        "max_width": "100%",
        "min_width": "0",
        "padding": "var(--tema-espaciado-12, 12px)",
        "border": f"1px solid {_VAR_BORDE}",
        "border_radius": "var(--tema-radio-control, 6px)",
        "background_color": _VAR_SUPERFICIE,
        "box_sizing": "border-box",
    }


def _estilo_lista_pestanas() -> dict[str, Any]:
    return {
        "display": "flex",
        "flex_wrap": "wrap",
        "align_items": "center",
        "justify_content": "flex-start",
        "gap": "var(--tema-espaciado-8, 8px)",
        "width": "100%",
        "max_width": "100%",
        "min_width": "0",
        "padding": "0 0 var(--tema-espaciado-8, 8px)",
        "border_bottom": f"1px solid {_VAR_BORDE}",
        "box_sizing": "border-box",
    }


def _pestana_trigger(catalogo: Any) -> rx.Component:
    return rx.tabs.trigger(
        nombre_catalogo(catalogo),
        value=_texto_valor(catalogo["clave"]),
        class_name="catalogo-pestana",
    )


def _pestana_panel(catalogo: Any, on_renombrar: Any) -> rx.Component:
    return rx.tabs.content(
        _panel_catalogo(catalogo, on_renombrar),
        value=_texto_valor(catalogo["clave"]),
        class_name="catalogo-panel",
        style=_estilo_panel_catalogo(),
    )


def _pestanas_catalogos(catalogos: Any, on_renombrar: Any) -> rx.Component:
    """Pestañas Radix de los ocho catálogos con «Zona» activa por defecto (RF-2)."""
    estilo_raiz = {
        "display": "flex",
        "flex_direction": "column",
        "gap": "var(--tema-espaciado-12, 12px)",
        "width": "100%",
        "max_width": "100%",
        "min_width": "0",
    }
    if isinstance(catalogos, rx.Var):
        return rx.tabs.root(
            rx.tabs.list(
                rx.foreach(catalogos, _pestana_trigger),
                class_name="catalogo-pestanas",
                custom_attrs={"aria-label": ETIQUETA_SECCION_CATALOGOS},
                style=_estilo_lista_pestanas(),
            ),
            rx.foreach(
                catalogos,
                lambda catalogo: _pestana_panel(catalogo, on_renombrar),
            ),
            default_value="zona",
            class_name="catalogo-pestanas-raiz",
            style=estilo_raiz,
        )
    elementos = list(catalogos)
    return rx.tabs.root(
        rx.tabs.list(
            *[_pestana_trigger(catalogo) for catalogo in elementos],
            class_name="catalogo-pestanas",
            custom_attrs={"aria-label": ETIQUETA_SECCION_CATALOGOS},
            style=_estilo_lista_pestanas(),
        ),
        *[_pestana_panel(catalogo, on_renombrar) for catalogo in elementos],
        default_value="zona",
        class_name="catalogo-pestanas-raiz",
        style=estilo_raiz,
    )


def _estado_error(error: Any, on_reintentar: Any) -> rx.Component:
    boton = (
        [
            rx.el.button(
                TEXTO_REINTENTAR,
                type="button",
                class_name="catalogo-reintentar",
                on_click=on_reintentar,
                custom_attrs={"aria-label": ETIQUETA_REINTENTAR_CATALOGOS},
                style={
                    "min_height": "var(--tema-altura-control-escritorio, 36px)",
                    "min_width": "44px",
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
    )
    return rx.el.div(
        rx.el.p(
            error,
            role="alert",
            style={
                "margin": "0",
                "color": _VAR_ERROR_TEXTO,
                "font_size": "var(--tema-texto-nivel-3, 14px)",
                "font_weight": "var(--tema-peso-medio, 500)",
                "line_height": "1.4",
                "min_width": "0",
                "overflow_wrap": "anywhere",
            },
        ),
        *boton,
        class_name="catalogo-error",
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
            "box_sizing": "border-box",
        },
    )


def seccion_catalogos(
    catalogos: Any,
    *,
    cargado: Any = True,
    error: Any = None,
    on_reintentar: Any = None,
    on_renombrar: Any = None,
    mensaje_error: str = MENSAJE_ERROR_CATALOGOS,
    etiqueta_seccion: str = ETIQUETA_SECCION_CATALOGOS,
) -> rx.Component:
    """Muestra los ocho catálogos en pestañas con sus valores, conteo y «Renombrar».

    Args:
        catalogos: Lista o `Var` con `{clave, etiqueta, valores}` por catálogo
            en el orden fijo de la spec; cada valor incluye `clave`,
            `representativa` y `total`.
        cargado: Indica si la lectura terminó; en falso muestra el esqueleto.
        error: Mensaje en español de error de lectura o `None`.
        on_reintentar: Handler del botón «Reintentar» ante error.
        on_renombrar: Handler que recibe la clave del catálogo y el valor
            representativo para abrir el diálogo de renombrado.
        mensaje_error: Mensaje en español por defecto si falta el texto de error.
        etiqueta_seccion: Nombre accesible de la sección.
    """
    if isinstance(catalogos, rx.Var) or catalogos:
        contenido_catalogo = _pestanas_catalogos(catalogos, on_renombrar)
    else:
        contenido_catalogo = rx.fragment()

    contenido = _elegir(
        error,
        _estado_error(
            error if error is not None else mensaje_error,
            on_reintentar,
        ),
        _elegir(cargado, contenido_catalogo, esqueleto_catalogos()),
    )

    return rx.el.div(
        rx.el.style(ESTILOS_CATALOGO),
        contenido,
        class_name="catalogo-seccion",
        custom_attrs={"aria-label": etiqueta_seccion},
        style={
            "display": "flex",
            "flex_direction": "column",
            "width": "100%",
            "max_width": "100%",
            "min_width": "0",
            "overflow_wrap": "anywhere",
        },
    )
