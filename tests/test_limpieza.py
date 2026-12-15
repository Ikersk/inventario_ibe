"""Pruebas de la extracción de reactivos (RF-3, RF-4, RF-6, RF-17).

Las pruebas de detalle construyen `LibroCrudo`/`Celda` a mano; al final hay una
lectura de solo lectura del libro real del laboratorio para comprobar los conteos
y las ubicaciones.
"""

from dataclasses import FrozenInstanceError
from pathlib import Path

import pytest

from inventario_ibe.ingesta.excel import (
    FILAS_CABECERA_SUSTANCIAS,
    ZONAS_SUSTANCIAS,
    Celda,
    leer_libro,
    mapa_columnas,
    resolver_hojas,
    unir_cabeceras,
)
from inventario_ibe.ingesta.limpieza import (
    Aviso,
    ResultadoCarga,
    extraer_biblioteca,
    extraer_nfpa,
    extraer_sustancias,
    parsear_cantidad,
    parsear_concentracion,
    parsear_envases,
)

RUTA_LIBRO_REAL = (
    Path(__file__).resolve().parent.parent / "data" / "inventario lab biofisica ibe.xlsx"
)

MAPA_ESTANTES = {
    "categoria": 0,
    "ubicacion": 1,
    "nombre": 2,
    "marca": 3,
    "formula": 4,
    "etiqueta": 5,
    "estado_fisico": 6,
    "concentracion": 7,
    "volumen": 8,
    "masa": 9,
    "nro_envases": 10,
    "nfpa_salud": 11,
    "nfpa_inflamabilidad": 12,
    "nfpa_reactividad": 13,
    "nfpa_especifico": 14,
    "observaciones": 15,
}

MAPA_NEVERA = {
    "categoria": 0,
    "ubicacion": 1,
    "recipiente": 2,
    "nombre": 3,
    "formula": 4,
    "etiqueta": 5,
    "estado_fisico": 6,
    "concentracion": 7,
    "volumen": 8,
    "masa": 9,
    "nro_envases": 10,
    "nfpa_salud": 11,
    "nfpa_inflamabilidad": 12,
    "nfpa_reactividad": 13,
    "nfpa_especifico": 14,
    "observaciones": 15,
}

MAPA_MESON = {
    "categoria": 0,
    "nombre": 1,
    "marca": 2,
    "formula": 3,
    "etiqueta": 4,
    "estado_fisico": 5,
    "concentracion": 6,
    "volumen": 7,
    "masa": 8,
    "nro_envases": 9,
    "nfpa_salud": 10,
    "nfpa_inflamabilidad": 11,
    "nfpa_reactividad": 12,
    "nfpa_especifico": 13,
    "observaciones": 14,
}

CAMPOS_REACTIVO = {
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
}

PRIMERA_FILA = FILAS_CABECERA_SUSTANCIAS + 1


def _fila(mapa: dict[str, int], valores: dict[str, object]) -> list[Celda]:
    """Construye una fila de celdas a partir de un mapa y un diccionario de valores."""
    fila = [Celda(valor=None, formato="General") for _ in range(max(mapa.values()) + 1)]
    for campo, valor in valores.items():
        fila[mapa[campo]] = Celda(valor=valor, formato="General")
    return fila


def _solo_ubicaciones(mapa: dict[str, int], ubicaciones: list[str]) -> list[list[Celda]]:
    return [_fila(mapa, {"ubicacion": ubicacion}) for ubicacion in ubicaciones]


def test_doce_filas_solo_ubicacion_fijan_la_ubicacion() -> None:
    filas = _solo_ubicaciones(MAPA_ESTANTES, ["Estante 1"] * 12)
    filas.append(_fila(MAPA_ESTANTES, {"nombre": "Ácido acético"}))
    filas.append(_fila(MAPA_ESTANTES, {"nombre": "Ácido clorhídrico", "marca": "Merck"}))

    registros, avisos = extraer_sustancias(filas, "Estantes", MAPA_ESTANTES, PRIMERA_FILA)

    assert [registro["nombre"] for registro in registros] == [
        "Ácido acético",
        "Ácido clorhídrico",
    ]
    assert all(registro["ubicacion"] == "Estante 1" for registro in registros)
    assert avisos == []


def test_cambio_de_ubicacion_a_mitad_de_la_hoja() -> None:
    filas = [
        _fila(MAPA_ESTANTES, {"ubicacion": "Estante 1"}),
        _fila(MAPA_ESTANTES, {"nombre": "Primero"}),
        _fila(MAPA_ESTANTES, {"ubicacion": "Estante 2"}),
        _fila(MAPA_ESTANTES, {"nombre": "Segundo"}),
    ]

    registros, avisos = extraer_sustancias(filas, "Estantes", MAPA_ESTANTES, PRIMERA_FILA)

    assert [registro["ubicacion"] for registro in registros] == ["Estante 1", "Estante 2"]
    assert avisos == []


def test_fila_sin_nombre_ni_ubicacion_no_altera_la_ubicacion_vigente() -> None:
    filas = [
        _fila(MAPA_ESTANTES, {"ubicacion": "Estante 1"}),
        _fila(MAPA_ESTANTES, {"marca": "Merck"}),
        _fila(MAPA_ESTANTES, {"nombre": "Ácido acético"}),
    ]

    registros, avisos = extraer_sustancias(filas, "Estantes", MAPA_ESTANTES, PRIMERA_FILA)

    assert len(registros) == 1
    assert registros[0]["ubicacion"] == "Estante 1"
    assert [aviso.codigo for aviso in avisos] == ["FILA_SIN_NOMBRE_CON_DATOS"]
    assert avisos[0].fila == PRIMERA_FILA + 1
    assert avisos[0].hoja == "Estantes"


def test_primera_fila_sin_ubicacion_deja_el_registro_sin_ubicacion_y_avisa() -> None:
    filas = [_fila(MAPA_ESTANTES, {"nombre": "Ácido acético"})]

    registros, avisos = extraer_sustancias(filas, "Estantes", MAPA_ESTANTES, PRIMERA_FILA)

    assert registros[0]["ubicacion"] is None
    assert [aviso.codigo for aviso in avisos] == ["SIN_UBICACION"]
    assert avisos[0].fila == PRIMERA_FILA
    assert avisos[0].detalle


def test_meson_3_usa_la_clasificacion_como_categoria_y_no_hereda_ubicacion() -> None:
    filas = [
        _fila(MAPA_MESON, {"categoria": "Ácidos", "nombre": "Ácido clorhídrico", "marca": "Merck"}),
        _fila(MAPA_MESON, {"nombre": "Ácido sulfúrico"}),
    ]

    registros, avisos = extraer_sustancias(filas, "Mesón 3 central", MAPA_MESON, PRIMERA_FILA)

    assert len(registros) == 2
    for registro in registros:
        assert registro["zona"] == "Mesón 3 central"
        assert registro["ubicacion"] == "Mesón 3 central"
    assert registros[0]["categoria"] == "Ácidos"
    assert registros[1]["categoria"] is None
    assert registros[0]["marca"] == "Merck"
    assert avisos == []


def test_fila_sin_nombre_con_otros_datos_avisa_y_no_genera_registro() -> None:
    filas = [
        _fila(MAPA_NEVERA, {"ubicacion": "Lata en la nevera tramo 2", "recipiente": "Lata"}),
        _fila(MAPA_NEVERA, {"ubicacion": "Estante 3", "nombre": "Reactivo"}),
    ]

    registros, avisos = extraer_sustancias(filas, "Nevera", MAPA_NEVERA, PRIMERA_FILA)

    assert [registro["nombre"] for registro in registros] == ["Reactivo"]
    assert len(avisos) == 1
    assert avisos[0].codigo == "FILA_SIN_NOMBRE_CON_DATOS"
    assert avisos[0].fila == PRIMERA_FILA
    assert avisos[0].hoja == "Nevera"


def test_fila_totalmente_vacia_se_ignora_sin_aviso() -> None:
    filas = [
        _fila(MAPA_ESTANTES, {}),
        _fila(MAPA_ESTANTES, {"ubicacion": "  ", "nombre": "   "}),
        _fila(MAPA_ESTANTES, {"ubicacion": "Estante 4", "nombre": "Ácido acético"}),
    ]

    registros, avisos = extraer_sustancias(filas, "Estantes", MAPA_ESTANTES, PRIMERA_FILA)

    assert len(registros) == 1
    assert registros[0]["ubicacion"] == "Estante 4"
    assert avisos == []


def test_fila_con_solo_nombre_es_un_registro_valido() -> None:
    filas = [_fila(MAPA_ESTANTES, {"nombre": "Reactivo"})]

    registros, avisos = extraer_sustancias(filas, "Estantes", MAPA_ESTANTES, PRIMERA_FILA)

    assert len(registros) == 1
    registro = registros[0]
    assert registro["nombre"] == "Reactivo"
    assert registro["marca"] is None
    assert registro["observaciones"] is None
    assert registro["cantidad"] is None
    assert registro["unidad"] is None
    assert avisos[0].codigo == "SIN_UBICACION"


def test_rf8_limpia_textos_y_solo_capitaliza_nombre_y_ubicacion() -> None:
    fila = _fila(
        MAPA_ESTANTES,
        {
            "ubicacion": "\xa0  eSTaNte   1,  ",
            "nombre": "  áCIDO   ACÉTICO,  ",
            "categoria": "  cATegoría   nueva, ",
            "marca": "  mERCK   LABS, ",
            "formula": "  H2O   +   NaCl, ",
            "etiqueta": "  etiqueta   mixta, ",
            "observaciones": "  nota   previa, ",
        },
    )

    registro = extraer_sustancias([fila], "Estantes", MAPA_ESTANTES, PRIMERA_FILA)[0][0]

    assert registro["ubicacion"] == "ESTaNte 1"
    assert registro["nombre"] == "ÁCIDO ACÉTICO"
    assert registro["categoria"] == "cATegoría nueva"
    assert registro["marca"] == "mERCK LABS"
    assert registro["formula"] == "H2O + NaCl"
    assert registro["etiqueta"] == "etiqueta mixta"
    assert registro["observaciones"] == "nota previa"


def test_fila_solo_con_valor_en_columna_desconocida_no_avisa() -> None:
    fila = _fila(MAPA_ESTANTES, {})
    fila.append(Celda("dato ajeno", "General"))

    _, avisos = extraer_sustancias([fila], "Estantes", MAPA_ESTANTES, PRIMERA_FILA)

    assert avisos == []


def test_fila_biblioteca_solo_con_valor_desconocido_o_prestamo_no_avisa() -> None:
    columnas = {"titulo": 0, "autor": 1, "categoria": 2, "codigo": 3, "prestamos": 4}
    fila_desconocida = [Celda(None, "General") for _ in range(6)]
    fila_desconocida[5] = Celda("dato ajeno", "General")
    fila_prestamo = [Celda(None, "General") for _ in range(5)]
    fila_prestamo[4] = Celda("Prestado", "General")

    _, avisos = extraer_biblioteca([fila_desconocida, fila_prestamo], columnas, 2)

    assert avisos == []


@pytest.mark.parametrize(
    ("marca", "etiqueta", "marca_esperada", "etiqueta_esperada"),
    [
        (None, "Marca: SIGMA", "Sigma", None),
        (None, "mArCa: SIGMA, 2018", "Sigma", "2018"),
        ("Bayer", "Marca: SIGMA, 2018", "Bayer", "Sigma, 2018"),
        ("J.T.Baker", "2017", "J.T. Baker", "2017"),
        ("Riedel de Haën", "Marca: Riedel-de-Haën, 2019", "Riedel-de-Haën", "Riedel-de-Haën, 2019"),
        ("SIGMA", "Marca: , 2018", "SIGMA", "Marca: , 2018"),
    ],
)
def test_normaliza_marca_y_extrae_marca_de_etiqueta(
    marca: str | None,
    etiqueta: str,
    marca_esperada: str,
    etiqueta_esperada: str | None,
) -> None:
    registro = extraer_sustancias(
        [
            _fila(
                MAPA_ESTANTES,
                {"ubicacion": "Estante 1", "nombre": "Reactivo", "marca": marca, "etiqueta": etiqueta},
            )
        ],
        "Estantes",
        MAPA_ESTANTES,
        PRIMERA_FILA,
    )[0][0]

    assert registro["marca"] == marca_esperada
    assert registro["etiqueta"] == etiqueta_esperada


@pytest.mark.parametrize(
    ("origen", "recipiente_esperado", "detalle"),
    [
        ("Viales", "Vial", None),
        ("Tubo de ensayo", "Tubo", None),
        ("Toper de plástico", "Recipiente plástico", None),
        ("Recipiente de plástico blanco/cuadrado", "Recipiente plástico", "blanco/cuadrado"),
        ("Botella grande", "Botella", "grande"),
        ("Botella de plástico", "Botella", "de plástico"),
        ("Frasco de compota de vidrio", "Frasco", "de compota de vidrio"),
        ("  NUEVO   recipiente,  ", "NUEVO recipiente", None),
    ],
)
def test_normaliza_recipiente_y_conserva_solo_los_detalles_aprobados(
    origen: str, recipiente_esperado: str, detalle: str | None
) -> None:
    registro = extraer_sustancias(
        [
            _fila(
                MAPA_NEVERA,
                {"ubicacion": "Nevera 1", "nombre": "Reactivo", "recipiente": origen},
            )
        ],
        "Nevera",
        MAPA_NEVERA,
        PRIMERA_FILA,
    )[0][0]

    assert registro["recipiente"] == recipiente_esperado
    assert registro["observaciones"] == detalle


def test_detalles_recipiente_se_añaden_al_final_de_observaciones() -> None:
    registro = extraer_sustancias(
        [
            _fila(
                MAPA_NEVERA,
                {
                    "ubicacion": "Nevera 1",
                    "nombre": "Reactivo",
                    "recipiente": "Botella grande",
                    "observaciones": "nota  previa",
                    "estado_fisico": "semisólido",
                    "volumen": "equivalencia",
                },
            )
        ],
        "Nevera",
        MAPA_NEVERA,
        PRIMERA_FILA,
    )[0][0]

    assert registro["observaciones"] == "nota previa; Volumen: equivalencia; semisólido; grande"


def test_recipiente_solo_aparece_en_nevera() -> None:
    filas_nevera = [_fila(MAPA_NEVERA, {"ubicacion": "Tramo 1", "nombre": "X", "recipiente": "Lata"})]
    filas_estantes = [_fila(MAPA_ESTANTES, {"ubicacion": "Estante 1", "nombre": "X"})]
    filas_meson = [_fila(MAPA_MESON, {"nombre": "X"})]

    nevera, _ = extraer_sustancias(filas_nevera, "Nevera", MAPA_NEVERA, PRIMERA_FILA)
    estantes, _ = extraer_sustancias(filas_estantes, "Estantes", MAPA_ESTANTES, PRIMERA_FILA)
    meson, _ = extraer_sustancias(filas_meson, "Mesón 3 central", MAPA_MESON, PRIMERA_FILA)

    assert nevera[0]["recipiente"] == "Lata"
    assert estantes[0]["recipiente"] is None
    assert meson[0]["recipiente"] is None
    assert meson[0]["marca"] is None


def test_literalidad_de_cantidades_y_nfpa() -> None:
    filas = [
        _fila(
            MAPA_NEVERA,
            {
                "ubicacion": "Tramo 1",
                "nombre": "Reactivo",
                "volumen": "1L=1,08kg",
                "masa": "1 C/U",
                "nro_envases": "1 C/U",
                "nfpa_salud": "2 o 3",
                "nfpa_inflamabilidad": 0,
                "nfpa_reactividad": "1",
                "nfpa_especifico": "OX",
            },
        )
    ]

    registros, _ = extraer_sustancias(filas, "Nevera", MAPA_NEVERA, PRIMERA_FILA)

    registro = registros[0]
    # `_fila` es la clave interna de trazabilidad que T8 debe eliminar al insertar.
    assert set(registro) == CAMPOS_REACTIVO | {"_fila"}
    assert registro["_fila"] == PRIMERA_FILA
    assert registro["cantidad"] is None
    assert registro["unidad"] is None
    assert registro["concentracion_valor"] is None
    assert registro["concentracion_unidad"] is None
    assert registro["nro_envases"] is None
    assert registro["observaciones"] == (
        "Volumen: 1L=1,08kg; Masa: 1 C/U; Envases: 1 C/U"
    )
    assert registro["nfpa_salud"] == 3
    assert registro["nfpa_inflamabilidad"] == 0
    assert registro["nfpa_reactividad"] == 1
    assert registro["nfpa_especifico"] == "OX"


def test_numeros_enteros_se_leen_como_texto_mostrado() -> None:
    filas = [_fila(MAPA_ESTANTES, {"ubicacion": "E1", "nombre": "X", "volumen": 500, "nfpa_salud": 2})]

    registros, _ = extraer_sustancias(filas, "Estantes", MAPA_ESTANTES, PRIMERA_FILA)

    assert registros[0]["cantidad"] == 500.0
    assert registros[0]["unidad"] == "ml"
    assert registros[0]["nfpa_salud"] == 2


def test_zona_desconocida_es_un_error() -> None:
    with pytest.raises(ValueError, match="zona"):
        extraer_sustancias([], "Biblioteca", {}, PRIMERA_FILA)


def test_aviso_es_inmutable() -> None:
    aviso = Aviso(codigo="SIN_UBICACION", hoja="Estantes", fila=3, detalle="detalle")
    with pytest.raises(FrozenInstanceError):
        aviso.codigo = "OTRO"  # type: ignore[misc]


def test_resultado_carga_neutro_e_inmutable() -> None:
    resultado = ResultadoCarga()

    assert resultado.valido is True
    assert resultado.causa_aborto is None
    assert resultado.reactivos == []
    assert resultado.bibliografia == []
    assert resultado.conteos == {}
    assert resultado.avisos == []
    assert resultado.hojas_ignoradas == []
    assert resultado.hojas_vacias == []
    assert resultado.descartadas == 0

    with pytest.raises(FrozenInstanceError):
        resultado.valido = False  # type: ignore[misc]


@pytest.mark.parametrize(
    ("texto", "origen", "esperado"),
    [
        ("2", "ml", (2.0, "ml")),
        ("2,5 ml", "ml", (2.5, "ml")),
        ("3 L", "ml", (3.0, "L")),
        ("4 µL", "ml", (4.0, "µL")),
        ("5", "g", (5.0, "g")),
        ("6 kg", "g", (6.0, "kg")),
        ("7 mg", "g", (7.0, "mg")),
    ],
)
def test_parsear_cantidad_unidades_admitidas_y_origen(
    texto: str, origen: str, esperado: tuple[float, str]
) -> None:
    assert parsear_cantidad(texto, origen) == esperado


@pytest.mark.parametrize(
    ("texto", "esperado"),
    [
        ("2,5 %", (2.5, "%")),
        ("1 M", (1.0, "M")),
        ("2 mM", (2.0, "mM")),
        ("3 µM", (3.0, "µM")),
        ("3 μM", (3.0, "µM")),
        ("3 uM", (3.0, "µM")),
        ("4 N", (4.0, "N")),
        ("5 mg/mL", (5.0, "mg/mL")),
        ("6 X", (6.0, "X")),
        ("Puro", (None, "Puro")),
    ],
)
def test_parsear_concentracion_unidades_y_aliases(
    texto: str, esperado: tuple[float | None, str]
) -> None:
    assert parsear_concentracion(texto) == esperado


@pytest.mark.parametrize("texto", ["+2 mM", "-2 mM", "2 000 mM", "2 mg/L", "1,2.3 M"])
def test_parsear_concentracion_rechaza_valores_no_simples(texto: str) -> None:
    assert parsear_concentracion(texto) is None


@pytest.mark.parametrize(
    ("texto", "esperado"),
    [("0", 0), ("42", 42), (" 002 ", 2)],
)
def test_parsear_envases_acepta_digitos_ascii(texto: str, esperado: int) -> None:
    assert parsear_envases(texto) == esperado


@pytest.mark.parametrize("texto", [None, "", " ", "+2", "-2", "2.0", "1e3", "٢"])
def test_parsear_envases_rechaza_fuera_de_digitos_ascii(texto: str | None) -> None:
    assert parsear_envases(texto) is None


def test_extraer_sustancias_parsea_y_conserva_rechazos_normalizados() -> None:
    filas = [
        _fila(
            MAPA_ESTANTES,
            {
                "ubicacion": "Estante 1",
                "nombre": "Reactivo",
                "volumen": "2,5 ml",
                "masa": "  equivalencia\xa0especial,  ",
                "concentracion": "  1:2\xa0mM,  ",
                "nro_envases": "٢",
                "observaciones": "nota  previa",
            },
        )
    ]

    registros, _ = extraer_sustancias(filas, "Estantes", MAPA_ESTANTES, PRIMERA_FILA)

    registro = registros[0]
    assert registro["cantidad"] == 2.5
    assert registro["unidad"] == "ml"
    assert registro["concentracion_valor"] is None
    assert registro["concentracion_unidad"] is None
    assert registro["nro_envases"] is None
    assert registro["observaciones"] == (
        "nota previa; Masa: equivalencia especial; "
        "Concentración: 1:2 mM; Envases: ٢"
    )


@pytest.mark.parametrize("nivel", range(5))
def test_extraer_nfpa_acepta_niveles_enteros_de_cero_a_cuatro(nivel: int) -> None:
    assert extraer_nfpa(str(nivel)) == (nivel, None)


@pytest.mark.parametrize(
    ("texto", "esperado"),
    [
        ("2 o 3", (3, None)),
        ("2-3", (3, None)),
        ("2/3", (3, None)),
        ("2 a 3", (3, None)),
        ("2-3 Corrosivo; Reactivo", (3, "Corrosivo; Reactivo")),
        ("Corrosivo 2, reactivo 3", (3, "Corrosivo 2, reactivo")),
        ("1, 3, 2", (3, "12")),
        ("3, 3", (3, None)),
        ("3, Corrosivo, 3", (3, "Corrosivo")),
        ("3,, Corrosivo;; 3", (3, "Corrosivo")),
        ("3,,, Corrosivo;;; 3", (3, "Corrosivo")),
        ("!3?", (3, "!?")),
        ("5", (None, "5")),
        ("texto sin nivel", (None, "texto sin nivel")),
        ("  ", (None, None)),
    ],
)
def test_extraer_nfpa_candidatos_y_residuo_unico(
    texto: str, esperado: tuple[int | None, str | None]
) -> None:
    assert extraer_nfpa(texto) == esperado


def test_extraer_sustancias_guarda_niveles_nfpa_y_orden_de_descripciones() -> None:
    fila = _fila(
        MAPA_ESTANTES,
        {
            "ubicacion": "Estante 1",
            "nombre": "Reactivo",
            "observaciones": "nota previa",
            "nfpa_salud": "3, Corrosivo, 3",
            "nfpa_inflamabilidad": "Corrosivo 2, reactivo 3",
            "nfpa_reactividad": "2-3 Reactivo",
        },
    )

    registros, _ = extraer_sustancias([fila], "Estantes", MAPA_ESTANTES, PRIMERA_FILA)

    registro = registros[0]
    assert (registro["nfpa_salud"], registro["nfpa_inflamabilidad"], registro["nfpa_reactividad"]) == (
        3,
        3,
        3,
    )
    assert registro["nfpa_especifico"] == "Corrosivo"
    assert registro["observaciones"] == (
        "nota previa; NFPA inflamabilidad: Corrosivo 2, reactivo; "
        "NFPA reactividad: Reactivo"
    )


def test_extraer_nfpa_no_sobrescribe_especifico_y_omite_celda_vacia() -> None:
    fila = _fila(
        MAPA_ESTANTES,
        {
            "ubicacion": "Estante 1",
            "nombre": "Reactivo",
            "nfpa_especifico": "Oxidante",
            "nfpa_salud": "Corrosivo 2",
        },
    )

    registros, _ = extraer_sustancias([fila], "Estantes", MAPA_ESTANTES, PRIMERA_FILA)

    registro = registros[0]
    assert registro["nfpa_salud"] == 2
    assert registro["nfpa_inflamabilidad"] is None
    assert registro["nfpa_reactividad"] is None
    assert registro["nfpa_especifico"] == "Oxidante"
    assert registro["observaciones"] == "NFPA salud: Corrosivo"


def test_libro_real_extrae_los_tres_tipos_de_zona() -> None:
    """Solo lectura: extrae las tres hojas de sustancias del libro del laboratorio."""
    libro = leer_libro(RUTA_LIBRO_REAL)
    hojas = resolver_hojas(libro.hojas)
    esperados = {"Estantes": 198, "Nevera": 263, "Mesón 3 central": 32}

    for zona in ZONAS_SUSTANCIAS:
        nombre_hoja = hojas[zona]
        assert nombre_hoja is not None, f"falta la hoja de {zona}"
        filas = libro.hojas[nombre_hoja]
        columnas = mapa_columnas(unir_cabeceras(filas[0], filas[1]))

        registros, avisos = extraer_sustancias(
            filas[FILAS_CABECERA_SUSTANCIAS:], zona, columnas, PRIMERA_FILA
        )

        assert len(registros) == esperados[zona], f"{zona}: {len(registros)} registros"
        assert all(registro["zona"] == zona for registro in registros)
        assert [aviso for aviso in avisos if aviso.codigo == "SIN_UBICACION"] == []
        if zona == "Mesón 3 central":
            assert all(registro["ubicacion"] == "Mesón 3 central" for registro in registros)
        else:
            assert all(registro["ubicacion"] for registro in registros)


@pytest.mark.parametrize(
    ("estado", "cantidad_esperada", "unidad_esperada", "secundaria"),
    [
        ("Sólido", 4.0, "g", "Volumen secundario: 3 ml"),
        ("Líquido", 3.0, "ml", "Masa secundaria: 4 g"),
        ("Otros", 3.0, "ml", "Masa secundaria: 4 g"),
        (None, 3.0, "ml", "Masa secundaria: 4 g"),
        ("Sólido/Líquido", 3.0, "ml", "Masa secundaria: 4 g; Sólido/Líquido"),
        ("Líquido y Sólido", 3.0, "ml", "Masa secundaria: 4 g; Líquido y Sólido"),
        ("Gaseoso", 3.0, "ml", "Masa secundaria: 4 g; Gaseoso"),
    ],
)
def test_prioridad_volumen_masa_segun_estado_fisico(
    estado: str | None,
    cantidad_esperada: float,
    unidad_esperada: str,
    secundaria: str,
) -> None:
    valores: dict[str, object] = {
        "ubicacion": "Estante 1",
        "nombre": "Reactivo",
        "volumen": "3 ml",
        "masa": "4 g",
    }
    if estado is not None:
        valores["estado_fisico"] = estado
    registro = extraer_sustancias(
        [_fila(MAPA_ESTANTES, valores)], "Estantes", MAPA_ESTANTES, PRIMERA_FILA
    )[0][0]

    assert registro["cantidad"] == cantidad_esperada
    assert registro["unidad"] == unidad_esperada
    assert registro["observaciones"] == secundaria


@pytest.mark.parametrize(
    ("origen", "esperado", "observacion"),
    [
        ("Sólido", "Sólido", None),
        ("sÓLIDO", "Sólido", None),
        ("Líquido", "Líquido", None),
        ("LÍQUIDO", "Líquido", None),
        ("Otros", "Otros", None),
        ("Sólido/Líquido", "Otros", "Sólido/Líquido"),
        ("Líquido/Sólido", "Otros", "Líquido/Sólido"),
        ("Sólido y líquido", "Otros", "Sólido y líquido"),
        ("líquido Y SÓLIDO", "Otros", "líquido Y SÓLIDO"),
        ("gel", "Otros", "gel"),
        ("semi  sólido", "Otros", "semi sólido"),
        ("gaseoso", "Otros", "gaseoso"),
        ("estado raro", "Otros", "estado raro"),
        ("  ", None, None),
    ],
)
def test_estado_fisico_canonico_y_conservacion_del_origen(
    origen: str,
    esperado: str | None,
    observacion: str | None,
) -> None:
    registro = extraer_sustancias(
        [
            _fila(
                MAPA_ESTANTES,
                {"ubicacion": "Estante 1", "nombre": "Reactivo", "estado_fisico": origen},
            )
        ],
        "Estantes",
        MAPA_ESTANTES,
        PRIMERA_FILA,
    )[0][0]

    assert registro["estado_fisico"] == esperado
    assert registro["observaciones"] == observacion


def test_observaciones_se_ordenan_con_secundaria_nfpa_y_estado_fisico() -> None:
    fila = _fila(
        MAPA_ESTANTES,
        {
            "ubicacion": "Estante 1",
            "nombre": "Reactivo",
            "estado_fisico": "  Sólido/Líquido  ",
            "volumen": "2 ml",
            "masa": "3 g",
            "concentracion": "razón especial",
            "nro_envases": "+2",
            "nfpa_especifico": "Oxidante",
            "nfpa_salud": "2 corrosivo",
            "nfpa_inflamabilidad": "3 inflamable",
            "nfpa_reactividad": "1 reactivo",
            "observaciones": "nota  previa",
        },
    )

    registro = extraer_sustancias([fila], "Estantes", MAPA_ESTANTES, PRIMERA_FILA)[0][0]

    assert registro["cantidad"] == 2.0
    assert registro["unidad"] == "ml"
    assert registro["observaciones"] == (
        "nota previa; Concentración: razón especial; Masa secundaria: 3 g; Envases: +2; "
        "NFPA salud: corrosivo; NFPA inflamabilidad: inflamable; "
        "NFPA reactividad: reactivo; Sólido/Líquido"
    )


def test_observaciones_ponen_volumen_y_masa_no_numericos_antes_del_resto() -> None:
    fila = _fila(
        MAPA_ESTANTES,
        {
            "ubicacion": "Estante 1",
            "nombre": "Reactivo",
            "estado_fisico": "Líquido",
            "volumen": "equivalencia de volumen",
            "masa": "equivalencia de masa",
            "concentracion": "rango libre",
            "nro_envases": "no definido",
            "nfpa_especifico": "Oxidante",
            "nfpa_salud": "2 corrosivo",
            "nfpa_inflamabilidad": "3 inflamable",
            "nfpa_reactividad": "1 reactivo",
            "observaciones": "nota  previa",
        },
    )

    registro = extraer_sustancias([fila], "Estantes", MAPA_ESTANTES, PRIMERA_FILA)[0][0]

    assert registro["cantidad"] is None
    assert registro["unidad"] is None
    assert registro["observaciones"] == (
        "nota previa; Volumen: equivalencia de volumen; Masa: equivalencia de masa; "
        "Concentración: rango libre; Envases: no definido; NFPA salud: corrosivo; "
        "NFPA inflamabilidad: inflamable; NFPA reactividad: reactivo"
    )


@pytest.mark.parametrize(
    ("volumen", "masa", "cantidad", "unidad", "observaciones"),
    [
        ("2 ml", "texto masa", 2.0, "ml", "Masa: texto masa"),
        ("texto volumen", "3 g", 3.0, "g", "Volumen: texto volumen"),
    ],
)
def test_selecciona_el_unico_valor_numerico_y_conserva_el_otro(
    volumen: str, masa: str, cantidad: float, unidad: str, observaciones: str
) -> None:
    registro = extraer_sustancias(
        [
            _fila(
                MAPA_ESTANTES,
                {
                    "ubicacion": "Estante 1",
                    "nombre": "Reactivo",
                    "estado_fisico": "semisólido",
                    "volumen": volumen,
                    "masa": masa,
                },
            )
        ],
        "Estantes",
        MAPA_ESTANTES,
        PRIMERA_FILA,
    )[0][0]

    assert registro["cantidad"] == cantidad
    assert registro["unidad"] == unidad
    assert registro["estado_fisico"] == "Otros"
    assert registro["observaciones"] == f"{observaciones}; semisólido"
