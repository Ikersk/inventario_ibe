"""Indicador NFPA 704 reutilizable (RF-35, RF-36, RF-43).

Componente autónomo: solo depende de `reflex` y de la biblioteca estándar; no
conoce los modelos, el estado ni la lógica del inventario. Recibe únicamente
primitivos (o `Var` de Reflex cuando se renderiza dentro de `rx.foreach`):
salud, inflamabilidad, reactividad y peligro específico.

Muestra cuatro cuadros compactos en el orden salud (azul), inflamabilidad
(rojo), reactividad (amarillo) y peligro específico (blanco con dato). Los
cuadros con dato usan los colores estándar NFPA 704 fijos mediante variables
CSS con reserva (`var(--nfpa-..., reserva)`), invariantes en ambos modos.
Cualquier valor ausente o vacío —incluido el peligro específico ausente— se
muestra como `—` sobre los neutros adaptables del tema
(`var(--tema-nfpa-ausente-..., reserva)`). El peligro específico se recorta a
sus primeros 4 caracteres seguidos de `…` cuando supera 4 caracteres; el texto
completo permanece en el `aria-label` y en el tooltip (`title`) del componente.
"""

from __future__ import annotations

from decimal import Decimal
from typing import Any

import reflex as rx

AUSENTE = "—"
_SIN_DATO_ACCESIBLE = "sin dato"

#: Neutros adaptables de ausencia (RF-24), con reserva clara del modo claro.
_FONDO_AUSENTE = "var(--tema-nfpa-ausente-fondo, #E5E7EB)"
_TEXTO_AUSENTE = "var(--tema-nfpa-ausente-texto, #374151)"
_BORDE_AUSENTE = "var(--tema-nfpa-ausente-borde, #6B7280)"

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

_FUENTE_MONOESPACIADA = "ui-monospace, SFMono-Regular, Menlo, Consolas, monospace"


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

    texto = rx.Var(_js_expr=f"String({str(valor)})", _var_type=str).to(str)
    limpio = texto.strip()
    ausente = rx.cond(valor.is_none(), True, limpio.length() == 0)
    mostrado = rx.cond(ausente, AUSENTE, limpio)
    return mostrado, ausente


def _texto_especifico_primitivo(valor: Any) -> tuple[str, bool, str]:
    if valor is None:
        return AUSENTE, True, _SIN_DATO_ACCESIBLE
    limpio = str(valor).strip()
    if not limpio:
        return AUSENTE, True, _SIN_DATO_ACCESIBLE
    mostrado = limpio if len(limpio) <= 4 else f"{limpio[:4]}…"
    return mostrado, False, limpio


def _texto_especifico(valor: Any) -> tuple[Any, Any, Any]:
    """Devuelve (texto recortado, ausencia, texto completo accesible)."""
    if not _es_var(valor):
        return _texto_especifico_primitivo(valor)

    texto = rx.Var(_js_expr=f"String({str(valor)})", _var_type=str).to(str)
    limpio = texto.strip()
    ausente = rx.cond(valor.is_none(), True, limpio.length() == 0)
    recortado = rx.cond(limpio.length() > 4, limpio[:4] + "…", limpio)
    mostrado = rx.cond(ausente, AUSENTE, recortado)
    accesible = rx.cond(ausente, _SIN_DATO_ACCESIBLE, limpio)
    return mostrado, ausente, accesible


def _accesible_nivel(mostrado: Any, ausente: Any) -> Any:
    return _elegir(ausente, _SIN_DATO_ACCESIBLE, mostrado)


def _crear_cuadro(
    mostrado: Any,
    ausente: Any,
    color: dict[str, str],
    tamano: str,
    fuente: str,
) -> rx.Component:
    fondo = _elegir(ausente, _FONDO_AUSENTE, color["fondo"])
    texto = _elegir(ausente, _TEXTO_AUSENTE, color["texto"])
    borde = _elegir(ausente, _BORDE_AUSENTE, color["borde"])

    estilo = {
        "display": "flex",
        "align_items": "center",
        "justify_content": "center",
        "box_sizing": "border-box",
        "width": tamano,
        "height": tamano,
        "min_width": tamano,
        "flex_shrink": 0,
        "padding": "0",
        "overflow": "hidden",
        "white_space": "nowrap",
        "border_radius": "4px",
        "border": "1px solid",
        "border_color": borde,
        "background_color": fondo,
        "color": texto,
        "font_family": _FUENTE_MONOESPACIADA,
        "font_size": fuente,
        "font_weight": "700",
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
    compacto: bool = True,
    class_name: str | None = None,
) -> rx.Component:
    """Indicador compacto NFPA 704 de cuatro cuadros.

    Args:
        salud: Nivel 0–4, texto o `None` si no hay dato.
        inflamabilidad: Nivel 0–4, texto o `None` si no hay dato.
        reactividad: Nivel 0–4, texto o `None` si no hay dato.
        especifico: Texto de peligro específico o `None` si no hay dato.
        compacto: Si es `True` usa cuadros de 30 px; si es `False`, de 36 px.
        class_name: Clase CSS opcional para el contenedor.
    """
    salud_mostrado, salud_ausente = _texto_nivel(salud)
    inflamabilidad_mostrado, inflamabilidad_ausente = _texto_nivel(inflamabilidad)
    reactividad_mostrado, reactividad_ausente = _texto_nivel(reactividad)
    especifico_mostrado, especifico_ausente, especifico_accesible = _texto_especifico(
        especifico
    )

    salud_accesible = _accesible_nivel(salud_mostrado, salud_ausente)
    inflamabilidad_accesible = _accesible_nivel(
        inflamabilidad_mostrado, inflamabilidad_ausente
    )
    reactividad_accesible = _accesible_nivel(reactividad_mostrado, reactividad_ausente)

    descripcion = (
        "Salud: "
        + salud_accesible
        + "; Inflamabilidad: "
        + inflamabilidad_accesible
        + "; Reactividad: "
        + reactividad_accesible
        + "; Peligro específico: "
        + especifico_accesible
    )

    if compacto:
        tamano = "1.875rem"
        fuente = "0.625rem"
    else:
        tamano = "2.25rem"
        fuente = "0.75rem"

    contenedor_estilo = {
        "display": "inline-flex",
        "align_items": "center",
        "gap": "2px",
        "flex_wrap": "nowrap",
        "max_width": "100%",
        "min_width": "0",
        "flex_shrink": 0,
        "line_height": "1",
        "vertical_align": "middle",
    }

    return rx.el.div(
        _crear_cuadro(
            salud_mostrado,
            salud_ausente,
            _COLORES_CUADRO["salud"],
            tamano,
            fuente,
        ),
        _crear_cuadro(
            inflamabilidad_mostrado,
            inflamabilidad_ausente,
            _COLORES_CUADRO["inflamabilidad"],
            tamano,
            fuente,
        ),
        _crear_cuadro(
            reactividad_mostrado,
            reactividad_ausente,
            _COLORES_CUADRO["reactividad"],
            tamano,
            fuente,
        ),
        _crear_cuadro(
            especifico_mostrado,
            especifico_ausente,
            _COLORES_CUADRO["especifico"],
            tamano,
            fuente,
        ),
        role="img",
        title=descripcion,
        class_name=class_name,
        custom_attrs={"aria-label": descripcion},
        style=contenedor_estilo,
    )
