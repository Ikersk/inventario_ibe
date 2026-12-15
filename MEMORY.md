# MEMORY.md — Inventario Laboratorio de Biofísica (IBE - UCV)

Memoria del proyecto entre sesiones. Máximo ~50 líneas: resume o elimina lo que ya no aporte.

## Estado actual
- Spec 001 implementada y aprobada por @reviewer (20 RF, 7 RNF); T1–T10 completadas. `uv run pytest`: 153 passed.
- Carga real T10: 493 reactivos (198/263/32) y 79 bibliográficos; datos repetibles sin ids,
  cantidades/NFPA literales, ubicaciones completas en Estantes/Nevera y hash original intacto.
  Medición local: 0,10 s, +15,2 MiB de pico RSS y SQLite 123 416 bytes.
- `db.py` (WAL), `models.py`, `ingesta/` y CLI: informe español, códigos 0/1/2/3,
  hash antes/después, reemplazo transaccional y lecturas concurrentes en WAL.
- Dependencia aprobada: `sqlalchemy>=2.0` (2.1.10); Reflex 0.12 ya no la trae y el plan exige
  modelos declarativos.

## Decisiones de la spec 001 (y por qué)
- **Modelos SQLAlchemy declarativos, no `rx.Model`**: los tests abren una BD temporal sin
  arrancar la app y la UI futura reutiliza las mismas sesiones.
- **Reemplazo total atómico** (`DELETE` + `INSERT` en `engine.begin()`): sin estados intermedios.
- **493/79 son referencia, no contrato**: si difieren se avisa por hoja y la carga sigue
  (solo aborta sin registros válidos o con estructura inválida).
- **`estado_prestamo` canónico `"disponible"`**; la columna de préstamos no se lee siquiera
  (ni para decidir si una fila tiene datos).
- **Carga solo por consola** (`scripts/seed_excel.py`), sin red ni interfaz (códigos 0/1/2/3).
- **`zona` en cada reactivo**, no tres tablas; **cabecera de 1 fila en Biblioteca** y de 2
  en las hojas de sustancias (la fila 2 completa el nombre de la columna).
- **Cantidades y NFPA siempre texto** (`str | None`), nunca `float`/`int` (RF-7).
- **Dos claves de texto**: `clave_texto` conserva tildes (`"Ácido"` ≠ `"Acido"`, RF-9/RF-16);
  `clave_columna` las quita y solo sirve para cabeceras (`"Ubicación"` = `"ubicacion"`).
- **`ESTADO_PRESTAMO_DISPONIBLE` y `CAMPOS_*` duplicados en `limpieza.py`** a propósito: la
  regla de capas prohíbe que `ingesta` importe `models`.
- **Cada registro lleva la clave interna `_fila`** (1-based, fuera de `CAMPOS_*`) para que
  los avisos y duplicados citen la fila real; **T8 debe eliminarla antes de insertar**.
- **Avisos**: `SIN_UBICACION`, `FILA_SIN_NOMBRE_CON_DATOS`, `TITULO_AUSENTE_CON_DATOS`,
  `CONTEO_DISTINTO_REFERENCIA` y `DUPLICADO` (uno por fila implicada, RF-16); `aviso.hoja`
  es la zona canónica y `hojas_vacias` son las reconocidas sin registros.

## Aprendizajes y errores a evitar
- Filas solo-ubicación (12 en `Estantes`, 1 en `Nevera`) fijan la ubicación heredada y **no
  avisan**; el único aviso de fila sin nombre del libro real es `Nevera` fila 234 («Lata»).
- Biblioteca real: 79 registros, `Préstamos` **vacía en todas las filas**; 13 variantes
  crudas de categoría → 11 canónicas (colapsan mayúsculas: 17 y 15).
- Libro real: 78 avisos `DUPLICADO` (39 grupos, p. ej. glicerol ×3 y ácido bórico ×2); es
  esperado y no descarta filas.
- Nombres de hoja con espacio final: resolver con `strip()`, nunca por índice.
- `pandas.read_excel(dtype=str)` prohibido: da `'500.0'` y pierde `number_format`. Usar
  OpenPyXL (`data_only=True`) + `texto_mostrado`.
- En un `.xlsx` no se distingue `500` de `500.0`: OpenPyXL devuelve `int` si es entero; no
  exigir `float` en las pruebas de literalidad.

## Próximos pasos — redactar la spec 002 (interfaz web de consulta y filtros).
