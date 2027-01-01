"""Pruebas puras y estáticas del chip de perfil del responsable (RF-15 a RF-20).

Comprueban las funciones puras de textos del chip y la estructura del
componente `perfil_responsable` sin renderizar la aplicación.
"""

from __future__ import annotations

import ast
import inspect
from pathlib import Path

from inventario_ibe.components import perfil_responsable as modulo
from inventario_ibe.components.perfil_responsable import (
    inicial_avatar,
    nombre_accesible_chip,
    perfil_responsable,
    texto_chip,
)

RAIZ = Path(__file__).resolve().parents[1]
ARCHIVO = RAIZ / "inventario_ibe" / "components" / "perfil_responsable.py"


def test_texto_chip_devuelve_nombre_o_sin_responsable() -> None:
    assert texto_chip("Ana Pérez") == "Ana Pérez"
    assert texto_chip("  Ana Pérez  ") == "Ana Pérez"
    assert texto_chip("Sin responsable") == "Sin responsable"
    assert texto_chip(None) == "Sin responsable"
    assert texto_chip("") == "Sin responsable"
    assert texto_chip("   ") == "Sin responsable"
    assert texto_chip(123) == "Sin responsable"


def test_inicial_avatar_es_mayuscula_de_la_primera_letra() -> None:
    assert inicial_avatar("Ana Pérez") == "A"
    assert inicial_avatar("ana pérez") == "A"
    assert inicial_avatar("  beto") == "B"
    assert inicial_avatar("ána") == "Á"
    assert inicial_avatar("Sin responsable") == "S"
    assert inicial_avatar(None) == ""
    assert inicial_avatar("") == ""
    assert inicial_avatar("   ") == ""


def test_nombre_accesible_chip_nombra_el_responsable_activo() -> None:
    assert nombre_accesible_chip("Ana Pérez") == "Responsable activo: Ana Pérez"
    assert nombre_accesible_chip("  Ana  ") == "Responsable activo: Ana"
    assert nombre_accesible_chip(None) == "Responsable activo: Sin responsable"
    assert nombre_accesible_chip("") == "Responsable activo: Sin responsable"
    assert nombre_accesible_chip("   ") == "Responsable activo: Sin responsable"


def test_textos_exportados_en_espanol() -> None:
    assert modulo.TEXTO_SIN_RESPONSABLE == "Sin responsable"
    assert modulo.TEXTO_BOTON_AGREGAR == "Agregar"
    assert modulo.PLACEHOLDER_ENTRADA == "Nombre del responsable"
    assert modulo.PREFIJO_RESPONSABLE_ACTIVO == "Responsable activo: "


def test_api_publica_del_componente_coincide_con_el_plan() -> None:
    parametros = inspect.signature(perfil_responsable).parameters
    assert {
        "nombre",
        "responsables",
        "entrada",
        "error",
        "abierto",
        "on_abrir",
        "on_cerrar",
        "on_seleccionar",
        "on_cambiar_entrada",
        "on_agregar",
        "id_prefijo",
    } <= set(parametros)
    for nombre in ("nombre", "responsables", "entrada", "error", "abierto",
                   "on_abrir", "on_cerrar", "on_seleccionar",
                   "on_cambiar_entrada", "on_agregar", "id_prefijo"):
        assert parametros[nombre].kind is inspect.Parameter.KEYWORD_ONLY


def test_componente_usa_popover_radix_controlado_hacia_arriba() -> None:
    fuente = ARCHIVO.read_text(encoding="utf-8")
    for fragmento in (
        "rx.popover.root",
        "rx.popover.trigger",
        "rx.popover.content",
        "open=abierto",
        "on_open_change=on_abrir",
        'side="top"',
        'align="start"',
        "class_name=\"perfil-responsable-popover\"",
        "onOpenAutoFocus",
        "onCloseAutoFocus",
    ):
        assert fragmento in fuente, f"Falta {fragmento!r} en perfil_responsable.py"


def test_popover_contiene_lista_divisor_y_alta_compacta_en_orden() -> None:
    fuente = ARCHIVO.read_text(encoding="utf-8")
    posicion_lista = fuente.index("perfil-responsable-opciones")
    posicion_divisor = fuente.index("perfil-responsable-divisor")
    posicion_alta = fuente.index("perfil-responsable-alta")
    assert posicion_lista < posicion_divisor < posicion_alta


def test_chip_accesible_con_avatar_y_nombre_truncado() -> None:
    fuente = ARCHIVO.read_text(encoding="utf-8")
    for fragmento in (
        "Responsable activo",
        "Sin responsable",
        "aria-label",
        "aria-expanded",
        "perfil-responsable-chip",
        "perfil-responsable-avatar",
        "rx.icon(",
        '"user"',
        '"check"',
        "text-overflow: ellipsis",
        "white-space: nowrap",
        "overflow: hidden",
        '"title"',
        "focus-visible",
        "var(--tema-anillo-foco",
        "var(--tema-radio-control",
        "var(--tema-altura-control-escritorio",
        "var(--tema-altura-control-movil",
        "min(18rem, calc(100vw - 1.5rem))",
        "overflow-y: auto",
        "z-index: 60",
        "role=\"alert\"",
        "aria-selected",
        "font-weight",
    ):
        assert fragmento in fuente, f"Falta {fragmento!r} en perfil_responsable.py"


def test_boton_agregar_es_secundario_y_fila_compacta() -> None:
    fuente = ARCHIVO.read_text(encoding="utf-8")
    boton = fuente.split("perfil-responsable-boton", 1)[1].split(
        "perfil-responsable-error", 1
    )[0]
    assert "background_color" in fuente or "background-color" in fuente
    assert "_VAR_ACENTO_SUAVE" not in boton
    assert "_VAR_ACENTO_FUERTE" not in boton
    assert "perfil-responsable-alta" in fuente
    assert "flex-direction: row" in fuente or '"flex_direction": "row"' in fuente
    assert "Nombre del responsable" in fuente
    assert "Agregar" in fuente


def test_componente_no_importa_estado_ni_logica_de_datos() -> None:
    arbol = ast.parse(ARCHIVO.read_text(encoding="utf-8"))
    módulos: set[str] = set()
    for nodo in ast.walk(arbol):
        if isinstance(nodo, ast.Import):
            for alias in nodo.names:
                módulos.add(alias.name)
        elif isinstance(nodo, ast.ImportFrom) and nodo.module:
            módulos.add(nodo.module)
    for prohibido in (
        "inventario_ibe.estado",
        "inventario_ibe.models",
        "inventario_ibe.db",
        "inventario_ibe.consulta",
        "inventario_ibe.gestion",
        "inventario_ibe.paginas",
    ):
        assert not any(
            m == prohibido or m.startswith(f"{prohibido}.") for m in módulos
        ), f"perfil_responsable.py no debe importar {prohibido}"


def test_opcion_activa_mantiene_peso_500_y_senales_no_cromaticas() -> None:
    fuente = ARCHIVO.read_text(encoding="utf-8")
    assert '"600"' not in fuente
    assert '"aria-selected"' in fuente
    assert 'rx.icon(\n            "check"' in fuente or '"check"' in fuente
    assert '"font_weight": "var(--tema-peso-medio, 500)"' in fuente


def test_avatar_neutro_sin_variantes_de_acento_decorativas() -> None:
    fuente = ARCHIVO.read_text(encoding="utf-8")
    assert "background-color: var(--tema-superficie-hover" in fuente
    assert "color: var(--tema-texto-secundario" in fuente
    avatar = fuente.split("perfil-responsable-avatar", 1)[1].split("perfil-responsable-nombre", 1)[0]
    assert "acento" not in avatar
    inline_avatar = fuente.split('class_name="perfil-responsable-avatar"', 1)[1].split("),", 1)[0]
    assert "acento" not in inline_avatar


def test_popover_padding_16_y_descripcion_de_error_condicional() -> None:
    fuente = ARCHIVO.read_text(encoding="utf-8")
    assert "padding: var(--tema-espaciado-16, 16px);" in fuente
    assert '"padding": "var(--tema-espaciado-16, 16px)"' in fuente
    assert "def _entrada_alta(" in fuente
    assert "descrita_por" in fuente
    assert '"aria-describedby": id_error' not in fuente
    assert '.perfil-responsable-opcion[aria-selected="true"]' in fuente
    assert "var(--tema-acento-suave" in fuente
    assert "var(--tema-acento-fuerte" in fuente


def test_campo_alta_un_solo_marco_y_un_solo_campo() -> None:
    """RF-17: un solo campo de alta; el marco vive en la raíz y el input no lo duplica."""
    fuente = ARCHIVO.read_text(encoding="utf-8")
    assert fuente.count("rx.input(") == 1
    raiz = fuente.split(".perfil-responsable-entrada {", 1)[1].split("}", 1)[0]
    assert "border: 1px solid" in raiz
    assert "height: var(--tema-altura-control-escritorio, 36px)" in raiz
    input_estilo = fuente.split(".perfil-responsable-entrada input {", 1)[1].split("}", 1)[0]
    assert "border: 0;" in input_estilo
    assert "background-color: transparent;" in input_estilo
    assert "outline: none;" in input_estilo
    assert "border: 1px solid" not in input_estilo
    media = fuente.split("@media (max-width: 768px)", 1)[1]
    assert ".perfil-responsable-entrada input," not in media
    assert ".perfil-responsable-entrada:focus-within" in fuente
