# AGENTS.md — Inventario Laboratorio de Biofísica (IBE - UCV)

Sistema web en red local para gestionar el inventario de reactivos, muestras y material bibliográfico del Laboratorio de Biofísica (IBE - UCV), con importación y exportación en Excel (`.xlsx`).

## Stack y estructura

- **Stack:** Python 3.13+, Reflex (full-stack), SQLite (modo WAL), SQLAlchemy 2.0 declarativo (sin `rx.Model`), `uv`, Pandas y OpenPyXL. La lectura del inventario original usa OpenPyXL; no usar `pandas.read_excel(dtype=str)` porque pierde el formato numérico de Excel.
- `rxconfig.py`: Configuración de Reflex y red local (`0.0.0.0`, puerto `3000`).
- `inventario_ibe/db.py`: Motor SQLite con activación de `PRAGMA journal_mode=WAL` y gestión de sesiones.
- `inventario_ibe/models.py`: Modelos principales (`Reactivo` y `MaterialBibliografico`).
- `scripts/seed_excel.py`: CLI idempotente que reemplaza totalmente las tablas del inventario de forma transaccional a partir del `.xlsx`; requiere autorización explícita antes de ejecutarse contra la BD con datos porque elimina y reconstruye ambos conjuntos de filas.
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
- Tipos de campos según la spec activa: `cantidad` y `concentracion_valor` son `float | None`; `unidad` y `concentracion_unidad`, `str | None`; `nro_envases`, `int | None` solo para una secuencia no vacía de dígitos ASCII; `nfpa_salud`, `nfpa_inflamabilidad` y `nfpa_reactividad`, `int | None` con niveles de 0 a 4. Los campos descriptivos, incluido `nfpa_especifico` y `observaciones`, permanecen `str | None`.

## Reglas de dominio / trampas conocidas

- **Nombres de hojas con espacios:** El Excel original tiene espacios finales (`'Estantes '`, `'Nevera '`, `'Biblioteca '`, `'Mesón 3 central '`). Hacer `.strip()` al mapear hojas.
- **Encabezados dobles de origen:** Las filas 1 y 2 del Excel subdividen los encabezados de volumen (`volumen (ml)`), masa (`masa (g)`), número de envases y **NFPA 704**. Son encabezados fuente, no columnas del modelo: volumen/masa se estructuran como `cantidad` + `unidad`; concentración como `concentracion_valor` + `concentracion_unidad`; los niveles NFPA como enteros y las descripciones como texto.
- **Ubicaciones heredadas:** En `Estantes` y `Nevera`, la ubicación aparece una sola vez por grupo. La ingesta la hereda en una pasada antes de descartar filas sin nombre; las filas que solo fijan ubicación actualizan la herencia y no generan aviso.
- **Tipos mixtos en Excel:** Cantidades y concentraciones admiten números simples en sus campos `float` y unidad; `nro_envases` solo se guarda como entero si contiene dígitos ASCII. Los tres niveles NFPA se guardan como enteros de 0 a 4 según RF-22. Valores rechazados y descripciones se conservan en observaciones o `nfpa_especifico` después de aplicar RF-8; no convertirlos ni descartarlos.
- **Estado físico:** Normalizar únicamente a `Sólido`, `Líquido` u `Otros`; las mezclas se asignan a `Otros` y su texto de origen se conserva en observaciones después de aplicar RF-8.
- **Catálogos abiertos:** `zona`, `ubicacion`, `categoria` (reactivos y Biblioteca) y `recipiente` son textos extensibles, no enums. El encabezado fuente `Clasificación` de Mesón 3 central se almacena en `categoria`; no hay una columna `clasificacion` separada en `Reactivo`.
- **Categorías de Biblioteca:** Canonicalizar `Biología celular` solo ante variantes de tildes, capitalización o espacios; aplicar las equivalencias explícitas `Revista Cienfi` → `Revista científica` y `Fisicoquimica` → `Fisicoquímica`. Otras categorías permanecen abiertas y se normalizan sin añadir equivalencias heurísticas.
- **Hardware destino:** Raspberry Pi 4 (ARM64, 2 GB RAM, Debian 13). Prohibido Docker; minimizar consumo de RAM.
- Lee `docs/constitution.md` y la spec activa (`specs/NNN-*/`) antes de tocar código.

## Forma de trabajar

- Planificar antes de escribir código: detallar archivos a tocar y confirmar cambios de esquema antes de implementar.
- Hacer cambios pequeños, verificables e incrementales, explicando al terminar qué cambió y cómo probarlo.

## Límites

- ✅ **Siempre:** Leer `MEMORY.md` al iniciar; mantener compatibilidad con SQLite WAL; validar conteos tras importar Excel.
- ⚠️ **Pregunta antes:** Añadir dependencias nuevas en `pyproject.toml`, alterar columnas de `models.py` o cambiar puertos en `rxconfig.py`.
- 🚫 **Nunca:** Usar Docker, guardar contraseñas/tokens en archivos o memoria, modificar el `.xlsx` original del laboratorio ni convertir valores de cantidad, concentración, envases o NFPA que no cumplan las gramáticas y límites de RF-7, RF-21 y RF-22; conservar esos valores descriptivos/rechazados tras RF-8.

## Verificación

- Los conteos del Excel original son de referencia: **493 reactivos** (198 Estantes, 263 Nevera, 32 Mesón 3) y **79 registros bibliográficos**. Tras una carga expresamente autorizada, revisar el informe y validar conteos; conservar e informar duplicados, nunca descartarlos automáticamente.
- En el libro original, Estantes y Nevera deben quedar con ubicación; en libros distintos, una fila sin ubicación se conserva y avisa según RF-6.
- La interfaz de consulta, filtros y exportación `.xlsx` pertenece a una spec posterior; no asumir que ya está implementada.

## Memoria

- Al empezar, lee `MEMORY.md` para conocer el estado del proyecto y las decisiones tomadas.
- Al terminar una tarea, actualízalo: estado actual, decisiones importantes (con su porqué) y errores a evitar.
- Mantenlo breve (máximo ~50 líneas): resume o elimina lo que ya no aporte.
- Si algo se convierte en una regla permanente, propón moverlo a `AGENTS.md` en lugar de dejarlo en la memoria.
- No guardes nunca datos sensibles (claves, tokens, datos personales).
