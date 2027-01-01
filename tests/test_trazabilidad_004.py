"""Matriz verificable de trazabilidad de la Spec 004 (RF-1…RF-39, RNF-1…RNF-10).

Prueba estática: lee la spec, los archivos de test y la evidencia de Chrome
DevTools sin importar `reflex` ni código de la aplicación.
"""

from __future__ import annotations

import ast
import re
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
DIR_TESTS = Path(__file__).resolve().parent
SPEC = RAIZ / "specs" / "004-gestion-bitacora-y-excel" / "spec.md"
EVIDENCIAS = (
    RAIZ
    / "specs"
    / "004-gestion-bitacora-y-excel"
    / "validacion-chrome-devtools.md"
)
CAPTURAS = RAIZ / "specs" / "004-gestion-bitacora-y-excel" / "capturas"

RF_ESPERADOS = {f"RF-{numero}" for numero in range(1, 40)}
RNF_ESPERADOS = {f"RNF-{numero}" for numero in range(1, 11)}
REQUISITOS_ESPERADOS = RF_ESPERADOS | RNF_ESPERADOS
CLAVES_E_BIT = {f"E-BIT-{numero:02d}" for numero in range(1, 11)}

#: Reglas críticas que la tarea exige con pruebas explícitas.
REGLAS_CRITICAS = {
    "RF-5",
    "RF-6",
    "RF-17",
    "RF-24",
    "RF-27",
    "RF-28",
    "RF-29",
    "RF-30",
    "RF-33",
    "RF-34",
    "RF-35",
}

#: Módulos de prueba creados o ampliados por la spec 004.
ARCHIVOS_SPEC_004 = (
    "test_migracion.py",
    "test_gestion_bitacora.py",
    "test_gestion_validacion.py",
    "test_gestion_consumo.py",
    "test_gestion_alertas.py",
    "test_gestion_catalogos.py",
    "test_gestion_duplicados.py",
    "test_escritura.py",
    "test_importacion.py",
    "test_exportacion.py",
    "test_estado_gestion.py",
    "test_componentes_aislamiento.py",
    "test_tema_contraste.py",
    "test_tema_tokens.py",
)


def _p(archivo: str, *funciones: str) -> tuple[tuple[str, str], ...]:
    return tuple((archivo, funcion) for funcion in funciones)


MATRIZ: dict[str, dict[str, tuple[object, ...]]] = {
    "RF-1": {
        "pruebas": _p(
            "test_estado_gestion.py",
            "test_estado_responsable_flujo_completo_en_bd_temporal",
            "test_layout_integra_selector_responsable_en_sidebar_y_drawer",
            "test_selector_responsable_es_accesible_tokenizado_y_usable_en_movil",
        ),
        "evidencias": ("E-BIT-02",),
    },
    "RF-2": {
        "pruebas": _p(
            "test_estado_gestion.py",
            "test_estado_responsable_flujo_completo_en_bd_temporal",
        )
        + _p(
            "test_escritura.py",
            "test_agregar_responsable_valido_normaliza_persiste_y_queda_listado",
            "test_agregar_responsable_admite_hasta_sesenta_caracteres",
            "test_agregar_responsable_invalido_se_rechaza_sin_escribir",
            "test_agregar_responsable_duplicado_se_rechaza_sin_distinguir_mayusculas",
        ),
        "evidencias": ("E-BIT-02",),
    },
    "RF-3": {
        "pruebas": _p(
            "test_estado_gestion.py",
            "test_estado_responsable_flujo_completo_en_bd_temporal",
            "test_estado_define_campos_eventos_y_guard_de_responsable",
        )
        + _p(
            "test_estado_catalogos.py",
            "test_estado_catalogos_vigencia_responsable_en_escrituras",
        ),
        "evidencias": ("E-BIT-02",),
    },
    "RF-4": {
        "pruebas": _p(
            "test_estado_gestion.py",
            "test_estado_responsable_flujo_completo_en_bd_temporal",
            "test_estado_formularios_flujo_completo_en_bd_temporal",
            "test_estado_importacion_flujo_completo_en_bd_temporal",
            "test_estado_exportacion_vistas_filtradas_y_limpieza",
            "test_estado_historial_pagina_ordena_y_conserva_estado_vacio",
            "test_estado_guardia_comprueba_vigencia_del_responsable_en_tabla",
        )
        + _p(
            "test_escritura.py",
            "test_confirmar_importacion_sin_responsable_no_escribe",
        )
        + _p(
            "test_estado_catalogos.py",
            "test_estado_catalogos_vigencia_responsable_en_escrituras",
            "test_estado_catalogos_rechazos_y_guardias",
            "test_estado_catalogos_renombrar_responsable",
            "test_estado_catalogos_eliminar_responsable",
        ),
        "evidencias": ("E-BIT-02",),
    },
    "RF-5": {
        "pruebas": _p(
            "test_gestion_bitacora.py",
            "test_tipos_de_accion_son_una_lista_cerrada_en_espanol",
            "test_datos_entrada_catalogo_tiene_los_campos_de_rf_12",
            "test_datos_entrada_limpieza_tiene_los_campos_de_rf_12",
        )
        + _p(
            "test_escritura.py",
            "test_registrar_bitacora_persiste_con_todos_los_campos_tras_reabrir",
            "test_crear_reactivo_persiste_normalizado_y_registra_creacion",
            "test_confirmar_importacion_inserta_todo_y_registra_una_sola_entrada",
            "test_renombrar_valor_catalogo_actualiza_solo_el_campo_y_bitacora_rf_12",
            "test_tipos_de_registro_admiten_catalogo_en_bitacora",
            "test_limpiar_historial_vacia_todo_y_deja_solo_la_entrada_de_limpieza",
        )
        + _p(
            "test_estado_catalogos.py",
            "test_estado_catalogos_renombrado_y_bitacora",
        ),
        "evidencias": ("E-BIT-04", "E-BIT-09"),
    },
    "RF-6": {
        "pruebas": _p(
            "test_gestion_bitacora.py",
            "test_impacto_creacion_lista_valores_guardados_y_usa_hoy_por_parametro",
            "test_impacto_edicion_solo_incluye_campos_modificados",
            "test_impacto_descuento_incluye_anterior_descontada_resultante_y_unidad",
            "test_impacto_eliminacion_conserva_instantanea_completa_del_registro",
            "test_impacto_importacion_incluye_archivo_y_conteos_del_resumen",
            "test_impacto_catalogo_incluye_grafias_y_entidad_singular_o_plural",
        )
        + _p(
            "test_escritura.py",
            "test_renombrar_categoria_biblioteca_actualiza_entidad_y_bitacora",
        ),
        "evidencias": ("E-BIT-04", "E-BIT-09"),
    },
    "RF-7": {
        "pruebas": _p(
            "test_estado_gestion.py",
            "test_estado_historial_pagina_ordena_y_conserva_estado_vacio",
            "test_componente_historial_es_aislado_tokenizado_y_solo_lectura",
            "test_estado_define_campos_eventos_y_lectura_de_historial",
            "test_layout_y_pagina_navegan_a_la_tercera_seccion_historial",
        )
        + _p(
            "test_estado_limpieza_historial.py",
            "test_estado_limpieza_historial_confirma_y_refleja_otras_sesiones",
        ),
        "evidencias": ("E-BIT-07",),
    },
    "RF-8": {
        "pruebas": _p(
            "test_escritura.py",
            "test_registrar_bitacora_persiste_con_todos_los_campos_tras_reabrir",
            "test_bitacora_es_de_solo_anexar_en_la_api_de_escritura",
            "test_limpiar_historial_vacia_todo_y_deja_solo_la_entrada_de_limpieza",
            "test_segunda_limpieza_consecutiva_borra_tambien_la_entrada_anterior",
        )
        + _p(
            "test_estado_gestion.py",
            "test_componente_historial_es_aislado_tokenizado_y_solo_lectura",
        )
        + _p(
            "test_estado_limpieza_historial.py",
            "test_estado_limpieza_historial_confirma_y_refleja_otras_sesiones",
        ),
        "evidencias": ("E-BIT-07",),
    },
    "RF-9": {
        "pruebas": _p(
            "test_estado_gestion.py",
            "test_estado_formularios_flujo_completo_en_bd_temporal",
            "test_paginas_integran_nuevo_formularios_y_ficha_editar",
        ),
        "evidencias": ("E-BIT-03",),
    },
    "RF-10": {
        "pruebas": _p(
            "test_estado_gestion.py",
            "test_estado_define_campos_eventos_y_catalogos_de_formulario",
            "test_componente_formulario_y_ficha_tienen_campos_acciones_y_tokens",
        )
        + _p(
            "test_gestion_validacion.py",
            "test_unidades_abiertas_se_aceptan_sin_lista_cerrada",
            "test_unidad_ausente_o_solo_espacios_es_valida",
        )
        + _p(
            "test_estado_catalogos.py",
            "test_estado_catalogos_carga_navegacion_y_unidades",
        )
        + _p(
            "test_pulido_interfaz.py",
            "test_formulario_unidades_son_extensibles_con_sin_unidad",
        ),
        "evidencias": ("E-BIT-03",),
    },
    "RF-11": {
        "pruebas": _p(
            "test_estado_gestion.py",
            "test_estado_formularios_flujo_completo_en_bd_temporal",
            "test_componente_formulario_y_ficha_tienen_campos_acciones_y_tokens",
        )
        + _p(
            "test_escritura.py",
            "test_crear_biblioteca_queda_disponible_y_registra_creacion",
        ),
        "evidencias": ("E-BIT-03",),
    },
    "RF-12": {
        "pruebas": _p(
            "test_gestion_validacion.py",
            "test_campos_numericos_rechazan_formatos_fuera_de_gramatica",
            "test_campos_numericos_aceptan_gramatica_vigente",
            "test_campos_numericos_opcionales_ausentes_son_validos",
            "test_concentracion_puro_se_permite_sin_valor_pero_no_con_valor",
            "test_unidad_de_cantidad_puro_no_tiene_regla_especial",
            "test_validar_unidad_acepta_texto_abierto_normalizado",
            "test_validar_unidad_ausente_es_valida",
            "test_validar_unidad_rechaza_no_texto",
        )
        + _p(
            "test_escritura.py",
            "test_crear_reactivo_invalido_lanza_errores_por_campo_sin_escribir",
        ),
        "evidencias": ("E-BIT-03",),
    },
    "RF-13": {
        "pruebas": _p(
            "test_gestion_validacion.py",
            "test_envases_rechaza_lo_que_no_son_digitos_ascii",
            "test_envases_acepta_digitos_ascii",
            "test_nfpa_rechaza_niveles_fuera_de_cero_a_cuatro",
            "test_nfpa_acepta_enteros_de_cero_a_cuatro",
        )
        + _p(
            "test_escritura.py",
            "test_crear_reactivo_invalido_lanza_errores_por_campo_sin_escribir",
        ),
        "evidencias": ("E-BIT-03",),
    },
    "RF-14": {
        "pruebas": _p(
            "test_escritura.py",
            "test_crear_reactivo_persiste_normalizado_y_registra_creacion",
            "test_crear_biblioteca_queda_disponible_y_registra_creacion",
        )
        + _p(
            "test_estado_gestion.py",
            "test_estado_formularios_flujo_completo_en_bd_temporal",
        ),
        "evidencias": ("E-BIT-03",),
    },
    "RF-15": {
        "pruebas": _p(
            "test_escritura.py",
            "test_editar_reactivo_solo_cambia_campos_modificados_y_bitacora_diff",
            "test_editar_reactivo_invalido_o_inexistente_no_escribe",
        )
        + _p(
            "test_estado_gestion.py",
            "test_estado_formularios_flujo_completo_en_bd_temporal",
        ),
        "evidencias": ("E-BIT-04",),
    },
    "RF-16": {
        "pruebas": _p(
            "test_escritura.py",
            "test_eliminar_reactivo_y_biblioteca_guardan_instantanea_completa",
        )
        + _p(
            "test_estado_gestion.py",
            "test_estado_eliminacion_flujo_completo_en_bd_temporal",
            "test_dialogo_confirmacion_y_ficha_tienen_accion_eliminar",
        ),
        "evidencias": ("E-BIT-04",),
    },
    "RF-17": {
        "pruebas": _p(
            "test_gestion_consumo.py",
            "test_validar_descuento_acepta_numeros_validos_mayores_que_cero",
            "test_validar_descuento_rechaza_cero_negativos_y_no_numericos",
            "test_aplicar_descuento_resta_exacta_sin_artefactos_de_coma_flotante",
            "test_aplicar_descuento_rechaza_exceso_con_la_cantidad_disponible",
            "test_aplicar_descuento_sin_cantidad_definida_no_permite_descontar",
            "test_aplicar_descuento_rechaza_cantidades_no_positivas",
        )
        + _p(
            "test_escritura.py",
            "test_descontar_reactivo_actualiza_cantidad_y_bitacora",
            "test_descontar_reactivo_rechaza_exceso_sin_escribir",
            "test_descontar_reactivo_sin_cantidad_definida_no_permite",
        )
        + _p(
            "test_estado_gestion.py",
            "test_estado_descuento_flujo_completo_en_bd_temporal",
        ),
        "evidencias": ("E-BIT-05",),
    },
    "RF-18": {
        "pruebas": _p(
            "test_estado_gestion.py",
            "test_componente_descuento_y_fichas_solo_reactivo_tienen_boton",
        )
        + _p(
            "test_gestion_alertas.py",
            "test_interruptor_y_paginas_solo_en_reactivos",
        ),
        "evidencias": ("E-BIT-05",),
    },
    "RF-19": {
        "pruebas": _p(
            "test_estado_gestion.py",
            "test_estado_formularios_flujo_completo_en_bd_temporal",
            "test_estado_eliminacion_flujo_completo_en_bd_temporal",
            "test_estado_descuento_flujo_completo_en_bd_temporal",
            "test_estado_importacion_flujo_completo_en_bd_temporal",
            "test_estado_exportacion_vistas_filtradas_y_limpieza",
        ),
        "evidencias": ("E-BIT-03", "E-BIT-04"),
    },
    "RF-20": {
        "pruebas": _p(
            "test_gestion_catalogos.py",
            "test_opciones_catalogo_filtra_vacios_deduplica_y_ordena_alfabeticamente",
            "test_opciones_catalogo_usa_la_grafia_representativa_mas_frecuente",
            "test_clases_y_valores_suman_variantes_con_representativa_mas_frecuente",
            "test_opciones_nfpa_conserva_valores_libres_sin_conversion",
            "test_componente_extensible_select_es_aislado_tokenizado_y_accesible",
        )
        + _p(
            "test_pulido_interfaz.py",
            "test_formulario_unidades_son_extensibles_con_sin_unidad",
        ),
        "evidencias": ("E-BIT-03",),
    },
    "RF-21": {
        "pruebas": _p(
            "test_gestion_catalogos.py",
            "test_resolver_valor_usa_el_existente_sin_distinguir_mayusculas",
            "test_resolver_valor_devuelve_nuevo_normalizado_sin_duplicar",
            "test_resolver_valor_rechaza_valor_vacio",
            "test_normalizar_valor_nuevo_rechaza_vacio_en_espanol",
            "test_normalizar_valor_catalogo_rechaza_vacio_en_espanol",
            "test_identidad_de_catalogo_normaliza_espacios_y_mayusculas_sin_plegar_tildes",
        ),
        "evidencias": ("E-BIT-03",),
    },
    "RF-22": {
        "pruebas": _p(
            "test_gestion_catalogos.py",
            "test_catalogos_es_puro_y_no_importa_interfaz_ni_bd",
            "test_componente_extensible_select_es_aislado_tokenizado_y_accesible",
            "test_opciones_nfpa_conserva_valores_libres_sin_conversion",
            "test_cada_catalogo_es_independiente_en_identidad_y_conteo",
            "test_renombrar_no_considera_duplicado_un_valor_de_otro_catalogo",
        )
        + _p(
            "test_componentes_aislamiento.py",
            "test_ningun_componente_importa_modulos_del_inventario",
        ),
        "evidencias": ("E-BIT-03",),
    },
    "RF-23": {
        "pruebas": _p(
            "test_migracion.py",
            "test_esquema_heredado_incluye_stock_minimo",
        )
        + _p(
            "test_escritura.py",
            "test_crear_reactivo_persiste_normalizado_y_registra_creacion",
            "test_editar_reactivo_solo_cambia_campos_modificados_y_bitacora_diff",
        )
        + _p(
            "test_estado_gestion.py",
            "test_estado_formularios_flujo_completo_en_bd_temporal",
            "test_componente_formulario_y_ficha_tienen_campos_acciones_y_tokens",
        ),
        "evidencias": ("E-BIT-03", "E-BIT-06"),
    },
    "RF-24": {
        "pruebas": _p(
            "test_gestion_alertas.py",
            "test_estado_alerta_regla_rf24",
            "test_estado_alerta_ignora_valores_no_numericos_y_booleanos",
            "test_etiqueta_alerta_en_espanol",
        ),
        "evidencias": ("E-BIT-06",),
    },
    "RF-25": {
        "pruebas": _p(
            "test_gestion_alertas.py",
            "test_componente_alerta_stock_es_aislado_y_accesible",
        )
        + _p(
            "test_estado_gestion.py",
            "test_estado_alertas_filtro_y_ficha_en_bd_temporal",
        )
        + _p(
            "test_tema_contraste.py",
            "test_matriz_rnf4_alertas_ambar_y_rojo",
        ),
        "evidencias": ("E-BIT-06",),
    },
    "RF-26": {
        "pruebas": _p(
            "test_gestion_alertas.py",
            "test_filtro_solo_stock_bajo_es_conjuncion_y_limpiar_lo_apaga",
            "test_solo_alertas_filtra_conservando_orden",
            "test_interruptor_y_paginas_solo_en_reactivos",
        )
        + _p(
            "test_estado_gestion.py",
            "test_estado_alertas_filtro_y_ficha_en_bd_temporal",
            "test_estado_define_campo_evento_y_ficha_de_alerta",
        ),
        "evidencias": ("E-BIT-06",),
    },
    "RF-27": {
        "pruebas": _p(
            "test_exportacion.py",
            "test_exportar_reactivos_escribe_encabezados_celdas_numericas_y_ausentes",
            "test_exportar_reactivos_incluye_columnas_de_ficha_mas_stock_y_alerta",
        )
        + _p(
            "test_estado_gestion.py",
            "test_estado_exportacion_vistas_filtradas_y_limpieza",
            "test_estado_y_paginas_integran_exportacion_y_descarga",
        ),
        "evidencias": ("E-BIT-08",),
    },
    "RF-28": {
        "pruebas": _p(
            "test_exportacion.py",
            "test_exportar_biblioteca_escribe_columnas_y_conteos",
        )
        + _p(
            "test_estado_gestion.py",
            "test_estado_exportacion_vistas_filtradas_y_limpieza",
            "test_estado_y_paginas_integran_exportacion_y_descarga",
        ),
        "evidencias": ("E-BIT-08",),
    },
    "RF-29": {
        "pruebas": _p(
            "test_exportacion.py",
            "test_exportar_historial_incluye_fecha_hora_y_resumen_completo",
        )
        + _p(
            "test_estado_gestion.py",
            "test_estado_exportacion_vistas_filtradas_y_limpieza",
            "test_estado_y_paginas_integran_exportacion_y_descarga",
        ),
        "evidencias": ("E-BIT-08",),
    },
    "RF-30": {
        "pruebas": _p(
            "test_exportacion.py",
            "test_exportar_reactivos_escribe_encabezados_celdas_numericas_y_ausentes",
            "test_exportar_biblioteca_escribe_columnas_y_conteos",
            "test_exportar_cero_filas_genera_libro_reabrible_con_encabezados",
            "test_exportacion_es_pura_usa_write_only_y_no_muta_las_filas",
        ),
        "evidencias": ("E-BIT-08",),
    },
    "RF-31": {
        "pruebas": _p(
            "test_exportacion.py",
            "test_ruta_temporal_nueva_es_unica_y_limpiar_elimina_temporales",
            "test_exportacion_es_pura_usa_write_only_y_no_muta_las_filas",
        )
        + _p(
            "test_estado_gestion.py",
            "test_estado_exportacion_vistas_filtradas_y_limpieza",
            "test_estado_y_paginas_integran_exportacion_y_descarga",
        ),
        "evidencias": ("E-BIT-08",),
    },
    "RF-32": {
        "pruebas": _p(
            "test_estado_gestion.py",
            "test_estado_importacion_flujo_completo_en_bd_temporal",
            "test_estado_y_paginas_integran_importacion",
        ),
        "evidencias": ("E-BIT-09",),
    },
    "RF-33": {
        "pruebas": _p(
            "test_importacion.py",
            "test_leer_lote_valido_reconoce_hojas_y_encabezados_recortados_y_alias_de_exportacion",
            "test_leer_lote_admite_una_sola_hoja_y_columnas_opcionales_ausentes",
            "test_leer_lote_aborta_por_archivo_inexistente_corrupto_o_tamano",
            "test_leer_lote_aborta_sin_hoja_reconocida_y_sin_columna_obligatoria",
            "test_leer_lote_aborta_si_no_queda_ningun_registro_valido_y_avisa_sin_nombre",
            "test_leer_lote_conserva_no_conformes_en_observaciones_con_etiquetas_y_orden_estable",
            "test_leer_lote_convierte_valores_validos_en_texto_segun_gramatica_y_puro",
            "test_leer_lote_es_puro_usa_read_only_y_clasifica_la_taxonomia",
        )
        + _p(
            "test_importacion.py",
            "test_leer_lote_acepta_unidades_abiertas_normalizadas_y_vacias_como_ausentes",
        )
        + _p(
            "test_exportacion.py",
            "test_exportar_e_importar_unidades_abiertas_y_ausentes_sin_conversion",
        ),
        "evidencias": ("E-BIT-09",),
    },
    "RF-34": {
        "pruebas": _p(
            "test_gestion_duplicados.py",
            "test_claves_normalizan_espacios_y_mayusculas_sin_tildes_no_se_quitan",
            "test_detectar_duplicados_reactivo_nombre_zona_ubicacion_ausente_y_marca_ignorada",
            "test_detectar_duplicados_dentro_del_lote_incluye_todas_las_filas_implicadas",
            "test_detectar_duplicados_biblioteca_titulo_autor_codigo_y_ausentes",
        )
        + _p(
            "test_importacion.py",
            "test_leer_lote_avisa_filas_sin_nombre_o_titulo_sin_abortar_si_hay_validos",
            "test_leer_lote_detecta_duplicados_contra_existentes_y_en_el_lote_y_no_toca_el_archivo",
            "test_importacion_cancelada_o_abortada_no_escribe_ni_bitacora",
        )
        + _p(
            "test_estado_gestion.py",
            "test_estado_importacion_flujo_completo_en_bd_temporal",
        ),
        "evidencias": ("E-BIT-09",),
    },
    "RF-35": {
        "pruebas": _p(
            "test_escritura.py",
            "test_confirmar_importacion_inserta_todo_y_registra_una_sola_entrada",
            "test_fallo_inyectado_en_importacion_revierte_todos_los_registros",
        )
        + _p(
            "test_importacion.py",
            "test_importacion_confirmada_persiste_y_falla_atomicamente",
        )
        + _p(
            "test_estado_gestion.py",
            "test_estado_importacion_flujo_completo_en_bd_temporal",
        ),
        "evidencias": ("E-BIT-09",),
    },
    "RF-36": {
        "pruebas": _p(
            "test_escritura.py",
            "test_confirmar_importacion_inserta_todo_y_registra_una_sola_entrada",
            "test_confirmar_importacion_abortada_o_vacia_no_escribe_ni_bitacora",
        )
        + _p(
            "test_importacion.py",
            "test_importacion_cancelada_o_abortada_no_escribe_ni_bitacora",
        )
        + _p(
            "test_estado_gestion.py",
            "test_estado_importacion_flujo_completo_en_bd_temporal",
        ),
        "evidencias": ("E-BIT-09",),
    },
    "RF-37": {
        "pruebas": _p(
            "test_importacion.py",
            "test_leer_lote_detecta_duplicados_contra_existentes_y_en_el_lote_y_no_toca_el_archivo",
            "test_leer_lote_conserva_no_conformes_en_observaciones_con_etiquetas_y_orden_estable",
        )
        + _p(
            "test_estado_gestion.py",
            "test_estado_importacion_flujo_completo_en_bd_temporal",
            "test_estado_y_paginas_integran_importacion",
        ),
        "evidencias": ("E-BIT-09",),
    },
    "RF-38": {
        "pruebas": _p(
            "test_migracion.py",
            "test_migrar_esquema_conserva_filas_y_crea_columna_y_tablas",
            "test_migrar_esquema_es_idempotente",
            "test_init_db_invoca_la_migracion_y_conserva_datos",
            "test_reiniciar_esquema_acepta_bd_migrada",
            "test_modelos_de_bitacora_y_responsable_persisten",
            "test_esquema_007_no_anade_tablas_ni_columnas",
        ),
        "evidencias": ("E-BIT-01",),
    },
    "RF-39": {
        "pruebas": _p(
            "test_datos_consulta.py",
            "test_cargar_solo_ejecuta_select_y_no_escribe_ni_hace_commit",
            "test_el_esquema_y_las_filas_sobreviven_a_las_lecturas",
        )
        + _p(
            "test_persistencia.py",
            "test_hash_archivo_calcula_sha256_sin_modificar_el_archivo",
        ),
        "evidencias": ("E-BIT-01", "E-BIT-07"),
    },
    "RNF-1": {
        "pruebas": _p(
            "test_trazabilidad_004.py",
            "test_sin_docker_ni_dependencias_excel_nuevas",
        ),
        "evidencias": ("E-BIT-10",),
    },
    "RNF-2": {
        "pruebas": _p(
            "test_exportacion.py",
            "test_exportacion_es_pura_usa_write_only_y_no_muta_las_filas",
        )
        + _p(
            "test_importacion.py",
            "test_leer_lote_es_puro_usa_read_only_y_clasifica_la_taxonomia",
        ),
        "evidencias": ("E-BIT-10",),
    },
    "RNF-3": {
        "pruebas": _p(
            "test_estado_gestion.py",
            "test_selector_responsable_es_accesible_tokenizado_y_usable_en_movil",
            "test_estado_y_paginas_integran_importacion",
        ),
        "evidencias": ("E-BIT-01", "E-BIT-09"),
    },
    "RNF-4": {
        "pruebas": _p(
            "test_tema_contraste.py",
            "test_matriz_rnf2_texto_principal_y_secundario_sobre_fondos",
            "test_matriz_rnf4_alertas_ambar_y_rojo",
        )
        + _p(
            "test_tema_tokens.py",
            "test_sin_colores_fijos_de_un_modo_en_componentes_y_paginas",
            "test_componentes_de_aplicacion_usan_variables_css_del_tema",
        ),
        "evidencias": ("E-BIT-06",),
    },
    "RNF-5": {
        "pruebas": _p(
            "test_datos_consulta.py",
            "test_mensajes_de_error_son_en_espanol_y_sin_detalles_tecnicos",
        )
        + _p(
            "test_estado_gestion.py",
            "test_estado_importacion_flujo_completo_en_bd_temporal",
            "test_estado_exportacion_vistas_filtradas_y_limpieza",
        ),
        "evidencias": ("E-BIT-09",),
    },
    "RNF-6": {
        "pruebas": _p(
            "test_gestion_alertas.py",
            "test_alertas_es_puro_y_los_tokens_existen_en_ambos_modos",
        )
        + _p(
            "test_gestion_consumo.py",
            "test_consumo_es_puro_y_usa_decimal",
        )
        + _p(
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
            "test_exportacion.py",
            "test_exportacion_es_pura_usa_write_only_y_no_muta_las_filas",
        )
        + _p(
            "test_importacion.py",
            "test_leer_lote_es_puro_usa_read_only_y_clasifica_la_taxonomia",
        )
        + _p(
            "test_gestion_duplicados.py",
            "test_duplicados_es_puro_y_sin_dependencias_de_interfaz_ni_bd",
        )
        + _p(
            "test_componentes_aislamiento.py",
            "test_ningun_componente_importa_modulos_del_inventario",
            "test_reutilizables_consumen_variables_css_del_tema",
        )
        + _p(
            "test_trazabilidad_004.py",
            "test_matriz_rf_rnf_completa_sin_faltantes_ni_sobrantes",
        )
        + _p(
            "test_trazabilidad_007.py",
            "test_matriz_rf_rnf_completa_sin_faltantes_ni_sobrantes",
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
        )
        + _p(
            "test_trazabilidad_007.py",
            "test_matriz_rf_rnf_completa_sin_faltantes_ni_sobrantes",
        ),
        "evidencias": ("E-BIT-01",),
    },
    "RNF-8": {
        "pruebas": _p(
            "test_escritura.py",
            "test_fallo_inyectado_en_bitacora_revierte_creacion_y_edicion",
            "test_fallo_inyectado_en_descuento_revierte_cantidad_y_bitacora",
            "test_fallo_inyectado_en_importacion_revierte_todos_los_registros",
            "test_fallo_inyectado_en_renombrado_revierte_registros_y_bitacora",
        )
        + _p(
            "test_importacion.py",
            "test_leer_lote_detecta_duplicados_contra_existentes_y_en_el_lote_y_no_toca_el_archivo",
        )
        + _p(
            "test_migracion.py",
            "test_migrar_esquema_conserva_filas_y_crea_columna_y_tablas",
            "test_esquema_007_no_anade_tablas_ni_columnas",
        ),
        "evidencias": ("E-BIT-01", "E-BIT-10"),
    },
    "RNF-9": {
        "pruebas": _p(
            "test_trazabilidad_004.py",
            "test_evidencias_e_bit_01_a_10_completas",
            "test_evidencias_e_bit_referenciadas_estan_documentadas",
        )
        + _p(
            "test_tema_tokens.py",
            "test_sin_constantes_color_de_un_modo_en_componentes_y_paginas",
        ),
        "evidencias": tuple(sorted(CLAVES_E_BIT)),
    },
    "RNF-10": {
        "pruebas": _p(
            "test_trazabilidad_004.py",
            "test_sin_campos_sensibles_en_modelos_ni_estado",
        ),
        "evidencias": ("E-BIT-02",),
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
        "RF declarados en la spec difieren de 1..39: "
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
        requisito
        for requisito in sorted(RF_ESPERADOS)
        if not _pruebas_de(requisito)
    ]
    assert not sin_prueba, f"RF sin prueba explícita: {sin_prueba}"

    sin_respaldo = [
        requisito
        for requisito in sorted(REQUISITOS_ESPERADOS)
        if not _pruebas_de(requisito) and not _evidencias_de(requisito)
    ]
    assert not sin_respaldo, (
        f"Requisitos sin prueba ni evidencia E-BIT: {sin_respaldo}"
    )


def test_reglas_criticas_tienen_pruebas_explicitas_y_archivos_referenciados() -> None:
    for requisito in sorted(REGLAS_CRITICAS):
        assert _pruebas_de(requisito), (
            f"La regla crítica {requisito} no tiene pruebas explícitas"
        )

    clases_de_prueba = {
        requisito: {archivo for archivo, _funcion in _pruebas_de(requisito)}
        for requisito in REGLAS_CRITICAS
    }
    assert "test_gestion_alertas.py" in clases_de_prueba["RF-24"]
    assert "test_gestion_consumo.py" in clases_de_prueba["RF-17"]
    assert "test_gestion_bitacora.py" in clases_de_prueba["RF-5"]
    assert "test_gestion_bitacora.py" in clases_de_prueba["RF-6"]
    for requisito in ("RF-33", "RF-34", "RF-35"):
        assert "test_importacion.py" in clases_de_prueba[requisito]
    for requisito in ("RF-27", "RF-28", "RF-29", "RF-30"):
        assert "test_exportacion.py" in clases_de_prueba[requisito]

    referenciados = {
        archivo
        for requisito in REQUISITOS_ESPERADOS
        for archivo, _funcion in _pruebas_de(requisito)
    }
    huerfanos = [archivo for archivo in ARCHIVOS_SPEC_004 if archivo not in referenciados]
    assert not huerfanos, f"Archivos de prueba de la spec 004 sin referencia: {huerfanos}"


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


def test_evidencias_e_bit_referenciadas_estan_documentadas() -> None:
    assert EVIDENCIAS.is_file(), f"Falta la evidencia: {EVIDENCIAS}"
    texto = EVIDENCIAS.read_text(encoding="utf-8")
    claves = {
        clave
        for requisito in REQUISITOS_ESPERADOS
        for clave in _evidencias_de(requisito)
    }
    assert claves, "La matriz debe referenciar al menos una clave E-BIT-*"

    no_documentadas = [
        clave
        for clave in sorted(claves)
        if not re.search(rf"^###\s+{re.escape(clave)}\b", texto, re.MULTILINE)
    ]
    assert not no_documentadas, (
        "Claves E-BIT referenciadas sin sección '### E-BIT-*' en "
        f"validacion-chrome-devtools.md: {no_documentadas}"
    )


def test_evidencias_e_bit_01_a_10_completas() -> None:
    assert EVIDENCIAS.is_file(), f"Falta la evidencia: {EVIDENCIAS}"
    texto = EVIDENCIAS.read_text(encoding="utf-8")
    faltan = [
        clave
        for clave in sorted(CLAVES_E_BIT)
        if not re.search(rf"^###\s+{re.escape(clave)}\b", texto, re.MULTILINE)
    ]
    assert not faltan, (
        "Faltan secciones '### E-BIT-*' en validacion-chrome-devtools.md: "
        f"{faltan}"
    )
    assert CAPTURAS.is_dir(), f"Falta la carpeta de capturas: {CAPTURAS}"
    capturas = sorted(CAPTURAS.glob("E-BIT-*.png"))
    assert len(capturas) >= 10, (
        f"Se esperaban capturas E-BIT-* en {CAPTURAS}; hay {len(capturas)}"
    )


def test_sin_docker_ni_dependencias_excel_nuevas() -> None:
    pyproject = (RAIZ / "pyproject.toml").read_text(encoding="utf-8").lower()
    assert "docker" not in pyproject
    assert "openpyxl" in pyproject
    rxconfig = (RAIZ / "rxconfig.py").read_text(encoding="utf-8")
    assert "inventario_ibe" in rxconfig


def test_sin_campos_sensibles_en_modelos_ni_estado() -> None:
    modelos = (RAIZ / "inventario_ibe" / "models.py").read_text(encoding="utf-8").lower()
    estado = (RAIZ / "inventario_ibe" / "estado.py").read_text(encoding="utf-8").lower()
    for prohibido in ("password", "contraseña", "token", "secret", "api_key"):
        assert prohibido not in modelos
        assert prohibido not in estado


def test_esta_prueba_no_importa_reflex_ni_codigo_de_aplicacion() -> None:
    permitidos = {"__future__", "ast", "pathlib", "re"}
    ruta = Path(__file__).resolve()
    arbol = ast.parse(ruta.read_text(encoding="utf-8"), filename=str(ruta))
    for nodo in ast.walk(arbol):
        if isinstance(nodo, ast.Import):
            for alias in nodo.names:
                raiz = alias.name.split(".", 1)[0]
                assert raiz in permitidos, (
                    f"Import no permitido en test_trazabilidad_004.py: {alias.name}"
                )
        elif isinstance(nodo, ast.ImportFrom):
            assert nodo.level == 0, "No se permiten imports relativos"
            raiz = (nodo.module or "").split(".", 1)[0]
            assert raiz in permitidos, (
                f"Import no permitido en test_trazabilidad_004.py: {nodo.module}"
            )
