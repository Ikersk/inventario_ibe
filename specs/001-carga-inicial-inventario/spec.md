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
- HU-4. Como administrador del laboratorio, quiero que el sistema represente las cantidades,
  concentraciones y riesgos en campos utilizables sin perder expresiones textuales ni datos
  secundarios para conservar la información del etiquetado real del laboratorio.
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
- **Estado físico canónico:** valor normalizado de estado físico de un reactivo. Sus únicas
  opciones son `Sólido`, `Líquido` y `Otros`; una celda vacía permanece ausente. Las
  combinaciones que indiquen ambos estados, incluidas las expresadas con `/` o la conjunción
  `y`, sin distinguir orden ni mayúsculas/minúsculas, se normalizan a `Otros`.
- **Reemplazo total:** la carga sustituye íntegramente el inventario anterior, si lo había.
  No hay fusión, ni conservación de registros que ya no aparezcan en el libro, ni registros
  huérfanos de cargas previas.
- **Normalización de espacios:** recorte de los espacios en blanco al inicio y al final de
  un texto y colapso de los espacios internos consecutivos en uno solo.
- **Cantidad numérica simple:** un único valor numérico sin signo inicial en la mantisa (no
  admite `+` ni `-` al inicio), con como máximo un separador decimal opcional, punto o coma,
  seguido opcionalmente por una unidad reconocida. También admite notación científica con `e`
  o `E` y un exponente entero que puede llevar signo `+` o `-`, por ejemplo `1e3` y `1E-3`;
  el signo del exponente no cuenta como signo inicial de la mantisa. No incluye equivalencias,
  rangos, razones ni texto descriptivo. `1.234` y `1,234` representan decimales, no miles; el
  espacio no se acepta como separador de miles, por lo que `1 234` no es una cantidad numérica
  simple. Si el valor numérico de volumen o masa no incluye unidad, esta se toma de su columna
  de origen: ml para volumen y g para masa.
- **Texto no numérico de cantidad o concentración:** cualquier valor de esas celdas que no
  pueda representarse como un único número y una unidad reconocida; incluye equivalencias,
  rangos, razones y texto libre. Se conserva en observaciones, no se descarta. La unidad de
  concentración `Puro` es una excepción explícita: puede registrarse sin valor numérico.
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
  concentración (valor y unidad), cantidad (valor y unidad), número de envases, los cuatro
  campos NFPA 704 y observaciones, con valor ausente cuando la celda esté vacía o no sea
  aplicable. La cantidad y la unidad sustituyen los campos de volumen y masa; las reglas de
  selección y conservación de ambos valores se especifican en RF-7. Cada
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
- **RF-7.** CUANDO procese las columnas de volumen y masa, EL SISTEMA debe representar sus
  valores numéricos simples en los campos `cantidad` (float opcional) y `unidad` (str
  opcional), sin conversiones entre unidades. La mantisa de una cantidad numérica simple no
  lleva signo inicial: valores como `+2` y `-2` no se aceptan como numéricos y se conservan
  como texto no numérico según RF-8. Admite como máximo un separador decimal, punto o coma;
  `1.234 ml` y `1,234 ml` son decimales, no cantidades con separador de miles; `1 234 ml` no
  es numérico. También admite notación científica con `e` o `E` y exponente entero con signo
  opcional, por ejemplo `1e3 ml` y `1E-3 ml`; el signo del exponente no es un signo inicial.
  Si solo uno de los dos
  campos de origen contiene una cantidad numérica simple válida, esa cantidad y su unidad
  deben ser la principal. Si ambos contienen texto no numérico o equivalencias, EL SISTEMA debe dejar
  `cantidad` y `unidad` ausentes y conservar ambos valores completos en `observaciones`
  después de aplicarles la limpieza tipográfica de RF-8. Si uno contiene texto no numérico
  o una equivalencia y el otro una cantidad numérica simple válida, EL SISTEMA debe conservar
  el texto no numérico completo en `observaciones` después de aplicar la limpieza tipográfica
  de RF-8 y usar la cantidad numérica como principal. Si ambos contienen cantidades
  numéricas simples válidas, prevalece la masa cuando `estado_fisico` sea `Sólido` y prevalece el
  volumen cuando sea `Líquido`, `Otros` o esté ausente. El valor no prevalente se conserva
  en `observaciones` con la etiqueta `Volumen secundario:` o `Masa secundaria:`
  según corresponda. Para valores numéricos sin unidad explícita, se aplica la unidad de su
  columna de origen (ml o g). Las unidades reconocidas son ml, L, µL, g, kg y mg; un valor
  con otra unidad se trata como texto no numérico. No se convierte ni redondea el valor
  numérico. `nro_envases` debe ser int opcional: solo se asigna cuando su valor es una
  secuencia no vacía de dígitos ASCII del `0` al `9`, sin signo, punto decimal ni exponente;
  cualquier otro contenido se conserva íntegro en `observaciones`. Todo
  texto no numérico de cantidad o concentración que no quede representado en sus campos
  estructurados se conserva íntegro después de aplicar RF-8. En `observaciones`, EL SISTEMA
  debe dejar primero el contenido preexistente y añadir después, separados por `; `, los
  valores presentes en este orden: volumen no numérico (`Volumen:`), masa no numérica
  (`Masa:`), concentración no numérica (`Concentración:`), cantidad secundaria (etiquetada
  `Volumen secundario:` o `Masa secundaria:`), envases no numéricos (`Envases:`) y
  descripciones NFPA (`NFPA salud:`, `NFPA inflamabilidad:`, `NFPA reactividad:`). Debe omitir los elementos
  ausentes y no crear fragmentos vacíos. Esta regla de orden y separación también se aplica
  a los datos remitidos a `observaciones` por RF-21 y RF-22. Conservar íntegro el texto no
  numérico significa conservar su contenido completo después de aplicar RF-8, no mantener
  la grafía bruta de la celda.
- **RF-8.** EL SISTEMA debe aplicar a los textos importados (excepto los campos numéricos y
  unidades canónicas) limpieza tipográfica general: sustituir espacios no separables
  (`\xa0`) por espacios normales, recortar extremos, colapsar espacios internos
  consecutivos y quitar una coma final suelta. En `nombre` y `ubicacion`, además, debe
  capitalizar únicamente la primera letra, sin cambiar el resto del texto. No debe perder
  contenido descriptivo al normalizar: cualquier detalle que se retire de un valor
  normalizado se conserva en `observaciones`.
- **RF-9.** CUANDO procese categorías de Biblioteca, EL SISTEMA debe normalizar como
  `Biología celular` las variantes que solo difieran en tildes, mayúsculas/minúsculas o
  espacios. Cualquier errata distinta debe tener una equivalencia explícita para normalizarse;
  se incluyen `Revista Cienfi` → `Revista científica` y `Fisicoquimica` → `Fisicoquímica`.
  Las categorías sin equivalencia explícita se conservan normalizadas como textos abiertos.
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
  si contiene un valor en alguna columna reconocida distinta de nombre o título, salvo la
  ubicación cuando sea una fila que solo fija la ubicación heredada. Los valores de
  columnas desconocidas no cuentan para este aviso, porque se ignoran según RF-20; la
  columna de préstamos tampoco cuenta, porque se ignora por completo según RF-5. SI la fila
  tiene nombre o título pero el resto de campos están vacíos, ENTONCES EL SISTEMA debe
  conservarla como registro válido.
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
- **RF-21.** CUANDO procese concentración, EL SISTEMA debe separar una cantidad numérica
  simple de su unidad y guardarlas como `concentracion_valor` (float opcional) y
  `concentracion_unidad` (str opcional), sin convertir ni redondear el valor. Para este
  requisito, la mantisa de una cantidad numérica simple no lleva signo inicial (no admite `+`
  ni `-` al inicio), tiene como máximo un separador decimal, punto o coma, y va seguida de una
  unidad admitida. `1.234 mM` y `1,234 mM` representan decimales, no miles; `1 234 mM` no es
  una cantidad numérica simple. Se admite también notación científica con `e` o `E` y exponente
  entero con signo opcional: por ejemplo, `1e3 mM` y `1E-3 mM` son numéricos; el signo del
  exponente no es un signo inicial de la mantisa. Por ejemplo, `2,5 mM` se separa en el valor
  `2,5` y la unidad `mM`. Las unidades admitidas son %, M, mM, µM, N, mg/mL, X y Puro;
  las grafías `μM` (mu griega) y `uM` (u latina) se reconocen como variantes de `µM` y se
  normalizan a `µM`. Un texto, rango, razón, equivalencia o unidad no reconocida (excepto el
  valor unitario `Puro`) se conserva completo en `observaciones` después de aplicar RF-8,
  con la etiqueta `Concentración:` y en el orden establecido por RF-7; si solo aparece
  `Puro`, EL SISTEMA debe conservarlo como unidad aunque no haya valor numérico.
- **RF-22.** CUANDO procese `nfpa_salud`, `nfpa_inflamabilidad` o `nfpa_reactividad`, EL
  SISTEMA debe guardar los niveles numéricos de 0 a 4 como int; si la celda expresa un
  rango con extremos numéricos válidos separados por `o`, `-`, `/` o `a` (por ejemplo,
  `2 o 3`, `2-3`, `2/3` o `2 a 3`), debe tratar el rango completo como un candidato y
  asignar su extremo más alto. Si la celda contiene más de un candidato numérico válido,
  EL SISTEMA debe asignar el mayor de los niveles candidatos (para cada rango, su extremo
  más alto). Cuando varios candidatos alcancen ese mismo máximo, EL SISTEMA debe asignar
  el nivel una sola vez, tomar como representante el primer candidato máximo de izquierda
  a derecha y eliminar los demás candidatos cuyo valor sea ese máximo. Para candidatos
  con valores distintos, el candidato representativo se determina igualmente por su
  primera aparición entre los que alcanzan el máximo y los demás candidatos permanecen
  sujetos a la regla de conservación descrita a continuación. Cuando haya uno o más
  candidatos válidos, EL SISTEMA debe extraer del texto el token del candidato
  representativo: si es un rango, se extrae el token de rango completo; si es un candidato
  independiente, se extrae su token numérico. Todo el texto que reste tras extraer el
  candidato representativo y eliminar los candidatos duplicados con el valor máximo,
  incluidos los candidatos con valores distintos no elegidos, debe conservarse después
  candidatos y los separadores internos que formen parte de ese texto. Al retirar tokens
  candidatos, EL SISTEMA debe retirar todos los caracteres consecutivos de la lista formada
  por comas, puntos y coma y espacios que queden como residuales junto a esos tokens
  retirados, incluidos los que queden en los extremos del texto restante. Cualquier otro
  signo se conserva; también se conserva el texto descriptivo situado entre candidatos y
  los separadores internos que formen parte de ese texto. Después de esa limpieza, si no
  queda texto descriptivo, el fragmento se considera ausente y no se crea una descripción
  vacía. Si `nfpa_especifico` está vacío, ese fragmento se conserva allí; si ya
  contiene un valor, se añade a `observaciones` con la etiqueta del campo (`NFPA salud:`,
  `NFPA inflamabilidad:` o `NFPA reactividad:`), en el orden establecido por RF-7 y sin
  sobrescribir datos. Si la celda no contiene un nivel o rango válido, todo su contenido
  se trata como un único fragmento descriptivo y se conserva en `nfpa_especifico` si está
  vacío o, en caso contrario, se añade a `observaciones` con la etiqueta del campo y en
  el orden establecido por RF-7, sin convertirlo en nivel. Una celda vacía permanece
  ausente.
- **RF-23.** CUANDO importe estado físico, EL SISTEMA debe normalizarlo exclusivamente a
  `Sólido`, `Líquido` u `Otros`. CUANDO el valor indique explícitamente ambos estados,
  incluidos los expresados con `/` o la conjunción `y` (por ejemplo, `Sólido/Líquido` o
  `Sólido y líquido`), sin distinguir el orden ni mayúsculas/minúsculas, EL SISTEMA debe
  asignar `Otros` y conservar el texto de origen en `observaciones` después de aplicar RF-8.
  CUANDO indique únicamente uno, EL SISTEMA debe asignar `Sólido` o `Líquido` respectivamente.
  Los valores que no identifiquen explícitamente ninguno de los dos también se normalizan a
  `Otros` (incluidos gel, semisólido y gaseoso); cuando sean no vacíos, EL SISTEMA debe
  conservar su texto de origen, normalizado según RF-8, en `observaciones`. En todos los casos
  de texto conservado, el contenido preexistente de `observaciones` debe mantenerse primero y
  los fragmentos deben concatenarse con `; `; si coinciden otros fragmentos remitidos por
  RF-7, se añaden primero en el orden establecido allí y después el texto de estado físico,
  sin prefijo adicional. Una celda vacía permanece ausente.
- **RF-24.** EL SISTEMA debe mantener `zona`, `clasificacion`, `recipiente`, `ubicacion`,
  las categorías de reactivos de Estantes y Nevera y la categoría de Biblioteca como textos
  normalizados, sin limitar sus valores a un catálogo cerrado, para permitir que puedan
  incorporarse valores nuevos mediante una futura interfaz. Este requisito no implica
  implementar interfaz ni CRUD en esta spec. La limpieza y las normalizaciones de RF-8 y
  RF-9 no deben impedir conservar una variante nueva que no figure entre las formas canónicas
  conocidas.
- **RF-25.** CUANDO `etiqueta` comience por `Marca:` sin distinguir mayúsculas, EL SISTEMA
  debe extraer el texto de marca hasta la primera coma y normalizarlo. SI `marca` está vacía
  o ausente y el texto extraído no está vacío, ENTONCES EL SISTEMA debe guardar allí la
  marca extraída y dejar en `etiqueta` únicamente el texto posterior a la primera coma, o
  valor ausente si no queda texto. SI `marca` ya contiene un valor y el texto extraído no
  está vacío, ENTONCES EL SISTEMA debe conservarlo sin reemplazarlo y conservar en
  `etiqueta` la marca extraída normalizada seguida del texto posterior a la primera coma,
  si lo hay, separando ambos con una coma y sin añadir el prefijo `Marca:`. SI no se puede
  extraer una marca no vacía (por ejemplo, `Marca:` o `Marca: , 2018`), ENTONCES EL SISTEMA
  debe dejar `marca` sin cambios y conservar `etiqueta` completa, sujeta únicamente a la
  limpieza tipográfica general de RF-8. La normalización de marcas debe unificar, como
  mínimo, `SIGMA`/`Sigma` a `Sigma`, `J.T.Baker`/`J.T. Baker` a `J.T. Baker` y
  `Riedel de Haën`/`Riedel-de-Haën` a `Riedel-de-Haën`.
- **RF-26.** CUANDO importe recipientes, EL SISTEMA debe unificar plurales y variantes
  conocidas a estas formas: `Viales` → `Vial`, `Tubo de ensayo` → `Tubo`, `Toper de
  plástico` y `Recipiente de plástico blanco/cuadrado` → `Recipiente plástico`, `Botella
  grande` y `Botella de plástico` → `Botella`, y `Frasco de compota de vidrio` → `Frasco`.
  Para las variantes `Viales`, `Tubo de ensayo` y `Toper de plástico` no se añade ningún
  fragmento a `observaciones`; en particular, `de ensayo` no se extrae de `Tubo de ensayo`.
  Para `Recipiente de plástico blanco/cuadrado`, `Botella grande`, `Botella de plástico` y
  `Frasco de compota de vidrio`, EL SISTEMA debe añadir respectivamente `blanco/cuadrado`,
  `grande`, `de plástico` y `de compota de vidrio` a `observaciones`, tras aplicar RF-8 y sin
  añadirles otro prefijo. Cada detalle de recipiente presente se añade al final de
  `observaciones`, después del contenido previo, de los fragmentos de RF-7 en el orden allí
  establecido y del texto de estado físico de RF-23; se concatena con `; ` y se omiten los
  elementos ausentes, sin crear fragmentos vacíos. Los valores nuevos no incluidos en estas
  equivalencias se conservan normalizados como textos abiertos.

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

- **Cantidad y masa simultáneas:** si ambas celdas contienen valores numéricos simples,
  prevalece masa para `Sólido` y volumen para `Líquido`, `Otros` o estado ausente; el otro
  valor queda en `observaciones` con su etiqueta secundaria. Si solo una es numérica simple,
  esa prevalece; cualquier equivalencia o texto no numérico en la otra se conserva también
  en `observaciones`.
- **Estados físicos combinados o no reconocidos:** las entradas `Sólido/Líquido`,
  `Líquido/Sólido`, `líquido/sólido` y `Sólido y líquido` se normalizan a `Otros`, sin
  distinguir orden ni mayúsculas/minúsculas, y sus textos de origen se conservan en
  `observaciones` después de aplicar RF-8. Por ejemplo, `Sólido/Líquido` produce estado
  `Otros` y el fragmento `Sólido/Líquido`; `Sólido y líquido` produce estado `Otros` y el
  fragmento `Sólido y líquido`. En ambos casos se conserva primero cualquier observación
  previa, luego los fragmentos de RF-7 en su orden aprobado y después el texto de estado
  físico, separados por `; ` y sin prefijo adicional. `Sólido` y `Líquido` individuales
  conservan su forma canónica; `gel`, `semisólido` y `gaseoso` también se normalizan a `Otros`
  y su texto de origen, tras RF-8, se conserva en `observaciones` (RF-8, RF-23). Una celda
  vacía permanece ausente.
- **Equivalencias o texto de cantidad/concentración/envases:** valores como `1L=1,08kg`,
  `2,5L=0.791g/cm3`, `1 C/U` y `29.2:0.8` no se convierten en números ni se descartan.
  Los valores de cantidad y concentración pasan completos a `observaciones` después de
  aplicar RF-8; `2,5L` como valor simple con unidad reconocida sí es una cantidad numérica,
  y un entero simple de envases como `2` se guarda como int.
- **Signo y notación científica en cantidad o concentración:** `+2 ml` y `-2 mM` no son
  cantidades numéricas simples porque la mantisa tiene signo inicial; se conservan tras RF-8
  como texto no numérico en `observaciones`, con las etiquetas `Volumen:` y `Concentración:`.
  En cambio, `1e3 ml` y `1E-3 mM` son numéricos simples: el signo opcional tras `e` o `E`
  pertenece al exponente y no es un signo inicial de la mantisa.
- **Gramática de número de envases:** solo una secuencia no vacía de dígitos ASCII del `0`
  al `9` sin signo, punto decimal ni exponente, como `2`, se guarda como int. `+2`, `-2`,
  `2.0`, `1e3`, un dígito no ASCII como `٢` y cualquier otro valor que no cumpla esa
  gramática no se convierten y se conservan en `observaciones` con la etiqueta `Envases:`
  (RF-7). Esta regla es independiente
  de la gramática más amplia de cantidad y concentración.
- **Separadores decimales y de miles:** `1.234 ml` y `1,234 mM` se interpretan con punto y
  coma decimales, respectivamente, no como miles; `1 234 ml` no es una cantidad numérica
  simple porque el espacio no se acepta como separador de miles.
- **Concatenación simultánea en observaciones:** si coinciden varios datos que deban añadirse,
  se conserva primero el contenido previo y luego se añaden solo los elementos presentes,
  separados por `; `, con las etiquetas y el orden de RF-7: `Volumen:`, `Masa:`,
  `Concentración:`, `Volumen secundario:` o `Masa secundaria:`, `Envases:`, `NFPA salud:`,
  `NFPA inflamabilidad:` y `NFPA reactividad:`. Por ejemplo: `nota previa; Volumen: <texto>;
  Masa: <texto>; Concentración: <texto>; Masa secundaria: <valor>; Envases: <texto>;
  NFPA salud: <descripción>; NFPA inflamabilidad: <descripción>; NFPA reactividad:
  <descripción>`; cualquier campo ausente se omite sin dejar separadores vacíos.
- **Concentración numérica o especial:** un valor como `2,5 mM` se separa en valor numérico
  y unidad `mM`; `μM` y `uM` se reconocen y normalizan a `µM`; `Puro` se conserva como
  unidad con valor ausente. Texto libre, rangos y unidades no reconocidas se conservan en
  `observaciones`.
- **Riesgo NFPA con rango, texto libre, múltiples candidatos o vacío:** `2 o 3`, `2-3`,
  `2/3` y `2 a 3` producen el nivel 3 al elegir el extremo más alto válido; cada rango cuenta
  como un único candidato y, al extraerlo, se retira el token de rango completo. En
  `2-3 Corrosivo; Reactivo`, se asigna el nivel 3 y se conserva todo lo que resta tras
  extraer `2-3`, es decir, `Corrosivo; Reactivo`, como un único fragmento normalizado tras
  RF-8, sin separar las descripciones. Si `nfpa_especifico` está vacío, el fragmento se
  guarda allí; si ya contiene un valor, se añade a `observaciones` con la etiqueta del campo
  (`NFPA salud:`, `NFPA inflamabilidad:` o `NFPA reactividad:`) y en el orden de RF-7. En
  `Corrosivo 2, reactivo 3` hay dos candidatos independientes: se asigna el nivel máximo,
  3; se extrae su token numérico `3` y se conserva todo el resto textual, `Corrosivo 2,
  reactivo`, como un único fragmento descriptivo en el mismo destino. Si hay candidatos
  repetidos con el mismo valor máximo, el nivel se asigna una sola vez, se conserva como
  representante el primero de izquierda a derecha y se eliminan del resto los candidatos
  duplicados de ese valor: `3, 3` produce nivel 3 sin descripción residual ni separadores sobrantes; `3, Corrosivo,
  3` produce nivel 3 y conserva exactamente `Corrosivo` como descripción, sin comas sobrantes en los extremos; además, `3,, Corrosivo;; 3` también produce nivel 3 y conserva exactamente `Corrosivo`, eliminando o colapsando únicamente comas, puntos y coma y espacios residuales junto a los tokens retirados; cualquier otro signo se conserva. Los candidatos de valores
  distintos no elegidos siguen conservándose en el único fragmento restante conforme a
  RF-22. Una celda sin nivel o rango válido se conserva íntegra como un único fragmento en
  ese destino; una celda vacía queda ausente, no como `0`.
- **Etiqueta heterogénea en Nevera:** códigos y años (`2015`, `2017`) permanecen en
  `etiqueta`. Si la columna `marca` está vacía o ausente, `Marca: SIGMA` deja `Sigma` en
  `marca` y, sin coma, `etiqueta` queda ausente; `Marca: SIGMA, 2018` deja `2018` en
  `etiqueta`. Si `marca` ya contiene `Bayer`, se conserva ese valor y `Marca: SIGMA, 2018`
  deja `Sigma, 2018` en `etiqueta`, sin el prefijo `Marca:`.
- **Espacio no separable, dobles espacios o coma final** en un texto: se sustituye `\xa0`,
  colapsan espacios y se quita la coma final suelta; nombre y ubicación capitalizan su
  primera letra (RF-8).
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
- **Categoría bibliográfica con tildes, erratas o capitalización irregular:** las variantes
  de `Biología celular` que solo difieren en tildes, mayúsculas/minúsculas o espacios se
  guardan como `Biología celular`; las erratas distintas solo se normalizan si tienen una
  equivalencia explícita, como `Revista Cienfi` y `Fisicoquimica` (RF-9). Las categorías sin
  equivalencia explícita se conservan como textos abiertos.
- **Variantes de marca o recipiente:** las variantes incluidas en RF-25 y RF-26 producen
  sus formas canónicas. No se añade detalle a `observaciones` para `Viales`, `Tubo de ensayo`
  ni `Toper de plástico`; para `Recipiente de plástico blanco/cuadrado`, `Botella grande`,
  `Botella de plástico` y `Frasco de compota de vidrio` se añaden respectivamente
  `blanco/cuadrado`, `grande`, `de plástico` y `de compota de vidrio`, tras RF-8 y sin otro
  prefijo. Si coincide cualquiera de estos detalles con observaciones previas, fragmentos de
  RF-7 o texto de estado físico de RF-23, se añade al final en ese orden, separado por `; `;
  se omiten los elementos ausentes y no se crean fragmentos vacíos (RF-26).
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
4. Las pruebas verifican que valores numéricos simples se representan en cantidad/unidad,
   concentración/unidad y `nro_envases` con los tipos especificados, y que textos o
   equivalencias no numéricas como `1L=1,08kg`, `1 C/U` y `29.2:0.8` quedan íntegros en
   `observaciones` sin sobrescribir su contenido previo. También verifican que `1.234` y
   `1,234` son decimales, que `1e3` y `1E-3` se aceptan como notación científica, y que
   `+2`, `-2` y `1 234` no son números simples para cantidad y concentración (RF-7, RF-21).
    Para envases, se verifica que `2` se asigna como int, mientras `+2`, `-2`, `2.0`, `1e3`, `٢` y otras formas no conformes
    se conservan en `observaciones` con la etiqueta `Envases:` (RF-7).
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
17. Las pruebas cubren las prioridades definidas cuando volumen y masa son simultáneamente
    numéricos (`Sólido` selecciona masa; `Líquido`, `Otros` y estado ausente seleccionan
    volumen), cuando solo uno es numérico y cuando uno o ambos son texto/equivalencia; además,
    comprueban la conservación de valores no principales en `observaciones` (RF-7).
18. Los niveles NFPA válidos se guardan como enteros entre 0 y 4, los rangos eligen el mayor,
    las descripciones se conservan fuera de los campos numéricos y las celdas vacías siguen
    ausentes. Las pruebas verifican los tres estados físicos canónicos (`Sólido`, `Líquido`
    y `Otros`), que `Sólido/Líquido` y `Sólido y líquido` se normalizan a `Otros` y conservan
    cada texto de origen en `observaciones` tras RF-8; verificarán también la concatenación
    con observaciones previas y fragmentos de RF-7 en el orden establecido, así como que,
    cuando volumen y masa sean simultáneamente numéricos, prevalece volumen para `Otros`.
    También comprobarán que `Sólido` y `Líquido` individuales conservan su forma, que gel,
    semisólido y gaseoso se normalizan a `Otros` conservando sus textos en `observaciones`, y
    que una celda vacía permanece ausente (RF-22, RF-23). Las pruebas NFPA incluyen celdas con dos candidatos no empatados y
    candidatos repetidos con el mismo máximo, verifican el desempate por primera aparición,
    la asignación del nivel una sola vez, la eliminación de candidatos duplicados iguales y
    la conservación del resto en un único fragmento descriptivo y que al retirar candidatos
    se retiran todos los caracteres consecutivos de comas, puntos y coma y espacios que queden como residuales junto a los tokens retirados,
    conservando cualquier otro signo: `3, 3` → nivel 3 sin descripción ni separadores;
    `3, Corrosivo, 3`, `3,, Corrosivo;; 3` y `3,,, Corrosivo;;; 3` → nivel 3 con descripción exactamente
    `Corrosivo` (RF-22).
19. Las pruebas verifican los ejemplos de normalización de marcas, etiquetas, recipientes y
    categorías de Biblioteca, incluidos los detalles de recipientes que deben conservarse
    en `observaciones` al final del contenido previo, los fragmentos de RF-7 y el texto de
    estado físico de RF-23, concatenados con `; ` y omitiendo los ausentes; también verifican
    la limpieza tipográfica y valores nuevos de catálogos abiertos (RF-8, RF-9, RF-24 a RF-26).
20. La importación del libro original sigue produciendo 493 reactivos (198 Estantes, 263
    Nevera, 32 Mesón 3 central) y 79 registros bibliográficos; toda transformación de campos
    cumple sus tipos y las reglas de conservación descritas en esta spec.

## Dudas abiertas

No hay dudas abiertas.
