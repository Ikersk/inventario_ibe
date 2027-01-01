"""Indicador NFPA 704 reutilizable y uniforme (RF-35, RF-36, RF-43; 006: RF-26, RF-27).

Componente autónomo: solo depende de `reflex` y de la biblioteca estándar; no
conoce los modelos, el estado ni la lógica del inventario. Recibe únicamente
primitivos (o `Var` de Reflex cuando se renderiza dentro de `rx.foreach`):
salud, inflamabilidad, reactividad y peligro específico.

Muestra cuatro bloques uniformes de 20×20 px con radio de 4 px y separación de
2 px en el orden salud (azul), inflamabilidad (rojo), reactividad (amarillo) y
peligro específico (blanco con dato). Los bloques con dato usan los colores
estándar NFPA 704 fijos mediante variables CSS con reserva
(`var(--nfpa-..., reserva)`), invariantes en ambos modos; cualquier valor
ausente o vacío se muestra como `—` sobre los neutros adaptables del tema
(`var(--tema-nfpa-ausente-..., reserva)`). El texto de los bloques es de 12 px
en la monoespaciada servida con peso 400. El peligro específico se recorta a
un máximo de 2 caracteres sin elipsis en el bloque, conservando el texto
completo en el tooltip (`title`) y en la descripción accesible, que coinciden y
usan el separador «·» con «Específico» solo cuando existe el dato.
"""

from __future__ import annotations

from decimal import Decimal
from typing import Any

import reflex as rx

AUSENTE = "—"
_SIN_DATO_ACCESIBLE = "sin dato"
SEPARADOR_NFPA = " · "

#: Neutros adaptables de ausencia (RF-24), con reserva clara del modo claro.
_FONDO_AUSENTE = "var(--tema-nfpa-ausente-fondo, #E2E8F0)"
_TEXTO_AUSENTE = "var(--tema-nfpa-ausente-texto, #334155)"
_BORDE_AUSENTE = "var(--tema-nfpa-ausente-borde, #64748B)"

#: Colores estándar NFPA 704 fijos con reserva (RF-24); no cambian por modo.
_COLORES_CUADRO: dict[str, dict[str, str]] = {
    "salud": {
        "fondo": "var(--nfpa-salud-fondo, #1D4ED8)",
        "texto": "var(--nfpa-salud-texto, #FFFFFF)",
        "borde": "var(--nfpa-salud-borde, #6B7280)",
    },
    "inflamabilidad": {
        "fondo": "var(--nfpa-inflamabilidad-fondo, #B91C1C)",
        "texto": "var(--nfpa-inflamabilidad-texto, #FFFFFF)",
        "borde": "var(--nfpa-inflamabilidad-borde, #6B7280)",
    },
    "reactividad": {
        "fondo": "var(--nfpa-reactividad-fondo, #FACC15)",
        "texto": "var(--nfpa-reactividad-texto, #111827)",
        "borde": "var(--nfpa-reactividad-borde, #6B7280)",
    },
    "especifico": {
        "fondo": "var(--nfpa-especifico-fondo, #FFFFFF)",
        "texto": "var(--nfpa-especifico-texto, #111827)",
        "borde": "var(--nfpa-especifico-borde, #6B7280)",
    },
}

_FUENTE_MONOESPACIADA = (
    'var(--tema-fuente-mono, "JetBrains Mono", ui-monospace, '
    "SFMono-Regular, Menlo, Consolas, monospace)"
)

_RADIO_BLOQUE = "var(--tema-radio-nfpa, 4px)"
_GAP_BLOQUES = "var(--tema-gap-nfpa, 2px)"
_FUENTE_BLOQUE = "var(--tema-texto-nivel-4, 12px)"


def _es_var(valor: Any) -> bool:
    return isinstance(valor, rx.Var)


def _elegir(condicion: Any, verdadero: Any, falso: Any) -> Any:
    if isinstance(condicion, rx.Var):
        return rx.cond(condicion, verdadero, falso)
    return verdadero if bool(condicion) else falso


def _numero_a_texto(valor: int | float) -> str:
    decimal = Decimal(str(valor))
    if decimal == 0:
        return "0"
    texto = format(decimal, "f")
    if "." in texto:
        texto = texto.rstrip("0").rstrip(".")
    return texto


def _nivel_accesible_primitivo(valor: Any) -> str:
    if valor is None:
        return _SIN_DATO_ACCESIBLE
    if isinstance(valor, bool):
        texto = str(valor)
    elif isinstance(valor, (int, float)):
        texto = _numero_a_texto(valor)
    else:
        texto = str(valor).strip()
    return texto or _SIN_DATO_ACCESIBLE


def texto_especifico_visible(valor: object) -> tuple[str, bool, str]:
    """Recorta el peligro específico para el bloque a 2 caracteres sin elipsis.

    Devuelve ``(visible, ausente, completo)``: ``visible`` tiene como máximo dos
    caracteres y nunca añade elipsis; ``ausente`` es verdadero para ``None`` o
    texto vacío; ``completo`` conserva el texto íntegro para el tooltip y la
    descripción accesible.
    """
    limpio = "" if valor is None else str(valor).strip()
    ausente = limpio == ""
    visible = limpio if len(limpio) <= 2 else limpio[:2]
    return visible, ausente, limpio


def descripcion_nfpa(
    salud: object,
    inflamabilidad: object,
    reactividad: object,
    especifico: object,
) -> str:
    """Construye el tooltip y descripción accesible del indicador NFPA 704.

    Nombra siempre los tres niveles (los ausentes como «sin dato») con el
    separador «·» y añade « · Específico: » seguido del texto completo solo
    cuando existe el peligro específico.
    """
    partes = [
        f"Salud: {_nivel_accesible_primitivo(salud)}",
        f"Inflamabilidad: {_nivel_accesible_primitivo(inflamabilidad)}",
        f"Reactividad: {_nivel_accesible_primitivo(reactividad)}",
    ]
    completo = "" if especifico is None else str(especifico).strip()
    if completo:
        partes.append(f"Específico: {completo}")
    return SEPARADOR_NFPA.join(partes)


def _texto_nivel_primitivo(valor: Any) -> tuple[str, bool]:
    if valor is None:
        return AUSENTE, True
    if isinstance(valor, bool):
        texto = str(valor)
    elif isinstance(valor, (int, float)):
        texto = _numero_a_texto(valor)
    else:
        texto = str(valor).strip()
    if not texto:
        return AUSENTE, True
    return texto, False


def _texto_nivel(valor: Any) -> tuple[Any, Any]:
    """Devuelve (texto mostrado, condición de ausencia) para un nivel."""
    if not _es_var(valor):
        return _texto_nivel_primitivo(valor)

    limpio = rx.cond(valor.is_none(), "", valor.to_string().strip('"'))
    ausente = rx.cond(valor.is_none(), True, limpio.length() == 0)
    mostrado = rx.cond(ausente, AUSENTE, limpio)
    return mostrado, ausente


def _texto_especifico(valor: Any) -> tuple[Any, Any, Any]:
    """Devuelve (texto visible del bloque, ausencia, texto completo)."""
    if not _es_var(valor):
        visible, ausente, completo = texto_especifico_visible(valor)
        mostrado = AUSENTE if ausente else visible
        accesible = _SIN_DATO_ACCESIBLE if ausente else completo
        return mostrado, ausente, accesible

    limpio = rx.cond(valor.is_none(), "", valor.to_string().strip('"'))
    ausente = rx.cond(valor.is_none(), True, limpio.length() == 0)
    recortado = rx.cond(limpio.length() > 2, limpio[:2], limpio)
    mostrado = rx.cond(ausente, AUSENTE, recortado)
    accesible = rx.cond(ausente, _SIN_DATO_ACCESIBLE, limpio)
    return mostrado, ausente, accesible


def _accesible_nivel(mostrado: Any, ausente: Any) -> Any:
    return _elegir(ausente, _SIN_DATO_ACCESIBLE, mostrado)


def _descripcion_nfpa_valor(
    salud: Any,
    inflamabilidad: Any,
    reactividad: Any,
    especifico: Any,
) -> Any:
    """Descripción estática o `Var` del tooltip/aria-label (RF-27)."""
    if not any(_es_var(valor) for valor in (salud, inflamabilidad, reactividad, especifico)):
        return descripcion_nfpa(salud, inflamabilidad, reactividad, especifico)

    salud_mostrado, salud_ausente = _texto_nivel(salud)
    inflamabilidad_mostrado, inflamabilidad_ausente = _texto_nivel(inflamabilidad)
    reactividad_mostrado, reactividad_ausente = _texto_nivel(reactividad)
    _, especifico_ausente, especifico_accesible = _texto_especifico(especifico)

    salud_accesible = _accesible_nivel(salud_mostrado, salud_ausente)
    inflamabilidad_accesible = _accesible_nivel(
        inflamabilidad_mostrado, inflamabilidad_ausente
    )
    reactividad_accesible = _accesible_nivel(
        reactividad_mostrado, reactividad_ausente
    )
    base = (
        "Salud: "
        + salud_accesible
        + SEPARADOR_NFPA
        + "Inflamabilidad: "
        + inflamabilidad_accesible
        + SEPARADOR_NFPA
        + "Reactividad: "
        + reactividad_accesible
    )
    return _elegir(
        especifico_ausente,
        base,
        base + SEPARADOR_NFPA + "Específico: " + especifico_accesible,
    )


def _crear_cuadro(
    mostrado: Any,
    ausente: Any,
    color: dict[str, str],
) -> rx.Component:
    fondo = _elegir(ausente, _FONDO_AUSENTE, color["fondo"])
    texto = _elegir(ausente, _TEXTO_AUSENTE, color["texto"])
    borde = _elegir(ausente, _BORDE_AUSENTE, color["borde"])
    fuente = _FUENTE_BLOQUE

    estilo = {
        "display": "flex",
        "align_items": "center",
        "justify_content": "center",
        "box_sizing": "border-box",
        "width": "20px",
        "height": "20px",
        "min_width": "20px",
        "flex_shrink": 0,
        "padding": "0",
        "overflow": "hidden",
        "white_space": "nowrap",
        "border_radius": _RADIO_BLOQUE,
        "border": "1px solid",
        "border_color": borde,
        "background_color": fondo,
        "color": texto,
        "font_family": _FUENTE_MONOESPACIADA,
        "font_size": fuente,
        "font_weight": "var(--tema-peso-regular, 400)",
        "line_height": "1",
        "user_select": "none",
    }
    return rx.el.div(
        mostrado,
        style=estilo,
        custom_attrs={"aria-hidden": "true"},
    )


def nfpa_badge(
    salud: Any = None,
    inflamabilidad: Any = None,
    reactividad: Any = None,
    especifico: Any = None,
    *,
    class_name: str | None = None,
) -> rx.Component:
    """Indicador NFPA 704 uniforme de cuatro bloques de 20×20 px (RF-26).

    Args:
        salud: Nivel 0–4, texto o `None` si no hay dato.
        inflamabilidad: Nivel 0–4, texto o `None` si no hay dato.
        reactividad: Nivel 0–4, texto o `None` si no hay dato.
        especifico: Texto de peligro específico o `None` si no hay dato.
        class_name: Clase CSS opcional para el contenedor.
    """
    salud_mostrado, salud_ausente = _texto_nivel(salud)
    inflamabilidad_mostrado, inflamabilidad_ausente = _texto_nivel(inflamabilidad)
    reactividad_mostrado, reactividad_ausente = _texto_nivel(reactividad)
    especifico_mostrado, especifico_ausente, _ = _texto_especifico(especifico)
    descripcion = _descripcion_nfpa_valor(
        salud, inflamabilidad, reactividad, especifico
    )

    contenedor_estilo = {
        "display": "inline-flex",
        "align_items": "center",
        "gap": _GAP_BLOQUES,
        "flex_wrap": "nowrap",
        "max_width": "100%",
        "min_width": "0",
        "flex_shrink": 0,
        "line_height": "1",
        "vertical_align": "middle",
    }

    return rx.el.div(
        _crear_cuadro(salud_mostrado, salud_ausente, _COLORES_CUADRO["salud"]),
        _crear_cuadro(
            inflamabilidad_mostrado,
            inflamabilidad_ausente,
            _COLORES_CUADRO["inflamabilidad"],
        ),
        _crear_cuadro(
            reactividad_mostrado,
            reactividad_ausente,
            _COLORES_CUADRO["reactividad"],
        ),
        _crear_cuadro(
            especifico_mostrado,
            especifico_ausente,
            _COLORES_CUADRO["especifico"],
        ),
        role="img",
        title=descripcion,
        class_name=class_name,
        custom_attrs={"aria-label": descripcion},
        style=contenedor_estilo,
    )
