"""Validación pura de los formularios de gestión (RF-12, RF-13, RF-21, RF-23).

Reutiliza las gramáticas vigentes de `inventario_ibe.ingesta` sin modificarlas:
la cantidad numérica simple, los envases de dígitos ASCII, el estado físico
canónico y la unidad especial «Puro» sin valor. Las unidades de cantidad y de
concentración se validan como texto abierto normalizado (sin lista cerrada) y
el texto vacío o solo con espacios equivale a unidad ausente. Devuelve un
diccionario `{campo: mensaje_en_espanol}` vacío cuando los datos son válidos;
nunca convierte ni redondea los valores recibidos.
"""

from __future__ import annotations

from collections.abc import Mapping
from decimal import Decimal, InvalidOperation
from math import isfinite

from inventario_ibe.gestion.catalogos import es_puro_unidad
from inventario_ibe.ingesta.limpieza import (
    normalizar_estado_fisico,
    parsear_envases,
)
from inventario_ibe.ingesta.texto import parsear_numero_simple

#: Estados físicos canónicos admitidos en el formulario (RF-10).
ESTADOS_FISICOS: tuple[str, ...] = ("Sólido", "Líquido", "Otros")

#: Campos de niveles NFPA 704 validados como enteros de 0 a 4 (RF-13).
CAMPOS_NFPA: tuple[str, ...] = (
    "nfpa_salud",
    "nfpa_inflamabilidad",
    "nfpa_reactividad",
)

_MENSAJE_CANTIDAD = (
    "La cantidad debe ser un número válido sin signo inicial "
    "(por ejemplo, 2,5 o 1e3)."
)
_MENSAJE_STOCK_MINIMO = (
    "El stock mínimo debe ser un número válido sin signo inicial "
    "(por ejemplo, 2,5 o 1e3)."
)
_MENSAJE_CONCENTRACION = (
    "La concentración debe ser un número válido sin signo inicial "
    "(por ejemplo, 2,5 o 1e3)."
)
_MENSAJE_UNIDAD = "La unidad debe ser un texto válido."
_MENSAJE_ENVASES = (
    "El número de envases debe ser una secuencia no vacía de dígitos "
    "(por ejemplo, 2)."
)
_MENSAJE_NFPA = "El nivel NFPA debe ser un entero entre 0 y 4."
_MENSAJE_ESTADO_FISICO = "El estado físico debe ser Sólido, Líquido u Otros."


def _es_vacio(valor: object) -> bool:
    """Considera ausente `None`, texto vacío o solo espacios."""
    if valor is None:
        return True
    if isinstance(valor, str):
        return not valor.strip()
    return False


def _numero_simple_valido(valor: object) -> bool:
    """Comprueba la gramática de cantidad numérica simple sin convertir el campo."""
    if isinstance(valor, bool):
        return False
    if isinstance(valor, (int, float)):
        try:
            numero = Decimal(str(valor))
        except (InvalidOperation, ValueError):
            return False
        return numero.is_finite() and numero >= 0
    if isinstance(valor, str):
        return parsear_numero_simple(valor, ("",)) is not None
    return False


def validar_cantidad(valor: object) -> str | None:
    """Valida una cantidad numérica simple opcional (RF-12)."""
    if _es_vacio(valor):
        return None
    return None if _numero_simple_valido(valor) else _MENSAJE_CANTIDAD


def validar_stock_minimo(valor: object) -> str | None:
    """Valida el stock mínimo opcional con la gramática de cantidad (RF-12, RF-23)."""
    if _es_vacio(valor):
        return None
    return None if _numero_simple_valido(valor) else _MENSAJE_STOCK_MINIMO


def validar_concentracion_valor(valor: object) -> str | None:
    """Valida el valor numérico opcional de concentración (RF-12)."""
    if _es_vacio(valor):
        return None
    return None if _numero_simple_valido(valor) else _MENSAJE_CONCENTRACION


def validar_unidad(valor: object) -> str | None:
    """Valida una unidad abierta de cantidad o de concentración (RF-21).

    `None`, cadena vacía o solo espacios es válido como unidad ausente. Cualquier
    texto con contenido se acepta sin lista cerrada y sin conversión; solo se
    rechaza un valor que no sea texto, con un mensaje en español.
    """
    if valor is None:
        return None
    if not isinstance(valor, str):
        return _MENSAJE_UNIDAD
    if not valor.strip():
        return None
    return None


#: Alias de compatibilidad de la API pública de validación de unidades (RF-21):
#: ambos campos comparten la validación abierta de `validar_unidad`.
validar_unidad_cantidad = validar_unidad
validar_unidad_concentracion = validar_unidad


def validar_envases(valor: object) -> str | None:
    """Valida el número de envases con dígitos ASCII no vacíos (RF-13)."""
    if _es_vacio(valor):
        return None
    if isinstance(valor, bool):
        return _MENSAJE_ENVASES
    if isinstance(valor, int):
        return None if valor >= 0 else _MENSAJE_ENVASES
    if isinstance(valor, str):
        return None if parsear_envases(valor) is not None else _MENSAJE_ENVASES
    return _MENSAJE_ENVASES


def validar_nivel_nfpa(valor: object) -> str | None:
    """Valida un nivel NFPA 704 como entero de 0 a 4 o ausente (RF-13)."""
    if _es_vacio(valor):
        return None
    if isinstance(valor, bool):
        return _MENSAJE_NFPA
    if isinstance(valor, int):
        return None if 0 <= valor <= 4 else _MENSAJE_NFPA
    if isinstance(valor, str):
        return None if valor.strip() in {"0", "1", "2", "3", "4"} else _MENSAJE_NFPA
    return _MENSAJE_NFPA


def validar_estado_fisico(valor: object) -> str | None:
    """Valida el estado físico como valor canónico o ausente (RF-10)."""
    if _es_vacio(valor):
        return None
    if not isinstance(valor, str):
        return _MENSAJE_ESTADO_FISICO
    canonico, origen = normalizar_estado_fisico(valor)
    if origen is not None or canonico not in ESTADOS_FISICOS:
        return _MENSAJE_ESTADO_FISICO
    return None


def validar_reactivo(datos: Mapping[str, object]) -> dict[str, str]:
    """Devuelve errores por campo del formulario de reactivo; vacío si es válido (RF-12, RF-13, RF-21).

    Comprueba nombre y zona obligatorios, las gramáticas numéricas de cantidad,
    concentración y stock mínimo, las unidades abiertas de cantidad y
    concentración, el estado físico canónico, los envases con dígitos ASCII y
    los tres niveles NFPA de 0 a 4. La unidad «Puro» (detectada por su texto
    normalizado sin distinguir mayúsculas ni espacios) solo se admite sin valor
    numérico de concentración.
    """
    errores: dict[str, str] = {}

    for campo, mensaje in (
        ("nombre", "El nombre es obligatorio."),
        ("zona", "La zona es obligatoria."),
    ):
        valor = datos.get(campo)
        if not isinstance(valor, str) or not valor.strip():
            errores[campo] = mensaje

    validadores = (
        ("cantidad", validar_cantidad),
        ("unidad", validar_unidad),
        ("concentracion_valor", validar_concentracion_valor),
        ("concentracion_unidad", validar_unidad),
        ("stock_minimo", validar_stock_minimo),
        ("nro_envases", validar_envases),
        ("nfpa_salud", validar_nivel_nfpa),
        ("nfpa_inflamabilidad", validar_nivel_nfpa),
        ("nfpa_reactividad", validar_nivel_nfpa),
        ("estado_fisico", validar_estado_fisico),
    )
    for campo, validador in validadores:
        mensaje = validador(datos.get(campo))
        if mensaje is not None:
            errores[campo] = mensaje

    if es_puro_unidad(datos.get("concentracion_unidad")) and not _es_vacio(
        datos.get("concentracion_valor")
    ):
        errores["concentracion_valor"] = (
            "La unidad «Puro» no admite valor numérico."
        )

    return errores


def validar_biblioteca(datos: Mapping[str, object]) -> dict[str, str]:
    """Devuelve errores por campo del formulario de Biblioteca; título obligatorio (RF-11)."""
    errores: dict[str, str] = {}
    titulo = datos.get("titulo")
    if not isinstance(titulo, str) or not titulo.strip():
        errores["titulo"] = "El título es obligatorio."
    return errores
