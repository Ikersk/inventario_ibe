"""Extracción y ensamblado de los registros del libro ya leído.

Cubre sustancias (RF-3, RF-4, RF-6, RF-17), bibliografía (RF-5, RF-9), duplicados
(RF-16) y el ensamblado del resultado completo de una carga (RF-13 a RF-15).

Este módulo es puro: recibe filas de `Celda` y devuelve diccionarios y avisos. No
lee ficheros, no toca la base de datos y no importa `models` ni `reflex`.

La conversión de cada celda a texto la hace `texto_mostrado` (RF-7, RF-8). Los
valores numéricos simples se estructuran sin convertir unidades ni redondear; los
campos ausentes quedan como `None`, nunca como cadena vacía.

Cada registro extraído lleva además la clave interna `_fila` con su número de fila
real del libro (1-based). No es una columna de la base de datos: sirve para citar
la fila en los avisos y en los duplicados, y **T8 debe eliminarla antes de
insertar** (`CAMPOS_REACTIVO` y `CAMPOS_BIBLIOGRAFIA` son el contrato de columnas).
"""

from __future__ import annotations

import re
import unicodedata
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
from inventario_ibe.ingesta.texto import (
    clave_texto,
    normalizar_espacios,
    parsear_numero_simple,
    texto_mostrado,
)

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
)

#: Campos que se leen de la hoja; `zona` se fija por parámetro y `ubicacion` se
#: resuelve con la herencia de RF-6.
_CAMPOS_DE_HOJA = tuple(
    campo
    for campo in CAMPOS_REACTIVO
    if campo
    not in (
        "zona",
        "ubicacion",
        "cantidad",
        "unidad",
        "concentracion_valor",
        "concentracion_unidad",
        "nro_envases",
        "observaciones",
    )
)

#: Campos de un registro bibliográfico, en el orden del modelo
#: (`models.MaterialBibliografico`). La columna de préstamos del libro no aparece
#: aquí: su contenido se ignora por completo (RF-5).
CAMPOS_BIBLIOGRAFIA = ("titulo", "autor", "categoria", "codigo", "estado_prestamo")

_UNIDADES_CANTIDAD = ("ml", "L", "µL", "g", "kg", "mg")
_UNIDADES_CONCENTRACION = ("%", "M", "mM", "µM", "μM", "uM", "N", "mg/mL", "X")


def parsear_cantidad(texto: str | None, unidad_origen: str) -> tuple[float, str] | None:
    """Interpreta una cantidad y, si falta, usa la unidad de su columna (RF-7)."""
    if unidad_origen not in ("ml", "g"):
        raise ValueError("La unidad de origen debe ser «ml» o «g».")
    parseado = parsear_numero_simple(texto, (*_UNIDADES_CANTIDAD, ""))
    if parseado is None:
        return None
    valor, unidad = parseado
    return valor, unidad or unidad_origen


def parsear_concentracion(texto: str | None) -> tuple[float | None, str] | None:
    """Interpreta concentración numérica o la unidad excepcional «Puro» (RF-21)."""
    normalizado = normalizar_espacios(texto)
    if normalizado is None:
        return None
    if normalizado.casefold() == "puro":
        return None, "Puro"

    parseado = parsear_numero_simple(normalizado, _UNIDADES_CONCENTRACION)
    if parseado is None:
        return None
    valor, unidad = parseado
    if unidad in ("μM", "uM"):
        unidad = "µM"
    return valor, unidad


def parsear_envases(texto: str | None) -> int | None:
    """Acepta únicamente una secuencia no vacía de dígitos ASCII (RF-7)."""
    normalizado = normalizar_espacios(texto)
    if normalizado is None or re.fullmatch(r"[0-9]+", normalizado) is None:
        return None
    return int(normalizado)


def normalizar_estado_fisico(texto: str | None) -> tuple[str | None, str | None]:
    """Devuelve el estado canónico y el texto que RF-23 remite a observaciones."""
    origen = normalizar_espacios(texto)
    if origen is None:
        return None, None

    clave = origen.casefold()
    if clave == "sólido":
        return "Sólido", None
    if clave == "líquido":
        return "Líquido", None
    if clave == "otros":
        return "Otros", None

    return "Otros", origen


_MARCAS_CANONICAS = {
    "sigma": "Sigma",
    "j.t.baker": "J.T. Baker",
    "riedel de haën": "Riedel-de-Haën",
    "riedel-de-haën": "Riedel-de-Haën",
}


def _normalizar_marca(texto: str | None) -> str | None:
    """Aplica equivalencias aprobadas y conserva abiertas las marcas nuevas."""
    normalizado = normalizar_espacios(texto)
    if normalizado is None:
        return None
    return _MARCAS_CANONICAS.get(normalizado.casefold(), normalizado)


def normalizar_marca_etiqueta(
    marca: str | None, etiqueta: str | None
) -> tuple[str | None, str | None]:
    """Normaliza marcas y extrae el prefijo `Marca:` de una etiqueta (RF-25)."""
    etiqueta_limpia = normalizar_espacios(etiqueta)
    if etiqueta_limpia is None or re.match(r"^marca:", etiqueta_limpia, re.IGNORECASE) is None:
        return _normalizar_marca(marca), etiqueta_limpia

    contenido = etiqueta_limpia[len("Marca:") :]
    marca_etiqueta, separador, resto = contenido.partition(",")
    marca_extraida = _normalizar_marca(marca_etiqueta)
    if marca_extraida is None:
        # La marca existente no se toca cuando el prefijo no aporta una marca válida.
        return marca, etiqueta_limpia

    marca_previa = normalizar_espacios(marca)
    if marca_previa is None:
        etiqueta_resultante = normalizar_espacios(resto) if separador else None
        return marca_extraida, etiqueta_resultante

    marca_resultante = _normalizar_marca(marca_previa)
    resto_limpio = normalizar_espacios(resto) if separador else None
    etiqueta_resultante = (
        f"{marca_extraida}, {resto_limpio}" if resto_limpio is not None else marca_extraida
    )
    return marca_resultante, etiqueta_resultante


_RECIPIENTES_CANONICOS = {
    "viales": ("Vial", None),
    "tubo de ensayo": ("Tubo", None),
    "toper de plástico": ("Recipiente plástico", None),
    "recipiente de plástico blanco/cuadrado": ("Recipiente plástico", "blanco/cuadrado"),
    "botella grande": ("Botella", "grande"),
    "botella de plástico": ("Botella", "de plástico"),
    "frasco de compota de vidrio": ("Frasco", "de compota de vidrio"),
}


def normalizar_recipiente(texto: str | None) -> tuple[str | None, str | None]:
    """Canoniza recipientes enumerados y devuelve su detalle conservable (RF-26)."""
    normalizado = normalizar_espacios(texto)
    if normalizado is None:
        return None, None
    return _RECIPIENTES_CANONICOS.get(normalizado.casefold(), (normalizado, None))


_NFPA_RANGO = re.compile(r"(?<![0-9])([0-4])\s*(?:o|a|[-/])\s*([0-4])(?![0-9])", re.IGNORECASE)
_NFPA_NIVEL = re.compile(r"(?<![0-9])([0-4])(?![0-9])")
_NFPA_RESIDUALES = ",; "


def extraer_nfpa(texto: str | None) -> tuple[int | None, str | None]:
    """Extrae el máximo nivel NFPA válido y conserva el resto como un texto único (RF-22)."""
    normalizado = normalizar_espacios(texto)
    if normalizado is None:
        return None, None

    candidatos: list[tuple[int, int, int]] = []
    rangos = list(_NFPA_RANGO.finditer(normalizado))
    for rango in rangos:
        candidatos.append((rango.start(), rango.end(), max(int(rango[1]), int(rango[2]))))

    for nivel in _NFPA_NIVEL.finditer(normalizado):
        if any(nivel.start() < fin and nivel.end() > inicio for inicio, fin, _ in candidatos):
            continue
        candidatos.append((nivel.start(), nivel.end(), int(nivel[1])))

    if not candidatos:
        return None, normalizado

    maximo = max(valor for _, _, valor in candidatos)
    candidatos_maximos = [candidato for candidato in candidatos if candidato[2] == maximo]
    representante = min(candidatos_maximos, key=lambda candidato: candidato[0])
    candidatos_a_eliminar = [
        representante,
        *(candidato for candidato in candidatos_maximos if candidato != representante),
    ]
    intervalos: list[tuple[int, int]] = []
    for inicio, fin, _ in candidatos_a_eliminar:
        while inicio > 0 and normalizado[inicio - 1] in _NFPA_RESIDUALES:
            inicio -= 1
        while fin < len(normalizado) and normalizado[fin] in _NFPA_RESIDUALES:
            fin += 1
        intervalos.append((inicio, fin))

    intervalos.sort()
    fusionados: list[tuple[int, int]] = []
    for inicio, fin in intervalos:
        if fusionados and inicio <= fusionados[-1][1]:
            fusionados[-1] = (fusionados[-1][0], max(fusionados[-1][1], fin))
        else:
            fusionados.append((inicio, fin))

    partes: list[str] = []
    anterior = 0
    for inicio, fin in fusionados:
        partes.append(normalizado[anterior:inicio])
        anterior = fin
    partes.append(normalizado[anterior:])
    return maximo, normalizar_espacios("".join(partes))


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
    inventario_modificado: bool = False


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
            if _tiene_datos(fila, columnas, ("nombre", "ubicacion")):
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

        estado_fisico, estado_origen = normalizar_estado_fisico(
            registro["estado_fisico"]
        )
        volumen = _texto(fila, columnas, "volumen")
        masa = _texto(fila, columnas, "masa")
        parseo_volumen = parsear_cantidad(volumen, "ml")
        parseo_masa = parsear_cantidad(masa, "g")
        if parseo_volumen is not None and parseo_masa is not None:
            if estado_fisico == "Sólido":
                cantidad, unidad = parseo_masa
                cantidad_secundaria = ("Volumen secundario:", volumen)
            else:
                cantidad, unidad = parseo_volumen
                cantidad_secundaria = ("Masa secundaria:", masa)
        elif parseo_volumen is not None:
            cantidad, unidad = parseo_volumen
            cantidad_secundaria = None
        elif parseo_masa is not None:
            cantidad, unidad = parseo_masa
            cantidad_secundaria = None
        else:
            cantidad, unidad = None, None
            cantidad_secundaria = None

        concentracion = _texto(fila, columnas, "concentracion")
        parseo_concentracion = parsear_concentracion(concentracion)
        envases = _texto(fila, columnas, "nro_envases")
        nro_envases = parsear_envases(envases)

        marca, etiqueta = normalizar_marca_etiqueta(
            registro["marca"], registro["etiqueta"]
        )
        recipiente, detalle_recipiente = normalizar_recipiente(registro["recipiente"])

        nfpa_especifico = registro["nfpa_especifico"]
        niveles_nfpa: dict[str, int | None] = {}
        descripciones_nfpa: list[str | None] = []
        for campo, etiqueta_nfpa in (
            ("nfpa_salud", "NFPA salud:"),
            ("nfpa_inflamabilidad", "NFPA inflamabilidad:"),
            ("nfpa_reactividad", "NFPA reactividad:"),
        ):
            nivel, descripcion = extraer_nfpa(_texto(fila, columnas, campo))
            niveles_nfpa[campo] = nivel
            if descripcion is None:
                continue
            if nfpa_especifico is None:
                nfpa_especifico = descripcion
            else:
                descripciones_nfpa.append(_fragmento(etiqueta_nfpa, descripcion))

        registro.update(
            {
                "marca": marca,
                "etiqueta": etiqueta,
                "recipiente": recipiente,
                "estado_fisico": estado_fisico,
                "cantidad": cantidad,
                "unidad": unidad,
                "concentracion_valor": (
                    parseo_concentracion[0] if parseo_concentracion is not None else None
                ),
                "concentracion_unidad": (
                    parseo_concentracion[1] if parseo_concentracion is not None else None
                ),
                "nro_envases": nro_envases,
                **niveles_nfpa,
                "nfpa_especifico": nfpa_especifico,
                "observaciones": _construir_observaciones(
                    _texto(fila, columnas, "observaciones"),
                    volumen_no_numerico=volumen if parseo_volumen is None else None,
                    masa_no_numerica=masa if parseo_masa is None else None,
                    concentracion_no_numerica=(
                        concentracion
                        if parseo_concentracion is None
                        else None
                    ),
                    cantidad_secundaria=cantidad_secundaria,
                    envases_no_numericos=envases if nro_envases is None else None,
                    descripciones_nfpa=tuple(descripciones_nfpa),
                    estado_origen=estado_origen,
                    detalles_recipiente=(
                        (detalle_recipiente,) if detalle_recipiente is not None else ()
                    ),
                ),
            }
        )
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
    for desplazamiento, fila in enumerate(filas):
        numero_fila = primera_fila + desplazamiento
        titulo = _texto(fila, columnas, "titulo")

        if titulo is None:
            if _tiene_datos(fila, columnas, ("titulo", "prestamos")):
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


def normalizar_categoria_biblioteca(texto: str | None) -> str | None:
    """Aplica equivalencias aprobadas y conserva las categorías nuevas abiertas (RF-9)."""
    normalizada = normalizar_espacios(texto)
    if normalizada is None:
        return None

    clave = normalizada.casefold()
    if _sin_tildes(clave) == "biologia celular":
        return "Biología celular"
    equivalencias = {
        "revista cienfi": "Revista científica",
        "fisicoquimica": "Fisicoquímica",
    }
    return equivalencias.get(clave, normalizada.capitalize())


def _sin_tildes(texto: str) -> str:
    descompuesto = unicodedata.normalize("NFD", texto)
    return "".join(
        caracter for caracter in descompuesto if not unicodedata.combining(caracter)
    )


def canonizar_categorias(valores: Iterable[str | None]) -> dict[str, str]:
    """Devuelve claves de texto → categorías canónicas o nuevas normalizadas (RF-9)."""
    canonicas: dict[str, str] = {}
    for valor in valores:
        clave = clave_texto(valor)
        categoria = normalizar_categoria_biblioteca(valor)
        if clave is not None and categoria is not None:
            canonicas[clave] = categoria
    return canonicas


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


def _construir_observaciones(
    previa: str | None,
    *,
    volumen_no_numerico: str | None,
    masa_no_numerica: str | None,
    concentracion_no_numerica: str | None,
    cantidad_secundaria: tuple[str, str] | None,
    envases_no_numericos: str | None,
    descripciones_nfpa: tuple[str | None, ...],
    estado_origen: str | None,
    detalles_recipiente: tuple[str, ...] = (),
) -> str | None:
    """Compone RF-7, origen físico (RF-23) y detalles de recipiente (RF-26)."""
    fragmentos = [normalizar_espacios(previa)]
    if volumen_no_numerico is not None:
        fragmentos.append(_fragmento("Volumen:", volumen_no_numerico))
    if masa_no_numerica is not None:
        fragmentos.append(_fragmento("Masa:", masa_no_numerica))
    if concentracion_no_numerica is not None:
        fragmentos.append(_fragmento("Concentración:", concentracion_no_numerica))
    if cantidad_secundaria is not None:
        etiqueta, valor = cantidad_secundaria
        fragmentos.append(_fragmento(etiqueta, valor))
    if envases_no_numericos is not None:
        fragmentos.append(_fragmento("Envases:", envases_no_numericos))
    fragmentos.extend(descripciones_nfpa)
    fragmentos.append(normalizar_espacios(estado_origen))
    fragmentos.extend(normalizar_espacios(detalle) for detalle in detalles_recipiente)
    presentes = [fragmento for fragmento in fragmentos if fragmento is not None]
    return "; ".join(presentes) or None


def _fragmento(etiqueta: str, texto: str | None) -> str | None:
    """Añade una etiqueta a texto presente tras la limpieza tipográfica RF-8."""
    normalizado = normalizar_espacios(texto)
    return f"{etiqueta} {normalizado}" if normalizado is not None else None


def _texto(fila: Sequence[Celda], columnas: Mapping[str, int], campo: str) -> str | None:
    """Texto mostrado y normalizado de un campo, o `None` si no existe."""
    indice = columnas.get(campo)
    if indice is None or indice >= len(fila):
        return None
    celda = fila[indice]
    texto = texto_mostrado(celda.valor, celda.formato)
    if texto is None or campo not in ("nombre", "ubicacion"):
        return texto
    for indice_letra, caracter in enumerate(texto):
        if caracter.isalpha():
            return f"{texto[:indice_letra]}{caracter.upper()}{texto[indice_letra + 1:]}"
    return texto


def _tiene_datos(
    fila: Sequence[Celda],
    columnas: Mapping[str, int],
    campos_ignorados: tuple[str, ...],
) -> bool:
    """Indica si hay datos en columnas reconocidas distintas de los campos excluidos.

    La ubicación se excluye en sustancias porque una fila que solo la fija sirve
    para la herencia de RF-6; los préstamos se excluyen en Biblioteca por RF-5.
    Las columnas desconocidas se ignoran según RF-20 y nunca generan avisos.
    """
    indices_reconocidos = {
        indice for campo, indice in columnas.items() if campo not in campos_ignorados
    }
    return any(
        indice in indices_reconocidos
        and texto_mostrado(celda.valor, celda.formato) is not None
        for indice, celda in enumerate(fila)
    )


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
