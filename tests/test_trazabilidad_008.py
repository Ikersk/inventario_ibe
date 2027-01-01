"""Matriz verificable de trazabilidad de la Spec 008 (RF-1…RF-18, RNF-1…RNF-10).

Prueba estática: lee la spec, los archivos de test y la evidencia de Chrome
DevTools sin importar `reflex` ni código de la aplicación. La evidencia visual
`E-AJT-01`..`E-AJT-08` está documentada en la carpeta de la spec y se comprueba
que exista junto con sus capturas referenciadas.
"""

from __future__ import annotations

import ast
import hashlib
import re
import tomllib
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
DIR_TESTS = Path(__file__).resolve().parent
SPEC = RAIZ / "specs" / "008-ajustes-historial-etiqueta-titulo" / "spec.md"
EVIDENCIAS = (
    RAIZ
    / "specs"
    / "008-ajustes-historial-etiqueta-titulo"
    / "validacion-chrome-devtools.md"
)
CAPTURAS = RAIZ / "specs" / "008-ajustes-historial-etiqueta-titulo" / "capturas"

RF_ESPERADOS = {f"RF-{numero}" for numero in range(1, 19)}
RNF_ESPERADOS = {f"RNF-{numero}" for numero in range(1, 11)}
REQUISITOS_ESPERADOS = RF_ESPERADOS | RNF_ESPERADOS

#: Módulos de prueba creados o ampliados por la spec 008.
ARCHIVOS_SPEC_008 = (
    "test_gestion_bitacora.py",
    "test_escritura.py",
    "test_filtros.py",
    "test_estado_catalogos.py",
    "test_estado_gestion.py",
    "test_estado_limpieza_historial.py",
    "test_pulido_interfaz.py",
    "test_tema_contraste.py",
    "test_tema_tokens.py",
    "test_componentes_aislamiento.py",
    "test_tipografia_ritmo.py",
    "test_exportacion.py",
    "test_migracion.py",
    "test_persistencia.py",
    "test_datos_consulta.py",
    "test_integracion_excel.py",
    "test_trazabilidad_002.py",
    "test_trazabilidad_004.py",
    "test_trazabilidad_007.py",
    "test_trazabilidad_008.py",
)


def _p(archivo: str, *funciones: str) -> tuple[tuple[str, str], ...]:
    return tuple((archivo, funcion) for funcion in funciones)


MATRIZ: dict[str, dict[str, tuple[object, ...]]] = {
    "RF-1": {
        "pruebas": _p(
            "test_filtros.py",
            "test_etiqueta_total_visible_en_ambas_secciones",
            "test_valor_real_total_es_filtro_activo_y_no_se_confunde_con_la_tarjeta_total",
            "test_aplicar_tarjeta_zona_activa_vuelve_a_total",
            "test_restablecer_y_estado_inicial",
        )
        + _p(
            "test_pulido_interfaz.py",
            "test_kpi_reactivo_icono_y_nombre_accesible_por_es_total",
            "test_kpi_biblioteca_icono_y_nombre_accesible_por_es_total",
        )
        + _p(
            "test_estado_catalogos.py",
            "test_estado_catalogos_kpi_total_y_zona_categoria_reales",
        )
        + _p(
            "test_datos_consulta.py",
            "test_cargar_solo_ejecuta_select_y_no_escribe_ni_hace_commit",
        ),
        "verificaciones": (),
    },
    "RF-2": {
        "pruebas": _p(
            "test_filtros.py",
            "test_valor_real_total_es_filtro_activo_y_no_se_confunde_con_la_tarjeta_total",
            "test_nombre_accesible_tarjeta_total_y_valores_normales",
        )
        + _p(
            "test_pulido_interfaz.py",
            "test_kpi_reactivo_icono_y_nombre_accesible_por_es_total",
            "test_kpi_biblioteca_icono_y_nombre_accesible_por_es_total",
        )
        + _p(
            "test_estado_catalogos.py",
            "test_estado_catalogos_kpi_total_y_zona_categoria_reales",
        ),
        "verificaciones": (),
    },
    "RF-3": {
        "pruebas": _p(
            "test_filtros.py",
            "test_etiqueta_total_visible_en_ambas_secciones",
            "test_hay_filtros_activos_reactivos_criterio",
            "test_hay_filtros_activos_biblioteca_criterio",
            "test_total_de_reactivos_y_total_de_biblioteca_como_valores_de_texto_filtran",
            "test_restablecer_y_estado_inicial",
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
        "verificaciones": (),
    },
    "RF-4": {
        "pruebas": _p(
            "test_pulido_interfaz.py",
            "test_tarjeta_kpi_agrega_aria_label_solo_si_se_le_pasa",
            "test_kpi_reactivo_icono_y_nombre_accesible_por_es_total",
            "test_kpi_biblioteca_icono_y_nombre_accesible_por_es_total",
        )
        + _p(
            "test_filtros.py",
            "test_nombre_accesible_tarjeta_total_y_valores_normales",
            "test_agregados_biblioteca_vacia",
            "test_agregados_reactivos_devuelve_total_y_tres_zonas",
        )
        + _p(
            "test_estado_catalogos.py",
            "test_estado_catalogos_kpi_total_y_zona_categoria_reales",
        )
        + _p(
            "test_tema_contraste.py",
            "test_matriz_rnf2_texto_principal_y_secundario_sobre_fondos",
        ),
        "verificaciones": (),
    },
    "RF-5": {
        "pruebas": _p(
            "test_pulido_interfaz.py",
            "test_titulo_aplicacion_con_tratamiento_de_titulo_principal_en_sidebar_y_drawer",
            "test_titulo_seccion_acepta_id_elemento_sin_cambiar_su_llamada_por_defecto",
        )
        + _p(
            "test_tipografia_ritmo.py",
            "test_peso_600_solo_en_titulos_22_y_contadores_20",
        ),
        "verificaciones": (),
    },
    "RF-6": {
        "pruebas": _p(
            "test_pulido_interfaz.py",
            "test_titulo_aplicacion_con_tratamiento_de_titulo_principal_en_sidebar_y_drawer",
            "test_paginas_y_consulta_se_construyen_sin_errores",
        )
        + _p(
            "test_estado_gestion.py",
            "test_layout_integra_selector_responsable_en_sidebar_y_drawer",
            "test_layout_y_pagina_navegan_a_la_tercera_seccion_historial",
            "test_selector_responsable_es_accesible_tokenizado_y_usable_en_movil",
        ),
        "verificaciones": (),
    },
    "RF-7": {
        "pruebas": _p(
            "test_pulido_interfaz.py",
            "test_titulo_aplicacion_con_tratamiento_de_titulo_principal_en_sidebar_y_drawer",
            "test_layout_nav_incluye_catalogos_sin_contador",
        )
        + _p(
            "test_tema_contraste.py",
            "test_matriz_rnf2_texto_principal_y_secundario_sobre_fondos",
            "test_estado_activo_del_sidebar_contrasta_aa_en_ambos_modos",
        )
        + _p(
            "test_tema_tokens.py",
            "test_sin_colores_fijos_de_un_modo_en_componentes_y_paginas",
            "test_componentes_de_aplicacion_usan_variables_css_del_tema",
        )
        + _p(
            "test_componentes_aislamiento.py",
            "test_colores_solo_dentro_de_tokens_con_reserva",
            "test_reutilizables_consumen_variables_css_del_tema",
        ),
        "verificaciones": (),
    },
    "RF-8": {
        "pruebas": _p(
            "test_pulido_interfaz.py",
            "test_pagina_historial_boton_limpiar_estado_anuncio_y_titulo_con_id",
            "test_cada_vista_mantiene_un_unico_boton_primario",
            "test_paginas_barras_de_acciones_primario_unico_e_iconos",
            "test_historial_y_esqueleto_conservan_su_contrato_publico",
        )
        + _p(
            "test_estado_limpieza_historial.py",
            "test_estado_limpieza_historial_apertura_y_responsable",
        ),
        "verificaciones": (),
    },
    "RF-9": {
        "pruebas": _p(
            "test_pulido_interfaz.py",
            "test_pagina_historial_boton_limpiar_estado_anuncio_y_titulo_con_id",
            "test_paginas_ocultan_contenido_real_durante_carga_con_esqueleto",
            "test_esqueleto_patron_unico_tokenizado_y_anuncio_sr_only",
            "test_historial_y_esqueleto_conservan_su_contrato_publico",
        )
        + _p(
            "test_estado_limpieza_historial.py",
            "test_estado_limpieza_historial_apertura_y_responsable",
        ),
        "verificaciones": (),
    },
    "RF-10": {
        "pruebas": _p(
            "test_pulido_interfaz.py",
            "test_dialogo_limpiar_historial_textos_accesibles_y_foco",
            "test_dialogo_confirmacion_contenido_opcional_entre_descripcion_y_error",
            "test_dialogos_de_responsable_devuelven_foco_al_chip_si_origen_desaparece",
            "test_consulta_monta_dialogo_limpiar_historial_ligado_al_estado",
        )
        + _p(
            "test_estado_limpieza_historial.py",
            "test_estado_limpieza_historial_apertura_y_responsable",
            "test_estado_limpieza_historial_confirma_y_refleja_otras_sesiones",
        ),
        "verificaciones": (),
    },
    "RF-11": {
        "pruebas": _p(
            "test_estado_limpieza_historial.py",
            "test_estado_limpieza_historial_apertura_y_responsable",
            "test_estado_limpieza_historial_confirma_y_refleja_otras_sesiones",
        )
        + _p(
            "test_pulido_interfaz.py",
            "test_dialogo_limpiar_historial_textos_accesibles_y_foco",
        )
        + _p(
            "test_estado_gestion.py",
            "test_estado_guardia_comprueba_vigencia_del_responsable_en_tabla",
        ),
        "verificaciones": (),
    },
    "RF-12": {
        "pruebas": _p(
            "test_escritura.py",
            "test_limpiar_historial_vacia_todo_y_deja_solo_la_entrada_de_limpieza",
            "test_limpiar_historial_con_una_entrada_usa_el_singular",
            "test_limpiar_historial_no_toca_inventario_ni_responsables",
            "test_limpiar_historial_con_conteo_esperado_coincidente_procede",
            "test_segunda_limpieza_consecutiva_borra_tambien_la_entrada_anterior",
        )
        + _p(
            "test_gestion_bitacora.py",
            "test_impacto_limpieza_usa_singular_y_plural_en_espanol",
            "test_datos_entrada_limpieza_tiene_los_campos_de_rf_12",
        )
        + _p(
            "test_estado_limpieza_historial.py",
            "test_estado_limpieza_historial_confirma_y_refleja_otras_sesiones",
        ),
        "verificaciones": (),
    },
    "RF-13": {
        "pruebas": _p(
            "test_escritura.py",
            "test_bitacora_es_de_solo_anexar_en_la_api_de_escritura",
            "test_tipos_de_registro_admiten_catalogo_en_bitacora",
            "test_limpiar_historial_vacia_todo_y_deja_solo_la_entrada_de_limpieza",
        )
        + _p(
            "test_gestion_bitacora.py",
            "test_tipos_de_accion_son_una_lista_cerrada_en_espanol",
        )
        + _p(
            "test_pulido_interfaz.py",
            "test_historial_y_esqueleto_conservan_su_contrato_publico",
        ),
        "verificaciones": (),
    },
    "RF-14": {
        "pruebas": _p(
            "test_estado_limpieza_historial.py",
            "test_estado_limpieza_historial_confirma_y_refleja_otras_sesiones",
        )
        + _p(
            "test_pulido_interfaz.py",
            "test_pagina_historial_boton_limpiar_estado_anuncio_y_titulo_con_id",
        )
        + _p(
            "test_estado_gestion.py",
            "test_estado_historial_pagina_ordena_y_conserva_estado_vacio",
        ),
        "verificaciones": (),
    },
    "RF-15": {
        "pruebas": _p(
            "test_estado_limpieza_historial.py",
            "test_estado_limpieza_historial_cambio_vacio_y_error",
        )
        + _p(
            "test_escritura.py",
            "test_limpiar_historial_vacio_no_escribe_ni_genera_entrada",
        )
        + _p(
            "test_gestion_bitacora.py",
            "test_evaluar_limpieza_historial_vacio_y_negativo_es_vacio",
        )
        + _p(
            "test_pulido_interfaz.py",
            "test_pagina_historial_boton_limpiar_estado_anuncio_y_titulo_con_id",
        ),
        "verificaciones": (),
    },
    "RF-16": {
        "pruebas": _p(
            "test_gestion_bitacora.py",
            "test_evaluar_limpieza_historial_detecta_cambio_de_conteo",
            "test_evaluar_limpieza_historial_procede_sin_conteo_esperado_o_coincidente",
        )
        + _p(
            "test_escritura.py",
            "test_limpiar_historial_con_conteo_esperado_distinto_no_borra_ni_escribe",
        )
        + _p(
            "test_estado_limpieza_historial.py",
            "test_estado_limpieza_historial_cambio_vacio_y_error",
        ),
        "verificaciones": (),
    },
    "RF-17": {
        "pruebas": _p(
            "test_escritura.py",
            "test_fallo_inyectado_en_limpieza_revierte_todo",
            "test_limpiar_historial_sin_responsable_no_escribe",
        )
        + _p(
            "test_estado_limpieza_historial.py",
            "test_estado_limpieza_historial_cambio_vacio_y_error",
        )
        + _p(
            "test_pulido_interfaz.py",
            "test_dialogo_limpiar_historial_textos_accesibles_y_foco",
        ),
        "verificaciones": (),
    },
    "RF-18": {
        "pruebas": _p(
            "test_escritura.py",
            "test_limpiar_historial_no_toca_inventario_ni_responsables",
            "test_limpiar_historial_vacia_todo_y_deja_solo_la_entrada_de_limpieza",
        )
        + _p(
            "test_estado_limpieza_historial.py",
            "test_estado_limpieza_historial_confirma_y_refleja_otras_sesiones",
        )
        + _p(
            "test_exportacion.py",
            "test_exportar_historial_incluye_fecha_hora_y_resumen_completo",
            "test_exportar_historial_tras_limpiar_incluye_la_entrada_de_limpieza",
        )
        + _p(
            "test_integracion_excel.py",
            "test_integracion_excel_real_persiste_conteos_literalidad_y_reproducibilidad",
        )
        + _p(
            "test_trazabilidad_008.py",
            "test_sin_dependencias_nuevas_ni_cambios_de_esquema",
        ),
        "verificaciones": (),
    },
    "RNF-1": {
        "pruebas": _p(
            "test_trazabilidad_008.py",
            "test_sin_dependencias_nuevas_ni_cambios_de_esquema",
        )
        + _p(
            "test_trazabilidad_004.py",
            "test_sin_docker_ni_dependencias_excel_nuevas",
        ),
        "verificaciones": (
            "Sin Docker, sin dependencias nuevas (pyproject.toml intacto) y sin "
            "servicios externos; medición RNF-2 en WSL2 x86_64 como entorno "
            "equivalente documentado (no Raspberry Pi 4 física).",
        ),
    },
    "RNF-2": {
        "pruebas": _p(
            "test_estado_limpieza_historial.py",
            "test_estado_limpieza_historial_confirma_y_refleja_otras_sesiones",
        )
        + _p(
            "test_estado_gestion.py",
            "test_estado_historial_pagina_ordena_y_conserva_estado_vacio",
        )
        + _p(
            "test_filtros.py",
            "test_paginar_25_filas_por_pagina_y_resumen",
        ),
        "verificaciones": (
            "Medición T8 con 5.000 entradas en base temporal (script de "
            "validación fuera de la suite, sin navegador): _leer_historial "
            "mediana 24,7 ms; vista con carga, sincronización de estado, "
            "derivados y árbol de componentes mediana 47,2 ms (cota < 3 s); "
            "limpieza con confirmación, recarga, estado y árbol mediana 11,6 ms "
            "(cota < 500 ms); memoria pico del proceso 119,2 MB (cota 2 GB). "
            "Contingencia de paginación en SQL no necesaria. Repetición con "
            "build de producción y Chrome real vía CDP documentada en "
            "validacion-chrome-devtools.md (sección RNF-2): vista mediana "
            "166 ms, limpieza mediana 36 ms, 0 errores de consola y memoria "
            "muy inferior a 2 GB.",
        ),
    },
    "RNF-3": {
        "pruebas": _p(
            "test_pulido_interfaz.py",
            "test_pagina_historial_boton_limpiar_estado_anuncio_y_titulo_con_id",
            "test_dialogo_limpiar_historial_textos_accesibles_y_foco",
            "test_titulo_aplicacion_con_tratamiento_de_titulo_principal_en_sidebar_y_drawer",
            "test_paginas_barra_filtros_con_limpiar_habilitado_y_nombres_accesibles_unicos",
        )
        + _p(
            "test_estado_gestion.py",
            "test_selector_responsable_es_accesible_tokenizado_y_usable_en_movil",
        ),
        "verificaciones": (
            "Validación visual 375 px–1280×800 con Chrome real vía CDP "
            "documentada en validacion-chrome-devtools.md con las claves "
            "E-AJT-01 a E-AJT-08 y sus capturas.",
        ),
    },
    "RNF-4": {
        "pruebas": _p(
            "test_tema_contraste.py",
            "test_matriz_rnf2_texto_principal_y_secundario_sobre_fondos",
            "test_estado_activo_del_sidebar_contrasta_aa_en_ambos_modos",
        )
        + _p(
            "test_tema_tokens.py",
            "test_sin_colores_fijos_de_un_modo_en_componentes_y_paginas",
            "test_componentes_de_aplicacion_usan_variables_css_del_tema",
        )
        + _p(
            "test_componentes_aislamiento.py",
            "test_colores_solo_dentro_de_tokens_con_reserva",
        )
        + _p(
            "test_pulido_interfaz.py",
            "test_dialogo_limpiar_historial_textos_accesibles_y_foco",
            "test_tarjeta_kpi_agrega_aria_label_solo_si_se_le_pasa",
            "test_pagina_historial_boton_limpiar_estado_anuncio_y_titulo_con_id",
            "test_dialogos_de_responsable_devuelven_foco_al_chip_si_origen_desaparece",
        ),
        "verificaciones": (
            "Verificación WCAG AA, foco y nombres accesibles en navegador "
            "documentada en validacion-chrome-devtools.md (E-AJT-04, E-AJT-05, "
            "E-AJT-06 y E-AJT-07).",
        ),
    },
    "RNF-5": {
        "pruebas": _p(
            "test_gestion_bitacora.py",
            "test_impacto_limpieza_usa_singular_y_plural_en_espanol",
            "test_tipos_de_accion_son_una_lista_cerrada_en_espanol",
        )
        + _p(
            "test_datos_consulta.py",
            "test_mensajes_de_error_son_en_espanol_y_sin_detalles_tecnicos",
        )
        + _p(
            "test_pulido_interfaz.py",
            "test_dialogo_limpiar_historial_textos_accesibles_y_foco",
            "test_pagina_historial_boton_limpiar_estado_anuncio_y_titulo_con_id",
        )
        + _p(
            "test_estado_limpieza_historial.py",
            "test_estado_limpieza_historial_confirma_y_refleja_otras_sesiones",
            "test_estado_limpieza_historial_cambio_vacio_y_error",
        ),
        "verificaciones": (),
    },
    "RNF-6": {
        "pruebas": _p(
            "test_gestion_bitacora.py",
            "test_modulo_es_puro_sin_reloj_ni_dependencias_de_bd_ui",
            "test_mensaje_limpieza_historial_usa_singular_y_plural",
            "test_puede_limpiar_historial_exige_carga_y_entradas",
        )
        + _p(
            "test_estado_limpieza_historial.py",
            "test_estado_define_campos_derivados_y_eventos_de_limpieza_historial",
        )
        + _p(
            "test_estado_gestion.py",
            "test_estado_define_campos_eventos_y_lectura_de_historial",
        )
        + _p(
            "test_componentes_aislamiento.py",
            "test_ningun_componente_importa_modulos_del_inventario",
        )
        + _p(
            "test_trazabilidad_008.py",
            "test_matriz_rf_rnf_completa_sin_faltantes_ni_sobrantes",
            "test_pruebas_referenciadas_existen_en_archivos_de_test",
        ),
        "verificaciones": (),
    },
    "RNF-7": {
        "pruebas": _p(
            "test_trazabilidad_002.py",
            "test_matriz_rf_rnf_completa_sin_faltantes_ni_sobrantes",
        )
        + _p(
            "test_trazabilidad_004.py",
            "test_matriz_rf_rnf_completa_sin_faltantes_ni_sobrantes",
        )
        + _p(
            "test_trazabilidad_007.py",
            "test_matriz_rf_rnf_completa_sin_faltantes_ni_sobrantes",
        )
        + _p(
            "test_trazabilidad_008.py",
            "test_matriz_rf_rnf_completa_sin_faltantes_ni_sobrantes",
            "test_archivos_de_prueba_de_la_spec_008_referenciados",
        )
        + _p(
            "test_gestion_bitacora.py",
            "test_tipos_de_accion_son_una_lista_cerrada_en_espanol",
        )
        + _p(
            "test_escritura.py",
            "test_bitacora_es_de_solo_anexar_en_la_api_de_escritura",
            "test_tipos_de_registro_admiten_catalogo_en_bitacora",
        )
        + _p(
            "test_pulido_interfaz.py",
            "test_cada_vista_mantiene_un_unico_boton_primario",
            "test_paginas_barras_de_acciones_primario_unico_e_iconos",
        ),
        "verificaciones": (
            "Adaptaciones estructurales documentadas en RNF-7: "
            "test_catalogo_componentes.py::test_dialogos_de_gestion_no_anidan_modal_propio "
            "(contador de dialogo_confirmacion( de 3 a 4) y "
            "test_pulido_interfaz.py::test_dialogos_de_responsable_devuelven_foco_al_chip_si_origen_desaparece "
            "(contador de foco_respaldo= de 2 a 3), por el diálogo de limpieza y su respaldo de foco.",
        ),
    },
    "RNF-8": {
        "pruebas": _p(
            "test_escritura.py",
            "test_fallo_inyectado_en_limpieza_revierte_todo",
            "test_limpiar_historial_vacia_todo_y_deja_solo_la_entrada_de_limpieza",
            "test_limpiar_historial_no_toca_inventario_ni_responsables",
        )
        + _p(
            "test_migracion.py",
            "test_esquema_007_no_anade_tablas_ni_columnas",
        )
        + _p(
            "test_persistencia.py",
            "test_hash_archivo_calcula_sha256_sin_modificar_el_archivo",
        )
        + _p(
            "test_trazabilidad_008.py",
            "test_sin_dependencias_nuevas_ni_cambios_de_esquema",
        ),
        "verificaciones": (
            "Huellas SHA-256 verificadas intactas tras T8: BD real "
            "f4aa23a67f90ea546b0c8a7e8b30a62bcf81f6dae7ff0bd48e1ef9612b4253e9 y "
            "Excel original "
            "1618286eff75a6b585524dc86a038c9cb01d154900317fa912dca78cf8f12c39; "
            "pruebas sobre bases temporales; sin WAL/SHM, data/.dev ni "
            "temporales residuales.",
        ),
    },
    "RNF-9": {
        "pruebas": _p(
            "test_pulido_interfaz.py",
            "test_paginas_y_consulta_se_construyen_sin_errores",
            "test_titulo_aplicacion_con_tratamiento_de_titulo_principal_en_sidebar_y_drawer",
            "test_pagina_historial_boton_limpiar_estado_anuncio_y_titulo_con_id",
            "test_dialogo_limpiar_historial_textos_accesibles_y_foco",
            "test_consulta_monta_dialogo_limpiar_historial_ligado_al_estado",
        )
        + _p(
            "test_estado_limpieza_historial.py",
            "test_estado_limpieza_historial_confirma_y_refleja_otras_sesiones",
        ),
        "verificaciones": (
            "Validación con Chrome real vía CDP (escritorio 1280×800 y móvil "
            "375 px, claro y oscuro, 0 errores JavaScript, sin desplazamiento "
            "horizontal) documentada en validacion-chrome-devtools.md con las "
            "claves E-AJT-01 a E-AJT-08 y capturas en capturas/.",
        ),
    },
    "RNF-10": {
        "pruebas": _p(
            "test_trazabilidad_004.py",
            "test_sin_campos_sensibles_en_modelos_ni_estado",
        )
        + _p(
            "test_trazabilidad_007.py",
            "test_sin_datos_sensibles_en_archivos_nuevos",
        )
        + _p(
            "test_trazabilidad_008.py",
            "test_sin_datos_sensibles_en_archivos_de_la_spec_008",
        ),
        "verificaciones": (),
    },
}


def _pruebas_de(requisito: str) -> tuple[tuple[str, str], ...]:
    return MATRIZ[requisito]["pruebas"]  # type: ignore[return-value]


def _verificaciones_de(requisito: str) -> tuple[str, ...]:
    return MATRIZ[requisito]["verificaciones"]  # type: ignore[return-value]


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
        "RF declarados en la spec difieren de 1..18: "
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

    sin_prueba = [
        requisito for requisito in sorted(RF_ESPERADOS) if not _pruebas_de(requisito)
    ]
    assert not sin_prueba, f"RF sin prueba explícita: {sin_prueba}"

    sin_respaldo = [
        requisito
        for requisito in sorted(REQUISITOS_ESPERADOS)
        if not _pruebas_de(requisito) and not _verificaciones_de(requisito)
    ]
    assert not sin_respaldo, (
        f"Requisitos sin prueba ni verificación: {sin_respaldo}"
    )


def test_archivos_de_prueba_de_la_spec_008_referenciados() -> None:
    referenciados = {
        archivo
        for requisito in REQUISITOS_ESPERADOS
        for archivo, _funcion in _pruebas_de(requisito)
    }
    huerfanos = [
        archivo for archivo in ARCHIVOS_SPEC_008 if archivo not in referenciados
    ]
    assert not huerfanos, (
        f"Archivos de prueba de la spec 008 sin referencia: {huerfanos}"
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


def test_verificaciones_incluyen_rendimiento_y_validacion_cdp_documentada() -> None:
    rendimiento = " ".join(_verificaciones_de("RNF-2"))
    assert "5.000 entradas" in rendimiento
    assert "500 ms" in rendimiento
    assert "3 s" in rendimiento
    assert "2 GB" in rendimiento

    cdp = " ".join(_verificaciones_de("RNF-9"))
    assert "CDP" in cdp
    assert "E-AJT" in cdp


def test_evidencia_cdp_documentada_y_capturas_existen() -> None:
    assert EVIDENCIAS.is_file(), f"Falta la evidencia visual: {EVIDENCIAS}"
    texto = EVIDENCIAS.read_text(encoding="utf-8")
    assert re.search(r"^###\s+E-AJT-\d+\b", texto, re.MULTILINE), (
        "La evidencia visual debe documentar claves E-AJT-* con '### E-AJT-*'"
    )
    for numero in range(1, 9):
        assert re.search(
            rf"^###\s+E-AJT-{numero:02d}\b", texto, re.MULTILINE
        ), f"Falta la clave ### E-AJT-{numero:02d} en la evidencia"

    assert CAPTURAS.is_dir(), f"Falta la carpeta de capturas: {CAPTURAS}"
    archivos = sorted(CAPTURAS.glob("E-AJT-*.png"))
    assert archivos, f"No hay capturas E-AJT-* en {CAPTURAS}"

    referenciadas = set(re.findall(r"E-AJT-[0-9A-Za-z-]+\.png", texto))
    assert referenciadas, "La evidencia no referencia ninguna captura E-AJT-*.png"
    faltan = sorted(
        nombre
        for nombre in referenciadas
        if not (CAPTURAS / nombre).is_file()
    )
    assert not faltan, f"Capturas referenciadas inexistentes: {faltan}"

    nombres_png = {ruta.name for ruta in archivos}
    huerfanas = sorted(nombres_png - referenciadas)
    assert not huerfanas, f"Capturas E-AJT sin referencia en la evidencia: {huerfanas}"

    # Sin capturas duplicadas byte a byte: una sola por escena real.
    hashes: dict[str, list[str]] = {}
    for ruta in archivos:
        huella = hashlib.sha256(ruta.read_bytes()).hexdigest()
        hashes.setdefault(huella, []).append(ruta.name)
    duplicadas = [grupo for grupo in hashes.values() if len(grupo) > 1]
    assert not duplicadas, f"Capturas duplicadas byte a byte: {duplicadas}"


def test_sin_dependencias_nuevas_ni_cambios_de_esquema() -> None:
    contenido_pyproject = (RAIZ / "pyproject.toml").read_text(encoding="utf-8")
    assert "docker" not in contenido_pyproject.lower()
    datos = tomllib.loads(contenido_pyproject)
    assert datos["project"]["dependencies"] == [
        "openpyxl>=3.1.5",
        "pandas>=3.1.2",
        "reflex>=0.12.0",
        "sqlalchemy>=2.0",
    ]
    assert datos["dependency-groups"]["dev"] == ["pytest>=9.2.0"]

    modelos = (RAIZ / "inventario_ibe" / "models.py").read_text(encoding="utf-8")
    tablas = set(re.findall(r'__tablename__\s*=\s*"([^"]+)"', modelos))
    assert tablas == {
        "reactivo",
        "material_bibliografico",
        "historial_cambio",
        "responsable",
    }

    arbol = ast.parse(modelos, filename="models.py")
    columnas: dict[str, set[str]] = {}
    for nodo in arbol.body:
        if not isinstance(nodo, ast.ClassDef):
            continue
        nombre_tabla = next(
            (
                sub.value.value
                for sub in nodo.body
                if isinstance(sub, ast.Assign)
                and any(
                    isinstance(destino, ast.Name)
                    and destino.id == "__tablename__"
                    for destino in sub.targets
                )
                and isinstance(sub.value, ast.Constant)
            ),
            None,
        )
        if nombre_tabla is None:
            continue
        nombres_columnas = {
            sub.target.id
            for sub in nodo.body
            if isinstance(sub, ast.AnnAssign)
            and isinstance(sub.target, ast.Name)
        }
        columnas[nombre_tabla] = nombres_columnas

    assert columnas["reactivo"] == {
        "id",
        "zona",
        "ubicacion",
        "categoria",
        "nombre",
        "marca",
        "formula",
        "etiqueta",
        "estado_fisico",
        "cantidad",
        "unidad",
        "concentracion_valor",
        "concentracion_unidad",
        "recipiente",
        "observaciones",
        "nro_envases",
        "nfpa_salud",
        "nfpa_inflamabilidad",
        "nfpa_reactividad",
        "nfpa_especifico",
        "stock_minimo",
    }
    assert columnas["material_bibliografico"] == {
        "id",
        "titulo",
        "autor",
        "categoria",
        "codigo",
        "estado_prestamo",
    }
    assert columnas["historial_cambio"] == {
        "id",
        "fecha_hora",
        "responsable",
        "tipo_accion",
        "tipo_registro",
        "nombre_registro",
        "impacto",
    }
    assert columnas["responsable"] == {"id", "nombre"}


def test_sin_datos_sensibles_en_archivos_de_la_spec_008() -> None:
    prohibidos = ("password", "contraseña", "token", "secret", "api_key")
    archivos = (
        RAIZ / "inventario_ibe" / "gestion" / "bitacora.py",
        RAIZ / "inventario_ibe" / "components" / "dialogos_gestion.py",
        RAIZ / "inventario_ibe" / "paginas" / "historial.py",
        DIR_TESTS / "test_estado_limpieza_historial.py",
    )
    for ruta in archivos:
        fuente = ruta.read_text(encoding="utf-8").lower()
        for prohibido in prohibidos:
            assert prohibido not in fuente, f"{prohibido!r} aparece en {ruta.name}"


def test_esta_prueba_no_importa_reflex_ni_codigo_de_aplicacion() -> None:
    permitidos = {"__future__", "ast", "hashlib", "pathlib", "re", "tomllib"}
    ruta = Path(__file__).resolve()
    arbol = ast.parse(ruta.read_text(encoding="utf-8"), filename=str(ruta))
    for nodo in ast.walk(arbol):
        if isinstance(nodo, ast.Import):
            for alias in nodo.names:
                raiz = alias.name.split(".", 1)[0]
                assert raiz in permitidos, (
                    f"Import no permitido en test_trazabilidad_008.py: {alias.name}"
                )
        elif isinstance(nodo, ast.ImportFrom):
            assert nodo.level == 0, "No se permiten imports relativos"
            raiz = (nodo.module or "").split(".", 1)[0]
            assert raiz in permitidos, (
                f"Import no permitido en test_trazabilidad_008.py: {nodo.module}"
            )
