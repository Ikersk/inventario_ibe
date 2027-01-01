"""Matriz verificable de trazabilidad de la Spec 005 (RF-1…RF-20, RNF-1…RNF-10).

Prueba estática: lee la spec, los archivos de test y la evidencia de Chrome
DevTools sin importar `reflex` ni código de la aplicación. Las verificaciones
visuales pendientes de la tarea T13 se documentan con claves `E-PUL-*` que la
tarea de cierre debe publicar en `specs/005-pulido-interfaz/`.
"""

from __future__ import annotations

import ast
import re
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
DIR_TESTS = Path(__file__).resolve().parent
SPEC = RAIZ / "specs" / "005-pulido-interfaz" / "spec.md"
EVIDENCIAS = (
    RAIZ / "specs" / "005-pulido-interfaz" / "validacion-chrome-devtools.md"
)

RF_ESPERADOS = {f"RF-{numero}" for numero in range(1, 21)}
RNF_ESPERADOS = {f"RNF-{numero}" for numero in range(1, 11)}
REQUISITOS_ESPERADOS = RF_ESPERADOS | RNF_ESPERADOS

#: Claves de evidencia visual documentadas en la carpeta de la spec (T13 y Cambio 1).
CLAVES_E_PUL = {f"E-PUL-{numero:02d}" for numero in range(1, 13)}
EVIDENCIAS_PENDIENTES_T13: tuple[str, ...] = tuple(sorted(CLAVES_E_PUL))

#: Módulos de prueba creados o ampliados durante la spec 005.
ARCHIVOS_SPEC_005 = (
    "test_pulido_interfaz.py",
    "test_formatos.py",
    "test_estado_gestion.py",
    "test_tema.py",
    "test_tema_tokens.py",
    "test_tema_contraste.py",
    "test_trazabilidad_005.py",
)


def _p(archivo: str, *funciones: str) -> tuple[tuple[str, str], ...]:
    return tuple((archivo, funcion) for funcion in funciones)


# Cada requisito referencia pruebas pytest existentes y/o claves E-PUL-* que
# T13 documentará en `specs/005-pulido-interfaz/`.
MATRIZ: dict[str, dict[str, tuple[object, ...]]] = {
    "RF-1": {
        "pruebas": _p(
            "test_tema.py",
            "test_lista_cerrada_de_29_tokens_en_ambas_paletas",
            "test_paleta_oscura_es_slate_y_paleta_clara_conserva_valores_propuestos",
        )
        + _p(
            "test_tema_contraste.py",
            "test_matriz_rnf2_superficie_tarjeta_texto",
            "test_matriz_rnf2_superficie_tarjeta_componentes",
        )
        + _p(
            "test_pulido_interfaz.py",
            "test_kpi_superficie_tarjeta_icono_y_activa_sin_cambio_de_peso",
            "test_data_table_shell_panel_cabeceras_y_celdas_de_una_linea",
        ),
        "evidencias": ("E-PUL-01", "E-PUL-02"),
    },
    "RF-2": {
        "pruebas": _p(
            "test_pulido_interfaz.py",
            "test_paginas_barras_de_acciones_primario_unico_e_iconos",
            "test_ficha_detalle_acciones_neutras_y_textos_exactos",
            "test_dialogo_confirmacion_eliminar_primario_con_peligro",
            "test_importar_primario_unico_por_paso_y_sin_descripcion",
            "test_descuento_cuerpo_sin_raiz_aplicar_primario_y_cancelar_secundario",
            "test_botones_limpiar_y_reintentar_secundarios",
            "test_cada_vista_mantiene_un_unico_boton_primario",
        )
        + _p(
            "test_estado_gestion.py",
            "test_paginas_integran_nuevo_formularios_y_ficha_editar",
        ),
        "evidencias": ("E-PUL-01", "E-PUL-03", "E-PUL-11"),
    },
    "RF-3": {
        "pruebas": _p(
            "test_pulido_interfaz.py",
            "test_paginas_barras_de_acciones_primario_unico_e_iconos",
            "test_kpi_superficie_tarjeta_icono_y_activa_sin_cambio_de_peso",
            "test_cada_vista_mantiene_un_unico_boton_primario",
        ),
        "evidencias": ("E-PUL-01", "E-PUL-11"),
    },
    "RF-4": {
        "pruebas": _p(
            "test_pulido_interfaz.py",
            "test_kpi_superficie_tarjeta_icono_y_activa_sin_cambio_de_peso",
        )
        + _p(
            "test_tema_contraste.py",
            "test_matriz_rnf2_superficie_tarjeta_componentes",
        ),
        "evidencias": ("E-PUL-01",),
    },
    "RF-5": {
        "pruebas": _p(
            "test_pulido_interfaz.py",
            "test_data_table_shell_panel_cabeceras_y_celdas_de_una_linea",
            "test_data_table_shell_chevron_estatico_y_fila_completa_clicable",
            "test_reactivos_celda_nfpa_ausente_y_celdas_con_elipsis",
            "test_biblioteca_columnas_principal_una_linea_y_chevron_en_tabla",
            "test_columnas_proporciones_y_anchos_minimos_por_vista",
            "test_historial_sin_borde_de_acento_ausentes_y_campos_una_linea",
        ),
        "evidencias": ("E-PUL-04", "E-PUL-05", "E-PUL-11", "E-PUL-12"),
    },
    "RF-6": {
        "pruebas": _p(
            "test_pulido_interfaz.py",
            "test_data_table_shell_chevron_estatico_y_fila_completa_clicable",
        ),
        "evidencias": ("E-PUL-04",),
    },
    "RF-7": {
        "pruebas": _p(
            "test_estado_gestion.py",
            "test_estado_ficha_unificada_modos_secciones_y_titulo_accesible",
            "test_estado_formularios_flujo_completo_en_bd_temporal",
            "test_estado_descuento_flujo_completo_en_bd_temporal",
            "test_estado_eliminacion_flujo_completo_en_bd_temporal",
        )
        + _p(
            "test_pulido_interfaz.py",
            "test_paginas_integran_raiz_unica_y_dialogo_de_creacion",
            "test_foco_a_primer_campo_y_encabezado_al_cancelar",
            "test_formulario_split_cuerpo_sin_raiz_y_dialogo_creacion",
            "test_descuento_cuerpo_sin_raiz_aplicar_primario_y_cancelar_secundario",
        ),
        "evidencias": ("E-PUL-03",),
    },
    "RF-8": {
        "pruebas": _p(
            "test_formatos.py",
            "test_secciones_detalle_reactivo_orden_y_reparto_completo",
            "test_secciones_detalle_reactivo_identificacion_siempre_y_vacias_omitidas",
            "test_secciones_detalle_reactivo_nfpa_parcial_muestra_seccion",
            "test_secciones_detalle_biblioteca_una_sola_seccion_identificacion",
        )
        + _p(
            "test_estado_gestion.py",
            "test_estado_ficha_unificada_modos_secciones_y_titulo_accesible",
        )
        + _p(
            "test_pulido_interfaz.py",
            "test_ficha_secciones_orden_y_omision_sin_datos_nfpa",
            "test_ficha_detalle_usa_secciones_y_alerta_en_stock_y_ubicacion",
        ),
        "evidencias": ("E-PUL-03",),
    },
    "RF-9": {
        "pruebas": _p(
            "test_pulido_interfaz.py",
            "test_ficha_detalle_acciones_neutras_y_textos_exactos",
            "test_importar_primario_unico_por_paso_y_sin_descripcion",
            "test_selector_responsable_sin_estado_duplicado_y_agregar_apilado",
            "test_formulario_split_cuerpo_sin_raiz_y_dialogo_creacion",
        ),
        "evidencias": ("E-PUL-03", "E-PUL-07"),
    },
    "RF-10": {
        "pruebas": _p(
            "test_formatos.py",
            "test_tiene_datos_nfpa_distingue_ausente_total_de_parcial",
        )
        + _p(
            "test_estado_gestion.py",
            "test_estado_alertas_filtro_y_ficha_en_bd_temporal",
        )
        + _p(
            "test_pulido_interfaz.py",
            "test_reactivos_celda_nfpa_ausente_y_celdas_con_elipsis",
            "test_ficha_detalle_usa_secciones_y_alerta_en_stock_y_ubicacion",
        ),
        "evidencias": ("E-PUL-04",),
    },
    "RF-11": {
        "pruebas": _p(
            "test_pulido_interfaz.py",
            "test_ficha_detalle_acciones_neutras_y_textos_exactos",
            "test_dialogo_confirmacion_eliminar_primario_con_peligro",
        ),
        "evidencias": ("E-PUL-03",),
    },
    "RF-12": {
        "pruebas": _p(
            "test_pulido_interfaz.py",
            "test_kpi_superficie_tarjeta_icono_y_activa_sin_cambio_de_peso",
            "test_esqueleto_patron_unico_tokenizado_y_anuncio_sr_only",
            "test_paginas_ocultan_contenido_real_durante_carga_con_esqueleto",
            "test_selector_responsable_sin_estado_duplicado_y_agregar_apilado",
        ),
        "evidencias": ("E-PUL-01", "E-PUL-02", "E-PUL-08"),
    },
    "RF-13": {
        "pruebas": _p(
            "test_pulido_interfaz.py",
            "test_kpi_superficie_tarjeta_icono_y_activa_sin_cambio_de_peso",
            "test_data_table_shell_paginacion_resumen_y_tabulares",
            "test_reactivos_celda_nfpa_ausente_y_celdas_con_elipsis",
            "test_historial_sin_borde_de_acento_ausentes_y_campos_una_linea",
            "test_historial_estado_ausente_coherente_con_tablas",
        ),
        "evidencias": ("E-PUL-04", "E-PUL-05"),
    },
    "RF-14": {
        "pruebas": _p(
            "test_formatos.py",
            "test_resumen_rango_formato_unico",
        )
        + _p(
            "test_filtros.py",
            "test_paginar_25_filas_por_pagina_y_resumen",
        )
        + _p(
            "test_estado_gestion.py",
            "test_estado_historial_pagina_ordena_y_conserva_estado_vacio",
        )
        + _p(
            "test_pulido_interfaz.py",
            "test_data_table_shell_paginacion_resumen_y_tabulares",
            "test_historial_sin_borde_de_acento_ausentes_y_campos_una_linea",
        ),
        "evidencias": ("E-PUL-04", "E-PUL-05"),
    },
    "RF-15": {
        "pruebas": _p(
            "test_estado_gestion.py",
            "test_selector_responsable_es_accesible_tokenizado_y_usable_en_movil",
            "test_layout_integra_selector_responsable_en_sidebar_y_drawer",
        )
        + _p(
            "test_pulido_interfaz.py",
            "test_selector_responsable_sin_estado_duplicado_y_agregar_apilado",
        ),
        "evidencias": ("E-PUL-02", "E-PUL-07"),
    },
    "RF-16": {
        "pruebas": _p(
            "test_gestion_alertas.py",
            "test_interruptor_y_paginas_solo_en_reactivos",
        )
        + _p(
            "test_estado_gestion.py",
            "test_estado_alertas_filtro_y_ficha_en_bd_temporal",
        )
        + _p(
            "test_pulido_interfaz.py",
            "test_grupo_interruptores_en_filtros_y_reactivos",
        ),
        "evidencias": ("E-PUL-02", "E-PUL-07", "E-PUL-11", "E-PUL-12"),
    },
    "RF-17": {
        "pruebas": _p(
            "test_tema.py",
            "test_lista_cerrada_de_29_tokens_en_ambas_paletas",
            "test_paleta_oscura_es_slate_y_paleta_clara_conserva_valores_propuestos",
        )
        + _p(
            "test_tema_tokens.py",
            "test_sin_referencias_a_la_placa_de_logos_en_componentes_y_paginas",
            "test_fallback_de_marca_conserva_color_texto_principal_sin_recoloreo",
        ),
        "evidencias": ("E-PUL-01",),
    },
    "RF-18": {
        "pruebas": _p(
            "test_pulido_interfaz.py",
            "test_esqueleto_patron_unico_tokenizado_y_anuncio_sr_only",
            "test_paginas_ocultan_contenido_real_durante_carga_con_esqueleto",
        ),
        "evidencias": ("E-PUL-08",),
    },
    "RF-19": {
        "pruebas": _p(
            "test_pulido_interfaz.py",
            "test_historial_sin_borde_de_acento_ausentes_y_campos_una_linea",
            "test_historial_estado_ausente_coherente_con_tablas",
            "test_data_table_shell_panel_cabeceras_y_celdas_de_una_linea",
            "test_paginas_barras_de_acciones_primario_unico_e_iconos",
        )
        + _p(
            "test_gestion_alertas.py",
            "test_interruptor_y_paginas_solo_en_reactivos",
        ),
        "evidencias": ("E-PUL-01", "E-PUL-02", "E-PUL-05", "E-PUL-11", "E-PUL-12"),
    },
    "RF-20": {
        "pruebas": _p(
            "test_pulido_interfaz.py",
            "test_historial_sin_borde_de_acento_ausentes_y_campos_una_linea",
        ),
        "evidencias": ("E-PUL-01", "E-PUL-02", "E-PUL-11"),
    },
    "RNF-1": {
        "pruebas": _p(
            "test_trazabilidad_004.py",
            "test_sin_docker_ni_dependencias_excel_nuevas",
        ),
        "evidencias": ("E-PUL-10",),
    },
    "RNF-2": {
        "pruebas": _p(
            "test_tema.py",
            "test_lista_cerrada_de_29_tokens_en_ambas_paletas",
        )
        + _p(
            "test_tema_contraste.py",
            "test_matriz_rnf2_texto_principal_y_secundario_sobre_fondos",
            "test_matriz_rnf2_acentos_bordes_y_foco",
            "test_matriz_rnf2_superficie_tarjeta_texto",
            "test_matriz_rnf2_superficie_tarjeta_componentes",
            "test_colores_nfpa_fijos_conservan_contraste_en_ambos_modos",
        ),
        "evidencias": ("E-PUL-01", "E-PUL-02"),
    },
    "RNF-3": {
        "pruebas": _p(
            "test_estado_gestion.py",
            "test_selector_responsable_es_accesible_tokenizado_y_usable_en_movil",
        )
        + _p(
            "test_pulido_interfaz.py",
            "test_data_table_shell_panel_cabeceras_y_celdas_de_una_linea",
            "test_columnas_proporciones_y_anchos_minimos_por_vista",
            "test_grupo_interruptores_en_filtros_y_reactivos",
            "test_selector_responsable_sin_estado_duplicado_y_agregar_apilado",
        ),
        "evidencias": ("E-PUL-02", "E-PUL-11", "E-PUL-12"),
    },
    "RNF-4": {
        "pruebas": _p(
            "test_estado_gestion.py",
            "test_estado_ficha_unificada_modos_secciones_y_titulo_accesible",
            "test_selector_responsable_es_accesible_tokenizado_y_usable_en_movil",
        )
        + _p(
            "test_pulido_interfaz.py",
            "test_foco_a_primer_campo_y_encabezado_al_cancelar",
            "test_ficha_detalle_titulo_accesible_dinamico_y_modos",
            "test_esqueleto_patron_unico_tokenizado_y_anuncio_sr_only",
        ),
        "evidencias": ("E-PUL-03", "E-PUL-07"),
    },
    "RNF-5": {
        "pruebas": _p(
            "test_branding.py",
            "test_textos_institucionales_en_espanol",
        )
        + _p(
            "test_datos_consulta.py",
            "test_mensajes_de_error_son_en_espanol_y_sin_detalles_tecnicos",
        )
        + _p(
            "test_estado_gestion.py",
            "test_estado_historial_pagina_ordena_y_conserva_estado_vacio",
        )
        + _p(
            "test_pulido_interfaz.py",
            "test_esqueleto_patron_unico_tokenizado_y_anuncio_sr_only",
        ),
        "evidencias": ("E-PUL-02",),
    },
    "RNF-6": {
        "pruebas": _p(
            "test_datos_consulta.py",
            "test_cargar_solo_ejecuta_select_y_no_escribe_ni_hace_commit",
        )
        + _p(
            "test_persistencia.py",
            "test_hash_archivo_calcula_sha256_sin_modificar_el_archivo",
        )
        + _p(
            "test_componentes_aislamiento.py",
            "test_ningun_componente_importa_modulos_del_inventario",
        )
        + _p(
            "test_tema_tokens.py",
            "test_reutilizables_usan_tokens_con_reserva_y_no_importan_tema",
        ),
        "evidencias": ("E-PUL-10",),
    },
    "RNF-7": {
        "pruebas": _p(
            "test_trazabilidad_002.py",
            "test_matriz_rf_rnf_completa_sin_faltantes_ni_sobrantes",
        )
        + _p(
            "test_trazabilidad_003.py",
            "test_matriz_rf_rnf_completa_sin_faltantes_ni_sobrantes",
        )
        + _p(
            "test_trazabilidad_004.py",
            "test_matriz_rf_rnf_completa_sin_faltantes_ni_sobrantes",
        )
        + _p(
            "test_trazabilidad_005.py",
            "test_matriz_rf_rnf_completa_sin_faltantes_ni_sobrantes",
            "test_pruebas_referenciadas_existen_en_archivos_de_test",
        ),
        "evidencias": ("E-PUL-10",),
    },
    "RNF-8": {
        "pruebas": _p(
            "test_pulido_interfaz.py",
            "test_historial_sin_borde_de_acento_ausentes_y_campos_una_linea",
            "test_data_table_shell_panel_cabeceras_y_celdas_de_una_linea",
            "test_kpi_superficie_tarjeta_icono_y_activa_sin_cambio_de_peso",
            "test_esqueleto_patron_unico_tokenizado_y_anuncio_sr_only",
        ),
        "evidencias": ("E-PUL-01", "E-PUL-02"),
    },
    "RNF-9": {
        "pruebas": _p(
            "test_filtros.py",
            "test_aplicar_tarjeta_zona_filtra_y_restablece_ubicacion_y_pagina",
        )
        + _p(
            "test_formatos.py",
            "test_formatear_stock",
            "test_formatear_zona_ubicacion",
        )
        + _p(
            "test_pulido_interfaz.py",
            "test_kpi_superficie_tarjeta_icono_y_activa_sin_cambio_de_peso",
        ),
        "evidencias": ("E-PUL-01",),
    },
    "RNF-10": {
        "pruebas": _p(
            "test_trazabilidad_005.py",
            "test_evidencias_e_pul_pendientes_o_documentadas",
            "test_pruebas_referenciadas_existen_en_archivos_de_test",
        ),
        "evidencias": tuple(sorted(CLAVES_E_PUL)),
    },
}


def _pruebas_de(requisito: str) -> tuple[tuple[str, str], ...]:
    return MATRIZ[requisito]["pruebas"]  # type: ignore[return-value]


def _evidencias_de(requisito: str) -> tuple[str, ...]:
    return MATRIZ[requisito]["evidencias"]  # type: ignore[return-value]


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
        "RF declarados en la spec difieren de 1..20: "
        f"faltan={sorted(RF_ESPERADOS - rf_spec)}, "
        f"sobran={sorted(rf_spec - RF_ESPERADOS)}"
    )
    assert rnf_spec == RNF_ESPERADOS, (
        "RNF declarados en la spec difieren de 1..10: "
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
        f"Requisitos sin prueba ni evidencia E-PUL: {sin_respaldo}"
    )

    evidencias = {
        clave
        for requisito in REQUISITOS_ESPERADOS
        for clave in _evidencias_de(requisito)
    }
    assert evidencias <= CLAVES_E_PUL, (
        f"Claves E-PUL no previstas: {sorted(evidencias - CLAVES_E_PUL)}"
    )
    assert set(EVIDENCIAS_PENDIENTES_T13) == CLAVES_E_PUL


def test_archivos_de_prueba_de_la_spec_005_referenciados() -> None:
    referenciados = {
        archivo
        for requisito in REQUISITOS_ESPERADOS
        for archivo, _funcion in _pruebas_de(requisito)
    }
    huerfanos = [
        archivo for archivo in ARCHIVOS_SPEC_005 if archivo not in referenciados
    ]
    assert not huerfanos, (
        f"Archivos de prueba de la spec 005 sin referencia: {huerfanos}"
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


def test_evidencias_e_pul_pendientes_o_documentadas() -> None:
    referenciadas = {
        clave
        for requisito in REQUISITOS_ESPERADOS
        for clave in _evidencias_de(requisito)
    }
    assert referenciadas, "La matriz debe referenciar al menos una clave E-PUL-*"
    assert referenciadas <= CLAVES_E_PUL
    assert set(EVIDENCIAS_PENDIENTES_T13) == CLAVES_E_PUL, (
        "Las claves E-PUL-01..E-PUL-10 quedan declaradas como verificación "
        "pendiente de T13"
    )
    # La evidencia visual la genera T13; si ya existe, debe documentar las
    # claves referenciadas con secciones '### E-PUL-*'.
    if EVIDENCIAS.is_file():
        texto = EVIDENCIAS.read_text(encoding="utf-8")
        no_documentadas = [
            clave
            for clave in sorted(referenciadas)
            if not re.search(rf"^###\s+{re.escape(clave)}\b", texto, re.MULTILINE)
        ]
        assert not no_documentadas, (
            "Claves E-PUL referenciadas sin sección '### E-PUL-*' en "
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
                    f"Import no permitido en test_trazabilidad_005.py: {alias.name}"
                )
        elif isinstance(nodo, ast.ImportFrom):
            assert nodo.level == 0, "No se permiten imports relativos"
            raiz = (nodo.module or "").split(".", 1)[0]
            assert raiz in permitidos, (
                f"Import no permitido en test_trazabilidad_005.py: {nodo.module}"
            )
