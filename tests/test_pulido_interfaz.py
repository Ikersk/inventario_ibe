"""Pruebas de invariantes de componentes del pulido visual (spec 005, RF-2, RF-7, RF-8, RF-9, RF-11).

No importan `reflex` ni los componentes de la aplicación: leen el código con
`ast`/texto y prueban las funciones puras de secciones de `consulta.formato`.
"""

from __future__ import annotations

import ast
from pathlib import Path

from inventario_ibe.consulta.formato import (
    secciones_detalle_biblioteca,
    secciones_detalle_reactivo,
)

RAIZ = Path(__file__).resolve().parents[1]
COMPONENTES = RAIZ / "inventario_ibe" / "components"
ARCHIVO_FICHA = COMPONENTES / "ficha_detalle.py"
ARCHIVO_DIALOGO = COMPONENTES / "dialogo_confirmacion.py"
ARCHIVO_IMPORTAR = COMPONENTES / "importar.py"
ARCHIVO_FORMULARIO = COMPONENTES / "formulario.py"
ARCHIVO_DESCUENTO = COMPONENTES / "descuento.py"
ARCHIVO_TABLA = COMPONENTES / "data_table_shell.py"
ARCHIVO_ESQUELETO = COMPONENTES / "esqueleto.py"
ARCHIVO_ESTADO = RAIZ / "inventario_ibe" / "estado.py"
PAGINA_REACTIVOS = RAIZ / "inventario_ibe" / "paginas" / "reactivos.py"
PAGINA_BIBLIOTECA = RAIZ / "inventario_ibe" / "paginas" / "biblioteca.py"


def _modulos_importados(ruta: Path) -> set[str]:
    arbol = ast.parse(ruta.read_text(encoding="utf-8"), filename=str(ruta))
    modulos: set[str] = set()
    for nodo in ast.walk(arbol):
        if isinstance(nodo, ast.Import):
            for alias in nodo.names:
                modulos.add(alias.name)
        elif isinstance(nodo, ast.ImportFrom):
            base = "." * nodo.level + (nodo.module or "")
            modulos.add(base)
            if base in ("inventario_ibe", "inventario_ibe.components"):
                for alias in nodo.names:
                    modulos.add(f"{base}.{alias.name}")
    return modulos


def test_ficha_secciones_orden_y_omision_sin_datos_nfpa() -> None:
    completo = secciones_detalle_reactivo(
        {
            "nombre": "Ácido",
            "zona": "Estantes",
            "cantidad": 5,
            "nfpa_salud": 2,
            "observaciones": "Nota",
        }
    )
    assert [seccion["titulo"] for seccion in completo] == [
        "Identificación",
        "Stock y ubicación",
        "Seguridad NFPA 704",
        "Observaciones",
    ]
    assert [seccion["titulo"] for seccion in secciones_detalle_reactivo({})] == [
        "Identificación"
    ]
    sin_nfpa = secciones_detalle_reactivo(
        {"nombre": "Agua", "cantidad": 5, "observaciones": "Nota"}
    )
    assert "Seguridad NFPA 704" not in [
        seccion["titulo"] for seccion in sin_nfpa
    ]
    parcial = secciones_detalle_reactivo(
        {"nombre": "Agua", "nfpa_especifico": "Corrosivo"}
    )
    assert [seccion["titulo"] for seccion in parcial] == [
        "Identificación",
        "Seguridad NFPA 704",
    ]
    assert [seccion["titulo"] for seccion in secciones_detalle_biblioteca({})] == [
        "Identificación"
    ]


def test_ficha_detalle_usa_secciones_y_alerta_en_stock_y_ubicacion() -> None:
    fuente = ARCHIVO_FICHA.read_text(encoding="utf-8")
    assert "def ficha_detalle(" in fuente
    for fragmento in (
        "secciones",
        "modo",
        "etiqueta_accesible",
        "rx.foreach",
        "alerta_stock(alerta)",
        '"Stock y ubicación"',
        "aria-label",
        "rx.dialog.root",
        "rx.dialog.content",
        "ficha-resumen",
        "ficha-cuadricula",
        "resumen",
        'grid_template_columns": "repeat(2, minmax(0, 1fr))"',
        "border_bottom",
    ):
        assert fragmento in fuente, f"Falta {fragmento!r} en ficha_detalle.py"
    assert "rx.dialog.description" not in fuente
    assert "descripcion" not in fuente
    assert fuente.count("alerta_stock(") == 2
    assert "--tema-acento" not in fuente
    assert "--tema-alerta-rojo" not in fuente


def test_ficha_detalle_acciones_neutras_y_textos_exactos() -> None:
    fuente = ARCHIVO_FICHA.read_text(encoding="utf-8")
    for fragmento in (
        'texto_editar: str = "Editar"',
        'texto_descontar: str = "Descontar consumo"',
        'texto_eliminar: str = "Eliminar"',
        "on_editar",
        "on_descontar",
        "on_eliminar",
        'class_name="ficha-editar"',
        'class_name="ficha-descontar"',
        'class_name="ficha-eliminar"',
        "_TEMA_SUPERFICIE",
        "_TEMA_BORDE_FUERTE",
    ):
        assert fragmento in fuente, f"Falta {fragmento!r} en ficha_detalle.py"
    assert fuente.count("_boton_accion(") >= 4
    assert "var(--tema-" in fuente


def test_ficha_detalle_titulo_accesible_dinamico_y_modos() -> None:
    fuente = ARCHIVO_FICHA.read_text(encoding="utf-8")
    for fragmento in (
        "contenido_editar",
        "contenido_descontar",
        "etiqueta_accesible",
        "modo",
    ):
        assert fragmento in fuente, f"Falta {fragmento!r} en ficha_detalle.py"
    assert '"aria-label": etiqueta_accesible' in fuente
    assert "Detalle del reactivo" not in fuente
    fuente_estado = (RAIZ / "inventario_ibe" / "estado.py").read_text(
        encoding="utf-8"
    )
    for titulo in (
        "Editar reactivo",
        "Editar material",
        "Descontar consumo",
    ):
        assert titulo in fuente_estado
    assert "return self.ficha_titulo" in fuente_estado
    assert 'return "Detalle del reactivo"' not in fuente_estado
    assert 'return "Detalle del material"' not in fuente_estado
    for ruta in (PAGINA_REACTIVOS, PAGINA_BIBLIOTECA):
        fuente_pagina = ruta.read_text(encoding="utf-8")
        assert "Detalle del reactivo" in fuente_pagina
        assert "Detalle del material" in fuente_pagina


def test_selector_tema_peso_fijo_sin_cambio_al_activarse() -> None:
    fuente = (COMPONENTES / "boton_tema.py").read_text(encoding="utf-8")
    assert '"font_weight": "var(--tema-peso-medio, 500)"' in fuente
    assert "set_color_mode" in fuente
    assert "rx.icon(" in fuente
    assert "prefers-reduced-motion" in fuente
    assert "selector_tema" not in fuente


def test_reserva_sin_dato_fuera_de_ficha() -> None:
    descuento = (COMPONENTES / "descuento.py").read_text(encoding="utf-8")
    formulario = (COMPONENTES / "formulario.py").read_text(encoding="utf-8")
    assert '"Sin dato"' not in descuento
    assert 'placeholder: str = "Sin dato"' not in formulario
    assert 'placeholder="Sin dato"' not in formulario


def test_ficha_detalle_aislada_solo_consume_alerta_stock() -> None:
    modulos = _modulos_importados(ARCHIVO_FICHA)
    prohibidos = (
        "inventario_ibe.models",
        "inventario_ibe.estado",
        "inventario_ibe.consulta",
        "inventario_ibe.paginas",
        "inventario_ibe.db",
        "inventario_ibe.tema",
    )
    for modulo in modulos:
        for prohibido in prohibidos:
            assert modulo != prohibido and not modulo.startswith(f"{prohibido}."), (
                f"ficha_detalle.py no debe importar {modulo}"
            )


def test_dialogo_confirmacion_eliminar_primario_con_peligro() -> None:
    fuente = ARCHIVO_DIALOGO.read_text(encoding="utf-8")
    for fragmento in (
        "rx.alert_dialog",
        '"Eliminar"',
        '"Cancelar"',
        'role="alert"',
        "on_open_change",
        "2.75rem",
        "var(--tema-altura-control-escritorio, 36px)",
        "focus-visible",
        "var(--tema-",
    ):
        assert fragmento in fuente, f"Falta {fragmento!r} en dialogo_confirmacion.py"
    assert "--tema-acento" not in fuente
    accion = fuente.split("rx.alert_dialog.action(", 1)[1]
    assert '"background_color": _VAR_ERROR_BORDE' in accion
    assert '"color": _VAR_TEXTO_SOBRE_ACENTO' in accion
    assert '"font_weight": "var(--tema-peso-medio, 500)"' in accion
    for modulo in _modulos_importados(ARCHIVO_DIALOGO):
        assert not modulo.startswith("inventario_ibe"), (
            f"dialogo_confirmacion.py debe seguir aislado; importa {modulo}"
        )


def test_importar_primario_unico_por_paso_y_sin_descripcion() -> None:
    fuente = ARCHIVO_IMPORTAR.read_text(encoding="utf-8")
    for fragmento in (
        'TEXTO_VALIDAR = "Validar archivo"',
        'TEXTO_CONFIRMAR = "Confirmar importación"',
        'TEXTO_ELEGIR_OTRO = "Elegir otro archivo"',
        'TEXTO_CANCELAR = "Cancelar"',
        "TEXTO_EFECTO",
        "sin modificar ni eliminar",
        "rx.dialog.root",
    ):
        assert fragmento in fuente, f"Falta {fragmento!r} en importar.py"
    assert "rx.alert_dialog" not in fuente
    assert "rx.dialog.description" not in fuente
    assert "TEXTO_DESCRIPCION" not in fuente

    bloques = {
        "seleccion": fuente.split("def _paso_seleccion", 1)[1].split(
            "def _paso_resumen", 1
        )[0],
        "resumen": fuente.split("def _paso_resumen", 1)[1].split(
            "def _paso_error", 1
        )[0],
        "error": fuente.split("def _paso_error", 1)[1].split(
            "def importar", 1
        )[0],
    }
    esperado = {
        "seleccion": "TEXTO_VALIDAR",
        "resumen": "TEXTO_CONFIRMAR",
        "error": "TEXTO_ELEGIR_OTRO",
    }
    for paso, bloque in bloques.items():
        assert bloque.count("primario=True") == 1, (
            f"El paso {paso} debe tener un único botón primario"
        )
        assert esperado[paso] in bloque
    assert "primario=False" in fuente
    assert "_VAR_ACENTO if primario else _VAR_SUPERFICIE" in fuente
    assert "var(--tema-" in fuente


def test_formulario_split_cuerpo_sin_raiz_y_dialogo_creacion() -> None:
    fuente = ARCHIVO_FORMULARIO.read_text(encoding="utf-8")
    assert "def cuerpo_formulario(" in fuente
    assert "def dialogo_formulario(" in fuente
    assert "formulario-campo-nombre" in fuente
    assert "formulario-campo-titulo" in fuente
    assert '"Nuevo reactivo"' in fuente
    assert '"Nuevo material bibliográfico"' in fuente
    assert "rx.dialog.root" in fuente
    assert "rx.dialog.description" not in fuente
    assert "Guardar" in fuente
    assert "Cancelar" in fuente
    assert "on_cancelar" in fuente
    assert "var(--tema-" in fuente

    cuerpo, dialogo = fuente.split("def dialogo_formulario(", 1)
    assert "rx.dialog.root" not in cuerpo.split("def cuerpo_formulario(", 1)[1]
    assert "rx.dialog.root" in dialogo
    assert "cuerpo_formulario(" in dialogo
    assert "formulario_abierto" in dialogo


def test_descuento_cuerpo_sin_raiz_aplicar_primario_y_cancelar_secundario() -> None:
    fuente = ARCHIVO_DESCUENTO.read_text(encoding="utf-8")
    assert "def cuerpo_descuento(" in fuente
    assert "rx.dialog.root" not in fuente
    assert "descuento-cantidad" in fuente
    assert '"Aplicar"' in fuente or "'Aplicar'" in fuente
    assert "Cancelar" in fuente
    assert "aplicar_descuento_ui" in fuente
    assert "cancelar_accion" in fuente
    assert "var(--tema-" in fuente
    assert "2.75rem" in fuente
    assert "var(--tema-altura-control-escritorio, 36px)" in fuente
    assert 'role="alert"' in fuente
    assert "Disponible" in fuente
    assert "Unidad" in fuente
    assert "Cantidad a descontar" in fuente


def test_paginas_integran_raiz_unica_y_dialogo_de_creacion() -> None:
    for ruta, origen, otro in (
        (PAGINA_REACTIVOS, "reactivos", "biblioteca"),
        (PAGINA_BIBLIOTECA, "biblioteca", "reactivos"),
    ):
        fuente = ruta.read_text(encoding="utf-8")
        for fragmento in (
            "EstadoConsulta.ficha_modo",
            "EstadoConsulta.ficha_secciones",
            "EstadoConsulta.ficha_titulo_accesible",
            "contenido_editar=",
            "on_open_change=EstadoConsulta.cancelar_accion",
            f'cuerpo_formulario("{origen}"',
            f'dialogo_formulario("{origen}")',
        ):
            assert fragmento in fuente, (
                f"Falta {fragmento!r} en {ruta.name}"
            )
        assert "formulario_reactivo()" not in fuente
        assert "formulario_biblioteca()" not in fuente
        assert "descuento()" not in fuente.replace("cuerpo_descuento()", "")
        assert f'cuerpo_formulario("{otro}"' not in fuente
        assert "rx.dialog.root" not in fuente

    reactivos = PAGINA_REACTIVOS.read_text(encoding="utf-8")
    assert "contenido_descontar=cuerpo_descuento()" in reactivos
    assert "on_descontar=EstadoConsulta.abrir_descuento_ficha" in reactivos
    biblioteca = PAGINA_BIBLIOTECA.read_text(encoding="utf-8")
    assert "contenido_descontar" not in biblioteca
    assert "on_descontar" not in biblioteca


def test_foco_a_primer_campo_y_encabezado_al_cancelar() -> None:
    fuente_estado = ARCHIVO_ESTADO.read_text(encoding="utf-8")
    for fragmento in (
        "formulario-campo-nombre",
        "descuento-cantidad",
        "ficha-titulo",
        "setTimeout",
        "getElementById",
        "focus()",
        "60",
        "rx.call_script",
    ):
        assert fragmento in fuente_estado, f"Falta {fragmento!r} en estado.py"
    fuente_ficha = ARCHIVO_FICHA.read_text(encoding="utf-8")
    assert "ficha-titulo" in fuente_ficha


def test_data_table_shell_panel_cabeceras_y_celdas_de_una_linea() -> None:
    fuente = ARCHIVO_TABLA.read_text(encoding="utf-8")
    for fragmento in (
        "table-layout: auto",
        '"table_layout": "auto"',
        '"white_space": "nowrap"',
        '"overflow": "hidden"',
        '"text_overflow": "ellipsis"',
        "una_linea",
        "principal",
        "proporcion",
        "ancho_minimo",
        "tabular",
        "tabular-nums",
        "_TEMA_TEXTO_SECUNDARIO",
        "rx-dt-panel",
        '"overflow_x": "auto"',
        "rx-dt-una-linea",
        "title",
    ):
        assert fragmento in fuente, f"Falta {fragmento!r} en data_table_shell.py"
    assert "table-layout: fixed" not in fuente
    assert '"table_layout": "fixed"' not in fuente
    assert ".rx-dt-tabla th,\n.rx-dt-tabla td {\n  min-width: 0;" not in fuente
    # Aislamiento: sin imports del proyecto ni del módulo de tema.
    for modulo in _modulos_importados(ARCHIVO_TABLA):
        assert not modulo.startswith("inventario_ibe"), (
            f"data_table_shell.py debe seguir aislado; importa {modulo}"
        )


def test_data_table_shell_chevron_estatico_y_fila_completa_clicable() -> None:
    fuente = ARCHIVO_TABLA.read_text(encoding="utf-8")
    for fragmento in (
        "rx.icon(",
        "chevron-right",
        "aria-hidden",
        "pista_estatica",
        "rx-dt-pista",
        "rx-dt-fila-interactiva",
        '"cursor": "pointer"',
        "background-color: var(--tema-superficie-hover",
        "on_row_click",
    ):
        assert fragmento in fuente, f"Falta {fragmento!r} en data_table_shell.py"


def test_data_table_shell_paginacion_resumen_y_tabulares() -> None:
    fuente = ARCHIVO_TABLA.read_text(encoding="utf-8")
    for fragmento in (
        "Mostrando ",
        "RESUMEN_VACIO",
        '"font_variant_numeric": "tabular-nums"',
        "aria-live",
        "role=\"status\"",
    ):
        assert fragmento in fuente, f"Falta {fragmento!r} en data_table_shell.py"


def test_reactivos_celda_nfpa_ausente_y_celdas_con_elipsis() -> None:
    fuente = PAGINA_REACTIVOS.read_text(encoding="utf-8")
    for fragmento in (
        '"NFPA 704 sin datos"',
        "nfpa_presente",
        '"—"',
        'nfpa_badge(',
        '"text_overflow": "ellipsis"',
        '"white_space": "nowrap"',
        '"overflow": "hidden"',
        "tabular-nums",
        "principal=True",
        "proporcion=",
        "ancho_minimo=",
        "title",
    ):
        assert fragmento in fuente, f"Falta {fragmento!r} en reactivos.py"
    assert 'ancho="1%"' not in fuente


def test_columnas_proporciones_y_anchos_minimos_por_vista() -> None:
    reactivos = PAGINA_REACTIVOS.read_text(encoding="utf-8")
    biblioteca = PAGINA_BIBLIOTECA.read_text(encoding="utf-8")
    tabla = ARCHIVO_TABLA.read_text(encoding="utf-8")
    for fragmento in (
        'proporcion="32%"',
        'proporcion="14%"',
        'proporcion="26%"',
        'proporcion="12%"',
        'ancho_minimo="10rem"',
        'ancho_minimo="6rem"',
        'ancho_minimo="6.5rem"',
        'ancho_minimo="11rem"',
    ):
        assert fragmento in reactivos, f"Falta {fragmento!r} en reactivos.py"
    assert reactivos.count("proporcion=") == 5
    assert 'ancho="1%"' not in reactivos

    for fragmento in (
        'proporcion="32%"',
        'proporcion="21%"',
        'proporcion="17%"',
        'proporcion="11%"',
        'proporcion="15%"',
        'ancho_minimo="8rem"',
        'ancho_minimo="10rem"',
    ):
        assert fragmento in biblioteca, f"Falta {fragmento!r} en biblioteca.py"
    assert biblioteca.count("proporcion=") == 5
    assert 'ancho="1%"' not in biblioteca

    for fragmento in (
        "proporcion: str | None = None",
        "ancho_minimo: str | None = None",
        "columna.proporcion",
        "columna.ancho_minimo",
        '"width": "4%"',
        '"min_width": "2.5rem"',
    ):
        assert fragmento in tabla, f"Falta {fragmento!r} en data_table_shell.py"


def test_biblioteca_columnas_principal_una_linea_y_chevron_en_tabla() -> None:
    fuente = PAGINA_BIBLIOTECA.read_text(encoding="utf-8")
    for fragmento in (
        "principal=True",
        "proporcion=",
        "ancho_minimo=",
        "data_table_shell(",
        "resumen=EstadoConsulta.resumen_biblioteca",
    ):
        assert fragmento in fuente, f"Falta {fragmento!r} en biblioteca.py"
    assert 'ancho="1%"' not in fuente
    tabla = ARCHIVO_TABLA.read_text(encoding="utf-8")
    assert "chevron-right" in tabla


def test_historial_sin_borde_de_acento_ausentes_y_campos_una_linea() -> None:
    fuente = (COMPONENTES / "historial.py").read_text(encoding="utf-8")
    for fragmento in (
        'AUSENTE = "—"',
        "from inventario_ibe.components.data_table_shell import",
        "COLUMNAS_HISTORIAL",
        'etiqueta="Fecha y hora"',
        'etiqueta="Responsable"',
        'etiqueta="Acción"',
        'etiqueta="Registro"',
        'etiqueta="Impacto"',
        'proporcion="16%"',
        'proporcion="26%"',
        'proporcion="30%"',
        'ancho_minimo="7rem"',
        "tabular=True",
        'clave_id="id"',
        "on_row_click=None",
        "render_celda=_render_celda_historial",
        "data_table_shell(",
        "etiqueta_tabla=etiqueta_lista",
        "resumen=resumen",
        '"white_space": "nowrap"',
        '"overflow": "hidden"',
        '"text_overflow": "ellipsis"',
        '"font_variant_numeric": "tabular-nums"',
        'custom_attrs={"title": texto}',
        "AUSENTE",
        "Anterior",
        "Siguiente",
    ):
        assert fragmento in fuente, f"Falta {fragmento!r} en historial.py"
    etiquetas = (
        'etiqueta="Fecha y hora"',
        'etiqueta="Responsable"',
        'etiqueta="Acción"',
        'etiqueta="Registro"',
        'etiqueta="Impacto"',
    )
    posiciones = [fuente.index(etiqueta) for etiqueta in etiquetas]
    assert posiciones == sorted(posiciones), "Columnas del historial fuera de orden"
    for prohibido in (
        "Sin dato",
        "border-left",
        "border_left",
        "Total de ",
        "historial-entrada",
        "rx.el.ol",
        "rx.el.li",
        "rx.el.dl",
        "rx.el.table",
        "pista_estatica",
    ):
        assert prohibido not in fuente, f"No debe quedar {prohibido!r} en historial.py"
    tabla = ARCHIVO_TABLA.read_text(encoding="utf-8")
    assert "Mostrando " in tabla
    assert "0 resultados" in tabla


def test_historial_estado_ausente_coherente_con_tablas() -> None:
    fuente = ARCHIVO_ESTADO.read_text(encoding="utf-8")
    bloque = fuente.split("def _texto_historial", 1)[1].split(
        "def _fila_historial_vista", 1
    )[0]
    assert "formato.AUSENTE" in bloque
    assert "formato.SIN_DATO" not in bloque
    pagina = (RAIZ / "inventario_ibe" / "paginas" / "historial.py").read_text(
        encoding="utf-8"
    )
    assert "resumen=EstadoConsulta.resumen_historial" in pagina


def test_kpi_superficie_tarjeta_icono_y_activa_sin_cambio_de_peso() -> None:
    fuente = (COMPONENTES / "kpi.py").read_text(encoding="utf-8")
    for fragmento in (
        "superficie_tarjeta",
        "def tarjeta_kpi(",
        "icono: str | None = None",
        "rx.icon(",
        "aria-hidden",
        '"font_variant_numeric": "tabular-nums"',
        '"font_weight": "var(--tema-peso-semi, 600)"',
        'var(--tema-texto-nivel-2, 20px)',
        "_TEMA_BORDE_FUERTE",
        "_TEMA_ACENTO_SUAVE",
        "border_left" not in fuente,
        "border-left" not in fuente,
    ):
        if isinstance(fragmento, bool):
            assert fragmento
            continue
        assert fragmento in fuente, f"Falta {fragmento!r} en kpi.py"
    assert '"font_weight": _elegir' not in fuente


def test_paginas_barras_de_acciones_primario_unico_e_iconos() -> None:
    for ruta in (PAGINA_REACTIVOS, PAGINA_BIBLIOTECA):
        fuente = ruta.read_text(encoding="utf-8")
        for fragmento in (
            "rx.icon(",
            "aria-hidden",
            '"plus"',
            '"upload"',
            '"download"',
            '"Nuevo"',
            '"Importar .xlsx"',
            '"Exportar .xlsx"',
        ):
            assert fragmento in fuente, f"Falta {fragmento!r} en {ruta.name}"
        assert "rx.el.button(" in fuente
        assert '"+ Nuevo"' not in fuente
    reactivos = PAGINA_REACTIVOS.read_text(encoding="utf-8")
    for icono in ('"flask-conical"', '"package"', '"snowflake"', '"table"'):
        assert icono in reactivos, f"Falta icono {icono} en reactivos.py"
    biblioteca = PAGINA_BIBLIOTECA.read_text(encoding="utf-8")
    assert '"book-open"' in biblioteca

    historial_pagina = (RAIZ / "inventario_ibe" / "paginas" / "historial.py").read_text(
        encoding="utf-8"
    )
    assert "rx.icon(" in historial_pagina
    assert '"download"' in historial_pagina
    assert "aria-hidden" in historial_pagina
    assert "Exportar .xlsx" in historial_pagina
    assert "+ Nuevo" not in historial_pagina


def test_botones_limpiar_y_reintentar_secundarios() -> None:
    filtros = (COMPONENTES / "filtros.py").read_text(encoding="utf-8")
    boton = filtros.split("def boton_limpiar_filtros(", 1)[1]
    assert "_TEMA_SUPERFICIE" in boton
    assert "_TEMA_BORDE_FUERTE" in boton
    assert "_TEMA_ACENTO" not in boton
    for ruta in (PAGINA_REACTIVOS, PAGINA_BIBLIOTECA):
        fuente = ruta.read_text(encoding="utf-8")
        error = fuente.split("def _estado_error(", 1)[1].split("def _kpi_", 1)[0]
        assert "_TEMA_SUPERFICIE" in error
        assert "_TEMA_BORDE_FUERTE" in error
        assert "_TEMA_ACENTO" not in error
    historial = (COMPONENTES / "historial.py").read_text(encoding="utf-8")
    reintentar = historial.split("Reintentar", 1)[1]
    assert "_VAR_SUPERFICIE" in reintentar
    assert "_VAR_BORDE_FUERTE" in reintentar
    assert "_VAR_ACENTO" not in reintentar


def test_selector_responsable_sin_estado_duplicado_y_agregar_apilado() -> None:
    fuente = (COMPONENTES / "perfil_responsable.py").read_text(encoding="utf-8")
    for fragmento in (
        "Nombre del responsable",
        "Agregar",
        "perfil-responsable-alta",
        "perfil-responsable-boton",
        "perfil-responsable-entrada",
        "perfil-responsable-opciones",
        "perfil-responsable-divisor",
        "aria-label",
        "rx.popover.root",
        "rx.popover.content",
        'side="top"',
        'align="start"',
    ):
        assert fragmento in fuente, f"Falta {fragmento!r} en perfil_responsable.py"
    for prohibido in (
        "selector-responsable-estado",
        "texto_estado",
        "TEXTO_SIN_SELECCION",
        "Sin responsable seleccionado",
        "selector_responsable",
    ):
        assert prohibido not in fuente, (
            f"No debe quedar {prohibido!r} en perfil_responsable.py"
        )
    # El alta es una fila compacta (campo flexible + botón secundario sin acento).
    alta = fuente.split("perfil-responsable-alta", 1)[1]
    assert '"flex_direction": "row"' in alta or "flex-direction: row" in alta
    boton = fuente.split("perfil-responsable-boton", 1)[1].split(
        "perfil-responsable-error", 1
    )[0]
    assert "_VAR_ACENTO" not in boton
    assert "_VAR_TEXTO_SOBRE_ACENTO" not in boton
    assert "background_color" in boton or "background-color" in boton


def test_grupo_interruptores_en_filtros_y_reactivos() -> None:
    filtros = (COMPONENTES / "filtros.py").read_text(encoding="utf-8")
    for fragmento in (
        "def grupo_interruptores(",
        "filtro-grupo-interruptores",
        "interruptor_riesgo_alto(",
        "interruptor_solo_stock_bajo(",
        'role="group"',
        "aria-label",
        "flex-wrap: wrap",
        "flex: 0 0 auto",
        "gap: var(--tema-espaciado-8, 8px)",
        "align-items: center",
        "justify-content: flex-start",
        "flex_direction\": \"row\"",
        '"gap": "var(--tema-espaciado-8, 8px)"',
        '"justify_content": "flex-start"',
        "min-width: 0",
        "@media (max-width: 768px)",
    ):
        assert fragmento in filtros, f"Falta {fragmento!r} en filtros.py"
    assert "flex: 1 1 10rem" not in filtros
    assert "flex-basis" not in filtros
    assert "var(--tema-" in filtros

    reactivos = PAGINA_REACTIVOS.read_text(encoding="utf-8")
    assert "grupo_interruptores" in reactivos
    assert "Solo stock bajo" in reactivos
    assert "Riesgo alto NFPA 704" in reactivos
    panel = reactivos.split("def _panel_filtros(", 1)[1].split(
        "def _abrir_ficha_reactivo", 1
    )[0]
    assert "selector_ubicacion" in panel
    assert "grupo_interruptores" in panel
    assert "interruptor_riesgo_alto(" not in panel
    assert "interruptor_solo_stock_bajo(" not in panel
    assert "flex-wrap" in filtros or "flex_wrap" in filtros


def test_esqueleto_patron_unico_tokenizado_y_anuncio_sr_only() -> None:
    assert ARCHIVO_ESQUELETO.is_file()
    fuente = ARCHIVO_ESQUELETO.read_text(encoding="utf-8")
    for fragmento in (
        "def esqueleto_inventario(",
        "def esqueleto_historial(",
        "var(--tema-",
        "superficie-alterna",
        "Cargando el inventario…",
        "Cargando el historial de cambios…",
        "aria-live",
        'role="status"',
        "sr-only",
        "min_height",
        "repeat(auto-fit, minmax(min(100%, 9rem), 1fr))",
        "rx.el",
        "def _tabla_historial_esqueleto(",
        "def _fila_historial_esqueleto(",
        '"minmax(0, 16fr) minmax(0, 16fr) minmax(0, 12fr) minmax(0, 26fr) minmax(0, 30fr)"',
    ):
        assert fragmento in fuente, f"Falta {fragmento!r} en esqueleto.py"
    assert '"16% 16% 12% 26% 30%"' not in fuente
    assert "esqueleto-entrada" not in fuente
    assert "def _entrada_esqueleto(" not in fuente
    tabla_historial = fuente.split("def _tabla_historial_esqueleto(", 1)[1].split(
        "\ndef esqueleto_historial(", 1
    )[0]
    assert tabla_historial.count("for _ in range(5)") >= 2
    assert "for _ in range(6)" in tabla_historial
    esqueleto_final = fuente.split("def esqueleto_historial(", 1)[1]
    assert "_tabla_historial_esqueleto()" in esqueleto_final
    assert "animation" not in fuente
    assert "gradient" not in fuente
    for modulo in _modulos_importados(ARCHIVO_ESQUELETO):
        assert not modulo.startswith("inventario_ibe"), (
            f"esqueleto.py debe estar aislado; importa {modulo}"
        )


def test_paginas_ocultan_contenido_real_durante_carga_con_esqueleto() -> None:
    reactivos = PAGINA_REACTIVOS.read_text(encoding="utf-8")
    biblioteca = PAGINA_BIBLIOTECA.read_text(encoding="utf-8")
    for fuente, bandera, esqueleto in (
        (reactivos, "reactivos_en_carga", "esqueleto_inventario"),
        (biblioteca, "biblioteca_en_carga", "esqueleto_inventario"),
    ):
        assert esqueleto in fuente
        assert f"EstadoConsulta.{bandera}" in fuente
        assert f"{esqueleto}()" in fuente
        assert "_estado_cargando" not in fuente
        assert "Cargando el inventario…" not in fuente
        # La fila KPI real queda dentro del contenido no cargando.
        contenido = fuente.split("def contenido(", 1)[1]
        pos_cond = contenido.index(f"EstadoConsulta.{bandera}")
        pos_kpi = contenido.index("_fila_kpis()")
        assert pos_kpi > pos_cond

    historial = (
        RAIZ / "inventario_ibe" / "paginas" / "historial.py"
    ).read_text(encoding="utf-8")
    assert "esqueleto_historial" in historial
    assert "esqueleto_historial()" in historial
    assert "EstadoConsulta.historial_cargado" in historial
    assert "EstadoConsulta.historial_error" in historial
    assert "rx.cond(" in historial
    assert "Cargando el historial" not in historial


def test_cada_vista_mantiene_un_unico_boton_primario() -> None:
    for ruta in (PAGINA_REACTIVOS, PAGINA_BIBLIOTECA):
        fuente = ruta.read_text(encoding="utf-8")
        barra = fuente.split("def _barra_acciones(", 1)[1].split("\ndef ", 1)[0]
        assert barra.count("primario=True") == 1, (
            f"{ruta.name} debe tener un único botón primario en la vista"
        )
        assert barra.count("_boton_accion(") == 3
    historial = (RAIZ / "inventario_ibe" / "paginas" / "historial.py").read_text(
        encoding="utf-8"
    )
    barra_historial = historial.split("def _barra_acciones(", 1)[1].split(
        "\ndef ", 1
    )[0]
    assert "primario=True" not in barra_historial
    assert "+ Nuevo" not in barra_historial
    assert '"Nuevo"' not in barra_historial


def test_importar_no_importa_logica_de_negocio_ni_bd() -> None:
    modulos = _modulos_importados(ARCHIVO_IMPORTAR)
    for prohibido in (
        "inventario_ibe.models",
        "inventario_ibe.consulta",
        "inventario_ibe.gestion",
        "inventario_ibe.db",
        "inventario_ibe.escritura",
        "inventario_ibe.tema",
    ):
        for modulo in modulos:
            assert modulo != prohibido and not modulo.startswith(f"{prohibido}."), (
                f"importar.py no debe importar {modulo}"
            )
    assert "inventario_ibe.estado" in modulos
