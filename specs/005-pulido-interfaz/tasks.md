# Tareas 005 — Pulido visual de la interfaz

13 tareas en 5 hitos, agrupadas por dependencia como en la spec 004: superan el
límite práctico de ~10 tareas individuales y los hitos permiten revisar por
bloques (tema/marca → ficha unificada → tablas → jerarquía/sidebar → cierre).
Disciplina SDD: una tarea cada vez, **pruebas primero en rojo**, después el
código, `uv run pytest -q` en verde antes de marcarla. Nunca contra
`data/inventario.db` real (copia aislada para cualquier ejecución de la app).

## Hito A — Base de tema y marca

- [x] **T1. Intercambio de tokens en `tema.py`: retirar `placa_logos_fondo`, añadir `superficie_tarjeta` (valores claro/oscuro con pares AA), y adaptar las pruebas de tema.** RF-1, RF-17, RNF-2
  - Hecho cuando: `uv run pytest tests/test_tema.py tests/test_tema_tokens.py tests/test_tema_contraste.py` en verde; `TOKENS_TEMA` sigue teniendo 35 tokens, sin `placa_logos_fondo` y con `superficie_tarjeta` en `PALETA_CLARA` y `PALETA_OSCURA`; los pares nuevos (`texto_principal`/`texto_secundario` sobre `superficie_tarjeta` ≥4.5; `acento`, `borde_fuerte`, `anillo_foco` frente a `superficie_tarjeta` ≥3) pasan en ambos modos; la suite completa sigue en verde con los nombres de prueba conservados.

- [x] **T2. Retiro de la placa de logos en `layout.py`: eliminar las reglas `html.dark .placa-logos` y `html.dark .placa-logos [data-marca-fallback]`, y presentar los logos con contenedor transparente y tamaño consistente.** RF-17
  - Hecho cuando: `uv run pytest` en verde (incluida la prueba de tokenización, sin referencias al token retirado ni a la placa); el fallback de `marca.py` conserva su color base `texto_principal` (AA en ambos modos) y no queda ninguna regla CSS de placa en `layout.py`.

## Hito B — Ficha unificada (misma raíz modal)

- [x] **T3. Funciones puras en `consulta/formato.py`: `tiene_datos_nfpa`, `secciones_detalle_reactivo`, `secciones_detalle_biblioteca` y `resumen_rango`, con pruebas nuevas y adaptación de `test_formatos.py` (nombres conservados).** RF-8, RF-10, RF-14
  - Hecho cuando: `uv run pytest tests/test_formatos.py` en verde; las secciones salen en orden (Identificación siempre; vacías omitidas; «Sin dato» solo en secciones visibles), `tiene_datos_nfpa` distingue ausente total de parcial, y `resumen_rango` emite «Mostrando X–Y de N» o «0 resultados»; `bloques_detalle_*` sigue intacta como fuente de datos.

- [x] **T4. Estado en `estado.py`: campo `ficha_modo` («detalle»/«editar»/«descontar»), handlers que reemplazan contenido en la misma raíz, cierre total tras «Guardar»/«Aplicar» con éxito, `nfpa_presente` en `_fila_reactivo_vista`, `ficha_secciones` y `resumen_historial` con la redacción única.** RF-7, RF-8, RF-10, RF-14
  - Hecho cuando: `uv run pytest tests/test_estado_gestion.py` en verde (nombres conservados, aserciones adaptadas): editar/descontar desde la ficha no abren segunda raíz, cancelar vuelve a «detalle», confirmar con éxito cierra la ficha completa, la eliminación sigue cerrando el detalle antes del `alert_dialog`, y las filas llevan `nfpa_presente`.

- [x] **T5. `ficha_detalle.py` con secciones, título accesible dinámico y acciones neutras; `dialogo_confirmacion.py` con «Eliminar» primario con peligro; `importar.py` con primario por paso («Validar archivo»/«Confirmar importación»/«Elegir otro archivo»); sin `dialog.description` obvios.** RF-2, RF-7, RF-8, RF-9, RF-11
  - Hecho cuando: `uv run pytest` en verde (incluidas las pruebas nuevas de `test_pulido_interfaz.py` para estos componentes); la ficha renderiza las secciones con la alerta dentro de «Stock y ubicación», sus tres acciones son neutras, el título accesible cambia por modo y ningún diálogo muestra descripción que repita el título.

- [x] **T6. Split de `formulario.py` (`cuerpo_formulario` + `dialogo_formulario` para «+ Nuevo») y `descuento.py` como `cuerpo_descuento`; integración de la raíz única en `paginas/reactivos.py` y `biblioteca.py` con foco al primer control y devolución al encabezado al cancelar.** RF-2, RF-7, RF-9, RF-12
  - Hecho cuando: `uv run pytest` en verde; al abrir «Editar»/«Descontar consumo» desde la ficha no existe una segunda raíz modal en el árbol renderizado, el foco entra en el primer campo (`formulario-campo-nombre`/`descuento-cantidad`), al cancelar se restaura la ficha con su título accesible original y el foco en su encabezado, y tras confirmar con éxito el diálogo se cierra y vuelve a la tabla; la creación desde «+ Nuevo» conserva su diálogo propio.

## Hito C — Tabla y vistas hermanas

- [x] **T7. `data_table_shell.py`: panel contenedor de nivel 2, cabeceras estilizadas, `table-layout: auto` con elipsis de una línea y sobrante en la columna principal, chevron estático de pista, paginación «Mostrando X–Y de N» con tabulares; celda NFPA «—» limpio con nombre accesible «NFPA 704 sin datos» cuando `nfpa_presente` es falso.** RF-1, RF-5, RF-6, RF-10, RF-13, RF-14
  - Hecho cuando: `uv run pytest tests/test_pulido_interfaz.py tests/test_componentes_aislamiento.py` en verde; las columnas de una línea no envuelven, la fila entera responde al hover con cursor y chevron visible sin hover, el componente sigue aislado (tokens con reserva, sin importar `tema`), y la fila KPI y el inicio de la tabla siguen sobre el pliegue 1280×800.

- [x] **T8. `historial.py`: ausentes «—» (antes «Sin dato»), entradas sin borde izquierdo de acento, campos de una línea con elipsis y valor completo accesible, y paginación con la redacción única y cifras tabulares.** RF-5, RF-13, RF-14, RF-19
  - Hecho cuando: `uv run pytest` en verde (pruebas de historial adaptadas con nombres conservados); ninguna entrada usa `border-left` de acento, los campos ausentes muestran «—», fecha/hora, tipo, registro, responsable e impacto no envuelven, y el resumen junto a la paginación dice «Mostrando X–Y de N» (ya no «Total de N»).

## Hito D — Jerarquía, acciones y sidebar

- [x] **T9. `kpi.py` con icono opcional, fondo `superficie_tarjeta` con borde fino y activa sin cambio de peso; barras de acciones de las tres páginas con primario único («+ Nuevo») e iconos (`plus`/`upload`/`download`), «Limpiar filtros» y «Reintentar» secundarios, e iconos en las 4 KPI de Reactivos y «Total de Biblioteca».** RF-1, RF-2, RF-3, RF-4, RF-12, RF-13
  - Hecho cuando: `uv run pytest tests/test_pulido_interfaz.py` en verde; cada vista tiene exactamente un botón relleno de acento, todos los iconos son decorativos (`aria-hidden`) y provienen de `rx.icon` sin dependencias nuevas, la tarjeta activa se marca con relleno suave + borde fino completo sin cambio de peso, y el pliegue 1280×800 conserva título, acciones, KPIs, filtros e inicio de tabla (Historial: título, acciones e inicio de lista).

- [x] **T10. `selector_responsable.py` sin texto duplicado bajo el select, con campo arriba y «Agregar» secundario a ancho completo; `grupo_interruptores` en `filtros.py` y agrupación de los dos interruptores junto al selector de ubicación en `reactivos.py`.** RF-9, RF-15, RF-16
  - Hecho cuando: `uv run pytest` en verde; el estado del responsable queda expuesto solo por el selector, el placeholder «Nombre del responsable» se ve completo en escritorio y en el drawer de 375 px, ambos interruptores comparten tamaño dentro de su contenedor y a 375 px el grupo se reorganiza sin desplazamiento horizontal ni pérdida del área táctil de 44 px.

## Hito E — Carga sin saltos, trazabilidad y cierre

- [x] **T11. `components/esqueleto.py` (patrón único tokenizado con anuncio sr-only) e integración en las tres páginas: durante la carga el contenido real —incluida la fila KPI— queda oculto y solo se muestra el esqueleto, sin salto al llegar los datos.** RF-12, RF-18
  - Hecho cuando: `uv run pytest` en verde; las tres vistas usan el mismo patrón de esqueleto en ambos modos, el anuncio accesible en español se mantiene, y en la verificación manual en copia aislada la posición de la cabecera de la tabla no cambia entre esqueleto y datos.

- [x] **T12. Matriz de trazabilidad `tests/test_trazabilidad_005.py` (RF/RNF ↔ prueba o verificación documentada) y suite completa en verde con al menos 836 pruebas.** RNF-7
  - Hecho cuando: `uv run pytest -q` en verde con 836 pruebas o más; la matriz cubre los 20 RF y los 10 RNF, y las adaptaciones de `test_formatos.py`, `test_estado_gestion.py`, `test_tema*.py` y `test_trazabilidad_002/003/004.py` conservan los nombres de prueba sin debilitar cobertura.

- [x] **T13. Cierre: verificación con Chrome real vía CDP en copia aislada (escritorio 1280 y móvil 375, claro y oscuro): 0 diálogos anidados, 0 textos cortados, 0 errores de consola y 0 desplazamiento horizontal; pliegue y no-salto de carga medidos; capturas `E-PUL-*` en `specs/005-pulido-interfaz/`; constancia de BD real y Excel intactos; y actualización de `MEMORY.md`.** RF-20, RNF-3, RNF-4, RNF-10
  - Hecho cuando: existe la evidencia con claves `E-PUL-01`, `E-PUL-02`, … y capturas de las tres vistas en ambos modos y anchos, con los cuatro ceros verificados y las limitaciones del entorno declaradas; `data/inventario.db` real queda sin WAL/SHM residuales y la huella del Excel no cambia; `MEMORY.md` resume el estado y las decisiones de 005; y `uv run pytest -q` sigue en verde.

## Cambio 1 — Correcciones de layout post-validación

Enmienda aprobada a la spec 005 (RF-2, RF-3, RF-5, RF-16, RF-18, RF-19, RF-20,
RNF-3). Numeración propia C1–C5; no reabre T1–T13. Mismas reglas: una tarea cada
vez, pruebas primero en rojo, `uv run pytest` en verde antes de marcarla, nunca
contra `data/inventario.db` real.

- [x] **C1. Anchos de columna en `data_table_shell.py` y páginas: `ColumnaTabla` añade `proporcion` y `ancho_minimo`; `_estilo_celda` aplica `width` porcentual con `min-width` por columna (chevron incluido, 4 %, mín. 2.5rem); Reactivos Nombre ~32 %/Fórmula ~14 %/Zona y ubicación ~26 %/Stock ~12 %/NFPA 704 ~12 % y Biblioteca análoga; el panel conserva `overflow-x: auto` para scroll interno controlado a 375 px; se quita el `ancho="1%"` de las columnas estrechas.** RF-5, RNF-3
  - Hecho cuando: `uv run pytest tests/test_pulido_interfaz.py tests/test_componentes_aislamiento.py` en verde; `ColumnaTabla(proporcion=…, ancho_minimo=…)` se refleja en `th` y `td`; ninguna columna de contenido de Reactivos/Biblioteca usa `ancho="1%"`; la columna NFPA tiene `ancho_minimo` suficiente para el badge de 4 cuadros; a 1280 px (verificación manual en copia aislada) ningún encabezado, celda ni badge se recorta y a 375 px la tabla se desplaza dentro de su panel sin desplazar la página.

- [x] **C2. Contenedor compacto de interruptores en `filtros.py::grupo_interruptores`: quitar el `flex: 1 1 10rem` de los hijos, fijar `gap: 0.5rem`, `align_items: center` y `justify-content: flex-start`, manteniendo `flex-wrap` y la regla responsive a ≤768 px; ambos interruptores del mismo tamaño.** RF-16
  - Hecho cuando: `uv run pytest tests/test_pulido_interfaz.py` en verde; la prueba del grupo comprueba `gap` fijo reducido y la ausencia de `flex: 1`/`flex_basis` en los hijos; en copia aislada los dos interruptores se ven juntos en la misma fila a 1280 px y se apilan a 375 px sin desplazamiento horizontal y conservando 44×44 px en cada uno.

- [x] **C3. Botón primario «Nuevo» con icono: quitar el «+» textual en las barras de acciones de `paginas/reactivos.py` y `biblioteca.py` (texto visible «Nuevo» con `rx.icon("plus")` decorativo); adaptar las 6 aserciones de «+ Nuevo» (`tests/test_estado_gestion.py` líneas 1815 y 2538; `tests/test_pulido_interfaz.py` líneas 493, 512 y 665) a icono + «Nuevo» conservando los nombres de prueba.** RF-2, RF-3
  - Hecho cuando: `uv run pytest tests/test_estado_gestion.py tests/test_pulido_interfaz.py` en verde; ninguna página ni prueba contiene el literal «+ Nuevo»; el primario de Reactivos y Biblioteca muestra el icono decorativo (`aria-hidden="true"`) junto al texto «Nuevo» y sigue siendo el único botón relleno de acento de la vista; Historial no tiene primario ni icono «Nuevo».

- [x] **C4. Historial como tabla compacta: `components/historial.py` pasa de `rx.el.ol`/`historial-entrada` a `data_table_shell` con columnas Fecha y hora, Responsable, Acción, Registro e Impacto (proporciones con mínimo, una línea con elipsis y valor completo accesible, «—», tabulares en fecha y hora, sin borde izquierdo, filas no clicables sin chevron) y `components/esqueleto.py::esqueleto_historial` replica cabecera de 5 bloques y filas de 5 celdas; adaptar las pruebas de historial (`tests/test_pulido_interfaz.py` y las que apliquen de `tests/test_estado_gestion.py`/`tests/test_trazabilidad_005.py`) conservando nombres.** RF-5, RF-18, RF-19, RF-20
  - Hecho cuando: `uv run pytest -q` en verde; `historial()` usa `data_table_shell` con `etiqueta_tabla="Historial de cambios"` y `on_row_click=None` (sin chevron ni filas tabulables), no quedan `historial-entrada` ni `border-left` de acento, las cabeceras son las cinco columnas en orden, los campos ausentes muestran «—», la paginación sigue «Mostrando X–Y de N» y el esqueleto del historial tiene cabecera de 5 columnas y filas de 5 celdas; `test_componentes_aislamiento.py` sigue en verde.

- [x] **C5. Cierre del Cambio 1: suite completa en verde; verificación Chrome real vía CDP en copia aislada (escritorio 1280 y móvil 375, claro y oscuro) de las columnas y badges NFPA completos, scroll interno controlado del panel a 375 px, interruptores juntos, botón «Nuevo» con icono y tabla compacta del Historial; capturas nuevas `E-PUL-*` (p. ej. `E-PUL-11`, `E-PUL-12`) y actualización de la evidencia y de `MEMORY.md`.** RF-2, RF-3, RF-5, RF-16, RF-18, RF-19, RF-20, RNF-3, RNF-10
  - Hecho cuando: `uv run pytest -q` en verde con 836 pruebas o más; la evidencia documenta con claves `E-PUL-*` y capturas nuevas los cinco puntos del Cambio 1 en ambos modos y anchos, con 0 diálogos anidados, 0 textos cortados, 0 errores de consola y 0 desplazamiento horizontal de la página (scroll interno del panel sí, controlado); la BD real queda sin WAL/SHM residuales y la huella del Excel no cambia; `MEMORY.md` recoge el estado y las decisiones del Cambio 1.
