# Tareas — Spec 002: Consulta, búsqueda y filtros del inventario

Plan: `specs/002-consulta-y-filtros/plan.md`. Spec: `specs/002-consulta-y-filtros/spec.md`
(aprobada). Cada tarea es incremental, de alcance acotado (20–30 min orientativos) y debe
terminar con `uv run pytest` en verde. Las pruebas primero en la lógica pura. No se añaden
dependencias ni se modifican `models.py`, `db.py`, `rxconfig.py`, `pyproject.toml`,
`scripts/seed_excel.py`, `assets/`, `data/inventario.db` ni el Excel original.

Las tareas de UI pura (T6–T9) no exigen `pytest` nuevo si no hay lógica nueva: su
verificación es con el MCP `chrome-devtools` y evidencia documentada (RNF-8b, RNF-9). La
suite completa debe seguir en verde al cerrar cada tarea.

- [x] **T1. Base pura: branding, normalización y formatos (con pruebas).**
  RF-1 a RF-4, RF-19 a RF-21, RF-27, RF-31 a RF-36, RF-39, RF-40, RF-44; RNF-6, RNF-7.
  Archivos: `inventario_ibe/branding.py`, `inventario_ibe/consulta/__init__.py`,
  `inventario_ibe/consulta/normalizacion.py`, `inventario_ibe/consulta/formato.py`,
  `tests/test_branding.py`, `tests/test_normalizacion.py`, `tests/test_formatos.py`.
  Hecho cuando: las funciones puras (sin `rx`) implementan plegado NFKD con `ñ`→`n`,
  espacios, coincidencia parcial, clave de orden, formatos exactos de stock, zona/ubicación,
  números, concentración, peligro específico (±4), descripción accesible NFPA, estado de
  préstamo, bloques 16/5 y fallback de marca; los tests cubren los ejemplos de la spec y
  `uv run pytest` está en verde.

- [x] **T2. Filtros combinados, riesgo alto, orden, paginación, agregados y reset (con pruebas).**
  RF-6, RF-10 a RF-18, RF-22 a RF-29, RF-44.
  Archivos: `inventario_ibe/consulta/filtros.py`, `tests/test_filtros.py`.
  Hecho cuando: `FiltrosReactivos`/`FiltrosBiblioteca`, `es_riesgo_alto`, filtrado combinado,
  orden con empate por `id`, `paginar`, `ajustar_pagina`, resumen «Mostrando X–Y de Z» /
  «0 resultados», `agregados_reactivos`, `agregados_biblioteca` (categorías dinámicas, nulas
  sin tarjeta), `opciones_ubicacion` agrupadas con «Mesón 3 central (mesón)»,
  `zona_de_ubicacion`, transiciones puras de filtros (tarjeta, ubicación, riesgo, limpiar) y
  reset están probados; `uv run pytest` en verde.

- [x] **T3. Lectura de solo lectura de la BD y casos vacío/error (con pruebas SQLite temporal).**
  RF-45 a RF-48; RNF-10.
  Archivos: `inventario_ibe/consulta/datos.py`, `tests/test_datos_consulta.py`.
  Hecho cuando: `cargar_reactivos(sesion)` y `cargar_biblioteca(sesion)` hacen solo `SELECT`,
  devuelven dicts con claves del modelo, funcionan con SQLite temporal con `db.init_db`/
  `Base.metadata.create_all` y filas fixture (nunca con `data/inventario.db`), no escriben ni
  hacen `commit`, devuelven lista vacía si no hay filas y permiten cargar una sección aunque
  la otra falle; `uv run pytest` en verde.

- [x] **T4. Componentes reutilizables `marca`, `nfpa_badge` y `data_table_shell` (aislamiento).**
  RF-1 a RF-4, RF-26, RF-28, RF-30, RF-34 a RF-37, RF-43; RNF-7.
  Archivos: `inventario_ibe/components/__init__.py`, `inventario_ibe/components/marca.py`,
  `inventario_ibe/components/nfpa_badge.py`,
  `inventario_ibe/components/data_table_shell.py`,
  `tests/test_componentes_aislamiento.py`.
  Hecho cuando: `nfpa_badge` (4 cuadros, colores, `—` gris, truncado 4+`…`, tooltip y
  `aria-label` con texto completo) y `data_table_shell` (cabecera, filas enfocables,
  prioridad móvil, estado vacío, paginación con botones deshabilitados en extremos, resumen,
  callback de fila) reciben solo datos primitivos y callbacks; `marca` muestra rutas de
  `branding.py` y fallback de texto; la prueba AST confirma que no dependen de `models`,
  `estado`, `consulta.datos` ni `paginas`; el contenido visual se valida en T9; `uv run
  pytest` en verde.

- [x] **T5. Estado Reflex, carga por sección y manejo de error/retry.**
  RF-6 a RF-9, RF-13, RF-18, RF-25, RF-28, RF-29, RF-38, RF-42, RF-45 a RF-47.
  Archivos: `inventario_ibe/estado.py`.
  Hecho cuando: `EstadoConsulta(rx.State)` mantiene filtros independientes por sección,
  página, sección activa, drawer, ficha y flags de carga/error; `on_load` y «Reintentar»
  cargan cada sección con sesión de `db.py` capturando excepciones para mensaje español sin
  traza; los handlers delegan en `consulta/filtros.py`, `consulta/formato.py`,
  `consulta/datos.py` y `branding.py`; cambio de sección conserva filtros y pone página 1;
  ubicación/KPI mantienen coherencia de RF-13; limpiar filtros aplica el reset de RF-25;
  error muestra `—` en sidebar/KPI sin aparentar datos válidos. No hay lógica nueva que
  requiera pytest (transiciones puras ya probadas en T2); la suite sigue en verde.

- [x] **T6. Layout responsive (sidebar/drawer), páginas y punto de entrada.**
  RF-1, RF-2, RF-5, RF-7, RF-8, RF-9; RNF-3, RNF-5.
  Archivos: `inventario_ibe/components/layout.py`,
  `inventario_ibe/paginas/__init__.py`, `inventario_ibe/paginas/consulta.py`,
  `inventario_ibe/paginas/reactivos.py`, `inventario_ibe/paginas/biblioteca.py`,
  `inventario_ibe/inventario_ibe.py`.
  Hecho cuando: la app arranca en una página única; escritorio muestra sidebar fijo con logos
  de `branding.py`, «Reactivos y Muestras» y «Biblioteca» con conteos globales y sección
  activa resaltada; ≤768 px muestra barra superior fija con logos y botón de menú accesible
  que abre `rx.drawer` con secciones/conteos, cerrable con Escape, clic fuera o elección y
  devolviendo foco al botón; los estados iniciales son los de RF-8/RF-9 (Total activa, sin
  filtros, página 1, orden Nombre/Título); todo el texto visible en español. Sin pytest
  nuevo (layout/UI); verificación visual inicial y evidencia completa en T9; suite en verde.

- [x] **T7. Tarjetas KPI clicables, búsqueda con debounce y filtros combinados.**
  RF-10 a RF-25, RF-28; RNF-4.
  Archivos: `inventario_ibe/components/kpi.py`,
  `inventario_ibe/components/filtros.py`, `inventario_ibe/paginas/reactivos.py`,
  `inventario_ibe/paginas/biblioteca.py`, `inventario_ibe/estado.py`.
  Hecho cuando: Reactivos muestra 4 KPI clicables (Total/Estantes/Nevera/Mesón 3 central) y
  Biblioteca «Total de Biblioteca» + una tarjeta dinámica por categoría presente (hoy 10);
  tarjeta activa con dos señales visuales y estado accesible; búsqueda en tiempo real con
  debounce ≤300 ms (normalización de T1); selector único de ubicación agrupado por zona con
  «Todas las ubicaciones» y «Mesón 3 central (mesón)», sin recortarse por KPI; switch «Riesgo
  alto NFPA 704» con `aria-checked`; Biblioteca no muestra ubicación ni riesgo; estado vacío
  con «0 resultados» y «Limpiar filtros»; KPI/sidebar conservan totales globales. Sin pytest
  nuevo (widgets; reglas ya probadas en T2); prueba manual/evidencia en T9; suite en verde.

- [x] **T8. Tablas de secciones, ficha modal accesible y comportamiento 375 px.**
  RF-26 a RF-42; RNF-3, RNF-4, RNF-5.
  Archivos: `inventario_ibe/components/ficha_detalle.py`,
  `inventario_ibe/paginas/reactivos.py`, `inventario_ibe/paginas/biblioteca.py`,
  `inventario_ibe/components/data_table_shell.py` (ajustes),
  `inventario_ibe/components/layout.py` (ajustes), `inventario_ibe/estado.py`.
  Hecho cuando: Reactivos muestra columnas Nombre (con etiqueta), Fórmula monoespaciada,
  Zona/Ubicación, Stock y NFPA; Biblioteca Título, Autor, Categoría, Código y Estado de
  préstamo («Disponible»/«Prestado»); tabla de 25 filas con paginación, resumen y controles
  deshabilitados en extremos; a 375 px Reactivos mantiene Nombre+NFPA y Biblioteca
  Título+Estado de préstamo; ficha modal con `role="dialog"`, `aria-modal`, `aria-label`,
  foco inicial/atrapado, cierre por botón/Escape/clic fuera, foco devuelto, 16 bloques de
  reactivo en orden sin `id` y 5 campos de Biblioteca; filas activables con Enter/Espacio sin
  scroll. Sin pytest nuevo (UI; datos ya probados en T1/T2); evidencia en T9; suite en verde.

- [x] **T9. Validación `frontend-design` + `chrome-devtools` (escritorio y móvil) y ajustes.**
  RNF-3, RNF-4, RNF-6, RNF-9; criterio 16; RF de interfaz 1–42.
  Archivos: `specs/002-consulta-y-filtros/validacion-chrome-devtools.md`,
  `specs/002-consulta-y-filtros/capturas/`, ajustes que resulten en
  `inventario_ibe/components/*` y `inventario_ibe/paginas/*`.
  Hecho cuando: con la app arrancada se valida en escritorio (≥1280×800) y móvil (375×812):
  0 errores JS de consola, `document.documentElement.scrollWidth <= window.innerWidth` en
  ambas vistas y con modal abierto, assets `/logo_ucv.png` y `/logo_ciencias.webp` cargados
  (404 de assets aparte), drawer, modal, foco/teclado, KPIs, búsqueda, filtros, paginación,
  limpiar filtros, contraste AA (≥4.5:1 / ≥3:1) y checklist de `frontend-design`; hallazgos
  corregidos y capturas/notas documentadas con claves E-UI-01…; suite `uv run pytest` en
  verde. Sin pytest nuevo (validación visual documentada).

- [x] **T10. Trazabilidad, rendimiento, estados vacío/error y cierre.**
  RNF-1, RNF-2, RNF-5, RNF-8, RNF-10; criterios 13, 17, 18.
  Archivos: `tests/test_trazabilidad_002.py`,
  `specs/002-consulta-y-filtros/validacion-chrome-devtools.md`, `MEMORY.md`.
  Hecho cuando: la matriz RF-1…RF-48 ↔ prueba pytest o evidencia `E-UI-*` está completa y
  `test_trazabilidad_002.py` verifica que las pruebas referenciadas existen y las evidencias
  están documentadas; se documenta la medición RNF-2 en Raspberry Pi 4 (o equivalente
  indicado) con build de producción y 572 registros (<3 s carga inicial, <500 ms
  filtro/búsqueda/página, debounce ≤300 ms); se verifica con BD real solo lectura 493/79 y
  10 categorías sin escrituras; estados vacío/error comprobados (T3 + evidencia); no hubo
  cambios prohibidos ni dependencias nuevas; `MEMORY.md` actualizado; `uv run pytest` en
  verde y revisión final lista.

## Matriz de trazabilidad RF/RNF ↔ tarea(s) ↔ prueba/verificación

Cada prueba nombrada vive en los archivos de tests indicados en T1–T4/T10. Las claves
`E-UI-*` se documentan en `validacion-chrome-devtools.md` durante T9/T10 (capturas incluidas).
Toda la suite se ejecuta con `uv run pytest`.

| Requisito | Tarea(s) | Prueba / verificación |
|---|---|---|
| RF-1 a RF-4 | T1, T4, T6, T9 | `tests/test_branding.py`; `E-UI-01`, `E-UI-06` (logos, alt, fallback en T1) |
| RF-5, RF-6 | T2, T5, T6, T9 | `tests/test_filtros.py` (transiciones por sección); `E-UI-01`, `E-UI-06` |
| RF-7 | T6, T9 | `E-UI-06` (drawer en 375 px, cierre y foco) |
| RF-8, RF-9 | T2, T5, T6, T9 | `tests/test_filtros.py` (estado inicial); `E-UI-01`, `E-UI-06` |
| RF-10 a RF-18 | T2, T7, T9 | `tests/test_filtros.py` (`agregados_*`, `es_riesgo_alto` no; selección/reset/categorías/ubicaciones); `E-UI-01`, `E-UI-03` |
| RF-19 a RF-21 | T1, T2, T7, T9 | `tests/test_normalizacion.py`, `tests/test_filtros.py`; `E-UI-02` |
| RF-22 a RF-25 | T2, T5, T7, T9 | `tests/test_filtros.py` (riesgo combinado, reset); `E-UI-03`, `E-UI-04` |
| RF-26 | T4, T8, T9 | `tests/test_filtros.py` (`paginar` máx. 25); `E-UI-04`, `E-UI-06` |
| RF-27 | T1, T2, T8 | `tests/test_normalizacion.py`, `tests/test_filtros.py` (orden, `ñ`, empate `id`) |
| RF-28, RF-29 | T2, T4, T5, T8, T9 | `tests/test_filtros.py` (`paginar`, `ajustar_pagina`, resumen); `E-UI-04` |
| RF-30 | T4, T8, T9 | `E-UI-01`, `E-UI-05` (columnas y fórmula monoespaciada) |
| RF-31 a RF-34 | T1, T8, T9 | `tests/test_formatos.py`; `E-UI-01`, `E-UI-05` |
| RF-35, RF-36 | T1, T4, T8, T9 | `tests/test_formatos.py` (truncado/descripción), `tests/test_componentes_aislamiento.py`; `E-UI-01`, `E-UI-05`, `E-UI-07` |
| RF-37 | T4, T8, T9 | `E-UI-06`, `E-UI-07` (columnas mínimas 375 px) |
| RF-38 a RF-42 | T1, T4, T5, T8, T9 | `tests/test_formatos.py` (bloques 16/5); `E-UI-05`, `E-UI-07` (foco, Escape, clic fuera, devolución, sin scroll horizontal) |
| RF-43 | T4 | `tests/test_componentes_aislamiento.py` (AST sin `models`/`estado`/`datos`/`paginas`) |
| RF-44 | T1, T2 | `tests/test_normalizacion.py`, `tests/test_formatos.py`, `tests/test_filtros.py` |
| RF-45 a RF-48 | T3, T5, T10 | `tests/test_datos_consulta.py` (solo lectura, vacío, secciones independientes), `tests/test_estado_recarga.py` (recarga en `on_load` tras cambiar la BD); `E-UI-09`, `E-UI-11` |
| RNF-1 | T10 | Medición documentada en Pi 4 o equivalente; app sin Docker/internet |
| RNF-2 | T9, T10 | `E-UI-10` (medición <3 s, <500 ms, debounce ≤300 ms) |
| RNF-3 | T6, T8, T9 | `E-UI-06`, `E-UI-07` (`scrollWidth <= innerWidth`) |
| RNF-4 | T7, T8, T9 | `E-UI-05`, `E-UI-07`, `E-UI-08` (ARIA, teclado, foco, contraste, táctil) |
| RNF-5 | T6, T9, T10 | Revisión de textos; `E-UI-08` |
| RNF-6 | T1, T9, T10 | `tests/test_branding.py` (fallback); `E-UI-01`, `E-UI-07` (0 errores JS; 404 de assets aparte) |
| RNF-7 | T1, T4, T6 | `tests/test_branding.py`; `E-UI-01` |
| RNF-8 | T1–T4, T10 | `tests/test_trazabilidad_002.py` + suite completa en verde + `E-UI-*` documentadas |
| RNF-9 | T9 | `E-UI-01` a `E-UI-08` con protocolo escritorio/móvil y capturas |
| RNF-10 | T3, T10 | `tests/test_datos_consulta.py`; verificación sin cambios de esquema/BD |
