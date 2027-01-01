"""Diálogos de gestión de catálogos y responsables (RF-8, RF-28, RF-30).

Componentes reutilizables y aislados montados sobre `dialogo_confirmacion`:
renombrar un valor de catálogo (catálogo, valor actual, campo de valor nuevo y
registros afectados), renombrar un responsable (nombre actual y campo
precargado) y confirmar la eliminación de un responsable con el aviso ya
compuesto por el estado. Heredan el foco atrapado, el cierre con Escape o clic
fuera y la devolución de foco de la base; los errores se anuncian con
`role="alert"`. Usa variables CSS de la paleta de tema con reserva clara,
textos en español y áreas táctiles de 44×44 px en móvil.
"""

from __future__ import annotations

from typing import Any

import reflex as rx

from inventario_ibe.components.dialogo_confirmacion import dialogo_confirmacion

#: Textos visibles y accesibles en español (RNF-5).
TITULO_RENOMBRAR_CATALOGO = "Renombrar valor de catálogo"
MENSAJE_RENOMBRAR_CATALOGO = (
    "El valor nuevo se aplicará a todos los registros de la clase."
)
ETIQUETA_CATALOGO = "Catálogo"
ETIQUETA_VALOR_ACTUAL = "Valor actual"
ETIQUETA_VALOR_NUEVO = "Valor nuevo"
ETIQUETA_REGISTROS_AFECTADOS = "Registros afectados"
PLACEHOLDER_VALOR_NUEVO = "Escribe el valor nuevo"
TEXTO_RENOMBRAR = "Renombrar"
TEXTO_CANCELAR = "Cancelar"
TITULO_RENOMBRAR_RESPONSABLE = "Renombrar responsable"
MENSAJE_RENOMBRAR_RESPONSABLE = (
    "Escribe el nombre nuevo del responsable. Debe tener entre 1 y 60 caracteres."
)
ETIQUETA_NOMBRE_ACTUAL = "Nombre actual"
ETIQUETA_NOMBRE_NUEVO = "Nombre nuevo"
PLACEHOLDER_NOMBRE_NUEVO = "Nombre del responsable"
TEXTO_GUARDAR = "Guardar"
TITULO_ELIMINAR_RESPONSABLE = "Eliminar responsable"
TEXTO_ELIMINAR = "Eliminar"
TITULO_LIMPIAR_HISTORIAL = "Limpiar el historial de cambios"
TEXTO_LIMPIAR_HISTORIAL = "Limpiar historial"
ETIQUETA_CONFIRMAR_LIMPIEZA = "Limpiar historial (confirmar)"
ETIQUETA_CANCELAR_LIMPIEZA = "Cancelar limpieza del historial"
TEXTO_IRREVERSIBLE_LIMPIEZA = "La limpieza es irreversible: las entradas borradas no se podrán recuperar."
TEXTO_INVENTARIO_INTACTO = "El inventario de reactivos y materiales bibliográficos no se modifica."
TEXTO_ENTRADA_NUEVA_LIMPIEZA = "Se registrará una entrada nueva en el historial con el responsable y el número de entradas eliminadas."
#: Destino de foco al cerrar la limpieza si el botón que la abrió quedó
#: deshabilitado porque la bitácora quedó vacía (RF-10, RF-15).
FOCO_RESPALDO_HISTORIAL = "#historial-titulo"
#: Selector del chip de responsable visible como respaldo de foco (RNF-4): el
#: popover se desmonta al abrir el diálogo y el botón de acción desaparece.
SELECTOR_FOCO_CHIP_RESPONSABLE = (
    "#responsable-sidebar-chip, #responsable-drawer-chip"
)

# Variables CSS de la paleta de tema con reserva clara (RNF-4).
_VAR_SUPERFICIE = "var(--tema-superficie, #F8FAFC)"
_VAR_TEXTO_PRINCIPAL = "var(--tema-texto-principal, #0F172A)"
_VAR_TEXTO_SECUNDARIO = "var(--tema-texto-secundario, #475569)"
_VAR_BORDE_FUERTE = "var(--tema-borde-fuerte, #56657A)"
_VAR_ANILLO_FOCO = "var(--tema-anillo-foco, #1D4E89)"
_VAR_ALERTA_FONDO = "var(--tema-alerta-rojo-fondo, #FEE2E2)"
_VAR_ALERTA_BORDE = "var(--tema-alerta-rojo-borde, #B91C1C)"
_VAR_ALERTA_TEXTO = "var(--tema-alerta-rojo-texto, #7F1D1D)"

#: Reglas de foco y altura táctil del campo de texto (RNF-3, RNF-4).
ESTILOS_DIALOGOS_GESTION = """
.dialogo-gestion-campo:focus-visible {
  outline: 2px solid var(--tema-anillo-foco, #1D4E89);
  outline-offset: 2px;
}
.dialogo-gestion-campo {
  height: var(--tema-altura-control-escritorio, 36px);
}
@media (max-width: 768px) {
  .dialogo-gestion-campo {
    height: var(--tema-altura-control-movil, 44px) !important;
    min-height: var(--tema-altura-control-movil, 44px) !important;
  }
}
"""


def texto_registros_afectados(total: Any) -> Any:
    """Texto en español del total afectado con singular y plural (RF-8)."""
    if isinstance(total, rx.Var):
        return rx.cond(
            total == 1,
            "1 registro afectado",
            total.to(str) + " registros afectados",
        )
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
        return "1 registro afectado"
    return f"{numero} registros afectados"


def _elegir(condicion: Any, verdadero: Any, falso: Any) -> Any:
    if isinstance(condicion, rx.Var):
        return rx.cond(condicion, verdadero, falso)
    return verdadero if bool(condicion) else falso


def _advertencia(texto: str) -> rx.Component:
    """Párrafo de advertencia del diálogo de limpieza (RF-10)."""
    return rx.el.p(
        texto,
        style={
            "margin": "0",
            "color": _VAR_TEXTO_SECUNDARIO,
            "font_size": "var(--tema-texto-nivel-3, 14px)",
            "line_height": "1.4",
            "min_width": "0",
            "overflow_wrap": "anywhere",
        },
    )


def _detalle(etiqueta: str, valor: Any) -> rx.Component:
    """Fila de detalle de solo lectura: etiqueta y valor (RF-8)."""
    return rx.el.div(
        rx.el.dt(
            etiqueta,
            style={
                "margin": "0",
                "color": _VAR_TEXTO_SECUNDARIO,
                "font_size": "var(--tema-texto-nivel-4, 12px)",
                "font_weight": "var(--tema-peso-medio, 500)",
                "line_height": "1.25",
                "min_width": "0",
                "overflow_wrap": "anywhere",
            },
        ),
        rx.el.dd(
            valor,
            style={
                "margin": "0",
                "color": _VAR_TEXTO_PRINCIPAL,
                "font_size": "var(--tema-texto-nivel-3, 14px)",
                "font_weight": "var(--tema-peso-regular, 400)",
                "line_height": "1.4",
                "min_width": "0",
                "overflow_wrap": "anywhere",
            },
        ),
        class_name="dialogo-gestion-detalle",
        style={
            "display": "flex",
            "flex_direction": "column",
            "gap": "var(--tema-espaciado-8, 8px)",
            "min_width": "0",
        },
    )


def _campo_texto(
    *,
    id_campo: str,
    etiqueta: str,
    valor: Any,
    on_cambiar: Any,
    placeholder: str = "",
) -> rx.Component:
    """Campo de texto con etiqueta, nombre accesible y estilo de control (RF-8, RF-28)."""
    return rx.el.div(
        rx.el.label(
            etiqueta,
            html_for=id_campo,
            style={
                "color": _VAR_TEXTO_SECUNDARIO,
                "font_size": "var(--tema-texto-nivel-4, 12px)",
                "font_weight": "var(--tema-peso-medio, 500)",
                "line_height": "1.25",
                "min_width": "0",
                "overflow_wrap": "anywhere",
            },
        ),
        rx.input(
            id=id_campo,
            value=valor,
            on_change=on_cambiar,
            placeholder=placeholder,
            auto_complete="off",
            class_name="dialogo-gestion-campo",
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
        style={
            "display": "flex",
            "flex_direction": "column",
            "gap": "var(--tema-espaciado-8, 8px)",
            "width": "100%",
            "min_width": "0",
            "overflow_wrap": "anywhere",
        },
    )


def dialogo_renombrar_catalogo(
    abierto: Any,
    etiqueta_catalogo: Any,
    valor_actual: Any,
    valor_nuevo: Any,
    total: Any,
    on_cambiar_valor: Any,
    on_confirmar: Any,
    on_cancelar: Any,
    *,
    error: Any = None,
    id_campo: str = "renombrado-catalogo-valor-nuevo",
) -> rx.Component:
    """Diálogo de renombrado con catálogo, valor actual, campo y total (RF-8)."""
    contenido = rx.el.div(
        rx.el.dl(
            _detalle(ETIQUETA_CATALOGO, etiqueta_catalogo),
            _detalle(ETIQUETA_VALOR_ACTUAL, valor_actual),
            _detalle(ETIQUETA_REGISTROS_AFECTADOS, texto_registros_afectados(total)),
            style={
                "display": "flex",
                "flex_direction": "column",
                "gap": "var(--tema-espaciado-8, 8px)",
                "margin": "0",
                "width": "100%",
                "min_width": "0",
            },
        ),
        _campo_texto(
            id_campo=id_campo,
            etiqueta=ETIQUETA_VALOR_NUEVO,
            valor=valor_nuevo,
            on_cambiar=on_cambiar_valor,
            placeholder=PLACEHOLDER_VALOR_NUEVO,
        ),
        class_name="dialogo-gestion-contenido",
        style={
            "display": "flex",
            "flex_direction": "column",
            "gap": "var(--tema-espaciado-12, 12px)",
            "width": "100%",
            "min_width": "0",
        },
    )
    return rx.fragment(
        rx.el.style(ESTILOS_DIALOGOS_GESTION),
        dialogo_confirmacion(
            abierto=abierto,
            titulo=TITULO_RENOMBRAR_CATALOGO,
            mensaje=MENSAJE_RENOMBRAR_CATALOGO,
            on_confirmar=on_confirmar,
            on_cancelar=on_cancelar,
            error=error,
            contenido=contenido,
            texto_confirmar=TEXTO_RENOMBRAR,
            texto_cancelar=TEXTO_CANCELAR,
            etiqueta_confirmar="Confirmar renombrado de catálogo",
            etiqueta_cancelar="Cancelar renombrado de catálogo",
        ),
    )


def dialogo_renombrar_responsable(
    abierto: Any,
    nombre_actual: Any,
    nombre_nuevo: Any,
    on_cambiar_nombre: Any,
    on_guardar: Any,
    on_cancelar: Any,
    *,
    error: Any = None,
    id_campo: str = "renombrar-responsable-nombre-nuevo",
) -> rx.Component:
    """Diálogo de renombrado de responsable con campo precargado (RF-28)."""
    contenido = rx.el.div(
        rx.el.dl(
            _detalle(ETIQUETA_NOMBRE_ACTUAL, nombre_actual),
            style={
                "display": "flex",
                "flex_direction": "column",
                "gap": "var(--tema-espaciado-8, 8px)",
                "margin": "0",
                "width": "100%",
                "min_width": "0",
            },
        ),
        _campo_texto(
            id_campo=id_campo,
            etiqueta=ETIQUETA_NOMBRE_NUEVO,
            valor=nombre_nuevo,
            on_cambiar=on_cambiar_nombre,
            placeholder=PLACEHOLDER_NOMBRE_NUEVO,
        ),
        class_name="dialogo-gestion-contenido",
        style={
            "display": "flex",
            "flex_direction": "column",
            "gap": "var(--tema-espaciado-12, 12px)",
            "width": "100%",
            "min_width": "0",
        },
    )
    return rx.fragment(
        rx.el.style(ESTILOS_DIALOGOS_GESTION),
        dialogo_confirmacion(
            abierto=abierto,
            titulo=TITULO_RENOMBRAR_RESPONSABLE,
            mensaje=MENSAJE_RENOMBRAR_RESPONSABLE,
            on_confirmar=on_guardar,
            on_cancelar=on_cancelar,
            error=error,
            contenido=contenido,
            texto_confirmar=TEXTO_GUARDAR,
            texto_cancelar=TEXTO_CANCELAR,
            etiqueta_confirmar="Guardar nombre del responsable",
            etiqueta_cancelar="Cancelar renombrado de responsable",
            foco_respaldo=SELECTOR_FOCO_CHIP_RESPONSABLE,
        ),
    )


def dialogo_eliminar_responsable(
    abierto: Any,
    mensaje: Any,
    on_confirmar: Any,
    on_cancelar: Any,
    *,
    error: Any = None,
) -> rx.Component:
    """Diálogo de confirmación de eliminación de responsable con avisos (RF-30)."""
    return rx.fragment(
        rx.el.style(ESTILOS_DIALOGOS_GESTION),
        dialogo_confirmacion(
            abierto=abierto,
            titulo=TITULO_ELIMINAR_RESPONSABLE,
            mensaje=mensaje,
            on_confirmar=on_confirmar,
            on_cancelar=on_cancelar,
            error=error,
            texto_confirmar=TEXTO_ELIMINAR,
            texto_cancelar=TEXTO_CANCELAR,
            etiqueta_confirmar="Confirmar eliminación del responsable",
            etiqueta_cancelar="Cancelar eliminación del responsable",
            foco_respaldo=SELECTOR_FOCO_CHIP_RESPONSABLE,
        ),
    )


def dialogo_limpiar_historial(
    abierto: Any,
    mensaje: Any,
    aviso: Any,
    on_confirmar: Any,
    on_cancelar: Any,
    *,
    error: Any = None,
) -> rx.Component:
    """Confirma la limpieza total del historial con avisos y error (RF-10, RF-11)."""
    contenido = rx.el.div(
        _advertencia(TEXTO_IRREVERSIBLE_LIMPIEZA),
        _advertencia(TEXTO_INVENTARIO_INTACTO),
        _advertencia(TEXTO_ENTRADA_NUEVA_LIMPIEZA),
        _elegir(
            aviso,
            rx.el.p(
                aviso,
                role="alert",
                style={
                    "margin": "0",
                    "padding": "var(--tema-espaciado-8, 8px) var(--tema-espaciado-12, 12px)",
                    "color": _VAR_ALERTA_TEXTO,
                    "background_color": _VAR_ALERTA_FONDO,
                    "border": f"1px solid {_VAR_ALERTA_BORDE}",
                    "border_radius": "var(--tema-radio-control, 6px)",
                    "font_size": "var(--tema-texto-nivel-3, 14px)",
                    "font_weight": "var(--tema-peso-medio, 500)",
                    "min_width": "0",
                    "overflow_wrap": "anywhere",
                },
            ),
            rx.fragment(),
        ),
        class_name="dialogo-gestion-contenido",
        style={
            "display": "flex",
            "flex_direction": "column",
            "gap": "var(--tema-espaciado-12, 12px)",
            "width": "100%",
            "min_width": "0",
        },
    )
    return rx.fragment(
        rx.el.style(ESTILOS_DIALOGOS_GESTION),
        dialogo_confirmacion(
            abierto=abierto,
            titulo=TITULO_LIMPIAR_HISTORIAL,
            mensaje=mensaje,
            on_confirmar=on_confirmar,
            on_cancelar=on_cancelar,
            error=error,
            contenido=contenido,
            texto_confirmar=TEXTO_LIMPIAR_HISTORIAL,
            texto_cancelar=TEXTO_CANCELAR,
            etiqueta_confirmar=ETIQUETA_CONFIRMAR_LIMPIEZA,
            etiqueta_cancelar=ETIQUETA_CANCELAR_LIMPIEZA,
            foco_respaldo=FOCO_RESPALDO_HISTORIAL,
        ),
    )
