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
ARCHIVO_FILTROS = COMPONENTES / "filtros.py"
ARCHIVO_LAYOUT = COMPONENTES / "layout.py"
ARCHIVO_DESCUENTO = COMPONENTES / "descuento.py"
ARCHIVO_TABLA = COMPONENTES / "data_table_shell.py"
ARCHIVO_ESQUELETO = COMPONENTES / "esqueleto.py"
ARCHIVO_CATALOGO = COMPONENTES / "catalogo.py"
ARCHIVO_DIALOGOS_GESTION = COMPONENTES / "dialogos_gestion.py"
ARCHIVO_ESTADO = RAIZ / "inventario_ibe" / "estado.py"
PAGINA_REACTIVOS = RAIZ / "inventario_ibe" / "paginas" / "reactivos.py"
PAGINA_BIBLIOTECA = RAIZ / "inventario_ibe" / "paginas" / "biblioteca.py"
PAGINA_CATALOGOS = RAIZ / "inventario_ibe" / "paginas" / "catalogos.py"
PAGINA_HISTORIAL = RAIZ / "inventario_ibe" / "paginas" / "historial.py"
PAGINA_CONSULTA = RAIZ / "inventario_ibe" / "paginas" / "consulta.py"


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


def _funcion(ruta: Path, nombre: str) -> ast.FunctionDef:
    arbol = ast.parse(ruta.read_text(encoding="utf-8"), filename=str(ruta))
    return next(
        nodo
        for nodo in arbol.body
        if isinstance(nodo, ast.FunctionDef) and nodo.name == nombre
    )


def _segmento_funcion(ruta: Path, nombre: str) -> str:
    fuente = ruta.read_text(encoding="utf-8")
    funcion = _funcion(ruta, nombre)
    lineas = fuente.splitlines()
    return "\n".join(lineas[funcion.lineno - 1 : funcion.end_lineno])


def _es_subscript_kpi(nodo: ast.AST, clave: str) -> bool:
    return (
        isinstance(nodo, ast.Subscript)
        and isinstance(nodo.value, ast.Name)
        and nodo.value.id == "kpi"
        and isinstance(nodo.slice, ast.Constant)
        and nodo.slice.value == clave
    )


def _icono_de_tarjeta(nodo: ast.AST) -> str | None:
    """Icono de una llamada `_tarjeta(...)`; `None` si la tarjeta no lleva."""
    assert isinstance(nodo, ast.Call), ast.dump(nodo)
    assert isinstance(nodo.func, ast.Name) and nodo.func.id == "_tarjeta"
    assert len(nodo.args) == 1
    argumento = nodo.args[0]
    assert isinstance(argumento, ast.Constant)
    assert argumento.value is None or isinstance(argumento.value, str)
    return argumento.value


def _ramas_condicionales(nodo: ast.AST) -> tuple[
    list[tuple[ast.AST, str | None]], str | None
]:
    """Recorre una cadena de `rx.cond` y devuelve ([(condición, icono)], defecto)."""
    ramas: list[tuple[ast.AST, str | None]] = []
    actual = nodo
    while (
        isinstance(actual, ast.Call)
        and isinstance(actual.func, ast.Attribute)
        and isinstance(actual.func.value, ast.Name)
        and actual.func.value.id == "rx"
        and actual.func.attr == "cond"
    ):
        assert len(actual.args) == 3
        ramas.append((actual.args[0], _icono_de_tarjeta(actual.args[1])))
        actual = actual.args[2]
    return ramas, _icono_de_tarjeta(actual)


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


def test_tarjeta_kpi_agrega_aria_label_solo_si_se_le_pasa() -> None:
    """T4/RF-4: `etiqueta_accesible` opcional añade `aria-label` condicional."""
    ruta = COMPONENTES / "kpi.py"
    fuente = ruta.read_text(encoding="utf-8")
    funcion = _funcion(ruta, "tarjeta_kpi")
    argumentos = {
        arg.arg: default
        for arg, default in zip(funcion.args.kwonlyargs, funcion.args.kw_defaults)
    }
    assert "etiqueta_accesible" in argumentos
    assert isinstance(argumentos["etiqueta_accesible"], ast.Constant)
    assert argumentos["etiqueta_accesible"].value is None
    assert funcion.args.kwonlyargs[-1].arg == "etiqueta_accesible"

    segmento = _segmento_funcion(ruta, "tarjeta_kpi")
    for fragmento in (
        "if etiqueta_accesible is not None:",
        'atributos["aria-label"] = etiqueta_accesible',
        '"aria-pressed"',
        "custom_attrs=atributos",
    ):
        assert fragmento in segmento, f"Falta {fragmento!r} en tarjeta_kpi"
    # El `aria-label` no se fija de forma incondicional en `custom_attrs`.
    assert segmento.count('"aria-label"') == 1

    modulos = _modulos_importados(ruta)
    assert "inventario_ibe.tema" not in modulos
    assert "inventario_ibe.estado" not in modulos
    assert "var(--tema-" in fuente


def test_kpi_reactivo_icono_y_nombre_accesible_por_es_total() -> None:
    """T4/RF-1, RF-2, RF-4: icono y etiqueta por `es_total`, no por texto."""
    fuente = PAGINA_REACTIVOS.read_text(encoding="utf-8")
    assert "Total de reactivos" not in fuente
    funcion = _funcion(PAGINA_REACTIVOS, "_kpi_reactivo")
    retorno = next(n for n in ast.walk(funcion) if isinstance(n, ast.Return))
    ramas, defecto = _ramas_condicionales(retorno.value)
    assert [_es_subscript_kpi(cond, "es_total") for cond, _ in ramas] == [
        True,
        False,
        False,
        False,
    ]
    assert [icono for _, icono in ramas] == [
        "flask-conical",
        "package",
        "snowflake",
        "table",
    ]
    # Una zona real no canónica (incluida una llamada «Total») no lleva icono.
    assert defecto is None

    segmento = _segmento_funcion(PAGINA_REACTIVOS, "_kpi_reactivo")
    for fragmento in (
        'kpi["etiqueta"]',
        'kpi["conteo"]',
        'kpi["activa"]',
        'kpi["zona"]',
        'kpi["es_total"]',
        'etiqueta_accesible=kpi["etiqueta_accesible"]',
        '"Estantes"',
        '"Nevera"',
        '"Mesón 3 central"',
    ):
        assert fragmento in segmento, f"Falta {fragmento!r} en _kpi_reactivo"
    assert '"Total"' not in segmento
    assert 'kpi["etiqueta"] ==' not in segmento
    assert 'kpi["etiqueta"] !=' not in segmento
    assert '== kpi["etiqueta"]' not in segmento


def test_kpi_biblioteca_icono_y_nombre_accesible_por_es_total() -> None:
    """T4/RF-1, RF-2, RF-4: Biblioteca sin comparar el literal derogado."""
    fuente = PAGINA_BIBLIOTECA.read_text(encoding="utf-8")
    assert "Total de Biblioteca" not in fuente
    funcion = _funcion(PAGINA_BIBLIOTECA, "_kpi_biblioteca")
    retorno = next(n for n in ast.walk(funcion) if isinstance(n, ast.Return))
    ramas, defecto = _ramas_condicionales(retorno.value)
    assert len(ramas) == 1
    assert _es_subscript_kpi(ramas[0][0], "es_total")
    assert ramas[0][1] == "book-open"
    # Una categoría real (incluida una llamada «Total») no lleva icono.
    assert defecto is None

    segmento = _segmento_funcion(PAGINA_BIBLIOTECA, "_kpi_biblioteca")
    for fragmento in (
        'kpi["etiqueta"]',
        'kpi["conteo"]',
        'kpi["activa"]',
        'kpi["categoria"]',
        'kpi["es_total"]',
        'etiqueta_accesible=kpi["etiqueta_accesible"]',
    ):
        assert fragmento in segmento, f"Falta {fragmento!r} en _kpi_biblioteca"
    assert '"Total"' not in segmento
    assert 'kpi["etiqueta"] ==' not in segmento
    assert 'kpi["etiqueta"] !=' not in segmento
    assert '== kpi["etiqueta"]' not in segmento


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
    # El alta se apila en columna (campo a ancho completo + botón secundario debajo).
    alta = fuente.split("perfil-responsable-alta", 1)[1]
    assert '"flex_direction": "column"' in alta or "flex-direction: column" in alta
    assert '"align_items": "stretch"' in alta or "align-items: stretch" in alta
    assert '"flex_direction": "row"' not in alta
    assert "flex-direction: row" not in alta
    boton = fuente.split("perfil-responsable-boton", 1)[1].split(
        "perfil-responsable-error", 1
    )[0]
    assert "_VAR_ACENTO" not in boton
    assert "_VAR_TEXTO_SOBRE_ACENTO" not in boton
    assert "background_color" in boton or "background-color" in boton
    # Popover con ancho mínimo de 260 px y fila de acciones compactas en una línea.
    assert "min-width: min(260px, calc(100vw - 1.5rem)) !important;" in fuente
    assert "width: min(20rem, calc(100vw - 1.5rem)) !important;" in fuente
    assert "flex-wrap: nowrap;" in fuente
    assert '"pencil"' in fuente
    assert '"trash"' in fuente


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


def test_dialogo_confirmacion_contenido_opcional_entre_descripcion_y_error() -> None:
    fuente = ARCHIVO_DIALOGO.read_text(encoding="utf-8")
    assert "contenido: Any = None" in fuente
    assert "contenido_visible = rx.fragment() if contenido is None else contenido" in fuente
    contenido = fuente.split("rx.alert_dialog.content(", 1)[1]
    pos_descripcion = contenido.index("rx.alert_dialog.description(")
    pos_contenido = contenido.index("contenido_visible")
    pos_error = contenido.index("error_visible")
    assert pos_descripcion < pos_contenido < pos_error
    assert "var(--tema-altura-control-movil, 44px)" in fuente
    assert "@media (max-width: 768px)" in fuente


def test_dialogos_de_responsable_devuelven_foco_al_chip_si_origen_desaparece() -> None:
    """RF-28/RF-30/RNF-4: si el botón del popover se desmonta, el foco cae al chip."""
    base = ARCHIVO_DIALOGO.read_text(encoding="utf-8")
    assert 'foco_respaldo: str = ""' in base
    assert "def _js_devolver_foco(" in base
    assert "_js_devolver_foco(foco_respaldo)" in base
    assert "document.activeElement" in base
    assert "el !== document.body" in base
    assert "document.contains(el)" in base
    assert "document.querySelectorAll(respaldo)" in base
    assert "getBoundingClientRect().width > 0" in base
    assert "nodo.focus()" in base
    assert "if (!respaldo) { return; }" in base

    gestion = ARCHIVO_DIALOGOS_GESTION.read_text(encoding="utf-8")
    assert "SELECTOR_FOCO_CHIP_RESPONSABLE" in gestion
    assert "#responsable-sidebar-chip" in gestion
    assert "#responsable-drawer-chip" in gestion
    renombrar = gestion.split("def dialogo_renombrar_responsable(", 1)[1].split(
        "\ndef ", 1
    )[0]
    eliminar = gestion.split("def dialogo_eliminar_responsable(", 1)[1].split(
        "\ndef ", 1
    )[0]
    for bloque in (renombrar, eliminar):
        assert "foco_respaldo=SELECTOR_FOCO_CHIP_RESPONSABLE" in bloque
    # El diálogo de limpieza del historial devuelve el foco al título de la sección.
    limpiar_historial = gestion.split("def dialogo_limpiar_historial(", 1)[1]
    assert "foco_respaldo=FOCO_RESPALDO_HISTORIAL" in limpiar_historial
    assert 'FOCO_RESPALDO_HISTORIAL = "#historial-titulo"' in gestion
    # Los tres diálogos con respaldo lo declaran explícitamente.
    assert gestion.count("foco_respaldo=") == 3


def test_dialogos_de_gestion_sobre_base_con_foco_y_movil() -> None:
    fuente = ARCHIVO_DIALOGOS_GESTION.read_text(encoding="utf-8")
    for fragmento in (
        "from inventario_ibe.components.dialogo_confirmacion import dialogo_confirmacion",
        "dialogo_confirmacion(",
        "abierto=abierto",
        "on_cancelar=on_cancelar",
        "on_confirmar=",
        "error=error",
        "contenido=",
        "rx.input(",
        "aria-label",
        "var(--tema-anillo-foco, #1D4E89)",
        "var(--tema-altura-control-escritorio, 36px)",
        "var(--tema-altura-control-movil, 44px)",
        "@media (max-width: 768px)",
        "focus-visible",
    ):
        assert fragmento in fuente, f"Falta {fragmento!r} en dialogos_gestion.py"
    assert "rx.dialog.root" not in fuente
    assert "rx.alert_dialog.root" not in fuente
    for modulo in _modulos_importados(ARCHIVO_DIALOGOS_GESTION):
        if modulo.startswith("inventario_ibe"):
            assert modulo == "inventario_ibe.components.dialogo_confirmacion", (
                "dialogos_gestion.py solo puede usar dialogo_confirmacion como "
                f"componente del proyecto; importa {modulo}"
            )


def test_esqueleto_catalogos_coherente_y_sin_salto() -> None:
    """T12/RF-5: el esqueleto reproduce la barra de pestañas y las filas compactas."""
    fuente = ARCHIVO_ESQUELETO.read_text(encoding="utf-8")
    for fragmento in (
        "def esqueleto_catalogos(",
        "Cargando los catálogos…",
        "TEXTO_CARGANDO_CATALOGOS",
        "for _ in range(8)",
        "esqueleto-catalogo-pestanas",
        "esqueleto-catalogo-pestana",
        "esqueleto-catalogo-panel",
        "esqueleto-catalogo-fila",
        "flex_wrap",
        "aria-live",
        'role="status"',
        "sr-only",
        "var(--tema-",
        "@media (max-width: 768px)",
        "min_height",
    ):
        assert fragmento in fuente, f"Falta {fragmento!r} en esqueleto.py"
    assert "animation" not in fuente
    assert "gradient" not in fuente
    # La rejilla de ocho paneles simultáneos queda sustituida por pestañas.
    assert "repeat(auto-fit, minmax(min(100%, 20rem), 1fr))" not in fuente
    assert "esqueleto-catalogos-rejilla" not in fuente
    # Barras de pestaña y panel con las mismas dimensiones y envoltura que la
    # vista real (sin salto medible en escritorio ni en móvil).
    bloque_pestanas = fuente.split("def _pestanas_catalogo_esqueleto(", 1)[1].split(
        "\ndef ", 1
    )[0]
    assert 'alto="2.5rem"' in bloque_pestanas
    for ancho in ("4.75rem", "6.75rem", "11.875rem", "16.75rem", "6.95rem", "9.95rem", "10.6rem", "12.95rem"):
        assert f'"{ancho}"' in fuente
    panel_esqueleto = fuente.split("def _panel_catalogo_esqueleto(", 1)[1].split(
        "\ndef esqueleto_catalogos(", 1
    )[0]
    assert "esqueleto-catalogo-titulo" in panel_esqueleto
    assert '"padding_bottom": "var(--tema-espaciado-8, 8px)"' in panel_esqueleto
    assert '"border_bottom"' in panel_esqueleto
    assert '"min_height"' not in panel_esqueleto

    catalogo = ARCHIVO_CATALOGO.read_text(encoding="utf-8")
    for fragmento in (
        "esqueleto_catalogos()",
        "rx.tabs.root(",
        "rx.tabs.list(",
        "rx.tabs.trigger(",
        "rx.tabs.content(",
        "catalogo-pestana",
        "catalogo-pestanas",
        "catalogo-panel",
    ):
        assert fragmento in catalogo, f"Falta {fragmento!r} en catalogo.py"
    assert "repeat(auto-fit, minmax(min(100%, 20rem), 1fr))" not in catalogo
    # Misma caja, relleno y radios en el panel real y el esqueleto (sin salto).
    for comun in (
        "var(--tema-espaciado-12, 12px)",
        "var(--tema-espaciado-8, 8px)",
        "var(--tema-radio-control, 6px)",
        "var(--tema-superficie,",
        "var(--tema-borde,",
        "flex_wrap",
    ):
        assert comun in fuente and comun in catalogo, (
            f"El esqueleto y la vista real deben compartir {comun!r}"
        )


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


def test_boton_limpiar_filtros_con_habilitado_y_etiqueta_accesible() -> None:
    """T7/RF-26: el botón admite habilitado nativo y nombre accesible único."""
    fuente = ARCHIVO_FILTROS.read_text(encoding="utf-8")
    arbol = ast.parse(fuente)
    funcion = next(
        nodo
        for nodo in arbol.body
        if isinstance(nodo, ast.FunctionDef) and nodo.name == "boton_limpiar_filtros"
    )
    argumentos = {arg.arg: arg for arg in funcion.args.kwonlyargs}
    assert {"etiqueta", "habilitado", "etiqueta_accesible"} <= set(argumentos)
    valores = {
        arg.arg: default
        for arg, default in zip(funcion.args.kwonlyargs, funcion.args.kw_defaults)
    }
    assert isinstance(valores["habilitado"], ast.Constant)
    assert valores["habilitado"].value is True
    assert isinstance(valores["etiqueta_accesible"], ast.Constant)
    assert valores["etiqueta_accesible"].value is None
    bloque = fuente.split("def boton_limpiar_filtros(", 1)[1]
    for fragmento in (
        'etiqueta: str = "Limpiar filtros"',
        "habilitado",
        "etiqueta_accesible",
        "disabled",
        "aria-label",
        "var(--tema-altura-control-escritorio, 36px)",
    ):
        assert fragmento in bloque, f"Falta {fragmento!r} en boton_limpiar_filtros"
    assert "var(--tema-" in fuente
    assert ".filtro-boton:disabled" in fuente
    assert "cursor: not-allowed" in fuente
    # Llamadas heredadas sin opciones siguen siendo válidas: ambos son opcionales.
    assert funcion.args.kwonlyargs[-1].arg == "etiqueta_accesible"
    assert all(
        default is not None
        for default in funcion.args.kw_defaults[:2]
    )


def test_layout_nav_incluye_catalogos_sin_contador() -> None:
    """T7/T12/RF-1: «Catálogos» en la navegación, sin contador y con estado activo homogéneo."""
    fuente = ARCHIVO_LAYOUT.read_text(encoding="utf-8")
    assert "from inventario_ibe.consulta.filtros import SECCION_CATALOGOS" in fuente
    bloque = fuente.split("def navegacion_secciones(", 1)[1].split("\ndef ", 1)[0]
    assert '"Catálogos"' in bloque
    assert bloque.count("_boton_seccion(") == 4
    assert "SECCION_CATALOGOS" in bloque
    assert "mostrar_conteo=False" in bloque
    boton = fuente.split("def _boton_seccion(", 1)[1].split("\ndef ", 1)[0]
    assert "mostrar_conteo" in boton
    assert "if mostrar_conteo:" in boton
    assert 'class_name="layout-boton-seccion"' in boton
    assert '"aria-current": rx.cond(activa, "page", "false")' in boton
    # El estado activo vive en una regla CSS compartida por las cuatro secciones,
    # no en estilos condicionales por botón que puedan divergir.
    assert '"border_color": rx.cond(activa' not in boton
    assert '"background_color": rx.cond(activa' not in boton
    assert '"color": rx.cond(activa' not in boton
    assert '.layout-boton-seccion[aria-current="page"] {' in fuente
    assert 'html.dark .layout-boton-seccion[aria-current="page"] {' in fuente
    for variable in (
        "var(--tema-acento, #1D4E89)",
        "var(--tema-acento-suave, #DDE4ED)",
        "var(--tema-acento-fuerte, #1C4A82)",
        "var(--tema-superficie-hover, #E2E8F0)",
        "var(--tema-texto-principal, #0F172A)",
        "var(--tema-anillo-foco, #1D4E89)",
    ):
        assert variable in fuente, f"Falta {variable!r} en layout.py"
    sidebar = fuente.split("def barra_lateral(", 1)[1].split("\ndef ", 1)[0]
    drawer = fuente.split("def drawer_movil(", 1)[1].split("\ndef ", 1)[0]
    assert "navegacion_secciones(" in sidebar
    assert "navegacion_secciones(" in drawer


def test_sidebar_estado_activo_compartido_en_claro_y_oscuro_sin_reglas_de_seccion() -> None:
    """T12/RF-1/RNF-4: una sola regla activa para las cuatro secciones en ambos modos."""
    fuente = ARCHIVO_LAYOUT.read_text(encoding="utf-8")
    bloque = fuente.split(".layout-boton-seccion {", 1)[1].split(
        ".layout-boton-menu", 1
    )[0]
    assert bloque.count('[aria-current="page"]') == 2
    assert '.layout-boton-seccion[aria-current="page"] {' in bloque
    assert 'html.dark .layout-boton-seccion[aria-current="page"] {' in bloque
    assert "Catálogos" not in bloque
    assert "layout-boton-seccion-" not in bloque
    claro = bloque.split('.layout-boton-seccion[aria-current="page"] {', 1)[1].split(
        "\n}}", 1
    )[0]
    oscuro = bloque.split(
        'html.dark .layout-boton-seccion[aria-current="page"] {', 1
    )[1].split("\n}}", 1)[0]
    for propiedad in ("border-color", "background-color", "color"):
        assert propiedad in claro and propiedad in oscuro
    for variable in ("_TEMA_ACENTO", "_TEMA_ACENTO_SUAVE", "_TEMA_ACENTO_FUERTE"):
        assert variable in claro
    for variable in ("_TEMA_ACENTO", "_TEMA_SUPERFICIE_HOVER", "_TEMA_TEXTO_PRINCIPAL"):
        assert variable in oscuro


def _estilo_titulo_aplicacion(
    funcion: str, llamada: str
) -> tuple[ast.Call, dict[str, str]]:
    """Localiza la llamada que pinta `branding.TITULO_APLICACION` y su `style`."""
    fuente = ARCHIVO_LAYOUT.read_text(encoding="utf-8")
    arbol = ast.parse(fuente)
    for nodo in arbol.body:
        if not (isinstance(nodo, ast.FunctionDef) and nodo.name == funcion):
            continue
        for sub in ast.walk(nodo):
            if not isinstance(sub, ast.Call):
                continue
            partes: list[str] = []
            actual: ast.AST = sub.func
            while isinstance(actual, ast.Attribute):
                partes.insert(0, actual.attr)
                actual = actual.value
            if isinstance(actual, ast.Name):
                partes.insert(0, actual.id)
            if ".".join(partes) != llamada or not sub.args:
                continue
            primer_argumento = sub.args[0]
            if not (
                isinstance(primer_argumento, ast.Attribute)
                and primer_argumento.attr == "TITULO_APLICACION"
            ):
                continue
            estilo_nodo = next(
                (kw.value for kw in sub.keywords if kw.arg == "style"), None
            )
            assert isinstance(estilo_nodo, ast.Dict), (
                f"{funcion}: {llamada} debe declarar el estilo como diccionario literal"
            )
            estilo: dict[str, str] = {}
            for clave, valor in zip(estilo_nodo.keys, estilo_nodo.values):
                if not (
                    isinstance(clave, ast.Constant) and isinstance(clave.value, str)
                ):
                    continue
                if isinstance(valor, ast.Constant) and isinstance(valor.value, str):
                    estilo[clave.value] = valor.value
                elif isinstance(valor, ast.Name):
                    estilo[clave.value] = valor.id
            return sub, estilo
    raise AssertionError(
        f"No se encontró {llamada} con branding.TITULO_APLICACION en {funcion}"
    )


def test_titulo_aplicacion_con_tratamiento_de_titulo_principal_en_sidebar_y_drawer() -> None:
    """T5/RF-5, RF-6, RF-7: título en una pieza con nivel 1 en barra lateral y drawer."""
    fuente = ARCHIVO_LAYOUT.read_text(encoding="utf-8")
    esperado = {
        "font_size": "var(--tema-texto-nivel-1, 22px)",
        "font_weight": "var(--tema-peso-semi, 600)",
        "letter_spacing": "-0.02em",
        "line_height": "1.2",
        "color": "_TEMA_TEXTO_PRINCIPAL",
    }
    for funcion, llamada in (
        ("barra_lateral", "rx.el.p"),
        ("drawer_movil", "rx.drawer.title"),
    ):
        llamada_nodo, estilo = _estilo_titulo_aplicacion(funcion, llamada)
        assert len(llamada_nodo.args) == 1, (
            f"{funcion}/{llamada}: el título debe mostrarse en una sola pieza"
        )
        for propiedad, valor in esperado.items():
            assert estilo.get(propiedad) == valor, (
                f"{funcion}/{llamada}: {propiedad} debe ser {valor!r}, "
                f"no {estilo.get(propiedad)!r}"
            )
        assert estilo.get("min_width") == "0"
        assert estilo.get("overflow_wrap") == "anywhere"
        for propiedad_preservada in ("margin", "padding"):
            assert propiedad_preservada in estilo, (
                f"{funcion}/{llamada}: se pierde {propiedad_preservada!r}"
            )
        # El tratamiento de título principal no añade colores ni tokens nuevos.
        assert "acento" not in estilo["color"] and "fondo" not in estilo["color"]
    # El título sigue siendo el texto de marca y no se añade a la barra superior móvil.
    assert "branding.TITULO_APLICACION" in fuente
    assert "TITULO_APLICACION" not in fuente.split(
        "def barra_superior_movil(", 1
    )[1].split("\ndef ", 1)[0]
    assert fuente.count("TITULO_APLICACION") == 2
    # La barra lateral mantiene su ancho y el resto de la estructura intacta.
    assert 'ANCHO_SIDEBAR = "15rem"' in fuente
    assert '"width": ANCHO_SIDEBAR' in fuente
    sidebar = fuente.split("def barra_lateral(", 1)[1].split("\ndef ", 1)[0]
    drawer = fuente.split("def drawer_movil(", 1)[1].split("\ndef ", 1)[0]
    for bloque in (sidebar, drawer):
        assert "_contenedor_logos(" in bloque
        assert "navegacion_secciones(" in bloque
        assert "SUBTITULO_INSTITUCIONAL" in bloque
        assert "perfil_responsable(" in bloque
        assert "boton_tema(" in bloque
    assert "rx.drawer.title(" in drawer
    assert "rx.drawer.description(" in drawer


def test_titulo_seccion_acepta_id_elemento_sin_cambiar_su_llamada_por_defecto() -> None:
    """T5/RF-15: `titulo_seccion` admite `id_elemento` opcional para el foco."""
    import inspect

    from inventario_ibe.components.layout import titulo_seccion

    parametros = inspect.signature(titulo_seccion).parameters
    assert list(parametros) == ["texto", "id_elemento"]
    assert parametros["id_elemento"].kind is inspect.Parameter.KEYWORD_ONLY
    assert parametros["id_elemento"].default is None

    sin_id = titulo_seccion("Historial de Cambios").render()
    assert sin_id.get("name") == '"h1"'
    props_sin_id = [str(prop) for prop in sin_id.get("props", []) or []]
    assert not any(
        prop.startswith(("id:", '"id"')) for prop in props_sin_id
    ), f"Sin id_elemento no debe aparecer id: {props_sin_id}"

    con_id = titulo_seccion(
        "Historial de Cambios", id_elemento="historial-titulo"
    ).render()
    assert con_id.get("name") == '"h1"'
    props_con_id = [str(prop) for prop in con_id.get("props", []) or []]
    assert any(
        "historial-titulo" in prop and "id" in prop for prop in props_con_id
    ), f"Falta el id del título: {props_con_id}"
    assert any(
        "tabindex" in prop.lower() and "-1" in prop for prop in props_con_id
    ), f"El título con id debe poder recibir foco (RF-15): {props_con_id}"


def test_layout_propaga_callbacks_de_responsable_en_ambas_instancias() -> None:
    """T7/RF-27: los callbacks de renombrar/eliminar llegan al popover en sidebar y drawer."""
    fuente = ARCHIVO_LAYOUT.read_text(encoding="utf-8")
    sidebar = fuente.split("def barra_lateral(", 1)[1].split("\ndef ", 1)[0]
    drawer = fuente.split("def drawer_movil(", 1)[1].split("\ndef ", 1)[0]
    for bloque in (sidebar, drawer):
        assert "on_renombrar_responsable" in bloque
        assert "on_eliminar_responsable" in bloque
        assert "on_renombrar=on_renombrar_responsable" in bloque
        assert "on_eliminar=on_eliminar_responsable" in bloque
        assert "_abierto_para_instancia(" in bloque
    estructura = fuente.split("def estructura_consulta(", 1)[1]
    assert "on_renombrar_responsable=on_renombrar_responsable" in estructura
    assert "on_eliminar_responsable=on_eliminar_responsable" in estructura


def test_formulario_unidades_son_extensibles_con_sin_unidad() -> None:
    """T7/RF-20: unidad y unidad de concentración son desplegables extensibles."""
    fuente = ARCHIVO_FORMULARIO.read_text(encoding="utf-8")
    assert "UNIDADES_CANTIDAD" not in fuente
    assert "UNIDADES_CONCENTRACION" not in fuente
    bloque = fuente.split("def _campos_reactivo(", 1)[1].split("\ndef ", 1)[0]
    compacto = "".join(bloque.split())
    assert '_campo_extensible("unidad"' in compacto
    assert '_campo_extensible("concentracion_unidad"' in compacto
    assert "EstadoConsulta.catalogo_unidades_cantidad" in bloque
    assert "EstadoConsulta.catalogo_unidades_concentracion" in bloque
    assert bloque.count('placeholder="Sin unidad"') == 2
    assert '_select_fijo("unidad"' not in compacto
    assert '_select_fijo("concentracion_unidad"' not in compacto
    assert 'id_prefijo="formulario-unidad"' in compacto
    assert 'id_prefijo="formulario-concentracion-unidad"' in compacto
    assert "+ Agregar nuevo…" in fuente


def test_paginas_barra_filtros_con_limpiar_habilitado_y_nombres_accesibles_unicos() -> None:
    """T8/RF-26: «Limpiar filtros» en la barra (solo con filtro activo) y estado vacío con nombres propios."""
    casos = (
        (PAGINA_REACTIVOS, "Reactivos", "hay_filtros_reactivos", "limpiar_filtros_reactivos"),
        (PAGINA_BIBLIOTECA, "Biblioteca", "hay_filtros_biblioteca", "limpiar_filtros_biblioteca"),
    )
    for ruta, nombre, bandera, handler in casos:
        fuente = ruta.read_text(encoding="utf-8")
        panel = fuente.split("def _panel_filtros(", 1)[1].split("\ndef ", 1)[0]
        assert "boton_limpiar_filtros(" in panel, f"Falta el botón en la barra de {ruta.name}"
        assert panel.count("boton_limpiar_filtros(") == 1
        assert f"EstadoConsulta.{handler}" in panel
        assert f"habilitado=EstadoConsulta.{bandera}" in panel
        assert f'etiqueta_accesible="Limpiar filtros de {nombre}"' in panel
        # La acción de la barra solo se muestra con filtros activos y no reserva línea ni espacio.
        assert "rx.cond(" in panel, (
            f"La barra de {ruta.name} debe condicionar «Limpiar filtros» a filtros activos"
        )
        assert panel.index("rx.cond(") < panel.index("boton_limpiar_filtros(")
        bloque_cond = panel.split("rx.cond(", 1)[1]
        assert bloque_cond.lstrip().startswith(f"EstadoConsulta.{bandera},"), (
            f"El cond de la barra de {ruta.name} debe evaluar {bandera}"
        )
        assert "rx.fragment()" in bloque_cond, (
            f"Sin filtros activos la barra de {ruta.name} no debe renderizar nada"
        )
        assert bloque_cond.index("boton_limpiar_filtros(") < bloque_cond.index(
            "rx.fragment()"
        )

        tabla = fuente.split("def _tabla_", 1)[1].split("\ndef ", 1)[0]
        assert "accion_vacio=rx.cond(" in tabla, (
            f"El estado vacío de {ruta.name} debe condicionarse a los filtros activos"
        )
        assert f"EstadoConsulta.{bandera}" in tabla
        assert f"EstadoConsulta.{handler}" in tabla
        assert (
            f'etiqueta_accesible="Limpiar filtros del estado vacío de {nombre}"'
            in tabla
        ), f"Falta el nombre accesible propio del estado vacío en {ruta.name}"
        assert "rx.fragment()" in tabla
        # Los dos nombres accesibles no se repiten entre sí ni con el texto visible.
        etiqueta_barra = f"Limpiar filtros de {nombre}"
        etiqueta_vacio = f"Limpiar filtros del estado vacío de {nombre}"
        assert etiqueta_barra != etiqueta_vacio
        assert etiqueta_barra != "Limpiar filtros"
        assert etiqueta_vacio != "Limpiar filtros"

    # El estado vacío ya no usa la llamada sin nombre accesible propio.
    for ruta in (PAGINA_REACTIVOS, PAGINA_BIBLIOTECA):
        fuente = ruta.read_text(encoding="utf-8")
        assert "accion_vacio=boton_limpiar_filtros(" not in fuente


def test_pagina_catalogos_monta_seccion_con_estados_y_handlers() -> None:
    """T8/RF-1, RF-5, RF-7: página «Catálogos» con título, carga, error y montaje del componente."""
    assert PAGINA_CATALOGOS.is_file(), "Falta inventario_ibe/paginas/catalogos.py"
    fuente = PAGINA_CATALOGOS.read_text(encoding="utf-8")
    for fragmento in (
        "from inventario_ibe.components.catalogo import seccion_catalogos",
        "from inventario_ibe.components.esqueleto import esqueleto_catalogos",
        "from inventario_ibe.components.layout import titulo_seccion",
        'titulo_seccion("Catálogos")',
        "esqueleto_catalogos()",
        "seccion_catalogos(",
        "EstadoConsulta.catalogos_vista",
        "EstadoConsulta.catalogos_cargado",
        "EstadoConsulta.catalogos_error",
        "EstadoConsulta.reintentar_catalogos",
        "EstadoConsulta.abrir_renombrado_catalogo",
        "def contenido(",
    ):
        assert fragmento in fuente, f"Falta {fragmento!r} en paginas/catalogos.py"


def test_consulta_integra_catalogos_y_dialogos_de_gestion_en_raiz() -> None:
    """T8/RF-1, RF-8, RF-27, RF-28, RF-30: rama de sección, diálogos y props de layout."""
    fuente = PAGINA_CONSULTA.read_text(encoding="utf-8")
    for fragmento in (
        "from inventario_ibe.components.dialogos_gestion import",
        "from inventario_ibe.paginas.catalogos import contenido as contenido_catalogos",
        "SECCION_CATALOGOS",
        "contenido_catalogos()",
        "contenido_reactivos()",
        "contenido_biblioteca()",
        "contenido_historial()",
        "dialogo_renombrar_catalogo(",
        "EstadoConsulta.renombrado_catalogo_abierto",
        "EstadoConsulta.renombrado_catalogo_etiqueta",
        "EstadoConsulta.renombrado_catalogo_valor_actual",
        "EstadoConsulta.renombrado_catalogo_valor_nuevo",
        "EstadoConsulta.renombrado_catalogo_total",
        "EstadoConsulta.cambiar_valor_nuevo_catalogo",
        "EstadoConsulta.confirmar_renombrado_catalogo",
        "EstadoConsulta.cancelar_renombrado_catalogo",
        "EstadoConsulta.renombrado_catalogo_error",
        "dialogo_renombrar_responsable(",
        "EstadoConsulta.responsable_renombrar_abierto",
        "EstadoConsulta.responsable_a_renombrar",
        "EstadoConsulta.responsable_nombre_nuevo",
        "EstadoConsulta.cambiar_nombre_nuevo_responsable",
        "EstadoConsulta.confirmar_renombrar_responsable",
        "EstadoConsulta.cancelar_renombrar_responsable",
        "EstadoConsulta.responsable_renombrar_error",
        "dialogo_eliminar_responsable(",
        "EstadoConsulta.responsable_eliminar_abierto",
        "EstadoConsulta.responsable_eliminar_mensaje",
        "EstadoConsulta.confirmar_eliminar_responsable",
        "EstadoConsulta.cancelar_eliminar_responsable",
        "EstadoConsulta.responsable_eliminar_error",
        "on_renombrar_responsable=EstadoConsulta.abrir_renombrar_responsable",
        "on_eliminar_responsable=EstadoConsulta.abrir_eliminar_responsable",
    ):
        assert fragmento in fuente, f"Falta {fragmento!r} en paginas/consulta.py"

    # Los tres diálogos de gestión se montan en la raíz, junto a los existentes.
    cuerpo_consulta = fuente.split("def consulta(", 1)[1]
    posicion_retorno = cuerpo_consulta.index("return estructura_consulta(")
    raiz = cuerpo_consulta[:posicion_retorno]
    for dialogo in (
        "dialogo_confirmacion(",
        "importar()",
        "dialogo_renombrar_catalogo(",
        "dialogo_renombrar_responsable(",
        "dialogo_eliminar_responsable(",
    ):
        assert dialogo in raiz, f"{dialogo} debe montarse en la raíz de consulta()"
    assert cuerpo_consulta.index("contenido_catalogos()") < posicion_retorno


def test_paginas_y_consulta_se_construyen_sin_errores() -> None:
    """T8: las páginas y la consulta se importan y construyen sin errores en Reflex."""
    from inventario_ibe.paginas import (
        biblioteca as pagina_biblioteca,
        catalogos as pagina_catalogos,
        consulta as pagina_consulta,
        historial as pagina_historial,
        reactivos as pagina_reactivos,
    )

    for modulo in (
        pagina_catalogos,
        pagina_reactivos,
        pagina_biblioteca,
        pagina_historial,
    ):
        componente = modulo.contenido()
        assert componente is not None
    assert pagina_consulta.consulta() is not None


def test_pagina_historial_boton_limpiar_estado_anuncio_y_titulo_con_id() -> None:
    """T7/RF-8, RF-9, RF-14, RF-15, RNF-3, RNF-4: barra, estado y título con id."""
    fuente = PAGINA_HISTORIAL.read_text(encoding="utf-8")

    barra = fuente.split("def _barra_acciones(", 1)[1].split("\ndef ", 1)[0]
    for fragmento in (
        "Exportar .xlsx",
        '"download"',
        '"trash-2"',
        '"Limpiar historial"',
        "Limpiar historial de cambios",
        "boton-limpiar-historial",
        "on_click=EstadoConsulta.abrir_limpieza_historial",
        "disabled=~EstadoConsulta.puede_limpiar_historial",
        "class_name=\"filtro-boton\"",
    ):
        assert fragmento in barra, f"Falta {fragmento!r} en _barra_acciones"
    # El botón nuevo es secundario (sin acento ni tratamiento primario).
    assert "_TEMA_SUPERFICIE" in barra
    assert "_TEMA_BORDE_FUERTE" in barra
    assert "_TEMA_ACENTO" not in barra
    assert "primario=True" not in barra
    # No hay otros controles de modificación en la barra del historial.
    assert "+ Nuevo" not in barra
    assert '"Nuevo"' not in barra
    assert "Editar" not in barra
    assert "Eliminar" not in barra
    # El icono trash-2 es decorativo y va oculto a lectores de pantalla.
    tras_icono = barra.split('"trash-2"', 1)[1]
    antes_texto = tras_icono.split('"Limpiar historial"', 1)[0]
    assert 'custom_attrs={"aria-hidden": "true"}' in antes_texto

    vista = fuente.split("def _vista_historial(", 1)[1].split("\ndef ", 1)[0]
    assert 'titulo_seccion("Historial de Cambios", id_elemento="historial-titulo")' in vista
    for fragmento in (
        "EstadoConsulta.historial_anuncio",
        'EstadoConsulta.historial_anuncio != ""',
        'role="status"',
        'aria-live',
        '"polite"',
        "rx.cond(",
        "rx.fragment()",
    ):
        assert fragmento in vista, f"Falta {fragmento!r} en _vista_historial"
    # La región de estado queda fuera de la tabla y antes de ella.
    assert vista.index("EstadoConsulta.historial_anuncio") < vista.index("historial(")

    # El esqueleto de carga vigente no cambia y no muestra el botón real.
    contenido = fuente.split("def contenido(", 1)[1]
    assert "esqueleto_historial()" in contenido
    assert "_vista_historial()" in contenido
    assert "boton-limpiar-historial" not in contenido


def test_dialogo_limpiar_historial_textos_accesibles_y_foco() -> None:
    """T7/RF-10, RF-11, RNF-4, RNF-5: diálogo de limpieza sobre la base común."""
    import inspect

    from inventario_ibe.components import dialogos_gestion as modulo_dialogos

    parametros = inspect.signature(modulo_dialogos.dialogo_limpiar_historial).parameters
    assert list(parametros) == [
        "abierto",
        "mensaje",
        "aviso",
        "on_confirmar",
        "on_cancelar",
        "error",
    ]
    assert parametros["error"].kind is inspect.Parameter.KEYWORD_ONLY
    assert parametros["error"].default is None

    assert modulo_dialogos.TITULO_LIMPIAR_HISTORIAL == (
        "Limpiar el historial de cambios"
    )
    assert modulo_dialogos.TEXTO_LIMPIAR_HISTORIAL == "Limpiar historial"
    assert modulo_dialogos.ETIQUETA_CONFIRMAR_LIMPIEZA == (
        "Limpiar historial (confirmar)"
    )
    assert modulo_dialogos.ETIQUETA_CANCELAR_LIMPIEZA == (
        "Cancelar limpieza del historial"
    )
    assert modulo_dialogos.FOCO_RESPALDO_HISTORIAL == "#historial-titulo"
    # Los nombres accesibles son distintos del texto visible y entre sí.
    assert (
        modulo_dialogos.ETIQUETA_CONFIRMAR_LIMPIEZA
        != modulo_dialogos.TEXTO_LIMPIAR_HISTORIAL
    )
    assert (
        modulo_dialogos.ETIQUETA_CANCELAR_LIMPIEZA
        != modulo_dialogos.TEXTO_CANCELAR
    )

    fuente = ARCHIVO_DIALOGOS_GESTION.read_text(encoding="utf-8")
    bloque = fuente.split("def dialogo_limpiar_historial(", 1)[1]
    for fragmento in (
        "dialogo_confirmacion(",
        "abierto=abierto",
        "mensaje=mensaje",
        "aviso",
        "on_confirmar=on_confirmar",
        "on_cancelar=on_cancelar",
        "error=error",
        "contenido=contenido",
        "TITULO_LIMPIAR_HISTORIAL",
        "TEXTO_LIMPIAR_HISTORIAL",
        "ETIQUETA_CONFIRMAR_LIMPIEZA",
        "ETIQUETA_CANCELAR_LIMPIEZA",
        "foco_respaldo=FOCO_RESPALDO_HISTORIAL",
        'role="alert"',
    ):
        assert fragmento in bloque, f"Falta {fragmento!r} en dialogo_limpiar_historial"
    for fragmento in (
        "irreversible",
        "no se podrán recuperar",
        "El inventario de reactivos y materiales bibliográficos no se modifica.",
        "entrada nueva",
        "responsable",
        "número de entradas eliminadas",
    ):
        assert fragmento in fuente, f"Falta {fragmento!r} en dialogos_gestion.py"
    # La advertencia de irreversibilidad aparece una sola vez en el diálogo.
    assert bloque.count("_advertencia(TEXTO_IRREVERSIBLE_LIMPIEZA)") == 1
    assert fuente.count("TEXTO_IRREVERSIBLE_LIMPIEZA") == 2
    assert "mensaje=mensaje" in bloque
    # No anida otro modal ni abre el popover de responsable.
    assert "rx.alert_dialog.root" not in fuente
    assert "rx.dialog.root" not in fuente
    assert "popover" not in bloque.lower()


def test_consulta_monta_dialogo_limpiar_historial_ligado_al_estado() -> None:
    """T7/RF-10, RF-11, RF-16, RF-17: diálogo montado en la raíz de consulta."""
    fuente = PAGINA_CONSULTA.read_text(encoding="utf-8")
    cabecera = fuente.split("def consulta(", 1)[0]
    assert "dialogo_limpiar_historial" in cabecera
    cuerpo = fuente.split("def consulta(", 1)[1]
    raiz = cuerpo[: cuerpo.index("return estructura_consulta(")]
    assert "dialogo_limpiar_historial(" in raiz
    llamada = raiz.split("dialogo_limpiar_historial(", 1)[1]
    for fragmento in (
        "EstadoConsulta.limpieza_historial_abierta",
        "EstadoConsulta.limpieza_historial_mensaje",
        "EstadoConsulta.aviso_responsable_modal",
        "EstadoConsulta.confirmar_limpieza_historial",
        "EstadoConsulta.cancelar_limpieza_historial",
        "error=EstadoConsulta.limpieza_historial_error",
    ):
        assert fragmento in llamada, f"Falta {fragmento!r} en el diálogo de limpieza"
    posiciones = [
        llamada.index("EstadoConsulta.limpieza_historial_abierta"),
        llamada.index("EstadoConsulta.limpieza_historial_mensaje"),
        llamada.index("EstadoConsulta.aviso_responsable_modal"),
        llamada.index("EstadoConsulta.confirmar_limpieza_historial"),
        llamada.index("EstadoConsulta.cancelar_limpieza_historial"),
        llamada.index("error=EstadoConsulta.limpieza_historial_error"),
    ]
    assert posiciones == sorted(posiciones)


def test_historial_y_esqueleto_conservan_su_contrato_publico() -> None:
    """T7: los componentes de tabla y esqueleto no ganan controles de limpieza."""
    fuente_historial = (COMPONENTES / "historial.py").read_text(encoding="utf-8")
    for prohibido in ("Limpiar historial", "trash-2", "boton-limpiar-historial"):
        assert prohibido not in fuente_historial
    funcion_historial = _funcion(COMPONENTES / "historial.py", "historial")
    argumentos = {
        arg.arg
        for arg in (
            list(funcion_historial.args.posonlyargs)
            + list(funcion_historial.args.args)
            + list(funcion_historial.args.kwonlyargs)
        )
    }
    assert {
        "filas",
        "cargado",
        "error",
        "pagina",
        "total_paginas",
        "resumen",
        "hay_anterior",
        "hay_siguiente",
        "on_anterior",
        "on_siguiente",
        "on_reintentar",
    } <= argumentos

    fuente_esqueleto = ARCHIVO_ESQUELETO.read_text(encoding="utf-8")
    for prohibido in ("Limpiar historial", "trash-2", "boton-limpiar-historial"):
        assert prohibido not in fuente_esqueleto
    for nombre in ("esqueleto_inventario", "esqueleto_historial", "esqueleto_catalogos"):
        funcion = _funcion(ARCHIVO_ESQUELETO, nombre)
        assert not funcion.args.args
        assert not funcion.args.kwonlyargs

    # La página sigue pasando al componente de tabla su contrato vigente.
    fuente_pagina = PAGINA_HISTORIAL.read_text(encoding="utf-8")
    llamada = fuente_pagina.split("        historial(\n", 1)[1].split("        ),", 1)[0]
    for fragmento in (
        "EstadoConsulta.historial_filas_vista",
        "on_anterior=EstadoConsulta.h_anterior",
        "on_siguiente=EstadoConsulta.h_siguiente",
        "on_reintentar=EstadoConsulta.reintentar_historial",
    ):
        assert fragmento in llamada, f"Falta {fragmento!r} en la llamada a historial()"
