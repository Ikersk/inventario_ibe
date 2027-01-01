"""Pruebas puras de contraste WCAG AA de la paleta de tema (RF-23, RF-24, RNF-2, RNF-9).

Calcula los ratios a partir de los valores reales de `inventario_ibe.tema` con una
implementación independiente de WCAG 2.1 y falla indicando el par y el ratio obtenido.
No importan `reflex` ni la base de datos.
"""

from __future__ import annotations

import pytest

from inventario_ibe import tema

UMBRAL_TEXTO = 4.5
UMBRAL_COMPONENTE = 3.0


def _parsear_hex(color: str) -> tuple[int, int, int]:
    valor = color.strip().lstrip("#")
    if len(valor) == 3:
        valor = "".join(c * 2 for c in valor)
    assert len(valor) == 6, f"Color no reconocido: {color!r}"
    return (int(valor[0:2], 16), int(valor[2:4], 16), int(valor[4:6], 16))


def _luminancia(color: str) -> float:
    canales = _parsear_hex(color)

    def lineal(canal: int) -> float:
        proporcion = canal / 255
        if proporcion <= 0.03928:
            return proporcion / 12.92
        return ((proporcion + 0.055) / 1.055) ** 2.4

    rojo, verde, azul = (lineal(canal) for canal in canales)
    return 0.2126 * rojo + 0.7152 * verde + 0.0722 * azul


def _ratio(color_a: str, color_b: str) -> float:
    luminancia_a = _luminancia(color_a)
    luminancia_b = _luminancia(color_b)
    claro, oscuro = sorted((luminancia_a, luminancia_b), reverse=True)
    return (claro + 0.05) / (oscuro + 0.05)


def _afirmar(
    color_fg: str,
    color_bg: str,
    minimo: float,
    contexto: str,
) -> float:
    ratio = _ratio(color_fg, color_bg)
    assert ratio >= minimo, (
        f"Contraste insuficiente en {contexto}: {color_fg} sobre {color_bg} "
        f"= {ratio:.2f}:1 (mínimo {minimo}:1)"
    )
    return ratio


@pytest.mark.parametrize("modo", ["light", "dark"])
def test_matriz_rnf2_texto_principal_y_secundario_sobre_fondos(modo: str) -> None:
    tokens = tema.tokens_de(modo)
    fondos = (
        "fondo_pagina",
        "superficie",
        "superficie_alterna",
        "superficie_hover",
    )
    for primer_plano in ("texto_principal", "texto_secundario"):
        for fondo in fondos:
            _afirmar(
                tokens[primer_plano],
                tokens[fondo],
                UMBRAL_TEXTO,
                f"{modo}: {primer_plano} sobre {fondo}",
            )


@pytest.mark.parametrize("modo", ["light", "dark"])
def test_matriz_rnf2_acento_y_selector(modo: str) -> None:
    tokens = tema.tokens_de(modo)
    _afirmar(
        tokens["texto_sobre_acento"],
        tokens["acento"],
        UMBRAL_TEXTO,
        f"{modo}: texto_sobre_acento sobre acento",
    )
    _afirmar(
        tokens["acento_fuerte"],
        tokens["acento_suave"],
        UMBRAL_TEXTO,
        f"{modo}: acento_fuerte sobre acento_suave",
    )
    _afirmar(
        tokens["texto_atenuado"],
        tokens["superficie"],
        UMBRAL_TEXTO,
        f"{modo}: texto_atenuado sobre superficie",
    )
    # Selector activo e inactivo sobre su fondo.
    _afirmar(
        tokens["texto_principal"],
        tokens["superficie"],
        UMBRAL_TEXTO,
        f"{modo}: selector inactivo (texto_principal sobre superficie)",
    )
    _afirmar(
        tokens["acento_fuerte"],
        tokens["acento_suave"],
        UMBRAL_TEXTO,
        f"{modo}: selector activo (acento_fuerte sobre acento_suave)",
    )
    _afirmar(
        tokens["texto_principal"],
        tokens["acento_suave"],
        UMBRAL_TEXTO,
        f"{modo}: texto sobre opción activa (texto_principal sobre acento_suave)",
    )


@pytest.mark.parametrize("modo", ["light", "dark"])
def test_matriz_rnf2_acentos_bordes_y_foco(modo: str) -> None:
    tokens = tema.tokens_de(modo)
    for color in ("acento", "borde_fuerte"):
        for fondo in ("fondo_pagina", "superficie"):
            _afirmar(
                tokens[color],
                tokens[fondo],
                UMBRAL_COMPONENTE,
                f"{modo}: {color} frente a {fondo}",
            )
    for fondo in ("fondo_pagina", "superficie", "acento_suave"):
        _afirmar(
            tokens["anillo_foco"],
            tokens[fondo],
            UMBRAL_COMPONENTE,
            f"{modo}: anillo_foco frente a {fondo}",
        )
    for fondo in ("fondo_pagina", "superficie"):
        _afirmar(
            tokens["borde_fuerte"],
            tokens[fondo],
            UMBRAL_COMPONENTE,
            f"{modo}: borde de campo/portal frente a {fondo}",
        )
        _afirmar(
            tokens["estado_vacio_borde"],
            tokens[fondo],
            UMBRAL_COMPONENTE,
            f"{modo}: estado_vacio_borde frente a {fondo}",
        )
        _afirmar(
            tokens["estado_error_borde"],
            tokens[fondo],
            UMBRAL_COMPONENTE,
            f"{modo}: estado_error_borde frente a {fondo}",
        )
    _afirmar(
        tokens["borde_fuerte"],
        tokens["portal_fondo"],
        UMBRAL_COMPONENTE,
        f"{modo}: borde de portal sobre portal_fondo",
    )


@pytest.mark.parametrize("modo", ["light", "dark"])
def test_matriz_rnf2_estados_vacio_error_y_nfpa_ausente(modo: str) -> None:
    tokens = tema.tokens_de(modo)
    _afirmar(
        tokens["estado_vacio_texto"],
        tokens["estado_vacio_fondo"],
        UMBRAL_TEXTO,
        f"{modo}: estado_vacio_texto sobre estado_vacio_fondo",
    )
    _afirmar(
        tokens["estado_error_texto"],
        tokens["estado_error_fondo"],
        UMBRAL_TEXTO,
        f"{modo}: estado_error_texto sobre estado_error_fondo",
    )
    _afirmar(
        tokens["nfpa_ausente_texto"],
        tokens["nfpa_ausente_fondo"],
        UMBRAL_TEXTO,
        f"{modo}: nfpa_ausente_texto sobre nfpa_ausente_fondo",
    )
    _afirmar(
        tokens["nfpa_ausente_borde"],
        tokens["superficie"],
        UMBRAL_COMPONENTE,
        f"{modo}: nfpa_ausente_borde frente a superficie",
    )


@pytest.mark.parametrize("modo", ["light", "dark"])
def test_matriz_rnf2_superficie_tarjeta_texto(modo: str) -> None:
    tokens = tema.tokens_de(modo)
    for primer_plano in ("texto_principal", "texto_secundario"):
        _afirmar(
            tokens[primer_plano],
            tokens["superficie_tarjeta"],
            UMBRAL_TEXTO,
            f"{modo}: {primer_plano} sobre superficie_tarjeta",
        )


@pytest.mark.parametrize("modo", ["light", "dark"])
def test_matriz_rnf2_nivel4_sobre_fondos(modo: str) -> None:
    """RNF-2 (006): texto de nivel 4 (encabezados y metadatos) sobre fondos."""
    tokens = tema.tokens_de(modo)
    for primer_plano in ("texto_secundario", "texto_atenuado"):
        for fondo in ("fondo_pagina", "superficie"):
            _afirmar(
                tokens[primer_plano],
                tokens[fondo],
                UMBRAL_TEXTO,
                f"{modo}: {primer_plano} (nivel 4) sobre {fondo}",
            )


@pytest.mark.parametrize("modo", ["light", "dark"])
def test_matriz_rnf2_popover_texto_y_divisores(modo: str) -> None:
    """RNF-2 (006): texto del popover y separadores finos >= 3:1."""
    tokens = tema.tokens_de(modo)
    for primer_plano in ("texto_principal", "texto_secundario", "texto_atenuado"):
        _afirmar(
            tokens[primer_plano],
            tokens["portal_fondo"],
            UMBRAL_TEXTO,
            f"{modo}: {primer_plano} sobre portal_fondo (popover)",
        )
    for fondo in ("fondo_pagina", "superficie", "portal_fondo"):
        _afirmar(
            tokens["borde"],
            tokens[fondo],
            UMBRAL_COMPONENTE,
            f"{modo}: borde (divisor fino) frente a {fondo}",
        )


@pytest.mark.parametrize("modo", ["light", "dark"])
def test_matriz_rnf2_variantes_acento_derivadas(modo: str) -> None:
    """RNF-2 (006): las variantes derivadas del acento institucional cumplen AA."""
    from inventario_ibe import branding

    variantes = tema.variantes_acento(branding.ACENTO_INSTITUCIONAL, modo)
    tokens = tema.tokens_de(modo)
    _afirmar(
        variantes["texto_sobre_acento"],
        variantes["acento"],
        UMBRAL_TEXTO,
        f"{modo}: texto_sobre_acento sobre acento (marca)",
    )
    _afirmar(
        variantes["acento_fuerte"],
        variantes["acento_suave"],
        UMBRAL_TEXTO,
        f"{modo}: acento_fuerte sobre acento_suave (marca)",
    )
    _afirmar(
        tokens["texto_principal"],
        variantes["acento_suave"],
        UMBRAL_TEXTO,
        f"{modo}: texto_principal sobre acento_suave (marca)",
    )
    for fondo in ("fondo_pagina", "superficie", "superficie_tarjeta"):
        _afirmar(
            variantes["acento"],
            tokens[fondo],
            UMBRAL_COMPONENTE,
            f"{modo}: acento de marca frente a {fondo}",
        )
        _afirmar(
            variantes["anillo_foco"],
            tokens[fondo],
            UMBRAL_COMPONENTE,
            f"{modo}: anillo_foco de marca frente a {fondo}",
        )
    _afirmar(
        variantes["anillo_foco"],
        variantes["acento_suave"],
        UMBRAL_COMPONENTE,
        f"{modo}: anillo_foco sobre acento_suave (marca)",
    )


@pytest.mark.parametrize("modo", ["light", "dark"])
def test_matriz_rnf2_superficie_tarjeta_componentes(modo: str) -> None:
    tokens = tema.tokens_de(modo)
    for color in ("acento", "borde_fuerte", "anillo_foco"):
        _afirmar(
            tokens[color],
            tokens["superficie_tarjeta"],
            UMBRAL_COMPONENTE,
            f"{modo}: {color} frente a superficie_tarjeta",
        )


@pytest.mark.parametrize("modo", ["light", "dark"])
def test_matriz_rnf4_alertas_ambar_y_rojo(modo: str) -> None:
    tokens = tema.tokens_de(modo)
    for grupo in ("ambar", "rojo"):
        _afirmar(
            tokens[f"alerta_{grupo}_texto"],
            tokens[f"alerta_{grupo}_fondo"],
            UMBRAL_TEXTO,
            f"{modo}: alerta_{grupo}_texto sobre alerta_{grupo}_fondo",
        )
        _afirmar(
            tokens[f"alerta_{grupo}_borde"],
            tokens[f"alerta_{grupo}_fondo"],
            UMBRAL_COMPONENTE,
            f"{modo}: alerta_{grupo}_borde frente a alerta_{grupo}_fondo",
        )
        _afirmar(
            tokens[f"alerta_{grupo}_borde"],
            tokens["superficie"],
            UMBRAL_COMPONENTE,
            f"{modo}: alerta_{grupo}_borde frente a superficie",
        )


def test_estado_activo_del_sidebar_contrasta_aa_en_ambos_modos() -> None:
    """T12/T13/RNF-4: el estado activo homogéneo del sidebar cumple AA en claro y oscuro."""
    claro = tema.tokens_de("light")
    _afirmar(
        claro["acento_fuerte"],
        claro["acento_suave"],
        UMBRAL_TEXTO,
        "light: sidebar activo (acento_fuerte sobre acento_suave)",
    )
    _afirmar(
        claro["acento"],
        claro["acento_suave"],
        UMBRAL_COMPONENTE,
        "light: borde del sidebar activo (acento sobre acento_suave)",
    )
    oscuro = tema.tokens_de("dark")
    _afirmar(
        oscuro["texto_principal"],
        oscuro["superficie_hover"],
        UMBRAL_TEXTO,
        "dark: sidebar activo (texto_principal sobre superficie_hover)",
    )
    _afirmar(
        oscuro["acento"],
        oscuro["superficie_hover"],
        UMBRAL_COMPONENTE,
        "dark: borde del sidebar activo (acento sobre superficie_hover)",
    )


def test_colores_nfpa_fijos_conservan_contraste_en_ambos_modos() -> None:
    colores = tema.COLORES_NFPA
    assert colores["salud"]["texto"] == "#FFFFFF"
    assert colores["inflamabilidad"]["texto"] == "#FFFFFF"
    assert colores["reactividad"]["texto"] == "#111827"
    assert colores["especifico"]["texto"] == "#111827"
    assert colores["salud"]["fondo"] == "#1D4ED8"
    assert colores["inflamabilidad"]["fondo"] == "#B91C1C"
    assert colores["reactividad"]["fondo"] == "#FACC15"
    assert colores["especifico"]["fondo"] == "#FFFFFF"
    for grupo in ("salud", "inflamabilidad", "reactividad", "especifico"):
        assert colores[grupo]["borde"] == "#6B7280"
        _afirmar(
            colores[grupo]["texto"],
            colores[grupo]["fondo"],
            UMBRAL_TEXTO,
            f"NFPA fijo {grupo}: texto sobre fondo",
        )
    for modo in ("light", "dark"):
        tokens = tema.tokens_de(modo)
        for grupo in ("salud", "inflamabilidad", "reactividad", "especifico"):
            _afirmar(
                colores[grupo]["borde"],
                tokens["superficie"],
                UMBRAL_COMPONENTE,
                f"NFPA fijo {grupo} en {modo}: borde frente a superficie",
            )
            _afirmar(
                colores[grupo]["borde"],
                tokens["fondo_pagina"],
                UMBRAL_COMPONENTE,
                f"NFPA fijo {grupo} en {modo}: borde frente a fondo_pagina",
            )


def test_todos_los_tokens_son_colores_parseables_salvo_overlay_rgba() -> None:
    for modo in ("light", "dark"):
        tokens = tema.tokens_de(modo)
        for nombre, valor in tokens.items():
            if nombre == "overlay":
                assert valor.startswith("rgba(")
                continue
            assert valor.startswith("#"), f"{modo}.{nombre} = {valor!r}"
            assert _luminancia(valor) >= 0


def test_utilidades_de_contraste_coinciden_con_valor_conocido() -> None:
    assert tema.razon_contraste("#000000", "#FFFFFF") == pytest.approx(21.0, abs=0.01)
    assert tema.razon_contraste("#000000", "#FFFFFF") == pytest.approx(
        _ratio("#000000", "#FFFFFF"), abs=1e-9
    )
    assert tema.cumple_contraste("#111827", "#FFFFFF", 4.5)
    assert not tema.cumple_contraste("#FFFFFF", "#FFFFFF", 4.5)
