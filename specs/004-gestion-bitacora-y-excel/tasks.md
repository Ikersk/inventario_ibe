# Tareas 004 — Gestión del inventario: escrituras, bitácora y Excel

Organizadas en **4 hitos numerados** dentro de la spec 004 (justificación en
`plan.md` §6.12). Orden de dependencia: cada tarea termina con `uv run pytest` en
verde (590 pruebas existentes + las nuevas) y cada hito es un punto de revisión
demostrable. Tiempo estimado por tarea: 20–30 min; total ≈ 7–8 h de implementación
más la validación con Chrome real vía CDP del hito 4.

## H1 — Esquema, responsable y bitácora

- [x] **T1. Esquema y migración idempotente.** RF-38
  - En `models.py`: `stock_minimo: Mapped[float | None]` en `Reactivo`; clases
    `HistorialCambio` (fecha_hora, responsable, tipo_accion, tipo_registro,
    nombre_registro, impacto) y `Responsable` (nombre único). En `db.py`:
    `migrar_esquema()` (create_all + `ALTER TABLE ... ADD COLUMN stock_minimo REAL`)
    invocada por `init_db`, y `_ESQUEMA_HEREDADO_REACTIVO` ampliado con la columna.
  - Hecho cuando: `tests/test_migracion.py` en verde — una BD temporal legada con
    filas conserva sus conteos tras migrar, gana la columna (NULL en precargados) y
    las dos tablas; una segunda ejecución no cambia nada; `reiniciar_esquema`
    acepta la BD migrada.
- [x] **T2. Impactos de bitácora puros con «hoy» como parámetro.** RF-5, RF-6
  - `gestion/bitacora.py`: tipos de acción (lista cerrada), `impacto_creacion`,
    `impacto_edicion` (solo campos modificados, anterior → nuevo),
    `impacto_descuento`, `impacto_eliminacion` con `instantanea`,
    `impacto_importacion`; sin reloj ni estado global.
  - Hecho cuando: `tests/test_gestion_bitacora.py` en verde con un caso por tipo de
    acción, verificando el texto legible en español y que `hoy` entra por parámetro.
- [x] **T3. Escritura transaccional: responsables y bitácora.** RF-2, RF-5, RF-8
  - `escritura.py`: `agregar_responsable(nombre, hoy)` (valida 1–60, unicidad),
    `listar_responsables`, y `registrar_bitacora(...)` dentro de la misma
    transacción del cambio; único módulo con `commit`.
  - Hecho cuando: `tests/test_escritura.py` (parte responsables/bitácora) en verde —
    alta válida persiste y queda seleccionable, nombre vacío/largo rechazado sin
    escribir, duplicado rechazado, la entrada de bitácora persiste tras reiniciar
    sesión y es de solo anexar.
- [x] **T4. Estado del responsable y selector en sidebar/drawer.** RF-1 a RF-4
  - `estado.py`: campos y eventos de responsable (selección, alta, restauración al
    recargar validando contra la tabla, recuerdo por navegador tolerante a
    almacenamiento bloqueado); bloqueo de escrituras sin responsable.
    `components/selector_responsable.py`; integración en `layout.py` (pie del
    sidebar y drawer).
  - Hecho cuando: `tests/test_estado_gestion.py` (parte responsable) en verde y
    `tests/test_componentes_aislamiento.py` sigue en verde; el selector aparece en
    escritorio y drawer con la acción de agregar nombre.
- [x] **T5. Vista «Historial de Cambios» y navegación.** RF-7, RF-8
  - `components/historial.py` (lista paginada de 25, más reciente primero, estado
    vacío en español) + `estado.py` (`cargar_historial`, paginación) + tercera
    sección en `layout.py` (sidebar y drawer) con su contador.
  - Hecho cuando: `tests/test_estado_gestion.py` (parte historial) en verde —
    paginación correcta con entradas sintéticas, orden inverso, estado vacío sin
    errores; la sección navega desde escritorio y drawer.

## H2 — CRUD, descuento y desplegables extensibles

- [x] **T6. Validación de formularios y aritmética de consumo.** RF-12, RF-13, RF-17, RF-23
  - `gestion/validacion.py` (gramáticas de `ingesta` reutilizadas; errores por campo
    en español; nombre/zona y título obligatorios) y `gestion/consumo.py`
    (`Decimal(str(...))`, rechazo de exceso con cantidad disponible).
  - Hecho cuando: `tests/test_gestion_validacion.py` y `tests/test_gestion_consumo.py`
    en verde (casos del plan: `-3`, `2.0`, NFPA `5`, `1 234` rechazados; `2,5`/`1e3`
    aceptados; `Puro` sin valor; exceso → error con disponible, nunca negativo).
- [x] **T7. Catálogos puros y componente `extensible_select`.** RF-20 a RF-22
  - `gestion/catalogos.py` (normalización, deduplicación, sugerencias NFPA OX/W/SA) y
    `components/extensible_select.py` («+ Agregar nuevo…», tokens de tema,
    parametrizado y aislado).
  - Hecho cuando: `tests/test_gestion_catalogos.py` en verde (alta, dedupe con
    existente, vacío rechazado, sugerencias NFPA) y `tests/test_componentes_aislamiento.py`
    extendido verifica que `extensible_select` no importa models/estado/consulta.
- [x] **T8. CRUD transaccional con bitácora.** RF-14, RF-15, RF-16, RF-19
  - `escritura.py`: `crear_*`, `editar_*` (solo diff; sin cambios → no escribe ni
    bitacora), `eliminar_*` (instantánea) con la entrada de bitácora en la misma
    transacción y rollback ante fallo.
  - Hecho cuando: `tests/test_escritura.py` (parte CRUD) en verde — cada operación
    deja exactamente una entrada con el impacto de RF-6; edición sin cambios no
    bitacora; eliminación conserva la instantánea; un fallo inyectado deja la BD sin
    cambios parciales.
- [x] **T9. Formularios y acción «+ Nuevo» en la barra de acciones.** RF-9 a RF-11, RF-23
  - `components/formulario.py` (reactivo y biblioteca; extensibles, unidades fijas,
  NFPA, stock mínimo, errores por campo) + botón «+ Nuevo» en `paginas/reactivos.py`
  y `paginas/biblioteca.py` + eventos de estado; la ficha gana el botón «Editar»
  (apertura precargada) y el bloque «Stock mínimo».
  - Hecho cuando: `tests/test_estado_gestion.py` (parte formularios) en verde —
  guardar válido crea y recarga conservando filtros; guardar inválido muestra los
  errores por campo en español sin tocar la BD; biblioteca crea con
  `estado_prestamo` disponible y sin campos de reactivo.
- [x] **T10. Diálogo de confirmación y flujo «Eliminar».** RF-16
  - `components/dialogo_confirmacion.py` (`rx.alert_dialog` parametrizado, texto
    que nombra el registro, Escape/clic fuera cancelan) + eventos
    `pedir/confirmar/cancelar_eliminacion` enlazados a `escritura.eliminar_*`.
  - Hecho cuando: `tests/test_estado_gestion.py` (parte eliminación) en verde —
    confirmar elimina, cierra la ficha, actualiza contadores y bitacora con la
    instantánea; cancelar no cambia nada.
- [x] **T11. Flujo «Descontar consumo».** RF-17, RF-18
  - `components/descuento.py` (unidad del registro visible, validación en vivo) +
    eventos `abrir/aplicar/cancelar_descuento` que usan `gestion.consumo` y
    `escritura`; botón solo en fichas de reactivo.
  - Hecho cuando: `tests/test_estado_gestion.py` (parte descuento) en verde —
    descuento válido actualiza cantidad y bitacora (anterior/descontada/resultante);
    exceso rechazado con la cantidad disponible; sin cantidad definida no permite;
    biblioteca no muestra el botón.

## H3 — Alertas y exportación

- [x] **T12. Alertas de stock: lógica, tokens y etiqueta en tabla y ficha.** RF-24 a RF-26
  - `gestion/alertas.py` + 6 tokens ámbar/rojo en `tema.py` (AA ambos modos,
    amplían `tests/test_tema_contraste.py`) + `components/alerta_stock.py` aislado
    en tabla y ficha + interruptor «Solo stock bajo» en `components/filtros.py`
    con conjunción y apagado por «Limpiar filtros».
  - Hecho cuando: `tests/test_gestion_alertas.py` en verde (regla RF-24 completa),
    `tests/test_tema_contraste.py` ampliado en verde (≥4.5:1 ambos modos) y
    `tests/test_componentes_aislamiento.py` cubre `alerta_stock`.
- [x] **T13. Exportación `.xlsx` en streaming.** RF-27 a RF-30
  - `gestion/exportacion.py`: columnas por vista (reactivos + stock mínimo +
    estado de alerta; biblioteca; historial), `Workbook(write_only=True)`, celdas
    numéricas sin redondeo, ausentes vacíos, archivo temporal nuevo bajo
    `data/.temporales/`.
  - Hecho cuando: `tests/test_exportacion.py` en verde — libro reabrible con
    OpenPyXL con los conteos y columnas esperados, encabezados idénticos a los
    alias de importación (round-trip), vista filtrada y 0 filas sin error.
- [x] **T14. Botones «Exportar .xlsx» y descarga por vista.** RF-27, RF-28, RF-29, RF-31
  - Eventos `exportar_reactivos/biblioteca/historial` en `estado.py` sobre la vista
    filtrada vigente (sin responsable, sin bitácora) + botones en las tres secciones
    + limpieza de temporales tras descargar y al iniciar.
  - Hecho cuando: `tests/test_estado_gestion.py` (parte exportación) en verde —
    exporta la vista filtrada (con «Solo stock bajo» activo, la lista de
    reposición), nunca toca el libro original ni genera entrada de bitácora.

## H4 — Importación y cierre

- [x] **T15. Lectura del lote y detección de duplicados.** RF-33, RF-34
  - `gestion/importacion.py` (formato simple de una fila: hojas y encabezados
    recortados, alias = columnas de exportación, derivadas/canónicas ignoradas,
    no conformes conservados con etiqueta y aviso, filas sin nombre → aviso,
    resumen con categorías, taxonomía confirmada/cancelada/abortada, límite
    defensivo de tamaño) + `gestion/duplicados.py` (criterios de la spec).
  - Hecho cuando: `tests/test_importacion.py` (parte lectura) y
    `tests/test_gestion_duplicados.py` en verde — libros sintéticos de
    `conftest.crear_libro`: válidos, abortos con causa (archivo/hoja/columna/sin
    registros), no conformes conservados, duplicados nombre+zona+ubicación y
    título+autor+código contra existentes y dentro del lote.
- [x] **T16. Inserción atómica del lote confirmado.** RF-35, RF-36
  - `escritura.confirmar_importacion(resumen, responsable, hoy)`: una transacción
    con todos los INSERT y la entrada de bitácora de importación; cancelada y
    abortada no escriben ni bitacoran.
  - Hecho cuando: `tests/test_escritura.py` (parte lote) y `tests/test_importacion.py`
    (parte atomicidad) en verde — confirmar inserta todo y registra exactamente una
    entrada; cancelar no escribe nada; un fallo inyectado a mitad no deja estado
    parcial.
- [x] **T17. Flujo UI de importación.** RF-32, RF-33, RF-34
  - `components/importar.py` (subir → resumen con categorías → confirmar/cancelar,
    requiere responsable) + eventos de estado + botón «Importar .xlsx» en las dos
    secciones de inventario (procesa ambas hojas).
  - Hecho cuando: `tests/test_estado_gestion.py` (parte importación) en verde —
    sin responsable bloquea con mensaje en español; archivo inválido aborta con
    causa sin escribir; confirmar con duplicados los conserva; cancelar no escribe.
- [x] **T18. Cierre: trazabilidad, regresión y evidencia de validación.** RF-39, criterios 9 a 12
  - `tests/test_trazabilidad_004.py` (matriz RF ↔ prueba), corrida completa
    `uv run pytest -q` en verde (590 + nuevas), verificación con Chrome real vía
    CDP de los flujos de responsable, CRUD, descuento, alertas, historial,
    exportación e importación en escritorio y móvil 375 px, modo claro y oscuro
    (0 errores de consola, sin scroll horizontal), evidencia `E-BIT-*` con
    limitaciones declaradas, y actualización de `MEMORY.md`.
  - Hecho cuando: matriz completa sin RF huérfanos, suite entera en verde,
    evidencia documentada en `specs/004-gestion-bitacora-y-excel/` y `MEMORY.md`
    actualizado con el estado y las decisiones del hito.

## Nota posterior a la revisión (@reviewer)

- **2026-12-31 — Correcciones aplicadas sin reabrir T1–T18:** migración idempotente
  sin escrituras al arrancar (`cargar_inventario`), limpieza de temporales solo
  antiguos, comprobación de tamaño antes de importar, descarga restringida por nombre
  y operativa en dev con backend separado (URL absoluta vía `router.headers` +
  `rx.call_script` + `StreamingResponse`), prueba CDP con `localStorage` bloqueado
  (wrapper `getItem` de `tema.py`), sección `frontend-design` y capturas E-BIT-09
  incorporadas a la validación; `rx.alert_dialog` sin cierre por clic fuera aislado y
  documentado. `uv run pytest -q`: **836 passed**; `uv run reflex compile` OK.
