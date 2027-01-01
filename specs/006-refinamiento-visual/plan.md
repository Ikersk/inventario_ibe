# Plan 006 — Refinamiento visual profesional de la interfaz

Parte de `specs/006-refinamiento-visual/spec.md` (aprobada). Es una pasada de
refinamiento **solo visual**: ninguna escritura, consulta, importación,
exportación, bitácora ni validación cambia; el chip/popover del responsable y
el resumen de la ficha son capa de presentación sobre funciones y handlers
existentes (RF-31, RNF-6).

## 1. Archivos y responsabilidades

### Se crean

| Archivo | Responsabilidad | RF |
|---|---|---|
| `assets/fonts/*.woff2` | Los 4 archivos de fuente del subconjunto `latin`: Inter 400/500/600 y JetBrains Mono 400 (total ≤ 200 KB). No se tocan los logos existentes ni el resto de `assets/`. | RF-4, RNF-1 |
| `inventario_ibe/components/boton_tema.py` | Botón compacto sol/luna binario: icono/aria-label/tooltip según modo destino, transición CSS 250–300 ms (rotación + escala + fundido) e instantánea con `prefers-reduced-motion`. **Sustituye a `components/selector_tema.py`, que se elimina.** | RF-21 a RF-23 |
| `inventario_ibe/components/perfil_responsable.py` | Funciones puras de textos del chip (`texto_chip`, `inicial_avatar`, `nombre_accesible_chip`) y el componente chip + popover del responsable. **Sustituye a `components/selector_responsable.py`, que se elimina.** | RF-15 a RF-20 |

### Se modifican

| Archivo | Cambio | RF |
|---|---|---|
| `inventario_ibe/branding.py` | Añade `ACENTO_INSTITUCIONAL` (única adición; logos y textos de marca intactos). | RF-2 |
| `inventario_ibe/tema.py` | Consolidación del sistema de diseño: pilas tipográficas (sans/mono con respaldo), escala cerrada de 4 niveles, `RADIO_CONTROL`/`RADIO_NFPA`/`GAP_NFPA`, `ESCALA_ESPACIADO` y alturas de control como constantes + variables CSS nuevas (`--tema-fuente-sans`, `--tema-fuente-mono`, `--tema-radio-control`); `fuentes_css()` con los 4 `@font-face` y `font-display: swap`; `variantes_acento()` pura con AA; paleta clara en neutros fríos sin `#FFFFFF` (el test de contraste es la puerta); `ESTADOS_TEMA` pasa a `("light", "dark")`, `resolver_preferencia_binaria()`, `texto_boton_tema()`/`icono_boton_tema()` y `script_tema_inicial()` con resolución inicial única. Sigue siendo módulo puro sin `rx`. | RF-1 a RF-8, RF-24 |
| `inventario_ibe/inventario_ibe.py` | Añade `tema.fuentes_css()` al `<head>` junto a `variables_css()` y al script inicial. Nada más. | RF-4 |
| `inventario_ibe/components/layout.py` | Pie de sidebar y drawer: fila chip + botón de tema (36/44 px) y subtítulo; logos a 48 px con escala proporcional en cabecera móvil y drawer; la barra superior móvil pierde el selector de tema. | RF-13, RF-14, RF-16, RF-21 |
| `inventario_ibe/components/nfpa_badge.py` | Bloques uniformes 20×20 px / radio 4 px / separación 2 px; texto a 12 px mono 400; `texto_especifico_visible()` (máx. 2 caracteres sin elipsis) y `descripcion_nfpa()` con «·» y «Específico» condicional; se elimina el parámetro `compacto`. | RF-26, RF-27 |
| `inventario_ibe/components/ficha_detalle.py` | Resumen rápido arriba (items del formato puro) y cuadrícula de 2 columnas con divisores finos, sin cajas por sección. | RF-28 a RF-30 |
| `inventario_ibe/consulta/formato.py` | Función pura `resumen_rapido_ficha(registro, origen)` sobre el mismo `Mapping` que las secciones (RF-8 de 005 intacto). | RF-28, RF-29 |
| `inventario_ibe/components/{kpi,filtros,data_table_shell,esqueleto,marca,alerta_stock}.py` | Escala tipográfica y tokens (radio 6 px, alturas, espaciado); filtros sin panel enmarcador; esqueleto recalculado sin salto. Los reutilizables siguen con `var(--token, reserva)` sin importar `tema`. | RF-3, RF-5, RF-6, RF-10 a RF-12 |
| `inventario_ibe/paginas/*.py` | Aplican escala/tokens, retiran el panel del bloque de filtros, botones de la barra de acciones a 36/44 px, resumen rápido en la ficha. | RF-5, RF-11, RF-12, RF-28 |
| `inventario_ibe/estado.py` | **Solo integración UI**: `popover_responsable_abierto` + handlers abrir/cerrar/elegir; cierre del popover en las rutas de éxito de `agregar_responsable`/selección; `exigir_responsable_activo()` además abre el popover para mostrar el aviso (presentación, la lógica de devolver `None` no cambia). | RF-17, RF-18, RF-20 |
| `tests/*` (detalle en §6) | Pruebas nuevas y adaptaciones declaradas con nombres conservados. | RNF-7 |

### No se toca

`models.py`, `db.py`, `ingesta/*`, `persistencia.py`, `gestion/*`,
`scripts/seed_excel.py`, `rxconfig.py`, `pyproject.toml` (sin dependencias
nuevas), `data/` y el Excel original, los assets de logo, puertos y red. La
base de datos real no se usa en desarrollo ni pruebas (copias aisladas
`data/.dev`).

## 2. Decisiones (con alternativa descartada)

- **D1 — Consolidar en `tema.py`, no crear `theme.py`.** El proyecto ya tiene
  el módulo puro de tema y usa español/`snake_case`; un archivo paralelo en
  inglés duplicaría la fuente de verdad. *Descartada:* crear `theme.py` nuevo.
- **D2 — Fuentes woff2 del subconjunto `latin` ya subseteados** (Google Fonts,
  ~15–25 KB por archivo, total ~80–110 KB ≤ 200 KB), guardados en
  `assets/fonts/` con `@font-face` determinista generado por
  `tema.fuentes_css()` y `font-display: swap`. *Descartadas:* subsetting
  propio con `fonttools` (dependencia nueva, prohibida por RNF-1) y CDN
  (prohibido: Pi 4 sin internet en producción).
- **D3 — Anti-salto (RNF-4) por compensación de alturas del esqueleto**,
  recalculadas con la escala nueva (22/20/14/12 px), manteniendo el patrón
  sin salto de 005; pilas de respaldo concretas: sans
  `Inter, system-ui, -apple-system, "Segoe UI", Roboto, Arial, sans-serif` y
  mono `"JetBrains Mono", ui-monospace, SFMono-Regular, Menlo, Consolas,
  monospace`. *Descartada:* pila de respaldo métricamente compatible con
  Inter (no existe fiable en las familias del sistema y añadir otra fuente
  engordaría el total).
- **D4 — Acento parametrizado con derivación pura.** `branding` define el
  acento; `tema.variantes_acento(acento, modo)` deriva
  `acento_fuerte`/`acento_suave`/`texto_sobre_acento`/`anillo_foco` por
  mezcla incremental (paso del 5 % con blanco/negro) hasta cumplir la matriz
  AA, usando `cumple_contraste` como oráculo; lanza `ValueError` si no lo
  logra en 20 pasos. *Descartada:* variantes escritas a mano en cada paleta
  (no parametrizable; volvería a valores mágicos al cambiar la marca).
- **D5 — Preferencia binaria con resolución inicial única.** El script del
  `<head>` solo reconoce `light`/`dark`; ausente/inválido/`"system"` se
  resuelve UNA vez con `prefers-color-scheme` (claro sin detección), se
  consolida en `localStorage` y se expone en `window.__modoTema`; el wrapper
  seguro de `getItem` traduce `"system"`/inválido a ese valor consolidado
  para el proveedor React si la escritura falló. El botón usa
  `set_color_mode` con `rx.cond(rx.color_mode == "dark", "light", "dark")`.
  *Descartada:* mantener `"system"` internamente y ocultarlo en la UI (deja
  un estado inalcanzable y revive el seguimiento en vivo que RF-24 elimina).
- **D6 — Popover del responsable controlado por el estado.**
  `popover_responsable_abierto` + handlers en `EstadoConsulta`: la opción de
  la lista ejecuta elegir+cerrar; «Agregar» reutiliza el handler de 004 y
  cierra solo con éxito (el error mantiene el popover abierto junto al
  campo, RF-18); `exigir_responsable_activo()` abre el popover para mostrar
  el aviso de «Sin responsable». Apertura con `rx.popover.content(...,
  side="top", align="start")` hacia arriba; foco según RF-20: apertura sin
  mover el foco y devolución al chip al cerrar por el comportamiento nativo
  de Radix (verificado en la evidencia; `on_close_auto_focus` manual solo si
  la validación lo exige). *Descartados:* `rx.popover.close` no controlado
  (no permite permanecer abierto ante error de validación) y banner fijo de
  error en el contenido (ruido permanente, contrario a deslop-ui; se retira
  `.layout-aviso-responsable`).
- **D7 — Espaciado por contexto (RF-10)** dentro de {4, 8, 12, 16, 24, 32}:
  vista (padding 16, separación de bloques 24); filtros (gap entre controles
  12, fila de interruptores 8); KPI (gap de fila 12, padding de tarjeta 12);
  tabla (padding del panel 12, celdas 8×12); ficha (padding del diálogo 24,
  resumen gap 12, cuadrícula column-gap 24 / row-gap 8); sidebar (padding 16,
  gap de navegación 8, pie gap 12); fila chip+toggle (gap 8, avatar 24);
  popover (padding 16, opciones gap 8, divisor margen 8, campo+botón gap 8).
  *Descartada:* exponer el espaciado como variables CSS (los reutilizables
  no lo necesitan; constantes importables bastan y evitan más superficie de
  tokens).
- **D8 — NFPA uniforme sin `compacto`.** Un solo tamaño 20×20 en tabla y
  ficha; truncado visible a 2 caracteres sin elipsis (`texto_especifico_visible`)
  y descripción/tooltip unificados en `descripcion_nfpa()`. *Descartadas:*
  mantener 30/36 px por contexto (rompe la uniformidad de RF-26) y elipsis
  dentro del bloque (no cabe geométricamente a 12 px).
- **D9 — Resumen rápido como función pura de formato.**
  `formato.resumen_rapido_ficha()` lee el mismo registro que las secciones y
  devuelve items `{etiqueta, valor, mono, tabular, alerta}`; la ficha solo
  renderiza. *Descartada:* construir el resumen en el componente (duplicaría
  los formatos y rompería la separación lógica/UI de la constitución).
- **D10 — Filtros directamente sobre el fondo.** Se retira el
  contenedor con borde/fondo del bloque de filtros en `paginas/reactivos.py`
  y `paginas/biblioteca.py`; los controles se apoyan sobre `fondo_pagina`.
  El panel de la tabla (nivel 2 de 005) se conserva. *Descartada:* panel con
  fondo transparente (sigue siendo una caja y anida bordes).

## 3. Interfaz (firmas nuevas principales)

```python
# tema.py (puro, sin rx)
PILA_SANS: str; PILA_MONO: str
ESCALA_TIPOGRAFICA: dict[int, dict[str, object]]   # {1: 22/600, 2: 20/600, 3: 14/500-400, 4: 12/500}
RADIO_CONTROL = "6px"; RADIO_NFPA = "4px"; GAP_NFPA = "2px"
ESCALA_ESPACIADO = (4, 8, 12, 16, 24, 32)
ALTURA_CONTROL_ESCRITORIO = "36px"; ALTURA_CONTROL_MOVIL = "44px"
def fuentes_css() -> str
def variantes_acento(acento: str, modo: str) -> dict[str, str]
ESTADOS_TEMA = ("light", "dark")
def resolver_preferencia_binaria(valor: object, prefiere_oscuro: bool | None) -> str
def texto_boton_tema(modo_activo: str) -> str      # «Cambiar a modo oscuro»/«Cambiar a modo claro»
def icono_boton_tema(modo_activo: str) -> str      # "moon"/"sun"

# branding.py
ACENTO_INSTITUCIONAL: str

# consulta/formato.py (puro)
def resumen_rapido_ficha(registro: Mapping[str, object], origen: str) -> list[dict[str, object]]

# components/nfpa_badge.py (funciones puras module-level)
def texto_especifico_visible(valor: object) -> tuple[str, bool, str]  # (visible ≤2, ausente, completo)
def descripcion_nfpa(salud, inflamabilidad, reactividad, especifico) -> str

# components/perfil_responsable.py (funciones puras + componente)
def texto_chip(nombre: object) -> str               # «Sin responsable» si vacío
def inicial_avatar(nombre: object) -> str           # mayúscula de la primera letra
def nombre_accesible_chip(nombre: object) -> str    # «Responsable activo: …»
def perfil_responsable(*, nombre, responsables, entrada, error, abierto,
                       on_abrir, on_cerrar, on_seleccionar,
                       on_cambiar_entrada, on_agregar, id_prefijo) -> rx.Component

# components/boton_tema.py
def boton_tema(*, id_prefijo: str = "boton-tema") -> rx.Component
```

No hay funciones con fecha; ninguna lógica nueva depende de «hoy».

## 4. Pseudocódigo de las piezas críticas

**Resolución inicial única (script del `<head>`, RF-24):**

```
try leer localStorage["theme"]
si valor == "light" o "dark":        modo = valor
si no (ausente / inválido / "system"): modo = prefers-color-scheme: dark ? "dark" : "light"
try escribir localStorage["theme"] = modo        # consolidación
window.__modoTema = modo
aplicar clase light/dark y colorScheme a <html>
wrapper getItem("theme"): valor inválido o "system" → window.__modoTema
```

**`variantes_acento` (RF-2, RNF-2):**

```
para modo en (light, dark):
  base = ACENTO_INSTITUCIONAL
  acento   = base                       (en claro)
           | aclarar(base, paso 5 %) hasta 4.5:1 sobre superficie oscura (en oscuro)
  acento_suave  = mezcla de acento con fondo del modo hasta que acento_fuerte cumpla 4.5:1 sobre él
  acento_fuerte = oscurecer(acento, paso 5 %) hasta 4.5:1 sobre acento_suave
  texto_sobre_acento = "#FFFFFF" si cumple 4.5:1 sobre acento; si no, oscurecer(acento)
  anillo_foco = acento (claro) / aclarar(acento) hasta 3:1 sobre superficies (oscuro)
  verificar cada par con tema.cumple_contraste; si no se logra en 20 pasos → ValueError
```

**Truncado visible del peligro específico (RF-26):**

```
limpio = str(valor).strip()
ausente = limpio == ""
visible = limpio si len(limpio) <= 2 else limpio[:2]      # sin elipsis
completo = limpio                                             # tooltip y aria-label
```

## 5. Cobertura RF ↔ plan

| Parte | RF cubiertos |
|---|---|
| Tokens de tema, acento y paleta (T1) | RF-1, RF-2, RF-3, RF-7, RF-8 |
| Fuentes woff2 + `fuentes_css()` + head (T2) | RF-4, RNF-1 |
| Script binario + resolución inicial única (T3) | RF-24 |
| Chip + popover del responsable (T4) | RF-15 a RF-20 |
| Botón de tema + pie de sidebar/drawer + logos (T5) | RF-13, RF-14, RF-16, RF-21 a RF-23, RF-25 |
| Tipografía, ritmo, controles y filtros sin caja (T6) | RF-5, RF-6, RF-9, RF-10 a RF-12 |
| Indicador NFPA (T7) | RF-26, RF-27 |
| Ficha con resumen y cuadrícula (T8) | RF-28 a RF-30 |
| Pruebas adaptadas + suite (T9) | RF-31, RNF-2, RNF-7 |
| Validación CDP + evidencia (T10) | RNF-3, RNF-4, RNF-5, RNF-8 a RNF-10 |

## 6. Estrategia de pruebas (`uv run pytest`)

**Nuevas (puras, sin render, siguiendo el patrón de `tests/test_tema.py`):**

- `tests/test_tema_fuentes.py`: `fuentes_css()` genera 4 `@font-face` con
  `font-display: swap` y rutas `/fonts/`; la suma de `os.path.getsize` de los
  4 woff2 en `assets/fonts/` es ≤ 200 KB; `PILA_SANS`/`PILA_MONO` empiezan por
  Inter/JetBrains Mono con respaldo; `ESCALA_TIPOGRAFICA` es exactamente
  {22, 20, 14, 12} con pesos {600, 600, 500/400, 500} y `tabular-nums`/`-0.02em`
  en sus niveles.
- `variantes_acento` parametrizada en ambos modos: cada par de la matriz AA
  (incluidos los nuevos: nivel 4 sobre `fondo_pagina`/`superficie`, texto del
  chip/toggle/popover, texto de los bloques NFPA sobre sus colores).
- `resolver_preferencia_binaria` + `texto_boton_tema`/`icono_boton_tema`
  (casos: ausente, inválido, `"system"` heredado, con y sin
  `prefers-color-scheme`).
- `tests/test_perfil_responsable.py`: `texto_chip`/`inicial_avatar`/
  `nombre_accesible_chip` (incluido «Sin responsable», mayúscula de inicial y
  nombre largo con elipsis + `title`).
- `texto_especifico_visible` («Corrosivo» → «Co», «OX» → «OX», «W» → «W»,
  vacío/`None`) y `descripcion_nfpa` (formato «·», «Específico» solo con
  dato, niveles ausentes como «sin dato», «NFPA 704 sin datos» cuando todo
  ausente).
- `tests/test_formatos.py` (ampliar): `resumen_rapido_ficha` para reactivo
  completo, reactivo sin fórmula, registro sin NFPA y material bibliográfico.

**Adaptaciones declaradas (nombres de prueba conservados, RNF-7):**

- `tests/test_pulido_interfaz.py`: `selector_tema*` → `boton_tema` (peso fijo,
  textos/tooltip), `selector_responsable*` → `perfil_responsable` (chip +
  popover, «Agregar» secundario compacto), ficha (resumen + cuadrícula), KPI
  (20 px/600), celdas y cabeceras (12/14 px), botones (36 px/6 px).
- `tests/test_tema_tokens.py` y `tests/test_tema.py`: 35 tokens de color se
  mantienen (paleta clara reajustada sin `#FFFFFF`), se añaden las variables
  de radio/fuentes; `ESTADOS_TEMA` binario; script sin `"system"`.
- `tests/test_tema_contraste.py`: matriz ampliada con los pares nuevos y los
  valores derivados del acento.
- `tests/test_trazabilidad_005.py` y matrices 002–004: referencias por nombre
  actualizadas (NFPA, ficha, selectores sustituidos).
- `tests/test_componentes_aislamiento.py`: sin cambios de reglas; en verde
  (`nfpa_badge`/`data_table_shell`/`marca` siguen con `var(--token, reserva)`;
  `boton_tema` y `perfil_responsable` son componentes de aplicación y no se
  añaden a la lista de aislados).

**Puerta:** `uv run pytest -q` en verde con al menos 895 pruebas existentes
(adaptadas) más las nuevas; ninguna tarea se cierra con tests en rojo.

**Validación de interfaz (T10):** Chrome real vía CDP (MCP no operativo),
escritorio 1280 y móvil 375 en ambos modos, con la copia aislada
`data/.dev/inventario.db`; evidencia `E-REF-*` y capturas en
`specs/006-refinamiento-visual/validacion-chrome-devtools.md` según RNF-10
(incluye 44 px visual móvil, truncado «Co» y separación de 2 px del NFPA);
al terminar, sin procesos ni WAL/SHM residuales y BD real intacta.
