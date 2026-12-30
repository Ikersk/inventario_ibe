"""Matriz verificable de trazabilidad de la Spec 003 (RF-1…RF-24, RNF-1…RNF-11).

Prueba estática: lee la spec, los archivos de test y la evidencia de Chrome
DevTools sin importar `reflex` ni código de la aplicación.
"""

from __future__ import annotations

import ast
import re
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
DIR_TESTS = Path(__file__).resolve().parent
SPEC = RAIZ / "specs" / "003-modo-claro-oscuro" / "spec.md"
EVIDENCIAS = (
    RAIZ / "specs" / "003-modo-claro-oscuro" / "validacion-chrome-devtools.md"
)

RF_ESPERADOS = {f"RF-{numero}" for numero in range(1, 25)}
RNF_ESPERADOS = {f"RNF-{numero}" for numero in range(1, 12)}
REQUISITOS_ESPERADOS = RF_ESPERADOS | RNF_ESPERADOS
CLAVES_E_TEMA = {f"E-TEMA-{numero:02d}" for numero in range(1, 11)}


def _p(archivo: str, *funciones: str) -> tuple[tuple[str, str], ...]:
    return tuple((archivo, funcion) for funcion in funciones)


# Cada requisito referencia pruebas pytest existentes y/o claves E-TEMA-* que
# deben existir como sección en validacion-chrome-devtools.md.
MATRIZ: dict[str, dict[str, tuple[object, ...]]] = {
    "RF-1": {
        "pruebas": _p(
            "test_tema.py",
            "test_estados_y_etiquetas_de_tema",
            "test_normalizar_preferencia_acepta_los_tres_estados",
        ),
        "evidencias": ("E-TEMA-01", "E-TEMA-02", "E-TEMA-03"),
    },
    "RF-2": {
        "pruebas": _p(
            "test_tema.py",
            "test_normalizar_preferencia_invalida_ausente_o_tipo_inesperado_es_system",
            "test_resolver_modo_system_sigue_preferencia_del_sistema_con_claro_por_defecto",
        ),
        "evidencias": ("E-TEMA-04",),
    },
    "RF-3": {
        "pruebas": _p(
            "test_tema.py",
            "test_resolver_modo_system_sigue_preferencia_del_sistema_con_claro_por_defecto",
        ),
        "evidencias": ("E-TEMA-04", "E-TEMA-05"),
    },
    "RF-4": {
        "pruebas": _p(
            "test_tema.py",
            "test_resolver_modo_system_sigue_preferencia_del_sistema_con_claro_por_defecto",
        ),
        "evidencias": ("E-TEMA-05",),
    },
    "RF-5": {
        "pruebas": _p(
            "test_tema.py",
            "test_resolver_modo_seleccion_explicita_ignora_preferencia_del_sistema",
        ),
        "evidencias": ("E-TEMA-05",),
    },
    "RF-6": {
        "pruebas": _p(
            "test_tema_tokens.py",
            "test_componentes_de_aplicacion_usan_variables_css_del_tema",
            "test_sin_colores_fijos_de_un_modo_en_componentes_y_paginas",
        ),
        "evidencias": ("E-TEMA-03", "E-TEMA-06"),
    },
    "RF-7": {
        "pruebas": _p(
            "test_tema.py",
            "test_estados_y_etiquetas_de_tema",
            "test_script_tema_inicial_valida_clave_y_valores",
        ),
        "evidencias": ("E-TEMA-04", "E-TEMA-10"),
    },
    "RF-8": {
        "pruebas": _p(
            "test_tema.py",
            "test_normalizar_preferencia_invalida_ausente_o_tipo_inesperado_es_system",
            "test_script_tema_inicial_define_valor_por_defecto_system_y_claro",
            "test_script_tema_inicial_retira_clase_invalida_dejada_por_precarga",
        ),
        "evidencias": ("E-TEMA-04",),
    },
    "RF-9": {
        "pruebas": _p(
            "test_tema.py",
            "test_script_tema_inicial_valida_clave_y_valores",
            "test_script_tema_inicial_protege_escritura_de_localstorage",
            "test_script_tema_inicial_enmascara_lectura_invalida_ante_fallo_escritura",
        ),
        "evidencias": ("E-TEMA-04",),
    },
    "RF-10": {
        "pruebas": _p(
            "test_tema.py",
            "test_script_tema_inicial_valida_clave_y_valores",
        ),
        "evidencias": ("E-TEMA-04",),
    },
    "RF-11": {
        "pruebas": (),
        "evidencias": ("E-TEMA-05", "E-TEMA-06"),
    },
    "RF-12": {
        "pruebas": (),
        "evidencias": ("E-TEMA-01",),
    },
    "RF-13": {
        "pruebas": (),
        "evidencias": ("E-TEMA-01",),
    },
    "RF-14": {
        "pruebas": (),
        "evidencias": ("E-TEMA-02",),
    },
    "RF-15": {
        "pruebas": (),
        "evidencias": ("E-TEMA-02", "E-TEMA-03"),
    },
    "RF-16": {
        "pruebas": _p(
            "test_tema.py",
            "test_estados_y_etiquetas_de_tema",
        ),
        "evidencias": ("E-TEMA-03",),
    },
    "RF-17": {
        "pruebas": (),
        "evidencias": ("E-TEMA-03",),
    },
    "RF-18": {
        "pruebas": (),
        "evidencias": ("E-TEMA-03",),
    },
    "RF-19": {
        "pruebas": _p(
            "test_tema_tokens.py",
            "test_sin_colores_fijos_de_un_modo_en_componentes_y_paginas",
            "test_sin_constantes_color_de_un_modo_en_componentes_y_paginas",
            "test_componentes_de_aplicacion_usan_variables_css_del_tema",
            "test_paginas_tokenizadas_en_estados_y_sin_constantes_fijas",
        ),
        "evidencias": ("E-TEMA-01", "E-TEMA-02", "E-TEMA-06", "E-TEMA-08"),
    },
    "RF-20": {
        "pruebas": _p(
            "test_tema_tokens.py",
            "test_sin_colores_fijos_de_un_modo_en_componentes_y_paginas",
            "test_paginas_tokenizadas_en_estados_y_sin_constantes_fijas",
        ),
        "evidencias": ("E-TEMA-06",),
    },
    "RF-21": {
        "pruebas": _p(
            "test_tema.py",
            "test_lista_cerrada_de_29_tokens_en_ambas_paletas",
            "test_nombre_variable_y_var_css",
            "test_variables_css_tiene_root_y_html_dark_con_todos_los_tokens",
            "test_variables_css_incluye_nfpa_fijo_solo_en_root",
        )
        + _p(
            "test_tema_tokens.py",
            "test_tema_define_los_29_tokens_en_css_claro_y_oscuro",
        ),
        "evidencias": ("E-TEMA-07",),
    },
    "RF-22": {
        "pruebas": _p(
            "test_componentes_aislamiento.py",
            "test_ningun_componente_importa_modulos_del_inventario",
            "test_nfpa_badge_y_data_table_shell_no_importan_nada_del_proyecto",
            "test_marca_solo_usa_branding_como_modulo_del_proyecto",
            "test_reutilizables_consumen_variables_css_del_tema",
        )
        + _p(
            "test_tema_tokens.py",
            "test_reutilizables_usan_tokens_con_reserva_y_no_importan_tema",
        ),
        "evidencias": (),
    },
    "RF-23": {
        "pruebas": _p(
            "test_tema.py",
            "test_paleta_oscura_es_slate_y_paleta_clara_conserva_valores_propuestos",
        )
        + _p(
            "test_tema_tokens.py",
            "test_sin_colores_fijos_de_un_modo_en_componentes_y_paginas",
        ),
        "evidencias": ("E-TEMA-07", "E-TEMA-08"),
    },
    "RF-24": {
        "pruebas": _p(
            "test_tema.py",
            "test_colores_nfpa_fijos_y_neutros_de_ausencia",
        )
        + _p(
            "test_tema_contraste.py",
            "test_matriz_rnf2_estados_vacio_error_y_nfpa_ausente",
            "test_colores_nfpa_fijos_conservan_contraste_en_ambos_modos",
        )
        + _p(
            "test_tema_tokens.py",
            "test_reutilizables_usan_tokens_con_reserva_y_no_importan_tema",
        ),
        "evidencias": ("E-TEMA-06", "E-TEMA-07"),
    },
    "RNF-1": {
        "pruebas": _p(
            "test_tema.py",
            "test_modulo_no_importa_reflex_ni_toca_bd_ni_archivos",
        )
        + _p(
            "test_tema_tokens.py",
            "test_tema_es_puro_sin_import_rx",
        ),
        "evidencias": ("E-TEMA-10",),
    },
    "RNF-2": {
        "pruebas": _p(
            "test_tema_contraste.py",
            "test_matriz_rnf2_texto_principal_y_secundario_sobre_fondos",
            "test_matriz_rnf2_acento_y_selector",
            "test_matriz_rnf2_acentos_bordes_y_foco",
            "test_matriz_rnf2_estados_vacio_error_y_nfpa_ausente",
            "test_colores_nfpa_fijos_conservan_contraste_en_ambos_modos",
        ),
        "evidencias": ("E-TEMA-07",),
    },
    "RNF-3": {
        "pruebas": (),
        "evidencias": ("E-TEMA-01", "E-TEMA-02", "E-TEMA-09"),
    },
    "RNF-4": {
        "pruebas": _p(
            "test_tema.py",
            "test_script_tema_inicial_protege_escritura_de_localstorage",
            "test_script_tema_inicial_enmascara_lectura_invalida_ante_fallo_escritura",
        ),
        "evidencias": ("E-TEMA-04", "E-TEMA-05", "E-TEMA-09"),
    },
    "RNF-5": {
        "pruebas": _p(
            "test_tema.py",
            "test_estados_y_etiquetas_de_tema",
        ),
        "evidencias": ("E-TEMA-01", "E-TEMA-02", "E-TEMA-03", "E-TEMA-09"),
    },
    "RNF-6": {
        "pruebas": _p(
            "test_componentes_aislamiento.py",
            "test_ningun_componente_importa_modulos_del_inventario",
            "test_nfpa_badge_y_data_table_shell_no_importan_nada_del_proyecto",
            "test_marca_solo_usa_branding_como_modulo_del_proyecto",
            "test_reutilizables_consumen_variables_css_del_tema",
        )
        + _p(
            "test_tema_tokens.py",
            "test_tema_es_puro_sin_import_rx",
            "test_reutilizables_usan_tokens_con_reserva_y_no_importan_tema",
            "test_sin_colores_fijos_de_un_modo_en_componentes_y_paginas",
            "test_componentes_de_aplicacion_usan_variables_css_del_tema",
        )
        + _p(
            "test_tema.py",
            "test_modulo_no_importa_reflex_ni_toca_bd_ni_archivos",
        ),
        "evidencias": (),
    },
    "RNF-7": {
        "pruebas": _p(
            "test_trazabilidad_002.py",
            "test_matriz_rf_rnf_completa_sin_faltantes_ni_sobrantes",
        )
        + _p(
            "test_filtros.py",
            "test_cambiar_seccion_conserva_filtros_y_reinicia_pagina_de_la_destino",
            "test_paginar_25_filas_por_pagina_y_resumen",
        )
        + _p(
            "test_formatos.py",
            "test_bloques_detalle_reactivo_tiene_16_bloques_en_orden",
        )
        + _p(
            "test_estado_recarga.py",
            "test_cargar_inventario_recarga_ambas_secciones_tras_cambiar_bd",
        ),
        "evidencias": ("E-TEMA-10",),
    },
    "RNF-8": {
        "pruebas": _p(
            "test_trazabilidad_003.py",
            "test_matriz_rf_rnf_completa_sin_faltantes_ni_sobrantes",
            "test_pruebas_referenciadas_existen_en_archivos_de_test",
            "test_evidencias_e_tema_referenciadas_estan_documentadas",
        )
        + _p(
            "test_componentes_aislamiento.py",
            "test_los_tres_componentes_existen_y_son_ast_validos",
        ),
        "evidencias": ("E-TEMA-10",),
    },
    "RNF-9": {
        "pruebas": _p(
            "test_tema.py",
            "test_normalizar_preferencia_acepta_los_tres_estados",
            "test_razon_contraste_y_cumple_contraste",
        )
        + _p(
            "test_tema_contraste.py",
            "test_matriz_rnf2_texto_principal_y_secundario_sobre_fondos",
        )
        + _p(
            "test_tema_tokens.py",
            "test_tema_define_los_29_tokens_en_css_claro_y_oscuro",
        )
        + _p(
            "test_trazabilidad_003.py",
            "test_evidencias_e_tema_01_a_10_completas",
        ),
        "evidencias": (),
    },
    "RNF-10": {
        "pruebas": (),
        "evidencias": ("E-TEMA-10",),
    },
    "RNF-11": {
        "pruebas": _p(
            "test_trazabilidad_003.py",
            "test_evidencias_e_tema_referenciadas_estan_documentadas",
            "test_evidencias_e_tema_01_a_10_completas",
            "test_esta_prueba_no_importa_reflex_ni_codigo_de_aplicacion",
        ),
        "evidencias": tuple(sorted(CLAVES_E_TEMA)),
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
        f"RF declarados en la spec difieren de 1..24: "
        f"faltan={sorted(RF_ESPERADOS - rf_spec)}, sobran={sorted(rf_spec - RF_ESPERADOS)}"
    )
    assert rnf_spec == RNF_ESPERADOS, (
        f"RNF declarados en la spec difieren de 1..11: "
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
        f"Requisitos sin prueba ni evidencia E-TEMA: {sin_respaldo}"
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


def test_evidencias_e_tema_referenciadas_estan_documentadas() -> None:
    assert EVIDENCIAS.is_file(), f"Falta la evidencia: {EVIDENCIAS}"
    texto = EVIDENCIAS.read_text(encoding="utf-8")
    claves = {
        clave
        for requisito in REQUISITOS_ESPERADOS
        for clave in _evidencias_de(requisito)
    }
    assert claves, "La matriz debe referenciar al menos una clave E-TEMA-*"

    no_documentadas = [
        clave
        for clave in sorted(claves)
        if not re.search(rf"^###\s+{re.escape(clave)}\b", texto, re.MULTILINE)
    ]
    assert not no_documentadas, (
        "Claves E-TEMA referenciadas sin sección '### E-TEMA-*' en "
        f"validacion-chrome-devtools.md: {no_documentadas}"
    )


def test_evidencias_e_tema_01_a_10_completas() -> None:
    assert EVIDENCIAS.is_file(), f"Falta la evidencia: {EVIDENCIAS}"
    texto = EVIDENCIAS.read_text(encoding="utf-8")
    faltan = [
        clave
        for clave in sorted(CLAVES_E_TEMA)
        if not re.search(rf"^###\s+{re.escape(clave)}\b", texto, re.MULTILINE)
    ]
    assert not faltan, (
        "Faltan secciones '### E-TEMA-*' en validacion-chrome-devtools.md: "
        f"{faltan}"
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
                    f"Import no permitido en test_trazabilidad_003.py: {alias.name}"
                )
        elif isinstance(nodo, ast.ImportFrom):
            assert nodo.level == 0, "No se permiten imports relativos"
            raiz = (nodo.module or "").split(".", 1)[0]
            assert raiz in permitidos, (
                f"Import no permitido en test_trazabilidad_003.py: {nodo.module}"
            )
