"""Pruebas del estado de la limpieza del historial (RF-9 a RF-18, RNF-6, RNF-8).

La parte de estado se ejecuta en un subproceso sobre una SQLite temporal, como
`tests/test_estado_gestion.py`, porque Reflex solo permite instanciar `State`
directamente en entorno de pruebas. Las pruebas de estructura leen el código
fuente con `ast` sin importar componentes.
"""

from __future__ import annotations

import ast
import os
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
ARCHIVO_ESTADO = RAIZ / "inventario_ibe" / "estado.py"

_SCRIPT_APERTURA = r"""
import os
from datetime import datetime, timedelta
from pathlib import Path

from sqlalchemy import func, select

from inventario_ibe import db, estado
from inventario_ibe.estado import EstadoConsulta, MENSAJE_SELECCIONAR_RESPONSABLE
from inventario_ibe.models import HistorialCambio, Responsable

ruta = Path(os.environ["INVENTARIO_BD_PRUEBA"])
db.RUTA_BD_POR_DEFECTO = ruta
db.init_db(ruta)

with db.fabrica_sesiones()() as sesion:
    sesion.add(Responsable(nombre="Ana Pérez"))
    sesion.commit()

base = datetime(2026, 1, 1, 12, 0, 0)


def _contar():
    with db.fabrica_sesiones()() as sesion:
        return sesion.scalar(select(func.count()).select_from(HistorialCambio)) or 0


# Historial vacío: botón deshabilitado y abrir no hace nada (RF-9).
s = EstadoConsulta()
s.cargar_inventario()
assert s.historial_cargado is True
assert s.total_historial == 0
assert s.puede_limpiar_historial is False
s.abrir_limpieza_historial()
assert s.limpieza_historial_abierta is False
assert s.limpieza_historial_conteo == 0
assert s.historial_anuncio == ""
assert _contar() == 0

# Error de lectura del historial: botón deshabilitado y no se abre diálogo (RF-9).
original_leer = estado._leer_historial
estado._leer_historial = lambda: ([], estado.MENSAJE_ERROR_HISTORIAL)
try:
    s.cargar_historial()
    assert s.hay_error_historial is True
    assert s.puede_limpiar_historial is False
    s.abrir_limpieza_historial()
    assert s.limpieza_historial_abierta is False
finally:
    estado._leer_historial = original_leer

with db.fabrica_sesiones()() as sesion:
    for indice in range(3):
        sesion.add(
            HistorialCambio(
                fecha_hora=base + timedelta(minutes=indice),
                responsable="Ana Pérez",
                tipo_accion="creación",
                tipo_registro="reactivo",
                nombre_registro=f"Reactivo {indice}",
                impacto=f"Impacto {indice}",
            )
        )
    sesion.commit()

s.cargar_historial()
assert s.historial_cargado is True
assert s.hay_error_historial is False
assert s.total_historial == 3
assert s.puede_limpiar_historial is True
assert _contar() == 3

# Abrir sin responsable activo: diálogo abierto con el aviso literal dentro y
# sin abrir el popover ni el cajón (RF-10, RF-11).
s.abrir_limpieza_historial()
assert s.limpieza_historial_abierta is True
assert s.limpieza_historial_conteo == 3
assert s.limpieza_historial_error is None
assert s.limpieza_historial_mensaje == "Se eliminarán 3 entradas del historial."
assert "3" in s.limpieza_historial_mensaje
assert "entradas" in s.limpieza_historial_mensaje.lower()
assert "historial" in s.limpieza_historial_mensaje.lower()
assert "irreversible" not in s.limpieza_historial_mensaje.lower()
assert s.aviso_responsable_modal == MENSAJE_SELECCIONAR_RESPONSABLE
assert s.popover_responsable_abierto is False
assert s.drawer_abierto is False
assert s.historial_anuncio == ""
assert _contar() == 3

# Cancelar cierra sin escribir ni borrar nada (RF-10).
s.cancelar_limpieza_historial()
assert s.limpieza_historial_abierta is False
assert s.limpieza_historial_error is None
assert s.aviso_responsable_modal is None
assert s.limpieza_historial_conteo == 0
assert _contar() == 3

# Confirmar sin responsable: no escribe y el diálogo sigue abierto con el aviso (RF-11).
s.abrir_limpieza_historial()
s.confirmar_limpieza_historial()
assert s.limpieza_historial_abierta is True
assert s.aviso_responsable_modal == MENSAJE_SELECCIONAR_RESPONSABLE
assert s.popover_responsable_abierto is False
assert _contar() == 3
with db.fabrica_sesiones()() as sesion:
    assert sesion.scalars(select(HistorialCambio)).all()

# Responsable caducado al abrir: se limpia activo y recordado y queda el aviso.
s.cancelar_limpieza_historial()
s.responsable_activo = "Fantasma"
s.responsable_recordado = "Fantasma"
s.abrir_limpieza_historial()
assert s.limpieza_historial_abierta is True
assert s.responsable_activo is None
assert s.responsable_recordado == ""
assert s.aviso_responsable_modal == MENSAJE_SELECCIONAR_RESPONSABLE
assert s.popover_responsable_abierto is False
assert _contar() == 3

# Responsable válido: se abre sin aviso (la apertura no exige responsable pero lo informa).
s.cancelar_limpieza_historial()
s.seleccionar_responsable("Ana Pérez")
assert s.responsable_activo == "Ana Pérez"
s.abrir_limpieza_historial()
assert s.limpieza_historial_abierta is True
assert s.limpieza_historial_conteo == 3
assert s.aviso_responsable_modal is None
assert s.popover_responsable_abierto is False

# Responsable caducado entre abrir y confirmar: no escribe, limpia activo y
# recordado y el diálogo sigue abierto con el aviso (RF-11).
s.responsable_activo = "Fantasma"
s.responsable_recordado = "Fantasma"
s.confirmar_limpieza_historial()
assert s.limpieza_historial_abierta is True
assert s.responsable_activo is None
assert s.responsable_recordado == ""
assert s.aviso_responsable_modal == MENSAJE_SELECCIONAR_RESPONSABLE
assert s.popover_responsable_abierto is False
assert _contar() == 3

print("limpieza-apertura-ok")
"""

_SCRIPT_CONFIRMAR = r"""
import os
from datetime import datetime, timedelta
from pathlib import Path

from sqlalchemy import func, select

from inventario_ibe import db, estado, escritura
from inventario_ibe.estado import EstadoConsulta, _registro_historial
from inventario_ibe.models import (
    HistorialCambio,
    MaterialBibliografico,
    Reactivo,
    Responsable,
)

ruta = Path(os.environ["INVENTARIO_BD_PRUEBA"])
db.RUTA_BD_POR_DEFECTO = ruta
db.init_db(ruta)

base = datetime(2026, 1, 1, 12, 0, 0)
with db.fabrica_sesiones()() as sesion:
    sesion.add(Responsable(nombre="Ana Pérez"))
    sesion.add(
        Reactivo(
            zona="Nevera",
            nombre="Reactivo intacto",
            cantidad=5.0,
            unidad="ml",
        )
    )
    sesion.add(
        MaterialBibliografico(
            titulo="Libro intacto",
            autor="Autor",
            categoria="Química",
            codigo="Q-1",
            estado_prestamo="disponible",
        )
    )
    for indice in range(2):
        sesion.add(
            HistorialCambio(
                fecha_hora=base + timedelta(minutes=indice),
                responsable="Beto",
                tipo_accion="creación",
                tipo_registro="reactivo",
                nombre_registro=f"Reactivo {indice}",
                impacto=f"Impacto {indice}",
            )
        )
    sesion.commit()

s = EstadoConsulta()
s.cargar_inventario()
assert s.total_historial == 2
assert s.puede_limpiar_historial is True
s.seleccionar_responsable("Ana Pérez")
assert s.responsable_activo == "Ana Pérez"

# Abrir muestra el conteo exacto y no escribe nada (RF-10).
s.abrir_limpieza_historial()
assert s.limpieza_historial_abierta is True
assert s.limpieza_historial_conteo == 2
assert "2" in s.limpieza_historial_mensaje
assert "2 entradas" in s.limpieza_historial_mensaje
with db.fabrica_sesiones()() as sesion:
    assert sesion.scalar(select(func.count()).select_from(HistorialCambio)) == 2

# Confirmar con responsable vigente: vacía, deja la entrada de limpieza,
# recarga en página 1, deshabilita paginación y anuncia el impacto (RF-12, RF-14).
s.confirmar_limpieza_historial()
assert s.limpieza_historial_abierta is False
assert s.limpieza_historial_error is None
assert s.limpieza_historial_conteo == 0
assert s.aviso_responsable_modal is None
assert s.historial_anuncio == "2 entradas eliminadas del historial"
assert s.h_pagina == 1
assert s.pagina_historial == 1
assert s.total_paginas_historial == 1
assert s.hay_anterior_historial is False
assert s.hay_siguiente_historial is False
assert s.resumen_historial == "Mostrando 1–1 de 1"
assert s.total_historial == 1
assert s.puede_limpiar_historial is True
assert s.responsable_activo == "Ana Pérez"
assert len(s.historial_filas_vista) == 1
fila = s.historial_filas_vista[0]
assert fila["fecha_hora"] != "—"
assert fila["responsable"] == "Ana Pérez"
assert fila["tipo_accion"] == "limpieza de historial"
assert fila["registro"] == "Historial: Todas las entradas"
assert fila["impacto"] == "2 entradas eliminadas del historial"
assert _registro_historial(
    {"tipo_registro": "historial", "nombre_registro": "Todas las entradas"}
) == "Historial: Todas las entradas"

with db.fabrica_sesiones()() as sesion:
    entradas = sesion.scalars(select(HistorialCambio)).all()
    assert len(entradas) == 1
    entrada = entradas[0]
    assert entrada.responsable == "Ana Pérez"
    assert entrada.tipo_accion == "limpieza de historial"
    assert entrada.tipo_registro == "historial"
    assert entrada.nombre_registro == "Todas las entradas"
    assert entrada.impacto == "2 entradas eliminadas del historial"
    # La limpieza no toca reactivos, materiales ni responsables (RF-12, RF-18).
    assert sesion.scalar(select(func.count()).select_from(Reactivo)) == 1
    assert (
        sesion.scalar(select(func.count()).select_from(MaterialBibliografico))
        == 1
    )
    assert sesion.scalars(select(Responsable.nombre)).all() == ["Ana Pérez"]
    assert sesion.scalars(select(Reactivo.nombre)).all() == ["Reactivo intacto"]
    assert sesion.scalars(select(MaterialBibliografico.titulo)).all() == [
        "Libro intacto"
    ]

# Segunda limpieza consecutiva: borra la entrada anterior y deja impacto singular.
s.abrir_limpieza_historial()
assert s.limpieza_historial_conteo == 1
assert s.limpieza_historial_mensaje == "Se eliminará 1 entrada del historial."
assert "Se eliminará 1 entrada del historial" in s.limpieza_historial_mensaje
assert "1 entradas" not in s.limpieza_historial_mensaje
assert "Se eliminarán 1" not in s.limpieza_historial_mensaje
assert "irreversible" not in s.limpieza_historial_mensaje.lower()
s.historial_anuncio = "aviso previo"
s.confirmar_limpieza_historial()
assert s.limpieza_historial_abierta is False
assert s.historial_anuncio == "1 entrada eliminada del historial"
assert s.total_historial == 1
assert s.historial_filas_vista[0]["impacto"] == "1 entrada eliminada del historial"
with db.fabrica_sesiones()() as sesion:
    entradas = sesion.scalars(select(HistorialCambio)).all()
    assert len(entradas) == 1
    assert entradas[0].impacto == "1 entrada eliminada del historial"

# Cambiar de sección limpia el anuncio y cierra el diálogo de limpieza.
s.historial_anuncio = "aviso"
s.limpieza_historial_abierta = True
s.cambiar_seccion("biblioteca")
assert s.historial_anuncio == ""
assert s.limpieza_historial_abierta is False
s.historial_anuncio = "aviso"
s.cargar_inventario()
assert s.historial_anuncio == ""

# Otra sesión abierta en una página fuera de rango se ajusta al refrescar sin
# bloquearse ni perder su responsable activo (RF-18).
with db.fabrica_sesiones()() as sesion:
    for indice in range(120):
        sesion.add(
            HistorialCambio(
                fecha_hora=base + timedelta(minutes=indice + 10),
                responsable="Beto",
                tipo_accion="edición",
                tipo_registro="reactivo",
                nombre_registro=f"Reactivo {indice}",
                impacto=f"Impacto {indice}",
            )
        )
    sesion.commit()

otra = EstadoConsulta()
otra.responsable_recordado = "Ana Pérez"
otra.cargar_inventario()
assert otra.total_historial == 121
assert otra.pagina_historial == 1
otra.h_ir_pagina(5)
assert otra.pagina_historial == 5
assert otra.h_pagina == 5

escritura.limpiar_historial("Ana Pérez", datetime.now())
otra.cargar_inventario()
assert otra.total_historial == 1
assert otra.pagina_historial == 1
assert otra.resultado_historial["pagina"] == 1
assert otra.resumen_historial == "Mostrando 1–1 de 1"
assert len(otra.historial_filas_vista) == 1
assert otra.responsable_activo == "Ana Pérez"
assert otra.puede_limpiar_historial is True

print("limpieza-confirmar-ok")
"""

_SCRIPT_CAMBIO_VACIO_ERROR = r"""
import os
from datetime import datetime, timedelta
from pathlib import Path

from sqlalchemy import delete, func, select

from inventario_ibe import db, escritura
from inventario_ibe.estado import EstadoConsulta
from inventario_ibe.gestion.bitacora import (
    MENSAJE_HISTORIAL_CAMBIO,
    MENSAJE_HISTORIAL_VACIO,
)
from inventario_ibe.models import HistorialCambio, Responsable

ruta = Path(os.environ["INVENTARIO_BD_PRUEBA"])
db.RUTA_BD_POR_DEFECTO = ruta
db.init_db(ruta)

base = datetime(2026, 1, 1, 12, 0, 0)
with db.fabrica_sesiones()() as sesion:
    sesion.add(Responsable(nombre="Ana Pérez"))
    for indice in range(2):
        sesion.add(
            HistorialCambio(
                fecha_hora=base + timedelta(minutes=indice),
                responsable="Beto",
                tipo_accion="creación",
                tipo_registro="reactivo",
                nombre_registro=f"Reactivo {indice}",
                impacto=f"Impacto {indice}",
            )
        )
    sesion.commit()


def _contar():
    with db.fabrica_sesiones()() as sesion:
        return sesion.scalar(select(func.count()).select_from(HistorialCambio)) or 0


def _anadir_entrada(indice):
    with db.fabrica_sesiones()() as sesion:
        sesion.add(
            HistorialCambio(
                fecha_hora=base + timedelta(minutes=50 + indice),
                responsable="Beto",
                tipo_accion="edición",
                tipo_registro="reactivo",
                nombre_registro=f"Otra sesión {indice}",
                impacto=f"Impacto {indice}",
            )
        )
        sesion.commit()


s = EstadoConsulta()
s.cargar_inventario()
s.seleccionar_responsable("Ana Pérez")
s.abrir_limpieza_historial()
assert s.limpieza_historial_abierta is True
assert s.limpieza_historial_conteo == 2

# Conteo cambiado entre abrir y confirmar: no escribe, sigue abierto con el
# mensaje literal, actualiza el conteo y recarga la vista (RF-16).
_anadir_entrada(0)
s.confirmar_limpieza_historial()
assert _contar() == 3
assert s.limpieza_historial_abierta is True
assert s.limpieza_historial_error == MENSAJE_HISTORIAL_CAMBIO
assert s.limpieza_historial_error == "El historial cambió. Vuelve a intentarlo."
assert s.limpieza_historial_conteo == 3
assert s.total_historial == 3
assert s.historial_anuncio == ""

# Una nueva confirmación con el conteo actualizado procede (RF-16).
s.confirmar_limpieza_historial()
assert s.limpieza_historial_abierta is False
assert s.limpieza_historial_error is None
assert s.historial_anuncio == "3 entradas eliminadas del historial"
assert _contar() == 1
with db.fabrica_sesiones()() as sesion:
    entrada = sesion.scalars(select(HistorialCambio)).one()
    assert entrada.impacto == "3 entradas eliminadas del historial"
    assert entrada.tipo_accion == "limpieza de historial"

# Conteo cambiado a 0: aplica el caso de historial vacío (RF-15, RF-16).
s.abrir_limpieza_historial()
assert s.limpieza_historial_conteo == 1
with db.fabrica_sesiones()() as sesion:
    sesion.execute(delete(HistorialCambio))
    sesion.commit()
resultado = s.confirmar_limpieza_historial()
assert _contar() == 0
assert s.limpieza_historial_abierta is False
assert s.limpieza_historial_error is None
assert s.aviso_responsable_modal is None
assert s.historial_anuncio == MENSAJE_HISTORIAL_VACIO
assert s.historial_anuncio == "El historial ya está vacío."
assert s.total_historial == 0
assert s.puede_limpiar_historial is False
assert resultado is not None
assert "historial-titulo" in str(resultado.args)

# Confirmar con el historial ya vacío: no escribe nada y devuelve el foco al título.
s.limpieza_historial_abierta = True
s.limpieza_historial_conteo = 0
s.historial_anuncio = ""
resultado_vacio = s.confirmar_limpieza_historial()
assert _contar() == 0
assert s.limpieza_historial_abierta is False
assert s.historial_anuncio == MENSAJE_HISTORIAL_VACIO
assert s.puede_limpiar_historial is False
assert resultado_vacio is not None
assert "historial-titulo" in str(resultado_vacio.args)

# Error de escritura: revierte todo, mantiene el diálogo abierto con el mensaje
# en español sin traza y permite reintentar (RF-17).
with db.fabrica_sesiones()() as sesion:
    for indice in range(2):
        sesion.add(
            HistorialCambio(
                fecha_hora=base + timedelta(minutes=indice),
                responsable="Beto",
                tipo_accion="creación",
                tipo_registro="reactivo",
                nombre_registro=f"Reactivo {indice}",
                impacto=f"Impacto {indice}",
            )
        )
    sesion.commit()

s3 = EstadoConsulta()
s3.cargar_inventario()
s3.seleccionar_responsable("Ana Pérez")
s3.abrir_limpieza_historial()
assert s3.limpieza_historial_conteo == 2
original_limpiar = escritura.limpiar_historial


def fallar(*args, **kwargs):
    raise RuntimeError("Traceback fallo interno simulado")


escritura.limpiar_historial = fallar
try:
    s3.confirmar_limpieza_historial()
finally:
    escritura.limpiar_historial = original_limpiar
assert _contar() == 2
assert s3.limpieza_historial_abierta is True
assert s3.limpieza_historial_error == (
    "No se pudo limpiar el historial. Inténtalo de nuevo."
)
assert "Traceback" not in s3.limpieza_historial_error
assert s3.limpieza_historial_conteo == 2
assert s3.historial_anuncio == ""

# Reintento tras el error: procede y deja la vista coherente.
s3.confirmar_limpieza_historial()
assert _contar() == 1
assert s3.limpieza_historial_abierta is False
assert s3.limpieza_historial_error is None
assert s3.historial_anuncio == "2 entradas eliminadas del historial"
assert s3.total_historial == 1
assert s3.resumen_historial == "Mostrando 1–1 de 1"

print("limpieza-cambio-vacio-error-ok")
"""


def _ejecutar_script_limpieza(
    script: str,
    ruta: Path,
    nombre_test: str,
) -> str:
    entorno = os.environ.copy()
    entorno["INVENTARIO_BD_PRUEBA"] = str(ruta)
    entorno["PYTHONPATH"] = os.pathsep.join(
        [str(RAIZ), entorno.get("PYTHONPATH", "")]
    )
    entorno["PYTEST_CURRENT_TEST"] = (
        f"tests/test_estado_limpieza_historial.py::{nombre_test}"
    )
    resultado = subprocess.run(
        [sys.executable, "-c", script],
        cwd=RAIZ,
        env=entorno,
        capture_output=True,
        text=True,
        check=False,
    )
    assert resultado.returncode == 0, (
        f"Fallo en el script de limpieza del historial:\n"
        f"stdout: {resultado.stdout}\nstderr: {resultado.stderr}"
    )
    return resultado.stdout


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


def test_estado_define_campos_derivados_y_eventos_de_limpieza_historial() -> None:
    arbol = _ast_archivo(ARCHIVO_ESTADO)
    clase = _clase(arbol, "EstadoConsulta")
    campos = _nombres_asignados(clase)
    assert {
        "limpieza_historial_abierta",
        "limpieza_historial_conteo",
        "limpieza_historial_error",
        "historial_anuncio",
    } <= campos
    metodos = _metodos(clase)
    assert {
        "puede_limpiar_historial",
        "limpieza_historial_mensaje",
        "abrir_limpieza_historial",
        "cancelar_limpieza_historial",
        "confirmar_limpieza_historial",
    } <= metodos
    fuente = ARCHIVO_ESTADO.read_text(encoding="utf-8")
    assert "_ID_TITULO_HISTORIAL" in fuente
    assert "historial-titulo" in fuente
    assert '"historial": "Historial"' in fuente
    assert "escritura.limpiar_historial" in fuente
    assert ".commit(" not in fuente


def test_estado_limpieza_historial_apertura_y_responsable(tmp_path: Path) -> None:
    salida = _ejecutar_script_limpieza(
        _SCRIPT_APERTURA,
        tmp_path / "limpieza_apertura.db",
        "test_estado_limpieza_historial_apertura_y_responsable",
    )
    assert "limpieza-apertura-ok" in salida


def test_estado_limpieza_historial_confirma_y_refleja_otras_sesiones(
    tmp_path: Path,
) -> None:
    salida = _ejecutar_script_limpieza(
        _SCRIPT_CONFIRMAR,
        tmp_path / "limpieza_confirmar.db",
        "test_estado_limpieza_historial_confirma_y_refleja_otras_sesiones",
    )
    assert "limpieza-confirmar-ok" in salida


def test_estado_limpieza_historial_cambio_vacio_y_error(tmp_path: Path) -> None:
    salida = _ejecutar_script_limpieza(
        _SCRIPT_CAMBIO_VACIO_ERROR,
        tmp_path / "limpieza_cambio.db",
        "test_estado_limpieza_historial_cambio_vacio_y_error",
    )
    assert "limpieza-cambio-vacio-error-ok" in salida
