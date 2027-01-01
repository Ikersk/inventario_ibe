# Spec 006 — Refinamiento visual profesional de la interfaz

Estado: implementada

## Contexto y objetivo

Tras las specs 002 a 005, el inventario del Laboratorio de Biofísica (IBE - UCV)
cuenta con una interfaz completa y pulida en la red local: consulta con filtros
y KPIs, modo claro/oscuro, gestión con responsable activo, bitácora, alertas de
stock e importación/exportación `.xlsx`, con **895 pruebas en verde**. El
acabado, sin embargo, aún arrastra deudas de diseño: valores mágicos de
colores, radios y tamaños repetidos a mano en vistas y componentes; tipografía
del sistema sin escala cerrada; superficies claras con blanco puro sobre gris
plano; un pie de barra lateral ocupado por el formulario fijo de responsable y
un selector de tema de tres botones; logos institucionales pequeños (36 px); un
indicador NFPA 704 de 30/36 px con tooltip separado por «;»; y una ficha de
detalle sin resumen inicial que obliga a escanear todas las secciones.

El objetivo de esta spec es **una pasada de refinamiento visual profesional**,
guiada por las skills `frontend-design` y `deslop-ui`, que consolide el sistema
de diseño, la tipografía, el color, el ritmo espacial, el pie de la barra
lateral (chip de perfil con popover y botón de tema animado), el indicador
NFPA 704 y la ficha de detalle, **sin cambiar la lógica de negocio, el esquema
ni los datos**: nada de cambios en consulta, gestión, escritura,
importación/exportación, bitácora, gramáticas ni formatos de datos aprobados.

Dos aclaraciones de traducción de la petición al proyecto:

1. La petición habla de crear «theme.py». El proyecto ya tiene el módulo puro
   de tema (`inventario_ibe/tema.py`, 35 tokens claro/oscuro, variables CSS y
   script inicial), y el proyecto usa nombres en español y `snake_case`: la
   petición se traduce en **consolidar y evolucionar ese módulo** (colores más
   radios, escala de espaciado y pila tipográfica), no en crear un archivo
   paralelo en inglés.
2. La petición pide conectar el tema con `branding.py` para el color de
   acento: la configuración de marca pasa a definir el **único acento
   institucional** y el sistema de tema lo consume con sus variantes.
3. La petición habla de «los 16 campos» de la ficha de detalle: se traduce
   como **todos los campos del registro** —la ficha real del reactivo agrupa
   unos 19 campos según la spec 005 (RF-8)—, y así lo exige RF-30.

### Precedencia declarada

Esta spec es una evolución de la 005 y, cuando entre en tensión con un detalle
visual de las specs 002–005, **prevalece esta spec** en exactamente estos
puntos:

- **Selector de tema:** el selector segmentado de tres opciones
  «Claro/Oscuro/Sistema» de la spec 003 (RF-1, RF-12 a RF-18) se sustituye por
  un único botón compacto de alternancia sol/luna. El estado «Sistema»
  desaparece por completo como opción seleccionable y como valor almacenado:
  la preferencia pasa a ser estrictamente binaria (claro/oscuro), con una
  resolución inicial única (ver Definiciones) para valores ausentes, inválidos
  o «sistema» heredados, y la interfaz deja de seguir en vivo la preferencia
  del sistema operativo (las RF-3 y RF-4 de la spec 003 quedan sustituidas).
  El pie de la barra lateral de la spec 003 pasa a contener la fila de chip de
  responsable + botón de tema y el subtítulo institucional.
- **Alta de responsable:** el formulario fijo apilado de la spec 005 (RF-15) se
  sustituye por el chip de perfil con popover, y el botón «Agregar» del
  popover pasa a la variante secundaria de borde neutro en disposición
  compacta (campo flexible y botón en la misma fila), sustituyendo también el
  apilado a ancho completo que esa RF fijaba para el formulario.
- **Indicador NFPA 704:** los cuadros de 30/36 px pasan a bloques uniformes de
  20×20 px con radio de 4 px; el truncado visible del peligro específico pasa
  de 4 caracteres más «…» a un máximo de 2 caracteres sin elipsis dentro del
  bloque (el recorte anterior es geométricamente imposible en 20×20 px con el
  mínimo de 12 px de la escala), conservando el texto completo en el tooltip
  y en la descripción accesible; y el tooltip cambia el separador «;» por «·»
  con el formato confirmado: siempre los tres niveles y «Específico» solo
  cuando hay dato («Salud: 1 · Inflamabilidad: 0 · Reactividad: 0 ·
  Específico: W»). La descripción accesible pasa a coincidir con ese tooltip,
  sustituyendo la descripción de cuatro campos de las specs 002/003 y de la
  spec 005 (RF-10 y RNF-4, que la reafirman) cuando el peligro específico
  está ausente.
- **Ficha de detalle:** sobre la organización en secciones de la spec 005
  (RF-8), se añade un resumen rápido inicial y la presentación pasa a
  cuadrícula de dos columnas con divisores horizontales finos, sin bordes de
  caja alrededor de las secciones.
- **Alcance de la monoespaciada:** la spec 005 reservaba la monoespaciada a la
  fórmula química y al indicador NFPA 704 (RF-13) y su RNF-8 cataloga la
  monoespaciada para etiquetas de datos como antipatrón; esta spec la extiende
  también a los códigos de etiqueta (p. ej. `A1-25`, `M10`) por petición
  expresa del usuario (RF-6), sustituyendo ese alcance.
- **Paleta clara:** los tokens de superficie cambian de blanco puro a neutros
  fríos, y el acento pasa a parametrizarse desde la configuración de marca.

Todo lo demás de las specs 002 a 005 se conserva sin regresión: KPIs clicables,
formatos de datos, tokens y aislamiento de componentes reutilizables,
accesibilidad, un solo botón primario por vista, sin diálogos anidados,
esqueleto sin saltos y pruebas en verde (adaptando aserciones de interfaz sin
debilitar la cobertura).

## Usuarios

- **Personal del laboratorio.** Docentes, investigadores, estudiantes y
  técnicos que consultan el inventario desde escritorio o móvil en la red
  local. Quiere una interfaz legible, sobria y coherente, donde el color solo
  llame la atención cuando importe.
- **Responsable del inventario.** Miembro del personal que vigila stock,
  alertas y bitácora. Quiere cambiar de responsable activo y dar de alta
  nombres con el mínimo ruido visual, y leer el riesgo NFPA y el detalle de un
  registro de un vistazo.
- **Administrador del laboratorio.** Mantiene el despliegue en la Raspberry Pi
  4 y la identidad institucional. Necesita que el refinamiento no toque datos,
  red ni logos, que el acento institucional viva en la configuración de marca y
  que las fuentes se sirvan localmente sin internet.
- **Desarrollador de Farmacia (USM) (usuario indirecto).** Reutiliza los
  componentes aislados; el refinamiento debe conservar su disciplina de tokens
  (`var(--token, reserva)`) y de aislamiento.

## Historias de usuario

- HU-1. Como administrador y como desarrollador, quiero que todos los colores,
  radios, espaciados y tipografías vivan en el módulo de tema como tokens
  reutilizables conectados con la marca, para mantener la interfaz y crear
  piezas nuevas sin valores mágicos ni retocar componente a componente.
- HU-2. Como personal del laboratorio, quiero una tipografía limpia con una
  escala cerrada de cuatro niveles, para leer títulos, contadores, celdas y
  etiquetas con jerarquía inmediata.
- HU-3. Como personal del laboratorio, quiero un color sobrio (neutros fríos y
  un único acento institucional) donde el ámbar y el rojo solo aparezcan en las
  excepciones, para que el color signifique algo.
- HU-4. Como personal del laboratorio, quiero un ritmo espacial de múltiplos
  de 4 px, controles hermanos con la misma altura y radio, y logos
  institucionales con presencia, para una interfaz ordenada e institucional.
- HU-5. Como responsable del inventario, quiero cambiar de responsable activo
  y agregar nombres desde un chip compacto con popover, sin un formulario fijo
  que ocupe la barra lateral, para gestionar el responsable sin ruido.
- HU-6. Como personal del laboratorio, quiero alternar el tema claro/oscuro
  con un único botón sol/luna con transición suave, para cambiar de tema en un
  clic desde el pie de la barra lateral o el cajón móvil.
- HU-7. Como personal del laboratorio, quiero un indicador NFPA 704 compacto y
  uniforme con tooltip claro, y una ficha de detalle que abra con un resumen
  rápido y siga con todos los campos en cuadrícula legible, para evaluar el
  riesgo y el detalle de un vistazo.
- HU-8. Como administrador, quiero que el refinamiento no toque la lógica de
  negocio, el esquema ni los datos, y que las 895 pruebas existentes sigan en
  verde (adaptando solo aserciones de presentación), para desplegar con
  confianza.

## Definiciones

- **Sistema de diseño / token:** valor nombrado y reutilizable del módulo de
  tema. Hay cuatro familias: color (los 35 tokens semánticos existentes y los
  colores NFPA fijos), **radios** (radio de control único y radio del
  indicador NFPA), **escala de espaciado** (múltiplos de 4 px) y **pila
  tipográfica** (sans y monoespaciada). Los tokens se exponen como variables
  CSS en la raíz del documento (`:root`/`html.dark` cuando aplique) para que
  la interfaz y los portales los hereden.
- **Valor mágico:** color, radio, altura, tamaño de fuente o espaciado escrito
  a mano en una vista o componente en lugar de tomado del sistema de diseño.
  Quedan fuera de esta definición los colores estándar NFPA 704 y los valores
  que esta spec fija literalmente (bloques NFPA de 20×20 px con radio de 4 px
  y separación de 2 px entre bloques, altura de control de 36 px en escritorio
  y 44 px de alto visual en móvil, avatar circular del chip).
- **Acento institucional:** único color de acento de la aplicación, definido en
  la configuración de marca (`branding.py`) y consumido por el sistema de tema
  con sus variantes (fuerte, suave, texto sobre acento) definidas o derivadas
  con contraste AA en ambos modos. Lo usan el botón primario, el estado activo
  de la tarjeta KPI, el elemento activo de la navegación y los estados activos
  funcionales (interruptor marcado de los filtros y opción resaltada de los
  selectores), según RF-2.
- **Escala tipográfica cerrada (4 niveles):** la única escala de tamaños de
  texto permitida en la interfaz:

  | Nivel | Rol | Tamaño | Peso | Detalles |
  |---|---|---|---|---|
  | 1 | Título de vista (y título de diálogo) | 22 px | semibold (600) | `letter-spacing: -0.02em` |
  | 2 | Contadores KPI | 20 px | semibold (600) | `tabular-nums` |
  | 3 | Cuerpo y celdas (nombres, valores, botones, navegación, chip, campos) | 14 px | nombres y valores clave en medium (500); resto regular (400) | — |
  | 4 | Encabezados de tabla, etiquetas de campo y metadatos secundarios | 12 px | medium (500) | color secundario; metadatos en tono apagado |

  El nivel 4 cumple la cota de la petición de «metadatos secundarios en tono
  apagado ≥ 12 px». El «bold» de la petición para los contadores KPI se
  materializa con el peso 600, el mayor de los pesos servidos de Inter
  (400/500/600, confirmados por el usuario): añadir el peso 700 exigiría un
  cuarto archivo `woff2` de Inter —un quinto en el total de fuentes— y la
  negrita sintética del navegador queda descartada por su renderizado
  inconsistente entre plataformas. Los tooltips nativos del navegador no
  forman parte de la escala.
- **Pila tipográfica:** token con la fuente sans-serif limpia **Inter** (pesos
  400, 500 y 600) para toda la interfaz y la fuente monoespaciada **JetBrains
  Mono** (peso 400) exclusiva para texto literal de máquina; ambas servidas en
  self-hosting como assets locales `woff2` con subconjunto `latin`.
- **Texto literal de máquina:** fórmulas químicas, códigos de etiqueta (p. ej.
  `A1-25`, `M10`) y el texto de los bloques del indicador NFPA 704 (dígitos
  de los niveles y letras del peligro específico; excepción decidida en la
  spec 005, RF-13). Nunca menús, etiquetas, contadores ni rótulos.
- **Radio de control:** único radio de borde para controles hermanos
  (buscador, selector de ubicación, botones de la barra de acciones, chip de
  perfil y botón de tema), fijado en **6 px**. El indicador NFPA usa 4 px y el
  avatar del chip es circular.
- **Escala de espaciado:** múltiplos de 4 px (8, 12, 16, 24, 32) para gaps,
  paddings y separaciones entre bloques de la interfaz.
- **Controles hermanos:** controles que comparten fila o función y deben tener
  exactamente la misma altura (36 px en escritorio), el mismo radio y la misma
  alineación: buscador, selector de ubicación, botón «Nuevo», «Importar .xlsx»
  y «Exportar .xlsx»; el chip de perfil y el botón de tema comparten altura y
  alineación en su propia fila: 36 px en escritorio y 44 px de alto visual en
  móvil.
- **Chip de perfil:** control compacto al pie de la barra lateral y del cajón
  móvil que muestra el responsable activo: avatar circular con la inicial del
  nombre (o icono de usuario si es «Sin responsable»), el nombre activo y un
  chevron a la derecha, construido con tokens.
- **Popover de responsable:** panel flotante **no modal** que abre el chip al
  activarse: lista de responsables existentes (el activo marcado, cambio en un
  clic), un divisor fino y el campo corto de nombre con el botón «Agregar»
  para dar de alta dentro del mismo popover.
- **Botón de alternancia de tema:** único botón compacto con icono sol/luna
  que cambia entre modo claro y modo oscuro con alternancia estrictamente
  binaria: el estado «Sistema» desaparece como opción seleccionable y como
  valor almacenado. Sustituye al selector segmentado de tres opciones de la
  spec 003.
- **Resolución inicial única:** proceso del primer render por el que un valor
  ausente, inválido o «sistema» heredado del almacenamiento local se resuelve
  una sola vez según `prefers-color-scheme` (oscuro si el sistema prefiere
  oscuro; claro en cualquier otro caso, incluida la falta de detección) y se
  consolida como «claro» u «oscuro», guardándose si el almacenamiento lo
  permite. A partir de esa consolidación la interfaz deja de seguir los
  cambios de preferencia del sistema operativo: el tema solo cambia con el
  botón.
- **Resumen rápido de la ficha:** franja inicial del modal de detalle que
  destaca los datos clave del registro: nombre, fórmula (solo reactivos, si
  existe) y stock actual con su insignia de alerta solo si aplica; en
  registros bibliográficos degrada mostrando el título y el campo secundario
  que aplique, sin fórmula ni stock.
- **Self-hosting de fuentes:** entrega de las fuentes como assets estáticos
  locales de la aplicación (Reflex): archivos `woff2` con subconjunto `latin`
  —Inter en pesos 400, 500 y 600 y JetBrains Mono en peso 400—, servidos por
  la propia app en la red local, sin CDN ni servicios externos ni dependencias
  nuevas en `pyproject.toml`.
- **Precedencia de spec:** propiedad de esta spec de prevalecer sobre los
  detalles visuales de 002–005 en los puntos enumerados en el Contexto.

## Requisitos funcionales

### Sistema de diseño centralizado

- **RF-1.** EL SISTEMA debe consolidar su sistema de diseño en el módulo puro
  de tema (evolución del actual `tema.py`): además de los 35 tokens de color
  existentes y los colores NFPA fijos, debe definir tokens reutilizables de
  radios (radio de control único y radio NFPA de 4 px), escala de espaciado
  (múltiplos de 4 px) y pila tipográfica (sans y monoespaciada), expuestos
  como variables CSS en la raíz del documento para que toda la interfaz y los
  portales los hereden. El módulo sigue siendo puro: sin `rx`, sin archivos,
  sin base de datos.
- **RF-2.** EL SISTEMA debe definir el color de acento institucional en la
  configuración de marca (`branding.py`) y consumirlo desde el sistema de tema
  como único acento, junto con sus variantes (fuerte, suave, texto sobre
  acento, anillo de foco) definidas o derivadas con contraste AA en ambos
  modos. Sus usos principales son el botón primario de cada vista, el estado
  activo de la tarjeta KPI y el elemento activo de la navegación de la barra
  lateral y del cajón móvil; y el acento refuerza también los estados activos
  funcionales, que lo mantienen y no pasan a neutros: el interruptor marcado
  (posición activada) de los filtros y la opción resaltada o seleccionada de
  los selectores —fondo `acento_suave` con texto `acento_fuerte` e indicador
  de selección en acento, conforme a la tabla de tokens de la spec 003—. Las
  variantes del acento (`acento_suave` como fondo de estados activos,
  `acento_fuerte` como texto sobre `acento_suave` y el anillo de foco) no
  cuentan como «uso del acento» a efectos de esta enumeración y siguen
  permitidas donde ya se usan. El acento no se aplica a elementos
  decorativos.
- **RF-3.** SI una vista o componente de la aplicación necesita un color,
  radio, tamaño tipográfico o espaciado del sistema, ENTONCES debe consumir el
  token correspondiente del módulo de tema en lugar de escribir el valor a
  mano. Los componentes reutilizables (`nfpa_badge`, `data_table_shell`,
  `marca`) mantienen la excepción de la spec 003: consumen
  `var(--token, reserva)` sin importar el módulo de tema, también para la pila
  tipográfica y los radios. Quedan exentos los colores estándar NFPA 704 y los
  valores fijados literalmente por esta spec (bloques NFPA 20×20 px / radio
  4 px / separación de 2 px entre bloques, altura 36 px de controles en
  escritorio y 44 px de alto visual en móvil, avatar circular).

### Tipografía y escala

- **RF-4.** EL SISTEMA debe componer toda la interfaz con la fuente
  sans-serif limpia **Inter** (pesos 400, 500 y 600) y debe usar la
  monoespaciada **JetBrains Mono** (peso 400) para el texto literal de máquina
  (RF-6); ambas servidas en self-hosting como assets estáticos locales de la
  aplicación (archivos `woff2`, subconjunto `latin`), sin CDN ni peticiones a
  servicios externos. La pila se expone como token y las vistas y componentes
  no declaran familias tipográficas propias.
- **RF-5.** EL SISTEMA debe componer todo el texto visible con exactamente los
  cuatro niveles de la escala tipográfica cerrada de las Definiciones: título
  de vista y de diálogo en 22 px semibold (600) con `letter-spacing:
  -0.02em`; contadores KPI en 20 px semibold (600, el mayor peso servido) con
  `tabular-nums`; cuerpo y celdas en 14 px (nombres y valores clave en medium
  500, resto regular 400; metadatos secundarios en tono apagado de 12 px);
  encabezados de tabla y etiquetas de campo en 12 px medium (500) con color
  secundario. Ningún texto de la interfaz usa un tamaño fuera de la escala.
  Los textos visibles sin rol propio en la tabla reciben estos niveles: el
  texto de respaldo de un logo ausente o fallido, el nivel 4 con color
  `texto_principal`; la inicial del avatar del chip, el nivel 4; los mensajes
  de los estados vacío, sin resultados y de error, el nivel 3; y el stock del
  resumen rápido de la ficha, el nivel 3 con cifras tabulares e insignia de
  alerta en el nivel 4 (RF-28).
- **RF-6.** EL SISTEMA debe usar la fuente monoespaciada (JetBrains Mono)
  exclusivamente para texto literal de máquina: fórmulas químicas, códigos de
  etiqueta (p. ej. `A1-25`, `M10`) y el texto de los bloques del indicador
  NFPA 704 (dígitos de los niveles y letras del peligro específico); y no
  debe aplicarla a menús, etiquetas, rótulos, contadores ni controles.

### Color sobrio (90 % neutros, 10 % color)

- **RF-7.** EL SISTEMA debe usar una paleta neutra fría (slate/zinc) tanto en
  modo claro como en modo oscuro, y ningún token de la paleta puede tomar
  blanco puro (`#FFFFFF`) como color de fondo o de superficie ni negro puro
  (`#000000`) como color de fondo, de superficie o de texto; el blanco como
  color de texto sigue permitido (por ejemplo, el texto sobre el acento). SI
  algún valor actual incumple esa prohibición, ENTONCES se sustituye por un
  neutro frío adyacente que conserve la matriz de contraste AA de las specs
  003 y 005. Los colores estándar NFPA 704 se mantienen fijos e invariantes
  (incluido el fondo blanco del cuadro de peligro específico con dato), como
  exigen las specs 002 y 003.
- **RF-8.** MIENTRAS no existe una excepción semántica, EL SISTEMA debe
  presentar neutros: el único color no neutro visible de la interfaz es el
  acento institucional en los usos de RF-2 (principales y estados activos
  funcionales). El color semántico queda reservado
  exclusivamente a: ámbar para «Stock bajo», rojo para «Agotado» y la
  confirmación destructiva de eliminación (tratamiento de peligro de la spec
  005), y los colores estándar del indicador NFPA 704. No se añaden colores
  decorativos, degradados, brillos ni pulsos.
- **RF-9.** EL SISTEMA debe conservar las reglas de color validadas en la spec
  005: insignias solo para las excepciones reales «Stock bajo» y «Agotado»;
  la acción «Eliminar» neutra hasta la confirmación final, donde aparece el
  rojo; y la tarjeta KPI activa marcada con al menos dos señales visuales que
  no dependan solo del color, sin barra lateral de color ni cambio de peso
  tipográfico.

### Ritmo espacial, controles y logos

- **RF-10.** EL SISTEMA debe usar un ritmo espacial basado en múltiplos de
  4 px (8, 12, 16, 24, 32) para separaciones entre controles, tarjetas,
  secciones y bloques de la interfaz; la asignación concreta por contexto se
  fija en el plan dentro de esa escala.
- **RF-11.** EL SISTEMA debe eliminar los bordes anidados (contenedores con
  borde dentro de otros contenedores con borde): en particular, el bloque de
  filtros pierde cualquier panel o caja que lo enmarque y el buscador, el
  selector de ubicación y los interruptores respiran directamente sobre el
  fondo general; la jerarquía del área de filtros se logra con tipografía y
  espaciado, no con bordes. El panel de la tabla se conserva como superficie
  de contenido (nivel 2 de la spec 005).
- **RF-12.** MIENTRAS la ventana es de escritorio (más de 768 px), EL SISTEMA
  debe dar exactamente la misma altura (36 px), el mismo radio (6 px, token de
  radio de control) y la misma alineación al buscador, al selector de
  ubicación, al botón «Nuevo» y a los botones «Importar .xlsx» y «Exportar
  .xlsx»; y en móvil (768 px o menos, 375 px incluido) esos mismos controles
  mantienen una altura visual de 44 px —objetivo táctil completo de al menos
  44×44 px— sin desplazamiento horizontal. La fila del chip de perfil y del
  botón de tema comparte altura y alineación exactas: 36 px en escritorio y
  44 px de alto visual en móvil.
- **RF-13.** EL SISTEMA debe aumentar los logos institucionales de la cabecera
  de la barra lateral a una altura de 48 px en escritorio, manteniendo
  `object-fit: contain`, el
  contenedor transparente y un espaciado coherente entre ambos logos (escala
  de espaciado); los assets y la configuración de marca no cambian y el
  tratamiento integrado de la spec 005 (RF-17) se conserva.
- **RF-14.** MIENTRAS la ventana es de móvil (768 px o menos, incluido
  375 px), EL SISTEMA debe escalar los logos proporcionalmente en la cabecera
  de la barra superior y en el cajón móvil (`rx.drawer`), de modo que quepan
  sin desbordar la barra ni el cajón, sin empujar o tapar otros controles y
  sin desplazamiento horizontal; el texto de respaldo de un logo ausente o
  fallido sigue legible con contraste AA a la escala nueva.

### Chip de perfil con popover para el responsable

- **RF-15.** EL SISTEMA debe eliminar el formulario fijo de «Agregar
  responsable» (etiqueta, selector, campo y botón siempre visibles) del pie de
  la barra lateral y del cajón móvil, y sustituirlo por un único control
  compacto tipo chip de perfil: avatar circular con la inicial en mayúscula
  del responsable activo (o icono de usuario si está «Sin responsable»), el
  nombre activo y un chevron a la derecha, construido íntegramente con tokens
  del sistema de diseño.
- **RF-16.** EL SISTEMA debe situar el chip al pie de la barra lateral de
  escritorio y al pie del cajón móvil, en la misma fila que el botón de tema
  (RF-21) para ahorrar espacio vertical, con el subtítulo institucional debajo
  conservado; si falta altura, la barra lateral mantiene su scroll interno sin
  desplazar la página.
- **RF-17.** CUANDO el usuario activa el chip, EL SISTEMA debe abrir un
  popover (no modal) que contenga, en este orden: la lista de responsables
  existentes, cada uno activable en un clic para convertirse en el activo, con
  el activo marcado con al menos una señal no solo cromática; un divisor fino;
  y el campo corto de nombre con el botón «Agregar» para registrar un nuevo
  responsable dentro del mismo popover. El campo y el botón «Agregar»
  comparten una fila —campo flexible y botón compacto—, y el botón usa la
  variante secundaria de borde neutro, nunca la primaria (RNF-8; sustituye el
  apilado a ancho completo que la spec 005, RF-15, fijaba para el
  formulario). El popover no abre diálogos ni modales anidados y no sustituye
  al formulario de edición de registros.
- **RF-18.** CUANDO el usuario elige un responsable de la lista, EL SISTEMA
  debe activarlo, actualizar el chip y cerrar el popover. El alta mantiene
  exactamente el comportamiento funcional de la spec 004 (validaciones,
  mensajes y activación del nuevo nombre): con éxito cierra el popover y el
  chip refleja el nombre nuevo; SI la validación falla, ENTONCES el popover
  permanece abierto con el mensaje de error en español junto al campo y sin
  desplazar el resto del contenido.
- **RF-19.** MIENTRAS el popover está abierto en escritorio, EL SISTEMA debe
  mostrarlo por encima del chip (hacia arriba), alineado con él, sin cortarse
  por el borde de la ventana, sin quedar por debajo del overlay de otros
  portales y sin tapar controles no relacionados; y en móvil (375 px) debe
  funcionar limpio dentro del cajón móvil, por encima de su contenido, sin
  desbordes ni desplazamiento horizontal y sin cerrar el cajón.
- **RF-20.** EL SISTEMA debe exponer el chip y el popover de forma accesible:
  nombre accesible en español del chip («Responsable activo: …», o el
  equivalente con «Sin responsable»), `aria-expanded` en el chip, foco visible
  con contraste AA, apertura sin mover el foco (este permanece en el chip con
  `aria-expanded="true"` y el contenido del popover —opciones, campo y
  botón— se alcanza por tabulación), cierre con Escape y con clic fuera
  devolviendo el foco al chip, y textos «Agregar», «Sin responsable» y
  placeholders en español. El nombre largo del responsable se trunca con
  elipsis en el chip y el popover, con el nombre completo disponible en
  `title`/nombre accesible.

### Botón animado de tema claro/oscuro

- **RF-21.** EL SISTEMA debe sustituir el selector segmentado de tres
  opciones «Claro/Oscuro/Sistema» por un único botón compacto con icono de
  sol/luna (`rx.icon("sun")` y `rx.icon("moon")`) que alterna entre modo claro
  y modo oscuro —alternancia estrictamente binaria: el estado «Sistema» deja
  de existir como opción seleccionable—, situado en la misma fila que el chip
  de perfil al pie de la
  barra lateral en escritorio y al pie del cajón móvil en móvil; la barra
  superior móvil deja de mostrar el selector y debe existir exactamente una
  instancia visible y accesible del botón por ancho de ventana, fuera del
  árbol de accesibilidad cuando no está visible.
- **RF-22.** EL SISTEMA debe mostrar en el botón el icono y el texto
  accesible del modo destino: en modo activo claro, icono de luna con
  `aria-label` y tooltip «Cambiar a modo oscuro»; en modo activo oscuro, icono
  de sol con `aria-label` y tooltip «Cambiar a modo claro». El icono lleva
  `aria-hidden="true"`, el botón es activable con Enter y Espacio, y el foco
  visible cumple contraste AA en ambos modos.
- **RF-23.** CUANDO el usuario activa el botón, EL SISTEMA debe cambiar al
  modo opuesto con una transición CSS suave de entre 250 y 300 ms que combine
  rotación, escala y fundido entre ambos iconos, sin desplazar ni cambiar el
  tamaño de ningún elemento; MIENTRAS el usuario tiene activada la preferencia
  `prefers-reduced-motion`, ENTONCES el cambio de tema es instantáneo, sin
  animación.
- **RF-24.** EL SISTEMA debe conservar la persistencia y el arranque de la
  spec 003 adaptadas a la preferencia binaria: la preferencia guardada solo
  puede ser «claro» u «oscuro» y se guarda al alternar; el script inicial
  aplica el tema antes del primer pintado sin destello y tolera almacenamiento
  bloqueado aplicando el tema en memoria durante la sesión. SI en el primer
  render el valor guardado está ausente, es inválido o es «sistema» heredado
  de sesiones anteriores, ENTONCES el sistema aplica la resolución inicial
  única de las Definiciones: resuelve una sola vez según
  `prefers-color-scheme` (oscuro si el sistema prefiere oscuro; claro en
  cualquier otro caso, incluida la falta de detección) y consolida el
  resultado como «claro» u «oscuro», guardándolo si el almacenamiento lo
  permite, sin errores visibles. MIENTRAS la preferencia de color del sistema
  operativo cambia con la aplicación abierta, EL SISTEMA mantiene el modo
  activo sin alterarse: sin estado «Sistema», el tema solo cambia con el
  botón.
- **RF-25.** CUANDO cambia el modo activo, EL SISTEMA debe conservar la
  sección, la búsqueda, los filtros, la página y la ficha, diálogo, cajón o
  popover abiertos si los hay, repintándolos con el modo nuevo sin recargar la
  página ni volver a leer la base de datos (spec 003, RF-6 y RF-11).

### Indicador NFPA 704 y ficha de detalle

- **RF-26.** EL SISTEMA debe presentar el indicador NFPA 704 como cuatro
  bloques compactos uniformes de 20×20 px con radio de 4 px, separados entre
  sí por 2 px, con contraste AA en sus textos, conservando los colores
  estándar con dato, los neutros de ausencia adaptables y el orden de los
  cuatro cuadros (spec 003, RF-24). El texto de los bloques —dígitos de los
  niveles y letras del peligro específico— se fija en 12 px (el tamaño del
  nivel 4 de la escala de RF-5) en la monoespaciada con su peso 400, el único
  servido, sin negrita sintética: es la excepción explícita y declarada al
  peso del nivel 4, análoga a la excepción monoespaciada de la spec 005. El
  peligro específico se muestra en su bloque con un máximo de 2 caracteres
  visibles y sin elipsis dentro del bloque —el recorte anterior de 4
  caracteres más «…» es geométricamente imposible en 20×20 px con el mínimo
  de 12 px de la escala—, y su texto completo permanece en el tooltip y en la
  descripción accesible (RF-27), sustituyendo el truncado de la spec 003
  (RF-24). El mismo tamaño uniforme se usa en la tabla y en la ficha.
- **RF-27.** EL SISTEMA debe mostrar al pasar el puntero sobre el indicador un
  tooltip descriptivo con separador «·» que nombra siempre los tres niveles
  (los ausentes como «sin dato») y añade « · Específico: …» —con el texto
  completo del peligro específico— solo cuando el registro lo tiene, con el
  formato confirmado: «Salud: 1 · Inflamabilidad: 0 · Reactividad: 0 ·
  Específico: W»; sin dato específico, el tooltip nombra solo los tres
  niveles, sin ruido. La descripción accesible del componente es ese mismo
  texto, sustituyendo la descripción de cuatro campos de las specs 002, 003 y
  005 (RF-10 y RNF-4 de esta última) cuando el peligro específico está
  ausente. SI el registro no tiene ningún dato NFPA, ENTONCES se mantiene el «—»
  único con nombre accesible «NFPA 704 sin datos» de la spec 005 (RF-10).
- **RF-28.** CUANDO se abre la ficha de detalle de un registro, EL SISTEMA
  debe mostrar primero un resumen rápido con el nombre, la fórmula (solo
  reactivos, solo si existe) y el stock actual acompañado de su insignia de
  alerta solo si aplica; con registros sin datos NFPA no se muestra ningún
  indicador en el resumen. El resumen usa la escala tipográfica (nombre en
  nivel de título del diálogo, fórmula en monoespaciada, stock con cifras
  tabulares) y no provoca desplazamiento horizontal a 375 px.
- **RF-29.** SI el registro es bibliográfico, ENTONCES el resumen rápido debe
  degradar con elegancia: muestra el título y el campo secundario que aplique
  (autor o categoría) y omite fórmula, stock e insignia de alerta, sin huecos
  vacíos ni literales técnicos.
- **RF-30.** Debajo del resumen rápido, EL SISTEMA debe presentar todos los
  campos del registro en una cuadrícula de dos columnas con divisores
  horizontales muy finos entre filas de campos, **sin bordes de caja alrededor
  de las secciones**, conservando la organización de datos de la spec 005
  (RF-8): campos por sección, ocultación de las secciones sin ningún dato
  salvo «Identificación», «Sin dato» para campos ausentes dentro de secciones
  visibles y ningún dato presente oculto. La petición explícita del usuario de
  resumen rápido más cuadrícula completa prevalece aquí sobre la regla de
  «cada hecho una vez por página». En 375 px la cuadrícula puede colapsar a
  una columna sin desplazamiento horizontal.

### Conservación funcional

- **RF-31.** EL SISTEMA debe conservar sin cambios la lógica y el
  comportamiento de la consulta, la gestión, la escritura, la bitácora, la
  importación/exportación y las validaciones de las specs 002 a 005: esta spec
  solo cambia la presentación. En particular, el chip/popover del responsable
  y la ficha reorganizada son capa de presentación sobre las mismas funciones
  puras y handlers existentes.

## Requisitos no funcionales

- **RNF-1.** Todas las pantallas deben funcionar en la Raspberry Pi 4 (ARM64,
  2 GB) de la red local, sin Docker, sin servicios externos ni conexión a
  internet en producción: las fuentes se sirven en self-hosting como assets
  estáticos locales de la aplicación (Reflex) —Inter en pesos 400, 500 y 600 y
  JetBrains Mono en peso 400, archivos `woff2` con subconjunto `latin`, sin
  CDN y con un peso total de los cuatro archivos no superior a 200 KB—, sin
  añadir dependencias nuevas en `pyproject.toml`.
- **RNF-2.** La interfaz debe cumplir WCAG AA en modo claro y en modo oscuro:
  la matriz mínima de contraste de las specs 003 y 005 se mantiene y todo
  token nuevo o reajustado (incluidos los neutros fríos que sustituyen al
  blanco puro) define valores para ambos modos cumpliéndola. Se añaden a la
  matriz los pares de esta spec: texto de nivel 4 (12 px, encabezados y
  metadatos apagados) sobre `fondo_pagina` y `superficie`; texto e iconos del
  chip y del botón de tema sobre su fondo en ambos estados; texto del popover
  (opciones, campo, botón) sobre su fondo; el texto de los bloques del
  indicador NFPA 704 de 20×20 px (dígitos de los niveles y letras del peligro
  específico) sobre sus colores estándar y sobre los neutros de ausencia; y
  separadores/divisores finos frente a su fondo al menos a 3:1 cuando delimitan
  contenido. Foco visible y estados accesibles existentes sin regresión.
- **RNF-3.** La interfaz debe seguir siendo utilizable de 375 px a 1280 px sin
  desplazamiento horizontal de la página en ambos modos, incluidos la ficha
  con resumen y cuadrícula, el popover del responsable abierto dentro del
  cajón móvil a 375 px, y la cabecera móvil con los logos escalados; las áreas
  táctiles miden al menos 44×44 px en móvil y existe exactamente una instancia
  visible y accesible del botón de tema por ancho de ventana.
- **RNF-4.** Sin desplazamientos de contenido (layout shift): la carga de las
  fuentes es no bloqueante (con `font-display: swap` o equivalente y una
  pila de respaldo de métrica compatible o compensación de alturas), de modo
  que el intercambio de fuente no desplaza contenido medible ni deja texto
  ilegible; el esqueleto sin salto de la spec 005 (RF-12, RF-18) se mantiene
  con la escala tipográfica y los tamaños nuevos; y la transición del botón
  de tema no desplaza ni redimensiona elementos. El plan debe concretar
  necesariamente la pila de respaldo de las fuentes (por ejemplo,
  `system-ui` y las monoespaciadas del sistema) y la opción elegida entre
  pila de métrica compatible o compensación de alturas del esqueleto, sin
  dejar ninguna de las dos implícita.
- **RNF-5.** Todo el texto visible y accesible debe estar en español, incluidos
  los tooltips y nombres accesibles nuevos («Cambiar a modo oscuro», «Cambiar
  a modo claro», «Responsable activo: …», «Sin responsable», «Agregar», el
  tooltip del NFPA 704 y los textos del popover); sin literales técnicos ni
  trazas.
- **RNF-6.** Sin cambios de lógica de negocio, esquema, base de datos, seed ni
  formatos de datos aprobados: no se modifican `models.py`, `db.py`,
  `ingesta/*`, `persistencia.py`, `scripts/seed_excel.py` ni el Excel original
  (huella intacta); la base de datos real no se toca durante el desarrollo ni
  la validación (copias aisladas) y las pruebas nunca la usan. El chip/popover
  del responsable y la ficha con resumen son capa de presentación sobre las
  funciones puras existentes y no cuentan como cambio de lógica de negocio.
- **RNF-7.** `uv run pytest -q` debe quedar en verde con al menos las 895
  pruebas existentes más las nuevas; las aserciones afectadas por el
  refinamiento pueden adaptarse sin debilitar la cobertura ni el aislamiento:
  se declaran como adaptaciones conocidas `tests/test_pulido_interfaz.py`
  (selector de tema, alta de responsable apilada, celdas, ficha, KPI),
  `tests/test_trazabilidad_005.py`, `tests/test_tema_tokens.py`,
  `tests/test_tema_contraste.py` y `tests/test_tema.py` (tokens, valores de
  paleta y pares nuevos), `tests/test_formatos.py` (tooltip y bloques NFPA) y
  las matrices de trazabilidad de 002–005, conservando los nombres de prueba
  existentes. La prueba de aislamiento de componentes
  (`tests/test_componentes_aislamiento.py`) sigue en verde sin relajarse.
  Toda lógica pura nueva (escala tipográfica, derivación de variantes de
  acento, textos del chip y del botón de tema, migración de «sistema») tiene
  pruebas propias verificables sin renderizar componentes.
- **RNF-8.** La dirección visual debe ser deliberada (skills `frontend-design`
  y `deslop-ui`), anclada al dominio del inventario de laboratorio: jerarquía
  por tamaño y peso tipográfico primero y color solo con significado; copy
  esencial con botones que nombran la acción exacta; un solo botón primario
  lleno por vista y por diálogo abierto (spec 005, RF-2); bordes mínimos y
  nunca anidados; sin emojis, degradados, brillos ni pulsos; movimiento solo
  como respuesta a la acción del usuario (la transición del botón de tema,
  250–300 ms) y respetando `prefers-reduced-motion`; controles hermanos con
  misma altura/radio/alineación; monoespaciada solo para texto literal de
  máquina; y la audacia concentrada en un solo elemento por vista (el acento
  institucional), con el resto disciplinado en neutros.
- **RNF-9.** El rendimiento no degrada los umbrales de las specs 002 y 004:
  primera tabla visible en menos de 3 s, cambios de búsqueda, filtro o página
  en menos de 500 ms, debounce de 300 ms o menos, escrituras en menos de
  500 ms; las fuentes se sirven como assets estáticos locales sin bloquear el
  primer render; el cambio de tema se refleja en menos de 500 ms sin recargar
  ni releer la base de datos.
- **RNF-10.** Debe existir evidencia de validación con Chrome real vía CDP
  (el MCP `chrome-devtools` no es operativo en este entorno) en
  `specs/006-refinamiento-visual/validacion-chrome-devtools.md` con claves
  `E-REF-01`, `E-REF-02`, … y capturas, en escritorio (1280 px o más) y móvil
  (375 px), en modo claro y oscuro, que documente explícitamente: 0 errores de
  consola JavaScript; `document.documentElement.scrollWidth <=
  window.innerWidth` en todas las vistas, con la ficha abierta y con el
  popover del responsable abierto dentro del cajón móvil; contraste AA de los
  pares nuevos y existentes en ambos modos; la escala tipográfica de 4 niveles
  medida en navegador; el ritmo de 4 px (muestreo de gaps y paddings) y la
  ausencia de valores mágicos en los componentes auditados; la altura (36 px),
  radio y alineación uniformes de los controles hermanos en escritorio y su
  altura visual de 44 px en móvil; los
  logos a 48 px en escritorio con `object-fit: contain` y su escala móvil; el
  chip y el popover en escritorio (apertura hacia arriba, cambio de
  responsable, alta con éxito y con error) y en 375 px dentro del cajón; el
  botón de tema con su animación de 250–300 ms y su comportamiento sin
  animación con `prefers-reduced-motion` activado; la migración de un
  «sistema» previamente guardado (resolución inicial única y consolidación
  binaria); el indicador NFPA de 20×20 px con su separación de 2 px entre
  bloques, su tooltip «·» y el muestreo del truncado visible del peligro
  específico a 2 caracteres (por ejemplo, «Corrosivo» mostrado como «Co»); la
  ficha con resumen rápido y cuadrícula de dos columnas para un
  reactivo completo, un registro bibliográfico y un registro sin datos NFPA;
  y el resultado de `uv run pytest -q`. El documento declara con honestidad
  las limitaciones del entorno (por ejemplo, móvil emulado sin gestos
  táctiles).

## Casos límite

- **«Sin responsable» activo:** el chip muestra el icono de usuario en el
  avatar y el texto «Sin responsable»; el popover lista «Sin responsable» como
  opción marcada y el alta sigue disponible; las escrituras bloqueadas
  mantienen el aviso de la spec 004, ahora dentro del flujo del popover y sin
  desplazar contenido.
- **Responsable con nombre largo:** elipsis de una línea en el chip y en las
  opciones del popover, con el nombre completo en `title`/nombre accesible;
  sin desbordes ni saltos de altura.
- **Popover en móvil 375 px dentro del cajón:** se abre por encima del
  contenido del cajón sin desbordes ni scroll horizontal, sin cerrar el cajón
  y con áreas táctiles de al menos 44×44 px; el cierre con Escape o clic fuera
  devuelve el foco al chip.
- **Registro sin datos NFPA:** la tabla muestra el «—» único con nombre
  accesible «NFPA 704 sin datos»; la ficha oculta su sección «Seguridad NFPA
  704» y el resumen rápido no muestra ningún indicador; el filtro y la
  exportación de riesgo alto se comportan como hasta ahora.
- **Registro bibliográfico:** el resumen rápido degrada con elegancia (título
  y campo secundario, sin fórmula ni stock ni insignia); la ficha no muestra
  las secciones que no aplican y la cuadrícula de dos columnas se mantiene
  para sus campos.
- **`prefers-reduced-motion` activado:** el botón de tema cambia el modo
  instantáneamente, sin rotación, escala ni fundido; ninguna otra pieza de la
  interfaz anima.
- **Primer render sin destello:** con una preferencia guardada (claro u
  oscuro), el script inicial del `<head>` aplica el tema antes del primer
  pintado; con valor ausente, inválido o «sistema» heredado, la resolución
  inicial única se aplica igualmente antes del primer pintado; en ningún caso
  hay destello de tema incorrecto ni texto ilegible durante la carga de las
  fuentes, y con almacenamiento bloqueado el tema se aplica en memoria durante
  la sesión.
- **Modo «sistema» previamente guardado al migrar:** en el primer render la
  resolución inicial única lo convierte según `prefers-color-scheme` en claro
  u oscuro y lo consolida (guardándolo si el almacenamiento lo permite), sin
  errores ni valores inválidos visibles; «Sistema» deja de ser alcanzable y el
  botón solo alterna entre claro y oscuro.
- **Cambio de preferencia del sistema operativo con la aplicación abierta:**
  no altera el modo activo (ya no existe el estado «Sistema» ni el seguimiento
  en vivo de la spec 003); solo el botón cambia el tema.
- **Navegador sin detección de preferencia de color:** la resolución inicial
  única termina en modo claro; el usuario puede alternar a oscuro con el
  botón.
- **Reactivo con NFPA parcial o con peligro específico:** el indicador muestra
  los bloques con dato y los neutros de ausencia en los demás; el tooltip
  nombra siempre los tres niveles (los ausentes como «sin dato») y añade
  « · Específico: …» con el texto completo solo cuando existe; sin dato
  específico no aparece ruido adicional.
- **Peligro específico largo que no cabe en el bloque:** el bloque muestra
  como máximo sus 2 primeros caracteres, sin elipsis (por ejemplo,
  «Corrosivo» se muestra como «Co»); el texto completo permanece en el
  tooltip y en la descripción accesible, y el bloque no desborda ni cambia de
  tamaño.
- **Lista de responsables vacía:** el popover muestra solo «Sin responsable»
  marcada y el campo de alta; sin opciones huérfanas ni estados raros.
- **Alta de responsable con error de validación:** el mensaje en español
  aparece dentro del popover junto al campo, el popover permanece abierto, el
  foco vuelve al campo y el chip no cambia.
- **Cambiar de tema con ficha, cajón o popover abiertos:** se repintan con el
  modo nuevo sin cerrarse ni recargar (spec 003); el popover conserva su
  contenido y su anclaje al chip.
- **Logo ausente o fallido:** el texto de respaldo institucional se muestra
  legible con contraste AA a la escala nueva, sin romper la cabecera ni el
  cajón (fallback de `marca` se conserva).
- **Contador KPI en 0 o sin datos:** se alinea con cifras tabulares en 20 px
  sin saltos de layout; la tarjeta mantiene su estado accesible.
- **Fórmula o nombre muy largo en el resumen rápido:** se ajusta o recorta con
  elipsis sin desbordar el diálogo a 375 px, con el valor completo accesible.
- **Nombre de responsable que empieza con minúscula o espacio:** la inicial
  del avatar se muestra en mayúscula; un nombre vacío no llega al chip porque
  la validación de la spec 004 lo impide.

## Fuera de alcance

- Cambios de lógica de negocio, de esquema, de base de datos, de gramáticas o
  de los formatos de datos aprobados (consulta, gestión, escritura, bitácora,
  importación/exportación, seed); esta spec es solo capa visual.
- Cambios en puertos, `rxconfig.py`, infraestructura, red o despliegue; Docker
  sigue prohibido.
- Nuevas dependencias en `pyproject.toml` (paquetes, iconsets o librerías de
  fuentes): las fuentes se entregan como assets locales y cualquier opción que
  exija dependencia nueva debe marcarse como duda, no implementarse.
- Modificar los archivos de logo, añadir variantes para modo oscuro o cambiar
  los textos institucionales de marca (solo se añade el color de acento a la
  configuración de marca y se agranda su presentación CSS).
- Eliminar o degradar las cuatro tarjetas KPI de Reactivos (siguen como
  filtros clicables activos) y los formatos de datos con «·» aprobados.
- Nuevas funcionalidades: autenticación, roles, notificaciones, nuevas
  columnas o filtros, sincronización de filtros con la URL, exportación a PDF,
  multi-idioma o temas adicionales (alto contraste, sepia).
- Sincronización de la preferencia de tema o del responsable activo entre
  navegadores, dispositivos o usuarios, o su almacenamiento en el servidor o
  la base de datos.
- Animaciones decorativas más allá de la transición del botón de tema
  (respuestas de hover/foco ya validadas se conservan), glows, degradados o
  parallax.

## Criterios de finalización

1. El módulo de tema consolidado expone tokens de color, radios, escala de
   espaciado y pila tipográfica como variables CSS en la raíz del documento;
   el acento institucional único se define en la configuración de marca y sus
   variantes cumplen AA en ambos modos; las vistas y componentes de aplicación
   consumen tokens y no contienen valores mágicos repetidos, con las
   excepciones declaradas de RF-3 (RF-1 a RF-3).
2. Toda la interfaz usa Inter (400/500/600) y JetBrains Mono (400) servidas en
   self-hosting (`woff2`, subconjunto `latin`, assets estáticos de la
   aplicación) con exactamente los cuatro niveles de la escala tipográfica
   (22/20/14/12 px; títulos y contadores KPI en peso 600, `tabular-nums` en
   KPIs y `-0.02em` en títulos), y la monoespaciada queda reservada a
   fórmulas, códigos de etiqueta y el texto de los bloques del indicador
   NFPA 704 (dígitos de los niveles y letras del peligro específico); sin CDN
   ni dependencias nuevas (RF-4 a RF-6, RNF-1).
3. La paleta es neutra fría en ambos modos y ningún token toma blanco puro
   (`#FFFFFF`) como fondo o superficie ni negro puro (`#000000`) como fondo,
   superficie o texto (el blanco como color de texto sigue permitido), con la
   exención de los colores estándar NFPA 704 —incluido el fondo blanco del
   peligro específico con dato—; el único color no semántico es el acento
   institucional en botón primario, KPI activo, navegación activa,
   interruptor marcado y opción resaltada de selector (RF-2); ámbar y
   rojo solo en «Stock bajo», «Agotado»/confirmación destructiva y NFPA
   (RF-7 a RF-9, RNF-2).
4. El espaciado usa múltiplos de 4 px; el bloque de filtros respira sobre el
   fondo sin caja enmarcadora ni bordes anidados; buscador, selector de
   ubicación, «Nuevo», «Importar .xlsx» y «Exportar .xlsx» comparten 36 px de
   altura, radio de 6 px y alineación en escritorio y 44 px de alto visual
   (objetivo táctil completo) en móvil, y la fila chip + botón de tema
   comparte 36 px en escritorio y 44 px en móvil; los logos miden 48 px en
   escritorio con `object-fit: contain` y escala proporcional en móvil
   (RF-10 a RF-14, RNF-3).
5. El formulario fijo de responsable desaparece: el chip de perfil (avatar con
   inicial o icono de usuario, nombre, chevron) vive al pie de la barra lateral
   y del cajón, y su popover no modal permite cambiar de responsable en un
   clic, marca el activo y da de alta nombres con el campo corto + «Agregar»
   secundario compacto en la misma fila, dentro del mismo popover, con el
   comportamiento funcional de la spec 004 intacto, apertura hacia arriba sin
   cortarse en escritorio, funcionamiento limpio a 375 px dentro del cajón y
   accesibilidad completa (nombres accesibles, `aria-expanded`, apertura sin
   mover el foco, Escape, foco devuelto, errores junto al campo)
   (RF-15 a RF-20).
6. El selector de tres botones desaparece: el botón sol/luna alterna claro y
   oscuro con transición de 250–300 ms (instantánea con
   `prefers-reduced-motion`), con icono, `aria-label` y tooltip del modo
   destino, junto al chip al pie de la barra lateral y del cajón, exactamente
   una instancia por ancho; la preferencia es binaria claro/oscuro sin estado
   «Sistema», con persistencia, arranque sin destello, tolerancia a
   almacenamiento bloqueado y resolución inicial única de valores ausentes,
   inválidos o «sistema» heredados según RF-24, y el cambio de tema conserva
   el contexto (RF-21 a RF-25).
7. El indicador NFPA 704 muestra cuatro bloques uniformes de 20×20 px con
   radio de 4 px y separación de 2 px, texto de bloque a 12 px en
   monoespaciada 400, contraste AA, tooltip con separador «·» (los tres
   niveles siempre y «Específico» solo con dato), descripción accesible
   idéntica al tooltip y peligro específico visible con un máximo de 2
   caracteres sin elipsis; sin datos NFPA se mantiene el «—» único (RF-26,
   RF-27).
8. La ficha de detalle abre con el resumen rápido (nombre, fórmula y stock +
   insignia solo si aplica; degradación elegante en bibliográficos y sin
   indicador sin NFPA) seguido de todos los campos en cuadrícula de dos
   columnas con divisores finos y sin cajas por sección, conservando la
   organización de secciones y la ocultación de secciones vacías de la spec
   005, sin scroll horizontal a 375 px (RF-28 a RF-30).
9. `uv run pytest -q` está en verde con al menos 895 pruebas, con las
   aserciones adaptadas sin debilitar cobertura ni aislamiento, pruebas
   propias para toda lógica pura nueva y la prueba de aislamiento intacta
   (RF-31, RNF-7).
10. La verificación con Chrome real vía CDP documenta con claves `E-REF-*` y
    capturas, en escritorio (1280 px) y móvil (375 px) y en ambos modos, todos
    los escenarios de RNF-10 (consola limpia, sin scroll horizontal con ficha
    y popover abiertos, contraste AA, escala tipográfica, ritmo de 4 px,
    controles uniformes, logos, chip/popover, botón de tema con y sin
    `prefers-reduced-motion`, migración de «sistema», NFPA y ficha), con las
    limitaciones del entorno declaradas con honestidad (RNF-10).
11. La integridad queda acreditada: base de datos real y Excel original
    intactos (huellas verificadas, sin WAL/SHM residuales), sin dependencias
    nuevas, sin Docker, y sin dudas abiertas pendientes (RNF-1, RNF-6).

## Dudas abiertas

No hay dudas abiertas. Las seis dudas planteadas quedaron cerradas con las
respuestas del usuario del 2026-12-31 e integradas en la spec: (1) fuente
sans-serif **Inter** y monoespaciada **JetBrains Mono** (RF-4, RF-6);
(2) radio de control único de **6 px** (RF-12, Definiciones); (3) el modo
«Sistema» **desaparece por completo** y el botón alterna binario claro/oscuro,
con resolución inicial única y consolidación del valor heredado «sistema»
(RF-21, RF-24, Definiciones «Resolución inicial única»); (4) fuentes
self-hosted confirmadas como assets locales `woff2` (Inter 400/500/600,
JetBrains Mono 400, subconjunto `latin`) gestionadas como assets estáticos de
Reflex, sin CDN ni dependencias nuevas (RF-4, RNF-1); (5) logos de **48 px**
en escritorio (RF-13); y (6) el tooltip NFPA nombra **«Específico» solo
cuando hay dato**, con el formato «Salud: 1 · Inflamabilidad: 0 ·
Reactividad: 0 · Específico: W» (RF-27).

Corrección tras el QA del revisor (2026-12-31, veredicto «cambios necesarios
en spec»): integradas tres decisiones nuevas del usuario — el acento se
**mantiene en los estados activos funcionales** (interruptor marcado de los
filtros y opción resaltada de selector; RF-2), los controles usan **44 px de
alto visual en móvil** y la fila chip + botón de tema **36/44 px**
(RF-12, Definiciones), y se confirma el **peso 600** para los contadores KPI
sin añadir un cuarto `woff2` (Definiciones) — junto con las correcciones del
informe: geometría y truncado del NFPA (texto a 12 px mono 400, específico
visible máximo 2 caracteres sin elipsis; RF-26), derogaciones de 005 RF-13 y
de la descripción accesible NFPA (002/003/005; Contexto, RF-27), enumeración
del acento decidible (RF-2), alcance unificado del blanco/negro puros con
exención NFPA (RF-7, criterio 3), separación de 2 px entre bloques NFPA
(RF-3, RF-26), variante secundaria compacta del «Agregar» del popover
(RF-17), cota de 200 KB para las fuentes (RNF-1), niveles tipográficos para
textos sin rol (RF-5), apertura del popover sin mover el foco (RF-20) y
remisión obligatoria al plan de la pila de respaldo y la estrategia
anti-salto (RNF-4).
