# MEMORY.md — Inventario Laboratorio de Biofísica (IBE - UCV)

Memoria del proyecto entre sesiones. Máximo ~50 líneas; mantener solo estado y decisiones útiles.

## Estado actual
- Specs 001–005 cerradas y aprobadas por `@reviewer` (005 con Cambio 1; 895 pruebas al cerrar).
- **Spec 006 (refinamiento visual) cerrada tras T1–T10 + correcciones de revisión:** `uv run pytest -q` **1029 passed**; evidencia en `specs/006-refinamiento-visual/validacion-chrome-devtools.md` con claves `E-REF-01`..`E-REF-14` y **52 capturas** `E-REF-*` en `capturas/`. Correcciones del reviewer aplicadas: mono solo en valores (Fórmula/Etiqueta/Código) y no en `th`; NFPA 20×20 también en ficha; `-0.02em` en títulos/resumen; etiquetas de campo 12/500/secundario; peso 600 solo 22/20; pie del cajón al fondo; esqueleto móvil sin salto (diff 0); una sola instancia de popover por viewport (instancia sidebar/drawer + `dismissible` del cajón); avatar neutro; padding popover 16; reservas de color actualizadas; bloqueo desde ficha con aviso `role="alert"` dentro del modal (sin anidar cajón/popover); campo de alta del popover sin doble marco (marco solo en la raíz Radix, input interno sin borde/fondo).
- Revisión final del `@reviewer` cerrada; residuales `data/inventario.db-shm`/`data/inventario.db-wal` eliminados con autorización expresa (no los generó la suite). Pendiente: commit y despliegue en Raspberry Pi 4.
- BD real (solo lectura, intacta): 493 reactivos, 79 materiales, SHA-256 `f4aa23a67f90ea546b0c8a7e8b30a62bcf81f6dae7ff0bd48e1ef9612b4253e9`; Excel intacto `1618286eff75a6b585524dc86a038c9cb01d154900317fa912dca78cf8f12c39`. No dejar WAL/SHM ni `data/.dev` tras validar.
- `reflex run` en dev/preview usa `data/.dev/inventario.db` (rxconfig + `INVENTARIO_BD`); `--env prod` usa la BD real. No ejecutar `init_db()`/validación desde el cwd real.
- Validación con Chrome real vía CDP: MCP `chrome-devtools` no operativo en este entorno; se usó Chrome Windows headless (9222) + Node de Windows, servidor WSL en `localhost:3030`, móvil `mobile=false`; no es Raspberry Pi 4 física.

## Decisiones importantes
- Stack: Python 3.13, Reflex 0.12, SQLite WAL, SQLAlchemy 2.0 declarativo (sin `rx.Model`), `uv`; sin Docker; Excel de solo lectura.
- Spec 002: lógica pura en `consulta/*`; `EstadoConsulta`; componentes aislados; portales Radix tokenizados.
- Spec 003/006 tema: `tema.py` puro y único (`ACENTO_INSTITUCIONAL` en `branding.py = #1D4E89`); 35 tokens; paleta clara fría sin `#FFFFFF`/`#000000` (exención NFPA); variantes derivadas AA por mezcla 5 %; `--tema-*` en `:root`/`html.dark`; `ESTADOS_TEMA=("light","dark")`; script `theme` consolida sistema/ausente/inválido según `prefers-color-scheme`; wrapper `Storage.prototype` con try/catch; `fuentes_css()` con 4 woff2 en `/fonts/`.
- Spec 004: `models.py` (`stock_minimo`, HistorialCambio, Responsable), `db.migrar_esquema`, `escritura.py` único con commit, `gestion/*` puros, importación atómica, exportación `write_only`.
- Spec 005/006 UI: ficha única detalle/editar/descontar y resumen rápido + cuadrícula 2 columnas sin cajas; tabla `data_table_shell` con panel L2, elipsis y `max-width:0`; chip de perfil con popover controlado (`popover_responsable_abierto`, `elegir_responsable`); tema con `boton_tema` sol/luna; filtros sin caja; NFPA uniforme 20×20 (radio 4, gap 2, texto mono 12/400); componentes reutilizables (`marca`, `nfpa_badge`, `data_table_shell`, `historial`, `extensible_select`, `dialogo_confirmacion`, `alerta_stock`) sin importar `tema` y con `var(--token, reserva)`.
- Tokens de diseño (T1/T6): `ESCALA_TIPOGRAFICA` 22/20/14/12; `PILA_SANS=Inter,…`, `PILA_MONO="JetBrains Mono",…`; `RADIO_CONTROL=6px`, `RADIO_NFPA=4px`, `GAP_NFPA=2px`; `ESCALA_ESPACIADO=(8,12,16,24,32)`; alturas control 36/44 px; variables CSS de texto/pesos/espaciado/alturas.

## Aprendizajes y errores a evitar
- En Reflex 0.12: `custom_attrs` con eventos en `rx.el.*` usa `rx.Var(_js_expr="(event) => {...}")`; no interpolar `str(state_var)` dentro de `_js_expr` (se pierden dependencias/hooks); usar operaciones `Var` (`to_string().strip('"')` para números/0, `rx.cond`, comparaciones). `rx.popover.trigger` espera **un solo hijo** enfocable (botón nativo) y no un `<span>` con varios hijos; para foco usar `onOpenAutoFocus`/`onCloseAutoFocus` con `preventDefault`.
- Radix Themes pisa `font-family` en títulos/controles: sobrescribir `--default-font-family` y `--heading-font-family` en `:root,.radix-themes,body` y aplicar `var(--tema-fuente-sans)` a elementos UI; estilos mono inline conservan `--tema-fuente-mono`; cabeceras `th` nunca heredan mono de columna.
- Popover Radix dentro de `rx.drawer` (Vaul): usar estado `popover_responsable_instancia` (`sidebar`/`drawer`) para montar un solo `Popover.Content`, y `dismissible=rx.cond(abierto_drawer, False, True)` en el `rx.drawer.root` para que Escape/click fuera cierren solo el popover mientras está abierto y devuelva foco al chip (sin cerrar el cajón).
- Cuidado con CSS global de componente (`.perfil-responsable-opcion`) que puede pisar estilos inline dinámicos de Emotion; para estados activos usar regla de atributo `[aria-selected="true"]` con especificidad suficiente.
- Validación CDP: `waitFor` debe evaluar booleanos (no nodos DOM); el `fill` de inputs controlados necesita esperar el round-trip del estado antes de pulsar el botón; el esqueleto se observa bloqueando `window.WebSocket` en `Page.addScriptToEvaluateOnNewDocument`.
- No usar `pandas.read_excel(dtype=str)`; leer Excel con OpenPyXL. No usar `FileResponse`+`BackgroundTask` para temporales bajo Granian/pathsend: `StreamingResponse` y borrar al agotar el generador. `rx.download` solo URL relativa en `str`; URL absoluta con `rx.call_script` y `a.download`.
- Tests nunca tocan `data/inventario.db`: usar `tmp_path`, `db.RUTA_BD_POR_DEFECTO` y `db.fabrica_sesiones`; validar UI en copia aislada y revisar BD real solo lectura.
- No poner `min-width: 0` CSS en celdas de tabla (anula `ancho_minimo` de `data_table_shell`); `offsetParent` es `null` en portales fijos: usar `getBoundingClientRect().width > 0`.
- No dejar procesos `reflex run`/Chrome ni WAL/SHM/`data/.dev`/temporales al terminar.

## Próximo paso
- Commit de la spec 006 y despliegue en Raspberry Pi 4 con copia de seguridad e `init_db()`/migración (BD real pendiente). `scripts/seed_excel.py` exige autorización explícita. Mantener `data/` solo con `inventario.db` y el Excel original, sin WAL/SHM.
