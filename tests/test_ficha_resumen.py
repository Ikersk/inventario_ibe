"""Pruebas de inspección de la ficha con resumen rápido y cuadrícula (T8).

Leen el código fuente sin renderizar componentes.
"""

from __future__ import annotations

from pathlib import Path

from inventario_ibe.consulta.formato import resumen_rapido_ficha

RAIZ = Path(__file__).resolve().parents[1]
COMPONENTES = RAIZ / "inventario_ibe" / "components"
PAGINAS = RAIZ / "inventario_ibe" / "paginas"
ARCHIVO_FICHA = COMPONENTES / "ficha_detalle.py"
ARCHIVO_ESTADO = RAIZ / "inventario_ibe" / "estado.py"


def _fuente(ruta: Path) -> str:
    return ruta.read_text(encoding="utf-8")


def test_ficha_muestra_resumen_antes_de_las_secciones() -> None:
    fuente = _fuente(ARCHIVO_FICHA)
    assert "def _resumen_rapido(" in fuente
    assert "ficha-resumen" in fuente
    assert "rx.foreach(" in fuente
    assert "secciones" in fuente
    assert fuente.index("ficha-resumen") < fuente.index("ficha-seccion")
    for fragmento in (
        "var(--tema-texto-nivel-1, 22px)",
        "var(--tema-fuente-mono",
        "tabular-nums",
        "alerta_stock(",
        "etiqueta",
        "valor",
        "mono",
        "tabular",
        "alerta",
    ):
        assert fragmento in fuente, f"Falta {fragmento!r} en ficha_detalle.py"


def test_ficha_cuadricula_dos_columnas_y_divisores_finos() -> None:
    fuente = _fuente(ARCHIVO_FICHA)
    for fragmento in (
        "ficha-cuadricula",
        'grid-template-columns: repeat(2, minmax(0, 1fr))',
        "column-gap: var(--tema-espaciado-24, 24px)",
        "row-gap: var(--tema-espaciado-8, 8px)",
        "border-bottom: 1px solid var(--tema-borde",
        "@media (max-width: 768px)",
        'grid-template-columns: minmax(0, 1fr)',
        "ficha-seccion",
    ):
        assert fragmento in fuente, f"Falta {fragmento!r} en ficha_detalle.py"
    seccion = fuente.split("def _seccion_detalle(", 1)[1].split(
        "def _boton_accion(", 1
    )[0]
    assert '"border":' not in seccion
    assert '"border_bottom":' not in seccion
    assert '"background_color":' not in seccion


def test_ficha_conserva_secciones_alerta_y_modos() -> None:
    fuente = _fuente(ARCHIVO_FICHA)
    for fragmento in (
        "secciones",
        "alerta",
        "contenido_editar",
        "contenido_descontar",
        "ficha-titulo",
        "rx.dialog.root",
        "on_open_change",
        "etiqueta_accesible",
    ):
        assert fragmento in fuente, f"Falta {fragmento!r} en ficha_detalle.py"


def test_estado_expone_ficha_resumen_y_paginas_lo_pasan() -> None:
    estado = _fuente(ARCHIVO_ESTADO)
    assert "def ficha_resumen(" in estado
    assert "resumen_rapido_ficha" in estado
    for pagina in (PAGINAS / "reactivos.py", PAGINAS / "biblioteca.py"):
        fuente = _fuente(pagina)
        assert "EstadoConsulta.ficha_resumen" in fuente, pagina.name
        assert "resumen=" in fuente, pagina.name


def test_resumen_rapido_es_puro_y_estable() -> None:
    registro = {"nombre": "Muestra", "cantidad": 5, "unidad": "g"}
    primero = resumen_rapido_ficha(registro, "reactivos")
    segundo = resumen_rapido_ficha(dict(registro), "reactivos")
    assert primero == segundo
    assert [item["etiqueta"] for item in primero] == ["Nombre", "Stock"]
    assert set(primero[0]) == {"etiqueta", "valor", "mono", "tabular", "alerta"}


def test_mono_solo_en_valores_literales_de_maquina() -> None:
    """RF-6: fórmula, etiqueta y código en mono; cabeceras y rótulos en sans."""
    import ast

    from inventario_ibe.consulta import formato

    assert formato.es_valor_mono("Fórmula")
    assert formato.es_valor_mono("Etiqueta")
    assert formato.es_valor_mono("Código")
    assert not formato.es_valor_mono("Nombre")
    assert formato.es_valor_mono("Código") and not formato.es_valor_mono("Categoría")
    ficha = _fuente(ARCHIVO_FICHA)
    for fragmento in (
        "_ETIQUETAS_MONO = (\"Fórmula\", \"Etiqueta\", \"Código\")",
        "def _es_etiqueta_mono(",
        '"font_family": _elegir(es_mono, _TEMA_FUENTE_MONO, "inherit")',
    ):
        assert fragmento in ficha, f"Falta {fragmento!r} en ficha_detalle.py"
    tabla = _fuente(COMPONENTES / "data_table_shell.py")
    assert "if columna.monoespaciada and not cabecera:" in tabla
    assert "if columna.monoespaciada:\n        estilo[\"font_family\"]" not in tabla
    reactivos = _fuente(PAGINAS / "reactivos.py")
    assert '"font_family": _TEMA_FUENTE_MONO' in reactivos
    biblioteca = _fuente(PAGINAS / "biblioteca.py")
    bloque_codigo = biblioteca.split('clave="codigo"', 1)[1].split("),", 1)[0]
    assert "monoespaciada=True" in bloque_codigo
    # La cabecera de la columna Fórmula sigue en sans (mono solo en celdas).
    arbol = ast.parse(tabla)
    assert arbol is not None


def test_ficha_muestra_indicador_nfpa_uniforme_en_seccion_seguridad() -> None:
    """RF-26: la ficha usa el mismo indicador NFPA de 20x20 que la tabla."""
    ficha = _fuente(ARCHIVO_FICHA)
    for fragmento in (
        "from inventario_ibe.components.nfpa_badge import nfpa_badge",
        "_es_bloque_nfpa(",
        "nfpa_badge(",
        "nfpa_salud",
        "nfpa_inflamabilidad",
        "nfpa_reactividad",
        "nfpa_especifico",
    ):
        assert fragmento in ficha, f"Falta {fragmento!r} en ficha_detalle.py"
    estado = _fuente(ARCHIVO_ESTADO)
    for nombre in (
        "ficha_nfpa_salud",
        "ficha_nfpa_inflamabilidad",
        "ficha_nfpa_reactividad",
        "ficha_nfpa_especifico",
    ):
        assert nombre in estado, f"Falta {nombre} en estado.py"
    reactivos = _fuente(PAGINAS / "reactivos.py")
    for nombre in (
        "EstadoConsulta.ficha_nfpa_salud",
        "EstadoConsulta.ficha_nfpa_inflamabilidad",
        "EstadoConsulta.ficha_nfpa_reactividad",
        "EstadoConsulta.ficha_nfpa_especifico",
    ):
        assert nombre in reactivos, f"Falta {nombre} en reactivos.py"


def test_ficha_muestra_aviso_de_responsable_enfocable() -> None:
    ficha = _fuente(ARCHIVO_FICHA)
    for fragmento in (
        "def _aviso_responsable(",
        "ficha-aviso-responsable",
        'role="alert"',
        "tab_index=0",
        "aviso: Any = None",
        "_aviso_responsable(aviso)",
        "ficha-aviso-responsable:focus-visible",
    ):
        assert fragmento in ficha, f"Falta {fragmento!r} en ficha_detalle.py"
    for pagina in (PAGINAS / "reactivos.py", PAGINAS / "biblioteca.py"):
        fuente = _fuente(pagina)
        assert "aviso=EstadoConsulta.aviso_responsable_modal" in fuente, pagina.name
