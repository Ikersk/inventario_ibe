#!/usr/bin/env python3
"""Carga el inventario desde un libro Excel usando únicamente la consola."""

from __future__ import annotations

import argparse
import sys
from dataclasses import replace
from pathlib import Path
from typing import Sequence

# La ejecución directa fija sys.path en scripts/; se añade la raíz para resolver
# el paquete del proyecto sin depender de que esté instalado en el entorno.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from inventario_ibe.db import RUTA_BD_POR_DEFECTO, engine, fabrica_sesiones, init_db
from inventario_ibe.ingesta.excel import LibroInvalido, leer_libro
from inventario_ibe.ingesta.informe import construir_informe
from inventario_ibe.ingesta.limpieza import ResultadoCarga, procesar_libro
from inventario_ibe.ingesta.validacion import CODIGO_CONTEO_DISTINTO_REFERENCIA
from inventario_ibe.persistencia import (
    contar_inventario,
    hash_archivo,
    reemplazar_inventario,
)

RUTA_LIBRO_POR_DEFECTO = (
    Path(__file__).resolve().parents[1] / "data" / "inventario lab biofisica ibe.xlsx"
)


class _ParserEspanol(argparse.ArgumentParser):
    """Parser que informa los errores de opciones en español y devuelve código 2."""

    def error(self, mensaje: str) -> None:
        if mensaje.startswith("unrecognized arguments: "):
            detalle = f"argumento no reconocido: {mensaje.partition(':')[2].strip()}"
        elif "expected one argument" in mensaje:
            argumento = mensaje.split(":", maxsplit=1)[0]
            detalle = f"el argumento {argumento} requiere un valor"
        else:
            detalle = "las opciones indicadas no son válidas"
        self._print_message(f"Error de argumentos: {detalle}.\n", sys.stderr)
        raise SystemExit(2)


def crear_parser() -> argparse.ArgumentParser:
    """Crea el parser de opciones del comando de carga."""
    parser = _ParserEspanol(description="Carga el inventario desde un libro Excel.")
    parser.add_argument(
        "--ruta",
        type=Path,
        default=RUTA_LIBRO_POR_DEFECTO,
        help="ruta del libro .xlsx (por defecto, el libro del laboratorio)",
    )
    parser.add_argument(
        "--bd",
        type=Path,
        default=RUTA_BD_POR_DEFECTO,
        help="ruta de la base de datos SQLite (por defecto, data/inventario.db)",
    )
    return parser


def main(argumentos: Sequence[str] | None = None) -> int:
    """Orquesta lectura, validación, informe y sustitución atómica del inventario.

    Devuelve 0 si carga, 1 si el libro es inválido, 2 si las opciones son
    incorrectas o 3 si la huella del libro cambia antes de persistir.
    """
    opciones = crear_parser().parse_args(argumentos)
    hash_antes = _hash_seguro(opciones.ruta)

    try:
        libro = leer_libro(opciones.ruta)
        resultado = procesar_libro(libro)
    except LibroInvalido as error:
        resultado = ResultadoCarga(valido=False, causa_aborto=str(error))

    hash_despues = _hash_seguro(opciones.ruta)
    if hash_antes != hash_despues:
        resultado = _resultado_por_cambio(resultado)
        print(construir_informe(resultado, hash_antes, hash_despues))
        return 3

    if not resultado.valido:
        print(construir_informe(resultado, hash_antes, hash_despues))
        return 1

    # Inicializar y consultar la BD solo tras confirmar que el libro es válido y no
    # cambió. Los fallos técnicos se convierten en un informe legible, sin traza.
    try:
        init_db(opciones.bd)
        motor = engine(opciones.bd)
        with fabrica_sesiones(motor)() as sesion:
            habia_inventario_previo = any(contar_inventario(sesion).values())
    except Exception:
        return _abortar_por_error_bd(
            resultado,
            "No se pudo inicializar o consultar la base de datos SQLite.",
            hash_antes,
            hash_despues,
        )

    try:
        reemplazar_inventario(resultado.reactivos, resultado.bibliografia, motor=motor)
    except Exception:
        return _abortar_por_error_bd(
            resultado,
            "No se pudo sustituir el inventario en SQLite; la operación atómica se revirtió.",
            hash_antes,
            hash_despues,
        )

    try:
        with fabrica_sesiones(motor)() as sesion:
            conteos_guardados = contar_inventario(sesion)
    except Exception:
        return _abortar_por_error_bd(
            resultado,
            "La sustitución atómica se completó, pero no se pudieron consultar los conteos guardados.",
            hash_antes,
            hash_despues,
            inventario_modificado=True,
        )

    if habia_inventario_previo and any(
        aviso.codigo == CODIGO_CONTEO_DISTINTO_REFERENCIA for aviso in resultado.avisos
    ):
        resultado = replace(
            resultado,
            avisos=[
                replace(
                    aviso,
                    detalle=f"{aviso.detalle} El inventario anterior fue sustituido.",
                )
                if aviso.codigo == CODIGO_CONTEO_DISTINTO_REFERENCIA
                else aviso
                for aviso in resultado.avisos
            ],
        )
    resultado = replace(resultado, conteos=conteos_guardados)

    print(construir_informe(resultado, hash_antes, hash_despues))
    return 0


def _abortar_por_error_bd(
    resultado: ResultadoCarga,
    causa: str,
    hash_antes: str | None,
    hash_despues: str | None,
    *,
    inventario_modificado: bool = False,
) -> int:
    """Emite un informe español de fallo de BD sin exponer errores técnicos crudos."""
    resultado = replace(
        resultado,
        valido=False,
        causa_aborto=causa,
        conteos={},
        inventario_modificado=inventario_modificado,
    )
    print(construir_informe(resultado, hash_antes, hash_despues))
    return 1


def _hash_seguro(ruta: Path) -> str | None:
    """Devuelve el hash del libro o `None` si no se puede leer."""
    try:
        return hash_archivo(ruta)
    except OSError:
        return None


def _resultado_por_cambio(resultado: ResultadoCarga) -> ResultadoCarga:
    """Convierte un resultado en aborto seguro si la fuente cambió durante la carga."""
    causa = "El archivo de origen cambió durante la carga; no se ha reemplazado el inventario."
    if resultado.causa_aborto:
        causa += f" Causa de validación detectada: {resultado.causa_aborto}"
    return replace(resultado, valido=False, causa_aborto=causa)


if __name__ == "__main__":
    sys.exit(main())
