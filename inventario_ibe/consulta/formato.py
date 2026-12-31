"""Formatos exactos para tabla, indicador NFPA y ficha de detalle (RF-31 a RF-36, RF-39, RF-40).

Funciones puras, sin `reflex`, sin base de datos, sin reloj ni estado global. Los
números se muestran como decimal sin separador de miles, sin notación científica
y sin ceros decimales innecesarios, sin redondear ni alterar el valor almacenado.
"""

from __future__ import annotations

from collections.abc import Mapping
from decimal import Decimal

SIN_DATO = "Sin dato"
AUSENTE = "—"
SEPARADOR_BLOQUE = " · "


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
    """Recorta el peligro específico del cuadro NFPA a 4 caracteres + `…` (RF-35)."""
    limpio = texto.strip() if texto is not None else ""
    if not limpio:
        return AUSENTE
    if len(limpio) <= 4:
        return limpio
    return f"{limpio[:4]}…"


def descripcion_nfpa_accesible(
    salud: int | None,
    inflamabilidad: int | None,
    reactividad: int | None,
    especifico: str | None,
) -> str:
    """Descripción accesible de los cuatro campos NFPA (RF-36)."""
    valor_especifico = especifico.strip() if especifico is not None else ""
    if not valor_especifico:
        valor_especifico = "sin dato"
    return (
        f"Salud: {_nivel_nfpa_accesible(salud)}; "
        f"Inflamabilidad: {_nivel_nfpa_accesible(inflamabilidad)}; "
        f"Reactividad: {_nivel_nfpa_accesible(reactividad)}; "
        f"Peligro específico: {valor_especifico}"
    )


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
