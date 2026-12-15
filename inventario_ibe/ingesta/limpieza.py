"""Extracción y ensamblado de los registros del libro ya leído.

Cubre sustancias (RF-3, RF-4, RF-6, RF-17), bibliografía (RF-5, RF-9), duplicados
(RF-16) y el ensamblado del resultado completo de una carga (RF-13 a RF-15).

Este módulo es puro: recibe filas de `Celda` y devuelve diccionarios y avisos. No
lee ficheros, no toca la base de datos y no importa `models` ni `reflex`.

La conversión de cada celda a texto la hace `texto_mostrado` (RF-7, RF-8): aquí no
se convierte ningún valor numérico ni se redondea nada. Los campos que la hoja no
provee quedan como `None`, nunca como cadena vacía.

Cada registro extraído lleva además la clave interna `_fila` con su número de fila
real del libro (1-based). No es una columna de la base de datos: sirve para citar
la fila en los avisos y en los duplicados, y **T8 debe eliminarla antes de
insertar** (`CAMPOS_REACTIVO` y `CAMPOS_BIBLIOGRAFIA` son el contrato de columnas).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Iterable, Mapping, Sequence

from inventario_ibe.ingesta.excel import (
    FILAS_CABECERA_BIBLIOTECA,
    FILAS_CABECERA_SUSTANCIAS,
    ZONA_BIBLIOTECA,
    ZONAS_SUSTANCIAS,
    Celda,
    LibroCrudo,
    LibroInvalido,
    mapa_columnas,
    resolver_hojas,
    unir_cabeceras,
)
from inventario_ibe.ingesta.texto import clave_texto, texto_mostrado, texto_normalizado

#: Zona de la hoja del Mesón 3 central (sin espacios finales).
ZONA_MESON = "Mesón 3 central"

#: Estado de préstamo que asigna la carga inicial (RF-5).
#:
#: Es el mismo literal que `models.ESTADO_PRESTAMO_DISPONIBLE`. Se repite aquí a
#: propósito: la regla de capas prohíbe que `ingesta` importe `models`, y este
#: módulo debe poder probarse sin esquema ni base de datos.
ESTADO_PRESTAMO_DISPONIBLE = "disponible"

#: Códigos de aviso de la extracción y del ensamblado.
CODIGO_SIN_UBICACION = "SIN_UBICACION"
CODIGO_FILA_SIN_NOMBRE_CON_DATOS = "FILA_SIN_NOMBRE_CON_DATOS"
CODIGO_TITULO_AUSENTE_CON_DATOS = "TITULO_AUSENTE_CON_DATOS"
CODIGO_DUPLICADO = "DUPLICADO"
CODIGO_HOJA_VACIA = "HOJA_VACIA"

#: Códigos que indican una fila descartada por no tener nombre ni título.
_CODIGOS_DESCARTE = (CODIGO_FILA_SIN_NOMBRE_CON_DATOS, CODIGO_TITULO_AUSENTE_CON_DATOS)

#: Campos de un registro de reactivo, en el orden del modelo (`models.Reactivo`).
CAMPOS_REACTIVO = (
    "zona",
    "ubicacion",
    "categoria",
    "nombre",
    "marca",
    "formula",
    "etiqueta",
    "estado_fisico",
    "concentracion",
    "recipiente",
    "observaciones",
    "volumen",
    "masa",
    "nro_envases",
    "nfpa_salud",
    "nfpa_inflamabilidad",
    "nfpa_reactividad",
    "nfpa_especifico",
)

#: Campos que se leen de la hoja; `zona` se fija por parámetro y `ubicacion` se
#: resuelve con la herencia de RF-6.
_CAMPOS_DE_HOJA = tuple(
    campo
    for campo in CAMPOS_REACTIVO
    if campo not in ("zona", "ubicacion")
)

#: Campos de un registro bibliográfico, en el orden del modelo
#: (`models.MaterialBibliografico`). La columna de préstamos del libro no aparece
#: aquí: su contenido se ignora por completo (RF-5).
CAMPOS_BIBLIOGRAFIA = ("titulo", "autor", "categoria", "codigo", "estado_prestamo")


@dataclass(frozen=True)
class Aviso:
    """Incidencia detectada durante la carga, con su hoja y su fila real."""

    codigo: str
    hoja: str | None
    fila: int | None
    detalle: str


@dataclass(frozen=True)
class ResultadoCarga:
    """Resultado completo de procesar un libro.

    Lo construye `procesar_libro` al final de la carga. Los valores por defecto son
    neutros para que el resultado de un aborto temprano no tenga que rellenar listas.
    """

    valido: bool = True
    causa_aborto: str | None = None
    reactivos: list[dict] = field(default_factory=list)
    bibliografia: list[dict] = field(default_factory=list)
    conteos: dict[str, int] = field(default_factory=dict)
    avisos: list[Aviso] = field(default_factory=list)
    hojas_ignoradas: list[str] = field(default_factory=list)
    hojas_vacias: list[str] = field(default_factory=list)
    descartadas: int = 0


def extraer_sustancias(
    filas: Sequence[Sequence[Celda]],
    zona: str,
    columnas: Mapping[str, int],
    primera_fila: int,
) -> tuple[list[dict], list[Aviso]]:
    """Extrae los reactivos de una hoja de sustancias en una sola pasada.

    `filas` son las filas de datos **sin las de cabecera** y `primera_fila` es el
    número real de fila del libro (1-based) de la primera de ellas, para que los
    avisos señalen la fila del libro y no un índice interno. Pasa
    `FILAS_CABECERA_SUSTANCIAS + 1` cuando vengan de `LibroCrudo`.

    `columnas` es el mapa campo → índice que devuelve `mapa_columnas`. En Mesón 3
    central la categoría llega desde la columna `Clasificación` (alias del mapa) y
    la ubicación se fija a la propia zona, sin herencia.

    En las hojas de Estantes y Nevera, toda fila con ubicación fija la ubicación
    vigente para las siguientes, aunque no tenga nombre (RF-6). Las filas sin
    nombre no generan registro: si contienen algún dato aparte de la ubicación se
    avisa (RF-17), y si están totalmente vacías se ignoran en silencio.
    """
    if zona not in ZONAS_SUSTANCIAS:
        raise ValueError(f"La zona «{zona}» no es una hoja de sustancias reconocida.")

    registros: list[dict] = []
    avisos: list[Aviso] = []
    ubicacion_vigente: str | None = None

    for desplazamiento, fila in enumerate(filas):
        numero_fila = primera_fila + desplazamiento
        ubicacion_propia = _texto(fila, columnas, "ubicacion")

        if zona == ZONA_MESON:
            # Mesón 3 central no tiene columna de ubicación ni herencia (RF-4).
            ubicacion = ZONA_MESON
        else:
            if ubicacion_propia:
                ubicacion_vigente = ubicacion_propia
            ubicacion = ubicacion_propia or ubicacion_vigente

        nombre = _texto(fila, columnas, "nombre")
        if nombre is None:
            if _tiene_datos(fila, columnas.get("ubicacion")):
                avisos.append(
                    Aviso(
                        codigo=CODIGO_FILA_SIN_NOMBRE_CON_DATOS,
                        hoja=zona,
                        fila=numero_fila,
                        detalle="La fila no tiene nombre pero sí otros datos; no se importa.",
                    )
                )
            continue

        registro: dict = {"zona": zona, "ubicacion": ubicacion}
        for campo in _CAMPOS_DE_HOJA:
            registro[campo] = _texto(fila, columnas, campo)
        registro["_fila"] = numero_fila

        if ubicacion is None:
            avisos.append(
                Aviso(
                    codigo=CODIGO_SIN_UBICACION,
                    hoja=zona,
                    fila=numero_fila,
                    detalle=(
                        "La fila no tiene ubicación propia ni anterior en la hoja; "
                        "se conserva sin ubicación."
                    ),
                )
            )

        registros.append(registro)

    return registros, avisos


def extraer_biblioteca(
    filas: Sequence[Sequence[Celda]],
    columnas: Mapping[str, int],
    primera_fila: int,
) -> tuple[list[dict], list[Aviso]]:
    """Extrae los registros bibliográficos de la hoja de Biblioteca (RF-5, RF-9).

    `filas` son las filas de datos sin la cabecera y `primera_fila` es el número
    real de fila del libro de la primera de ellas (aquí
    `FILAS_CABECERA_BIBLIOTECA + 1`).

    La columna de préstamos se ignora por completo: no se lee, no se guarda y su
    ausencia en el mapa no es un error; todos los registros quedan con el estado
    canónico `disponible`. Las filas sin título no generan registro: si tienen
    otros datos se avisa (RF-17) y si están vacías se ignoran en silencio.

    Las categorías se canonizan en una sola pasada sobre toda la hoja, después de
    reunir los registros (plan §4.5), para que el resultado no dependa del orden de
    las filas más allá del desempate documentado.
    """
    registros: list[dict] = []
    avisos: list[Aviso] = []
    indice_prestamos = columnas.get("prestamos")

    for desplazamiento, fila in enumerate(filas):
        numero_fila = primera_fila + desplazamiento
        titulo = _texto(fila, columnas, "titulo")

        if titulo is None:
            if _tiene_datos(fila, indice_prestamos):
                avisos.append(
                    Aviso(
                        codigo=CODIGO_TITULO_AUSENTE_CON_DATOS,
                        hoja=ZONA_BIBLIOTECA,
                        fila=numero_fila,
                        detalle="La fila no tiene título pero sí otros datos; no se importa.",
                    )
                )
            continue

        registros.append(
            {
                "titulo": titulo,
                "autor": _texto(fila, columnas, "autor"),
                "categoria": _texto(fila, columnas, "categoria"),
                "codigo": _texto(fila, columnas, "codigo"),
                "estado_prestamo": ESTADO_PRESTAMO_DISPONIBLE,
                "_fila": numero_fila,
            }
        )

    canonicas = canonizar_categorias(registro["categoria"] for registro in registros)
    for registro in registros:
        categoria = registro["categoria"]
        if categoria is not None:
            registro["categoria"] = canonicas[clave_texto(categoria)]

    return registros, avisos


def canonizar_categorias(valores: Iterable[str | None]) -> dict[str, str]:
    """Unifica las variantes de categoría que solo difieren en espacios o mayúsculas.

    Devuelve `clave_texto` → forma canónica (RF-9). Las variantes se agrupan con
    `clave_texto`, que normaliza los espacios y no distingue mayúsculas pero **sí**
    conserva las tildes: `"Fisiología"` y `"Fisiologia"` son categorías distintas.
    De cada grupo gana la variante más frecuente; en caso de empate, la que aparece
    primero. Los valores `None` o en blanco se ignoran.
    """
    conteos: dict[str, dict[str, int]] = {}
    aparicion: dict[tuple[str, str], int] = {}

    for posicion, valor in enumerate(valores):
        variante = texto_normalizado(valor)
        clave = clave_texto(variante)
        if clave is None or variante is None:
            continue
        grupo = conteos.setdefault(clave, {})
        grupo[variante] = grupo.get(variante, 0) + 1
        aparicion.setdefault((clave, variante), posicion)

    return {
        clave: max(
            variantes,
            key=lambda variante: (variantes[variante], -aparicion[(clave, variante)]),
        )
        for clave, variantes in conteos.items()
    }


def detectar_duplicados(registros: Iterable[dict]) -> list[Aviso]:
    """Avisa de cada fila implicada en un registro duplicado (RF-16).

    La clave de duplicado es `(zona, nombre, marca)` en reactivos y
    `(título, autor, código)` en bibliografía, siempre con `clave_texto` (espacios
    normalizados y sin distinguir mayúsculas, conservando las tildes). Se reconoce
    el tipo por la presencia de `zona` en el registro.

    Se emite un aviso por **cada** fila implicada, incluida la primera, con la hoja
    y el número de fila real que trae la clave interna `_fila`. Los registros nunca
    se descartan ni se modifican: la spec exige conservarlos todos.
    """
    grupos: dict[tuple, list[dict]] = {}
    for registro in registros:
        grupos.setdefault(_clave_de_duplicado(registro), []).append(registro)

    avisos: list[Aviso] = []
    for grupo in grupos.values():
        if len(grupo) < 2:
            continue
        for registro in grupo:
            avisos.append(
                Aviso(
                    codigo=CODIGO_DUPLICADO,
                    hoja=_hoja_de(registro),
                    fila=registro.get("_fila"),
                    detalle=(
                        f"«{_etiqueta_de(registro)}» está duplicado: {len(grupo)} filas "
                        "coinciden en nombre y marca; se conservan todas."
                    ),
                )
            )
    return avisos


def procesar_libro(libro: LibroCrudo) -> ResultadoCarga:
    """Procesa un libro completo y devuelve su `ResultadoCarga` (RF-13 a RF-16).

    Orquesta: resolución de hojas → mapas de columnas → validación de estructura →
    extracción de las cuatro hojas → duplicados → conteos → comparación con la
    referencia. No escribe nada: quien llama decide si persiste el resultado.

    Si el libro es inválido (falta una hoja o una columna obligatoria, las hojas
    colisionan o no hay ningún registro válido), devuelve `valido=False` con la
    causa en español y **sin registros**, de modo que no se pueda insertar nada. En
    ese caso los conteos quedan a cero (o vacíos si el fallo es de resolución de
    hojas), y se informan igualmente las hojas ignoradas y las vacías conocidas.

    Las hojas reconocidas pero vacías no abortan si el resto del libro tiene datos:
    se informan en `hojas_vacias`. Las filas sin nombre o título con datos se
    cuentan en `descartadas` (las filas totalmente vacías no cuentan).
    """
    # Import local a propósito: `validacion` necesita `Aviso` de este módulo, así
    # que un import de módulo crearía un ciclo entre las dos capas.
    from inventario_ibe.ingesta.validacion import comparar_con_referencia, validar_estructura

    try:
        hojas = resolver_hojas(libro.hojas.keys())
    except LibroInvalido as error:
        return ResultadoCarga(valido=False, causa_aborto=str(error))

    reconocidas = {nombre for nombre in hojas.values() if nombre is not None}
    hojas_ignoradas = [nombre for nombre in libro.hojas if nombre not in reconocidas]

    columnas_por_zona: dict[str, dict[str, int]] = {}
    filas_por_zona: dict[str, list[list[Celda]]] = {}

    for zona in ZONAS_SUSTANCIAS:
        nombre = hojas[zona]
        if nombre is None:
            continue
        filas = libro.hojas[nombre]
        primera_cabecera = filas[0] if filas else []
        segunda_cabecera = filas[1] if len(filas) > 1 else []
        columnas_por_zona[zona] = mapa_columnas(
            unir_cabeceras(primera_cabecera, segunda_cabecera)
        )
        filas_por_zona[zona] = filas[FILAS_CABECERA_SUSTANCIAS:]

    nombre_biblioteca = hojas[ZONA_BIBLIOTECA]
    if nombre_biblioteca is not None:
        filas = libro.hojas[nombre_biblioteca]
        primera_cabecera = filas[0] if filas else []
        columnas_por_zona[ZONA_BIBLIOTECA] = mapa_columnas(
            unir_cabeceras(primera_cabecera, [])
        )
        filas_por_zona[ZONA_BIBLIOTECA] = filas[FILAS_CABECERA_BIBLIOTECA:]

    causa = validar_estructura(hojas, columnas_por_zona)
    if causa is not None:
        return ResultadoCarga(
            valido=False,
            causa_aborto=causa,
            hojas_ignoradas=hojas_ignoradas,
        )

    reactivos: list[dict] = []
    bibliografia: list[dict] = []
    avisos: list[Aviso] = []

    for zona in ZONAS_SUSTANCIAS:
        if zona not in filas_por_zona:
            continue
        registros, avisos_zona = extraer_sustancias(
            filas_por_zona[zona],
            zona,
            columnas_por_zona[zona],
            FILAS_CABECERA_SUSTANCIAS + 1,
        )
        reactivos.extend(registros)
        avisos.extend(avisos_zona)

    if ZONA_BIBLIOTECA in filas_por_zona:
        registros, avisos_biblioteca = extraer_biblioteca(
            filas_por_zona[ZONA_BIBLIOTECA],
            columnas_por_zona[ZONA_BIBLIOTECA],
            FILAS_CABECERA_BIBLIOTECA + 1,
        )
        bibliografia.extend(registros)
        avisos.extend(avisos_biblioteca)

    conteos = {zona: 0 for zona in ZONAS_SUSTANCIAS}
    for registro in reactivos:
        conteos[registro["zona"]] += 1
    conteos[ZONA_BIBLIOTECA] = len(bibliografia)

    # Una hoja reconocida está vacía cuando no aporta ningún registro válido, tenga
    # o no filas de cabecera. Así se informa igual una hoja física vacía que una que
    # solo trae encabezados (task T7: «reconocidas sin registros»).
    hojas_vacias = [
        zona
        for zona in (*ZONAS_SUSTANCIAS, ZONA_BIBLIOTECA)
        if hojas[zona] is not None and conteos[zona] == 0
    ]
    avisos.extend(
        Aviso(
            codigo=CODIGO_HOJA_VACIA,
            hoja=zona,
            fila=None,
            detalle=f"La hoja «{zona}» no contiene registros válidos.",
        )
        for zona in hojas_vacias
    )

    if not reactivos and not bibliografia:
        return ResultadoCarga(
            valido=False,
            causa_aborto=validar_estructura(hojas, columnas_por_zona, conteos),
            conteos=conteos,
            avisos=avisos,
            hojas_ignoradas=hojas_ignoradas,
            hojas_vacias=hojas_vacias,
        )

    avisos.extend(detectar_duplicados(reactivos))
    avisos.extend(detectar_duplicados(bibliografia))
    avisos.extend(comparar_con_referencia(conteos))
    descartadas = sum(1 for aviso in avisos if aviso.codigo in _CODIGOS_DESCARTE)

    return ResultadoCarga(
        valido=True,
        causa_aborto=None,
        reactivos=reactivos,
        bibliografia=bibliografia,
        conteos=conteos,
        avisos=avisos,
        hojas_ignoradas=hojas_ignoradas,
        hojas_vacias=hojas_vacias,
        descartadas=descartadas,
    )


def _texto(fila: Sequence[Celda], columnas: Mapping[str, int], campo: str) -> str | None:
    """Texto mostrado de un campo de la fila, o `None` si la hoja no lo provee."""
    indice = columnas.get(campo)
    if indice is None or indice >= len(fila):
        return None
    celda = fila[indice]
    return texto_mostrado(celda.valor, celda.formato)


def _tiene_datos(fila: Sequence[Celda], indice_ignorado: int | None = None) -> bool:
    """Indica si la fila trae algún dato, ignorando la columna indicada.

    Se revisan todas las celdas de la fila, también las de columnas desconocidas:
    así una fila sin nombre con datos en una columna no reconocida tampoco pasa en
    silencio. En sustancias se ignora la ubicación, porque la spec contempla las
    filas solo-ubicación como el mecanismo normal de la ubicación heredada (RF-6);
    en Biblioteca se ignora la columna de préstamos, que no se lee (RF-5).
    """
    for indice, celda in enumerate(fila):
        if indice == indice_ignorado:
            continue
        if texto_mostrado(celda.valor, celda.formato) is not None:
            return True
    return False


def _clave_de_duplicado(registro: dict) -> tuple:
    """Clave de comparación de duplicados, según el tipo de registro.

    En reactivos: zona almacenada, nombre y marca. En bibliografía: título, autor y
    código. `clave_texto` normaliza espacios y mayúsculas pero conserva las tildes.
    """
    if "zona" in registro:
        return (
            "reactivo",
            registro["zona"],
            clave_texto(registro.get("nombre")),
            clave_texto(registro.get("marca")),
        )
    return (
        ZONA_BIBLIOTECA,
        clave_texto(registro.get("titulo")),
        clave_texto(registro.get("autor")),
        clave_texto(registro.get("codigo")),
    )


def _hoja_de(registro: dict) -> str:
    """Hoja del aviso: la zona del reactivo o «Biblioteca»."""
    return registro.get("zona") or ZONA_BIBLIOTECA


def _etiqueta_de(registro: dict) -> str:
    """Nombre o título del registro, para los mensajes de aviso."""
    return registro.get("nombre") or registro.get("titulo") or "sin nombre"
