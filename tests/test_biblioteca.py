"""Pruebas de la extracción de Biblioteca y la categoría canónica (RF-5, RF-9)."""

from datetime import datetime
from pathlib import Path

import pytest

from inventario_ibe.ingesta.excel import (
    FILAS_CABECERA_BIBLIOTECA,
    Celda,
    leer_libro,
    mapa_columnas,
    resolver_hojas,
    unir_cabeceras,
)
from inventario_ibe.ingesta.limpieza import (
    CAMPOS_BIBLIOGRAFIA,
    ESTADO_PRESTAMO_DISPONIBLE,
    canonizar_categorias,
    extraer_biblioteca,
)
from inventario_ibe.ingesta.texto import clave_texto, texto_mostrado

RUTA_LIBRO_REAL = (
    Path(__file__).resolve().parent.parent / "data" / "inventario lab biofisica ibe.xlsx"
)

MAPA_BIBLIOTECA = {"titulo": 0, "autor": 1, "categoria": 2, "codigo": 3, "prestamos": 4}
MAPA_SIN_PRESTAMOS = {"titulo": 0, "autor": 1, "categoria": 2, "codigo": 3}

PRIMERA_FILA = FILAS_CABECERA_BIBLIOTECA + 1


def _fila(mapa: dict[str, int], valores: dict[str, object]) -> list[Celda]:
    fila = [Celda(valor=None, formato="General") for _ in range(max(mapa.values()) + 1)]
    for campo, valor in valores.items():
        fila[mapa[campo]] = Celda(valor=valor, formato="General")
    return fila


def test_la_columna_de_prestamos_se_ignora_por_completo() -> None:
    filas = [
        _fila(MAPA_BIBLIOTECA, {"titulo": "Libro A", "categoria": "Biología", "prestamos": "Sí"}),
        _fila(
            MAPA_BIBLIOTECA,
            {"titulo": "Libro B", "categoria": "Biología", "prestamos": datetime(2026, 1, 15)},
        ),
        _fila(MAPA_BIBLIOTECA, {"titulo": "Libro C", "categoria": "Biología", "prestamos": None}),
    ]

    registros, avisos = extraer_biblioteca(filas, MAPA_BIBLIOTECA, PRIMERA_FILA)

    assert len(registros) == 3
    assert avisos == []
    for registro in registros:
        assert registro["estado_prestamo"] == "disponible"
        # `_fila` es la clave interna de trazabilidad que T8 debe eliminar al insertar.
        assert set(registro) == set(CAMPOS_BIBLIOGRAFIA) | {"_fila"}
        assert "prestamos" not in registro


def test_sin_columna_de_prestamos_la_carga_funciona() -> None:
    filas = [_fila(MAPA_SIN_PRESTAMOS, {"titulo": "Libro A", "autor": "H. Darson"})]

    registros, avisos = extraer_biblioteca(filas, MAPA_SIN_PRESTAMOS, PRIMERA_FILA)

    assert len(registros) == 1
    assert registros[0]["estado_prestamo"] == ESTADO_PRESTAMO_DISPONIBLE == "disponible"
    assert avisos == []


def test_tres_variantes_de_categoria_colapsan_en_la_mas_frecuente() -> None:
    filas = [
        _fila(MAPA_BIBLIOTECA, {"titulo": "A", "categoria": "Fisiología y bioquímica"}),
        _fila(MAPA_BIBLIOTECA, {"titulo": "B", "categoria": "Fisiología y Bioquímica"}),
        _fila(MAPA_BIBLIOTECA, {"titulo": "C", "categoria": " Fisiología  y Bioquímica "}),
        _fila(MAPA_BIBLIOTECA, {"titulo": "D", "categoria": "Fisiología y bioquímica"}),
        _fila(MAPA_BIBLIOTECA, {"titulo": "E", "categoria": "Fisiología y bioquímica"}),
    ]

    registros, _ = extraer_biblioteca(filas, MAPA_BIBLIOTECA, PRIMERA_FILA)

    assert {registro["categoria"] for registro in registros} == {"Fisiología y bioquímica"}
    assert len(canonizar_categorias([r["categoria"] for r in registros])) == 1


def test_empate_de_categorias_gana_la_primera_que_aparece() -> None:
    valores = ["Biofísica", "BIOFÍSICA", " biofísica "]

    canonicas = canonizar_categorias(valores)

    assert canonicas == {clave_texto("Biofísica"): "Biofísica"}


def test_categorias_distintas_nunca_comparten_clave() -> None:
    valores = [
        "Fisiología y biofísica",
        "Biología celular",
        "BIOQUÍMICA",
        "Química",
        "Fisicoquímica",
        None,
        "   ",
    ]

    canonicas = canonizar_categorias(valores)

    formas = list(canonicas.values())
    assert len(formas) == len({clave_texto(forma) for forma in formas})
    assert len(formas) == 5


@pytest.mark.parametrize(
    "valores",
    [
        ["Biología celular", "BIOLOGIA CELULAR", "biología   celular"],
        ["Biología celular", " BIOLOGIA   celular ", "BIOLOGÍA CELULAR"],
    ],
)
def test_variantes_de_biologia_celular_se_normalizan_a_la_forma_canonica(
    valores: list[str],
) -> None:
    filas = [
        _fila(MAPA_BIBLIOTECA, {"titulo": str(indice), "categoria": valor})
        for indice, valor in enumerate(valores)
    ]

    registros, _ = extraer_biblioteca(filas, MAPA_BIBLIOTECA, PRIMERA_FILA)

    assert {registro["categoria"] for registro in registros} == {"Biología celular"}


@pytest.mark.parametrize(
    ("origen", "esperado"),
    [
        ("Revista Cienfi", "Revista científica"),
        ("REVISTA CIENFI", "Revista científica"),
        ("Fisicoquimica", "Fisicoquímica"),
        ("FISICOQUIMICA", "Fisicoquímica"),
        ("  NUEVA   categoría  ", "Nueva categoría"),
        ("Revista Cienfica", "Revista cienfica"),
    ],
)
def test_categorias_explicitas_y_categorias_abiertas_normalizadas(
    origen: str, esperado: str
) -> None:
    filas = [_fila(MAPA_BIBLIOTECA, {"titulo": "Libro", "categoria": origen})]

    registros, _ = extraer_biblioteca(filas, MAPA_BIBLIOTECA, PRIMERA_FILA)

    assert registros[0]["categoria"] == esperado


def test_categoria_vacia_queda_como_none() -> None:
    filas = [_fila(MAPA_BIBLIOTECA, {"titulo": "A", "categoria": "   "})]

    registros, _ = extraer_biblioteca(filas, MAPA_BIBLIOTECA, PRIMERA_FILA)

    assert registros[0]["categoria"] is None


def test_fila_sin_titulo_con_datos_avisa_y_no_genera_registro() -> None:
    filas = [
        _fila(MAPA_BIBLIOTECA, {"autor": "H. Darson", "codigo": "FB-01"}),
        _fila(MAPA_BIBLIOTECA, {"titulo": "Libro A"}),
    ]

    registros, avisos = extraer_biblioteca(filas, MAPA_BIBLIOTECA, PRIMERA_FILA)

    assert [registro["titulo"] for registro in registros] == ["Libro A"]
    assert len(avisos) == 1
    assert avisos[0].codigo == "TITULO_AUSENTE_CON_DATOS"
    assert avisos[0].hoja == "Biblioteca"
    assert avisos[0].fila == PRIMERA_FILA
    assert avisos[0].detalle


def test_fila_vacia_se_ignora_sin_aviso() -> None:
    filas = [_fila(MAPA_BIBLIOTECA, {}), _fila(MAPA_BIBLIOTECA, {"titulo": "Libro A"})]

    registros, avisos = extraer_biblioteca(filas, MAPA_BIBLIOTECA, PRIMERA_FILA)

    assert len(registros) == 1
    assert avisos == []


def test_titulo_solo_es_un_registro_valido() -> None:
    filas = [_fila(MAPA_BIBLIOTECA, {"titulo": "Libro A"})]

    registros, avisos = extraer_biblioteca(filas, MAPA_BIBLIOTECA, PRIMERA_FILA)

    assert registros == [
        {
            "titulo": "Libro A",
            "autor": None,
            "categoria": None,
            "codigo": None,
            "estado_prestamo": "disponible",
            "_fila": PRIMERA_FILA,
        }
    ]
    assert avisos == []


def test_libro_real_extrae_biblioteca_y_colapsa_categorias() -> None:
    """Solo lectura: comprueba los 79 registros y el colapso real de categorías."""
    libro = leer_libro(RUTA_LIBRO_REAL)
    hojas = resolver_hojas(libro.hojas)
    nombre_hoja = hojas["Biblioteca"]
    assert nombre_hoja is not None
    filas = libro.hojas[nombre_hoja]
    columnas = mapa_columnas(unir_cabeceras(filas[0], []))

    registros, _ = extraer_biblioteca(filas[FILAS_CABECERA_BIBLIOTECA:], columnas, PRIMERA_FILA)

    assert len(registros) == 79
    assert all(registro["estado_prestamo"] == "disponible" for registro in registros)
    assert all("prestamos" not in registro for registro in registros)

    indice_categoria = columnas["categoria"]
    crudas = {
        texto_mostrado(fila[indice_categoria].valor, fila[indice_categoria].formato)
        for fila in filas[FILAS_CABECERA_BIBLIOTECA:]
    }
    crudas.discard(None)
    canonicas = {registro["categoria"] for registro in registros if registro["categoria"]}
    assert len(canonicas) < len(crudas)
    assert len(canonicas) == len({clave_texto(categoria) for categoria in canonicas})


@pytest.mark.parametrize("valores", [["A", "a"], [None, None], []])
def test_canonizar_categorias_es_determinista(valores: list[str | None]) -> None:
    assert canonizar_categorias(valores) == canonizar_categorias(valores)
