# Spec 005 — Pulido visual de la interfaz

Estado: implementada

## Contexto y objetivo

Las specs 002, 003 y 004 dejaron al Laboratorio de Biofísica (IBE - UCV) con una interfaz
completa y funcional en la red local: consulta con filtros y tarjetas KPI, modo claro y
oscuro, gestión con responsable activo, bitácora, alertas de stock e
importación/exportación `.xlsx`, con 836 pruebas en verde. La aplicación funciona, pero su
acabado visual acumula deudas de pulido: superficies planas y poco diferenciadas, más de
un botón relleno de acento por vista, diálogos que se abren apilados sobre la ficha de
detalle, subtítulos que repiten lo evidente, cuatro cuadros NFPA grises en reactivos sin
ningún dato de riesgo, textos cortados en el alta de responsable del panel lateral y una
placa clara tras los logos en modo oscuro que se percibe como parche.

El objetivo de esta spec es **una pasada de pulido visual sobre las pantallas actuales**,
guiada por las skills `frontend-design` y `deslop-ui`, que mejore jerarquía, densidad,
copy y consistencia **sin cambiar la lógica de negocio, el esquema ni los datos**: nada de
escrituras nuevas, ni cambios en importación/exportación, gramáticas o formatos de datos
aprobados. Es una spec de acabados sobre lo construido, no de funcionalidad nueva.

Tres condiciones rigen toda la spec:

1. **Precedencia declarada:** cuando un requisito de esta spec entre en tensión con un
   detalle visual de las specs 002–004, **prevalece esta spec**. Los detalles visuales que
   005 modifica expresamente son: la presentación del indicador NFPA cuando no hay ningún
   dato y su descripción accesible en ese caso (el «—» limpio con nombre accesible
   «NFPA 704 sin datos» reemplaza a los cuatro cuadros grises y a la descripción de
   cuatro campos de las specs 002 y 003), la organización de la ficha de detalle en
   secciones con ocultación de las secciones sin ningún dato (frente al
   orden plano de bloques y a la exigencia de la spec 002 de mostrar siempre todos los
   bloques con «Sin dato»), el recorte por elipsis en celdas (frente al ajuste por
   envoltura), la eliminación del borde izquierdo de acento de las entradas del
   historial, el formato de «Historial de Cambios», que pasa de lista de entradas a
   tabla compacta con cabeceras (frente a la lista de entradas de la spec 004), el
   literal de valores ausentes en «Historial de Cambios», que pasa de
   «Sin dato» a «—» (frente al «Sin dato» con que la spec 004 presentaba los campos
   ausentes de esa vista), el
   reparto de botones primarios (un primario por vista y, a la vez, un
   primario por diálogo abierto), el rango de paginación con la redacción única
   «Mostrando X–Y de N» (que sustituye al «Mostrando X–Y de Z» de la spec 002) y el
   tratamiento integrado de los logos en modo oscuro
   (frente a la placa de fondo de la spec 003). Dos declaraciones complementarias: el
   conjunto de tokens de la spec 003 es centralizado y ampliable (precedente de la
   spec 004 con los tokens `alerta_*`), de modo que esta spec puede añadir tokens de
   superficie por el mismo mecanismo con sus pares de contraste AA definidos (RNF-2); y
   los textos institucionales de marca con «·» —el subtítulo «IBE · Facultad de
   Ciencias · UCV» y la descripción del panel lateral de móvil— quedan exentos de la
   regla de separadores y se mantienen tal cual, sin tocar la configuración de marca.
   El resto de los requisitos de 002–004 se conserva sin regresión.
2. **Reglas del proyecto priorizadas:** las cuatro tarjetas KPI de Reactivos se
   **mantienen** como filtros clicables activos; la regla de deslop-ui de eliminar
   tarjetas KPI **no aplica**. Los formatos de datos aprobados en la spec 002 (stock y
   zona/ubicación unidos con «·») se conservan: son formatos de datos, no copy
   decorativo.
3. **Sin degradación de lo existente:** pruebas en verde (836 o más, adaptando
   aserciones de interfaz sin debilitar la cobertura), contraste AA en ambos modos vía
   tokens, accesibilidad intacta y validación con Chrome real vía CDP (el MCP
   `chrome-devtools` no es operativo en este entorno, documentado en las specs 002–004 y
   en la memoria del proyecto).

### Cambio 1 (2026-12-31): correcciones de layout post-validación

Tras la validación con aprobado, el usuario detectó en las capturas cuatro problemas
puntuales de layout y se tramitan como enmienda a esta misma spec: (1) la tabla
principal comprimía Fórmula, Zona y ubicación, Stock y NFPA 704 porque Nombre ocupaba
casi todo el ancho — se fijan proporciones y anchos mínimos (RF-5); (2) el botón
primario pasa a mostrar el icono `plus` junto al texto «Nuevo» y desaparece el «+»
textual redundante (RF-2, RF-3); (3) los interruptores «Riesgo alto NFPA 704» y «Solo
stock bajo» quedan en un contenedor horizontal compacto con separación fija y reducida
(RF-16); (4) «Historial de Cambios» pasa de lista apilada a tabla compacta con columnas
Fecha (y hora), Responsable, Acción, Registro e Impacto (RF-5, RF-18, RF-19, RF-20).
Todo lo demás de esta spec se conserva.

## Usuarios

- **Personal del laboratorio.** Docentes, investigadores, estudiantes y técnicos que
  consultan y mantienen el inventario desde escritorio o móvil. Quiere leer la interfaz
  de un vistazo, sin ruido, y que las ventanas no se le apilen.
- **Responsable del inventario.** Miembro del personal que vigila stock, alertas y
  bitácora. Quiere números alineados, rangos de paginación exactos y avisos solo cuando
  importan.
- **Administrador del laboratorio.** Mantiene el despliegue y la identidad
  institucional; necesita que el pulido no toque datos, red ni logos más allá de lo
  aquí especificado.
- **Desarrollador de Farmacia (USM) (usuario indirecto).** Reutiliza los componentes
  aislados; el pulido debe conservar su disciplina de tokens y aislamiento.

## Historias de usuario

- HU-1. Como personal del laboratorio, quiero una jerarquía visual clara —superficies en
  niveles, un solo botón destacado por vista y cabeceras sobrias— para localizar lo que
  busco sin esfuerzo.
- HU-2. Como personal del laboratorio, quiero distinguir sin confusión qué filtro de
  tarjeta KPI está activo, para saber siempre qué estoy viendo.
- HU-3. Como personal del laboratorio, quiero abrir acciones desde el detalle sin que se
  apilen ventanas, para no perderme entre diálogos.
- HU-4. Como personal del laboratorio, quiero leer la ficha organizada en secciones
  limpias y sin subtítulos obvios, para encontrar cada dato donde lo espero.
- HU-5. Como personal del laboratorio, quiero ver los cuatro cuadros NFPA solo cuando el
  reactivo tenga datos de riesgo, para que el aviso signifique algo.
- HU-6. Como responsable del inventario, quiero números tabulares y el rango exacto de
  registros visibles junto a la paginación, para contar y paginar con confianza.
- HU-7. Como personal del laboratorio, quiero usar la interfaz en el teléfono de 375 px
  sin textos cortados ni controles amontonados, para consultar desde el laboratorio.
- HU-8. Como administrador y como desarrollador de Farmacia, quiero que el pulido se
  aplique con los mismos patrones a todas las vistas hermanas y con la paleta de tokens
  existente, para mantener y reutilizar la interfaz sin sorpresas.

## Definiciones

- **Nivel de superficie:** cada uno de los tres estratos visuales de la interfaz:
  (1) fondo general de la página; (2) superficies de contenido ligeramente elevadas
  sobre el fondo (barra lateral, panel lateral de móvil, contenedor de la tabla y
  paneles de diálogo); (3) tarjetas KPI y controles destacados, delimitados por un borde
  fino. Los portales (diálogos, desplegables) heredan los niveles de superficie con los
  tokens del tema activo.
- **Botón primario:** botón relleno, único por vista y, mientras hay un diálogo abierto,
  único también dentro de ese diálogo (la acción principal de su paso activo, según
  RF-2); usa el color de acento, salvo la confirmación destructiva de eliminación, que
  usa el tratamiento de peligro (RF-11). **Botón secundario:** botón con borde neutro y
  fondo de superficie. **Botón neutro:** botón de bajo énfasis (bordes y texto con
  tokens neutros), usado por acciones destructivas antes de su confirmación.
- **Vista:** cada una de las tres pantallas principales: «Reactivos y Muestras»,
  «Biblioteca» e «Historial de Cambios». A efectos del botón primario, un diálogo
  abierto tiene su propia acción primaria, independiente del primario de la vista que
  queda detrás (RF-2); ningún botón de la barra lateral ni del panel lateral de móvil
  compite con el primario de la vista: ninguno es primario (RF-2).
- **Diálogos anidados:** dos o más ventanas modales visibles y superpuestas al mismo
  tiempo. Prohibidos en esta spec.
- **Reactivo sin datos NFPA:** reactivo cuyos cuatro campos NFPA 704 (salud,
  inflamabilidad, reactividad y peligro específico) están ausentes o vacíos.
- **Cifras tabulares:** dígitos presentados con `font-variant-numeric: tabular-nums`
  para que columnas y contadores alineen verticalmente.
- **Patrón único de skeleton:** un solo diseño de marcador de posición de carga, con
  bloques que reflejan la estructura final de la vista, reutilizado por todas las vistas
  y en ambos modos.
- **Pista estática de fila clicable:** señal visible sin pasar el puntero que indica
  que la fila abre el detalle (además del cursor y del resaltado al pasar el puntero).
  Su forma concreta se fija en el plan.
- **Copy esencial:** texto visible que el usuario necesita para actuar: una etiqueta por
  campo, botones que nombran su acción de forma directa y textos adicionales solo para
  errores o avisos operativos.
- **Precedencia de spec:** propiedad de esta spec de prevalecer sobre detalles visuales
  de 002–004 en los puntos enumerados en el Contexto.

## Requisitos funcionales

### Jerarquía visual y acabados

- **RF-1.** EL SISTEMA debe componer sus superficies en tres niveles claramente
  distinguibles, en modo claro y en modo oscuro: fondo general de la página, superficies
  de contenido ligeramente elevadas (barra lateral, panel lateral de móvil, contenedor
  de la tabla y paneles de diálogo) y tarjetas KPI delimitadas por un borde fino. Los
  niveles se definen con la paleta centralizada de tokens del tema, que puede ampliarse
  con tokens nuevos provistos de valores para ambos modos y contraste AA, y deben
  lograrse sin sombras pronunciadas ni degradados.
- **RF-2.** EL SISTEMA debe mostrar un único botón con estilo primario relleno por
  vista y, a la vez, un único botón primario por diálogo abierto. En cada vista, el
  primario es «Nuevo» —icono `plus` junto al texto «Nuevo», sin el «+» textual
  redundante (Cambio 1)— en «Reactivos y Muestras» y en «Biblioteca»; «Historial de
  Cambios» no muestra ningún botón primario. «Importar .xlsx» y «Exportar .xlsx» se
  muestran como botones secundarios con borde neutro en las vistas que los ofrecen; el
  botón «Agregar» del alta de responsable usa también la variante secundaria con borde
  neutro, a ancho completo (RF-15); y las demás acciones de las vistas —«Limpiar
  filtros» y «Reintentar»— usan variantes secundarias o neutras, nunca primarias.
  Ningún botón de la barra lateral ni del panel lateral de móvil es primario. MIENTRAS
  un diálogo está abierto, su única acción primaria rellena es la del paso activo:
  «Guardar» en los formularios de creación y edición, «Aplicar» en el descuento de
  consumo, «Eliminar» —con el tratamiento de peligro de RF-11— en el diálogo de
  confirmación de eliminación, y en la importación «Validar archivo» durante la
  selección del archivo, «Confirmar importación» en el resumen previo y «Elegir otro
  archivo» tras un error de validación; la ficha de detalle no lleva botón primario y
  sus acciones («Descontar consumo», «Editar», «Eliminar») usan variantes secundarias o
  neutras.
- **RF-3.** EL SISTEMA debe acompañar con un icono sutil, alineado con su significado,
  los botones «Nuevo», «Importar .xlsx» y «Exportar .xlsx», las cuatro tarjetas KPI
  de Reactivos («Total de reactivos», «Estantes», «Nevera» y «Mesón 3 central») y la
  tarjeta «Total de Biblioteca». Los iconos son decorativos (ocultos para lectores de
  pantalla), provienen del conjunto de iconos ya incluido en el stack del proyecto —sin
  añadir dependencias nuevas— y mantienen un tamaño y tono discretos; ninguna otra
  tarjeta añade iconos (las tarjetas de categoría de «Biblioteca» no llevan) y cada
  fila conserva un estilo coherente entre sus tarjetas.
- **RF-4.** MIENTRAS una tarjeta KPI está activa, EL SISTEMA debe resaltarla con al
  menos dos señales visuales —relleno suave del acento y borde fino completo, o un
  tratamiento equivalente— manteniendo su estado accesible; la marca de activa nunca es
  una barra lateral de color ni un cambio de peso tipográfico, y la condición no depende
  solo del color. Las cuatro tarjetas KPI de Reactivos se conservan como filtros
  clicables activos (regla del proyecto priorizada; la regla de deslop-ui de eliminar
  tarjetas KPI no aplica).
- **RF-5.** EL SISTEMA debe estilizar las cabeceras de las tablas con jerarquía clara
  sobre los datos (tamaño y peso menores, color secundario, alineación con su columna,
  tokens del tema activo y sin mayúsculas sostenidas); debe ajustar el ancho de las
  columnas a su contenido asignando el espacio sobrante a la columna principal (Nombre
  o Título) y garantizar que en escritorio ninguna columna de contenido se comprima por
  debajo de su contenido razonable: en «Reactivos y Muestras», las proporciones
  orientativas son Nombre ~32 %, Fórmula ~14 %, Zona y ubicación ~26 %, Stock ~12 %,
  NFPA 704 ~12 % y chevron ~4 % (en «Biblioteca», una distribución análoga con su
  columna principal y el estado de préstamo), de modo que encabezados, celdas y el
  indicador NFPA 704 se muestren completos sin aplastarse ni recortarse (Cambio 1); en
  móvil (375 px), la tabla mantiene el scroll horizontal controlado dentro de su panel.
  Debe mostrar en una sola línea, con recorte por elipsis y sin envolver
  dentro de la celda, los valores de estas columnas y campos, por vista: en
  «Reactivos y Muestras», nombre (con su etiqueta secundaria), fórmula, zona y
  ubicación, y stock; en «Biblioteca», título, autor, categoría, código y estado de
  préstamo; en «Historial de Cambios», fecha (y hora), responsable, acción, registro e
  impacto. El valor completo queda siempre disponible de forma accesible: en la ficha
  de detalle (Reactivos y Biblioteca) y en el nombre accesible de la fila o de la
  entrada del historial.
- **RF-6.** EL SISTEMA debe hacer clicable la fila completa de las tablas de Reactivos y
  Biblioteca: cursor de puntero y resaltado suave de toda la fila al pasar el puntero,
  una pista estática visible sin pasar el puntero de que la fila abre el detalle, y
  activación por teclado (Enter y Espacio) sin desplazamiento de la página, conservando
  el foco visible.

### Aplicación de deslop-ui sobre las pantallas actuales

- **RF-7.** EL SISTEMA no debe mostrar en ningún momento dos diálogos modales
  superpuestos, en ningún flujo de la aplicación. En concreto: al elegir «Descontar
  consumo» o «Editar» desde la ficha de detalle, la acción reemplaza el contenido
  dentro del mismo diálogo de detalle (la misma raíz modal, sin abrir un segundo
  diálogo), el título accesible del diálogo pasa a ser «Editar reactivo» o «Editar
  material» en la edición y «Descontar consumo» en el descuento —no se mantiene el
  título de la ficha—, y el foco se sitúa en el primer control del contenido que
  entra: el primer campo del formulario o el campo de cantidad del descuento; al
  elegir «Eliminar», el detalle se cierra antes de abrir el diálogo de confirmación de
  eliminación (raíz modal distinta, exigida por el componente de diálogo de alerta de
  la spec 004); y la importación es un diálogo propio que nunca se abre desde la
  ficha de detalle. Al cancelar la acción, el flujo vuelve a un estado coherente sin
  diálogos huérfanos, con el foco gestionado y sin pérdida de sección, filtros ni
  página: en «Descontar consumo» y «Editar», el diálogo recupera el contenido de la
  ficha con su título accesible original y el foco vuelve a un elemento coherente de
  ella (por ejemplo, su encabezado o el botón que abrió la acción); en «Eliminar», se
  vuelve a la tabla. Y tras confirmar con éxito una edición («Guardar») o un descuento
  («Aplicar») iniciados desde la ficha, EL SISTEMA debe cerrar el diálogo por completo
  y volver a la tabla —mismo criterio que la creación en la spec 004 y coherente con
  el cierre de la ficha tras la eliminación de esa misma spec—, sin recuperar la
  ficha dentro del diálogo.
- **RF-8.** EL SISTEMA debe organizar la ficha de detalle de un reactivo en cuatro
  secciones con rótulos en español, en este orden: «Identificación» (nombre, fórmula,
  etiqueta, marca, estado físico y categoría), «Stock y ubicación» (zona, ubicación,
  cantidad, unidad, concentración, recipiente, número de envases, stock mínimo y la
  etiqueta de alerta si existe), «Seguridad NFPA 704» (salud, inflamabilidad,
  reactividad y peligro específico) y «Observaciones». Todos los datos normalizados
  presentes se muestran en su sección —ningún dato presente se oculta— y los campos
  ausentes dentro de una sección con datos se muestran como «Sin dato». La ficha de un
  material bibliográfico agrupa sus campos en la sección «Identificación» y no muestra
  las secciones que no aplican. La sección «Identificación» se muestra siempre; las
  secciones «Stock y ubicación», «Seguridad NFPA 704» y «Observaciones» se ocultan
  cuando el registro no tiene ningún dato presente en ellas. Esta organización prevalece
  sobre el orden plano de bloques de la spec 002 y sobre su exigencia de mostrar siempre
  todos los bloques con «Sin dato»: no se muestra ninguna sección vacía y no se oculta
  ningún dato presente. Esta reorganización se resuelve en la capa de presentación: la
  función pura de consulta sigue siendo la fuente de datos de la ficha y puede
  ampliarse o complementarse con una agrupación pura por secciones, sin cambiar consultas,
  filtros ni datos; a efectos de RNF-6, reformar esta organización no cuenta como cambio
  de lógica de negocio.
- **RF-9.** EL SISTEMA debe limitar el texto visible al que el usuario necesita para
  actuar: los diálogos no muestran descripciones ni subtítulos que solo repitan el
  título o el tipo de registro; el selector de responsable no muestra el texto duplicado
  del nombre bajo el control (el estado queda expuesto por el propio selector con su
  etiqueta); cada campo muestra una sola etiqueta y solo los errores añaden texto
  adicional bajo el campo; los botones nombran su acción de forma directa y concreta,
  sin rótulos genéricos como «OK» o «Aceptar» (las acciones confirmatorias de los
  diálogos son las fijadas en RF-2); y la interfaz no muestra esloganes, numeración
  decorativa, mayúsculas sostenidas ni palabras unidas con separadores en rótulos y
  títulos, con dos exenciones decididas por el usuario: los formatos de datos aprobados
  en las specs anteriores (como el «·» del stock y de zona/ubicación) y los textos
  institucionales de marca (el subtítulo de la barra lateral y la descripción del panel
  lateral de móvil, como «IBE · Facultad de Ciencias · UCV», y los textos alternativos
  de los logos), que se mantienen tal cual.
- **RF-10.** SI un reactivo no tiene ningún dato NFPA 704 (sus cuatro campos ausentes o
  vacíos), ENTONCES EL SISTEMA debe mostrar en su lugar, en la columna de la tabla, un
  único «—» limpio con el estilo de valor ausente y el nombre accesible «NFPA 704 sin
  datos», que en ese caso reemplaza la descripción accesible de cuatro campos de las
  specs 002 y 003; la ficha de detalle oculta en ese caso su sección «Seguridad NFPA
  704» (RF-8); en cualquier otro caso debe mostrar el indicador de cuatro cuadros con
  sus colores estándar, los cuadros sin dato en gris neutro y la descripción accesible
  que nombra los cuatro campos, como está especificado. Este requisito prevalece sobre
  la presentación de cuatro cuadros grises y, en el caso sin datos, sobre la
  descripción accesible de cuatro campos de las specs 002 y 003. Las etiquetas de texto
  tipo insignia se reservan para las excepciones reales «Stock bajo» y «Agotado» y no
  se añaden nuevas para metadatos normales.
- **RF-11.** MIENTRAS el usuario no ha confirmado una eliminación, EL SISTEMA debe
  presentar la acción «Eliminar» de la ficha de detalle con estilo neutro, igual que
  las demás acciones de la ficha, sin color de peligro; el tratamiento de peligro (rojo)
  aparece solo en el botón de confirmación final del diálogo de eliminación.
- **RF-12.** EL SISTEMA no debe provocar desplazamientos de contenido (layout shift): el
  espacio de carga, hover, foco y estados activos se reserva de antemano; ningún texto
  o control cambia de peso tipográfico al seleccionarse o activarse; el hover y el foco
  no desplazan ni cambian el tamaño de los elementos; y los controles hermanos de un
  mismo grupo comparten tamaño y alineación.

### Números tabulares y paginación clara

- **RF-13.** EL SISTEMA debe presentar con cifras tabulares
  (`font-variant-numeric: tabular-nums`) los números de la columna Stock, los contadores
  de las tarjetas KPI, las fechas, horas y contadores de la vista «Historial de
  Cambios» y el rango de registros de la paginación; la tipografía monoespaciada queda
  reservada a la fórmula química y al indicador NFPA 704 (sus cuatro cuadros mantienen
  los dígitos monoespaciados, excepción decidida por el usuario) y no se aplica a
  contadores, etiquetas ni rótulos.
- **RF-14.** CUANDO la vista muestra resultados paginados («Reactivos y Muestras»,
  «Biblioteca» e «Historial de Cambios»), EL SISTEMA debe mostrar junto a los controles
  de paginación el rango exacto de registros visibles según los filtros activos, con un
  único formato de texto en las tres vistas: «Mostrando X–Y de N» (por ejemplo,
  «Mostrando 1–25 de 198»), redacción que sustituye al «Mostrando X–Y de Z» de la spec
  002; las aserciones de pruebas que comprueban ese texto se adaptan sin debilitar la
  cobertura (RNF-7). SI no hay resultados, ENTONCES muestra «0 resultados» y los
  controles de página quedan deshabilitados, sin rango.

### Correcciones puntuales de layout

- **RF-15.** EL SISTEMA debe presentar el alta de responsable con el campo de nombre
  apilado arriba y el botón «Agregar» a ancho completo debajo, con la variante
  secundaria de borde neutro (RF-2), tanto en la barra lateral de escritorio como en el
  panel lateral de móvil, de modo que el texto de ayuda del campo se vea completo sin
  cortes en ambos anchos.
- **RF-16.** EL SISTEMA debe agrupar los interruptores «Riesgo alto NFPA 704» y «Solo
  stock bajo» en un contenedor horizontal compacto, junto al selector de ubicación, con
  separación (gap) fija y reducida entre ambos (misma fila, sin estiramientos que los
  separen), del mismo tamaño y alineados entre sí (Cambio 1); MIENTRAS el ancho de
  ventana es de 375 px, EL SISTEMA debe reorganizar el grupo sin desplazamiento
  horizontal y conservando áreas táctiles de al menos 44×44 px.
- **RF-17.** EL SISTEMA debe integrar los logos institucionales en la cabecera de forma
  limpia en modo claro y en modo oscuro, sin ningún parche ni placa de fondo: la
  integración se logra únicamente con tratamiento CSS sobre los assets actuales
  —tamaño, recorte y contenedor transparente—, con espaciado y radios coherentes con
  la interfaz, de modo que la cabecera permanezca legible y coherente en ambos modos,
  y es la misma en la barra lateral, la barra superior de móvil y el panel lateral de
  móvil. No se añaden variantes de los logos ni se modifican sus archivos ni su
  configuración de marca. Al retirarse la placa, se retira o ajusta la regla de estilo
  que hoy colorea en modo oscuro el texto de respaldo de los logos dentro de la placa
  (`html.dark .placa-logos [data-marca-fallback]`, que aplica el color
  `fondo_pagina`), de modo que el texto de respaldo de un logo ausente o fallido
  siga siendo legible con contraste AA en ambos modos; el token `placa_logos_fondo`
  se retira del conjunto de tokens (RNF-2, RNF-7).

### Carga sin saltos y consistencia

- **RF-18.** MIENTRAS una vista está cargando («Reactivos y Muestras», «Biblioteca» o
  «Historial de Cambios»), EL SISTEMA debe mostrar un único patrón de esqueleto
  (skeleton) que refleja la estructura final de la vista —fila de tarjetas KPI, filtros
  y área de tabla, o tabla compacta de la bitácora— ocupando el lugar del contenido,
  con un anuncio accesible en español del estado de carga; durante la carga, el contenido real
  de la vista —incluida la fila de tarjetas KPI— queda oculto y solo se muestra el
  esqueleto: nunca se ven ambos a la vez; el patrón es el mismo en las tres
  vistas y en ambos modos, y al terminar la carga no se produce desplazamiento del
  contenido.
- **RF-19.** EL SISTEMA debe aplicar los mismos patrones a las vistas hermanas:
  botones, estados vacíos, paginación, esqueleto de carga y tratamiento de valores
  ausentes son idénticos en estructura entre «Reactivos y
  Muestras», «Biblioteca» e «Historial de Cambios»: el literal de valores ausentes es
  «—» en las tres vistas —el historial pasa de «Sin dato» a «—», prevaleciendo sobre
  la spec 004—, y «Sin dato» queda reservado a los campos sueltos ausentes dentro de
  las secciones visibles de la ficha de detalle (RF-8); «Historial de Cambios» se
  presenta como tabla compacta con columnas Fecha (y hora), Responsable, Acción,
  Registro e Impacto —sin apilar los cinco campos en un bloque alto— con cabeceras
  estilizadas y los mismos patrones de tabla que «Reactivos y Muestras» y
  «Biblioteca» (RF-5): celdas de una línea con elipsis y valor completo accesible,
  cifras tabulares en fecha y hora, paginación «Mostrando X–Y de N» (RF-14) y sin
  borde izquierdo de acento; las cabeceras de tabla son idénticas en estructura en
  las tres tablas («Reactivos y Muestras», «Biblioteca» e «Historial de Cambios»);
  las barras de desplazamiento internas se muestran
  discretas y coherentes con el modo activo; y los estados vacíos solo ofrecen una
  acción cuando el usuario puede ejecutarla (por ejemplo, «Limpiar filtros» en el
  estado sin resultados), sin acciones decorativas.
- **RF-20.** MIENTRAS la ventana de escritorio mide 1280×800, EL SISTEMA debe mantener
  sobre el pliegue inicial, sin desplazamiento: en «Reactivos y Muestras» y
  «Biblioteca», el título de la sección, la barra de acciones, la fila de tarjetas KPI,
  el bloque de filtros y el inicio de la tabla con su cabecera y su primera fila; en
  «Historial de Cambios», el título, la barra de acciones y el inicio de la tabla
  compacta con su cabecera y su primera fila.

## Requisitos no funcionales

- **RNF-1.** Todas las pantallas deben funcionar en la Raspberry Pi 4 (ARM64, 2 GB) de la
  red local, sin Docker, sin servicios externos ni conexión a internet, y sin añadir
  dependencias nuevas: los iconos provienen del conjunto ya incluido en el stack del
  proyecto y no se cargan fuentes ni recursos externos.
- **RNF-2.** La interfaz debe cumplir WCAG AA en modo claro y en modo oscuro mediante la
  paleta centralizada de tokens: contraste de al menos 4.5:1 en texto normal y 3:1 en
  texto grande, componentes y bordes; la matriz mínima de contraste de la spec 003 se
  mantiene y todo token nuevo que se añada define valores para ambos modos cumpliendo
  esa matriz; cada token nuevo de superficie cubre, en modo claro y en modo oscuro, al
  menos estos pares mínimos: `texto_principal` y `texto_secundario` sobre cada nivel de
  superficie nuevo, `acento` y `borde_fuerte` frente a cada nivel nuevo y `anillo_foco`
  frente a cada nivel nuevo; el token de la placa de logos de la spec 003
  (`placa_logos_fondo`) se retira de la paleta al desaparecer la placa (RF-17); el foco
  visible y los estados accesibles existentes no regreden.
- **RNF-3.** La interfaz debe seguir siendo utilizable de 375 px a 1280 px sin
  desplazamiento horizontal de la página en ambos modos —el scroll horizontal interno y
  controlado de una tabla dentro de su panel a 375 px no cuenta como desplazamiento de
  la página (RF-5)—, incluidos la ficha, el formulario, el descuento, el diálogo de
  eliminación, la importación, el selector de responsable y el panel lateral de móvil
  (drawer); las áreas táctiles miden al menos 44×44 px.
- **RNF-4.** La accesibilidad existente no debe regresar: roles de diálogo, foco inicial
  dentro y atrapado, cierre con Escape —y con clic fuera donde el componente lo
  admita— con devolución de foco, `aria-pressed` en las tarjetas KPI, `aria-checked` en
  los interruptores y nombres accesibles en español en todos los controles nuevos o
  modificados. El diálogo de confirmación de eliminación mantiene la limitación ya
  documentada en la spec 004: su componente de diálogo de alerta no cierra con clic
  fuera (Escape y el botón de cancelación sí cierran) y esta spec no añade
  funcionalidad nueva para cambiarlo. El indicador NFPA conserva su descripción
  accesible según RF-10: con datos, nombra los cuatro campos con su valor o «sin
  dato»; sin ningún dato, el «—» limpio lleva el nombre accesible «NFPA 704 sin
  datos», que reemplaza en ese caso la descripción de cuatro campos de las specs 002
  y 003.
- **RNF-5.** Todo el texto visible y accesible debe estar en español, sin literales
  técnicos ni trazas; los textos eliminados por la pasada de pulido no se sustituyen por
  otros nuevos innecesarios.
- **RNF-6.** Sin cambios de lógica de negocio, de esquema ni de datos: la consulta sigue
  sin escribir, las escrituras, la bitácora, la importación y la exportación se
  comportan exactamente como en la spec 004, no se modifica la base de datos real ni el
  Excel original (huella digital intacta), no se ejecuta la aplicación contra la base de
  datos real durante la validación y las pruebas nunca la tocan. La reorganización de
  la ficha en secciones (RF-8) se resuelve en la capa de presentación sobre la función
  pura de consulta —que puede ampliarse o complementarse con una agrupación pura por
  secciones— sin cambiar consultas, filtros ni datos, y no cuenta como cambio de lógica
  de negocio a efectos de este requisito.
- **RNF-7.** `uv run pytest -q` debe quedar en verde con al menos las 836 pruebas
  existentes más las nuevas; las aserciones de pruebas afectadas por el pulido visual
  pueden adaptarse siempre que no se debilite la cobertura ni el aislamiento de los
  componentes reutilizables (la prueba de aislamiento sigue en verde); toda lógica pura
  nueva que surja tiene pruebas propias y las matrices de trazabilidad y las pruebas de
  las specs 002–004 pueden actualizarse para reflejar la nueva organización de la ficha
  (RF-8) y los demás cambios de esta spec, sin debilitar la cobertura. Se declara como
  adaptación permitida, sin debilitar la cobertura, la de las pruebas afectadas
  conocidas: `tests/test_formatos.py` (bloques y accesibilidad NFPA),
  `tests/test_estado_gestion.py` (textos de los diálogos: eliminación, descuento e
  importación), `tests/test_tema_tokens.py` (recuento actual de 35 tokens y retiro de
  `placa_logos_fondo`), `tests/test_tema_contraste.py` (pares nuevos de superficie),
  `tests/test_tema.py` (retiro de `placa_logos_fondo` en `TOKENS_CERRADOS` y en
  `PALETA_OSCURA`), y `tests/test_trazabilidad_002.py`, `tests/test_trazabilidad_003.py`
  y `tests/test_trazabilidad_004.py` (referencias por nombre a las pruebas de la ficha
  y de tema). Al adaptar estas pruebas se conservan sus nombres existentes, para no
  exigir ajustes en las matrices de trazabilidad.
- **RNF-8.** La dirección visual debe ser deliberada y con identidad propia del
  laboratorio, siguiendo la skill `frontend-design`: decisiones de paleta, tipografía y
  jerarquía ancladas al dominio del inventario de laboratorio, evitando los atajos
  genéricos (fondo crema con serif y terracota, fondo casi negro con acento ácido,
  hairlines de periódico, kit de tarjetas SaaS idénticas, eyebrows en mayúsculas,
  cadenas con puntos medios en rótulos, «PALABRA — fragmento», tinted near-black,
  monoespaciada para etiquetas de datos —con la excepción de RF-13 para los dígitos
  del indicador NFPA 704—, flechas «→» en enlaces), con la exención
  decidida por el usuario de los textos institucionales de marca con «·» (el subtítulo
  «IBE · Facultad de Ciencias · UCV», la descripción del panel lateral de móvil y los
  textos alternativos de los logos se mantienen tal cual); la audacia se
  concentra en un solo elemento y el resto permanece disciplinado; el movimiento
  aparece solo como respuesta a la acción del usuario (apertura y confirmación de
  diálogos), sin animación decorativa, brillos ni degradados, y sin emojis como
  iconos.
- **RNF-9.** Precedencia declarada: cuando un requisito de esta spec entre en tensión
  con un detalle visual de las specs 002–004, prevalece esta spec; los conflictos ya
  resueltos son los enumerados en el Contexto. Las reglas del proyecto priorizadas por
  el usuario se mantienen: las cuatro tarjetas KPI permanecen como filtros clicables
  activos y los formatos de datos aprobados (stock y zona/ubicación con «·») se
  conservan.
- **RNF-10.** La verificación de interfaz se realiza con Chrome real vía CDP (el MCP
  `chrome-devtools` no es operativo en este entorno), en escritorio (1280 px de ancho o
  más) y móvil (375 px), en modo claro y oscuro: 0 errores de consola JavaScript, 0
  desplazamiento horizontal (`document.documentElement.scrollWidth <=
  window.innerWidth`, incluidos los diálogos abiertos), 0 diálogos anidados visibles y
  0 textos cortados no intencionales (el elipsis de RF-5 es intencional y siempre
  acompaña el valor completo accesible); la evidencia se documenta con claves
  `E-PUL-01`, `E-PUL-02`, … y capturas en `specs/005-pulido-interfaz/`, declarando con
  honestidad las limitaciones del entorno; la ausencia de saltos de la carga (RF-12,
  RF-18) se verifica comparando la posición o una instantánea del layout —por ejemplo,
  la posición vertical de la fila de tarjetas KPI y de la cabecera de la tabla— antes
  y después de que los datos sustituyan al esqueleto, en escritorio y móvil y en ambos
  modos; el rendimiento no degrada los umbrales de
  las specs 002 y 004 (primera tabla visible en menos de 3 s, cambios de filtro o
  página en menos de 500 ms, debounce de 300 ms o menos, escrituras en menos de
  500 ms).

## Casos límite

- **Reactivo sin ningún dato NFPA:** la columna de la tabla muestra un único «—» limpio
  con el nombre accesible «NFPA 704 sin datos» y la ficha oculta su sección «Seguridad
  NFPA 704»; el reactivo no cuenta como riesgo alto, se filtra y se exporta como hasta
  ahora (sin cambios de lógica).
- **Reactivo con NFPA parcial:** muestra el indicador de cuatro cuadros con sus colores
  estándar y los cuadros ausentes en gris neutro, sin cambio respecto de las specs 002 y
  003.
- **Vista con 0 resultados:** «0 resultados», controles de página deshabilitados, sin
  rango y sin filas obsoletas; «Limpiar filtros» disponible como única acción útil.
- **Última página parcial:** el rango muestra el tramo exacto (por ejemplo, «Mostrando
  476–493 de 493»), con cifras tabulares.
- **Tabla de Reactivos en escritorio (1280 px):** las columnas Nombre, Fórmula, Zona y
  ubicación, Stock y NFPA 704 se ven con las proporciones o anchos mínimos de RF-5;
  ningún encabezado, celda ni indicador NFPA se aplasta ni se recorta; en 375 px la
  tabla mantiene el scroll horizontal controlado dentro de su panel sin desplazar la
  página.
- **Historial en tabla compacta:** cinco columnas Fecha (y hora), Responsable, Acción,
  Registro e Impacto, con cabeceras estilizadas como las de Reactivos y Biblioteca;
  filas de una línea con elipsis y valor completo accesible, sin apilado vertical de
  los cinco campos; los campos ausentes se muestran como «—».
- **Historial con muchas páginas:** tabla compacta paginada con rango y cifras
  tabulares, botones deshabilitados en los extremos, sin borde izquierdo de acento y
  sin desplazamiento horizontal.
- **Entrada del historial con campos ausentes:** cada campo sin valor se muestra como
  «—» en su celda de una línea, igual que en las tablas; el «Sin dato» con que la spec
  004 presentaba esos campos queda sustituido.
- **Responsable sin nombre activo:** el selector muestra la opción «Sin responsable» sin
  texto duplicado debajo; intentar escribir muestra el aviso de la spec 004 sin
  desplazar el contenido.
- **Importación con responsable bloqueado:** se mantiene el bloqueo y el aviso en
  español de la spec 004, sin regresión visual; la exportación sigue sin requerir
  responsable y funciona igual.
- **Móvil 375 px:** el drawer incluye el alta de responsable apilada con el botón
  «Agregar» a ancho completo; el grupo de interruptores se reorganiza junto al selector
  de ubicación sin desplazamiento horizontal; la tabla mantiene el scroll horizontal
  controlado dentro de su panel; los logos se ven integrados en ambos
  modos; la ficha y los diálogos se usan sin scroll horizontal.
- **Modo oscuro:** los tres niveles de superficie se distinguen, los logos quedan
  integrados sin parche de fondo (solo tratamiento CSS sobre los assets actuales), el
  texto de respaldo de un logo ausente o fallido sigue legible, y el
  contraste AA se mantiene en todos los pares de la matriz.
- **Ficha abierta y acción iniciada:** solo un diálogo visible en cada momento;
  «Descontar consumo» y «Editar» reemplazan el contenido dentro del mismo diálogo de
  detalle con su título accesible nuevo y el foco en el primer control del contenido;
  al cancelar, el diálogo recupera el contenido de la ficha con su título accesible
  original y el foco vuelve a un elemento coherente de ella; al confirmar con éxito
  («Guardar» o «Aplicar»), el diálogo se cierra por completo y se vuelve a la tabla;
  «Eliminar» cierra el detalle antes de abrir la confirmación y, al cancelar, se
  vuelve a la tabla; sin diálogos huérfanos y con el foco devuelto a un elemento
  coherente.
- **Nombres, títulos u observaciones muy largos:** elipsis de una línea en la tabla con
  el valor completo en la ficha y en el nombre accesible; en la ficha se ven completos
  con desplazamiento vertical; sin desplazamiento horizontal a 375 px.
- **Cambio de tema con ficha, drawer o diálogo abiertos:** se repintan con el modo nuevo
  sin cerrarse ni recargar (se conserva la spec 003).
- **Carga de una vista:** el esqueleto ocupa el lugar del contenido con la misma
  estructura; al llegar los datos no hay salto; el estado se anuncia en español a los
  lectores de pantalla.
- **Inventario vacío:** tarjetas KPI en 0 y mensaje de inventario sin registros, sin
  acción decorativa en el estado vacío.
- **Alerta «Stock bajo» o «Agotado» en la ficha:** la etiqueta aparece una sola vez,
  dentro de la sección «Stock y ubicación», junto al stock y al stock mínimo.
- **Sección de la ficha sin ningún dato presente:** la sección se oculta;
  «Identificación» se muestra siempre; en ningún caso se oculta un dato presente.

## Fuera de alcance

- Cambios de lógica de negocio, de esquema, de base de datos, de gramáticas o de los
  formatos de datos aprobados (el «·» del stock y de zona/ubicación se conserva).
- Eliminar o degradar las cuatro tarjetas KPI de Reactivos: se mantienen como filtros
  clicables activos (decisión del proyecto priorizada por el usuario).
- Recolorear o sustituir los archivos de logo, añadir variantes para modo oscuro, o
  modificar la configuración de marca y sus textos institucionales (el subtítulo
  «IBE · Facultad de Ciencias · UCV» se mantiene tal cual): la integración se logra
  únicamente con tratamiento CSS sobre los assets actuales (decisión del usuario).
- Sincronización de filtros con la URL: descartada por decisión del usuario; los
  filtros viven en el estado de la interfaz por sección y no se representan en la URL.
- Nuevas funcionalidades: autenticación, gestión de préstamos, notificaciones, nuevas
  columnas o filtros, estadísticas o paneles agregados.
- Rediseño estructural de la información: campos de formularios, columnas de las tablas
  o flujos de escritura de la spec 004 (Cambio 1 no añade columnas nuevas: la tabla
  compacta del historial usa los cinco campos ya existentes).
- Animaciones decorativas, brillos, degradados, fuentes o iconos externos, y
  automatización de pruebas de interfaz que añada dependencias nuevas.

## Criterios de finalización

1. `uv run pytest -q` está en verde con al menos 836 pruebas, habiendo adaptado las
   aserciones afectadas por el pulido sin debilitar la cobertura ni el aislamiento de
   los componentes reutilizables (RNF-7).
2. La verificación con Chrome real vía CDP en escritorio (1280 px) y móvil (375 px), en
   modo claro y oscuro, documenta con claves `E-PUL-*` y capturas: 0 errores de consola,
   0 desplazamiento horizontal (incluidos diálogos abiertos), 0 diálogos anidados
   visibles y 0 textos cortados no intencionales (RNF-10).
3. Las superficies se distinguen en tres niveles en ambos modos; cada vista tiene un
   único botón primario («Nuevo», icono `plus` + texto; ninguna en Historial) y cada
   diálogo abierto tiene a
   la vez su única acción primaria («Guardar», «Aplicar», «Eliminar» y, en la
   importación, «Validar archivo», «Confirmar importación» o «Elegir otro archivo»
   según el paso activo), sin primario en la ficha de detalle y con el botón «Agregar»
   del alta de responsable en variante secundaria a ancho completo; importar/exportar
   son secundarios con borde neutro; los iconos sutiles acompañan acciones y KPIs sin
   dependencias nuevas, incluida la tarjeta «Total de Biblioteca»; la tarjeta KPI
   activa se resalta sin barra lateral de color ni cambio de peso (RF-1 a RF-4).
4. Las tablas muestran cabeceras estilizadas, columnas ajustadas con el sobrante en la
   columna principal y sin comprimir ninguna columna de contenido por debajo de su
   contenido razonable (proporciones o anchos mínimos de RF-5; en escritorio, ningún
   encabezado, celda ni indicador NFPA se aplasta o recorta), los valores por vista de
   RF-5 en una sola línea con elipsis y
   valor completo accesible, filas clicables en toda su extensión con pista estática,
   cifras tabulares en Stock, KPIs e historial, «—» como literal de valores ausentes
   en las tres vistas, «Mostrando X–Y de N» junto a los controles de paginación
   según filtros, y «Historial de Cambios» como tabla compacta con columnas Fecha (y
   hora), Responsable, Acción, Registro e Impacto (RF-5, RF-6, RF-13, RF-14, RF-19).
5. La ficha de detalle muestra las secciones Identificación / Stock y ubicación /
   Seguridad NFPA 704 / Observaciones, ocultando las secciones sin ningún dato salvo
   «Identificación»; un reactivo sin datos NFPA muestra «—» limpio en la tabla y su
   sección NFPA oculta en la ficha; la alerta aparece una sola vez en su sección;
   «Eliminar» es neutro hasta la confirmación final; ningún flujo deja dos diálogos
   superpuestos, las acciones que reemplazan el contenido del detalle cambian su
   título accesible y llevan el foco al primer control, y una edición o un descuento
   confirmados con éxito cierran el diálogo y vuelven a la tabla
   (RF-7, RF-8, RF-10, RF-11).
6. El copy queda esencial: sin descripciones obvias en los diálogos, sin el texto
   duplicado del responsable bajo el selector, un solo rótulo por campo y botones que
   nombran su acción de forma directa, sin rótulos genéricos (RF-9).
7. La barra lateral y el drawer muestran el alta de responsable apilada con «Agregar» a
   ancho completo, los dos interruptores agrupados junto al selector de ubicación y los
   logos integrados en claro y oscuro sin parche de fondo, solo con tratamiento CSS
   (RF-15 a RF-17).
8. La carga usa un único patrón de esqueleto sin desplazamientos de contenido y sin
   mostrar a la vez el contenido real y el esqueleto; las vistas hermanas comparten
   patrones; el pliegue de 1280×800 mantiene en Reactivos y Biblioteca título,
   acciones, KPIs, filtros e inicio de la tabla, y en Historial título, acciones e
   inicio de la tabla compacta, sin scroll (RF-12, RF-18 a RF-20).
9. La integridad queda acreditada: base de datos real intacta (sin archivos WAL/SHM
   residuales en el workspace), huella digital del Excel original intacta, sin
   dependencias nuevas, sin Docker, y sin dudas abiertas pendientes (RNF-1, RNF-6).

## Dudas abiertas

No hay dudas abiertas.
