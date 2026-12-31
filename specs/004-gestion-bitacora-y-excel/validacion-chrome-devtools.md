# Validación de interfaz con Chrome DevTools — Spec 004 (T18)

Fecha: 2026-12-31
Alcance: RF-1 a RF-39; RNF-1 a RNF-10; criterios de finalización 9 a 12.
Claves cubiertas: `E-BIT-01` a `E-BIT-10`.

## Entorno, build y método

- **Copia aislada para la validación:** proyecto copiado en
  `/tmp/opencode/spec004-validation/app`, con el `.web` de producción y el `.venv`
  original invocado desde la copia (`PYTHONPATH` apuntando a la copia). El archivo
  `data/inventario.db` de la copia se creó copiando byte a byte el `data/inventario.db`
  real **sin modificarlo**; sobre la copia se ejecutó `inventario_ibe.db.init_db()` para
  aplicar la migración RF-38 y observarla antes de abrir la interfaz:
  - antes de migrar: 493 reactivos, 79 materiales bibliográficos, sin `stock_minimo` ni
    tablas de gestión;
  - después de migrar: 493 reactivos, 79 materiales bibliográficos, `historial_cambio` 0,
    `responsable` 0 y `stock_minimo` NULL en los 493 reactivos precargados; columna
    `stock_minimo` presente en `reactivo`.
  - **Incidente y restauración de la BD real (31-dic):** al ejecutar la app en el
    workspace real el 31-dic quedaron en `data/` un `inventario.db-wal` y un `-shm` con
    la migración de esquema y datos de prueba, además de `data/.temporales/`; el `.db`
    principal no recibió checkpoint. Detectado en revisión, se respaldaron los tres
    archivos fuera del repositorio (`/tmp/opencode/backup_bd_wal_20261231/`) y se
    restauró la BD el 31-dic retirando WAL/SHM y `.temporales/`. Tras la restauración,
    verificada en solo lectura, la BD real conserva el esquema heredado: 493 reactivos
    y 79 materiales bibliográficos, sin `stock_minimo` en `reactivo` y sin las tablas
    `historial_cambio` ni `responsable`. El Excel original conserva su SHA-256
    `1618286eff75a6b585524dc86a038c9cb01d154900317fa912dca78cf8f12c39`.
- **Aplicación:** build de producción servida desde la copia aislada con
  `reflex run --env prod --frontend-port 3030 --backend-port 3030` (un solo puerto;
  `rxconfig.py` no se modificó). El servidor y Chrome se detuvieron al terminar.
- **Navegador y CDP:** Google Chrome **159.0.8154.113** real en Windows,
  `--headless=new --remote-debugging-port=9222`, con perfil temporal
  `spec004-chrome`, controlado por CDP desde Node v24.15.0 en Windows
  (`Runtime.evaluate`, `Page.captureScreenshot`, `Input.dispatchMouseEvent`,
  `Input.dispatchKeyEvent`, `Emulation.setDeviceMetricsOverride`,
  `Runtime.consoleAPICalled`, `Runtime.exceptionThrown`, `Log.entryAdded`,
  `Network.*`, `Browser.setDownloadBehavior`).
- **Limitación del MCP `chrome-devtools`:** el MCP no es operativo en este entorno,
  como ya quedó documentado en las specs 002 y 003. No se usó el MCP ni se
  inventaron observaciones suyas; se usó la alternativa equivalente de Chrome real
  vía CDP.
- **Viewports:** escritorio **1280×800** y móvil **375×812** con
  `deviceScaleFactor=1`, `mobile=false` (emulación de viewport, sin dispositivo físico
  ni gestos táctiles reales).
- **Modos:** claro y oscuro mediante los controles del selector de tema; se limpió
  `localStorage` entre sesiones de prueba y se verificó el recuerdo del responsable en
  recarga.
- **Capturas:** `specs/004-gestion-bitacora-y-excel/capturas/` — **88 PNG** con prefijo
  `E-BIT-*` (86 de la validación inicial y 2 de la comprobación posterior con
  `localStorage` bloqueado).
- **Datos de prueba:** los flujos CRUD/descuento/importación se ejecutaron desde la UI
  sobre la copia aislada con nombres «Reactivo validación UI», «Reactivo agotado UI»,
  «Reactivo a eliminar UI», «Libro validación UI», «Reactivo móvil UI», «Libro móvil UI»
  y los lotes `lote_valido_ui.xlsx`, `lote_invalido_ui.xlsx` y `lote_movil_ui.xlsx`
  (libros sintéticos en el directorio temporal de Windows). Para la paginación del
  historial se insertaron 20 entradas sintéticas antiguas (`Fixture paginación`) en la
  copia aislada, llevando la bitácora de la copia a 35 entradas; el resto del flujo de
  bitácora fue generado por la propia UI.
- **Limitaciones declaradas:** (1) el MCP `chrome-devtools` no está operativo; (2) la
  vista móvil es emulación de viewport (`mobile=false`), sin tacto real; (3) las
  mediciones de RNF-2 se hicieron en WSL2 + Chrome Windows headless, **no** en la
  Raspberry Pi 4 física (se documenta entorno equivalente, no medición en Pi); (4) la
  memoria se midió como RSS/VmHWM del proceso servidor de la copia y, en la medición de
  importación a escala, con muestreo de `VmRSS` cada 10 ms, sin perfilado continuo en la
  Pi; (5) el estado de la BD de la copia incluye los registros de prueba de la
  validación y las 20 entradas sintéticas de paginación; (6) la BD real apareció
  contaminada por un WAL el 31-dic y se restauró ese día (ver incidente arriba).

## Registro de consola, red y ergonomía (transversal)

- `Runtime.consoleAPICalled`: **0 errores** en todas las sesiones (escritorio claro,
  escritorio oscuro, móvil claro, móvil oscuro y paginación); únicamente mensajes
  `log` de navegación (`Disconnect websocket on page navigation`), comportamiento normal
  de Reflex.
- `Runtime.exceptionThrown`: **0 excepciones**.
- `Log.entryAdded`: **0 errores/warnings**.
- `Network.responseReceived`: **0 respuestas 4xx/5xx**.
- `document.documentElement.scrollWidth <= window.innerWidth` en escritorio
  (1280/1265) y móvil (375/360 o 375/375 con modales/drawer): **sin desplazamiento
  horizontal** en los flujos y estados capturados.
- No se observaron literales técnicos ni trazas en los mensajes de error de la UI; los
  mensajes de validación, bloqueo, importación y exportación se mostraron en español.

## Defectos de interfaz detectados y corregidos durante la validación

Siguiendo la regla de la tarea de corregir lo que fallara en la validación real, se
corrigieron estos problemas y se añadieron pruebas que los cubren:

1. **Foco/Escape del diálogo de confirmación sobre la ficha:** al abrir la confirmación
   de eliminación con la ficha aún montada, el foco permanecía en la ficha y `Escape`
   cerraba la ficha en vez del diálogo de alerta. La ficha se oculta visualmente
   mientras `eliminacion_abierto` está activo (el estado de la ficha se conserva y
   reaparece al cancelar). Prueba añadida en `tests/test_estado_gestion.py`.
2. **Mensaje RF-4 invisible en móvil:** el error «Selecciona un responsable para
   realizar cambios.» solo vivía en el selector de la sidebar oculta/drawer cerrado.
   Se añadió un aviso global responsivo `.layout-aviso-responsable` visible en móvil y
   oculto en escritorio. Prueba añadida.
3. **Columna Stock/alertas oculta en móvil:** la tabla móvil de Reactivos solo mostraba
   Nombre y NFPA; se marcó la columna Stock como prioritaria en móvil para que la
   etiqueta «Stock bajo»/«Agotado» sea visible también a 375 px. Prueba añadida.
4. **Desplegable de responsable detrás del drawer:** el portal Radix Select quedaba por
   debajo del drawer fijo (`z-index: 50`); se elevó `.selector-responsable-content`
   con `position: relative` y `z-index: 60`. Prueba añadida.
5. **Marca fija de Reflex tapando la paginación:** el badge «Built with Reflex» cubría
   el botón «Siguiente» al final de la página de Historial; se añadió reserva inferior
   de `4rem` al contenido para que los controles puedan desplazarse por encima de la
   marca. Prueba añadida.

## Correcciones posteriores a la revisión (@reviewer)

Fecha: 2026-12-31. Se aplicaron las correcciones solicitadas sin ampliar el alcance de
la spec. Comprobación final: `uv run pytest -q` **836 passed** y
`uv run reflex compile` **Success**. El Excel original no se modificó y la copia
aislada fue el único destino de las pruebas de interfaz; sobre la BD real, véase el
incidente de WAL y su restauración en «Entorno, build y método».

1. **Migración idempotente al arrancar (bloqueante):** `EstadoConsulta.cargar_inventario`
   (`on_load`) llama a `db.migrar_esquema()` antes de leer. `migrar_esquema` consulta
   primero el esquema (`inspect`) y devuelve sin abrir transacción de escritura ni
   ejecutar DDL/DML si ya existen las cuatro tablas y `stock_minimo`. Prueba
   `test_cargar_inventario_migra_bd_heredada_y_es_idempotente` crea una BD heredada,
   comprueba la migración y que una segunda carga no emite `CREATE`/`ALTER`/`INSERT`/
   `UPDATE`/`DELETE` (eventos SQLAlchemy). `tests/test_estado_recarga.py` redirige
   `db.RUTA_BD_POR_DEFECTO` a un archivo temporal para que pytest nunca migre la BD real.
2. **Revisión de diseño:** se añadió la sección «Revisión `frontend-design`» con
   observaciones sobre capturas reales (ver más abajo).
3. **`localStorage` bloqueado:** con Chrome/CDP se lanzó el script que hace lanzar
   `Storage.prototype.getItem/setItem/removeItem` solo para `localStorage` (se conserva
   `sessionStorage` para que Reflex pueda hidratar la sesión). El selector de
   responsable sigue funcionando: se agregó y seleccionó «Bloqueado Prueba», se recargó
   la página y el estado volvió a «Sin responsable seleccionado»; al elegir después
   «Ana Pérez» y recargar tampoco se recordó. **0 `console.error`, 0 excepciones,
   0 `Log.entryAdded`**, sin scroll horizontal (1265/1280). Capturas:
   `capturas/E-BIT-02-responsable-bloqueado-claro.png` y
   `capturas/E-BIT-02-responsable-bloqueado-recarga.png` (tras recargar, el tema vuelve
   a la preferencia del sistema —oscuro— porque el almacenamiento está bloqueado).
   Durante esta prueba se detectó y corrigió un `console.error` real: el proveedor de
   tema de Reflex llamaba a `Storage.prototype.getItem` sin capturar la excepción;
   `tema.script_tema_inicial()` ahora envuelve `getItem` con `try/catch` y devuelve
   `null` si la lectura falla (además de la protección previa de `setItem` y del valor
   inválido de `theme`). Prueba actualizada en `tests/test_tema.py`.
4. **Tamaño de importación antes de leer/copiar:** `_tamano_subido` usa `archivo.size`
   o `seek` al final sin leer el contenido; si supera `LIMITE_TAMANO_BYTES` se rechaza
   antes de crear temporal, leer bytes o copiar. Mensaje en español:
   «El archivo supera el límite permitido de 10 MB.». Prueba en
   `tests/test_estado_gestion.py` con `_ArchivoDemasiadoGrande`.
5. **Limpieza solo de temporales antiguos:** `limpiar_temporales` recibe `momento` y
   `antiguedad_minima` (5 minutos); `cargar_inventario` pasa `datetime.now()` y solo
   borra los anteriores, conservando los recientes. Con `momento=None` mantiene el
   comportamiento histórico de limpiar todo. Pruebas: temporales viejo/reciente en
   `tests/test_estado_gestion.py` y `test_limpiar_temporales_conserva_recientes_y_elimina_antiguos`
   en `tests/test_exportacion.py`.
6. **Descarga restringida a nombres de exportación:** `nombre_exportacion_valido`
   valida el patrón `inventario-(reactivos|biblioteca|historial)-AAAAMMDD-HHMMSS[-N].xlsx`;
   `/exportaciones/{nombre}` responde 400 para importación, nombres arbitrarios o
   traversal y 404 si el válido no existe. Prueba
   `test_endpoint_exportaciones_restringe_nombres_de_vista`.
7. **Descarga en desarrollo con backend separado:** `_url_exportacion` construye la URL
   absoluta desde `self.router.headers` (`http://localhost:8040/...` en dev; mismo
   origen en producción) y el cliente ejecuta `rx.call_script` creando un enlace con
   `download`, porque `rx.download` solo acepta cadenas relativas y un `Var` no se
   evalúa como código. La ruta sirve con `StreamingResponse` y borra el temporal en el
   `finally` del generador tras enviar el archivo. Evidencia CDP en la copia aislada:
   frontend `http://localhost:3040/` → backend `http://localhost:8040/`, clic en
   «Exportar .xlsx» → `GET /exportaciones/inventario-reactivos-20261231-171047.xlsx`
   **200**, archivo descargado de **26 403 bytes**, temporal eliminado, **0 errores de
   consola/excepciones/logs**. Revalidación en producción (`--env prod` en puerto
   3031): archivo `inventario-reactivos-20261231-171203.xlsx` de **26 402 bytes**,
   **0 errores/excepciones**. Se conserva además la evidencia de E-BIT-08.
8. **Clic fuera en `rx.alert_dialog`:** se comprobó que Radix no cierra el diálogo
   modal al hacer clic fuera (comportamiento deliberado del componente). Escape,
   «Cancelar» y «Confirmar eliminación» funcionan; no se cambió el código. Se corrigió
   la afirmación de E-BIT-10 que daba a entender que el clic fuera cerraba los
   diálogos.
9. **Capturas de E-BIT-09:** se incorporaron a la lista y a la descripción
   `E-BIT-09-importar-seleccion-oscuro.png` (diálogo de importación sin archivo, en
   oscuro) y `E-BIT-09-seleccion-invalida-claro.png` (archivo `lote_invalido_ui.xlsx`
   seleccionado antes de validar).

## Revisión `frontend-design`

Revisión hecha sobre capturas reales de la interfaz (no sobre el código aislado):
`E-BIT-01-escritorio-claro/oscuro`, `E-BIT-01-movil-claro`,
`E-BIT-03-formulario-reactivo-claro`, `E-BIT-04-eliminar-dialogo-claro`,
`E-BIT-06-alertas-claro/oscuro`, `E-BIT-08-exportar-reactivos-claro`,
`E-BIT-09-importar-resumen-claro/oscuro` y
`E-BIT-10` en ambos viewports. Enfoque valorado: herramienta científica de archivo de
laboratorio, no una landing promocional.

- **Identidad y color:** la paleta parte de un azul institucional (`#1D4ED8` /
  `#1E3A8A`) sobre superficies neutras frías, con modo oscuro en slate (`#0F172A` /
  `#1E293B`) y tokens semánticos de alerta ámbar/rojo. La identidad se concentra en la
  cabecera institucional con los logos y en los bloques NFPA 704 con colores fijos
  (azul/rojo/amarillo) que funcionan como códigos de seguridad, no como decoración; el
  resto queda subordinado a los datos. El contraste AA está cubierto por
  `tests/test_tema_contraste.py`.
- **Jerarquía y layout:** sidebar fija con la sección activa como pastilla azul suave,
  fila de KPIs en tarjetas contiguas, búsqueda/filtros y tabla densa con cabecera
  separada; «+ Nuevo» es la única acción primaria sólida y «Importar .xlsx» /
  «Exportar .xlsx» quedan secundarias con borde. En móvil la jerarquía se reordena: la
  barra superior compacta mantiene logos, tema y «Menú»; los KPIs pasan a dos columnas
  y las acciones se envuelven sin tapar el contenido.
- **Tipografía y densidad:** una familia sans del sistema/Reflex, títulos de sección
  claros, etiquetas de campo y metadatos en tamaño menor, cifras alineadas a la
  derecha en KPIs y columnas de stock; la tabla prioriza filas legibles y acciones
  accesibles a 44 px en móvil. El resultado es sobrio y apropiado para consulta
  repetitiva, sin tarjetas decorativas ni sombras genéricas.
- **Formularios y diálogos:** el formulario de reactivo usa rejilla de dos columnas en
  escritorio, etiquetas visibles, ayudas de formato y desplegables extensibles
  integrados; los errores se muestran junto al campo con `role="alert"` y el foco es
  visible. Crítica honesta: el formulario largo obliga a scroll interno y las acciones
  de guardado quedan al final; sería mejorable con secciones/fieldset o pie de acciones
  fijo en una iteración futura, pero se acepta en el alcance actual. Los diálogos
  Radix (eliminación, importación) mantienen contraste, bordes claros y la acción
  destructiva diferenciada.
- **Estados y accesibilidad:** las alertas no dependen solo del color: llevan texto
  «Stock bajo»/«Agotado», iconografía y estilos de foco; los mensajes de error,
  bloqueo por responsable, resumen de importación y confirmación están en español y
  explican la siguiente acción. El estado vacío y los filtros son visibles y
  reversibles. La única observación de interacción asumida es que el clic fuera no
  cierra `rx.alert_dialog` (Radix); Escape y «Cancelar» sí lo hacen y se documenta en
  las limitaciones.
- **Veredicto:** diseño funcional, coherente en claro/oscuro y móvil/escritorio, con
  buena relación señal/ruido para el laboratorio; no se hizo un rediseño porque la
  spec y el plan ya fijaban el alcance visual. Las mejoras sugeridas (cabecera de
  formulario más estructurada y acciones fijas) quedan como propuestas para una
  iteración posterior, no como defectos bloqueantes.

## Evidencia por clave

### E-BIT-01 — Entorno, migración observada en copia, escritorio/móvil inicial y tema

Capturas: `capturas/E-BIT-01-escritorio-claro.png`,
`capturas/E-BIT-01-escritorio-oscuro.png`, `capturas/E-BIT-01-movil-claro.png`,
`capturas/E-BIT-01-movil-oscuro.png`, `capturas/E-BIT-01-movil-oscuro-2.png`.

- Migración sobre la copia aislada de la BD real: 493 reactivos / 79 bibliográficos
  antes y después; tablas `historial_cambio` y `responsable` creadas vacías (0/0);
  `stock_minimo` presente y NULL en los 493 reactivos; idempotencia comprobada en
  `tests/test_migracion.py`. La BD real y el Excel no se modificaron.
- Escritorio 1280×800: `Reactivos y Muestras 493`, `Biblioteca 79`,
  `Historial de Cambios 0`, 25 filas visibles, resumen «Mostrando 1–25 de 493», sin
  scroll horizontal (`scrollWidth=1265 <= innerWidth=1280`).
- Claro/oscuro: el tema cambió de fondo y clase `dark` en `<html>`
  (`E-BIT-01-escritorio-claro/oscuro`); en móvil la barra superior cambió de superficie
  entre modos (`#FFFFFF`/`#1E293B` en la paleta) sin scroll horizontal.
- En móvil 375×812 la barra superior, el menú y el contenido quedan dentro del
  viewport; `scrollWidth=360 <= 375` en el estado base.

### E-BIT-02 — Responsable activo, bloqueo sin responsable, alta, selección y recuerdo

Capturas: `capturas/E-BIT-02-sin-responsable-claro.png`,
`capturas/E-BIT-02-responsable-agregado-claro.png`,
`capturas/E-BIT-02-responsable-recuperado-claro.png`,
`capturas/E-BIT-02-responsable-oscuro.png`,
`capturas/E-BIT-02-responsable-bloqueado-claro.png`,
`capturas/E-BIT-02-responsable-bloqueado-recarga.png`,
`capturas/E-BIT-02-movil-sin-responsable-claro.png`,
`capturas/E-BIT-02-movil-drawer-claro.png`,
`capturas/E-BIT-02-movil-responsable-claro.png`,
`capturas/E-BIT-02-movil-responsable-oscuro.png`.

- **Escritorio, sin responsable:** pulsar «+ Nuevo» no abrió formulario y mostró
  «Selecciona un responsable para realizar cambios.» (role=alert).
- **Alta:** se escribió «Ana Pérez» en el campo del selector de la sidebar y se pulsó
  «Agregar»; quedó seleccionada (`Responsable activo` / trigger «Ana Pérez»). Tras
  recargar la página, el nombre se restauró desde `localStorage` y la sesión lo mostró
  de nuevo como activo.
- **Móvil:** sin responsable, pulsar «+ Nuevo» mantuvo cerrado el formulario y mostró
  el aviso visible en el contenido (`E-BIT-02-movil-sin-responsable-claro`). El botón
  «Menú» abrió el drawer con el selector de responsable; se agregó «Beto Móvil» y se
  seleccionó allí; tras corregir el z-index del portal, seleccionar «Beto Móvil» desde
  el desplegable del drawer funcionó (verificado en el pase oscuro). Escape cerró el
  drawer y devolvió el foco al botón de menú.
- **Almacenamiento bloqueado (corrección posterior):** con `localStorage` haciendo
  lanzar `SecurityError` en `getItem/setItem/removeItem`, el selector permitió agregar y
  seleccionar «Bloqueado Prueba» (`E-BIT-02-responsable-bloqueado-claro`), pero tras
  recargar volvió a «Sin responsable seleccionado»
  (`E-BIT-02-responsable-bloqueado-recarga`); elegir «Ana Pérez» y recargar tampoco lo
  recordó. Sin errores de consola ni excepciones (ver corrección 3).

### E-BIT-03 — Creación con desplegables extensibles, validación y unidad

Capturas: `capturas/E-BIT-03-formulario-reactivo-claro.png`,
`capturas/E-BIT-03-formulario-reactivo-oscuro.png`,
`capturas/E-BIT-03-reactivo-creado-claro.png`,
`capturas/E-BIT-03-reactivo-creado-oscuro.png`,
`capturas/E-BIT-03-validacion-claro.png`,
`capturas/E-BIT-03-formulario-biblioteca-claro.png`,
`capturas/E-BIT-03-formulario-biblioteca-oscuro.png`,
`capturas/E-BIT-03-biblioteca-creada-claro.png`,
`capturas/E-BIT-03-biblioteca-creada-oscuro.png`,
`capturas/E-BIT-03-movil-formulario-reactivo-claro.png`,
`capturas/E-BIT-03-movil-formulario-reactivo-oscuro.png`,
`capturas/E-BIT-03-movil-reactivo-creado-claro.png`,
`capturas/E-BIT-03-movil-reactivo-creado-oscuro.png`,
`capturas/E-BIT-03-movil-formulario-biblioteca-claro.png`,
`capturas/E-BIT-03-movil-biblioteca-creada-claro.png`,
`capturas/E-BIT-03-movil-biblioteca-creada-oscuro.png`.

- **Reactivo de escritorio:** «+ Nuevo» abrió «Nuevo reactivo». Se usaron los
  desplegables extensibles para valores nuevos: zona «Cámara fría», ubicación
  «Nevera UI», categoría «Pruebas», recipiente «Frasco» y peligro específico
  «Corrosivo»; se eligió estado físico «Líquido», unidad «ml», NFPA salud 3, cantidad
  «2,5», stock mínimo «5», número de envases «2» y observaciones «Prueba UI». Al
  guardar se cerró el formulario y la búsqueda mostró «Reactivo validación UI» con
  etiqueta «Stock bajo».
- **Validación:** con cantidad «-3» el formulario permaneció abierto y mostró un
  `role="alert"` con el error de cantidad en español, sin guardar
  (`E-BIT-03-validacion-claro`).
- **Biblioteca:** «+ Nuevo» abrió «Nuevo material bibliográfico» con Título, Autor,
  Categoría (desplegable extensible «Pruebas biblioteca») y Código; se creó «Libro
  validación UI» con estado `disponible` visible en la tabla.
- **Móvil:** se repitieron formulario y creación de reactivo y libro a 375 px sin scroll
  horizontal, con capturas en claro y oscuro (formulario de reactivo en ambos modos).
  La columna Stock con la alerta quedó visible en la tabla móvil tras la corrección.

### E-BIT-04 — Ficha, edición con diff, edición sin cambios y eliminación confirmada

Capturas: `capturas/E-BIT-04-ficha-claro.png`,
`capturas/E-BIT-04-ficha-oscuro.png`,
`capturas/E-BIT-04-eliminar-dialogo-claro.png`,
`capturas/E-BIT-04-eliminar-dialogo-oscuro.png`,
`capturas/E-BIT-04-eliminado-claro.png`,
`capturas/E-BIT-04-movil-ficha-claro.png`,
`capturas/E-BIT-04-movil-ficha-oscuro.png`,
`capturas/E-BIT-04-movil-eliminar-dialogo-claro.png`,
`capturas/E-BIT-04-movil-eliminar-dialogo-oscuro.png`.

- La ficha del reactivo mostró sus bloques, incluido «Stock mínimo» y la etiqueta
  «Stock bajo». «Editar» abrió el formulario precargado (cantidad mostrada `2.5`);
  cambiar a `3,5` y guardar actualizó la fila a «3.5 ml» y registró exactamente una
  entrada de edición. Reabrir «Editar» y guardar sin cambios cerró el formulario sin
  añadir entradas a la bitácora.
- «Eliminar» abrió el diálogo de confirmación con el nombre «Reactivo a eliminar UI» y
  el aviso «Esta acción es definitiva y no se puede deshacer.». `Escape` cerró el
  diálogo sin eliminar; «Cancelar» tampoco eliminó ni bitacoró; «Confirmar eliminación»
  cerró la ficha, eliminó el registro de la tabla y añadió una entrada de eliminación.
  La comprobación se repitió en oscuro y en móvil; se corrigió el foco/Escape del
  diálogo anidado descrito arriba.
- En móvil también se editó la cantidad y se verificó el cambio en la tabla; la ficha
  y los diálogos quedaron dentro de 375 px sin scroll horizontal.

### E-BIT-05 — Descuento de consumo, exceso rechazado y ausencia en Biblioteca

Capturas: `capturas/E-BIT-05-exceso-claro.png`,
`capturas/E-BIT-05-descontado-claro.png`,
`capturas/E-BIT-05-descontado-oscuro.png`,
`capturas/E-BIT-05-descuento-dialogo-oscuro.png`,
`capturas/E-BIT-05-biblioteca-sin-descuento-claro.png`,
`capturas/E-BIT-05-movil-descuento-claro.png`,
`capturas/E-BIT-05-movil-descuento-exceso-claro.png`,
`capturas/E-BIT-05-movil-descontado-claro.png`,
`capturas/E-BIT-05-movil-descuento-oscuro.png`.

- **Escritorio:** con cantidad 3.5 ml, intentar descontar `10` produjo el mensaje en
  español «La cantidad a descontar supera la disponible: hay 3.5 ml disponible; pide
  un valor menor o igual.» y no cambió el stock. Descontar `0,5` dejó la cantidad en
  «3 ml» en la tabla y en la bitácora (anterior 3.5, descontada 0.5, resultante 3).
- **Biblioteca:** la ficha del libro no mostró el botón «Descontar consumo».
- **Móvil:** el diálogo se abrió sin scroll horizontal; exceso `99` rechazado con la
  cantidad disponible y descuento `0,5` sobre 1.5 dejó «1 ml»; el estado se capturó en
  claro y oscuro.

### E-BIT-06 — Alertas «Stock bajo»/«Agotado», ficha, interruptor y «Limpiar filtros»

Capturas: `capturas/E-BIT-06-alertas-claro.png`,
`capturas/E-BIT-06-alertas-oscuro.png`,
`capturas/E-BIT-06-ficha-alerta-claro.png`,
`capturas/E-BIT-06-solo-stock-bajo-claro.png`,
`capturas/E-BIT-06-solo-stock-bajo-oscuro.png`,
`capturas/E-BIT-06-limpiar-filtros-claro.png`,
`capturas/E-BIT-06-movil-alertas-claro.png`,
`capturas/E-BIT-06-movil-alertas-oscuro.png`,
`capturas/E-BIT-06-movil-alertas-oscuro-2.png`,
`capturas/E-BIT-06-movil-solo-stock-bajo-claro.png`.

- La búsqueda «UI» mostró las filas de validación con etiquetas textuales
  `Stock bajo` (clase `alerta-stock--bajo`) y `Agotado` (clase
  `alerta-stock--agotado`), con fondos/colores distintos en claro y colores adaptados
  al modo oscuro (tokens ámbar/rojo; contrastes AA cubiertos también por
  `tests/test_tema_contraste.py`). La ficha mostró «Stock mínimo» y la etiqueta de
  alerta.
- Interruptor «Solo stock bajo» (`role=switch`, `aria-checked`): al activarlo con la
  búsqueda «UI» quedaron solo las 2 filas con alerta. Con la búsqueda «zzzzzz» se mostró
  el estado vacío y «Limpiar filtros»; al pulsarlo se vació la búsqueda, se apagó el
  interruptor (`aria-checked="false"`) y volvió la tabla completa. En Biblioteca no
  existe el interruptor «Solo stock bajo».
- En móvil las etiquetas de alerta quedaron visibles en la tabla tras hacer prioritaria
  la columna Stock; se capturó también el filtro activo y los dos modos.

### E-BIT-07 — Historial de Cambios, orden inverso, solo lectura y paginación

Capturas: `capturas/E-BIT-07-historial-claro.png`,
`capturas/E-BIT-07-historial-oscuro.png`,
`capturas/E-BIT-07-historial-oscuro-2.png`,
`capturas/E-BIT-07-historial-paginacion-pagina1-claro.png`,
`capturas/E-BIT-07-historial-paginacion-pagina2-claro.png`,
`capturas/E-BIT-07-historial-paginacion-pagina2-oscuro.png`,
`capturas/E-BIT-07-movil-historial-claro.png`,
`capturas/E-BIT-07-movil-historial-oscuro.png`.

- Tras crear, editar, descontar y eliminar, la vista mostró 7 entradas con la más
  reciente primero («descuento» de Reactivo validación UI, después «eliminación»,
  «edición», creaciones, etc.), fecha/hora legible, responsable, tipo, registro e
  impacto detallado (diff y instantánea). La lista no expuso botones de edición ni
  eliminación de entradas de bitácora.
- Se insertaron 20 entradas sintéticas antiguas en la copia aislada para probar la
  paginación: total 35; página 1 mostró 25 entradas («Mostrando 1–25 de 35», «Página 1
  de 2») y página 2 mostró 10 entradas («Página 2 de 2»), en orden inverso
  (`Entrada sintética 09` → `Entrada sintética 00`). Los botones de paginación
  quedaron operables tras añadir la reserva inferior que evita la marca fija de Reflex.
- La exportación completa de la bitácora desde el botón descargó un `.xlsx` con las 35
  entradas y las 6 columnas esperadas, reabierto con OpenPyXL.
- En móvil se verificó la lista y el cambio de modo sin scroll horizontal.

### E-BIT-08 — Exportación `.xlsx` por vista, archivos nuevos y contenido

Capturas: `capturas/E-BIT-08-exportar-reactivos-claro.png`,
`capturas/E-BIT-08-exportar-solo-stock-claro.png`,
`capturas/E-BIT-08-exportar-biblioteca-oscuro.png`,
`capturas/E-BIT-08-movil-exportar-reactivos-claro.png`.

- **Reactivos:** la descarga sin filtros generó un archivo nuevo
  (`inventario-reactivos-*.xlsx`) con encabezados de `COLUMNAS_REACTIVOS` (21 columnas,
  incluidas «Stock mínimo» y «Estado de alerta») y **495 filas** de datos sobre la copia
  (493 originales + altas netas de la validación); los números viajaron como celdas
  numéricas y los ausentes como celdas vacías.
- Con «Solo stock bajo» activado se descargó otro archivo nuevo con **2 filas** (ambas
  con «Stock bajo»/«Agotado»), sin modificar el anterior.
- **Biblioteca:** con búsqueda activa se descargó un archivo filtrado de 1 fila; en el
  pase oscuro, sin filtros, se descargó el archivo completo con **82 filas**
  (`inventario-biblioteca-*.xlsx`) y las 5 columnas Título/Autor/Categoría/Código/
  Estado de préstamo.
- **Historial:** se descargaron archivos con 7, 8, 14 y 35 filas según el estado de la
  bitácora, con fecha/hora, responsable, tipo de acción, tipo de registro, nombre y
  impacto; el de 35 filas se verificó con OpenPyXL.
- **Móvil:** se descargaron archivos nuevos desde Reactivos, Biblioteca e Historial;
  los archivos se reabrieron con OpenPyXL y no se modificó el libro original.
- **Desarrollo con puertos separados (corrección posterior):** con frontend en
  `http://localhost:3040/` y backend en `http://localhost:8040/`, «Exportar .xlsx»
  descargó `inventario-reactivos-20261231-171047.xlsx` (26 403 bytes) desde
  `http://localhost:8040/exportaciones/...` con respuesta 200 y 0 errores de consola;
  el temporal se borró tras la descarga. En producción (`--env prod`, puerto 3031) se
  repitió la descarga (`inventario-reactivos-20261231-171203.xlsx`, 26 402 bytes, 0
  errores/excepciones).
- La exportación no exigió responsable activo y no añadió entradas a la bitácora.

### E-BIT-09 — Importación `.xlsx`: error, resumen, cancelar y confirmar con duplicados

Capturas: `capturas/E-BIT-09-seleccion-archivo-claro.png`,
`capturas/E-BIT-09-seleccion-archivo-oscuro.png`,
`capturas/E-BIT-09-importar-seleccion-oscuro.png`,
`capturas/E-BIT-09-seleccion-invalida-claro.png`,
`capturas/E-BIT-09-importar-error-claro.png`,
`capturas/E-BIT-09-importar-resumen-claro.png`,
`capturas/E-BIT-09-importar-resumen-oscuro.png`,
`capturas/E-BIT-09-importar-cancelado-claro.png`,
`capturas/E-BIT-09-importado-visible-claro.png`,
`capturas/E-BIT-09-importacion-bitacora-claro.png`,
`capturas/E-BIT-09-movil-importar-seleccion-claro.png`,
`capturas/E-BIT-09-movil-importar-seleccion-oscuro.png`,
`capturas/E-BIT-09-movil-seleccion-archivo-claro.png`,
`capturas/E-BIT-09-movil-resumen-claro.png`,
`capturas/E-BIT-09-movil-resumen-oscuro.png`,
`capturas/E-BIT-09-movil-importado-visible-claro.png`,
`capturas/E-BIT-09-movil-importacion-bitacora-claro.png`.

- **Archivo inválido:** con `lote_invalido_ui.xlsx` (bytes que no son un libro) el
  diálogo mostró un error en español conteniendo «archivo» sin traza, no cambió ningún
  conteo y no añadió entrada a la bitácora. La selección previa se documenta en
  `E-BIT-09-seleccion-invalida-claro.png`; el mismo diálogo sin archivo se capturó en
  oscuro en `E-BIT-09-importar-seleccion-oscuro.png`.
- **Archivo válido en escritorio:** `lote_valido_ui.xlsx` (2 reactivos + 1 fila sin
  nombre + 2 bibliográficos) mostró el resumen con Filas leídas **5**, Filas válidas
  **4**, Avisos **1**, Duplicados **2**, el efecto explícito «Se añadirán los registros
  válidos al inventario sin modificar ni eliminar los registros existentes…» y las
  listas de avisos y duplicados (incluido «Reactivo validación UI» y la fila 4).
  - **Cancelar** no modificó los conteos ni la bitácora.
  - **Confirmar importación** añadió los 4 registros válidos (Reactivos 497, Biblioteca
    82), conservó el duplicado (2 filas de «Reactivo validación UI») y registró
    exactamente una entrada de bitácora de importación con el nombre original
    `lote_valido_ui.xlsx` y los conteos (leídas 5, válidas 4, avisos 1, duplicadas 2,
    registradas 4). El archivo temporal de trabajo desapareció de `data/.temporales/`.
- **Móvil:** `lote_movil_ui.xlsx` mostró el resumen, se confirmó desde el diálogo a
  375 px y añadió 3 reactivos y 1 libro; los duplicados se conservaron (3 filas
  «Reactivo móvil UI» en la búsqueda), la bitácora registró la importación y los
  archivos de lote originales no se modificaron. Los archivos temporales de
  importación se eliminaron tras el procesamiento.
- El botón «Importar .xlsx» está en Reactivos y Biblioteca; el diálogo procesa ambas
  hojas del libro; Historial no muestra «Importar .xlsx».

### E-BIT-10 — Accesibilidad, responsive y rendimiento en entorno equivalente (RNF-2)

Capturado en las mismas sesiones (ver capturas `E-BIT-*`; 88 PNG en total).

- **Accesibilidad:** controles con nombres accesibles en español (`aria-label` en
  selector de responsable, interruptor «Solo stock bajo», botones de acciones, cierre
  de diálogos, etc.), `role="alert"`/`role="status"` en errores y avisos, foco visible
  con `:focus-visible`, áreas táctiles `min-height`/`min-width: 2.75rem` (44×44 px),
  Escape en diálogos, `aria-checked` en el interruptor y textos de estado en español.
  El clic fuera no cierra `rx.alert_dialog` por diseño modal de Radix (Escape/Cancelar
  sí; documentado en correcciones y limitaciones). La lista de comprobaciones de
  contraste AA de los tokens de tema está en `tests/test_tema_contraste.py` (35 tokens,
  ambos modos).
- **Responsive:** 1280×800 y 375×812 sin scroll horizontal en escritorio/móvil, con
  drawer, tablas, formularios, fichas, diálogos de descuento/eliminación, historial e
  importación; capturas claras y oscuras de cada flujo.
- **Tiempos medidos en el entorno equivalente (WSL2 + Chrome Windows headless, build
  de producción):**
  - creación de reactivo por UI: **344 ms**;
  - edición de reactivo: **317 ms**;
  - descuento de consumo: **335 ms**;
  - eliminación confirmada: **252 ms**;
  - exportación completa de Reactivos (495 filas): **734 ms** hasta archivo descargado;
  - importación de lote pequeño: archivo inválido **334 ms**, validación de lote válido
    **334 ms**, confirmación (4 registros) **338 ms**;
  - **importación a escala (RNF-2, lote de 572 filas):** lote sintético
    `/tmp/opencode/rnf2-lote-572.xlsx` con 493 reactivos y 79 materiales bibliográficos,
    con mezcla de filas válidas, avisos y duplicados. Resumen previo: **572 filas
    leídas, 567 válidas, 32 avisos** (3 filas sin nombre, 2 sin título y 27 valores no
    conformes conservados en `observaciones`) y **12 duplicados** (6 pares dentro del
    lote). **Validación: 103,7 ms** y **confirmación (567 registros): 297,7 ms**;
    **tiempo total: ≈ 401 ms**, muy por debajo de los 60 s de RNF-2. Se midió sobre una
    copia aislada de la BD real (migrada en la copia: 493/79; tras confirmar:
    983 reactivos, 156 materiales bibliográficos y 1 entrada de bitácora), con build de
    producción en el puerto 3030. Medición 100 % vía CDP sobre la UI real: carga del
    archivo con `DOM.setFileInputFiles`, clic en «Validar archivo» y «Confirmar
    importación», y tiempo con `performance.now()` hasta que el resumen y la
    actualización quedaron visibles (sin pasos manuales; servidor y Chrome arrancados
    por línea de comandos desde WSL2);
  - exportación completa de Biblioteca (156 filas tras la importación a escala):
    **≈ 236 ms** hasta archivo descargado y estable (`inventario-biblioteca-*.xlsx`,
    11 194 bytes, 156 filas reabiertas con OpenPyXL); incluye ~100 ms de comprobación de
    estabilidad del archivo.
  Todos por debajo de los umbrales de RNF-2 (500 ms escrituras, 30 s exportación,
  60 s importación) en este entorno; **no medidos en Raspberry Pi 4 física**.
- **Memoria:** en la medición de importación a escala, el proceso servidor de la copia
  partió de **114 900 kB de RSS**; el muestreo de `VmRSS` cada 10 ms durante validación
  y confirmación registró un máximo de **120 600 kB** (**+5 700 kB ≈ 5,6 MB** de pico
  adicional) y `VmHWM` pasó de **116 920 kB** a **121 040 kB**. En el flujo completo
  previo, el RSS tras la validación fue **121 620 kB** (`VmHWM` 123 284 kB). Todo queda
  muy por debajo del pico adicional de 300 MB de RNF-2; se documenta como medición del
  entorno WSL2, no como perfilado continuo en la Raspberry Pi 4.
- **Compilación y suite final:** `uv run reflex compile` terminó con éxito
  (`Success: App compiled successfully`) y `uv run pytest -q` quedó en **836 passed**
  tras aplicar las correcciones posteriores a la revisión; la matriz de trazabilidad
  sigue en `tests/test_trazabilidad_004.py`.

## Limitaciones declaradas (resumen)

1. El MCP `chrome-devtools` no es operativo en este entorno; la validación se realizó
   con Chrome real vía CDP, igual que en las specs 002 y 003.
2. La vista móvil es emulación de viewport (`mobile=false`, 375×812), no un
   dispositivo móvil físico ni gestos táctiles reales.
3. Las mediciones de RNF-2 se hicieron en WSL2 + Chrome Windows headless, no en la
   Raspberry Pi 4 física; los valores se presentan como entorno equivalente.
4. La memoria se midió como RSS/VmHWM del proceso servidor de la copia; en la
   importación a escala se muestreó `VmRSS` cada 10 ms, pero no es un perfilado
   continuo de toda la sesión ni en la Raspberry Pi 4.
5. Las 20 entradas antiguas de paginación se añadieron sintécticamente a la copia
   aislada para probar la paginación y la exportación completa de la bitácora; el resto
   de los datos escritos se generó mediante la UI sobre la copia aislada.
6. El clic fuera no cierra `rx.alert_dialog` (comportamiento modal de Radix); Escape y
   «Cancelar» sí cierran, y la acción destructiva solo se ejecuta con confirmación.
7. La prueba de `localStorage` bloqueado se hizo con Chrome/CDP en la copia aislada y
   con `Storage.prototype.getItem/setItem/removeItem` lanzando para `localStorage`
   (no para `sessionStorage`); no se probó en un navegador con cookies de terceros
   deshabilitadas de forma nativa.
