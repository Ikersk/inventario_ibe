"""Punto de entrada de la aplicación de consulta del inventario (RF-5 a RF-9).

Crea la aplicación Reflex y registra la página única `/` con la carga inicial
del inventario en `on_load`. La plantilla de bienvenida original se sustituye
por la página de consulta definida en `inventario_ibe.paginas.consulta`.

Incluye en el `<head>` del documento el `<style>` con las variables CSS de la
paleta de tema (`tema.variables_css()`, RF-21) y el script cliente inicial
(`tema.script_tema_inicial()`, RF-10) que sanea `localStorage["theme"]` y aplica
el modo antes de React, sin tocar plugins, red ni `rxconfig.py`.
"""

from __future__ import annotations

import reflex as rx

from inventario_ibe import branding, tema
from inventario_ibe.estado import EstadoConsulta
from inventario_ibe.paginas.consulta import consulta

app = rx.App(
    head_components=[
        rx.el.style(tema.variables_css()),
        rx.el.script(tema.script_tema_inicial()),
    ]
)
app.add_page(
    consulta,
    route="/",
    title=f"{branding.TITULO_APLICACION} · {branding.SIGLAS_INSTITUCION}",
    description=branding.SUBTITULO_INSTITUCIONAL,
    on_load=EstadoConsulta.cargar_inventario,
)
