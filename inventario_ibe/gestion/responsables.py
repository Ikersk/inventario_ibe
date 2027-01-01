"""Validación pura de nombres de responsables y avisos de eliminación (RF-28, RF-30, RNF-6).

Funciones puras sin `reflex`, sin base de datos, sin reloj ni estado global.
El nombre de un responsable se normaliza colapsando espacios y debe medir entre
1 y 60 caracteres; para comparar identidad se ignoran espacios normalizables y
mayúsculas, conservando las tildes. Los mensajes de error y los avisos de
eliminación se componen en español.
"""

from __future__ import annotations

from collections.abc import Iterable

#: Límites del nombre normalizado de un responsable (RF-2 de la spec 004, RF-28).
LONGITUD_MINIMA_RESPONSABLE = 1
LONGITUD_MAXIMA_RESPONSABLE = 60

_MENSAJE_VACIO = "El nombre del responsable no puede estar vacío."
_MENSAJE_LARGO = "El nombre del responsable no puede superar los 60 caracteres."
_MENSAJE_DUPLICADO = "Ya existe un responsable con ese nombre."


class ErrorNombreResponsable(ValueError):
    """Nombre de responsable rechazado con un mensaje en español."""


class ErrorNombreResponsableDuplicado(ErrorNombreResponsable):
    """Nombre de responsable que coincide con otro existente en la tabla."""


def normalizar_nombre_responsable(nombre: object) -> str:
    """Recorta y colapsa espacios del nombre y valida su longitud (RF-28).

    Acepta solo texto; `None`, cadenas vacías o de solo espacios se rechazan con
    `ErrorNombreResponsable` y un mensaje en español. Un nombre de más de 60
    caracteres tras normalizar también se rechaza.
    """
    if not isinstance(nombre, str):
        raise ErrorNombreResponsable(_MENSAJE_VACIO)
    normalizado = " ".join(nombre.split())
    if len(normalizado) < LONGITUD_MINIMA_RESPONSABLE:
        raise ErrorNombreResponsable(_MENSAJE_VACIO)
    if len(normalizado) > LONGITUD_MAXIMA_RESPONSABLE:
        raise ErrorNombreResponsable(_MENSAJE_LARGO)
    return normalizado


def clave_responsable(nombre: str) -> str:
    """Clave de comparación: espacios normalizados y sin mayúsculas (RF-29).

    Las tildes siguen siendo significativas; un valor que no sea texto devuelve
    una clave vacía.
    """
    if not isinstance(nombre, str):
        return ""
    return " ".join(nombre.split()).casefold()


def validar_nombre_responsable(
    nombre: object,
    existentes: Iterable[str],
    nombre_actual: str | None = None,
) -> str:
    """Valida un nombre nuevo contra los existentes y lo devuelve normalizado (RF-28).

    Rechaza con `ErrorNombreResponsable` si el nombre queda vacío o supera 60
    caracteres. Si coincide en identidad (sin distinguir mayúsculas ni espacios)
    con un responsable de `existentes` distinto de `nombre_actual`, rechaza con
    `ErrorNombreResponsableDuplicado` sin fusionar responsables. Al renombrar, el
    propio nombre actual se ignora para no considerarlo duplicado de sí mismo.
    """
    normalizado = normalizar_nombre_responsable(nombre)
    clave_nueva = clave_responsable(normalizado)
    clave_actual = (
        clave_responsable(nombre_actual)
        if isinstance(nombre_actual, str) and nombre_actual.strip()
        else None
    )
    for existente in existentes:
        if not isinstance(existente, str):
            continue
        clave_existente = clave_responsable(existente)
        if clave_actual is not None and clave_existente == clave_actual:
            continue
        if clave_existente == clave_nueva:
            raise ErrorNombreResponsableDuplicado(_MENSAJE_DUPLICADO)
    return normalizado


def mensaje_eliminar_responsable(
    nombre: str,
    *,
    es_activo: bool,
    entradas: int,
) -> str:
    """Compone el aviso en español de confirmación de eliminación (RF-30).

    Nombra al responsable, advierte si es el responsable activo de la sesión
    actual (las escrituras quedarán bloqueadas hasta elegir otro) y, si tiene
    entradas en la bitácora, indica cuántas conservarán su nombre. El texto se
    adapta al singular o plural de las entradas.
    """
    visible = (
        " ".join(nombre.split()) if isinstance(nombre, str) else ""
    ) or "este responsable"
    total = int(entradas) if isinstance(entradas, int) and not isinstance(entradas, bool) else 0
    if total < 0:
        total = 0

    partes = [f"¿Eliminar al responsable «{visible}»?"]
    if es_activo:
        partes.append(
            "Es el responsable activo de esta sesión: tras eliminarlo, las "
            "escrituras quedarán bloqueadas hasta elegir otro responsable."
        )
    if total == 1:
        partes.append(
            "Tiene 1 entrada en la bitácora que conservará su nombre; "
            "el historial no se modifica."
        )
    elif total > 1:
        partes.append(
            f"Tiene {total} entradas en la bitácora que conservarán su nombre; "
            "el historial no se modifica."
        )
    return " ".join(partes)
