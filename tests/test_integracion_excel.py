"""Integración extremo a extremo con el libro original, solo en lectura."""

from __future__ import annotations

import resource
import sys
from pathlib import Path
from time import perf_counter

from sqlalchemy import select

from inventario_ibe.db import engine, fabrica_sesiones, init_db
from inventario_ibe.ingesta.excel import leer_libro
from inventario_ibe.ingesta.limpieza import procesar_libro
from inventario_ibe.models import MaterialBibliografico, Reactivo
from inventario_ibe.persistencia import (
    contar_inventario,
    hash_archivo,
    reemplazar_inventario,
)

RAIZ_PROYECTO = Path(__file__).resolve().parents[1]
RUTA_LIBRO_REAL = RAIZ_PROYECTO / "data" / "inventario lab biofisica ibe.xlsx"

CAMPOS_REACTIVO = (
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
)
CAMPOS_BIBLIOGRAFIA = (
    "titulo",
    "autor",
    "categoria",
    "codigo",
    "estado_prestamo",
)

# Ejemplos elegidos de celdas que existen en el libro real. Las cantidades incluyen
# expresiones mixtas y los NFPA incluyen tanto texto libre como valores compuestos.
CANTIDADES_REALES = (
    ("Mesón 3 central", "Anhídrido acético  ( Acetanhidrido)", "volumen", "0.5L"),
    ("Mesón 3 central", "Anhídrido acético  ( Acetanhidrido)", "masa", "1L=1,08kg"),
    ("Mesón 3 central", "Fenol", "volumen", "1 C/U"),
    ("Mesón 3 central", "Fenol", "masa", "1L=1,065kg"),
    ("Mesón 3 central", "Tolueno", "masa", "1L=0.867kg"),
)
VALORES_NFPA_REALES = (
    ("Mesón 3 central", "Fenol", "nfpa_salud", "3 Corrosivo"),
    ("Mesón 3 central", "Tolueno", "nfpa_salud", "2 Nocivo"),
    (
        "Mesón 3 central",
        "Anhídrido acético  ( Acetanhidrido)",
        "nfpa_inflamabilidad",
        "Peligro de efectos acumulativos",
    ),
    ("Mesón 3 central", "Tolueno", "nfpa_especifico", "Inflamable/Nocivo"),
    ("Mesón 3 central", "Alcohol anhidro", "nfpa_especifico", "Inflamable / tóxico"),
)


def test_integracion_excel_real_persiste_conteos_literalidad_y_reproducibilidad(tmp_path):
    """Lee, procesa y carga el libro real en SQLite temporal, sin escribir el XLSX."""
    ruta_bd = tmp_path / "inventario-integracion.db"
    hash_antes = hash_archivo(RUTA_LIBRO_REAL)
    pico_inicial_mb = _pico_rss_mb()
    inicio = perf_counter()

    libro = leer_libro(RUTA_LIBRO_REAL)
    resultado = procesar_libro(libro)
    assert resultado.valido, resultado.causa_aborto
    assert resultado.conteos == {
        "Estantes": 198,
        "Nevera": 263,
        "Mesón 3 central": 32,
        "Biblioteca": 79,
    }

    init_db(ruta_bd)
    motor = engine(ruta_bd)
    reemplazar_inventario(resultado.reactivos, resultado.bibliografia, motor=motor)
    with fabrica_sesiones(motor)() as sesion:
        conteos_guardados = contar_inventario(sesion)
        reactivos_guardados = sesion.scalars(select(Reactivo)).all()
        biblioteca_guardada = sesion.scalars(select(MaterialBibliografico)).all()

    assert conteos_guardados == resultado.conteos
    assert len(reactivos_guardados) == 493
    assert len(biblioteca_guardada) == 79
    assert all(
        reactivo.ubicacion
        for reactivo in reactivos_guardados
        if reactivo.zona in {"Estantes", "Nevera"}
    )
    assert all(libro.estado_prestamo == "disponible" for libro in biblioteca_guardada)

    registros_procesados = {
        (registro["zona"], registro["nombre"], campo): registro[campo]
        for registro in resultado.reactivos
        for campo in ("volumen", "masa", "nro_envases", "nfpa_salud", "nfpa_inflamabilidad", "nfpa_reactividad", "nfpa_especifico")
    }
    registros_persistidos = {
        (reactivo.zona, reactivo.nombre, campo): getattr(reactivo, campo)
        for reactivo in reactivos_guardados
        for campo in ("volumen", "masa", "nro_envases", "nfpa_salud", "nfpa_inflamabilidad", "nfpa_reactividad", "nfpa_especifico")
    }
    for zona, nombre, campo, esperado in CANTIDADES_REALES + VALORES_NFPA_REALES:
        clave = (zona, nombre, campo)
        assert registros_procesados[clave] == esperado
        assert registros_persistidos[clave] == esperado

    instantanea_primera_carga = _instantanea(reactivos_guardados, biblioteca_guardada)

    # La segunda carga completa debe ser equivalente sin comparar ids internos.
    reemplazar_inventario(resultado.reactivos, resultado.bibliografia, motor=motor)
    with fabrica_sesiones(motor)() as sesion:
        reactivos_segunda_carga = sesion.scalars(select(Reactivo)).all()
        biblioteca_segunda_carga = sesion.scalars(select(MaterialBibliografico)).all()
        assert contar_inventario(sesion) == resultado.conteos
    assert _instantanea(reactivos_segunda_carga, biblioteca_segunda_carga) == instantanea_primera_carga

    duracion_segundos = perf_counter() - inicio
    memoria_adicional_mb = max(0.0, _pico_rss_mb() - pico_inicial_mb)
    assert duracion_segundos < 60, f"La carga tardó {duracion_segundos:.2f} s"
    assert memoria_adicional_mb < 300, f"Pico RSS adicional: {memoria_adicional_mb:.2f} MB"
    assert _tamano_sqlite(ruta_bd) < 20 * 1024 * 1024
    assert hash_archivo(RUTA_LIBRO_REAL) == hash_antes
    motor.dispose()


def _instantanea(reactivos, bibliografia):
    """Valores persistidos, ordenados y sin ids para comparar ejecuciones."""
    return (
        sorted(
            (tuple(getattr(reactivo, campo) for campo in CAMPOS_REACTIVO) for reactivo in reactivos),
            key=repr,
        ),
        sorted(
            (
                tuple(getattr(libro, campo) for campo in CAMPOS_BIBLIOGRAFIA)
                for libro in bibliografia
            ),
            key=repr,
        ),
    )


def _tamano_sqlite(ruta_bd: Path) -> int:
    """Incluye el fichero principal y los auxiliares WAL/SHM si siguen presentes."""
    return sum(
        ruta.stat().st_size
        for ruta in (ruta_bd, Path(f"{ruta_bd}-wal"), Path(f"{ruta_bd}-shm"))
        if ruta.exists()
    )


def _pico_rss_mb() -> float:
    """Normaliza `ru_maxrss` a MiB (bytes en macOS, KiB en Linux/otros POSIX)."""
    pico = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    divisor = 1024 * 1024 if sys.platform == "darwin" else 1024
    return pico / divisor
