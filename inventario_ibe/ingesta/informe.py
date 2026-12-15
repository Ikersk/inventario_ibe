"""Renderizado del informe de carga en texto plano y español (RF-13, RF-14, RF-18)."""

from __future__ import annotations

from inventario_ibe.ingesta.limpieza import ResultadoCarga
from inventario_ibe.ingesta.validacion import (
    REFERENCIA_POR_HOJA,
    REFERENCIA_TOTAL_REACTIVOS,
    REFERENCIA_TOTAL_BIBLIOGRAFIA,
)
from inventario_ibe.ingesta.excel import ZONAS_SUSTANCIAS


def construir_informe(
    resultado: ResultadoCarga,
    hash_antes: str | None,
    hash_despues: str | None,
) -> str:
    """Construye un informe humano con resultado, conteos, avisos y huella del libro."""
    lineas = [
        "=== Carga de inventario — Laboratorio de Biofísica (IBE - UCV) ===",
        "",
        f"Resultado: {'CARGA CORRECTA' if resultado.valido else 'CARGA ABORTADA'}",
        "",
        "Registros cargados              encontrados   referencia",
    ]

    conteos = resultado.conteos
    for zona in ZONAS_SUSTANCIAS:
        encontrados = str(conteos[zona]) if zona in conteos else "no disponible"
        lineas.append(
            f"  {zona:<30} {encontrados:>11} {REFERENCIA_POR_HOJA[zona]:>12}"
        )
    if all(zona in conteos for zona in ZONAS_SUSTANCIAS):
        total_reactivos = str(sum(conteos[zona] for zona in ZONAS_SUSTANCIAS))
    else:
        total_reactivos = "no disponible"
    lineas.append(
        f"  {'Reactivos (total)':<30} {total_reactivos:>11} {REFERENCIA_TOTAL_REACTIVOS:>12}"
    )
    bibliografia = str(conteos["Biblioteca"]) if "Biblioteca" in conteos else "no disponible"
    lineas.append(
        f"  {'Biblioteca':<30} {bibliografia:>11} {REFERENCIA_TOTAL_BIBLIOGRAFIA:>12}"
    )

    if resultado.hojas_ignoradas:
        lineas.extend(("", f"Hojas ignoradas: {', '.join(resultado.hojas_ignoradas)}"))
    else:
        lineas.extend(("", "Hojas ignoradas: ninguna"))

    lineas.extend(("", f"Avisos ({len(resultado.avisos)}):"))
    if resultado.avisos:
        for aviso in resultado.avisos:
            if aviso.hoja is not None and aviso.fila is not None:
                referencia = f"{aviso.hoja} fila {aviso.fila}"
            elif aviso.hoja is not None:
                referencia = aviso.hoja
            elif aviso.fila is not None:
                referencia = f"fila {aviso.fila}"
            else:
                referencia = "general"
            lineas.append(f"  - AVISO [{referencia}] {aviso.detalle}")
    else:
        lineas.append("  Ninguno.")

    if resultado.causa_aborto:
        estado_inventario = (
            "La sustitución atómica se completó, pero no se pudieron verificar los conteos guardados."
            if resultado.inventario_modificado
            else "El inventario anterior no se ha modificado."
        )
        lineas.extend(
            (
                "",
                f"Causa: {resultado.causa_aborto}",
                estado_inventario,
            )
        )

    estado_integridad = _estado_integridad(hash_antes, hash_despues)
    lineas.extend(("", f"Integridad del original: {estado_integridad}"))
    return "\n".join(lineas)


def _estado_integridad(hash_antes: str | None, hash_despues: str | None) -> str:
    """Describe comparación de hashes sin ocultar una huella que no se pudo leer."""
    if hash_antes is None or hash_despues is None:
        return (
            f"no se pudo verificar (sha256 antes: {hash_antes or 'no disponible'}; "
            f"después: {hash_despues or 'no disponible'})"
        )
    if hash_antes == hash_despues:
        return f"sin cambios (sha256 {hash_antes})"
    return f"cambió durante la carga (sha256 antes {hash_antes}; después {hash_despues})"
