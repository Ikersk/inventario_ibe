# AGENTS.md — Inventario Laboratorio de Biofísica (IBE - UCV)

Sistema web en red local para gestionar el inventario de reactivos, muestras y material bibliográfico del Laboratorio de Biofísica (IBE - UCV), con importación y exportación en Excel (`.xlsx`).

## Stack y estructura

- **Stack:** Python 3.13+, Reflex (full-stack), SQLite (modo WAL), SQLAlchemy 2.0 / `rx.Model`, `uv`, Pandas + OpenPyXL.
- `rxconfig.py`: Configuración de Reflex y red local (`0.0.0.0`, puerto `3000`).
- `inventario_ibe/db.py`: Motor SQLite con activación de `PRAGMA journal_mode=WAL` y gestión de sesiones.
- `inventario_ibe/models.py`: Modelos principales (`Reactivo` y `MaterialBibliografico`).
- `scripts/seed_excel.py`: Script idempotente para limpiar e importar el inventario desde `.xlsx`.
- `data/inventario lab biofisica ibe.xlsx` es el archivo original en Excel del inventario; conservarlo sin modificar.

## Comandos

- Instalar dependencias: `uv sync`
- Cargar inventario inicial desde Excel: `uv run python scripts/seed_excel.py`
- Ejecutar en desarrollo: `uv run reflex run`
- Compilar frontend para producción (ejecutar en PC de desarrollo, no en la Pi): `uv run reflex export`
- Ejecutar pruebas: `uv run pytest`

## Convenciones

- Código, variables, funciones y columnas de BD en `snake_case`; clases y componentes Reflex en `PascalCase`.
- Todo el texto de interfaz, comentarios y mensajes de error en **español**.
- Patrón de referencia: seguir el esquema tipado de `inventario_ibe/models.py` (`str | None` para campos opcionales).

## Reglas de dominio / trampas conocidas

- **Nombres de hojas con espacios:** El Excel original tiene espacios finales (`'Estantes '`, `'Nevera '`, `'Biblioteca '`, `'Mesón 3 central '`). Hacer `.strip()` al mapear hojas.
- **Encabezados dobles:** Las filas 1 y 2 subdividen cantidades (`volumen_ml`, `masa_g`, `nro_envases`) y **NFPA 704** (`nfpa_salud`, `nfpa_inflamabilidad`, `nfpa_reactividad`, `nfpa_especifico`).
- **Ubicaciones heredadas:** En `Estantes` y `Nevera`, la ubicación aparece una sola vez por grupo; aplicar `ffill()` antes de limpiar filas vacías.
- **Tipos mixtos en Excel:** Cantidades y riesgos NFPA mezclan texto y números (`"20 ml"`, `"1L=1,08kg"`, `"1 C/U"`, `"2 o 3"`). Guardar siempre como `str | None`.
- **Categorías de Biblioteca:** Normalizar espacios y capitalización con `.strip().capitalize()`.
- **Hardware destino:** Raspberry Pi 4 (ARM64, 2 GB RAM, Debian 13). Prohibido Docker; minimizar consumo de RAM.
- Lee `docs/constitution.md` y la spec activa (`specs/NNN-*/`) antes de tocar código.

## Forma de trabajar

- Planificar antes de escribir código: detallar archivos a tocar y confirmar cambios de esquema antes de implementar.
- Hacer cambios pequeños, verificables e incrementales, explicando al terminar qué cambió y cómo probarlo.

## Límites

- ✅ **Siempre:** Leer `MEMORY.md` al iniciar; mantener compatibilidad con SQLite WAL; validar conteos tras importar Excel.
- ⚠️ **Pregunta antes:** Añadir dependencias nuevas en `pyproject.toml`, alterar columnas de `models.py` o cambiar puertos en `rxconfig.py`.
- 🚫 **Nunca:** Usar Docker, guardar contraseñas/tokens en archivos o memoria, modificar el `.xlsx` original del laboratorio, ni convertir cantidades/NFPA a `float`/`int`.

## Verificación

- Confirmar que `seed_excel.py` importa exactamente **493 reactivos** (198 Estantes, 263 Nevera, 32 Mesón 3) y **79 registros bibliográficos**.
- Levantar `uv run reflex run` y verificar búsqueda, filtros por zona/NFPA y exportación `.xlsx` sin errores en consola.

## Memoria

- Al empezar, lee `MEMORY.md` para conocer el estado del proyecto y las decisiones tomadas.
- Al terminar una tarea, actualízalo: estado actual, decisiones importantes (con su porqué) y errores a evitar.
- Mantenlo breve (máximo ~50 líneas): resume o elimina lo que ya no aporte.
- Si algo se convierte en una regla permanente, propón moverlo a `AGENTS.md` en lugar de dejarlo en la memoria.
- No guardes nunca datos sensibles (claves, tokens, datos personales).
