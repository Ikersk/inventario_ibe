"""Pruebas del motor SQLite, las sesiones y la creación de tablas (RNF-5).

Todas las pruebas trabajan sobre una base de datos temporal para no tocar
`data/inventario.db`.
"""

import os
import subprocess
import sys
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


def test_ruta_bd_por_defecto_respeta_variable_entorno(tmp_path: Path) -> None:
    ruta = tmp_path / "bd_entorno.db"
    entorno = {**os.environ, "INVENTARIO_BD": str(ruta)}
    resultado = subprocess.run(
        [
            sys.executable,
            "-c",
            "from inventario_ibe.db import RUTA_BD_POR_DEFECTO; "
            "print(RUTA_BD_POR_DEFECTO)",
        ],
        cwd=Path(__file__).resolve().parent.parent,
        env=entorno,
        capture_output=True,
        text=True,
        check=True,
    )
    assert resultado.stdout.strip() == str(ruta)


def test_rxconfig_excluye_data_del_hot_reload_definido() -> None:
    fuente = (Path(__file__).resolve().parent.parent / "rxconfig.py").read_text(
        encoding="utf-8"
    )
    for fragmento in (
        "REFLEX_HOT_RELOAD_EXCLUDE_PATHS",
        "os.environ.setdefault",
        "os.pathsep",
        '"data"',
        '"specs"',
        '"tests"',
        '"docs"',
        '"scripts"',
    ):
        assert fragmento in fuente, f"Falta {fragmento!r} en rxconfig.py"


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


def _crear_bd_heredada(ruta: Path) -> None:
    """Construye el esquema heredado inspeccionado sin usar la metadata ORM actual."""
    import sqlite3

    with sqlite3.connect(ruta) as conexion:
        conexion.executescript(
            """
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
            INSERT INTO reactivo (zona, nombre, volumen) VALUES ('Estantes', 'Reactivo heredado', '1L=1,08kg');
            INSERT INTO material_bibliografico (titulo, estado_prestamo)
                VALUES ('Libro heredado', 'disponible');
            """
        )


def _esquema_tabla(conexion, tabla: str) -> list[tuple[str, str, int, int]]:
    filas = conexion.execute(text(f"PRAGMA table_info({tabla})")).all()
    return [(fila[1], fila[2], fila[3], fila[5]) for fila in filas]


def _esquema_bibliografico_esperado() -> list[tuple[str, str, int, int]]:
    return [
        ("id", "INTEGER", 1, 1),
        ("titulo", "VARCHAR", 1, 0),
        ("autor", "VARCHAR", 0, 0),
        ("categoria", "VARCHAR", 0, 0),
        ("codigo", "VARCHAR", 0, 0),
        ("estado_prestamo", "VARCHAR", 1, 0),
    ]


def _esquema_reactivo_objetivo_esperado() -> list[tuple[str, str, int, int]]:
    return [
        ("id", "INTEGER", 1, 1),
        ("zona", "VARCHAR", 1, 0),
        ("ubicacion", "VARCHAR", 0, 0),
        ("categoria", "VARCHAR", 0, 0),
        ("nombre", "VARCHAR", 1, 0),
        ("marca", "VARCHAR", 0, 0),
        ("formula", "VARCHAR", 0, 0),
        ("etiqueta", "VARCHAR", 0, 0),
        ("estado_fisico", "VARCHAR", 0, 0),
        ("cantidad", "DOUBLE", 0, 0),
        ("unidad", "VARCHAR", 0, 0),
        ("concentracion_valor", "DOUBLE", 0, 0),
        ("concentracion_unidad", "VARCHAR", 0, 0),
        ("recipiente", "VARCHAR", 0, 0),
        ("observaciones", "VARCHAR", 0, 0),
        ("nro_envases", "INTEGER", 0, 0),
        ("nfpa_salud", "INTEGER", 0, 0),
        ("nfpa_inflamabilidad", "INTEGER", 0, 0),
        ("nfpa_reactividad", "INTEGER", 0, 0),
        ("nfpa_especifico", "VARCHAR", 0, 0),
        ("stock_minimo", "DOUBLE", 0, 0),
    ]


def test_reinicio_explicito_aplica_esquema_objetivo_y_descarta_filas(tmp_path: Path) -> None:
    from inventario_ibe.db import reiniciar_esquema

    ruta = tmp_path / "heredada.db"
    _crear_bd_heredada(ruta)
    motor = crear_motor(ruta)
    try:
        with motor.connect() as conexion:
            esquema_bibliografico_antes = _esquema_tabla(conexion, "material_bibliografico")
            assert esquema_bibliografico_antes == _esquema_bibliografico_esperado()

        reiniciar_esquema(ruta)

        with motor.connect() as conexion:
            assert _esquema_tabla(conexion, "reactivo") == _esquema_reactivo_objetivo_esperado()
            assert _esquema_tabla(conexion, "material_bibliografico") == esquema_bibliografico_antes
            assert conexion.execute(text("SELECT COUNT(*) FROM reactivo")).scalar_one() == 0
            assert conexion.execute(text("SELECT COUNT(*) FROM material_bibliografico")).scalar_one() == 0
            assert conexion.execute(text("PRAGMA journal_mode")).scalar_one().lower() == "wal"
    finally:
        motor.dispose()


def test_reinicio_rechaza_esquema_inesperado_sin_modificarlo(tmp_path: Path) -> None:
    import pytest
    import sqlite3

    from inventario_ibe.db import reiniciar_esquema

    ruta = tmp_path / "inesperada.db"
    _crear_bd_heredada(ruta)
    with sqlite3.connect(ruta) as conexion:
        conexion.execute("ALTER TABLE reactivo ADD COLUMN columna_sorpresa TEXT")
        conexion.commit()
    motor = crear_motor(ruta)
    try:
        with motor.connect() as conexion:
            esquema_antes = _esquema_tabla(conexion, "reactivo")
            filas_reactivo_antes = conexion.execute(text("SELECT * FROM reactivo")).all()
            filas_bibliograficas_antes = conexion.execute(
                text("SELECT * FROM material_bibliografico")
            ).all()

        with pytest.raises(RuntimeError, match="esquema heredado inesperado"):
            reiniciar_esquema(ruta)

        with motor.connect() as conexion:
            assert _esquema_tabla(conexion, "reactivo") == esquema_antes
            assert conexion.execute(text("SELECT * FROM reactivo")).all() == filas_reactivo_antes
            assert conexion.execute(
                text("SELECT * FROM material_bibliografico")
            ).all() == filas_bibliograficas_antes
    finally:
        motor.dispose()


def test_reinicio_propaga_fallo_y_revierte_operacion(tmp_path: Path, monkeypatch) -> None:
    import pytest

    from inventario_ibe import models
    from inventario_ibe.db import reiniciar_esquema

    ruta = tmp_path / "fallo.db"
    _crear_bd_heredada(ruta)
    motor = crear_motor(ruta)
    crear_tabla_objetivo = models.Reactivo.__table__.create

    def fallar_creacion(*args, **kwargs):
        raise OSError("fallo simulado al crear Reactivo")

    monkeypatch.setattr(models.Reactivo.__table__, "create", fallar_creacion)
    try:
        with pytest.raises(OSError, match="fallo simulado"):
            reiniciar_esquema(ruta)

        with motor.connect() as conexion:
            assert _esquema_tabla(conexion, "reactivo") == [
                ("id", "INTEGER", 1, 1),
                ("zona", "VARCHAR", 1, 0),
                ("ubicacion", "VARCHAR", 0, 0),
                ("categoria", "VARCHAR", 0, 0),
                ("nombre", "VARCHAR", 1, 0),
                ("marca", "VARCHAR", 0, 0),
                ("formula", "VARCHAR", 0, 0),
                ("etiqueta", "VARCHAR", 0, 0),
                ("estado_fisico", "VARCHAR", 0, 0),
                ("concentracion", "VARCHAR", 0, 0),
                ("recipiente", "VARCHAR", 0, 0),
                ("observaciones", "VARCHAR", 0, 0),
                ("volumen", "VARCHAR", 0, 0),
                ("masa", "VARCHAR", 0, 0),
                ("nro_envases", "VARCHAR", 0, 0),
                ("nfpa_salud", "VARCHAR", 0, 0),
                ("nfpa_inflamabilidad", "VARCHAR", 0, 0),
                ("nfpa_reactividad", "VARCHAR", 0, 0),
                ("nfpa_especifico", "VARCHAR", 0, 0),
            ]
            assert conexion.execute(text("SELECT COUNT(*) FROM reactivo")).scalar_one() == 1
            assert conexion.execute(
                text("SELECT COUNT(*) FROM material_bibliografico")
            ).scalar_one() == 1
    finally:
        monkeypatch.setattr(models.Reactivo.__table__, "create", crear_tabla_objetivo)
        motor.dispose()


def test_reinicio_no_importa_ni_abre_fuentes_excel(tmp_path: Path, monkeypatch) -> None:
    import builtins
    import importlib

    from inventario_ibe.db import reiniciar_esquema

    ruta = tmp_path / "sin_excel.db"
    _crear_bd_heredada(ruta)
    importaciones = importlib.import_module
    importaciones_prohibidas: list[str] = []

    def vigilar_importacion(nombre: str, *args, **kwargs):
        if nombre.startswith(("openpyxl", "pandas", "inventario_ibe.ingesta", "scripts.seed_excel")):
            importaciones_prohibidas.append(nombre)
            raise AssertionError(f"No se debe importar {nombre}")
        return importaciones(nombre, *args, **kwargs)

    aperturas_excel: list[str] = []
    apertura_original = builtins.open

    def vigilar_apertura(archivo, *args, **kwargs):
        if str(archivo).lower().endswith(".xlsx"):
            aperturas_excel.append(str(archivo))
            raise AssertionError(f"No se debe abrir un Excel: {archivo}")
        return apertura_original(archivo, *args, **kwargs)

    monkeypatch.setattr("inventario_ibe.db.importlib.import_module", vigilar_importacion)
    monkeypatch.setattr(builtins, "open", vigilar_apertura)
    reiniciar_esquema(ruta)
    assert importaciones_prohibidas == []
    assert aperturas_excel == []
