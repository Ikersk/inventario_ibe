# MEMORY.md — Inventario Laboratorio de Biofísica (IBE - UCV)

Memoria del proyecto entre sesiones. Máximo ~50 líneas; mantener solo estado y decisiones útiles.

## Estado actual
- Specs 001–003 cerradas (003: tema claro/oscuro y selector, sin observaciones pendientes).
- Spec 004 (gestión, bitácora y Excel) **cerrada** tras validación del `@reviewer` **APROBADA** el 2026-12-31 (junto a 001–003): implementada con T1–T18 y correcciones aplicadas, incluida la medición RNF-2 con lote de 572 filas (validación 104 ms + confirmación 298 ms, pico adicional ~5,7 MB, total < 60 s); RF-1 a RF-39; `uv run pytest -q`: **836 passed**; `uv run reflex compile` OK; evidencia en `specs/004-gestion-bitacora-y-excel/` con **88 capturas** `E-BIT-*` (incluye revisión `frontend-design`, `localStorage` bloqueado y descarga en dev).
- BD real **restaurada** (2026-12-31) tras retirar el WAL/SHM y `data/.temporales/` que dejó una ejecución de la app en el workspace: 493/79, sin `stock_minimo` ni tablas `historial_cambio`/`responsable`; Excel original intacto (SHA-256 `1618286eff75a6b585524dc86a038c9cb01d154900317fa912dca78cf8f12c39`).
- Validación con Chrome real vía CDP (MCP `chrome-devtools` no operativo); móvil emulado `mobile=false`; rendimiento medido en WSL2+Chrome headless, no en Raspberry Pi 4 física.

## Decisiones importantes
- Stack: Python 3.13, Reflex 0.12, SQLite WAL, SQLAlchemy 2.0 declarativo (sin `rx.Model`), `uv`; sin Docker; Excel de solo lectura.
- Spec 002: lógica pura en `consulta/*`; `EstadoConsulta` en `estado.py`; componentes aislados; portales Radix tokenizados.
- Spec 003: `tema.py` puro con 29→35 tokens (claro/slate oscuro), NFPA fijo y neutros de ausencia adaptables; `variables_css()` en `:root`/`html.dark`; `script_tema_inicial()` en `<head>` vía `head_components`, sanea `theme`, protege `setItem` y `getItem` (try/catch devuelve `null`) ante almacenamiento bloqueado.
- Spec 004: `models.py` (Reactivo con `stock_minimo`, HistorialCambio, Responsable), `db.py` (`migrar_esquema` con `create_all` + `ALTER TABLE` idempotente), `escritura.py` único con `commit`, `gestion/{bitacora,validacion,consumo,catalogos,alertas,exportacion,importacion,duplicados}.py` puros; UI en `estado.py`, `components/*`, `paginas/*`.
- T1–T18: CRUD y descuento con responsable obligatorio y bitácora transaccional; catálogos abiertos; exportación por vista con `Workbook(write_only=True)` y descarga restringida por patrón; importación en una transacción atómica con resumen, avisos y duplicados conservados; alertas de stock y filtro; validación Chrome/CDP completa.
- Correcciones de revisión: `cargar_inventario` llama `db.migrar_esquema()` antes de leer y `_esquema_ya_migrado` evita DDL/DML si ya está migrada; limpieza de `data/.temporales/` solo borra archivos con más de 5 min (`limpiar_temporales(momento=...)`); límite de tamaño de importación se comprueba antes de leer/copiar; `/exportaciones/{nombre}` solo acepta `inventario-(reactivos|biblioteca|historial)-AAAAMMDD-HHMMSS[-N].xlsx`.
- Descarga multiplataforma: `_url_exportacion(nombre, self.router.headers)` usa el Host del backend (en dev `http://localhost:8040/...`; mismo origen en prod) y el cliente descarga con `rx.call_script`; la ruta usa `StreamingResponse` con borrado del temporal en el generador. `rx.alert_dialog` de Radix no cierra con clic fuera (Escape/Cancelar sí), documentado.

## Aprendizajes y errores a evitar
- `custom_attrs` con eventos en `rx.el.*`: usar `rx.Var(_js_expr="(event) => {...}")`; `rx.foreach` anidado exige tipos anotados; `rx.theme(appearance=...)` no aplica en Reflex 0.12.
- No usar `pandas.read_excel(dtype=str)`; leer Excel con OpenPyXL. No usar `FileResponse` con `BackgroundTask` para temporales bajo Granian/pathsend: puede borrar el archivo antes de servirlo; usar `StreamingResponse` y borrar al agotar el generador.
- `rx.download` solo acepta URL relativa en `str`; un `Var` en payload no evalúa JS en cliente. Para URL absoluta usar `rx.call_script` con un enlace `a.download`.
- `Storage.prototype` afecta a `localStorage` y `sessionStorage`: para probar bloqueo de `localStorage` en CDP, lanzar solo cuando `this === window.localStorage`; el proveedor de tema de Reflex falla si `getItem` lanza, por eso el wrapper de `tema.py` captura excepciones y devuelve `null`.
- Tests nunca deben tocar `data/inventario.db`: usar `tmp_path`, `db.RUTA_BD_POR_DEFECTO` y `db.fabrica_sesiones`; `migrar_esquema` idempotente no debe abrir escritura en `on_load`.
- No ejecutar la app de desarrollo (`reflex run`) contra `data/inventario.db` real sin copia: al cargar migra la BD y las pruebas de UI escriben datos/WAL; validar siempre en copia aislada y verificar la BD real en solo lectura.
- No dejar procesos `reflex run` abiertos en el workspace real: pueden abrir la BD y generar `data/inventario.db-wal`/`-shm`.
- Al validar con Chrome/CDP perfil temporal: limpiar `data/.temporales/` y `localStorage`; no confundir respuestas 200 de descarga con navegación (comprobar archivo descargado y tamaño).

## Próximo paso
- Despliegue en Raspberry Pi 4 con copia de seguridad y `init_db()`/migración sobre la BD real (no hecho aún). `scripts/seed_excel.py` exige autorización explícita.
