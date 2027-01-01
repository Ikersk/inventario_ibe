"""Matriz verificable de trazabilidad de la Spec 002 (RF-1…RF-48, RNF-1…RNF-10).

Prueba estática: lee la spec, los archivos de test y la evidencia de Chrome
DevTools sin importar `reflex` ni código de la aplicación.
"""

from __future__ import annotations

import ast
import re
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
DIR_TESTS = Path(__file__).resolve().parent
SPEC = RAIZ / "specs" / "002-consulta-y-filtros" / "spec.md"
EVIDENCIAS = (
    RAIZ / "specs" / "002-consulta-y-filtros" / "validacion-chrome-devtools.md"
)

RF_ESPERADOS = {f"RF-{numero}" for numero in range(1, 49)}
RNF_ESPERADOS = {f"RNF-{numero}" for numero in range(1, 11)}
REQUISITOS_ESPERADOS = RF_ESPERADOS | RNF_ESPERADOS


def _p(archivo: str, *funciones: str) -> tuple[tuple[str, str], ...]:
    return tuple((archivo, funcion) for funcion in funciones)


# Cada requisito referencia pruebas pytest existentes y/o claves E-UI-* que
# deben existir como sección en validacion-chrome-devtools.md.
MATRIZ: dict[str, dict[str, tuple[object, ...]]] = {
    "RF-1": {
        "pruebas": _p(
            "test_branding.py",
            "test_rutas_de_los_logos_por_defecto",
            "test_textos_institucionales_en_espanol",
        ),
        "evidencias": ("E-UI-01", "E-UI-06"),
    },
    "RF-2": {
        "pruebas": _p(
            "test_branding.py",
            "test_rutas_de_los_logos_por_defecto",
            "test_textos_institucionales_en_espanol",
        )
        + _p(
            "test_componentes_aislamiento.py",
            "test_marca_consume_branding_sin_rutas_duplicadas",
        ),
        "evidencias": ("E-UI-01",),
    },
    "RF-3": {
        "pruebas": _p(
            "test_branding.py",
            "test_fallback_logo_ausente_o_fallido_es_legible_e_institucional",
            "test_fallback_logo_con_logo_disponible_conserva_su_texto_alternativo",
            "test_fallback_logo_es_determinista_sin_estado",
        ),
        "evidencias": ("E-UI-01",),
    },
    "RF-4": {
        "pruebas": _p(
            "test_branding.py",
            "test_texto_alternativo_de_cada_logo_nombra_su_institucion",
            "test_texto_alternativo_logo_desconocido_es_institucional",
        ),
        "evidencias": ("E-UI-01", "E-UI-06", "E-UI-08"),
    },
    "RF-5": {
        "pruebas": _p(
            "test_filtros.py",
            "test_agregados_reactivos_devuelve_total_y_tres_zonas",
            "test_agregados_biblioteca_total_primero_y_categorias_dinamicas",
        ),
        "evidencias": ("E-UI-01", "E-UI-06"),
    },
    "RF-6": {
        "pruebas": _p(
            "test_filtros.py",
            "test_cambiar_seccion_conserva_filtros_y_reinicia_pagina_de_la_destino",
            "test_cambiar_seccion_rechaza_seccion_desconocida",
        ),
        "evidencias": ("E-UI-01", "E-UI-06"),
    },
    "RF-7": {
        "pruebas": (),
        "evidencias": ("E-UI-06",),
    },
    "RF-8": {
        "pruebas": _p(
            "test_filtros.py",
            "test_restablecer_y_estado_inicial",
        ),
        "evidencias": ("E-UI-01",),
    },
    "RF-9": {
        "pruebas": _p(
            "test_filtros.py",
            "test_restablecer_y_estado_inicial",
        ),
        "evidencias": ("E-UI-01",),
    },
    "RF-10": {
        "pruebas": _p(
            "test_filtros.py",
            "test_agregados_reactivos_devuelve_total_y_tres_zonas",
            "test_agregados_reactivos_solo_incluye_zonas_presentes",
            "test_agregados_reactivos_orden_canonico_zonas_nuevas_y_tildes",
            "test_agregados_reactivos_no_dependen_de_filtros",
            "test_etiqueta_total_visible_en_ambas_secciones",
            "test_nombre_accesible_tarjeta_total_y_valores_normales",
        ),
        "evidencias": ("E-UI-01",),
    },
    "RF-11": {
        "pruebas": _p(
            "test_filtros.py",
            "test_aplicar_tarjeta_zona_filtra_y_restablece_ubicacion_y_pagina",
        ),
        "evidencias": ("E-UI-01", "E-UI-03"),
    },
    "RF-12": {
        "pruebas": _p(
            "test_filtros.py",
            "test_aplicar_tarjeta_zona_activa_vuelve_a_total",
        ),
        "evidencias": ("E-UI-01", "E-UI-02"),
    },
    "RF-13": {
        "pruebas": _p(
            "test_filtros.py",
            "test_seleccionar_ubicacion_activa_zona_y_todas_no_la_cambia",
            "test_seleccionar_ubicacion_cambia_zona_y_meson",
            "test_aplicar_tarjeta_zona_filtra_y_restablece_ubicacion_y_pagina",
        ),
        "evidencias": ("E-UI-03",),
    },
    "RF-14": {
        "pruebas": _p(
            "test_filtros.py",
            "test_opciones_ubicacion_agrupadas_por_zona_y_ordenadas",
            "test_opciones_ubicacion_etiqueta_meson_coincidente",
            "test_opciones_ubicacion_etiqueta_coincidencia_otras_zonas_y_tildes",
            "test_opciones_ubicacion_ubicacion_repetida_en_dos_zonas",
            "test_opciones_ubicacion_ignora_ausentes_y_no_depende_de_filtros",
        ),
        "evidencias": ("E-UI-03",),
    },
    "RF-15": {
        "pruebas": (),
        "evidencias": ("E-UI-01", "E-UI-03", "E-UI-08"),
    },
    "RF-16": {
        "pruebas": _p(
            "test_filtros.py",
            "test_agregados_biblioteca_total_primero_y_categorias_dinamicas",
            "test_agregados_biblioteca_omite_categorias_nulas_y_vacias",
            "test_agregados_biblioteca_vacia",
            "test_etiqueta_total_visible_en_ambas_secciones",
            "test_nombre_accesible_tarjeta_total_y_valores_normales",
        ),
        "evidencias": ("E-UI-01",),
    },
    "RF-17": {
        "pruebas": _p(
            "test_filtros.py",
            "test_aplicar_tarjeta_categoria_filtra_y_alterna",
        ),
        "evidencias": ("E-UI-02",),
    },
    "RF-18": {
        "pruebas": _p(
            "test_filtros.py",
            "test_agregados_reactivos_no_dependen_de_filtros",
            "test_agregados_biblioteca_total_primero_y_categorias_dinamicas",
        ),
        "evidencias": ("E-UI-01", "E-UI-02"),
    },
    "RF-19": {
        "pruebas": _p(
            "test_normalizacion.py",
            "test_plegar_texto_nfkd_minusculas_y_espacios",
            "test_coincide_busqueda_es_parcial_y_plegada",
        )
        + _p(
            "test_filtros.py",
            "test_filtrar_reactivos_por_busqueda_normalizada_en_nombre_formula_etiqueta",
            "test_filtrar_reactivos_busqueda_vacia_o_espacios_no_restringe",
        ),
        "evidencias": ("E-UI-02",),
    },
    "RF-20": {
        "pruebas": _p(
            "test_normalizacion.py",
            "test_consulta_vacia_no_restringe",
        )
        + _p(
            "test_filtros.py",
            "test_filtrar_reactivos_busqueda_vacia_o_espacios_no_restringe",
        ),
        "evidencias": ("E-UI-02",),
    },
    "RF-21": {
        "pruebas": _p(
            "test_normalizacion.py",
            "test_consulta_vacia_no_restringe",
        )
        + _p(
            "test_filtros.py",
            "test_filtrar_biblioteca_por_busqueda_normalizada_en_titulo_autor_codigo",
            "test_filtrar_biblioteca_busqueda_vacia_no_restringe",
        ),
        "evidencias": ("E-UI-02",),
    },
    "RF-22": {
        "pruebas": _p(
            "test_filtros.py",
            "test_es_riesgo_alto_niveles",
            "test_es_riesgo_alto_ignora_peligro_especifico",
            "test_filtrar_reactivos_combina_zona_ubicacion_busqueda_y_riesgo",
            "test_establecer_riesgo_alto_conserva_otros_filtros_y_vuelve_a_pagina_1",
        ),
        "evidencias": ("E-UI-03",),
    },
    "RF-23": {
        "pruebas": _p(
            "test_filtros.py",
            "test_filtrar_reactivos_combina_zona_ubicacion_busqueda_y_riesgo",
            "test_filtrar_biblioteca_combina_busqueda_y_categoria",
        ),
        "evidencias": ("E-UI-02", "E-UI-03"),
    },
    "RF-24": {
        "pruebas": (),
        "evidencias": ("E-UI-01",),
    },
    "RF-25": {
        "pruebas": _p(
            "test_filtros.py",
            "test_restablecer_y_estado_inicial",
            "test_aplicar_tarjeta_zona_activa_vuelve_a_total",
            "test_seleccionar_ubicacion_activa_zona_y_todas_no_la_cambia",
            "test_hay_filtros_activos_reactivos_criterio",
            "test_hay_filtros_activos_biblioteca_criterio",
            "test_valor_real_total_es_filtro_activo_y_no_se_confunde_con_la_tarjeta_total",
            "test_etiqueta_total_visible_en_ambas_secciones",
        )
        + _p(
            "test_estado_catalogos.py",
            "test_estado_catalogos_hay_filtros",
        )
        + _p(
            "test_pulido_interfaz.py",
            "test_boton_limpiar_filtros_con_habilitado_y_etiqueta_accesible",
            "test_paginas_barra_filtros_con_limpiar_habilitado_y_nombres_accesibles_unicos",
        ),
        "evidencias": ("E-UI-02", "E-UI-09"),
    },
    "RF-26": {
        "pruebas": _p(
            "test_filtros.py",
            "test_paginar_25_filas_por_pagina_y_resumen",
            "test_paginar_ultima_pagina_parcial_y_extremos",
        ),
        "evidencias": ("E-UI-01", "E-UI-04"),
    },
    "RF-27": {
        "pruebas": _p(
            "test_normalizacion.py",
            "test_orden_alfabetico_por_code_point_con_plegado",
            "test_empate_de_plegado_es_igual_clave",
        )
        + _p(
            "test_filtros.py",
            "test_ordenar_reactivos_por_clave_plegada_y_code_point",
            "test_ordenar_reactivos_empate_plegado_por_id_ascendente",
            "test_ordenar_reactivos_ene_empezando_con_ene",
            "test_ordenar_biblioteca_por_titulo_plegado_y_empate_por_id",
        ),
        "evidencias": ("E-UI-01",),
    },
    "RF-28": {
        "pruebas": _p(
            "test_filtros.py",
            "test_cambiar_busqueda_vuelve_a_pagina_1_y_conserva_filtros",
            "test_ir_a_pagina_normaliza_paginas_invalidas",
            "test_paginar_25_filas_por_pagina_y_resumen",
            "test_paginar_sin_resultados",
        ),
        "evidencias": ("E-UI-04",),
    },
    "RF-29": {
        "pruebas": _p(
            "test_filtros.py",
            "test_ajustar_pagina",
            "test_paginar_pagina_fuera_de_rango_se_ajusta_a_la_ultima_valida",
        ),
        "evidencias": ("E-UI-04",),
    },
    "RF-30": {
        "pruebas": (),
        "evidencias": ("E-UI-01", "E-UI-05"),
    },
    "RF-31": {
        "pruebas": _p("test_formatos.py", "test_formatear_stock"),
        "evidencias": ("E-UI-05",),
    },
    "RF-32": {
        "pruebas": _p(
            "test_formatos.py",
            "test_formatear_zona_ubicacion",
            "test_zona_ubicacion_nunca_muestra_separador_con_lado_vacio",
        ),
        "evidencias": ("E-UI-05",),
    },
    "RF-33": {
        "pruebas": _p(
            "test_formatos.py",
            "test_numero_a_texto_sin_notacion_cientifica_ni_miles_ni_ceros",
            "test_numero_a_texto_no_usa_separador_de_miles_ni_notacion_cientifica",
        ),
        "evidencias": ("E-UI-05",),
    },
    "RF-34": {
        "pruebas": _p(
            "test_formatos.py",
            "test_bloques_detalle_reactivo_campos_ausentes_son_sin_dato",
            "test_bloques_detalle_biblioteca_campos_ausentes_y_estado_disponible",
        ),
        "evidencias": ("E-UI-01", "E-UI-05", "E-UI-07"),
    },
    "RF-35": {
        "pruebas": _p(
            "test_formatos.py",
            "test_recortar_peligro_especifico",
            "test_recortar_peligro_especifico_cuatro_caracteres_no_recorta",
        )
        + _p(
            "test_componentes_aislamiento.py",
            "test_api_publica_minima_de_cada_componente",
        ),
        "evidencias": ("E-UI-01", "E-UI-05"),
    },
    "RF-36": {
        "pruebas": _p("test_formatos.py", "test_descripcion_nfpa_accesible"),
        "evidencias": ("E-UI-05",),
    },
    "RF-37": {
        "pruebas": (),
        "evidencias": ("E-UI-06", "E-UI-07"),
    },
    "RF-38": {
        "pruebas": (),
        "evidencias": ("E-UI-07",),
    },
    "RF-39": {
        "pruebas": _p(
            "test_formatos.py",
            "test_bloques_detalle_reactivo_tiene_16_bloques_en_orden",
            "test_bloques_detalle_reactivo_campos_ausentes_son_sin_dato",
            "test_bloques_detalle_reactivo_concentracion_parcial_y_nfpa_parcial",
        ),
        "evidencias": ("E-UI-07",),
    },
    "RF-40": {
        "pruebas": _p(
            "test_formatos.py",
            "test_bloques_detalle_biblioteca_tiene_5_bloques_en_orden",
            "test_formatear_estado_prestamo",
            "test_bloques_detalle_biblioteca_campos_ausentes_y_estado_disponible",
        ),
        "evidencias": ("E-UI-07",),
    },
    "RF-41": {
        "pruebas": (),
        "evidencias": ("E-UI-07", "E-UI-08"),
    },
    "RF-42": {
        "pruebas": (),
        "evidencias": ("E-UI-07",),
    },
    "RF-43": {
        "pruebas": _p(
            "test_componentes_aislamiento.py",
            "test_los_tres_componentes_existen_y_son_ast_validos",
            "test_api_publica_minima_de_cada_componente",
            "test_ningun_componente_importa_modulos_del_inventario",
            "test_nfpa_badge_y_data_table_shell_no_importan_nada_del_proyecto",
            "test_marca_solo_usa_branding_como_modulo_del_proyecto",
            "test_init_exporta_los_componentes_reutilizables",
        ),
        "evidencias": (),
    },
    "RF-44": {
        "pruebas": _p(
            "test_normalizacion.py",
            "test_plegar_texto_nfkd_minusculas_y_espacios",
            "test_coincide_busqueda_es_parcial_y_plegada",
            "test_clave_orden_pliega_y_trata_ausentes_como_vacio",
        )
        + _p(
            "test_formatos.py",
            "test_formatear_stock",
            "test_formatear_zona_ubicacion",
            "test_formatear_estado_prestamo",
        )
        + _p(
            "test_filtros.py",
            "test_filtrar_reactivos_combina_zona_ubicacion_busqueda_y_riesgo",
            "test_ordenar_reactivos_por_clave_plegada_y_code_point",
            "test_paginar_25_filas_por_pagina_y_resumen",
            "test_agregados_reactivos_devuelve_total_y_tres_zonas",
        ),
        "evidencias": (),
    },
    "RF-45": {
        "pruebas": _p(
            "test_datos_consulta.py",
            "test_cargar_reactivos_devuelve_dicts_planos_con_todas_las_claves",
            "test_cargar_biblioteca_devuelve_dicts_planos_con_todas_las_claves",
        )
        + _p(
            "test_estado_recarga.py",
            "test_cargar_inventario_recarga_ambas_secciones_tras_cambiar_bd",
        ),
        "evidencias": ("E-UI-01", "E-UI-02", "E-UI-11"),
    },
    "RF-46": {
        "pruebas": _p(
            "test_datos_consulta.py",
            "test_cargar_tablas_vacias_devuelve_listas_vacias",
            "test_secciones_independientes_reactivos_con_biblioteca_vacia",
            "test_secciones_independientes_biblioteca_con_reactivos_vacios",
        ),
        "evidencias": ("E-UI-09",),
    },
    "RF-47": {
        "pruebas": _p(
            "test_datos_consulta.py",
            "test_fallo_de_reactivos_no_impide_leer_biblioteca",
            "test_fallo_de_biblioteca_no_impide_leer_reactivos",
            "test_mensajes_de_error_son_en_espanol_y_sin_detalles_tecnicos",
        ),
        "evidencias": ("E-UI-09",),
    },
    "RF-48": {
        "pruebas": _p(
            "test_datos_consulta.py",
            "test_cargar_solo_ejecuta_select_y_no_escribe_ni_hace_commit",
            "test_el_esquema_y_las_filas_sobreviven_a_las_lecturas",
        ),
        "evidencias": ("E-UI-11",),
    },
    "RNF-1": {
        "pruebas": (),
        "evidencias": ("E-UI-10",),
    },
    "RNF-2": {
        "pruebas": (),
        "evidencias": ("E-UI-10",),
    },
    "RNF-3": {
        "pruebas": (),
        "evidencias": ("E-UI-06", "E-UI-07"),
    },
    "RNF-4": {
        "pruebas": (),
        "evidencias": ("E-UI-01", "E-UI-05", "E-UI-07", "E-UI-08"),
    },
    "RNF-5": {
        "pruebas": (),
        "evidencias": ("E-UI-08", "E-UI-09"),
    },
    "RNF-6": {
        "pruebas": _p(
            "test_branding.py",
            "test_fallback_logo_ausente_o_fallido_es_legible_e_institucional",
        ),
        "evidencias": ("E-UI-01", "E-UI-07"),
    },
    "RNF-7": {
        "pruebas": _p(
            "test_branding.py",
            "test_rutas_de_los_logos_por_defecto",
            "test_textos_institucionales_en_espanol",
        )
        + _p(
            "test_componentes_aislamiento.py",
            "test_marca_consume_branding_sin_rutas_duplicadas",
        ),
        "evidencias": ("E-UI-01",),
    },
    "RNF-8": {
        "pruebas": _p(
            "test_trazabilidad_002.py",
            "test_matriz_rf_rnf_completa_sin_faltantes_ni_sobrantes",
            "test_pruebas_referenciadas_existen_en_archivos_de_test",
            "test_evidencias_e_ui_referenciadas_estan_documentadas",
        )
        + _p(
            "test_normalizacion.py",
            "test_plegar_texto_nfkd_minusculas_y_espacios",
        )
        + _p("test_formatos.py", "test_formatear_stock")
        + _p("test_filtros.py", "test_paginar_25_filas_por_pagina_y_resumen"),
        "evidencias": ("E-UI-01",),
    },
    "RNF-9": {
        "pruebas": (),
        "evidencias": (
            "E-UI-01",
            "E-UI-02",
            "E-UI-03",
            "E-UI-04",
            "E-UI-05",
            "E-UI-06",
            "E-UI-07",
            "E-UI-08",
        ),
    },
    "RNF-10": {
        "pruebas": _p(
            "test_datos_consulta.py",
            "test_cargar_solo_ejecuta_select_y_no_escribe_ni_hace_commit",
            "test_el_esquema_y_las_filas_sobreviven_a_las_lecturas",
        ),
        "evidencias": ("E-UI-11",),
    },
}


def _pruebas_de(requisito: str) -> tuple[tuple[str, str], ...]:
    datos = MATRIZ[requisito]
    return datos["pruebas"]  # type: ignore[return-value]


def _evidencias_de(requisito: str) -> tuple[str, ...]:
    datos = MATRIZ[requisito]
    return datos["evidencias"]  # type: ignore[return-value]


def _funciones_test_en(archivo: str) -> set[str]:
    ruta = DIR_TESTS / archivo
    arbol = ast.parse(ruta.read_text(encoding="utf-8"), filename=str(ruta))
    return {
        nodo.name
        for nodo in arbol.body
        if isinstance(nodo, (ast.FunctionDef, ast.AsyncFunctionDef))
        and nodo.name.startswith("test_")
    }


def test_matriz_rf_rnf_completa_sin_faltantes_ni_sobrantes() -> None:
    contenido_spec = SPEC.read_text(encoding="utf-8")
    rf_spec = set(re.findall(r"\*\*(RF-\d+)\.\*\*", contenido_spec))
    rnf_spec = set(re.findall(r"\*\*(RNF-\d+)\.\*\*", contenido_spec))

    assert rf_spec == RF_ESPERADOS, (
        f"RF declarados en la spec difieren de 1..48: "
        f"faltan={sorted(RF_ESPERADOS - rf_spec)}, sobran={sorted(rf_spec - RF_ESPERADOS)}"
    )
    assert rnf_spec == RNF_ESPERADOS, (
        f"RNF declarados en la spec difieren de 1..10: "
        f"faltan={sorted(RNF_ESPERADOS - rnf_spec)}, "
        f"sobran={sorted(rnf_spec - RNF_ESPERADOS)}"
    )

    faltan = REQUISITOS_ESPERADOS - MATRIZ.keys()
    sobran = MATRIZ.keys() - REQUISITOS_ESPERADOS
    assert not faltan, f"Requisitos sin fila en la matriz: {sorted(faltan)}"
    assert not sobran, f"Requisitos no previstos en la matriz: {sorted(sobran)}"

    sin_respaldo = [
        requisito
        for requisito in sorted(REQUISITOS_ESPERADOS)
        if not _pruebas_de(requisito) and not _evidencias_de(requisito)
    ]
    assert not sin_respaldo, (
        f"Requisitos sin prueba ni evidencia E-UI: {sin_respaldo}"
    )


def test_pruebas_referenciadas_existen_en_archivos_de_test() -> None:
    cache: dict[str, set[str]] = {}
    faltantes: list[str] = []

    for requisito in sorted(REQUISITOS_ESPERADOS):
        for archivo, funcion in _pruebas_de(requisito):
            assert not Path(archivo).is_absolute()
            assert Path(archivo).name == archivo, (
                f"La prueba de {requisito} debe vivir directamente en tests/: {archivo}"
            )
            ruta = DIR_TESTS / archivo
            if not ruta.is_file():
                faltantes.append(f"{requisito}: falta archivo {archivo}")
                continue
            if archivo not in cache:
                cache[archivo] = _funciones_test_en(archivo)
            if funcion not in cache[archivo]:
                faltantes.append(f"{requisito}: {archivo}::{funcion} no existe")

    assert not faltantes, "Pruebas referenciadas inexistentes:\n" + "\n".join(
        faltantes
    )


def test_evidencias_e_ui_referenciadas_estan_documentadas() -> None:
    assert EVIDENCIAS.is_file(), f"Falta la evidencia: {EVIDENCIAS}"
    texto = EVIDENCIAS.read_text(encoding="utf-8")
    claves = {
        clave
        for requisito in REQUISITOS_ESPERADOS
        for clave in _evidencias_de(requisito)
    }
    assert claves, "La matriz debe referenciar al menos una clave E-UI-*"

    no_documentadas = [
        clave
        for clave in sorted(claves)
        if not re.search(rf"^###\s+{re.escape(clave)}\b", texto, re.MULTILINE)
    ]
    assert not no_documentadas, (
        "Claves E-UI referenciadas sin sección '### E-UI-*' en "
        f"validacion-chrome-devtools.md: {no_documentadas}"
    )


def test_esta_prueba_no_importa_reflex_ni_codigo_de_aplicacion() -> None:
    permitidos = {"__future__", "ast", "pathlib", "re"}
    ruta = Path(__file__).resolve()
    arbol = ast.parse(ruta.read_text(encoding="utf-8"), filename=str(ruta))
    for nodo in ast.walk(arbol):
        if isinstance(nodo, ast.Import):
            for alias in nodo.names:
                raiz = alias.name.split(".", 1)[0]
                assert raiz in permitidos, (
                    f"Import no permitido en test_trazabilidad_002.py: {alias.name}"
                )
        elif isinstance(nodo, ast.ImportFrom):
            assert nodo.level == 0, "No se permiten imports relativos"
            raiz = (nodo.module or "").split(".", 1)[0]
            assert raiz in permitidos, (
                f"Import no permitido en test_trazabilidad_002.py: {nodo.module}"
            )
