"""Pruebas puras de normalización para búsqueda y orden (RF-19 a RF-21, RF-27).

No importan `reflex`, la base de datos ni la aplicación.
"""

from __future__ import annotations

import pytest

from inventario_ibe.consulta.normalizacion import (
    clave_orden,
    coincide_busqueda,
    normalizar_consulta,
    plegar_texto,
)


@pytest.mark.parametrize(
    ("texto", "esperado"),
    [
        ("Ácido Clorhídrico", "acido clorhidrico"),
        ("ACIDO", "acido"),
        ("acido", "acido"),
        ("Niño", "nino"),
        ("NINO", "nino"),
        ("Ñandú", "nandu"),
        ("  acido   clor ", "acido clor"),
        ("\tÁcido\n  acético\xa0", "acido acetico"),
        ("Ünïcödé", "unicode"),
        ("Mesón 3 central", "meson 3 central"),
        ("", ""),
        ("   ", ""),
    ],
)
def test_plegar_texto_nfkd_minusculas_y_espacios(texto: str, esperado: str) -> None:
    assert plegar_texto(texto) == esperado


@pytest.mark.parametrize(
    ("entrada", "esperado"),
    [
        (None, ""),
        ("", ""),
        ("   \t\n", ""),
        ("  Ácido   Clorhídrico  ", "acido clorhidrico"),
        ("NINO", "nino"),
        ("niño", "nino"),
    ],
)
def test_normalizar_consulta(entrada: str | None, esperado: str) -> None:
    assert normalizar_consulta(entrada) == esperado


@pytest.mark.parametrize(
    ("campos", "consulta", "esperado"),
    [
        (["Ácido Clorhídrico"], "acido", True),
        (["Ácido Clorhídrico"], "Ácido", True),
        (["Ácido Clorhídrico"], "ACIDO", True),
        (["Ácido Clorhídrico"], "clorhidrico", True),
        (["Ácido Clorhídrico"], "clorh", True),
        (["Niño"], "nino", True),
        (["Nino"], "niño", True),
        (["Ñandú"], "nandu", True),
        (["2-Propanol"], "2-prop", True),
        (["HCl"], "hcl", True),
        ([None, "A1-1"], "a1-1", True),
        ([None, None], "acido", False),
        (["Agua"], "acido", False),
    ],
)
def test_coincide_busqueda_es_parcial_y_plegada(
    campos: list[str | None], consulta: str, esperado: bool
) -> None:
    assert coincide_busqueda(campos, consulta) is esperado


def test_coincide_busqueda_acepta_iterables_y_solo_necesita_un_campo() -> None:
    campos = (campo for campo in (None, "HCl", "A1-1"))
    assert coincide_busqueda(campos, "hcl") is True


@pytest.mark.parametrize("consulta", ["", "   ", "\t\n"])
def test_consulta_vacia_no_restringe(consulta: str) -> None:
    assert coincide_busqueda(["Ácido"], consulta) is True
    assert coincide_busqueda([None, ""], consulta) is True
    assert coincide_busqueda([], consulta) is True


def test_clave_orden_pliega_y_trata_ausentes_como_vacio() -> None:
    assert clave_orden(None) == ""
    assert clave_orden("Ácido") == "acido"
    assert clave_orden("Ácido") == clave_orden("acido")
    assert clave_orden("Ñandú") == "nandu"


def test_orden_alfabetico_por_code_point_con_plegado() -> None:
    nombres = ["Ácido", "Agua", "2-Propanol", "Ñandú", "acido"]
    assert sorted(nombres, key=clave_orden) == [
        "2-Propanol",
        "Ácido",
        "acido",
        "Agua",
        "Ñandú",
    ]


def test_empate_de_plegado_es_igual_clave() -> None:
    assert clave_orden("Ácido") == clave_orden("acido") == clave_orden("ACIDO")
