# Validación de interfaz con Chrome DevTools — Spec 006 (T10)

Fecha: 2026-12-31 (vuelta 2 de correcciones de revisión)
Alcance: RF-1 a RF-31; RNF-1 a RNF-10; criterios de finalización 1 a 11.
Claves cubiertas: `E-REF-01` a `E-REF-14`.
Capturas: `specs/006-refinamiento-visual/capturas/` — **52 PNG** con prefijo `E-REF-*`.

## Entorno, build y método

- **Copia aislada:** proyecto copiado en `/tmp/opencode/spec006.UXQc/app`, con el `.venv` del proyecto invocado desde la copia y la BD copiada byte a byte desde `data/inventario.db`. Sobre la copia se ejecutó `db.migrar_esquema()` y se ajustó `stock_minimo = 10` en el reactivo de prueba «Ácido clorhidrico» (id 482) para verificar la insignia «Stock bajo»; los responsables «Ana Pérez», «Beto» y «Carla» se dieron de alta mediante la propia UI. Nada de esto tocó la BD real.
- **Aplicación:** `reflex run --env prod --frontend-port 3030 --backend-port 3030 --single-port` desde la copia aislada; el build de producción compila y sirve la app.
- **Navegador y CDP:** el MCP `chrome-devtools` no es operativo en este entorno (`Target closed`). Se usó **Google Chrome 159.0.8154.113** en Windows, `--headless=new --remote-debugging-port=9222` con perfil temporal `C:\Windows\Temp\spec006-chrome`, controlado por CDP desde **Node v24.15.0 de Windows** (`Runtime.evaluate`, `Page.captureScreenshot`, `Page.reload`, `Emulation.setDeviceMetricsOverride`, `Emulation.setEmulatedMedia`, `Input.dispatchKeyEvent`, eventos `Runtime.consoleAPICalled`/`Runtime.exceptionThrown`/`Log.entryAdded`/`Network.responseReceived`).
- **Viewports:** escritorio **1280×800** y móvil **375×812**, `deviceScaleFactor=1`, `mobile=false` (viewport emulado, sin táctil ni dispositivo físico).
- **Modos:** claro y oscuro reales mediante el botón sol/luna (`html.light`/`html.dark`), además de emulación de `prefers-color-scheme` y `prefers-reduced-motion`.
- **Datos de prueba en la copia:** reactivo «Ácido clorhidrico» con etiqueta `M23` (completo, fórmula `HCl`, NFPA 3/0/1, específico `Corrosivo`, stock bajo), «Agar de soya» (sin datos NFPA), material «Physical Biochemistry» (código `FB-02`).
- **Limitaciones declaradas:** (1) el MCP `chrome-devtools` no está operativo; se usó Chrome real vía CDP; (2) el viewport móvil es emulación `mobile=false`, sin dispositivo táctil real; (3) las mediciones se hicieron en WSL2 + Chrome Windows headless, **no** en la Raspberry Pi 4 física; (4) la revisión es por mediciones DOM/CSS y capturas, no una inspección píxel a píxel por una persona; (5) la auditoría tipográfica excluye el badge «Built with Reflex» inyectado por el framework (no es UI de la aplicación) al comprobar que no hay pesos 600 fuera de 22/20 px en el texto de la app.

## Registro transversal: los cuatro ceros

- **0 errores de consola/excepciones/log/red:** `Runtime.consoleAPICalled` error = **0**; `Runtime.exceptionThrown` = **0**; `Log.entryAdded` nivel error = **0**; `Network.responseReceived` 4xx/5xx = **0** durante todos los flujos validados.
- **0 desplazamiento horizontal de página:** `document.documentElement.scrollWidth <= window.innerWidth` en todas las vistas y estados medidos: escritorio Reactivos/Biblioteca `1265/1280` (barra de scroll vertical), Historial `1280/1280`, ficha de Biblioteca `1280/1280`; móvil vistas normales `360/375`, con cajón/popover/ficha abiertos `375/375`.
- **0 desbordes de popover:** escritorio `left=16, right=304` dentro de 1280; móvil `left=12, right=276` dentro del cajón (`left=0, right=288`) y del viewport de 375.
- **0 recargas al cambiar de tema:** marcador JS `window.__sinRecarga = 12345` conservado tras alternar claro→oscuro.

## Defectos corregidos en esta pasada de revisión

1. **Monoespaciada (RF-6):** valores literales de `Fórmula`, `Etiqueta` y `Código` en `JetBrains Mono` en tabla, ficha y resumen; las cabeceras `th` ya no heredan mono y permanecen en Inter. `formato.ETIQUETAS_VALOR_MONO`/`es_valor_mono()` documentan las etiquetas mono.
2. **NFPA en la ficha (RF-26/RF-27):** la ficha muestra el mismo indicador de 4 bloques 20×20/radio 4/gap 2/texto 12 px mono 400 que la tabla, con tooltip/aria «·» y truncado a 2 caracteres; la fila «NFPA 704» de la sección «Seguridad NFPA 704» se renderiza con `nfpa_badge` y el estado expone `ficha_nfpa_*`.
3. **Títulos de diálogo y nombre del resumen (RF-5):** `letter-spacing: -0.02em` añadido a título de ficha, confirmación, formulario de creación/edición, importación y nombre del resumen rápido.
4. **Etiquetas de campo (RF-5):** filtros, formulario, descuento y selector extensible a 12 px / 500 / `texto_secundario`.
5. **Peso 600 (RF-5/005-RF-12):** reservado a 22 px (títulos) y 20 px (contadores KPI); opción activa del popover a 500; corregidos contador de navegación, título de app, botón confirmar y rótulo de importación. Prueba estática añadida en `tests/test_tipografia_ritmo.py`.
6. **Pie del cajón móvil (RF-16/RF-21):** el cajón ocupa 100 % de altura y el pie (chip + botón + subtítulo) queda al borde inferior con `margin-top: auto` y scroll interno.
7. **Esqueleto móvil (RNF-4/T6):** controles 44 px en ≤768 px, interruptores apilados y KPI móvil de 56 px; no-salto medido con diferencia 0 en escritorio/móvil y claro/oscuro.
8. **Una sola instancia de popover (RF-19/RF-20):** estado `popover_responsable_instancia` (`sidebar`/`drawer`) y ancho de ventana en estado (`rx.window_event_listener`); solo la instancia dueña abre su popover. En móvil el ancho del popover se ajusta al cajón (264 px) y `dismissible` del cajón se desactiva mientras el popover está abierto para que Escape cierre solo el popover y devuelva el foco al chip. Con «Sin responsable» y cajón cerrado, «Nuevo» abre el cajón y muestra el aviso dentro del popover del chip visible.
9. **Avatar neutro (RF-2/RF-8):** avatar con `superficie_hover` y `texto_secundario` (sin variantes de acento decorativas); la opción activa del popover conserva su fondo `acento_suave`/texto `acento_fuerte` mediante regla `[aria-selected="true"]`.
10. **Opcionales:** padding del popover unificado a 16 px (plan y código); docstrings de tema y layout actualizados a preferencia binaria; reservas de color de componentes/páginas alineadas con la paleta nueva; `aria-describedby` del alta asociado solo cuando hay error.
11. **Diálogos anidados al bloquear desde la ficha (vuelta 2):** si hay ficha o formulario modal abierto y falta responsable, `exigir_responsable_activo()` no abre el cajón ni el popover; muestra el aviso `role="alert"` enfocable dentro de la ficha (`#ficha-aviso-responsable`) y mantiene el modal activo. Desde la vista principal se conserva el flujo de cajón/popover.

## Evidencias por clave

### E-REF-01 — Build, cuatro ceros y vistas base (escritorio y móvil, claro/oscuro)

- 12 capturas de vistas base (`E-REF-01-*`): Reactivos, Biblioteca e Historial en escritorio 1280×800 y móvil 375×812, claro y oscuro.
- `scrollWidth/innerWidth`: escritorio Reactivos/Biblioteca `1265/1280`, Historial `1280/1280`; móvil vistas normales `360/375`; con overlays `375/375`.
- Estructura responsive medida: escritorio `sidebar=flex`, `topbar=none`; móvil `sidebar=none`, `topbar=flex`. En móvil con cajón cerrado hay **0** botones de tema visibles; con el cajón abierto exactamente **1** (`#boton-tema-drawer`, 44×44).

### E-REF-02 — Contraste AA en ambos modos

Medido en navegador resolviendo variables CSS reales de `:root` y `html.dark` y aplicando WCAG 2.1 a **49 pares por modo** (todos en verde; texto mínimo 4,5:1 y componentes/divisores mínimo 3:1):

- **Claro:** peor texto `texto_atenuado/superficie_hover = 4,69:1`; peor componente `borde/fondo_pagina = 3,19:1`. Ejemplos: principal/fondo 16,30; atenuado/fondo 5,28; atenuado/superficie 5,53; texto_sobre_acento/acento 8,39; acento_fuerte/acento_suave 6,97; borde/superficie 3,35; nfpa_ausente_texto/fondo 8,40.
- **Oscuro:** peor texto `texto_sobre_acento/acento = 4,50:1`; peor componente `nfpa_especifico_borde/superficie = 3,03:1`. Ejemplos: principal/fondo 17,06; atenuado/fondo 7,91; atenuado/superficie 6,49; acento_fuerte/acento_suave 6,25; borde/superficie 4,22; nfpa_ausente_texto/fondo 9,37.
- Acento institucional `#1D4E89`; en claro `acento #1D4E89`/`acento_suave #DDE4ED`; en oscuro `acento #7795B8`/`acento_suave #12161C`. La matriz de contraste vive también en `tests/test_tema_contraste.py`.

### E-REF-03 — Escala tipográfica, mono real, etiquetas, títulos y ritmo de 4 px

Estilos computados en escritorio claro (y comprobaciones equivalentes en móvil/diálogo):

| Elemento | Medición |
|---|---|
| `h1` de vista | `22px` / `600` / `letter-spacing: -0.44px` / Inter |
| contador KPI | `20px` / `600` / `tabular-nums` / Inter |
| celda principal / resto | `14px` / `500` / Inter (celdas de fórmula/código/etiqueta en mono) |
| cabecera `th` | `12px` / `500` / Inter (incluida `Fórmula` y `Código`) |
| etiqueta de campo | `12px` / `500` / `rgb(71, 85, 105)` = `texto_secundario` (filtros, formulario, descuento y selector extensible) |

- **Tamaños distintos en todo el texto visible:** `{12px, 14px, 20px, 22px}` (25 nodos a 12, 135 a 14, 4 a 20, 1 a 22). **Pesos 600 fuera de 22/20 px en la app: 0** (se excluye el badge del framework «Built with Reflex», ajeno a la UI).
- **Títulos de diálogo y resumen:** ficha (`#ficha-titulo`), diálogo «Nuevo reactivo», diálogo «Importar .xlsx» y nombre del resumen (`Nombre`/`Título`) miden `22px` / `600` / `-0.44px`; el nombre del resumen del reactivo mide `-0.44px`.
- **Monoespaciada solo en valores literales de máquina:**
  - Tabla Reactivos: `th` «Fórmula» = Inter; celda `HCl` = `"JetBrains Mono", …` a 14 px; etiqueta `M23` = JetBrains Mono a 12 px; nombre y zona = Inter.
  - Tabla Biblioteca: `th` «Código» = Inter; celda `DL-06` = JetBrains Mono a 14 px.
  - Ficha Reactivos: valor `Fórmula` (`HCl`) y `Etiqueta` (`M23`) = JetBrains Mono; `Nombre` y resto = Inter; `dt` de etiquetas = Inter 12/500/secundario.
  - Ficha Biblioteca: bloque `Código` (`FB-02`) = JetBrains Mono; resumen `Título` Inter 22/600/-0.44 y `Autor` Inter 14/500.
  - Resumen rápido: `Fórmula` en JetBrains Mono; `Nombre` en Inter 22/600/-0.44.
- **Ritmo de 4 px muestreado (todos múltiplos de 4):** sidebar pie `padding 12px 16px 16px`, `gap 12`; tarjeta KPI `padding 12`, `gap 8`; fila KPI `gap 12`; filtros `gap 12`, `margin 12px 0`, `padding 0`; panel tabla `padding 12`; celdas `padding 8px 12px`; ficha diálogo `padding 24`, resumen `padding-bottom 12`/`gap 12`, cuadrícula `column-gap 24`/`row-gap 8`, bloques `padding 8px 0`/`gap 8`; popover `padding 16`; alta `gap 8`.
- Capturas: `E-REF-03-tipografia-escritorio.png`, `E-REF-03-mono-tabla-escritorio.png`, `E-REF-03-mono-ficha-escritorio.png`, `E-REF-03-dialogo-nuevo-escritorio.png`.

### E-REF-04 — Controles hermanos 36/6 px, móvil 44 px y filtros sin caja

- **Escritorio 1280:** botones «Nuevo», «Importar .xlsx» y «Exportar .xlsx»: altura **36 px**, radio **6 px**, misma `top = 54,39 px`. Selector de ubicación 36 px radio 6. Raíz visible del buscador `.filtro-busqueda` 36 px radio 6 (el `<input>` interno de Radix mide 32 px/radio 3 dentro de la raíz). Botón primario con acento; secundarios con borde neutro.
- **Móvil 375:** «Nuevo», «Importar .xlsx», «Exportar .xlsx», raíz del buscador y selector: **44 px** de altura, radio 6 px (el `<input>` interno 44 px).
- **Filtros sin panel:** el grupo `[aria-label^="Filtros de"]` mide `border: 0px`, `background: rgba(0,0,0,0)`, `box-shadow: none`, `padding: 0`, `gap: 12px`; el panel de tabla (`padding 12`, borde 1 px, radio 6) se conserva.
- Capturas: `E-REF-04-controles-filtros-escritorio.png`, `E-REF-04-controles-movil-44px.png`.

### E-REF-05 — Logos 48 px, escala móvil, pie chip + botón y botón único

- **Escritorio:** dos logos visibles en cabecera del sidebar de **48×48 px**, `object-fit: contain`, contenedor `background-color: rgba(0,0,0,0)`; fila `.layout-pie-fila` en `display: flex`, `flex-direction: row`, `gap: 8px`, altura 36 px.
- **Móvil:** logos de cabecera escalados a **32 px de alto** (`32,19×32` y `17,91×32`) con `object-fit: contain`, dentro de la barra superior; logos del cajón a 32 px de alto.
- **Instancia de tema:** escritorio **1** visible (sidebar, 36×36); móvil **0** con cajón cerrado y **1** con cajón abierto (`#boton-tema-drawer`, 44×44).
- Capturas: `E-REF-05-logos-escritorio-48px.png`, `E-REF-05-logos-movil-32px.png`, `E-REF-07-drawer-*`.

### E-REF-06 — Chip de perfil y popover del responsable (escritorio)

- **Chip:** `<button>` nativo, `aria-label="Responsable activo: Sin responsable"`, `aria-expanded` `false`→`true`, altura 36 px, radio 6 px; avatar con fondo neutro `rgb(226,232,240)` (`superficie_hover`) y texto `rgb(71,85,105)` (`texto_secundario`) —sin variantes de acento—.
- **Apertura:** 1 solo `.perfil-responsable-popover`; contenido `top=590, bottom=713` sobre chip `top=721, bottom=757` (arriba), `left=16`, ancho 288, `padding: 16px`; `document.activeElement` sigue siendo el chip; `scrollWidth 1265 <= 1280`.
- **Error de alta vacía:** popover abierto con `role="alert"` = «El nombre del responsable no puede estar vacío.», foco en el campo (`focusInput=true`), `aria-describedby="responsable-sidebar-error"`, chip sin cambios.
- **Alta válida:** alta de «Ana Pérez» cierra el popover, chip `Ana Pérez`, `aria-label="Responsable activo: Ana Pérez"`, `localStorage responsable_activo = Ana Pérez`.
- **Lista y opción activa:** con «Beto» activo, opción activa con `aria-selected="true"`, check visible, peso **500**, fondo `rgb(221,228,237)` = `acento_suave` y texto `rgb(28,74,130)` = `acento_fuerte` (medidos y coincidentes con los tokens). Al elegir «Ana Pérez» se actualiza el chip, el popover se cierra y el foco vuelve al chip (`activeId=responsable-sidebar-chip`).
- Capturas: `E-REF-06-popover-escritorio-abierto.png`, `E-REF-06-popover-escritorio-error.png`, `E-REF-06-responsable-ana.png`.

### E-REF-07 — Móvil 375: cajón, pie al fondo y una sola instancia de popover

- **Cajón abierto:** contenedor de 288 px de ancho y 812 px de alto; fila chip + botón de tema en `row`, `gap 8`, chip 44 px radio 6, botón 44×44; logos del cajón 32 px; scroll horizontal `375/375`.
- **Pie al fondo:** `.layout-pie-fila` en `top=722, bottom=766`; contenedor del pie (con subtítulo) `bottom=796` a 16 px del borde inferior del cajón (812), subtítulo `bottom=796`; el pie queda al pie del cajón y no a media altura.
- **«Sin responsable» con el cajón cerrado + «Nuevo»:** se abre el cajón y aparece **1** popover (`count=1`), anclado al chip visible `#responsable-drawer-chip` (chip `top=722`), popover `top=433, bottom=714` (por encima), `left=12, right=276, w=264` **dentro** del cajón (`0..288`), cajón abierto, aviso `role=alert` = «Selecciona un responsable para realizar cambios.», foco en el chip, `scroll 375/375`.
- **Alta en el cajón:** alta de «Carla» cierra el popover, chip `Carla`, `localStorage responsable_activo = Carla`, cajón sigue abierto.
- **Popover abierto desde el chip del cajón:** **1** popover, `w=264`, `left=12, right=276` dentro del cajón, `top=427, bottom=714` por encima del chip `top=722`, cajón abierto, `scroll 375/375`, foco en el chip.
- **Escape:** con el popover abierto, Escape cierra solo el popover, el cajón permanece abierto (`drawerOpen=true`) y el foco vuelve al chip (`activeId=responsable-drawer-chip`); un segundo Escape cierra el cajón y devuelve el foco a `boton-menu-drawer`.
- Capturas: `E-REF-07-drawer-movil-claro.png`, `E-REF-07-drawer-movil-oscuro.png`, `E-REF-07-pie-drawer-movil.png`, `E-REF-07-popover-movil-drawer.png`, `E-REF-07-popover-movil-sin-responsable.png`.

### E-REF-08 — Botón de tema sol/luna y transición

- Escritorio claro: botón 36×36 px radio 6, `aria-label` y `title` = «Cambiar a modo oscuro», `data-modo="light"`, `data-icono="moon"`; en oscuro «Cambiar a modo claro», `data-modo="dark"`, `data-icono="sun"`; `html.dark` y `localStorage.theme="dark"` tras clic.
- Animación CSS computada en los iconos: `transition-duration: 0.275s, 0.275s`; `transition-property: transform, opacity` (rotación + escala + fundido sin cambiar el tamaño del botón). Con `prefers-reduced-motion: reduce`: `transition-duration: 0s` y `transition-property: none`. Sin recarga (`__sinRecarga` intacto).
- Móvil: botón del cajón 44×44 con `aria-label` «Cambiar a modo claro» tras pasar a oscuro; capturas `E-REF-08-boton-tema-claro.png`, `E-REF-08-boton-tema-oscuro.png`, `E-REF-07-drawer-movil-oscuro.png`.
- Con ficha abierta, cambiar a oscuro mantiene la ficha abierta (`fichaAbierta=true`), `html.dark` y `localStorage.theme="dark"` (RF-25).

### E-REF-09 — Resolución inicial única y migración de «sistema»

Con `prefers-color-scheme` emulado y recargas completas:

- `localStorage["theme"]="system"` + prefers dark → `html.dark`, `window.__modoTema=dark`, `localStorage.theme=dark`.
- `localStorage["theme"]="system"` + prefers light → `html.light`, `window.__modoTema=light`, `localStorage.theme=light`.
- Sin valor guardado + prefers dark → `html.dark`, `window.__modoTema=dark`, `localStorage.theme=dark`.
- Valor inválido `"invalido"` + prefers light → `html.light`, `window.__modoTema=light`, `localStorage.theme=light`.
- Cambio en vivo de la preferencia del SO (light→dark sin recargar): el modo permanece `light` y `localStorage.theme=light`; sin estado «sistema».
- Capturas: `E-REF-09-migracion-system-oscuro.png`, `E-REF-09-migracion-system-claro.png`.

### E-REF-10 — Indicador NFPA 704 uniforme en tabla y ficha

- **Tabla Reactivos** (fila `M23`): 4 bloques de **20×20 px**, radio **4 px**, gap **2 px** (`left` consecutivos separados 22 px = 20+2), texto a **12 px** en `"JetBrains Mono", ui-monospace, …` con peso **400**, valores `3`, `0`, `1`, `Co`; el nivel `0` se renderiza literalmente como `0`; específico visible `Co` (2 caracteres sin elipsis); tooltip y `aria-label`: `Salud: 3 · Inflamabilidad: 0 · Reactividad: 1 · Específico: Corrosivo`.
- **Ficha «Seguridad NFPA 704»** (reactivo `M23`): mismo `nfpa_badge` con 4 bloques 20×20, radio 4, gap 2, texto 12 px JetBrains Mono 400, valores `3`,`0`,`1`,`Co`, idéntico tooltip/aria con «·» y «Específico: Corrosivo»; el bloque de peligro específico completo sigue como campo de la sección.
- **Sin datos NFPA** («Agar de soya»): celda única `—` con `aria-label="NFPA 704 sin datos"`; la ficha no muestra la sección «Seguridad NFPA 704» ni indicador en el resumen.
- Capturas: `E-REF-10-tabla-nfpa-co-escritorio.png`, `E-REF-10-ficha-nfpa-escritorio.png`, `E-REF-10-nfpa-sin-datos.png`.

### E-REF-11 — Ficha de detalle: resumen rápido y cuadrícula de dos columnas

- **Reactivo completo (`M23`):** el diálogo abre con `.ficha-resumen` antes de las secciones; items medidos: Nombre (22 px/600/`-0.44px`), Fórmula (14 px/500 JetBrains Mono), Stock `2.5 g · 1 envase` (14 px/500, `tabular-nums`) con insignia «Stock bajo». Cuadrícula `275.5px 275.5px` (2 columnas), `column-gap 24px`, `row-gap 8px`; secciones con `border: 0px` y fondo transparente; bloques con divisor `1px solid`; etiquetas `dt` 12 px/500/`rgb(71,85,105)`; sin scroll horizontal `1280/1280`. Conserva secciones Identificación, Stock y ubicación, Seguridad NFPA 704 y Observaciones.
- **Modo descuento:** etiqueta «Cantidad a descontar» medida 12 px/500/`rgb(71,85,105)`.
- **Bibliográfico («Physical Biochemistry»):** resumen `Título` (22/600/-0.44) + `Autor` (14/500); una sola sección «Identificación»; bloque `Código` con valor `FB-02` en JetBrains Mono; `grid-cols` de 2 columnas.
- **Sin NFPA («Agar de soya»):** resumen `Nombre` + `Stock`; secciones Identificación y Stock y ubicación; sin sección ni insignia NFPA.
- **Móvil 375:** cuadrícula a **1 columna** (`grid-template-columns: 272.5px`), resumen con Nombre/Fórmula/Stock, NFPA 704 presente en la ficha (bloques `3/0/1/Co`), `scroll 375/375`.
- Capturas: `E-REF-11-ficha-reactivo-completo-escritorio-claro.png`, `E-REF-11-ficha-reactivo-completo-escritorio-oscuro.png`, `E-REF-11-ficha-reactivo-movil-claro.png`, `E-REF-11-ficha-biblioteca-escritorio.png`, `E-REF-11-ficha-sin-nfpa-escritorio.png`.

### E-REF-12 — No-salto del esqueleto, fuentes, suite, integridad y limpieza

- **No-salto del esqueleto:** medido en Chrome 1280×800 y 375×812, claro y oscuro, comparando la posición superior (`top`) del esqueleto frente a la vista real tras la carga. Diferencias en **fila KPI, bloque de filtros, panel y cabecera de tabla: 0 px en los cuatro casos**:

| Caso | KPI (sk→real) | Filtros | Panel | Cabecera |
|---|---|---|---|---|
| 1280 claro | 102,39→102,39 | 162,39→162,39 | 310,39→310,39 | 323,39→323,39 |
| 1280 oscuro | 102,39→102,39 | 162,39→162,39 | 310,39→310,39 | 323,39→323,39 |
| 375 claro | 218,39→218,39 | 354,39→354,39 | 626,39→626,39 | 639,39→639,39 |
| 375 oscuro | 218,39→218,39 | 354,39→354,39 | 626,39→626,39 | 639,39→639,39 |

  El esqueleto móvil aplica `44px` a controles (`esqueleto-control`), apila los dos interruptores en columna (`esqueleto-interruptores`) y reserva 56 px por tarjeta KPI móvil; en escritorio mantiene 36 px/48 px.
- **Fuentes self-hosted (RF-4/RNF-1):** `document.fonts.status = loaded`; `document.fonts.check` verdadero para Inter 12 px, Inter 600 22 px y `"JetBrains Mono"` 12 px; las 4 peticiones `inter-400.woff2`, `inter-500.woff2`, `inter-600.woff2`, `jetbrains-mono-400.woff2` respondieron **200** y figuran como recursos cargados.
- **Suite:** `uv run pytest -q` → **1029 passed** (incluye nuevas pruebas de mono/NFPA en ficha, etiquetas, títulos, peso 600, popover único, avatar neutro, pie del cajón, esqueleto móvil, padding 16 y bloqueo de escritura desde la ficha sin modales anidados).
- **Integridad real (solo lectura):** `data/inventario.db` SHA-256 `f4aa23a67f90ea546b0c8a7e8b30a62bcf81f6dae7ff0bd48e1ef9612b4253e9` (493 reactivos, 79 materiales, conteo verificado en copia aislada; estado final de `data/` sin WAL/SHM, ver «Limpieza»); Excel `data/inventario lab biofisica ibe.xlsx` SHA-256 `1618286eff75a6b585524dc86a038c9cb01d154900317fa912dca78cf8f12c39`; `pyproject.toml` SHA-256 `7e61f1a5b82b8a0aaf8f20801d54d1fb712d432e05702947634cb076da1149c8` sin cambios; sin Docker.
- **Limpieza:** servidor de la copia y Chrome headless detenidos; copia aislada, `data/.dev` y temporales retirados. En la revalidación de cierre se detectaron `data/inventario.db-shm` (32 768 bytes) y `data/inventario.db-wal` (0 bytes) como restos del trabajo previo de validación, no generados por la suite (confirmado por el reviewer en una copia limpia); con autorización expresa y sin procesos usando la BD real se eliminaron ambos archivos. Estado final verificado de `data/`: solo `inventario.db` y `data/inventario lab biofisica ibe.xlsx`, sin `.dev`, WAL/SHM ni temporales; tras `uv run pytest -q` la carpeta permanece sin WAL/SHM. Sin procesos `reflex run`/Chrome residuales ni puertos de validación ocupados.


### E-REF-13 — Bloqueo por falta de responsable con la ficha abierta (escritorio 1280 y móvil 375)

Verificado en la copia aislada, sin responsable activo, abriendo la ficha de un reactivo y pulsando **«Editar»**, **«Descontar consumo»** y **«Eliminar»** en cada viewport. Medidas en `#ficha-aviso-responsable`:

| Viewport | Acción | Modales visibles | Ficha visible | Cajón visible | Popover | Aviso |
|---|---|---:|---|---|---:|---|
| 1280×800 | Editar | 1 | sí | no | 0 | visible, `role="alert"`, `tabIndex=0`, dentro de la ficha, `focused=true` |
| 1280×800 | Descontar consumo | 1 | sí | no | 0 | visible, `role="alert"`, `tabIndex=0`, dentro de la ficha, `focused=true` |
| 1280×800 | Eliminar | 1 | sí | no | 0 | visible, `role="alert"`, `tabIndex=0`, dentro de la ficha, `focused=true` |
| 375×812 | Editar | 1 | sí | no | 0 | visible, `role="alert"`, `tabIndex=0`, dentro de la ficha, `focused=true` |
| 375×812 | Descontar consumo | 1 | sí | no | 0 | visible, `role="alert"`, `tabIndex=0`, dentro de la ficha, `focused=true` |
| 375×812 | Eliminar | 1 | sí | no | 0 | visible, `role="alert"`, `tabIndex=0`, dentro de la ficha, `focused=true` |

- Literal único del aviso en los seis casos: `Selecciona un responsable para realizar cambios.` (el de `MENSAJE_SELECCIONAR_RESPONSABLE`), con `alertas` de la página conteniendo exactamente ese mensaje.
- En los seis casos: `ficha_abierta`/DOM ficha visible y cajón no visible no son simultáneos (`fichaYDrawer=false`), `modalesVisibles=1`, `popoverCount=0`; `scroll` `1280/1280` en escritorio y `375/375` en móvil.
- Tras cerrar la ficha (`ficha-cerrar`): 0 modales visibles, 0 popovers, aviso eliminado, `scroll 1265/1280` (escritorio) y `360/375` (móvil).
- **Flujo principal intacto:** desde la vista principal sin responsable, «Nuevo» abre el popover; en escritorio 1 popover de sidebar y 0 modales (popover no modal); en móvil 1 popover dentro del cajón (`drawerVisible=true`, `modalesVisibles=1`, `fichaVisible=false`, `avisoFicha=false`), con el texto `Selecciona un responsable para realizar cambios.` visible en el popover y `scroll 375/375`.
- 0 errores de consola, 0 excepciones, 0 errores de log y 0 errores de red durante esta pasada.
- Capturas nuevas: `E-REF-13-escritorio-editar-sin-responsable.png`, `E-REF-13-escritorio-descontar-sin-responsable.png`, `E-REF-13-escritorio-eliminar-sin-responsable.png`, `E-REF-13-movil-editar-sin-responsable.png`, `E-REF-13-movil-descontar-sin-responsable.png`, `E-REF-13-movil-eliminar-sin-responsable.png`.


### E-REF-14 — Corrección del campo de alta del responsable (RF-17, posterior a la aprobación)

**Defecto:** al abrir el popover del responsable se veían dos marcos de campo uno dentro de otro (efecto de «dos campos uno encima del otro»). Inspección en Chrome de la copia aislada: `inputCount=1` dentro del popover; el `rx.input` de Radix renderiza un contenedor `DIV.rt-TextFieldRoot.perfil-responsable-entrada` y un `INPUT.rt-TextFieldInput` interno, y la regla CSS `.perfil-responsable-entrada, .perfil-responsable-entrada input` aplicaba `border: 1px solid`, `border-radius: 6px`, `padding: 0 8px` y fondo a **ambos**. Geometría antes (escritorio, claro): raíz de 166,09×36 px y campo interno de 148,09×36 px con borde y fondo propios; en móvil ocurría igual a 44 px (antes: capturas `E-REF-14-antes-popover-escritorio.png` y `E-REF-14-antes-popover-movil.png`).

**Corrección:** el marco, fondo, padding y altura 36/44 px se aplican solo a la raíz `.perfil-responsable-entrada`; el `input` interno queda sin borde, radio, padding ni fondo (`border: 0`, `background-color: transparent`, `padding: 0`, `height: 100%`, `outline: none`) y el foco visible se dibuja con `.perfil-responsable-entrada:focus-within` sobre la raíz. Se conserva un único campo corto + botón «Agregar» secundario en la misma fila, placeholder/`aria-label` en español, error condicional con `aria-describedby` y alturas 36/44 px.

**Verificación Chrome (copia aislada, 1280×800 y 375×812, claro y oscuro):** en los cuatro casos `popoverCount=1` e `inputCount=1`; el campo interno mide `border: 0px none`, `borderRadius: 0px`, `padding: 0px`, `background: rgba(0,0,0,0)`; la raíz mide `border: 1px solid` (`rgb(86,101,122)` claro / `rgb(148,163,184)` oscuro), `borderRadius: 6px`, `padding: 0px 8px`, altura 36 px escritorio / 44 px móvil, fondo `rgb(248,250,252)` claro / `rgb(30,41,59)` oscuro; placeholder `Nombre del responsable`, `aria-label` `Nombre del responsable nuevo`, botón «Agregar» presente, error móvil «Selecciona un responsable para realizar cambios.» cuando aplica. Capturas: `E-REF-14-despues-popover-{escritorio,movil}-{claro,oscuro}.png`. Prueba estática nueva en `tests/test_perfil_responsable.py` (`test_campo_alta_un_solo_marco_y_un_solo_campo`).
