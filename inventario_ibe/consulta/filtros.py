"""Filtros, orden, paginación, agregados y transiciones puras (RF-6, RF-10 a RF-18, RF-22 a RF-29).

Módulo sin `reflex`, sin base de datos, sin reloj ni estado global: todas las
entradas llegan por argumento y las salidas se recalculan de forma determinista.
Reutiliza la normalización de búsqueda y orden de
`inventario_ibe.consulta.normalizacion`.
"""

from __future__ import annotations

import json
from collections.abc import Iterable
from dataclasses import dataclass, replace
from math import ceil

from inventario_ibe.consulta.formato import resumen_rango
from inventario_ibe.consulta.normalizacion import (
    clave_orden,
    coincide_busqueda,
)
from inventario_ibe.gestion.alertas import estado_alerta
from inventario_ibe.gestion.catalogos import (
    CANONICAS_ZONA,
    DefinicionCatalogo,
    ErrorCatalogo,
    clave_valor_catalogo,
    clases_catalogo,
    definicion_catalogo,
    etiqueta_ubicacion,
    normalizar_valor_catalogo,
    posicion_zona_canonica,
    valores_catalogo,
)

#: Orden canónico de las zonas de Reactivos en tarjetas KPI y selector agrupado.
ZONAS_REACTIVOS: tuple[str, ...] = CANONICAS_ZONA

#: Secciones navegables de la consulta.
SECCION_REACTIVOS = "reactivos"
SECCION_BIBLIOTECA = "biblioteca"
SECCION_HISTORIAL = "historial"
SECCION_CATALOGOS = "catalogos"

#: Rótulo visible de la tarjeta KPI sin filtro en ambas secciones.
ETIQUETA_TOTAL = "Total"
TAMANO_PAGINA = 25

#: Texto visible de la opción sin filtro de ubicación (RF-26 de la spec 007).
TODAS_LAS_UBICACIONES = "Todas las ubicaciones"


@dataclass(frozen=True)
class FiltrosReactivos:
    """Estado de filtros y página de «Reactivos y Muestras» (RF-8, RF-26)."""

    busqueda: str = ""
    zona: str | None = None
    ubicacion: str | None = None
    riesgo_alto: bool = False
    solo_stock_bajo: bool = False
    pagina: int = 1


@dataclass(frozen=True)
class FiltrosBiblioteca:
    """Estado de filtros y página de «Biblioteca» (RF-9)."""

    busqueda: str = ""
    categoria: str | None = None
    pagina: int = 1


@dataclass(frozen=True)
class GrupoUbicacion:
    """Opción de ubicación física asociada a su zona (RF-14, RF-18).

    `valor` identifica de forma determinista el par de clases (zona, ubicación),
    de modo que una misma ubicación presente en dos zonas produce dos opciones
    distintas.
    """

    zona: str
    ubicacion: str
    etiqueta_visible: str
    valor: str = ""


@dataclass(frozen=True)
class AgregadosReactivos:
    """Total global y conteo por zona presente en el inventario (RF-19).

    `zonas` contiene una entrada `(zona_representativa, conteo)` por cada clase
    de zona presente, con las canónicas primero y las demás en orden alfabético.
    """

    total: int
    zonas: tuple[tuple[str, int], ...]


@dataclass(frozen=True)
class PaginaResultado:
    """Bloque de resultados paginado y su resumen (RF-26, RF-28)."""

    filas: list[dict[str, object]]
    pagina: int
    total_paginas: int
    total: int
    inicio: int
    fin: int
    resumen: str
    hay_anterior: bool
    hay_siguiente: bool


def _clave_filtro(valor: object) -> str | None:
    """Clave de identidad de catálogo de un filtro de igualdad (RF-18).

    Usa la identidad de catálogo de `gestion.catalogos` (espacios normalizados,
    sin distinguir mayúsculas y con tildes significativas); vacío o `None` es
    sin filtro. `plegar_texto` se reserva para la búsqueda textual.
    """
    return clave_valor_catalogo(valor)


def _id_ascendente(fila: dict[str, object]) -> int:
    """Identificador numérico para desempatar; ausente o inválido cuenta como 0."""
    valor = fila.get("id")
    if isinstance(valor, int) and not isinstance(valor, bool):
        return valor
    return 0


def es_riesgo_alto(reactivo: dict[str, object]) -> bool:
    """Indica si algún nivel NFPA numérico es 3 o 4 (RF-22).

    Los niveles ausentes no cuentan y `nfpa_especifico` no interviene.
    """
    return any(
        reactivo.get(campo) in (3, 4)
        for campo in ("nfpa_salud", "nfpa_inflamabilidad", "nfpa_reactividad")
    )


def filtrar_reactivos(
    reactivos: Iterable[dict[str, object]], filtros: FiltrosReactivos
) -> list[dict[str, object]]:
    """Filtra reactivos por conjunción de búsqueda, zona, ubicación y riesgo (RF-23)."""
    zona = _clave_filtro(filtros.zona)
    ubicacion = _clave_filtro(filtros.ubicacion)
    resultados: list[dict[str, object]] = []

    for reactivo in reactivos:
        if not coincide_busqueda(
            (
                reactivo.get("nombre"),
                reactivo.get("formula"),
                reactivo.get("etiqueta"),
            ),
            filtros.busqueda,
        ):
            continue
        if zona is not None and _clave_filtro(reactivo.get("zona")) != zona:
            continue
        if ubicacion is not None and _clave_filtro(reactivo.get("ubicacion")) != ubicacion:
            continue
        if filtros.riesgo_alto and not es_riesgo_alto(reactivo):
            continue
        if filtros.solo_stock_bajo and estado_alerta(reactivo) is None:
            continue
        resultados.append(reactivo)

    return resultados


def filtrar_biblioteca(
    libros: Iterable[dict[str, object]], filtros: FiltrosBiblioteca
) -> list[dict[str, object]]:
    """Filtra bibliografía por búsqueda (título, autor, código) y categoría (RF-21)."""
    categoria = _clave_filtro(filtros.categoria)
    resultados: list[dict[str, object]] = []

    for libro in libros:
        if not coincide_busqueda(
            (libro.get("titulo"), libro.get("autor"), libro.get("codigo")),
            filtros.busqueda,
        ):
            continue
        if categoria is not None and _clave_filtro(libro.get("categoria")) != categoria:
            continue
        resultados.append(libro)

    return resultados


def ordenar_reactivos(
    reactivos: Iterable[dict[str, object]],
) -> list[dict[str, object]]:
    """Ordena por clave plegada de `nombre` y desempate por `id` ascendente (RF-27)."""
    return sorted(
        reactivos,
        key=lambda reactivo: (
            clave_orden(
                reactivo.get("nombre")
                if isinstance(reactivo.get("nombre"), str)
                else None
            ),
            _id_ascendente(reactivo),
        ),
    )


def ordenar_biblioteca(
    libros: Iterable[dict[str, object]],
) -> list[dict[str, object]]:
    """Ordena por clave plegada de `titulo` y desempate por `id` ascendente (RF-27)."""
    return sorted(
        libros,
        key=lambda libro: (
            clave_orden(
                libro.get("titulo") if isinstance(libro.get("titulo"), str) else None
            ),
            _id_ascendente(libro),
        ),
    )


def ajustar_pagina(pagina: int, total_paginas: int) -> int:
    """Acota la página a la última válida; sin resultados devuelve 1 (RF-29)."""
    if total_paginas <= 0:
        return 1
    return max(1, min(pagina, total_paginas))


def paginar(
    resultados: Iterable[dict[str, object]],
    pagina: int,
    tamano: int = TAMANO_PAGINA,
) -> PaginaResultado:
    """Pagina en bloques de 25 filas con ajuste de página y resumen (RF-26, RF-28, RF-29)."""
    if tamano < 1:
        raise ValueError("El tamaño de página debe ser positivo.")
    filas_lista = list(resultados)
    total = len(filas_lista)
    if total == 0:
        return PaginaResultado(
            filas=[],
            pagina=1,
            total_paginas=1,
            total=0,
            inicio=0,
            fin=0,
            resumen=resumen_rango(0, 0, 0),
            hay_anterior=False,
            hay_siguiente=False,
        )

    total_paginas = ceil(total / tamano)
    pagina_ajustada = ajustar_pagina(pagina, total_paginas)
    inicio = (pagina_ajustada - 1) * tamano
    filas = filas_lista[inicio : inicio + tamano]
    return PaginaResultado(
        filas=filas,
        pagina=pagina_ajustada,
        total_paginas=total_paginas,
        total=total,
        inicio=inicio + 1,
        fin=inicio + len(filas),
        resumen=resumen_rango(inicio + 1, inicio + len(filas), total),
        hay_anterior=pagina_ajustada > 1,
        hay_siguiente=pagina_ajustada < total_paginas,
    )


def agregados_reactivos(
    reactivos: Iterable[dict[str, object]],
) -> AgregadosReactivos:
    """Total global de Reactivos y una entrada por zona presente (RF-19).

    Las zonas se agrupan por identidad de catálogo (espacios normalizados, sin
    distinguir mayúsculas y con tildes significativas). Las canónicas
    («Estantes», «Nevera», «Mesón 3 central») se ordenan primero en su orden de
    referencia; las demás, alfabéticamente después. Una zona sin registros no
    está presente y no genera entrada (sustituye el caso «Zona con conteo 0» de
    la spec 002).
    """
    lista = list(reactivos)
    definicion = definicion_catalogo("zona")
    assert definicion is not None
    valores = valores_catalogo(lista, definicion)

    def _orden_zona(valor: object) -> tuple[int, str, str]:
        representativa = getattr(valor, "representativa")
        clave = getattr(valor, "clave")
        posicion = posicion_zona_canonica(representativa)
        if posicion is None:
            posicion = len(CANONICAS_ZONA)
        return (posicion, clave_orden(representativa), clave)

    valores_ordenados = sorted(valores, key=_orden_zona)
    return AgregadosReactivos(
        total=len(lista),
        zonas=tuple(
            (valor.representativa, valor.total) for valor in valores_ordenados
        ),
    )


def agregados_biblioteca(
    libros: Iterable[dict[str, object]],
) -> list[tuple[str, int]]:
    """Entrada «Total» y conteo por categoría presente no nula (RF-16, RF-18).

    La primera entrada (posición 0) es siempre la tarjeta sin filtro, rotulada
    con `ETIQUETA_TOTAL`; no es un valor de catálogo. Las categorías se agrupan
    por identidad de catálogo (tildes significativas), con la grafía
    representativa más frecuente y el conteo sumado de todas sus variantes,
    igual que en «Catálogos».
    """
    lista = list(libros)
    definicion = definicion_catalogo("categoria_biblioteca")
    assert definicion is not None
    valores = valores_catalogo(lista, definicion)
    return [(ETIQUETA_TOTAL, len(lista))] + [
        (valor.representativa, valor.total) for valor in valores
    ]


def nombre_accesible_tarjeta(
    es_total: bool,
    tipo_valor: str | None,
    etiqueta: str,
    conteo: int | None,
) -> str | None:
    """Nombre accesible de una tarjeta KPI solo cuando colisiona con «Total».

    La tarjeta sin filtro y las tarjetas de zona o categoría cuyo texto no
    coincide con «Total» (sin distinguir capitalización ni espacios) usan el
    nombre de su contenido visible y devuelven `None`. Si una zona o categoría
    real se llama «Total», devuelve un nombre que incluye su tipo de valor, su
    texto visible y su conteo, distinto del de la tarjeta sin filtro (RF-4).
    """
    if es_total:
        return None
    if clave_valor_catalogo(etiqueta) != "total":
        return None
    if tipo_valor == "Zona":
        base, unidad = f"Zona: {etiqueta}", "reactivos"
    elif tipo_valor == "Categoría":
        base, unidad = f"Categoría: {etiqueta}", "materiales bibliográficos"
    else:
        return None
    if conteo is None:
        return base
    return f"{base}, {conteo} {unidad}"


def _campo_reactivo(reactivo: object, campo: str) -> object:
    """Lee un campo de un reactivo tipo mapping o de atributo."""
    if isinstance(reactivo, dict):
        return reactivo.get(campo)
    return getattr(reactivo, campo, None)


def _valor_par_ubicacion(clave_zona: str, clave_ubicacion: str) -> str:
    """Identificador determinista del par de clases (zona, ubicación)."""
    return json.dumps(
        [clave_zona, clave_ubicacion],
        ensure_ascii=False,
        separators=(",", ":"),
    )


def opciones_ubicacion(
    reactivos: Iterable[dict[str, object]],
) -> list[GrupoUbicacion]:
    """Opciones de ubicación agrupadas por zona y por par (zona, ubicación) (RF-14, RF-18).

    Cada opción identifica el par de clases con `valor`, de modo que una misma
    ubicación presente en zonas distintas genera una opción en cada grupo. Las
    zonas canónicas se ordenan primero por identidad de catálogo (tildes
    significativas) y las demás alfabéticamente después; dentro de cada zona,
    las ubicaciones se ordenan con la clave de la spec 002.
    """
    lista = list(reactivos)
    definicion_zona = definicion_catalogo("zona")
    definicion_ubicacion = definicion_catalogo("ubicacion")
    assert definicion_zona is not None and definicion_ubicacion is not None
    clases_zona = clases_catalogo(lista, definicion_zona)
    clases_ubicacion = clases_catalogo(lista, definicion_ubicacion)

    pares: set[tuple[str, str]] = set()
    for reactivo in lista:
        clave_zona = clave_valor_catalogo(_campo_reactivo(reactivo, "zona"))
        clave_ubicacion = clave_valor_catalogo(
            _campo_reactivo(reactivo, "ubicacion")
        )
        if clave_zona is None or clave_ubicacion is None:
            continue
        pares.add((clave_zona, clave_ubicacion))

    opciones: list[GrupoUbicacion] = []
    for clave_zona, clave_ubicacion in pares:
        clase_zona = clases_zona.get(clave_zona)
        clase_ubicacion = clases_ubicacion.get(clave_ubicacion)
        if clase_zona is None or clase_ubicacion is None:
            continue
        zona = clase_zona.representativa
        ubicacion = clase_ubicacion.representativa
        opciones.append(
            GrupoUbicacion(
                zona=zona,
                ubicacion=ubicacion,
                etiqueta_visible=etiqueta_ubicacion(zona, ubicacion),
                valor=_valor_par_ubicacion(clave_zona, clave_ubicacion),
            )
        )

    def _orden(opcion: GrupoUbicacion) -> tuple[int, str, str, str, str]:
        posicion = posicion_zona_canonica(opcion.zona)
        if posicion is None:
            posicion = len(CANONICAS_ZONA)
        clave_zona = clave_valor_catalogo(opcion.zona) or ""
        clave_ubicacion = clave_valor_catalogo(opcion.ubicacion) or ""
        return (
            posicion,
            clave_orden(opcion.zona),
            clave_zona,
            clave_orden(opcion.ubicacion),
            clave_ubicacion,
        )

    return sorted(opciones, key=_orden)


def zona_de_ubicacion(
    opciones: list[GrupoUbicacion], ubicacion: str | None
) -> str | None:
    """Devuelve la zona a la que pertenece una ubicación, o `None` si no está."""
    clave = _clave_filtro(ubicacion)
    if clave is None:
        return None
    for opcion in opciones:
        if clave_valor_catalogo(opcion.ubicacion) == clave:
            return opcion.zona
    return None


def restablecer_reactivos() -> FiltrosReactivos:
    """Filtros iniciales/limpios de Reactivos: Total, sin filtros, página 1 (RF-8, RF-25)."""
    return FiltrosReactivos()


def restablecer_biblioteca() -> FiltrosBiblioteca:
    """Filtros iniciales/limpios de Biblioteca: Total, sin filtros, página 1 (RF-9, RF-25)."""
    return FiltrosBiblioteca()


def filtros_iniciales() -> tuple[FiltrosReactivos, FiltrosBiblioteca]:
    """Estado inicial simultáneo de ambas secciones (RF-8, RF-9)."""
    return restablecer_reactivos(), restablecer_biblioteca()


def cambiar_busqueda_reactivos(
    filtros: FiltrosReactivos, busqueda: str
) -> FiltrosReactivos:
    """Actualiza la búsqueda de Reactivos y vuelve a la página 1 (RF-28)."""
    return replace(filtros, busqueda=busqueda, pagina=1)


def cambiar_busqueda_biblioteca(
    filtros: FiltrosBiblioteca, busqueda: str
) -> FiltrosBiblioteca:
    """Actualiza la búsqueda de Biblioteca y vuelve a la página 1 (RF-28)."""
    return replace(filtros, busqueda=busqueda, pagina=1)


def aplicar_tarjeta_zona(
    filtros: FiltrosReactivos, zona: str | None
) -> FiltrosReactivos:
    """Aplica una tarjeta KPI de zona o Total con alternancia y reset de ubicación (RF-11, RF-12, RF-13)."""
    if zona is None or not _clave_filtro(zona):
        nueva_zona: str | None = None
    elif (
        filtros.zona is not None
        and _clave_filtro(filtros.zona) == _clave_filtro(zona)
    ):
        nueva_zona = None
    else:
        nueva_zona = zona
    return replace(filtros, zona=nueva_zona, ubicacion=None, pagina=1)


def aplicar_tarjeta_categoria(
    filtros: FiltrosBiblioteca, categoria: str | None
) -> FiltrosBiblioteca:
    """Aplica una tarjeta de categoría o Total con alternancia (RF-17, RF-28)."""
    if categoria is None or not _clave_filtro(categoria):
        nueva_categoria: str | None = None
    elif (
        filtros.categoria is not None
        and _clave_filtro(filtros.categoria) == _clave_filtro(categoria)
    ):
        nueva_categoria = None
    else:
        nueva_categoria = categoria
    return replace(filtros, categoria=nueva_categoria, pagina=1)


def seleccionar_ubicacion(
    filtros: FiltrosReactivos,
    valor: str | None,
    opciones: Iterable[GrupoUbicacion],
) -> FiltrosReactivos:
    """Selecciona una opción de ubicación por el valor de su par zona-ubicación.

    Fija `zona` y `ubicacion` a las grafías representativas de la opción y
    vuelve a la página 1. El valor ausente o vacío equivale a «Todas las
    ubicaciones» y no cambia la tarjeta KPI activa (RF-13, RF-18). Se conserva
    la búsqueda por el texto visible de la ubicación cuando el valor recibido no
    corresponde a ningún par (compatibilidad con invocaciones por texto).
    """
    if valor is None or not _clave_filtro(valor):
        return replace(filtros, ubicacion=None, pagina=1)

    opciones_lista = list(opciones)
    for opcion in opciones_lista:
        if opcion.valor and opcion.valor == valor:
            return replace(
                filtros,
                zona=opcion.zona,
                ubicacion=opcion.ubicacion,
                pagina=1,
            )

    clave = _clave_filtro(valor)
    coincidencias = [
        opcion
        for opcion in opciones_lista
        if clave_valor_catalogo(opcion.ubicacion) == clave
    ]
    if coincidencias:
        clave_zona_actual = _clave_filtro(filtros.zona)
        for opcion in coincidencias:
            if (
                clave_zona_actual is not None
                and clave_valor_catalogo(opcion.zona) == clave_zona_actual
            ):
                return replace(
                    filtros,
                    zona=opcion.zona,
                    ubicacion=opcion.ubicacion,
                    pagina=1,
                )
        elegida = coincidencias[0]
        return replace(
            filtros,
            zona=elegida.zona,
            ubicacion=elegida.ubicacion,
            pagina=1,
        )

    zona_encontrada = zona_de_ubicacion(opciones_lista, str(valor))
    return replace(
        filtros,
        zona=zona_encontrada if zona_encontrada is not None else filtros.zona,
        ubicacion=str(valor).strip(),
        pagina=1,
    )


def establecer_riesgo_alto(
    filtros: FiltrosReactivos, activo: bool
) -> FiltrosReactivos:
    """Activa o desactiva «Riesgo alto NFPA 704» y vuelve a la página 1 (RF-22, RF-28)."""
    return replace(filtros, riesgo_alto=bool(activo), pagina=1)


def establecer_solo_stock_bajo(
    filtros: FiltrosReactivos, activo: bool
) -> FiltrosReactivos:
    """Activa o desactiva «Solo stock bajo» y vuelve a la página 1 (RF-26, RF-28)."""
    return replace(filtros, solo_stock_bajo=bool(activo), pagina=1)


def ir_a_pagina_reactivos(
    filtros: FiltrosReactivos, pagina: int
) -> FiltrosReactivos:
    """Cambia la página de Reactivos a un mínimo de 1 (RF-28)."""
    return replace(filtros, pagina=max(1, pagina))


def ir_a_pagina_biblioteca(
    filtros: FiltrosBiblioteca, pagina: int
) -> FiltrosBiblioteca:
    """Cambia la página de Biblioteca a un mínimo de 1 (RF-28)."""
    return replace(filtros, pagina=max(1, pagina))


def _hay_texto_no_blanco(texto: str | None) -> bool:
    """Indica si el texto contiene al menos un carácter no blanco."""
    return bool(texto and str(texto).strip())


def _hay_filtro_valor(valor: str | None, sin_filtro: str | None = None) -> bool:
    """Indica si el filtro de igualdad está activo y no es la opción sin filtro."""
    if valor is None:
        return False
    clave = _clave_filtro(valor)
    if clave is None:
        return False
    if sin_filtro is not None and clave == _clave_filtro(sin_filtro):
        return False
    return True


def hay_filtros_activos_reactivos(filtros: FiltrosReactivos) -> bool:
    """Indica si Reactivos tiene al menos un filtro activo (Definición «Filtro activo», RF-26).

    «Sin filtro» es solo la ausencia de valor (o en blanco): cualquier texto no
    vacío en la zona, incluidos «Total», «Total de reactivos» y sus variantes,
    es un valor de catálogo y cuenta como filtro activo. Una búsqueda sin
    caracteres no blancos, «Todas las ubicaciones» y los interruptores apagados
    no cuentan. Con inventario vacío y filtros iniciales devuelve `False`.
    """
    return (
        _hay_texto_no_blanco(filtros.busqueda)
        or _hay_filtro_valor(filtros.zona)
        or _hay_filtro_valor(filtros.ubicacion, TODAS_LAS_UBICACIONES)
        or bool(filtros.riesgo_alto)
        or bool(filtros.solo_stock_bajo)
    )


def hay_filtros_activos_biblioteca(filtros: FiltrosBiblioteca) -> bool:
    """Indica si Biblioteca tiene al menos un filtro activo (Definición «Filtro activo», RF-26).

    «Sin filtro» es solo la ausencia de valor (o en blanco): cualquier texto no
    vacío en la categoría, incluidos «Total», «Total de Biblioteca» y sus
    variantes, es un valor de catálogo y cuenta como filtro activo. Una búsqueda
    sin caracteres no blancos no cuenta. Con inventario vacío y filtros
    iniciales devuelve `False`.
    """
    return _hay_texto_no_blanco(filtros.busqueda) or _hay_filtro_valor(
        filtros.categoria
    )


def _normalizar_destino_renombrado(valor_nuevo: str | None) -> str | None:
    """Normaliza la grafía nueva o devuelve `None` si queda vacía."""
    try:
        return normalizar_valor_catalogo(valor_nuevo)
    except ErrorCatalogo:
        return None


def validar_filtros_vigentes(
    filtros_r: FiltrosReactivos,
    filtros_b: FiltrosBiblioteca,
    reactivos: Iterable[dict[str, object]] | None = None,
    libros: Iterable[dict[str, object]] | None = None,
) -> tuple[FiltrosReactivos, FiltrosBiblioteca]:
    """Restablece filtros activos que apuntan a valores inexistentes (RF-15).

    Valida la tarjeta de zona y la ubicación por par zona-ubicación de
    Reactivos y la categoría de Biblioteca contra las clases vigentes de los
    registros recibidos, usando la identidad de catálogo (tildes significativas).
    Conserva la búsqueda, los interruptores y los filtros válidos; si restablece
    algún filtro, la página de esa sección vuelve a 1. Si una sección se pasa
    como `None`, sus filtros no se validan.
    """
    nuevos_r = filtros_r
    if reactivos is not None:
        lista_r = list(reactivos)
        zonas = {
            clave
            for reactivo in lista_r
            if (clave := clave_valor_catalogo(reactivo.get("zona"))) is not None
        }
        pares = {
            (zona, ubicacion)
            for reactivo in lista_r
            if (zona := clave_valor_catalogo(reactivo.get("zona"))) is not None
            and (
                ubicacion := clave_valor_catalogo(reactivo.get("ubicacion"))
            )
            is not None
        }
        zona_clave = _clave_filtro(filtros_r.zona)
        zona_efectiva = zona_clave
        ubicacion_clave = _clave_filtro(filtros_r.ubicacion)
        ubicacion_es_todas = ubicacion_clave == _clave_filtro(
            TODAS_LAS_UBICACIONES
        )
        ubicacion_efectiva = None if ubicacion_es_todas else ubicacion_clave

        zona_invalida = zona_efectiva is not None and zona_efectiva not in zonas
        if zona_invalida:
            zona_efectiva = None

        ubicacion_invalida = False
        if ubicacion_efectiva is not None:
            if zona_efectiva is not None:
                ubicacion_valida = (
                    zona_efectiva,
                    ubicacion_efectiva,
                ) in pares
            else:
                ubicacion_valida = any(
                    ubicacion == ubicacion_efectiva
                    for _zona, ubicacion in pares
                )
            if not ubicacion_valida:
                ubicacion_invalida = True

        if zona_invalida or ubicacion_invalida:
            nuevos_r = replace(
                filtros_r,
                zona=None if zona_invalida else filtros_r.zona,
                ubicacion=(
                    None if ubicacion_invalida else filtros_r.ubicacion
                ),
                pagina=1,
            )

    nuevos_b = filtros_b
    if libros is not None:
        lista_b = list(libros)
        categorias = {
            clave
            for libro in lista_b
            if (clave := clave_valor_catalogo(libro.get("categoria")))
            is not None
        }
        categoria_clave = _clave_filtro(filtros_b.categoria)
        if (
            categoria_clave is not None
            and categoria_clave not in categorias
        ):
            nuevos_b = replace(filtros_b, categoria=None, pagina=1)

    return nuevos_r, nuevos_b


def actualizar_filtros_tras_renombrado(
    filtros_r: FiltrosReactivos,
    filtros_b: FiltrosBiblioteca,
    definicion: DefinicionCatalogo,
    valor_origen: str | None,
    valor_nuevo: str | None,
) -> tuple[FiltrosReactivos, FiltrosBiblioteca]:
    """Actualiza los filtros que apuntaban a la clase renombrada (RF-15).

    Si el filtro de zona, ubicación o categoría de Biblioteca pertenece a la
    clase de origen del catálogo renombrado, pasa a apuntar a la grafía nueva
    normalizada y conserva el resto de filtros y la página. Si el destino queda
    vacío (valor que ya no existe), restablece el filtro afectado a su valor sin
    filtro y vuelve a la página 1. Las tildes son significativas, igual que en
    la identidad de catálogo.
    """
    if isinstance(definicion, str):
        definicion = definicion_catalogo(definicion)
    if definicion is None:
        return filtros_r, filtros_b
    clave_origen = clave_valor_catalogo(valor_origen)
    if clave_origen is None:
        return filtros_r, filtros_b

    nuevo = _normalizar_destino_renombrado(valor_nuevo)

    if definicion.clave == "zona":
        if clave_valor_catalogo(filtros_r.zona) == clave_origen:
            if nuevo is None:
                return (
                    replace(filtros_r, zona=None, ubicacion=None, pagina=1),
                    filtros_b,
                )
            return replace(filtros_r, zona=nuevo), filtros_b
    elif definicion.clave == "ubicacion":
        if clave_valor_catalogo(filtros_r.ubicacion) == clave_origen:
            if nuevo is None:
                return replace(filtros_r, ubicacion=None, pagina=1), filtros_b
            return replace(filtros_r, ubicacion=nuevo), filtros_b
    elif definicion.clave == "categoria_biblioteca":
        if clave_valor_catalogo(filtros_b.categoria) == clave_origen:
            if nuevo is None:
                return filtros_r, replace(filtros_b, categoria=None, pagina=1)
            return filtros_r, replace(filtros_b, categoria=nuevo)

    return filtros_r, filtros_b


def cambiar_seccion(
    seccion: str,
    filtros_reactivos: FiltrosReactivos,
    filtros_biblioteca: FiltrosBiblioteca,
) -> tuple[FiltrosReactivos, FiltrosBiblioteca]:
    """Conserva los filtros de ambas secciones y reinicia a 1 la página de la mostrada (RF-6)."""
    if seccion == SECCION_REACTIVOS:
        return replace(filtros_reactivos, pagina=1), filtros_biblioteca
    if seccion == SECCION_BIBLIOTECA:
        return filtros_reactivos, replace(filtros_biblioteca, pagina=1)
    raise ValueError(f"Sección desconocida: {seccion}")
