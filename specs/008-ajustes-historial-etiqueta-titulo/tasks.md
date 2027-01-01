# Tareas 008 — Ajustes del historial, etiqueta «Total» y título destacado

Organizadas en **3 hitos** dentro de la spec 008 (plan:
`specs/008-ajustes-historial-etiqueta-titulo/plan.md`). En cada tarea, primero las
pruebas (en rojo) y después el código; cada tarea termina con `uv run pytest -q` en verde
(1249 pruebas existentes con las adaptaciones autorizadas en RNF-7 + las nuevas). Tiempo
estimado: 20–30 min por tarea; total ≈ 4–5 h más la validación CDP final. Una sola tarea
por llamada.

Dependencias: **H1** (T1–T2) es la base pura y de escritura; **H2** (T3–T7) consume esa
base en consulta, estado, componentes y páginas; **H3** (T8–T9) cierra regresión,
trazabilidad, rendimiento y validación. Ninguna tarea requiere autorización adicional
del usuario: todas usan bases temporales (`tmp_path`, `data/.dev`) y ninguna toca
`data/inventario.db` ni el `.xlsx` original. Solo T9 usa navegador (Chrome real vía CDP).

## H1 — Núcleo puro y escritura transaccional

- [x] **T1. Bitácora pura: tipos cerrados y composición de la entrada de limpieza.**
  RF-12, RF-13, RF-15, RF-16, RF-18, RNF-6, RNF-7. Solo pruebas unitarias.
  - Archivos: `inventario_ibe/gestion/bitacora.py` (`TIPOS_ACCION` con «limpieza de
    historial» al final; `TIPO_ACCION_LIMPIEZA`, `TIPO_REGISTRO_LIMPIEZA`,
    `NOMBRE_REGISTRO_LIMPIEZA`, `LIMPIEZA_PROCEDER`/`LIMPIEZA_VACIO`/`LIMPIEZA_CAMBIO`,
    `MENSAJE_HISTORIAL_VACIO = "El historial ya está vacío."`,
    `MENSAJE_HISTORIAL_CAMBIO = "El historial cambió. Vuelve a intentarlo."`,
    `ResultadoLimpieza`, `impacto_limpieza(total)`, `datos_entrada_limpieza(total)`,
    `evaluar_limpieza_historial(total_actual, conteo_esperado)` según el pseudocódigo
    del plan §3). No cambia ningún impacto existente.
  - Pruebas primero: adaptar
    `tests/test_gestion_bitacora.py::test_tipos_de_accion_son_una_lista_cerrada_en_espanol`
    y añadir en ese archivo casos de `impacto_limpieza` (1 y N),
    `datos_entrada_limpieza` (`tipo_accion` «limpieza de historial», `tipo_registro`
    «historial», `nombre_registro` «Todas las entradas», impacto) y de
    `evaluar_limpieza_historial` (vacío → `VACIO` con mensaje; total con y sin conteo
    esperado coincidente → `PROCEDER` con `total_eliminado = total`; conteo esperado
    distinto → `CAMBIO` con `total_actual` y mensaje).
  - Hecho cuando: `uv run pytest -q tests/test_gestion_bitacora.py` en verde y
    `uv run pytest -q` completo en verde; el diff no toca `escritura.py` ni `estado.py`.

- [x] **T2. Escritura transaccional del vaciado del historial y anotación del modelo.**
  RF-12, RF-13, RF-15, RF-16, RF-17, RF-18, RNF-1, RNF-7, RNF-8. Solo pruebas de
  escritura/BD temporal (sin navegador).
  - Archivos: `inventario_ibe/escritura.py` (`TIPOS_REGISTRO` añade «historial»; nueva
    `limpiar_historial(responsable, hoy, *, conteo_esperado=None, motor=None)` con el
    pseudocódigo del plan §4: `delete(HistorialCambio)` dentro de la transacción y su
    `rowcount` como N, `evaluar_limpieza_historial`, `rollback` en `VACIO`/`CAMBIO`,
    `registrar_bitacora` con `datos_entrada_limpieza` y `commit` único; `ErrorValidacion`
    para responsable inválido), `inventario_ibe/models.py` (solo el docstring de
    `HistorialCambio` y el comentario de `tipo_accion`: ya no dicen «de solo anexar»;
    sin tocar columnas, tipos ni índices).
  - Pruebas primero en `tests/test_escritura.py`: adaptar
    `test_bitacora_es_de_solo_anexar_en_la_api_de_escritura` (admitir el borrado total
    dentro de `limpiar_historial`; seguir prohibiendo `update(HistorialCambio)` y el
    borrado individual) y `test_tipos_de_registro_admiten_catalogo_en_bitacora` (añadir
    «historial»); añadir pruebas de `limpiar_historial`: vacía N entradas y deja
    exactamente 1 con los campos e impacto de RF-12; no toca `Reactivo`,
    `MaterialBibliografico` ni `Responsable`; `conteo_esperado` coincidente procede; no
    coincidente no borra ni escribe y devuelve `total`; historial vacío no escribe ni
    genera entrada; fallo inyectado revierte todo (ni borrado parcial ni entrada nueva);
    responsable inválido lanza `ErrorValidacion` sin escribir.
  - Depende de: T1. Hecho cuando: `uv run pytest -q tests/test_escritura.py` y la suite
    completa en verde; `git diff --stat` no toca `db.py` ni columnas de `models.py`.

## H2 — Consulta, estado, componentes y páginas

- [x] **T3. Tarjetas «Total»: filtros puros y KPI del estado.**
  RF-1, RF-2, RF-3, RF-4, RNF-6, RNF-7. Solo pruebas unitarias/de estado.
  - Archivos: `inventario_ibe/consulta/filtros.py` (`ETIQUETA_TOTAL = "Total"`;
    `TOTAL_BIBLIOTECA`/`TOTAL_REACTIVOS` dejan de actuar como «sin filtro»:
    `hay_filtros_activos_reactivos`/`hay_filtros_activos_biblioteca` solo eximen el valor
    ausente o en blanco; `validar_filtros_vigentes` elimina el trato especial de «Total
    de reactivos»/«Total de Biblioteca» y valida todo texto como valor real;
    `agregados_biblioteca` usa `ETIQUETA_TOTAL` en la entrada 0; nueva
    `nombre_accesible_tarjeta(es_total, tipo_valor, etiqueta, conteo)`),
    `inventario_ibe/estado.py` (`kpis_reactivos` y `kpis_biblioteca` con `es_total` y
    `etiqueta_accesible`; la tarjeta total con `etiqueta = ETIQUETA_TOTAL`).
  - Pruebas primero: adaptar los literales «Total de Biblioteca»/«Total de reactivos»
    de tarjeta y de valor de filtro en `tests/test_filtros.py`,
    `tests/test_estado_catalogos.py` y `tests/test_estado_recarga.py`; añadir en
    `tests/test_filtros.py` casos de «Total» visible, de valor real «Total», «Total de
    reactivos» y «Total de Biblioteca» como filtro activo y validado como cualquier
    valor (si no existe se restablece a sin filtro y página 1),
    `nombre_accesible_tarjeta` (tarjeta total → `None`; zona/categoría normal →
    `None`; zona «Total» → «Zona: Total, N reactivos»; categoría «Total» → «Categoría:
    Total, N materiales bibliográficos») y en estado, KPI con `es_total` y
    `etiqueta_accesible` (incluida una zona o categoría real llamada «Total»).
  - Depende de: T2 (suite en verde). Hecho cuando:
    `uv run pytest -q tests/test_filtros.py tests/test_estado_catalogos.py
    tests/test_estado_recarga.py` y la suite completa en verde.

- [x] **T4. Tarjetas «Total»: componente `kpi` y páginas de Reactivos y Biblioteca.**
  RF-1, RF-2, RF-4, RNF-3, RNF-4, RNF-7. Pruebas de componentes (sin navegador).
  - Archivos: `inventario_ibe/components/kpi.py` (`tarjeta_kpi` con prop opcional
    `etiqueta_accesible`: añade `aria-label` junto a `aria-pressed` solo si no es
    `None`), `inventario_ibe/paginas/reactivos.py` (`_kpi_reactivo` decide icono y
    etiqueta por `kpi["es_total"]`; icono `flask-conical` solo en la tarjeta total,
    `package`/`snowflake`/`table` en las zonas canónicas y sin icono en zonas no
    canónicas; pasa `etiqueta_accesible`), `inventario_ibe/paginas/biblioteca.py`
    (`_kpi_biblioteca` con `rx.cond(kpi["es_total"], _tarjeta("book-open"),
    _tarjeta(None))`, sin comparar textos; pasa `etiqueta_accesible`).
  - Pruebas primero: en `tests/test_estado_gestion.py` (o en
    `tests/test_pulido_interfaz.py` si es donde se inspeccionan las páginas) comprobar
    que `paginas/biblioteca.py` ya no contiene el literal «Total de Biblioteca» y que
    ambas páginas no comparan la etiqueta de la tarjeta, que no hay `aria-label` en la
    tarjeta total, que una zona no canónica no lleva icono, y que `tarjeta_kpi` añade
    `aria-label` solo cuando se le pasa `etiqueta_accesible`; conservar
    `tests/test_pulido_interfaz.py::test_paginas_barras_de_acciones_primario_unico_e_iconos`
    (sigue conteniendo `"book-open"`, `"download"`, `aria-hidden`).
  - Depende de: T3. Hecho cuando: `uv run pytest -q` completo en verde y el diff no toca
    `estado.py`, `consulta/*` ni `gestion/*` (salvo que T3 quedara pendiente de ajuste).

- [x] **T5. Título de la aplicación destacado en barra lateral y cabecera móvil.**
  RF-5, RF-6, RF-7, RNF-3, RNF-4, RNF-5, RNF-7. Pruebas de componentes (la medición
  visual a 1280×800 y 375 px se cierra en T9).
  - Archivos: `inventario_ibe/components/layout.py` (en `barra_lateral` el párrafo del
    título y en `drawer_movil` el `rx.drawer.title` pasan a `font_size:
    var(--tema-texto-nivel-1, 22px)`, `font_weight: var(--tema-peso-semi, 600)`,
    `letter_spacing: -0.02em`, `line_height: 1.2`, conservando color de texto principal,
    `min_width: 0`, `overflow_wrap: anywhere` y padding; `titulo_seccion` gana parámetro
    opcional `id_elemento` que fija el `id` del `h1` solo si se pasa). Sin tokens nuevos
    y sin tocar logos, subtítulo, navegación ni pie.
  - Pruebas primero: nueva prueba en `tests/test_pulido_interfaz.py` (o archivo de layout
    existente) que compruebe que el bloque del título en `barra_lateral` y en
    `drawer_movil` contiene `var(--tema-texto-nivel-1, 22px)`,
    `var(--tema-peso-semi, 600)`, `-0.02em` y `1.2`, que `branding.TITULO_APLICACION`
    sigue siendo el texto y que `titulo_seccion` acepta `id_elemento` sin cambiar su
    llamada por defecto; conservar
    `tests/test_tipografia_ritmo.py::test_peso_600_solo_en_titulos_22_y_contadores_20` en
    verde sin adaptarlo.
  - Depende de: T2 (suite en verde); paralelizable con T3/T4 si se coordina la edición de
    `tests/test_pulido_interfaz.py`. Hecho cuando: `uv run pytest -q` completo en verde y
    `tests/test_branding.py` sin cambios.

- [x] **T6. Estado de la limpieza del historial.**
  RF-9, RF-10, RF-11, RF-12, RF-14, RF-15, RF-16, RF-17, RF-18, RNF-4, RNF-6, RNF-8.
  Pruebas de estado con scripts en subproceso sobre base temporal (sin navegador).
  - Archivos: `inventario_ibe/estado.py` (campos `limpieza_historial_abierta`,
    `limpieza_historial_conteo`, `limpieza_historial_error`, `historial_anuncio`;
    derivados `puede_limpiar_historial` y `limpieza_historial_mensaje`; eventos
    `abrir_limpieza_historial` (abre y luego llama a `exigir_responsable_activo()` para
    que el aviso caiga en `aviso_responsable_modal`), `cancelar_limpieza_historial` y
    `confirmar_limpieza_historial` con los cuatro desenlaces del plan §5; `_ID_TITULO_HISTORIAL
    = "historial-titulo"`; `_hay_dialogo_modal_abierto()` incluye la limpieza;
    `_registro_historial` mapea «historial» → «Historial»; `cambiar_seccion` y
    `cargar_inventario` limpian `historial_anuncio`). Sin `.commit(` en `estado.py`.
  - Pruebas primero en `tests/test_estado_limpieza_historial.py` (nuevo): botón
    habilitado/deshabilitado (`puede_limpiar_historial` con historial vacío, cargado con
    entradas y en error de lectura); abrir con responsable vigente (sin aviso) y sin
    responsable (aviso literal «Selecciona un responsable para realizar cambios.» dentro
    del diálogo, sin abrir el popover) y con responsable caducado (se limpia activo y
    recordado); confirmar sin responsable no escribe y deja el diálogo abierto; confirmar
    con responsable vacía, cierra, recarga (1 fila, página 1, contador 1), deja
    `puede_limpiar_historial` verdadero y `historial_anuncio` con «N entradas eliminadas
    del historial»; conteo cambiado entre abrir y confirmar no escribe, mantiene abierto
    con «El historial cambió. Vuelve a intentarlo.» y actualiza
    `limpieza_historial_conteo`; conteo cambiado a 0 y confirmar con historial vacío
    cierran con «El historial ya está vacío.» y anuncio; error de BD mantiene abierto con
    mensaje en español; `_registro_historial` muestra «Historial: Todas las entradas».
  - Depende de: T2. Paralelizable con T4/T5 si se coordina `tests/test_estado_gestion.py`.
    Hecho cuando: `uv run pytest -q tests/test_estado_limpieza_historial.py` y la suite
    completa en verde; `tests/test_estado_gestion.py::test_estado_define_campos_eventos_y_lectura_de_historial`
    sigue en verde.

- [x] **T7. Componentes y páginas: botón «Limpiar historial», diálogo, región de estado y foco.**
  RF-8, RF-9, RF-10, RF-11, RF-14, RF-15, RNF-3, RNF-4, RNF-5, RNF-7. Pruebas de
  componentes y páginas (la validación visual se cierra en T9).
  - Archivos: `inventario_ibe/components/dialogos_gestion.py` (nueva
    `dialogo_limpiar_historial(abierto, mensaje, aviso, on_confirmar, on_cancelar, *,
    error=None)` sobre `dialogo_confirmacion`: título «Limpiar el historial de cambios»,
    `contenido` con las advertencias de irreversibilidad y de que el inventario no
    cambia, «Limpiar historial» / «Limpiar historial (confirmar)» y «Cancelar» /
    «Cancelar limpieza del historial», `foco_respaldo="#historial-titulo"`),
    `inventario_ibe/paginas/historial.py` (botón secundario «Limpiar historial» en
    `_barra_acciones()` con icono `trash-2` `aria-hidden`, `id="boton-limpiar-historial"`,
    `aria-label="Limpiar historial de cambios"`,
    `disabled=~EstadoConsulta.puede_limpiar_historial`,
    `on_click=EstadoConsulta.abrir_limpieza_historial`; `titulo_seccion("Historial de
    Cambios", id_elemento="historial-titulo")`; región de estado
    `rx.el.p(EstadoConsulta.historial_anuncio, role="status", aria-live="polite")`
    visible solo con anuncio, fuera de la tabla), `inventario_ibe/paginas/consulta.py`
    (monta `dialogo_limpiar_historial` en la raíz con
    `limpieza_historial_abierta`, `limpieza_historial_mensaje`,
    `aviso_responsable_modal`, `confirmar_limpieza_historial`,
    `cancelar_limpieza_historial`, `error=limpieza_historial_error`).
  - Pruebas primero: en `tests/test_pulido_interfaz.py` y/o
    `tests/test_estado_gestion.py`, comprobar los textos, el `aria-label`, el `disabled`
    ligado a `EstadoConsulta.puede_limpiar_historial`, `trash-2` con `aria-hidden`, la
    ausencia de botón primario y de «+ Nuevo» en la barra del historial, la región de
    estado con `role="status"` y `aria-live` en la página del historial, el `id` del
    título, el montaje del diálogo en `consulta.py`, y que
    `components/historial.py` y `components/esqueleto.py` no se modifican (siguen
    pasando `test_componente_historial_es_aislado_tokenizado_y_solo_lectura` y las
    pruebas del esqueleto).
  - Depende de: T5 (`id_elemento`) y T6 (variables y handlers). Hecho cuando:
    `uv run pytest -q` completo en verde y el diff no toca `components/historial.py` ni
    `components/esqueleto.py`.

## H3 — Cierre, rendimiento y validación

- [x] **T8. Trazabilidad, adaptaciones restantes, regresión, integridad y rendimiento.**
  RF-1 a RF-18, RNF-1, RNF-2, RNF-6, RNF-7, RNF-8. Sin navegador.
  - Archivos: `tests/test_trazabilidad_008.py` (nuevo: RF-1 a RF-18 y RNF-1 a RNF-10 ↔
    pruebas y verificaciones, sin RF huérfanos); adaptaciones puntuales en
    `tests/test_trazabilidad_002.py`, `tests/test_trazabilidad_004.py` y
    `tests/test_trazabilidad_007.py`; adaptación de cualquier aserción de contrato
    sustituido que quede pendiente de la lista de RNF-7 (`tests/test_pulido_interfaz.py`,
    `tests/test_estado_gestion.py`); comprobación de que `pyproject.toml`, `db.py` y las
    columnas de `models.py` no cambian y de que no hay dependencias nuevas.
  - Rendimiento (RNF-2): medición con 5.000 entradas sintéticas en una base temporal
    (script de validación, no en la suite) del tiempo de la limpieza con recarga y
    sincronización de estado, y de la vista «Historial de Cambios» cargada; si la vista no
    cumple < 3 s, aplicar la contingencia del plan §7 (que `_leer_historial` lea solo la
    página vigente y el total, sin cambiar esquema) y repetir la medición.
  - Hecho cuando: `uv run pytest -q` completo en verde con las 1249 pruebas existentes
    (más las adaptaciones autorizadas en RNF-7) y las nuevas; matriz 008 sin RF huérfanos;
    `git diff --stat` sin cambios en `db.py`, `gestion/exportacion.py`, `tema.py`,
    `branding.py`, `consulta/datos.py`, `consulta/formato.py`, `components/historial.py`
    ni `components/esqueleto.py`; huellas de la BD real y del Excel original intactas; sin
    WAL/SHM, `data/.dev` ni temporales residuales.

- [x] **T9. Validación con Chrome real (CDP), evidencia y cierre de memoria.**
  RNF-3, RNF-4, RNF-5, RNF-9, RNF-10; criterios 1 a 11 en lo visual y lo medible.
  Requiere navegador (Chrome real vía CDP; el MCP `chrome-devtools` no es operativo en
  este entorno) sobre copia aislada `data/.dev`; no usar la BD real ni el Excel original.
  - Archivos: `specs/008-ajustes-historial-etiqueta-titulo/validacion-chrome-devtools.md`
    (nuevo, claves `E-AJT-01`, `E-AJT-02`, …) y capturas en la carpeta de la spec;
    `MEMORY.md` actualizado al cerrar (breve: ≤ ~50 líneas).
  - Escenarios mínimos: tarjeta «Total» en Reactivos y Biblioteca, más una zona o
    categoría real llamada «Total» (tarjeta propia, sin icono, con nombre accesible
    «Zona: Total»/«Categoría: Total» y filtro activo); título destacado en la barra
    lateral a 1280×800 (logos, título, cuatro botones y pie sin scroll interno) y en la
    cabecera del panel móvil a 375 px, claro y oscuro; botón «Limpiar historial»
    deshabilitado con historial vacío y habilitado con entradas; diálogo con conteo,
    advertencia de irreversibilidad y foco atrapado/devuelto; aviso «Selecciona un
    responsable para realizar cambios.» dentro del diálogo sin responsable activo y flujo
    cerrar → elegir responsable → reabrir → confirmar; confirmación con vaciado, entrada
    «limpieza de historial», vista con 1 fila en página 1, paginación deshabilitada,
    contador del sidebar en 1 y anuncio en la región de estado; cancelar/Escape sin
    cambios; aviso «El historial cambió. Vuelve a intentarlo.» con dos sesiones (se puede
    reproducir con una segunda pestaña sobre la misma copia); 0 errores JavaScript en
    consola y `scrollWidth <= innerWidth`.
  - Depende de: T8. Hecho cuando: evidencia `E-AJT-*` y capturas documentadas con las
    limitaciones del entorno declaradas; huellas de la BD real y del Excel original
    intactas; sin procesos propios vivos (Chrome, `reflex run`), ni `data/.dev`, WAL/SHM
    o temporales; `MEMORY.md` actualizado.
