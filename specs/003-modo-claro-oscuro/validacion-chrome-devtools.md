# Validación de interfaz con Chrome DevTools — Spec 003 (T8–T9)

Fecha: 2026-12-29 (cierre de observaciones: 2026-12-31)
Alcance: RF-1 a RF-11, RF-19 a RF-24; RNF-1 a RNF-5, RNF-10, RNF-11.
Claves cubiertas: `E-TEMA-01`, `E-TEMA-02`, `E-TEMA-03`, `E-TEMA-06`, `E-TEMA-07`,
`E-TEMA-08`, `E-TEMA-09` (T8), `E-TEMA-04`, `E-TEMA-05`, `E-TEMA-10` (T9,
persistencia/casos límite/rendimiento) y `E-TEMA-11` (cierre de observaciones:
inventario vacío y fallo de lectura).

## Entorno, build y método

- **Aplicación:** build de producción servida con `uv run reflex run --env prod
  --frontend-port 3010 --backend-port 3010` (un solo puerto; `rxconfig.py` no se modificó).
  Se usó el puerto 3010 porque 3000/8000 estaban ocupados por un `uv run reflex run` de
  desarrollo ya existente, que no se detuvo. El servidor de producción de esta tarea y Chrome se
  detuvieron al terminar.
- **Datos:** base real `data/inventario.db` en solo lectura (493 reactivos y 79 registros
  bibliográficos); no se escribió en BD ni se tocó el Excel original. Assets entregados
  `/logo_ucv.png` y `/logo_ciencias.webp` sin cambios.
- **Stack:** Reflex 0.12.0, Python 3.13, `.venv` del proyecto; SQLite WAL.
- **Limitación del MCP `chrome-devtools`:** el MCP no está operativo en este entorno (como ya
  documentó la spec 002; `Target closed` sin navegador Linux para el MCP). No se usó el MCP ni
  se inventaron observaciones suyas.
- **Alternativa ejecutada:** Google Chrome **159.0.8154.113** real instalado en Windows, en
  modo headless (`--headless=new --remote-debugging-port=9222`), controlado por CDP desde
  **Node v24.15.0** en Windows (`Runtime.evaluate`, `Page.captureScreenshot`,
  `Input.dispatchMouseEvent`, `Input.dispatchKeyEvent`, `Emulation.setDeviceMetricsOverride`,
  `Emulation.setEmulatedMedia`, `Network.*`, `Runtime.consoleAPICalled`,
  `Runtime.exceptionThrown`, `Log.entryAdded`).
- **Viewports emulados** (`deviceScaleFactor=1`, `mobile=false`):
  - Escritorio: **1280×800**.
  - Intermedio: **1024×768** (layout de escritorio, 769–1279 px).
  - Móvil: **375×812** (emulación por viewport; sin gestos táctiles ni dispositivo físico).
- **Modos:** claro y oscuro explícitos mediante el selector (`Claro`/`Oscuro`) y modo
  `Sistema` con `Emulation.setEmulatedMedia` para cambiar `prefers-color-scheme` sin recargar.
- **Capturas:** `specs/003-modo-claro-oscuro/capturas/` (39 PNG de `E-TEMA-01`…`E-TEMA-10`).
- **T9:** misma build de producción en el puerto 3010 (recompilada tras la corrección de la
  clase inválida del script inicial), Chrome 159 headless vía CDP, perfil
  `t9_chrome_profile`; BD real en solo lectura. Se añadieron pruebas de persistencia y
  rendimiento en el navegador y se detuvieron el servidor prod y Chrome al terminar.
- **Cierre de observaciones (2026-12-31, `E-TEMA-11`):** copia aislada del proyecto en
  `/tmp/opencode/spec003-obs1/app` (fuera del repositorio), con `.web` copiado y el `.venv`
  original invocado desde ella; `data/inventario.db` de la copia se generó vacía con
  `db.init_db()` (0 reactivos, 0 bibliográficos) para el escenario «vacio» y se sustituyó por
  un archivo de bytes inválidos, no SQLite, para el escenario «fallo». Build de producción en
  el puerto 3021 (`--env prod --frontend-port 3021 --backend-port 3021`), Chrome 159 headless
  en Windows con perfil `spec003-obs1-chrome`, controlado por CDP desde Node v24.15.0. Se
  validaron ambas secciones, ambos modos y escritorio 1280×800 / móvil 375×812 (16 capturas
  nuevas en `capturas/E-TEMA-11-*.png`). La BD real, el Excel, el código y los assets del
  repositorio no se modificaron; el servidor de la copia y Chrome se detuvieron al terminar.

## Registro de consola, red y assets (transversal, E-TEMA-09)

- `Runtime.consoleAPICalled`: **0 errores**; únicamente un mensaje de tipo `log`
  `Disconnect websocket on page navigation` al recargar, comportamiento normal de Reflex.
- `Runtime.exceptionThrown`: **0 excepciones** (incluidas las sesiones de cambio de tema,
  portales, modales, drawer y fallback simulado).
- `Log.entryAdded`: **0 errores/warnings**.
- `Network.responseReceived`: **0 respuestas 4xx/5xx**.
  `/` (`http://localhost:3010/`), `/logo_ucv.png` y `/logo_ciencias.webp` respondieron **200**;
  las imágenes cargaron completas (`naturalWidth` 500 y 84; `naturalHeight` 497 y 150).
- No se observaron literales técnicos en pantalla: la comprobación de `document.body.innerText`
  no encontró `None`, `null`, `undefined` ni `Traceback`; se ven los textos en español
  «Reactivos y Muestras», «Biblioteca», «Buscar en Reactivos y Muestras», etc.

## Evidencia por clave

### E-TEMA-01 — Escritorio, orden de sidebar, selector visible y placa de logos

Capturas: `capturas/E-TEMA-01-escritorio-claro.png`, `capturas/E-TEMA-01-escritorio-oscuro.png`,
`capturas/E-TEMA-01-intermedio-claro.png`, `capturas/E-TEMA-01-intermedio-oscuro.png`,
`capturas/E-TEMA-01-sidebar-scroll.png`.

- **1280×800 (claro y oscuro):** `.layout-sidebar` `display: flex`, `position: fixed`, ancho
  240 px, altura 800 px; `.layout-barra-superior` `display: none`. `document.documentElement`
  tiene clase `light` o `dark` según la preferencia elegida.
- **Orden de la sidebar (de arriba abajo):** contenedor `.placa-logos` (dos logos), párrafo con
  `branding.TITULO_APLICACION` («Inventario del Laboratorio de Biofísica»), `<nav>` con
  «Reactivos y Muestras 493» y «Biblioteca 79», y pie `.layout-pie-sidebar` con el selector
  completo (`Claro`, `Oscuro`, `Sistema`) y el subtítulo «IBE · Facultad de Ciencias · UCV».
- **Selector visible sin desplazarse a 1280×800:** rectángulo del selector completo
  `x=16..223`, `y=699..761` en oscuro (incluye el texto de estado «Modo activo: oscuro») y
  `y=713..761` en claro (sin texto de estado); ambos `bottom=761 <= 800`. La sidebar tiene
  `overflow-y: auto` y `scrollHeight=800 = clientHeight=800` (sin scroll necesario a 800 px).
- **Scroll interno si falta altura:** a 1280×320 la sidebar mantiene `overflow-y: auto`,
  `scrollHeight=324 > clientHeight=320`; al fijar `sidebar.scrollTop=80` el scroll interno
  avanzó a `4` (máximo alcanzable en esa prueba) y `window.scrollY` permaneció en `0`.
- **Ancho intermedio 1024×768 (claro y oscuro):** se mantiene el layout de escritorio:
  sidebar `display: flex` con ancho 240 px, barra móvil `display: none`, selector completo en
  el pie con `bottom=729 <= 768`; `innerWidth=1024`, `scrollWidth=1009` (sin scroll
  horizontal). Capturas `E-TEMA-01-intermedio-*.png`.
- **Placa de logos:** en claro `.placa-logos` tiene fondo `rgba(0,0,0,0)`, padding 0 y radio 0
  (sin cambio visual); en oscuro tiene fondo `rgb(248,250,252)` (`#F8FAFC`), padding
  `4.8px 7.2px` y radio `8px`, situada solo detrás de los logos. En 1024×768 se comporta igual.
- **Colores del layout:** sidebar oscura `background rgb(30,41,59)` / texto
  `rgb(248,250,252)`; clara `rgb(255,255,255)` / `rgb(17,24,39)`. Fondo de página oscuro
  `rgb(15,23,42)` y claro `rgb(243,244,246)`.

### E-TEMA-02 — Móvil 375×812: barra superior, selector compacto, drawer y sin scroll horizontal

Capturas: `capturas/E-TEMA-02-movil-claro.png`, `capturas/E-TEMA-02-movil-oscuro.png`,
`capturas/E-TEMA-06-drawer-claro.png`, `capturas/E-TEMA-06-drawer-oscuro.png`.

- **Viewport 375×812:** `innerWidth=375`; `scrollWidth=360` en el contenido base
  (`360 <= 375`, sin scroll horizontal); con modal o drawer abiertos `scrollWidth=375 <= 375`.
- **Barra superior móvil:** `.layout-barra-superior` `display: flex`, `height=56px`
  (`3.5rem`) y `border-bottom` tokenizado; `.layout-sidebar` `display: none`. El contenido
  `.layout-contenido` tiene `margin-top: 56px` y su rectángulo empieza en `y=56` (no queda
  tapado).
- **Contenido de la barra:** `.placa-logos` con los dos logos (32×32), selector compacto y
  botón «Menú». El botón `#boton-menu-drawer` mide 70×44 px, tiene
  `aria-label="Abrir menú de navegación"`, `aria-expanded="false"` y `aria-haspopup="dialog"`.
- **Selector compacto:** tres controles `44×44 px` exactos (`Claro` `x=130..174`, `Oscuro`
  `x=178..222`, `Sistema` `x=226..270`, `y=6..50`), cada uno con icono Lucide `svg` con
  `aria-hidden="true"`, `title` en español (`Claro`/`Oscuro`/`Sistema`) y `aria-label` idéntico.
- **Una sola versión visible y accesible:** en desktop hay 2 `radiogroup` en el DOM y solo 1
  visible (`getClientRects().length > 0`); el otro está dentro de `.layout-sidebar` con
  `display: none`. En móvil ocurre lo contrario: solo el compacto es visible; el completo queda
  dentro de `.layout-sidebar { display:none !important }`. `display:none` excluye al oculto del
  árbol de accesibilidad y del orden de Tab.
- **Drawer:** ocupa `x=0..288`, `y=0..812` en ambos modos, `role="dialog"`; **no contiene
  selector** (`[role=radiogroup]` = 0 y el texto «Tema de la interfaz» no aparece). Overlay
  `rgba(17,24,39,0.45)` en claro y `rgba(2,6,23,0.72)` en oscuro; panel
  `rgb(255,255,255)`/`rgb(17,24,39)` en claro y `rgb(30,41,59)`/`rgb(248,250,252)` en oscuro;
  placa de logos clara `rgb(248,250,252)` solo en oscuro.
- **Cierre con Escape:** el drawer desaparece, `aria-expanded="false"` y el foco vuelve a
  `document.activeElement.id === "boton-menu-drawer"` (verificado en ambos modos).
- **Capturas móviles:** Reactivos en claro/oscuro, drawer en claro/oscuro y modal móvil oscuro
  (`E-TEMA-09-movil-modal-oscuro.png`).

### E-TEMA-03 — Accesibilidad del selector de tema

Captura: `capturas/E-TEMA-03-selector-foco.png`.

- **Semántica:** grupo visible con `role="radiogroup"` y `aria-label="Tema de la interfaz"`;
  tres `role="radio"` en orden **Claro, Oscuro, Sistema**, nombres accesibles en español vía
  `aria-label` (y texto visible en escritorio). En escritorio la variante compacta oculta no
  aporta nombres; en móvil los iconos tienen `aria-hidden="true"` y el botón tiene `title` y
  `aria-label`.
- **Estado y roving tabindex:** exactamente una opción con `aria-checked="true"` y `tabIndex=0`;
  las otras dos con `aria-checked="false"` y `tabIndex=-1` (comprobado en `Claro` y `Oscuro`).
- **Flechas:** con foco en la opción activa, `ArrowLeft` desde «Sistema» movió foco y seleccionó
  «Oscuro» (`aria-checked` actualizado, `tabIndex` `[ -1, 0, -1 ]`, tema oscuro); otro
  `ArrowLeft` seleccionó «Claro» (tema claro); `ArrowRight` volvió a «Oscuro». El manejador
  `onKeyDown` es una función JS real en el componente (no un objeto).
- **Enter/Espacio:** con foco programático en «Claro», `Enter` la seleccionó y aplicó tema
  claro; con foco en «Oscuro», `Espacio` la seleccionó y aplicó tema oscuro.
- **Foco visible:** la opción enfocada con teclado cumple `:focus-visible` y muestra
  `outline: solid 2px`: `rgb(147,197,253)` (`anillo_foco` oscuro) en oscuro y
  `rgb(29,78,216)` (`anillo_foco` claro) en claro.
- **Dos señales visuales:** la opción activa tiene borde (`acento`: `rgb(29,78,216)` claro,
  `rgb(96,165,250)` oscuro), fondo (`acento_suave`: `rgb(219,234,254)` / `rgb(23,37,84)`),
  texto (`acento_fuerte`: `rgb(30,58,138)` / `rgb(191,219,254)`) y peso 700 frente a 600 de las
  inactivas, además de la marca `✓` (`aria-hidden="true"`, `visibility: visible` solo en la
  activa; las inactivas `visibility: hidden`). Las inactivas usan borde `borde_fuerte`
  (`rgb(107,114,128)` / `rgb(148,163,184)`), fondo `superficie` y texto principal.
- **Anuncio del modo efectivo:** con «Sistema» seleccionado, `role="status"` con
  `aria-live="polite"` muestra «Modo activo: oscuro» con `prefers-color-scheme: dark` y
  «Modo activo: claro» con `prefers-color-scheme: light`; al cambiar la emulación del sistema
  se actualiza sin recargar. En móvil el texto visible es `sr-only` (accesible).

### E-TEMA-06 — Tema en toda la UI, portales y conservación de estado

Capturas: `capturas/E-TEMA-06-portal-claro.png`, `capturas/E-TEMA-06-portal-oscuro.png`,
`capturas/E-TEMA-06-modal-claro.png`, `capturas/E-TEMA-06-modal-oscuro.png`,
`capturas/E-TEMA-06-modal-sistema-claro.png`, `capturas/E-TEMA-06-modal-movil-claro.png`,
`capturas/E-TEMA-06-sin-resultados-claro.png`,
`capturas/E-TEMA-06-sin-resultados-oscuro.png`,
`capturas/E-TEMA-06-drawer-claro.png`, `capturas/E-TEMA-06-drawer-oscuro.png`.

**Colores computados en ambos modos (claro → oscuro):**

| Elemento / estado | Claro | Oscuro |
|---|---|---|
| Página / texto principal | `#F3F4F6` / `#111827` | `#0F172A` / `#F8FAFC` |
| Sidebar | `#FFFFFF` / `#111827` | `#1E293B` / `#F8FAFC` |
| KPI activa (fondo / texto / borde) | `#DBEAFE` / `#1E3A8A` / `#1D4ED8` | `#172554` / `#BFDBFE` / `#60A5FA` |
| KPI inactiva (fondo / texto / borde) | `#FFFFFF` / `#111827` / `#6B7280` | `#1E293B` / `#F8FAFC` / `#94A3B8` |
| Búsqueda (fondo / texto / borde / placeholder) | `#FFFFFF` / `#111827` / `#6B7280` / `#6B7280` | `#1E293B` / `#F8FAFC` / `#94A3B8` / `#94A3B8` |
| Cabecera tabla (fondo / texto / borde inferior) | `#FFFFFF` / `#111827` / `#6B7280` | `#1E293B` / `#F8FAFC` / `#94A3B8` |
| Filas (normal / alterna / hover) | `#FFFFFF` / `#F9FAFB` / `#EFF6FF` | `#1E293B` / `#162032` / `#334155` |
| Paginación (habilitada / deshabilitada) | `#FFFFFF` `#111827` / `#F3F4F6` `#9CA3AF` | `#1E293B` `#F8FAFC` / `#1E293B` `#64748B` |
| Switch (pista off / on, thumb) | `#6B7280` / `#1D4ED8`, `#FFFFFF` | `#94A3B8` / `#60A5FA`, `#1E293B` |
| Selector activo (borde / fondo / texto / peso) | `#1D4ED8` / `#DBEAFE` / `#1E3A8A` / 700 | `#60A5FA` / `#172554` / `#BFDBFE` / 700 |
| Selector inactivo (borde / fondo / texto / peso) | `#6B7280` / `#FFFFFF` / `#111827` / 600 | `#94A3B8` / `#1E293B` / `#F8FAFC` / 600 |

- **Portal del selector de ubicación (sin forzado claro):**
  - Claro: portal `.filtro-select-content` `background rgb(255,255,255)`,
    `color rgb(17,24,39)`, borde `rgb(107,114,128)`; opción seleccionada/resaltada
    `background rgb(219,234,254)` / `color rgb(30,58,138)`; etiqueta de grupo
    `color rgb(75,85,99)`; indicador `rgb(29,78,216)`; trigger blanco con borde
    `rgb(107,114,128)`.
  - Oscuro: portal `background rgb(30,41,59)` (`portal_fondo` oscuro),
    `color rgb(248,250,252)`, borde `rgb(148,163,184)`; opción
    seleccionada/resaltada `background rgb(23,37,84)` / `color rgb(191,219,254)`
    (`acento_suave`/`acento_fuerte` oscuros); etiqueta `color rgb(203,213,225)`; indicador
    `rgb(96,165,250)`; trigger `rgb(30,41,59)` con borde `rgb(148,163,184)`.
  - El portal mantiene 38 ítems y 3 etiquetas de grupo (Estantes, Nevera, Mesón 3 central).
- **Ficha modal (`rx.dialog`, 16 bloques):**
  - Claro: contenido `rgb(255,255,255)` / texto `rgb(17,24,39)`, borde
    `rgb(209,213,219)`, overlay `rgba(17,24,39,0.45)`, título `rgb(17,24,39)`, `dt`
    `rgb(75,85,99)`, `dd` `rgb(17,24,39)`, botón cerrar `rgb(255,255,255)` con borde
    `rgb(107,114,128)`.
  - Oscuro: contenido `rgb(30,41,59)` / texto `rgb(248,250,252)`, borde
    `rgb(51,65,85)`, overlay `rgba(2,6,23,0.72)`, título `rgb(248,250,252)`, `dt`
    `rgb(203,213,225)`, `dd` `rgb(248,250,252)`, botón cerrar `rgb(30,41,59)` con borde
    `rgb(148,163,184)`.
  - Conserva `role="dialog"`, `aria-modal="true"`, `aria-label` (p. ej. «1,3- Propandiol»),
    foco inicial dentro (`focusInside=true`), 16 bloques y `overflow-y: auto`,
    `overflow-x: hidden`; ancho 640 px en escritorio y 338 px en 375 px.
  - **Modal móvil en claro (375×812):** `role="dialog"`, `aria-modal="true"`,
    `aria-label="1,3- Propandiol"`, fondo `rgb(255,255,255)`, texto `rgb(17,24,39)`, borde
    `rgb(209,213,219)`, 16 bloques, ancho 338 px (borde derecho 356), `scrollWidth=375 <=
    innerWidth=375`, `overflow-y: auto` y `overflow-x: hidden`; captura
    `E-TEMA-06-modal-movil-claro.png`.
- **Estado sin resultados (vacío de filtros):** con búsqueda «zzzzzz» aparecen
  «No hay reactivos que coincidan con los filtros seleccionados.», 0 filas, resumen
  «0 resultados» y botón «Limpiar filtros». Claro: caja `rgb(249,250,251)`, borde discontinuo
  `rgb(107,114,128)`, texto `rgb(17,24,39)`, botón `rgb(29,78,216)`/`rgb(255,255,255)`.
  Oscuro: caja `rgb(17,28,46)`, borde discontinuo `rgb(148,163,184)`, texto
  `rgb(248,250,252)`, botón `rgb(96,165,250)`/`rgb(11,18,32)`.
- **Conservación de estado al cambiar tema (sin releer BD):** con Reactivos activo,
  búsqueda «a», tarjeta KPI «Estantes» activa y página 2 («Mostrando 26–50 de 182»,
  «Página 2 de 8», 25 filas), al pulsar «Claro» se mantuvieron exactamente `h1`, valor del
  input «a», KPI «Estantes 198», resumen, página y 25 filas; `themeClass` pasó a `light` y las
  peticiones de red (`requests=0`) y mensajes WebSocket (`wsSent=0`, `wsReceived=0`) fueron
  cero. Después, con «Sistema» activo y la ficha del reactivo abierta («Agar de dextrosa»,
  16 bloques), el cambio de `prefers-color-scheme` de oscuro a claro actualizó el modal
  (`rgb(30,41,59)` → `rgb(255,255,255)`), overlay y textos sin cerrarlo, conservando
  búsqueda «a», resumen «26–50 de 182», página 2 y los 16 bloques, con `requests=0`,
  `wsSent=0`, `wsReceived=0`.
- **NFPA en ambos modos:** los cuadros con dato conservan colores fijos idénticos en claro y
  oscuro (`salud rgb(29,78,216)`, `inflamabilidad rgb(185,28,28)`, `reactividad
  rgb(250,204,21)`, `específico rgb(255,255,255)`, bordes `rgb(107,114,128)`); los ausentes
  usan neutros adaptables (`rgb(55,65,81)` fondo y `rgb(243,244,246)` texto en oscuro;
  `rgb(229,231,235)` / `rgb(55,65,81)` en claro). En el caso mixto
  «Salud: 2; Inflamabilidad: 2; Reactividad: 0; Peligro específico: sin dato» el cuarto cuadro
  se mostró con `—` y fondo `rgb(55,65,81)`, no con el blanco fijo.

### E-TEMA-07 — Matriz de contraste AA medida en navegador

Método: en Chrome, en cada modo se leyó `getComputedStyle` de los elementos resueltos y de las
variables CSS de la raíz (`--tema-*` y `--nfpa-*`) y se calculó la razón WCAG 2.1 con la fórmula
de luminancia relativa. Todos los pares de la matriz de RNF-2 superan el umbral (texto ≥4.5;
componentes/bordes/foco ≥3):

| Par medido (peor caso del grupo) | Claro | Oscuro | Mínimo |
|---|---:|---:|---:|
| `texto_principal` / `fondo_pagina`, `superficie`, `superficie_alterna`, `superficie_hover` | 16.12 / 17.74 / 16.98 / 16.30 | 17.06 / 13.98 / 15.60 / 9.90 | 4.5 |
| `texto_secundario` / los mismos fondos | 6.87 / 7.56 / 7.23 / 6.94 | 12.02 / 9.85 / 10.99 / 6.97 | 4.5 |
| `texto_sobre_acento` / `acento` | 6.70 | 7.36 | 4.5 |
| `acento_fuerte` / `acento_suave` | 8.49 | 10.34 | 4.5 |
| `texto_atenuado` (placeholder) / `superficie` | 4.83 | 5.71 | 4.5 |
| Selector inactivo `texto_principal` / `superficie`; activo `acento_fuerte` / `acento_suave` | 17.74; 8.49 | 13.98; 10.34 | 4.5 |
| `nfpa_ausente_texto` / `nfpa_ausente_fondo` | 8.33 | 9.37 | 4.5 |
| `estado_vacio_texto` / `estado_vacio_fondo` | 16.98 | 16.33 | 4.5 |
| `estado_error_texto` / `estado_error_fondo` | 9.16 | 13.22 | 4.5 |
| NFPA fijo: texto sobre azul/rojo/amarillo/blanco | 6.70 / 6.47 / 11.58 / 17.74 | iguales (fijo) | 4.5 |
| `acento` frente a `fondo_pagina` / `superficie` | 6.09 / 6.70 | 7.02 / 5.75 | 3 |
| `borde_fuerte` frente a `fondo_pagina` / `superficie` / `portal_fondo` | 4.39 / 4.83 / 4.83 | 6.96 / 5.71 / 5.71 | 3 |
| `anillo_foco` frente a `fondo_pagina` / `superficie` / `acento_suave` | 6.09 / 6.70 / 5.49 | 9.90 / 8.11 / 8.15 | 3 |
| `estado_vacio_borde` frente a `fondo_pagina` / `superficie` | 4.39 / 4.83 | 6.96 / 5.71 | 3 |
| `estado_error_borde` frente a `fondo_pagina` / `superficie` | 5.88 / 6.47 | 9.41 / 7.71 | 3 |
| `nfpa_ausente_borde` frente a `superficie` / `fondo_pagina` | 4.83 / 4.39 | 5.76 / 7.03 | 3 |
| Borde fijo NFPA frente a `superficie` / `fondo_pagina` | 4.83 / 4.39 | 3.03 / 3.69 | 3 |
| Foco visible del selector (medido en `:focus-visible`) | `rgb(29,78,216)` 2px sólido | `rgb(147,197,253)` 2px sólido | 3 |
| Fallback de marca sobre fondo efectivo | 17.74 | 17.06 | 4.5 |

Ratios de elementos reales (claro / oscuro): sidebar 17.74 / 13.98; KPI activa 8.49 / 10.34;
KPI inactiva 17.74 / 13.98; borde KPI activa sobre su fondo 5.49 / 5.78; borde KPI inactiva
sobre superficie 4.83 / 5.71; cabecera de tabla 17.74 / 13.98; fila normal 17.74 / 13.98;
fila alterna 16.98 / 15.60; placeholder 4.83 / 5.71; portal (fondo/texto) 17.74 / 13.98;
opción marcada del portal 8.49 / 10.34; etiqueta de grupo del portal 7.56 / 9.85; modal
(título/valores) 17.74 / 13.98; `dt` del modal 7.56 / 9.85; caja de sin resultados 16.98 /
16.33; botón Limpiar filtros 6.70 / 7.36.

Los controles deshabilitados de paginación quedan exentos de contraste como permite WCAG
(medidos 2.31 en claro y 3.07 en oscuro) y se distinguen de los habilitados por tokens
`deshabilitado_*`, opacidad 0.45 y `disabled`.

### E-TEMA-08 — Logos, placa y fallback

Capturas: `capturas/E-TEMA-01-escritorio-oscuro.png`,
`capturas/E-TEMA-02-movil-oscuro.png`, `capturas/E-TEMA-06-drawer-oscuro.png`,
`capturas/E-TEMA-08-fallback-claro.png`, `capturas/E-TEMA-08-fallback-oscuro.png`.

- Los assets no cambiaron y responden 200: `/logo_ucv.png` (`500×497`, `complete=true`) y
  `/logo_ciencias.webp` (`84×150`, `complete=true`); `alt` institucionales en español
  («Universidad Central de Venezuela» y «Facultad de Ciencias · Universidad Central de
  Venezuela»). No se modificaron `assets/` ni `branding.py`.
- **Placa solo en oscuro:** sidebar `rgb(248,250,252)` + padding/radio; barra superior móvil
  `rgb(248,250,252)`; drawer `rgb(248,250,252)`. En claro las tres placas tienen fondo
  transparente (`rgba(0,0,0,0)`), padding 0 y radio 0.
- **Fallback:** simulando en el navegador el estado de fallo (imagen oculta y span de respaldo
  visible) se midió texto `rgb(17,24,39)` sobre blanco efectivo `rgb(255,255,255)` = **17.74**
  en claro, y texto `rgb(15,23,42)` sobre placa `rgb(248,250,252)` = **17.06** en oscuro.
  Antes de la corrección de T8 el fallback oscuro era `rgb(248,250,252)` sobre
  `rgb(248,250,252)` (1.00); se corrigió en `layout.py` (ver Hallazgos).

### E-TEMA-09 — Consola, red, scroll horizontal y textos

- **Consola:** 0 errores, 0 excepciones, 0 warnings; solo el `log` informativo
  `Disconnect websocket on page navigation` al recargar.
- **Red:** 0 respuestas 4xx/5xx; `/`, `/logo_ucv.png` y `/logo_ciencias.webp` 200.
- **`scrollWidth <= innerWidth`:**
  - Escritorio 1280×800: `scrollWidth=1265 <= 1280`; con modal abierto
    `scrollWidth=1280 <= 1280`.
  - Intermedio 1024×768: `scrollWidth=1009 <= 1024`.
  - Móvil 375×812: `scrollWidth=360 <= 375`; con modal abierto `scrollWidth=375 <= 375`;
    con drawer abierto `scrollWidth=375 <= 375`.
  - Modal en móvil: ancho 338 px, borde derecho 356 px, `overflow-y: auto`, `overflow-x:
    hidden`, 16 bloques; sin scroll horizontal.
- **Textos:** todo el texto visible y accesible revisado está en español (selector, etiquetas,
  botones, estados); no aparecen `None`, `null`, `undefined` ni `Traceback`.
- **Selector en modal/drawer:** ni el modal ni el drawer contienen `[role=radiogroup]` ni el
  texto «Tema de la interfaz»; solo existe una versión visible del selector en cada viewport.

### E-TEMA-04 — Persistencia, almacenamiento y primer pintado

Capturas: `capturas/E-TEMA-04-primer-acceso-sistema-claro.png`,
`capturas/E-TEMA-04-primer-acceso-sistema-oscuro.png`,
`capturas/E-TEMA-04-claro-persistente.png`, `capturas/E-TEMA-04-nueva-pestana-claro.png`,
`capturas/E-TEMA-04-oscuro-persistente.png`, `capturas/E-TEMA-04-invalido-saneado.png`,
`capturas/E-TEMA-04-recarga-oscuro.png`,
`capturas/E-TEMA-04-storage-bloqueado.png`,
`capturas/E-TEMA-04-storage-bloqueado-cambio.png`,
`capturas/E-TEMA-04-storage-bloqueado-recarga.png`,
`capturas/E-TEMA-04-fallo-escritura-invalido.png`,
`capturas/E-TEMA-04-fallo-escritura-cambio.png`.

- **Primer acceso sin preferencia (perfil nuevo y `localStorage["theme"]` eliminado):**
  - Con `prefers-color-scheme: light`: `html` con clase `light`, tema resuelto claro
    (`--tema-fondo-pagina=#F3F4F6`), selector en «Sistema» (`aria-checked=true`), estado
    «Modo activo: claro», `localStorage["theme"]="system"`; 0 errores de consola.
  - Con `prefers-color-scheme: dark`: `html.dark`, tema oscuro
    (`--tema-fondo-pagina=#0F172A`), selector en «Sistema», estado «Modo activo: oscuro»,
    `localStorage["theme"]="system"`; 0 errores.
- **Selección explícita Claro persiste:** al pulsar «Claro», `localStorage["theme"]="light"`,
  clase `light`, selector Claro. Tras recargar con el SO emulado en oscuro: sigue `light`,
  selector Claro y `localStorage="light"`. Tras cerrar la pestaña y abrir una nueva pestaña/
  sesión en el mismo perfil de Chrome (SO oscuro): sigue `light`/Claro.
- **Selección explícita Oscuro persiste:** al pulsar «Oscuro», `localStorage["theme"]="dark"`,
  clase `dark`, selector Oscuro. Tras recargar: `dark`/Oscuro/`dark`. Tras cerrar y abrir nueva
  pestaña con SO emulado claro: sigue `dark`/Oscuro/`dark`.
- **«Sistema» se guarda como tal:** al pulsar «Sistema», `localStorage["theme"]="system"` (no
  `light`/`dark`). Al recargar con SO claro: `light`/Sistema/«Modo activo: claro»; al cambiar
  `prefers-color-scheme` a oscuro: `dark`/Sistema/«Modo activo: oscuro»; al volver a claro:
  `light`/Sistema/«Modo activo: claro»; el valor almacenado permanece `system`.
- **Valor inválido en `localStorage["theme"]`:** con `"purple"` y con `"LIGHT"` (mayúsculas no
  reconocidas por la normalización estricta de T1) el script inicial sanea el almacenamiento a
  `"system"`, el selector queda en «Sistema», el modo efectivo sigue a `prefers-color-scheme`
  (`light` con el SO emulado claro), el estado anuncia «Modo activo: claro» y no hay errores
  visibles ni de consola (`consoleErrors=0`, `exceptions=0`, `logs=[]`, `networkErrors=0`). El
  script inicial retira también la clase inválida que la precarga de Reflex hubiera añadido
  (`purple`/`LIGHT`); la clase final de `html` es solo `light` o `dark`.
- **Fallo solo de escritura de `localStorage` (lectura funcional, `Storage.prototype.setItem`
  lanza `QuotaExceededError`):** se inyectó antes de los scripts de la página un `setItem` que
  incrementa `window.__writeFailAttempts` y lanza; el script inicial envuelve
  `Storage.prototype.setItem` de forma idempotente (`__temaSeguro`) y también enmascara a
  `"system"` la lectura de un `"theme"` inválido para que el proveedor React no emita
  `console.error`.
  - Con valor guardado inválido `"purple"` y SO emulado claro: la app carga en `light`/Sistema
    con «Modo activo: claro», `localStorage.getItem("theme")` devuelve `"system"` mediante la
    lectura protegida (el valor crudo no se puede reescribir porque la escritura falla),
    `setItemWrapped=true`, `writeFailAttempts=3`, `consoleErrors=0`, `exceptions=0`,
    `logs=[]`, `networkErrors=0`. Captura `E-TEMA-04-fallo-escritura-invalido.png`.
  - Pulsar «Oscuro» aplica el tema en memoria (`dark`/Oscuro, `--tema-fondo-pagina=#0F172A`,
    sidebar `rgb(30,41,59)`), `writeFailAttempts=5`, sin errores; captura
    `E-TEMA-04-fallo-escritura-cambio.png`. Al recargar vuelve a `light`/Sistema con 0 errores.
  - Sin valor guardado: carga en `light`/Sistema; pulsar «Oscuro» aplica `dark` en memoria;
    al recargar vuelve a `light`/Sistema; 0 errores (intentos de escritura capturados).
  - Con valor válido `"dark"` y SO claro: carga en `dark`/Oscuro; pulsar «Claro» aplica
    `light`/Claro en memoria; al recargar vuelve a `dark`/Oscuro (la lectura del valor válido
    se conserva); 0 errores.
- **Almacenamiento bloqueado:** se inyectó antes de cualquier script de la página un getter de
  `window.localStorage` que lanza `DOMException("SecurityError")`
  (`Page.addScriptToEvaluateOnNewDocument`). La app carga desde el servidor y muestra
  «Reactivos y Muestras» y las 25 filas; el modo inicial sigue a `prefers-color-scheme`
  (`dark`/Sistema/«Modo activo: oscuro»), leer `localStorage` lanza `SecurityError`. Al pulsar
  «Claro» el tema cambia en memoria a `light`/Claro durante la sesión; al recargar vuelve a
  `dark`/Sistema/«Modo activo: oscuro». Revalidado tras envolver `Storage.prototype`: `read`
  lanza `SecurityError`, `writeFailAttempts=0`, 0 errores visibles, 0 errores de consola,
  0 excepciones y 0 respuestas 4xx/5xx.
- **Recarga con oscuro guardado sin destello:** guardado `theme="dark"` con
  `prefers-color-scheme` emulado en **claro** y recarga instrumentada con
  `Page.addScriptToEvaluateOnNewDocument` (observador de atributos de `html` + `rAF` +
  `readystatechange`). Traza medida: a **12.5 ms** se crea `html` aún sin clase; a **13.2 ms**
  la precarga ya aplica `class="dark"` y `colorScheme="dark"`; a **13.6 ms** la variable
  `--tema-fondo-pagina` resuelve `#0F172A`; en el primer `requestAnimationFrame` (**31.3 ms**)
  y en `first-paint`/`first-contentful-paint` (**72 ms**) la clase sigue siendo `dark` y
  `--tema-fondo-pagina=#0F172A`. En ningún punto de la traza aparece `light`. La captura
  `E-TEMA-04-recarga-oscuro.png` muestra el resultado oscuro estable.
- **Preferencia fuera del servidor y de la BD:** al cambiar de tema se registraron
  `requests=0`, `wsSent=0`, `wsReceived=0`; `document.cookie=""`; `localStorage` contiene el
  valor elegido (`light` en la prueba). La preferencia no viaja en peticiones ni WebSocket y no
  se escribe en SQLite (hash y tamaño de `data/inventario.db` idénticos antes/después:
  SHA-256 `f4aa23a67f90ea546b0c8a7e8b30a62bcf81f6dae7ff0bd48e1ef9612b4253e9`, 73 728 bytes;
  Excel `1618286eff75a6b585524dc86a038c9cb01d154900317fa912dca78cf8f12c39`, 52 670 bytes;
  conteos 493/79; la app y las verificaciones consultaron la BD en solo lectura).

### E-TEMA-05 — Sincronía con el sistema operativo y anuncio del modo efectivo

Capturas: `capturas/E-TEMA-05-modal-sistema-claro.png`,
`capturas/E-TEMA-05-modal-sistema-oscuro.png`,
`capturas/E-TEMA-05-drawer-sistema-claro.png`,
`capturas/E-TEMA-05-drawer-sistema-oscuro.png`,
`capturas/E-TEMA-05-portal-sistema-oscuro.png`,
`capturas/E-TEMA-05-portal-sistema-claro.png`.

- **«Sistema» + ficha modal abierta (escritorio 1280×800):** con «Sistema» y
  `prefers-color-scheme: dark` se abrió la ficha de «1,3- Propandiol» (`role=dialog`,
  `aria-modal=true`, 16 bloques): fondo `rgb(30,41,59)`, overlay `rgba(2,6,23,0.72)`, estado
  «Modo activo: oscuro» (`role=status`, `aria-live=polite`). Al cambiar la emulación a
  `light` sin recargar: la ficha sigue abierta con el mismo `aria-label` y 16 bloques, fondo
  `rgb(255,255,255)`, texto `rgb(17,24,39)`, overlay `rgba(17,24,39,0.45)`, estado «Modo
  activo: claro». Al volver a `dark`, la ficha continúa abierta y vuelve a `rgb(30,41,59)` /
  overlay oscuro / «Modo activo: oscuro». El marcador de página y `performance.getEntriesByType("navigation").length=1`
  no cambiaron (sin recarga); en ambos cambios `requests=0`, `wsSent=0`, `wsReceived=0`.
- **«Sistema» + drawer abierto (móvil 375×812):** con «Sistema» y SO oscuro se abrió el drawer
  (`role=dialog`, 288×812): fondo `rgb(30,41,59)`, overlay `rgba(2,6,23,0.72)` y estado
  «Modo activo: oscuro». Al emular `light`: el drawer sigue abierto, sin selector dentro,
  fondo `rgb(255,255,255)`, overlay `rgba(17,24,39,0.45)`, estado «Modo activo: claro»; al
  volver a `dark` regresa a `rgb(30,41,59)` / overlay oscuro / «Modo activo: oscuro». Sin
  recarga (marcador y `navEntries=1`), con `requests=0`, `wsSent=0`, `wsReceived=0`. Cerrar
  con Escape devolvió el foco a `boton-menu-drawer`.
- **«Sistema» + desplegable de ubicación abierto:** con «Sistema» y SO oscuro se abrió el
  selector de ubicación (`.filtro-select-content`, `role=listbox`): portal `rgb(30,41,59)`,
  texto `rgb(248,250,252)`, borde `rgb(148,163,184)`, opción marcada `rgb(23,37,84)` /
  `rgb(191,219,254)`, etiqueta `rgb(203,213,225)`, estado «Modo activo: oscuro». Al cambiar
  `prefers-color-scheme` a claro sin cerrar el portal: sigue abierto con fondo
  `rgb(255,255,255)`, texto `rgb(17,24,39)`, borde `rgb(107,114,128)`, opción marcada
  `rgb(219,234,254)` / `rgb(30,58,138)` y etiqueta `rgb(75,85,99)`, estado «Modo activo:
  claro»; `requests=0`, `wsSent=0`, `wsReceived=0`. Capturas
  `E-TEMA-05-portal-sistema-oscuro.png` y `E-TEMA-05-portal-sistema-claro.png`.
- **Selección explícita ignora el SO:** con «Claro» seleccionado y SO emulado oscuro (y luego
  claro) el tema permanece `light`, selector Claro, `localStorage="light"` y el estado del
  selector queda vacío (el estado «Modo activo» solo aplica a «Sistema»). Con «Oscuro»
  seleccionado y SO claro (y luego oscuro) permanece `dark`/Oscuro/`dark`. El anuncio
  `role=status`/`aria-live=polite` es coherente con el modo efectivo en cada transición de
  «Sistema».

### E-TEMA-10 — Rendimiento local, build de producción e integridad

- **Cambio de tema <500 ms sin recargar ni releer BD:** medido en la página (de `click` a dos
  `requestAnimationFrame` con clase y variable CSS actualizadas) para Oscuro → Claro → Oscuro →
  Claro: **28.5 ms, 48.8 ms, 49.8 ms y 49.0 ms** (máximo 49.8 ms). En cada cambio se verificó
  `--tema-fondo-pagina` (`#0F172A`/`#F3F4F6`) y el fondo de la sidebar
  (`rgb(30,41,59)`/`rgb(255,255,255)`). El marcador de página permaneció, `navEntries=1` y
  `requests=0`, `wsSent=0`, `wsReceived=0`: sin recarga ni relectura de BD.
- **Muestra de umbrales de la spec 002 (build de producción local, WSL2 + Chrome headless):**
  - Carga inicial hasta 25 filas visibles (`MutationObserver` + `performance.now()`):
    **196.1 ms** (< 3000 ms); TTFB 3.9 ms; `DOMContentLoaded` 73.4 ms; `load` 98.5 ms;
    `first-paint`/`first-contentful-paint` 76 ms. Medición Node con ida/vuelta CDP: 636 ms
    (solo como referencia del arnés).
  - Filtro KPI «Estantes»: **19.5 ms**; volver a «Total de reactivos»: **21.4 ms** (< 500 ms).
  - Cambio de sección a Biblioteca: **26.5 ms**; vuelta a Reactivos: **33.0 ms** (< 500 ms).
  - Paginación «Siguiente»: **22.2 ms**; «Anterior»: **16.7 ms** (< 500 ms).
  - Búsqueda con debounce (configurado `DEBOUNCE_MS=250`): «acido» **278.5 ms**, «1-Butanol»
    **267.9 ms**, limpiar **274.4 ms** desde el evento `input` hasta el resumen actualizado
    (incluye debounce + ida/vuelta local; < 300 ms).
- **Build de producción sin internet ni Docker:** 27 peticiones iniciales, todas `GET` a
  `http://localhost:3010` (incluidos `/`, `logo_ucv.png`, `logo_ciencias.webp`, assets JS/CSS
  del build), todas con respuesta 200; ningún origen externo; no se usó Docker ni servicios
  online. `pyproject.toml`/`uv.lock` no cambiaron y no se añadieron dependencias.
- **Integridad y cierre técnico:** `git diff --quiet` sin diferencias en los archivos
  versionados prohibidos `models.py`, `db.py`, `rxconfig.py`, `pyproject.toml`,
  `scripts/seed_excel.py` (exit 0; `git diff` no cubre archivos untracked). `estado.py` y
  `assets/` están untracked en este repositorio y se comprobaron por revisión de contenido y
  hashes —sin cambios—, no por `git diff`; `data/` y el Excel tampoco se modificaron.
  `data/inventario.db` mantiene SHA-256
  `f4aa23a67f90ea546b0c8a7e8b30a62bcf81f6dae7ff0bd48e1ef9612b4253e9` (73 728 bytes) y
  `data/inventario lab biofisica ibe.xlsx` mantiene
  `1618286eff75a6b585524dc86a038c9cb01d154900317fa912dca78cf8f12c39` (52 670 bytes); BD en
  solo lectura con 493 reactivos y 79 bibliográficos. La preferencia vive solo en
  `localStorage["theme"]` del navegador.
- **Limitación de medición:** los tiempos son del entorno local WSL2 + Chrome headless, no de
  la Raspberry Pi 4 física; no se midió memoria del proceso en la Pi.

### E-TEMA-11 — Cierre de observación 1: inventario vacío y fallo de lectura en copia aislada

Fecha: 2026-12-31. Los dos escenarios se ejecutaron sobre la copia aislada descrita en
«Entorno, build y método», sin tocar la BD real, el Excel, el código ni los assets del
repositorio. Capturas: 16 PNG `capturas/E-TEMA-11-{vacio,fallo}-{reactivos,biblioteca}-{escritorio,movil}-{claro,oscuro}.png`.

**Inventario vacío (BD de la copia con tablas vacías creadas por `db.init_db()`, 0 filas):**

- **Mensajes:** en «Reactivos y Muestras», «No hay reactivos ni muestras registrados.»; en
  «Biblioteca», «No hay materiales bibliográficos registrados.». Ambos con `role="status"`,
  visibles y sin restos de tablas ni filtros, en escritorio 1280×800 y móvil 375×812, en claro
  y oscuro.
- **Colores del aviso vacío (claro → oscuro):**
  - texto `rgb(17,24,39)` → `rgb(248,250,252)`;
  - fondo `rgb(249,250,251)` → `rgb(17,28,46)`;
  - borde discontinuo `1px rgb(107,114,128)` → `1px rgb(148,163,184)`;
  - radio `8px`, padding `16px`, tipografía `15px`/`400`.
  - Contraste texto/fondo medido: **16.98** en claro y **16.33** en oscuro (AA superado).
- **Conteos y estructura:** navegación lateral «Reactivos y Muestras 0» y «Biblioteca 0»;
  tarjetas KPI en 0; en móvil la barra superior mide 56 px y la sidebar queda oculta. El
  selector cambia entre claro y oscuro en la copia vacía, actualiza `html.light`/`html.dark`
  y `localStorage["theme"]`, sin errores. `scrollWidth = innerWidth` en ambos viewports.
- **Consola y red:** 0 errores, 0 excepciones, 0 warnings y 0 respuestas 4xx/5xx.

**Fallo de lectura (archivo `data/inventario.db` de la copia sustituido por bytes que no son
una base SQLite):**

- **Mensajes:** «No se pudieron cargar los reactivos y muestras. Inténtalo de nuevo.» en
  Reactivos y «No se pudieron cargar los datos de la Biblioteca. Inténtalo de nuevo.» en
  Biblioteca, ambos con `role="alert"` y visibles en escritorio/móvil y claro/oscuro.
- **Colores del bloque de error (claro → oscuro):** contenedor con fondo
  `rgb(254,242,242)` → `rgb(69,10,10)`, borde `rgb(185,28,28)` → `rgb(252,165,165)`, texto
  `rgb(127,29,29)` → `rgb(254,226,226)`. Contraste texto/fondo medido: **9.16** en claro y
  **13.22** en oscuro (AA superado).
- **Botón «Reintentar»:** visible, `104.875×44 px` (alto mínimo de 44 px), radio `8px`;
  claro `rgb(255,255,255)` sobre `rgb(29,78,216)`, oscuro `rgb(11,18,32)` sobre
  `rgb(96,165,250)`.
- **Contadores y KPI:** la navegación muestra «Reactivos y Muestras —» y «Biblioteca —»; los
  KPI muestran `—` y no un 0 que finge un inventario vacío. No aparece texto técnico ni traza
  (`None`, `null`, `undefined`, `Traceback`, `sqlite3`, «file is not a database» ausentes del
  texto visible).
- **Reintentar:** al pulsarlo con la BD aún corrupta se mantiene el mensaje de alerta de
  Reactivos, el tema oscuro y no se añaden errores de consola (`0` nuevos).
- **Consola, red e integridad:** 0 errores, 0 excepciones, 0 warnings, 0 respuestas 4xx/5xx;
  `scrollWidth = innerWidth` (1280/1280 en escritorio y 375/375 en móvil). La BD real conserva
  SHA-256 `f4aa23a67f90ea546b0c8a7e8b30a62bcf81f6dae7ff0bd48e1ef9612b4253e9` (73 728 bytes) y
  el Excel `1618286eff75a6b585524dc86a038c9cb01d154900317fa912dca78cf8f12c39` (52 670 bytes).

## Checklist `frontend-design`

- **Paleta:** claro institucional con neutros fríos y acento azul (`#1D4ED8`/`#1E3A8A`/
  `#DBEAFE`); oscuro neutro sobrio tipo slate (`#0F172A`, `#1E293B`, `#334155`, `#F8FAFC`)
  con acento aclarado (`#60A5FA`/`#BFDBFE`/`#172554`). El rojo/amarillo/azul/blanco NFPA queda
  reservado al indicador de riesgo. No se usaron los clichés de crema/terracota, negro con
  acento ácido ni tarjetas con sombra decorativa genérica.
- **Tipografía y jerarquía:** una sola familia de interfaz con escala clara (h1 22 px/700,
  etiquetas 14 px/600, cuerpo de tabla 13 px, cabeceras 12 px), conteos con números tabulares
  y fórmula en monoespaciada. Sin mayúsculas decorativas ni «eyebrows».
- **Estructura:** sidebar con identidad UCV/Facultad, título, navegación y pie con selector +
  subtítulo; contenido con KPIs, búsqueda, filtros y tabla; ficha modal con rejilla de bloques
  y drawer móvil sin selector duplicado. La placa clara en oscuro resuelve la visibilidad de
  los logos sin recolorearlos.
- **Contenido y voz:** español consistente, acciones con verbos claros («Reintentar», «Limpiar
  filtros», «Cerrar», «Menú»), estados vacíos que explican el resultado sin jerga técnica.
- **Movimiento y restricción:** sin animaciones decorativas; solo transiciones breves de
  hover/foco y comportamiento nativo de Radix; un único acento azul para estado activo y
  acciones; se corrigieron el envoltorio del selector y el contraste del fallback en oscuro.
- **Accesibilidad:** foco visible en ambos modos, `aria-*`, roving tabindex, teclado, objetivos
  táctiles ≥44×44 px, contraste AA medido y sin scroll horizontal a 375 px.

## Hallazgos detectados y correcciones aplicadas

1. **Contraste del fallback de logos en oscuro (E-TEMA-08, RF-23):** el texto de respaldo
   dentro de `.placa-logos` usaba `texto_principal` (claro en oscuro) sobre la placa clara
   (`#F8FAFC`), con ratio **1.00**. Se añadió en `inventario_ibe/components/layout.py`:
   `html.dark .placa-logos [data-marca-fallback] { color: var(--tema-fondo-pagina, #0F172A); }`.
   Revalidado en navegador: **17.06** en oscuro y **17.74** en claro.
2. **Borde de las opciones del selector (E-TEMA-03, RNF-2):** la regla CSS
   `.rx-selector-tema-opcion { border: 1px solid; }` se aplicaba después de `border-color` y lo
   sobrescribía con `currentColor`: el borde activo salía del color del texto
   (`#1E3A8A`/`#BFDBFE`) en vez de `acento` (`#1D4ED8`/`#60A5FA`) y el inactivo del texto
   principal en vez de `borde_fuerte`. Se eliminó el shorthand `border` de la regla CSS de
   `inventario_ibe/components/selector_tema.py`; revalidado: activo
   `rgb(29,78,216)`/`rgb(96,165,250)` e inactivo `rgb(107,114,128)`/`rgb(148,163,184)`.
3. **Salto de línea en «Sistema» dentro del selector completo (E-TEMA-01/03):** la marca `✓`
   ocupaba ancho en el flujo flex y el texto con `overflow-wrap: anywhere` partía «Sistema» en
   dos líneas («Sistem a») en el ancho de sidebar. Se pasó la marca a posición absoluta
   (esquina superior derecha) y se añadió `white-space: nowrap` al texto; revalidado en captura
   de escritorio claro/oscuro.
4. **Clase inválida residual al sanear `localStorage["theme"]` (E-TEMA-04 / RF-8):** la
   precarga de Reflex añadía la clase cruda (`purple` o `LIGHT`) a `<html>` antes de nuestro
   script; el script inicial saneaba el almacenamiento y añadía `light`/`dark`, pero la clase
   inválida quedaba en el DOM (`purple light` / `LIGHT light`). Se actualizó
   `inventario_ibe/tema.py::script_tema_inicial()` para retirar la clase inválida previa si es
   un token válido (con `try/catch`) y se añadió la prueba
   `tests/test_tema.py::test_script_tema_inicial_retira_clase_invalida_dejada_por_precarga`.
   Revalidado en navegador: con `"purple"` y `"LIGHT"`, `html` queda solo con `light` (o
   `dark`), selector «Sistema», almacenamiento `"system"` y 0 errores de consola.
5. **Fallo solo de escritura de `localStorage` y `console.error` del proveedor (E-TEMA-04 /
   RF-9 / RNF-4, corrección de revisión):** si la lectura de `localStorage` funciona pero
   `setItem` lanza (cuota/almacenamiento restringido) y el valor guardado es inválido, el
   proveedor React de Reflex leía el valor inválido y emitía
   `console.error("Invalid color mode \"purple\"…")`; además el `setItem` del efecto del
   proveedor no estaba protegido. Se amplió `inventario_ibe/tema.py::script_tema_inicial()`
   para envolver de forma idempotente `Storage.prototype.setItem` (marca `__temaSeguro`,
   `try/catch`, delega en el original si funciona) y, tras leer/sanear el valor inicial,
   envolver `Storage.prototype.getItem` para enmascarar a `"system"` cualquier lectura inválida
   de `"theme"` (evita el `console.error` del proveedor aunque fallase la escritura de saneo).
   Se añadieron pruebas puras en `tests/test_tema.py`
   (`test_script_tema_inicial_protege_escritura_de_localstorage`,
   `test_script_tema_inicial_enmascara_lectura_invalida_ante_fallo_escritura`) y se revalidó
   en Chrome/CDP: fallo solo de escritura con `"purple"`, ausente y `"dark"` válido, más
   almacenamiento bloqueado total, con 0 errores de consola/excepciones/red en todos los casos.

## Limitaciones honestas

- El MCP `chrome-devtools` no está operativo en este entorno; la validación se hizo con Chrome
  real vía CDP como en la spec 002, no con herramientas MCP de OpenCode.
- La vista móvil se emuló con viewport CSS 375×812 (`mobile=false`), sin dispositivo físico ni
  gestos táctiles; las áreas táctiles se midieron por geometría y las interacciones con eventos
  de puntero/teclado reales del navegador.
- Los estados de inventario vacío y fallo de lectura no se forzaron sobre la BD real en T9
  (habría requerido una BD vacía/fallida o tocar `db.py`/`rxconfig.py`, fuera de alcance); sí
  se verificó en vivo el estado «sin resultados» de filtros con sus tokens de `estado_vacio_*`.
  Esos dos estados se validaron después, sin tocar la BD real ni el código, en una copia
  aislada y en navegador real; ver `E-TEMA-11` y el «Cierre de observaciones». El estado de
  carga es transitorio y no se capturó; su tokenización está cubierta por el código y las
  pruebas de tokens.
- El fallback de logos se comprobó simulando el fallo en el DOM (imagen oculta y span visible)
  en ambos modos; los assets reales responden 200 y no se retiraron.
- La medición se hizo en WSL2 + Chrome headless sobre el build de producción local (puerto
  3010), no en la Raspberry Pi 4 física; los resultados de persistencia y rendimiento
  (`E-TEMA-04/05/10`) son de ese entorno. El usuario aceptó documentadamente esta limitación
  el 2026-12-31 (observación 2 cerrada como aceptación; ver «Cierre de observaciones»).
- La persistencia entre sesiones se comprobó cerrando la pestaña y abriendo una nueva pestaña
  con el mismo perfil de Chrome (`localStorage` persiste por perfil); no se reinició el proceso
  completo del navegador. Los valores inválidos y el almacenamiento bloqueado se probaron con
  inyección CDP (`Page.addScriptToEvaluateOnNewDocument`) antes de los scripts de la página.
- La BD real no se modificó; la comprobación de «sin escrituras SQL» se basa en la lectura en
  solo lectura, la ausencia de peticiones/WS al cambiar de tema y los hashes/tamaños idénticos
  de `data/inventario.db` y del Excel antes y después.
- `data/inventario.db` se leyó en solo lectura; no se ejecutaron escrituras ni se modificaron
  `assets/` o el Excel original. No se detuvo el `uv run reflex run` de desarrollo preexistente
  en 3000/8000; solo se detuvieron el servidor de producción de esta tarea y Chrome.

## Capturas guardadas

- `capturas/E-TEMA-01-escritorio-claro.png`, `E-TEMA-01-escritorio-oscuro.png`
- `capturas/E-TEMA-01-intermedio-claro.png`, `E-TEMA-01-intermedio-oscuro.png`
- `capturas/E-TEMA-01-sidebar-scroll.png`
- `capturas/E-TEMA-02-movil-claro.png`, `E-TEMA-02-movil-oscuro.png`
- `capturas/E-TEMA-03-selector-foco.png`
- `capturas/E-TEMA-06-drawer-claro.png`, `E-TEMA-06-drawer-oscuro.png`
- `capturas/E-TEMA-06-portal-claro.png`, `E-TEMA-06-portal-oscuro.png`
- `capturas/E-TEMA-06-modal-claro.png`, `E-TEMA-06-modal-oscuro.png`, `E-TEMA-06-modal-sistema-claro.png`
- `capturas/E-TEMA-06-sin-resultados-claro.png`, `E-TEMA-06-sin-resultados-oscuro.png`
- `capturas/E-TEMA-08-fallback-claro.png`, `E-TEMA-08-fallback-oscuro.png`
- `capturas/E-TEMA-09-movil-modal-oscuro.png`
- `capturas/E-TEMA-04-primer-acceso-sistema-claro.png`, `E-TEMA-04-primer-acceso-sistema-oscuro.png`
- `capturas/E-TEMA-04-claro-persistente.png`, `E-TEMA-04-nueva-pestana-claro.png`,
  `E-TEMA-04-oscuro-persistente.png`, `E-TEMA-04-invalido-saneado.png`,
  `E-TEMA-04-recarga-oscuro.png`
- `capturas/E-TEMA-04-storage-bloqueado.png`, `E-TEMA-04-storage-bloqueado-cambio.png`,
  `E-TEMA-04-storage-bloqueado-recarga.png`
- `capturas/E-TEMA-05-modal-sistema-claro.png`, `E-TEMA-05-modal-sistema-oscuro.png`
- `capturas/E-TEMA-05-drawer-sistema-claro.png`, `E-TEMA-05-drawer-sistema-oscuro.png`
- `capturas/E-TEMA-04-fallo-escritura-invalido.png`, `E-TEMA-04-fallo-escritura-cambio.png`
- `capturas/E-TEMA-05-portal-sistema-oscuro.png`, `E-TEMA-05-portal-sistema-claro.png`
- `capturas/E-TEMA-06-modal-movil-claro.png`
- `capturas/E-TEMA-11-vacio-reactivos-escritorio-claro.png`,
  `capturas/E-TEMA-11-vacio-reactivos-escritorio-oscuro.png`,
  `capturas/E-TEMA-11-vacio-biblioteca-escritorio-claro.png`,
  `capturas/E-TEMA-11-vacio-biblioteca-escritorio-oscuro.png`,
  `capturas/E-TEMA-11-vacio-reactivos-movil-claro.png`,
  `capturas/E-TEMA-11-vacio-reactivos-movil-oscuro.png`,
  `capturas/E-TEMA-11-vacio-biblioteca-movil-claro.png`,
  `capturas/E-TEMA-11-vacio-biblioteca-movil-oscuro.png`
- `capturas/E-TEMA-11-fallo-reactivos-escritorio-claro.png`,
  `capturas/E-TEMA-11-fallo-reactivos-escritorio-oscuro.png`,
  `capturas/E-TEMA-11-fallo-biblioteca-escritorio-claro.png`,
  `capturas/E-TEMA-11-fallo-biblioteca-escritorio-oscuro.png`,
  `capturas/E-TEMA-11-fallo-reactivos-movil-claro.png`,
  `capturas/E-TEMA-11-fallo-reactivos-movil-oscuro.png`,
  `capturas/E-TEMA-11-fallo-biblioteca-movil-claro.png`,
  `capturas/E-TEMA-11-fallo-biblioteca-movil-oscuro.png`

## Cierre T10 — Trazabilidad y verificación final

Fecha: 2026-12-29.

- **Trazabilidad:** `tests/test_trazabilidad_003.py` (pytest puro, sin importar `reflex` ni
  código de la aplicación) verifica:
  - la matriz completa `RF-1`…`RF-24` y `RNF-1`…`RNF-11` de `spec.md` sin faltantes ni
    sobrantes y sin requisitos sin prueba ni evidencia;
  - que cada archivo y función de test referenciados existen en `tests/` (comprobación AST);
  - que todas las claves `E-TEMA-*` usadas están documentadas como sección `### E-TEMA-*` y
    que existen las secciones `E-TEMA-01`…`E-TEMA-10` en este documento;
  - que el propio test no importa `reflex` ni módulos de la aplicación.
- **Pruebas:** `uv run pytest -q`:

  ```
  590 passed in 3.73s
  ```

  (583 pruebas previas a T10 + 5 de `tests/test_trazabilidad_003.py` + 2 nuevas de
  `tests/test_tema.py` para las correcciones de revisión.)
- **Compilación:** `uv run reflex compile`:

  ```
  Success: App compiled successfully in 0.356 seconds.
  ```
- **Integridad y alcance:** `git diff --quiet` sin diferencias en los archivos versionados
  prohibidos `inventario_ibe/models.py`, `inventario_ibe/db.py`, `rxconfig.py`,
  `pyproject.toml`, `scripts/seed_excel.py` (exit 0). **`git diff --quiet` no cubre archivos
  untracked:** `inventario_ibe/estado.py` y `assets/` son untracked en este repositorio y se
  comprobaron por revisión de contenido/hashes —sin cambios—, no por diff; `data/` y el Excel
  se comprobaron por hashes/tamaño. `pyproject.toml`/`uv.lock` sin cambios (sin dependencias
  nuevas); `estado.py` sin cambios. La base real sigue en solo lectura (493 reactivos y 79
  bibliográficos); el Excel original mantiene su SHA-256
  `1618286eff75a6b585524dc86a038c9cb01d154900317fa912dca78cf8f12c39`; los assets de logos no
  se modificaron.
- **Evidencia:** las secciones `E-TEMA-01`…`E-TEMA-10` están completas en este documento y
  las 39 capturas están en `specs/003-modo-claro-oscuro/capturas/`. La corrección de revisión
  de fallo solo de escritura de `localStorage` quedó verificada en `E-TEMA-04` con capturas
  `E-TEMA-04-fallo-escritura-invalido.png` y `E-TEMA-04-fallo-escritura-cambio.png`, además de
  la revalidación de almacenamiento bloqueado total y de las pruebas puras de `tests/test_tema.py`.
- **Limitaciones honestas:** el MCP `chrome-devtools` no está operativo en este entorno; la
  validación se hizo con Chrome real vía CDP (headless en Windows), no con el MCP. El viewport
  móvil se emuló (`mobile=false`, sin gestos táctiles ni dispositivo físico). La persistencia
  entre sesiones se comprobó abriendo una nueva pestaña/sesión en el mismo perfil de Chrome,
  sin reiniciar el proceso completo del navegador. Las mediciones de rendimiento son del
  entorno local WSL2 + Chrome headless (build de producción), no de una Raspberry Pi 4 física.
  Los estados de inventario vacío y fallo de lectura de BD no se forzaron sobre la BD real en
  T9 (se cerraron después en `E-TEMA-11`); el estado «sin resultados» sí se verificó en
  navegador. No se ejecutaron escrituras en SQLite ni se tocaron `data/inventario.db` o el
  Excel original.

## Cierre de observaciones (2026-12-31)

- **Observación 1 — inventario vacío y fallo de lectura de BD: CERRADA.** Validados en
  navegador real con Chrome 159 headless vía CDP sobre una copia aislada del proyecto con BD
  vacía y BD corrupta, sin tocar la BD real, el Excel ni el código del repositorio. Resultados
  en `E-TEMA-11`; 16 capturas nuevas (`capturas/E-TEMA-11-*.png`), 2 secciones, 2 modos y
  2 viewports. Mensajes de estado vacío (`role="status"`) y de error con «Reintentar»
  (`role="alert"`), colores tokenizados y contraste AA medido (16.98/16.33 en vacío;
  9.16/13.22 en error), contadores `0` en vacío y `—` en error, cambio de tema funcional,
  0 errores de consola/excepciones/warnings y 0 respuestas 4xx/5xx. Total de capturas de la
  spec: 55 (39 previas + 16 nuevas).
- **Observación 2 — medición de rendimiento en Raspberry Pi 4 física: CERRADA COMO ACEPTACIÓN
  DOCUMENTADA DEL USUARIO.** El usuario aceptó el 2026-12-31 que las mediciones de
  persistencia y rendimiento (`E-TEMA-04/05/10`) procedan de WSL2 + Chrome headless sobre el
  build de producción y no de la Pi 4 física; no se añade medición en hardware.
- **Verificación:** `uv run pytest -q` sigue en verde (590 passed) y el cambio de esta
  observación es exclusivamente documental y de capturas; `data/inventario.db` conserva
  SHA-256 `f4aa23a67f90ea546b0c8a7e8b30a62bcf81f6dae7ff0bd48e1ef9612b4253e9` (73 728 bytes) y
  el Excel `1618286eff75a6b585524dc86a038c9cb01d154900317fa912dca78cf8f12c39` (52 670 bytes).
- **Limitaciones restantes (no bloqueantes, documentadas):** MCP `chrome-devtools` no
  operativo (se usó Chrome real vía CDP), móvil emulado sin dispositivo físico/gestos
  táctiles, persistencia entre pestañas sin reinicio completo del navegador, estado de carga
  transitorio no capturado y fallback de logos simulado en el DOM.
- **Estado de la spec 003:** cerrada sin observaciones pendientes.
