# Tareas — Spec 003: Modo claro y modo oscuro con selector de tema

Plan: `specs/003-modo-claro-oscuro/plan.md`. Spec: `specs/003-modo-claro-oscuro/spec.md`
(aprobada). Cada tarea es incremental, de alcance acotado (20–30 min orientativos) y debe
terminar con `uv run pytest -q` en verde. Las pruebas se escriben primero en la lógica pura.
No se añaden dependencias ni se modifican `models.py`, `db.py`, `ingesta/*`,
`persistencia.py`, `scripts/seed_excel.py`, `rxconfig.py`, `pyproject.toml`, `assets/`,
`data/inventario.db` ni el Excel original.

Las tareas marcadas **pytest nuevo obligatorio** añaden pruebas automáticas. Las tareas de
UI sin lógica nueva se validan en navegador (Chrome real vía CDP; el MCP
`chrome-devtools` no está operativo en este entorno, como en la spec 002) y con evidencia en
`specs/003-modo-claro-oscuro/validacion-chrome-devtools.md` y `capturas/`. La suite completa
debe seguir en verde al cerrar cada tarea (base: 512 pruebas en verde).

- [x] **T1. Módulo puro de tema: tokens, preferencia, CSS y script inicial (con pruebas).**
  RF-2, RF-3, RF-5, RF-7 a RF-10, RF-21, RF-24; RNF-2, RNF-6, RNF-9.
  Archivos: `inventario_ibe/tema.py` (nuevo), `tests/test_tema.py` (nuevo),
  `tests/test_tema_contraste.py` (nuevo).
  **Pytest nuevo obligatorio.**
  Hecho cuando: `tema.py` no importa `rx` ni toca BD/archivos; define los 29 tokens de la
  lista cerrada con valores claro/oscuro (paleta slate en oscuro), los colores NFPA fijos y
  los neutros de ausencia; `normalizar_preferencia` acepta `"light"`, `"dark"`, `"system"` y
  convierte ausente/inválido/tipo inesperado en `"system"`; `resolver_modo` resuelve
  `system` + `prefiere_oscuro` (`True`→oscuro, `False`/`None`→claro) y respeta la selección
  explícita; `variables_css()` genera `:root` y `html.dark` con todos los tokens y los
  `--nfpa-*` fijos; `script_tema_inicial()` valida la clave `"theme"` de `localStorage`,
  usa `prefers-color-scheme` con preferencia clara por defecto y captura fallos sin
  `console.error`; `tests/test_tema.py` y `tests/test_tema_contraste.py` cubren preferencia,
  tokens, CSS y toda la matriz de RNF-2 (claro y oscuro) más NFPA fijo/ausente; `uv run
  pytest -q` en verde (512 existentes + nuevas).

- [x] **T2. Selector de tema accesible reutilizable (escritorio y móvil).**
  RF-1, RF-6, RF-14 a RF-18; RNF-4, RNF-5.
  Archivos: `inventario_ibe/components/selector_tema.py` (nuevo),
  `inventario_ibe/components/__init__.py` (exportar si procede).
  **Sin pytest funcional nuevo (UI; se valida en T8); suite completa en verde.**
  Hecho cuando: se confirma en `.venv` (sin Context7) la API real de Reflex 0.12.0
  (`rx.color_mode`, `rx.color_mode_cond`, `reflex_base.style.set_color_mode`; no existe
  `segmented_control`) y queda un ayudante aislado para fijar el modo; el componente ofrece
  versión completa (texto Claro/Oscuro/Sistema) y compacta (iconos Lucide sol/luna/monitor,
  `aria-hidden="true"` + `title`/tooltip + nombre accesible); el grupo es
  `role="radiogroup"` con `aria-label="Tema de la interfaz"` y las opciones son tres
  `role="radio"` con `aria-checked`, `aria-label` y orden Claro/Oscuro/Sistema; roving
  tabindex (solo activa en orden de tabulación), flechas mueven y seleccionan (onKeyDown por
  `rx.Var`), Enter/Espacio nativos, foco visible con `var(--tema-anillo-foco, …)`, opción
  activa con borde + fondo + marca visual; en «Sistema» se anuncia «Modo activo: claro/oscuro»
  en un `role="status"`/`aria-live`; el componente no lee datos del inventario;
  `uv run reflex compile` OK y `uv run pytest -q` en verde.

- [x] **T3. Aplicación global del tema y script inicial en la entrada de la aplicación.**
  RF-10, RF-21; RNF-6.
  Archivos: `inventario_ibe/inventario_ibe.py` (permitido; sin tocar `rxconfig.py`).
  **Sin pytest nuevo (integración; verificación en compilación y T9); suite en verde.**
  Hecho cuando: la app incluye `tema.variables_css()` como `<style>` en la raíz del documento
  y `tema.script_tema_inicial()` antes de React (en `<head>` si la versión instalada lo
  permite vía `head_components`; si no, como primer `<style>`/`<script>` del contenedor
  raíz), sin tocar plugins ni red; el HTML/JS compilado muestra el script después del script
  base de Reflex y antes del cuerpo/UI, de modo que un `localStorage["theme"]` inválido se
  sanea a `"system"` sin `console.error`; la app arranca con `uv run reflex compile` OK y la
  suite sigue en verde; no se modifican archivos prohibidos.

- [x] **T4. Integración en layout: sidebar, barra superior móvil, drawer y placa de logos.**
  RF-6, RF-12 a RF-15, RF-19, RF-20, RF-23; RNF-3, RNF-4, RNF-5.
  Archivos: `inventario_ibe/components/layout.py` (y ajustes mínimos de
  `selector_tema.py` si hicieran falta).
  **Sin pytest nuevo (UI; se valida en T8/T9); suite en verde.**
  Hecho cuando: en escritorio (>768 px, incluidos 769–1279 px) la sidebar ordena logos,
  título, navegación y pie con selector completo + subtítulo institucional, con el selector
  visible sin desplazarse a 1280×800 y scroll interno de sidebar si falta altura; en móvil
  (≤768 px, incluido 375 px) la barra superior fija tiene logos, selector compacto y botón
  «Menú», altura fija `3.5rem` y contenido desplazado `3.5rem` para no quedar tapado; el
  drawer no contiene selector y usa tokens en overlay/contenido; logos de sidebar, barra
  superior y drawer envueltos en `.placa-logos` con fondo `var(--tema-placa-logos-fondo)`
  solo en `html.dark` (sin cambios en claro, assets ni `branding.py`); exactamente una
  versión del selector visible y accesible a la vez (la oculta con `display:none` por media
  query, fuera de árbol de accesibilidad y de Tab); `layout.py` sin constantes `_COLOR_*`
  de modo claro; `uv run reflex compile` OK y `uv run pytest -q` en verde.

- [x] **T5. Migración de componentes reutilizables a variables CSS con reserva y aislamiento.**
  RF-19, RF-22, RF-24; RNF-6.
  Archivos: `inventario_ibe/components/marca.py`,
  `inventario_ibe/components/nfpa_badge.py`,
  `inventario_ibe/components/data_table_shell.py`,
  `tests/test_componentes_aislamiento.py` (refuerzo, nunca relajación).
  **Prueba existente reforzada; sin pytest funcional nuevo; suite en verde.**
  Hecho cuando: los tres componentes consumen `var(--tema-..., reserva)` sin importar
  `tema`, `estado`, `consulta`, `models` ni `paginas` (`marca` solo `branding`);
  `nfpa_badge` mantiene colores fijos y bordes fijos para cuadros con dato
  (`var(--nfpa-..., reserva)`), y para **cualquier** cuadro sin dato (incluido peligro
  específico ausente) usa `var(--tema-nfpa-ausente-fondo/texto/borde, reserva)` con `—`,
  conservando truncado, tooltip, `aria-label` y orden; `data_table_shell` tokeniza cabecera,
  filas, alternancia, hover, bordes, paginación, estado vacío y foco sin cambiar su API
  pública; `marca` tokeniza el color del texto de respaldo y no conoce la placa (la aporta
  el layout); `tests/test_componentes_aislamiento.py` añade `inventario_ibe.tema` a
  `PROHIBIDOS` sin eliminar ni debilitar aserciones y sigue en verde; `uv run pytest -q` en
  verde.

- [x] **T6. Migración de `kpi`, `filtros` (portal de ubicación sin forzado claro) y `ficha_detalle`.**
  RF-19, RF-20, RF-21; RNF-2.
  Archivos: `inventario_ibe/components/kpi.py`,
  `inventario_ibe/components/filtros.py`,
  `inventario_ibe/components/ficha_detalle.py`.
  **Sin pytest nuevo (UI; se valida en T8 y el test estático de T7); suite en verde.**
  Hecho cuando: `kpi.py` usa tokens en tarjeta activa/inactiva, texto, borde y foco,
  conservando borde + fondo + peso + `aria-pressed`; `filtros.py` tokeniza búsqueda,
  selector, switch y botón, y **elimina** el forzado a claro de `.filtro-select-content` y
  de sus ítems/etiquetas/indicador: el portal y su disparador usan tokens
  (`portal_fondo`, `borde_fuerte`, textos, `acento_suave`/`acento_fuerte`) y siguen el modo
  activo; `ficha_detalle.py` tokeniza overlay, contenido, bloques, separadores, botón y foco
  sin alterar `role="dialog"`, `aria-modal`, foco atrapado ni cierre; `uv run reflex compile`
  OK y `uv run pytest -q` en verde.

- [x] **T7. Migración de páginas y prueba estática de tokens.**
  RF-19, RF-21, RF-23; RNF-2, RNF-5, RNF-6.
  Archivos: `inventario_ibe/paginas/reactivos.py`,
  `inventario_ibe/paginas/biblioteca.py`,
  `inventario_ibe/paginas/consulta.py`,
  `tests/test_tema_tokens.py` (nuevo).
  **Pytest nuevo obligatorio.**
  Hecho cuando: las páginas eliminan `_COLOR_*` de un solo modo y tokenizan títulos de
  sección, estados de carga, vacío, error con «Reintentar», sin resultados y contenedores en
  ambos modos; `inventario_ibe/estado.py` queda sin cambios (o solo con un estado UI mínimo
  de tema si T2 lo exigió, nunca en datos/consulta) y se documenta; `tests/test_tema_tokens.py`
  (sin importar `reflex`) verifica los 29 tokens en `tema.py` y en el CSS generado, la
  ausencia de colores fijos de un solo modo en `components/*.py` y `paginas/*.py` fuera de
  `var(--..., reserva)` y de los colores fijos NFPA, el uso de `var(--tema-` en
  reutilizables y que estos no importan `tema`; `uv run reflex compile` OK y `uv run pytest -q`
  en verde.

- [x] **T8. Validación visual y accesibilidad en ambos modos (escritorio y móvil) + correcciones.**
  RF-1, RF-6, RF-11 a RF-20, RF-23, RF-24; RNF-2, RNF-3, RNF-4, RNF-5, RNF-11.
  Archivos: `specs/003-modo-claro-oscuro/validacion-chrome-devtools.md`,
  `specs/003-modo-claro-oscuro/capturas/` y correcciones que resulten en archivos
  permitidos (`tema.py`, `components/*.py`, `paginas/*.py`, `layout.py`).
  **Sin pytest funcional nuevo (validación visual documentada); suite en verde.**
  Hecho cuando: con la app en build de producción (`uv run reflex run --env prod`) y Chrome
  real vía CDP se documentan y aprueban en claro y oscuro, escritorio ≥1280×800 (y muestra
  de 769–1279) y móvil 375×812: **E-TEMA-01** (layout/orden sidebar/selector visible/placa),
  **E-TEMA-02** (barra superior móvil, altura/offset, selector compacto, 44×44 px, drawer sin
  selector, una sola versión visible/accesible, sin scroll horizontal), **E-TEMA-03**
  (`radiogroup`/`radio`/`aria-checked`, nombres en español, iconos `aria-hidden` + `title`,
  roving tabindex, flechas, Enter/Espacio, foco visible, dos señales visuales, anuncio del
  modo efectivo), **E-TEMA-06** (tema en toda la UI y portales: modal, drawer, desplegable
  de ubicación sin forzado claro, tabla, KPIs, filtros, estados; conservación de sección,
  búsqueda, filtros, página y ficha abierta sin releer BD), **E-TEMA-07** (matriz de
  contraste AA medida en navegador en ambos modos y NFPA fijo/ausente), **E-TEMA-08** (logos
  sin cambios, placa clara en oscuro, fallback legible), **E-TEMA-09** (0 errores JS, 0
  4xx/5xx con assets entregados, `scrollWidth <= innerWidth` también con modal abierto,
  textos en español); hallazgos corregidos y capturas guardadas; `uv run pytest -q` en verde.

- [x] **T9. Validación de persistencia, casos límite y rendimiento + correcciones.**
  RF-2 a RF-5, RF-7 a RF-11 (RF-7 a RF-10 persistencia/recarga; RF-11 conservación de estado);
  RNF-1, RNF-4, RNF-10, RNF-11.
  Archivos: `specs/003-modo-claro-oscuro/validacion-chrome-devtools.md`,
  `specs/003-modo-claro-oscuro/capturas/` y correcciones en archivos permitidos.
  **Sin pytest funcional nuevo salvo que un fallo de lógica pura exija añadir/ajustar una
  prueba en `tests/test_tema.py`; suite en verde.**
  Hecho cuando: se documentan y aprueban: **E-TEMA-04** (primer acceso en «Sistema»;
  selección explícita persiste tras recargar y tras cerrar/reabrir o abrir otra pestaña/
  sesión; «Sistema» se guarda como tal; valor inválido en `localStorage["theme"]` deja
  «Sistema» sin error visible ni error de consola; almacenamiento bloqueado —getter de
  `localStorage` que lanza— permite cambiar en la sesión sin errores y al recargar vuelve a
  «Sistema»; recarga en oscuro guardado sin destello visible de claro/mezclado; la
  preferencia no viaja al servidor ni se escribe en la BD), **E-TEMA-05** (cambio de
  `prefers-color-scheme` con «Sistema» activo sin recargar, también con modal/drawer
  abiertos; con Claro/Oscuro explícito no cambia; anuncio del modo efectivo coherente), y
  **E-TEMA-10** (cambio de tema <500 ms sin recargar ni releer BD; muestra de umbrales de la
  spec 002 sin degradación; build de producción sin internet/Docker; preferencia fuera de
  servidor/BD); hallazgos corregidos y capturas/notas guardadas; `uv run pytest -q` en verde.

- [x] **T10. Trazabilidad, cierre técnico y MEMORY.md.**
  RF-1 a RF-24; RNF-7, RNF-8, RNF-11.
  Archivos: `tests/test_trazabilidad_003.py` (nuevo),
  `specs/003-modo-claro-oscuro/validacion-chrome-devtools.md` (cierre),
  `MEMORY.md` (y estado de la spec si la revisión final lo confirma).
  **Pytest nuevo obligatorio.**
  Hecho cuando: `tests/test_trazabilidad_003.py` verifica la matriz completa RF-1…RF-24 y
  RNF-1…RNF-11 ↔ prueba pytest existente o clave `E-TEMA-01`…`E-TEMA-10`, que cada prueba
  referenciada existe en `tests/` y que cada clave tiene sección `### E-TEMA-*` en la
  evidencia; la evidencia final incluye el resultado de `uv run pytest -q` (512 pruebas
  previas + nuevas en verde), `uv run reflex compile` OK, comprobación con `git diff` de que
  no se tocaron archivos prohibidos ni dependencias, y limitaciones honestas (MCP
  `chrome-devtools` no operativo, Chrome real vía CDP, viewport móvil emulado sin gestos
  táctiles, medición local/no Pi física si aplica); `MEMORY.md` actualizado con estado,
  decisiones y errores a evitar; `uv run pytest -q` en verde; sin dudas abiertas.

## Matriz de trazabilidad RF/RNF ↔ tarea(s) ↔ prueba / evidencia

Las claves `E-TEMA-*` se documentan en
`specs/003-modo-claro-oscuro/validacion-chrome-devtools.md` durante T8–T10 (capturas
incluidas). Toda la suite se ejecuta con `uv run pytest -q`.

| Requisito | Tarea(s) | Prueba / verificación |
|---|---|---|
| RF-1 | T2, T4, T8 | Selector de 3 opciones en orden Claro/Oscuro/Sistema; `E-TEMA-01`, `E-TEMA-02`, `E-TEMA-03` |
| RF-2 | T1, T2, T9 | `tests/test_tema.py` (preferencia ausente→`system`, resolución); `E-TEMA-04` |
| RF-3 | T1, T2, T9 | `tests/test_tema.py` (`resolver_modo` con `prefiere_oscuro` `True`/`False`/`None`); `E-TEMA-05` |
| RF-4 | T2, T3, T9 | `rx.color_mode_cond`/proveedor de Reflex; `E-TEMA-05` |
| RF-5 | T1, T2, T9 | `tests/test_tema.py` (selección explícita ignora SO); `E-TEMA-05` |
| RF-6 | T2, T4, T5, T6, T8 | Contexto React + variables en raíz; `E-TEMA-06`, `E-TEMA-03` |
| RF-7 | T1, T2, T3, T9 | `tests/test_tema.py` (normalización de valores); `E-TEMA-04`, `E-TEMA-10` |
| RF-8 | T1, T3, T9 | `tests/test_tema.py` (inválido→`system`); `tema.script_tema_inicial`; `E-TEMA-04` |
| RF-9 | T1, T3, T9 | `tests/test_tema.py` (script con `try/catch`, `test_script_tema_inicial_protege_escritura_de_localstorage`, `test_script_tema_inicial_enmascara_lectura_invalida_ante_fallo_escritura`); `E-TEMA-04` |
| RF-10 | T1, T3, T9 | `tema.script_tema_inicial` + script base de Reflex; `E-TEMA-04` |
| RF-11 | T2, T4, T8 | Contexto cliente sin backend; `E-TEMA-06` |
| RF-12 | T4, T8 | `layout.py` orden sidebar/pie; `E-TEMA-01` |
| RF-13 | T4, T8 | Media queries 769–1279; `E-TEMA-01` |
| RF-14 | T2, T4, T8 | Selector compacto y barra móvil; `E-TEMA-02` |
| RF-15 | T2, T4, T8 | `display:none` por media query y ausencia en drawer; `E-TEMA-02`, `E-TEMA-03` |
| RF-16 | T2, T8 | `role="radiogroup"`/`radio`/`aria-checked`/`aria-label`; `E-TEMA-03` |
| RF-17 | T2, T8 | Roving tabindex, `onKeyDown` flechas, Enter/Espacio, foco; `E-TEMA-03` |
| RF-18 | T2, T8 | Marca visual activa + `role="status"` modo efectivo; `E-TEMA-03` |
| RF-19 | T3, T4, T5, T6, T7, T8 | `tests/test_tema_tokens.py` (sin colores fijos); `E-TEMA-01`, `E-TEMA-02`, `E-TEMA-06`, `E-TEMA-08` |
| RF-20 | T4, T5, T6, T8 | Portal de ubicación sin forzado claro y portales tokenizados; `E-TEMA-06` |
| RF-21 | T1, T3, T4, T5, T6, T7, T8 | `tests/test_tema.py` (29 tokens y CSS `:root`/`html.dark`), `tests/test_tema_tokens.py`; `E-TEMA-07` |
| RF-22 | T5, T7 | `tests/test_componentes_aislamiento.py` (refuerzo con `inventario_ibe.tema`), `tests/test_tema_tokens.py` (`var(--tema-`, sin importar `tema`) |
| RF-23 | T1, T4, T5, T7, T8 | `tests/test_tema_contraste.py` + `tests/test_tema_tokens.py`; `E-TEMA-07`, `E-TEMA-08` |
| RF-24 | T1, T5, T8 | `tests/test_tema_contraste.py` (NFPA fijo/ausente); `E-TEMA-07` |
| RNF-1 | T3, T9, T10 | Sin dependencias/plugins; build de producción sin internet/Docker; `E-TEMA-10` |
| RNF-2 | T1, T6, T8 | `tests/test_tema_contraste.py` (matriz completa); `E-TEMA-07` |
| RNF-3 | T4, T8 | `E-TEMA-01`, `E-TEMA-02`, `E-TEMA-09` (`scrollWidth <= innerWidth`) |
| RNF-4 | T2, T4, T8, T9, T10 | `tests/test_tema.py` (`test_script_tema_inicial_protege_escritura_de_localstorage`, `test_script_tema_inicial_enmascara_lectura_invalida_ante_fallo_escritura`); `E-TEMA-09` (0 errores JS/red), `E-TEMA-03` (teclado/foco), `E-TEMA-04` (sin errores con inválido/bloqueado/fallo de escritura) |
| RNF-5 | T2, T4, T6, T7, T8 | Revisión de textos y `E-TEMA-01`, `E-TEMA-02`, `E-TEMA-03`, `E-TEMA-09` |
| RNF-6 | T1, T3, T5, T7 | `tests/test_tema_tokens.py`; `tests/test_componentes_aislamiento.py` (reforzado); `tema.py` sin `rx` |
| RNF-7 | T1 a T10 | `uv run pytest -q` (512 existentes + nuevas) en cada tarea; `E-TEMA-10` |
| RNF-8 | T1 a T10, T10 | Revisión de archivos permitidos/prohibidos con `git diff`; `E-TEMA-10` |
| RNF-9 | T1, T7, T10 | `tests/test_tema.py`, `tests/test_tema_contraste.py`, `tests/test_tema_tokens.py`, `tests/test_trazabilidad_003.py` (pytest nuevo obligatorio) |
| RNF-10 | T1, T3, T9 | `E-TEMA-10` (cambio de tema <500 ms sin releer BD; umbrales de la spec 002) |
| RNF-11 | T8, T9, T10 | `validacion-chrome-devtools.md` con `E-TEMA-01`…`E-TEMA-10`, capturas y limitaciones; `tests/test_trazabilidad_003.py` |
