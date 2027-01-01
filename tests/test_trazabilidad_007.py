"""Matriz verificable de trazabilidad de la Spec 007 (RF-1…RF-32, RNF-1…RNF-10).

Prueba estática: lee la spec, los archivos de test y la evidencia prevista de
Chrome DevTools sin importar `reflex` ni código de la aplicación. La evidencia
visual `E-CAT-*` la generará T10; mientras no exista se declara como pendiente
sin fijar claves concretas.
"""

from __future__ import annotations

import ast
import re
import tomllib
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
DIR_TESTS = Path(__file__).resolve().parent
SPEC = RAIZ / "specs" / "007-gestion-catalogos-y-responsables" / "spec.md"
EVIDENCIAS = (
    RAIZ
    / "specs"
    / "007-gestion-catalogos-y-responsables"
    / "validacion-chrome-devtools.md"
)
CAPTURAS = RAIZ / "specs" / "007-gestion-catalogos-y-responsables" / "capturas"

RF_ESPERADOS = {f"RF-{numero}" for numero in range(1, 33)}
RNF_ESPERADOS = {f"RNF-{numero}" for numero in range(1, 11)}
REQUISITOS_ESPERADOS = RF_ESPERADOS | RNF_ESPERADOS

#: Claves de evidencia visual documentadas por T10, T13 y la corrección E-CAT-17.
CLAVES_E_CAT = {f"E-CAT-{numero:02d}" for numero in range(1, 18)}

#: Módulos de prueba creados o ampliados por la spec 007.
ARCHIVOS_SPEC_007 = (
    "test_gestion_catalogos.py",
    "test_gestion_responsables.py",
    "test_gestion_bitacora.py",
    "test_gestion_validacion.py",
    "test_importacion.py",
    "test_exportacion.py",
    "test_escritura.py",
    "test_migracion.py",
    "test_gestion_alertas.py",
    "test_filtros.py",
    "test_estado_recarga.py",
    "test_estado_gestion.py",
    "test_estado_catalogos.py",
    "test_catalogo_componentes.py",
    "test_componentes_aislamiento.py",
    "test_perfil_responsable.py",
    "test_pulido_interfaz.py",
    "test_trazabilidad_002.py",
    "test_trazabilidad_004.py",
    "test_trazabilidad_007.py",
)


def _p(archivo: str, *funciones: str) -> tuple[tuple[str, str], ...]:
    return tuple((archivo, funcion) for funcion in funciones)


MATRIZ: dict[str, dict[str, tuple[object, ...]]] = {
    "RF-1": {
        "pruebas": _p(
            "test_estado_catalogos.py",
            "test_estado_catalogos_carga_navegacion_y_unidades",
        )
        + _p(
            "test_pulido_interfaz.py",
            "test_layout_nav_incluye_catalogos_sin_contador",
            "test_consulta_integra_catalogos_y_dialogos_de_gestion_en_raiz",
        )
        + _p(
            "test_catalogo_componentes.py",
            "test_pagina_catalogos_integra_seccion_esqueleto_y_handlers",
            "test_navegacion_de_secciones_comparte_estilo_activo_con_catalogos",
        )
        + _p(
            "test_pulido_interfaz.py",
            "test_sidebar_estado_activo_compartido_en_claro_y_oscuro_sin_reglas_de_seccion",
        ),
        "evidencias": ("E-CAT-15",),
    },
    "RF-2": {
        "pruebas": _p(
            "test_gestion_catalogos.py",
            "test_ocho_catalogos_en_orden_fijo_con_metadatos_completos",
            "test_clases_y_valores_suman_variantes_con_representativa_mas_frecuente",
            "test_valores_catalogo_en_orden_alfabetico_spec_002",
        )
        + _p(
            "test_catalogo_componentes.py",
            "test_claves_de_catalogo_en_orden_fijo_de_la_spec",
            "test_conteo_de_registros_con_singular_y_plural",
            "test_seccion_catalogos_muestra_conteo_vacio_error_y_reintentar",
            "test_seccion_catalogos_pestanas_ocho_en_orden_fijo_y_solo_panel_activo",
            "test_seccion_catalogos_pestanas_accesibles_y_responsive",
            "test_seccion_catalogos_fila_compacta_horizontal_con_renombrar_discreto",
            "test_pestanas_usan_estado_local_y_conservan_pestana_por_defecto",
            "test_pestana_activa_no_se_controla_ni_se_remonta_al_actualizar_catalogos",
        )
        + _p(
            "test_estado_catalogos.py",
            "test_estado_catalogos_carga_navegacion_y_unidades",
            "test_estado_catalogos_vacio",
        ),
        "evidencias": ("E-CAT-11", "E-CAT-17"),
    },
    "RF-3": {
        "pruebas": _p(
            "test_gestion_catalogos.py",
            "test_cada_catalogo_es_independiente_en_identidad_y_conteo",
            "test_renombrar_no_considera_duplicado_un_valor_de_otro_catalogo",
        )
        + _p(
            "test_escritura.py",
            "test_renombrar_catalogo_es_independiente_entre_los_ocho_catalogos",
        )
        + _p(
            "test_estado_catalogos.py",
            "test_estado_catalogos_renombrado_filtros_e_independencia",
        ),
        "evidencias": (),
    },
    "RF-4": {
        "pruebas": _p(
            "test_catalogo_componentes.py",
            "test_catalogo_no_ofrece_accion_de_eliminar_valores",
            "test_seccion_catalogos_renderiza_valor_vacio_y_sin_eliminar",
        )
        + _p(
            "test_escritura.py",
            "test_renombrar_catalogo_no_vacia_campos_ni_toca_otros_registros",
        )
        + _p(
            "test_migracion.py",
            "test_esquema_007_no_anade_tablas_ni_columnas",
        )
        + _p(
            "test_estado_catalogos.py",
            "test_estado_catalogos_refresco_tras_escrituras",
        ),
        "evidencias": (),
    },
    "RF-5": {
        "pruebas": _p(
            "test_estado_catalogos.py",
            "test_estado_catalogos_vacio",
            "test_estado_catalogos_error_y_reintentar",
        )
        + _p(
            "test_catalogo_componentes.py",
            "test_textos_de_catalogo_en_espanol_y_reintentar",
            "test_seccion_catalogos_muestra_conteo_vacio_error_y_reintentar",
        )
        + _p(
            "test_pulido_interfaz.py",
            "test_esqueleto_catalogos_coherente_y_sin_salto",
            "test_pagina_catalogos_monta_seccion_con_estados_y_handlers",
        )
        + _p(
            "test_catalogo_componentes.py",
            "test_seccion_catalogos_pestanas_ocho_en_orden_fijo_y_solo_panel_activo",
        ),
        "evidencias": ("E-CAT-11", "E-CAT-12"),
    },
    "RF-6": {
        "pruebas": _p(
            "test_estado_catalogos.py",
            "test_estado_catalogos_refresco_tras_escrituras",
        )
        + _p(
            "test_estado_recarga.py",
            "test_cargar_inventario_recarga_ambas_secciones_tras_cambiar_bd",
        ),
        "evidencias": (),
    },
    "RF-7": {
        "pruebas": _p(
            "test_catalogo_componentes.py",
            "test_etiqueta_de_renombrar_nombra_valor_y_catalogo",
            "test_seccion_catalogos_renombrar_con_aria_label_unico",
            "test_catalogo_no_ofrece_accion_de_eliminar_valores",
        )
        + _p(
            "test_catalogo_componentes.py",
            "test_seccion_catalogos_fila_compacta_horizontal_con_renombrar_discreto",
        )
        + _p(
            "test_estado_catalogos.py",
            "test_estado_catalogos_renombrado_y_bitacora",
            "test_estado_catalogos_rechazos_y_guardias",
        ),
        "evidencias": ("E-CAT-11",),
    },
    "RF-8": {
        "pruebas": _p(
            "test_catalogo_componentes.py",
            "test_dialogo_renombrar_catalogo_muestra_catalogo_valor_conteo_y_campo",
            "test_textos_de_dialogos_de_gestion_en_espanol",
            "test_registros_afectados_con_singular_y_plural",
        )
        + _p(
            "test_estado_catalogos.py",
            "test_estado_catalogos_renombrado_y_bitacora",
        )
        + _p(
            "test_pulido_interfaz.py",
            "test_dialogos_de_gestion_sobre_base_con_foco_y_movil",
            "test_dialogo_confirmacion_contenido_opcional_entre_descripcion_y_error",
        ),
        "evidencias": (),
    },
    "RF-9": {
        "pruebas": _p(
            "test_gestion_catalogos.py",
            "test_evaluar_renombrado_inexistente_rechaza_sin_afectados",
            "test_evaluar_renombrado_rechaza_valor_nuevo_vacio",
            "test_evaluar_renombrado_rechaza_destino_ya_existente_en_mismo_catalogo",
            "test_evaluar_renombrado_no_confunde_tildes_con_duplicado",
            "test_evaluar_renombrado_correccion_de_grafia_reasigna_y_actualiza",
            "test_evaluar_renombrado_misma_grafia_representativa_es_sin_cambio",
            "test_evaluar_renombrado_valor_nuevo_normaliza_y_afecta_toda_la_clase",
        )
        + _p(
            "test_escritura.py",
            "test_renombrar_catalogo_rechaza_duplicado_en_mismo_catalogo_sin_escribir",
            "test_renombrar_catalogo_correccion_de_grafia_reasigna_y_bitacora",
            "test_renombrar_catalogo_a_misma_grafia_representativa_es_sin_cambio",
            "test_renombrar_catalogo_rechaza_valor_vacio_y_catalogo_desconocido",
        )
        + _p(
            "test_estado_catalogos.py",
            "test_estado_catalogos_renombrado_y_bitacora",
            "test_estado_catalogos_rechazos_y_guardias",
        ),
        "evidencias": (),
    },
    "RF-10": {
        "pruebas": _p(
            "test_gestion_catalogos.py",
            "test_evaluar_renombrado_rechaza_destino_puro_con_concentracion_numerica",
            "test_evaluar_renombrado_a_puro_sin_concentracion_numerica_permite",
            "test_evaluar_renombrado_a_puro_singular_en_mensaje",
            "test_ciclo_inverso_de_puro_se_rechaza_al_volver_a_puro",
            "test_evaluar_renombrado_puro_solo_aplica_a_catalogos_de_unidad",
        )
        + _p(
            "test_escritura.py",
            "test_renombrar_unidad_a_puro_con_concentracion_numerica_rechaza",
            "test_ciclo_inverso_de_puro_se_rechaza_en_escritura",
        )
        + _p(
            "test_estado_catalogos.py",
            "test_estado_catalogos_rechazos_y_guardias",
        ),
        "evidencias": (),
    },
    "RF-11": {
        "pruebas": _p(
            "test_escritura.py",
            "test_renombrar_valor_catalogo_actualiza_solo_el_campo_y_bitacora_rf_12",
            "test_renombrar_categoria_biblioteca_actualiza_entidad_y_bitacora",
            "test_renombrar_unidad_no_convierte_ni_toca_envases_ni_stock",
            "test_fallo_inyectado_en_renombrado_revierte_registros_y_bitacora",
        ),
        "evidencias": (),
    },
    "RF-12": {
        "pruebas": _p(
            "test_gestion_bitacora.py",
            "test_impacto_catalogo_incluye_grafias_y_entidad_singular_o_plural",
            "test_datos_entrada_catalogo_tiene_los_campos_de_rf_12",
        )
        + _p(
            "test_escritura.py",
            "test_renombrar_valor_catalogo_actualiza_solo_el_campo_y_bitacora_rf_12",
            "test_renombrar_categoria_biblioteca_actualiza_entidad_y_bitacora",
            "test_tipos_de_registro_admiten_catalogo_en_bitacora",
        )
        + _p(
            "test_estado_catalogos.py",
            "test_estado_catalogos_renombrado_y_bitacora",
            "test_estado_catalogos_rechazos_y_guardias",
        ),
        "evidencias": (),
    },
    "RF-13": {
        "pruebas": _p(
            "test_gestion_catalogos.py",
            "test_evaluar_renombrado_inexistente_rechaza_sin_afectados",
        )
        + _p(
            "test_escritura.py",
            "test_renombrar_catalogo_inexistente_rechaza_sin_escribir",
        )
        + _p(
            "test_estado_catalogos.py",
            "test_estado_catalogos_rechazos_y_guardias",
        ),
        "evidencias": (),
    },
    "RF-14": {
        "pruebas": _p(
            "test_escritura.py",
            "test_renombrar_catalogo_no_vacia_campos_ni_toca_otros_registros",
        )
        + _p(
            "test_estado_catalogos.py",
            "test_estado_catalogos_refresco_tras_escrituras",
        ),
        "evidencias": (),
    },
    "RF-15": {
        "pruebas": _p(
            "test_filtros.py",
            "test_actualizar_filtros_tras_renombrado_zona_actualiza_y_conserva",
            "test_actualizar_filtros_tras_renombrado_ubicacion_no_toca_zona",
            "test_actualizar_filtros_tras_renombrado_categoria_biblioteca",
            "test_actualizar_filtros_tras_renombrado_respeta_catalogo_tildes_y_otros",
            "test_actualizar_filtros_tras_renombrado_restablece_si_desaparece",
            "test_validar_filtros_vigentes_restablece_valores_inexistentes",
        )
        + _p(
            "test_estado_catalogos.py",
            "test_estado_catalogos_renombrado_filtros_e_independencia",
            "test_estado_catalogos_renombrado_y_bitacora",
            "test_estado_catalogos_valida_filtros_obsoletos_tras_recargar",
        ),
        "evidencias": (),
    },
    "RF-16": {
        "pruebas": _p(
            "test_estado_catalogos.py",
            "test_estado_catalogos_rechazos_y_guardias",
            "test_estado_catalogos_vigencia_responsable_en_escrituras",
        ),
        "evidencias": (),
    },
    "RF-17": {
        "pruebas": _p(
            "test_gestion_catalogos.py",
            "test_resolver_valor_devuelve_nuevo_normalizado_sin_duplicar",
            "test_resolver_valor_usa_el_existente_sin_distinguir_mayusculas",
        )
        + _p(
            "test_gestion_validacion.py",
            "test_unidades_abiertas_se_aceptan_sin_lista_cerrada",
        )
        + _p(
            "test_estado_catalogos.py",
            "test_estado_catalogos_carga_navegacion_y_unidades",
            "test_estado_catalogos_refresco_tras_escrituras",
        )
        + _p(
            "test_estado_gestion.py",
            "test_estado_formularios_flujo_completo_en_bd_temporal",
        )
        + _p(
            "test_pulido_interfaz.py",
            "test_formulario_unidades_son_extensibles_con_sin_unidad",
        ),
        "evidencias": (),
    },
    "RF-18": {
        "pruebas": _p(
            "test_filtros.py",
            "test_opciones_ubicacion_agrupadas_por_zona_y_ordenadas",
            "test_opciones_ubicacion_etiqueta_meson_coincidente",
            "test_opciones_ubicacion_etiqueta_coincidencia_otras_zonas_y_tildes",
            "test_opciones_ubicacion_ubicacion_repetida_en_dos_zonas",
            "test_opciones_ubicacion_ignora_ausentes_y_no_depende_de_filtros",
            "test_seleccionar_ubicacion_cambia_zona_y_meson",
            "test_filtrar_reactivos_y_tarjetas_distinguen_zonas_con_y_sin_tilde",
            "test_agregados_biblioteca_y_tarjetas_distinguen_categorias_con_y_sin_tilde",
        )
        + _p(
            "test_gestion_catalogos.py",
            "test_zonas_canonicas_por_identidad_sin_plegar_tildes",
            "test_etiqueta_ubicacion_aplica_meson_solo_a_la_zona_canonica",
        )
        + _p(
            "test_estado_catalogos.py",
            "test_estado_catalogos_renombrado_filtros_e_independencia",
            "test_estado_catalogos_tildes_en_kpi_y_filtros",
        ),
        "evidencias": (),
    },
    "RF-19": {
        "pruebas": _p(
            "test_filtros.py",
            "test_agregados_reactivos_solo_incluye_zonas_presentes",
            "test_agregados_reactivos_orden_canonico_zonas_nuevas_y_tildes",
            "test_agregados_reactivos_no_dependen_de_filtros",
            "test_filtrar_reactivos_y_tarjetas_distinguen_zonas_con_y_sin_tilde",
        )
        + _p(
            "test_estado_recarga.py",
            "test_cargar_inventario_recarga_ambas_secciones_tras_cambiar_bd",
        )
        + _p(
            "test_estado_catalogos.py",
            "test_estado_catalogos_refresco_tras_escrituras",
            "test_estado_catalogos_renombrado_y_bitacora",
            "test_estado_catalogos_tildes_en_kpi_y_filtros",
        ),
        "evidencias": (),
    },
    "RF-20": {
        "pruebas": _p(
            "test_gestion_validacion.py",
            "test_unidades_abiertas_se_aceptan_sin_lista_cerrada",
            "test_unidad_ausente_o_solo_espacios_es_valida",
        )
        + _p(
            "test_gestion_catalogos.py",
            "test_opciones_catalogo_usa_la_grafia_representativa_mas_frecuente",
            "test_resolver_valor_devuelve_nuevo_normalizado_sin_duplicar",
        )
        + _p(
            "test_estado_catalogos.py",
            "test_estado_catalogos_carga_navegacion_y_unidades",
        )
        + _p(
            "test_pulido_interfaz.py",
            "test_formulario_unidades_son_extensibles_con_sin_unidad",
        ),
        "evidencias": (),
    },
    "RF-21": {
        "pruebas": _p(
            "test_gestion_validacion.py",
            "test_unidades_abiertas_se_aceptan_sin_lista_cerrada",
            "test_unidad_ausente_o_solo_espacios_es_valida",
            "test_unidad_no_texto_se_rechaza",
            "test_validar_unidad_acepta_texto_abierto_normalizado",
            "test_validar_unidad_ausente_es_valida",
            "test_validar_unidad_rechaza_no_texto",
            "test_concentracion_puro_se_permite_sin_valor_pero_no_con_valor",
            "test_unidad_de_cantidad_puro_no_tiene_regla_especial",
        ),
        "evidencias": (),
    },
    "RF-22": {
        "pruebas": _p(
            "test_escritura.py",
            "test_renombrar_unidad_no_convierte_ni_toca_envases_ni_stock",
            "test_renombrar_catalogo_es_independiente_entre_los_ocho_catalogos",
        )
        + _p(
            "test_gestion_consumo.py",
            "test_aplicar_descuento_resta_exacta_sin_artefactos_de_coma_flotante",
        )
        + _p(
            "test_exportacion.py",
            "test_exportar_e_importar_unidades_abiertas_y_ausentes_sin_conversion",
        )
        + _p(
            "test_estado_catalogos.py",
            "test_estado_catalogos_renombrado_filtros_e_independencia",
        ),
        "evidencias": (),
    },
    "RF-23": {
        "pruebas": _p(
            "test_gestion_catalogos.py",
            "test_es_puro_unidad_sin_distinguir_mayusculas_ni_espacios",
            "test_es_puro_unidad_falso_para_otros_textos",
            "test_evaluar_renombrado_rechaza_destino_puro_con_concentracion_numerica",
            "test_ciclo_inverso_de_puro_se_rechaza_al_volver_a_puro",
        )
        + _p(
            "test_gestion_validacion.py",
            "test_concentracion_puro_se_permite_sin_valor_pero_no_con_valor",
            "test_unidad_de_cantidad_puro_no_tiene_regla_especial",
        )
        + _p(
            "test_escritura.py",
            "test_ciclo_inverso_de_puro_se_rechaza_en_escritura",
        )
        + _p(
            "test_catalogo_componentes.py",
            "test_catalogo_no_ofrece_accion_de_eliminar_valores",
        )
        + _p(
            "test_estado_catalogos.py",
            "test_estado_catalogos_refresco_tras_escrituras",
        ),
        "evidencias": (),
    },
    "RF-24": {
        "pruebas": _p(
            "test_importacion.py",
            "test_leer_lote_acepta_unidades_abiertas_normalizadas_y_vacias_como_ausentes",
            "test_leer_lote_convierte_valores_validos_en_texto_segun_gramatica_y_puro",
            "test_leer_lote_conserva_no_conformes_en_observaciones_con_etiquetas_y_orden_estable",
            "test_reimportar_archivo_exportado_por_vista_es_roundtrip",
        )
        + _p(
            "test_exportacion.py",
            "test_exportar_e_importar_unidades_abiertas_y_ausentes_sin_conversion",
        ),
        "evidencias": (),
    },
    "RF-25": {
        "pruebas": _p(
            "test_estado_catalogos.py",
            "test_estado_catalogos_carga_navegacion_y_unidades",
            "test_estado_catalogos_refresco_tras_escrituras",
        )
        + _p(
            "test_importacion.py",
            "test_leer_lote_acepta_unidades_abiertas_normalizadas_y_vacias_como_ausentes",
        )
        + _p(
            "test_excel.py",
            "test_libro_real_resuelve_hojas_y_cabeceras",
        )
        + _p(
            "test_integracion_excel.py",
            "test_integracion_excel_real_persiste_conteos_literalidad_y_reproducibilidad",
        ),
        "evidencias": (),
    },
    "RF-26": {
        "pruebas": _p(
            "test_filtros.py",
            "test_hay_filtros_activos_reactivos_criterio",
            "test_hay_filtros_activos_biblioteca_criterio",
            "test_restablecer_y_estado_inicial",
            "test_etiqueta_total_visible_en_ambas_secciones",
            "test_valor_real_total_es_filtro_activo_y_no_se_confunde_con_la_tarjeta_total",
        )
        + _p(
            "test_estado_catalogos.py",
            "test_estado_catalogos_hay_filtros",
            "test_estado_catalogos_kpi_total_y_zona_categoria_reales",
        )
        + _p(
            "test_pulido_interfaz.py",
            "test_boton_limpiar_filtros_con_habilitado_y_etiqueta_accesible",
            "test_paginas_barra_filtros_con_limpiar_habilitado_y_nombres_accesibles_unicos",
        )
        + _p(
            "test_gestion_alertas.py",
            "test_filtro_solo_stock_bajo_es_conjuncion_y_limpiar_lo_apaga",
        ),
        "evidencias": ("E-CAT-14",),
    },
    "RF-27": {
        "pruebas": _p(
            "test_perfil_responsable.py",
            "test_api_publica_incluye_acciones_opcionales_de_responsable",
            "test_textos_de_acciones_de_responsable_en_espanol",
            "test_etiquetas_accesibles_de_acciones_incluyen_el_responsable",
            "test_acciones_por_responsable_fuera_del_boton_de_seleccion",
            "test_sin_callbacks_no_renderiza_acciones_y_no_anida_dialogos",
        )
        + _p(
            "test_perfil_responsable.py",
            "test_popover_ancho_minimo_260_y_apertura_alineada_sin_recortes",
            "test_acciones_compactas_de_icono_en_misma_linea_y_movil_44",
            "test_alta_apilada_campo_ancho_completo_y_boton_debajo",
        )
        + _p(
            "test_pulido_interfaz.py",
            "test_layout_propaga_callbacks_de_responsable_en_ambas_instancias",
            "test_selector_responsable_sin_estado_duplicado_y_agregar_apilado",
        )
        + _p(
            "test_estado_catalogos.py",
            "test_estado_catalogos_renombrar_responsable",
            "test_estado_catalogos_eliminar_responsable",
            "test_estado_catalogos_rechazos_y_guardias",
        ),
        "evidencias": ("E-CAT-13",),
    },
    "RF-28": {
        "pruebas": _p(
            "test_gestion_responsables.py",
            "test_validar_nombre_valida_1_a_60_y_vacio",
            "test_validar_nombre_rechaza_duplicado_sin_distinguir_mayusculas_ni_espacios",
            "test_validar_nombre_ignora_el_propio_nombre_actual_al_renombrar",
        )
        + _p(
            "test_escritura.py",
            "test_buscar_responsable_devuelve_grafia_vigente_o_none",
            "test_renombrar_responsable_actualiza_tabla_y_no_reescribe_bitacora",
            "test_renombrar_responsable_misma_identidad_no_escribe_ni_bitacora",
            "test_renombrar_responsable_rechaza_duplicado_sin_fusionar",
            "test_renombrar_responsable_valida_nombre_sin_escribir",
            "test_renombrar_responsable_inexistente_rechaza_sin_escribir",
        )
        + _p(
            "test_catalogo_componentes.py",
            "test_dialogo_renombrar_responsable_precarga_nombre_y_guardar",
        )
        + _p(
            "test_estado_catalogos.py",
            "test_estado_catalogos_renombrar_responsable",
        )
        + _p(
            "test_perfil_responsable.py",
            "test_popover_ancho_minimo_260_y_apertura_alineada_sin_recortes",
        )
        + _p(
            "test_pulido_interfaz.py",
            "test_dialogos_de_gestion_sobre_base_con_foco_y_movil",
            "test_dialogos_de_responsable_devuelven_foco_al_chip_si_origen_desaparece",
        ),
        "evidencias": ("E-CAT-13",),
    },
    "RF-29": {
        "pruebas": _p(
            "test_estado_catalogos.py",
            "test_estado_catalogos_vigencia_responsable_en_escrituras",
            "test_estado_catalogos_rechazos_y_guardias",
            "test_estado_catalogos_renombrar_responsable",
            "test_estado_catalogos_eliminar_responsable",
        )
        + _p(
            "test_estado_gestion.py",
            "test_estado_guardia_comprueba_vigencia_del_responsable_en_tabla",
        )
        + _p(
            "test_escritura.py",
            "test_buscar_responsable_devuelve_grafia_vigente_o_none",
        )
        + _p(
            "test_estado_limpieza_historial.py",
            "test_estado_limpieza_historial_apertura_y_responsable",
            "test_estado_limpieza_historial_confirma_y_refleja_otras_sesiones",
        ),
        "evidencias": (),
    },
    "RF-30": {
        "pruebas": _p(
            "test_gestion_responsables.py",
            "test_mensaje_eliminar_nombra_al_responsable_sin_avisos",
            "test_mensaje_eliminar_advierte_si_es_el_responsable_activo",
            "test_mensaje_eliminar_advierte_entradas_con_singular_y_plural",
        )
        + _p(
            "test_escritura.py",
            "test_eliminar_responsable_elimina_fila_sin_tocar_bitacora",
            "test_eliminar_responsable_inexistente_rechaza_sin_escribir",
            "test_contar_entradas_responsable_por_identidad_solo_lectura",
        )
        + _p(
            "test_catalogo_componentes.py",
            "test_dialogo_eliminar_responsable_muestra_aviso_y_confirmacion",
        )
        + _p(
            "test_estado_catalogos.py",
            "test_estado_catalogos_eliminar_responsable",
        )
        + _p(
            "test_perfil_responsable.py",
            "test_acciones_compactas_de_icono_en_misma_linea_y_movil_44",
        )
        + _p(
            "test_pulido_interfaz.py",
            "test_dialogos_de_gestion_sobre_base_con_foco_y_movil",
            "test_dialogos_de_responsable_devuelven_foco_al_chip_si_origen_desaparece",
        ),
        "evidencias": ("E-CAT-13",),
    },
    "RF-31": {
        "pruebas": _p(
            "test_gestion_alertas.py",
            "test_estado_alerta_regla_rf24",
            "test_estado_alerta_ignora_valores_no_numericos_y_booleanos",
            "test_nro_envases_no_influye_en_la_alerta_rf31",
            "test_solo_alertas_filtra_conservando_orden",
            "test_filtro_solo_stock_bajo_es_conjuncion_y_limpiar_lo_apaga",
        )
        + _p(
            "test_escritura.py",
            "test_renombrar_unidad_no_convierte_ni_toca_envases_ni_stock",
            "test_descontar_consumo_no_modifica_nro_envases_rf31",
        ),
        "evidencias": (),
    },
    "RF-32": {
        "pruebas": _p(
            "test_datos_consulta.py",
            "test_cargar_solo_ejecuta_select_y_no_escribe_ni_hace_commit",
            "test_el_esquema_y_las_filas_sobreviven_a_las_lecturas",
        )
        + _p(
            "test_estado_catalogos.py",
            "test_estado_catalogos_renombrado_y_bitacora",
            "test_estado_catalogos_renombrar_responsable",
            "test_estado_catalogos_eliminar_responsable",
        )
        + _p(
            "test_persistencia.py",
            "test_hash_archivo_calcula_sha256_sin_modificar_el_archivo",
        )
        + _p(
            "test_migracion.py",
            "test_esquema_007_no_anade_tablas_ni_columnas",
        )
        + _p(
            "test_estado_limpieza_historial.py",
            "test_estado_define_campos_derivados_y_eventos_de_limpieza_historial",
            "test_estado_limpieza_historial_apertura_y_responsable",
        )
        + _p(
            "test_trazabilidad_007.py",
            "test_sin_dependencias_nuevas_ni_cambios_de_esquema",
        ),
        "evidencias": (),
    },
    "RNF-1": {
        "pruebas": _p(
            "test_trazabilidad_007.py",
            "test_sin_dependencias_nuevas_ni_cambios_de_esquema",
        )
        + _p(
            "test_trazabilidad_004.py",
            "test_sin_docker_ni_dependencias_excel_nuevas",
        ),
        "evidencias": (),
    },
    "RNF-2": {
        "pruebas": _p(
            "test_gestion_catalogos.py",
            "test_catalogos_es_puro_y_no_importa_interfaz_ni_bd",
        )
        + _p(
            "test_estado_catalogos.py",
            "test_estado_catalogos_carga_navegacion_y_unidades",
        ),
        "evidencias": ("E-CAT-10",),
    },
    "RNF-3": {
        "pruebas": _p(
            "test_pulido_interfaz.py",
            "test_dialogos_de_gestion_sobre_base_con_foco_y_movil",
            "test_esqueleto_catalogos_coherente_y_sin_salto",
            "test_boton_limpiar_filtros_con_habilitado_y_etiqueta_accesible",
            "test_paginas_barra_filtros_con_limpiar_habilitado_y_nombres_accesibles_unicos",
        )
        + _p(
            "test_perfil_responsable.py",
            "test_acciones_por_responsable_fuera_del_boton_de_seleccion",
        )
        + _p(
            "test_estado_gestion.py",
            "test_selector_responsable_es_accesible_tokenizado_y_usable_en_movil",
        )
        + _p(
            "test_catalogo_componentes.py",
            "test_seccion_catalogos_pestanas_accesibles_y_responsive",
            "test_seccion_catalogos_pestanas_ocho_en_orden_fijo_y_solo_panel_activo",
        )
        + _p(
            "test_perfil_responsable.py",
            "test_popover_ancho_minimo_260_y_apertura_alineada_sin_recortes",
            "test_acciones_compactas_de_icono_en_misma_linea_y_movil_44",
            "test_alta_apilada_campo_ancho_completo_y_boton_debajo",
        ),
        "evidencias": ("E-CAT-11", "E-CAT-12", "E-CAT-13", "E-CAT-14"),
    },
    "RNF-4": {
        "pruebas": _p(
            "test_pulido_interfaz.py",
            "test_dialogos_de_gestion_sobre_base_con_foco_y_movil",
            "test_dialogos_de_responsable_devuelven_foco_al_chip_si_origen_desaparece",
            "test_dialogo_confirmacion_contenido_opcional_entre_descripcion_y_error",
            "test_boton_limpiar_filtros_con_habilitado_y_etiqueta_accesible",
            "test_paginas_barra_filtros_con_limpiar_habilitado_y_nombres_accesibles_unicos",
        )
        + _p(
            "test_perfil_responsable.py",
            "test_etiquetas_accesibles_de_acciones_incluyen_el_responsable",
            "test_cierre_del_popover_no_roba_foco_a_un_dialogo_modal",
        )
        + _p(
            "test_catalogo_componentes.py",
            "test_textos_de_catalogo_en_espanol_y_reintentar",
        )
        + _p(
            "test_tema_tokens.py",
            "test_sin_colores_fijos_de_un_modo_en_componentes_y_paginas",
        )
        + _p(
            "test_componentes_aislamiento.py",
            "test_colores_solo_dentro_de_tokens_con_reserva",
        )
        + _p(
            "test_catalogo_componentes.py",
            "test_seccion_catalogos_pestanas_accesibles_y_responsive",
            "test_navegacion_de_secciones_comparte_estilo_activo_con_catalogos",
        )
        + _p(
            "test_pulido_interfaz.py",
            "test_sidebar_estado_activo_compartido_en_claro_y_oscuro_sin_reglas_de_seccion",
        )
        + _p(
            "test_tema_contraste.py",
            "test_estado_activo_del_sidebar_contrasta_aa_en_ambos_modos",
        ),
        "evidencias": ("E-CAT-11", "E-CAT-13", "E-CAT-15", "E-CAT-16"),
    },
    "RNF-5": {
        "pruebas": _p(
            "test_catalogo_componentes.py",
            "test_textos_de_catalogo_en_espanol_y_reintentar",
            "test_textos_de_dialogos_de_gestion_en_espanol",
        )
        + _p(
            "test_gestion_responsables.py",
            "test_normalizar_nombre_rechaza_vacios_y_no_texto_en_espanol",
        )
        + _p(
            "test_gestion_catalogos.py",
            "test_normalizar_valor_catalogo_rechaza_vacio_en_espanol",
        )
        + _p(
            "test_datos_consulta.py",
            "test_mensajes_de_error_son_en_espanol_y_sin_detalles_tecnicos",
        )
        + _p(
            "test_estado_catalogos.py",
            "test_estado_catalogos_error_y_reintentar",
            "test_estado_catalogos_rechazos_y_guardias",
        ),
        "evidencias": (),
    },
    "RNF-6": {
        "pruebas": _p(
            "test_gestion_catalogos.py",
            "test_catalogos_es_puro_y_no_importa_interfaz_ni_bd",
        )
        + _p(
            "test_gestion_responsables.py",
            "test_modulo_responsables_es_puro_sin_bd_ni_interfaz",
        )
        + _p(
            "test_gestion_bitacora.py",
            "test_modulo_es_puro_sin_reloj_ni_dependencias_de_bd_ui",
        )
        + _p(
            "test_gestion_validacion.py",
            "test_validacion_es_pura_y_reutiliza_gramaticas_de_ingesta",
        )
        + _p(
            "test_perfil_responsable.py",
            "test_componente_no_importa_estado_ni_logica_de_datos",
        )
        + _p(
            "test_componentes_aislamiento.py",
            "test_ningun_componente_importa_modulos_del_inventario",
        ),
        "evidencias": (),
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
        ),
        "evidencias": (),
    },
    "RNF-8": {
        "pruebas": _p(
            "test_escritura.py",
            "test_fallo_inyectado_en_renombrado_revierte_registros_y_bitacora",
            "test_fallo_inyectado_en_bitacora_revierte_creacion_y_edicion",
            "test_renombrar_unidad_no_convierte_ni_toca_envases_ni_stock",
        )
        + _p(
            "test_importacion.py",
            "test_importacion_confirmada_persiste_y_falla_atomicamente",
        )
        + _p(
            "test_migracion.py",
            "test_esquema_007_no_anade_tablas_ni_columnas",
        )
        + _p(
            "test_estado_catalogos.py",
            "test_estado_catalogos_rechazos_y_guardias",
        )
        + _p(
            "test_persistencia.py",
            "test_hash_archivo_calcula_sha256_sin_modificar_el_archivo",
        ),
        "evidencias": (),
    },
    "RNF-9": {
        "pruebas": _p(
            "test_pulido_interfaz.py",
            "test_paginas_y_consulta_se_construyen_sin_errores",
            "test_esqueleto_catalogos_coherente_y_sin_salto",
            "test_sidebar_estado_activo_compartido_en_claro_y_oscuro_sin_reglas_de_seccion",
        )
        + _p(
            "test_catalogo_componentes.py",
            "test_seccion_catalogos_pestanas_ocho_en_orden_fijo_y_solo_panel_activo",
        )
        + _p(
            "test_perfil_responsable.py",
            "test_popover_ancho_minimo_260_y_apertura_alineada_sin_recortes",
        ),
        "evidencias": tuple(sorted(CLAVES_E_CAT)),
    },
    "RNF-10": {
        "pruebas": _p(
            "test_trazabilidad_004.py",
            "test_sin_campos_sensibles_en_modelos_ni_estado",
        )
        + _p(
            "test_trazabilidad_007.py",
            "test_sin_datos_sensibles_en_archivos_nuevos",
        ),
        "evidencias": (),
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
        "RF declarados en la spec difieren de 1..32: "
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
        if not _pruebas_de(requisito) and not _evidencias_de(requisito)
    ]
    assert not sin_respaldo, (
        f"Requisitos sin prueba ni evidencia E-CAT: {sin_respaldo}"
    )


def test_archivos_de_prueba_de_la_spec_007_referenciados() -> None:
    referenciados = {
        archivo
        for requisito in REQUISITOS_ESPERADOS
        for archivo, _funcion in _pruebas_de(requisito)
    }
    huerfanos = [
        archivo for archivo in ARCHIVOS_SPEC_007 if archivo not in referenciados
    ]
    assert not huerfanos, (
        f"Archivos de prueba de la spec 007 sin referencia: {huerfanos}"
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


def test_evidencia_cdp_pendiente_o_documentada() -> None:
    referenciadas = {
        clave
        for requisito in REQUISITOS_ESPERADOS
        for clave in _evidencias_de(requisito)
    }
    assert referenciadas, "La matriz debe referenciar claves E-CAT concretas"
    assert referenciadas <= CLAVES_E_CAT, (
        f"Claves E-CAT no previstas: {sorted(referenciadas - CLAVES_E_CAT)}"
    )
    assert "E-CAT-10" in _evidencias_de("RNF-2")
    assert set(CLAVES_E_CAT) <= set(_evidencias_de("RNF-9"))
    if EVIDENCIAS.is_file():
        texto = EVIDENCIAS.read_text(encoding="utf-8")
        assert re.search(r"^###\s+E-CAT-\d+\b", texto, re.MULTILINE), (
            "La evidencia visual debe documentar claves E-CAT-* con '### E-CAT-*'"
        )
        no_documentadas = [
            clave
            for clave in sorted(referenciadas)
            if not re.search(rf"^###\s+{re.escape(clave)}\b", texto, re.MULTILINE)
        ]
        assert not no_documentadas, (
            "Claves E-CAT referenciadas sin sección en "
            f"validacion-chrome-devtools.md: {no_documentadas}"
        )
        assert CAPTURAS.is_dir(), f"Falta la carpeta de capturas: {CAPTURAS}"
    else:
        raise AssertionError(
            "Falta validacion-chrome-devtools.md con la evidencia E-CAT documentada"
        )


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


def test_sin_datos_sensibles_en_archivos_nuevos() -> None:
    prohibidos = ("password", "contraseña", "token", "secret", "api_key")
    nuevas = (
        RAIZ / "inventario_ibe" / "gestion" / "responsables.py",
        RAIZ / "inventario_ibe" / "components" / "catalogo.py",
        RAIZ / "inventario_ibe" / "components" / "dialogos_gestion.py",
        RAIZ / "inventario_ibe" / "paginas" / "catalogos.py",
    )
    for ruta in nuevas:
        fuente = ruta.read_text(encoding="utf-8").lower()
        for prohibido in prohibidos:
            assert prohibido not in fuente, f"{prohibido!r} aparece en {ruta.name}"


def test_esta_prueba_no_importa_reflex_ni_codigo_de_aplicacion() -> None:
    permitidos = {"__future__", "ast", "pathlib", "re", "tomllib"}
    ruta = Path(__file__).resolve()
    arbol = ast.parse(ruta.read_text(encoding="utf-8"), filename=str(ruta))
    for nodo in ast.walk(arbol):
        if isinstance(nodo, ast.Import):
            for alias in nodo.names:
                raiz = alias.name.split(".", 1)[0]
                assert raiz in permitidos, (
                    f"Import no permitido en test_trazabilidad_007.py: {alias.name}"
                )
        elif isinstance(nodo, ast.ImportFrom):
            assert nodo.level == 0, "No se permiten imports relativos"
            raiz = (nodo.module or "").split(".", 1)[0]
            assert raiz in permitidos, (
                f"Import no permitido en test_trazabilidad_007.py: {nodo.module}"
            )
