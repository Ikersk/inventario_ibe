"""Componentes visuales reutilizables de la aplicación.

`marca`, `nfpa_badge` y `data_table_shell` pueden reutilizarse sin arrastrar la
lógica del inventario del laboratorio (RF-43). `kpi` y `filtros` agrupan los
controles de la consulta y reciben datos y handlers primitivos.
"""

from __future__ import annotations

from inventario_ibe.components.data_table_shell import ColumnaTabla, data_table_shell
from inventario_ibe.components.ficha_detalle import ESTILOS_FICHA, ficha_detalle
from inventario_ibe.components.filtros import (
    ESTILOS_FILTROS,
    barra_busqueda,
    boton_limpiar_filtros,
    interruptor_riesgo_alto,
    selector_ubicacion,
)
from inventario_ibe.components.kpi import ESTILOS_KPI, tarjeta_kpi
from inventario_ibe.components.marca import marca
from inventario_ibe.components.nfpa_badge import nfpa_badge
from inventario_ibe.components.selector_tema import (
    ESTILOS_SELECTOR_TEMA,
    fijar_modo,
    selector_tema,
)

__all__ = [
    "ColumnaTabla",
    "ESTILOS_FICHA",
    "ESTILOS_FILTROS",
    "ESTILOS_KPI",
    "ESTILOS_SELECTOR_TEMA",
    "barra_busqueda",
    "boton_limpiar_filtros",
    "data_table_shell",
    "ficha_detalle",
    "fijar_modo",
    "interruptor_riesgo_alto",
    "marca",
    "nfpa_badge",
    "selector_tema",
    "selector_ubicacion",
    "tarjeta_kpi",
]
