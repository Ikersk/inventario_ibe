"""Motor SQLite, sesiones y creación de tablas del inventario.

Cada conexión se abre en modo WAL (RNF-5) y con las claves foráneas activas.
Este módulo solo gestiona la base de datos: no contiene reglas de negocio.
"""

from __future__ import annotations

import importlib
from pathlib import Path

from sqlalchemy import Engine, create_engine, event, text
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


_ESQUEMA_HEREDADO_REACTIVO = [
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

_ESQUEMA_MATERIAL_BIBLIOGRAFICO = [
    ("id", "INTEGER", 1, 1),
    ("titulo", "VARCHAR", 1, 0),
    ("autor", "VARCHAR", 0, 0),
    ("categoria", "VARCHAR", 0, 0),
    ("codigo", "VARCHAR", 0, 0),
    ("estado_prestamo", "VARCHAR", 1, 0),
]


def _esquema_sqlite(conexion, tabla: str) -> list[tuple[str, str, int, int]]:
    """Describe nombres, tipos, nulabilidad y clave primaria de una tabla fija."""
    filas = conexion.execute(text(f"PRAGMA table_info({tabla})")).all()
    return [(fila[1], fila[2].upper(), fila[3], fila[5]) for fila in filas]


def _tablas_usuario(conexion) -> set[str]:
    """Devuelve las tablas de usuario, excluyendo las tablas internas de SQLite."""
    filas = conexion.execute(
        text(
            "SELECT name FROM sqlite_master "
            "WHERE type = 'table' AND name NOT LIKE 'sqlite_%'"
        )
    ).all()
    return {fila[0] for fila in filas}


def reiniciar_esquema(ruta: str | Path) -> None:
    """Descarta filas y renueva Reactivo en una BD que coincida con el legado esperado.

    Esta operación destructiva es explícita y no forma parte de `init_db()` ni de
    la carga desde Excel. Rechaza cualquier esquema distinto antes de escribir. Usa
    una transacción SQLite `BEGIN IMMEDIATE` para serializar escritores; en WAL, las
    lecturas existentes conservan su snapshot y el cambio DDL se confirma al final.
    """
    modelos = importlib.import_module("inventario_ibe.models")
    motor = crear_motor(ruta)
    try:
        with motor.connect() as conexion:
            try:
                # BEGIN IMMEDIATE adquiere el bloqueo de escritura antes de validar
                # para que ningún escritor cambie el esquema entre validación y DDL.
                conexion.execute(text("BEGIN IMMEDIATE"))
                tablas = _tablas_usuario(conexion)
                esquema_reactivo = _esquema_sqlite(conexion, "reactivo")
                esquema_bibliografico = _esquema_sqlite(
                    conexion, "material_bibliografico"
                )
                if (
                    tablas != {"reactivo", "material_bibliografico"}
                    or esquema_reactivo != _ESQUEMA_HEREDADO_REACTIVO
                    or esquema_bibliografico != _ESQUEMA_MATERIAL_BIBLIOGRAFICO
                ):
                    raise RuntimeError(
                        "esquema heredado inesperado; no se modificó la base de datos."
                    )

                conexion.execute(text("DELETE FROM material_bibliografico"))
                conexion.execute(text("DROP TABLE reactivo"))
                modelos.Reactivo.__table__.create(conexion, checkfirst=False)
                conexion.commit()
            except BaseException:
                conexion.rollback()
                raise
    finally:
        motor.dispose()
