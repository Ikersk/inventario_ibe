"""Pruebas de la aritmética pura del descuento de consumo (RF-17, RNF-6).

No tocan base de datos ni interfaz: solo `inventario_ibe.gestion.consumo`.
"""

from __future__ import annotations

import ast
import inspect
from pathlib import Path

import pytest

from inventario_ibe.gestion import consumo
from inventario_ibe.gestion.consumo import aplicar_descuento, validar_descuento


@pytest.mark.parametrize(
    ("texto", "esperado"),
    [
        ("2,5", 2.5),
        ("2.5", 2.5),
        ("0.1", 0.1),
        ("1e3", 1000.0),
        ("1E-3", 0.001),
        (" 5 ", 5.0),
    ],
)
def test_validar_descuento_acepta_numeros_validos_mayores_que_cero(
    texto: str, esperado: float
) -> None:
    assert validar_descuento(texto) == pytest.approx(esperado)
    assert isinstance(validar_descuento(texto), float)


@pytest.mark.parametrize(
    "texto",
    ["0", "0,0", "-3", "-0.1", "+2", "abc", "", "   ", None, "1 234", "2 ml", "1e"],
)
def test_validar_descuento_rechaza_cero_negativos_y_no_numericos(texto: object) -> None:
    with pytest.raises(ValueError) as error:
        validar_descuento(texto)
    mensaje = str(error.value)
    assert mensaje
    assert "cantidad" in mensaje.lower() or "número" in mensaje.lower()


def test_aplicar_descuento_resta_exacta_sin_artefactos_de_coma_flotante() -> None:
    assert aplicar_descuento(500.0, 0.1) == 499.9
    assert aplicar_descuento(2.5, 0.1) == 2.4
    assert aplicar_descuento(0.3, 0.1) == 0.2
    assert aplicar_descuento(500.0, 500.0) == 0.0
    assert isinstance(aplicar_descuento(500.0, 0.1), float)


def test_aplicar_descuento_rechaza_exceso_con_la_cantidad_disponible() -> None:
    with pytest.raises(ValueError) as error:
        aplicar_descuento(2.0, 3.0)
    mensaje = str(error.value)
    assert "2" in mensaje
    assert "disponible" in mensaje.lower()
    assert "menor o igual" in mensaje.lower()

    with pytest.raises(ValueError) as error_con_unidad:
        aplicar_descuento(2.5, 3.0, "ml")
    mensaje_unidad = str(error_con_unidad.value)
    assert "2.5" in mensaje_unidad
    assert "ml" in mensaje_unidad
    assert "disponible" in mensaje_unidad.lower()
    assert "menor o igual" in mensaje_unidad.lower()

    with pytest.raises(ValueError) as error_cero:
        aplicar_descuento(0.0, 0.1)
    assert "0" in str(error_cero.value)
    assert "disponible" in str(error_cero.value).lower()
    assert "None" not in str(error_con_unidad.value)


def test_aplicar_descuento_sin_cantidad_definida_no_permite_descontar() -> None:
    with pytest.raises(ValueError) as error:
        aplicar_descuento(None, 1.0)
    mensaje = str(error.value)
    assert "cantidad" in mensaje.lower()
    assert "definida" in mensaje.lower() or "asign" in mensaje.lower()


@pytest.mark.parametrize("descontada", [0.0, -1.0])
def test_aplicar_descuento_rechaza_cantidades_no_positivas(descontada: float) -> None:
    with pytest.raises(ValueError):
        aplicar_descuento(10.0, descontada)


def test_consumo_es_puro_y_usa_decimal() -> None:
    fuente = Path(inspect.getfile(consumo)).read_text(encoding="utf-8")
    assert "Decimal(str(" in fuente
    for prohibido in (
        "import reflex",
        "from reflex",
        "sqlalchemy",
        "inventario_ibe.models",
        "inventario_ibe.db",
        "datetime.now",
        "date.today",
        "time.time",
    ):
        assert prohibido not in fuente
    arbol = ast.parse(fuente)
    for nodo in ast.walk(arbol):
        if isinstance(nodo, ast.ImportFrom) and nodo.module:
            assert not nodo.module.startswith(("reflex", "sqlalchemy"))
