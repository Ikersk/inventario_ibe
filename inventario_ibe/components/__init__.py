"""Componentes visuales reutilizables de la aplicación.

`marca`, `nfpa_badge` y `data_table_shell` pueden reutilizarse sin arrastrar la
lógica del inventario del laboratorio (RF-43). `kpi` y `filtros` agrupan los
controles de la consulta y reciben datos y handlers primitivos.
"""

from __future__ import annotations

from inventario_ibe.components.catalogo import (
    ESTILOS_CATALOGO,
    seccion_catalogos,
)
from inventario_ibe.components.data_table_shell import ColumnaTabla, data_table_shell
from inventario_ibe.components.dialogos_gestion import (
    ESTILOS_DIALOGOS_GESTION,
    dialogo_eliminar_responsable,
    dialogo_renombrar_catalogo,
    dialogo_renombrar_responsable,
)
from inventario_ibe.components.ficha_detalle import ESTILOS_FICHA, ficha_detalle
from inventario_ibe.components.filtros import (
    ESTILOS_FILTROS,
    barra_busqueda,
    boton_limpiar_filtros,
    grupo_interruptores,
    interruptor_riesgo_alto,
    interruptor_solo_stock_bajo,
    selector_ubicacion,
)
from inventario_ibe.components.alerta_stock import (
    ESTILOS_ALERTA_STOCK,
    alerta_stock,
)
from inventario_ibe.components.descuento import (
    ESTILOS_DESCUENTO,
    cuerpo_descuento,
)
from inventario_ibe.components.dialogo_confirmacion import (
    ESTILOS_DIALOGO_CONFIRMACION,
    dialogo_confirmacion,
)
from inventario_ibe.components.esqueleto import (
    ESTILOS_ESQUELETO,
    esqueleto_catalogos,
    esqueleto_historial,
    esqueleto_inventario,
)
from inventario_ibe.components.extensible_select import (
    ESTILOS_EXTENSIBLE_SELECT,
    extensible_select,
)
from inventario_ibe.components.formulario import (
    ESTILOS_FORMULARIO,
    cuerpo_formulario,
    dialogo_formulario,
    formulario_biblioteca,
    formulario_reactivo,
)
from inventario_ibe.components.historial import ESTILOS_HISTORIAL, historial
from inventario_ibe.components.importar import ESTILOS_IMPORTAR, importar
from inventario_ibe.components.kpi import ESTILOS_KPI, tarjeta_kpi
from inventario_ibe.components.marca import marca
from inventario_ibe.components.nfpa_badge import nfpa_badge

__all__ = [
    "ColumnaTabla",
    "ESTILOS_ALERTA_STOCK",
    "ESTILOS_CATALOGO",
    "ESTILOS_DESCUENTO",
    "ESTILOS_DIALOGO_CONFIRMACION",
    "ESTILOS_DIALOGOS_GESTION",
    "ESTILOS_EXTENSIBLE_SELECT",
    "ESTILOS_FICHA",
    "ESTILOS_FILTROS",
    "ESTILOS_FORMULARIO",
    "ESTILOS_ESQUELETO",
    "ESTILOS_HISTORIAL",
    "ESTILOS_IMPORTAR",
    "ESTILOS_KPI",
    "alerta_stock",
    "barra_busqueda",
    "boton_limpiar_filtros",
    "data_table_shell",
    "cuerpo_descuento",
    "cuerpo_formulario",
    "dialogo_confirmacion",
    "dialogo_eliminar_responsable",
    "dialogo_formulario",
    "dialogo_renombrar_catalogo",
    "dialogo_renombrar_responsable",
    "esqueleto_catalogos",
    "esqueleto_historial",
    "esqueleto_inventario",
    "extensible_select",
    "ficha_detalle",
    "formulario_biblioteca",
    "formulario_reactivo",
    "grupo_interruptores",
    "historial",
    "importar",
    "interruptor_riesgo_alto",
    "interruptor_solo_stock_bajo",
    "marca",
    "nfpa_badge",
    "seccion_catalogos",
    "selector_ubicacion",
    "tarjeta_kpi",
]
