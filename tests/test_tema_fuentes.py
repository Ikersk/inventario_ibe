"""Pruebas puras de fuentes self-hosted y `fuentes_css()` (RF-4, RNF-1).

No importan `reflex` ni renderizan componentes: leen el módulo puro
`inventario_ibe.tema`, los archivos `woff2` de `assets/fonts/`, el punto de
entrada y `pyproject.toml`.
"""

from __future__ import annotations

import ast
import tomllib
from pathlib import Path

from inventario_ibe import tema

RAIZ = Path(__file__).resolve().parent.parent
CARPETA_FUENTES = RAIZ / "assets" / "fonts"
ARCHIVO_ENTRADA = RAIZ / "inventario_ibe" / "inventario_ibe.py"
PYPROJECT = RAIZ / "pyproject.toml"

ARCHIVOS_ESPERADOS = {
    "inter-400.woff2",
    "inter-500.woff2",
    "inter-600.woff2",
    "jetbrains-mono-400.woff2",
}

TAMANO_MAXIMO_TOTAL = 200 * 1024


def test_existen_exactamente_cuatro_woff2_en_assets_fonts() -> None:
    assert CARPETA_FUENTES.is_dir()
    archivos = sorted(p for p in CARPETA_FUENTES.iterdir() if p.is_file())
    assert {p.name for p in archivos} == ARCHIVOS_ESPERADOS
    assert len(archivos) == 4


def test_woff2_validos_y_suma_total_menor_a_200_kb() -> None:
    total = 0
    for nombre in sorted(ARCHIVOS_ESPERADOS):
        ruta = CARPETA_FUENTES / nombre
        contenido = ruta.read_bytes()
        assert contenido[:4] == b"wOF2", f"{nombre} no tiene cabecera woff2"
        assert len(contenido) > 1024, f"{nombre} parece vacío o inválido"
        total += len(contenido)
    assert total <= TAMANO_MAXIMO_TOTAL, (
        f"Las cuatro fuentes pesan {total} bytes (máximo {TAMANO_MAXIMO_TOTAL})"
    )


def test_fuentes_css_genera_cuatro_font_face_con_swap_y_rutas_locales() -> None:
    css = tema.fuentes_css()
    assert css == tema.fuentes_css()
    assert css.count("@font-face") == 4
    assert css.count("font-display: swap") == 4
    assert css.count('format("woff2")') == 4
    assert css.count("font-display: swap") == css.count("src:")
    assert "http://" not in css
    assert "https://" not in css
    assert "googleapis" not in css
    assert "gstatic" not in css
    for nombre in sorted(ARCHIVOS_ESPERADOS):
        assert f'url("/fonts/{nombre}")' in css
    assert css.count('font-family: "Inter"') == 3
    assert css.count('font-family: "JetBrains Mono"') == 1
    for peso in ("font-weight: 400", "font-weight: 500", "font-weight: 600"):
        assert peso in css


def test_pilas_tipograficas_empiezan_por_la_fuente_y_tienen_respaldo() -> None:
    assert tema.PILA_SANS.split(",")[0].strip() == "Inter"
    assert "system-ui" in tema.PILA_SANS
    assert "sans-serif" in tema.PILA_SANS
    assert tema.PILA_MONO.split(",")[0].strip().strip('"') == "JetBrains Mono"
    assert "ui-monospace" in tema.PILA_MONO
    assert "monospace" in tema.PILA_MONO


def test_fuentes_css_es_puro_sin_import_rx_ni_lectura_de_archivos() -> None:
    arbol = ast.parse((RAIZ / "inventario_ibe" / "tema.py").read_text(encoding="utf-8"))
    for nodo in ast.walk(arbol):
        if isinstance(nodo, ast.Import):
            for alias in nodo.names:
                assert not alias.name.startswith(("reflex", "rx"))
        elif isinstance(nodo, ast.ImportFrom):
            assert not (nodo.module or "").startswith(("reflex", "rx"))
        elif isinstance(nodo, ast.Call) and isinstance(nodo.func, ast.Name):
            assert nodo.func.id != "open"


def test_inventario_ibe_incluye_fuentes_css_en_el_head() -> None:
    codigo = ARCHIVO_ENTRADA.read_text(encoding="utf-8")
    assert "tema.fuentes_css()" in codigo
    inicio = codigo.index("head_components=")
    fin = codigo.index("]", inicio) + 1
    bloque_head = codigo[inicio:fin]
    assert "tema.fuentes_css()" in bloque_head
    assert "tema.variables_css()" in bloque_head
    assert "tema.script_tema_inicial()" in bloque_head


def test_pyproject_sigue_intacto_sin_dependencias_nuevas() -> None:
    datos = tomllib.loads(PYPROJECT.read_text(encoding="utf-8"))
    assert datos["project"]["dependencies"] == [
        "openpyxl>=3.1.5",
        "pandas>=3.1.2",
        "reflex>=0.12.0",
        "sqlalchemy>=2.0",
    ]
    assert datos["dependency-groups"]["dev"] == ["pytest>=9.2.0"]
    texto = PYPROJECT.read_text(encoding="utf-8").lower()
    for prohibido in ("fonttools", "googlefonts", "google-fonts", "woff"):
        assert prohibido not in texto
