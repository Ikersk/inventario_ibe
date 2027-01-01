# Tareas 007 — Gestión de catálogos y responsables

Organizadas en **4 hitos** dentro de la spec 007. En cada tarea primero las pruebas (en
rojo) y después el código; cada tarea termina con `uv run pytest -q` en verde (1029
pruebas existentes con las adaptaciones autorizadas en RNF-7 + las nuevas). Tiempo
estimado: 20–30 min por tarea; total ≈ 5–6 h más la validación CDP final. El **H4**
(T11–T13) recoge el cambio visual posterior aprobado (solo presentación, sin lógica de
negocio).

Dependencias: **H1** (T1–T3) es la base pura y de escritura; **H2** (T4–T8) consume
esa base; **H3** (T9–T10) cierra regresión y validación; **H4** (T11–T13) es el ajuste
visual posterior. Las tareas indican sus dependencias y cuáles pueden paralelizarse.

## H1 — Núcleo puro y escritura transaccional

- [x] **T1. Catálogos puros: identidad, grafía representativa, renombrado y bitácora.**
  RF-2, RF-3, RF-4, RF-9, RF-10, RF-12, RF-13, RF-14, RF-18 (parte pura de zonas
  canónicas y etiquetas), RF-23, RNF-6.
  - Archivos: `inventario_ibe/gestion/catalogos.py` (metadatos de los 8 catálogos,
    identidad/clase por catálogo, representativa más frecuente con empate por `id`,
    conteo de variantes, orden, `evaluar_renombrado` con duplicado/corrección de
    grafía/«Puro», canónicas y etiqueta de coincidencia, `es_puro_unidad`),
    `inventario_ibe/gestion/bitacora.py` (`TIPOS_ACCION` con «edición de catálogo»,
    `impacto_catalogo`, `datos_entrada_catalogo`).
  - Pruebas: `tests/test_gestion_catalogos.py` (adaptar
    `test_opciones_catalogo_preserva_la_grafia_del_primer_valor` a la grafía
    representativa y añadir casos de identidad con tildes, independencia de catálogos,
    conteo sumado, orden, renombrado, Puro y ciclo inverso, etiquetas/canónicas),
    `tests/test_gestion_bitacora.py` (nueva entrada de catálogo y campos).
  - Hecho cuando: `uv run pytest -q tests/test_gestion_catalogos.py
    tests/test_gestion_bitacora.py` en verde y `uv run pytest -q` completo en verde.
- [x] **T2. Unidades abiertas en validación e intercambio `.xlsx`.**
  RF-21, RF-22 (parte de no conversión), RF-23, RF-24, RF-25, RNF-6, RNF-7.
  - Archivos: `inventario_ibe/gestion/validacion.py` (validación abierta de unidad,
    espacios/vacío como ausencia, Puro normalizado con valor numérico rechazado;
    alias heredados de listas hasta T7), `inventario_ibe/gestion/importacion.py`
    (unidades como texto normalizado abierto, vacío/solo espacios ausente, «Puro»
    detectado por texto normalizado, sin no conformes por unidad).
  - Pruebas: `tests/test_gestion_validacion.py` (actualizar rechazos de
    `litros`/`ML`/`m`, añadir unidades abiertas/Puro), `tests/test_importacion.py`
    (actualizar `gal`/`desconocida` como unidades aceptadas y detección exacta de
    «Puro»), `tests/test_exportacion.py` (round-trip de unidades abiertas, ausencia y
    sin conversión).
  - Depende de: T1. Hecho cuando: pruebas de validación, importación y exportación en
    verde con sus contratos actualizados y `uv run pytest -q` completo en verde.
- [x] **T3. Escritura transaccional de catálogo y responsables.**
  RF-3, RF-4, RF-11, RF-12, RF-13, RF-14, RF-22, RF-23, RF-28, RF-30, RF-32, RNF-6,
  RNF-7, RNF-8.
  - Archivos: `inventario_ibe/gestion/responsables.py` (nuevo: normalización, clave,
    validación 1–60/duplicados y mensaje de eliminación con activo/entradas),
    `inventario_ibe/escritura.py` (`renombrar_valor_catalogo` con evaluación pura,
    transacción única y bitácora en el mismo `commit`; `buscar_responsable`;
    `renombrar_responsable`; `eliminar_responsable`; `contar_entradas_responsable`;
    `TIPOS_REGISTRO` admite «catálogo»). Sin cambios de esquema.
  - Pruebas: `tests/test_escritura.py` (renombrado de catálogo: actualiza solo el
    campo, rechazos sin escritura, rollback, bitácora con campos de RF-12, no
    conversión de cantidades/stock; responsables: búsqueda, renombrado sin duplicados,
    eliminación sin bitácora, conteo de entradas), `tests/test_migracion.py`
    (comprobación de esquema sin tablas/columnas nuevas).
  - Depende de: T1, T2. Hecho cuando: pruebas nuevas y existentes de escritura y
    migración en verde, `uv run pytest -q` completo en verde y `git diff --stat` no
    toca `models.py`/`db.py`.

## H2 — Consulta, estado e interfaz

- [x] **T4. Consulta pura: KPI dinámicas, ubicaciones agrupadas, filtros activos y
  filtros renombrados.**
  RF-15, RF-18, RF-19, RF-26 (criterio puro), RF-31 (sin cambio), RNF-6, RNF-7.
  - Archivos: `inventario_ibe/consulta/filtros.py` (`SECCION_CATALOGOS`;
    `AgregadosReactivos(total, zonas)` dinámico con orden canónico por identidad de
    catálogo y tildes significativas; `opciones_ubicacion` con `valor` de par
    zona-ubicación, multi-zona y etiquetas `mesón`/`ubicación`;
    `seleccionar_ubicacion` por par; `hay_filtros_activos_reactivos/biblioteca`;
    `actualizar_filtros_tras_renombrado`). Ajuste mínimo de consumo en
    `inventario_ibe/estado.py` (`total_reactivos`, `kpis_reactivos`,
    `ubicaciones_reactivos`/`grupos_ubicacion_reactivos`, valor de par en
    `seleccionar_ubicacion_reactivos`) para mantener la suite en verde.
  - Pruebas: `tests/test_filtros.py` (actualizar
    `test_agregados_reactivos_incluye_zonas_en_cero`; añadir KPI dinámicas, canónicas
    con tilde, ubicaciones repetidas entre zonas, etiquetas de coincidencia, filtros
    activos con búsqueda de solo espacios/Total/Todas/apagados/inventario vacío,
    actualización de filtros tras renombrar), `tests/test_estado_recarga.py`
    (actualizar expectativa de `kpis_reactivos[1]`/Estantes 0 y cuatro tarjetas fijas
    a KPI dinámicas).
  - Depende de: T1. Paralelizable con: T2/T3 si se respeta la interfaz pura. Hecho
    cuando: `test_filtros.py` y `test_estado_recarga.py` adaptados en verde y
    `uv run pytest -q` completo en verde.
- [x] **T5. Estado: sección Catálogos, renombrado, responsables y vigencia del
  responsable activo.**
  RF-1, RF-5, RF-6, RF-7, RF-8, RF-9, RF-10, RF-11, RF-12, RF-13, RF-14, RF-15,
  RF-16, RF-17, RF-19, RF-23, RF-26 (variables habilitado), RF-27, RF-28, RF-29,
  RF-30, RF-32, RNF-6, RNF-7, RNF-8.
  - Archivos: `inventario_ibe/estado.py` (`SECCION_CATALOGOS` en `SECCIONES` y
    `cambiar_seccion`/`_asegurar_carga`/`reintentar_seccion_activa`; derivados
    `catalogos_vista`, `catalogos_cargado`, `catalogos_error`, `reintentar_catalogos`;
    campos y eventos del diálogo de renombrado de catálogo; `hay_filtros_reactivos` y
    `hay_filtros_biblioteca`; `catalogo_unidades_cantidad`/`catalogo_unidades_concentracion`
    y `_opciones_catalogo_campo` con unidades; `_registro_historial` con tipo
    «Catálogo»; diálogos/errores y eventos de renombrar/eliminar responsable; 
    `exigir_responsable_activo` comprueba vigencia con `escritura.buscar_responsable`,
    limpia activo/recordado y muestra el aviso en todas las escrituras; refresco de
    catálogos y filtros tras escrituras).
  - Pruebas: `tests/test_estado_catalogos.py` (nuevo: carga/error/vacío/Reintentar,
    renombrado exitoso/corrección de grafía/duplicado/Puro/inexistente/cancelar/sin
    responsable/error de BD, filtros y páginas tras renombrar, `hay_filtros_*`,
    diálogos de responsable con avisos y actualización de activo/recordado, vigencia
    del responsable en todas las escrituras, refresco tras escritura ordinaria),
    `tests/test_estado_gestion.py` (adaptar fixtures de responsable activo a la
    comprobación en tabla y añadir pruebas de la guardia), `tests/test_estado_recarga.py`
    (refresco de catálogos/KPI).
  - Depende de: T3, T4. Hecho cuando: pruebas nuevas y adaptadas en verde y
    `uv run pytest -q` completo en verde.
- [x] **T6. Componentes: sección «Catálogos», diálogos de gestión y esqueleto.**
  RF-1, RF-2, RF-4, RF-5, RF-7, RF-8, RF-27, RF-28, RF-30, RNF-3, RNF-4, RNF-5,
  RNF-9.
  - Archivos: `inventario_ibe/components/catalogo.py` (nuevo: ocho catálogos en orden,
    valor representativo, conteo, «Renombrar» con `aria-label` que nombra valor y
    catálogo, vacío/error/`Reintentar`, sin «Eliminar»), 
    `inventario_ibe/components/dialogos_gestion.py` (nuevo: diálogos de renombrar
    catálogo, renombrar responsable y eliminar responsable sobre
    `dialogo_confirmacion`, con campo/valores/avisos y botones en español),
    `inventario_ibe/components/dialogo_confirmacion.py` (prop opcional `contenido`),
    `inventario_ibe/components/esqueleto.py` (`esqueleto_catalogos`).
  - Pruebas: `tests/test_catalogo_componentes.py` (nuevo: textos, ausencia de
    «Eliminar», orden, vacío/error, nombres accesibles), 
    `tests/test_componentes_aislamiento.py` (extender a los componentes nuevos y
    props), `tests/test_pulido_interfaz.py` (parte de diálogos/foco si aplica).
  - Depende de: T5 (firmas de props); puede paralelizarse con T7 si se fijan las
    firmas y se coordina el archivo compartido de aislamiento.
- [x] **T7. Componentes: «Limpiar filtros», unidades extensibles, perfil y layout.**
  RF-1, RF-17, RF-20, RF-26, RF-27, RNF-3, RNF-4, RNF-5.
  - Archivos: `inventario_ibe/components/filtros.py` (`boton_limpiar_filtros` con
    `habilitado` y `etiqueta_accesible`), `inventario_ibe/components/formulario.py`
    (unidades con `_campo_extensible`, placeholder «Sin unidad», quitar imports de
    constantes fijas), `inventario_ibe/components/perfil_responsable.py` (acciones
    «Renombrar responsable <nombre>»/«Eliminar responsable <nombre>» y props
    opcionales), `inventario_ibe/components/layout.py` (entrada «Catálogos» en
    sidebar/drawer sin contador y propagación de callbacks al popover en ambas
    instancias).
  - Pruebas: `tests/test_perfil_responsable.py` (acciones/aria y compatibilidad sin
    callbacks), `tests/test_pulido_interfaz.py` (botón deshabilitado/habilitado,
    nombres accesibles, nav «Catálogos», campos de unidad), 
    `tests/test_componentes_aislamiento.py` (ampliar si T6 no lo hizo).
  - Depende de: T5 (variables/handlers de estado) y T2 (validación abierta).
    Paralelizable con: T6 si se divide la edición de pruebas de aislamiento. Hecho
    cuando: pruebas de componentes/UI en verde y `uv run pytest -q` completo en verde.
- [x] **T8. Páginas e integración raíz: sección, filtros y diálogos.**
  RF-1, RF-5, RF-6, RF-7, RF-8, RF-26, RF-27, RF-28, RF-30, RNF-3, RNF-4, RNF-5.
  - Archivos: `inventario_ibe/paginas/catalogos.py` (nuevo: título, carga/error/vacío
    con «Reintentar», montaje de `seccion_catalogos`),
    `inventario_ibe/paginas/consulta.py` (rama de sección «Catálogos», montaje en raíz
    de los tres diálogos de gestión y props nuevas de layout),
    `inventario_ibe/paginas/reactivos.py` y `paginas/biblioteca.py` (botón «Limpiar
    filtros» en la barra con habilitado y nombre accesible propio; acción del estado
    vacío condicionada a `hay_filtros_*` con nombre accesible distinto).
  - Pruebas: `tests/test_catalogo_componentes.py` (integración de páginas si aplica),
    `tests/test_pulido_interfaz.py` (barras de filtros, nombres accesibles únicos,
    sección «Catálogos» y diálogos), `tests/test_biblioteca.py` si alguna estructura
    de página se ve afectada, y comprobación de imports/carga de la página.
  - Depende de: T5, T6, T7. Hecho cuando: pruebas de UI/páginas en verde y
    `uv run pytest -q` completo en verde.

## H3 — Cierre, regresión y validación

- [x] **T9. Matrices de trazabilidad, regresión completa e integridad.**
  RF-31, RF-32, RNF-7, RNF-8; verificación de todos los RF.
  - Archivos: `tests/test_trazabilidad_007.py` (nuevo: RF-1 a RF-32 ↔ pruebas,
    RNF-1 a RNF-10 ↔ verificación, sin RF huérfanos), actualización de
    `tests/test_trazabilidad_002.py`, `tests/test_trazabilidad_004.py`,
    `tests/test_trazabilidad_003.py` y `tests/test_trazabilidad_005.py` solo en las
    referencias afectadas; actualización de cualquier prueba de contrato que haya
    quedado pendiente de las citadas en RNF-7; añadir la comprobación de que
    `nro_envases` no influye en la alerta (RF-31) y de que no hay dependencias ni
    cambios de esquema (revisión de `pyproject.toml`, `models.py`, `db.py`).
  - Hecho cuando: `uv run pytest -q` completo en verde con las 1029 pruebas existentes
    (con las adaptaciones autorizadas en RNF-7) más las nuevas; matriz 007 sin RF
    huérfanos; BD real y Excel original intactos (huellas verificadas); sin WAL/SHM ni
    temporales residuales.
  - **Nota de trazabilidad literal (RNF-7, corrección de revisión):** la spec aprobada
    cita dos pruebas con su nombre anterior; no se modifica la spec y este es el mapeo
    nombre citado → nombre vigente en el árbol:
    `tests/test_gestion_catalogos.py::test_opciones_catalogo_preserva_la_grafia_del_primer_valor`
    → `tests/test_gestion_catalogos.py::test_opciones_catalogo_usa_la_grafia_representativa_mas_frecuente`;
    `tests/test_filtros.py::test_agregados_reactivos_incluye_zonas_en_cero`
    → `tests/test_filtros.py::test_agregados_reactivos_solo_incluye_zonas_presentes`.
- [x] **T10. Validación de interfaz con Chrome real (CDP) y cierre de memoria.**
  RNF-3, RNF-4, RNF-5, RNF-9, RNF-10; criterios 1 a 12 en lo visual.
  - Archivos: `specs/007-gestion-catalogos-y-responsables/validacion-chrome-devtools.md`
    (nuevo, claves `E-CAT-01`, `E-CAT-02`, …) y capturas en la carpeta de la spec;
    `MEMORY.md` actualizado al cerrar (estado, decisiones y errores a evitar).
  - Escenarios mínimos: sección «Catálogos» (ocho catálogos, grafía representativa,
    conteo, vacío/error con «Reintentar», sin «Eliminar»), diálogo de renombrar
    catálogo (contenido, cancelar, confirmar, error de duplicado, foco atrapado y
    devuelto), renombrado de catálogo con actualización de tabla/KPI/selector/filtro
    activo, unidades abiertas y «Sin unidad» en formulario, «Limpiar filtros» en barra
    deshabilitado sin filtros y habilitado con filtros (incluido estado vacío con
    nombre accesible distinto), popover de responsable con acciones y diálogos de
    renombrar/eliminar, y aviso de responsable activo caducado en otra sesión; en
    escritorio (1280) y móvil (375), modo claro y oscuro; 0 errores JavaScript de
    consola y `scrollWidth <= innerWidth`, sobre copia aislada `data/.dev`.
  - Depende de: T9. Hecho cuando: evidencia `E-CAT-*` y capturas documentadas con
    limitaciones declaradas; BD real y Excel original con huellas intactas; sin
    procesos ni archivos temporales residuales; `MEMORY.md` actualizado.
  - **Correcciones de revisión (vuelta 1, sin desmarcar tareas):** foco devuelto al
    chip en los diálogos de renombrar/eliminar responsable (medido de nuevo por CDP y
    reflejado en `E-CAT-08`); etiquetas únicas de los ocho catálogos en diálogo y
    bitácora; validación y restablecimiento de filtros obsoletos al renombrar y tras
    recargar escrituras; identidad de catálogo con tildes significativas en filtros,
    tarjetas KPI y alternancia; normalización de catálogo sin retirar la coma final;
    alias de unidades muertos retirados de `gestion/validacion.py`; y mapeo literal
    nombre antiguo → nombre vigente de las dos pruebas citadas por RNF-7 (nota de T9 y
    sección final de `validacion-chrome-devtools.md`).

## H4 — Cambio visual posterior (aprobado)

Solo presentación. No se tocan `inventario_ibe/gestion/*`, `inventario_ibe/escritura.py`,
`inventario_ibe/consulta/*` ni las reglas de `inventario_ibe/estado.py` (las variables
`hay_filtros_reactivos`/`hay_filtros_biblioteca` y `catalogos_vista` ya existen). Las
pruebas de interfaz que fijaban el layout anterior se adaptan conforme a RNF-7, sin
debilitar cobertura; no se modifican pruebas de negocio.

**Aclaración de alcance sobre `estado.py`:** `estado.py` conserva únicamente el ajuste de
mensajes de error de la corrección previa (RF-29) y su prueba
`tests/test_estado_catalogos.py::test_estado_catalogos_error_lectura_al_confirmar_dialogos`,
ajenos a H4; puede separarse en el commit si se desea. H4 no añade lógica en `estado.py`.

- [x] **T11. Popover de responsable compacto y «Limpiar filtros» solo con filtro activo.**
  RF-26, RF-27, RF-28, RF-30, RNF-3, RNF-4, RNF-5, RNF-9.
  - Archivos: `inventario_ibe/components/perfil_responsable.py` (popover con ancho
    mínimo de 260 px y apertura alineada sin recortes/compresión; fila de responsable
    con el nombre seleccionable a la izquierda y las acciones compactas/de icono
    «Renombrar»/«Eliminar» en la misma línea a la derecha conservando `aria-label` con
    el responsable y áreas táctiles 44×44 en móvil; alta «Nombre del responsable» +
    «Agregar» apilada o ensanchada sin cortar el placeholder),
    `inventario_ibe/components/filtros.py` y `inventario_ibe/paginas/reactivos.py`,
    `inventario_ibe/paginas/biblioteca.py` (la acción «Limpiar filtros» de la barra se
    muestra solo con `hay_filtros_reactivos`/`hay_filtros_biblioteca` verdadero y no
    ocupa línea ni espacio cuando está oculta; se conserva la acción del estado vacío
    con su nombre accesible propio y el mismo restablecimiento).
  - Pruebas primero: adaptar `tests/test_perfil_responsable.py` (ancho mínimo 260 px,
    apertura alineada, alta apilada/ensanchada, acciones compactas en la misma fila con
    nombres accesibles y 44×44 en móvil) y `tests/test_pulido_interfaz.py`
    (`test_selector_responsable_sin_estado_duplicado_y_agregar_apilado`,
    `test_boton_agregar_es_secundario_y_fila_compacta` y pruebas de la barra de
    filtros: ausencia de la acción sin filtros activos, sin línea vacía, presencia con
    filtro activo, estado vacío con nombre distinto); comprobar aislamiento en
    `tests/test_componentes_aislamiento.py` sin cambios de imports.
  - Depende de: H3 (T9/T10) para partir de la suite en verde; paralelizable con T12 si
    se coordina la edición compartida de `tests/test_pulido_interfaz.py`. Hecho cuando:
    pruebas adaptadas y nuevas en verde, `uv run pytest -q` completo en verde y el diff
    no toca `gestion/*`, `escritura.py`, `consulta/*` ni reglas de `estado.py`.
- [x] **T12. Vista «Catálogos» con pestañas, filas compactas, esqueleto y sidebar
  homogéneo.**
  RF-1, RF-2, RF-4, RF-5, RF-7, RNF-3, RNF-4, RNF-5, RNF-9.
  - Archivos: `inventario_ibe/components/catalogo.py` (sustituir la rejilla de paneles
    simultáneos por `rx.tabs` con una pestaña por cada uno de los 8 catálogos en el orden
    fijo Zona…Unidad de concentración, pestaña «Zona» por defecto y solo el panel activo;
    filas compactas horizontales `Nombre | N registros | «Renombrar» discreto a la
    derecha`; conservar grafía representativa, conteo, vacío, error/«Reintentar»,
    nombres accesibles únicos y ausencia de «Eliminar»; estado de pestaña local del
    componente sin tocar `estado.py`), `inventario_ibe/components/esqueleto.py`
    (`esqueleto_catalogos()` con barra de pestañas y filas compactas coordinadas, sin
    salto) y `inventario_ibe/components/layout.py` (estado activo de «Catálogos» en
    sidebar/drawer homogéneo con las demás secciones en tokens y señales visuales y
    accesibles, también en modo oscuro).
  - Pruebas primero: adaptar `tests/test_catalogo_componentes.py` (orden fijo de las 8
    pestañas, `rx.tabs`, panel activo único —incluida la comprobación de que un panel
    inactivo no se renderiza visible—, fila compacta con «Renombrar» discreto a la
    derecha, esqueleto de pestañas, sin «Eliminar», textos/accesibilidad) y
    `tests/test_pulido_interfaz.py` (`test_esqueleto_catalogos_coherente_y_sin_salto` y
    aserciones de rejilla/`REJILLA_CATALOGOS`/esqueleto en rejilla sustituidas por
    pestañas y filas compactas; estado activo homogéneo del sidebar en claro y oscuro;
    conservar el resto); mantener `tests/test_componentes_aislamiento.py` sin relajarse
    y actualizar referencias en `tests/test_estado_catalogos.py` solo si cambia algún
    nombre de prueba.
  - Depende de: H3 (T9/T10); paralelizable con T11 coordinando `tests/test_pulido_interfaz.py`.
    Hecho cuando: pruebas adaptadas y nuevas en verde, `uv run pytest -q` completo en
    verde y el diff no toca `gestion/*`, `escritura.py`, `consulta/*`, `estado.py` ni
    datos/esquema/dependencias.
- [x] **T13. Regresión completa, trazabilidad y validación CDP del cambio visual.**
  RNF-3, RNF-4, RNF-5, RNF-7, RNF-9, RNF-10; criterios 1, 7, 8, 11 y 12 en lo visual.
  - Archivos: `tests/test_trazabilidad_007.py` (actualizar referencias si cambian
    nombres de prueba de interfaz; mantener RF/RNF cubiertos y sin huérfanos),
    `specs/007-gestion-catalogos-y-responsables/validacion-chrome-devtools.md` y
    capturas en la carpeta de la spec (nuevas claves `E-CAT-*` o sección del cambio),
    `MEMORY.md` (≤ ~50 líneas, estado y decisiones del ajuste).
  - Validación: `uv run pytest -q` completo en verde; Chrome real vía CDP en escritorio
    (1280) claro/oscuro y móvil (375) sobre copia aislada `data/.dev`: pestañas de los 8
    catálogos en orden fijo con una sola activa y filas compactas, esqueleto de pestañas
    sin salto, popover de responsable con ancho mínimo de 260 px, apertura sin recortes
    ni compresión, fila nombre + acciones compactas en la misma línea y alta sin
    placeholder cortado, «Limpiar filtros» oculto sin filtros activos y sin línea vacía
    / visible con filtro activo / acción del estado vacío con nombre accesible propio, y
    estado activo de «Catálogos» en sidebar homogéneo con las demás secciones en ambos
    modos; 0 errores JavaScript en consola y `scrollWidth <= innerWidth`; huellas de BD
    real y Excel original intactas; sin WAL/SHM, `data/.dev`, temporales ni procesos
    residuales.
  - Depende de: T11 y T12. Hecho cuando: suite completa en verde, evidencia CDP y
    capturas documentadas con limitaciones declaradas, referencias de trazabilidad
    actualizadas, huellas intactas y `MEMORY.md` actualizado.
