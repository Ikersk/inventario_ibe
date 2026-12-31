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

# Contrato final completo del modelo: la comparación procesado/persistido no puede
# omitir los campos estructurados introducidos en T4–T8.
CAMPOS_REACTIVO = (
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
)
CAMPOS_BIBLIOGRAFIA = (
    "titulo",
    "autor",
    "categoria",
    "codigo",
    "estado_prestamo",
)

def test_integracion_excel_real_persiste_conteos_literalidad_y_reproducibilidad(tmp_path):
    """Comprueba la fidelidad completa de la carga real en SQLite temporal."""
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
    assert len(resultado.reactivos) == 493
    assert len(resultado.bibliografia) == 79
    # `stock_minimo` se añade con la spec 004 y no procede del libro de Excel.
    assert set(CAMPOS_REACTIVO) == set(Reactivo.__table__.columns.keys()) - {
        "id",
        "stock_minimo",
    }
    assert set(CAMPOS_BIBLIOGRAFIA) == (
        set(MaterialBibliografico.__table__.columns.keys()) - {"id"}
    )

    for registro in resultado.reactivos:
        assert registro["estado_fisico"] in {None, "Sólido", "Líquido", "Otros"}
        assert (registro["cantidad"] is None) == (registro["unidad"] is None)
        if registro["cantidad"] is not None:
            assert type(registro["cantidad"]) is float
            assert registro["unidad"] in {"ml", "L", "µL", "g", "kg", "mg"}
        assert (
            registro["concentracion_valor"] is None
            and registro["concentracion_unidad"] in {None, "Puro"}
        ) or (
            type(registro["concentracion_valor"]) is float
            and registro["concentracion_unidad"]
            in {"%", "M", "mM", "µM", "N", "mg/mL", "X"}
        )
        assert registro["nro_envases"] is None or type(registro["nro_envases"]) is int
        for campo_nfpa in ("nfpa_salud", "nfpa_inflamabilidad", "nfpa_reactividad"):
            nivel = registro[campo_nfpa]
            assert nivel is None or (type(nivel) is int and 0 <= nivel <= 4)
        assert registro["recipiente"] is None or registro["zona"] == "Nevera"
        if registro["zona"] == "Mesón 3 central":
            assert registro["ubicacion"] == "Mesón 3 central"

    fenol = next(
        registro
        for registro in resultado.reactivos
        if registro["zona"] == "Mesón 3 central" and registro["nombre"] == "Fenol"
    )
    assert (fenol["marca"], fenol["etiqueta"]) == ("Riedel-de-Haën", "M10")
    assert (fenol["nfpa_salud"], fenol["nfpa_inflamabilidad"], fenol["nfpa_reactividad"]) == (3, 2, 0)
    assert fenol["nfpa_especifico"] == "Tóxico"
    assert fenol["observaciones"] == (
        "Volumen: 1 C/U; Masa: 1L=1,065kg; Concentración: 0.9; NFPA salud: Corrosivo"
    )

    anhidrido = next(
        registro
        for registro in resultado.reactivos
        if registro["zona"] == "Mesón 3 central"
        and registro["nombre"] == "Anhídrido acético ( Acetanhidrido)"
    )
    assert (anhidrido["cantidad"], anhidrido["unidad"]) == (0.5, "L")
    assert anhidrido["observaciones"] == "Masa: 1L=1,08kg"

    puro = next(
        registro
        for registro in resultado.reactivos
        if registro["zona"] == "Mesón 3 central" and registro["nombre"] == "Glicerol"
    )
    assert puro["concentracion_valor"] is None
    assert puro["concentracion_unidad"] == "Puro"
    assert any(registro["categoria"] == "Biología celular" for registro in resultado.bibliografia)

    recipiente_con_detalle = next(
        registro
        for registro in resultado.reactivos
        if registro["zona"] == "Nevera" and registro["nombre"] == "Cepas de E. coli"
    )
    assert recipiente_con_detalle["recipiente"] == "Frasco"
    assert recipiente_con_detalle["observaciones"] == "de compota de vidrio"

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
    assert all(reactivo.stock_minimo is None for reactivo in reactivos_guardados)

    registros_procesados = sorted(
        (tuple(registro[campo] for campo in CAMPOS_REACTIVO) for registro in resultado.reactivos),
        key=repr,
    )
    registros_persistidos = sorted(
        (
            (
                reactivo.zona,
                reactivo.ubicacion,
                reactivo.categoria,
                reactivo.nombre,
                reactivo.marca,
                reactivo.formula,
                reactivo.etiqueta,
                reactivo.estado_fisico,
                reactivo.cantidad,
                reactivo.unidad,
                reactivo.concentracion_valor,
                reactivo.concentracion_unidad,
                reactivo.recipiente,
                reactivo.observaciones,
                reactivo.nro_envases,
                reactivo.nfpa_salud,
                reactivo.nfpa_inflamabilidad,
                reactivo.nfpa_reactividad,
                reactivo.nfpa_especifico,
            )
            for reactivo in reactivos_guardados
        ),
        key=repr,
    )
    assert registros_persistidos == registros_procesados

    # La reapertura confirma que el contenido quedó escrito en la BD temporal.
    motor.dispose()
    motor = engine(ruta_bd)
    with fabrica_sesiones(motor)() as sesion:
        reactivos_reabiertos = sesion.scalars(select(Reactivo)).all()
        biblioteca_reabierta = sesion.scalars(select(MaterialBibliografico)).all()
        assert contar_inventario(sesion) == resultado.conteos
    instantanea_primera_carga = _instantanea(reactivos_reabiertos, biblioteca_reabierta)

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
    """Valores finales persistidos, ordenados y sin ids ni acceso dinámico a campos."""
    return (
        sorted(
            (
                (
                    reactivo.zona,
                    reactivo.ubicacion,
                    reactivo.categoria,
                    reactivo.nombre,
                    reactivo.marca,
                    reactivo.formula,
                    reactivo.etiqueta,
                    reactivo.estado_fisico,
                    reactivo.cantidad,
                    reactivo.unidad,
                    reactivo.concentracion_valor,
                    reactivo.concentracion_unidad,
                    reactivo.recipiente,
                    reactivo.observaciones,
                    reactivo.nro_envases,
                    reactivo.nfpa_salud,
                    reactivo.nfpa_inflamabilidad,
                    reactivo.nfpa_reactividad,
                    reactivo.nfpa_especifico,
                )
                for reactivo in reactivos
            ),
            key=repr,
        ),
        sorted(
            (
                (
                    libro.titulo,
                    libro.autor,
                    libro.categoria,
                    libro.codigo,
                    libro.estado_prestamo,
                )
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
