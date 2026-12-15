# Plan — Spec 001: Persistencia y carga inicial del inventario

Spec de referencia: `specs/001-carga-inicial-inventario/spec.md` (RF-1 a RF-26, RNF-1 a RNF-7; los requisitos de tipos y normalización de campos son los aprobados para este plan).

> **Estado al cierre:** T1–T10 completadas. La suite local `uv run pytest` terminó con 288 passed y la revisión final aprobó RF-1…RF-26. El usuario reportó que `uv run pytest tests/test_integracion_excel.py -q` terminó en verde en Raspberry Pi, cubriendo los umbrales de RNF-1 y RNF-2; el agente no ejecutó esa prueba en la Pi de forma independiente. Las correcciones de RF-8, RF-17, RF-18 y lectura de XML malformado también están incorporadas.
>
> **Base de datos y carga:** T10 reinició de forma controlada `data/inventario.db`, descartando las filas de ambas tablas y aplicando el esquema objetivo de `Reactivo`, con el esquema de `MaterialBibliografico` intacto. Después, con autorización explícita separada, `uv run python scripts/seed_excel.py` recargó el libro: el estado actual es 493 reactivos (198/263/32) y 79 bibliográficos. El Excel original permanece intacto. Toda nueva ejecución del seed contra la BD con datos requiere autorización explícita.

## 1. Archivos y responsabilidades

| Archivo | Responsabilidad | RF |
|---|---|---|
| `docs/constitution.md` | Alinear la regla general de tipos: permitir solo los tipos estructurados definidos por RF-7, RF-21 y RF-22, conservando el texto no estructurado según RF-7/RF-8. Mantener intactas las demás prohibiciones. Solo T1. | RF-7, RF-21, RF-22 |
| `AGENTS.md` | Alinear trampas conocidas, convenciones de tipos y límite de conversión para cantidad, concentración, envases y NFPA; conservar las restantes restricciones de proyecto. Solo T1. | RF-7, RF-8, RF-21 a RF-26 |
| `inventario_ibe/models.py` | Completar el modelo objetivo de `Reactivo` ya parcialmente cambiado en disco: cantidad/unidad, concentración valor/unidad, envases entero y niveles NFPA enteros opcionales; mantener como texto los campos descriptivos. El esquema de `MaterialBibliografico` no cambia. T2. | RF-3, RF-7, RF-21, RF-22, RF-23 |
| `inventario_ibe/db.py` | Mantener SQLite WAL y el ciclo de vida actual; definir e implementar en T3 un reinicio explícito, separado de la inicialización normal y de la carga Excel, con guardas contra esquemas inesperados. No reiniciar automáticamente al arrancar. | RF-3, RF-7, RF-21, RF-22; decisión de transición aprobada por el usuario |
| `inventario_ibe/ingesta/texto.py` | Funciones puras para limpieza tipográfica general RF-8, representación mostrada de celdas y gramáticas reutilizables para números/unidades. No consultar reloj ni BD. | RF-7, RF-8, RF-21, RF-22 |
| `inventario_ibe/ingesta/limpieza.py` | Parseo por campo, prioridad de cantidad, extracción NFPA, normalizaciones de estado/marca/etiqueta/recipiente/categoría, y composición ordenada de observaciones; ensamblar registros conforme al nuevo modelo. | RF-3, RF-7 a RF-9, RF-21 a RF-26 |
| `inventario_ibe/persistencia.py` | Insertar los nuevos nombres y tipos de campos bajo la sustitución total atómica ya existente; excluir `_fila` antes de persistir. La transición de esquema existente es una operación explícita separada, conforme a la sección 5; no forma parte de la carga normal. | RF-10 a RF-12 |
| `tests/test_models.py`, `tests/test_integracion_excel.py` | T2: comprobar el modelo objetivo y ajustar la prueba de integración para no acceder a columnas heredadas ausentes. Hasta que ingesta/persistencia migren, la integración verifica conteos, escritura/lectura del inventario y reproducibilidad en campos comunes; T9 restituirá las aserciones de fidelidad para todos los campos finales. | RF-3, RF-7, RF-21, RF-22 |
| `tests/test_db.py` | T3: fixture temporal explícita del esquema heredado inspeccionado, independiente del `Base.metadata` actual y con filas en ambas tablas; verificar esquema objetivo tras reinicio, esquema bibliográfico sin cambios, cero filas, no lectura/importación del Excel y rechazo seguro ante discrepancias/fallo. | RF-3, RF-7, RF-21, RF-22; RNF-5; decisión de transición aprobada por el usuario |
| `tests/test_texto.py`, `tests/test_limpieza.py`, `tests/test_biblioteca.py` | Pruebas unitarias de gramáticas, normalizaciones, orden y conservación exacta de observaciones. | RF-7 a RF-9, RF-21 a RF-26 |
| `tests/test_persistencia.py`, `tests/test_db.py` | T8: atomicidad, repetición, lectura WAL y persistencia de los nuevos campos. La prueba del reinicio heredado pertenece a T3, no se duplica aquí. | RF-10 a RF-12, RNF-5 |
| `tests/test_integracion_excel.py`, `tests/test_trazabilidad.py` | Libro real en solo lectura, conteos, valores transformados, hash, límites operativos y matriz RF ↔ pruebas actualizada hasta RF-26. | RF-1 a RF-26, RNF-1 a RNF-7 |

La capa `ingesta/*` seguirá sin importar `models`, `db`, `persistencia` ni `reflex`. `persistencia.py` seguirá sin importar `ingesta`; `scripts/seed_excel.py` mantendrá la orquestación existente. No se modifica el Excel original.

### Transición segura de consumidores y pruebas

La suite completa debe acabar **verde al cerrar cada tarea**, ejecutando `uv run pytest`; las pruebas dirigidas son adicionales, no sustituyen esa puerta. No se añadirá compatibilidad de runtime ni columnas heredadas temporales al modelo. En T2 se adapta únicamente la prueba de integración para que deje de leer `Reactivo.volumen`/`masa`/`concentracion` inexistentes; durante la transición comprobará conteos, campos compartidos, persistencia/reapertura y repetibilidad, y no afirmará aún fidelidad persistida de los campos que ingesta todavía no produce en el esquema objetivo. Las pruebas unitarias actuales de extracción podrán seguir verificando el contrato heredado hasta su migración, pero no se considerarán cobertura final de RF-7/RF-21/RF-22.

Después, T4–T7 migran progresivamente extracción y sus pruebas al modelo final; T8 adapta fixtures y aserciones de persistencia a esos registros finales. T9 restituye y completa la integración de libro real contra los campos objetivo, literalidad, observaciones y trazabilidad RF-1…RF-26. Ese intervalo de aserciones de integración reducidas es deliberado y temporal: antes de dar T9 por completa, se vuelve a verificar la fidelidad total definida en la spec. No se conserva ninguna columna ni alias de compatibilidad fuera de la spec al final. Cada tarea incluye la suite completa en verde como condición de cierre; ante una tarea que no quepa en 20–30 minutos, detenerse y solicitar una nueva división antes de ejecutarla.

## 2. Modelo de datos objetivo

### `Reactivo`

| Campo | Tipo objetivo | Regla |
|---|---|---|
| `cantidad` | `float \| None` | Cantidad elegida según estado y disponibilidad de volumen/masa; no convertir unidades ni redondear. |
| `unidad` | `str \| None` | Unidad reconocida de la cantidad elegida; sin unidad en origen, usar `ml` o `g` según la columna que prevalezca. |
| `concentracion_valor` | `float \| None` | Valor simple de concentración, sin conversión ni redondeo. |
| `concentracion_unidad` | `str \| None` | Unidad reconocida; `Puro` puede estar presente con valor ausente; `μM` y `uM` quedan canónicas como `µM`. |
| `nro_envases` | `int \| None` | Solo secuencia no vacía de dígitos ASCII `0`–`9`. |
| `nfpa_salud`, `nfpa_inflamabilidad`, `nfpa_reactividad` | `int \| None` | Nivel canónico entre 0 y 4. |
| `nfpa_especifico` | `str \| None` | Texto descriptivo existente o remitido desde los tres campos NFPA cuando esté vacío. |
| `observaciones` | `str \| None` | Texto previo primero; después, solo fragmentos presentes, con orden y limpieza RF-7/RF-8/RF-21/RF-22/RF-23/RF-26. |
| Campos restantes | Tipos actuales de texto opcional/obligatorio | Según RF-3 y normalizaciones RF-8, RF-9 y RF-23 a RF-26. |

`volumen`, `masa` y `concentracion` son encabezados/campos fuente heredados, no el modelo de salida: sus valores se representan en los campos estructurados o se conservan en `observaciones` conforme a RF-7/RF-21. T10 cambió el esquema de `Reactivo` descartando las filas de ambas tablas; el esquema de `MaterialBibliografico` se conservó. Tras completar ese reinicio, una carga separada y autorizada del Excel pobló la BD actual con 493 reactivos y 79 registros bibliográficos. No se convirtió ni migró ninguna fila heredada; el Excel original no se modificó.

`MaterialBibliografico` mantiene su esquema y `estado_prestamo="disponible"`.

## 3. Funciones puras (firmas propuestas)

Las funciones siguientes reciben sus entradas explícitamente y no leen archivos, reloj, BD ni estado global mutable. Toda función pura que evalúe una regla dependiente de la fecha recibirá `hoy: date` explícitamente; ninguno de los RF-1 a RF-26 define una regla temporal, por lo que las funciones actuales no necesitan ese parámetro artificial.

```python
# inventario_ibe/ingesta/texto.py

def texto_mostrado(valor: object, formato: str) -> str | None

def normalizar_espacios(texto: str | None) -> str | None
    # RF-8: reemplazar NBSP, recortar, colapsar espacios y quitar coma final suelta.

def parsear_numero_simple(texto: str, unidades: tuple[str, ...]) -> tuple[float, str] | None
    # Sin signo inicial; decimal punto/coma; exponente e/E con signo opcional.
    # La gramática, la unidad y su normalización dependen del RF que invoque.

# inventario_ibe/ingesta/limpieza.py

def parsear_cantidad(texto: str | None, unidad_origen: str) -> tuple[float, str] | None

def parsear_concentracion(texto: str | None) -> tuple[float | None, str] | None
    # Resultado especial para Puro: (None, "Puro").

def parsear_envases(texto: str | None) -> int | None
    # Aceptar únicamente dígitos ASCII; el texto rechazado se conserva en observaciones.

def extraer_nfpa(texto: str | None) -> tuple[int | None, str | None]
    # Nivel máximo de candidato; residual descriptivo único con la limpieza RF-22.

def normalizar_estado_fisico(texto: str | None) -> tuple[str | None, str | None]
    # Devuelve estado canónico y texto de origen que deba añadirse a observaciones.

def normalizar_marca_etiqueta(
    marca: str | None, etiqueta: str | None
) -> tuple[str | None, str | None]

def normalizar_recipiente(texto: str | None) -> tuple[str | None, str | None]
    # Segundo elemento: detalle sin prefijo que corresponda a observaciones.

def normalizar_categoria_biblioteca(texto: str | None) -> str | None

def construir_observaciones(
    previa: str | None,
    volumen_no_numerico: str | None,
    masa_no_numerica: str | None,
    concentracion_no_numerica: str | None,
    cantidad_secundaria: tuple[str, str] | None,
    envases_no_numericos: str | None,
    descripciones_nfpa: tuple[str | None, str | None, str | None],
    estado_origen: str | None,
    detalles_recipiente: tuple[str, ...],
) -> str | None

# Funciones existentes cuyo contrato se conserva, con registros bajo el nuevo modelo:
def extraer_sustancias(
    filas: Sequence[Sequence[Celda]], zona: str, columnas: Mapping[str, int], primera_fila: int
) -> tuple[list[dict], list[Aviso]]

def extraer_biblioteca(
    filas: Sequence[Sequence[Celda]], columnas: Mapping[str, int], primera_fila: int
) -> tuple[list[dict], list[Aviso]]

def procesar_libro(libro: LibroCrudo) -> ResultadoCarga
```

Las firmas son contratos de planificación, no obligación de crear una función por cada línea si una separación equivalente mantiene pruebas unitarias, pureza y trazabilidad RF. No se añade dependencia nueva para parsear.

## 4. Algoritmo actualizado (pseudocódigo)

```text
para cada fila de sustancia en orden de hoja:
    actualizar ubicación heredada conforme a RF-6
    leer todos los valores como texto mostrado y aplicar RF-8 a los textos
    normalizar estado físico exclusivamente a Sólido, Líquido u Otros
        los valores combinados (incluidos «Sólido/Líquido» y «Sólido y líquido») son Otros
        reservar el texto de origen normalizado para observaciones cuando RF-23 lo exige
    leer columnas de volumen y masa:
        intentar cantidad simple con unidades ml/L/µL/g/kg/mg
        si ambos válidos: masa gana solo para Sólido; volumen gana para Líquido, Otros
        (incluidos los estados combinados) o estado ausente
        si solo uno válido: elegirlo
        si ninguno válido: cantidad/unidad ausentes
        conservar textos no numéricos y valor numérico secundario según RF-7
    parsear concentración con %, M, mM, µM, N, mg/mL, X o Puro
        normalizar μM/uM a µM; texto no numérico va a observaciones
    parsear envases solo con [0-9]+ ASCII; lo demás va a observaciones
    para salud, inflamabilidad y reactividad NFPA:
        identificar candidatos válidos 0..4 y tratar cada rango como un candidato
        elegir el máximo; empate: primer candidato máximo de izquierda a derecha
        extraer representante y duplicados con ese máximo
        conservar el residuo descriptivo como un solo fragmento, sin separadores
        sobrantes definidos por RF-22
        si nfpa_especifico está vacío, poner allí la descripción; si no, etiquetarla
        y remitirla a observaciones
    normalizar marca y etiqueta según RF-25, sin perder etiqueta no relacionada
    normalizar recipiente según RF-26 y guardar los detalles especificados
    construir observaciones:
        contenido previo
        luego, en este orden exacto: Volumen:, Masa:, Concentración:,
        cantidad secundaria, Envases:, NFPA salud:, NFPA inflamabilidad:,
        NFPA reactividad:
        después el texto de estado físico de RF-23 y detalles de recipiente de RF-26
        omitir ausentes, no generar fragmentos vacíos, separar con "; "
    crear un registro con cantidad/unidad, concentración_valor/unidad,
    nro_envases entero, NFPA enteros y texto descriptivo en su destino

procesar biblioteca:
    conservar extracción y préstamo disponible
    canonizar categorías según RF-9 y conservar textos abiertos desconocidos

validar estructura/conteos/duplicados como antes
si el resultado es válido:
    reemplazar inventario total en una transacción SQLite
    (conservar WAL y garantías RF-10 a RF-12)
```

**Orden de observaciones aprobado:** conservar primero el contenido previo; añadir los fragmentos RF-7 en el orden normativo; después el texto de estado físico de RF-23; y, al final, los detalles de recipiente de RF-26. Omitir elementos ausentes y separar los presentes con `; `, tal como establece la spec aprobada. No queda decisión pendiente sobre esta posición.

En NFPA, la limpieza posterior a retirar candidatos elimina únicamente caracteres residuales consecutivos de coma, punto y coma y espacios junto a los tokens retirados, incluidos los extremos; cualquier otro signo se conserva. Candidatos no máximos permanecen en el único fragmento descriptivo restante.

## 5. SQLite y transición del esquema existente

- Mantener SQLite en modo WAL y el comportamiento transaccional de la carga normal. La inicialización ordinaria no debe borrar datos ni reiniciar el esquema implícitamente.
- La inspección de T2 encontró el esquema antiguo en `data/inventario.db`; entonces la BD no se modificó. T10 aplicó después el reinicio controlado y, tras una autorización separada, se ejecutó el seed. La BD actual está poblada con 493 reactivos y 79 registros bibliográficos.
- **Política aprobada y ejecutada en T10:** descartar todas las filas heredadas de `reactivo` y `material_bibliografico`; aplicar el esquema objetivo de `Reactivo`; mantener sin cambios el esquema de `MaterialBibliografico`; terminar el reinicio con ambas tablas vacías. No hubo migración ni conversión de filas. Después, en una operación distinta y autorizada, se ejecutó el seed del Excel y la BD actual quedó poblada (493/79).
- T3 implementó y probó `reiniciar_esquema(ruta)`, separado de `init_db()` y `seed_excel.py`. Valida el esquema heredado, ejecuta el cambio bajo una transacción `BEGIN IMMEDIATE`, conserva WAL y revierte al fallar. Las pruebas temporales verifican esquema objetivo, tablas vacías, esquema bibliográfico preservado, rechazo de esquemas inesperados y ausencia de acceso al Excel. No asumir que `Base.metadata.create_all()` altera columnas existentes.
- **Validación temporal de T3 completada:** se usó una BD temporal con esquema heredado independiente del `Base.metadata` nuevo y registros en ambas tablas. Se verificaron esquema objetivo de `Reactivo`, esquema bibliográfico intacto, conteos cero tras reinicio, no acceso al Excel, rechazo sin cambios ante esquema inesperado y rollback ante fallo. La BD real no se usó en esas pruebas.
- **Operación real T10 completada:** tras las pruebas temporales y una aprobación expresa adicional, se verificaron la ruta exacta `data/inventario.db`, el esquema heredado y que la aplicación no la usaba. El reinicio dejó el esquema objetivo de `Reactivo`, el esquema de `MaterialBibliografico` intacto, ambas tablas vacías y WAL activo; no se ejecutó seed durante ese reinicio. Luego, con autorización separada, se ejecutó el seed y la BD actual quedó con 493 reactivos y 79 bibliográficos. En nuevas operaciones destructivas o recargas, repetir las guardas y obtener autorización expresa.
- No añadir Alembic ni otra dependencia sin autorización explícita; no es requisito de la spec. Si la única opción técnicamente segura requiere una dependencia, cambio adicional de esquema o política distinta, detenerse y pedir aprobación antes de proceder.

## 6. Interfaz y límites

Se conserva el comando de consola de la carga, sin interfaz nueva ni cambio de argumentos. Se conserva el informe en español y sus códigos de salida. El resumen debe seguir mostrando conteos y avisos, sin exponer trazas técnicas. La fase de implementación no modifica archivos fuera de los autorizados por cada tarea; T1 solo toca `docs/constitution.md` y `AGENTS.md`.

## 7. Decisiones justificadas y alternativas descartadas

| Decisión | Justificación | Alternativa descartada |
|---|---|---|
| Tipar las magnitudes estructuradas como float/unidad, envases como int y NFPA como int opcional, manteniendo descripciones como texto. | RF-7, RF-21 y RF-22 exigen campos utilizables sin perder texto no numérico; cantidades se expresan sin conversiones ni redondeos. | Seguir guardando todo como `str` (contradice los nuevos RF) o convertir texto/equivalencias a números (pierde información). |
| Parseadores puros y deterministas con entradas explícitas. | Permite validar límites y reglas sin depender de Excel/BD; los casos no conformes se conservan conforme a RF-7/RF-8/RF-21/RF-22. | Interpretar valores durante persistencia o con heurísticas no verificables. |
| Normalizar estado físico únicamente a `Sólido`, `Líquido` u `Otros`; asignar `Otros` a estados combinados. | RF-23 fija esos tres valores canónicos; RF-7 prioriza volumen para `Otros`, incluidos los combinados. | No aplicar a las combinaciones la normalización explícita a `Otros`. |
| Representar volumen y masa de origen en un solo par `cantidad`/`unidad`; guardar el segundo valor numérico con la etiqueta prescrita. | RF-3 y RF-7 definen selección por estado y conservación secundaria. | Mantener ambos como columnas de salida aunque el modelo aprobado pide cantidad principal. |
| Mantener la suite verde durante la transición adaptando temporalmente la prueba de integración, sin columnas/alias de runtime; recuperar su cobertura completa al migrar ingesta/persistencia en T9. | El modelo objetivo ya está parcialmente en disco y el consumidor de integración accede a atributos retirados; el gate estricto exige suite verde al cierre de cada tarea. | Añadir compatibilidad temporal en el modelo, que crea columnas ajenas a la spec y obliga a eliminarlas antes del final. |
| NFPA toma el mayor candidato, con desempate por primera aparición; el residuo se conserva como un único fragmento. | Reproduce el criterio expreso de RF-22 para rangos, múltiples candidatos y texto. | Guardar la celda íntegra como texto o separar el residuo en varias descripciones. |
| Descartar en la transición todas las filas de ambas tablas; el esquema de `Reactivo` pasa al objetivo y el de `MaterialBibliografico` se conserva. El mecanismo concreto de reinicio debe validarse primero en una BD temporal; la operación real se reserva para T10 y requiere aprobación expresa adicional después de las pruebas temporales. | El usuario aprobó expresamente una base vacía, sin migración de filas ni reimportación del Excel; las pruebas temporales y una operación controlada limitan el riesgo de afectar la BD equivocada. | Preservar o convertir filas, recargar el Excel, ejecutar el seed durante el cambio, o escoger una técnica DDL no contrastada con SQLite/WAL. |
| Mantener la sustitución transaccional y WAL existentes. | RF-10 a RF-12 y los tests actuales exigen repetición, atomicidad y snapshot de lectura. | Borrar y confirmar antes de insertar, o desactivar WAL. |
| No añadir una dependencia por parseo o migración sin aprobación. | El proyecto tiene límite de RAM/dependencias y las herramientas actuales cubren la ingesta; la spec no exige framework de migraciones. | Añadir biblioteca de parseo/migraciones por conveniencia. |

## 8. Estrategia de tests (`uv run pytest`)

### Integración, persistencia y puerta de regresión

- **Punto de partida conocido:** `tests/test_models.py` ya tiene cambios parciales y 10 pruebas dirigidas pasaron. La suite completa está roja solo por el consumidor antiguo `Reactivo.volumen` en la prueba de integración. T2 cambia esa prueba al límite transitorio descrito arriba y ejecuta `uv run pytest`; también revisa los nombres de columnas y tipos del modelo. No se usa un `getattr` silencioso que oculte una columna ausente.
- **T3:** `uv run pytest tests/test_db.py` sobre una BD temporal con fixture declarada independientemente de `Base.metadata`, esquema heredado inspeccionado y filas de ambas tablas. Comprobar reinicio explícito, esquema objetivo de `Reactivo`, esquema inalterado de `MaterialBibliografico`, cero filas, ninguna lectura del Excel, rechazo ante esquema inesperado y ausencia de falso éxito en fallo. No tocar BD real.
- **T4–T7:** pruebas unitarias dirigidas de cada cambio (texto/cantidades, NFPA, selección/observaciones/estado físico y normalizaciones). Cuando cada grupo pase, ejecutar también `uv run pytest` completa. Migrar las expectativas heredadas en el mismo paso que migra cada contrato de salida, evitando una suite mixta roja.
- **T8:** `uv run pytest tests/test_persistencia.py tests/test_db.py`; usar registros fixture con claves y tipos del modelo final; confirmar atomicidad, idempotencia, lectura WAL y persistencia de campos nuevos. No repetir reinicio heredado de T3 y no tocar BD real.
- **T9:** `uv run pytest tests/test_integracion_excel.py tests/test_trazabilidad.py` y después la suite completa. El libro real se lee solo en lectura y se persiste solo en BD temporal; comprobar 493 reactivos (198/263/32), 79 bibliográficos, campos estructurados y textos conservados, hash inalterado, tiempo <60 s, memoria adicional <300 MB, BD <20 MB, informes/repetibilidad y matriz RF-1 a RF-26 con prueba existente por RF.
- **T10:** es la única operación en `data/inventario.db`; solo tras completar T3, T8, T9 y aprobación expresa adicional del usuario posterior a esos resultados. No ejecutar seed, carga ni leer/importar Excel durante el reinicio.
- Condición transversal: `uv run pytest` debe terminar verde al final de **cada** tarea. Si la suite falla, esa tarea no se cierra ni se inicia la siguiente. No modificar el `.xlsx` original.

## 9. Trazabilidad RF → tarea → responsabilidad → prueba prevista

| RF | Tarea | Responsabilidad principal | Pruebas previstas |
|---|---|---|---|
| RF-1, RF-2, RF-20 | T9 | Resolución de hojas/cabeceras y validación final de libro real | `test_excel.py`, `test_integracion_excel.py` |
| RF-3, RF-4, RF-6, RF-17 | T6–T7, T9 | Extracción, herencia, campos por hoja y comprobación integral | `test_limpieza.py`, `test_integracion_excel.py` |
| RF-5, RF-9 | T7, T9 | Biblioteca, préstamo, categorías y verificación real | `test_biblioteca.py`, `test_integracion_excel.py` |
| RF-7 | T2, T4, T6, T8–T9 | Cantidad principal/secundaria y conservación en observaciones | `test_texto.py`, `test_limpieza.py`, `test_models.py`, `test_persistencia.py`, `test_integracion_excel.py` |
| RF-8 | T4–T7, T9 | Limpieza tipográfica general y validación final | `test_texto.py`, `test_limpieza.py`, `test_biblioteca.py` |
| RF-10, RF-11, RF-12 | T8–T9 | Sustitución repetible, atómica y legible concurrentemente | `test_persistencia.py`, `test_db.py`, `test_integracion_excel.py` |
| RF-13, RF-14, RF-15 | T9 | Conteos, diferencias de referencia y abortos | `test_validacion.py`, `test_cli.py`, `test_integracion_excel.py` |
| RF-16 | T9 | Duplicados conservados y avisados por fila | `test_validacion.py`, `test_limpieza.py` |
| RF-18, RF-19 | T9 | Informe y protección del libro original | `test_informe.py`, `test_cli.py` |
| RF-21 | T2, T4, T8–T9 | Valor/unidad de concentración y conservación de texto | `test_texto.py`, `test_limpieza.py`, `test_models.py`, `test_integracion_excel.py` |
| RF-22 | T2, T5, T8–T9 | Niveles NFPA, candidatos, residuo descriptivo y destino | `test_limpieza.py`, `test_models.py`, `test_integracion_excel.py` |
| RF-23 | T2, T6, T9 | Estados físicos canónicos y conservación del origen | `test_limpieza.py`, `test_models.py`, `test_integracion_excel.py` |
| RF-24 | T7, T9 | Catálogos abiertos para zona/categoría/recipiente/ubicación | `test_limpieza.py`, `test_biblioteca.py`, `test_integracion_excel.py` |
| RF-25 | T7, T9 | Normalización de marca y extracción etiqueta | `test_limpieza.py`, `test_integracion_excel.py` |
| RF-26 | T7, T9 | Canonización de recipiente y detalles | `test_limpieza.py`, `test_integracion_excel.py` |
| RNF-1, RNF-2, RNF-3, RNF-4, RNF-6, RNF-7 | T9 | Límites operativos, informe español y reproducibilidad | `test_integracion_excel.py`, `test_informe.py`, `test_cli.py` |
| RNF-5 | T3, T8, T10 | Reinicio temporal y controlado, persistencia tras reinicio | `test_db.py`, `test_persistencia.py` |
