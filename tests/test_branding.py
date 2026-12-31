"""Pruebas puras de la identidad institucional (RF-1 a RF-4, RNF-6, RNF-7).

No importan `reflex` ni la aplicación: solo el módulo de configuración de marca.
Las aserciones se derivan del propio módulo `branding` para que sustituir sus
constantes (RNF-7) no rompa la suite.
"""

from __future__ import annotations

import pytest

from inventario_ibe import branding


def test_rutas_de_los_logos_por_defecto() -> None:
    assert isinstance(branding.LOGO_UCV, str)
    assert isinstance(branding.LOGO_CIENCIAS, str)
    assert branding.LOGO_UCV.strip()
    assert branding.LOGO_CIENCIAS.strip()
    assert branding.LOGO_UCV == branding.LOGO_UCV.strip()
    assert branding.LOGO_CIENCIAS == branding.LOGO_CIENCIAS.strip()
    assert branding.LOGO_UCV != branding.LOGO_CIENCIAS


def test_textos_institucionales_en_espanol() -> None:
    textos = (
        branding.NOMBRE_INSTITUCION,
        branding.SIGLAS_INSTITUCION,
        branding.NOMBRE_FACULTAD,
        branding.NOMBRE_LABORATORIO,
        branding.TITULO_APLICACION,
        branding.SUBTITULO_INSTITUCIONAL,
    )
    for texto in textos:
        assert isinstance(texto, str)
        assert texto.strip()
        assert texto != "None"
    assert branding.NOMBRE_INSTITUCION != branding.NOMBRE_FACULTAD


def test_texto_alternativo_de_cada_logo_nombra_su_institucion() -> None:
    alt_ucv = branding.texto_alternativo_logo(branding.LOGO_UCV)
    alt_ciencias = branding.texto_alternativo_logo(branding.LOGO_CIENCIAS)

    assert alt_ucv == branding.ALT_LOGO_UCV
    assert alt_ciencias == branding.ALT_LOGO_CIENCIAS
    assert alt_ucv.strip()
    assert alt_ciencias.strip()
    assert alt_ucv != alt_ciencias
    assert branding.NOMBRE_INSTITUCION in alt_ucv
    assert branding.NOMBRE_FACULTAD in alt_ciencias
    assert branding.NOMBRE_INSTITUCION in alt_ciencias


@pytest.mark.parametrize(
    "ruta",
    [None, "", "   ", f"{branding.LOGO_UCV}.inexistente"],
)
def test_texto_alternativo_logo_desconocido_es_institucional(ruta: str | None) -> None:
    alt = branding.texto_alternativo_logo(ruta)
    assert alt == branding.TEXTO_FALLBACK_LOGO
    assert alt.strip()
    assert alt != "None"


def test_fallback_logo_con_logo_disponible_conserva_su_texto_alternativo() -> None:
    assert (
        branding.fallback_logo(branding.LOGO_UCV, disponible=True)
        == branding.texto_alternativo_logo(branding.LOGO_UCV)
    )
    assert (
        branding.fallback_logo(branding.LOGO_CIENCIAS, disponible=True)
        == branding.texto_alternativo_logo(branding.LOGO_CIENCIAS)
    )
    assert (
        branding.fallback_logo(f"  {branding.LOGO_UCV}  ", disponible=True)
        == branding.texto_alternativo_logo(branding.LOGO_UCV)
    )


def test_fallback_logo_ausente_o_fallido_es_legible_e_institucional() -> None:
    textos = (
        branding.fallback_logo(branding.LOGO_UCV, disponible=False),
        branding.fallback_logo(branding.LOGO_CIENCIAS, disponible=False),
        branding.fallback_logo(None, disponible=True),
        branding.fallback_logo("   ", disponible=True),
    )
    for texto in textos:
        assert texto == branding.TEXTO_FALLBACK_LOGO
        assert texto.strip()
        assert texto != "None"


def test_fallback_logo_es_determinista_sin_estado() -> None:
    assert branding.fallback_logo(
        branding.LOGO_UCV, disponible=False
    ) == branding.fallback_logo(branding.LOGO_UCV, disponible=False)
