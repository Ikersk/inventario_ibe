# Validación de interfaz con Chrome DevTools — Spec 007 (T10, T13 y E-CAT-17)

Fecha: 2027-01-01 (T10, cierre T13 del cambio visual posterior y verificación E-CAT-17)
Alcance: RF-1 a RF-32; RNF-1 a RNF-10; criterios de finalización 1 a 12 en lo visual.
Claves cubiertas: `E-CAT-01` a `E-CAT-17` (T10: 01–10, historial previo a H4; cambio visual T13: 11–16;
verificación de conservación de pestaña: 17).
Capturas: `specs/007-gestion-catalogos-y-responsables/capturas/` — **74 PNG** con prefijo `E-CAT-*`
(38 de T10 + 35 del cambio visual T13 + 1 de E-CAT-17).

> **Nota histórica:** `E-CAT-01` a `E-CAT-10` documentan la validación de T10 sobre la
> implementación **anterior** al cambio visual H4 (rejilla de 8 paneles simultáneos,
> «Limpiar filtros» visible y deshabilitado en barra, popover de 264 px con botones de texto,
> etc.). Se conservan sin reescribir como registro de T10. El estado **vigente** tras H4 es el
> de `E-CAT-11` a `E-CAT-16`; `E-CAT-17` añade la verificación posterior de conservación de la
> pestaña activa. Donde haya contradicción, prevalece la evidencia vigente.

## Entorno, build y método

- **Copia aislada:** proyecto copiado en `/tmp/opencode/spec007-validation/app` (sin `.git`, `.venv`, `.web`, `data`),
  con el `.venv` del proyecto invocado desde la copia (`PYTHONPATH` apuntando a la copia). La BD de trabajo fue
  `data/.dev/inventario.db` de la copia, creada copiando byte a byte `data/inventario.db` real (solo lectura) y
  migrando únicamente esa copia con `db.init_db()`; la copia partió de **493 reactivos, 79 materiales
  bibliográficos, 0 responsables y 0 entradas de bitácora**. La BD real y el `.xlsx` original no se abrieron en
  escritura en ningún momento.
- **Aplicación:** `reflex run --env prod --single-port --frontend-port 3030 --backend-port 3030` desde la copia,
  con `INVENTARIO_BD` apuntando a la copia aislada (`data/.dev/inventario.db`); build de producción de Reflex
  0.12.0 (Python 3.13.14). El servidor y Chrome se detuvieron al terminar.
- **Navegador y CDP:** el MCP `chrome-devtools` no es operativo en este entorno (documentado en la memoria del
  proyecto para las specs 002–006). Se usó **Google Chrome 159.0.8154.113** real en Windows,
  `--headless=new --remote-debugging-port=9222` con perfil temporal `C:\Windows\Temp\spec007-chrome`,
  controlado por CDP desde **Node v24.15.0** de Windows (`Runtime.evaluate`, `Page.captureScreenshot`,
  `Page.reload`, `Emulation.setDeviceMetricsOverride`, `Input.dispatchMouseEvent`,
  `Input.dispatchKeyEvent`, `Runtime.consoleAPICalled`, `Runtime.exceptionThrown`, `Log.entryAdded`,
  `Network.responseReceived`). No se usó el MCP ni se inventaron observaciones suyas.
- **Viewports:** escritorio **1280×800** y móvil **375×812**, `deviceScaleFactor=1`, `mobile=false`
  (emulación de viewport, sin dispositivo táctil real).
- **Modos:** claro y oscuro reales mediante el botón sol/luna (`#boton-tema-sidebar` / `#boton-tema-drawer`,
  `html.light` / `html.dark`), comprobados en escritorio y móvil.
- **Datos de prueba (solo en la copia):** responsables «Ana Pérez», «Beto» y «Carla» dados de alta por la UI;
  renombrado real de Zona «Nevera» → «Nevera fría» (bajo filtro activo de zona); «Beto» → «Beto Gómez»;
  responsable activo «Ana Pérez» → «Ana Pérez Soto»; eliminación confirmada de «Carla»; eliminación del
  responsable activo en una segunda pestaña para E-CAT-09; estados de error y vacío simulados en la copia
  aislada (detalle en E-CAT-03). El libro original no se tocó.
- **Limitaciones declaradas:** (1) el MCP `chrome-devtools` no está operativo; se usó Chrome real vía CDP;
  (2) la vista móvil es emulación de viewport (`mobile=false`), sin táctil ni dispositivo físico real;
  (3) las mediciones se hicieron en **WSL2 + Chrome Windows headless**, **no** en la Raspberry Pi 4 física;
  (4) la revisión es por mediciones DOM/CSS, comprobaciones de foco/teclado y capturas, no una inspección
  píxel a píxel por una persona; (5) la BD de la copia contiene los valores renombrados y los cambios de los
  flujos de prueba, y fue mutada a propósito para simular error y vacío; (6) las capturas de escritorio
  muestran la página en el punto de vista superior salvo que el flujo hiciera scroll al control.

## Defectos detectados y corregidos durante la validación (T10, estado histórico)

Siguiendo el criterio de corregir lo que fallara en la validación real, se corrigieron dos defectos reales
del diálogo base (afectaban a RF-8, RF-28, RF-30 y RNF-4) en `inventario_ibe/components/dialogo_confirmacion.py`,
sin cambiar la API ni el esquema, y se verificaron de nuevo en Chrome:

1. **El diálogo se cerraba al confirmar antes de mostrar el error de validación.** Al pulsar el botón de
   confirmar dentro de `rx.alert_dialog.action`, Radix cerraba el diálogo aunque el servidor rechazara el
   renombrado (por ejemplo, valor duplicado), perdiéndose el mensaje en español. Se aplicó
   `stop_propagation` al evento de confirmar (`_accion_confirmar`) para que el estado mantenga el diálogo
   abierto con `role="alert"` y lo cierre solo cuando la operación tiene éxito.
2. **El foco no volvía al control que abrió el diálogo.** Al abrirse desde el estado sin `Trigger` de Radix,
   tras cancelar o pulsar Escape el foco quedaba en `BODY` en lugar del botón que abrió el diálogo. Se añadió
   captura del foco en `on_open_auto_focus` y devolución en `on_close_auto_focus` con un script cliente que
   enfoca de nuevo el elemento si sigue en el DOM.
3. **Corrección de revisión (devolución de foco en los diálogos de responsable).** En los diálogos de
   renombrar y eliminar responsable abiertos desde el popover, el botón de acción desaparece al desmontarse
   el popover en el mismo evento que abre el diálogo, por lo que el elemento capturado ya no está en el DOM
   (o es `BODY`). `dialogo_confirmacion` ignora `BODY` como origen y admite un selector `foco_respaldo`;
   `dialogo_renombrar_responsable` y `dialogo_eliminar_responsable` pasan el selector de los chips
   (`#responsable-sidebar-chip`, `#responsable-drawer-chip`) para devolver el foco al chip visible cuando el
   origen ya no existe, sin cambiar el comportamiento de los demás diálogos. Medido de nuevo en Chrome real
   vía CDP sobre copia aislada (detalle en E-CAT-08).

Tras las correcciones, `uv run pytest -q` queda en **1237 passed** (sin pruebas en rojo; cifra
histórica al cierre de T10; la aritmética vigente de la suite está en `E-CAT-16`).

## Registro transversal: los cuatro ceros (T10, estado histórico)

Medido en todas las sesiones de validación de T10 (escritorio/móvil, claro/oscuro, cinco scripts de CDP):

- **0 errores de consola/excepciones/log/red:** `Runtime.consoleAPICalled` tipo error = **0**;
  `Runtime.exceptionThrown` = **0**; `Log.entryAdded` nivel error = **0**; `Network.responseReceived`
  4xx/5xx = **0**.
- **0 desplazamiento horizontal:** `document.documentElement.scrollWidth <= window.innerWidth` en todas las
  vistas y estados medidos: escritorio `1265/1280` con barra de scroll vertical o `1280/1280` con modales;
  móvil `360/375` en vistas normales y `375/375` con diálogo/popover/cajón. Medido en Reactivos, Biblioteca,
  Catálogos, Historial, formulario, diálogos y popover.
- **0 botones «Eliminar» de catálogo:** el escaneo de botones por texto o `aria-label` que contenga
  «Eliminar» en «Catálogos» devuelve **0** en escritorio y móvil y también en el estado vacío.
- **0 diálogos anidados en los flujos nuevos:** máximo observado **1** diálogo/alertdialog visible; el aviso
  de responsable caducado reutiliza el popover del chip, sin apilar modales.

## Evidencias por clave (T10, estado histórico: E-CAT-01 a E-CAT-10)

> **Estado histórico de T10:** las claves `E-CAT-01` a `E-CAT-10` describen la
> implementación **previa al cambio visual H4** (rejilla de 8 paneles simultáneos,
> «Limpiar filtros» visible y deshabilitado en barra, popover de 264 px con botones de
> texto, etc.). Se conservan como historial de T10 sin reescribirlas; la presentación
> vigente (pestañas, popover compacto, «Limpiar filtros» condicionado) está en
> `E-CAT-11` a `E-CAT-16`, y la conservación de la pestaña activa en `E-CAT-17`.

### E-CAT-01 — Base, build de producción y vistas en escritorio/móvil, claro y oscuro

- **Escritorio claro (1280×800):** `h1` «Reactivos y Muestras»; KPI `Total de reactivos 493`,
  `Estantes 198`, `Nevera 263`, `Mesón 3 central 32`; navegación con «Reactivos y Muestras 493»,
  «Biblioteca 79», «Historial de Cambios 0» y «Catálogos» (sin contador); tabla con 25 filas;
  botón «Limpiar filtros de Reactivos» visible y **deshabilitado** (36 px de alto);
  `scrollWidth/innerWidth = 1265/1280`.
- **Escritorio oscuro:** `html.dark`; estilos computados del botón de limpiar: texto `rgb(248, 250, 252)`,
  fondo `rgb(30, 41, 59)`, opacidad `0.45` por estar deshabilitado; sin errores de consola.
- **Móvil (375×812):** barra lateral oculta (`sidebarVisible=false`) y barra superior visible
  (`topbarVisible=true`); mismas KPI; «Limpiar filtros de Reactivos» de **44 px** de alto y deshabilitado;
  `scrollWidth/innerWidth = 360/375`.
- Capturas: `E-CAT-01-reactivos-escritorio-claro.png`, `E-CAT-01-reactivos-escritorio-oscuro.png`,
  `E-CAT-01-reactivos-movil-claro.png`, `E-CAT-01-reactivos-movil-oscuro.png`.

### E-CAT-02 — Sección «Catálogos»: orden fijo, grafía representativa, conteo y ausencia de «Eliminar»

- **Acceso sin responsable activo:** con el chip en «Sin responsable», la sección «Catálogos» abre sin error y
  muestra los 8 paneles. Al pulsar «Renombrar Nevera en Zona» se bloquea la apertura del diálogo y aparece el
  aviso `Selecciona un responsable para realizar cambios.` en el popover (`popover=1`), sin diálogo de
  renombrado (`dialogoRenombrar=false`) y sin modificar datos. Tras dar de alta «Ana Pérez» desde el popover,
  la sección sigue mostrando los mismos 8 catálogos.
- **Orden fijo verificado (idéntico en escritorio y móvil):**
  1. `Zona`, 2. `Ubicación`, 3. `Categoría de reactivos`, 4. `Categoría de material bibliográfico`,
  5. `Recipiente`, 6. `Peligro específico`, 7. `Unidad de cantidad`, 8. `Unidad de concentración`.
- **Grafía representativa y conteo sumado (ejemplos medidos en la copia con el inventario de referencia):**
  Zona 3 valores (`Estantes` 198 registros, `Mesón 3 central` 32, `Nevera` 263); Ubicación 37 valores
  (`Botella, tramo 4, izquierda` 2 registros); Categoría de reactivos 4 valores (`Ácidos` 10);
  Categoría de material bibliográfico 10 valores (`Biología celular` 15); Recipiente 66 valores
  (`Bolsa` «1 registro»); Peligro específico 14 valores (`Altamente tóxico` «1 registro»);
  Unidad de cantidad 4 valores (`g` 62); Unidad de concentración 8 valores (`%` 6).
- **Botones y accesibilidad:** cada fila muestra `Renombrar` con `aria-label` único
  «Renombrar <valor> en <catálogo>» (p. ej. «Renombrar Nevera en Zona», «Renombrar Biología celular en
  Categoría de material bibliográfico»), altura **36 px** en escritorio y **44 px** en móvil; 0 botones
  «Eliminar».
- **Responsive:** desktop `scroll 1265/1280`; móvil `scroll 375/375`; paneles apilados a una columna
  (primer panel 328 px de ancho dentro de 375).
- Capturas: `E-CAT-02-catalogos-escritorio-claro-sin-responsable.png`,
  `E-CAT-02-catalogos-escritorio-claro.png`, `E-CAT-02-catalogos-escritorio-oscuro.png`,
  `E-CAT-02-catalogos-movil-claro.png`, `E-CAT-02-catalogos-movil-oscuro.png`.

### E-CAT-03 — Estados de error con «Reintentar» y vacío por catálogo

- **Error (simulado en la copia aislada):** se renombró la columna `reactivo.observaciones` a
  `observaciones_x` en la BD de la copia (la comprobación de esquema solo verifica tablas y `stock_minimo`,
  por lo que no la “repara” automáticamente) y se recargó la aplicación. «Catálogos» muestra el mensaje en
  español `No se pudieron cargar los catálogos. Inténtalo de nuevo.` con `role="alert"` y el botón
  «Reintentar» (`aria-label="Reintentar carga de los catálogos"`), sin paneles (`paneles=0`) y **sin trazas
  técnicas** (`trazas=false`; sin `Traceback`, `sqlite`, `OperationalError` ni `no such column`).
- **Reintentar:** restaurada la columna en la copia, al pulsar «Reintentar» la sección se recupera en
  **103 ms**, con los 8 paneles, sin error y con `Nevera fría` conservada en Zona.
- **Vacío por catálogo:** vaciados en la copia los campos opcionales de catálogo (`categoria`, `recipiente`,
  `nfpa_especifico`, `concentracion_unidad` en reactivos y `categoria` en Biblioteca) y recargada la vista:
  `Categoría de reactivos`, `Categoría de material bibliográfico`, `Recipiente`, `Peligro específico` y
  `Unidad de concentración` muestran `Sin valores presentes.` con **0 botones** (sin «Renombrar» ni
  «Eliminar»); Zona, Ubicación y Unidad de cantidad mantienen sus valores. Escritorio `1280/1280`; móvil
  `360/375` con 5 estados vacíos y 8 paneles; 0 botones «Eliminar».
- Capturas: `E-CAT-03-error-catalogos-escritorio-claro.png`,
  `E-CAT-03-catalogos-recuperado-escritorio-claro.png`,
  `E-CAT-03-catalogos-vacio-escritorio-claro.png`, `E-CAT-03-catalogos-vacio-movil-claro.png`.

### E-CAT-04 — Diálogo de renombrar catálogo: contenido, cancelar, duplicado y foco

- **Contenido verificado** al pulsar «Renombrar Nevera en Zona»: título/`aria-label` «Renombrar valor de
  catálogo»; detalle `Catálogo: Zona`, `Valor actual: Nevera`, `Registros afectados: 263 registros afectados`;
  campo `Valor nuevo` (`id="renombrado-catalogo-valor-nuevo"`, placeholder «Escribe el valor nuevo»);
  botones «Cancelar» (`aria-label="Cancelar renombrado de catálogo"`) y «Renombrar»
  (`aria-label="Confirmar renombrado de catálogo"`).
- **Foco atrapado y devuelto:** el foco inicial queda dentro del diálogo (botón Cancelar); tras 7 pulsaciones
  de `Tab` y 2 de `Shift+Tab` el `activeElement` permanece siempre dentro del `alertdialog`
  (`focoAtrapado=true`). Al cancelar, el diálogo se cierra sin cambios (Zona conserva 3 valores y el historial
  sigue en 0 entradas) y el foco vuelve exactamente al botón que lo abrió
  (`aria-label="Renombrar Nevera en Zona"`).
- **Error de duplicado:** al escribir «Estantes» y confirmar, el diálogo permanece abierto y anuncia
  `El valor «Estantes» ya existe en el catálogo.` con `role="alert"` (ver «Defectos detectados y corregidos»).
  Cancelado después sin escribir ni generar bitácora.
- **Móvil y modo oscuro:** diálogo de 345 px de ancho dentro de 375 (`left=16, right=361`), botones de
  **44 px** de alto, foco atrapado (`true`) y devolución al botón de origen al cancelar; `scroll 375/375` tras
  cerrar; sin desplazamiento horizontal con el diálogo abierto.
- Capturas: `E-CAT-04-dialogo-renombrar-escritorio-claro.png`,
  `E-CAT-04-dialogo-duplicado-escritorio-claro.png`, `E-CAT-04-dialogo-renombrar-movil-claro.png`,
  `E-CAT-04-dialogo-renombrar-movil-oscuro.png`.

### E-CAT-05 — Renombrado de catálogo: tabla, KPI, selector de ubicación, filtro activo y bitácora

- **Preparación:** en Reactivos se activó el filtro de zona pulsando la tarjeta KPI «Nevera» (KPI activa
  `Nevera 263`, botón «Limpiar filtros» habilitado).
- **Renombrado:** desde «Catálogos» se abrió «Renombrar Nevera en Zona», se escribió `Nevera fría` y se
  confirmó. Medido desde el clic de confirmación hasta que el diálogo se cierra y aparece `Nevera fría` en la
  sección: **219 ms** (build de producción, WSL2 + Chrome Windows, **no** Raspberry Pi 4).
- **Actualización tras el renombrado:**
  - **Catálogos:** Zona pasa a mostrar `Nevera fría` con 263 registros.
  - **Reactivos (KPI):** tarjetas `Total de reactivos 493`, `Estantes 198`, `Mesón 3 central 32`,
    `Nevera fría 263`; la tarjeta activa es `Nevera fría` (`aria-pressed="true"`), es decir, el filtro activo
    apuntó a la grafía nueva.
  - **Tabla:** las filas filtradas muestran `Nevera fría · …` en «Zona y ubicación».
  - **Selector de ubicación:** al abrir `#filtro-ubicacion-reactivos` el listbox contiene el grupo
    `Nevera fría` (sin `Nevera` vieja) y conserva «Todas las ubicaciones» y las ubicaciones agrupadas.
  - **Bitácora:** «Historial de Cambios» muestra exactamente 1 fila: fecha/hora `01/01/2027 01:50:55`,
    responsable `Ana Pérez`, acción `edición de catálogo`, registro `Catálogo: Zona: Nevera` e impacto
    `Valor anterior: «Nevera» · Valor nuevo: «Nevera fría» · 263 reactivos actualizados`; el contador de
    navegación pasa a `Historial de Cambios 1`.
- **Sin conversión de datos:** los conteos globales siguen en 493 y el renombrado solo cambia el campo de
  catálogo; el libro original no se toca.
- Capturas: `E-CAT-05-catalogos-renombrado-escritorio-claro.png`,
  `E-CAT-05-reactivos-renombrado-escritorio-claro.png`,
  `E-CAT-05-selector-ubicaciones-escritorio-claro.png`,
  `E-CAT-05-historial-edicion-catalogo-escritorio-claro.png`.

### E-CAT-06 — Unidades abiertas y «Sin unidad» en el formulario de reactivo

- **Formulario «Nuevo reactivo»:** campos `Unidad` y `Unidad de concentración` son `extensible_select` con
  placeholder/valor `Sin unidad` (36 px en escritorio, **44 px** en móvil) y `aria-label` «Unidad» y
  «Unidad de concentración».
- **Opciones de unidad de cantidad:** `Sin unidad`, `g`, `L`, `mg`, `ml` (las presentes en el inventario,
  sin lista cerrada fija) más `+ Agregar nuevo…`.
- **Opciones de unidad de concentración:** `Sin unidad`, `%`, `M`, `mg/mL`, `mM`, `N`, `Puro`, `X`, `µM`
  más `+ Agregar nuevo…`.
- **Ausencia explícita:** al elegir `Sin unidad` el campo queda con `Sin unidad`; no fuerza valor.
- **Alta abierta:** en unidad de cantidad se agregó `gotas` con «+ Agregar nuevo…» → «Agregar»; el campo
  quedó seleccionado con `gotas` sin guardar el registro (no se escribió en la BD; el conteo sigue en 493).
- **Responsive:** escritorio `scroll 1265/1280`; móvil diálogo de 352,5 px dentro de 375, `scroll 375/375`,
  selects de 44 px; se cerró con «Cerrar formulario» sin guardar.
- Capturas: `E-CAT-06-formulario-unidades-escritorio-claro.png`,
  `E-CAT-06-concentracion-unidad-escritorio-claro.png`,
  `E-CAT-06-unidad-nueva-escritorio-claro.png`,
  `E-CAT-06-formulario-unidades-movil-claro.png`.

### E-CAT-07 — «Limpiar filtros» en barra y estado vacío con nombres accesibles distintos

- **Reactivos:** con el filtro de zona `Nevera fría` y el interruptor «Solo stock bajo» activado, «Limpiar
  filtros» está **habilitado**; al pulsarlo se restablece la sección: tarjeta «Total de reactivos 493»
  activa, búsqueda `""`, «Todas las ubicaciones», «Riesgo alto NFPA 704» apagado, «Solo stock bajo» apagado,
  tabla con 25 filas (página 1) y el botón vuelve a estar deshabilitado.
- **Búsqueda de solo espacios:** `"   "` en `#busqueda-reactivos` no habilita «Limpiar filtros»
  (`disabled=true`), no muestra estado vacío y mantiene 25 filas: no cuenta como filtro activo.
- **Estado sin resultados en Reactivos:** al buscar `zzzz-sin-resultados` aparecen **dos** botones visibles
  con nombres accesibles distintos y únicos: `Limpiar filtros de Reactivos` (barra) y
  `Limpiar filtros del estado vacío de Reactivos` (estado vacío), ambos de 36 px en escritorio y **44 px** en
  móvil. Al pulsar el del estado vacío se limpia la búsqueda, desaparece el estado vacío y el botón de barra
  queda deshabilitado.
- **Biblioteca:** el botón de barra `Limpiar filtros de Biblioteca` arranca deshabilitado (36 px escritorio /
  44 px móvil); con la búsqueda sin resultados aparecen `Limpiar filtros de Biblioteca` y
  `Limpiar filtros del estado vacío de Biblioteca`; tras limpiar, búsqueda `""`, KPI «Total de Biblioteca 79»
  activa, 25 filas y botón deshabilitado. Verificado también en móvil oscuro (scroll `360/375` sin
  resultados).
- Capturas: `E-CAT-07-reactivos-sin-resultados-escritorio-claro.png`,
  `E-CAT-07-biblioteca-sin-resultados-escritorio-claro.png`,
  `E-CAT-07-reactivos-sin-resultados-movil-claro.png`,
  `E-CAT-07-biblioteca-sin-resultados-movil-oscuro.png`, `E-CAT-07-biblioteca-movil-oscuro.png`.

### E-CAT-08 — Popover de responsable: acciones «Renombrar»/«Eliminar» y diálogos

- **Popover:** con «Ana Pérez», «Beto» y «Carla» en la lista compartida, cada fila muestra acciones
  independientes de la selección con nombres accesibles `Renombrar responsable <nombre>` y
  `Eliminar responsable <nombre>` (p. ej. `Renombrar responsable Ana Pérez`,
  `Eliminar responsable Beto`). En escritorio miden 36 px de alto; en móvil **44 px** dentro de un popover de
  264 px de ancho (`left=12, right=276`, `top=427, bottom=714`) completamente dentro del viewport de 375×812
  y del cajón; `scroll 375/375`.
- **Renombrar responsable:** el diálogo muestra título «Renombrar responsable», `Nombre actual: Beto`,
  campo precargado `Beto` (`id="renombrar-responsable-nombre-nuevo"`), botones «Cancelar» y «Guardar»
  (`aria-label="Guardar nombre del responsable"`). Con el duplicado «Ana Pérez» permanece abierto y anuncia
  `Ya existe un responsable con ese nombre.` (`role="alert"`). Con «Beto Gómez» guarda en **141 ms**, cierra
  el diálogo, actualiza la lista y las acciones a `Renombrar responsable Beto Gómez` / `Eliminar responsable
  Beto Gómez`, mantiene activo a «Ana Pérez» y no genera entrada en la bitácora.
- **Renombrar el responsable activo:** «Ana Pérez» → «Ana Pérez Soto» actualiza el chip
  (`A Ana Pérez Soto`), su `aria-label` («Responsable activo: Ana Pérez Soto») y
  `localStorage.responsable_activo = "Ana Pérez Soto"`; la entrada histórica de la bitácora conserva
  `Ana Pérez` y el contador sigue en 1 (no se reescribe la bitácora ni se genera entrada).
- **Eliminar responsable:** el diálogo de «Carla» (no activa, sin entradas) muestra
  `¿Eliminar al responsable «Carla»?`; al cancelar la lista no cambia y al confirmar se elimina en **143 ms**,
  la lista queda sin «Carla» y la bitácora sigue con 1 entrada. El diálogo de la responsable activa «Ana
  Pérez» advierte `Es el responsable activo de esta sesión: tras eliminarlo, las escrituras quedarán
  bloqueadas hasta elegir otro responsable.` y `Tiene 1 entrada en la bitácora que conservará su nombre; el
  historial no se modifica.`; al cancelar, el chip y `localStorage` conservan «Ana Pérez».
- **Foco y teclado:** ambos diálogos son `alertdialog` y devuelven el foco al chip del responsable cuando el
  botón del popover que los abrió ya no existe en el DOM. Medición real repetida en esta corrección con
  Chrome 159 headless en Windows vía CDP sobre copia aislada (`C:\Windows\Temp\spec007-focus-chrome2`),
  servidor WSL en `localhost:3030`, responsable activo «Ana Pérez»:
  - **Escritorio 1280×800:** al abrir, el foco inicial queda dentro del diálogo (`BUTTON` «Cancelar
    renombrar de responsable» / «Cancelar eliminación del responsable»). Tras cancelar el renombrado de
    «Beto», el `document.activeElement` es `BUTTON#responsable-sidebar-chip`
    (`aria-label="Responsable activo: Ana Pérez"`, `esBody=false`); tras cancelar la eliminación de «Beto»,
    el mismo `BUTTON#responsable-sidebar-chip`; tras cerrar la eliminación con `Escape`, el mismo
    `BUTTON#responsable-sidebar-chip`.
  - **Móvil 375×812:** tras cancelar el renombrado de «Beto» y tras cancelar la eliminación de «Beto», el
    `document.activeElement` es `BUTTON#responsable-drawer-chip`
    (`aria-label="Responsable activo: Ana Pérez"`, `esBody=false`), con el cajón lateral abierto.
  - No se añadieron capturas nuevas porque la medición es de `document.activeElement` y no aporta una
    diferencia visual; las capturas existentes de E-CAT-08 se conservan sin cambios.
- Capturas: `E-CAT-08-popover-responsable-escritorio-claro.png`,
  `E-CAT-08-dialogo-renombrar-responsable-duplicado-escritorio-claro.png`,
  `E-CAT-08-dialogo-eliminar-responsable-escritorio-claro.png`,
  `E-CAT-08-dialogo-eliminar-responsable-activo-escritorio-claro.png`,
  `E-CAT-08-popover-responsable-movil-claro.png`,
  `E-CAT-08-popover-responsable-movil-oscuro.png`.

### E-CAT-09 — Responsable activo caducado en otra sesión: limpieza y bloqueo de escritura

- **Preparación:** sesión A (pestaña 1, escritorio) con el responsable activo «Ana Pérez Soto».
- **Otra sesión (pestaña 2):** se abrió una segunda pestaña con la misma aplicación, se pulsó «Eliminar
  responsable Ana Pérez Soto» y se confirmó en el diálogo (que advirtió que era el responsable activo). En la
  pestaña 2 el chip queda en «Sin responsable» y `localStorage.responsable_activo = ""`.
- **Sesión A antes de escribir:** conserva en pantalla «Ana Pérez Soto» (estado de la sesión abierta).
- **Intento de escritura en A:** al pulsar «Nuevo» (Reactivos), la comprobación de vigencia de RF-29 detecta
  que el responsable ya no existe: no abre el formulario (`formulario=false`), limpia el responsable activo
  y el recordado (chip «Sin responsable», `aria-label="Responsable activo: Sin responsable"`,
  `localStorage.responsable_activo=""`), abre el popover con el aviso `Selecciona un responsable para
  realizar cambios.` y actualiza la lista de responsables del popover a `["Sin responsable", "Beto Gómez"]`
  (sin «Ana Pérez Soto»). No se escribió ni se generó bitácora: la copia mantiene 493 reactivos, 79
  materiales, 1 entrada de historial (`Historial de Cambios 1`), 1 responsable («Beto Gómez») y el último
  registro de bitácora sigue siendo la edición de catálogo de «Ana Pérez».
- **Recarga posterior:** al recargar la sesión A, el chip queda en «Sin responsable», sin error visible
  (`avisoVisible=false`), sin diálogos y con `localStorage` vacío; `scroll 1265/1280`.
- Capturas: `E-CAT-09-responsable-caducado-escritorio-claro.png`,
  `E-CAT-09-reload-sin-error-escritorio-claro.png`.

### E-CAT-10 — Accesibilidad, contraste, RNF-10, RNF-2, integridad y limpieza

- **Contraste AA medido en Catálogos** (colores computados reales de los tokens en Chrome, WCAG 2.1):
  - Claro: botón «Renombrar» texto/fondo **17,06:1**; conteo sobre panel **7,24:1**; borde del panel sobre
    fondo **3,35:1**; texto del vacío sobre su fondo **15,87:1**.
  - Oscuro: botón «Renombrar» **13,98:1**; conteo **9,85:1**; borde del panel **4,22:1**; texto del vacío
    **16,33:1**. Todos por encima de 4,5:1 en texto y 3:1 en componentes/bordes.
  - `focus-visible` con teclado en un botón «Renombrar» (modo oscuro): `outline: 2px solid rgb(119, 149, 184)`,
    `outline-offset: 2px` (token `--tema-anillo-foco`). Cubierto también por la suite
    (`test_pulido_interfaz.py`, `test_tema_contraste.py`).
- **Accesibilidad verificada:** diálogos con `role="alertdialog"`, `aria-modal="true"`, `aria-label` en
  español, foco inicial dentro, foco atrapado con `Tab`/`Shift+Tab` y devolución al control de origen
  (escritorio y móvil); errores con `role="alert"`; controles con `aria-label` único y en español; estados
  vacíos y de error con texto en español; botones táctiles nuevos de **44 px** en móvil; operación completa
  con teclado comprobada en diálogos y popover.
- **RNF-10 (sin datos sensibles):** no se añadió autenticación, contraseñas, roles ni tokens; el responsable
  activo sigue siendo un nombre declarativo; la bitácora y la BD no guardan datos sensibles nuevos
  (`test_sin_datos_sensibles_en_archivos_nuevos` y `test_sin_campos_sensibles_en_modelos_ni_estado` en
  verde); sin datos sensibles en capturas ni evidencia.
- **RNF-2 (rendimiento medido en el entorno disponible, build de producción, NO Raspberry Pi 4):**

  | Operación | Medición |
  |---|---|
  | Renombrar valor de catálogo (confirmar → actualizado en UI) | **219 ms** |
  | Renombrar responsable (Guardar → lista/chip actualizados) | **141 ms** |
  | Eliminar responsable (confirmar → lista actualizada) | **143 ms** |
  | Reintentar carga de «Catálogos» tras error | **103 ms** |
  | Abrir sección «Catálogos» desde Reactivos (escritorio) | **11 ms** |
  | Abrir «Catálogos» en móvil (incluye abrir/navegar con cajón) | **436 ms**; luego **63 ms** en oscuro |

  Todas las escrituras quedan por debajo de 500 ms y la sección por debajo de 3 s en este entorno equivalente
  (WSL2 + Chrome Windows headless); no es una medición en la Raspberry Pi 4 física. Memoria del servidor de
  la copia (prod) al final de la validación: `VmRSS ≈ 129–132 MB` (`VmHWM ≈ 129–133 MB`), muy por debajo de
  los 2 GB del equipo destino.
- **Integridad real (solo lectura, intacta al cierre de la validación):** `data/inventario.db` SHA-256
  `f4aa23a67f90ea546b0c8a7e8b30a62bcf81f6dae7ff0bd48e1ef9612b4253e9` (493 reactivos y 79 materiales, sin
  tocar); `data/inventario lab biofisica ibe.xlsx` SHA-256
  `1618286eff75a6b585524dc86a038c9cb01d154900317fa912dca78cf8f12c39`; `pyproject.toml` SHA-256
  `7e61f1a5b82b8a0aaf8f20801d54d1fb712d432e05702947634cb076da1149c8` (sin dependencias nuevas);
  `models.py`/`db.py` sin cambios de esquema.
- **Suite:** `uv run pytest -q` → **1237 passed** tras la corrección de revisión (cifra histórica
  al cierre de T10; la aritmética vigente está en `E-CAT-16`; incluye la matriz de
  trazabilidad 007 y la comprobación de esta evidencia `E-CAT-*` con sus capturas).

## Cambio visual posterior (T13)

### Entorno, build y método de esta validación

- **Copia aislada:** proyecto copiado a `/tmp/opencode/spec007-t13/app` (sin `.git`, `.venv`, `.web`, `data`),
  con la BD de trabajo en `data/.dev/inventario.db` de la copia: copiada byte a byte de `data/inventario.db`
  (solo lectura) y migrada únicamente esa copia con `db.init_db()`. La copia partió de **493 reactivos,
  79 materiales, 0 responsables y 0 bitácora**. La BD real y el `.xlsx` original no se abrieron en escritura.
- **Aplicación:** `reflex run --env prod --single-port --frontend-port 3030 --backend-port 3030` desde la
  copia aislada con `INVENTARIO_BD` apuntando a su `data/.dev/inventario.db` y `PYTHONPATH` a la copia;
  build de producción de Reflex 0.12.0 (Python 3.13.14). El servidor y Chrome se detuvieron al terminar.
- **Navegador y CDP:** el MCP `chrome-devtools` sigue sin ser operativo en este entorno; se usó **Google
  Chrome 159.0.8154.113** real en Windows, `--headless=new --remote-debugging-port=9222` con perfil temporal
  `C:\Windows\Temp\spec007-t13-chrome`, controlado por CDP desde **Node v24.15.0** de Windows con clics y
  teclado reales (`Input.dispatchMouseEvent`, `Input.dispatchKeyEvent`, `Input.insertText`), evaluación DOM/CSS
  (`Runtime.evaluate`), capturas (`Page.captureScreenshot`), árbol de accesibilidad (`Accessibility.getPartialAXTree`),
  emulación de viewport y escucha de `Runtime.consoleAPICalled`, `Runtime.exceptionThrown`,
  `Log.entryAdded` y `Network.responseReceived`. No se usó el MCP ni se inventaron observaciones suyas.
- **Viewports y modos:** escritorio **1280×800** y móvil **375×812**, `deviceScaleFactor=1`, `mobile=false`
  (emulación de viewport, sin dispositivo táctil real); claro y oscuro reales con el botón sol/luna
  (`html.light` / `html.dark`), comprobados en escritorio y móvil.
- **Datos de prueba (solo en la copia):** responsables «Ana Pérez», «Beto» y «Carla» dados de alta por la UI
  (el alta cierra el popover y activa el nuevo responsable; se seleccionó «Ana Pérez»); para los estados vacío
  y de error de «Catálogos» se vació temporalmente `reactivo.concentracion_unidad` y se renombró temporalmente
  la columna `reactivo.observaciones` en la copia, restaurando ambos después. El libro original no se tocó.
- **Limitaciones declaradas:** (1) el MCP `chrome-devtools` no está operativo; se usó Chrome real vía CDP;
  (2) la vista móvil es emulación `mobile=false`, sin táctil ni dispositivo físico real; (3) las mediciones se
  hicieron en **WSL2 + Chrome Windows headless**, **no** en la Raspberry Pi 4 física; (4) la revisión es por
  mediciones DOM/CSS, accesibilidad, foco/teclado y capturas, no una inspección píxel a píxel por una persona;
  (5) el esqueleto de «Catálogos» se observó en una copia aislada de validación con la sección inicial
  «Catálogos» y un retraso artificial de 4 s con `await asyncio.sleep` en `cargar_inventario` (el resto del
  código y los estilos son los de la aplicación; el retraso solo permite fotografiar el estado transitorio,
  que en la app real dura pocos milisegundos porque los catálogos derivan de datos ya cargados al iniciar);
  (6) la copia contiene los responsables y los cambios de los flujos de prueba.

### E-CAT-11 — «Catálogos» con 8 pestañas, filas compactas y estados vacío/error

- **Ocho pestañas en orden fijo** (idéntico en escritorio y móvil, claro y oscuro, verificado también recorriendo
  las 8 con clic real): (1) `Zona`, (2) `Ubicación`, (3) `Categoría de reactivos`,
  (4) `Categoría de material bibliográfico`, (5) `Recipiente`, (6) `Peligro específico`,
  (7) `Unidad de cantidad`, (8) `Unidad de concentración`. Contenedor `role="tablist"` con
  `aria-label="Catálogos"`; cada pestaña `role="tab"`, `aria-selected`, `aria-controls`, `data-state`; árbol de
  accesibilidad de la primera pestaña: `role=tab`, `name="Zona"`, `selected=true`,
  `controls="radix-…-content-zona"`.
- **Pestaña activa y panel único:** «Zona» activa por defecto (`aria-selected="true"`, `data-state="active"`);
  solo **1** `.catalogo-panel` visible (los otros 7 tienen `hidden` y `display: none`). Al cambiar de pestaña
  se muestra exclusivamente el panel activo y se actualizan título, valores, conteos y acciones:
  - Zona: 3 filas (`Estantes` 198 registros, `Mesón 3 central` 32, `Nevera` 263).
  - Ubicación: 37 filas (`Botella, tramo 4, izquierda` 2 registros; `Cesta gris en la nevera tramo 2` 1).
  - Categoría de reactivos: 4 filas (`Ácidos` 10); Categoría de material bibliográfico: 10 (`Biología celular` 15).
  - Recipiente: 66 (`Bolsa` 1, `Botella` 44); Peligro específico: 14 (`Altamente tóxico` 1).
  - Unidad de cantidad: 4 (`g` 62, `L` 8); Unidad de concentración: 8 (`%` 6, `M` 6).
- **Teclado y foco visible:** con foco en «Ubicación», `ArrowRight` cambia a «Categoría de reactivos» (panel y
  `aria-selected` actualizados), `Home` vuelve a «Zona» y `ArrowRight` a «Ubicación». `:focus-visible` real:
  `outline: 2px solid rgb(29, 78, 137)`, `outline-offset: 2px` en claro y `rgb(119, 149, 184)` en oscuro, tanto
  en pestañas como en el botón «Renombrar».
- **Filas compactas horizontales:** `.catalogo-fila` con `flex-wrap: nowrap`, `flex-direction: row`,
  `justify-content: space-between`; hijos valor (`flex: 1 1 0`), conteo y botón «Renombrar» (`flex: 0 0 auto`)
  con centros verticales idénticos (diferencia 0 px: `237,6` escritorio, `513,6` móvil), botón a la derecha;
  altura de fila **53 px** escritorio (botón **36 px**) y **61 px** móvil (botón **44 px**); 0 botones «Eliminar»
  en los 8 catálogos y en el estado vacío. Cada botón tiene `aria-label` único
  «Renombrar <valor> en <catálogo>» (p. ej. `Renombrar Mesón 3 central en Zona`).
- **Sin desbordamiento horizontal:** escritorio `1280/1280` o `1265/1280`; móvil `375/375` en todas las pestañas
  y estados.
- **Estado vacío (copia aislada sin `concentracion_unidad`):** la pestaña «Unidad de concentración» muestra
  `Sin valores presentes.` (`catalogo-vacio`), 0 filas, 0 botones «Renombrar» y 0 «Eliminar»; escritorio
  `1280/1280` y móvil `375/375`.
- **Error y «Reintentar» (columna `observaciones` renombrada en la copia):** mensaje en español
  `No se pudieron cargar los catálogos. Inténtalo de nuevo.` con `role="alert"`, botón «Reintentar»
  (`aria-label="Reintentar carga de los catálogos"`), 0 pestañas/paneles y **sin trazas técnicas** en escritorio
  y móvil (`1280/1280`, `375/375`). Restaurada la columna, al pulsar «Reintentar» las 8 pestañas reaparecen en
  **84,8 ms** (medido con `MutationObserver` + `performance.now()`), con «Zona» activa y 3 filas; 0 errores.
- Capturas: `E-CAT-11-catalogos-pestanas-escritorio-claro.png`,
  `E-CAT-11-catalogos-pestanas-escritorio-oscuro.png`,
  `E-CAT-11-catalogos-pestana-ubicacion-escritorio-claro.png`,
  `E-CAT-11-catalogos-pestanas-movil-claro.png`, `E-CAT-11-catalogos-pestanas-movil-oscuro.png`,
  `E-CAT-11-catalogos-pestana-vacia-escritorio-claro.png`,
  `E-CAT-11-catalogos-pestana-vacia-movil-claro.png`,
  `E-CAT-11-catalogos-error-escritorio-claro.png`, `E-CAT-11-catalogos-error-movil-claro.png`,
  `E-CAT-11-catalogos-recuperado-escritorio-claro.png`.

### E-CAT-12 — Esqueleto de «Catálogos» sin salto perceptible

- **Método:** en la copia aislada de validación se arrancó con «Catálogos» como sección inicial y un retraso
  artificial de 4 s (`await asyncio.sleep(4)` en `cargar_inventario`, solo en la copia, para no bloquear el bucle
  de eventos y poder fotografiar el estado transitorio; el código de la app no se cambió para esto). Se midió el
  esqueleto con `Cargando los catálogos…` (`role="status"`, `aria-live="polite"`) y la vista real tras la carga,
  en escritorio 1280×800 y móvil 375×812, claro y oscuro.
- **Defecto real detectado y corregido durante la validación:** en la primera medición el esqueleto tenía las
  barras de pestaña a 36 px (frente a 40 px reales en escritorio) y anchos aproximados que en móvil envolvían en
  **5 filas** frente a **6 reales** (salto de **52 px** del panel) y **8 px** en escritorio; el título del panel
  carecía del `padding-bottom` + borde inferior reales y el `min-height` forzaba 224 px frente a 220,2 px. Se
  corrigió en `inventario_ibe/components/esqueleto.py` (solo presentación: anchos de pestaña equivalentes a las
  etiquetas reales, altura 40 px escritorio / 44 px móvil, cabecera del panel con relleno y borde, sin
  `min-height` artificial) y se añadió comprobación en `tests/test_pulido_interfaz.py`.
- **Medición final (diferencia esqueleto → vista real):**

  | Caso | Título (top) | Barra de pestañas (top / alto) | Envoltura | Panel (top / alto) | Fila (alto) |
  |---|---|---|---|---|---|
  | 1280 claro | 16→16 (0) | 54,4→54,4 (0) / 97→97 (0) | 2 filas→2 | 163,4→163,4 (0) / 220→220,2 (+0,2) | 53→53 (0) |
  | 1280 oscuro | 16→16 (0) | 54,4→54,4 (0) / 97→97 (0) | 2→2 | 163,4→163,4 (0) / 220→220,2 (+0,2) | 53→53 (0) |
  | 375 claro | 72→72 (0) | 110,4→110,4 (0) / 313→313 (0) | 6→6 | 435,4→435,4 (0) / 244→244,2 (+0,2) | 61→61 (0) |
  | 375 oscuro | 72→72 (0) | 110,4→110,4 (0) / 313→313 (0) | 6→6 | 435,4→435,4 (0) / 244→244,2 (+0,2) | 61→61 (0) |

  Sin salto visible (0 px en título, barra, panel y filas; +0,2 px en alto de panel), 8 bloques de pestaña y 3
  filas reservadas, `scrollWidth/innerWidth` 1280/1280 y 375/375, 0 errores de consola/red.
- Capturas: `E-CAT-12-esqueleto-catalogos-escritorio-claro.png`,
  `E-CAT-12-esqueleto-catalogos-escritorio-oscuro.png`, `E-CAT-12-esqueleto-catalogos-movil-claro.png`,
  `E-CAT-12-esqueleto-catalogos-movil-oscuro.png`.

### E-CAT-13 — Popover de responsable: 260 px, fila compacta, alta apilada y teclado

- **Ancho y apertura:** `.perfil-responsable-popover` mide **320 px** de ancho (mínimo CSS computado
  **260 px**) en escritorio y móvil. Escritorio 1280×800: `left=16`, `right=336`, `top=414`, `bottom=713`,
  alineado con el chip (`x=16`) y 8 px por encima (`chip top=721`), sin recortes. Móvil 375×812: `left=12`,
  `right=332`, `top=375`, `bottom=714`, **dentro del viewport** (`375×812`), sin recorte ni desplazamiento
  horizontal (`scroll 375/375`), **solapando el borde del cajón** (`288×812`; `right=332 > 288`: el popover
  queda por encima del ancho del cajón abierto y no se recorta dentro de él).
- **Fila compacta:** 3 filas de responsable (`Ana Pérez`, `Beto`, `Carla`) más «Sin responsable». Cada
  `.perfil-responsable-fila` es `flex-wrap: nowrap`; el nombre (botón de selección) queda a la izquierda y las
  dos acciones de icono («Renombrar» lápiz y «Eliminar» papelera) a la derecha **en la misma línea** (centros
  verticales idénticos: `493/537/581` escritorio, `466/518/570` móvil), sin botones grandes apilados. Acciones
  con `aria-label` y `title` únicos por responsable (p. ej. `Renombrar responsable Ana Pérez`,
  `Eliminar responsable Beto`), icono `aria-hidden="true"`; tamaño **32×32** escritorio y **44×44** móvil;
  contraste de acción «Renombrar» **7,24:1** claro / **9,85:1** oscuro y «Eliminar» **9,58:1** claro /
  **11,98:1** oscuro sobre el fondo del popover; foco visible real `2px solid rgb(29, 78, 137)` en claro.
- **Alta apilada sin placeholder cortado:** `.perfil-responsable-alta` en `flex-direction: column`,
  `align-items: stretch`; campo y botón «Agregar» a ancho completo (286 px cada uno; input interior 268 px) y
  botón debajo (escritorio input top 617 / botón top 660; móvil 602 / 653). Texto medido del placeholder
  `Nombre del responsable` con `canvas.measureText`: **162,2 px** frente a 268 px disponibles → completo, sin
  corte; altura 36 px escritorio (contenedor) y 44 px móvil.
- **Teclado y foco:** foco en `#responsable-sidebar-chip` + `Enter` abre el popover manteniendo el foco en el
  chip; foco en la acción `Renombrar responsable Beto` + `Enter` abre `alertdialog` «Renombrar responsable»
  (`Nombre actual: Beto`, foco inicial en «Cancelar renombrado de responsable»); `Escape` cierra y devuelve el
  foco a `#responsable-sidebar-chip` (`aria-label="Responsable activo: Ana Pérez"`, no `BODY`). Igual con
  `Eliminar responsable Carla` + `Escape`. 0 errores.
- Capturas: `E-CAT-13-popover-responsable-escritorio-claro.png`,
  `E-CAT-13-popover-responsable-escritorio-oscuro.png`, `E-CAT-13-popover-responsable-movil-claro.png`,
  `E-CAT-13-popover-responsable-movil-oscuro.png`.

### E-CAT-14 — «Limpiar filtros» solo con filtros activos, sin línea vacía

- **Reactivos sin filtros (escritorio claro):** **0** botones con `aria-label` que empiece por «Limpiar filtros»;
  el panel de filtros tiene **2** hijos visibles (búsqueda y fila ubicación/interruptores) y no reserva tercera
  línea; `scroll 1265/1280`.
- **Búsqueda:** `Nevera` (sin resultados en la copia) muestra dos acciones con nombres accesibles distintos:
  barra `Limpiar filtros de Reactivos` y estado vacío `Limpiar filtros del estado vacío de Reactivos` (ambas
  36 px escritorio / **44 px** móvil); al pulsar la de barra la búsqueda vuelve a `""` y desaparecen las dos.
- **Zona:** activar la tarjeta «Nevera» (263) muestra **solo** el botón de barra `Limpiar filtros de Reactivos`
  (1 botón, 36 px); al limpiarlo, la tarjeta activa vuelve a «Total de reactivos» (493), búsqueda `""`,
  interruptores apagados y el botón desaparece.
- **Ubicación:** en `#filtro-ubicacion-reactivos` se eligió `Estante A, puerta derecha, repisa superior`; se
  activó la tarjeta «Estantes» (198) y apareció el botón de barra; al limpiar vuelve «Todas las ubicaciones» y
  «Total de reactivos», y desaparece.
- **Interruptor:** «Solo stock bajo» activado (`aria-checked="true"`) muestra la acción; al limpiar queda
  `aria-checked="false"` y sin botón.
- **Estado vacío:** búsqueda `zzzz-sin-resultados` en Reactivos muestra exactamente 2 botones visibles con
  nombres accesibles únicos (`Limpiar filtros de Reactivos` y
  `Limpiar filtros del estado vacío de Reactivos`), ambos 36 px escritorio / 44 px móvil; al pulsar la del
  estado vacío se limpia la búsqueda, desaparece el vacío y no queda ningún botón. En Biblioteca, sin filtros
  no hay botón; con `zzzz-sin-resultados` aparecen `Limpiar filtros de Biblioteca` y
  `Limpiar filtros del estado vacío de Biblioteca` (36 px escritorio / 44 px móvil); al limpiar, búsqueda `""`,
  «Total de Biblioteca» (79) activa y botón ausente.
- **Modos y responsive:** oscuro escritorio con filtro (36 px) y móvil claro con búsqueda y vacío (44 px) y móvil
  oscuro en Biblioteca (44 px); `scroll 1280/1280`, `1265/1280`, `375/360` o `375/375`, siempre
  `scrollWidth <= innerWidth`; 0 errores.
- Capturas: `E-CAT-14-reactivos-sin-filtros-escritorio-claro.png`,
  `E-CAT-14-reactivos-con-filtros-escritorio-claro.png`,
  `E-CAT-14-reactivos-estado-vacio-escritorio-claro.png`,
  `E-CAT-14-biblioteca-sin-filtros-escritorio-claro.png`,
  `E-CAT-14-biblioteca-estado-vacio-escritorio-claro.png`,
  `E-CAT-14-reactivos-con-filtros-escritorio-oscuro.png`,
  `E-CAT-14-reactivos-sin-filtros-movil-claro.png`,
  `E-CAT-14-reactivos-con-filtros-movil-claro.png`,
  `E-CAT-14-reactivos-estado-vacio-movil-claro.png`,
  `E-CAT-14-biblioteca-estado-vacio-movil-oscuro.png`.

### E-CAT-15 — Estado activo del sidebar/drawer homogéneo en claro y oscuro

- **Escritorio claro (1280):** recorridas las cuatro secciones, los cuatro botones usan la misma clase
  `layout-boton-seccion` y comparten exactamente el mismo estilo activo computado (1 estilo único para los 4):
  fondo `rgb(221, 228, 237)`, texto `rgb(28, 74, 130)`, borde `rgb(29, 78, 137)` de 1 px, radio 6 px, peso 500,
  sombra `none`; solo la sección activa tiene `aria-current="page"` (las demás `"false"`). Contraste AA del
  activo: texto/fondo **6,97:1**, borde/fondo **6,55:1**, borde sobre superficie de la barra **8,02:1**.
- **Escritorio oscuro (1280):** mismo resultado para las 4 secciones (1 estilo único): fondo
  `rgb(51, 65, 85)`, texto `rgb(248, 250, 252)`, borde `rgb(119, 149, 184)` de 1 px, radio 6 px, peso 500,
  sombra `none`; `aria-current="page"` en la activa. Contraste: texto/fondo **9,90:1**, borde/fondo **3,34:1**,
  borde sobre superficie de la barra **4,72:1** (AA ≥ 4,5 texto y ≥ 3 componentes).
- **Móvil (375):** en el cajón, «Catálogos» activo y «Reactivos y Muestras» activo reproducen exactamente los
  mismos estilos que el sidebar de escritorio en su modo (comprobada igualdad campo a campo), con altura 44 px y
  `aria-current="page"`; cajón `288×812` dentro de 375, `scroll 375/375`; 0 errores.
- Capturas: `E-CAT-15-sidebar-reactivos-activo-escritorio-claro.png`,
  `E-CAT-15-sidebar-catalogos-activo-escritorio-claro.png`,
  `E-CAT-15-sidebar-reactivos-activo-escritorio-oscuro.png`,
  `E-CAT-15-sidebar-catalogos-activo-escritorio-oscuro.png`,
  `E-CAT-15-drawer-reactivos-activo-movil-claro.png`,
  `E-CAT-15-drawer-catalogos-activo-movil-claro.png`,
  `E-CAT-15-drawer-catalogos-activo-movil-oscuro.png`.

### E-CAT-16 — Transversal del cambio visual: ceros, contraste, integridad y limpieza

- **Los cuatro ceros (todas las sesiones CDP del cambio visual, 10 scripts):** `Runtime.consoleAPICalled` tipo
  error = **0**; `Runtime.exceptionThrown` = **0**; `Log.entryAdded` nivel error = **0**;
  `Network.responseReceived` 4xx/5xx = **0**. `document.documentElement.scrollWidth <= window.innerWidth` en
  todos los estados medidos: escritorio `1265/1280` o `1280/1280`, móvil `360/375` o `375/375` (incluidos
  pestañas, vacío, error, popover, cajón y filtros).
- **Contraste AA medido en Chrome (WCAG 2.1 con colores computados reales):**
  - Claro: pestaña activa texto/fondo **6,97:1** y borde/fondo **6,55:1**; pestaña inactiva/valor/botón
    «Renombrar» texto sobre panel **17,06:1**; conteo **7,24:1**; borde de «Renombrar» **3,35:1**; anillo de
    foco sobre panel **8,02:1**; sidebar activo **6,97 / 6,55 / 8,02**; popover texto/fondo **17,06:1**.
  - Oscuro: pestaña activa texto/fondo **9,90:1** y borde/fondo **3,34:1**; pestaña inactiva/valor/botón
    **13,98:1**; conteo **9,85:1**; borde de «Renombrar» **4,22:1**; anillo de foco **4,72:1**; sidebar activo
    **9,90 / 3,34 / 4,72**; popover texto/fondo **13,98:1**. Todos los pares de texto ≥ 4,5:1 y los de
    componentes/bordes/foco ≥ 3:1.
- **Accesibilidad:** pestañas con semántica `role="tab"`/`tablist`/panel, selección anunciada; foco visible en
  pestañas, «Renombrar» y acciones del popover; `aria-current="page"` en navegación; acciones del popover con
  nombres accesibles únicos; `role="alert"` en error; foco atrapado en diálogos existente y devuelto al chip
  tras `Escape`; operación completa con teclado comprobada en pestañas y popover; botones nuevos 44×44 en móvil.
  La suite cubre además el contraste del estado activo del sidebar en ambos modos
  (`tests/test_tema_contraste.py::test_estado_activo_del_sidebar_contrasta_aa_en_ambos_modos`) y la homogeneidad
  de la regla CSS (`tests/test_pulido_interfaz.py`).
- **Defecto corregido en esta validación:** esqueleto de «Catálogos» sin salto (detalle en E-CAT-12) en
  `inventario_ibe/components/esqueleto.py` (sin cambios de lógica de negocio, esquema ni dependencias).
- **Suite (aritmética verificada):** el cierre de T10 tenía **1237 passed** (histórico; base de
  1029 de la spec 006 + adaptaciones RNF-7 y pruebas de T1–T10). La corrección de revisión previa de
  mensajes de error (RF-29) añadió **+1**
  (`tests/test_estado_catalogos.py::test_estado_catalogos_error_lectura_al_confirmar_dialogos`) → **1238**.
  El cambio visual H4 añadió **+10** (3 de T11, 4 de T12 y 3 de T13): las 3 de T11 son
  `test_popover_ancho_minimo_260_y_apertura_alineada_sin_recortes`,
  `test_alta_apilada_campo_ancho_completo_y_boton_debajo` y
  `test_acciones_compactas_de_icono_en_misma_linea_y_movil_44` (`test_perfil_responsable.py`); las otras 7
  son `test_seccion_catalogos_pestanas_ocho_en_orden_fijo_y_solo_panel_activo`,
  `test_seccion_catalogos_pestanas_accesibles_y_responsive`,
  `test_seccion_catalogos_fila_compacta_horizontal_con_renombrar_discreto`,
  `test_navegacion_de_secciones_comparte_estilo_activo_con_catalogos`,
  `test_pestanas_usan_estado_local_y_conservan_pestana_por_defecto`,
  `test_sidebar_estado_activo_compartido_en_claro_y_oscuro_sin_reglas_de_seccion` y
  `test_estado_activo_del_sidebar_contrasta_aa_en_ambos_modos` → **1248**. La corrección de
  observaciones posterior añadió **+1**
  (`tests/test_catalogo_componentes.py::test_pestana_activa_no_se_controla_ni_se_remonta_al_actualizar_catalogos`,
  respaldo automatizado de `E-CAT-17`) → **1249 passed** con `uv run pytest -q` actual. Matriz de
  trazabilidad 007 actualizada con las pruebas y claves `E-CAT-11`..`E-CAT-17`, sin RF/RNF huérfanos.
- **Integridad real (solo lectura, intacta):** `data/inventario.db` SHA-256
  `f4aa23a67f90ea546b0c8a7e8b30a62bcf81f6dae7ff0bd48e1ef9612b4253e9`;
  `data/inventario lab biofisica ibe.xlsx` SHA-256
  `1618286eff75a6b585524dc86a038c9cb01d154900317fa912dca78cf8f12c39`; `pyproject.toml` sin cambios
  (`7e61f1a5b82b8a0aaf8f20801d54d1fb712d432e05702947634cb076da1149c8`); `inventario_ibe/models.py` y
  `inventario_ibe/db.py` sin cambios (`git diff` vacío).
- **Limpieza y restos previos:** al iniciar T13 se encontraron restos de los trabajos previos de T11/T12: un
  proceso `uv run reflex run` en el directorio del proyecto iniciado a las 02:37 (tras la limpieza de T10) y
  `data/.dev/` creado a las 02:34 con `inventario.db` (493 reactivos, 79 materiales, **2 responsables y 1
  entrada de bitácora** de las pruebas de desarrollo). Se determinó que eran restos de validaciones/desarrollo
  previas del proyecto (no de la BD real, que permanece intacta) y se detuvieron los procesos (puertos 3000/8000
  liberados) y se eliminó `data/.dev`. Al cierre de T13 se detuvieron el servidor de la copia y Chrome headless
  del perfil `spec007-t13-chrome`; se eliminaron la copia aislada `/tmp/opencode/spec007-t13`, los scripts y
  salida temporales de Windows y el perfil de Chrome; `data/` contiene solo `inventario.db` y el `.xlsx`
  original, sin `data/.dev`, WAL/SHM ni temporales, y no quedan procesos `reflex run` ni Chrome de la validación.

### E-CAT-17 — La pestaña activa de «Catálogos» se conserva al refrescar los datos (RF-2)

- **Método y entorno:** copia aislada en `/tmp/opencode/spec007-observaciones/app` (sin `.git`,
  `.venv`, `.web`, `data` ni `specs`), con la BD de trabajo `data/.dev/inventario.db` de la copia
  creada copiando byte a byte `data/inventario.db` (solo lectura) y migrada únicamente en la copia
  con `db.init_db()`; el responsable «Ana Pérez» se dio de alta solo en la BD de la copia. Servidor
  `reflex run --env prod --single-port --frontend-port 3030 --backend-port 3030` desde la copia con
  `INVENTARIO_BD` y `PYTHONPATH` apuntando a la copia; Chrome 159 headless en Windows con perfil
  temporal `C:\Windows\Temp\spec007-obs-chrome`, controlado por CDP desde Node v24.15.0. Escritorio
  **1280×800**, modo claro, con clic y teclado reales por CDP. La BD real y el `.xlsx` original no se
  abrieron en escritura.
- **Escenario real:** se seleccionó «Ana Pérez» desde el popover del responsable; se abrió
  «Catálogos» y se cambió a la pestaña «Ubicación» (37 filas, un solo panel visible, «Zona» con
  `aria-selected="false"`). Desde esa pestaña se pulsó
  «Renombrar Botella, tramo 4, izquierda en Ubicación», se escribió
  `Botella, tramo 4, izquierda E17` en el campo del diálogo y se confirmó; la escritura refrescó
  `catalogos_vista` (el valor anterior desapareció y el nuevo aparece entre las 37 filas).
- **Medición durante y después del refresco:** se muestreó el DOM cada 80 ms durante la
  actualización (4 muestras): la pestaña activa fue siempre «Ubicación»
  (`aria-selected="true"`, `data-state="active"`), **nunca** «Zona»; el número de paneles visibles
  fue siempre 1 con título «Ubicación»; el diálogo se cerró y la vista quedó con
  `scrollWidth/innerWidth = 1265/1280`; **0** errores de consola, excepciones, log o red.
- **Respaldo automatizado:** `tests/test_catalogo_componentes.py::test_pestana_activa_no_se_controla_ni_se_remonta_al_actualizar_catalogos`
  comprueba que `rx.tabs.root` usa solo `defaultValue="zona"` (sin `value`, `onValueChange` ni `key`
  que fuerce remontaje) y que ni el componente ni `paginas/catalogos.py` introducen `key=`.
- **Captura:** `E-CAT-17-catalogos-pestana-ubicacion-tras-refresco-escritorio-claro.png`.
- **Limitaciones:** medición en WSL2 + Chrome Windows headless (**no** Raspberry Pi 4 física), solo
  en escritorio 1280×800 y modo claro (la vista móvil del cambio visual está cubierta por
  `E-CAT-11` a `E-CAT-15`); la copia aislada contiene el valor renombrado por esta prueba.
- **Limpieza:** al terminar se detuvieron el servidor de la copia y Chrome headless del perfil
  `spec007-obs-chrome`; se eliminaron la copia `/tmp/opencode/spec007-observaciones`, los scripts y
  la captura temporales de Windows y el perfil de Chrome; también se detuvieron los restos previos
  de `reflex run` en el proyecto y se eliminó su `data/.dev` y temporales. `data/` del proyecto
  queda con `inventario.db` y el `.xlsx` original, sin WAL/SHM, `.dev` ni temporales.

## Trazabilidad literal de nombres de prueba (RNF-7)

La spec aprobada cita dos pruebas con su nombre anterior; no se modificó la spec y este es el mapeo literal:

- `tests/test_gestion_catalogos.py::test_opciones_catalogo_preserva_la_grafia_del_primer_valor`
  → `tests/test_gestion_catalogos.py::test_opciones_catalogo_usa_la_grafia_representativa_mas_frecuente`.
- `tests/test_filtros.py::test_agregados_reactivos_incluye_zonas_en_cero`
  → `tests/test_filtros.py::test_agregados_reactivos_solo_incluye_zonas_presentes`.
- **Limpieza:** servidor `reflex run` de la copia detenido y puerto 3030 libre; **0** procesos Chrome del
  perfil temporal; eliminados la copia aislada `/tmp/opencode/spec007-validation`, los scripts de CDP
  temporales y el perfil `C:\Windows\Temp\spec007-chrome`; `data/` del proyecto contiene solo
  `inventario.db` y `inventario lab biofisica ibe.xlsx`, sin `data/.dev`, WAL/SHM ni temporales. Las
  capturas de T10 quedan en `specs/007-gestion-catalogos-y-responsables/capturas/` (38 PNG; el total de
  la carpeta tras T13 y E-CAT-17 es de 74 PNG, ver la cabecera).
