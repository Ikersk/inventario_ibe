"""Aritmética pura del descuento de consumo (RF-17, RNF-6).

La resta usa `Decimal(str(...))` para evitar artefactos binarios (por ejemplo,
`500 - 0.1`) y devuelve el resultado como `float` sin redondeo de presentación.
Nunca permite un resultado negativo y explica en español la cantidad disponible
cuando se intenta descontar de más.
"""

from __future__ import annotations

from decimal import Decimal, InvalidOperation
from math import isfinite

from inventario_ibe.consulta.formato import numero_a_texto
from inventario_ibe.ingesta.texto import parsear_numero_simple

_MENSAJE_DESCUENTO_INVALIDO = (
    "La cantidad a descontar debe ser un número válido mayor que 0."
)
_MENSAJE_SIN_CANTIDAD = (
    "El reactivo no tiene cantidad definida; asígnala por edición antes de descontar."
)


class ErrorConsumo(ValueError):
    """Error de descuento de consumo con mensaje legible en español."""


def _es_vacio(valor: object) -> bool:
    if valor is None:
        return True
    if isinstance(valor, str):
        return not valor.strip()
    return False


def validar_descuento(texto: object) -> float:
    """Valida el número a descontar con la gramática simple y exige que sea > 0 (RF-17).

    Acepta coma o punto decimal y notación científica (`2,5`, `1e3`) sin signo
    inicial en la mantisa. Devuelve el número como `float`; si el valor está
    vacío, no es numérico o es menor o igual que cero, lanza `ErrorConsumo`
    (subclase de `ValueError`) con un mensaje en español.
    """
    if _es_vacio(texto):
        raise ErrorConsumo(_MENSAJE_DESCUENTO_INVALIDO)
    if isinstance(texto, bool):
        raise ErrorConsumo(_MENSAJE_DESCUENTO_INVALIDO)
    if isinstance(texto, (int, float)):
        if not isfinite(float(texto)):
            raise ErrorConsumo(_MENSAJE_DESCUENTO_INVALIDO)
        numero = float(texto)
    elif isinstance(texto, str):
        parseado = parsear_numero_simple(texto, ("",))
        if parseado is None:
            raise ErrorConsumo(_MENSAJE_DESCUENTO_INVALIDO)
        numero = parseado[0]
    else:
        raise ErrorConsumo(_MENSAJE_DESCUENTO_INVALIDO)

    if not isfinite(numero) or numero <= 0:
        raise ErrorConsumo(_MENSAJE_DESCUENTO_INVALIDO)
    return numero


def _formatear_disponible(cantidad: object, unidad: str | None) -> str:
    """Formatea la cantidad disponible con su unidad cuando existe."""
    try:
        texto = numero_a_texto(cantidad)  # type: ignore[arg-type]
    except (InvalidOperation, ValueError, TypeError):
        texto = str(cantidad)
    unidad_limpia = str(unidad).strip() if unidad is not None else ""
    return f"{texto} {unidad_limpia}" if unidad_limpia else texto


def aplicar_descuento(
    cantidad: object,
    descontada: object,
    unidad: str | None = None,
) -> float:
    """Resta `descontada` de `cantidad` con aritmética decimal exacta (RF-17).

    Sin cantidad definida lanza un mensaje en español que impide descontar. Si
    la cantidad a descontar supera la disponible, lanza `ErrorConsumo` indicando
    la cantidad disponible (con su unidad si se proporciona) y pide un valor
    menor o igual; el resultado nunca queda negativo.
    """
    if cantidad is None:
        raise ErrorConsumo(_MENSAJE_SIN_CANTIDAD)
    try:
        cantidad_decimal = Decimal(str(cantidad))
        descontada_decimal = Decimal(str(descontada))
    except (InvalidOperation, ValueError) as error:
        raise ErrorConsumo(_MENSAJE_DESCUENTO_INVALIDO) from error

    if not cantidad_decimal.is_finite() or not descontada_decimal.is_finite():
        raise ErrorConsumo(_MENSAJE_DESCUENTO_INVALIDO)
    if descontada_decimal <= 0:
        raise ErrorConsumo(_MENSAJE_DESCUENTO_INVALIDO)
    if cantidad_decimal < 0:
        raise ErrorConsumo(
            "La cantidad disponible no puede ser negativa."
        )
    if descontada_decimal > cantidad_decimal:
        disponible = _formatear_disponible(cantidad, unidad)
        raise ErrorConsumo(
            f"La cantidad a descontar supera la disponible: hay {disponible} "
            "disponible; pide un valor menor o igual."
        )

    resultado = cantidad_decimal - descontada_decimal
    if resultado < 0:
        # Defensa adicional: la comparación anterior ya lo impide.
        raise ErrorConsumo(
            f"La cantidad a descontar supera la disponible: hay "
            f"{_formatear_disponible(cantidad, unidad)} disponible; "
            "pide un valor menor o igual."
        )
    return float(resultado)
