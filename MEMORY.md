# MEMORY.md — Inventario Laboratorio de Biofísica (IBE - UCV)

Memoria del proyecto entre sesiones. Máximo ~50 líneas; mantener solo estado y decisiones útiles.

## Estado actual
- Spec 001 cerrada (T1–T10, RF-1…RF-26, revisión @reviewer aprobada).
- Spec 002 cerrada: T1–T10, `implementada`; revisión `APROBADO CON OBSERVACIONES` corregida.
- Spec 003 (modo claro/oscuro y selector): **T1–T10 completadas**, `implementada` y **cerrada sin observaciones pendientes** (2026-12-31): obs. 1 validada en copia aislada (BD vacía y BD corrupta) en Chrome real/CDP → `E-TEMA-11` en `specs/003-modo-claro-oscuro/validacion-chrome-devtools.md`; obs. 2 (medición en Pi 4) cerrada como aceptación documentada del usuario. 16 capturas nuevas `E-TEMA-11-*.png` (55 en total). `uv run pytest -q`: **590 passed**; `uv run reflex compile` OK; evidencia `E-TEMA-01`…`E-TEMA-11`.
- BD real en solo lectura (`mode=ro`, sin escrituras): 493 reactivos (Estantes 198, Nevera 263, Mesón 3 central 32), 79 bibliográficos, 10 categorías. Excel intacto (SHA-256 `1618286eff75a6b585524dc86a038c9cb01d154900317fa912dca78cf8f12c39`).
- Validación de interfaz con Chrome real vía CDP; MCP `chrome-devtools` no operativo. Limitaciones: móvil emulado `mobile=false`; rendimiento medido en WSL2 + Chrome headless, no en Raspberry Pi 4 física.

## Decisiones importantes
- Stack: Python 3.13, Reflex 0.12, SQLite WAL, SQLAlchemy 2.0 declarativo (sin `rx.Model`), `uv`; sin Docker; Excel de solo lectura; 493/79 son referencias.
- Spec 002: lógica pura en `inventario_ibe/consulta/*`; estado `EstadoConsulta` en `estado.py`; componentes reutilizables aislados; `cargar_inventario` recarga ambas secciones; portales Radix tokenizados.
- Spec 003: `inventario_ibe/tema.py` puro sin `rx`; 29 tokens claro/oscuro (slate oscuro), NFPA fijo + neutros de ausencia adaptables; `variables_css()` en `:root`/`html.dark`; `script_tema_inicial()` en `<head>` vía `rx.App(head_components=[style, script])` (después de precarga de Reflex y antes de React), sanea `localStorage["theme"]` y tolera almacenamiento bloqueado.
- Selector propio `radiogroup`/`radio` con `rx.color_mode`/`set_color_mode`, roving tabindex, flechas/Enter/Espacio, dos señales visuales y `role=status`; `layout.py` con placa de logos clara solo en `html.dark`; `estado.py` sin cambios para tema; ficha modal `rx.dialog` de Radix Themes.

## Aprendizajes y errores a evitar
- `custom_attrs` con eventos en `rx.el.*`: usar `rx.Var(_js_expr="(event) => { ... }")`, no `EventSpec`; `.strip()` sobre Var numérica requiere `String(...)`; no usar `style=rx.cond(...)` completo con diccionarios; `rx.foreach` anidado exige tipos anotados.
- Leer SQLite WAL con `mode=ro` puede tocar `-shm`; nunca hacer `commit` desde consulta. Para rendimiento usar `--env prod` (single-port), no `--env preview`.
- `rx.theme(appearance=...)` no aplica en Reflex 0.12; los portales Radix se estilizan explícitamente con `var(--tema-..., reserva)`.
- Spec 003/T8–T9: la precarga de Reflex deja la clase cruda de `localStorage["theme"]` inválido en `<html>` si no se retira; el shorthand CSS `border` anula `border-color`; el fallback de logo necesita texto oscuro en la placa clara de `html.dark`; el `✓` del selector debe ir absoluto y el texto `nowrap`; el cambio de tema es solo cliente (sin BD/red).
- Fallo solo de escritura de `localStorage`: envolver `Storage.prototype.setItem` (idempotente, `try/catch`) y enmascarar a `"system"` la lectura de un `"theme"` inválido en `Storage.prototype.getItem` para evitar el `console.error` del proveedor React de Reflex cuando el saneo no puede persistir.
- `scripts/seed_excel.py` reemplaza tablas y exige autorización explícita; los assets y el Excel original nunca se modifican.

## Próximo paso
- Spec 003 cerrada y sin observaciones pendientes (validación aislada de vacío/fallo en `E-TEMA-11`; medición en Pi 4 aceptada documentadamente por el usuario). Siguiente: definir la próxima spec funcional (p. ej. exportación `.xlsx`, CRUD con trazabilidad o desplegables extensibles). Cualquier recarga de la BD que reemplace registros requiere autorización explícita.
