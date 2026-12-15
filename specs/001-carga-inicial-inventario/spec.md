# Spec 001 — Persistencia y carga inicial del inventario
Estado: implementada

## Contexto y objetivo

El inventario del Laboratorio de Biofísica (IBE - UCV) vive hoy en un único libro de
cálculo (`.xlsx`) con cuatro hojas: tres de sustancias (Estantes, Nevera y Mesón 3
central) y una de material bibliográfico (Biblioteca). Ese libro es la única fuente de
verdad y no puede modificarse.

El sistema necesita una representación propia del inventario, consultable y estable en el
tiempo, pero esa representación no existe todavía: no hay datos cargados, ni forma
repetible de cargarlos. Sin esta base, cualquier funcionalidad posterior (consulta,
filtros, exportación) construiría sobre vacío.

El objetivo de esta spec es **trasladar el contenido del libro original al inventario del
sistema de forma íntegra, fiel y verificable**, sin interfaz web y sin pérdida de
información salvo las exclusiones explícitas de esta spec. La fidelidad es el criterio
central: el laboratorio no puede permitirse que una expresión como `1L=1,08kg` se convierta
en un número o que 493 reactivos se queden en 480 por un error de limpieza.

El libro es la única fuente de verdad y manda sobre el inventario del sistema: cada carga
lo sustituye por completo, sin fusionar ni conservar registros de cargas anteriores, para
que lo almacenado sea siempre un reflejo exacto del libro vigente. La carga la ejecuta
únicamente el administrador desde la consola del servidor, de forma manual y reproducible;
no habrá pantalla ni botón de carga, ni permisos de carga dentro de la aplicación. Esta
spec cubre solo el contenido de datos; el estado de préstamo del material bibliográfico
arranca como disponible y su gestión posterior se tratará en otra spec.

## Usuarios

- **Administrador del laboratorio.** Persona con acceso físico o remoto a la consola del
  servidor y al libro original; es la única que ejecuta la carga y valida el resultado. No
  existe ningún rol ni permiso de carga dentro de la aplicación.
- **Personal del laboratorio (usuario indirecto).** No ejecuta la carga ni accede a la
  consola; consumirá los datos en specs posteriores. Un dato perdido o deformado aquí lo
  afecta después.

## Historias de usuario

- HU-1. Como administrador del laboratorio, quiero cargar todo el contenido del libro en
  el sistema en un solo paso para no transcribir más de 570 registros a mano.
- HU-2. Como administrador del laboratorio, quiero poder repetir la carga sin generar
  duplicados para corregir el libro y volver a cargarlo con confianza, sabiendo que
  sustituye por completo lo anterior.
- HU-3. Como administrador del laboratorio, quiero que la carga me confirme cuántos
  registros quedaron por zona y en total para saber si fue completa.
- HU-4. Como administrador del laboratorio, quiero que el sistema conserve literalmente
  las cantidades y los valores de riesgo tal como están escritos para no perder
  información del etiquetado real del laboratorio.
- HU-5. Como administrador del laboratorio, quiero que una carga fallida no deje el
  inventario a medias ni lo destruya para poder seguir trabajando con lo que ya había.
- HU-6. Como administrador del laboratorio, quiero que el sistema me avise de filas
  sospechosas (duplicadas, sin ubicación, sin nombre pero con datos) sin descartarlas por
  su cuenta, para decidir yo qué hacer con ellas.
- HU-7. Como administrador del laboratorio, quiero que todos los libros entren como
  disponibles para partir de un estado de préstamo fiable y no de un texto heterogéneo.

## Definiciones

- **Zona:** ubicación física mayor del laboratorio. Son tres: Estantes, Nevera y Mesón 3
  central. Cada zona corresponde a una hoja del libro y cada reactivo registra como zona
  la de su hoja de origen.
- **Ubicación:** sitio físico concreto dentro de una zona (estante, nevera, mesón). En
  Estantes y Nevera puede venir heredada de una fila anterior de la misma hoja. En Mesón 3
  central la ubicación es la propia zona.
- **Categoría:** campo de clasificación del reactivo. En Estantes y Nevera proviene de la
  columna Categoría; en Mesón 3 central proviene de la columna Clasificación.
- **Reactivo:** sustancia o muestra registrada en alguna de las tres hojas de sustancias.
- **Material bibliográfico:** libro o revista registrado en la hoja Biblioteca.
- **Estado de préstamo:** situación de un material bibliográfico respecto a su
  disponibilidad. Tiene al menos dos valores, disponible y prestado. En esta spec el único
  valor canónico que se asigna es el literal `disponible`; el valor `prestado` queda
  reservado para una spec posterior.
- **Reemplazo total:** la carga sustituye íntegramente el inventario anterior, si lo había.
  No hay fusión, ni conservación de registros que ya no aparezcan en el libro, ni registros
  huérfanos de cargas previas.
- **Normalización de espacios:** recorte de los espacios en blanco al inicio y al final de
  un texto y colapso de los espacios internos consecutivos en uno solo.
- **Ubicación heredada:** ubicación física que en el libro aparece escrita una sola vez y
  que se aplica a las filas siguientes de la misma hoja hasta que otra fila fije una
  ubicación distinta. Las filas que solo traen ubicación, sin nombre, también fijan la
  ubicación vigente.
- **Registro duplicado:** dos o más filas del mismo libro que, tras normalizar espacios y
  sin distinguir mayúsculas de minúsculas, coinciden en zona almacenada de origen, nombre y
  marca (o en título, autor y código, en Biblioteca).
- **Conteo de referencia:** los totales del libro original conocido: 493 reactivos (198
  Estantes, 263 Nevera, 32 Mesón 3 central) y 79 registros bibliográficos. Son
  orientativos: sirven para avisar de diferencias, no como contrato ni límite de la carga.
- **Carga:** una ejecución completa del traslado del libro al inventario del sistema.

## Requisitos funcionales

- **RF-1.** CUANDO se inicie una carga, EL SISTEMA debe leer las cuatro hojas reconocidas
  del libro (Estantes, Nevera, Mesón 3 central y Biblioteca) identificándolas por su
  nombre sin distinguir espacios en blanco al inicio o al final.
- **RF-2.** CUANDO el libro contenga hojas adicionales no reconocidas, EL SISTEMA debe
  ignorarlas, no importar nada de ellas e informarlo en el resumen de la carga.
- **RF-3.** CUANDO procese una hoja de sustancias, EL SISTEMA debe crear exactamente un
  registro de reactivo por cada fila con nombre no vacío, conservando los campos que
  provee cada hoja: categoría, ubicación, nombre, marca, fórmula, etiqueta, estado físico,
  concentración, las cantidades (volumen, masa y número de envases), los cuatro valores de
  riesgo NFPA 704 y observaciones, con valor ausente cuando la celda esté vacía. Cada
  reactivo debe registrar como zona la de su hoja de origen (Estantes, Nevera o Mesón 3
  central). El campo recipiente solo se registra en Nevera; categoría y ubicación quedan
  ausentes cuando la hoja no las provee.
- **RF-4.** CUANDO procese la hoja del Mesón 3 central, EL SISTEMA debe tratar la primera
  columna como clasificación y la segunda como nombre del reactivo, almacenar la
  clasificación como categoría del reactivo, registrar Mesón 3 central tanto como zona
  como en su ubicación, y no aplicar herencia de ubicación.
- **RF-5.** CUANDO procese la hoja de Biblioteca, EL SISTEMA debe crear un registro
  bibliográfico por cada fila con título no vacío, conservando título, autor, categoría y
  código, y debe asignar a todos los registros el estado de préstamo canónico `disponible`
  en la carga inicial, ignorando por completo el contenido de la columna de préstamos del
  libro (no se conserva ni se interpreta). SI la columna de préstamos no existe en la hoja,
  ENTONCES su ausencia no impide la carga y todos los registros quedan igualmente como
  `disponible`.
- **RF-6.** EL SISTEMA debe calcular la herencia de ubicación en una única pasada por cada
  hoja de Estantes y Nevera: toda fila con ubicación no vacía, aunque no tenga nombre, fija
  la ubicación vigente para las filas siguientes; las filas sin nombre no generan registro;
  SI una fila de registro no tiene ubicación propia y no existe ninguna fila anterior con
  ubicación en la misma hoja, ENTONCES el registro se conserva sin ubicación y se emite un
  aviso con la hoja y el número de fila. La herencia nunca cruza de una hoja a otra y no se
  aplica en Mesón 3 central.
- **RF-7.** EL SISTEMA debe conservar la representación textual que muestra el libro para
  las cantidades y los valores de riesgo NFPA 704, sin redondear, convertir a número,
  reformatear ni truncar: las celdas de texto se guardan tras el recorte de extremos de
  RF-8, y las celdas numéricas se convierten a su texto mostrado sin añadir decimales ni
  separadores que no aparezcan (por ejemplo `500`, `2`, `0`, `0,98`/`0.98` según se muestre
  o `2015`). La literalidad de este RF se comprueba después del recorte de RF-8; «idénticas»
  en esta spec significa idénticas tras ese recorte. Los espacios en blanco incluyen los
  separables y los no separables.
- **RF-8.** EL SISTEMA debe eliminar los espacios en blanco al inicio y al final de todos
  los campos de texto (incluidos los espacios no separables), sin alterar el contenido
  interno ni las mayúsculas y minúsculas de nombres, marcas, fórmulas, etiquetas y
  observaciones.
- **RF-9.** EL SISTEMA debe unificar las variantes de categoría bibliográfica que solo
  difieren en espacios o capitalización, de forma que una misma categoría escrita de dos
  maneras quede registrada con una sola forma canónica.
- **RF-10.** CUANDO se repita la carga sobre el mismo libro, EL SISTEMA debe dejar el
  inventario con los mismos registros y valores que la primera carga, sin duplicados ni
  residuos de ejecuciones anteriores; no se exige la misma identidad de identificadores
  internos ni un orden concreto de almacenamiento.
- **RF-11.** CUANDO se cargue un libro sobre un inventario que ya contiene datos, EL
  SISTEMA debe reemplazar el inventario anterior en su totalidad, sin fusionar ni conservar
  registros que ya no aparezcan en el libro, dentro de una única operación atómica: o queda
  todo el libro nuevo, o queda intacto el inventario anterior.
- **RF-12.** MIENTRAS se ejecuta una carga, EL SISTEMA debe responder a cualquier lectura
  concurrente del inventario con el inventario anterior completo; nunca con un estado
  intermedio o parcial.
- **RF-13.** CUANDO finalice una carga, EL SISTEMA debe informar los registros válidos
  cargados por hoja y zona y el total, y compararlos con los conteos de referencia (493
  reactivos: 198 Estantes, 263 Nevera, 32 Mesón 3 central; 79 registros bibliográficos).
  Con el libro original se esperan esos valores, pero una diferencia no invalida la carga
  (RF-14).
- **RF-14.** SI los conteos de registros válidos de una carga difieren de los de
  referencia, pero el libro contiene al menos un registro válido, ENTONCES EL SISTEMA debe
  cargar el libro igualmente, sin abortar, sustituir el inventario según RF-11 y emitir un
  aviso por hoja con los registros válidos encontrados frente a los de referencia
  (Estantes 198, Nevera 263, Mesón 3 central 32, Biblioteca 79), más un aviso de total si
  procede. Cuando existía un inventario previo, el aviso debe indicar de forma explícita
  que ha sido sustituido.
- **RF-15.** SI el archivo no existe, no puede leerse o no es un libro de cálculo válido,
  si al libro le falta alguna de las cuatro hojas reconocidas, si falta la columna mínima
  descrita en RF-20, o si el libro no produce ningún registro válido (solo encabezados, o
  todas las filas vacías), ENTONCES EL SISTEMA debe abortar sin modificar el inventario e
  indicar la causa concreta (archivo, hoja, columna o ausencia de datos).
- **RF-16.** SI dos o más filas coinciden como registro duplicado, ENTONCES EL SISTEMA
  debe conservar todos los registros implicados e informar de cada uno de ellos con su
  hoja y número de fila; nunca debe descartar filas automáticamente.
- **RF-17.** SI una fila no tiene ni nombre ni título, ENTONCES EL SISTEMA debe ignorarla
  y no contarla en los totales, emitiendo además un aviso con la hoja y el número de fila
  si la fila contiene algún otro dato. SI la fila tiene nombre o título pero el resto de
  campos están vacíos, ENTONCES EL SISTEMA debe conservarla como registro válido.
- **RF-18.** CUANDO termine cualquier carga, con éxito o abortada, EL SISTEMA debe emitir
  un informe legible en español con el resultado, los conteos por hoja disponibles, los
  avisos emitidos y la causa del aborto si la hubo.
- **RF-19.** EL SISTEMA nunca debe escribir, mover ni modificar el libro de cálculo de
  origen, ni siquiera cuando la carga aborte.
- **RF-20.** EL SISTEMA debe identificar las columnas de cada hoja por su encabezado,
  recortando los espacios en blanco al inicio y al final. En Estantes, Nevera y Mesón 3
  central la cabecera ocupa las dos primeras filas: la primera nombra los bloques y la
  segunda completa Fórmula, Clasificación, volumen, masa, número de envases y los cuatro
  valores de riesgo NFPA 704; ninguna fila de cabecera se trata como registro. En Biblioteca
  la cabecera ocupa únicamente la primera fila y los datos empiezan en la segunda. La
  única columna obligatoria es la que contiene el nombre del registro (`Nombre` en las
  hojas de sustancias y `Libro` en Biblioteca); SI falta esa columna en una hoja
  reconocida, ENTONCES la carga aborta según RF-15. Las columnas desconocidas se ignoran y
  las columnas opcionales ausentes dejan el valor correspondiente como ausente.

## Requisitos no funcionales

- **RNF-1.** La carga completa del libro original debe terminar en menos de 60 segundos en
  el servidor del laboratorio (Raspberry Pi 4 de 2 GB), medido de inicio a fin de la
  ejecución.
- **RNF-2.** La carga no debe superar un pico de 300 MB de memoria adicional, medido como
  pico de memoria residente del proceso de carga por encima de su nivel en reposo, para no
  agotar los 2 GB del servidor ni forzar el uso de memoria de intercambio.
- **RNF-3.** El inventario completo del libro original (del orden de 572 registros) no debe
  ocupar más de 20 MB de almacenamiento.
- **RNF-4.** La carga no debe requerir conexión a internet ni servicios en segundo plano
  adicionales; debe funcionar con el servidor apagado para el resto del mundo.
- **RNF-5.** El inventario cargado debe sobrevivir a un reinicio del servidor sin
  necesidad de volver a cargar el libro.
- **RNF-6.** Todos los mensajes y el informe de carga deben estar en español y describir el
  problema en términos del laboratorio (hoja, fila, columna), sin trazas técnicas crudas.
- **RNF-7.** La carga debe ser reproducible: dos ejecuciones consecutivas sobre el mismo
  libro deben producir informes con conteos idénticos.

## Casos límite

- **Cantidades mixtas:** celdas con texto y números mezclados (`20 ml`, `1L=1,08kg`,
  `1 C/U`, `2 o 3`, `0.5L`) se conservan literalmente; ninguna se convierte ni se descarta.
  Las celdas numéricas se recuperan como su texto mostrado: `500.0` como `500`, `2.0` como
  `2`, `0.0` como `0`.
- **Riesgo NFPA con texto libre o vacío:** se conserva el texto; una celda vacía queda como
  valor ausente, no como `0`.
- **Etiqueta heterogénea en Nevera:** la columna mezcla códigos, años (`2015`, `2017`) y
  marcas (`Marca: SIGMA`); se conserva el texto limpio sin imponer formato. Un año numérico
  como `2015.0` se recupera como `2015`.
- **Espacio no separable en una celda de texto** (por ejemplo `'\xa060 mL'` en Nevera): se
  recorta como espacio en blanco y queda `60 mL` (RF-8).
- **Encabezados con espacios finales** (`Ubicación `, `Categoría `, `Préstamos `,
  `Cantidad inicial `): se recortan al identificar las columnas (RF-20).
- **Encabezados partidos en dos filas:** en Estantes, Nevera y Mesón 3 central las
  columnas de cantidades y de riesgo NFPA están subdivididas en una segunda fila de
  encabezado; la carga no debe tomar ninguna de las dos filas de cabecera como dato ni
  como registro. En Biblioteca la cabecera es solo la primera fila y los datos empiezan en
  la segunda.
- **Encabezado desplazado en Mesón 3 central:** la primera columna es clasificación y el
  nombre está en la segunda; un mapeo posicional ingenuo perdería los nombres. La segunda
  fila de cabecera trae Clasificación y Fórmula.
- **Filas solo-ubicación:** en Estantes y Nevera hay filas con ubicación y sin nombre (12 en
  Estantes, 1 en Nevera); no generan registro, pero fijan la ubicación vigente para las
  filas siguientes (RF-6).
- **Primera fila de la hoja sin ubicación:** si una fila de registro no tiene ubicación y
  ninguna anterior de la misma hoja la tiene, queda sin ubicación y se avisa; no se hereda
  de otra hoja ni de otro libro.
- **Filas totalmente vacías**, incluidas las de relleno al final de la hoja: se ignoran y
  no alteran los conteos. Si una fila sin nombre contiene otros datos, se ignora y además
  se avisa (RF-17).
- **Nombre repetido en la misma zona almacenada y marca:** se conservan todos los registros
  implicados y se informa cada uno como duplicado, usando la normalización de espacios y
  sin distinguir mayúsculas.
- **Categoría bibliográfica con espaciado o capitalización irregular** (`Fisiología y b...`
  frente a `Fisiología y B...`): se unifica en una sola categoría canónica.
- **Hoja renombrada con espacio extra o espacio final:** se reconoce igualmente.
- **Hoja adicional desconocida** en el libro: se ignora y se informa.
- **Hoja reconocida presente pero vacía:** si el libro tiene al menos un registro válido en
  el resto de hojas, la carga se completa y se avisa por la hoja vacía.
- **Columna de préstamos ausente en Biblioteca:** no impide la carga; todos los libros
  quedan como `disponible`.
- **Libro con solo encabezados, o con todas las filas vacías:** no produce ningún registro
  válido; es un libro sin datos y la carga aborta según RF-15 sin destruir el inventario
  previo.
- **Libro con datos pero totales distintos a la referencia** (por ejemplo, 500 reactivos o
  70 bibliográficos): la carga se completa igualmente, sustituye el inventario anterior y
  emite un aviso por hoja con encontrados frente a los de referencia (RF-14). No es un
  aborto.
- **Columna de préstamos con cualquier contenido** (`Sí`, una fecha, un nombre): se ignora
  por completo; todos los libros quedan como `disponible` (RF-5).
- **Libro nuevo con menos filas que el anterior:** los registros que ya no figuran en el
  libro desaparecen del inventario; no quedan huérfanos (reemplazo total).
- **Carga interrumpida a mitad** (corte de energía o cancelación): el inventario anterior
  debe quedar intacto y legible por el sistema.

## Fuera de alcance

- Interfaz web: cualquier pantalla, tabla o vista de consulta.
- Búsqueda, filtros por zona, filtros por riesgo NFPA y ordenación.
- CRUD: alta, edición o baja de registros desde la aplicación.
- Exportación del inventario a `.xlsx`.
- Autenticación, autorización, roles y permisos en la aplicación.
- Ejecución de la carga desde la interfaz web, mediante botón, o por personas distintas del
  administrador; la carga solo se lanza a mano desde la consola del servidor.
- Copias de seguridad y restauración del inventario.
- Modificación del libro de cálculo original.
- Importación desde formatos distintos de `.xlsx` o desde la interfaz web.
- Carga parcial o selectiva de una sola hoja.
- Sincronización automática o detección de cambios del libro: la carga es manual.
- Historial de préstamos: a quién, en qué fecha, devoluciones, vencimientos y cambio de
  estado al valor `prestado`. La carga solo deja todos los materiales como `disponible`.

## Criterios de finalización

1. Existe un mecanismo reproducible, lanzado a mano desde la consola del servidor, que
   carga el libro original, informa los registros válidos por hoja y zona frente a los
   conteos de referencia y coincide con ellos: 493 reactivos (198 Estantes, 263 Nevera, 32
   Mesón 3 central) y 79 registros bibliográficos, sin que una eventual diferencia invalide
   la carga (RF-13, RF-14).
2. Una segunda ejecución consecutiva sobre el mismo libro deja los mismos registros y
   valores, sin duplicados ni residuos de la ejecución anterior.
3. Cargar un libro con menos filas que el anterior elimina del inventario los registros que
   ya no figuran en él, sin dejar huérfanos.
4. Al menos cinco expresiones mixtas reales de cantidades, cinco valores NFPA y celdas
   numéricas representativas (por ejemplo `500.0` como `500`, `2015.0` como `2015`) se
   recuperan idénticas al texto mostrado por el libro, tras el recorte de extremos de RF-8.
5. En la carga del libro original, todos los registros de Estantes y Nevera tienen
   ubicación no vacía. Si otra carga encuentra una fila sin ubicación y sin ninguna
   anterior en la misma hoja, el registro se conserva sin ubicación y se avisa (RF-6).
6. Un libro con datos pero con totales distintos a la referencia se carga igualmente, avisa
   por hoja con los encontrados frente a los de referencia y deja el inventario sustituido
   (RF-14).
7. Un libro inválido o sin ningún registro válido aborta sin alterar el inventario previo y
   deja un informe en español que identifica la causa (RF-15).
8. Todos los registros bibliográficos quedan con estado de préstamo `disponible` y ningún
   valor de la columna de préstamos del libro se conserva.
9. Los duplicados detectados se conservan todos y se informan con su hoja y número de fila
   (RF-16).
10. Dos lecturas concurrentes lanzadas durante una carga devuelven ambas el inventario
    anterior completo; ninguna devuelve un estado intermedio (RF-12).
11. El libro original conserva la misma huella digital (hash) del archivo antes y después
    de cada carga.
12. La carga completa del libro original termina en menos de 60 segundos en el servidor del
    laboratorio (Raspberry Pi 4 de 2 GB), medido de inicio a fin (RNF-1).
13. El pico de memoria residente adicional del proceso de carga se mantiene por debajo de
    300 MB (RNF-2).
14. El inventario completo ocupa menos de 20 MB de almacenamiento (RNF-3).
15. Tras reiniciar el servidor, el inventario sigue completo y legible sin volver a cargar
    el libro (RNF-5).
16. Existe al menos una prueba automatizada por cada RF, todas en verde, con una matriz de
    trazabilidad RF ↔ prueba.

## Dudas abiertas

Ninguna.
