"""Pruebas de lectura del libro, resolución de hojas y cabeceras (RF-1, RF-2, RF-20).

Los mapas de columnas se comprueban con libros sintéticos en `tmp_path` y, además,
con una lectura de solo lectura del libro real del laboratorio.
"""

from dataclasses import FrozenInstanceError
from pathlib import Path

import pytest

from inventario_ibe.ingesta.excel import (
    FILAS_CABECERA_BIBLIOTECA,
    FILAS_CABECERA_SUSTANCIAS,
    Celda,
    LibroCrudo,
    LibroInvalido,
    leer_libro,
    mapa_columnas,
    resolver_hojas,
    unir_cabeceras,
)

RUTA_LIBRO_REAL = (
    Path(__file__).resolve().parent.parent / "data" / "inventario lab biofisica ibe.xlsx"
)

ZONAS = ("Estantes", "Nevera", "Mesón 3 central", "Biblioteca")

CABECERA_ESTANTES_FILA1 = [
    "Categoría",
    "Ubicación ",
    "Nombre",
    "Marca",
    None,
    "Etiqueta",
    "Estado físico",
    "Concentración",
    "Cantidad inicial ",
    None,
    None,
    "NFPA 704",
    None,
    None,
    None,
    "Observaciones",
]

CABECERA_ESTANTES_FILA2 = [
    None,
    None,
    None,
    None,
    "Fórmula",
    None,
    None,
    None,
    "volumen (ml)",
    "masa (g)",
    "nro. de envases",
    "Peligro a la salud",
    "Riesgo de inflamabilidad",
    "Riesgo por reactividad",
    "Peligro específico",
    None,
]

MAPA_ESTANTES = {
    "categoria": 0,
    "ubicacion": 1,
    "nombre": 2,
    "marca": 3,
    "formula": 4,
    "etiqueta": 5,
    "estado_fisico": 6,
    "concentracion": 7,
    "volumen": 8,
    "masa": 9,
    "nro_envases": 10,
    "nfpa_salud": 11,
    "nfpa_inflamabilidad": 12,
    "nfpa_reactividad": 13,
    "nfpa_especifico": 14,
    "observaciones": 15,
}

CABECERA_BIBLIOTECA = ["Libro", "Autor", "Categoría ", "Código", "Préstamos "]


def _hojas_estantes() -> dict[str, list[list[object]]]:
    return {
        "Estantes ": [
            CABECERA_ESTANTES_FILA1,
            CABECERA_ESTANTES_FILA2,
            ["Ácidos", "Estante 1", "Ácido acético", "Merck", "C2H4O2", None, "Líquido", "99%", 500.0, 500.0, "1", "2", "1", "0", "Ninguno", None],
        ]
    }


def test_resolver_hojas_tolera_espacios_finales() -> None:
    nombres = ["Estantes ", "Nevera ", "Biblioteca ", "Mesón 3 central "]

    hojas = resolver_hojas(nombres)

    assert set(hojas) == set(ZONAS)
    assert hojas["Estantes"] == "Estantes "
    assert hojas["Nevera"] == "Nevera "
    assert hojas["Mesón 3 central"] == "Mesón 3 central "
    assert hojas["Biblioteca"] == "Biblioteca "


def test_resolver_hojas_ignora_hojas_desconocidas() -> None:
    hojas = resolver_hojas(["Estantes", "Nevera", "Biblioteca", "Mesón 3 central", "Hoja1", "Datos"])

    assert set(hojas) == set(ZONAS)


def test_resolver_hojas_no_distingue_mayusculas_ni_acentos() -> None:
    hojas = resolver_hojas(["ESTANTES", "nevera", "BIBLIOTECA", "meson 3 central"])

    assert hojas["Estantes"] == "ESTANTES"
    assert hojas["Nevera"] == "nevera"
    assert hojas["Biblioteca"] == "BIBLIOTECA"
    assert hojas["Mesón 3 central"] == "meson 3 central"


def test_resolver_hojas_marca_las_ausentes_como_none() -> None:
    hojas = resolver_hojas(["Nevera"])

    assert hojas["Nevera"] == "Nevera"
    assert hojas["Estantes"] is None
    assert hojas["Mesón 3 central"] is None
    assert hojas["Biblioteca"] is None


def test_resolver_hojas_colision_es_libro_invalido() -> None:
    with pytest.raises(LibroInvalido) as error:
        resolver_hojas(["Estantes", "ESTANTES"])

    mensaje = str(error.value)
    assert "Estantes" in mensaje
    assert "varias hojas" in mensaje.lower()


def test_unir_cabeceras_dos_filas(crear_libro) -> None:  # noqa: ANN001
    libro = leer_libro(crear_libro(_hojas_estantes()))
    filas = libro.hojas["Estantes "]

    cabecera = unir_cabeceras(filas[0], filas[1])

    assert cabecera[0] == "Categoría"
    assert cabecera[1] == "Ubicación"  # sin el espacio final
    assert cabecera[4] == "Fórmula"  # la fila 2 completa la fila 1
    assert cabecera[8] == "volumen (ml)"
    assert cabecera[11] == "Peligro a la salud"
    assert cabecera[15] == "Observaciones"


def test_mapa_columnas_estantes_completo(crear_libro) -> None:  # noqa: ANN001
    libro = leer_libro(crear_libro(_hojas_estantes()))
    filas = libro.hojas["Estantes "]

    mapa = mapa_columnas(unir_cabeceras(filas[0], filas[1]))

    assert mapa == MAPA_ESTANTES


def test_mapa_columnas_biblioteca_una_fila(crear_libro) -> None:  # noqa: ANN001
    libro = leer_libro(
        crear_libro(
            {
                "Biblioteca ": [
                    CABECERA_BIBLIOTECA,
                    ["A Textbook of General Physiology", "H. Darson", "Fisiología ", "FB-01", None],
                ]
            }
        )
    )
    filas = libro.hojas["Biblioteca "]

    mapa = mapa_columnas(unir_cabeceras(filas[0], []))

    assert mapa == {"titulo": 0, "autor": 1, "categoria": 2, "codigo": 3, "prestamos": 4}
    assert FILAS_CABECERA_BIBLIOTECA == 1
    assert filas[FILAS_CABECERA_BIBLIOTECA][0].valor == "A Textbook of General Physiology"


def test_libro_sin_columna_nombre_queda_sin_ese_campo(crear_libro) -> None:  # noqa: ANN001
    libro = leer_libro(
        crear_libro({"Estantes": [["Categoría ", "Ubicación"], [None, None], ["Ácidos", "Estante 1"]]})
    )
    filas = libro.hojas["Estantes"]

    mapa = mapa_columnas(unir_cabeceras(filas[0], filas[1]))

    assert "nombre" not in mapa
    assert mapa == {"categoria": 0, "ubicacion": 1}


def test_libro_sin_columna_libro_queda_sin_titulo(crear_libro) -> None:  # noqa: ANN001
    libro = leer_libro(crear_libro({"Biblioteca": [["Autor", "Código"], ["H. Darson", "FB-01"]]}))
    filas = libro.hojas["Biblioteca"]

    mapa = mapa_columnas(unir_cabeceras(filas[0], []))

    assert "titulo" not in mapa


def test_columnas_desconocidas_se_ignoran(crear_libro) -> None:  # noqa: ANN001
    libro = leer_libro(
        crear_libro(
            {
                "Nevera": [
                    ["Nombre", "Columna rara"],
                    [None, None],
                    ["Ácido", "x"],
                ]
            }
        )
    )
    filas = libro.hojas["Nevera"]

    mapa = mapa_columnas(unir_cabeceras(filas[0], filas[1]))

    assert mapa == {"nombre": 0}


def test_leer_libro_fichero_inexistente(tmp_path: Path) -> None:
    with pytest.raises(LibroInvalido) as error:
        leer_libro(tmp_path / "no_existe.xlsx")

    assert "no existe" in str(error.value).lower()


def test_leer_libro_fichero_que_no_es_libro(tmp_path: Path) -> None:
    falso = tmp_path / "falso.xlsx"
    falso.write_text("esto no es un libro de cálculo", encoding="utf-8")

    with pytest.raises(LibroInvalido) as error:
        leer_libro(falso)

    assert "no es un libro" in str(error.value).lower()


def test_leer_libro_conserva_el_valor_crudo(crear_libro) -> None:  # noqa: ANN001
    # En un `.xlsx` no se distingue `500` de `500.0`: OpenPyXL devuelve `int` si el
    # número es entero. Lo importante es que no se convierta nada a texto.
    ruta = crear_libro({"Datos": [[500, 0.98, "20 ml", True, None, "1L=1,08kg"]]})

    libro = leer_libro(ruta)
    fila = libro.hojas["Datos"][0]

    assert fila[0].valor == 500
    assert isinstance(fila[0].valor, int)
    assert fila[1].valor == 0.98
    assert isinstance(fila[1].valor, float)
    assert fila[2].valor == "20 ml"
    assert fila[3].valor is True
    assert fila[4].valor is None
    assert fila[5].valor == "1L=1,08kg"
    assert all(isinstance(celda, Celda) for celda in fila)
    assert all(celda.formato == "General" for celda in fila)


def test_celda_y_libro_crudo_son_inmutables() -> None:
    celda = Celda(valor="500", formato="General")
    with pytest.raises(FrozenInstanceError):
        celda.valor = "otro"  # type: ignore[misc]

    libro = LibroCrudo(hojas={})
    with pytest.raises(FrozenInstanceError):
        libro.hojas = {}  # type: ignore[misc]


def test_filas_de_cabecera_declaradas() -> None:
    assert FILAS_CABECERA_SUSTANCIAS == 2
    assert FILAS_CABECERA_BIBLIOTECA == 1


def test_libro_real_resuelve_hojas_y_cabeceras() -> None:
    """Solo lectura sobre el libro del laboratorio: ni se modifica ni se copia."""
    libro = leer_libro(RUTA_LIBRO_REAL)

    hojas = resolver_hojas(libro.hojas)

    assert set(hojas) == set(ZONAS)
    for zona in ("Estantes", "Nevera", "Mesón 3 central"):
        nombre_hoja = hojas[zona]
        assert nombre_hoja is not None
        filas = libro.hojas[nombre_hoja]
        mapa = mapa_columnas(unir_cabeceras(filas[0], filas[1]))
        assert {"nombre", "formula", "nfpa_salud", "nfpa_inflamabilidad", "nfpa_reactividad", "nfpa_especifico"} <= set(mapa)

    nombre_biblioteca = hojas["Biblioteca"]
    assert nombre_biblioteca is not None
    filas_biblioteca = libro.hojas[nombre_biblioteca]
    mapa_biblioteca = mapa_columnas(unir_cabeceras(filas_biblioteca[0], []))
    assert {"titulo", "autor", "categoria", "codigo"} <= set(mapa_biblioteca)
