# Plan — Spec 002: Consulta, búsqueda y filtros del inventario

Spec de referencia: `specs/002-consulta-y-filtros/spec.md` (RF-1 a RF-48, RNF-1 a RNF-10, aprobada).

## 1. Resumen y alcance

La spec 002 pide una interfaz web de **solo lectura** sobre el inventario ya cargado en
`data/inventario.db` (493 reactivos: 198 Estantes, 263 Nevera, 32 Mesón 3 central; 79
registros bibliográficos; 10 categorías canónicas de Biblioteca). No hay CRUD, ni
importación/exportación, ni autenticación; todo eso pertenece a la Spec 003.

Este plan construye una aplicación Reflex con:

- Identidad institucional configurable en `branding.py` (logos `/logo_ucv.png` y
  `/logo_ciencias.webp`, textos institucionales).
- Una única pantalla de consulta con barra lateral en escritorio y barra superior fija +
  `rx.drawer` en móvil, con dos secciones: «Reactivos y Muestras» y «Biblioteca».
- Tarjetas KPI clicables como filtros rápidos, búsqueda en tiempo real con debounce de
  250 ms, filtros combinados (ubicación agrupada por zona y switch de riesgo alto NFPA
  3/4), tabla paginada de 25 filas y ficha modal de detalle.
- Componentes reutilizables obligatorios `nfpa_badge` y `data_table_shell` en
  `components/`, desacoplados de los modelos del inventario para Farmacia (USM).
- Lógica pura separada de la UI (constitución #3) y cubierta con `uv run pytest`.
- Validación visual con la skill `frontend-design` y el MCP `chrome-devtools` en
  escritorio (≥1280×800) y móvil (375×812), con evidencia documentada.

**Restricciones:** no se modifica `inventario_ibe/models.py`, `inventario_ibe/db.py`,
`rxconfig.py`, `pyproject.toml`, `scripts/seed_excel.py` ni `data/inventario.db`; no se
añaden dependencias nuevas; no se toca el Excel original. La aplicación solo ejecuta
lecturas (`SELECT`) sobre la BD existente. No se implementa nada de la Spec 003.

## 2. Arquitectura de archivos y módulos

| Archivo / módulo | Responsabilidad | RF/RNF principales | Tarea |
|---|---|---|---|
| `inventario_ibe/branding.py` | Constantes de identidad: `LOGO_UCV = "/logo_ucv.png"`, `LOGO_CIENCIAS = "/logo_ciencias.webp"`, textos institucionales, textos alternativos y helper puro de fallback. Sin `rx` ni acceso a BD. | RF-1 a RF-4, RNF-7 | T1 |
| `inventario_ibe/consulta/__init__.py` | Paquete de lógica pura y acceso a datos de consulta; sin componentes `rx`. | — | T1 |
| `inventario_ibe/consulta/normalizacion.py` | Plegado NFKD, minúsculas, retirada de diacríticos (`ñ`→`n`), recorte/colapso de espacios; normalización de consulta y de orden; coincidencia parcial. | RF-19 a RF-21, RF-27 | T1 |
| `inventario_ibe/consulta/formato.py` | Formatos exactos: números, stock, zona/ubicación, concentración, peligro específico truncado, descripción accesible NFPA, estado de préstamo y builders de los 16 bloques / 5 campos de la ficha. | RF-31 a RF-36, RF-39, RF-40 | T1 |
| `inventario_ibe/consulta/filtros.py` | Dataclasses de filtros y funciones puras de filtrado combinado, orden alfabético, paginación, ajuste de página, agregados KPI, tarjetas de categoría, opciones de ubicación agrupadas, coherencia ubicación-zona, resumen de resultados y restablecimiento de filtros. | RF-6, RF-10 a RF-18, RF-22 a RF-29 | T2 |
| `inventario_ibe/consulta/datos.py` | Única capa con SQLAlchemy: `cargar_reactivos(sesion)` y `cargar_biblioteca(sesion)` con `SELECT` de solo lectura; devuelve filas como `dict` con claves del modelo (incluido `id`). No importa `rx` ni componentes. | RF-45 a RF-48, RNF-10 | T3 |
| `inventario_ibe/estado.py` | Estado Reflex (`rx.State`): datos cargados por sección, filtros independientes por sección, página, sección activa, drawer, modal y flags de error/carga; handlers que delegan en `consulta/*` y `componentes/*`. Es la única capa que importa `rx.State`. | RF-6 a RF-9, RF-13, RF-18, RF-25, RF-28, RF-29, RF-38, RF-42, RF-45 a RF-47 | T5 |
| `inventario_ibe/components/__init__.py` | Exporta los componentes reutilizables. | — | T4 |
| `inventario_ibe/components/marca.py` | Componente de logo institucional con texto alternativo accesible y fallback visual si el logo falla; recibe ruta, alt y callback/estado de error. | RF-1 a RF-4 | T4 |
| `inventario_ibe/components/nfpa_badge.py` | Componente reutilizable `nfpa_badge`: 4 cuadros compactos (azul, rojo, amarillo, blanco), `—` gris para ausentes, texto específico truncado a 4 + `…`, tooltip y `aria-label`; solo recibe primitivos. | RF-35, RF-36, RF-43 | T4 |
| `inventario_ibe/components/data_table_shell.py` | Componente reutilizable `data_table_shell`: cabecera, filas, prioridad de columnas en móvil, estado vacío, paginación con botones deshabilitados en extremos, resumen y callback de fila; parametrizado por columnas/datos/acciones, sin modelos ni lógica del inventario. | RF-26, RF-28, RF-30, RF-34, RF-37, RF-43 | T4 |
| `inventario_ibe/components/layout.py` | Estructura responsive: sidebar de escritorio con logos/navegación, barra superior fija móvil con logos y botón de menú, `rx.drawer` con secciones y conteos, cabecera de sección. | RF-1, RF-5, RF-7, RF-41, RF-42 | T6 |
| `inventario_ibe/components/kpi.py` | Tarjetas KPI clicables (Reactivos y Biblioteca/categorías), señales visuales y estado accesible de tarjeta activa; recibe datos primitivos y handlers. | RF-10 a RF-18 | T7 |
| `inventario_ibe/components/filtros.py` | Barra de búsqueda (debounce), selector de ubicación agrupado, switch «Riesgo alto NFPA 704» con `aria-checked`, botones de limpiar filtros. | RF-19 a RF-25 | T7 |
| `inventario_ibe/components/ficha_detalle.py` | Modal `rx.dialog` accesible con `role="dialog"`, `aria-modal="true"`, `aria-label`, foco inicial/atrapado, cierre y devolución de foco; renderiza listas de bloques primitivos. | RF-38 a RF-42 | T8 |
| `inventario_ibe/paginas/__init__.py` | Paquete de páginas. | — | T6 |
| `inventario_ibe/paginas/consulta.py` | Página única `/`: compone layout + sección activa (Reactivos o Biblioteca); estados de carga/error/retry. | RF-5 a RF-9, RF-45 a RF-47 | T6 |
| `inventario_ibe/paginas/reactivos.py` | Sección «Reactivos y Muestras»: KPIs, búsqueda/filtros, columnas, tabla con `data_table_shell`/`nfpa_badge` y apertura de modal. | RF-10 a RF-23, RF-26 a RF-42 | T6–T8 |
| `inventario_ibe/paginas/biblioteca.py` | Sección «Biblioteca»: KPIs Total/categorías, búsqueda por título/autor/código, tabla de 5 columnas y modal de 5 campos. | RF-16, RF-17, RF-21, RF-24, RF-26 a RF-42 | T6–T8 |
| `inventario_ibe/inventario_ibe.py` | Punto de entrada: crea `rx.App()` y registra la página `consulta`; elimina la plantilla de bienvenida. | RF-5 a RF-9 | T6 |
| `tests/test_branding.py` | Pruebas puras de constantes de marca, rutas, textos y fallback. | RF-1 a RF-4, RNF-7 | T1 |
| `tests/test_normalizacion.py` | Pruebas de NFKD, `ñ`→`n`, espacios, tildes/mayúsculas y coincidencia parcial. | RF-19 a RF-21, RF-27 | T1 |
| `tests/test_formatos.py` | Pruebas de números, stock, zona/ubicación, concentración, NFPA específico/accesible, estado de préstamo y bloques de ficha (16/5). | RF-31 a RF-36, RF-39, RF-40 | T1 |
| `tests/test_filtros.py` | Pruebas de filtros combinados, riesgo alto, orden, paginación, ajuste de página, agregados, categorías, ubicaciones, coherencia y reset. | RF-6, RF-10 a RF-18, RF-22 a RF-29 | T2 |
| `tests/test_datos_consulta.py` | Pruebas con SQLite temporal de las consultas de solo lectura, inventario vacío y ausencia de escrituras. | RF-45 a RF-48, RNF-10 | T3 |
| `tests/test_componentes_aislamiento.py` | Prueba estática (AST, sin importar `rx`) de que `nfpa_badge`, `data_table_shell` y `marca` no dependen de `models`, `estado` ni `consulta.datos`. | RF-43 | T4 |
| `tests/test_trazabilidad_002.py` | Matriz verificable RF-1 a RF-48 ↔ prueba pytest o clave de evidencia chrome-devtools; comprueba que todas las claves existen y que la evidencia está documentada. | RNF-8, criterio 13 | T10 |
| `specs/002-consulta-y-filtros/validacion-chrome-devtools.md` y `capturas/` | Evidencia de validación visual (escritorio ≥1280×800 y móvil 375×812): consola, `scrollWidth`, drawer, modal, filtros, paginación y contraste. | RNF-6, RNF-9, criterio 16 | T10 |

No se prevén cambios en `inventario_ibe/models.py`, `inventario_ibe/db.py`,
`inventario_ibe/ingesta/*`, `inventario_ibe/persistencia.py`, `scripts/seed_excel.py`,
`rxconfig.py`, `pyproject.toml`, `assets/` ni `data/inventario.db`.

## 3. Modelo de datos y consultas de solo lectura

El esquema vigente no cambia. Se leen:

- `Reactivo`: `id`, `zona`, `ubicacion`, `categoria`, `nombre`, `marca`, `formula`,
  `etiqueta`, `estado_fisico`, `cantidad`, `unidad`, `concentracion_valor`,
  `concentracion_unidad`, `recipiente`, `observaciones`, `nro_envases`, `nfpa_salud`,
  `nfpa_inflamabilidad`, `nfpa_reactividad`, `nfpa_especifico`.
- `MaterialBibliografico`: `id`, `titulo`, `autor`, `categoria`, `codigo`,
  `estado_prestamo`.

En `inventario_ibe/consulta/datos.py`:

```python
def cargar_reactivos(sesion: Session) -> list[dict[str, object]]
def cargar_biblioteca(sesion: Session) -> list[dict[str, object]]
```

- Usan `select(Reactivo)` y `select(MaterialBibliografico)` sin `UPDATE`, `INSERT` ni
  `DELETE`, sin `commit()` y sin acceso a relaciones. La sesión la proporciona la capa de
  estado con `inventario_ibe.db.fabrica_sesiones()`/`SessionLocal` y se abre y cierra en
  cada carga.
- Devuelven listas de diccionarios planos con las claves del modelo para que las
  funciones puras y los componentes no dependan de objetos ORM vivos ni de la sesión.
- `cargar_reactivos` y `cargar_biblioteca` se llaman por separado para que un error o
  vacío en una sección no impida operar la otra (RF-46, RF-47).
- Las pruebas usan una conexión SQLite temporal creada con `Base.metadata.create_all` o
  `db.init_db(tmp_path)` y filas fixture; **nunca** abren `data/inventario.db`. La BD real
  solo se lee desde la aplicación en ejecución.

## 4. Funciones puras (firmas y reglas)

Ninguna regla de esta spec depende de la fecha; por ello las funciones puras no reciben
`hoy`. Si durante la implementación apareciera una regla temporal, se añadiría `hoy:
date` como parámetro explícito. Todas las funciones reciben sus entradas por argumento,
no leen BD, archivos, reloj ni estado global.

### `consulta/normalizacion.py`

```python
def plegar_texto(texto: str) -> str
    # NFKD, elimina marcas combinantes (tildes, ñ→n), minúsculas,
    # recorta extremos y colapsa espacios internos.
def normalizar_consulta(texto: str | None) -> str
    # None o solo espacios -> ""; en otro caso plegar_texto.
def coincide_busqueda(campos: Iterable[str | None], consulta: str) -> bool
    # consulta vacía -> True; si no, subcadena de la consulta plegada
    # en alguno de los campos plegados.
def clave_orden(texto: str | None) -> str
    # plegar_texto para ordenar por code point; None -> "".
```

### `consulta/formato.py`

```python
def numero_a_texto(valor: float | int) -> str
    # Decimal sin notación científica ni separador de miles, sin ceros
    # decimales innecesarios ni ".0" en enteros; no redondea el dato almacenado.
def formatear_stock(cantidad, unidad, nro_envases) -> str
    # "500 ml · 2 envases", "500 ml", "500", "ml", "2 envases",
    # "1 envase" o "—".
def formatear_zona_ubicacion(zona: str | None, ubicacion: str | None) -> str
    # "Zona · Ubicación" solo si ubicación no vacía y distinta de zona
    # (comparación normalizada); solo zona; solo ubicación; o "—".
def formatear_concentracion(valor, unidad, ausente: str = "Sin dato") -> str
    # "2.5 mM", "2.5", "Puro", unidad sola o "Sin dato"; no inventa valores.
def recortar_peligro_especifico(texto: str | None) -> str
    # "—" si ausente/vacío; texto completo si <= 4 caracteres;
    # primeros 4 + "…" si > 4; (el texto completo viaja aparte para aria/tooltip).
def descripcion_nfpa_accesible(salud, inflamabilidad, reactividad, especifico) -> str
    # "Salud: 3; Inflamabilidad: sin dato; Reactividad: 0;
    # Peligro específico: Corrosivo" (texto completo; "sin dato" si falta).
def formatear_estado_prestamo(estado: str | None) -> str
    # "disponible" -> "Disponible"; "prestado" -> "Prestado"; otro no vacío
    # -> capitalizado; ausente -> "Sin dato".
def bloques_detalle_reactivo(reactivo: Mapping[str, object]) -> list[tuple[str, str]]
    # Exactamente 16 bloques en el orden de RF-39; todos los datos normalizados
    # (concentración valor+unidad como bloque y NFPA como niveles + específico),
    # sin id; valores ausentes "Sin dato".
def bloques_detalle_biblioteca(libro: Mapping[str, object]) -> list[tuple[str, str]]
    # 5 bloques en el orden de RF-40; estado de préstamo capitalizado;
    # ausentes "Sin dato".
```

### `consulta/filtros.py`

```python
@dataclass(frozen=True)
class FiltrosReactivos:
    busqueda: str = ""
    zona: str | None = None            # None = Total de reactivos
    ubicacion: str | None = None       # None = Todas las ubicaciones
    riesgo_alto: bool = False
    pagina: int = 1

@dataclass(frozen=True)
class FiltrosBiblioteca:
    busqueda: str = ""
    categoria: str | None = None       # None = Total de Biblioteca
    pagina: int = 1

def es_riesgo_alto(reactivo: Mapping[str, object]) -> bool
    # alguno de nfpa_salud / nfpa_inflamabilidad / nfpa_reactividad es 3 o 4;
    # None no cuenta; nfpa_especifico no interviene.
def filtrar_reactivos(reactivos, filtros: FiltrosReactivos) -> list[dict]
def filtrar_biblioteca(libros, filtros: FiltrosBiblioteca) -> list[dict]
def ordenar_reactivos(reactivos) -> list[dict]     # clave_orden(nombre), id ascendente
def ordenar_biblioteca(libros) -> list[dict]       # clave_orden(titulo), id ascendente
def paginar(resultados, pagina: int, tamano: int = 25) -> PaginaResultado
def ajustar_pagina(pagina: int, total_paginas: int) -> int
def agregados_reactivos(reactivos) -> dict[str, int]
    # {"total": ..., "Estantes": ..., "Nevera": ..., "Mesón 3 central": ...}
def agregados_biblioteca(libros) -> list[tuple[str, int]]
    # [("Total de Biblioteca", total), (categoria, n), ...] solo categorías
    # presentes no nulas; las categorías nulas no generan tarjeta.
def opciones_ubicacion(reactivos) -> list[GrupoUbicacion]
    # todas las ubicaciones no vacías agrupadas por zona, sin recortar por filtro;
    # la opción de Mesón 3 central se etiqueta "Mesón 3 central (mesón)".
def zona_de_ubicacion(opciones: list[GrupoUbicacion], ubicacion: str) -> str | None
def restablecer_reactivos() -> FiltrosReactivos
def restablecer_biblioteca() -> FiltrosBiblioteca
```

`PaginaResultado` incluye `filas` (máximo 25), `pagina` (ajustada), `total_paginas`,
`total`, `inicio`, `fin`, `resumen` («Mostrando X–Y de Z» o «0 resultados»),
`hay_anterior` y `hay_siguiente`.

`GrupoUbicacion` incluye `zona`, `ubicacion` y la etiqueta visible de la opción. La
coherencia de RF-13 se resuelve con `zona_de_ubicacion` y las funciones de reset: al
elegir una ubicación el estado activa la tarjeta de su zona; al elegir «Todas las
ubicaciones» no se cambia la tarjeta activa; al seleccionar una tarjeta KPI se restablece
la ubicación a `None`.

## 5. Estado Reflex y flujo de datos

`inventario_ibe/estado.py` define una única clase `EstadoConsulta(rx.State)`. Es la única
capa que importa `reflex` (además de componentes/página). Sus campos se agrupan así:

- **Sección y navegación:** `seccion_activa` («reactivos» | «biblioteca»), `drawer_abierto`.
- **Datos crudos y estado de carga por sección:** `reactivos_datos`, `biblioteca_datos`
  (listas de diccionarios), `reactivos_cargado`, `biblioteca_cargado`,
  `reactivos_error`, `biblioteca_error` (mensajes en español o `None`). La carga de cada
  sección es independiente para permitir RF-46 y RF-47.
- **Filtros independientes por sección:** para Reactivos, `r_busqueda`, `r_zona`,
  `r_ubicacion`, `r_riesgo_alto`, `r_pagina`; para Biblioteca, `b_busqueda`,
  `b_categoria`, `b_pagina`. El estado inicial es el de RF-8/RF-9.
- **Ficha:** `ficha_abierta` (bool), `ficha_origen` («reactivos» | «biblioteca») y
  `ficha_id` (int | None).
- **Derivados computados** (propiedades o `@rx.var` cacheadas): opciones de ubicación,
  agregados KPI, lista filtrada y ordenada, página visible, resumen y bloques de ficha.
  Se recalculan a partir de los campos anteriores y de las funciones puras; nunca se
  guardan conteos fijos.

**Flujo:**

1. En `on_load` de la página se invoca la carga de la sección activa (Reactivos al
   arrancar) si no está cargada; cambiar a Biblioteca carga esa sección si hace falta.
   La carga abre una sesión de `inventario_ibe.db`, llama a
   `consulta.datos.cargar_reactivos` o `cargar_biblioteca`, la cierra y captura cualquier
   excepción para dejar el mensaje español de RF-47. No se hace SQL en componentes.
2. Cada handler (búsqueda, tarjeta KPI, ubicación, riesgo, página, limpiar, ficha,
   sección, drawer) transforma solo los campos de filtro/página correspondientes y delega
   el cálculo a `consulta.filtros` / `consulta.formato`.
3. Los componentes reciben valores primitivos y emiten eventos con `@rx.event`; no
   contienen reglas de negocio.
4. **Cambio de sección (RF-6):** conserva los filtros de ambas secciones y pone a 1 la
   página de la sección que se muestra. Decisión explícita: se reinicia la página de la
   sección destino al entrar, aunque sus filtros se conserven; la sección origen conserva
   su página, pero al volver se reinicia a 1. Alternativa descartada: conservar también la
   página de cada sección; se descarta porque la spec pide restablecer a la página 1 la
   sección mostrada al cambiar y reduce ambigüedad.
5. **Coherencia ubicación-zona (RF-13):** el handler de ubicación calcula la zona con
   `zona_de_ubicacion(opciones, valor)` y fija `r_zona`; «Todas las ubicaciones» solo pone
   `r_ubicacion = None`; cualquier handler de tarjeta KPI pone `r_ubicacion = None`.
6. **Recarga de datos (RF-45):** se recargan ambas secciones al entrar en la página
   (o al pulsar «Reintentar»); `cargado` se usa solo para no duplicar la carga en el mismo
   montaje. No hay caché persistente ni valores fijos.

**Fecha (`hoy`):** ninguna regla de la spec 002 depende de la fecha, por lo que las
funciones puras no reciben `hoy`. Si se añade una regla temporal, se le pasa `hoy: date`
explícitamente. Esta decisión se revisa en T1.

## 6. Decisiones de diseño y UI

Se aplica la skill `frontend-design` como guía estética y la estructura visual de la
spec: barra lateral fija en escritorio, barra superior fija + `rx.drawer` en móvil, fila
de KPIs, barra de búsqueda/filtros, tabla y ficha modal. Paleta institucional sobria
(azul/rojo/amarillo/blanco NFPA solo en el indicador), tipografía legible, sin
animaciones pesadas para no comprometer la Pi.

Decisiones con alternativa descartada:

- **Una sola página con dos secciones en lugar de dos rutas/páginas.** Se conserva el
  estado de ambas secciones y los filtros al alternar (RF-6); las rutas separadas
  obligarían a persistir filtros en URL o estado global con más complejidad. Alternativa
  descartada: `/reactivos` y `/biblioteca` con estado por URL.
- **Sidebar propio con `rx.drawer` en móvil en lugar de `rx.drawer` siempre.** En
  escritorio se usa barra fija (más simple y accesible); `rx.drawer` se reserva a móvil
  (≤768 px) como pide RF-7. Alternativa descartada: drawer en todos los tamaños.
- **Columnas móviles por prioridad en `data_table_shell`.** A 375 px se renderizan en
  Reactivos solo Nombre (con etiqueta) y NFPA; en Biblioteca Título y Estado de préstamo;
  el resto se consulta en la ficha. Alternativa descartada: scroll horizontal o tabla
  comprimida a 5 columnas, que incumple RNF-3 y RF-37.
- **Ficha con `rx.dialog` y bloques primitivos.** El contenido se construye con listas
  de pares (etiqueta, valor) producidas por `formato.bloques_detalle_*`; así se testea la
  lógica sin renderizar. Se refuerzan `role="dialog"`, `aria-modal`, foco inicial,
  trampa de foco, Escape, clic fuera y retorno de foco (RF-38 a RF-42), comprobando la
  API disponible de `rx.dialog` en la versión instalada.
- **Búsqueda con debounce ≤300 ms.** Se usa la capacidad de debounce del componente de
  entrada de la versión de Reflex instalada (o un temporizador ligero si no existe), sin
  añadir dependencias. Alternativa descartada: botón «Buscar», que contradice la búsqueda
  en tiempo real.
- **Ubicaciones agrupadas en un único selector nativo/desplegable con `optgroup` visual.**
  Se muestran todas las ubicaciones de la BD agrupadas por zona y «Todas las ubicaciones»
  fuera de los grupos; la opción de Mesón 3 central se rotula «Mesón 3 central (mesón)».
  Alternativa descartada: dos selectores encadenados zona→ubicación, más lento y con
  estados inconsistentes.
- **Colores y truncado NFPA:** el indicador usa azul/rojo/amarillo/blanco con texto
  oscuro/claro de contraste ≥ AA y fondo gris neutro con `—` para ausentes; el específico
  trunca a 4 caracteres + `…` solo en el cuadro, con texto completo en tooltip,
  `aria-label` y ficha (RF-35, RF-36). Alternativa descartada: mostrar el texto completo
  en el cuadro, que rompe la tabla.

## 7. Manejo de estados, errores y accesibilidad

- **Carga inicial:** mostrar texto discreto «Cargando…» en el área de la tabla mientras
  se lee la BD; nunca datos ficticios.
- **Inventario vacío por sección (RF-46):** la sección muestra KPIs en 0 y un mensaje
  español de inventario sin registros; la otra sección opera normal.
- **Sin resultados (RF-25):** «0 resultados» + mensaje + «Limpiar filtros» (restablece
  tarjeta Total, búsqueda vacía, «Todas las ubicaciones», riesgo apagado, página 1); las
  KPI conservan totales globales; no quedan filas obsoletas.
- **Página fuera de rango (RF-29):** al calcular la página visible se aplica
  `ajustar_pagina(pagina, total_paginas)`; si no hay resultados, página 1.
- **Error de lectura (RF-47):** mensaje español en la vista afectada, sin traza técnica,
  botón «Reintentar» que vuelve a ejecutar la carga; sidebar y KPI muestran `—` en lugar
  de 0 o parciales; la otra sección sigue disponible si se puede.
- **Accesibilidad:** foco visible, botones/tarjetas/filas con nombre accesible, tarjeta
  activa con dos señales visuales + estado accesible, interruptor con `aria-checked`,
  filas enfocables y activables con Enter/Espacio sin scroll, ficha con foco atrapado y
  devuelto, drawer cerrable con Escape/clic fuera/elección y foco devuelto al botón de
  menú; áreas táctiles ≥44 px en móvil.
- **Fallback de logos (RF-3, RNF-6):** `branding.py` expone una función pura que, ante
  una ruta ausente o fallo declarado, devuelve el texto alternativo institucional; el
  componente muestra ese texto si la imagen falla. La prueba no altera la configuración
  final.

## 8. Estrategia de pruebas y trazabilidad

**Principios:**

- Pruebas primero en cada tarea de lógica pura; ninguna tarea se cierra con `uv run pytest`
  en rojo. No se añaden dependencias (solo `pytest`, ya presente).
- Los tests de lógica pura importan únicamente módulos de `inventario_ibe.consulta.*` y
  `inventario_ibe.branding`; **no** importan `reflex`, `inventario_ibe.estado` ni la
  página, para no arrancar la app ni depender del frontend.
- Los tests de datos usan una SQLite temporal (`tmp_path` + `db.init_db(tmp_path)` o
  `Base.metadata.create_all`) con filas fixture; nunca abren `data/inventario.db` ni el
  Excel original. Se pueden añadir fixtures locales en `tests/test_datos_consulta.py` o
  reutilizar `tests/conftest.py` sin alterar las pruebas de la spec 001.
- Los componentes `nfpa_badge`, `data_table_shell` y `marca` se verifican con una prueba
  estática basada en AST (sin importarlos) que compruebe que no referencian `models`,
  `estado`, `consulta.datos` ni `inventario_ibe.paginas`, garantizando RF-43.
- Lo puramente visual/interactivo (layout responsive, drawer, modal, foco, contraste,
  consola, `scrollWidth`) no se somete a `pytest`: se valida y documenta con el MCP
  `chrome-devtools` según RNF-9 y la matriz de trazabilidad (RNF-8b). Esta excepción se
  indica en cada tarea de UI.

**Cobertura prevista de `pytest`:**

| Archivo de prueba | Qué cubre | RF/RNF |
|---|---|---|
| `tests/test_normalizacion.py` | NFKD, tildes, `ñ`→`n`, mayúsculas, espacios recortados/colapsados, consulta vacía, subcadena, clave de orden, ejemplos de orden y empate | RF-19 a RF-21, RF-27 |
| `tests/test_formatos.py` | Números (`500.0`→`500`, `1.5`, `1e3`, `1500`), stock en todas las combinaciones, zona/ubicación sin `·` vacío, concentración (valor+unidad, solo valor, `Puro`, solo unidad, `Sin dato`), peligro específico (≤4, >4 + `…`, ausente), descripción accesible, estado de préstamo, 16 bloques y 5 bloques en orden | RF-31 a RF-36, RF-39, RF-40 |
| `tests/test_filtros.py` | Riesgo alto (3/4, límites 0–2, `None`, específico no cuenta), filtros combinados Reactivos/Biblioteca, orden y empate por `id`, paginación 25/fila, ajuste de página, resumen «Mostrando X–Y de Z» y «0 resultados», agregados KPI globales, categorías dinámicas y nulas sin tarjeta, opciones de ubicación agrupadas y etiqueta «Mesón 3 central (mesón)», coherencia ubicación-zona, reset de filtros | RF-6, RF-10 a RF-18, RF-22 a RF-29 |
| `tests/test_datos_consulta.py` | Consultas de solo lectura sobre SQLite temporal, diccionarios con claves del modelo, inventario vacío, secciones independientes, ausencia de escrituras y sin cambios de esquema | RF-45 a RF-48, RNF-10 |
| `tests/test_branding.py` | Rutas `/logo_ucv.png` y `/logo_ciencias.webp`, textos institucionales, función de fallback; sustituir constantes no afecta la lógica | RF-1 a RF-4, RNF-6, RNF-7 |
| `tests/test_componentes_aislamiento.py` | AST: `nfpa_badge` y `data_table_shell` (y `marca`) no dependen de modelos/estado/datos/páginas | RF-43 |
| `tests/test_estado_puro.py` (si se extrae lógica de handlers a helpers sin `rx`) | Helpers puros de cambio de sección, coherencia de filtros y reset | RF-6, RF-13, RF-25, RF-28 |
| `tests/test_trazabilidad_002.py` | Matriz RF-1…RF-48 ↔ prueba pytest existente o clave de evidencia en `validacion-chrome-devtools.md`; comprueba que cada prueba referenciada existe y cada evidencia está documentada | RNF-8, criterio 13 |

**Validación de interfaz con `chrome-devtools` (RNF-6, RNF-9, criterio 16):** tras las
tareas de UI se arranca la app en local y se verifica en escritorio (≥1280×800) y móvil
(375×812):

1. 0 errores JavaScript en consola (asset 404 aparte; los assets entregados deben cargar).
2. `document.documentElement.scrollWidth <= window.innerWidth` en ambas vistas y con el
   modal abierto.
3. Navegación, drawer (Escape/clic fuera/elección), KPIs, búsqueda, ubicación, riesgo,
   paginación en extremos, «Limpiar filtros», apertura/cierre de ficha con teclado,
   foco atrapado y devuelto, `aria-checked`, y comprobación de contraste AA.
4. Capturas y notas guardadas en `specs/002-consulta-y-filtros/capturas/` y
   `specs/002-consulta-y-filtros/validacion-chrome-devtools.md`, con claves de evidencia
   (`E-UI-01`, …) referenciadas por la matriz.

Se aplica la skill `frontend-design` durante el diseño visual (T6–T8) y se revisa al
cerrar T9/T10. La medición de rendimiento de RNF-2 se documenta en la Raspberry Pi real
o entorno equivalente indicando cuál, con build de producción y los 572 registros.

## 9. Riesgos y mitigaciones

| Riesgo | Mitigación |
|---|---|
| Cambios de API de Reflex 0.12 (`rx.drawer`, `rx.dialog`, props de input/debounce) respecto a la documentación conocida | Context7 no estaba disponible (error de autenticación); antes de T6/T7/T8 se inspecciona la versión instalada (`uv run python -c ...`/código fuente del paquete) y se ajusta la implementación sin añadir dependencias. |
| Arrancar Reflex o importar la app en `pytest` | Mantener la lógica pura y los datos libres de `rx`; tests de componentes por AST; ninguna prueba importa `inventario_ibe.inventario_ibe` ni `estado.py`. |
| Lentitud en Raspberry Pi (2 GB) al filtrar u ordenar en cada pulsación | Leer la BD una vez por carga de sección y filtrar/ordenar/paginar en memoria sobre ≤572 registros; debounce ≤300 ms; solo se renderizan 25 filas. |
| Desbordamiento horizontal a 375 px | Probar las dos vistas y el modal con `chrome-devtools`; columnas mínimas de RF-37 y CSS con `min-width: 0`, `overflow-wrap` y `width: 100%`. |
| Foco/teclado del diálogo y del drawer incompletos | Implementar y verificar en navegador: `role`, `aria-modal`, foco inicial, trampa de foco, Escape, clic fuera, retorno de foco y Enter/Espacio en filas sin scroll. |
| Dependencia accidental de componentes reutilizables con el inventario | Prueba AST en T4 y revisión de firmas solo con primitivos. |
| Fallback de logo alterando configuración final o generando 404 | Función pura probada en `test_branding.py`; validación en navegador con los assets entregados; 404 de assets reportados aparte de errores JS. |
| Error de BD mostrando 0 o datos parciales | Estados de error por sección; sidebar/KPI con `—`; botón «Reintentar»; prueba de excepción en `test_datos_consulta.py`/`estado_puro`. |
| Romper compatibilidad con la spec 001 o la BD | No tocar `models.py`, `db.py`, `pyproject.toml`, `rxconfig.py`, `seed_excel.py` ni `data/inventario.db`; solo `SELECT`; ejecutar la suite completa heredada en cada tarea. |
| Cobertura visual sin `pytest` | Matriz de trazabilidad RF ↔ prueba/evidencia (`test_trazabilidad_002.py`) y evidencia documentada con capturas. |

## 10. Verificación final y cierre

1. `uv run pytest` completo en verde (suite 001 + nuevas pruebas), sin nuevas
   dependencias ni cambios de esquema.
2. Matriz de trazabilidad RF-1…RF-48 y RNF-1…RNF-10 revisada: cada RF tiene prueba
   automática o evidencia `chrome-devtools`; cada RNF tiene verificación asociada.
3. Evidencia `chrome-devtools` guardada para escritorio (≥1280×800) y móvil (375×812),
   con 0 errores JS, `scrollWidth <= innerWidth` (incluido modal abierto), drawer, modal,
   filtros, paginación, consola y contraste; lista de comprobación de `frontend-design`.
4. Verificación funcional con la BD real (solo lectura): 493 reactivos (198/263/32), 79
   bibliográficos, 10 tarjetas de categoría; los conteos coinciden con la BD; ningún
   registro creado/modificado/eliminado.
5. Medición de rendimiento RNF-2 documentada (Pi o equivalente, build de producción):
   primera tabla <3 s, cambio de filtro/búsqueda/página <500 ms, debounce ≤300 ms.
6. Revisar que no se modificaron `models.py`, `db.py`, `inventario_ibe/ingesta/*`,
   `persistencia.py`, `scripts/seed_excel.py`, `rxconfig.py`, `pyproject.toml`,
   `assets/`, `data/inventario.db` ni el Excel original; actualizar `MEMORY.md` al
   terminar (en la tarea de cierre).
7. Revisión final con @reviewer y cierre de las tareas T1–T10.

**Orden de tareas:** T1 (base pura: branding + normalización + formato) → T2 (filtros y
agregados) → T3 (datos de solo lectura) → T4 (componentes reutilizables + aislamiento) →
T5 (estado y helpers) → T6 (layout, navegación y páginas) → T7 (KPIs, búsqueda y
filtros) → T8 (tablas, ficha y responsive) → T9 (validación `frontend-design` +
`chrome-devtools` y ajustes) → T10 (trazabilidad, rendimiento y cierre).

Sin dudas bloqueantes: el único punto a confirmar durante la implementación es la API
exacta de los componentes Reflex 0.12 instalados, que se resuelve consultando la versión
local sin cambiar el alcance ni añadir dependencias.
