# Tareas — Spec 001: Persistencia y carga inicial del inventario

Plan: `specs/001-carga-inicial-inventario/plan.md`. Una tarea por sesión, tests primero,
`uv run pytest` en verde antes de marcar. Código y mensajes en español.

- [x] **T1. Base ejecutable: paquete, motor SQLite en WAL y `pytest` verde.**
  Archivos: `inventario_ibe/db.py`, `tests/test_db.py`, `tests/__init__.py` (si hace falta).
  Crea `engine()` con `PRAGMA journal_mode=WAL`, `SessionLocal`, `init_db()` y una ruta de
  BD parametrizable; deja la suite arrancando en verde con un test trivial.
  RF: ninguno directo (soporte de RNF-2 y RNF-5).
  - Hecho cuando: `uv run pytest` pasa y un test comprueba que `PRAGMA journal_mode`
    devuelve `wal` sobre una BD en `tmp_path`.

- [x] **T2. Modelos `Reactivo` y `MaterialBibliografico`.**
  Archivos: `inventario_ibe/models.py`, `tests/test_models.py`.
  SQLAlchemy 2.0 declarativo y tipado: `zona` y `nombre` obligatorios; cantidades, NFPA y
  textos opcionales como `str | None`; `estado_prestamo` obligatorio con valor canónico
  `disponible`.
  RF: RF-3, RF-5 (campos y tipos).
  - Hecho cuando: se guarda y relee un reactivo con `volumen="1L=1,08kg"` y
    `nfpa_salud="2 o 3"` conservando el texto, y un libro con `estado_prestamo` por defecto
    `disponible`; todo con `str`, nunca `float`.

- [x] **T3. Texto mostrado y normalización de espacios.**
  Archivos: `inventario_ibe/ingesta/__init__.py`, `inventario_ibe/ingesta/texto.py`,
  `tests/test_texto.py`.
  Funciones puras `texto_mostrado`, `formato_general`, `decimales_del_formato`,
  `normalizar_espacios`, `clave_texto`, `texto_normalizado`.
  RF: RF-7, RF-8.
  - Hecho cuando: `texto_mostrado(500.0, "General") == "500"`, `2.0 → "2"`, `0.0 → "0"`,
    `2015.0 → "2015"`, `0.98 → "0.98"`, `"\xa060 mL" → "60 mL"`, `None → None`, un
    `number_format` `"0.00"` no redondea y los espacios internos no se tocan.

- [x] **T4. Lectura del libro, resolución de hojas y cabeceras.**
  Archivos: `inventario_ibe/ingesta/excel.py`, `tests/test_excel.py`,
  `tests/conftest.py` (constructores de `.xlsx` sintéticos en `tmp_path`).
  `Celda`, `LibroCrudo`, `leer_libro` (OpenPyXL, `data_only=True`), `resolver_hojas`,
  `unir_cabeceras`, `mapa_columnas` con alias sin acentos.
  RF: RF-1, RF-2, RF-20.
  - Hecho cuando: un libro con hoja `'Estantes '` se resuelve a `Estantes`; una hoja
    desconocida se ignora y se informa; la cabecera de dos filas produce el mapa completo
    (incluida `Fórmula` y las cuatro columnas NFPA); la cabecera de una fila de Biblioteca
    produce su mapa; un libro sin columna `Nombre` (o `Libro`) se detecta como inválido.

- [x] **T5. Extracción de reactivos: zonas, Mesón 3 y ubicación heredada.**
  Archivos: `inventario_ibe/ingesta/limpieza.py`, `tests/test_limpieza.py`.
  `Aviso`, `ResultadoCarga`, `extraer_sustancias` con una pasada por hoja; Mesón sin
  herencia y con clasificación como categoría.
  RF: RF-3, RF-4, RF-6, RF-17.
  - Hecho cuando: 12 filas solo-ubicación fijan la ubicación de las siguientes; una primera
    fila sin ubicación deja el registro sin ubicación más aviso; Mesón 3 guarda
    `zona == "Mesón 3 central" == ubicacion` y `categoria` desde la columna A; una fila sin
    nombre con datos genera aviso y no registro; `recipiente` solo aparece en Nevera.

- [x] **T6. Biblioteca, categoría canónica y estado de préstamo.**
  Archivos: `inventario_ibe/ingesta/limpieza.py` (mismo módulo), `tests/test_biblioteca.py`.
  `extraer_biblioteca` y `canonizar_categorias` (variante más frecuente, desempate por
  primera aparición).
  RF: RF-5, RF-9.
  - Hecho cuando: la columna de préstamos (`"Sí"`, fecha, vacía) se ignora y todos quedan
    `disponible`; tres variantes de categoría colapsan en una sola; dos categorías
    distintas nunca comparten `clave_texto`; la ausencia de la columna de préstamos no
    impide la carga.

- [x] **T7. Validación, duplicados y abortos.**
  Archivos: `inventario_ibe/ingesta/validacion.py`,
  `inventario_ibe/ingesta/limpieza.py` (ensamblado), `tests/test_validacion.py`.
  `validar_estructura`, `comparar_con_referencia`, `detectar_duplicados`, ensamblado de
  `ResultadoCarga` en `procesar_libro`.
  RF: RF-13, RF-14, RF-15, RF-16.
  - Hecho cuando: un libro con datos y totales distintos resulta `valido=True` con un aviso
    por hoja con encontrados frente a referencia; un libro solo con encabezados resulta
    `valido=False` con causa y sin registros; tres filas duplicadas producen tres avisos
    (uno por fila) y se conservan todas; los conteos por zona y total son correctos.

- [x] **T8. Persistencia atómica, idempotencia y lectura concurrente.**
  Archivos: `inventario_ibe/persistencia.py`, `tests/test_persistencia.py`.
  `reemplazar_inventario` en una sola transacción (`DELETE` + `INSERT` en el mismo
  `engine.begin()`), `contar_inventario`, `hash_archivo`.
  RF: RF-10, RF-11, RF-12; RNF-5.
  - Hecho cuando: dos cargas seguidas dan los mismos registros y valores sin duplicados; un
    fallo forzado durante la inserción deja intacto el inventario previo; una lectura
    lanzada durante la transacción devuelve el inventario anterior completo; tras cerrar y
    reabrir el motor los datos siguen ahí.

- [x] **T9. Informe en consola y comando `scripts/seed_excel.py`.**
  Archivos: `inventario_ibe/ingesta/informe.py`, `scripts/seed_excel.py`,
  `tests/test_informe.py`, `tests/test_cli.py`.
  `construir_informe` (texto español con conteos, referencia, avisos, causa e integridad) y
  CLI con `--ruta`, `--bd`, códigos de salida 0/1/2/3 y hash antes/después.
  RF: RF-13, RF-14, RF-18, RF-19.
  - Hecho cuando: ejecutar el comando sobre un libro sintético imprime el informe, devuelve
    0 y no altera el hash; un libro inválido devuelve 1 y el mensaje de aborto; un fallo de
    argumentos devuelve 2; el informe lista hoja y número de fila de cada aviso.

- [x] **T10. Integración con el Excel real, mediciones y matriz de trazabilidad.**
  Archivos: `tests/test_integracion_excel.py`, `tests/test_trazabilidad.py`.
  Carga real en una BD `tmp_path` (sin tocar el `.xlsx`), medición de tiempo y memoria, y
  registro RF → pruebas que falla si falta cobertura de algún RF.
  RF: RF-1 a RF-20 (extremo a extremo); RNF-1, RNF-2, RNF-3, RNF-7; criterio 16.
  - Hecho cuando: `uv run pytest` pasa con 493 reactivos (198/263/32) y 79 bibliográficos;
    ≥5 cantidades y ≥5 valores NFPA se recuperan carácter a carácter; todos los registros
    de Estantes y Nevera tienen ubicación; el `sha256` del libro es idéntico antes y
    después; la carga tarda < 60 s, el pico de memoria adicional es < 300 MB y la BD ocupa
    < 20 MB; el test de trazabilidad exige al menos una prueba existente para cada RF-1 a
    RF-20.
