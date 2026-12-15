"""Persistencia atómica del inventario y utilidades de archivo (T8).

El reemplazo completo se ejecuta en una única transacción del motor. En SQLite
con WAL, las lecturas concurrentes siguen viendo la última versión confirmada
hasta que se confirma la sustitución.
"""

from __future__ import annotations

from hashlib import sha256
from pathlib import Path
from typing import Iterable, Mapping

from sqlalchemy import Engine, delete, func, insert, select
from sqlalchemy.orm import Session

from inventario_ibe.db import engine as motor_compartido
from inventario_ibe.models import MaterialBibliografico, Reactivo

#: Zonas canónicas que se incluyen en el resultado incluso cuando su conteo es 0.
ZONAS_REACTIVOS = ("Estantes", "Nevera", "Mesón 3 central")


def reemplazar_inventario(
    reactivos: Iterable[Mapping[str, object]],
    bibliografia: Iterable[Mapping[str, object]],
    motor: Engine | None = None,
) -> None:
    """Sustituye todo el inventario dentro de una única transacción.

    La clave interna `_fila` se descarta antes de construir las filas de SQL; no
    pertenece al esquema y solo se usa durante la extracción para los avisos.
    Si la inserción de cualquiera de las tablas falla, el motor revierte también
    ambos borrados y cualquier inserción anterior.

    `motor` permite aislar las llamadas en una base de datos temporal. Si se omite,
    se usa el motor compartido configurado en `inventario_ibe.db`.
    """
    destino = motor if motor is not None else motor_compartido()
    filas_reactivos = [_sin_fila_interna(registro) for registro in reactivos]
    filas_bibliografia = [_sin_fila_interna(registro) for registro in bibliografia]

    with destino.begin() as transaccion:
        transaccion.execute(delete(MaterialBibliografico))
        transaccion.execute(delete(Reactivo))
        if filas_reactivos:
            transaccion.execute(insert(Reactivo), filas_reactivos)
        if filas_bibliografia:
            transaccion.execute(insert(MaterialBibliografico), filas_bibliografia)


def contar_inventario(sesion: Session) -> dict[str, int]:
    """Devuelve conteos de reactivos por zona y el total de Biblioteca.

    Recibe una sesión creada mediante `fabrica_sesiones` de `inventario_ibe.db`,
    para que la consulta use el mismo motor y configuración de conexiones.
    """
    conteos = {zona: 0 for zona in ZONAS_REACTIVOS}
    for zona, cantidad in sesion.execute(
        select(Reactivo.zona, func.count()).group_by(Reactivo.zona)
    ):
        conteos[zona] = cantidad
    conteos["Biblioteca"] = sesion.scalar(
        select(func.count()).select_from(MaterialBibliografico)
    ) or 0
    return conteos


def hash_archivo(ruta: str | Path) -> str:
    """Calcula y devuelve la huella SHA-256 sin cargar el archivo entero en memoria."""
    resumen = sha256()
    with Path(ruta).open("rb") as archivo:
        for bloque in iter(lambda: archivo.read(1024 * 1024), b""):
            resumen.update(bloque)
    return resumen.hexdigest()


def _sin_fila_interna(registro: Mapping[str, object]) -> dict[str, object]:
    """Copia una extracción omitiendo `_fila` antes de persistirla."""
    return {campo: valor for campo, valor in registro.items() if campo != "_fila"}
