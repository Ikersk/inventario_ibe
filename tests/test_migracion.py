"""Pruebas de la migración idempotente del esquema (RF-38).

Todas las pruebas trabajan sobre bases de datos temporales en `tmp_path`; nunca
abren ni modifican `data/inventario.db`.
"""

from __future__ import annotations

import sqlite3
from datetime import datetime
from pathlib import Path

import pytest
from sqlalchemy import inspect, select
from sqlalchemy.exc import IntegrityError

from inventario_ibe.db import (
    _ESQUEMA_HEREDADO_REACTIVO,
    crear_motor,
    engine,
    fabrica_sesiones,
    init_db,
    migrar_esquema,
    reiniciar_esquema,
)
from inventario_ibe.models import HistorialCambio, Responsable

_BD_HEREDADA_ANTERIOR = """
CREATE TABLE reactivo (
    id INTEGER NOT NULL PRIMARY KEY,
    zona VARCHAR NOT NULL,
    ubicacion VARCHAR,
    categoria VARCHAR,
    nombre VARCHAR NOT NULL,
    marca VARCHAR,
    formula VARCHAR,
    etiqueta VARCHAR,
    estado_fisico VARCHAR,
    concentracion VARCHAR,
    recipiente VARCHAR,
    observaciones VARCHAR,
    volumen VARCHAR,
    masa VARCHAR,
    nro_envases VARCHAR,
    nfpa_salud VARCHAR,
    nfpa_inflamabilidad VARCHAR,
    nfpa_reactividad VARCHAR,
    nfpa_especifico VARCHAR
);
CREATE TABLE material_bibliografico (
    id INTEGER NOT NULL PRIMARY KEY,
    titulo VARCHAR NOT NULL,
    autor VARCHAR,
    categoria VARCHAR,
    codigo VARCHAR,
    estado_prestamo VARCHAR NOT NULL
);
INSERT INTO reactivo (zona, nombre, volumen) VALUES
    ('Estantes', 'Reactivo heredado A', '1L=1,08kg'),
    ('Estantes', 'Reactivo heredado B', '2'),
    ('Nevera', 'Reactivo heredado C', NULL);
INSERT INTO material_bibliografico (titulo, estado_prestamo) VALUES
    ('Libro heredado A', 'disponible'),
    ('Libro heredado B', 'disponible');
"""

_BD_PREVIA_004 = """
CREATE TABLE reactivo (
    id INTEGER NOT NULL PRIMARY KEY,
    zona VARCHAR NOT NULL,
    ubicacion VARCHAR,
    categoria VARCHAR,
    nombre VARCHAR NOT NULL,
    marca VARCHAR,
    formula VARCHAR,
    etiqueta VARCHAR,
    estado_fisico VARCHAR,
    cantidad DOUBLE,
    unidad VARCHAR,
    concentracion_valor DOUBLE,
    concentracion_unidad VARCHAR,
    recipiente VARCHAR,
    observaciones VARCHAR,
    nro_envases INTEGER,
    nfpa_salud INTEGER,
    nfpa_inflamabilidad INTEGER,
    nfpa_reactividad INTEGER,
    nfpa_especifico VARCHAR
);
CREATE TABLE material_bibliografico (
    id INTEGER NOT NULL PRIMARY KEY,
    titulo VARCHAR NOT NULL,
    autor VARCHAR,
    categoria VARCHAR,
    codigo VARCHAR,
    estado_prestamo VARCHAR NOT NULL
);
INSERT INTO reactivo (zona, nombre, cantidad, unidad) VALUES
    ('Estantes', 'Reactivo previo A', 1.5, 'L'),
    ('Nevera', 'Reactivo previo B', 20, 'ml'),
    ('Mesón 3 central', 'Reactivo previo C', NULL, NULL);
INSERT INTO material_bibliografico (titulo, estado_prestamo) VALUES
    ('Libro previo A', 'disponible'),
    ('Libro previo B', 'disponible');
"""


def _escribir_bd_legada(ruta: Path, guion: str) -> None:
    with sqlite3.connect(ruta) as conexion:
        conexion.executescript(guion)


def _crear_legada_anterior(ruta: Path) -> None:
    _escribir_bd_legada(ruta, _BD_HEREDADA_ANTERIOR)


def _crear_legada_previa_004(ruta: Path) -> None:
    _escribir_bd_legada(ruta, _BD_PREVIA_004)


def _tablas(ruta: Path) -> set[str]:
    motor = crear_motor(ruta)
    try:
        with motor.connect() as conexion:
            from sqlalchemy import text

            filas = conexion.execute(
                text(
                    "SELECT name FROM sqlite_master "
                    "WHERE type = 'table' AND name NOT LIKE 'sqlite_%'"
                )
            ).all()
            return {fila[0] for fila in filas}
    finally:
        motor.dispose()


def _columnas(ruta: Path, tabla: str) -> list[tuple[str, str, int, int]]:
    motor = crear_motor(ruta)
    try:
        with motor.connect() as conexion:
            from sqlalchemy import text

            filas = conexion.execute(text(f"PRAGMA table_info({tabla})")).all()
            return [(fila[1], fila[2].upper(), fila[3], fila[5]) for fila in filas]
    finally:
        motor.dispose()


def _conteos(ruta: Path) -> tuple[int, int]:
    motor = crear_motor(ruta)
    try:
        with motor.connect() as conexion:
            from sqlalchemy import text

            reactivos = conexion.execute(text("SELECT COUNT(*) FROM reactivo")).scalar_one()
            bibliografia = conexion.execute(
                text("SELECT COUNT(*) FROM material_bibliografico")
            ).scalar_one()
            return reactivos, bibliografia
    finally:
        motor.dispose()


def _instantanea_esquema(ruta: Path) -> list[tuple[str, str, str | None]]:
    motor = crear_motor(ruta)
    try:
        with motor.connect() as conexion:
            from sqlalchemy import text

            filas = conexion.execute(
                text(
                    "SELECT type, name, sql FROM sqlite_master "
                    "WHERE name NOT LIKE 'sqlite_%' ORDER BY type, name"
                )
            ).all()
            return [(fila[0], fila[1], fila[2]) for fila in filas]
    finally:
        motor.dispose()


def _filas_reactivo(ruta: Path) -> list[tuple]:
    motor = crear_motor(ruta)
    try:
        with motor.connect() as conexion:
            from sqlalchemy import text

            return [tuple(fila) for fila in conexion.execute(text("SELECT * FROM reactivo")).all()]
    finally:
        motor.dispose()


@pytest.mark.parametrize(
    "crear_legada",
    [_crear_legada_anterior, _crear_legada_previa_004],
    ids=["heredada_anterior", "previa_004"],
)
def test_migrar_esquema_conserva_filas_y_crea_columna_y_tablas(
    tmp_path: Path, crear_legada
) -> None:
    ruta = tmp_path / "legada.db"
    crear_legada(ruta)
    assert _conteos(ruta) == (3, 2)

    migrar_esquema(ruta)

    assert _conteos(ruta) == (3, 2)
    assert _tablas(ruta) == {
        "reactivo",
        "material_bibliografico",
        "historial_cambio",
        "responsable",
    }
    columnas = _columnas(ruta, "reactivo")
    assert "stock_minimo" in [nombre for nombre, *_ in columnas]
    tipo_stock = next(tipo for nombre, tipo, *_ in columnas if nombre == "stock_minimo")
    assert tipo_stock in {"REAL", "DOUBLE"}
    motor = crear_motor(ruta)
    try:
        with motor.connect() as conexion:
            from sqlalchemy import text

            valores = conexion.execute(text("SELECT stock_minimo FROM reactivo")).all()
            assert [fila[0] for fila in valores] == [None, None, None]
            assert conexion.execute(
                text("SELECT COUNT(*) FROM historial_cambio")
            ).scalar_one() == 0
            assert conexion.execute(
                text("SELECT COUNT(*) FROM responsable")
            ).scalar_one() == 0
        indices = inspect(motor).get_indexes("historial_cambio")
        assert "ix_historial_fecha_hora" in {indice["name"] for indice in indices}
    finally:
        motor.dispose()


def test_migrar_esquema_es_idempotente(tmp_path: Path) -> None:
    ruta = tmp_path / "legada.db"
    _crear_legada_previa_004(ruta)

    migrar_esquema(ruta)
    esquema_antes = _instantanea_esquema(ruta)
    filas_antes = _filas_reactivo(ruta)

    migrar_esquema(ruta)

    assert _instantanea_esquema(ruta) == esquema_antes
    assert _filas_reactivo(ruta) == filas_antes
    assert _conteos(ruta) == (3, 2)


def test_init_db_invoca_la_migracion_y_conserva_datos(tmp_path: Path) -> None:
    ruta = tmp_path / "legada.db"
    _crear_legada_previa_004(ruta)

    init_db(ruta)

    assert _conteos(ruta) == (3, 2)
    assert _tablas(ruta) == {
        "reactivo",
        "material_bibliografico",
        "historial_cambio",
        "responsable",
    }
    assert "stock_minimo" in [nombre for nombre, *_ in _columnas(ruta, "reactivo")]


@pytest.mark.parametrize(
    "crear_legada",
    [_crear_legada_anterior, _crear_legada_previa_004],
    ids=["heredada_anterior", "previa_004"],
)
def test_reiniciar_esquema_acepta_bd_migrada(tmp_path: Path, crear_legada) -> None:
    ruta = tmp_path / "migrada.db"
    crear_legada(ruta)
    migrar_esquema(ruta)

    reiniciar_esquema(ruta)

    assert _conteos(ruta) == (0, 0)
    assert _tablas(ruta) == {
        "reactivo",
        "material_bibliografico",
        "historial_cambio",
        "responsable",
    }
    assert "stock_minimo" in [nombre for nombre, *_ in _columnas(ruta, "reactivo")]


def test_esquema_heredado_incluye_stock_minimo() -> None:
    assert ("stock_minimo", "REAL", 0, 0) in _ESQUEMA_HEREDADO_REACTIVO


def test_modelos_de_bitacora_y_responsable_persisten(tmp_path: Path) -> None:
    ruta = tmp_path / "gestion.db"
    init_db(ruta)
    motor = engine(ruta)
    fabrica = fabrica_sesiones(motor)
    try:
        with fabrica() as sesion:
            sesion.add(Responsable(nombre="Ana Pérez"))
            sesion.add(
                HistorialCambio(
                    fecha_hora=datetime(2026, 1, 2, 3, 4, 5),
                    responsable="Ana Pérez",
                    tipo_accion="creación",
                    tipo_registro="reactivo",
                    nombre_registro="Agua destilada",
                    impacto="Registro creado",
                )
            )
            sesion.commit()

        with fabrica() as sesion:
            responsable = sesion.scalars(select(Responsable)).one()
            entrada = sesion.scalars(select(HistorialCambio)).one()
            assert responsable.nombre == "Ana Pérez"
            assert entrada.fecha_hora == datetime(2026, 1, 2, 3, 4, 5)
            assert entrada.responsable == "Ana Pérez"
            assert entrada.tipo_accion == "creación"
            assert entrada.tipo_registro == "reactivo"
            assert entrada.nombre_registro == "Agua destilada"
            assert entrada.impacto == "Registro creado"

            sesion.add(Responsable(nombre="Ana Pérez"))
            with pytest.raises(IntegrityError):
                sesion.commit()
            sesion.rollback()
    finally:
        motor.dispose()


def test_esquema_007_no_anade_tablas_ni_columnas(tmp_path: Path) -> None:
    """La spec 007 no cambia el esquema: mismas tablas y columnas de la spec 004."""
    ruta = tmp_path / "esquema_007.db"
    init_db(ruta)

    assert _tablas(ruta) == {
        "reactivo",
        "material_bibliografico",
        "historial_cambio",
        "responsable",
    }
    assert [nombre for nombre, *_ in _columnas(ruta, "reactivo")] == [
        "id",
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
    ]
    assert [nombre for nombre, *_ in _columnas(ruta, "material_bibliografico")] == [
        "id",
        "titulo",
        "autor",
        "categoria",
        "codigo",
        "estado_prestamo",
    ]
    assert [nombre for nombre, *_ in _columnas(ruta, "historial_cambio")] == [
        "id",
        "fecha_hora",
        "responsable",
        "tipo_accion",
        "tipo_registro",
        "nombre_registro",
        "impacto",
    ]
    assert [nombre for nombre, *_ in _columnas(ruta, "responsable")] == [
        "id",
        "nombre",
    ]
