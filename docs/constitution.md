# Constitución — Inventario Laboratorio de Biofísica (IBE - UCV)

Principios innegociables. Toda spec, plan y tarea debe cumplirlos.

1. **Stack ligero y nativo**: Python 3.13+, Reflex, SQLite (modo WAL), `uv`, Pandas y OpenPyXL. Prohibido Docker para respetar los 2 GB de RAM de la Raspberry Pi.
2. **La spec manda**: nada se implementa si no está en la spec activa (`specs/NNN-*/spec.md`). Si falta una decisión, se para y se pregunta.
3. **Lógica separada de interfaz**: limpieza de Excel, filtros y reglas de negocio viven en funciones puras sin componentes `rx.*`, desacopladas del estado UI.
4. **Tests como puerta**: la lógica de datos e importación se valida con `uv run pytest`. Prohibido avanzar de tarea con tests en rojo.
5. **Integridad de los datos del laboratorio**: nunca sobrescribir el `.xlsx` original (`inventario lab biofisica ibe.xlsx`); conservar cantidades y valores NFPA 704 como `str | None` sin pérdida ni duplicados.
6. **Idioma**: código y nombres de columnas en `snake_case`; interfaz, mensajes de error y documentación en español.
