# Plan — Spec 001: Persistencia y carga inicial del inventario

Spec de referencia: `specs/001-carga-inicial-inventario/spec.md` (20 RF, 7 RNF, 22 casos
límite, 16 criterios de finalización).

## 1. Archivos y responsabilidades

| Archivo | Responsabilidad | No hace |
|---|---|---|
| `inventario_ibe/db.py` | Motor SQLite, `PRAGMA journal_mode=WAL`, `SessionLocal`, `init_db()`, ruta de BD configurable por parámetro | Reglas de negocio |
| `inventario_ibe/models.py` | Entidades `Reactivo` y `MaterialBibliografico` (SQLAlchemy 2.0 tipado, `str \| None`) | Lectura de Excel |
| `inventario_ibe/ingesta/texto.py` | Funciones puras de texto: `texto_mostrado`, `normalizar_espacios`, `clave_texto`, `texto_normalizado`, `formato_general`, `decimales_del_formato` | I/O |
| `inventario_ibe/ingesta/excel.py` | Lectura del libro con OpenPyXL y resolución de hojas y cabeceras (`leer_libro`, `resolver_hojas`, `mapa_columnas`, `unir_cabeceras`) | Limpieza de datos, BD |
| `inventario_ibe/ingesta/limpieza.py` | Extracción pura por hoja, herencia de ubicación, duplicados, categoría canónica, armado de registros (`procesar_libro`, `extraer_sustancias`, `extraer_biblioteca`, `canonizar_categorias`, `detectar_duplicados`) | BD, `rx.*` |
| `inventario_ibe/ingesta/validacion.py` | Conteos, comparación con la referencia, reglas de aborto (`validar_estructura`, `comparar_con_referencia`) | I/O, BD |
| `inventario_ibe/ingesta/informe.py` | Estructura del informe y su render en texto español (`construir_informe`) | Imprimir en consola |
| `inventario_ibe/persistencia.py` | Sustitución total atómica, conteos post-carga (`reemplazar_inventario`, `contar_inventario`) | Leer Excel |
| `scripts/seed_excel.py` | Punto de entrada CLI: argumentos, hash antes/después, orquestación, `print`, códigos de salida | Lógica de limpieza |
| `tests/conftest.py` | Constructores de libros sintéticos y de `LibroCrudo` en memoria | — |
| `tests/test_*.py` | Pruebas por capa + integración con el Excel real + trazabilidad | — |

Regla de capas: `ingesta/*` no importa `models`, `db`, `persistencia` ni `reflex`.
`persistencia.py` no importa `ingesta`. `scripts/seed_excel.py` es el único que conoce
ambas.

## 2. Modelo de datos

### `Reactivo`

| Campo | Tipo | Notas |
|---|---|---|
| `id` | int PK autoincremental | No se compara entre cargas (RF-10) |
| `zona` | `str`, obligatorio | `"Estantes"`, `"Nevera"`, `"Mesón 3 central"` sin espacios |
| `ubicacion` | `str \| None` | Heredada o de la propia fila; `"Mesón 3 central"` en esa zona |
| `categoria` | `str \| None` | Columna `Categoría`; en Mesón 3, columna `Clasificación` |
| `nombre` | `str`, obligatorio | Columna `Nombre` (col. B en Mesón 3) |
| `marca`, `formula`, `etiqueta`, `estado_fisico`, `concentracion`, `recipiente`, `observaciones` | `str \| None` | `recipiente` solo Nevera |
| `volumen`, `masa`, `nro_envases` | `str \| None` | Texto literal, nunca numérico |
| `nfpa_salud`, `nfpa_inflamabilidad`, `nfpa_reactividad`, `nfpa_especifico` | `str \| None` | Texto literal |

### `MaterialBibliografico`

| Campo | Tipo | Notas |
|---|---|---|
| `id` | int PK autoincremental | — |
| `titulo` | `str`, obligatorio | Columna `Libro` |
| `autor`, `categoria`, `codigo` | `str \| None` | `categoria` canónica (RF-9) |
| `estado_prestamo` | `str`, obligatorio | Valor canónico `"disponible"` (RF-5) |

Sin columnas de fecha, préstamo, ubicación bibliográfica ni `fila_origen`: nada de eso
está en la spec. Los avisos con número de fila se generan durante la carga y viven en el
informe, no en la BD.

## 3. Funciones puras (firmas)

```python
# ingesta/texto.py
def texto_mostrado(valor: object, formato: str) -> str | None
def formato_general(valor: float) -> str
def decimales_del_formato(formato: str) -> int | None
def normalizar_espacios(texto: str | None) -> str | None
def clave_texto(texto: str | None) -> str | None      # normaliza + casefold
def texto_normalizado(texto: str | None) -> str | None  # strip de extremos, sin tocar interior

# ingesta/excel.py  (I/O puro: no BD, no rx)
@dataclass(frozen=True)
class Celda: valor: object; formato: str
@dataclass(frozen=True)
class LibroCrudo: hojas: dict[str, list[list[Celda]]]
def leer_libro(ruta: Path) -> LibroCrudo
def resolver_hojas(nombres: Iterable[str]) -> dict[str, str | None]  # zona -> nombre real
def mapa_columnas(cabecera: list[str]) -> dict[str, int]             # campo -> índice

# ingesta/limpieza.py  (sin I/O)
def procesar_libro(libro: LibroCrudo) -> ResultadoCarga
def extraer_sustancias(filas, zona, columnas) -> tuple[list[dict], list[Aviso]]
def extraer_biblioteca(filas, columnas) -> tuple[list[dict], list[Aviso]]
def canonizar_categorias(valores: Iterable[str]) -> dict[str, str]
def detectar_duplicados(registros: Iterable[dict]) -> list[Aviso]

# ingesta/validacion.py
def validar_estructura(hojas: dict, columnas_por_zona: dict) -> str | None
def comparar_con_referencia(conteos: dict[str, int]) -> list[Aviso]

# ingesta/informe.py
def construir_informe(resultado: ResultadoCarga, hash_antes: str, hash_despues: str) -> str

# persistencia.py
def reemplazar_inventario(reactivos: list[dict], bibliografia: list[dict]) -> None
def contar_inventario(session) -> dict[str, int]
def hash_archivo(ruta: Path) -> str
```

`Aviso` y `ResultadoCarga` son dataclasses inmutables:

```python
@dataclass(frozen=True)
class Aviso:
    codigo: str          # SIN_UBICACION, DUPLICADO, FILA_SIN_NOMBRE_CON_DATOS, ...
    hoja: str | None
    fila: int | None
    detalle: str

@dataclass(frozen=True)
class ResultadoCarga:
    valido: bool
    causa_aborto: str | None
    reactivos: list[dict]
    bibliografia: list[dict]
    conteos: dict[str, int]           # por zona y "Biblioteca"
    avisos: list[Aviso]
    hojas_ignoradas: list[str]
    hojas_vacias: list[str]
    descartadas: int
```

No hay lógica dependiente de la fecha en esta spec: el estado de préstamo es siempre
`disponible` y no hay historial, por lo que **no se añade el parámetro `hoy`**. Se
introducirá en la spec de préstamos.

## 4. Algoritmo (pseudocódigo)

```
cargar(ruta, bd):
    hash_antes = hash_archivo(ruta)
    libro = leer_libro(ruta)                 # aborta si no existe / ilegible / no xlsx
    nombres = resolver_hojas(libro.hojas)    # tolera espacios finales; ignora desconocidas
    si falta alguna de las 4 hojas:
        imprimir informe de aborto; salir 1   # RF-15, inventario intacto
    resultado = procesar_libro(libro)       # puro
    si no resultado.valido:
        imprimir; salir 1
    reemplazar_inventario(resultado.reactivos, resultado.bibliografia)  # 1 transacción
    hash_despues = hash_archivo(ruta)
    imprimir construir_informe(...)
    salir 0 (o 3 si hash_despues != hash_antes)
```

### 4.1 Lectura (`leer_libro`)

- OpenPyXL en modo normal (no `read_only`), `data_only=True`; se recorre `ws.iter_rows()`
  y cada celda se guarda como `Celda(valor, number_format)`.
- `read_only` se descarta para no depender de cómo se resuelven los estilos (ver D3).
- Una celda con fórmula sin valor cacheado llega como `None` y se trata como ausente.

### 4.2 Cabeceras (`unir_cabeceras`, `mapa_columnas`)

```
para cada columna:
    a = texto_normalizado(fila1[col]); b = texto_normalizado(fila2[col])
    nombre = b si b else a          # la 2.ª fila completa Fórmula/Clasificación/NFPA
    clave = clave_texto(nombre)     # sin acentos, minúsculas, espacios colapsados
    mapa[ALIAS[clave]] = col        # ALIAS: "ubicación"->UBICACION, "libro"->TITULO, ...
```

- Estantes/Nevera/Mesón: cabecera = filas 1 y 2; datos desde la fila 3.
- Biblioteca: cabecera = fila 1; datos desde la fila 2.
- Si `NOMBRE` (o `TITULO` en Biblioteca) no está en el mapa → aborto (RF-15, RF-20).
- Columnas desconocidas se ignoran; campos opcionales ausentes → valor ausente.

### 4.3 Sustancias (`extraer_sustancias`)

```
ubicacion_vigente = None
para fila in filas_de_datos:
    u = texto_mostrado(celda(UBICACION))          # Mesón: no hay columna; se ignora
    si u: ubicacion_vigente = u
    nombre = texto_mostrado(celda(NOMBRE))
    si nombre is None:
        si fila_tiene_otros_datos: aviso(FILA_SIN_NOMBRE_CON_DATOS, fila)
        continuar
    ubicacion = u si u else (None si zona == MESON else ubicacion_vigente)
    si zona == MESON:
        categoria = texto_mostrado(celda(CLASIFICACION))
        ubicacion = zona
    registro = {zona, ubicacion, categoria, nombre, ...todos los campos...}
    si ubicacion is None: aviso(SIN_UBICACION, fila)   # solo Estantes/Nevera
    registros.append(registro)
```

Cada campo de texto pasa por `texto_mostrado` (que ya recorta extremos vía RF-8) antes de
guardarse; las cantidades y NFPA **no** pasan por ninguna conversión numérica.

### 4.4 Biblioteca (`extraer_biblioteca`)

```
para fila in filas_de_datos[1:]:
    titulo = texto_mostrado(celda(TITULO))
    si titulo is None: aviso si hay otros datos; continuar
    registro = {titulo, autor, categoria, codigo, estado_prestamo="disponible"}
categorias = canonizar_categorias(todos los valores no vacíos)
aplicar categorias[clave] a cada registro      # RF-9
```

### 4.5 Categoría canónica (`canonizar_categorias`)

```
grupos = {}                       # clave_texto -> Counter(variantes normalizadas)
para v in valores: grupos[clave(v)][texto_normalizado(v)] += 1
para clave, variantes in grupos:
    canonica[clave] = variante con mayor frecuencia; empate -> la primera que aparece
```

Se calcula en una pasada sobre **toda** la hoja antes de escribir registros, no fila a
fila (si no, el resultado dependería del orden).

### 4.6 Duplicados y conteos

```
vistos = {}
para r in registros (en orden de hoja y fila):
    clave = (r.zona, clave_texto(r.nombre), clave_texto(r.marca))
    si clave in vistos: aviso(DUPLICADO, fila) ; aviso(DUPLICADO, fila_original)?
        -> un aviso por cada fila implicada
    vistos.setdefault(clave, []).append(fila)
conteos = Counter(zona de cada registro) + {"Biblioteca": n}
avisos += comparar_con_referencia(conteos)   # 198/263/32/79 y total 493
```

### 4.7 Persistencia (`reemplazar_inventario`)

```
con engine.begin() as tx:                # BEGIN IMMEDIATE implícito al escribir
    tx.execute(delete(MaterialBibliografico))
    tx.execute(delete(Reactivo))
    tx.execute(insert(Reactivo), reactivos)              # ~493 filas
    tx.execute(insert(MaterialBibliografico), bibliografia)  # 79 filas
```

- Un solo `COMMIT`: o entra todo o no entra nada (RF-11).
- En WAL, una lectura concurrente mantiene su snapshot previo hasta el commit (RF-12).
- No se comparan `id` entre ejecuciones: la idempotencia se mide en registros y valores
  (RF-10).

## 5. Interfaz: comando de consola e informe

```
uv run python scripts/seed_excel.py
uv run python scripts/seed_excel.py --ruta "data/inventario lab biofisica ibe.xlsx" --bd data/inventario.db
```

- `--ruta` por defecto el libro del laboratorio; `--bd` por defecto `data/inventario.db`.
- Códigos de salida: `0` carga correcta (con o sin avisos), `1` aborto por libro inválido,
  `2` error de argumentos, `3` la huella del original cambió durante la ejecución.
- El comando no pregunta nada y no necesita red.

Informe (siempre en stdout, español):

```
=== Carga de inventario — Laboratorio de Biofísica (IBE - UCV) ===
Archivo: data/inventario lab biofisica ibe.xlsx
Resultado: CARGA CORRECTA

Registros cargados              encontrados   referencia
  Estantes                              198          198
  Nevera                                263          263
  Mesón 3 central                        32           32
  Reactivos (total)                     493          493
  Biblioteca                             79           79

Hojas ignoradas: ninguna
Avisos (2):
  - AVISO [Estantes fila 41] fila sin nombre con datos; no se importa.
  - AVISO [Nevera fila 7] sin ubicación propia ni anterior; se conserva sin ubicación.

Integridad del original: sin cambios (sha256 3f9c…a1)
```

Aborto:

```
Resultado: CARGA ABORTADA
Causa: falta la hoja "Biblioteca" en el libro.
El inventario anterior no se ha modificado.
Integridad del original: sin cambios (sha256 3f9c…a1)
```

## 6. Decisiones justificadas y alternativas descartadas

**D1. Texto mostrado de celdas numéricas (RF-7).**
Regla: leer los valores crudos con OpenPyXL y convertirlos con `texto_mostrado`, que usa
la representación general (15 cifras significativas, sin ceros finales) → `500.0`→`500`,
`2.0`→`2`, `0.0`→`0`, `2015.0`→`2015`, `0.98`→`0.98`. Si el `number_format` añade
decimales (`0.00`) y no obliga a redondear, se respetan esos decimales. Nunca se redondea.
Descartado: `pandas.read_excel(dtype=str)` porque devuelve `'500.0'` (falla RF-7) y pierde
`number_format`; y `str(valor)` directo por la misma razón. También descartado implementar
el motor de formatos de Excel completo: complejidad y dependencia no justificadas.
*Se testea* con `tests/test_texto.py` (unitario) y `tests/test_integracion_excel.py`
(numéricos reales).

**D2. Forma canónica de categoría bibliográfica (RF-9).**
Regla: agrupar por `clave_texto` (espacios normalizados y sin distinguir mayúsculas) y
elegir la variante más frecuente, con desempate por primera aparición. Motivo: refleja el
uso mayoritario del libro y no inventa una capitalización; además es estable y
determinista. Descartado: `str.capitalize()` (convierte `Fisiología y Bioquímica` en
`Fisiología y bioquímica`, destruye mayúsculas legítimas) y elegir la primera variante
vista (un error tipográfico en la primera fila contaminaría la categoría).
*Se testea* con `tests/test_biblioteca.py`: invariante "dos categorías distintas nunca
comparten `clave_texto`" y caso sintético de 3 variantes con mayoría clara.

**D3. Lectura con OpenPyXL en modo normal, sin pandas.**
Motivo: se necesita `number_format` fiable y el orden de las filas; el libro es pequeño
(< 600 filas) y entra de sobra en RNF-2. Descartado: `read_only=True` (resolución de
estilos menos fiable) y `pandas.read_excel` (coerción de tipos).
*Se testea* con `tests/test_excel.py`.

**D4. Nombres de hoja por `strip`, no por posición.**
Motivo: RF-1 exige tolerar espacios finales. Descartado: índice fijo de hoja (`ws[0]`),
frágil ante reordenaciones o hojas nuevas.
*Se testea* con `tests/test_excel.py::test_resolver_hojas_con_espacios`.

**D5. Sustitución total en una transacción, no borrado + recarga en dos pasos.**
Motivo: RF-11/RF-12 exigen atomicidad y que nadie vea un inventario a medias. Descartado:
`DELETE` seguido de `COMMIT` y luego `INSERT` (deja una ventana con inventario vacío).

**D6. Modelos con SQLAlchemy 2.0 declarativo, no `rx.Model`.**
Motivo: el esquema de inventario no depende del motor interno de Reflex y así los tests
abren una BD temporal sin arrancar la app; la UI futura usará las mismas sesiones.
Descartado: `rx.Model` (acopla el esquema al estado de Reflex y complica el aislamiento).

**D7. Categoría de Mesón 3 = columna `Clasificación`.**
Motivo: RF-4 lo exige explícitamente y evita perder esa información. Descartado: guardarla
en un campo aparte `clasificacion`, que duplicaría el concepto de categoría y complicaría
los filtros de la spec 002.

**D8. Avisos como datos, no como `print`.**
Motivo: RF-18 y el criterio 16 necesitan verificar avisos de forma programática.
Descartado: imprimir directamente desde la limpieza.

## 7. Estrategia de tests (`uv run pytest`)

### Unitarios puros (sin BD, sin ficheros)

| Fichero | Cubre | Contenido |
|---|---|---|
| `tests/test_texto.py` | RF-7, RF-8 | `500.0` → `'500'`, `2.0` → `'2'`, `0.0` → `'0'`, `2015.0` → `'2015'`, `0.98` → `'0.98'`, formato `0.00` sin redondeo, `'\xa060 mL'` → `'60 mL'`, `None` → `None`, espacios internos intactos |
| `tests/test_biblioteca.py` | RF-5, RF-9 | préstamos ignorados, `disponible` asignado, columna ausente, 3 variantes → 1 categoría, invariante de claves |
| `tests/test_limpieza.py` | RF-3, RF-4, RF-6, RF-17 | herencia con filas solo-ubicación, primera fila sin ubicación, Mesón sin herencia, fila sin nombre con datos, campos por hoja |
| `tests/test_validacion.py` | RF-13, RF-14, RF-15, RF-16 | conteos encontrados vs referencia, duplicados con 3 filas → 3 avisos, libro vacío inválido, hoja faltante |

### Con libros sintéticos en `tmp_path` (`tests/conftest.py` escribe `.xlsx`)

| Fichero | Cubre | Contenido |
|---|---|---|
| `tests/test_excel.py` | RF-1, RF-2, RF-7, RF-20 | hoja con espacio final, hoja desconocida, cabecera de 2 filas (1 en Biblioteca), columna `Nombre` ausente, numéricos con `number_format` |
| `tests/test_informe.py` | RF-18 | informe con conteos, avisos y causa de aborto; texto en español |
| `tests/test_cli.py` | RF-13, RF-18, RF-19 | ejecución del comando sobre libro sintético: stdout, código 0/1/3, hash igual antes/después |

### Con BD temporal (`tmp_path`)

| Fichero | Cubre | Contenido |
|---|---|---|
| `tests/test_db.py` | RNF-5 | `PRAGMA journal_mode` devuelve `wal`; los datos sobreviven a cerrar y reabrir el motor |
| `tests/test_models.py` | RF-3, RF-5 | cantidades/NFPA se guardan y recuperan como `str`; `estado_prestamo` por defecto |
| `tests/test_persistencia.py` | RF-10, RF-11, RF-12 | dos cargas seguidas → mismos registros y valores; fallo forzado a mitad → inventario previo intacto; lectura concurrente durante la transacción ve la versión anterior |

### Integración con el Excel real (`data/…xlsx`, solo lectura)

| Fichero | Cubre | Contenido |
|---|---|---|
| `tests/test_integracion_excel.py` | RF-1 a RF-20 (extremo a extremo) + RNF-1, RNF-3 | carga real: 493 (198/263/32) y 79; ≥5 cantidades y ≥5 NFPA literales; todos los registros de Estantes/Nevera con ubicación; `sha256` igual antes y después; duración < 60 s; BD < 20 MB; avisos de duplicados si existen |
| `tests/test_trazabilidad.py` | criterio 16 | registro `RF → [tests]`; falla si algún RF-1..RF-20 no tiene al menos una prueba existente y en verde |

RNF-2 se mide con `resource.getrusage(RUSAGE_SELF).ru_maxrss` alrededor de la carga real
(diferencia en MB) dentro de `test_integracion_excel.py`; el umbral de 300 MB es amplio
frente a un libro de ~600 filas.

## 8. Trazabilidad RF → módulo/función → prueba

| RF | Módulo / función | Prueba |
|---|---|---|
| RF-1 | `ingesta.excel.resolver_hojas` | `test_excel::test_resolver_hojas_con_espacios` |
| RF-2 | `ingesta.limpieza.procesar_libro` | `test_excel::test_hoja_desconocida` |
| RF-3 | `ingesta.limpieza.extraer_sustancias` | `test_limpieza::test_campos_por_hoja`, `test_models::test_cantidades_texto` |
| RF-4 | `ingesta.limpieza.extraer_sustancias` | `test_limpieza::test_meson_clasificacion` |
| RF-5 | `ingesta.limpieza.extraer_biblioteca` | `test_biblioteca::test_prestamos_ignorados` |
| RF-6 | `ingesta.limpieza.extraer_sustancias` | `test_limpieza::test_herencia_ubicacion` |
| RF-7 | `ingesta.texto.texto_mostrado` | `test_texto::test_numericos`, `test_integracion::test_literalidad` |
| RF-8 | `ingesta.texto.normalizar_espacios` | `test_texto::test_no_separable` |
| RF-9 | `ingesta.limpieza.canonizar_categorias` | `test_biblioteca::test_categoria_canonica` |
| RF-10 | `persistencia.reemplazar_inventario` | `test_persistencia::test_idempotencia` |
| RF-11 | `persistencia.reemplazar_inventario` | `test_persistencia::test_atomicidad` |
| RF-12 | `persistencia.reemplazar_inventario` | `test_persistencia::test_lectura_concurrente` |
| RF-13 | `ingesta.validacion.comparar_con_referencia`, `ingesta.informe` | `test_validacion::test_conteos`, `test_informe::test_conteos` |
| RF-14 | `ingesta.validacion.comparar_con_referencia` | `test_validacion::test_totales_distintos` |
| RF-15 | `ingesta.validacion.validar_estructura` | `test_validacion::test_libro_invalido`, `test_cli::test_aborto` |
| RF-16 | `ingesta.limpieza.detectar_duplicados` | `test_validacion::test_duplicados` |
| RF-17 | `ingesta.limpieza.extraer_sustancias` | `test_limpieza::test_fila_sin_nombre` |
| RF-18 | `ingesta.informe.construir_informe` | `test_informe::test_estructura` |
| RF-19 | `persistencia.hash_archivo`, `scripts/seed_excel.py` | `test_cli::test_hash`, `test_integracion::test_hash_original` |
| RF-20 | `ingesta.excel.unir_cabeceras` | `test_excel::test_cabeceras_dos_filas` |
| RNF-1 | `scripts/seed_excel.py` | `test_integracion::test_tiempo` |
| RNF-2 | `scripts/seed_excel.py` | `test_integracion::test_memoria` |
| RNF-3 | `persistencia` | `test_integracion::test_tamano_bd` |
| RNF-4 | — (sin red por diseño) | revisión manual del comando |
| RNF-5 | `db.init_db` | `test_db::test_persistencia_tras_reinicio` |
| RNF-6 | `ingesta.informe` | `test_informe::test_espanol` |
| RNF-7 | `ingesta.limpieza.procesar_libro` | `test_integracion::test_reproducible` |
