"""Pruebas puras y de inspección del indicador NFPA 704 (RF-26, RF-27).

No renderizan componentes: prueban las funciones puras del módulo y leen su
código fuente para verificar geometría, tipografía y atributos accesibles.
"""

from __future__ import annotations

import ast
import inspect
from pathlib import Path

import pytest

from inventario_ibe.components import nfpa_badge as modulo
from inventario_ibe.components.nfpa_badge import (
    descripcion_nfpa,
    nfpa_badge,
    texto_especifico_visible,
)

RAIZ = Path(__file__).resolve().parents[1]
ARCHIVO = RAIZ / "inventario_ibe" / "components" / "nfpa_badge.py"


@pytest.mark.parametrize(
    ("valor", "esperado"),
    [
        ("Corrosivo", ("Co", False, "Corrosivo")),
        ("OX", ("OX", False, "OX")),
        ("W", ("W", False, "W")),
        ("A", ("A", False, "A")),
        ("  Corrosivo  ", ("Co", False, "Corrosivo")),
        ("C", ("C", False, "C")),
        ("", ("", True, "")),
        ("   ", ("", True, "")),
        (None, ("", True, "")),
        (123, ("12", False, "123")),
    ],
)
def test_texto_especifico_visible_recorta_a_dos_sin_elipsis(
    valor: object,
    esperado: tuple[str, bool, str],
) -> None:
    assert texto_especifico_visible(valor) == esperado


def test_texto_especifico_visible_no_anade_elipsis() -> None:
    visible, ausente, completo = texto_especifico_visible("Corrosivo")
    assert visible == "Co"
    assert "…" not in visible
    assert ausente is False
    assert completo == "Corrosivo"


@pytest.mark.parametrize(
    ("salud", "inflamabilidad", "reactividad", "especifico", "esperado"),
    [
        (
            1,
            0,
            0,
            "W",
            "Salud: 1 · Inflamabilidad: 0 · Reactividad: 0 · Específico: W",
        ),
        (
            3,
            None,
            0,
            "Corrosivo",
            "Salud: 3 · Inflamabilidad: sin dato · Reactividad: 0 · "
            "Específico: Corrosivo",
        ),
        (
            0,
            0,
            0,
            None,
            "Salud: 0 · Inflamabilidad: 0 · Reactividad: 0",
        ),
        (
            None,
            None,
            None,
            "",
            "Salud: sin dato · Inflamabilidad: sin dato · Reactividad: sin dato",
        ),
        (
            0,
            0,
            0,
            "   ",
            "Salud: 0 · Inflamabilidad: 0 · Reactividad: 0",
        ),
        (
            4,
            2,
            1,
            "Texto completo muy largo",
            "Salud: 4 · Inflamabilidad: 2 · Reactividad: 1 · "
            "Específico: Texto completo muy largo",
        ),
    ],
)
def test_descripcion_nfpa_usa_separador_punto_medio_y_especifico_condicional(
    salud: int | None,
    inflamabilidad: int | None,
    reactividad: int | None,
    especifico: str | None,
    esperado: str,
) -> None:
    assert (
        descripcion_nfpa(salud, inflamabilidad, reactividad, especifico)
        == esperado
    )


def test_descripcion_nfpa_y_tooltip_coinciden_sin_dato_especifico() -> None:
    descripcion = descripcion_nfpa(0, 0, 0, None)
    assert ";" not in descripcion
    assert "Específico" not in descripcion
    assert descripcion == "Salud: 0 · Inflamabilidad: 0 · Reactividad: 0"


def test_nfpa_badge_no_tiene_parametro_compacto() -> None:
    parametros = inspect.signature(nfpa_badge).parameters
    assert "compacto" not in parametros
    assert "class_name" in parametros
    assert "salud" in parametros
    assert "inflamabilidad" in parametros
    assert "reactividad" in parametros
    assert "especifico" in parametros


def test_nfpa_badge_bloques_uniformes_20x20_radio_4_gap_2() -> None:
    fuente = ARCHIVO.read_text(encoding="utf-8")
    for fragmento in (
        '"width": "20px"',
        '"height": "20px"',
        '"min_width": "20px"',
        "var(--tema-radio-nfpa, 4px)",
        "var(--tema-gap-nfpa, 2px)",
        "var(--tema-texto-nivel-4, 12px)",
        "var(--tema-peso-regular, 400)",
        "var(--tema-fuente-mono",
        "JetBrains Mono",
        '"font_size": fuente',
        '"font_weight": "var(--tema-peso-regular, 400)"',
    ):
        assert fragmento in fuente, f"Falta {fragmento!r} en nfpa_badge.py"
    assert "compacto" not in fuente
    assert "1.875rem" not in fuente
    assert "2.25rem" not in fuente
    assert "…" not in fuente


def test_nfpa_badge_tooltip_y_aria_label_usan_la_misma_descripcion() -> None:
    fuente = ARCHIVO.read_text(encoding="utf-8")
    assert "title=descripcion" in fuente
    assert '"aria-label": descripcion' in fuente
    assert "descripcion_nfpa(" in fuente
    assert "texto_especifico_visible(" in fuente
    assert "Específico" in fuente
    assert " · " in fuente
    assert "Salud: " in fuente


def test_nfpa_badge_es_reutilizable_sin_importar_el_proyecto() -> None:
    arbol = ast.parse(ARCHIVO.read_text(encoding="utf-8"))
    for nodo in ast.walk(arbol):
        if isinstance(nodo, ast.Import):
            for alias in nodo.names:
                assert not alias.name.startswith("inventario_ibe")
        elif isinstance(nodo, ast.ImportFrom) and nodo.module:
            assert not nodo.module.startswith("inventario_ibe")
    assert modulo is not None
