"""Pruebas de escrituras transaccionales: responsables y bitácora (RF-2, RF-5, RF-8).

Todas las pruebas usan una base de datos temporal en `tmp_path`; nunca abren ni
modifican `data/inventario.db`.
"""

from __future__ import annotations

import inspect
from datetime import datetime
from pathlib import Path

import pytest
from sqlalchemy import event, func, select
from sqlalchemy.orm import Session, sessionmaker

from inventario_ibe import escritura
from inventario_ibe.db import crear_motor, engine, fabrica_sesiones, init_db
from inventario_ibe.gestion.importacion import leer_lote
from inventario_ibe.models import (
    HistorialCambio,
    MaterialBibliografico,
    Reactivo,
    Responsable,
)

FECHA = datetime(2026, 1, 2, 3, 4, 5)
OTRA_FECHA = datetime(2026, 2, 3, 4, 5, 6)


@pytest.fixture
def bd(tmp_path: Path) -> tuple[sessionmaker[Session], Path]:
    """Crea una BD temporal con el esquema migrado y su fábrica de sesiones."""
    ruta = tmp_path / "inventario.db"
    init_db(ruta)
    motor = engine(ruta)
    try:
        yield fabrica_sesiones(motor), ruta
    finally:
        motor.dispose()


def _contar(sesion: Session, modelo) -> int:
    return sesion.scalar(select(func.count()).select_from(modelo)) or 0


def test_agregar_responsable_valido_normaliza_persiste_y_queda_listado(bd) -> None:
    _, ruta = bd
    motor = crear_motor(ruta)
    try:
        nombre = escritura.agregar_responsable("  Ana   Pérez  ", FECHA, motor=motor)
        assert nombre == "Ana Pérez"
        assert escritura.listar_responsables(motor=motor) == ["Ana Pérez"]

        escritura.agregar_responsable("Beto", FECHA, motor=motor)
        assert escritura.listar_responsables(motor=motor) == ["Ana Pérez", "Beto"]

        with fabrica_sesiones(motor)() as sesion:
            assert sesion.scalars(select(Responsable.nombre)).all() == [
                "Ana Pérez",
                "Beto",
            ]
    finally:
        motor.dispose()

    # La lista persiste en una conexión/sesión nueva.
    motor_nuevo = crear_motor(ruta)
    try:
        assert escritura.listar_responsables(motor=motor_nuevo) == ["Ana Pérez", "Beto"]
    finally:
        motor_nuevo.dispose()


def test_agregar_responsable_admite_hasta_sesenta_caracteres(bd) -> None:
    _, ruta = bd
    motor = crear_motor(ruta)
    try:
        nombre = "a" * 60
        assert escritura.agregar_responsable(nombre, FECHA, motor=motor) == nombre
        assert escritura.listar_responsables(motor=motor) == [nombre]
    finally:
        motor.dispose()


@pytest.mark.parametrize(
    ("nombre", "fragmento"),
    [
        ("", "vacío"),
        ("   \t  ", "vacío"),
        ("a" * 61, "60"),
    ],
)
def test_agregar_responsable_invalido_se_rechaza_sin_escribir(bd, nombre, fragmento) -> None:
    _, ruta = bd
    motor = crear_motor(ruta)
    try:
        with pytest.raises(ValueError) as error:
            escritura.agregar_responsable(nombre, FECHA, motor=motor)
        mensaje = str(error.value)
        assert "responsable" in mensaje.lower()
        assert fragmento in mensaje.lower()
        assert escritura.listar_responsables(motor=motor) == []
        with fabrica_sesiones(motor)() as sesion:
            assert _contar(sesion, Responsable) == 0
    finally:
        motor.dispose()


def test_agregar_responsable_duplicado_se_rechaza_sin_distinguir_mayusculas(bd) -> None:
    _, ruta = bd
    motor = crear_motor(ruta)
    try:
        escritura.agregar_responsable("Ana Pérez", FECHA, motor=motor)

        with pytest.raises(ValueError) as error:
            escritura.agregar_responsable("  ana   PÉREZ ", FECHA, motor=motor)

        assert "responsable" in str(error.value).lower()
        assert "existe" in str(error.value).lower()
        assert escritura.listar_responsables(motor=motor) == ["Ana Pérez"]
        with fabrica_sesiones(motor)() as sesion:
            assert _contar(sesion, Responsable) == 1
    finally:
        motor.dispose()


def test_listar_responsables_vacio_y_orden_alfabetico(bd) -> None:
    _, ruta = bd
    motor = crear_motor(ruta)
    try:
        assert escritura.listar_responsables(motor=motor) == []
        for nombre in ("Zoe", "Álvaro", "ana"):
            escritura.agregar_responsable(nombre, FECHA, motor=motor)
        assert escritura.listar_responsables(motor=motor) == ["Álvaro", "ana", "Zoe"]
    finally:
        motor.dispose()


def test_registrar_bitacora_persiste_con_todos_los_campos_tras_reabrir(bd) -> None:
    _, ruta = bd
    motor = crear_motor(ruta)
    try:
        with fabrica_sesiones(motor)() as sesion:
            with sesion.begin():
                entrada = escritura.registrar_bitacora(
                    sesion,
                    FECHA,
                    "Ana Pérez",
                    "creación",
                    "reactivo",
                    "Agua destilada",
                    "Creación el 02/01/2026 03:04:05.",
                )
            assert entrada.id is not None
            with sesion.begin():
                escritura.registrar_bitacora(
                    sesion,
                    FECHA,
                    "Ana Pérez",
                    "importación",
                    None,
                    None,
                    "Importación de «lote.xlsx».",
                )
    finally:
        motor.dispose()

    motor_nuevo = crear_motor(ruta)
    try:
        with fabrica_sesiones(motor_nuevo)() as sesion:
            entradas = sesion.scalars(
                select(HistorialCambio).order_by(HistorialCambio.id)
            ).all()
            assert len(entradas) == 2
            primera, segunda = entradas
            assert primera.fecha_hora == FECHA
            assert primera.responsable == "Ana Pérez"
            assert primera.tipo_accion == "creación"
            assert primera.tipo_registro == "reactivo"
            assert primera.nombre_registro == "Agua destilada"
            assert primera.impacto == "Creación el 02/01/2026 03:04:05."
            assert segunda.tipo_accion == "importación"
            assert segunda.tipo_registro is None
            assert segunda.nombre_registro is None
    finally:
        motor_nuevo.dispose()


def test_registrar_bitacora_no_hace_commit_y_respeta_la_transaccion(bd) -> None:
    bd_fabrica, _ = bd
    # Si `registrar_bitacora` hiciera commit interno, el rollback no borraría la fila.
    with bd_fabrica() as sesion:
        escritura.registrar_bitacora(
            sesion,
            FECHA,
            "Ana",
            "edición",
            "reactivo",
            "Ácido bórico",
            "Campos modificados: ...",
        )
        sesion.rollback()

    with bd_fabrica() as sesion:
        assert _contar(sesion, HistorialCambio) == 0

    # La bitácora y el cambio comparten la misma transacción: un fallo revierte ambos.
    with bd_fabrica() as sesion:
        with pytest.raises(RuntimeError, match="fallo simulado"):
            with sesion.begin():
                sesion.add(Reactivo(zona="Estantes", nombre="Reactivo con fallo"))
                escritura.registrar_bitacora(
                    sesion,
                    FECHA,
                    "Ana",
                    "creación",
                    "reactivo",
                    "Reactivo con fallo",
                    "Creación el 02/01/2026 03:04:05.",
                )
                raise RuntimeError("fallo simulado")

    with bd_fabrica() as sesion:
        assert _contar(sesion, Reactivo) == 0
        assert _contar(sesion, HistorialCambio) == 0


def test_registrar_bitacora_acepta_todos_los_tipos_y_rechaza_los_desconocidos(bd) -> None:
    bd_fabrica, _ = bd
    with bd_fabrica() as sesion:
        with pytest.raises(ValueError, match="Tipo de acción"):
            escritura.registrar_bitacora(
                sesion,
                FECHA,
                "Ana",
                "borrado definitivo",
                "reactivo",
                "Agua",
                "Impacto",
            )
        with pytest.raises(ValueError, match="Tipo de registro"):
            escritura.registrar_bitacora(
                sesion,
                FECHA,
                "Ana",
                "creación",
                "muestra",
                "Agua",
                "Impacto",
            )
        sesion.rollback()

    with bd_fabrica() as sesion:
        assert _contar(sesion, HistorialCambio) == 0

    with bd_fabrica() as sesion:
        with sesion.begin():
            for indice, tipo in enumerate(escritura.TIPOS_ACCION):
                escritura.registrar_bitacora(
                    sesion,
                    FECHA,
                    "Ana",
                    tipo,
                    "reactivo",
                    f"Registro {indice}",
                    f"Impacto {indice}",
                )

    with bd_fabrica() as sesion:
        assert _contar(sesion, HistorialCambio) == len(escritura.TIPOS_ACCION)


def test_bitacora_es_de_solo_anexar_en_la_api_de_escritura() -> None:
    nombres = [
        nombre
        for nombre in dir(escritura)
        if "bitacora" in nombre.lower() and callable(getattr(escritura, nombre))
    ]
    assert nombres == ["registrar_bitacora"]

    fuente = Path(inspect.getfile(escritura)).read_text(encoding="utf-8")
    for prohibido in (
        "delete(HistorialCambio)",
        "update(HistorialCambio)",
        "DELETE FROM historial_cambio",
        "UPDATE historial_cambio",
        "actualizar_bitacora",
        "eliminar_bitacora",
    ):
        assert prohibido not in fuente


def _datos_reactivo(**cambios: object) -> dict[str, object]:
    datos: dict[str, object] = {
        "zona": "Estantes",
        "ubicacion": "  Estante   A ",
        "categoria": "Ácidos",
        "nombre": "Agua destilada",
        "marca": "Sigma",
        "formula": "H2O",
        "etiqueta": "P1",
        "estado_fisico": "Líquido",
        "cantidad": "2,5",
        "unidad": "L",
        "concentracion_valor": "1e3",
        "concentracion_unidad": "mM",
        "recipiente": "Frasco",
        "observaciones": "",
        "nro_envases": "3",
        "nfpa_salud": "2",
        "nfpa_inflamabilidad": "0",
        "nfpa_reactividad": "1",
        "nfpa_especifico": "Corrosivo",
        "stock_minimo": "0,5",
    }
    datos.update(cambios)
    return datos


def _datos_biblioteca(**cambios: object) -> dict[str, object]:
    datos: dict[str, object] = {
        "titulo": "Fisiología general",
        "autor": " A. Autor ",
        "categoria": " Biología celular ",
        "codigo": "BIO-1",
    }
    datos.update(cambios)
    return datos


def test_crear_reactivo_persiste_normalizado_y_registra_creacion(bd) -> None:
    bd_fabrica, _ = bd
    motor = crear_motor(bd[1])
    try:
        creado = escritura.crear_reactivo(_datos_reactivo(), "Ana Pérez", FECHA, motor=motor)
        assert creado.id is not None
        assert creado.nombre == "Agua destilada"
        assert creado.ubicacion == "Estante A"
        assert creado.cantidad == 2.5
        assert creado.unidad == "L"
        assert creado.concentracion_valor == 1000.0
        assert creado.nro_envases == 3
        assert creado.nfpa_salud == 2
        assert creado.stock_minimo == 0.5
        assert creado.observaciones is None
    finally:
        motor.dispose()

    with bd_fabrica() as sesion:
        assert _contar(sesion, Reactivo) == 1
        assert _contar(sesion, HistorialCambio) == 1
        entrada = sesion.scalars(select(HistorialCambio)).one()
        assert entrada.fecha_hora == FECHA
        assert entrada.responsable == "Ana Pérez"
        assert entrada.tipo_accion == "creación"
        assert entrada.tipo_registro == "reactivo"
        assert entrada.nombre_registro == "Agua destilada"
        assert "Creación el 02/01/2026 03:04:05" in entrada.impacto
        assert "Cantidad: 2.5" in entrada.impacto
        assert "Stock mínimo: 0.5" in entrada.impacto
        assert "Observaciones" not in entrada.impacto


def test_crear_reactivo_invalido_lanza_errores_por_campo_sin_escribir(bd) -> None:
    bd_fabrica, _ = bd
    motor = crear_motor(bd[1])
    try:
        with pytest.raises(escritura.ErrorValidacionCampos) as error:
            escritura.crear_reactivo(
                _datos_reactivo(
                    nombre=" ",
                    cantidad="-3",
                    nro_envases="2.0",
                    nfpa_salud="5",
                    stock_minimo="1 234",
                ),
                "Ana",
                FECHA,
                motor=motor,
            )
        assert set(error.value.errores) == {
            "nombre",
            "cantidad",
            "nro_envases",
            "nfpa_salud",
            "stock_minimo",
        }
        assert all(" " in mensaje or mensaje.endswith(".") for mensaje in error.value.errores.values())
    finally:
        motor.dispose()

    with bd_fabrica() as sesion:
        assert _contar(sesion, Reactivo) == 0
        assert _contar(sesion, HistorialCambio) == 0


def test_crear_biblioteca_queda_disponible_y_registra_creacion(bd) -> None:
    bd_fabrica, ruta = bd
    motor = crear_motor(ruta)
    try:
        creado = escritura.crear_biblioteca(
            _datos_biblioteca(estado_prestamo="prestado"),
            "Beto",
            FECHA,
            motor=motor,
        )
        assert creado.estado_prestamo == "disponible"
        assert creado.autor == "A. Autor"
        assert creado.categoria == "Biología celular"
    finally:
        motor.dispose()

    with bd_fabrica() as sesion:
        assert _contar(sesion, MaterialBibliografico) == 1
        entrada = sesion.scalars(select(HistorialCambio)).one()
        assert entrada.tipo_accion == "creación"
        assert entrada.tipo_registro == "bibliográfico"
        assert entrada.nombre_registro == "Fisiología general"
        assert "Fisiología general" in entrada.impacto

    motor = crear_motor(ruta)
    try:
        with pytest.raises(escritura.ErrorValidacionCampos) as error:
            escritura.crear_biblioteca(
                _datos_biblioteca(titulo="  "), "Beto", FECHA, motor=motor
            )
        assert "titulo" in error.value.errores
    finally:
        motor.dispose()


def test_editar_reactivo_solo_cambia_campos_modificados_y_bitacora_diff(bd) -> None:
    bd_fabrica, ruta = bd
    motor = crear_motor(ruta)
    try:
        creado = escritura.crear_reactivo(_datos_reactivo(), "Ana", FECHA, motor=motor)
        id_reactivo = creado.id
        datos_editados = _datos_reactivo(cantidad="2,4", stock_minimo="")
        editado = escritura.editar_reactivo(
            id_reactivo, datos_editados, "Beto", OTRA_FECHA, motor=motor
        )
        assert editado is not None
        assert editado.cantidad == 2.4
        assert editado.stock_minimo is None
        assert editado.unidad == "L"

        # Editar sin cambios reales no escribe ni genera entrada.
        datos_sin_cambios = _datos_reactivo(cantidad="2,4", stock_minimo="")
        sin_cambios = escritura.editar_reactivo(
            id_reactivo, datos_sin_cambios, "Beto", OTRA_FECHA, motor=motor
        )
        assert sin_cambios is None

        # Edición parcial: solo cambia el campo indicado.
        parcial = escritura.editar_reactivo(
            id_reactivo, {"cantidad": "2,0"}, "Ana", OTRA_FECHA, motor=motor
        )
        assert parcial is not None
        assert parcial.cantidad == 2.0
        assert parcial.nombre == "Agua destilada"
    finally:
        motor.dispose()

    with bd_fabrica() as sesion:
        entradas = sesion.scalars(
            select(HistorialCambio).order_by(HistorialCambio.id)
        ).all()
        assert len(entradas) == 3  # creación + dos ediciones con cambios
        edicion_1 = entradas[1]
        assert edicion_1.fecha_hora == OTRA_FECHA
        assert edicion_1.responsable == "Beto"
        assert edicion_1.tipo_accion == "edición"
        assert edicion_1.tipo_registro == "reactivo"
        assert edicion_1.nombre_registro == "Agua destilada"
        assert "Cantidad: 2.5 → 2.4" in edicion_1.impacto
        assert "Stock mínimo: 0.5 → Sin dato" in edicion_1.impacto
        assert "Unidad" not in edicion_1.impacto
        assert "Cantidad: 2.4 → 2" in entradas[2].impacto


def test_editar_reactivo_invalido_o_inexistente_no_escribe(bd) -> None:
    bd_fabrica, ruta = bd
    motor = crear_motor(ruta)
    try:
        with pytest.raises(escritura.ErrorNoEncontrado):
            escritura.editar_reactivo(
                999, _datos_reactivo(), "Ana", FECHA, motor=motor
            )
        creado = escritura.crear_reactivo(_datos_reactivo(), "Ana", FECHA, motor=motor)
        with pytest.raises(escritura.ErrorValidacionCampos) as error:
            escritura.editar_reactivo(
                creado.id,
                _datos_reactivo(cantidad="-3"),
                "Ana",
                FECHA,
                motor=motor,
            )
        assert "cantidad" in error.value.errores
        with pytest.raises(escritura.ErrorNoEncontrado):
            escritura.eliminar_reactivo(999, "Ana", FECHA, motor=motor)
    finally:
        motor.dispose()

    with bd_fabrica() as sesion:
        assert _contar(sesion, Reactivo) == 1
        assert _contar(sesion, HistorialCambio) == 1


def test_eliminar_reactivo_y_biblioteca_guardan_instantanea_completa(bd) -> None:
    bd_fabrica, ruta = bd
    motor = crear_motor(ruta)
    try:
        reactivo = escritura.crear_reactivo(
            _datos_reactivo(), "Ana", FECHA, motor=motor
        )
        id_reactivo = reactivo.id
        snapshot = escritura.eliminar_reactivo(
            id_reactivo, "Beto", OTRA_FECHA, motor=motor
        )
        assert snapshot["nombre"] == "Agua destilada"
        assert snapshot["cantidad"] == 2.5
        assert snapshot["stock_minimo"] == 0.5
        assert "id" not in snapshot
        assert "ubicacion" in snapshot

        biblioteca = escritura.crear_biblioteca(
            _datos_biblioteca(), "Ana", FECHA, motor=motor
        )
        id_libro = biblioteca.id
        snapshot_libro = escritura.eliminar_biblioteca(
            id_libro, "Ana", FECHA, motor=motor
        )
        assert snapshot_libro["titulo"] == "Fisiología general"
        assert snapshot_libro["estado_prestamo"] == "disponible"
    finally:
        motor.dispose()

    with bd_fabrica() as sesion:
        assert _contar(sesion, Reactivo) == 0
        assert _contar(sesion, MaterialBibliografico) == 0
        entradas = sesion.scalars(
            select(HistorialCambio).order_by(HistorialCambio.id)
        ).all()
        assert len(entradas) == 4  # dos creaciones y dos eliminaciones
        eliminacion_reactivo = entradas[1]
        assert eliminacion_reactivo.tipo_accion == "eliminación"
        assert eliminacion_reactivo.tipo_registro == "reactivo"
        assert eliminacion_reactivo.nombre_registro == "Agua destilada"
        assert "Eliminación del registro" in eliminacion_reactivo.impacto
        assert "Cantidad: 2.5" in eliminacion_reactivo.impacto
        assert "Stock mínimo: 0.5" in eliminacion_reactivo.impacto
        assert "Sin dato" in eliminacion_reactivo.impacto
        eliminacion_libro = entradas[3]
        assert eliminacion_libro.tipo_registro == "bibliográfico"
        assert eliminacion_libro.nombre_registro == "Fisiología general"
        assert "Título: Fisiología general" in eliminacion_libro.impacto


def test_fallo_inyectado_en_bitacora_revierte_creacion_y_edicion(bd) -> None:
    bd_fabrica, ruta = bd
    motor = crear_motor(ruta)

    def fallar(_conexion, _cursor, sentencia, _parametros, _contexto, _muchos):
        if sentencia.lstrip().upper().startswith("INSERT INTO HISTORIAL_CAMBIO"):
            raise RuntimeError("fallo inyectado en bitácora")

    event.listen(motor, "before_cursor_execute", fallar)
    try:
        with pytest.raises(RuntimeError, match="fallo inyectado en bitácora"):
            escritura.crear_reactivo(_datos_reactivo(), "Ana", FECHA, motor=motor)
    finally:
        event.remove(motor, "before_cursor_execute", fallar)

    with bd_fabrica() as sesion:
        assert _contar(sesion, Reactivo) == 0
        assert _contar(sesion, HistorialCambio) == 0

    # Crear correctamente y luego fallar en la edición: el cambio y la bitácora
    # no deben quedar a medias.
    creado = escritura.crear_reactivo(_datos_reactivo(), "Ana", FECHA, motor=motor)
    event.listen(motor, "before_cursor_execute", fallar)
    try:
        with pytest.raises(RuntimeError, match="fallo inyectado en bitácora"):
            escritura.editar_reactivo(
                creado.id,
                _datos_reactivo(cantidad="9,9"),
                "Beto",
                OTRA_FECHA,
                motor=motor,
            )
    finally:
        event.remove(motor, "before_cursor_execute", fallar)
        motor.dispose()

    with bd_fabrica() as sesion:
        reactivo = sesion.scalars(select(Reactivo)).one()
        assert reactivo.cantidad == 2.5
        entradas = sesion.scalars(select(HistorialCambio)).all()
        assert len(entradas) == 1
        assert entradas[0].tipo_accion == "creación"


def test_descontar_reactivo_actualiza_cantidad_y_bitacora(bd) -> None:
    bd_fabrica, ruta = bd
    motor = crear_motor(ruta)
    try:
        creado = escritura.crear_reactivo(
            _datos_reactivo(cantidad="500", unidad="ml"),
            "Ana",
            FECHA,
            motor=motor,
        )
        resultado = escritura.descontar_reactivo(
            creado.id, "0,1", "Beto", OTRA_FECHA, motor=motor
        )
        assert resultado["cantidad_anterior"] == 500.0
        assert resultado["cantidad_descontada"] == 0.1
        assert resultado["cantidad_resultante"] == 499.9
        assert resultado["unidad"] == "ml"

        exacto = escritura.descontar_reactivo(
            creado.id, "499,9", "Ana", OTRA_FECHA, motor=motor
        )
        assert exacto["cantidad_resultante"] == 0.0
    finally:
        motor.dispose()

    with bd_fabrica() as sesion:
        reactivo = sesion.scalars(select(Reactivo)).one()
        assert reactivo.cantidad == 0.0
        entradas = sesion.scalars(
            select(HistorialCambio).order_by(HistorialCambio.id)
        ).all()
        assert len(entradas) == 3
        descuento = entradas[1]
        assert descuento.tipo_accion == "descuento"
        assert descuento.tipo_registro == "reactivo"
        assert descuento.nombre_registro == "Agua destilada"
        assert descuento.fecha_hora == OTRA_FECHA
        assert descuento.responsable == "Beto"
        assert "Cantidad anterior: 500 ml" in descuento.impacto
        assert "Cantidad descontada: 0.1 ml" in descuento.impacto
        assert "Cantidad resultante: 499.9 ml" in descuento.impacto
        assert "Cantidad resultante: 0 ml" in entradas[2].impacto


def test_descontar_reactivo_rechaza_exceso_sin_escribir(bd) -> None:
    bd_fabrica, ruta = bd
    motor = crear_motor(ruta)
    try:
        creado = escritura.crear_reactivo(
            _datos_reactivo(cantidad="2,5", unidad="L"), "Ana", FECHA, motor=motor
        )
        with pytest.raises(ValueError) as error:
            escritura.descontar_reactivo(creado.id, "3", "Beto", OTRA_FECHA, motor=motor)
        mensaje = str(error.value)
        assert "2.5" in mensaje
        assert "L" in mensaje
        assert "disponible" in mensaje.lower()
        assert "menor o igual" in mensaje.lower()

        with pytest.raises(ValueError):
            escritura.descontar_reactivo(creado.id, "0", "Beto", OTRA_FECHA, motor=motor)
        with pytest.raises(escritura.ErrorNoEncontrado):
            escritura.descontar_reactivo(999, "1", "Beto", OTRA_FECHA, motor=motor)
    finally:
        motor.dispose()

    with bd_fabrica() as sesion:
        reactivo = sesion.scalars(select(Reactivo)).one()
        assert reactivo.cantidad == 2.5
        assert _contar(sesion, HistorialCambio) == 1


def test_descontar_reactivo_sin_cantidad_definida_no_permite(bd) -> None:
    bd_fabrica, ruta = bd
    motor = crear_motor(ruta)
    try:
        creado = escritura.crear_reactivo(
            _datos_reactivo(cantidad="", unidad=""), "Ana", FECHA, motor=motor
        )
        with pytest.raises(ValueError) as error:
            escritura.descontar_reactivo(creado.id, "1", "Ana", OTRA_FECHA, motor=motor)
        assert "cantidad" in str(error.value).lower()
        assert "definida" in str(error.value).lower()
    finally:
        motor.dispose()

    with bd_fabrica() as sesion:
        reactivo = sesion.scalars(select(Reactivo)).one()
        assert reactivo.cantidad is None
        assert _contar(sesion, HistorialCambio) == 1


def test_fallo_inyectado_en_descuento_revierte_cantidad_y_bitacora(bd) -> None:
    bd_fabrica, ruta = bd
    motor = crear_motor(ruta)
    try:
        creado = escritura.crear_reactivo(
            _datos_reactivo(cantidad="10", unidad="L"), "Ana", FECHA, motor=motor
        )

        def fallar(_conexion, _cursor, sentencia, _parametros, _contexto, _muchos):
            if sentencia.lstrip().upper().startswith("INSERT INTO HISTORIAL_CAMBIO"):
                raise RuntimeError("fallo inyectado en bitácora")

        event.listen(motor, "before_cursor_execute", fallar)
        try:
            with pytest.raises(RuntimeError, match="fallo inyectado en bitácora"):
                escritura.descontar_reactivo(
                    creado.id, "2", "Beto", OTRA_FECHA, motor=motor
                )
        finally:
            event.remove(motor, "before_cursor_execute", fallar)
    finally:
        motor.dispose()

    with bd_fabrica() as sesion:
        reactivo = sesion.scalars(select(Reactivo)).one()
        assert reactivo.cantidad == 10.0
        assert _contar(sesion, HistorialCambio) == 1


def _lote_escritura(crear_libro, nombre: str = "lote.xlsx"):
    return crear_libro(
        {
            "Reactivos": [
                [
                    "Nombre",
                    "Zona",
                    "Ubicación",
                    "Cantidad",
                    "Unidad",
                    "Stock mínimo",
                    "Estado de alerta",
                ],
                ["Agua", "Nevera", None, 5, "ml", 2.5, "Agotado"],
                ["Agua", "Nevera", None, 1, "ml", 2.5, None],
            ],
            "Biblioteca": [
                [
                    "Título",
                    "Autor",
                    "Categoría",
                    "Código",
                    "Estado de préstamo",
                ],
                ["Libro A", "Autor", "Biología", "A-1", "prestado"],
                ["Libro B", None, None, None, "disponible"],
            ],
        },
        nombre=nombre,
    )


def test_confirmar_importacion_inserta_todo_y_registra_una_sola_entrada(bd, crear_libro) -> None:
    bd_fabrica, ruta_bd = bd
    ruta = _lote_escritura(crear_libro)
    resumen = leer_lote(ruta)
    assert resumen.validas == 4
    assert resumen.duplicados == 2

    motor = crear_motor(ruta_bd)
    try:
        resultado = escritura.confirmar_importacion(
            resumen, "Ana Pérez", FECHA, motor=motor
        )
    finally:
        motor.dispose()

    assert resultado["estado"] == "confirmada"
    assert resultado["registradas"] == 4
    assert resultado["reactivos"] == 2
    assert resultado["biblioteca"] == 2
    assert isinstance(resultado["id_bitacora"], int)

    with bd_fabrica() as sesion:
        reactivos = sesion.scalars(select(Reactivo).order_by(Reactivo.id)).all()
        assert len(reactivos) == 2
        assert all(reactivo.nombre == "Agua" for reactivo in reactivos)
        assert [reactivo.cantidad for reactivo in reactivos] == [5.0, 1.0]
        assert all(reactivo.stock_minimo == 2.5 for reactivo in reactivos)
        assert all(reactivo.unidad == "ml" for reactivo in reactivos)
        assert all(reactivo.estado_fisico is None for reactivo in reactivos)

        biblioteca = sesion.scalars(
            select(MaterialBibliografico).order_by(MaterialBibliografico.id)
        ).all()
        assert [libro.titulo for libro in biblioteca] == ["Libro A", "Libro B"]
        # La columna derivada se ignora y todo queda disponible (RF-11).
        assert all(libro.estado_prestamo == "disponible" for libro in biblioteca)

        entradas = sesion.scalars(select(HistorialCambio)).all()
        assert len(entradas) == 1
        entrada = entradas[0]
        assert entrada.fecha_hora == FECHA
        assert entrada.responsable == "Ana Pérez"
        assert entrada.tipo_accion == "importación"
        assert entrada.tipo_registro is None
        assert entrada.nombre_registro is None
        assert "Importación de «lote.xlsx»" in entrada.impacto
        assert "filas leídas: 4" in entrada.impacto
        assert "válidas: 4" in entrada.impacto
        assert "avisos: 0" in entrada.impacto
        assert "duplicadas: 2" in entrada.impacto
        assert "registradas: 4" in entrada.impacto


def test_confirmar_importacion_conserva_duplicados_y_no_modifica_existentes(
    bd, crear_libro
) -> None:
    bd_fabrica, ruta_bd = bd
    motor = crear_motor(ruta_bd)
    try:
        existente = escritura.crear_reactivo(
            _datos_reactivo(
                nombre="Agua",
                zona="Nevera",
                ubicacion="",
                cantidad="2,5",
                unidad="ml",
            ),
            "Beto",
            OTRA_FECHA,
            motor=motor,
        )
        id_existente = existente.id
        ruta = crear_libro(
            {
                "Reactivos": [
                    ["Nombre", "Zona", "Ubicación", "Cantidad", "Unidad"],
                    ["Agua", "Nevera", None, 5, "ml"],
                ]
            },
            nombre="lote_duplicado.xlsx",
        )
        resumen = leer_lote(
            ruta, {"reactivos": [{"nombre": "Agua", "zona": "Nevera", "ubicacion": None}]}
        )
        assert resumen.duplicados == 1

        resultado = escritura.confirmar_importacion(
            resumen, "Ana", FECHA, motor=motor
        )
        assert resultado["registradas"] == 1
    finally:
        motor.dispose()

    with bd_fabrica() as sesion:
        reactivos = sesion.scalars(select(Reactivo).order_by(Reactivo.id)).all()
        assert len(reactivos) == 2
        assert reactivos[0].id == id_existente
        assert reactivos[0].cantidad == 2.5  # el existente no se toca
        assert reactivos[1].cantidad == 5.0
        entradas = sesion.scalars(
            select(HistorialCambio).order_by(HistorialCambio.id)
        ).all()
        assert len(entradas) == 2  # creación previa + una importación
        assert entradas[0].tipo_accion == "creación"
        assert entradas[1].tipo_accion == "importación"
        assert "duplicadas: 1" in entradas[1].impacto
        assert "registradas: 1" in entradas[1].impacto


def test_confirmar_importacion_sin_responsable_no_escribe(bd, crear_libro) -> None:
    bd_fabrica, ruta_bd = bd
    resumen = leer_lote(_lote_escritura(crear_libro))
    motor = crear_motor(ruta_bd)
    try:
        with pytest.raises(escritura.ErrorValidacion) as error:
            escritura.confirmar_importacion(
                resumen, "   ", FECHA, motor=motor
            )
        assert "responsable" in str(error.value).lower()
    finally:
        motor.dispose()

    with bd_fabrica() as sesion:
        assert _contar(sesion, Reactivo) == 0
        assert _contar(sesion, MaterialBibliografico) == 0
        assert _contar(sesion, HistorialCambio) == 0


def test_confirmar_importacion_abortada_o_vacia_no_escribe_ni_bitacora(
    bd, crear_libro, tmp_path
) -> None:
    bd_fabrica, ruta_bd = bd
    motor = crear_motor(ruta_bd)
    try:
        abortado = leer_lote(tmp_path / "no_existe.xlsx")
        with pytest.raises(escritura.ErrorValidacion) as error:
            escritura.confirmar_importacion(
                abortado, "Ana", FECHA, motor=motor
            )
        assert "abortada" in str(error.value).lower()

        with pytest.raises(escritura.ErrorValidacion):
            escritura.confirmar_importacion(
                {"registros": [], "abortada_causa": None},
                "Ana",
                FECHA,
                motor=motor,
            )

        resumen = leer_lote(_lote_escritura(crear_libro))
        cancelado = escritura.cancelar_importacion(resumen)
        assert cancelado["estado"] == "cancelada"
        assert cancelado["registradas"] == 0
    finally:
        motor.dispose()

    with bd_fabrica() as sesion:
        assert _contar(sesion, Reactivo) == 0
        assert _contar(sesion, MaterialBibliografico) == 0
        assert _contar(sesion, HistorialCambio) == 0


def test_confirmar_importacion_con_registro_invalido_rechaza_sin_escribir(bd) -> None:
    bd_fabrica, ruta_bd = bd
    motor = crear_motor(ruta_bd)
    try:
        resumen = {
            "abortada_causa": None,
            "registros": [
                {
                    "nombre": "Sin zona",
                    "zona": None,
                    "cantidad": 1.0,
                }
            ],
        }
        with pytest.raises(escritura.ErrorValidacionCampos) as error:
            escritura.confirmar_importacion(
                resumen, "Ana", FECHA, motor=motor
            )
        assert "zona" in error.value.errores
    finally:
        motor.dispose()

    with bd_fabrica() as sesion:
        assert _contar(sesion, Reactivo) == 0
        assert _contar(sesion, MaterialBibliografico) == 0
        assert _contar(sesion, HistorialCambio) == 0


def test_fallo_inyectado_en_importacion_revierte_todos_los_registros(
    bd, crear_libro
) -> None:
    bd_fabrica, ruta_bd = bd
    resumen = leer_lote(_lote_escritura(crear_libro))
    motor = crear_motor(ruta_bd)

    def fallar(_conexion, _cursor, sentencia, _parametros, _contexto, _muchos):
        if sentencia.lstrip().upper().startswith("INSERT INTO HISTORIAL_CAMBIO"):
            raise RuntimeError("fallo inyectado en bitácora de importación")

    event.listen(motor, "before_cursor_execute", fallar)
    try:
        with pytest.raises(RuntimeError, match="fallo inyectado en bitácora"):
            escritura.confirmar_importacion(resumen, "Ana", FECHA, motor=motor)
    finally:
        event.remove(motor, "before_cursor_execute", fallar)
        motor.dispose()

    with bd_fabrica() as sesion:
        assert _contar(sesion, Reactivo) == 0
        assert _contar(sesion, MaterialBibliografico) == 0
        assert _contar(sesion, HistorialCambio) == 0
