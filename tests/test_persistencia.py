"""Pruebas de reemplazo atómico e idempotente del inventario (T8)."""

from __future__ import annotations

from hashlib import sha256
from pathlib import Path
from threading import Event, Thread

import pytest
from sqlalchemy import Engine, event, select
from sqlalchemy.orm import Session

from inventario_ibe.db import crear_motor, engine, fabrica_sesiones, init_db
from inventario_ibe.models import MaterialBibliografico, Reactivo
from inventario_ibe.persistencia import contar_inventario, hash_archivo, reemplazar_inventario


REACTIVOS_ANTERIORES = [
    {
        "zona": "Estantes",
        "ubicacion": "Estante A",
        "categoria": "Reactivos",
        "nombre": "Ácido bórico",
        "marca": "Sigma",
        "formula": "H3BO3",
        "etiqueta": "Puro",
        "estado_fisico": "Sólido",
        "cantidad": 1.0,
        "unidad": "L",
        "concentracion_valor": 2.5,
        "concentracion_unidad": "mM",
        "recipiente": None,
        "observaciones": "nota previa; Masa secundaria: 2 g",
        "nro_envases": 2,
        "nfpa_salud": 3,
        "nfpa_inflamabilidad": 1,
        "nfpa_reactividad": 0,
        "nfpa_especifico": "Corrosivo",
        "stock_minimo": None,
        "_fila": 8,
    }
]
BIBLIOGRAFIA_ANTERIOR = [
    {
        "titulo": "Fisiología general",
        "autor": "A. Autor",
        "categoria": "Biología",
        "codigo": "BIO-1",
        "estado_prestamo": "disponible",
        "_fila": 3,
    }
]
REACTIVOS_NUEVOS = [
    {
        "zona": "Nevera",
        "ubicacion": "Nevera 2",
        "categoria": "Ácidos",
        "nombre": "Reactivo nuevo",
        "marca": "Marca X",
        "formula": "HCl",
        "etiqueta": "2018",
        "estado_fisico": "Líquido",
        "cantidad": 20.0,
        "unidad": "ml",
        "concentracion_valor": None,
        "concentracion_unidad": None,
        "recipiente": "Frasco",
        "observaciones": "uso general",
        "nro_envases": 12,
        "nfpa_salud": 1,
        "nfpa_inflamabilidad": 0,
        "nfpa_reactividad": 2,
        "nfpa_especifico": None,
        "stock_minimo": None,
        "_fila": 21,
    },
    {
        "zona": "Mesón 3 central",
        "ubicacion": "Mesón 3 central",
        "categoria": "Muestras",
        "nombre": "Muestra nueva",
        "marca": None,
        "formula": None,
        "etiqueta": None,
        "estado_fisico": "Otros",
        "cantidad": None,
        "unidad": None,
        "concentracion_valor": None,
        "concentracion_unidad": None,
        "recipiente": None,
        "observaciones": None,
        "nro_envases": None,
        "nfpa_salud": None,
        "nfpa_inflamabilidad": None,
        "nfpa_reactividad": None,
        "nfpa_especifico": None,
        "stock_minimo": None,
        "_fila": 22,
    },
]
BIBLIOGRAFIA_NUEVA = [
    {
        "titulo": "Libro nuevo",
        "autor": "B. Autora",
        "categoria": "Química",
        "codigo": "QUI-2",
        "estado_prestamo": "disponible",
        "_fila": 9,
    }
]


@pytest.fixture
def bd(tmp_path: Path) -> tuple[Engine, Path]:
    ruta = tmp_path / "inventario.db"
    init_db(ruta)
    motor = engine(ruta)
    try:
        yield motor, ruta
    finally:
        motor.dispose()


def _valores(motor: Engine) -> tuple[list[tuple], list[tuple]]:
    fabrica = fabrica_sesiones(motor)
    with fabrica() as sesion:
        reactivos = sesion.scalars(select(Reactivo)).all()
        bibliografia = sesion.scalars(select(MaterialBibliografico)).all()
        campos_reactivo = tuple(Reactivo.__table__.columns.keys())
        campos_bibliografia = tuple(MaterialBibliografico.__table__.columns.keys())
        return (
            sorted(
                (
                    tuple(getattr(registro, campo) for campo in campos_reactivo if campo != "id")
                    for registro in reactivos
                ),
                key=repr,
            ),
            sorted(
                (
                    tuple(
                        getattr(registro, campo)
                        for campo in campos_bibliografia
                        if campo != "id"
                    )
                    for registro in bibliografia
                ),
                key=repr,
            ),
        )


def test_dos_cargas_reemplazan_idempotentemente_y_descartan_fila_interna(bd) -> None:
    motor, _ = bd

    reemplazar_inventario(REACTIVOS_ANTERIORES, BIBLIOGRAFIA_ANTERIOR, motor=motor)
    primera_carga = _valores(motor)
    reemplazar_inventario(REACTIVOS_ANTERIORES, BIBLIOGRAFIA_ANTERIOR, motor=motor)
    segunda_carga = _valores(motor)

    assert segunda_carga == primera_carga
    assert len(segunda_carga[0]) == 1
    assert len(segunda_carga[1]) == 1
    assert segunda_carga[0][0][3] == "Ácido bórico"
    with fabrica_sesiones(motor)() as sesion:
        assert contar_inventario(sesion) == {
            "Estantes": 1,
            "Nevera": 0,
            "Mesón 3 central": 0,
            "Biblioteca": 1,
        }
    assert "_fila" not in Reactivo.__table__.columns
    assert "_fila" not in MaterialBibliografico.__table__.columns


def test_sustitucion_total_elimina_registros_que_ya_no_llegan(bd) -> None:
    motor, _ = bd
    reemplazar_inventario(REACTIVOS_ANTERIORES, BIBLIOGRAFIA_ANTERIOR, motor=motor)

    reemplazar_inventario(REACTIVOS_NUEVOS, BIBLIOGRAFIA_NUEVA, motor=motor)

    reactivos, bibliografia = _valores(motor)
    assert len(reactivos) == 2
    assert {registro[3] for registro in reactivos} == {"Reactivo nuevo", "Muestra nueva"}
    assert len(bibliografia) == 1
    assert bibliografia[0][0] == "Libro nuevo"


def test_fallo_en_el_segundo_insert_rollback_deja_inventario_previo(bd) -> None:
    motor, _ = bd
    reemplazar_inventario(REACTIVOS_ANTERIORES, BIBLIOGRAFIA_ANTERIOR, motor=motor)
    previo = _valores(motor)
    fallo = RuntimeError("fallo de inserción inyectado")
    inyectado = False

    def fallar_en_bibliografia(_conexion, _cursor, sentencia, _parametros, _contexto, _muchos):
        nonlocal inyectado
        if not inyectado and sentencia.lstrip().upper().startswith("INSERT INTO MATERIAL_BIBLIOGRAFICO"):
            inyectado = True
            raise fallo

    event.listen(motor, "before_cursor_execute", fallar_en_bibliografia)
    try:
        with pytest.raises(RuntimeError, match="fallo de inserción inyectado"):
            reemplazar_inventario(REACTIVOS_NUEVOS, BIBLIOGRAFIA_NUEVA, motor=motor)
    finally:
        event.remove(motor, "before_cursor_execute", fallar_en_bibliografia)

    assert inyectado
    assert _valores(motor) == previo


def test_lectura_durante_reemplazo_observa_el_inventario_anterior(bd) -> None:
    motor, _ = bd
    reemplazar_inventario(REACTIVOS_ANTERIORES, BIBLIOGRAFIA_ANTERIOR, motor=motor)
    previo = _valores(motor)
    lectura_terminada = Event()
    resultado_lectura: list[tuple[list[tuple], list[tuple]]] = []
    errores_lectura: list[BaseException] = []
    lanzada = False

    def leer_en_hilo() -> None:
        try:
            resultado_lectura.append(_valores(motor))
        except BaseException as error:  # se propaga al hilo principal al terminar
            errores_lectura.append(error)
        finally:
            lectura_terminada.set()

    def lanzar_lectura_durante_insert(_conexion, _cursor, sentencia, _parametros, _contexto, _muchos):
        nonlocal lanzada
        if not lanzada and sentencia.lstrip().upper().startswith("INSERT INTO REACTIVO"):
            lanzada = True
            hilo = Thread(target=leer_en_hilo)
            hilo.start()
            assert lectura_terminada.wait(timeout=5), "la lectura concurrente no terminó"
            hilo.join(timeout=5)

    event.listen(motor, "before_cursor_execute", lanzar_lectura_durante_insert)
    try:
        reemplazar_inventario(REACTIVOS_NUEVOS, BIBLIOGRAFIA_NUEVA, motor=motor)
    finally:
        event.remove(motor, "before_cursor_execute", lanzar_lectura_durante_insert)

    assert lanzada
    assert not errores_lectura
    assert resultado_lectura == [previo]
    assert _valores(motor) != previo


def test_datos_persisten_al_cerrar_y_reabrir_el_motor(bd) -> None:
    motor, ruta = bd
    reemplazar_inventario(REACTIVOS_ANTERIORES, BIBLIOGRAFIA_ANTERIOR, motor=motor)
    esperado = _valores(motor)
    motor.dispose()

    motor_reabierto = crear_motor(ruta)
    try:
        assert _valores(motor_reabierto) == esperado
        with fabrica_sesiones(motor_reabierto)() as sesion:
            reactivo = sesion.scalar(select(Reactivo))
            assert reactivo is not None
            assert {
                campo: getattr(reactivo, campo)
                for campo in Reactivo.__table__.columns.keys()
                if campo != "id"
            } == {
                campo: valor
                for campo, valor in REACTIVOS_ANTERIORES[0].items()
                if campo != "_fila"
            }
    finally:
        motor_reabierto.dispose()


def test_contar_inventario_acepta_sesion_y_devuelve_conteos_por_zona(bd) -> None:
    motor, _ = bd
    reemplazar_inventario(REACTIVOS_NUEVOS, BIBLIOGRAFIA_NUEVA, motor=motor)
    with fabrica_sesiones(motor)() as sesion:
        assert contar_inventario(sesion) == {
            "Estantes": 0,
            "Nevera": 1,
            "Mesón 3 central": 1,
            "Biblioteca": 1,
        }


def test_hash_archivo_calcula_sha256_sin_modificar_el_archivo(tmp_path: Path) -> None:
    ruta = tmp_path / "libro.xlsx"
    contenido = b"contenido de prueba"
    ruta.write_bytes(contenido)

    assert hash_archivo(ruta) == sha256(contenido).hexdigest()
    assert ruta.read_bytes() == contenido
