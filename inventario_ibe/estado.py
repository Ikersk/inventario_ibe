"""Estado Reflex de la consulta del inventario (RF-6 a RF-9, RF-13, RF-18, RF-25, RF-28, RF-29, RF-38, RF-42, RF-45 a RF-47).

Única capa con estado de la interfaz. Los datos crudos se cargan por sección
desde `inventario_ibe.consulta.datos` usando una sesión de `inventario_ibe.db`
que se abre y se cierra en cada carga. Las reglas de filtrado, orden,
paginación, agregados, reset y formato viven en `inventario_ibe.consulta`; los
handlers solo traducen eventos de interfaz a los campos de estado y delegan en
esas funciones puras.

Estados de error y vacío (RF-46, RF-47):
- Éxito con filas: `*_cargado=True`, `*_error=None`, datos disponibles.
- Éxito sin filas: `*_cargado=True`, `*_error=None`, conteos en 0.
- Error de lectura: `*_cargado=False`, `*_error` con el mensaje en español de
  `consulta.datos.mensaje_error_lectura` y derivados de conteo en `None` para
  que la interfaz muestre `—` sin aparentar datos válidos.
- Carga pendiente: `*_cargado=False`, `*_error=None`.
"""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any, TypedDict

import reflex as rx
from sqlalchemy import select

from inventario_ibe import db, escritura
from inventario_ibe.consulta import datos, filtros, formato
from inventario_ibe.gestion import alertas, exportacion, importacion
from inventario_ibe.gestion import bitacora
from inventario_ibe.consulta.filtros import (
    SECCION_BIBLIOTECA,
    SECCION_CATALOGOS,
    SECCION_HISTORIAL,
    SECCION_REACTIVOS,
    ETIQUETA_TOTAL,
    FiltrosBiblioteca,
    FiltrosReactivos,
    PaginaResultado,
)
from inventario_ibe.gestion.catalogos import (
    CATALOGOS,
    RENOMBRADO_ACTUALIZAR,
    DefinicionCatalogo,
    ErrorCatalogo,
    clave_valor_catalogo,
    definicion_catalogo,
    opciones_catalogo,
    opciones_nfpa,
    resolver_valor,
    valores_catalogo,
)
from inventario_ibe.gestion.responsables import (
    clave_responsable,
    mensaje_eliminar_responsable,
)
from inventario_ibe.gestion.consumo import (
    ErrorConsumo,
    aplicar_descuento,
    validar_descuento,
)
from inventario_ibe.gestion.validacion import validar_biblioteca, validar_reactivo
from inventario_ibe.models import HistorialCambio

#: Secciones navegables: Reactivos, Biblioteca, Historial de Cambios y Catálogos.
SECCIONES: tuple[str, ...] = (
    SECCION_REACTIVOS,
    SECCION_BIBLIOTECA,
    SECCION_HISTORIAL,
    SECCION_CATALOGOS,
)

#: Secciones con registros del inventario (las únicas que abren ficha de detalle).
SECCIONES_INVENTARIO: tuple[str, ...] = (SECCION_REACTIVOS, SECCION_BIBLIOTECA)

#: Modos de contenido de la raíz única de la ficha (RF-7 de la spec 005).
FICHA_MODO_DETALLE = "detalle"
FICHA_MODO_EDITAR = "editar"
FICHA_MODO_DESCUENTO = "descontar"

#: Formato legible de la fecha y hora de la bitácora (RNF-5).
FORMATO_FECHA_HISTORIAL = "%d/%m/%Y %H:%M:%S"

#: Mensaje en español si falla la lectura del historial (RNF-5).
MENSAJE_ERROR_HISTORIAL = (
    "No se pudo cargar el historial de cambios. Inténtalo de nuevo."
)

#: Mensaje en español si falla la lectura de alguna fuente de «Catálogos» (RF-5).
MENSAJE_ERROR_CATALOGOS = (
    "No se pudieron cargar los catálogos. Inténtalo de nuevo."
)

#: Campos del formulario de reactivo (RF-10).
CAMPOS_FORMULARIO_REACTIVO: tuple[str, ...] = (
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
)

#: Campos del formulario de Biblioteca (RF-11); sin campos de reactivo.
CAMPOS_FORMULARIO_BIBLIOTECA: tuple[str, ...] = (
    "titulo",
    "autor",
    "categoria",
    "codigo",
)

#: Centinelas de los selectores que representan ausencia de valor en el formulario.
VALOR_SIN_DATO_FORMULARIO = "__sin_dato__"
_VALORES_VACIOS_FORMULARIO = {
    "",
    "__sin_seleccion__",
    VALOR_SIN_DATO_FORMULARIO,
}

#: Valor centinela de «Todas las ubicaciones» en el selector (Radix Select no
#: admite opciones con valor de cadena vacía; RF-14).
VALOR_TODAS_UBICACIONES = "__todas__"

#: Clave de `localStorage` donde cada navegador recuerda su responsable activo (RF-3).
CLAVE_ALMACENAMIENTO_RESPONSABLE = "responsable_activo"

#: Valor centinela de «Sin responsable» en el selector (Radix Select no admite vacío).
VALOR_SIN_RESPONSABLE = "__sin_responsable__"

#: Mensaje en español cuando se intenta escribir sin responsable activo (RF-4, RNF-5).
MENSAJE_SELECCIONAR_RESPONSABLE = (
    "Selecciona un responsable para realizar cambios."
)

#: Identificador del control de subida de la importación (RF-32).
ID_UPLOAD_IMPORTACION = "importar-archivo"

#: Mensaje en español si falla la escritura de la limpieza del historial (RF-17).
MENSAJE_ERROR_LIMPIEZA_HISTORIAL = (
    "No se pudo limpiar el historial. Inténtalo de nuevo."
)

#: Identificadores de los controles que reciben foco al cambiar la ficha (RF-7).
_ID_FOCO_FORMULARIO_REACTIVO = "formulario-campo-nombre"
_ID_FOCO_FORMULARIO_BIBLIOTECA = "formulario-campo-titulo"
_ID_FOCO_DESCUENTO = "descuento-cantidad"
_ID_FOCO_FICHA = "ficha-titulo"

#: Identificador del título de «Historial de Cambios» (foco tras vaciar, RF-15).
_ID_TITULO_HISTORIAL = "historial-titulo"

#: Identificador del aviso de responsable dentro de la ficha (RF-17, RF-20).
_ID_AVISO_RESPONSABLE_FICHA = "ficha-aviso-responsable"


def _id_foco_formulario(origen: str | None) -> str:
    if origen == SECCION_BIBLIOTECA:
        return _ID_FOCO_FORMULARIO_BIBLIOTECA
    return _ID_FOCO_FORMULARIO_REACTIVO


def _script_enfocar(id_elemento: str) -> str:
    """Script cliente que enfoca un control tras el repintado (RF-7, RF-12)."""
    return (
        "setTimeout(() => {"
        f" const el = document.getElementById('{id_elemento}');"
        " el && el.focus();"
        " }, 60);"
    )


def _script_enfocar_entrada_responsable() -> str:
    """Enfoca el campo de alta visible del popover tras un error de validación."""
    return (
        "setTimeout(() => {"
        " var nodos = document.querySelectorAll('.perfil-responsable-entrada');"
        " var visible = null;"
        " for (var i = 0; i < nodos.length; i += 1) {"
        "   var nodo = nodos[i];"
        "   if (nodo && nodo.getBoundingClientRect().width > 0) {"
        "     visible = nodo; break;"
        "   }"
        " }"
        " if (!visible) { return; }"
        " var campo = visible.matches('input')"
        "   ? visible : visible.querySelector('input');"
        " if (campo) { campo.focus(); }"
        " }, 60);"
    )


def _buscar_responsable(nombre: str | None, responsables: list[str]) -> str | None:
    """Busca un responsable conocido comparando espacios y sin distinguir mayúsculas."""
    clave = " ".join(str(nombre).split()).casefold() if nombre else ""
    if not clave:
        return None
    for existente in responsables:
        if " ".join(existente.split()).casefold() == clave:
            return existente
    return None


class OpcionUbicacionEstado(TypedDict):
    """Opción de ubicación serializada para el selector agrupado (RF-14, RF-18).

    `ubicacion` conserva el valor único que consume `rx.select.item` del
    componente (el par zona-ubicación); `valor` expone el mismo identificador
    del par y `etiqueta` es el texto visible.
    """

    ubicacion: str
    etiqueta: str
    valor: str


class GrupoUbicacionEstado(TypedDict):
    """Grupo de ubicaciones por zona para el selector (RF-14)."""

    zona: str
    ubicaciones: list[OpcionUbicacionEstado]


class SeccionFichaEstado(TypedDict):
    """Sección de la ficha con sus bloques etiqueta/valor (RF-8)."""

    titulo: str
    bloques: list[tuple[str, str]]


def _resultado_no_disponible() -> dict[str, Any]:
    """Resultado neutro para estados de carga o error; no simula un vacío válido."""
    return {
        "filas": [],
        "pagina": 1,
        "total_paginas": 0,
        "total": None,
        "inicio": 0,
        "fin": 0,
        "resumen": "",
        "hay_anterior": False,
        "hay_siguiente": False,
        "disponible": False,
    }


def _pagina_a_diccionario(resultado: PaginaResultado) -> dict[str, Any]:
    """Convierte una página paginada en datos primitivos serializables."""
    return {
        "filas": [dict(fila) for fila in resultado.filas],
        "pagina": resultado.pagina,
        "total_paginas": resultado.total_paginas,
        "total": resultado.total,
        "inicio": resultado.inicio,
        "fin": resultado.fin,
        "resumen": resultado.resumen,
        "hay_anterior": resultado.hay_anterior,
        "hay_siguiente": resultado.hay_siguiente,
        "disponible": True,
    }


def _leer_seccion(seccion: str) -> tuple[list[dict[str, Any]], str | None]:
    """Lee una sección con una sesión propia y devuelve (filas, error legible).

    Cualquier excepción se convierte en el mensaje en español de RF-47 sin
    propagar traza técnica. La sesión se cierra siempre con su bloque `with`.
    """
    try:
        fabrica = db.fabrica_sesiones()
        with fabrica() as sesion:
            if seccion == SECCION_REACTIVOS:
                return list(datos.cargar_reactivos(sesion)), None
            if seccion == SECCION_BIBLIOTECA:
                return list(datos.cargar_biblioteca(sesion)), None
            raise ValueError(f"Sección desconocida: {seccion}")
    except Exception:
        return [], datos.mensaje_error_lectura(seccion)


def _clave(valor: str | None) -> str | None:
    """Clave de identidad de catálogo para comparar filtros con etiquetas (RF-18).

    Conserva las tildes como significativas, igual que la identidad de los
    catálogos y los filtros.
    """
    return clave_valor_catalogo(valor)


def _numero_opcional(valor: Any) -> float | int | None:
    """Devuelve un número válido del registro o `None` si falta o no es numérico."""
    if isinstance(valor, (int, float)) and not isinstance(valor, bool):
        return valor
    return None


def _texto_opcional(valor: Any) -> str | None:
    """Devuelve el texto del registro o `None` si el valor no es una cadena."""
    return valor if isinstance(valor, str) else None


def _texto_tabla(valor: Any) -> str:
    """Convierte un valor primitivo en texto de tabla con `—` si está ausente."""
    if valor is None:
        return formato.AUSENTE
    if isinstance(valor, (int, float)) and not isinstance(valor, bool):
        return formato.numero_a_texto(valor)
    texto = str(valor).strip()
    return texto or formato.AUSENTE


def _fila_reactivo_vista(fila: dict[str, Any]) -> dict[str, Any]:
    """Prepara una fila de Reactivos con los formatos exactos de la tabla (RF-30 a RF-35)."""
    etiqueta = fila.get("etiqueta")
    etiqueta_texto = str(etiqueta).strip() if etiqueta is not None else ""
    return {
        "id": fila.get("id"),
        "nombre": fila.get("nombre"),
        "nombre_visible": _texto_tabla(fila.get("nombre")),
        "etiqueta": etiqueta_texto,
        "formula": fila.get("formula"),
        "zona_ubicacion": formato.formatear_zona_ubicacion(
            _texto_opcional(fila.get("zona")),
            _texto_opcional(fila.get("ubicacion")),
        ),
        "stock": formato.formatear_stock(
            _numero_opcional(fila.get("cantidad")),
            _texto_opcional(fila.get("unidad")),
            _numero_opcional(fila.get("nro_envases")),
        ),
        "estado_alerta": alertas.estado_alerta(fila),
        "nfpa_presente": formato.tiene_datos_nfpa(
            fila.get("nfpa_salud"),
            fila.get("nfpa_inflamabilidad"),
            fila.get("nfpa_reactividad"),
            fila.get("nfpa_especifico"),
        ),
        "nfpa_salud": fila.get("nfpa_salud"),
        "nfpa_inflamabilidad": fila.get("nfpa_inflamabilidad"),
        "nfpa_reactividad": fila.get("nfpa_reactividad"),
        "nfpa_especifico": fila.get("nfpa_especifico"),
    }


def _fila_biblioteca_vista(libro: dict[str, Any]) -> dict[str, Any]:
    """Prepara una fila de Biblioteca con los formatos exactos de la tabla (RF-40)."""
    estado = formato.formatear_estado_prestamo(
        _texto_opcional(libro.get("estado_prestamo"))
    )
    estado_tabla = formato.AUSENTE if estado == formato.SIN_DATO else estado
    return {
        "id": libro.get("id"),
        "titulo": libro.get("titulo"),
        "autor": libro.get("autor"),
        "categoria": libro.get("categoria"),
        "codigo": libro.get("codigo"),
        "estado_prestamo": estado_tabla,
    }


def _texto_historial(valor: Any) -> str:
    """Texto visible de un campo del historial; ausente o vacío es «—»."""
    if valor is None:
        return formato.AUSENTE
    texto = str(valor).strip()
    return texto or formato.AUSENTE


def _fecha_hora_historial(valor: Any) -> str:
    """Formatea la fecha y hora del movimiento en español legible (RF-7)."""
    if isinstance(valor, datetime):
        return valor.strftime(FORMATO_FECHA_HISTORIAL)
    if isinstance(valor, str):
        texto = valor.strip()
        if not texto:
            return formato.AUSENTE
        try:
            return datetime.fromisoformat(texto).strftime(FORMATO_FECHA_HISTORIAL)
        except ValueError:
            return texto
    return formato.AUSENTE


def _registro_historial(fila: dict[str, Any]) -> str:
    """Compone el registro legible (tipo + nombre o título) de una entrada (RF-7)."""
    tipo_bruto = fila.get("tipo_registro")
    tipo = str(tipo_bruto).strip() if tipo_bruto is not None else ""
    nombre_bruto = fila.get("nombre_registro")
    nombre = str(nombre_bruto).strip() if nombre_bruto is not None else ""
    if not tipo:
        return nombre or formato.AUSENTE
    etiqueta = {
        "reactivo": "Reactivo",
        "bibliográfico": "Material bibliográfico",
        "catálogo": "Catálogo",
        "historial": "Historial",
    }.get(tipo.casefold(), tipo)
    return f"{etiqueta}: {nombre}" if nombre else etiqueta


def _fila_historial_vista(fila: dict[str, Any]) -> dict[str, Any]:
    """Prepara una entrada de bitácora con sus textos legibles en español (RF-7)."""
    return {
        "id": fila.get("id"),
        "fecha_hora": _fecha_hora_historial(fila.get("fecha_hora")),
        "responsable": _texto_historial(fila.get("responsable")),
        "tipo_accion": _texto_historial(fila.get("tipo_accion")),
        "registro": _registro_historial(fila),
        "impacto": _texto_historial(fila.get("impacto")),
    }


def _valor_formulario(valor: Any) -> str:
    """Convierte un valor del modelo en el texto inicial de un formulario."""
    if valor is None:
        return ""
    if isinstance(valor, bool):
        return "sí" if valor else "no"
    if isinstance(valor, (int, float)):
        return formato.numero_a_texto(valor)
    return str(valor)


def _campos_formulario_nuevo(origen: str) -> dict[str, str]:
    """Campos iniciales vacíos del formulario de creación."""
    campos = (
        CAMPOS_FORMULARIO_BIBLIOTECA
        if origen == SECCION_BIBLIOTECA
        else CAMPOS_FORMULARIO_REACTIVO
    )
    return {campo: "" for campo in campos}


def _campos_formulario_registro(
    origen: str, fila: dict[str, Any]
) -> dict[str, str]:
    """Campos precargados desde un registro vigente para editar (RF-15)."""
    campos = (
        CAMPOS_FORMULARIO_BIBLIOTECA
        if origen == SECCION_BIBLIOTECA
        else CAMPOS_FORMULARIO_REACTIVO
    )
    return {campo: _valor_formulario(fila.get(campo)) for campo in campos}


def _leer_historial() -> tuple[list[dict[str, Any]], str | None]:
    """Lee la bitácora completa de la más reciente a la más antigua (RF-7, RF-8).

    Solo ejecuta un `SELECT` ordenado por fecha y hora descendente con desempate
    por `id` descendente; no escribe ni confirma transacciones.
    """
    try:
        fabrica = db.fabrica_sesiones()
        with fabrica() as sesion:
            entradas = sesion.scalars(
                select(HistorialCambio).order_by(
                    HistorialCambio.fecha_hora.desc(),
                    HistorialCambio.id.desc(),
                )
            ).all()
            return (
                [
                    {
                        "id": entrada.id,
                        "fecha_hora": entrada.fecha_hora,
                        "responsable": entrada.responsable,
                        "tipo_accion": entrada.tipo_accion,
                        "tipo_registro": entrada.tipo_registro,
                        "nombre_registro": entrada.nombre_registro,
                        "impacto": entrada.impacto,
                    }
                    for entrada in entradas
                ],
                None,
            )
    except Exception:
        return [], MENSAJE_ERROR_HISTORIAL


def _nombre_archivo_subido(archivo: object) -> str:
    """Nombre original y seguro del archivo subido para mostrar y bitacorar."""
    nombre = getattr(archivo, "filename", None) or getattr(archivo, "name", None)
    if not isinstance(nombre, str) or not nombre.strip():
        return "archivo.xlsx"
    limpio = nombre.replace("\\", "/").strip()
    return Path(limpio).name or "archivo.xlsx"


def _tamano_subido(archivo: object) -> int:
    """Tamaño del archivo subido sin leer su contenido completo (RF-33)."""
    size = getattr(archivo, "size", None)
    if (
        isinstance(size, (int, float))
        and not isinstance(size, bool)
        and size >= 0
    ):
        return int(size)
    fichero = getattr(archivo, "file", None)
    if fichero is None:
        raise ValueError("El archivo subido no tiene contenido legible.")
    try:
        fichero.seek(0, 2)
        tamano = int(fichero.tell())
    finally:
        try:
            fichero.seek(0)
        except Exception:
            pass
    if tamano < 0:
        raise ValueError("El archivo subido no tiene contenido legible.")
    return tamano


def _url_exportacion(nombre: str, headers: object) -> str:
    """URL de descarga hacia el backend que atendió la conexión (dev y prod)."""
    host = (getattr(headers, "host", "") or "").strip()
    origen = (getattr(headers, "origin", "") or "").strip()
    if not host and origen:
        host = origen.split("://", 1)[1] if "://" in origen else origen
    if host:
        esquema = "https" if origen.startswith("https://") else "http"
        return f"{esquema}://{host}/exportaciones/{nombre}"
    return f"/exportaciones/{nombre}"


def _leer_contenido_subido(archivo: object) -> bytes:
    """Lee los bytes del archivo subido sin modificar el original (RF-37)."""
    fichero = getattr(archivo, "file", None)
    if fichero is None:
        raise ValueError("El archivo subido no tiene contenido legible.")
    try:
        fichero.seek(0)
    except Exception:
        pass
    datos = fichero.read()
    if isinstance(datos, str):
        return datos.encode("utf-8")
    if not isinstance(datos, (bytes, bytearray)):
        raise ValueError("El archivo subido no tiene contenido legible.")
    return bytes(datos)


def _descripcion_duplicado_importacion(duplicado: object) -> str:
    """Texto legible en español de un duplicado detectado en el lote (RF-34)."""
    tipo = (
        "Reactivo"
        if getattr(duplicado, "tipo", "") == "reactivo"
        else "Material bibliográfico"
    )
    nombre = getattr(duplicado, "nombre", None)
    nombre_visible = str(nombre).strip() if nombre is not None else "Sin nombre"
    if not nombre_visible:
        nombre_visible = "Sin nombre"
    fila = getattr(duplicado, "fila", None)
    sufijo_fila = f" (fila {fila})" if isinstance(fila, int) else ""
    coincide = bool(getattr(duplicado, "coincide_con_existente", False))
    repeticiones = getattr(duplicado, "repeticiones_en_lote", 1)
    if coincide and isinstance(repeticiones, int) and repeticiones > 1:
        motivo = "coincide con un registro existente y con otra fila del lote"
    elif coincide:
        motivo = "coincide con un registro existente"
    elif isinstance(repeticiones, int) and repeticiones > 1:
        motivo = f"coincide con {repeticiones} filas del lote"
    else:
        motivo = "coincide con el lote"
    return f"{tipo}: «{nombre_visible}»{sufijo_fila} {motivo}."


def _resumen_importacion_dict(
    resumen: object, nombre_archivo: str
) -> dict[str, Any]:
    """Convierte el resumen de importación en un diccionario serializable (RF-34)."""
    registros = [
        dict(registro) for registro in getattr(resumen, "registros", [])
    ]
    avisos = []
    for aviso in getattr(resumen, "detalle_avisos", []):
        fila = getattr(aviso, "fila", None)
        hoja = getattr(aviso, "hoja", "")
        mensaje = getattr(aviso, "mensaje", "")
        avisos.append(
            {
                "hoja": hoja,
                "fila": fila,
                "mensaje": f"Fila {fila if fila is not None else '?'} de «{hoja}»: {mensaje}",
            }
        )
    duplicados = [
        {"texto": _descripcion_duplicado_importacion(duplicado)}
        for duplicado in getattr(resumen, "detalle_duplicados", [])
    ]
    return {
        "nombre_archivo": nombre_archivo
        or getattr(resumen, "nombre_archivo", "")
        or "",
        "leidas": int(getattr(resumen, "leidas", 0) or 0),
        "validas": int(getattr(resumen, "validas", 0) or 0),
        "avisos": int(getattr(resumen, "avisos", 0) or 0),
        "duplicados": int(getattr(resumen, "duplicados", 0) or 0),
        "registros": registros,
        "detalle_avisos": avisos,
        "detalle_duplicados": duplicados,
        "abortada_causa": getattr(resumen, "abortada_causa", None),
        "abortada_tipo": getattr(resumen, "abortada_tipo", None),
    }


class EstadoConsulta(rx.State):
    """Estado único de la pantalla de consulta con dos secciones independientes."""

    # --- Sección y navegación ---
    seccion_activa: str = SECCION_REACTIVOS
    drawer_abierto: bool = False

    # --- Datos crudos y estado de carga por sección ---
    reactivos_datos: list[dict[str, Any]] = []
    biblioteca_datos: list[dict[str, Any]] = []
    reactivos_cargado: bool = False
    biblioteca_cargado: bool = False
    reactivos_error: str | None = None
    biblioteca_error: str | None = None

    # --- Historial de cambios (RF-7, RF-8) ---
    historial_datos: list[dict[str, Any]] = []
    historial_cargado: bool = False
    historial_error: str | None = None
    h_pagina: int = 1

    # --- Limpieza del historial (RF-9 a RF-18) ---
    limpieza_historial_abierta: bool = False
    limpieza_historial_conteo: int = 0
    limpieza_historial_error: str | None = None
    historial_anuncio: str = ""

    # --- Filtros independientes de Reactivos (RF-8, RF-26) ---
    r_busqueda: str = ""
    r_zona: str | None = None
    r_ubicacion: str | None = None
    r_riesgo_alto: bool = False
    r_solo_stock_bajo: bool = False
    r_pagina: int = 1

    # --- Filtros independientes de Biblioteca (RF-9) ---
    b_busqueda: str = ""
    b_categoria: str | None = None
    b_pagina: int = 1

    # --- Ficha de detalle (RF-38, RF-42; spec 005 RF-7) ---
    ficha_abierta: bool = False
    ficha_origen: str | None = None
    ficha_id: int | None = None
    ficha_modo: str = FICHA_MODO_DETALLE

    # --- Formularios de creación y edición (RF-9 a RF-15, RF-23) ---
    formulario_abierto: bool = False
    formulario_modo: str = "crear"
    formulario_origen: str | None = None
    formulario_id: int | None = None
    formulario_campos: dict[str, Any] = {}
    formulario_errores: dict[str, str] = {}
    formulario_catalogo_entradas: dict[str, str] = {}
    formulario_catalogo_errores: dict[str, str] = {}
    formulario_catalogo_opciones_extra: dict[str, list[str]] = {}

    # --- Eliminación con confirmación (RF-16) ---
    eliminacion_abierto: bool = False
    eliminacion_id: int | None = None
    eliminacion_nombre: str | None = None
    eliminacion_origen: str | None = None
    eliminacion_error: str | None = None

    # --- Descuento de consumo (RF-17, RF-18) ---
    descuento_abierto: bool = False
    descuento_id: int | None = None
    descuento_cantidad: str = ""
    descuento_error: str | None = None
    descuento_unidad: str | None = None
    descuento_cantidad_disponible: float | None = None
    descuento_nombre: str | None = None

    # --- Exportación .xlsx (RF-27 a RF-31) ---
    exportacion_error: str | None = None

    # --- Importación .xlsx (RF-32 a RF-37) ---
    importacion_abierto: bool = False
    importacion_paso: str = "inactivo"
    importacion_archivo: str = ""
    importacion_resumen: dict[str, Any] = {}
    importacion_error: str | None = None

    # --- Responsable activo (RF-1 a RF-4) ---
    responsable_activo: str | None = None
    responsables: list[str] = []
    responsable_entrada: str = ""
    responsable_error: str | None = None
    popover_responsable_abierto: bool = False
    popover_responsable_instancia: str = "sidebar"
    aviso_responsable_modal: str | None = None
    ancho_ventana: int = 1280
    # Recordado por navegador en `localStorage`; Reflex tolera almacenamiento bloqueado.
    responsable_recordado: str = rx.LocalStorage(
        "", name=CLAVE_ALMACENAMIENTO_RESPONSABLE
    )

    # --- Renombrado de valores de catálogo (RF-7 a RF-15) ---
    renombrado_catalogo_abierto: bool = False
    renombrado_catalogo_clave: str | None = None
    renombrado_catalogo_valor_actual: str = ""
    renombrado_catalogo_valor_nuevo: str = ""
    renombrado_catalogo_total: int = 0
    renombrado_catalogo_error: str | None = None

    # --- Renombrar y eliminar responsables (RF-27, RF-28, RF-30) ---
    responsable_renombrar_abierto: bool = False
    responsable_a_renombrar: str | None = None
    responsable_nombre_nuevo: str = ""
    responsable_renombrar_error: str | None = None
    responsable_eliminar_abierto: bool = False
    responsable_a_eliminar: str | None = None
    responsable_eliminar_entradas: int = 0
    responsable_eliminar_error: str | None = None

    # ------------------------------------------------------------------
    # Carga de datos
    # ------------------------------------------------------------------

    def _validar_filtros_vigentes(self) -> None:
        """Restablece filtros que apuntan a valores inexistentes (RF-15, RF-18).

        Se ejecuta tras cargar o recargar los datos de una sección (incluidas
        las recargas posteriores a escrituras y renombrados): si un filtro de
        zona, ubicación por par zona-ubicación o categoría de Biblioteca apunta
        a una clase que ya no existe, vuelve a su valor sin filtro y a la
        página 1, conservando el resto de filtros.
        """
        reactivos = (
            self.reactivos_datos
            if self.reactivos_cargado and self.reactivos_error is None
            else None
        )
        libros = (
            self.biblioteca_datos
            if self.biblioteca_cargado and self.biblioteca_error is None
            else None
        )
        if reactivos is None and libros is None:
            return
        actuales_r = self._filtros_reactivos_actuales()
        actuales_b = self._filtros_biblioteca_actuales()
        nuevos_r, nuevos_b = filtros.validar_filtros_vigentes(
            actuales_r,
            actuales_b,
            reactivos=reactivos,
            libros=libros,
        )
        if nuevos_r != actuales_r:
            self._aplicar_filtros_reactivos(nuevos_r)
        if nuevos_b != actuales_b:
            self._aplicar_filtros_biblioteca(nuevos_b)

    def _cargar_reactivos(self) -> None:
        filas, error = _leer_seccion(SECCION_REACTIVOS)
        if error is None:
            self.reactivos_datos = filas
            self.reactivos_cargado = True
            self.reactivos_error = None
            self._validar_filtros_vigentes()
        else:
            self.reactivos_datos = []
            self.reactivos_cargado = False
            self.reactivos_error = error

    def _cargar_biblioteca(self) -> None:
        filas, error = _leer_seccion(SECCION_BIBLIOTECA)
        if error is None:
            self.biblioteca_datos = filas
            self.biblioteca_cargado = True
            self.biblioteca_error = None
            self._validar_filtros_vigentes()
        else:
            self.biblioteca_datos = []
            self.biblioteca_cargado = False
            self.biblioteca_error = error

    def _cargar_historial(self) -> None:
        filas, error = _leer_historial()
        if error is None:
            self.historial_datos = filas
            self.historial_cargado = True
            self.historial_error = None
        else:
            self.historial_datos = []
            self.historial_cargado = False
            self.historial_error = error

    def _asegurar_carga(self, seccion: str) -> None:
        """Carga una sección solo si todavía no se ha cargado ni fallado."""
        if seccion == SECCION_REACTIVOS:
            if not self.reactivos_cargado and self.reactivos_error is None:
                self._cargar_reactivos()
        elif seccion == SECCION_BIBLIOTECA:
            if not self.biblioteca_cargado and self.biblioteca_error is None:
                self._cargar_biblioteca()
        elif seccion == SECCION_HISTORIAL:
            if not self.historial_cargado and self.historial_error is None:
                self._cargar_historial()
        elif seccion == SECCION_CATALOGOS:
            # Los catálogos son derivados: comparten los datos ya cargados.
            self._asegurar_carga(SECCION_REACTIVOS)
            self._asegurar_carga(SECCION_BIBLIOTECA)

    @rx.event
    def cargar_inventario(self) -> None:
        """Carga inicial de la página (`on_load`): recarga secciones y bitácora (RF-45).

        Se recargan siempre Reactivos, Biblioteca y el Historial de Cambios en
        cada `on_load`, aunque la sesión conserve datos de una visita anterior,
        para reflejar una recarga del inventario desde consola al refrescar la
        vista. Cada sección se lee y actualiza de forma independiente; un error
        en una no impide cargar las otras y mantiene el mensaje en español de
        RF-47 para «Reintentar».
        """
        try:
            db.migrar_esquema()
        except Exception:
            pass
        try:
            exportacion.limpiar_temporales(momento=datetime.now())
        except Exception:
            pass
        self.historial_anuncio = ""
        if self.limpieza_historial_abierta:
            self._limpiar_estado_limpieza_historial()
            self.aviso_responsable_modal = None
        self._cargar_reactivos()
        self._cargar_biblioteca()
        self._cargar_historial()
        self._cargar_responsables()
        self._restaurar_responsable()

    # ------------------------------------------------------------------
    # Exportación .xlsx (RF-27 a RF-31)
    # ------------------------------------------------------------------

    def _descargar_exportacion(
        self,
        filas: list[dict[str, Any]],
        columnas: tuple[tuple[str, str], ...],
        hoja: str,
        vista: str,
    ):
        """Genera el archivo temporal y devuelve el evento de descarga en español."""
        try:
            ruta = exportacion.exportar_vista(
                filas, columnas, hoja, vista, datetime.now()
            )
        except Exception:
            self.exportacion_error = (
                "No se pudo generar el archivo .xlsx. Inténtalo de nuevo."
            )
            return None
        self.exportacion_error = None
        url = _url_exportacion(ruta.name, self.router.headers)
        # Se crea el enlace en el cliente para que la URL absoluta apunte al
        # backend que atendió la conexión, también en desarrollo (puerto aparte).
        descarga = (
            "(() => {"
            "const a = document.createElement('a');"
            f"a.href = {json.dumps(url)};"
            f"a.download = {json.dumps(ruta.name)};"
            "a.hidden = true;"
            "document.body.appendChild(a);"
            "a.click();"
            "a.remove();"
            "})()"
        )
        return rx.call_script(descarga)

    @rx.event
    def exportar_reactivos(self):
        """Exporta la vista filtrada completa de Reactivos a `.xlsx` (RF-27, RF-31)."""
        try:
            filtrados = filtros.filtrar_reactivos(
                self.reactivos_datos, self._filtros_reactivos_actuales()
            )
            ordenados = filtros.ordenar_reactivos(filtrados)
        except Exception:
            self.exportacion_error = (
                "No se pudo generar el archivo .xlsx. Inténtalo de nuevo."
            )
            return None
        return self._descargar_exportacion(
            ordenados,
            exportacion.COLUMNAS_REACTIVOS,
            "Reactivos",
            "reactivos",
        )

    @rx.event
    def exportar_biblioteca(self):
        """Exporta la vista filtrada completa de Biblioteca a `.xlsx` (RF-28, RF-31)."""
        try:
            filtrados = filtros.filtrar_biblioteca(
                self.biblioteca_datos, self._filtros_biblioteca_actuales()
            )
            ordenados = filtros.ordenar_biblioteca(filtrados)
        except Exception:
            self.exportacion_error = (
                "No se pudo generar el archivo .xlsx. Inténtalo de nuevo."
            )
            return None
        return self._descargar_exportacion(
            ordenados,
            exportacion.COLUMNAS_BIBLIOTECA,
            "Biblioteca",
            "biblioteca",
        )

    @rx.event
    def exportar_historial(self):
        """Exporta la bitácora completa de la más reciente a la más antigua (RF-29, RF-31)."""
        return self._descargar_exportacion(
            list(self.historial_datos),
            exportacion.COLUMNAS_HISTORIAL,
            "Historial de Cambios",
            "historial",
        )

    # ------------------------------------------------------------------
    # Importación .xlsx (RF-32 a RF-37)
    # ------------------------------------------------------------------

    def _limpiar_estado_importacion(self) -> None:
        """Reinicia el estado transitorio del flujo de importación."""
        self.importacion_abierto = False
        self.importacion_paso = "inactivo"
        self.importacion_archivo = ""
        self.importacion_resumen = {}
        self.importacion_error = None

    def _registrar_error_importacion(
        self, mensaje: str, *, archivo: str | None = None
    ) -> None:
        """Muestra un error de importación en español sin escribir ni dejar trazas."""
        self.importacion_abierto = True
        self.importacion_paso = "error"
        self.importacion_error = mensaje
        self.importacion_resumen = {}
        if archivo is not None:
            self.importacion_archivo = archivo

    @rx.event
    def abrir_importacion(self):
        """Abre el flujo de importación si hay responsable activo (RF-32, RF-4)."""
        if self.exigir_responsable_activo() is None:
            self.importacion_abierto = False
            self.importacion_paso = "inactivo"
            return None
        self._limpiar_estado_importacion()
        self.importacion_abierto = True
        self.importacion_paso = "inactivo"
        self.responsable_error = None
        return rx.clear_selected_files(ID_UPLOAD_IMPORTACION)

    def _procesar_archivos_importacion(self, archivos: object) -> None:
        """Valida un archivo subido y prepara el resumen previo sin escribir (RF-33, RF-34)."""
        if self.exigir_responsable_activo() is None:
            self._limpiar_estado_importacion()
            return
        try:
            lista = list(archivos) if archivos is not None else []
        except TypeError:
            lista = []
        if len(lista) != 1:
            self._registrar_error_importacion(
                "Selecciona un único archivo .xlsx para importar."
            )
            return

        archivo = lista[0]
        nombre = _nombre_archivo_subido(archivo)
        try:
            tamano = _tamano_subido(archivo)
        except Exception:
            self._registrar_error_importacion(
                "No se pudo leer el archivo .xlsx. Inténtalo de nuevo.",
                archivo=nombre,
            )
            return
        if tamano > importacion.LIMITE_TAMANO_BYTES:
            self._registrar_error_importacion(
                f"El archivo supera el límite permitido de {importacion.LIMITE_MB} MB.",
                archivo=nombre,
            )
            return
        ruta_temporal = None
        try:
            ruta_temporal = exportacion.ruta_exportacion_nueva(
                "importacion", datetime.now()
            )
            contenido = _leer_contenido_subido(archivo)
            ruta_temporal.write_bytes(contenido)
            resumen = importacion.leer_lote(
                ruta_temporal,
                existentes={
                    "reactivos": self.reactivos_datos,
                    "biblioteca": self.biblioteca_datos,
                },
            )
        except Exception:
            self._registrar_error_importacion(
                "No se pudo leer el archivo .xlsx. Inténtalo de nuevo.",
                archivo=nombre,
            )
            return
        finally:
            if ruta_temporal is not None:
                try:
                    ruta_temporal.unlink(missing_ok=True)
                except OSError:
                    pass

        if resumen.abortada:
            self._registrar_error_importacion(
                resumen.abortada_causa
                or "No se pudo validar el archivo .xlsx.",
                archivo=nombre,
            )
            return

        self.importacion_archivo = nombre
        self.importacion_resumen = _resumen_importacion_dict(resumen, nombre)
        self.importacion_error = None
        self.importacion_paso = "resumen"
        self.importacion_abierto = True
        self.responsable_error = None

    @rx.event
    def procesar_importacion(self, archivos: list[rx.UploadFile]) -> None:
        """Recibe el archivo subido y muestra el resumen previo o el aborto (RF-32, RF-33)."""
        self._procesar_archivos_importacion(archivos)

    @rx.event
    def seleccionar_archivo(self, archivos: list[rx.UploadFile]) -> None:
        """Alias del evento de carga para el control de subida de Reflex (RF-32)."""
        self._procesar_archivos_importacion(archivos)

    @rx.var(cache=True)
    def importacion_avisos_texto(self) -> list[str]:
        """Avisos del resumen previo en español para mostrar en el diálogo (RF-34)."""
        avisos = self.importacion_resumen.get("detalle_avisos", [])
        if not isinstance(avisos, list):
            return []
        return [
            str(aviso.get("mensaje", ""))
            for aviso in avisos
            if isinstance(aviso, dict)
        ]

    @rx.var(cache=True)
    def importacion_duplicados_texto(self) -> list[str]:
        """Duplicados detectados en el resumen previo, en español (RF-34)."""
        duplicados = self.importacion_resumen.get("detalle_duplicados", [])
        if not isinstance(duplicados, list):
            return []
        return [
            str(duplicado.get("texto", ""))
            for duplicado in duplicados
            if isinstance(duplicado, dict)
        ]

    @rx.var(cache=True)
    def importacion_leidas(self) -> int:
        """Número de filas leídas del lote en el resumen previo."""
        return int(self.importacion_resumen.get("leidas", 0) or 0)

    @rx.var(cache=True)
    def importacion_validas(self) -> int:
        """Número de filas válidas del lote en el resumen previo."""
        return int(self.importacion_resumen.get("validas", 0) or 0)

    @rx.var(cache=True)
    def importacion_avisos(self) -> int:
        """Número de avisos del lote en el resumen previo."""
        return int(self.importacion_resumen.get("avisos", 0) or 0)

    @rx.var(cache=True)
    def importacion_duplicados(self) -> int:
        """Número de duplicados detectados en el resumen previo."""
        return int(self.importacion_resumen.get("duplicados", 0) or 0)

    @rx.event
    def confirmar_importacion(self):
        """Confirma el lote en una transacción atómica y recarga las vistas (RF-35, RF-36, RF-19)."""
        responsable = self.exigir_responsable_activo()
        if responsable is None:
            return None
        if self.importacion_paso != "resumen" or not self.importacion_resumen:
            self._registrar_error_importacion(
                "No hay una importación pendiente de confirmar."
            )
            return None
        try:
            escritura.confirmar_importacion(
                self.importacion_resumen,
                responsable,
                datetime.now(),
            )
        except escritura.ErrorValidacionCampos as error:
            self._registrar_error_importacion(str(error))
            return None
        except escritura.ErrorValidacion as error:
            self._registrar_error_importacion(str(error))
            return None
        except Exception:
            self._registrar_error_importacion(
                "No se pudo importar el lote. Inténtalo de nuevo."
            )
            return None
        self._recargar_tras_importacion()
        self._limpiar_estado_importacion()
        self.responsable_error = None
        return rx.clear_selected_files(ID_UPLOAD_IMPORTACION)

    @rx.event
    def cancelar_importacion(self):
        """Cancela la importación tras el resumen sin escribir ni bitacorar (RF-36)."""
        try:
            escritura.cancelar_importacion(self.importacion_resumen or None)
        except Exception:
            pass
        self._limpiar_estado_importacion()
        return rx.clear_selected_files(ID_UPLOAD_IMPORTACION)

    def _recargar_tras_importacion(self) -> None:
        """Recarga Reactivos, Biblioteca y Historial conservando filtros (RF-19, RF-36)."""
        self._cargar_reactivos()
        if self.reactivos_cargado and self.reactivos_error is None:
            self.r_pagina = self._resultado_reactivos_actual()["pagina"]
        self._cargar_biblioteca()
        if self.biblioteca_cargado and self.biblioteca_error is None:
            self.b_pagina = self._resultado_biblioteca_actual()["pagina"]
        self._cargar_historial()

    # ------------------------------------------------------------------
    # Responsable activo (RF-1 a RF-4)
    # ------------------------------------------------------------------

    def _cargar_responsables(self) -> None:
        """Lee la lista compartida de responsables desde la base de datos."""
        try:
            self.responsables = escritura.listar_responsables()
        except Exception:
            self.responsables = []

    def _restaurar_responsable(self) -> None:
        """Restaura el responsable recordado solo si sigue existiendo en la tabla."""
        encontrado = _buscar_responsable(
            self.responsable_recordado, self.responsables
        )
        if encontrado is None:
            self.responsable_activo = None
            if (self.responsable_recordado or "").strip():
                self.responsable_recordado = ""
            self.responsable_error = None
            return
        self.responsable_activo = encontrado
        self.responsable_recordado = encontrado
        self.responsable_error = None

    @rx.event
    def cargar_responsables(self) -> None:
        """Recarga los responsables conocidos desde la base de datos compartida."""
        self._cargar_responsables()

    @rx.event
    def restaurar_responsable(self) -> None:
        """Recarga la tabla y valida el nombre recordado al cargar la página (RF-3)."""
        self._cargar_responsables()
        self._restaurar_responsable()

    def _aplicar_seleccion_responsable(self, nombre: str | None) -> None:
        """Aplica una selección o limpieza y cierra el popover solo con éxito."""
        if nombre in (None, "", VALOR_SIN_RESPONSABLE):
            self.responsable_activo = None
            self.responsable_recordado = ""
            self.responsable_error = None
            self.popover_responsable_abierto = False
            return
        if not self.responsables:
            self._cargar_responsables()
        encontrado = _buscar_responsable(nombre, self.responsables)
        if encontrado is None:
            self.responsable_error = "Selecciona un responsable válido de la lista."
            return
        self.responsable_activo = encontrado
        self.responsable_recordado = encontrado
        self.responsable_error = None
        self.aviso_responsable_modal = None
        self.popover_responsable_abierto = False

    @rx.event
    def actualizar_ancho_ventana(self, ancho: int = 1280, alto: int = 0) -> None:
        """Registra el ancho de ventana para distinguir escritorio y móvil (RF-19)."""
        try:
            self.ancho_ventana = int(ancho)
        except (TypeError, ValueError):
            self.ancho_ventana = 1280

    @rx.event
    def inicializar_ancho_ventana(self) -> Any:
        """Solicita al cliente el ancho inicial de la ventana (RF-19, RF-20)."""
        return rx.call_script(
            "window.innerWidth",
            callback=EstadoConsulta.actualizar_ancho_ventana,
        )

    @rx.var(cache=True)
    def es_movil(self) -> bool:
        """`True` cuando el ancho de ventana entra en el breakpoint móvil (RF-19)."""
        return self.ancho_ventana <= 768

    @rx.event
    def abrir_popover_responsable(self, abierto: bool | None = True) -> None:
        """Abre el popover del responsable en la instancia visible (RF-19)."""
        valor = True if abierto is None else bool(abierto)
        self.popover_responsable_abierto = valor
        if valor:
            self.popover_responsable_instancia = "drawer" if self.es_movil else "sidebar"

    @rx.event
    def cerrar_popover_responsable(self) -> None:
        """Cierra el popover del responsable (Escape, clic fuera o selección)."""
        self.popover_responsable_abierto = False

    @rx.event
    def seleccionar_responsable(self, nombre: str | None = None) -> None:
        """Elige un responsable conocido como activo y cierra el popover (RF-1, RF-3)."""
        self._aplicar_seleccion_responsable(nombre)

    @rx.event
    def elegir_responsable(self, nombre: str | None = None) -> None:
        """Elige un responsable desde la lista del popover y lo cierra si acierta."""
        self._aplicar_seleccion_responsable(nombre)

    @rx.event
    def cambiar_responsable_entrada(self, valor: str = "") -> None:
        """Actualiza el campo de nombre nuevo y limpia el error anterior (RF-2)."""
        self.responsable_entrada = valor
        if self.responsable_error:
            self.responsable_error = None

    @rx.event
    def agregar_responsable(self) -> Any:
        """Valida y agrega un nombre nuevo; cierra el popover solo con éxito (RF-18)."""
        try:
            normalizado = escritura.agregar_responsable(
                self.responsable_entrada, datetime.now()
            )
        except ValueError as error:
            self.responsable_error = str(error) or "El nombre del responsable no es válido."
            return rx.call_script(_script_enfocar_entrada_responsable())
        except Exception:
            self.responsable_error = (
                "No se pudo agregar el responsable. Inténtalo de nuevo."
            )
            return rx.call_script(_script_enfocar_entrada_responsable())
        self._cargar_responsables()
        self.responsable_activo = normalizado
        self.responsable_recordado = normalizado
        self.responsable_entrada = ""
        self.responsable_error = None
        self.popover_responsable_abierto = False
        return None

    def _limpiar_estado_renombrar_responsable(self) -> None:
        self.responsable_renombrar_abierto = False
        self.responsable_a_renombrar = None
        self.responsable_nombre_nuevo = ""
        self.responsable_renombrar_error = None

    def _limpiar_estado_eliminar_responsable(self) -> None:
        self.responsable_eliminar_abierto = False
        self.responsable_a_eliminar = None
        self.responsable_eliminar_entradas = 0
        self.responsable_eliminar_error = None

    @rx.var(cache=True)
    def responsable_eliminar_mensaje(self) -> str:
        """Aviso en español de confirmación de eliminación de responsable (RF-30)."""
        nombre = self.responsable_a_eliminar or ""
        es_activo = bool(
            nombre
            and self.responsable_activo
            and clave_responsable(self.responsable_activo)
            == clave_responsable(nombre)
        )
        return mensaje_eliminar_responsable(
            nombre,
            es_activo=es_activo,
            entradas=self.responsable_eliminar_entradas,
        )

    def _responsable_conocido(self, nombre: str | None) -> str | None:
        encontrado = _buscar_responsable(nombre, self.responsables)
        if encontrado is None:
            self._cargar_responsables()
            encontrado = _buscar_responsable(nombre, self.responsables)
        return encontrado

    @rx.event
    def abrir_renombrar_responsable(self, nombre: str | None = None) -> None:
        """Abre el diálogo de renombrado con el nombre actual precargado (RF-27, RF-28)."""
        if self.exigir_responsable_activo() is None:
            return
        encontrado = self._responsable_conocido(nombre)
        if encontrado is None:
            self.responsable_error = "El responsable indicado ya no existe."
            return
        self._limpiar_estado_eliminar_responsable()
        self._limpiar_estado_renombrar_responsable()
        self.responsable_renombrar_abierto = True
        self.responsable_a_renombrar = encontrado
        self.responsable_nombre_nuevo = encontrado
        self.responsable_renombrar_error = None
        self.aviso_responsable_modal = None
        self.responsable_error = None
        self.popover_responsable_abierto = False

    @rx.event
    def cambiar_nombre_nuevo_responsable(self, valor: str = "") -> None:
        """Actualiza el nombre nuevo del diálogo de renombrado (RF-28)."""
        self.responsable_nombre_nuevo = valor or ""
        self.responsable_renombrar_error = None

    @rx.event
    def cancelar_renombrar_responsable(self, abierto: bool | None = None) -> None:
        """Cancela el renombrado de responsable sin modificar la tabla (RF-28)."""
        self._limpiar_estado_renombrar_responsable()
        self.aviso_responsable_modal = None

    @rx.event
    def confirmar_renombrar_responsable(self) -> None:
        """Valida y renombra el responsable sin generar bitácora (RF-28, RF-29)."""
        responsable = self.exigir_responsable_activo()
        if responsable is None:
            if self.responsable_renombrar_abierto:
                self.responsable_renombrar_error = (
                    self.aviso_responsable_modal
                    or self.responsable_error
                    or MENSAJE_SELECCIONAR_RESPONSABLE
                )
            return
        if not self.responsable_renombrar_abierto or not self.responsable_a_renombrar:
            return
        nombre_anterior = self.responsable_a_renombrar
        try:
            resultado = escritura.renombrar_responsable(
                nombre_anterior,
                self.responsable_nombre_nuevo,
                datetime.now(),
            )
        except (
            escritura.ErrorResponsableDuplicado,
            escritura.ErrorValidacion,
            escritura.ErrorNoEncontrado,
        ) as error:
            self.responsable_renombrar_error = str(error)
            return
        except Exception:
            self.responsable_renombrar_error = (
                "No se pudo renombrar el responsable. Inténtalo de nuevo."
            )
            return
        nuevo = resultado if isinstance(resultado, str) else nombre_anterior
        self._cargar_responsables()
        if (
            self.responsable_activo
            and clave_responsable(self.responsable_activo)
            == clave_responsable(nombre_anterior)
        ):
            self.responsable_activo = nuevo
            self.responsable_recordado = nuevo
        self._limpiar_estado_renombrar_responsable()
        self.aviso_responsable_modal = None
        self.responsable_error = None

    @rx.event
    def abrir_eliminar_responsable(self, nombre: str | None = None) -> None:
        """Abre la confirmación de eliminación con los avisos de bitácora (RF-30)."""
        if self.exigir_responsable_activo() is None:
            return
        encontrado = self._responsable_conocido(nombre)
        if encontrado is None:
            self.responsable_error = "El responsable indicado ya no existe."
            return
        try:
            entradas = escritura.contar_entradas_responsable(encontrado)
        except Exception:
            self.responsable_error = (
                "No se pudo preparar la eliminación del responsable. Inténtalo de nuevo."
            )
            return
        self._limpiar_estado_renombrar_responsable()
        self._limpiar_estado_eliminar_responsable()
        self.responsable_eliminar_abierto = True
        self.responsable_a_eliminar = encontrado
        self.responsable_eliminar_entradas = int(entradas)
        self.responsable_eliminar_error = None
        self.aviso_responsable_modal = None
        self.responsable_error = None
        self.popover_responsable_abierto = False

    @rx.event
    def cancelar_eliminar_responsable(self, abierto: bool | None = None) -> None:
        """Cancela la eliminación de responsable sin modificar datos (RF-30)."""
        self._limpiar_estado_eliminar_responsable()
        self.aviso_responsable_modal = None

    @rx.event
    def confirmar_eliminar_responsable(self) -> None:
        """Elimina el responsable sin tocar la bitácora y limpia el activo (RF-30)."""
        responsable = self.exigir_responsable_activo()
        if responsable is None:
            if self.responsable_eliminar_abierto:
                self.responsable_eliminar_error = (
                    self.aviso_responsable_modal
                    or self.responsable_error
                    or MENSAJE_SELECCIONAR_RESPONSABLE
                )
            return
        if not self.responsable_eliminar_abierto or not self.responsable_a_eliminar:
            return
        objetivo = self.responsable_a_eliminar
        try:
            eliminado = escritura.eliminar_responsable(
                objetivo,
                datetime.now(),
            )
        except (
            escritura.ErrorValidacion,
            escritura.ErrorNoEncontrado,
        ) as error:
            self.responsable_eliminar_error = str(error)
            return
        except Exception:
            self.responsable_eliminar_error = (
                "No se pudo eliminar el responsable. Inténtalo de nuevo."
            )
            return
        era_activo = bool(
            self.responsable_activo
            and clave_responsable(self.responsable_activo)
            == clave_responsable(eliminado)
        )
        self._cargar_responsables()
        if era_activo:
            self.responsable_activo = None
            self.responsable_recordado = ""
            self.aviso_responsable_modal = None
        self._limpiar_estado_eliminar_responsable()
        self.responsable_error = None

    def _hay_dialogo_modal_abierto(self) -> bool:
        """Indica si algún modal o diálogo de gestión está abierto (RF-17)."""
        return bool(
            self.ficha_abierta
            or self.formulario_abierto
            or self.renombrado_catalogo_abierto
            or self.responsable_renombrar_abierto
            or self.responsable_eliminar_abierto
            or self.limpieza_historial_abierta
        )

    def exigir_responsable_activo(self) -> str | None:
        """Devuelve el responsable activo vigente o muestra el aviso sin anidar modales.

        Antes de cualquier escritura comprueba que el responsable activo siga
        existiendo en la tabla compartida (RF-29). Si ya no existe, limpia el
        responsable activo y el recordado, muestra el aviso en español y bloquea
        la escritura. Si coincide, usa la grafía vigente de la tabla.

        Si algún modal o diálogo de gestión está abierto, el aviso se muestra
        dentro del diálogo activo (`aviso_responsable_modal`) y no se abre el
        cajón ni el popover, evitando dos modales superpuestos (RF-17, RF-20).
        Desde la vista principal mantiene el comportamiento del popover.
        """
        activo = self.responsable_activo
        if activo is not None and activo.strip():
            vigente: str | None = None
            error_lectura = False
            try:
                vigente = escritura.buscar_responsable(activo)
            except Exception:
                error_lectura = True
            if error_lectura:
                mensaje = (
                    "No se pudo comprobar el responsable activo. "
                    "Inténtalo de nuevo."
                )
                if self._hay_dialogo_modal_abierto():
                    self.aviso_responsable_modal = mensaje
                    self.responsable_error = mensaje
                    self.popover_responsable_abierto = False
                else:
                    self.aviso_responsable_modal = None
                    self.responsable_error = mensaje
                    if self.es_movil:
                        self.popover_responsable_instancia = "drawer"
                        self.drawer_abierto = True
                    else:
                        self.popover_responsable_instancia = "sidebar"
                    self.popover_responsable_abierto = True
                return None
            if vigente is not None:
                self.responsable_activo = vigente
                self.responsable_recordado = vigente
                self.aviso_responsable_modal = None
                if self.responsable_error == MENSAJE_SELECCIONAR_RESPONSABLE:
                    self.responsable_error = None
                return vigente
            # El responsable activo ya no existe en la tabla compartida (RF-29).
            self.responsable_activo = None
            self.responsable_recordado = ""
            self._cargar_responsables()
        else:
            self.responsable_activo = None
            self.responsable_recordado = ""
        if self._hay_dialogo_modal_abierto():
            self.aviso_responsable_modal = MENSAJE_SELECCIONAR_RESPONSABLE
            self.responsable_error = MENSAJE_SELECCIONAR_RESPONSABLE
            self.popover_responsable_abierto = False
            return None
        self.aviso_responsable_modal = None
        self.responsable_error = MENSAJE_SELECCIONAR_RESPONSABLE
        if self.es_movil:
            self.popover_responsable_instancia = "drawer"
            self.drawer_abierto = True
        else:
            self.popover_responsable_instancia = "sidebar"
        self.popover_responsable_abierto = True
        return None

    @rx.var(cache=True)
    def responsable_valor(self) -> str:
        """Valor del selector de responsable: nombre activo o centinela sin selección."""
        return self.responsable_activo or VALOR_SIN_RESPONSABLE

    @rx.var(cache=True)
    def puede_escribir(self) -> bool:
        """`True` si hay responsable activo y por tanto se permiten escrituras (RF-4)."""
        return bool(self.responsable_activo and self.responsable_activo.strip())

    @rx.var(cache=True)
    def mensaje_sin_responsable(self) -> str:
        """Mensaje en español de RF-4 cuando no hay responsable activo."""
        return "" if self.puede_escribir else MENSAJE_SELECCIONAR_RESPONSABLE

    @rx.var(cache=True)
    def eliminacion_mensaje(self) -> str:
        """Texto de confirmación que nombra el registro y advierte que es definitiva (RF-16)."""
        nombre = (self.eliminacion_nombre or "").strip() or "este registro"
        return (
            f"¿Seguro que quieres eliminar «{nombre}»? "
            "Esta acción es definitiva y no se puede deshacer."
        )

    @rx.var(cache=True)
    def descuento_disponible_texto(self) -> str:
        """Cantidad disponible del reactivo con su unidad cuando existe (RF-17)."""
        if self.descuento_cantidad_disponible is None:
            return formato.SIN_DATO
        texto = formato.numero_a_texto(self.descuento_cantidad_disponible)
        unidad = (self.descuento_unidad or "").strip()
        return f"{texto} {unidad}" if unidad else texto

    # ------------------------------------------------------------------
    # Formularios de creación y edición (RF-9 a RF-15, RF-23)
    # ------------------------------------------------------------------

    def _limpiar_estado_formulario(self) -> None:
        """Reinicia el estado transitorio del formulario al cerrarlo."""
        self.formulario_abierto = False
        self.formulario_errores = {}
        self.formulario_catalogo_entradas = {}
        self.formulario_catalogo_errores = {}
        self.formulario_catalogo_opciones_extra = {}

    def _origen_formulario(self, origen: str | None) -> str | None:
        if origen is None:
            return (
                self.seccion_activa
                if self.seccion_activa in SECCIONES_INVENTARIO
                else SECCION_REACTIVOS
            )
        return origen if origen in SECCIONES_INVENTARIO else None

    def _buscar_fila_por_id(
        self, origen: str, id_buscar: int | None
    ) -> dict[str, Any] | None:
        if id_buscar is None:
            return None
        filas = (
            self.reactivos_datos
            if origen == SECCION_REACTIVOS
            else self.biblioteca_datos
        )
        for fila in filas:
            if fila.get("id") == id_buscar:
                return fila
        return None

    @rx.event
    def abrir_formulario_nuevo(self, origen: str | None = None) -> None:
        """Abre el formulario de creación del origen indicado si hay responsable (RF-9, RF-4)."""
        origen_efectivo = self._origen_formulario(origen)
        if origen_efectivo is None:
            return
        if self.exigir_responsable_activo() is None:
            return
        self._limpiar_estado_formulario()
        self.formulario_modo = "crear"
        self.formulario_origen = origen_efectivo
        self.formulario_id = None
        self.formulario_campos = _campos_formulario_nuevo(origen_efectivo)
        self.formulario_abierto = True
        self.responsable_error = None
        self.ficha_abierta = False
        self.ficha_modo = FICHA_MODO_DETALLE

    @rx.event
    def abrir_formulario_editar(
        self,
        id_registro: int | None = None,
        origen: str | None = None,
    ) -> Any:
        """Abre el formulario precargado con el registro de la ficha o indicado (RF-15, RF-4)."""
        return self._abrir_formulario_editar(id_registro, origen)

    @rx.event
    def abrir_formulario_editar_ficha(self) -> Any:
        """Abre la edición del registro de la ficha abierta (botón «Editar», RF-15)."""
        return self._abrir_formulario_editar(None, None)

    def _abrir_formulario_editar(
        self,
        id_registro: int | None,
        origen: str | None,
    ) -> Any:
        if origen is not None and origen not in SECCIONES_INVENTARIO:
            return
        if self.exigir_responsable_activo() is None:
            if self.ficha_abierta:
                return rx.call_script(
                    _script_enfocar(_ID_AVISO_RESPONSABLE_FICHA)
                )
            return
        id_efectivo = id_registro if id_registro is not None else self.ficha_id
        origen_efectivo = (
            origen
            if origen is not None
            else (
                self.ficha_origen
                if self.ficha_origen in SECCIONES_INVENTARIO
                else self._origen_formulario(None)
            )
        )
        if origen_efectivo not in SECCIONES_INVENTARIO or id_efectivo is None:
            return
        fila = self._buscar_fila_por_id(origen_efectivo, id_efectivo)
        if fila is None:
            if origen_efectivo == SECCION_REACTIVOS:
                self._cargar_reactivos()
            else:
                self._cargar_biblioteca()
            fila = self._buscar_fila_por_id(origen_efectivo, id_efectivo)
        if fila is None:
            return
        desde_ficha = (
            self.ficha_abierta
            and id_efectivo == self.ficha_id
            and origen_efectivo == self.ficha_origen
        )
        self._limpiar_estado_formulario()
        self.formulario_modo = "editar"
        self.formulario_origen = origen_efectivo
        self.formulario_id = id_efectivo
        self.formulario_campos = _campos_formulario_registro(origen_efectivo, fila)
        self.responsable_error = None
        if desde_ficha:
            self.formulario_abierto = False
            self.ficha_abierta = True
            self.ficha_modo = FICHA_MODO_EDITAR
            return rx.call_script(
                _script_enfocar(_id_foco_formulario(origen_efectivo))
            )
        self.formulario_abierto = True
        self.ficha_abierta = False
        self.ficha_modo = FICHA_MODO_DETALLE
        return None

    @rx.event
    def cerrar_formulario(self) -> Any:
        """Cierra el formulario o vuelve a la ficha en detalle si se editaba en ella."""
        desde_ficha = (
            self.ficha_abierta and self.ficha_modo == FICHA_MODO_EDITAR
        )
        self._limpiar_estado_formulario()
        if desde_ficha:
            self.ficha_modo = FICHA_MODO_DETALLE
            if self.ficha_abierta:
                return rx.call_script(_script_enfocar(_ID_FOCO_FICHA))
        return None

    @rx.event
    def cancelar_accion(self) -> Any:
        """Cancela edición o descuento; en detalle cierra la ficha (RF-7)."""
        if self.ficha_modo == FICHA_MODO_EDITAR:
            self._limpiar_estado_formulario()
            self.ficha_modo = FICHA_MODO_DETALLE
            return rx.call_script(_script_enfocar(_ID_FOCO_FICHA))
        if self.ficha_modo == FICHA_MODO_DESCUENTO:
            self._limpiar_estado_descuento()
            self.ficha_modo = FICHA_MODO_DETALLE
            return rx.call_script(_script_enfocar(_ID_FOCO_FICHA))
        self.ficha_modo = FICHA_MODO_DETALLE
        self.ficha_abierta = False
        self.aviso_responsable_modal = None
        return None

    # ------------------------------------------------------------------
    # Descuento de consumo (RF-17, RF-18)
    # ------------------------------------------------------------------

    def _limpiar_estado_descuento(self) -> None:
        self.descuento_abierto = False
        self.descuento_id = None
        self.descuento_cantidad = ""
        self.descuento_error = None
        self.descuento_unidad = None
        self.descuento_cantidad_disponible = None
        self.descuento_nombre = None

    @rx.event
    def abrir_descuento(
        self,
        id_registro: int | None = None,
        origen: str | None = None,
    ) -> Any:
        """Abre el diálogo de descuento de consumo de un reactivo (RF-17, RF-18, RF-4)."""
        return self._abrir_descuento(id_registro, origen)

    @rx.event
    def abrir_descuento_ficha(self) -> Any:
        """Abre el descuento del reactivo de la ficha abierta (botón de ficha, RF-17)."""
        return self._abrir_descuento(None, None)

    def _abrir_descuento(
        self,
        id_registro: int | None,
        origen: str | None,
    ) -> Any:
        if self.exigir_responsable_activo() is None:
            self.descuento_abierto = False
            if self.ficha_abierta:
                return rx.call_script(
                    _script_enfocar(_ID_AVISO_RESPONSABLE_FICHA)
                )
            return
        if origen is not None and origen != SECCION_REACTIVOS:
            return
        if origen is None and self.ficha_origen == SECCION_BIBLIOTECA:
            return
        id_efectivo = id_registro if id_registro is not None else self.ficha_id
        if id_efectivo is None:
            return
        fila = self._buscar_fila_por_id(SECCION_REACTIVOS, id_efectivo)
        if fila is None:
            self._cargar_reactivos()
            fila = self._buscar_fila_por_id(SECCION_REACTIVOS, id_efectivo)
        if fila is None:
            return
        desde_ficha = (
            self.ficha_abierta
            and id_efectivo == self.ficha_id
            and self.ficha_origen == SECCION_REACTIVOS
        )
        self._limpiar_estado_descuento()
        cantidad = fila.get("cantidad")
        if desde_ficha:
            self.ficha_abierta = True
            self.ficha_modo = FICHA_MODO_DESCUENTO
            self.descuento_abierto = False
        else:
            self.descuento_abierto = True
        self.descuento_id = id_efectivo
        self.descuento_cantidad = ""
        self.descuento_unidad = (
            str(fila.get("unidad")).strip()
            if fila.get("unidad") is not None
            else None
        )
        self.descuento_cantidad_disponible = (
            float(cantidad)
            if isinstance(cantidad, (int, float)) and not isinstance(cantidad, bool)
            else None
        )
        self.descuento_nombre = (
            str(fila.get("nombre")).strip()
            if fila.get("nombre") is not None
            else None
        )
        if self.descuento_cantidad_disponible is None:
            self.descuento_error = (
                "El reactivo no tiene cantidad definida; "
                "asígnala por edición antes de descontar."
            )
        self.responsable_error = None
        if desde_ficha:
            return rx.call_script(_script_enfocar(_ID_FOCO_DESCUENTO))
        return None

    @rx.event
    def cambiar_cantidad_descuento(self, valor: str = "") -> None:
        """Actualiza la cantidad a descontar y valida en vivo (RF-17)."""
        self.descuento_cantidad = valor or ""
        if self.descuento_cantidad_disponible is None:
            self.descuento_error = (
                "El reactivo no tiene cantidad definida; "
                "asígnala por edición antes de descontar."
            )
            return
        if not self.descuento_cantidad.strip():
            self.descuento_error = None
            return
        try:
            numero = validar_descuento(self.descuento_cantidad)
            aplicar_descuento(
                self.descuento_cantidad_disponible,
                numero,
                self.descuento_unidad,
            )
        except ErrorConsumo as error:
            self.descuento_error = str(error)
            return
        self.descuento_error = None

    @rx.event
    def aplicar_descuento_ui(self) -> None:
        """Aplica el descuento en servidor, recarga vistas y registra bitácora (RF-17, RF-19)."""
        responsable = self.exigir_responsable_activo()
        if responsable is None:
            return
        id_efectivo = (
            self.descuento_id if self.descuento_id is not None else self.ficha_id
        )
        if id_efectivo is None:
            return
        try:
            escritura.descontar_reactivo(
                id_efectivo,
                self.descuento_cantidad,
                responsable,
                datetime.now(),
            )
        except ErrorConsumo as error:
            self.descuento_error = str(error)
            return
        except escritura.ErrorNoEncontrado as error:
            self.descuento_error = str(error)
            return
        except escritura.ErrorValidacion as error:
            self.descuento_error = str(error)
            return
        except Exception:
            self.descuento_error = (
                "No se pudo aplicar el descuento. Inténtalo de nuevo."
            )
            return
        self._limpiar_estado_descuento()
        self.ficha_abierta = False
        self.ficha_modo = FICHA_MODO_DETALLE
        self._recargar_seccion_gestion(SECCION_REACTIVOS)

    @rx.event
    def cancelar_descuento(self, abierto: bool | None = None) -> Any:
        """Cancela el descuento sin cambios y recupera la ficha en detalle (RF-17)."""
        desde_ficha = (
            self.ficha_abierta and self.ficha_modo == FICHA_MODO_DESCUENTO
        )
        self._limpiar_estado_descuento()
        if desde_ficha:
            self.ficha_modo = FICHA_MODO_DETALLE
            return rx.call_script(_script_enfocar(_ID_FOCO_FICHA))
        return None

    # ------------------------------------------------------------------
    # Eliminación con confirmación (RF-16)
    # ------------------------------------------------------------------

    def _limpiar_estado_eliminacion(self) -> None:
        self.eliminacion_abierto = False
        self.eliminacion_id = None
        self.eliminacion_nombre = None
        self.eliminacion_origen = None
        self.eliminacion_error = None

    @rx.event
    def pedir_eliminacion(
        self,
        id_registro: int | None = None,
        origen: str | None = None,
    ) -> None:
        """Abre el diálogo de confirmación de eliminación si hay responsable (RF-16, RF-4)."""
        self._pedir_eliminacion(id_registro, origen)

    @rx.event
    def pedir_eliminacion_ficha(self) -> None:
        """Abre la confirmación de eliminación del registro de la ficha abierta (RF-16)."""
        self._pedir_eliminacion(None, None)

    def _pedir_eliminacion(
        self,
        id_registro: int | None,
        origen: str | None,
    ) -> None:
        if self.exigir_responsable_activo() is None:
            self.eliminacion_abierto = False
            if self.ficha_abierta:
                return rx.call_script(
                    _script_enfocar(_ID_AVISO_RESPONSABLE_FICHA)
                )
            return
        id_efectivo = id_registro if id_registro is not None else self.ficha_id
        origen_efectivo = (
            origen
            if origen is not None
            else (
                self.ficha_origen
                if self.ficha_origen in SECCIONES_INVENTARIO
                else self._origen_formulario(None)
            )
        )
        if origen_efectivo not in SECCIONES_INVENTARIO or id_efectivo is None:
            return
        fila = self._buscar_fila_por_id(origen_efectivo, id_efectivo)
        if fila is None:
            if origen_efectivo == SECCION_REACTIVOS:
                self._cargar_reactivos()
            else:
                self._cargar_biblioteca()
            fila = self._buscar_fila_por_id(origen_efectivo, id_efectivo)
        if fila is None:
            return
        campo_nombre = (
            "nombre" if origen_efectivo == SECCION_REACTIVOS else "titulo"
        )
        nombre = fila.get(campo_nombre)
        nombre_texto = str(nombre).strip() if nombre is not None else ""
        self.ficha_abierta = False
        self.ficha_modo = FICHA_MODO_DETALLE
        self.eliminacion_abierto = True
        self.eliminacion_id = id_efectivo
        self.eliminacion_nombre = nombre_texto or "el registro"
        self.eliminacion_origen = origen_efectivo
        self.eliminacion_error = None
        self.responsable_error = None

    @rx.event
    def cancelar_eliminacion(self, abierto: bool | None = None) -> None:
        """Cancela la eliminación (botón, Escape o clic fuera) sin cambios (RF-16)."""
        self._limpiar_estado_eliminacion()

    @rx.event
    def confirmar_eliminacion(self) -> None:
        """Confirma la eliminación en la BD, cierra la ficha y recarga las vistas (RF-16, RF-19)."""
        responsable = self.exigir_responsable_activo()
        if responsable is None:
            self.eliminacion_abierto = False
            return
        id_eliminar = (
            self.eliminacion_id
            if self.eliminacion_id is not None
            else self.ficha_id
        )
        origen = (
            self.eliminacion_origen
            if self.eliminacion_origen in SECCIONES_INVENTARIO
            else (
                self.ficha_origen
                if self.ficha_origen in SECCIONES_INVENTARIO
                else self._origen_formulario(None)
            )
        )
        if id_eliminar is None or origen not in SECCIONES_INVENTARIO:
            self.eliminacion_error = "No se pudo identificar el registro a eliminar."
            return
        try:
            if origen == SECCION_REACTIVOS:
                escritura.eliminar_reactivo(id_eliminar, responsable, datetime.now())
            else:
                escritura.eliminar_biblioteca(id_eliminar, responsable, datetime.now())
        except escritura.ErrorNoEncontrado as error:
            self.eliminacion_error = str(error)
            return
        except escritura.ErrorValidacion as error:
            self.eliminacion_error = str(error)
            return
        except Exception:
            self.eliminacion_error = (
                "No se pudo eliminar el registro. Inténtalo de nuevo."
            )
            return
        self._limpiar_estado_eliminacion()
        self.ficha_abierta = False
        self.ficha_modo = FICHA_MODO_DETALLE
        self._recargar_seccion_gestion(origen)

    @rx.event
    def cambiar_campo_formulario(self, campo: str, valor: Any = "") -> None:
        """Actualiza un campo del formulario y limpia su error anterior (RF-10, RF-11)."""
        if campo not in CAMPOS_FORMULARIO_REACTIVO and campo not in CAMPOS_FORMULARIO_BIBLIOTECA:
            return
        valor_limpio = "" if valor is None else valor
        if isinstance(valor_limpio, str) and valor_limpio in _VALORES_VACIOS_FORMULARIO:
            valor_limpio = ""
        campos = dict(self.formulario_campos)
        campos[campo] = valor_limpio
        self.formulario_campos = campos
        if campo in self.formulario_errores:
            errores = dict(self.formulario_errores)
            errores.pop(campo, None)
            self.formulario_errores = errores

    @rx.event
    def cambiar_entrada_catalogo(self, campo: str, valor: str = "") -> None:
        """Actualiza el texto inline de un desplegable extensible (RF-20)."""
        entradas = dict(self.formulario_catalogo_entradas)
        entradas[campo] = valor or ""
        self.formulario_catalogo_entradas = entradas
        errores = dict(self.formulario_catalogo_errores)
        errores.pop(campo, None)
        self.formulario_catalogo_errores = errores

    def _opciones_catalogo_campo(self, campo: str) -> list[str]:
        if campo == "zona":
            return self.catalogo_zonas
        if campo == "categoria":
            return (
                self.catalogo_categorias_biblioteca
                if self.formulario_origen == SECCION_BIBLIOTECA
                else self.catalogo_categorias_reactivo
            )
        if campo == "recipiente":
            return self.catalogo_recipientes
        if campo == "ubicacion":
            return self.catalogo_ubicaciones
        if campo == "nfpa_especifico":
            return self.catalogo_nfpa_especifico
        if campo == "unidad":
            return self.catalogo_unidades_cantidad
        if campo == "concentracion_unidad":
            return self.catalogo_unidades_concentracion
        return []

    @rx.event
    def agregar_valor_catalogo(self, campo: str) -> None:
        """Valida, normaliza y selecciona un valor nuevo en un catálogo abierto (RF-20, RF-21)."""
        texto = self.formulario_catalogo_entradas.get(campo, "")
        try:
            resuelto = resolver_valor(self._opciones_catalogo_campo(campo), texto)
        except ErrorCatalogo as error:
            errores = dict(self.formulario_catalogo_errores)
            errores[campo] = str(error)
            self.formulario_catalogo_errores = errores
            return

        opciones = self._opciones_catalogo_campo(campo)
        if not any(
            " ".join(str(opcion).split()).casefold() == resuelto.casefold()
            for opcion in opciones
        ):
            extra = dict(self.formulario_catalogo_opciones_extra)
            extra[campo] = [*extra.get(campo, []), resuelto]
            self.formulario_catalogo_opciones_extra = extra

        campos = dict(self.formulario_campos)
        campos[campo] = resuelto
        self.formulario_campos = campos
        entradas = dict(self.formulario_catalogo_entradas)
        entradas[campo] = ""
        self.formulario_catalogo_entradas = entradas
        errores = dict(self.formulario_catalogo_errores)
        errores.pop(campo, None)
        self.formulario_catalogo_errores = errores
        errores_campo = dict(self.formulario_errores)
        errores_campo.pop(campo, None)
        self.formulario_errores = errores_campo

    def _recargar_seccion_gestion(self, origen: str) -> None:
        """Recarga la sección afectada conservando filtros y ajustando la página (RF-19)."""
        if origen == SECCION_REACTIVOS:
            self._cargar_reactivos()
            if self.reactivos_cargado and self.reactivos_error is None:
                self.r_pagina = self._resultado_reactivos_actual()["pagina"]
        else:
            self._cargar_biblioteca()
            if self.biblioteca_cargado and self.biblioteca_error is None:
                self.b_pagina = self._resultado_biblioteca_actual()["pagina"]
        self._cargar_historial()

    @rx.event
    def guardar_formulario(self) -> None:
        """Valida, crea o edita en servidor y recarga las vistas conservando filtros (RF-14, RF-15, RF-19)."""
        responsable = self.exigir_responsable_activo()
        if responsable is None:
            return
        origen = self.formulario_origen
        if origen not in SECCIONES_INVENTARIO:
            return
        modo = self.formulario_modo
        if origen == SECCION_REACTIVOS:
            errores = validar_reactivo(self.formulario_campos)
        else:
            errores = validar_biblioteca(self.formulario_campos)
        if errores:
            self.formulario_errores = errores
            return

        hoy = datetime.now()
        resultado: Any = None
        try:
            if origen == SECCION_REACTIVOS:
                if modo == "editar":
                    if self.formulario_id is None:
                        return
                    resultado = escritura.editar_reactivo(
                        self.formulario_id,
                        self.formulario_campos,
                        responsable,
                        hoy,
                    )
                else:
                    resultado = escritura.crear_reactivo(
                        self.formulario_campos, responsable, hoy
                    )
            else:
                if modo == "editar":
                    if self.formulario_id is None:
                        return
                    resultado = escritura.editar_biblioteca(
                        self.formulario_id,
                        self.formulario_campos,
                        responsable,
                        hoy,
                    )
                else:
                    resultado = escritura.crear_biblioteca(
                        self.formulario_campos, responsable, hoy
                    )
        except escritura.ErrorValidacionCampos as error:
            self.formulario_errores = dict(error.errores)
            return
        except escritura.ErrorValidacion as error:
            self.formulario_errores = {"general": str(error)}
            return
        except Exception:
            self.formulario_errores = {
                "general": "No se pudo guardar el registro. Inténtalo de nuevo."
            }
            return

        self._limpiar_estado_formulario()
        self.ficha_abierta = False
        self.ficha_modo = FICHA_MODO_DETALLE
        if modo == "editar" and resultado is None:
            return
        self._recargar_seccion_gestion(origen)

    @rx.event
    def cargar_reactivos(self) -> None:
        """Recarga Reactivos y muestras desde la base de datos."""
        self._cargar_reactivos()

    @rx.event
    def cargar_biblioteca(self) -> None:
        """Recarga los datos de Biblioteca desde la base de datos."""
        self._cargar_biblioteca()

    @rx.event
    def reintentar_reactivos(self) -> None:
        """Botón «Reintentar» de la vista de Reactivos (RF-47)."""
        self._cargar_reactivos()

    @rx.event
    def reintentar_biblioteca(self) -> None:
        """Botón «Reintentar» de la vista de Biblioteca (RF-47)."""
        self._cargar_biblioteca()

    @rx.event
    def reintentar_historial(self) -> None:
        """Botón «Reintentar» de la vista Historial de Cambios (RF-7)."""
        self._cargar_historial()

    @rx.event
    def reintentar_catalogos(self) -> None:
        """Botón «Reintentar» de «Catálogos»: recarga inventario y bitácora (RF-5)."""
        self._cargar_reactivos()
        self._cargar_biblioteca()
        self._cargar_historial()

    @rx.event
    def reintentar_seccion_activa(self) -> None:
        """Botón «Reintentar» de la sección visible en ese momento."""
        if self.seccion_activa == SECCION_BIBLIOTECA:
            self._cargar_biblioteca()
        elif self.seccion_activa == SECCION_HISTORIAL:
            self._cargar_historial()
        elif self.seccion_activa == SECCION_CATALOGOS:
            self.reintentar_catalogos()
        else:
            self._cargar_reactivos()

    # ------------------------------------------------------------------
    # Sección y drawer
    # ------------------------------------------------------------------

    @rx.event
    def cambiar_seccion(self, seccion: str) -> None:
        """Cambia de sección conservando filtros y poniendo la mostrada en página 1."""
        if seccion not in SECCIONES:
            return
        if seccion == SECCION_HISTORIAL:
            self.h_pagina = 1
        elif seccion == SECCION_CATALOGOS:
            pass
        else:
            nuevos_r, nuevos_b = filtros.cambiar_seccion(
                seccion,
                self._filtros_reactivos_actuales(),
                self._filtros_biblioteca_actuales(),
            )
            self._aplicar_filtros_reactivos(nuevos_r)
            self._aplicar_filtros_biblioteca(nuevos_b)
        self.seccion_activa = seccion
        self.drawer_abierto = False
        self.historial_anuncio = ""
        if self.limpieza_historial_abierta:
            self._limpiar_estado_limpieza_historial()
            self.aviso_responsable_modal = None
        if self.popover_responsable_instancia == "drawer":
            self.popover_responsable_abierto = False
        self._asegurar_carga(seccion)

    @rx.event
    def abrir_drawer(self) -> None:
        """Abre el panel lateral de navegación en móvil (RF-7)."""
        self.drawer_abierto = True

    @rx.event
    def cerrar_drawer(self) -> None:
        """Cierra el panel lateral de navegación en móvil (RF-7)."""
        self.drawer_abierto = False
        if self.popover_responsable_instancia == "drawer":
            self.popover_responsable_abierto = False

    @rx.event
    def alternar_drawer(self) -> None:
        """Alterna la visibilidad del panel lateral de navegación."""
        self.drawer_abierto = not self.drawer_abierto

    # ------------------------------------------------------------------
    # Filtros: traducción entre campos de estado y dataclasses puras
    # ------------------------------------------------------------------

    def _filtros_reactivos_actuales(self) -> FiltrosReactivos:
        return FiltrosReactivos(
            busqueda=self.r_busqueda,
            zona=self.r_zona,
            ubicacion=self.r_ubicacion,
            riesgo_alto=self.r_riesgo_alto,
            solo_stock_bajo=self.r_solo_stock_bajo,
            pagina=self.r_pagina,
        )

    def _filtros_biblioteca_actuales(self) -> FiltrosBiblioteca:
        return FiltrosBiblioteca(
            busqueda=self.b_busqueda,
            categoria=self.b_categoria,
            pagina=self.b_pagina,
        )

    def _aplicar_filtros_reactivos(self, nuevos: FiltrosReactivos) -> None:
        self.r_busqueda = nuevos.busqueda
        self.r_zona = nuevos.zona
        self.r_ubicacion = nuevos.ubicacion
        self.r_riesgo_alto = nuevos.riesgo_alto
        self.r_solo_stock_bajo = nuevos.solo_stock_bajo
        self.r_pagina = nuevos.pagina

    def _aplicar_filtros_biblioteca(self, nuevos: FiltrosBiblioteca) -> None:
        self.b_busqueda = nuevos.busqueda
        self.b_categoria = nuevos.categoria
        self.b_pagina = nuevos.pagina

    @rx.event
    def cambiar_busqueda_reactivos(self, busqueda: str = "") -> None:
        """Actualiza la búsqueda de Reactivos y vuelve a la página 1 (RF-19, RF-28)."""
        nuevos = filtros.cambiar_busqueda_reactivos(
            self._filtros_reactivos_actuales(), busqueda or ""
        )
        self._aplicar_filtros_reactivos(nuevos)

    @rx.event
    def cambiar_busqueda_biblioteca(self, busqueda: str = "") -> None:
        """Actualiza la búsqueda de Biblioteca y vuelve a la página 1 (RF-21, RF-28)."""
        nuevos = filtros.cambiar_busqueda_biblioteca(
            self._filtros_biblioteca_actuales(), busqueda or ""
        )
        self._aplicar_filtros_biblioteca(nuevos)

    @rx.event
    def aplicar_tarjeta_zona(self, zona: str | None = None) -> None:
        """Aplica una tarjeta KPI de zona o Total con alternancia (RF-11, RF-12, RF-13)."""
        nuevos = filtros.aplicar_tarjeta_zona(
            self._filtros_reactivos_actuales(), zona
        )
        self._aplicar_filtros_reactivos(nuevos)

    @rx.event
    def aplicar_tarjeta_categoria(self, categoria: str | None = None) -> None:
        """Aplica una tarjeta KPI de categoría o Total con alternancia (RF-17)."""
        nuevos = filtros.aplicar_tarjeta_categoria(
            self._filtros_biblioteca_actuales(), categoria
        )
        self._aplicar_filtros_biblioteca(nuevos)

    @rx.event
    def seleccionar_ubicacion_reactivos(self, ubicacion: str | None = None) -> None:
        """Elige una ubicación por el valor de su par zona-ubicación (RF-13, RF-18).

        Acepta `None`, cadena vacía o el valor centinela de «Todas las
        ubicaciones» del selector como ausencia de filtro de ubicación. En otro
        caso el valor identifica la opción por el par (zona, ubicación) y fija
        ambos filtros con coherencia con la tarjeta KPI.
        """
        valor = (
            None
            if ubicacion in (None, "", VALOR_TODAS_UBICACIONES)
            else ubicacion
        )
        opciones = filtros.opciones_ubicacion(self.reactivos_datos)
        nuevos = filtros.seleccionar_ubicacion(
            self._filtros_reactivos_actuales(), valor, opciones
        )
        self._aplicar_filtros_reactivos(nuevos)

    @rx.event
    def establecer_riesgo_alto_reactivos(self, activo: bool) -> None:
        """Activa o desactiva el filtro «Riesgo alto NFPA 704» (RF-22)."""
        nuevos = filtros.establecer_riesgo_alto(
            self._filtros_reactivos_actuales(), activo
        )
        self._aplicar_filtros_reactivos(nuevos)

    @rx.event
    def alternar_riesgo_alto_reactivos(self) -> None:
        """Invierte el estado del filtro «Riesgo alto NFPA 704» (RF-22)."""
        actuales = self._filtros_reactivos_actuales()
        nuevos = filtros.establecer_riesgo_alto(
            actuales, not actuales.riesgo_alto
        )
        self._aplicar_filtros_reactivos(nuevos)

    @rx.event
    def establecer_solo_stock_bajo_reactivos(self, activo: bool) -> None:
        """Activa o desactiva el filtro «Solo stock bajo» (RF-26)."""
        nuevos = filtros.establecer_solo_stock_bajo(
            self._filtros_reactivos_actuales(), activo
        )
        self._aplicar_filtros_reactivos(nuevos)

    @rx.event
    def alternar_solo_stock_bajo_reactivos(self) -> None:
        """Invierte el estado del filtro «Solo stock bajo» (RF-26)."""
        actuales = self._filtros_reactivos_actuales()
        nuevos = filtros.establecer_solo_stock_bajo(
            actuales, not actuales.solo_stock_bajo
        )
        self._aplicar_filtros_reactivos(nuevos)

    @rx.event
    def limpiar_filtros_reactivos(self) -> None:
        """Restablece Reactivos a Total, sin filtros y página 1 (RF-25)."""
        self._aplicar_filtros_reactivos(filtros.restablecer_reactivos())

    @rx.event
    def limpiar_filtros_biblioteca(self) -> None:
        """Restablece Biblioteca a Total, sin filtros y página 1 (RF-25)."""
        self._aplicar_filtros_biblioteca(filtros.restablecer_biblioteca())

    @rx.var(cache=True)
    def hay_filtros_reactivos(self) -> bool:
        """Indica si Reactivos tiene al menos un filtro activo (RF-26)."""
        return filtros.hay_filtros_activos_reactivos(
            self._filtros_reactivos_actuales()
        )

    @rx.var(cache=True)
    def hay_filtros_biblioteca(self) -> bool:
        """Indica si Biblioteca tiene al menos un filtro activo (RF-26)."""
        return filtros.hay_filtros_activos_biblioteca(
            self._filtros_biblioteca_actuales()
        )

    # ------------------------------------------------------------------
    # Paginación
    # ------------------------------------------------------------------

    @rx.event
    def ir_a_pagina_reactivos(self, pagina: int) -> None:
        """Navega a la página indicada de Reactivos (RF-28)."""
        nuevos = filtros.ir_a_pagina_reactivos(
            self._filtros_reactivos_actuales(), pagina
        )
        self._aplicar_filtros_reactivos(nuevos)

    @rx.event
    def pagina_anterior_reactivos(self) -> None:
        """Retrocede una página usando la página visible ya ajustada (RF-28, RF-29)."""
        resultado = self.resultado_reactivos
        if not resultado["disponible"] or not resultado["hay_anterior"]:
            return
        nuevos = filtros.ir_a_pagina_reactivos(
            self._filtros_reactivos_actuales(), resultado["pagina"] - 1
        )
        self._aplicar_filtros_reactivos(nuevos)

    @rx.event
    def pagina_siguiente_reactivos(self) -> None:
        """Avanza una página usando la página visible ya ajustada (RF-28, RF-29)."""
        resultado = self.resultado_reactivos
        if not resultado["disponible"] or not resultado["hay_siguiente"]:
            return
        nuevos = filtros.ir_a_pagina_reactivos(
            self._filtros_reactivos_actuales(), resultado["pagina"] + 1
        )
        self._aplicar_filtros_reactivos(nuevos)

    @rx.event
    def ir_a_pagina_biblioteca(self, pagina: int) -> None:
        """Navega a la página indicada de Biblioteca (RF-28)."""
        nuevos = filtros.ir_a_pagina_biblioteca(
            self._filtros_biblioteca_actuales(), pagina
        )
        self._aplicar_filtros_biblioteca(nuevos)

    @rx.event
    def pagina_anterior_biblioteca(self) -> None:
        """Retrocede una página usando la página visible ya ajustada (RF-28, RF-29)."""
        resultado = self.resultado_biblioteca
        if not resultado["disponible"] or not resultado["hay_anterior"]:
            return
        nuevos = filtros.ir_a_pagina_biblioteca(
            self._filtros_biblioteca_actuales(), resultado["pagina"] - 1
        )
        self._aplicar_filtros_biblioteca(nuevos)

    @rx.event
    def pagina_siguiente_biblioteca(self) -> None:
        """Avanza una página usando la página visible ya ajustada (RF-28, RF-29)."""
        resultado = self.resultado_biblioteca
        if not resultado["disponible"] or not resultado["hay_siguiente"]:
            return
        nuevos = filtros.ir_a_pagina_biblioteca(
            self._filtros_biblioteca_actuales(), resultado["pagina"] + 1
        )
        self._aplicar_filtros_biblioteca(nuevos)

    # ------------------------------------------------------------------
    # Historial de cambios (RF-7, RF-8)
    # ------------------------------------------------------------------

    def _limpiar_estado_limpieza_historial(self) -> None:
        """Reinicia el estado transitorio del diálogo de limpieza (RF-10, RF-15)."""
        self.limpieza_historial_abierta = False
        self.limpieza_historial_conteo = 0
        self.limpieza_historial_error = None

    @rx.var(cache=True)
    def puede_limpiar_historial(self) -> bool:
        """`True` si la bitácora está cargada con al menos una entrada (RF-9)."""
        return bitacora.puede_limpiar_historial(
            self.historial_disponible, len(self.historial_datos)
        )

    @rx.var(cache=True)
    def limpieza_historial_mensaje(self) -> str:
        """Mensaje del diálogo con el número exacto de entradas (RF-10, RF-14)."""
        return bitacora.mensaje_limpieza_historial(self.limpieza_historial_conteo)

    @rx.event
    def abrir_limpieza_historial(self) -> None:
        """Abre la confirmación de la limpieza con el conteo exacto (RF-10, RF-11).

        Abrir no escribe ni borra nada y no exige responsable activo; si falta o
        ya no existe, el aviso queda dentro del diálogo sin abrir el popover.
        """
        if not self.puede_limpiar_historial:
            return
        self.limpieza_historial_error = None
        self.historial_anuncio = ""
        self.aviso_responsable_modal = None
        self.limpieza_historial_conteo = len(self.historial_datos)
        self.limpieza_historial_abierta = True
        self.exigir_responsable_activo()

    @rx.event
    def cancelar_limpieza_historial(self, abierto: bool | None = None) -> None:
        """Cancela la limpieza (botón, Escape o clic fuera) sin cambios (RF-10)."""
        self._limpiar_estado_limpieza_historial()
        self.aviso_responsable_modal = None

    @rx.event
    def confirmar_limpieza_historial(self) -> Any:
        """Vacía el historial con responsable vigente y recarga la vista (RF-12 a RF-17)."""
        if not self.limpieza_historial_abierta:
            return None
        responsable = self.exigir_responsable_activo()
        if responsable is None:
            return None
        try:
            resultado = escritura.limpiar_historial(
                responsable,
                datetime.now(),
                conteo_esperado=self.limpieza_historial_conteo,
            )
        except Exception:
            self.limpieza_historial_abierta = True
            self.limpieza_historial_error = MENSAJE_ERROR_LIMPIEZA_HISTORIAL
            return None
        estado_resultado = str(resultado.get("estado") or "")
        total_actual = int(resultado.get("total") or 0)
        if estado_resultado == bitacora.LIMPIEZA_PROCEDER:
            self._limpiar_estado_limpieza_historial()
            self.aviso_responsable_modal = None
            self.responsable_error = None
            self._cargar_historial()
            self.h_pagina = 1
            self.historial_anuncio = bitacora.impacto_limpieza(total_actual)
            return None
        if estado_resultado == bitacora.LIMPIEZA_CAMBIO and total_actual > 0:
            self.limpieza_historial_abierta = True
            self.limpieza_historial_conteo = total_actual
            self.limpieza_historial_error = bitacora.MENSAJE_HISTORIAL_CAMBIO
            self._cargar_historial()
            return None
        if estado_resultado in (
            bitacora.LIMPIEZA_VACIO,
            bitacora.LIMPIEZA_CAMBIO,
        ):
            self._limpiar_estado_limpieza_historial()
            self.aviso_responsable_modal = None
            self.responsable_error = None
            self._cargar_historial()
            self.h_pagina = 1
            self.historial_anuncio = bitacora.MENSAJE_HISTORIAL_VACIO
            return rx.call_script(_script_enfocar(_ID_TITULO_HISTORIAL))
        self.limpieza_historial_abierta = True
        self.limpieza_historial_error = MENSAJE_ERROR_LIMPIEZA_HISTORIAL
        return None

    @rx.event
    def cargar_historial(self) -> None:
        """Recarga la bitácora completa desde la BD y vuelve a la página 1."""
        self.h_pagina = 1
        self._cargar_historial()

    @rx.event
    def h_anterior(self) -> None:
        """Retrocede una página del historial usando la página visible (RF-7)."""
        resultado = self.resultado_historial
        if not resultado["disponible"] or not resultado["hay_anterior"]:
            return
        self.h_pagina = resultado["pagina"] - 1

    @rx.event
    def h_siguiente(self) -> None:
        """Avanza una página del historial usando la página visible (RF-7)."""
        resultado = self.resultado_historial
        if not resultado["disponible"] or not resultado["hay_siguiente"]:
            return
        self.h_pagina = resultado["pagina"] + 1

    @rx.event
    def h_ir_pagina(self, pagina: int = 1) -> None:
        """Salta a la página indicada del historial, acotada al rango válido."""
        total_paginas = self.resultado_historial["total_paginas"]
        self.h_pagina = filtros.ajustar_pagina(int(pagina), total_paginas)

    # ------------------------------------------------------------------
    # Ficha de detalle
    # ------------------------------------------------------------------

    @rx.event
    def abrir_ficha(self, id_registro: int, origen: str | None = None) -> None:
        """Abre la ficha del registro indicado guardando su origen (RF-38, RF-7)."""
        self.aviso_responsable_modal = None
        self.ficha_id = id_registro
        self.ficha_origen = (
            origen if origen in SECCIONES_INVENTARIO else self.seccion_activa
        )
        self.ficha_modo = FICHA_MODO_DETALLE
        self.ficha_abierta = True

    @rx.event
    def cerrar_ficha(self) -> None:
        """Cierra la ficha conservando origen e id para la devolución de foco (RF-42)."""
        if self.ficha_modo == FICHA_MODO_EDITAR:
            self._limpiar_estado_formulario()
        elif self.ficha_modo == FICHA_MODO_DESCUENTO:
            self._limpiar_estado_descuento()
        self.ficha_modo = FICHA_MODO_DETALLE
        self.ficha_abierta = False
        self.aviso_responsable_modal = None

    # ------------------------------------------------------------------
    # Derivados: disponibilidad y carga
    # ------------------------------------------------------------------

    @rx.var(cache=True)
    def reactivos_disponible(self) -> bool:
        """`True` si Reactivos se cargó correctamente (incluso si está vacío)."""
        return self.reactivos_cargado and self.reactivos_error is None

    @rx.var(cache=True)
    def biblioteca_disponible(self) -> bool:
        """`True` si Biblioteca se cargó correctamente (incluso si está vacía)."""
        return self.biblioteca_cargado and self.biblioteca_error is None

    @rx.var(cache=True)
    def reactivos_en_carga(self) -> bool:
        """`True` mientras Reactivos está pendiente de carga sin error."""
        return not self.reactivos_cargado and self.reactivos_error is None

    @rx.var(cache=True)
    def biblioteca_en_carga(self) -> bool:
        """`True` mientras Biblioteca está pendiente de carga sin error."""
        return not self.biblioteca_cargado and self.biblioteca_error is None

    @rx.var(cache=True)
    def hay_error_reactivos(self) -> bool:
        """`True` si la última carga de Reactivos falló (RF-47)."""
        return self.reactivos_error is not None

    @rx.var(cache=True)
    def hay_error_biblioteca(self) -> bool:
        """`True` si la última carga de Biblioteca falló (RF-47)."""
        return self.biblioteca_error is not None

    @rx.var(cache=True)
    def historial_disponible(self) -> bool:
        """`True` si la bitácora se cargó correctamente (incluso si está vacía)."""
        return self.historial_cargado and self.historial_error is None

    @rx.var(cache=True)
    def hay_error_historial(self) -> bool:
        """`True` si la última lectura del historial falló (RF-7)."""
        return self.historial_error is not None

    @rx.var(cache=True)
    def total_historial(self) -> int | None:
        """Total de entradas de la bitácora para el contador; `None` sin datos."""
        if not self.historial_disponible:
            return None
        return len(self.historial_datos)

    # ------------------------------------------------------------------
    # Catálogos gestionables y renombrado (RF-1 a RF-15, RF-19)
    # ------------------------------------------------------------------

    @rx.var(cache=True)
    def catalogos_cargado(self) -> bool:
        """`True` cuando las dos fuentes de los catálogos están cargadas (RF-5)."""
        return self.reactivos_cargado and self.biblioteca_cargado

    @rx.var(cache=True)
    def catalogos_error(self) -> str | None:
        """Mensaje en español si falla alguna fuente de «Catálogos» (RF-5)."""
        if self.reactivos_error is not None or self.biblioteca_error is not None:
            return MENSAJE_ERROR_CATALOGOS
        return None

    def _registros_catalogo(
        self, definicion: DefinicionCatalogo
    ) -> list[dict[str, Any]]:
        if definicion.tipo_registro == "bibliográfico":
            return self.biblioteca_datos
        return self.reactivos_datos

    @rx.var(cache=True)
    def catalogos_vista(self) -> list[dict[str, Any]]:
        """Ocho catálogos en orden fijo con grafía representativa y conteo (RF-2)."""
        vista: list[dict[str, Any]] = []
        for definicion in CATALOGOS:
            valores = valores_catalogo(
                self._registros_catalogo(definicion), definicion
            )
            vista.append(
                {
                    "clave": definicion.clave,
                    "etiqueta": definicion.etiqueta,
                    "valores": [
                        {
                            "clave": valor.clave,
                            "representativa": valor.representativa,
                            "total": valor.total,
                        }
                        for valor in valores
                    ],
                }
            )
        return vista

    def _limpiar_estado_renombrado_catalogo(self) -> None:
        self.renombrado_catalogo_abierto = False
        self.renombrado_catalogo_clave = None
        self.renombrado_catalogo_valor_actual = ""
        self.renombrado_catalogo_valor_nuevo = ""
        self.renombrado_catalogo_total = 0
        self.renombrado_catalogo_error = None

    def _valor_catalogo_para_renombrar(
        self, definicion: DefinicionCatalogo, valor_actual: object
    ) -> tuple[int, str]:
        clave = clave_valor_catalogo(valor_actual)
        if clave is None:
            return 0, ""
        for valor in valores_catalogo(
            self._registros_catalogo(definicion), definicion
        ):
            if valor.clave == clave:
                return valor.total, valor.representativa
        texto = " ".join(str(valor_actual).split()) if isinstance(valor_actual, str) else ""
        return 0, texto

    @rx.var(cache=True)
    def renombrado_catalogo_etiqueta(self) -> str:
        """Etiqueta legible del catálogo en el diálogo de renombrado (RF-8)."""
        definicion = definicion_catalogo(self.renombrado_catalogo_clave or "")
        return definicion.etiqueta if definicion is not None else ""

    @rx.event
    def abrir_renombrado_catalogo(
        self, clave: str, valor_actual: str = ""
    ) -> None:
        """Abre el diálogo de renombrado con catálogo, valor y total (RF-7, RF-8)."""
        if self.exigir_responsable_activo() is None:
            return
        definicion = definicion_catalogo(clave or "")
        if definicion is None:
            return
        total, representativa = self._valor_catalogo_para_renombrar(
            definicion, valor_actual
        )
        self._limpiar_estado_renombrado_catalogo()
        self.renombrado_catalogo_abierto = True
        self.renombrado_catalogo_clave = definicion.clave
        self.renombrado_catalogo_valor_actual = representativa
        self.renombrado_catalogo_valor_nuevo = ""
        self.renombrado_catalogo_total = total
        self.renombrado_catalogo_error = None
        self.aviso_responsable_modal = None
        self.responsable_error = None
        self.popover_responsable_abierto = False

    @rx.event
    def cambiar_valor_nuevo_catalogo(self, valor: str = "") -> None:
        """Actualiza el campo de valor nuevo y limpia el error anterior (RF-8)."""
        self.renombrado_catalogo_valor_nuevo = valor or ""
        self.renombrado_catalogo_error = None

    @rx.event
    def cancelar_renombrado_catalogo(self, abierto: bool | None = None) -> None:
        """Cancela el renombrado sin modificar datos ni bitácora (RF-8)."""
        self._limpiar_estado_renombrado_catalogo()
        self.aviso_responsable_modal = None

    @rx.event
    def confirmar_renombrado_catalogo(self) -> None:
        """Confirma el renombrado en servidor y refresca vistas y filtros (RF-9 a RF-15)."""
        responsable = self.exigir_responsable_activo()
        if responsable is None:
            if self.renombrado_catalogo_abierto:
                self.renombrado_catalogo_error = (
                    self.aviso_responsable_modal
                    or self.responsable_error
                    or MENSAJE_SELECCIONAR_RESPONSABLE
                )
            return
        clave = self.renombrado_catalogo_clave or ""
        if not self.renombrado_catalogo_abierto or not clave:
            return
        try:
            resultado = escritura.renombrar_valor_catalogo(
                clave,
                self.renombrado_catalogo_valor_actual,
                self.renombrado_catalogo_valor_nuevo,
                responsable,
                datetime.now(),
            )
        except (
            escritura.ErrorValidacion,
            escritura.ErrorNoEncontrado,
        ) as error:
            self.renombrado_catalogo_error = str(error)
            return
        except Exception:
            self.renombrado_catalogo_error = (
                "No se pudo renombrar el valor del catálogo. Inténtalo de nuevo."
            )
            return
        clave_resultado = str(resultado.get("clave_catalogo") or clave)
        definicion = definicion_catalogo(clave_resultado)
        estado_resultado = str(resultado.get("estado") or "")
        if estado_resultado == RENOMBRADO_ACTUALIZAR and definicion is not None:
            valor_anterior = resultado.get("valor_anterior")
            valor_nuevo = resultado.get("valor_nuevo")
            nuevos_r, nuevos_b = filtros.actualizar_filtros_tras_renombrado(
                self._filtros_reactivos_actuales(),
                self._filtros_biblioteca_actuales(),
                definicion,
                valor_anterior if isinstance(valor_anterior, str) else None,
                valor_nuevo if isinstance(valor_nuevo, str) else None,
            )
            self._aplicar_filtros_reactivos(nuevos_r)
            self._aplicar_filtros_biblioteca(nuevos_b)
            if definicion.tipo_registro == "reactivo":
                self._recargar_seccion_gestion(SECCION_REACTIVOS)
            else:
                self._recargar_seccion_gestion(SECCION_BIBLIOTECA)
        self._limpiar_estado_renombrado_catalogo()
        self.aviso_responsable_modal = None
        self.responsable_error = None

    def _combinar_catalogo(self, campo: str, valores: list[object]) -> list[str]:
        extras = self.formulario_catalogo_opciones_extra.get(campo, [])
        return opciones_catalogo([*valores, *extras])

    @rx.var(cache=True)
    def catalogo_zonas(self) -> list[str]:
        """Zonas no vacías del inventario vigente más valores nuevos del formulario (RF-20)."""
        return self._combinar_catalogo(
            "zona", [fila.get("zona") for fila in self.reactivos_datos]
        )

    @rx.var(cache=True)
    def catalogo_categorias_reactivo(self) -> list[str]:
        """Categorías de reactivos presentes y valores nuevos del formulario (RF-20)."""
        return self._combinar_catalogo(
            "categoria", [fila.get("categoria") for fila in self.reactivos_datos]
        )

    @rx.var(cache=True)
    def catalogo_recipientes(self) -> list[str]:
        """Recipientes presentes y valores nuevos del formulario (RF-20)."""
        return self._combinar_catalogo(
            "recipiente", [fila.get("recipiente") for fila in self.reactivos_datos]
        )

    @rx.var(cache=True)
    def catalogo_ubicaciones(self) -> list[str]:
        """Ubicaciones presentes y valores nuevos del formulario (RF-20)."""
        return self._combinar_catalogo(
            "ubicacion", [fila.get("ubicacion") for fila in self.reactivos_datos]
        )

    @rx.var(cache=True)
    def catalogo_categorias_biblioteca(self) -> list[str]:
        """Categorías de Biblioteca presentes y valores nuevos del formulario (RF-20)."""
        return self._combinar_catalogo(
            "categoria", [fila.get("categoria") for fila in self.biblioteca_datos]
        )

    @rx.var(cache=True)
    def catalogo_nfpa_especifico(self) -> list[str]:
        """Sugerencias NFPA (OX, W, SA), valores libres presentes y nuevos (RF-20)."""
        presentes = [fila.get("nfpa_especifico") for fila in self.reactivos_datos]
        extras = self.formulario_catalogo_opciones_extra.get("nfpa_especifico", [])
        return opciones_nfpa([*presentes, *extras])

    @rx.var(cache=True)
    def catalogo_unidades_cantidad(self) -> list[str]:
        """Unidades de cantidad presentes y valores nuevos del formulario (RF-20)."""
        return self._combinar_catalogo(
            "unidad", [fila.get("unidad") for fila in self.reactivos_datos]
        )

    @rx.var(cache=True)
    def catalogo_unidades_concentracion(self) -> list[str]:
        """Unidades de concentración presentes y valores nuevos (RF-20)."""
        return self._combinar_catalogo(
            "concentracion_unidad",
            [fila.get("concentracion_unidad") for fila in self.reactivos_datos],
        )

    def _resultado_historial_actual(self) -> dict[str, Any]:
        if not self.historial_disponible:
            return _resultado_no_disponible()
        page = filtros.paginar(self.historial_datos, self.h_pagina)
        return _pagina_a_diccionario(page)

    @rx.var(cache=True)
    def resultado_historial(self) -> dict[str, Any]:
        """Página visible del historial (25 por página) con su resumen (RF-7)."""
        return self._resultado_historial_actual()

    @rx.var(cache=True)
    def historial_filas(self) -> list[dict[str, Any]]:
        """Hasta 25 entradas visibles de la bitácora en la página actual."""
        return self.resultado_historial["filas"]

    @rx.var(cache=True)
    def historial_filas_vista(self) -> list[dict[str, Any]]:
        """Entradas visibles del historial con fecha, acción, registro e impacto."""
        return [_fila_historial_vista(fila) for fila in self.historial_filas]

    @rx.var(cache=True)
    def pagina_historial(self) -> int:
        """Página visible ajustada del historial."""
        return self.resultado_historial["pagina"]

    @rx.var(cache=True)
    def total_paginas_historial(self) -> int:
        """Total de páginas de 25 entradas del historial."""
        return self.resultado_historial["total_paginas"]

    @rx.var(cache=True)
    def total_resultados_historial(self) -> int | None:
        """Total de entradas de la bitácora, o `None` sin datos disponibles."""
        return self.resultado_historial["total"]

    @rx.var(cache=True)
    def resumen_historial(self) -> str:
        """Resumen único «Mostrando X–Y de N» o «0 resultados» (RF-14)."""
        resultado = self.resultado_historial
        if not resultado["disponible"]:
            return ""
        return formato.resumen_rango(
            resultado["inicio"],
            resultado["fin"],
            resultado["total"] or 0,
        )

    @rx.var(cache=True)
    def hay_anterior_historial(self) -> bool:
        """Indica si existe página anterior en el historial."""
        return self.resultado_historial["hay_anterior"]

    @rx.var(cache=True)
    def hay_siguiente_historial(self) -> bool:
        """Indica si existe página siguiente en el historial."""
        return self.resultado_historial["hay_siguiente"]

    # ------------------------------------------------------------------
    # Derivados: agregados KPI y conteos globales (RF-10, RF-16, RF-18)
    # ------------------------------------------------------------------

    @rx.var(cache=True)
    def kpis_reactivos(self) -> list[dict[str, Any]]:
        """Tarjetas KPI de Reactivos: «Total» y una por zona presente (RF-19).

        Las zonas se generan dinámicamente desde el inventario vigente con las
        canónicas primero y las demás alfabéticamente después. La tarjeta sin
        filtro es la posición 0 (`es_total`) y se rotula «Total»; una zona real
        con ese texto es otra tarjeta con su nombre accesible propio. Sin datos
        disponibles solo se muestra «Total» con conteo `None`.
        """
        zona_activa = _clave(self.r_zona)
        kpis: list[dict[str, Any]] = [
            {
                "etiqueta": ETIQUETA_TOTAL,
                "zona": None,
                "conteo": None,
                "activa": not zona_activa,
                "es_total": True,
                "etiqueta_accesible": None,
            }
        ]
        if not self.reactivos_disponible:
            return kpis

        agregados = filtros.agregados_reactivos(self.reactivos_datos)
        kpis[0]["conteo"] = agregados.total
        for zona, conteo in agregados.zonas:
            kpis.append(
                {
                    "etiqueta": zona,
                    "zona": zona,
                    "conteo": conteo,
                    "activa": bool(zona_activa) and zona_activa == _clave(zona),
                    "es_total": False,
                    "etiqueta_accesible": filtros.nombre_accesible_tarjeta(
                        False, "Zona", zona, conteo
                    ),
                }
            )
        return kpis

    @rx.var(cache=True)
    def kpis_biblioteca(self) -> list[dict[str, Any]]:
        """«Total» y una tarjeta por categoría presente (RF-16).

        La tarjeta sin filtro es la posición 0 (`es_total`) y se rotula «Total»;
        no se identifica comparando el texto visible. Una categoría real
        llamada «Total» es otra tarjeta con su nombre accesible propio.
        """
        categoria_activa = _clave(self.b_categoria)
        if not self.biblioteca_disponible:
            return [
                {
                    "etiqueta": ETIQUETA_TOTAL,
                    "categoria": None,
                    "conteo": None,
                    "activa": not categoria_activa,
                    "es_total": True,
                    "etiqueta_accesible": None,
                }
            ]

        kpis: list[dict[str, Any]] = []
        for indice, (etiqueta, conteo) in enumerate(
            filtros.agregados_biblioteca(self.biblioteca_datos)
        ):
            es_total = indice == 0
            categoria = None if es_total else etiqueta
            if es_total:
                activa = not categoria_activa
            else:
                activa = bool(categoria_activa) and categoria_activa == _clave(
                    etiqueta
                )
            kpis.append(
                {
                    "etiqueta": etiqueta,
                    "categoria": categoria,
                    "conteo": conteo,
                    "activa": activa,
                    "es_total": es_total,
                    "etiqueta_accesible": (
                        None
                        if es_total
                        else filtros.nombre_accesible_tarjeta(
                            False, "Categoría", etiqueta, conteo
                        )
                    ),
                }
            )
        return kpis

    @rx.var(cache=True)
    def total_reactivos(self) -> int | None:
        """Total global de Reactivos para el sidebar; `None` en error o carga."""
        if not self.reactivos_disponible:
            return None
        return filtros.agregados_reactivos(self.reactivos_datos).total

    @rx.var(cache=True)
    def total_biblioteca(self) -> int | None:
        """Total global de Biblioteca para el sidebar; `None` en error o carga."""
        if not self.biblioteca_disponible:
            return None
        return filtros.agregados_biblioteca(self.biblioteca_datos)[0][1]

    # ------------------------------------------------------------------
    # Derivados: opciones de ubicación (RF-13, RF-14)
    # ------------------------------------------------------------------

    @rx.var(cache=True)
    def ubicaciones_reactivos(self) -> list[dict[str, str]]:
        """Ubicaciones no vacías agrupables por zona, sin recortar por filtros.

        Cada entrada expone `zona`, la ubicación representativa, su etiqueta
        visible y `valor`, el identificador determinista del par
        (zona, ubicación) que distingue una misma ubicación en zonas distintas
        (RF-18).
        """
        if not self.reactivos_disponible:
            return []
        return [
            {
                "zona": opcion.zona,
                "ubicacion": opcion.ubicacion,
                "etiqueta": opcion.etiqueta_visible,
                "valor": opcion.valor,
            }
            for opcion in filtros.opciones_ubicacion(self.reactivos_datos)
        ]

    @rx.var(cache=True)
    def grupos_ubicacion_reactivos(self) -> list[GrupoUbicacionEstado]:
        """Ubicaciones no vacías agrupadas por zona para el selector (RF-14).

        Agrupa `ubicaciones_reactivos` conservando su orden (zonas canónicas
        primero, luego ubicaciones ordenadas) sin recortar por la tarjeta KPI
        activa. Cada grupo expone `zona` y `ubicaciones` con `ubicacion` y su
        `etiqueta` visible (por ejemplo «Mesón 3 central (mesón)»).
        """
        grupos: list[GrupoUbicacionEstado] = []
        indice_por_zona: dict[str, list[OpcionUbicacionEstado]] = {}
        for opcion in self.ubicaciones_reactivos:
            zona = opcion["zona"]
            if zona not in indice_por_zona:
                indice_por_zona[zona] = []
                grupos.append(
                    GrupoUbicacionEstado(
                        zona=zona,
                        ubicaciones=indice_por_zona[zona],
                    )
                )
            indice_por_zona[zona].append(
                OpcionUbicacionEstado(
                    ubicacion=opcion["valor"],
                    etiqueta=opcion["etiqueta"],
                    valor=opcion["valor"],
                )
            )
        return grupos

    @rx.var(cache=True)
    def r_ubicacion_selector(self) -> str:
        """Valor del selector de ubicación: par zona-ubicación o «Todas» (RF-13, RF-18)."""
        if (
            not self.reactivos_disponible
            or not self.r_ubicacion
            or not str(self.r_ubicacion).strip()
        ):
            return VALOR_TODAS_UBICACIONES
        clave_zona = clave_valor_catalogo(self.r_zona)
        clave_ubicacion = clave_valor_catalogo(self.r_ubicacion)
        candidatas = [
            opcion
            for opcion in filtros.opciones_ubicacion(self.reactivos_datos)
            if clave_valor_catalogo(opcion.ubicacion) == clave_ubicacion
        ]
        for opcion in candidatas:
            if clave_zona is None or clave_valor_catalogo(opcion.zona) == clave_zona:
                return opcion.valor
        if candidatas:
            return candidatas[0].valor
        return VALOR_TODAS_UBICACIONES

    # ------------------------------------------------------------------
    # Derivados: resultados filtrados, ordenados y paginados
    # ------------------------------------------------------------------

    def _resultado_reactivos_actual(self) -> dict[str, Any]:
        if not self.reactivos_disponible:
            return _resultado_no_disponible()
        actuales = self._filtros_reactivos_actuales()
        filtrados = filtros.filtrar_reactivos(self.reactivos_datos, actuales)
        ordenados = filtros.ordenar_reactivos(filtrados)
        page = filtros.paginar(ordenados, actuales.pagina)
        return _pagina_a_diccionario(page)

    def _resultado_biblioteca_actual(self) -> dict[str, Any]:
        if not self.biblioteca_disponible:
            return _resultado_no_disponible()
        actuales = self._filtros_biblioteca_actuales()
        filtrados = filtros.filtrar_biblioteca(self.biblioteca_datos, actuales)
        ordenados = filtros.ordenar_biblioteca(filtrados)
        page = filtros.paginar(ordenados, actuales.pagina)
        return _pagina_a_diccionario(page)

    @rx.var(cache=True)
    def resultado_reactivos(self) -> dict[str, Any]:
        """Página visible de Reactivos con página ajustada y resumen (RF-26 a RF-29)."""
        return self._resultado_reactivos_actual()

    @rx.var(cache=True)
    def resultado_biblioteca(self) -> dict[str, Any]:
        """Página visible de Biblioteca con página ajustada y resumen (RF-26 a RF-29)."""
        return self._resultado_biblioteca_actual()

    @rx.var(cache=True)
    def filas_reactivos(self) -> list[dict[str, Any]]:
        """Hasta 25 filas visibles de Reactivos (vacío en error o carga)."""
        return self.resultado_reactivos["filas"]

    @rx.var(cache=True)
    def filas_reactivos_vista(self) -> list[dict[str, Any]]:
        """Filas visibles de Reactivos con stock, zona/ubicación y NFPA listos para tabla."""
        return [_fila_reactivo_vista(fila) for fila in self.filas_reactivos]

    @rx.var(cache=True)
    def pagina_reactivos(self) -> int:
        """Página visible ajustada de Reactivos."""
        return self.resultado_reactivos["pagina"]

    @rx.var(cache=True)
    def total_paginas_reactivos(self) -> int:
        """Total de páginas de Reactivos para los filtros activos."""
        return self.resultado_reactivos["total_paginas"]

    @rx.var(cache=True)
    def total_resultados_reactivos(self) -> int | None:
        """Total de coincidencias de Reactivos, o `None` sin datos disponibles."""
        return self.resultado_reactivos["total"]

    @rx.var(cache=True)
    def resumen_reactivos(self) -> str:
        """Resumen «Mostrando X–Y de Z» o «0 resultados»."""
        return self.resultado_reactivos["resumen"]

    @rx.var(cache=True)
    def hay_anterior_reactivos(self) -> bool:
        """Indica si existe página anterior en Reactivos."""
        return self.resultado_reactivos["hay_anterior"]

    @rx.var(cache=True)
    def hay_siguiente_reactivos(self) -> bool:
        """Indica si existe página siguiente en Reactivos."""
        return self.resultado_reactivos["hay_siguiente"]

    @rx.var(cache=True)
    def filas_biblioteca(self) -> list[dict[str, Any]]:
        """Hasta 25 filas visibles de Biblioteca (vacío en error o carga)."""
        return self.resultado_biblioteca["filas"]

    @rx.var(cache=True)
    def filas_biblioteca_vista(self) -> list[dict[str, Any]]:
        """Filas visibles de Biblioteca con estado de préstamo formateado para tabla."""
        return [_fila_biblioteca_vista(fila) for fila in self.filas_biblioteca]

    @rx.var(cache=True)
    def pagina_biblioteca(self) -> int:
        """Página visible ajustada de Biblioteca."""
        return self.resultado_biblioteca["pagina"]

    @rx.var(cache=True)
    def total_paginas_biblioteca(self) -> int:
        """Total de páginas de Biblioteca para los filtros activos."""
        return self.resultado_biblioteca["total_paginas"]

    @rx.var(cache=True)
    def total_resultados_biblioteca(self) -> int | None:
        """Total de coincidencias de Biblioteca, o `None` sin datos disponibles."""
        return self.resultado_biblioteca["total"]

    @rx.var(cache=True)
    def resumen_biblioteca(self) -> str:
        """Resumen «Mostrando X–Y de Z» o «0 resultados»."""
        return self.resultado_biblioteca["resumen"]

    @rx.var(cache=True)
    def hay_anterior_biblioteca(self) -> bool:
        """Indica si existe página anterior en Biblioteca."""
        return self.resultado_biblioteca["hay_anterior"]

    @rx.var(cache=True)
    def hay_siguiente_biblioteca(self) -> bool:
        """Indica si existe página siguiente en Biblioteca."""
        return self.resultado_biblioteca["hay_siguiente"]

    # ------------------------------------------------------------------
    # Derivados: ficha de detalle (RF-39, RF-40, RF-41)
    # ------------------------------------------------------------------

    def _registro_por_id(
        self, filas: list[dict[str, Any]], id_buscado: int | None
    ) -> dict[str, Any] | None:
        if id_buscado is None:
            return None
        for fila in filas:
            if fila.get("id") == id_buscado:
                return fila
        return None

    @rx.var(cache=True)
    def ficha_secciones(self) -> list[SeccionFichaEstado]:
        """Secciones de la ficha abierta agrupadas como en `formato` (RF-8)."""
        if self.ficha_origen == SECCION_REACTIVOS:
            if not self.reactivos_disponible:
                return []
            registro = self._registro_por_id(
                self.reactivos_datos, self.ficha_id
            )
            if registro is None:
                return []
            return formato.secciones_detalle_reactivo(registro)
        if self.ficha_origen == SECCION_BIBLIOTECA:
            if not self.biblioteca_disponible:
                return []
            registro = self._registro_por_id(
                self.biblioteca_datos, self.ficha_id
            )
            if registro is None:
                return []
            return formato.secciones_detalle_biblioteca(registro)
        return []

    @rx.var(cache=True)
    def ficha_resumen(self) -> list[dict[str, object]]:
        """Resumen rápido de la ficha abierta (RF-28, RF-29)."""
        if self.ficha_origen == SECCION_REACTIVOS:
            if not self.reactivos_disponible:
                return []
            registro = self._registro_por_id(
                self.reactivos_datos, self.ficha_id
            )
            if registro is None:
                return []
            return formato.resumen_rapido_ficha(registro, SECCION_REACTIVOS)
        if self.ficha_origen == SECCION_BIBLIOTECA:
            if not self.biblioteca_disponible:
                return []
            registro = self._registro_por_id(
                self.biblioteca_datos, self.ficha_id
            )
            if registro is None:
                return []
            return formato.resumen_rapido_ficha(registro, SECCION_BIBLIOTECA)
        return []

    @rx.var(cache=True)
    def ficha_bloques(self) -> list[dict[str, str]]:
        """Vista plana de bloques de la ficha para las vistas heredadas (RF-8)."""
        return [
            {"etiqueta": etiqueta, "valor": valor}
            for seccion in self.ficha_secciones
            for etiqueta, valor in seccion["bloques"]
        ]

    @rx.var(cache=True)
    def ficha_alerta(self) -> str | None:
        """Estado de alerta de stock del reactivo abierto en la ficha (RF-25)."""
        if self.ficha_origen != SECCION_REACTIVOS:
            return None
        if not self.reactivos_disponible:
            return None
        registro = self._registro_por_id(self.reactivos_datos, self.ficha_id)
        if registro is None:
            return None
        return alertas.estado_alerta(registro)

    def _registro_ficha_actual(self) -> dict[str, Any] | None:
        """Registro de la ficha abierta según su origen, o `None` si no existe."""
        if self.ficha_origen == SECCION_REACTIVOS:
            if not self.reactivos_disponible:
                return None
            return self._registro_por_id(self.reactivos_datos, self.ficha_id)
        if self.ficha_origen == SECCION_BIBLIOTECA:
            if not self.biblioteca_disponible:
                return None
            return self._registro_por_id(self.biblioteca_datos, self.ficha_id)
        return None

    @rx.var(cache=True)
    def ficha_nfpa_salud(self) -> int | None:
        """Nivel NFPA de salud del registro abierto para el indicador de la ficha."""
        registro = self._registro_ficha_actual()
        return registro.get("nfpa_salud") if registro else None

    @rx.var(cache=True)
    def ficha_nfpa_inflamabilidad(self) -> int | None:
        """Nivel NFPA de inflamabilidad del registro abierto."""
        registro = self._registro_ficha_actual()
        return registro.get("nfpa_inflamabilidad") if registro else None

    @rx.var(cache=True)
    def ficha_nfpa_reactividad(self) -> int | None:
        """Nivel NFPA de reactividad del registro abierto."""
        registro = self._registro_ficha_actual()
        return registro.get("nfpa_reactividad") if registro else None

    @rx.var(cache=True)
    def ficha_nfpa_especifico(self) -> str | None:
        """Peligro específico NFPA del registro abierto."""
        registro = self._registro_ficha_actual()
        return registro.get("nfpa_especifico") if registro else None

    @rx.var(cache=True)
    def ficha_titulo(self) -> str:
        """Nombre o título del registro de la ficha."""
        bloques = self.ficha_bloques
        if not bloques:
            return "Detalle del registro"
        return bloques[0]["valor"]

    @rx.var(cache=True)
    def ficha_titulo_accesible(self) -> str:
        """Título accesible de la raíz modal según el modo activo (RF-7, RF-41)."""
        es_reactivo = self.ficha_origen == SECCION_REACTIVOS
        if self.ficha_modo == FICHA_MODO_EDITAR:
            return "Editar reactivo" if es_reactivo else "Editar material"
        if self.ficha_modo == FICHA_MODO_DESCUENTO:
            return "Descontar consumo"
        return self.ficha_titulo

    @rx.var(cache=True)
    def ficha_dom_id(self) -> str:
        """Identificador DOM de la fila que abrió la ficha para devolver el foco (RF-42)."""
        if self.ficha_id is None:
            return ""
        if self.ficha_origen == SECCION_REACTIVOS:
            return f"fila-reactivo-{self.ficha_id}"
        if self.ficha_origen == SECCION_BIBLIOTECA:
            return f"fila-biblioteca-{self.ficha_id}"
        return ""
