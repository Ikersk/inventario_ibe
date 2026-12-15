# Constitución — Inventario Laboratorio de Biofísica (IBE - UCV)

Principios innegociables. Toda spec, plan y tarea debe cumplirlos.

1. **Stack ligero y nativo**: Python 3.13+, Reflex, SQLite (modo WAL), `uv`, Pandas y OpenPyXL. Prohibido Docker para respetar los 2 GB de RAM de la Raspberry Pi.
2. **La spec manda**: nada se implementa si no está en la spec activa (`specs/NNN-*/spec.md`). Si falta una decisión, se para y se pregunta.
3. **Lógica separada de interfaz**: limpieza de Excel, filtros y reglas de negocio viven en funciones puras sin componentes `rx.*`, desacopladas del estado UI.
4. **Tests como puerta**: la lógica de datos e importación se valida con `uv run pytest`. Prohibido avanzar de tarea con tests en rojo.
5. **Integridad de los datos del laboratorio**: nunca sobrescribir el `.xlsx` original (`inventario lab biofisica ibe.xlsx`) ni perder o duplicar registros. Representar las cantidades numéricas simples como `cantidad: float | None` y `unidad: str | None`, las concentraciones numéricas simples como `concentracion_valor: float | None` y `concentracion_unidad: str | None`, `nro_envases` como `int | None` solo si cumple su gramática, y `nfpa_salud`, `nfpa_inflamabilidad` y `nfpa_reactividad` como `int | None` entre 0 y 4. Conservar en observaciones o `nfpa_especifico`, tras la limpieza de RF-8, los textos descriptivos y los valores rechazados, sin convertirlos ni descartarlos. El estado físico solo puede ser `Sólido`, `Líquido` u `Otros`; las mezclas se normalizan a `Otros` conservando el texto de origen en observaciones.
6. **Idioma**: código y nombres de columnas en `snake_case`; interfaz, mensajes de error y documentación en español.
