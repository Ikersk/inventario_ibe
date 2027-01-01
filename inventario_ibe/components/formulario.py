"""Formularios modales de creación y edición de Reactivo y Biblioteca (RF-9 a RF-13, RF-23).

Usan `extensible_select` para los catálogos abiertos (incluidas las unidades de
cantidad y de concentración), desplegables fijos para estado físico y niveles
NFPA 704, y muestran los errores por campo en español con `role="alert"`. Los
estilos usan las variables CSS de la paleta de tema con reserva clara y son
usables en 375 px y con teclado (RNF-3, RNF-4).
"""

from __future__ import annotations

from typing import Any

import reflex as rx

from inventario_ibe.components.extensible_select import extensible_select
from inventario_ibe.estado import EstadoConsulta, VALOR_SIN_DATO_FORMULARIO
from inventario_ibe.gestion.validacion import ESTADOS_FISICOS

#: Textos visibles en español (RNF-5).
TEXTO_AGREGAR_NUEVO = "+ Agregar nuevo…"
TEXTO_GUARDAR = "Guardar"
TEXTO_CANCELAR = "Cancelar"
TEXTO_CERRAR = "Cerrar"
OPCIONES_NFPA = ("0", "1", "2", "3", "4")

# Variables CSS de la paleta de tema con reserva clara (RNF-4).
_VAR_SUPERFICIE = "var(--tema-superficie, #F8FAFC)"
_VAR_TEXTO_PRINCIPAL = "var(--tema-texto-principal, #0F172A)"
_VAR_TEXTO_SECUNDARIO = "var(--tema-texto-secundario, #475569)"
_VAR_BORDE = "var(--tema-borde, #7C8AA0)"
_VAR_BORDE_FUERTE = "var(--tema-borde-fuerte, #56657A)"
_VAR_ACENTO = "var(--tema-acento, #1D4E89)"
_VAR_TEXTO_SOBRE_ACENTO = "var(--tema-texto-sobre-acento, #F8FAFC)"
_VAR_ANILLO_FOCO = "var(--tema-anillo-foco, #1D4E89)"
_VAR_ERROR_TEXTO = "var(--tema-estado-error-texto, #7F1D1D)"
_VAR_ERROR_FONDO = "var(--tema-estado-error-fondo, #FEF2F2)"
_VAR_ERROR_BORDE = "var(--tema-estado-error-borde, #B91C1C)"
_VAR_PORTAL_FONDO = "var(--tema-portal-fondo, #F8FAFC)"

ESTILOS_FORMULARIO = """
.rt-BaseDialogOverlay.rt-DialogOverlay::before {
  background-color: var(--tema-overlay, rgba(15, 23, 42, 0.45));
}
.formulario-cerrar:focus-visible,
.formulario-boton:focus-visible,
.formulario-campo:focus-visible,
.formulario-select-trigger:focus-visible {
  outline: 2px solid var(--tema-anillo-foco, #1D4E89);
  outline-offset: 2px;
}
.formulario-campo::placeholder,
.formulario-campo input::placeholder,
.formulario-campo textarea::placeholder,
.formulario-campo .rt-TextFieldInput::placeholder {
  color: var(--tema-texto-atenuado, #56657A);
  opacity: 1;
}
.formulario-select-content {
  background-color: var(--tema-portal-fondo, #F8FAFC) !important;
  color: var(--tema-texto-principal, #0F172A) !important;
  border: 1px solid var(--tema-borde-fuerte, #56657A);
  box-shadow: 0 10px 24px color-mix(in srgb, var(--tema-texto-principal, #0F172A) 16%, transparent);
}
.formulario-select-content .rt-SelectItem {
  color: var(--tema-texto-principal, #0F172A) !important;
}
.formulario-select-content .rt-SelectItem[data-highlighted] {
  background-color: var(--tema-acento-suave, #DDE4ED) !important;
  color: var(--tema-acento-fuerte, #1C4A82) !important;
}
"""


def _elegir(condicion: Any, verdadero: Any, falso: Any) -> Any:
    if isinstance(condicion, rx.Var):
        return rx.cond(condicion, verdadero, falso)
    return verdadero if bool(condicion) else falso


def _valor_dict_campo(campo: str) -> Any:
    return EstadoConsulta.formulario_campos[campo]


def _error_campo(campo: str) -> rx.Component:
    """Mensaje de error por campo en español anunciado con `role="alert"`."""
    contenido = rx.el.p(
        EstadoConsulta.formulario_errores[campo],
        role="alert",
        style={
            "margin": "0",
            "color": _VAR_ERROR_TEXTO,
            "font_size": "var(--tema-texto-nivel-4, 12px)",
            "line_height": "1.25",
            "min_width": "0",
            "overflow_wrap": "anywhere",
        },
    )
    return _elegir(
        EstadoConsulta.formulario_errores.contains(campo),
        contenido,
        rx.fragment(),
    )


def _error_general() -> rx.Component:
    return rx.el.div(
        _elegir(
            EstadoConsulta.responsable_error,
            rx.el.p(
                EstadoConsulta.responsable_error,
                role="alert",
                style={
                    "margin": "0",
                    "color": _VAR_ERROR_TEXTO,
                    "font_size": "var(--tema-texto-nivel-3, 14px)",
                    "font_weight": "var(--tema-peso-medio, 500)",
                },
            ),
            rx.fragment(),
        ),
        _elegir(
            EstadoConsulta.formulario_errores.contains("general"),
            rx.el.p(
                EstadoConsulta.formulario_errores["general"],
                role="alert",
                style={
                    "margin": "0",
                    "color": _VAR_ERROR_TEXTO,
                    "font_size": "var(--tema-texto-nivel-3, 14px)",
                    "font_weight": "var(--tema-peso-medio, 500)",
                },
            ),
            rx.fragment(),
        ),
        style={
            "display": "flex",
            "flex_direction": "column",
            "gap": "var(--tema-espaciado-8, 8px)",
            "width": "100%",
            "min_width": "0",
        },
    )


def _input_texto(
    campo: str,
    etiqueta: str,
    *,
    placeholder: str = "",
    obligatorio: bool = False,
    id_campo: str | None = None,
) -> rx.Component:
    id_efectivo = id_campo or f"formulario-{campo}"
    return rx.el.div(
        rx.el.label(
            etiqueta + (" *" if obligatorio else ""),
            html_for=id_efectivo,
            style={
                "color": _VAR_TEXTO_SECUNDARIO,
                "font_size": "var(--tema-texto-nivel-4, 12px)",
                "font_weight": "var(--tema-peso-medio, 500)",
                "min_width": "0",
                "overflow_wrap": "anywhere",
            },
        ),
        rx.input(
            id=id_efectivo,
            value=_valor_dict_campo(campo),
            on_change=EstadoConsulta.cambiar_campo_formulario(campo),
            placeholder=placeholder,
            auto_complete="off",
            class_name="formulario-campo",
            custom_attrs={"aria-label": etiqueta},
            style={
                "width": "100%",
                "max_width": "100%",
                "min_width": "0",
                "min_height": "var(--tema-altura-control-escritorio, 36px)",
                "border": f"1px solid {_VAR_BORDE_FUERTE}",
                "border_radius": "var(--tema-radio-control, 6px)",
                "padding": "0 var(--tema-espaciado-8, 8px)",
                "box_sizing": "border-box",
                "font_size": "var(--tema-texto-nivel-3, 14px)",
                "color": _VAR_TEXTO_PRINCIPAL,
                "background_color": _VAR_SUPERFICIE,
            },
        ),
        _error_campo(campo),
        style={
            "display": "flex",
            "flex_direction": "column",
            "gap": "var(--tema-espaciado-8, 8px)",
            "min_width": "0",
            "width": "100%",
            "overflow_wrap": "anywhere",
        },
    )


def _area_texto(campo: str, etiqueta: str) -> rx.Component:
    id_campo = f"formulario-{campo}"
    return rx.el.div(
        rx.el.label(
            etiqueta,
            html_for=id_campo,
            style={
                "color": _VAR_TEXTO_SECUNDARIO,
                "font_size": "var(--tema-texto-nivel-4, 12px)",
                "font_weight": "var(--tema-peso-medio, 500)",
                "min_width": "0",
            },
        ),
        rx.text_area(
            id=id_campo,
            value=_valor_dict_campo(campo),
            on_change=EstadoConsulta.cambiar_campo_formulario(campo),
            rows="3",
            class_name="formulario-campo",
            custom_attrs={"aria-label": etiqueta},
            style={
                "width": "100%",
                "max_width": "100%",
                "min_width": "0",
                "min_height": "5rem",
                "border": f"1px solid {_VAR_BORDE_FUERTE}",
                "border_radius": "var(--tema-radio-control, 6px)",
                "padding": "var(--tema-espaciado-8, 8px) var(--tema-espaciado-8, 8px)",
                "box_sizing": "border-box",
                "font_size": "var(--tema-texto-nivel-3, 14px)",
                "color": _VAR_TEXTO_PRINCIPAL,
                "background_color": _VAR_SUPERFICIE,
            },
        ),
        _error_campo(campo),
        style={
            "display": "flex",
            "flex_direction": "column",
            "gap": "var(--tema-espaciado-8, 8px)",
            "min_width": "0",
            "width": "100%",
            "grid_column": "1 / -1",
        },
    )


def _opcion_fija(opcion: Any) -> rx.Component:
    return rx.select.item(opcion, value=opcion)


def _select_fijo(
    campo: str,
    etiqueta: str,
    opciones: tuple[str, ...],
    *,
    placeholder: str = "Selecciona una opción",
) -> rx.Component:
    id_campo = f"formulario-{campo}"
    valor = EstadoConsulta.formulario_campos[campo]
    valor_select = _elegir(
        valor == "",
        VALOR_SIN_DATO_FORMULARIO,
        valor,
    )
    return rx.el.div(
        rx.el.label(
            etiqueta,
            html_for=id_campo,
            style={
                "color": _VAR_TEXTO_SECUNDARIO,
                "font_size": "var(--tema-texto-nivel-4, 12px)",
                "font_weight": "var(--tema-peso-medio, 500)",
                "min_width": "0",
                "overflow_wrap": "anywhere",
            },
        ),
        rx.select.root(
            rx.select.trigger(
                id=id_campo,
                placeholder=placeholder,
                class_name="formulario-select-trigger",
                custom_attrs={"aria-label": etiqueta},
                style={
                    "width": "100%",
                    "max_width": "100%",
                    "min_width": "0",
                    "min_height": "var(--tema-altura-control-escritorio, 36px)",
                    "border": f"1px solid {_VAR_BORDE_FUERTE}",
                    "border_radius": "var(--tema-radio-control, 6px)",
                    "padding": "0 var(--tema-espaciado-8, 8px)",
                    "box_sizing": "border-box",
                    "font_size": "var(--tema-texto-nivel-3, 14px)",
                    "color": _VAR_TEXTO_PRINCIPAL,
                    "background_color": _VAR_SUPERFICIE,
                },
            ),
            rx.select.content(
                rx.select.item(placeholder, value=VALOR_SIN_DATO_FORMULARIO),
                *(
                    [rx.foreach(opciones, _opcion_fija)]
                    if isinstance(opciones, rx.Var)
                    else [_opcion_fija(opcion) for opcion in opciones]
                ),
                position="popper",
                class_name="formulario-select-content",
            ),
            value=valor_select,
            on_change=EstadoConsulta.cambiar_campo_formulario(campo),
            style={
                "width": "100%",
                "max_width": "100%",
                "min_width": "0",
            },
        ),
        _error_campo(campo),
        style={
            "display": "flex",
            "flex_direction": "column",
            "gap": "var(--tema-espaciado-8, 8px)",
            "min_width": "0",
            "width": "100%",
            "overflow_wrap": "anywhere",
        },
    )


def _campo_extensible(
    campo: str,
    etiqueta: str,
    opciones: Any,
    *,
    placeholder: str = "Selecciona una opción",
    id_prefijo: str,
) -> rx.Component:
    entrada = _elegir(
        EstadoConsulta.formulario_catalogo_entradas.contains(campo),
        EstadoConsulta.formulario_catalogo_entradas[campo],
        "",
    )
    error = _elegir(
        EstadoConsulta.formulario_catalogo_errores.contains(campo),
        EstadoConsulta.formulario_catalogo_errores[campo],
        "",
    )
    return rx.el.div(
        extensible_select(
            opciones=opciones,
            valor=EstadoConsulta.formulario_campos[campo],
            etiqueta=etiqueta,
            on_cambio=EstadoConsulta.cambiar_campo_formulario(campo),
            on_agregar=EstadoConsulta.agregar_valor_catalogo(campo),
            placeholder=placeholder,
            entrada=entrada,
            on_cambiar_entrada=EstadoConsulta.cambiar_entrada_catalogo(campo),
            error=error,
            texto_agregar_nuevo=TEXTO_AGREGAR_NUEVO,
            id_prefijo=id_prefijo,
        ),
        _error_campo(campo),
        style={
            "min_width": "0",
            "width": "100%",
            "overflow_wrap": "anywhere",
        },
    )


def _botones_formulario(on_cancelar: Any) -> rx.Component:
    return rx.el.div(
        rx.el.button(
            TEXTO_CANCELAR,
            type="button",
            class_name="formulario-boton",
            on_click=on_cancelar,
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
        ),
        rx.el.button(
            TEXTO_GUARDAR,
            type="button",
            class_name="formulario-boton",
            on_click=EstadoConsulta.guardar_formulario,
            style={
                "min_height": "var(--tema-altura-control-escritorio, 36px)",
                "min_width": "2.75rem",
                "padding": "var(--tema-espaciado-8, 8px) var(--tema-espaciado-16, 16px)",
                "border": f"1px solid {_VAR_ACENTO}",
                "border_radius": "var(--tema-radio-control, 6px)",
                "background_color": _VAR_ACENTO,
                "color": _VAR_TEXTO_SOBRE_ACENTO,
                "font_family": "inherit",
                "font_size": "var(--tema-texto-nivel-3, 14px)",
                "font_weight": "var(--tema-peso-medio, 500)",
                "cursor": "pointer",
            },
        ),
        style={
            "display": "flex",
            "justify_content": "flex-end",
            "gap": "var(--tema-espaciado-8, 8px)",
            "flex_wrap": "wrap",
            "width": "100%",
            "min_width": "0",
            "margin_top": "var(--tema-espaciado-8, 8px)",
        },
    )


def _campos_reactivo() -> rx.Component:
    """Campos del formulario de reactivo o muestra (RF-10, RF-23)."""
    return rx.el.div(
        _input_texto(
            "nombre",
            "Nombre",
            obligatorio=True,
            id_campo="formulario-campo-nombre",
        ),
        _campo_extensible(
            "zona",
            "Zona",
            EstadoConsulta.catalogo_zonas,
            id_prefijo="formulario-zona",
        ),
        _campo_extensible(
            "ubicacion",
            "Ubicación",
            EstadoConsulta.catalogo_ubicaciones,
            id_prefijo="formulario-ubicacion",
        ),
        _campo_extensible(
            "categoria",
            "Categoría",
            EstadoConsulta.catalogo_categorias_reactivo,
            id_prefijo="formulario-categoria",
        ),
        _campo_extensible(
            "recipiente",
            "Recipiente",
            EstadoConsulta.catalogo_recipientes,
            id_prefijo="formulario-recipiente",
        ),
        _input_texto("marca", "Marca"),
        _input_texto("formula", "Fórmula"),
        _input_texto("etiqueta", "Etiqueta"),
        _select_fijo("estado_fisico", "Estado físico", ESTADOS_FISICOS),
        _input_texto("cantidad", "Cantidad", placeholder="Ej.: 2,5 o 1e3"),
        _campo_extensible(
            "unidad",
            "Unidad",
            EstadoConsulta.catalogo_unidades_cantidad,
            placeholder="Sin unidad",
            id_prefijo="formulario-unidad",
        ),
        _input_texto(
            "concentracion_valor",
            "Concentración",
            placeholder="Ej.: 2,5 o 1e3",
        ),
        _campo_extensible(
            "concentracion_unidad",
            "Unidad de concentración",
            EstadoConsulta.catalogo_unidades_concentracion,
            placeholder="Sin unidad",
            id_prefijo="formulario-concentracion-unidad",
        ),
        _input_texto("nro_envases", "Número de envases"),
        _select_fijo("nfpa_salud", "NFPA salud", OPCIONES_NFPA),
        _select_fijo("nfpa_inflamabilidad", "NFPA inflamabilidad", OPCIONES_NFPA),
        _select_fijo("nfpa_reactividad", "NFPA reactividad", OPCIONES_NFPA),
        _campo_extensible(
            "nfpa_especifico",
            "Peligro específico",
            EstadoConsulta.catalogo_nfpa_especifico,
            placeholder="Selecciona una opción",
            id_prefijo="formulario-nfpa-especifico",
        ),
        _input_texto("stock_minimo", "Stock mínimo", placeholder="Ej.: 0,5 o 1e3"),
        _area_texto("observaciones", "Observaciones"),
        role="group",
        custom_attrs={"aria-label": "Campos del reactivo"},
        style={
            "display": "grid",
            "grid_template_columns": "repeat(auto-fit, minmax(min(100%, 14rem), 1fr))",
            "gap": "var(--tema-espaciado-12, 12px)",
            "width": "100%",
            "max_width": "100%",
            "min_width": "0",
            "margin": "var(--tema-espaciado-12, 12px) 0",
        },
    )


def _campos_biblioteca() -> rx.Component:
    """Campos del formulario de Biblioteca, sin campos de reactivo (RF-11)."""
    return rx.el.div(
        _input_texto(
            "titulo",
            "Título",
            obligatorio=True,
            id_campo="formulario-campo-titulo",
        ),
        _input_texto("autor", "Autor"),
        _campo_extensible(
            "categoria",
            "Categoría",
            EstadoConsulta.catalogo_categorias_biblioteca,
            id_prefijo="formulario-categoria-biblioteca",
        ),
        _input_texto("codigo", "Código"),
        role="group",
        custom_attrs={"aria-label": "Campos del material bibliográfico"},
        style={
            "display": "grid",
            "grid_template_columns": "repeat(auto-fit, minmax(min(100%, 14rem), 1fr))",
            "gap": "var(--tema-espaciado-12, 12px)",
            "width": "100%",
            "max_width": "100%",
            "min_width": "0",
            "margin": "var(--tema-espaciado-12, 12px) 0",
        },
    )


def cuerpo_formulario(
    origen: Any = None,
    *,
    on_cancelar: Any = None,
) -> rx.Component:
    """Cuerpo del formulario sin raíz modal para incrustar en ficha o diálogo (RF-7, RF-9).

    Args:
        origen: `"reactivos"` o `"biblioteca"`; si se omite se deriva del estado.
        on_cancelar: Handler del botón «Cancelar»; por defecto vuelve a la ficha
            o cierra el formulario según proceda.
    """
    if origen is None:
        origen = rx.cond(
            EstadoConsulta.formulario_origen == "biblioteca",
            "biblioteca",
            "reactivos",
        )
    if isinstance(origen, rx.Var):
        campos = rx.cond(origen == "biblioteca", _campos_biblioteca(), _campos_reactivo())
    elif origen == "biblioteca":
        campos = _campos_biblioteca()
    else:
        campos = _campos_reactivo()
    handler_cancelar = (
        on_cancelar if on_cancelar is not None else EstadoConsulta.cancelar_accion
    )
    return rx.el.div(
        _error_general(),
        campos,
        _botones_formulario(handler_cancelar),
        style={
            "display": "flex",
            "flex_direction": "column",
            "gap": "var(--tema-espaciado-8, 8px)",
            "width": "100%",
            "max_width": "100%",
            "min_width": "0",
        },
    )


def _titulo_creacion(origen: Any) -> Any:
    if isinstance(origen, rx.Var):
        return rx.cond(
            origen == "biblioteca",
            "Nuevo material bibliográfico",
            "Nuevo reactivo",
        )
    if origen == "biblioteca":
        return "Nuevo material bibliográfico"
    return "Nuevo reactivo"


def dialogo_formulario(origen: Any = None) -> rx.Component:
    """Diálogo propio de creación («Nuevo» con icono) que envuelve `cuerpo_formulario` (RF-2, RF-9)."""
    if origen is None:
        origen = rx.cond(
            EstadoConsulta.formulario_origen == "biblioteca",
            "biblioteca",
            "reactivos",
        )
    titulo = _titulo_creacion(origen)
    return rx.dialog.root(
        rx.dialog.content(
            rx.el.style(ESTILOS_FORMULARIO),
            rx.el.div(
                rx.dialog.title(
                    titulo,
                    style={
                        "margin": "0",
                        "color": _VAR_TEXTO_PRINCIPAL,
                        "font_size": "var(--tema-texto-nivel-1, 22px)",
                        "font_weight": "var(--tema-peso-semi, 600)",
                        "letter_spacing": "-0.02em",
                        "line_height": "1.3",
                        "min_width": "0",
                        "overflow_wrap": "anywhere",
                    },
                ),
                rx.dialog.close(
                    rx.el.button(
                        TEXTO_CERRAR,
                        type="button",
                        class_name="formulario-cerrar",
                        custom_attrs={"aria-label": "Cerrar formulario"},
                        style={
                            "min_height": "var(--tema-altura-control-escritorio, 36px)",
                            "min_width": "2.75rem",
                            "flex_shrink": 0,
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
                ),
                style={
                    "display": "flex",
                    "align_items": "flex-start",
                    "justify_content": "space-between",
                    "gap": "var(--tema-espaciado-12, 12px)",
                    "width": "100%",
                    "min_width": "0",
                },
            ),
            cuerpo_formulario(
                origen,
                on_cancelar=EstadoConsulta.cerrar_formulario,
            ),
            class_name="formulario-dialogo",
            custom_attrs={
                "role": "dialog",
                "aria-modal": "true",
                "aria-label": titulo,
            },
            style={
                "width": "min(94vw, 44rem)",
                "max_width": "94vw",
                "min_width": "0",
                "max_height": "88vh",
                "overflow_y": "auto",
                "overflow_x": "hidden",
                "overflow_wrap": "anywhere",
                "box_sizing": "border-box",
                "padding": "var(--tema-espaciado-16, 16px)",
                "border": f"1px solid {_VAR_BORDE}",
                "border_radius": "var(--tema-radio-control, 6px)",
                "background_color": _VAR_SUPERFICIE,
                "color": _VAR_TEXTO_PRINCIPAL,
            },
        ),
        open=EstadoConsulta.formulario_abierto,
        on_open_change=EstadoConsulta.cerrar_formulario,
    )


def formulario_reactivo() -> rx.Component:
    """Compatibilidad: diálogo propio de creación de reactivo."""
    return dialogo_formulario("reactivos")


def formulario_biblioteca() -> rx.Component:
    """Compatibilidad: diálogo propio de creación de Biblioteca."""
    return dialogo_formulario("biblioteca")
