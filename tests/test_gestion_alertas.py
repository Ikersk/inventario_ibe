"""Pruebas de la lógica pura de alertas de stock y del filtro «Solo stock bajo» (RF-24, RF-26).

No importan `reflex`, modelos ni base de datos: solo funciones puras de
`inventario_ibe.gestion.alertas` y `inventario_ibe.consulta.filtros`.
"""

from __future__ import annotations

import ast
import inspect
from pathlib import Path

import pytest

from inventario_ibe.consulta.filtros import (
    FiltrosReactivos,
    establecer_solo_stock_bajo,
    filtrar_reactivos,
    restablecer_reactivos,
)
from inventario_ibe.gestion import alertas
from inventario_ibe.gestion.alertas import (
    estado_alerta,
    etiqueta_alerta,
    solo_alertas,
)

RAIZ = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize(
    ("cantidad", "stock_minimo", "esperado"),
    [
        (None, None, None),
        (None, 0, None),
        (None, 5, None),
        (0, None, "agotado"),
        (0, 0, "agotado"),
        (0, 5, "agotado"),
        (5, None, None),
        (5, 0, None),
        (5, 5, "stock_bajo"),
        (4.9, 5, "stock_bajo"),
        (5.1, 5, None),
        (0.1, 0.1, "stock_bajo"),
    ],
)
def test_estado_alerta_regla_rf24(
    cantidad: float | None, stock_minimo: float | None, esperado: str | None
) -> None:
    fila = {"cantidad": cantidad, "stock_minimo": stock_minimo}
    assert estado_alerta(fila) == esperado


def test_estado_alerta_ignora_valores_no_numericos_y_booleanos() -> None:
    assert estado_alerta({"cantidad": True, "stock_minimo": 1}) is None
    assert estado_alerta({"cantidad": "0", "stock_minimo": 1}) is None
    assert estado_alerta({"cantidad": 1, "stock_minimo": "5"}) is None
    assert estado_alerta({}) is None


def test_nro_envases_no_influye_en_la_alerta_rf31() -> None:
    for envases in (None, 0, 1, 20, 1000):
        assert (
            estado_alerta(
                {"cantidad": 0, "stock_minimo": None, "nro_envases": envases}
            )
            == "agotado"
        )
        assert (
            estado_alerta(
                {"cantidad": 5, "stock_minimo": 10, "nro_envases": envases}
            )
            == "stock_bajo"
        )
        assert (
            estado_alerta(
                {"cantidad": 16, "stock_minimo": 10, "nro_envases": envases}
            )
            is None
        )
        assert (
            estado_alerta(
                {"cantidad": None, "stock_minimo": 5, "nro_envases": envases}
            )
            is None
        )


def test_etiqueta_alerta_en_espanol() -> None:
    assert etiqueta_alerta("agotado") == "Agotado"
    assert etiqueta_alerta("stock_bajo") == "Stock bajo"
    assert etiqueta_alerta(None) is None
    assert etiqueta_alerta("desconocido") is None


def test_solo_alertas_filtra_conservando_orden() -> None:
    filas = [
        {"id": 1, "nombre": "Sin alerta", "cantidad": 10, "stock_minimo": 5},
        {"id": 2, "nombre": "Agotado", "cantidad": 0, "stock_minimo": None},
        {"id": 3, "nombre": "Stock bajo", "cantidad": 5, "stock_minimo": 5},
        {"id": 4, "nombre": "Sin cantidad", "cantidad": None, "stock_minimo": 5},
    ]
    assert [fila["id"] for fila in solo_alertas(filas)] == [2, 3]


def test_filtro_solo_stock_bajo_es_conjuncion_y_limpiar_lo_apaga() -> None:
    filas = [
        {
            "id": 1,
            "nombre": "Agua",
            "zona": "Nevera",
            "ubicacion": "Nevera 2",
            "cantidad": 0,
            "stock_minimo": None,
            "nfpa_salud": 1,
        },
        {
            "id": 2,
            "nombre": "Ácido",
            "zona": "Estantes",
            "ubicacion": "Estante 1",
            "cantidad": 5,
            "stock_minimo": 5,
            "nfpa_salud": 3,
        },
        {
            "id": 3,
            "nombre": "Base",
            "zona": "Nevera",
            "ubicacion": "Nevera 2",
            "cantidad": 10,
            "stock_minimo": 5,
            "nfpa_salud": 3,
        },
    ]
    filtros = FiltrosReactivos(solo_stock_bajo=True)
    assert [fila["id"] for fila in filtrar_reactivos(filas, filtros)] == [1, 2]

    con_zona = FiltrosReactivos(solo_stock_bajo=True, zona="Nevera")
    assert [fila["id"] for fila in filtrar_reactivos(filas, con_zona)] == [1]

    con_riesgo = FiltrosReactivos(solo_stock_bajo=True, riesgo_alto=True)
    assert [fila["id"] for fila in filtrar_reactivos(filas, con_riesgo)] == [2]

    assert establecer_solo_stock_bajo(filtros, False).solo_stock_bajo is False
    assert restablecer_reactivos().solo_stock_bajo is False


def test_alertas_es_puro_y_los_tokens_existen_en_ambos_modos() -> None:
    fuente = Path(inspect.getfile(alertas)).read_text(encoding="utf-8")
    for prohibido in (
        "import reflex",
        "from reflex",
        "sqlalchemy",
        "inventario_ibe.models",
        "inventario_ibe.db",
        "openpyxl",
    ):
        assert prohibido not in fuente
    arbol = ast.parse(fuente)
    for nodo in ast.walk(arbol):
        if isinstance(nodo, ast.ImportFrom) and nodo.module:
            assert not nodo.module.startswith(("reflex", "sqlalchemy", "openpyxl"))

    from inventario_ibe import tema

    for token in (
        "alerta_ambar_fondo",
        "alerta_ambar_texto",
        "alerta_ambar_borde",
        "alerta_rojo_fondo",
        "alerta_rojo_texto",
        "alerta_rojo_borde",
    ):
        assert token in tema.TOKENS_TEMA
        assert token in tema.PALETA_CLARA
        assert token in tema.PALETA_OSCURA


def test_componente_alerta_stock_es_aislado_y_accesible() -> None:
    archivo = RAIZ / "inventario_ibe" / "components" / "alerta_stock.py"
    assert archivo.is_file()
    fuente = archivo.read_text(encoding="utf-8")
    for fragmento in (
        "var(--tema-",
        "Stock bajo",
        "Agotado",
        "aria-label",
        "role=",
    ):
        assert fragmento in fuente
    arbol = ast.parse(fuente)
    for nodo in ast.walk(arbol):
        if isinstance(nodo, ast.ImportFrom) and nodo.module:
            assert not nodo.module.startswith("inventario_ibe")
        elif isinstance(nodo, ast.Import):
            for alias in nodo.names:
                assert not alias.name.startswith("inventario_ibe")


def test_interruptor_y_paginas_solo_en_reactivos() -> None:
    filtros = (RAIZ / "inventario_ibe" / "components" / "filtros.py").read_text(
        encoding="utf-8"
    )
    assert "def interruptor_solo_stock_bajo" in filtros
    assert "Solo stock bajo" in filtros
    assert "aria-checked" in filtros

    reactivos = (RAIZ / "inventario_ibe" / "paginas" / "reactivos.py").read_text(
        encoding="utf-8"
    )
    assert "Solo stock bajo" in reactivos
    assert "grupo_interruptores" in reactivos
    assert "alerta_stock" in reactivos
    # La columna Stock (con la alerta) sigue visible en móvil (RNF-3, RF-25).
    assert 'clave="stock"' in reactivos
    assert 'etiqueta="Stock", prioritaria_movil=True' in reactivos

    biblioteca = (RAIZ / "inventario_ibe" / "paginas" / "biblioteca.py").read_text(
        encoding="utf-8"
    )
    assert "Solo stock bajo" not in biblioteca
    assert "interruptor_solo_stock_bajo" not in biblioteca

    ficha = (RAIZ / "inventario_ibe" / "components" / "ficha_detalle.py").read_text(
        encoding="utf-8"
    )
    assert "alerta_stock" in ficha
    assert "alerta" in ficha
