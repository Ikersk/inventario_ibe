"""Pruebas de los impactos de bitácora puros (RF-5, RF-6, RNF-6).

La bitácora registra cada movimiento como texto legible en español; la fecha y
hora entra siempre por parámetro `hoy`, sin leer el reloj en las funciones puras.
"""

from __future__ import annotations

import inspect
from datetime import datetime
from pathlib import Path

from inventario_ibe.gestion import bitacora
from inventario_ibe.gestion.bitacora import (
    LIMPIEZA_CAMBIO,
    LIMPIEZA_PROCEDER,
    LIMPIEZA_VACIO,
    MENSAJE_HISTORIAL_CAMBIO,
    MENSAJE_HISTORIAL_VACIO,
    NOMBRE_REGISTRO_LIMPIEZA,
    TIPO_ACCION_LIMPIEZA,
    TIPO_REGISTRO_LIMPIEZA,
    TIPOS_ACCION,
    ResultadoLimpieza,
    datos_entrada_catalogo,
    datos_entrada_limpieza,
    evaluar_limpieza_historial,
    impacto_catalogo,
    impacto_creacion,
    impacto_descuento,
    impacto_edicion,
    impacto_eliminacion,
    impacto_importacion,
    impacto_limpieza,
    instantanea,
    mensaje_limpieza_historial,
    puede_limpiar_historial,
)
from inventario_ibe.gestion.catalogos import definicion_catalogo

FECHA = datetime(2026, 1, 2, 3, 4, 5)
OTRA_FECHA = datetime(2026, 12, 31, 23, 59, 58)


def test_tipos_de_accion_son_una_lista_cerrada_en_espanol() -> None:
    assert TIPOS_ACCION == (
        "creación",
        "edición",
        "edición de catálogo",
        "descuento",
        "eliminación",
        "importación",
        "limpieza de historial",
    )
    assert len(set(TIPOS_ACCION)) == len(TIPOS_ACCION)
    # No existe un tipo de acción para borrar valores de catálogo (RF-4, RF-7).
    assert all("eliminación de catálogo" != tipo for tipo in TIPOS_ACCION)
    assert TIPOS_ACCION[-1] == TIPO_ACCION_LIMPIEZA == "limpieza de historial"


def test_impacto_limpieza_usa_singular_y_plural_en_espanol() -> None:
    assert impacto_limpieza(1) == "1 entrada eliminada del historial"
    assert impacto_limpieza(2) == "2 entradas eliminadas del historial"
    assert impacto_limpieza(5000) == "5000 entradas eliminadas del historial"
    assert impacto_limpieza(0) == "0 entradas eliminadas del historial"


def test_mensaje_limpieza_historial_usa_singular_y_plural() -> None:
    assert mensaje_limpieza_historial(1) == (
        "Se eliminará 1 entrada del historial."
    )
    assert mensaje_limpieza_historial(3) == (
        "Se eliminarán 3 entradas del historial."
    )
    assert mensaje_limpieza_historial(5000) == (
        "Se eliminarán 5000 entradas del historial."
    )
    assert mensaje_limpieza_historial(0) == (
        "Se eliminarán 0 entradas del historial."
    )
    for total in (0, 1, 2, 5000):
        assert "irreversible" not in mensaje_limpieza_historial(total).lower()


def test_puede_limpiar_historial_exige_carga_y_entradas() -> None:
    assert puede_limpiar_historial(True, 1) is True
    assert puede_limpiar_historial(True, 3) is True
    assert puede_limpiar_historial(True, 0) is False
    assert puede_limpiar_historial(False, 3) is False
    assert puede_limpiar_historial(False, 0) is False
    assert puede_limpiar_historial(True, -2) is False


def test_datos_entrada_limpieza_tiene_los_campos_de_rf_12() -> None:
    assert TIPO_ACCION_LIMPIEZA == "limpieza de historial"
    assert TIPO_REGISTRO_LIMPIEZA == "historial"
    assert NOMBRE_REGISTRO_LIMPIEZA == "Todas las entradas"

    assert datos_entrada_limpieza(1) == {
        "tipo_accion": "limpieza de historial",
        "tipo_registro": "historial",
        "nombre_registro": "Todas las entradas",
        "impacto": "1 entrada eliminada del historial",
    }
    assert datos_entrada_limpieza(12) == {
        "tipo_accion": "limpieza de historial",
        "tipo_registro": "historial",
        "nombre_registro": "Todas las entradas",
        "impacto": "12 entradas eliminadas del historial",
    }


def test_evaluar_limpieza_historial_vacio_y_negativo_es_vacio() -> None:
    assert MENSAJE_HISTORIAL_VACIO == "El historial ya está vacío."

    for total in (0, -1):
        resultado = evaluar_limpieza_historial(total, 3)
        assert isinstance(resultado, ResultadoLimpieza)
        assert resultado.estado == LIMPIEZA_VACIO
        assert resultado.total_actual == 0
        assert resultado.total_eliminado is None
        assert resultado.mensaje == MENSAJE_HISTORIAL_VACIO


def test_evaluar_limpieza_historial_procede_sin_conteo_esperado_o_coincidente() -> None:
    sin_esperado = evaluar_limpieza_historial(5, None)
    assert sin_esperado == ResultadoLimpieza(
        estado=LIMPIEZA_PROCEDER,
        total_actual=5,
        total_eliminado=5,
        mensaje=None,
    )

    coincidente = evaluar_limpieza_historial(5, 5)
    assert coincidente == ResultadoLimpieza(
        estado=LIMPIEZA_PROCEDER,
        total_actual=5,
        total_eliminado=5,
        mensaje=None,
    )


def test_evaluar_limpieza_historial_detecta_cambio_de_conteo() -> None:
    assert MENSAJE_HISTORIAL_CAMBIO == "El historial cambió. Vuelve a intentarlo."

    resultado = evaluar_limpieza_historial(7, 5)
    assert resultado == ResultadoLimpieza(
        estado=LIMPIEZA_CAMBIO,
        total_actual=7,
        total_eliminado=None,
        mensaje=MENSAJE_HISTORIAL_CAMBIO,
    )


def test_impacto_catalogo_incluye_grafias_y_entidad_singular_o_plural() -> None:
    zona = definicion_catalogo("zona")
    biblioteca = definicion_catalogo("categoria_biblioteca")
    assert zona is not None and biblioteca is not None

    assert impacto_catalogo(zona, "nevera", "Nevera", 263) == (
        "Valor anterior: «nevera» · Valor nuevo: «Nevera» · "
        "263 reactivos actualizados"
    )
    assert impacto_catalogo(zona, "nevera", "Nevera", 1) == (
        "Valor anterior: «nevera» · Valor nuevo: «Nevera» · "
        "1 reactivo actualizado"
    )
    assert impacto_catalogo(biblioteca, "Biología celular", "Biología", 12) == (
        "Valor anterior: «Biología celular» · Valor nuevo: «Biología» · "
        "12 materiales bibliográficos actualizados"
    )
    assert impacto_catalogo(biblioteca, "Biología celular", "Biología", 1) == (
        "Valor anterior: «Biología celular» · Valor nuevo: «Biología» · "
        "1 material bibliográfico actualizado"
    )


def test_datos_entrada_catalogo_tiene_los_campos_de_rf_12() -> None:
    zona = definicion_catalogo("zona")
    biblioteca = definicion_catalogo("categoria_biblioteca")
    assert zona is not None and biblioteca is not None

    entrada = datos_entrada_catalogo(zona, "nevera", "Nevera", 263)

    assert entrada == {
        "tipo_accion": "edición de catálogo",
        "tipo_registro": "catálogo",
        "nombre_registro": "Zona: nevera",
        "impacto": (
            "Valor anterior: «nevera» · Valor nuevo: «Nevera» · "
            "263 reactivos actualizados"
        ),
    }
    assert "eliminación" not in entrada["tipo_accion"].lower()

    entrada_biblioteca = datos_entrada_catalogo(
        biblioteca, "Biología celular", "Biología", 12
    )
    assert entrada_biblioteca["nombre_registro"] == (
        "Categoría de material bibliográfico: Biología celular"
    )
    assert entrada_biblioteca["tipo_registro"] == "catálogo"
    assert entrada_biblioteca["tipo_accion"] == "edición de catálogo"
    assert "12 materiales bibliográficos actualizados" in entrada_biblioteca["impacto"]


def test_impacto_creacion_lista_valores_guardados_y_usa_hoy_por_parametro() -> None:
    valores = {
        "id": 7,
        "_fila": 12,
        "zona": "Nevera",
        "ubicacion": "Nevera 2",
        "nombre": "Agua destilada",
        "cantidad": 1.5,
        "unidad": "L",
        "stock_minimo": 0.5,
        "observaciones": None,
    }

    texto = impacto_creacion(valores, FECHA)

    assert "Creación el 02/01/2026 03:04:05" in texto
    assert "Zona: Nevera" in texto
    assert "Nombre: Agua destilada" in texto
    assert "Cantidad: 1.5" in texto
    assert "Unidad: L" in texto
    assert "Stock mínimo: 0.5" in texto
    # Campos ausentes e internos no ensucian el impacto legible.
    assert "Observaciones" not in texto
    assert "id:" not in texto
    assert "_fila" not in texto

    otro_texto = impacto_creacion(valores, OTRA_FECHA)
    assert otro_texto != texto
    assert "31/12/2026 23:59:58" in otro_texto


def test_impacto_creacion_de_biblioteca_usa_titulo() -> None:
    texto = impacto_creacion(
        {
            "id": 3,
            "titulo": "Fisiología general",
            "autor": "A. Autor",
            "categoria": "Biología celular",
            "codigo": "BIO-1",
            "estado_prestamo": "disponible",
        },
        FECHA,
    )

    assert "Título: Fisiología general" in texto
    assert "Autor: A. Autor" in texto
    assert "Código: BIO-1" in texto
    assert "Estado de préstamo: disponible" in texto


def test_impacto_edicion_solo_incluye_campos_modificados() -> None:
    cambios = {
        "unidad": ("ml", "ml"),
        "cantidad": (500.0, 499.9),
        "stock_minimo": (None, 50.0),
    }

    texto = impacto_edicion(cambios)

    assert "Campos modificados" in texto
    assert "Cantidad: 500 → 499.9" in texto
    assert "Stock mínimo: Sin dato → 50" in texto
    assert "Unidad" not in texto

    assert impacto_edicion({"nombre": ("A", "A")}) == "Sin cambios."


def test_impacto_descuento_incluye_anterior_descontada_resultante_y_unidad() -> None:
    texto = impacto_descuento(500.0, 0.1, 499.9, "ml")

    assert "Descuento de consumo" in texto
    assert "Cantidad anterior: 500 ml" in texto
    assert "Cantidad descontada: 0.1 ml" in texto
    assert "Cantidad resultante: 499.9 ml" in texto

    sin_unidad = impacto_descuento(2, 1, 1, None)
    assert "Cantidad anterior: 2" in sin_unidad
    assert "Cantidad descontada: 1" in sin_unidad
    assert "Cantidad resultante: 1" in sin_unidad
    assert "None" not in sin_unidad


def test_impacto_eliminacion_conserva_instantanea_completa_del_registro() -> None:
    fila = {
        "id": 9,
        "_fila": 4,
        "zona": "Estantes",
        "ubicacion": None,
        "categoria": "Ácidos",
        "nombre": "Ácido bórico",
        "marca": None,
        "formula": "H3BO3",
        "etiqueta": None,
        "estado_fisico": "Sólido",
        "cantidad": 250.0,
        "unidad": "g",
        "concentracion_valor": None,
        "concentracion_unidad": None,
        "recipiente": None,
        "observaciones": "Nota",
        "nro_envases": 2,
        "nfpa_salud": 2,
        "nfpa_inflamabilidad": 0,
        "nfpa_reactividad": 1,
        "nfpa_especifico": None,
        "stock_minimo": None,
    }

    copia = instantanea(fila)

    assert "id" not in copia
    assert "_fila" not in copia
    assert "stock_minimo" in copia
    assert copia["nombre"] == "Ácido bórico"
    assert copia["ubicacion"] is None
    assert copia is not fila
    copia["nombre"] = "Otro"
    assert fila["nombre"] == "Ácido bórico"

    texto = impacto_eliminacion(instantanea(fila))

    assert "Eliminación del registro" in texto
    assert "Nombre: Ácido bórico" in texto
    assert "Stock mínimo: Sin dato" in texto
    assert "Ubicación: Sin dato" in texto
    assert "Observaciones: Nota" in texto
    assert "id:" not in texto
    assert "_fila" not in texto


def test_impacto_importacion_incluye_archivo_y_conteos_del_resumen() -> None:
    resumen = {
        "leidas": 12,
        "validas": 10,
        "avisos": 2,
        "duplicadas": 1,
        "registradas": 10,
    }

    texto = impacto_importacion("lote-nuevo.xlsx", resumen)

    assert "lote-nuevo.xlsx" in texto
    assert "filas leídas: 12" in texto
    assert "válidas: 10" in texto
    assert "avisos: 2" in texto
    assert "duplicadas: 1" in texto
    assert "registradas: 10" in texto

    # También admite listas de avisos/duplicados y claves en singular/plural.
    texto_listas = impacto_importacion(
        "lote.xlsx",
        {
            "leidas": 3,
            "validas": 2,
            "avisos": ["sin nombre", "valor no conforme"],
            "duplicados": ["fila 2"],
            "registros": [{"nombre": "A"}, {"nombre": "B"}],
        },
    )
    assert "avisos: 2" in texto_listas
    assert "duplicadas: 1" in texto_listas
    assert "registradas: 2" in texto_listas


def test_modulo_es_puro_sin_reloj_ni_dependencias_de_bd_ui() -> None:
    fuente = Path(inspect.getfile(bitacora)).read_text(encoding="utf-8")

    for prohibido in (
        "datetime.now",
        "datetime.utcnow",
        "date.today",
        "time.time",
        "import reflex",
        "from reflex",
        "sqlalchemy",
        "inventario_ibe.models",
        "inventario_ibe.db",
    ):
        assert prohibido not in fuente
