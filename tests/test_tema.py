"""Pruebas puras del módulo de tema (RF-2, RF-3, RF-5, RF-7 a RF-10, RF-21, RF-24).

No importan `reflex`, la base de datos ni la aplicación: solo el módulo puro
`inventario_ibe.tema`.
"""

from __future__ import annotations

import ast
from pathlib import Path

import pytest

from inventario_ibe import tema

RAIZ = Path(__file__).resolve().parent.parent
ARCHIVO_TEMA = RAIZ / "inventario_ibe" / "tema.py"

TOKENS_CERRADOS = (
    "fondo_pagina",
    "superficie",
    "superficie_alterna",
    "superficie_tarjeta",
    "superficie_hover",
    "texto_principal",
    "texto_secundario",
    "texto_atenuado",
    "borde",
    "borde_fuerte",
    "acento",
    "acento_fuerte",
    "acento_suave",
    "texto_sobre_acento",
    "anillo_foco",
    "deshabilitado_fondo",
    "deshabilitado_texto",
    "deshabilitado_borde",
    "overlay",
    "estado_vacio_fondo",
    "estado_vacio_borde",
    "estado_vacio_texto",
    "estado_error_fondo",
    "estado_error_borde",
    "estado_error_texto",
    "portal_fondo",
    "nfpa_ausente_fondo",
    "nfpa_ausente_texto",
    "nfpa_ausente_borde",
    "alerta_ambar_fondo",
    "alerta_ambar_texto",
    "alerta_ambar_borde",
    "alerta_rojo_fondo",
    "alerta_rojo_texto",
    "alerta_rojo_borde",
)

VARIABLES_TOKENS = tuple(f"--tema-{nombre.replace('_', '-')}" for nombre in TOKENS_CERRADOS)


def _bloque_css(css: str, selector: str) -> str:
    """Devuelve el contenido entre llaves del bloque `selector { ... }`."""
    inicio = css.index(f"{selector} {{")
    inicio = css.index("{", inicio) + 1
    fin = css.index("}", inicio)
    return css[inicio:fin]


def _variables_de_bloque(bloque: str) -> dict[str, str]:
    variables: dict[str, str] = {}
    for linea in bloque.splitlines():
        linea = linea.strip().rstrip(";")
        if not linea.startswith("--"):
            continue
        nombre, valor = linea.split(":", 1)
        variables[nombre.strip()] = valor.strip()
    return variables


def test_modulo_no_importa_reflex_ni_toca_bd_ni_archivos() -> None:
    arbol = ast.parse(ARCHIVO_TEMA.read_text(encoding="utf-8"))
    modulos_importados: set[str] = set()
    for nodo in ast.walk(arbol):
        if isinstance(nodo, ast.Import):
            for alias in nodo.names:
                modulos_importados.add(alias.name.split(".")[0])
        elif isinstance(nodo, ast.ImportFrom):
            if nodo.module:
                modulos_importados.add(nodo.module.split(".")[0])
    assert not (modulos_importados & {"reflex", "rx", "sqlite3", "sqlalchemy"})
    assert "inventario_ibe" not in modulos_importados
    llamadas_prohibidas = {
        "open",
        "connect",
    }
    for nodo in ast.walk(arbol):
        if isinstance(nodo, ast.Call) and isinstance(nodo.func, ast.Name):
            assert nodo.func.id not in llamadas_prohibidas


def test_estados_y_etiquetas_de_tema() -> None:
    assert tema.ESTADOS_TEMA == ("light", "dark", "system")
    assert tema.PREFERENCIA_POR_DEFECTO == "system"
    assert tema.CLAVE_ALMACENAMIENTO_TEMA == "theme"
    assert tema.ETIQUETAS_TEMA == {
        "light": "Claro",
        "dark": "Oscuro",
        "system": "Sistema",
    }
    assert tema.etiqueta_tema("light") == "Claro"
    assert tema.etiqueta_tema("dark") == "Oscuro"
    assert tema.etiqueta_tema("system") == "Sistema"
    assert tema.etiqueta_tema("desconocido") == "Sistema"
    assert tema.etiqueta_tema(None) == "Sistema"


@pytest.mark.parametrize("valor", ["light", "dark", "system"])
def test_normalizar_preferencia_acepta_los_tres_estados(valor: str) -> None:
    assert tema.normalizar_preferencia(valor) == valor


@pytest.mark.parametrize(
    "valor",
    [
        None,
        "",
        "   ",
        "Light",
        "DARK",
        "SYSTEM",
        " light ",
        "automatico",
        "oscuro",
        0,
        1,
        True,
        False,
        [],
        {},
    ],
)
def test_normalizar_preferencia_invalida_ausente_o_tipo_inesperado_es_system(
    valor: object,
) -> None:
    assert tema.normalizar_preferencia(valor) == "system"


@pytest.mark.parametrize("prefiere_oscuro", [True, False, None])
def test_resolver_modo_seleccion_explicita_ignora_preferencia_del_sistema(
    prefiere_oscuro: bool | None,
) -> None:
    assert tema.resolver_modo("light", prefiere_oscuro) == "light"
    assert tema.resolver_modo("dark", prefiere_oscuro) == "dark"


@pytest.mark.parametrize(
    ("prefiere_oscuro", "esperado"),
    [(True, "dark"), (False, "light"), (None, "light")],
)
def test_resolver_modo_system_sigue_preferencia_del_sistema_con_claro_por_defecto(
    prefiere_oscuro: bool | None, esperado: str
) -> None:
    assert tema.resolver_modo("system", prefiere_oscuro) == esperado


@pytest.mark.parametrize(
    ("preferencia", "prefiere_oscuro", "esperado"),
    [
        (None, True, "dark"),
        (None, False, "light"),
        ("", True, "dark"),
        ("invalida", True, "dark"),
        ("invalida", False, "light"),
        ("invalida", None, "light"),
        (123, True, "dark"),
    ],
)
def test_resolver_modo_normaliza_preferencia_invalida_como_system(
    preferencia: object, prefiere_oscuro: bool | None, esperado: str
) -> None:
    assert tema.resolver_modo(preferencia, prefiere_oscuro) == esperado


def test_lista_cerrada_de_29_tokens_en_ambas_paletas() -> None:
    assert len(TOKENS_CERRADOS) == 35
    assert len(tema.TOKENS_TEMA) == 35
    assert "placa_logos_fondo" not in tema.TOKENS_TEMA
    assert "placa_logos_fondo" not in tema.PALETA_CLARA
    assert "placa_logos_fondo" not in tema.PALETA_OSCURA
    assert "superficie_tarjeta" in tema.PALETA_CLARA
    assert "superficie_tarjeta" in tema.PALETA_OSCURA
    assert tema.TOKENS_TEMA == TOKENS_CERRADOS
    assert tuple(tema.PALETA_CLARA.keys()) == TOKENS_CERRADOS
    assert tuple(tema.PALETA_OSCURA.keys()) == TOKENS_CERRADOS
    for token in TOKENS_CERRADOS:
        assert tema.PALETA_CLARA[token].strip()
        assert tema.PALETA_OSCURA[token].strip()
        assert tema.PALETA_CLARA[token] != tema.PALETA_OSCURA[token], token


def test_paleta_oscura_es_slate_y_paleta_clara_conserva_valores_propuestos() -> None:
    assert tema.PALETA_CLARA["fondo_pagina"] == "#F3F4F6"
    assert tema.PALETA_CLARA["superficie"] == "#FFFFFF"
    assert tema.PALETA_CLARA["acento"] == "#1D4ED8"
    assert tema.PALETA_OSCURA["fondo_pagina"] == "#0F172A"
    assert tema.PALETA_OSCURA["superficie"] == "#1E293B"
    assert tema.PALETA_OSCURA["acento"] == "#60A5FA"
    assert tema.PALETA_OSCURA["texto_principal"] == "#F8FAFC"
    assert tema.PALETA_OSCURA["texto_sobre_acento"] == "#0B1220"
    assert tema.PALETA_CLARA["superficie_tarjeta"] == "#FFFFFF"
    assert tema.PALETA_OSCURA["superficie_tarjeta"] == "#243347"


@pytest.mark.parametrize("modo", ["light", "dark"])
def test_tokens_de_devuelve_copia_con_todos_los_tokens(modo: str) -> None:
    tokens = tema.tokens_de(modo)
    esperado = tema.PALETA_CLARA if modo == "light" else tema.PALETA_OSCURA
    assert tokens == esperado
    tokens["fondo_pagina"] = "#000000"
    assert esperado["fondo_pagina"] != "#000000"


@pytest.mark.parametrize("modo", ["system", "", "claro", "oscuro", None, "DARK"])
def test_tokens_de_modo_invalido_falla(modo: object) -> None:
    with pytest.raises(ValueError):
        tema.tokens_de(modo)  # type: ignore[arg-type]


def test_colores_nfpa_fijos_y_neutros_de_ausencia() -> None:
    assert set(tema.COLORES_NFPA) == {
        "salud",
        "inflamabilidad",
        "reactividad",
        "especifico",
    }
    assert tema.COLORES_NFPA == {
        "salud": {"fondo": "#1D4ED8", "texto": "#FFFFFF", "borde": "#6B7280"},
        "inflamabilidad": {
            "fondo": "#B91C1C",
            "texto": "#FFFFFF",
            "borde": "#6B7280",
        },
        "reactividad": {
            "fondo": "#FACC15",
            "texto": "#111827",
            "borde": "#6B7280",
        },
        "especifico": {
            "fondo": "#FFFFFF",
            "texto": "#111827",
            "borde": "#6B7280",
        },
    }
    assert "nfpa_ausente_fondo" in tema.TOKENS_TEMA
    assert "nfpa_ausente_texto" in tema.TOKENS_TEMA
    assert "nfpa_ausente_borde" in tema.TOKENS_TEMA


def test_nombre_variable_y_var_css() -> None:
    assert tema.nombre_variable("fondo_pagina") == "--tema-fondo-pagina"
    assert tema.nombre_variable("nfpa_ausente_borde") == "--tema-nfpa-ausente-borde"
    assert tema.var_css("fondo_pagina") == "var(--tema-fondo-pagina)"
    assert (
        tema.var_css("acento", "#1D4ED8")
        == "var(--tema-acento, #1D4ED8)"
    )
    with pytest.raises(ValueError):
        tema.nombre_variable("no_existe")
    with pytest.raises(ValueError):
        tema.var_css("no_existe")


def test_variables_css_tiene_root_y_html_dark_con_todos_los_tokens() -> None:
    css = tema.variables_css()
    assert css == tema.variables_css()
    assert css.count("{") == css.count("}") == 2
    assert ":root {" in css
    assert "html.dark {" in css

    claro = _variables_de_bloque(_bloque_css(css, ":root"))
    oscuro = _variables_de_bloque(_bloque_css(css, "html.dark"))

    for token, variable in zip(TOKENS_CERRADOS, VARIABLES_TOKENS, strict=True):
        assert claro[variable] == tema.PALETA_CLARA[token]
        assert oscuro[variable] == tema.PALETA_OSCURA[token]


def test_variables_css_incluye_nfpa_fijo_solo_en_root() -> None:
    css = tema.variables_css()
    claro = _variables_de_bloque(_bloque_css(css, ":root"))
    oscuro = _variables_de_bloque(_bloque_css(css, "html.dark"))

    for grupo, valores in tema.COLORES_NFPA.items():
        for rol in ("fondo", "texto", "borde"):
            variable = f"--nfpa-{grupo}-{rol}"
            assert claro[variable] == valores[rol]
            assert variable not in oscuro

    assert "color-scheme: light;" in _bloque_css(css, ":root")
    assert "color-scheme: dark;" in _bloque_css(css, "html.dark")


def test_script_tema_inicial_valida_clave_y_valores() -> None:
    script = tema.script_tema_inicial()
    assert script == tema.script_tema_inicial()
    assert tema.CLAVE_ALMACENAMIENTO_TEMA in script
    assert '"theme"' in script
    assert "localStorage" in script
    assert "getItem" in script
    assert "setItem" in script
    for valor in ("light", "dark", "system"):
        assert f'"{valor}"' in script
    assert "prefers-color-scheme: dark" in script
    assert "matchMedia" in script
    assert "classList" in script
    assert '"dark"' in script
    assert '"light"' in script
    assert "colorScheme" in script
    assert "try" in script
    assert "catch" in script
    assert "document.documentElement" in script
    assert "console.error" not in script
    assert "console.warn" not in script


def test_script_tema_inicial_define_valor_por_defecto_system_y_claro() -> None:
    script = tema.script_tema_inicial()
    assert 'var preferencia = "system"' in script
    assert "preferencia = \"system\"" in script
    assert "prefiereOscuro ? \"dark\" : \"light\"" in script
    assert 'raiz.classList.remove("light", "dark")' in script
    assert 'raiz.classList.add(modo)' in script


def test_script_tema_inicial_retira_clase_invalida_dejada_por_precarga() -> None:
    script = tema.script_tema_inicial()
    assert "claseInvalida" in script
    assert "raiz.classList.remove(claseInvalida)" in script
    assert "!/\\s/.test(claseInvalida)" in script
    assert "console.error" not in script


def test_script_tema_inicial_protege_escritura_de_localstorage() -> None:
    script = tema.script_tema_inicial()
    assert "window.Storage" in script
    assert "window.Storage.prototype" in script
    assert "protoAlmacen.setItem" in script
    assert "!protoAlmacen.setItem.__temaSeguro" in script
    assert "setItemOriginal.apply(this, arguments)" in script
    assert "setItemSeguro.__temaSeguro = true" in script
    assert "protoAlmacen.setItem = setItemSeguro" in script
    assert 'window.localStorage.setItem(clave, "system")' in script
    assert "preferencia = \"system\"" in script
    assert "console.error" not in script
    assert "console.warn" not in script


def test_script_tema_inicial_enmascara_lectura_invalida_ante_fallo_escritura() -> None:
    script = tema.script_tema_inicial()
    assert "window.Storage.prototype" in script
    assert "protoLectura.getItem" in script
    assert "!protoLectura.getItem.__temaSeguro" in script
    assert "getItemOriginal.apply(this, arguments)" in script
    assert "return null;" in script
    assert 'claveConsulta === "theme"' in script
    assert 'return "system"' in script
    assert "getItemSeguro.__temaSeguro = true" in script
    assert "protoLectura.getItem = getItemSeguro" in script
    assert "console.error" not in script
    assert "console.warn" not in script


def test_razon_contraste_y_cumple_contraste() -> None:
    assert tema.razon_contraste("#000000", "#FFFFFF") == pytest.approx(21.0, abs=0.01)
    assert tema.razon_contraste("#FFFFFF", "#000000") == pytest.approx(21.0, abs=0.01)
    assert tema.razon_contraste("#FFFFFF", "#FFFFFF") == pytest.approx(1.0, abs=0.001)
    assert tema.razon_contraste("#fff", "#000") == pytest.approx(21.0, abs=0.01)
    assert tema.razon_contraste("rgb(255, 255, 255)", "rgb(0, 0, 0)") == pytest.approx(
        21.0, abs=0.01
    )
    assert tema.razon_contraste(
        "rgba(17, 24, 39, 0.45)", "#FFFFFF"
    ) == pytest.approx(tema.razon_contraste("#111827", "#FFFFFF"))
    assert tema.cumple_contraste("#000000", "#FFFFFF")
    assert tema.cumple_contraste("#FFFFFF", "#FFFFFF", minimo=1.0)
    assert not tema.cumple_contraste("#FFFFFF", "#FFFFFF", minimo=1.1)
    with pytest.raises(ValueError):
        tema.razon_contraste("#GGGGGG", "#FFFFFF")
    with pytest.raises(ValueError):
        tema.razon_contraste("no-es-color", "#FFFFFF")
