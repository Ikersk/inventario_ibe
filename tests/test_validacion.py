"""Pruebas de validación, duplicados y ensamblado de `ResultadoCarga` (RF-13 a RF-16)."""

from pathlib import Path

from inventario_ibe.ingesta.excel import LibroCrudo, Celda, leer_libro
from inventario_ibe.ingesta.limpieza import (
    CODIGO_DUPLICADO,
    detectar_duplicados,
    procesar_libro,
)
from inventario_ibe.ingesta.validacion import (
    CODIGO_CONTEO_DISTINTO_REFERENCIA,
    REFERENCIA_POR_HOJA,
    comparar_con_referencia,
    validar_estructura,
)

RUTA_LIBRO_REAL = (
    Path(__file__).resolve().parent.parent / "data" / "inventario lab biofisica ibe.xlsx"
)

CABECERA_SUSTANCIAS = [
    ["Categoría", "Ubicación", "Nombre", "Marca", "Fórmula", "Observaciones"],
    [None, None, None, None, None, None],
]

CABECERA_MESON = [
    [None, "Nombre", "Marca"],
    ["Clasificación", None, None],
]

CABECERA_BIBLIOTECA = [["Libro", "Autor", "Categoría", "Código"]]

CONTEOS_REFERENCIA = {"Estantes": 198, "Nevera": 263, "Mesón 3 central": 32, "Biblioteca": 79}


def _libro(hojas: dict[str, list[list[object]]]) -> LibroCrudo:
    return LibroCrudo(
        hojas={
            nombre: [[Celda(valor=valor, formato="General") for valor in fila] for fila in filas]
            for nombre, filas in hojas.items()
        }
    )


def _celdas(filas: list[list[object]]) -> list[list[Celda]]:
    """Convierte filas de valores crudos en filas de `Celda`, como haría `leer_libro`."""
    return [[Celda(valor=valor, formato="General") for valor in fila] for fila in filas]


def _libro_completo(
    estantes: list[list[object]] | None = None,
    nevera: list[list[object]] | None = None,
    meson: list[list[object]] | None = None,
    biblioteca: list[list[object]] | None = None,
    extra: dict[str, list[list[object]]] | None = None,
) -> LibroCrudo:
    hojas: dict[str, list[list[object]]] = {
        "Estantes ": CABECERA_SUSTANCIAS + list(estantes or []),
        "Nevera ": CABECERA_SUSTANCIAS + list(nevera or []),
        "Mesón 3 central ": CABECERA_MESON + list(meson or []),
        "Biblioteca ": CABECERA_BIBLIOTECA + list(biblioteca or []),
    }
    hojas.update(extra or {})
    return _libro(hojas)


def _avisos_con(resultado, codigo: str) -> list:
    return [aviso for aviso in resultado.avisos if aviso.codigo == codigo]


def test_libro_con_totales_distintos_carga_y_avisa_por_hoja() -> None:
    libro = _libro_completo(
        estantes=[
            ["Ácidos", "Estante 1", "Uno", "Merck"],
            ["Bases", "Estante 1", "Dos", "Merck"],
        ],
        nevera=[["Ácidos", "Tramo 1", "Tres", "Merck"]],
        meson=[["Ácidos", "Cuatro", "Merck"]],
        biblioteca=[["Libro A", "H. Darson", "Biología", "FB-01"]],
    )

    resultado = procesar_libro(libro)

    assert resultado.valido is True
    assert resultado.causa_aborto is None
    assert len(resultado.reactivos) == 4
    assert len(resultado.bibliografia) == 1
    assert resultado.conteos == {"Estantes": 2, "Nevera": 1, "Mesón 3 central": 1, "Biblioteca": 1}
    assert resultado.hojas_ignoradas == []
    assert resultado.hojas_vacias == []
    assert resultado.descartadas == 0

    conteos_avisos = _avisos_con(resultado, CODIGO_CONTEO_DISTINTO_REFERENCIA)
    assert len(conteos_avisos) == 6  # 4 hojas + total de reactivos + total de bibliografía
    assert any(
        aviso.hoja == "Estantes" and "2" in aviso.detalle and "198" in aviso.detalle
        for aviso in conteos_avisos
    )
    assert any(aviso.hoja is None and "493" in aviso.detalle for aviso in conteos_avisos)
    assert all(aviso.fila is None for aviso in conteos_avisos)


def test_libro_solo_con_cabeceras_aborta_sin_registros() -> None:
    resultado = procesar_libro(_libro_completo())

    assert resultado.valido is False
    assert resultado.causa_aborto is not None
    assert "ningún registro válido" in resultado.causa_aborto
    assert resultado.reactivos == []
    assert resultado.bibliografia == []


def test_falta_una_hoja_reconocida_aborta() -> None:
    hojas = {
        "Estantes ": CABECERA_SUSTANCIAS + [["Ácidos", "E1", "Uno", "Merck"]],
        "Mesón 3 central ": CABECERA_MESON,
        "Biblioteca ": CABECERA_BIBLIOTECA,
    }

    resultado = procesar_libro(_libro(hojas))

    assert resultado.valido is False
    assert resultado.causa_aborto is not None
    assert "Nevera" in resultado.causa_aborto
    assert resultado.reactivos == []


def test_falta_la_columna_nombre_aborta() -> None:
    libro = _libro_completo(
        estantes=[["Ácidos", "Estante 1"]],
        biblioteca=[["Libro A"]],
    )
    libro.hojas["Estantes "] = _celdas(
        [
            ["Categoría", "Ubicación", "Marca"],
            [None, None, None],
            ["Ácidos", "Estante 1", "Merck"],
        ]
    )

    resultado = procesar_libro(libro)

    assert resultado.valido is False
    assert resultado.causa_aborto is not None
    assert "Estantes" in resultado.causa_aborto
    assert "Nombre" in resultado.causa_aborto


def test_falta_la_columna_libro_aborta() -> None:
    libro = _libro_completo(estantes=[["Ácidos", "E1", "Uno", "Merck"]])
    libro.hojas["Biblioteca "] = _celdas([["Autor", "Código"], ["H. Darson", "FB-01"]])

    resultado = procesar_libro(libro)

    assert resultado.valido is False
    assert resultado.causa_aborto is not None
    assert "Biblioteca" in resultado.causa_aborto
    assert "Libro" in resultado.causa_aborto


def test_tres_filas_duplicadas_generan_tres_avisos_y_se_conservan() -> None:
    libro = _libro_completo(
        estantes=[
            ["Ácidos", "E1", "Ácido acético", "Merck"],
            ["Ácidos", "E1", "ÁCIDO ACÉTICO", "MERCK"],
            ["Ácidos", "E1", "Ácido  acético ", "merck"],
        ]
    )

    resultado = procesar_libro(libro)

    assert len(resultado.reactivos) == 3
    duplicados = _avisos_con(resultado, CODIGO_DUPLICADO)
    assert len(duplicados) == 3
    assert {aviso.fila for aviso in duplicados} == {3, 4, 5}
    assert all(aviso.hoja == "Estantes" for aviso in duplicados)
    assert all(aviso.detalle for aviso in duplicados)


def test_mismo_nombre_y_marca_en_zonas_distintas_no_es_duplicado() -> None:
    libro = _libro_completo(
        estantes=[["Ácidos", "E1", "Ácido acético", "Merck"]],
        nevera=[["Ácidos", "Tramo 1", "Ácido acético", "Merck"]],
        meson=[["Ácidos", "Ácido acético", "Merck"]],
    )

    resultado = procesar_libro(libro)

    assert _avisos_con(resultado, CODIGO_DUPLICADO) == []


def test_los_conteos_no_cuentan_filas_solo_ubicacion_ni_vacias() -> None:
    libro = _libro_completo(
        estantes=[
            ["", "Estante 1"],
            ["", "Estante 1"],
            [None, None, None, None, None, None],
            ["Ácidos", "Estante 2", "Uno", "Merck"],
        ]
    )

    resultado = procesar_libro(libro)

    assert resultado.valido is True
    assert resultado.conteos["Estantes"] == 1
    assert resultado.descartadas == 0
    assert _avisos_con(resultado, "FILA_SIN_NOMBRE_CON_DATOS") == []


def test_hoja_reconocida_vacia_no_aborta_y_se_informa() -> None:
    libro = _libro_completo(
        estantes=[["Ácidos", "E1", "Uno", "Merck"]],
        nevera=[],
    )
    libro.hojas["Nevera "] = _celdas(CABECERA_SUSTANCIAS)

    resultado = procesar_libro(libro)

    assert resultado.valido is True
    assert "Nevera" in resultado.hojas_vacias
    assert resultado.conteos["Nevera"] == 0
    assert len(resultado.reactivos) == 1
    avisos_hoja_vacia = _avisos_con(resultado, "HOJA_VACIA")
    assert {aviso.hoja for aviso in avisos_hoja_vacia} == {
        "Nevera",
        "Mesón 3 central",
        "Biblioteca",
    }
    assert all(aviso.fila is None for aviso in avisos_hoja_vacia)


def test_hoja_completamente_vacia_sin_cabecera_obligatoria_aborta() -> None:
    libro = _libro_completo(estantes=[["Ácidos", "E1", "Uno", "Merck"]])
    libro.hojas["Estantes "] = []
    libro.hojas["Biblioteca "] = []

    resultado = procesar_libro(libro)

    assert resultado.valido is False
    assert resultado.reactivos == []
    assert resultado.bibliografia == []
    assert resultado.causa_aborto is not None
    assert "Estantes" in resultado.causa_aborto
    assert "Nombre" in resultado.causa_aborto


def test_biblioteca_completamente_vacia_sin_libro_aborta() -> None:
    libro = _libro_completo(estantes=[["Ácidos", "E1", "Uno", "Merck"]])
    libro.hojas["Biblioteca "] = []

    resultado = procesar_libro(libro)

    assert resultado.valido is False
    assert resultado.causa_aborto is not None
    assert "Biblioteca" in resultado.causa_aborto
    assert "Libro" in resultado.causa_aborto


def test_hojas_desconocidas_se_informan_y_no_importan() -> None:
    libro = _libro_completo(
        estantes=[["Ácidos", "E1", "Uno", "Merck"]],
        extra={"Hoja suelta": [["Nombre"], [None], ["Ignorado"]]},
    )

    resultado = procesar_libro(libro)

    assert resultado.hojas_ignoradas == ["Hoja suelta"]
    assert [registro["nombre"] for registro in resultado.reactivos] == ["Uno"]


def test_hojas_que_colisionan_abortan() -> None:
    libro = _libro_completo(estantes=[["Ácidos", "E1", "Uno", "Merck"]])
    libro.hojas["ESTANTES"] = CABECERA_SUSTANCIAS

    resultado = procesar_libro(libro)

    assert resultado.valido is False
    assert resultado.causa_aborto is not None
    assert "varias hojas" in resultado.causa_aborto.lower()
    assert resultado.reactivos == []


def test_validar_estructura_sin_errores() -> None:
    hojas = {
        "Estantes": "Estantes ",
        "Nevera": "Nevera ",
        "Mesón 3 central": "Mesón 3 central ",
        "Biblioteca": "Biblioteca ",
    }
    columnas = {
        "Estantes": {"nombre": 2, "ubicacion": 1},
        "Nevera": {"nombre": 3, "ubicacion": 1},
        "Mesón 3 central": {"nombre": 1, "categoria": 0},
        "Biblioteca": {"titulo": 0},
    }

    assert validar_estructura(hojas, columnas) is None


def test_validar_estructura_ignora_hojas_vacias_y_columnas_opcionales() -> None:
    hojas = {
        "Estantes": "Estantes ",
        "Nevera": "Nevera ",
        "Mesón 3 central": "Mesón 3 central ",
        "Biblioteca": "Biblioteca ",
    }
    columnas = {
        "Estantes": {"nombre": 2},
        "Nevera": {"nombre": 3},
        "Mesón 3 central": {"nombre": 1},
        "Biblioteca": {"titulo": 0},
    }

    assert validar_estructura(hojas, columnas) is None


def test_validar_estructura_detecta_libro_sin_registros() -> None:
    hojas = {
        "Estantes": "Estantes ",
        "Nevera": "Nevera ",
        "Mesón 3 central": "Mesón 3 central ",
        "Biblioteca": "Biblioteca ",
    }
    columnas = {
        "Estantes": {"nombre": 2},
        "Nevera": {"nombre": 3},
        "Mesón 3 central": {"nombre": 1},
        "Biblioteca": {"titulo": 0},
    }

    causa = validar_estructura(hojas, columnas, dict.fromkeys(hojas, 0))

    assert causa is not None
    assert "ningún registro válido" in causa


def test_comparar_con_referencia_sin_diferencias() -> None:
    assert comparar_con_referencia(CONTEOS_REFERENCIA) == []
    assert REFERENCIA_POR_HOJA == CONTEOS_REFERENCIA


def test_comparar_con_referencia_avisa_hoja_y_totales() -> None:
    conteos = {"Estantes": 197, "Nevera": 263, "Mesón 3 central": 32, "Biblioteca": 79}

    avisos = comparar_con_referencia(conteos)

    assert [aviso.hoja for aviso in avisos] == ["Estantes", None]
    assert all(aviso.codigo == CODIGO_CONTEO_DISTINTO_REFERENCIA for aviso in avisos)
    assert "197" in avisos[0].detalle and "198" in avisos[0].detalle
    assert "492" in avisos[1].detalle and "493" in avisos[1].detalle


def test_detectar_duplicados_en_biblioteca() -> None:
    registros = [
        {"titulo": "Libro A", "autor": "Darson", "codigo": "FB-01", "_fila": 2},
        {"titulo": "LIBRO A", "autor": "DARSON", "codigo": "fb-01", "_fila": 5},
        {"titulo": "Libro B", "autor": "Darson", "codigo": "FB-01", "_fila": 7},
    ]

    avisos = detectar_duplicados(registros)

    assert len(avisos) == 2
    assert {aviso.fila for aviso in avisos} == {2, 5}
    assert all(aviso.hoja == "Biblioteca" for aviso in avisos)


def test_detectar_duplicados_no_modifica_los_registros() -> None:
    registros = [
        {"zona": "Estantes", "nombre": "Uno", "marca": "M", "_fila": 3},
        {"zona": "Estantes", "nombre": "Uno", "marca": "M", "_fila": 4},
    ]

    detectar_duplicados(registros)

    assert len(registros) == 2
    assert registros[0]["_fila"] == 3


def test_libro_real_procesa_y_coincide_con_la_referencia() -> None:
    """Solo lectura sobre el libro del laboratorio."""
    resultado = procesar_libro(leer_libro(RUTA_LIBRO_REAL))

    assert resultado.valido is True
    assert resultado.causa_aborto is None
    assert resultado.conteos == CONTEOS_REFERENCIA
    assert len(resultado.reactivos) == 493
    assert len(resultado.bibliografia) == 79
    assert _avisos_con(resultado, CODIGO_CONTEO_DISTINTO_REFERENCIA) == []
    assert resultado.hojas_ignoradas == []
    assert resultado.hojas_vacias == []
    assert all(isinstance(registro["_fila"], int) for registro in resultado.reactivos)

    conocidos = _avisos_con(resultado, "FILA_SIN_NOMBRE_CON_DATOS")
    assert len(conocidos) == 1
    assert conocidos[0].hoja == "Nevera"
    assert conocidos[0].fila == 234
