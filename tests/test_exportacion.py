"""Pruebas de exportación `.xlsx` en streaming (RF-27 a RF-31, RNF-6).

Usan únicamente libros y directorios temporales; nunca abren el libro original
del laboratorio ni la base de datos real.
"""

from __future__ import annotations

import ast
import inspect
from datetime import datetime, timedelta
from pathlib import Path

import pytest
from openpyxl import load_workbook
from sqlalchemy import select

from inventario_ibe import escritura
from inventario_ibe.consulta.formato import (
    bloques_detalle_reactivo,
    formatear_concentracion,
    formatear_stock,
)
from inventario_ibe.db import crear_motor, fabrica_sesiones, init_db
from inventario_ibe.gestion import exportacion
from inventario_ibe.gestion.bitacora import LIMPIEZA_PROCEDER
from inventario_ibe.gestion.exportacion import (
    ALIAS_COLUMNAS_BIBLIOTECA,
    ALIAS_COLUMNAS_REACTIVOS,
    COLUMNAS_BIBLIOTECA,
    COLUMNAS_HISTORIAL,
    COLUMNAS_REACTIVOS,
    DIRECTORIO_TEMPORALES,
    generar_libro,
    limpiar_temporales,
    ruta_exportacion_nueva,
)
from inventario_ibe.models import HistorialCambio

MOMENTO = datetime(2026, 1, 2, 3, 4, 5)


def _abrir(ruta: Path):
    libro = load_workbook(ruta)
    return libro


def _fila_reactivo(**cambios: object) -> dict[str, object]:
    fila: dict[str, object] = {
        "id": 7,
        "zona": "Nevera",
        "ubicacion": "Nevera 2",
        "categoria": "Ácidos",
        "nombre": "Ácido clorhídrico",
        "marca": "Sigma",
        "formula": "HCl",
        "etiqueta": "N10",
        "estado_fisico": "Líquido",
        "cantidad": 1.08,
        "unidad": "kg",
        "concentracion_valor": 2.5,
        "concentracion_unidad": "mM",
        "recipiente": "Frasco",
        "observaciones": "Nota",
        "nro_envases": 3,
        "nfpa_salud": 3,
        "nfpa_inflamabilidad": 0,
        "nfpa_reactividad": 1,
        "nfpa_especifico": "Corrosivo",
        "stock_minimo": 2.0,
    }
    fila.update(cambios)
    return fila


def test_exportar_reactivos_escribe_encabezados_celdas_numericas_y_ausentes(
    tmp_path: Path,
) -> None:
    ruta = tmp_path / "reactivos.xlsx"
    filas = [
        _fila_reactivo(),
        _fila_reactivo(
            id=8,
            nombre="Reactivo agotado",
            cantidad=0.0,
            stock_minimo=1.0,
            observaciones=None,
            nfpa_salud=None,
            concentracion_valor=None,
            concentracion_unidad="Puro",
        ),
    ]

    generar_libro(filas, COLUMNAS_REACTIVOS, "Reactivos", ruta)

    assert ruta.is_file()
    libro = _abrir(ruta)
    try:
        hoja = libro["Reactivos"]
        encabezados = [celda.value for celda in hoja[1]]
        assert encabezados == [encabezado for _clave, encabezado in COLUMNAS_REACTIVOS]
        assert "Nombre" in encabezados
        assert "Stock mínimo" in encabezados
        assert "Estado de alerta" in encabezados
        assert "Observaciones" in encabezados
        assert "id" not in encabezados
        assert hoja.max_row == 3

        # Conteo exacto de filas y correspondencia campo → celda.
        indices = {
            clave: indice
            for indice, (clave, _encabezado) in enumerate(COLUMNAS_REACTIVOS)
        }

        def celda(numero_fila: int, clave: str):
            return hoja.cell(row=numero_fila, column=indices[clave] + 1).value

        assert celda(2, "nombre") == "Ácido clorhídrico"
        assert celda(2, "cantidad") == 1.08
        assert isinstance(celda(2, "cantidad"), float)
        assert celda(2, "stock_minimo") == 2.0
        assert isinstance(celda(2, "stock_minimo"), (int, float))
        assert not isinstance(celda(2, "stock_minimo"), bool)
        assert celda(2, "nro_envases") == 3
        assert isinstance(celda(2, "nro_envases"), int)
        assert celda(2, "nfpa_salud") == 3
        assert celda(2, "nfpa_inflamabilidad") == 0
        assert celda(2, "nfpa_reactividad") == 1
        assert celda(2, "unidad") == "kg"
        assert celda(2, "concentracion_unidad") == "mM"
        assert celda(2, "estado_alerta") == "Stock bajo"
        assert celda(3, "nombre") == "Reactivo agotado"
        assert celda(3, "estado_alerta") == "Agotado"
        assert celda(3, "cantidad") == 0
        assert celda(3, "observaciones") is None
        assert celda(3, "nfpa_salud") is None
        assert celda(3, "concentracion_valor") is None
        assert celda(3, "concentracion_unidad") == "Puro"
    finally:
        libro.close()


def test_exportar_reactivos_incluye_columnas_de_ficha_mas_stock_y_alerta() -> None:
    claves = [clave for clave, _ in COLUMNAS_REACTIVOS]
    etiquetas_ficha = {etiqueta for etiqueta, _ in bloques_detalle_reactivo({})}
    encabezados = {encabezado for _, encabezado in COLUMNAS_REACTIVOS}

    # Los campos normalizados de la ficha están presentes y además stock/alerta.
    assert {
        "zona",
        "ubicacion",
        "categoria",
        "nombre",
        "marca",
        "formula",
        "etiqueta",
        "estado_fisico",
        "cantidad",
        "unidad",
        "concentracion_valor",
        "concentracion_unidad",
        "recipiente",
        "observaciones",
        "nro_envases",
        "nfpa_salud",
        "nfpa_inflamabilidad",
        "nfpa_reactividad",
        "nfpa_especifico",
        "stock_minimo",
        "estado_alerta",
    } == set(claves)
    assert len(claves) == len(set(claves))
    assert {"Nombre", "Cantidad", "Unidad", "Stock mínimo", "Estado de alerta"} <= encabezados
    assert "Nombre" in etiquetas_ficha


def test_exportar_e_importar_unidades_abiertas_y_ausentes_sin_conversion(
    tmp_path: Path,
) -> None:
    from inventario_ibe.gestion.importacion import leer_lote

    ruta = tmp_path / "unidades.xlsx"
    filas = [
        {
            "nombre": "Reactivo con unidades abiertas",
            "zona": "Nevera",
            "cantidad": 2.5,
            "unidad": "litros",
            "concentracion_valor": 10.0,
            "concentracion_unidad": " mg / mL ",
            "stock_minimo": 1.25,
        },
        {
            "nombre": "Reactivo con micro",
            "zona": "Estantes",
            "cantidad": 0.75,
            "unidad": "µL",
            "concentracion_valor": None,
            "concentracion_unidad": "Puro",
            "stock_minimo": None,
        },
        {
            "nombre": "Reactivo sin unidades",
            "zona": "Estantes",
            "cantidad": 4.0,
            "unidad": None,
            "concentracion_valor": 3.0,
            "concentracion_unidad": None,
            "stock_minimo": 2.0,
        },
    ]
    generar_libro(filas, COLUMNAS_REACTIVOS, "Reactivos", ruta)

    libro = _abrir(ruta)
    try:
        hoja = libro["Reactivos"]
        indices = {
            clave: indice
            for indice, (clave, _encabezado) in enumerate(COLUMNAS_REACTIVOS)
        }

        def celda(numero_fila: int, clave: str):
            return hoja.cell(row=numero_fila, column=indices[clave] + 1).value

        assert celda(2, "unidad") == "litros"
        assert celda(2, "concentracion_unidad") == " mg / mL "
        assert celda(2, "cantidad") == 2.5
        assert isinstance(celda(2, "cantidad"), float)
        assert celda(2, "stock_minimo") == 1.25
        assert celda(3, "unidad") == "µL"
        assert celda(3, "concentracion_unidad") == "Puro"
        assert celda(4, "unidad") is None
        assert celda(4, "concentracion_unidad") is None
    finally:
        libro.close()

    resumen = leer_lote(ruta)
    assert resumen.abortada_causa is None
    assert resumen.avisos == 0
    assert resumen.validas == 3
    abierto, micro, sin_unidades = resumen.registros
    assert abierto["unidad"] == "litros"
    assert abierto["concentracion_unidad"] == "mg / mL"
    assert abierto["cantidad"] == 2.5
    assert abierto["concentracion_valor"] == 10.0
    assert abierto["stock_minimo"] == 1.25
    assert micro["unidad"] == "µL"
    assert micro["concentracion_unidad"] == "Puro"
    assert micro["concentracion_valor"] is None
    assert sin_unidades["unidad"] is None
    assert sin_unidades["concentracion_unidad"] is None
    assert sin_unidades["cantidad"] == 4.0
    assert sin_unidades["concentracion_valor"] == 3.0
    assert sin_unidades["observaciones"] is None

    # La presentación tampoco convierte ni inventa unidades ausentes.
    assert formatear_stock(2.5, "litros", None) == "2.5 litros"
    assert formatear_stock(4.0, None, None) == "4"
    assert formatear_concentracion(10.0, "mg / mL") == "10 mg / mL"
    assert formatear_concentracion(None, None) == "Sin dato"


def test_exportar_biblioteca_escribe_columnas_y_conteos(tmp_path: Path) -> None:
    ruta = tmp_path / "biblioteca.xlsx"
    filas = [
        {
            "id": 4,
            "titulo": "Biología celular",
            "autor": "Alberts",
            "categoria": "Biología celular",
            "codigo": "BC-01",
            "estado_prestamo": "disponible",
        },
        {
            "id": 5,
            "titulo": "Libro sin datos",
            "autor": None,
            "categoria": "",
            "codigo": None,
            "estado_prestamo": "prestado",
        },
    ]

    generar_libro(filas, COLUMNAS_BIBLIOTECA, "Biblioteca", ruta)

    libro = _abrir(ruta)
    try:
        hoja = libro["Biblioteca"]
        assert [c.value for c in hoja[1]] == [
            "Título",
            "Autor",
            "Categoría",
            "Código",
            "Estado de préstamo",
        ]
        assert [c.value for c in hoja[2]] == [
            "Biología celular",
            "Alberts",
            "Biología celular",
            "BC-01",
            "disponible",
        ]
        assert [c.value for c in hoja[3]] == [
            "Libro sin datos",
            None,
            None,
            None,
            "prestado",
        ]
        assert hoja.max_row == 3
    finally:
        libro.close()


def test_exportar_historial_incluye_fecha_hora_y_resumen_completo(tmp_path: Path) -> None:
    ruta = tmp_path / "historial.xlsx"
    filas = [
        {
            "fecha_hora": MOMENTO,
            "responsable": "Ana Pérez",
            "tipo_accion": "creación",
            "tipo_registro": "reactivo",
            "nombre_registro": "Agua destilada",
            "impacto": "Creación el 02/01/2026 03:04:05.",
        },
        {
            "fecha_hora": datetime(2025, 12, 31, 23, 59, 58),
            "responsable": "Beto",
            "tipo_accion": "importación",
            "tipo_registro": None,
            "nombre_registro": None,
            "impacto": "Resumen de importación.",
        },
    ]

    generar_libro(filas, COLUMNAS_HISTORIAL, "Historial de Cambios", ruta)

    libro = _abrir(ruta)
    try:
        hoja = libro["Historial de Cambios"]
        assert [c.value for c in hoja[1]] == [
            encabezado for _clave, encabezado in COLUMNAS_HISTORIAL
        ]
        assert [c.value for c in hoja[2]][:5] == [
            MOMENTO,
            "Ana Pérez",
            "creación",
            "reactivo",
            "Agua destilada",
        ]
        assert hoja.cell(row=2, column=1).value == MOMENTO
        assert hoja.cell(row=3, column=4).value is None
        assert hoja.cell(row=3, column=5).value is None
        assert hoja.max_row == 3
    finally:
        libro.close()


@pytest.mark.parametrize(
    ("entradas", "impacto"),
    [
        (1, "1 entrada eliminada del historial"),
        (3, "3 entradas eliminadas del historial"),
    ],
)
def test_exportar_historial_tras_limpiar_incluye_la_entrada_de_limpieza(
    tmp_path: Path, entradas: int, impacto: str
) -> None:
    """RF-18: exportar justo después de limpiar escribe las seis columnas y la fila."""
    ruta_bd = tmp_path / f"historial_{entradas}.db"
    init_db(ruta_bd)
    motor = crear_motor(ruta_bd)
    momento = datetime(2026, 1, 2, 4, 5, 6)
    try:
        with fabrica_sesiones(motor)() as sesion:
            for indice in range(entradas):
                sesion.add(
                    HistorialCambio(
                        fecha_hora=MOMENTO + timedelta(minutes=indice),
                        responsable="Beto",
                        tipo_accion="creación",
                        tipo_registro="reactivo",
                        nombre_registro=f"Reactivo {indice}",
                        impacto=f"Impacto {indice}",
                    )
                )
            sesion.commit()
        resultado = escritura.limpiar_historial("Ana Pérez", momento, motor=motor)
        assert resultado == {"estado": LIMPIEZA_PROCEDER, "total": entradas}
        with fabrica_sesiones(motor)() as sesion:
            registros = sesion.scalars(select(HistorialCambio)).all()
            assert len(registros) == 1
            filas = [
                {
                    "fecha_hora": registro.fecha_hora,
                    "responsable": registro.responsable,
                    "tipo_accion": registro.tipo_accion,
                    "tipo_registro": registro.tipo_registro,
                    "nombre_registro": registro.nombre_registro,
                    "impacto": registro.impacto,
                }
                for registro in registros
            ]
    finally:
        motor.dispose()

    ruta = tmp_path / f"historial_{entradas}.xlsx"
    generar_libro(filas, COLUMNAS_HISTORIAL, "Historial de Cambios", ruta)

    libro = _abrir(ruta)
    try:
        hoja = libro["Historial de Cambios"]
        assert len(COLUMNAS_HISTORIAL) == 6
        assert [c.value for c in hoja[1]] == [
            encabezado for _clave, encabezado in COLUMNAS_HISTORIAL
        ]
        assert [c.value for c in hoja[1]] == [
            "Fecha y hora",
            "Responsable",
            "Tipo de acción",
            "Tipo de registro",
            "Nombre o título",
            "Impacto",
        ]
        assert hoja.max_row == 2
        assert [c.value for c in hoja[2]] == [
            momento,
            "Ana Pérez",
            "limpieza de historial",
            "historial",
            "Todas las entradas",
            impacto,
        ]
    finally:
        libro.close()


def test_exportar_cero_filas_genera_libro_reabrible_con_encabezados(tmp_path: Path) -> None:
    ruta = tmp_path / "vacio.xlsx"
    generar_libro([], COLUMNAS_REACTIVOS, "Reactivos", ruta)

    libro = _abrir(ruta)
    try:
        hoja = libro["Reactivos"]
        assert hoja.max_row == 1
        assert hoja.max_column == len(COLUMNAS_REACTIVOS)
        assert [c.value for c in hoja[1]] == [
            encabezado for _clave, encabezado in COLUMNAS_REACTIVOS
        ]
        assert list(hoja.iter_rows(min_row=2, values_only=True)) == []
    finally:
        libro.close()


def test_encabezados_son_identicos_a_los_alias_de_importacion() -> None:
    from inventario_ibe.ingesta.texto import clave_columna

    # Los alias que usará la importación se derivan de estas mismas columnas.
    assert set(ALIAS_COLUMNAS_REACTIVOS) == {
        clave_columna(encabezado) for _clave, encabezado in COLUMNAS_REACTIVOS
    }
    assert set(ALIAS_COLUMNAS_BIBLIOTECA) == {
        clave_columna(encabezado) for _clave, encabezado in COLUMNAS_BIBLIOTECA
    }
    for clave, encabezado in COLUMNAS_REACTIVOS:
        assert ALIAS_COLUMNAS_REACTIVOS[clave_columna(encabezado)] == clave
    for clave, encabezado in COLUMNAS_BIBLIOTECA:
        assert ALIAS_COLUMNAS_BIBLIOTECA[clave_columna(encabezado)] == clave
    for clave, encabezado in COLUMNAS_HISTORIAL:
        assert clave_columna(encabezado)
        assert clave
    # Las columnas de reactivos no dependen de los encabezados dobles del libro original.
    assert "volumen (ml)" not in ALIAS_COLUMNAS_REACTIVOS
    assert "masa (g)" not in ALIAS_COLUMNAS_REACTIVOS


def test_ruta_temporal_nueva_es_unica_y_limpiar_elimina_temporales(
    tmp_path: Path,
) -> None:
    directorio = tmp_path / ".temporales"
    primera = ruta_exportacion_nueva("reactivos", MOMENTO, directorio=directorio)
    assert primera.parent == directorio
    assert primera.name.startswith("inventario-reactivos-20260102-030405")
    assert primera.suffix == ".xlsx"
    assert not primera.exists()

    primera.parent.mkdir(parents=True, exist_ok=True)
    primera.write_bytes(b"temporal")
    segunda = ruta_exportacion_nueva("reactivos", MOMENTO, directorio=directorio)
    assert segunda != primera
    segunda.write_bytes(b"temporal")

    assert DIRECTORIO_TEMPORALES == (
        Path(__file__).resolve().parent.parent / "data" / ".temporales"
    )
    assert limpiar_temporales(directorio) == 2
    assert list(directorio.glob("*")) == []


def test_exportacion_es_pura_usa_write_only_y_no_muta_las_filas(tmp_path: Path) -> None:
    ruta = tmp_path / "pureza.xlsx"
    filas = [_fila_reactivo()]
    copia = [dict(filas[0])]
    generar_libro(filas, COLUMNAS_REACTIVOS, "Reactivos", ruta)

    assert filas == copia
    fuente = Path(inspect.getfile(exportacion)).read_text(encoding="utf-8")
    assert "Workbook(write_only=True)" in fuente
    for prohibido in (
        "import reflex",
        "from reflex",
        "sqlalchemy",
        "inventario_ibe.models",
        "inventario_ibe.db",
        "inventario_ibe.estado",
        "datetime.now",
        "date.today",
    ):
        assert prohibido not in fuente
    arbol = ast.parse(fuente)
    for nodo in ast.walk(arbol):
        if isinstance(nodo, ast.ImportFrom) and nodo.module:
            assert not nodo.module.startswith(("reflex", "sqlalchemy"))
    # El generador escribe celdas numéricas como número y no como texto.
    libro = _abrir(ruta)
    try:
        hoja = libro["Reactivos"]
        indice_cantidad = [c for c, _ in COLUMNAS_REACTIVOS].index("cantidad") + 1
        valor = hoja.cell(row=2, column=indice_cantidad).value
        assert isinstance(valor, float)
        assert valor == 1.08
    finally:
        libro.close()


def test_limpiar_temporales_conserva_recientes_y_elimina_antiguos(tmp_path: Path) -> None:
    import os
    from datetime import timedelta

    directorio = tmp_path / ".temporales"
    directorio.mkdir()
    antiguo = directorio / "antiguo.xlsx"
    reciente = directorio / ".reciente.xlsx"
    antiguo.write_bytes(b"antiguo")
    reciente.write_bytes(b"reciente")
    momento = datetime(2026, 1, 2, 3, 4, 5)
    marca_antigua = (momento - timedelta(minutes=30)).timestamp()
    marca_reciente = (momento - timedelta(seconds=30)).timestamp()
    os.utime(antiguo, (marca_antigua, marca_antigua))
    os.utime(reciente, (marca_reciente, marca_reciente))

    assert limpiar_temporales(directorio, momento=momento) == 1
    assert not antiguo.exists()
    assert reciente.exists()


def test_endpoint_exportaciones_restringe_nombres_de_vista(tmp_path: Path, monkeypatch) -> None:
    import asyncio

    from inventario_ibe import inventario_ibe
    from inventario_ibe.gestion import exportacion as exportacion_mod

    monkeypatch.setattr(exportacion_mod, "DIRECTORIO_TEMPORALES", tmp_path)
    (tmp_path / "inventario-reactivos-20260102-030405.xlsx").write_bytes(b"x")
    (tmp_path / "inventario-importacion-20260102-030405.xlsx").write_bytes(b"x")
    (tmp_path / "arbitrario.xlsx").write_bytes(b"x")

    class _Peticion:
        def __init__(self, nombre: str) -> None:
            self.path_params = {"nombre": nombre}

    async def _responder(nombre: str):
        return await inventario_ibe._descargar_exportacion(_Peticion(nombre))

    assert asyncio.run(_responder("inventario-reactivos-20260102-030405.xlsx")).status_code == 200
    for invalido in (
        "inventario-importacion-20260102-030405.xlsx",
        "arbitrario.xlsx",
        "../inventario-reactivos-20260102-030405.xlsx",
        "inventario-otra-20260102-030405.xlsx",
    ):
        assert asyncio.run(_responder(invalido)).status_code in (400, 404), invalido
    assert asyncio.run(_responder("inventario-reactivos-20260102-030406.xlsx")).status_code == 404
