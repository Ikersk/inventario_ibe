"""Pruebas del comando de carga por consola (RF-13, RF-18, RF-19)."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

import pytest

from inventario_ibe.persistencia import hash_archivo


RAIZ_PROYECTO = Path(__file__).resolve().parent.parent
RUTA_COMANDO = RAIZ_PROYECTO / "scripts" / "seed_excel.py"

CABECERA_SUSTANCIAS = [
    ["Categoría", "Ubicación", "Nombre", "Marca"],
    [None, None, None, None],
]
CABECERA_MESON = [[None, "Nombre"], ["Clasificación", None]]
CABECERA_BIBLIOTECA = [["Libro", "Autor", "Categoría", "Código"]]


def _escribir_libro_sintetico(ruta: Path, *, biblioteca: bool = True) -> Path:
    from openpyxl import Workbook

    libro = Workbook()
    libro.remove(libro.active)
    hojas = {
        "Estantes": CABECERA_SUSTANCIAS + [["Ácidos", "E1", "Reactivo de prueba", "IBE"]],
        "Nevera": CABECERA_SUSTANCIAS,
        "Mesón 3 central": CABECERA_MESON,
    }
    if biblioteca:
        hojas["Biblioteca"] = CABECERA_BIBLIOTECA + [["Libro de prueba", "Autora", "Biología", "B-1"]]
    for nombre, filas in hojas.items():
        hoja = libro.create_sheet(nombre)
        for fila in filas:
            hoja.append(fila)
    libro.save(ruta)
    return ruta


def _ejecutar(*argumentos: str) -> subprocess.CompletedProcess[str]:
    entorno = os.environ.copy()
    return subprocess.run(
        [sys.executable, str(RUTA_COMANDO), *argumentos],
        cwd=RAIZ_PROYECTO,
        text=True,
        capture_output=True,
        check=False,
        env=entorno,
    )


def test_cli_carga_libro_sintetico_y_no_modifica_el_original(tmp_path: Path) -> None:
    ruta = _escribir_libro_sintetico(tmp_path / "libro.xlsx")
    bd = tmp_path / "inventario.db"
    hash_antes = hash_archivo(ruta)

    proceso = _ejecutar("--ruta", str(ruta), "--bd", str(bd))

    assert proceso.returncode == 0, proceso.stdout + proceso.stderr
    assert "CARGA CORRECTA" in proceso.stdout
    assert "El inventario anterior fue sustituido" not in proceso.stdout
    assert "Estantes" in proceso.stdout and "198" in proceso.stdout
    assert "Biblioteca" in proceso.stdout and "79" in proceso.stdout
    assert "Integridad del original" in proceso.stdout
    assert hash_archivo(ruta) == hash_antes
    assert bd.exists()


def test_cli_avisa_sustitucion_y_reemplaza_inventario_previo_con_conteos_distintos(
    tmp_path: Path,
) -> None:
    from inventario_ibe.db import engine, fabrica_sesiones, init_db
    from inventario_ibe.models import MaterialBibliografico, Reactivo
    from inventario_ibe.persistencia import contar_inventario, reemplazar_inventario

    ruta = _escribir_libro_sintetico(tmp_path / "libro.xlsx")
    bd = tmp_path / "inventario.db"
    init_db(bd)
    motor = engine(bd)
    reemplazar_inventario(
        [{"zona": "Estantes", "nombre": "Reactivo anterior"}],
        [{"titulo": "Libro anterior"}],
        motor=motor,
    )

    proceso = _ejecutar("--ruta", str(ruta), "--bd", str(bd))

    assert proceso.returncode == 0, proceso.stdout + proceso.stderr
    assert "El inventario anterior fue sustituido" in proceso.stdout
    with fabrica_sesiones(motor)() as sesion:
        conteos = contar_inventario(sesion)
        nombres = [reactivo.nombre for reactivo in sesion.query(Reactivo)]
        titulos = [material.titulo for material in sesion.query(MaterialBibliografico)]

    assert conteos == {"Estantes": 1, "Nevera": 0, "Mesón 3 central": 0, "Biblioteca": 1}
    assert nombres == ["Reactivo de prueba"]
    assert titulos == ["Libro de prueba"]


def test_cli_libro_invalido_aborta_con_codigo_uno(tmp_path: Path) -> None:
    ruta = _escribir_libro_sintetico(tmp_path / "invalido.xlsx", biblioteca=False)

    proceso = _ejecutar("--ruta", str(ruta), "--bd", str(tmp_path / "inventario.db"))

    assert proceso.returncode == 1
    assert "CARGA ABORTADA" in proceso.stdout
    assert "Falta la hoja" in proceso.stdout
    assert "El inventario anterior no se ha modificado" in proceso.stdout


def test_cli_argumento_invalido_devuelve_dos_y_mensaje_en_espanol() -> None:
    proceso = _ejecutar("--argumento-desconocido")

    assert proceso.returncode == 2
    assert "argumento" in proceso.stderr.lower()
    assert "reconocido" in proceso.stderr.lower()
    assert "unrecognized" not in proceso.stderr.lower()
    assert "usage:" not in proceso.stderr.lower()


def test_cli_cambio_de_hash_aborta_antes_de_reemplazar(tmp_path: Path, monkeypatch, capsys) -> None:
    from scripts import seed_excel

    ruta = _escribir_libro_sintetico(tmp_path / "cambia.xlsx")
    hashes = iter(("hash-antes", "hash-despues"))
    llamadas_reemplazo: list[bool] = []
    monkeypatch.setattr(seed_excel, "hash_archivo", lambda _ruta: next(hashes))
    monkeypatch.setattr(
        seed_excel,
        "reemplazar_inventario",
        lambda *_args, **_kwargs: llamadas_reemplazo.append(True),
    )

    codigo = seed_excel.main(["--ruta", str(ruta), "--bd", str(tmp_path / "inventario.db")])
    salida = capsys.readouterr().out

    assert codigo == 3
    assert llamadas_reemplazo == []
    assert "cambió" in salida.lower() or "diferente" in salida.lower()
    assert "hash-antes" in salida and "hash-despues" in salida


def test_cli_informa_fallo_al_inicializar_la_bd_en_espanol(
    tmp_path: Path, monkeypatch, capsys
) -> None:
    from scripts import seed_excel

    ruta = _escribir_libro_sintetico(tmp_path / "libro.xlsx")

    def fallar_init_db(_ruta: Path) -> None:
        raise RuntimeError("raw db error")

    monkeypatch.setattr(seed_excel, "init_db", fallar_init_db)

    codigo = seed_excel.main(["--ruta", str(ruta), "--bd", str(tmp_path / "inventario.db")])
    informe = capsys.readouterr().out

    assert codigo != 0
    assert "CARGA ABORTADA" in informe
    assert "base de datos" in informe.lower()
    assert "raw db error" not in informe
    assert "CARGA CORRECTA" not in informe
    assert "El inventario anterior no se ha modificado" in informe


def test_cli_informa_fallo_de_persistencia_sin_anunciar_exito(
    tmp_path: Path, monkeypatch, capsys
) -> None:
    from inventario_ibe.db import engine, fabrica_sesiones, init_db
    from inventario_ibe.models import Reactivo
    from inventario_ibe.persistencia import reemplazar_inventario as persistir
    from scripts import seed_excel

    ruta = _escribir_libro_sintetico(tmp_path / "libro.xlsx")
    bd = tmp_path / "inventario.db"
    init_db(bd)
    motor = engine(bd)
    persistir([{"zona": "Estantes", "nombre": "Reactivo anterior"}], [], motor=motor)

    def fallar_persistencia(*_args, **_kwargs) -> None:
        raise RuntimeError("raw db error")

    monkeypatch.setattr(seed_excel, "reemplazar_inventario", fallar_persistencia)

    codigo = seed_excel.main(["--ruta", str(ruta), "--bd", str(bd)])
    informe = capsys.readouterr().out

    assert codigo != 0
    assert "CARGA ABORTADA" in informe
    assert "inventario" in informe.lower()
    assert "raw db error" not in informe
    assert "CARGA CORRECTA" not in informe
    assert "El inventario anterior no se ha modificado" in informe
    with fabrica_sesiones(motor)() as sesion:
        assert [reactivo.nombre for reactivo in sesion.query(Reactivo)] == ["Reactivo anterior"]


def test_cli_informa_si_no_puede_leer_conteos_tras_la_sustitucion_atomica(
    tmp_path: Path, monkeypatch, capsys
) -> None:
    from inventario_ibe.db import engine, fabrica_sesiones
    from inventario_ibe.models import Reactivo
    from inventario_ibe.persistencia import contar_inventario as contar_real
    from scripts import seed_excel

    ruta = _escribir_libro_sintetico(tmp_path / "libro.xlsx")
    bd = tmp_path / "inventario.db"
    llamadas_conteo = 0

    def contar_con_fallo_en_lectura_final(_sesion):
        nonlocal llamadas_conteo
        llamadas_conteo += 1
        if llamadas_conteo == 1:
            return {"Estantes": 0, "Nevera": 0, "Mesón 3 central": 0, "Biblioteca": 0}
        raise RuntimeError("raw db error")

    monkeypatch.setattr(seed_excel, "contar_inventario", contar_con_fallo_en_lectura_final)

    codigo = seed_excel.main(["--ruta", str(ruta), "--bd", str(bd)])
    informe = capsys.readouterr().out

    assert codigo != 0
    assert "CARGA ABORTADA" in informe
    assert "conteos" in informe.lower()
    assert "sustitución atómica se completó" in informe.lower()
    assert "raw db error" not in informe
    assert "CARGA CORRECTA" not in informe
    assert "El inventario anterior no se ha modificado" not in informe
    with fabrica_sesiones(engine(bd))() as sesion:
        assert contar_real(sesion) == {
            "Estantes": 1,
            "Nevera": 0,
            "Mesón 3 central": 0,
            "Biblioteca": 1,
        }
        assert [reactivo.nombre for reactivo in sesion.query(Reactivo)] == [
            "Reactivo de prueba"
        ]


def test_cli_xml_malformado_aborta_sin_traza_ni_modificar_inventario(
    tmp_path: Path,
) -> None:
    from inventario_ibe.db import engine, fabrica_sesiones, init_db
    from inventario_ibe.models import MaterialBibliografico, Reactivo
    from inventario_ibe.persistencia import reemplazar_inventario

    ruta_valida = _escribir_libro_sintetico(tmp_path / "libro.xlsx")
    ruta_malformada = tmp_path / "xml_malformado.xlsx"
    with ZipFile(ruta_valida) as origen:
        entradas = {nombre: origen.read(nombre) for nombre in origen.namelist()}
    entradas["xl/worksheets/sheet1.xml"] = b"<worksheet><sheetData><row><c>"
    with ZipFile(ruta_malformada, "w", ZIP_DEFLATED) as destino:
        for nombre, contenido in entradas.items():
            destino.writestr(nombre, contenido)

    bd = tmp_path / "inventario.db"
    init_db(bd)
    motor = engine(bd)
    reemplazar_inventario(
        [{"zona": "Estantes", "nombre": "Reactivo anterior"}],
        [{"titulo": "Libro anterior"}],
        motor=motor,
    )

    proceso = _ejecutar("--ruta", str(ruta_malformada), "--bd", str(bd))

    assert proceso.returncode == 1
    assert "CARGA ABORTADA" in proceso.stdout
    assert "XML" in proceso.stdout
    assert "malformado" in proceso.stdout.lower()
    assert "línea" in proceso.stdout.lower()
    assert "Traceback" not in proceso.stdout + proceso.stderr
    assert "ParseError" not in proceso.stdout + proceso.stderr
    assert "El inventario anterior no se ha modificado" in proceso.stdout
    with fabrica_sesiones(motor)() as sesion:
        assert [reactivo.nombre for reactivo in sesion.query(Reactivo)] == [
            "Reactivo anterior"
        ]
        assert [material.titulo for material in sesion.query(MaterialBibliografico)] == [
            "Libro anterior"
        ]
