"""Catálogos abiertos puros del inventario (RF-2 a RF-4, RF-7, RF-9, RF-10, RF-12 a RF-14, RF-18, RF-19, RF-23, RNF-6).

Funciones puras sin `reflex`, sin base de datos ni estado global. Los catálogos
se derivan de los valores presentes en los registros vigentes: la identidad de
un valor incluye su catálogo, normaliza espacios y no distingue mayúsculas,
conservando las tildes como significativas. La grafía representativa es la más
frecuente de la clase (en empate, la del registro de `id` más bajo) y el conteo
suma todas las variantes de la clase. Se conservan las sugerencias base del
estándar de peligro específico NFPA 704 (OX, W, SA).
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass

from inventario_ibe.consulta.normalizacion import clave_orden

#: Sugerencias base del estándar NFPA 704 para peligro específico (RF-20).
SUGERENCIAS_NFPA: tuple[str, ...] = ("OX", "W", "SA")

#: Zonas canónicas en su orden de referencia (RF-18, RF-19).
CANONICAS_ZONA: tuple[str, ...] = ("Estantes", "Nevera", "Mesón 3 central")

#: Estados posibles de la evaluación pura de un renombrado de catálogo.
RENOMBRADO_INEXISTENTE = "inexistente"
RENOMBRADO_RECHAZADO_VACIO = "rechazado_vacio"
RENOMBRADO_RECHAZADO_DUPLICADO = "rechazado_duplicado"
RENOMBRADO_RECHAZADO_PURO = "rechazado_puro"
RENOMBRADO_SIN_CAMBIO = "sin_cambio"
RENOMBRADO_ACTUALIZAR = "actualizar"

#: Catálogos de unidad en los que se aplica la comprobación de destino «Puro».
_CLAVES_UNIDAD: frozenset[str] = frozenset(
    {"unidad_cantidad", "unidad_concentracion"}
)


@dataclass(frozen=True)
class DefinicionCatalogo:
    """Metadatos de un catálogo gestionable e independiente (RF-2, RF-3)."""

    clave: str
    etiqueta: str
    tipo_registro: str
    campo: str
    entidad_singular: str
    entidad_plural: str


#: Los ocho catálogos gestionables en el orden fijo de presentación (1) a (8).
CATALOGOS: tuple[DefinicionCatalogo, ...] = (
    DefinicionCatalogo(
        clave="zona",
        etiqueta="Zona",
        tipo_registro="reactivo",
        campo="zona",
        entidad_singular="reactivo",
        entidad_plural="reactivos",
    ),
    DefinicionCatalogo(
        clave="ubicacion",
        etiqueta="Ubicación",
        tipo_registro="reactivo",
        campo="ubicacion",
        entidad_singular="reactivo",
        entidad_plural="reactivos",
    ),
    DefinicionCatalogo(
        clave="categoria_reactivo",
        etiqueta="Categoría de reactivos",
        tipo_registro="reactivo",
        campo="categoria",
        entidad_singular="reactivo",
        entidad_plural="reactivos",
    ),
    DefinicionCatalogo(
        clave="categoria_biblioteca",
        etiqueta="Categoría de material bibliográfico",
        tipo_registro="bibliográfico",
        campo="categoria",
        entidad_singular="material bibliográfico",
        entidad_plural="materiales bibliográficos",
    ),
    DefinicionCatalogo(
        clave="recipiente",
        etiqueta="Recipiente",
        tipo_registro="reactivo",
        campo="recipiente",
        entidad_singular="reactivo",
        entidad_plural="reactivos",
    ),
    DefinicionCatalogo(
        clave="nfpa_especifico",
        etiqueta="Peligro específico",
        tipo_registro="reactivo",
        campo="nfpa_especifico",
        entidad_singular="reactivo",
        entidad_plural="reactivos",
    ),
    DefinicionCatalogo(
        clave="unidad_cantidad",
        etiqueta="Unidad de cantidad",
        tipo_registro="reactivo",
        campo="unidad",
        entidad_singular="reactivo",
        entidad_plural="reactivos",
    ),
    DefinicionCatalogo(
        clave="unidad_concentracion",
        etiqueta="Unidad de concentración",
        tipo_registro="reactivo",
        campo="concentracion_unidad",
        entidad_singular="reactivo",
        entidad_plural="reactivos",
    ),
)

_POR_CLAVE: dict[str, DefinicionCatalogo] = {
    definicion.clave: definicion for definicion in CATALOGOS
}

_CLAVES_CANONICAS: tuple[str, ...] = tuple(
    " ".join(zona.split()).casefold() for zona in CANONICAS_ZONA
)

#: Mensaje en español de valor de catálogo vacío tras normalizar espacios.
_MENSAJE_VALOR_VACIO = "El valor del catálogo no puede estar vacío."


@dataclass(frozen=True)
class ClaseValor:
    """Clase de equivalencia de un valor de catálogo dentro de un catálogo."""

    clave: str
    representativa: str
    total: int
    variantes: tuple[tuple[str, int], ...]
    ids: tuple[int, ...]


@dataclass(frozen=True)
class ValorCatalogo:
    """Valor de catálogo con su definición, grafía representativa y conteo."""

    definicion: DefinicionCatalogo
    clave: str
    representativa: str
    total: int
    variantes: tuple[tuple[str, int], ...]
    ids: tuple[int, ...]


@dataclass(frozen=True)
class ResultadoRenombrado:
    """Resultado puro de evaluar un renombrado de catálogo sin tocar datos."""

    estado: str
    mensaje: str | None = None
    valor_origen: str | None = None
    valor_nuevo: str | None = None
    registros_afectados: int = 0
    ids_afectados: tuple[int, ...] = ()
    registros_puro: int = 0


class ErrorCatalogo(ValueError):
    """Valor de catálogo rechazado con un mensaje en español."""


def _normalizar_texto(texto: object) -> str:
    """Recorta extremos y colapsa espacios internos, incluidos blancos Unicode.

    Solo acepta texto; cualquier otro tipo se considera vacío para la validación
    de valores nuevos de catálogo.
    """
    if not isinstance(texto, str):
        return ""
    return " ".join(texto.split())


def _normalizar_valor(texto: object) -> str:
    """Normaliza a texto un valor de registro (coercitivo para valores no nulos)."""
    if texto is None:
        return ""
    if not isinstance(texto, str):
        texto = str(texto)
    return " ".join(texto.split())


def normalizar_valor_catalogo(texto: object) -> str:
    """Normaliza un valor de catálogo: recorta y colapsa espacios (RF-2, RF-9).

    Conserva mayúsculas, minúsculas, acentos y cualquier signo (incluida una
    coma final); si el resultado queda vacío, lanza `ErrorCatalogo` (subclase
    de `ValueError`) con un mensaje en español.
    """
    normalizado = _normalizar_texto(texto)
    if not normalizado:
        raise ErrorCatalogo(_MENSAJE_VALOR_VACIO)
    return normalizado


def normalizar_valor_nuevo(texto: object) -> str:
    """Alias heredado de `normalizar_valor_catalogo` (RF-20, RF-21)."""
    return normalizar_valor_catalogo(texto)


def _clave_identidad(normalizado: str) -> str:
    """Clave de identidad de un valor ya normalizado en espacios (RF-2).

    Solo ignora mayúsculas y minúsculas; no aplica la limpieza de coma final
    de la ingesta del libro ni pliega tildes.
    """
    return normalizado.casefold()


def clave_valor_catalogo(texto: object) -> str | None:
    """Clave de identidad de un valor: espacios normalizados y `casefold` (RF-2).

    Conserva las tildes (dos textos que solo difieren en una tilde son valores
    distintos) y cualquier signo, incluida una coma final. Devuelve `None` si el
    valor es nulo o queda vacío tras normalizar espacios.
    """
    normalizado = _normalizar_valor(texto)
    if not normalizado:
        return None
    return _clave_identidad(normalizado)


def clave_clase(
    clave_catalogo: str, texto: object
) -> tuple[str, str] | None:
    """Identidad completa de una clase: `(catálogo, clave normalizada)` (RF-3)."""
    clave = clave_valor_catalogo(texto)
    if clave is None:
        return None
    return (clave_catalogo, clave)


def definicion_catalogo(clave: str) -> DefinicionCatalogo | None:
    """Devuelve la definición del catálogo cuya clave coincide, o `None`."""
    return _POR_CLAVE.get(clave)


def es_puro_unidad(texto: object) -> bool:
    """Indica si el texto normalizado de la unidad es «Puro» (RF-10, RF-23).

    No distingue mayúsculas ni diferencias de espacios normalizables.
    """
    return clave_valor_catalogo(texto) == "puro"


def _obtener_campo(registro: object, campo: str) -> object:
    """Lee un campo de un registro tipo mapping o tipo ORM por atributo."""
    if isinstance(registro, Mapping):
        return registro.get(campo)
    return getattr(registro, campo, None)


def _id_registro(registro: object) -> int | None:
    """Identificador entero no booleano del registro, o `None` si no es válido."""
    valor = _obtener_campo(registro, "id")
    if isinstance(valor, int) and not isinstance(valor, bool):
        return valor
    return None


def _agrupar_clases(
    entradas: Iterable[tuple[object, int | None]],
) -> dict[str, ClaseValor]:
    """Agrupa entradas `(valor, id)` por identidad de valor de catálogo."""
    acumulado: dict[str, dict[str, object]] = {}
    for indice, (valor, id_registro) in enumerate(entradas):
        normalizado = _normalizar_valor(valor)
        if not normalizado:
            continue
        clave = _clave_identidad(normalizado)
        if not clave:
            continue
        info = acumulado.setdefault(
            clave,
            {"variantes": {}, "ids": [], "primer_indice": indice},
        )
        variantes = info["variantes"]
        assert isinstance(variantes, dict)
        marca_id = (0, id_registro) if id_registro is not None else (1, 0)
        if normalizado in variantes:
            variante = variantes[normalizado]
            variante["conteo"] += 1
            if marca_id < variante["min_id"]:
                variante["min_id"] = marca_id
        else:
            variantes[normalizado] = {
                "conteo": 1,
                "min_id": marca_id,
                "primer_indice": indice,
            }
        if id_registro is not None:
            ids = info["ids"]
            assert isinstance(ids, list)
            ids.append(id_registro)

    resultado: dict[str, ClaseValor] = {}
    for clave, info in acumulado.items():
        variantes = info["variantes"]
        assert isinstance(variantes, dict)
        ordenadas = sorted(
            variantes.items(),
            key=lambda par: (
                -par[1]["conteo"],
                par[1]["min_id"],
                par[1]["primer_indice"],
            ),
        )
        representativa = ordenadas[0][0]
        total = sum(datos["conteo"] for _, datos in ordenadas)
        ids = info["ids"]
        assert isinstance(ids, list)
        resultado[clave] = ClaseValor(
            clave=clave,
            representativa=representativa,
            total=total,
            variantes=tuple(
                (grafia, datos["conteo"]) for grafia, datos in ordenadas
            ),
            ids=tuple(sorted(ids)),
        )
    return resultado


def clases_catalogo(
    registros: Iterable[object], definicion: DefinicionCatalogo
) -> dict[str, ClaseValor]:
    """Agrupa los registros vigentes en clases de valor del catálogo (RF-2)."""
    if registros is None:
        return {}
    entradas = (
        (_obtener_campo(registro, definicion.campo), _id_registro(registro))
        for registro in registros
    )
    return _agrupar_clases(entradas)


def _clave_orden_valor(valor: str) -> tuple[str, str, str]:
    """Clave de orden alfabético de la spec 002 con empate determinista."""
    return (clave_orden(valor), clave_valor_catalogo(valor) or "", valor)


def valores_catalogo(
    registros: Iterable[object], definicion: DefinicionCatalogo
) -> list[ValorCatalogo]:
    """Valores presentes del catálogo con representativa y conteo sumado (RF-2)."""
    valores = [
        ValorCatalogo(
            definicion=definicion,
            clave=clase.clave,
            representativa=clase.representativa,
            total=clase.total,
            variantes=clase.variantes,
            ids=clase.ids,
        )
        for clase in clases_catalogo(registros, definicion).values()
    ]
    return sorted(valores, key=lambda valor: _clave_orden_valor(valor.representativa))


def opciones_catalogo(valores: Iterable[object] | None) -> list[str]:
    """Opciones de un catálogo abierto con su grafía representativa (RF-2, RF-20).

    Filtra `None`, cadenas vacías o solo espacios; agrupa por espacios
    normalizados y `casefold` sin quitar acentos ni inventar equivalencias;
    elige como representativa la grafía más frecuente (en empate, la primera
    encontrada en el orden de entrada, que refleja el `id` ascendente cuando los
    registros llegan ordenados) y devuelve las representativas ordenadas.
    """
    if valores is None:
        return []
    if isinstance(valores, str):
        valores = [valores]

    clases = _agrupar_clases((valor, None) for valor in valores)
    return sorted(
        (clase.representativa for clase in clases.values()),
        key=_clave_orden_valor,
    )


def resolver_valor(opciones: Iterable[object], texto: str) -> str:
    """Resuelve un valor nuevo contra las opciones existentes (RF-20, RF-21).

    Si el valor normalizado coincide con una opción tras normalizar espacios y
    sin distinguir mayúsculas de minúsculas, devuelve la opción existente (sin
    crear duplicados); en caso contrario devuelve el valor nuevo normalizado.
    Un valor vacío se rechaza con `ErrorCatalogo`.
    """
    nuevo = normalizar_valor_catalogo(texto)
    clave_nueva = clave_valor_catalogo(nuevo)
    for opcion in opciones_catalogo(opciones):
        if clave_valor_catalogo(opcion) == clave_nueva:
            return opcion
    return nuevo


def _es_concentracion_numerica(registro: object) -> bool:
    """Indica si el registro tiene `concentracion_valor` numérico no nulo."""
    valor = _obtener_campo(registro, "concentracion_valor")
    return isinstance(valor, (int, float)) and not isinstance(valor, bool)


def _mensaje_puro(registros_numericos: int) -> str:
    """Mensaje en español de rechazo al renombrar a «Puro» con concentración."""
    if registros_numericos == 1:
        detalle = "1 registro tiene concentración numérica"
    else:
        detalle = f"{registros_numericos} registros tienen concentración numérica"
    return (
        f"No se puede renombrar a «Puro»: {detalle}. "
        "Deja su concentración sin valor antes de renombrar."
    )


def evaluar_renombrado(
    registros: Iterable[object],
    definicion: DefinicionCatalogo,
    valor_origen: object,
    texto_nuevo: object,
) -> ResultadoRenombrado:
    """Evalúa puramente un renombrado de valor de catálogo (RF-9, RF-10, RF-13).

    No modifica los registros ni genera bitácora: devuelve el estado
    (`inexistente`, `rechazado_vacio`, `rechazado_duplicado`, `rechazado_puro`,
    `sin_cambio` o `actualizar`) y, si procede, la grafía de origen
    representativa, la grafía nueva normalizada, los ids afectados y el número
    de registros con concentración numérica.
    """
    lista_registros = list(registros) if registros is not None else []
    clases = clases_catalogo(lista_registros, definicion)
    clave_origen = clave_valor_catalogo(valor_origen)
    clase_origen = clases.get(clave_origen) if clave_origen is not None else None
    if clase_origen is None:
        texto_origen = _normalizar_valor(valor_origen)
        if texto_origen:
            mensaje = (
                f"El valor «{texto_origen}» ya no existe en el catálogo."
            )
        else:
            mensaje = "El valor indicado ya no existe en el catálogo."
        return ResultadoRenombrado(
            estado=RENOMBRADO_INEXISTENTE,
            mensaje=mensaje,
            valor_origen=texto_origen or None,
        )

    try:
        nuevo_normalizado = normalizar_valor_catalogo(texto_nuevo)
    except ErrorCatalogo as error:
        return ResultadoRenombrado(
            estado=RENOMBRADO_RECHAZADO_VACIO,
            mensaje=str(error),
            valor_origen=clase_origen.representativa,
        )

    clave_nueva = clave_valor_catalogo(nuevo_normalizado)
    if clave_nueva is None:
        return ResultadoRenombrado(
            estado=RENOMBRADO_RECHAZADO_VACIO,
            mensaje=_MENSAJE_VALOR_VACIO,
            valor_origen=clase_origen.representativa,
        )
    if clave_nueva in clases and clave_nueva != clave_origen:
        return ResultadoRenombrado(
            estado=RENOMBRADO_RECHAZADO_DUPLICADO,
            mensaje=f"El valor «{nuevo_normalizado}» ya existe en el catálogo.",
            valor_origen=clase_origen.representativa,
            valor_nuevo=nuevo_normalizado,
        )

    if definicion.clave in _CLAVES_UNIDAD and es_puro_unidad(nuevo_normalizado):
        registros_puro = sum(
            1
            for registro in lista_registros
            if clave_valor_catalogo(_obtener_campo(registro, definicion.campo))
            == clave_origen
            and _es_concentracion_numerica(registro)
        )
        if registros_puro > 0:
            return ResultadoRenombrado(
                estado=RENOMBRADO_RECHAZADO_PURO,
                mensaje=_mensaje_puro(registros_puro),
                valor_origen=clase_origen.representativa,
                valor_nuevo=nuevo_normalizado,
                registros_puro=registros_puro,
            )

    if (
        clave_nueva == clave_origen
        and nuevo_normalizado == clase_origen.representativa
    ):
        return ResultadoRenombrado(
            estado=RENOMBRADO_SIN_CAMBIO,
            valor_origen=clase_origen.representativa,
            valor_nuevo=nuevo_normalizado,
        )

    return ResultadoRenombrado(
        estado=RENOMBRADO_ACTUALIZAR,
        valor_origen=clase_origen.representativa,
        valor_nuevo=nuevo_normalizado,
        registros_afectados=clase_origen.total,
        ids_afectados=clase_origen.ids,
    )


def posicion_zona_canonica(texto: object) -> int | None:
    """Posición 0..2 de una zona canónica por identidad de catálogo (RF-18, RF-19).

    La normalización conserva las tildes: «Meson 3 central» sin tilde no es la
    zona canónica «Mesón 3 central». Devuelve `None` si no es canónica.
    """
    clave = clave_valor_catalogo(texto)
    if clave is None or clave not in _CLAVES_CANONICAS:
        return None
    return _CLAVES_CANONICAS.index(clave)


def etiqueta_ubicacion(zona: str, ubicacion: str) -> str:
    """Etiqueta de una ubicación cuando coincide en identidad con su zona (RF-18).

    Devuelve `<ubicación> (mesón)` solo si la zona es la clase canónica
    «Mesón 3 central»; en cualquier otra zona coincidente devuelve
    `<ubicación> (ubicación)`. Si no coinciden, devuelve la ubicación visible.
    """
    visible = _normalizar_valor(ubicacion)
    clave_zona = clave_valor_catalogo(zona)
    clave_ubicacion = clave_valor_catalogo(ubicacion)
    if clave_zona is not None and clave_zona == clave_ubicacion:
        if clave_zona == _CLAVES_CANONICAS[2]:
            return f"{visible} (mesón)"
        return f"{visible} (ubicación)"
    return visible or (str(ubicacion) if ubicacion is not None else "")


def opciones_nfpa(presentes: Iterable[object]) -> list[str]:
    """Sugerencias base NFPA 704 (OX, W, SA) más los valores libres presentes (RF-20).

    Las sugerencias base conservan su orden y grafía; los valores presentes se
    añaden con su grafía representativa en orden alfabético sin duplicar los que
    coincidan con una sugerencia. Los valores libres (por ejemplo «Corrosivo»)
    se conservan tal cual, sin conversión ni mapeo al estándar.
    """
    resultado: list[str] = list(SUGERENCIAS_NFPA)
    vistos: set[str] = {
        clave_valor_catalogo(sugerencia) or sugerencia
        for sugerencia in SUGERENCIAS_NFPA
    }
    for opcion in opciones_catalogo(presentes):
        clave = clave_valor_catalogo(opcion)
        if clave is None or clave in vistos:
            continue
        vistos.add(clave)
        resultado.append(opcion)
    return resultado
