# Plan 004 — Gestión del inventario: escrituras, bitácora y Excel

Derivado de `specs/004-gestion-bitacora-y-excel/spec.md` (aprobada). RF-1 a RF-39,
RNF-1 a RNF-10. Todo el texto de interfaz y de mensajes en español; sin dependencias
nuevas (OpenPyXL y Reflex ya están); sin Docker; validación final con Chrome real vía
CDP (el MCP `chrome-devtools` no es operativo en este entorno).

## Objetivo

Añadir al sistema de consulta (specs 002/003) las escrituras transaccionales
(responsable activo, bitácora, CRUD, descuento de consumo, alertas de stock) y el
intercambio `.xlsx` (exportación por vista e importación de lotes con formato simple
de una fila), conservando íntegros los datos existentes (493/79) y las 590 pruebas.

---

## 1. Archivos y responsabilidades

### Modificados

| Archivo | Responsabilidad | RF |
|---|---|---|
| `inventario_ibe/models.py` | `stock_minimo: Mapped[float \| None]` en `Reactivo`; clases nuevas `HistorialCambio` y `Responsable` (declarativo, sin `rx.Model`) | RF-23, RF-5, RF-38 |
| `inventario_ibe/db.py` | `migrar_esquema()` idempotente (create_all + `ALTER TABLE reactivo ADD COLUMN stock_minimo REAL` si falta); `_ESQUEMA_HEREDADO_REACTIVO` gana `("stock_minimo", "REAL", 0, 0)` para que `reiniciar_esquema` (seed por consola) siga aceptando la BD migrada | RF-38 |
| `inventario_ibe/estado.py` | Campos y eventos de gestión en `EstadoConsulta` (responsable, formularios, descuento, eliminación, importación, exportación, historial, «Solo stock bajo») | RF-1 a RF-4, RF-9 a RF-19, RF-26, RF-32 |
| `inventario_ibe/tema.py` | 6 tokens nuevos (ámbar y rojo de alerta) con valores AA para ambos modos | RF-25, RNF-4 |
| `inventario_ibe/components/ficha_detalle.py` | Botones «Descontar consumo», «Editar» y «Eliminar» en la ficha; bloque «Stock mínimo»; etiqueta de alerta | RF-17, RF-15, RF-16, RF-23, RF-25 |
| `inventario_ibe/components/filtros.py` | Interruptor «Solo stock bajo» en la barra de filtros de Reactivos | RF-26 |
| `inventario_ibe/components/layout.py` | Tercera sección «Historial de Cambios» en sidebar y drawer; selector de responsable en el pie del sidebar y en el drawer | RF-1, RF-7 |
| `inventario_ibe/components/data_table_shell.py` | Columna/hueco para la etiqueta de alerta junto al stock en la tabla de Reactivos | RF-25 |
| `inventario_ibe/paginas/reactivos.py`, `paginas/biblioteca.py` | Barra de acciones («+ Nuevo», «Importar .xlsx», «Exportar .xlsx») y montaje de formularios, diálogos e importación | RF-9, RF-27, RF-28, RF-32 |
| `tests/conftest.py` | Extender `crear_libro` (o añadir helper) para libros sintéticos del formato simple de una fila | RF-33 |

**No se tocan:** `scripts/seed_excel.py` (sigue siendo la única vía de reemplazo
total), `rxconfig.py`, `data/inventario lab biofisica ibe.xlsx`, `assets/`,
`inventario_ibe/consulta/datos.py` (sigue sin escribir ni hacer `commit`).

### Nuevos

| Archivo | Responsabilidad | RF |
|---|---|---|
| `inventario_ibe/escritura.py` | Todas las escrituras transaccionales (CRUD, descuento, lote, responsables) con la entrada de bitácora **en la misma transacción**; el único módulo con `commit` de la app | RF-2, RF-8, RF-14 a RF-17, RF-19, RF-35, RF-36 |
| `inventario_ibe/gestion/__init__.py` | Paquete de lógica pura (sin `rx`, sin sesiones ORM vivas) | — |
| `inventario_ibe/gestion/bitacora.py` | Composición de impactos e instantáneas con `hoy` como parámetro; tipos de acción | RF-5, RF-6 |
| `inventario_ibe/gestion/validacion.py` | Validación de formularios reutilizando las gramáticas de `ingesta` (cantidad, concentración, envases, NFPA, `Puro`); errores por campo en español | RF-12, RF-13, RF-23 |
| `inventario_ibe/gestion/consumo.py` | Aritmética del descuento con precisión decimal y rechazo de excesos | RF-17 |
| `inventario_ibe/gestion/alertas.py` | `estado_alerta(fila)` (agotado/stock bajo/nada) y filtrado «solo alertas» | RF-24, RF-26 |
| `inventario_ibe/gestion/catalogos.py` | Normalización y deduplicación de valores de catálogo; sugerencias base NFPA (OX, W, SA) | RF-20, RF-21 |
| `inventario_ibe/gestion/duplicados.py` | Detección de duplicados del lote (nombre+zona+ubicación; título+autor+código; ausente compara como ausente) frente a existentes y dentro del lote | RF-34 |
| `inventario_ibe/gestion/importacion.py` | Lectura del formato simple de una fila, avisos, no conformes conservados con etiqueta, resumen previo, taxonomía confirmada/cancelada/abortada | RF-33, RF-34 |
| `inventario_ibe/gestion/exportacion.py` | Generación `.xlsx` en streaming (`write_only`), columnas por vista, celdas numéricas, archivo temporal | RF-27 a RF-30 |
| `inventario_ibe/components/extensible_select.py` | Desplegable extensible reutilizable y aislado («+ Agregar nuevo…») | RF-20 a RF-22 |
| `inventario_ibe/components/formulario.py` | Formularios de creación/edición de reactivo y biblioteca | RF-9 a RF-13, RF-23 |
| `inventario_ibe/components/dialogo_confirmacion.py` | Envoltorio de `rx.alert_dialog` parametrizado (título, mensaje, confirmar/cancelar) | RF-16 |
| `inventario_ibe/components/alerta_stock.py` | Etiqueta «Stock bajo»/«Agotado» aislada y parametrizada | RF-25 |
| `inventario_ibe/components/selector_responsable.py` | Selector de responsable con alta de nombre nuevo | RF-1 a RF-4 |
| `inventario_ibe/components/descuento.py` | Diálogo de descuento de consumo | RF-17 |
| `inventario_ibe/components/historial.py` | Lista paginada de la bitácora (25 por página, más reciente primero) | RF-7 |
| `inventario_ibe/components/importar.py` | Flujo subir → resumen → confirmar/cancelar | RF-32 a RF-36 |

---

## 2. Esquema y migración (RF-38)

```python
class HistorialCambio(Base):
    __tablename__ = "historial_cambio"
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    fecha_hora: Mapped[datetime]          # índice ix_historial_fecha_hora (orden inverso)
    responsable: Mapped[str]
    tipo_accion: Mapped[str]              # creación | edición | descuento | eliminación | importación
    tipo_registro: Mapped[str | None]     # "reactivo" | "bibliográfico" | None (importación)
    nombre_registro: Mapped[str | None]   # nombre o título; None en importación
    impacto: Mapped[str]                  # texto legible en español (gestion.bitacora)

class Responsable(Base):
    __tablename__ = "responsable"
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    nombre: Mapped[str] = mapped_column(unique=True)   # 1 a 60 caracteres normalizados
```

`Reactivo` gana únicamente `stock_minimo: Mapped[float | None]` (RF-23). Ninguna
columna más cambia; no se crea `clasificacion`.

**Migración idempotente** (`db.migrar_esquema(ruta=None)`, invocada por `init_db`):

```
migrar_esquema(ruta):
    motor = engine(ruta)
    Base.metadata.create_all(motor)            # crea historial_cambio y responsable si faltan
    con motor.begin() como txn:
        columnas = PRAGMA table_info(reactivo)
        si "stock_minimo" no está en columnas:
            txn.execute("ALTER TABLE reactivo ADD COLUMN stock_minimo REAL")
```

- `ALTER TABLE ADD COLUMN` no toca filas: los 493/79 quedan intactos y
  `stock_minimo` queda `NULL` en los precargados (RF-38).
- Segunda ejecución no hace nada (verificable).
- `_ESQUEMA_HEREDADO_REACTIVO` se actualiza con la columna nueva para que
  `reiniciar_esquema` —usado por la carga por consola autorizada— siga validando la
  BD migrada en vez de abortar con «esquema heredado inesperado».
- `reemplazar_inventario` del seed inserta sin `stock_minimo` → SQL core asigna
  `NULL`: la recarga por consola sigue funcionando sin tocar `scripts/seed_excel.py`.

---

## 3. Lógica pura (`inventario_ibe/gestion/`, sin `rx` ni ORM vivo)

Estilo idéntico a `consulta/filtros.py`: dataclasses congeladas, entradas por
argumento, salidas deterministas, sin reloj ni estado global.

- **`bitacora.py` (RF-5, RF-6).** `TIPOS_ACCION = ("creación", "edición", "descuento", "eliminación", "importación")`;
  `impacto_creacion(valores, hoy)`, `impacto_edicion(cambios)` (solo campos
  modificados, «campo: anterior → nuevo»), `impacto_descuento(anterior, descontada, resultante, unidad)`,
  `impacto_eliminacion(instantanea)` (copia de todos los campos normalizados),
  `impacto_importacion(nombre_archivo, resumen)`, `instantanea(fila)`.
  **«Hoy» llega siempre como parámetro `datetime`**; ninguna función de impacto lee
  el reloj.
- **`validacion.py` (RF-12, RF-13, RF-23).** Envuelve las gramáticas existentes de
  `inventario_ibe.ingesta` (cantidad numérica simple, concentración, dígitos ASCII
  de envases, NFPA 0–4, `Puro` sin valor) y añade los requisitos de formulario:
  nombre/zona obligatorios (reactivo) y título obligatorio (biblioteca), unidades de
  las listas fijas, `estado_fisico` canónico, `stock_minimo` con la misma gramática
  de cantidad. Devuelve `dict[campo, mensaje_es]` vacío si todo es válido. Nunca
  convierte valores: solo acepta o rechaza.
- **`consumo.py` (RF-17).** `validar_descuento(texto)` (gramática numérica, > 0) y
  `aplicar_descuento(cantidad, descontada)`:
  `float(Decimal(str(cantidad)) - Decimal(str(descontada)))`. La resta decimal exacta
  evita artefactos binarios (p. ej. `500 - 0.1`); se almacena como `float` sin
  redondeo de presentación. `descontada > cantidad` se rechaza devolviendo el error
  en español con la cantidad disponible; el stock nunca queda negativo.
- **`alertas.py` (RF-24, RF-26).** `estado_alerta(fila) -> None | "agotado" | "stock_bajo"`:
  agotado si `cantidad == 0`; stock bajo si `cantidad > 0` y `stock_minimo` definido
  y `cantidad <= stock_minimo`; agotado prevalece. `solo_alertas(reactivos)` para el
  filtrado por conjunción del interruptor (se integra en `filtros.filtrar_reactivos`
  como una condición más de `FiltrosReactivos`).
- **`catalogos.py` (RF-20, RF-21).** `opciones_catalogo(valores)` (no vacíos,
  orden alfabético con `clave_orden` existente), `normalizar_valor_nuevo(texto)`
  (recorte/colapso de espacios; vacío → error en español), `resolver_valor(opciones, texto)`
  (coincidencia tras plegado → usa el existente, sin duplicados),
  `SUGERENCIAS_NFPA = ("OX", "W", "SA")` + `opciones_nfpa(presentes)`.
- **`duplicados.py` (RF-34).** `clave_reactivo(fila) = (plegar(nombre), plegar(zona), ubicacion|None)`;
  `clave_biblioteca(fila) = (plegar(titulo), autor|None, codigo|None)`;
  `detectar_duplicados(lote, existentes)` devuelve la lista de duplicados contra el
  inventario y contra el propio lote. La marca **no** interviene.
- **`importacion.py` (RF-33, RF-34).** `leer_lote(ruta)` con OpenPyXL
  `read_only=True, data_only=True`; nombres de hoja y encabezados recortados con
  `ingesta.texto.clave_columna`; alias de columnas = **las mismas constantes de
  `exportacion`** (round-trip garantizado); columnas derivadas/canónicas (estado de
  alerta, estado de préstamo) ignoradas; opcionales ausentes → `None`;
  desconocidas ignoradas; sin nombre/título → aviso sin registro; no conformes →
  aviso conservado en `observaciones` con la etiqueta de su columna («Cantidad:»,
  «Concentración:», «Stock mínimo:», «Envases:», «NFPA salud/inflamabilidad/reactividad:»),
  en orden fijo documentado. Devuelve
  `ResumenLote(leidas, validas, avisos, duplicados, registros, abortada_causa | None)`.
  Aborta (sin escribir) si: archivo ilegible o > límite defensivo de tamaño, sin
  hoja reconocida, sin columna obligatoria, o sin ningún registro válido.
- **`exportacion.py` (RF-27 a RF-30).** `COLUMNAS_REACTIVOS` (campos normalizados de
  la ficha + `stock_minimo` + `estado_alerta`), `COLUMNAS_BIBLIOTECA`,
  `COLUMNAS_HISTORIAL`; `generar_libro(filas, columnas, hoja, ruta_destino)` en
  streaming con `Workbook(write_only=True)`: números como celdas numéricas (sin
  redondeo), textos como texto, ausentes como celda vacía.

---

## 4. Algoritmos en pseudocódigo

### Bitácora (RF-5, RF-6, RF-36)

```
registrar_en_bitacora(sesion, hoy, responsable, tipo, registro, impacto):
    sesion.add(HistorialCambio(fecha_hora=hoy, responsable=..., tipo_accion=tipo,
                              tipo_registro=..., nombre_registro=..., impacto=...))
    # se llama DENTRO de la misma transacción del cambio; commit único al final

crear_reactivo(datos, responsable, hoy):
    errores = validacion.validar_reactivo(datos)      # RF-12, RF-13
    si errores: devolver errores (sin tocar la BD)
    con fabrica_sesiones() como sesion, sesion.begin():
        fila = sesion.add(Reactivo(**datos))
        registrar_en_bitacora(sesion, hoy, responsable, "creación",
                              "reactivo", datos.nombre, impacto_creacion(datos))
    recargar sección (RF-19)
```

### Descuento (RF-17, RF-18)

```
aplicar_descuento_ui(id, texto_cantidad):
    validar responsable activo (RF-4)
    fila = registro vigente
    si fila.cantidad es None: error en español; no permitir (RF-17)
    descontada = consumo.validar_descuento(texto_cantidad)
    si descontada <= 0 o no numérica: error por campo
    si descontada > fila.cantidad: error «hay X disponible; pide un valor menor o igual»
    resultante = consumo.aplicar_descuento(fila.cantidad, descontada)
    con sesion.begin(): UPDATE reactivo SET cantidad=resultante
                        + bitácora "descuento" (anterior, descontada, resultante, unidad)
    recargar (RF-19); alerta recalculada (RF-24)
```

### Importación (RF-32 a RF-37)

```
procesar_archivo(ruta_subido, existentes):
    si tamaño > LÍMITE_MB: abortada(«archivo»)             # límite defensivo, RNF-2
    resumen = importacion.leer_lote(ruta_subido)           # solo lectura del archivo
    si resumen.abortada: devolver causa en español; NO se escribe ni se bitacora
    devolver resumen (leídas, válidas, avisos, duplicados) # vista de resumen previo

confirmar_importacion(resumen, responsable, hoy):
    validar responsable activo (RF-4)
    con sesion.begin():
        INSERT de todos los registros válidos del lote      # añade: sin UPDATE/DELETE
        registrar_en_bitacora(sesion, hoy, responsable, "importación", None,
                              nombre_archivo, impacto_importacion(resumen))
    recargar ambas secciones (RF-19)
cancelar_importacion(): no escribir nada, sin bitácora (RF-36)
```

### Exportación (RF-27 a RF-31)

```
exportar_vista(filas, columnas, nombre_hoja, hoy):
    destino = dir_temporales / f"inventario-{vista}-{hoy:%Y%m%d-%H%M%S}.xlsx"
    exportacion.generar_libro(filas, columnas, nombre_hoja, destino)   # write_only
    devolver destino → rx.download(ruta)
    tras la descarga y al iniciar la app: borrar temporales de esta sesión (Pi 4, 2 GB)
```

---

## 5. Interfaz

### Estado (`EstadoConsulta`, extendido)

- **Responsable:** `responsable_activo: str | None`, `responsables: list[str]`,
  `responsable_entrada: str`, `responsable_error: str | None`. Eventos:
  `seleccionar_responsable`, `agregar_responsable` (valida 1–60 y delega en
  `escritura`), `restaurar_responsable` (al cargar: valida el nombre recordado
  contra la tabla; si no existe → `None` sin error, RF-3). Recuerdo por navegador:
  variable respaldada por `localStorage` (mecanismo de Reflex o script ligero como
  el del tema de la spec 003; a fijar en implementación, con el mismo tratamiento
  tolerante a almacenamiento bloqueado). Escrituras sin responsable → mensaje en
  español, sin tocar la BD (RF-4).
- **Formularios:** `formulario_abierto`, `formulario_modo` (crear|editar),
  `formulario_origen` (reactivos|biblioteca), `formulario_id`,
  `formulario_campos: dict`, `formulario_errores: dict`. Eventos:
  `abrir_formulario_nuevo`, `abrir_formulario_editar` (precarga desde la ficha),
  `cambiar_campo_formulario`, `guardar_formulario` (valida cliente → revalida en
  `escritura`; si no cambió nada en edición → no escribe ni bitacora, RF-15).
- **Eliminación:** `eliminacion_abierto`, `eliminacion_id`, `eliminacion_nombre`;
  eventos `pedir_eliminacion`, `confirmar_eliminacion`, `cancelar_eliminacion`.
- **Descuento:** `descuento_abierto`, `descuento_id`, `descuento_cantidad`,
  `descuento_error`; eventos `abrir_descuento`, `aplicar_descuento_ui`,
  `cancelar_descuento`.
- **Filtro nuevo:** `r_solo_stock_bajo: bool` dentro de `FiltrosReactivos`
  (conjunción; «Limpiar filtros» lo apaga junto al resto, RF-26).
- **Historial:** `historial_datos`, `historial_cargado`, `historial_error`,
  `h_pagina`; eventos `cargar_historial`, `h_anterior`, `h_siguiente`,
  `h_ir_pagina` (reusa `filtros.paginar` con 25 por página).
- **Importación:** `importacion_paso` (inactivo|resumen|error),
  `importacion_resumen: dict`, `importacion_archivo: str`; eventos
  `seleccionar_archivo` (subida vía el mecanismo de carga de Reflex),
  `procesar_importacion`, `confirmar_importacion`, `cancelar_importacion`.
- **Exportación:** eventos `exportar_reactivos`, `exportar_biblioteca`,
  `exportar_historial` (usan las filas de la vista filtrada vigente; sin
  responsable; sin bitácora, RF-31).
- Tras cada escritura: recargar la sección afectada conservando filtros y ajustando
  página (RF-19); la sección «Historial de Cambios» es tercera sección navegable
  (`SECCION_HISTORIAL`) con contador propio.

### Componentes nuevos e integración

- `extensible_select`: parámetros `(opciones, valor, etiqueta, on_cambio,
  on_agregar, placeholder)`; «+ Agregar nuevo…» abre campo de texto inline; valida
  y deduplica vía `gestion.catalogos`; tokens de tema `var(--tema-...)`; sin
  importar modelos ni estado (prueba de aislamiento extendida).
- `formulario` (reactivo/biblioteca): montado con `extensible_select` (zona,
  categoría, recipiente, ubicación, categoría de Biblioteca y peligro específico
  NFPA con sugerencias OX/W/SA), desplegables fijos de unidad y NFPA, errores por
  campo anunciados, foco visible, usable a 375 px.
- `dialogo_confirmacion`: `rx.alert_dialog` parametrizado; texto que nombra el
  registro y advierte irreversibilidad; Escape/clic fuera cancelan sin cambios.
- `selector_responsable`: en el pie del sidebar y dentro del drawer; alta de nombre
  nuevo con validación; anuncia al activo con `aria-live`.
- `descuento`: diálogo con la unidad del registro visible, validación en vivo y
  rechazo de exceso con la cantidad disponible.
- `alerta_stock`: etiqueta textual ámbar/rojo con `aria-label` «Stock bajo» /
  «Agotado»; aislada y parametrizada.
- `historial`: lista paginada con fecha/hora, responsable, tipo, registro e
  impacto; estado vacío en español; botón «Exportar .xlsx» (única acción de esa
  sección, RF-7/«Barra de acciones»).
- `importar`: subir archivo → resumen con categorías (leídas, válidas, avisos,
  duplicados) → confirmar/cancelar; requiere responsable activo.
- `layout`: tercera entrada de navegación con conteo; selector de responsable;
  el orden del pie del sidebar conserva selector de tema y subtítulo (spec 003).
- `ficha_detalle`: botones de acción (RF-17, RF-15, RF-16), bloque «Stock mínimo»
  y etiqueta de alerta (RF-23, RF-25).

### Tokens de tema nuevos (`tema.py`)

`alerta_ambar_fondo`, `alerta_ambar_texto`, `alerta_ambar_borde`, `alerta_rojo_fondo`,
`alerta_rojo_texto`, `alerta_rojo_borde` (29 → 35 tokens), con valores AA ≥4.5:1
para texto en ambos modos (amplían la matriz de `tests/test_tema_contraste.py`).
La acción destructiva de eliminación usa `alerta_rojo_*`.

---

## 6. Decisiones (con alternativa descartada)

1. **Motor único compartido + `escritura.py` centraliza todos los `commit`.**
   `consulta/datos.py` sigue sin escribir; las sesiones de escritura usan la misma
   fábrica. *Descartada:* motor `mode=ro` separado para lecturas — WAL ya aísla
   lecturas de escrituras y duplicar motores complica el ciclo de vida sin ganar
   seguridad (el `mode=ro` real solo se usó en validación externa de specs previas).
2. **Migración idempotente en `init_db` (create_all + ALTER).** *Descartada:* script
   CLI de migración — exigiría un paso manual en la Pi; el `ALTER` no toca filas y la
   app arranca siempre sobre el esquema correcto (RF-38).
3. **Actualizar `_ESQUEMA_HEREDADO_REACTIVO` en `db.py`.** *Descartada:* dejarlo tal
   cual — la recarga por consola autorizada abortaría al validar la BD migrada
   («esquema heredado inesperado»); es un cambio en `db.py`, no en
   `scripts/seed_excel.py`.
4. **Entrada de bitácora en la misma transacción del cambio.** *Descartada:*
   registrar después del `commit` — permitiría cambios sin rastro o rastros de
   cambios deshechos; RF-5 exige trazabilidad automática.
5. **Tabla `Responsable` propia que solo crece.** *Descartada:* derivar la lista de
   la bitácora — la lista debe existir antes del primer movimiento, la derivación
   es inestable con borrados y no permite unicidad validada en alta.
6. **Responsable activo recordado por navegador (almacenamiento local del cliente)
   y validado contra la tabla al recargar.** *Descartada:* guardarlo en la BD — la
   spec lo define por navegador; el nombre huérfano degrada limpiamente a «sin
   responsable» (RF-3).
7. **Impacto de bitácora como texto legible en español.** *Descartada:* JSON
   estructurado — la vista (RF-7) y la exportación (RF-29) exigen legibilidad
   humana directa; la instantánea de eliminación es texto completo.
8. **Resta del descuento con `Decimal(str(...))` y almacenamiento como `float`.**
   *Descartadas:* resta binaria directa y `math.fsum` — no corrigen artefactos
   como `500 - 0.1 = 499.9…`; el resultado decimal exacto se guarda sin redondeo de
   presentación (RF-17).
9. **Exportación con `Workbook(write_only=True)` a archivo temporal nuevo** bajo
   `data/.temporales/`, limpiado al iniciar la app y tras cada descarga.
   *Descartada:* generar bytes en memoria — pico de RAM inaceptable en la Pi de
   2 GB (RNF-2); *descartada:* multi-hoja única — la spec D-4 fija una descarga
   por vista.
10. **Importación con lector propio del formato simple que reutiliza `ingesta`
    (OpenPyXL `read_only`, `clave_columna`, gramáticas).** *Descartada:* reusar
    `leer_libro` del libro original — implementa encabezados dobles y herencia de
    ubicación, incompatibles con el formato simple de una fila (RF-33).
11. **Extender `EstadoConsulta` en vez de crear un `EstadoGestion` separado.**
    *Descartada:* estado separado — las escrituras deben refrescar
    `reactivos_datos`/`biblioteca_datos`, KPI y ficha del mismo estado; cruzar
    estados complica la sincronización y duplica la carga.
12. **Hitos numerados dentro de una sola spec (ver `tasks.md`).** *Descartada:* una
    lista larga única — sin puntos de verificación intermedios; *descartada:*
    partir en dos specs — el usuario aprobó una spec y los flujos se interconectan
    (la importación usa las columnas de la exportación; las alertas se exportan).

---

## 7. Estrategia de pruebas (`uv run pytest`, sin red, sin tocar el `.xlsx` real)

Estilo yfixtures existentes: BD temporales con `crear_motor`/`init_db` (como
`tests/test_persistencia.py`) y libros sintéticos con `conftest.crear_libro` en
`tmp_path`. Nunca se abre el libro del laboratorio ni `data/inventario.db` real.

| Módulo nuevo | Cobertura |
|---|---|
| `tests/test_migracion.py` | RF-38: BD temporal legada con filas → migrar → conteos intactos, columna/ tablas creadas, `stock_minimo` NULL en precargados; idempotencia (segunda ejecución sin cambios); `reiniciar_esquema` acepta la BD migrada (compatibilidad del seed) |
| `tests/test_gestion_bitacora.py` | RF-5, RF-6: impactos con `hoy` parámetro, diff de edición, instantánea de eliminación, resumen de importación, lista cerrada de tipos |
| `tests/test_gestion_validacion.py` | RF-12, RF-13, RF-23: `-3`, `2.0`, `1e3` en envases, NFPA `5`, `1 234` rechazados por campo en español; `2,5`/`1e3` aceptados; `Puro` sin valor; `stock_minimo` float \| None |
| `tests/test_gestion_consumo.py` | RF-17: descuento válido, exacto a 0, exceso rechazado con cantidad disponible, nunca negativo, sin redondeo de presentación (Decimal) |
| `tests/test_gestion_alertas.py` | RF-24, RF-26: agotado 0; stock bajo `cantidad == stock_minimo`; sin alerta sin cantidad/umbral; agotado prevalece; filtrado solo alertas |
| `tests/test_gestion_catalogos.py` | RF-20, RF-21: alta de valor nuevo normalizado, deduplicación con existente, vacío rechazado, sugerencias NFPA |
| `tests/test_gestion_duplicados.py` | RF-34: nombre+zona+ubicación (ausente como ausente), título+autor+código, contra existentes y dentro del lote, marca no cuenta |
| `tests/test_escritura.py` | RF-2, RF-8, RF-14 a RF-17, RF-19, RF-35, RF-36: CRUD transaccional con bitácora en la misma transacción; edición sin cambios no escribe ni bitacora; eliminación con instantánea; responsables únicos 1–60; fallo inyectado → rollback sin cambios parciales; lote atómico; **solo la importación confirmada registra** (cancelada/abortada no escriben) |
| `tests/test_importacion.py` | RF-32 a RF-37: libros sintéticos de formato simple; hoja única válida; sin hoja/columna obligatoria/sin registros → aborto con causa; encabezados y hojas con espacios finales reconocidos; no conformes conservados con etiqueta y aviso; filas sin nombre → aviso; desconocidas ignoradas; duplicados detectados; resumen previo; cancelar no escribe; reimportar un archivo exportado produce duplicados avisados; el archivo subido no se modifica |
| `tests/test_exportacion.py` | RF-27 a RF-31: libro reabrible con OpenPyXL, encabezados = alias de importación (round-trip), celdas numéricas sin redondeo, ausentes vacíos, vista filtrada (incl. solo stock bajo) y 0 filas, nombres de archivo nuevos |
| `tests/test_estado_gestion.py` | RF-1 a RF-4, RF-19, RF-26: bloqueo de escrituras sin responsable, alta y selección de responsable, «Limpiar filtros» apaga «Solo stock bajo», recarga tras escritura conservando filtros |
| `tests/test_trazabilidad_004.py` | Matriz RF ↔ prueba (estilo de `test_trazabilidad_002/003`); criterios 9 y 12 |
| `tests/test_componentes_aislamiento.py` (extender) | RF-22, RF-25: `extensible_select` y `alerta_stock` sin importar models/estado/consulta |
| `tests/test_tema_contraste.py` (extender) | RNF-4: 6 tokens nuevos con AA ≥4.5:1 en ambos modos |

Regresión: las 590 pruebas existentes siguen en verde; ninguna tarea cierra con
tests en rojo. Validación de interfaz (criterio 10) con Chrome real vía CDP,
evidencia `E-BIT-*` en `specs/004-gestion-bitacora-y-excel/`, con limitaciones
declaradas.

---

## 8. Trazabilidad RF ↔ plan

| RF | Partes |
|---|---|
| RF-1 a RF-4 | §5 estado (responsable), `selector_responsable`, `layout`, `escritura` (responsables), tests estado |
| RF-5, RF-6 | `gestion/bitacora`, `models.HistorialCambio`, `escritura` |
| RF-7, RF-8 | `components/historial`, `layout`, `escritura` (solo anexar) |
| RF-9 a RF-13 | `components/formulario`, `gestion/validacion`, estado |
| RF-14, RF-15 | `escritura` (crear/editar con diff), estado |
| RF-16 | `dialogo_confirmacion`, `escritura` (eliminar + instantánea) |
| RF-17, RF-18 | `gestion/consumo`, `components/descuento`, `escritura` |
| RF-19 | eventos de recarga en `estado` |
| RF-20 a RF-22 | `gestion/catalogos`, `extensible_select` |
| RF-23 | `models.stock_minimo`, formulario, ficha (bloque) |
| RF-24 a RF-26 | `gestion/alertas`, `alerta_stock`, `tema` tokens, `components/filtros` |
| RF-27 a RF-31 | `gestion/exportacion`, eventos de exportación |
| RF-32 a RF-37 | `gestion/importacion`, `gestion/duplicados`, `components/importar`, `escritura` |
| RF-38 | §2 migración, `db.py` |
| RF-39 | Sin cambios en `consulta/datos.py`/eventos de consulta (regresión) |
| RNF-1 a RNF-10 | §4 (límites RNF-2 en importación/exportación), §5 tokens, §7 pruebas, criterio 10 (Chrome CDP) |

## 9. Riesgos y notas de implementación

- **La migración toca la BD real** (ALTER inofensivo + dos tablas vacías) en el
  primer arranque tras desplegar; los 493/79 quedan intactos y `seed_excel.py` no se
  toca, pero `db.py` valida el esquema heredado ampliado. Hacer copia de seguridad
  de `data/inventario.db` antes del primer arranque es prudencia barata.
- APIs de Reflex a verificar en implementación: subida de archivos para la
  importación y respaldo `localStorage` del responsable (alternativa: script
  cliente ligero como el del tema, spec 003).
- Bitácora y responsables crecen sin purga (fuera de alcance de la spec): no
  inventar retención.
- La exportación materializa un archivo temporal: limpiarlo tras la descarga y al
  iniciar para no acumular en la tarjeta SD de la Pi.
