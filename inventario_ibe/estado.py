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

from typing import Any, TypedDict

import reflex as rx

from inventario_ibe import db
from inventario_ibe.consulta import datos, filtros, formato
from inventario_ibe.consulta.filtros import (
    SECCION_BIBLIOTECA,
    SECCION_REACTIVOS,
    TOTAL_BIBLIOTECA,
    TOTAL_REACTIVOS,
    ZONAS_REACTIVOS,
    FiltrosBiblioteca,
    FiltrosReactivos,
    PaginaResultado,
)
from inventario_ibe.consulta.normalizacion import plegar_texto

SECCIONES: tuple[str, ...] = (SECCION_REACTIVOS, SECCION_BIBLIOTECA)

#: Valor centinela de «Todas las ubicaciones» en el selector (Radix Select no
#: admite opciones con valor de cadena vacía; RF-14).
VALOR_TODAS_UBICACIONES = "__todas__"


class OpcionUbicacionEstado(TypedDict):
    """Opción de ubicación serializada para el selector agrupado (RF-14)."""

    ubicacion: str
    etiqueta: str


class GrupoUbicacionEstado(TypedDict):
    """Grupo de ubicaciones por zona para el selector (RF-14)."""

    zona: str
    ubicaciones: list[OpcionUbicacionEstado]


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


def _clave(valor: str | None) -> str:
    """Clave normalizada para comparar filtros activos con etiquetas visibles."""
    return plegar_texto(valor or "")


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

    # --- Filtros independientes de Reactivos (RF-8) ---
    r_busqueda: str = ""
    r_zona: str | None = None
    r_ubicacion: str | None = None
    r_riesgo_alto: bool = False
    r_pagina: int = 1

    # --- Filtros independientes de Biblioteca (RF-9) ---
    b_busqueda: str = ""
    b_categoria: str | None = None
    b_pagina: int = 1

    # --- Ficha de detalle (RF-38, RF-42) ---
    ficha_abierta: bool = False
    ficha_origen: str | None = None
    ficha_id: int | None = None

    # ------------------------------------------------------------------
    # Carga de datos
    # ------------------------------------------------------------------

    def _cargar_reactivos(self) -> None:
        filas, error = _leer_seccion(SECCION_REACTIVOS)
        if error is None:
            self.reactivos_datos = filas
            self.reactivos_cargado = True
            self.reactivos_error = None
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
        else:
            self.biblioteca_datos = []
            self.biblioteca_cargado = False
            self.biblioteca_error = error

    def _asegurar_carga(self, seccion: str) -> None:
        """Carga una sección solo si todavía no se ha cargado ni fallado."""
        if seccion == SECCION_REACTIVOS:
            if not self.reactivos_cargado and self.reactivos_error is None:
                self._cargar_reactivos()
        elif seccion == SECCION_BIBLIOTECA:
            if not self.biblioteca_cargado and self.biblioteca_error is None:
                self._cargar_biblioteca()

    @rx.event
    def cargar_inventario(self) -> None:
        """Carga inicial de la página (`on_load`): recarga ambas secciones (RF-45).

        Se recargan siempre Reactivos y Biblioteca en cada `on_load`, aunque la
        sesión conserve datos de una visita anterior, para reflejar una recarga
        del inventario desde consola al refrescar la vista. Cada sección se lee
        y actualiza de forma independiente; un error en una no impide cargar la
        otra y mantiene el mensaje en español de RF-47 para «Reintentar».
        """
        self._cargar_reactivos()
        self._cargar_biblioteca()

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
    def reintentar_seccion_activa(self) -> None:
        """Botón «Reintentar» de la sección visible en ese momento."""
        if self.seccion_activa == SECCION_BIBLIOTECA:
            self._cargar_biblioteca()
        else:
            self._cargar_reactivos()

    # ------------------------------------------------------------------
    # Sección y drawer
    # ------------------------------------------------------------------

    @rx.event
    def cambiar_seccion(self, seccion: str) -> None:
        """Cambia de sección conservando filtros y poniendo la mostrada en página 1 (RF-6)."""
        if seccion not in SECCIONES:
            return
        nuevos_r, nuevos_b = filtros.cambiar_seccion(
            seccion,
            self._filtros_reactivos_actuales(),
            self._filtros_biblioteca_actuales(),
        )
        self._aplicar_filtros_reactivos(nuevos_r)
        self._aplicar_filtros_biblioteca(nuevos_b)
        self.seccion_activa = seccion
        self.drawer_abierto = False
        self._asegurar_carga(seccion)

    @rx.event
    def abrir_drawer(self) -> None:
        """Abre el panel lateral de navegación en móvil (RF-7)."""
        self.drawer_abierto = True

    @rx.event
    def cerrar_drawer(self) -> None:
        """Cierra el panel lateral de navegación en móvil (RF-7)."""
        self.drawer_abierto = False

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
        """Elige una ubicación manteniendo la coherencia con la zona KPI (RF-13).

        Acepta `None`, cadena vacía o el valor centinela de «Todas las
        ubicaciones» del selector como ausencia de filtro de ubicación.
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
    def limpiar_filtros_reactivos(self) -> None:
        """Restablece Reactivos a Total, sin filtros y página 1 (RF-25)."""
        self._aplicar_filtros_reactivos(filtros.restablecer_reactivos())

    @rx.event
    def limpiar_filtros_biblioteca(self) -> None:
        """Restablece Biblioteca a Total, sin filtros y página 1 (RF-25)."""
        self._aplicar_filtros_biblioteca(filtros.restablecer_biblioteca())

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
    # Ficha de detalle
    # ------------------------------------------------------------------

    @rx.event
    def abrir_ficha(self, id_registro: int, origen: str | None = None) -> None:
        """Abre la ficha del registro indicado guardando su origen (RF-38)."""
        self.ficha_id = id_registro
        self.ficha_origen = (
            origen if origen in SECCIONES else self.seccion_activa
        )
        self.ficha_abierta = True

    @rx.event
    def cerrar_ficha(self) -> None:
        """Cierra la ficha conservando origen e id para la devolución de foco (RF-42)."""
        self.ficha_abierta = False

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

    # ------------------------------------------------------------------
    # Derivados: agregados KPI y conteos globales (RF-10, RF-16, RF-18)
    # ------------------------------------------------------------------

    @rx.var(cache=True)
    def kpis_reactivos(self) -> list[dict[str, Any]]:
        """Cuatro tarjetas KPI de Reactivos con conteo global y estado activo."""
        if self.reactivos_disponible:
            agregados: dict[str, int | None] = dict(
                filtros.agregados_reactivos(self.reactivos_datos)
            )
        else:
            agregados = {
                "total": None,
                "Estantes": None,
                "Nevera": None,
                "Mesón 3 central": None,
            }

        zona_activa = _clave(self.r_zona)
        kpis: list[dict[str, Any]] = [
            {
                "etiqueta": TOTAL_REACTIVOS,
                "zona": None,
                "conteo": agregados.get("total"),
                "activa": not zona_activa,
            }
        ]
        for zona in ZONAS_REACTIVOS:
            kpis.append(
                {
                    "etiqueta": zona,
                    "zona": zona,
                    "conteo": agregados.get(zona),
                    "activa": bool(zona_activa) and zona_activa == _clave(zona),
                }
            )
        return kpis

    @rx.var(cache=True)
    def kpis_biblioteca(self) -> list[dict[str, Any]]:
        """Total de Biblioteca y una tarjeta por categoría presente (RF-16)."""
        categoria_activa = _clave(self.b_categoria)
        if not self.biblioteca_disponible:
            return [
                {
                    "etiqueta": TOTAL_BIBLIOTECA,
                    "categoria": None,
                    "conteo": None,
                    "activa": not categoria_activa,
                }
            ]

        kpis: list[dict[str, Any]] = []
        for indice, (etiqueta, conteo) in enumerate(
            filtros.agregados_biblioteca(self.biblioteca_datos)
        ):
            es_total = indice == 0 and etiqueta == TOTAL_BIBLIOTECA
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
                }
            )
        return kpis

    @rx.var(cache=True)
    def total_reactivos(self) -> int | None:
        """Total global de Reactivos para el sidebar; `None` en error o carga."""
        if not self.reactivos_disponible:
            return None
        return filtros.agregados_reactivos(self.reactivos_datos).get("total")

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
        """Ubicaciones no vacías agrupables por zona, sin recortar por filtros."""
        if not self.reactivos_disponible:
            return []
        return [
            {
                "zona": opcion.zona,
                "ubicacion": opcion.ubicacion,
                "etiqueta": opcion.etiqueta_visible,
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
                    ubicacion=opcion["ubicacion"],
                    etiqueta=opcion["etiqueta"],
                )
            )
        return grupos

    @rx.var(cache=True)
    def r_ubicacion_selector(self) -> str:
        """Valor del selector de ubicación; centinela cuando es «Todas» (RF-13)."""
        return self.r_ubicacion or VALOR_TODAS_UBICACIONES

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
    def ficha_bloques(self) -> list[dict[str, str]]:
        """Bloques etiqueta/valor de la ficha abierta (16 o 5 según origen)."""
        if self.ficha_origen == SECCION_REACTIVOS:
            if not self.reactivos_disponible:
                return []
            registro = self._registro_por_id(
                self.reactivos_datos, self.ficha_id
            )
            if registro is None:
                return []
            bloques = formato.bloques_detalle_reactivo(registro)
        elif self.ficha_origen == SECCION_BIBLIOTECA:
            if not self.biblioteca_disponible:
                return []
            registro = self._registro_por_id(
                self.biblioteca_datos, self.ficha_id
            )
            if registro is None:
                return []
            bloques = formato.bloques_detalle_biblioteca(registro)
        else:
            return []

        return [
            {"etiqueta": etiqueta, "valor": valor}
            for etiqueta, valor in bloques
        ]

    @rx.var(cache=True)
    def ficha_titulo(self) -> str:
        """Nombre o título del registro de la ficha para su etiqueta accesible."""
        bloques = self.ficha_bloques
        if not bloques:
            return "Detalle del registro"
        return bloques[0]["valor"]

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
