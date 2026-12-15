"""Pruebas de la extracción de reactivos (RF-3, RF-4, RF-6, RF-17).

Las pruebas de detalle construyen `LibroCrudo`/`Celda` a mano; al final hay una
lectura de solo lectura del libro real del laboratorio para comprobar los conteos
y las ubicaciones.
"""

from dataclasses import FrozenInstanceError
from pathlib import Path

import pytest

from inventario_ibe.ingesta.excel import (
    FILAS_CABECERA_SUSTANCIAS,
    ZONAS_SUSTANCIAS,
    Celda,
    leer_libro,
    mapa_columnas,
    resolver_hojas,
    unir_cabeceras,
)
from inventario_ibe.ingesta.limpieza import Aviso, ResultadoCarga, extraer_sustancias

RUTA_LIBRO_REAL = (
    Path(__file__).resolve().parent.parent / "data" / "inventario lab biofisica ibe.xlsx"
)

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

MAPA_NEVERA = {
    "categoria": 0,
    "ubicacion": 1,
    "recipiente": 2,
    "nombre": 3,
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

MAPA_MESON = {
    "categoria": 0,
    "nombre": 1,
    "marca": 2,
    "formula": 3,
    "etiqueta": 4,
    "estado_fisico": 5,
    "concentracion": 6,
    "volumen": 7,
    "masa": 8,
    "nro_envases": 9,
    "nfpa_salud": 10,
    "nfpa_inflamabilidad": 11,
    "nfpa_reactividad": 12,
    "nfpa_especifico": 13,
    "observaciones": 14,
}

CAMPOS_REACTIVO = {
    "zona",
    "ubicacion",
    "categoria",
    "nombre",
    "marca",
    "formula",
    "etiqueta",
    "estado_fisico",
    "concentracion",
    "recipiente",
    "observaciones",
    "volumen",
    "masa",
    "nro_envases",
    "nfpa_salud",
    "nfpa_inflamabilidad",
    "nfpa_reactividad",
    "nfpa_especifico",
}

PRIMERA_FILA = FILAS_CABECERA_SUSTANCIAS + 1


def _fila(mapa: dict[str, int], valores: dict[str, object]) -> list[Celda]:
    """Construye una fila de celdas a partir de un mapa y un diccionario de valores."""
    fila = [Celda(valor=None, formato="General") for _ in range(max(mapa.values()) + 1)]
    for campo, valor in valores.items():
        fila[mapa[campo]] = Celda(valor=valor, formato="General")
    return fila


def _solo_ubicaciones(mapa: dict[str, int], ubicaciones: list[str]) -> list[list[Celda]]:
    return [_fila(mapa, {"ubicacion": ubicacion}) for ubicacion in ubicaciones]


def test_doce_filas_solo_ubicacion_fijan_la_ubicacion() -> None:
    filas = _solo_ubicaciones(MAPA_ESTANTES, ["Estante 1"] * 12)
    filas.append(_fila(MAPA_ESTANTES, {"nombre": "Ácido acético"}))
    filas.append(_fila(MAPA_ESTANTES, {"nombre": "Ácido clorhídrico", "marca": "Merck"}))

    registros, avisos = extraer_sustancias(filas, "Estantes", MAPA_ESTANTES, PRIMERA_FILA)

    assert [registro["nombre"] for registro in registros] == [
        "Ácido acético",
        "Ácido clorhídrico",
    ]
    assert all(registro["ubicacion"] == "Estante 1" for registro in registros)
    assert avisos == []


def test_cambio_de_ubicacion_a_mitad_de_la_hoja() -> None:
    filas = [
        _fila(MAPA_ESTANTES, {"ubicacion": "Estante 1"}),
        _fila(MAPA_ESTANTES, {"nombre": "Primero"}),
        _fila(MAPA_ESTANTES, {"ubicacion": "Estante 2"}),
        _fila(MAPA_ESTANTES, {"nombre": "Segundo"}),
    ]

    registros, avisos = extraer_sustancias(filas, "Estantes", MAPA_ESTANTES, PRIMERA_FILA)

    assert [registro["ubicacion"] for registro in registros] == ["Estante 1", "Estante 2"]
    assert avisos == []


def test_fila_sin_nombre_ni_ubicacion_no_altera_la_ubicacion_vigente() -> None:
    filas = [
        _fila(MAPA_ESTANTES, {"ubicacion": "Estante 1"}),
        _fila(MAPA_ESTANTES, {"marca": "Merck"}),
        _fila(MAPA_ESTANTES, {"nombre": "Ácido acético"}),
    ]

    registros, avisos = extraer_sustancias(filas, "Estantes", MAPA_ESTANTES, PRIMERA_FILA)

    assert len(registros) == 1
    assert registros[0]["ubicacion"] == "Estante 1"
    assert [aviso.codigo for aviso in avisos] == ["FILA_SIN_NOMBRE_CON_DATOS"]
    assert avisos[0].fila == PRIMERA_FILA + 1
    assert avisos[0].hoja == "Estantes"


def test_primera_fila_sin_ubicacion_deja_el_registro_sin_ubicacion_y_avisa() -> None:
    filas = [_fila(MAPA_ESTANTES, {"nombre": "Ácido acético"})]

    registros, avisos = extraer_sustancias(filas, "Estantes", MAPA_ESTANTES, PRIMERA_FILA)

    assert registros[0]["ubicacion"] is None
    assert [aviso.codigo for aviso in avisos] == ["SIN_UBICACION"]
    assert avisos[0].fila == PRIMERA_FILA
    assert avisos[0].detalle


def test_meson_3_usa_la_clasificacion_como_categoria_y_no_hereda_ubicacion() -> None:
    filas = [
        _fila(MAPA_MESON, {"categoria": "Ácidos", "nombre": "Ácido clorhídrico", "marca": "Merck"}),
        _fila(MAPA_MESON, {"nombre": "Ácido sulfúrico"}),
    ]

    registros, avisos = extraer_sustancias(filas, "Mesón 3 central", MAPA_MESON, PRIMERA_FILA)

    assert len(registros) == 2
    for registro in registros:
        assert registro["zona"] == "Mesón 3 central"
        assert registro["ubicacion"] == "Mesón 3 central"
    assert registros[0]["categoria"] == "Ácidos"
    assert registros[1]["categoria"] is None
    assert registros[0]["marca"] == "Merck"
    assert avisos == []


def test_fila_sin_nombre_con_otros_datos_avisa_y_no_genera_registro() -> None:
    filas = [
        _fila(MAPA_NEVERA, {"ubicacion": "Lata en la nevera tramo 2", "recipiente": "Lata"}),
        _fila(MAPA_NEVERA, {"ubicacion": "Estante 3", "nombre": "Reactivo"}),
    ]

    registros, avisos = extraer_sustancias(filas, "Nevera", MAPA_NEVERA, PRIMERA_FILA)

    assert [registro["nombre"] for registro in registros] == ["Reactivo"]
    assert len(avisos) == 1
    assert avisos[0].codigo == "FILA_SIN_NOMBRE_CON_DATOS"
    assert avisos[0].fila == PRIMERA_FILA
    assert avisos[0].hoja == "Nevera"


def test_fila_totalmente_vacia_se_ignora_sin_aviso() -> None:
    filas = [
        _fila(MAPA_ESTANTES, {}),
        _fila(MAPA_ESTANTES, {"ubicacion": "  ", "nombre": "   "}),
        _fila(MAPA_ESTANTES, {"ubicacion": "Estante 4", "nombre": "Ácido acético"}),
    ]

    registros, avisos = extraer_sustancias(filas, "Estantes", MAPA_ESTANTES, PRIMERA_FILA)

    assert len(registros) == 1
    assert registros[0]["ubicacion"] == "Estante 4"
    assert avisos == []


def test_fila_con_solo_nombre_es_un_registro_valido() -> None:
    filas = [_fila(MAPA_ESTANTES, {"nombre": "Reactivo"})]

    registros, avisos = extraer_sustancias(filas, "Estantes", MAPA_ESTANTES, PRIMERA_FILA)

    assert len(registros) == 1
    registro = registros[0]
    assert registro["nombre"] == "Reactivo"
    assert registro["marca"] is None
    assert registro["observaciones"] is None
    assert registro["volumen"] is None
    assert avisos[0].codigo == "SIN_UBICACION"


def test_recipiente_solo_aparece_en_nevera() -> None:
    filas_nevera = [_fila(MAPA_NEVERA, {"ubicacion": "Tramo 1", "nombre": "X", "recipiente": "Lata"})]
    filas_estantes = [_fila(MAPA_ESTANTES, {"ubicacion": "Estante 1", "nombre": "X"})]
    filas_meson = [_fila(MAPA_MESON, {"nombre": "X"})]

    nevera, _ = extraer_sustancias(filas_nevera, "Nevera", MAPA_NEVERA, PRIMERA_FILA)
    estantes, _ = extraer_sustancias(filas_estantes, "Estantes", MAPA_ESTANTES, PRIMERA_FILA)
    meson, _ = extraer_sustancias(filas_meson, "Mesón 3 central", MAPA_MESON, PRIMERA_FILA)

    assert nevera[0]["recipiente"] == "Lata"
    assert estantes[0]["recipiente"] is None
    assert meson[0]["recipiente"] is None
    assert meson[0]["marca"] is None


def test_literalidad_de_cantidades_y_nfpa() -> None:
    filas = [
        _fila(
            MAPA_NEVERA,
            {
                "ubicacion": "Tramo 1",
                "nombre": "Reactivo",
                "volumen": "1L=1,08kg",
                "masa": "1 C/U",
                "nro_envases": "1 C/U",
                "nfpa_salud": "2 o 3",
                "nfpa_inflamabilidad": 0,
                "nfpa_reactividad": "1",
                "nfpa_especifico": "OX",
            },
        )
    ]

    registros, _ = extraer_sustancias(filas, "Nevera", MAPA_NEVERA, PRIMERA_FILA)

    registro = registros[0]
    # `_fila` es la clave interna de trazabilidad que T8 debe eliminar al insertar.
    assert set(registro) == CAMPOS_REACTIVO | {"_fila"}
    assert registro["_fila"] == PRIMERA_FILA
    assert registro["volumen"] == "1L=1,08kg"
    assert registro["masa"] == "1 C/U"
    assert registro["nro_envases"] == "1 C/U"
    assert registro["nfpa_salud"] == "2 o 3"
    assert registro["nfpa_inflamabilidad"] == "0"
    assert registro["nfpa_reactividad"] == "1"
    assert registro["nfpa_especifico"] == "OX"


def test_numeros_enteros_se_leen_como_texto_mostrado() -> None:
    filas = [_fila(MAPA_ESTANTES, {"ubicacion": "E1", "nombre": "X", "volumen": 500, "nfpa_salud": 2})]

    registros, _ = extraer_sustancias(filas, "Estantes", MAPA_ESTANTES, PRIMERA_FILA)

    assert registros[0]["volumen"] == "500"
    assert registros[0]["nfpa_salud"] == "2"


def test_zona_desconocida_es_un_error() -> None:
    with pytest.raises(ValueError, match="zona"):
        extraer_sustancias([], "Biblioteca", {}, PRIMERA_FILA)


def test_aviso_es_inmutable() -> None:
    aviso = Aviso(codigo="SIN_UBICACION", hoja="Estantes", fila=3, detalle="detalle")
    with pytest.raises(FrozenInstanceError):
        aviso.codigo = "OTRO"  # type: ignore[misc]


def test_resultado_carga_neutro_e_inmutable() -> None:
    resultado = ResultadoCarga()

    assert resultado.valido is True
    assert resultado.causa_aborto is None
    assert resultado.reactivos == []
    assert resultado.bibliografia == []
    assert resultado.conteos == {}
    assert resultado.avisos == []
    assert resultado.hojas_ignoradas == []
    assert resultado.hojas_vacias == []
    assert resultado.descartadas == 0

    with pytest.raises(FrozenInstanceError):
        resultado.valido = False  # type: ignore[misc]


def test_libro_real_extrae_los_tres_tipos_de_zona() -> None:
    """Solo lectura: extrae las tres hojas de sustancias del libro del laboratorio."""
    libro = leer_libro(RUTA_LIBRO_REAL)
    hojas = resolver_hojas(libro.hojas)
    esperados = {"Estantes": 198, "Nevera": 263, "Mesón 3 central": 32}

    for zona in ZONAS_SUSTANCIAS:
        nombre_hoja = hojas[zona]
        assert nombre_hoja is not None, f"falta la hoja de {zona}"
        filas = libro.hojas[nombre_hoja]
        columnas = mapa_columnas(unir_cabeceras(filas[0], filas[1]))

        registros, avisos = extraer_sustancias(
            filas[FILAS_CABECERA_SUSTANCIAS:], zona, columnas, PRIMERA_FILA
        )

        assert len(registros) == esperados[zona], f"{zona}: {len(registros)} registros"
        assert all(registro["zona"] == zona for registro in registros)
        assert [aviso for aviso in avisos if aviso.codigo == "SIN_UBICACION"] == []
        if zona == "Mesón 3 central":
            assert all(registro["ubicacion"] == "Mesón 3 central" for registro in registros)
        else:
            assert all(registro["ubicacion"] for registro in registros)
