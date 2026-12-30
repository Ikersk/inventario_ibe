# MEMORY.md — Inventario Laboratorio de Biofísica (IBE - UCV)

Memoria del proyecto entre sesiones. Máximo ~50 líneas; mantener solo estado y decisiones útiles.

## Estado actual
- Spec 001 cerrada (T1–T10, RF-1…RF-26, revisión @reviewer aprobada).
- Spec 002 cerrada: T1–T10, `implementada`; revisión `APROBADO CON OBSERVACIONES` corregida.
- Spec 003 (modo claro/oscuro y selector): **T1–T10 completadas** y spec marcada como `implementada`; revisión final de @reviewer: **APROBADO CON OBSERVACIONES** (sin bloqueantes, ajustes documentales aplicados). `uv run pytest -q`: **590 passed** (583 previas + 5 de `tests/test_trazabilidad_003.py` + 2 de correcciones en `tests/test_tema.py`); `uv run reflex compile` OK. Evidencia `E-TEMA-01`…`E-TEMA-10` en `specs/003-modo-claro-oscuro/validacion-chrome-devtools.md` con 39 capturas; observaciones no bloqueantes pendientes de aceptación del usuario.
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
- Spec 003 cerrada; pendientes de aceptación del usuario las observaciones no bloqueantes: validación visual en navegador de inventario vacío/fallo de BD y, si se exige, medición física en Raspberry Pi 4. Cualquier recarga de la BD que reemplace registros requiere autorización explícita.
