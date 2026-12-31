"""Lectura pura del lote `.xlsx` en formato simple de una fila (RF-33, RF-34, RNF-6).

El formato simple tiene hojas «Reactivos» y/o «Biblioteca» (al menos una) con una
sola fila de encabezados: los mismos alias que produce `gestion.exportacion`, de
modo que un archivo exportado puede reimportarse. Los nombres de hoja y los
encabezados se reconocen tras recortar espacios, sin distinguir mayúsculas ni
tildes (`clave_columna`). Las columnas derivadas (`Estado de alerta` y
`Estado de préstamo`) se ignoran y el estado de préstamo se asigna como
`disponible`; las columnas desconocidas se ignoran y las opcionales ausentes
dejan el valor ausente.

Los valores se validan antes de escribir nada: los no conformes se conservan
íntegros en `observaciones` con una etiqueta de su columna y un aviso, sin
convertirlos ni descartarlos; las filas sin nombre o título se avisan y no
producen registro. El archivo se abre en solo lectura y nunca se modifica.

El módulo no importa interfaz, modelos ni base de datos, no ejecuta `commit` y no
lee el reloj. La inserción atómica del lote confirmado corresponde a otra capa.
"""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path

from openpyxl import load_workbook

from inventario_ibe.gestion.duplicados import Duplicado, detectar_duplicados
from inventario_ibe.gestion.exportacion import (
    ALIAS_COLUMNAS_BIBLIOTECA,
    ALIAS_COLUMNAS_REACTIVOS,
    COLUMNAS_BIBLIOTECA,
    COLUMNAS_REACTIVOS,
)
from inventario_ibe.gestion.validacion import (
    validar_estado_fisico,
    validar_nivel_nfpa,
    validar_unidad_cantidad,
    validar_unidad_concentracion,
)
from inventario_ibe.ingesta.limpieza import (
    normalizar_estado_fisico,
    parsear_envases,
)
from inventario_ibe.ingesta.texto import (
    clave_columna,
    parsear_numero_simple,
    texto_mostrado,
)

#: Hojas reconocidas del formato simple.
HOJA_REACTIVOS = "Reactivos"
HOJA_BIBLIOTECA = "Biblioteca"

#: Tamaño máximo defensivo del archivo (RNF-2). Un lote de tamaño equivalente al
#: inventario de referencia ocupa bastante menos.
LIMITE_MB = 10
LIMITE_TAMANO_BYTES = LIMITE_MB * 1024 * 1024

#: Taxonomía del resultado de una importación de lote.
RESULTADO_CONFIRMADA = "confirmada"
RESULTADO_CANCELADA = "cancelada"
RESULTADO_ABORTADA = "abortada"
RESULTADOS_IMPORTACION = (
    RESULTADO_CONFIRMADA,
    RESULTADO_CANCELADA,
    RESULTADO_ABORTADA,
)

#: Códigos de tipo de aborto (para mensajes y pruebas).
ABORTO_ARCHIVO = "archivo"
ABORTO_HOJA = "hoja"
ABORTO_COLUMNA = "columna"
ABORTO_REGISTROS = "registros"

#: Campos derivados/canónicos que se ignoran al importar.
COLUMNAS_IGNORADAS_REACTIVOS = ("estado_alerta",)
COLUMNAS_IGNORADAS_BIBLIOTECA = ("estado_prestamo",)

_ALIAS_REACTIVOS: dict[str, str] = {
    clave: campo
    for clave, campo in ALIAS_COLUMNAS_REACTIVOS.items()
    if campo not in COLUMNAS_IGNORADAS_REACTIVOS
}
_ALIAS_BIBLIOTECA: dict[str, str] = {
    clave: campo
    for clave, campo in ALIAS_COLUMNAS_BIBLIOTECA.items()
    if campo not in COLUMNAS_IGNORADAS_BIBLIOTECA
}

_CLAVES_HOJAS: dict[str, str] = {
    clave_columna(HOJA_REACTIVOS): HOJA_REACTIVOS,  # type: ignore[dict-item]
    clave_columna(HOJA_BIBLIOTECA): HOJA_BIBLIOTECA,  # type: ignore[dict-item]
}

#: Campos normalizados de cada tipo de registro (orden estable de columnas).
_CAMPOS_REACTIVO: tuple[str, ...] = tuple(
    campo
    for campo, _encabezado in COLUMNAS_REACTIVOS
    if campo not in COLUMNAS_IGNORADAS_REACTIVOS
)
_CAMPOS_BIBLIOTECA: tuple[str, ...] = tuple(
    campo
    for campo, _encabezado in COLUMNAS_BIBLIOTECA
    if campo not in COLUMNAS_IGNORADAS_BIBLIOTECA
)

#: Orden estable de etiquetas para los valores no conformes en observaciones.
ETIQUETAS_NO_CONFORMES: tuple[tuple[str, str], ...] = (
    ("cantidad", "Cantidad"),
    ("unidad", "Unidad"),
    ("concentracion_valor", "Concentración"),
    ("concentracion_unidad", "Unidad de concentración"),
    ("stock_minimo", "Stock mínimo"),
    ("nro_envases", "Envases"),
    ("nfpa_salud", "NFPA salud"),
    ("nfpa_inflamabilidad", "NFPA inflamabilidad"),
    ("nfpa_reactividad", "NFPA reactividad"),
    ("estado_fisico", "Estado físico"),
)

_CAMPOS_NUMERICOS = ("cantidad", "concentracion_valor", "stock_minimo")
_CAMPOS_NFPA = ("nfpa_salud", "nfpa_inflamabilidad", "nfpa_reactividad")
_CAMPOS_TEXTO_REACTIVO = (
    "nombre",
    "formula",
    "zona",
    "ubicacion",
    "categoria",
    "marca",
    "etiqueta",
    "recipiente",
    "observaciones",
    "nfpa_especifico",
)
_CAMPOS_TEXTO_BIBLIOTECA = ("titulo", "autor", "categoria", "codigo")


@dataclass(frozen=True)
class AvisoLote:
    """Aviso de lectura del lote con su hoja, fila y motivo en español."""

    hoja: str
    fila: int
    tipo: str
    campo: str | None
    mensaje: str


@dataclass(frozen=True)
class ResumenLote:
    """Resultado de validar un archivo antes de confirmar la importación (RF-34).

    `leidas`, `validas`, `avisos` y `duplicados` son los conteos del resumen
    previo; `registros` contiene únicamente los registros válidos del lote (sin
    las filas sin nombre o título). Si `abortada_causa` no es `None`, no hay
    registros y no debe escribirse nada.
    """

    leidas: int = 0
    validas: int = 0
    avisos: int = 0
    duplicados: int = 0
    registros: list[dict[str, object]] = field(default_factory=list)
    abortada_causa: str | None = None
    abortada_tipo: str | None = None
    detalle_avisos: list[AvisoLote] = field(default_factory=list)
    detalle_duplicados: list[Duplicado] = field(default_factory=list)
    nombre_archivo: str | None = None

    @property
    def abortada(self) -> bool:
        """Indica si la validación detuvo la importación sin escribir nada."""
        return self.abortada_causa is not None


def _abortar(
    tipo: str,
    causa: str,
    *,
    leidas: int = 0,
    validas: int = 0,
    avisos: int = 0,
    detalle_avisos: list[AvisoLote] | None = None,
) -> ResumenLote:
    return ResumenLote(
        leidas=leidas,
        validas=validas,
        avisos=avisos,
        duplicados=0,
        registros=[],
        abortada_causa=causa,
        abortada_tipo=tipo,
        detalle_avisos=list(detalle_avisos or []),
        detalle_duplicados=[],
    )


def _celda_en(
    fila: Sequence[object], indice: int | None
) -> tuple[object, str]:
    if indice is None or indice >= len(fila):
        return None, "General"
    celda = fila[indice]
    valor = getattr(celda, "value", None)
    formato = getattr(celda, "number_format", None) or "General"
    return valor, formato


def _texto(valor: object, formato: str) -> str | None:
    return texto_mostrado(valor, formato)


def _mapa_cabecera(cabecera: Sequence[object], alias: Mapping[str, str]) -> dict[str, int]:
    mapa: dict[str, int] = {}
    for indice, celda in enumerate(cabecera):
        valor = getattr(celda, "value", None)
        formato = getattr(celda, "number_format", None) or "General"
        clave = clave_columna(texto_mostrado(valor, formato))
        if clave is not None and clave in alias:
            mapa[alias[clave]] = indice
    return mapa


def _tiene_datos(fila: Sequence[object], mapa: Mapping[str, int]) -> bool:
    for indice in mapa.values():
        valor, formato = _celda_en(fila, indice)
        if _texto(valor, formato) is not None:
            return True
    return False


def _leer_texto(
    fila: Sequence[object], mapa: Mapping[str, int], campo: str
) -> str | None:
    valor, formato = _celda_en(fila, mapa.get(campo))
    return _texto(valor, formato)


def _numero_simple(
    valor: object, formato: str
) -> tuple[bool, float | None, str | None]:
    """Devuelve (valido, numero, texto_original) para una celda numérica simple."""
    texto = _texto(valor, formato)
    if texto is None:
        return True, None, None
    if isinstance(valor, bool):
        return False, None, texto
    if isinstance(valor, (int, float)):
        numero = float(valor)
        if math.isfinite(numero) and numero >= 0:
            return True, numero, texto
        return False, None, texto
    if isinstance(valor, str):
        parseado = parsear_numero_simple(valor, ("",))
        if parseado is None:
            return False, None, texto
        numero, _unidad = parseado
        if math.isfinite(numero) and numero >= 0:
            return True, numero, texto
        return False, None, texto
    return False, None, texto


def _envases(valor: object, formato: str) -> tuple[bool, int | None, str | None]:
    texto = _texto(valor, formato)
    if texto is None:
        return True, None, None
    if isinstance(valor, bool):
        return False, None, texto
    if isinstance(valor, int):
        if valor >= 0:
            return True, valor, texto
        return False, None, texto
    if isinstance(valor, str):
        parseado = parsear_envases(valor)
        if parseado is not None:
            return True, parseado, texto
        return False, None, texto
    return False, None, texto


def _nivel_nfpa(valor: object, formato: str) -> tuple[bool, int | None, str | None]:
    texto = _texto(valor, formato)
    if texto is None:
        return True, None, None
    if validar_nivel_nfpa(valor) is not None:
        return False, None, texto
    if isinstance(valor, int) and not isinstance(valor, bool):
        return True, valor, texto
    return True, int(str(valor).strip()), texto


def _aviso_no_conforme(
    hoja: str,
    fila: int,
    campo: str,
    etiqueta: str,
) -> AvisoLote:
    return AvisoLote(
        hoja=hoja,
        fila=fila,
        tipo="valor_no_conforme",
        campo=campo,
        mensaje=(
            f"El valor de «{etiqueta}» no cumple la gramática vigente; "
            "se conserva en observaciones."
        ),
    )


def _componer_observaciones(
    previa: str | None, no_conformes: Mapping[str, str]
) -> str | None:
    fragmentos: list[str] = []
    if previa is not None:
        fragmentos.append(previa)
    for campo, etiqueta in ETIQUETAS_NO_CONFORMES:
        if campo in no_conformes:
            fragmentos.append(f"{etiqueta}: {no_conformes[campo]}")
    return "; ".join(fragmentos) if fragmentos else None


def _procesar_reactivos(
    hoja: object,
    mapa: Mapping[str, int],
) -> tuple[list[dict[str, object]], list[AvisoLote], int]:
    registros: list[dict[str, object]] = []
    avisos: list[AvisoLote] = []
    leidas = 0

    for numero, fila in enumerate(
        hoja.iter_rows(min_row=2, values_only=False), start=2  # type: ignore[attr-defined]
    ):
        if not _tiene_datos(fila, mapa):
            continue
        leidas += 1
        nombre = _leer_texto(fila, mapa, "nombre")
        if nombre is None:
            avisos.append(
                AvisoLote(
                    hoja=HOJA_REACTIVOS,
                    fila=numero,
                    tipo="fila_sin_nombre",
                    campo="nombre",
                    mensaje="La fila no tiene nombre; no se importa.",
                )
            )
            continue

        registro: dict[str, object] = {campo: None for campo in _CAMPOS_REACTIVO}
        registro["_fila"] = numero
        originales: dict[str, str] = {}
        no_conformes: dict[str, str] = {}

        for campo in _CAMPOS_TEXTO_REACTIVO:
            valor = _leer_texto(fila, mapa, campo)
            registro[campo] = valor
            if valor is not None:
                originales[campo] = valor

        # Estado físico: solo los canónicos son válidos; el resto se conserva.
        estado_texto = _leer_texto(fila, mapa, "estado_fisico")
        if estado_texto is not None:
            originales["estado_fisico"] = estado_texto
            if validar_estado_fisico(estado_texto) is None:
                canonico, _origen = normalizar_estado_fisico(estado_texto)
                registro["estado_fisico"] = canonico
            else:
                no_conformes["estado_fisico"] = estado_texto

        # Unidades fijas.
        unidad = _leer_texto(fila, mapa, "unidad")
        if unidad is not None:
            originales["unidad"] = unidad
            if validar_unidad_cantidad(unidad) is None:
                registro["unidad"] = unidad
            else:
                no_conformes["unidad"] = unidad

        unidad_concentracion = _leer_texto(fila, mapa, "concentracion_unidad")
        if unidad_concentracion is not None:
            originales["concentracion_unidad"] = unidad_concentracion
            if validar_unidad_concentracion(unidad_concentracion) is None:
                registro["concentracion_unidad"] = unidad_concentracion
            else:
                no_conformes["concentracion_unidad"] = unidad_concentracion

        # Cantidades numéricas simples.
        for campo in _CAMPOS_NUMERICOS:
            valor, formato = _celda_en(fila, mapa.get(campo))
            valido, numero_valor, texto_original = _numero_simple(valor, formato)
            if texto_original is not None:
                originales[campo] = texto_original
            if not valido:
                if texto_original is not None:
                    no_conformes[campo] = texto_original
            else:
                registro[campo] = numero_valor

        # Número de envases.
        valor, formato = _celda_en(fila, mapa.get("nro_envases"))
        valido, envases, texto_original = _envases(valor, formato)
        if texto_original is not None:
            originales["nro_envases"] = texto_original
        if not valido:
            if texto_original is not None:
                no_conformes["nro_envases"] = texto_original
        else:
            registro["nro_envases"] = envases

        # Niveles NFPA 704.
        for campo in _CAMPOS_NFPA:
            valor, formato = _celda_en(fila, mapa.get(campo))
            valido, nivel, texto_original = _nivel_nfpa(valor, formato)
            if texto_original is not None:
                originales[campo] = texto_original
            if not valido:
                if texto_original is not None:
                    no_conformes[campo] = texto_original
            else:
                registro[campo] = nivel

        # «Puro» no admite valor numérico de concentración.
        if (
            registro["concentracion_unidad"] == "Puro"
            and registro["concentracion_valor"] is not None
        ):
            original = originales.get("concentracion_valor")
            if original is not None:
                no_conformes["concentracion_valor"] = original
            registro["concentracion_valor"] = None

        registro["observaciones"] = _componer_observaciones(
            registro["observaciones"], no_conformes  # type: ignore[arg-type]
        )

        for campo, etiqueta in ETIQUETAS_NO_CONFORMES:
            if campo in no_conformes:
                avisos.append(
                    _aviso_no_conforme(HOJA_REACTIVOS, numero, campo, etiqueta)
                )

        registros.append(registro)

    return registros, avisos, leidas


def _procesar_biblioteca(
    hoja: object,
    mapa: Mapping[str, int],
) -> tuple[list[dict[str, object]], list[AvisoLote], int]:
    registros: list[dict[str, object]] = []
    avisos: list[AvisoLote] = []
    leidas = 0

    for numero, fila in enumerate(
        hoja.iter_rows(min_row=2, values_only=False), start=2  # type: ignore[attr-defined]
    ):
        if not _tiene_datos(fila, mapa):
            continue
        leidas += 1
        titulo = _leer_texto(fila, mapa, "titulo")
        if titulo is None:
            avisos.append(
                AvisoLote(
                    hoja=HOJA_BIBLIOTECA,
                    fila=numero,
                    tipo="fila_sin_titulo",
                    campo="titulo",
                    mensaje="La fila no tiene título; no se importa.",
                )
            )
            continue

        registro: dict[str, object] = {
            campo: None for campo in _CAMPOS_BIBLIOTECA
        }
        for campo in _CAMPOS_TEXTO_BIBLIOTECA:
            registro[campo] = _leer_texto(fila, mapa, campo)
        registro["estado_prestamo"] = "disponible"
        registro["_fila"] = numero
        registros.append(registro)

    return registros, avisos, leidas


def leer_lote(
    ruta: str | Path,
    existentes: object = None,
) -> ResumenLote:
    """Lee y valida un lote `.xlsx` del formato simple de una fila (RF-33, RF-34).

    Devuelve un `ResumenLote`. Si el archivo no existe, no es legible, supera el
    límite de tamaño, no tiene ninguna hoja reconocida, falta la columna
    obligatoria de una hoja reconocida o no queda ningún registro válido, el
    resumen queda abortado con la causa concreta en español y sin registros.
    `existentes` se pasa a `detectar_duplicados` para comparar el lote también
    contra el inventario vigente; el archivo se abre siempre en solo lectura.
    """
    camino = Path(ruta)
    try:
        if not camino.is_file():
            return _abortar(
                ABORTO_ARCHIVO,
                "No se pudo leer el archivo .xlsx: el archivo no existe o no es accesible.",
            )
        if camino.stat().st_size > LIMITE_TAMANO_BYTES:
            return _abortar(
                ABORTO_ARCHIVO,
                f"El archivo supera el límite permitido de {LIMITE_MB} MB.",
            )
    except OSError:
        return _abortar(
            ABORTO_ARCHIVO,
            "No se pudo leer el archivo .xlsx: el archivo no es accesible.",
        )

    libro = None
    try:
        try:
            libro = load_workbook(camino, read_only=True, data_only=True)
        except Exception:
            return _abortar(
                ABORTO_ARCHIVO,
                "No se pudo leer el archivo .xlsx; comprueba que es un libro de Excel válido.",
            )

        hojas: dict[str, object] = {}
        for nombre in libro.sheetnames:
            canonico = _CLAVES_HOJAS.get(clave_columna(nombre) or "")
            if canonico is not None and canonico not in hojas:
                hojas[canonico] = libro[nombre]
        if not hojas:
            return _abortar(
                ABORTO_HOJA,
                "El archivo no contiene ninguna hoja reconocida: "
                "se esperaba «Reactivos» o «Biblioteca».",
            )

        mapas: dict[str, dict[str, int]] = {}
        for nombre in (HOJA_REACTIVOS, HOJA_BIBLIOTECA):
            hoja = hojas.get(nombre)
            if hoja is None:
                continue
            alias = (
                _ALIAS_REACTIVOS
                if nombre == HOJA_REACTIVOS
                else _ALIAS_BIBLIOTECA
            )
            cabecera = next(
                hoja.iter_rows(min_row=1, max_row=1, values_only=False), ()  # type: ignore[attr-defined]
            )
            mapa = _mapa_cabecera(cabecera, alias)
            requerido = "nombre" if nombre == HOJA_REACTIVOS else "titulo"
            if requerido not in mapa:
                etiqueta = "Nombre" if nombre == HOJA_REACTIVOS else "Título"
                return _abortar(
                    ABORTO_COLUMNA,
                    f"La hoja «{nombre}» no tiene la columna obligatoria «{etiqueta}».",
                )
            mapas[nombre] = mapa

        registros: list[dict[str, object]] = []
        avisos: list[AvisoLote] = []
        leidas = 0
        for nombre in (HOJA_REACTIVOS, HOJA_BIBLIOTECA):
            hoja = hojas.get(nombre)
            if hoja is None:
                continue
            if nombre == HOJA_REACTIVOS:
                regs, avs, n = _procesar_reactivos(hoja, mapas[nombre])
            else:
                regs, avs, n = _procesar_biblioteca(hoja, mapas[nombre])
            registros.extend(regs)
            avisos.extend(avs)
            leidas += n

        if not registros:
            return _abortar(
                ABORTO_REGISTROS,
                "El archivo no contiene ningún registro válido.",
                leidas=leidas,
                validas=0,
                avisos=len(avisos),
                detalle_avisos=avisos,
            )

        duplicados = detectar_duplicados(registros, existentes)
        return ResumenLote(
            leidas=leidas,
            validas=len(registros),
            avisos=len(avisos),
            duplicados=len(duplicados),
            registros=registros,
            abortada_causa=None,
            abortada_tipo=None,
            detalle_avisos=avisos,
            detalle_duplicados=duplicados,
            nombre_archivo=camino.name,
        )
    except Exception:
        return _abortar(
            ABORTO_ARCHIVO,
            "No se pudo leer el archivo .xlsx; comprueba que es un libro de Excel válido.",
        )
    finally:
        if libro is not None:
            libro.close()


def clasificar_resultado(
    resumen: ResumenLote, confirmada: bool | None = None
) -> str:
    """Clasifica el resultado de la importación en la taxonomía de la spec.

    Un resumen abortado siempre es `"abortada"` (haya o no decisión del usuario).
    Si la validación pasó, `confirmada=True` devuelve `"confirmada"` y
    `confirmada=False` devuelve `"cancelada"`; sin decisión explícita no hay
    resultado y se rechaza.
    """
    if resumen.abortada:
        return RESULTADO_ABORTADA
    if confirmada is None:
        raise ValueError(
            "La importación validada requiere confirmación explícita para "
            "clasificar su resultado."
        )
    return RESULTADO_CONFIRMADA if confirmada else RESULTADO_CANCELADA
