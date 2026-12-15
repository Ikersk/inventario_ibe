"""Pruebas de las funciones puras de texto (RF-7, RF-8).

No tocan base de datos ni ficheros: solo la stdlib y el módulo de texto.
"""

from datetime import date, datetime, time
from decimal import Decimal

import pytest

from inventario_ibe.ingesta.texto import (
    clave_columna,
    clave_texto,
    decimales_del_formato,
    formato_general,
    normalizar_espacios,
    parsear_numero_simple,
    texto_mostrado,
    texto_normalizado,
)


@pytest.mark.parametrize(
    ("valor", "esperado"),
    [
        (500.0, "500"),
        (400.0, "400"),
        (2.0, "2"),
        (0.0, "0"),
        (-0.0, "0"),
        (2015.0, "2015"),
        (0.98, "0.98"),
        (0.5, "0.5"),
        (1.08, "1.08"),
    ],
)
def test_formato_general(valor: float, esperado: str) -> None:
    assert formato_general(valor) == esperado


@pytest.mark.parametrize(
    ("valor", "esperado"),
    [
        (500.0, "500"),
        (400.0, "400"),
        (2.0, "2"),
        (0.0, "0"),
        (2015.0, "2015"),
        (0.98, "0.98"),
    ],
)
def test_texto_mostrado_numeros_generales(valor: float, esperado: str) -> None:
    assert texto_mostrado(valor, "General") == esperado


@pytest.mark.parametrize(
    ("valor", "formato", "esperado"),
    [
        (500.0, "0.00", "500.00"),
        (0.5, "0.000", "0.500"),
        (0.98, "0.000", "0.980"),
        (2.0, "#,##0.0", "2.0"),
        (0.98, "0.00", "0.98"),
        (500.0, "0", "500"),
    ],
)
def test_texto_mostrado_rellena_decimales_del_formato(
    valor: float, formato: str, esperado: str
) -> None:
    assert texto_mostrado(valor, formato) == esperado


@pytest.mark.parametrize(
    ("valor", "formato", "esperado"),
    [
        (0.985, "0.00", "0.985"),
        (0.985, "0.0", "0.985"),
        (1.2345, "0.00", "1.2345"),
    ],
)
def test_texto_mostrado_nunca_redondea(valor: float, formato: str, esperado: str) -> None:
    assert texto_mostrado(valor, formato) == esperado


@pytest.mark.parametrize(
    ("formato", "esperado"),
    [
        ("0.00", 2),
        ("#,##0.0", 1),
        ("0.000", 3),
        ("0", 0),
        ("#,##0", 0),
        ('0.00" kg"', 2),
        ("[$$-409]#,##0.00", 2),
        ("0.0_)", 1),
        ("General", None),
        ("general", None),
        ("@", None),
        ("", None),
        (None, None),
        ("0%", None),
        ("0.0%", None),
        ("dd/mm/yyyy", None),
        ("[$-409]d-mmm-yy", None),
    ],
)
def test_decimales_del_formato(formato: str | None, esperado: int | None) -> None:
    assert decimales_del_formato(formato) == esperado


def test_texto_normalizado_recorta_extremos_sin_tocar_interior() -> None:
    assert texto_normalizado("  Ácido  acético  ") == "Ácido  acético"
    assert texto_normalizado("\xa0Ácido acético\xa0") == "Ácido acético"
    assert texto_normalizado("  Ácido Acético  ") == "Ácido Acético"


def test_normalizar_espacios_colapsa_interiores() -> None:
    assert normalizar_espacios("  Ácido   acético  ") == "Ácido acético"
    assert normalizar_espacios("\xa060 mL") == "60 mL"
    assert normalizar_espacios("60\tmL\n") == "60 mL"


def test_texto_mostrado_recorta_espacio_duro() -> None:
    assert texto_mostrado("\xa060 mL", "General") == "60 mL"
    assert texto_mostrado("  20 ml  ", "General") == "20 ml"


def test_texto_mostrado_aplica_limpieza_tipografica_general() -> None:
    assert texto_mostrado("\xa0  ácido   acético,  ", "General") == "ácido acético"
    assert texto_mostrado("1L=1,08kg,", "General") == "1L=1,08kg"


def test_los_textos_en_blanco_son_ausentes() -> None:
    assert texto_mostrado(None, "General") is None
    assert texto_mostrado("", "General") is None
    assert texto_mostrado("   \xa0 ", "General") is None
    assert texto_normalizado("   ") is None
    assert normalizar_espacios("  \xa0 ") is None
    assert normalizar_espacios(None) is None
    assert texto_normalizado(None) is None


def test_clave_texto_conserva_acentos_y_no_distingue_mayusculas() -> None:
    assert clave_texto("Ácido") == clave_texto("  ácido ")
    assert clave_texto("Ácido") != clave_texto("Acido")
    assert clave_texto("1 C/U") == clave_texto("1   c/u")
    assert clave_texto(None) is None
    assert clave_texto("   ") is None


def test_clave_columna_ignora_diacriticos() -> None:
    assert clave_columna("Ubicación") == clave_columna("ubicacion")
    assert clave_columna(" UBICACIÓN ") == clave_columna("Ubicacion")
    assert clave_columna("Fórmula") == clave_columna("formula")
    assert clave_columna("Mesón 3") == "meson 3"
    assert clave_columna(None) is None
    assert clave_columna("   ") is None


def test_texto_mostrado_booleanos() -> None:
    assert texto_mostrado(True, "General") == "VERDADERO"
    assert texto_mostrado(False, "General") == "FALSO"


def test_texto_mostrado_enteros() -> None:
    assert texto_mostrado(32, "General") == "32"
    assert texto_mostrado(2015, "General") == "2015"


def test_texto_mostrado_aplica_formato_numerico_a_enteros_sin_redondear() -> None:
    assert texto_mostrado(500, "0.00") == "500.00"
    assert texto_mostrado(500, "0") == "500"
    assert texto_mostrado(12345678901234567890, "0.00") == "12345678901234567890.00"


def test_texto_mostrado_fechas_iso() -> None:
    assert texto_mostrado(date(2026, 12, 14), "General") == "2026-12-14"
    assert texto_mostrado(datetime(2026, 12, 14, 10, 30), "General") == "2026-12-14 10:30:00"
    assert texto_mostrado(datetime(2026, 12, 14, 0, 0), "General") == "2026-12-14"


def test_texto_mostrado_otros_tipos_no_lanza() -> None:
    assert texto_mostrado(Decimal("1.10"), "General") == "1.10"
    assert texto_mostrado((1, 2), "General") == "(1, 2)"
    assert texto_mostrado(time(8, 5), "General") == "08:05:00"


@pytest.mark.parametrize(
    ("texto", "unidades", "esperado"),
    [
        ("2", ("ml", ""), (2.0, "")),
        ("1,234 L", ("ml", "L"), (1.234, "L")),
        ("1.234 µL", ("µL",), (1.234, "µL")),
        ("3e3 g", ("g",), (3000.0, "g")),
        ("1E-3 kg", ("kg",), (0.001, "kg")),
        ("2E+2 mg", ("mg",), (200.0, "mg")),
        (" 2,5 mM ", ("mM",), (2.5, "mM")),
    ],
)
def test_parsear_numero_simple_acepta_gramatica_y_unidad(
    texto: str, unidades: tuple[str, ...], esperado: tuple[float, str]
) -> None:
    assert parsear_numero_simple(texto, unidades) == esperado


@pytest.mark.parametrize(
    "texto",
    [
        "+2 ml",
        "-2 ml",
        "1 234 ml",
        "1,234.5 ml",
        "1e ml",
        "1e+ ml",
        "1L=1,08kg",
        "2 cm",
        "١ ml",
    ],
)
def test_parsear_numero_simple_rechaza_formas_fuera_de_gramatica(texto: str) -> None:
    assert parsear_numero_simple(texto, ("ml",)) is None


def test_normalizar_espacios_quita_coma_final_suelta() -> None:
    assert normalizar_espacios("  texto\xa0 final,  ") == "texto final"
