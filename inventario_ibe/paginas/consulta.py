"""Página única de consulta del inventario (RF-5, RF-7, RF-8, RF-9, RNF-3, RNF-5).

La página renderiza la estructura completa de la consulta (barra lateral fija en
escritorio, barra superior fija y drawer en móvil) y el contenido de la sección
activa usando el estado `EstadoConsulta` de `inventario_ibe.estado`. Se registra
en la ruta `/` desde `inventario_ibe/inventario_ibe.py`.
"""

from __future__ import annotations

import reflex as rx

from inventario_ibe.components.dialogo_confirmacion import dialogo_confirmacion
from inventario_ibe.components.importar import importar
from inventario_ibe.components.layout import estructura_consulta
from inventario_ibe.estado import EstadoConsulta
from inventario_ibe.paginas.biblioteca import contenido as contenido_biblioteca
from inventario_ibe.paginas.historial import contenido as contenido_historial
from inventario_ibe.paginas.reactivos import contenido as contenido_reactivos


def consulta() -> rx.Component:
    """Componente de la página única de consulta."""
    contenido_seccion = rx.fragment(
        rx.window_event_listener(
            on_mount=EstadoConsulta.inicializar_ancho_ventana,
            on_resize=EstadoConsulta.actualizar_ancho_ventana,
        ),
        rx.cond(
            EstadoConsulta.seccion_activa == "reactivos",
            contenido_reactivos(),
            rx.cond(
                EstadoConsulta.seccion_activa == "biblioteca",
                contenido_biblioteca(),
                contenido_historial(),
            ),
        ),
        dialogo_confirmacion(
            EstadoConsulta.eliminacion_abierto,
            "Eliminar registro",
            EstadoConsulta.eliminacion_mensaje,
            EstadoConsulta.confirmar_eliminacion,
            EstadoConsulta.cancelar_eliminacion,
            error=EstadoConsulta.eliminacion_error,
        ),
        importar(),
    )

    return estructura_consulta(
        seccion_activa=EstadoConsulta.seccion_activa,
        drawer_abierto=EstadoConsulta.drawer_abierto,
        conteo_reactivos=EstadoConsulta.total_reactivos,
        conteo_biblioteca=EstadoConsulta.total_biblioteca,
        conteo_historial=EstadoConsulta.total_historial,
        on_seleccionar_seccion=EstadoConsulta.cambiar_seccion,
        on_abrir_drawer=EstadoConsulta.abrir_drawer,
        on_cerrar_drawer=EstadoConsulta.cerrar_drawer,
        contenido_seccion=contenido_seccion,
        responsables=EstadoConsulta.responsables,
        responsable_nombre=EstadoConsulta.responsable_activo,
        responsable_entrada=EstadoConsulta.responsable_entrada,
        responsable_error=EstadoConsulta.responsable_error,
        responsable_abierto=EstadoConsulta.popover_responsable_abierto,
        responsable_instancia=EstadoConsulta.popover_responsable_instancia,
        on_abrir_popover_responsable=EstadoConsulta.abrir_popover_responsable,
        on_cerrar_popover_responsable=EstadoConsulta.cerrar_popover_responsable,
        on_seleccionar_responsable=EstadoConsulta.elegir_responsable,
        on_cambiar_responsable_entrada=EstadoConsulta.cambiar_responsable_entrada,
        on_agregar_responsable=EstadoConsulta.agregar_responsable,
    )
