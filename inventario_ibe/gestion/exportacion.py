"""Exportación `.xlsx` en streaming por vista (RF-27 a RF-31, RNF-6).

Funciones puras respecto del estado de la aplicación: reciben las filas ya
filtradas por el llamador, las columnas de la vista y una ruta de destino nueva.
La escritura usa `openpyxl.Workbook(write_only=True)` para no cargar el libro en
memoria (Raspberry Pi 4, 2 GB) y respeta RF-30: los números se escriben como
celdas numéricas sin redondeo, los textos como texto y los ausentes como celdas
vacías.

Las constantes `COLUMNAS_*` son el contrato compartido con la importación del
formato simple de una fila (T15): sus encabezados son los alias que reconocerá
el lector de lotes, y `ALIAS_COLUMNAS_*` expone la correspondencia normalizada
encabezado → campo.
"""

from __future__ import annotations

import re
from collections.abc import Iterable, Mapping, Sequence
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any

from openpyxl import Workbook
from openpyxl.cell import WriteOnlyCell

from inventario_ibe.gestion.alertas import etiqueta_alerta, estado_alerta
from inventario_ibe.ingesta.texto import clave_columna

#: Columnas de la vista «Reactivos y Muestras» (RF-27): campos normalizados de
#: la ficha + stock mínimo + estado de alerta.
COLUMNAS_REACTIVOS: tuple[tuple[str, str], ...] = (
    ("nombre", "Nombre"),
    ("formula", "Fórmula"),
    ("zona", "Zona"),
    ("ubicacion", "Ubicación"),
    ("categoria", "Categoría"),
    ("marca", "Marca"),
    ("etiqueta", "Etiqueta"),
    ("estado_fisico", "Estado físico"),
    ("cantidad", "Cantidad"),
    ("unidad", "Unidad"),
    ("concentracion_valor", "Concentración"),
    ("concentracion_unidad", "Unidad de concentración"),
    ("recipiente", "Recipiente"),
    ("observaciones", "Observaciones"),
    ("nro_envases", "Número de envases"),
    ("stock_minimo", "Stock mínimo"),
    ("nfpa_salud", "NFPA salud"),
    ("nfpa_inflamabilidad", "NFPA inflamabilidad"),
    ("nfpa_reactividad", "NFPA reactividad"),
    ("nfpa_especifico", "Peligro específico"),
    ("estado_alerta", "Estado de alerta"),
)

#: Columnas de la vista «Biblioteca» (RF-28).
COLUMNAS_BIBLIOTECA: tuple[tuple[str, str], ...] = (
    ("titulo", "Título"),
    ("autor", "Autor"),
    ("categoria", "Categoría"),
    ("codigo", "Código"),
    ("estado_prestamo", "Estado de préstamo"),
)

#: Columnas de la vista «Historial de Cambios» (RF-29).
COLUMNAS_HISTORIAL: tuple[tuple[str, str], ...] = (
    ("fecha_hora", "Fecha y hora"),
    ("responsable", "Responsable"),
    ("tipo_accion", "Tipo de acción"),
    ("tipo_registro", "Tipo de registro"),
    ("nombre_registro", "Nombre o título"),
    ("impacto", "Impacto"),
)

#: Alias normalizados (clave de columna → campo) para el lector de importación.
ALIAS_COLUMNAS_REACTIVOS: dict[str, str] = {
    clave_columna(encabezado): campo
    for campo, encabezado in COLUMNAS_REACTIVOS
    if clave_columna(encabezado) is not None
}
ALIAS_COLUMNAS_BIBLIOTECA: dict[str, str] = {
    clave_columna(encabezado): campo
    for campo, encabezado in COLUMNAS_BIBLIOTECA
    if clave_columna(encabezado) is not None
}
ALIAS_COLUMNAS_HISTORIAL: dict[str, str] = {
    clave_columna(encabezado): campo
    for campo, encabezado in COLUMNAS_HISTORIAL
    if clave_columna(encabezado) is not None
}

#: Directorio de archivos temporales de exportación bajo `data/.temporales/`.
DIRECTORIO_TEMPORALES: Path = (
    Path(__file__).resolve().parents[2] / "data" / ".temporales"
)

#: Antigüedad mínima para borrar un temporal en la limpieza periódica de la app.
ANTIGUEDAD_MINIMA_TEMPORALES: timedelta = timedelta(minutes=5)

#: Patrón de nombre de una exportación válida (solo vistas de exportación).
PATRON_NOMBRE_EXPORTACION = re.compile(
    r"^inventario-(?:reactivos|biblioteca|historial)-\d{8}-\d{6}(?:-\d+)?\.xlsx$"
)


def nombre_exportacion_valido(nombre: object) -> bool:
    """Indica si el nombre corresponde a una exportación de vista permitida."""
    return isinstance(nombre, str) and PATRON_NOMBRE_EXPORTACION.fullmatch(nombre) is not None


def _valor_campo(fila: object, clave: str, encabezado: str | None = None) -> object:
    """Obtiene el valor de un campo de una fila y calcula la etiqueta de alerta."""
    if isinstance(fila, Mapping):
        if clave == "estado_alerta":
            if clave in fila and fila.get(clave) is not None:
                valor = fila.get(clave)
                if isinstance(valor, str) and valor in {"agotado", "stock_bajo"}:
                    return etiqueta_alerta(valor)
                return valor
            if encabezado is not None and encabezado in fila:
                return fila[encabezado]
            return etiqueta_alerta(estado_alerta(fila))
        if clave in fila:
            return fila.get(clave)
        if encabezado is not None and encabezado in fila:
            return fila.get(encabezado)
        return None
    valor = getattr(fila, clave, None)
    if clave == "estado_alerta":
        if isinstance(valor, str) and valor in {"agotado", "stock_bajo"}:
            return etiqueta_alerta(valor)
        return valor
    return valor


def _celda(hoja, valor: object):
    """Convierte un valor en celda respetando tipos de RF-30 y fechas legibles."""
    if valor is None or (isinstance(valor, str) and not valor.strip()):
        return None
    if isinstance(valor, datetime):
        celda = WriteOnlyCell(hoja, value=valor)
        celda.number_format = "dd/mm/yyyy hh:mm:ss"
        return celda
    if isinstance(valor, date):
        celda = WriteOnlyCell(hoja, value=valor)
        celda.number_format = "dd/mm/yyyy"
        return celda
    return valor


def generar_libro(
    filas: Iterable[object],
    columnas: Sequence[tuple[str, str]],
    hoja: str,
    ruta_destino: str | Path,
) -> Path:
    """Genera un `.xlsx` en streaming con encabezados y filas indicadas (RF-27 a RF-30).

    `columnas` es una secuencia de pares `(campo, encabezado)` como las
    constantes `COLUMNAS_*`; `filas` son mapeos (o registros con atributos) con
    los campos normalizados. Los números se escriben como números, los textos
    como texto y los ausentes como celdas vacías; las fechas se escriben como
    celdas de fecha con formato legible. Devuelve la ruta escrita.
    """
    destino = Path(ruta_destino)
    destino.parent.mkdir(parents=True, exist_ok=True)
    libro = Workbook(write_only=True)
    ws = libro.create_sheet(title=hoja)
    ws.append([encabezado for _campo, encabezado in columnas])
    for fila in filas:
        ws.append(
            [
                _celda(ws, _valor_campo(fila, campo, encabezado))
                for campo, encabezado in columnas
            ]
        )
    libro.save(destino)
    return destino


def ruta_exportacion_nueva(
    vista: str,
    momento: datetime,
    *,
    directorio: str | Path | None = None,
) -> Path:
    """Devuelve una ruta temporal nueva bajo `data/.temporales/` (sin crear el archivo).

    El nombre usa el patrón `inventario-<vista>-AAAAMMDD-HHMMSS.xlsx` y añade un
    sufijo numérico si ya existe un archivo con ese nombre, para no reutilizar
    nunca una descarga previa. La fecha llega por parámetro, no se lee el reloj.
    """
    base = Path(directorio) if directorio is not None else DIRECTORIO_TEMPORALES
    base.mkdir(parents=True, exist_ok=True)
    nombre = f"inventario-{vista}-{momento:%Y%m%d-%H%M%S}"
    candidato = base / f"{nombre}.xlsx"
    contador = 1
    while candidato.exists():
        candidato = base / f"{nombre}-{contador}.xlsx"
        contador += 1
    return candidato


def exportar_vista(
    filas: Iterable[object],
    columnas: Sequence[tuple[str, str]],
    hoja: str,
    vista: str,
    momento: datetime,
    *,
    directorio: str | Path | None = None,
) -> Path:
    """Crea un archivo temporal nuevo para una vista y lo devuelve (RF-27 a RF-31)."""
    destino = ruta_exportacion_nueva(vista, momento, directorio=directorio)
    return generar_libro(filas, columnas, hoja, destino)


def limpiar_temporales(
    directorio: str | Path | None = None,
    *,
    momento: datetime | None = None,
    antiguedad_minima: timedelta = ANTIGUEDAD_MINIMA_TEMPORALES,
) -> int:
    """Borra temporales de exportación y devuelve cuántos eliminó.

    Sin `momento` (limpieza manual/tests) borra todos los archivos. Con `momento`
    (limpieza de la carga normal) solo borra los que llevan al menos
    `antiguedad_minima` de antigüedad según el reloj recibido, para no interferir
    con una descarga en curso de otro navegador.
    """
    base = Path(directorio) if directorio is not None else DIRECTORIO_TEMPORALES
    if not base.is_dir():
        return 0
    eliminados = 0
    for ruta in base.iterdir():
        if not ruta.is_file():
            continue
        if momento is not None:
            try:
                edad = momento.timestamp() - ruta.stat().st_mtime
            except OSError:
                continue
            if edad < antiguedad_minima.total_seconds():
                continue
        ruta.unlink()
        eliminados += 1
    return eliminados
