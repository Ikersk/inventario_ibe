"""Pruebas de la detección pura de duplicados del lote (RF-34).

No importan `reflex`, modelos ni base de datos: solo la lógica de
`inventario_ibe.gestion.duplicados`.
"""

from __future__ import annotations

import ast
import inspect
from pathlib import Path

import pytest

from inventario_ibe.gestion import duplicados
from inventario_ibe.gestion.duplicados import (
    clave_biblioteca,
    clave_reactivo,
    detectar_duplicados,
)


def _existente_reactivo(**cambios: object) -> dict[str, object]:
    fila: dict[str, object] = {
        "id": 1,
        "nombre": "Ácido clorhídrico",
        "zona": "Nevera",
        "ubicacion": None,
        "marca": "Sigma",
    }
    fila.update(cambios)
    return fila


def _lote_reactivo(**cambios: object) -> dict[str, object]:
    fila: dict[str, object] = {
        "_fila": 2,
        "nombre": "Ácido clorhídrico",
        "zona": "Nevera",
        "ubicacion": None,
        "marca": "Otra marca",
    }
    fila.update(cambios)
    return fila


def _biblioteca(**cambios: object) -> dict[str, object]:
    fila: dict[str, object] = {
        "_fila": 2,
        "titulo": "Biología celular",
        "autor": "Alberts",
        "codigo": "BC-1",
    }
    fila.update(cambios)
    return fila


def test_claves_normalizan_espacios_y_mayusculas_sin_tildes_no_se_quitan() -> None:
    assert clave_reactivo(
        {"nombre": "  ÁCIDO   clorhídrico ", "zona": " nevera ", "ubicacion": "  "}
    ) == ("ácido clorhídrico", "nevera", None)
    # `clave_texto` conserva las tildes: «Ácido» y «Acido» son distintos.
    assert clave_reactivo(
        {"nombre": "Ácido", "zona": "Nevera", "ubicacion": "Nevera 2"}
    ) != clave_reactivo(
        {"nombre": "Acido", "zona": "Nevera", "ubicacion": "Nevera 2"}
    )
    assert clave_biblioteca(
        {"titulo": " Biología   celular ", "autor": "  ", "codigo": "BC-1 "}
    ) == ("biología celular", None, "bc-1")
    assert clave_biblioteca({}) == (None, None, None)


def test_detectar_duplicados_reactivo_nombre_zona_ubicacion_ausente_y_marca_ignorada() -> None:
    existentes = [
        _existente_reactivo(),  # ubicación ausente
        _existente_reactivo(nombre="Agua", zona="Estantes", ubicacion="Estante 1"),
    ]
    lote = [
        _lote_reactivo(_fila=2, marca="Marca distinta"),  # coincide con existente (ausente)
        _lote_reactivo(
            _fila=3, nombre="Agua", zona="Estantes", ubicacion="Estante 1"
        ),
        _lote_reactivo(
            _fila=4, nombre="Agua", zona="Estantes", ubicacion=None
        ),  # la ausente no coincide con Estante 1
    ]

    encontrados = detectar_duplicados(lote, existentes)

    assert [(d.tipo, d.fila, d.coincide_con_existente) for d in encontrados] == [
        ("reactivo", 2, True),
        ("reactivo", 3, True),
    ]
    assert all(d.repeticiones_en_lote == 1 for d in encontrados)
    assert encontrados[0].nombre == "Ácido clorhídrico"
    assert encontrados[0].clave == ("ácido clorhídrico", "nevera", None)


def test_detectar_duplicados_dentro_del_lote_incluye_todas_las_filas_implicadas() -> None:
    lote = [
        _lote_reactivo(_fila=2, ubicacion=None),
        _lote_reactivo(_fila=3, ubicacion=None),
        _lote_reactivo(_fila=4, ubicacion="Nevera 2"),
    ]

    encontrados = detectar_duplicados(lote)

    assert [(d.fila, d.coincide_con_existente, d.repeticiones_en_lote) for d in encontrados] == [
        (2, False, 2),
        (3, False, 2),
    ]


def test_detectar_duplicados_biblioteca_titulo_autor_codigo_y_ausentes() -> None:
    existentes = [
        _biblioteca(titulo="Libro A", autor=None, codigo="A-1"),
        _biblioteca(_fila=None, titulo="Libro B", autor="Autor", codigo=None),
    ]
    lote = [
        _biblioteca(_fila=2, titulo=" libro a ", autor=None, codigo="a-1"),
        _biblioteca(_fila=3, titulo="Libro A", autor=None, codigo=None),
        _biblioteca(_fila=4, titulo="Libro B", autor="Autor", codigo=None),
        _biblioteca(_fila=5, titulo="Libro C", autor=None, codigo=None),
        _biblioteca(_fila=6, titulo="Libro C", autor=None, codigo=None),
    ]

    encontrados = detectar_duplicados(lote, {"biblioteca": existentes})

    assert [(d.tipo, d.fila, d.coincide_con_existente, d.repeticiones_en_lote) for d in encontrados] == [
        ("biblioteca", 2, True, 1),
        ("biblioteca", 4, True, 1),
        ("biblioteca", 5, False, 2),
        ("biblioteca", 6, False, 2),
    ]
    assert [d.nombre for d in encontrados] == [" libro a ", "Libro B", "Libro C", "Libro C"]


def test_detectar_duplicados_acepta_existentes_agrupados_y_no_muta_entradas() -> None:
    existentes = {
        "reactivos": [_existente_reactivo()],
        "biblioteca": [_biblioteca()],
    }
    lote = [_lote_reactivo(), _biblioteca(_fila=3)]

    copia_lote = [dict(fila) for fila in lote]
    copia_existentes = {
        "reactivos": [dict(fila) for fila in existentes["reactivos"]],
        "biblioteca": [dict(fila) for fila in existentes["biblioteca"]],
    }

    encontrados = detectar_duplicados(lote, existentes)

    assert {d.tipo for d in encontrados} == {"reactivo", "biblioteca"}
    assert lote == copia_lote
    assert existentes == copia_existentes


def test_duplicados_sin_coincidencias_devuelve_lista_vacia() -> None:
    assert detectar_duplicados([_lote_reactivo(nombre="Único")], [_existente_reactivo()]) == []
    assert detectar_duplicados([], [_existente_reactivo()]) == []


def test_duplicados_es_puro_y_sin_dependencias_de_interfaz_ni_bd() -> None:
    fuente = Path(inspect.getfile(duplicados)).read_text(encoding="utf-8")
    for prohibido in (
        "import reflex",
        "from reflex",
        "sqlalchemy",
        "inventario_ibe.models",
        "inventario_ibe.db",
        "inventario_ibe.estado",
        "openpyxl",
    ):
        assert prohibido not in fuente
    arbol = ast.parse(fuente)
    for nodo in ast.walk(arbol):
        if isinstance(nodo, ast.ImportFrom) and nodo.module:
            assert not nodo.module.startswith(("reflex", "sqlalchemy", "openpyxl"))
