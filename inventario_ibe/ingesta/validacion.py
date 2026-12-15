"""Validación de la estructura del libro y comparación con los conteos de referencia.

Módulo puro: recibe la resolución de hojas y los mapas de columnas que produjo
`ingesta.excel`, más los conteos de registros válidos. No lee ficheros, no toca la
base de datos y no importa `models`, `db` ni `reflex`.

Ninguna comprobación de conteos aborta la carga (RF-14): las diferencias frente a
la referencia se informan como avisos. Solo la estructura inválida o un libro sin
registros impiden cargar (RF-15).
"""

from __future__ import annotations

from typing import Mapping

from inventario_ibe.ingesta.excel import ZONA_BIBLIOTECA, ZONAS_SUSTANCIAS
from inventario_ibe.ingesta.limpieza import Aviso

#: Conteos del libro original conocido. Son orientativos: avisan de diferencias,
#: no son un contrato ni un límite de la carga (RF-13).
REFERENCIA_POR_HOJA = {
    "Estantes": 198,
    "Nevera": 263,
    "Mesón 3 central": 32,
    ZONA_BIBLIOTECA: 79,
}

#: Total de reactivos (las tres hojas de sustancias) del libro original.
REFERENCIA_TOTAL_REACTIVOS = 493

#: Total de material bibliográfico del libro original.
REFERENCIA_TOTAL_BIBLIOGRAFIA = 79

#: Código de aviso por conteos distintos de la referencia.
CODIGO_CONTEO_DISTINTO_REFERENCIA = "CONTEO_DISTINTO_REFERENCIA"


def validar_estructura(
    hojas: Mapping[str, str | None],
    columnas_por_zona: Mapping[str, Mapping[str, int]],
    conteos: Mapping[str, int] | None = None,
) -> str | None:
    """Devuelve la causa del aborto en español, o `None` si el libro es válido.

    Aborta cuando falta alguna de las cuatro hojas reconocidas (RF-15), cuando una
    hoja de sustancias no tiene la columna `Nombre` o Biblioteca no tiene `Libro`
    (RF-20) y, si se pasan `conteos`, cuando el libro no produce ningún registro
    válido. Las columnas opcionales ausentes no son un error.

    Toda hoja reconocida debe aportar la cabecera mínima, incluso si no contiene
    filas de datos. Una cabecera válida sin registros sí puede convivir con otras
    hojas que aporten registros (se informa como hoja vacía).
    """
    for zona in (*ZONAS_SUSTANCIAS, ZONA_BIBLIOTECA):
        if hojas.get(zona) is None:
            return f"Falta la hoja «{zona}» en el libro."

    for zona in ZONAS_SUSTANCIAS:
        columnas = columnas_por_zona.get(zona, {})
        if "nombre" not in columnas:
            return f"La hoja «{zona}» no tiene la columna «Nombre»."

    columnas_biblioteca = columnas_por_zona.get(ZONA_BIBLIOTECA, {})
    if "titulo" not in columnas_biblioteca:
        return f"La hoja «{ZONA_BIBLIOTECA}» no tiene la columna «Libro»."

    if conteos is not None and sum(conteos.values()) == 0:
        return "El libro no contiene ningún registro válido."

    return None


def comparar_con_referencia(conteos: Mapping[str, int]) -> list[Aviso]:
    """Avisos por cada hoja (y total) que se aparta de los conteos de referencia.

    No aborta nunca: un libro con otros totales se carga igualmente y solo se avisa
    (RF-14). El aviso por hoja compara los registros válidos, no las filas físicas;
    además se emite un aviso de total de reactivos y otro de total de bibliografía
    (este último coincide con el aviso de la hoja Biblioteca, porque es su único
    origen; se mantiene explícito para no ocultar el total que muestra el informe).
    """
    avisos: list[Aviso] = []

    for zona, referencia in REFERENCIA_POR_HOJA.items():
        encontrados = conteos.get(zona, 0)
        if encontrados != referencia:
            avisos.append(
                Aviso(
                    codigo=CODIGO_CONTEO_DISTINTO_REFERENCIA,
                    hoja=zona,
                    fila=None,
                    detalle=f"{zona}: {encontrados} registros; la referencia es {referencia}.",
                )
            )

    total_reactivos = sum(conteos.get(zona, 0) for zona in ZONAS_SUSTANCIAS)
    if total_reactivos != REFERENCIA_TOTAL_REACTIVOS:
        avisos.append(
            Aviso(
                codigo=CODIGO_CONTEO_DISTINTO_REFERENCIA,
                hoja=None,
                fila=None,
                detalle=(
                    f"Reactivos (total): {total_reactivos} registros; "
                    f"la referencia es {REFERENCIA_TOTAL_REACTIVOS}."
                ),
            )
        )

    bibliografia = conteos.get(ZONA_BIBLIOTECA, 0)
    if bibliografia != REFERENCIA_TOTAL_BIBLIOGRAFIA:
        avisos.append(
            Aviso(
                codigo=CODIGO_CONTEO_DISTINTO_REFERENCIA,
                hoja=None,
                fila=None,
                detalle=(
                    f"Bibliografía (total): {bibliografia} registros; "
                    f"la referencia es {REFERENCIA_TOTAL_BIBLIOGRAFIA}."
                ),
            )
        )

    return avisos
