"""Pruebas de catálogos abiertos puros y del componente extensible (RF-20 a RF-22).

No importan `reflex` ni componentes: solo `inventario_ibe.gestion.catalogos` y
lectura estática del componente aislado.
"""

from __future__ import annotations

import ast
import inspect
from pathlib import Path

import pytest

from inventario_ibe.gestion import catalogos
from inventario_ibe.gestion.catalogos import (
    SUGERENCIAS_NFPA,
    normalizar_valor_nuevo,
    opciones_catalogo,
    opciones_nfpa,
    resolver_valor,
)

RAIZ = Path(__file__).resolve().parents[1]
COMPONENTE = RAIZ / "inventario_ibe" / "components" / "extensible_select.py"


def test_opciones_catalogo_filtra_vacios_deduplica_y_ordena_alfabeticamente() -> None:
    opciones = opciones_catalogo(
        [
            None,
            "",
            "   ",
            "Nevera ",
            "Estantes",
            "  nevera  ",
            "Bases",
            "Ácidos",
            "Nevera",
        ]
    )
    assert opciones == ["Ácidos", "Bases", "Estantes", "Nevera"]
    assert opciones_catalogo([]) == []
    assert opciones_catalogo([None, "", "  "]) == []


def test_opciones_catalogo_no_pliega_acentos_ni_inventa_equivalencias() -> None:
    # RF-21 solo iguala espacios y mayúsculas; Ácidos y acidos son valores distintos.
    opciones = opciones_catalogo(["Ácidos", "acidos"])
    assert set(opciones) == {"Ácidos", "acidos"}
    assert len(opciones) == 2


def test_opciones_catalogo_preserva_la_grafia_del_primer_valor() -> None:
    assert opciones_catalogo(["Nevera", "NEVERA", "nevera "]) == ["Nevera"]


@pytest.mark.parametrize("texto", ["  Compuestos   orgánicos \t", "Frasco\u00a0de vidrio"])
def test_normalizar_valor_nuevo_recorta_y_colapsa_espacios(texto: str) -> None:
    assert "  " not in normalizar_valor_nuevo(texto)
    assert not normalizar_valor_nuevo(texto).startswith(" ")
    assert not normalizar_valor_nuevo(texto).endswith(" ")
    assert "\u00a0" not in normalizar_valor_nuevo(texto)


def test_normalizar_valor_nuevo_conserva_mayusculas_acentos_y_texto_libre() -> None:
    assert normalizar_valor_nuevo("  Corrosivo  ") == "Corrosivo"
    assert normalizar_valor_nuevo("  biología   celular ") == "biología celular"
    assert normalizar_valor_nuevo("Revista Cienfi") == "Revista Cienfi"


@pytest.mark.parametrize("texto", [None, "", "   ", "\t\n"])
def test_normalizar_valor_nuevo_rechaza_vacio_en_espanol(texto: object) -> None:
    with pytest.raises(ValueError) as error:
        normalizar_valor_nuevo(texto)
    mensaje = str(error.value)
    assert mensaje
    assert "vacío" in mensaje.lower() or "valor" in mensaje.lower()


def test_resolver_valor_usa_el_existente_sin_distinguir_mayusculas() -> None:
    opciones = ["Ácidos", "Nevera", "Frasco"]

    assert resolver_valor(opciones, "  ácidos  ") == "Ácidos"
    assert resolver_valor(opciones, "NEVERA") == "Nevera"
    assert resolver_valor(opciones, " frasco ") == "Frasco"


def test_resolver_valor_devuelve_nuevo_normalizado_sin_duplicar() -> None:
    opciones = ["Ácidos", "Nevera"]

    assert resolver_valor(opciones, "  Bases   fuertes ") == "Bases fuertes"
    # Sin plegado de acentos: «acido» no coincide con «Ácido».
    assert resolver_valor(["Ácido"], "acido") == "acido"


def test_resolver_valor_rechaza_valor_vacio() -> None:
    with pytest.raises(ValueError):
        resolver_valor(["Ácidos"], "   ")


def test_sugerencias_nfpa_y_presentes_se_combinan_sin_duplicar() -> None:
    assert SUGERENCIAS_NFPA == ("OX", "W", "SA")
    assert opciones_nfpa([]) == ["OX", "W", "SA"]
    assert opciones_nfpa(["Corrosivo", " OX ", "sa", "Corrosivo"]) == [
        "OX",
        "W",
        "SA",
        "Corrosivo",
    ]
    assert opciones_nfpa(["Irritante", "Corrosivo"]) == [
        "OX",
        "W",
        "SA",
        "Corrosivo",
        "Irritante",
    ]


def test_opciones_nfpa_conserva_valores_libres_sin_conversion() -> None:
    opciones = opciones_nfpa(["Corrosivo", "Tóxico"])
    assert "Corrosivo" in opciones
    assert "Tóxico" in opciones
    assert opciones.count("Corrosivo") == 1


def test_catalogos_es_puro_y_no_importa_interfaz_ni_bd() -> None:
    fuente = Path(inspect.getfile(catalogos)).read_text(encoding="utf-8")
    assert "clave_orden" in fuente
    assert "clave_texto" in fuente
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


def test_componente_extensible_select_es_aislado_tokenizado_y_accesible() -> None:
    assert COMPONENTE.is_file()
    fuente = COMPONENTE.read_text(encoding="utf-8")
    for fragmento in (
        "+ Agregar nuevo…",
        "var(--tema-",
        "aria-label",
        'role="alert"',
        "focus-visible",
        "2.75rem",
        "var(--tema-altura-control-escritorio, 36px)",
        "Agregar",
    ):
        assert fragmento in fuente, f"Falta {fragmento!r} en extensible_select.py"
    arbol = ast.parse(fuente)
    for nodo in ast.walk(arbol):
        if isinstance(nodo, ast.ImportFrom) and nodo.module:
            assert not nodo.module.startswith("inventario_ibe"), (
                f"extensible_select.py no debe importar {nodo.module}"
            )
        elif isinstance(nodo, ast.Import):
            for alias in nodo.names:
                assert not alias.name.startswith("inventario_ibe"), (
                    f"extensible_select.py no debe importar {alias.name}"
                )
