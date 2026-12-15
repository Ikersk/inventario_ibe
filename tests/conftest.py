"""Utilidades compartidas por las pruebas: libros de Excel sintéticos.

`crear_libro` escribe un `.xlsx` real en `tmp_path` a partir de una estructura de
hojas y filas. Se reutiliza en las pruebas de lectura, limpieza, validación e
informe para no depender del libro del laboratorio ni modificarlo nunca.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Callable

import pytest
from openpyxl import Workbook


@dataclass(frozen=True)
class CeldaConFormato:
    """Celda sintética con un `number_format` concreto (para probar RF-7)."""

    valor: object
    formato: str


def escribir_libro(ruta: Path, hojas: dict[str, list[list[object]]]) -> Path:
    """Escribe en `ruta` un libro con las hojas y filas indicadas."""
    libro = Workbook()
    libro.remove(libro.active)
    for nombre, filas in hojas.items():
        hoja = libro.create_sheet(nombre)
        for fila in filas:
            hoja.append(
                [celda.valor if isinstance(celda, CeldaConFormato) else celda for celda in fila]
            )
            if any(isinstance(celda, CeldaConFormato) for celda in fila):
                for indice, celda in enumerate(fila, start=1):
                    if isinstance(celda, CeldaConFormato):
                        hoja.cell(row=hoja.max_row, column=indice).number_format = celda.formato
    libro.save(ruta)
    return ruta


@pytest.fixture
def crear_libro(tmp_path: Path) -> Callable[..., Path]:
    """Devuelve una función que escribe un libro sintético en `tmp_path`."""

    def _crear(hojas: dict[str, list[list[object]]], nombre: str = "libro.xlsx") -> Path:
        return escribir_libro(tmp_path / nombre, hojas)

    return _crear
