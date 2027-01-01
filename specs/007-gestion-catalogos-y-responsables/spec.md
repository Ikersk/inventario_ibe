# Spec 007 — Gestión de catálogos y responsables

Estado: implementada

## Contexto y objetivo

Las specs 001 a 006 dejaron el inventario del Laboratorio de Biofísica (IBE - UCV)
consultable, editable registro a registro y trazable en una bitácora de solo anexar, con
1029 pruebas en verde. Sin embargo, los valores que alimentan los desplegables del
inventario —zona, ubicación, categoría de reactivos, categoría de Biblioteca, recipiente,
peligro específico NFPA 704 y las unidades de cantidad y concentración— solo se pueden
ampliar: no existe forma de corregir un valor mal escrito ni de sustituirlo en bloque. Las
unidades de cantidad y concentración son, además, listas cerradas fijas, por lo que no se
pueden ampliar ni corregir desde la interfaz. Los responsables conocidos solo pueden
agregarse: no se pueden renombrar ni eliminar. Y la acción «Limpiar filtros» solo aparece
en el estado vacío de la tabla —que también se muestra cuando el inventario está vacío sin
filtros—, no en la barra de filtros cuando el personal quiere restablecer los filtros a
mano.

El objetivo de esta spec es **completar la gestión de los catálogos abiertos mediante el
renombrado de valores —sin acción de borrado de catálogos—, abrir las unidades a
catálogo editable y permitir renombrar y eliminar responsables**, más poner «Limpiar
filtros» a mano en la barra de filtros de ambas secciones de inventario, y dejar explícita
la definición vigente de la alerta de stock para evitar ambigüedad entre número de envases
y cantidad.

Tres condiciones de fondo rigen la spec. Primera: **los catálogos siguen derivándose de los
valores presentes en los registros**; no se crean tablas ni valores de catálogo sin ningún
registro que los use, y el esquema de la base de datos no cambia. Los catálogos no tienen
acción «Eliminar»: un valor se corrige o reasigna renombrándolo, o editando (incluso
vaciando un campo opcional, donde se admita) los registros que lo usan; cuando ningún
registro lo usa, el valor desaparece solo del catálogo y de los desplegables, y nunca se
vacía ningún campo automáticamente. Segunda: **la fidelidad de los datos manda**; renombrar
un catálogo o una unidad nunca convierte valores numéricos ni altera cantidades,
concentraciones, stock mínimo o número de envases, y el libro original del laboratorio nunca
se toca. Tercera: **la bitácora sigue siendo de solo anexar**; los renombrados de catálogo
se registran como entradas nuevas y legibles, y renombrar o eliminar un responsable nunca
reescribe entradas históricas, que conservan el nombre con el que se escribieron.

La alerta de stock **no cambia**: depende únicamente de `cantidad` frente a `stock_minimo`;
`nro_envases` es informativo y no influye en la alerta ni multiplica la cantidad. Esta
spec lo deja explícito como requisito, sin modificar la regla.

## Relación con specs anteriores

Esta spec modifica expresamente los siguientes requisitos y definiciones de specs
anteriores; el resto de su contenido se conserva sin regresión:

- **Spec 004 (gestión, bitácora y Excel):**
  - Modifica la definición «Catálogo abierto» y las RF-10, RF-12, RF-20, RF-21 y RF-22:
    las unidades de cantidad y de concentración dejan de ser listas cerradas fijas y pasan a
    ser catálogos abiertos editables con desplegable extensible, con la misma validación en
    servidor y normalización que el resto de catálogos abiertos, incluida la opción de
    ausencia «Sin unidad».
  - Modifica la definición «Gramáticas vigentes» y la RF-33 (importación): el valor de las
    columnas de unidad ya no se rechaza por no pertenecer a una lista cerrada; se acepta
    como texto de catálogo normalizado (una celda vacía o solo con espacios es unidad
    ausente), conservando la regla especial de «Puro» aplicada a su texto normalizado.
  - Modifica la definición «Tipos de acción (lista cerrada)» añadiendo el tipo «edición de
    catálogo» (no existe un tipo de acción para borrar valores de catálogo), y modifica la definición «Entrada de
    bitácora»: el tipo de registro deja de ser solo «reactivo» o «bibliográfico» y admite
    también «catálogo», con el formato de nombre de registro e impacto de RF-12 de esta
    spec. Amplía las RF-5 y RF-6 para incluir estas entradas de bitácora.
  - Amplía la RF-4: renombrar valores de catálogo y renombrar o eliminar responsables
    requieren responsable activo; además, antes de **cualquier** escritura —de registros
    (crear, editar, eliminar), descuento de consumo, importación confirmada, renombrado de
    catálogo y renombrado o eliminación de responsable— el sistema comprueba que el
    responsable activo siga existiendo en la tabla compartida y, si no existe, lo limpia y
    muestra el aviso en español sin escribir (RF-29). El alta de un responsable nuevo sigue
    siendo accesible sin responsable activo.
  - Aclara la RF-3: la restauración al recargar de un nombre recordado que ya no existe en
    la tabla sigue sin error visible; en sesiones ya abiertas deja de asumirse que el nombre
    anterior se conserva hasta recargar, porque la comprobación de RF-29 se aplica en la
    siguiente escritura.
  - Deja sin efecto el punto «Baja, renombrado o edición de responsables» de la sección
    «Fuera de alcance» de la spec 004; la bitácora sigue preservando los nombres usados
    aunque ya no existan en la tabla de responsables.
  - Aclara que el renombrado de un valor de catálogo queda exceptuado del punto «Edición
    masiva en lote de registros existentes desde la web» de la sección «Fuera de alcance» de
    la spec 004; el resto de la edición masiva genérica de campos sigue fuera de alcance.
  - Mantiene sin cambios las RF-23, RF-24, RF-25 y RF-26: la alerta de stock sigue
    dependiendo solo de `cantidad` y `stock_minimo`, y el interruptor «Solo stock bajo» se
    apaga con «Limpiar filtros» como antes.
  - Mantiene sin cambios la RF-38 y el esquema: no se añaden tablas ni columnas.
- **Spec 002 (consulta y filtros):**
  - Amplía la RF-25: «Limpiar filtros» deja de estar solo en el estado sin resultados y pasa
    a ofrecerse también en la barra de filtros de Reactivos y de Biblioteca, con el mismo
    restablecimiento y los criterios precisos de la Definición «Filtro activo» y de RF-26
    de esta spec.
  - **Sustituye** la definición «Tarjeta KPI», la RF-10 y el caso límite «Zona con conteo
    0»: las tarjetas KPI de zona pasan a generarse dinámicamente a partir de las zonas
    presentes en el inventario vigente —«Total de reactivos» más una por cada zona
    presente—, con «Estantes», «Nevera» y «Mesón 3 central» en su orden canónico mientras
    existan y las zonas nuevas con su propia tarjeta. Una zona sin registros no está
    presente y no tiene tarjeta; ya no existe una tarjeta fija que pueda mostrar 0. Las
    tarjetas se recalculan tras cualquier escritura de registros (RF-15, RF-16 y RF-19 de
    la spec 004), no solo tras un renombrado de catálogo.
  - Modifica las RF-11, RF-12 y RF-14 y el caso límite de ubicaciones agrupadas: el selector
    de ubicaciones agrupadas refleja zonas y ubicaciones nuevas o renombradas, agrupa una
    misma ubicación en cada zona donde exista y conserva la etiqueta de coincidencia
    ubicación=zona según RF-18.
  - Mantiene sin cambios los formatos de datos (RF-30 a RF-35), la coherencia
    zona-ubicación de RF-13 y la naturaleza de solo lectura de la consulta.
- **Spec 001 (carga inicial):** no se modifica. La lectura del Excel original por consola
  conserva sus gramáticas y unidades reconocidas; la apertura de unidades aplica a los
  formularios web, la importación/exportación web y la gestión de catálogos.
- **Specs 003, 005 y 006 (tema, pulido y refinamiento visual):** la sección nueva de
  catálogos, los diálogos y las acciones nuevas del popover de responsable siguen el
  sistema de diseño, los tokens de tema claro y oscuro, la tipografía y los patrones de
  accesibilidad y respuesta móvil vigentes; «Limpiar filtros» conserva su variante
  secundaria de borde neutro y el patrón de acciones solo cuando son ejecutables. El
  ajuste visual posterior declarado en «Cambios sobre la versión aprobada» prevalece sobre
  detalles de presentación de 005 y 006 que fijaban otra disposición del popover de
  responsable (fila compacta de alta y ancho), de la sección «Catálogos» o de la
  visibilidad de «Limpiar filtros»; la lógica de negocio no cambia.
- **Pruebas existentes con contrato sustituido:** se autoriza actualizar, sin debilitar su
  cobertura, las aserciones que fijaban los contratos derogados por esta spec: listas
  cerradas de unidades y detección exacta de «Puro»; tarjetas KPI fijas con zonas en cero;
  coincidencia de zona canónica con tildes plegadas; ubicaciones repetidas entre zonas;
  «Limpiar filtros» y estado vacío; grafía representativa de catálogos; matrices de
  trazabilidad de la spec 002; pruebas de bitácora, escritura, exportación y estado de la
  spec 004 que fijen la lista cerrada de tipos de registro o deban admitir el tipo de
  registro «catálogo»; y las pruebas de interfaz que fijaban el layout anterior de
  «Catálogos», el popover de responsable y «Limpiar filtros», conforme a lo indicado en
  RNF-7 y en «Cambios sobre la versión aprobada». El detalle y los límites están en RNF-7
  y en el criterio 11 de finalización; el resto de pruebas de la spec 001, formatos,
  alertas, orden, filtros no modificados y normativa permanecen intactas.

## Usuarios

- **Personal del laboratorio.** Docentes, investigadores, estudiantes y técnicos que
  mantienen el inventario: corrigen valores de catálogo mal escritos, reasignan sus
  registros, añaden unidades nuevas y limpian los filtros con un botón visible.
- **Responsable del inventario.** Miembro del personal que cuida la consistencia del
  inventario y de la lista de responsables: renombra o elimina nombres obsoletos y revisa
  que los renombrados de catálogo queden documentados en la bitácora con su impacto.
- **Administrador del laboratorio.** Mantiene el despliegue en la Raspberry Pi 4; esta
  spec no le exige cambios de esquema ni migraciones y sigue siendo el único que ejecuta la
  carga por consola del libro original.
- **Desarrollador de Farmacia (USM) (usuario indirecto).** No usa esta aplicación; los
  componentes reutilizables existentes (desplegable extensible, diálogo de confirmación,
  indicador y tabla) mantienen su aislamiento y tokens.

## Historias de usuario

- HU-1. Como personal del laboratorio, quiero corregir un valor de catálogo mal escrito o
  una grafía incorrecta (mayúsculas o espacios) y reasignar en bloque los registros que lo
  usan, para que el inventario quede coherente sin editar registro a registro.
- HU-2. Como personal del laboratorio, quiero recibir un aviso claro si intento renombrar
  un valor de catálogo a otro que ya existe, para no reasignar registros a otro valor por
  error ni perder la separación entre ellos.
- HU-3. Como personal del laboratorio, quiero que el sistema nunca borre ni vacíe
  automáticamente los valores de catálogo de mis registros, y que un valor desaparezca del
  catálogo solo cuando ningún registro lo use, para mantener la integridad de los datos.
- HU-4. Como personal del laboratorio, quiero renombrar zonas y ubicaciones y que los
  filtros, las tarjetas KPI y el selector agrupado reflejen los cambios, para que la
  organización física del laboratorio no quede encorsetada.
- HU-5. Como personal del laboratorio, quiero usar unidades de cantidad y concentración que
  no estén en una lista fija y poder corregir su grafía, sin que el sistema convierta
  cantidades ni altere el stock mínimo, para reflejar la realidad del laboratorio sin
  perder fidelidad de datos.
- HU-6. Como personal del laboratorio, quiero un botón «Limpiar filtros» en la barra de
  filtros de Reactivos y de Biblioteca que aparezca solo cuando haya algún filtro activo,
  para restablecer la vista con un clic sin ocupar una línea vacía.
- HU-7. Como responsable del inventario, quiero renombrar o eliminar responsables
  obsoletos desde el popover de perfil, con aviso si es el activo o si tiene entradas en la
  bitácora, para mantener la lista compartida al día sin reescribir el histórico.
- HU-8. Como responsable del inventario, quiero que cada renombrado de catálogo quede en la
  bitácora con el cambio y el número de registros afectados, para poder reconstruir qué se
  modificó, cuándo y quién lo hizo.
- HU-9. Como responsable del inventario, quiero una definición inequívoca de la alerta de
  stock que confirme que solo depende de la cantidad frente al stock mínimo y que el número
  de envases es informativo, para no esperar avisos que el sistema no debe calcular.

## Definiciones

- **Catálogos gestionables e independientes:** ocho catálogos, cada uno identificado por su
  tipo de registro y campo lógico: (1) zona de reactivos, (2) ubicación de reactivos,
  (3) categoría de reactivos, (4) categoría de material bibliográfico, (5) recipiente de
  reactivos, (6) peligro específico NFPA 704, (7) unidad de cantidad y (8) unidad de
  concentración. La identidad de un valor incluye siempre su catálogo: el mismo texto en dos
  catálogos distintos (por ejemplo, zona y ubicación, categoría de Reactivos y categoría de
  Biblioteca, unidad de cantidad y unidad de concentración) son valores independientes y
  renombrar uno no afecta al otro. El estado físico (lista cerrada Sólido, Líquido, Otros o
  ausente) y los niveles NFPA 704 (enteros de 0 a 4 o ausentes) no son catálogos
  gestionables.
- **Valor de catálogo (clase de equivalencia):** dentro de un mismo catálogo, todos los
  textos que coinciden tras normalizar espacios y sin distinguir mayúsculas de minúsculas
  pertenecen a la misma clase de equivalencia y forman un único valor de catálogo. La
  identidad o clave de la clase es la combinación del catálogo y del texto normalizado sin
  distinguir mayúsculas; no se pliegan tildes ni se aplican equivalencias heurísticas (dos
  textos que solo difieren en una tilde son valores distintos). Un valor que queda vacío tras
  normalizar espacios se rechaza con un mensaje en español. Un valor está **presente**
  cuando al menos un registro vigente lo usa en cualquiera de sus grafías; los valores nulos
  o solo con espacios no cuentan.
- **Grafía representativa:** grafía con la que se muestra un valor de catálogo en la sección
  «Catálogos», en las opciones de los desplegables y en los filtros. Es la grafía más
  frecuente entre los registros vigentes de la clase y, en empate de frecuencia, la del
  registro de `id` más bajo que la use. El número de registros mostrado junto al valor es la
  suma de todos los registros de la clase, con independencia de la grafía concreta de cada
  uno.
- **Normalización de valor de catálogo:** recorte de espacios en los extremos y colapso de
  espacios internos consecutivos en uno solo; para comparar valores se ignoran mayúsculas
  y minúsculas (sin plegar tildes), conservando la grafía visible y los acentos al guardar.
- **Renombrado de valor de catálogo:** única operación de gestión de un valor de catálogo,
  que sustituye la grafía o el texto de la clase por un valor nuevo normalizado en todos los
  registros de la clase, en una sola transacción. SI el valor nuevo coincide en identidad
  con otra clase existente del mismo catálogo, el renombrado se RECHAZA con un mensaje en
  español indicando que el valor ya existe, sin reasignar ni modificar registros. SI
  coincide en identidad con la propia clase de origen: cuando la grafía normalizada es
  distinta de la representativa (por ejemplo, `nevera` → `Nevera` o `ml` → `mL`), es una
  corrección de grafía válida que reasigna todos los registros de la clase a la grafía
  nueva y genera entrada de bitácora; cuando la grafía normalizada es idéntica a la
  representativa, no hay cambio ni entrada en la bitácora. No existe operación ni botón de
  eliminación de valores de catálogo.
- **Sin acción de borrado de valores de catálogo:** un valor deja de existir en un catálogo
  y en los desplegables cuando ningún registro lo usa, como consecuencia de renombrarlo o de
  editar (incluido vaciar un campo opcional donde se admita) los registros que lo usaban, o
  de eliminar esos registros. Ninguna operación de catálogo vacía campos de forma
  automática.
- **Catálogo abierto:** campo de texto extensible cuyos valores no están limitados a una
  lista cerrada; las opciones surgen de los valores presentes en el inventario vigente (una
  opción por clase, con su grafía representativa) más la opción «+ Agregar nuevo…». Desde
  esta spec incluye también las unidades de cantidad y de concentración, que además ofrecen
  la opción explícita de ausencia «Sin unidad». El peligro específico añade las sugerencias
  base del estándar.
- **Sugerencias base NFPA 704:** OX, W y SA son sugerencias fijas del estándar que siempre
  se ofrecen en el desplegable de peligro específico; no son valores de catálogo
  gestionables. Si un registro contiene un valor cuya clase coincide con una sugerencia, ese
  valor sí es un valor presente y puede renombrarse como cualquier otro, sin que la
  sugerencia deje de ofrecerse.
- **Zona canónica:** clase de equivalencia cuya identidad en el catálogo de zona coincide
  con Estantes, Nevera o Mesón 3 central aplicando la normalización de valor de catálogo
  (espacios normalizados, sin distinguir mayúsculas, conservando tildes). Conservan
  prioridad de orden en las tarjetas KPI y en el selector de ubicaciones agrupadas mientras
  existan en el inventario vigente; una grafía con distinta tilde es otra zona, no canónica.
- **Unidad «Puro»:** unidad normal del catálogo de concentración, editable como las demás,
  que puede registrarse sin valor numérico. Su regla especial se aplica cuando el texto
  normalizado de la unidad de concentración es «Puro» sin distinguir mayúsculas ni espacios;
  con «Puro» no se admite valor numérico de concentración y, sin valor, la concentración se
  muestra solo como «Puro». Al renombrar una unidad de cantidad o de concentración cuyo
  destino normalizado sea «Puro», si algún registro afectado tiene `concentracion_valor`
  numérico, el renombrado se rechaza según RF-10. En cantidad no tiene regla especial salvo
  esa comprobación de destino.
- **Catálogos derivados:** los catálogos no se almacenan como tablas ni listas propias; las
  opciones de cada uno son las clases de valores presentes en los registros vigentes. No
  existen valores de catálogo sin ningún registro que los use.
- **Alerta de stock:** «Agotado» cuando la cantidad definida es 0; «Stock bajo» cuando la
  cantidad definida es mayor que 0, el stock mínimo está definido y la cantidad es menor o
  igual que el stock mínimo; «Agotado» prevalece sobre «Stock bajo». El número de envases
  (`nro_envases`) es un dato informativo que no interviene en la alerta, no multiplica la
  cantidad y no se modifica con el descuento de consumo.
- **Operación de catálogo:** cada renombrado de un valor de catálogo que produce un efecto
  —incluida la corrección de grafía por mayúsculas o espacios— ejecutado de forma explícita
  desde la interfaz.
  Genera exactamente una entrada de bitácora por operación, no una por registro afectado;
  los renombrados rechazados y los que no cambian nada no generan entrada.
- **Filtro activo:** en Reactivos, una búsqueda con al menos un carácter no blanco, una
  tarjeta KPI de zona distinta de «Total de reactivos», una ubicación distinta de «Todas las
  ubicaciones», el riesgo alto NFPA activado o «Solo stock bajo» activado. En Biblioteca, una
  búsqueda con al menos un carácter no blanco o una categoría distinta de «Total de
  Biblioteca». Una búsqueda formada solo por espacios, «Todas las ubicaciones», la tarjeta
  «Total de reactivos» o «Total de Biblioteca» y los interruptores apagados no cuentan como
  filtro activo.
- **Pestaña de catálogo:** cada una de las ocho divisiones de la sección «Catálogos», una por
  catálogo gestionable y en el orden fijo de la Definición «Catálogos gestionables e
  independientes». Solo la pestaña activa muestra su panel con las filas compactas de sus
  valores presentes.

## Requisitos funcionales

### Sección «Catálogos», carga y refresco

- **RF-1.** EL SISTEMA debe ofrecer una sección «Catálogos» accesible desde la navegación
  principal —barra lateral en escritorio y panel lateral desplegable en móvil— junto a
  «Reactivos y Muestras», «Biblioteca» e «Historial de Cambios», sin requerir responsable
  activo para consultarla. La sección activa de la navegación, incluida «Catálogos», debe
  mostrarse exactamente con las mismas señales visuales y accesibles que las demás secciones
  (borde, fondo y color de acento, y estado de página actual) en modo claro y en modo
  oscuro, sin diferencias de estilo apreciables en modo oscuro.
- **RF-2.** EL SISTEMA debe presentar en «Catálogos» una pestaña por cada uno de los ocho
  catálogos gestionables, en el orden fijo de la Definición «Catálogos gestionables e
  independientes»: (1) Zona, (2) Ubicación, (3) Categoría de reactivos, (4) Categoría de
  material bibliográfico, (5) Recipiente, (6) Peligro específico, (7) Unidad de cantidad y
  (8) Unidad de concentración, con etiquetas únicas y accesibles, de modo que solo se muestre
  el panel del catálogo activo y la pestaña activa por defecto sea «Zona»; la pestaña activa
  se conserva al refrescar los datos. Dentro de cada pestaña, EL SISTEMA debe mostrar una
  fila compacta horizontal por cada clase de equivalencia presente en el inventario vigente,
  con la grafía representativa a la izquierda, el número total de registros de la clase
  sumando todas sus grafías y la acción discreta «Renombrar» a la derecha en la misma línea,
  en orden alfabético equivalente al de la spec 002 (normalización NFKD con tildes plegadas
  y `ñ`→`n` para ordenar, empate determinista por clave de identidad y grafía
  representativa); cada catálogo muestra su estado vacío en español sin errores en su
  pestaña si no tiene valores presentes.
- **RF-3.** EL SISTEMA debe tratar los ocho catálogos como independientes: la identidad de
  cada valor incluye el catálogo (tipo de registro y campo lógico) y renombrar un valor de
  un catálogo modifica únicamente ese campo de ese tipo de registro; el mismo texto en otro
  catálogo no cambia y no se considera «valor ya existente» al renombrar en un catálogo
  distinto.
- **RF-4.** EL SISTEMA debe mantener los catálogos como catálogos derivados de los registros
  vigentes: no crea tablas ni listas de catálogo propias, no admite valores de catálogo sin
  ningún registro que los use, no cambia el esquema de la base de datos y no ofrece botón ni
  operación de eliminación de valores de catálogo; cuando ningún registro usa un valor, este
  desaparece automáticamente de «Catálogos» y de los desplegables.
- **RF-5.** EL SISTEMA debe gestionar los estados de carga, error y vacío de «Catálogos»:
  MIENTRAS carga, muestra el patrón de carga vigente con la silueta de la barra de pestañas
  y de las filas compactas dentro del panel (misma rejilla y dimensiones que la vista real,
  sin salto perceptible al reemplazarse y sin aparentar un catálogo vacío); SI falla la
  lectura, muestra en la sección un mensaje de error en español sin traza técnica ni detalles
  internos, con un botón «Reintentar» que vuelve a cargar; SI un catálogo no tiene valores
  presentes, muestra su estado vacío en español sin errores dentro de su pestaña.
- **RF-6.** CUANDO termine cualquier escritura que pueda crear, cambiar o dejar sin uso
  valores de catálogo —renombrado de catálogo, creación, edición, eliminación o importación
  confirmada de registros—, EL SISTEMA debe actualizar la sección «Catálogos» y las opciones
  de los desplegables extensibles y del selector de ubicaciones a partir del inventario
  vigente, sin valores fantasma ni conteos obsoletos.

### Renombrar valores de catálogo

- **RF-7.** EL SISTEMA debe ofrecer en cada fila compacta de «Catálogos» la acción discreta
  «Renombrar» a la derecha de la fila, con nombre accesible único que nombra el valor y su
  catálogo, y ninguna acción «Eliminar» de valores de catálogo; la acción exige responsable
  activo (RF-16) y abre el diálogo de RF-8 sin modificar datos al abrirse.
- **RF-8.** CUANDO el usuario elige «Renombrar», EL SISTEMA debe abrir un diálogo de
  confirmación accesible que muestre el nombre del catálogo, el valor actual (su grafía
  representativa), un campo con el valor nuevo y el número de registros afectados (total de
  la clase), con los botones de confirmación «Renombrar» y «Cancelar»; SI el usuario
  cancela, cierra con Escape o abandona el diálogo sin confirmar, ENTONCES no modifica
  ningún registro ni genera entrada en la bitácora; el foco inicial queda dentro del
  diálogo, queda atrapado mientras está abierto y vuelve al control que lo abrió al
  cerrarse, y los errores de validación se anuncian en español.
- **RF-9.** CUANDO el usuario confirma un renombrado, EL SISTEMA debe normalizar el valor
  nuevo (recorte y colapso de espacios) y evaluar su identidad en el mismo catálogo: SI
  queda vacío o solo con espacios, ENTONCES lo rechaza con un mensaje en español sin
  modificar registros ni generar bitácora; SI su identidad coincide con otra clase
  existente del mismo catálogo, ENTONCES rechaza el renombrado con un mensaje en español que
  indique que el valor ya existe, sin reasignar los registros a esa clase, sin modificar
  ningún registro y sin generar entrada; SI su identidad coincide con la propia clase de
  origen y la grafía normalizada es idéntica a la representativa, ENTONCES no hay cambio ni
  entrada; SI su identidad coincide con la propia clase de origen y la grafía normalizada
  es distinta de la representativa (corrección de grafía por mayúsculas o espacios),
  ENTONCES reasigna en una sola transacción todos los registros de la clase a la grafía
  nueva, actualiza la grafía representativa y genera entrada de bitácora según RF-12; SI su
  identidad no coincide con ninguna clase existente, ENTONCES reasigna en una sola
  transacción todos los registros de la clase a la grafía nueva y genera entrada según
  RF-12.
- **RF-10.** SI el valor nuevo normalizado de un renombrado de unidad —de cantidad o de
  concentración— es «Puro» sin distinguir mayúsculas ni espacios, ENTONCES EL SISTEMA debe
  comprobar los registros afectados: SI alguno tiene `concentracion_valor` numérico (valor
  no nulo), debe rechazar el renombrado con un mensaje en español que indique cuántos
  registros tienen concentración numérica y que hay que dejar su concentración sin valor
  antes, sin modificar ningún registro ni generar bitácora. Esta comprobación cubre también
  el ciclo inverso de renombrar «Puro» a otro texto, añadir cifras por edición normal y
  renombrar de vuelta a «Puro». «Puro» sigue siendo una unidad normal editable; la regla
  especial se aplica al texto normalizado «Puro».
- **RF-11.** CUANDO se ejecuta un renombrado válido, EL SISTEMA debe actualizar todos los
  registros de la clase de origen en una sola transacción, conservando su cifra exacta en
  cantidad, concentración numérica y stock mínimo sin conversión de unidades, y registrar la
  entrada de bitácora de RF-12 en la misma transacción; SI la operación falla a mitad,
  ENTONCES revierte todos los cambios de registros y bitácora, deja la base de datos sin
  cambios parciales y muestra un mensaje en español.
- **RF-12.** CUANDO se ejecuta un renombrado de catálogo con efecto, EL SISTEMA debe
  registrar exactamente una entrada de bitácora por operación, nunca una por registro
  afectado, con estos campos: fecha y hora del movimiento; responsable activo; `tipo_accion`
  con el literal «edición de catálogo»; `tipo_registro` con el literal «catálogo»;
  `nombre_registro` con el nombre del catálogo y la grafía representativa de origen, con el
  formato «<Catálogo>: <valor de origen>» (por ejemplo, «Zona: nevera»); e `impacto` legible
  en español con la grafía anterior, la grafía nueva y el número de registros actualizados
  con la entidad correspondiente en singular o plural (por ejemplo, `Valor anterior:
  «nevera» · Valor nuevo: «Nevera» · 263 reactivos actualizados` o `12 materiales
  bibliográficos actualizados`). En «Historial de Cambios» la entrada se muestra con la
  acción «edición de catálogo», el tipo de registro «Catálogo», el catálogo y el valor de
  origen, y el impacto; su exportación incluye esa misma entrada con los mismos literales
  legibles.
- **RF-13.** SI la clase de valor que se intenta renombrar ya no existe en el inventario
  vigente en el momento de confirmar (por ejemplo, porque otro equipo la renombró o porque
  el último registro que la usaba se editó antes), ENTONCES EL SISTEMA debe rechazar la
  operación con un mensaje en español, sin escribir ni generar entrada en la bitácora.
- **RF-14.** EL SISTEMA no debe vaciar automáticamente ningún campo al renombrar ni al
  gestionar un catálogo; para quitar un valor de un registro se edita ese registro (o se
  renombra el catálogo a otro valor, o se elimina el registro según la spec 004), y cuando
  ningún registro usa ya el valor, este desaparece del catálogo y de los desplegables según
  RF-4.
- **RF-15.** CUANDO termine un renombrado de catálogo, EL SISTEMA debe actualizar las
  tablas, las tarjetas KPI, los contadores, las opciones de los desplegables y el selector
  de ubicaciones agrupadas a partir del inventario vigente, conservando los filtros no
  afectados y ajustando la paginación si la página actual queda fuera de rango. SI un
  filtro activo de Reactivos o Biblioteca apuntaba a la clase renombrada, ENTONCES pasa a
  apuntar a la grafía nueva; SI apuntaba a un valor que ya no existe, ENTONCES se restablece
  al valor sin filtro de su sección y la página vuelve a la 1.
- **RF-16.** SI se intenta renombrar un valor de catálogo sin responsable activo
  seleccionado o con un responsable activo que ya no existe en la tabla compartida,
  ENTONCES EL SISTEMA debe impedir la operación con el comportamiento y el aviso en español
  de RF-29, sin modificar datos; la consulta de «Catálogos» sigue siendo accesible sin
  responsable activo.

### Zonas y ubicaciones

- **RF-17.** EL SISTEMA debe seguir permitiendo el alta de valores nuevos de los ocho
  catálogos —zona, ubicación, categoría de reactivos, categoría de Biblioteca, recipiente,
  peligro específico NFPA 704, unidad de cantidad y unidad de concentración— mediante la
  opción «+ Agregar nuevo…» de los desplegables extensibles de los formularios de creación
  y edición; al guardar el registro, el valor queda disponible como opción del catálogo. El
  alta no depende de la sección «Catálogos» y no se crean valores sin registro que los use.
- **RF-18.** EL SISTEMA debe recalcular el selector único de ubicación física de Reactivos a
  partir de los valores vigentes: las ubicaciones no vacías se agrupan por su zona, las
  zonas canónicas (según la normalización de valor de catálogo de las Definiciones) conservan
  su orden de referencia y
  las demás se ordenan alfabéticamente después; SI una misma clase de ubicación aparece en
  dos o más zonas, ENTONCES se muestra una opción en el grupo de cada zona, cada una
  identifica el par zona-ubicación y al elegirla se restringe la tabla a esa ubicación y esa
  zona activando la correspondiente tarjeta KPI; cuando la clase de ubicación coincide con
  la clase de su zona, la etiqueta de la opción es «<ubicación> (mesón)» únicamente para la
  zona canónica «Mesón 3 central» y «<ubicación> (ubicación)» para cualquier otra zona,
  incluidas las zonas nuevas o renombradas; al renombrar una zona o ubicación el selector se
  recalcula sin valores fantasma.
- **RF-19.** EL SISTEMA debe mostrar en Reactivos las tarjetas KPI de zona generadas
  dinámicamente a partir de las zonas presentes en el inventario vigente: «Total de
  reactivos» más una tarjeta por cada zona presente, con «Estantes», «Nevera» y «Mesón 3
  central» en ese orden mientras existan y las zonas nuevas o renombradas en orden
  alfabético después, cada una con su conteo global y el comportamiento de filtro de las
  RF-11 a RF-13 de la spec 002. Renombrar una zona canónica funciona como con cualquier
  otra zona: SI una zona se renombra, su tarjeta refleja la grafía nueva; SI una zona deja
  de tener registros, deja de estar presente y su tarjeta desaparece; las tarjetas se
  recalculan al terminar cualquier renombrado de catálogo y también tras cualquier escritura
  ordinaria de registros (creación, edición, eliminación, descuento o importación confirmada).
  Esta RF sustituye la definición «Tarjeta KPI», la RF-10 y el caso límite «Zona con conteo
  0» de la spec 002 y modifica sus RF-11 y RF-12.

### Unidades de cantidad y concentración abiertas

- **RF-20.** EL SISTEMA debe ofrecer en el formulario de reactivo los campos de unidad de
  cantidad y de unidad de concentración como desplegables extensibles con las clases
  presentes en el inventario vigente (una opción por clase, con su grafía representativa y
  en orden alfabético) más la opción explícita de ausencia «Sin unidad», que deja el campo
  de unidad ausente, y la opción «+ Agregar nuevo…»; el valor nuevo se valida no vacío tras
  normalizar espacios, se añade como opción y queda seleccionado, y si coincide en identidad
  con un valor presente se selecciona el existente sin duplicarlo. Las listas cerradas
  fijas de unidades dejan de existir en el formulario (modifica las RF-10, RF-12 y RF-20 a
  RF-22 de la spec 004).
- **RF-21.** EL SISTEMA debe validar la unidad de cantidad y la de concentración en el
  servidor antes de escribir: el valor ausente, vacío o formado solo por espacios se guarda
  como unidad ausente; si está presente debe ser texto no vacío tras normalizar espacios y
  se guarda normalizado sin conversión ni redondeo; SI el valor recibido no es texto válido,
  ENTONCES se rechaza con un mensaje en español por campo sin guardar. La unidad de
  concentración cuyo texto normalizado, sin distinguir mayúsculas ni espacios, es «Puro»
  solo se admite sin valor numérico de concentración; SI se envía «Puro» con valor numérico,
  ENTONCES se rechaza con un mensaje en español que indique que «Puro» no admite valor
  numérico.
- **RF-22.** EL SISTEMA no debe convertir valores al renombrar unidades ni al cambiar la
  unidad de un registro: la cantidad, la concentración numérica y el stock mínimo conservan
  su cifra exactamente; el stock mínimo sigue interpretándose en la unidad vigente del
  registro; el descuento de consumo sigue restando en la unidad vigente del registro y nunca
  convierte. Las unidades de cantidad y de concentración son catálogos independientes: una
  operación sobre uno no modifica el otro.
- **RF-23.** EL SISTEMA debe mantener la unidad «Puro» como unidad normal editable del
  catálogo de concentración, sujeta a RF-10 al renombrar hacia «Puro» y a la regla especial
  de RF-21 mientras su texto normalizado sea «Puro»; renombrarla a otro texto deja de
  aplicar la regla especial a los registros renombrados sin alterar sus valores existentes,
  y no existe acción de eliminación de unidades: si ningún reactivo la usa, desaparece del
  catálogo según RF-4.
- **RF-24.** EL SISTEMA debe admitir en la importación de `.xlsx` las unidades como texto de
  catálogo abierto: normaliza espacios, acepta cualquier unidad no vacía sin lista cerrada,
  conserva su grafía y trata la celda vacía o de solo espacios como unidad ausente; la regla
  de «Puro» con valor numérico se mantiene como valor no conforme conservado en observaciones
  según la spec 004, detectando «Puro» por su texto normalizado. La exportación escribe las
  unidades como texto sin cambios y un archivo exportado puede reimportarse conservando sus
  unidades (modifica la RF-33 de la spec 004).
- **RF-25.** EL SISTEMA debe conservar los valores de unidad ya almacenados —como «µL»,
  «mg/mL», «M», «%» o «Puro»— sin migrarlos, renombrarlos ni convertirlos; al abrir los
  formularios aparecen como opciones porque están presentes en el inventario, y las unidades
  que no estén presentes se pueden añadir con «+ Agregar nuevo…». La carga del libro original
  por consola (spec 001) no cambia: conserva sus unidades reconocidas y sus gramáticas.

### Botón «Limpiar filtros» en la barra de filtros

- **RF-26.** EL SISTEMA debe mostrar la acción «Limpiar filtros» integrada en la barra de
  filtros de «Reactivos y Muestras» y de «Biblioteca» únicamente cuando la sección tiene al
  menos un filtro activo según la definición de «Filtro activo» (una búsqueda de solo
  espacios, «Todas las ubicaciones», la tarjeta «Total de reactivos» o «Total de Biblioteca»
  y los interruptores apagados no cuentan como filtro activo; con inventario vacío sin
  filtros no se muestra); mientras no hay ningún filtro activo, la acción no aparece en la
  barra ni ocupa una línea ni espacio reservado. CUANDO el usuario la activa, EL SISTEMA debe
  restablecer esa sección con la misma lógica vigente: en Reactivos, tarjeta «Total de
  reactivos», búsqueda vacía, «Todas las ubicaciones», riesgo alto NFPA apagado, «Solo stock
  bajo» apagado y página 1; en Biblioteca, tarjeta «Total de Biblioteca», búsqueda vacía, sin
  categoría y página 1. El estado sin resultados mantiene su acción «Limpiar filtros» solo
  cuando hay filtros activos que la justifican (si el inventario está vacío sin filtros no se
  ofrece), ambas apariciones ejecutan el mismo restablecimiento y tienen nombres accesibles
  distintos y únicos: la de la barra, «Limpiar filtros de Reactivos» o «Limpiar filtros de
  Biblioteca», y la del estado vacío, «Limpiar filtros del estado vacío de Reactivos» o
  «Limpiar filtros del estado vacío de Biblioteca». La acción no modifica la otra sección, no
  cambia los conteos globales y no escribe en la base de datos ni en la bitácora (amplía la
  RF-25 de la spec 002).

### Renombrar y eliminar responsables

- **RF-27.** EL SISTEMA debe ofrecer en el popover del responsable, junto a cada responsable
  conocido de la lista, las acciones «Renombrar» y «Eliminar», operables con teclado y sin
  interferir con la selección de responsable activo, con nombres accesibles que incluyan el
  nombre del responsable (por ejemplo, «Renombrar responsable <nombre>» y «Eliminar
  responsable <nombre>»). El popover debe presentarse con un ancho mínimo cómodo de 260 px
  y una apertura alineada con el chip y dentro del área visible, sin recortes ni compresión;
  en cada fila de responsable, el nombre es seleccionable a la izquierda y las acciones
  «Renombrar» y «Eliminar» se muestran como iconos discretos o acciones compactas en la
  misma línea a la derecha, no como botones grandes apilados, conservando áreas táctiles de
  al menos 44×44 px en móvil. El alta de un responsable nuevo (campo «Nombre del responsable»
  y botón «Agregar») se dispone apilada o con ancho suficiente para que el placeholder no se
  corte. La consulta del popover sigue disponible sin responsable activo; ejecutar cualquiera
  de las dos acciones exige responsable activo vigente según RF-29 y, si no lo hay o ya no
  existe, se bloquea con el aviso en español de RF-29 sin modificar datos.
- **RF-28.** CUANDO el usuario elige la acción compacta «Renombrar» de un responsable, EL
  SISTEMA debe abrir un diálogo con el nombre actual precargado, un campo para el nombre
  nuevo, y los botones «Guardar» y «Cancelar»; pulsar «Guardar» valida y ejecuta el
  renombrado sin exigir un segundo diálogo de confirmación, y cancelar o cerrar el diálogo
  sin guardar no modifica datos. El nombre nuevo sigue las reglas del alta (normalizado, de 1 a 60 caracteres); SI
  está vacío, supera 60 caracteres o coincide en identidad (sin distinguir mayúsculas ni
  espacios) con otro responsable existente, ENTONCES se rechaza con un mensaje en español
  sin fusionar responsables ni modificar la tabla; SI coincide en identidad con el nombre
  actual, no escribe. Al confirmar un nombre válido, actualiza el nombre en la tabla
  compartida, actualiza la lista del selector y, si el responsable renombrado era el activo
  de la sesión actual, actualiza el activo y el recordado al nombre nuevo. El renombrado
  nunca reescribe entradas de la bitácora: las entradas anteriores conservan el nombre con
  el que se escribieron y su exportación no cambia; el renombrado no genera entrada en la
  bitácora. En otras sesiones abiertas con el nombre anterior aplica RF-29 en su siguiente
  escritura (se limpia el activo y se avisa); al recargar aplica la RF-3 de la spec 004 sin
  error visible. El diálogo atrapa el foco, lo devuelve al control que lo abrió y anuncia
  los errores en español.
- **RF-29.** Antes de cada escritura —crear, editar, descontar o eliminar registros,
  confirmar una importación, renombrar un valor de catálogo y renombrar o eliminar un
  responsable—, EL SISTEMA debe comprobar que el responsable activo sigue existiendo en la
  tabla de responsables (comparación normalizada de espacios y sin distinguir mayúsculas):
  SI no coincide con ningún nombre de la tabla, ENTONCES limpia el responsable activo y el
  recordado, muestra el aviso en español «Selecciona un responsable para realizar cambios.»
  (o mensaje equivalente que pida elegir un responsable válido), no realiza la escritura y
  no genera entrada en la bitácora; SI coincide, la escritura continúa con la grafía vigente
  de la tabla. El alta de un responsable nuevo (RF-2 de la spec 004) queda exceptuada de
  esta comprobación y sigue siendo accesible sin responsable activo. Esta RF amplía la RF-4
  de la spec 004 y se aplica también a renombrar y a eliminar responsables.
- **RF-30.** CUANDO el usuario elige la acción compacta «Eliminar» de un responsable, EL
  SISTEMA debe mostrar un diálogo de confirmación que lo nombre y advierta, si es el
  responsable activo de la sesión actual, que tras eliminarlo las escrituras quedarán
  bloqueadas hasta elegir otro, y si tiene entradas en la bitácora, cuántas entradas
  conservarán su nombre; al confirmar,
  elimina el responsable de la tabla compartida sin modificar ni eliminar entradas de la
  bitácora, y si era el responsable activo de la sesión actual limpia también el recordado y
  bloquea las escrituras según la RF-4 de la spec 004. SI era el último responsable de la
  tabla, la lista queda vacía y el selector conserva la opción «Sin responsable». La
  eliminación de responsables no genera entrada en la bitácora. SI el usuario cancela o
  cierra el diálogo sin confirmar, ENTONCES no cambia nada. El diálogo atrapa el foco, lo
  devuelve al control que lo abrió y anuncia los avisos en español. En otras sesiones
  abiertas con ese responsable aplica RF-29 en su siguiente escritura y al recargar la RF-3
  de la spec 004.

### Alerta de stock (definición explícita, sin cambio)

- **RF-31.** EL SISTEMA debe mantener sin cambios el cálculo de la alerta de stock:
  «Agotado» cuando la cantidad definida es 0; «Stock bajo» cuando la cantidad definida es
  mayor que 0, el stock mínimo está definido y la cantidad es menor o igual que el stock
  mínimo; «Agotado» prevalece sobre «Stock bajo»; un reactivo sin cantidad definida, o con
  cantidad mayor que 0 sin stock mínimo definido, no tiene alerta. El número de envases
  (`nro_envases`) es informativo: no influye en la alerta, no multiplica ni se suma a la
  cantidad, no se modifica con el descuento de consumo y su edición no cambia la alerta.
  Los renombrados de catálogo, las unidades abiertas y el renombrado o eliminación de
  responsables tampoco modifican el cálculo ni convierten valores.

### Integridad, solo lectura y conservación

- **RF-32.** EL SISTEMA debe mantener las interacciones de consulta, navegación, apertura de
  «Catálogos» y apertura del popover de responsable sin efectos de escritura: solo las
  acciones explícitas confirmadas de esta spec modifican datos. El libro original del
  laboratorio nunca se modifica y no se añaden dependencias ni cambios de esquema.

## Requisitos no funcionales

- **RNF-1.** Todo debe funcionar en la Raspberry Pi 4 (ARM64, 2 GB, Debian 13) dentro de la
  red local, sin Docker, sin servicios externos ni conexión a internet y sin añadir
  dependencias nuevas.
- **RNF-2.** Rendimiento medido en la Raspberry Pi 4 de 2 GB o entorno equivalente
  documentado, con build de producción y el inventario de referencia (493 reactivos y 79
  materiales bibliográficos): cada renombrado de catálogo o gestión de responsable se refleja
  en la interfaz en menos de 500 ms; la sección «Catálogos» se muestra en menos de 3
  segundos; las operaciones masivas sobre el inventario de referencia no agotan los 2 GB de
  memoria.
- **RNF-3.** La interfaz debe seguir siendo utilizable de 375 px a 1280 px sin
  desplazamiento horizontal, incluidos la sección «Catálogos» con sus pestañas y filas
  compactas, sus diálogos, el popover de responsable con ancho mínimo de 260 px, apertura
  sin recortes ni compresión y alta sin cortar el placeholder, y el botón «Limpiar filtros»;
  en móvil, las áreas táctiles nuevas miden al menos 44×44 px y las filas compactas se
  adaptan sin salto ni desbordamiento.
- **RNF-4.** La interfaz debe cumplir WCAG AA en modo claro y modo oscuro mediante los
  tokens centralizados del tema: contraste mínimo 4.5:1 en texto normal y 3:1 en componentes
  y bordes; foco visible; operación completa con teclado; nombres accesibles en español y
  únicos en los controles nuevos; las pestañas de «Catálogos» tienen semántica accesible de
  pestaña, estado activo anunciado y señal visual no dependiente solo del color; el estado
  activo del sidebar es homogéneo en todas las secciones y ambos modos; las acciones
  discretas de responsable conservan nombres accesibles y foco visible; errores y avisos
  anunciados; diálogos con foco atrapado y devolución de foco; ninguna acción destructiva se
  comunica solo con color.
- **RNF-5.** Todo el texto visible y accesible —rótulos, botones, mensajes de validación,
  confirmaciones, estados vacíos y etiquetas de bitácora— debe estar en español, sin
  literales técnicos ni trazas.
- **RNF-6.** La lógica nueva debe permanecer separada de la interfaz en funciones puras
  verificables con `uv run pytest`: identidad y clase de equivalencia de valores de catálogo
  por catálogo, grafía representativa y conteo sumado de variantes, detección de valor
  existente para rechazar renombrados, corrección de grafía, bloqueo de renombrado a «Puro»
  con concentración numérica, agrupación de ubicaciones con zonas y etiquetas de
  coincidencia, cálculo de registros afectados, composición del impacto de bitácora de
  catálogo, validación de unidades abiertas y regla de «Puro», comprobación de vigencia del
  responsable activo, criterio de filtro activo, validación de nombres de responsable y
  restablecimiento de filtros. Debe existir al menos una prueba por regla y una matriz de
  trazabilidad RF ↔ prueba; ninguna tarea puede cerrarse con pruebas en rojo.
- **RNF-7.** No debe haber regresión funcional de las specs 001 a 006: `uv run pytest -q`
  debe quedar en verde con las pruebas existentes y las nuevas. Se permite actualizar,
  adaptándolas al nuevo contrato y sin debilitar su cobertura, únicamente las aserciones de
  pruebas existentes que fijaban contratos sustituidos expresamente por esta spec:
  - **Unidades y «Puro»:** en `tests/test_gestion_validacion.py` las que esperan rechazar
    unidades como `litros`, `ML` o `m`; en `tests/test_importacion.py` las que esperan que
    `gal` o una unidad `desconocida` se traten como valor no conforme en observaciones y las
    de detección exacta de «Puro»; y las pruebas de formulario y estado que usan las listas
    fijas de unidades como opciones o validación.
  - **Tarjetas KPI dinámicas y zonas sin registros:** las pruebas que esperan cuatro
    tarjetas fijas o zonas en cero, como `tests/test_estado_recarga.py` (que espera
    `kpis_reactivos[1]` con Estantes=0) y
    `tests/test_filtros.py::test_agregados_reactivos_incluye_zonas_en_cero`.
  - **Zona canónica con tildes significativas y ubicaciones repetidas entre zonas:** las
    pruebas que fijaban la coincidencia de zona canónica con tildes plegadas o una única
    opción por texto de ubicación.
  - **«Limpiar filtros» y estado vacío:** las pruebas de interfaz, estado o filtros que
    fijaban la ausencia del botón en la barra de filtros o su presencia en un estado vacío
    sin filtros activos.
  - **Grafía representativa de catálogos:** las pruebas que fijaban la grafía del primer
    valor encontrado, como
    `tests/test_gestion_catalogos.py::test_opciones_catalogo_preserva_la_grafia_del_primer_valor`.
  - **Bitácora y definiciones de la spec 004:** las pruebas de bitácora, escritura,
    exportación y estado que fijaban la lista cerrada de tipos de registro, los literales de
    tipo de registro o los textos de historial que deban admitir el tipo de registro
    «catálogo».
  - **Trazabilidad:** las matrices que referencian requisitos o pruebas sustituidos, como
    `tests/test_trazabilidad_002.py` y las de la spec 004 afectadas por las definiciones de
    bitácora o los requisitos modificados.
  - **Ajuste visual posterior (pestañas en «Catálogos», popover de responsable y «Limpiar
    filtros» solo con filtros activos):** se autoriza adaptar las pruebas de interfaz
    existentes que fijaban el layout anterior —rejilla de columnas y esqueleto en rejilla,
    alta en fila, panel activo único en el renderizado, visibilidad permanente o estado
    deshabilitado de «Limpiar filtros» en la barra y medidas/estructura del popover— sin
    debilitar su cobertura funcional, como `tests/test_pulido_interfaz.py`,
    `tests/test_catalogo_componentes.py` y `tests/test_perfil_responsable.py`. No se
    modifican ni debilitan las pruebas de negocio (`gestion/*`, `escritura.py`, reglas de
    estado, filtros puros, alertas, catálogos y bitácora).

  Todas esas pruebas se adaptan al nuevo contrato sin debilitar su cobertura. No pueden
  cambiar las pruebas de la carga del Excel original (spec 001), tipos de datos,
  normalización, orden, formatos de presentación, alertas de stock, los filtros no
  modificados ni la normativa y el resto de pruebas de las specs 002, 003, 005 y 006 no
  afectadas por los cambios expresos de esta spec. Los tokens de tema, el aislamiento de
  componentes reutilizables y los formatos de datos se conservan.
- **RNF-8.** Integridad de los datos: todas las escrituras nuevas son transaccionales sobre
  SQLite en modo WAL; SI una operación falla a mitad, ENTONCES la base de datos queda sin
  cambios parciales y la interfaz muestra un mensaje en español. Nunca se convierten
  unidades ni se pierden o duplican registros; las pruebas usan bases temporales y nunca
  modifican la base de datos real ni el `.xlsx` original, cuya huella digital se mantiene
  intacta.
- **RNF-9.** La interfaz nueva se desarrolla con la skill `frontend-design` como guía
  estética y se verifica con Chrome real vía CDP (el MCP `chrome-devtools` no es operativo
  en este entorno, documentado en las specs 002–006) en escritorio y móvil (375 px), en modo
  claro y oscuro, comprobando 0 errores JavaScript en consola y ausencia de desplazamiento
  horizontal en los flujos de catálogos —pestañas, filas compactas y esqueleto coherente—,
  popover de responsable —ancho mínimo de 260 px, alineación sin cortes, acciones compactas
  y alta sin placeholder cortado—, «Limpiar filtros» —visible solo con filtros activos y sin
  línea vacía— y estado activo homogéneo del sidebar en ambos modos; la evidencia se
  documenta con claves `E-CAT-01`, `E-CAT-02`, … y capturas en la carpeta de esta spec,
  declarando con honestidad las limitaciones del entorno.
- **RNF-10.** Sin datos sensibles: el responsable activo sigue siendo un nombre declarativo;
  no se añade autenticación, contraseñas, roles ni tokens, y la bitácora y la base de datos
  no guardan datos sensibles nuevos.

## Casos límite

- **Catálogo con variantes de grafía:** «Nevera» y «nevera» en el mismo campo forman una
  única entrada en «Catálogos» con la grafía más frecuente y el conteo sumado de ambos
  registros; los desplegables y filtros muestran una sola opción con esa grafía
  representativa.
- **Mismo texto en catálogos distintos:** «Nevera» como zona y «Nevera» como ubicación (o
  una categoría igual en Reactivos y en Biblioteca, o «ml» como unidad de cantidad y de
  concentración) son valores independientes; renombrar uno no modifica el otro ni se
  rechaza por «ya existir» en el otro catálogo.
- **Renombrar a un valor vacío o solo con espacios:** se rechaza con mensaje en español; no
  cambia ningún registro ni la bitácora.
- **Renombrar a un valor nuevo que no existe en el mismo catálogo:** todos los registros de
  la clase de origen (con cualquier combinación de mayúsculas y espacios normalizados) pasan
  a la grafía nueva en una sola transacción; el diálogo muestra el catálogo, el valor actual,
  el valor nuevo y el número de registros afectados antes de confirmar; queda una entrada en
  la bitácora.
- **Corrección de grafía (solo mayúsculas o espacios):** renombrar `nevera` → `Nevera` o
  `ml` → `mL` cuando no hay otra clase con esa identidad es un renombrado válido: reasigna
  todos los registros de la clase a la grafía nueva, actualiza la grafía representativa y
  genera entrada de bitácora; no es un no-op silencioso.
- **Renombrar a la grafía representativa idéntica:** escribir exactamente la misma grafía
  normalizada que la representativa (por ejemplo, añadir espacios en los extremos) no
  produce cambio ni entrada en la bitácora.
- **Renombrar a un valor ya existente del mismo catálogo:** se rechaza con un mensaje en
  español que indica que el valor ya existe, sin reasignar los registros a esa clase, sin
  modificar ningún registro ni la bitácora; la comparación normaliza espacios y no distingue
  mayúsculas de minúsculas, y conserva las tildes como distintas.
- **Renombrar un valor de catálogo inexistente por cambio previo de otro equipo:** se rechaza
  con mensaje en español, sin escritura ni bitácora.
- **Diálogo de renombrado cancelado o cerrado:** cancelar, cerrar con Escape o abandonar el
  diálogo sin confirmar no modifica registros, bitácora, responsables ni filtros.
- **Valor de catálogo sin registros que lo usen:** no existe como valor presente en
  «Catálogos» ni en los desplegables; aparecerá de nuevo solo si algún registro lo vuelve a
  usar. No existe botón «Eliminar» de valores de catálogo y ninguna operación vacía campos
  automáticamente.
- **Quitar un valor de catálogo de los registros:** se hace renombrando el valor o editando
  los registros que lo usan (en un campo opcional puede vaciarse mediante la edición normal
  del registro); cuando el último registro deja de usarlo, el valor desaparece del catálogo.
- **Renombrar una unidad a «Puro» con concentración numérica:** si algún registro afectado
  tiene `concentracion_valor` numérico, se rechaza con un mensaje que indica cuántos
  registros lo tienen y que hay que dejar su concentración sin valor antes; no se modifica
  ningún registro ni la bitácora. Aplica a unidades de cantidad y de concentración.
- **Ciclo de «Puro»:** renombrar «Puro» a otro texto, añadir cifras numéricas a la
  concentración por edición normal y renombrar la unidad de vuelta a «Puro» se rechaza con
  la misma comprobación de RF-10 y el mensaje correspondiente.
- **Unidad «Puro»:** es una unidad normal editable del catálogo de concentración; en
  concentración solo se admite sin valor numérico y con valor se rechaza en formulario y
  servidor; «Puro» con otras mayúsculas o espacios se trata como «Puro»; renombrarla a otro
  texto deja de aplicar la regla especial sin alterar valores existentes; no hay acción de
  eliminación: si ningún reactivo la usa, desaparece del catálogo.
- **Unidad con solo espacios en el formulario o la importación:** se guarda como unidad
  ausente (equivale a «Sin unidad»), sin error de validación; el formulario ofrece la opción
  explícita «Sin unidad» para dejar la unidad vacía.
- **Renombrar una unidad de cantidad a un valor nuevo (por ejemplo, de «ml» a «mL» si no
  existe «mL»):** las cantidades y el stock mínimo conservan exactamente su cifra; no se
  convierte nada; el descuento posterior usa la unidad nueva sin convertir. Si existe otra
  clase con esa identidad o el destino normalizado es «Puro» con concentración numérica, se
  rechaza según RF-9 o RF-10.
- **Unidades ya cargadas («µL», «mg/mL», «M», «%», «Puro»):** se conservan sin migración ni
  conversión y aparecen como opciones porque están presentes en los registros; añadir una
  unidad nueva no reescribe las existentes.
- **Importar un archivo exportado con unidades nuevas o existentes:** las unidades se
  reimportan como texto normalizado sin lista cerrada; un archivo exportado puede
  reimportarse conservando sus unidades y valores; la carga del Excel original por consola
  no cambia.
- **Alta de valores nuevos desde formularios:** zona, ubicación, categoría de Reactivos,
  categoría de Biblioteca, recipiente, peligro específico y ambas unidades se añaden con
  «+ Agregar nuevo…»; el valor queda disponible al guardar el registro y no se crea ninguno
  sin registro que lo use.
- **Ubicación con el mismo texto en dos zonas:** aparece como opción en el grupo de cada
  zona; cada opción identifica su par zona-ubicación, al elegirla se filtra por ambos y se
  activa la tarjeta KPI de esa zona; no se duplican opciones dentro de un mismo grupo.
- **Ubicación que coincide con su zona:** «Mesón 3 central» conserva la etiqueta «Mesón 3
  central (mesón)»; en cualquier otra zona, incluidas zonas nuevas o renombradas, la opción
  se etiqueta «<ubicación> (ubicación)»; al renombrar zona o ubicación se recalcula la
  coincidencia sin valores fantasma.
- **Zona con conteo 0:** una zona sin registros no está presente y no genera tarjeta KPI ni
  opción de grupo con ubicaciones; ya no se muestra una tarjeta fija con 0.
- **Zona nueva añadida desde un formulario:** aparece como opción en los desplegables y en
  el agrupado de ubicaciones; si tiene ubicaciones, se agrupan bajo su nombre después de
  las zonas canónicas; su tarjeta KPI se añade con el conteo vigente.
- **Zona canónica renombrada o sin registros:** al renombrarla su tarjeta KPI y el agrupado
  del selector reflejan la grafía vigente; si se queda sin registros tras reasignarlos o
  editarlos, su tarjeta KPI deja de mostrarse y los conteos se recalculan; los registros
  conservan sus datos y la bitácora registra el renombrado.
- **Zona con grafía sin tilde:** una clase «Meson 3 central» sin tilde no coincide en
  identidad con la zona canónica «Mesón 3 central» (la normalización conserva las tildes) y
  se ordena como zona no canónica; si se renombra a «Mesón 3 central» y no existe otra clase
  con esa identidad, pasa a ocupar el orden canónico.
- **Filtro activo sobre el valor renombrado:** tras renombrar, el filtro de zona, ubicación
  o categoría de Biblioteca pasa a apuntar a la grafía nueva; si apuntaba a un valor que ya
  no existe, el filtro se restablece a su valor sin filtro y la página vuelve a 1; los demás
  filtros se conservan y los conteos globales no cambian.
- **Cualquier escritura ordinaria de registros:** crear, editar, eliminar, descontar o
  importar actualiza las tarjetas KPI de zona, la sección «Catálogos» y las opciones de los
  desplegables desde el inventario vigente, no solo los renombrados de catálogo.
- **Fallo de base de datos durante un renombrado de catálogo:** se revierte todo (registros
  y bitácora) y se muestra un mensaje en español; no queda un estado parcial.
- **«Limpiar filtros» sin filtros activos:** la acción no se muestra en la barra de filtros
  ni ocupa una línea o espacio reservado; una búsqueda de solo espacios, «Todas las
  ubicaciones», la tarjeta «Total de reactivos» o «Total de Biblioteca» y los interruptores
  apagados no cuentan como filtro activo; con inventario vacío sin filtros tampoco se muestra
  en la barra y el estado vacío no ofrece la acción.
- **«Limpiar filtros» con filtros activos:** aparece en la barra de filtros con una búsqueda
  con algún carácter no blanco, una tarjeta de zona o categoría distinta de Total, una
  ubicación distinta de «Todas las ubicaciones», riesgo alto NFPA o «Solo stock bajo»; al
  activarlo restablece la sección a Total, sin filtros y página 1, sin alterar la otra
  sección, sin cambiar los conteos globales y sin generar bitácora. En el estado sin
  resultados con filtros activos, la acción del estado vacío y la de la barra ejecutan el
  mismo restablecimiento y tienen nombres accesibles distintos.
- **Sección «Catálogos» con pestañas:** se muestran ocho pestañas en el orden fijo —Zona,
  Ubicación, Categoría de reactivos, Categoría de material bibliográfico, Recipiente, Peligro
  específico, Unidad de cantidad y Unidad de concentración—, con «Zona» activa al entrar y la
  pestaña activa conservada al refrescar; solo se muestra el panel del catálogo activo, con
  filas compactas horizontales (grafía representativa a la izquierda, «N registros» y botón
  discreto «Renombrar» a la derecha); una pestaña sin valores muestra su estado vacío en
  español y no aparece ninguna acción «Eliminar».
- **Esqueleto de «Catálogos»:** la silueta de carga reproduce la barra de pestañas y las
  filas compactas del panel con dimensiones equivalentes a la vista real, sin salto al
  reemplazarse y sin aparentar un catálogo vacío.
- **Fila de valor de catálogo en 375 px:** nombre, conteo y «Renombrar» se mantienen
  legibles sin desplazamiento horizontal y las áreas táctiles miden al menos 44×44 px.
- **Popover de responsable en escritorio y móvil:** ancho mínimo de 260 px, apertura
  alineada con el chip y dentro del área visible sin recortes ni compresión; en 375 px se
  ajusta al ancho disponible sin desbordamiento horizontal.
- **Fila de responsable en el popover:** el nombre es seleccionable a la izquierda y las
  acciones compactas «Renombrar» y «Eliminar» quedan en la misma línea a la derecha, con
  nombres accesibles «Renombrar responsable <nombre>» y «Eliminar responsable <nombre>»; en
  móvil conservan áreas táctiles de 44×44 px; un nombre largo se trunca con elipsis y
  `title` sin empujar las acciones.
- **Alta de responsable en el popover:** el campo «Nombre del responsable» y el botón
  «Agregar» se muestran apilados o con ancho suficiente para que el placeholder se lea
  completo sin cortarse.
- **Estado activo del sidebar:** «Catálogos» activa se ve y anuncia exactamente igual que
  «Reactivos y Muestras», «Biblioteca» e «Historial de Cambios» (mismas señales de borde,
  fondo y color de acento y estado de página actual) en modo claro y en modo oscuro.
- **Renombrar o eliminar responsable sin responsable activo o con activo ya inexistente:**
  se bloquea con el aviso en español de RF-29, sin escribir ni modificar la tabla; el
  popover y la sección «Catálogos» se pueden abrir y consultar.
- **Responsable activo renombrado o eliminado en otra sesión:** la sesión abierta conserva
  el nombre en pantalla hasta su siguiente escritura; en esa escritura RF-29 detecta que no
  existe en la tabla, limpia el responsable activo y el recordado, muestra el aviso en
  español pidiendo un responsable válido y no escribe; al recargar aplica la RF-3 de la spec
  004 sin error visible. No se asume que el nombre anterior se conserve hasta recargar.
- **Renombrar responsable a un nombre existente:** se rechaza con mensaje en español, sin
  fusionar responsables ni modificar la tabla.
- **Diálogo de renombrar responsable:** pulsar «Renombrar» solo abre el diálogo con el
  nombre actual; «Guardar» valida y ejecuta sin un segundo diálogo; cancelar o cerrar sin
  guardar no modifica la tabla; el diálogo atrapa el foco y lo devuelve al control que lo
  abrió.
- **Renombrar el responsable activo:** el nombre de la sesión actual y el recordado pasan al
  nombre nuevo; las entradas antiguas de la bitácora conservan el nombre anterior; no se
  genera entrada nueva en la bitácora.
- **Eliminar el responsable activo:** el activo y el recordado se limpian, las escrituras se
  bloquean según la RF-4 de la spec 004 y el popover muestra «Sin responsable»; las entradas
  de la bitácora conservan el nombre eliminado.
- **Eliminar un responsable con entradas en la bitácora:** el diálogo advierte cuántas
  entradas conservarán su nombre; al confirmar, el responsable sale de la lista pero la
  bitácora y su exportación no cambian.
- **Eliminar el último responsable:** la tabla queda vacía, el selector conserva «Sin
  responsable» y las escrituras se bloquean hasta agregar o elegir uno.
- **Confirmación cancelada de diálogos:** cancelar o cerrar sin confirmar el diálogo de
  renombrado de catálogo, el de renombrar responsable o el de eliminar responsable no
  modifica registros, bitácora, responsables ni filtros.
- **Bitácora de renombrado de catálogo:** cada renombrado con efecto genera una única
  entrada con acción «edición de catálogo», tipo de registro «catálogo», nombre del catálogo
  y valor de origen, impacto con grafía anterior, grafía nueva y número de registros; los
  rechazos y los no-ops no generan entrada; la entrada se muestra y se exporta en español
  legible.
- **Número de envases frente a cantidad:** un reactivo con cantidad 0 y 20 envases muestra
  «Agotado»; uno con cantidad 5, stock mínimo 10 y 1 envase muestra «Stock bajo»; cambiar
  solo el número de envases no crea, quita ni modifica la alerta; descontar consumo modifica
  solo la cantidad, nunca los envases.
- **Error de lectura de la base de datos en «Catálogos»:** se muestra un mensaje en español
  sin traza técnica, con botón «Reintentar», y no se aparenta un catálogo vacío válido.

## Fuera de alcance

- Autenticación, autorización, roles, permisos o contraseñas; el responsable activo sigue
  siendo autoría declarativa.
- Crear tablas o catálogos persistidos independientes de los registros: no se da de alta un
  valor de catálogo que ningún registro use, ni se mantienen valores «vacíos» de catálogo;
  el alta de valores sigue ocurriendo al guardar un registro desde los desplegables
  extensibles.
- Eliminar valores de catálogo desde la interfaz: no existe botón ni operación de
  eliminación de valores de catálogo; solo se renombran o se editan los registros que los
  usan.
- Cambios de esquema, migraciones de datos, conversión de unidades o recálculo de
  cantidades, concentraciones y stock mínimo.
- Editar o eliminar entradas de la bitácora, reescribir nombres históricos de responsable en
  la bitácora o fusionar responsables.
- Editar o eliminar los valores de campos que no son catálogo gestionable (nombre, marca,
  fórmula, etiqueta, observaciones, título, autor, código), cambiar el estado físico
  cerrado, los niveles NFPA 704 0–4 o el estado de préstamo.
- Editar o eliminar las sugerencias base NFPA 704 (OX, W, SA).
- Edición masiva genérica de campos de registros desde la interfaz: queda exceptuado el
  renombrado de valores de catálogo definido en esta spec, que reasigna un campo concreto
  de todos los registros que comparten una clase de valor (se declara la excepción frente al
  «Fuera de alcance» de la spec 004); el resto de la edición masiva sigue fuera de alcance.
- Cambiar el cálculo de alertas de stock para que dependa de `nro_envases` o de otra
  variable; automatizaciones de reposición o notificaciones.
- Modificar la lectura del libro original por consola de la spec 001 ni sus unidades
  reconocidas.
- Búsqueda, filtros o paginación dentro de la sección «Catálogos» más allá de listar los
  catálogos, sus valores presentes, su grafía representativa y su conteo.
- Exportación a PDF, impresión, compartir enlaces, multi-idioma o funcionamiento sin
  conexión tipo aplicación instalable.
- Automatización de pruebas de interfaz que añada dependencias nuevas sin autorización
  explícita.

## Criterios de finalización

1. La sección «Catálogos» es accesible desde la navegación de escritorio y móvil sin exigir
   responsable activo, con su estado activo en el sidebar homogéneo al de las demás secciones
   en modo claro y oscuro; muestra una pestaña por cada uno de los ocho catálogos gestionables
   e independientes en el orden fijo —Zona, Ubicación, Categoría de reactivos, Categoría de
   material bibliográfico, Recipiente, Peligro específico, Unidad de cantidad y Unidad de
   concentración—, con solo el panel de la pestaña activa y filas compactas por clase de
   equivalencia con grafía representativa, conteo sumado de variantes y «Renombrar» discreto a
   la derecha en orden alfabético equivalente al de la spec 002; tiene estados de carga con
   esqueleto de pestañas y filas sin salto, vacío por pestaña y error con «Reintentar», no
   crea tablas ni valores sin registros y no ofrece acción «Eliminar» (RF-1 a RF-6, RF-32).
2. El diálogo de renombrado muestra catálogo, valor actual, valor nuevo y número de
   registros afectados; cancelar o cerrar no cambia nada; confirmar valida el valor vacío,
   rechaza con mensaje en español el destino con identidad de otra clase existente del mismo
   catálogo y reasigna en una sola transacción la clase completa cuando el destino es nuevo
   o es una corrección de grafía por mayúsculas/espacios; renombrar a la grafía
   representativa idéntica no cambia nada; un fallo no deja estado parcial ni bitácora
   inconsistente; sin responsable activo vigente se bloquea según RF-29 (RF-7 a RF-9, RF-11,
   RF-13, RF-16, RF-29).
3. Renombrar una unidad de cantidad o concentración cuyo destino normalizado es «Puro»
   rechaza con mensaje en español si algún registro afectado tiene concentración numérica,
   indicando cuántos registros lo tienen, y el ciclo inverso (renombrar «Puro» a otro
   texto, añadir cifras por edición normal y volver a «Puro») se rechaza igual; «Puro» sigue
   siendo una unidad normal editable (RF-10, RF-23).
4. Cada renombrado de catálogo con efecto —incluidas las correcciones de grafía— genera una
   única entrada de bitácora con fecha, responsable, `tipo_accion` «edición de catálogo»,
   `tipo_registro` «catálogo», `nombre_registro` «<Catálogo>: <valor de origen>» e impacto
   legible con grafía anterior, grafía nueva y número de registros actualizados; los
   rechazos y no-ops no generan entrada; se muestra y exporta en español legible en
   «Historial de Cambios»; las vistas, KPI, selectores y filtros se actualizan sin valores
   fantasma ni páginas fuera de rango tras cualquier renombrado o escritura de registros
   (RF-12, RF-15, RF-6, RF-19).
5. El alta de valores nuevos de los ocho catálogos sigue funcionando desde «+ Agregar
   nuevo…» de los formularios; el selector de ubicaciones agrupadas reagrupa por zona,
   muestra una ubicación presente en varias zonas en cada grupo con opción que identifica
   par zona-ubicación, aplica el orden canónico según identidad de catálogo, conserva
   «Mesón 3 central (mesón)» y etiqueta «<ubicación> (ubicación)» en las demás zonas; las
   tarjetas KPI de zona son dinámicas por zona presente con orden canónico primero, las
   canónicas funcionan como cualquier zona y se recalculan tras cualquier escritura de
   registros, no solo tras renombrar (RF-17 a RF-19).
6. Las unidades de cantidad y de concentración son desplegables extensibles sin listas
   cerradas, con opción «Sin unidad»; el servidor acepta ausente/vacío/solo espacios como
   unidad ausente y valida el texto normalizado; «Puro» solo se admite sin valor numérico y
   su regla especial se aplica al texto normalizado; ninguna operación convierte cantidades,
   concentraciones ni stock mínimo y el descuento resta en la unidad vigente; la importación
   acepta unidades como texto abierto y la exportación las escribe como texto; los datos ya
   cargados («µL», «mg/mL», etc.) se conservan sin migración y la carga por consola de la
   spec 001 no cambia (RF-20 a RF-25).
7. «Limpiar filtros» se muestra en la barra de filtros de Reactivos y de Biblioteca
   únicamente cuando hay un filtro activo según la definición (búsqueda de solo espacios,
   «Todas las ubicaciones», tarjeta Total y todo apagado no cuentan; inventario vacío sin
   filtros no lo muestra) y no ocupa línea ni espacio reservado cuando está oculto;
   restablece la sección con la lógica vigente incluido apagar «Solo stock bajo», no afecta a
   la otra sección, mantiene los conteos globales, no escribe y sus dos apariciones (barra y
   estado vacío con filtros activos) tienen nombres accesibles distintos (RF-26).
8. El popover de responsable tiene ancho mínimo de 260 px, apertura alineada sin recortes ni
   compresión y alta con el campo «Nombre del responsable» y «Agregar» apilados o ensanchados
   sin cortar el placeholder; cada fila muestra el nombre seleccionable a la izquierda y las
   acciones compactas «Renombrar» y «Eliminar» en la misma línea a la derecha con nombres
   accesibles que incluyen el responsable y áreas táctiles de 44×44 px en móvil; renombrar
   abre un diálogo con nombre precargado y «Guardar»/«Cancelar» que valida 1–60 caracteres,
   rechaza duplicados y actualiza activo y recordado sin reescribir la bitácora; eliminar
   muestra confirmación con avisos si es el activo o tiene entradas, conserva la bitácora,
   deja «Sin responsable» si era el último y no genera entrada; otros equipos aplican RF-29
   en su siguiente escritura y la RF-3 de la spec 004 al recargar (RF-27, RF-28, RF-30).
9. Antes de cualquier escritura (registros, descuento, importación confirmada, renombrado de
   catálogo y renombrado o eliminación de responsable), el sistema comprueba que el
   responsable activo siga existiendo en la tabla; si no existe lo limpia, muestra el aviso
   en español y no escribe ni genera bitácora; el alta de responsable nuevo queda exceptuada
   (RF-29).
10. La alerta de stock sigue dependiendo solo de cantidad frente a stock mínimo, con
    «Agotado» prevaleciente, y `nro_envases` no influye ni multiplica la cantidad ni cambia
    con el descuento (RF-31).
11. La consulta y la navegación no escriben; las escrituras nuevas son transaccionales sobre
    SQLite en modo WAL; no se añaden dependencias, el esquema no cambia y el libro original
    conserva su huella digital; `uv run pytest -q` está en verde con las 1029 pruebas
    existentes —actualizando solo, sin debilitar su cobertura, las aserciones de los
    contratos sustituidos por esta spec detalladas en RNF-7: unidades y «Puro», tarjetas
    KPI dinámicas y zonas sin registros (`tests/test_estado_recarga.py`,
    `tests/test_filtros.py::test_agregados_reactivos_incluye_zonas_en_cero`), zona canónica
    con tildes significativas, ubicaciones repetidas entre zonas, «Limpiar filtros» y estado
    vacío, grafía representativa de catálogos
    (`tests/test_gestion_catalogos.py::test_opciones_catalogo_preserva_la_grafia_del_primer_valor`),
    bitácora y definiciones de la spec 004 con el tipo de registro «catálogo» y matrices de
    trazabilidad de la 002 (`tests/test_trazabilidad_002.py`) y de la 004 afectadas, y las
    adaptaciones visuales de interfaz autorizadas en RNF-7 (rejilla/esqueleto en rejilla,
    alta en fila, visibilidad permanente de «Limpiar filtros» y medidas/estructura del
    popover, sin tocar pruebas de negocio)— más las nuevas, con al menos una prueba por regla
    y matriz de trazabilidad RF ↔ prueba; el resto de pruebas de la spec 001, formatos,
    alertas, orden, filtros no modificados y normativa permanecen intactas (RF-32, RNF-6 a
    RNF-8).
12. La interfaz cumple en 375 px y escritorio, modo claro y oscuro: sin desplazamiento
    horizontal, WCAG AA, teclado, foco atrapado y devuelto en diálogos, áreas táctiles y
    nombres accesibles únicos, texto en español, pestañas de catálogos con filas compactas y
    esqueleto coherente, popover de responsable con ancho mínimo de 260 px, apertura sin
    recortes, acciones compactas y alta sin placeholder cortado, «Limpiar filtros» oculto sin
    filtros activos y sin línea vacía, y estado activo homogéneo del sidebar en claro y
    oscuro; validación con Chrome real vía CDP documentada con claves `E-CAT-*` y capturas;
    la skill `frontend-design` se aplicó como guía y las limitaciones del entorno están
    declaradas (RNF-1 a RNF-5, RNF-9, RNF-10).

## Dudas abiertas

Ninguna.

## Cambios sobre la versión aprobada

**Ajuste visual posterior a la implementación (aprobado por el usuario).** Corrige
únicamente la presentación visual detectada en las capturas, sin cambiar la lógica de
negocio, el esquema, las dependencias ni los datos:

- **RF-1:** el estado activo de «Catálogos» en el sidebar se homogeneiza con el de las demás
  secciones (mismos tokens y señales visuales y accesibles, también en modo oscuro).
- **RF-2, RF-5, RF-7 y definición «Pestaña de catálogo»:** «Catálogos» pasa de una rejilla
  de paneles simultáneos a una pestaña por cada uno de los ocho catálogos en el orden fijo
  (Zona, Ubicación, Categoría de reactivos, Categoría de material bibliográfico, Recipiente,
  Peligro específico, Unidad de cantidad y Unidad de concentración), con solo el panel
  activo visible y filas compactas horizontales (grafía representativa | N registros |
  «Renombrar» discreto a la derecha); el esqueleto de carga reproduce pestañas y filas
  compactas sin salto; se conserva el acceso a los ocho catálogos.
- **RF-26 y casos límite:** «Limpiar filtros» en la barra se muestra únicamente cuando hay
  al menos un filtro activo y no ocupa línea ni espacio reservado cuando no lo hay; el estado
  vacío conserva su acción con nombre accesible propio cuando hay filtros activos.
- **RF-27, RF-28 y RF-30:** el popover de responsable tiene ancho mínimo de 260 px y apertura
  alineada sin recortes ni compresión; cada fila deja el nombre seleccionable a la izquierda y
  las acciones compactas/de icono «Renombrar» y «Eliminar» en la misma línea a la derecha
  (nombres accesibles únicos que incluyen el responsable y áreas táctiles de 44×44 px en
  móvil); el alta (campo «Nombre del responsable» + «Agregar») se apila o ensancha para no
  cortar el placeholder.
- **RNF-3, RNF-4, RNF-7, RNF-9 y criterios 1, 7, 8, 11 y 12:** se actualizan los requisitos de
  respuesta móvil, accesibilidad y validación CDP para cubrir pestañas, filas compactas,
  esqueleto con pestañas, popover, visibilidad condicionada de «Limpiar filtros» y estado
  activo del sidebar en claro y oscuro. Este ajuste visual prevalece sobre los detalles de
  presentación de 005/006 que fijaban otra disposición del popover o de los filtros; no se
  modifica ninguna lógica de negocio.
- **Pruebas:** se autoriza adaptar las pruebas de interfaz que fijaban el layout anterior
  (rejilla de columnas y esqueleto en rejilla, alta en fila, panel activo único en el
  renderizado, visibilidad permanente o deshabilitada de «Limpiar filtros» y medidas del
  popover) sin debilitar cobertura; las pruebas de negocio (`gestion/*`, `escritura.py`,
  reglas de estado, filtros puros, alertas, catálogos y bitácora) no se modifican.
