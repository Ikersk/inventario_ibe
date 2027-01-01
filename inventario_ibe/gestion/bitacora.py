"""Composición de los impactos de la bitácora de cambios (RF-5, RF-6, RNF-6).

Funciones puras, sin `reflex`, sin base de datos, sin reloj ni estado global.
La fecha y hora del movimiento llega siempre por parámetro `hoy`; los impactos se
devuelven como texto legible en español (no JSON) para mostrarlos y exportarlos
directamente.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from datetime import datetime

from inventario_ibe.consulta.formato import SIN_DATO, numero_a_texto
from inventario_ibe.gestion.catalogos import DefinicionCatalogo

#: Tipos de acción admitidos (lista cerrada, RF-5; spec 007: RF-12; spec 008: RF-12).
TIPOS_ACCION: tuple[str, ...] = (
    "creación",
    "edición",
    "edición de catálogo",
    "descuento",
    "eliminación",
    "importación",
    "limpieza de historial",
)

#: Literales únicos de la entrada de bitácora de la limpieza del historial (RF-12).
TIPO_ACCION_LIMPIEZA = "limpieza de historial"
TIPO_REGISTRO_LIMPIEZA = "historial"
NOMBRE_REGISTRO_LIMPIEZA = "Todas las entradas"

#: Estados de la evaluación de una limpieza del historial (RF-12, RF-15, RF-16).
LIMPIEZA_PROCEDER = "proceder"
LIMPIEZA_VACIO = "vacío"
LIMPIEZA_CAMBIO = "cambio"

#: Mensajes literales de los desenlaces de la limpieza (RF-15, RF-16).
MENSAJE_HISTORIAL_VACIO = "El historial ya está vacío."
MENSAJE_HISTORIAL_CAMBIO = "El historial cambió. Vuelve a intentarlo."

#: Formato legible en español de la fecha y hora del movimiento.
FORMATO_FECHA = "%d/%m/%Y %H:%M:%S"

#: Etiquetas en español de los campos normalizados de Reactivo y Biblioteca.
_ETIQUETAS_CAMPO: dict[str, str] = {
    "zona": "Zona",
    "ubicacion": "Ubicación",
    "categoria": "Categoría",
    "nombre": "Nombre",
    "marca": "Marca",
    "formula": "Fórmula",
    "etiqueta": "Etiqueta",
    "estado_fisico": "Estado físico",
    "cantidad": "Cantidad",
    "unidad": "Unidad",
    "concentracion_valor": "Concentración",
    "concentracion_unidad": "Unidad de concentración",
    "recipiente": "Recipiente",
    "observaciones": "Observaciones",
    "nro_envases": "Número de envases",
    "nfpa_salud": "NFPA salud",
    "nfpa_inflamabilidad": "NFPA inflamabilidad",
    "nfpa_reactividad": "NFPA reactividad",
    "nfpa_especifico": "Peligro específico",
    "stock_minimo": "Stock mínimo",
    "titulo": "Título",
    "autor": "Autor",
    "codigo": "Código",
    "estado_prestamo": "Estado de préstamo",
}

#: Orden canónico de los campos normalizados al componer textos deterministas.
_CAMPOS_NORMALIZADOS: tuple[str, ...] = tuple(_ETIQUETAS_CAMPO)


def _es_interno(campo: str) -> bool:
    """Indica si un campo es interno (`id` o auxiliar con prefijo `_`)."""
    return campo == "id" or campo.startswith("_")


def _campos_ordenados(claves: Iterable[str]) -> list[str]:
    """Ordena campos normalizados según su orden canónico y luego extras alfabéticos."""
    presentes = set(claves)
    conocidos = [campo for campo in _CAMPOS_NORMALIZADOS if campo in presentes]
    extras = sorted(
        campo
        for campo in presentes
        if campo not in _ETIQUETAS_CAMPO and not _es_interno(campo)
    )
    return conocidos + extras


def _etiqueta_campo(campo: str) -> str:
    """Etiqueta legible en español de un campo; los desconocidos se humanizan."""
    return _ETIQUETAS_CAMPO.get(campo, campo.replace("_", " ").capitalize())


def _valor_legible(valor: object) -> str:
    """Texto legible de un valor: números sin notación científica y ausentes como texto."""
    if valor is None:
        return SIN_DATO
    if isinstance(valor, bool):
        return "sí" if valor else "no"
    if isinstance(valor, (int, float)):
        return numero_a_texto(valor)
    texto = str(valor).strip()
    return texto or SIN_DATO


def _es_ausente(valor: object) -> bool:
    """Considera ausente lo nulo, vacío o solo espacios."""
    return valor is None or (isinstance(valor, str) and not valor.strip())


def _lineas_campos(
    fila: Mapping[str, object], *, incluir_ausentes: bool
) -> list[str]:
    """Compone una línea `Etiqueta: valor` por campo, en orden canónico."""
    lineas: list[str] = []
    for campo in _campos_ordenados(fila.keys()):
        valor = fila[campo]
        if not incluir_ausentes and _es_ausente(valor):
            continue
        lineas.append(f"{_etiqueta_campo(campo)}: {_valor_legible(valor)}")
    return lineas


def instantanea(fila: Mapping[str, object]) -> dict[str, object]:
    """Copia los datos normalizados del registro, sin `id` ni claves internas (RF-6).

    Devuelve un diccionario nuevo en orden canónico, de modo que la eliminación
    pueda conservar todos los campos en la bitácora aunque el registro desaparezca.
    """
    return {
        campo: fila[campo]
        for campo in _campos_ordenados(fila.keys())
    }


def impacto_creacion(
    valores: Mapping[str, object] | Iterable[tuple[str, object]],
    hoy: datetime,
) -> str:
    """Impacto de creación con la fecha/hora recibida y los valores guardados (RF-6).

    Se omiten los campos ausentes y las claves internas; `hoy` nunca se lee del
    reloj del sistema.
    """
    datos = dict(valores)
    encabezado = f"Creación el {hoy.strftime(FORMATO_FECHA)}"
    lineas = _lineas_campos(datos, incluir_ausentes=False)
    if not lineas:
        return f"{encabezado}."
    return encabezado + ":\n" + "\n".join(f"- {linea}" for linea in lineas)


def impacto_edicion(
    cambios: Mapping[str, tuple[object, object]],
) -> str:
    """Impacto de edición: solo campos modificados, «campo: anterior → nuevo» (RF-6)."""
    lineas: list[str] = []
    claves = [campo for campo in cambios if not _es_interno(campo)]
    for campo in _campos_ordenados(claves):
        anterior, nuevo = cambios[campo]
        if anterior == nuevo:
            continue
        lineas.append(
            f"{_etiqueta_campo(campo)}: "
            f"{_valor_legible(anterior)} → {_valor_legible(nuevo)}"
        )
    if not lineas:
        return "Sin cambios."
    return "Campos modificados:\n" + "\n".join(f"- {linea}" for linea in lineas)


def _con_unidad(valor: object, unidad: str | None) -> str:
    """Formatea un número con su unidad solo cuando la unidad existe."""
    texto = _valor_legible(valor)
    unidad_limpia = " ".join(str(unidad).split()) if unidad is not None else ""
    if unidad_limpia:
        return f"{texto} {unidad_limpia}"
    return texto


def impacto_descuento(
    anterior: object,
    descontada: object,
    resultante: object,
    unidad: str | None,
) -> str:
    """Impacto de descuento con cantidad anterior, descontada y resultante (RF-6)."""
    return (
        "Descuento de consumo. "
        f"Cantidad anterior: {_con_unidad(anterior, unidad)} · "
        f"Cantidad descontada: {_con_unidad(descontada, unidad)} · "
        f"Cantidad resultante: {_con_unidad(resultante, unidad)}"
    )


def impacto_eliminacion(instantanea_registro: Mapping[str, object]) -> str:
    """Impacto de eliminación con la instantánea completa del registro (RF-6)."""
    lineas = _lineas_campos(instantanea_registro, incluir_ausentes=True)
    encabezado = "Eliminación del registro (instantánea)"
    if not lineas:
        return f"{encabezado}."
    return encabezado + ":\n" + "\n".join(f"- {linea}" for linea in lineas)


def impacto_catalogo(
    definicion: DefinicionCatalogo,
    valor_anterior: object,
    valor_nuevo: object,
    total: int,
) -> str:
    """Impacto legible de un renombrado de catálogo (RF-12).

    Compone `Valor anterior: «X» · Valor nuevo: «Y» · N <entidad> actualizados`,
    con la entidad en singular o plural según el número de registros.
    """
    anterior = _valor_legible(valor_anterior)
    nuevo = _valor_legible(valor_nuevo)
    numero = int(total)
    if numero == 1:
        entidad = definicion.entidad_singular
        participio = "actualizado"
    else:
        entidad = definicion.entidad_plural
        participio = "actualizados"
    return (
        f"Valor anterior: «{anterior}» · "
        f"Valor nuevo: «{nuevo}» · "
        f"{numero} {entidad} {participio}"
    )


def datos_entrada_catalogo(
    definicion: DefinicionCatalogo,
    valor_anterior: object,
    valor_nuevo: object,
    total: int,
) -> dict[str, str]:
    """Campos de la entrada de bitácora de un renombrado de catálogo (RF-12).

    Devuelve `tipo_accion`, `tipo_registro`, `nombre_registro` e `impacto` con
    los literales en español que exige la spec; no incluye fecha ni responsable,
    que se pasan por separado al registrar la entrada.
    """
    return {
        "tipo_accion": "edición de catálogo",
        "tipo_registro": "catálogo",
        "nombre_registro": (
            f"{definicion.etiqueta}: {_valor_legible(valor_anterior)}"
        ),
        "impacto": impacto_catalogo(
            definicion, valor_anterior, valor_nuevo, total
        ),
    }


@dataclass(frozen=True)
class ResultadoLimpieza:
    """Decisión pura sobre el vaciado del historial (RF-12, RF-15, RF-16).

    `estado` es uno de `LIMPIEZA_PROCEDER`, `LIMPIEZA_VACIO` o `LIMPIEZA_CAMBIO`.
    `total_eliminado` es el número de entradas a borrar cuando procede y `None`
    cuando no se debe borrar nada; `mensaje` lleva el literal en español del
    desenlace cuando no procede (y `None` al proceder).
    """

    estado: str
    total_actual: int
    total_eliminado: int | None
    mensaje: str | None


def impacto_limpieza(total: int) -> str:
    """Impacto de la limpieza del historial, con singular y plural en español (RF-12)."""
    numero = max(0, int(total))
    if numero == 1:
        return "1 entrada eliminada del historial"
    return f"{numero} entradas eliminadas del historial"


def datos_entrada_limpieza(total: int) -> dict[str, str]:
    """Campos de la entrada de bitácora de la limpieza del historial (RF-12, RF-18).

    Devuelve `tipo_accion`, `tipo_registro`, `nombre_registro` e `impacto` con
    los literales en español; no incluye fecha ni responsable, que llegan por
    separado al registrar la entrada.
    """
    return {
        "tipo_accion": TIPO_ACCION_LIMPIEZA,
        "tipo_registro": TIPO_REGISTRO_LIMPIEZA,
        "nombre_registro": NOMBRE_REGISTRO_LIMPIEZA,
        "impacto": impacto_limpieza(total),
    }


def puede_limpiar_historial(
    historial_disponible: bool,
    total_entradas: int,
) -> bool:
    """Criterio puro de habilitación del botón «Limpiar historial» (RF-9, RNF-6).

    `True` solo si la bitácora se cargó correctamente y tiene al menos una
    entrada; un error de lectura o una bitácora vacía lo deja deshabilitado.
    """
    try:
        total = max(0, int(total_entradas or 0))
    except (TypeError, ValueError):
        total = 0
    return bool(historial_disponible and total > 0)


def mensaje_limpieza_historial(total: int) -> str:
    """Mensaje del diálogo con el número exacto de entradas (RF-10, RNF-6).

    Usa singular y plural en español y no repite la advertencia de
    irreversibilidad, que el diálogo muestra una sola vez en su contenido.
    """
    numero = max(0, int(total))
    if numero == 1:
        return "Se eliminará 1 entrada del historial."
    return f"Se eliminarán {numero} entradas del historial."


def evaluar_limpieza_historial(
    total_actual: int,
    conteo_esperado: int | None,
) -> ResultadoLimpieza:
    """Evalúa si procede vaciar el historial y qué desenlace tiene (RF-12, RF-15, RF-16).

    Función pura: no lee reloj ni base de datos. Si no hay entradas el historial
    ya está vacío; si el conteo esperado no coincide con el actual, el historial
    cambió y no se debe borrar nada; en otro caso procede con el total actual.
    """
    total = max(0, int(total_actual))
    if total == 0:
        return ResultadoLimpieza(
            estado=LIMPIEZA_VACIO,
            total_actual=0,
            total_eliminado=None,
            mensaje=MENSAJE_HISTORIAL_VACIO,
        )
    if conteo_esperado is not None and total != int(conteo_esperado):
        return ResultadoLimpieza(
            estado=LIMPIEZA_CAMBIO,
            total_actual=total,
            total_eliminado=None,
            mensaje=MENSAJE_HISTORIAL_CAMBIO,
        )
    return ResultadoLimpieza(
        estado=LIMPIEZA_PROCEDER,
        total_actual=total,
        total_eliminado=total,
        mensaje=None,
    )


def _valor_resumen(resumen: object, claves: tuple[str, ...]) -> object:
    """Busca la primera clave presente en un resumen (mapping o atributos)."""
    for clave in claves:
        if isinstance(resumen, Mapping):
            if clave in resumen:
                return resumen[clave]
        elif hasattr(resumen, clave):
            return getattr(resumen, clave)
    return None


def _cantidad_resumen(resumen: object, claves: tuple[str, ...]) -> int:
    """Normaliza un conteo del resumen: entero o longitud de una colección."""
    valor = _valor_resumen(resumen, claves)
    if valor is None:
        return 0
    if isinstance(valor, bool):
        return int(valor)
    if isinstance(valor, int):
        return valor
    if isinstance(valor, (str, bytes)):
        return int(valor) if valor.strip().isdigit() else 0
    if isinstance(valor, (list, tuple, set, frozenset, Mapping)):
        return len(valor)
    return int(valor)


def impacto_importacion(nombre_archivo: str | None, resumen: object) -> str:
    """Impacto de importación con archivo y conteos del resumen previo (RF-6)."""
    nombre = " ".join(str(nombre_archivo).split()) if nombre_archivo is not None else ""
    archivo = nombre or SIN_DATO
    leidas = _cantidad_resumen(resumen, ("leidas", "leídas"))
    validas = _cantidad_resumen(resumen, ("validas", "válidas"))
    avisos = _cantidad_resumen(resumen, ("avisos",))
    duplicadas = _cantidad_resumen(resumen, ("duplicadas", "duplicados"))
    registradas = _cantidad_resumen(resumen, ("registradas", "registros"))
    return (
        f"Importación de «{archivo}»: "
        f"filas leídas: {leidas}; "
        f"válidas: {validas}; "
        f"avisos: {avisos}; "
        f"duplicadas: {duplicadas}; "
        f"registradas: {registradas}."
    )
