# Spec 008 — Ajustes del historial, etiqueta «Total» y título destacado

Estado: aprobada

## Contexto y objetivo

Tras la spec 007 el inventario del Laboratorio de Biofísica (IBE - UCV) está completo en
consulta, gestión de registros, catálogos, responsables y bitácora, con 1249 pruebas en
verde. El uso diario deja tres molestias concretas:

1. Las tarjetas KPI sin filtro se rotulan «Total de reactivos» y «Total de Biblioteca»: son
   rótulos largos para tarjetas estrechas y, en el contexto de cada sección, bastaría con
   «Total».
2. La bitácora de cambios solo crece y no hay forma de vaciarla cuando el historial se
   llena de entradas antiguas o de pruebas, de modo que la vista pierde utilidad. Se pide un
   botón de limpieza del historial con confirmación.
3. El título de la aplicación, «Inventario del Laboratorio de Biofísica», se muestra hoy con
   el mismo tamaño y peso que los botones de navegación, por lo que no se distingue como
   cabecera de la aplicación.

El objetivo de esta spec es, por tanto: **acortar la etiqueta visible de la tarjeta KPI sin
filtro a «Total» en ambas secciones de inventario sin cambiar su semántica; ofrecer el
vaciado completo y confirmado del historial de cambios, exigiendo responsable activo y
dejando una entrada que documente la propia limpieza; y dar al título de la aplicación el
tratamiento de título principal del sistema tipográfico vigente**, también en la cabecera
del menú móvil.

Tres condiciones de fondo rigen la spec. Primera: **el inventario no se toca**; la limpieza
del historial solo afecta a la bitácora y nunca a reactivos, materiales bibliográficos,
responsables, al libro original de Excel ni al esquema de la base de datos. Segunda:
**la limpieza queda trazada**; vaciar el historial es la única excepción acotada al
principio de bitácora de solo anexar de la spec 004, y tras la limpieza la bitácora contiene
exactamente una entrada nueva que dice cuántas entradas se eliminaron, cuándo y quién lo
hizo; sigue prohibido editar o eliminar entradas individuales. Tercera: **la presentación
sigue el sistema de diseño vigente**; la etiqueta «Total» y el título destacado usan los
tokens de tema claro y oscuro ya existentes, sin colores, tamaños ni dependencias nuevas.

## Relación con specs anteriores

Esta spec modifica expresamente los siguientes requisitos y definiciones de specs
anteriores; el resto de su contenido se conserva sin regresión:

- **Spec 002 (consulta y filtros):**
  - **Sustituye** las definiciones «Tarjeta KPI» y «Tarjeta activa», y las RF-8, RF-9,
    RF-10, RF-11, RF-12, RF-13, RF-16, RF-17 y RF-25, en lo relativo al **rótulo visible**
    de la tarjeta sin filtro: donde decían «Total de reactivos» (en Reactivos) y «Total de
    Biblioteca» (en Biblioteca), la tarjeta visible se rotula «Total». La posición de
    primera tarjeta, el conteo global, el icono decorativo, el estado activo, el clic que
    quita el filtro de zona o de categoría y vuelve a la página 1, la consideración de
    filtro activo y el restablecimiento de «Limpiar filtros» no cambian; las referencias
    escritas a esas tarjetas —incluidos los casos límite y los criterios de finalización que
    las nombran— pasan a nombrarlas «Total».
  - Aclara la definición de filtro: «sin filtro» deja de representarse con un texto de
    etiqueta y pasa a ser únicamente la ausencia de valor de filtro; cualquier texto no
    vacío (incluidos «Total», «Total de reactivos» y «Total de Biblioteca») es un valor de
    catálogo que filtra y cuenta como filtro activo (Definición «Sin filtro», RF-2 y RF-3).
  - Mantiene sin cambios los formatos de datos (RF-30 a RF-35), la coherencia
    zona-ubicación de la RF-13, las tarjetas dinámicas por zona y por categoría y la
    naturaleza de solo lectura de la consulta.
- **Spec 004 (gestión, bitácora y Excel):**
  - Modifica la definición **«Bitácora de cambios»** y la **RF-8**: la bitácora deja de ser
    «de solo anexar» en un único punto acotado; se autoriza el **vaciado total** del
    historial mediante la acción confirmada de esta spec, y sigue prohibido editar o
    eliminar entradas individuales, parciales o por cualquier otro medio.
  - Modifica la definición **«Barra de acciones»**: en «Historial de Cambios» la barra
    contiene «Exportar .xlsx» y «Limpiar historial», porque ya no todo el historial es de
    solo lectura; no aparece en cambio ningún otro botón de modificación y no se añade
    edición ni borrado de entradas individuales.
  - Modifica la definición **«Tipos de acción (lista cerrada)»** añadiendo el tipo de acción
    **«limpieza de historial»**, y la definición **«Entrada de bitácora»** admitiendo el
    tipo de registro **«historial»**, con el formato de nombre de registro e impacto de
    RF-12 de esta spec. Amplía la **RF-5** para incluir esa entrada y la **RF-7** para que
    la vista y su exportación la muestren con los literales en español de RF-12.
  - Añade a la definición **«Impacto detallado»** el caso de la limpieza del historial: el
    impacto de esa entrada es el número de entradas eliminadas del historial (RF-12 y
    RF-18).
  - Amplía la **RF-4** (responsable activo antes de cualquier escritura): la limpieza del
    historial exige responsable activo vigente como el resto de escrituras, y a ella aplica
    la RF-29 de la spec 007.
  - Modifica el punto «Purga, retención o límite de entradas de la bitácora» de la sección
    «Fuera de alcance» de la spec 004: se autoriza únicamente el vaciado total manual y
    confirmado de esta spec; siguen fuera de alcance la retención automática, la purga por
    fecha, el borrado parcial y la recuperación de entradas borradas.
  - Califica el punto «Editar o eliminar entradas de la bitácora, o filtrar/buscar dentro
    del historial más allá de su paginación» de la sección «Fuera de alcance» de la spec
    004: sigue fuera de alcance **editar o eliminar entradas individuales o parciales**
    (por fecha, tipo, responsable o selección) y filtrar o buscar en el historial; el
    vaciado total de esta spec es la única excepción.
  - Mantiene sin cambios la exportación `.xlsx` (RF-27 a RF-31 de la spec 004): mismas seis
    columnas y mismo formato (RF-18); la exportación del historial refleja la bitácora
    vigente.
  - Mantiene sin cambios el esquema: no se añaden tablas ni columnas (RF-38 de la spec 004).
- **Spec 007 (catálogos y responsables):**
  - Modifica la definición **«Filtro activo»** y la **RF-26** en lo relativo al nombre de la
    tarjeta sin filtro: la tarjeta «Total de reactivos» o «Total de Biblioteca» se nombra
    «Total»; el criterio (una tarjeta «Total» activa no cuenta como filtro activo) no
    cambia.
  - Amplía la **RF-29**: la comprobación de vigencia del responsable activo antes de
    escribir se aplica también a la limpieza del historial. La consulta del historial y la
    apertura del diálogo de limpieza siguen sin exigir responsable activo.
  - Extiende a esta spec la **RF-32** (la consulta y la navegación no escriben; solo las
    acciones explícitas confirmadas escriben) y mantiene el alta de responsable nuevo como
    única escritura exceptuada de responsable activo.
- **Specs 003, 005 y 006 (tema, pulido y refinamiento visual):** el título destacado, la
  etiqueta «Total» y el botón «Limpiar historial» con su diálogo siguen el sistema de
  diseño, los tokens de tema claro y oscuro, la tipografía y los patrones de accesibilidad y
  respuesta móvil vigentes. Quedan expresamente afectadas, en lo que fijan, la **RF-2** de
  la spec 005 (un único botón primario por vista: «Limpiar historial» es secundario), la
  **RF-3** (iconos de las acciones: el botón nuevo lleva icono decorativo), la **RF-19** y
  la **RF-20** de la spec 005 (patrones de la tabla del historial y pliegue de 1280×800 con
  título, barra de acciones e inicio de la tabla): en el historial el botón «Limpiar
  historial» permanece visible pero deshabilitado cuando la bitácora está vacía (prevalece
  sobre la lectura literal de «sin acciones decorativas» de RF-19), y el título destacado
  usa la escala y los tokens existentes sin añadir ninguno. Los componentes reutilizables
  siguen sin importar el módulo de tema y usan variables CSS con reserva clara.
- **Contrato de escritura y anotación del modelo:** la escritura de la limpieza se realiza
  en el único módulo de escritura con confirmación de transacciones del proyecto; la lógica
  de estado de la interfaz sigue sin confirmar transacciones (lo comprueba
  `tests/test_estado_gestion.py::test_estado_define_campos_eventos_y_lectura_de_historial`
  con `.commit(`). Se actualiza el comentario del modelo que describe la bitácora como «de
  solo anexar» sin cambiar columnas, índices ni tipo alguno.
- **Pruebas existentes con contrato sustituido:** se autoriza actualizar, sin debilitar su
  cobertura, las aserciones que fijaban los contratos derogados por esta spec: el principio
  de solo anexar de la API de escritura y la lista cerrada de tipos de acción y de tipos de
  registro; los literales «Total de reactivos» y «Total de Biblioteca» como etiqueta visible
  de tarjeta; las comprobaciones de que la barra de acciones del historial solo contiene
  «Exportar .xlsx»; y las matrices de trazabilidad que citan esos contratos. El detalle y
  los límites están en RNF-7.

## Usuarios

- **Personal del laboratorio.** Docentes, investigadores, estudiantes y técnicos que
  consultan el inventario y la bitácora, y que quieren ver las tarjetas de conteo con un
  rótulo corto y encontrar la aplicación identificada con claridad.
- **Responsable del inventario.** Miembro del personal que cuida la consistencia del
  inventario y de la bitácora: vacía el historial cuando se ha vuelto inmanejable y espera
  que la propia limpieza quede documentada con su nombre.
- **Administrador del laboratorio.** Mantiene el despliegue en la Raspberry Pi 4; esta spec
  no le exige cambios de esquema ni migraciones y no cambia la carga por consola del libro
  original.
- **Desarrollador de Farmacia (USM) (usuario indirecto).** No usa esta aplicación; los
  componentes reutilizables existentes (tarjeta KPI, diálogo de confirmación, tabla del
  historial) mantienen su aislamiento y sus tokens.

## Historias de usuario

- HU-1. Como personal del laboratorio, quiero que la tarjeta de conteo sin filtro se llame
  «Total» tanto en Reactivos y Muestras como en Biblioteca, para leer las tarjetas de un
  vistazo sin rótulos largos, conservando el mismo clic y los mismos conteos.
- HU-2. Como personal del laboratorio, quiero que un valor real de catálogo llamado «Total»
  siga siendo un valor normal y no se confunda con la tarjeta que quita el filtro, para no
  filtrar por la zona o categoría equivocada.
- HU-3. Como responsable del inventario, quiero poder vaciar el historial de cambios con
  una confirmación que me diga cuántas entradas se borrarán y que es irreversible, para
  dejar la bitácora manejable sin riesgo de borrar el inventario.
- HU-4. Como responsable del inventario, quiero que la limpieza exija responsable activo y
  quede ella misma anotada en la bitácora con la fecha y el número de entradas eliminadas,
  para que el vaciado no sea una operación invisible.
- HU-5. Como personal del laboratorio, quiero que el título «Inventario del Laboratorio de
  Biofísica» se lea como el título principal de la aplicación, tanto en la barra lateral
  como en la cabecera del menú móvil, para identificar la aplicación de un vistazo.

## Definiciones

- **Tarjeta «Total»:** tarjeta KPI sin filtro de cada sección de inventario. En «Reactivos y
  Muestras» es la primera tarjeta y muestra el total de reactivos; en «Biblioteca» es la
  primera tarjeta y muestra el total de materiales bibliográficos. Su rótulo visible es
  exactamente «Total». Al pulsarla quita el filtro de zona o de categoría, marca la tarjeta
  como activa y vuelve a la página 1. Estar en la tarjeta «Total» no es un filtro activo.
  Es la única tarjeta que lleva el icono decorativo de tarjeta sin filtro y la única exenta
  de aplicar un filtro de zona o de categoría.
- **Sin filtro:** estado de una sección sin filtro de zona o de categoría. Se representa
  únicamente por la **ausencia de valor** de filtro; ningún texto significa «sin filtro».
  Cualquier texto no vacío en el filtro de zona o de categoría es un valor de catálogo
  real, filtra por él y —si el valor existe— cuenta como filtro activo, incluidos «Total»,
  «Total de reactivos», «Total de Biblioteca» y sus variantes de mayúsculas o espacios. Un
  valor de filtro que no existe en el inventario vigente se restablece a sin filtro y
  página 1 como cualquier valor inexistente (RF-15 de la spec 007), nunca por su texto.
  El texto visible de la tarjeta «Total» no es un valor de filtro.
- **Título de la aplicación:** el texto fijo «Inventario del Laboratorio de Biofísica»
  (`branding.TITULO_APLICACION`). No se renombra; solo cambia su tratamiento tipográfico.
- **Tratamiento de título principal:** el del nivel 1 de la escala tipográfica vigente:
  tamaño 22 px, peso 600, interletra −0,02 em, altura de línea 1,2 y color de texto
  principal del tema. No implica color de acento, fondo, icono ni elemento decorativo
  nuevo.
- **Historial vacío:** estado de la bitácora sin ninguna entrada. Es el estado inicial de
  una base de datos recién creada; tras una limpieza la bitácora no está vacía, porque
  conserva la entrada de la limpieza.
- **Limpieza del historial:** acción explícita y confirmada que borra **todas** las entradas
  de la bitácora —de cualquier tipo de acción, tipo de registro, fecha o responsable— y, en
  la misma transacción, registra una única entrada nueva que documenta la limpieza. No toca
  reactivos, materiales bibliográficos, responsables ni el libro original de Excel.
- **Entrada de limpieza:** la entrada de bitácora que resulta de una limpieza del historial.
  Sus campos son: fecha y hora del movimiento; responsable activo que confirmó la limpieza,
  con la grafía vigente de la tabla de responsables; tipo de acción «limpieza de
  historial»; tipo de registro «historial»; nombre de registro «Todas las entradas»; e
  impacto «N entradas eliminadas del historial» (o «1 entrada eliminada del historial»).
  En la tabla de la vista «Historial de Cambios» la columna «Registro» compone el texto
  legible de tipo y nombre según el formato vigente («Historial: Todas las entradas»); en
  el archivo `.xlsx` exportado cada dato va en su columna vigente: «Tipo de acción» =
  «limpieza de historial», «Tipo de registro» = «historial», «Nombre o título» = «Todas
  las entradas» e «Impacto» = el texto de impacto.

## Requisitos funcionales

### Etiqueta «Total» en las tarjetas KPI

- **RF-1.** EL SISTEMA debe mostrar la tarjeta KPI sin filtro de «Reactivos y Muestras» y la
  de «Biblioteca» con el rótulo visible exacto «Total», en lugar de «Total de reactivos» y
  «Total de Biblioteca»; en ambas secciones la tarjeta «Total» sigue siendo la primera,
  conserva el icono decorativo (el mismo que muestra hoy), que llevará **únicamente** esta
  tarjeta y nunca una tarjeta de zona o de categoría real, muestra el conteo global vigente
  con el formato actual (y «—» cuando no hay datos disponibles), conserva su estado activo
  y al pulsarla quita el filtro de zona o de categoría, la marca activa, vuelve a la página
  1 y no modifica la otra sección ni escribe en la base de datos.
- **RF-2.** EL SISTEMA debe distinguir la tarjeta «Total» por la **ausencia de valor de
  filtro** de zona o de categoría, nunca por el texto de la etiqueta: SI una zona de
  Reactivos o una categoría de Biblioteca tiene el texto «Total» (con cualquier
  capitalización o espacios), ENTONCES se muestra como una tarjeta propia con su texto y su
  conteo, distinta de la tarjeta «Total», sin el icono de tarjeta sin filtro, filtrar por
  ella es un filtro activo y pulsar la tarjeta «Total» no filtra por ese valor; el texto
  «Total» de la etiqueta visible no es un valor de filtro y nunca se aplica como filtro.
- **RF-3.** EL SISTEMA debe conservar sin cambios la semántica del filtrado y del
  restablecimiento: sin filtro de zona o de categoría es únicamente la ausencia de valor;
  cualquier valor no vacío —incluidos «Total», «Total de reactivos» y «Total de
  Biblioteca»— filtra por ese valor y cuenta como filtro activo; una tarjeta «Total» activa
  no cuenta como filtro activo; «Limpiar filtros» (en la barra o en el estado vacío) deja
  la sección en la tarjeta «Total», sin filtros y en la página 1; los conteos globales, el
  orden de las tarjetas, las tarjetas dinámicas por zona o categoría, la paginación, el
  orden de las tablas y las exportaciones `.xlsx` no cambian; y toda referencia escrita o
  accesible a la tarjeta sin filtro —definiciones «Filtro activo», mensajes, nombres
  accesibles de acciones y textos de ayuda— la nombra «Total».
- **RF-4.** EL SISTEMA debe mantener la accesibilidad de las tarjetas: la tarjeta «Total» se
  anuncia con su rótulo visible y su conteo dentro del grupo de tarjetas de la sección
  (cuyo nombre accesible vigente se conserva), se opera con teclado, expone su estado con
  `aria-pressed` y cumple contraste AA en modo claro y oscuro con los tokens vigentes; una
  tarjeta de zona o de categoría real cuyo texto visible coincide con «Total» (con
  cualquier capitalización o espacios) debe exponer un nombre accesible que incluya su tipo
  de valor y su texto —«Zona: <texto>» en Reactivos y «Categoría: <texto>» en Biblioteca—
  además de su conteo, de modo que su nombre accesible nunca coincida con el de la tarjeta
  «Total»; las demás tarjetas de zona o de categoría conservan su nombre accesible actual;
  con el inventario vacío o sin datos disponibles cada sección muestra solo la tarjeta
  «Total» con conteo 0 o «—», sin errores y sin modificar el resto de la vista.

### Título de la aplicación destacado

- **RF-5.** EL SISTEMA debe mostrar el texto «Inventario del Laboratorio de Biofísica» en una
  sola pieza, sin partirlo en título y subtítulo, con el tratamiento de título principal de
  la escala tipográfica vigente —tamaño 22 px, peso 600, interletra −0,02 em, altura de
  línea 1,2 y color de texto principal del tema— tanto en la barra lateral de escritorio
  como en la cabecera del panel lateral desplegable de móvil; no se añade color de acento,
  fondo, icono ni texto nuevo, y el texto del título no cambia.
- **RF-6.** EL SISTEMA debe conservar la estructura de la barra lateral y de la cabecera
  móvil con el título destacado: la barra lateral mantiene su ancho actual, el título se
  parte en las líneas que haga falta sin recortarse ni desbordar horizontalmente, y a una
  ventana de escritorio de 1280×800 la barra muestra los logos, el título, los cuatro
  botones de navegación y el pie (chip de responsable, botón de tema y subtítulo
  institucional) sin necesitar desplazamiento vertical interno; en móvil, a 375 px de
  ancho, el título sigue apareciendo solo dentro del panel lateral desplegable (no en la
  barra superior fija), no se corta y no provoca desplazamiento horizontal; el panel
  conserva el título de la aplicación como su título accesible y el subtítulo institucional
  como su descripción accesible.
- **RF-7.** EL SISTEMA debe mantener el resto de la barra y de la cabecera sin cambios
  —logos, subtítulo institucional, botones de navegación con sus conteos y estado activo
  homogéneo y pie— y el título debe cumplir contraste AA (al menos 4,5:1) con el fondo de
  la barra y del panel en modo claro y en modo oscuro usando únicamente los tokens de tema
  vigentes, sin añadir colores, tamaños ni pesos fuera de la escala existente.

### Limpieza del historial

- **RF-8.** EL SISTEMA debe ofrecer en la barra de acciones de «Historial de Cambios», junto a
  «Exportar .xlsx», un botón con texto visible «Limpiar historial» y nombre accesible
  «Limpiar historial de cambios», con icono decorativo de papelera oculto a lectores de
  pantalla (`aria-hidden`) y tratamiento de acción secundaria (no primaria), operable con
  teclado, con foco visible y área táctil de al menos 44×44 px en móvil; pulsarlo no borra
  ni escribe nada por sí solo, y no existe ningún otro control de borrado en el historial
  ni en sus filas.
- **RF-9.** EL SISTEMA debe mostrar el botón «Limpiar historial» en la vista cargada y en la
  vista con error de lectura de la sección; durante la carga inicial se mantiene el
  esqueleto de carga vigente de las specs 005 y 006, sin botón real y sin cambios en el
  esqueleto. En la vista cargada con la bitácora vacía y en la vista con error de lectura,
  el botón está deshabilitado, no ejecuta acción alguna al pulsarlo y conserva su texto y
  su nombre accesible; en la vista cargada con al menos una entrada, está habilitado.
- **RF-10.** CUANDO el usuario activa el botón «Limpiar historial» habilitado, EL SISTEMA debe
  abrir un diálogo modal de confirmación accesible con título «Limpiar el historial de
  cambios» que indique el número exacto de entradas que se eliminarán en ese momento (con
  singular y plural), advierta de que la acción es irreversible y que las entradas borradas
  no se podrán recuperar, indique que el inventario de reactivos y materiales bibliográficos
  no se modifica y que se registrará una entrada nueva con el responsable y el número de
  entradas eliminadas, y ofrezca los botones de confirmación «Limpiar historial» (con
  tratamiento de peligro y nombre accesible «Limpiar historial (confirmar)») y «Cancelar»
  (nombre accesible «Cancelar limpieza del historial»); SI el usuario cancela, pulsa Escape
  o cierra el diálogo sin confirmar, ENTONCES no se borra ni se escribe nada; el foco
  inicial queda dentro del diálogo, queda atrapado mientras está abierto y vuelve al botón
  «Limpiar historial» que lo abrió al cerrarse —o, si ese botón quedó deshabilitado por
  haber quedado la bitácora vacía, al título de la sección «Historial de Cambios»—; abrir el
  diálogo no escribe ni borra nada.
- **RF-11.** EL SISTEMA debe exigir responsable activo vigente para la limpieza del historial
  y hacerlo visible en el propio diálogo, sin selector de responsable dentro del diálogo ni
  apertura de otro modal: SI al abrir el diálogo no hay responsable activo seleccionado o el
  seleccionado ya no existe en la tabla compartida, ENTONCES el diálogo muestra en su
  interior el aviso literal «Selecciona un responsable para realizar cambios.»; al
  confirmar sin responsable activo vigente no se borra ni se escribe nada, el diálogo
  permanece abierto con el mismo aviso y, si el responsable activo ya no existía, se limpia
  el responsable activo y el recordado; el usuario cierra el diálogo (con «Cancelar»,
  Escape o clic fuera), elige un responsable en el selector del chip y vuelve a abrir el
  diálogo para confirmar; SI el responsable activo existe, la confirmación procede con la
  grafía vigente de la tabla. Abrir la sección «Historial de Cambios», abrir el diálogo y
  exportar el historial siguen sin exigir responsable activo.
- **RF-12.** CUANDO el usuario confirma la limpieza con responsable activo vigente y el
  número de entradas coincide con el indicado en el diálogo, EL SISTEMA debe, en una única
  transacción de escritura que toma el bloqueo de escritura antes de leer, contar las
  entradas, borrar todas las entradas de la bitácora existentes —cualquiera que sea su tipo
  de acción, tipo de registro, fecha o responsable, incluidas las entradas de limpiezas
  anteriores— y registrar exactamente una entrada nueva con la fecha y hora del movimiento,
  el responsable activo usado, tipo de acción «limpieza de historial», tipo de registro
  «historial», nombre de registro «Todas las entradas» e impacto «N entradas eliminadas del
  historial» (o «1 entrada eliminada del historial» si N es 1), donde N es el número real
  de entradas eliminadas; tras la operación la bitácora contiene exactamente esa única
  entrada; la limpieza no modifica reactivos, materiales bibliográficos, responsables ni el
  esquema de la base de datos.
- **RF-13.** EL SISTEMA debe acotar el fin del principio de solo anexar: el vaciado total del
  historial mediante la acción confirmada de esta spec es la única forma de borrar entradas
  de la bitácora; no existe edición, borrado individual, parcial, por rango de fechas o por
  tipo de entrada, ni recuperación de entradas borradas, y ninguna otra operación del sistema
  elimina entradas de la bitácora.
- **RF-14.** CUANDO la limpieza termina correctamente, EL SISTEMA debe cerrar el diálogo,
  devolver el foco al botón «Limpiar historial», recargar la vista «Historial de Cambios»
  desde la base de datos, mostrar exactamente la entrada de limpieza como única fila en la
  página 1 con sus textos legibles en español, dejar el total de entradas en 1 y el resumen
  «Mostrando 1–1 de 1», una sola página de 25 con «Anterior» y «Siguiente» deshabilitados,
  el contador de la sección «Historial de Cambios» en la navegación en 1, el botón «Limpiar
  historial» habilitado (hay una entrada) y anunciar en una región de estado de la propia
  vista del historial —fuera del diálogo, que se cierra— el texto «1 entrada eliminada del
  historial» (con singular y plural según el número eliminado).
- **RF-15.** SI al confirmar la limpieza la bitácora ya no tiene ninguna entrada (por
  ejemplo, porque otro equipo la limpió antes), ENTONCES EL SISTEMA no borra ni registra
  ninguna entrada, cierra el diálogo, deja la vista en su estado vacío en español con el
  botón «Limpiar historial» deshabilitado, devuelve el foco al título de la sección y
  muestra en una región de estado de la propia vista del historial el texto «El historial
  ya está vacío.», sin tratarlo como error del sistema.
- **RF-16.** SI al confirmar el número de entradas de la bitácora no coincide con el que el
  diálogo indicaba al mostrar el conteo (porque otra sesión escribió o limpió entre abrir y
  confirmar), ENTONCES EL SISTEMA no borra ni escribe nada, mantiene el diálogo abierto con
  el aviso literal «El historial cambió. Vuelve a intentarlo.», actualiza el número de
  entradas que indica el diálogo al conteo vigente y, si el conteo vigente es 0, aplica
  RF-15; una nueva confirmación con el número actualizado procede según RF-12.
- **RF-17.** SI la escritura de la limpieza falla a mitad, ENTONCES EL SISTEMA debe revertir
  toda la transacción —sin entradas borradas y sin entrada nueva—, mantener el diálogo
  abierto, mostrar un mensaje de error en español sin traza técnica en una región de alerta
  del diálogo y dejar la vista y el botón coherentes con la bitácora vigente al cancelar o
  reintentar.
- **RF-18.** EL SISTEMA debe exportar en «Exportar .xlsx» la bitácora vigente tras la
  limpieza con las mismas seis columnas, los mismos encabezados y el mismo formato que hoy,
  escribiendo en la fila de la entrada de limpieza: «Fecha y hora» con el formato vigente;
  «Responsable» con el responsable activo usado; «Tipo de acción» «limpieza de historial»;
  «Tipo de registro» «historial»; «Nombre o título» «Todas las entradas»; e «Impacto» «N
  entradas eliminadas del historial» (o «1 entrada eliminada del historial»). Debe también
  reflejar la limpieza en las demás sesiones abiertas cuando recarguen la página o
  refresquen la sección (su siguiente escritura también refresca el historial), sin
  bloquear ninguna sesión; una sesión abierta en una página del historial que quede fuera
  de rango se ajusta a la página vigente al refrescar; y debe mantener la integridad de los
  datos: la limpieza no altera los conteos de referencia del inventario (493 reactivos y 79
  materiales bibliográficos), ni la tabla de responsables, ni la carga por consola del libro
  original, ni el `.xlsx` original, y no añade dependencias ni cambios de esquema.

## Requisitos no funcionales

- **RNF-1.** Todo debe funcionar en la Raspberry Pi 4 (ARM64, 2 GB, Debian 13) dentro de la
  red local, sin Docker, sin servicios externos ni conexión a internet y sin añadir
  dependencias nuevas.
- **RNF-2.** Rendimiento medido en la Raspberry Pi 4 de 2 GB o entorno equivalente
  documentado, con build de producción y el inventario de referencia: sobre una bitácora de
  5.000 entradas, la limpieza —incluida la sincronización del estado y el refresco de la
  interfaz— se refleja en menos de 500 ms, y la vista «Historial de Cambios» con sus 25
  filas de página, su resumen y su paginación se muestra en menos de 3 segundos; la medición
  incluye la lectura, la sincronización con el estado y el renderizado de la vista con
  5.000 entradas, y ninguna operación agota los 2 GB de memoria. Si la lectura completa de
  la bitácora no cumple estas cotas, el plan puede trasladar el filtrado de página y el
  conteo total a la consulta a la base de datos (leer solo la página vigente y el total) sin
  cambiar el esquema.
- **RNF-3.** La interfaz debe seguir siendo utilizable de 375 px a 1280 px sin desplazamiento
  horizontal, incluidos el botón «Limpiar historial» y su diálogo de confirmación, la barra
  lateral con el título destacado y la cabecera del panel móvil con el mismo título; en
  móvil, las áreas táctiles nuevas miden al menos 44×44 px.
- **RNF-4.** La interfaz debe cumplir WCAG AA en modo claro y modo oscuro mediante los tokens
  centralizados del tema: contraste mínimo 4,5:1 en texto normal y 3:1 en componentes y
  bordes; foco visible; operación completa con teclado; nombres accesibles en español y
  únicos en los controles nuevos (botón de la barra y botones del diálogo con nombres
  distintos que contienen su texto visible); diálogo modal con foco atrapado y devuelto al
  control que lo abrió (o al título de la sección si ese control quedó deshabilitado);
  errores y avisos anunciados (avisos de la limpieza en regiones de estado de la vista y
  alertas dentro del diálogo); la acción destructiva no se comunica solo con color; el
  estado deshabilitado del botón es perceptible y accesible; y la tarjeta de una zona o
  categoría real llamada «Total» tiene un nombre accesible distinguible del de la tarjeta
  sin filtro (RF-4).
- **RNF-5.** Todo el texto visible y accesible —rótulos, botones, títulos, mensajes de
  confirmación y error, estados vacíos y etiquetas de bitácora— debe estar en español, sin
  literales técnicos ni trazas.
- **RNF-6.** La lógica nueva debe permanecer separada de la interfaz en funciones puras
  verificables con `uv run pytest`: composición de la entrada de limpieza (tipo de acción,
  tipo de registro, nombre de registro e impacto con singular y plural) con la fecha y hora
  recibidas por parámetro; composición del aviso de confirmación con el número de entradas;
  criterio de habilitación del botón según número de entradas y estado de carga o error de
  la lectura; y el criterio que distingue la tarjeta sin filtro (ausencia de valor) de una
  tarjeta de zona o categoría real, incluida la de texto «Total», sin depender del texto.
  La escritura del vaciado se concentra en el único módulo de escritura con confirmación de
  transacciones del proyecto; la lógica de estado de la interfaz no confirma transacciones.
  Debe existir al menos una prueba por regla y una matriz de trazabilidad RF ↔ prueba;
  ninguna tarea puede cerrarse con pruebas en rojo.
- **RNF-7.** No debe haber regresión funcional de las specs 001 a 007: `uv run pytest -q`
  debe quedar en verde con las pruebas existentes y las nuevas. Se permite actualizar,
  adaptándolas al nuevo contrato y sin debilitar su cobertura, únicamente estas aserciones
  de pruebas existentes que fijaban contratos sustituidos por esta spec:
  - **Bitácora y tipos cerrados:**
    `tests/test_escritura.py::test_bitacora_es_de_solo_anexar_en_la_api_de_escritura` (debe
    admitir la operación única de vaciado total y su entrada, y seguir prohibiendo la
    actualización de entradas y el borrado individual),
    `tests/test_gestion_bitacora.py::test_tipos_de_accion_son_una_lista_cerrada_en_espanol`
    (añade «limpieza de historial») y
    `tests/test_escritura.py::test_tipos_de_registro_admiten_catalogo_en_bitacora` (añade
    «historial»).
  - **Rótulo de las tarjetas KPI y filtro sin filtro:** literales «Total de Biblioteca» y
    «Total de reactivos» usados como etiqueta visible, como valor de tarjeta o como valor
    de filtro en `tests/test_filtros.py`, `tests/test_estado_catalogos.py` y
    `tests/test_estado_recarga.py`.
  - **Barra de acciones del historial:**
    `tests/test_pulido_interfaz.py::test_cada_vista_mantiene_un_unico_boton_primario` y
    `tests/test_pulido_interfaz.py::test_paginas_barras_de_acciones_primario_unico_e_iconos`
    (admiten el segundo botón «Limpiar historial» secundario en la barra del historial, sin
    botón primario y sin «+ Nuevo»).
  - **Matrices de trazabilidad de la spec 004:** `tests/test_trazabilidad_004.py`, cuando
    cita la prueba de solo anexar o los contratos de la bitácora modificados.
  - **Aserciones estructurales de componentes:** se actualizan los contadores de
    `tests/test_catalogo_componentes.py::test_dialogos_de_gestion_no_anidan_modal_propio`
    (de 3 a 4 llamadas a `dialogo_confirmacion(`) y de
    `tests/test_pulido_interfaz.py::test_dialogos_de_responsable_devuelven_foco_al_chip_si_origen_desaparece`
    (de 2 a 3 usos de `foco_respaldo=`), por el cuarto diálogo de limpieza del historial y
    su respaldo de foco hacia el título de la sección.
  No hay pruebas existentes que fijen el tamaño o el peso del título de la aplicación
  (`tests/test_branding.py` comprueba el texto de marca, que no cambia, y la restricción de
  peso 600 de
  `tests/test_tipografia_ritmo.py::test_peso_600_solo_en_titulos_22_y_contadores_20` se
  cumple con el nivel 1 y no se adapta). El esqueleto de carga del historial no cambia y sus
  pruebas quedan intactas. No pueden cambiar las pruebas de la carga del Excel original
  (spec 001), tipos de datos, normalización, orden, formatos de presentación, alertas de
  stock, filtros no modificados, normativa, exportación ni las de negocio de gestión de
  catálogos, responsables y escritura ajenas al acotado del solo anexar. Los tokens de
  tema, el aislamiento de componentes reutilizables (el componente de tabla del historial
  sigue sin controles de modificación y sin importar el tema ni el estado) y los formatos
  de datos se conservan.
- **RNF-8.** Integridad de los datos: la limpieza del historial es una escritura transaccional
  sobre SQLite en modo WAL, con el bloqueo de escritura tomado antes de contar y borrar, de
  modo que entre el conteo y el borrado no se intercala ninguna otra escritura; SI falla a
  mitad, ENTONCES la base de datos queda sin cambios parciales y la interfaz muestra un
  mensaje en español. Nunca se pierden ni duplican registros de inventario ni responsables;
  las pruebas usan bases temporales y nunca modifican la base de datos real ni el `.xlsx`
  original, cuya huella digital se mantiene intacta; no se dejan archivos WAL, SHM ni datos
  de desarrollo tras validar.
- **RNF-9.** La interfaz nueva se verifica con Chrome real vía CDP (el MCP `chrome-devtools`
  no es operativo en este entorno, documentado en las specs 002–007) en escritorio
  (1280×800) y móvil (375 px), en modo claro y oscuro, comprobando 0 errores JavaScript en
  consola y ausencia de desplazamiento horizontal: tarjeta «Total» en ambas secciones
  (incluida una zona o categoría real llamada «Total»), título destacado en la barra
  lateral (sin desplazamiento vertical interno a 1280×800) y en la cabecera del panel móvil,
  botón «Limpiar historial» habilitado y deshabilitado, diálogo con el número de entradas y
  el aviso de irreversibilidad, aviso de responsable activo requerido, aviso de historial
  cambiado, y estado de la vista tras la limpieza; la evidencia se documenta con claves
  `E-AJT-01`, `E-AJT-02`, … y capturas en la carpeta de esta spec, declarando con honestidad
  las limitaciones del entorno.
- **RNF-10.** Sin datos sensibles: el responsable activo sigue siendo un nombre declarativo y
  la entrada de limpieza solo guarda ese nombre, la fecha y el número de entradas eliminadas;
  no se añade autenticación, contraseñas, roles ni tokens.

## Casos límite

- **Zona o categoría real llamada «Total» (o «total», « TOTAL »):** es un valor de catálogo
  normal con su propia tarjeta, distinta de la tarjeta «Total» y sin su icono; su nombre
  accesible incluye el tipo de valor («Zona: Total» o «Categoría: Total») y su conteo; al
  pulsarla filtra por ese valor, cuenta como filtro activo y «Limpiar filtros» la desactiva
  volviendo a la tarjeta «Total»; pulsar la tarjeta «Total» no filtra por ese valor.
- **Zona o categoría real llamada «Total de reactivos» o «Total de Biblioteca»:** es un valor
  de catálogo normal que filtra y cuenta como filtro activo; no se interpreta como «sin
  filtro»; si no existe en el inventario vigente, se restablece a sin filtro y página 1
  como cualquier valor inexistente.
- **Inventario vacío o sin datos disponibles:** cada sección muestra solo la tarjeta «Total»
  con conteo 0 o «—», sin errores y sin cambiar el resto de la vista.
- **Tarjeta «Total» activa:** no es un filtro activo y no hace aparecer «Limpiar filtros» en
  la barra; el estado vacío sin filtros no ofrece la acción.
- **Historial vacío (base recién creada):** la vista muestra su estado vacío en español, el
  botón «Limpiar historial» está visible y deshabilitado y no hay diálogo posible;
  «Exportar .xlsx» mantiene el comportamiento vigente.
- **Carga inicial del historial:** se muestra el esqueleto de carga vigente, sin botón real;
  al terminar la carga se muestra el botón habilitado o deshabilitado según RF-9.
- **Error de lectura del historial:** la vista muestra el error en español con «Reintentar»
  y el botón «Limpiar historial» deshabilitado; no se puede abrir el diálogo.
- **Historial con una sola entrada:** el diálogo indica «Se eliminará 1 entrada del
  historial» y la entrada de limpieza resultante dice «1 entrada eliminada del historial».
- **Historial con muchas entradas repartidas en varias páginas:** el diálogo indica el total
  completo (no solo las 25 visibles) y tras confirmar la vista queda en la página 1 con la
  única entrada de limpieza; la paginación y el resumen se recalculan.
- **Segunda limpieza consecutiva:** borra también la entrada de la limpieza anterior y deja
  una única entrada nueva cuyo número de entradas eliminadas incluye esa entrada anterior
  (por ejemplo, «1 entrada eliminada del historial» si solo estaba la de la limpieza previa).
- **Limpiar sin responsable activo:** el diálogo se abre y muestra el aviso «Selecciona un
  responsable para realizar cambios.»; al confirmar no se borra ni se escribe nada y el
  diálogo sigue abierto con el aviso; el usuario cierra el diálogo, elige un responsable en
  el selector del chip y, al reabrir el diálogo, la confirmación procede.
- **Limpiar con responsable activo que ya no existe (renombrado o eliminado en otro equipo):**
  se limpia el responsable activo y el recordado, se muestra el aviso en el diálogo y no se
  borra ni se escribe nada; la entrada de limpieza nunca registra un responsable inexistente
  y, cuando el usuario elige un responsable vigente y reconfirma, se registra su grafía.
- **Cancelar, Escape o clic fuera del diálogo:** no se borra ni se escribe nada y el foco
  vuelve al botón «Limpiar historial»; el botón conserva su estado de habilitación.
- **Confirmar cuando la bitácora quedó vacía desde otro equipo:** no se borra ni se registra
  nada, el diálogo se cierra, la vista queda en su estado vacío con el botón deshabilitado,
  se muestra «El historial ya está vacío.» en la región de estado de la vista y el foco pasa
  al título de la sección.
- **Otra sesión escribe o limpia entre abrir y confirmar:** el número de entradas cambia; no
  se borra ni se escribe nada, el diálogo sigue abierto con el aviso «El historial cambió.
  Vuelve a intentarlo.» y el número indicado se actualiza al vigente; si el vigente es 0 se
  aplica el caso del historial vacío; una nueva confirmación con el número actualizado
  procede.
- **Fallo de base de datos durante la limpieza:** se revierte todo (ni borrado parcial ni
  entrada nueva), el diálogo sigue abierto con el mensaje de error en español y la vista
  conserva la bitácora anterior al cancelar o reintentar.
- **Exportar justo después de limpiar:** el archivo contiene la entrada de limpieza con las
  seis columnas y los encabezados vigentes: «Tipo de acción» «limpieza de historial»,
  «Tipo de registro» «historial», «Nombre o título» «Todas las entradas» e «Impacto» con el
  número de entradas eliminadas; exportar con la bitácora vacía mantiene el comportamiento
  vigente.
- **Otra sesión abierta en la página 5 del historial:** al recargar la página o refrescar la
  sección ve la única entrada de limpieza en la página 1; su siguiente escritura también
  refresca el historial; ninguna sesión queda bloqueada ni pierde su responsable activo.
- **Entrada de limpieza en la tabla y en la exportación:** en la vista se lee «limpieza de
  historial» en la acción y «Historial: Todas las entradas» en la columna «Registro»; en el
  `.xlsx` cada valor va en su columna («historial» en Tipo de registro y «Todas las
  entradas» en Nombre o título), con el impacto con el número de entradas eliminadas.
- **Título en la barra lateral a 1280×800 y con la ventana estrecha:** el título se parte en
  líneas sin recortarse; la barra lateral no necesita desplazamiento vertical interno; la
  navegación y el pie quedan visibles.
- **Título en móvil (375 px):** aparece una sola vez, dentro del panel lateral desplegable,
  con el mismo tamaño y peso; el panel lo conserva como título accesible y el subtítulo
  institucional como descripción; no hay desplazamiento horizontal ni recorte.
- **Modo oscuro:** el título usa el token de texto principal del tema oscuro con contraste
  AA, la tarjeta «Total» mantiene su estilo activo e inactivo y el botón «Limpiar historial»
  conserva su borde y texto legibles, sin colores fuera de tokens.
- **Diálogo de limpieza en 375 px:** el título, el mensaje con el número de entradas, la
  advertencia de irreversibilidad y los botones se muestran sin desplazamiento horizontal y
  con áreas táctiles de 44×44 px.

## Fuera de alcance

- Borrar entradas individuales, parciales, por rango de fechas, por tipo de acción, por tipo
  de registro o por responsable; filtrar o buscar dentro del historial más allá de su
  paginación; papelera, deshacer o recuperación de entradas borradas.
- Exportación previa obligatoria, copia de seguridad automática antes de limpiar o
  confirmaciones adicionales como escribir una palabra.
- Retención, purga automática o limpieza programada de la bitácora.
- Editar entradas de la bitácora, reescribir nombres históricos de responsable o fusionar
  responsables.
- Selector de responsable dentro del diálogo de limpieza; cambios en el selector del chip o
  en el diálogo de responsables.
- Cambiar el texto del título «Inventario del Laboratorio de Biofísica», partirlo en título y
  subtítulo, añadir logo o color de acento, o rediseñar la barra lateral y la cabecera móvil.
- Añadir tokens de tema, tamaños, pesos o colores nuevos; rediseñar las tarjetas KPI más
  allá del rótulo «Total».
- Cambiar el cálculo de las tarjetas KPI dinámicas, los conteos, el orden de las tarjetas, el
  filtrado, la paginación, las columnas o el formato de las exportaciones.
- Modificar el esqueleto de carga del historial, la lectura del libro original por consola de
  la spec 001, la carga inicial, el esquema de la base de datos, las dependencias o el modo
  WAL.
- Autenticación, autorización, roles o permisos: la limpieza se autoriza con el mismo
  responsable activo declarativo que el resto de escrituras.
- Notificaciones, correo, registro de auditoría externo o multi-idioma.

## Criterios de finalización

1. Las tarjetas KPI sin filtro de «Reactivos y Muestras» y de «Biblioteca» muestran el rótulo
   visible «Total», conservan su posición, icono, conteo, estado activo y el clic que quita
   el filtro y vuelve a la página 1; una zona o categoría real llamada «Total» es una
   tarjeta distinta, sin ese icono, con nombre accesible que incluye su tipo de valor, y
   filtrar por ella es un filtro activo; ninguna etiqueta visible actúa como «sin filtro»;
   la tarjeta «Total» no es filtro activo y los textos y nombres accesibles la nombran
   «Total» (RF-1 a RF-4).
2. El título «Inventario del Laboratorio de Biofísica» se muestra en una sola pieza con
   tamaño de nivel 1 (22 px), peso 600, interletra −0,02 em, altura de línea 1,2 y color de
   texto principal, en la barra lateral de escritorio y en la cabecera del panel móvil, sin
   añadir colores, tokens ni elementos nuevos; la barra lateral muestra logos, título,
   navegación y pie sin desplazamiento vertical interno a 1280×800; en móvil no provoca
   desplazamiento horizontal y el panel conserva su título y descripción accesibles (RF-5 a
   RF-7).
3. La barra de acciones del historial ofrece «Limpiar historial» junto a «Exportar .xlsx»,
   secundario y accesible, en la vista cargada y en la de error de lectura, deshabilitado
   cuando la bitácora está vacía o la lectura falló, sin cambios en el esqueleto de carga y
   sin escribir nada al pulsarlo (RF-8, RF-9).
4. Pulsar «Limpiar historial» abre un diálogo accesible con el número exacto de entradas a
   eliminar (singular y plural), el aviso de que es irreversible, la indicación de que el
   inventario no se modifica y de que se registrará una entrada nueva, y botones «Limpiar
   historial» y «Cancelar» con nombres accesibles distintos; cancelar, Escape o cerrar sin
   confirmar no cambia nada y devuelve el foco al botón; el foco queda atrapado (RF-10).
5. Confirmar exige responsable activo vigente: el diálogo muestra en su interior el aviso
   literal «Selecciona un responsable para realizar cambios.» cuando falta o ya no existe,
   y confirmar sin él no borra ni escribe nada y mantiene el diálogo abierto hasta que el
   usuario cierra, elige responsable en el selector del chip y reabre; abrir el historial,
   abrir el diálogo y exportar siguen sin exigir responsable activo (RF-11).
6. Confirmar con responsable vigente y conteo coincidente borra, en una única transacción
   con bloqueo de escritura tomado antes de contar, todas las entradas (incluidas las de
   limpiezas anteriores) y registra exactamente una entrada con fecha y hora, responsable,
   tipo de acción «limpieza de historial», tipo de registro «historial», nombre «Todas las
   entradas» e impacto con el número real de entradas eliminadas; la vista queda en página 1
   con 1 entrada, resumen «Mostrando 1–1 de 1», paginación deshabilitada, contador de la
   sección en 1, botón habilitado y el anuncio «1 entrada eliminada del historial» en una
   región de estado de la propia vista (RF-12, RF-14).
7. El principio de solo anexar queda acotado: solo el vaciado total confirmado borra
   entradas de la bitácora; no existe edición, borrado individual, parcial, por fecha, por
   tipo o por responsable, ni recuperación; no hay otro control de borrado en el historial
   (RF-13).
8. Confirmar con la bitácora ya vacía no borra ni escribe nada, cierra el diálogo, deja la
   vista en su estado vacío con el botón deshabilitado y muestra «El historial ya está
   vacío.» en la región de estado de la vista; si el conteo cambió entre abrir y confirmar
   no se escribe nada, el diálogo sigue abierto con «El historial cambió. Vuelve a
   intentarlo.» y el conteo actualizado; un fallo a mitad revierte toda la transacción y
   muestra el error en español dentro del diálogo (RF-15 a RF-17).
9. La exportación `.xlsx` del historial mantiene las seis columnas, encabezados y formato
   vigentes y escribe la entrada de limpieza en sus columnas («limpieza de historial»,
   «historial», «Todas las entradas» y el impacto); las demás sesiones abiertas lo reflejan
   al recargar o refrescar sin bloquearse y su paginación fuera de rango se ajusta; la
   limpieza no altera los conteos de referencia (493 reactivos, 79 materiales
   bibliográficos), ni responsables, ni el `.xlsx` original, no cambia el esquema ni añade
   dependencias (RF-18, RNF-1, RNF-8).
10. La interfaz cumple en 375 px y 1280×800, en modo claro y oscuro: sin desplazamiento
    horizontal, WCAG AA, teclado, foco atrapado y devuelto, áreas táctiles de 44×44 px,
    nombres accesibles únicos y distinguibles, texto en español; validación con Chrome real
    vía CDP documentada con claves `E-AJT-*` y capturas, con las limitaciones del entorno
    declaradas (RNF-2 a RNF-5, RNF-9, RNF-10).
11. `uv run pytest -q` queda en verde con las pruebas existentes y las nuevas, actualizando
    solo —sin debilitar su cobertura— las aserciones de los contratos sustituidos por esta
    spec enumeradas en RNF-7 (bitácora de solo anexar, tipos cerrados de acción y registro,
    rótulo de las tarjetas KPI y filtro sin filtro, barra de acciones del historial y
    matrices de trazabilidad), con al menos una prueba por regla y matriz de trazabilidad
    RF ↔ prueba (RNF-6, RNF-7).

## Dudas abiertas

Ninguna.
