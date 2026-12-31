"""Pruebas de la lectura de solo lectura de la consulta (RF-45 a RF-48, RNF-10).

Todas las pruebas usan una SQLite temporal en `tmp_path`; nunca abren
`data/inventario.db` ni el Excel original. No importan `reflex`.
"""

from __future__ import annotations

from pathlib import Path

import pytest
from sqlalchemy import Engine, event, insert, text
from sqlalchemy.exc import OperationalError

from inventario_ibe.consulta.datos import (
    MENSAJE_ERROR_BIBLIOTECA,
    MENSAJE_ERROR_INVENTARIO,
    MENSAJE_ERROR_REACTIVOS,
    cargar_biblioteca,
    cargar_reactivos,
    mensaje_error_lectura,
)
from inventario_ibe.db import engine, fabrica_sesiones, init_db
from inventario_ibe.models import MaterialBibliografico, Reactivo

COLUMNAS_REACTIVO = (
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
)

COLUMNAS_BIBLIOTECA = (
    "id",
    "titulo",
    "autor",
    "categoria",
    "codigo",
    "estado_prestamo",
)

REACTIVO_MINIMO = {
    "id": 1,
    "zona": "Estantes",
    "ubicacion": None,
    "categoria": None,
    "nombre": "Agua destilada",
    "marca": None,
    "formula": None,
    "etiqueta": None,
    "estado_fisico": None,
    "cantidad": None,
    "unidad": None,
    "concentracion_valor": None,
    "concentracion_unidad": None,
    "recipiente": None,
    "observaciones": None,
    "nro_envases": None,
    "nfpa_salud": None,
    "nfpa_inflamabilidad": None,
    "nfpa_reactividad": None,
    "nfpa_especifico": None,
    "stock_minimo": None,
}

REACTIVO_COMPLETO = {
    "id": 2,
    "zona": "Nevera",
    "ubicacion": "Nevera 2",
    "categoria": "Ácidos",
    "nombre": "Ácido clorhídrico",
    "marca": "Sigma",
    "formula": "HCl",
    "etiqueta": "N10",
    "estado_fisico": "Líquido",
    "cantidad": 500.0,
    "unidad": "ml",
    "concentracion_valor": 2.5,
    "concentracion_unidad": "mM",
    "recipiente": "Frasco",
    "observaciones": "Conservar en frío",
    "nro_envases": 2,
    "nfpa_salud": 3,
    "nfpa_inflamabilidad": 0,
    "nfpa_reactividad": 1,
    "nfpa_especifico": "Corrosivo",
    "stock_minimo": 50.0,
}

LIBRO_MINIMO = {
    "id": 10,
    "titulo": "Libro mínimo",
    "autor": None,
    "categoria": None,
    "codigo": None,
    "estado_prestamo": "disponible",
}

LIBRO_COMPLETO = {
    "id": 20,
    "titulo": "Biología celular",
    "autor": "Alberts",
    "categoria": "Biología celular",
    "codigo": "BC-01",
    "estado_prestamo": "prestado",
}


@pytest.fixture
def bd_temporal(tmp_path: Path) -> Engine:
    """Crea una SQLite temporal con las tablas del inventario y la limpia al final."""
    ruta = tmp_path / "inventario_consulta.db"
    init_db(ruta)
    motor = engine(ruta)
    try:
        yield motor
    finally:
        motor.dispose()


def _insertar(
    motor: Engine,
    *,
    reactivos: list[dict[str, object]] | None = None,
    libros: list[dict[str, object]] | None = None,
) -> None:
    """Inserta filas fixture fuera de la operación de lectura que se va a probar."""
    with motor.begin() as conexion:
        if reactivos:
            conexion.execute(insert(Reactivo), reactivos)
        if libros:
            conexion.execute(insert(MaterialBibliografico), libros)


def _foto(motor: Engine) -> tuple[list[tuple[object, ...]], list[tuple[object, ...]], list[tuple[object, ...]]]:
    """Esquema, filas de reactivos y filas de Biblioteca para comparar antes/después."""
    with motor.connect() as conexion:
        esquema = conexion.execute(
            text(
                "SELECT name, sql FROM sqlite_master "
                "WHERE type = 'table' ORDER BY name"
            )
        ).all()
        reactivos = conexion.execute(
            text("SELECT * FROM reactivo ORDER BY id")
        ).all()
        libros = conexion.execute(
            text("SELECT * FROM material_bibliografico ORDER BY id")
        ).all()
    return list(esquema), list(reactivos), list(libros)


def test_cargar_reactivos_devuelve_dicts_planos_con_todas_las_claves(
    bd_temporal: Engine,
) -> None:
    # Se insertan fuera de orden para comprobar la lectura estable por id.
    _insertar(bd_temporal, reactivos=[REACTIVO_COMPLETO, REACTIVO_MINIMO])

    fabrica = fabrica_sesiones(bd_temporal)
    with fabrica() as sesion:
        resultado = cargar_reactivos(sesion)

    assert isinstance(resultado, list)
    assert len(resultado) == 2
    assert all(type(fila) is dict for fila in resultado)
    assert [fila["id"] for fila in resultado] == [1, 2]
    assert tuple(resultado[0].keys()) == COLUMNAS_REACTIVO
    assert tuple(resultado[1].keys()) == COLUMNAS_REACTIVO
    assert resultado[0] == REACTIVO_MINIMO
    assert resultado[1] == REACTIVO_COMPLETO

    completo = resultado[1]
    assert isinstance(completo["id"], int)
    assert isinstance(completo["cantidad"], float)
    assert isinstance(completo["concentracion_valor"], float)
    assert isinstance(completo["nro_envases"], int)
    assert isinstance(completo["nfpa_salud"], int)
    assert isinstance(completo["nfpa_inflamabilidad"], int)
    assert isinstance(completo["nfpa_reactividad"], int)
    assert isinstance(completo["stock_minimo"], float)
    assert isinstance(completo["nombre"], str)
    assert resultado[0]["ubicacion"] is None
    assert resultado[0]["formula"] is None


def test_cargar_biblioteca_devuelve_dicts_planos_con_todas_las_claves(
    bd_temporal: Engine,
) -> None:
    _insertar(bd_temporal, libros=[LIBRO_COMPLETO, LIBRO_MINIMO])

    fabrica = fabrica_sesiones(bd_temporal)
    with fabrica() as sesion:
        resultado = cargar_biblioteca(sesion)

    assert isinstance(resultado, list)
    assert len(resultado) == 2
    assert all(type(fila) is dict for fila in resultado)
    assert [fila["id"] for fila in resultado] == [10, 20]
    assert tuple(resultado[0].keys()) == COLUMNAS_BIBLIOTECA
    assert tuple(resultado[1].keys()) == COLUMNAS_BIBLIOTECA
    assert resultado[0] == LIBRO_MINIMO
    assert resultado[1] == LIBRO_COMPLETO
    assert isinstance(resultado[1]["id"], int)
    assert resultado[1]["titulo"] == "Biología celular"
    assert resultado[1]["estado_prestamo"] == "prestado"


def test_cargar_tablas_vacias_devuelve_listas_vacias(bd_temporal: Engine) -> None:
    fabrica = fabrica_sesiones(bd_temporal)
    with fabrica() as sesion:
        assert cargar_reactivos(sesion) == []
        assert cargar_biblioteca(sesion) == []


def test_secciones_independientes_reactivos_con_biblioteca_vacia(
    bd_temporal: Engine,
) -> None:
    _insertar(bd_temporal, reactivos=[REACTIVO_MINIMO])
    fabrica = fabrica_sesiones(bd_temporal)
    with fabrica() as sesion:
        assert cargar_reactivos(sesion) == [REACTIVO_MINIMO]
        assert cargar_biblioteca(sesion) == []


def test_secciones_independientes_biblioteca_con_reactivos_vacios(
    bd_temporal: Engine,
) -> None:
    _insertar(bd_temporal, libros=[LIBRO_COMPLETO])
    fabrica = fabrica_sesiones(bd_temporal)
    with fabrica() as sesion:
        assert cargar_reactivos(sesion) == []
        assert cargar_biblioteca(sesion) == [LIBRO_COMPLETO]


def test_fallo_de_reactivos_no_impide_leer_biblioteca(bd_temporal: Engine) -> None:
    _insertar(
        bd_temporal,
        reactivos=[REACTIVO_MINIMO],
        libros=[LIBRO_COMPLETO],
    )
    Reactivo.__table__.drop(bd_temporal)

    fabrica = fabrica_sesiones(bd_temporal)
    with fabrica() as sesion:
        with pytest.raises(OperationalError):
            cargar_reactivos(sesion)

    with fabrica() as sesion:
        assert cargar_biblioteca(sesion) == [LIBRO_COMPLETO]


def test_fallo_de_biblioteca_no_impide_leer_reactivos(bd_temporal: Engine) -> None:
    _insertar(
        bd_temporal,
        reactivos=[REACTIVO_MINIMO],
        libros=[LIBRO_COMPLETO],
    )
    MaterialBibliografico.__table__.drop(bd_temporal)

    fabrica = fabrica_sesiones(bd_temporal)
    with fabrica() as sesion:
        with pytest.raises(OperationalError):
            cargar_biblioteca(sesion)

    with fabrica() as sesion:
        assert cargar_reactivos(sesion) == [REACTIVO_MINIMO]


def test_cargar_solo_ejecuta_select_y_no_escribe_ni_hace_commit(
    bd_temporal: Engine, monkeypatch: pytest.MonkeyPatch
) -> None:
    _insertar(
        bd_temporal,
        reactivos=[REACTIVO_MINIMO, REACTIVO_COMPLETO],
        libros=[LIBRO_MINIMO, LIBRO_COMPLETO],
    )
    antes = _foto(bd_temporal)

    sentencias: list[str] = []

    def registrar(
        _conexion,
        _cursor,
        statement,
        _parameters,
        _context,
        _executemany,
    ) -> None:
        sentencias.append(statement)

    event.listen(bd_temporal, "before_cursor_execute", registrar)
    try:
        fabrica = fabrica_sesiones(bd_temporal)
        with fabrica() as sesion:
            def prohibir_commit(*_args, **_kwargs) -> None:
                raise AssertionError("La consulta no debe llamar commit()")

            monkeypatch.setattr(sesion, "commit", prohibir_commit)
            assert len(cargar_reactivos(sesion)) == 2
            assert len(cargar_biblioteca(sesion)) == 2
    finally:
        event.remove(bd_temporal, "before_cursor_execute", registrar)

    assert sentencias
    for sentencia in sentencias:
        normalizada = " ".join(sentencia.split()).upper()
        assert normalizada.startswith("SELECT"), sentencia
        assert "INSERT" not in normalizada
        assert "UPDATE" not in normalizada
        assert "DELETE" not in normalizada
        assert "CREATE" not in normalizada
        assert "DROP" not in normalizada
        assert "ALTER" not in normalizada

    despues = _foto(bd_temporal)
    assert despues == antes


def test_el_esquema_y_las_filas_sobreviven_a_las_lecturas(
    bd_temporal: Engine,
) -> None:
    _insertar(
        bd_temporal,
        reactivos=[REACTIVO_MINIMO],
        libros=[LIBRO_MINIMO],
    )
    antes = _foto(bd_temporal)

    fabrica = fabrica_sesiones(bd_temporal)
    with fabrica() as sesion:
        cargar_reactivos(sesion)
        cargar_biblioteca(sesion)

    with fabrica() as sesion:
        assert cargar_reactivos(sesion) == [REACTIVO_MINIMO]
        assert cargar_biblioteca(sesion) == [LIBRO_MINIMO]
    assert _foto(bd_temporal) == antes


def test_mensajes_de_error_son_en_espanol_y_sin_detalles_tecnicos() -> None:
    assert mensaje_error_lectura("reactivos") == MENSAJE_ERROR_REACTIVOS
    assert mensaje_error_lectura("biblioteca") == MENSAJE_ERROR_BIBLIOTECA
    assert mensaje_error_lectura(None) == MENSAJE_ERROR_INVENTARIO
    assert mensaje_error_lectura("otra") == MENSAJE_ERROR_INVENTARIO

    for seccion in (None, "reactivos", "biblioteca", "otra"):
        mensaje = mensaje_error_lectura(seccion)
        assert isinstance(mensaje, str)
        assert mensaje.strip()
        assert "No se pudieron cargar" in mensaje
        assert "Inténtalo de nuevo" in mensaje
        for tecnico in (
            "Traceback",
            "SQL",
            "sqlite",
            "OperationalError",
            "Exception",
            "None",
            "Error:",
        ):
            assert tecnico not in mensaje
    assert "reactivos" in MENSAJE_ERROR_REACTIVOS.lower()
    assert "biblioteca" in MENSAJE_ERROR_BIBLIOTECA.lower()
    assert "inventario" in MENSAJE_ERROR_INVENTARIO.lower()


def test_la_lectura_no_importa_relaciones_ni_modulos_de_ui() -> None:
    """Comprobación estática mínima: `datos.py` no depende de `reflex` ni de modelos ORM relacionales."""
    from pathlib import Path as Ruta

    codigo = (
        Ruta(__file__).resolve().parent.parent
        / "inventario_ibe"
        / "consulta"
        / "datos.py"
    ).read_text(encoding="utf-8")
    assert "import reflex" not in codigo
    assert "from reflex" not in codigo
    # La tabla se consulta directamente; no se accede a relaciones ORM.
    assert ".relationship(" not in codigo
    assert "session.commit" not in codigo
    assert "sesion.commit" not in codigo
