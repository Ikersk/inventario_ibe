"""Página única de consulta del inventario (RF-5, RF-7, RF-8, RF-9, RNF-3, RNF-5).

La página renderiza la estructura completa de la consulta (barra lateral fija en
escritorio, barra superior fija y drawer en móvil) y el contenido de la sección
activa usando el estado `EstadoConsulta` de `inventario_ibe.estado`. Se registra
en la ruta `/` desde `inventario_ibe/inventario_ibe.py`.
"""

from __future__ import annotations

import reflex as rx

from inventario_ibe.components.layout import estructura_consulta
from inventario_ibe.estado import EstadoConsulta
from inventario_ibe.paginas.biblioteca import contenido as contenido_biblioteca
from inventario_ibe.paginas.reactivos import contenido as contenido_reactivos


def consulta() -> rx.Component:
    """Componente de la página única de consulta."""
    contenido_seccion = rx.cond(
        EstadoConsulta.seccion_activa == "reactivos",
        contenido_reactivos(),
        contenido_biblioteca(),
    )

    return estructura_consulta(
        seccion_activa=EstadoConsulta.seccion_activa,
        drawer_abierto=EstadoConsulta.drawer_abierto,
        conteo_reactivos=EstadoConsulta.total_reactivos,
        conteo_biblioteca=EstadoConsulta.total_biblioteca,
        on_seleccionar_seccion=EstadoConsulta.cambiar_seccion,
        on_abrir_drawer=EstadoConsulta.abrir_drawer,
        on_cerrar_drawer=EstadoConsulta.cerrar_drawer,
        contenido_seccion=contenido_seccion,
    )
