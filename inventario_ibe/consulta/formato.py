"""Formatos exactos para tabla, indicador NFPA, ficha y paginación (RF-31 a RF-36, RF-39, RF-40; 005: RF-8, RF-10, RF-14).

Funciones puras, sin `reflex`, sin base de datos, sin reloj ni estado global. Los
números se muestran como decimal sin separador de miles, sin notación científica
y sin ceros decimales innecesarios, sin redondear ni alterar el valor almacenado.
Las secciones de la ficha se obtienen agrupando los bloques existentes sin
cambiar la fuente de datos ni la lógica de consulta.
"""

from __future__ import annotations

from collections.abc import Mapping
from decimal import Decimal

from inventario_ibe.gestion.alertas import estado_alerta

SIN_DATO = "Sin dato"
AUSENTE = "—"
SEPARADOR_BLOQUE = " · "

#: Rótulos de las secciones de la ficha (RF-8).
TITULO_IDENTIFICACION = "Identificación"
TITULO_STOCK_UBICACION = "Stock y ubicación"
TITULO_SEGURIDAD_NFPA = "Seguridad NFPA 704"
TITULO_OBSERVACIONES = "Observaciones"

_ETIQUETAS_IDENTIFICACION = frozenset(
    {"Nombre", "Fórmula", "Categoría", "Marca", "Etiqueta", "Estado físico"}
)

#: Etiquetas cuyo valor literal es texto de máquina y se muestra en monoespaciada (RF-6).
ETIQUETAS_VALOR_MONO = frozenset({"Fórmula", "Etiqueta", "Código"})


def es_valor_mono(etiqueta: str) -> bool:
    """Indica si el valor literal de un bloque debe verse en monoespaciada (RF-6)."""
    return etiqueta in ETIQUETAS_VALOR_MONO
_ETIQUETAS_STOCK_UBICACION = frozenset(
    {
        "Zona",
        "Ubicación",
        "Cantidad",
        "Unidad",
        "Concentración",
        "Recipiente",
        "Número de envases",
        "Stock mínimo",
    }
)
_ETIQUETAS_SEGURIDAD_NFPA = frozenset({"NFPA 704", "Peligro específico"})
_ETIQUETAS_OBSERVACIONES = frozenset({"Observaciones"})

_CAMPOS_STOCK_REACTIVO = (
    "zona",
    "ubicacion",
    "cantidad",
    "unidad",
    "concentracion_valor",
    "concentracion_unidad",
    "recipiente",
    "nro_envases",
    "stock_minimo",
)


def numero_a_texto(valor: float | int) -> str:
    """Convierte un número a texto decimal legible sin notación científica (RF-33)."""
    decimal = Decimal(str(valor))
    if decimal == 0:
        return "0"
    texto = format(decimal, "f")
    if "." in texto:
        texto = texto.rstrip("0").rstrip(".")
    return texto


def _texto_limpio(valor: str | None) -> str:
    """Colapsa los espacios y recorta extremos; `None` o vacío pasa a cadena vacía."""
    if valor is None:
        return ""
    return " ".join(str(valor).split())


def _tiene_valor(valor: object) -> bool:
    """Indica si un campo tiene dato presente (no `None` ni texto vacío)."""
    if valor is None:
        return False
    if isinstance(valor, str):
        return bool(valor.strip())
    return True


def _texto_o_ausente(valor: object) -> str:
    """Texto de campo descriptivo: ausente o vacío se muestra como `Sin dato`."""
    if valor is None:
        return SIN_DATO
    texto = str(valor).strip()
    return texto or SIN_DATO


def _numero_o_ausente(valor: object) -> str:
    """Número opcional: ausente se muestra como `Sin dato`."""
    if valor is None:
        return SIN_DATO
    if isinstance(valor, (int, float)) and not isinstance(valor, bool):
        return numero_a_texto(valor)
    texto = str(valor).strip()
    return texto or SIN_DATO


def _nivel_nfpa_accesible(valor: object) -> str:
    """Nivel NFPA para la descripción accesible: ausente es `sin dato`."""
    if valor is None:
        return "sin dato"
    if isinstance(valor, (int, float)) and not isinstance(valor, bool):
        return numero_a_texto(valor)
    texto = str(valor).strip()
    return texto or "sin dato"


def formatear_stock(
    cantidad: float | int | None,
    unidad: str | None,
    nro_envases: int | None,
) -> str:
    """Formatea cantidad/unidad y envases según RF-31."""
    unidad_limpia = _texto_limpio(unidad)

    if cantidad is not None:
        parte_cantidad = numero_a_texto(cantidad)
        if unidad_limpia:
            parte_cantidad = f"{parte_cantidad} {unidad_limpia}"
    else:
        parte_cantidad = unidad_limpia

    parte_envases = ""
    if nro_envases is not None:
        cantidad_envases = numero_a_texto(nro_envases)
        etiqueta = "envase" if nro_envases == 1 else "envases"
        parte_envases = f"{cantidad_envases} {etiqueta}"

    partes = [parte for parte in (parte_cantidad, parte_envases) if parte]
    if not partes:
        return AUSENTE
    return SEPARADOR_BLOQUE.join(partes)


def formatear_zona_ubicacion(zona: str | None, ubicacion: str | None) -> str:
    """Formatea Zona y Ubicación según RF-32 sin separador con lado vacío."""
    zona_limpia = _texto_limpio(zona)
    ubicacion_limpia = _texto_limpio(ubicacion)

    if not zona_limpia and not ubicacion_limpia:
        return AUSENTE
    if not ubicacion_limpia:
        return zona_limpia
    if not zona_limpia:
        return ubicacion_limpia
    if zona_limpia.casefold() == ubicacion_limpia.casefold():
        return zona_limpia
    return f"{zona_limpia}{SEPARADOR_BLOQUE}{ubicacion_limpia}"


def formatear_concentracion(
    valor: float | int | None,
    unidad: str | None,
    ausente: str = SIN_DATO,
) -> str:
    """Formatea concentración valor+unidad sin inventar valores (RF-39)."""
    unidad_limpia = _texto_limpio(unidad)
    if valor is not None:
        numero = numero_a_texto(valor)
        return f"{numero} {unidad_limpia}" if unidad_limpia else numero
    if unidad_limpia:
        return unidad_limpia
    return ausente


def recortar_peligro_especifico(texto: str | None) -> str:
    """Recorta el peligro específico del cuadro NFPA a 2 caracteres sin elipsis (RF-26)."""
    limpio = texto.strip() if texto is not None else ""
    if not limpio:
        return AUSENTE
    if len(limpio) <= 2:
        return limpio
    return limpio[:2]


def descripcion_nfpa_accesible(
    salud: int | None,
    inflamabilidad: int | None,
    reactividad: int | None,
    especifico: str | None,
) -> str:
    """Descripción accesible con «·» y «Específico» condicional (RF-27)."""
    partes = [
        f"Salud: {_nivel_nfpa_accesible(salud)}",
        f"Inflamabilidad: {_nivel_nfpa_accesible(inflamabilidad)}",
        f"Reactividad: {_nivel_nfpa_accesible(reactividad)}",
    ]
    valor_especifico = especifico.strip() if especifico is not None else ""
    if valor_especifico:
        partes.append(f"Específico: {valor_especifico}")
    return " · ".join(partes)


def formatear_estado_prestamo(estado: str | None) -> str:
    """Muestra el estado de préstamo capitalizado sin alterar el valor almacenado."""
    if estado is None:
        return SIN_DATO
    limpio = estado.strip()
    if not limpio:
        return SIN_DATO
    return limpio.capitalize()


def _bloque_nfpa(reactivo: Mapping[str, object]) -> str:
    """Niveles NFPA numéricos con sus etiquetas para la ficha (RF-39)."""
    return (
        f"Salud: {_numero_o_ausente(reactivo.get('nfpa_salud'))}; "
        f"Inflamabilidad: {_numero_o_ausente(reactivo.get('nfpa_inflamabilidad'))}; "
        f"Reactividad: {_numero_o_ausente(reactivo.get('nfpa_reactividad'))}"
    )


def bloques_detalle_reactivo(
    reactivo: Mapping[str, object],
) -> list[tuple[str, str]]:
    """Construye los 17 bloques de la ficha de un reactivo en orden RF-39/RF-23."""
    return [
        ("Nombre", _texto_o_ausente(reactivo.get("nombre"))),
        ("Fórmula", _texto_o_ausente(reactivo.get("formula"))),
        ("Zona", _texto_o_ausente(reactivo.get("zona"))),
        ("Ubicación", _texto_o_ausente(reactivo.get("ubicacion"))),
        ("Categoría", _texto_o_ausente(reactivo.get("categoria"))),
        ("Marca", _texto_o_ausente(reactivo.get("marca"))),
        ("Etiqueta", _texto_o_ausente(reactivo.get("etiqueta"))),
        ("Estado físico", _texto_o_ausente(reactivo.get("estado_fisico"))),
        ("Cantidad", _numero_o_ausente(reactivo.get("cantidad"))),
        ("Unidad", _texto_o_ausente(reactivo.get("unidad"))),
        (
            "Concentración",
            formatear_concentracion(
                reactivo.get("concentracion_valor"),
                reactivo.get("concentracion_unidad"),
            ),
        ),
        ("Recipiente", _texto_o_ausente(reactivo.get("recipiente"))),
        ("Número de envases", _numero_o_ausente(reactivo.get("nro_envases"))),
        ("Stock mínimo", _numero_o_ausente(reactivo.get("stock_minimo"))),
        ("NFPA 704", _bloque_nfpa(reactivo)),
        ("Peligro específico", _texto_o_ausente(reactivo.get("nfpa_especifico"))),
        ("Observaciones", _texto_o_ausente(reactivo.get("observaciones"))),
    ]


def bloques_detalle_biblioteca(
    libro: Mapping[str, object],
) -> list[tuple[str, str]]:
    """Construye los 5 bloques de la ficha de un material bibliográfico (RF-40)."""
    estado = libro.get("estado_prestamo")
    return [
        ("Título", _texto_o_ausente(libro.get("titulo"))),
        ("Autor", _texto_o_ausente(libro.get("autor"))),
        ("Categoría", _texto_o_ausente(libro.get("categoria"))),
        ("Código", _texto_o_ausente(libro.get("codigo"))),
        (
            "Estado de préstamo",
            formatear_estado_prestamo(estado if isinstance(estado, str) else None),
        ),
    ]


def tiene_datos_nfpa(
    salud: object,
    inflamabilidad: object,
    reactividad: object,
    especifico: object,
) -> bool:
    """Indica si algún campo NFPA 704 tiene dato o todos están ausentes (RF-10)."""
    return any(
        _tiene_valor(valor)
        for valor in (salud, inflamabilidad, reactividad, especifico)
    )


def _filtrar_bloques(
    bloques: list[tuple[str, str]],
    etiquetas: frozenset[str],
) -> list[tuple[str, str]]:
    """Conserva los bloques cuya etiqueta pertenece a una sección, en su orden."""
    return [bloque for bloque in bloques if bloque[0] in etiquetas]


def secciones_detalle_reactivo(
    reactivo: Mapping[str, object],
) -> list[dict[str, object]]:
    """Agrupa los bloques de la ficha de reactivo en secciones (RF-8).

    «Identificación» se muestra siempre; las demás secciones se omiten cuando
    el registro no tiene ningún dato presente en ellas. Los campos ausentes de
    una sección visible conservan el valor «Sin dato».
    """
    bloques = bloques_detalle_reactivo(reactivo)
    secciones: list[dict[str, object]] = [
        {
            "titulo": TITULO_IDENTIFICACION,
            "bloques": _filtrar_bloques(bloques, _ETIQUETAS_IDENTIFICACION),
        }
    ]
    if any(
        _tiene_valor(reactivo.get(campo)) for campo in _CAMPOS_STOCK_REACTIVO
    ):
        secciones.append(
            {
                "titulo": TITULO_STOCK_UBICACION,
                "bloques": _filtrar_bloques(bloques, _ETIQUETAS_STOCK_UBICACION),
            }
        )
    if tiene_datos_nfpa(
        reactivo.get("nfpa_salud"),
        reactivo.get("nfpa_inflamabilidad"),
        reactivo.get("nfpa_reactividad"),
        reactivo.get("nfpa_especifico"),
    ):
        secciones.append(
            {
                "titulo": TITULO_SEGURIDAD_NFPA,
                "bloques": _filtrar_bloques(bloques, _ETIQUETAS_SEGURIDAD_NFPA),
            }
        )
    if _tiene_valor(reactivo.get("observaciones")):
        secciones.append(
            {
                "titulo": TITULO_OBSERVACIONES,
                "bloques": _filtrar_bloques(bloques, _ETIQUETAS_OBSERVACIONES),
            }
        )
    return secciones


def secciones_detalle_biblioteca(
    libro: Mapping[str, object],
) -> list[dict[str, object]]:
    """Agrupa la ficha bibliográfica en su única sección «Identificación» (RF-8)."""
    return [
        {
            "titulo": TITULO_IDENTIFICACION,
            "bloques": bloques_detalle_biblioteca(libro),
        }
    ]



def resumen_rapido_ficha(
    registro: Mapping[str, object],
    origen: str,
) -> list[dict[str, object]]:
    """Datos clave de la ficha para la franja de resumen rápido (RF-28, RF-29).

    Devuelve items ``{etiqueta, valor, mono, tabular, alerta}``. En reactivos
    incluye nombre, fórmula (solo si existe, en monoespaciada) y stock con
    cifras tabulares y su estado de alerta solo si aplica; no incluye ningún
    indicador NFPA. En registros bibliográficos degrada a título y al campo
    secundario que exista (autor o, en su defecto, categoría), sin fórmula,
    stock ni insignia.
    """
    if origen == "biblioteca":
        titulo_item: dict[str, object] = {
            "etiqueta": "Título",
            "valor": _texto_o_ausente(registro.get("titulo")),
            "mono": False,
            "tabular": False,
            "alerta": None,
        }
        resumen = [titulo_item]
        if _tiene_valor(registro.get("autor")):
            resumen.append(
                {
                    "etiqueta": "Autor",
                    "valor": _texto_o_ausente(registro.get("autor")),
                    "mono": False,
                    "tabular": False,
                    "alerta": None,
                }
            )
        elif _tiene_valor(registro.get("categoria")):
            resumen.append(
                {
                    "etiqueta": "Categoría",
                    "valor": _texto_o_ausente(registro.get("categoria")),
                    "mono": False,
                    "tabular": False,
                    "alerta": None,
                }
            )
        return resumen

    resumen = [
        {
            "etiqueta": "Nombre",
            "valor": _texto_o_ausente(registro.get("nombre")),
            "mono": False,
            "tabular": False,
            "alerta": None,
        }
    ]
    formula = registro.get("formula")
    if _tiene_valor(formula):
        resumen.append(
            {
                "etiqueta": "Fórmula",
                "valor": str(formula).strip(),
                "mono": True,
                "tabular": False,
                "alerta": None,
            }
        )
    cantidad = registro.get("cantidad")
    cantidad_valor = (
        cantidad
        if isinstance(cantidad, (int, float)) and not isinstance(cantidad, bool)
        else None
    )
    unidad = registro.get("unidad")
    unidad_valor = unidad if isinstance(unidad, str) else None
    envases = registro.get("nro_envases")
    envases_valor = (
        envases
        if isinstance(envases, int) and not isinstance(envases, bool)
        else None
    )
    resumen.append(
        {
            "etiqueta": "Stock",
            "valor": formatear_stock(cantidad_valor, unidad_valor, envases_valor),
            "mono": False,
            "tabular": True,
            "alerta": estado_alerta(registro),
        }
    )
    return resumen

def resumen_rango(inicio: int, fin: int, total: int) -> str:
    """Redacción única de paginación: «Mostrando X–Y de N» o «0 resultados» (RF-14)."""
    if total == 0:
        return "0 resultados"
    return f"Mostrando {inicio}–{fin} de {total}"
