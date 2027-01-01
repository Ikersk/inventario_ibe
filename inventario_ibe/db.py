"""Motor SQLite, sesiones y creación de tablas del inventario.

Cada conexión se abre en modo WAL (RNF-5) y con las claves foráneas activas.
Este módulo solo gestiona la base de datos: no contiene reglas de negocio.
"""

from __future__ import annotations

import importlib
import os
from pathlib import Path

from sqlalchemy import Engine, create_engine, event, inspect, text
from sqlalchemy.dialects import sqlite
from sqlalchemy.orm import Session, sessionmaker

#: Base de datos por defecto: `data/inventario.db` dentro del proyecto.
_RUTA_BD_BASE = Path(__file__).resolve().parent.parent / "data" / "inventario.db"
_RUTA_BD_ENTORNO = os.environ.get("INVENTARIO_BD", "").strip()
RUTA_BD_POR_DEFECTO = Path(_RUTA_BD_ENTORNO) if _RUTA_BD_ENTORNO else _RUTA_BD_BASE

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


def _base_modelos():
    """Devuelve `Base` de los modelos si el módulo existe; `None` si no existe."""
    try:
        modelos = importlib.import_module("inventario_ibe.models")
    except ModuleNotFoundError as error:
        if error.name != "inventario_ibe.models":
            raise
        return None
    base = getattr(modelos, "Base", None)
    if base is None:
        raise RuntimeError(
            "inventario_ibe.models debe declarar «Base» (sqlalchemy.orm.DeclarativeBase)."
        )
    return base


def _esquema_ya_migrado(motor: Engine) -> bool:
    """Indica si la BD ya tiene todas las tablas y columnas del esquema vigente."""
    inspector = inspect(motor)
    tablas = set(inspector.get_table_names())
    if not {"reactivo", "material_bibliografico", "historial_cambio", "responsable"} <= tablas:
        return False
    return "stock_minimo" in {columna["name"] for columna in inspector.get_columns("reactivo")}


def migrar_esquema(ruta: str | Path | None = None) -> None:
    """Aplica el esquema vigente de forma idempotente sobre una BD existente (RF-38).

    `create_all` crea las tablas nuevas (`historial_cambio` y `responsable`, o todo
    el esquema en una BD vacía). Si `reactivo` ya existía sin `stock_minimo`, se
    añade con `ALTER TABLE ADD COLUMN`, que conserva íntegras las filas existentes
    y las deja con `stock_minimo` nulo. Si el esquema ya está completo no abre
    transacción de escritura ni ejecuta DDL (`create_all`/`ALTER`), de modo que
    repetir la migración no modifica nada y las cargas normales no escriben.
    """
    base = _base_modelos()
    if base is None:
        return
    motor = engine(ruta)
    if _esquema_ya_migrado(motor):
        return
    base.metadata.create_all(motor)
    with motor.begin() as conexion:
        columnas = {
            fila[1]
            for fila in conexion.execute(text("PRAGMA table_info(reactivo)")).all()
        }
        if "stock_minimo" not in columnas:
            conexion.execute(
                text("ALTER TABLE reactivo ADD COLUMN stock_minimo REAL")
            )


def init_db(ruta: str | Path | None = None) -> None:
    """Inicializa la BD creando las tablas y aplicando la migración del esquema."""
    migrar_esquema(ruta)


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
    # Columna añadida por la migración de la spec 004 (RF-38).
    ("stock_minimo", "REAL", 0, 0),
]

# Variante anterior a la spec 004, aún aceptada por `reiniciar_esquema`.
_ESQUEMA_HEREDADO_REACTIVO_001 = [
    columna for columna in _ESQUEMA_HEREDADO_REACTIVO if columna[0] != "stock_minimo"
]

#: Conjuntos de tablas aceptados por `reiniciar_esquema`: antes y después de la
#: migración de la spec 004 (que añade la bitácora y la tabla de responsables).
_TABLAS_INVENTARIO = {"reactivo", "material_bibliografico"}
_TABLAS_GESTION = {"historial_cambio", "responsable"}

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


def _esquema_modelo_reactivo(modelos) -> list[tuple[str, str, int, int]]:
    """Describe el esquema de `Reactivo` declarado en el modelo vigente."""
    dialecto = sqlite.dialect()
    return [
        (
            columna.name,
            columna.type.compile(dialect=dialecto).upper(),
            0 if columna.nullable else 1,
            1 if columna.primary_key else 0,
        )
        for columna in modelos.Reactivo.__table__.columns
    ]


def _esquema_reactivo_aceptado(esquema, modelos) -> bool:
    """Acepta el esquema heredado (con o sin `stock_minimo`) y el del modelo vigente.

    `stock_minimo` puede figurar como `REAL` (añadido con `ALTER TABLE` por la
    migración) o como el tipo flotante que genera `create_all` (`DOUBLE`).
    """

    def _normalizar(filas):
        return [
            (
                nombre,
                "FLOTANTE" if nombre == "stock_minimo" and tipo in {"REAL", "DOUBLE", "FLOAT"} else tipo,
                nulabilidad,
                clave,
            )
            for nombre, tipo, nulabilidad, clave in filas
        ]

    variantes = (
        _esquema_modelo_reactivo(modelos),
        _ESQUEMA_HEREDADO_REACTIVO,
        _ESQUEMA_HEREDADO_REACTIVO_001,
    )
    normalizado = _normalizar(esquema)
    return any(normalizado == _normalizar(variante) for variante in variantes)


def reiniciar_esquema(ruta: str | Path) -> None:
    """Descarta filas y renueva Reactivo en una BD que coincida con el legado esperado.

    Acepta tanto el esquema heredado anterior a la spec 004 (migrado o no) como el
    esquema vigente ya migrado con la bitácora y los responsables. Esta operación
    destructiva es explícita y no forma parte de `init_db()` ni de la carga desde
    Excel. Rechaza cualquier esquema distinto antes de escribir. Usa una transacción
    SQLite `BEGIN IMMEDIATE` para serializar escritores; en WAL, las lecturas
    existentes conservan su snapshot y el cambio DDL se confirma al final.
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
                tablas_validas = {
                    frozenset(_TABLAS_INVENTARIO),
                    frozenset(_TABLAS_INVENTARIO | _TABLAS_GESTION),
                }
                if (
                    frozenset(tablas) not in tablas_validas
                    or not _esquema_reactivo_aceptado(esquema_reactivo, modelos)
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
