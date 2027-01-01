"""Pruebas de validación pura de formularios de gestión (RF-12, RF-13, RF-23).

No importan `reflex`, modelos ni base de datos: solo las funciones puras de
`inventario_ibe.gestion.validacion`.
"""

from __future__ import annotations

import ast
import inspect
from pathlib import Path

import pytest

from inventario_ibe.gestion import validacion
from inventario_ibe.gestion.validacion import (
    validar_biblioteca,
    validar_reactivo,
)


def _reactivo(**cambios: object) -> dict[str, object]:
    datos: dict[str, object] = {
        "nombre": "Ácido bórico",
        "zona": "Estantes",
        "ubicacion": "Estante 1",
        "categoria": "Ácidos",
        "marca": "Sigma",
        "formula": "H3BO3",
        "etiqueta": "P1",
        "estado_fisico": "Sólido",
        "cantidad": "2,5",
        "unidad": "g",
        "concentracion_valor": "1e3",
        "concentracion_unidad": "mM",
        "recipiente": "Frasco",
        "observaciones": "",
        "nro_envases": "2",
        "nfpa_salud": "2",
        "nfpa_inflamabilidad": "0",
        "nfpa_reactividad": "1",
        "nfpa_especifico": "Corrosivo",
        "stock_minimo": "0,5",
    }
    datos.update(cambios)
    return datos


def test_reactivo_valido_no_produce_errores() -> None:
    assert validar_reactivo(_reactivo()) == {}


@pytest.mark.parametrize("campo", ["nombre", "zona"])
@pytest.mark.parametrize("valor", [None, "", "   "])
def test_reactivo_exige_nombre_y_zona(campo: str, valor: object) -> None:
    errores = validar_reactivo(_reactivo(**{campo: valor}))
    assert campo in errores
    mensaje = errores[campo]
    assert mensaje and campo in mensaje.lower()
    assert "obligatori" in mensaje.lower()


def test_biblioteca_exige_titulo_y_acepta_valido() -> None:
    for valor in (None, "", "   "):
        errores = validar_biblioteca({"titulo": valor})
        assert "titulo" in errores
        assert "obligatorio" in errores["titulo"].lower()
    assert validar_biblioteca({"titulo": "Fisiología general"}) == {}
    assert validar_biblioteca(
        {
            "titulo": "Fisiología general",
            "autor": "A. Autor",
            "categoria": "Biología celular",
            "codigo": "BIO-1",
        }
    ) == {}


@pytest.mark.parametrize(
    ("campo", "valor"),
    [
        ("cantidad", "-3"),
        ("cantidad", "1 234"),
        ("cantidad", "1L=1,08kg"),
        ("cantidad", "2,5 ml"),
        ("stock_minimo", "-3"),
        ("stock_minimo", "1 234"),
        ("stock_minimo", "abc"),
        ("concentracion_valor", "-3"),
        ("concentracion_valor", "1 234"),
        ("concentracion_valor", "2 mM"),
    ],
)
def test_campos_numericos_rechazan_formatos_fuera_de_gramatica(
    campo: str, valor: str
) -> None:
    errores = validar_reactivo(_reactivo(**{campo: valor}))
    assert campo in errores
    assert errores[campo]
    # El error se expone en español y por campo.
    assert campo.split("_")[0] in errores[campo].lower() or "número" in errores[campo].lower()


@pytest.mark.parametrize(
    ("campo", "valor"),
    [
        ("cantidad", "2,5"),
        ("cantidad", "2.5"),
        ("cantidad", "1e3"),
        ("cantidad", "1E-3"),
        ("stock_minimo", "2,5"),
        ("stock_minimo", "1e3"),
        ("concentracion_valor", "2,5"),
        ("concentracion_valor", "1e3"),
    ],
)
def test_campos_numericos_aceptan_gramatica_vigente(campo: str, valor: str) -> None:
    assert validar_reactivo(_reactivo(**{campo: valor})) == {}


@pytest.mark.parametrize("valor", [None, "", "   "])
def test_campos_numericos_opcionales_ausentes_son_validos(valor: object) -> None:
    errores = validar_reactivo(
        _reactivo(
            cantidad=valor,
            unidad=valor,
            concentracion_valor=valor,
            concentracion_unidad=valor,
            stock_minimo=valor,
            nro_envases=valor,
            nfpa_salud=valor,
            nfpa_inflamabilidad=valor,
            nfpa_reactividad=valor,
            estado_fisico=valor,
        )
    )
    assert errores == {}


def test_concentracion_puro_se_permite_sin_valor_pero_no_con_valor() -> None:
    for unidad in ("Puro", " pUrO ", "PURO", "  puro  "):
        assert (
            validar_reactivo(
                _reactivo(concentracion_valor=None, concentracion_unidad=unidad)
            )
            == {}
        )
        assert (
            validar_reactivo(
                _reactivo(concentracion_valor="", concentracion_unidad=unidad)
            )
            == {}
        )

        errores = validar_reactivo(
            _reactivo(concentracion_valor="2,5", concentracion_unidad=unidad)
        )
        assert "concentracion_valor" in errores
        assert "puro" in errores["concentracion_valor"].lower()
        assert "numérico" in errores["concentracion_valor"].lower()


def test_unidad_de_cantidad_puro_no_tiene_regla_especial() -> None:
    assert validar_reactivo(_reactivo(unidad="Puro", cantidad="2,5")) == {}


@pytest.mark.parametrize("valor", ["2.0", "1e3", "-3", "abc", "٢"])
def test_envases_rechaza_lo_que_no_son_digitos_ascii(valor: str) -> None:
    errores = validar_reactivo(_reactivo(nro_envases=valor))
    assert "nro_envases" in errores
    assert "envases" in errores["nro_envases"].lower()


@pytest.mark.parametrize("valor", ["2", "0", "25", 7])
def test_envases_acepta_digitos_ascii(valor: object) -> None:
    assert validar_reactivo(_reactivo(nro_envases=valor)) == {}


@pytest.mark.parametrize("campo", ["nfpa_salud", "nfpa_inflamabilidad", "nfpa_reactividad"])
@pytest.mark.parametrize("valor", ["5", "2.0", "-1", "abc", "03"])
def test_nfpa_rechaza_niveles_fuera_de_cero_a_cuatro(campo: str, valor: str) -> None:
    errores = validar_reactivo(_reactivo(**{campo: valor}))
    assert campo in errores
    assert "nfpa" in errores[campo].lower() or "nivel" in errores[campo].lower()


@pytest.mark.parametrize("valor", ["0", "1", "2", "3", "4", 0, 4])
def test_nfpa_acepta_enteros_de_cero_a_cuatro(valor: object) -> None:
    assert validar_reactivo(_reactivo(nfpa_salud=valor)) == {}


@pytest.mark.parametrize(
    ("campo", "valor"),
    [
        ("unidad", "litros"),
        ("unidad", "ML"),
        ("unidad", "m"),
        ("unidad", "gal"),
        ("unidad", "  g   por   L  "),
        ("concentracion_unidad", "litros"),
        ("concentracion_unidad", "m"),
        ("concentracion_unidad", "mg / L"),
    ],
)
def test_unidades_abiertas_se_aceptan_sin_lista_cerrada(
    campo: str, valor: str
) -> None:
    assert validar_reactivo(_reactivo(**{campo: valor})) == {}


@pytest.mark.parametrize("campo", ["unidad", "concentracion_unidad"])
@pytest.mark.parametrize("valor", [None, "", "   ", "\t \n"])
def test_unidad_ausente_o_solo_espacios_es_valida(
    campo: str, valor: object
) -> None:
    assert validar_reactivo(_reactivo(**{campo: valor})) == {}


@pytest.mark.parametrize("campo", ["unidad", "concentracion_unidad"])
@pytest.mark.parametrize("valor", [123, 1.5, True, False, ["g"], {"u": "g"}])
def test_unidad_no_texto_se_rechaza(campo: str, valor: object) -> None:
    errores = validar_reactivo(_reactivo(**{campo: valor}))
    assert campo in errores
    assert "unidad" in errores[campo].lower()
    assert "texto" in errores[campo].lower()


@pytest.mark.parametrize(
    "valor", [" litros ", "  mg   por   mL  ", "µL", "M", "%", "gal"]
)
def test_validar_unidad_acepta_texto_abierto_normalizado(valor: str) -> None:
    assert validacion.validar_unidad(valor) is None


@pytest.mark.parametrize("valor", [None, "", "   ", "\t"])
def test_validar_unidad_ausente_es_valida(valor: object) -> None:
    assert validacion.validar_unidad(valor) is None


@pytest.mark.parametrize("valor", [0, 2.5, True, [], {}])
def test_validar_unidad_rechaza_no_texto(valor: object) -> None:
    mensaje = validacion.validar_unidad(valor)
    assert mensaje
    assert "unidad" in mensaje.lower()


def test_alias_heredados_de_unidad_delegan_en_validar_unidad() -> None:
    assert validacion.validar_unidad_cantidad("litros") is None
    assert validacion.validar_unidad_concentracion("m") is None
    assert validacion.validar_unidad_cantidad(123) is not None
    assert validacion.validar_unidad_concentracion(123) is not None


@pytest.mark.parametrize(
    ("campo", "valor"),
    [
        ("estado_fisico", "Mezcla"),
        ("estado_fisico", "solido"),
        ("estado_fisico", "gaseoso"),
    ],
)
def test_estado_fisico_fuera_de_lista_canonica_se_rechaza(
    campo: str, valor: str
) -> None:
    errores = validar_reactivo(_reactivo(**{campo: valor}))
    assert campo in errores
    assert "estado" in errores[campo].lower()


@pytest.mark.parametrize("valor", ["Sólido", "Líquido", "Otros", None, ""])
def test_estado_fisico_canonico_o_ausente_es_valido(valor: object) -> None:
    assert validar_reactivo(_reactivo(estado_fisico=valor)) == {}


def test_varios_errores_se_devuelven_por_campo() -> None:
    errores = validar_reactivo(
        _reactivo(
            nombre=" ",
            cantidad="-3",
            nro_envases="2.0",
            nfpa_salud="5",
            stock_minimo="1 234",
        )
    )
    assert set(errores) == {
        "nombre",
        "cantidad",
        "nro_envases",
        "nfpa_salud",
        "stock_minimo",
    }
    assert all(mensaje.strip() for mensaje in errores.values())


def test_validacion_es_pura_y_reutiliza_gramaticas_de_ingesta() -> None:
    fuente = Path(inspect.getfile(validacion)).read_text(encoding="utf-8")
    assert "parsear_numero_simple" in fuente
    assert "parsear_envases" in fuente
    for prohibido in (
        "import reflex",
        "from reflex",
        "sqlalchemy",
        "inventario_ibe.models",
        "inventario_ibe.db",
        "datetime.now",
        "date.today",
    ):
        assert prohibido not in fuente
    arbol = ast.parse(fuente)
    for nodo in ast.walk(arbol):
        if isinstance(nodo, ast.ImportFrom) and nodo.module:
            assert not nodo.module.startswith(("reflex", "sqlalchemy"))
