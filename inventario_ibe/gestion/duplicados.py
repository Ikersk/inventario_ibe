"""Detección pura de duplicados del lote de importación (RF-34).

Reglas de la spec:

- En reactivos, la clave es `(nombre, zona, ubicación)`; la marca no interviene.
- En material bibliográfico, la clave es `(título, autor, código)`.
- Los textos se comparan con `clave_texto`: espacios normalizados y sin distinguir
  mayúsculas, conservando las tildes (igual que la spec 001).
- Un valor ausente (`None` o texto vacío) compara como ausente: dos filas con la
  misma clave y ubicación ausente sí son duplicadas, pero una con ubicación y otra
  sin ella no lo son.
- Se detectan duplicados frente al inventario existente y dentro del propio lote;
  nunca se descartan registros, solo se informan.

Este módulo no importa interfaz, modelos, base de datos ni la biblioteca de hojas de cálculo.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from typing import Any

from inventario_ibe.ingesta.texto import clave_texto

#: Tipos de registro admitidos en la detección.
TIPO_REACTIVO = "reactivo"
TIPO_BIBLIOTECA = "biblioteca"


@dataclass(frozen=True)
class Duplicado:
    """Coincidencia de un registro del lote con un existente o con otra fila."""

    tipo: str
    fila: int | None
    nombre: str | None
    clave: tuple[str | None, str | None, str | None]
    coincide_con_existente: bool
    repeticiones_en_lote: int


def _tiene_campo(fila: object, campo: str) -> bool:
    if isinstance(fila, Mapping):
        return campo in fila
    return hasattr(fila, campo)


def _valor(fila: object, campo: str) -> Any:
    if isinstance(fila, Mapping):
        return fila.get(campo)
    return getattr(fila, campo, None)


def tipo_registro(fila: object) -> str | None:
    """Indica si una fila es de reactivo o de Biblioteca (o `None` si no se sabe)."""
    if _tiene_campo(fila, "nombre") or _tiene_campo(fila, "zona"):
        return TIPO_REACTIVO
    if _tiene_campo(fila, "titulo"):
        return TIPO_BIBLIOTECA
    return None


def clave_reactivo(fila: object) -> tuple[str | None, str | None, str | None]:
    """Clave de duplicado de un reactivo: nombre, zona y ubicación (RF-34)."""
    return (
        clave_texto(_valor(fila, "nombre")),
        clave_texto(_valor(fila, "zona")),
        clave_texto(_valor(fila, "ubicacion")),
    )


def clave_biblioteca(fila: object) -> tuple[str | None, str | None, str | None]:
    """Clave de duplicado bibliográfico: título, autor y código (RF-34)."""
    return (
        clave_texto(_valor(fila, "titulo")),
        clave_texto(_valor(fila, "autor")),
        clave_texto(_valor(fila, "codigo")),
    )


def _clave(tipo: str, fila: object) -> tuple[str | None, str | None, str | None]:
    if tipo == TIPO_REACTIVO:
        return clave_reactivo(fila)
    return clave_biblioteca(fila)


def _nombre(fila: object, tipo: str) -> str | None:
    if tipo == TIPO_REACTIVO:
        valor = _valor(fila, "nombre")
    else:
        valor = _valor(fila, "titulo")
    return str(valor) if valor is not None else None


def _agrupar_existentes(
    existentes: object,
) -> tuple[list[object], list[object]]:
    """Normaliza los existentes: acepta un mapeo agrupado o una lista mixta."""
    if existentes is None:
        return [], []
    if isinstance(existentes, Mapping):
        if "reactivos" in existentes or "biblioteca" in existentes:
            return (
                list(existentes.get("reactivos") or ()),
                list(existentes.get("biblioteca") or ()),
            )
        # Un único registro suelto.
        tipo = tipo_registro(existentes)
        if tipo == TIPO_REACTIVO:
            return [existentes], []
        if tipo == TIPO_BIBLIOTECA:
            return [], [existentes]
        return [], []
    reactivos: list[object] = []
    biblioteca: list[object] = []
    for fila in existentes:  # type: ignore[union-attr]
        tipo = tipo_registro(fila)
        if tipo == TIPO_REACTIVO:
            reactivos.append(fila)
        elif tipo == TIPO_BIBLIOTECA:
            biblioteca.append(fila)
    return reactivos, biblioteca


def detectar_duplicados(
    lote: Iterable[object],
    existentes: object = (),
) -> list[Duplicado]:
    """Devuelve los duplicados del lote frente a los existentes y dentro del lote.

    `existentes` puede ser un mapeo `{"reactivos": [...], "biblioteca": [...]}` o
    una secuencia mixta de registros; se reconoce el tipo por la presencia de
    `nombre`/`zona` (reactivo) o `titulo` (biblioteca). El resultado conserva el
    orden del lote y deduplica las claves de comparación sin mutar las entradas.
    """
    filas_lote = list(lote)
    reactivos_existentes, biblioteca_existentes = _agrupar_existentes(existentes)

    claves_existentes: dict[str, set[tuple[str | None, str | None, str | None]]] = {
        TIPO_REACTIVO: set(),
        TIPO_BIBLIOTECA: set(),
    }
    for fila in reactivos_existentes:
        clave = clave_reactivo(fila)
        if clave[0] is not None:
            claves_existentes[TIPO_REACTIVO].add(clave)
    for fila in biblioteca_existentes:
        clave = clave_biblioteca(fila)
        if clave[0] is not None:
            claves_existentes[TIPO_BIBLIOTECA].add(clave)

    entradas: list[tuple[str, tuple[str | None, str | None, str | None], object]] = []
    conteos: dict[tuple[str, tuple[str | None, str | None, str | None]], int] = {}
    for fila in filas_lote:
        tipo = tipo_registro(fila)
        if tipo is None:
            continue
        clave = _clave(tipo, fila)
        if clave[0] is None:
            continue
        entradas.append((tipo, clave, fila))
        conteos[(tipo, clave)] = conteos.get((tipo, clave), 0) + 1

    duplicados: list[Duplicado] = []
    for tipo, clave, fila in entradas:
        repeticiones = conteos[(tipo, clave)]
        coincide = clave in claves_existentes[tipo]
        if not coincide and repeticiones < 2:
            continue
        fila_excel = _valor(fila, "_fila")
        duplicados.append(
            Duplicado(
                tipo=tipo,
                fila=fila_excel if isinstance(fila_excel, int) else None,
                nombre=_nombre(fila, tipo),
                clave=clave,
                coincide_con_existente=coincide,
                repeticiones_en_lote=repeticiones,
            )
        )
    return duplicados
