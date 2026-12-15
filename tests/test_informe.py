"""Pruebas del render del informe de carga en español (RF-13, RF-14, RF-18, RF-19)."""

from inventario_ibe.ingesta.informe import construir_informe
from inventario_ibe.ingesta.limpieza import Aviso, ResultadoCarga


def test_informe_muestra_conteos_referencia_avisos_causa_y_hashes() -> None:
    resultado = ResultadoCarga(
        valido=False,
        causa_aborto="Falta la hoja «Biblioteca» en el libro.",
        conteos={"Estantes": 1, "Nevera": 0, "Mesón 3 central": 0, "Biblioteca": 0},
        avisos=[
            Aviso("SIN_UBICACION", "Estantes", 3, "Se conserva sin ubicación."),
            Aviso("HOJA_VACIA", "Biblioteca", None, "La hoja está vacía."),
        ],
        hojas_ignoradas=["Notas"],
    )

    informe = construir_informe(resultado, "a" * 64, "a" * 64)

    assert "CARGA ABORTADA" in informe
    assert "Falta la hoja «Biblioteca»" in informe
    assert "Estantes" in informe and "1" in informe and "198" in informe
    assert "Nevera" in informe and "263" in informe
    assert "Biblioteca" in informe and "79" in informe
    assert "Notas" in informe
    assert "Estantes fila 3" in informe
    assert "Biblioteca" in informe and "está vacía" in informe
    assert "El inventario anterior no se ha modificado" in informe
    assert "sin cambios" in informe
    assert "a" * 64 in informe
    assert "Carga" in informe and "registros" in informe.lower()


def test_conteos_desconocidos_no_se_presentan_como_ceros() -> None:
    resultado = ResultadoCarga(valido=False, causa_aborto="Falta una hoja.")

    informe = construir_informe(resultado, None, None)

    linea_estantes = next(linea for linea in informe.splitlines() if linea.strip().startswith("Estantes"))
    assert "no disponible" in linea_estantes
    assert "sin cambios" not in informe
    assert "no se pudo verificar" in informe


def test_informe_distingue_aborto_de_sustitucion_atomica_no_verificada() -> None:
    resultado = ResultadoCarga(
        valido=False,
        causa_aborto="No se pudieron leer los conteos posteriores a la sustitución.",
        inventario_modificado=True,
    )

    informe = construir_informe(resultado, None, None)

    assert "CARGA ABORTADA" in informe
    assert "No se pudieron leer los conteos" in informe
    assert "La sustitución atómica se completó" in informe
    assert "El inventario anterior no se ha modificado" not in informe


def test_informe_de_exito_avisa_de_conteos_distintos_y_cambio_de_integridad() -> None:
    resultado = ResultadoCarga(
        valido=True,
        conteos={"Estantes": 1, "Nevera": 2, "Mesón 3 central": 0, "Biblioteca": 1},
        avisos=[
            Aviso(
                "CONTEO_DISTINTO_REFERENCIA",
                "Estantes",
                None,
                "Estantes: 1 registros; la referencia es 198.",
            )
        ],
    )

    informe = construir_informe(resultado, "hash-antes", "hash-despues")

    assert "CARGA CORRECTA" in informe
    assert "Estantes: 1 registros; la referencia es 198." in informe
    assert "hash-antes" in informe and "hash-despues" in informe
    assert "cambió" in informe.lower() or "diferente" in informe.lower()
