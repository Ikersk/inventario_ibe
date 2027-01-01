"""Configuración de Reflex del Inventario del Laboratorio de Biofísica.

`data/.dev/inventario.db` es la base de datos aislada que usa `reflex run` en
desarrollo: se crea copiando `data/inventario.db` la primera vez y se reutiliza
entre reinicios para conservar los cambios de desarrollo. Para reiniciarla,
basta borrar ese archivo. `reflex run --env prod` usa la base de datos real.
"""

import os
import shutil
import sys
from pathlib import Path

import reflex as rx

_RAIZ = Path(__file__).resolve().parent

#: Directorios que no forman parte del código de la app y no deben disparar el
#: hot reload de Granian (SQLite WAL/SHM, temporales, specs, tests, docs, scripts).
_DIRECTORIOS_EXCLUIDOS_HOT_RELOAD = ("data", "specs", "tests", "docs", "scripts")
os.environ.setdefault(
    "REFLEX_HOT_RELOAD_EXCLUDE_PATHS",
    os.pathsep.join(
        str(_RAIZ / directorio) for directorio in _DIRECTORIOS_EXCLUIDOS_HOT_RELOAD
    ),
)


def _es_reflex_run_desarrollo(argv: list[str]) -> bool:
    """Devuelve si los argumentos corresponden a `reflex run` en dev/preview."""
    argumentos = list(argv[1:])
    if not argumentos or argumentos[0] != "run":
        return False
    entorno = "dev"
    for indice, argumento in enumerate(argumentos[1:], start=1):
        if argumento == "--env" and indice + 1 < len(argumentos):
            entorno = argumentos[indice + 1]
        elif argumento.startswith("--env="):
            entorno = argumento.split("=", 1)[1]
    return entorno.lower() in ("dev", "preview")


def _preparar_bd_desarrollo() -> None:
    """Aísla la BD de `reflex run` en desarrollo si `INVENTARIO_BD` no existe."""
    if os.environ.get("INVENTARIO_BD", "").strip():
        return
    if not _es_reflex_run_desarrollo(sys.argv):
        return
    destino = _RAIZ / "data" / ".dev" / "inventario.db"
    origen = _RAIZ / "data" / "inventario.db"
    if not destino.exists():
        destino.parent.mkdir(parents=True, exist_ok=True)
        if origen.exists():
            shutil.copy2(origen, destino)
    os.environ["INVENTARIO_BD"] = str(destino)


_preparar_bd_desarrollo()

config = rx.Config(
    app_name="inventario_ibe",
    plugins=[
        rx.plugins.SitemapPlugin(),
        rx.plugins.TailwindV4Plugin(),
        rx.plugins.RadixThemesPlugin(),
    ]
)
