---
name: excel-ibe
description: Úsala cuando trabajes con el Excel original del Laboratorio de Biofísica: lectura, importación por consola, normalización, verificaciones o futuras exportaciones definidas por una spec aprobada.
---

# Guía Excel — Inventario de Biofísica (IBE - UCV)

## Alcance y estado del proyecto

- La importación vigente se realiza por consola con `uv run python scripts/seed_excel.py`; reemplaza totalmente los registros de `reactivo` y `material_bibliografico` en una operación transaccional.
- Antes de ejecutar una carga contra la BD del laboratorio, obtener autorización explícita: la carga sustituye todas las filas existentes. Consultar `MEMORY.md` para el estado actual de la BD; no asumir que está vacía ni poblada.
- El Excel original es de solo lectura y nunca debe sobrescribirse, moverse ni modificarse.
- La spec 001 cubre persistencia e importación; no implementa interfaz web ni exportación desde la UI. Diseñar esas funciones únicamente cuando exista una spec posterior aprobada.
- Las cifras del libro original (493 reactivos: 198 Estantes, 263 Nevera, 32 Mesón 3 central; 79 bibliográficos) son conteos de referencia. Si cambian, informar la diferencia; no descartar una carga válida por no coincidir.

## Libro fuente y lectura

El libro `data/inventario lab biofisica ibe.xlsx` contiene cuatro hojas cuyos nombres reales pueden tener espacios finales:

- `Estantes ` → zona `Estantes`.
- `Nevera ` → zona `Nevera`.
- `Mesón 3 central ` → zona `Mesón 3 central`.
- `Biblioteca ` → materiales bibliográficos.

Reglas de lectura actuales:

- Usar el lector OpenPyXL de `inventario_ibe/ingesta/excel.py` (`load_workbook` con `data_only=True`) y conservar el `number_format` de cada celda para `texto_mostrado`.
- Resolver las hojas y columnas por nombre normalizado, no por el índice fijo de hoja o de columna. Recortar espacios de nombres de hojas y encabezados.
- Las hojas de sustancias tienen dos filas de encabezado; Biblioteca tiene una. No tratar encabezados como datos.
- No usar `pandas.read_excel(dtype=str)`: puede coaccionar números y pierde información del formato de celda. Pandas está en las dependencias, pero no es el lector vigente del libro original.
- La lectura puede devolver números como `int` o `float`; convertirlos según el formato mostrado de Excel, no mediante `str(valor)` a ciegas.

## Campos: Excel fuente → modelos actuales

Los encabezados de volumen y masa del Excel son datos fuente; **no** son columnas actuales de `Reactivo` llamadas `volumen_ml`, `masa_g`, `volumen` o `masa`.

| Dato fuente | Campo(s) actuales | Tratamiento |
|---|---|---|
| `volumen (ml)` y `masa (g)` | `Reactivo.cantidad: float \| None`, `unidad: str \| None` | Se elige un único par principal. Si ambos valores son numéricos simples, masa prevalece para `Sólido`; volumen para `Líquido`, `Otros` o estado vacío. El valor secundario y los textos no numéricos van a `observaciones`. |
| `concentracion` | `concentracion_valor: float \| None`, `concentracion_unidad: str \| None` | Separar número y unidad solo si cumplen la gramática y las unidades admitidas. `Puro` puede almacenarse sin valor numérico. |
| `nro. de envases` | `nro_envases: int \| None` | Guardar como entero solo una secuencia no vacía de dígitos ASCII `0`–`9`; el resto se conserva en `observaciones`. |
| NFPA salud, inflamabilidad y reactividad | `nfpa_salud`, `nfpa_inflamabilidad`, `nfpa_reactividad: int \| None` | Niveles enteros de 0 a 4; rangos y múltiples candidatos se resuelven según RF-22. |
| NFPA específico y demás texto descriptivo | `nfpa_especifico: str \| None`, `observaciones: str \| None` | Mantener la descripción y el texto rechazado sin pérdida, con RF-8 y el orden de RF-7/RF-22. |
| `Clasificación` en Mesón 3; `Categoría` en Estantes/Nevera | `Reactivo.categoria` | En Mesón 3, la clasificación fuente se almacena en `categoria`; no hay campo ORM `clasificacion` separado. |
| `Categoría` de Biblioteca | `MaterialBibliografico.categoria: str \| None` | Texto normalizado con equivalencias explícitas; los valores no enumerados permanecen abiertos. |

`MaterialBibliografico` conserva su esquema actual: `titulo`, `autor`, `categoria`, `codigo` y `estado_prestamo`; todos los libros importados reciben `disponible`. La columna fuente `Préstamos` se ignora por completo.

## Limpieza y reglas de importación

### Texto general y ubicaciones

- Sustituir espacios no separables (`\xa0`), recortar extremos, colapsar espacios internos consecutivos y quitar una coma final suelta.
- En `nombre` y `ubicacion`, capitalizar únicamente la primera letra, sin alterar el resto del texto.
- En Estantes y Nevera, heredar la ubicación en una pasada: una fila solo-ubicación actualiza la ubicación vigente antes de continuar con las filas siguientes. Esa fila no crea registro ni aviso por falta de nombre.
- Una fila sin nombre/título con datos en columnas reconocidas genera aviso; datos solo en columnas desconocidas o en `Préstamos` no lo generan.

### Números, cantidades y concentración

- La mantisa no lleva signo inicial; admite como máximo un decimal con punto o coma. Notación científica `e`/`E` sí se admite y el exponente puede llevar signo. `1.234` y `1,234` son decimales, no miles; un espacio no separa miles.
- Unidades de cantidad: `ml`, `L`, `µL`, `g`, `kg`, `mg`. Sin unidad explícita, usar `ml` para el origen volumen y `g` para masa. No convertir entre unidades ni redondear intencionalmente.
- Unidades de concentración: `%`, `M`, `mM`, `µM`, `N`, `mg/mL`, `X`, `Puro`. `μM` (mu griega) y `uM` (u latina) se normalizan a `µM`.
- Equivalencias, razones, rangos, texto libre y unidades no reconocidas no se convierten a números: se conservan en observaciones después de RF-8.

### NFPA y estado físico

- NFPA admite niveles de 0 a 4. Los rangos con `o`, `-`, `/` o `a` cuentan como un candidato y toman el extremo mayor; entre candidatos se elige el nivel mayor. Los empates se resuelven por la primera aparición de izquierda a derecha, se asigna el nivel una sola vez y se eliminan candidatos duplicados con ese máximo; candidatos no máximos permanecen en el residuo.
- Extraer el rango completo o el token numérico asignado, según corresponda. Del texto restante, retirar solo comas, puntos y coma y espacios residuales adyacentes a candidatos retirados; conservar los demás signos y el texto descriptivo. Sin residuo no crear fragmento vacío. La descripción va a `nfpa_especifico` si está vacío; de lo contrario, a `observaciones`, siguiendo RF-22.
- `estado_fisico` solo puede ser `Sólido`, `Líquido` u `Otros`; las entradas que combinen sólido y líquido, por ejemplo `Sólido/Líquido` o `Sólido y líquido`, se normalizan a `Otros` y su texto limpio se conserva en observaciones. Una celda vacía permanece ausente.

### Categorías, marcas y recipientes

- Biblioteca: las variantes de `Biología celular` que difieran solo en tildes, mayúsculas/minúsculas o espacios se canonizan como `Biología celular`. Aplicar únicamente equivalencias explícitas para otras erratas: `Revista Cienfi` → `Revista científica`; `Fisicoquimica` → `Fisicoquímica`. No crear equivalencias heurísticas para categorías nuevas.
- Marcas: `SIGMA`/`Sigma` → `Sigma`; `J.T.Baker`/`J.T. Baker` → `J.T. Baker`; `Riedel de Haën`/`Riedel-de-Haën` → `Riedel-de-Haën`. Si `etiqueta` empieza con `Marca:` (sin distinguir mayúsculas), extraer y normalizar la marca según RF-25. Con `marca` vacía, guardar allí la marca y dejar en `etiqueta` solo el texto posterior a la coma; con una marca previa, conservar el campo y dejar la marca extraída normalizada junto al texto restante en `etiqueta`. Si no se extrae una marca no vacía, mantener `marca` y conservar `etiqueta` limpia completa.
- Recipientes: `Viales` → `Vial`; `Tubo de ensayo` → `Tubo`; `Toper de plástico` y `Recipiente de plástico blanco/cuadrado` → `Recipiente plástico`; `Botella grande` y `Botella de plástico` → `Botella`; `Frasco de compota de vidrio` → `Frasco`. A `observaciones` no se añade detalle para `Viales`, `Tubo de ensayo` ni `Toper de plástico`; en las otras variantes se conserva, respectivamente, `blanco/cuadrado`, `grande`, `de plástico` y `de compota de vidrio`, tras RF-8.
- `zona`, `ubicacion`, `categoria` y `recipiente` son textos abiertos normalizados; no restringirlos a enums cerrados.

## Observaciones, persistencia y seguridad

- Concatenar `observaciones` en este orden, omitiendo ausentes y separando con `; `: contenido previo; fragmentos RF-7 (Volumen, Masa, Concentración, cantidad secundaria, Envases y descripciones NFPA en orden salud/inflamabilidad/reactividad); texto de origen del estado físico; detalles de recipiente al final.
- El seed reemplaza totalmente ambas tablas dentro de la garantía transaccional existente; SQLite debe conservar WAL. No ejecutar el reinicio especial de esquema durante la carga normal.
- Los duplicados se conservan y se informan; nunca eliminarlos automáticamente. Comprobar el informe y los conteos de referencia después de una carga autorizada.
- No ejecutar la carga contra la BD con datos sin autorización explícita. No modificar el `.xlsx` original ni usarlo para recuperación sin autorización.
- Para validar cambios, ejecutar `uv run pytest`; las pruebas de integración usan el libro en solo lectura y una BD temporal.

## Interfaz y exportación

La importación por consola está implementada. La interfaz de consulta, filtros y exportación desde la aplicación no forman parte de la spec 001; no asumir que existe un flujo de exportación web ni implementar uno sin una spec aprobada.