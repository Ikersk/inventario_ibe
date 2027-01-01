# Plan 008 — Ajustes del historial, etiqueta «Total» y título destacado

Derivado de `specs/008-ajustes-historial-etiqueta-titulo/spec.md` (aprobada). RF-1 a
RF-18, RNF-1 a RNF-10. Sin dependencias nuevas, sin cambios de esquema (`db.py` intacto;
`models.py` solo actualiza un docstring) y sin Docker. Validación final con Chrome real
vía CDP y evidencia `E-AJT-*` (el MCP `chrome-devtools` no es operativo en este entorno,
documentado en la memoria del proyecto).

---

## 1. Archivos y responsabilidades

### Nuevos

| Archivo | Responsabilidad | RF/RNF |
|---|---|---|
| `tests/test_estado_limpieza_historial.py` | Estado del botón, del diálogo y de los flujos de la limpieza del historial (abrir, confirmar, sin responsable, historial vacío, conteo cambiado, error de BD, anuncio y foco) mediante scripts en subproceso sobre base temporal (`INVENTARIO_BD_PRUEBA`), como `tests/test_estado_gestion.py`. | RF-9 a RF-18, RNF-6, RNF-8 |
| `tests/test_trazabilidad_008.py` | Matriz RF-1 a RF-18 y RNF-1 a RNF-10 ↔ pruebas y verificaciones, sin RF huérfanos. | RNF-6, RNF-7 |
| `specs/008-ajustes-historial-etiqueta-titulo/validacion-chrome-devtools.md` y `capturas/` | Evidencia CDP (`E-AJT-01`, `E-AJT-02`, …) en escritorio 1280×800 y móvil 375 px, claro y oscuro, con limitaciones declaradas. | RNF-9 |

### Modificados

| Archivo | Cambio | RF/RNF |
|---|---|---|
| `inventario_ibe/gestion/bitacora.py` | `TIPOS_ACCION` añade el literal «limpieza de historial» (al final de la tupla cerrada). Nuevas funciones puras: `impacto_limpieza(total)`, `datos_entrada_limpieza(total)` (tipo de acción «limpieza de historial», tipo de registro «historial», nombre «Todas las entradas», impacto con singular/plural), `evaluar_limpieza_historial(total_actual, conteo_esperado)` con estados `LIMPIEZA_PROCEDER` / `LIMPIEZA_VACIO` / `LIMPIEZA_CAMBIO` y mensajes `MENSAJE_HISTORIAL_VACIO = "El historial ya está vacío."`, `MENSAJE_HISTORIAL_CAMBIO = "El historial cambió. Vuelve a intentarlo."`. No cambia ningún impacto existente. | RF-12, RF-13, RF-15, RF-16, RF-18, RNF-6 |
| `inventario_ibe/escritura.py` | `TIPOS_REGISTRO` añade «historial». Nueva `limpiar_historial(responsable, hoy, *, conteo_esperado=None, motor=None)` (devuelve `{"estado", "total"}`) que en una sola transacción borra todas las entradas y, si procede, registra la entrada de limpieza; únicos cambios de `delete` permitidos: esa función. `registrar_bitacora` sigue siendo la única función de alta. Resto de escrituras sin cambios. | RF-12, RF-13, RF-15, RF-16, RF-17, RF-18, RNF-8 |
| `inventario_ibe/models.py` | **Solo** el docstring de `HistorialCambio` (línea 76) y el comentario de `tipo_accion` (línea 84): dejan de decir «de solo anexar» y describen el vaciado total acotado. Sin tocar columnas, tipos, índices ni `__table_args__`. | RF-13, RNF-8 |
| `inventario_ibe/consulta/filtros.py` | `ETIQUETA_TOTAL = "Total"` (rótulo visible de la tarjeta sin filtro). `TOTAL_BIBLIOTECA` y `TOTAL_REACTIVOS` dejan de usarse como «sin filtro»: `hay_filtros_activos_reactivos/biblioteca` tratan como no activo solo el valor ausente o en blanco; `validar_filtros_vigentes` elimina el trato especial de «Total de reactivos»/«Total de Biblioteca» y valida todo texto como valor de catálogo real (si no existe, se restablece a sin filtro y página 1). Nueva función pura `nombre_accesible_tarjeta(es_total, tipo_valor, etiqueta, conteo)`. `agregados_biblioteca` devuelve en la primera entrada el rótulo `ETIQUETA_TOTAL` (el «total» sigue siendo la posición 0). | RF-1 a RF-4, RNF-6, RNF-7 |
| `inventario_ibe/estado.py` | `kpis_reactivos` y `kpis_biblioteca` añaden `"es_total"` (posición 0, no comparación de texto) y `"etiqueta_accesible"` (nulo salvo colisión, ver §3); la tarjeta total lleva `"etiqueta": ETIQUETA_TOTAL`. `_registro_historial` muestra «Historial» para el tipo «historial». Campos nuevos `limpieza_historial_abierta`, `limpieza_historial_conteo`, `limpieza_historial_error`, `historial_anuncio`; derivados `puede_limpiar_historial`, `limpieza_historial_mensaje`; eventos `abrir_limpieza_historial`, `cancelar_limpieza_historial`, `confirmar_limpieza_historial`; `_hay_dialogo_modal_abierto()` incluye `limpieza_historial_abierta`; `_ID_TITULO_HISTORIAL = "historial-titulo"`. Sin `.commit(` en `estado.py` (la escritura va por `escritura.py`). | RF-1, RF-2, RF-4, RF-9 a RF-18, RNF-6, RNF-8 |
| `inventario_ibe/components/kpi.py` | `tarjeta_kpi` gana prop opcional `etiqueta_accesible: Any = None`: si se pasa, el botón expone `aria-label` con ese texto además de `aria-pressed`; el contenido visible no cambia. Sin importar `estado`/`tema`. | RF-4, RNF-4 |
| `inventario_ibe/components/layout.py` | Título de la aplicación con tratamiento de título principal en `barra_lateral` (párrafo del título) y en `drawer_movil` (título del panel): `font_size: var(--tema-texto-nivel-1, 22px)`, `font_weight: var(--tema-peso-semi, 600)`, `letter_spacing: -0.02em`, `line_height: 1.2`, color de texto principal vigente. `titulo_seccion` gana parámetro opcional `id_elemento` para fijar el `id` del `h1` (destino de foco de RF-15). Sin tokens nuevos. | RF-5 a RF-7, RNF-4 |
| `inventario_ibe/components/dialogos_gestion.py` | Nueva `dialogo_limpiar_historial(abierto, mensaje, aviso, on_confirmar, on_cancelar, *, error=None)` montada sobre `dialogo_confirmacion`: título «Limpiar el historial de cambios», `mensaje` con el conteo, `contenido` con las advertencias (irreversible, el inventario no cambia, se registrará una entrada nueva) y el `aviso` de responsable; texto visible «Limpiar historial» con nombre accesible «Limpiar historial (confirmar)» y «Cancelar» con nombre accesible «Cancelar limpieza del historial»; `foco_respaldo="#historial-titulo"`. | RF-10, RF-11, RNF-4, RNF-5 |
| `inventario_ibe/paginas/reactivos.py`, `inventario_ibe/paginas/biblioteca.py` | El icono y la etiqueta de cada tarjeta KPI se deciden por `kpi["es_total"]` (ya no por comparar texto); la tarjeta total muestra `kpi["etiqueta"]` («Total») y su icono actual, y ninguna tarjeta de zona o categoría real lleva ese icono (las zonas no canónicas pasan a no llevar icono, igual que las categorías); se pasa `etiqueta_accesible=kpi["etiqueta_accesible"]` a `tarjeta_kpi`. | RF-1, RF-2, RF-4, RNF-4 |
| `inventario_ibe/paginas/historial.py` | Barra de acciones: botón «Limpiar historial» secundario con icono `trash-2` (`aria-hidden`), `id="boton-limpiar-historial"`, nombre accesible «Limpiar historial de cambios», `disabled=~EstadoConsulta.puede_limpiar_historial`, `on_click=EstadoConsulta.abrir_limpieza_historial`. Región de estado (`role="status"`, `aria-live="polite"`) en la vista con `EstadoConsulta.historial_anuncio`. `titulo_seccion("Historial de Cambios", id_elemento="historial-titulo")`. | RF-8, RF-9, RF-14, RF-15, RNF-3, RNF-4, RNF-5 |
| `inventario_ibe/paginas/consulta.py` | Monta `dialogo_limpiar_historial(...)` en la raíz junto a los demás diálogos, con `limpieza_historial_abierta`, `limpieza_historial_mensaje`, `aviso_responsable_modal`, `confirmar_limpieza_historial`, `cancelar_limpieza_historial` y `error=limpieza_historial_error`. | RF-10, RF-11, RF-16, RF-17 |
| `tests/test_gestion_bitacora.py` | Adapta `test_tipos_de_accion_son_una_lista_cerrada_en_espanol` (añade «limpieza de historial») y añade impacto/datos/evaluación de la limpieza (singular, plural, vacío, conteo cambiado, esperado nulo). | RF-12, RF-15, RF-16, RF-18, RNF-6, RNF-7 |
| `tests/test_escritura.py` | Adapta `test_bitacora_es_de_solo_anexar_en_la_api_de_escritura` (admite el borrado total dentro de `limpiar_historial`, sigue prohibiendo `update` y el borrado individual) y `test_tipos_de_registro_admiten_catalogo_en_bitacora` (añade «historial»); añade pruebas de `limpiar_historial`. | RF-12, RF-13, RF-15 a RF-18, RNF-7, RNF-8 |
| `tests/test_filtros.py`, `tests/test_estado_catalogos.py`, `tests/test_estado_recarga.py` | Adaptan los literales «Total de Biblioteca»/«Total de reactivos» de tarjeta y de valor de filtro; añaden «Total» visible, valor real «Total»/«Total de reactivos» como filtro activo, `nombre_accesible_tarjeta`, y KPI con `es_total`/`etiqueta_accesible`. | RF-1 a RF-4, RNF-7 |
| `tests/test_pulido_interfaz.py`, `tests/test_estado_gestion.py`, `tests/test_trazabilidad_002.py`, `tests/test_trazabilidad_004.py`, `tests/test_trazabilidad_007.py` | Adaptaciones puntuales de contrato (barra del historial con segundo botón secundario, `_registro_historial` «Historial», literales de tarjeta en las matrices). Sin debilitar cobertura. | RNF-7 |

### No se toca

`inventario_ibe/db.py`, `inventario_ibe/persistencia.py`, `inventario_ibe/tema.py`,
`inventario_ibe/branding.py`, `inventario_ibe/inventario_ibe.py`,
`inventario_ibe/components/historial.py`, `inventario_ibe/components/esqueleto.py`,
`inventario_ibe/components/dialogo_confirmacion.py` (ya tiene `contenido`, `error`,
`foco_respaldo`), `inventario_ibe/gestion/exportacion.py` (columnas y celdas vigentes,
RF-18), `inventario_ibe/gestion/catalogos.py`, `inventario_ibe/gestion/validacion.py`,
`inventario_ibe/gestion/importacion.py`, `inventario_ibe/gestion/responsables.py`,
`inventario_ibe/ingesta/*`, `inventario_ibe/consulta/datos.py`,
`inventario_ibe/consulta/formato.py`, `inventario_ibe/paginas/catalogos.py`,
`scripts/seed_excel.py`, `rxconfig.py`, `pyproject.toml`, `assets/`, `data/` y el
`.xlsx` original. La BD real no se usa en desarrollo ni en pruebas (copias aisladas
`data/.dev` y `tmp_path`).

---

## 2. Esquema y datos

Sin cambios de esquema: `historial_cambio` conserva sus columnas, tipos e índices. La
entrada de limpieza usa los campos existentes:

| `tipo_accion` | `tipo_registro` | `nombre_registro` | `impacto` |
|---|---|---|---|
| `limpieza de historial` | `historial` | `Todas las entradas` | `N entradas eliminadas del historial` (o `1 entrada eliminada del historial`) |

En la tabla de la vista, `_registro_historial` compone «Historial: Todas las entradas»
(etiqueta visible del tipo «historial» → «Historial»). En el `.xlsx`, cada dato va en su
columna vigente de `gestion/exportacion.py` (`Tipo de acción`, `Tipo de registro`,
`Nombre o título`, `Impacto`): no se añaden columnas ni se cambia `COLUMNAS_HISTORIAL`.

La tarjeta «Total» no es un valor de catálogo: no se almacena en `r_zona`/`b_categoria`
(el valor de filtro de la tarjeta total sigue siendo `None`).

---

## 3. Lógica pura (sin `rx`, sin BD, sin reloj)

### `inventario_ibe/gestion/bitacora.py`

```python
TIPOS_ACCION = ("creación", "edición", "edición de catálogo", "descuento",
                "eliminación", "importación", "limpieza de historial")

TIPO_ACCION_LIMPIEZA = "limpieza de historial"
TIPO_REGISTRO_LIMPIEZA = "historial"
NOMBRE_REGISTRO_LIMPIEZA = "Todas las entradas"

LIMPIEZA_PROCEDER = "proceder"
LIMPIEZA_VACIO = "vacío"
LIMPIEZA_CAMBIO = "cambio"

MENSAJE_HISTORIAL_VACIO = "El historial ya está vacío."
MENSAJE_HISTORIAL_CAMBIO = "El historial cambió. Vuelve a intentarlo."

@dataclass(frozen=True)
class ResultadoLimpieza:
    estado: str          # LIMPIEZA_PROCEDER | LIMPIEZA_VACIO | LIMPIEZA_CAMBIO
    total_actual: int
    total_eliminado: int | None   # = total_actual si procede; None si vacío/cambio
    mensaje: str | None

def impacto_limpieza(total: int) -> str            # singular/plural de «entrada eliminada»
def datos_entrada_limpieza(total: int) -> dict[str, str]
def evaluar_limpieza_historial(total_actual: int,
                               conteo_esperado: int | None) -> ResultadoLimpieza
```

`evaluar_limpieza_historial` (`hoy` no interviene: la fecha la pone `escritura` por
parámetro):

```text
si total_actual <= 0:            -> VACIO, mensaje MENSAJE_HISTORIAL_VACIO
si conteo_esperado es None:      -> PROCEDER con total_eliminado = total_actual
si total_actual != conteo_esperado: -> CAMBIO, total_actual, MENSAJE_HISTORIAL_CAMBIO
si no:                           -> PROCEDER con total_eliminado = total_actual
```

### `inventario_ibe/consulta/filtros.py`

```python
ETIQUETA_TOTAL = "Total"   # rótulo visible de la tarjeta sin filtro en ambas secciones

def nombre_accesible_tarjeta(es_total: bool, tipo_valor: str | None,
                             etiqueta: str, conteo: int | None) -> str | None
def hay_filtros_activos_reactivos(filtros) -> bool   # sin filtro = ausencia o blanco
def hay_filtros_activos_biblioteca(filtros) -> bool
def validar_filtros_vigentes(filtros_r, filtros_b, reactivos=None, libros=None)
```

`_hay_filtro_valor(valor, sin_filtro)` se invoca con `sin_filtro=None`: solo el valor
ausente o en blanco es «sin filtro». Cualquier texto no vacío —incluidos «Total»,
«Total de reactivos» y «Total de Biblioteca»— cuenta como filtro activo y se valida
como cualquier valor de catálogo (si no existe en el inventario vigente, se restablece a
sin filtro y página 1 según RF-15 de la spec 007).

`nombre_accesible_tarjeta`:

```text
si es_total: return None                                        # nombre del contenido visible
si clave_valor_catalogo(etiqueta) != "total": return None
si conteo es None: unidad = ""                                  # «—»
si tipo_valor == "Zona":  return f"Zona: {etiqueta}, {conteo} reactivos"
si tipo_valor == "Categoría":
    return f"Categoría: {etiqueta}, {conteo} materiales bibliográficos"
```

---

## 4. Escritura transaccional (`escritura.py`)

```python
def limpiar_historial(responsable: str, hoy: datetime, *,
                      conteo_esperado: int | None = None, motor=None) -> dict[str, object]
```

Pseudocódigo (bloqueo de escritura tomado por el propio `DELETE`, antes de conocer N):

```text
responsable_valido = _validar_responsable_escritura(responsable)   # ErrorValidacion en español
con _fabrica(motor)() as sesion:
    resultado = sesion.execute(delete(HistorialCambio))   # 1.ª escritura: toma el bloqueo WAL
    total = resultado.rowcount                            # N real, atómico con el borrado
    decision = evaluar_limpieza_historial(total, conteo_esperado)
    si decision.estado == LIMPIEZA_VACIO:
        sesion.rollback(); return {"estado": VACIO, "total": 0}
    si decision.estado == LIMPIEZA_CAMBIO:
        sesion.rollback(); return {"estado": CAMBIO, "total": total}   # no queda nada borrado
    datos = datos_entrada_limpieza(total)
    registrar_bitacora(sesion, hoy, responsable_valido, datos["tipo_accion"],
                       datos["tipo_registro"], datos["nombre_registro"], datos["impacto"])
    sesion.commit()                                       # borrado + entrada, todo o nada
    return {"estado": PROCEDER, "total": total}
    # excepción -> sesion.rollback() + raise (el estado muestra mensaje en español)
```

Notas:

- Un `SELECT count(*)` previo no tomaría el bloqueo de escritura en WAL y otra sesión
  podría intercalarse entre el conteo y el borrado; por eso el conteo es el `rowcount`
  del `DELETE`, dentro de la misma transacción. En el caso `CAMBIO` el `rollback`
  restituye todas las filas: no queda borrado parcial (RF-16).
- `delete(...)` se importa en `escritura.py`; `registrar_bitacora` sigue siendo la única
  alta de entradas y no se añade ninguna función de `update` ni de borrado por `id`.
- Sin `hoy` implícito: la fecha llega como parámetro desde `estado.py`
  (`datetime.now()`), igual que en el resto de escrituras.

---

## 5. Interfaz

### `EstadoConsulta` (`estado.py`)

Campos nuevos:

```python
limpieza_historial_abierta: bool = False
limpieza_historial_conteo: int = 0
limpieza_historial_error: str | None = None
historial_anuncio: str = ""            # región de estado de la vista del historial
```

Derivados nuevos:

```python
@rx.var(cache=True)
def puede_limpiar_historial(self) -> bool:
    return bool(self.historial_cargado and len(self.historial_datos) > 0)

@rx.var(cache=True)
def limpieza_historial_mensaje(self) -> str:
    # «Se eliminarán N entradas del historial. Esta acción es irreversible…» (singular/plural)
```

Eventos nuevos:

```python
@rx.event
def abrir_limpieza_historial(self) -> None
    # si no puede_limpiar_historial -> no hace nada
    # limpia error y anuncio; fija limpieza_historial_conteo = len(historial_datos);
    # abre el diálogo (limpieza_historial_abierta = True) y DESPUÉS llama a
    # exigir_responsable_activo(): al estar el diálogo abierto, _hay_dialogo_modal_abierto()
    # es True y el aviso «Selecciona un responsable para realizar cambios.» queda en
    # aviso_responsable_modal (dentro del diálogo), sin abrir el popover.

@rx.event
def cancelar_limpieza_historial(self, abierto: bool | None = None) -> None
    # cierra el diálogo y limpia su error; no escribe ni borra nada.

@rx.event
def confirmar_limpieza_historial(self) -> Any
    # responsable = exigir_responsable_activo(); si None: deja el diálogo abierto con el
    #   aviso y no escribe.
    # llama a escritura.limpiar_historial(responsable, datetime.now(),
    #   conteo_esperado=self.limpieza_historial_conteo):
    #   PROCEDER -> cierra diálogo, limpia error/aviso, _cargar_historial(), h_pagina = 1,
    #               historial_anuncio = impacto_limpieza(total) («N entradas eliminadas…»)
    #   CAMBIO   -> mantiene abierto, limpieza_historial_conteo = total_actual,
    #               limpieza_historial_error = MENSAJE_HISTORIAL_CAMBIO,
    #               _cargar_historial() (vista coherente); si total_actual == 0 -> como VACIO
    #   VACIO    -> cierra diálogo, _cargar_historial(), historial_anuncio =
    #               MENSAJE_HISTORIAL_VACIO, devuelve rx.call_script(_script_enfocar(
    #               _ID_TITULO_HISTORIAL))
    #   ErrorValidacion / Exception -> diálogo abierto con
    #               limpieza_historial_error = "No se pudo limpiar el historial. Inténtalo de nuevo."
```

Otros cambios en `estado.py`:

- `_hay_dialogo_modal_abierto()` añade `self.limpieza_historial_abierta`.
- `_registro_historial`: añade `"historial": "Historial"` al mapa de etiquetas.
- `kpis_reactivos` y `kpis_biblioteca`: cada tarjeta lleva `es_total: bool` y
  `etiqueta_accesible: str | None`; la tarjeta total lleva `etiqueta = ETIQUETA_TOTAL`
  («Total»), `zona`/`categoria = None` y `etiqueta_accesible = None`; una tarjeta real
  con texto «Total» lleva su texto real y `etiqueta_accesible =
  nombre_accesible_tarjeta(False, "Zona"|"Categoría", etiqueta, conteo)`.
- `_ID_TITULO_HISTORIAL = "historial-titulo"` junto a `_ID_FOCO_FICHA`.
- `cambiar_seccion` y `cargar_inventario` limpian `historial_anuncio` y cierran el
  diálogo de limpieza si estaba abierto.

### Componentes y páginas

- `components/kpi.py`: `tarjeta_kpi(etiqueta, conteo, activa, *, on_click, icono=None,
  etiqueta_accesible=None)`; si `etiqueta_accesible` no es `None`, se añade
  `"aria-label": etiqueta_accesible` a `custom_attrs` (junto a `aria-pressed`).
- `paginas/reactivos.py` (`_kpi_reactivo`): `rx.cond(kpi["es_total"], _tarjeta("flask-conical"),
  ...)` con el mismo encadenado para `Estantes`/`Nevera`/`Mesón 3 central` y sin icono
  (`icono=None`) para las zonas no canónicas (valor `kpi["zona"]` no nulo y distinto de
  las canónicas); `etiqueta=kpi["etiqueta"]`, `etiqueta_accesible=kpi["etiqueta_accesible"]`.
- `paginas/biblioteca.py` (`_kpi_biblioteca`): `rx.cond(kpi["es_total"], _tarjeta("book-open"),
  _tarjeta(None))` (se elimina la comparación literal) y `etiqueta_accesible` igual.
- `components/layout.py`: en `barra_lateral`, el `rx.el.p(branding.TITULO_APLICACION, …)`
  pasa a `font_size: var(--tema-texto-nivel-1, 22px)`, `font_weight:
  var(--tema-peso-semi, 600)`, `letter_spacing: -0.02em`, `line_height: 1.2` (mismo
  `color`, `overflow_wrap: anywhere`, `min_width: 0` y padding); en `drawer_movil`,
  `rx.drawer.title(branding.TITULO_APLICACION, …)` con los mismos valores. El subtítulo
  institucional, logos, navegación y pie no cambian. `titulo_seccion(texto, *,
  id_elemento: str | None = None)` añade `id=id_elemento` al `h1` solo si se pasa.
- `components/dialogos_gestion.py`: `dialogo_limpiar_historial` (firmas y textos en §1).
- `paginas/historial.py`: `_barra_acciones()` añade el botón con `disabled` y
  `aria-label`; `_vista_historial()` añade `titulo_seccion(..., id_elemento=...)` y la
  región de estado `rx.el.p(EstadoConsulta.historial_anuncio, role="status",
  custom_attrs={"aria-live": "polite"})`, visible solo cuando hay anuncio
  (`rx.cond(EstadoConsulta.historial_anuncio != "", …, rx.fragment())`).
- `paginas/consulta.py`: monta `dialogo_limpiar_historial(...)` en la raíz.

---

## 6. Decisiones justificadas (con alternativa descartada)

1. **Etiqueta visible separada del «sin filtro».** Nueva constante `ETIQUETA_TOTAL =
   "Total"` y `TOTAL_BIBLIOTECA`/`TOTAL_REACTIVOS` dejan de usarse como centinela: «sin
   filtro» es solo `None`/blanco. *Descartado:* sustituir el texto de `TOTAL_BIBLIOTECA`
   por «Total» y seguir comparando el texto (colisiona con una zona o categoría real
   «Total» y convierte un texto en semántica de filtro, RNF-4 de la spec).
2. **Tarjeta total por posición / `es_total`, no por texto.** `kpis_reactivos` (primera
   entrada) y `kpis_biblioteca` (posición 0 de `agregados_biblioteca`) marcan la tarjeta
   total con `es_total`. *Descartado:* comparar `etiqueta == ETIQUETA_TOTAL` en las
   páginas (rompe con una categoría real «Total»).
3. **Nombre accesible solo en caso de colisión.** `etiqueta_accesible` es `None` salvo
   que el valor real coincida con «Total», en cuyo caso el nombre incluye tipo y conteo.
   *Descartado:* `aria-label` con tipo y conteo para todas las tarjetas (cambia el nombre
   accesible de todas las zonas y categorías sin necesidad).
4. **Icono exclusivo de la tarjeta total.** En Reactivos la tarjeta total conserva
   `flask-conical`; las zonas no canónicas pasan a no llevar icono (como las
   categorías). *Descartado:* dar a las zonas no canónicas otro icono distinto (añade un
   elemento visual no pedido); *descartado:* cambiar el icono de la tarjeta total.
5. **`DELETE` con `rowcount` como conteo atómico.** El `DELETE` dentro de la transacción
   toma el bloqueo de escritura y devuelve N; si N no coincide con el mostrado se hace
   `rollback` (nada borrado). *Descartado:* `SELECT count(*)` y luego `DELETE` (el
   `SELECT` no toma el bloqueo en WAL: dos equipos podrían vaciar a la vez); *descartado:*
   `BEGIN IMMEDIATE` con `isolation_level=None` (obliga a tocar la configuración del
   motor de `db.py`).
6. **Título con los tokens del nivel 1 ya existentes.** 22 px / 600 / −0,02 em / 1,2 con
   `var(--tema-…)`, sin tokens nuevos. *Descartado:* un nivel tipográfico nuevo o un
   tamaño intermedio (la escala es cerrada, RNF-4 de la spec 003, y
   `tests/test_tipografia_ritmo.py::test_peso_600_solo_en_titulos_22_y_contadores_20`).
7. **Diálogo con el aviso de responsable dentro, sin selector.** Se reutiliza el patrón
   de `exigir_responsable_activo()` (el aviso cae en `aviso_responsable_modal` cuando hay
   un modal abierto) y se marca `limpieza_historial_abierta` antes de llamarlo. El
   usuario cierra, elige responsable en el chip y reabre. *Descartado:* poner el selector
   de responsable dentro del diálogo (contradice `perfil_responsable` y el patrón de la
   spec 007); *descartado:* bloquear la apertura como hace `_pedir_eliminacion` (la spec
   exige que el diálogo informe del requisito).
8. **Espacio para el aviso dentro del diálogo:** `dialogo_confirmacion` ya acepta
   `contenido`, `error` y `foco_respaldo`; no se toca. *Descartado:* crear un diálogo
   nuevo desde `rx.alert_dialog` duplicando foco y `stop_propagation`.
9. **Foco al cerrar:** `dialogo_confirmacion` devuelve el foco al botón que abrió el
   diálogo; si ese botón quedó deshabilitado (historial vacío tras la operación),
   `foco_respaldo="#historial-titulo"` lo manda al título de la sección, que gana `id`
   por el parámetro nuevo de `titulo_seccion`. *Descartado:* dejar el foco en `body`
   (accesibilidad) o en el propio diálogo (se cierra).
10. **Estado vacío y botón deshabilitado:** el botón se muestra en la vista cargada y
    con error de lectura, deshabilitado si no hay entradas o falló la lectura; el
    esqueleto de carga no cambia (005/006). *Descartado:* añadir el botón deshabilitado
    al esqueleto (toca el esqueleto fijado por 005/006 y sus pruebas).
11. **Exportación sin cambios de formato:** `gestion/exportacion.py` no se toca; la
    entrada de limpieza se exporta con sus seis columnas vigentes. *Descartado:* añadir
    una columna combinada «Registro» (cambia el formato aprobado de la spec 004).
12. **Anuncio en la vista, no en el diálogo:** `historial_anuncio` es una región de
    estado de `paginas/historial.py` (el diálogo se cierra). *Descartado:* anunciar
    dentro del diálogo (desaparece al cerrarse) o con un modal nuevo.

---

## 7. Estrategia de pruebas (`uv run pytest`, sin red, sin BD real)

- **Aislamiento:** las pruebas de escritura y estado usan bases temporales (`tmp_path`,
  con la fixture `bd` de `tests/test_escritura.py` u homóloga del archivo de pruebas) y
  scripts en subproceso con `INVENTARIO_BD_PRUEBA` como `tests/test_estado_gestion.py`;
  nunca `data/inventario.db` ni el `.xlsx` original
  (`data/inventario lab biofisica ibe.xlsx`).
- **TDD:** en cada tarea, primero la prueba en rojo, luego el código, `uv run pytest -q`
  en verde y la tarea marcada. Ninguna tarea se cierra con pruebas en rojo.
- **Pruebas nuevas y adaptadas por tarea:**
  - *Bitácora pura* (`tests/test_gestion_bitacora.py`): adaptación de la tupla cerrada y
    pruebas de `impacto_limpieza` (1 / N), `datos_entrada_limpieza`, y
    `evaluar_limpieza_historial` (vacío, proceder con y sin conteo esperado, cambio).
  - *Escritura* (`tests/test_escritura.py`): adaptación de la prueba de solo anexar y de
    `TIPOS_REGISTRO`; pruebas de `limpiar_historial` (vacía N entradas y deja
    exactamente 1 con los campos y el impacto; conserva reactivos, materiales y
    responsables; `conteo_esperado` coincidente procede; no coincidente no borra ni
    escribe y devuelve `total`; historial vacío no escribe; fallo inyectado revierte todo;
    no se añade función de actualización ni borrado por `id`).
  - *Filtros y KPI* (`tests/test_filtros.py`, `tests/test_estado_recarga.py`,
    `tests/test_estado_catalogos.py`): etiqueta «Total», valor real «Total»/«Total de
    reactivos»/«Total de Biblioteca» como filtro activo y validado como cualquier valor,
    `nombre_accesible_tarjeta`, `kpis_*` con `es_total` y `etiqueta_accesible`.
  - *Componentes y páginas* (`tests/test_pulido_interfaz.py` y
    `tests/test_estado_gestion.py` como fuente de aserciones de interfaz): `tarjeta_kpi`
    con `aria-label`; páginas de Reactivos y Biblioteca sin comparaciones literales de
    «Total de …», sin icono en zonas no canónicas; `layout.py` con nivel 1 y peso 600
    para el título en barra lateral y drawer; `historial.py` con botón secundario,
    `disabled`, `aria-label`, `trash-2`, `aria-hidden`, región de estado y `id` del
    título; `dialogo_limpiar_historial` con título, conteo, textos de irreversibilidad,
    nombres accesibles de botones y `foco_respaldo`.
  - *Estado* (`tests/test_estado_limpieza_historial.py`, nuevo): `puede_limpiar_historial`
    (vacío, cargado con entradas, error de lectura), abrir con y sin responsable activo
    (aviso dentro del diálogo, sin popover), confirmar sin responsable (no escribe, diálogo
    abierto), confirmar con responsable (vacía, cierra, recarga, página 1, anuncio,
    contador 1), conteo cambiado (mensaje literal, conteo actualizado, sin escritura),
    conteo cambiado a 0 y confirmar con historial vacío (mensaje literal y foco al
    título), error de BD (mensaje en español, diálogo abierto), y que `estado.py` sigue
    sin `.commit(`.
  - *Trazabilidad y regresión* (`tests/test_trazabilidad_008.py`, nuevo; adaptaciones en
    `test_trazabilidad_002.py`, `test_trazabilidad_004.py`, `test_trazabilidad_007.py`).
- **Rendimiento (RNF-2):** medición con 5.000 entradas sintéticas en una base temporal
  (script de validación, no en la suite) del tiempo de limpieza (incluida recarga y
  sincronización de estado) y de la vista paginada; si la vista no cumple (< 3 s), se
  traslada el corte de página y el conteo a la consulta (`_leer_historial` lee solo la
  página vigente y el total) sin cambiar el esquema; la limpieza no debe cambiar.
- **Pruebas que no se tocan:** carga del Excel original, tipos, normalización, orden,
  formatos, alertas, filtros no modificados, normativa, exportación y negocio de catálogos,
  responsables, importación y validación.

---

## 8. Trazabilidad RF ↔ tareas

| RF | Tarea |
|---|---|
| RF-1, RF-2, RF-3, RF-4 | T3 (puro y estado), T4 (componentes y páginas) |
| RF-5, RF-6, RF-7 | T5 |
| RF-8, RF-10, RF-11 | T6 (estado), T7 (componentes y páginas) |
| RF-9 | T6 (`puede_limpiar_historial`), T7 (botón y `disabled`) |
| RF-12, RF-13 | T1 (puro), T2 (escritura), T6/T7 (interfaz) |
| RF-14, RF-15, RF-16, RF-17 | T1, T2, T6, T7 |
| RF-18 | T1, T2, T6 (anuncio), T8 (exportación e integridad) |
| RNF-1, RNF-2 | T8 (comprobación de dependencias y medición) |
| RNF-3, RNF-4, RNF-5 | T4, T5, T7, T9 (CDP) |
| RNF-6, RNF-7 | T1–T8 (pruebas y matriz en T8) |
| RNF-8 | T2, T6, T8 |
| RNF-9, RNF-10 | T9 |

---

## 9. Riesgos y notas de implementación

- **No tocar la BD real ni el Excel:** pruebas y validaciones siempre sobre `tmp_path`
  o `data/.dev`; no ejecutar `init_db()` ni la carga desde el directorio real; al
  terminar, borrar `data/.dev`, WAL/SHM y temporales y verificar las huellas de
  `data/inventario.db` y del `.xlsx`.
- **`estado.py` sin `.commit(`:** lo comprueba
  `tests/test_estado_gestion.py::test_estado_define_campos_eventos_y_lectura_de_historial`.
- **Radix/Reflex 0.12:** `rx.alert_dialog.action` cierra el diálogo al pulsar; el estado
  debe manejar el error manteniendo `limpieza_historial_abierta = True` (patrón ya
  resuelto por `dialogo_confirmacion`). No interpolar `str(state_var)` en `_js_expr`.
- **`custom_attrs` con `aria-label` condicional:** `tarjeta_kpi` solo añade la clave si
  `etiqueta_accesible` no es `None` (evita `aria-label` vacío en las tarjetas normales).
- **`test_peso_600_solo_en_titulos_22_y_contadores_20`:** el peso 600 del título debe ir
  en el mismo diccionario de estilo que `var(--tema-texto-nivel-1, 22px)` (ventana de
  ±8 líneas del test).
- **Barra lateral a 1280×800:** el título pasa de ~2 a ~3 líneas; verificar por CDP que
  logos, título, cuatro botones y pie caben sin scroll interno (RF-6). Si no cabe, ajustar
  solo el padding vertical del bloque del título, no el tamaño.
- **Filtros con valores heredados:** un filtro guardado en sesión con el texto «Total de
  Biblioteca» que no existe en el inventario se restablece a sin filtro y página 1 en la
  siguiente validación (RF-15 de la spec 007); no hay migración de estado.
- **Rendimiento de la limpieza con 5.000 entradas:** un único `DELETE` y un `INSERT`; si
  la recarga posterior de la bitácora domina el tiempo, aplicar la paginación en la
  consulta de `_leer_historial` (contingencia de RNF-2) sin tocar el esquema.
- **Higiene de validación:** matar solo procesos propios, no usar `pkill -f` con cadenas
  del propio comando, no dejar Chrome ni `reflex run` vivos, ni `data/.dev`.
