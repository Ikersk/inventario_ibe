"""Catálogos abiertos puros del inventario (RF-20 a RF-22).

Funciones puras sin `reflex`, sin base de datos ni estado global: normalizan un
valor nuevo, filtran y deduplican las opciones presentes en el inventario
conserve su grafía y orden alfabético, resuelven coincidencias por espacios y
mayúsculas (sin plegar acentos ni inventar equivalencias) y combinan las
sugerencias base de peligro específico NFPA 704 (OX, W, SA) con los valores
libres presentes.
"""

from __future__ import annotations

from collections.abc import Iterable

from inventario_ibe.consulta.normalizacion import clave_orden
from inventario_ibe.ingesta.texto import clave_texto

#: Sugerencias base del estándar NFPA 704 para peligro específico (RF-20).
SUGERENCIAS_NFPA: tuple[str, ...] = ("OX", "W", "SA")


class ErrorCatalogo(ValueError):
    """Valor de catálogo rechazado con un mensaje en español."""


def _normalizar_texto(texto: object) -> str:
    """Recorta extremos y colapsa espacios internos, incluidos blancos Unicode."""
    if not isinstance(texto, str):
        return ""
    return " ".join(texto.split())


def normalizar_valor_nuevo(texto: str) -> str:
    """Normaliza un valor nuevo de catálogo: recorta y colapsa espacios (RF-20).

    Conserva mayúsculas, minúsculas y acentos; si el resultado queda vacío,
    lanza `ErrorCatalogo` (subclase de `ValueError`) con un mensaje en español.
    """
    normalizado = _normalizar_texto(texto)
    if not normalizado:
        raise ErrorCatalogo("El valor del catálogo no puede estar vacío.")
    return normalizado


def opciones_catalogo(valores: Iterable[object]) -> list[str]:
    """Lista valores no vacíos, sin duplicados por mayúsculas/espacios y ordenados (RF-20, RF-21).

    Filtra `None`, cadenas vacías o solo espacios; deduplica usando espacios
    normalizados y `casefold` sin quitar acentos ni aplicar equivalencias
    heurísticas; conserva la grafía del primer valor encontrado y ordena de
    forma alfabética con `clave_orden`.
    """
    if valores is None:
        return []
    if isinstance(valores, str):
        valores = [valores]

    vistos: set[str] = set()
    unicos: list[str] = []
    for valor in valores:
        if valor is None:
            continue
        normalizado = _normalizar_texto(str(valor))
        if not normalizado:
            continue
        clave = clave_texto(normalizado)
        if clave is None or clave in vistos:
            continue
        vistos.add(clave)
        unicos.append(normalizado)

    return sorted(
        unicos,
        key=lambda valor: (
            clave_orden(valor),
            clave_texto(valor) or "",
            valor,
        ),
    )


def resolver_valor(opciones: Iterable[object], texto: str) -> str:
    """Resuelve un valor nuevo contra las opciones existentes (RF-20, RF-21).

    Si el valor normalizado coincide con una opción tras normalizar espacios y
    sin distinguir mayúsculas de minúsculas, devuelve la opción existente (sin
    crear duplicados); en caso contrario devuelve el valor nuevo normalizado.
    Un valor vacío se rechaza con `ErrorCatalogo`.
    """
    nuevo = normalizar_valor_nuevo(texto)
    clave_nueva = clave_texto(nuevo)
    for opcion in opciones_catalogo(opciones):
        if clave_texto(opcion) == clave_nueva:
            return opcion
    return nuevo


def opciones_nfpa(presentes: Iterable[object]) -> list[str]:
    """Sugerencias base NFPA 704 (OX, W, SA) más los valores libres presentes (RF-20).

    Las sugerencias base conservan su orden y grafía; los valores presentes se
    añaden en orden alfabético sin duplicar los que coincidan con una sugerencia.
    Los valores libres (por ejemplo «Corrosivo») se conservan tal cual, sin
    conversión ni mapeo al estándar.
    """
    resultado: list[str] = list(SUGERENCIAS_NFPA)
    vistos: set[str] = {
        clave_texto(sugerencia) or sugerencia for sugerencia in SUGERENCIAS_NFPA
    }
    for opcion in opciones_catalogo(presentes):
        clave = clave_texto(opcion)
        if clave is None or clave in vistos:
            continue
        vistos.add(clave)
        resultado.append(opcion)
    return resultado
