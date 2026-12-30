"""Lectura de solo lectura del inventario para la consulta (RF-45 a RF-48, RNF-10).

Única capa de `inventario_ibe.consulta` que usa SQLAlchemy. Las funciones reciben
una sesión abierta por la capa de estado, ejecutan un único `SELECT` por sección
y devuelven diccionarios planos con todas las columnas del modelo (incluido `id`)
para que las funciones puras y los componentes no dependan de objetos ORM vivos.

No se escribe nada: no hay `INSERT`, `UPDATE`, `DELETE`, `CREATE`, `ALTER` ni
`commit()`. Las secciones se cargan por separado, de modo que un fallo o vacío en
una no impide operar la otra.

**Contrato de errores (RF-47):** las excepciones de lectura se propagan sin
convertirse en lista vacía, porque un inventario vacío y un fallo de lectura son
estados distintos. La capa de estado debe capturarlas y mostrar
`mensaje_error_lectura(seccion)` —un texto en español sin traza técnica— con el
botón «Reintentar», dejando los contadores y KPI en `—`.
"""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from inventario_ibe.consulta.filtros import SECCION_BIBLIOTECA, SECCION_REACTIVOS
from inventario_ibe.models import MaterialBibliografico, Reactivo

#: Mensajes de error legibles para la vista afectada (RF-47, RNF-5).
MENSAJE_ERROR_REACTIVOS = (
    "No se pudieron cargar los reactivos y muestras. Inténtalo de nuevo."
)
MENSAJE_ERROR_BIBLIOTECA = (
    "No se pudieron cargar los datos de la Biblioteca. Inténtalo de nuevo."
)
MENSAJE_ERROR_INVENTARIO = (
    "No se pudieron cargar los datos del inventario. Inténtalo de nuevo."
)


def _fila_a_diccionario(registro: Reactivo | MaterialBibliografico) -> dict[str, object]:
    """Copia los atributos de columna del registro ORM a un dict plano."""
    return {
        columna: getattr(registro, columna)
        for columna in registro.__table__.columns.keys()
    }


def cargar_reactivos(sesion: Session) -> list[dict[str, object]]:
    """Lee todos los reactivos y muestras en orden estable por `id` (RF-45, RF-48).

    Solo ejecuta `select(Reactivo)`; no modifica datos ni esquema. Devuelve una
    lista vacía si la tabla no tiene filas. Si la lectura falla, propaga la
    excepción para que la vista muestre el error controlado de RF-47.
    """
    registros = sesion.scalars(select(Reactivo).order_by(Reactivo.id)).all()
    return [_fila_a_diccionario(registro) for registro in registros]


def cargar_biblioteca(sesion: Session) -> list[dict[str, object]]:
    """Lee todo el material bibliográfico en orden estable por `id` (RF-45, RF-48).

    Solo ejecuta `select(MaterialBibliografico)`; no modifica datos ni esquema.
    Devuelve una lista vacía si la tabla no tiene filas. Si la lectura falla,
    propaga la excepción para que la vista muestre el error controlado de RF-47.
    """
    registros = sesion.scalars(
        select(MaterialBibliografico).order_by(MaterialBibliografico.id)
    ).all()
    return [_fila_a_diccionario(registro) for registro in registros]


def mensaje_error_lectura(seccion: str | None = None) -> str:
    """Devuelve el mensaje en español sin detalles técnicos para RF-47.

    `seccion` puede ser `"reactivos"` o `"biblioteca"`; cualquier otro valor o
    `None` devuelve el mensaje general del inventario.
    """
    if seccion == SECCION_REACTIVOS:
        return MENSAJE_ERROR_REACTIVOS
    if seccion == SECCION_BIBLIOTECA:
        return MENSAJE_ERROR_BIBLIOTECA
    return MENSAJE_ERROR_INVENTARIO
