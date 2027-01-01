"""Pruebas puras de filtros, orden, paginación, agregados y transiciones.

Cubren RF-6, RF-10 a RF-18, RF-22 a RF-29 y RF-44. No importan `reflex`, la
base de datos ni la aplicación: todas las entradas se pasan por argumento.
"""

from __future__ import annotations

import pytest

from inventario_ibe.consulta.filtros import (
    ETIQUETA_TOTAL,
    SECCION_CATALOGOS,
    AgregadosReactivos,
    FiltrosBiblioteca,
    FiltrosReactivos,
    GrupoUbicacion,
    PaginaResultado,
    actualizar_filtros_tras_renombrado,
    agregados_biblioteca,
    agregados_reactivos,
    ajustar_pagina,
    aplicar_tarjeta_categoria,
    aplicar_tarjeta_zona,
    cambiar_busqueda_biblioteca,
    cambiar_busqueda_reactivos,
    cambiar_seccion,
    es_riesgo_alto,
    establecer_riesgo_alto,
    filtrar_biblioteca,
    filtrar_reactivos,
    filtros_iniciales,
    hay_filtros_activos_biblioteca,
    hay_filtros_activos_reactivos,
    ir_a_pagina_biblioteca,
    ir_a_pagina_reactivos,
    nombre_accesible_tarjeta,
    opciones_ubicacion,
    ordenar_biblioteca,
    ordenar_reactivos,
    paginar,
    restablecer_biblioteca,
    restablecer_reactivos,
    seleccionar_ubicacion,
    validar_filtros_vigentes,
    zona_de_ubicacion,
)
from inventario_ibe.gestion.catalogos import definicion_catalogo


def _reactivo(
    id_: int,
    nombre: str,
    *,
    zona: str = "Estantes",
    ubicacion: str | None = "Tramo 1",
    formula: str | None = None,
    etiqueta: str | None = None,
    nfpa_salud: int | None = None,
    nfpa_inflamabilidad: int | None = None,
    nfpa_reactividad: int | None = None,
    nfpa_especifico: str | None = None,
) -> dict[str, object]:
    return {
        "id": id_,
        "nombre": nombre,
        "zona": zona,
        "ubicacion": ubicacion,
        "formula": formula,
        "etiqueta": etiqueta,
        "nfpa_salud": nfpa_salud,
        "nfpa_inflamabilidad": nfpa_inflamabilidad,
        "nfpa_reactividad": nfpa_reactividad,
        "nfpa_especifico": nfpa_especifico,
    }


def _libro(
    id_: int,
    titulo: str,
    *,
    autor: str | None = None,
    categoria: str | None = None,
    codigo: str | None = None,
    estado_prestamo: str | None = "disponible",
) -> dict[str, object]:
    return {
        "id": id_,
        "titulo": titulo,
        "autor": autor,
        "categoria": categoria,
        "codigo": codigo,
        "estado_prestamo": estado_prestamo,
    }


# --- Riesgo alto NFPA (RF-22) -------------------------------------------------


@pytest.mark.parametrize(
    ("salud", "inflamabilidad", "reactividad", "esperado"),
    [
        (3, None, None, True),
        (4, None, None, True),
        (None, 3, None, True),
        (None, 4, None, True),
        (None, None, 3, True),
        (None, None, 4, True),
        (0, 1, 2, False),
        (2, 2, 2, False),
        (None, None, None, False),
        (3, None, 0, True),
    ],
)
def test_es_riesgo_alto_niveles(
    salud: int | None,
    inflamabilidad: int | None,
    reactividad: int | None,
    esperado: bool,
) -> None:
    reactivo = _reactivo(
        1,
        "Sustancia",
        nfpa_salud=salud,
        nfpa_inflamabilidad=inflamabilidad,
        nfpa_reactividad=reactividad,
    )
    assert es_riesgo_alto(reactivo) is esperado


def test_es_riesgo_alto_ignora_peligro_especifico() -> None:
    reactivo = _reactivo(
        1,
        "Sustancia",
        nfpa_salud=0,
        nfpa_inflamabilidad=1,
        nfpa_reactividad=2,
        nfpa_especifico="Corrosivo",
    )
    assert es_riesgo_alto(reactivo) is False


# --- Filtros combinados de reactivos (RF-19, RF-22, RF-23) --------------------


def _reactivos_muestra() -> list[dict[str, object]]:
    return [
        _reactivo(
            1,
            "Ácido Clorhídrico",
            zona="Estantes",
            ubicacion="Tramo 1, Repisa 2",
            formula="HCl",
            etiqueta="A1-1",
            nfpa_salud=3,
        ),
        _reactivo(
            2,
            "Agua destilada",
            zona="Nevera",
            ubicacion="Nevera 1",
            formula="H2O",
            etiqueta="N10",
            nfpa_salud=0,
        ),
        _reactivo(
            3,
            "Niño de prueba",
            zona="Mesón 3 central",
            ubicacion="Mesón 3 central",
            formula="NINO",
            etiqueta="M10",
            nfpa_inflamabilidad=4,
            nfpa_especifico="Corrosivo",
        ),
        _reactivo(
            4,
            "2-Propanol",
            zona="Estantes",
            ubicacion="Tramo 2",
            formula=None,
            etiqueta=None,
            nfpa_reactividad=2,
        ),
    ]


def test_filtrar_reactivos_por_busqueda_normalizada_en_nombre_formula_etiqueta() -> None:
    reactivos = _reactivos_muestra()
    assert [r["id"] for r in filtrar_reactivos(reactivos, FiltrosReactivos(busqueda="acido"))] == [1]
    assert [r["id"] for r in filtrar_reactivos(reactivos, FiltrosReactivos(busqueda="ACIDO"))] == [1]
    assert [r["id"] for r in filtrar_reactivos(reactivos, FiltrosReactivos(busqueda="  acido   clor "))] == [1]
    assert [r["id"] for r in filtrar_reactivos(reactivos, FiltrosReactivos(busqueda="hcl"))] == [1]
    assert [r["id"] for r in filtrar_reactivos(reactivos, FiltrosReactivos(busqueda="a1-1"))] == [1]
    assert [r["id"] for r in filtrar_reactivos(reactivos, FiltrosReactivos(busqueda="nino"))] == [3]
    assert [r["id"] for r in filtrar_reactivos(reactivos, FiltrosReactivos(busqueda="niño"))] == [3]
    assert [r["id"] for r in filtrar_reactivos(reactivos, FiltrosReactivos(busqueda="2-prop"))] == [4]


def test_filtrar_reactivos_busqueda_vacia_o_espacios_no_restringe() -> None:
    reactivos = _reactivos_muestra()
    for busqueda in ("", "   ", "\t\n"):
        assert [r["id"] for r in filtrar_reactivos(reactivos, FiltrosReactivos(busqueda=busqueda))] == [
            1,
            2,
            3,
            4,
        ]


def test_filtrar_reactivos_combina_zona_ubicacion_busqueda_y_riesgo() -> None:
    reactivos = _reactivos_muestra()
    filtros = FiltrosReactivos(
        busqueda="acido",
        zona="Estantes",
        ubicacion="Tramo 1, Repisa 2",
        riesgo_alto=True,
    )
    assert [r["id"] for r in filtrar_reactivos(reactivos, filtros)] == [1]

    assert [
        r["id"]
        for r in filtrar_reactivos(
            reactivos, FiltrosReactivos(zona="Nevera")
        )
    ] == [2]
    assert [
        r["id"]
        for r in filtrar_reactivos(
            reactivos, FiltrosReactivos(ubicacion="Tramo 2")
        )
    ] == [4]
    assert [
        r["id"]
        for r in filtrar_reactivos(
            reactivos, FiltrosReactivos(riesgo_alto=True)
        )
    ] == [1, 3]

    # La conjunción puede no dejar resultados.
    assert (
        filtrar_reactivos(
            reactivos,
            FiltrosReactivos(zona="Nevera", riesgo_alto=True),
        )
        == []
    )


def test_filtrar_reactivos_compara_zona_y_ubicacion_normalizadas() -> None:
    reactivos = _reactivos_muestra()
    assert [
        r["id"]
        for r in filtrar_reactivos(
            reactivos, FiltrosReactivos(zona="  estantes ")
        )
    ] == [1, 4]
    # La identidad de catálogo conserva las tildes como significativas.
    assert (
        filtrar_reactivos(
            reactivos, FiltrosReactivos(ubicacion="meson 3 central")
        )
        == []
    )
    assert [
        r["id"]
        for r in filtrar_reactivos(
            reactivos, FiltrosReactivos(ubicacion="  MESÓN 3 CENTRAL ")
        )
    ] == [3]


def test_filtrar_reactivos_y_tarjetas_distinguen_zonas_con_y_sin_tilde() -> None:
    reactivos = [
        _reactivo(
            1,
            "Con tilde",
            zona="Mesón 3 central",
            ubicacion="Mesón 3 central",
        ),
        _reactivo(
            2,
            "Sin tilde",
            zona="Meson 3 central",
            ubicacion="Meson 3 central",
        ),
    ]
    assert agregados_reactivos(reactivos).zonas == (
        ("Mesón 3 central", 1),
        ("Meson 3 central", 1),
    )
    assert [
        r["id"]
        for r in filtrar_reactivos(
            reactivos, FiltrosReactivos(zona="Mesón 3 central")
        )
    ] == [1]
    assert [
        r["id"]
        for r in filtrar_reactivos(
            reactivos, FiltrosReactivos(zona="Meson 3 central")
        )
    ] == [2]

    # Alternancia por identidad: la tarjeta de tilde plegada no queda activa.
    activa = aplicar_tarjeta_zona(
        FiltrosReactivos(zona="Meson 3 central"), "Mesón 3 central"
    )
    assert activa == FiltrosReactivos(zona="Mesón 3 central", pagina=1)
    assert aplicar_tarjeta_zona(activa, "Mesón 3 central") == FiltrosReactivos(
        zona=None, pagina=1
    )
    assert aplicar_tarjeta_zona(activa, "Meson 3 central") == FiltrosReactivos(
        zona="Meson 3 central", pagina=1
    )


def test_filtrar_reactivos_no_muta_la_entrada() -> None:
    reactivos = _reactivos_muestra()
    copia = [dict(r) for r in reactivos]
    filtros = FiltrosReactivos(busqueda="acido", zona="Estantes")
    resultado = filtrar_reactivos(reactivos, filtros)
    assert reactivos == copia
    assert resultado == [reactivos[0]]
    assert resultado[0] is reactivos[0]
    assert filtros == FiltrosReactivos(busqueda="acido", zona="Estantes")


# --- Filtros combinados de Biblioteca (RF-16, RF-17, RF-21, RF-23) -----------


def _libros_muestra() -> list[dict[str, object]]:
    return [
        _libro(
            1,
            "Biología celular",
            autor="Alberts",
            categoria="Biología celular",
            codigo="BC-01",
        ),
        _libro(
            2,
            "Fisiología humana",
            autor="Guyton",
            categoria="Fisiología y biofísica",
            codigo="FB-02",
        ),
        _libro(
            3,
            "Genética médica",
            autor="Nussbaum",
            categoria="Genética",
            codigo="GEN-03",
        ),
        _libro(
            4,
            "Sin categoría",
            autor="Anónimo",
            categoria=None,
            codigo=None,
        ),
        _libro(
            5,
            "Categoría vacía",
            autor=None,
            categoria="   ",
            codigo="CV-05",
        ),
    ]


def test_filtrar_biblioteca_por_busqueda_normalizada_en_titulo_autor_codigo() -> None:
    libros = _libros_muestra()
    assert [l["id"] for l in filtrar_biblioteca(libros, FiltrosBiblioteca(busqueda="biologia"))] == [1]
    assert [l["id"] for l in filtrar_biblioteca(libros, FiltrosBiblioteca(busqueda="BIOLOGÍA"))] == [1]
    assert [l["id"] for l in filtrar_biblioteca(libros, FiltrosBiblioteca(busqueda="guyton"))] == [2]
    assert [l["id"] for l in filtrar_biblioteca(libros, FiltrosBiblioteca(busqueda="gen-03"))] == [3]
    assert [l["id"] for l in filtrar_biblioteca(libros, FiltrosBiblioteca(busqueda="genetica"))] == [3]


def test_filtrar_biblioteca_busqueda_vacia_no_restringe() -> None:
    libros = _libros_muestra()
    for busqueda in ("", "   "):
        assert [l["id"] for l in filtrar_biblioteca(libros, FiltrosBiblioteca(busqueda=busqueda))] == [
            1,
            2,
            3,
            4,
            5,
        ]


def test_filtrar_biblioteca_combina_busqueda_y_categoria() -> None:
    libros = _libros_muestra()
    assert [
        l["id"]
        for l in filtrar_biblioteca(
            libros,
            FiltrosBiblioteca(busqueda="medica", categoria="Genética"),
        )
    ] == [3]

    # La categoría nula o vacía no coincide con ninguna categoría filtrada.
    assert (
        filtrar_biblioteca(libros, FiltrosBiblioteca(categoria="Genética"))
        == [libros[2]]
    )
    assert (
        filtrar_biblioteca(
            libros, FiltrosBiblioteca(categoria="Biología celular", busqueda="genetica")
        )
        == []
    )


def test_filtrar_biblioteca_compara_categoria_normalizada() -> None:
    libros = _libros_muestra()
    assert [
        l["id"]
        for l in filtrar_biblioteca(
            libros, FiltrosBiblioteca(categoria="  biología   celular ")
        )
    ] == [1]
    # Las tildes son significativas también en la categoría de Biblioteca.
    assert (
        filtrar_biblioteca(
            libros, FiltrosBiblioteca(categoria="biologia celular")
        )
        == []
    )


def test_agregados_biblioteca_y_tarjetas_distinguen_categorias_con_y_sin_tilde() -> None:
    libros = [
        _libro(1, "A", categoria="Ácidos"),
        _libro(2, "B", categoria="Acidos"),
        _libro(3, "C", categoria="ácidos"),
    ]
    # «Ácidos» y «ácidos» son la misma clase; «Acidos» es otra distinta.
    assert agregados_biblioteca(libros) == [
        ("Total", 3),
        ("Acidos", 1),
        ("Ácidos", 2),
    ]
    assert [
        l["id"]
        for l in filtrar_biblioteca(
            libros, FiltrosBiblioteca(categoria="Ácidos")
        )
    ] == [1, 3]
    assert [
        l["id"]
        for l in filtrar_biblioteca(
            libros, FiltrosBiblioteca(categoria="Acidos")
        )
    ] == [2]

    filtrado = aplicar_tarjeta_categoria(
        FiltrosBiblioteca(categoria="Acidos"), "Ácidos"
    )
    assert filtrado == FiltrosBiblioteca(categoria="Ácidos", pagina=1)
    assert aplicar_tarjeta_categoria(
        filtrado, "Ácidos"
    ) == FiltrosBiblioteca(pagina=1)
    assert aplicar_tarjeta_categoria(
        filtrado, "Acidos"
    ) == FiltrosBiblioteca(categoria="Acidos", pagina=1)


# --- Orden alfabético (RF-27) -------------------------------------------------


def test_ordenar_reactivos_por_clave_plegada_y_code_point() -> None:
    reactivos = [
        _reactivo(1, "Agua"),
        _reactivo(2, "Ácido"),
        _reactivo(3, "2-Propanol"),
        _reactivo(4, "Ñandú"),
        _reactivo(5, "1-Butanol"),
        _reactivo(6, "2- Propanol"),
        _reactivo(7, "2,4 Dinitrofenol"),
    ]
    ordenados = ordenar_reactivos(reactivos)
    assert [r["nombre"] for r in ordenados] == [
        "1-Butanol",
        "2,4 Dinitrofenol",
        "2- Propanol",
        "2-Propanol",
        "Ácido",
        "Agua",
        "Ñandú",
    ]


def test_ordenar_reactivos_empate_plegado_por_id_ascendente() -> None:
    reactivos = [
        _reactivo(9, "acido"),
        _reactivo(2, "Ácido"),
        _reactivo(5, "ACIDO"),
        _reactivo(1, "Agua"),
    ]
    ordenados = ordenar_reactivos(reactivos)
    assert [r["id"] for r in ordenados] == [2, 5, 9, 1]


def test_ordenar_reactivos_ene_empezando_con_ene() -> None:
    reactivos = [_reactivo(2, "Ñandú"), _reactivo(1, "Nandu")]
    ordenados = ordenar_reactivos(reactivos)
    assert [r["id"] for r in ordenados] == [1, 2]
    assert [r["nombre"] for r in ordenados] == ["Nandu", "Ñandú"]


def test_ordenar_reactivos_no_muta_la_lista() -> None:
    reactivos = [_reactivo(2, "Ácido"), _reactivo(1, "Agua")]
    copia = list(reactivos)
    resultado = ordenar_reactivos(reactivos)
    assert reactivos == copia
    assert [r["id"] for r in resultado] == [2, 1]


def test_ordenar_biblioteca_por_titulo_plegado_y_empate_por_id() -> None:
    libros = [
        _libro(4, "Ñandú"),
        _libro(3, "Algebra"),
        _libro(1, "Álgebra"),
        _libro(2, "Biología"),
    ]
    ordenados = ordenar_biblioteca(libros)
    assert [l["id"] for l in ordenados] == [1, 3, 2, 4]


# --- Paginación y ajuste de página (RF-26, RF-28, RF-29) ---------------------


@pytest.mark.parametrize(
    ("pagina", "total_paginas", "esperado"),
    [
        (1, 5, 1),
        (3, 5, 3),
        (5, 5, 5),
        (99, 5, 5),
        (0, 5, 1),
        (-2, 5, 1),
        (4, 0, 1),
        (0, 0, 1),
        (2, 1, 1),
    ],
)
def test_ajustar_pagina(pagina: int, total_paginas: int, esperado: int) -> None:
    assert ajustar_pagina(pagina, total_paginas) == esperado


def test_paginar_25_filas_por_pagina_y_resumen() -> None:
    resultados = [{"id": i} for i in range(493)]
    pagina = paginar(resultados, 1)
    assert isinstance(pagina, PaginaResultado)
    assert len(pagina.filas) == 25
    assert pagina.pagina == 1
    assert pagina.total_paginas == 20
    assert pagina.total == 493
    assert pagina.inicio == 1
    assert pagina.fin == 25
    assert pagina.resumen == "Mostrando 1–25 de 493"
    assert pagina.hay_anterior is False
    assert pagina.hay_siguiente is True
    assert [fila["id"] for fila in pagina.filas] == list(range(25))


def test_paginar_ultima_pagina_parcial_y_extremos() -> None:
    resultados = [{"id": i} for i in range(493)]
    pagina = paginar(resultados, 20)
    assert len(pagina.filas) == 18
    assert pagina.pagina == 20
    assert pagina.total_paginas == 20
    assert pagina.inicio == 476
    assert pagina.fin == 493
    assert pagina.resumen == "Mostrando 476–493 de 493"
    assert pagina.hay_anterior is True
    assert pagina.hay_siguiente is False


def test_paginar_pagina_fuera_de_rango_se_ajusta_a_la_ultima_valida() -> None:
    resultados = [{"id": i} for i in range(493)]
    pagina = paginar(resultados, 999)
    assert pagina.pagina == 20
    assert len(pagina.filas) == 18
    assert pagina.resumen == "Mostrando 476–493 de 493"
    assert pagina.hay_siguiente is False

    pagina_cero = paginar(resultados, 0)
    assert pagina_cero.pagina == 1
    assert pagina_cero.inicio == 1


def test_paginar_una_sola_pagina_y_multiplo_exacto() -> None:
    una_pagina = paginar([{"id": i} for i in range(10)], 1)
    assert una_pagina.total_paginas == 1
    assert una_pagina.hay_anterior is False
    assert una_pagina.hay_siguiente is False
    assert una_pagina.resumen == "Mostrando 1–10 de 10"

    dos_paginas = paginar([{"id": i} for i in range(50)], 2)
    assert dos_paginas.total_paginas == 2
    assert len(dos_paginas.filas) == 25
    assert dos_paginas.inicio == 26
    assert dos_paginas.fin == 50
    assert dos_paginas.resumen == "Mostrando 26–50 de 50"
    assert dos_paginas.hay_anterior is True
    assert dos_paginas.hay_siguiente is False


def test_paginar_sin_resultados() -> None:
    pagina = paginar([], 5)
    assert pagina.filas == []
    assert pagina.pagina == 1
    assert pagina.total_paginas == 1
    assert pagina.total == 0
    assert pagina.inicio == 0
    assert pagina.fin == 0
    assert pagina.resumen == "0 resultados"
    assert pagina.hay_anterior is False
    assert pagina.hay_siguiente is False


def test_paginar_respeta_tamano_personalizado() -> None:
    pagina = paginar([{"id": i} for i in range(101)], 3, tamano=10)
    assert len(pagina.filas) == 10
    assert pagina.total_paginas == 11
    assert pagina.inicio == 21
    assert pagina.fin == 30
    assert pagina.resumen == "Mostrando 21–30 de 101"


# --- Agregados KPI globales (RF-10, RF-16, RF-18) ----------------------------


def test_agregados_reactivos_devuelve_total_y_tres_zonas() -> None:
    reactivos = _reactivos_muestra()
    agregados = agregados_reactivos(reactivos)
    assert isinstance(agregados, AgregadosReactivos)
    assert agregados.total == 4
    assert agregados.zonas == (
        ("Estantes", 2),
        ("Nevera", 1),
        ("Mesón 3 central", 1),
    )


def test_agregados_reactivos_solo_incluye_zonas_presentes() -> None:
    assert agregados_reactivos([]) == AgregadosReactivos(total=0, zonas=())
    assert agregados_reactivos(
        [_reactivo(1, "Agua", zona="Nevera")]
    ) == AgregadosReactivos(total=1, zonas=(("Nevera", 1),))
    sin_zona = [
        _reactivo(1, "Agua", zona="   "),
        _reactivo(2, "Ácido", zona=None),  # type: ignore[arg-type]
    ]
    assert agregados_reactivos(sin_zona) == AgregadosReactivos(
        total=2, zonas=()
    )


def test_agregados_reactivos_orden_canonico_zonas_nuevas_y_tildes() -> None:
    reactivos = [
        _reactivo(1, "A", zona="Nevera"),
        _reactivo(2, "B", zona="nevera"),
        _reactivo(3, "C", zona="nevera"),
        _reactivo(4, "D", zona="Estantes"),
        _reactivo(5, "E", zona="Mesón 3 central"),
        _reactivo(6, "F", zona="Meson 3 central"),
        _reactivo(7, "G", zona="Almacén"),
        _reactivo(8, "H", zona="Área nueva"),
        _reactivo(9, "I", zona="   "),
    ]
    agregados = agregados_reactivos(reactivos)
    assert agregados == AgregadosReactivos(
        total=9,
        zonas=(
            ("Estantes", 1),
            ("nevera", 3),
            ("Mesón 3 central", 1),
            ("Almacén", 1),
            ("Área nueva", 1),
            ("Meson 3 central", 1),
        ),
    )


def test_agregados_reactivos_no_dependen_de_filtros() -> None:
    reactivos = _reactivos_muestra()
    # La función recibe el inventario completo; no conoce filtros.
    assert agregados_reactivos(reactivos).total == 4


def test_agregados_biblioteca_total_primero_y_categorias_dinamicas() -> None:
    libros = _libros_muestra() + [
        _libro(6, "Química general", categoria="Química"),
        _libro(7, "Otra química", categoria="Química"),
        _libro(8, "Bioquímica", categoria="Bioquímica"),
    ]
    assert agregados_biblioteca(libros) == [
        ("Total", 8),
        ("Biología celular", 1),
        ("Bioquímica", 1),
        ("Fisiología y biofísica", 1),
        ("Genética", 1),
        ("Química", 2),
    ]


def test_agregados_biblioteca_omite_categorias_nulas_y_vacias() -> None:
    libros = [
        _libro(1, "Sin categoría", categoria=None),
        _libro(2, "Vacía", categoria=""),
        _libro(3, "Espacios", categoria="   "),
        _libro(4, "Con categoría", categoria="Genética"),
    ]
    assert agregados_biblioteca(libros) == [
        ("Total", 4),
        ("Genética", 1),
    ]


def test_agregados_biblioteca_vacia() -> None:
    assert agregados_biblioteca([]) == [("Total", 0)]


def test_etiqueta_total_visible_en_ambas_secciones() -> None:
    # Constante única que rotula la tarjeta sin filtro de Reactivos (en estado) y
    # de Biblioteca (en agregados_biblioteca).
    assert ETIQUETA_TOTAL == "Total"
    assert agregados_biblioteca([]) == [(ETIQUETA_TOTAL, 0)]
    assert agregados_biblioteca([_libro(1, "A", categoria="Genética")]) == [
        (ETIQUETA_TOTAL, 1),
        ("Genética", 1),
    ]


def test_valor_real_total_es_filtro_activo_y_no_se_confunde_con_la_tarjeta_total() -> None:
    reactivos = [
        _reactivo(1, "Agua", zona="Total", ubicacion="Caja 1"),
        _reactivo(2, "Ácido", zona="Estantes", ubicacion="Tramo 1"),
    ]
    assert agregados_reactivos(reactivos).zonas == (("Estantes", 1), ("Total", 1))
    assert [
        r["id"] for r in filtrar_reactivos(reactivos, FiltrosReactivos(zona="Total"))
    ] == [1]
    assert hay_filtros_activos_reactivos(FiltrosReactivos(zona="Total")) is True
    # Pulsar la tarjeta «Total» (sin valor) quita el filtro, nunca filtra por «Total».
    assert aplicar_tarjeta_zona(
        FiltrosReactivos(zona="Total"), None
    ) == FiltrosReactivos(zona=None, pagina=1)
    assert hay_filtros_activos_reactivos(FiltrosReactivos(zona=None)) is False
    # Pulsar la tarjeta real «Total» filtra por ese valor.
    assert aplicar_tarjeta_zona(
        FiltrosReactivos(), "Total"
    ) == FiltrosReactivos(zona="Total", pagina=1)
    # Se valida como cualquier valor real: si existe, se conserva.
    nuevos_r, _ = validar_filtros_vigentes(
        FiltrosReactivos(zona="Total", pagina=3),
        FiltrosBiblioteca(),
        reactivos,
        [],
    )
    assert nuevos_r == FiltrosReactivos(zona="Total", pagina=3)

    libros = [
        _libro(1, "L1", categoria="Total"),
        _libro(2, "L2", categoria="Química"),
    ]
    assert agregados_biblioteca(libros) == [("Total", 2), ("Química", 1), ("Total", 1)]
    assert [
        l["id"]
        for l in filtrar_biblioteca(
            libros, FiltrosBiblioteca(categoria="Total")
        )
    ] == [1]
    assert hay_filtros_activos_biblioteca(FiltrosBiblioteca(categoria="Total")) is True
    assert aplicar_tarjeta_categoria(
        FiltrosBiblioteca(categoria="Total"), None
    ) == FiltrosBiblioteca(categoria=None, pagina=1)
    assert aplicar_tarjeta_categoria(
        FiltrosBiblioteca(), "Total"
    ) == FiltrosBiblioteca(categoria="Total", pagina=1)
    _, nuevos_b = validar_filtros_vigentes(
        FiltrosReactivos(),
        FiltrosBiblioteca(categoria="Total", pagina=2),
        [],
        libros,
    )
    assert nuevos_b == FiltrosBiblioteca(categoria="Total", pagina=2)


def test_total_de_reactivos_y_total_de_biblioteca_como_valores_de_texto_filtran() -> None:
    reactivos = [_reactivo(1, "A", zona="Total de reactivos")]
    assert [
        r["id"]
        for r in filtrar_reactivos(
            reactivos, FiltrosReactivos(zona="Total de reactivos")
        )
    ] == [1]
    assert hay_filtros_activos_reactivos(
        FiltrosReactivos(zona="Total de reactivos")
    ) is True
    libros = [_libro(1, "L", categoria="Total de Biblioteca")]
    assert [
        l["id"]
        for l in filtrar_biblioteca(
            libros, FiltrosBiblioteca(categoria="Total de Biblioteca")
        )
    ] == [1]
    assert hay_filtros_activos_biblioteca(
        FiltrosBiblioteca(categoria="Total de Biblioteca")
    ) is True

    # Si existen en el inventario vigente, se conservan como cualquier valor.
    nuevos_r, nuevos_b = validar_filtros_vigentes(
        FiltrosReactivos(zona="Total de reactivos", pagina=2),
        FiltrosBiblioteca(categoria="Total de Biblioteca", pagina=3),
        reactivos,
        libros,
    )
    assert nuevos_r == FiltrosReactivos(zona="Total de reactivos", pagina=2)
    assert nuevos_b == FiltrosBiblioteca(categoria="Total de Biblioteca", pagina=3)

    # Si no existen, se restablecen a sin filtro y página 1 como cualquier valor.
    otros_r, otros_b = validar_filtros_vigentes(
        FiltrosReactivos(zona="Total de reactivos", pagina=4),
        FiltrosBiblioteca(categoria="Total de Biblioteca", pagina=5),
        [_reactivo(1, "A", zona="Nevera")],
        [_libro(1, "L", categoria="Genética")],
    )
    assert otros_r == FiltrosReactivos(zona=None, pagina=1)
    assert otros_b == FiltrosBiblioteca(categoria=None, pagina=1)


def test_nombre_accesible_tarjeta_total_y_valores_normales() -> None:
    # Tarjeta «Total» sin filtro: usa el nombre del contenido visible.
    assert nombre_accesible_tarjeta(True, None, "Total", 6) is None
    # Zona o categoría normal: conserva su nombre accesible actual.
    assert nombre_accesible_tarjeta(False, "Zona", "Estantes", 2) is None
    assert nombre_accesible_tarjeta(False, "Categoría", "Genética", 1) is None
    # Colisión con «Total» (con cualquier capitalización o espacios).
    assert nombre_accesible_tarjeta(
        False, "Zona", "Total", 4
    ) == "Zona: Total, 4 reactivos"
    assert nombre_accesible_tarjeta(
        False, "Zona", " TOTAL ", 4
    ) == "Zona:  TOTAL , 4 reactivos"
    assert nombre_accesible_tarjeta(
        False, "Categoría", "Total", 3
    ) == "Categoría: Total, 3 materiales bibliográficos"
    assert nombre_accesible_tarjeta(
        False, "Zona", "total", 1
    ) == "Zona: total, 1 reactivos"
    # Sin conteo disponible («—») el nombre no inventa un número.
    assert nombre_accesible_tarjeta(False, "Zona", "Total", None) == "Zona: Total"
    assert (
        nombre_accesible_tarjeta(False, "Categoría", "Total", None)
        == "Categoría: Total"
    )


# --- Opciones de ubicación agrupadas y coherencia zona-ubicación (RF-13, RF-14)


def _opciones_muestra() -> list[GrupoUbicacion]:
    reactivos = [
        _reactivo(1, "A", zona="Nevera", ubicacion="Nevera 1"),
        _reactivo(2, "B", zona="Estantes", ubicacion="Tramo 2"),
        _reactivo(3, "C", zona="Estantes", ubicacion="Tramo 1, Repisa 2"),
        _reactivo(4, "D", zona="Mesón 3 central", ubicacion="Mesón 3 central"),
        _reactivo(5, "E", zona="Nevera", ubicacion=None),
        _reactivo(6, "F", zona="Nevera", ubicacion="   "),
        _reactivo(7, "G", zona="Estantes", ubicacion="Tramo 1, Repisa 2"),
    ]
    return opciones_ubicacion(reactivos)


def test_opciones_ubicacion_agrupadas_por_zona_y_ordenadas() -> None:
    opciones = _opciones_muestra()
    assert [(o.zona, o.ubicacion) for o in opciones] == [
        ("Estantes", "Tramo 1, Repisa 2"),
        ("Estantes", "Tramo 2"),
        ("Nevera", "Nevera 1"),
        ("Mesón 3 central", "Mesón 3 central"),
    ]


def test_opciones_ubicacion_etiqueta_meson_coincidente() -> None:
    opciones = _opciones_muestra()
    meson = [o for o in opciones if o.zona == "Mesón 3 central"]
    assert len(meson) == 1
    assert meson[0].ubicacion == "Mesón 3 central"
    assert meson[0].etiqueta_visible == "Mesón 3 central (mesón)"


def test_opciones_ubicacion_etiqueta_coincidencia_otras_zonas_y_tildes() -> None:
    reactivos = [
        _reactivo(1, "A", zona="Estantes", ubicacion="Estantes"),
        _reactivo(2, "B", zona="Zona nueva", ubicacion="Zona nueva"),
        _reactivo(3, "C", zona="Meson 3 central", ubicacion="Meson 3 central"),
        _reactivo(4, "D", zona="Mesón 3 central", ubicacion="Mesón 3 central"),
    ]
    opciones = opciones_ubicacion(reactivos)
    assert [(o.zona, o.ubicacion, o.etiqueta_visible) for o in opciones] == [
        ("Estantes", "Estantes", "Estantes (ubicación)"),
        ("Mesón 3 central", "Mesón 3 central", "Mesón 3 central (mesón)"),
        ("Meson 3 central", "Meson 3 central", "Meson 3 central (ubicación)"),
        ("Zona nueva", "Zona nueva", "Zona nueva (ubicación)"),
    ]


def test_opciones_ubicacion_ubicacion_repetida_en_dos_zonas() -> None:
    reactivos = [
        _reactivo(1, "A", zona="Nevera", ubicacion="Nevera 1"),
        _reactivo(2, "B", zona="Estantes", ubicacion="Nevera 1"),
        _reactivo(3, "C", zona="Estantes", ubicacion="Tramo 1"),
    ]
    opciones = opciones_ubicacion(reactivos)
    assert [(o.zona, o.ubicacion) for o in opciones] == [
        ("Estantes", "Nevera 1"),
        ("Estantes", "Tramo 1"),
        ("Nevera", "Nevera 1"),
    ]
    assert len({o.valor for o in opciones}) == len(opciones)

    de_estantes = next(
        o for o in opciones if o.zona == "Estantes" and o.ubicacion == "Nevera 1"
    )
    de_nevera = next(
        o for o in opciones if o.zona == "Nevera" and o.ubicacion == "Nevera 1"
    )
    assert de_estantes.valor != de_nevera.valor

    elegida_estantes = seleccionar_ubicacion(
        FiltrosReactivos(), de_estantes.valor, opciones
    )
    assert (elegida_estantes.zona, elegida_estantes.ubicacion) == (
        "Estantes",
        "Nevera 1",
    )
    elegida_nevera = seleccionar_ubicacion(
        FiltrosReactivos(), de_nevera.valor, opciones
    )
    assert (elegida_nevera.zona, elegida_nevera.ubicacion) == (
        "Nevera",
        "Nevera 1",
    )


def test_opciones_ubicacion_ignora_ausentes_y_no_depende_de_filtros() -> None:
    opciones = _opciones_muestra()
    assert all(o.ubicacion.strip() for o in opciones)
    # Todas las ubicaciones no vacías están presentes, aunque no se les pase filtro.
    assert len(opciones) == 4


def test_zona_de_ubicacion_encuentra_la_zona_correspondiente() -> None:
    opciones = _opciones_muestra()
    assert zona_de_ubicacion(opciones, "Tramo 1, Repisa 2") == "Estantes"
    assert zona_de_ubicacion(opciones, "Nevera 1") == "Nevera"
    assert zona_de_ubicacion(opciones, "Mesón 3 central") == "Mesón 3 central"
    assert (
        zona_de_ubicacion(opciones, "  MESÓN 3 CENTRAL ")
        == "Mesón 3 central"
    )
    # Sin tilde es otra identidad de catálogo distinta.
    assert zona_de_ubicacion(opciones, "  meson 3 central ") is None
    assert zona_de_ubicacion(opciones, "Inexistente") is None
    assert zona_de_ubicacion(opciones, "") is None
    assert zona_de_ubicacion(opciones, None) is None


# --- Transiciones puras de filtros (RF-6, RF-13, RF-17, RF-25, RF-28) ---------


def test_restablecer_y_estado_inicial() -> None:
    assert restablecer_reactivos() == FiltrosReactivos(
        busqueda="", zona=None, ubicacion=None, riesgo_alto=False, pagina=1
    )
    assert restablecer_biblioteca() == FiltrosBiblioteca(
        busqueda="", categoria=None, pagina=1
    )
    assert filtros_iniciales() == (
        FiltrosReactivos(),
        FiltrosBiblioteca(),
    )


def test_aplicar_tarjeta_zona_filtra_y_restablece_ubicacion_y_pagina() -> None:
    actual = FiltrosReactivos(
        busqueda="acido",
        zona=None,
        ubicacion="Tramo 1",
        riesgo_alto=True,
        pagina=3,
    )
    nuevo = aplicar_tarjeta_zona(actual, "Nevera")
    assert nuevo == FiltrosReactivos(
        busqueda="acido",
        zona="Nevera",
        ubicacion=None,
        riesgo_alto=True,
        pagina=1,
    )


def test_aplicar_tarjeta_zona_activa_vuelve_a_total() -> None:
    actual = FiltrosReactivos(zona="Estantes", ubicacion="Tramo 1", pagina=4)
    assert aplicar_tarjeta_zona(actual, "Estantes") == FiltrosReactivos(
        zona=None, ubicacion=None, pagina=1
    )
    assert aplicar_tarjeta_zona(
        FiltrosReactivos(zona="Estantes"), "Nevera"
    ) == FiltrosReactivos(zona="Nevera", pagina=1)
    assert aplicar_tarjeta_zona(
        FiltrosReactivos(zona="Estantes", ubicacion="Tramo 1"), None
    ) == FiltrosReactivos(zona=None, ubicacion=None, pagina=1)


def test_seleccionar_ubicacion_activa_zona_y_todas_no_la_cambia() -> None:
    opciones = _opciones_muestra()
    actual = FiltrosReactivos(
        busqueda="x", zona=None, ubicacion=None, riesgo_alto=False, pagina=5
    )
    nuevo = seleccionar_ubicacion(actual, "Nevera 1", opciones)
    assert nuevo == FiltrosReactivos(
        busqueda="x",
        zona="Nevera",
        ubicacion="Nevera 1",
        riesgo_alto=False,
        pagina=1,
    )

    todas = seleccionar_ubicacion(
        FiltrosReactivos(
            busqueda="x",
            zona="Nevera",
            ubicacion="Nevera 1",
            riesgo_alto=True,
            pagina=3,
        ),
        None,
        opciones,
    )
    assert todas == FiltrosReactivos(
        busqueda="x",
        zona="Nevera",
        ubicacion=None,
        riesgo_alto=True,
        pagina=1,
    )


def test_seleccionar_ubicacion_cambia_zona_y_meson() -> None:
    opciones = _opciones_muestra()
    desde_nevera = seleccionar_ubicacion(
        FiltrosReactivos(zona="Nevera", ubicacion="Nevera 1"),
        "Tramo 2",
        opciones,
    )
    assert desde_nevera.zona == "Estantes"
    assert desde_nevera.ubicacion == "Tramo 2"
    assert desde_nevera.pagina == 1

    meson = seleccionar_ubicacion(
        FiltrosReactivos(zona=None), "Mesón 3 central", opciones
    )
    assert meson.zona == "Mesón 3 central"
    assert meson.ubicacion == "Mesón 3 central"


def test_establecer_riesgo_alto_conserva_otros_filtros_y_vuelve_a_pagina_1() -> None:
    actual = FiltrosReactivos(
        busqueda="agua",
        zona="Nevera",
        ubicacion="Nevera 1",
        riesgo_alto=False,
        pagina=2,
    )
    activado = establecer_riesgo_alto(actual, True)
    assert activado == FiltrosReactivos(
        busqueda="agua",
        zona="Nevera",
        ubicacion="Nevera 1",
        riesgo_alto=True,
        pagina=1,
    )
    assert establecer_riesgo_alto(activado, False) == FiltrosReactivos(
        busqueda="agua",
        zona="Nevera",
        ubicacion="Nevera 1",
        riesgo_alto=False,
        pagina=1,
    )


def test_aplicar_tarjeta_categoria_filtra_y_alterna() -> None:
    actual = FiltrosBiblioteca(busqueda="bio", categoria=None, pagina=4)
    filtrado = aplicar_tarjeta_categoria(actual, "Biología celular")
    assert filtrado == FiltrosBiblioteca(
        busqueda="bio", categoria="Biología celular", pagina=1
    )
    assert aplicar_tarjeta_categoria(filtrado, "Biología celular") == (
        FiltrosBiblioteca(busqueda="bio", categoria=None, pagina=1)
    )
    assert aplicar_tarjeta_categoria(filtrado, None) == FiltrosBiblioteca(
        busqueda="bio", categoria=None, pagina=1
    )
    assert aplicar_tarjeta_categoria(filtrado, "Genética") == FiltrosBiblioteca(
        busqueda="bio", categoria="Genética", pagina=1
    )


def test_cambiar_busqueda_vuelve_a_pagina_1_y_conserva_filtros() -> None:
    reactivos = FiltrosReactivos(
        busqueda="old", zona="Nevera", ubicacion="Nevera 1", riesgo_alto=True, pagina=3
    )
    assert cambiar_busqueda_reactivos(reactivos, "  nuevo ") == FiltrosReactivos(
        busqueda="  nuevo ",
        zona="Nevera",
        ubicacion="Nevera 1",
        riesgo_alto=True,
        pagina=1,
    )

    biblioteca = FiltrosBiblioteca(busqueda="old", categoria="Genética", pagina=2)
    assert cambiar_busqueda_biblioteca(biblioteca, "nuevo") == FiltrosBiblioteca(
        busqueda="nuevo", categoria="Genética", pagina=1
    )


def test_ir_a_pagina_normaliza_paginas_invalidas() -> None:
    assert ir_a_pagina_reactivos(
        FiltrosReactivos(busqueda="x", zona="Nevera", pagina=1), 4
    ) == FiltrosReactivos(busqueda="x", zona="Nevera", pagina=4)
    assert ir_a_pagina_reactivos(FiltrosReactivos(pagina=3), 0).pagina == 1
    assert ir_a_pagina_biblioteca(
        FiltrosBiblioteca(busqueda="x", categoria="Genética", pagina=1), 3
    ) == FiltrosBiblioteca(busqueda="x", categoria="Genética", pagina=3)
    assert ir_a_pagina_biblioteca(FiltrosBiblioteca(pagina=3), -1).pagina == 1


def test_cambiar_seccion_conserva_filtros_y_reinicia_pagina_de_la_destino() -> None:
    reactivos = FiltrosReactivos(
        busqueda="agua", zona="Nevera", ubicacion="Nevera 1", riesgo_alto=True, pagina=3
    )
    biblioteca = FiltrosBiblioteca(busqueda="bio", categoria="Genética", pagina=4)

    al_ir_a_reactivos = cambiar_seccion("reactivos", reactivos, biblioteca)
    assert al_ir_a_reactivos[0] == FiltrosReactivos(
        busqueda="agua",
        zona="Nevera",
        ubicacion="Nevera 1",
        riesgo_alto=True,
        pagina=1,
    )
    assert al_ir_a_reactivos[1] == biblioteca

    al_ir_a_biblioteca = cambiar_seccion("biblioteca", reactivos, biblioteca)
    assert al_ir_a_biblioteca[0] == reactivos
    assert al_ir_a_biblioteca[1] == FiltrosBiblioteca(
        busqueda="bio", categoria="Genética", pagina=1
    )


def test_cambiar_seccion_rechaza_seccion_desconocida() -> None:
    with pytest.raises(ValueError):
        cambiar_seccion("otra", FiltrosReactivos(), FiltrosBiblioteca())


def test_seccion_catalogos_es_constante_navegable() -> None:
    assert SECCION_CATALOGOS == "catalogos"


# --- Filtros activos (Definición «Filtro activo», RF-26 de la spec 007) ------


def test_hay_filtros_activos_reactivos_criterio() -> None:
    # Con inventario vacío y filtros iniciales no hay nada que limpiar.
    assert hay_filtros_activos_reactivos(restablecer_reactivos()) is False
    assert hay_filtros_activos_reactivos(FiltrosReactivos()) is False

    for filtros in (
        FiltrosReactivos(busqueda=""),
        FiltrosReactivos(busqueda="   "),
        FiltrosReactivos(busqueda="\t\n"),
        FiltrosReactivos(zona=None),
        FiltrosReactivos(zona="   "),
        FiltrosReactivos(ubicacion=None),
        FiltrosReactivos(ubicacion="   "),
        FiltrosReactivos(ubicacion="Todas las ubicaciones"),
        FiltrosReactivos(riesgo_alto=False, solo_stock_bajo=False),
    ):
        assert hay_filtros_activos_reactivos(filtros) is False, filtros

    for filtros in (
        FiltrosReactivos(busqueda="agua"),
        FiltrosReactivos(busqueda=" a "),
        FiltrosReactivos(zona="Nevera"),
        FiltrosReactivos(zona="Total"),
        FiltrosReactivos(zona="Total de reactivos"),
        FiltrosReactivos(ubicacion="Nevera 1"),
        FiltrosReactivos(riesgo_alto=True),
        FiltrosReactivos(solo_stock_bajo=True),
    ):
        assert hay_filtros_activos_reactivos(filtros) is True, filtros


def test_hay_filtros_activos_biblioteca_criterio() -> None:
    assert hay_filtros_activos_biblioteca(restablecer_biblioteca()) is False

    for filtros in (
        FiltrosBiblioteca(busqueda=""),
        FiltrosBiblioteca(busqueda="   "),
        FiltrosBiblioteca(busqueda="\t\n"),
        FiltrosBiblioteca(categoria=None),
        FiltrosBiblioteca(categoria="   "),
    ):
        assert hay_filtros_activos_biblioteca(filtros) is False, filtros

    for filtros in (
        FiltrosBiblioteca(busqueda="biología"),
        FiltrosBiblioteca(busqueda=" b "),
        FiltrosBiblioteca(categoria="Genética"),
        FiltrosBiblioteca(categoria="Total"),
        FiltrosBiblioteca(categoria="Total de Biblioteca"),
    ):
        assert hay_filtros_activos_biblioteca(filtros) is True, filtros


# --- Actualización de filtros tras renombrar un catálogo (RF-15) ------------


def test_actualizar_filtros_tras_renombrado_zona_actualiza_y_conserva() -> None:
    filtros_r = FiltrosReactivos(
        busqueda="agua",
        zona="nevera",
        ubicacion="Nevera 1",
        riesgo_alto=True,
        solo_stock_bajo=True,
        pagina=3,
    )
    filtros_b = FiltrosBiblioteca(busqueda="bio", categoria="Genética", pagina=2)

    nuevos_r, nuevos_b = actualizar_filtros_tras_renombrado(
        filtros_r,
        filtros_b,
        definicion_catalogo("zona"),
        "Nevera",
        "  Refrigeración  ",
    )
    assert nuevos_r == FiltrosReactivos(
        busqueda="agua",
        zona="Refrigeración",
        ubicacion="Nevera 1",
        riesgo_alto=True,
        solo_stock_bajo=True,
        pagina=3,
    )
    assert nuevos_b == filtros_b


def test_actualizar_filtros_tras_renombrado_ubicacion_no_toca_zona() -> None:
    filtros_r = FiltrosReactivos(
        zona="Nevera", ubicacion="nevera 1", pagina=4
    )
    filtros_b = FiltrosBiblioteca(categoria="Genética", pagina=2)
    nuevos_r, nuevos_b = actualizar_filtros_tras_renombrado(
        filtros_r,
        filtros_b,
        definicion_catalogo("ubicacion"),
        "Nevera 1",
        "Nevera uno",
    )
    assert nuevos_r == FiltrosReactivos(
        zona="Nevera", ubicacion="Nevera uno", pagina=4
    )
    assert nuevos_b == filtros_b


def test_actualizar_filtros_tras_renombrado_categoria_biblioteca() -> None:
    filtros_r = FiltrosReactivos(zona="Nevera", pagina=2)
    filtros_b = FiltrosBiblioteca(
        busqueda="x", categoria="biología celular", pagina=5
    )
    nuevos_r, nuevos_b = actualizar_filtros_tras_renombrado(
        filtros_r,
        filtros_b,
        definicion_catalogo("categoria_biblioteca"),
        "Biología celular",
        "Biología",
    )
    assert nuevos_r == filtros_r
    assert nuevos_b == FiltrosBiblioteca(
        busqueda="x", categoria="Biología", pagina=5
    )


def test_actualizar_filtros_tras_renombrado_respeta_catalogo_tildes_y_otros() -> None:
    filtros_r = FiltrosReactivos(zona="Nevera", pagina=3)
    filtros_b = FiltrosBiblioteca(categoria="Genética", pagina=2)

    # El mismo texto en otro catálogo es independiente y no actualiza filtros.
    igual_r, igual_b = actualizar_filtros_tras_renombrado(
        filtros_r,
        filtros_b,
        definicion_catalogo("categoria_reactivo"),
        "Nevera",
        "Otra categoría",
    )
    assert igual_r == filtros_r
    assert igual_b == filtros_b

    # Las tildes son significativas en la identidad de la clase.
    con_tilde = actualizar_filtros_tras_renombrado(
        FiltrosReactivos(zona="Meson 3 central", pagina=4),
        filtros_b,
        definicion_catalogo("zona"),
        "Mesón 3 central",
        "Mesón central",
    )
    assert con_tilde[0] == FiltrosReactivos(
        zona="Meson 3 central", pagina=4
    )


def test_actualizar_filtros_tras_renombrado_restablece_si_desaparece() -> None:
    filtros_r = FiltrosReactivos(
        zona="Nevera", ubicacion="Nevera 1", pagina=4
    )
    filtros_b = FiltrosBiblioteca(categoria="Genética", pagina=3)
    nuevos_r, nuevos_b = actualizar_filtros_tras_renombrado(
        filtros_r,
        filtros_b,
        definicion_catalogo("zona"),
        "Nevera",
        "   ",
    )
    assert nuevos_r == FiltrosReactivos(
        zona=None, ubicacion=None, pagina=1
    )
    assert nuevos_b == filtros_b

    sin_categoria_r, sin_categoria_b = actualizar_filtros_tras_renombrado(
        FiltrosReactivos(),
        filtros_b,
        definicion_catalogo("categoria_biblioteca"),
        "Genética",
        "",
    )
    assert sin_categoria_r == FiltrosReactivos()
    assert sin_categoria_b == FiltrosBiblioteca(pagina=1)


def test_validar_filtros_vigentes_restablece_valores_inexistentes() -> None:
    reactivos = [
        _reactivo(1, "A", zona="Nevera", ubicacion="Nevera 1"),
        _reactivo(2, "B", zona="Estantes", ubicacion="Nevera 1"),
        _reactivo(3, "C", zona="Nevera", ubicacion="Tramo 2"),
        _reactivo(4, "D", zona="Mesón 3 central", ubicacion="Mesón 3 central"),
    ]
    libros = [
        _libro(1, "L1", categoria="Genética"),
        _libro(2, "L2", categoria="Química"),
    ]
    vigentes_r = FiltrosReactivos(
        busqueda="a",
        zona="Nevera",
        ubicacion="Nevera 1",
        riesgo_alto=True,
        solo_stock_bajo=True,
        pagina=3,
    )
    vigentes_b = FiltrosBiblioteca(
        busqueda="l", categoria="Genética", pagina=2
    )
    assert validar_filtros_vigentes(
        vigentes_r, vigentes_b, reactivos, libros
    ) == (vigentes_r, vigentes_b)

    # Zona inexistente (renombrada o sin registros): se restablece y vuelve a 1.
    zona_obsoleta = FiltrosReactivos(
        busqueda="a",
        zona="Congelador",
        ubicacion="Nevera 1",
        riesgo_alto=True,
        pagina=4,
    )
    nuevos_r, nuevos_b = validar_filtros_vigentes(
        zona_obsoleta, vigentes_b, reactivos, libros
    )
    assert nuevos_r == FiltrosReactivos(
        busqueda="a",
        zona=None,
        ubicacion="Nevera 1",
        riesgo_alto=True,
        pagina=1,
    )
    assert nuevos_b == vigentes_b

    # Ubicación existente en otra zona, pero no en el par zona-ubicación activo.
    par_obsoleto = FiltrosReactivos(
        zona="Estantes", ubicacion="Tramo 2", pagina=2
    )
    nuevos_r, _ = validar_filtros_vigentes(
        par_obsoleto, vigentes_b, reactivos, libros
    )
    assert nuevos_r == FiltrosReactivos(
        zona="Estantes", ubicacion=None, pagina=1
    )

    # Ubicación inexistente en cualquier zona.
    ubicacion_obsoleta = FiltrosReactivos(
        zona="Nevera", ubicacion="Estante 99", pagina=2
    )
    nuevos_r, _ = validar_filtros_vigentes(
        ubicacion_obsoleta, vigentes_b, reactivos, libros
    )
    assert nuevos_r == FiltrosReactivos(
        zona="Nevera", ubicacion=None, pagina=1
    )

    # Tilde distinta: la zona sin tilde no existe en el inventario.
    tilde_obsoleta = FiltrosReactivos(zona="Meson 3 central", pagina=2)
    nuevos_r, _ = validar_filtros_vigentes(
        tilde_obsoleta, vigentes_b, reactivos, libros
    )
    assert nuevos_r == FiltrosReactivos(zona=None, pagina=1)

    # Categoría de Biblioteca que ya no existe (otra sesión la renombró o
    # el último registro que la usaba se editó/eliminó).
    categoria_obsoleta_b = FiltrosBiblioteca(
        busqueda="l", categoria="Física", pagina=5
    )
    _, nuevos_b = validar_filtros_vigentes(
        vigentes_r, categoria_obsoleta_b, reactivos, libros
    )
    assert nuevos_b == FiltrosBiblioteca(busqueda="l", categoria=None, pagina=1)

    # Tilde distinta en categoría: «Genetica» no es «Genética».
    _, nuevos_b = validar_filtros_vigentes(
        vigentes_r,
        FiltrosBiblioteca(categoria="Genetica", pagina=2),
        reactivos,
        libros,
    )
    assert nuevos_b == FiltrosBiblioteca(categoria=None, pagina=1)

    # Sección no cargada (`None`): sus filtros no se tocan.
    sin_tocar_r, sin_tocar_b = validar_filtros_vigentes(
        zona_obsoleta, categoria_obsoleta_b, None, None
    )
    assert sin_tocar_r == zona_obsoleta
    assert sin_tocar_b == categoria_obsoleta_b
