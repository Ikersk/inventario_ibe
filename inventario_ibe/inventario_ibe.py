"""Punto de entrada de la aplicación de consulta del inventario (RF-5 a RF-9).

Crea la aplicación Reflex y registra la página única `/` con la carga inicial
del inventario en `on_load`. La plantilla de bienvenida original se sustituye
por la página de consulta definida en `inventario_ibe.paginas.consulta`.

Incluye en el `<head>` del documento el `<style>` con las reglas `@font-face`
de las fuentes self-hosted (`tema.fuentes_css()`, RF-4), las variables CSS de
la paleta de tema (`tema.variables_css()`, RF-21) y el script cliente inicial
(`tema.script_tema_inicial()`, RF-10) que sanea `localStorage["theme"]` y aplica
el modo antes de React, sin tocar plugins, red ni `rxconfig.py`.
"""

from __future__ import annotations

from pathlib import Path

import reflex as rx
from starlette.applications import Starlette
from starlette.responses import PlainTextResponse, StreamingResponse
from starlette.routing import Route

from inventario_ibe import branding, tema
from inventario_ibe.estado import EstadoConsulta
from inventario_ibe.gestion import exportacion
from inventario_ibe.gestion.exportacion import nombre_exportacion_valido
from inventario_ibe.paginas.consulta import consulta


def _borrar_temporal(ruta: Path) -> None:
    """Borra el archivo temporal después de servirlo, sin dejar huérfanos."""
    try:
        ruta.unlink()
    except OSError:
        pass


def _leer_y_borrar_exportacion(ruta: Path):
    """Genera el contenido del archivo y lo borra al terminar de enviarlo."""
    try:
        with ruta.open("rb") as archivo:
            while True:
                bloque = archivo.read(64 * 1024)
                if not bloque:
                    break
                yield bloque
    finally:
        _borrar_temporal(ruta)


async def _descargar_exportacion(request):
    """Sirve un archivo de exportación temporal y lo elimina tras la descarga."""
    nombre = str(request.path_params.get("nombre", ""))
    if not nombre_exportacion_valido(nombre) or Path(nombre).name != nombre:
        return PlainTextResponse("Nombre de archivo no válido.", status_code=400)
    ruta = exportacion.DIRECTORIO_TEMPORALES / nombre
    if not ruta.is_file():
        return PlainTextResponse(
            "El archivo de exportación ya no está disponible.", status_code=404
        )
    return StreamingResponse(
        _leer_y_borrar_exportacion(ruta),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={
            "Content-Disposition": f'attachment; filename="{nombre}"',
            "Content-Length": str(ruta.stat().st_size),
        },
    )


exportaciones_api = Starlette(
    routes=[Route("/exportaciones/{nombre}", _descargar_exportacion)]
)

app = rx.App(
    head_components=[
        rx.el.style(tema.fuentes_css()),
        rx.el.style(tema.variables_css()),
        rx.el.script(tema.script_tema_inicial()),
    ],
    api_transformer=exportaciones_api,
)
app.add_page(
    consulta,
    route="/",
    title=f"{branding.TITULO_APLICACION} · {branding.SIGLAS_INSTITUCION}",
    description=branding.SUBTITULO_INSTITUCIONAL,
    on_load=EstadoConsulta.cargar_inventario,
)
