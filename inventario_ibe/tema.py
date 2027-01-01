"""Módulo puro de tema claro/oscuro/sistema (RF-2, RF-3, RF-5, RF-7 a RF-10, RF-21, RF-24).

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

#: Clave de `localStorage` compartida con el proveedor de color mode de Reflex (RF-7).
CLAVE_ALMACENAMIENTO_TEMA = "theme"

#: Estados reconocidos de la preferencia de tema (RF-2, RF-7, RF-8).
ESTADOS_TEMA = ("light", "dark", "system")

#: Preferencia por defecto cuando no hay valor guardado o es inválido (RF-2, RF-8).
PREFERENCIA_POR_DEFECTO = "system"

#: Etiquetas visibles y accesibles del selector en español (RNF-5).
ETIQUETAS_TEMA = {
    "light": "Claro",
    "dark": "Oscuro",
    "system": "Sistema",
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

#: Valores de los 35 tokens en modo claro (paleta de la spec 002 y alertas 004).
PALETA_CLARA = {
    "fondo_pagina": "#F3F4F6",
    "superficie": "#FFFFFF",
    "superficie_alterna": "#F9FAFB",
    "superficie_tarjeta": "#FFFFFF",
    "superficie_hover": "#EFF6FF",
    "texto_principal": "#111827",
    "texto_secundario": "#4B5563",
    "texto_atenuado": "#6B7280",
    "borde": "#D1D5DB",
    "borde_fuerte": "#6B7280",
    "acento": "#1D4ED8",
    "acento_fuerte": "#1E3A8A",
    "acento_suave": "#DBEAFE",
    "texto_sobre_acento": "#FFFFFF",
    "anillo_foco": "#1D4ED8",
    "deshabilitado_fondo": "#F3F4F6",
    "deshabilitado_texto": "#9CA3AF",
    "deshabilitado_borde": "#D1D5DB",
    "overlay": "rgba(17, 24, 39, 0.45)",
    "estado_vacio_fondo": "#F9FAFB",
    "estado_vacio_borde": "#6B7280",
    "estado_vacio_texto": "#111827",
    "estado_error_fondo": "#FEF2F2",
    "estado_error_borde": "#B91C1C",
    "estado_error_texto": "#7F1D1D",
    "portal_fondo": "#FFFFFF",
    "nfpa_ausente_fondo": "#E5E7EB",
    "nfpa_ausente_texto": "#374151",
    "nfpa_ausente_borde": "#6B7280",
    "alerta_ambar_fondo": "#FEF3C7",
    "alerta_ambar_texto": "#78350F",
    "alerta_ambar_borde": "#B45309",
    "alerta_rojo_fondo": "#FEE2E2",
    "alerta_rojo_texto": "#7F1D1D",
    "alerta_rojo_borde": "#B91C1C",
}

#: Valores de los 35 tokens en modo oscuro (paleta neutra sobria tipo slate).
PALETA_OSCURA = {
    "fondo_pagina": "#0F172A",
    "superficie": "#1E293B",
    "superficie_alterna": "#162032",
    "superficie_tarjeta": "#243347",
    "superficie_hover": "#334155",
    "texto_principal": "#F8FAFC",
    "texto_secundario": "#CBD5E1",
    "texto_atenuado": "#94A3B8",
    "borde": "#334155",
    "borde_fuerte": "#94A3B8",
    "acento": "#60A5FA",
    "acento_fuerte": "#BFDBFE",
    "acento_suave": "#172554",
    "texto_sobre_acento": "#0B1220",
    "anillo_foco": "#93C5FD",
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
    """Devuelve una preferencia válida o ``"system"`` si falta o es inválida (RF-2, RF-8).

    Solo se reconocen exactamente ``"light"``, ``"dark"`` y ``"system"``; cualquier
    ausencia, valor vacío, texto distinto o tipo inesperado se trata como
    ``"system"``. No se normalizan mayúsculas ni espacios porque el valor guardado
    se interpreta literalmente, igual que el proveedor de color mode.
    """
    if isinstance(valor, str) and valor in ESTADOS_TEMA:
        return valor
    return PREFERENCIA_POR_DEFECTO


def etiqueta_tema(preferencia: object) -> str:
    """Devuelve la etiqueta en español de la preferencia; inválida → «Sistema»."""
    return ETIQUETAS_TEMA[normalizar_preferencia(preferencia)]


def resolver_modo(
    preferencia: object,
    prefiere_oscuro: bool | None = None,
) -> str:
    """Resuelve el modo activo ``"light"`` o ``"dark"`` (RF-3, RF-5).

    Una preferencia explícita ``"light"`` o ``"dark"`` manda sobre el sistema.
    Con ``"system"`` (o preferencia inválida) se usa ``"dark"`` solo si
    ``prefiere_oscuro`` es verdadero; ``False`` o ``None`` resuelven ``"light"``.
    """
    preferencia_normalizada = normalizar_preferencia(preferencia)
    if preferencia_normalizada in ("light", "dark"):
        return preferencia_normalizada
    if prefiere_oscuro:
        return "dark"
    return "light"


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


def _bloque_css(
    selector: str,
    tokens: dict[str, str],
    esquema_color: str,
    incluir_nfpa: bool = False,
) -> str:
    lineas = [f"{selector} {{", f"  color-scheme: {esquema_color};"]
    for token in TOKENS_TEMA:
        lineas.append(f"  {nombre_variable(token)}: {tokens[token]};")
    if incluir_nfpa:
        for grupo, valores in COLORES_NFPA.items():
            for rol in ("fondo", "texto", "borde"):
                lineas.append(f"  --nfpa-{grupo}-{rol}: {valores[rol]};")
    lineas.append("}")
    return "\n".join(lineas)


def variables_css() -> str:
    """Genera el CSS determinista de tokens para modo claro y modo oscuro (RF-21).

    Incluye ``:root`` con los 35 tokens claros, los colores NFPA fijos y
    ``html.dark`` con los 35 tokens oscuros. Los neutros NFPA de ausencia son
    tokens adaptables dentro de los 35 y se sobrescriben en ``html.dark``.
    """
    claro = _bloque_css(":root", PALETA_CLARA, "light", incluir_nfpa=True)
    oscuro = _bloque_css("html.dark", PALETA_OSCURA, "dark")
    return f"{claro}\n{oscuro}\n"


def script_tema_inicial() -> str:
    """Devuelve el script cliente mínimo que aplica el tema antes de React.

    Lee ``localStorage["theme"]`` dentro de ``try/catch`` (sin ``console.error``),
    valida exactamente ``"light"``, ``"dark"`` o ``"system"``, reemplaza un valor
    ausente/inválido por ``"system"`` (si el almacenamiento lo permite), resuelve
    ``system`` con ``prefers-color-scheme: dark`` y prefiere ``"light"`` si no hay
    detección, y aplica la clase ``light``/``dark`` y ``colorScheme`` a
    ``document.documentElement`` tolerando almacenamiento bloqueado o fallos.

    Además envuelve ``Storage.prototype.setItem`` de forma idempotente (marca
    ``__temaSeguro``) para que un fallo solo de escritura —cuota agotada,
    almacenamiento restringido— tampoco haga fallar al proveedor React de Reflex,
    sin registrar errores en consola; si ``setItem`` funciona se delega en el
    original sin alterar su comportamiento. Tras leer y sanear el valor inicial,
    envuelve también ``Storage.prototype.getItem`` para que una lectura de
    ``theme`` con valor inválido devuelva ``"system"`` al proveedor aunque la
    escritura de saneo haya fallado, y para que un fallo de lectura devuelva
    ``null`` en lugar de propagar la excepción, evitando su ``console.error``.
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
  var preferencia = "system";
  var claseInvalida = null;
  try {
    var guardada = window.localStorage.getItem(clave);
    if (guardada === "light" || guardada === "dark" || guardada === "system") {
      preferencia = guardada;
    } else {
      preferencia = "system";
      if (typeof guardada === "string" && guardada.length > 0) {
        claseInvalida = guardada;
      }
      try {
        window.localStorage.setItem(clave, "system");
      } catch (error) {
        preferencia = "system";
      }
    }
  } catch (error) {
    preferencia = "system";
  }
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
          valor !== null &&
          valor !== "light" &&
          valor !== "dark" &&
          valor !== "system"
        ) {
          return "system";
        }
        return valor;
      };
      getItemSeguro.__temaSeguro = true;
      protoLectura.getItem = getItemSeguro;
    }
  } catch (error) {}
  var prefiereOscuro = false;
  try {
    prefiereOscuro = !!(
      window.matchMedia &&
      window.matchMedia("(prefers-color-scheme: dark)").matches
    );
  } catch (error) {
    prefiereOscuro = false;
  }
  var modo = preferencia === "system" ? (prefiereOscuro ? "dark" : "light") : preferencia;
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
