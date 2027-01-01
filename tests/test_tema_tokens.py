"""Pruebas estáticas de tokens de tema, tokenización y aislamiento (RF-19, RF-21, RF-23, RNF-6).

No importan `reflex` ni componentes/páginas de la aplicación: leen el código
fuente con `ast` y el módulo puro `inventario_ibe.tema`. Evitan falsos positivos
ignorando docstrings y permitiendo los colores de reserva dentro de
`var(..., reserva)` y los colores fijos NFPA declarados con variables CSS.
"""

from __future__ import annotations

import ast
import re
from pathlib import Path

from inventario_ibe import tema

RAIZ = Path(__file__).resolve().parent.parent
COMPONENTES = RAIZ / "inventario_ibe" / "components"
PAGINAS = RAIZ / "inventario_ibe" / "paginas"
ARCHIVO_TEMA = RAIZ / "inventario_ibe" / "tema.py"

REUTILIZABLES = (
    "marca.py",
    "nfpa_badge.py",
    "data_table_shell.py",
    "historial.py",
    "extensible_select.py",
    "dialogo_confirmacion.py",
    "alerta_stock.py",
)
APLICACION = (
    "layout.py",
    "kpi.py",
    "filtros.py",
    "ficha_detalle.py",
    "boton_tema.py",
    "perfil_responsable.py",
)

_RE_COLOR_LITERAL = re.compile(
    r"#[0-9a-fA-F]{3,8}\b|(?<![A-Za-z0-9_-])(?:rgba?|hsla?)\s*\(",
    re.IGNORECASE,
)


def _docstrings(arbol: ast.AST) -> set[int]:
    ids: set[int] = set()
    for nodo in ast.walk(arbol):
        if isinstance(
            nodo, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)
        ):
            cuerpo = getattr(nodo, "body", [])
            if (
                cuerpo
                and isinstance(cuerpo[0], ast.Expr)
                and isinstance(cuerpo[0].value, ast.Constant)
                and isinstance(cuerpo[0].value.value, str)
            ):
                ids.add(id(cuerpo[0].value))
    return ids


def _literales_codigo(ruta: Path) -> list[str]:
    """Literales de texto del código, excluyendo docstrings."""
    arbol = ast.parse(ruta.read_text(encoding="utf-8"), filename=str(ruta))
    ignorar = _docstrings(arbol)
    literales: list[str] = []
    for nodo in ast.walk(arbol):
        if (
            isinstance(nodo, ast.Constant)
            and isinstance(nodo.value, str)
            and id(nodo) not in ignorar
        ):
            literales.append(nodo.value)
    return literales


def _quitar_contenido_var(texto: str) -> str:
    """Elimina `var(...)` con paréntesis balanceados de un texto CSS/código."""
    resultado: list[str] = []
    indice = 0
    while indice < len(texto):
        if texto[indice : indice + 4].lower() == "var(":
            profundidad = 1
            indice += 4
            while indice < len(texto) and profundidad:
                caracter = texto[indice]
                if caracter == "(":
                    profundidad += 1
                elif caracter == ")":
                    profundidad -= 1
                indice += 1
            continue
        resultado.append(texto[indice])
        indice += 1
    return "".join(resultado)


def _modulos_importados(ruta: Path) -> set[str]:
    arbol = ast.parse(ruta.read_text(encoding="utf-8"), filename=str(ruta))
    modulos: set[str] = set()
    for nodo in ast.walk(arbol):
        if isinstance(nodo, ast.Import):
            for alias in nodo.names:
                modulos.add(alias.name)
        elif isinstance(nodo, ast.ImportFrom):
            base = "." * nodo.level + (nodo.module or "")
            modulos.add(base)
            if base in ("inventario_ibe", "inventario_ibe.components"):
                for alias in nodo.names:
                    modulos.add(f"{base}.{alias.name}")
    return modulos


def _bloques_css(css: str) -> tuple[str, str]:
    def bloque(selector: str) -> str:
        inicio = css.index(f"{selector} {{")
        inicio = css.index("{", inicio) + 1
        fin = css.index("}", inicio)
        return css[inicio:fin]

    return bloque(":root"), bloque("html.dark")


def _variables_de_bloque(bloque: str) -> dict[str, str]:
    variables: dict[str, str] = {}
    for linea in bloque.splitlines():
        linea = linea.strip().rstrip(";")
        if not linea.startswith("--") or ":" not in linea:
            continue
        nombre, valor = linea.split(":", 1)
        variables[nombre.strip()] = valor.strip()
    return variables


def test_tema_define_los_29_tokens_en_css_claro_y_oscuro() -> None:
    assert len(tema.TOKENS_TEMA) == 35
    assert len(set(tema.TOKENS_TEMA)) == 35
    assert "placa_logos_fondo" not in tema.TOKENS_TEMA
    assert "placa_logos_fondo" not in tema.PALETA_CLARA
    assert "placa_logos_fondo" not in tema.PALETA_OSCURA
    assert "superficie_tarjeta" in tema.TOKENS_TEMA
    assert "superficie_tarjeta" in tema.PALETA_CLARA
    assert "superficie_tarjeta" in tema.PALETA_OSCURA
    assert tuple(tema.PALETA_CLARA.keys()) == tema.TOKENS_TEMA
    assert tuple(tema.PALETA_OSCURA.keys()) == tema.TOKENS_TEMA

    css = tema.variables_css()
    claro = _variables_de_bloque(_bloques_css(css)[0])
    oscuro = _variables_de_bloque(_bloques_css(css)[1])

    for token in tema.TOKENS_TEMA:
        variable = tema.nombre_variable(token)
        assert variable == f"--tema-{token.replace('_', '-')}"
        assert claro[variable] == tema.PALETA_CLARA[token]
        assert oscuro[variable] == tema.PALETA_OSCURA[token]

    for grupo, valores in tema.COLORES_NFPA.items():
        for rol in ("fondo", "texto", "borde"):
            variable = f"--nfpa-{grupo}-{rol}"
            assert claro[variable] == valores[rol]
            assert variable not in oscuro, (
                f"{variable} es fija y no debe sobrescribirse en html.dark"
            )


def test_tema_es_puro_sin_import_rx() -> None:
    modulos = _modulos_importados(ARCHIVO_TEMA)
    assert not any(
        modulo == "reflex"
        or modulo.startswith("reflex.")
        or modulo == "reflex_base"
        or modulo.startswith("reflex_base.")
        for modulo in modulos
    )
    # El único módulo del proyecto que el tema puede consumir es la marca pura (RF-2).
    assert not any(
        modulo.startswith("inventario_ibe") and modulo != "inventario_ibe.branding"
        for modulo in modulos
    )


def test_sin_colores_fijos_de_un_modo_en_componentes_y_paginas() -> None:
    """Todo color en componentes/páginas debe estar en `var(...)` o ser NFPA vía var."""
    infracciones: list[str] = []
    rutas = sorted(COMPONENTES.glob("*.py")) + sorted(PAGINAS.glob("*.py"))
    for ruta in rutas:
        for literal in _literales_codigo(ruta):
            limpio = _quitar_contenido_var(literal)
            if _RE_COLOR_LITERAL.search(limpio):
                infracciones.append(
                    f"{ruta.relative_to(RAIZ)}: {literal!r} contiene color fijo fuera de var(...)"
                )
    assert not infracciones, "\n".join(infracciones)


def test_sin_constantes_color_de_un_modo_en_componentes_y_paginas() -> None:
    infracciones: list[str] = []
    rutas = sorted(COMPONENTES.glob("*.py")) + sorted(PAGINAS.glob("*.py"))
    for ruta in rutas:
        arbol = ast.parse(ruta.read_text(encoding="utf-8"), filename=str(ruta))
        for nodo in ast.walk(arbol):
            destinos: list[ast.expr] = []
            if isinstance(nodo, ast.Assign):
                destinos = list(nodo.targets)
            elif isinstance(nodo, ast.AnnAssign):
                destinos = [nodo.target]
            for destino in destinos:
                if isinstance(destino, ast.Name) and destino.id.startswith("_COLOR_"):
                    infracciones.append(
                        f"{ruta.relative_to(RAIZ)}: constante {destino.id}"
                    )
    assert not infracciones, "\n".join(infracciones)


def test_reutilizables_usan_tokens_con_reserva_y_no_importan_tema() -> None:
    for nombre in REUTILIZABLES:
        ruta = COMPONENTES / nombre
        modulos = _modulos_importados(ruta)
        assert "inventario_ibe.tema" not in modulos, f"{nombre} no debe importar tema"
        assert not any(
            modulo == "inventario_ibe.tema"
            or modulo.startswith("inventario_ibe.tema.")
            for modulo in modulos
        )
        literales = "\n".join(_literales_codigo(ruta))
        assert "var(--tema-" in literales, f"{nombre} debe consumir var(--tema-...)"

    nfpa = "\n".join(_literales_codigo(COMPONENTES / "nfpa_badge.py"))
    assert "var(--nfpa-" in nfpa
    for token in (
        "var(--tema-nfpa-ausente-fondo",
        "var(--tema-nfpa-ausente-texto",
        "var(--tema-nfpa-ausente-borde",
    ):
        assert token in nfpa


def test_componentes_de_aplicacion_usan_variables_css_del_tema() -> None:
    for nombre in APLICACION:
        ruta = COMPONENTES / nombre
        literales = "\n".join(_literales_codigo(ruta))
        assert "var(--tema-" in literales, f"{nombre} debe usar var(--tema-...)"


def test_paginas_tokenizadas_en_estados_y_sin_constantes_fijas() -> None:
    for nombre in ("reactivos.py", "biblioteca.py"):
        ruta = PAGINAS / nombre
        literales = "\n".join(_literales_codigo(ruta))
        for token in (
            "var(--tema-estado-vacio-fondo",
            "var(--tema-estado-vacio-borde",
            "var(--tema-estado-vacio-texto",
            "var(--tema-estado-error-fondo",
            "var(--tema-estado-error-borde",
            "var(--tema-estado-error-texto",
            "var(--tema-acento",
            "var(--tema-texto-sobre-acento",
        ):
            assert token in literales, f"{nombre} debe usar {token}"


def test_sin_referencias_a_la_placa_de_logos_en_componentes_y_paginas() -> None:
    """RF-17: retirada la placa, no quedan referencias al token ni a su clase."""
    prohibidas = ("placa_logos_fondo", "placa-logos", "placa_logos")
    infracciones: list[str] = []
    rutas = sorted(COMPONENTES.glob("*.py")) + sorted(PAGINAS.glob("*.py"))
    for ruta in rutas:
        texto = ruta.read_text(encoding="utf-8")
        for termino in prohibidas:
            if termino in texto:
                infracciones.append(
                    f"{ruta.relative_to(RAIZ)}: contiene {termino!r}"
                )
    assert not infracciones, "\n".join(infracciones)


def test_fallback_de_marca_conserva_color_texto_principal_sin_recoloreo() -> None:
    """RF-17: el texto de respaldo usa `texto_principal` y no se recolorea en oscuro."""
    codigo_marca = (COMPONENTES / "marca.py").read_text(encoding="utf-8")
    assert "data-marca-fallback" in codigo_marca
    assert "var(--tema-texto-principal, #0F172A)" in codigo_marca
    codigo_layout = (COMPONENTES / "layout.py").read_text(encoding="utf-8")
    assert "data-marca-fallback" not in codigo_layout


def test_esta_prueba_no_importa_reflex_ni_componentes() -> None:
    modulos = _modulos_importados(Path(__file__))
    assert not any(
        modulo == "reflex"
        or modulo.startswith("reflex.")
        or modulo == "reflex_base"
        or modulo.startswith("reflex_base.")
        for modulo in modulos
    )
    assert not any(
        modulo.startswith("inventario_ibe.components")
        or modulo.startswith("inventario_ibe.paginas")
        or modulo.startswith("inventario_ibe.estado")
        for modulo in modulos
    )
