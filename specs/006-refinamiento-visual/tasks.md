# Tareas 006 — Refinamiento visual profesional de la interfaz

Orden de dependencia; en cada tarea primero los tests (en rojo) y después el
código (en verde). `uv run pytest -q` debe quedar en verde antes de marcar
cada tarea. Si T1 o T6 exceden los ~30 min, se dividen como se indica en la
nota final; el resto son unidades pequeñas y verificables.

- [x] **T1. Tokens de tema, acento de marca y paleta clara sin blanco puro.** RF-1, RF-2, RF-3, RF-7, RF-8, RNF-2
  - Hecho cuando: `tests/test_tema.py` (adaptado, nombres conservados) y las
    pruebas nuevas pasan: `ESCALA_TIPOGRAFICA` = {22, 20, 14, 12} con sus
    pesos, `RADIO_CONTROL`/`RADIO_NFPA`/`GAP_NFPA` y `ESCALA_ESPACIADO`
    expuestos como constantes y variables CSS; `branding.ACENTO_INSTITUCIONAL`
    existe y `tema.variantes_acento()` cumple la matriz AA parametrizada en
    ambos modos (y `ValueError` si no puede); ningún token de
    `PALETA_CLARA`/`PALETA_OSCURA` usa `#FFFFFF` como fondo/superficie ni
    `#000000` como fondo/superficie/texto (exención NFPA intacta) y
    `tests/test_tema_contraste.py` adaptado está en verde.
- [x] **T2. Fuentes woff2 self-hosted y `fuentes_css()` en el `<head>`.** RF-4, RNF-1
  - Hecho cuando: `tests/test_tema_fuentes.py` pasa: existen exactamente 4
    archivos `woff2` en `assets/fonts/` (Inter 400/500/600, JetBrains Mono
    400, subconjunto `latin`) con suma ≤ 200 KB;
    `tema.fuentes_css()` genera 4 `@font-face` con `font-display: swap` y
    rutas `/fonts/...`; `PILA_SANS`/`PILA_MONO` empiezan por Inter/JetBrains
    Mono con respaldo del sistema; `inventario_ibe.py` incluye
    `tema.fuentes_css()` en el `<head>` y `pyproject.toml` sigue intacto.
- [x] **T3. Preferencia binaria con resolución inicial única.** RF-24
  - Hecho cuando: las pruebas nuevas pasan: `tema.ESTADOS_TEMA ==
    ("light", "dark")`; `resolver_preferencia_binaria` resuelve ausente,
    inválido y `"system"` heredado según `prefiers-color-scheme` (claro sin
    detección) y devuelve solo `light`/`dark`; `script_tema_inicial()` no
    contiene `"system"` y consolida el valor resuelto (pseudocódigo de D5);
    el caso «modo sistema previamente guardado al migrar» queda cubierto por
    pruebas y la suite completa sigue en verde.
- [x] **T4. Chip de perfil con popover del responsable.** RF-15 a RF-20
  - Hecho cuando: `tests/test_perfil_responsable.py` pasa (texto/inicial/
    nombre accesible, «Sin responsable» con icono de usuario, elipsis +
    `title` en nombre largo); el componente `perfil_responsable` reutiliza
    los handlers de 004 sin tocar `gestion/*`; `EstadoConsulta` expone
    `popover_responsable_abierto` con abrir/cerrar/elegir, el alta cierra
    solo con éxito y el error de validación mantiene el popover abierto junto
    al campo; `selector_responsable.py` y `.layout-aviso-responsable` se han
    retirado; `tests/test_pulido_interfaz.py` (nombres conservados) pasa para
    el responsable.
- [x] **T5. Botón de tema sol/luna, pie de sidebar/drawer y logos 48 px.** RF-13, RF-14, RF-16, RF-21 a RF-23, RF-25
  - Hecho cuando: `boton_tema.py` alterna binario con
    `rx.icon` sol/luna, `aria-label`/tooltip «Cambiar a modo…» según destino,
    Enter/Espacio, foco visible y transición CSS de 250–300 ms desactivada
    con `prefers-reduced-motion` (pruebas de inspección en verde); el pie de
    sidebar y drawer muestra la fila chip + botón (36/44 px) con el
    subtítulo debajo; la barra superior móvil ya no muestra selector de tema;
    los logos miden 48 px en escritorio con `object-fit: contain` y escala
    proporcional en móvil/drawer; `selector_tema.py` se ha eliminado y las
    pruebas adaptadas (incluida la matriz de trazabilidad 003) pasan.
- [x] **T6. Tipografía, ritmo de 4 px, controles uniformes y filtros sin caja.** RF-5, RF-6, RF-9 a RF-12, RNF-4
  - Hecho cuando: todos los componentes y páginas usan la escala de 4 niveles
    y los tokens (sin tamaños/pesos/radios escritos a mano fuera de las
    excepciones declaradas); buscador, selector de ubicación, «Nuevo»,
    Importar/Exportar comparten 36 px de alto y radio de 6 px en escritorio y
    44 px visual en móvil; el bloque de filtros respira sobre el fondo sin
    panel enmarcador; el espaciado usa la escala {8, 12, 16, 24, 32}; el
    esqueleto recalcula sus alturas con la escala nueva y la prueba de
    no-salto (posición antes/después) sigue pasando; las pruebas de
    inspección de `test_pulido_interfaz.py` actualizadas están en verde.
- [x] **T7. Indicador NFPA 704 compacto y uniforme.** RF-26, RF-27
  - Hecho cuando: `nfpa_badge` renderiza 4 bloques de 20×20 px (radio 4 px,
    separación 2 px) con texto a 12 px en monoespaciada 400 y sin el
    parámetro `compacto`; `texto_especifico_visible` recorta a 2 caracteres
    sin elipsis y `descripcion_nfpa` produce el tooltip «·» con
    «Específico» solo con dato (pruebas nuevas y las adaptadas de
    `tests/test_formatos.py` en verde); el «—» único con «NFPA 704 sin
    datos» se conserva.
- [x] **T8. Ficha de detalle: resumen rápido y cuadrícula de dos columnas.** RF-28 a RF-30
  - Hecho cuando: `formato.resumen_rapido_ficha()` pasa sus pruebas (reactivo
    completo, sin fórmula, sin NFPA y bibliográfico degradado con elegancia);
    la ficha muestra el resumen (nombre, fórmula mono, stock tabular con
    insignia solo si aplica) y debajo todos los campos en cuadrícula de 2
    columnas con divisores finos y sin cajas por sección, conservando la
    organización de secciones de 005; sin scroll horizontal a 375 px y las
    pruebas adaptadas de ficha en verde.
- [x] **T9. Adaptación completa de pruebas y suite en verde.** RF-31, RNF-7
  - Hecho cuando: `tests/test_tema_tokens.py`, `test_tema_contraste.py`,
    `test_tema.py`, `test_formatos.py`, `test_pulido_interfaz.py`,
    `test_trazabilidad_005.py` y las matrices 002–004 quedan adaptadas con
    los nombres de prueba conservados, sin debilitar cobertura;
    `tests/test_componentes_aislamiento.py` pasa sin relajarse; y
    `uv run pytest -q` termina en verde con al menos las 895 pruebas
    existentes más las nuevas (recuento registrado en la evidencia).
- [x] **T10. Validación con Chrome real (CDP) y evidencia `E-REF-*`.** RNF-3, RNF-4, RNF-5, RNF-8 a RNF-10
  - Hecho cuando: existe `specs/006-refinamiento-visual/validacion-chrome-devtools.md`
    con claves `E-REF-01`, `E-REF-02`, … y capturas en escritorio (1280) y
    móvil (375) en ambos modos, sobre la copia aislada `data/.dev`, cubriendo
    todos los escenarios de RNF-10 (0 errores de consola, `scrollWidth <=
    innerWidth` con ficha y popover abierto, contraste AA de los pares, escala
    de 4 niveles medida, ritmo de 4 px, controles a 36/44 px, logos 48 px,
    chip/popover con alta con éxito y con error, botón de tema con y sin
    `prefers-reduced-motion`, migración de «sistema», NFPA 20×20 con
    truncado «Co» y separación de 2 px, ficha de reactivo/bibliográfico/sin
    NFPA, y resultado de `uv run pytest -q`), con las limitaciones del
    entorno declaradas; la BD real y el Excel original quedan intactos
    (huellas verificadas, sin WAL/SHM ni procesos residuales) y `MEMORY.md`
    se actualiza al cerrar.

---

**Nota de división (si una tarea excede ~30 min):** T1 puede dividirse en
T1a (constantes/escala/variables CSS y branding) y T1b (variantes de acento +
paleta clara con el test de contraste como puerta); T6 en T6a (componentes:
kpi, filtros, data_table_shell, esqueleto) y T6b (páginas + filtros sin caja
+ no-salto). El resto de tareas son unidades cerradas.
