"""Pruebas puras de la gestión de responsables (RF-28, RF-30, RNF-6).

La lógica de nombres de responsable y avisos de eliminación vive separada de la
interfaz y de la base de datos: se prueba sin `reflex`, sin sesiones y sin reloj.
"""

from __future__ import annotations

import ast
import inspect
from pathlib import Path

import pytest

from inventario_ibe.gestion import responsables
from inventario_ibe.gestion.responsables import (
    LONGITUD_MAXIMA_RESPONSABLE,
    LONGITUD_MINIMA_RESPONSABLE,
    ErrorNombreResponsable,
    ErrorNombreResponsableDuplicado,
    clave_responsable,
    mensaje_eliminar_responsable,
    normalizar_nombre_responsable,
    validar_nombre_responsable,
)


def test_constantes_de_longitud_1_a_60() -> None:
    assert LONGITUD_MINIMA_RESPONSABLE == 1
    assert LONGITUD_MAXIMA_RESPONSABLE == 60


def test_normalizar_nombre_colapsa_espacios_y_conserva_grafia() -> None:
    assert normalizar_nombre_responsable("  Ana   Pérez  ") == "Ana Pérez"
    assert normalizar_nombre_responsable("Ana\tPérez\nGómez") == "Ana Pérez Gómez"
    assert normalizar_nombre_responsable("a" * 60) == "a" * 60


@pytest.mark.parametrize("nombre", ["", "   ", "\t\n", None, 123, ["Ana"]])
def test_normalizar_nombre_rechaza_vacios_y_no_texto_en_espanol(nombre: object) -> None:
    with pytest.raises(ErrorNombreResponsable) as error:
        normalizar_nombre_responsable(nombre)
    mensaje = str(error.value)
    assert "responsable" in mensaje.lower()
    assert "vacío" in mensaje.lower()


def test_normalizar_nombre_rechaza_mas_de_60_caracteres() -> None:
    with pytest.raises(ErrorNombreResponsable) as error:
        normalizar_nombre_responsable("a" * 61)
    mensaje = str(error.value)
    assert "responsable" in mensaje.lower()
    assert "60" in mensaje


def test_clave_responsable_normaliza_espacios_y_no_distingue_mayusculas() -> None:
    assert clave_responsable("  Ana   Pérez ") == "ana pérez"
    assert clave_responsable("ANA PÉREZ") == clave_responsable("ana pérez")
    # Las tildes siguen siendo significativas.
    assert clave_responsable("Ana") != clave_responsable("Ána")


def test_validar_nombre_devuelve_normalizado_y_acepta_nombre_nuevo() -> None:
    assert validar_nombre_responsable("  Beto  ", ["Ana Pérez"]) == "Beto"
    assert validar_nombre_responsable("  Beto  ", []) == "Beto"


def test_validar_nombre_rechaza_duplicado_sin_distinguir_mayusculas_ni_espacios() -> None:
    with pytest.raises(ErrorNombreResponsableDuplicado) as error:
        validar_nombre_responsable("  ana   PÉREZ ", ["Ana Pérez", "Beto"])
    mensaje = str(error.value)
    assert "responsable" in mensaje.lower()
    assert "existe" in mensaje.lower()


def test_validar_nombre_ignora_el_propio_nombre_actual_al_renombrar() -> None:
    existentes = ["Ana Pérez", "Beto"]
    # Misma identidad que el nombre actual: se acepta (luego no se escribe).
    assert validar_nombre_responsable("ana pérez", existentes, "Ana Pérez") == "ana pérez"
    assert validar_nombre_responsable("Ana Pérez", existentes, "Ana Pérez") == "Ana Pérez"
    # Otro nombre distinto, si no coincide con nadie, también se acepta.
    assert validar_nombre_responsable("Carla", existentes, "Ana Pérez") == "Carla"
    # Si coincide con otro responsable existente, se rechaza.
    with pytest.raises(ErrorNombreResponsableDuplicado):
        validar_nombre_responsable("Beto", existentes, "Ana Pérez")


def test_validar_nombre_valida_1_a_60_y_vacio() -> None:
    with pytest.raises(ErrorNombreResponsable):
        validar_nombre_responsable("", ["Ana"])
    with pytest.raises(ErrorNombreResponsable):
        validar_nombre_responsable("a" * 61, ["Ana"])


def test_mensaje_eliminar_nombra_al_responsable_sin_avisos() -> None:
    mensaje = mensaje_eliminar_responsable("Ana Pérez", es_activo=False, entradas=0)
    assert "Ana Pérez" in mensaje
    assert "Eliminar" in mensaje
    assert "activo" not in mensaje.lower()
    assert "bitácora" not in mensaje.lower()


def test_mensaje_eliminar_advierte_si_es_el_responsable_activo() -> None:
    mensaje = mensaje_eliminar_responsable("Ana Pérez", es_activo=True, entradas=0)
    assert "Ana Pérez" in mensaje
    assert "activo" in mensaje.lower()
    assert "escrituras" in mensaje.lower()
    assert "bloqueadas" in mensaje.lower()
    assert "elegir otro" in mensaje.lower()


def test_mensaje_eliminar_advierte_entradas_con_singular_y_plural() -> None:
    una = mensaje_eliminar_responsable("Ana Pérez", es_activo=False, entradas=1)
    assert "1 entrada" in una
    assert "conservará su nombre" in una
    assert "conservarán" not in una
    assert "bitácora" in una.lower()

    varias = mensaje_eliminar_responsable("Ana Pérez", es_activo=True, entradas=12)
    assert "12 entradas" in varias
    assert "conservarán su nombre" in varias
    assert "activo" in varias.lower()
    assert "Ana Pérez" in varias


def test_modulo_responsables_es_puro_sin_bd_ni_interfaz() -> None:
    fuente = Path(inspect.getfile(responsables)).read_text(encoding="utf-8")
    for prohibido in (
        "datetime.now",
        "datetime.utcnow",
        "date.today",
        "time.time",
        "import reflex",
        "from reflex",
        "sqlalchemy",
        "inventario_ibe.models",
        "inventario_ibe.db",
        "inventario_ibe.escritura",
        "inventario_ibe.estado",
    ):
        assert prohibido not in fuente
    arbol = ast.parse(fuente)
    for nodo in ast.walk(arbol):
        if isinstance(nodo, ast.ImportFrom) and nodo.module:
            assert not nodo.module.startswith(
                ("reflex", "sqlalchemy", "inventario_ibe")
            )
