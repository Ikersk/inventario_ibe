"""Prueba de recarga de datos por `on_load` (RF-45).

No importa `reflex` ni código de la aplicación en el proceso de pytest: ejecuta
en un subproceso un script sobre una SQLite temporal que instancia
`EstadoConsulta` (permitido por Reflex en entorno de pruebas) y comprueba que
invocar de nuevo `cargar_inventario` tras reemplazar los datos actualiza las
filas y los conteos de ambas secciones.
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]

_SCRIPT = r"""
import os
from pathlib import Path

from sqlalchemy import delete
from sqlalchemy.orm import Session

from inventario_ibe import db, estado
from inventario_ibe.estado import EstadoConsulta
from inventario_ibe.models import MaterialBibliografico, Reactivo

ruta = os.environ["INVENTARIO_BD_PRUEBA"]
db.RUTA_BD_POR_DEFECTO = Path(ruta)
db.init_db(ruta)
motor = db.engine(ruta)
fabrica = db.fabrica_sesiones(motor)
estado.db.fabrica_sesiones = lambda: fabrica


def reactivo(id_, nombre, zona):
    return Reactivo(
        id=id_,
        zona=zona,
        ubicacion=None,
        categoria=None,
        nombre=nombre,
        marca=None,
        formula=None,
        etiqueta=None,
        estado_fisico=None,
        cantidad=None,
        unidad=None,
        concentracion_valor=None,
        concentracion_unidad=None,
        recipiente=None,
        observaciones=None,
        nro_envases=None,
        nfpa_salud=None,
        nfpa_inflamabilidad=None,
        nfpa_reactividad=None,
        nfpa_especifico=None,
    )


with Session(motor) as sesion:
    sesion.add(reactivo(1, "Alfa", "Estantes"))
    sesion.add(
        MaterialBibliografico(
            id=10,
            titulo="Libro inicial",
            autor=None,
            categoria="Química",
            codigo=None,
            estado_prestamo="disponible",
        )
    )
    sesion.commit()

consulta = EstadoConsulta()
consulta.cargar_inventario()
assert len(consulta.reactivos_datos) == 1
assert len(consulta.biblioteca_datos) == 1
assert consulta.total_reactivos == 1
assert consulta.total_biblioteca == 1
assert [kpi["etiqueta"] for kpi in consulta.kpis_reactivos] == [
    "Total",
    "Estantes",
]
assert [kpi["conteo"] for kpi in consulta.kpis_reactivos] == [1, 1]
assert [kpi["es_total"] for kpi in consulta.kpis_reactivos] == [True, False]
assert [kpi["etiqueta_accesible"] for kpi in consulta.kpis_reactivos] == [
    None,
    None,
]
assert consulta.catalogos_cargado is True
assert consulta.catalogos_error is None
vista_zonas = next(
    catalogo["valores"]
    for catalogo in consulta.catalogos_vista
    if catalogo["clave"] == "zona"
)
assert [valor["representativa"] for valor in vista_zonas] == ["Estantes"]
assert [valor["total"] for valor in vista_zonas] == [1]
vista_categorias = next(
    catalogo["valores"]
    for catalogo in consulta.catalogos_vista
    if catalogo["clave"] == "categoria_biblioteca"
)
assert [valor["representativa"] for valor in vista_categorias] == ["Química"]

# Simula una recarga del inventario por consola y un refresco de la vista:
# la sesión de Reflex conserva `cargado=True`, pero `on_load` debe releer.
with Session(motor) as sesion:
    sesion.execute(delete(Reactivo))
    sesion.execute(delete(MaterialBibliografico))
    sesion.add(reactivo(2, "Beta", "Nevera"))
    sesion.add(reactivo(3, "Gamma", "Mesón 3 central"))
    sesion.commit()

consulta.cargar_inventario()
assert len(consulta.reactivos_datos) == 2
assert {fila["nombre"] for fila in consulta.reactivos_datos} == {"Beta", "Gamma"}
assert len(consulta.biblioteca_datos) == 0
assert consulta.total_reactivos == 2
assert consulta.total_biblioteca == 0
assert [kpi["etiqueta"] for kpi in consulta.kpis_reactivos] == [
    "Total",
    "Nevera",
    "Mesón 3 central",
]
assert [kpi["conteo"] for kpi in consulta.kpis_reactivos] == [2, 1, 1]
assert [kpi["es_total"] for kpi in consulta.kpis_reactivos] == [True, False, False]
vista_zonas = next(
    catalogo["valores"]
    for catalogo in consulta.catalogos_vista
    if catalogo["clave"] == "zona"
)
assert [valor["representativa"] for valor in vista_zonas] == [
    "Mesón 3 central",
    "Nevera",
]
assert [valor["total"] for valor in vista_zonas] == [1, 1]
vista_categorias = next(
    catalogo["valores"]
    for catalogo in consulta.catalogos_vista
    if catalogo["clave"] == "categoria_biblioteca"
)
assert vista_categorias == []
assert consulta.reactivos_error is None
assert consulta.biblioteca_error is None
assert consulta.reactivos_cargado is True
assert consulta.biblioteca_cargado is True
print("recarga-ok")
"""


def test_cargar_inventario_recarga_ambas_secciones_tras_cambiar_bd(
    tmp_path: Path,
) -> None:
    ruta = tmp_path / "inventario_recarga.db"
    entorno = os.environ.copy()
    entorno["INVENTARIO_BD_PRUEBA"] = str(ruta)
    entorno["PYTHONPATH"] = os.pathsep.join(
        [str(RAIZ), entorno.get("PYTHONPATH", "")]
    )
    # Reflex solo permite instanciar State directamente en entorno de pruebas.
    entorno["PYTEST_CURRENT_TEST"] = (
        "tests/test_estado_recarga.py::"
        "test_cargar_inventario_recarga_ambas_secciones_tras_cambiar_bd"
    )

    resultado = subprocess.run(
        [sys.executable, "-c", _SCRIPT],
        cwd=RAIZ,
        env=entorno,
        capture_output=True,
        text=True,
        check=False,
    )
    assert resultado.returncode == 0, (
        f"Fallo en la comprobación de recarga:\n"
        f"stdout: {resultado.stdout}\nstderr: {resultado.stderr}"
    )
    assert "recarga-ok" in resultado.stdout
