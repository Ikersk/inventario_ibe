# Plan 005 — Pulido visual de la interfaz

Parte de `specs/005-pulido-interfaz/spec.md` (aprobada). Solo capa de presentación:
sin lógica de negocio, sin esquema ni BD, sin `data/inventario.db` real ni el Excel,
sin dependencias nuevas, sin Docker; `branding.py`, `assets/` y `rxconfig.py`
intactos. La precedencia de 005 sobre los detalles visuales de 002–004 está
declarada en la spec y este plan la materializa.

## Archivos y responsabilidades

| Archivo | Responsabilidad en 005 | RF |
|---|---|---|
| `inventario_ibe/tema.py` | Retira `placa_logos_fondo` y añade `superficie_tarjeta` (recuento neto 35); valores claro/oscuro con pares AA. Sin cambios en la lógica de preferencia ni en el script inicial. | RF-1, RF-17, RNF-2 |
| `inventario_ibe/consulta/formato.py` | Agrupación pura de la ficha en secciones (`secciones_detalle_reactivo`, `secciones_detalle_biblioteca`), predicado `tiene_datos_nfpa` y ayudante `resumen_rango` para la redacción única de paginación. `bloques_detalle_*` se conserva como fuente de datos intacta. | RF-8, RF-10, RF-14 |
| `inventario_ibe/estado.py` | Campo `ficha_modo` («detalle»/«editar»/«descontar»); handlers de editar/descontar desde la ficha cambian de raíz; cierre total tras confirmar con éxito; títulos accesibles por modo; `_fila_reactivo_vista` añade `nfpa_presente`; `ficha_bloques` pasa a `ficha_secciones`; `resumen_historial` usa la redacción única. | RF-7, RF-8, RF-10, RF-14 |
| `inventario_ibe/components/esqueleto.py` (nuevo) | Patrón único de esqueleto: `esqueleto_inventario()` (fila KPI + filtros + tabla) y `esqueleto_historial()` (lista), tokenizado, con anuncio accesible sr-only en español. | RF-12, RF-18 |
| `inventario_ibe/components/kpi.py` | Icono opcional (`rx.icon`, decorativo), fondo `superficie_tarjeta` con borde fino, activa con relleno suave + borde completo sin cambio de peso; cifras tabulares (ya presentes, se conservan). | RF-1, RF-3, RF-4, RF-13 |
| `inventario_ibe/components/data_table_shell.py` | Panel contenedor de nivel 2 alrededor de tabla y paginación; cabeceras estilizadas; columnas ajustadas al contenido con sobrante a la principal; una línea con elipsis por columna; chevron estático de pista; paginación «Mostrando X–Y de N» con cifras tabulares. Sigue aislado (tokens con reserva, sin importar `tema`). | RF-1, RF-5, RF-6, RF-13, RF-14 |
| `inventario_ibe/components/ficha_detalle.py` | Recibe secciones (no bloques planos); título accesible dinámico; sin `dialog.description`; acciones de la ficha neutras; contenidos alternativos (editar/descontar) dentro de la misma raíz modal; foco gestionado por modo. | RF-7, RF-8, RF-9, RF-11 |
| `inventario_ibe/components/formulario.py` | Se divide en `cuerpo_formulario()` (campos + botones, reutilizable) y `dialogo_formulario()` (raíz propia solo para creación desde «+ Nuevo»); «Guardar» primario; sin descripción obvia. | RF-2, RF-7, RF-9 |
| `inventario_ibe/components/descuento.py` | Pasa de diálogo propio a `cuerpo_descuento()` incrustado en la raíz de la ficha; «Aplicar» primario; sin descripción obvia; foco al campo de cantidad. | RF-2, RF-7, RF-9 |
| `inventario_ibe/components/dialogo_confirmacion.py` | Botón de acción «Eliminar» con tratamiento de peligro (primario del diálogo); sin cambios de comportamiento Radix (limitación de clic fuera documentada). | RF-2, RF-11, RNF-4 |
| `inventario_ibe/components/importar.py` | Primario relleno por paso activo: «Validar archivo» (selección), «Confirmar importación» (resumen), «Elegir otro archivo» (error); textos actuales intactos; sin descripción obvia. | RF-2, RF-9 |
| `inventario_ibe/components/historial.py` | Ausentes «—» (antes «Sin dato»); entradas sin borde izquierdo de acento; campos de una línea con elipsis y valor completo en `title`; paginación con la redacción única y cifras tabulares. | RF-5, RF-13, RF-14, RF-19 |
| `inventario_ibe/components/selector_responsable.py` | Sin texto duplicado bajo el select; campo arriba y «Agregar» secundario a ancho completo debajo. | RF-9, RF-15 |
| `inventario_ibe/components/filtros.py` | «Limpiar filtros» pasa a secundario con borde neutro; nuevo `grupo_interruptores(...)` que empaqueta los dos interruptores en un contenedor horizontal común. | RF-2, RF-16 |
| `inventario_ibe/components/layout.py` | Retiro de la placa de logos: se eliminan las reglas `html.dark .placa-logos` y `html.dark .placa-logos [data-marca-fallback]`; los logos se muestran con tamaño consistente, `object-fit: contain` y contenedor transparente; el texto de respaldo conserva su color base de token. | RF-17 |
| `inventario_ibe/paginas/reactivos.py`, `biblioteca.py`, `historial.py`, `consulta.py` | Barra de acciones con primario único e iconos; KPIs con iconos; filtros agrupados; esqueleto en carga (contenido real oculto, incluida la fila KPI); ficha unificada con los cuerpos alternativos; pliegue 1280×800. | RF-2, RF-3, RF-7, RF-16, RF-18, RF-20 |
| `tests/…` | Adaptación de aserciones (nombres conservados) + pruebas nuevas; ver «Estrategia de tests». | RNF-7 |

`alerta_stock.py`, `selector_tema.py`, `extensible_select.py`, `marca.py`,
`nfpa_badge.py`, `db.py`, `models.py`, `escritura.py`, `gestion/*`, `consulta/filtros.py`
y `scripts/*` no se tocan (salvo `filtros.py` solo si su resumen necesitara ajuste de
redacción; hoy ya emite «Mostrando X–Y de N»).

## Funciones puras

Ninguna función nueva depende de la fecha: el pulido no introduce lógica temporal y
los flujos de bitácora existentes (que usan `datetime.now()` en `estado.py`) quedan
intactos, por lo que **no se añade ningún parámetro `hoy`**.

- `consulta/formato.py::tiene_datos_nfpa(salud, inflamabilidad, reactividad, especifico) -> bool`
  — `True` si alguno de los cuatro valores no es `None` ni cadena vacía tras
  recortar. Decide indicador de cuatro cuadros frente a «—» limpio (RF-10).
- `consulta/formato.py::secciones_detalle_reactivo(registro) -> list[dict]` —
  devuelve `[{"titulo": str, "bloques": [(etiqueta, valor), …]}]` en el orden
  «Identificación» / «Stock y ubicación» / «Seguridad NFPA 704» / «Observaciones»,
  reutilizando `bloques_detalle_reactivo` (fuente de datos intacta) y repartiendo sus
  17 bloques entre secciones; omite las secciones cuyo registro no tenga ningún dato
  presente y siempre incluye «Identificación». «Sin dato» solo aparece como valor de
  campos sueltos ausentes dentro de secciones visibles (RF-8).
- `consulta/formato.py::secciones_detalle_biblioteca(libro) -> list[dict]` — una
  única sección «Identificación» con los 5 bloques (RF-8).
- `consulta/formato.py::resumen_rango(inicio: int, fin: int, total: int) -> str` —
  `"Mostrando {inicio}–{fin} de {total}"` o `"0 resultados"` si `total == 0`;
  redacción única compartida por la tabla y el historial (RF-14; hoy el historial
  emite «Total de N», que se sustituye).
- `estado.py::_fila_reactivo_vista(fila)` (ya pura, se amplía) — añade la clave
  `nfpa_presente: bool` con `tiene_datos_nfpa`, para que el render con `Var` solo
  ramifique sobre un booleano ya calculado (RF-10).

## Algoritmo en pseudocódigo

**Ficha unificada con modos (RF-7).** Estado:

```
ficha_modo ∈ {"detalle", "editar", "descontar"}   # nuevo; "detalle" por defecto

abrir_formulario_editar_ficha():
    exigir_responsable_activo()          # igual que hoy (RF-4 de 004)
    formulario_campos ← precargar registro de la ficha
    ficha_modo ← "editar"                # la ficha sigue abierta: misma raíz
    enfocar("formulario-campo-nombre")    # script cliente tras repintar

abrir_descuento_ficha():
    exigir_responsable_activo()
    descuento_* ← preparar desde la fila
    ficha_modo ← "descontar"
    enfocar("descuento-cantidad")

cancelar_accion():                        # botón Cancelar / Escape / clic fuera
    si ficha_modo == "editar": limpiar estado formulario
    si ficha_modo == "descontar": limpiar estado descuento
    ficha_modo ← "detalle"                # recupera la ficha
    enfocar("ficha-encabezado")           # título accesible original restaurado

guardar_formulario() con éxito (modo "editar"):
    escribir + bitácora (sin cambios)
    ficha_abierta ← False; ficha_modo ← "detalle"   # cierra del todo → tabla

aplicar_descuento_ui() con éxito:
    descontar + bitácora (sin cambios)
    ficha_abierta ← False; ficha_modo ← "detalle"   # cierra del todo → tabla

pedir_eliminacion_ficha():
    ficha_abierta ← False                  # el detalle se cierra ANTES
    eliminacion_abierto ← True            # raíz alert_dialog distinta (004)
```

Render de la única raíz (`paginas/reactivos.py` y `biblioteca.py`):

```
dialogo_ficha.abierta = ficha_abierta
dialogo_ficha.aria_label = ficha_titulo_accesible:
    "detalle"    → ficha_titulo (nombre o título del registro)
    "editar"     → "Editar reactivo" | "Editar material"
    "descontar"  → "Descontar consumo"
contenido = según ficha_modo:
    "detalle"    → secciones de la ficha + acciones neutras
    "editar"     → cuerpo_formulario()
    "descontar"  → cuerpo_descuento()
```

La importación conserva su raíz propia (nunca se abre desde la ficha) y la
eliminación su `alert_dialog`; en ningún momento hay dos raíces abiertas.

**Enfoque de controles.** `enfocar(id)` = `rx.call_script` con
`setTimeout(() => { const el = document.getElementById(id); el && el.focus(); }, 60)`
tras el repintado; al volver a «detalle» se enfoca el encabezado de la ficha
(`tab_index=0`), que restaura el contexto sin depender del botón origen.

**Ajuste de columnas y elipsis (RF-5).**

```
tabla: table-layout: auto; width: 100%
celda de texto: white-space: nowrap; overflow: hidden; text-overflow: ellipsis
columnas estrechas (fórmula, stock, NFPA, chevron): width: 1%; white-space: nowrap
columna principal (Nombre/Título): sin width → absorbe el sobrante
nombre: dos líneas apiladas (nombre + etiqueta secundaria), cada una con elipsis
chevron final: width: 1%; aria-hidden; visible también en móvil (prioritaria)
```

**Esqueleto (RF-18).**

```
si vista_en_carga:
    mostrar esqueleto (bloques superficie_alterna + borde, sin animación decorativa)
    ocultar contenido real (título/barra/KPIs/filtros/tabla o lista)
    anuncio sr-only "Cargando el inventario…" / "Cargando el historial…"
si no:
    mostrar contenido real (la estructura ya ocupó su lugar: sin salto)
```

## Interfaz (firmas nuevas o modificadas)

```python
# kpi.py
tarjeta_kpi(etiqueta, conteo, activa, *, on_click, icono: str | None = None)

# data_table_shell.py
@dataclass(frozen=True)
class ColumnaTabla:
    clave: str; etiqueta: str; monoespaciada: bool = False
    prioritaria_movil: bool = False; ancho: str | None = None
    una_linea: bool = True          # elipsis de una línea (RF-5)
data_table_shell(..., pista_estatica: bool = True)

# ficha_detalle.py
ficha_detalle(abierta, modo, secciones, *, titulo, etiqueta_accesible,
              on_open_change, id_foco, alerta=None,
              contenido_editar=None, contenido_descontar=None,
              on_editar=None, on_descontar=None, on_eliminar=None)

# formulario.py
cuerpo_formulario() -> rx.Component      # incrustable en la raíz de la ficha
dialogo_formulario() -> rx.Component     # raíz propia para «+ Nuevo»

# descuento.py
cuerpo_descuento() -> rx.Component       # incrustable; sin rx.dialog.root

# filtros.py
grupo_interruptores(riesgo, on_riesgo, stock, on_stock) -> rx.Component

# esqueleto.py (nuevo)
esqueleto_inventario() -> rx.Component
esqueleto_historial() -> rx.Component
```

Iconos (Lucide vía `rx.icon`, ya usado en `selector_tema.py`), propuesta sujeta a
disponibilidad del set incluido: `plus` («+ Nuevo»), `upload` («Importar .xlsx»),
`download` («Exportar .xlsx»), `flask-conical` (Total de reactivos), `package`
(Estantes), `snowflake` (Nevera), `table` (Mesón 3 central), `book-open` (Total de
Biblioteca), `chevron-right` (pista de fila). Todos decorativos con
`aria-hidden="true"`; si un nombre no existiera en el set incluido se sustituye por
el más próximo sin añadir dependencias.

## Decisiones justificadas (con alternativa descartada)

1. **Una sola raíz modal para ficha/editar/descontar** dirigida por `ficha_modo`.
   *Descartada:* mantener tres raíces y cerrar la ficha antes de abrir la acción
   (comportamiento heredado de 004) — la spec RF-7 exige reemplazo en la misma raíz
   para Editar/Descontar con título accesible y foco nuevos; además elimina el
   solapamiento actual del descuento sobre la ficha.
2. **Intercambio de tokens 35→35:** retirar `placa_logos_fondo` y añadir
   `superficie_tarjeta`. *Descartadas:* (a) añadir sin retirar (recuento 36, más
   superficie huérfana de la placa retirada); (b) reutilizar `superficie` para las
   tarjetas KPI — RF-1 exige tres niveles distinguibles y RNF-2 prevé pares AA
   nuevos; en modo claro la diferencia es el borde fino y en oscuro además el tono.
3. **Chevron como pista estática de fila clicable** (celda final estrecha,
   decorativa). *Descartada:* teñir el nombre con el color de acento — cargaría el
   color de un significado que no tiene (no es un enlace) y rompe «color solo con
   significado».
4. **`table-layout: auto` + celdas de una línea con `width: 1%` en columnas
   estrechas.** *Descartada:* mantener `table-layout: fixed` — reparte anchos iguales,
   obliga a envolver celdas y contradice RF-5.
5. **Esqueleto en módulo propio (`esqueleto.py`) con contenido real oculto.**
   *Descartada:* conservar los textos «Cargando el inventario…» visibles — provocan
   salto de layout y RF-18 exige un único patrón que refleje la estructura final;
   el texto pasa a sr-only como anuncio accesible.
6. **`nfpa_presente` precalculado en la preparación de filas.** *Descartada:*
   decidir en el render con una función pura — el render itera `Var` de diccionarios
   y no puede invocar funciones Python; la preparación de filas ya es el lugar
   establecido para datos derivados de presentación.
7. **Importación sin cambios de flujo:** mismos textos y mismos pasos; solo se
   ajusta qué botón lleva el estilo primario en cada paso. *Descartada:* rediseñar
   los pasos — la spec fija los textos actuales como cerrados.
8. **Respaldo de logos con su color base.** Al retirar la placa se elimina la regla
   `html.dark .placa-logos [data-marca-fallback]` (que recoloreaba con
   `fondo_pagina`); el fallback de `marca.py` ya usa `texto_principal`, AA en ambos
   modos. *Descartada:* introducir una regla nueva de recoloreo — innecesaria.
9. **Redacción única de paginación vía `resumen_rango`.** El historial hoy emite
   «Total de N»; pasa a «Mostrando X–Y de N» (override declarado en la spec).
   *Descartada:* dejar «Total de N» en el historial — RF-14 exige un único texto.
10. **Las tarjetas de categoría de Biblioteca sin icono** y «Total de Biblioteca»
    con icono, según decisión del usuario; la fila queda coherente porque las
    categorías comparten estilo entre sí. *Descartada:* iconos por categoría —
    ruido decorativo y sin significado estable por categoría.

## Estrategia de tests (`uv run pytest -q`, base 836 en verde)

- **`tests/test_tema.py` y `tests/test_tema_tokens.py`** (nombres conservados):
  recuento 35 tras el intercambio, ausencia de `placa_logos_fondo` en
  `TOKENS_TEMA`/`PALETA_CLARA`/`PALETA_OSCURA`, presencia de `superficie_tarjeta`
  en ambos modos y ausencia de referencias al token retirado en componentes y
  páginas. → RF-1, RF-17, RNF-2.
- **`tests/test_tema_contraste.py`** (ampliado): pares AA nuevos —
  `texto_principal` y `texto_secundario` sobre `superficie_tarjeta` (≥4.5),
  `acento`, `borde_fuerte` y `anillo_foco` frente a `superficie_tarjeta` (≥3), en
  claro y oscuro; se conserva la matriz de 003. → RF-1, RNF-2.
- **`tests/test_formatos.py`** (nombres conservados, aserciones adaptadas):
  `tiene_datos_nfpa` (todos ausentes → False; parcial → True),
  `secciones_detalle_reactivo` (orden de secciones, «Identificación» siempre,
  secciones vacías omitidas, «Sin dato» solo en secciones visibles),
  `secciones_detalle_biblioteca` (una sección) y `resumen_rango`. → RF-8, RF-10,
  RF-14.
- **`tests/test_estado_gestion.py`** (nombres conservados, aserciones adaptadas):
  `ficha_modo` y handlers (editar/descontar desde la ficha no abren segunda raíz;
  cancelar vuelve a «detalle»; «Guardar»/«Aplicar» con éxito cierran la ficha
  completa), títulos accesibles por modo, «Eliminar»/«Aplicar»/«Guardar» y textos
  de importación intactos, `nfpa_presente` en las filas y `resumen_historial` con
  la redacción única. → RF-2, RF-7, RF-10, RF-14.
- **`tests/test_pulido_interfaz.py` (nuevo):** invariantes de componentes —
  tarjeta KPI con icono decorativo, borde fino y sin cambio de peso al activarse;
  `data_table_shell` con panel contenedor, cabeceras estilizadas, elipsis de una
  línea, chevron decorativo y paginación «Mostrando X–Y de N» con tabulares;
  historial con «—», sin borde izquierdo de acento y campos de una línea;
  `selector_responsable` sin texto duplicado y con «Agregar» apilado secundario;
  `grupo_interruptores` con ambos interruptores del mismo tamaño; esqueleto con
  anuncio accesible y tokens; ficha sin `dialog.description` y acciones neutras;
  importación con primario por paso; `limpiar_filtros` secundario. → RF-1 a RF-19
  (los visuales no cubiertos por otras suites).
- **`tests/test_componentes_aislamiento.py`** debe seguir en verde sin cambios de
  disciplina: `data_table_shell` y demás reutilizables siguen usando
  `var(--token, reserva)` sin importar `tema`. → RNF-7.
- **`tests/test_trazabilidad_005.py` (nuevo):** matriz RF/RNF ↔ prueba o
  verificación documentada (incluye los RF puramente visuales verificados por
  CDP). → RNF-7, RNF-10.
- **Adaptaciones permitidas sin debilitar cobertura** (lista de la spec, RNF-7):
  `test_formatos.py`, `test_estado_gestion.py`, `test_tema.py`,
  `test_tema_tokens.py`, `test_tema_contraste.py`, `test_trazabilidad_002.py`,
  `test_trazabilidad_003.py`, `test_trazabilidad_004.py`, `test_filtros.py`
  (solo si toca el resumen); se conservan los nombres de prueba existentes.

La verificación de interfaz (RF visuales, RNF-10) se hace con Chrome real vía CDP
en copia aislada con BD copia (nunca contra `data/inventario.db` real):
escritorio 1280 y móvil 375, claro y oscuro, 0 diálogos anidados, 0 textos
cortados, 0 errores de consola, 0 desplazamiento horizontal, pliegue 1280×800 y
no-salto de carga comparando posición/instantánea antes y después del esqueleto;
evidencia con claves `E-PUL-*` en `specs/005-pulido-interfaz/`.

## Cambio 1 — Correcciones de layout post-validación

Enmienda aprobada a la spec 005 (RF-2, RF-3, RF-5, RF-16, RF-18, RF-19, RF-20,
RNF-3). El resto de este plan sigue vigente; donde esta sección contradiga las
descripciones anteriores de `historial.py`, `esqueleto_historial` y el botón
«+ Nuevo» (tablas de archivos, interfaces y decisiones), **prevalece esta**.

### Enfoque técnico por punto

**1. Proporciones y anchos mínimos de columna (`data_table_shell.py` + páginas) —
RF-5, RNF-3.**

Causa del defecto: hoy todas las columnas no principales llevan `ancho="1%"` y la
principal absorbe el resto, de modo que en escritorio Nombre ocupa casi todo el
ancho y Fórmula, Zona y ubicación, Stock y NFPA 704 quedan comprimidas al mínimo
(el badge NFPA se aplasta). Cambio:

- `ColumnaTabla` añade `proporcion: str | None = None` y `ancho_minimo: str | None
  = None`; se conservan `ancho` y `principal`, pero `principal` ya no absorbe todo
  el sobrante. `_estilo_celda` aplica en `th` y `td` `width: proporcion` (o
  `ancho`) y `min_width: ancho_minimo`. Cuando una tabla declara `proporcion` en
  todas sus columnas de contenido, entra en modo «proporción» y deja de usar el
  `ancho="1%"` de las columnas estrechas.
- Reactivos: Nombre ~32 % (mín. 10rem), Fórmula ~14 % (mín. 6rem), Zona y ubicación
  ~26 % (mín. 10rem), Stock ~12 % (mín. 6.5rem, `tabular=True`), NFPA 704 ~12 %
  (mín. 11rem: 4 cuadros de 1.875rem + 3 huecos de 2 px + padding de celda) y
  chevron ~4 % (mín. 2.5rem).
- Biblioteca: Título 32 %, Autor 21 %, Categoría 17 %, Código 11 %, Estado de
  préstamo 15 % (mín. 8rem) y chevron 4 % (mín. 2.5rem), con mínimos análogos. Ajuste
  de C5 sobre la orientación inicial 34/22/18/12/14: las proporciones de contenido
  suman 96 % para reservar el 4 % del chevron y que «Estado de préstamo» no se corte
  (ver `E-PUL-11`).
- `_celda_pista` (chevron) pasa de `width: 1%` fijo a `width: 4%` con
  `min-width: 2.5rem`, para que en escritorio ocupe su parte del ancho.
- `table-layout: auto` se mantiene: el navegador respeta `width` porcentual como
  preferencia y `min-width` como suelo; a 1280 px ninguna columna baja de su mínimo
  ni un encabezado se parte. El panel `.rx-dt-panel` ya tiene `overflow-x: auto`:
  en 375 px, cuando la suma de mínimos supera el panel, la tabla se desplaza
  horizontalmente dentro de él (scroll controlado, RNF-3) sin desplazar la página;
  las columnas no prioritarias siguen ocultas a ≤768 px (`rx-dt-opcional`) y las
  prioritarias (Nombre, Stock, NFPA + chevron) conservan su `min-width`.

**2. Grupo compacto de interruptores (`filtros.py::grupo_interruptores`) — RF-16.**

Causa: la regla `.filtro-grupo-interruptores > * { flex: 1 1 10rem; }` estira cada
interruptor y reparte todo el ancho, abriendo un hueco grande entre ambos. Cambio:
quitar el crecimiento (`flex: 0 0 auto`), fijar `gap: 0.5rem` reducido,
`align_items: center` y `justify-content: flex-start`, manteniendo `flex-wrap:
wrap` para que en anchos estrechos se apilen sin estirarse (se conserva la regla
responsive a ≤768 px y las áreas táctiles de 44×44 px de cada interruptor).

**3. Botón primario «Nuevo» con icono (`paginas/reactivos.py`, `biblioteca.py`) —
RF-2, RF-3.**

El texto visible del primario pasa de «+ Nuevo» a «Nuevo», manteniendo
`rx.icon("plus")` decorativo (`aria-hidden="true"`) a su izquierda; el «+»
textual desaparece. Solo cambia el texto del botón en las dos páginas que lo
muestran (Historial no tiene primario) y su docstring/reseña.

**4. Historial como tabla compacta (`historial.py`, `esqueleto.py`) — RF-5, RF-18,
RF-19, RF-20.**

- `historial.py` deja de renderizar `rx.el.ol` + `_entrada_historial` y pasa a una
  tabla compacta reutilizando `data_table_shell` (componente aislado ya existente:
  panel de nivel 2, cabeceras estilizadas, elipsis de una línea, paginación
  «Mostrando X–Y de N», estado vacío y `aria-label` de tabla):
  `columnas = [ColumnaTabla("fecha_hora", "Fecha y hora", tabular=True, una_linea=True,
  proporcion="16%", ancho_minimo="7rem"), ColumnaTabla("responsable", "Responsable",
  proporcion="16%"), ColumnaTabla("tipo_accion", "Acción", proporcion="12%"),
  ColumnaTabla("registro", "Registro", proporcion="26%"),
  ColumnaTabla("impacto", "Impacto", proporcion="30%")]`;
  `on_row_click=None` (las filas del historial no son clicables: así
  `pista_estatica` no añade chevron ni las filas entran en el orden de tabulación),
  `clave_id="id"`, `render_celda` opcional envolviendo el valor en un `span` con
  `title` del valor completo y texto con elipsis (valor completo accesible por
  tooltip y por el `title`). `pagina`, `total_paginas`, `total`, `resumen`,
  `on_pagina_anterior`/`on_pagina_siguiente` se alimentan de los parámetros que ya
  recibe `historial(...)`; su firma pública se conserva compatible (mismos
  argumentos; `etiqueta_lista` pasa a ser el `etiqueta_tabla` de la tabla). Los
  estados `cargado`/`error` (con «Reintentar») y el vacío siguen gestionados por
  `historial()`; se elimina `.historial-entrada` y su borde izquierdo; «—» y
  tabulares ya aplicados se conservan.
- `estado.py::_fila_historial_vista` ya devuelve `id`, `fecha_hora`,
  `responsable`, `tipo_accion`, `registro` e `impacto`: no requiere cambios.
- `esqueleto.py::esqueleto_historial` cambia las 4 `_entrada_esqueleto` apiladas
  por el esqueleto de la tabla compacta: panel de nivel 2 con fila de cabecera de
  5 bloques y 5–6 filas de 5 celdas con la misma proporción de columnas que la
  tabla real, manteniendo el anuncio sr-only «Cargando el historial de cambios…»
  y sin salto al llegar los datos (RF-12, RF-18).
- Pliegue (RF-20): Historial muestra título, barra de acciones e inicio de la tabla
  con cabecera y primera fila; la tabla compacta ocupa menos altura que la lista.

**Interfaz (firmas del Cambio 1):**

```python
# data_table_shell.py
@dataclass(frozen=True)
class ColumnaTabla:
    ...  # campos actuales
    proporcion: str | None = None
    ancho_minimo: str | None = None

# historial.py: firma pública compatible; el interno pasa a data_table_shell
historial(filas, *, cargado=True, error=None, pagina=1, total_paginas=1, total=None,
          resumen=None, hay_anterior=False, hay_siguiente=False,
          on_anterior=None, on_siguiente=None, on_reintentar=None,
          mensaje_vacio=..., etiqueta_lista="Historial de cambios")
# `etiqueta_lista` se pasa como `etiqueta_tabla` a `data_table_shell`

# filtros.py
grupo_interruptores(...)   # gap fijo 0.5rem, sin flex-grow; misma firma
```

### Decisiones justificadas (Cambio 1, con alternativa descartada)

- **D-C1. Reutilizar `data_table_shell` para el historial.** *Descartada:*
  implementar en `historial.py` una `<table>` propia duplicando los estilos del
  shell — duplicaría el mantenimiento y las cabeceras/elipsis podrían divergir de
  las otras dos tablas, contra RF-19 («cabeceras idénticas en estructura en las
  tres tablas»). *Contrapartida asumida:* se adaptan las pruebas que inspeccionan
  el árbol de `historial()` conservando sus nombres.
- **D-C2. Proporciones porcentuales + `ancho_minimo` por columna**, manteniendo
  `table-layout: auto`. *Descartadas:* (a) `table-layout: fixed` con anchos fijos —
  no deja que el contenido ajuste y vuelve a recortar en otros anchos; (b) mantener
  `width: 1%` y solo añadir `min-width` a las columnas estrechas — `auto` sigue
  dando el sobrante a la principal y la tensión no se resuelve.
- **D-C3. Quitar `flex: 1 1 10rem` a los hijos del grupo de interruptores** (sin
  estiramiento, gap fijo reducido). *Descartada:* reducir solo el `gap` manteniendo
  `flex: 1` — los hijos siguen repartiéndose el ancho y la separación visual
  persiste.
- **D-C4. Texto «Nuevo» con icono `plus` (sin «+» textual).** *Descartada:* dejar
  «+ Nuevo» y quitar el icono — el icono comunica la acción y es la decisión del
  usuario; además evita «+ + Nuevo» al añadir el icono.

### Estrategia de tests (Cambio 1)

- **`tests/test_pulido_interfaz.py`** (nombres conservados, aserciones adaptadas):
  - «+ Nuevo» → «Nuevo» en las 3 aserciones del primario (líneas 493, 512 y 665:
    la del botón en fuente y las de ausencia en Historial pasan a comprobar
    «Nuevo» en la barra y la ausencia del «+» textual).
  - Nuevas aserciones: `ColumnaTabla.proporcion`/`ancho_minimo` y `_estilo_celda`
    con `width`/`min_width`; ninguna columna de Reactivos/Biblioteca usa
    `ancho="1%"`; la columna NFPA tiene `ancho_minimo` ≥ tamaño del badge.
  - `grupo_interruptores`: `gap` fijo reducido y ausencia de `flex: 1`/`flex_basis`
    en los hijos.
  - Historial: tabla con `data_table_shell` (cabeceras «Fecha y hora»,
    «Responsable», «Acción», «Registro», «Impacto»), sin `rx.el.ol` ni
    `historial-entrada`/`border-left`, «—» y tabulares; `esqueleto_historial` con
    cabeceras de 5 columnas.
- **`tests/test_estado_gestion.py`**: adaptar las 2 aserciones de «+ Nuevo»
  (líneas 1815 y 2538) a «Nuevo», conservando los nombres de prueba (y el
  comentario de la línea 393 si se quiere coherencia).
- **`tests/test_trazabilidad_005.py`**: actualizar las filas de RF-2, RF-3, RF-5,
  RF-16, RF-18, RF-19, RF-20 y RNF-3 a las pruebas/verificaciones enmendadas.
- **`tests/test_componentes_aislamiento.py`** sigue en verde sin cambios:
  `historial.py` puede importar `data_table_shell` (componente aislado, no está en
  la lista de módulos prohibidos) y `data_table_shell` sigue sin importar nada del
  proyecto.
- **Cobertura no se debilita:** los nombres de prueba se conservan; las aserciones
  de «+ Nuevo» se sustituyen por equivalentes de «Nuevo» + icono (no se eliminan) y
  las de historial por las de tabla compacta.
- **Verificación Chrome/CDP (RNF-10)** en copia aislada: escritorio 1280 con las 5
  columnas completas (encabezados y badge NFPA sin recorte), 375 px con scroll
  interno del panel y página sin scroll horizontal, interruptores juntos, botón
  «Nuevo» con icono y Historial como tabla compacta; capturas nuevas `E-PUL-11`,
  `E-PUL-12`, …
