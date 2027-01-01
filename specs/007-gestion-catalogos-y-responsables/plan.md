# Plan 007 — Gestión de catálogos y responsables

Derivado de `specs/007-gestion-catalogos-y-responsables/spec.md` (aprobada). RF-1 a
RF-32, RNF-1 a RNF-10. Sin dependencias nuevas, sin cambios de esquema (`models.py`,
`db.py` y el libro original no se tocan) y sin Docker. Validación final con Chrome real
vía CDP y evidencia `E-CAT-*` (el MCP `chrome-devtools` no es operativo en este
entorno, documentado en la memoria del proyecto).

## 1. Archivos y responsabilidades

### Nuevos

| Archivo | Responsabilidad | RF/RNF |
|---|---|---|
| `inventario_ibe/gestion/responsables.py` | Validación pura del nombre de responsable (normalización de espacios, clave sin mayúsculas, 1–60, mensajes en español) y composición del mensaje de confirmación de eliminación (activo y número de entradas en bitácora). Sin `rx`, sin BD. | RF-28, RF-30, RNF-6 |
| `inventario_ibe/components/catalogo.py` | Componente aislado de la sección «Catálogos»: lista los ocho catálogos en orden fijo, una fila por valor con grafía representativa, conteo de registros y acción «Renombrar»; estado vacío por catálogo; estados de carga/error con «Reintentar» si se le pasan; sin acción «Eliminar»; tokens con `var(--tema-..., reserva)`, sin importar `estado`/`tema`. | RF-1, RF-2, RF-4, RF-5, RF-7, RNF-3 a RNF-5, RNF-9 |
| `inventario_ibe/components/dialogos_gestion.py` | Diálogos aislados de renombrar catálogo, renombrar responsable y eliminar responsable, montados sobre `dialogo_confirmacion` con campo de texto cuando aplica; mensajes, valores, conteos y acciones recibidos por props; nombres accesibles en español; sin importar `estado`/`tema`. | RF-8, RF-9, RF-27, RF-28, RF-30, RNF-4, RNF-5 |
| `inventario_ibe/paginas/catalogos.py` | Contenido de la sección «Catálogos»: título, estados carga/error/vacío y montaje de `catalogo.seccion_catalogos` con las variables y handlers de `EstadoConsulta`. | RF-1 a RF-7, RNF-3 a RNF-5 |
| `specs/007-gestion-catalogos-y-responsables/validacion-chrome-devtools.md` y capturas `E-CAT-*` | Evidencia de validación con Chrome real vía CDP en escritorio/móvil y claro/oscuro, con limitaciones declaradas. | RNF-9 |

### Modificados

| Archivo | Cambio | RF/RNF |
|---|---|---|
| `inventario_ibe/gestion/catalogos.py` | Metadatos de los 8 catálogos (`DefinicionCatalogo`, `CATALOGOS` en orden fijo), identidad/clase de equivalencia por catálogo (espacios normalizados, sin distinguir mayúsculas, tildes significativas), `valores_catalogo` (grafía representativa más frecuente, empate por `id`, conteo sumado de variantes), `opciones_catalogo`/`resolver_valor` sobre clases, `evaluar_renombrado` (vacío, duplicado, corrección de grafía, bloqueo a «Puro» con concentración numérica, inexistente), identificadores/orden de zonas canónicas por identidad de catálogo, etiqueta de coincidencia ubicación=zona y `es_puro_unidad`. Mantiene sugerencias NFPA. | RF-2 a RF-4, RF-7, RF-9, RF-10, RF-12 a RF-14, RF-18, RF-19, RF-23, RNF-6 |
| `inventario_ibe/gestion/validacion.py` | Deja de validar contra las listas fijas `UNIDADES_CANTIDAD`/`UNIDADES_CONCENTRACION` (se conservan como alias heredados hasta que T7 sustituye los desplegables del formulario); `validar_unidad` acepta texto abierto normalizado, vacío/solo espacios = ausente, y rechaza tipos no texto; `validar_reactivo` aplica la regla de «Puro» con `catalogos.es_puro_unidad` (sin distinguir mayúsculas/espacios). Resto de gramáticas de cantidad, concentración, envases y NFPA intactas. | RF-21, RF-23, RNF-6 |
| `inventario_ibe/gestion/bitacora.py` | Añade `TIPOS_ACCION` el literal «edición de catálogo»; `impacto_catalogo(definicion, valor_anterior, valor_nuevo, total)` y `datos_entrada_catalogo(...)` con `tipo_accion`, `tipo_registro="catálogo"`, `nombre_registro="<Catálogo>: <valor de origen>"` e impacto legible con singular/plural de la entidad. No cambia los impactos de creación/edición/descuento/eliminación/importación. | RF-12, RNF-6 |
| `inventario_ibe/gestion/importacion.py` | Unidades abiertas: normaliza espacios, celda vacía o solo espacios = ausente, acepta cualquier texto no vacío sin lista cerrada y ya no las manda a `observaciones` como no conformes; la detección de «Puro» usa `catalogos.es_puro_unidad` (no igualdad exacta) y conserva el valor numérico no conforme en observaciones. No cambia el resto de la lectura del lote. | RF-24, RF-25, RNF-6, RNF-7 |
| `inventario_ibe/escritura.py` | `TIPOS_REGISTRO` admite «catálogo»; `renombrar_valor_catalogo(clave_catalogo, valor_origen, valor_nuevo, responsable, hoy, *, motor=None)` evalúa con la lógica pura y actualiza en una sola transacción el campo del catálogo en los registros de la clase, con la entrada de bitácora en el mismo `commit` y rollback total; `buscar_responsable(nombre)` (solo lectura) devuelve la grafía vigente o `None`; `renombrar_responsable(nombre_actual, nombre_nuevo, hoy=None, *, motor=None)` valida y actualiza la tabla (sin bitácora); `eliminar_responsable(nombre, hoy=None, *, motor=None)` elimina (sin bitácora); `contar_entradas_responsable(nombre)` (solo lectura) para el aviso del diálogo. `agregar_responsable` y el resto de escrituras no cambian de firma. | RF-3, RF-4, RF-11 a RF-14, RF-16, RF-23, RF-28, RF-30, RF-32, RNF-6, RNF-8 |
| `inventario_ibe/consulta/filtros.py` | Añade `SECCION_CATALOGOS`; `agregados_reactivos` pasa a `AgregadosReactivos(total, zonas)` con una entrada por zona presente (clases de catálogo), orden canónico por identidad y luego alfabético; `opciones_ubicacion` agrupa clases por (zona, ubicación) con `valor` único que identifica el par, ordena zonas canónicas con identidad de catálogo y aplica etiquetas de coincidencia de RF-18; `seleccionar_ubicacion` acepta el `valor` del par y fija zona+ubicación; `hay_filtros_activos_reactivos`/`hay_filtros_activos_biblioteca` implementan la definición de «Filtro activo»; `actualizar_filtros_tras_renombrado` actualiza zona/ubicación/categoría de Biblioteca si apuntan a la clase renombrada. Conserva el resto de filtros, orden y paginación existentes (aceptación de tildes en filtros intacta, RNF-7). | RF-15, RF-18, RF-19, RF-26, RNF-6, RNF-7 |
| `inventario_ibe/estado.py` | Añade `SECCION_CATALOGOS` a `SECCIONES` y navegación; variables derivadas de la sección «Catálogos» (valores por catálogo, carga/error/vacío, `hay_filtros_reactivos`/`hay_filtros_biblioteca`, catálogos de unidades); estado y handlers del diálogo de renombrado de catálogo; estado y handlers de renombrar/eliminar responsable; `exigir_responsable_activo()` comprueba la vigencia en la tabla con `escritura.buscar_responsable` antes de abrir formularios y antes de cada escritura, limpia activo/recordado y muestra el aviso si no existe; `agregar_valor_catalogo`/`_opciones_catalogo_campo` cubren las dos unidades; `_registro_historial` muestra el tipo «Catálogo»; `reintentar_catalogos`; `_cargar_*` y refresco tras cualquier escritura. | RF-1, RF-5 a RF-17, RF-19, RF-26 a RF-30, RF-32, RNF-6, RNF-8 |
| `inventario_ibe/components/dialogo_confirmacion.py` | Añade prop opcional `contenido` (nodo para campo de texto/valores) entre la descripción y el error; mantiene comportamiento del diálogo de eliminación de registros; conserva foco atrapado y devolución. | RF-8, RF-28, RF-30, RNF-4 |
| `inventario_ibe/components/filtros.py` | `boton_limpiar_filtros` gana props `habilitado` (atributo `disabled` y estilo deshabilitado con tokens) y `etiqueta_accesible` para nombres accesibles únicos de barra y estado vacío; resto de controles sin cambios. | RF-26, RNF-4 |
| `inventario_ibe/components/formulario.py` | Sustituye los desplegables fijos de `unidad` y `concentracion_unidad` por `_campo_extensible` con `EstadoConsulta.catalogo_unidades_cantidad`/`catalogo_unidades_concentracion` y placeholder «Sin unidad»; elimina imports de constantes fijas; el resto de campos (extensibles y fijos) permanece. | RF-17, RF-20, RNF-3, RNF-4 |
| `inventario_ibe/components/perfil_responsable.py` | Añade props opcionales `on_renombrar` y `on_eliminar`; cada opción de la lista muestra acciones con nombres accesibles «Renombrar responsable <nombre>» y «Eliminar responsable <nombre>» sin interferir con la selección; conserva aislamiento y tokens; si no se pasan callbacks no renderiza acciones (compatibilidad). | RF-27, RNF-4, RNF-5 |
| `inventario_ibe/components/layout.py` | Añade la entrada «Catálogos» en `navegacion_secciones` (sin contador, `_boton_seccion` admite ocultarlo) para sidebar y drawer; propaga los callbacks de renombrar/eliminar responsable al popover en ambas instancias; `estructura_consulta` recibe y reenvía las props nuevas. | RF-1, RF-27, RNF-3 |
| `inventario_ibe/components/esqueleto.py` | Añade `esqueleto_catalogos()` con el patrón de carga vigente para la sección «Catálogos» (sin salto, tokens). | RF-5, RNF-3, RNF-4 |
| `inventario_ibe/paginas/consulta.py` | Selecciona `contenido_catalogos()` cuando `seccion_activa == "catalogos"`; monta en la raíz los diálogos de renombrar catálogo, renombrar responsable y eliminar responsable junto a los existentes; pasa props nuevas a `estructura_consulta`. | RF-1, RF-8, RF-28, RF-30 |
| `inventario_ibe/paginas/reactivos.py`, `paginas/biblioteca.py` | Añaden `boton_limpiar_filtros` a la barra de filtros con `habilitado=EstadoConsulta.hay_filtros_*` y `etiqueta_accesible="Limpiar filtros de …"`; la acción del estado vacío se muestra con `rx.cond(EstadoConsulta.hay_filtros_*, boton_limpiar_filtros(..., etiqueta_accesible="Limpiar filtros del estado vacío de …"), rx.fragment())`. | RF-26, RNF-4 |
| `tests/test_gestion_catalogos.py` | Actualiza la prueba de grafía (`test_opciones_catalogo_preserva_la_grafia_del_primer_valor`, adaptada a la grafía representativa) y amplía identidad, independencia, conteo, orden, renombrado, Puro, etiquetas y canónicas. | RF-2 a RF-4, RF-9, RF-10, RF-12, RF-18, RF-23, RNF-7 |
| `tests/test_gestion_validacion.py`, `tests/test_importacion.py`, `tests/test_exportacion.py` | Adaptan las pruebas de contrato sustituido (litros/ML/m y gal/desconocida; detección exacta de «Puro») y añaden unidades abiertas, ausencia y round-trip. | RF-20 a RF-25, RNF-7 |
| `tests/test_gestion_bitacora.py`, `tests/test_escritura.py` | Añaden tipo de acción de catálogo, formato de entrada, renombrado transaccional, rollback, responsables y búsqueda de vigencia; conservan las pruebas existentes. | RF-3, RF-4, RF-11 a RF-14, RF-23, RF-28, RF-30, RNF-7 |
| `tests/test_filtros.py`, `tests/test_estado_recarga.py`, `tests/test_estado_gestion.py` | Adaptan `test_agregados_reactivos_incluye_zonas_en_cero`, las expectativas de KPI fijas y los fixtures de responsable activo en tabla; añaden canónicas, ubicaciones repetidas, filtros activos, refresco y guardia de vigencia. | RF-18, RF-19, RF-26, RF-29, RNF-7 |
| `tests/test_estado_catalogos.py` (nuevo) | Estado de la sección «Catálogos», carga/error/vacío/`Reintentar`, renombrado (valida, rechaza duplicado, Puro, inexistente, cancelar, sin responsable), filtros y páginas tras renombrar, diálogos de responsable, activo vigente antes de cada escritura y refresco tras escrituras ordinarias. | RF-1, RF-5 a RF-17, RF-19, RF-26 a RF-30, RF-32, RNF-6 |
| `tests/test_componentes_aislamiento.py`, `tests/test_perfil_responsable.py`, `tests/test_pulido_interfaz.py`, `tests/test_catalogo_componentes.py` (nuevo) | Aislamiento de componentes nuevos/extendidos, textos/nombres accesibles, ausencia de «Eliminar» en catálogos, diálogos (contenido/botones/foco), botón «Limpiar filtros» deshabilitado/habilitado y nombres únicos, nav «Catálogos». | RF-1, RF-2, RF-4, RF-8, RF-26 a RF-28, RF-30, RNF-4, RNF-5, RNF-9 |
| `tests/test_migracion.py`, `tests/test_trazabilidad_002.py`, `tests/test_trazabilidad_004.py`, `tests/test_trazabilidad_003.py`, `tests/test_trazabilidad_005.py`, `tests/test_trazabilidad_007.py` (nuevo) | Comprueban esquema intacto; actualizan matrices 002/004 y referencias afectadas; nueva matriz RF ↔ prueba de la 007; verifican que RF-31 (alertas sin cambio) sigue en verde. | RF-4, RF-31, RF-32, RNF-7, RNF-8 |

### No se toca

`inventario_ibe/models.py`, `inventario_ibe/db.py`, `inventario_ibe/persistencia.py`,
`inventario_ibe/ingesta/*`, `inventario_ibe/gestion/alertas.py`,
`inventario_ibe/gestion/consumo.py`, `inventario_ibe/gestion/exportacion.py`,
`inventario_ibe/consulta/datos.py`, `inventario_ibe/consulta/formato.py`,
`inventario_ibe/tema.py`, `inventario_ibe/inventario_ibe.py`,
`scripts/seed_excel.py`, `rxconfig.py`, `pyproject.toml`, `assets/`, `data/` y el
`.xlsx` original. La BD real no se usa en desarrollo ni en pruebas (copias aisladas
`data/.dev` y `tmp_path`).

---

## 2. Modelo de catálogos y esquema

No hay cambios de esquema: ni tablas ni columnas nuevas. La bitácora usa los campos
existentes de `historial_cambio` (`tipo_accion`, `tipo_registro`, `nombre_registro`,
`impacto`); `tipo_registro` admite el texto «catálogo» y `tipo_accion` admite «edición
de catálogo». Los catálogos siguen siendo derivados de los registros.

| Orden | Clave de catálogo | Etiqueta | Registro/campo | Entidad (singular/plural) |
|---|---|---|---|---|
| (1) | `zona` | Zona | reactivo / `zona` | reactivo / reactivos |
| (2) | `ubicacion` | Ubicación | reactivo / `ubicacion` | reactivo / reactivos |
| (3) | `categoria_reactivo` | Categoría | reactivo / `categoria` | reactivo / reactivos |
| (4) | `categoria_biblioteca` | Categoría | bibliográfico / `categoria` | material bibliográfico / materiales bibliográficos |
| (5) | `recipiente` | Recipiente | reactivo / `recipiente` | reactivo / reactivos |
| (6) | `nfpa_especifico` | Peligro específico | reactivo / `nfpa_especifico` | reactivo / reactivos |
| (7) | `unidad_cantidad` | Unidad de cantidad | reactivo / `unidad` | reactivo / reactivos |
| (8) | `unidad_concentracion` | Unidad de concentración | reactivo / `concentracion_unidad` | reactivo / reactivos |

Identidad de una clase: `(clave_catalogo, espacios_normalizados.casefold)`; las tildes
se conservan (dos textos que difieren solo en una tilde son valores distintos). La
grafía representativa es la más frecuente de la clase (empate: registro de `id` más
bajo); el conteo es la suma de todas las variantes de la clase. Las zonas canónicas se
reconocen por esta misma identidad (sin plegar tildes).

---

## 3. Lógica pura (sin `rx`, sin BD, sin reloj)

Todas las funciones reciben sus entradas por argumento y son deterministas. Ninguna
lee el reloj: las que necesitan fecha reciben `hoy: datetime` por parámetro (por
ejemplo `impacto_creacion`, y las funciones de escritura de §4); las funciones de
catálogos, filtros y mensajes no dependen del tiempo.

### `inventario_ibe/gestion/catalogos.py`

```python
@dataclass(frozen=True)
class DefinicionCatalogo:
    clave: str; etiqueta: str; tipo_registro: str; campo: str
    entidad_singular: str; entidad_plural: str

CATALOGOS: tuple[DefinicionCatalogo, ...]  # 8 en orden fijo (1)-(8)
CANONICAS_ZONA = ("Estantes", "Nevera", "Mesón 3 central")

def definicion_catalogo(clave: str) -> DefinicionCatalogo | None
def normalizar_valor_catalogo(texto: object) -> str       # ErrorCatalogo si vacío
def clave_valor_catalogo(texto: object) -> str | None     # espacios + casefold, tildes intactas
def clave_clase(clave_catalogo: str, texto: object) -> tuple[str, str] | None
def es_puro_unidad(texto: object) -> bool                 # normalizado == "puro"
def clases_catalogo(registros, definicion) -> dict[str, ClaseValor]
def valores_catalogo(registros, definicion) -> list[ValorCatalogo]
    # ValorCatalogo(definicion, clave, representativa, total, variantes, ids)
def opciones_catalogo(valores: Iterable[object]) -> list[str]   # representativas, orden spec 002
def resolver_valor(opciones, texto: str) -> str
def evaluar_renombrado(registros, definicion, valor_origen, texto_nuevo) -> ResultadoRenombrado
    # ResultadoRenombrado(estado, mensaje, valor_origen, valor_nuevo,
    #                     registros_afectados, ids_afectados, registros_puro)
def posicion_zona_canonica(texto: object) -> int | None
def etiqueta_ubicacion(zona: str, ubicacion: str) -> str
def opciones_nfpa(presentes: Iterable[object]) -> list[str]     # sugerencias base + reps
```

- `clases_catalogo` agrupa los registros con el campo no vacío por identidad, guarda
  `representativa` (más frecuente / empate por `id`), `total` sumado e `ids`.
- `valores_catalogo` ordena las clases con `clave_orden` de la spec 002 (NFKD, tildes
  plegadas y `ñ`→`n` solo para ordenar), con empate por clave y grafía representativa.
- `evaluar_renombrado` devuelve `estado` en {`inexistente`, `rechazado_vacio`,
  `rechazado_duplicado`, `rechazado_puro`, `sin_cambio`, `actualizar`} y nunca toca
  datos. `rechazado_puro` solo aplica a `unidad_cantidad`/`unidad_concentracion` cuando
  el destino normalizado es «Puro» y cuenta los registros afectados con
  `concentracion_valor` numérico.
- `etiqueta_ubicacion`: si las clases de zona y ubicación coinciden, devuelve
  `<ubicación> (mesón)` solo si la zona es la clase canónica «Mesón 3 central»; en
  cualquier otra zona devuelve `<ubicación> (ubicación)`.
- Se conservan `ErrorCatalogo`, `SUGERENCIAS_NFPA` y `opciones_nfpa` como contrato
  público (con la nueva representativa).

### `inventario_ibe/gestion/responsables.py`

```python
LONGITUD_MINIMA_RESPONSABLE = 1
LONGITUD_MAXIMA_RESPONSABLE = 60
def normalizar_nombre_responsable(nombre: object) -> str   # ErrorValidacion/ErrorNombreResponsable
def clave_responsable(nombre: str) -> str                  # espacios + casefold
def validar_nombre_responsable(nombre: object, existentes: Iterable[str],
                               nombre_actual: str | None = None) -> str
def mensaje_eliminar_responsable(nombre: str, *, es_activo: bool, entradas: int) -> str
```

Los mensajes en español: vacío, más de 60 caracteres, duplicado y avisos de eliminación
(activo y entradas en bitácora que conservarán su nombre).

### `inventario_ibe/gestion/validacion.py`

- `validar_unidad(valor)`: ausente/`None`/cadena vacía o solo espacios → válido
  (unidad ausente); cadena con contenido → válido normalizado; no texto → mensaje de
  error en español.
- `validar_reactivo(datos)` deja de usar listas fijas y usa `validar_unidad` para
  `unidad` y `concentracion_unidad`; conserva todas las demás reglas; aplica «Puro»
  con `catalogos.es_puro_unidad` y rechaza valor numérico con el mensaje actualizado.
- `validar_unidad_cantidad`/`validar_unidad_concentracion` quedan como alias de
  `validar_unidad` solo para no romper imports internos; los tests de contrato se
  adaptan a la nueva semántica.

### `inventario_ibe/gestion/bitacora.py`

- `TIPOS_ACCION` añade `"edición de catálogo"` (sin tipo de eliminación de catálogo).
- `impacto_catalogo(definicion, valor_anterior, valor_nuevo, total)` compone:
  `Valor anterior: «X» · Valor nuevo: «Y» · N reactivos actualizados` (o
  `materiales bibliográficos`, con singular/plural correcto).
- `datos_entrada_catalogo(definicion, valor_anterior, valor_nuevo, total) -> dict`
  con `tipo_accion="edición de catálogo"`, `tipo_registro="catálogo"`,
  `nombre_registro=f"{definicion.etiqueta}: {valor_anterior}"` e `impacto`.

### `inventario_ibe/gestion/importacion.py`

- En reactivos, `unidad` y `concentracion_unidad` se leen como texto abierto:
  `normalizar_espacios` (vacío/solo espacios → ausente), sin rechazo por lista cerrada
  y sin añadir aviso de no conforme por unidad. Se conserva la grafía normalizada.
- La regla de «Puro» con valor numérico usa `catalogos.es_puro_unidad` sobre la unidad
  normalizada; si hay valor numérico, se conserva en `observaciones` como no conforme
  y se deja el valor ausente, como antes.
- `duplicados.py`, alias de columnas y exportación permanecen iguales; el round-trip
  se comprueba en pruebas.

### `inventario_ibe/consulta/filtros.py`

```python
SECCION_CATALOGOS = "catalogos"
@dataclass(frozen=True)
class AgregadosReactivos:
    total: int
    zonas: tuple[tuple[str, int], ...]   # una por zona presente, orden canónico después alfabético

def agregados_reactivos(reactivos) -> AgregadosReactivos
def opciones_ubicacion(reactivos) -> list[GrupoUbicacion]   # GrupoUbicacion gana `valor`
def seleccionar_ubicacion(filtros, valor: str | None, opciones) -> FiltrosReactivos
def hay_filtros_activos_reactivos(filtros: FiltrosReactivos) -> bool
def hay_filtros_activos_biblioteca(filtros: FiltrosBiblioteca) -> bool
def actualizar_filtros_tras_renombrado(
    filtros_r, filtros_b, definicion, valor_origen, valor_nuevo
) -> tuple[FiltrosReactivos, FiltrosBiblioteca]
```

- `agregados_reactivos` usa `catalogos.valores_catalogo` sobre `zona`; incluye solo
  zonas presentes; las canónicas se ordenan primero (identidad de catálogo: espacios y
  mayúsculas normalizados, tildes significativas) y luego por `clave_orden`.
- `opciones_ubicacion` agrupa por par de clases (zona, ubicación), calcula la
  representativa de cada una, ordena grupos por zona (canónicas primero) y ubicación,
  y compone `etiqueta_visible` con `catalogos.etiqueta_ubicacion`. `valor` es una
  cadena determinista que identifica el par (p. ej. usando las claves de las clases),
  de modo que la misma ubicación en dos zonas genera dos opciones distintas.
- `seleccionar_ubicacion` busca la opción por `valor` y fija `zona` y `ubicacion` a
  las representativas de esa opción (`page=1`); un valor ausente o vacío deja
  `ubicacion=None` sin cambiar la tarjeta activa (comportamiento previo de «Todas las
  ubicaciones»).
- `hay_filtros_activos_*` implementa la Definición «Filtro activo»: búsqueda con algún
  carácter no blanco; zona/categoría distinta de la tarjeta Total (valor no nulo y no
  vacío); ubicación distinta de «Todas» (valor no nulo); interruptores activos.
- `actualizar_filtros_tras_renombrado` actualiza `r_zona`, `r_ubicacion` o
  `b_categoria` si su valor pertenece a la clase de origen del catálogo renombrado;
  deja el resto igual y conserva la página.
- El resto de filtros (`filtrar_reactivos`, `filtrar_biblioteca`, orden, paginación,
  `restablecer_*`, `aplicar_tarjeta_*`) conserva su contrato; la comparación de filtros
  sigue con la normalización de búsqueda de la spec 002 para no alterar las pruebas de
  filtros no modificadas.

---

## 4. Escritura transaccional (`escritura.py`)

Todas las escrituras reciben `hoy: datetime` y abren una única sesión/transacción con
la fábrica existente (`db.fabrica_sesiones(motor)`), con la bitácora en el mismo
`commit`; ante cualquier error se hace `rollback`.

- **`buscar_responsable(nombre: object, *, motor=None) -> str | None`** (solo lectura):
  devuelve la grafía vigente del responsable que coincide por `clave_responsable`
  (espacios normalizados, sin distinguir mayúsculas), o `None`. Lo usa `estado` antes
  de cada escritura (RF-29).
- **`renombrar_valor_catalogo(clave_catalogo, valor_origen, valor_nuevo, responsable, hoy, *, motor=None)`**
  1. Valida `responsable` no vacío (patrón de las escrituras existentes) y que la
     definición de catálogo existe.
  2. Carga los registros de su tabla (`Reactivo` o `MaterialBibliografico`) ordenados
     por `id` dentro de la transacción y llama a
     `catalogos.evaluar_renombrado(registros, definicion, valor_origen, valor_nuevo)`.
  3. Si el estado es rechazo (`rechazado_vacio`, `rechazado_duplicado`,
     `rechazado_puro`, `inexistente`) lanza `ErrorValidacion` (o subclase con el
     mensaje en español de la evaluación) sin modificar nada.
  4. Si es `sin_cambio` no escribe ni bitacora y devuelve
     `{"estado": "sin_cambio", "registros": 0, ...}`.
  5. Si es `actualizar`: para cada `id` de `ids_afectados` actualiza únicamente el
     campo del catálogo (definicion.campo) con la grafía normalizada de
     `valor_nuevo`; no toca cantidad, concentración, stock mínimo ni otras columnas;
     inserta la entrada con `datos_entrada_catalogo(definicion, valor_origen_representativa,
     valor_nuevo_normalizado, total)` mediante `registrar_bitacora`; confirma una
     sola vez. Devuelve el resumen para la UI (estado, valor anterior/nuevo, registros).
- **`renombrar_responsable(nombre_actual, nombre_nuevo, hoy=None, *, motor=None)`**:
  valida nombre nuevo con `gestion.responsables` contra la tabla (duplicados ignorando
  el propio nombre actual); si la clave coincide con la actual no escribe; si no,
  actualiza `Responsable.nombre` y confirma; `IntegrityError` → `ErrorResponsableDuplicado`.
  No genera bitácora.
- **`eliminar_responsable(nombre, hoy=None, *, motor=None)`**: rechaza si no existe;
  elimina la fila y confirma; no genera bitácora.
- **`contar_entradas_responsable(nombre, *, motor=None) -> int`**: `SELECT count(*)`
  sobre `HistorialCambio` por coincidencia de nombre (solo lectura), para el aviso de
  eliminación.
- `TIPOS_REGISTRO` pasa a `("reactivo", "bibliográfico", "catálogo")`; el resto de
  funciones existentes no cambia de firma ni de transacción.

### Pseudocódigo de renombrado de catálogo

```
evaluar_renombrado(registros, def, origen, nuevo):
    clases = clases_catalogo(registros, def)
    clase_origen = clases.get(clave_valor(origen))
    si clase_origen is None: → inexistente
    nuevo_norm = normalizar_valor_catalogo(nuevo)        # vacío → rechazado_vacio
    clave_nueva = clave_valor(nuevo_norm)
    si clave_nueva en clases y clave_nueva != clave_origen:
        → rechazado_duplicado
    afectados = clase_origen.ids
    si def.clave in (unidad_cantidad, unidad_concentracion) y es_puro_unidad(nuevo_norm):
        n_puro = contar(r en afectados con concentracion_valor numérico)
        si n_puro > 0: → rechazado_puro (mensaje con n_puro)
    si clave_nueva == clave_origen y nuevo_norm == clase_origen.representativa:
        → sin_cambio
    motivo = "correccion_grafia" si clave_nueva == clave_origen si no "valor_nuevo"
    → actualizar(ids=afectados, valor_anterior=clase_origen.representativa,
                 valor_nuevo=nuevo_norm, total=len(afectados), motivo)

estado.confirmar_renombrado_catalogo():
    responsable = exigir_responsable_activo()          # vigencia en tabla, RF-29/16
    si responsable is None: return
    resultado = escritura.renombrar_valor_catalogo(..., responsable, datetime.now())
    si rechazo: renombrado_catalogo_error = mensaje; return
    filtros_r, filtros_b = filtros.actualizar_filtros_tras_renombrado(...)
    aplicar filtros; recargar secciones afectadas + historial; ajustar página
    cerrar diálogo; limpiar error
```

### Pseudocódigo de vigencia del responsable antes de cada escritura (RF-29)

```
exigir_responsable_activo():
    activo = responsable_activo
    si activo no vacío:
        vigente = escritura.buscar_responsable(activo)
        si vigente is not None:
            responsable_activo = vigente; responsable_recordado = vigente
            aviso_responsable_modal = None; responsable_error = None
            return vigente
    responsable_activo = None; responsable_recordado = ""
    mensaje = "Selecciona un responsable para realizar cambios."
    # mostrar aviso sin anidar modales, como en 004/006
    ...
    return None
```

Se invoca en: `abrir_formulario_nuevo`, `abrir_formulario_editar`, `guardar_formulario`,
`confirmar_eliminacion`, `abrir_descuento`, `aplicar_descuento_ui`, `abrir_importacion`,
`confirmar_importacion`, `abrir_renombrado_catalogo`,
`confirmar_renombrado_catalogo`, `abrir_renombrar_responsable`,
`confirmar_renombrar_responsable`, `abrir_eliminar_responsable`,
`confirmar_eliminar_responsable`. `agregar_responsable` no la exige (RF-29).

---

## 5. Interfaz

### Estado (`EstadoConsulta`)

- **Sección y navegación:** `SECCION_CATALOGOS = "catalogos"` en `SECCIONES`; `cambiar_seccion`
  la acepta sin tocar filtros; `_asegurar_carga` carga Reactivos/Biblioteca si faltan;
  `reintentar_seccion_activa` la enruta a `reintentar_catalogos`.
- **Catálogos derivados:** `catalogos_vista: list[dict]` calculada desde
  `reactivos_datos` y `biblioteca_datos` con `gestion.catalogos.valores_catalogo`:
  por cada `DefinicionCatalogo` en orden fijo, `{clave, etiqueta, valores: [{clave,
  representativa, total}]}`. `catalogos_cargado = reactivos_cargado and
  biblioteca_cargado`; `catalogos_error` en español si falla alguna fuente;
  `reintentar_catalogos()` recarga Reactivos, Biblioteca e Historial. Si no hay
  valores, el componente muestra el vacío del catálogo.
- **Renombrado de catálogo:** `renombrado_catalogo_abierto`, `renombrado_catalogo_clave`,
  `renombrado_catalogo_valor_actual`, `renombrado_catalogo_valor_nuevo`,
  `renombrado_catalogo_total`, `renombrado_catalogo_error`; eventos
  `abrir_renombrado_catalogo(clave, valor_actual)`,
  `cambiar_valor_nuevo_catalogo(valor)`, `cancelar_renombrado_catalogo`,
  `confirmar_renombrado_catalogo`. Al confirmar, usa `escritura` y actualiza los
  filtros con `filtros.actualizar_filtros_tras_renombrado`; conserva filtros no
  afectados y ajusta la página si sale de rango. Si el rechazo es de validación,
  mantiene el diálogo abierto con `role="alert"` en español.
- **Unidades y catálogos de formulario:** `catalogo_unidades_cantidad` y
  `catalogo_unidades_concentracion` derivados con `valores_catalogo`;
  `_opciones_catalogo_campo` reconoce `unidad` y `concentracion_unidad`; el resto de
  variables `catalogo_*` usan la nueva grafía representativa.
- **Limpiar filtros:** `hay_filtros_reactivos` y `hay_filtros_biblioteca` (`rx.var`)
  delegan en `filtros.hay_filtros_activos_*`; los botones de barra y estado vacío se
  condicionan a esas variables; los handlers `limpiar_filtros_*` ya existentes no
  cambian.
- **Responsables:** `responsable_renombrar_abierto`, `responsable_a_renombrar`,
  `responsable_nombre_nuevo`, `responsable_renombrar_error`; eventos
  `abrir_renombrar_responsable(nombre)`, `cambiar_nombre_nuevo_responsable(valor)`,
  `cancelar_renombrar_responsable`, `confirmar_renombrar_responsable`.
  `responsable_eliminar_abierto`, `responsable_a_eliminar`,
  `responsable_eliminar_entradas`, `responsable_eliminar_error`; eventos
  `abrir_eliminar_responsable(nombre)`, `cancelar_eliminar_responsable`,
  `confirmar_eliminar_responsable`. Al abrir se cuenta con
  `escritura.contar_entradas_responsable` y se compone el mensaje con
  `gestion.responsables.mensaje_eliminar_responsable`; si el renombrado cambia el
  responsable activo, se actualizan `responsable_activo` y `responsable_recordado` y
  se recarga `responsables`; si la eliminación afecta al activo, se limpia; nunca se
  escribe bitácora por estas acciones. Un error de duplicado se muestra en el diálogo.
- **Historial:** `_registro_historial` reconoce `tipo_registro == "catálogo"` y muestra
  «Catálogo: <nombre del catálogo>: <valor de origen>»; la acción se ve literal
  «edición de catálogo». `_fila_historial_vista` no cambia de formato.
- **Refresco:** tras renombrar catálogo se recarga la sección de su entidad (o ambas)
  y el historial; tras escrituras ordinarias se mantiene el refresco actual y
  `catalogos_vista` se recalcula por ser derivada. `_recargar_seccion_gestion` y
  `_recargar_tras_importacion` siguen conservando filtros y ajustando página.

### Componentes y páginas

- **`components/catalogo.py`:** `seccion_catalogos(catalogos, cargado, error,
  on_reintentar, on_renombrar, ...)`; `cargado/error` permiten mostrar
  `esqueleto_catalogos` o el mensaje con «Reintentar»; cada fila muestra catálogo,
  grafía representativa, «N registros» con singular/plural y botón «Renombrar» con
  `aria-label="Renombrar <valor> en <catálogo>"`; no hay botón «Eliminar».
- **`components/dialogos_gestion.py`:** `dialogo_renombrar_catalogo` (detalle de
  catálogo/valor actual/valor nuevo, campo con valor nuevo, conteo de registros,
  botones «Renombrar» y «Cancelar», error anunciado); `dialogo_renombrar_responsable`
  (campo precargado, «Guardar» y «Cancelar», sin segundo diálogo);
  `dialogo_eliminar_responsable` (mensaje con avisos de activo/entradas, «Eliminar» y
  «Cancelar»). Usan `dialogo_confirmacion` extendido; el foco queda atrapado y vuelve
  al control que abrió el diálogo.
- **`components/formulario.py`:** los campos de unidad y concentración son
  desplegables extensibles con opción «Sin unidad» (placeholder del componente) y
  «+ Agregar nuevo…»; la opción ausencia envía cadena vacía (unidad ausente). El resto
  de campos conserva sus componentes.
- **`components/filtros.py`:** `boton_limpiar_filtros(..., habilitado, etiqueta_accesible)`;
  `disabled` nativo, estilo atenuado con tokens; `aria-label` único.
- **`components/perfil_responsable.py`:** acciones por opción con nombre accesible que
  incluye el responsable; botones independientes del botón de selección; la lista
  mantiene la fila seleccionada y `aria-selected`. En móvil las áreas táctiles miden
  44×44 px.
- **`components/layout.py`:** «Catálogos» entre las secciones de navegación en sidebar
  y drawer, sin contador; `perfil_responsable` recibe los callbacks de renombrar y
  eliminar en ambas instancias.
- **`paginas/catalogos.py`:** título «Catálogos»; patrón de carga/error/vacío con
  `Reintentar`; monta `seccion_catalogos`.
- **`paginas/consulta.py`:** conmuta a `contenido_catalogos` y monta los diálogos de
  renombrar catálogo, renombrar responsable y eliminar responsable en la raíz.
- **`paginas/reactivos.py` y `biblioteca.py`:** botón «Limpiar filtros» en la barra de
  filtros (deshabilitado sin filtro activo), y acción del estado vacío condicionada a
  `hay_filtros_*`; nombres accesibles distintos:
  «Limpiar filtros de Reactivos/Biblioteca» y
  «Limpiar filtros del estado vacío de Reactivos/Biblioteca».
- Todos los componentes nuevos/modificados usan `var(--tema-..., reserva)`, no
  importan `estado` ni `tema`, y cumplen foco visible, teclado, `role="alert"` en
  errores y textos en español.

---

## 6. Decisiones justificadas (con alternativa descartada)

1. **Catálogos derivados, sin tablas ni migración.** Se agrupan los valores presentes
   en los registros; cero cambios en `models.py`/`db.py`. *Descartado:* tablas de
   catálogo con altas/bajas persistentes; exigiría migración y un alta de valores sin
   registro, fuera de la spec y del esquema aprobado.
2. **Identidad por (catálogo, espacios normalizados, casefold con tildes
   significativas) y grafía representativa más frecuente (empate por `id`).**
   *Descartado:* conservar la primera grafía encontrada (`opciones_catalogo` actual) o
   ordenar por la primera aparición; la grafía más frecuente refleja el uso real y
   hace determinista el conteo sumado de variantes.
3. **Solo «Renombrar», sin eliminación de catálogo; rechazo de destino existente y
   corrección de grafía que reasigna y bitacora.** *Descartados:* fusión implícita de
   valores, borrado de valores o vaciado automático de campos; perderían datos o
   unificarían valores sin control.
4. **Entrada de bitácora de catálogo con los campos existentes** (`tipo_accion`
   «edición de catálogo», `tipo_registro` «catálogo», `nombre_registro` «<Catálogo>:
   <valor de origen>», `impacto` legible). *Descartados:* columnas/tabla nuevas
   (prohibido cambiar esquema) y reutilizar «edición» sin distinguir el catálogo
   (impacto ambiguo en Historial y exportación).
5. **Unidades en `extensible_select` con opción de ausencia «Sin unidad» y validación
   abierta en servidor; «Puro» normalizado.** *Descartados:* mantener las listas
   fijas (impide catálogo editable) o un campo de texto sin desplegable (pierde
   sugerencias y la opción explícita de ausencia).
6. **KPI dinámicas por zona presente y zona canónica por identidad de catálogo
   (tildes significativas).** *Descartados:* mantener las cuatro tarjetas fijas (una
   zona sin registros mostraría 0 y las nuevas no tendrían tarjeta) y seguir plegando
   tildes para reconocer canónicas (contradice la identidad de catálogo y la RF-19).
7. **Selector de ubicación con opción que identifica el par (zona, ubicación).**
   *Descartado:* usar solo el texto de ubicación como valor; colisionaría cuando el
   mismo texto existe en dos zonas y no permitiría activar la tarjeta correcta. Se
   conserva la normalización `plegar_texto` de los filtros existentes para no alterar
   pruebas de filtros no modificadas (RNF-7).
8. **Vigencia del responsable comprobada en `EstadoConsulta.exigir_responsable_activo`
   con `escritura.buscar_responsable` antes de abrir formularios y de cada escritura.**
   *Descartado:* comprobarlo solo al recargar (deja sesiones obsoletas) o dentro de
   cada función de escritura (duplica la regla y cambia el contrato de escrituras
   usadas por pruebas existentes); el estado es la única entrada de escritura de la
   interfaz y allí se limpia activo/recordado y se muestra el aviso.
9. **Diálogos de gestión sobre `dialogo_confirmacion` extendido con `contenido`
   opcional; renombrar responsable no pide un segundo diálogo.** *Descartados:* un
   diálogo modal distinto por operación (duplica foco/estilos) y confirmar dos veces
   el renombrado (fricción innecesaria; «Guardar» ya es la confirmación explícita).
10. **Sección «Catálogos» derivada de `reactivos_datos`/`biblioteca_datos` y
    `reintentar_catalogos` recargando ambas fuentes.** *Descartado:* abrir una sesión
    de lectura nueva solo para catálogos (consulta duplicada y riesgo de instantánea
    inconsistente con las tablas); la sección comparte los mismos datos vigentes.
11. **Actualización de pruebas de contrato según RNF-7, con nombres de prueba nuevos
    solo cuando cambia el contrato y matriz propia `test_trazabilidad_007.py`.**
    *Descartado:* conservar aserciones de listas fijas o grafía del primer valor
    (haría fallar la spec) o debilitar cobertura; las pruebas no afectadas permanecen
    intactas.

---

## 7. Estrategia de pruebas (`uv run pytest`, sin red, sin BD real)

Estilo y fixtures existentes: bases temporales con `init_db`/`crear_motor` (como
`tests/test_persistencia.py`), libros sintéticos con `conftest.crear_libro`, nada de
`data/inventario.db` ni del `.xlsx` original. Cada tarea primero tests en rojo y
después código; ninguna tarea cierra con `uv run pytest -q` en rojo.

### Pruebas nuevas y actualizadas por contrato (RNF-7)

| Archivo | Qué se actualiza / añade |
|---|---|
| `tests/test_gestion_catalogos.py` | **Actualiza** `test_opciones_catalogo_preserva_la_grafia_del_primer_valor` (ahora grafía representativa) y añade: identidad con tildes significativas, independencia de los 8 catálogos, conteo sumado de variantes, orden de catálogos/valores, `evaluar_renombrado` (vacío, duplicado, corrección de grafía, sin cambio, inexistente, «Puro» con y sin concentración numérica y ciclo inverso), etiqueta de coincidencia y zonas canónicas. |
| `tests/test_gestion_validacion.py` | **Actualiza** las expectativas de rechazo de `litros`, `ML`, `m` (ahora válidas); añade unidades abiertas, espacios/vacío como ausencia, tipo no texto rechazado y «Puro» normalizado sin valor / con valor rechazado. |
| `tests/test_importacion.py` | **Actualiza** las expectativas de `gal` y unidad `desconocida` (ahora se conservan como unidad, sin observaciones) y la detección exacta de «Puro» (normalizada); añade round-trip de unidades abiertas y celda de unidad vacía/solo espacios como ausente. |
| `tests/test_exportacion.py` | Añade round-trip con unidades nuevas, «Sin unidad», texto preservado y números sin conversión; conserva el resto. |
| `tests/test_gestion_bitacora.py` | Añade `TIPOS_ACCION` con «edición de catálogo», `impacto_catalogo` con singular/plural y `datos_entrada_catalogo`; conserva impactos 004. |
| `tests/test_escritura.py` | Añade `renombrar_valor_catalogo` (actualización de solo el campo del catálogo, una transacción, bitácora en el mismo commit, rollback, rechazos sin escritura), `buscar_responsable`, `renombrar_responsable`, `eliminar_responsable`, `contar_entradas_responsable`; añade prueba de que renombrar unidad no altera `cantidad`/`concentracion_valor`/`stock_minimo` y de que `tipo_registro="catálogo"` es aceptado. Adapta fixtures si algún test de responsable/bitácora asumía el contrato de tipos de registro anterior. |
| `tests/test_estado_gestion.py` | **Adapta** setup/expectativas de responsable activo a la comprobación de vigencia (RF-29) y añade las pruebas de guardia que correspondan; mantiene cobertura existente. |
| `tests/test_estado_recarga.py` | **Actualiza** la expectativa de `kpis_reactivos[1]`/Estantes=0 y cuatro tarjetas fijas por KPI dinámicas; añade refresco de KPI/catálogos tras escrituras ordinarias. |
| `tests/test_filtros.py` | **Actualiza** `test_agregados_reactivos_incluye_zonas_en_cero` (ya no hay zonas en cero ni agregados fijos); añade KPI por zona presente con orden canónico, zonas con tilde distinta no canónicas, ubicación repetida en dos zonas con opciones distintas, etiquetas de coincidencia, filtros activos (espacios, Total, Todas, interruptores, inventario vacío) y actualización de filtro tras renombrar. |
| `tests/test_estado_catalogos.py` (nuevo) | Carga/error/`Reintentar`/vacío de «Catálogos»; renombrar catálogo (éxito, corrección de grafía, rechazo duplicado, Puro, inexistente, cancelar, sin responsable, error de BD); filtros y páginas tras renombrar; `hay_filtros_*`; diálogos y acciones de responsable (renombrar activo/no activo, duplicado, eliminación activa/con entradas/último/cancelar, `contar_entradas`); vigencia del responsable antes de cada escritura (registro, descuento, importación, catálogo, responsable) con limpieza y aviso; refresco de «Catálogos» y desplegables tras cualquier escritura. |
| `tests/test_componentes_aislamiento.py` | Extiende la comprobación de imports prohibidos a `components/catalogo.py`, `components/dialogos_gestion.py` y los props nuevos de `filtros.py`/`perfil_responsable.py`/`dialogo_confirmacion.py`. |
| `tests/test_perfil_responsable.py`, `tests/test_pulido_interfaz.py` | Adapta/amplía: acciones «Renombrar responsable <nombre>»/«Eliminar responsable <nombre>», botón «Limpiar filtros» en barra habilitado/deshabilitado y nombres accesibles únicos, nav «Catálogos», campos de unidad extensibles con «Sin unidad», diálogos de catálogo/responsable, foco atrapado/devuelto. |
| `tests/test_catalogo_componentes.py` (nuevo) | Renders/inspección de la sección «Catálogos» (8 catálogos en orden, grafía/conteo, vacío, error con «Reintentar», sin botón «Eliminar»), textos en español y estructura accesible. |
| `tests/test_migracion.py` | Añade/verifica que el esquema sigue sin tablas/columnas nuevas y que la BD de referencia conserva 493/79 (sin abrir la real). |
| `tests/test_trazabilidad_002.py`, `tests/test_trazabilidad_004.py`, `tests/test_trazabilidad_003.py`, `tests/test_trazabilidad_005.py` | Actualizan referencias de requisitos y pruebas sustituidos (KPI dinámicas, zonas sin 0, etiquetas, `Limpiar filtros`, tipo de registro «catálogo», responsabilidad de vigencia y nuevas pruebas) sin perder trazabilidad. |
| `tests/test_trazabilidad_007.py` (nuevo) | Matriz completa RF-1 a RF-32 ↔ pruebas de esta spec; RNF-1 a RNF-10 ↔ verificación; sin RF huérfanos. |

Regresión: `uv run pytest -q` debe quedar en verde con las 1029 pruebas existentes
(actualizando solo las aserciones de contrato autorizadas en RNF-7) más las nuevas.
RF-31 (alertas de stock) y las pruebas de `gestion/alertas.py` no se modifican; se
añade una comprobación explícita de que `nro_envases` no altera la alerta. La
validación de interfaz se realiza al final con Chrome real vía CDP y evidencia
`E-CAT-*` (T10).

### Trazabilidad RF ↔ pruebas

| RF | Pruebas / evidencia principal |
|---|---|
| RF-1 | `test_estado_catalogos.py` (sección/nav), `test_catalogo_componentes.py`, `test_pulido_interfaz.py` (layout/nav), CDP |
| RF-2 | `test_gestion_catalogos.py` (clases/representativa/conteo/orden), `test_estado_catalogos.py`, `test_catalogo_componentes.py` |
| RF-3 | `test_gestion_catalogos.py` (independencia), `test_escritura.py` (solo campo del catálogo) |
| RF-4 | `test_gestion_catalogos.py` (derivados), `test_escritura.py`, `test_migracion.py` (esquema), `test_catalogo_componentes.py` (sin Eliminar) |
| RF-5 | `test_estado_catalogos.py` (carga/error/Reintentar/vacío), `test_catalogo_componentes.py`, CDP |
| RF-6 | `test_estado_catalogos.py` (refresco tras escrituras), `test_estado_recarga.py` |
| RF-7 | `test_estado_catalogos.py` (acción/guardia), `test_catalogo_componentes.py`, `test_pulido_interfaz.py` |
| RF-8 | `test_estado_catalogos.py` (diálogo/valores/cancelar), `test_catalogo_componentes.py`, `test_pulido_interfaz.py`, CDP |
| RF-9 | `test_gestion_catalogos.py` (evaluación), `test_escritura.py`, `test_estado_catalogos.py` |
| RF-10 | `test_gestion_catalogos.py` (Puro), `test_escritura.py`, `test_estado_catalogos.py` |
| RF-11 | `test_escritura.py` (transacción/rollback/no conversión) |
| RF-12 | `test_gestion_bitacora.py`, `test_escritura.py` (campos de entrada), `test_exportacion.py`/`test_estado_catalogos.py` (historial/exportación) |
| RF-13 | `test_gestion_catalogos.py` (inexistente), `test_escritura.py`, `test_estado_catalogos.py` |
| RF-14 | `test_escritura.py` (no vacía campos), `test_estado_catalogos.py` |
| RF-15 | `test_filtros.py` (actualización de filtros), `test_estado_catalogos.py` (refresco/páginas) |
| RF-16 | `test_estado_catalogos.py` (bloqueo sin responsable/aviso) |
| RF-17 | `test_gestion_catalogos.py` (`resolver_valor`/clases), `test_estado_gestion.py`/`test_estado_catalogos.py` (alta en formularios), `test_pulido_interfaz.py` |
| RF-18 | `test_filtros.py` (agrupado/multi-zona/etiquetas/canónicas), `test_estado_catalogos.py` |
| RF-19 | `test_filtros.py` (`AgregadosReactivos`), `test_estado_recarga.py`, `test_estado_catalogos.py` |
| RF-20 | `test_gestion_validacion.py`, `test_estado_catalogos.py`/`test_estado_gestion.py` (campos extensibles/Sin unidad), `test_pulido_interfaz.py` |
| RF-21 | `test_gestion_validacion.py` (unidad ausente/espacios/Puro), `test_escritura.py` |
| RF-22 | `test_escritura.py` (rename no convierte), `test_gestion_consumo.py` (descuento existente), `test_importacion.py`/`test_exportacion.py` |
| RF-23 | `test_gestion_catalogos.py` (`es_puro_unidad`), `test_gestion_validacion.py`, `test_escritura.py`, `test_estado_catalogos.py` |
| RF-24 | `test_importacion.py`, `test_exportacion.py` |
| RF-25 | `test_importacion.py`, `test_estado_catalogos.py`, pruebas intactas de `test_excel.py`/`test_integracion_excel.py` |
| RF-26 | `test_filtros.py` (criterio activo), `test_estado_catalogos.py`, `test_pulido_interfaz.py`, CDP |
| RF-27 | `test_perfil_responsable.py`, `test_estado_catalogos.py`, `test_pulido_interfaz.py`, CDP |
| RF-28 | `test_escritura.py`, `test_estado_catalogos.py`, `test_pulido_interfaz.py`, CDP |
| RF-29 | `test_estado_catalogos.py` (todas las escrituras), `test_estado_gestion.py` adaptado, `test_escritura.py` (`buscar_responsable`) |
| RF-30 | `test_escritura.py`, `test_estado_catalogos.py`, `test_pulido_interfaz.py`, CDP |
| RF-31 | `test_gestion_alertas.py` (intacto), comprobación nueva de `nro_envases` en `test_estado_catalogos.py` |
| RF-32 | Suite completa `uv run pytest -q`, `test_componentes_aislamiento.py`, `test_migracion.py`, evidencia de huellas de BD/Excel en CDP |

---

## 8. Riesgos y notas de implementación

- **Pruebas de contrato 002/004:** la actualización de aserciones debe mantener los
  nombres de prueba donde el contrato no cambia y documentos de trazabilidad 002/004
  al día; no debilitar cobertura. `test_trazabilidad_003.py`/`005.py` se revisan si
  referencian pruebas o matrices tocadas.
- **Responsable vigente:** muchos tests de estado existentes pueden crear un
  responsable activo sin insertarlo en la tabla; se adaptan los fixtures para
  insertarlo (no se relaja RF-29). Los tests de `escritura.py` siguen usando nombres
  de responsable no persistidos salvo que prueben `buscar_responsable`, porque la
  comprobación de vigencia vive en la entrada de estado (decisión 8).
- **Filtros de acentos:** no cambiar `_clave_filtro`/`plegar_texto` de los filtros
  existentes; la identidad de catálogo (tildes significativas) se aplica a catálogos,
  KPI, orden canónico, renombrado y conteos. Así se preservan las pruebas de filtros
  no modificadas por RNF-7.
- **Puro:** recordar que la comprobación de destino «Puro» se hace sobre el valor
  normalizado de las dos unidades y cuenta `concentracion_valor` numérico en los
  registros de la clase de origen; cubrir el ciclo inverso en pruebas.
- **Rendimiento en Pi 4 (RNF-2):** los catálogos se derivan de los datos ya cargados;
  no abrir sesiones extra ni duplicar consultas. Medir en la validación final.
- **La BD real y el Excel original** no se tocan en pruebas; no dejar WAL/SHM,
  `data/.dev` ni procesos Chrome/reflex al cerrar.
- **Evidencia CDP:** documentar las limitaciones del entorno y guardar capturas en
  `specs/007-gestion-catalogos-y-responsables/` con claves `E-CAT-01…`; verificar
  también los nombres accesibles y el foco de los diálogos.

---

## 9. Cambio visual posterior (ajuste aprobado)

Este ajuste (spec «Cambios sobre la versión aprobada», RF-1, RF-2, RF-5, RF-7, RF-26,
RF-27, RF-28, RF-30 y RNF-3/RNF-4/RNF-7/RNF-9) es **solo de presentación**: no se toca
lógica de negocio. En caso de tensión con las descripciones de §5 y §7 de este plan
(rejilla de catálogos, esqueleto en rejilla, alta en fila del popover, «Limpiar filtros»
visible siempre y deshabilitado en barra), prevalece lo indicado en esta sección.

### Archivos a tocar y responsabilidad

| Archivo | Cambio visual | RF/RNF |
|---|---|---|
| `inventario_ibe/components/perfil_responsable.py` | Popover con ancho mínimo de 260 px y apertura alineada sin recortes ni compresión; fila de responsable con nombre seleccionable a la izquierda y acciones compactas/de icono «Renombrar»/«Eliminar» en la misma línea a la derecha (se conservan `aria-label` con el responsable y áreas táctiles 44×44 en móvil); alta «Nombre del responsable» + «Agregar» apilada o ensanchada para no cortar el placeholder. Sin cambios de props ni de lógica. | RF-27, RF-28, RF-30, RNF-3, RNF-4, RNF-5 |
| `inventario_ibe/components/filtros.py`, `inventario_ibe/paginas/reactivos.py`, `inventario_ibe/paginas/biblioteca.py` | La barra de filtros muestra «Limpiar filtros» solo cuando `hay_filtros_reactivos`/`hay_filtros_biblioteca` es verdadero (`rx.cond` en la página) y no reserva línea ni espacio cuando está oculto; se conserva la acción del estado vacío con su nombre accesible propio y el mismo restablecimiento. `boton_limpiar_filtros` mantiene sus props y tokens; no cambia `estado.py`. | RF-26, RNF-3, RNF-4, RNF-9 |
| `inventario_ibe/components/catalogo.py` | Sustituye los paneles simultáneos en rejilla por pestañas `rx.tabs` para los 8 catálogos en el orden fijo (Zona…Unidad de concentración), con solo el panel activo y pestaña «Zona» por defecto; filas compactas horizontales `Nombre | N registros | «Renombrar» discreto a la derecha`; se conservan grafía representativa, conteo, vacío por catálogo, error con «Reintentar», nombres accesibles y ausencia de «Eliminar». El estado de la pestaña activa vive en el propio componente (las props públicas no cambian); sin tocar `estado.py`. | RF-1, RF-2, RF-4, RF-5, RF-7, RNF-4, RNF-5, RNF-9 |
| `inventario_ibe/components/esqueleto.py` | `esqueleto_catalogos()` pasa a reproducir la barra de pestañas y las filas compactas del panel con dimensiones equivalentes, sin salto al reemplazarse. | RF-5, RNF-3, RNF-4 |
| `inventario_ibe/components/layout.py` | Homogeneiza el estado activo de «Catálogos» en sidebar (y drawer) con las demás secciones usando los mismos tokens y señales visuales/accesibles, corrigiendo cualquier diferencia en modo oscuro; sin contador y sin cambios de lógica de navegación. | RF-1, RNF-4, RNF-9 |

**No se tocan en este cambio:** `inventario_ibe/gestion/*`, `inventario_ibe/escritura.py`,
`inventario_ibe/consulta/*`, `inventario_ibe/estado.py`, `models.py`, `db.py`, `tema.py`,
`paginas/consulta.py`, `paginas/catalogos.py`, ni datos/esquema/dependencias. La sección
«Catálogos» sigue derivada de las mismas props y los handlers existentes.

**Aclaración sobre `inventario_ibe/estado.py`:** H4 no añade cambios de lógica en
`estado.py`. El árbol conserva en `inventario_ibe/estado.py` (y en su prueba
`tests/test_estado_catalogos.py::test_estado_catalogos_error_lectura_al_confirmar_dialogos`)
únicamente el ajuste de propagación de mensajes de error de la corrección de la revisión
anterior (RF-29), ajeno a H4; puede separarse en el commit si se desea.

### Pruebas de interfaz a adaptar (RNF-7, sin debilitar cobertura)

- `tests/test_perfil_responsable.py`: adaptar las aserciones del layout anterior
  (`min(18rem, …)`, alta en fila) al ancho mínimo de 260 px, acciones compactas en la
  misma fila, apertura alineada y alta apilada/ensanchada; conservar las pruebas de API
  pública, textos, accesibilidad y aislamiento.
- `tests/test_catalogo_componentes.py`: adaptar la sección a pestañas `rx.tabs` de los
  8 catálogos en orden fijo, panel activo único (incluida la no renderización visible de
  paneles inactivos), filas compactas con «Renombrar» discreto a la derecha y esqueleto
  de pestañas; conservar nombres accesibles, conteo, vacío, error/`Reintentar`, ausencia
  de «Eliminar» y orden fijo.
- `tests/test_pulido_interfaz.py`: adaptar las pruebas de layout anterior (rejilla de
  columnas y `REJILLA_CATALOGOS`, esqueleto en rejilla, `flex-direction: row` del alta,
  botón de barra siempre visible/deshabilitado) a las nuevas reglas: pestañas y
  esqueleto de pestañas, popover de 260 px con acciones compactas y alta apilada o
  ensanchada, «Limpiar filtros» oculto sin filtros activos y estado activo homogéneo de
  «Catálogos».
- `tests/test_componentes_aislamiento.py`: conservar la comprobación de aislamiento de
  los componentes tocados (sin imports nuevos de estado/models/consulta/gestion).
- `tests/test_estado_catalogos.py` y `tests/test_trazabilidad_007.py`: solo actualizar
  referencias si cambian nombres de prueba o se añaden casos de las pruebas de UI; no
  modificar pruebas de negocio.

Regresión y cierre: `uv run pytest -q` completo en verde (sin cambios en `gestion/*`,
`escritura.py`, `consulta/*` ni reglas de `estado.py`), y nueva validación Chrome real
vía CDP en escritorio claro/oscuro y móvil 375 (pestañas, popover, «Limpiar filtros»,
sidebar) documentada en `validacion-chrome-devtools.md` con claves `E-CAT-*` nuevas o
sección del cambio, más huellas de BD/Excel intactas y `MEMORY.md` actualizado (T11–T13
de `tasks.md`).
