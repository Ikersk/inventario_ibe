"""Componente de logo institucional configurable (RF-1 a RF-4, RNF-7).

Consume las rutas, textos alternativos y el texto de fallback de
`inventario_ibe.branding`. La imagen se muestra con su `alt` accesible; si la
ruta falta desde el inicio se muestra directamente el texto institucional, y si
la imagen no puede cargarse en el navegador su evento `onError` oculta la imagen
y descubre el mismo texto de fallback sin dejar un icono roto.

El fallback en tiempo de ejecución se dispara con el evento `onError` del
`<img>` (`rx.el.img`), que ejecuta una función de cliente mínima: oculta la
imagen rota y muestra el `<span>` hermano con el texto de
`branding.fallback_logo`. El parámetro `on_error` se conserva en la firma por
compatibilidad, sin ejecutarse en el cliente.
"""

from __future__ import annotations

from typing import Any

import reflex as rx

from inventario_ibe import branding

#: Función de cliente que muestra el texto alternativo cuando el logo falla (RF-3).
_JS_FALLBACK_LOGO = (
    "(event) => {"
    " var img = event.currentTarget;"
    " var fb = img.nextElementSibling;"
    " if (fb) { fb.style.display = 'inline-block'; }"
    " img.style.display = 'none';"
    " }"
)

_ESTILO_CONTENEDOR = {
    "display": "inline-flex",
    "align_items": "center",
    "justify_content": "center",
    "max_width": "100%",
    "min_width": "0",
    "line_height": "1.15",
}

_ESTILO_FALLBACK_BASE = {
    "font_size": "var(--tema-texto-nivel-4, 12px)",
    "font_weight": "var(--tema-peso-medio, 500)",
    "line_height": "1.15",
    "max_width": "100%",
    "overflow_wrap": "anywhere",
    "text_align": "center",
    "color": "var(--tema-texto-principal, #0F172A)",
}


def marca(
    ruta: str | None = branding.LOGO_UCV,
    alt: str | None = None,
    *,
    ancho: str = "40px",
    alto: str | None = None,
    texto_fallback: str | None = None,
    class_name: str | None = None,
    on_error: Any = None,
) -> rx.Component:
    """Muestra un logo institucional con texto alternativo y fallback legible.

    Args:
        ruta: Ruta pública del logo. Por defecto, la constante de la UCV en
            `branding.py`; para la Facultad de Ciencias pase
            `branding.LOGO_CIENCIAS`. Una cadena vacía o `None` fuerza el
            fallback de texto.
        alt: Texto alternativo accesible; si se omite o queda vacío se usa el
            texto institucional que corresponde a la ruta en `branding.py`.
        ancho: Ancho CSS del logo (por ejemplo `"40px"` o `"2.5rem"`).
        alto: Alto CSS del logo; si se omite usa el mismo valor que `ancho`.
        texto_fallback: Texto visible cuando el logo falta o falla; por defecto
            el texto institucional de `branding.fallback_logo`.
        class_name: Clase CSS opcional para el contenedor.
        on_error: Parámetro reservado por compatibilidad; el fallback se
            resuelve en el cliente.
    """
    alto_efectivo = alto if alto is not None else ancho
    ruta_limpia = ruta.strip() if isinstance(ruta, str) else ""

    alt_limpio = alt.strip() if isinstance(alt, str) else ""
    texto_alt = alt_limpio or branding.texto_alternativo_logo(ruta_limpia or None)

    fallback = (
        texto_fallback
        if texto_fallback is not None and texto_fallback.strip()
        else branding.fallback_logo(ruta_limpia or None, disponible=False)
    )

    estilo_contenedor = dict(_ESTILO_CONTENEDOR)

    if not ruta_limpia:
        estilo_visible = dict(_ESTILO_FALLBACK_BASE)
        estilo_visible["display"] = "inline-block"
        return rx.el.div(
            rx.el.span(
                fallback,
                style=estilo_visible,
                custom_attrs={"data-marca-fallback": "true"},
            ),
            class_name=class_name,
            style=estilo_contenedor,
        )

    estilo_imagen = {
        "width": ancho,
        "height": alto_efectivo,
        "max_width": "100%",
        "object_fit": "contain",
        "display": "block",
        "flex_shrink": 0,
    }
    estilo_fallback_oculto = dict(_ESTILO_FALLBACK_BASE)
    estilo_fallback_oculto["display"] = "none"

    # La función de cliente en `onError` debe ser una función real para React;
    # un EventSpec en `custom_attrs` se serializa como objeto y provoca un error
    # de consola. El callback opcional `on_error` se conserva en la firma por
    # compatibilidad, sin ejecutarse en el cliente.
    _ = on_error

    return rx.el.div(
        rx.el.img(
            src=ruta_limpia,
            alt=texto_alt,
            style=estilo_imagen,
            custom_attrs={"onError": rx.Var(_js_expr=_JS_FALLBACK_LOGO)},
        ),
        rx.el.span(
            fallback,
            style=estilo_fallback_oculto,
            custom_attrs={"data-marca-fallback": "true"},
        ),
        class_name=class_name,
        style=estilo_contenedor,
    )
