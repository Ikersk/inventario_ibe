"""Pruebas del estado de catálogos, renombrado y responsables (spec 007).

La parte de estado se ejecuta en subprocesos sobre SQLite temporal, igual que
`test_estado_gestion.py`, porque Reflex solo permite instanciar `State`
directamente en entorno de pruebas. Ninguna prueba toca la BD real ni el Excel
original.
"""

from __future__ import annotations

import ast
import os
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
ARCHIVO_ESTADO = RAIZ / "inventario_ibe" / "estado.py"

# ---------------------------------------------------------------------------
# Scripts de estado
# ---------------------------------------------------------------------------

_SCRIPT_CARGA = r"""
import os
from pathlib import Path

from sqlalchemy import select

from inventario_ibe import db
from inventario_ibe.estado import EstadoConsulta
from inventario_ibe.gestion.catalogos import CATALOGOS
from inventario_ibe.models import MaterialBibliografico, Reactivo

ruta = Path(os.environ["INVENTARIO_BD_PRUEBA"])
db.RUTA_BD_POR_DEFECTO = ruta
db.init_db(ruta)

with db.fabrica_sesiones()() as sesion:
    sesion.add_all(
        [
            Reactivo(
                id=1,
                zona="nevera",
                ubicacion="Nevera 2",
                categoria="Ácidos",
                nombre="A",
                recipiente="Frasco",
                nfpa_especifico="Corrosivo",
                cantidad=5.0,
                unidad="ml",
                concentracion_valor=2.0,
                concentracion_unidad="mM",
            ),
            Reactivo(
                id=2,
                zona="nevera",
                ubicacion="Nevera 2",
                categoria="Ácidos",
                nombre="B",
                recipiente="Frasco",
                cantidad=1.0,
                unidad="ml",
            ),
            Reactivo(
                id=3,
                zona="Nevera",
                ubicacion="Estante 1",
                categoria="Bases",
                nombre="C",
                recipiente="Botella",
                unidad="L",
                concentracion_unidad="Puro",
            ),
            MaterialBibliografico(
                id=10,
                titulo="Libro",
                categoria="Química",
                estado_prestamo="disponible",
            ),
        ]
    )
    sesion.commit()

# Antes de cargar: pendiente y sin error; forma estable de 8 catálogos vacíos.
s0 = EstadoConsulta()
assert s0.catalogos_cargado is False
assert s0.catalogos_error is None
vista_inicial = s0.catalogos_vista
assert [c["clave"] for c in vista_inicial] == [d.clave for d in CATALOGOS]
assert all(c["valores"] == [] for c in vista_inicial)

# Navegar a «Catálogos» desde cero carga Reactivos y Biblioteca si faltan.
s0.cambiar_seccion("catalogos")
assert s0.seccion_activa == "catalogos"
assert s0.reactivos_cargado is True
assert s0.biblioteca_cargado is True
assert s0.catalogos_cargado is True
assert s0.catalogos_error is None
assert len(s0.catalogos_vista[0]["valores"]) == 1

s = EstadoConsulta()
s.cargar_inventario()
assert s.catalogos_cargado is True
assert s.catalogos_error is None
vista = s.catalogos_vista
assert [c["clave"] for c in vista] == [
    "zona",
    "ubicacion",
    "categoria_reactivo",
    "categoria_biblioteca",
    "recipiente",
    "nfpa_especifico",
    "unidad_cantidad",
    "unidad_concentracion",
]
assert [c["etiqueta"] for c in vista] == [
    "Zona",
    "Ubicación",
    "Categoría de reactivos",
    "Categoría de material bibliográfico",
    "Recipiente",
    "Peligro específico",
    "Unidad de cantidad",
    "Unidad de concentración",
]
assert vista[0]["valores"] == [
    {"clave": "nevera", "representativa": "nevera", "total": 3}
]
por_clave = {c["clave"]: c["valores"] for c in vista}
assert por_clave["categoria_reactivo"] == [
    {"clave": "ácidos", "representativa": "Ácidos", "total": 2},
    {"clave": "bases", "representativa": "Bases", "total": 1},
]
assert por_clave["categoria_biblioteca"] == [
    {"clave": "química", "representativa": "Química", "total": 1}
]
assert por_clave["nfpa_especifico"] == [
    {"clave": "corrosivo", "representativa": "Corrosivo", "total": 1}
]
assert [v["representativa"] for v in por_clave["unidad_cantidad"]] == ["L", "ml"]
assert [v["representativa"] for v in por_clave["unidad_concentracion"]] == [
    "mM",
    "Puro",
]

# Catálogos de unidades derivados de los valores presentes.
assert s.catalogo_unidades_cantidad == ["L", "ml"]
assert s.catalogo_unidades_concentracion == ["mM", "Puro"]

# Alta de valor nuevo en los catálogos de unidad (extensible por campo).
s.cambiar_entrada_catalogo("unidad", "  g ")
s.agregar_valor_catalogo("unidad")
assert s.formulario_campos["unidad"] == "g"
assert "g" in s.catalogo_unidades_cantidad
assert "g" not in s.catalogo_unidades_concentracion
s.cambiar_entrada_catalogo("unidad", " ML ")
s.agregar_valor_catalogo("unidad")
assert s.formulario_campos["unidad"] == "ml"
s.cambiar_entrada_catalogo("concentracion_unidad", "  % ")
s.agregar_valor_catalogo("concentracion_unidad")
assert s.formulario_campos["concentracion_unidad"] == "%"
assert "%" in s.catalogo_unidades_concentracion
assert "%" not in s.catalogo_unidades_cantidad

# Navegar a «Catálogos» conserva filtros y páginas de ambas secciones.
s.r_busqueda = "x"
s.r_zona = "nevera"
s.r_pagina = 3
s.b_busqueda = "y"
s.b_pagina = 2
s.drawer_abierto = True
s.cambiar_seccion("catalogos")
assert s.seccion_activa == "catalogos"
assert s.drawer_abierto is False
assert (s.r_busqueda, s.r_zona, s.r_pagina) == ("x", "nevera", 3)
assert (s.b_busqueda, s.b_pagina) == ("y", 2)
with db.fabrica_sesiones()() as sesion:
    assert sesion.scalars(select(Reactivo)).all()
print("catalogos-carga-ok")
"""

_SCRIPT_VACIO = r"""
import os
from pathlib import Path

from inventario_ibe import db
from inventario_ibe.estado import EstadoConsulta

ruta = Path(os.environ["INVENTARIO_BD_PRUEBA"])
db.RUTA_BD_POR_DEFECTO = ruta
db.init_db(ruta)

s = EstadoConsulta()
s.cargar_inventario()
assert s.catalogos_cargado is True
assert s.catalogos_error is None
vista = s.catalogos_vista
assert len(vista) == 8
assert all(c["valores"] == [] for c in vista)
assert s.catalogo_unidades_cantidad == []
assert s.catalogo_unidades_concentracion == []
s.cambiar_seccion("catalogos")
assert s.seccion_activa == "catalogos"
print("catalogos-vacio-ok")
"""

_SCRIPT_ERROR = r"""
import os
from pathlib import Path

from inventario_ibe import db, estado
from inventario_ibe.estado import EstadoConsulta
from inventario_ibe.models import HistorialCambio, Reactivo

ruta = Path(os.environ["INVENTARIO_BD_PRUEBA"])
db.RUTA_BD_POR_DEFECTO = ruta
db.init_db(ruta)

with db.fabrica_sesiones()() as sesion:
    sesion.add(
        Reactivo(
            zona="Nevera",
            nombre="Agua",
            cantidad=1.0,
            unidad="ml",
        )
    )
    sesion.commit()

original = estado._leer_seccion


def fallar_reactivos(seccion):
    if seccion == "reactivos":
        return [], "No se pudieron cargar los reactivos y muestras. Inténtalo de nuevo."
    return original(seccion)


# Error en Reactivos: la sección Catálogos no aparenta un vacío válido.
estado._leer_seccion = fallar_reactivos
s = EstadoConsulta()
s.cargar_inventario()
assert s.reactivos_cargado is False
assert s.reactivos_error is not None
assert s.biblioteca_cargado is True
assert s.catalogos_cargado is False
assert s.catalogos_error is not None
assert "catálogo" in s.catalogos_error.lower()
assert "inténtalo" in s.catalogos_error.lower()
assert "Traceback" not in s.catalogos_error
assert s.catalogos_vista[0]["valores"] == []
s.cambiar_seccion("catalogos")
assert s.seccion_activa == "catalogos"
assert s.catalogos_cargado is False

# «Reintentar» de la sección activa recarga las fuentes y sale del error.
estado._leer_seccion = original
s.reintentar_seccion_activa()
assert s.reactivos_cargado is True
assert s.reactivos_error is None
assert s.catalogos_cargado is True
assert s.catalogos_error is None
assert s.catalogos_vista[0]["valores"][0]["representativa"] == "Nevera"


def fallar_biblioteca(seccion):
    if seccion == "biblioteca":
        return [], "No se pudieron cargar los datos de la Biblioteca. Inténtalo de nuevo."
    return original(seccion)


# Error en Biblioteca y recarga con `reintentar_catalogos` (incluye historial).
estado._leer_seccion = fallar_biblioteca
b = EstadoConsulta()
b.cargar_inventario()
assert b.biblioteca_cargado is False
assert b.catalogos_cargado is False
assert b.catalogos_error is not None
assert "Traceback" not in b.catalogos_error
with db.fabrica_sesiones()() as sesion:
    sesion.add(
        HistorialCambio(
            fecha_hora=__import__("datetime").datetime(2026, 1, 1, 12, 0, 0),
            responsable="Ana",
            tipo_accion="creación",
            tipo_registro="reactivo",
            nombre_registro="Agua",
            impacto="Impacto",
        )
    )
    sesion.commit()
assert b.historial_cargado is True
assert len(b.historial_datos) == 0
estado._leer_seccion = original
b.reintentar_catalogos()
assert b.biblioteca_cargado is True
assert b.catalogos_cargado is True
assert b.catalogos_error is None
assert b.historial_cargado is True
assert len(b.historial_datos) == 1
print("catalogos-error-ok")
"""

_SCRIPT_RENOMBRADO_BITACORA = r"""
import os
from datetime import datetime
from pathlib import Path

from openpyxl import load_workbook
from sqlalchemy import func, select

from inventario_ibe import db, escritura
from inventario_ibe.estado import EstadoConsulta
from inventario_ibe.gestion import exportacion
from inventario_ibe.models import HistorialCambio, MaterialBibliografico, Reactivo, Responsable

ruta = Path(os.environ["INVENTARIO_BD_PRUEBA"])
temporales = Path(os.environ["INVENTARIO_TEMPORALES_PRUEBA"])
temporales.mkdir(parents=True, exist_ok=True)
exportacion.DIRECTORIO_TEMPORALES = temporales
db.RUTA_BD_POR_DEFECTO = ruta
db.init_db(ruta)

with db.fabrica_sesiones()() as sesion:
    sesion.add_all(
        [
            Reactivo(
                id=1,
                zona="nevera",
                ubicacion="Nevera 2",
                nombre="R1",
                cantidad=5.0,
                unidad="ml",
                concentracion_valor=2.0,
                concentracion_unidad="ml",
                stock_minimo=1.0,
            ),
            Reactivo(
                id=2,
                zona="nevera",
                ubicacion="Nevera 2",
                nombre="R2",
                cantidad=1.5,
                unidad="ml",
                concentracion_valor=1.0,
                concentracion_unidad="ml",
                stock_minimo=0.5,
            ),
            Reactivo(
                id=3,
                zona="Nevera",
                ubicacion="Estante 1",
                nombre="R3",
                cantidad=2.0,
                unidad="ml",
                concentracion_unidad="ml",
            ),
            MaterialBibliografico(
                id=10,
                titulo="Libro",
                categoria="Química",
                estado_prestamo="disponible",
            ),
            Responsable(nombre="Ana Pérez"),
        ]
    )
    sesion.commit()

s = EstadoConsulta()
s.cargar_inventario()
s.seleccionar_responsable("Ana Pérez")
assert s.responsable_activo == "Ana Pérez"

# Abrir el diálogo no modifica datos ni genera bitácora (RF-7, RF-8, RF-32).
with db.fabrica_sesiones()() as sesion:
    assert sesion.scalar(select(func.count()).select_from(HistorialCambio)) == 0
s.abrir_renombrado_catalogo("zona", "Nevera")
assert s.renombrado_catalogo_abierto is True
assert s.renombrado_catalogo_clave == "zona"
assert s.renombrado_catalogo_valor_actual == "nevera"
assert s.renombrado_catalogo_valor_nuevo == ""
assert s.renombrado_catalogo_total == 3
assert s.renombrado_catalogo_error is None
assert s.renombrado_catalogo_etiqueta == "Zona"
assert s._hay_dialogo_modal_abierto() is True
with db.fabrica_sesiones()() as sesion:
    assert {fila.zona for fila in sesion.scalars(select(Reactivo)).all()} == {
        "nevera",
        "Nevera",
    }
    assert sesion.scalar(select(func.count()).select_from(HistorialCambio)) == 0

# Cancelar no modificó nada.
s.cancelar_renombrado_catalogo()
assert s.renombrado_catalogo_abierto is False
assert s.renombrado_catalogo_clave is None
assert s.renombrado_catalogo_valor_actual == ""
assert s.renombrado_catalogo_valor_nuevo == ""
assert s.renombrado_catalogo_total == 0
assert s.renombrado_catalogo_error is None
assert s._hay_dialogo_modal_abierto() is False
with db.fabrica_sesiones()() as sesion:
    assert sesion.scalar(select(func.count()).select_from(HistorialCambio)) == 0

# Corrección de grafía (`nevera` → `Nevera`): reasigna la clase y bitacora.
s.abrir_renombrado_catalogo("zona", "nevera")
s.cambiar_valor_nuevo_catalogo("  Nevera  ")
assert s.renombrado_catalogo_valor_nuevo == "  Nevera  "
s.confirmar_renombrado_catalogo()
assert s.renombrado_catalogo_abierto is False
assert s.renombrado_catalogo_error is None
assert {fila["zona"] for fila in s.reactivos_datos} == {"Nevera"}
with db.fabrica_sesiones()() as sesion:
    reactivos = sesion.scalars(select(Reactivo).order_by(Reactivo.id)).all()
    assert [fila.zona for fila in reactivos] == ["Nevera", "Nevera", "Nevera"]
    # Las cifras exactas no se convierten ni cambian (RF-11, RF-22).
    assert [fila.cantidad for fila in reactivos] == [5.0, 1.5, 2.0]
    assert [fila.concentracion_valor for fila in reactivos] == [2.0, 1.0, None]
    assert [fila.stock_minimo for fila in reactivos] == [1.0, 0.5, None]
    entradas = sesion.scalars(select(HistorialCambio)).all()
    assert len(entradas) == 1
    entrada = entradas[0]
    assert entrada.responsable == "Ana Pérez"
    assert entrada.tipo_accion == "edición de catálogo"
    assert entrada.tipo_registro == "catálogo"
    assert entrada.nombre_registro == "Zona: nevera"
    assert "Valor anterior: «nevera»" in entrada.impacto
    assert "Valor nuevo: «Nevera»" in entrada.impacto
    assert "3 reactivos actualizados" in entrada.impacto

# Historial del estado: acción, registro legible e impacto (RF-12).
assert s.historial_cargado is True
assert len(s.historial_datos) == 1
vista_historial = s.historial_filas_vista[0]
assert vista_historial["tipo_accion"] == "edición de catálogo"
assert vista_historial["registro"] == "Catálogo: Zona: nevera"
assert "Valor anterior: «nevera»" in vista_historial["impacto"]

# Catálogos y KPI reflejan la grafía representativa nueva sin recargar a mano.
assert s.catalogos_vista[0]["valores"] == [
    {"clave": "nevera", "representativa": "Nevera", "total": 3}
]
assert [kpi["etiqueta"] for kpi in s.kpis_reactivos] == [
    "Total",
    "Nevera",
]
assert [kpi["conteo"] for kpi in s.kpis_reactivos] == [3, 3]

# Exportación del historial con la entrada de catálogo legible (RF-12).
s.exportar_historial()
archivos = sorted(
    temporales.glob("inventario-historial-*.xlsx"),
    key=lambda p: (p.stat().st_mtime_ns, p.name),
)
assert archivos
libro = load_workbook(archivos[-1])
hoja = libro.active
try:
    assert [c.value for c in hoja[1]] == [
        encabezado for _campo, encabezado in exportacion.COLUMNAS_HISTORIAL
    ]
    assert hoja.max_row == 2
    assert hoja.cell(row=2, column=2).value == "Ana Pérez"
    assert hoja.cell(row=2, column=3).value == "edición de catálogo"
    assert hoja.cell(row=2, column=4).value == "catálogo"
    assert hoja.cell(row=2, column=5).value == "Zona: nevera"
    assert "Valor anterior: «nevera»" in hoja.cell(row=2, column=6).value
    assert "Valor nuevo: «Nevera»" in hoja.cell(row=2, column=6).value
finally:
    libro.close()

# Renombrar a la misma grafía representativa no cambia ni bitacora (RF-9).
s.abrir_renombrado_catalogo("zona", "Nevera")
s.cambiar_valor_nuevo_catalogo("  Nevera  ")
s.confirmar_renombrado_catalogo()
assert s.renombrado_catalogo_abierto is False
assert s.renombrado_catalogo_error is None
with db.fabrica_sesiones()() as sesion:
    assert sesion.scalar(select(func.count()).select_from(HistorialCambio)) == 1

print("catalogos-renombrado-bitacora-ok")
"""

_SCRIPT_RENOMBRADO_FILTROS = r"""
import os
from pathlib import Path

from sqlalchemy import func, select

from inventario_ibe import db
from inventario_ibe.estado import EstadoConsulta, VALOR_TODAS_UBICACIONES
from inventario_ibe.models import HistorialCambio, MaterialBibliografico, Reactivo, Responsable

ruta = Path(os.environ["INVENTARIO_BD_PRUEBA"])
db.RUTA_BD_POR_DEFECTO = ruta
db.init_db(ruta)

with db.fabrica_sesiones()() as sesion:
    sesion.add_all(
        [
            Reactivo(
                id=1,
                zona="Nevera",
                ubicacion="Nevera 2",
                categoria="Química",
                nombre="R1",
                cantidad=5.0,
                unidad="ml",
                concentracion_valor=2.0,
                concentracion_unidad="ml",
                stock_minimo=1.0,
            ),
            Reactivo(
                id=2,
                zona="Nevera",
                ubicacion="Nevera 2",
                categoria="Química",
                nombre="R2",
                cantidad=1.0,
                unidad="ml",
                concentracion_valor=1.0,
                concentracion_unidad="ml",
            ),
            Reactivo(
                id=3,
                zona="Nevera",
                ubicacion="Estante 1",
                categoria="Otra",
                nombre="R3",
                cantidad=2.0,
                unidad="ml",
                concentracion_unidad="ml",
            ),
            MaterialBibliografico(
                id=10,
                titulo="Libro",
                categoria="Química",
                estado_prestamo="disponible",
            ),
            Responsable(nombre="Ana Pérez"),
        ]
    )
    sesion.commit()

s = EstadoConsulta()
s.cargar_inventario()
s.seleccionar_responsable("Ana Pérez")

# Filtros activos antes del renombrado: zona, ubicación, página fuera de rango
# y categoría de Biblioteca que no pertenece al catálogo renombrado.
s.r_zona = "Nevera"
s.r_ubicacion = "Nevera 2"
s.r_pagina = 99
s.b_categoria = "Química"

# Renombrar categoría de Reactivos no toca la categoría de Biblioteca (RF-3).
s.abrir_renombrado_catalogo("categoria_reactivo", "Química")
assert s.renombrado_catalogo_total == 2
s.cambiar_valor_nuevo_catalogo("Ácidos")
s.confirmar_renombrado_catalogo()
assert s.renombrado_catalogo_error is None
with db.fabrica_sesiones()() as sesion:
    assert sesion.get(Reactivo, 1).categoria == "Ácidos"
    assert sesion.get(Reactivo, 2).categoria == "Ácidos"
    assert sesion.get(Reactivo, 3).categoria == "Otra"
    assert sesion.get(MaterialBibliografico, 10).categoria == "Química"
por_clave = {c["clave"]: c["valores"] for c in s.catalogos_vista}
assert any(v["representativa"] == "Ácidos" and v["total"] == 2 for v in por_clave["categoria_reactivo"])
assert por_clave["categoria_biblioteca"] == [
    {"clave": "química", "representativa": "Química", "total": 1}
]

# Renombrar la zona actualiza el filtro de zona, conserva el resto y ajusta la página.
s.abrir_renombrado_catalogo("zona", "Nevera")
s.cambiar_valor_nuevo_catalogo("Congelador")
s.confirmar_renombrado_catalogo()
assert s.renombrado_catalogo_error is None
assert s.r_zona == "Congelador"
assert s.r_ubicacion == "Nevera 2"
assert s.r_pagina == 1
assert s.b_categoria == "Química"
assert s.resultado_reactivos["total"] == 2
assert [kpi["etiqueta"] for kpi in s.kpis_reactivos] == [
    "Total",
    "Congelador",
]
grupos = s.grupos_ubicacion_reactivos
assert [grupo["zona"] for grupo in grupos] == ["Congelador"]
assert [opcion["etiqueta"] for opcion in grupos[0]["ubicaciones"]] == [
    "Estante 1",
    "Nevera 2",
]
assert s.r_ubicacion_selector != VALOR_TODAS_UBICACIONES

# Renombrar la ubicación actualiza el filtro de ubicación y no toca la zona.
s.abrir_renombrado_catalogo("ubicacion", "Nevera 2")
assert s.renombrado_catalogo_total == 2
s.cambiar_valor_nuevo_catalogo("Nevera nueva")
s.confirmar_renombrado_catalogo()
assert s.renombrado_catalogo_error is None
assert s.r_ubicacion == "Nevera nueva"
assert s.r_zona == "Congelador"
with db.fabrica_sesiones()() as sesion:
    assert sesion.get(Reactivo, 1).ubicacion == "Nevera nueva"
    assert sesion.get(Reactivo, 2).ubicacion == "Nevera nueva"
    assert sesion.get(Reactivo, 3).ubicacion == "Estante 1"

# Renombrar la unidad de cantidad no convierte cifras ni toca la de concentración.
s.abrir_renombrado_catalogo("unidad_cantidad", "ml")
assert s.renombrado_catalogo_total == 3
s.cambiar_valor_nuevo_catalogo("mL")
s.confirmar_renombrado_catalogo()
assert s.renombrado_catalogo_error is None
with db.fabrica_sesiones()() as sesion:
    reactivos = sesion.scalars(select(Reactivo).order_by(Reactivo.id)).all()
    assert [fila.unidad for fila in reactivos] == ["mL", "mL", "mL"]
    assert [fila.concentracion_unidad for fila in reactivos] == ["ml", "ml", "ml"]
    assert [fila.cantidad for fila in reactivos] == [5.0, 1.0, 2.0]
    assert [fila.stock_minimo for fila in reactivos] == [1.0, None, None]
por_clave = {c["clave"]: c["valores"] for c in s.catalogos_vista}
assert [v["representativa"] for v in por_clave["unidad_cantidad"]] == ["mL"]
assert [v["representativa"] for v in por_clave["unidad_concentracion"]] == ["ml"]

# Renombrar categoría de Biblioteca actualiza su filtro y su KPI.
s.abrir_renombrado_catalogo("categoria_biblioteca", "Química")
s.cambiar_valor_nuevo_catalogo("Física")
s.confirmar_renombrado_catalogo()
assert s.renombrado_catalogo_error is None
assert s.b_categoria == "Física"
assert [fila["categoria"] for fila in s.biblioteca_datos] == ["Física"]
with db.fabrica_sesiones()() as sesion:
    assert sesion.get(MaterialBibliografico, 10).categoria == "Física"
    assert sesion.get(Reactivo, 1).categoria == "Ácidos"
assert [kpi["etiqueta"] for kpi in s.kpis_biblioteca] == [
    "Total",
    "Física",
]
with db.fabrica_sesiones()() as sesion:
    entradas = sesion.scalars(select(HistorialCambio)).all()
    assert len(entradas) == 5
    assert all(e.tipo_accion == "edición de catálogo" for e in entradas)
    assert all(e.tipo_registro == "catálogo" for e in entradas)
print("catalogos-renombrado-filtros-ok")
"""

_SCRIPT_RECHAZOS = r"""
import os
from pathlib import Path

from sqlalchemy import delete, func, select

from inventario_ibe import db, escritura
from inventario_ibe.estado import (
    MENSAJE_SELECCIONAR_RESPONSABLE,
    EstadoConsulta,
)
from inventario_ibe.models import HistorialCambio, Reactivo, Responsable

ruta = Path(os.environ["INVENTARIO_BD_PRUEBA"])
db.RUTA_BD_POR_DEFECTO = ruta
db.init_db(ruta)

with db.fabrica_sesiones()() as sesion:
    sesion.add_all(
        [
            Reactivo(
                id=1,
                zona="Nevera",
                ubicacion="Nevera 2",
                nombre="A",
                unidad="ml",
                concentracion_valor=2.5,
                concentracion_unidad="M",
            ),
            Reactivo(
                id=2,
                zona="Estantes",
                ubicacion="Estante 1",
                nombre="B",
                unidad="L",
                concentracion_valor=None,
                concentracion_unidad="mM",
            ),
            Reactivo(
                id=3,
                zona="Temporal",
                ubicacion="Caja",
                nombre="T",
                unidad="g",
            ),
            Responsable(nombre="Ana"),
        ]
    )
    sesion.commit()


def contar_bitacora():
    with db.fabrica_sesiones()() as sesion:
        return sesion.scalar(select(func.count()).select_from(HistorialCambio)) or 0


def zonas_actuales():
    with db.fabrica_sesiones()() as sesion:
        return {fila.zona for fila in sesion.scalars(select(Reactivo)).all()}


s = EstadoConsulta()
s.cargar_inventario()
s.seleccionar_responsable("Ana")

# Destino duplicado en el mismo catálogo: rechazo sin escribir ni bitacora.
s.abrir_renombrado_catalogo("zona", "Nevera")
s.cambiar_valor_nuevo_catalogo("Estantes")
s.confirmar_renombrado_catalogo()
assert s.renombrado_catalogo_abierto is True
assert "existe" in (s.renombrado_catalogo_error or "").lower()
assert zonas_actuales() == {"Nevera", "Estantes", "Temporal"}
assert contar_bitacora() == 0

# Valor vacío o solo con espacios: rechazo en español sin escribir.
s.cambiar_valor_nuevo_catalogo("   ")
assert s.renombrado_catalogo_error is None
s.confirmar_renombrado_catalogo()
assert s.renombrado_catalogo_abierto is True
assert "vacío" in (s.renombrado_catalogo_error or "").lower()
assert zonas_actuales() == {"Nevera", "Estantes", "Temporal"}
assert contar_bitacora() == 0
s.cancelar_renombrado_catalogo()

# Renombrar una unidad a «Puro» con concentración numérica se rechaza (RF-10).
s.abrir_renombrado_catalogo("unidad_concentracion", "M")
s.cambiar_valor_nuevo_catalogo(" pUrO ")
s.confirmar_renombrado_catalogo()
assert s.renombrado_catalogo_abierto is True
error_puro = s.renombrado_catalogo_error or ""
assert "Puro" in error_puro
assert "1" in error_puro
assert "concentración" in error_puro.lower()
with db.fabrica_sesiones()() as sesion:
    assert sesion.get(Reactivo, 1).concentracion_unidad == "M"
assert contar_bitacora() == 0
s.cancelar_renombrado_catalogo()

# También en el catálogo de unidad de cantidad si hay concentración numérica.
s.abrir_renombrado_catalogo("unidad_cantidad", "ml")
s.cambiar_valor_nuevo_catalogo("Puro")
s.confirmar_renombrado_catalogo()
assert s.renombrado_catalogo_abierto is True
assert "Puro" in (s.renombrado_catalogo_error or "")
with db.fabrica_sesiones()() as sesion:
    assert sesion.get(Reactivo, 1).unidad == "ml"
assert contar_bitacora() == 0
s.cancelar_renombrado_catalogo()

# Clase inexistente al confirmar (otro equipo la cambió antes): rechazo (RF-13).
s.abrir_renombrado_catalogo("zona", "Temporal")
assert s.renombrado_catalogo_total == 1
s.cambiar_valor_nuevo_catalogo("Nueva zona")
with db.fabrica_sesiones()() as sesion:
    sesion.get(Reactivo, 3).zona = "Otra"
    sesion.commit()
s.confirmar_renombrado_catalogo()
assert s.renombrado_catalogo_abierto is True
assert "existe" in (s.renombrado_catalogo_error or "").lower()
assert zonas_actuales() == {"Nevera", "Estantes", "Otra"}
assert contar_bitacora() == 0
s.cancelar_renombrado_catalogo()

# Valor representativo idéntico no es error ni genera bitácora (RF-9).
s.abrir_renombrado_catalogo("zona", "Nevera")
s.cambiar_valor_nuevo_catalogo("  Nevera  ")
s.confirmar_renombrado_catalogo()
assert s.renombrado_catalogo_abierto is False
assert s.renombrado_catalogo_error is None
assert contar_bitacora() == 0

# Responsable activo caducado entre abrir y confirmar: bloqueo y aviso (RF-29, RF-16).
s.abrir_renombrado_catalogo("zona", "Nevera")
s.cambiar_valor_nuevo_catalogo("Congelador")
with db.fabrica_sesiones()() as sesion:
    sesion.execute(delete(Responsable))
    sesion.commit()
s.confirmar_renombrado_catalogo()
assert s.responsable_activo is None
assert s.responsable_recordado == ""
assert s.renombrado_catalogo_abierto is True
mensaje = s.renombrado_catalogo_error or s.aviso_responsable_modal or ""
assert MENSAJE_SELECCIONAR_RESPONSABLE in mensaje or "responsable" in mensaje.lower()
assert zonas_actuales() == {"Nevera", "Estantes", "Otra"}
assert contar_bitacora() == 0
s.cancelar_renombrado_catalogo()

# Sin responsable activo no se abre el diálogo de renombrado (RF-16, RF-29).
v = EstadoConsulta()
v.cargar_inventario()
assert v.responsable_activo is None
v.abrir_renombrado_catalogo("zona", "Nevera")
assert v.renombrado_catalogo_abierto is False
assert "responsable" in (v.responsable_error or "").lower()

# Restaurar responsable y simular error de base de datos en el renombrado.
with db.fabrica_sesiones()() as sesion:
    sesion.add(Responsable(nombre="Ana"))
    sesion.commit()
s.cargar_responsables()
s.seleccionar_responsable("Ana")
s.abrir_renombrado_catalogo("zona", "Nevera")
s.cambiar_valor_nuevo_catalogo("Congelador")
original = escritura.renombrar_valor_catalogo


def fallar(*args, **kwargs):
    raise RuntimeError("fallo simulado de base de datos")


escritura.renombrar_valor_catalogo = fallar
try:
    s.confirmar_renombrado_catalogo()
    assert s.renombrado_catalogo_abierto is True
    error_bd = s.renombrado_catalogo_error or ""
    assert "No se pudo" in error_bd
    assert "catálogo" in error_bd.lower()
    assert "Traceback" not in error_bd
    assert zonas_actuales() == {"Nevera", "Estantes", "Otra"}
    assert contar_bitacora() == 0
finally:
    escritura.renombrar_valor_catalogo = original
s.cancelar_renombrado_catalogo()
print("catalogos-rechazos-ok")
"""

_SCRIPT_HAY_FILTROS = r"""
import os
from pathlib import Path

from inventario_ibe import db
from inventario_ibe.estado import EstadoConsulta, VALOR_TODAS_UBICACIONES
from inventario_ibe.models import MaterialBibliografico, Reactivo

ruta = Path(os.environ["INVENTARIO_BD_PRUEBA"])
db.RUTA_BD_POR_DEFECTO = ruta
db.init_db(ruta)

with db.fabrica_sesiones()() as sesion:
    sesion.add(
        Reactivo(
            zona="Nevera",
            ubicacion="Nevera 2",
            nombre="Agua",
            cantidad=1.0,
            unidad="ml",
        )
    )
    sesion.add(
        MaterialBibliografico(
            titulo="Libro",
            categoria="Química",
            estado_prestamo="disponible",
        )
    )
    sesion.commit()

s = EstadoConsulta()
s.cargar_inventario()
assert s.hay_filtros_reactivos is False
assert s.hay_filtros_biblioteca is False

s.cambiar_busqueda_reactivos("   ")
assert s.hay_filtros_reactivos is False
s.cambiar_busqueda_reactivos("agua")
assert s.hay_filtros_reactivos is True
s.limpiar_filtros_reactivos()
assert s.hay_filtros_reactivos is False

s.r_zona = "Total de reactivos"
assert s.hay_filtros_reactivos is True
s.r_zona = "Total"
assert s.hay_filtros_reactivos is True
s.r_zona = None
s.aplicar_tarjeta_zona("Nevera")
assert s.hay_filtros_reactivos is True
s.aplicar_tarjeta_zona(None)
assert s.hay_filtros_reactivos is False

s.r_ubicacion = "Todas las ubicaciones"
assert s.hay_filtros_reactivos is False
s.r_ubicacion = None
s.seleccionar_ubicacion_reactivos(VALOR_TODAS_UBICACIONES)
assert s.r_ubicacion is None
assert s.hay_filtros_reactivos is False
s.r_ubicacion = "Nevera 2"
assert s.hay_filtros_reactivos is True
s.limpiar_filtros_reactivos()

s.establecer_riesgo_alto_reactivos(True)
assert s.hay_filtros_reactivos is True
s.establecer_riesgo_alto_reactivos(False)
assert s.hay_filtros_reactivos is False
s.establecer_solo_stock_bajo_reactivos(True)
assert s.hay_filtros_reactivos is True
s.limpiar_filtros_reactivos()
assert s.hay_filtros_reactivos is False

# Biblioteca independiente.
s.b_busqueda = "   "
assert s.hay_filtros_biblioteca is False
s.b_busqueda = "libro"
assert s.hay_filtros_biblioteca is True
s.limpiar_filtros_biblioteca()
assert s.hay_filtros_biblioteca is False
s.b_categoria = "Total de Biblioteca"
assert s.hay_filtros_biblioteca is True
s.b_categoria = "Total"
assert s.hay_filtros_biblioteca is True
s.b_categoria = None
s.aplicar_tarjeta_categoria("Química")
assert s.hay_filtros_biblioteca is True
assert s.hay_filtros_reactivos is False

# Limpiar Biblioteca no altera los filtros de Reactivos.
s.establecer_solo_stock_bajo_reactivos(True)
s.limpiar_filtros_biblioteca()
assert s.hay_filtros_biblioteca is False
assert s.hay_filtros_reactivos is True
s.limpiar_filtros_reactivos()
assert s.hay_filtros_reactivos is False
print("catalogos-hay-filtros-ok")
"""

_SCRIPT_RENOMBRAR_RESPONSABLE = r"""
import os
from datetime import datetime
from pathlib import Path

from sqlalchemy import delete, func, select

from inventario_ibe import db, escritura
from inventario_ibe.estado import MENSAJE_SELECCIONAR_RESPONSABLE, EstadoConsulta
from inventario_ibe.models import HistorialCambio, Responsable

ruta = Path(os.environ["INVENTARIO_BD_PRUEBA"])
db.RUTA_BD_POR_DEFECTO = ruta
db.init_db(ruta)

with db.fabrica_sesiones()() as sesion:
    sesion.add_all([Responsable(nombre="Ana Pérez"), Responsable(nombre="Beto")])
    base = datetime(2026, 1, 1, 12, 0, 0)
    sesion.add_all(
        [
            HistorialCambio(
                fecha_hora=base,
                responsable="Ana Pérez",
                tipo_accion="creación",
                tipo_registro="reactivo",
                nombre_registro="R1",
                impacto="Impacto 1",
            ),
            HistorialCambio(
                fecha_hora=base,
                responsable="Ana Pérez",
                tipo_accion="edición",
                tipo_registro="reactivo",
                nombre_registro="R2",
                impacto="Impacto 2",
            ),
        ]
    )
    sesion.commit()


def responsables_db():
    with db.fabrica_sesiones()() as sesion:
        return sorted(sesion.scalars(select(Responsable.nombre)).all())


def contar_bitacora():
    with db.fabrica_sesiones()() as sesion:
        return sesion.scalar(select(func.count()).select_from(HistorialCambio)) or 0


def nombres_historial():
    with db.fabrica_sesiones()() as sesion:
        return [
            fila.responsable
            for fila in sesion.scalars(
                select(HistorialCambio).order_by(HistorialCambio.id)
            ).all()
        ]


s = EstadoConsulta()
s.cargar_inventario()
s.seleccionar_responsable("Ana Pérez")

# Abrir el diálogo precarga el nombre actual sin modificar la tabla (RF-28).
s.abrir_popover_responsable(True)
s.abrir_renombrar_responsable("Ana Pérez")
assert s.responsable_renombrar_abierto is True
assert s.responsable_a_renombrar == "Ana Pérez"
assert s.responsable_nombre_nuevo == "Ana Pérez"
assert s.responsable_renombrar_error is None
assert s.popover_responsable_abierto is False
assert s._hay_dialogo_modal_abierto() is True
assert responsables_db() == ["Ana Pérez", "Beto"]
assert contar_bitacora() == 2

# Cancelar no modifica nada.
s.cancelar_renombrar_responsable()
assert s.responsable_renombrar_abierto is False
assert s.responsable_a_renombrar is None
assert s.responsable_nombre_nuevo == ""
assert s.responsable_renombrar_error is None
assert responsables_db() == ["Ana Pérez", "Beto"]

# Validaciones de nombre vacío y demasiado largo en el diálogo.
s.abrir_renombrar_responsable("Ana Pérez")
s.cambiar_nombre_nuevo_responsable("   ")
s.confirmar_renombrar_responsable()
assert s.responsable_renombrar_abierto is True
assert "vacío" in (s.responsable_renombrar_error or "").lower()
assert responsables_db() == ["Ana Pérez", "Beto"]
s.cambiar_nombre_nuevo_responsable("a" * 61)
s.confirmar_renombrar_responsable()
assert "60" in (s.responsable_renombrar_error or "")
assert responsables_db() == ["Ana Pérez", "Beto"]

# Duplicado (sin distinguir mayúsculas ni espacios): rechazo sin fusionar.
s.cambiar_nombre_nuevo_responsable("  beto ")
s.confirmar_renombrar_responsable()
assert s.responsable_renombrar_abierto is True
assert "existe" in (s.responsable_renombrar_error or "").lower()
assert responsables_db() == ["Ana Pérez", "Beto"]
assert s.responsable_activo == "Ana Pérez"
s.cancelar_renombrar_responsable()

# Renombrar un responsable no activo actualiza la lista y conserva el activo.
s.abrir_renombrar_responsable("Beto")
s.cambiar_nombre_nuevo_responsable("  Carla  ")
s.confirmar_renombrar_responsable()
assert s.responsable_renombrar_abierto is False
assert s.responsable_renombrar_error is None
assert responsables_db() == ["Ana Pérez", "Carla"]
assert s.responsables == ["Ana Pérez", "Carla"]
assert s.responsable_activo == "Ana Pérez"
assert s.responsable_recordado == "Ana Pérez"
assert contar_bitacora() == 2
assert nombres_historial() == ["Ana Pérez", "Ana Pérez"]

# Renombrar el responsable activo actualiza activo y recordado; la bitácora
# histórica conserva el nombre anterior y no se genera entrada nueva (RF-28).
s.abrir_renombrar_responsable("Ana Pérez")
s.cambiar_nombre_nuevo_responsable("Ana Gómez")
s.confirmar_renombrar_responsable()
assert s.responsable_renombrar_abierto is False
assert s.responsable_renombrar_error is None
assert responsables_db() == ["Ana Gómez", "Carla"]
assert s.responsables == ["Ana Gómez", "Carla"]
assert s.responsable_activo == "Ana Gómez"
assert s.responsable_recordado == "Ana Gómez"
assert contar_bitacora() == 2
assert nombres_historial() == ["Ana Pérez", "Ana Pérez"]

# Misma identidad que el nombre actual: no escribe ni altera el activo.
s.abrir_renombrar_responsable("Ana Gómez")
s.cambiar_nombre_nuevo_responsable("  ana   gómez ")
s.confirmar_renombrar_responsable()
assert s.responsable_renombrar_abierto is False
assert s.responsable_renombrar_error is None
assert responsables_db() == ["Ana Gómez", "Carla"]
assert s.responsable_activo == "Ana Gómez"
assert s.responsable_recordado == "Ana Gómez"

# Responsable activo caducado entre abrir y guardar: bloqueo sin escribir (RF-29).
s.abrir_renombrar_responsable("Carla")
s.cambiar_nombre_nuevo_responsable("Carla 2")
with db.fabrica_sesiones()() as sesion:
    for fila in sesion.scalars(select(Responsable)).all():
        if fila.nombre == "Ana Gómez":
            sesion.delete(fila)
    sesion.commit()
s.confirmar_renombrar_responsable()
assert s.responsable_renombrar_abierto is True
assert s.responsable_activo is None
assert s.responsable_recordado == ""
mensaje = s.responsable_renombrar_error or s.aviso_responsable_modal or ""
assert "responsable" in mensaje.lower()
assert responsables_db() == ["Carla"]
assert contar_bitacora() == 2
s.cancelar_renombrar_responsable()

# Sin responsable activo vigente no se abre el diálogo de renombrado (RF-27, RF-29).
s.cargar_responsables()
assert s.responsable_activo is None
s.abrir_renombrar_responsable("Carla")
assert s.responsable_renombrar_abierto is False
assert "responsable" in (s.responsable_error or "").lower()

# Error de base de datos al guardar: mensaje en español sin traza ni cambios.
s.seleccionar_responsable("Carla")
s.abrir_renombrar_responsable("Carla")
s.cambiar_nombre_nuevo_responsable("Carla 3")
original = escritura.renombrar_responsable


def fallar(*args, **kwargs):
    raise RuntimeError("fallo simulado")


escritura.renombrar_responsable = fallar
try:
    s.confirmar_renombrar_responsable()
    assert s.responsable_renombrar_abierto is True
    error_bd = s.responsable_renombrar_error or ""
    assert "No se pudo" in error_bd
    assert "responsable" in error_bd.lower()
    assert "Traceback" not in error_bd
    assert responsables_db() == ["Carla"]
finally:
    escritura.renombrar_responsable = original
s.cancelar_renombrar_responsable()
print("catalogos-renombrar-responsable-ok")
"""

_SCRIPT_ELIMINAR_RESPONSABLE = r"""
import os
from datetime import datetime
from pathlib import Path

from sqlalchemy import delete, func, select

from inventario_ibe import db, escritura
from inventario_ibe.estado import VALOR_SIN_RESPONSABLE, EstadoConsulta
from inventario_ibe.models import HistorialCambio, Responsable

ruta = Path(os.environ["INVENTARIO_BD_PRUEBA"])
db.RUTA_BD_POR_DEFECTO = ruta
db.init_db(ruta)

with db.fabrica_sesiones()() as sesion:
    sesion.add_all(
        [
            Responsable(nombre="Ana Pérez"),
            Responsable(nombre="Beto"),
            Responsable(nombre="Carla"),
        ]
    )
    base = datetime(2026, 1, 1, 12, 0, 0)
    sesion.add_all(
        [
            HistorialCambio(
                fecha_hora=base,
                responsable="Ana Pérez",
                tipo_accion="creación",
                tipo_registro="reactivo",
                nombre_registro="R1",
                impacto="Impacto 1",
            ),
            HistorialCambio(
                fecha_hora=base,
                responsable="Ana Pérez",
                tipo_accion="edición",
                tipo_registro="reactivo",
                nombre_registro="R2",
                impacto="Impacto 2",
            ),
            HistorialCambio(
                fecha_hora=base,
                responsable="Beto",
                tipo_accion="creación",
                tipo_registro="bibliográfico",
                nombre_registro="L1",
                impacto="Impacto 3",
            ),
        ]
    )
    sesion.commit()


def responsables_db():
    with db.fabrica_sesiones()() as sesion:
        return sorted(sesion.scalars(select(Responsable.nombre)).all())


def contar_bitacora():
    with db.fabrica_sesiones()() as sesion:
        return sesion.scalar(select(func.count()).select_from(HistorialCambio)) or 0


def nombres_historial():
    with db.fabrica_sesiones()() as sesion:
        return sorted(
            fila.responsable
            for fila in sesion.scalars(select(HistorialCambio)).all()
        )


s = EstadoConsulta()
s.cargar_inventario()
s.seleccionar_responsable("Ana Pérez")

# Diálogo de eliminación del activo con entradas en bitácora: avisos (RF-30).
s.abrir_popover_responsable(True)
s.abrir_eliminar_responsable("Ana Pérez")
assert s.responsable_eliminar_abierto is True
assert s.responsable_a_eliminar == "Ana Pérez"
assert s.responsable_eliminar_entradas == 2
assert s.responsable_eliminar_error is None
assert s.popover_responsable_abierto is False
mensaje = s.responsable_eliminar_mensaje
assert "Ana Pérez" in mensaje
assert "activo" in mensaje.lower()
assert "2 entradas" in mensaje
assert "conservarán su nombre" in mensaje
assert "bitácora" in mensaje.lower()

# Cancelar no modifica tabla ni bitácora.
s.cancelar_eliminar_responsable()
assert s.responsable_eliminar_abierto is False
assert s.responsable_a_eliminar is None
assert s.responsable_eliminar_entradas == 0
assert s.responsable_eliminar_error is None
assert responsables_db() == ["Ana Pérez", "Beto", "Carla"]
assert contar_bitacora() == 3

# No activo con 1 entrada: aviso sin mención de «activo» y confirmación limpia.
s.abrir_eliminar_responsable("Beto")
assert s.responsable_eliminar_entradas == 1
mensaje_beto = s.responsable_eliminar_mensaje
assert "Beto" in mensaje_beto
assert "1 entrada" in mensaje_beto
assert "conservará su nombre" in mensaje_beto
assert "activo" not in mensaje_beto.lower()
s.confirmar_eliminar_responsable()
assert s.responsable_eliminar_abierto is False
assert s.responsable_eliminar_error is None
assert responsables_db() == ["Ana Pérez", "Carla"]
assert s.responsables == ["Ana Pérez", "Carla"]
assert s.responsable_activo == "Ana Pérez"
assert s.responsable_recordado == "Ana Pérez"
assert contar_bitacora() == 3
assert nombres_historial() == ["Ana Pérez", "Ana Pérez", "Beto"]

# Error de base de datos al eliminar: mensaje en español, diálogo abierto.
s.abrir_eliminar_responsable("Ana Pérez")
original = escritura.eliminar_responsable


def fallar(*args, **kwargs):
    raise RuntimeError("fallo simulado")


escritura.eliminar_responsable = fallar
try:
    s.confirmar_eliminar_responsable()
    assert s.responsable_eliminar_abierto is True
    error_bd = s.responsable_eliminar_error or ""
    assert "No se pudo" in error_bd
    assert "responsable" in error_bd.lower()
    assert "Traceback" not in error_bd
    assert responsables_db() == ["Ana Pérez", "Carla"]
    assert s.responsable_activo == "Ana Pérez"
finally:
    escritura.eliminar_responsable = original
s.cancelar_eliminar_responsable()

# Activo caducado entre abrir y confirmar: bloqueo sin eliminar el objetivo (RF-29).
s.abrir_eliminar_responsable("Carla")
with db.fabrica_sesiones()() as sesion:
    for fila in sesion.scalars(select(Responsable)).all():
        if fila.nombre == "Ana Pérez":
            sesion.delete(fila)
    sesion.commit()
s.confirmar_eliminar_responsable()
assert s.responsable_eliminar_abierto is True
assert s.responsable_activo is None
assert s.responsable_recordado == ""
mensaje_error = s.responsable_eliminar_error or s.aviso_responsable_modal or ""
assert "responsable" in mensaje_error.lower()
assert responsables_db() == ["Carla"]
assert contar_bitacora() == 3
s.cancelar_eliminar_responsable()

# Sin responsable activo no se abre el diálogo de eliminación (RF-27, RF-29).
s.cargar_responsables()
assert s.responsable_activo is None
s.abrir_eliminar_responsable("Carla")
assert s.responsable_eliminar_abierto is False
assert "responsable" in (s.responsable_error or "").lower()

# Eliminar el responsable activo limpia activo y recordado y bloquea escrituras.
with db.fabrica_sesiones()() as sesion:
    sesion.add(Responsable(nombre="Ana Pérez"))
    sesion.commit()
s.cargar_responsables()
s.seleccionar_responsable("Ana Pérez")
s.abrir_eliminar_responsable("Ana Pérez")
assert "activo" in s.responsable_eliminar_mensaje.lower()
s.confirmar_eliminar_responsable()
assert s.responsable_eliminar_abierto is False
assert s.responsable_eliminar_error is None
assert responsables_db() == ["Carla"]
assert s.responsables == ["Carla"]
assert s.responsable_activo is None
assert s.responsable_recordado == ""
assert s.puede_escribir is False
assert "responsable" in s.mensaje_sin_responsable.lower()
assert contar_bitacora() == 3
assert nombres_historial() == ["Ana Pérez", "Ana Pérez", "Beto"]

# Eliminar el último responsable deja la lista vacía y el selector «Sin responsable».
s.seleccionar_responsable("Carla")
assert s.responsable_activo == "Carla"
s.abrir_eliminar_responsable("Carla")
assert "activo" in s.responsable_eliminar_mensaje.lower()
assert "entrada" not in s.responsable_eliminar_mensaje.lower()
s.confirmar_eliminar_responsable()
assert responsables_db() == []
assert s.responsables == []
assert s.responsable_activo is None
assert s.responsable_recordado == ""
assert s.puede_escribir is False
assert s.responsable_valor == VALOR_SIN_RESPONSABLE
assert contar_bitacora() == 3
print("catalogos-eliminar-responsable-ok")
"""

_SCRIPT_VIGENCIA = r"""
import os
from pathlib import Path

from sqlalchemy import delete, func, select

from inventario_ibe import db, escritura
from inventario_ibe.estado import (
    MENSAJE_SELECCIONAR_RESPONSABLE,
    EstadoConsulta,
)
from inventario_ibe.models import HistorialCambio, MaterialBibliografico, Reactivo, Responsable

ruta = Path(os.environ["INVENTARIO_BD_PRUEBA"])
db.RUTA_BD_POR_DEFECTO = ruta
db.init_db(ruta)

with db.fabrica_sesiones()() as sesion:
    sesion.add(Responsable(nombre="Ana"))
    reactivo = Reactivo(
        zona="Nevera",
        ubicacion="Nevera 2",
        nombre="Reactivo base",
        cantidad=10.0,
        unidad="ml",
        concentracion_valor=2.0,
        concentracion_unidad="mM",
        stock_minimo=1.0,
    )
    libro = MaterialBibliografico(
        titulo="Libro base",
        categoria="Química",
        estado_prestamo="disponible",
    )
    sesion.add_all([reactivo, libro])
    sesion.commit()
    id_reactivo = reactivo.id
    id_libro = libro.id


def contar(modelo):
    with db.fabrica_sesiones()() as sesion:
        return sesion.scalar(select(func.count()).select_from(modelo)) or 0


def restaurar():
    with db.fabrica_sesiones()() as sesion:
        nombres = {fila.nombre for fila in sesion.scalars(select(Responsable)).all()}
        if "Ana" not in nombres:
            sesion.add(Responsable(nombre="Ana"))
            sesion.commit()
    s.cargar_responsables()
    s.seleccionar_responsable("Ana")
    assert s.responsable_activo == "Ana"


def caducar():
    with db.fabrica_sesiones()() as sesion:
        for fila in sesion.scalars(select(Responsable)).all():
            if fila.nombre == "Ana":
                sesion.delete(fila)
        sesion.commit()
    assert s.responsable_activo == "Ana"
    s.responsable_recordado = "Ana"


def comprobar_guardia():
    assert s.responsable_activo is None
    assert s.responsable_recordado == ""
    assert s.puede_escribir is False
    mensaje = (
        s.aviso_responsable_modal
        or s.responsable_error
        or s.renombrado_catalogo_error
        or s.responsable_renombrar_error
        or s.responsable_eliminar_error
        or ""
    )
    assert MENSAJE_SELECCIONAR_RESPONSABLE in mensaje or "responsable" in mensaje.lower()


s = EstadoConsulta()
s.cargar_inventario()
s.seleccionar_responsable("Ana")
assert s.puede_escribir is True

# Crear reactivo: bloqueado si el activo ya no está en la tabla.
s.abrir_formulario_nuevo("reactivos")
s.cambiar_campo_formulario("nombre", "Nuevo reactivo")
s.cambiar_campo_formulario("zona", "Nevera")
s.cambiar_campo_formulario("cantidad", "5")
caducar()
s.guardar_formulario()
comprobar_guardia()
assert contar(Reactivo) == 1
assert contar(HistorialCambio) == 0
assert s.formulario_abierto is True
s.cerrar_formulario()

# Editar reactivo desde la ficha: bloqueado sin modificar el registro.
restaurar()
s.abrir_ficha(id_reactivo, "reactivos")
s.abrir_formulario_editar()
assert s.ficha_modo == "editar"
s.cambiar_campo_formulario("nombre", "Reactivo cambiado")
caducar()
s.guardar_formulario()
comprobar_guardia()
with db.fabrica_sesiones()() as sesion:
    assert sesion.get(Reactivo, id_reactivo).nombre == "Reactivo base"
assert contar(HistorialCambio) == 0
assert s.ficha_abierta is True
assert s.ficha_modo == "editar"
s.cerrar_ficha()

# Eliminar reactivo: bloqueado sin eliminar ni bitacorar.
restaurar()
s.abrir_ficha(id_reactivo, "reactivos")
s.pedir_eliminacion()
assert s.eliminacion_abierto is True
caducar()
s.confirmar_eliminacion()
comprobar_guardia()
assert s.eliminacion_abierto is False
assert contar(Reactivo) == 1
assert contar(HistorialCambio) == 0

# Crear Biblioteca: bloqueado sin escribir.
restaurar()
s.abrir_formulario_nuevo("biblioteca")
s.cambiar_campo_formulario("titulo", "Nuevo libro")
s.cambiar_campo_formulario("categoria", "Química")
caducar()
s.guardar_formulario()
comprobar_guardia()
assert contar(MaterialBibliografico) == 1
assert contar(HistorialCambio) == 0
s.cerrar_formulario()

# Editar Biblioteca: bloqueado sin modificar.
restaurar()
s.abrir_ficha(id_libro, "biblioteca")
s.abrir_formulario_editar()
s.cambiar_campo_formulario("titulo", "Libro cambiado")
caducar()
s.guardar_formulario()
comprobar_guardia()
with db.fabrica_sesiones()() as sesion:
    assert sesion.get(MaterialBibliografico, id_libro).titulo == "Libro base"
assert contar(HistorialCambio) == 0
s.cerrar_ficha()

# Eliminar Biblioteca: bloqueado sin eliminar.
restaurar()
s.abrir_ficha(id_libro, "biblioteca")
s.pedir_eliminacion()
caducar()
s.confirmar_eliminacion()
comprobar_guardia()
assert contar(MaterialBibliografico) == 1
assert contar(HistorialCambio) == 0

# Descuento de consumo: bloqueado sin restar cantidad.
restaurar()
s.abrir_ficha(id_reactivo, "reactivos")
s.abrir_descuento()
assert s.ficha_modo == "descontar"
s.cambiar_cantidad_descuento("1")
caducar()
s.aplicar_descuento_ui()
comprobar_guardia()
with db.fabrica_sesiones()() as sesion:
    assert sesion.get(Reactivo, id_reactivo).cantidad == 10.0
assert contar(HistorialCambio) == 0
s.cancelar_descuento()
s.cerrar_ficha()

# Importación confirmada: bloqueada sin insertar registros ni bitacora.
restaurar()
s.importacion_abierto = True
s.importacion_paso = "resumen"
s.importacion_resumen = {
    "estado": "valida",
    "registros": [{"nombre": "Importado", "zona": "Nevera"}],
    "leidas": 1,
    "validas": 1,
    "avisos": 0,
    "duplicados": 0,
    "nombre_archivo": "lote.xlsx",
}
caducar()
s.confirmar_importacion()
comprobar_guardia()
assert contar(Reactivo) == 1
assert contar(HistorialCambio) == 0
s.importacion_abierto = False
s.importacion_paso = "inactivo"
s.importacion_resumen = {}

# Renombrado de catálogo: bloqueado sin modificar registros ni bitacora.
restaurar()
s.abrir_renombrado_catalogo("zona", "Nevera")
s.cambiar_valor_nuevo_catalogo("Congelador")
caducar()
s.confirmar_renombrado_catalogo()
comprobar_guardia()
with db.fabrica_sesiones()() as sesion:
    assert {fila.zona for fila in sesion.scalars(select(Reactivo)).all()} == {"Nevera"}
assert contar(HistorialCambio) == 0
s.cancelar_renombrado_catalogo()

# Renombrar responsable: bloqueado sin modificar la tabla.
with db.fabrica_sesiones()() as sesion:
    sesion.add(Responsable(nombre="Beto"))
    sesion.commit()
restaurar()
s.abrir_renombrar_responsable("Beto")
s.cambiar_nombre_nuevo_responsable("Carla")
caducar()
s.confirmar_renombrar_responsable()
comprobar_guardia()
with db.fabrica_sesiones()() as sesion:
    assert sorted(sesion.scalars(select(Responsable.nombre)).all()) == ["Beto"]
s.cancelar_renombrar_responsable()

# Eliminar responsable: bloqueado sin eliminar la fila objetivo.
restaurar()
s.abrir_eliminar_responsable("Beto")
caducar()
s.confirmar_eliminar_responsable()
comprobar_guardia()
with db.fabrica_sesiones()() as sesion:
    assert sorted(sesion.scalars(select(Responsable.nombre)).all()) == ["Beto"]
s.cancelar_eliminar_responsable()

# Si el activo coincide con la tabla con otra grafía, se usa la vigente.
restaurar()
s.responsable_activo = "  ana  "
s.responsable_recordado = "  ana  "
assert s.exigir_responsable_activo() == "Ana"
assert s.responsable_activo == "Ana"
assert s.responsable_recordado == "Ana"
assert s.responsable_error is None
assert s.aviso_responsable_modal is None

# Un fallo de lectura de la BD al comprobar la vigencia no limpia el activo ni
# permite escribir (RF-29): solo un responsable inexistente lo limpia.
restaurar()
s.abrir_formulario_nuevo("reactivos")
s.cambiar_campo_formulario("nombre", "Nuevo reactivo")
s.cambiar_campo_formulario("zona", "Nevera")
original_buscar = escritura.buscar_responsable


def fallar_busqueda(*args, **kwargs):
    raise RuntimeError("fallo simulado de lectura")


escritura.buscar_responsable = fallar_busqueda
try:
    s.guardar_formulario()
    assert s.responsable_activo == "Ana"
    assert s.responsable_recordado == "Ana"
    assert s.puede_escribir is True
    assert "No se pudo" in (s.responsable_error or "")
    assert "Traceback" not in (s.responsable_error or "")
    assert s.formulario_abierto is True
    assert contar(Reactivo) == 1
    assert contar(HistorialCambio) == 0
finally:
    escritura.buscar_responsable = original_buscar
s.cerrar_formulario()

# El alta de responsable nuevo queda exceptuada de la guardia (RF-29).
with db.fabrica_sesiones()() as sesion:
    sesion.execute(delete(Responsable))
    sesion.commit()
nueva = EstadoConsulta()
nueva.cargar_inventario()
assert nueva.responsable_activo is None
nueva.responsable_entrada = "Carla"
nueva.agregar_responsable()
assert nueva.responsable_activo == "Carla"
assert contar(Responsable) == 1

# Abrir los diálogos nuevos sin responsable activo queda bloqueado.
v = EstadoConsulta()
v.cargar_inventario()
v.abrir_renombrado_catalogo("zona", "Nevera")
assert v.renombrado_catalogo_abierto is False
assert "responsable" in (v.responsable_error or "").lower()
v.abrir_renombrar_responsable("Carla")
assert v.responsable_renombrar_abierto is False
v.abrir_eliminar_responsable("Carla")
assert v.responsable_eliminar_abierto is False
print("catalogos-vigencia-ok")
"""

_SCRIPT_ERROR_LECTURA_DIALOGOS = r"""
import os
from pathlib import Path

from sqlalchemy import func, select

from inventario_ibe import db, escritura
from inventario_ibe.estado import (
    MENSAJE_SELECCIONAR_RESPONSABLE,
    EstadoConsulta,
)
from inventario_ibe.models import HistorialCambio, Reactivo, Responsable

ruta = Path(os.environ["INVENTARIO_BD_PRUEBA"])
db.RUTA_BD_POR_DEFECTO = ruta
db.init_db(ruta)

with db.fabrica_sesiones()() as sesion:
    sesion.add_all(
        [
            Reactivo(
                id=1,
                zona="Nevera",
                ubicacion="Nevera 2",
                nombre="R1",
                unidad="ml",
            ),
            Responsable(nombre="Ana"),
        ]
    )
    sesion.commit()


def responsables_db():
    with db.fabrica_sesiones()() as sesion:
        return sorted(sesion.scalars(select(Responsable.nombre)).all())


def zonas_db():
    with db.fabrica_sesiones()() as sesion:
        return {fila.zona for fila in sesion.scalars(select(Reactivo)).all()}


def contar_bitacora():
    with db.fabrica_sesiones()() as sesion:
        return sesion.scalar(select(func.count()).select_from(HistorialCambio)) or 0


def fallar_lectura(*args, **kwargs):
    raise RuntimeError("fallo simulado de lectura")


def comprobar_error_lectura(error, aviso):
    assert MENSAJE_SELECCIONAR_RESPONSABLE not in (error or "")
    assert "No se pudo" in (error or "")
    assert "responsable activo" in (error or "").lower()
    assert "Traceback" not in (error or "")
    assert "No se pudo" in (aviso or "")


s = EstadoConsulta()
s.cargar_inventario()
s.seleccionar_responsable("Ana")
original_buscar = escritura.buscar_responsable

# (a) Renombrar catálogo con fallo de lectura del responsable activo (RF-29).
s.abrir_renombrado_catalogo("zona", "Nevera")
s.cambiar_valor_nuevo_catalogo("Congelador")
escritura.buscar_responsable = fallar_lectura
try:
    s.confirmar_renombrado_catalogo()
finally:
    escritura.buscar_responsable = original_buscar
assert s.renombrado_catalogo_abierto is True
assert s.responsable_activo == "Ana"
comprobar_error_lectura(s.renombrado_catalogo_error, s.aviso_responsable_modal)
assert zonas_db() == {"Nevera"}
assert contar_bitacora() == 0
s.cancelar_renombrado_catalogo()

# (b) Renombrar responsable con fallo de lectura del responsable activo.
s.abrir_renombrar_responsable("Ana")
s.cambiar_nombre_nuevo_responsable("Ana 2")
escritura.buscar_responsable = fallar_lectura
try:
    s.confirmar_renombrar_responsable()
finally:
    escritura.buscar_responsable = original_buscar
assert s.responsable_renombrar_abierto is True
assert s.responsable_activo == "Ana"
comprobar_error_lectura(
    s.responsable_renombrar_error, s.aviso_responsable_modal
)
assert responsables_db() == ["Ana"]
assert contar_bitacora() == 0
s.cancelar_renombrar_responsable()

# (c) Eliminar responsable con fallo de lectura del responsable activo.
s.abrir_eliminar_responsable("Ana")
escritura.buscar_responsable = fallar_lectura
try:
    s.confirmar_eliminar_responsable()
finally:
    escritura.buscar_responsable = original_buscar
assert s.responsable_eliminar_abierto is True
assert s.responsable_activo == "Ana"
comprobar_error_lectura(
    s.responsable_eliminar_error, s.aviso_responsable_modal
)
assert responsables_db() == ["Ana"]
assert contar_bitacora() == 0
s.cancelar_eliminar_responsable()
print("catalogos-error-lectura-dialogos-ok")
"""

_SCRIPT_REFRESCO = r"""
import os
from pathlib import Path

from sqlalchemy import select

from inventario_ibe import db
from inventario_ibe.estado import EstadoConsulta
from inventario_ibe.models import MaterialBibliografico, Reactivo, Responsable

ruta = Path(os.environ["INVENTARIO_BD_PRUEBA"])
db.RUTA_BD_POR_DEFECTO = ruta
db.init_db(ruta)

with db.fabrica_sesiones()() as sesion:
    sesion.add_all(
        [
            Reactivo(
                id=1,
                zona="Nevera",
                ubicacion="Nevera 2",
                categoria="Ácidos",
                nombre="R1",
                cantidad=5.0,
                unidad="ml",
                concentracion_valor=1.0,
                concentracion_unidad="mM",
            ),
            MaterialBibliografico(
                id=10,
                titulo="Libro",
                categoria="Química",
                estado_prestamo="disponible",
            ),
            Responsable(nombre="Ana"),
        ]
    )
    sesion.commit()


def valores_catalogo(clave):
    for catalogo in s.catalogos_vista:
        if catalogo["clave"] == clave:
            return [v["representativa"] for v in catalogo["valores"]]
    raise AssertionError(f"Catálogo no encontrado: {clave}")


s = EstadoConsulta()
s.cargar_inventario()
s.seleccionar_responsable("Ana")
assert valores_catalogo("zona") == ["Nevera"]
assert valores_catalogo("unidad_cantidad") == ["ml"]
assert valores_catalogo("unidad_concentracion") == ["mM"]

# Crear un reactivo con valores nuevos actualiza catálogos, KPI y desplegables.
s.abrir_formulario_nuevo("reactivos")
s.cambiar_campo_formulario("nombre", "R2")
s.cambiar_campo_formulario("cantidad", "10")
s.cambiar_campo_formulario("zona", "Estantes")
s.cambiar_campo_formulario("ubicacion", "Estante A")
s.cambiar_campo_formulario("categoria", "Nueva categoría")
s.cambiar_campo_formulario("unidad", "L")
s.cambiar_campo_formulario("concentracion_unidad", "Puro")
s.cambiar_campo_formulario("recipiente", "Frasco")
s.guardar_formulario()
assert s.formulario_abierto is False
assert s.formulario_errores == {}
assert "Estantes" in valores_catalogo("zona")
assert "Nevera" in valores_catalogo("zona")
assert "Nueva categoría" in valores_catalogo("categoria_reactivo")
assert "L" in valores_catalogo("unidad_cantidad")
assert "Puro" in valores_catalogo("unidad_concentracion")
assert [kpi["etiqueta"] for kpi in s.kpis_reactivos] == [
    "Total",
    "Estantes",
    "Nevera",
]
assert "Estante A" in s.catalogo_ubicaciones
assert "Nueva categoría" in s.catalogo_categorias_reactivo
assert "L" in s.catalogo_unidades_cantidad
assert "Puro" in s.catalogo_unidades_concentracion
assert any(grupo["zona"] == "Estantes" for grupo in s.grupos_ubicacion_reactivos)

# Editar el registro reasigna valores: los que quedan sin uso desaparecen (RF-6, RF-14).
id_r2 = next(fila["id"] for fila in s.reactivos_datos if fila["nombre"] == "R2")
s.abrir_ficha(id_r2, "reactivos")
s.abrir_formulario_editar()
s.cambiar_campo_formulario("zona", "Nevera")
s.cambiar_campo_formulario("ubicacion", "Nevera 2")
s.cambiar_campo_formulario("categoria", "Ácidos")
s.cambiar_campo_formulario("unidad", "ml")
s.cambiar_campo_formulario("concentracion_unidad", "mM")
s.guardar_formulario()
assert s.formulario_errores == {}
assert s.ficha_abierta is False
assert valores_catalogo("zona") == ["Nevera"]
assert "Estantes" not in s.catalogo_zonas
assert "Nueva categoría" not in s.catalogo_categorias_reactivo
assert valores_catalogo("categoria_reactivo") == ["Ácidos"]
assert valores_catalogo("unidad_cantidad") == ["ml"]
assert valores_catalogo("unidad_concentracion") == ["mM"]
assert "L" not in s.catalogo_unidades_cantidad
assert "Puro" not in s.catalogo_unidades_concentracion
assert "Estante A" not in s.catalogo_ubicaciones
assert [kpi["etiqueta"] for kpi in s.kpis_reactivos] == [
    "Total",
    "Nevera",
]
assert s.kpis_reactivos[1]["conteo"] == 2

# Eliminar un registro deja sin uso sus valores exclusivos.
id_r1 = next(fila["id"] for fila in s.reactivos_datos if fila["nombre"] == "R1")
s.abrir_ficha(id_r1, "reactivos")
s.pedir_eliminacion()
s.confirmar_eliminacion()
assert s.eliminacion_abierto is False
assert valores_catalogo("zona") == ["Nevera"]
assert [v["total"] for v in s.catalogos_vista[0]["valores"]] == [1]
assert s.kpis_reactivos[1]["conteo"] == 1

# Vaciar un campo opcional mediante la edición normal quita el valor del catálogo.
id_r2 = next(fila["id"] for fila in s.reactivos_datos if fila["nombre"] == "R2")
s.abrir_ficha(id_r2, "reactivos")
s.abrir_formulario_editar()
s.cambiar_campo_formulario("ubicacion", "")
s.guardar_formulario()
assert s.formulario_errores == {}
assert s.catalogo_ubicaciones == []
assert valores_catalogo("ubicacion") == []

# Importación confirmada: los valores importados aparecen en catálogos y KPI.
id_r2 = next(fila["id"] for fila in s.reactivos_datos if fila["nombre"] == "R2")
s.importacion_abierto = True
s.importacion_paso = "resumen"
s.importacion_resumen = {
    "estado": "valida",
    "registros": [
        {
            "nombre": "R3",
            "zona": "Congelador",
            "ubicacion": "Caja 1",
            "categoria": "Nueva",
            "unidad": "g",
            "recipiente": "Bolsa",
        }
    ],
    "leidas": 1,
    "validas": 1,
    "avisos": 0,
    "duplicados": 0,
    "nombre_archivo": "lote.xlsx",
}
s.confirmar_importacion()
assert s.importacion_abierto is False
assert "Congelador" in valores_catalogo("zona")
assert "Caja 1" in s.catalogo_ubicaciones
assert "g" in s.catalogo_unidades_cantidad
assert "Bolsa" in s.catalogo_recipientes
assert [kpi["etiqueta"] for kpi in s.kpis_reactivos] == [
    "Total",
    "Nevera",
    "Congelador",
]

# Descuento: el refresco conserva los catálogos derivados vigentes.
id_r2 = next(fila["id"] for fila in s.reactivos_datos if fila["nombre"] == "R2")
s.abrir_ficha(id_r2, "reactivos")
s.abrir_descuento()
s.cambiar_cantidad_descuento("1")
s.aplicar_descuento_ui()
assert s.ficha_abierta is False
assert "Nevera" in valores_catalogo("zona")
assert "ml" in valores_catalogo("unidad_cantidad")
print("catalogos-refresco-ok")
"""

_SCRIPT_FILTROS_OBSOLETOS = r"""
import os
from pathlib import Path

from inventario_ibe import db
from inventario_ibe.estado import EstadoConsulta
from inventario_ibe.models import MaterialBibliografico, Reactivo, Responsable

ruta = Path(os.environ["INVENTARIO_BD_PRUEBA"])
db.RUTA_BD_POR_DEFECTO = ruta
db.init_db(ruta)

with db.fabrica_sesiones()() as sesion:
    sesion.add_all(
        [
            Reactivo(
                id=1,
                zona="Nevera",
                ubicacion="Nevera 2",
                nombre="R1",
                cantidad=5.0,
                unidad="ml",
                nfpa_salud=3,
            ),
            Reactivo(
                id=2,
                zona="Estantes",
                ubicacion="Nevera 2",
                nombre="R2",
                cantidad=2.0,
                unidad="ml",
                nfpa_salud=3,
            ),
            MaterialBibliografico(
                id=10,
                titulo="Libro 10",
                categoria="Química",
                estado_prestamo="disponible",
            ),
            MaterialBibliografico(
                id=11,
                titulo="Libro 11",
                categoria="Temporal",
                estado_prestamo="disponible",
            ),
            Responsable(nombre="Ana"),
        ]
    )
    sesion.commit()

s = EstadoConsulta()
s.cargar_inventario()
s.seleccionar_responsable("Ana")

# Filtros activos vigentes al cargar.
s.r_busqueda = "r"
s.r_zona = "Nevera"
s.r_ubicacion = "Nevera 2"
s.r_riesgo_alto = True
s.r_pagina = 3
s.b_busqueda = "libro"
s.b_categoria = "Química"
s.b_pagina = 2
assert s.resultado_reactivos["total"] == 1
assert s.resultado_biblioteca["total"] == 1

# Otra sesión renombra la zona y la categoría de Biblioteca en la BD.
with db.fabrica_sesiones()() as sesion:
    reactivo = sesion.get(Reactivo, 1)
    assert reactivo is not None
    reactivo.zona = "Frío"
    libro = sesion.get(MaterialBibliografico, 10)
    assert libro is not None
    libro.categoria = "Física"
    sesion.commit()

# Una escritura ordinaria en Reactivos recarga esa sección y valida sus
# filtros: la zona obsoleta se restablece y la página vuelve a 1; la ubicación
# sigue existiendo y los demás filtros se conservan.
s.abrir_ficha(2, "reactivos")
s.abrir_formulario_editar()
s.cambiar_campo_formulario("nombre", "R2 editado")
s.guardar_formulario()
assert s.formulario_errores == {}
assert s.r_zona is None
assert s.r_ubicacion == "Nevera 2"
assert s.r_busqueda == "r"
assert s.r_riesgo_alto is True
assert s.r_pagina == 1
assert s.resultado_reactivos["total"] == 2

# Una escritura en Biblioteca recarga esa sección y restablece la categoría
# que ya no existe por el cambio de la otra sesión.
s.abrir_ficha(10, "biblioteca")
s.abrir_formulario_editar()
s.cambiar_campo_formulario("titulo", "Libro 10 editado")
s.cambiar_campo_formulario("categoria", "Física")
s.guardar_formulario()
assert s.formulario_errores == {}
assert s.b_categoria is None
assert s.b_busqueda == "libro"
assert s.b_pagina == 1

# El último registro que usaba una categoría se elimina en otra sesión: tras la
# siguiente recarga de Biblioteca el filtro obsoleto se restablece (RF-15).
s.b_categoria = "Temporal"
s.b_pagina = 4
with db.fabrica_sesiones()() as sesion:
    libro = sesion.get(MaterialBibliografico, 11)
    assert libro is not None
    sesion.delete(libro)
    sesion.commit()
s.abrir_ficha(10, "biblioteca")
s.abrir_formulario_editar()
s.cambiar_campo_formulario("titulo", "Libro 10 final")
s.guardar_formulario()
assert s.formulario_errores == {}
assert s.b_categoria is None
assert s.b_pagina == 1
print("catalogos-filtros-obsoletos-ok")
"""

_SCRIPT_TILDES_KPI = r"""
import os
from pathlib import Path

from inventario_ibe import db
from inventario_ibe.estado import EstadoConsulta
from inventario_ibe.models import MaterialBibliografico, Reactivo

ruta = Path(os.environ["INVENTARIO_BD_PRUEBA"])
db.RUTA_BD_POR_DEFECTO = ruta
db.init_db(ruta)

with db.fabrica_sesiones()() as sesion:
    sesion.add_all(
        [
            Reactivo(
                id=1,
                zona="Mesón 3 central",
                ubicacion="Mesón 3 central",
                nombre="Con tilde",
                unidad="ml",
            ),
            Reactivo(
                id=2,
                zona="Meson 3 central",
                ubicacion="Meson 3 central",
                nombre="Sin tilde",
                unidad="ml",
            ),
            MaterialBibliografico(
                id=10,
                titulo="Libro A",
                categoria="Ácidos",
                estado_prestamo="disponible",
            ),
            MaterialBibliografico(
                id=11,
                titulo="Libro B",
                categoria="Acidos",
                estado_prestamo="disponible",
            ),
        ]
    )
    sesion.commit()

s = EstadoConsulta()
s.cargar_inventario()

# Dos zonas que solo difieren en la tilde generan dos tarjetas distintas (abordaje RF-19).
etiquetas_zonas = [kpi["etiqueta"] for kpi in s.kpis_reactivos]
assert etiquetas_zonas == [
    "Total",
    "Mesón 3 central",
    "Meson 3 central",
]
assert [kpi["es_total"] for kpi in s.kpis_reactivos] == [True, False, False]
assert [kpi["etiqueta_accesible"] for kpi in s.kpis_reactivos] == [None, None, None]
s.aplicar_tarjeta_zona("Mesón 3 central")
assert s.r_zona == "Mesón 3 central"
assert [k["etiqueta"] for k in s.kpis_reactivos if k["activa"]] == [
    "Mesón 3 central"
]
assert s.resultado_reactivos["total"] == 1
s.aplicar_tarjeta_zona("Meson 3 central")
assert s.r_zona == "Meson 3 central"
assert [k["etiqueta"] for k in s.kpis_reactivos if k["activa"]] == [
    "Meson 3 central"
]
assert s.resultado_reactivos["total"] == 1
s.aplicar_tarjeta_zona("Meson 3 central")
assert s.r_zona is None
assert [k["etiqueta"] for k in s.kpis_reactivos if k["activa"]] == [
    "Total"
]

# Dos categorías que solo difieren en la tilde generan dos tarjetas y filtros.
etiquetas_categorias = [kpi["etiqueta"] for kpi in s.kpis_biblioteca]
assert etiquetas_categorias == [
    "Total",
    "Acidos",
    "Ácidos",
]
assert [kpi["es_total"] for kpi in s.kpis_biblioteca] == [True, False, False]
assert [kpi["etiqueta_accesible"] for kpi in s.kpis_biblioteca] == [
    None,
    None,
    None,
]
s.aplicar_tarjeta_categoria("Ácidos")
assert s.b_categoria == "Ácidos"
assert [k["etiqueta"] for k in s.kpis_biblioteca if k["activa"]] == ["Ácidos"]
assert s.resultado_biblioteca["total"] == 1
s.aplicar_tarjeta_categoria("Acidos")
assert s.b_categoria == "Acidos"
assert [k["etiqueta"] for k in s.kpis_biblioteca if k["activa"]] == ["Acidos"]
assert s.resultado_biblioteca["total"] == 1
print("catalogos-tildes-kpi-ok")
"""

_SCRIPT_KPI_TOTAL = r"""
import os
from pathlib import Path

from inventario_ibe import db
from inventario_ibe.estado import EstadoConsulta
from inventario_ibe.models import MaterialBibliografico, Reactivo

ruta = Path(os.environ["INVENTARIO_BD_PRUEBA"])
db.RUTA_BD_POR_DEFECTO = ruta
db.init_db(ruta)

with db.fabrica_sesiones()() as sesion:
    sesion.add_all(
        [
            Reactivo(
                id=1,
                zona="Total",
                ubicacion="Caja 1",
                nombre="R1",
                unidad="ml",
            ),
            Reactivo(
                id=2,
                zona="Total",
                ubicacion="Caja 2",
                nombre="R2",
                unidad="ml",
            ),
            Reactivo(
                id=3,
                zona="Estantes",
                ubicacion="Tramo 1",
                nombre="R3",
                unidad="ml",
            ),
            MaterialBibliografico(
                id=10,
                titulo="L1",
                categoria="Total",
                estado_prestamo="disponible",
            ),
            MaterialBibliografico(
                id=11,
                titulo="L2",
                categoria="Química",
                estado_prestamo="disponible",
            ),
        ]
    )
    sesion.commit()

s = EstadoConsulta()
s.cargar_inventario()

# Etiqueta visible «Total» en Reactivos y distinción de la zona real «Total».
kpis_r = s.kpis_reactivos
assert kpis_r[0] == {
    "etiqueta": "Total",
    "zona": None,
    "conteo": 3,
    "activa": True,
    "es_total": True,
    "etiqueta_accesible": None,
}
assert next(k for k in kpis_r if k["zona"] == "Total") == {
    "etiqueta": "Total",
    "zona": "Total",
    "conteo": 2,
    "activa": False,
    "es_total": False,
    "etiqueta_accesible": "Zona: Total, 2 reactivos",
}
estantes = next(k for k in kpis_r if k["zona"] == "Estantes")
assert estantes == {
    "etiqueta": "Estantes",
    "zona": "Estantes",
    "conteo": 1,
    "activa": False,
    "es_total": False,
    "etiqueta_accesible": None,
}

# Pulsar la tarjeta real «Total» filtra por ese valor y cuenta como filtro activo.
s.aplicar_tarjeta_zona("Total")
assert s.r_zona == "Total"
assert s.hay_filtros_reactivos is True
assert s.resultado_reactivos["total"] == 2
assert [k["zona"] for k in s.kpis_reactivos if k["activa"]] == ["Total"]
# Pulsar la tarjeta «Total» sin filtro quita el filtro y no filtra por «Total».
s.aplicar_tarjeta_zona(None)
assert s.r_zona is None
assert s.hay_filtros_reactivos is False
assert s.resultado_reactivos["total"] == 3
assert s.kpis_reactivos[0]["activa"] is True

# Etiqueta visible «Total» en Biblioteca y distinción de la categoría real «Total».
kpis_b = s.kpis_biblioteca
assert kpis_b[0] == {
    "etiqueta": "Total",
    "categoria": None,
    "conteo": 2,
    "activa": True,
    "es_total": True,
    "etiqueta_accesible": None,
}
assert next(k for k in kpis_b if k["categoria"] == "Total") == {
    "etiqueta": "Total",
    "categoria": "Total",
    "conteo": 1,
    "activa": False,
    "es_total": False,
    "etiqueta_accesible": "Categoría: Total, 1 materiales bibliográficos",
}
quimica = next(k for k in kpis_b if k["categoria"] == "Química")
assert quimica["es_total"] is False
assert quimica["etiqueta_accesible"] is None

s.aplicar_tarjeta_categoria("Total")
assert s.b_categoria == "Total"
assert s.hay_filtros_biblioteca is True
assert s.resultado_biblioteca["total"] == 1
s.aplicar_tarjeta_categoria(None)
assert s.b_categoria is None
assert s.hay_filtros_biblioteca is False
assert s.resultado_biblioteca["total"] == 2

# Sin datos disponibles cada sección muestra solo «Total» con conteo None.
pendiente = EstadoConsulta()
assert pendiente.kpis_reactivos == [
    {
        "etiqueta": "Total",
        "zona": None,
        "conteo": None,
        "activa": True,
        "es_total": True,
        "etiqueta_accesible": None,
    }
]
assert pendiente.kpis_biblioteca == [
    {
        "etiqueta": "Total",
        "categoria": None,
        "conteo": None,
        "activa": True,
        "es_total": True,
        "etiqueta_accesible": None,
    }
]
print("catalogos-kpi-total-ok")
"""


# ---------------------------------------------------------------------------
# Ejecución y pruebas
# ---------------------------------------------------------------------------

def _ejecutar_script(
    script: str,
    ruta: Path,
    nombre_test: str,
    entorno_extra: dict[str, str] | None = None,
) -> str:
    entorno = os.environ.copy()
    entorno["INVENTARIO_BD_PRUEBA"] = str(ruta)
    if entorno_extra:
        entorno.update(entorno_extra)
    entorno["PYTHONPATH"] = os.pathsep.join(
        [str(RAIZ), entorno.get("PYTHONPATH", "")]
    )
    entorno["PYTEST_CURRENT_TEST"] = f"tests/test_estado_catalogos.py::{nombre_test}"
    resultado = subprocess.run(
        [sys.executable, "-c", script],
        cwd=RAIZ,
        env=entorno,
        capture_output=True,
        text=True,
        check=False,
    )
    assert resultado.returncode == 0, (
        f"Fallo en el script de catálogos:\n"
        f"stdout: {resultado.stdout}\nstderr: {resultado.stderr}"
    )
    return resultado.stdout


def test_estado_catalogos_carga_navegacion_y_unidades(tmp_path: Path) -> None:
    salida = _ejecutar_script(
        _SCRIPT_CARGA,
        tmp_path / "catalogos_carga.db",
        "test_estado_catalogos_carga_navegacion_y_unidades",
    )
    assert "catalogos-carga-ok" in salida


def test_estado_catalogos_vacio(tmp_path: Path) -> None:
    salida = _ejecutar_script(
        _SCRIPT_VACIO,
        tmp_path / "catalogos_vacio.db",
        "test_estado_catalogos_vacio",
    )
    assert "catalogos-vacio-ok" in salida


def test_estado_catalogos_error_y_reintentar(tmp_path: Path) -> None:
    salida = _ejecutar_script(
        _SCRIPT_ERROR,
        tmp_path / "catalogos_error.db",
        "test_estado_catalogos_error_y_reintentar",
    )
    assert "catalogos-error-ok" in salida


def test_estado_catalogos_renombrado_y_bitacora(tmp_path: Path) -> None:
    salida = _ejecutar_script(
        _SCRIPT_RENOMBRADO_BITACORA,
        tmp_path / "renombrado_bitacora.db",
        "test_estado_catalogos_renombrado_y_bitacora",
        entorno_extra={"INVENTARIO_TEMPORALES_PRUEBA": str(tmp_path / ".temporales")},
    )
    assert "catalogos-renombrado-bitacora-ok" in salida
    assert list((tmp_path / ".temporales").glob("*")) != []


def test_estado_catalogos_renombrado_filtros_e_independencia(tmp_path: Path) -> None:
    salida = _ejecutar_script(
        _SCRIPT_RENOMBRADO_FILTROS,
        tmp_path / "renombrado_filtros.db",
        "test_estado_catalogos_renombrado_filtros_e_independencia",
    )
    assert "catalogos-renombrado-filtros-ok" in salida


def test_estado_catalogos_rechazos_y_guardias(tmp_path: Path) -> None:
    salida = _ejecutar_script(
        _SCRIPT_RECHAZOS,
        tmp_path / "catalogos_rechazos.db",
        "test_estado_catalogos_rechazos_y_guardias",
    )
    assert "catalogos-rechazos-ok" in salida


def test_estado_catalogos_hay_filtros(tmp_path: Path) -> None:
    salida = _ejecutar_script(
        _SCRIPT_HAY_FILTROS,
        tmp_path / "catalogos_hay_filtros.db",
        "test_estado_catalogos_hay_filtros",
    )
    assert "catalogos-hay-filtros-ok" in salida


def test_estado_catalogos_renombrar_responsable(tmp_path: Path) -> None:
    salida = _ejecutar_script(
        _SCRIPT_RENOMBRAR_RESPONSABLE,
        tmp_path / "renombrar_responsable.db",
        "test_estado_catalogos_renombrar_responsable",
    )
    assert "catalogos-renombrar-responsable-ok" in salida


def test_estado_catalogos_eliminar_responsable(tmp_path: Path) -> None:
    salida = _ejecutar_script(
        _SCRIPT_ELIMINAR_RESPONSABLE,
        tmp_path / "eliminar_responsable.db",
        "test_estado_catalogos_eliminar_responsable",
    )
    assert "catalogos-eliminar-responsable-ok" in salida


def test_estado_catalogos_vigencia_responsable_en_escrituras(tmp_path: Path) -> None:
    salida = _ejecutar_script(
        _SCRIPT_VIGENCIA,
        tmp_path / "vigencia_responsable.db",
        "test_estado_catalogos_vigencia_responsable_en_escrituras",
    )
    assert "catalogos-vigencia-ok" in salida


def test_estado_catalogos_error_lectura_al_confirmar_dialogos(
    tmp_path: Path,
) -> None:
    salida = _ejecutar_script(
        _SCRIPT_ERROR_LECTURA_DIALOGOS,
        tmp_path / "error_lectura_dialogos.db",
        "test_estado_catalogos_error_lectura_al_confirmar_dialogos",
    )
    assert "catalogos-error-lectura-dialogos-ok" in salida


def test_estado_catalogos_refresco_tras_escrituras(tmp_path: Path) -> None:
    salida = _ejecutar_script(
        _SCRIPT_REFRESCO,
        tmp_path / "catalogos_refresco.db",
        "test_estado_catalogos_refresco_tras_escrituras",
    )
    assert "catalogos-refresco-ok" in salida


def test_estado_catalogos_valida_filtros_obsoletos_tras_recargar(
    tmp_path: Path,
) -> None:
    salida = _ejecutar_script(
        _SCRIPT_FILTROS_OBSOLETOS,
        tmp_path / "catalogos_filtros_obsoletos.db",
        "test_estado_catalogos_valida_filtros_obsoletos_tras_recargar",
    )
    assert "catalogos-filtros-obsoletos-ok" in salida


def test_estado_catalogos_tildes_en_kpi_y_filtros(tmp_path: Path) -> None:
    salida = _ejecutar_script(
        _SCRIPT_TILDES_KPI,
        tmp_path / "catalogos_tildes_kpi.db",
        "test_estado_catalogos_tildes_en_kpi_y_filtros",
    )
    assert "catalogos-tildes-kpi-ok" in salida


def test_estado_catalogos_kpi_total_y_zona_categoria_reales(tmp_path: Path) -> None:
    salida = _ejecutar_script(
        _SCRIPT_KPI_TOTAL,
        tmp_path / "catalogos_kpi_total.db",
        "test_estado_catalogos_kpi_total_y_zona_categoria_reales",
    )
    assert "catalogos-kpi-total-ok" in salida


# ---------------------------------------------------------------------------
# Comprobaciones de estructura (sin importar reflex)
# ---------------------------------------------------------------------------

def _ast_archivo(ruta: Path) -> ast.Module:
    return ast.parse(ruta.read_text(encoding="utf-8"), filename=str(ruta))


def _clase(arbol: ast.Module, nombre: str) -> ast.ClassDef:
    for nodo in arbol.body:
        if isinstance(nodo, ast.ClassDef) and nodo.name == nombre:
            return nodo
    raise AssertionError(f"No se encontró la clase {nombre}")


def _nombres_asignados(clase: ast.ClassDef) -> set[str]:
    nombres: set[str] = set()
    for nodo in clase.body:
        if isinstance(nodo, ast.AnnAssign) and isinstance(nodo.target, ast.Name):
            nombres.add(nodo.target.id)
        elif isinstance(nodo, ast.Assign):
            for destino in nodo.targets:
                if isinstance(destino, ast.Name):
                    nombres.add(destino.id)
    return nombres


def _metodos(clase: ast.ClassDef) -> set[str]:
    return {
        nodo.name
        for nodo in clase.body
        if isinstance(nodo, (ast.FunctionDef, ast.AsyncFunctionDef))
    }


def test_estado_define_campos_eventos_de_catalogos_y_responsables() -> None:
    arbol = _ast_archivo(ARCHIVO_ESTADO)
    clase = _clase(arbol, "EstadoConsulta")
    campos = _nombres_asignados(clase)
    assert {
        "renombrado_catalogo_abierto",
        "renombrado_catalogo_clave",
        "renombrado_catalogo_valor_actual",
        "renombrado_catalogo_valor_nuevo",
        "renombrado_catalogo_total",
        "renombrado_catalogo_error",
        "responsable_renombrar_abierto",
        "responsable_a_renombrar",
        "responsable_nombre_nuevo",
        "responsable_renombrar_error",
        "responsable_eliminar_abierto",
        "responsable_a_eliminar",
        "responsable_eliminar_entradas",
        "responsable_eliminar_error",
    } <= campos
    metodos = _metodos(clase)
    assert {
        "catalogos_vista",
        "catalogos_cargado",
        "catalogos_error",
        "reintentar_catalogos",
        "renombrado_catalogo_etiqueta",
        "abrir_renombrado_catalogo",
        "cambiar_valor_nuevo_catalogo",
        "cancelar_renombrado_catalogo",
        "confirmar_renombrado_catalogo",
        "hay_filtros_reactivos",
        "hay_filtros_biblioteca",
        "catalogo_unidades_cantidad",
        "catalogo_unidades_concentracion",
        "abrir_renombrar_responsable",
        "cambiar_nombre_nuevo_responsable",
        "cancelar_renombrar_responsable",
        "confirmar_renombrar_responsable",
        "abrir_eliminar_responsable",
        "cancelar_eliminar_responsable",
        "confirmar_eliminar_responsable",
        "responsable_eliminar_mensaje",
    } <= metodos
    fuente = ARCHIVO_ESTADO.read_text(encoding="utf-8")
    for fragmento in (
        "SECCION_CATALOGOS",
        "buscar_responsable",
        "renombrar_valor_catalogo",
        "renombrar_responsable",
        "eliminar_responsable",
        "contar_entradas_responsable",
        "actualizar_filtros_tras_renombrado",
        "hay_filtros_activos_reactivos",
        "hay_filtros_activos_biblioteca",
        "mensaje_eliminar_responsable",
        '"catálogo": "Catálogo"',
    ):
        assert fragmento in fuente, f"Falta {fragmento!r} en estado.py"
    assert ".commit(" not in fuente
