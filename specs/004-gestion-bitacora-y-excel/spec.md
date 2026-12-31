# Spec 004 — Gestión del inventario: escrituras, bitácora y Excel

Estado: implementada

## Contexto y objetivo

La spec 002 dejó al Laboratorio de Biofísica (IBE - UCV) consultando su inventario desde
la red local —493 reactivos y 79 materiales bibliográficos— y la spec 003 le dio modo
claro y modo oscuro. Pero el inventario solo se mantiene al día recargando el libro
original por consola: registrar un consumo, dar de alta un reactivo, corregir un dato o
retirar una muestra obliga a editar el Excel o a pedir la recarga, y ninguna operación
queda documentada con autor, fecha y detalle.

El objetivo de esta spec es **convertir la consulta en gestión**: añadir al mismo sistema
las operaciones de escritura (crear, editar, descontar consumo y eliminar), la
trazabilidad de cada movimiento (bitácora de cambios), las alertas de bajo stock y la
importación y exportación de archivos `.xlsx`, sobre la interfaz existente y respetando
sus temas, filtros, formatos y reglas de datos.

La autoría se resuelve **sin cuentas ni contraseñas**: quien va a escribir se identifica
con un nombre de responsable activo en su sesión, y ese nombre queda registrado en cada
movimiento. Es autoría declarativa para el laboratorio, no un mecanismo de seguridad: la
aplicación vive en la red local del laboratorio y no se implementan autenticación, roles
ni permisos.

Tres condiciones de fondo rigen toda la spec. Primera: la fidelidad de los datos manda;
las gramáticas y límites de la spec 001 (cantidad, concentración, número de envases y
niveles NFPA 704) siguen vigentes y se aplican a los formularios y a la importación web:
lo que no las cumple se rechaza con un mensaje en español o se conserva como texto
descriptivo, pero nunca se convierte. Segunda: el libro original del laboratorio nunca se
modifica; toda exportación genera un archivo nuevo y todo archivo subido se trata como
solo lectura. Tercera: el cambio de esquema necesario —el campo opcional `stock_minimo`
en los reactivos, la tabla de la bitácora de cambios y la tabla de responsables
conocidos— fue autorizado verbalmente por el usuario y se confirmará al aprobar el plan;
aplicarlo no puede perder ni duplicar los registros existentes.

El usuario pidió que la validación de interfaz se haga con el MCP `chrome-devtools`;
como ese MCP no es operativo en este entorno (registrado en la memoria del proyecto), la
verificación equivalente se realiza con Chrome real vía CDP: flujos de escritorio y de
móvil (375 px), sin errores de consola ni desplazamiento horizontal, con evidencia
documentada.

Las interacciones de consulta de la spec 002 (búsqueda, filtros, paginación, fichas)
siguen sin escribir nada: solo las acciones explícitas de esta spec modifican el
inventario.

## Usuarios

- **Personal del laboratorio.** Docentes, investigadores, estudiantes y técnicos que hoy
  consultan el inventario y que a partir de esta spec también lo mantienen: descuentan lo
  que consumen, dan de alta registros y corrigen datos. No quiere contraseñas ni fricción;
  quiere que su nombre quede asociado a lo que hizo.
- **Responsable del inventario.** Miembro del personal que además vela por el estado del
  inventario: define umbrales de stock mínimo, revisa alertas y la bitácora para saber
  quién cambió qué y cuándo, importa lotes nuevos y exporta listas (compras, auditoría,
  respaldo).
- **Administrador del laboratorio.** Mantiene el despliegue; sigue siendo el único que
  ejecuta la carga por consola de la spec 001, que no se modifica ni se expone en la web.
- **Desarrollador de Farmacia (USM) (usuario indirecto).** Reutilizará en otro sistema el
  desplegable extensible y el patrón de alertas, por lo que deben ser componentes
  aislados y parametrizados, como los que ya existen.

## Historias de usuario

- HU-1. Como personal del laboratorio, quiero identificar quién soy al empezar a trabajar
  con un nombre de responsable, sin contraseñas, para que cada cambio quede a mi nombre.
- HU-2. Como personal del laboratorio, quiero agregar un nombre de responsable nuevo
  cuando sea la primera vez que alguien registra movimientos, para no depender de una
  lista preconfigurada.
- HU-3. Como personal del laboratorio, quiero descontar lo que consumo de un reactivo
  desde su ficha, para que el stock refleje la realidad sin editar a mano.
- HU-4. Como personal del laboratorio, quiero crear registros nuevos de reactivos y de
  biblioteca desde la web, para dar de alta lo que entra al laboratorio sin esperar a una
  recarga del Excel.
- HU-5. Como personal del laboratorio, quiero corregir datos equivocados editando el
  registro, para que el inventario sea confiable.
- HU-6. Como personal del laboratorio, quiero eliminar registros obsoletos con una
  confirmación segura, para evitar borrados accidentales de datos del laboratorio.
- HU-7. Como responsable del inventario, quiero consultar el historial de cambios con
  fecha, responsable y detalle, para reconstruir qué pasó con cada registro.
- HU-8. Como responsable del inventario, quiero definir un stock mínimo por reactivo y
  ver alertas de «Stock bajo» y «Agotado», para reponer a tiempo.
- HU-9. Como responsable del inventario, quiero filtrar «solo stock bajo» y exportar esa
  lista a `.xlsx`, para llevar la lista de reposición fuera del sistema.
- HU-10. Como responsable del inventario, quiero exportar el inventario completo o
  filtrado a `.xlsx`, para compartirlo, auditarlo o respaldarlo.
- HU-11. Como responsable del inventario, quiero importar lotes nuevos desde la web con
  validación previa, para incorporarlos sin romper el inventario existente.
- HU-12. Como personal del laboratorio, quiero añadir valores nuevos a zona, ubicación,
  categoría o recipiente mientras creo o edito un registro, para no quedar bloqueado por
  un catálogo cerrado.

## Definiciones

- **Responsable activo:** nombre elegido en el selector de responsable que identifica a
  quien trabaja en esa sesión. No es una cuenta: no hay contraseña, rol ni permiso, y no
  autentica a nadie. Cada movimiento de escritura registra el responsable activo en el
  momento en que se confirma.
- **Responsables conocidos:** los nombres disponibles en el selector de responsable,
  persistidos en una tabla propia de la base de datos y compartidos por toda la red
  local: un nombre agregado desde un equipo aparece en el selector de cualquier otro. El
  responsable activo se recuerda además por navegador, de modo que cada equipo retoma al
  recargar el nombre con el que trabajaba.
- **Bitácora de cambios (`HistorialCambio`):** registro persistido en la base de datos
  que documenta automáticamente cada movimiento de escritura. Es de solo anexar: ninguna
  entrada se edita ni se elimina desde la interfaz.
- **Entrada de bitácora:** cada anotación de la bitácora, compuesta por: fecha y hora del
  movimiento, responsable activo, tipo de acción, tipo de registro (reactivo o material
  bibliográfico) con su nombre o título, e impacto detallado.
- **Tipos de acción (lista cerrada):** creación, edición, descuento de consumo,
  eliminación e importación. De la importación, solo la confirmada genera entrada
  (véase la taxonomía de «Importación de lote»); la exportación y las interacciones de
  consulta tampoco generan entrada.
- **Impacto detallado:** descripción del efecto del movimiento: en creación, los valores
  guardados; en edición, cada campo modificado con su valor anterior y su valor nuevo; en
  descuento, cantidad anterior, cantidad descontada y cantidad resultante con su unidad;
  en eliminación, la instantánea del registro; en importación, el resumen del archivo.
- **Instantánea de eliminación:** copia de todos los datos normalizados del registro en
  el momento de eliminarse, conservada en la entrada de bitácora, porque el registro deja
  de existir en el inventario.
- **Descuento de consumo:** operación que resta una cantidad al stock de un reactivo,
  expresada en la misma unidad que la cantidad del registro, para reflejar su uso.
- **Stock mínimo (`stock_minimo`):** umbral opcional por reactivo, de tipo
  `float | None`, expresado en la misma unidad que su cantidad. No se convierte nunca:
  si cambia la unidad del registro, el umbral se interpreta en la unidad vigente.
- **Agotado:** estado de alerta de un reactivo cuya cantidad definida es 0.
- **Stock bajo:** estado de alerta de un reactivo con cantidad definida mayor que 0,
  stock mínimo definido, y cantidad menor o igual que el stock mínimo.
- **Catálogo abierto:** campo de texto extensible (zona, ubicación, categoría de
  reactivos, recipiente, categoría de Biblioteca y peligro específico NFPA 704) cuyos
  valores no están limitados a un conjunto cerrado; la lista de opciones surge de los
  valores presentes en el inventario vigente y, en el peligro específico, de las siglas
  base del estándar NFPA 704.
- **Desplegable extensible (`extensible_select`):** componente reutilizable de selección
  que lista los valores presentes en el inventario más la opción «+ Agregar nuevo…», la
  cual abre un campo de texto para incorporar un valor nuevo. Su nombre y su ubicación en
  la carpeta de componentes reutilizables son una excepción aprobada por petición
  explícita del usuario, igual que las de la spec 002.
- **Peligro específico NFPA 704:** texto de `nfpa_especifico` (por ejemplo, `OX` o
  `Corrosivo`). En los formularios se edita con el desplegable extensible: como lista
  base de sugerencias, las siglas del estándar —OX (oxidante), W (reacciona con agua) y
  SA (gas asfixiante simple)— más el valor ausente, junto a los valores presentes en el
  inventario y la opción «+ Agregar nuevo…» para texto libre. Un valor libre existente
  aparece como opción y se conserva sin conversión ni mapeo.
- **Gramáticas vigentes:** las reglas de la spec 001 que siguen aplicando a los valores
  numéricos: cantidad y concentración admiten un único número sin signo inicial, con un
  separador decimal (punto o coma) y notación científica con `e`/`E`, seguido de una
  unidad reconocida (cantidad: ml, L, µL, g, kg, mg; concentración: %, M, mM, µM, N,
  mg/mL, X, Puro); `nro_envases` solo admite una secuencia de dígitos ASCII; los niveles
  NFPA son enteros de 0 a 4. `Puro` puede registrarse como unidad sin valor numérico.
- **Barra de acciones:** fila de controles de cada sección: en «Reactivos y Muestras» y
  en «Biblioteca» contiene «+ Nuevo», «Importar .xlsx» y «Exportar .xlsx»; en «Historial
  de Cambios» contiene solo «Exportar .xlsx», porque la bitácora es de solo anexar y no
  admite escrituras (RF-8). La importación lanzada desde cualquiera de las dos secciones
  de inventario procesa ambas hojas del archivo. Su disposición exacta se concreta en el
  plan.
- **Diálogo de confirmación:** ventana modal de confirmación segura (componente de
  diálogo de alerta del framework, `rx.alert_dialog`, por petición expresa del usuario)
  que exige una acción explícita antes de ejecutar una eliminación.
- **Exportación:** generación y descarga de un archivo `.xlsx` nuevo a partir del
  inventario o de la bitácora vigentes, una descarga por vista: el botón «Exportar
  .xlsx» de cada sección exporta la vista filtrada vigente de esa sección. Nunca escribe
  en el libro original ni en archivos subidos.
- **Importación de lote:** incorporación desde la web de registros contenidos en un
  archivo `.xlsx` subido por el usuario, con validación previa y confirmación explícita.
  Su semántica es añadir: los registros válidos del lote se incorporan al inventario sin
  modificar ni eliminar ninguno existente; el reemplazo total del inventario sigue siendo
  exclusivo de la carga por consola de la spec 001. Su resultado tiene tres formas:
  confirmada (el usuario acepta el resumen previo), cancelada (el usuario la rechaza tras
  el resumen) o abortada (la validación la detiene); solo la confirmada escribe en la
  base de datos y genera entrada en la bitácora. Los duplicados detectados se avisan y
  exigen confirmación explícita; nunca se descartan automáticamente.
- **Formato simple de una fila:** formato exigido al archivo de importación: hojas
  «Reactivos» y «Biblioteca» (cualquiera de las dos puede faltar; al menos una debe
  existir y ser reconocida) y, en cada hoja, encabezados de una sola fila con las
  columnas normalizadas —las mismas columnas que produce la exportación de esa vista—,
  de modo que un archivo exportado pueda reimportarse. No hay encabezados dobles ni
  herencia de ubicación. Los nombres de las hojas y los encabezados de columna se
  reconocen tras recortar los espacios de sus extremos. Las columnas derivadas o
  canónicas se ignoran al importar: el estado de alerta se recalcula y el estado de
  préstamo se asigna como disponible.
- **Valor no conforme del lote:** valor de una columna del archivo importado que no
  cumple la gramática de su campo. Se conserva íntegro en `observaciones` con una
  etiqueta que nombra su columna —por ejemplo, «Cantidad: <original>», «Concentración:
  <original>», «Stock mínimo: <original>», «Envases: <original>», «NFPA salud:
  <original>», «NFPA inflamabilidad: <original>» o «NFPA reactividad: <original>»,
  entre las del resto de columnas— replicando la semántica de conservación de la spec
  001 adaptada a las columnas simples, con un orden de concatenación estable que el
  plan fijará si hace falta. Nunca se convierte ni se descarta, no aborta por sí solo y
  se cuenta como aviso en el resumen previo (RF-34).
- **Vista filtrada:** el conjunto de registros que cumplen los filtros activos de una
  sección (tarjeta KPI, búsqueda, ubicación, riesgo alto y, desde esta spec, «Solo stock
  bajo»). Sin filtros activos, la vista filtrada es el inventario completo de la sección.

## Requisitos funcionales

### Responsable activo en sesión

- **RF-1.** EL SISTEMA debe ofrecer un selector de responsable activo, sin login ni
  contraseñas, en la barra lateral izquierda en escritorio y en el panel lateral
  desplegable (drawer) en móvil, con los responsables conocidos —persistidos en la base
  de datos y compartidos por toda la red local— y una acción para agregar un nombre
  nuevo.
- **RF-2.** CUANDO el usuario agrega un nombre nuevo de responsable, EL SISTEMA debe
  validarlo —no vacío tras normalizar espacios y de 1 a 60 caracteres—, incorporarlo a la
  tabla de responsables de la base de datos, de modo que quede disponible en cualquier
  navegador de la red local, y dejarlo seleccionado como responsable activo. SI el nombre
  no pasa la validación, ENTONCES EL SISTEMA debe rechazarlo con un mensaje en español,
  sin modificar la tabla ni la selección vigente.
- **RF-3.** EL SISTEMA debe mantener el responsable activo durante toda la sesión y
  registrarlo como autoría de cada movimiento; cada entrada de bitácora registra el
  responsable activo en el momento de confirmarse la operación, y un cambio posterior de
  responsable no reescribe entradas anteriores. Cada navegador recuerda su propio
  responsable activo: CUANDO se recarga la página, EL SISTEMA debe restaurarlo si el
  nombre recordado sigue existiendo en la tabla de responsables. SI el nombre recordado
  ya no existe en la tabla, ENTONCES la sesión queda sin responsable activo y aplican las
  reglas de RF-4, sin error visible.
- **RF-4.** SI se intenta una operación de escritura («+ Nuevo», «Editar», «Eliminar»,
  «Descontar consumo», «Importar .xlsx») sin responsable activo seleccionado, ENTONCES EL
  SISTEMA debe impedir la operación y mostrar un mensaje en español que pida seleccionar
  un responsable; la consulta, la exportación y la bitácora siguen siendo accesibles sin
  responsable activo.

### Bitácora de cambios

- **RF-5.** EL SISTEMA debe registrar automáticamente en la bitácora cada creación,
  edición, descuento de consumo, eliminación e importación confirmada, con fecha y hora
  del movimiento, responsable activo, tipo de acción, tipo de registro (reactivo o
  material bibliográfico) con su nombre o título, e impacto detallado.
- **RF-6.** EL SISTEMA debe componer el impacto detallado así: en la creación, los valores
  guardados del registro; en la edición, únicamente los campos modificados, cada uno con
  su valor anterior y su valor nuevo; en el descuento, la cantidad anterior, la cantidad
  descontada y la cantidad resultante, con la unidad del registro cuando exista; en la
  eliminación, la instantánea completa de los datos normalizados del registro; en la
  importación, el nombre del archivo y las filas leídas, válidas, con avisos, duplicadas
  y registradas.
- **RF-7.** EL SISTEMA debe ofrecer la vista «Historial de Cambios» en la barra lateral
  (y en el drawer de móvil) junto a las secciones existentes: una lista paginada de 25
  entradas por página, ordenada de la más reciente a la más antigua, que muestre fecha y
  hora, responsable, tipo de acción, registro e impacto legibles en español; SI no hay
  movimientos, ENTONCES muestra un estado vacío en español, sin errores.
- **RF-8.** EL SISTEMA debe persistir la bitácora en la base de datos y conservarla tras
  reiniciar el servidor; MIENTRAS la bitácora exista, EL SISTEMA debe mantenerla de solo
  anexar: ninguna entrada se edita ni se elimina desde la interfaz.

### Creación, edición, eliminación y descuento de consumo

- **RF-9.** EL SISTEMA debe ofrecer un botón «+ Nuevo» en la barra de acciones de
  «Reactivos y Muestras» y de «Biblioteca» que abra el formulario de creación del
  registro correspondiente.
- **RF-10.** EL SISTEMA debe ofrecer el formulario de reactivo con los campos de sus
  datos normalizados: nombre (obligatorio), zona (obligatoria, desplegable extensible),
  ubicación, categoría y recipiente (desplegables extensibles), marca, fórmula y etiqueta
  (texto), estado físico (desplegable fijo: Sólido, Líquido, Otros o ausente), cantidad
  (numérico) con desplegable de unidad (ml, L, µL, g, kg, mg), concentración (numérico)
  con desplegable de unidad (%, M, mM, µM, N, mg/mL, X, Puro; «Puro» permitido sin valor
  numérico), número de envases (entero), los tres niveles NFPA 704 (desplegable fijo de 0
  a 4 o ausente), peligro específico (desplegable extensible según la definición de
  «Peligro específico NFPA 704»: siglas base del estándar, valor ausente o texto libre
  vía «+ Agregar nuevo…»), stock mínimo (numérico opcional, RF-23) y observaciones
  (texto libre).
- **RF-11.** EL SISTEMA debe ofrecer el formulario de material bibliográfico con título
  (obligatorio), autor, categoría (desplegable extensible) y código (opcionales), sin
  campos de reactivo; todo material creado queda con estado de préstamo `disponible`; la
  edición del estado de préstamo queda fuera de esta spec.
- **RF-12.** EL SISTEMA debe validar los campos numéricos de cantidad, concentración y
  stock mínimo con la gramática de cantidad numérica simple de la spec 001 (sin signo
  inicial en la mantisa, como máximo un separador decimal, punto o coma, y notación
  científica con `e`/`E` admitida; la unidad se elige en el desplegable). SI un valor no
  la cumple, ENTONCES EL SISTEMA debe rechazar el guardado con un mensaje de error en
  español por campo, sin convertir el valor; la validación se aplica en el cliente y se
  revalida en el servidor antes de escribir.
- **RF-13.** EL SISTEMA debe validar el número de envases como una secuencia no vacía de
  dígitos ASCII y cada nivel NFPA como entero de 0 a 4. SI un valor no cumple, ENTONCES
  EL SISTEMA debe rechazar el guardado con un mensaje de error en español por campo, sin
  convertir el valor.
- **RF-14.** CUANDO el usuario guarda un formulario válido, EL SISTEMA debe crear el
  registro, cerrar el formulario, actualizar la tabla, las tarjetas y los contadores
  desde el inventario vigente, y registrar la creación en la bitácora con el responsable
  activo.
- **RF-15.** CUANDO el usuario elige «Editar» en la ficha de detalle, EL SISTEMA debe
  abrir el formulario precargado con los valores vigentes del registro; al guardar, debe
  modificar únicamente los campos cuyo valor cambió, actualizar las vistas y registrar en
  la bitácora cada campo modificado con su valor anterior y nuevo. SI ningún campo cambia,
  ENTONCES no se escribe ni se genera entrada en la bitácora.
- **RF-16.** CUANDO el usuario elige «Eliminar» en la ficha de detalle, EL SISTEMA debe
  abrir un diálogo de confirmación con texto explícito en español que nombre el registro
  y advierta que la eliminación es definitiva. SI el usuario confirma, ENTONCES el
  registro se elimina, la ficha se cierra, las vistas y contadores se actualizan y la
  bitácora registra la eliminación con su instantánea. SI cancela, cierra con Escape o
  hace clic fuera del diálogo, ENTONCES no cambia nada.
- **RF-17.** CUANDO el usuario elige «Descontar consumo» en la ficha de detalle de un
  reactivo, EL SISTEMA debe pedir la cantidad a descontar —un número que cumpla la
  gramática de RF-12 y sea mayor que 0, en la unidad del registro cuando exista— y, al
  confirmar, restarla de la cantidad vigente sin aplicar redondeo de presentación al
  guardar —el cálculo usa la aritmética de punto flotante del sistema y el plan
  documentará cómo se evitan sus artefactos de precisión—, actualizar las vistas y
  registrar en la bitácora la cantidad anterior, la descontada y la resultante con su
  unidad. SI el reactivo no tiene cantidad definida, ENTONCES EL SISTEMA debe indicarlo
  en español y no permitir descontar hasta asignar una cantidad por edición. SI la
  cantidad a descontar supera la cantidad disponible, ENTONCES EL SISTEMA debe rechazar
  la operación con un mensaje en español que indique la cantidad disponible y pida un
  valor menor o igual; la cantidad de un reactivo nunca queda negativa. SI físicamente se
  consumió más de lo registrado, ENTONCES la cifra estaba desactualizada y se corrige por
  «Editar», quedando el ajuste documentado en la bitácora.
- **RF-18.** EL SISTEMA no debe mostrar «Descontar consumo» ni el interruptor «Solo stock
  bajo» en «Biblioteca»: solo aplican a reactivos.
- **RF-19.** CUANDO termine cualquier escritura (creación, edición, descuento,
  eliminación o importación confirmada), EL SISTEMA debe reflejar el inventario vigente
  en la tabla, las tarjetas, los contadores y las alertas de la sección afectada,
  conservando los filtros activos y ajustando la paginación si la página actual queda
  fuera de rango.

### Desplegables extensibles

- **RF-20.** EL SISTEMA debe ofrecer el componente desplegable extensible para zona,
  categoría de reactivos, recipiente, ubicación, categoría de Biblioteca y peligro
  específico NFPA 704: listar los valores no vacíos presentes en el inventario vigente,
  en su orden alfabético, más la opción «+ Agregar nuevo…», que abre un campo de texto;
  el valor nuevo se valida (no vacío tras normalizar espacios), se normaliza y queda
  incorporado como opción y seleccionado. En el peligro específico, la lista parte
  además de las sugerencias base del estándar (OX, W, SA) con el valor ausente, y un
  valor libre existente aparece como opción y se conserva sin conversión ni mapeo. La
  clasificación de reactivos usa la columna existente de categoría: no se crea ninguna
  columna de clasificación separada.
- **RF-21.** SI el valor nuevo coincide, tras normalizar espacios y sin distinguir
  mayúsculas de minúsculas, con un valor ya presente en el catálogo, ENTONCES EL SISTEMA
  debe seleccionar el valor existente sin crear duplicados en la lista. SI el valor nuevo
  está vacío o solo contiene espacios, ENTONCES se rechaza con mensaje en español.
- **RF-22.** EL SISTEMA debe mantener los catálogos abiertos: la incorporación de un
  valor nuevo no exige cambios de código ni introduce listas cerradas, y el desplegable
  extensible debe ser un componente reutilizable y aislado, parametrizado por su lista de
  valores y su etiqueta, con la misma disciplina de aislamiento y de tokens de tema que
  los componentes reutilizables existentes.

### Alertas de bajo stock

- **RF-23.** EL SISTEMA debe ofrecer el campo opcional `stock_minimo` (`float | None`)
  en el modelo de reactivo, expresado en la misma unidad que su cantidad, editable desde
  los formularios de creación y edición y validado con la gramática de RF-12; el sistema
  nunca lo convierte de unidad.
- **RF-24.** EL SISTEMA debe calcular el estado de alerta de cada reactivo así: «Agotado»
  cuando su cantidad definida es 0; «Stock bajo» cuando su cantidad definida es mayor que
  0, su stock mínimo está definido y su cantidad es menor o igual que el stock mínimo;
  «Agotado» prevalece sobre «Stock bajo» cuando ambos apliquen. Un reactivo sin cantidad
  definida, o con cantidad mayor que 0 y sin stock mínimo definido, no tiene alerta.
- **RF-25.** EL SISTEMA debe mostrar la alerta como etiqueta textual «Stock bajo» o
  «Agotado» junto al stock en la tabla de reactivos y en la ficha de detalle, con color
  de acompañamiento —ámbar para «Stock bajo», rojo para «Agotado»— adaptado al tema
  activo con contraste AA en ambos modos; la condición no depende solo del color: la
  etiqueta es texto legible con nombre accesible. La ficha de detalle de reactivo debe
  mostrar además el stock mínimo como un bloque propio, con su valor o «Sin dato», sin
  ocultar el dato normalizado nuevo. La etiqueta de alerta debe ser un componente
  aislado y parametrizado —por estado de alerta y textos— con la misma disciplina de
  aislamiento y de tokens de tema que los demás componentes reutilizables, para que
  Farmacia (USM) pueda reutilizar el patrón.
- **RF-26.** EL SISTEMA debe ofrecer el interruptor «Solo stock bajo» en la barra de
  filtros de «Reactivos y Muestras», con su estado anunciado mediante `aria-checked`.
  CUANDO está activado, la tabla, el resumen de resultados y la paginación muestran solo
  los reactivos con alerta («Stock bajo» o «Agotado»); CUANDO está desactivado, no
  restringe. Se combina por conjunción con la búsqueda, la ubicación, el riesgo alto y la
  tarjeta KPI activa; su estado se conserva por sección como el resto de filtros; los
  conteos de las tarjetas KPI y de los contadores del sidebar permanecen globales. La
  acción «Limpiar filtros» de la spec 002 debe apagarlo también, además de restablecer
  la tarjeta KPI, vaciar la búsqueda, poner «Todas las ubicaciones», apagar el riesgo
  alto y volver a la página 1.

### Exportación a `.xlsx`

- **RF-27.** CUANDO el usuario pulsa «Exportar .xlsx» en «Reactivos y Muestras», EL
  SISTEMA debe generar y descargar un archivo `.xlsx` nuevo con todos los reactivos que
  cumplen los filtros activos de la sección (con el interruptor «Solo stock bajo»
  activado, la lista de reposición), cuyas columnas son los campos normalizados del
  reactivo que muestra la ficha de detalle, más el stock mínimo y el estado de alerta.
- **RF-28.** CUANDO el usuario pulsa «Exportar .xlsx» en «Biblioteca», EL SISTEMA debe
  generar y descargar un archivo `.xlsx` nuevo con todos los materiales bibliográficos
  que cumplen los filtros activos, con columnas de título, autor, categoría, código y
  estado de préstamo.
- **RF-29.** CUANDO el usuario pulsa «Exportar .xlsx» en «Historial de Cambios», EL
  SISTEMA debe generar y descargar un archivo `.xlsx` nuevo con la bitácora completa: por
  cada entrada, fecha y hora, responsable, tipo de acción, tipo de registro, nombre o
  título e impacto detallado, de la más reciente a la más antigua.
- **RF-30.** EL SISTEMA debe escribir en los archivos exportados los números como celdas
  numéricas —sin conversión de unidades ni de valores, sin separadores de miles y sin
  redondeo—, las unidades y los textos como texto, y los valores ausentes como celdas
  vacías. El archivo generado debe poder reabrirse con una herramienta de hojas de
  cálculo y contener exactamente los registros exportados con sus conteos.
- **RF-31.** EL SISTEMA debe generar siempre archivos nuevos en la exportación: nunca
  modifica el libro original del laboratorio, ni los archivos subidos, ni ningún dato del
  inventario; la exportación no requiere responsable activo y no genera entrada en la
  bitácora.

### Importación de `.xlsx`

- **RF-32.** EL SISTEMA debe ofrecer el botón «Importar .xlsx» que permita elegir un
  archivo de cálculo desde la web; requiere responsable activo seleccionado (RF-4).
- **RF-33.** EL SISTEMA debe validar el archivo antes de escribir nada: que sea un libro
  `.xlsx` legible; que contenga al menos una de las hojas «Reactivos» o «Biblioteca» del
  formato simple de una fila, con sus encabezados de una sola fila y las columnas
  normalizadas —las mismas que produce la exportación de esa vista, de modo que un
  archivo exportado pueda reimportarse—; y que sus valores cumplan las gramáticas
  vigentes. Las columnas derivadas o canónicas (estado de alerta, estado de préstamo) se
  ignoran al importar: la alerta se recalcula y el estado de préstamo se asigna como
  disponible; las columnas opcionales ausentes dejan el valor correspondiente ausente y
  las columnas desconocidas se ignoran sin abortar. SI el archivo no es legible, no tiene
  ninguna hoja reconocida, falta la columna obligatoria de nombre o título en una hoja
  reconocida, no produce ningún registro válido, o no puede procesarse dentro de los
  límites de RNF-2, ENTONCES EL SISTEMA debe abortar sin escribir nada e informar la
  causa concreta en español (archivo, hoja o columna). Los valores no conformes no
  abortan por sí solos: se conservan según la definición de «Valor no conforme del
  lote» y se avisan en el resumen previo (RF-34).
- **RF-34.** CUANDO el archivo supera la validación, EL SISTEMA debe mostrar un resumen
  previo en español —filas leídas, filas válidas, avisos (filas sin nombre o título y
  valores no conformes conservados como texto descriptivo, nunca convertidos) y
  duplicados detectados, en su propia categoría— junto con el efecto de la importación:
  añadir los registros válidos del lote al inventario sin modificar ni eliminar ningún
  registro existente; y exigir una confirmación explícita antes de escribir. Un
  duplicado se detecta frente al inventario existente y dentro del propio lote con estos
  criterios: en reactivos, igual nombre, zona y ubicación —la ubicación ausente compara
  como ausente, de modo que dos filas con el mismo nombre y zona sin ubicación sí
  avisan—; en material bibliográfico, igual título, autor y código, con los valores
  ausentes comparando como ausentes; la marca no forma parte del criterio. SI el usuario
  confirma con duplicados presentes, ENTONCES estos se conservan —nunca se descartan
  automáticamente—. SI el usuario cancela, ENTONCES no se escribe nada y el inventario
  queda intacto.
- **RF-35.** CUANDO el usuario confirma la importación, EL SISTEMA debe ejecutarla como
  una operación atómica: o se registran todos los registros válidos confirmados, o no se
  escribe nada; el inventario preexistente nunca queda a medias ni en un estado parcial.
- **RF-36.** CUANDO el usuario confirma una importación y esta termina, EL SISTEMA debe
  registrar en la bitácora una entrada de importación con responsable activo, nombre del
  archivo y su resumen (leídas, válidas, avisos, duplicadas, registradas), y actualizar
  las vistas según RF-19. SI la importación se cancela tras el resumen o aborta por la
  validación de RF-33, ENTONCES no se escribe nada ni se genera entrada en la bitácora.
- **RF-37.** EL SISTEMA debe tratar el archivo subido como solo lectura: nunca lo
  modifica, mueve ni elimina; la importación web no ejecuta ni sustituye la carga por
  consola de la spec 001, que sigue siendo la única vía de reemplazo total del
  inventario.

### Esquema e integridad

- **RF-38.** CUANDO se aplique el cambio de esquema (campo `stock_minimo` en reactivo,
  tabla de la bitácora y tabla de responsables) sobre una base de datos con datos, EL
  SISTEMA debe conservar íntegros todos los registros y conteos existentes (con la base
  cargada: 493 reactivos y 79 materiales bibliográficos), crear las tablas de la
  bitácora y de responsables vacías y dejar el stock mínimo ausente en todos los
  reactivos precargados.
- **RF-39.** EL SISTEMA debe mantener las interacciones de consulta de la spec 002 sin
  efectos de escritura: búsqueda, filtros, paginación, apertura y cierre de fichas no
  crean, modifican ni eliminan registros ni generan entradas en la bitácora; solo las
  acciones explícitas de esta spec escriben.

## Requisitos no funcionales

- **RNF-1.** Todas las funciones de esta spec deben funcionar en la Raspberry Pi 4
  (ARM64, 2 GB, Debian 13) dentro de la red local, sin Docker, sin servicios externos ni
  conexión a internet, y sin añadir dependencias nuevas: la lectura y escritura de
  `.xlsx` usan la biblioteca de hojas de cálculo ya presente en el proyecto.
- **RNF-2.** Rendimiento medido en la Raspberry Pi 4 de 2 GB o en entorno equivalente
  documentado, con build de producción y el inventario de referencia (572 registros): cada
  escritura (crear, editar, descontar, eliminar) reflejada en la interfaz en menos de 500
  ms; la exportación del inventario completo termina en menos de 30 segundos; la
  importación de un lote de tamaño equivalente, incluida su validación, en menos de 60
  segundos. La exportación y la importación no deben superar un pico de 300 MB de
  memoria residente adicional del proceso, para no agotar los 2 GB del servidor.
- **RNF-3.** La interfaz debe seguir siendo utilizable de 375 px a 1280 px sin
  desplazamiento horizontal, incluidos los formularios de creación y edición, el diálogo
  de confirmación, el descuento de consumo, el selector de responsable, el desplegable
  extensible, la vista de historial y las alertas; en móvil, las áreas táctiles de los
  controles nuevos miden al menos 44×44 px.
- **RNF-4.** La interfaz debe cumplir WCAG AA en modo claro y en modo oscuro: contraste
  de al menos 4.5:1 en texto normal y 3:1 en componentes, foco visible, operación
  completa con teclado, nombres accesibles en español y errores de formulario anunciados.
  Los nuevos estados visuales (etiqueta ámbar de «Stock bajo», etiqueta roja de
  «Agotado» y acción destructiva de eliminación) se integran en la paleta centralizada
  del tema de la spec 003 como tokens nuevos con valores para ambos modos y contraste AA;
  ninguna alerta se comunica solo con color.
- **RNF-5.** Todo el texto visible y accesible (etiquetas, botones, mensajes de
  validación por campo, confirmaciones, resúmenes de importación y estados vacíos) debe
  estar en español, sin literales técnicos ni trazas.
- **RNF-6.** La lógica debe permanecer separada de la interfaz: el cálculo del estado de
  alerta, la aritmética del descuento, la validación de los formularios, la composición
  del impacto de bitácora, el filtrado «solo stock bajo», la normalización de valores de
  catálogo y la lectura y generación de `.xlsx` viven en funciones puras sin componentes
  de interfaz, verificables con `uv run pytest`, con al menos una prueba por regla y una
  matriz de trazabilidad RF ↔ prueba; ninguna tarea puede cerrarse con pruebas en rojo.
- **RNF-7.** No debe haber regresión de las specs 001, 002 y 003: `uv run pytest -q` debe
  mantener en verde las 590 pruebas existentes más las nuevas; los tokens de tema y el
  aislamiento de los componentes reutilizables se conservan, y el desplegable extensible
  cumple la misma disciplina de aislamiento.
- **RNF-8.** Integridad de los datos: las escrituras son transaccionales sobre SQLite en
  modo WAL; SI una escritura falla a mitad, ENTONCES la base de datos queda sin cambios
  parciales y la interfaz muestra un mensaje en español. La huella digital se verifica
  del libro original, antes y después de cualquier operación de esta spec: nunca se
  modifica; los archivos subidos se tratan como solo lectura y jamás se modifican; y los
  exportados son siempre archivos nuevos, nunca reescrituras del libro ni de archivos
  subidos.
- **RNF-9.** La interfaz nueva se desarrolla con la skill `frontend-design` como guía
  estética y se verifica con Chrome real vía CDP (el MCP `chrome-devtools` no es
  operativo en este entorno) en escritorio y móvil (375 px), comprobando 0 errores
  JavaScript en consola y ausencia de desplazamiento horizontal en los flujos de
  responsable, creación, edición, eliminación, descuento, alertas, historial, exportación
  e importación, en modo claro y oscuro. La evidencia se documenta con claves `E-BIT-01`,
  `E-BIT-02`, … y capturas en `specs/004-gestion-bitacora-y-excel/`, declarando con
  honestidad las limitaciones del entorno de validación.
- **RNF-10.** Sin datos sensibles: el responsable activo es un nombre declarativo; la
  bitácora y la base de datos no guardan contraseñas ni tokens; no se implementa ningún
  mecanismo de autenticación.

## Casos límite

- **Escritura sin responsable activo:** «+ Nuevo», «Editar», «Eliminar», «Descontar
  consumo» e «Importar .xlsx» se bloquean con un mensaje en español que pida seleccionar
  responsable; la consulta, la exportación y la bitácora siguen operativas.
- **Nombre de responsable inválido:** vacío, solo espacios o de más de 60 caracteres se
  rechaza con mensaje en español; la lista y la selección vigente no cambian.
- **Cambio de responsable a mitad de sesión:** los movimientos ya registrados conservan
  su autor; los siguientes registran al responsable nuevo; ninguna entrada previa se
  reescribe.
- **Responsable recordado que ya no existe en la tabla:** al recargar, el navegador no
  restaura el nombre porque dejó de existir en la tabla de responsables; la sesión queda
  sin responsable activo y las escrituras se bloquean según RF-4 hasta elegir uno, sin
  error visible.
- **Almacenamiento local bloqueado al recordar al responsable:** el selector y las
  escrituras siguen funcionando con normalidad y la bitácora no se ve afectada;
  simplemente no se recuerda el responsable entre recargas y hay que elegirlo de nuevo,
  sin errores de consola (análogo al comportamiento del tema en la spec 003).
- **Descuento en reactivo sin cantidad definida:** el sistema lo indica en español y no
  permite descontar; la cantidad se asigna primero por edición.
- **Descuento que llega exactamente a 0:** la cantidad queda en 0, la alerta pasa a
  «Agotado» y la bitácora registra el resultante 0 con su unidad.
- **Descuento que supera la cantidad disponible:** se rechaza con un mensaje en español
  que indica la cantidad disponible y pide un valor menor o igual; el stock nunca queda
  negativo. Si físicamente se consumió más, la cifra estaba desactualizada: se corrige
  por «Editar» y el ajuste queda en la bitácora.
- **Valor de descuento inválido:** 0, negativo o texto no numérico se rechaza por campo
  en español, sin convertir; `2,5` y `1e3` son numéricos válidos.
- **Valores de formulario no conformes:** `-3` en cantidad, `2.0` o `1e3` en envases, `5`
  en un nivel NFPA o `1 234` en cualquier campo numérico se rechazan con mensaje por
  campo, sin guardado parcial ni conversión.
- **Unidad «Puro» sin valor numérico:** se permite como unidad de concentración con valor
  ausente, igual que en la ingesta de la spec 001.
- **Peligro específico previo de texto libre (p. ej. «Corrosivo») al editar:** aparece
  como opción del desplegable extensible —junto a las siglas base del estándar y a los
  valores presentes en el inventario— y se conserva tal cual, sin conversión ni mapeo a
  nivel numérico; puede sustituirse por otra opción o por un valor nuevo.
- **Stock mínimo sin cantidad, o cantidad sin stock mínimo:** sin alerta; cantidad 0 sin
  stock mínimo definido muestra «Agotado».
- **Cantidad igual al stock mínimo:** «Stock bajo»; stock mínimo 0 solo produce alerta
  («Agotado») cuando la cantidad es 0.
- **Cambio de unidad con stock mínimo definido:** no se convierte el umbral; queda
  interpretado en la unidad vigente del registro (principio de no conversión).
- **Valor nuevo en un desplegable extensible:** si coincide con uno existente tras
  normalizar espacios y sin distinguir mayúsculas, se selecciona el existente sin crear
  duplicados; si está vacío, se rechaza con mensaje en español.
- **Creación de un reactivo con nombre igual a otro existente:** se permite (filosofía de
  duplicados conservados de la spec 001); no se bloquea ni se descarta.
- **Edición sin cambios:** guardar un formulario precargado sin modificar ningún campo no
  escribe ni genera entrada en la bitácora.
- **Eliminación con el diálogo abierto:** cancelar, Escape o clic fuera no cambian nada;
  confirmar elimina, cierra la ficha, actualiza vistas y contadores y registra la
  instantánea en la bitácora.
- **Fallo de una escritura (error de base de datos):** no quedan cambios parciales; se
  muestra un mensaje en español y el registro no se crea, modifica ni pierde.
- **Exportar una vista filtrada sin resultados:** se genera el archivo con sus columnas y
  cero filas de datos, sin error.
- **Exportar con el interruptor «Solo stock bajo» activado:** el archivo contiene solo
  reactivos con alerta, con su estado de alerta como columna.
- **Importar un archivo ilegible, sin hojas o columnas reconocidas, o sin ningún registro
  válido:** aborto sin escribir nada ni generar entrada en la bitácora, con la causa
  concreta en español (archivo, hoja o columna).
- **Importar valores no conformes (p. ej. `1L=1,08kg`):** se conservan en `observaciones`
  con su etiqueta de columna, según la definición de «Valor no conforme del lote»;
  nunca se convierten, se avisan en el resumen previo y no abortan por sí solos: la
  importación solo aborta si no queda ningún registro válido (RF-33).
- **Importar un lote que solo trae una de las dos hojas:** la hoja ausente no impide
  importar la presente; si no existe ninguna de las dos, o ninguna es reconocida, la
  importación aborta con la causa en español.
- **Filas sin nombre o título en un lote:** no producen registro y se cuentan como
  aviso en el resumen previo; no abortan por sí solas: la importación solo aborta si no
  queda ningún registro válido (RF-33).
- **Reimportar un archivo exportado:** cada registro del archivo vuelve a añadirse y
  produce duplicados frente al inventario vigente: se detectan, se listan en el resumen
  previo y solo se incorporan con confirmación explícita; el sistema no los fusiona ni
  los descarta.
- **Importar con duplicados:** se detectan por nombre, zona y ubicación en reactivos, y
  por título, autor y código en Biblioteca —los valores ausentes comparan como
  ausentes—, frente al inventario existente y dentro del propio lote; se listan en el
  resumen previo y exigen confirmación explícita; al confirmar se conservan y al
  cancelar no se escribe nada; nunca se descartan automáticamente.
- **Importación validada y luego cancelada:** no se escribe nada ni se genera entrada
  en la bitácora; el inventario queda intacto: solo la importación confirmada escribe y
  registra (RF-36).
- **Historial sin movimientos:** estado vacío en español, sin errores; la bitácora se
  llena a medida que se registran operaciones.
- **Bitácora con muchas entradas:** la vista pagina de 25 en 25, de la más reciente a la
  más antigua, y la exportación la incluye completa.
- **Formularios y diálogos en 375 px:** usables sin desplazamiento horizontal, con
  desplazamiento vertical si hace falta; el drawer de móvil incluye el selector de
  responsable.

## Fuera de alcance

- Autenticación, autorización, roles, permisos o contraseñas; el responsable activo es
  autoría declarativa, no un mecanismo de seguridad.
- Baja, renombrado o edición de responsables: la lista de responsables solo crece y la
  bitácora preserva los nombres usados, aunque ya no estén en la tabla.
- Editar o eliminar entradas de la bitácora, o filtrar/buscar dentro del historial más
  allá de su paginación.
- Purga, retención o límite de entradas de la bitácora: es de solo anexar, sin límite
  de tiempo ni de número de entradas y sin borrado desde la interfaz.
- Gestión de préstamos de biblioteca y cambio del estado de préstamo (futura spec).
- Notificaciones automáticas de stock bajo (correo, mensajes, alertas del sistema) y
  control de vencimientos o caducidades de reactivos.
- Conversiones de unidades en descuento, stock mínimo, importación o exportación:
  prohibido por la constitución del proyecto.
- Importación desde formatos distintos de `.xlsx` (CSV, ODS, Google Sheets) y carga
  parcial o selectiva de hojas sueltas del libro original.
- Modificar o ejecutar desde la web la carga por consola de la spec 001
  (`scripts/seed_excel.py`), que sigue siendo la única vía de reemplazo total.
- Exportación a PDF, impresión, compartir enlaces, multi-idioma y funcionamiento sin
  conexión tipo aplicación instalable.
- Edición masiva en lote de registros existentes desde la web.
- Estadísticas o paneles agregados de consumo a partir de la bitácora.
- Cambios en la normalización, tipos o reglas de limpieza de la spec 001: las gramáticas
  se aplican tal como están.
- Automatización de pruebas de interfaz que añada dependencias nuevas sin autorización
  explícita.

## Criterios de finalización

1. El selector de responsable funciona en la barra lateral de escritorio y en el drawer
   de móvil: agrega nombres nuevos validados a la tabla de responsables compartida desde
   la base de datos, recuerda el activo por navegador al recargar —o queda sin
   responsable si el nombre ya no existe en la tabla—, lo mantiene durante la sesión y
   bloquea toda escritura sin responsable con mensaje en español, mientras consulta,
   exportación e historial siguen accesibles (RF-1 a RF-4).
2. Cada creación, edición, descuento, eliminación e importación confirmada genera
   exactamente una entrada de bitácora con fecha y hora, responsable activo, tipo de
   acción, registro e impacto detallado según RF-6; una importación cancelada o
   abortada por la validación no escribe nada ni genera entrada (RF-36); la vista
   «Historial de Cambios» pagina de 25 en 25 de la más reciente a la más antigua, la
   bitácora sobrevive a un reinicio del servidor y ninguna entrada se edita ni elimina
   desde la interfaz (RF-5 a RF-8).
3. El flujo CRUD completo funciona en Reactivos y Biblioteca: «+ Nuevo» crea con validación
   por campo (gramáticas vigentes, rechazo en español, sin conversiones), «Editar» guarda
   solo los campos modificados (una edición sin cambios no escribe), «Eliminar» exige
   confirmación con el nombre del registro y «Descontar consumo» resta en la unidad del
   registro y registra anterior/descontado/resultante; tras cada escritura las vistas
   reflejan el inventario vigente conservando los filtros, y la consulta de la spec 002
   sigue sin escribir (RF-9 a RF-19, RF-39).
4. El desplegable extensible existe como componente reutilizable aislado y parametrizado
   para zona, categoría de reactivos, recipiente, ubicación, categoría de Biblioteca y
   peligro específico NFPA 704 (con las siglas base del estándar OX, W, SA como
   sugerencias y conservación de valores libres); agrega valores nuevos validados sin
   duplicados y sin cambios de código, y usa los tokens del tema (RF-20 a RF-22).
5. `stock_minimo` es editable en los formularios de reactivo; la alerta «Stock bajo»
   (ámbar) y «Agotado» (rojo) se calculan según RF-24, se muestran como etiqueta textual
   junto al stock en tabla y ficha con contraste AA en ambos modos —y la ficha muestra el
   stock mínimo como bloque propio con su valor o «Sin dato»—, y el interruptor «Solo
   stock bajo» filtra por conjunción manteniendo los conteos globales y se apaga con
   «Limpiar filtros» (RF-23 a RF-26).
6. «Exportar .xlsx» descarga archivos nuevos que pueden volver a abrirse con una
   herramienta de hojas de cálculo: reactivos según filtros activos (incluida la lista de
   solo stock bajo, con stock mínimo y estado de alerta como columnas), biblioteca según
   filtros, y bitácora completa; los números viajan como celdas numéricas sin conversión
   ni redondeo, los ausentes como celdas vacías, y el libro original conserva su huella
   digital (RF-27 a RF-31, RNF-8).
7. «Importar .xlsx» valida antes de escribir (aborto con causa concreta en español ante
   archivo inválido o no procesable dentro de RNF-2, sin hojas reconocidas, sin columna
   obligatoria o sin registros válidos), muestra el resumen previo con sus categorías
   (leídas, válidas, avisos, duplicados) y exige confirmación; la importación confirmada
   añade los registros válidos del lote sin modificar ni eliminar existentes, conserva
   los duplicados solo tras confirmación explícita, es atómica y registra entrada de
   bitácora —una cancelada o abortada por validación no escribe nada ni genera entrada—,
   no modifica el archivo subido y no ejecuta la carga por consola; un archivo exportado
   puede reimportarse con ese mismo formato (RF-32 a RF-37). El descuento que supera la
   cantidad disponible se rechaza con mensaje en español y nunca deja el stock negativo
   (RF-17).
8. El cambio de esquema conserva íntegros los datos existentes: tras aplicarlo sobre la
   base cargada siguen contándose 493 reactivos y 79 materiales bibliográficos, la
   bitácora y la tabla de responsables existen vacías y ningún reactivo precargado tiene
   stock mínimo (RF-38).
9. `uv run pytest -q` está en verde con las 590 pruebas existentes más las nuevas; toda
   la lógica pura (alerta, descuento, validación, impacto de bitácora, filtrado de stock
   bajo, normalización de catálogos y `.xlsx`) tiene pruebas con al menos una por regla y
   existe matriz de trazabilidad RF ↔ prueba (RNF-6, RNF-7).
10. La validación de interfaz con Chrome real vía CDP documenta con claves `E-BIT-*` y
    capturas los flujos de responsable, CRUD, descuento, alertas, interruptor, historial,
    exportación e importación en escritorio y móvil (375 px), en modo claro y oscuro: 0
    errores JavaScript en consola y sin desplazamiento horizontal; la skill
    `frontend-design` se aplicó como guía y las limitaciones del entorno están declaradas
    (RNF-9).
11. Los umbrales de RNF-2 se cumplen en la Raspberry Pi 4 o en entorno equivalente
    documentado: escrituras en menos de 500 ms, exportación completa en menos de 30 s,
    importación validada en menos de 60 s y pico de memoria adicional por debajo de
    300 MB.
12. No hay regresión de las specs 001, 002 y 003 en ninguno de sus requisitos, y ningún
    archivo prohibido (libro original, assets, configuración de red) fue modificado
    (RNF-7, RNF-8).
13. Las decisiones del usuario incorporadas a esta spec están implementadas y
    verificadas: la importación añade lotes sin tocar los existentes (duplicados avisados
    y confirmados explícitamente), el descuento excesivo se rechaza sin stocks
    negativos, los responsables se persisten en la base de datos con recuerdo del activo
    por navegador, la exportación produce una descarga por vista y el peligro específico
    NFPA 704 se edita con el desplegable extensible sobre las siglas del estándar.

## Dudas abiertas

No hay dudas abiertas.
