"""Matriz verificable de trazabilidad de requisitos funcionales a pruebas pytest."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path


# Cada valor es el nombre de una prueba existente (sin exigir que pytest use una
# ruta concreta). Se incluyen pruebas unitarias y de extremo a extremo donde aplica.
RF_A_PRUEBAS = {
    "RF-1": ("test_resolver_hojas_tolera_espacios_finales",),
    "RF-2": ("test_resolver_hojas_ignora_hojas_desconocidas",),
    "RF-3": ("test_integracion_excel_real_persiste_conteos_literalidad_y_reproducibilidad",),
    "RF-4": ("test_meson_3_usa_la_clasificacion_como_categoria_y_no_hereda_ubicacion",),
    "RF-5": ("test_la_columna_de_prestamos_se_ignora_por_completo",),
    "RF-6": ("test_doce_filas_solo_ubicacion_fijan_la_ubicacion",),
    "RF-7": (
        "test_integracion_excel_real_persiste_conteos_literalidad_y_reproducibilidad",
        "test_literalidad_de_cantidades_y_nfpa",
    ),
    "RF-8": ("test_texto_mostrado_recorta_espacio_duro",),
    "RF-9": ("test_tres_variantes_de_categoria_colapsan_en_la_mas_frecuente",),
    "RF-10": ("test_dos_cargas_reemplazan_idempotentemente_y_descartan_fila_interna",),
    "RF-11": ("test_sustitucion_total_elimina_registros_que_ya_no_llegan",),
    "RF-12": ("test_lectura_durante_reemplazo_observa_el_inventario_anterior",),
    "RF-13": ("test_libro_real_procesa_y_coincide_con_la_referencia",),
    "RF-14": ("test_libro_con_totales_distintos_carga_y_avisa_por_hoja",),
    "RF-15": ("test_falta_una_hoja_reconocida_aborta",),
    "RF-16": ("test_tres_filas_duplicadas_generan_tres_avisos_y_se_conservan",),
    "RF-17": ("test_fila_sin_nombre_con_otros_datos_avisa_y_no_genera_registro",),
    "RF-18": ("test_informe_muestra_conteos_referencia_avisos_causa_y_hashes",),
    "RF-19": (
        "test_integracion_excel_real_persiste_conteos_literalidad_y_reproducibilidad",
        "test_cli_carga_libro_sintetico_y_no_modifica_el_original",
    ),
    "RF-20": ("test_unir_cabeceras_dos_filas",),
    "RF-21": (
        "test_parsear_concentracion_unidades_y_aliases",
        "test_parsear_concentracion_rechaza_valores_no_simples",
        "test_integracion_excel_real_persiste_conteos_literalidad_y_reproducibilidad",
    ),
    "RF-22": (
        "test_extraer_nfpa_candidatos_y_residuo_unico",
        "test_extraer_sustancias_guarda_niveles_nfpa_y_orden_de_descripciones",
        "test_integracion_excel_real_persiste_conteos_literalidad_y_reproducibilidad",
    ),
    "RF-23": (
        "test_estado_fisico_canonico_y_conservacion_del_origen",
        "test_integracion_excel_real_persiste_conteos_literalidad_y_reproducibilidad",
    ),
    "RF-24": (
        "test_categorias_explicitas_y_categorias_abiertas_normalizadas",
        "test_integracion_excel_real_persiste_conteos_literalidad_y_reproducibilidad",
    ),
    "RF-25": (
        "test_normaliza_marca_y_extrae_marca_de_etiqueta",
        "test_integracion_excel_real_persiste_conteos_literalidad_y_reproducibilidad",
    ),
    "RF-26": (
        "test_normaliza_recipiente_y_conserva_solo_los_detalles_aprobados",
        "test_detalles_recipiente_se_añaden_al_final_de_observaciones",
        "test_integracion_excel_real_persiste_conteos_literalidad_y_reproducibilidad",
    ),
}

RF_ESPERADOS = {f"RF-{numero}" for numero in range(1, 27)}


def test_rf_1_a_rf_26_tienen_al_menos_una_prueba_pytest_existente():
    """Exige claves completas en la matriz y nodeids que pytest pueda recopilar."""
    raiz_proyecto = Path(__file__).resolve().parents[1]
    recopilacion = subprocess.run(
        [sys.executable, "-m", "pytest", "--collect-only", "-q"],
        cwd=raiz_proyecto,
        check=False,
        capture_output=True,
        text=True,
    )
    assert recopilacion.returncode == 0, recopilacion.stdout + recopilacion.stderr
    nodeids = recopilacion.stdout.splitlines()

    faltan_requisitos = RF_ESPERADOS - RF_A_PRUEBAS.keys()
    sobran_requisitos = RF_A_PRUEBAS.keys() - RF_ESPERADOS
    assert not faltan_requisitos, f"RF sin clave en RF_A_PRUEBAS: {sorted(faltan_requisitos)}"
    assert not sobran_requisitos, f"Claves no previstas en RF_A_PRUEBAS: {sorted(sobran_requisitos)}"

    sin_prueba = []
    para_revisar = {}
    for requisito in sorted(RF_ESPERADOS):
        nombres = RF_A_PRUEBAS[requisito]
        if not nombres:
            sin_prueba.append(requisito)
            continue
        existentes = [
            nombre
            for nombre in nombres
            if any(nodeid.endswith(f"::{nombre}") for nodeid in nodeids)
        ]
        if not existentes:
            sin_prueba.append(requisito)
            para_revisar[requisito] = nombres

    assert not sin_prueba, (
        f"Requisitos sin al menos una prueba recopilada: {sin_prueba}; "
        f"nombres no encontrados: {para_revisar}"
    )
