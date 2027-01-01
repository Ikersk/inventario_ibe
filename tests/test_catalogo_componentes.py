"""Pruebas de los componentes de catálogos y diálogos de gestión (spec 007, T6).

Comprueban textos en español, orden fijo de los catálogos, conteo de registros,
nombres accesibles únicos, ausencia de acción de borrado y la estructura de los
diálogos de renombrar catálogo, renombrar responsable y eliminar responsable sin
renderizar la aplicación.
"""

from __future__ import annotations

import inspect
import json
from pathlib import Path

from inventario_ibe.components import catalogo as modulo_catalogo
from inventario_ibe.components import dialogos_gestion as modulo_dialogos
from inventario_ibe.components.catalogo import (
    CLAVES_CATALOGOS,
    ETIQUETAS_CATALOGO,
    TEXTO_RENOMBRAR,
    TEXTO_REINTENTAR,
    etiqueta_renombrar_boton,
    nombre_catalogo,
    seccion_catalogos,
    texto_conteo_registros,
)
from inventario_ibe.components.dialogos_gestion import (
    dialogo_eliminar_responsable,
    dialogo_renombrar_catalogo,
    dialogo_renombrar_responsable,
    texto_registros_afectados,
)

RAIZ = Path(__file__).resolve().parents[1]
COMPONENTES = RAIZ / "inventario_ibe" / "components"
ARCHIVO_CATALOGO = COMPONENTES / "catalogo.py"
ARCHIVO_DIALOGOS = COMPONENTES / "dialogos_gestion.py"


def _fuente(ruta: Path) -> str:
    return ruta.read_text(encoding="utf-8")


def _nodos(renderizado: object):
    """Recorre el árbol renderizado de Reflex y devuelve cada nodo."""
    if isinstance(renderizado, dict):
        yield renderizado
        for hijo in renderizado.get("children") or []:
            yield from _nodos(hijo)
    elif isinstance(renderizado, list):
        for hijo in renderizado:
            yield from _nodos(hijo)


def _prop(nodo: dict, nombre: str) -> str | None:
    """Valor textual de una prop renderizada por Reflex (sin comillas)."""
    for prop in nodo.get("props", []) or []:
        if not isinstance(prop, str):
            continue
        for prefijo in (f"{nombre}:", f'"{nombre}":'):
            if prop.startswith(prefijo):
                return prop.split(":", 1)[1].strip().strip('"')
    return None


def _catalogos_de_prueba() -> list[dict]:
    """Los ocho catálogos en orden fijo; Zona con un valor y el resto vacíos."""
    return [
        {
            "clave": clave,
            "etiqueta": ETIQUETAS_CATALOGO[clave],
            "valores": (
                [{"clave": "nevera", "representativa": "Nevera", "total": 3}]
                if clave == "zona"
                else []
            ),
        }
        for clave in CLAVES_CATALOGOS
    ]


def test_claves_de_catalogo_en_orden_fijo_de_la_spec() -> None:
    assert CLAVES_CATALOGOS == (
        "zona",
        "ubicacion",
        "categoria_reactivo",
        "categoria_biblioteca",
        "recipiente",
        "nfpa_especifico",
        "unidad_cantidad",
        "unidad_concentracion",
    )
    assert tuple(ETIQUETAS_CATALOGO) == CLAVES_CATALOGOS


def test_nombres_de_catalogo_son_legibles_y_unicos_para_los_ocho() -> None:
    nombres = [
        nombre_catalogo({"clave": clave, "etiqueta": ETIQUETAS_CATALOGO[clave]})
        for clave in CLAVES_CATALOGOS
    ]
    assert len(set(nombres)) == 8
    assert nombres[0] == "Zona"
    assert nombres[2] == "Categoría de reactivos"
    assert nombres[3] == "Categoría de material bibliográfico"
    assert nombres[7] == "Unidad de concentración"
    # Clave desconocida: se conserva la etiqueta recibida.
    assert nombre_catalogo({"clave": "otra", "etiqueta": "Otra"}) == "Otra"
    # También acepta directamente la clave del catálogo.
    assert nombre_catalogo("zona") == "Zona"


def test_etiqueta_de_renombrar_nombra_valor_y_catalogo() -> None:
    assert etiqueta_renombrar_boton("nevera", "Zona") == "Renombrar nevera en Zona"
    assert (
        etiqueta_renombrar_boton("Ácidos", "Categoría de reactivos")
        == "Renombrar Ácidos en Categoría de reactivos"
    )
    etiquetas = {
        etiqueta_renombrar_boton(
            valor,
            nombre_catalogo({"clave": clave, "etiqueta": ETIQUETAS_CATALOGO[clave]}),
        )
        for clave in CLAVES_CATALOGOS
        for valor in ("Química", "Nevera")
    }
    assert len(etiquetas) == 16


def test_conteo_de_registros_con_singular_y_plural() -> None:
    assert texto_conteo_registros(0) == "0 registros"
    assert texto_conteo_registros(1) == "1 registro"
    assert texto_conteo_registros(2) == "2 registros"
    assert texto_conteo_registros(263) == "263 registros"
    # Valores no numéricos se muestran como cero sin lanzar error.
    assert texto_conteo_registros(None) == "0 registros"
    assert texto_conteo_registros("desconocido") == "0 registros"


def test_registros_afectados_con_singular_y_plural() -> None:
    assert texto_registros_afectados(0) == "0 registros afectados"
    assert texto_registros_afectados(1) == "1 registro afectado"
    assert texto_registros_afectados(12) == "12 registros afectados"


def test_seccion_catalogos_expone_props_aisladas() -> None:
    parametros = inspect.signature(seccion_catalogos).parameters
    assert {"catalogos", "cargado", "error", "on_reintentar", "on_renombrar"} <= set(
        parametros
    )
    for nombre in ("cargado", "error", "on_reintentar", "on_renombrar"):
        assert parametros[nombre].kind is inspect.Parameter.KEYWORD_ONLY


def test_textos_de_catalogo_en_espanol_y_reintentar() -> None:
    assert TEXTO_RENOMBRAR == "Renombrar"
    assert TEXTO_REINTENTAR == "Reintentar"
    assert modulo_catalogo.MENSAJE_VACIO_CATALOGO == "Sin valores presentes."
    assert (
        modulo_catalogo.MENSAJE_ERROR_CATALOGOS
        == "No se pudieron cargar los catálogos. Inténtalo de nuevo."
    )


def test_catalogo_no_ofrece_accion_de_eliminar_valores() -> None:
    fuente = _fuente(ARCHIVO_CATALOGO).lower()
    assert "elimin" not in fuente
    assert "on_eliminar" not in fuente


def test_seccion_catalogos_muestra_conteo_vacio_error_y_reintentar() -> None:
    fuente = _fuente(ARCHIVO_CATALOGO)
    for fragmento in (
        "def seccion_catalogos(",
        "rx.foreach(catalogos",
        "rx.tabs.root(",
        "rx.tabs.list(",
        "rx.tabs.trigger(",
        "rx.tabs.content(",
        'default_value="zona"',
        "esqueleto_catalogos()",
        "texto_conteo_registros(",
        "MENSAJE_VACIO_CATALOGO",
        "MENSAJE_ERROR_CATALOGOS",
        "role=\"alert\"",
        "TEXTO_REINTENTAR",
        "on_click=on_reintentar",
        "on_reintentar is not None",
        "aria-label",
    ):
        assert fragmento in fuente, f"Falta {fragmento!r} en catalogo.py"
    assert fuente.count("def _elegir(") == 1
    assert "cargado" in fuente
    assert "error" in fuente
    # La rejilla de paneles simultáneos queda sustituida por pestañas.
    assert "catalogo-rejilla" not in fuente
    assert "repeat(auto-fit, minmax(min(100%, 20rem), 1fr))" not in fuente
    assert "force_mount" not in fuente


def test_seccion_catalogos_pestanas_accesibles_y_responsive() -> None:
    fuente = _fuente(ARCHIVO_CATALOGO)
    for fragmento in (
        'class_name="catalogo-pestanas"',
        'class_name="catalogo-pestana"',
        'class_name="catalogo-panel"',
        '"flex_wrap": "wrap"',
        ".catalogo-pestana:focus-visible",
        '[data-state="active"]',
        "var(--tema-anillo-foco, #1D4E89)",
        "var(--tema-acento-fuerte, #1C4A82)",
        "html.dark",
        "var(--tema-superficie-hover, #334155)",
        "@media (max-width: 768px)",
        "var(--tema-altura-control-movil, 44px)",
        "outline-offset: 2px",
        "box-sizing: border-box",
    ):
        assert fragmento in fuente, f"Falta {fragmento!r} en catalogo.py"


def test_seccion_catalogos_renombrar_con_aria_label_unico() -> None:
    fuente = _fuente(ARCHIVO_CATALOGO)
    for fragmento in (
        "TEXTO_RENOMBRAR",
        "etiqueta_renombrar_boton(",
        "on_renombrar(catalogo[\"clave\"], valor[\"representativa\"])",
        "custom_attrs={\"aria-label\":",
        "type=\"button\"",
        "class_name=\"catalogo-boton-renombrar\"",
    ):
        assert fragmento in fuente, f"Falta {fragmento!r} en catalogo.py"


def test_seccion_catalogos_fila_compacta_horizontal_con_renombrar_discreto() -> None:
    fuente = _fuente(ARCHIVO_CATALOGO)
    fila = fuente.split("def _fila_valor(", 1)[1].split("\ndef ", 1)[0]
    for fragmento in (
        '"flex_wrap": "nowrap"',
        '"justify_content": "space-between"',
        'valor["representativa"]',
        "texto_conteo_registros(valor[\"total\"])",
        "_boton_renombrar(catalogo, valor, on_renombrar)",
        '"flex": "1 1 0"',
        "overflow_wrap",
    ):
        assert fragmento in fila, f"Falta {fragmento!r} en _fila_valor"
    boton = fuente.split("def _boton_renombrar(", 1)[1].split("\ndef ", 1)[0]
    for fragmento in (
        "TEXTO_RENOMBRAR",
        'class_name="catalogo-boton-renombrar"',
        "etiqueta_renombrar_boton(",
        '"flex": "0 0 auto"',
        "min_width",
    ):
        assert fragmento in boton, f"Falta {fragmento!r} en _boton_renombrar"


def test_dialogos_de_gestion_exponen_props_esperadas() -> None:
    renombrar_catalogo = inspect.signature(dialogo_renombrar_catalogo).parameters
    assert {
        "abierto",
        "etiqueta_catalogo",
        "valor_actual",
        "valor_nuevo",
        "total",
        "on_cambiar_valor",
        "on_confirmar",
        "on_cancelar",
        "error",
    } <= set(renombrar_catalogo)

    renombrar_responsable = inspect.signature(dialogo_renombrar_responsable).parameters
    assert {
        "abierto",
        "nombre_actual",
        "nombre_nuevo",
        "on_cambiar_nombre",
        "on_guardar",
        "on_cancelar",
        "error",
    } <= set(renombrar_responsable)

    eliminar_responsable = inspect.signature(dialogo_eliminar_responsable).parameters
    assert {
        "abierto",
        "mensaje",
        "on_confirmar",
        "on_cancelar",
        "error",
    } <= set(eliminar_responsable)


def test_textos_de_dialogos_de_gestion_en_espanol() -> None:
    assert modulo_dialogos.TITULO_RENOMBRAR_CATALOGO == "Renombrar valor de catálogo"
    assert modulo_dialogos.ETIQUETA_CATALOGO == "Catálogo"
    assert modulo_dialogos.ETIQUETA_VALOR_ACTUAL == "Valor actual"
    assert modulo_dialogos.ETIQUETA_VALOR_NUEVO == "Valor nuevo"
    assert modulo_dialogos.ETIQUETA_REGISTROS_AFECTADOS == "Registros afectados"
    assert modulo_dialogos.TEXTO_RENOMBRAR == "Renombrar"
    assert modulo_dialogos.TEXTO_CANCELAR == "Cancelar"
    assert modulo_dialogos.TITULO_RENOMBRAR_RESPONSABLE == "Renombrar responsable"
    assert modulo_dialogos.ETIQUETA_NOMBRE_ACTUAL == "Nombre actual"
    assert modulo_dialogos.ETIQUETA_NOMBRE_NUEVO == "Nombre nuevo"
    assert modulo_dialogos.TEXTO_GUARDAR == "Guardar"
    assert modulo_dialogos.TITULO_ELIMINAR_RESPONSABLE == "Eliminar responsable"
    assert modulo_dialogos.TEXTO_ELIMINAR == "Eliminar"


def test_dialogo_renombrar_catalogo_muestra_catalogo_valor_conteo_y_campo() -> None:
    fuente = _fuente(ARCHIVO_DIALOGOS)
    bloque = fuente.split("def dialogo_renombrar_catalogo(", 1)[1].split(
        "\ndef dialogo_renombrar_responsable(", 1
    )[0]
    for fragmento in (
        "dialogo_confirmacion(",
        "abierto=abierto",
        "etiqueta_catalogo",
        "valor_actual",
        "valor_nuevo",
        "TITULO_RENOMBRAR_CATALOGO",
        "ETIQUETA_CATALOGO",
        "ETIQUETA_VALOR_ACTUAL",
        "ETIQUETA_VALOR_NUEVO",
        "ETIQUETA_REGISTROS_AFECTADOS",
        "texto_registros_afectados(total)",
        "_campo_texto(",
        "valor=valor_nuevo",
        "on_cambiar=on_cambiar_valor",
        "contenido=",
        "error=error",
        "on_confirmar=on_confirmar",
        "on_cancelar=on_cancelar",
        "TEXTO_RENOMBRAR",
        "TEXTO_CANCELAR",
    ):
        assert fragmento in bloque, f"Falta {fragmento!r} en dialogo_renombrar_catalogo"


def test_dialogo_renombrar_responsable_precarga_nombre_y_guardar() -> None:
    fuente = _fuente(ARCHIVO_DIALOGOS)
    bloque = fuente.split("def dialogo_renombrar_responsable(", 1)[1].split(
        "\ndef dialogo_eliminar_responsable(", 1
    )[0]
    for fragmento in (
        "dialogo_confirmacion(",
        "abierto=abierto",
        "nombre_actual",
        "nombre_nuevo",
        "TITULO_RENOMBRAR_RESPONSABLE",
        "ETIQUETA_NOMBRE_ACTUAL",
        "ETIQUETA_NOMBRE_NUEVO",
        "_campo_texto(",
        "valor=nombre_nuevo",
        "on_cambiar=on_cambiar_nombre",
        "contenido=",
        "error=error",
        "on_confirmar=on_guardar",
        "on_cancelar=on_cancelar",
        "TEXTO_GUARDAR",
        "TEXTO_CANCELAR",
    ):
        assert fragmento in bloque, f"Falta {fragmento!r} en dialogo_renombrar_responsable"


def test_dialogo_eliminar_responsable_muestra_aviso_y_confirmacion() -> None:
    fuente = _fuente(ARCHIVO_DIALOGOS)
    bloque = fuente.split("def dialogo_eliminar_responsable(", 1)[1]
    for fragmento in (
        "dialogo_confirmacion(",
        "abierto=abierto",
        "mensaje",
        "TITULO_ELIMINAR_RESPONSABLE",
        "error=error",
        "on_confirmar=on_confirmar",
        "on_cancelar=on_cancelar",
        "TEXTO_ELIMINAR",
        "TEXTO_CANCELAR",
    ):
        assert fragmento in bloque, f"Falta {fragmento!r} en dialogo_eliminar_responsable"


def test_dialogos_de_gestion_no_anidan_modal_propio() -> None:
    fuente = _fuente(ARCHIVO_DIALOGOS)
    assert fuente.count("dialogo_confirmacion(") == 4
    assert "rx.alert_dialog.root" not in fuente
    assert "rx.dialog.root" not in fuente
    assert fuente.count("error=error") >= 3
    assert "aria-label" in fuente
    assert "@media (max-width: 768px)" in fuente
    assert "var(--tema-altura-control-movil, 44px)" in fuente
    assert "def _campo_texto(" in fuente
    assert "rx.input(" in fuente
    assert "value=valor" in fuente
    assert "on_change=on_cambiar" in fuente


def test_seccion_catalogos_pestanas_ocho_en_orden_fijo_y_solo_panel_activo() -> None:
    """T12/RF-2: ocho pestañas en orden fijo, «Zona» activa y solo el panel activo visible."""
    componente = seccion_catalogos(
        _catalogos_de_prueba(),
        cargado=True,
        error=None,
        on_reintentar=None,
        on_renombrar=None,
    )
    renderizado = componente.render()
    nodos = list(_nodos(renderizado))

    raices = [n for n in nodos if n.get("name") == "RadixThemesTabs.Root"]
    assert len(raices) == 1
    assert _prop(raices[0], "defaultValue") == "zona"

    triggers = [n for n in nodos if n.get("name") == "RadixThemesTabs.Trigger"]
    contenidos = [n for n in nodos if n.get("name") == "RadixThemesTabs.Content"]
    assert [_prop(n, "value") for n in triggers] == list(CLAVES_CATALOGOS)
    assert [_prop(n, "value") for n in contenidos] == list(CLAVES_CATALOGOS)
    assert [
        json.loads(n["children"][0]["contents"]) for n in triggers
    ] == [ETIQUETAS_CATALOGO[clave] for clave in CLAVES_CATALOGOS]
    assert all(_prop(n, "className") == "catalogo-pestana" for n in triggers)

    # Radix solo monta el panel activo: ningún contenido fuerza el montaje de los
    # inactivos y todos los paneles quedan dentro de un Tabs.Content.
    for contenido in contenidos:
        assert not any(
            isinstance(prop, str) and prop.startswith("forceMount")
            for prop in contenido.get("props", []) or []
        )
    paneles = [n for n in nodos if _prop(n, "className") == "catalogo-panel"]
    assert len(paneles) == 8
    assert all(n.get("name") == "RadixThemesTabs.Content" for n in paneles)
    assert "catalogo-rejilla" not in str(renderizado)


def test_seccion_catalogos_renderiza_valor_vacio_y_sin_eliminar() -> None:
    """Integración T12: valores, conteo, vacío y «Renombrar» sin borrar."""
    componente = seccion_catalogos(
        _catalogos_de_prueba(),
        cargado=True,
        error=None,
        on_reintentar=None,
        on_renombrar=None,
    )
    texto = str(componente.render())
    assert "Nevera" in texto
    assert "3 registros" in texto
    assert "Sin valores presentes." in texto
    assert texto.count("Renombrar Nevera en Zona") == 1
    assert "Eliminar" not in texto

    # Catálogo activo sin valores: muestra su estado vacío y ninguna acción «Renombrar».
    vacio = seccion_catalogos(
        [{"clave": "zona", "etiqueta": "Zona", "valores": []}],
        cargado=True,
        error=None,
        on_reintentar=None,
        on_renombrar=None,
    )
    texto_vacio = str(vacio.render())
    assert "Sin valores presentes." in texto_vacio
    assert "Renombrar" not in texto_vacio


def test_navegacion_de_secciones_comparte_estilo_activo_con_catalogos() -> None:
    """T12/RF-1: «Catálogos» usa la misma clase y estado activo que las demás secciones."""
    from inventario_ibe.components.layout import navegacion_secciones

    botones = navegacion_secciones(
        "catalogos",
        493,
        79,
        lambda seccion: None,
        conteo_historial=0,
    )
    assert len(botones) == 4
    renders = [boton.render() for boton in botones]
    assert all(_prop(r, "className") == "layout-boton-seccion" for r in renders)
    css = [prop for r in renders for prop in r.get("props", []) if prop.startswith("css:")]
    assert len(css) == 4
    assert len(set(css)) == 1, "Las cuatro secciones deben compartir el mismo estilo base"
    assert "borderColor" not in css[0]
    assert "backgroundColor" not in css[0]
    assert '["color"]' not in css[0]
    # «Catálogos» conserva su estado activo accesible y no muestra contador.
    for render in renders:
        assert any(
            '"aria-current":' in prop for prop in render.get("props", [])
        )
    render_catalogo = botones[3].render()
    textos_catalogo = [
        json.loads(nodo["contents"])
        for nodo in _nodos(render_catalogo)
        if isinstance(nodo.get("contents"), str)
    ]
    assert textos_catalogo == ["Catálogos"]
    catalogo_render = str(render_catalogo)
    assert "493" not in catalogo_render
    assert "79" not in catalogo_render


def test_pestanas_usan_estado_local_y_conservan_pestana_por_defecto() -> None:
    """T12/RF-2: pestaña local del componente (sin `estado.py`), «Zona» por defecto."""
    fuente = _fuente(ARCHIVO_CATALOGO)
    bloque = fuente.split("def _pestanas_catalogos(", 1)[1].split("\ndef ", 1)[0]
    assert bloque.count('default_value="zona"') == 2
    assert "on_value_change" not in bloque
    assert "value=EstadoConsulta" not in bloque
    assert '"value":' not in bloque
    for prohibido in ("inventario_ibe.estado", "EstadoConsulta"):
        assert prohibido not in fuente


def test_pestana_activa_no_se_controla_ni_se_remonta_al_actualizar_catalogos() -> None:
    """RF-2/E-CAT-17: pestañas no controladas y sin `key` que reinicien la pestaña activa."""
    def _catalogos(ubicacion: str) -> list[dict]:
        return [
            {
                "clave": clave,
                "etiqueta": ETIQUETAS_CATALOGO[clave],
                "valores": (
                    [{"clave": "ub", "representativa": ubicacion, "total": 2}]
                    if clave == "ubicacion"
                    else (
                        [{"clave": "nevera", "representativa": "Nevera", "total": 3}]
                        if clave == "zona"
                        else []
                    )
                ),
            }
            for clave in CLAVES_CATALOGOS
        ]

    renders: list[tuple[list[str], str | None]] = []
    for ubicacion in ("Botella, tramo 4, izquierda", "Botella E17"):
        componente = seccion_catalogos(
            _catalogos(ubicacion),
            cargado=True,
            error=None,
            on_reintentar=None,
            on_renombrar=None,
        )
        nodos = list(_nodos(componente.render()))
        raices = [n for n in nodos if n.get("name") == "RadixThemesTabs.Root"]
        assert len(raices) == 1
        raiz = raices[0]
        props = [p for p in raiz.get("props", []) or [] if isinstance(p, str)]
        # Pestaña no controlada: solo `defaultValue`; ni `value`, ni `onValueChange`,
        # ni `key` que fuerce el remontaje al cambiar los datos de catálogos.
        assert _prop(raiz, "defaultValue") == "zona"
        assert not any(p.startswith("value:") for p in props)
        assert not any("onValueChange" in p for p in props)
        assert not any(p.startswith("key:") for p in props)
        renders.append((props, _prop(raiz, "className")))
    assert renders[0] == renders[1]

    fuente_pagina = _fuente(RAIZ / "inventario_ibe" / "paginas" / "catalogos.py")
    assert "key=" not in fuente_pagina
    assert "key=" not in _fuente(ARCHIVO_CATALOGO)


def test_pagina_catalogos_integra_seccion_esqueleto_y_handlers() -> None:
    """Integración T8: la página monta la sección y el esqueleto con los handlers del estado."""
    ruta = RAIZ / "inventario_ibe" / "paginas" / "catalogos.py"
    assert ruta.is_file(), "Falta inventario_ibe/paginas/catalogos.py"
    fuente = _fuente(ruta)
    for fragmento in (
        "seccion_catalogos(",
        "esqueleto_catalogos()",
        "EstadoConsulta.catalogos_vista",
        "EstadoConsulta.catalogos_cargado",
        "EstadoConsulta.catalogos_error",
        "EstadoConsulta.reintentar_catalogos",
        "EstadoConsulta.abrir_renombrado_catalogo",
        'titulo_seccion("Catálogos")',
    ):
        assert fragmento in fuente, f"Falta {fragmento!r} en paginas/catalogos.py"

    from inventario_ibe.paginas import catalogos as pagina_catalogos

    componente = pagina_catalogos.contenido()
    assert componente is not None
    texto = str(componente.render())
    # Se construye la sección con pestañas, esqueleto, error con «Reintentar» y acciones.
    assert "esqueleto-catalogos" in texto
    assert "catalogo-seccion" in texto
    assert "catalogo-pestanas" in texto
    assert "catalogo-pestana" in texto
    assert "RadixThemesTabs.Root" in texto
    assert "Cargando los cat" in texto
    assert "Reintentar" in texto
    assert "Renombrar" in texto
    assert "Eliminar" not in texto
