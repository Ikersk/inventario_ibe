"""Funciones puras de texto para la ingesta del libro (RF-7, RF-8).

Este módulo solo depende de la biblioteca estándar: no hace E/S, no toca la base
de datos y no importa `reflex`. Se ocupa de dos cosas distintas:

- **Literalidad (RF-7).** Las cantidades y los riesgos NFPA 704 se guardan con la
  representación textual que muestra Excel, sin redondear ni añadir decimales que
  la celda no muestra. Por eso `formato_general` existe: `str(500.0)` daría
  `"500.0"`, que no es lo que se ve en el libro.
- **Limpieza tipográfica (RF-8).** Los textos se recortan, se colapsan los
  espacios internos consecutivos y se quita una coma final suelta; no se alteran
  las mayúsculas salvo donde la extracción aplica la regla de nombre/ubicación.
"""

from __future__ import annotations

import math
import re
import unicodedata
from datetime import date, datetime, time

#: Formato de celda que Excel considera «General».
FORMATO_GENERAL = "General"

#: Cifras significativas de la representación general de Excel.
_CIFRAS_GENERALES = 15

_SIN_CORCHETES = re.compile(r"\[[^\]]*\]")
_SIN_COMILLAS = re.compile(r'"[^"]*"')
_RELLENO = re.compile(r"_.")
_ESCAPE = re.compile(r"\\.")
_PATRON_NUMERICO = re.compile(r"[0#?,.]+")
_PATRON_NUMERO_SIMPLE = re.compile(
    r"(?P<numero>[0-9]+(?:[.,][0-9]+)?(?:[eE][+-]?[0-9]+)?)"
)


def texto_normalizado(texto: str | None) -> str | None:
    """Recorta los blancos de los extremos sin tocar el interior (RF-8).

    Solo se eliminan los espacios iniciales y finales; los espacios internos y las
    mayúsculas se conservan tal cual. Un texto vacío o compuesto solo por blancos
    se considera valor ausente (RF-3), por eso devuelve `None` y nunca `""`.
    """
    if texto is None:
        return None
    recortado = texto.strip()
    return recortado or None


def normalizar_espacios(texto: str | None) -> str | None:
    """Recorta los extremos y colapsa los blancos internos consecutivos.

    Es la «normalización de espacios» que define la spec. Cualquier blanco Unicode
    (incluidos `\\xa0` y los tabuladores) cuenta como blanco y se sustituye por un
    único espacio normal. Un texto sin contenido devuelve `None`.
    """
    if texto is None:
        return None
    normalizado = " ".join(texto.replace("\xa0", " ").split())
    if normalizado.endswith(","):
        normalizado = normalizado[:-1].rstrip()
    return normalizado or None


def parsear_numero_simple(
    texto: str | None, unidades: tuple[str, ...]
) -> tuple[float, str] | None:
    """Separa una mantisa decimal simple de una unidad permitida (RF-7/RF-21).

    La mantisa usa dígitos ASCII, no admite signo inicial ni separadores de miles,
    y permite un exponente entero con signo opcional. Si se incluye una coma decimal
    se convierte a punto únicamente para la conversión a `float`; no se normalizan
    unidades ni se realizan conversiones entre ellas. La unidad vacía puede incluirse
    en `unidades` para que la capa que conoce la columna de origen aplique su unidad
    implícita.
    """
    normalizado = normalizar_espacios(texto)
    if normalizado is None:
        return None

    coincidencia = _PATRON_NUMERO_SIMPLE.match(normalizado)
    if coincidencia is None:
        return None

    mantisa = coincidencia.group("numero")
    unidad = normalizado[coincidencia.end() :].strip()
    if unidad not in unidades:
        return None

    try:
        numero = float(mantisa.replace(",", "."))
    except ValueError:
        return None
    return numero, unidad


def clave_texto(texto: str | None) -> str | None:
    """Clave de comparación de nombres, marcas y categorías (RF-9, RF-16).

    Normaliza los espacios y aplica `casefold`, **sin quitar los acentos**: la spec
    define los duplicados como coincidencia «tras normalizar espacios y sin
    distinguir mayúsculas», de modo que `"Ácido"` y `"Acido"` son textos distintos.
    Para encabezados de columna, que sí deben ignorar tildes, existe `clave_columna`.
    """
    normalizado = normalizar_espacios(texto)
    return normalizado.casefold() if normalizado is not None else None


def clave_columna(texto: str | None) -> str | None:
    """Clave para reconocer encabezados de columna, sin acentos.

    Es específica de las cabeceras del libro (RF-20): además de normalizar espacios
    y mayúsculas, descarta los diacríticos para que `"Ubicación"` y `"ubicacion"`
    coincidan. No debe usarse para comparar contenido de celdas.
    """
    clave = clave_texto(texto)
    if clave is None:
        return None
    descompuesto = unicodedata.normalize("NFD", clave)
    return "".join(caracter for caracter in descompuesto if not unicodedata.combining(caracter))


def formato_general(valor: float) -> str:
    """Representación «General» de Excel para un número real.

    Usa hasta 15 cifras significativas y no añade ceros finales ni `.0`, de modo
    que `500.0` se convierte en `"500"` y `0.98` en `"0.98"`. Se descarta `str(valor)`
    porque daría `"500.0"` y rompería la literalidad de RF-7. Fuera del rango del
    libro (magnitudes extremas) Python puede recurrir a notación científica.
    """
    if not math.isfinite(valor):
        return str(valor)
    if valor == 0:
        # Evita el "-0" de los ceros negativos.
        return "0"
    return format(valor, f".{_CIFRAS_GENERALES}g")


def decimales_del_formato(formato: str | None) -> int | None:
    """Número de decimales que muestra un formato numérico de celda.

    Devuelve `None` si el formato no es numérico (por ejemplo `"General"`, `"@"`,
    porcentajes, fechas o vacío): en esos casos el texto mostrado es el general.
    Se ignoran los literales entre comillas o corchetes y los rellenos tipo `_).`.
    Los `#` cuentan como decimales posibles, igual que los `0`.
    """
    if formato is None:
        return None

    limpio = _SIN_CORCHETES.sub("", formato)
    limpio = _SIN_COMILLAS.sub("", limpio)
    limpio = _RELLENO.sub("", limpio)
    limpio = _ESCAPE.sub("", limpio).strip()
    if not limpio:
        return None

    # Solo se mira la sección del formato para valores positivos.
    seccion = limpio.split(";", 1)[0].strip().strip("()+- ")
    if not _PATRON_NUMERICO.fullmatch(seccion):
        return None
    if "." not in seccion:
        return 0

    parte_decimal = seccion.split(".", 1)[1]
    return sum(1 for caracter in parte_decimal if caracter in "0#?")


def texto_mostrado(valor: object, formato: str) -> str | None:
    """Texto que muestra Excel para una celda, sin inventar dígitos (RF-7).

    - `None` y las cadenas sin contenido devuelven `None` (valor ausente, RF-3).
    - Las cadenas y otros textos se limpian según RF-8: reemplazo de espacios no
      separables, recorte, colapso de espacios internos y retirada de coma final.
    - Los números reales parten de `formato_general`. Si el formato de la celda fija
      `d` decimales y la representación general tiene menos, se rellenan con ceros
      (`500.0` con `"0.00"` → `"500.00"`); si tiene más, se devuelve la
      representación general **sin redondear** (`0.985` con `"0.00"` → `"0.985"`).
    - Las cadenas y otros textos se limpian según RF-8; números y fechas conservan
      su representación mostrada.
    - Los booleanos se escriben en español (`"VERDADERO"`/`"FALSO"`), coherente con
      el idioma del proyecto y con el libro, que no usa casillas.
    - Las fechas se devuelven en ISO (`"2026-12-14"` o `"2026-12-14 10:30:00"` si
      llevan hora). El libro no las usa hoy, pero así no se lanza una excepción si
      aparecieran en una celda.
    - Cualquier otro tipo se convierte con `str` y se limpia según RF-8; nunca se lanza error.
    """
    if valor is None:
        return None
    if isinstance(valor, bool):
        return "VERDADERO" if valor else "FALSO"
    if isinstance(valor, str):
        return normalizar_espacios(valor)
    if isinstance(valor, int):
        return _aplicar_formato_numerico(str(valor), formato)
    if isinstance(valor, float):
        return _texto_de_float(valor, formato)
    if isinstance(valor, datetime):
        if valor.time() == time(0, 0):
            return valor.date().isoformat()
        return valor.strftime("%Y-%m-%d %H:%M:%S")
    if isinstance(valor, date):
        return valor.isoformat()

    return normalizar_espacios(str(valor))


def _texto_de_float(valor: float, formato: str) -> str:
    """Aplica el formato a la representación general sin redondear (RF-7)."""
    return _aplicar_formato_numerico(formato_general(valor), formato)


def _aplicar_formato_numerico(general: str, formato: str) -> str:
    """Rellena decimales de enteros o reales, sin reescribir ni redondear."""
    decimales = decimales_del_formato(formato)
    if decimales is None or "e" in general.lower():
        return general

    actuales = len(general.split(".", 1)[1]) if "." in general else 0
    if actuales >= decimales:
        return general
    if actuales == 0:
        return f"{general}.{'0' * decimales}"
    return f"{general}{'0' * (decimales - actuales)}"
