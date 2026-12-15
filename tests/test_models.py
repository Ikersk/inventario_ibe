"""Pruebas de los modelos `Reactivo` y `MaterialBibliografico` (RF-3, RF-5).

Todas las pruebas usan una base de datos temporal en `tmp_path` y comprueban que
las cantidades y los riesgos NFPA se guardan y recuperan como texto literal.
"""

from pathlib import Path

import pytest
from sqlalchemy import Engine, inspect, select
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


def test_cantidades_y_nfpa_se_conservan_como_texto(
    bd: tuple[Engine, sessionmaker[Session]],
) -> None:
    _, fabrica = bd

    with fabrica() as sesion:
        sesion.add(
            Reactivo(
                zona="Nevera",
                nombre="Reactivo de prueba",
                volumen="1L=1,08kg",
                masa="1 C/U",
                nro_envases="500",
                nfpa_salud="2 o 3",
                nfpa_inflamabilidad="0.5L",
            )
        )
        sesion.commit()

    with fabrica() as sesion:
        reactivo = sesion.scalars(select(Reactivo)).one()
        recuperados = {
            "volumen": reactivo.volumen,
            "masa": reactivo.masa,
            "nro_envases": reactivo.nro_envases,
            "nfpa_salud": reactivo.nfpa_salud,
            "nfpa_inflamabilidad": reactivo.nfpa_inflamabilidad,
        }

    assert recuperados == {
        "volumen": "1L=1,08kg",
        "masa": "1 C/U",
        "nro_envases": "500",
        "nfpa_salud": "2 o 3",
        "nfpa_inflamabilidad": "0.5L",
    }
    for valor in recuperados.values():
        assert isinstance(valor, str)


def test_campos_opcionales_admiten_nulo(bd: tuple[Engine, sessionmaker[Session]]) -> None:
    _, fabrica = bd

    with fabrica() as sesion:
        sesion.add(Reactivo(zona="Estantes", nombre="Solo obligatorios"))
        sesion.commit()

    with fabrica() as sesion:
        reactivo = sesion.scalars(select(Reactivo)).one()
        assert reactivo.ubicacion is None
        assert reactivo.volumen is None
        assert reactivo.nfpa_salud is None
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
    assert tabla_reactivo.c.volumen.nullable is True
    assert tabla_reactivo.c.nfpa_salud.nullable is True
