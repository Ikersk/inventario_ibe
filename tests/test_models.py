"""Pruebas de los modelos `Reactivo` y `MaterialBibliografico` (RF-3, RF-5).

Todas las pruebas usan una base de datos temporal en `tmp_path` y comprueban los
campos estructurados y descriptivos del modelo de reactivo.
"""

from pathlib import Path

import pytest
from sqlalchemy import Engine, Float, Integer, String, inspect, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, sessionmaker

from inventario_ibe.db import engine, fabrica_sesiones, init_db
from inventario_ibe.models import Base, MaterialBibliografico, Reactivo

CAMPOS_REACTIVO = {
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
}

CAMPOS_BIBLIOGRAFIA = {"id", "titulo", "autor", "categoria", "codigo", "estado_prestamo"}


@pytest.fixture
def bd(tmp_path: Path) -> tuple[Engine, sessionmaker[Session]]:
    """Crea la base de datos temporal con las tablas de los modelos ya creadas."""
    ruta = tmp_path / "inventario.db"
    init_db(ruta)
    motor = engine(ruta)
    fabrica = fabrica_sesiones(motor)
    try:
        yield motor, fabrica
    finally:
        motor.dispose()


def test_init_db_crea_las_dos_tablas(bd: tuple[Engine, sessionmaker[Session]]) -> None:
    motor, _ = bd
    tablas = set(inspect(motor).get_table_names())
    assert {"reactivo", "material_bibliografico"} <= tablas

    # `create_all` es idempotente: una segunda llamada no falla ni duplica tablas.
    init_db(motor.url.database)
    assert set(inspect(motor).get_table_names()) == tablas


def test_columnas_coinciden_con_la_spec() -> None:
    assert set(Base.metadata.tables["reactivo"].columns.keys()) == CAMPOS_REACTIVO
    assert set(Base.metadata.tables["material_bibliografico"].columns.keys()) == CAMPOS_BIBLIOGRAFIA


def test_tipos_y_nulabilidad_de_campos_estructurados() -> None:
    columnas = Base.metadata.tables["reactivo"].columns

    for nombre in ("cantidad", "concentracion_valor", "stock_minimo"):
        assert isinstance(columnas[nombre].type, Float)
        assert columnas[nombre].nullable is True

    for nombre in ("nro_envases", "nfpa_salud", "nfpa_inflamabilidad", "nfpa_reactividad"):
        assert isinstance(columnas[nombre].type, Integer)
        assert columnas[nombre].nullable is True

    campos_texto_opcionales = (
        "ubicacion",
        "categoria",
        "marca",
        "formula",
        "etiqueta",
        "estado_fisico",
        "unidad",
        "concentracion_unidad",
        "recipiente",
        "observaciones",
        "nfpa_especifico",
    )
    for nombre in campos_texto_opcionales:
        assert isinstance(columnas[nombre].type, String)
        assert columnas[nombre].nullable is True

    assert isinstance(columnas["zona"].type, String)
    assert isinstance(columnas["nombre"].type, String)
    assert columnas["zona"].nullable is False
    assert columnas["nombre"].nullable is False


def test_campos_estructurados_y_descriptivos_roundtrip_en_sqlite_temporal(
    bd: tuple[Engine, sessionmaker[Session]],
) -> None:
    _, fabrica = bd

    with fabrica() as sesion:
        sesion.add(
            Reactivo(
                zona="Nevera",
                nombre="Reactivo de prueba",
                cantidad=1.08,
                unidad="kg",
                concentracion_valor=2.5,
                concentracion_unidad="mM",
                nro_envases=500,
                nfpa_salud=3,
                nfpa_inflamabilidad=1,
                nfpa_reactividad=0,
                nfpa_especifico="Oxidante",
                observaciones="Nota descriptiva conservada",
            )
        )
        sesion.commit()

    with fabrica() as sesion:
        reactivo = sesion.scalars(select(Reactivo)).one()

    assert reactivo.cantidad == pytest.approx(1.08)
    assert isinstance(reactivo.cantidad, float)
    assert reactivo.unidad == "kg"
    assert reactivo.concentracion_valor == pytest.approx(2.5)
    assert isinstance(reactivo.concentracion_valor, float)
    assert reactivo.concentracion_unidad == "mM"
    assert reactivo.nro_envases == 500
    assert isinstance(reactivo.nro_envases, int)
    assert reactivo.nfpa_salud == 3
    assert reactivo.nfpa_inflamabilidad == 1
    assert reactivo.nfpa_reactividad == 0
    assert all(
        isinstance(valor, int)
        for valor in (reactivo.nfpa_salud, reactivo.nfpa_inflamabilidad, reactivo.nfpa_reactividad)
    )
    assert reactivo.nfpa_especifico == "Oxidante"
    assert reactivo.observaciones == "Nota descriptiva conservada"


def test_campos_opcionales_admiten_nulo(bd: tuple[Engine, sessionmaker[Session]]) -> None:
    _, fabrica = bd

    with fabrica() as sesion:
        sesion.add(Reactivo(zona="Estantes", nombre="Solo obligatorios"))
        sesion.commit()

    with fabrica() as sesion:
        reactivo = sesion.scalars(select(Reactivo)).one()
        for campo in (
            "ubicacion",
            "categoria",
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
        ):
            assert getattr(reactivo, campo) is None
        assert reactivo.nombre == "Solo obligatorios"


@pytest.mark.parametrize(
    "valores",
    [
        {"nombre": "Sin zona"},
        {"zona": "Estantes"},
    ],
)
def test_zona_y_nombre_no_admiten_nulo(
    bd: tuple[Engine, sessionmaker[Session]],
    valores: dict[str, str],
) -> None:
    _, fabrica = bd

    with fabrica() as sesion:
        sesion.add(Reactivo(**valores))
        with pytest.raises(IntegrityError):
            sesion.commit()
        sesion.rollback()


def test_estado_prestamo_por_defecto_es_disponible(
    bd: tuple[Engine, sessionmaker[Session]],
) -> None:
    _, fabrica = bd

    with fabrica() as sesion:
        sesion.add(MaterialBibliografico(titulo="Fisiología general"))
        sesion.commit()

    with fabrica() as sesion:
        material = sesion.scalars(select(MaterialBibliografico)).one()
        assert material.estado_prestamo == "disponible"
        assert isinstance(material.estado_prestamo, str)
        assert material.autor is None
        assert material.categoria is None
        assert material.codigo is None


def test_titulo_no_admite_nulo(bd: tuple[Engine, sessionmaker[Session]]) -> None:
    _, fabrica = bd

    with fabrica() as sesion:
        sesion.add(MaterialBibliografico())
        with pytest.raises(IntegrityError):
            sesion.commit()
        sesion.rollback()


def test_columnas_obligatorias_marcadas_no_nulas() -> None:
    tabla_reactivo = Base.metadata.tables["reactivo"]
    tabla_bibliografia = Base.metadata.tables["material_bibliografico"]

    assert tabla_reactivo.c.zona.nullable is False
    assert tabla_reactivo.c.nombre.nullable is False
    assert tabla_bibliografia.c.titulo.nullable is False
    assert tabla_bibliografia.c.estado_prestamo.nullable is False
    assert tabla_reactivo.c.cantidad.nullable is True
    assert tabla_reactivo.c.nfpa_salud.nullable is True
