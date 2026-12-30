# Plan — Spec 003: Modo claro y modo oscuro con selector de tema

Spec de referencia: `specs/003-modo-claro-oscuro/spec.md` (aprobada; RF-1 a RF-24,
RNF-1 a RNF-11).

## 1. Resumen y alcance

La spec 003 añade a la interfaz de consulta de la spec 002 un **modo claro**, un **modo
oscuro** y un **modo sistema** con un selector segmentado accesible (`role="radiogroup"` con
tres opciones `role="radio"` en orden Claro, Oscuro, Sistema). El objetivo es que toda la
interfaz —incluidos la ficha modal, el drawer, el desplegable del selector de ubicación y los
estados de carga/error/vacío— use una paleta centralizada de tokens/variables CSS aplicada en
la raíz del documento, que el indicador NFPA conserve sus colores estándar con dato y adapte
solo sus neutros de ausencia, y que la identidad institucional se mantenga (logos sobre placa
clara en oscuro, sin cambios en `branding.py` ni en los assets).

Este plan construye:

1. Un módulo puro `inventario_ibe/tema.py` (sin `rx`) con la lista cerrada de 29 tokens, sus
   valores claro/oscuro, normalización/resolución de preferencia, generación de variables CSS
   para `html`/`:root`, script cliente inicial de tema y utilidades de contraste.
2. Un componente selector de tema reutilizable con versión completa de escritorio y compacta
   de móvil, usando la API real de color mode de Reflex 0.12.0 (verificada en la versión
   instalada) y sin dependencias nuevas.
3. La aplicación global del tema en la raíz del documento y la integración en layout
   (sidebar, barra superior móvil, drawer y placa de logos) y en todas las páginas y
   componentes, incluida la eliminación del forzado a claro del portal del selector de
   ubicación.
4. Pruebas obligatorias con `uv run pytest` para toda la lógica pura nueva y verificación
   visual en modo claro y oscuro en escritorio (≥1280×800) y móvil (375×812) con Chrome real
   vía CDP, documentada en `specs/003-modo-claro-oscuro/validacion-chrome-devtools.md` con
   claves `E-TEMA-01`… `E-TEMA-10` y capturas.

**Fuera de alcance:** todo lo listado en la spec (CRUD/bitácora/`extensible_select`/
import-export de la futura spec 004, autenticación, paletas personalizables, sincronización
entre dispositivos, cambios de identidad o de lógica/datos/esquema). **Archivos prohibidos
en todas las tareas:** `inventario_ibe/models.py`, `inventario_ibe/db.py`,
`inventario_ibe/ingesta/*`, `inventario_ibe/persistencia.py`, `scripts/seed_excel.py`,
`rxconfig.py`, `pyproject.toml`, `assets/`, `data/inventario.db` y el Excel original. Solo
se modifican los archivos permitidos por RNF-8: `inventario_ibe/inventario_ibe.py`, nuevos
módulos de tema en `inventario_ibe/`, `inventario_ibe/components/*.py`,
`inventario_ibe/paginas/*.py`, `inventario_ibe/estado.py` (solo si hiciera falta integrar
estado UI de tema; no se prevé cambio), `tests/`, `specs/003-modo-claro-oscuro/` y
`MEMORY.md`.

**Fecha (`hoy`):** ninguna regla de esta spec depende de la fecha; las funciones puras no
reciben `hoy`. Si durante la implementación apareciera una regla temporal, se le pasaría
`hoy: date` como parámetro explícito.

## 2. Arquitectura de archivos y módulos

| Archivo / módulo | Responsabilidad | RF/RNF principales | Tarea |
|---|---|---|---|
| `inventario_ibe/tema.py` (nuevo) | Módulo puro **sin `rx`**: estados de tema y etiquetas, lista cerrada de 29 tokens con valores claro/oscuro, colores NFPA fijos, `normalizar_preferencia`, `resolver_modo`, `tokens_de`, `variables_css`, `script_tema_inicial`, `var_css`, `razon_contraste`/`cumple_contraste`. Sin BD ni archivos. | RF-2, RF-3, RF-7 a RF-10, RF-21, RF-24; RNF-2, RNF-6, RNF-9 | T1 |
| `tests/test_tema.py` (nuevo) | Pruebas puras de normalización/validación de preferencia, resolución de modo (incluido `system` sin detección → claro), tokens por modo, presencia de los 29 tokens en `variables_css()` y en `:root`/`html.dark`, y contenido mínimo del script inicial. No importa `reflex`. | RF-2, RF-3, RF-5, RF-7 a RF-10, RF-21; RNF-9 | T1 |
| `tests/test_tema_contraste.py` (nuevo) | Pruebas puras de contraste WCAG: matriz completa de RNF-2 en claro y oscuro, NFPA fijo (texto sobre azul/rojo/amarillo/blanco y bordes frente a superficies) y neutros NFPA de ausencia. Falla si algún par queda por debajo del umbral. | RF-23, RF-24; RNF-2, RNF-9 | T1 |
| `inventario_ibe/components/selector_tema.py` (nuevo) | Componente selector de tema `role="radiogroup"`/`role="radio"` con versión completa (escritorio) y compacta (móvil), `aria-checked`, roving tabindex, flechas, Enter/Espacio nativos, foco visible, marca visual de activo (además de borde/fondo), iconos `aria-hidden` + `title`, estado/aria-live del modo efectivo en «Sistema». Sincroniza con el modo de color de Reflex mediante la API verificada en la versión instalada. | RF-1, RF-6, RF-14 a RF-18; RNF-4, RNF-5 | T2 |
| `inventario_ibe/inventario_ibe.py` | Punto de entrada: añade a la app la hoja de estilos de tokens y el script inicial de tema (en el `<head>` si la versión instalada lo permite; si no, en el primer nodo de la página), sin tocar la configuración de plugins/red. | RF-10, RF-21; RNF-6 | T3 |
| `inventario_ibe/components/layout.py` | Orden y composición: sidebar (logos, título, navegación, pie con selector y subtítulo), barra superior móvil (logos, selector compacto, botón «Menú», altura fija y offset del contenido), drawer sin selector, placa clara de logos, una sola versión accesible/visible según ancho, sustitución de colores fijos por tokens. | RF-6, RF-12 a RF-15, RF-19, RF-20, RF-23; RNF-3, RNF-4, RNF-5 | T3, T4 |
| `inventario_ibe/components/marca.py` | Aislamiento intacto (solo importa `branding`); usa `var(--tema-texto-principal, reserva)` en el texto de respaldo; la placa de logos la aporta el layout, no `marca`. | RF-19, RF-22, RF-23; RNF-6 | T5 |
| `inventario_ibe/components/nfpa_badge.py` | Aislamiento intacto (sin imports del proyecto): cuadros con dato fijo (azul/blanco, rojo/blanco, amarillo/oscuro, blanco/oscuro) con `var(--nfpa-..., reserva)`; cualquier ausente (incluido específico ausente) con `var(--tema-nfpa-ausente-fondo/texto/borde, reserva)`. Conserva truncado, tooltip y `aria-label`. | RF-22, RF-24; RNF-6 | T5 |
| `inventario_ibe/components/data_table_shell.py` | Aislamiento intacto (sin imports del proyecto): todos los colores de cabecera, filas, alternancia, hover, bordes, paginación, estado vacío y foco pasan a `var(--tema-..., reserva)`; se mantiene el API público. | RF-19, RF-21, RF-22; RNF-6 | T5 |
| `inventario_ibe/components/kpi.py` | Estilos inline y foco con tokens; tarjeta activa con borde + fondo + peso + `aria-pressed`. | RF-19, RF-21, RF-23; RNF-2 | T6 |
| `inventario_ibe/components/filtros.py` | Búsqueda, selector de ubicación, interruptor y botón con tokens; se elimina el forzado a claro del portal (`filtro-select-content`) y el portal usa `portal_fondo`, `borde_fuerte`, textos y `acento_suave`/`acento_fuerte`. | RF-19, RF-20, RF-21; RNF-2 | T6 |
| `inventario_ibe/components/ficha_detalle.py` | Contenido, overlay/backdrop del modal, bloques y botón con tokens; conserva foco, `role`, `aria-modal` y cierre. | RF-19, RF-20, RF-21; RNF-2 | T6 |
| `inventario_ibe/components/__init__.py` | Exporta el nuevo selector si procede, sin alterar los reutilizables existentes. | — | T2 |
| `inventario_ibe/paginas/reactivos.py`, `biblioteca.py`, `consulta.py` | Títulos, estados de carga/error/vacío/sin resultados y contenedores con tokens; sin hex fijos; no cambia la lógica de consulta. | RF-19, RF-21, RF-23; RNF-2, RNF-5 | T7 |
| `inventario_ibe/estado.py` | Sin cambios previstos: el estado de tema vive en el contexto de color mode del cliente. Solo si la API instalada lo exigiera, se añadiría un estado UI mínimo de tema (sin tocar datos, filtros ni consulta), conforme a RNF-8. | — | T2, T3 (verificación) |
| `tests/test_componentes_aislamiento.py` (existente) | Se **refuerza** (nunca se relaja): añade `inventario_ibe.tema` a módulos prohibidos para `nfpa_badge`, `data_table_shell` y `marca`. | RF-22; RNF-6 | T5 |
| `tests/test_tema_tokens.py` (nuevo) | Prueba estática (sin importar `reflex`): los 29 tokens están en `tema.py`, los componentes/páginas no contienen colores fijos de un solo modo fuera de `var(--..., reserva)` o de los colores fijos NFPA, y los reutilizables no importan `tema`. | RF-21, RF-22; RNF-6 | T7 |
| `tests/test_trazabilidad_003.py` (nuevo) | Matriz RF-1…RF-24 y RNF-1…RNF-11 ↔ prueba pytest existente o clave `E-TEMA-*`; verifica que pruebas referenciadas existen y que las claves están documentadas en la evidencia. | RNF-11 | T10 |
| `specs/003-modo-claro-oscuro/validacion-chrome-devtools.md` y `capturas/` | Evidencia de validación en navegador (Chrome real vía CDP) con escenarios, ratios medidos, capturas y limitaciones honestas. | RNF-3, RNF-4, RNF-11 | T8, T9, T10 |
| `MEMORY.md` | Estado actualizado, decisiones y limitaciones al cierre. | RNF-8 | T10 |

**No se modifican** `inventario_ibe/models.py`, `inventario_ibe/db.py`,
`inventario_ibe/ingesta/*`, `inventario_ibe/persistencia.py`, `scripts/seed_excel.py`,
`rxconfig.py`, `pyproject.toml`, `assets/` ni `data/inventario.db`/Excel.

## 3. Mecanismo de tema, selector y sincronización

### 3.1 API real de Reflex 0.12.0 (verificación previa obligatoria)

Context7 no está disponible en este entorno. Antes de implementar T2/T3 se inspecciona la
versión instalada en `.venv` (por ejemplo con `uv run python -c` y lectura del paquete):
`reflex_base.style`, `reflex_components_radix.themes.color_mode`,
`reflex_components_radix.themes.base` y el código generado en `.web` (`_document.js`,
`utils/react-theme.js`, `radix_themes_color_mode_provider.js`).

Datos ya comprobados en la instalación actual (Reflex 0.12.0, sin dependencias nuevas):

- `rx.color_mode` es una `Var` (`rawColorMode`: `"light" | "dark" | "system"`) con el
  namespace `ColorModeNamespace` que expone `icon`, `button` y `switch`; **no existe
  `rx.color_mode.segmented_control`**.
- Existen `rx.color_mode_cond(light=..., dark=...)` (resuelve `resolvedColorMode`),
  `rx.toggle_color_mode`, y en `reflex_base.style` `set_color_mode(modo)` (usado por el
  propio `ColorModeIconButton` con `allow_system=True`).
- El proveedor `ThemeProvider` (`utils/react-theme.js`) guarda la preferencia en
  `localStorage` con clave `"theme"`, acepta `"light"`, `"dark"` y `"system"`, escucha
  `prefers-color-scheme` para el modo sistema y aplica la clase `light`/`dark` a
  `document.documentElement` (`style.colorScheme`), de modo que `radix_themes_color_mode_provider`
  replica la clase en el nodo raíz de Radix. `utils/react-theme.js` captura que
  `localStorage` no esté accesible (devuelve `null`).
- El `_document.js` generado inserta un script inline en `<head>` que lee
  `localStorage["theme"]` y aplica la clase antes de pintar; el valor inválido se pasa tal
  cual a `setColorMode` en el efecto de React y provoca `console.error` si no se sanea antes.
- En modo desarrollo (`app.isDevMode`) el proveedor puede reiniciar `theme` a
  `defaultColorMode` si cambia `last_compiled_theme`; por eso la validación de persistencia
  se hace con build de producción (`uv run reflex run --env prod`), como en la spec 002.

### 3.2 Selector de tres estados y sincronización con el modo efectivo

- Se implementa un componente propio (`selector_tema.py`) con `rx.el.button`:
  - contenedor con `role="radiogroup"`, `aria-label="Tema de la interfaz"`;
  - tres botones `type="button"` con `role="radio"`, `aria-checked` enlazado a
    `rx.color_mode == "light" | "dark" | "system"`, `tab_index` rover
    (`0` si es la opción activa, `-1` en el resto) y `aria-label` en español;
  - en escritorio muestran texto visible «Claro», «Oscuro», «Sistema»; en móvil son tres
    controles de 44×44 px con iconos Lucide (`sun`, `moon`, `monitor`, ya disponibles en
    Reflex, sin dependencias nuevas), icono `aria-hidden="true"`, `title`/tooltip y nombre
    accesible en el botón;
  - `on_click` llama a `_fijar_modo(valor)`, ayudante que devuelve `set_color_mode(valor)`
    (la misma ruta del componente integrado de Reflex). La selección actualiza el contexto
    React al instante: `rx.color_mode` cambia `aria-checked`/tabindex y
    `rx.color_mode_cond` cambia el modo efectivo de toda la interfaz;
  - teclado: Enter/Espacio los maneja el botón nativo (click); un `custom_attrs["onKeyDown"]`
    con `rx.Var(_js_expr="(event) => { ... }")` (patrón ya usado en las filas de tabla)
    atiende `ArrowLeft`/`ArrowRight`/`ArrowUp`/`ArrowDown`: mueve el foco al radio vecino
    dentro del grupo y llama a `.click()` sobre él para seleccionarlo, con
    `event.preventDefault()`; no intercepta Enter/Espacio;
  - estado visual activo: borde (`acento`/`acento_fuerte`) + fondo (`acento_suave`) +
    marca visible (`✓`/indicador `aria-hidden` con CSS `[aria-checked="true"]`) y peso
    tipográfico, de modo que no depende solo del color;
  - modo efectivo: un `role="status"` con `aria-live="polite"` muestra/anuncia
    «Modo activo: claro» o «Modo activo: oscuro» cuando `rx.color_mode == "system"`
    (texto visible discreto en escritorio; visualmente oculto `sr-only` en la barra móvil,
    pero accesible);
  - foco visible con `outline: 2px solid var(--tema-anillo-foco, #1D4ED8)` y
    `outline-offset: 2px` (clase CSS del selector).
- **Una sola versión visible y accesible:** las dos versiones viven dentro de contenedores
  que ya usan `display: none` por media query (`.layout-sidebar` en ≤768 px y
  `.layout-barra-superior` en ≥769 px). Al estar en `display: none`, la versión oculta queda
  fuera del árbol de accesibilidad y del orden de tabulación; no se usa `opacity` ni
  `visibility` para ocultarla. No se renderiza selector en el drawer ni en el modal.
- **Alternativa descartada:** construir un estado propio de tema (`EstadoTema` +
  `rx.LocalStorage` + atributo `data-tema`) separado del contexto de color mode de Reflex.
  Se descarta porque duplicaría el proveedor, obligaría a reimplementar el seguimiento de
  `prefers-color-scheme` y dejaría desincronizados `rx.color_mode_cond`, Radix y nuestro
  estado. También se descarta `rx.color_mode.button`/`switch` porque ofrecen 2 estados
  (claro/oscuro) o un switch, no un radiogroup de tres estados con la accesibilidad pedida.

### 3.3 Persistencia, valor inválido y almacenamiento bloqueado

- La persistencia usa la clave `"theme"` del proveedor de Reflex en `localStorage` (por
  navegador, sin servidor ni BD). Al pulsar una opción se llama a `set_color_mode(valor)`,
  que actualiza el estado React y el proveedor escribe `localStorage["theme"]`.
- Para el **valor inválido** y evitar el `console.error` del proveedor: el script inicial
  de tema (`tema.script_tema_inicial()`) se inyecta en el `<head>` (después del script
  generado por Reflex y antes del cuerpo/React; se comprueba el orden en el HTML generado).
  Antes de que React hidrate, valida `localStorage["theme"]`: si no es
  `"light" | "dark" | "system"`, lo reemplaza por `"system"` (dentro de `try/catch`, sin
  `console.error`) y aplica la clase `light`/`dark` resuelta con `prefers-color-scheme`
  (sin preferencia → `light`). Así el valor inválido se ignora, el selector queda en
  «Sistema» y el proveedor lee ya un valor válido.
- Para **almacenamiento bloqueado** (por ejemplo `window.localStorage` lanza `SecurityError`
  al accederse, como en iframes con cookies de terceros bloqueadas): tanto el script inicial
  como `utils/react-theme.js` capturan el fallo; el proveedor trabaja con su estado en
  memoria y aplica la elección durante la sesión sin escribir; al recargar vuelve a
  «Sistema». El script inicial no muestra errores ni avisos. En la validación se emula con
  CDP (`Page.addScriptToEvaluateOnNewDocument` que redefine `window.localStorage` con un
  getter que lanza) y se documenta en `E-TEMA-04`.
- **Primer pintado sin destello:** el script inline generado por Reflex ya aplica la clase
  `light`/`dark` en `<head>` antes del cuerpo; nuestro script inicial sanea/refuerza antes de
  React y las variables CSS se inyectan en `<head>` (o, si la versión instalada no admitiera
  `head_components`, como primer `<style>` dentro del contenedor raíz, antes de la UI). Se
  verificará con recarga en oscuro y captura/observación de clases en el primer frame
  (`E-TEMA-04`).
- **Alternativa descartada:** guardar la preferencia en `rx.State`/BD o en una cookie
  enviada al servidor. Se descarta porque la spec exige persistencia por navegador sin
  servidor ni BD y el proveedor de Reflex ya resuelve `localStorage` + `prefers-color-scheme`.

### 3.4 Tokens en la raíz y portales Radix

- `tema.variables_css()` devuelve un bloque CSS puro con:
  - `:root { --tema-fondo-pagina: ...; ... --nfpa-salud-fondo: ...; ... }` para el modo claro
    y los colores NFPA fijos/neutros de reserva;
  - `html.dark { --tema-fondo-pagina: ...; ... }` con los valores oscuros de los tokens
    adaptables.
  Las variables se aplican en la raíz del documento (`html`/`:root`), por lo que cualquier
  nodo del DOM —incluidos los portales de Radix montados en `body` (ficha `dialog`, drawer,
  `rx.select.content`)— hereda las variables del modo activo sin selectores adicionales.
- Los componentes de aplicación usan `var(--tema-...)` (o `tema.var_css("token")`).
  Los reutilizables (`nfpa_badge`, `data_table_shell`, `marca`) usan literales
  `var(--tema-..., #reserva)` para poder renderizarse fuera de la app con su reserva clara,
  sin importar `tema`, `estado`, `consulta`, `models` ni `paginas`.
- Se elimina el workaround de `components/filtros.py` que forzaba `background-color`,
  `color` y bordes claros en `.filtro-select-content` y sus ítems/etiquetas: ahora usan
  `var(--tema-portal-fondo)`, `var(--tema-borde-fuerte)`, `var(--tema-texto-principal)`,
  `var(--tema-texto-secundario)`, `var(--tema-acento-suave)` y `var(--tema-acento-fuerte)`;
  el trigger y el contenido del selector se ven claros en claro y oscuros en oscuro.
- El drawer (`rx.drawer.overlay`/`content`), la ficha (`rx.dialog.content`, overlay) y los
  campos Radix (`rx.input`, `rx.switch`) se estilan explícitamente con tokens en sus estilos;
  además, el nodo raíz de Radix recibe `light`/`dark` del proveedor, por lo que sus valores
  internos acompañan. `rx.theme(appearance=...)` no se usa (en Reflex 0.12 se elimina en
  `_render`, como ya documentó la spec 002).
- **Placa de logos:** en `layout.py` los logos de sidebar, barra superior y drawer se envuelven
  en un contenedor `.placa-logos`; en `html.dark` ese contenedor aplica
  `background-color: var(--tema-placa-logos-fondo)` con padding y radio para garantizar
  visibilidad; en claro no se añade fondo ni cambio visual. Los bytes/rutas de los logos y
  `branding.py` no cambian.

## 4. Paleta propuesta, tokens y contraste

### 4.1 Lista cerrada de tokens (29) y valores propuestos

Los valores son la propuesta inicial; `tests/test_tema_contraste.py` los valida y T1 puede
ajustar un valor dentro del mismo rol si algún par no alcanza el umbral, nunca cambiando el
conjunto de tokens.

| Token (variable CSS) | Claro propuesto | Oscuro propuesto |
|---|---|---|
| `fondo_pagina` (`--tema-fondo-pagina`) | `#F3F4F6` | `#0F172A` |
| `superficie` (`--tema-superficie`) | `#FFFFFF` | `#1E293B` |
| `superficie_alterna` (`--tema-superficie-alterna`) | `#F9FAFB` | `#162032` |
| `superficie_hover` (`--tema-superficie-hover`) | `#EFF6FF` | `#334155` |
| `texto_principal` (`--tema-texto-principal`) | `#111827` | `#F8FAFC` |
| `texto_secundario` (`--tema-texto-secundario`) | `#4B5563` | `#CBD5E1` |
| `texto_atenuado` (`--tema-texto-atenuado`) | `#6B7280` | `#94A3B8` |
| `borde` (`--tema-borde`) | `#D1D5DB` | `#334155` |
| `borde_fuerte` (`--tema-borde-fuerte`) | `#6B7280` | `#94A3B8` |
| `acento` (`--tema-acento`) | `#1D4ED8` | `#60A5FA` |
| `acento_fuerte` (`--tema-acento-fuerte`) | `#1E3A8A` | `#BFDBFE` |
| `acento_suave` (`--tema-acento-suave`) | `#DBEAFE` | `#172554` |
| `texto_sobre_acento` (`--tema-texto-sobre-acento`) | `#FFFFFF` | `#0B1220` |
| `anillo_foco` (`--tema-anillo-foco`) | `#1D4ED8` | `#93C5FD` |
| `deshabilitado_fondo` (`--tema-deshabilitado-fondo`) | `#F3F4F6` | `#1E293B` |
| `deshabilitado_texto` (`--tema-deshabilitado-texto`) | `#9CA3AF` | `#64748B` |
| `deshabilitado_borde` (`--tema-deshabilitado-borde`) | `#D1D5DB` | `#334155` |
| `overlay` (`--tema-overlay`) | `rgba(17, 24, 39, 0.45)` | `rgba(2, 6, 23, 0.72)` |
| `estado_vacio_fondo` (`--tema-estado-vacio-fondo`) | `#F9FAFB` | `#111C2E` |
| `estado_vacio_borde` (`--tema-estado-vacio-borde`) | `#6B7280` | `#94A3B8` |
| `estado_vacio_texto` (`--tema-estado-vacio-texto`) | `#111827` | `#F8FAFC` |
| `estado_error_fondo` (`--tema-estado-error-fondo`) | `#FEF2F2` | `#450A0A` |
| `estado_error_borde` (`--tema-estado-error-borde`) | `#B91C1C` | `#FCA5A5` |
| `estado_error_texto` (`--tema-estado-error-texto`) | `#7F1D1D` | `#FEE2E2` |
| `portal_fondo` (`--tema-portal-fondo`) | `#FFFFFF` | `#1E293B` |
| `nfpa_ausente_fondo` (`--tema-nfpa-ausente-fondo`) | `#E5E7EB` | `#374151` |
| `nfpa_ausente_texto` (`--tema-nfpa-ausente-texto`) | `#374151` | `#F3F4F6` |
| `nfpa_ausente_borde` (`--tema-nfpa-ausente-borde`) | `#6B7280` | `#9CA3AF` |
| `placa_logos_fondo` (`--tema-placa-logos-fondo`) | `#FFFFFF` | `#F8FAFC` |

La paleta oscura sigue la guía «neutra sobria tipo slate» (`#0F172A`, `#1E293B`,
`#334155`, textos claros) con el acento azul aclarado (`#60A5FA`) y texto oscuro
sobre acento; el modo claro conserva la paleta actual de la spec 002. No se reutiliza el
token «aviso» (eliminado): los avisos usan `estado_vacio_*`, `estado_error_*` o
`borde_fuerte`/`superficie` según su papel.

### 4.2 Colores estándar NFPA (fijos) y neutros de ausencia

- Fijos e invariantes en ambos modos (variables `--nfpa-*` definidas en `:root` sin override
  en `html.dark` y usadas por `nfpa_badge` con reserva):
  - salud: fondo `#1D4ED8`, texto `#FFFFFF`, borde `#6B7280`;
  - inflamabilidad: fondo `#B91C1C`, texto `#FFFFFF`, borde `#6B7280`;
  - reactividad: fondo `#FACC15`, texto `#111827`, borde `#6B7280`;
  - peligro específico con texto: fondo `#FFFFFF`, texto `#111827`, borde `#6B7280`.
  El borde fijo `#6B7280` se elige para superar 3:1 frente tanto a la superficie clara
  (`#FFFFFF`, 4.83) como a la oscura (`#1E293B`, 3.03); T1 lo comprueba.
- Neutros de ausencia: **cualquier** cuadro sin dato (incluido peligro específico ausente)
  usa `nfpa_ausente_fondo`, `nfpa_ausente_texto`, `nfpa_ausente_borde` (adaptables). Cuando
  hay texto en peligro específico, se usa la placa blanca fija anterior.

### 4.3 Matriz de contraste y ratios previstos

`tests/test_tema_contraste.py` calcula los ratios desde los tokens y de las constantes NFPA
(el mismo cálculo se usa para la evidencia en navegador). Ratios mínimos previstos con los
valores propuestos:

| Par (según RNF-2) | Mínimo | Claro (peor par) | Oscuro (peor par) |
|---|---:|---:|---:|
| `texto_principal` sobre `fondo_pagina`/`superficie`/`superficie_alterna`/`superficie_hover` | 4.5 | 16.12 | 9.90 |
| `texto_secundario` sobre los mismos fondos | 4.5 | 6.87 | 6.97 |
| `texto_sobre_acento` sobre `acento` | 4.5 | 6.70 | 7.36 |
| `acento_fuerte` sobre `acento_suave` (texto activo) | 4.5 | 8.49 | 10.34 |
| `texto_atenuado` (placeholder) sobre `superficie` | 4.5 | 4.83 | 5.71 |
| Selector inactivo (`texto_principal`/`superficie`) | 4.5 | 17.74 | 13.98 |
| NFPA fijo: texto sobre azul/rojo/amarillo/blanco | 4.5 | 6.47 (rojo) | igual (fijo) |
| `nfpa_ausente_texto` sobre `nfpa_ausente_fondo` | 4.5 | 8.33 | 9.37 |
| `estado_vacio_texto`/`estado_error_texto` sobre su fondo | 4.5 | 9.16 | 13.22 |
| `acento` y `borde_fuerte` frente a `fondo_pagina`/`superficie` | 3 | 4.39 | 5.71 |
| `anillo_foco` frente a `fondo_pagina`/`superficie`/`acento_suave` | 3 | 5.49 | 8.11 |
| `nfpa_ausente_borde` frente a `superficie` | 3 | 4.83 | 5.76 |
| Bordes de estados vacío/error frente a `fondo_pagina`/`superficie` | 3 | 4.39 | 5.71 |
| Borde fijo NFPA frente a `superficie` | 3 | 4.83 | 3.03 |

Los valores concretos finales quedan fijados en `tema.py` y cualquier ajuste de T1 debe
mantener toda la matriz en verde; la evidencia de T8 mide los pares resueltos en el navegador
(`getComputedStyle` + función de contraste en CDP) en ambos modos.

## 5. Integración de interfaz y estado

### 5.1 Escritorio y móvil

- **Escritorio (>768 px, incluidos 769–1279 px):** sidebar fija con (1) logos, (2) título
  `branding.TITULO_APLICACION`, (3) navegación de secciones y (4) pie con selector completo
  + subtítulo institucional. La sidebar usa `display:flex; flex-direction:column; overflow-y:auto`;
  el pie queda anclado con `margin-top:auto` (selector visible a 1280×800 sin desplazar la
  sidebar; si la altura es menor, la sidebar hace scroll interno sin desplazar la página).
- **Móvil (≤768 px, incluido 375 px):** barra superior fija con logos, selector compacto y
  botón «Menú» en una fila; altura fija `3.5rem` (56 px) y `.layout-contenido` con
  `margin-top: 3.5rem` (se sustituye el valor actual de `3.25rem`), de modo que nada queda
  tapado. Los tres botones compactos tienen `min-width/min-height: 44px`; a 375 px el
  conjunto (logos ~64 px + 3×44 + gaps + «Menú» ~70 px + padding) cabe sin desbordar. El
  drawer (`rx.drawer`) no contiene selector y recibe la paleta activa en overlay/contenido.
- **Visibilidad exclusiva:** se sigue usando la alternancia CSS existente
  (`.layout-sidebar`/`.layout-barra-superior` con `display:none`), de modo que la versión
  oculta no está en el árbol de accesibilidad ni en el orden de tabulación. Se comprueba con
  `getComputedStyle`, recorrido de Tab y árbol de accesibilidad en `E-TEMA-02`/`E-TEMA-03`.

### 5.2 Aplicación a componentes y estados

- `layout.py`: sidebar, barra superior, contenido, botones de sección (activa con borde +
  fondo + texto y `aria-current`), drawer (contenido/overlay), placa de logos, focus visible;
  sin constantes `_COLOR_*` de modo claro.
- `kpi.py`: tarjeta inactiva (`superficie`, `borde_fuerte`, `texto_principal`), activa
  (`acento_suave`, `acento`, `acento_fuerte`), foco `anillo_foco`, conteo tabular.
- `filtros.py`: búsqueda (`superficie`, `borde_fuerte`, `texto_principal`,
  `texto_atenuado` en placeholder, foco), selector (trigger y portal con tokens, sin forzado
  claro), switch (`borde_fuerte`/`acento` en pista, foco) y botón primario
  (`acento`/`texto_sobre_acento`).
- `ficha_detalle.py`: overlay `overlay`, contenido `superficie`/`texto_principal`,
  etiquetas `texto_secundario`, separadores `borde`, botón y foco; mantiene toda la
  accesibilidad y el retorno de foco existentes.
- `data_table_shell.py`: cabecera `superficie`/`borde_fuerte`, filas `superficie` y
  `superficie_alterna`, hover `superficie_hover`, textos, bordes, paginación
  (`superficie`, `borde_fuerte`, `texto_principal`, deshabilitados con tokens), estado vacío
  (`estado_vacio_*`), foco `anillo_foco`. Se conserva el API público y el uso de primitivos.
- `nfpa_badge.py` y `marca.py`: según RF-22/RF-24 y la excepción de variables con reserva.
- `paginas/reactivos.py` y `biblioteca.py`: estados de carga (`texto_secundario`), vacío
  (`estado_vacio_*`), error (`estado_error_*` + botón primario), cabecera/título, contenedores;
  sin colores fijos.
- El **cambio de tema** (selección o cambio del SO con «Sistema») solo modifica
  `html`/`root` y el contexto de color mode del cliente: no hay handler de backend ni
  relectura de la BD; la sección, filtros, página, ficha y drawer permanecen. Los portales
  abiertos se repintan porque sus estilos resuelven las variables CSS de la raíz.
- **Estado:** `estado.py` no necesita cambios; el estado de tema es client-side. Si la API
  instalada de `reflex_base.style.set_color_mode` resultara inaccesible en T2, se evaluará
  un estado UI mínimo de tema en `estado.py` (solo campos/handlers de tema) sin tocar datos
  ni consulta, y se documentará la decisión; alternativas descartadas: duplicar el proveedor
  o mutar clases desde el backend.

## 6. Estrategia de pruebas y evidencia

### 6.1 Pruebas automáticas obligatorias (`uv run pytest`)

- `tests/test_tema.py` (T1, obligatorio): preferencia válida/inválida/ausente y tipos
  inesperados; `resolver_modo` con `system` + `prefiere_oscuro=True/False/None` → oscuro/claro/claro;
  selección explícita ignora el SO; conjunto exacto de 29 tokens; valores presentes en ambos
  modos; `variables_css()` contiene `:root` y `html.dark` con todos los tokens; colores NFPA
  fijos presentes; `script_tema_inicial()` incluye validación de los tres valores,
  `prefers-color-scheme`, `try/catch` y `localStorage` con clave `"theme"`.
- `tests/test_tema_contraste.py` (T1, obligatorio): recorre la matriz de RNF-2 para claro y
  oscuro, los ratios NFPA de texto fijo (≥4.5) y de bordes fijos/neutros (≥3), y falla con
  un mensaje que nombra el par y el ratio obtenido.
- `tests/test_componentes_aislamiento.py` (T5, existente reforzado): añade
  `inventario_ibe.tema` a `PROHIBIDOS`; sigue comprobando que `nfpa_badge` y
  `data_table_shell` no importan nada de `inventario_ibe` y que `marca` solo importa
  `branding`. No se relaja ninguna aserción existente.
- `tests/test_tema_tokens.py` (T7, obligatorio): prueba estática sin `rx` que verifica:
  (a) los 29 tokens existen en `tema.py` y en el CSS generado; (b) en `components/*.py` y
  `paginas/*.py` no hay colores hex/rgba fijos de un solo modo fuera de los `var(..., reserva)`
  de los reutilizables y de los colores fijos NFPA de `nfpa_badge.py`; (c) los reutilizables
  usan `var(--tema-` en sus colores y no importan `tema`; (d) los componentes de aplicación
  no contienen `_COLOR_` heredados de un solo modo. Se permiten excepciones explícitas y
  justificadas (por ejemplo `aria`/SVG sin color) listadas en el propio test.
- `tests/test_trazabilidad_003.py` (T10, obligatorio): matriz RF-1…RF-24 y RNF-1…RNF-11 ↔
  prueba pytest o clave `E-TEMA-01`…`E-TEMA-10`; comprueba que cada función referenciada
  existe en `tests/` y que cada clave tiene sección `### E-TEMA-*` en la evidencia.
- Los tests puros **no importan `reflex`**, no abren la BD real ni el Excel, no añaden
  dependencias. La prueba `tests/test_estado_recarga.py` y las 512 pruebas existentes deben
  seguir en verde en cada tarea. El selector y las migraciones visuales no tienen pytest
  funcional (se validan en navegador), salvo las pruebas estáticas de arriba.

### 6.2 Validación en navegador y evidencia (`E-TEMA-*`)

Dado que el MCP `chrome-devtools` no está operativo en este entorno (documentado en la spec
002), se usa Chrome real en modo headless con CDP, igual que en T9/T10 de la spec 002,
arrancando la app con build de producción (`uv run reflex run --env prod`). Viewports:
escritorio 1280×800 y móvil 375×812 (`mobile=false`, sin gestos táctiles; se declara como
limitación honesta). Se guardan capturas en `specs/003-modo-claro-oscuro/capturas/` y todo
en `specs/003-modo-claro-oscuro/validacion-chrome-devtools.md`:

- **E-TEMA-01 — Escritorio en claro y oscuro:** sidebar con orden logos/título/navegación/
  pie (selector + subtítulo), selector completo visible a 1280×800, layout de escritorio
  también a 1000×800 (769–1279), tema aplicado a toda la UI, placa de logos en oscuro,
  capturas en ambos modos.
- **E-TEMA-02 — Móvil 375×812 en claro y oscuro:** barra superior con logos + selector
  compacto + «Menú», altura y contenido no tapado, 3 controles ≥44×44 px, sin scroll
  horizontal, drawer sin selector y con paleta activa, una sola versión visible/accesible,
  capturas.
- **E-TEMA-03 — Selector accesible y teclado:** `role="radiogroup"` con
  `aria-label="Tema de la interfaz"`, tres `role="radio"` con `aria-checked`, nombres
  accesibles en español, iconos `aria-hidden` + `title` en móvil, roving tabindex (solo
  activa en orden Tab), flechas mueven y seleccionan, Enter/Espacio seleccionan, foco visible
  en ambos modos, opción activa con dos señales visuales (borde/fondo + marca), anuncio del
  modo efectivo en «Sistema».
- **E-TEMA-04 — Persistencia, almacenamiento y primer pintado:** primer acceso en «Sistema»;
  selección explícita persiste tras recargar y tras cerrar/reabrir/abrir otra pestaña o
  sesión; «Sistema» se guarda como tal; valor inválido en `localStorage["theme"]` deja
  «Sistema» sin error visible ni error de consola; almacenamiento bloqueado (getter de
  `localStorage` que lanza) permite cambiar en la sesión sin errores y al recargar vuelve a
  «Sistema»; recarga en oscuro guardado sin destello visible de tema claro/mezclado; la
  preferencia no viaja al servidor ni aparece en la BD.
- **E-TEMA-05 — Sincronía con el sistema:** con «Sistema» activo, cambio de
  `prefers-color-scheme` vía `Emulation.setEmulatedMedia` de claro a oscuro y viceversa
  actualiza toda la interfaz sin recargar, incluso con ficha/drawer abiertos; con «Claro» u
  «Oscuro» seleccionado el cambio del SO no afecta; anuncio del modo efectivo coherente.
- **E-TEMA-06 — Tema en toda la UI y portales:** ficha modal (fondo, overlay, bloques,
  botón), drawer, **desplegable de ubicación en oscuro sin forzado a claro** (trigger,
  contenido, grupos, opciones, opción resaltada, indicador, bordes), tabla, KPIs, búsqueda,
  filtros, estados de carga/error/vacío/sin resultados y botones en ambos modos; cambio de
  tema conserva sección, búsqueda, filtros, página y ficha abierta sin recargar; las
  peticiones de red/BD no aumentan al cambiar tema (sin relectura).
- **E-TEMA-07 — Contraste AA y NFPA:** ratios medidos en navegador (resueltos con
  `getComputedStyle`) para toda la matriz de RNF-2 en ambos modos, incluidos foco, selector
  activo/inactivo, placeholder, estados, bordes y portales; NFPA con valores (colores fijos)
  y NFPA ausente (neutros adaptados) en claro y oscuro; estados activos no dependen solo del
  color.
- **E-TEMA-08 — Logos y placa:** logos sin cambios de assets/branding; en oscuro se ven
  sobre la placa clara neutra en sidebar, barra superior y drawer; en claro se ven como
  antes; fallback de logo (texto de respaldo) legible con contraste AA en ambos modos
  (verificado por código/prueba unitaria como en la spec 002, sin dejar la configuración
  modificada).
- **E-TEMA-09 — Consola, red y scroll:** 0 errores JS (`console.error`, excepciones no
  capturadas) y 0 respuestas 4xx/5xx con los assets entregados en ambos modos, escritorio y
  móvil, al alternar los tres estados; `document.documentElement.scrollWidth <=
  window.innerWidth` en escritorio/móvil y con el modal abierto en ambos modos; textos en
  español y sin literales técnicos.
- **E-TEMA-10 — Rendimiento e integridad:** cambio de tema reflejado en <500 ms sin recargar
  ni releer la BD; muestra de umbrales de la spec 002 sin degradación (primera tabla, filtro,
  cambio de página); archivos prohibidos sin cambios (`git diff --quiet`), sin dependencias
  nuevas; sin requerir internet ni Docker; `uv run pytest -q` en verde con las 512 pruebas
  previas más las nuevas; `uv run reflex compile` OK; limitaciones declaradas.

## 7. Decisiones con alternativa descartada (resumen)

| Decisión | Alternativa descartada | Motivo |
|---|---|---|
| Usar el proveedor de color mode de Reflex (`rx.color_mode`/`set_color_mode`, `localStorage["theme"]`) y un selector propio `radiogroup` de tres opciones | `rx.color_mode.segmented_control` (no existe en 0.12.0) o estado propio + `rx.LocalStorage` + `data-tema` | Evita duplicar el proveedor y mantiene sincronizados `aria-checked`, Radix y `prefers-color-scheme`; sin dependencias nuevas |
| Variables CSS de tokens en `:root`/`html.dark` | Colores condicionales por componente con `rx.color_mode_cond` en cada estilo | Un único punto de verdad, alcanza portales y evita cientos de condicionales; los reutilizables siguen aislados con `var(..., reserva)` |
| Script inicial en `<head>` que sanea `localStorage["theme"]` inválido antes de React | Dejar que el proveedor gestione el valor inválido | El proveedor emite `console.error` con valores inválidos; la spec exige sin errores y selector en «Sistema» |
| Ocultar la versión del selector no correspondiente con `display:none` (media queries existentes) | Renderizar solo una versión por JavaScript/estado de ancho o usar `opacity`/`visibility` | `display:none` garantiza fuera de árbol de accesibilidad y orden de tabulación sin lógica extra; no provoca hidratación distinta |
| Placa clara detrás de logos en oscuro desde el layout | Recolorear/editar los logos o modificar `branding.py` | Los assets y `branding.py` no se tocan; la placa es solo CSS y visual |
| Conservar NFPA fijo con borde neutro `#6B7280` y neutros de ausencia tokenizados | Usar bordes oscuros por color (fallan >3:1 sobre superficie oscura) o invertir el cuadro blanco en oscuro | Cumple RF-24 y RNF-2 en ambos modos |
| Añadir la hoja de tokens y el script en la app (`head_components` o primer nodo raíz) | Crear CSS en `assets/` o tocar `rxconfig.py` | `assets/` y `rxconfig.py` están prohibidos; no se añaden dependencias |

## 8. Riesgos y mitigaciones

| Riesgo | Mitigación |
|---|---|
| API de color mode interna en 0.12.0 (`set_color_mode` en `reflex_base.style`) no exportada por `rx.*` | Se verifica con `uv run python -c` y con `uv run reflex compile` en T2; se aísla el import en un ayudante de `selector_tema.py`. Si cambiara, se evalúa un estado UI mínimo de tema en `estado.py` (permitido) sin duplicar el proveedor ni tocar datos/consulta. |
| `head_components` de `rx.App` no renderiza el `<style>`/script donde se espera | Se inspecciona el HTML compilado (`.web`/`uv run reflex compile`); si no, se inserta como primer `<style>`/`<script>` del contenedor raíz de la página, antes de la UI; se valida el primer pintado en E-TEMA-04. |
| El proveedor de Reflex muestra `console.error` con preferencia inválida o queda desincronizado | Script inicial sanea `localStorage["theme"]` a `"system"` antes de React; E-TEMA-04 verifica consola y estado; la validación se hace en `--env prod` (en dev el proveedor puede reiniciar el tema por `last_compiled_theme`). |
| El almacenamiento bloqueado hace fallar una escritura del proveedor | Se valida el bloqueo de acceso a `localStorage` (getter que lanza, como en Chrome con cookies de terceros bloqueadas), donde el proveedor usa su rama `null` y trabaja en memoria; se documenta la limitación si solo se bloquea escritura. |
| Radix sigue pintando portales con variables propias en modo inesperado | Tokens en raíz + estilos explícitos en `.filtro-select-content`, dialog, drawer y controles con `var(--tema-...)`; E-TEMA-06 valida el portal de ubicación en oscuro. |
| `rx.theme(appearance=...)` no aplica en 0.12 (se elimina en `_render`) | No se usa; el tema se aplica por variables CSS y clase `html.dark` del proveedor (comportamiento documentado en MEMORY/spec 002). |
| Regresión de accesibilidad o de la spec 002 al migrar estilos | Se conservan `role`, `aria-*`, foco, retorno de foco, tamaños táctiles y foco visible; se repiten los recorridos de teclado y las comprobaciones de E-TEMA-03/06/09; las 512 pruebas existentes siguen en verde. |
| Fuga de dependencia de `tema.py` en componentes reutilizables | Prueba de aislamiento reforzada (añade `inventario_ibe.tema` a prohibidos) y `test_tema_tokens.py`; revisión de imports en T5/T7. |
| Colores fijos residuales en componentes/páginas | Prueba estática de tokenización + búsqueda de hex en T7; revisión final de diff en T10. |
| Evidencia incompleta o deshonesta ante MCP no operativo | Documento con claves E-TEMA-01…10, capturas y declaración explícita de uso de Chrome real/CDP y móvil emulado; `test_trazabilidad_003.py` verifica que las claves referenciadas existen. |
| Rendimiento en Raspberry Pi 4 (2 GB) | Solo variables CSS y estado React cliente; sin librerías nuevas ni animaciones pesadas; cambio de tema sin backend ni BD; se mide en local con `--env prod` y se declara que no es Pi física si no se dispone de ella. |

## 9. Verificación final y cierre

1. `uv run pytest -q` en verde con al menos las 512 pruebas existentes más las nuevas
   (`test_tema.py`, `test_tema_contraste.py`, `test_tema_tokens.py`,
   `test_trazabilidad_003.py` y aislamiento reforzado), sin dependencias nuevas ni cambios
   de esquema/datos.
2. `uv run reflex compile` OK; `uv run reflex run --env prod` sirve la app y la validación
   Chrome/CDP cubre todos los escenarios E-TEMA-01…E-TEMA-10 en escritorio ≥1280×800 y móvil
   375×812, ambos modos.
3. Evidencia en `specs/003-modo-claro-oscuro/validacion-chrome-devtools.md` con capturas y
   limitaciones honestas (MCP no operativo, Chrome/CDP, móvil emulado sin gestos táctiles,
   medición local/no Pi si aplica).
4. Matriz de trazabilidad RF-1…RF-24 y RNF-1…RNF-11 completa (tasks.md y
   `test_trazabilidad_003.py`): cada requisito tiene prueba pytest o clave E-TEMA.
5. `git diff` confirma que no se tocaron archivos prohibidos (`models.py`, `db.py`,
   `ingesta/*`, `persistencia.py`, `scripts/seed_excel.py`, `rxconfig.py`, `pyproject.toml`,
   `assets/`, `data/inventario.db`, Excel original) ni se añadieron dependencias.
6. `MEMORY.md` actualizado con estado, decisiones y errores a evitar; revisión final con
   @reviewer antes de marcar la spec como implementada.

**Orden de tareas:** T1 (tema puro + tests) → T2 (selector accesible) → T3 (aplicación
global/entrada) → T4 (layout, sidebar, barra móvil, drawer, placa de logos) → T5
(reutilizables + aislamiento) → T6 (kpi, filtros con portal, ficha) → T7 (páginas +
test de tokens) → T8 (validación visual/accesibilidad ambos modos) → T9 (persistencia,
casos límite, rendimiento) → T10 (trazabilidad, cierre y MEMORY).

Sin dudas bloqueantes para empezar. El único punto a confirmar durante T2/T3 es la API real
de la versión instalada de Reflex 0.12.0 (ya inspeccionada parcialmente: no hay
`segmented_control`; sí `rx.color_mode`/`set_color_mode`/`rx.color_mode_cond`), que se
resuelve consultando `.venv` y el HTML/JS compilado sin cambiar el alcance ni añadir
dependencias.
