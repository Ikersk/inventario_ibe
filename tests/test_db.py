"""Pruebas del motor SQLite, las sesiones y la creación de tablas (RNF-5).

Todas las pruebas trabajan sobre una base de datos temporal para no tocar
`data/inventario.db`.
"""

from pathlib import Path

from sqlalchemy import text
from sqlalchemy.orm import Session

from inventario_ibe.db import (
    RUTA_BD_POR_DEFECTO,
    SessionLocal,
    crear_motor,
    engine,
    fabrica_sesiones,
    init_db,
    ruta_bd,
)


def test_engine_activa_wal(tmp_path: Path) -> None:
    """`PRAGMA journal_mode` devuelve `wal` sobre una base de datos temporal."""
    motor = crear_motor(tmp_path / "inventario.db")
    try:
        with motor.connect() as conexion:
            modo = conexion.execute(text("PRAGMA journal_mode")).scalar_one()
        assert modo.lower() == "wal"
    finally:
        motor.dispose()


def test_engine_activa_claves_foraneas(tmp_path: Path) -> None:
    motor = crear_motor(tmp_path / "inventario.db")
    try:
        with motor.connect() as conexion:
            activas = conexion.execute(text("PRAGMA foreign_keys")).scalar_one()
        assert activas == 1
    finally:
        motor.dispose()


def test_engine_crea_el_fichero_y_el_directorio(tmp_path: Path) -> None:
    ruta = tmp_path / "sin_crear" / "inventario.db"
    assert not ruta.parent.exists()

    motor = crear_motor(ruta)
    try:
        with motor.begin() as conexion:
            conexion.execute(text("CREATE TABLE ejemplo (valor TEXT)"))
    finally:
        motor.dispose()

    assert ruta.is_file()


def test_los_datos_sobreviven_a_cerrar_y_reabrir(tmp_path: Path) -> None:
    """RNF-5: el inventario persiste en disco al reabrir el motor."""
    ruta = tmp_path / "inventario.db"

    primer_motor = crear_motor(ruta)
    try:
        with primer_motor.begin() as conexion:
            conexion.execute(text("CREATE TABLE ejemplo (valor TEXT)"))
            conexion.execute(
                text("INSERT INTO ejemplo (valor) VALUES (:valor)"),
                {"valor": "1L=1,08kg"},
            )
    finally:
        primer_motor.dispose()

    segundo_motor = crear_motor(ruta)
    try:
        with segundo_motor.connect() as conexion:
            valor = conexion.execute(text("SELECT valor FROM ejemplo")).scalar_one()
            modo = conexion.execute(text("PRAGMA journal_mode")).scalar_one()
        assert valor == "1L=1,08kg"
        assert modo.lower() == "wal"
    finally:
        segundo_motor.dispose()


def test_engine_reutiliza_el_motor_de_cada_ruta(tmp_path: Path) -> None:
    ruta = tmp_path / "inventario.db"
    motor = engine(ruta)
    try:
        assert motor is engine(ruta)
        with motor.connect() as conexion:
            modo = conexion.execute(text("PRAGMA journal_mode")).scalar_one()
        assert modo.lower() == "wal"
    finally:
        motor.dispose()


def test_ruta_bd_por_defecto_apunta_a_data() -> None:
    assert RUTA_BD_POR_DEFECTO.name == "inventario.db"
    assert RUTA_BD_POR_DEFECTO.parent.name == "data"
    assert ruta_bd().parent.is_dir()


def test_session_local_ligada_al_motor_compartido() -> None:
    sesion = SessionLocal()
    try:
        assert sesion.get_bind() is engine()
    finally:
        sesion.close()


def test_fabrica_sesiones_usa_el_motor_indicado(tmp_path: Path) -> None:
    motor = crear_motor(tmp_path / "inventario.db")
    try:
        fabrica = fabrica_sesiones(motor)
        with fabrica() as sesion:
            assert isinstance(sesion, Session)
            assert sesion.execute(text("SELECT 1")).scalar_one() == 1
            assert sesion.get_bind() is motor
    finally:
        motor.dispose()


def test_init_db_no_falla_sobre_una_bd_vacia(tmp_path: Path) -> None:
    """`init_db` funciona sobre una base de datos recién creada (crea las tablas de T2)."""
    init_db(tmp_path / "inventario.db")
