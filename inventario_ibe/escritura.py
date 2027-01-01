"""Escrituras transaccionales del inventario (RF-2, RF-5, RF-8, RF-14 a RF-17).

Único módulo de escritura de la aplicación: las altas de responsables y la
bitácora se confirman aquí con `commit`; el resto de módulos que consultan
(`consulta.datos`) no escriben ni confirman transacciones. Todas las sesiones
usan el motor SQLite en modo WAL de `inventario_ibe.db`.
"""

from __future__ import annotations

from collections.abc import Mapping
from datetime import datetime
from typing import Any

from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from inventario_ibe import db
from inventario_ibe.consulta.normalizacion import clave_orden
from inventario_ibe.gestion import consumo
from inventario_ibe.gestion.bitacora import (
    LIMPIEZA_CAMBIO,
    LIMPIEZA_PROCEDER,
    LIMPIEZA_VACIO,
    TIPOS_ACCION,
    datos_entrada_catalogo,
    datos_entrada_limpieza,
    evaluar_limpieza_historial,
    impacto_creacion,
    impacto_descuento,
    impacto_edicion,
    impacto_eliminacion,
    impacto_importacion,
    instantanea,
)
from inventario_ibe.gestion.catalogos import (
    RENOMBRADO_ACTUALIZAR,
    RENOMBRADO_INEXISTENTE,
    RENOMBRADO_RECHAZADO_DUPLICADO,
    RENOMBRADO_RECHAZADO_PURO,
    RENOMBRADO_RECHAZADO_VACIO,
    definicion_catalogo,
    evaluar_renombrado,
)
from inventario_ibe.gestion.duplicados import (
    TIPO_BIBLIOTECA,
    TIPO_REACTIVO,
    tipo_registro,
)
from inventario_ibe.gestion.importacion import (
    RESULTADO_ABORTADA,
    RESULTADO_CANCELADA,
    RESULTADO_CONFIRMADA,
)
from inventario_ibe.gestion.responsables import (
    LONGITUD_MAXIMA_RESPONSABLE,
    LONGITUD_MINIMA_RESPONSABLE,
    ErrorNombreResponsable,
    ErrorNombreResponsableDuplicado,
    clave_responsable,
    normalizar_nombre_responsable,
    validar_nombre_responsable,
)
from inventario_ibe.gestion.validacion import validar_biblioteca, validar_reactivo
from inventario_ibe.ingesta.limpieza import (
    normalizar_estado_fisico,
    parsear_envases,
)
from inventario_ibe.ingesta.texto import parsear_numero_simple
from inventario_ibe.models import (
    ESTADO_PRESTAMO_DISPONIBLE,
    HistorialCambio,
    MaterialBibliografico,
    Reactivo,
    Responsable,
)

#: Tipos de registro admitidos en una entrada de bitácora (RF-5; spec 007: RF-12;
#: spec 008: RF-12).
TIPOS_REGISTRO: tuple[str, ...] = (
    "reactivo",
    "bibliográfico",
    "catálogo",
    "historial",
)

#: Estados de la evaluación pura que rechazan el renombrado sin escribir (RF-9, RF-10, RF-13).
_ESTADOS_RENOMBRADO_RECHAZO: frozenset[str] = frozenset(
    {
        RENOMBRADO_INEXISTENTE,
        RENOMBRADO_RECHAZADO_VACIO,
        RENOMBRADO_RECHAZADO_DUPLICADO,
        RENOMBRADO_RECHAZADO_PURO,
    }
)

#: Mensaje en español cuando una escritura no tiene responsable activo (RF-4).
MENSAJE_RESPONSABLE_REQUERIDO = (
    "Selecciona un responsable para realizar cambios."
)

#: Campos normalizados de Reactivo (sin `id`) en orden del modelo.
CAMPOS_REACTIVO: tuple[str, ...] = (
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
    "stock_minimo",
)

#: Campos normalizados de MaterialBibliografico (sin `id`).
CAMPOS_BIBLIOGRAFIA: tuple[str, ...] = (
    "titulo",
    "autor",
    "categoria",
    "codigo",
    "estado_prestamo",
)

#: Campos de Biblioteca editables desde el formulario; el préstamo queda fuera (RF-11).
_CAMPOS_BIBLIOGRAFIA_EDITABLES: tuple[str, ...] = (
    "titulo",
    "autor",
    "categoria",
    "codigo",
)


class ErrorEscritura(ValueError):
    """Error de escritura con un mensaje legible en español."""


class ErrorValidacion(ErrorEscritura):
    """Valor de entrada rechazado por las reglas de dominio, sin escribir nada."""


class ErrorResponsableDuplicado(ErrorEscritura):
    """Nombre de responsable ya existente en la tabla compartida (RF-2)."""


class ErrorNoEncontrado(ErrorEscritura):
    """El registro indicado no existe en el inventario."""


class ErrorValidacionCampos(ErrorValidacion):
    """Errores de formulario por campo en español, sin haber escrito nada (RF-12, RF-13)."""

    def __init__(self, errores: Mapping[str, str]) -> None:
        self.errores: dict[str, str] = dict(errores)
        detalle = "; ".join(
            f"{campo}: {mensaje}" for campo, mensaje in self.errores.items()
        )
        super().__init__(f"Revisa los campos del formulario: {detalle}")


def _fabrica(motor=None):
    """Fábrica de sesiones con el motor indicado; sin motor usa la compartida."""
    if motor is None:
        return db.fabrica_sesiones()
    return db.fabrica_sesiones(motor)


def _normalizar_nombre_escritura(nombre: object) -> str:
    """Valida y normaliza el nombre con la lógica pura, en español (RF-28)."""
    try:
        return normalizar_nombre_responsable(nombre)
    except ErrorNombreResponsable as error:
        raise ErrorValidacion(str(error)) from error


def _validar_nombre_escritura(
    nombre: object,
    existentes,
    nombre_actual: str | None = None,
) -> str:
    """Valida el nombre contra la tabla y traduce el error puro (RF-28)."""
    try:
        return validar_nombre_responsable(nombre, existentes, nombre_actual)
    except ErrorNombreResponsableDuplicado as error:
        raise ErrorResponsableDuplicado(str(error)) from error
    except ErrorNombreResponsable as error:
        raise ErrorValidacion(str(error)) from error


def agregar_responsable(
    nombre: str,
    hoy: datetime | None = None,
    *,
    motor=None,
) -> str:
    """Incorpora un responsable nuevo a la tabla compartida y devuelve su nombre (RF-2).

    Valida que el nombre normalizado tenga entre 1 y 60 caracteres y que no exista
    otro igual sin distinguir mayúsculas ni espacios. Si una validación falla, no
    se escribe nada y se lanza un `ValueError` con mensaje en español. `hoy` se
    acepta por uniformidad de firma, pero agregar un responsable no genera entrada
    de bitácora: RF-5 solo registra movimientos del inventario.
    """
    normalizado = _normalizar_nombre_escritura(nombre)

    with _fabrica(motor)() as sesion:
        existentes = sesion.scalars(select(Responsable.nombre)).all()
        normalizado = _validar_nombre_escritura(normalizado, existentes)
        sesion.add(Responsable(nombre=normalizado))
        try:
            sesion.commit()
        except IntegrityError as error:
            sesion.rollback()
            raise ErrorResponsableDuplicado(
                "Ya existe un responsable con ese nombre."
            ) from error
        except BaseException:
            sesion.rollback()
            raise
    return normalizado


def listar_responsables(
    sesion: Session | None = None,
    *,
    motor=None,
) -> list[str]:
    """Devuelve los nombres de responsables conocidos en orden alfabético (RF-1, RF-2).

    Si se proporciona `sesion`, se lee de ella sin escribir; si no, se abre una
    sesión de solo lectura de la tabla compartida con el motor indicado.
    """
    if sesion is not None:
        nombres = list(sesion.scalars(select(Responsable.nombre)).all())
    else:
        with _fabrica(motor)() as sesion_propia:
            nombres = list(sesion_propia.scalars(select(Responsable.nombre)).all())
    return sorted(nombres, key=lambda nombre: (clave_orden(nombre), nombre))


def buscar_responsable(nombre: object, *, motor=None) -> str | None:
    """Devuelve la grafía vigente del responsable que coincide o `None` (RF-29).

    Compara espacios normalizados y sin distinguir mayúsculas, conservando las
    tildes. Es una lectura sin escritura ni confirmación.
    """
    if not isinstance(nombre, str):
        return None
    clave = clave_responsable(nombre)
    if not clave:
        return None
    with _fabrica(motor)() as sesion:
        nombres = list(
            sesion.scalars(select(Responsable.nombre).order_by(Responsable.id)).all()
        )
    for existente in nombres:
        if clave_responsable(existente) == clave:
            return existente
    return None


def renombrar_responsable(
    nombre_actual: object,
    nombre_nuevo: object,
    hoy: datetime | None = None,
    *,
    motor=None,
) -> str | None:
    """Renombra un responsable de la tabla compartida sin reescribir la bitácora (RF-28).

    Valida el nombre nuevo con la lógica pura (1–60 caracteres, sin duplicados que
    ignoren mayúsculas ni espacios y sin fusionar responsables). Si coincide en
    identidad con el nombre actual, no escribe y devuelve `None`. Si actualiza la
    tabla, devuelve el nombre nuevo normalizado. `hoy` se acepta por uniformidad
    de firma, pero el renombrado no genera entrada de bitácora.
    """
    del hoy  # El renombrado de responsable no registra movimientos.
    if not isinstance(nombre_actual, str):
        raise ErrorNoEncontrado("El responsable indicado no existe.")
    clave_actual = clave_responsable(nombre_actual)
    if not clave_actual:
        raise ErrorNoEncontrado("El responsable indicado no existe.")

    with _fabrica(motor)() as sesion:
        filas = list(
            sesion.scalars(select(Responsable).order_by(Responsable.id)).all()
        )
        actual = next(
            (
                fila
                for fila in filas
                if clave_responsable(fila.nombre) == clave_actual
            ),
            None,
        )
        if actual is None:
            raise ErrorNoEncontrado("El responsable indicado no existe.")
        nuevo_normalizado = _validar_nombre_escritura(
            nombre_nuevo, [fila.nombre for fila in filas], actual.nombre
        )
        if clave_responsable(nuevo_normalizado) == clave_actual:
            return None
        actual.nombre = nuevo_normalizado
        try:
            sesion.commit()
        except IntegrityError as error:
            sesion.rollback()
            raise ErrorResponsableDuplicado(
                "Ya existe un responsable con ese nombre."
            ) from error
        except BaseException:
            sesion.rollback()
            raise
    return nuevo_normalizado


def eliminar_responsable(
    nombre: object,
    hoy: datetime | None = None,
    *,
    motor=None,
) -> str:
    """Elimina un responsable de la tabla compartida sin tocar la bitácora (RF-30).

    Rechaza con `ErrorNoEncontrado` si el responsable no existe. Devuelve la
    grafía vigente eliminada. Las entradas históricas de la bitácora conservan el
    nombre con el que se escribieron y la operación no genera entrada nueva.
    `hoy` se acepta por uniformidad de firma y no se usa.
    """
    del hoy
    if not isinstance(nombre, str):
        raise ErrorNoEncontrado("El responsable indicado no existe.")
    clave = clave_responsable(nombre)
    if not clave:
        raise ErrorNoEncontrado("El responsable indicado no existe.")

    with _fabrica(motor)() as sesion:
        fila = next(
            (
                candidata
                for candidata in sesion.scalars(
                    select(Responsable).order_by(Responsable.id)
                ).all()
                if clave_responsable(candidata.nombre) == clave
            ),
            None,
        )
        if fila is None:
            raise ErrorNoEncontrado("El responsable indicado no existe.")
        eliminado = fila.nombre
        sesion.delete(fila)
        try:
            sesion.commit()
        except BaseException:
            sesion.rollback()
            raise
    return eliminado


def contar_entradas_responsable(nombre: object, *, motor=None) -> int:
    """Cuenta entradas de bitácora que conservan el nombre del responsable (RF-30).

    La comparación usa la identidad normalizada (espacios y mayúsculas), es de
    solo lectura y no modifica ni reescribe la bitácora.
    """
    if not isinstance(nombre, str):
        return 0
    clave = clave_responsable(nombre)
    if not clave:
        return 0
    with _fabrica(motor)() as sesion:
        responsables_historial = list(
            sesion.scalars(select(HistorialCambio.responsable)).all()
        )
    return sum(
        1
        for responsable in responsables_historial
        if clave_responsable(responsable) == clave
    )


def renombrar_valor_catalogo(
    clave_catalogo: str,
    valor_origen: object,
    valor_nuevo: object,
    responsable: str,
    hoy: datetime,
    *,
    motor=None,
) -> dict[str, object]:
    """Renombra un valor de catálogo y bitacora el cambio en la misma transacción (RF-9 a RF-14).

    Evalúa el renombrado con la lógica pura `catalogos.evaluar_renombrado`; si la
    evaluación rechaza (valor vacío, duplicado en el mismo catálogo, destino
    «Puro» con concentración numérica o valor de origen inexistente), lanza
    `ErrorValidacion` en español sin modificar registros ni bitácora. Si no hay
    cambio, devuelve el resumen sin escribir ni generar entrada. Si procede,
    actualiza solo el campo del catálogo en todos los registros afectados y
    registra una única entrada con los campos de RF-12, confirmando todo junto o
    revirtiendo todo ante cualquier fallo. No convierte cantidades,
    concentraciones ni stock mínimo y no toca `nro_envases`.
    """
    responsable_valido = _validar_responsable_escritura(responsable)
    definicion = definicion_catalogo(clave_catalogo)
    if definicion is None:
        raise ErrorValidacion(f"El catálogo «{clave_catalogo}» no existe.")
    if definicion.tipo_registro == "reactivo":
        modelo = Reactivo
    elif definicion.tipo_registro == "bibliográfico":
        modelo = MaterialBibliografico
    else:
        raise ErrorValidacion(
            f"El catálogo «{clave_catalogo}» no tiene un tipo de registro válido."
        )

    with _fabrica(motor)() as sesion:
        with sesion.begin():
            registros = list(
                sesion.scalars(select(modelo).order_by(modelo.id)).all()
            )
            resultado = evaluar_renombrado(
                registros, definicion, valor_origen, valor_nuevo
            )
            if resultado.estado in _ESTADOS_RENOMBRADO_RECHAZO:
                raise ErrorValidacion(
                    resultado.mensaje
                    or "No se puede renombrar el valor del catálogo."
                )
            resumen: dict[str, object] = {
                "estado": resultado.estado,
                "clave_catalogo": definicion.clave,
                "valor_anterior": resultado.valor_origen,
                "valor_nuevo": resultado.valor_nuevo,
                "registros": (
                    resultado.registros_afectados
                    if resultado.estado == RENOMBRADO_ACTUALIZAR
                    else 0
                ),
            }
            if resultado.estado != RENOMBRADO_ACTUALIZAR:
                return resumen
            nuevo_valor = resultado.valor_nuevo
            if nuevo_valor is None:
                raise ErrorValidacion("El valor nuevo del catálogo no es válido.")
            por_id = {registro.id: registro for registro in registros}
            for id_afectado in resultado.ids_afectados:
                registro = por_id.get(id_afectado)
                if registro is not None:
                    setattr(registro, definicion.campo, nuevo_valor)
            sesion.flush()
            datos = datos_entrada_catalogo(
                definicion,
                resultado.valor_origen,
                nuevo_valor,
                resultado.registros_afectados,
            )
            registrar_bitacora(
                sesion,
                hoy,
                responsable_valido,
                datos["tipo_accion"],
                datos["tipo_registro"],
                datos["nombre_registro"],
                datos["impacto"],
            )
            return resumen


def registrar_bitacora(
    sesion: Session,
    hoy: datetime,
    responsable: str,
    tipo_accion: str,
    tipo_registro: str | None,
    nombre_registro: str | None,
    impacto: str,
) -> HistorialCambio:
    """Agrega una entrada de bitácora a la transacción abierta (RF-5, RF-8).

    No confirma la transacción: el llamador debe hacerlo en el mismo `commit` que
    el cambio del inventario, de modo que el movimiento y su rastro se guarden o
    se reviertan juntos. Esta función únicamente agrega entradas nuevas; el
    vaciado total confirmado de la bitácora (spec 008, RF-13) vive en
    `limpiar_historial`.
    """
    if tipo_accion not in TIPOS_ACCION:
        raise ErrorValidacion(
            f"Tipo de acción no válido: «{tipo_accion}». "
            f"Se admite: {', '.join(TIPOS_ACCION)}."
        )
    if tipo_registro is not None and tipo_registro not in TIPOS_REGISTRO:
        raise ErrorValidacion(
            f"Tipo de registro no válido: «{tipo_registro}». "
            f"Se admite: {', '.join(TIPOS_REGISTRO)} o ausencia."
        )
    entrada = HistorialCambio(
        fecha_hora=hoy,
        responsable=responsable,
        tipo_accion=tipo_accion,
        tipo_registro=tipo_registro,
        nombre_registro=nombre_registro,
        impacto=impacto,
    )
    sesion.add(entrada)
    return entrada


def limpiar_historial(
    responsable: str,
    hoy: datetime,
    *,
    conteo_esperado: int | None = None,
    motor=None,
) -> dict[str, object]:
    """Vacía toda la bitácora y registra la entrada de la limpieza (RF-12, RF-13).

    Es la única excepción acotada al principio de bitácora de solo anexar: borra
    todas las entradas existentes, de cualquier tipo de acción, tipo de registro,
    fecha o responsable, en una única transacción y, si procede, registra una
    entrada nueva con el responsable, tipo de acción «limpieza de historial»,
    tipo de registro «historial», nombre de registro «Todas las entradas» e
    impacto con el número real de entradas eliminadas. El `DELETE` toma el
    bloqueo de escritura antes de contar y su `rowcount` es el conteo atómico;
    si la bitácora ya está vacía o el total no coincide con `conteo_esperado`,
    se revierte sin borrar ni escribir nada. Devuelve `{"estado", "total"}`.
    """
    responsable_valido = _validar_responsable_escritura(responsable)

    with _fabrica(motor)() as sesion:
        try:
            resultado_delete = sesion.execute(delete(HistorialCambio))
            total = resultado_delete.rowcount or 0
            decision = evaluar_limpieza_historial(total, conteo_esperado)
            if decision.estado == LIMPIEZA_VACIO:
                sesion.rollback()
                return {"estado": LIMPIEZA_VACIO, "total": 0}
            if decision.estado == LIMPIEZA_CAMBIO:
                sesion.rollback()
                return {"estado": LIMPIEZA_CAMBIO, "total": total}
            datos = datos_entrada_limpieza(total)
            registrar_bitacora(
                sesion,
                hoy,
                responsable_valido,
                datos["tipo_accion"],
                datos["tipo_registro"],
                datos["nombre_registro"],
                datos["impacto"],
            )
            sesion.commit()
            return {"estado": LIMPIEZA_PROCEDER, "total": total}
        except BaseException:
            sesion.rollback()
            raise


def _es_vacio(valor: object) -> bool:
    """Considera ausente `None`, texto vacío o solo espacios."""
    if valor is None:
        return True
    if isinstance(valor, str):
        return not valor.strip()
    return False


def _texto_opcional(valor: object) -> str | None:
    """Normaliza un texto opcional: colapsa espacios y deja ausente si queda vacío."""
    if valor is None:
        return None
    if not isinstance(valor, str):
        valor = str(valor)
    normalizado = " ".join(valor.split())
    return normalizado or None


def _numero_opcional(valor: object, campo: str) -> float | None:
    """Convierte un número ya validado a `float` sin redondear; ausente es `None`."""
    if _es_vacio(valor):
        return None
    if isinstance(valor, bool):
        raise ErrorValidacionCampos({campo: f"El campo {campo} no es un número válido."})
    if isinstance(valor, (int, float)):
        return float(valor)
    parseado = parsear_numero_simple(str(valor), ("",))
    if parseado is None:
        raise ErrorValidacionCampos({campo: f"El campo {campo} no es un número válido."})
    return parseado[0]


def _entero_opcional(valor: object, campo: str) -> int | None:
    """Convierte un entero ya validado (envases o NFPA) o devuelve `None`."""
    if _es_vacio(valor):
        return None
    if isinstance(valor, bool):
        raise ErrorValidacionCampos({campo: f"El campo {campo} no es un entero válido."})
    if isinstance(valor, int):
        return int(valor)
    if isinstance(valor, str):
        if campo == "nro_envases":
            parseado = parsear_envases(valor)
            if parseado is not None:
                return parseado
        elif valor.strip() in {"0", "1", "2", "3", "4"}:
            return int(valor.strip())
    raise ErrorValidacionCampos({campo: f"El campo {campo} no es un entero válido."})


def _estado_fisico_opcional(valor: object) -> str | None:
    """Devuelve el estado físico canónico o `None` si está ausente."""
    if _es_vacio(valor):
        return None
    canonico, _origen = normalizar_estado_fisico(str(valor))
    return canonico


def _valores_reactivo(datos: Mapping[str, object]) -> dict[str, Any]:
    """Convierte los datos validados de un reactivo a los tipos del modelo (RF-12, RF-13)."""
    return {
        "zona": _texto_opcional(datos.get("zona")),
        "ubicacion": _texto_opcional(datos.get("ubicacion")),
        "categoria": _texto_opcional(datos.get("categoria")),
        "nombre": _texto_opcional(datos.get("nombre")),
        "marca": _texto_opcional(datos.get("marca")),
        "formula": _texto_opcional(datos.get("formula")),
        "etiqueta": _texto_opcional(datos.get("etiqueta")),
        "estado_fisico": _estado_fisico_opcional(datos.get("estado_fisico")),
        "cantidad": _numero_opcional(datos.get("cantidad"), "cantidad"),
        "unidad": _texto_opcional(datos.get("unidad")),
        "concentracion_valor": _numero_opcional(
            datos.get("concentracion_valor"), "concentracion_valor"
        ),
        "concentracion_unidad": _texto_opcional(
            datos.get("concentracion_unidad")
        ),
        "recipiente": _texto_opcional(datos.get("recipiente")),
        "observaciones": _texto_opcional(datos.get("observaciones")),
        "nro_envases": _entero_opcional(datos.get("nro_envases"), "nro_envases"),
        "nfpa_salud": _entero_opcional(datos.get("nfpa_salud"), "nfpa_salud"),
        "nfpa_inflamabilidad": _entero_opcional(
            datos.get("nfpa_inflamabilidad"), "nfpa_inflamabilidad"
        ),
        "nfpa_reactividad": _entero_opcional(
            datos.get("nfpa_reactividad"), "nfpa_reactividad"
        ),
        "nfpa_especifico": _texto_opcional(datos.get("nfpa_especifico")),
        "stock_minimo": _numero_opcional(datos.get("stock_minimo"), "stock_minimo"),
    }


def _valores_biblioteca(datos: Mapping[str, object]) -> dict[str, Any]:
    """Convierte los datos validados de Biblioteca a los tipos del modelo (RF-11)."""
    return {
        "titulo": _texto_opcional(datos.get("titulo")),
        "autor": _texto_opcional(datos.get("autor")),
        "categoria": _texto_opcional(datos.get("categoria")),
        "codigo": _texto_opcional(datos.get("codigo")),
    }


def _validar_responsable_escritura(responsable: object) -> str:
    """Exige un responsable activo no vacío para registrar el movimiento (RF-4)."""
    if not isinstance(responsable, str) or not responsable.strip():
        raise ErrorValidacion(MENSAJE_RESPONSABLE_REQUERIDO)
    return responsable


def _comprobar_errores(errores: Mapping[str, str]) -> None:
    if errores:
        raise ErrorValidacionCampos(errores)


def _fila_reactivo(registro: Reactivo) -> dict[str, Any]:
    return {campo: getattr(registro, campo) for campo in CAMPOS_REACTIVO}


def _fila_biblioteca(registro: MaterialBibliografico) -> dict[str, Any]:
    return {campo: getattr(registro, campo) for campo in CAMPOS_BIBLIOGRAFIA}


def crear_reactivo(
    datos: Mapping[str, object],
    responsable: str,
    hoy: datetime,
    *,
    motor=None,
) -> Reactivo:
    """Crea un reactivo validado y registra su creación en la misma transacción (RF-14).

    Revalida en servidor con `gestion.validacion.validar_reactivo`; si hay errores
    por campo lanza `ErrorValidacionCampos` sin abrir transacción ni escribir. La
    creación y la entrada de bitácora comparten el mismo `commit`; ante cualquier
    fallo se revierte todo.
    """
    _comprobar_errores(validar_reactivo(datos))
    responsable_valido = _validar_responsable_escritura(responsable)
    valores = _valores_reactivo(datos)

    with _fabrica(motor)() as sesion:
        with sesion.begin():
            registro = Reactivo(**valores)
            sesion.add(registro)
            registrar_bitacora(
                sesion,
                hoy,
                responsable_valido,
                "creación",
                "reactivo",
                valores["nombre"],
                impacto_creacion(valores, hoy),
            )
        return registro


def editar_reactivo(
    id_registro: int,
    datos: Mapping[str, object],
    responsable: str,
    hoy: datetime,
    *,
    motor=None,
) -> Reactivo | None:
    """Edita únicamente los campos modificados de un reactivo y bitacora el diff (RF-15).

    Si no cambia ningún campo devuelve `None` sin escribir ni generar entrada de
    bitácora. Acepta formularios completos o parciales (los campos ausentes de
    `datos` conservan su valor actual). La actualización y la entrada de bitácora
    se confirman en la misma transacción.
    """
    responsable_valido = _validar_responsable_escritura(responsable)

    with _fabrica(motor)() as sesion:
        with sesion.begin():
            registro = sesion.get(Reactivo, id_registro)
            if registro is None:
                raise ErrorNoEncontrado("El reactivo indicado no existe.")
            datos_completos = _fila_reactivo(registro)
            for campo in CAMPOS_REACTIVO:
                if campo in datos:
                    datos_completos[campo] = datos[campo]
            _comprobar_errores(validar_reactivo(datos_completos))
            nuevos = _valores_reactivo(datos_completos)
            cambios: dict[str, tuple[object, object]] = {}
            for campo in CAMPOS_REACTIVO:
                anterior = getattr(registro, campo)
                nuevo = nuevos[campo]
                if anterior != nuevo:
                    cambios[campo] = (anterior, nuevo)
            if not cambios:
                return None
            for campo, (_anterior, nuevo) in cambios.items():
                setattr(registro, campo, nuevo)
            registrar_bitacora(
                sesion,
                hoy,
                responsable_valido,
                "edición",
                "reactivo",
                nuevos["nombre"],
                impacto_edicion(cambios),
            )
        return registro


def eliminar_reactivo(
    id_registro: int,
    responsable: str,
    hoy: datetime,
    *,
    motor=None,
) -> dict[str, object]:
    """Elimina un reactivo y conserva su instantánea completa en la bitácora (RF-16).

    Devuelve la instantánea normalizada del registro eliminado. La eliminación y
    la entrada de bitácora se confirman o revierten juntas.
    """
    responsable_valido = _validar_responsable_escritura(responsable)

    with _fabrica(motor)() as sesion:
        with sesion.begin():
            registro = sesion.get(Reactivo, id_registro)
            if registro is None:
                raise ErrorNoEncontrado("El reactivo indicado no existe.")
            snapshot = instantanea(_fila_reactivo(registro))
            nombre = registro.nombre
            sesion.delete(registro)
            registrar_bitacora(
                sesion,
                hoy,
                responsable_valido,
                "eliminación",
                "reactivo",
                nombre,
                impacto_eliminacion(snapshot),
            )
        return snapshot


def crear_biblioteca(
    datos: Mapping[str, object],
    responsable: str,
    hoy: datetime,
    *,
    motor=None,
) -> MaterialBibliografico:
    """Crea un material bibliográfico en estado `disponible` y lo bitacora (RF-14, RF-11)."""
    _comprobar_errores(validar_biblioteca(datos))
    responsable_valido = _validar_responsable_escritura(responsable)
    valores = _valores_biblioteca(datos)
    valores["estado_prestamo"] = ESTADO_PRESTAMO_DISPONIBLE

    with _fabrica(motor)() as sesion:
        with sesion.begin():
            registro = MaterialBibliografico(**valores)
            sesion.add(registro)
            registrar_bitacora(
                sesion,
                hoy,
                responsable_valido,
                "creación",
                "bibliográfico",
                valores["titulo"],
                impacto_creacion(valores, hoy),
            )
        return registro


def editar_biblioteca(
    id_registro: int,
    datos: Mapping[str, object],
    responsable: str,
    hoy: datetime,
    *,
    motor=None,
) -> MaterialBibliografico | None:
    """Edita título, autor, categoría o código de Biblioteca y bitacora el diff (RF-15)."""
    responsable_valido = _validar_responsable_escritura(responsable)

    with _fabrica(motor)() as sesion:
        with sesion.begin():
            registro = sesion.get(MaterialBibliografico, id_registro)
            if registro is None:
                raise ErrorNoEncontrado(
                    "El material bibliográfico indicado no existe."
                )
            datos_completos = _fila_biblioteca(registro)
            for campo in _CAMPOS_BIBLIOGRAFIA_EDITABLES:
                if campo in datos:
                    datos_completos[campo] = datos[campo]
            _comprobar_errores(validar_biblioteca(datos_completos))
            nuevos = _valores_biblioteca(datos_completos)
            cambios: dict[str, tuple[object, object]] = {}
            for campo in _CAMPOS_BIBLIOGRAFIA_EDITABLES:
                anterior = getattr(registro, campo)
                nuevo = nuevos[campo]
                if anterior != nuevo:
                    cambios[campo] = (anterior, nuevo)
            if not cambios:
                return None
            for campo, (_anterior, nuevo) in cambios.items():
                setattr(registro, campo, nuevo)
            registrar_bitacora(
                sesion,
                hoy,
                responsable_valido,
                "edición",
                "bibliográfico",
                nuevos["titulo"],
                impacto_edicion(cambios),
            )
        return registro


def eliminar_biblioteca(
    id_registro: int,
    responsable: str,
    hoy: datetime,
    *,
    motor=None,
) -> dict[str, object]:
    """Elimina un material bibliográfico y guarda su instantánea en la bitácora (RF-16)."""
    responsable_valido = _validar_responsable_escritura(responsable)

    with _fabrica(motor)() as sesion:
        with sesion.begin():
            registro = sesion.get(MaterialBibliografico, id_registro)
            if registro is None:
                raise ErrorNoEncontrado(
                    "El material bibliográfico indicado no existe."
                )
            snapshot = instantanea(_fila_biblioteca(registro))
            titulo = registro.titulo
            sesion.delete(registro)
            registrar_bitacora(
                sesion,
                hoy,
                responsable_valido,
                "eliminación",
                "bibliográfico",
                titulo,
                impacto_eliminacion(snapshot),
            )
        return snapshot


def descontar_reactivo(
    id_registro: int,
    texto_cantidad: object,
    responsable: str,
    hoy: datetime,
    *,
    motor=None,
) -> dict[str, Any]:
    """Aplica un descuento de consumo y registra la bitácora en la misma transacción (RF-17).

    Revalida la cantidad con la gramática simple (> 0), aplica la resta decimal
    exacta mediante `gestion.consumo.aplicar_descuento`, actualiza la cantidad
    del reactivo y registra `impacto_descuento` con anterior/descontada/resultante
    y unidad. Sin cantidad definida o ante un exceso lanza un error en español sin
    escribir; cualquier fallo revierte la transacción completa.
    """
    responsable_valido = _validar_responsable_escritura(responsable)

    with _fabrica(motor)() as sesion:
        with sesion.begin():
            registro = sesion.get(Reactivo, id_registro)
            if registro is None:
                raise ErrorNoEncontrado("El reactivo indicado no existe.")
            cantidad_anterior = registro.cantidad
            descontada = consumo.validar_descuento(texto_cantidad)
            resultante = consumo.aplicar_descuento(
                cantidad_anterior, descontada, registro.unidad
            )
            impacto = impacto_descuento(
                cantidad_anterior, descontada, resultante, registro.unidad
            )
            registro.cantidad = resultante
            registrar_bitacora(
                sesion,
                hoy,
                responsable_valido,
                "descuento",
                "reactivo",
                registro.nombre,
                impacto,
            )
        return {
            "id": registro.id,
            "cantidad_anterior": cantidad_anterior,
            "cantidad_descontada": descontada,
            "cantidad_resultante": resultante,
            "unidad": registro.unidad,
        }



def _campo_resumen(resumen: object, clave: str, defecto: object = None) -> object:
    """Lee un campo de un resumen de importación (mapeo o dataclass)."""
    if isinstance(resumen, Mapping):
        return resumen.get(clave, defecto)
    return getattr(resumen, clave, defecto)


def _causa_aborto_importacion(resumen: object) -> str | None:
    """Devuelve la causa en español si el resumen está abortado, o `None`."""
    causa = _campo_resumen(resumen, "abortada_causa")
    if causa is not None:
        return str(causa)
    if _campo_resumen(resumen, "abortada") is True:
        return "la validación del lote no terminó correctamente."
    estado = _campo_resumen(resumen, "estado")
    if isinstance(estado, str) and estado.casefold() in ("abortada", "abortado"):
        return "la validación del lote no terminó correctamente."
    return None


def confirmar_importacion(
    resumen: object,
    responsable: str,
    hoy: datetime,
    *,
    nombre_archivo: str | None = None,
    motor=None,
) -> dict[str, object]:
    """Inserta los registros válidos de un lote confirmado en una sola transacción (RF-35, RF-36).

    Acepta un `ResumenLote` o un mapeo con las mismas claves. Exige responsable
    activo; rechaza sin escribir una importación abortada, cancelada o sin
    registros. Los registros ya validados por `gestion.importacion.leer_lote` se
    revalidan en servidor, se excluyen las claves internas (`_fila`) y se añaden
    todos en la misma transacción que la única entrada de bitácora de tipo
    `importación` (con nombre de archivo y resumen). Ante cualquier fallo se
    revierte todo: nunca queda estado parcial. La importación no modifica ni
    elimina registros existentes.
    """
    responsable_valido = _validar_responsable_escritura(responsable)

    causa = _causa_aborto_importacion(resumen)
    if causa is not None:
        raise ErrorValidacion(
            f"No se puede confirmar una importación abortada: {causa}"
        )
    estado = _campo_resumen(resumen, "estado")
    if isinstance(estado, str) and estado.casefold() == "cancelada":
        raise ErrorValidacion("No se puede confirmar una importación cancelada.")

    registros_brutos = _campo_resumen(resumen, "registros", ())
    if registros_brutos is None:
        registros_brutos = ()
    try:
        registros = list(registros_brutos)  # type: ignore[arg-type]
    except TypeError as error:
        raise ErrorValidacion(
            "La importación no contiene registros válidos para confirmar."
        ) from error
    if not registros:
        raise ErrorValidacion(
            "La importación no contiene registros válidos para confirmar."
        )

    valores_reactivos: list[dict[str, Any]] = []
    valores_biblioteca: list[dict[str, Any]] = []
    for numero, registro in enumerate(registros, start=1):
        if not isinstance(registro, Mapping):
            raise ErrorValidacion(
                f"El registro {numero} de la importación no es válido."
            )
        tipo = tipo_registro(registro)
        if tipo == TIPO_REACTIVO:
            _comprobar_errores(validar_reactivo(registro))
            valores_reactivos.append(_valores_reactivo(registro))
        elif tipo == TIPO_BIBLIOTECA:
            _comprobar_errores(validar_biblioteca(registro))
            valores = _valores_biblioteca(registro)
            valores["estado_prestamo"] = ESTADO_PRESTAMO_DISPONIBLE
            valores_biblioteca.append(valores)
        else:
            raise ErrorValidacion(
                f"El registro {numero} de la importación no tiene un tipo reconocido."
            )

    nombre = nombre_archivo
    if nombre is None:
        nombre = _campo_resumen(resumen, "nombre_archivo")
    if nombre is None:
        nombre = _campo_resumen(resumen, "archivo")
    nombre_normalizado = None if nombre is None else str(nombre).strip() or None

    with _fabrica(motor)() as sesion:
        with sesion.begin():
            objetos = [
                *[Reactivo(**valores) for valores in valores_reactivos],
                *[
                    MaterialBibliografico(**valores)
                    for valores in valores_biblioteca
                ],
            ]
            sesion.add_all(objetos)
            sesion.flush()
            entrada = registrar_bitacora(
                sesion,
                hoy,
                responsable_valido,
                "importación",
                None,
                None,
                impacto_importacion(nombre_normalizado, resumen),
            )
            sesion.flush()
            id_bitacora = entrada.id
    return {
        "estado": RESULTADO_CONFIRMADA,
        "registradas": len(objetos),
        "reactivos": len(valores_reactivos),
        "biblioteca": len(valores_biblioteca),
        "id_bitacora": id_bitacora,
    }


def cancelar_importacion(resumen: object = None) -> dict[str, object]:
    """Cancela una importación tras el resumen sin escribir ni bitacorar (RF-36).

    No abre sesión de base de datos ni modifica el inventario: solo devuelve el
    estado `cancelada` (o `abortada` si el resumen ya venía abortado) y cuántos
    registros válidos había en el resumen, para que la interfaz pueda cerrar el
    flujo sin dejar rastro.
    """
    causa = _campo_resumen(resumen, "abortada_causa")
    estado = RESULTADO_ABORTADA if causa is not None else RESULTADO_CANCELADA
    registros = _campo_resumen(resumen, "registros")
    try:
        total = len(registros) if registros is not None else 0  # type: ignore[arg-type]
    except TypeError:
        total = 0
    return {
        "estado": estado,
        "registradas": 0,
        "registros_validos": int(total),
    }
