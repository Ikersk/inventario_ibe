"""Normalización determinista para búsqueda y orden (RF-19 a RF-21, RF-27).

Funciones puras, sin `reflex`, sin base de datos y sin estado global. La
normalización de búsqueda pliega los caracteres Unicode NFKD, elimina las marcas
diacríticas combinantes (tildes y `ñ`→`n`), pasa a minúsculas, recorta los
extremos y colapsa los espacios internos.
"""

from __future__ import annotations

import unicodedata
from collections.abc import Iterable


def plegar_texto(texto: str) -> str:
    """Pliega el texto para comparación: NFKD, sin diacríticos, minúsculas y espacios."""
    descompuesto = unicodedata.normalize("NFKD", texto)
    sin_marcas = "".join(
        caracter for caracter in descompuesto if not unicodedata.combining(caracter)
    )
    return " ".join(sin_marcas.lower().split())


def normalizar_consulta(texto: str | None) -> str:
    """Normaliza la consulta de búsqueda; `None` o solo espacios equivale a vacío."""
    if texto is None:
        return ""
    return plegar_texto(texto)


def coincide_busqueda(campos: Iterable[str | None], consulta: str) -> bool:
    """Comprueba coincidencia parcial de la consulta en alguno de los campos.

    Una consulta vacía o de solo espacios no restringe. En otro caso se busca la
    consulta plegada como subcadena de algún campo plegado.
    """
    consulta_plegada = normalizar_consulta(consulta)
    if not consulta_plegada:
        return True
    return any(
        consulta_plegada in plegar_texto(campo)
        for campo in campos
        if campo is not None
    )


def clave_orden(texto: str | None) -> str:
    """Clave de orden alfabético por code point de los caracteres plegados."""
    if texto is None:
        return ""
    return plegar_texto(texto)
