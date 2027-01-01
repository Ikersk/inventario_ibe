"""Pruebas del estado de gestión: responsable activo y selector (RF-1 a RF-4).

La parte de estado se ejecuta en un subproceso sobre una SQLite temporal, igual
que `test_estado_recarga.py`, porque Reflex solo permite instanciar `State`
directamente en entorno de pruebas. Las pruebas de estructura leen el código
fuente con `ast` sin importar `reflex` ni los componentes.
"""

from __future__ import annotations

import ast
import os
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
ARCHIVO_ESTADO = RAIZ / "inventario_ibe" / "estado.py"
ARCHIVO_LAYOUT = RAIZ / "inventario_ibe" / "components" / "layout.py"
ARCHIVO_PERFIL = RAIZ / "inventario_ibe" / "components" / "perfil_responsable.py"
ARCHIVO_PAGINA = RAIZ / "inventario_ibe" / "paginas" / "consulta.py"

_SCRIPT = r"""
import os
from datetime import datetime
from pathlib import Path

from sqlalchemy import select

from inventario_ibe import db, estado
from inventario_ibe.estado import EstadoConsulta, VALOR_SIN_RESPONSABLE
from inventario_ibe.models import HistorialCambio, Responsable

ruta = Path(os.environ["INVENTARIO_BD_PRUEBA"])
db.RUTA_BD_POR_DEFECTO = ruta
db.init_db(ruta)


def nuevo_estado():
    return EstadoConsulta()


# Carga inicial sin responsables: sesión sin responsable activo y bloqueo de escritura.
s = nuevo_estado()
s.cargar_inventario()
assert s.responsables == []
assert s.responsable_activo is None
assert s.responsable_entrada == ""
assert s.responsable_error is None
assert s.popover_responsable_abierto is False
assert s.puede_escribir is False
assert "responsable" in s.mensaje_sin_responsable.lower()
assert s.exigir_responsable_activo() is None
assert "responsable" in (s.responsable_error or "").lower()
# Al exigir responsable sin ninguno activo, el aviso abre el popover (RF-18, RF-20).
assert s.popover_responsable_abierto is True
s.cerrar_popover_responsable()
assert s.popover_responsable_abierto is False
s.abrir_popover_responsable()
assert s.popover_responsable_abierto is True

# Alta válida: normaliza espacios, persiste, queda seleccionada y se recuerda.
s.responsable_entrada = "  Ana   Pérez  "
s.agregar_responsable()
assert s.responsable_activo == "Ana Pérez"
assert s.responsables == ["Ana Pérez"]
assert s.responsable_recordado == "Ana Pérez"
assert s.responsable_entrada == ""
assert s.responsable_error is None
assert s.popover_responsable_abierto is False
assert s.puede_escribir is True
assert s.mensaje_sin_responsable == ""
assert s.exigir_responsable_activo() == "Ana Pérez"

with db.fabrica_sesiones()() as sesion:
    assert sesion.scalars(select(Responsable.nombre)).all() == ["Ana Pérez"]
    # Agregar/select responsables no escribe entradas de bitácora (RF-5).
    assert sesion.scalars(select(HistorialCambio)).all() == []

# Segunda alta válida: lista ordenada y queda seleccionada la nueva.
s.responsable_entrada = "Beto"
s.agregar_responsable()
assert s.responsable_activo == "Beto"
assert s.responsables == ["Ana Pérez", "Beto"]

# Alta inválida (vacío): mensaje en español sin modificar lista ni selección
# y el popover permanece abierto junto al campo (RF-18).
s.abrir_popover_responsable()
s.responsable_entrada = "   "
s.agregar_responsable()
assert "vacío" in (s.responsable_error or "").lower()
assert s.responsable_activo == "Beto"
assert s.responsables == ["Ana Pérez", "Beto"]
assert s.popover_responsable_abierto is True

# Alta inválida (más de 60 caracteres): sin cambios.
s.responsable_entrada = "a" * 61
s.agregar_responsable()
assert "60" in (s.responsable_error or "")
assert s.responsable_activo == "Beto"
assert s.responsables == ["Ana Pérez", "Beto"]

# Alta duplicada sin distinguir mayúsculas ni espacios: sin cambios.
s.responsable_entrada = "  ana   pérez "
s.agregar_responsable()
assert "existe" in (s.responsable_error or "").lower()
assert s.responsable_activo == "Beto"
assert s.responsables == ["Ana Pérez", "Beto"]

with db.fabrica_sesiones()() as sesion:
    assert sorted(sesion.scalars(select(Responsable.nombre)).all()) == [
        "Ana Pérez",
        "Beto",
    ]
    assert sesion.scalars(select(HistorialCambio)).all() == []

# Selección de un responsable conocido y rechazo de un nombre desconocido.
s.seleccionar_responsable("Ana Pérez")
assert s.responsable_activo == "Ana Pérez"
assert s.responsable_recordado == "Ana Pérez"
assert s.responsable_error is None
assert s.puede_escribir is True

s.seleccionar_responsable("Nadie")
assert s.responsable_activo == "Ana Pérez"
assert "responsable" in (s.responsable_error or "").lower()

# Limpiar selección (opción «Sin responsable») deja la sesión sin responsable.
s.seleccionar_responsable(VALOR_SIN_RESPONSABLE)
assert s.responsable_activo is None
assert s.responsable_recordado == ""
assert s.puede_escribir is False
assert s.responsable_error is None
assert s.popover_responsable_abierto is False

# Restauración al recargar: nombre recordado que existe en la tabla.
r = nuevo_estado()
r.responsable_recordado = "  ana pérez "
r.cargar_inventario()
assert r.responsables == ["Ana Pérez", "Beto"]
assert r.responsable_activo == "Ana Pérez"
assert r.responsable_recordado == "Ana Pérez"
assert r.responsable_error is None
assert r.puede_escribir is True

# Restauración al recargar: nombre recordado que ya no existe -> sin responsable, sin error.
x = nuevo_estado()
x.responsable_recordado = "Fantasma"
x.cargar_inventario()
assert x.responsables == ["Ana Pérez", "Beto"]
assert x.responsable_activo is None
assert x.responsable_error is None
assert x.responsable_recordado == ""
assert x.puede_escribir is False
assert "responsable" in x.mensaje_sin_responsable.lower()

# Evento explícito de restauración tras cambiar el nombre recordado.
y = nuevo_estado()
y.cargar_inventario()
y.responsable_recordado = "Beto"
y.restaurar_responsable()
assert y.responsable_activo == "Beto"
assert y.responsable_recordado == "Beto"
assert y.responsable_error is None

# Abrir/cerrar/elegir del popover: la selección inválida lo mantiene abierto
# y la elección válida lo cierra (RF-17, RF-18).
s.abrir_popover_responsable()
assert s.popover_responsable_abierto is True
s.seleccionar_responsable("Nadie")
assert s.responsable_error is not None
assert s.popover_responsable_abierto is True
s.elegir_responsable("Beto")
assert s.responsable_activo == "Beto"
assert s.responsable_error is None
assert s.popover_responsable_abierto is False
s.abrir_popover_responsable()
assert s.popover_responsable_abierto is True
assert s.popover_responsable_instancia == "sidebar"
s.cerrar_popover_responsable()
assert s.popover_responsable_abierto is False

# En móvil (ancho <= 768) el popover vive en el drawer y el aviso abre el cajón.
m = nuevo_estado()
m.ancho_ventana = 375
assert m.es_movil is True
m.abrir_popover_responsable()
assert m.popover_responsable_abierto is True
assert m.popover_responsable_instancia == "drawer"
m.cerrar_popover_responsable()
m.exigir_responsable_activo()
assert m.popover_responsable_abierto is True
assert m.popover_responsable_instancia == "drawer"
assert m.drawer_abierto is True
m.ancho_ventana = 1280
assert m.es_movil is False

# Bloqueo de escrituras desde la ficha abierta: sin modal anidado ni cajón.
from inventario_ibe.estado import MENSAJE_SELECCIONAR_RESPONSABLE

for es_movil in (True, False):
    b = nuevo_estado()
    b.ancho_ventana = 375 if es_movil else 1280
    b.responsable_activo = None
    b.responsable_recordado = ""
    b.drawer_abierto = False
    b.popover_responsable_abierto = False
    b.formulario_abierto = False

    def abrir_ficha_detalle():
        b.ficha_abierta = True
        b.ficha_modo = "detalle"
        b.ficha_id = 1
        b.ficha_origen = "reactivos"
        b.aviso_responsable_modal = None
        b.responsable_error = None
        b.drawer_abierto = False
        b.popover_responsable_abierto = False

    abrir_ficha_detalle()
    b.abrir_formulario_editar_ficha()
    assert not (b.ficha_abierta and b.drawer_abierto)
    assert b.ficha_abierta is True
    assert b.drawer_abierto is False
    assert b.popover_responsable_abierto is False
    assert b.aviso_responsable_modal == MENSAJE_SELECCIONAR_RESPONSABLE
    assert b.responsable_error == MENSAJE_SELECCIONAR_RESPONSABLE

    abrir_ficha_detalle()
    b.descuento_abierto = False
    b.abrir_descuento_ficha()
    assert not (b.ficha_abierta and b.drawer_abierto)
    assert b.ficha_abierta is True
    assert b.descuento_abierto is False
    assert b.drawer_abierto is False
    assert b.popover_responsable_abierto is False
    assert b.aviso_responsable_modal == MENSAJE_SELECCIONAR_RESPONSABLE

    abrir_ficha_detalle()
    b.eliminacion_abierto = False
    b.pedir_eliminacion_ficha()
    assert not (b.ficha_abierta and b.drawer_abierto)
    assert b.ficha_abierta is True
    assert b.eliminacion_abierto is False
    assert b.drawer_abierto is False
    assert b.popover_responsable_abierto is False
    assert b.aviso_responsable_modal == MENSAJE_SELECCIONAR_RESPONSABLE

    # Cerrar la ficha limpia el aviso; desde la vista principal se conserva
    # el flujo normal de bloqueo con cajón/popover.
    b.cancelar_accion()
    assert b.ficha_abierta is False
    assert b.aviso_responsable_modal is None
    b.abrir_formulario_nuevo("reactivos")
    assert b.ficha_abierta is False
    assert b.formulario_abierto is False
    assert b.popover_responsable_abierto is True
    assert b.aviso_responsable_modal is None
    assert b.drawer_abierto is es_movil
    assert b.popover_responsable_instancia == ("drawer" if es_movil else "sidebar")

print("gestion-responsable-ok")
"""

_SCRIPT_HISTORIAL = r"""
import os
from datetime import datetime, timedelta
from pathlib import Path

from sqlalchemy import select

from inventario_ibe import db
from inventario_ibe.estado import EstadoConsulta
from inventario_ibe.models import HistorialCambio

ruta = Path(os.environ["INVENTARIO_BD_PRUEBA"])
db.RUTA_BD_POR_DEFECTO = ruta
db.init_db(ruta)

base = datetime(2026, 1, 1, 12, 0, 0)
with db.fabrica_sesiones()() as sesion:
    for indice in range(30):
        if indice == 29:
            tipo_registro = None
            nombre_registro = None
            tipo_accion = "importación"
        elif indice % 2 == 0:
            tipo_registro = "reactivo"
            nombre_registro = f"Reactivo {indice}"
            tipo_accion = "creación"
        else:
            tipo_registro = "bibliográfico"
            nombre_registro = f"Libro {indice}"
            tipo_accion = "edición"
        sesion.add(
            HistorialCambio(
                fecha_hora=base + timedelta(minutes=indice),
                responsable="Ana Pérez" if indice % 2 == 0 else "Beto",
                tipo_accion=tipo_accion,
                tipo_registro=tipo_registro,
                nombre_registro=nombre_registro,
                impacto=f"Impacto de prueba {indice}",
            )
        )
    sesion.commit()


def nuevo_estado():
    return EstadoConsulta()


h = nuevo_estado()
assert h.historial_cargado is False
assert h.historial_datos == []
assert h.total_historial is None
assert h.puede_escribir is False  # la bitácora no requiere responsable activo

# La carga inicial trae también la bitácora, sin escribir en ella.
h.cargar_inventario()
assert h.historial_cargado is True
assert h.historial_error is None
assert len(h.historial_datos) == 30
assert h.total_historial == 30
with db.fabrica_sesiones()() as sesion:
    assert len(sesion.scalars(select(HistorialCambio)).all()) == 30

# Navegar a la tercera sección la activa y cierra el drawer.
h.drawer_abierto = True
h.cambiar_seccion("historial")
assert h.seccion_activa == "historial"
assert h.drawer_abierto is False
assert h.historial_cargado is True
assert h.historial_error is None

resultado = h.resultado_historial
assert resultado["disponible"] is True
assert resultado["pagina"] == 1
assert resultado["total"] == 30
assert resultado["total_paginas"] == 2
assert resultado["hay_anterior"] is False
assert resultado["hay_siguiente"] is True
assert len(h.historial_filas_vista) == 25
assert h.pagina_historial == 1
assert h.total_paginas_historial == 2
assert h.resumen_historial == "Mostrando 1–25 de 30"

# Orden de la más reciente a la más antigua y formato legible en español.
primera = h.historial_filas_vista[0]
assert primera["fecha_hora"] == "01/01/2026 12:29:00"
assert primera["responsable"] == "Beto"
assert primera["tipo_accion"] == "importación"
assert primera["registro"] == "—"
assert primera["impacto"] == "Impacto de prueba 29"
segunda = h.historial_filas_vista[1]
assert segunda["fecha_hora"] == "01/01/2026 12:28:00"
assert segunda["tipo_accion"] == "creación"
assert segunda["registro"] == "Reactivo: Reactivo 28"
assert h.historial_filas_vista[2]["registro"] == "Material bibliográfico: Libro 27"

# Paginación: avanzar, retroceder y acotar páginas.
h.h_siguiente()
assert h.pagina_historial == 2
assert h.resumen_historial == "Mostrando 26–30 de 30"
resultado_pagina_2 = h.resultado_historial
assert resultado_pagina_2["hay_anterior"] is True
assert resultado_pagina_2["hay_siguiente"] is False
assert len(h.historial_filas_vista) == 5
assert h.historial_filas_vista[-1]["fecha_hora"] == "01/01/2026 12:00:00"
assert h.total_paginas_historial == 2

h.h_siguiente()  # en la última página no cambia
assert h.pagina_historial == 2
h.h_ir_pagina(99)
assert h.pagina_historial == 2
h.h_ir_pagina(0)
assert h.pagina_historial == 1
h.h_ir_pagina(2)
assert h.pagina_historial == 2
h.h_anterior()
assert h.pagina_historial == 1
h.h_anterior()  # en la primera página no cambia
assert h.pagina_historial == 1

# Evento de recarga explícito.
h.cargar_historial()
assert h.historial_cargado is True
assert h.historial_error is None
assert h.pagina_historial == 1
assert len(h.historial_datos) == 30

print("gestion-historial-ok")
"""

_SCRIPT_HISTORIAL_VACIO = r"""
import os
from pathlib import Path

from inventario_ibe import db
from inventario_ibe.estado import EstadoConsulta

ruta = Path(os.environ["INVENTARIO_BD_PRUEBA"])
db.RUTA_BD_POR_DEFECTO = ruta
db.init_db(ruta)

h = EstadoConsulta()
h.cargar_historial()
assert h.historial_cargado is True
assert h.historial_error is None
assert h.historial_datos == []
assert h.total_historial == 0
assert h.seccion_activa == "reactivos"
h.cambiar_seccion("historial")
assert h.seccion_activa == "historial"
resultado = h.resultado_historial
assert resultado["disponible"] is True
assert resultado["filas"] == []
assert resultado["total"] == 0
assert resultado["total_paginas"] == 1
assert resultado["resumen"] == "0 resultados"
assert h.resumen_historial == "0 resultados"
assert h.historial_filas_vista == []
print("gestion-historial-vacio-ok")
"""

_SCRIPT_FORMULARIOS = r"""
import os
from pathlib import Path

from sqlalchemy import func, select

from inventario_ibe import db
from inventario_ibe.estado import EstadoConsulta
from inventario_ibe.models import (
    HistorialCambio,
    MaterialBibliografico,
    Reactivo,
)

ruta = Path(os.environ["INVENTARIO_BD_PRUEBA"])
db.RUTA_BD_POR_DEFECTO = ruta
db.init_db(ruta)

with db.fabrica_sesiones()() as sesion:
    reactivo = Reactivo(
        zona="Nevera",
        ubicacion="Nevera 2",
        categoria="Ácidos",
        nombre="Reactivo existente",
        marca="Sigma",
        formula="HCl",
        etiqueta="R1",
        estado_fisico="Líquido",
        cantidad=5.0,
        unidad="L",
        concentracion_valor=2.5,
        concentracion_unidad="mM",
        recipiente="Frasco",
        observaciones="Nota previa",
        nro_envases=2,
        nfpa_salud=2,
        nfpa_inflamabilidad=1,
        nfpa_reactividad=0,
        nfpa_especifico="Corrosivo",
        stock_minimo=1.0,
    )
    libro = MaterialBibliografico(
        titulo="Libro existente",
        autor="Autor",
        categoria="Química",
        codigo="Q-1",
        estado_prestamo="disponible",
    )
    sesion.add(reactivo)
    sesion.add(libro)
    sesion.commit()
    id_reactivo = reactivo.id
    id_libro = libro.id

s = EstadoConsulta()
s.cargar_inventario()
assert len(s.reactivos_datos) == 1
assert len(s.biblioteca_datos) == 1

# Sin responsable activo no se abre ni el alta ni la edición (RF-4).
s.abrir_formulario_nuevo("reactivos")
assert s.formulario_abierto is False
assert "responsable" in (s.responsable_error or "").lower()
s.ficha_abierta = True
s.ficha_id = id_reactivo
s.ficha_origen = "reactivos"
s.abrir_formulario_editar()
assert s.formulario_abierto is False
assert "responsable" in (s.responsable_error or "").lower()

# Alta de responsable activo.
s.responsable_entrada = "Ana Pérez"
s.agregar_responsable()
assert s.responsable_activo == "Ana Pérez"
assert s.responsable_error is None

# Abrir «Nuevo» de reactivo.
s.abrir_formulario_nuevo("reactivos")
assert s.formulario_abierto is True
assert s.formulario_modo == "crear"
assert s.formulario_origen == "reactivos"
assert s.formulario_id is None
assert s.formulario_errores == {}
for campo in (
    "nombre",
    "zona",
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
    "nro_envases",
    "nfpa_salud",
    "nfpa_inflamabilidad",
    "nfpa_reactividad",
    "nfpa_especifico",
    "stock_minimo",
    "observaciones",
):
    assert campo in s.formulario_campos

# Catálogos derivados del inventario vigente.
assert "Nevera" in s.catalogo_zonas
assert "Ácidos" in s.catalogo_categorias_reactivo
assert "Frasco" in s.catalogo_recipientes
assert "Nevera 2" in s.catalogo_ubicaciones
assert "Química" in s.catalogo_categorias_biblioteca
for nfpa in ("OX", "W", "SA", "Corrosivo"):
    assert nfpa in s.catalogo_nfpa_especifico

# Alta de valor nuevo en desplegable extensible: normaliza, agrega y selecciona.
s.cambiar_entrada_catalogo("zona", "  Estantes   nuevos ")
s.agregar_valor_catalogo("zona")
assert s.formulario_campos["zona"] == "Estantes nuevos"
assert "Estantes nuevos" in s.catalogo_zonas
# Coincidencia por mayúsculas/espacios: reutiliza el existente sin duplicar.
s.cambiar_entrada_catalogo("zona", " nevera ")
s.agregar_valor_catalogo("zona")
assert s.formulario_campos["zona"] == "Nevera"
assert sum(1 for z in s.catalogo_zonas if z.casefold() == "nevera") == 1
# Vacío rechazado en español.
s.cambiar_entrada_catalogo("zona", "   ")
s.agregar_valor_catalogo("zona")
assert "vacío" in (s.formulario_catalogo_errores.get("zona") or "").lower()
assert s.formulario_campos["zona"] == "Nevera"

# Guardar inválido: errores por campo y sin tocar la BD.
s.cambiar_entrada_catalogo("zona", "")
s.cambiar_campo_formulario("nombre", "")
s.cambiar_campo_formulario("cantidad", "-3")
s.cambiar_campo_formulario("nro_envases", "2.0")
s.cambiar_campo_formulario("nfpa_salud", "5")
s.cambiar_campo_formulario("stock_minimo", "1 234")
s.guardar_formulario()
assert s.formulario_abierto is True
assert {"nombre", "cantidad", "nro_envases", "nfpa_salud", "stock_minimo"} <= set(
    s.formulario_errores
)
assert all(mensaje for mensaje in s.formulario_errores.values())
with db.fabrica_sesiones()() as sesion:
    assert sesion.scalar(select(func.count()).select_from(Reactivo)) == 1
    assert sesion.scalar(select(func.count()).select_from(HistorialCambio)) == 0

# Guardar válido: crea, cierra, actualiza vistas conservando filtros.
s.r_zona = "Nevera"
s.r_busqueda = ""
s.r_riesgo_alto = False
s.r_pagina = 1
s.cambiar_campo_formulario("nombre", "Reactivo nuevo")
s.cambiar_campo_formulario("zona", "Nevera")
s.cambiar_campo_formulario("cantidad", "2,5")
s.cambiar_campo_formulario("unidad", "L")
s.cambiar_campo_formulario("stock_minimo", "0,5")
s.cambiar_campo_formulario("estado_fisico", "Líquido")
s.cambiar_campo_formulario("nro_envases", "3")
s.cambiar_campo_formulario("nfpa_salud", "2")
s.guardar_formulario()
assert s.formulario_abierto is False
assert s.formulario_errores == {}
assert s.r_zona == "Nevera"
assert s.r_busqueda == ""
assert len(s.reactivos_datos) == 2
assert {fila["nombre"] for fila in s.reactivos_datos} == {
    "Reactivo existente",
    "Reactivo nuevo",
}
with db.fabrica_sesiones()() as sesion:
    assert sesion.scalar(select(func.count()).select_from(Reactivo)) == 2
    assert sesion.scalar(select(func.count()).select_from(HistorialCambio)) == 1

# Edición precargada desde la ficha: misma raíz modal y título accesible nuevo.
s.abrir_ficha(id_reactivo, "reactivos")
assert s.ficha_titulo_accesible == "Reactivo existente"
s.abrir_formulario_editar()
assert s.formulario_abierto is False
assert s.ficha_abierta is True
assert s.ficha_modo == "editar"
assert s.ficha_titulo_accesible == "Editar reactivo"
assert s.formulario_modo == "editar"
assert s.formulario_origen == "reactivos"
assert s.formulario_id == id_reactivo
assert s.formulario_campos["nombre"] == "Reactivo existente"
assert s.formulario_campos["cantidad"] == "5"
assert s.formulario_campos["stock_minimo"] == "1"

# Cancelar la edición recupera la ficha en detalle sin cerrarla.
s.cancelar_accion()
assert s.formulario_abierto is False
assert s.formulario_errores == {}
assert s.ficha_abierta is True
assert s.ficha_modo == "detalle"
assert s.ficha_titulo_accesible == "Reactivo existente"

# Guardar sin cambios no escribe ni bitacora y cierra la ficha completa.
s.abrir_formulario_editar()
assert s.ficha_modo == "editar"
assert s.formulario_abierto is False
s.guardar_formulario()
assert s.formulario_abierto is False
assert s.ficha_abierta is False
assert s.ficha_modo == "detalle"
assert s.formulario_errores == {}
with db.fabrica_sesiones()() as sesion:
    assert sesion.scalar(select(func.count()).select_from(HistorialCambio)) == 1

# Edición con cambios.
s.abrir_ficha(id_reactivo, "reactivos")
s.abrir_formulario_editar()
assert s.formulario_abierto is False
assert s.ficha_abierta is True
assert s.ficha_modo == "editar"
s.cambiar_campo_formulario("cantidad", "6,5")
s.cambiar_campo_formulario("stock_minimo", "")
s.guardar_formulario()
assert s.formulario_abierto is False
assert s.ficha_abierta is False
assert s.ficha_modo == "detalle"
assert s.formulario_errores == {}
assert s.r_zona == "Nevera"
with db.fabrica_sesiones()() as sesion:
    reactivo_db = sesion.get(Reactivo, id_reactivo)
    assert reactivo_db.cantidad == 6.5
    assert reactivo_db.stock_minimo is None
    assert sesion.scalar(select(func.count()).select_from(HistorialCambio)) == 2

# Formulario de Biblioteca: sin campos de reactivo y crea con estado disponible.
s.b_categoria = "Química"
s.abrir_formulario_nuevo("biblioteca")
assert s.formulario_abierto is True
assert s.formulario_origen == "biblioteca"
assert set(s.formulario_campos) == {"titulo", "autor", "categoria", "codigo"}
assert "cantidad" not in s.formulario_campos
s.cambiar_campo_formulario("titulo", "Libro nuevo")
s.cambiar_campo_formulario("autor", "Otra Autora")
s.cambiar_campo_formulario("categoria", "Química")
s.cambiar_campo_formulario("codigo", "Q-2")
s.guardar_formulario()
assert s.formulario_abierto is False
assert s.formulario_errores == {}
assert s.b_categoria == "Química"
assert len(s.biblioteca_datos) == 2
with db.fabrica_sesiones()() as sesion:
    libros = sesion.scalars(
        select(MaterialBibliografico).order_by(MaterialBibliografico.id)
    ).all()
    assert len(libros) == 2
    assert libros[1].titulo == "Libro nuevo"
    assert libros[1].estado_prestamo == "disponible"
    entradas = sesion.scalars(
        select(HistorialCambio).order_by(HistorialCambio.id)
    ).all()
    assert entradas[-1].tipo_registro == "bibliográfico"
    assert entradas[-1].tipo_accion == "creación"

# Biblioteca inválida (título vacío): error por campo sin escribir.
s.abrir_formulario_nuevo("biblioteca")
s.cambiar_campo_formulario("titulo", "   ")
s.guardar_formulario()
assert s.formulario_abierto is True
assert "titulo" in s.formulario_errores
with db.fabrica_sesiones()() as sesion:
    assert sesion.scalar(select(func.count()).select_from(MaterialBibliografico)) == 2

# Cancelar cierra sin errores.
s.cerrar_formulario()
assert s.formulario_abierto is False

# La ficha se alimenta de secciones: Identificación siempre y vacías omitidas.
s.abrir_ficha(id_reactivo, "reactivos")
secciones = s.ficha_secciones
assert [seccion["titulo"] for seccion in secciones] == [
    "Identificación",
    "Stock y ubicación",
    "Seguridad NFPA 704",
    "Observaciones",
]
bloques = {
    etiqueta: valor
    for seccion in secciones
    for etiqueta, valor in seccion["bloques"]
}
assert bloques["Stock mínimo"] == "Sin dato"
assert bloques["Nombre"] == "Reactivo existente"
assert s.ficha_titulo == "Reactivo existente"
assert s.ficha_titulo_accesible == "Reactivo existente"

# Un reactivo sin observaciones omite esa sección.
id_nuevo = next(
    fila["id"] for fila in s.reactivos_datos if fila["nombre"] == "Reactivo nuevo"
)
s.abrir_ficha(id_nuevo, "reactivos")
assert [seccion["titulo"] for seccion in s.ficha_secciones] == [
    "Identificación",
    "Stock y ubicación",
    "Seguridad NFPA 704",
]

# Biblioteca: una sola sección Identificación y título accesible de material.
s.abrir_ficha(id_libro, "biblioteca")
assert [seccion["titulo"] for seccion in s.ficha_secciones] == ["Identificación"]
assert len(s.ficha_secciones[0]["bloques"]) == 5
assert s.ficha_titulo == "Libro existente"
assert s.ficha_titulo_accesible == "Libro existente"
s.abrir_formulario_editar_ficha()
assert s.formulario_abierto is False
assert s.ficha_abierta is True
assert s.ficha_modo == "editar"
assert s.ficha_titulo_accesible == "Editar material"
s.cancelar_accion()
assert s.ficha_abierta is True
assert s.ficha_modo == "detalle"
with db.fabrica_sesiones()() as sesion:
    assert sesion.scalar(select(func.count()).select_from(HistorialCambio)) == 3

print("gestion-formularios-ok")
"""

_SCRIPT_ELIMINACION = r"""
import os
from pathlib import Path

from sqlalchemy import func, select

from inventario_ibe import db
from inventario_ibe.estado import EstadoConsulta
from inventario_ibe.models import (
    HistorialCambio,
    MaterialBibliografico,
    Reactivo,
)

ruta = Path(os.environ["INVENTARIO_BD_PRUEBA"])
db.RUTA_BD_POR_DEFECTO = ruta
db.init_db(ruta)

with db.fabrica_sesiones()() as sesion:
    reactivo = Reactivo(
        zona="Nevera",
        ubicacion="Nevera 2",
        categoria="Ácidos",
        nombre="Reactivo a eliminar",
        estado_fisico="Líquido",
        cantidad=5.0,
        unidad="L",
        nro_envases=2,
        nfpa_salud=2,
        nfpa_inflamabilidad=1,
        nfpa_reactividad=0,
        nfpa_especifico="Corrosivo",
        stock_minimo=1.0,
    )
    libro = MaterialBibliografico(
        titulo="Libro a eliminar",
        autor="Autor",
        categoria="Química",
        codigo="Q-9",
        estado_prestamo="disponible",
    )
    sesion.add(reactivo)
    sesion.add(libro)
    sesion.commit()
    id_reactivo = reactivo.id
    id_libro = libro.id

s = EstadoConsulta()
s.cargar_inventario()
assert len(s.reactivos_datos) == 1
assert len(s.biblioteca_datos) == 1

# Sin responsable activo no se abre la confirmación de eliminación (RF-4).
s.abrir_ficha(id_reactivo, "reactivos")
s.pedir_eliminacion()
assert s.eliminacion_abierto is False
assert s.ficha_abierta is True
assert "responsable" in (s.responsable_error or "").lower()
with db.fabrica_sesiones()() as sesion:
    assert sesion.scalar(select(func.count()).select_from(Reactivo)) == 1

# Confirmar sin responsable tampoco elimina.
s.responsable_entrada = "Ana Pérez"
s.agregar_responsable()
s.responsable_activo = None
s.eliminacion_abierto = True
s.eliminacion_id = id_reactivo
s.eliminacion_origen = "reactivos"
s.confirmar_eliminacion()
assert "responsable" in (s.responsable_error or "").lower()
with db.fabrica_sesiones()() as sesion:
    assert sesion.scalar(select(func.count()).select_from(Reactivo)) == 1

# Con responsable, pedir eliminación abre el diálogo con el nombre del registro.
s.responsable_activo = "Ana Pérez"
s.seleccionar_responsable("Ana Pérez")
s.r_zona = "Nevera"
s.r_pagina = 2
s.pedir_eliminacion()
assert s.eliminacion_abierto is True
assert s.eliminacion_id == id_reactivo
assert s.eliminacion_nombre == "Reactivo a eliminar"
assert "Reactivo a eliminar" in s.eliminacion_mensaje
assert "definitiva" in s.eliminacion_mensaje.lower()
assert s.ficha_abierta is False
assert s.ficha_modo == "detalle"

# Cancelar (o Escape/clic fuera, que cierran el diálogo) no cambia nada y
# devuelve a la tabla con la ficha ya cerrada.
s.cancelar_eliminacion(False)
assert s.eliminacion_abierto is False
assert s.eliminacion_id is None
assert s.ficha_abierta is False
assert s.total_reactivos == 1
with db.fabrica_sesiones()() as sesion:
    assert sesion.scalar(select(func.count()).select_from(Reactivo)) == 1
    assert sesion.scalar(select(func.count()).select_from(HistorialCambio)) == 0

# Confirmar elimina, cierra la ficha, conserva filtros vigentes y ajusta la página.
# La zona «Nevera» quedó sin registros: el filtro obsoleto se restablece (RF-15).
s.abrir_ficha(id_reactivo, "reactivos")
s.pedir_eliminacion()
assert s.eliminacion_abierto is True
assert s.ficha_abierta is False
s.confirmar_eliminacion()
assert s.eliminacion_abierto is False
assert s.eliminacion_id is None
assert s.eliminacion_nombre is None
assert s.ficha_abierta is False
assert s.r_zona is None
assert s.r_pagina == 1
assert s.total_reactivos == 0
assert s.reactivos_datos == []
with db.fabrica_sesiones()() as sesion:
    assert sesion.scalar(select(func.count()).select_from(Reactivo)) == 0
    entradas = sesion.scalars(select(HistorialCambio)).all()
    assert len(entradas) == 1
    entrada = entradas[0]
    assert entrada.tipo_accion == "eliminación"
    assert entrada.tipo_registro == "reactivo"
    assert entrada.nombre_registro == "Reactivo a eliminar"
    assert "Eliminación del registro" in entrada.impacto
    assert "Nombre: Reactivo a eliminar" in entrada.impacto
    assert "Cantidad: 5" in entrada.impacto
    assert "Stock mínimo: 1" in entrada.impacto

# Biblioteca: pedir, cancelar y confirmar con instantánea y contador actualizado.
s.b_categoria = "Química"
s.b_pagina = 2
s.abrir_ficha(id_libro, "biblioteca")
s.pedir_eliminacion()
assert s.eliminacion_abierto is True
assert s.eliminacion_id == id_libro
assert s.eliminacion_nombre == "Libro a eliminar"
assert "Libro a eliminar" in s.eliminacion_mensaje
assert s.ficha_abierta is False
s.cancelar_eliminacion()
assert s.total_biblioteca == 1
assert s.ficha_abierta is False
s.abrir_ficha(id_libro, "biblioteca")
s.pedir_eliminacion()
s.confirmar_eliminacion()
assert s.eliminacion_abierto is False
assert s.ficha_abierta is False
# La categoría «Química» quedó sin registros: filtro obsoleto restablecido (RF-15).
assert s.b_categoria is None
assert s.b_pagina == 1
assert s.total_biblioteca == 0
with db.fabrica_sesiones()() as sesion:
    assert sesion.scalar(select(func.count()).select_from(MaterialBibliografico)) == 0
    entradas = sesion.scalars(
        select(HistorialCambio).order_by(HistorialCambio.id)
    ).all()
    assert len(entradas) == 2
    ultima = entradas[-1]
    assert ultima.tipo_accion == "eliminación"
    assert ultima.tipo_registro == "bibliográfico"
    assert ultima.nombre_registro == "Libro a eliminar"
    assert "Título: Libro a eliminar" in ultima.impacto

# Confirmar un id inexistente deja un error en español sin escribir.
s.eliminacion_abierto = True
s.eliminacion_id = 999
s.eliminacion_origen = "reactivos"
s.confirmar_eliminacion()
assert s.eliminacion_error
assert "reactivo" in s.eliminacion_error.lower() or "existe" in s.eliminacion_error.lower()
with db.fabrica_sesiones()() as sesion:
    assert sesion.scalar(select(func.count()).select_from(HistorialCambio)) == 2

print("gestion-eliminacion-ok")
"""

_SCRIPT_DESCUENTO = r"""
import os
from pathlib import Path

from sqlalchemy import func, select

from inventario_ibe import db
from inventario_ibe.estado import EstadoConsulta
from inventario_ibe.models import (
    HistorialCambio,
    MaterialBibliografico,
    Reactivo,
)

ruta = Path(os.environ["INVENTARIO_BD_PRUEBA"])
db.RUTA_BD_POR_DEFECTO = ruta
db.init_db(ruta)

with db.fabrica_sesiones()() as sesion:
    reactivo = Reactivo(
        zona="Nevera",
        ubicacion="Nevera 2",
        categoria="Ácidos",
        nombre="Reactivo con stock",
        estado_fisico="Líquido",
        cantidad=500.0,
        unidad="ml",
        stock_minimo=50.0,
    )
    sin_cantidad = Reactivo(
        zona="Nevera",
        nombre="Reactivo sin cantidad",
        unidad=None,
        cantidad=None,
    )
    libro = MaterialBibliografico(
        titulo="Libro sin consumo",
        estado_prestamo="disponible",
    )
    sesion.add(reactivo)
    sesion.add(sin_cantidad)
    sesion.add(libro)
    sesion.commit()
    id_reactivo = reactivo.id
    id_sin_cantidad = sin_cantidad.id
    id_libro = libro.id

s = EstadoConsulta()
s.cargar_inventario()
assert len(s.reactivos_datos) == 2
assert len(s.biblioteca_datos) == 1

# Sin responsable no se abre el descuento (RF-4).
s.abrir_ficha(id_reactivo, "reactivos")
s.abrir_descuento()
assert s.descuento_abierto is False
assert s.ficha_abierta is True
assert s.ficha_modo == "detalle"
assert "responsable" in (s.responsable_error or "").lower()

# Con responsable el descuento reemplaza el contenido de la misma ficha.
s.responsable_entrada = "Ana Pérez"
s.agregar_responsable()
s.r_zona = "Nevera"
s.abrir_descuento()
assert s.descuento_abierto is False
assert s.ficha_abierta is True
assert s.ficha_modo == "descontar"
assert s.ficha_titulo_accesible == "Descontar consumo"
assert s.descuento_id == id_reactivo
assert s.descuento_unidad == "ml"
assert s.descuento_cantidad_disponible == 500.0
assert "500 ml" in s.descuento_disponible_texto
assert s.descuento_cantidad == ""
assert s.descuento_error is None

# Validación en vivo: 0, exceso y valor válido.
s.cambiar_cantidad_descuento("0")
assert s.descuento_error
assert "cantidad" in s.descuento_error.lower() or "número" in s.descuento_error.lower()
s.cambiar_cantidad_descuento("600")
assert "500" in (s.descuento_error or "")
assert "disponible" in (s.descuento_error or "").lower()
assert "menor o igual" in (s.descuento_error or "").lower()
s.cambiar_cantidad_descuento("0,1")
assert s.descuento_error is None

# Aplicar descuento válido: actualiza cantidad, bitácora, cierra la ficha y conserva filtros.
s.aplicar_descuento_ui()
assert s.descuento_abierto is False
assert s.descuento_error is None
assert s.descuento_id is None
assert s.r_zona == "Nevera"
assert s.ficha_abierta is False
assert s.ficha_modo == "detalle"
fila_actual = next(
    fila for fila in s.reactivos_datos if fila["id"] == id_reactivo
)
assert fila_actual["cantidad"] == 499.9
s.abrir_ficha(id_reactivo, "reactivos")
bloques = {
    etiqueta: valor
    for seccion in s.ficha_secciones
    for etiqueta, valor in seccion["bloques"]
}
assert bloques["Cantidad"] == "499.9"

with db.fabrica_sesiones()() as sesion:
    reactivo_db = sesion.get(Reactivo, id_reactivo)
    assert reactivo_db.cantidad == 499.9
    entradas = sesion.scalars(select(HistorialCambio)).all()
    assert len(entradas) == 1
    entrada = entradas[0]
    assert entrada.tipo_accion == "descuento"
    assert entrada.tipo_registro == "reactivo"
    assert entrada.nombre_registro == "Reactivo con stock"
    assert "Cantidad anterior: 500 ml" in entrada.impacto
    assert "Cantidad descontada: 0.1 ml" in entrada.impacto
    assert "Cantidad resultante: 499.9 ml" in entrada.impacto

# Exceso al aplicar: rechazo con disponible, sin escribir y sin cerrar la ficha.
s.abrir_descuento()
assert s.ficha_modo == "descontar"
s.cambiar_cantidad_descuento("1000")
s.aplicar_descuento_ui()
assert s.descuento_abierto is False
assert s.ficha_abierta is True
assert s.ficha_modo == "descontar"
assert "499.9" in (s.descuento_error or "")
assert "disponible" in (s.descuento_error or "").lower()
with db.fabrica_sesiones()() as sesion:
    assert sesion.get(Reactivo, id_reactivo).cantidad == 499.9
    assert sesion.scalar(select(func.count()).select_from(HistorialCambio)) == 1

# Cancelar (o Escape/clic fuera) vuelve a la ficha en detalle sin cambios.
s.cambiar_cantidad_descuento("1")
s.cancelar_descuento(False)
assert s.descuento_abierto is False
assert s.descuento_id is None
assert s.descuento_error is None
assert s.ficha_abierta is True
assert s.ficha_modo == "detalle"
assert s.ficha_titulo_accesible == "Reactivo con stock"
with db.fabrica_sesiones()() as sesion:
    assert sesion.get(Reactivo, id_reactivo).cantidad == 499.9
    assert sesion.scalar(select(func.count()).select_from(HistorialCambio)) == 1

# Descuento exacto a 0 deja cantidad 0 y cierra la ficha.
s.abrir_descuento()
s.cambiar_cantidad_descuento("499,9")
s.aplicar_descuento_ui()
assert s.descuento_abierto is False
assert s.descuento_error is None
assert s.ficha_abierta is False
assert s.ficha_modo == "detalle"
with db.fabrica_sesiones()() as sesion:
    assert sesion.get(Reactivo, id_reactivo).cantidad == 0.0
    entradas = sesion.scalars(
        select(HistorialCambio).order_by(HistorialCambio.id)
    ).all()
    assert len(entradas) == 2
    assert "Cantidad resultante: 0 ml" in entradas[-1].impacto

# Reactivo sin cantidad definida: se indica en español y no permite descontar.
s.abrir_ficha(id_sin_cantidad, "reactivos")
s.abrir_descuento()
assert s.descuento_abierto is False
assert s.ficha_abierta is True
assert s.ficha_modo == "descontar"
assert s.descuento_error
assert "cantidad" in s.descuento_error.lower()
assert "definida" in s.descuento_error.lower() or "asign" in s.descuento_error.lower()
s.cambiar_cantidad_descuento("1")
s.aplicar_descuento_ui()
assert s.descuento_error
assert s.ficha_abierta is True
assert s.ficha_modo == "descontar"
with db.fabrica_sesiones()() as sesion:
    assert sesion.get(Reactivo, id_sin_cantidad).cantidad is None
    assert sesion.scalar(select(func.count()).select_from(HistorialCambio)) == 2
s.cancelar_descuento()
assert s.ficha_abierta is True
assert s.ficha_modo == "detalle"

# Biblioteca no permite abrir descuento.
s.abrir_ficha(id_libro, "biblioteca")
s.abrir_descuento()
assert s.descuento_abierto is False
assert s.ficha_abierta is True
assert s.ficha_modo == "detalle"

# Sin responsable activo aplicar tampoco escribe.
s.ficha_abierta = True
s.ficha_id = id_reactivo
s.ficha_origen = "reactivos"
s.descuento_abierto = True
s.descuento_id = id_reactivo
s.descuento_cantidad = "1"
s.responsable_activo = None
s.aplicar_descuento_ui()
assert "responsable" in (s.responsable_error or "").lower()
with db.fabrica_sesiones()() as sesion:
    assert sesion.get(Reactivo, id_reactivo).cantidad == 0.0
    assert sesion.scalar(select(func.count()).select_from(HistorialCambio)) == 2

print("gestion-descuento-ok")
"""

_SCRIPT_ALERTAS = r"""
import os
from pathlib import Path

from inventario_ibe import db
from inventario_ibe.estado import EstadoConsulta
from inventario_ibe.models import Reactivo

ruta = Path(os.environ["INVENTARIO_BD_PRUEBA"])
db.RUTA_BD_POR_DEFECTO = ruta
db.init_db(ruta)

with db.fabrica_sesiones()() as sesion:
    filas = [
        Reactivo(
            zona="Nevera",
            nombre="Agotado Nevera",
            cantidad=0.0,
            stock_minimo=None,
        ),
        Reactivo(
            zona="Nevera",
            nombre="Stock bajo Nevera",
            cantidad=5.0,
            unidad="ml",
            stock_minimo=5.0,
            nfpa_salud=3,
        ),
        Reactivo(
            zona="Nevera",
            nombre="Sin alerta Nevera",
            cantidad=10.0,
            unidad="ml",
            stock_minimo=5.0,
        ),
        Reactivo(
            zona="Nevera",
            nombre="Sin cantidad Nevera",
            cantidad=None,
            stock_minimo=5.0,
        ),
        Reactivo(
            zona="Nevera",
            nombre="Stock minimo cero Nevera",
            cantidad=5.0,
            unidad="ml",
            stock_minimo=0.0,
        ),
        Reactivo(
            zona="Estantes",
            nombre="Stock bajo Estantes",
            cantidad=5.0,
            unidad="ml",
            stock_minimo=5.0,
        ),
    ]
    for fila in filas:
        sesion.add(fila)
    sesion.commit()
    ids = {fila.nombre: fila.id for fila in filas}

s = EstadoConsulta()
s.cargar_inventario()
assert s.total_reactivos == 6
assert s.r_solo_stock_bajo is False

estados = {
    fila["nombre"]: fila["estado_alerta"]
    for fila in s.filas_reactivos_vista
}
assert estados == {
    "Agotado Nevera": "agotado",
    "Stock bajo Nevera": "stock_bajo",
    "Sin alerta Nevera": None,
    "Sin cantidad Nevera": None,
    "Stock minimo cero Nevera": None,
    "Stock bajo Estantes": "stock_bajo",
}

# NFPA presente precalculado por fila para distinguir datos de ausencia total.
nfpa_presente = {
    fila["nombre"]: fila["nfpa_presente"] for fila in s.filas_reactivos_vista
}
assert nfpa_presente == {
    "Agotado Nevera": False,
    "Stock bajo Nevera": True,
    "Sin alerta Nevera": False,
    "Sin cantidad Nevera": False,
    "Stock minimo cero Nevera": False,
    "Stock bajo Estantes": False,
}

# Activar el filtro deja solo reactivos con alerta; KPI y sidebar siguen globales.
s.establecer_solo_stock_bajo_reactivos(True)
assert s.r_solo_stock_bajo is True
assert s.resultado_reactivos["total"] == 3
assert s.total_reactivos == 6
assert s.kpis_reactivos[0]["conteo"] == 6
assert s.kpis_reactivos[2]["conteo"] == 5
nombres_filtrados = {fila["nombre"] for fila in s.filas_reactivos_vista}
assert nombres_filtrados == {
    "Agotado Nevera",
    "Stock bajo Nevera",
    "Stock bajo Estantes",
}
assert "3" in s.resumen_reactivos and "de 3" in s.resumen_reactivos

# Conjunción con tarjeta de zona y riesgo alto.
s.aplicar_tarjeta_zona("Nevera")
assert s.r_solo_stock_bajo is True
assert s.resultado_reactivos["total"] == 2
s.establecer_riesgo_alto_reactivos(True)
assert s.resultado_reactivos["total"] == 1
assert s.filas_reactivos_vista[0]["nombre"] == "Stock bajo Nevera"

# El filtro se conserva al cambiar de sección y volver.
s.establecer_riesgo_alto_reactivos(False)
s.aplicar_tarjeta_zona(None)
s.cambiar_seccion("biblioteca")
s.cambiar_seccion("reactivos")
assert s.r_solo_stock_bajo is True
assert s.resultado_reactivos["total"] == 3

# «Limpiar filtros» apaga también «Solo stock bajo».
s.limpiar_filtros_reactivos()
assert s.r_solo_stock_bajo is False
assert s.r_zona is None
assert s.r_riesgo_alto is False
assert s.resultado_reactivos["total"] == 6

# La ficha expone el estado de alerta del reactivo activo.
s.ficha_abierta = True
s.ficha_origen = "reactivos"
s.ficha_id = ids["Agotado Nevera"]
assert s.ficha_alerta == "agotado"
s.ficha_id = ids["Stock bajo Nevera"]
assert s.ficha_alerta == "stock_bajo"
s.ficha_id = ids["Sin alerta Nevera"]
assert s.ficha_alerta is None
s.ficha_origen = "biblioteca"
s.ficha_id = 1
assert s.ficha_alerta is None

print("gestion-alertas-ok")
"""

_SCRIPT_EXPORTACION = r"""
import os
from datetime import datetime, timedelta
from pathlib import Path

from openpyxl import load_workbook
from sqlalchemy import func, select

from inventario_ibe import db
from inventario_ibe.estado import EstadoConsulta
from inventario_ibe.gestion import exportacion
from inventario_ibe.models import (
    HistorialCambio,
    MaterialBibliografico,
    Reactivo,
)

ruta = Path(os.environ["INVENTARIO_BD_PRUEBA"])
temporales = Path(os.environ["INVENTARIO_TEMPORALES_PRUEBA"])
exportacion.DIRECTORIO_TEMPORALES = temporales
db.RUTA_BD_POR_DEFECTO = ruta
db.init_db(ruta)

with db.fabrica_sesiones()() as sesion:
    sesion.add(
        Reactivo(
            zona="Estantes",
            nombre="Agotado",
            cantidad=0.0,
            unidad="ml",
            stock_minimo=1.0,
        )
    )
    sesion.add(
        Reactivo(
            zona="Nevera",
            nombre="Stock bajo",
            cantidad=5.0,
            unidad="ml",
            stock_minimo=5.0,
            nfpa_salud=3,
        )
    )
    for indice in range(25):
        sesion.add(
            Reactivo(
                zona="Nevera",
                nombre=f"Normal {indice:02d}",
                cantidad=10.0,
                unidad="ml",
                stock_minimo=5.0,
            )
        )
    sesion.add(
        MaterialBibliografico(
            titulo="Libro de química",
            autor="Autor Q",
            categoria="Química",
            codigo="Q-1",
            estado_prestamo="disponible",
        )
    )
    sesion.add(
        MaterialBibliografico(
            titulo="Libro de biología",
            autor="Autor B",
            categoria="Biología",
            codigo="B-1",
            estado_prestamo="disponible",
        )
    )
    base = datetime(2026, 1, 1, 12, 0, 0)
    for indice in range(26):
        sesion.add(
            HistorialCambio(
                fecha_hora=base + timedelta(minutes=indice),
                responsable="Ana",
                tipo_accion="creación",
                tipo_registro="reactivo",
                nombre_registro=f"Registro {indice}",
                impacto=f"Impacto {indice}",
            )
        )
    sesion.commit()

# La carga inicial limpia temporales antiguos y conserva los recientes.
temporales.mkdir(parents=True, exist_ok=True)
viejo = temporales / "viejo.xlsx"
viejo.write_bytes(b"viejo")
hace_una_hora = (datetime.now() - timedelta(hours=1)).timestamp()
os.utime(viejo, (hace_una_hora, hace_una_hora))
reciente = temporales / "reciente.xlsx"
reciente.write_bytes(b"reciente")
s = EstadoConsulta()
s.cargar_inventario()
assert not viejo.exists()
assert reciente.exists()
reciente.unlink()
assert s.responsable_activo is None
assert s.puede_escribir is False
with db.fabrica_sesiones()() as sesion:
    bitacora_inicial = sesion.scalar(select(func.count()).select_from(HistorialCambio))
assert bitacora_inicial == 26
assert len(s.reactivos_datos) == 27
assert s.total_reactivos == 27
assert len(s.resultado_reactivos["filas"]) == 25  # paginado en la interfaz


def _ultimo(prefijo: str):
    archivos = sorted(
        temporales.glob(f"inventario-{prefijo}-*.xlsx"),
        key=lambda p: (p.stat().st_mtime_ns, p.name),
    )
    assert archivos, f"No se encontró exportación {prefijo}"
    return archivos[-1]


def _hoja(archivo: Path):
    libro = load_workbook(archivo)
    return libro, libro.active


# Exportar Reactivos sin filtros: vista filtrada completa, no solo la página.
s.exportar_reactivos()
archivo = _ultimo("reactivos")
libro, hoja = _hoja(archivo)
try:
    assert [c.value for c in hoja[1]] == [
        encabezado for _campo, encabezado in exportacion.COLUMNAS_REACTIVOS
    ]
    assert hoja.max_row == 28  # cabecera + 27 reactivos (más que una página)
    assert hoja.max_column == len(exportacion.COLUMNAS_REACTIVOS)
finally:
    libro.close()

# Con «Solo stock bajo» y filtros activos: solo la vista filtrada, sin bitácora.
s.establecer_solo_stock_bajo_reactivos(True)
s.exportar_reactivos()
archivo = _ultimo("reactivos")
libro, hoja = _hoja(archivo)
try:
    assert hoja.max_row == 3
    nombres = {hoja.cell(row=fila, column=1).value for fila in (2, 3)}
    assert nombres == {"Agotado", "Stock bajo"}
    alerta = {
        hoja.cell(row=fila, column=hoja.max_column).value for fila in (2, 3)
    }
    assert alerta == {"Agotado", "Stock bajo"}
finally:
    libro.close()
assert s.total_reactivos == 27  # contador global intacto
assert s.resultado_reactivos["total"] == 2
assert s.r_solo_stock_bajo is True

# Conjunción con búsqueda: sin resultados genera archivo con encabezados y 0 filas.
s.cambiar_busqueda_reactivos("no existe")
s.exportar_reactivos()
archivo = _ultimo("reactivos")
libro, hoja = _hoja(archivo)
try:
    assert hoja.max_row == 1
    assert hoja.max_column == len(exportacion.COLUMNAS_REACTIVOS)
finally:
    libro.close()
s.limpiar_filtros_reactivos()

# Exportar Biblioteca con filtro de categoría y sin responsable.
s.b_categoria = "Química"
s.exportar_biblioteca()
archivo = _ultimo("biblioteca")
libro, hoja = _hoja(archivo)
try:
    assert [c.value for c in hoja[1]] == [
        encabezado for _campo, encabezado in exportacion.COLUMNAS_BIBLIOTECA
    ]
    assert hoja.max_row == 2
    assert hoja.cell(row=2, column=1).value == "Libro de química"
    assert hoja.cell(row=2, column=5).value == "disponible"
finally:
    libro.close()
assert s.b_categoria == "Química"
assert len(s.biblioteca_datos) == 2

# Exportar Historial completo (26 entradas > página de 25), más reciente primero.
s.exportar_historial()
archivo = _ultimo("historial")
libro, hoja = _hoja(archivo)
try:
    assert [c.value for c in hoja[1]] == [
        encabezado for _campo, encabezado in exportacion.COLUMNAS_HISTORIAL
    ]
    assert hoja.max_row == 27
    assert hoja.cell(row=2, column=1).value == datetime(2026, 1, 1, 12, 25, 0)
    assert hoja.cell(row=27, column=1).value == datetime(2026, 1, 1, 12, 0, 0)
finally:
    libro.close()

# Exportar no exige responsable ni añade entradas a la bitácora.
with db.fabrica_sesiones()() as sesion:
    assert sesion.scalar(select(func.count()).select_from(HistorialCambio)) == 26
    assert sesion.scalar(select(func.count()).select_from(Reactivo)) == 27

# Fallo de generación: mensaje en español sin traza ni archivos parciales.
original_exportar_vista = exportacion.exportar_vista
def fallar(*args, **kwargs):
    raise RuntimeError("fallo simulado de exportación")
exportacion.exportar_vista = fallar
try:
    s.exportar_reactivos()
    assert s.exportacion_error
    assert "exportar" in s.exportacion_error.lower() or "archivo" in s.exportacion_error.lower()
finally:
    exportacion.exportar_vista = original_exportar_vista

# La recarga inicial limpia los temporales antiguos acumulados (los recientes se conservan).
for archivo_exportado in temporales.glob("*.xlsx"):
    os.utime(archivo_exportado, (hace_una_hora, hace_una_hora))
s.cargar_inventario()
assert list(temporales.glob("*.xlsx")) == []

print("gestion-exportacion-ok")
"""


def test_estado_responsable_flujo_completo_en_bd_temporal(tmp_path: Path) -> None:
    ruta = tmp_path / "responsables.db"
    entorno = os.environ.copy()
    entorno["INVENTARIO_BD_PRUEBA"] = str(ruta)
    entorno["PYTHONPATH"] = os.pathsep.join(
        [str(RAIZ), entorno.get("PYTHONPATH", "")]
    )
    entorno["PYTEST_CURRENT_TEST"] = (
        "tests/test_estado_gestion.py::"
        "test_estado_responsable_flujo_completo_en_bd_temporal"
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
        f"Fallo en el flujo del responsable:\n"
        f"stdout: {resultado.stdout}\nstderr: {resultado.stderr}"
    )
    assert "gestion-responsable-ok" in resultado.stdout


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


def test_estado_define_campos_eventos_y_guard_de_responsable() -> None:
    arbol = _ast_archivo(ARCHIVO_ESTADO)
    clase = _clase(arbol, "EstadoConsulta")
    campos = _nombres_asignados(clase)
    assert {
        "responsable_activo",
        "responsables",
        "responsable_entrada",
        "responsable_error",
        "responsable_recordado",
        "popover_responsable_abierto",
        "popover_responsable_instancia",
        "aviso_responsable_modal",
        "ancho_ventana",
    } <= campos
    metodos = _metodos(clase)
    assert {
        "seleccionar_responsable",
        "elegir_responsable",
        "agregar_responsable",
        "restaurar_responsable",
        "cambiar_responsable_entrada",
        "abrir_popover_responsable",
        "cerrar_popover_responsable",
        "puede_escribir",
        "mensaje_sin_responsable",
        "exigir_responsable_activo",
        "actualizar_ancho_ventana",
        "inicializar_ancho_ventana",
        "es_movil",
        "_hay_dialogo_modal_abierto",
    } <= metodos

    fuente = ARCHIVO_ESTADO.read_text(encoding="utf-8")
    assert "rx.LocalStorage" in fuente
    assert "CLAVE_ALMACENAMIENTO_RESPONSABLE" in fuente
    assert "Selecciona un responsable" in fuente


def test_layout_integra_selector_responsable_en_sidebar_y_drawer() -> None:
    fuente = ARCHIVO_LAYOUT.read_text(encoding="utf-8")
    assert "perfil_responsable" in fuente
    assert "selector_responsable" not in fuente
    assert "responsable-sidebar" in fuente
    assert "responsable-drawer" in fuente
    # D6: el aviso global fijo se retira; el error se muestra en el popover.
    assert "layout-aviso-responsable" not in fuente
    assert "perfil_responsable" in fuente
    assert '"padding": "0 0 var(--tema-espaciado-32, 32px)"' in fuente
    arbol = _ast_archivo(ARCHIVO_LAYOUT)

    def llamadas(fnombre: str) -> list[str]:
        for nodo in arbol.body:
            if isinstance(nodo, ast.FunctionDef) and nodo.name == fnombre:
                return [
                    sub.func.id
                    if isinstance(sub, ast.Call) and isinstance(sub.func, ast.Name)
                    else ""
                    for sub in ast.walk(nodo)
                    if isinstance(sub, ast.Call)
                ]
        raise AssertionError(f"No se encontró {fnombre}")

    assert "perfil_responsable" in llamadas("barra_lateral")
    assert "perfil_responsable" in llamadas("drawer_movil")


def test_pagina_consulta_pasa_responsable_al_layout() -> None:
    fuente = ARCHIVO_PAGINA.read_text(encoding="utf-8")
    for nombre in (
        "EstadoConsulta.responsables",
        "EstadoConsulta.responsable_activo",
        "EstadoConsulta.responsable_entrada",
        "EstadoConsulta.responsable_error",
        "EstadoConsulta.popover_responsable_abierto",
        "EstadoConsulta.popover_responsable_instancia",
        "EstadoConsulta.elegir_responsable",
        "EstadoConsulta.abrir_popover_responsable",
        "EstadoConsulta.cerrar_popover_responsable",
        "EstadoConsulta.cambiar_responsable_entrada",
        "EstadoConsulta.agregar_responsable",
    ):
        assert nombre in fuente


def test_selector_responsable_es_accesible_tokenizado_y_usable_en_movil() -> None:
    assert ARCHIVO_PERFIL.is_file()
    fuente = ARCHIVO_PERFIL.read_text(encoding="utf-8")
    for fragmento in (
        "var(--tema-",
        'role="alert"',
        "Responsable activo",
        "Agregar",
        "Sin responsable",
        "aria-label",
        "aria-expanded",
        "aria-selected",
        "focus-visible",
        "perfil-responsable-popover",
        "side=\"top\"",
        "align=\"start\"",
        "rx.popover.root",
        "text-overflow: ellipsis",
        "overflow-y: auto",
        "z-index: 60",
        "min(260px, calc(100vw - 1.5rem))",
    ):
        assert fragmento in fuente, f"Falta {fragmento!r} en perfil_responsable.py"
    assert "selector-responsable-estado" not in fuente
    assert "TEXTO_SIN_SELECCION" not in fuente
    assert "selector_responsable" not in fuente
    # El componente de aplicación no importa estado, modelos ni datos del inventario.
    arbol = _ast_archivo(ARCHIVO_PERFIL)
    prohibidos = (
        "inventario_ibe.estado",
        "inventario_ibe.models",
        "inventario_ibe.db",
        "inventario_ibe.consulta",
        "inventario_ibe.gestion",
        "inventario_ibe.paginas",
    )
    for nodo in ast.walk(arbol):
        if isinstance(nodo, ast.ImportFrom) and nodo.module:
            assert not nodo.module.startswith(prohibidos), (
                f"perfil_responsable.py no debe importar {nodo.module}"
            )
        elif isinstance(nodo, ast.Import):
            for alias in nodo.names:
                assert not alias.name.startswith(prohibidos), (
                    f"perfil_responsable.py no debe importar {alias.name}"
                )


def _ejecutar_script_gestion(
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
    entorno["PYTEST_CURRENT_TEST"] = f"tests/test_estado_gestion.py::{nombre_test}"
    resultado = subprocess.run(
        [sys.executable, "-c", script],
        cwd=RAIZ,
        env=entorno,
        capture_output=True,
        text=True,
        check=False,
    )
    assert resultado.returncode == 0, (
        f"Fallo en el script de gestión:\n"
        f"stdout: {resultado.stdout}\nstderr: {resultado.stderr}"
    )
    return resultado.stdout


def test_estado_historial_pagina_ordena_y_conserva_estado_vacio(tmp_path: Path) -> None:
    salida = _ejecutar_script_gestion(
        _SCRIPT_HISTORIAL,
        tmp_path / "historial.db",
        "test_estado_historial_pagina_ordena_y_conserva_estado_vacio",
    )
    assert "gestion-historial-ok" in salida

    salida_vacia = _ejecutar_script_gestion(
        _SCRIPT_HISTORIAL_VACIO,
        tmp_path / "historial_vacio.db",
        "test_estado_historial_pagina_ordena_y_conserva_estado_vacio",
    )
    assert "gestion-historial-vacio-ok" in salida_vacia


def test_estado_define_campos_eventos_y_lectura_de_historial() -> None:
    arbol = _ast_archivo(ARCHIVO_ESTADO)
    clase = _clase(arbol, "EstadoConsulta")
    campos = _nombres_asignados(clase)
    assert {
        "historial_datos",
        "historial_cargado",
        "historial_error",
        "h_pagina",
    } <= campos
    metodos = _metodos(clase)
    assert {
        "cargar_historial",
        "h_anterior",
        "h_siguiente",
        "h_ir_pagina",
        "resultado_historial",
        "historial_filas_vista",
        "total_historial",
    } <= metodos
    fuente = ARCHIVO_ESTADO.read_text(encoding="utf-8")
    assert "SECCION_HISTORIAL" in fuente
    assert "HistorialCambio" in fuente
    assert ".commit(" not in fuente


def test_layout_y_pagina_navegan_a_la_tercera_seccion_historial() -> None:
    fuente_layout = ARCHIVO_LAYOUT.read_text(encoding="utf-8")
    assert "Historial de Cambios" in fuente_layout
    assert "conteo_historial" in fuente_layout
    arbol = _ast_archivo(ARCHIVO_LAYOUT)

    def _nodos_llamada(fnombre: str, nombre_llamada: str) -> int:
        for nodo in arbol.body:
            if isinstance(nodo, ast.FunctionDef) and nodo.name == fnombre:
                return sum(
                    1
                    for sub in ast.walk(nodo)
                    if isinstance(sub, ast.Call)
                    and isinstance(sub.func, ast.Name)
                    and sub.func.id == nombre_llamada
                )
        raise AssertionError(f"No se encontró {fnombre}")

    assert _nodos_llamada("navegacion_secciones", "_boton_seccion") >= 3
    assert _nodos_llamada("barra_lateral", "navegacion_secciones") == 1
    assert _nodos_llamada("drawer_movil", "navegacion_secciones") == 1

    fuente_pagina = ARCHIVO_PAGINA.read_text(encoding="utf-8")
    assert "conteo_historial" in fuente_pagina
    assert "EstadoConsulta.total_historial" in fuente_pagina
    assert "contenido_historial" in fuente_pagina
    assert (RAIZ / "inventario_ibe" / "paginas" / "historial.py").is_file()


def test_componente_historial_es_aislado_tokenizado_y_solo_lectura() -> None:
    archivo = RAIZ / "inventario_ibe" / "components" / "historial.py"
    assert archivo.is_file()
    fuente = archivo.read_text(encoding="utf-8")
    for fragmento in (
        "var(--tema-",
        'role="status"',
        'role="alert"',
        "aria-live",
        "aria-label",
        "focus-visible",
        "2.75rem",
        "var(--tema-altura-control-escritorio, 36px)",
        "Anterior",
        "Siguiente",
        "No hay movimientos",
        "—",
    ):
        assert fragmento in fuente, f"Falta {fragmento!r} en historial.py"
    for prohibido in ("Editar", "Eliminar", "borrar", "delete", "Sin dato", "border-left"):
        assert prohibido not in fuente
    arbol = _ast_archivo(archivo)
    modulo_permitido = "inventario_ibe.components.data_table_shell"
    for nodo in ast.walk(arbol):
        if isinstance(nodo, ast.ImportFrom) and nodo.module:
            assert nodo.module == modulo_permitido or not nodo.module.startswith(
                "inventario_ibe"
            ), f"historial.py no debe importar {nodo.module}"
        elif isinstance(nodo, ast.Import):
            for alias in nodo.names:
                assert alias.name == modulo_permitido or not alias.name.startswith(
                    "inventario_ibe"
                ), f"historial.py no debe importar {alias.name}"


def test_estado_formularios_flujo_completo_en_bd_temporal(tmp_path: Path) -> None:
    salida = _ejecutar_script_gestion(
        _SCRIPT_FORMULARIOS,
        tmp_path / "formularios.db",
        "test_estado_formularios_flujo_completo_en_bd_temporal",
    )
    assert "gestion-formularios-ok" in salida


def test_estado_define_campos_eventos_y_catalogos_de_formulario() -> None:
    arbol = _ast_archivo(ARCHIVO_ESTADO)
    clase = _clase(arbol, "EstadoConsulta")
    campos = _nombres_asignados(clase)
    assert {
        "formulario_abierto",
        "formulario_modo",
        "formulario_origen",
        "formulario_id",
        "formulario_campos",
        "formulario_errores",
        "formulario_catalogo_entradas",
        "formulario_catalogo_errores",
        "formulario_catalogo_opciones_extra",
    } <= campos
    metodos = _metodos(clase)
    assert {
        "abrir_formulario_nuevo",
        "abrir_formulario_editar",
        "cambiar_campo_formulario",
        "guardar_formulario",
        "cerrar_formulario",
        "cambiar_entrada_catalogo",
        "agregar_valor_catalogo",
        "catalogo_zonas",
        "catalogo_categorias_reactivo",
        "catalogo_recipientes",
        "catalogo_ubicaciones",
        "catalogo_categorias_biblioteca",
        "catalogo_nfpa_especifico",
    } <= metodos
    fuente = ARCHIVO_ESTADO.read_text(encoding="utf-8")
    for nombre in (
        "validar_reactivo",
        "validar_biblioteca",
        "crear_reactivo",
        "editar_reactivo",
        "crear_biblioteca",
        "editar_biblioteca",
    ):
        assert nombre in fuente


def test_estado_ficha_unificada_modos_secciones_y_titulo_accesible() -> None:
    arbol = _ast_archivo(ARCHIVO_ESTADO)
    clase = _clase(arbol, "EstadoConsulta")
    campos = _nombres_asignados(clase)
    assert {
        "ficha_abierta",
        "ficha_origen",
        "ficha_id",
        "ficha_modo",
    } <= campos
    metodos = _metodos(clase)
    assert {
        "abrir_ficha",
        "cerrar_ficha",
        "ficha_secciones",
        "ficha_titulo_accesible",
        "abrir_formulario_editar_ficha",
        "abrir_descuento_ficha",
        "cancelar_accion",
    } <= metodos
    fuente = ARCHIVO_ESTADO.read_text(encoding="utf-8")
    for nombre in (
        "secciones_detalle_reactivo",
        "secciones_detalle_biblioteca",
        "tiene_datos_nfpa",
        "resumen_rango",
    ):
        assert nombre in fuente


def test_componente_formulario_y_ficha_tienen_campos_acciones_y_tokens() -> None:
    formulario = RAIZ / "inventario_ibe" / "components" / "formulario.py"
    assert formulario.is_file()
    fuente_form = formulario.read_text(encoding="utf-8")
    for fragmento in (
        "extensible_select",
        "+ Agregar nuevo…",
        "Guardar",
        "Cancelar",
        "Stock mínimo",
        "Estado físico",
        "Peligro específico",
        "Número de envases",
        "Cantidad",
        "Concentración",
        "Observaciones",
        "role=\"alert\"",
        "var(--tema-",
        "2.75rem",
        "var(--tema-altura-control-escritorio, 36px)",
        "focus-visible",
        "formulario_reactivo",
        "formulario_biblioteca",
    ):
        assert fragmento in fuente_form, f"Falta {fragmento!r} en formulario.py"
    # Biblioteca no ofrece campos de reactivo.
    bloque_biblioteca = fuente_form.split("def formulario_biblioteca", 1)[1]
    for prohibido in (
        "cantidad",
        "concentracion_valor",
        "nro_envases",
        "nfpa_salud",
        "stock_minimo",
        "estado_fisico",
    ):
        assert prohibido not in bloque_biblioteca

    ficha = (RAIZ / "inventario_ibe" / "components" / "ficha_detalle.py").read_text(
        encoding="utf-8"
    )
    assert "on_editar" in ficha
    assert '"Editar"' in ficha or "'Editar'" in ficha


def test_paginas_integran_nuevo_formularios_y_ficha_editar() -> None:
    for nombre, origen in (
        ("reactivos.py", "reactivos"),
        ("biblioteca.py", "biblioteca"),
    ):
        fuente = (RAIZ / "inventario_ibe" / "paginas" / nombre).read_text(
            encoding="utf-8"
        )
        assert '"Nuevo"' in fuente
        assert '"+ Nuevo"' not in fuente and "'+ Nuevo'" not in fuente
        assert f'abrir_formulario_nuevo("{origen}")' in fuente
        assert "cuerpo_formulario" in fuente
        assert "dialogo_formulario" in fuente
        assert "on_editar" in fuente
        assert "Stock mínimo" not in fuente or nombre == "reactivos.py"

    formato = (RAIZ / "inventario_ibe" / "consulta" / "formato.py").read_text(
        encoding="utf-8"
    )
    assert '"Stock mínimo"' in formato
    from inventario_ibe.consulta.formato import bloques_detalle_reactivo

    bloques = dict(bloques_detalle_reactivo({"nombre": "X", "stock_minimo": 0.5}))
    assert bloques["Stock mínimo"] == "0.5"
    ausentes = dict(bloques_detalle_reactivo({"nombre": "X"}))
    assert ausentes["Stock mínimo"] == "Sin dato"


def test_estado_eliminacion_flujo_completo_en_bd_temporal(tmp_path: Path) -> None:
    salida = _ejecutar_script_gestion(
        _SCRIPT_ELIMINACION,
        tmp_path / "eliminacion.db",
        "test_estado_eliminacion_flujo_completo_en_bd_temporal",
    )
    assert "gestion-eliminacion-ok" in salida


def test_estado_define_campos_y_eventos_de_eliminacion() -> None:
    arbol = _ast_archivo(ARCHIVO_ESTADO)
    clase = _clase(arbol, "EstadoConsulta")
    campos = _nombres_asignados(clase)
    assert {
        "eliminacion_abierto",
        "eliminacion_id",
        "eliminacion_nombre",
        "eliminacion_origen",
        "eliminacion_error",
    } <= campos
    metodos = _metodos(clase)
    assert {
        "pedir_eliminacion",
        "pedir_eliminacion_ficha",
        "confirmar_eliminacion",
        "cancelar_eliminacion",
        "eliminacion_mensaje",
    } <= metodos
    fuente = ARCHIVO_ESTADO.read_text(encoding="utf-8")
    assert "eliminar_reactivo" in fuente
    assert "eliminar_biblioteca" in fuente


def test_dialogo_confirmacion_y_ficha_tienen_accion_eliminar() -> None:
    dialogo = RAIZ / "inventario_ibe" / "components" / "dialogo_confirmacion.py"
    assert dialogo.is_file()
    fuente = dialogo.read_text(encoding="utf-8")
    for fragmento in (
        "rx.alert_dialog",
        "Eliminar",
        "Cancelar",
        "var(--tema-",
        "focus-visible",
        "2.75rem",
        "var(--tema-altura-control-escritorio, 36px)",
        'role="alert"',
        "on_open_change",
    ):
        assert fragmento in fuente, f"Falta {fragmento!r} en dialogo_confirmacion.py"
    arbol = _ast_archivo(dialogo)
    for nodo in ast.walk(arbol):
        if isinstance(nodo, ast.ImportFrom) and nodo.module:
            assert not nodo.module.startswith("inventario_ibe"), (
                f"dialogo_confirmacion.py no debe importar {nodo.module}"
            )
        elif isinstance(nodo, ast.Import):
            for alias in nodo.names:
                assert not alias.name.startswith("inventario_ibe"), (
                    f"dialogo_confirmacion.py no debe importar {alias.name}"
                )

    ficha = (RAIZ / "inventario_ibe" / "components" / "ficha_detalle.py").read_text(
        encoding="utf-8"
    )
    assert "on_eliminar" in ficha
    assert '"Eliminar"' in ficha or "'Eliminar'" in ficha

    for nombre in ("reactivos.py", "biblioteca.py"):
        pagina = (RAIZ / "inventario_ibe" / "paginas" / nombre).read_text(
            encoding="utf-8"
        )
        assert "on_eliminar" in pagina
        assert "pedir_eliminacion" in pagina
        # La ficha se oculta mientras está abierto el diálogo modal de confirmación
        # para que el foco y Escape pertenezcan al diálogo de alerta (RF-16).
        assert "EstadoConsulta.eliminacion_abierto" in pagina
        assert "EstadoConsulta.ficha_abierta" in pagina
    consulta = ARCHIVO_PAGINA.read_text(encoding="utf-8")
    assert "dialogo_confirmacion" in consulta
    assert "eliminacion_abierto" in consulta


def test_estado_descuento_flujo_completo_en_bd_temporal(tmp_path: Path) -> None:
    salida = _ejecutar_script_gestion(
        _SCRIPT_DESCUENTO,
        tmp_path / "descuento.db",
        "test_estado_descuento_flujo_completo_en_bd_temporal",
    )
    assert "gestion-descuento-ok" in salida


def test_estado_define_campos_y_eventos_de_descuento() -> None:
    arbol = _ast_archivo(ARCHIVO_ESTADO)
    clase = _clase(arbol, "EstadoConsulta")
    campos = _nombres_asignados(clase)
    assert {
        "descuento_abierto",
        "descuento_id",
        "descuento_cantidad",
        "descuento_error",
    } <= campos
    metodos = _metodos(clase)
    assert {
        "abrir_descuento",
        "aplicar_descuento_ui",
        "cancelar_descuento",
        "cambiar_cantidad_descuento",
        "descuento_disponible_texto",
    } <= metodos
    fuente = ARCHIVO_ESTADO.read_text(encoding="utf-8")
    assert "descontar_reactivo" in fuente


def test_componente_descuento_y_fichas_solo_reactivo_tienen_boton() -> None:
    componente = RAIZ / "inventario_ibe" / "components" / "descuento.py"
    assert componente.is_file()
    fuente = componente.read_text(encoding="utf-8")
    for fragmento in (
        "Cantidad a descontar",
        "Unidad",
        "Disponible",
        "Aplicar",
        "Cancelar",
        "role=\"alert\"",
        "var(--tema-",
        "2.75rem",
        "var(--tema-altura-control-escritorio, 36px)",
        "focus-visible",
    ):
        assert fragmento in fuente, f"Falta {fragmento!r} en descuento.py"

    ficha = (RAIZ / "inventario_ibe" / "components" / "ficha_detalle.py").read_text(
        encoding="utf-8"
    )
    assert "on_descontar" in ficha
    assert '"Descontar consumo"' in ficha or "'Descontar consumo'" in ficha

    reactivos = (
        RAIZ / "inventario_ibe" / "paginas" / "reactivos.py"
    ).read_text(encoding="utf-8")
    assert "on_descontar" in reactivos
    assert "descuento" in reactivos

    biblioteca = (
        RAIZ / "inventario_ibe" / "paginas" / "biblioteca.py"
    ).read_text(encoding="utf-8")
    assert "on_descontar" not in biblioteca
    assert "Descontar consumo" not in biblioteca


def test_estado_alertas_filtro_y_ficha_en_bd_temporal(tmp_path: Path) -> None:
    salida = _ejecutar_script_gestion(
        _SCRIPT_ALERTAS,
        tmp_path / "alertas.db",
        "test_estado_alertas_filtro_y_ficha_en_bd_temporal",
    )
    assert "gestion-alertas-ok" in salida


def test_estado_define_campo_evento_y_ficha_de_alerta() -> None:
    arbol = _ast_archivo(ARCHIVO_ESTADO)
    clase = _clase(arbol, "EstadoConsulta")
    campos = _nombres_asignados(clase)
    assert "r_solo_stock_bajo" in campos
    metodos = _metodos(clase)
    assert {
        "establecer_solo_stock_bajo_reactivos",
        "alternar_solo_stock_bajo_reactivos",
        "ficha_alerta",
    } <= metodos
    fuente = ARCHIVO_ESTADO.read_text(encoding="utf-8")
    assert "estado_alerta" in fuente
    assert "solo_stock_bajo" in fuente




_SCRIPT_IMPORTACION = r"""
import io
import os
from pathlib import Path

import reflex as rx
from sqlalchemy import func, select

from inventario_ibe import db
from inventario_ibe.estado import EstadoConsulta
from inventario_ibe.gestion import exportacion, importacion
from inventario_ibe.models import (
    HistorialCambio,
    MaterialBibliografico,
    Reactivo,
)

ruta = Path(os.environ["INVENTARIO_BD_PRUEBA"])
temporales = Path(os.environ["INVENTARIO_TEMPORALES_PRUEBA"])
lote_valido = Path(os.environ["INVENTARIO_LOTE_VALIDO"])
lote_invalido = Path(os.environ["INVENTARIO_LOTE_INVALIDO"])
exportacion.DIRECTORIO_TEMPORALES = temporales
db.RUTA_BD_POR_DEFECTO = ruta
db.init_db(ruta)

with db.fabrica_sesiones()() as sesion:
    sesion.add(
        Reactivo(
            zona="Nevera",
            nombre="Agua",
            cantidad=10.0,
            unidad="ml",
        )
    )
    sesion.add(
        MaterialBibliografico(
            titulo="Libro existente",
            autor="Autor",
            categoria="Química",
            codigo="Q-1",
            estado_prestamo="disponible",
        )
    )
    sesion.commit()

lote_original = lote_valido.read_bytes()


def _contar(modelo):
    with db.fabrica_sesiones()() as sesion:
        return sesion.scalar(select(func.count()).select_from(modelo)) or 0


def _subir(archivo: Path):
    datos = archivo.read_bytes()
    return rx.UploadFile(
        file=io.BytesIO(datos),
        path=Path(archivo.name),
        size=len(datos),
    )


class _ArchivoDemasiadoGrande:
    filename = "demasiado_grande.xlsx"
    size = importacion.LIMITE_TAMANO_BYTES + 1

    class _FicheroProhibido:
        def seek(self, *args, **kwargs):
            raise AssertionError("no debe leerse un archivo por encima del límite")

        def read(self, *args, **kwargs):
            raise AssertionError("no debe leerse un archivo por encima del límite")

    file = _FicheroProhibido()


s = EstadoConsulta()
s.cargar_inventario()
assert len(s.reactivos_datos) == 1
assert len(s.biblioteca_datos) == 1

# Sin responsable activo: no se abre ni procesa la importación (RF-4, RF-32).
s.abrir_importacion()
assert s.importacion_abierto is False
assert "responsable" in (s.responsable_error or "").lower()
s.procesar_importacion([_subir(lote_valido)])
assert s.importacion_abierto is False
assert "responsable" in (s.responsable_error or "").lower()
assert _contar(Reactivo) == 1
assert _contar(MaterialBibliografico) == 1
assert _contar(HistorialCambio) == 0
assert list(temporales.glob("*")) == []

s.responsable_entrada = "Ana"
s.agregar_responsable()
assert s.puede_escribir is True

# Tamaño por encima del límite: aborta con causa de archivo antes de leer/copiar.
s.abrir_importacion()
s.procesar_importacion([_ArchivoDemasiadoGrande()])
assert s.importacion_abierto is True
assert s.importacion_paso == "error"
assert "límite" in (s.importacion_error or "").lower() or "tamano" in (s.importacion_error or "").lower() or "tamaño" in (s.importacion_error or "").lower()
assert "archivo" in (s.importacion_error or "").lower()
assert _contar(Reactivo) == 1
assert _contar(MaterialBibliografico) == 1
assert _contar(HistorialCambio) == 0
assert list(temporales.glob("*")) == []
s.abrir_importacion()
assert s.importacion_abierto is True
assert s.importacion_paso == "inactivo"
assert s.importacion_error is None
assert s.importacion_resumen == {}

# Archivo inválido: causa concreta en español, sin escribir ni dejar temporales.
s.procesar_importacion([_subir(lote_invalido)])
assert s.importacion_abierto is True
assert s.importacion_paso == "error"
assert s.importacion_error
assert "archivo" in s.importacion_error.lower()
assert "Traceback" not in s.importacion_error
assert _contar(Reactivo) == 1
assert _contar(MaterialBibliografico) == 1
assert _contar(HistorialCambio) == 0
assert list(temporales.glob("*")) == []

# Archivo válido: resumen previo con categorías, avisos y duplicados; aún no escribe.
s.abrir_importacion()
s.procesar_importacion([_subir(lote_valido)])
assert s.importacion_abierto is True
assert s.importacion_paso == "resumen"
assert s.importacion_archivo == "lote_importacion.xlsx"
assert s.importacion_error is None
resumen = s.importacion_resumen
assert resumen["nombre_archivo"] == "lote_importacion.xlsx"
assert resumen["leidas"] == 4
assert resumen["validas"] == 3
assert resumen["avisos"] == 1
assert resumen["duplicados"] == 1
assert len(resumen["registros"]) == 3
assert s.importacion_avisos_texto
assert any("Fila" in texto for texto in s.importacion_avisos_texto)
assert any("Agua" in texto for texto in s.importacion_duplicados_texto)
assert _contar(Reactivo) == 1
assert _contar(MaterialBibliografico) == 1
assert _contar(HistorialCambio) == 0
assert list(temporales.glob("*")) == []
assert lote_valido.read_bytes() == lote_original

# Confirmar: conserva duplicados, añade todo, bitacora una vez y conserva filtros.
s.r_busqueda = "Agua"
s.b_categoria = "Química"
s.confirmar_importacion()
assert s.importacion_abierto is False
assert s.importacion_paso == "inactivo"
assert s.importacion_resumen == {}
assert s.importacion_archivo == ""
assert s.importacion_error is None
assert s.r_busqueda == "Agua"
assert s.b_categoria == "Química"
assert len(s.reactivos_datos) == 3
assert len(s.biblioteca_datos) == 2
assert sum(1 for fila in s.reactivos_datos if fila["nombre"] == "Agua") == 2
assert any(fila["nombre"] == "Nuevo reactivo" for fila in s.reactivos_datos)
assert s.resultado_reactivos["total"] == 2
assert s.resultado_biblioteca["total"] == 2
assert _contar(Reactivo) == 3
assert _contar(MaterialBibliografico) == 2
assert _contar(HistorialCambio) == 1
with db.fabrica_sesiones()() as sesion:
    entrada = sesion.scalars(select(HistorialCambio)).one()
    assert entrada.responsable == "Ana"
    assert entrada.tipo_accion == "importación"
    assert entrada.tipo_registro is None
    assert entrada.nombre_registro is None
    assert "lote_importacion.xlsx" in entrada.impacto
    assert "filas leídas: 4" in entrada.impacto
    assert "válidas: 3" in entrada.impacto
    assert "avisos: 1" in entrada.impacto
    assert "duplicadas: 1" in entrada.impacto
    assert "registradas: 3" in entrada.impacto
    libros = sesion.scalars(
        select(MaterialBibliografico).order_by(MaterialBibliografico.id)
    ).all()
    assert libros[-1].titulo == "Libro nuevo"
    assert libros[-1].estado_prestamo == "disponible"
assert s.historial_cargado is True
assert s.total_historial == 1
assert s.historial_datos[0]["tipo_accion"] == "importación"
assert list(temporales.glob("*")) == []
assert lote_valido.read_bytes() == lote_original

# Cancelar tras el resumen: no escribe nada ni genera otra entrada de bitácora.
s.abrir_importacion()
s.procesar_importacion([_subir(lote_valido)])
assert s.importacion_paso == "resumen"
assert s.importacion_resumen["validas"] == 3
s.cancelar_importacion()
assert s.importacion_abierto is False
assert s.importacion_paso == "inactivo"
assert s.importacion_resumen == {}
assert s.importacion_error is None
assert _contar(Reactivo) == 3
assert _contar(MaterialBibliografico) == 2
assert _contar(HistorialCambio) == 1
assert list(temporales.glob("*")) == []

print("gestion-importacion-ok")
"""


def test_estado_importacion_flujo_completo_en_bd_temporal(
    tmp_path: Path, crear_libro
) -> None:
    lote_valido = crear_libro(
        {
            "Reactivos": [
                ["Nombre", "Zona", "Ubicación", "Cantidad", "Unidad", "Estado de alerta"],
                ["Agua", "Nevera", None, 5, "ml", "Agotado"],
                ["Nuevo reactivo", "Nevera", None, 2, "ml", None],
                [None, "Nevera", None, 1, "ml", None],
            ],
            "Biblioteca": [
                ["Título", "Autor", "Categoría", "Código", "Estado de préstamo"],
                ["Libro nuevo", "Autor nuevo", "Química", "L-1", "prestado"],
            ],
        },
        nombre="lote_importacion.xlsx",
    )
    lote_invalido = tmp_path / "lote_invalido.xlsx"
    lote_invalido.write_bytes(b"esto no es un libro de Excel")
    salida = _ejecutar_script_gestion(
        _SCRIPT_IMPORTACION,
        tmp_path / "importacion.db",
        "test_estado_importacion_flujo_completo_en_bd_temporal",
        entorno_extra={
            "INVENTARIO_TEMPORALES_PRUEBA": str(tmp_path / ".temporales"),
            "INVENTARIO_LOTE_VALIDO": str(lote_valido),
            "INVENTARIO_LOTE_INVALIDO": str(lote_invalido),
        },
    )
    assert "gestion-importacion-ok" in salida
    assert list((tmp_path / ".temporales").glob("*")) == []


def test_estado_y_paginas_integran_importacion() -> None:
    arbol = _ast_archivo(ARCHIVO_ESTADO)
    clase = _clase(arbol, "EstadoConsulta")
    campos = _nombres_asignados(clase)
    assert {
        "importacion_abierto",
        "importacion_paso",
        "importacion_archivo",
        "importacion_resumen",
        "importacion_error",
    } <= campos
    metodos = _metodos(clase)
    assert {
        "abrir_importacion",
        "seleccionar_archivo",
        "procesar_importacion",
        "confirmar_importacion",
        "cancelar_importacion",
        "importacion_avisos_texto",
        "importacion_duplicados_texto",
    } <= metodos
    fuente_estado = ARCHIVO_ESTADO.read_text(encoding="utf-8")
    for fragmento in (
        "importacion.leer_lote",
        "importacion.LIMITE_TAMANO_BYTES",
        "escritura.confirmar_importacion",
        "escritura.cancelar_importacion",
        "rx.clear_selected_files",
        "abrir_importacion",
    ):
        assert fragmento in fuente_estado

    componente = RAIZ / "inventario_ibe" / "components" / "importar.py"
    assert componente.is_file()
    fuente_componente = componente.read_text(encoding="utf-8")
    for fragmento in (
        "rx.dialog",
        "rx.upload",
        "rx.upload_files",
        "rx.selected_files",
        "Importar .xlsx",
        "Validar archivo",
        "Confirmar importación",
        "Cancelar",
        "Filas leídas",
        "Filas válidas",
        "Avisos",
        "Duplicados",
        "sin modificar ni eliminar",
        'role="alert"',
        "var(--tema-",
        "2.75rem",
        "var(--tema-altura-control-escritorio, 36px)",
        "focus-visible",
        "importacion_avisos_texto",
        "importacion_duplicados_texto",
    ):
        assert fragmento in fuente_componente, f"Falta {fragmento!r} en importar.py"

    for nombre in ("reactivos.py", "biblioteca.py"):
        pagina = (
            RAIZ / "inventario_ibe" / "paginas" / nombre
        ).read_text(encoding="utf-8")
        assert "Importar .xlsx" in pagina
        assert "abrir_importacion" in pagina
        assert "importar()" not in pagina

    historial = (
        RAIZ / "inventario_ibe" / "paginas" / "historial.py"
    ).read_text(encoding="utf-8")
    assert "Importar .xlsx" not in historial
    assert "abrir_importacion" not in historial

    consulta = ARCHIVO_PAGINA.read_text(encoding="utf-8")
    assert "components.importar" in consulta
    assert "importar()" in consulta

    init_componentes = (
        RAIZ / "inventario_ibe" / "components" / "__init__.py"
    ).read_text(encoding="utf-8")
    assert "ESTILOS_IMPORTAR" in init_componentes
    assert "importar" in init_componentes


_SCRIPT_ARRANQUE_MIGRACION = r'''
import os
import re
import sqlite3
from pathlib import Path

from sqlalchemy import event

from inventario_ibe import db
from inventario_ibe.estado import EstadoConsulta

ruta = Path(os.environ["INVENTARIO_BD_PRUEBA"])
sql_legado = """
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
with sqlite3.connect(ruta) as conexion:
    conexion.executescript(sql_legado)

db.RUTA_BD_POR_DEFECTO = ruta
s = EstadoConsulta()
s.cargar_inventario()
assert len(s.reactivos_datos) == 3
assert len(s.biblioteca_datos) == 2
assert s.reactivos_error is None
assert s.biblioteca_error is None

with sqlite3.connect(f"file:{ruta}?mode=ro", uri=True) as conexion:
    tablas = {
        fila[0]
        for fila in conexion.execute(
            "SELECT name FROM sqlite_master WHERE type='table'"
        )
    }
    assert {"reactivo", "material_bibliografico", "historial_cambio", "responsable"} <= tablas
    columnas = [fila[1] for fila in conexion.execute("PRAGMA table_info(reactivo)")]
    assert "stock_minimo" in columnas
    assert conexion.execute("SELECT COUNT(*) FROM reactivo").fetchone()[0] == 3
    assert conexion.execute("SELECT COUNT(*) FROM material_bibliografico").fetchone()[0] == 2
    assert conexion.execute(
        "SELECT COUNT(*) FROM reactivo WHERE stock_minimo IS NOT NULL"
    ).fetchone()[0] == 0
    assert conexion.execute("SELECT COUNT(*) FROM historial_cambio").fetchone()[0] == 0
    assert conexion.execute("SELECT COUNT(*) FROM responsable").fetchone()[0] == 0

# Segunda carga: ya migrada, no debe ejecutar DDL ni DML.
motor = db.engine(ruta)
sentencias = []
def _capturar(_conexion, _cursor, sentencia, _parametros, _contexto, _muchos):
    sentencias.append(sentencia)
event.listen(motor, "before_cursor_execute", _capturar)
try:
    s.cargar_inventario()
finally:
    event.remove(motor, "before_cursor_execute", _capturar)
escrituras = [
    sql for sql in sentencias
    if re.match(r"\s*(CREATE|ALTER|INSERT|UPDATE|DELETE|REPLACE)\b", sql, re.IGNORECASE)
]
assert escrituras == [], escrituras
assert len(s.reactivos_datos) == 3
print("arranque-migracion-ok")
'''


def test_cargar_inventario_migra_bd_heredada_y_es_idempotente(tmp_path: Path) -> None:
    salida = _ejecutar_script_gestion(
        _SCRIPT_ARRANQUE_MIGRACION,
        tmp_path / "heredada_arranque.db",
        "test_cargar_inventario_migra_bd_heredada_y_es_idempotente",
    )
    assert "arranque-migracion-ok" in salida


def test_estado_exportacion_vistas_filtradas_y_limpieza(tmp_path: Path) -> None:
    ruta = tmp_path / "exportacion.db"
    temporales = tmp_path / ".temporales"
    entorno = os.environ.copy()
    entorno["INVENTARIO_BD_PRUEBA"] = str(ruta)
    entorno["INVENTARIO_TEMPORALES_PRUEBA"] = str(temporales)
    entorno["PYTHONPATH"] = os.pathsep.join(
        [str(RAIZ), entorno.get("PYTHONPATH", "")]
    )
    entorno["PYTEST_CURRENT_TEST"] = (
        "tests/test_estado_gestion.py::"
        "test_estado_exportacion_vistas_filtradas_y_limpieza"
    )
    resultado = subprocess.run(
        [sys.executable, "-c", _SCRIPT_EXPORTACION],
        cwd=RAIZ,
        env=entorno,
        capture_output=True,
        text=True,
        check=False,
    )
    assert resultado.returncode == 0, (
        f"Fallo en exportación:\n"
        f"stdout: {resultado.stdout}\nstderr: {resultado.stderr}"
    )
    assert "gestion-exportacion-ok" in resultado.stdout
    assert list(temporales.glob("*")) == []


def test_url_exportacion_apunta_al_backend_en_dev_y_prod() -> None:
    from types import SimpleNamespace

    from inventario_ibe.estado import _url_exportacion

    nombre = "inventario-reactivos-20261231-170200.xlsx"
    dev = _url_exportacion(
        nombre,
        SimpleNamespace(
            host="localhost:8040", origin="http://localhost:3040"
        ),
    )
    assert dev == f"http://localhost:8040/exportaciones/{nombre}"
    prod = _url_exportacion(
        nombre,
        SimpleNamespace(host="192.168.1.20:3000", origin="https://192.168.1.20:3000"),
    )
    assert prod == f"https://192.168.1.20:3000/exportaciones/{nombre}"
    assert (
        _url_exportacion(nombre, SimpleNamespace(host="", origin=""))
        == f"/exportaciones/{nombre}"
    )


def test_estado_y_paginas_integran_exportacion_y_descarga() -> None:
    arbol = _ast_archivo(ARCHIVO_ESTADO)
    clase = _clase(arbol, "EstadoConsulta")
    campos = _nombres_asignados(clase)
    assert "exportacion_error" in campos
    metodos = _metodos(clase)
    assert {
        "exportar_reactivos",
        "exportar_biblioteca",
        "exportar_historial",
    } <= metodos
    fuente_estado = ARCHIVO_ESTADO.read_text(encoding="utf-8")
    for fragmento in (
        "rx.call_script",
        "router.headers",
        "_url_exportacion",
        "limpiar_temporales",
        "exportar_vista",
        "COLUMNAS_REACTIVOS",
        "COLUMNAS_BIBLIOTECA",
        "COLUMNAS_HISTORIAL",
    ):
        assert fragmento in fuente_estado

    reactivos = (
        RAIZ / "inventario_ibe" / "paginas" / "reactivos.py"
    ).read_text(encoding="utf-8")
    assert "Exportar .xlsx" in reactivos
    assert "exportar_reactivos" in reactivos
    biblioteca = (
        RAIZ / "inventario_ibe" / "paginas" / "biblioteca.py"
    ).read_text(encoding="utf-8")
    assert "Exportar .xlsx" in biblioteca
    assert "exportar_biblioteca" in biblioteca
    historial = (
        RAIZ / "inventario_ibe" / "paginas" / "historial.py"
    ).read_text(encoding="utf-8")
    assert "Exportar .xlsx" in historial
    assert "exportar_historial" in historial
    assert "+ Nuevo" not in historial
    app = (RAIZ / "inventario_ibe" / "inventario_ibe.py").read_text(
        encoding="utf-8"
    )
    assert "api_transformer" in app
    assert "/exportaciones/" in app


_SCRIPT_GUARDIA_RESPONSABLE = r"""
import os
from pathlib import Path

from sqlalchemy import select

from inventario_ibe import db
from inventario_ibe.estado import EstadoConsulta
from inventario_ibe.models import HistorialCambio, Reactivo, Responsable

ruta = Path(os.environ["INVENTARIO_BD_PRUEBA"])
db.RUTA_BD_POR_DEFECTO = ruta
db.init_db(ruta)

s = EstadoConsulta()
s.cargar_inventario()

# Responsable activo no persistido en la tabla: la guardia lo limpia y avisa.
s.responsable_activo = "Fantasma"
s.responsable_recordado = "Fantasma"
assert s.exigir_responsable_activo() is None
assert s.responsable_activo is None
assert s.responsable_recordado == ""
assert "responsable" in (s.responsable_error or "").lower()
assert s.puede_escribir is False

# Alta en tabla: la guardia devuelve la grafía vigente de la tabla.
with db.fabrica_sesiones()() as sesion:
    sesion.add(Responsable(nombre="Ana Pérez"))
    sesion.commit()
s.cargar_responsables()
s.responsable_activo = "  ana   pérez "
s.responsable_recordado = "  ana   pérez "
assert s.exigir_responsable_activo() == "Ana Pérez"
assert s.responsable_activo == "Ana Pérez"
assert s.responsable_recordado == "Ana Pérez"
assert s.responsable_error is None
assert s.aviso_responsable_modal is None

# Activo caducado: abrir un formulario queda bloqueado sin escribir.
s.responsable_activo = "Otra Persona"
s.abrir_formulario_nuevo("reactivos")
assert s.formulario_abierto is False
assert s.responsable_activo is None
assert s.responsable_recordado == ""
with db.fabrica_sesiones()() as sesion:
    assert sesion.scalars(select(Reactivo)).all() == []
    assert sesion.scalars(select(HistorialCambio)).all() == []
print("gestion-guardia-ok")
"""


def test_estado_guardia_comprueba_vigencia_del_responsable_en_tabla(
    tmp_path: Path,
) -> None:
    salida = _ejecutar_script_gestion(
        _SCRIPT_GUARDIA_RESPONSABLE,
        tmp_path / "guardia_responsable.db",
        "test_estado_guardia_comprueba_vigencia_del_responsable_en_tabla",
    )
    assert "gestion-guardia-ok" in salida


def test_layout_una_sola_instancia_de_popover_por_viewport() -> None:
    fuente = ARCHIVO_LAYOUT.read_text(encoding="utf-8")
    for fragmento in (
        "def _abierto_para_instancia(",
        '"sidebar"',
        '"drawer"',
        "responsable_instancia",
    ):
        assert fragmento in fuente, f"Falta {fragmento!r} en layout.py"
    assert "rx.window_event_listener" in ARCHIVO_PAGINA.read_text(encoding="utf-8")
    assert "inicializar_ancho_ventana" in ARCHIVO_PAGINA.read_text(encoding="utf-8")
    assert "actualizar_ancho_ventana" in ARCHIVO_PAGINA.read_text(encoding="utf-8")
    drawer = fuente.split("def drawer_movil(", 1)[1].split("def estructura_consulta(", 1)[0]
    assert '"margin_top": "auto"' in drawer
    assert '"height": "100%"' in drawer
    assert "dismissible=dismissible" in drawer
    assert "rx.cond(abierto_drawer, False, True)" in drawer
