"""Estructura responsive de la consulta (RF-1, RF-5, RF-7, RNF-3, RNF-5).

Escritorio (más de 768 px): barra lateral fija a la izquierda con los logos
institucionales de `branding.py` en un contenedor transparente y de tamaño
consistente, legible en claro y en oscuro sin fondo añadido, el
título de la aplicación, la navegación entre «Reactivos y Muestras» y
«Biblioteca» con sus conteos globales y, al pie, la fila con el chip de perfil
y el botón de tema, y el subtítulo institucional. La sección activa se resalta
con dos señales visuales y `aria-current` (RF-5, RF-12, RF-13).

Móvil (768 px o menos, incluido 375 px): la barra lateral se oculta y aparece
una barra superior fija de altura `3.5rem` con los logos escalados y un botón
de menú accesible; al pulsarlo se abre un `rx.drawer` con las mismas secciones
y conteos, y la fila de chip y botón de tema al pie. El drawer se cierra con
Escape, con un clic fuera o al elegir una sección y devuelve el foco al botón de
menú (RF-7, RF-14, RF-15). Toda la estructura evita el desplazamiento horizontal
con `min-width: 0` y `overflow-wrap: anywhere` (RNF-3).

Todos los colores usan las variables CSS de la paleta de tema con reserva clara
(`var(--tema-..., reserva)`), de modo que el layout sigue el modo activo en
escritorio, móvil, drawer y portales (RF-19, RF-20, RF-23).
"""

from __future__ import annotations

from typing import Any

import reflex as rx

from inventario_ibe import branding
from inventario_ibe.components.boton_tema import boton_tema
from inventario_ibe.components.marca import marca
from inventario_ibe.components.perfil_responsable import perfil_responsable
from inventario_ibe.consulta.filtros import SECCION_CATALOGOS

#: Ancho CSS de la barra lateral en escritorio.
ANCHO_SIDEBAR = "15rem"

#: Altura CSS de la barra superior fija en móvil (RF-14).
ALTURA_BARRA_MOVIL = "3.5rem"

#: Punto de corte en píxeles entre escritorio y móvil (RF-7, RNF-3).
UMBRAL_MOVIL = 768

#: Altura CSS uniforme de los logos institucionales en escritorio (RF-13).
ALTO_LOGO = "48px"

# Variables CSS de la paleta de tema con reserva clara (RF-19, RF-21, RF-23).
_TEMA_FONDO_PAGINA = "var(--tema-fondo-pagina, #E2E8F0)"
_TEMA_SUPERFICIE = "var(--tema-superficie, #F8FAFC)"
_TEMA_SUPERFICIE_HOVER = "var(--tema-superficie-hover, #E2E8F0)"
_TEMA_TEXTO_PRINCIPAL = "var(--tema-texto-principal, #0F172A)"
_TEMA_TEXTO_SECUNDARIO = "var(--tema-texto-secundario, #475569)"
_TEMA_BORDE = "var(--tema-borde, #7C8AA0)"
_TEMA_BORDE_FUERTE = "var(--tema-borde-fuerte, #56657A)"
_TEMA_ACENTO = "var(--tema-acento, #1D4E89)"
_TEMA_ACENTO_FUERTE = "var(--tema-acento-fuerte, #1C4A82)"
_TEMA_ACENTO_SUAVE = "var(--tema-acento-suave, #DDE4ED)"
_TEMA_ANILLO_FOCO = "var(--tema-anillo-foco, #1D4E89)"
_TEMA_OVERLAY = "var(--tema-overlay, rgba(15, 23, 42, 0.45))"

#: Identificador del botón de menú para devolver el foco tras cerrar el drawer.
_ID_BOTON_MENU = "boton-menu-drawer"

_ESTILOS_RESPONSIVE = f"""
:root, .radix-themes, body {{
  --default-font-family: var(--tema-fuente-sans, Inter, system-ui, -apple-system, "Segoe UI", Roboto, Arial, sans-serif) !important;
  --heading-font-family: var(--tema-fuente-sans, Inter, system-ui, -apple-system, "Segoe UI", Roboto, Arial, sans-serif) !important;
}}
html, body, h1, h2, h3, h4, h5, h6, p, span, div, button, input, select, textarea, label, th, td, dt, dd, li, a {{
  font-family: var(--tema-fuente-sans, Inter, system-ui, -apple-system, "Segoe UI", Roboto, Arial, sans-serif);
}}
html, body {{
  margin: 0;
  padding: 0;
}}
*, *::before, *::after {{
  box-sizing: border-box;
}}
.layout-boton-seccion {{
  border-color: transparent;
  background-color: transparent;
  color: {_TEMA_TEXTO_PRINCIPAL};
}}
.layout-boton-seccion[aria-current="page"] {{
  border-color: {_TEMA_ACENTO};
  background-color: {_TEMA_ACENTO_SUAVE};
  color: {_TEMA_ACENTO_FUERTE};
}}
html.dark .layout-boton-seccion[aria-current="page"] {{
  border-color: {_TEMA_ACENTO};
  background-color: {_TEMA_SUPERFICIE_HOVER};
  color: {_TEMA_TEXTO_PRINCIPAL};
}}
.layout-boton-seccion:focus-visible,
.layout-boton-menu:focus-visible {{
  outline: 2px solid {_TEMA_ANILLO_FOCO};
  outline-offset: 2px;
}}
.layout-logo img {{
  object-fit: contain;
}}
@media (max-width: {UMBRAL_MOVIL}px) {{
  .layout-sidebar {{ display: none !important; }}
  .layout-barra-superior {{ display: flex !important; }}
  .layout-logo {{
    max-width: 100%;
    min-width: 0;
  }}
  .layout-logo img {{
    width: auto !important;
    height: var(--tema-espaciado-32, 32px) !important;
    max-width: 100% !important;
    object-fit: contain;
  }}
  button, input, select, textarea, [role="combobox"], [role="switch"] {{
    min-height: var(--tema-altura-control-movil, 44px) !important;
  }}
  .layout-contenido {{
    margin-left: 0 !important;
    margin-top: {ALTURA_BARRA_MOVIL} !important;
    width: 100% !important;
  }}
}}
@media (min-width: {UMBRAL_MOVIL + 1}px) {{
  .layout-barra-superior {{ display: none !important; }}
  .layout-sidebar {{ display: flex !important; }}
  .layout-contenido {{
    margin-left: {ANCHO_SIDEBAR} !important;
    margin-top: 0 !important;
    width: calc(100% - {ANCHO_SIDEBAR}) !important;
  }}
}}
"""

_JS_DEVOLVER_FOCO_MENU = (
    f"var b = document.getElementById('{_ID_BOTON_MENU}');"
    " if (b) { b.focus(); }"
)

#: Mensajes visibles en español para estados de carga, error y vacío (RNF-5).
TEXTO_CARGANDO = "Cargando el inventario…"
TEXTO_INVENTARIO_VACIO_REACTIVOS = "No hay reactivos ni muestras registrados."
TEXTO_INVENTARIO_VACIO_BIBLIOTECA = "No hay materiales bibliográficos registrados."


def _conteo_legible(valor: Any) -> Any:
    """Muestra un conteo global o `—` cuando no hay datos disponibles (RF-47)."""
    if isinstance(valor, rx.Var):
        texto = valor.to(str)
        return rx.cond(valor.is_none(), "—", texto)
    return "—" if valor is None else str(valor)


def _abierto_para_instancia(
    abierto: Any,
    instancia: Any,
    nombre: str,
) -> Any:
    """Abierto solo en la instancia dueña del popover (una por viewport, RF-19)."""
    if instancia is None:
        return abierto
    return rx.cond(instancia == nombre, abierto, False)


def _logos() -> list[rx.Component]:
    """Logos institucionales a 48 px en escritorio con texto alternativo (RF-13)."""
    return [
        marca(
            ruta=branding.LOGO_UCV,
            ancho=ALTO_LOGO,
            alto=ALTO_LOGO,
            class_name="layout-logo",
        ),
        marca(
            ruta=branding.LOGO_CIENCIAS,
            ancho=ALTO_LOGO,
            alto=ALTO_LOGO,
            class_name="layout-logo",
        ),
    ]


def _contenedor_logos(
    *,
    gap: str = "var(--tema-espaciado-8, 8px)",
    estilo_extra: dict[str, Any] | None = None,
) -> rx.Component:
    """Contenedor transparente de los logos institucionales (RF-17).

    Los logos se muestran con un tamaño uniforme y `object-fit: contain` sobre
    la superficie de la cabecera, sin fondo ni tratamiento especial en modo
    oscuro. El texto de respaldo de `marca.py` conserva su color base
    `texto_principal`, con contraste AA en ambos modos. Los assets y
    `branding.py` no cambian.
    """
    estilo: dict[str, Any] = {
        "display": "flex",
        "align_items": "center",
        "gap": gap,
        "width": "fit-content",
        "max_width": "100%",
        "min_width": "0",
        "background_color": "transparent",
        "box_sizing": "border-box",
    }
    if estilo_extra:
        estilo.update(estilo_extra)
    return rx.el.div(
        *_logos(),
        style=estilo,
    )


def titulo_seccion(
    texto: str, *, id_elemento: str | None = None
) -> rx.Component:
    """Cabecera de la sección activa con su título en español (RNF-5).

    `id_elemento` opcional fija el `id` del `h1` para usarlo como destino de
    foco (por ejemplo, al volver de un diálogo cuando el control que lo abrió
    quedó deshabilitado).
    """
    propiedades: dict[str, Any] = {}
    if id_elemento is not None:
        propiedades["id"] = id_elemento
        # Permite que el título reciba el foco por programa (RF-15 de la spec 008).
        propiedades["tab_index"] = -1
    return rx.el.h1(
        texto,
        style={
            "margin": "0 0 var(--tema-espaciado-12, 12px)",
            "color": _TEMA_TEXTO_PRINCIPAL,
            "font_size": "var(--tema-texto-nivel-1, 22px)",
            "font_weight": "var(--tema-peso-semi, 600)",
            "letter_spacing": "-0.02em",
            "line_height": "1.2",
            "min_width": "0",
            "overflow_wrap": "anywhere",
        },
        **propiedades,
    )


def _boton_seccion(
    etiqueta: str,
    conteo: Any,
    activa: Any,
    on_click: Any,
    *,
    mostrar_conteo: bool = True,
) -> rx.Component:
    """Botón de navegación de sección con conteo global y estado activo (RF-5, RF-1).

    La sección activa se marca con dos señales visuales (borde y fondo de
    color) y un estado accesible (`aria-current="page"`). Con
    `mostrar_conteo=False` se omite el contador (sección «Catálogos»).
    """
    estilo: dict[str, Any] = {
        "display": "flex",
        "align_items": "center",
        "justify_content": "space-between",
        "gap": "var(--tema-espaciado-8, 8px)",
        "width": "100%",
        "min_width": "0",
        "min_height": "var(--tema-altura-control-escritorio, 36px)",
        "padding": "var(--tema-espaciado-8, 8px) var(--tema-espaciado-12, 12px)",
        "border_radius": "var(--tema-radio-control, 6px)",
        "border": "1px solid",
        "font_size": "var(--tema-texto-nivel-3, 14px)",
        "font_weight": "var(--tema-peso-medio, 500)",
        "cursor": "pointer",
        "text_align": "left",
    }

    contenido: list[rx.Component] = [
        rx.el.span(
            etiqueta,
            style={"flex": "1 1 auto", "min_width": "0", "overflow_wrap": "anywhere"},
        )
    ]
    if mostrar_conteo:
        contenido.append(
            rx.el.span(
                _conteo_legible(conteo),
                style={
                    "flex_shrink": 0,
                    "font_size": "var(--tema-texto-nivel-4, 12px)",
                    "font_weight": "var(--tema-peso-medio, 500)",
                    "color": _TEMA_TEXTO_SECUNDARIO,
                },
            )
        )

    return rx.el.button(
        *contenido,
        type="button",
        class_name="layout-boton-seccion",
        on_click=on_click,
        custom_attrs={
            "aria-current": rx.cond(activa, "page", "false"),
        },
        style=estilo,
    )


def navegacion_secciones(
    seccion_activa: Any,
    conteo_reactivos: Any,
    conteo_biblioteca: Any,
    on_seleccionar: Any,
    conteo_historial: Any = None,
) -> list[rx.Component]:
    """Botones de navegación de las cuatro secciones; Catálogos sin contador (RF-1)."""
    return [
        _boton_seccion(
            "Reactivos y Muestras",
            conteo_reactivos,
            seccion_activa == "reactivos",
            on_seleccionar("reactivos"),
        ),
        _boton_seccion(
            "Biblioteca",
            conteo_biblioteca,
            seccion_activa == "biblioteca",
            on_seleccionar("biblioteca"),
        ),
        _boton_seccion(
            "Historial de Cambios",
            conteo_historial,
            seccion_activa == "historial",
            on_seleccionar("historial"),
        ),
        _boton_seccion(
            "Catálogos",
            None,
            seccion_activa == SECCION_CATALOGOS,
            on_seleccionar(SECCION_CATALOGOS),
            mostrar_conteo=False,
        ),
    ]


def barra_lateral(
    seccion_activa: Any,
    conteo_reactivos: Any,
    conteo_biblioteca: Any,
    on_seleccionar: Any,
    *,
    conteo_historial: Any = None,
    responsables: Any = None,
    responsable_nombre: Any = None,
    responsable_entrada: Any = None,
    responsable_error: Any = None,
    responsable_abierto: Any = None,
    on_abrir_popover_responsable: Any = None,
    on_cerrar_popover_responsable: Any = None,
    on_seleccionar_responsable: Any = None,
    on_cambiar_responsable_entrada: Any = None,
    on_agregar_responsable: Any = None,
    on_renombrar_responsable: Any = None,
    on_eliminar_responsable: Any = None,
    responsable_instancia: Any = None,
) -> rx.Component:
    """Barra lateral fija de escritorio (RF-1, RF-5, RF-12, RF-13).

    Orden: logos, título, navegación y pie con el chip de perfil del
    responsable con popover, botón de tema sol/luna y subtítulo
    institucional. Se oculta a 768 px o menos mediante CSS; el comportamiento
    móvil lo cubren `barra_superior_movil` y `drawer_movil`. El pie usa
    `margin-top: auto`; si falta altura, la barra lateral hace scroll interno
    sin desplazar la página.
    """
    return rx.el.aside(
        rx.el.div(
            _contenedor_logos(gap="var(--tema-espaciado-8, 8px)"),
            style={
                "display": "flex",
                "align_items": "center",
                "gap": "var(--tema-espaciado-8, 8px)",
                "width": "100%",
                "min_width": "0",
                "padding": "var(--tema-espaciado-16, 16px) var(--tema-espaciado-16, 16px) var(--tema-espaciado-12, 12px)",
            },
        ),
        rx.el.p(
            branding.TITULO_APLICACION,
            style={
                "margin": "0",
                "padding": "0 var(--tema-espaciado-16, 16px) var(--tema-espaciado-12, 12px)",
                "color": _TEMA_TEXTO_PRINCIPAL,
                "font_size": "var(--tema-texto-nivel-1, 22px)",
                "font_weight": "var(--tema-peso-semi, 600)",
                "letter_spacing": "-0.02em",
                "line_height": "1.2",
                "min_width": "0",
                "overflow_wrap": "anywhere",
            },
        ),
        rx.el.nav(
            *navegacion_secciones(
                seccion_activa,
                conteo_reactivos,
                conteo_biblioteca,
                on_seleccionar,
                conteo_historial=conteo_historial,
            ),
            custom_attrs={"aria-label": "Secciones del inventario"},
            style={
                "display": "flex",
                "flex_direction": "column",
                "gap": "var(--tema-espaciado-8, 8px)",
                "width": "100%",
                "min_width": "0",
                "padding": "0 var(--tema-espaciado-12, 12px)",
            },
        ),
        rx.el.div(
            rx.el.div(
                rx.el.div(
                    perfil_responsable(
                        nombre=responsable_nombre,
                        responsables=responsables,
                        entrada=responsable_entrada,
                        error=responsable_error,
                        abierto=_abierto_para_instancia(
                            responsable_abierto,
                            responsable_instancia,
                            "sidebar",
                        ),
                        on_abrir=on_abrir_popover_responsable,
                        on_cerrar=on_cerrar_popover_responsable,
                        on_seleccionar=on_seleccionar_responsable,
                        on_cambiar_entrada=on_cambiar_responsable_entrada,
                        on_agregar=on_agregar_responsable,
                        on_renombrar=on_renombrar_responsable,
                        on_eliminar=on_eliminar_responsable,
                        id_prefijo="responsable-sidebar",
                    ),
                    style={"flex": "1 1 auto", "min_width": "0"},
                ),
                boton_tema(id_prefijo="boton-tema-sidebar"),
                class_name="layout-pie-fila",
                style={
                    "display": "flex",
                    "flex_direction": "row",
                    "align_items": "center",
                    "gap": "var(--tema-espaciado-8, 8px)",
                    "width": "100%",
                    "min_width": "0",
                },
            ),
            rx.el.p(
                branding.SUBTITULO_INSTITUCIONAL,
                style={
                    "margin": "0",
                    "color": _TEMA_TEXTO_SECUNDARIO,
                    "font_size": "var(--tema-texto-nivel-4, 12px)",
                    "line_height": "1.25",
                    "min_width": "0",
                    "overflow_wrap": "anywhere",
                },
            ),
            class_name="layout-pie-sidebar",
            style={
                "display": "flex",
                "flex_direction": "column",
                "gap": "var(--tema-espaciado-12, 12px)",
                "margin_top": "auto",
                "padding": "var(--tema-espaciado-12, 12px) var(--tema-espaciado-16, 16px) var(--tema-espaciado-16, 16px)",
                "width": "100%",
                "min_width": "0",
            },
        ),
        class_name="layout-sidebar",
        custom_attrs={"aria-label": "Navegación principal"},
        style={
            "position": "fixed",
            "top": "0",
            "left": "0",
            "bottom": "0",
            "display": "flex",
            "flex_direction": "column",
            "width": ANCHO_SIDEBAR,
            "min_width": "0",
            "min_height": "0",
            "background_color": _TEMA_SUPERFICIE,
            "border_right": f"1px solid {_TEMA_BORDE}",
            "overflow_y": "auto",
            "overflow_x": "hidden",
            "box_sizing": "border-box",
        },
    )


def barra_superior_movil(
    drawer_abierto: Any,
    on_abrir_drawer: Any,
) -> rx.Component:
    """Barra superior fija de móvil con logos escalados y botón de menú (RF-14, RF-21)."""
    return rx.el.header(
        _contenedor_logos(
            gap="var(--tema-espaciado-8, 8px)",
            estilo_extra={"flex": "0 1 auto"},
        ),
        rx.el.div(
            rx.el.button(
                "Menú",
                id=_ID_BOTON_MENU,
                type="button",
                class_name="layout-boton-menu",
                on_click=on_abrir_drawer,
                custom_attrs={
                    "aria-expanded": rx.cond(drawer_abierto, "true", "false"),
                    "aria-haspopup": "dialog",
                    "aria-label": "Abrir menú de navegación",
                },
                style={
                    "display": "flex",
                    "align_items": "center",
                    "justify_content": "center",
                    "min_height": "var(--tema-altura-control-escritorio, 36px)",
                    "min_width": "2.75rem",
                    "padding": "var(--tema-espaciado-8, 8px) var(--tema-espaciado-16, 16px)",
                    "border": "1px solid",
                    "border_color": _TEMA_BORDE_FUERTE,
                    "border_radius": "var(--tema-radio-control, 6px)",
                    "background_color": _TEMA_SUPERFICIE,
                    "color": _TEMA_TEXTO_PRINCIPAL,
                    "font_family": "inherit",
                    "font_size": "var(--tema-texto-nivel-3, 14px)",
                    "font_weight": "var(--tema-peso-medio, 500)",
                    "cursor": "pointer",
                    "flex_shrink": 0,
                },
            ),
            style={
                "display": "flex",
                "align_items": "center",
                "gap": "var(--tema-espaciado-8, 8px)",
                "margin_left": "auto",
                "min_width": "0",
                "flex_shrink": 0,
            },
        ),
        class_name="layout-barra-superior",
        style={
            "position": "fixed",
            "top": "0",
            "left": "0",
            "right": "0",
            "display": "flex",
            "align_items": "center",
            "justify_content": "space-between",
            "gap": "var(--tema-espaciado-8, 8px)",
            "width": "100%",
            "min_width": "0",
            "height": ALTURA_BARRA_MOVIL,
            "min_height": ALTURA_BARRA_MOVIL,
            "max_height": ALTURA_BARRA_MOVIL,
            "padding": "var(--tema-espaciado-8, 8px) var(--tema-espaciado-12, 12px)",
            "background_color": _TEMA_SUPERFICIE,
            "border_bottom": f"1px solid {_TEMA_BORDE}",
            "z_index": 30,
            "box_sizing": "border-box",
        },
    )


def drawer_movil(
    abierto: Any,
    seccion_activa: Any,
    conteo_reactivos: Any,
    conteo_biblioteca: Any,
    on_seleccionar: Any,
    on_cerrar: Any,
    *,
    conteo_historial: Any = None,
    responsables: Any = None,
    responsable_nombre: Any = None,
    responsable_entrada: Any = None,
    responsable_error: Any = None,
    responsable_abierto: Any = None,
    on_abrir_popover_responsable: Any = None,
    on_cerrar_popover_responsable: Any = None,
    on_seleccionar_responsable: Any = None,
    on_cambiar_responsable_entrada: Any = None,
    on_agregar_responsable: Any = None,
    on_renombrar_responsable: Any = None,
    on_eliminar_responsable: Any = None,
    responsable_instancia: Any = None,
) -> rx.Component:
    """Panel lateral desplegable de móvil con el pie al fondo (RF-7, RF-15, RF-16, RF-20).

    `rx.drawer` se cierra con Escape y con un clic fuera de él (comportamiento
    nativo del componente Radix subyacente); al elegir una sección el
    `on_click` correspondiente cierra el drawer desde el estado y un script
    mínimo devuelve el foco al botón de menú.
    """
    contenido = rx.el.nav(
        rx.el.div(
            _contenedor_logos(gap="var(--tema-espaciado-8, 8px)"),
            style={
                "display": "flex",
                "align_items": "center",
                "gap": "var(--tema-espaciado-8, 8px)",
                "min_width": "0",
                "padding": "0 0 var(--tema-espaciado-12, 12px)",
            },
        ),
        rx.drawer.title(
            branding.TITULO_APLICACION,
            style={
                "margin": "0",
                "padding": "0 0 var(--tema-espaciado-8, 8px)",
                "color": _TEMA_TEXTO_PRINCIPAL,
                "font_size": "var(--tema-texto-nivel-1, 22px)",
                "font_weight": "var(--tema-peso-semi, 600)",
                "letter_spacing": "-0.02em",
                "line_height": "1.2",
                "min_width": "0",
                "overflow_wrap": "anywhere",
            },
        ),
        *navegacion_secciones(
            seccion_activa,
            conteo_reactivos,
            conteo_biblioteca,
            on_seleccionar,
            conteo_historial=conteo_historial,
        ),
        rx.el.div(
            rx.el.div(
                rx.el.div(
                    perfil_responsable(
                        nombre=responsable_nombre,
                        responsables=responsables,
                        entrada=responsable_entrada,
                        error=responsable_error,
                        abierto=_abierto_para_instancia(
                            responsable_abierto,
                            responsable_instancia,
                            "drawer",
                        ),
                        on_abrir=on_abrir_popover_responsable,
                        on_cerrar=on_cerrar_popover_responsable,
                        on_seleccionar=on_seleccionar_responsable,
                        on_cambiar_entrada=on_cambiar_responsable_entrada,
                        on_agregar=on_agregar_responsable,
                        on_renombrar=on_renombrar_responsable,
                        on_eliminar=on_eliminar_responsable,
                        id_prefijo="responsable-drawer",
                    ),
                    style={"flex": "1 1 auto", "min_width": "0"},
                ),
                boton_tema(id_prefijo="boton-tema-drawer"),
                class_name="layout-pie-fila",
                style={
                    "display": "flex",
                    "flex_direction": "row",
                    "align_items": "center",
                    "gap": "var(--tema-espaciado-8, 8px)",
                    "width": "100%",
                    "min_width": "0",
                },
            ),
            rx.drawer.description(
                branding.SUBTITULO_INSTITUCIONAL,
                style={
                    "margin": "0",
                    "color": _TEMA_TEXTO_SECUNDARIO,
                    "font_size": "var(--tema-texto-nivel-4, 12px)",
                    "min_width": "0",
                    "overflow_wrap": "anywhere",
                },
            ),
            style={
                "display": "flex",
                "flex_direction": "column",
                "gap": "var(--tema-espaciado-12, 12px)",
                "width": "100%",
                "min_width": "0",
                "margin_top": "auto",
                "padding_top": "var(--tema-espaciado-12, 12px)",
                "border_top": f"1px solid {_TEMA_BORDE}",
            },
        ),
        custom_attrs={"aria-label": "Secciones del inventario"},
        style={
            "display": "flex",
            "flex_direction": "column",
            "gap": "var(--tema-espaciado-8, 8px)",
            "flex": "1 1 auto",
            "width": "100%",
            "min_width": "0",
            "height": "100%",
            "min_height": "100%",
            "box_sizing": "border-box",
            "padding": "var(--tema-espaciado-16, 16px) var(--tema-espaciado-12, 12px)",
            "overflow_y": "auto",
            "color": _TEMA_TEXTO_PRINCIPAL,
        },
    )

    abierto_drawer = _abierto_para_instancia(
        responsable_abierto,
        responsable_instancia,
        "drawer",
    )
    if isinstance(abierto_drawer, rx.Var):
        dismissible = rx.cond(abierto_drawer, False, True)
    else:
        dismissible = not bool(abierto_drawer)

    return rx.drawer.root(
        rx.drawer.portal(
            rx.drawer.overlay(
                style={
                    "background_color": _TEMA_OVERLAY,
                }
            ),
            rx.drawer.content(
                contenido,
                on_close_auto_focus=rx.call_script(_JS_DEVOLVER_FOCO_MENU),
                style={
                    "display": "flex",
                    "flex_direction": "column",
                    "width": "min(80vw, 18rem)",
                    "max_width": "100vw",
                    "min_width": "0",
                    "height": "100%",
                    "background_color": _TEMA_SUPERFICIE,
                    "color": _TEMA_TEXTO_PRINCIPAL,
                    "border_right": f"1px solid {_TEMA_BORDE}",
                    "overflow_y": "auto",
                    "box_sizing": "border-box",
                },
            ),
        ),
        open=abierto,
        on_open_change=on_cerrar,
        dismissible=dismissible,
        direction="left",
    )


def estructura_consulta(
    seccion_activa: Any,
    drawer_abierto: Any,
    conteo_reactivos: Any,
    conteo_biblioteca: Any,
    on_seleccionar_seccion: Any,
    on_abrir_drawer: Any,
    on_cerrar_drawer: Any,
    contenido_seccion: rx.Component | None = None,
    *,
    conteo_historial: Any = None,
    responsables: Any = None,
    responsable_nombre: Any = None,
    responsable_entrada: Any = None,
    responsable_error: Any = None,
    responsable_abierto: Any = None,
    on_abrir_popover_responsable: Any = None,
    on_cerrar_popover_responsable: Any = None,
    on_seleccionar_responsable: Any = None,
    on_cambiar_responsable_entrada: Any = None,
    on_agregar_responsable: Any = None,
    on_renombrar_responsable: Any = None,
    on_eliminar_responsable: Any = None,
    responsable_instancia: Any = None,
) -> rx.Component:
    """Estructura completa de la página de consulta (RF-1 a RF-7, RF-12 a RF-15).

    Compone la barra lateral de escritorio, la barra superior y el drawer de
    móvil, y el contenido de la sección activa. El chip de perfil del
    responsable con su popover se monta en el pie de la barra lateral y en el
    drawer. Los estilos responsivos alternan entre `.layout-sidebar` y
    `.layout-barra-superior` según el ancho de la ventana: solo una versión del
    chip queda visible y accesible.
    """
    seccion = contenido_seccion if contenido_seccion is not None else rx.el.div()

    lateral = barra_lateral(
        seccion_activa,
        conteo_reactivos,
        conteo_biblioteca,
        on_seleccionar_seccion,
        conteo_historial=conteo_historial,
        responsables=responsables,
        responsable_nombre=responsable_nombre,
        responsable_entrada=responsable_entrada,
        responsable_error=responsable_error,
        responsable_abierto=responsable_abierto,
        on_abrir_popover_responsable=on_abrir_popover_responsable,
        on_cerrar_popover_responsable=on_cerrar_popover_responsable,
        on_seleccionar_responsable=on_seleccionar_responsable,
        on_cambiar_responsable_entrada=on_cambiar_responsable_entrada,
        on_agregar_responsable=on_agregar_responsable,
        on_renombrar_responsable=on_renombrar_responsable,
        on_eliminar_responsable=on_eliminar_responsable,
        responsable_instancia=responsable_instancia,
    )
    superior = barra_superior_movil(drawer_abierto, on_abrir_drawer)
    panel = drawer_movil(
        drawer_abierto,
        seccion_activa,
        conteo_reactivos,
        conteo_biblioteca,
        on_seleccionar_seccion,
        on_cerrar_drawer,
        conteo_historial=conteo_historial,
        responsables=responsables,
        responsable_nombre=responsable_nombre,
        responsable_entrada=responsable_entrada,
        responsable_error=responsable_error,
        responsable_abierto=responsable_abierto,
        on_abrir_popover_responsable=on_abrir_popover_responsable,
        on_cerrar_popover_responsable=on_cerrar_popover_responsable,
        on_seleccionar_responsable=on_seleccionar_responsable,
        on_cambiar_responsable_entrada=on_cambiar_responsable_entrada,
        on_agregar_responsable=on_agregar_responsable,
        on_renombrar_responsable=on_renombrar_responsable,
        on_eliminar_responsable=on_eliminar_responsable,
        responsable_instancia=responsable_instancia,
    )

    return rx.el.div(
        rx.el.style(_ESTILOS_RESPONSIVE),
        lateral,
        superior,
        panel,
        rx.el.main(
            seccion,
            custom_attrs={"aria-label": "Contenido de la sección"},
            class_name="layout-contenido",
            style={
                "width": "100%",
                "max_width": "100%",
                "min_width": "0",
                "margin": "0",
                # Reserva espacio inferior para que la marca fija de Reflex no
                # tape la paginación ni otros controles al final de la página.
                "padding": "0 0 var(--tema-espaciado-32, 32px)",
                "box_sizing": "border-box",
                "overflow_wrap": "anywhere",
            },
        ),
        style={
            "display": "flex",
            "flex_direction": "column",
            "width": "100%",
            "max_width": "100%",
            "min_width": "0",
            "min_height": "100vh",
            "box_sizing": "border-box",
            "background_color": _TEMA_FONDO_PAGINA,
            "color": _TEMA_TEXTO_PRINCIPAL,
            "overflow_wrap": "anywhere",
        },
    )
