"""Lectura del libro de Excel, resolución de hojas y cabeceras (RF-1, RF-2, RF-20).

Solo hace E/S de lectura: OpenPyXL, `pathlib` y dataclasses. No conoce la base de
datos, los modelos ni `reflex`, y **no convierte los valores de las celdas**: los
entrega tal cual los da OpenPyXL (`int`, `float`, `str`, `bool`, `datetime` o
`None`) junto con su `number_format`. La conversión a texto mostrado es cosa de
`inventario_ibe.ingesta.texto`.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from itertools import zip_longest
from pathlib import Path
from typing import Iterable, Sequence
from xml.etree.ElementTree import ParseError
from zipfile import BadZipFile

from openpyxl import load_workbook
from openpyxl.utils.exceptions import InvalidFileException

from inventario_ibe.ingesta.texto import clave_columna, texto_normalizado

#: Hojas de sustancias, con su nombre canónico de zona (sin espacios finales).
ZONAS_SUSTANCIAS = ("Estantes", "Nevera", "Mesón 3 central")

#: Hoja del material bibliográfico.
ZONA_BIBLIOTECA = "Biblioteca"

#: Filas de cabecera de las hojas de sustancias (la 2 completa el nombre de columna).
FILAS_CABECERA_SUSTANCIAS = 2

#: Filas de cabecera de la hoja de Biblioteca (solo la primera fila).
FILAS_CABECERA_BIBLIOTECA = 1

#: Alias de encabezado (normalizado con `clave_columna`) → campo del registro.
#:
#: Salen de los encabezados reales del libro: `Fórmula`, `Clasificación`,
#: `volumen (ml)`, `masa (g)`, `nro. de envases`, los cuatro NFPA completos y
#: `Préstamos`. Al comprobarlo, el libro no trae encabezados truncados del tipo
#: «Peligro a la s…», así que no se admiten variantes no observadas. `prestamos`
#: se reconoce solo para poder detectar su presencia: su contenido se ignora
#: (RF-5). Si dos encabezados apuntan al mismo campo, gana el último.
ALIAS_COLUMNAS = {
    "nombre": "nombre",
    "ubicacion": "ubicacion",
    "categoria": "categoria",
    "marca": "marca",
    "formula": "formula",
    "etiqueta": "etiqueta",
    "estado fisico": "estado_fisico",
    "concentracion": "concentracion",
    "volumen (ml)": "volumen",
    "masa (g)": "masa",
    "nro. de envases": "nro_envases",
    "peligro a la salud": "nfpa_salud",
    "riesgo de inflamabilidad": "nfpa_inflamabilidad",
    "riesgo por reactividad": "nfpa_reactividad",
    "peligro especifico": "nfpa_especifico",
    "recipiente": "recipiente",
    "observaciones": "observaciones",
    "clasificacion": "categoria",
    "libro": "titulo",
    "autor": "autor",
    "codigo": "codigo",
    "prestamos": "prestamos",
}

#: Clave normalizada de cada hoja reconocida → nombre canónico.
_CLAVES_ZONAS = {
    clave_columna(zona): zona for zona in (*ZONAS_SUSTANCIAS, ZONA_BIBLIOTECA)
}

#: Valor crudo de una celda, tal como lo entrega OpenPyXL.
ValorCelda = int | float | str | bool | datetime | None


class LibroInvalido(Exception):
    """El fichero no es un libro legible o sus hojas no se pueden resolver."""


@dataclass(frozen=True)
class Celda:
    """Valor crudo de una celda y el formato numérico que muestra Excel."""

    valor: ValorCelda
    formato: str


@dataclass(frozen=True)
class LibroCrudo:
    """Contenido del libro: nombre real de hoja → filas de celdas."""

    hojas: dict[str, list[list[Celda]]]


def leer_libro(ruta: str | Path) -> LibroCrudo:
    """Lee el libro completo en modo normal (no `read_only`) y con `data_only=True`.

    Devuelve los valores tal como están: si una fórmula no tiene valor cacheado,
    la celda llega como `None`. Lanza `LibroInvalido` si el fichero no existe o no
    es un libro de cálculo, en lugar de dejar escapar errores de OpenPyXL.
    """
    camino = Path(ruta)
    try:
        libro = load_workbook(camino, data_only=True)
    except FileNotFoundError as error:
        raise LibroInvalido(f"No existe el libro «{camino}».") from error
    except ParseError as error:
        raise _error_xml_malformado(camino, error) from error
    except (OSError, BadZipFile, InvalidFileException, ValueError) as error:
        raise LibroInvalido(f"«{camino}» no es un libro de cálculo válido.") from error

    try:
        hojas = {
            nombre: [
                [Celda(valor=celda.value, formato=celda.number_format) for celda in fila]
                for fila in libro[nombre].iter_rows()
            ]
            for nombre in libro.sheetnames
        }
    except ParseError as error:
        raise _error_xml_malformado(camino, error) from error
    finally:
        libro.close()

    return LibroCrudo(hojas=hojas)


def _error_xml_malformado(camino: Path, error: ParseError) -> LibroInvalido:
    """Describe en español un XML interno inválido sin propagar el error técnico."""
    linea, columna = error.position
    return LibroInvalido(
        f"El XML interno de «{camino}» está malformado "
        f"(línea {linea}, columna {columna})."
    )


def resolver_hojas(nombres: Iterable[str]) -> dict[str, str | None]:
    """Asocia cada hoja canónica con su nombre real en el libro (o `None`).

    El emparejamiento ignora espacios de los extremos, mayúsculas y acentos (RF-1).
    Las hojas desconocidas no entran en el resultado: quien llame puede listarlas
    para informar de ellas (RF-2). Si dos hojas distintas corresponden a la misma
    zona, el libro es inválido y se avisa en el mensaje.
    """
    encontradas: dict[str, str] = {}
    for nombre in nombres:
        clave = clave_columna(nombre)
        if clave is None or clave not in _CLAVES_ZONAS:
            continue
        anterior = encontradas.get(clave)
        if anterior is not None:
            zona = _CLAVES_ZONAS[clave]
            raise LibroInvalido(
                f"Hay varias hojas para la zona «{zona}»: «{anterior}» y «{nombre}»."
            )
        encontradas[clave] = nombre

    return {
        zona: encontradas.get(clave_columna(zona))
        for zona in (*ZONAS_SUSTANCIAS, ZONA_BIBLIOTECA)
    }


def unir_cabeceras(
    fila1: Sequence[Celda | str | None],
    fila2: Sequence[Celda | str | None],
) -> list[str]:
    """Une dos filas de cabecera columna a columna (RF-20).

    La segunda fila completa el nombre de la columna (por ejemplo `Fórmula` o
    `volumen (ml)`); si está vacía en una columna, vale lo que diga la primera.
    Los nombres se recortan y las columnas sin nombre quedan como `""`. Para una
    cabecera de una sola fila, pásale una segunda fila vacía.
    """
    nombres: list[str] = []
    for celda1, celda2 in zip_longest(fila1, fila2, fillvalue=None):
        segundo = _texto_de_cabecera(celda2)
        primero = _texto_de_cabecera(celda1)
        nombres.append(segundo or primero or "")
    return nombres


def mapa_columnas(cabecera: Sequence[str | None]) -> dict[str, int]:
    """Devuelve campo → índice de columna para los encabezados reconocidos.

    Las columnas desconocidas se ignoran (RF-20). El mapa puede no traer `nombre`
    ni `titulo`; decidir si eso aborta la carga corresponde a la validación (T7).
    """
    mapa: dict[str, int] = {}
    for indice, nombre in enumerate(cabecera):
        clave = clave_columna(nombre)
        if clave is None:
            continue
        campo = ALIAS_COLUMNAS.get(clave)
        if campo is not None:
            mapa[campo] = indice
    return mapa


def _texto_de_cabecera(celda: Celda | str | None) -> str | None:
    """Texto de una celda de cabecera, recortado; `None` si no hay contenido."""
    valor = celda.valor if isinstance(celda, Celda) else celda
    if valor is None:
        return None
    if isinstance(valor, str):
        return texto_normalizado(valor)
    return texto_normalizado(str(valor))
