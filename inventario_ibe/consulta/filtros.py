"""Filtros, orden, paginación, agregados y transiciones puras (RF-6, RF-10 a RF-18, RF-22 a RF-29).

Módulo sin `reflex`, sin base de datos, sin reloj ni estado global: todas las
entradas llegan por argumento y las salidas se recalculan de forma determinista.
Reutiliza la normalización de búsqueda y orden de
`inventario_ibe.consulta.normalizacion`.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass, replace
from math import ceil

from inventario_ibe.consulta.formato import resumen_rango
from inventario_ibe.consulta.normalizacion import (
    clave_orden,
    coincide_busqueda,
    normalizar_consulta,
    plegar_texto,
)
from inventario_ibe.gestion.alertas import estado_alerta

#: Orden canónico de las zonas de Reactivos en tarjetas KPI y selector agrupado.
ZONAS_REACTIVOS: tuple[str, ...] = ("Estantes", "Nevera", "Mesón 3 central")

#: Secciones navegables de la consulta.
SECCION_REACTIVOS = "reactivos"
SECCION_BIBLIOTECA = "biblioteca"
SECCION_HISTORIAL = "historial"

TOTAL_REACTIVOS = "Total de reactivos"
TOTAL_BIBLIOTECA = "Total de Biblioteca"
TAMANO_PAGINA = 25

#: Sufijo legible de una ubicación que coincide con el nombre de su zona.
_TIPO_UBICACION_COINCIDE: dict[str, str] = {
    plegar_texto("Estantes"): "estante",
    plegar_texto("Nevera"): "nevera",
    plegar_texto("Mesón 3 central"): "mesón",
}

_CANONICO_ZONA: dict[str, str] = {
    plegar_texto(zona): zona for zona in ZONAS_REACTIVOS
}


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
    """Opción de ubicación física asociada a su zona (RF-14)."""

    zona: str
    ubicacion: str
    etiqueta_visible: str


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


def _texto_visible(valor: object) -> str:
    """Texto de visualización con espacios recortados y colapsados."""
    if valor is None:
        return ""
    return " ".join(str(valor).split())


def _clave_filtro(valor: object) -> str | None:
    """Clave normalizada de un filtro de igualdad; vacío o `None` es sin filtro."""
    if valor is None:
        return None
    clave = plegar_texto(str(valor))
    return clave or None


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
) -> dict[str, int]:
    """Totales globales de Reactivos y de cada zona canónica (RF-10, RF-18)."""
    agregados: dict[str, int] = {
        "total": 0,
        "Estantes": 0,
        "Nevera": 0,
        "Mesón 3 central": 0,
    }
    for reactivo in reactivos:
        agregados["total"] += 1
        clave_zona = _clave_filtro(reactivo.get("zona"))
        if clave_zona is not None:
            zona_canonica = _CANONICO_ZONA.get(clave_zona)
            if zona_canonica is not None:
                agregados[zona_canonica] += 1
    return agregados


def agregados_biblioteca(
    libros: Iterable[dict[str, object]],
) -> list[tuple[str, int]]:
    """Total de Biblioteca y conteo por categoría presente no nula (RF-16, RF-18)."""
    total = 0
    categorias: dict[str, tuple[str, int]] = {}
    for libro in libros:
        total += 1
        categoria = _texto_visible(libro.get("categoria"))
        clave = plegar_texto(categoria)
        if not clave:
            continue
        if clave in categorias:
            visible, conteo = categorias[clave]
            categorias[clave] = (visible, conteo + 1)
        else:
            categorias[clave] = (categoria, 1)

    ordenadas = sorted(
        categorias.values(), key=lambda par: clave_orden(par[0])
    )
    return [(TOTAL_BIBLIOTECA, total)] + ordenadas


def _etiqueta_ubicacion(zona: str, ubicacion: str) -> str:
    """Etiqueta visible de una ubicación; la coincidente con su zona se aclara (RF-14)."""
    if plegar_texto(zona) == plegar_texto(ubicacion):
        clave_zona = plegar_texto(zona)
        tipo = _TIPO_UBICACION_COINCIDE.get(clave_zona, "ubicación")
        return f"{ubicacion} ({tipo})"
    return ubicacion


def opciones_ubicacion(
    reactivos: Iterable[dict[str, object]],
) -> list[GrupoUbicacion]:
    """Lista todas las ubicaciones no vacías agrupadas y ordenadas por zona (RF-14)."""
    opciones: dict[tuple[str, str], GrupoUbicacion] = {}
    for reactivo in reactivos:
        zona_visible = _texto_visible(reactivo.get("zona"))
        ubicacion_visible = _texto_visible(reactivo.get("ubicacion"))
        if not zona_visible or not ubicacion_visible:
            continue
        clave_zona = plegar_texto(zona_visible)
        zona = _CANONICO_ZONA.get(clave_zona, zona_visible)
        clave = (plegar_texto(zona), plegar_texto(ubicacion_visible))
        if clave not in opciones:
            opciones[clave] = GrupoUbicacion(
                zona=zona,
                ubicacion=ubicacion_visible,
                etiqueta_visible=_etiqueta_ubicacion(zona, ubicacion_visible),
            )

    def _orden(opcion: GrupoUbicacion) -> tuple[int, str, str, str]:
        clave_zona = plegar_texto(opcion.zona)
        if clave_zona in _CANONICO_ZONA:
            posicion = ZONAS_REACTIVOS.index(_CANONICO_ZONA[clave_zona])
        else:
            posicion = len(ZONAS_REACTIVOS)
        return (
            posicion,
            clave_zona,
            clave_orden(opcion.ubicacion),
            opcion.ubicacion,
        )

    return sorted(opciones.values(), key=_orden)


def zona_de_ubicacion(
    opciones: list[GrupoUbicacion], ubicacion: str | None
) -> str | None:
    """Devuelve la zona a la que pertenece una ubicación, o `None` si no está."""
    clave = _clave_filtro(ubicacion)
    if clave is None:
        return None
    for opcion in opciones:
        if plegar_texto(opcion.ubicacion) == clave:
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
    ubicacion: str | None,
    opciones: Iterable[GrupoUbicacion],
) -> FiltrosReactivos:
    """Selecciona una ubicación y activa su zona; «Todas» no cambia la tarjeta (RF-13)."""
    if ubicacion is None or not _clave_filtro(ubicacion):
        return replace(filtros, ubicacion=None, pagina=1)

    opciones_lista = list(opciones)
    clave = plegar_texto(ubicacion)
    for opcion in opciones_lista:
        if plegar_texto(opcion.ubicacion) == clave:
            return replace(
                filtros,
                zona=opcion.zona,
                ubicacion=opcion.ubicacion,
                pagina=1,
            )

    zona_encontrada = zona_de_ubicacion(opciones_lista, ubicacion)
    return replace(
        filtros,
        zona=zona_encontrada if zona_encontrada is not None else filtros.zona,
        ubicacion=ubicacion.strip(),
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
