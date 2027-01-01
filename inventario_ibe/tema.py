"""Módulo puro de tema binario claro/oscuro (RF-2, RF-3, RF-5, RF-7 a RF-10, RF-21, RF-24).

Centraliza la lista cerrada de 35 tokens semánticos con sus valores para el modo
claro y el modo oscuro (paleta neutra sobria tipo slate), los colores estándar
NFPA 704 fijos, la normalización/resolución de la preferencia de tema, la
generación de variables CSS para `:root`/`html.dark`, el script cliente inicial
que sanea `localStorage["theme"]` antes de React y utilidades de contraste WCAG.

Solo usa la biblioteca estándar: no importa `reflex`, no lee archivos ni toca la
base de datos. Las variables CSS de los tokens adaptables se nombran
`--tema-<token-con-guiones>` y las de los colores fijos NFPA `--nfpa-<grupo>-<rol>`.
"""

from __future__ import annotations

from inventario_ibe.branding import ACENTO_INSTITUCIONAL

#: Clave de `localStorage` compartida con el proveedor de color mode de Reflex (RF-7).
CLAVE_ALMACENAMIENTO_TEMA = "theme"

#: Estados reconocidos de la preferencia de tema (RF-24 de 006: binaria).
ESTADOS_TEMA = ("light", "dark")

#: Preferencia por defecto sin detección de preferencia del sistema (RF-24).
PREFERENCIA_POR_DEFECTO = "light"

#: Etiquetas visibles y accesibles de los modos en español (RNF-5).
ETIQUETAS_TEMA = {
    "light": "Claro",
    "dark": "Oscuro",
}

#: Textos e iconos del botón de alternancia según el modo activo (RF-22).
_TEXTOS_BOTON_TEMA = {
    "light": "Cambiar a modo oscuro",
    "dark": "Cambiar a modo claro",
}
_ICONOS_BOTON_TEMA = {
    "light": "moon",
    "dark": "sun",
}

#: Lista cerrada de 35 tokens semánticos en el orden del plan (RF-21 y spec 004).
TOKENS_TEMA = (
    "fondo_pagina",
    "superficie",
    "superficie_alterna",
    "superficie_tarjeta",
    "superficie_hover",
    "texto_principal",
    "texto_secundario",
    "texto_atenuado",
    "borde",
    "borde_fuerte",
    "acento",
    "acento_fuerte",
    "acento_suave",
    "texto_sobre_acento",
    "anillo_foco",
    "deshabilitado_fondo",
    "deshabilitado_texto",
    "deshabilitado_borde",
    "overlay",
    "estado_vacio_fondo",
    "estado_vacio_borde",
    "estado_vacio_texto",
    "estado_error_fondo",
    "estado_error_borde",
    "estado_error_texto",
    "portal_fondo",
    "nfpa_ausente_fondo",
    "nfpa_ausente_texto",
    "nfpa_ausente_borde",
    "alerta_ambar_fondo",
    "alerta_ambar_texto",
    "alerta_ambar_borde",
    "alerta_rojo_fondo",
    "alerta_rojo_texto",
    "alerta_rojo_borde",
)

#: Pilas tipográficas con respaldo del sistema (RF-4, RNF-1, RNF-4).
PILA_SANS = 'Inter, system-ui, -apple-system, "Segoe UI", Roboto, Arial, sans-serif'
PILA_MONO = (
    '"JetBrains Mono", ui-monospace, SFMono-Regular, Menlo, Consolas, monospace'
)

#: Escala tipográfica cerrada de cuatro niveles (RF-5): tamaño, peso y detalles.
ESCALA_TIPOGRAFICA = {
    1: {
        "tamano_px": 22,
        "peso": 600,
        "espaciado_letra": "-0.02em",
    },
    2: {
        "tamano_px": 20,
        "peso": 600,
        "tabular": True,
    },
    3: {
        "tamano_px": 14,
        "peso": 500,
        "peso_regular": 400,
    },
    4: {
        "tamano_px": 12,
        "peso": 500,
    },
}

#: Fuentes woff2 latin self-hosted de `assets/fonts/` (RF-4, RNF-1).
RANGO_UNICODE_LATIN = (
    "U+0000-00FF, U+0131, U+0152-0153, U+02BB-02BC, U+02C6, U+02DA, U+02DC, "
    "U+0304, U+0308, U+0329, U+2000-206F, U+20AC, U+2122, U+2191, U+2193, "
    "U+2212, U+2215, U+FEFF, U+FFFD"
)

_FUENTES_WOFF2 = (
    ("Inter", 400, "inter-400.woff2"),
    ("Inter", 500, "inter-500.woff2"),
    ("Inter", 600, "inter-600.woff2"),
    ("JetBrains Mono", 400, "jetbrains-mono-400.woff2"),
)

#: Radios, separación NFPA, escala de espaciado y alturas de control (RF-1, RF-12).
RADIO_CONTROL = "6px"
RADIO_NFPA = "4px"
GAP_NFPA = "2px"
ESCALA_ESPACIADO = (8, 12, 16, 24, 32)
ALTURA_CONTROL_ESCRITORIO = "36px"
ALTURA_CONTROL_MOVIL = "44px"

_PASO_MEZCLA = 0.05
_MAX_PASOS = 20
_TOKENS_ACENTO = (
    "acento",
    "acento_fuerte",
    "acento_suave",
    "texto_sobre_acento",
    "anillo_foco",
)


def _parsear_color(color: str) -> tuple[int, int, int]:
    """Convierte un color hex o ``rgb()``/``rgba()`` en tres canales 0–255."""
    if not isinstance(color, str):
        raise ValueError(f"Color no reconocido: {color!r}")
    valor = color.strip()
    if valor.startswith("#"):
        hexadecimal = valor[1:]
        if len(hexadecimal) == 3:
            hexadecimal = "".join(canal * 2 for canal in hexadecimal)
        if len(hexadecimal) != 6:
            raise ValueError(f"Color hexadecimal no reconocido: {color!r}")
        try:
            return (
                int(hexadecimal[0:2], 16),
                int(hexadecimal[2:4], 16),
                int(hexadecimal[4:6], 16),
            )
        except ValueError as error:
            raise ValueError(f"Color hexadecimal no reconocido: {color!r}") from error
    minusculas = valor.lower()
    if minusculas.startswith(("rgb(", "rgba(")) and valor.endswith(")"):
        interior = valor[valor.index("(") + 1 : -1]
        partes = [parte.strip() for parte in interior.split(",")]
        if len(partes) not in (3, 4):
            raise ValueError(f"Color RGB no reconocido: {color!r}")
        canales: list[int] = []
        for parte in partes[:3]:
            try:
                canal = int(parte)
            except ValueError as error:
                raise ValueError(f"Color RGB no reconocido: {color!r}") from error
            if not 0 <= canal <= 255:
                raise ValueError(f"Color RGB fuera de rango: {color!r}")
            canales.append(canal)
        return (canales[0], canales[1], canales[2])
    raise ValueError(f"Color no reconocido: {color!r}")


def _luminancia_relativa(color: str) -> float:
    canales = _parsear_color(color)

    def lineal(canal: int) -> float:
        proporcion = canal / 255
        if proporcion <= 0.03928:
            return proporcion / 12.92
        return ((proporcion + 0.055) / 1.055) ** 2.4

    rojo, verde, azul = (lineal(canal) for canal in canales)
    return 0.2126 * rojo + 0.7152 * verde + 0.0722 * azul


def razon_contraste(color_a: str, color_b: str) -> float:
    """Calcula la razón de contraste WCAG 2.1 entre dos colores (≥1.0)."""
    luminancia_a = _luminancia_relativa(color_a)
    luminancia_b = _luminancia_relativa(color_b)
    claro, oscuro = sorted((luminancia_a, luminancia_b), reverse=True)
    return (claro + 0.05) / (oscuro + 0.05)


def cumple_contraste(
    color_a: str,
    color_b: str,
    minimo: float = 4.5,
) -> bool:
    """Indica si el par de colores alcanza la razón mínima indicada (AA por defecto)."""
    return razon_contraste(color_a, color_b) >= minimo


def _a_hex(canales: tuple[int, int, int]) -> str:
    rojo, verde, azul = canales
    return f"#{rojo:02X}{verde:02X}{azul:02X}"


def _mezclar(color: str, objetivo: str, proporcion: float) -> str:
    """Mezcla lineal en sRGB entre ``color`` y ``objetivo`` (0 = color, 1 = objetivo)."""
    canales_color = _parsear_color(color)
    canales_objetivo = _parsear_color(objetivo)
    return _a_hex(
        tuple(
            round(origen + (destino - origen) * proporcion)
            for origen, destino in zip(canales_color, canales_objetivo, strict=True)
        )
    )


def _es_color_prohibido(color: str) -> bool:
    """RF-7: el negro puro no puede ser token y el blanco puro solo texto."""
    return color.strip().upper() in ("#000000", "#FFFFFF")


#: Neutros fríos de la paleta clara, sin blanco puro (RF-7).
_NEUTROS_CLAROS = {
    "fondo_pagina": "#F1F5F9",
    "superficie": "#F8FAFC",
    "superficie_alterna": "#EDF1F6",
    "superficie_tarjeta": "#F8FAFC",
    "superficie_hover": "#E2E8F0",
    "texto_principal": "#0F172A",
    "texto_secundario": "#475569",
    "texto_atenuado": "#586779",
    "borde": "#7C8AA0",
    "borde_fuerte": "#56657A",
    "deshabilitado_fondo": "#E2E8F0",
    "deshabilitado_texto": "#94A3B8",
    "deshabilitado_borde": "#CBD5E1",
    "overlay": "rgba(15, 23, 42, 0.45)",
    "estado_vacio_fondo": "#EEF2F6",
    "estado_vacio_borde": "#64748B",
    "estado_vacio_texto": "#0F172A",
    "estado_error_fondo": "#FEF2F2",
    "estado_error_borde": "#B91C1C",
    "estado_error_texto": "#7F1D1D",
    "portal_fondo": "#F8FAFC",
    "nfpa_ausente_fondo": "#E2E8F0",
    "nfpa_ausente_texto": "#334155",
    "nfpa_ausente_borde": "#64748B",
    "alerta_ambar_fondo": "#FEF3C7",
    "alerta_ambar_texto": "#78350F",
    "alerta_ambar_borde": "#B45309",
    "alerta_rojo_fondo": "#FEE2E2",
    "alerta_rojo_texto": "#7F1D1D",
    "alerta_rojo_borde": "#B91C1C",
}

#: Neutros fríos de la paleta oscura, sin negro puro (RF-7).
_NEUTROS_OSCUROS = {
    "fondo_pagina": "#0F172A",
    "superficie": "#1E293B",
    "superficie_alterna": "#162032",
    "superficie_tarjeta": "#243347",
    "superficie_hover": "#334155",
    "texto_principal": "#F8FAFC",
    "texto_secundario": "#CBD5E1",
    "texto_atenuado": "#A0AEC0",
    "borde": "#7B8BA3",
    "borde_fuerte": "#94A3B8",
    "deshabilitado_fondo": "#1E293B",
    "deshabilitado_texto": "#64748B",
    "deshabilitado_borde": "#334155",
    "overlay": "rgba(2, 6, 23, 0.72)",
    "estado_vacio_fondo": "#111C2E",
    "estado_vacio_borde": "#94A3B8",
    "estado_vacio_texto": "#F8FAFC",
    "estado_error_fondo": "#450A0A",
    "estado_error_borde": "#FCA5A5",
    "estado_error_texto": "#FEE2E2",
    "portal_fondo": "#1E293B",
    "nfpa_ausente_fondo": "#374151",
    "nfpa_ausente_texto": "#F3F4F6",
    "nfpa_ausente_borde": "#9CA3AF",
    "alerta_ambar_fondo": "#422006",
    "alerta_ambar_texto": "#FDE68A",
    "alerta_ambar_borde": "#F59E0B",
    "alerta_rojo_fondo": "#450A0A",
    "alerta_rojo_texto": "#FEE2E2",
    "alerta_rojo_borde": "#F87171",
}


def variantes_acento(acento: str, modo: str) -> dict[str, str]:
    """Deriva las variantes AA del acento institucional en un modo (RF-2, RNF-2).

    En modo claro el acento se mantiene sobre el color base y se oscurece en
    pasos del 5 % solo si no alcanza 3:1 frente a los fondos; en modo oscuro se
    aclara en pasos del 5 % hasta cumplir 4,5:1 sobre la superficie oscura.
    ``acento_suave`` es una mezcla suave con blanco (claro) o negro (oscuro) que
    mantiene el texto principal y ``acento_fuerte`` a 4,5:1; ``acento_fuerte`` y
    el texto sobre acento se derivan oscureciendo o aclarando el acento; el
    anillo de foco cumple 3:1 frente a los fondos y a ``acento_suave``. Usa
    ``cumple_contraste`` como oráculo y lanza ``ValueError`` si no lo logra en
    20 pasos o si el modo o el color no son válidos.
    """
    if not isinstance(modo, str) or modo not in ("light", "dark"):
        raise ValueError(f"Modo de tema no reconocido: {modo!r}")
    _parsear_color(acento)

    if modo == "light":
        fondos = (
            _NEUTROS_CLAROS["fondo_pagina"],
            _NEUTROS_CLAROS["superficie"],
            _NEUTROS_CLAROS["superficie_tarjeta"],
        )
        texto_principal = _NEUTROS_CLAROS["texto_principal"]
        hacia_fondo = "#FFFFFF"
        hacia_texto = "#000000"

        def acento_valido(color: str) -> bool:
            return all(cumple_contraste(color, fondo, 3.0) for fondo in fondos)

    else:
        fondos = (
            _NEUTROS_OSCUROS["fondo_pagina"],
            _NEUTROS_OSCUROS["superficie"],
            _NEUTROS_OSCUROS["superficie_tarjeta"],
            _NEUTROS_OSCUROS["superficie_hover"],
        )
        texto_principal = _NEUTROS_OSCUROS["texto_principal"]
        hacia_fondo = "#000000"
        hacia_texto = "#FFFFFF"

        def acento_valido(color: str) -> bool:
            return (
                cumple_contraste(color, _NEUTROS_OSCUROS["fondo_pagina"], 4.5)
                and cumple_contraste(color, _NEUTROS_OSCUROS["superficie"], 4.5)
                and cumple_contraste(color, _NEUTROS_OSCUROS["superficie_tarjeta"], 3.0)
                and cumple_contraste(color, _NEUTROS_OSCUROS["superficie_hover"], 3.0)
            )

    acento_final: str | None = None
    for paso in range(_MAX_PASOS):
        candidato = _mezclar(acento, hacia_texto, paso * _PASO_MEZCLA)
        if _es_color_prohibido(candidato):
            break
        if acento_valido(candidato):
            acento_final = candidato
            break
    if acento_final is None:
        raise ValueError("No se pudo derivar un acento con contraste AA en 20 pasos")

    if cumple_contraste("#FFFFFF", acento_final, 4.5):
        texto_sobre_acento = "#FFFFFF"
    else:
        texto_sobre_acento = None
        for paso in range(1, _MAX_PASOS):
            candidato = _mezclar(acento_final, "#000000", paso * _PASO_MEZCLA)
            if _es_color_prohibido(candidato):
                break
            if cumple_contraste(candidato, acento_final, 4.5):
                texto_sobre_acento = candidato
                break
        if texto_sobre_acento is None:
            raise ValueError(
                "No se pudo derivar un texto sobre acento con contraste AA"
            )

    acento_suave: str | None = None
    acento_fuerte: str | None = None
    for paso in range(17, _MAX_PASOS):
        candidato = _mezclar(acento_final, hacia_fondo, paso * _PASO_MEZCLA)
        if _es_color_prohibido(candidato):
            break
        if not cumple_contraste(texto_principal, candidato, 4.5):
            continue
        if not cumple_contraste(acento_final, candidato, 3.0):
            continue
        fuerte = None
        for paso_fuerte in range(1, _MAX_PASOS):
            c_fuerte = _mezclar(
                acento_final, hacia_texto, paso_fuerte * _PASO_MEZCLA
            )
            if _es_color_prohibido(c_fuerte):
                break
            if cumple_contraste(c_fuerte, candidato, 4.5):
                fuerte = c_fuerte
                break
        if fuerte is None:
            continue
        acento_suave = candidato
        acento_fuerte = fuerte
        break
    if acento_suave is None or acento_fuerte is None:
        raise ValueError(
            "No se pudo derivar un acento suave con contraste AA en 20 pasos"
        )

    anillo_foco: str | None = None
    fondos_anillo = (*fondos, acento_suave)
    for paso in range(_MAX_PASOS):
        candidato = _mezclar(acento_final, hacia_texto, paso * _PASO_MEZCLA)
        if _es_color_prohibido(candidato):
            break
        if all(cumple_contraste(candidato, fondo, 3.0) for fondo in fondos_anillo):
            anillo_foco = candidato
            break
    if anillo_foco is None:
        raise ValueError(
            "No se pudo derivar un anillo de foco con contraste AA en 20 pasos"
        )

    variantes = {
        "acento": acento_final,
        "acento_fuerte": acento_fuerte,
        "acento_suave": acento_suave,
        "texto_sobre_acento": texto_sobre_acento,
        "anillo_foco": anillo_foco,
    }
    for clave, valor in variantes.items():
        if valor.upper() == "#000000":
            raise ValueError(
                f"La variante {clave} del acento no puede ser negro puro"
            )
        if clave != "texto_sobre_acento" and valor.upper() == "#FFFFFF":
            raise ValueError(
                f"La variante {clave} del acento no puede ser blanco puro"
            )
    if not all(
        (
            cumple_contraste(texto_sobre_acento, acento_final, 4.5),
            cumple_contraste(acento_fuerte, acento_suave, 4.5),
            cumple_contraste(texto_principal, acento_suave, 4.5),
            all(cumple_contraste(acento_final, fondo, 3.0) for fondo in fondos),
            all(cumple_contraste(anillo_foco, fondo, 3.0) for fondo in fondos_anillo),
        )
    ):
        raise ValueError("Las variantes del acento no cumplen la matriz AA")
    return variantes


def _armar_paleta(
    neutros: dict[str, str], variantes: dict[str, str]
) -> dict[str, str]:
    mapa = {**neutros, **variantes}
    return {token: mapa[token] for token in TOKENS_TEMA}


#: Valores de los 35 tokens en modo claro (neutros fríos sin blanco puro, RF-7).
PALETA_CLARA = _armar_paleta(
    _NEUTROS_CLAROS, variantes_acento(ACENTO_INSTITUCIONAL, "light")
)

#: Valores de los 35 tokens en modo oscuro (slate frío con acento derivado).
PALETA_OSCURA = _armar_paleta(
    _NEUTROS_OSCUROS, variantes_acento(ACENTO_INSTITUCIONAL, "dark")
)

#: Colores estándar NFPA 704 fijos e invariantes en ambos modos (RF-24).
COLORES_NFPA = {
    "salud": {
        "fondo": "#1D4ED8",
        "texto": "#FFFFFF",
        "borde": "#6B7280",
    },
    "inflamabilidad": {
        "fondo": "#B91C1C",
        "texto": "#FFFFFF",
        "borde": "#6B7280",
    },
    "reactividad": {
        "fondo": "#FACC15",
        "texto": "#111827",
        "borde": "#6B7280",
    },
    "especifico": {
        "fondo": "#FFFFFF",
        "texto": "#111827",
        "borde": "#6B7280",
    },
}

_PALETAS_POR_MODO = {
    "light": PALETA_CLARA,
    "dark": PALETA_OSCURA,
}


def normalizar_preferencia(valor: object) -> str:
    """Devuelve una preferencia binaria válida o ``"light"`` si falta o es inválida.

    Solo se reconocen exactamente ``"light"`` y ``"dark"``; cualquier ausencia,
    valor vacío, ``"system"`` heredado, texto distinto o tipo inesperado cae al
    valor por defecto (claro), sin detección del sistema. No se normalizan
    mayúsculas ni espacios porque el valor guardado se interpreta literalmente.
    """
    if isinstance(valor, str) and valor in ESTADOS_TEMA:
        return valor
    return PREFERENCIA_POR_DEFECTO


def etiqueta_tema(preferencia: object) -> str:
    """Devuelve la etiqueta en español del modo binario normalizado (RNF-5)."""
    return ETIQUETAS_TEMA[normalizar_preferencia(preferencia)]


def resolver_preferencia_binaria(
    valor: object,
    prefiere_oscuro: bool | None,
) -> str:
    """Resuelve la preferencia guardada a un modo binario (RF-24).

    Si ``valor`` es exactamente ``"light"`` o ``"dark"`` se respeta. Cualquier
    ausencia, valor inválido o ``"system"`` heredado se resuelve una sola vez
    según ``prefiere_oscuro``: oscuro si es verdadero y claro en cualquier otro
    caso (incluida la falta de detección, ``False`` o ``None``). Devuelve
    siempre ``"light"`` o ``"dark"``.
    """
    if isinstance(valor, str) and valor in ESTADOS_TEMA:
        return valor
    if prefiere_oscuro:
        return "dark"
    return "light"


def resolver_modo(
    preferencia: object,
    prefiere_oscuro: bool | None = None,
) -> str:
    """Resuelve el modo activo ``"light"`` o ``"dark"`` (RF-24).

    Alias histórico de ``resolver_preferencia_binaria``: una preferencia
    explícita manda; un valor ausente, inválido o ``"system"`` heredado se
    resuelve según ``prefiere_oscuro`` con claro por defecto.
    """
    return resolver_preferencia_binaria(preferencia, prefiere_oscuro)


def texto_boton_tema(modo_activo: str) -> str:
    """Devuelve el texto accesible y tooltip del botón de tema (RF-22).

    En modo claro anuncia el destino «Cambiar a modo oscuro»; en modo oscuro,
    «Cambiar a modo claro».
    """
    if not isinstance(modo_activo, str) or modo_activo not in ESTADOS_TEMA:
        raise ValueError(f"Modo de tema no reconocido: {modo_activo!r}")
    return _TEXTOS_BOTON_TEMA[modo_activo]


def icono_boton_tema(modo_activo: str) -> str:
    """Devuelve el icono Lucide del botón de tema según el modo activo (RF-22)."""
    if not isinstance(modo_activo, str) or modo_activo not in ESTADOS_TEMA:
        raise ValueError(f"Modo de tema no reconocido: {modo_activo!r}")
    return _ICONOS_BOTON_TEMA[modo_activo]


def tokens_de(modo: str) -> dict[str, str]:
    """Devuelve una copia del mapa de tokens del modo activo ``"light"`` o ``"dark"``."""
    if not isinstance(modo, str) or modo not in _PALETAS_POR_MODO:
        raise ValueError(f"Modo de tema no reconocido: {modo!r}")
    return dict(_PALETAS_POR_MODO[modo])


def nombre_variable(token: str) -> str:
    """Devuelve el nombre de la variable CSS ``--tema-...`` de un token cerrado."""
    if not isinstance(token, str) or token not in TOKENS_TEMA:
        raise ValueError(f"Token de tema no reconocido: {token!r}")
    return f"--tema-{token.replace('_', '-')}"


def var_css(token: str, reserva: str | None = None) -> str:
    """Devuelve una referencia CSS ``var(--tema-...)`` para un token cerrado.

    Si se añade una reserva, se genera ``var(--variable, reserva)``; los
    componentes de aplicación pueden usar ``var_css("token")`` y los
    reutilizables escriben su literal con reserva sin importar este módulo (RF-22).
    """
    variable = nombre_variable(token)
    if reserva is None:
        return f"var({variable})"
    return f"var({variable}, {reserva})"


def fuentes_css() -> str:
    """Genera las reglas ``@font-face`` de las fuentes locales (RF-4, RNF-1).

    Devuelve cuatro bloques deterministas con ``font-display: swap`` y rutas
    estáticas ``/fonts/<archivo>.woff2`` que Reflex sirve desde ``assets/fonts/``
    (Inter 400/500/600 y JetBrains Mono 400, subconjunto ``latin``). No lee
    archivos ni importa ``reflex``: el módulo sigue siendo puro.
    """
    bloques: list[str] = []
    for familia, peso, archivo in _FUENTES_WOFF2:
        bloques.append(
            "\n".join(
                (
                    "@font-face {",
                    f'  font-family: "{familia}";',
                    "  font-style: normal;",
                    f"  font-weight: {peso};",
                    "  font-display: swap;",
                    f'  src: url("/fonts/{archivo}") format("woff2");',
                    f"  unicode-range: {RANGO_UNICODE_LATIN};",
                    "}",
                )
            )
        )
    return "\n".join(bloques)


def _lineas_diseno() -> list[str]:
    """Variables CSS invariantes de tipografía, radios, espaciado y alturas (RF-1)."""
    lineas = [
        f"  --tema-fuente-sans: {PILA_SANS};",
        f"  --tema-fuente-mono: {PILA_MONO};",
        f"  --tema-radio-control: {RADIO_CONTROL};",
        f"  --tema-radio-nfpa: {RADIO_NFPA};",
        f"  --tema-gap-nfpa: {GAP_NFPA};",
    ]
    for nivel, datos in ESCALA_TIPOGRAFICA.items():
        lineas.append(f"  --tema-texto-nivel-{nivel}: {datos['tamano_px']}px;")
    lineas.extend(
        [
            "  --tema-peso-regular: 400;",
            "  --tema-peso-medio: 500;",
            "  --tema-peso-semi: 600;",
        ]
    )
    for valor in ESCALA_ESPACIADO:
        lineas.append(f"  --tema-espaciado-{valor}: {valor}px;")
    lineas.extend(
        [
            f"  --tema-altura-control-escritorio: {ALTURA_CONTROL_ESCRITORIO};",
            f"  --tema-altura-control-movil: {ALTURA_CONTROL_MOVIL};",
        ]
    )
    return lineas


def _bloque_css(
    selector: str,
    tokens: dict[str, str],
    esquema_color: str,
    incluir_nfpa: bool = False,
    incluir_diseno: bool = False,
) -> str:
    lineas = [f"{selector} {{", f"  color-scheme: {esquema_color};"]
    for token in TOKENS_TEMA:
        lineas.append(f"  {nombre_variable(token)}: {tokens[token]};")
    if incluir_nfpa:
        for grupo, valores in COLORES_NFPA.items():
            for rol in ("fondo", "texto", "borde"):
                lineas.append(f"  --nfpa-{grupo}-{rol}: {valores[rol]};")
    if incluir_diseno:
        lineas.extend(_lineas_diseno())
    lineas.append("}")
    return "\n".join(lineas)


def variables_css() -> str:
    """Genera el CSS determinista de tokens para modo claro y modo oscuro (RF-21).

    Incluye ``:root`` con los 35 tokens claros, los colores NFPA fijos y los
    tokens invariantes de tipografía, radios, espaciado y alturas, y
    ``html.dark`` con los 35 tokens oscuros. Los neutros NFPA de ausencia son
    tokens adaptables dentro de los 35 y se sobrescriben en ``html.dark``.
    """
    claro = _bloque_css(
        ":root", PALETA_CLARA, "light", incluir_nfpa=True, incluir_diseno=True
    )
    oscuro = _bloque_css("html.dark", PALETA_OSCURA, "dark")
    return f"{claro}\n{oscuro}\n"


def script_tema_inicial() -> str:
    """Devuelve el script cliente mínimo que aplica el tema antes de React.

    Aplica la resolución inicial única binaria (RF-24): lee
    ``localStorage["theme"]`` dentro de ``try/catch`` (sin ``console.error``);
    si es exactamente ``"light"`` o ``"dark"`` la respeta y, si falta, es
    inválido o es ``"system"`` heredado, resuelve una sola vez según
    ``prefers-color-scheme: dark`` (claro si no hay detección), consolida el
    resultado en ``localStorage`` si el almacenamiento lo permite y lo expone en
    ``window.__modoTema``. Aplica la clase ``light``/``dark`` y ``colorScheme`` a
    ``document.documentElement`` tolerando almacenamiento bloqueado o fallos.

    Además envuelve ``Storage.prototype.setItem`` de forma idempotente (marca
    ``__temaSeguro``) para que un fallo solo de escritura —cuota agotada,
    almacenamiento restringido— tampoco haga fallar al proveedor React de Reflex,
    sin registrar errores en consola; si ``setItem`` funciona se delega en el
    original sin alterar su comportamiento. Tras resolver y consolidar el modo,
    envuelve también ``Storage.prototype.getItem`` para que una lectura de
    ``theme`` con valor ausente, inválido o ``"system"`` devuelva el valor
    binario consolidado de ``window.__modoTema`` al proveedor aunque la escritura
    haya fallado, y para que un fallo de lectura devuelva ``null`` en lugar de
    propagar la excepción, evitando su ``console.error``.
    """
    return """(function () {
  "use strict";
  try {
    var protoAlmacen = window.Storage && window.Storage.prototype;
    if (
      protoAlmacen &&
      typeof protoAlmacen.setItem === "function" &&
      !protoAlmacen.setItem.__temaSeguro
    ) {
      var setItemOriginal = protoAlmacen.setItem;
      var setItemSeguro = function () {
        try {
          return setItemOriginal.apply(this, arguments);
        } catch (error) {
          return undefined;
        }
      };
      setItemSeguro.__temaSeguro = true;
      protoAlmacen.setItem = setItemSeguro;
    }
  } catch (error) {}
  var clave = "theme";
  var prefiereOscuro = false;
  try {
    prefiereOscuro = !!(
      window.matchMedia &&
      window.matchMedia("(prefers-color-scheme: dark)").matches
    );
  } catch (error) {
    prefiereOscuro = false;
  }
  var modo = prefiereOscuro ? "dark" : "light";
  var claseInvalida = null;
  try {
    var guardada = window.localStorage.getItem(clave);
    if (guardada === "light" || guardada === "dark") {
      modo = guardada;
    } else {
      if (typeof guardada === "string" && guardada.length > 0) {
        claseInvalida = guardada;
      }
      try {
        window.localStorage.setItem(clave, modo);
      } catch (error) {}
    }
  } catch (error) {}
  window.__modoTema = modo;
  try {
    var protoLectura = window.Storage && window.Storage.prototype;
    if (
      protoLectura &&
      typeof protoLectura.getItem === "function" &&
      !protoLectura.getItem.__temaSeguro
    ) {
      var getItemOriginal = protoLectura.getItem;
      var getItemSeguro = function (claveConsulta) {
        var valor;
        try {
          valor = getItemOriginal.apply(this, arguments);
        } catch (error) {
          return null;
        }
        if (
          claveConsulta === "theme" &&
          valor !== "light" &&
          valor !== "dark"
        ) {
          return window.__modoTema;
        }
        return valor;
      };
      getItemSeguro.__temaSeguro = true;
      protoLectura.getItem = getItemSeguro;
    }
  } catch (error) {}
  try {
    var raiz = document.documentElement;
    if (raiz) {
      raiz.classList.remove("light", "dark");
      if (claseInvalida && !/\\s/.test(claseInvalida)) {
        try {
          raiz.classList.remove(claseInvalida);
        } catch (error) {}
      }
      raiz.classList.add(modo);
      raiz.style.colorScheme = modo;
    }
  } catch (error) {}
})();"""

