"""Pruebas de catálogos abiertos puros y del componente extensible (spec 004 y 007).

No importan `reflex` ni componentes: solo `inventario_ibe.gestion.catalogos` y
lectura estática del componente aislado.
"""

from __future__ import annotations

import ast
import copy
import inspect
from pathlib import Path
from types import SimpleNamespace

import pytest

from inventario_ibe.gestion import catalogos
from inventario_ibe.gestion.catalogos import (
    CANONICAS_ZONA,
    CATALOGOS,
    SUGERENCIAS_NFPA,
    ErrorCatalogo,
    clave_clase,
    clave_valor_catalogo,
    clases_catalogo,
    definicion_catalogo,
    es_puro_unidad,
    etiqueta_ubicacion,
    evaluar_renombrado,
    normalizar_valor_catalogo,
    normalizar_valor_nuevo,
    opciones_catalogo,
    opciones_nfpa,
    posicion_zona_canonica,
    resolver_valor,
    valores_catalogo,
)

RAIZ = Path(__file__).resolve().parents[1]
COMPONENTE = RAIZ / "inventario_ibe" / "components" / "extensible_select.py"


# --- Contrato heredado de la spec 004 (abiertos, orden, resolución) ---------


def test_opciones_catalogo_filtra_vacios_deduplica_y_ordena_alfabeticamente() -> None:
    opciones = opciones_catalogo(
        [
            None,
            "",
            "   ",
            "Nevera ",
            "Estantes",
            "  nevera  ",
            "Bases",
            "Ácidos",
            "Nevera",
        ]
    )
    assert opciones == ["Ácidos", "Bases", "Estantes", "Nevera"]
    assert opciones_catalogo([]) == []
    assert opciones_catalogo([None, "", "  "]) == []


def test_opciones_catalogo_no_pliega_acentos_ni_inventa_equivalencias() -> None:
    # La identidad solo iguala espacios y mayúsculas; Ácidos y acidos son valores distintos.
    opciones = opciones_catalogo(["Ácidos", "acidos"])
    assert set(opciones) == {"Ácidos", "acidos"}
    assert len(opciones) == 2


def test_opciones_catalogo_usa_la_grafia_representativa_mas_frecuente() -> None:
    # RF-2: grafía representativa = la más frecuente; empate por orden de entrada.
    assert opciones_catalogo(["Nevera", "NEVERA", "nevera ", "nevera"]) == [
        "nevera"
    ]
    assert opciones_catalogo(["Nevera", "NEVERA", "nevera "]) == ["Nevera"]


def test_normalizacion_de_catalogo_conserva_la_coma_final() -> None:
    # La normalización de la spec 007 solo recorta y colapsa espacios.
    assert normalizar_valor_catalogo("  ml,  ") == "ml,"
    assert normalizar_valor_catalogo(" Nevera,  fría ") == "Nevera, fría"
    assert clave_valor_catalogo("ml,") == "ml,"
    assert clave_valor_catalogo("ml") == "ml"
    assert clave_valor_catalogo("ml,") != clave_valor_catalogo("ml")
    assert es_puro_unidad("Puro,") is False
    assert es_puro_unidad(" Puro ") is True


def test_clases_distinguen_valor_con_coma_final() -> None:
    definicion = definicion_catalogo("zona")
    assert definicion is not None
    registros = _registros_zona((1, "Nevera"), (2, "Nevera,"))
    clases = clases_catalogo(registros, definicion)
    assert set(clases) == {"nevera", "nevera,"}
    assert clases["nevera"].total == 1
    assert clases["nevera,"].total == 1


def test_evaluar_renombrado_a_coma_no_falla_y_actualiza() -> None:
    definicion = definicion_catalogo("zona")
    assert definicion is not None
    registros = _registros_zona((1, "Nevera"))
    resultado = evaluar_renombrado(registros, definicion, "Nevera", ",")
    assert resultado.estado == "actualizar"
    assert resultado.valor_origen == "Nevera"
    assert resultado.valor_nuevo == ","
    assert resultado.registros_afectados == 1
    assert resultado.ids_afectados == (1,)

    # «Nevera,» y «Nevera» son clases distintas: renombrar a la existente es duplicado.
    con_coma = _registros_zona((1, "Nevera"), (2, "Nevera,"))
    duplicado = evaluar_renombrado(con_coma, definicion, "Nevera", "Nevera,")
    assert duplicado.estado == "rechazado_duplicado"
    assert duplicado.mensaje
    assert "existe" in duplicado.mensaje.lower()


@pytest.mark.parametrize("texto", ["  Compuestos   orgánicos \t", "Frasco\u00a0de vidrio"])
def test_normalizar_valor_nuevo_recorta_y_colapsa_espacios(texto: str) -> None:
    assert "  " not in normalizar_valor_nuevo(texto)
    assert not normalizar_valor_nuevo(texto).startswith(" ")
    assert not normalizar_valor_nuevo(texto).endswith(" ")
    assert "\u00a0" not in normalizar_valor_nuevo(texto)


def test_normalizar_valor_nuevo_conserva_mayusculas_acentos_y_texto_libre() -> None:
    assert normalizar_valor_nuevo("  Corrosivo  ") == "Corrosivo"
    assert normalizar_valor_nuevo("  biología   celular ") == "biología celular"
    assert normalizar_valor_nuevo("Revista Cienfi") == "Revista Cienfi"


@pytest.mark.parametrize("texto", [None, "", "   ", "\t\n"])
def test_normalizar_valor_nuevo_rechaza_vacio_en_espanol(texto: object) -> None:
    with pytest.raises(ValueError) as error:
        normalizar_valor_nuevo(texto)
    mensaje = str(error.value)
    assert mensaje
    assert "vacío" in mensaje.lower() or "valor" in mensaje.lower()


def test_resolver_valor_usa_el_existente_sin_distinguir_mayusculas() -> None:
    opciones = ["Ácidos", "Nevera", "Frasco"]

    assert resolver_valor(opciones, "  ácidos  ") == "Ácidos"
    assert resolver_valor(opciones, "NEVERA") == "Nevera"
    assert resolver_valor(opciones, " frasco ") == "Frasco"


def test_resolver_valor_devuelve_nuevo_normalizado_sin_duplicar() -> None:
    opciones = ["Ácidos", "Nevera"]

    assert resolver_valor(opciones, "  Bases   fuertes ") == "Bases fuertes"
    # Sin plegado de acentos: «acido» no coincide con «Ácido».
    assert resolver_valor(["Ácido"], "acido") == "acido"


def test_resolver_valor_rechaza_valor_vacio() -> None:
    with pytest.raises(ValueError):
        resolver_valor(["Ácidos"], "   ")


def test_sugerencias_nfpa_y_presentes_se_combinan_sin_duplicar() -> None:
    assert SUGERENCIAS_NFPA == ("OX", "W", "SA")
    assert opciones_nfpa([]) == ["OX", "W", "SA"]
    assert opciones_nfpa(["Corrosivo", " OX ", "sa", "Corrosivo"]) == [
        "OX",
        "W",
        "SA",
        "Corrosivo",
    ]
    assert opciones_nfpa(["Irritante", "Corrosivo"]) == [
        "OX",
        "W",
        "SA",
        "Corrosivo",
        "Irritante",
    ]


def test_opciones_nfpa_conserva_valores_libres_sin_conversion() -> None:
    opciones = opciones_nfpa(["Corrosivo", "Tóxico"])
    assert "Corrosivo" in opciones
    assert "Tóxico" in opciones
    assert opciones.count("Corrosivo") == 1
    # La sugerencia sigue ofreciéndose aunque el valor presente use otro caso.
    assert opciones_nfpa(["ox", "ox", "OX "]) == ["OX", "W", "SA"]


# --- Metadatos, identidad y normalización de los 8 catálogos (RF-2, RF-3) ---


def test_ocho_catalogos_en_orden_fijo_con_metadatos_completos() -> None:
    assert tuple(definicion.clave for definicion in CATALOGOS) == (
        "zona",
        "ubicacion",
        "categoria_reactivo",
        "categoria_biblioteca",
        "recipiente",
        "nfpa_especifico",
        "unidad_cantidad",
        "unidad_concentracion",
    )
    assert [(d.etiqueta, d.tipo_registro, d.campo) for d in CATALOGOS] == [
        ("Zona", "reactivo", "zona"),
        ("Ubicación", "reactivo", "ubicacion"),
        ("Categoría de reactivos", "reactivo", "categoria"),
        ("Categoría de material bibliográfico", "bibliográfico", "categoria"),
        ("Recipiente", "reactivo", "recipiente"),
        ("Peligro específico", "reactivo", "nfpa_especifico"),
        ("Unidad de cantidad", "reactivo", "unidad"),
        ("Unidad de concentración", "reactivo", "concentracion_unidad"),
    ]
    biblioteca = definicion_catalogo("categoria_biblioteca")
    assert biblioteca is not None
    assert biblioteca.entidad_singular == "material bibliográfico"
    assert biblioteca.entidad_plural == "materiales bibliográficos"
    assert definicion_catalogo("zona").entidad_singular == "reactivo"  # type: ignore[union-attr]
    assert definicion_catalogo("zona").entidad_plural == "reactivos"  # type: ignore[union-attr]
    assert definicion_catalogo("inexistente") is None


def test_identidad_de_catalogo_normaliza_espacios_y_mayusculas_sin_plegar_tildes() -> None:
    assert normalizar_valor_catalogo("  Nevera   de  lab ") == "Nevera de lab"
    assert clave_valor_catalogo("  Nevera   de  lab ") == "nevera de lab"
    assert clave_valor_catalogo(None) is None
    assert clave_valor_catalogo("   ") is None
    # Tildes significativas: dos valores que solo difieren en la tilde son distintos.
    assert clave_valor_catalogo("Ácidos") != clave_valor_catalogo("Acidos")
    assert clave_valor_catalogo("Ácidos") == clave_valor_catalogo(" áCIDOS ")
    assert clave_clase("zona", "Nevera") == ("zona", "nevera")
    assert clave_clase("ubicacion", "Nevera") == ("ubicacion", "nevera")
    assert clave_clase("zona", "  ") is None
    assert clave_clase("zona", "Nevera") != clave_clase("ubicacion", "Nevera")


@pytest.mark.parametrize("texto", [None, "", "   ", "\t\n"])
def test_normalizar_valor_catalogo_rechaza_vacio_en_espanol(texto: object) -> None:
    with pytest.raises(ErrorCatalogo) as error:
        normalizar_valor_catalogo(texto)
    assert str(error.value)
    assert "vacío" in str(error.value).lower() or "valor" in str(error.value).lower()


@pytest.mark.parametrize("texto", ["Puro", " pUrO ", "PURO", "  puro  "])
def test_es_puro_unidad_sin_distinguir_mayusculas_ni_espacios(texto: object) -> None:
    assert es_puro_unidad(texto) is True


@pytest.mark.parametrize(
    "texto", [None, "", "   ", "Pura", "Puros", "Pu ro", "No Puro", 123]
)
def test_es_puro_unidad_falso_para_otros_textos(texto: object) -> None:
    assert es_puro_unidad(texto) is False


# --- Clases, grafía representativa, conteo y orden (RF-2, RF-3, RF-4) --------


def test_clases_y_valores_suman_variantes_con_representativa_mas_frecuente() -> None:
    definicion = definicion_catalogo("zona")
    assert definicion is not None
    registros = [
        {"id": 5, "zona": "nevera"},
        {"id": 1, "zona": "Nevera"},
        {"id": 3, "zona": "NEVERA"},
        {"id": 2, "zona": "Nevera "},
        {"id": 4, "zona": None},
        {"id": 6, "zona": "   "},
    ]

    clases = clases_catalogo(registros, definicion)
    assert list(clases) == ["nevera"]
    clase = clases["nevera"]
    assert clase.representativa == "Nevera"
    assert clase.total == 4
    assert clase.ids == (1, 2, 3, 5)
    assert dict(clase.variantes) == {"Nevera": 2, "NEVERA": 1, "nevera": 1}

    valores = valores_catalogo(registros, definicion)
    assert len(valores) == 1
    assert valores[0].definicion == definicion
    assert valores[0].clave == "nevera"
    assert valores[0].representativa == "Nevera"
    assert valores[0].total == 4
    assert valores[0].ids == (1, 2, 3, 5)


def test_representativa_en_empate_usa_el_id_mas_bajo_no_el_orden_de_entrada() -> None:
    definicion = definicion_catalogo("zona")
    assert definicion is not None
    registros = [
        {"id": 10, "zona": "Estantes"},
        {"id": 2, "zona": "estantes"},
        {"id": 7, "zona": "ESTANTES"},
    ]

    valores = valores_catalogo(registros, definicion)

    assert len(valores) == 1
    assert valores[0].representativa == "estantes"
    assert valores[0].total == 3
    assert valores[0].ids == (2, 7, 10)


def test_clases_admiten_registros_tipo_orm_por_atributos() -> None:
    definicion = definicion_catalogo("ubicacion")
    assert definicion is not None
    registros = [
        SimpleNamespace(id=2, ubicacion="Nevera 2"),
        SimpleNamespace(id=1, ubicacion="nevera 2"),
        SimpleNamespace(id=3, ubicacion="nevera 2"),
    ]
    valores = valores_catalogo(registros, definicion)
    assert len(valores) == 1
    assert valores[0].representativa == "nevera 2"
    assert valores[0].total == 3
    assert valores[0].ids == (1, 2, 3)


def test_tildes_distintas_son_clases_distintas() -> None:
    definicion = definicion_catalogo("zona")
    assert definicion is not None
    registros = [
        {"id": 1, "zona": "Mesón 3 central"},
        {"id": 2, "zona": "Meson 3 central"},
    ]

    valores = valores_catalogo(registros, definicion)

    assert len(valores) == 2
    assert {valor.clave for valor in valores} == {
        "mesón 3 central",
        "meson 3 central",
    }
    assert {valor.representativa for valor in valores} == {
        "Mesón 3 central",
        "Meson 3 central",
    }


def test_valores_catalogo_en_orden_alfabetico_spec_002() -> None:
    definicion = definicion_catalogo("zona")
    assert definicion is not None
    registros = [
        {"id": 1, "zona": "Nevera"},
        {"id": 2, "zona": "Estantes"},
        {"id": 3, "zona": "Ácidos"},
        {"id": 4, "zona": "Bases"},
        {"id": 5, "zona": "Arbol"},
        {"id": 6, "zona": "Árbol"},
    ]

    valores = valores_catalogo(registros, definicion)

    assert [valor.representativa for valor in valores] == [
        "Ácidos",
        "Arbol",
        "Árbol",
        "Bases",
        "Estantes",
        "Nevera",
    ]


def test_cada_catalogo_es_independiente_en_identidad_y_conteo() -> None:
    reactivo = {
        "id": 1,
        "zona": "Nevera",
        "ubicacion": "Nevera",
        "categoria": "Nevera",
        "recipiente": "Nevera",
        "nfpa_especifico": "Nevera",
        "unidad": "Nevera",
        "concentracion_unidad": "Nevera",
    }
    biblioteca = {"id": 2, "categoria": "Nevera"}

    claves_clase = set()
    for definicion in CATALOGOS:
        registros = (
            [biblioteca]
            if definicion.tipo_registro == "bibliográfico"
            else [reactivo]
        )
        valores = valores_catalogo(registros, definicion)
        assert len(valores) == 1
        assert valores[0].representativa == "Nevera"
        assert valores[0].total == 1
        claves_clase.add(clave_clase(definicion.clave, "Nevera"))

    assert len(claves_clase) == 8


def test_renombrar_no_considera_duplicado_un_valor_de_otro_catalogo() -> None:
    definicion_zona = definicion_catalogo("zona")
    definicion_ubicacion = definicion_catalogo("ubicacion")
    definicion_cantidad = definicion_catalogo("unidad_cantidad")
    definicion_concentracion = definicion_catalogo("unidad_concentracion")
    assert (
        definicion_zona is not None
        and definicion_ubicacion is not None
        and definicion_cantidad is not None
        and definicion_concentracion is not None
    )
    registros = [
        {
            "id": 1,
            "zona": "Nevera",
            "ubicacion": "Nevera 2",
            "unidad": "ml",
            "concentracion_unidad": "mL",
            "concentracion_valor": None,
        }
    ]

    resultado_zona = evaluar_renombrado(
        registros, definicion_zona, "Nevera", "Nevera 2"
    )
    assert resultado_zona.estado == "actualizar"
    assert resultado_zona.valor_nuevo == "Nevera 2"
    assert resultado_zona.ids_afectados == (1,)

    resultado_cantidad = evaluar_renombrado(
        registros, definicion_cantidad, "ml", "mL"
    )
    assert resultado_cantidad.estado == "actualizar"
    assert resultado_cantidad.valor_nuevo == "mL"

    resultado_concentracion = evaluar_renombrado(
        registros, definicion_concentracion, "mL", "ml"
    )
    assert resultado_concentracion.estado == "actualizar"
    assert resultado_concentracion.valor_nuevo == "ml"


# --- Evaluación pura de renombrado (RF-9, RF-10, RF-12, RF-13) --------------


def _registros_zona(*pares: tuple[int, str | None]) -> list[dict[str, object]]:
    return [{"id": identificador, "zona": zona} for identificador, zona in pares]


def test_evaluar_renombrado_inexistente_rechaza_sin_afectados() -> None:
    definicion = definicion_catalogo("zona")
    assert definicion is not None
    registros = _registros_zona((1, "Nevera"))
    copia = copy.deepcopy(registros)

    resultado = evaluar_renombrado(registros, definicion, "Conductos", "Otro")

    assert resultado.estado == "inexistente"
    assert resultado.mensaje
    assert "ya no existe" in resultado.mensaje.lower()
    assert resultado.valor_origen == "Conductos"
    assert resultado.valor_nuevo is None
    assert resultado.registros_afectados == 0
    assert resultado.ids_afectados == ()
    assert resultado.registros_puro == 0
    assert registros == copia


def test_evaluar_renombrado_rechaza_valor_nuevo_vacio() -> None:
    definicion = definicion_catalogo("zona")
    assert definicion is not None
    registros = _registros_zona((1, "Nevera"))

    for texto in ("   ", "", None):
        resultado = evaluar_renombrado(registros, definicion, "Nevera", texto)  # type: ignore[arg-type]
        assert resultado.estado == "rechazado_vacio"
        assert resultado.mensaje
        assert "vacío" in resultado.mensaje.lower() or "valor" in resultado.mensaje.lower()
        assert resultado.valor_origen == "Nevera"
        assert resultado.valor_nuevo is None
        assert resultado.registros_afectados == 0
        assert resultado.ids_afectados == ()


def test_evaluar_renombrado_rechaza_destino_ya_existente_en_mismo_catalogo() -> None:
    definicion = definicion_catalogo("zona")
    assert definicion is not None
    registros = _registros_zona((1, "Nevera"), (2, "Estantes"))

    resultado = evaluar_renombrado(
        registros, definicion, " nevera ", "  ESTANTES  "
    )

    assert resultado.estado == "rechazado_duplicado"
    assert resultado.mensaje
    assert "ya existe" in resultado.mensaje.lower()
    assert resultado.valor_origen == "Nevera"
    assert resultado.valor_nuevo == "ESTANTES"
    assert resultado.registros_afectados == 0
    assert resultado.ids_afectados == ()


def test_evaluar_renombrado_no_confunde_tildes_con_duplicado() -> None:
    definicion = definicion_catalogo("zona")
    assert definicion is not None
    registros = _registros_zona((1, "Nevera"), (2, "Mesón 3 central"))

    resultado = evaluar_renombrado(
        registros, definicion, "Nevera", "Meson 3 central"
    )

    assert resultado.estado == "actualizar"
    assert resultado.valor_nuevo == "Meson 3 central"
    assert resultado.ids_afectados == (1,)


def test_evaluar_renombrado_correccion_de_grafia_reasigna_y_actualiza() -> None:
    definicion = definicion_catalogo("zona")
    assert definicion is not None
    registros = _registros_zona((1, "nevera"), (2, "nevera"), (3, "Nevera"))

    resultado = evaluar_renombrado(registros, definicion, "Nevera", "Nevera")

    assert resultado.estado == "actualizar"
    assert resultado.mensaje is None
    assert resultado.valor_origen == "nevera"
    assert resultado.valor_nuevo == "Nevera"
    assert resultado.registros_afectados == 3
    assert resultado.ids_afectados == (1, 2, 3)


def test_evaluar_renombrado_misma_grafia_representativa_es_sin_cambio() -> None:
    definicion = definicion_catalogo("zona")
    assert definicion is not None
    registros = _registros_zona((1, "nevera"), (2, "nevera"), (3, "Nevera"))

    resultado = evaluar_renombrado(registros, definicion, "Nevera", "  nevera  ")

    assert resultado.estado == "sin_cambio"
    assert resultado.mensaje is None
    assert resultado.valor_origen == "nevera"
    assert resultado.valor_nuevo == "nevera"
    assert resultado.registros_afectados == 0
    assert resultado.ids_afectados == ()


def test_evaluar_renombrado_valor_nuevo_normaliza_y_afecta_toda_la_clase() -> None:
    definicion = definicion_catalogo("zona")
    assert definicion is not None
    registros = _registros_zona(
        (1, "Nevera"), (2, "Nevera"), (3, "nevera"), (4, "Otra")
    )

    resultado = evaluar_renombrado(
        registros, definicion, "Nevera", "  Frío   intenso "
    )

    assert resultado.estado == "actualizar"
    assert resultado.mensaje is None
    assert resultado.valor_origen == "Nevera"
    assert resultado.valor_nuevo == "Frío intenso"
    assert resultado.registros_afectados == 3
    assert resultado.ids_afectados == (1, 2, 3)


@pytest.mark.parametrize(
    "clave_catalogo, campo",
    [
        ("unidad_concentracion", "concentracion_unidad"),
        ("unidad_cantidad", "unidad"),
    ],
)
def test_evaluar_renombrado_rechaza_destino_puro_con_concentracion_numerica(
    clave_catalogo: str, campo: str
) -> None:
    definicion = definicion_catalogo(clave_catalogo)
    assert definicion is not None
    registros = [
        {"id": 1, campo: "M", "concentracion_valor": 0.5},
        {"id": 2, campo: "M", "concentracion_valor": None},
        {"id": 3, campo: "m", "concentracion_valor": 2.0},
    ]
    copia = copy.deepcopy(registros)

    resultado = evaluar_renombrado(registros, definicion, "M", "  pUrO ")

    assert resultado.estado == "rechazado_puro"
    assert resultado.mensaje
    assert "Puro" in resultado.mensaje
    assert "2" in resultado.mensaje
    assert "concentración" in resultado.mensaje.lower()
    assert "sin valor" in resultado.mensaje.lower()
    assert resultado.valor_origen == "M"
    assert resultado.valor_nuevo == "pUrO"
    assert resultado.registros_puro == 2
    assert resultado.ids_afectados == ()
    assert registros == copia


def test_evaluar_renombrado_a_puro_sin_concentracion_numerica_permite() -> None:
    definicion = definicion_catalogo("unidad_concentracion")
    assert definicion is not None
    registros = [
        {"id": 1, "concentracion_unidad": "M", "concentracion_valor": None},
        {"id": 2, "concentracion_unidad": "M", "concentracion_valor": None},
    ]

    resultado = evaluar_renombrado(registros, definicion, "M", "Puro")

    assert resultado.estado == "actualizar"
    assert resultado.valor_origen == "M"
    assert resultado.valor_nuevo == "Puro"
    assert resultado.registros_afectados == 2
    assert resultado.ids_afectados == (1, 2)
    assert resultado.registros_puro == 0


def test_evaluar_renombrado_a_puro_singular_en_mensaje() -> None:
    definicion = definicion_catalogo("unidad_cantidad")
    assert definicion is not None
    registros = [{"id": 1, "unidad": "g", "concentracion_valor": 3.0}]

    resultado = evaluar_renombrado(registros, definicion, "g", "Puro")

    assert resultado.estado == "rechazado_puro"
    assert resultado.registros_puro == 1
    assert resultado.mensaje
    assert "1 registro tiene" in resultado.mensaje
    assert "concentración numérica" in resultado.mensaje.lower()


def test_ciclo_inverso_de_puro_se_rechaza_al_volver_a_puro() -> None:
    definicion = definicion_catalogo("unidad_concentracion")
    assert definicion is not None
    registros = [
        {"id": 1, "concentracion_unidad": "Puro", "concentracion_valor": None},
        {"id": 2, "concentracion_unidad": "Puro", "concentracion_valor": None},
    ]

    salida = evaluar_renombrado(registros, definicion, "Puro", "Solución")
    assert salida.estado == "actualizar"
    assert salida.ids_afectados == (1, 2)

    # Tras editar la concentración de un registro, volver a «Puro» se rechaza.
    registros_editados = [
        {"id": 1, "concentracion_unidad": "Solución", "concentracion_valor": 2.5},
        {"id": 2, "concentracion_unidad": "Solución", "concentracion_valor": None},
    ]
    vuelta = evaluar_renombrado(
        registros_editados, definicion, "Solución", "Puro"
    )
    assert vuelta.estado == "rechazado_puro"
    assert vuelta.registros_puro == 1
    assert vuelta.mensaje
    assert "1 registro" in vuelta.mensaje


def test_evaluar_renombrado_puro_solo_aplica_a_catalogos_de_unidad() -> None:
    definicion = definicion_catalogo("recipiente")
    assert definicion is not None
    registros = [
        {"id": 1, "recipiente": "Frasco", "concentracion_valor": 2.5},
        {"id": 2, "recipiente": "Frasco", "concentracion_valor": None},
    ]

    resultado = evaluar_renombrado(registros, definicion, "Frasco", "Puro")

    assert resultado.estado == "actualizar"
    assert resultado.valor_nuevo == "Puro"
    assert resultado.ids_afectados == (1, 2)


# --- Zonas canónicas y etiqueta de coincidencia (RF-18, RF-19) --------------


def test_zonas_canonicas_por_identidad_sin_plegar_tildes() -> None:
    assert CANONICAS_ZONA == ("Estantes", "Nevera", "Mesón 3 central")
    assert posicion_zona_canonica("Estantes") == 0
    assert posicion_zona_canonica("  nevera ") == 1
    assert posicion_zona_canonica("NEVERA") == 1
    assert posicion_zona_canonica("Mesón 3 central") == 2
    assert posicion_zona_canonica("mesón 3 central") == 2
    assert posicion_zona_canonica("Meson 3 central") is None
    assert posicion_zona_canonica("Estante") is None
    assert posicion_zona_canonica(None) is None
    assert posicion_zona_canonica("   ") is None


def test_etiqueta_ubicacion_aplica_meson_solo_a_la_zona_canonica() -> None:
    assert (
        etiqueta_ubicacion("Mesón 3 central", "Mesón 3 central")
        == "Mesón 3 central (mesón)"
    )
    assert (
        etiqueta_ubicacion("mesón 3 central", "Mesón 3 central")
        == "Mesón 3 central (mesón)"
    )
    assert etiqueta_ubicacion("Nevera", "Nevera") == "Nevera (ubicación)"
    assert etiqueta_ubicacion("Estantes", "Estantes") == "Estantes (ubicación)"
    assert etiqueta_ubicacion("Almacén", "Almacén") == "Almacén (ubicación)"
    assert etiqueta_ubicacion("Nevera", "Nevera 2") == "Nevera 2"
    # Sin plegar tildes: «Meson 3 central» no es la zona canónica «Mesón 3 central».
    assert (
        etiqueta_ubicacion("Meson 3 central", "Meson 3 central")
        == "Meson 3 central (ubicación)"
    )
    assert etiqueta_ubicacion("Nevera", "  nevera  ") == "nevera (ubicación)"


# --- Pureza y componente aislado --------------------------------------------


def test_catalogos_es_puro_y_no_importa_interfaz_ni_bd() -> None:
    fuente = Path(inspect.getfile(catalogos)).read_text(encoding="utf-8")
    assert "clave_orden" in fuente
    assert "clave_valor_catalogo" in fuente
    assert "casefold" in fuente
    for prohibido in (
        "import reflex",
        "from reflex",
        "sqlalchemy",
        "inventario_ibe.models",
        "inventario_ibe.db",
        "inventario_ibe.estado",
        "openpyxl",
    ):
        assert prohibido not in fuente
    arbol = ast.parse(fuente)
    for nodo in ast.walk(arbol):
        if isinstance(nodo, ast.ImportFrom) and nodo.module:
            assert not nodo.module.startswith(("reflex", "sqlalchemy", "openpyxl"))


def test_componente_extensible_select_es_aislado_tokenizado_y_accesible() -> None:
    assert COMPONENTE.is_file()
    fuente = COMPONENTE.read_text(encoding="utf-8")
    for fragmento in (
        "+ Agregar nuevo…",
        "var(--tema-",
        "aria-label",
        'role="alert"',
        "focus-visible",
        "2.75rem",
        "var(--tema-altura-control-escritorio, 36px)",
        "Agregar",
    ):
        assert fragmento in fuente, f"Falta {fragmento!r} en extensible_select.py"
    arbol = ast.parse(fuente)
    for nodo in ast.walk(arbol):
        if isinstance(nodo, ast.ImportFrom) and nodo.module:
            assert not nodo.module.startswith("inventario_ibe"), (
                f"extensible_select.py no debe importar {nodo.module}"
            )
        elif isinstance(nodo, ast.Import):
            for alias in nodo.names:
                assert not alias.name.startswith("inventario_ibe"), (
                    f"extensible_select.py no debe importar {alias.name}"
                )
