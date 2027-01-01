"""Pruebas de la escala tipográfica, ritmo de 4 px y controles de T6.

Inspeccionan el módulo puro de tema y el código fuente de componentes y
páginas sin renderizar la aplicación.
"""

from __future__ import annotations

import re
from pathlib import Path

from inventario_ibe import tema

RAIZ = Path(__file__).resolve().parents[1]
COMPONENTES = RAIZ / "inventario_ibe" / "components"
PAGINAS = RAIZ / "inventario_ibe" / "paginas"


def _fuente(ruta: Path) -> str:
    return ruta.read_text(encoding="utf-8")


def _archivos_ui() -> list[Path]:
    return sorted(COMPONENTES.glob("*.py")) + sorted(PAGINAS.glob("*.py"))


def test_tema_expone_variables_de_escala_y_pesos_tipograficos() -> None:
    css = tema.variables_css()
    esperado = {
        "--tema-texto-nivel-1": "22px",
        "--tema-texto-nivel-2": "20px",
        "--tema-texto-nivel-3": "14px",
        "--tema-texto-nivel-4": "12px",
        "--tema-peso-regular": "400",
        "--tema-peso-medio": "500",
        "--tema-peso-semi": "600",
        "--tema-fuente-sans": tema.PILA_SANS,
        "--tema-fuente-mono": tema.PILA_MONO,
    }
    for variable, valor in esperado.items():
        assert f"{variable}: {valor};" in css, f"Falta {variable} en variables_css"
    assert set(tema.ESCALA_TIPOGRAFICA) == {1, 2, 3, 4}
    assert [tema.ESCALA_TIPOGRAFICA[n]["tamano_px"] for n in (1, 2, 3, 4)] == [
        22,
        20,
        14,
        12,
    ]


def test_sin_tamanos_ni_pesos_tipograficos_magicos_en_la_interfaz() -> None:
    infracciones: list[str] = []
    patrones = (
        re.compile(r'"font_size"\s*:\s*"[0-9]'),
        re.compile(r'"font_weight"\s*:\s*"[0-9]'),
        re.compile(r"font-size:\s*[0-9]"),
        re.compile(r"font-weight:\s*[0-9]"),
    )
    for ruta in _archivos_ui():
        fuente = _fuente(ruta)
        for patron in patrones:
            for coincidencia in patron.finditer(fuente):
                infracciones.append(
                    f"{ruta.name}: {coincidencia.group(0)!r}"
                )
    assert not infracciones, "\n".join(infracciones)


def test_sin_radios_magicos_fuera_de_excepciones_declaradas() -> None:
    infracciones: list[str] = []
    patron = re.compile(
        r'(?:"border_radius"\s*:\s*"|border-radius:\s*)(\d+px)'
    )
    for ruta in _archivos_ui():
        fuente = _fuente(ruta)
        for coincidencia in patron.finditer(fuente):
            valor = coincidencia.group(1)
            if valor in ("4px", "999px", "9999px"):
                continue
            infracciones.append(f"{ruta.name}: {coincidencia.group(0)!r}")
    assert not infracciones, "\n".join(infracciones)


def test_controles_hermanos_comparten_36px_radio_6px_y_44px_en_movil() -> None:
    filtros = _fuente(COMPONENTES / "filtros.py")
    for fragmento in (
        "var(--tema-altura-control-escritorio, 36px)",
        "var(--tema-radio-control, 6px)",
        "var(--tema-altura-control-movil, 44px)",
        "@media (max-width: 768px)",
    ):
        assert fragmento in filtros, f"Falta {fragmento!r} en filtros.py"

    for pagina in (PAGINAS / "reactivos.py", PAGINAS / "biblioteca.py"):
        fuente = _fuente(pagina)
        barra = fuente.split("def _boton_accion(", 1)[1].split(
            "def _estado_error(", 1
        )[0]
        for fragmento in (
            "var(--tema-altura-control-escritorio, 36px)",
            "var(--tema-radio-control, 6px)",
        ):
            assert fragmento in barra, f"Falta {fragmento!r} en {pagina.name}"

    extensible = _fuente(COMPONENTES / "extensible_select.py")
    assert "var(--tema-altura-control-escritorio, 36px)" in extensible
    assert "var(--tema-radio-control, 6px)" in extensible
    assert "var(--tema-altura-control-movil, 44px)" in extensible

    layout = _fuente(COMPONENTES / "layout.py")
    assert "var(--tema-altura-control-movil, 44px)" in layout


def test_pila_sans_global_y_mono_solo_para_texto_de_maquina() -> None:
    layout = _fuente(COMPONENTES / "layout.py")
    assert "font-family: var(--tema-fuente-sans" in layout
    assert "Inter" in layout
    for nombre in ("data_table_shell.py", "nfpa_badge.py"):
        fuente = _fuente(COMPONENTES / nombre)
        assert "var(--tema-fuente-mono" in fuente, nombre
        assert "JetBrains Mono" in fuente, nombre


def test_filtros_sin_panel_enmarcador_en_reactivos_y_biblioteca() -> None:
    for pagina in (PAGINAS / "reactivos.py", PAGINAS / "biblioteca.py"):
        fuente = _fuente(pagina)
        panel = fuente.split("def _panel_filtros(", 1)[1].split(
            "\ndef _abrir_ficha_", 1
        )[0]
        for prohibido in ('"border"', '"border_radius"', '"background_color"'):
            assert prohibido not in panel, (
                f"{pagina.name} _panel_filtros no debe contener {prohibido}"
            )


def test_esqueleto_recalculado_con_escala_nueva_sin_alturas_antiguas() -> None:
    esqueleto = _fuente(COMPONENTES / "esqueleto.py")
    assert "1.3125rem" not in esqueleto
    assert "2.75rem" not in esqueleto
    for fragmento in (
        "1.125rem",
        "var(--tema-altura-control-escritorio, 36px)",
        "var(--tema-radio-control, 6px)",
        "var(--tema-espaciado-12, 12px)",
    ):
        assert fragmento in esqueleto, f"Falta {fragmento!r} en esqueleto.py"


def test_espaciado_por_escala_en_componentes_clave() -> None:
    for nombre in ("layout.py", "filtros.py", "kpi.py", "paginas/reactivos.py"):
        ruta = (
            COMPONENTES / nombre
            if "/" not in nombre
            else RAIZ / "inventario_ibe" / nombre
        )
        fuente = _fuente(ruta)
        assert "var(--tema-espaciado-" in fuente, nombre


def test_peso_600_solo_en_titulos_22_y_contadores_20() -> None:
    """RF-5: el peso 600 solo se usa en el nivel 1 (22) y el nivel 2 (20)."""
    infracciones: list[str] = []
    for ruta in _archivos_ui():
        lineas = _fuente(ruta).splitlines()
        for indice, linea in enumerate(lineas):
            if "peso-semi" not in linea and '"600"' not in linea and "'600'" not in linea:
                continue
            ventana = "\n".join(lineas[max(0, indice - 8) : indice + 9])
            if "nivel-1" not in ventana and "nivel-2" not in ventana:
                infracciones.append(f"{ruta.name}:{indice + 1}: {linea.strip()}")
    assert not infracciones, "\n".join(infracciones)
    perfil = _fuente(COMPONENTES / "perfil_responsable.py")
    assert '"600"' not in perfil
    assert "_elegir(activa, \"600\"" not in perfil


def test_etiquetas_de_campo_en_nivel_4_y_color_secundario() -> None:
    """RF-5: etiquetas de campo (filtros, formulario, descuento, extensible) 12/500/secundario."""
    for nombre in ("filtros.py", "formulario.py", "descuento.py", "extensible_select.py"):
        fuente = _fuente(COMPONENTES / nombre)
        assert "var(--tema-texto-secundario" in fuente, nombre
        etiquetas = fuente.split("rx.el.label(")[1:]
        assert etiquetas, nombre
        for bloque in etiquetas:
            trozo = bloque.split("),", 1)[0]
            if "style=" not in trozo and "style={" not in trozo:
                continue
            assert (
                "var(--tema-texto-secundario" in trozo
                or "_TEMA_TEXTO_SECUNDARIO" in trozo
                or "_VAR_TEXTO_SECUNDARIO" in trozo
            ), f"{nombre}: label sin color secundario"
            assert "var(--tema-texto-nivel-4, 12px)" in trozo, f"{nombre}: label sin nivel 4"
            assert "var(--tema-peso-medio, 500)" in trozo, f"{nombre}: label sin peso 500"


def test_titulos_de_dialogo_con_letter_spacing_negativo() -> None:
    """RF-5: título de diálogo y nombre del resumen a 22 px con -0.02em."""
    for nombre in ("ficha_detalle.py", "dialogo_confirmacion.py", "formulario.py", "importar.py"):
        fuente = _fuente(COMPONENTES / nombre)
        assert '"letter_spacing": "-0.02em"' in fuente, nombre
    ficha = _fuente(COMPONENTES / "ficha_detalle.py")
    assert '"-0.02em"' in ficha
    assert '_elegir(es_nombre, "-0.02em", "normal")' in ficha


def test_esqueleto_adapta_controles_e_interruptores_a_movil() -> None:
    """RNF-4: el esqueleto usa 36/44 px y apila los interruptores en móvil."""
    esqueleto = _fuente(COMPONENTES / "esqueleto.py")
    for fragmento in (
        ".esqueleto-control",
        "var(--tema-altura-control-movil, 44px) !important",
        ".esqueleto-interruptores",
        "flex-direction: column",
        "class_name=\"esqueleto-bloque esqueleto-control esqueleto-interruptor\"",
        "@media (max-width: 768px)",
    ):
        assert fragmento in esqueleto, f"Falta {fragmento!r} en esqueleto.py"
    assert esqueleto.count("esqueleto-interruptor") >= 3
