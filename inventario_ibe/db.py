"""Motor SQLite, sesiones y creación de tablas del inventario.

Cada conexión se abre en modo WAL (RNF-5) y con las claves foráneas activas.
Este módulo solo gestiona la base de datos: no contiene reglas de negocio.
"""

from __future__ import annotations

import importlib
from pathlib import Path

from sqlalchemy import Engine, create_engine, event
from sqlalchemy.orm import Session, sessionmaker

#: Base de datos por defecto: `data/inventario.db` dentro del proyecto.
RUTA_BD_POR_DEFECTO = Path(__file__).resolve().parent.parent / "data" / "inventario.db"

#: Motores compartidos por ruta, para no abrir un grupo de conexiones por llamada.
_motores: dict[Path, Engine] = {}


def ruta_bd(ruta: str | Path | None = None) -> Path:
    """Devuelve la ruta de la base de datos y crea su directorio si hace falta."""
    destino = Path(ruta) if ruta is not None else RUTA_BD_POR_DEFECTO
    destino.parent.mkdir(parents=True, exist_ok=True)
    return destino


def _configurar_conexion(conexion, _registro_conexion) -> None:
    """Ajusta los PRAGMA de cada conexión nueva: WAL e integridad referencial."""
    cursor = conexion.cursor()
    try:
        cursor.execute("PRAGMA journal_mode=WAL")
        cursor.execute("PRAGMA foreign_keys=ON")
    finally:
        cursor.close()


def crear_motor(ruta: str | Path | None = None) -> Engine:
    """Crea un motor SQLite nuevo (sin caché) para la ruta indicada."""
    destino = ruta_bd(ruta).resolve()
    motor = create_engine(f"sqlite:///{destino}")
    event.listen(motor, "connect", _configurar_conexion)
    return motor


def engine(ruta: str | Path | None = None) -> Engine:
    """Motor compartido de la aplicación: se crea una sola vez por ruta."""
    destino = ruta_bd(ruta)
    motor = _motores.get(destino)
    if motor is None:
        motor = crear_motor(destino)
        _motores[destino] = motor
    return motor


def fabrica_sesiones(motor: Engine | None = None) -> sessionmaker[Session]:
    """Fábrica de sesiones ligada al motor indicado (por defecto, el compartido)."""
    return sessionmaker(bind=motor if motor is not None else engine(), expire_on_commit=False)


#: Sesiones de la aplicación, ligadas al motor por defecto.
SessionLocal = fabrica_sesiones()


def init_db(ruta: str | Path | None = None) -> None:
    """Crea las tablas declaradas en `inventario_ibe/models.py`.

    El import es local a propósito: este módulo no depende del esquema y la carga
    sigue funcionando mientras los modelos no existan (llegan en T2). Si el módulo
    existe, debe exponer `Base` (`DeclarativeBase`) con la metadata de las tablas.
    """
    motor = engine(ruta)
    try:
        modelos = importlib.import_module("inventario_ibe.models")
    except ModuleNotFoundError as error:
        if error.name != "inventario_ibe.models":
            raise
        return

    base = getattr(modelos, "Base", None)
    if base is None:
        raise RuntimeError(
            "inventario_ibe.models debe declarar «Base» (sqlalchemy.orm.DeclarativeBase)."
        )
    base.metadata.create_all(motor)
