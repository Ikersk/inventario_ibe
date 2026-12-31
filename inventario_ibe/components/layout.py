"""Estructura responsive de la consulta (RF-1, RF-5, RF-7, RNF-3, RNF-5).

Escritorio (más de 768 px): barra lateral fija a la izquierda con los logos
institucionales de `branding.py` sobre una placa visible solo en modo oscuro, el
título de la aplicación, la navegación entre «Reactivos y Muestras» y
«Biblioteca» con sus conteos globales y, al pie, el selector de tema completo y
el subtítulo institucional. La sección activa se resalta con dos señales
visuales y `aria-current` (RF-5, RF-12, RF-13).

Móvil (768 px o menos, incluido 375 px): la barra lateral se oculta y aparece
una barra superior fija de altura `3.5rem` con los logos, el selector de tema
compacto y un botón de menú accesible; al pulsarlo se abre un `rx.drawer` con
las mismas secciones y conteos, sin selector de tema. El drawer se cierra con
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
from inventario_ibe.components.marca import marca
from inventario_ibe.components.selector_responsable import selector_responsable
from inventario_ibe.components.selector_tema import selector_tema

#: Ancho CSS de la barra lateral en escritorio.
ANCHO_SIDEBAR = "15rem"

#: Altura CSS de la barra superior fija en móvil (RF-14).
ALTURA_BARRA_MOVIL = "3.5rem"

#: Punto de corte en píxeles entre escritorio y móvil (RF-7, RNF-3).
UMBRAL_MOVIL = 768

# Variables CSS de la paleta de tema con reserva clara (RF-19, RF-21, RF-23).
_TEMA_FONDO_PAGINA = "var(--tema-fondo-pagina, #F3F4F6)"
_TEMA_SUPERFICIE = "var(--tema-superficie, #FFFFFF)"
_TEMA_TEXTO_PRINCIPAL = "var(--tema-texto-principal, #111827)"
_TEMA_TEXTO_SECUNDARIO = "var(--tema-texto-secundario, #4B5563)"
_TEMA_BORDE = "var(--tema-borde, #D1D5DB)"
_TEMA_BORDE_FUERTE = "var(--tema-borde-fuerte, #6B7280)"
_TEMA_ACENTO = "var(--tema-acento, #1D4ED8)"
_TEMA_ACENTO_FUERTE = "var(--tema-acento-fuerte, #1E3A8A)"
_TEMA_ACENTO_SUAVE = "var(--tema-acento-suave, #DBEAFE)"
_TEMA_ANILLO_FOCO = "var(--tema-anillo-foco, #1D4ED8)"
_TEMA_OVERLAY = "var(--tema-overlay, rgba(17, 24, 39, 0.45))"
_TEMA_PLACA_LOGOS = "var(--tema-placa-logos-fondo, #F8FAFC)"

#: Identificador del botón de menú para devolver el foco tras cerrar el drawer.
_ID_BOTON_MENU = "boton-menu-drawer"

_ESTILOS_RESPONSIVE = f"""
html, body {{
  margin: 0;
  padding: 0;
}}
*, *::before, *::after {{
  box-sizing: border-box;
}}
html.dark .placa-logos {{
  padding: 0.3rem 0.45rem;
  border-radius: 8px;
  background-color: {_TEMA_PLACA_LOGOS};
  box-sizing: border-box;
}}
html.dark .placa-logos [data-marca-fallback] {{
  color: var(--tema-fondo-pagina, #0F172A);
}}
.layout-boton-seccion:focus-visible,
.layout-boton-menu:focus-visible {{
  outline: 2px solid {_TEMA_ANILLO_FOCO};
  outline-offset: 2px;
}}
.layout-aviso-responsable {{
  display: none;
}}
@media (max-width: {UMBRAL_MOVIL}px) {{
  .layout-aviso-responsable {{
    display: block;
  }}
  .layout-sidebar {{ display: none !important; }}
  .layout-barra-superior {{ display: flex !important; }}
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


def _logos(escritorio: bool) -> list[rx.Component]:
    """Logos institucionales con su texto alternativo accesible (RF-1, RF-4)."""
    ancho = "2.75rem" if escritorio else "2rem"
    return [
        marca(ruta=branding.LOGO_UCV, ancho=ancho),
        marca(ruta=branding.LOGO_CIENCIAS, ancho=ancho),
    ]


def _placa_logos(
    escritorio: bool,
    *,
    gap: str = "0.4rem",
    estilo_extra: dict[str, Any] | None = None,
) -> rx.Component:
    """Envuelve los logos en `.placa-logos` para la placa de modo oscuro (RF-23).

    En modo claro el contenedor no añade fondo ni cambio visual; en modo oscuro
    `html.dark .placa-logos` aplica `placa_logos_fondo`, padding y radio solo
    detrás de los logos. Los assets y `branding.py` no cambian.
    """
    estilo: dict[str, Any] = {
        "display": "flex",
        "align_items": "center",
        "gap": gap,
        "width": "fit-content",
        "max_width": "100%",
        "min_width": "0",
        "box_sizing": "border-box",
    }
    if estilo_extra:
        estilo.update(estilo_extra)
    return rx.el.div(
        *_logos(escritorio),
        class_name="placa-logos",
        style=estilo,
    )


def titulo_seccion(texto: str) -> rx.Component:
    """Cabecera de la sección activa con su título en español (RNF-5)."""
    return rx.el.h1(
        texto,
        style={
            "margin": "0 0 0.75rem",
            "color": _TEMA_TEXTO_PRINCIPAL,
            "font_size": "1.375rem",
            "font_weight": "700",
            "letter_spacing": "-0.01em",
            "line_height": "1.2",
            "min_width": "0",
            "overflow_wrap": "anywhere",
        },
    )


def _boton_seccion(
    etiqueta: str,
    conteo: Any,
    activa: Any,
    on_click: Any,
) -> rx.Component:
    """Botón de navegación de sección con conteo global y estado activo (RF-5).

    La sección activa se marca con dos señales visuales (borde y fondo de
    color) y un estado accesible (`aria-current="page"`).
    """
    estilo: dict[str, Any] = {
        "display": "flex",
        "align_items": "center",
        "justify_content": "space-between",
        "gap": "0.5rem",
        "width": "100%",
        "min_width": "0",
        "min_height": "2.75rem",
        "padding": "0.6rem 0.75rem",
        "border_radius": "8px",
        "border": "1px solid",
        "font_size": "0.875rem",
        "font_weight": "600",
        "cursor": "pointer",
        "text_align": "left",
        "border_color": rx.cond(activa, _TEMA_ACENTO, "transparent"),
        "background_color": rx.cond(activa, _TEMA_ACENTO_SUAVE, "transparent"),
        "color": rx.cond(activa, _TEMA_ACENTO_FUERTE, _TEMA_TEXTO_PRINCIPAL),
    }

    return rx.el.button(
        rx.el.span(
            etiqueta,
            style={"flex": "1 1 auto", "min_width": "0", "overflow_wrap": "anywhere"},
        ),
        rx.el.span(
            _conteo_legible(conteo),
            style={
                "flex_shrink": 0,
                "font_size": "0.8125rem",
                "font_weight": "700",
                "color": _TEMA_TEXTO_SECUNDARIO,
            },
        ),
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
    """Botones de navegación de las tres secciones con su conteo global (RF-5)."""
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
    ]


def barra_lateral(
    seccion_activa: Any,
    conteo_reactivos: Any,
    conteo_biblioteca: Any,
    on_seleccionar: Any,
    *,
    conteo_historial: Any = None,
    responsables: Any = None,
    responsable_valor: Any = None,
    responsable_entrada: Any = None,
    responsable_error: Any = None,
    on_seleccionar_responsable: Any = None,
    on_cambiar_responsable_entrada: Any = None,
    on_agregar_responsable: Any = None,
) -> rx.Component:
    """Barra lateral fija de escritorio (RF-1, RF-5, RF-12, RF-13).

    Orden: logos sobre placa, título, navegación y pie con selector de
    responsable, selector completo de tema y subtítulo institucional. Se oculta a
    768 px o menos mediante CSS; el comportamiento móvil lo cubren
    `barra_superior_movil` y `drawer_movil`. El pie usa `margin-top: auto`; si
    falta altura, la barra lateral hace scroll interno sin desplazar la página.
    """
    return rx.el.aside(
        rx.el.div(
            _placa_logos(escritorio=True, gap="0.6rem"),
            style={
                "display": "flex",
                "align_items": "center",
                "gap": "0.6rem",
                "width": "100%",
                "min_width": "0",
                "padding": "1rem 1rem 0.75rem",
            },
        ),
        rx.el.p(
            branding.TITULO_APLICACION,
            style={
                "margin": "0",
                "padding": "0 1rem 0.75rem",
                "color": _TEMA_TEXTO_PRINCIPAL,
                "font_size": "0.9375rem",
                "font_weight": "700",
                "line_height": "1.25",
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
                "gap": "0.4rem",
                "width": "100%",
                "min_width": "0",
                "padding": "0 0.75rem",
            },
        ),
        rx.el.div(
            selector_responsable(
                responsables=responsables,
                valor=responsable_valor,
                on_seleccionar=on_seleccionar_responsable,
                entrada=responsable_entrada,
                on_cambiar_entrada=on_cambiar_responsable_entrada,
                on_agregar=on_agregar_responsable,
                error=responsable_error,
                id_prefijo="responsable-sidebar",
            ),
            selector_tema(compacto=False),
            rx.el.p(
                branding.SUBTITULO_INSTITUCIONAL,
                style={
                    "margin": "0",
                    "color": _TEMA_TEXTO_SECUNDARIO,
                    "font_size": "0.75rem",
                    "line_height": "1.25",
                    "min_width": "0",
                    "overflow_wrap": "anywhere",
                },
            ),
            class_name="layout-pie-sidebar",
            style={
                "display": "flex",
                "flex_direction": "column",
                "gap": "0.5rem",
                "margin_top": "auto",
                "padding": "0.75rem 1rem 1rem",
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
    """Barra superior fija de móvil con logos, selector compacto y menú (RF-7, RF-14)."""
    return rx.el.header(
        _placa_logos(
            escritorio=False,
            gap="0.4rem",
            estilo_extra={"flex": "0 1 auto"},
        ),
        rx.el.div(
            selector_tema(compacto=True),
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
                    "min_height": "2.75rem",
                    "min_width": "2.75rem",
                    "padding": "0.5rem 0.9rem",
                    "border": "1px solid",
                    "border_color": _TEMA_BORDE_FUERTE,
                    "border_radius": "8px",
                    "background_color": _TEMA_SUPERFICIE,
                    "color": _TEMA_TEXTO_PRINCIPAL,
                    "font_family": "inherit",
                    "font_size": "0.875rem",
                    "font_weight": "600",
                    "cursor": "pointer",
                    "flex_shrink": 0,
                },
            ),
            style={
                "display": "flex",
                "align_items": "center",
                "gap": "0.5rem",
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
            "gap": "0.5rem",
            "width": "100%",
            "min_width": "0",
            "height": ALTURA_BARRA_MOVIL,
            "min_height": ALTURA_BARRA_MOVIL,
            "max_height": ALTURA_BARRA_MOVIL,
            "padding": "0.375rem 0.75rem",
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
    responsable_valor: Any = None,
    responsable_entrada: Any = None,
    responsable_error: Any = None,
    on_seleccionar_responsable: Any = None,
    on_cambiar_responsable_entrada: Any = None,
    on_agregar_responsable: Any = None,
) -> rx.Component:
    """Panel lateral desplegable de móvil, sin selector de tema (RF-7, RF-15, RF-20).

    `rx.drawer` se cierra con Escape y con un clic fuera de él (comportamiento
    nativo del componente Radix subyacente); al elegir una sección el
    `on_click` correspondiente cierra el drawer desde el estado y un script
    mínimo devuelve el foco al botón de menú.
    """
    contenido = rx.el.nav(
        rx.el.div(
            _placa_logos(escritorio=False, gap="0.4rem"),
            style={
                "display": "flex",
                "align_items": "center",
                "gap": "0.4rem",
                "min_width": "0",
                "padding": "0 0 0.75rem",
            },
        ),
        rx.drawer.title(
            branding.TITULO_APLICACION,
            style={
                "margin": "0",
                "padding": "0 0 0.25rem",
                "color": _TEMA_TEXTO_PRINCIPAL,
                "font_size": "0.875rem",
                "font_weight": "700",
                "line_height": "1.25",
                "min_width": "0",
                "overflow_wrap": "anywhere",
            },
        ),
        rx.drawer.description(
            branding.SUBTITULO_INSTITUCIONAL,
            style={
                "margin": "0 0 0.75rem",
                "color": _TEMA_TEXTO_SECUNDARIO,
                "font_size": "0.75rem",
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
            selector_responsable(
                responsables=responsables,
                valor=responsable_valor,
                on_seleccionar=on_seleccionar_responsable,
                entrada=responsable_entrada,
                on_cambiar_entrada=on_cambiar_responsable_entrada,
                on_agregar=on_agregar_responsable,
                error=responsable_error,
                id_prefijo="responsable-drawer",
            ),
            style={
                "width": "100%",
                "min_width": "0",
                "padding_top": "0.75rem",
                "border_top": f"1px solid {_TEMA_BORDE}",
            },
        ),
        custom_attrs={"aria-label": "Secciones del inventario"},
        style={
            "display": "flex",
            "flex_direction": "column",
            "gap": "0.4rem",
            "width": "100%",
            "min_width": "0",
            "padding": "1rem 0.75rem",
            "overflow_y": "auto",
            "color": _TEMA_TEXTO_PRINCIPAL,
        },
    )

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
    responsable_valor: Any = None,
    responsable_entrada: Any = None,
    responsable_error: Any = None,
    on_seleccionar_responsable: Any = None,
    on_cambiar_responsable_entrada: Any = None,
    on_agregar_responsable: Any = None,
) -> rx.Component:
    """Estructura completa de la página de consulta (RF-1 a RF-7, RF-12 a RF-15).

    Compone la barra lateral de escritorio, la barra superior y el drawer de
    móvil, y el contenido de la sección activa. El selector de responsable se
    monta en el pie de la barra lateral y en el drawer. Los estilos responsivos
    alternan entre `.layout-sidebar` y `.layout-barra-superior` según el ancho
    de la ventana: solo una versión del selector queda visible y accesible.
    """
    seccion = contenido_seccion if contenido_seccion is not None else rx.el.div()

    lateral = barra_lateral(
        seccion_activa,
        conteo_reactivos,
        conteo_biblioteca,
        on_seleccionar_seccion,
        conteo_historial=conteo_historial,
        responsables=responsables,
        responsable_valor=responsable_valor,
        responsable_entrada=responsable_entrada,
        responsable_error=responsable_error,
        on_seleccionar_responsable=on_seleccionar_responsable,
        on_cambiar_responsable_entrada=on_cambiar_responsable_entrada,
        on_agregar_responsable=on_agregar_responsable,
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
        responsable_valor=responsable_valor,
        responsable_entrada=responsable_entrada,
        responsable_error=responsable_error,
        on_seleccionar_responsable=on_seleccionar_responsable,
        on_cambiar_responsable_entrada=on_cambiar_responsable_entrada,
        on_agregar_responsable=on_agregar_responsable,
    )

    return rx.el.div(
        rx.el.style(_ESTILOS_RESPONSIVE),
        lateral,
        superior,
        panel,
        rx.el.main(
            rx.cond(
                responsable_error,
                rx.el.div(
                    rx.el.p(
                        responsable_error,
                        role="alert",
                        style={
                            "margin": "0",
                            "color": _TEMA_TEXTO_PRINCIPAL,
                            "font_size": "0.875rem",
                            "font_weight": "600",
                            "min_width": "0",
                            "overflow_wrap": "anywhere",
                        },
                    ),
                    class_name="layout-aviso-responsable",
                    style={
                        "margin": "0.75rem 1rem 0",
                        "padding": "0.6rem 0.75rem",
                        "background_color": "var(--tema-estado-error-fondo, #FEF2F2)",
                        "border": "1px solid var(--tema-estado-error-borde, #B91C1C)",
                        "border_radius": "8px",
                        "box_sizing": "border-box",
                        "min_width": "0",
                    },
                ),
                rx.fragment(),
            ),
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
                "padding": "0 0 4rem",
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
