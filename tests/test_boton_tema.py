"""Pruebas puras y de inspección del botón de tema sol/luna y layout (T5).

No renderizan la aplicación: inspeccionan el código fuente y las funciones
puras del módulo de tema.
"""

from __future__ import annotations

import ast
import inspect
import re
from pathlib import Path

from inventario_ibe.components import boton_tema as modulo
from inventario_ibe.components.boton_tema import boton_tema

RAIZ = Path(__file__).resolve().parents[1]
COMPONENTES = RAIZ / "inventario_ibe" / "components"
ARCHIVO_BOTON = COMPONENTES / "boton_tema.py"
ARCHIVO_LAYOUT = COMPONENTES / "layout.py"
ARCHIVO_MARCA = COMPONENTES / "marca.py"
ARCHIVO_INIT = COMPONENTES / "__init__.py"
ARCHIVO_SELECTOR_ANTIGUO = COMPONENTES / "selector_tema.py"


def _fuente(ruta: Path) -> str:
    return ruta.read_text(encoding="utf-8")


def _llamadas_en(fuente: str, funcion: str) -> list[str]:
    arbol = ast.parse(fuente)
    for nodo in arbol.body:
        if isinstance(nodo, ast.FunctionDef) and nodo.name == funcion:
            return [
                sub.func.id
                for sub in ast.walk(nodo)
                if isinstance(sub, ast.Call) and isinstance(sub.func, ast.Name)
            ]
    raise AssertionError(f"No se encontró {funcion}")


def test_api_publica_de_boton_tema() -> None:
    parametros = inspect.signature(boton_tema).parameters
    assert "id_prefijo" in parametros
    assert parametros["id_prefijo"].kind is inspect.Parameter.KEYWORD_ONLY
    assert parametros["id_prefijo"].default == "boton-tema"


def test_boton_tema_usa_funciones_puras_del_tema() -> None:
    fuente = _fuente(ARCHIVO_BOTON)
    assert "tema.texto_boton_tema(" in fuente
    assert "tema.icono_boton_tema(" in fuente
    assert callable(modulo.boton_tema)


def test_boton_tema_alterna_binario_con_set_color_mode() -> None:
    fuente = _fuente(ARCHIVO_BOTON)
    assert "from reflex_base.style import set_color_mode" in fuente
    assert (
        'set_color_mode(rx.cond(rx.color_mode == "dark", "light", "dark"))'
        in fuente
    )
    assert '"system"' not in fuente
    assert "system" not in fuente
    assert "reload" not in fuente
    assert "window.location" not in fuente


def test_boton_tema_iconos_sol_luna_y_atributos_accesibles() -> None:
    fuente = _fuente(ARCHIVO_BOTON)
    for fragmento in (
        'rx.icon("sun"',
        'rx.icon("moon"',
        "aria-hidden",
        "aria-label",
        '"title"',
        "data-modo",
        "aria-hidden",
        "type=\"button\"",
        "on_click",
        "focus-visible",
        "var(--tema-anillo-foco",
        "var(--tema-radio-control",
        "var(--tema-altura-control-escritorio",
        "var(--tema-altura-control-movil",
        "var(--tema-superficie",
        "var(--tema-borde-fuerte",
        "var(--tema-texto-principal",
    ):
        assert fragmento in fuente, f"Falta {fragmento!r} en boton_tema.py"


def test_boton_tema_transicion_250_300ms_y_reduced_motion() -> None:
    fuente = _fuente(ARCHIVO_BOTON)
    tiempos = [int(valor) for valor in re.findall(r"(\d+)ms", fuente)]
    assert any(250 <= tiempo <= 300 for tiempo in tiempos), (
        f"No hay transición de 250–300 ms en boton_tema.py: {tiempos}"
    )
    for propiedad in ("rotate(", "scale(", "opacity", "transition"):
        assert propiedad in fuente
    assert "prefers-reduced-motion: reduce" in fuente
    bloque_reducido = fuente.split("prefers-reduced-motion: reduce", 1)[1]
    assert "transition: none" in bloque_reducido
    # Altura visual 44 px en móvil aunque el estilo inline fije 36 px en escritorio.
    assert "var(--tema-altura-control-movil, 44px) !important" in fuente
    # Los iconos permanecen apilados sin desplazar ni redimensionar el botón.
    assert "position: absolute" in fuente
    assert "data-modo" in fuente


def test_boton_tema_tamano_uniforme_36_44_y_una_instancia_por_ancho() -> None:
    fuente_layout = _fuente(ARCHIVO_LAYOUT)
    assert "selector_tema" not in fuente_layout
    assert "from inventario_ibe.components.boton_tema import boton_tema" in fuente_layout
    assert "barra_lateral" in fuente_layout
    assert _llamadas_en(fuente_layout, "barra_lateral").count("boton_tema") == 1
    assert _llamadas_en(fuente_layout, "drawer_movil").count("boton_tema") == 1
    assert _llamadas_en(fuente_layout, "barra_superior_movil").count("boton_tema") == 0
    assert _llamadas_en(fuente_layout, "barra_superior_movil").count("selector_tema") == 0
    assert "selector-tema" not in fuente_layout


def test_layout_pie_fila_chip_y_boton_con_subtitulo_debajo() -> None:
    fuente = _fuente(ARCHIVO_LAYOUT)
    assert fuente.count("layout-pie-fila") >= 2
    sidebar = fuente.split("def barra_lateral(", 1)[1].split(
        "def barra_superior_movil(", 1
    )[0]
    drawer = fuente.split("def drawer_movil(", 1)[1].split(
        "def estructura_consulta(", 1
    )[0]
    for bloque in (sidebar, drawer):
        assert "layout-pie-fila" in bloque
        assert "perfil_responsable(" in bloque
        assert "boton_tema(" in bloque
        assert bloque.index("layout-pie-fila") < bloque.index(
            "SUBTITULO_INSTITUCIONAL"
        )
        assert "flex_direction\": \"row\"" in bloque or "flex-direction: row" in bloque


def test_logos_48px_escritorio_object_fit_y_escala_movil() -> None:
    fuente = _fuente(ARCHIVO_LAYOUT)
    assert 'ALTO_LOGO = "48px"' in fuente
    assert "alto=ALTO_LOGO" in fuente
    assert "ancho=ALTO_LOGO" in fuente
    assert 'class_name="layout-logo"' in fuente
    assert ".layout-logo img" in fuente
    marca = _fuente(ARCHIVO_MARCA)
    assert '"object_fit": "contain"' in marca
    assert "var(--tema-" in marca
    # La escala móvil reduce proporcionalmente el alto sin desbordar.
    assert "max-width: 100%" in fuente
    assert "height: var(--tema-espaciado-32, 32px) !important" in fuente
    assert "width: auto !important" in fuente


def test_barra_superior_movil_ya_no_muestra_tema() -> None:
    fuente = _fuente(ARCHIVO_LAYOUT)
    barra = fuente.split("def barra_superior_movil(", 1)[1].split(
        "def drawer_movil(", 1
    )[0]
    assert "selector_tema" not in barra
    assert "boton_tema" not in barra
    assert "Menú" in barra


def test_selector_tema_eliminado_y_fuera_de_exportaciones() -> None:
    assert not ARCHIVO_SELECTOR_ANTIGUO.exists()
    init = _fuente(ARCHIVO_INIT)
    assert "selector_tema" not in init
    assert "ESTILOS_SELECTOR_TEMA" not in init
    assert "fijar_modo" not in init


def test_boton_tema_no_contiene_sistema_ni_selector_antiguo() -> None:
    fuente = _fuente(ARCHIVO_BOTON)
    for prohibido in ("selector_tema", "selector-tema", "Claro", "Oscuro", "Sistema"):
        assert prohibido not in fuente, f"No debe quedar {prohibido!r}"
