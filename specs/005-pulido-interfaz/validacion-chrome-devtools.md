# Validación de interfaz con Chrome DevTools — Spec 005 (T13)

Fecha: 2026-12-31
Alcance: RF-1 a RF-20; RNF-1 a RNF-10; criterios de finalización 1 a 9.
Claves cubiertas: `E-PUL-01` a `E-PUL-10` (T13) y `E-PUL-11` a `E-PUL-12` (Cambio 1).

## Entorno, build y método

- **Copia aislada:** proyecto copiado en `/tmp/opencode/spec005-validation/app`, con el
  `.venv` original invocado desde la copia (`PYTHONPATH` apuntando a la copia) y el
  `data/inventario.db` copiado byte a byte desde la BD real sin abrirla en escritura
  durante T13 (la incidencia posterior de C5 se documenta en «Incidencia en la BD real
  durante C5»). La copia se inicializó con `inventario_ibe.db.init_db()` y se comprobó en ella:
  493 reactivos, 79 materiales bibliográficos, 0 responsables y 0 entradas de bitácora
  antes de la validación. Se insertaron 30 entradas sintéticas de bitácora
  (`Sistema validación`, fechas 30-dic, una con `impacto` en blanco y algunas sin
  `tipo_registro`/`nombre_registro`) **solo en la copia** para verificar la paginación y
  los ausentes «—». Los flujos de interfaz se ejecutaron sobre esta copia y la dejaron en
  494 reactivos, 80 materiales bibliográficos, 34 entradas de bitácora y el responsable
  de prueba «Ana Pérez».
- **Aplicación:** `reflex run --env prod --frontend-port 3030 --backend-port 3030` en la
  copia aislada (misma configuración `rxconfig.py`; sin cambios de puertos en el
  proyecto real). El servidor se detuvo al terminar.
- **Navegador y CDP:** Google Chrome real **159.0.8154.113** en Windows,
  `--headless=new --remote-debugging-port=9222`, perfil temporal `spec005-chrome`,
  controlado por CDP desde Node v24.15.0 en Windows (`Runtime.evaluate`,
  `Page.captureScreenshot`, `Input.dispatchMouseEvent`, `Input.dispatchKeyEvent`,
  `DOM.setFileInputFiles`, `Emulation.setDeviceMetricsOverride`,
  `Runtime.consoleAPICalled`, `Runtime.exceptionThrown`, `Log.entryAdded`,
  `Network.responseReceived`, `Page.setDownloadBehavior`).
- **MCP `chrome-devtools` no operativo:** se usó la alternativa equivalente de Chrome
  real vía CDP, igual que en 002–004; no se usó el MCP ni se inventaron observaciones.
- **Viewports:** escritorio **1280×800** y móvil **375×812**, `deviceScaleFactor=1`,
  `mobile=false` (emulación de viewport, sin táctil ni dispositivo físico real).
- **Modos:** claro y oscuro mediante los botones `role="radio"` del selector de tema
  (`Claro`, `Oscuro`, `Sistema`); se limpió `localStorage` al inicio y se comprobó la
  clase `light`/`dark` en `document.documentElement`.
- **Datos de prueba:** responsables y registros «Ana Pérez», «Reactivo validación UI 005»,
  «Reactivo importado 005», «Libro validación UI 005», lotes
  `lote_validado_005.xlsx` y `lote_invalido_005.xlsx`; sobre «2-Propanol» se guardó
  `stock_minimo=1` y sobre «1-Butanol» se descontó 1 ml (1000 → 999 ml). Todo en la copia.
- **Capturas:** `specs/005-pulido-interfaz/capturas/` — **45 PNG** con prefijo `E-PUL-*` (35 de T13 y 10 del Cambio 1).
- **Limitaciones declaradas:** (1) el MCP `chrome-devtools` no está operativo; (2) la
  vista móvil es emulación de viewport (`mobile=false`), sin dispositivo táctil real;
  (3) las mediciones se hicieron en WSL2 + Chrome Windows headless, **no** en la
  Raspberry Pi 4 física; (4) la BD de la copia incluye los registros de prueba y las 30
  entradas sintéticas; (5) la cadena literal «Sin dato» puede aparecer dentro del texto
  libre de impacto de una instantánea histórica de bitácora; los campos ausentes de la
  presentación del historial usan «—»; (6) `localStorage` bloqueado ya se validó en la
  spec 004 y no se repitió (se referencia esa evidencia).

## Registro transversal: los cuatro ceros

- **0 diálogos anidados:** en todos los flujos y estados se inspeccionó el número de
  `[role="dialog"]`/`[role="alertdialog"]` visibles; máximo observado = **1**
  (ficha + editar/descuento dentro de la misma raíz; eliminación con el detalle cerrado).
- **0 textos cortados no intencionales:** el escáner de elementos con
  `text-overflow: ellipsis` que recortan (scrollWidth > clientWidth) encontró todos con
  `title`/`aria-label` con el valor completo; `ellNoTitle = 0` en todas las vistas.
- **0 errores de consola:** `Runtime.consoleAPICalled` tipo `error` = 0;
  `Runtime.exceptionThrown` = 0; `Log.entryAdded` nivel error = 0;
  `Network.responseReceived` 4xx/5xx = 0, durante los flujos de validación.
- **0 desplazamiento horizontal:** 12 comprobaciones en Reactivos, Biblioteca e
  Historial, claro/oscuro, escritorio/móvil: `scrollWidth - clientWidth = 0` en todas
  (`scrollWidth=1265, clientWidth=1265` en escritorio; `375=375` en móvil). También se
  eliminó el desbordamiento horizontal interno del panel de tabla (ver correcciones):
  Reactivos 991/991, Biblioteca 991/991 y móvil 326/326.

## Defectos detectados y corregidos durante la validación

1. **No-salto del esqueleto:** al medir la cabecera de la tabla se obtuvo una diferencia
   de 8,4 px causada por la altura de las etiquetas de los filtros del esqueleto
   (`1.05rem` frente a la altura real de la etiqueta). Se ajustó `_campo_filtro_esqueleto`
   a `1.3125rem`; tras reconstruir, la cabecera del esqueleto y la real coinciden en
   `top = 340.6 px` (diferencia **0.0 px**).
2. **Elipsis y desbordamiento de tabla:** con `table-layout: auto`, las celdas con
   `white-space: nowrap` forzaban en Biblioteca una tabla de 1307 px dentro de un panel
   de 991 px (scroll horizontal interno; sin truncado real). Se añadió `max-width: 0` a
   las celdas de una línea y `width: 100%` a la columna principal en
   `data_table_shell.py`; tras el ajuste la tabla mide 975 px, el panel no desborda
   (991/991) y se truncaron 75 celdas en Reactivos, todas con valor completo accesible
   (`ellNoTitle=0`). `uv run pytest -q` sigue en verde.

## Evidencias por clave

### E-PUL-01 — Superficies, jerarquía, acciones, KPI e iconos (escritorio claro/oscuro)

- Tres niveles de superficie verificados en DOM/estilos: `fondo_pagina`, panel de tabla
  `superficie` con borde y las cuatro tarjetas KPI con `superficie_tarjeta` y borde fino;
  captura visual en claro y oscuro.
- **Pliegue 1280×800 (Reactivos):** h1 `top 16.0–42.4`; barra de acciones
  `54.4–98.4`; fila KPI `110.4–154.4` (4 tarjetas); filtros `166.4–319.6`; panel de tabla
  `top 331.6`; cabecera de tabla `340.6–371.6`; primera fila `371.6–407.8` (todo < 800).
- **Pliegue 1280×800 (Biblioteca):** h1 y acciones iguales; 11 tarjetas de categoría en
  dos filas (`110.4–226.2`); filtros `237.8–308.4`; cabecera `329.4–360.4`; primera fila
  `360.4–393.3` (todo < 800).
- **Pliegue 1280×800 (Historial, Cambio 1):** h1 `16.0–42.4`; acciones `54.4–98.4`; panel de
  tabla `110.4`; cabecera de tabla `119.4–150.5`; primera fila `150.5–183.4` (todo < 800).
- **KPI activa:** «Estantes» muestra `aria-pressed="true"`, fondo
  `rgb(219,234,254)` (`acento_suave`), borde completo 1px y `font-weight: 600` idéntico
  a la inactiva (sin cambio de peso ni barra lateral); la inactiva usa
  `rgb(255,255,255)` de `superficie_tarjeta`.
- **Botones primarios (Cambio 1):** «Nuevo» con icono `plus` es el único relleno de acento
  (`rgb(29,78,216)`) en Reactivos y Biblioteca; «Importar .xlsx» (`upload`), «Exportar
  .xlsx» (`download`) y «Limpiar filtros» son secundarios de superficie con borde neutro;
  «Reintentar» secundario; Historial solo tiene «Exportar .xlsx» secundario con
  `download`, sin primario. Todos los iconos son `rx.icon` con `aria-hidden="true"`.
- **KPI e iconos:** Reactivos muestra `flask-conical`, `package`, `snowflake` y
  `table`; «Total de Biblioteca» muestra `book-open` y las 10 tarjetas de categoría no
  llevan icono (`icons=0`).
- **Logos sin placa:** `document.querySelectorAll('.placa-logos').length = 0`; los dos
  logos miden 36×36 con `object-fit: contain` y contenedor transparente
  (`rgba(0,0,0,0)`); el texto de respaldo conserva `texto_principal`
  (`rgb(17,24,39)` claro / `rgb(248,250,252)` oscuro).
- Capturas: `E-PUL-01-reactivos-escritorio-claro.png`,
  `E-PUL-01-reactivos-escritorio-oscuro.png`,
  `E-PUL-01-biblioteca-escritorio-claro.png`,
  `E-PUL-01-biblioteca-escritorio-oscuro.png`,
  `E-PUL-01-kpi-activa-escritorio-claro.png`,
  `E-PUL-01-sin-resultados-limpiar-escritorio-claro.png`.

### E-PUL-02 — Móvil 375×812 (claro/oscuro) y estructura responsive

- Capturas de las tres vistas en ambos modos y anchos:
  `E-PUL-02-reactivos-movil-claro.png`, `E-PUL-02-reactivos-movil-oscuro.png`,
  `E-PUL-02-biblioteca-movil-claro.png`, `E-PUL-02-biblioteca-movil-oscuro.png`,
  `E-PUL-02-historial-movil-claro.png`, `E-PUL-02-historial-movil-oscuro.png`.
- En las tres vistas móviles `scrollWidth = clientWidth = 375` (sin desplazamiento
  horizontal); barra lateral oculta y barra superior visible (56 px).
- Grupo de interruptores a 375 px: `flex-direction: column`, dos hijos de 328×44 px,
  interruptores de 44×44 px (`Riesgo alto NFPA 704` y `Solo stock bajo`), panel de tabla
  326/326 sin scroll interno.
- Diálogo «+ Nuevo» de creación (`E-PUL-02-nuevo-reactivo-escritorio-claro.png`):
  título «Nuevo reactivo», «Guardar» primario y sin descripción redundante.

### E-PUL-03 — Ficha unificada, secciones, foco y acciones

- **Ficha sin datos NFPA** («1,3- Propandiol»): `aria-label="1,3- Propandiol"` (nombre
  del registro en modo detalle, RF-41 de 002) y título visible «Detalle del reactivo»;
  secciones visibles solo «Identificación» y «Stock y ubicación»; «Seguridad NFPA 704»
  y «Observaciones» omitidas. Verificado también con «1-Butanol»:
  `aria-label="1-Butanol"` en detalle.
- **Ficha con NFPA** («2-Propanol»): secciones en orden «Identificación», «Stock y
  ubicación», «Seguridad NFPA 704» y «Observaciones»; acciones «Descontar consumo»,
  «Editar» y «Eliminar» con fondo de superficie y borde neutro (ninguna primaria ni con
  peligro), `rgb(255,255,255)`/`rgb(17,24,39)`.
- **Editar desde ficha:** un único diálogo visible; `aria-label` cambia a «Editar
  reactivo», el foco entra en `formulario-campo-nombre`; al pulsar «Cancelar» vuelve
  `aria-label="1,3- Propandiol"` (nombre del registro) con título visible «Detalle del
  reactivo» y el foco en `ficha-titulo`; al pulsar «Guardar» con éxito se cierra el
  diálogo y vuelve a la tabla (`dialogs=0`). Revalidado con CDP tras la corrección.
- **Descontar desde ficha:** un único diálogo; `aria-label="Descontar consumo"`, foco en
  `descuento-cantidad`; «Cancelar» vuelve a la ficha con foco en `ficha-titulo`;
  «Aplicar» con 1 ml cierra y actualiza la fila a «999 ml».
- **Eliminar:** ficha cerrada antes de abrir `alertdialog` «Eliminar registro»; el botón
  «Eliminar» es primario relleno de peligro (`rgb(185,28,28)`, texto blanco 6.47:1);
  Escape cancela y devuelve a la tabla sin diálogos; confirmar elimina y vuelve a la
  tabla (Reactivos pasa de 495 a 494).
- Capturas: `E-PUL-03-ficha-aria-registro-escritorio-claro.png` (actualizada),
  `E-PUL-03-ficha-sin-nfpa-escritorio-claro.png`,
  `E-PUL-03-ficha-secciones-escritorio-claro.png`,
  `E-PUL-03-editar-misma-raiz-escritorio-claro.png`,
  `E-PUL-03-guardar-cierra-tabla-escritorio-claro.png`,
  `E-PUL-03-descuento-misma-raiz-escritorio-claro.png`,
  `E-PUL-03-aplicar-cierra-tabla-escritorio-claro.png`,
  `E-PUL-03-eliminar-alertdialog-escritorio-claro.png`,
  `E-PUL-03-eliminado-vuelve-tabla-escritorio-claro.png`.

### E-PUL-04 — Tabla, cabeceras, una línea con elipsis, chevron y NFPA

- Cabeceras en `texto_secundario` `rgb(75,85,99)`, 12 px, peso 600, sin mayúsculas
  (`text-transform: none`); 25 filas en la primera página.
- 152 celdas/etiquetas con `text-overflow: ellipsis`; 75 realmente recortadas y
  **0 sin valor completo accesible** (`title`/`aria-label`); `table-layout: auto` y
  columna principal al 100 %; panel sin desbordamiento (991/991).
- Fila completa clicable: `cursor: pointer` en `tr`, chevron `chevron-right` con
  `aria-hidden="true"` visible sin hover; hover de fondo suave.
- NFPA: 24 celdas «—» con `aria-label="NFPA 704 sin datos"` y ausencia de los cuatro
  cuadros; en filas con NFPA se conserva el indicador de cuatro cuadros.
- Captura: `E-PUL-04-tabla-escritorio-claro.png`.

### E-PUL-05 — Historial de Cambios

> **Nota (Cambio 1):** esta sección describió el Historial como lista apilada en
> T13. El Cambio 1 lo sustituye por la tabla compacta de 5 columnas; la evidencia
> vigente está en «Cambio 1 — verificación» (`E-PUL-11`/`E-PUL-12`) y prevalece sobre
> las descripciones de lista de esta sección.

- Resumen único: `Mostrando 1–25 de 34` en la página 1 y `Mostrando 26–34 de 34` en la
  página 2; controles de paginación y contador en cifras tabulares.
- Campos ausentes renderizados como «—» (`dashFields=2` en la página 1; la entrada
  sintética sin registro/impacto en blanco muestra «—»).
- Campos de una línea con `white-space: nowrap`, `overflow: hidden`,
  `text-overflow: ellipsis`, `title` y `aria-label` con el valor completo (incluido el
  impacto largo de la eliminación, 3490 px de texto completo en 967 px visibles).
- Sin borde izquierdo de acento: todas las entradas tienen `border-left: 1px` neutro
  `rgb(209,213,219)`, igual que el resto del borde de tarjeta (no 4 px de acento).
- Capturas: `E-PUL-05-historial-escritorio-claro.png`,
  `E-PUL-05-historial-escritorio-oscuro.png`,
  `E-PUL-05-historial-movil-claro.png`, `E-PUL-05-historial-movil-oscuro.png`,
  `E-PUL-05-historial-pagina-2-escritorio-claro.png`.

### E-PUL-06 — Importación paso a paso y exportación

- **Importación selección:** único primario «Validar archivo» relleno de acento
  (`rgb(29,78,216)`), «Cancelar» secundario; sin descripción redundante.
- **Importación error:** archivo inválido muestra el mensaje en español y el primario
  pasa a «Elegir otro archivo» (`rgb(29,78,216)`), «Cerrar» secundario.
- **Importación resumen:** archivo válido muestra Filas leídas 3, válidas 3, avisos 0,
  duplicados 0; primario «Confirmar importación»; al confirmar se cierra el diálogo y
  Reactivos pasa a 495 (Estantes 199, Nevera 264) y Biblioteca a 80.
- **Exportación:** descargas verificadas en el directorio temporal:
  `inventario-reactivos-20261231-191934.xlsx` (26066 bytes),
  `inventario-biblioteca-20261231-191926.xlsx` (8967 bytes),
  `inventario-historial-20261231-191931.xlsx` (6690 bytes), todas `.xlsx` no vacías;
  botones «Exportar .xlsx» secundarios con icono `download`.
- Capturas: `E-PUL-06-importar-error-escritorio-claro.png`,
  `E-PUL-06-importar-resumen-escritorio-claro.png`.

### E-PUL-07 — Responsable apilado e interruptores

- **Escritorio:** input `Nombre del responsable` con ancho disponible 186 px y texto
  medido 109 px (visible completo); botón «Agregar» debajo, secundario blanco con borde
  neutro.
- **Drawer móvil (375 px):** input `Nombre del responsable` con 242 px disponibles y
  109 px de texto (visible completo); botón «Agregar» debajo (`top 448` > `bottom 441`),
  ancho completo (`263` px ≥ input `242` px), fondo `rgb(255,255,255)` en claro y
  `rgb(30,41,59)` en oscuro (secundario de superficie). Sin texto de estado duplicado
  bajo el selector; el estado lo comunica el propio selector.
- **Interruptores:** grupo horizontal en escritorio junto al selector de ubicación
  (mismo tamaño dentro de `.filtro-grupo-interruptores`); a 375 px se apila en columna
  con dos hijos de 328×44 px y controles de 44×44 px, sin scroll horizontal.
- Capturas: `E-PUL-07-drawer-responsable-movil-claro.png`,
  `E-PUL-07-drawer-responsable-movil-oscuro.png`,
  `E-PUL-07-interruptores-movil-claro.png`.

### E-PUL-08 — Esqueleto único y no-salto de carga

- Se capturó el estado de esqueleto real bloqueando temporalmente la conexión WebSocket
  con un stub de cliente (sin errores de aplicación; los contadores de consola se
  reiniciaron antes de los flujos): DOM `esqueleto-inventario` presente, **0 tarjetas KPI
  reales** y **0 filas de tabla reales**, anuncio sr-only «Cargando el inventario…».
- **Medición esqueleto → datos (Reactivos, 1280×800):**

  | Elemento | Esqueleto (top) | Datos (top) | Diferencia |
  |---|---|---:|---:|
  | Título | 16.0 | 16.0 | 0.0 |
  | Barra de acciones | 54.4 | 54.4 | 0.0 |
  | Fila KPI | 110.4 | 110.4 | 0.0 |
  | Bloque de filtros | 166.4 | 166.4 | 0.0 |
  | Panel de tabla | 331.6 | 331.6 | 0.0 |
  | **Cabecera de tabla** | **340.6** | **340.6** | **0.0** |

- **Historial (Cambio 1):** tras C4 el esqueleto ya no es una lista de cuatro entradas
  con cinco campos, sino el panel de tabla compacta `.esqueleto-panel-tabla` con
  cabecera de **5 bloques** y **6 filas de 5 celdas**, anuncio sr-only «Cargando el
  historial de cambios…» y `min-height: 18rem`; sin estados vacíos durante la carga.
  La rejilla usa `minmax(0, 16fr) minmax(0, 16fr) minmax(0, 12fr) minmax(0, 26fr)
  minmax(0, 30fr)` (unidades `fr` que ya descuentan el `gap` de 0.5rem) para mantener la
  proporción 16/16/12/26/30 sin desbordar.
- **Medición de desplazamiento horizontal durante la carga (Chrome real vía CDP en
  copia aislada):** en `/tmp/opencode/spec005-skel2/app` (lanzado siempre desde el cwd
  de la copia, nunca el workspace real) se forzó temporalmente en las páginas de la
  copia la rama de esqueleto para medir el estado de carga real y se restauraron las
  páginas para medir con datos. Resultados en claro y oscuro (idénticos; se expresa
  `window.innerWidth` / `documentElement.clientWidth` / `documentElement.scrollWidth`):

  | Vista y estado | Viewport | innerWidth | clientWidth | scrollWidth | Diferencia |
  |---|---:|---:|---:|---:|---:|
  | **Historial — esqueleto** | 1280 | 1280 | 1280 | 1280 | **0** |
  | **Historial — esqueleto** | 375 | 375 | 375 | 375 | **0** |
  | Reactivos — esqueleto | 1280 | 1280 | 1280 | 1280 | **0** |
  | Reactivos — esqueleto | 375 | 375 | 360 | 360 | **0** |
  | Biblioteca — esqueleto | 1280 | 1280 | 1280 | 1280 | **0** |
  | Biblioteca — esqueleto | 375 | 375 | 360 | 360 | **0** |
  | Historial — datos | 1280 | 1280 | 1265 | 1265 | **0** |
  | Historial — datos | 375 | 375 | 360 | 360 | **0** |

  La diferencia entre `window.innerWidth` y `clientWidth` (0 o 15 px) es la barra de
  desplazamiento vertical del navegador, no un desborde horizontal; en todos los casos
  `scrollWidth === clientWidth` y `body.scrollWidth === clientWidth`. El esqueleto de
  Reactivos/Biblioteca conserva su rejilla previa (`repeat(auto-fit, minmax(...))` y
  `repeat(5, minmax(0, 1fr))`) y también queda en 0. El estado de esqueleto muestra
  5 bloques de cabecera y 6 filas de 5 celdas; el anuncio sr-only es «Cargando el
  historial de cambios…» y `aria-label` de la tabla es «Historial de cambios» al cargar.
- **Medición esqueleto → datos (Historial, Chrome real vía CDP en copia aislada):** en
  la misma copia aislada, con 30 entradas sintéticas y tras restaurar las páginas:

  | Elemento | Esqueleto 1280 (top) | Datos 1280 (top) | Diferencia | Esqueleto 375 (top) | Datos 375 (top) | Diferencia |
  |---|---:|---:|---:|---:|---:|---:|
  | Barra de acciones | 54.39 | 54.39 | 0.00 | 110.39 | 110.39 | 0.00 |
  | Panel de tabla | 110.39 | 110.39 | 0.00 | 166.39 | 166.39 | 0.00 |
  | **Cabecera de tabla** | **119.39** | **119.39** | **0.00** | **175.39** | **175.39** | **0.00** |
  | Primera fila de datos | 153.78 | 150.45 | 3.33 | 209.78 | 206.45 | 3.33 |

  El esqueleto tiene 5 bloques de cabecera y 6 filas de 5 celdas; con datos hay 25
  filas y la cabecera conserva exactamente la misma posición (`0.00 px` de salto) en
  escritorio y móvil. La diferencia de 3.33 px en la primera fila se conserva declarada
  (no se ajustó la altura de cabecera/fila del esqueleto en esta corrección).
- Captura: `E-PUL-08-esqueleto-reactivos-escritorio-claro.png`.
- **Corrección de seguimiento:** el grid porcentual anterior (`16% 16% 12% 26% 30%` con
  `gap` sin descontar) producía ~7 px de desborde en el esqueleto de Historial; se
  sustituyó por `minmax(0, …fr)`, quedando `scrollWidth === clientWidth` en 1280 y 375
  en ambos modos.

### E-PUL-09 — Ceros transversales y accesibilidad

- Resumen cuantitativo de los cuatro ceros al inicio de este documento (máximo 1
  diálogo visible, 0 textos cortados sin valor accesible, 0 errores/excepciones/4xx-5xx,
  0 scroll horizontal; 12 comprobaciones de vistas + 12 de diálogos abiertos).
- **Scroll horizontal con diálogos abiertos (RNF-3/RNF-10):** nueva medición CDP en la
  copia aislada con los diálogos abiertos a 1280×800 y 375×812; en los 12 casos
  `scrollWidth == clientWidth == window.innerWidth` (0 px de diferencia):
  ficha, formulario de edición, descuento, eliminación (`alertdialog`), formulario de
  creación «+ Nuevo» e importación. Captura móvil:
  `E-PUL-09-dialogos-movil-375.png`.
- **Umbrales de rendimiento (RNF-10) medidos con CDP en copia aislada (WSL2 + Chrome
  headless, no Raspberry Pi):**
  - Primera tabla visible desde la navegación: **139 ms** (umbral < 3000 ms).
  - Cambio de filtro (tecleo → tabla filtrada, incluye debounce): **274 ms**
    (umbral < 500 ms); constante `DEBOUNCE_MS = 250 ms` (≤ 300 ms).
  - Cambio de página (clic «Siguiente» → nueva página visible): **21 ms**
    (umbral < 500 ms).
  - Escritura (clic «Aplicar» en descuento → cierre y fila actualizada): **148 ms**
    (umbral < 500 ms).
- Foco visible en todos los controles con `anillo_foco`; títulos accesibles dinámicos
  de la ficha por modo (detalle = nombre/título del registro; editar = «Editar
  reactivo»/«Editar material»; descontar = «Descontar consumo»); `aria-pressed` en KPI;
  `aria-checked` en interruptores; `role="status"`/`aria-live="polite"` en anuncios de
  esqueleto y resumen. El selector de tema mantiene `font-weight: 600` en activo e
  inactivo (comprobado en DOM: activo `600`, inactivo `600`).
- Se comprobó que el estado de responsable se anuncia mediante el propio selector y que
  los errores de alta conservan `role="alert"`.

### E-PUL-10 — Integridad, datos y dependencias

- **BD real (estado final):** restaurada byte a byte tras la incidencia documentada en
  «Incidencia en la BD real durante C5»; verificada en solo lectura: solo tablas
  heredadas `reactivo` y `material_bibliografico`, 493/79, sin `stock_minimo` ni
  `historial_cambio`/`responsable`, `reactivo` id 163 (`1,3- Propandiol`) con
  `cantidad = NULL`; hash `f4aa23a67f90ea546b0c8a7e8b30a62bcf81f6dae7ff0bd48e1ef9612b4253e9`.
  Al final `data/` del workspace real contiene únicamente `inventario.db` y el Excel
  original, sin `-wal`, `-shm` ni `.temporales/`.
- **Excel original:** SHA-256
  `1618286eff75a6b585524dc86a038c9cb01d154900317fa912dca78cf8f12c39` (sin cambios).
- **Copia aislada:** 493 reactivos/79 bibliografía antes de los flujos; tras los flujos
  de validación 494/80/34 entradas de bitácora/1 responsable (solo en la copia).
- **Dependencias y Docker:** `uv run pytest -q` en verde (**895 pruebas** vigentes
  tras el Cambio 1); sin dependencias nuevas, sin Docker; `rxconfig.py`, `branding.py`
  y `assets/` sin cambios.
- Capturas: **45 PNG** `E-PUL-*` listadas en `specs/005-pulido-interfaz/capturas/`.


## Cambio 1 — verificación

Fecha: 2026-12-31. Alcance: RF-2, RF-3, RF-5, RF-16, RF-18, RF-19, RF-20, RNF-3 y
RNF-10 enmendados por el Cambio 1 (C1–C5).

### Método

- **Copia aislada:** `/tmp/opencode/spec005-c5/app` con el código del Cambio 1 y el
  `data/inventario.db` copiado byte a byte de la BD real (la copia del archivo fue de
  solo lectura); en la copia se ejecutó `db.init_db()` y se insertaron 30 entradas
  sintéticas de bitácora y 1 responsable «Ana Pérez» para verificar tabla compacta,
  paginación y ausentes «—». Durante la inicialización de esa copia se produjo la
  incidencia de la BD real documentada en «Incidencia en la BD real durante C5»,
  restaurada byte a byte; la copia se eliminó al terminar.
- **Aplicación:** `reflex run --env prod --frontend-port 3030 --backend-port 3030` en
  la copia aislada, con `PYTHONPATH` apuntando a la copia. Servidor detenido al final.
- **Navegador y CDP:** Google Chrome **159.0.8154.113** en Windows,
  `--headless=new --remote-debugging-port=9222`, perfil temporal `spec005-c5-chrome`,
  controlado por CDP desde Node v24.15.0 en Windows (`Runtime.evaluate`,
  `Page.captureScreenshot`, `Emulation.setDeviceMetricsOverride`).
- **Viewports y modos:** escritorio **1280×800** y móvil **375×812** (`mobile=false`);
  claro y oscuro mediante los radios del selector de tema, comprobando la clase
  `light`/`dark` en `document.documentElement` y `localStorage["theme"]`.
- **MCP `chrome-devtools`:** no operativo; se usó Chrome real vía CDP, igual que en
  T13 y specs 002–004.

### Defectos detectados y corregidos durante C5

1. **`ancho_minimo` neutralizado por CSS:** las reglas `.rx-dt-tabla th, .rx-dt-tabla td
   { min-width: 0 }` y `.rx-dt-una-linea { min-width: 0 }` tenían mayor especificidad
   que las clases generadas por Reflex y anulaban el `min-width` por columna. Consecuencia
   medida antes de corregir: el badge NFPA (126 px) se recortaba en una celda de 117 px,
   «Estado de préstamo» se cortaba en Biblioteca y a 375 px la tabla se comprimía sin
   scroll interno. Se eliminaron ambas declaraciones de `data_table_shell.py`.
2. **Proporciones de Biblioteca:** 34/22/18/12/14 sumaban 100 % y dejaban al chevron
   solo 3,1 % (30,4 px, por debajo de su mínimo de 2,5 rem), además de cortar «Estado de
   préstamo». Se ajustaron a **32/21/17/11/15** (96 %) para reservar el 4 % del chevron y
   `ancho_minimo="8rem"` en Estado de préstamo; el resto de mínimos se conservó. La prueba
   de columnas de `test_pulido_interfaz.py` se adaptó conservando su nombre.
3. **Verificación posterior:** con ambos cambios, todas las columnas, encabezados y
   badges quedan completos y el panel de tabla adquiere el scroll interno controlado a
   375 px; `uv run pytest -q` en verde con **895 passed**.

### Mediciones de escritorio (1280×800)

- **Reactivos — columnas (tabla de 975 px; panel 991/991, sin scroll interno; página
  1265/1265, diff 0):**

  | Columna | Ancho medido | % real | Proporción orientativa | Mínimo CSS |
  |---|---:|---:|---:|---:|
  | Nombre | 281,5 px | 28,9 % | 32 % | 160 px (10 rem) |
  | Fórmula | 128,4 px | 13,2 % | 14 % | 96 px (6 rem) |
  | Zona y ubicación | 234,7 px | 24,1 % | 26 % | 160 px (10 rem) |
  | Stock | 114,4 px | 11,7 % | 12 % | 104 px (6,5 rem) |
  | NFPA 704 | 176,0 px | 18,1 % | 12 % | 176 px (11 rem) |
  | Chevron | 40,0 px | 4,1 % | 4 % | 40 px (2,5 rem) |

  Las diferencias son consecuencia de `table-layout: auto` respetando `ancho_minimo`:
  NFPA 704 necesita 11 rem (176 px) para que quepan los 4 cuadros de 30 px + huecos +
  padding, y el resto de columnas se reparten el espacio restante sin bajar de su mínimo.
  **Encabezados cortados: 0**; celdas con elipsis y `title`: 15; celdas recortadas sin
  `title`: 0; **badge NFPA** visible completo (126×30 px, cuatro cuadros de 30×30 px,
  todos dentro de la celda) en «2-Propanol»; 24 celdas restantes muestran «—» con nombre
  accesible «NFPA 704 sin datos». Medidas idénticas en claro y oscuro. Capturas:
  `E-PUL-11-reactivos-columnas-escritorio-claro.png`,
  `E-PUL-11-reactivos-columnas-escritorio-oscuro.png`,
  `E-PUL-11-reactivos-nfpa-escritorio-claro.png`.

- **Biblioteca — columnas (tabla 975 px; panel 991/991; página 1265/1265, diff 0):**

  | Columna | Ancho medido | % real | Proporción | Mínimo CSS |
  |---|---:|---:|---:|---:|
  | Título | 311,4 px | 31,9 % | 32 % | 160 px |
  | Autor | 204,5 px | 21,0 % | 21 % | 128 px |
  | Categoría | 165,7 px | 17,0 % | 17 % | 160 px |
  | Código | 107,2 px | 11,0 % | 11 % | 96 px |
  | Estado de préstamo | 146,2 px | 15,0 % | 15 % | 128 px |
  | Chevron | 40,0 px | 4,1 % | 4 % | 40 px |

  **Encabezados cortados: 0** (incluido «Estado de préstamo»); celdas con elipsis y
  `title`: 9; sin `title`: 0; medidas idénticas en claro y oscuro. Captura:
  `E-PUL-11-biblioteca-columnas-escritorio-claro.png`.

- **Historial — tabla compacta (tabla 975 px; panel 991/991; página 1265/1265, diff 0):**
  cabeceras exactas «Fecha y hora», «Responsable», «Acción», «Registro» e «Impacto»
  (156/156/117/253,5/292,5 px = 16/16/12/26/30 %); 25 filas de **32,9 px** de altura
  (sin apilado); elipsis con `title`: 12, sin `title`: 0; «—» en 2 celdas de la página 1
  (3 en la página 2); «Mostrando 1–25 de 30» y «Página 1 de 2»; al pulsar «Siguiente»,
  «Mostrando 26–30 de 30» con 5 filas; sin `ol` ni `.historial-entrada`; elementos con
  `border-left`: 0; filas enfocables/clicables: 0; chevrons/pista: 0. Medidas idénticas
  en claro y oscuro. Capturas:
  `E-PUL-11-historial-tabla-escritorio-claro.png`,
  `E-PUL-11-historial-tabla-escritorio-oscuro.png`.

- **Interruptores (Reactivos):** a 1280 px el grupo es `flex-direction: row`,
  `align-items: center`, `gap` computado **8 px (0,5 rem)**; ambos interruptores miden
  **44×44 px**, misma altura de envoltorio (44 px) y misma línea (`y = 275,6`). Cada
  envoltorio conserva el ancho intrínseco de su etiqueta (`flex: 0 0 auto`, sin
  estirarse).
- **Botón primario «Nuevo»:** en Reactivos y Biblioteca la barra tiene 3 botones
  `.filtro-boton` y **1 solo primario** (`Nuevo`) con fondo de acento (claro
  `rgb(29,78,216)`, oscuro `rgb(96,165,250)`), icono SVG `aria-hidden="true"` y texto
  exacto «Nuevo»; no aparece «+ Nuevo» ni «+ +»; «Importar .xlsx» y «Exportar .xlsx»
  siguen secundarios. En Historial hay **0 primarios**, solo «Exportar .xlsx» secundario
  y ningún botón «Nuevo».

### Mediciones móviles (375×812)

- **Ancho real de viewport:** `clientWidth = 360 px` (375 px menos 15 px de barra de
  desplazamiento vertical); en todos los escenarios `documentElement.scrollWidth ===
  clientWidth` (**diff 0**), sin desplazamiento horizontal de la página.
- **Reactivos:** tabla de 480 px con las columnas prioritarias visibles (Nombre 160,
  Stock 104, NFPA 704 176, chevron 40; Fórmula y Zona ocultas por `rx-dt-opcional`);
  panel `.rx-dt-panel` con `overflow-x: auto`: `clientWidth 326 / scrollWidth 496`,
  diff **170 px**; `scrollLeft` llevado de 0 a **170** y devuelto a 0. **Encabezados
  cortados: 0**; badge NFPA completo (126×30 px, 4 cuadros) dentro de su celda; elipsis
  con `title`: 6, sin `title`: 0. Capturas:
  `E-PUL-12-reactivos-panel-movil-claro.png` (scroll 0) y
  `E-PUL-12-reactivos-panel-scroll-movil-claro.png` (scroll máximo, badge completo).
- **Historial:** tabla de 640 px (mínimos 112/112/96/160/160 px); panel `clientWidth 326
  / scrollWidth 656`, diff **330 px**; **encabezados cortados: 0**; 25 filas de 32,9 px;
  elipsis con `title`: 49, sin `title`: 0; «Mostrando 1–25 de 30»; sin borde izquierdo
  ni pista. Captura: `E-PUL-12-historial-tabla-movil-claro.png`.
- **Interruptores:** a 375 px el grupo pasa a `flex-direction: column` (regla responsive
  de C2), ambos interruptores siguen midiendo **44×44 px** de área táctil, con 8 px de
  separación vertical y sin desbordar el panel (grupo 328 px). Captura:
  `E-PUL-12-reactivos-interruptores-movil-claro.png`.

### Ceros vigentes del Cambio 1

- **0 errores de consola:** `Runtime.consoleAPICalled` error = 0;
  `Runtime.exceptionThrown` = 0; `Log.entryAdded` error = 0;
  `Network.responseReceived` 4xx/5xx = 0 en toda la sesión de verificación.
- **0 desplazamiento horizontal de página (datos y esqueleto):** `scrollWidth ===
  clientWidth` en Reactivos, Biblioteca e Historial, claro/oscuro y 1280/375, tanto con
  los datos cargados (1280: `innerWidth 1280`, `clientWidth = scrollWidth = 1265` por la
  barra vertical de 15 px; 375: `innerWidth 375`, `clientWidth = scrollWidth = 360` por
  la misma barra) como durante el esqueleto (Historial: `1280/1280/1280` y
  `375/375/375`; Reactivos/Biblioteca: `1280/1280/1280` y `375/360/360`). La diferencia
  `innerWidth − clientWidth` es 0 o 15 px de scrollbar vertical, nunca `scrollWidth >
  clientWidth` (el scroll horizontal es interno del panel de tabla en móvil con datos).
- **0 textos cortados:** encabezados de tabla cortados = 0 en todas las vistas y anchos;
  celdas con elipsis sin `title` = 0; los placeholders visibles conservan su texto
  completo.
- **0 diálogos anidados:** `[role="dialog"]`/`[role="alertdialog"]` visibles = 0 en todos
  los escenarios de esta verificación de layout (no se abrieron diálogos; los flujos de
  ficha/edición/descuento/eliminación/importación se validaron en `E-PUL-03`, `E-PUL-06`
  y `E-PUL-09`, sin cambios en este Cambio 1).

### E-PUL-11 — Cambio 1: columnas y tabla compacta en escritorio

Escritorio 1280×800, claro y oscuro: columnas de Reactivos y Biblioteca completas, badge
NFPA de 4 cuadros visible, Historial como tabla compacta de 5 columnas con «—» y rango
exacto, botón «Nuevo» con icono y sin «+ Nuevo». Medidas y ceros en las tablas
anteriores. Capturas: 6 PNG `E-PUL-11-*` (Reactivos claro/oscuro y NFPA, Biblioteca
claro, Historial claro/oscuro).

### E-PUL-12 — Cambio 1: móvil 375 y filtros

Móvil 375×812: Reactivos e Historial con scroll horizontal interno controlado en su
panel y página sin desplazamiento; interruptores apilados y táctiles (44×44 px) con
8 px de separación; sin encabezados ni badge recortados. Capturas: 4 PNG `E-PUL-12-*`
(panel Reactivos en scroll 0 y al máximo, Historial y interruptores).

### Incidencia en la BD real durante C5

- **Causa:** al preparar la copia aislada de C5, la inicialización de la copia
  (`db.init_db()` y siembra sintética) se ejecutó por error desde el **cwd del
  workspace real**; `sys.path[0]` resolvió `inventario_ibe` del workspace e `init_db()`
  abrió en escritura `data/inventario.db`, aplicando la migración (`stock_minimo`,
  `historial_cambio`, `responsable`). Ocurrió en torno a las 19:52 durante la
  preparación de C5; el `mtime` final de `data/inventario.db` quedó en ~19:34 por la
  restauración con `cp -p` desde la copia intacta.
- **Restauración:** inmediata, byte a byte, desde la copia previa intacta
  (`/tmp/opencode/review005b/inventario.db`, idéntica a
  `/tmp/opencode/backup_bd_wal_20261231/inventario.db` antes de la incidencia); se
  eliminaron los archivos `-wal` y `-shm` residuales. Hash verificado:
  `f4aa23a67f90ea546b0c8a7e8b30a62bcf81f6dae7ff0bd48e1ef9612b4253e9`.
- **Verificación final en solo lectura:** solo tablas `reactivo` y
  `material_bibliografico`; 493 reactivos y 79 materiales; `reactivo` sin columna
  `stock_minimo`; sin tablas `historial_cambio`/`responsable`; reactivo id 163
  (`1,3- Propandiol`) con `cantidad = NULL`; Excel intacto con SHA-256
  `1618286eff75a6b585524dc86a038c9cb01d154900317fa912dca78cf8f12c39`.
- **Prevención:** nunca ejecutar `init_db()`/scripts de validación desde el cwd del
  workspace real; lanzar siempre desde la copia aislada con su propio cwd y comprobar
  `inventario_ibe.__file__` y `db.RUTA_BD_POR_DEFECTO` antes de escribir.

### Limitaciones declaradas (Cambio 1)

- La vista móvil es emulación de viewport (`mobile=false`), sin dispositivo táctil real.
- Las mediciones se hicieron en WSL2 + Chrome Windows headless, **no** en la Raspberry
  Pi 4 física.
- La BD de la copia incluye 30 entradas sintéticas de bitácora y 1 responsable; la BD
  real fue restaurada byte a byte tras la incidencia documentada (estado final 493/79,
  sin tablas de gestión, hash `f4aa23a6…`).
- En la página 1 de Reactivos solo un registro («2-Propanol») tiene datos NFPA que
  muestran el badge; se verificó su badge completo y los 24 restantes muestran «—».
- Esta verificación se centró en el layout del Cambio 1; no repitió los flujos de
  diálogo (ficha, edición, descuento, eliminación, importación) ya cubiertos por T13.

## Correcciones posteriores a la revisión (@reviewer)

1. **`aria-label` de la ficha en detalle:** `ficha_titulo_accesible` devuelve ahora el
   nombre/título del registro en modo detalle (`1,3- Propandiol`, `1-Butanol`) y mantiene
   «Editar reactivo»/«Editar material» y «Descontar consumo»; las páginas separan el
   título visible («Detalle del reactivo»/«Detalle del material») de la etiqueta
   accesible. Revalidado con CDP y captura
   `E-PUL-03-ficha-aria-registro-escritorio-claro.png`.
2. **Peso del selector de tema:** `font_weight` fijo en `"600"` para los botones del
   selector; activo e inactivo medidos en DOM con `600`. Prueba añadida en
   `tests/test_pulido_interfaz.py`.
3. **Evidencia RNF-10/RNF-3 ampliada:** 12 comprobaciones de scroll horizontal con
   diálogos abiertos (1280 y 375) y mediciones exactas de rendimiento (139 / 274 / 21 /
   148 ms; debounce 250 ms); resumen en `E-PUL-09`. Se corrigieron además los respaldos
   «Sin dato» fuera de la ficha (descuento → «—»; placeholders de selects →
   «Selecciona una opción»).
