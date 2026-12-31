# Validación de interfaz con Chrome DevTools — Spec 002

Fecha: 2026-12-29
Alcance: RF-1 a RF-42 de `specs/002-consulta-y-filtros/spec.md`; RNF-3, RNF-4, RNF-6, RNF-9;
criterio 16 de finalización.

## Entorno, build y herramientas

- Aplicación ejecutada con `uv run reflex run --env preview` (build de producción del frontend),
  sirviendo en `http://localhost:3000/`.
- Reflex 0.12.0 en el proyecto `.venv` (Python 3.13), SQLite WAL con la base real
  `data/inventario.db` en solo lectura (493 reactivos y 79 registros bibliográficos).
- **Limitación del MCP `chrome-devtools`:** la herramienta MCP devolvió
  `Protocol error (Target.setDiscoverTargets): Target closed` en todos los intentos
  (`list_pages`, `new_page`), porque el entorno no tiene un navegador Linux instalado para ese
  servidor MCP. No se inventó ninguna observación del MCP.
- **Alternativa ejecutada:** se usó Google Chrome 159.0.8154.113 real instalado en el host
  Windows, en modo headless con `--remote-debugging-port=9222`, controlado mediante el protocolo
  Chrome DevTools (CDP) desde Node v24.15.0 en Windows (`Runtime.evaluate`,
  `Page.captureScreenshot`, `Input.dispatchMouseEvent`, `Input.dispatchKeyEvent`,
  `Runtime.consoleAPICalled`, `Runtime.exceptionThrown`, `Log.entryAdded`, `Network.responseReceived`).
  Las capturas se guardaron con `Page.captureScreenshot` en
  `specs/002-consulta-y-filtros/capturas/`.
- Las mediciones de tiempos se hicieron con la pestaña activa (`Page.bringToFront` +
  `Emulation.setFocusEmulationEnabled`) y caché desactivada (`Network.setCacheDisabled`), porque
  Chrome headless en segundo plano estrangula los temporizadores del debounce.
- Viewports emulados:
  - Escritorio: **1280×800** (`deviceScaleFactor=1`, `mobile=false`).
  - Móvil: **375×812** (`deviceScaleFactor=1`, `mobile=false`; se activan las media queries
    `max-width: 768px`; los tamaños táctiles se midieron geométricamente, sin gestos táctiles
    reales).
- El host tiene `prefers-color-scheme: dark`; se comprobó que la app mantiene superficies claras
  y que el portal del selector de ubicación se fuerza a claro.
- El proceso de la app y Chrome se detuvieron al terminar; no quedaron procesos colgados.

## Registro de consola y red (transversal, RNF-6)

- `Runtime.consoleAPICalled`: **0 errores**; único mensaje de tipo `log`:
  `Disconnect websocket on page navigation` al recargar, comportamiento normal de Reflex.
- `Runtime.exceptionThrown`: **0 excepciones**.
- `Log.entryAdded`: **0 errores** de nivel error/warning.
- `Network.responseReceived`: **0 respuestas 4xx/5xx**; `/logo_ucv.png` y
  `/logo_ciencias.webp` respondieron **200** (y cargaron con `complete=true`,
  `naturalWidth=500` y `84` respectivamente). `/` respondió **200**.
- Las comprobaciones de captura posteriores a las correcciones (`t9_focus_check.mjs`,
  `t9_captures.mjs`) terminaron con consola y excepciones vacías.

## Evidencia por clave

### E-UI-01 — Escritorio general, identidad, navegación y KPIs

Capturas: `capturas/E-UI-01-escritorio.png`, `capturas/E-UI-01-biblioteca-escritorio.png`.

- Título del documento: «Inventario del Laboratorio de Biofísica · UCV»; encabezado `h1`
  «Reactivos y Muestras».
- Escritorio 1280×800: `window.innerWidth = 1280`, `document.documentElement.scrollWidth = 1265`
  (`scrollWidth <= innerWidth`, sin scroll horizontal); `clientWidth = 1265` por la barra de
  desplazamiento vertical.
- Barra lateral fija visible (`display: flex`, ancho 240 px); barra superior móvil oculta
  (`display: none`). Texto de sidebar: «Reactivos y Muestras 493» y «Biblioteca 79»; subtítulo
  «IBE · Facultad de Ciencias · UCV».
- Logos de `branding.py` visibles en la cabecera de la sidebar con `alt` accesible
  («Universidad Central de Venezuela» y «Facultad de Ciencias · Universidad Central de
  Venezuela»).
- KPIs de Reactivos (conteos globales, no filtrados):
  - «Total de reactivos» **493**, activa (`aria-pressed="true"`, borde `rgb(29, 78, 216)`,
    fondo `rgb(219, 234, 254)`, texto `rgb(30, 58, 138)`, peso 700).
  - «Estantes» **198**, «Nevera» **263**, «Mesón 3 central» **32**, inactivas
    (`aria-pressed="false"`, borde `rgb(107, 114, 128)`, fondo blanco).
  - Dos señales visuales en la activa: borde azul + fondo azul claro (y mayor peso tipográfico),
    además de `aria-pressed`.
- Navegación a «Biblioteca»: `h1` «Biblioteca», botón activo de sidebar con `aria-current="page"`;
  «Total de Biblioteca» **79** activa y **10** tarjetas de categoría dinámicas:
  Biología celular 15, Bioquímica 4, Diccionario y lenguaje 6, Fisicoquímica 8,
  Fisiología y biofísica 17, Genética 1, Medicina 6, Microbiología 4, Química 4 y
  Revista científica 14 (suma 79). No aparece selector de ubicación ni interruptor de riesgo en
  Biblioteca (`hasCombobox=false`, `hasSwitch=false`).
- Tabla de Biblioteca en escritorio: 25 filas, resumen «Mostrando 1–25 de 79», cabeceras
  Título, Autor, Categoría, Código y Estado de préstamo; primera fila «A New pronouncing
  Dictionary … Disponible».
- Estado de resultados de Reactivos al abrir: 25 filas, resumen «Mostrando 1–25 de 493»,
  «Anterior» deshabilitado y «Siguiente» habilitado.

### E-UI-02 — Búsqueda en tiempo real y filtros combinados / limpiar

Capturas: `capturas/E-UI-02-busqueda-reactivos.png`,
`capturas/E-UI-03-filtros-combinados.png`.

- Búsqueda con debounce de 250 ms (`debounceTimeout: 250`): con la página enfocada, el cambio
  visible en resultados ocurrió en **299 ms** («acido»), **305 ms** («1-Butanol») y **295 ms**
  (limpiar), incluyendo debounce + ida/vuelta al backend. Cumple ≤300 ms de debounce y el
  umbral de 500 ms de RNF-2 en la medición local.
- Reactivos: buscar «acido» mostró «Mostrando 1–25 de 40» y la primera fila
  «2,2- Ácido difluorosuccinico …»; las tarjetas KPI mantuvieron los totales globales
  493/198/263/32 y «Total de reactivos» activa.
- Biblioteca: «biologia» y «BIOLOGÍA» devolvieron el mismo conjunto de **5** resultados
  («Mostrando 1–5 de 5»), confirmando normalización sin tildes/mayúsculas; las 11 tarjetas KPI
  conservaron sus conteos globales (Total 79 y categorías).
- Sin resultados: busca «zzzzzz» en ambas secciones mostró «0 resultados», el mensaje en
  español («No hay reactivos/materiales bibliográficos que coincidan con los filtros
  seleccionados.»), 0 filas y el botón «Limpiar filtros».
- «Limpiar filtros» en Reactivos dejó: búsqueda vacía, interruptor `aria-checked="false"`,
  selector «Todas las ubicaciones», «Total de reactivos» activa y «Mostrando 1–25 de 493».
  En Biblioteca dejó búsqueda vacía, «Total de Biblioteca» activa y «Mostrando 1–25 de 79».
- Clic en tarjeta de categoría «Biología celular»: activa (`aria-pressed="true"`), resumen
  «Mostrando 1–15 de 15», resto inactivas; segundo clic volvió a «Total de Biblioteca» y
  «Mostrando 1–25 de 79».

### E-UI-03 — Selector de ubicación agrupado y switch de riesgo alto NFPA

Capturas: `capturas/E-UI-03-selector-ubicaciones.png`,
`capturas/E-UI-03-filtros-combinados.png`.

- Selector único de ubicación: 38 opciones incluyendo «Todas las ubicaciones» y las ubicaciones
  no vacías agrupadas visualmente bajo los grupos «Estantes», «Nevera» y «Mesón 3 central»;
  la opción de Mesón se rotula «Mesón 3 central (mesón)» (última del grupo).
- Al seleccionar «Mesón 3 central (mesón)»: el trigger mostró «Mesón 3 central (mesón)», la
  tarjeta «Mesón 3 central» pasó a activa (`aria-pressed="true"`) y el resumen quedó
  «Mostrando 1–25 de 32».
- Switch «Riesgo alto NFPA 704»: `role="switch"`, `aria-label="Riesgo alto NFPA 704"`,
  `aria-checked` alterna `false`/`true`; con la zona Mesón y el switch activado el resumen quedó
  «Mostrando 1–14 de 14». Combinación de búsqueda + KPI + ubicación + riesgo verificada por
  conjunción desde el estado/filtros.
- El portal del selector se forzó a superficie clara aunque el sistema operativo pide tema oscuro
  (`prefers-color-scheme: dark = true`): fondo `rgb(255,255,255)`, borde `rgb(107,114,128)`,
  opción resaltada `rgb(30,58,138)` sobre azul claro y etiquetas de grupo `rgb(75,85,99)`.
- Clic en tarjeta KPI restablece la ubicación a «Todas las ubicaciones»; clic en «Todas las
  ubicaciones» no cambia la tarjeta activa (verificado en la transición y por pruebas puras T2).

### E-UI-04 — Paginación y resumen

Captura de soporte: `capturas/E-UI-01-escritorio.png` (primera página).

- Página 1: 25 filas, «Mostrando 1–25 de 493», «Anterior» deshabilitado, «Siguiente»
  habilitado.
- Clic en «Siguiente»: «Mostrando 26–50 de 493», «Página 2 de 20», ambos controles habilitados;
  primera fila de la página 2 «Acetona».
- Última página alcanzada tras 19 clics: «Mostrando 476–493 de 493», «Página 20 de 20»,
  **18** filas, «Anterior» habilitado y «Siguiente» deshabilitado.
- Búsqueda con un solo resultado («1-Butanol»): «Mostrando 1–1 de 1» con ambos botones
  deshabilitados.
- Cualquier cambio de búsqueda/filtro/tarjeta vuelve a la página 1 (verificado al limpiar y al
  pulsar «Total de reactivos»).

### E-UI-05 — Columnas, fórmula monoespaciada y badge NFPA

- Reactivos en escritorio: cabeceras en orden Nombre, Fórmula, Zona y ubicación, Stock,
  NFPA 704; todas visibles (`display: table-cell`).
- Fórmula con `font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace`.
- Nombre con etiqueta secundaria cuando existe (en la captura de filtros combinados se ven
  etiquetas como `M24`, `M23`, `M30` bajo el nombre en texto secundario).
- Zona/Ubicación y Stock ya formateados por `formato` (p. ej. «Estantes · Estante C, repisa 3,
  caja de reactivos», «1000 ml», «4 L · 2 envases», «1 envase»); ausentes como `—`.
- Badge NFPA 704: 4 cuadros en orden salud/inflamabilidad/reactividad/peligro específico con
  colores azul/rojo/amarillo/blanco; niveles ausentes como `—` sobre fondo gris
  `rgb(229,231,235)` con texto `rgb(55,65,81)`; `role="img"`, `aria-label` y `title` con la
  descripción accesible «Salud: sin dato; Inflamabilidad: sin dato; Reactividad: sin dato;
  Peligro específico: sin dato» cuando faltan todos; en filas con datos se ve el truncado de 4
  caracteres + `…` (p. ej. `Corr…`, `Infl…`) y los niveles numéricos.
- Filas con `id` DOM `fila-reactivo-<id>` / `fila-biblioteca-<id>`, `role="button"`,
  `tabindex="0"`, `aria-label` «Abrir detalle de <nombre o título>» (o «Abrir detalle del
  registro» si falta el nombre), y foco visible verificado (ver E-UI-07).

### E-UI-06 — Móvil 375 px, barra superior, drawer y columnas prioritarias

Capturas: `capturas/E-UI-06-movil-reactivos.png`,
`capturas/E-UI-06-movil-drawer.png`, `capturas/E-UI-06-movil-biblioteca.png`.

- Viewport 375×812: `innerWidth = 375`, `scrollWidth = 360` en contenido base
  (`scrollWidth <= innerWidth`, sin scroll horizontal); la tabla y los filtros no desbordan.
- Alternancia responsive: sidebar fija oculta (`display: none`), barra superior fija visible
  (`display: flex`) con los dos logos (`32×32`, ambos cargados, `alt` accesibles) y botón
  «Menú» (`id="boton-menu-drawer"`, 70×44 px, `aria-label="Abrir menú de navegación"`,
  `aria-expanded="false"`).
- KPIs en rejilla 2×2 de 160 px de ancho y 65 px de alto; filtros apilados en una columna.
- Tabla de Reactivos en móvil: cabeceras visibles **Nombre** y **NFPA 704**; Fórmula, Zona y
  ubicación y Stock con `display: none` (también sus cabeceras); 2 celdas visibles por fila.
- Tabla de Biblioteca en móvil: cabeceras y celdas visibles **Título** y **Estado de préstamo**
  («Disponible»); Autor, Categoría y Código ocultos; 2 celdas visibles por fila.
- Drawer (`rx.drawer`): al abrir muestra `role="dialog"`, panel de 288 px de ancho dentro de
  375 px (`x=0..288`), logos/texto institucional y navegación con «Reactivos y Muestras 493» y
  «Biblioteca 79» (botones de 44 px, activo con `aria-current="page"`), `aria-expanded="true"`.
  - Cierre con **Escape**: drawer cerrado y foco devuelto al botón `boton-menu-drawer`
    (`activeElement.id === "boton-menu-drawer"`).
  - Cierre por **elección de sección** («Biblioteca»): navega a Biblioteca, drawer cerrado,
    `aria-expanded="false"`, foco en `boton-menu-drawer`.
  - Cierre por **clic fuera** (punto 360,600): drawer cerrado, foco en
    `boton-menu-drawer`.

### E-UI-07 — Ficha modal, foco y teclado

Capturas: `capturas/E-UI-07-modal-reactivo-escritorio.png`,
`capturas/E-UI-07-modal-reactivo-movil.png`,
`capturas/E-UI-07-modal-biblioteca-movil.png`,
`capturas/E-UI-07-fila-foco-visible.png`.

- Reactivo en escritorio (clic en fila `fila-reactivo-163`):
  - `role="dialog"`, `aria-modal="true"`, `aria-label="1,3- Propandiol"`; título visible
    «Detalle del reactivo»; descripción «Datos completos del reactivo seleccionado.».
  - **16 bloques** en orden exacto: Nombre, Fórmula, Zona, Ubicación, Categoría, Marca,
    Etiqueta, Estado físico, Cantidad, Unidad, Concentración, Recipiente, Número de envases,
    NFPA 704, Peligro específico, Observaciones; sin bloque `id`; ausentes como «Sin dato».
  - Foco inicial dentro del diálogo (botón «Cerrar», 44 px de alto); 12 pulsaciones de `Tab`
    mantuvieron siempre el foco dentro del diálogo (trampa de foco).
  - Cierre con botón «Cerrar», con **Escape** y con **clic fuera** (8,8): en los tres casos el
    diálogo se cerró y `document.activeElement` volvió a la fila `fila-reactivo-163` (`TR`).
  - Sin scroll horizontal con el modal abierto: `scrollWidth = 1280 <= innerWidth = 1280`;
    diálogo de 640 px de ancho centrado en 1280 px.
- Teclado en filas: con una fila enfocada, **Enter** y **Espacio** abrieron la ficha sin
  desplazar la página (`scrollY` 0 → 0 en ambos casos, `preventDefault()`); al cerrar con Escape
  el foco volvió a la fila. Con navegación por `Tab` la fila mostró
  `:focus-visible` con `outline: 2px solid rgb(29, 78, 216)`, `outline-offset: -2px`.
- Biblioteca en escritorio (fila `fila-biblioteca-55`): `aria-label="A New pronouncing
  Dictionary"`, **5 bloques** en orden Título, Autor, Categoría, Código, Estado de préstamo con
  valores «A New pronouncing Dictionary», «Velázquez», «Diccionario y lenguaje», «DL-06»,
  «Disponible»; cierre devuelve foco a `fila-biblioteca-55`.
- Móvil 375×812:
  - Ficha de Reactivo: 16 bloques, ancho 337,5 px (`x=18,75`, borde derecho 356,25),
    `scrollWidth = 375 <= innerWidth = 375`, contenido con `overflow-y: auto`
    (`scrollHeight=1005`, `clientHeight=690`) y cierre con foco devuelto a
    `fila-reactivo-163`.
  - Ficha de Biblioteca: 5 bloques, ancho 337,5 px, sin scroll horizontal, foco inicial dentro,
    cierre con foco devuelto a `fila-biblioteca-55`.

### E-UI-08 — Contraste AA, tamaños táctiles y accesibilidad

- **Texto normal** (WCAG AA exige ≥4.5:1; todos los pares medidos ≥7.56):
  - `h1` sobre fondo de página: 16.12; etiquetas de filtros: 16.12; texto de sidebar inactivo:
    17.74; subtítulo de sidebar: 7.56; texto de celdas: 17.74; cabecera de tabla: 16.12.
  - Navegación activa (texto `#1E3A8A` sobre `#DBEAFE`): 8.49; KPI activa: 8.49; KPI inactiva
    (texto `#111827` sobre blanco): 17.74.
  - Placeholder del buscador (`#6B7280` sobre blanco): 4.83; valor del input: 17.74.
  - Modal: título y valores 17.74; descripción y etiquetas de bloque 7.56; botón «Cerrar»
    17.74.
- **Componentes y bordes** (WCAG AA exige ≥3:1): borde KPI activa/fondo 6.09; borde KPI
  inactiva/fondo 4.39; borde de input 4.83; borde de selector 4.83; pista de switch
  desactivada 4.39 (y activa `#1D4ED8`); borde inferior de cabecera de tabla 4.39; borde de
  paginación 4.83; borde de botón de cierre de modal 4.83; borde del portal del selector 4.83
  (contenido claro sobre fondo blanco).
- **Áreas táctiles ≥44 px**: KPI 44 px en escritorio (65 px en móvil), input 44, selector 44,
  switch 44, botones de paginación 44, menú móvil 44, botones de navegación 44, botón de cierre
  de modal 44, filas 53 px en escritorio; cualquier botón visible medido en móvil ≥44 px.
- **Accesibilidad**:
  - Etiquetas `<label for>` para búsqueda de Reactivos/Biblioteca, selección de ubicación y
    switch de riesgo; además `aria-label` en inputs, selector y switch.
  - Switch con `role="switch"` y `aria-checked` sincronizado; botón de menú con `aria-label` y
    `aria-expanded`; filas con `aria-label` «Abrir detalle de …»; badge NFPA con `role="img"` y
    `aria-label`/`title`; botones de paginación con `aria-label` («Página anterior/siguiente»).
  - Reglas `:focus-visible` verificadas en navegación, KPIs, botones de filtros, filas y cierre
    de modal; foco atrapado en el diálogo y devuelto a la fila; drawer devuelve foco al botón de
    menú.
  - Todo el texto visible está en español; no aparecen `None`, `null`, cadenas vacías ni
    literales técnicos en la interfaz.

### E-UI-09 — Estados vacío/error y sin resultados (cierre T10)

- **Sin resultados (verificado en vivo):** en Reactivos y Biblioteca, al buscar «zzzzzz» se
  muestra «0 resultados», el mensaje en español correspondiente, 0 filas y el botón «Limpiar
  filtros» operativo; los KPI y el sidebar conservan los totales globales (ver E-UI-02).
- **Inventario vacío (verificado por lógica/pruebas, no en navegador):** `tests/test_datos_consulta.py`
  cubre `cargar_reactivos`/`cargar_biblioteca` sobre tablas vacías y secciones independientes
  (`test_cargar_tablas_vacias_devuelve_listas_vacias`,
  `test_secciones_independientes_reactivos_con_biblioteca_vacia`,
  `test_secciones_independientes_biblioteca_con_reactivos_vacios`). En las páginas, las ramas
  `total_* == 0` muestran KPI en 0 y el mensaje «No hay reactivos ni muestras registrados.» /
  «No hay materiales bibliográficos registrados.» (revisado por código y en
  `paginas/reactivos.py` / `paginas/biblioteca.py`). No se sustituyó la BD real por una vacía
  para no alterar los datos del laboratorio; no se reclama captura de navegador de este caso.
  Esta limitación de verificación en navegador queda **pendiente de aceptación explícita del
  usuario**.
- **Fallo de lectura (verificado por lógica/pruebas, no en navegador):**
  `tests/test_datos_consulta.py` cubre fallo de una sección sin impedir leer la otra
  (`test_fallo_de_reactivos_no_impide_leer_biblioteca`,
  `test_fallo_de_biblioteca_no_impide_leer_reactivos`) y los mensajes de error en español sin
  detalles técnicos (`test_mensajes_de_error_son_en_espanol_y_sin_detalles_tecnicos`). El estado
  `EstadoConsulta` conserva `hay_error_*`, `reintentar_*` y deja los totales/KPI en `None`
  (`—`) cuando falla la lectura (revisado en `estado.py` y páginas; sin forzar un fallo real de
  la BD en el navegador). No se reclama captura de navegador de este caso. Esta limitación de
  verificación en navegador queda **pendiente de aceptación explícita del usuario** (forzarla
  exigiría sustituir/dañar la BD real o tocar `db.py`/`rxconfig.py`, fuera de alcance).
- **Limpieza/reset:** `tests/test_filtros.py` cubre `restablecer_*`, alternancia de tarjetas y
  coherencia de ubicación; en navegador se verificó que «Limpiar filtros» deja búsqueda vacía,
  switch apagado, «Todas las ubicaciones», «Total» activa y página 1.

### E-UI-10 — Rendimiento local y condiciones de ejecución (RNF-1, RNF-2)

**Entorno medido (no es Raspberry Pi 4):** WSL2 Linux sobre Windows, Python 3.13 con `uv`,
Reflex 0.12.0, build de producción servido con `uv run reflex run --env prod` en
`http://localhost:3000/` (un solo puerto), base real `data/inventario.db` en solo lectura
(493+79 registros). Cliente: Google Chrome 159.0.8154.113 headless en Windows,
controlado por CDP desde Node v24.15.0, `Page.bringToFront` +
`Emulation.setFocusEmulationEnabled`, viewport 1280×800. No hay Raspberry Pi 4 disponible en
este entorno, por lo que la medición es del entorno local equivalente; queda pendiente la
medición física en la Pi para la validación de despliegue final si el equipo la exige.
No se usó Docker ni servicios externos/internet durante la ejecución.

**Tiempos de navegador (build de producción, página ya servida; caché desactivada en la carga
inicial):**

| Medición | Resultado observado | Umbral RNF-2 |
|---|---|---|
| Carga inicial de `/` hasta 25 filas visibles (caché desactivada) | **207–215 ms** (respuesta 4 ms; DOMContentLoaded 34 ms; load 82 ms) | < 3000 ms |
| Primera tabla de «Biblioteca» al cambiar de sección | **30 ms** | < 3000 ms |
| Primera tabla de «Reactivos y Muestras» al volver | **34 ms** | < 3000 ms |
| Filtro por tarjeta KPI «Estantes» | **19 ms** | < 500 ms |
| Volver a «Total de reactivos» | **18 ms** | < 500 ms |
| Cambio de página (Siguiente, 26–50 de 493) | **19 ms** | < 500 ms |
| Búsqueda «acido» (40 resultados) desde evento de entrada | **280 ms** (incluye debounce de 250 ms + backend) | debounce ≤ 300 ms |
| Búsqueda «1-Butanol» (1 resultado) | **274 ms** | debounce ≤ 300 ms |
| Limpiar búsqueda | **271 ms** | debounce ≤ 300 ms |

El debounce configurado es de **250 ms** (`debounce_timeout=250` en `rx.input`). Las
mediciones totales de búsqueda (271–280 ms en `--env prod`, 295–305 ms en la medición previa
de T9 con `--env preview`) incluyen el debounce más la ida/vuelta al backend local; el
temporizador de debounce en sí es 250 ms, por debajo de 300 ms. En `--env preview` se observó
que una primera interacción de cambio de sección podía coincidir con un rebuild del watcher
del servidor (~3 s); con `--env prod` ese artefacto desaparece (30–34 ms), por eso la medición
RNF-2 se documenta con `--env prod`.

**Tiempos de la lógica pura / lectura SQLite de solo lectura** (SQLAlchemy con URI
`sqlite:///file:data/inventario.db?mode=ro&uri=true`, `Session` de solo lectura; 30–200
repeticiones):

| Operación | Mediana | Mín–máx | Repeticiones |
|---|---:|---:|---:|
| `cargar_reactivos` + `cargar_biblioteca` (493+79, SELECT) | 4,23 ms | 4,18–5,82 ms | 30 |
| Reactivos: `filtrar_reactivos` + `ordenar_reactivos` + `paginar` | 1,02 ms | 1,00–1,37 ms | 200 |
| Reactivos con búsqueda «acido» | 1,28 ms | 1,25–1,60 ms | 200 |
| Biblioteca: `filtrar_biblioteca` + `ordenar_biblioteca` + `paginar` | 0,22 ms | 0,22–0,40 ms | 200 |
| Biblioteca con búsqueda «biologia» | 0,37 ms | 0,36–0,69 ms | 200 |

Conclusión local: los umbrales de RNF-2 (<3 s primera tabla, <500 ms filtro/búsqueda/página,
debounce ≤300 ms) se cumplen en el entorno local medido; no se reclama medición en la
Raspberry Pi 4 física.

### E-UI-11 — Integridad de BD real y Excel (RF-45 a RF-48, RNF-10, cierre T10)

- Verificación de solo lectura sobre `data/inventario.db` usando
  `sqlite3.connect("file:data/inventario.db?mode=ro", uri=True)` (y SQLAlchemy con URI
  `mode=ro` para las mediciones): `PRAGMA journal_mode = wal`;
  `SELECT COUNT(*) FROM reactivo` = **493**;
  `SELECT COUNT(*) FROM material_bibliografico` = **79**; zonas:
  Estantes **198**, Nevera **263**, Mesón 3 central **32**; categorías no nulas/no vacías de
  Biblioteca = **10**. No se ejecutó ningún `INSERT`/`UPDATE`/`DELETE` ni `commit`.
- La apertura en solo lectura de SQLite en modo WAL puede leer/actualizar el archivo auxiliar
  `inventario.db-shm` (presente desde antes; `inventario.db-wal` mide 0 bytes); el archivo
  principal `data/inventario.db` mantuvo tamaño 73 728 bytes y fecha de modificación
  `2026-12-15 15:20`, sin cambios. No se tocaron `data/inventario.db` ni el Excel original.
- `data/inventario lab biofisica ibe.xlsx`: tamaño 52 670 bytes, SHA-256
  `1618286eff75a6b585524dc86a038c9cb01d154900317fa912dca78cf8f12c39`, idéntico al hash
  documentado en `MEMORY.md`; archivo de solo lectura, no modificado.
- Comprobación de cambios prohibidos: `git diff --quiet` para `inventario_ibe/models.py`,
  `inventario_ibe/db.py`, `rxconfig.py`, `pyproject.toml`, `scripts/seed_excel.py` sin
  diferencias; sin dependencias nuevas; `data/inventario.db` y el `.xlsx` no figuran como
  modificados. Las modificaciones de T10 fueron `tests/test_trazabilidad_002.py`, este
  documento, `MEMORY.md` y `tasks.md`; las correcciones posteriores de la revisión
  (`APROBADO CON OBSERVACIONES`) añadieron `tests/test_branding.py`,
  `inventario_ibe/estado.py`, `tests/test_estado_recarga.py` y
  `specs/002-consulta-y-filtros/spec.md` (marcada como implementada), sin tocar archivos
  prohibidos ni dependencias.
- **Recarga RF-45 (verificada con SQLite temporal, no en navegador):**
  `tests/test_estado_recarga.py` ejecuta en un subproceso (sin importar `reflex` en el proceso
  de pytest) una `EstadoConsulta` sobre SQLite temporal: carga inicial de 1 reactivo + 1 libro,
  reemplaza las filas por 2 reactivos y 0 libros, vuelve a invocar `cargar_inventario()` y
  comprueba que cambian filas y conteos (`total_reactivos` 1→2, `total_biblioteca` 1→0) y las
  KPI por zona. `cargar_inventario` recarga ahora ambas secciones en cada `on_load` en lugar
  de omitirlas si la sesión conservaba `cargado=True`. No se modificó `data/inventario.db` ni
  se forzó el escenario en navegador; la prueba de estado usa solo una BD temporal en
  `tmp_path`.

## Hallazgos corregidos durante T9

1. **Página en blanco por `marca.py` (RNF-6):** el primer arranque en Chrome mostró
   `ReferenceError: ReflexEvent is not defined` porque `onError` se pasaba como `EventSpec`
   dentro de `custom_attrs`. Se sustituyó por una función de cliente real (función flecha con
   `event.currentTarget`) en `components/marca.py`; la página dejó de fallar y la consola quedó
   sin errores. El fallback de logo ahora oculta la imagen y muestra el texto alternativo.
2. **Error `s.trim is not a function` al renderizar NFPA (RNF-6):** en `nfpa_badge.py` y
   `data_table_shell.py` se llamaba `.strip()` sobre `Var` numéricas sin convertir a cadena JS.
   Se fuerza `String(...)` antes de `strip()`; se eliminaron los errores de consola y el badge
   numérico se renderiza correctamente.
3. **Contraste y legibilidad de controles (RNF-4):**
   - Se añadieron borde visible `#6B7280` y radio a input de búsqueda y trigger del selector;
     placeholder con color `#6B7280` (4.83:1) mediante CSS.
   - Se coloreó la pista del switch (`#6B7280` desactivada, `#1D4ED8` activada) y su foco.
   - Se oscurecieron bordes de paginación, estado vacío y cabecera de tabla a `#6B7280`.
   - Se forzó el portal del selector a superficie clara con texto oscuro y opción resaltada
     legible aunque el sistema operativo esté en modo oscuro.
   - Se aumentó la jerarquía tipográfica de KPIs (conteo 17 px tabular vs. etiqueta 13 px) y del
     `h1` (22 px); se añadió hover de fila y color de texto heredado en la raíz.
4. **Teclado y foco:** verificados en Chrome real el `onKeyDown` de fila (Enter/Espacio sin
   scroll) y el foco visible (`outline` azul de 2 px) además de la trampa de foco del diálogo y
   la devolución de foco a la fila.

## Revisión `frontend-design`

- **Paleta:** azul institucional (`#1D4ED8`, `#1E3A8A`, `#DBEAFE`) sobre neutros fríos
  (`#111827`, `#4B5563`, `#6B7280`, `#F3F4F6`) y superficies blancas; el rojo/amarillo/azul NFPA
  queda reservado al indicador. No se usan los clichés de fondo crema/terracota, fondo casi
  negro con acento ácido ni tarjetas con sombra genérica.
- **Tipografía:** una sola familia de interfaz (sans del sistema/Radix) con escala clara
  (h1 22 px/700, etiquetas 14 px/600, cuerpo de tabla 13 px, cabeceras 12 px) y números
  tabulares en conteos; fórmula en monoespaciada; etiquetas en minúscula inicial, sin textos en
  mayúsculas ni «eyebrows» decorativos. Se aplicó `letter-spacing` negativo leve solo en `h1`.
- **Jerarquía y estructura:** barra lateral fija con identidad UCV/Facultad y navegación;
  contenido con `h1`, fila de KPIs 4/11 tarjetas con conteo destacado, búsqueda y filtros
  agrupados, tabla con cabecera diferenciada y acciones de paginación; modal con cabecera
  título/cierre, descripción y rejilla de bloques. La estructura de la spec se respeta sin
  añadir adornos.
- **Contenido y voz:** textos en español, acciones con verbos claros («Reintentar», «Limpiar
  filtros», «Cerrar», «Menú»), estados vacíos que explican el resultado sin jerga técnica.
- **Movimiento y rendimiento:** sin animaciones decorativas; solo transiciones sutiles de
  hover/foco y el comportamiento nativo de Radix; nada que penalice la Raspberry Pi 4.
- **Restricción y accesibilidad:** un único acento azul para estado activo/acción; foco visible
  en todos los controles, etiquetas asociadas, `aria-*` y objetivos táctiles ≥44 px; contraste
  AA comprobado. Se recortaron efectos no necesarios (sin sombras múltiples ni tarjetas
  decorativas).

## Limitaciones honestas de esta validación

- El MCP `chrome-devtools` no estaba operativo en este entorno; la validación se hizo con
  Chrome real vía CDP como se describe arriba, no mediante las herramientas MCP de OpenCode.
- La vista móvil se emuló con viewport CSS 375×812 (`mobile=false`), sin emulación táctil ni
  dispositivo físico; las áreas táctiles se midieron por geometría y las interacciones se
  hicieron con eventos de puntero/teclado reales del navegador.
- Los estados de inventario vacío y fallo de lectura no se provocaron sobre la BD real; las
  verificaciones en vivo se centraron en datos reales y en el estado «0 resultados» de filtros
  (ver E-UI-09). Queda pendiente de aceptación explícita del usuario la validación visual en
  navegador de esos dos estados, que exigiría una BD vacía/fallida o tocar `db.py`/`rxconfig.py`.
- La recarga RF-45 se verificó con prueba automática sobre SQLite temporal
  (`tests/test_estado_recarga.py`), no en navegador con la BD real.
- La ausencia de assets de logo (fallback visual) no se provocó en vivo porque los assets
  entregados responden 200; el fallback está cubierto por `tests/test_branding.py` y revisado en
  código.
- La medición de rendimiento se hizo en el entorno local equivalente (WSL2 + Chrome headless,
  `--env prod`), no en una Raspberry Pi 4 física; los resultados están en E-UI-10. No se
  midió rendimiento de la Pi ni memoria del proceso.

## Capturas guardadas

- `capturas/E-UI-01-escritorio.png` — escritorio 1280×800, Reactivos, KPIs y tabla.
- `capturas/E-UI-01-biblioteca-escritorio.png` — escritorio 1280×800, Biblioteca.
- `capturas/E-UI-02-busqueda-reactivos.png` — búsqueda «acido», 40 resultados, KPIs globales.
- `capturas/E-UI-03-selector-ubicaciones.png` — selector agrupado por zona abierto.
- `capturas/E-UI-03-filtros-combinados.png` — Mesón 3 central (mesón) + riesgo alto NFPA.
- `capturas/E-UI-06-movil-reactivos.png` — 375×812, Reactivos con columnas prioritarias.
- `capturas/E-UI-06-movil-drawer.png` — 375×812, drawer abierto.
- `capturas/E-UI-06-movil-biblioteca.png` — 375×812, Biblioteca (Título y Estado de préstamo).
- `capturas/E-UI-07-modal-reactivo-escritorio.png` — ficha de reactivo, 16 bloques.
- `capturas/E-UI-07-modal-reactivo-movil.png` — ficha de reactivo en 375×812 con scroll interno.
- `capturas/E-UI-07-modal-biblioteca-movil.png` — ficha de bibliografía en 375×812.
- `capturas/E-UI-07-fila-foco-visible.png` — foco de teclado visible en fila.
