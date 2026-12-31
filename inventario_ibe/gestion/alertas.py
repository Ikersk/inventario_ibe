"""Lógica pura de alertas de stock (RF-24, RF-26).

Sin `reflex`, sin base de datos ni estado global. El estado de alerta se calcula
a partir de `cantidad` y `stock_minimo`:
- «Agotado» cuando la cantidad definida es 0 (prevalece siempre).
- «Stock bajo» cuando la cantidad es mayor que 0, el stock mínimo está definido
  y la cantidad es menor o igual que el stock mínimo.
- Sin alerta cuando no hay cantidad definida o la cantidad supera el umbral (o
  no hay umbral definido).
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping

#: Estados internos de alerta (lista cerrada de dos valores).
ALERTA_AGOTADO = "agotado"
ALERTA_STOCK_BAJO = "stock_bajo"

#: Etiquetas visibles y accesibles en español (RF-25, RNF-5).
ETIQUETAS_ALERTA: dict[str, str] = {
    ALERTA_AGOTADO: "Agotado",
    ALERTA_STOCK_BAJO: "Stock bajo",
}


def _numero(valor: object) -> float | int | None:
    """Devuelve un número real no booleano o `None` si no es numérico."""
    if isinstance(valor, bool):
        return None
    if isinstance(valor, (int, float)):
        return valor
    return None


def estado_alerta(fila: Mapping[str, object]) -> str | None:
    """Estado de alerta de un reactivo: `None`, `"agotado"` o `"stock_bajo"` (RF-24)."""
    cantidad = _numero(fila.get("cantidad"))
    if cantidad is None:
        return None
    if cantidad == 0:
        return ALERTA_AGOTADO
    stock_minimo = _numero(fila.get("stock_minimo"))
    if cantidad > 0 and stock_minimo is not None and cantidad <= stock_minimo:
        return ALERTA_STOCK_BAJO
    return None


def etiqueta_alerta(estado: object) -> str | None:
    """Etiqueta visible en español de un estado de alerta o `None` si no aplica."""
    if not isinstance(estado, str):
        return None
    return ETIQUETAS_ALERTA.get(estado)


def solo_alertas(
    reactivos: Iterable[Mapping[str, object]],
) -> list[Mapping[str, object]]:
    """Filtra los reactivos que tienen alerta («Agotado» o «Stock bajo») (RF-26)."""
    return [reactivo for reactivo in reactivos if estado_alerta(reactivo) is not None]
