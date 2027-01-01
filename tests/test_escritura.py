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
from inventario_ibe.gestion.bitacora import (
    LIMPIEZA_CAMBIO,
    LIMPIEZA_PROCEDER,
    LIMPIEZA_VACIO,
)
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
    # Spec 008 (RF-13): el vaciado total confirmado es la única excepción al
    # solo anexar y vive únicamente en `limpiar_historial`, con un único
    # `DELETE` sin filtros (nunca borrado individual o parcial).
    assert fuente.count("delete(HistorialCambio)") == 1
    fuente_limpieza = inspect.getsource(escritura.limpiar_historial)
    assert fuente_limpieza.count("delete(HistorialCambio)") == 1
    assert "delete(HistorialCambio).where" not in fuente
    assert "delete(HistorialCambio).filter" not in fuente
    for prohibido in (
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


def test_descontar_consumo_no_modifica_nro_envases_rf31(bd) -> None:
    bd_fabrica, ruta = bd
    motor = crear_motor(ruta)
    try:
        creado = escritura.crear_reactivo(
            _datos_reactivo(cantidad="10", nro_envases="20", stock_minimo="5"),
            "Ana",
            FECHA,
            motor=motor,
        )
        escritura.descontar_reactivo(
            creado.id, "2", "Ana", OTRA_FECHA, motor=motor
        )
    finally:
        motor.dispose()

    with bd_fabrica() as sesion:
        reactivo = sesion.get(Reactivo, creado.id)
        assert reactivo.cantidad == 8.0
        assert reactivo.nro_envases == 20
        assert reactivo.stock_minimo == 5.0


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


# --- Spec 007: renombrado de catálogos (RF-3, RF-4, RF-9 a RF-14, RF-22) ----


def _sembrar_reactivo(bd_fabrica, **cambios: object) -> int:
    """Inserta un reactivo mínimo sin pasar por la escritura ni generar bitácora."""
    datos: dict[str, object] = {
        "zona": "Estantes",
        "nombre": "Reactivo de prueba",
    }
    datos.update(cambios)
    with bd_fabrica() as sesion:
        with sesion.begin():
            registro = Reactivo(**datos)
            sesion.add(registro)
            sesion.flush()
            return registro.id


def _sembrar_biblioteca(bd_fabrica, **cambios: object) -> int:
    """Inserta un material bibliográfico mínimo sin generar bitácora."""
    datos: dict[str, object] = {
        "titulo": "Material de prueba",
        "estado_prestamo": "disponible",
    }
    datos.update(cambios)
    with bd_fabrica() as sesion:
        with sesion.begin():
            registro = MaterialBibliografico(**datos)
            sesion.add(registro)
            sesion.flush()
            return registro.id


def _sembrar_bitacora(bd_fabrica, responsable: str, **cambios: object) -> None:
    """Añade una entrada histórica de bitácora sin tocar el inventario."""
    datos: dict[str, object] = {
        "fecha_hora": FECHA,
        "responsable": responsable,
        "tipo_accion": "creación",
        "tipo_registro": "reactivo",
        "nombre_registro": "Histórico",
        "impacto": "Creación el 02/01/2026 03:04:05.",
    }
    datos.update(cambios)
    with bd_fabrica() as sesion:
        with sesion.begin():
            sesion.add(HistorialCambio(**datos))


def test_renombrar_valor_catalogo_actualiza_solo_el_campo_y_bitacora_rf_12(bd) -> None:
    bd_fabrica, ruta = bd
    id_nevera_1 = _sembrar_reactivo(
        bd_fabrica,
        zona="Nevera",
        ubicacion="Nevera",
        categoria="Ácidos",
        nombre="A",
        cantidad=2.5,
        unidad="ml",
        concentracion_valor=1.0,
        concentracion_unidad="M",
        recipiente="Frasco",
        nfpa_especifico="OX",
        nro_envases=3,
        stock_minimo=0.5,
    )
    id_nevera_2 = _sembrar_reactivo(bd_fabrica, zona="Nevera", nombre="B")
    id_nevera_grafia = _sembrar_reactivo(bd_fabrica, zona="nevera", nombre="C")
    id_estantes = _sembrar_reactivo(bd_fabrica, zona="Estantes", nombre="D")

    motor = crear_motor(ruta)
    try:
        resultado = escritura.renombrar_valor_catalogo(
            "zona",
            "Nevera",
            "  Frío   intenso ",
            "Ana Pérez",
            OTRA_FECHA,
            motor=motor,
        )
    finally:
        motor.dispose()

    assert resultado["estado"] == "actualizar"
    assert resultado["clave_catalogo"] == "zona"
    assert resultado["valor_anterior"] == "Nevera"
    assert resultado["valor_nuevo"] == "Frío intenso"
    assert resultado["registros"] == 3

    with bd_fabrica() as sesion:
        reactivos = {
            reactivo.id: reactivo
            for reactivo in sesion.scalars(select(Reactivo)).all()
        }
        for id_afectado in (id_nevera_1, id_nevera_2, id_nevera_grafia):
            assert reactivos[id_afectado].zona == "Frío intenso"
        assert reactivos[id_estantes].zona == "Estantes"

        # Solo cambia el campo del catálogo: el resto de datos queda intacto.
        intacto = reactivos[id_nevera_1]
        assert intacto.ubicacion == "Nevera"
        assert intacto.categoria == "Ácidos"
        assert intacto.cantidad == 2.5
        assert intacto.unidad == "ml"
        assert intacto.concentracion_valor == 1.0
        assert intacto.concentracion_unidad == "M"
        assert intacto.recipiente == "Frasco"
        assert intacto.nfpa_especifico == "OX"
        assert intacto.nro_envases == 3
        assert intacto.stock_minimo == 0.5

        entradas = sesion.scalars(
            select(HistorialCambio).order_by(HistorialCambio.id)
        ).all()
        assert len(entradas) == 1
        entrada = entradas[0]
        assert entrada.fecha_hora == OTRA_FECHA
        assert entrada.responsable == "Ana Pérez"
        assert entrada.tipo_accion == "edición de catálogo"
        assert entrada.tipo_registro == "catálogo"
        assert entrada.nombre_registro == "Zona: Nevera"
        assert entrada.impacto == (
            "Valor anterior: «Nevera» · Valor nuevo: «Frío intenso» · "
            "3 reactivos actualizados"
        )


def test_renombrar_categoria_biblioteca_actualiza_entidad_y_bitacora(bd) -> None:
    bd_fabrica, ruta = bd
    _sembrar_biblioteca(bd_fabrica, categoria="Biología celular", titulo="Libro A")
    _sembrar_biblioteca(bd_fabrica, categoria="Biología celular", titulo="Libro B")
    _sembrar_biblioteca(bd_fabrica, categoria="Física", titulo="Libro C")

    motor = crear_motor(ruta)
    try:
        resultado = escritura.renombrar_valor_catalogo(
            "categoria_biblioteca",
            "Biología celular",
            "Biología",
            "Beto",
            FECHA,
            motor=motor,
        )
    finally:
        motor.dispose()

    assert resultado["estado"] == "actualizar"
    assert resultado["registros"] == 2

    with bd_fabrica() as sesion:
        titulos = {
            libro.titulo: libro.categoria
            for libro in sesion.scalars(select(MaterialBibliografico)).all()
        }
        assert titulos["Libro A"] == "Biología"
        assert titulos["Libro B"] == "Biología"
        assert titulos["Libro C"] == "Física"
        entrada = sesion.scalars(select(HistorialCambio)).one()
        assert entrada.nombre_registro == "Categoría de material bibliográfico: Biología celular"
        assert entrada.impacto == (
            "Valor anterior: «Biología celular» · Valor nuevo: «Biología» · "
            "2 materiales bibliográficos actualizados"
        )


def test_renombrar_catalogo_es_independiente_entre_los_ocho_catalogos(bd) -> None:
    bd_fabrica, ruta = bd
    _sembrar_reactivo(
        bd_fabrica,
        zona="Nevera",
        ubicacion="Nevera",
        categoria="Común",
        unidad="ml",
        concentracion_unidad="ml",
        nombre="Reactivo",
    )
    _sembrar_biblioteca(bd_fabrica, categoria="Común")

    motor = crear_motor(ruta)
    try:
        # Mismo texto en zona y ubicación: renombrar zona no toca ubicación.
        escritura.renombrar_valor_catalogo(
            "zona", "Nevera", "Almacén", "Ana", FECHA, motor=motor
        )
        # La categoría de Biblioteca no se considera duplicado de la de Reactivos.
        escritura.renombrar_valor_catalogo(
            "categoria_biblioteca", "Común", "Otra", "Ana", FECHA, motor=motor
        )
        # La unidad de cantidad no toca la unidad de concentración ni convierte.
        escritura.renombrar_valor_catalogo(
            "unidad_cantidad", "ml", "mL", "Ana", FECHA, motor=motor
        )
        # Renombrar una categoría de Reactivos al texto que usa Biblioteca es válido.
        escritura.renombrar_valor_catalogo(
            "categoria_reactivo", "Común", "Otra", "Ana", FECHA, motor=motor
        )
    finally:
        motor.dispose()

    with bd_fabrica() as sesion:
        reactivo = sesion.scalars(select(Reactivo)).one()
        assert reactivo.zona == "Almacén"
        assert reactivo.ubicacion == "Nevera"
        assert reactivo.categoria == "Otra"
        assert reactivo.unidad == "mL"
        assert reactivo.concentracion_unidad == "ml"
        libro = sesion.scalars(select(MaterialBibliografico)).one()
        assert libro.categoria == "Otra"
        assert _contar(sesion, HistorialCambio) == 4


def test_renombrar_catalogo_rechaza_duplicado_en_mismo_catalogo_sin_escribir(bd) -> None:
    bd_fabrica, ruta = bd
    id_origen = _sembrar_reactivo(bd_fabrica, zona="Nevera")
    id_destino = _sembrar_reactivo(bd_fabrica, zona="Estantes")

    motor = crear_motor(ruta)
    try:
        with pytest.raises(escritura.ErrorValidacion) as error:
            escritura.renombrar_valor_catalogo(
                "zona", "Nevera", "  ESTANTES  ", "Ana", FECHA, motor=motor
            )
        mensaje = str(error.value)
        assert "ya existe" in mensaje.lower()
        assert "catálogo" in mensaje.lower()
    finally:
        motor.dispose()

    with bd_fabrica() as sesion:
        zonas = {
            reactivo.id: reactivo.zona
            for reactivo in sesion.scalars(select(Reactivo)).all()
        }
        assert zonas[id_origen] == "Nevera"
        assert zonas[id_destino] == "Estantes"
        assert _contar(sesion, HistorialCambio) == 0


def test_renombrar_catalogo_inexistente_rechaza_sin_escribir(bd) -> None:
    bd_fabrica, ruta = bd
    id_reactivo = _sembrar_reactivo(bd_fabrica, zona="Nevera")

    motor = crear_motor(ruta)
    try:
        with pytest.raises(escritura.ErrorValidacion) as error:
            escritura.renombrar_valor_catalogo(
                "zona", "Conductos", "Almacén", "Ana", FECHA, motor=motor
            )
        assert "ya no existe" in str(error.value).lower()
    finally:
        motor.dispose()

    with bd_fabrica() as sesion:
        reactivo = sesion.get(Reactivo, id_reactivo)
        assert reactivo.zona == "Nevera"
        assert _contar(sesion, HistorialCambio) == 0


def test_renombrar_catalogo_rechaza_valor_vacio_y_catalogo_desconocido(bd) -> None:
    bd_fabrica, ruta = bd
    _sembrar_reactivo(bd_fabrica, zona="Nevera")

    motor = crear_motor(ruta)
    try:
        with pytest.raises(escritura.ErrorValidacion) as error:
            escritura.renombrar_valor_catalogo(
                "zona", "Nevera", "   ", "Ana", FECHA, motor=motor
            )
        assert "vacío" in str(error.value).lower()

        with pytest.raises(escritura.ErrorValidacion) as error:
            escritura.renombrar_valor_catalogo(
                "catalogo_inexistente", "Nevera", "Otro", "Ana", FECHA, motor=motor
            )
        assert "catálogo" in str(error.value).lower()

        with pytest.raises(escritura.ErrorValidacion) as error:
            escritura.renombrar_valor_catalogo(
                "zona", "Nevera", "Almacén", "   ", FECHA, motor=motor
            )
        assert "responsable" in str(error.value).lower()
    finally:
        motor.dispose()

    with bd_fabrica() as sesion:
        assert sesion.scalars(select(Reactivo)).one().zona == "Nevera"
        assert _contar(sesion, HistorialCambio) == 0


def test_renombrar_catalogo_correccion_de_grafia_reasigna_y_bitacora(bd) -> None:
    bd_fabrica, ruta = bd
    _sembrar_reactivo(bd_fabrica, zona="nevera", nombre="A")
    _sembrar_reactivo(bd_fabrica, zona="nevera", nombre="B")
    _sembrar_reactivo(bd_fabrica, zona="Nevera", nombre="C")

    motor = crear_motor(ruta)
    try:
        resultado = escritura.renombrar_valor_catalogo(
            "zona", "nevera", "Nevera", "Ana", FECHA, motor=motor
        )
    finally:
        motor.dispose()

    assert resultado["estado"] == "actualizar"
    assert resultado["valor_anterior"] == "nevera"
    assert resultado["valor_nuevo"] == "Nevera"
    assert resultado["registros"] == 3

    with bd_fabrica() as sesion:
        assert {
            reactivo.zona for reactivo in sesion.scalars(select(Reactivo)).all()
        } == {"Nevera"}
        entrada = sesion.scalars(select(HistorialCambio)).one()
        assert entrada.nombre_registro == "Zona: nevera"
        assert entrada.impacto == (
            "Valor anterior: «nevera» · Valor nuevo: «Nevera» · "
            "3 reactivos actualizados"
        )


def test_renombrar_catalogo_a_misma_grafia_representativa_es_sin_cambio(bd) -> None:
    bd_fabrica, ruta = bd
    _sembrar_reactivo(bd_fabrica, zona="Nevera")
    _sembrar_reactivo(bd_fabrica, zona="nevera")

    motor = crear_motor(ruta)
    try:
        resultado = escritura.renombrar_valor_catalogo(
            "zona", "Nevera", "  Nevera  ", "Ana", FECHA, motor=motor
        )
    finally:
        motor.dispose()

    assert resultado["estado"] == "sin_cambio"
    assert resultado["registros"] == 0
    assert resultado["valor_anterior"] == "Nevera"
    assert resultado["valor_nuevo"] == "Nevera"

    with bd_fabrica() as sesion:
        assert {
            reactivo.zona for reactivo in sesion.scalars(select(Reactivo)).all()
        } == {"Nevera", "nevera"}
        assert _contar(sesion, HistorialCambio) == 0


@pytest.mark.parametrize(
    ("clave_catalogo", "campo"),
    [
        ("unidad_concentracion", "concentracion_unidad"),
        ("unidad_cantidad", "unidad"),
    ],
)
def test_renombrar_unidad_a_puro_con_concentracion_numerica_rechaza(
    bd, clave_catalogo: str, campo: str
) -> None:
    bd_fabrica, ruta = bd
    _sembrar_reactivo(bd_fabrica, **{campo: "M", "concentracion_valor": 0.5})
    _sembrar_reactivo(bd_fabrica, **{campo: "M", "concentracion_valor": None})
    _sembrar_reactivo(bd_fabrica, **{campo: "m", "concentracion_valor": 2.0})

    motor = crear_motor(ruta)
    try:
        with pytest.raises(escritura.ErrorValidacion) as error:
            escritura.renombrar_valor_catalogo(
                clave_catalogo, "M", "  pUrO ", "Ana", FECHA, motor=motor
            )
        mensaje = str(error.value)
        assert "Puro" in mensaje
        assert "2" in mensaje
        assert "concentración" in mensaje.lower()
        assert "sin valor" in mensaje.lower()
    finally:
        motor.dispose()

    with bd_fabrica() as sesion:
        assert {
            getattr(reactivo, campo)
            for reactivo in sesion.scalars(select(Reactivo)).all()
        } == {"M", "m"}
        assert _contar(sesion, HistorialCambio) == 0


def test_ciclo_inverso_de_puro_se_rechaza_en_escritura(bd) -> None:
    bd_fabrica, ruta = bd
    id_reactivo = _sembrar_reactivo(
        bd_fabrica,
        zona="Nevera",
        concentracion_unidad="Puro",
        concentracion_valor=None,
    )

    motor = crear_motor(ruta)
    try:
        # 1) Renombrar «Puro» a otro texto es válido.
        escritura.renombrar_valor_catalogo(
            "unidad_concentracion", "Puro", "Solución", "Ana", FECHA, motor=motor
        )
        with bd_fabrica() as sesion:
            reactivo = sesion.get(Reactivo, id_reactivo)
            assert reactivo.concentracion_unidad == "Solución"
            assert reactivo.concentracion_valor is None

        # 2) Añadir cifra numérica por edición normal.
        escritura.editar_reactivo(
            id_reactivo,
            {"concentracion_valor": "2,5"},
            "Ana",
            OTRA_FECHA,
            motor=motor,
        )
        with bd_fabrica() as sesion:
            assert sesion.get(Reactivo, id_reactivo).concentracion_valor == 2.5

        # 3) Volver a «Puro» se rechaza con la misma comprobación.
        with pytest.raises(escritura.ErrorValidacion) as error:
            escritura.renombrar_valor_catalogo(
                "unidad_concentracion", "Solución", "Puro", "Ana", OTRA_FECHA, motor=motor
            )
        assert "1 registro" in str(error.value)
        assert "Puro" in str(error.value)
    finally:
        motor.dispose()

    with bd_fabrica() as sesion:
        reactivo = sesion.get(Reactivo, id_reactivo)
        assert reactivo.concentracion_unidad == "Solución"
        assert reactivo.concentracion_valor == 2.5
        # Solo las dos operaciones válidas generaron bitácora (catálogo y edición).
        assert _contar(sesion, HistorialCambio) == 2


def test_renombrar_unidad_no_convierte_ni_toca_envases_ni_stock(bd) -> None:
    bd_fabrica, ruta = bd
    id_reactivo = _sembrar_reactivo(
        bd_fabrica,
        zona="Nevera",
        cantidad=1500.5,
        unidad="ml",
        concentracion_valor=2.75,
        concentracion_unidad="mg/mL",
        stock_minimo=250.25,
        nro_envases=7,
    )

    motor = crear_motor(ruta)
    try:
        escritura.renombrar_valor_catalogo(
            "unidad_cantidad", "ml", "mL", "Ana", FECHA, motor=motor
        )
        escritura.renombrar_valor_catalogo(
            "unidad_concentracion", "mg/mL", "%", "Ana", OTRA_FECHA, motor=motor
        )
    finally:
        motor.dispose()

    with bd_fabrica() as sesion:
        reactivo = sesion.get(Reactivo, id_reactivo)
        assert reactivo.unidad == "mL"
        assert reactivo.cantidad == 1500.5
        assert reactivo.stock_minimo == 250.25
        assert reactivo.concentracion_unidad == "%"
        assert reactivo.concentracion_valor == 2.75
        assert reactivo.nro_envases == 7


def test_renombrar_catalogo_no_vacia_campos_ni_toca_otros_registros(bd) -> None:
    bd_fabrica, ruta = bd
    id_con_ubicacion = _sembrar_reactivo(
        bd_fabrica, zona="Nevera", ubicacion="Nevera 2", categoria="Bases"
    )
    id_sin_ubicacion = _sembrar_reactivo(
        bd_fabrica, zona="Nevera", ubicacion=None, categoria=None
    )

    motor = crear_motor(ruta)
    try:
        escritura.renombrar_valor_catalogo(
            "zona", "Nevera", "Frío", "Ana", FECHA, motor=motor
        )
    finally:
        motor.dispose()

    with bd_fabrica() as sesion:
        con_ubicacion = sesion.get(Reactivo, id_con_ubicacion)
        sin_ubicacion = sesion.get(Reactivo, id_sin_ubicacion)
        assert con_ubicacion.zona == "Frío"
        assert con_ubicacion.ubicacion == "Nevera 2"
        assert con_ubicacion.categoria == "Bases"
        assert sin_ubicacion.zona == "Frío"
        assert sin_ubicacion.ubicacion is None
        assert sin_ubicacion.categoria is None


def test_fallo_inyectado_en_renombrado_revierte_registros_y_bitacora(bd) -> None:
    bd_fabrica, ruta = bd
    _sembrar_reactivo(bd_fabrica, zona="Nevera", nombre="A")
    _sembrar_reactivo(bd_fabrica, zona="nevera", nombre="B")

    motor = crear_motor(ruta)

    def fallar(_conexion, _cursor, sentencia, _parametros, _contexto, _muchos):
        if sentencia.lstrip().upper().startswith("INSERT INTO HISTORIAL_CAMBIO"):
            raise RuntimeError("fallo inyectado en renombrado")

    event.listen(motor, "before_cursor_execute", fallar)
    try:
        with pytest.raises(RuntimeError, match="fallo inyectado en renombrado"):
            escritura.renombrar_valor_catalogo(
                "zona", "Nevera", "Frío", "Ana", FECHA, motor=motor
            )
    finally:
        event.remove(motor, "before_cursor_execute", fallar)
        motor.dispose()

    with bd_fabrica() as sesion:
        assert {
            reactivo.zona for reactivo in sesion.scalars(select(Reactivo)).all()
        } == {"Nevera", "nevera"}
        assert _contar(sesion, HistorialCambio) == 0


def test_tipos_de_registro_admiten_catalogo_en_bitacora(bd) -> None:
    bd_fabrica, _ = bd
    assert "catálogo" in escritura.TIPOS_REGISTRO
    assert "historial" in escritura.TIPOS_REGISTRO
    assert escritura.TIPOS_REGISTRO == (
        "reactivo",
        "bibliográfico",
        "catálogo",
        "historial",
    )

    with bd_fabrica() as sesion:
        with sesion.begin():
            escritura.registrar_bitacora(
                sesion,
                FECHA,
                "Ana",
                "edición de catálogo",
                "catálogo",
                "Zona: nevera",
                "Valor anterior: «nevera» · Valor nuevo: «Nevera» · 1 reactivo actualizado",
            )
            escritura.registrar_bitacora(
                sesion,
                FECHA,
                "Ana",
                "limpieza de historial",
                "historial",
                "Todas las entradas",
                "1 entrada eliminada del historial",
            )

    with bd_fabrica() as sesion:
        entradas = sesion.scalars(
            select(HistorialCambio).order_by(HistorialCambio.id)
        ).all()
        assert len(entradas) == 2
        assert entradas[0].tipo_accion == "edición de catálogo"
        assert entradas[0].tipo_registro == "catálogo"
        assert entradas[1].tipo_accion == "limpieza de historial"
        assert entradas[1].tipo_registro == "historial"


# --- Spec 007: responsables (RF-28, RF-29, RF-30) ---------------------------


def test_buscar_responsable_devuelve_grafia_vigente_o_none(bd) -> None:
    _, ruta = bd
    motor = crear_motor(ruta)
    try:
        escritura.agregar_responsable("Ana Pérez", FECHA, motor=motor)
        escritura.agregar_responsable("Beto", FECHA, motor=motor)

        assert escritura.buscar_responsable("  ana   PÉREZ ", motor=motor) == "Ana Pérez"
        assert escritura.buscar_responsable("Beto", motor=motor) == "Beto"
        assert escritura.buscar_responsable("Ana", motor=motor) is None
        assert escritura.buscar_responsable("", motor=motor) is None
        assert escritura.buscar_responsable("   ", motor=motor) is None
        assert escritura.buscar_responsable(None, motor=motor) is None
        assert escritura.buscar_responsable(123, motor=motor) is None
        assert escritura.buscar_responsable("Pena", motor=motor) is None
    finally:
        motor.dispose()


def test_renombrar_responsable_actualiza_tabla_y_no_reescribe_bitacora(bd) -> None:
    bd_fabrica, ruta = bd
    _sembrar_bitacora(bd_fabrica, "Ana Pérez")
    _sembrar_bitacora(bd_fabrica, "Ana Pérez", tipo_accion="edición")

    motor = crear_motor(ruta)
    try:
        escritura.agregar_responsable("Ana Pérez", FECHA, motor=motor)
        resultado = escritura.renombrar_responsable(
            "Ana Pérez", "  Ana   Gómez ", FECHA, motor=motor
        )
    finally:
        motor.dispose()

    assert resultado == "Ana Gómez"

    with bd_fabrica() as sesion:
        assert sesion.scalars(select(Responsable.nombre)).all() == ["Ana Gómez"]
        entradas = sesion.scalars(
            select(HistorialCambio).order_by(HistorialCambio.id)
        ).all()
        # Las entradas históricas conservan el nombre anterior y no hay entrada nueva.
        assert len(entradas) == 2
        assert [entrada.responsable for entrada in entradas] == [
            "Ana Pérez",
            "Ana Pérez",
        ]


def test_renombrar_responsable_misma_identidad_no_escribe_ni_bitacora(bd) -> None:
    bd_fabrica, ruta = bd
    motor = crear_motor(ruta)
    try:
        escritura.agregar_responsable("Ana Pérez", FECHA, motor=motor)
        resultado = escritura.renombrar_responsable(
            "ana pérez", "  ana   PÉREZ  ", OTRA_FECHA, motor=motor
        )
    finally:
        motor.dispose()

    assert resultado is None

    with bd_fabrica() as sesion:
        assert sesion.scalars(select(Responsable.nombre)).all() == ["Ana Pérez"]
        assert _contar(sesion, HistorialCambio) == 0


def test_renombrar_responsable_rechaza_duplicado_sin_fusionar(bd) -> None:
    bd_fabrica, ruta = bd
    motor = crear_motor(ruta)
    try:
        escritura.agregar_responsable("Ana Pérez", FECHA, motor=motor)
        escritura.agregar_responsable("Beto", FECHA, motor=motor)
        with pytest.raises(escritura.ErrorResponsableDuplicado) as error:
            escritura.renombrar_responsable(
                "Ana Pérez", "  BETO ", FECHA, motor=motor
            )
        mensaje = str(error.value)
        assert "responsable" in mensaje.lower()
        assert "existe" in mensaje.lower()
    finally:
        motor.dispose()

    with bd_fabrica() as sesion:
        assert set(sesion.scalars(select(Responsable.nombre)).all()) == {
            "Ana Pérez",
            "Beto",
        }
        assert _contar(sesion, Responsable) == 2
        assert _contar(sesion, HistorialCambio) == 0


@pytest.mark.parametrize(
    ("nombre_nuevo", "fragmento"),
    [
        ("", "vacío"),
        ("   ", "vacío"),
        ("a" * 61, "60"),
    ],
)
def test_renombrar_responsable_valida_nombre_sin_escribir(
    bd, nombre_nuevo: str, fragmento: str
) -> None:
    bd_fabrica, ruta = bd
    motor = crear_motor(ruta)
    try:
        escritura.agregar_responsable("Ana Pérez", FECHA, motor=motor)
        with pytest.raises(ValueError) as error:
            escritura.renombrar_responsable(
                "Ana Pérez", nombre_nuevo, FECHA, motor=motor
            )
        assert "responsable" in str(error.value).lower()
        assert fragmento in str(error.value).lower()
    finally:
        motor.dispose()

    with bd_fabrica() as sesion:
        assert sesion.scalars(select(Responsable.nombre)).all() == ["Ana Pérez"]
        assert _contar(sesion, HistorialCambio) == 0


def test_renombrar_responsable_inexistente_rechaza_sin_escribir(bd) -> None:
    bd_fabrica, ruta = bd
    motor = crear_motor(ruta)
    try:
        escritura.agregar_responsable("Ana Pérez", FECHA, motor=motor)
        with pytest.raises(escritura.ErrorNoEncontrado) as error:
            escritura.renombrar_responsable(
                "Nadie", "Alguien", FECHA, motor=motor
            )
        assert "responsable" in str(error.value).lower()
        assert "existe" in str(error.value).lower()
    finally:
        motor.dispose()

    with bd_fabrica() as sesion:
        assert sesion.scalars(select(Responsable.nombre)).all() == ["Ana Pérez"]


def test_eliminar_responsable_elimina_fila_sin_tocar_bitacora(bd) -> None:
    bd_fabrica, ruta = bd
    _sembrar_bitacora(bd_fabrica, "Ana Pérez")
    _sembrar_bitacora(bd_fabrica, "Beto")

    motor = crear_motor(ruta)
    try:
        escritura.agregar_responsable("Ana Pérez", FECHA, motor=motor)
        eliminado = escritura.eliminar_responsable(
            "  ana   PÉREZ ", FECHA, motor=motor
        )
    finally:
        motor.dispose()

    assert eliminado == "Ana Pérez"

    with bd_fabrica() as sesion:
        assert _contar(sesion, Responsable) == 0
        entradas = sesion.scalars(
            select(HistorialCambio).order_by(HistorialCambio.id)
        ).all()
        assert [entrada.responsable for entrada in entradas] == [
            "Ana Pérez",
            "Beto",
        ]


def test_eliminar_responsable_inexistente_rechaza_sin_escribir(bd) -> None:
    bd_fabrica, ruta = bd
    motor = crear_motor(ruta)
    try:
        escritura.agregar_responsable("Ana Pérez", FECHA, motor=motor)
        with pytest.raises(escritura.ErrorNoEncontrado) as error:
            escritura.eliminar_responsable("Nadie", FECHA, motor=motor)
        assert "responsable" in str(error.value).lower()
        assert "existe" in str(error.value).lower()
    finally:
        motor.dispose()

    with bd_fabrica() as sesion:
        assert sesion.scalars(select(Responsable.nombre)).all() == ["Ana Pérez"]


def test_contar_entradas_responsable_por_identidad_solo_lectura(bd) -> None:
    bd_fabrica, ruta = bd
    _sembrar_bitacora(bd_fabrica, "Ana Pérez")
    _sembrar_bitacora(bd_fabrica, "Ana Pérez")
    _sembrar_bitacora(bd_fabrica, "ana pérez")
    _sembrar_bitacora(bd_fabrica, "Beto")

    motor = crear_motor(ruta)
    try:
        assert (
            escritura.contar_entradas_responsable("  ANA   PÉREZ ", motor=motor) == 3
        )
        assert escritura.contar_entradas_responsable("Beto", motor=motor) == 1
        assert escritura.contar_entradas_responsable("Nadie", motor=motor) == 0
        assert escritura.contar_entradas_responsable("", motor=motor) == 0
        assert escritura.contar_entradas_responsable(None, motor=motor) == 0
    finally:
        motor.dispose()

    with bd_fabrica() as sesion:
        assert _contar(sesion, HistorialCambio) == 4


# --- Spec 008: limpieza total del historial (RF-12, RF-13, RF-15 a RF-18, RNF-8) ---


def test_limpiar_historial_vacia_todo_y_deja_solo_la_entrada_de_limpieza(bd) -> None:
    bd_fabrica, ruta = bd
    _sembrar_bitacora(bd_fabrica, "Ana Pérez")
    _sembrar_bitacora(bd_fabrica, "Beto", tipo_accion="edición")
    _sembrar_bitacora(
        bd_fabrica,
        "Ana Pérez",
        tipo_accion="importación",
        tipo_registro=None,
        nombre_registro=None,
    )

    motor = crear_motor(ruta)
    try:
        resultado = escritura.limpiar_historial("Ana Pérez", OTRA_FECHA, motor=motor)
    finally:
        motor.dispose()

    assert resultado == {"estado": LIMPIEZA_PROCEDER, "total": 3}

    with bd_fabrica() as sesion:
        entradas = sesion.scalars(
            select(HistorialCambio).order_by(HistorialCambio.id)
        ).all()
        assert len(entradas) == 1
        entrada = entradas[0]
        assert entrada.fecha_hora == OTRA_FECHA
        assert entrada.responsable == "Ana Pérez"
        assert entrada.tipo_accion == "limpieza de historial"
        assert entrada.tipo_registro == "historial"
        assert entrada.nombre_registro == "Todas las entradas"
        assert entrada.impacto == "3 entradas eliminadas del historial"


def test_limpiar_historial_con_una_entrada_usa_el_singular(bd) -> None:
    bd_fabrica, ruta = bd
    _sembrar_bitacora(bd_fabrica, "Beto")

    motor = crear_motor(ruta)
    try:
        resultado = escritura.limpiar_historial("Ana", OTRA_FECHA, motor=motor)
    finally:
        motor.dispose()

    assert resultado == {"estado": LIMPIEZA_PROCEDER, "total": 1}

    with bd_fabrica() as sesion:
        entrada = sesion.scalars(select(HistorialCambio)).one()
        assert entrada.impacto == "1 entrada eliminada del historial"
        assert entrada.tipo_accion == "limpieza de historial"
        assert entrada.responsable == "Ana"


def test_limpiar_historial_no_toca_inventario_ni_responsables(bd) -> None:
    bd_fabrica, ruta = bd
    id_reactivo = _sembrar_reactivo(bd_fabrica, zona="Nevera", nombre="Reactivo")
    id_libro = _sembrar_biblioteca(bd_fabrica, titulo="Libro")
    with bd_fabrica() as sesion:
        with sesion.begin():
            sesion.add(Responsable(nombre="Ana Pérez"))
    _sembrar_bitacora(bd_fabrica, "Ana Pérez")
    _sembrar_bitacora(bd_fabrica, "Beto")

    motor = crear_motor(ruta)
    try:
        resultado = escritura.limpiar_historial("Ana Pérez", FECHA, motor=motor)
    finally:
        motor.dispose()

    assert resultado == {"estado": LIMPIEZA_PROCEDER, "total": 2}

    with bd_fabrica() as sesion:
        reactivo = sesion.get(Reactivo, id_reactivo)
        libro = sesion.get(MaterialBibliografico, id_libro)
        assert reactivo is not None and reactivo.nombre == "Reactivo"
        assert libro is not None and libro.titulo == "Libro"
        assert sesion.scalars(select(Responsable.nombre)).all() == ["Ana Pérez"]
        assert _contar(sesion, HistorialCambio) == 1


def test_limpiar_historial_con_conteo_esperado_coincidente_procede(bd) -> None:
    bd_fabrica, ruta = bd
    _sembrar_bitacora(bd_fabrica, "Ana")
    _sembrar_bitacora(bd_fabrica, "Beto")

    motor = crear_motor(ruta)
    try:
        resultado = escritura.limpiar_historial(
            "Ana", OTRA_FECHA, conteo_esperado=2, motor=motor
        )
    finally:
        motor.dispose()

    assert resultado == {"estado": LIMPIEZA_PROCEDER, "total": 2}

    with bd_fabrica() as sesion:
        entrada = sesion.scalars(select(HistorialCambio)).one()
        assert entrada.tipo_accion == "limpieza de historial"
        assert entrada.impacto == "2 entradas eliminadas del historial"


def test_limpiar_historial_con_conteo_esperado_distinto_no_borra_ni_escribe(bd) -> None:
    bd_fabrica, ruta = bd
    _sembrar_bitacora(bd_fabrica, "Ana")
    _sembrar_bitacora(bd_fabrica, "Beto")
    _sembrar_bitacora(bd_fabrica, "Carla")

    motor = crear_motor(ruta)
    try:
        resultado = escritura.limpiar_historial(
            "Ana", OTRA_FECHA, conteo_esperado=2, motor=motor
        )
    finally:
        motor.dispose()

    assert resultado == {"estado": LIMPIEZA_CAMBIO, "total": 3}

    with bd_fabrica() as sesion:
        entradas = sesion.scalars(
            select(HistorialCambio).order_by(HistorialCambio.id)
        ).all()
        assert [entrada.responsable for entrada in entradas] == [
            "Ana",
            "Beto",
            "Carla",
        ]
        assert all(entrada.tipo_accion != "limpieza de historial" for entrada in entradas)


@pytest.mark.parametrize("conteo_esperado", [None, 0])
def test_limpiar_historial_vacio_no_escribe_ni_genera_entrada(
    bd, conteo_esperado: int | None
) -> None:
    bd_fabrica, ruta = bd

    motor = crear_motor(ruta)
    try:
        resultado = escritura.limpiar_historial(
            "Ana", FECHA, conteo_esperado=conteo_esperado, motor=motor
        )
    finally:
        motor.dispose()

    assert resultado == {"estado": LIMPIEZA_VACIO, "total": 0}

    with bd_fabrica() as sesion:
        assert _contar(sesion, HistorialCambio) == 0


def test_fallo_inyectado_en_limpieza_revierte_todo(bd) -> None:
    bd_fabrica, ruta = bd
    _sembrar_bitacora(bd_fabrica, "Ana")
    _sembrar_bitacora(bd_fabrica, "Beto")

    motor = crear_motor(ruta)

    def fallar(_conexion, _cursor, sentencia, _parametros, _contexto, _muchos):
        if sentencia.lstrip().upper().startswith("INSERT INTO HISTORIAL_CAMBIO"):
            raise RuntimeError("fallo inyectado en limpieza")

    event.listen(motor, "before_cursor_execute", fallar)
    try:
        with pytest.raises(RuntimeError, match="fallo inyectado en limpieza"):
            escritura.limpiar_historial("Ana", OTRA_FECHA, motor=motor)
    finally:
        event.remove(motor, "before_cursor_execute", fallar)
        motor.dispose()

    with bd_fabrica() as sesion:
        entradas = sesion.scalars(
            select(HistorialCambio).order_by(HistorialCambio.id)
        ).all()
        assert [entrada.responsable for entrada in entradas] == ["Ana", "Beto"]
        assert all(entrada.tipo_accion != "limpieza de historial" for entrada in entradas)


@pytest.mark.parametrize("responsable", ["", "   ", None, 123])
def test_limpiar_historial_sin_responsable_no_escribe(bd, responsable) -> None:
    bd_fabrica, ruta = bd
    _sembrar_bitacora(bd_fabrica, "Ana")

    motor = crear_motor(ruta)
    try:
        with pytest.raises(escritura.ErrorValidacion) as error:
            escritura.limpiar_historial(responsable, FECHA, motor=motor)
        assert "responsable" in str(error.value).lower()
    finally:
        motor.dispose()

    with bd_fabrica() as sesion:
        entradas = sesion.scalars(select(HistorialCambio)).all()
        assert len(entradas) == 1
        assert entradas[0].tipo_accion == "creación"


def test_segunda_limpieza_consecutiva_borra_tambien_la_entrada_anterior(bd) -> None:
    bd_fabrica, ruta = bd
    _sembrar_bitacora(bd_fabrica, "Ana")
    _sembrar_bitacora(bd_fabrica, "Beto")

    motor = crear_motor(ruta)
    try:
        primera = escritura.limpiar_historial("Ana", FECHA, motor=motor)
        segunda = escritura.limpiar_historial("Beto", OTRA_FECHA, motor=motor)
    finally:
        motor.dispose()

    assert primera == {"estado": LIMPIEZA_PROCEDER, "total": 2}
    assert segunda == {"estado": LIMPIEZA_PROCEDER, "total": 1}

    with bd_fabrica() as sesion:
        entrada = sesion.scalars(select(HistorialCambio)).one()
        assert entrada.fecha_hora == OTRA_FECHA
        assert entrada.responsable == "Beto"
        assert entrada.tipo_accion == "limpieza de historial"
        assert entrada.tipo_registro == "historial"
        assert entrada.nombre_registro == "Todas las entradas"
        assert entrada.impacto == "1 entrada eliminada del historial"
