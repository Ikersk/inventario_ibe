"""Pruebas estáticas de aislamiento de los componentes reutilizables (RF-43).

Estas pruebas leen el código fuente y analizan su AST: no importan `reflex`,
los componentes ni módulos de la aplicación. Se comprueba que `marca`,
`nfpa_badge` y `data_table_shell` no dependen de los modelos, el estado, los
datos de consulta ni las páginas del inventario.
"""

from __future__ import annotations

import ast
import re
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
COMPONENTES = RAIZ / "inventario_ibe" / "components"

ARCHIVOS = {
    "marca": COMPONENTES / "marca.py",
    "nfpa_badge": COMPONENTES / "nfpa_badge.py",
    "data_table_shell": COMPONENTES / "data_table_shell.py",
    "historial": COMPONENTES / "historial.py",
    "extensible_select": COMPONENTES / "extensible_select.py",
    "dialogo_confirmacion": COMPONENTES / "dialogo_confirmacion.py",
    "alerta_stock": COMPONENTES / "alerta_stock.py",
    "esqueleto": COMPONENTES / "esqueleto.py",
    "catalogo": COMPONENTES / "catalogo.py",
    "dialogos_gestion": COMPONENTES / "dialogos_gestion.py",
    "filtros": COMPONENTES / "filtros.py",
    "perfil_responsable": COMPONENTES / "perfil_responsable.py",
}

#: Módulos del proyecto de los que los componentes reutilizables no deben depender.
PROHIBIDOS = (
    "inventario_ibe.models",
    "inventario_ibe.estado",
    "inventario_ibe.consulta",
    "inventario_ibe.paginas",
    "inventario_ibe.ingesta",
    "inventario_ibe.persistencia",
    "inventario_ibe.db",
    "inventario_ibe.inventario_ibe",
    "inventario_ibe.tema",
)


def _leer(nombre: str) -> str:
    return ARCHIVOS[nombre].read_text(encoding="utf-8")


def _arbol(nombre: str) -> ast.Module:
    return ast.parse(_leer(nombre), filename=str(ARCHIVOS[nombre]))


def _referencias_importadas(arbol: ast.AST) -> list[str]:
    """Devuelve las rutas de módulo importadas, incluyendo `from pkg import mod`."""
    referencias: list[str] = []
    for nodo in ast.walk(arbol):
        if isinstance(nodo, ast.Import):
            for alias in nodo.names:
                referencias.append(alias.name)
        elif isinstance(nodo, ast.ImportFrom):
            base = "." * nodo.level + (nodo.module or "")
            if base in ("inventario_ibe", "inventario_ibe.components"):
                for alias in nodo.names:
                    referencias.append(f"{base}.{alias.name}")
            else:
                referencias.append(base)
    return referencias


def _argumentos_funcion(nombre: str, funcion: str) -> set[str]:
    arbol = _arbol(nombre)
    for nodo in arbol.body:
        if isinstance(nodo, (ast.FunctionDef, ast.AsyncFunctionDef)) and nodo.name == funcion:
            argumentos = nodo.args
            nombres = [
                arg.arg
                for arg in (
                    list(argumentos.posonlyargs)
                    + list(argumentos.args)
                    + list(argumentos.kwonlyargs)
                )
            ]
            return set(nombres)
    raise AssertionError(f"No se encontró la función {funcion} en {nombre}.py")


def test_los_tres_componentes_existen_y_son_ast_validos() -> None:
    for nombre, ruta in ARCHIVOS.items():
        assert ruta.is_file(), f"Falta el componente {nombre}.py"
        arbol = _arbol(nombre)
        assert isinstance(arbol, ast.Module)


def test_api_publica_minima_de_cada_componente() -> None:
    assert {"ruta", "alt"} <= _argumentos_funcion("marca", "marca")
    argumentos_nfpa = _argumentos_funcion("nfpa_badge", "nfpa_badge")
    assert {"salud", "inflamabilidad", "reactividad", "especifico"} <= argumentos_nfpa
    argumentos_tabla = _argumentos_funcion("data_table_shell", "data_table_shell")
    assert {"columnas", "filas", "on_row_click"} <= argumentos_tabla
    argumentos_historial = _argumentos_funcion("historial", "historial")
    assert {
        "filas",
        "cargado",
        "error",
        "pagina",
        "total_paginas",
        "hay_anterior",
        "hay_siguiente",
        "on_anterior",
        "on_siguiente",
    } <= argumentos_historial
    argumentos_extensible = _argumentos_funcion(
        "extensible_select", "extensible_select"
    )
    assert {
        "opciones",
        "valor",
        "etiqueta",
        "on_cambio",
        "on_agregar",
        "placeholder",
    } <= argumentos_extensible
    argumentos_dialogo = _argumentos_funcion(
        "dialogo_confirmacion", "dialogo_confirmacion"
    )
    assert {
        "abierto",
        "titulo",
        "mensaje",
        "on_confirmar",
        "on_cancelar",
        "contenido",
    } <= argumentos_dialogo
    argumentos_alerta = _argumentos_funcion("alerta_stock", "alerta_stock")
    assert "estado" in argumentos_alerta
    argumentos_catalogo = _argumentos_funcion("catalogo", "seccion_catalogos")
    assert {
        "catalogos",
        "cargado",
        "error",
        "on_reintentar",
        "on_renombrar",
    } <= argumentos_catalogo
    argumentos_esqueleto = _argumentos_funcion("esqueleto", "esqueleto_catalogos")
    assert argumentos_esqueleto == set()
    argumentos_renombrar_catalogo = _argumentos_funcion(
        "dialogos_gestion", "dialogo_renombrar_catalogo"
    )
    assert {
        "abierto",
        "etiqueta_catalogo",
        "valor_actual",
        "valor_nuevo",
        "total",
        "on_cambiar_valor",
        "on_confirmar",
        "on_cancelar",
        "error",
    } <= argumentos_renombrar_catalogo
    argumentos_renombrar_responsable = _argumentos_funcion(
        "dialogos_gestion", "dialogo_renombrar_responsable"
    )
    assert {
        "abierto",
        "nombre_actual",
        "nombre_nuevo",
        "on_cambiar_nombre",
        "on_guardar",
        "on_cancelar",
        "error",
    } <= argumentos_renombrar_responsable
    argumentos_eliminar_responsable = _argumentos_funcion(
        "dialogos_gestion", "dialogo_eliminar_responsable"
    )
    assert {
        "abierto",
        "mensaje",
        "on_confirmar",
        "on_cancelar",
        "error",
    } <= argumentos_eliminar_responsable
    argumentos_boton_limpiar = _argumentos_funcion(
        "filtros", "boton_limpiar_filtros"
    )
    assert {
        "on_click",
        "etiqueta",
        "habilitado",
        "etiqueta_accesible",
    } <= argumentos_boton_limpiar
    argumentos_perfil = _argumentos_funcion("perfil_responsable", "perfil_responsable")
    assert {
        "nombre",
        "responsables",
        "entrada",
        "error",
        "abierto",
        "on_seleccionar",
        "on_agregar",
        "on_renombrar",
        "on_eliminar",
        "id_prefijo",
    } <= argumentos_perfil


def test_ningun_componente_importa_modulos_del_inventario() -> None:
    for nombre in ARCHIVOS:
        for modulo in _referencias_importadas(_arbol(nombre)):
            for prohibido in PROHIBIDOS:
                assert modulo != prohibido and not modulo.startswith(f"{prohibido}."), (
                    f"{nombre}.py no debe importar {modulo} (RF-43)"
                )


def test_nfpa_badge_y_data_table_shell_no_importan_nada_del_proyecto() -> None:
    for nombre in ("nfpa_badge", "data_table_shell"):
        for modulo in _referencias_importadas(_arbol(nombre)):
            assert not modulo.startswith("inventario_ibe"), (
                f"{nombre}.py debe ser reutilizable sin el inventario; importa {modulo}"
            )


def test_marca_solo_usa_branding_como_modulo_del_proyecto() -> None:
    referencias = _referencias_importadas(_arbol("marca"))
    assert "inventario_ibe.branding" in referencias
    for modulo in referencias:
        if modulo.startswith("inventario_ibe"):
            assert modulo == "inventario_ibe.branding", (
                f"marca.py solo puede depender de inventario_ibe.branding; importa {modulo}"
            )


def test_marca_consume_branding_sin_rutas_duplicadas() -> None:
    codigo = _leer("marca")
    assert "branding" in codigo
    assert "/logo_ucv.png" not in codigo
    assert "/logo_ciencias.webp" not in codigo


def test_reutilizables_consumen_variables_css_del_tema() -> None:
    for nombre in ARCHIVOS:
        codigo = _leer(nombre)
        assert "var(--tema-" in codigo, (
            f"{nombre}.py debe consumir variables CSS del tema con reserva (RF-22)"
        )

    codigo_nfpa = _leer("nfpa_badge")
    for variable in (
        "var(--nfpa-",
        "var(--tema-nfpa-ausente-fondo",
        "var(--tema-nfpa-ausente-texto",
        "var(--tema-nfpa-ausente-borde",
    ):
        assert variable in codigo_nfpa, (
            f"nfpa_badge.py debe usar {variable} (RF-24)"
        )


_RE_COLOR_LITERAL = re.compile(
    r"#[0-9a-fA-F]{3,8}\b|(?<![A-Za-z0-9_-])(?:rgba?|hsla?)\s*\(",
    re.IGNORECASE,
)


def _docstrings(arbol: ast.AST) -> set[int]:
    ids: set[int] = set()
    for nodo in ast.walk(arbol):
        if isinstance(
            nodo, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)
        ):
            cuerpo = getattr(nodo, "body", [])
            if (
                cuerpo
                and isinstance(cuerpo[0], ast.Expr)
                and isinstance(cuerpo[0].value, ast.Constant)
                and isinstance(cuerpo[0].value.value, str)
            ):
                ids.add(id(cuerpo[0].value))
    return ids


def _quitar_var(texto: str) -> str:
    """Elimina `var(...)` balanceados para dejar solo colores fuera de token."""
    resultado: list[str] = []
    indice = 0
    while indice < len(texto):
        if texto[indice : indice + 4].lower() == "var(":
            profundidad = 1
            indice += 4
            while indice < len(texto) and profundidad:
                if texto[indice] == "(":
                    profundidad += 1
                elif texto[indice] == ")":
                    profundidad -= 1
                indice += 1
            continue
        resultado.append(texto[indice])
        indice += 1
    return "".join(resultado)


def test_colores_solo_dentro_de_tokens_con_reserva() -> None:
    infracciones: list[str] = []
    for nombre in (
        "catalogo",
        "dialogos_gestion",
        "esqueleto",
        "dialogo_confirmacion",
        "filtros",
        "perfil_responsable",
    ):
        arbol = _arbol(nombre)
        ignorar = _docstrings(arbol)
        for nodo in ast.walk(arbol):
            if (
                isinstance(nodo, ast.Constant)
                and isinstance(nodo.value, str)
                and id(nodo) not in ignorar
            ):
                if _RE_COLOR_LITERAL.search(_quitar_var(nodo.value)):
                    infracciones.append(
                        f"{nombre}.py: color literal fuera de var(--tema-...): "
                        f"{nodo.value!r}"
                    )
    assert not infracciones, "\n".join(infracciones)


def test_init_exporta_los_componentes_reutilizables() -> None:
    ruta = COMPONENTES / "__init__.py"
    assert ruta.is_file(), "Falta inventario_ibe/components/__init__.py"
    arbol = ast.parse(ruta.read_text(encoding="utf-8"), filename=str(ruta))
    exportados: set[str] = set()
    for nodo in arbol.body:
        if isinstance(nodo, ast.Assign):
            for destino in nodo.targets:
                if isinstance(destino, ast.Name) and destino.id == "__all__":
                    if isinstance(nodo.value, (ast.List, ast.Tuple)):
                        for elemento in nodo.value.elts:
                            if isinstance(elemento, ast.Constant) and isinstance(
                                elemento.value, str
                            ):
                                exportados.add(elemento.value)
    assert {
        "marca",
        "nfpa_badge",
        "data_table_shell",
        "historial",
        "extensible_select",
        "dialogo_confirmacion",
        "alerta_stock",
        "seccion_catalogos",
        "dialogo_renombrar_catalogo",
        "dialogo_renombrar_responsable",
        "dialogo_eliminar_responsable",
        "esqueleto_catalogos",
    } <= exportados


def test_esta_prueba_no_importa_reflex_ni_componentes() -> None:
    arbol = ast.parse(
        Path(__file__).read_text(encoding="utf-8"), filename=__file__
    )
    for modulo in _referencias_importadas(arbol):
        assert not modulo.startswith("reflex"), (
            f"Las pruebas de aislamiento no deben importar reflex: {modulo}"
        )
        assert not modulo.startswith("inventario_ibe"), (
            f"Las pruebas de aislamiento no deben importar componentes: {modulo}"
        )
