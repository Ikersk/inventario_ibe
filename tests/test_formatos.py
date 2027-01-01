"""Pruebas puras de formatos y bloques de ficha (RF-31 a RF-36, RF-39, RF-40).

No importan `reflex`, la base de datos ni la aplicación.
"""

from __future__ import annotations

import pytest

from inventario_ibe.consulta.formato import (
    bloques_detalle_biblioteca,
    bloques_detalle_reactivo,
    descripcion_nfpa_accesible,
    formatear_concentracion,
    formatear_estado_prestamo,
    formatear_stock,
    formatear_zona_ubicacion,
    numero_a_texto,
    recortar_peligro_especifico,
    resumen_rapido_ficha,
    resumen_rango,
    secciones_detalle_biblioteca,
    secciones_detalle_reactivo,
    tiene_datos_nfpa,
)


@pytest.mark.parametrize(
    ("valor", "esperado"),
    [
        (500.0, "500"),
        (1.5, "1.5"),
        (1e3, "1000"),
        (1500.0, "1500"),
        (0.0, "0"),
        (-0.0, "0"),
        (500, "500"),
        (2, "2"),
        (0, "0"),
        (1e-5, "0.00001"),
        (1e20, "100000000000000000000"),
        (1234.5678, "1234.5678"),
        (1.23456789, "1.23456789"),
    ],
)
def test_numero_a_texto_sin_notacion_cientifica_ni_miles_ni_ceros(
    valor: float | int, esperado: str
) -> None:
    assert numero_a_texto(valor) == esperado


@pytest.mark.parametrize("valor", [500.0, 1e3, 1500.0, 1234.5678])
def test_numero_a_texto_no_usa_separador_de_miles_ni_notacion_cientifica(
    valor: float,
) -> None:
    texto = numero_a_texto(valor)
    assert "," not in texto
    assert "e" not in texto.lower()


@pytest.mark.parametrize(
    ("cantidad", "unidad", "nro_envases", "esperado"),
    [
        (500.0, "ml", 2, "500 ml · 2 envases"),
        (500.0, "ml", 1, "500 ml · 1 envase"),
        (500.0, "ml", None, "500 ml"),
        (500.0, None, None, "500"),
        (500.0, "", None, "500"),
        (500.0, "   ", None, "500"),
        (None, "ml", None, "ml"),
        (None, "  ml  ", None, "ml"),
        (None, "ml", 2, "ml · 2 envases"),
        (None, None, 2, "2 envases"),
        (None, None, 1, "1 envase"),
        (None, None, None, "—"),
        (None, "", None, "—"),
        (None, "   ", None, "—"),
        (1500.0, "g", 1, "1500 g · 1 envase"),
        (1e3, "ml", 2, "1000 ml · 2 envases"),
    ],
)
def test_formatear_stock(
    cantidad: float | None,
    unidad: str | None,
    nro_envases: int | None,
    esperado: str,
) -> None:
    assert formatear_stock(cantidad, unidad, nro_envases) == esperado


@pytest.mark.parametrize(
    ("zona", "ubicacion", "esperado"),
    [
        ("Estantes", "Tramo 1, Repisa 2", "Estantes · Tramo 1, Repisa 2"),
        ("Mesón 3 central", "Mesón 3 central", "Mesón 3 central"),
        ("Mesón 3 central", "  mesón   3 central ", "Mesón 3 central"),
        ("Estantes", None, "Estantes"),
        ("Estantes", "", "Estantes"),
        ("Estantes", "   ", "Estantes"),
        (None, "Tramo 1", "Tramo 1"),
        ("", "Tramo 1", "Tramo 1"),
        (None, None, "—"),
        ("", "   ", "—"),
        ("   ", None, "—"),
    ],
)
def test_formatear_zona_ubicacion(
    zona: str | None, ubicacion: str | None, esperado: str
) -> None:
    assert formatear_zona_ubicacion(zona, ubicacion) == esperado


@pytest.mark.parametrize(
    ("zona", "ubicacion"),
    [
        ("Estantes", None),
        ("Estantes", ""),
        (None, "Tramo 1"),
        (None, None),
        ("Mesón 3 central", "Mesón 3 central"),
    ],
)
def test_zona_ubicacion_nunca_muestra_separador_con_lado_vacio(
    zona: str | None, ubicacion: str | None
) -> None:
    texto = formatear_zona_ubicacion(zona, ubicacion)
    if "·" in texto:
        izquierda, derecha = texto.split("·")
        assert izquierda.strip()
        assert derecha.strip()


@pytest.mark.parametrize(
    ("valor", "unidad", "esperado"),
    [
        (2.5, "mM", "2.5 mM"),
        (500.0, "ml", "500 ml"),
        (2.5, None, "2.5"),
        (2.5, "", "2.5"),
        (2.5, "   ", "2.5"),
        (None, "Puro", "Puro"),
        (None, "mM", "mM"),
        (None, "  Puro  ", "Puro"),
        (None, None, "Sin dato"),
        (None, "", "Sin dato"),
        (None, "   ", "Sin dato"),
        (1e3, "mM", "1000 mM"),
        (1.5, "mM", "1.5 mM"),
    ],
)
def test_formatear_concentracion(
    valor: float | None, unidad: str | None, esperado: str
) -> None:
    assert formatear_concentracion(valor, unidad) == esperado


def test_formatear_concentracion_respeta_texto_ausente_personalizado() -> None:
    assert formatear_concentracion(None, None, ausente="—") == "—"


@pytest.mark.parametrize(
    ("texto", "esperado"),
    [
        (None, "—"),
        ("", "—"),
        ("   ", "—"),
        ("OX", "OX"),
        ("abcd", "ab"),
        ("abcde", "ab"),
        ("Corrosivo", "Co"),
        ("  Corrosivo  ", "Co"),
        ("Ácido", "Ác"),
    ],
)
def test_recortar_peligro_especifico(texto: str | None, esperado: str) -> None:
    assert recortar_peligro_especifico(texto) == esperado


def test_recortar_peligro_especifico_cuatro_caracteres_no_recorta() -> None:
    assert recortar_peligro_especifico("AB") == "AB"
    assert recortar_peligro_especifico("ABCD") == "AB"
    assert "…" not in recortar_peligro_especifico("ABCDE")


@pytest.mark.parametrize(
    ("salud", "inflamabilidad", "reactividad", "especifico", "esperado"),
    [
        (
            3,
            None,
            0,
            "Corrosivo",
            "Salud: 3 · Inflamabilidad: sin dato · Reactividad: 0 · "
            "Específico: Corrosivo",
        ),
        (
            0,
            0,
            0,
            None,
            "Salud: 0 · Inflamabilidad: 0 · Reactividad: 0",
        ),
        (
            None,
            None,
            None,
            "",
            "Salud: sin dato · Inflamabilidad: sin dato · Reactividad: sin dato",
        ),
        (
            4,
            2,
            1,
            "Texto completo muy largo",
            "Salud: 4 · Inflamabilidad: 2 · Reactividad: 1 · "
            "Específico: Texto completo muy largo",
        ),
    ],
)
def test_descripcion_nfpa_accesible(
    salud: int | None,
    inflamabilidad: int | None,
    reactividad: int | None,
    especifico: str | None,
    esperado: str,
) -> None:
    assert (
        descripcion_nfpa_accesible(salud, inflamabilidad, reactividad, especifico)
        == esperado
    )


@pytest.mark.parametrize(
    ("estado", "esperado"),
    [
        ("disponible", "Disponible"),
        ("prestado", "Prestado"),
        ("DISPONIBLE", "Disponible"),
        ("PRESTADO", "Prestado"),
        ("  disponible  ", "Disponible"),
        ("extraviado", "Extraviado"),
        (None, "Sin dato"),
        ("", "Sin dato"),
        ("   ", "Sin dato"),
    ],
)
def test_formatear_estado_prestamo(estado: str | None, esperado: str) -> None:
    assert formatear_estado_prestamo(estado) == esperado


def test_bloques_detalle_reactivo_tiene_16_bloques_en_orden() -> None:
    reactivo = {
        "id": 99,
        "nombre": "Ácido clorhídrico",
        "formula": "HCl",
        "zona": "Estantes",
        "ubicacion": "Tramo 1, Repisa 2",
        "categoria": "Reactivo",
        "marca": "Sigma",
        "etiqueta": "A1-1",
        "estado_fisico": "Líquido",
        "cantidad": 500.0,
        "unidad": "ml",
        "concentracion_valor": 2.5,
        "concentracion_unidad": "mM",
        "recipiente": "Frasco",
        "nro_envases": 2,
        "nfpa_salud": 3,
        "nfpa_inflamabilidad": 0,
        "nfpa_reactividad": 1,
        "nfpa_especifico": "Corrosivo",
        "stock_minimo": 1.5,
        "observaciones": "Conservar en frío",
    }
    bloques = bloques_detalle_reactivo(reactivo)
    assert len(bloques) == 17
    assert bloques == [
        ("Nombre", "Ácido clorhídrico"),
        ("Fórmula", "HCl"),
        ("Zona", "Estantes"),
        ("Ubicación", "Tramo 1, Repisa 2"),
        ("Categoría", "Reactivo"),
        ("Marca", "Sigma"),
        ("Etiqueta", "A1-1"),
        ("Estado físico", "Líquido"),
        ("Cantidad", "500"),
        ("Unidad", "ml"),
        ("Concentración", "2.5 mM"),
        ("Recipiente", "Frasco"),
        ("Número de envases", "2"),
        ("Stock mínimo", "1.5"),
        ("NFPA 704", "Salud: 3; Inflamabilidad: 0; Reactividad: 1"),
        ("Peligro específico", "Corrosivo"),
        ("Observaciones", "Conservar en frío"),
    ]
    assert all("id" != etiqueta.lower() for etiqueta, _ in bloques)
    assert "99" not in [valor for _, valor in bloques]


def test_bloques_detalle_reactivo_campos_ausentes_son_sin_dato() -> None:
    bloques = dict(bloques_detalle_reactivo({"id": 7}))
    assert len(bloques) == 17
    assert bloques.pop("NFPA 704") == (
        "Salud: Sin dato; Inflamabilidad: Sin dato; Reactividad: Sin dato"
    )
    assert all(valor == "Sin dato" for valor in bloques.values())
    assert "None" not in bloques.values()
    assert "" not in bloques.values()


def test_bloques_detalle_reactivo_concentracion_parcial_y_nfpa_parcial() -> None:
    solo_valor = dict(
        bloques_detalle_reactivo(
            {
                "nombre": "Muestra",
                "concentracion_valor": 2.5,
                "concentracion_unidad": None,
                "nfpa_salud": None,
                "nfpa_inflamabilidad": 4,
                "nfpa_reactividad": None,
            }
        )
    )
    assert solo_valor["Concentración"] == "2.5"
    assert (
        solo_valor["NFPA 704"]
        == "Salud: Sin dato; Inflamabilidad: 4; Reactividad: Sin dato"
    )

    solo_unidad = dict(
        bloques_detalle_reactivo(
            {
                "nombre": "Muestra",
                "concentracion_valor": None,
                "concentracion_unidad": "Puro",
            }
        )
    )
    assert solo_unidad["Concentración"] == "Puro"


def test_bloques_detalle_biblioteca_tiene_5_bloques_en_orden() -> None:
    libro = {
        "id": 5,
        "titulo": "Biología celular",
        "autor": "Alberts",
        "categoria": "Biología celular",
        "codigo": "BC-01",
        "estado_prestamo": "prestado",
    }
    bloques = bloques_detalle_biblioteca(libro)
    assert len(bloques) == 5
    assert bloques == [
        ("Título", "Biología celular"),
        ("Autor", "Alberts"),
        ("Categoría", "Biología celular"),
        ("Código", "BC-01"),
        ("Estado de préstamo", "Prestado"),
    ]
    assert "5" not in [valor for _, valor in bloques]


def test_bloques_detalle_biblioteca_campos_ausentes_y_estado_disponible() -> None:
    bloques = bloques_detalle_biblioteca({"titulo": "Libro", "estado_prestamo": "disponible"})
    assert bloques == [
        ("Título", "Libro"),
        ("Autor", "Sin dato"),
        ("Categoría", "Sin dato"),
        ("Código", "Sin dato"),
        ("Estado de préstamo", "Disponible"),
    ]

    ausentes = bloques_detalle_biblioteca({})
    assert len(ausentes) == 5
    assert all(valor == "Sin dato" for _, valor in ausentes)


@pytest.mark.parametrize(
    ("salud", "inflamabilidad", "reactividad", "especifico", "esperado"),
    [
        (None, None, None, None, False),
        (None, None, None, "", False),
        (None, None, None, "   ", False),
        (0, None, None, None, True),
        (None, 0, None, None, True),
        (None, None, 0, None, True),
        (None, None, None, "Corrosivo", True),
        (3, None, None, None, True),
        (None, None, None, "Óxido", True),
    ],
)
def test_tiene_datos_nfpa_distingue_ausente_total_de_parcial(
    salud: int | None,
    inflamabilidad: int | None,
    reactividad: int | None,
    especifico: str | None,
    esperado: bool,
) -> None:
    assert (
        tiene_datos_nfpa(salud, inflamabilidad, reactividad, especifico) is esperado
    )


def test_secciones_detalle_reactivo_orden_y_reparto_completo() -> None:
    reactivo = {
        "id": 99,
        "nombre": "Ácido clorhídrico",
        "formula": "HCl",
        "zona": "Estantes",
        "ubicacion": "Tramo 1, Repisa 2",
        "categoria": "Reactivo",
        "marca": "Sigma",
        "etiqueta": "A1-1",
        "estado_fisico": "Líquido",
        "cantidad": 500.0,
        "unidad": "ml",
        "concentracion_valor": 2.5,
        "concentracion_unidad": "mM",
        "recipiente": "Frasco",
        "nro_envases": 2,
        "nfpa_salud": 3,
        "nfpa_inflamabilidad": 0,
        "nfpa_reactividad": 1,
        "nfpa_especifico": "Corrosivo",
        "stock_minimo": 1.5,
        "observaciones": "Conservar en frío",
    }
    secciones = secciones_detalle_reactivo(reactivo)
    assert [seccion["titulo"] for seccion in secciones] == [
        "Identificación",
        "Stock y ubicación",
        "Seguridad NFPA 704",
        "Observaciones",
    ]
    assert [len(seccion["bloques"]) for seccion in secciones] == [6, 8, 2, 1]
    valores_por_etiqueta = {
        etiqueta: valor
        for seccion in secciones
        for etiqueta, valor in seccion["bloques"]
    }
    assert valores_por_etiqueta == dict(bloques_detalle_reactivo(reactivo))
    assert dict(secciones[0]["bloques"]) == {
        "Nombre": "Ácido clorhídrico",
        "Fórmula": "HCl",
        "Categoría": "Reactivo",
        "Marca": "Sigma",
        "Etiqueta": "A1-1",
        "Estado físico": "Líquido",
    }
    assert dict(secciones[1]["bloques"]) == {
        "Zona": "Estantes",
        "Ubicación": "Tramo 1, Repisa 2",
        "Cantidad": "500",
        "Unidad": "ml",
        "Concentración": "2.5 mM",
        "Recipiente": "Frasco",
        "Número de envases": "2",
        "Stock mínimo": "1.5",
    }
    assert dict(secciones[2]["bloques"]) == {
        "NFPA 704": "Salud: 3; Inflamabilidad: 0; Reactividad: 1",
        "Peligro específico": "Corrosivo",
    }
    assert secciones[3]["bloques"] == [("Observaciones", "Conservar en frío")]


def test_secciones_detalle_reactivo_identificacion_siempre_y_vacias_omitidas() -> None:
    vacio = secciones_detalle_reactivo({})
    assert [seccion["titulo"] for seccion in vacio] == ["Identificación"]
    assert len(vacio[0]["bloques"]) == 6
    assert all(valor == "Sin dato" for _, valor in vacio[0]["bloques"])

    espacios = secciones_detalle_reactivo(
        {
            "nombre": "Muestra",
            "zona": "   ",
            "nfpa_especifico": "",
            "observaciones": "  ",
        }
    )
    assert [seccion["titulo"] for seccion in espacios] == ["Identificación"]

    solo_stock = secciones_detalle_reactivo({"nombre": "Muestra", "cantidad": 5})
    assert [seccion["titulo"] for seccion in solo_stock] == [
        "Identificación",
        "Stock y ubicación",
    ]
    identificacion = dict(solo_stock[0]["bloques"])
    stock = dict(solo_stock[1]["bloques"])
    assert identificacion["Nombre"] == "Muestra"
    assert identificacion["Fórmula"] == "Sin dato"
    assert stock["Cantidad"] == "5"
    assert stock["Unidad"] == "Sin dato"

    solo_nfpa = secciones_detalle_reactivo({"nfpa_especifico": "Corrosivo"})
    assert [seccion["titulo"] for seccion in solo_nfpa] == [
        "Identificación",
        "Seguridad NFPA 704",
    ]
    assert dict(solo_nfpa[1]["bloques"]) == {
        "NFPA 704": "Salud: Sin dato; Inflamabilidad: Sin dato; Reactividad: Sin dato",
        "Peligro específico": "Corrosivo",
    }

    solo_observaciones = secciones_detalle_reactivo(
        {"nombre": "Muestra", "observaciones": "Revisar"}
    )
    assert [seccion["titulo"] for seccion in solo_observaciones] == [
        "Identificación",
        "Observaciones",
    ]


def test_secciones_detalle_reactivo_nfpa_parcial_muestra_seccion() -> None:
    secciones = secciones_detalle_reactivo({"nombre": "X", "nfpa_salud": 0})
    titulos = [seccion["titulo"] for seccion in secciones]
    assert titulos == ["Identificación", "Seguridad NFPA 704"]
    assert dict(secciones[1]["bloques"])["NFPA 704"] == (
        "Salud: 0; Inflamabilidad: Sin dato; Reactividad: Sin dato"
    )


def test_secciones_detalle_biblioteca_una_sola_seccion_identificacion() -> None:
    libro = {
        "titulo": "Biología celular",
        "autor": "Alberts",
        "categoria": "Biología celular",
        "codigo": "BC-01",
        "estado_prestamo": "prestado",
    }
    secciones = secciones_detalle_biblioteca(libro)
    assert len(secciones) == 1
    assert secciones[0]["titulo"] == "Identificación"
    assert secciones[0]["bloques"] == bloques_detalle_biblioteca(libro)

    ausentes = secciones_detalle_biblioteca({})
    assert len(ausentes) == 1
    assert ausentes[0]["titulo"] == "Identificación"
    assert len(ausentes[0]["bloques"]) == 5
    assert all(valor == "Sin dato" for _, valor in ausentes[0]["bloques"])


def test_resumen_rapido_ficha_reactivo_completo() -> None:
    registro = {
        "nombre": "Ácido clorhídrico",
        "formula": "HCl",
        "cantidad": 5.0,
        "unidad": "ml",
        "nro_envases": 2,
        "stock_minimo": 10.0,
        "nfpa_salud": 3,
        "nfpa_inflamabilidad": 0,
        "nfpa_reactividad": 1,
        "nfpa_especifico": "Corrosivo",
    }
    assert resumen_rapido_ficha(registro, "reactivos") == [
        {
            "etiqueta": "Nombre",
            "valor": "Ácido clorhídrico",
            "mono": False,
            "tabular": False,
            "alerta": None,
        },
        {
            "etiqueta": "Fórmula",
            "valor": "HCl",
            "mono": True,
            "tabular": False,
            "alerta": None,
        },
        {
            "etiqueta": "Stock",
            "valor": "5 ml · 2 envases",
            "mono": False,
            "tabular": True,
            "alerta": "stock_bajo",
        },
    ]


def test_resumen_rapido_ficha_reactivo_sin_formula_ni_nfpa() -> None:
    registro = {
        "nombre": "Agua destilada",
        "formula": "   ",
        "cantidad": 0.0,
        "unidad": "ml",
        "nro_envases": None,
        "stock_minimo": None,
    }
    resumen = resumen_rapido_ficha(registro, "reactivos")
    assert [item["etiqueta"] for item in resumen] == ["Nombre", "Stock"]
    assert resumen[0]["valor"] == "Agua destilada"
    assert resumen[1]["valor"] == "0 ml"
    assert resumen[1]["tabular"] is True
    assert resumen[1]["alerta"] == "agotado"
    assert all("NFPA" not in item["etiqueta"] for item in resumen)


def test_resumen_rapido_ficha_bibliografico_degrada_con_elegancia() -> None:
    assert resumen_rapido_ficha(
        {
            "titulo": "Biología molecular",
            "autor": "Alberts",
            "categoria": "Biología celular",
            "codigo": "BC-01",
        },
        "biblioteca",
    ) == [
        {
            "etiqueta": "Título",
            "valor": "Biología molecular",
            "mono": False,
            "tabular": False,
            "alerta": None,
        },
        {
            "etiqueta": "Autor",
            "valor": "Alberts",
            "mono": False,
            "tabular": False,
            "alerta": None,
        },
    ]

    sin_autor = resumen_rapido_ficha(
        {"titulo": "Revista", "autor": "", "categoria": "Química"},
        "biblioteca",
    )
    assert [item["etiqueta"] for item in sin_autor] == ["Título", "Categoría"]
    assert sin_autor[1]["valor"] == "Química"

    solo_titulo = resumen_rapido_ficha(
        {"titulo": "Sin datos secundarios", "autor": None, "categoria": "  "},
        "biblioteca",
    )
    assert [item["etiqueta"] for item in solo_titulo] == ["Título"]
    for item in sin_autor + solo_titulo:
        assert item["mono"] is False
        assert item["tabular"] is False
        assert item["alerta"] is None


@pytest.mark.parametrize(
    ("inicio", "fin", "total", "esperado"),
    [
        (1, 25, 198, "Mostrando 1–25 de 198"),
        (476, 493, 493, "Mostrando 476–493 de 493"),
        (1, 10, 10, "Mostrando 1–10 de 10"),
        (0, 0, 0, "0 resultados"),
    ],
)
def test_resumen_rango_formato_unico(
    inicio: int, fin: int, total: int, esperado: str
) -> None:
    assert resumen_rango(inicio, fin, total) == esperado
