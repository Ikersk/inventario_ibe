"""Identidad institucional configurable (RF-1 a RF-4, RNF-7).

Todo lo que define la marca del laboratorio vive en este módulo: las rutas de los
logos y los textos institucionales. Para adaptar la aplicación a otra instalación
basta con sustituir estos valores; los componentes consumen las constantes y las
funciones puras de aquí sin contener textos ni rutas fijas.

El módulo solo usa la biblioteca estándar: no importa `reflex`, no lee archivos ni
toca la base de datos.
"""

from __future__ import annotations

#: Rutas públicas de los logos entregados en `assets/` (RF-1).
LOGO_UCV = "/logo_ucv.png"
LOGO_CIENCIAS = "/logo_ciencias.webp"

#: Color de acento institucional único de la aplicación (RF-2 de la spec 006).
#: Azul sobrio de la UCV; el módulo de tema deriva de aquí sus variantes AA.
ACENTO_INSTITUCIONAL = "#1D4E89"

NOMBRE_INSTITUCION = "Universidad Central de Venezuela"
SIGLAS_INSTITUCION = "UCV"
NOMBRE_FACULTAD = "Facultad de Ciencias"
NOMBRE_LABORATORIO = "Laboratorio de Biofísica"
TITULO_APLICACION = "Inventario del Laboratorio de Biofísica"
SUBTITULO_INSTITUCIONAL = "IBE · Facultad de Ciencias · UCV"

#: Textos alternativos accesibles de cada logo (RF-4).
ALT_LOGO_UCV = NOMBRE_INSTITUCION
ALT_LOGO_CIENCIAS = f"{NOMBRE_FACULTAD} · {NOMBRE_INSTITUCION}"

#: Texto institucional legible cuando un logo falta o no puede mostrarse (RF-3).
TEXTO_FALLBACK_LOGO = f"{NOMBRE_INSTITUCION} · {NOMBRE_FACULTAD}"


def texto_alternativo_logo(ruta: str | None) -> str:
    """Devuelve el texto alternativo accesible que corresponde a un logo.

    Si la ruta no es una de las configuradas se devuelve el texto institucional
    general, de modo que nunca queda un texto vacío ni un literal técnico.
    """
    if ruta == LOGO_UCV:
        return ALT_LOGO_UCV
    if ruta == LOGO_CIENCIAS:
        return ALT_LOGO_CIENCIAS
    return TEXTO_FALLBACK_LOGO


def fallback_logo(ruta: str | None, disponible: bool = False) -> str:
    """Texto alternativo institucional para un logo ausente o que no carga (RF-3).

    `disponible` indica si la imagen configurada puede mostrarse. Cuando no hay
    ruta utilizable o la imagen falló, se devuelve el texto institucional general;
    en caso contrario se conserva el texto alternativo específico del logo.
    """
    if disponible and ruta is not None and ruta.strip():
        return texto_alternativo_logo(ruta.strip())
    return TEXTO_FALLBACK_LOGO
