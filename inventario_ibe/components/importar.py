"""Diálogo de importación de lotes `.xlsx` (RF-32, RF-33, RF-34, RF-35, RF-36).

Flujo de aplicación: subir un archivo `.xlsx` al servidor (solo lectura), mostrar
el resumen previo con filas leídas, válidas, avisos y duplicados, y exigir una
confirmación explícita antes de insertar el lote en una transacción atómica.
Cancelar no escribe nada. Usa tokens de la paleta de tema, nombres accesibles en
español, foco visible y áreas táctiles de 44×44 px (RNF-3, RNF-4, RNF-5).
"""

from __future__ import annotations

from typing import Any

import reflex as rx

from inventario_ibe.estado import EstadoConsulta, ID_UPLOAD_IMPORTACION

TEXTO_TITULO = "Importar .xlsx"
TEXTO_SELECCION = "Arrastra un archivo .xlsx aquí o haz clic para seleccionarlo."
TEXTO_SELECCION_AYUDA = (
    "El archivo se lee en modo solo lectura; nunca se modifica ni se reemplaza "
    "el inventario existente."
)
TEXTO_SIN_ARCHIVO = "Ningún archivo seleccionado."
TEXTO_ARCHIVO_SELECCIONADO = "Archivo seleccionado:"
TEXTO_CANCELAR = "Cancelar"
TEXTO_VALIDAR = "Validar archivo"
TEXTO_CONFIRMAR = "Confirmar importación"
TEXTO_ELEGIR_OTRO = "Elegir otro archivo"
TEXTO_CERRAR = "Cerrar"
TEXTO_EFECTO = (
    "Se añadirán los registros válidos al inventario sin modificar ni eliminar "
    "los registros existentes. Si hay duplicados, se conservan al confirmar."
)

_VAR_SUPERFICIE = "var(--tema-superficie, #F8FAFC)"
_VAR_SUPERFICIE_ALTERNA = "var(--tema-superficie-alterna, #EEF2F6)"
_VAR_TEXTO_PRINCIPAL = "var(--tema-texto-principal, #0F172A)"
_VAR_TEXTO_SECUNDARIO = "var(--tema-texto-secundario, #475569)"
_VAR_BORDE = "var(--tema-borde, #7C8AA0)"
_VAR_BORDE_FUERTE = "var(--tema-borde-fuerte, #56657A)"
_VAR_ACENTO = "var(--tema-acento, #1D4E89)"
_VAR_TEXTO_SOBRE_ACENTO = "var(--tema-texto-sobre-acento, #F8FAFC)"
_VAR_ERROR_TEXTO = "var(--tema-estado-error-texto, #7F1D1D)"
_VAR_ERROR_FONDO = "var(--tema-estado-error-fondo, #FEF2F2)"
_VAR_ERROR_BORDE = "var(--tema-estado-error-borde, #B91C1C)"
_VAR_ALERTA_FONDO = "var(--tema-alerta-ambar-fondo, #FEF3C7)"
_VAR_ALERTA_TEXTO = "var(--tema-alerta-ambar-texto, #78350F)"
_VAR_ALERTA_BORDE = "var(--tema-alerta-ambar-borde, #B45309)"

ESTILOS_IMPORTAR = """
.rt-BaseDialogOverlay.rt-DialogOverlay::before {
  background-color: var(--tema-overlay, rgba(15, 23, 42, 0.45));
}
.importar-boton:focus-visible,
.importar-cerrar:focus-visible {
  outline: 2px solid var(--tema-anillo-foco, #1D4E89);
  outline-offset: 2px;
}
.importar-zona:focus-within {
  outline: 2px solid var(--tema-anillo-foco, #1D4E89);
  outline-offset: 2px;
}
.importar-zona .rx-Upload,
.importar-zona input[type="file"] {
  max-width: 100%;
  min-width: 0;
}
"""


def _elegir(condicion: Any, verdadero: Any, falso: Any) -> Any:
    if isinstance(condicion, rx.Var):
        return rx.cond(condicion, verdadero, falso)
    return verdadero if bool(condicion) else falso


def _boton(
    texto: str,
    on_click: Any,
    *,
    primario: bool,
    etiqueta: str,
) -> rx.Component:
    fondo = _VAR_ACENTO if primario else _VAR_SUPERFICIE
    color = _VAR_TEXTO_SOBRE_ACENTO if primario else _VAR_TEXTO_PRINCIPAL
    borde = _VAR_ACENTO if primario else _VAR_BORDE_FUERTE
    return rx.el.button(
        texto,
        type="button",
        class_name="importar-boton",
        on_click=on_click,
        custom_attrs={"aria-label": etiqueta},
        style={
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


def _nombre_archivo_seleccionado(nombre: Any) -> rx.Component:
    return rx.el.li(
        nombre,
        style={
            "margin": "0",
            "color": _VAR_TEXTO_PRINCIPAL,
            "font_size": "var(--tema-texto-nivel-3, 14px)",
            "min_width": "0",
            "overflow_wrap": "anywhere",
        },
    )


def _elemento_lista(texto: Any) -> rx.Component:
    return rx.el.li(
        texto,
        style={
            "margin": "0",
            "color": _VAR_TEXTO_PRINCIPAL,
            "font_size": "var(--tema-texto-nivel-4, 12px)",
            "line_height": "1.35",
            "min_width": "0",
            "overflow_wrap": "anywhere",
        },
    )


def _lista_detalle(titulo: str, textos: Any) -> rx.Component:
    return _elegir(
        textos.length() > 0,
        rx.el.div(
            rx.el.p(
                titulo,
                style={
                    "margin": "0",
                    "color": _VAR_TEXTO_PRINCIPAL,
                    "font_size": "var(--tema-texto-nivel-4, 12px)",
                    "font_weight": "var(--tema-peso-medio, 500)",
                    "min_width": "0",
                },
            ),
            rx.el.ul(
                rx.foreach(textos, _elemento_lista),
                style={
                    "margin": "0",
                    "padding_left": "var(--tema-espaciado-16, 16px)",
                    "display": "flex",
                    "flex_direction": "column",
                    "gap": "var(--tema-espaciado-8, 8px)",
                    "min_width": "0",
                },
            ),
            style={
                "display": "flex",
                "flex_direction": "column",
                "gap": "var(--tema-espaciado-8, 8px)",
                "min_width": "0",
                "padding": "var(--tema-espaciado-8, 8px) var(--tema-espaciado-12, 12px)",
                "background_color": _VAR_ALERTA_FONDO,
                "border": f"1px solid {_VAR_ALERTA_BORDE}",
                "border_radius": "var(--tema-radio-control, 6px)",
            },
        ),
        rx.fragment(),
    )


def _contador(etiqueta: str, valor: Any) -> rx.Component:
    return rx.el.div(
        rx.el.dt(
            etiqueta,
            style={
                "margin": "0",
                "color": _VAR_TEXTO_SECUNDARIO,
                "font_size": "var(--tema-texto-nivel-4, 12px)",
                "font_weight": "var(--tema-peso-medio, 500)",
                "min_width": "0",
            },
        ),
        rx.el.dd(
            valor,
            style={
                "margin": "0",
                "color": _VAR_TEXTO_PRINCIPAL,
                "font_size": "var(--tema-texto-nivel-1, 22px)",
                "font_weight": "var(--tema-peso-semi, 600)",
                "min_width": "0",
            },
        ),
        style={
            "display": "flex",
            "flex_direction": "column",
            "gap": "var(--tema-espaciado-8, 8px)",
            "min_width": "0",
            "padding": "var(--tema-espaciado-8, 8px) var(--tema-espaciado-12, 12px)",
            "background_color": _VAR_SUPERFICIE_ALTERNA,
            "border": f"1px solid {_VAR_BORDE}",
            "border_radius": "var(--tema-radio-control, 6px)",
        },
    )


def _paso_seleccion() -> rx.Component:
    archivos = rx.selected_files(ID_UPLOAD_IMPORTACION)
    return rx.el.div(
        rx.upload(
            rx.el.div(
                rx.el.span(
                    TEXTO_SELECCION,
                    style={
                        "display": "block",
                        "color": _VAR_TEXTO_PRINCIPAL,
                        "font_size": "var(--tema-texto-nivel-3, 14px)",
                        "font_weight": "var(--tema-peso-medio, 500)",
                        "min_width": "0",
                        "overflow_wrap": "anywhere",
                    },
                ),
                rx.el.span(
                    TEXTO_SELECCION_AYUDA,
                    style={
                        "display": "block",
                        "margin_top": "var(--tema-espaciado-8, 8px)",
                        "color": _VAR_TEXTO_SECUNDARIO,
                        "font_size": "var(--tema-texto-nivel-4, 12px)",
                        "line_height": "1.35",
                        "min_width": "0",
                        "overflow_wrap": "anywhere",
                    },
                ),
                style={
                    "display": "flex",
                    "flex_direction": "column",
                    "gap": "var(--tema-espaciado-8, 8px)",
                    "min_width": "0",
                },
            ),
            id=ID_UPLOAD_IMPORTACION,
            multiple=False,
            max_files=1,
            class_name="importar-zona",
            border=f"1px dashed {_VAR_BORDE_FUERTE}",
            padding="var(--tema-espaciado-16, 16px)",
            text_align="center",
            custom_attrs={"aria-label": "Seleccionar archivo .xlsx para importar"},
            style={
                "width": "100%",
                "min_width": "0",
                "box_sizing": "border-box",
                "border_radius": "var(--tema-radio-control, 6px)",
                "background_color": _VAR_SUPERFICIE,
                "color": _VAR_TEXTO_PRINCIPAL,
                "cursor": "pointer",
                "overflow_wrap": "anywhere",
            },
        ),
        rx.el.div(
            rx.cond(
                archivos.length() == 0,
                rx.el.p(
                    TEXTO_SIN_ARCHIVO,
                    style={
                        "margin": "0",
                        "color": _VAR_TEXTO_SECUNDARIO,
                        "font_size": "var(--tema-texto-nivel-4, 12px)",
                        "min_width": "0",
                    },
                ),
                rx.el.div(
                    rx.el.p(
                        TEXTO_ARCHIVO_SELECCIONADO,
                        style={
                            "margin": "0",
                            "color": _VAR_TEXTO_PRINCIPAL,
                            "font_size": "var(--tema-texto-nivel-4, 12px)",
                            "font_weight": "var(--tema-peso-medio, 500)",
                            "min_width": "0",
                        },
                    ),
                    rx.el.ul(
                        rx.foreach(archivos, _nombre_archivo_seleccionado),
                        style={
                            "margin": "0",
                            "padding_left": "var(--tema-espaciado-16, 16px)",
                            "min_width": "0",
                        },
                    ),
                    style={
                        "display": "flex",
                        "flex_direction": "column",
                        "gap": "var(--tema-espaciado-8, 8px)",
                        "min_width": "0",
                    },
                ),
            ),
            style={
                "display": "flex",
                "flex_direction": "column",
                "gap": "var(--tema-espaciado-8, 8px)",
                "min_width": "0",
            },
        ),
        rx.el.div(
            _boton(
                TEXTO_CANCELAR,
                EstadoConsulta.cancelar_importacion,
                primario=False,
                etiqueta="Cancelar importación",
            ),
            _boton(
                TEXTO_VALIDAR,
                EstadoConsulta.procesar_importacion(
                    rx.upload_files(upload_id=ID_UPLOAD_IMPORTACION)
                ),
                primario=True,
                etiqueta="Validar archivo .xlsx",
            ),
            style={
                "display": "flex",
                "justify_content": "flex-end",
                "align_items": "center",
                "gap": "var(--tema-espaciado-8, 8px)",
                "flex_wrap": "wrap",
                "width": "100%",
                "min_width": "0",
            },
        ),
        style={
            "display": "flex",
            "flex_direction": "column",
            "gap": "var(--tema-espaciado-12, 12px)",
            "min_width": "0",
            "width": "100%",
        },
    )


def _paso_resumen() -> rx.Component:
    return rx.el.div(
        rx.el.p(
            "Archivo: " + EstadoConsulta.importacion_archivo,
            style={
                "margin": "0",
                "color": _VAR_TEXTO_PRINCIPAL,
                "font_size": "var(--tema-texto-nivel-3, 14px)",
                "font_weight": "var(--tema-peso-medio, 500)",
                "min_width": "0",
                "overflow_wrap": "anywhere",
            },
        ),
        rx.el.dl(
            _contador("Filas leídas", EstadoConsulta.importacion_leidas),
            _contador("Filas válidas", EstadoConsulta.importacion_validas),
            _contador("Avisos", EstadoConsulta.importacion_avisos),
            _contador("Duplicados", EstadoConsulta.importacion_duplicados),
            style={
                "display": "grid",
                "grid_template_columns": "repeat(auto-fit, minmax(min(100%, 7.5rem), 1fr))",
                "gap": "var(--tema-espaciado-8, 8px)",
                "margin": "0",
                "min_width": "0",
            },
        ),
        _lista_detalle("Avisos del archivo", EstadoConsulta.importacion_avisos_texto),
        _lista_detalle(
            "Duplicados detectados",
            EstadoConsulta.importacion_duplicados_texto,
        ),
        rx.el.p(
            TEXTO_EFECTO,
            role="status",
            style={
                "margin": "0",
                "padding": "var(--tema-espaciado-8, 8px) var(--tema-espaciado-12, 12px)",
                "color": _VAR_TEXTO_PRINCIPAL,
                "background_color": _VAR_SUPERFICIE_ALTERNA,
                "border": f"1px solid {_VAR_BORDE}",
                "border_radius": "var(--tema-radio-control, 6px)",
                "font_size": "var(--tema-texto-nivel-4, 12px)",
                "line_height": "1.35",
                "min_width": "0",
                "overflow_wrap": "anywhere",
            },
        ),
        rx.el.div(
            _boton(
                TEXTO_CANCELAR,
                EstadoConsulta.cancelar_importacion,
                primario=False,
                etiqueta="Cancelar importación",
            ),
            _boton(
                TEXTO_CONFIRMAR,
                EstadoConsulta.confirmar_importacion,
                primario=True,
                etiqueta="Confirmar importación del lote",
            ),
            style={
                "display": "flex",
                "justify_content": "flex-end",
                "align_items": "center",
                "gap": "var(--tema-espaciado-8, 8px)",
                "flex_wrap": "wrap",
                "width": "100%",
                "min_width": "0",
            },
        ),
        style={
            "display": "flex",
            "flex_direction": "column",
            "gap": "var(--tema-espaciado-12, 12px)",
            "min_width": "0",
            "width": "100%",
        },
    )


def _paso_error() -> rx.Component:
    return rx.el.div(
        rx.el.p(
            EstadoConsulta.importacion_error,
            role="alert",
            style={
                "margin": "0",
                "padding": "var(--tema-espaciado-8, 8px) var(--tema-espaciado-12, 12px)",
                "color": _VAR_ERROR_TEXTO,
                "background_color": _VAR_ERROR_FONDO,
                "border": f"1px solid {_VAR_ERROR_BORDE}",
                "border_radius": "var(--tema-radio-control, 6px)",
                "font_size": "var(--tema-texto-nivel-3, 14px)",
                "font_weight": "var(--tema-peso-medio, 500)",
                "line_height": "1.35",
                "min_width": "0",
                "overflow_wrap": "anywhere",
            },
        ),
        rx.el.div(
            _boton(
                TEXTO_CERRAR,
                EstadoConsulta.cancelar_importacion,
                primario=False,
                etiqueta="Cerrar importación",
            ),
            _boton(
                TEXTO_ELEGIR_OTRO,
                EstadoConsulta.abrir_importacion,
                primario=True,
                etiqueta="Elegir otro archivo .xlsx",
            ),
            style={
                "display": "flex",
                "justify_content": "flex-end",
                "align_items": "center",
                "gap": "var(--tema-espaciado-8, 8px)",
                "flex_wrap": "wrap",
                "width": "100%",
                "min_width": "0",
            },
        ),
        style={
            "display": "flex",
            "flex_direction": "column",
            "gap": "var(--tema-espaciado-12, 12px)",
            "min_width": "0",
            "width": "100%",
        },
    )


def importar() -> rx.Component:
    """Diálogo modal del flujo de importación de `.xlsx` (RF-32 a RF-36)."""
    return rx.dialog.root(
        rx.dialog.content(
            rx.el.style(ESTILOS_IMPORTAR),
            rx.el.div(
                rx.dialog.title(
                    TEXTO_TITULO,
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
                        class_name="importar-cerrar",
                        custom_attrs={"aria-label": "Cerrar importación"},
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
            _elegir(
                EstadoConsulta.importacion_paso == "resumen",
                _paso_resumen(),
                _elegir(
                    EstadoConsulta.importacion_paso == "error",
                    _paso_error(),
                    _paso_seleccion(),
                ),
            ),
            custom_attrs={
                "role": "dialog",
                "aria-modal": "true",
                "aria-label": TEXTO_TITULO,
            },
            style={
                "width": "min(94vw, 40rem)",
                "max_width": "94vw",
                "min_width": "0",
                "max_height": "88vh",
                "overflow_y": "auto",
                "overflow_x": "hidden",
                "overflow_wrap": "anywhere",
                "box_sizing": "border-box",
                "padding": "var(--tema-espaciado-16, 16px)",
                "display": "flex",
                "flex_direction": "column",
                "gap": "var(--tema-espaciado-12, 12px)",
                "border": f"1px solid {_VAR_BORDE}",
                "border_radius": "var(--tema-radio-control, 6px)",
                "background_color": _VAR_SUPERFICIE,
                "color": _VAR_TEXTO_PRINCIPAL,
            },
        ),
        open=EstadoConsulta.importacion_abierto,
        on_open_change=EstadoConsulta.cancelar_importacion,
    )
