"""Pruebas de lectura del lote `.xlsx` en formato simple de una fila (RF-33, RF-34).

Usan libros sintéticos creados con la fixture `crear_libro` en `tmp_path` y nunca
abren el libro original del laboratorio ni la base de datos real.
"""

from __future__ import annotations

import ast
import inspect
from datetime import datetime
from pathlib import Path

import pytest

from inventario_ibe.gestion import exportacion, importacion
from inventario_ibe.gestion.exportacion import COLUMNAS_BIBLIOTECA, COLUMNAS_REACTIVOS
from inventario_ibe.gestion.importacion import (
    RESULTADOS_IMPORTACION,
    clasificar_resultado,
    leer_lote,
)


def _cabeceras_reactivos(*, con_desconocida: bool = True) -> list[str]:
    cabeceras = [encabezado for _campo, encabezado in COLUMNAS_REACTIVOS]
    if con_desconocida:
        cabeceras = [*cabeceras, "Columna desconocida"]
    return cabeceras


def _cabeceras_biblioteca(*, con_desconocida: bool = True) -> list[str]:
    cabeceras = [encabezado for _campo, encabezado in COLUMNAS_BIBLIOTECA]
    if con_desconocida:
        cabeceras = [*cabeceras, "Columna desconocida"]
    return cabeceras


def _valores_reactivo(**cambios: object) -> dict[str, object]:
    valores: dict[str, object] = {
        campo: None for campo, _encabezado in COLUMNAS_REACTIVOS
    }
    valores.update(
        {
            "nombre": "Ácido clorhídrico",
            "formula": "HCl",
            "zona": "Nevera",
            "ubicacion": "Nevera 2",
            "categoria": "Ácidos",
            "marca": "Sigma",
            "etiqueta": "N1",
            "estado_fisico": "Líquido",
            "cantidad": 1.08,
            "unidad": "kg",
            "concentracion_valor": 2.5,
            "concentracion_unidad": "mM",
            "recipiente": "Frasco",
            "observaciones": "Nota",
            "nro_envases": 3,
            "stock_minimo": 0.5,
            "nfpa_salud": 3,
            "nfpa_inflamabilidad": 0,
            "nfpa_reactividad": 1,
            "nfpa_especifico": "Corrosivo",
            "estado_alerta": "Agotado",
        }
    )
    valores.update(cambios)
    return valores


def _valores_biblioteca(**cambios: object) -> dict[str, object]:
    valores: dict[str, object] = {
        campo: None for campo, _encabezado in COLUMNAS_BIBLIOTECA
    }
    valores.update(
        {
            "titulo": "Biología celular",
            "autor": "Alberts",
            "categoria": "Biología celular",
            "codigo": "BC-1",
            "estado_prestamo": "prestado",
        }
    )
    valores.update(cambios)
    return valores


def _fila_reactivo(**cambios: object) -> list[object]:
    valores = _valores_reactivo(**cambios)
    return [valores[campo] for campo, _ in COLUMNAS_REACTIVOS] + ["ignorado"]


def _fila_biblioteca(**cambios: object) -> list[object]:
    valores = _valores_biblioteca(**cambios)
    return [valores[campo] for campo, _ in COLUMNAS_BIBLIOTECA] + ["ignorado"]


def _registro_reactivo(registro: dict[str, object]) -> dict[str, object]:
    return {
        campo: registro[campo]
        for campo, _ in COLUMNAS_REACTIVOS
        if campo != "estado_alerta"
    }


def _registro_biblioteca(registro: dict[str, object]) -> dict[str, object]:
    return {campo: registro[campo] for campo, _ in COLUMNAS_BIBLIOTECA}


def test_leer_lote_valido_reconoce_hojas_y_encabezados_recortados_y_alias_de_exportacion(
    crear_libro,
) -> None:
    cabeceras_reactivos = [f"  {cabecera}  " for cabecera in _cabeceras_reactivos()]
    # Sin tildes y en mayúsculas también se reconocen (clave_columna).
    cabeceras_reactivos[4] = "CATEGORIA"
    cabeceras_biblioteca = [f" {cabecera}" for cabecera in _cabeceras_biblioteca()]

    ruta = crear_libro(
        {
            " Reactivos ": [cabeceras_reactivos, _fila_reactivo()],
            " Biblioteca ": [cabeceras_biblioteca, _fila_biblioteca()],
        },
        nombre="lote_valido.xlsx",
    )

    resumen = leer_lote(ruta)

    assert resumen.abortada_causa is None
    assert resumen.abortada_tipo is None
    assert resumen.leidas == 2
    assert resumen.validas == 2
    assert resumen.avisos == 0
    assert resumen.duplicados == 0
    assert len(resumen.registros) == 2

    reactivo, biblioteca = resumen.registros
    assert reactivo["_fila"] == 2
    assert _registro_reactivo(reactivo) == {
        campo: valor
        for campo, valor in _valores_reactivo().items()
        if campo != "estado_alerta"
    }
    assert "estado_alerta" not in reactivo
    assert reactivo["cantidad"] == 1.08
    assert reactivo["stock_minimo"] == 0.5
    assert reactivo["nfpa_salud"] == 3
    assert reactivo["estado_fisico"] == "Líquido"
    assert "id" not in reactivo

    assert biblioteca["_fila"] == 2
    assert _registro_biblioteca(biblioteca) == {
        "titulo": "Biología celular",
        "autor": "Alberts",
        "categoria": "Biología celular",
        "codigo": "BC-1",
        # El estado de préstamo de la columna derivada se ignora.
        "estado_prestamo": "disponible",
    }


def test_leer_lote_admite_una_sola_hoja_y_columnas_opcionales_ausentes(crear_libro) -> None:
    ruta = crear_libro(
        {
            "Reactivos": [[" Nombre ", "Zona"], ["Agua destilada", "Nevera"]],
            "Biblioteca": [["TÍTULO"], ["Libro único"]],
        }
    )

    resumen = leer_lote(ruta)

    assert resumen.abortada_causa is None
    assert resumen.leidas == 2
    assert resumen.validas == 2
    reactivo, biblioteca = resumen.registros
    assert reactivo["nombre"] == "Agua destilada"
    assert reactivo["zona"] == "Nevera"
    for campo in (
        "formula",
        "ubicacion",
        "categoria",
        "marca",
        "etiqueta",
        "estado_fisico",
        "cantidad",
        "unidad",
        "concentracion_valor",
        "concentracion_unidad",
        "recipiente",
        "observaciones",
        "nro_envases",
        "stock_minimo",
        "nfpa_salud",
        "nfpa_inflamabilidad",
        "nfpa_reactividad",
        "nfpa_especifico",
    ):
        assert reactivo[campo] is None
    assert biblioteca == {
        "_fila": 2,
        "titulo": "Libro único",
        "autor": None,
        "categoria": None,
        "codigo": None,
        "estado_prestamo": "disponible",
    }

    # Solo la hoja Biblioteca, sin la columna Zona ni siquiera en Reactivos.
    ruta_solo_biblioteca = crear_libro(
        {"Biblioteca": [["Título"], ["Otro libro"]]},
        nombre="solo_biblioteca.xlsx",
    )
    resumen = leer_lote(ruta_solo_biblioteca)
    assert resumen.abortada_causa is None
    assert resumen.validas == 1

    ruta_solo_reactivos = crear_libro(
        {"Reactivos": [["Nombre"], ["Solo nombre"]]},
        nombre="solo_reactivos.xlsx",
    )
    resumen = leer_lote(ruta_solo_reactivos)
    assert resumen.abortada_causa is None
    assert resumen.validas == 1
    assert resumen.registros[0]["zona"] is None


def test_leer_lote_aborta_por_archivo_inexistente_corrupto_o_tamano(
    crear_libro, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    resumen = leer_lote(tmp_path / "no_existe.xlsx")
    assert resumen.abortada_tipo == "archivo"
    assert "archivo" in (resumen.abortada_causa or "").lower()
    assert resumen.registros == []

    corrupto = tmp_path / "corrupto.xlsx"
    corrupto.write_bytes(b"esto no es un libro de Excel")
    resumen = leer_lote(corrupto)
    assert resumen.abortada_tipo == "archivo"
    assert "archivo" in (resumen.abortada_causa or "").lower()
    assert "Traceback" not in (resumen.abortada_causa or "")
    assert resumen.validas == 0

    ruta = crear_libro({"Reactivos": [["Nombre"], ["Agua"]]}, nombre="grande.xlsx")
    monkeypatch.setattr(importacion, "LIMITE_TAMANO_BYTES", 10)
    resumen = leer_lote(ruta)
    assert resumen.abortada_tipo == "archivo"
    causa = (resumen.abortada_causa or "").lower()
    assert "archivo" in causa
    assert "límite" in causa or "tamaño" in causa
    assert resumen.registros == []


def test_leer_lote_aborta_sin_hoja_reconocida_y_sin_columna_obligatoria(crear_libro) -> None:
    resumen = leer_lote(
        crear_libro(
            {"Otra": [["Nombre"], ["Agua"]]},
            nombre="sin_hoja.xlsx",
        )
    )
    assert resumen.abortada_tipo == "hoja"
    causa = (resumen.abortada_causa or "").lower()
    assert "hoja" in causa
    assert "reactivos" in causa and "biblioteca" in causa
    assert resumen.registros == []

    resumen = leer_lote(
        crear_libro(
            {"Reactivos": [["Zona", "Cantidad"], ["Nevera", 1]]},
            nombre="sin_nombre.xlsx",
        )
    )
    assert resumen.abortada_tipo == "columna"
    causa = resumen.abortada_causa or ""
    assert "columna" in causa.lower()
    assert "Reactivos" in causa and "Nombre" in causa
    assert resumen.registros == []

    resumen = leer_lote(
        crear_libro(
            {"Biblioteca": [["Autor"], ["Alberts"]]},
            nombre="sin_titulo.xlsx",
        )
    )
    assert resumen.abortada_tipo == "columna"
    causa = resumen.abortada_causa or ""
    assert "Biblioteca" in causa and "Título" in causa
    assert resumen.registros == []

    # Una hoja reconocida inválida aborta el lote completo aunque la otra sea válida.
    resumen = leer_lote(
        crear_libro(
            {
                "Reactivos": [["Nombre"], ["Agua"]],
                "Biblioteca": [["Autor"], ["Alberts"]],
            },
            nombre="mixto_invalido.xlsx",
        )
    )
    assert resumen.abortada_tipo == "columna"
    assert resumen.registros == []


def test_leer_lote_aborta_si_no_queda_ningun_registro_valido_y_avisa_sin_nombre(
    crear_libro,
) -> None:
    ruta = crear_libro(
        {
            "Reactivos": [
                ["Nombre", "Cantidad"],
                [None, 1],
                ["   ", 2],
                [None, None],
            ]
        },
        nombre="sin_validos.xlsx",
    )

    resumen = leer_lote(ruta)

    assert resumen.abortada_tipo == "registros"
    assert "registro" in (resumen.abortada_causa or "").lower()
    assert resumen.validas == 0
    assert resumen.leidas == 2
    assert resumen.avisos == 2
    assert len(resumen.detalle_avisos) == 2
    assert [aviso.fila for aviso in resumen.detalle_avisos] == [2, 3]
    assert all(aviso.tipo == "fila_sin_nombre" for aviso in resumen.detalle_avisos)
    assert resumen.registros == []

    # Un libro sin filas de datos también aborta por ausencia de registros.
    resumen = leer_lote(
        crear_libro(
            {"Reactivos": [["Nombre"]]},
            nombre="solo_cabecera.xlsx",
        )
    )
    assert resumen.abortada_tipo == "registros"
    assert resumen.leidas == 0
    assert resumen.validas == 0


def test_leer_lote_avisa_filas_sin_nombre_o_titulo_sin_abortar_si_hay_validos(
    crear_libro,
) -> None:
    ruta = crear_libro(
        {
            "Reactivos": [
                ["Nombre", "Cantidad", "Zona"],
                ["Agua", 5, "Nevera"],
                [None, 7, "Nevera"],
            ],
            "Biblioteca": [
                ["Título", "Autor"],
                ["Libro válido", "Autor"],
                [None, "Autor sin título"],
            ],
        },
        nombre="con_avisos.xlsx",
    )

    resumen = leer_lote(ruta)

    assert resumen.abortada_causa is None
    assert resumen.leidas == 4
    assert resumen.validas == 2
    assert resumen.avisos == 2
    assert [(aviso.hoja, aviso.fila, aviso.tipo) for aviso in resumen.detalle_avisos] == [
        ("Reactivos", 3, "fila_sin_nombre"),
        ("Biblioteca", 3, "fila_sin_titulo"),
    ]
    assert [registro.get("nombre") or registro.get("titulo") for registro in resumen.registros] == [
        "Agua",
        "Libro válido",
    ]
    assert resumen.registros[0]["cantidad"] == 5
    assert "no tiene nombre" in resumen.detalle_avisos[0].mensaje.lower()
    assert "no tiene título" in resumen.detalle_avisos[1].mensaje.lower()


def test_leer_lote_conserva_no_conformes_en_observaciones_con_etiquetas_y_orden_estable(
    crear_libro,
) -> None:
    ruta = crear_libro(
        {
            "Reactivos": [
                _cabeceras_reactivos(),
                _fila_reactivo(
                    observaciones=" nota   previa, ",
                    cantidad="1L=1,08kg",
                    unidad="gal",
                    concentracion_valor="razón 1:2",
                    concentracion_unidad="desconocida",
                    stock_minimo="-3",
                    nro_envases="2.0",
                    nfpa_salud="corrosivo",
                    nfpa_inflamabilidad="1e3",
                    nfpa_reactividad="-1",
                    estado_fisico="mezcla",
                    estado_alerta="Agotado",
                ),
            ]
        },
        nombre="no_conformes.xlsx",
    )

    resumen = leer_lote(ruta)

    assert resumen.abortada_causa is None
    assert resumen.validas == 1
    registro = resumen.registros[0]
    assert registro["observaciones"] == (
        "nota previa; Cantidad: 1L=1,08kg; Concentración: razón 1:2; "
        "Stock mínimo: -3; Envases: 2.0; "
        "NFPA salud: corrosivo; NFPA inflamabilidad: 1e3; NFPA reactividad: -1; "
        "Estado físico: mezcla"
    )
    for campo in (
        "cantidad",
        "concentracion_valor",
        "stock_minimo",
        "nro_envases",
        "nfpa_salud",
        "nfpa_inflamabilidad",
        "nfpa_reactividad",
        "estado_fisico",
    ):
        assert registro[campo] is None
    # Las unidades abiertas se aceptan tal cual (sin lista cerrada ni aviso).
    assert registro["unidad"] == "gal"
    assert registro["concentracion_unidad"] == "desconocida"
    # No se convierte nada a la fuerza; los textos válidos se conservan.
    assert registro["nombre"] == "Ácido clorhídrico"
    assert registro["formula"] == "HCl"
    assert registro["zona"] == "Nevera"

    assert resumen.avisos == 8
    assert len(resumen.detalle_avisos) == 8
    assert all(aviso.tipo == "valor_no_conforme" for aviso in resumen.detalle_avisos)
    assert {aviso.fila for aviso in resumen.detalle_avisos} == {2}
    assert {aviso.campo for aviso in resumen.detalle_avisos} == {
        "cantidad",
        "concentracion_valor",
        "stock_minimo",
        "nro_envases",
        "nfpa_salud",
        "nfpa_inflamabilidad",
        "nfpa_reactividad",
        "estado_fisico",
    }
    assert "Cantidad" in resumen.detalle_avisos[0].mensaje
    assert "observaciones" in resumen.detalle_avisos[0].mensaje.lower()


def test_leer_lote_convierte_valores_validos_en_texto_segun_gramatica_y_puro(
    crear_libro,
) -> None:
    ruta = crear_libro(
        {
            "Reactivos": [
                ["Nombre", "Zona", "Cantidad", "Unidad", "Concentración",
                 "Unidad de concentración", "Stock mínimo", "Número de envases",
                 "NFPA salud", "NFPA inflamabilidad", "NFPA reactividad",
                 "Estado físico"],
                ["Agua", "Nevera", "2,5", "g", "1e3", "mM", "0,5", "2", " 3 ", 0, "4",
                 " líquido "],
            ]
        },
        nombre="valores_texto.xlsx",
    )

    resumen = leer_lote(ruta)

    assert resumen.abortada_causa is None
    assert resumen.avisos == 0
    registro = resumen.registros[0]
    assert registro["cantidad"] == 2.5
    assert isinstance(registro["cantidad"], float)
    assert registro["concentracion_valor"] == 1000.0
    assert registro["stock_minimo"] == 0.5
    assert registro["nro_envases"] == 2
    assert registro["nfpa_salud"] == 3
    assert registro["nfpa_inflamabilidad"] == 0
    assert registro["nfpa_reactividad"] == 4
    assert registro["estado_fisico"] == "Líquido"

    ruta_puro = crear_libro(
        {
            "Reactivos": [
                ["Nombre", "Concentración", "Unidad de concentración"],
                ["Puro con valor", "2,5", "Puro"],
                ["Puro normalizado con valor", "1,5", " pUrO "],
                ["Puro sin valor", None, " PURO "],
            ]
        },
        nombre="puro_con_valor.xlsx",
    )
    resumen = leer_lote(ruta_puro)
    assert resumen.validas == 3
    assert resumen.avisos == 2
    con_valor, normalizado, sin_valor = resumen.registros
    assert con_valor["concentracion_valor"] is None
    assert con_valor["concentracion_unidad"] == "Puro"
    assert con_valor["observaciones"] == "Concentración: 2,5"
    assert normalizado["concentracion_valor"] is None
    assert normalizado["concentracion_unidad"] == "pUrO"
    assert normalizado["observaciones"] == "Concentración: 1,5"
    assert sin_valor["concentracion_valor"] is None
    assert sin_valor["concentracion_unidad"] == "PURO"
    assert sin_valor["observaciones"] is None


def test_leer_lote_acepta_unidades_abiertas_normalizadas_y_vacias_como_ausentes(
    crear_libro,
) -> None:
    ruta = crear_libro(
        {
            "Reactivos": [
                ["Nombre", "Cantidad", "Unidad", "Concentración",
                 "Unidad de concentración"],
                ["Abierto", 2.5, "  litros  ", 1.5, " mg   por   mL "],
                ["Micro", "1,5", "µL", "10", "%"],
                ["Sin unidad", 3, "   ", 4, ""],
                ["Sin ambas", 5, None, None, None],
            ]
        },
        nombre="unidades_abiertas.xlsx",
    )

    resumen = leer_lote(ruta)

    assert resumen.abortada_causa is None
    assert resumen.avisos == 0
    assert resumen.validas == 4
    abierto, micro, sin_unidad, sin_ambas = resumen.registros
    assert abierto["unidad"] == "litros"
    assert abierto["concentracion_unidad"] == "mg por mL"
    assert abierto["cantidad"] == 2.5
    assert abierto["concentracion_valor"] == 1.5
    assert abierto["observaciones"] is None
    assert micro["unidad"] == "µL"
    assert micro["concentracion_unidad"] == "%"
    assert micro["cantidad"] == 1.5
    assert micro["concentracion_valor"] == 10.0
    assert sin_unidad["unidad"] is None
    assert sin_unidad["concentracion_unidad"] is None
    assert sin_unidad["cantidad"] == 3
    assert sin_unidad["concentracion_valor"] == 4
    assert sin_unidad["observaciones"] is None
    assert sin_ambas["unidad"] is None
    assert sin_ambas["concentracion_unidad"] is None
    assert sin_ambas["observaciones"] is None


def test_leer_lote_detecta_duplicados_contra_existentes_y_en_el_lote_y_no_toca_el_archivo(
    crear_libro,
) -> None:
    ruta = crear_libro(
        {
            "Reactivos": [
                ["Nombre", "Zona", "Ubicación"],
                ["Agua", "Nevera", None],
                ["Sal", "Nevera", None],
                ["sal", "Nevera", None],
            ],
            "Biblioteca": [
                ["Título", "Autor", "Código"],
                ["Libro X", None, "A-1"],
            ],
        },
        nombre="duplicados.xlsx",
    )
    antes = ruta.read_bytes()
    existentes = {
        "reactivos": [
            {"nombre": "Agua", "zona": "Nevera", "ubicacion": None, "marca": "Otra"}
        ],
        "biblioteca": [
            {"titulo": "Libro X", "autor": None, "codigo": "A-1"}
        ],
    }

    resumen = leer_lote(ruta, existentes)

    assert ruta.read_bytes() == antes
    assert resumen.abortada_causa is None
    assert resumen.validas == 4  # los duplicados se conservan, nunca se descartan
    assert resumen.duplicados == 4
    assert [
        (d.tipo, d.fila, d.coincide_con_existente, d.repeticiones_en_lote)
        for d in resumen.detalle_duplicados
    ] == [
        ("reactivo", 2, True, 1),
        ("reactivo", 3, False, 2),
        ("reactivo", 4, False, 2),
        ("biblioteca", 2, True, 1),
    ]
    # Sin existentes solo quedan los duplicados internos del lote.
    resumen = leer_lote(ruta)
    assert resumen.duplicados == 2
    assert {d.coincide_con_existente for d in resumen.detalle_duplicados} == {False}
    assert ruta.read_bytes() == antes


def test_leer_lote_es_puro_usa_read_only_y_clasifica_la_taxonomia(crear_libro) -> None:
    fuente = Path(inspect.getfile(importacion)).read_text(encoding="utf-8")
    assert "read_only=True" in fuente
    for prohibido in (
        "import reflex",
        "from reflex",
        "sqlalchemy",
        "inventario_ibe.models",
        "inventario_ibe.db",
        "inventario_ibe.estado",
        "datetime.now",
        "date.today",
    ):
        assert prohibido not in fuente
    arbol = ast.parse(fuente)
    for nodo in ast.walk(arbol):
        if isinstance(nodo, ast.ImportFrom) and nodo.module:
            assert not nodo.module.startswith(("reflex", "sqlalchemy"))
    assert RESULTADOS_IMPORTACION == ("confirmada", "cancelada", "abortada")

    valido = leer_lote(
        crear_libro({"Reactivos": [["Nombre"], ["Agua"]]}, nombre="taxonomia.xlsx")
    )
    abortado = leer_lote(Path("/tmp/no_existe_importacion.xlsx"))
    assert clasificar_resultado(abortado) == "abortada"
    assert clasificar_resultado(abortado, confirmada=True) == "abortada"
    assert clasificar_resultado(valido, confirmada=True) == "confirmada"
    assert clasificar_resultado(valido, confirmada=False) == "cancelada"
    with pytest.raises(ValueError):
        clasificar_resultado(valido)


def test_reimportar_archivo_exportado_por_vista_es_roundtrip(
    tmp_path: Path,
) -> None:
    ruta_reactivos = tmp_path / "exportado_reactivos.xlsx"
    exportacion.generar_libro(
        [_valores_reactivo()], COLUMNAS_REACTIVOS, "Reactivos", ruta_reactivos
    )
    resumen = leer_lote(ruta_reactivos)
    assert resumen.abortada_causa is None
    assert resumen.validas == 1
    assert resumen.avisos == 0
    registro = resumen.registros[0]
    assert registro["_fila"] == 2
    assert registro["nombre"] == "Ácido clorhídrico"
    assert registro["cantidad"] == 1.08
    assert registro["stock_minimo"] == 0.5
    assert registro["nfpa_salud"] == 3
    assert "estado_alerta" not in registro

    ruta_biblioteca = tmp_path / "exportado_biblioteca.xlsx"
    exportacion.generar_libro(
        [_valores_biblioteca()], COLUMNAS_BIBLIOTECA, "Biblioteca", ruta_biblioteca
    )
    resumen = leer_lote(ruta_biblioteca)
    assert resumen.abortada_causa is None
    assert resumen.validas == 1
    biblioteca = resumen.registros[0]
    assert biblioteca["titulo"] == "Biología celular"
    # El estado de préstamo exportado se ignora al importar.
    assert biblioteca["estado_prestamo"] == "disponible"


def test_importacion_confirmada_persiste_y_falla_atomicamente(
    tmp_path: Path, crear_libro
) -> None:
    from sqlalchemy import event, func, select

    from inventario_ibe import db, escritura
    from inventario_ibe.models import (
        HistorialCambio,
        MaterialBibliografico,
        Reactivo,
    )

    ruta_xlsx = crear_libro(
        {
            "Reactivos": [
                ["Nombre", "Zona", "Cantidad", "Estado de alerta"],
                ["Agua", "Nevera", 2, "Agotado"],
            ],
            "Biblioteca": [
                ["Título", "Estado de préstamo"],
                ["Libro de lote", "prestado"],
            ],
        },
        nombre="lote_atomico.xlsx",
    )
    ruta_db = tmp_path / "importacion.db"
    db.init_db(ruta_db)
    motor = db.crear_motor(ruta_db)
    try:
        resumen = leer_lote(ruta_xlsx)
        assert resumen.nombre_archivo == "lote_atomico.xlsx"
        assert resumen.validas == 2

        def fallar(_conexion, _cursor, sentencia, _parametros, _contexto, _muchos):
            if sentencia.lstrip().upper().startswith("INSERT INTO HISTORIAL_CAMBIO"):
                raise RuntimeError("fallo inyectado en importación")

        event.listen(motor, "before_cursor_execute", fallar)
        try:
            with pytest.raises(RuntimeError, match="fallo inyectado en importación"):
                escritura.confirmar_importacion(
                    resumen, "Ana", datetime(2026, 1, 1, 12, 0, 0), motor=motor
                )
        finally:
            event.remove(motor, "before_cursor_execute", fallar)

        with db.fabrica_sesiones(motor)() as sesion:
            assert sesion.scalar(select(func.count()).select_from(Reactivo)) == 0
            assert (
                sesion.scalar(select(func.count()).select_from(MaterialBibliografico))
                == 0
            )
            assert sesion.scalar(select(func.count()).select_from(HistorialCambio)) == 0

        resultado = escritura.confirmar_importacion(
            resumen, "Ana", datetime(2026, 1, 1, 12, 0, 0), motor=motor
        )
        assert resultado["registradas"] == 2
        with db.fabrica_sesiones(motor)() as sesion:
            assert sesion.scalar(select(func.count()).select_from(Reactivo)) == 1
            assert (
                sesion.scalar(select(func.count()).select_from(MaterialBibliografico))
                == 1
            )
            assert sesion.scalar(select(func.count()).select_from(HistorialCambio)) == 1
    finally:
        motor.dispose()


def test_importacion_cancelada_o_abortada_no_escribe_ni_bitacora(
    tmp_path: Path, crear_libro
) -> None:
    from sqlalchemy import func, select

    from inventario_ibe import db, escritura
    from inventario_ibe.models import (
        HistorialCambio,
        MaterialBibliografico,
        Reactivo,
    )

    ruta_xlsx = crear_libro(
        {"Reactivos": [["Nombre", "Zona"], ["Agua", "Nevera"]]},
        nombre="lote_cancelado.xlsx",
    )
    ruta_db = tmp_path / "importacion.db"
    db.init_db(ruta_db)
    motor = db.crear_motor(ruta_db)
    try:
        resumen = leer_lote(ruta_xlsx)
        cancelado = escritura.cancelar_importacion(resumen)
        assert cancelado["estado"] == "cancelada"
        assert cancelado["registradas"] == 0

        abortado = leer_lote(tmp_path / "no_existe.xlsx")
        with pytest.raises(escritura.ErrorValidacion):
            escritura.confirmar_importacion(
                abortado, "Ana", datetime(2026, 1, 1, 12, 0, 0), motor=motor
            )
        with pytest.raises(escritura.ErrorValidacion):
            escritura.confirmar_importacion(
                resumen, " ", datetime(2026, 1, 1, 12, 0, 0), motor=motor
            )

        with db.fabrica_sesiones(motor)() as sesion:
            assert sesion.scalar(select(func.count()).select_from(Reactivo)) == 0
            assert (
                sesion.scalar(select(func.count()).select_from(MaterialBibliografico))
                == 0
            )
            assert sesion.scalar(select(func.count()).select_from(HistorialCambio)) == 0
    finally:
        motor.dispose()
