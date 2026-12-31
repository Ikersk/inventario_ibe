# Spec 003 — Modo claro y modo oscuro con selector de tema

Estado: implementada

## Contexto y objetivo

La spec 002 dejó construida la interfaz web de consulta del inventario del Laboratorio de
Biofísica (IBE - UCV): barra lateral y barra superior móvil, tarjetas KPI, búsqueda y filtros,
tabla paginada y ficha modal. Toda esa interfaz tiene hoy una apariencia clara fija: los
colores están definidos directamente en los componentes y páginas, y el selector de ubicación
se forzó explícitamente a superficie clara para que no heredara el modo oscuro del sistema
operativo, porque el modo oscuro todavía no existía.

Los usuarios consultan el inventario en el laboratorio, a veces con poca luz o en pantallas
configuradas en modo oscuro, y el brillo de una interfaz siempre clara resulta incómodo y
contradice la preferencia del sistema. El objetivo de esta spec es **ofrecer un modo claro,
un modo oscuro y un modo sistema mediante un selector visible en escritorio y móvil**, de
forma que toda la interfaz —incluidos la ficha modal, el panel lateral desplegable de móvil,
las tarjetas KPI, los filtros, el selector de ubicación y la tabla— use la paleta del modo
activo, sin cambiar los datos, la lógica de consulta ni la identidad institucional.

La preferencia se guarda en el navegador, no requiere cuenta, servidor ni base de datos, y
la aplicación debe seguir funcionando sin conexión a internet en la Raspberry Pi 4 de 2 GB.
El indicador NFPA 704 conserva sus colores estándar en ambos modos; solo sus neutros de
ausencia se adaptan al tema. La apariencia y la accesibilidad (contraste AA, foco visible,
nombres accesibles en español y ausencia de desplazamiento horizontal a 375 px) deben
cumplirse en los dos modos. La spec 004 (CRUD, bitácora, responsable activo,
`extensible_select` e importación/exportación) es futura y no se implementa aquí.

## Usuarios

- **Personal del laboratorio.** Docentes, investigadores, estudiantes y técnicos que
  consultan el inventario desde navegadores de escritorio o teléfonos móviles de la red
  local, sin iniciar sesión. Quiere elegir el tema que le resulte cómodo y que su elección se
  recuerde al volver.
- **Administrador del laboratorio.** Mantiene el despliegue y la identidad institucional;
  necesita que el cambio de tema no altere los datos, la configuración de red ni los logos y
  textos de marca.
- **Desarrollador de Farmacia (USM) (usuario indirecto).** Reutilizará el indicador NFPA y
  el contenedor de tabla en otro sistema; esos componentes deben seguir siendo autónomos y
  adaptarse al tema sin arrastrar la lógica del inventario.

## Historias de usuario

- HU-1. Como personal del laboratorio, quiero elegir entre modo claro, modo oscuro y modo
  sistema desde un selector visible, para usar la interfaz cómodamente según la luz del lugar
  y mi preferencia.
- HU-2. Como personal del laboratorio, quiero que la aplicación use por defecto la
  preferencia de tema de mi navegador o sistema operativo, para no tener que configurarla en
  cada visita.
- HU-3. Como personal del laboratorio, quiero que mi elección de tema se recuerde al recargar
  la página o volver a abrirla en el mismo navegador, sin crear cuenta ni depender del
  servidor.
- HU-4. Como personal del laboratorio, quiero que el selector esté a mano en el ordenador y
  en el teléfono móvil sin estorbar la navegación ni provocar desplazamiento horizontal.
- HU-5. Como personal del laboratorio, quiero que toda la interfaz sea legible con contraste
  AA en ambos modos, incluidas la ficha, el panel desplegable de móvil, los filtros y el
  desplegable de ubicación, para leer los datos sin esfuerzo.
- HU-6. Como personal del laboratorio, quiero que el indicador NFPA 704 mantenga sus colores
  estándar en ambos modos para reconocer el riesgo de un vistazo.
- HU-7. Como personal del laboratorio, quiero que cambiar de tema no pierda mis filtros,
  búsqueda, página ni la ficha abierta, ni haga esperar a que se recarguen los datos.
- HU-8. Como administrador del laboratorio, quiero que la paleta del tema esté centralizada
  para que cualquier ajuste o pieza nueva herede el tema sin retocar componente a componente,
  sin tocar datos, red ni identidad.
- HU-9. Como desarrollador de Farmacia (USM), quiero que el indicador NFPA y el contenedor
  de tabla sigan siendo reutilizables y se adapten al tema sin depender de la lógica del
  inventario.

## Definiciones

- **Modo claro:** apariencia de superficies claras y texto oscuro con contraste AA; es la
  apariencia que la interfaz muestra hoy.
- **Modo oscuro:** apariencia de paleta neutra sobria tipo slate, con fondos y superficies
  gris-azulado oscuro, texto claro y el azul de acento actual ajustado para cumplir la matriz
  de contraste AA sobre fondo oscuro. La guía «slate» orienta el tono, pero prevalece el
  cumplimiento de la matriz de contraste de RNF-2 en ambos modos.
- **Modo sistema:** el modo activo sigue la preferencia de color del navegador o del sistema
  operativo: claro si prefiere claro y oscuro si prefiere oscuro. Si la preferencia del
  sistema cambia mientras la aplicación está abierta, el modo efectivo se actualiza sin
  recargar.
- **Modo activo:** el modo que se está pintando en pantalla (`claro` u `oscuro`), que en
  estado «Sistema» resulta de la preferencia del navegador o sistema operativo.
- **Selector de tema:** control segmentado de tres opciones mutuamente excluyentes en orden
  «Claro», «Oscuro», «Sistema»; semánticamente es un grupo de botones de opción
  (`role="radiogroup"` con `aria-label="Tema de la interfaz"` y tres `role="radio"` con
  `aria-checked`). En escritorio muestra las tres opciones con texto visible; en móvil usa
  una versión compacta de tres iconos (sol, luna y monitor) con nombre accesible en español,
  `aria-hidden="true"` en el icono y `title`/tooltip.
- **Preferencia guardada:** estado elegido en el selector (Claro, Oscuro o Sistema) que se
  intenta persistir en el almacenamiento local del navegador; es propia de cada navegador o
  perfil y no se guarda en el servidor ni en la base de datos.
- **Preferencia inválida:** valor almacenado que no es uno de los tres estados reconocibles;
  se ignora y el selector queda en «Sistema», sin error visible.
- **Almacenamiento bloqueado:** situación en la que el navegador impide leer o escribir el
  almacenamiento local; la elección se aplica en memoria durante la sesión actual, sin
  errores visibles, y al recargar se vuelve a «Sistema».
- **Paleta / tokens de tema:** conjunto centralizado y cerrado de colores semánticos con
  valor para el modo claro y para el modo oscuro. Vive en un módulo puro sin `rx` que genera
  variables CSS; el nombre exacto del módulo y de las variables se decide en el plan. Las
  variables se aplican en la raíz del documento (`html`/`:root`) para que alcancen a toda la
  interfaz y a los portales de Radix.
- **Token semántico:** cada uno de los roles de color de la lista cerrada de la tabla
  siguiente; los componentes y páginas consumen estos roles según el modo activo.
- **Excepción de aislamiento para componentes reutilizables:** los componentes reutilizables
  (`nfpa_badge`, `data_table_shell`, `marca`) pueden consumir variables CSS de la paleta como
  cadenas `var(--token, valor_de_reserva)`, sin importar el módulo de paleta ni el estado, la
  consulta, los modelos o las páginas del inventario; `marca` sigue importando únicamente
  `branding`.
- **Contraste AA:** nivel AA de WCAG 2.1: al menos 4.5:1 para texto normal y al menos 3:1
  para texto grande, componentes de interfaz e indicadores de foco; se comprueba con la
  matriz mínima de RNF-2 en ambos modos.
- **Colores estándar NFPA 704:** azul para salud, rojo para inflamabilidad, amarillo para
  reactividad y blanco para peligro específico; son invariantes en ambos modos cuando el
  cuadro tiene dato presente.
- **Neutros del indicador NFPA:** tokens de fondo, texto y borde de ausencia
  (`nfpa_ausente_fondo`, `nfpa_ausente_texto`, `nfpa_ausente_borde`) que usan todos los
  cuadros sin dato, incluido el de peligro específico ausente, y que se adaptan al modo
  activo.
- **Placa de logos:** área segura de fondo claro neutro (`placa_logos_fondo`) situada
  únicamente detrás de los logos institucionales en modo oscuro para garantizar su
  visibilidad; en modo claro los logos se muestran como están hoy.
- **Pie de la barra lateral:** parte inferior de la barra lateral fija de escritorio, tras la
  navegación, con el selector de tema y el subtítulo institucional; visible sin desplazarse
  en un viewport de 1280×800.
- **Barra superior de móvil:** barra fija actual para anchos de 768 px o menos que contiene
  los logos institucionales, el selector compacto de tema y el botón «Menú», con altura
  definida y desplazamiento del contenido ajustado para no taparlo.
- **Elementos fuera del flujo principal (portales):** elementos que se renderizan fuera del
  árbol visual principal: ficha modal de detalle, panel lateral desplegable de móvil (drawer)
  y panel desplegable del selector de ubicación.
- **Tokenización del tema:** condición de que ningún componente ni página contenga colores
  fijos de un solo modo (salvo los colores estándar NFPA), sino referencias a la paleta.
- **Evidencia de validación:** documento `specs/003-modo-claro-oscuro/validacion-chrome-devtools.md`
  con claves de evidencia `E-TEMA-01`, `E-TEMA-02`, … y capturas que registran las
  comprobaciones en navegador para el modo claro y el modo oscuro en escritorio y móvil.

### Lista cerrada de tokens de tema y su uso

| Token | Uso en la interfaz |
|---|---|
| `fondo_pagina` | Fondo general de la página y del contenido |
| `superficie` | Fondo de barra lateral, barra superior, tarjetas KPI inactivas, campos, botones neutros, ficha modal y drawer |
| `superficie_alterna` | Fondo de las filas alternas de la tabla |
| `superficie_hover` | Fondo de filas, opciones y controles al pasar el puntero |
| `texto_principal` | Textos principales, títulos, celdas y valores |
| `texto_secundario` | Subtítulos, etiquetas de bloque, conteos secundarios y textos de apoyo |
| `texto_atenuado` | Marcadores de posición (placeholder) y textos atenuados |
| `borde` | Bordes de separadores, celdas, bloques de ficha y controles de bajo énfasis |
| `borde_fuerte` | Bordes de campos, selector de ubicación, paginación, cabecera de tabla y controles activos |
| `acento` | Azul de acento para acciones primarias, estados activos, enlaces e indicadores |
| `acento_fuerte` | Variante fuerte del acento para texto y bordes activos sobre `acento_suave` |
| `acento_suave` | Fondo de navegación y tarjeta KPI activas y de opción resaltada |
| `texto_sobre_acento` | Texto e iconos sobre `acento` (por ejemplo botones primarios) |
| `anillo_foco` | Contorno de foco visible (`:focus-visible`) del selector, tarjetas, filas, botones, campos e interruptor |
| `deshabilitado_fondo` | Fondo de controles deshabilitados |
| `deshabilitado_texto` | Texto e iconos de controles deshabilitados |
| `deshabilitado_borde` | Borde de controles deshabilitados |
| `overlay` | Fondo translúcido (backdrop) de ficha modal y drawer |
| `estado_vacio_fondo` | Fondo de los estados vacío y sin resultados |
| `estado_vacio_borde` | Borde del estado vacío y sin resultados |
| `estado_vacio_texto` | Texto del estado vacío y sin resultados |
| `estado_error_fondo` | Fondo del aviso de error de lectura |
| `estado_error_borde` | Borde del aviso de error de lectura |
| `estado_error_texto` | Texto del aviso de error de lectura |
| `portal_fondo` | Fondo del panel desplegable del selector de ubicación y de su disparador, y de los portales en general |
| `nfpa_ausente_fondo` | Fondo gris neutro de cualquier cuadro NFPA sin dato |
| `nfpa_ausente_texto` | Texto `—` de los cuadros NFPA sin dato |
| `nfpa_ausente_borde` | Borde de los cuadros NFPA sin dato |
| `placa_logos_fondo` | Fondo claro neutro de la placa situada solo detrás de los logos institucionales en modo oscuro |

No existe un token «aviso» genérico: los avisos de estado vacío y de error se cubren con
`estado_vacio_*` y `estado_error_*`. Los valores concretos de cada token para ambos modos se
fijan en el plan y la evidencia mide los pares resueltos en navegador.

## Requisitos funcionales

### Selector de tema, estados y persistencia

- **RF-1.** EL SISTEMA debe ofrecer un selector de tema segmentado con tres opciones
  mutuamente excluyentes, presentadas en este orden: «Claro», «Oscuro» y «Sistema».
- **RF-2.** EL SISTEMA debe mostrar «Sistema» como opción seleccionada por defecto cuando no
  existe preferencia guardada en el navegador.
- **RF-3.** MIENTRAS la opción seleccionada es «Sistema», EL SISTEMA debe aplicar el modo
  claro cuando el navegador o sistema operativo informa preferencia por claro y el modo
  oscuro cuando informa preferencia por oscuro; si el navegador no informa preferencia, debe
  aplicar el modo claro.
- **RF-4.** MIENTRAS la opción seleccionada es «Sistema», CUANDO la preferencia de color del
  navegador o sistema operativo cambia, EL SISTEMA debe actualizar el modo activo de toda la
  interfaz sin recargar la página.
- **RF-5.** CUANDO el usuario elige «Claro» u «Oscuro», EL SISTEMA debe aplicar ese modo con
  independencia de la preferencia del navegador o sistema operativo y dejar de seguirla hasta
  que el usuario vuelva a elegir «Sistema».
- **RF-6.** CUANDO el usuario selecciona una opción del selector, o CUANDO cambia la
  preferencia del sistema estando en «Sistema», EL SISTEMA debe actualizar de inmediato toda
  la interfaz ya renderizada, incluidos los portales abiertos (ficha modal, drawer y
  desplegable de ubicación), el propio selector y el texto de respaldo de logos, sin recargar
  la página. El selector situado detrás de un overlay no es clicable mientras el overlay está
  abierto y no es necesario duplicarlo dentro del modal ni del drawer.
- **RF-7.** EL SISTEMA debe guardar la opción elegida en el almacenamiento local del navegador
  al seleccionarla y restaurarla al recargar la página o cerrar y volver a abrir el navegador;
  la elección de «Sistema» también se guarda como tal, de modo que al recargar se vuelve a
  seguir la preferencia del sistema. La preferencia no debe viajar al servidor ni escribirse
  en la base de datos, y cada navegador o perfil conserva su propia elección.
- **RF-8.** SI no existe preferencia guardada o el valor guardado es inválido o está
  corrupto, ENTONCES EL SISTEMA debe mostrar «Sistema» como opción seleccionada, ignorar el
  valor inválido y no mostrar errores visibles al usuario.
- **RF-9.** SI el almacenamiento local está bloqueado o falla su lectura o escritura,
  ENTONCES EL SISTEMA debe aplicar la elección en memoria durante la sesión actual sin
  errores visibles, intentar guardar la preferencia al elegir una opción y, al recargar,
  comportarse como en el primer acceso con «Sistema» seleccionado.
- **RF-10.** CUANDO se recarga la página con una preferencia guardada en modo oscuro, EL
  SISTEMA debe aplicar el tema antes o durante el arranque de forma que no se perciba un
  destello visible de tema claro o mezclado en el primer pintado.
- **RF-11.** CUANDO cambia el modo activo (por selección del usuario o por cambio de la
  preferencia del sistema en estado «Sistema»), EL SISTEMA debe conservar la sección activa,
  la búsqueda, los filtros, la página y la ficha abierta si la hubiera, sin recargar la vista
  ni volver a leer el inventario.

### Ubicación, responsive y accesibilidad del selector

- **RF-12.** MIENTRAS el ancho de ventana es mayor que 768 px (escritorio), EL SISTEMA debe
  mostrar el selector completo con las tres opciones de texto «Claro», «Oscuro» y «Sistema»
  en el pie de la barra lateral fija. El orden de la barra lateral será: logos, título de la
  aplicación, navegación y, al pie, selector de tema y subtítulo institucional. En un viewport
  de 1280×800 el selector debe quedar visible sin desplazarse; si falta altura, la barra
  lateral puede hacer scroll interno sin desplazar la página.
- **RF-13.** MIENTRAS el ancho de ventana está entre 769 y 1279 px, EL SISTEMA debe mantener
  el layout de escritorio con el selector de tema en la barra lateral.
- **RF-14.** MIENTRAS el ancho de ventana es de 768 px o menos (móvil, incluido 375 px), EL
  SISTEMA debe mostrar en la barra superior fija, junto al botón «Menú», la versión compacta
  del selector: tres controles con iconos de sol (Claro), luna (Oscuro) y monitor (Sistema),
  en ese orden, con nombres accesibles en español, iconos `aria-hidden="true"` y
  `title`/tooltip. La barra superior tendrá altura definida y el desplazamiento del
  contenido se ajustará para que no quede tapado; a 375 px todo debe permanecer visible sin
  desplazamiento horizontal y cada control del selector debe tener un área táctil de al menos
  44×44 px.
- **RF-15.** EL SISTEMA debe mostrar y exponer en cada ancho de ventana exactamente una
  versión del selector a la vez: la completa en escritorio o la compacta en móvil. La versión
  no visible debe quedar fuera del árbol de accesibilidad y del orden de tabulación; el
  selector no se duplica dentro del drawer ni del modal.
- **RF-16.** EL SISTEMA debe exponer el selector como un grupo con `role="radiogroup"` y
  `aria-label="Tema de la interfaz"`, con tres opciones `role="radio"` que expongan su estado
  con `aria-checked` (una sola opción marcada). Cada opción debe tener nombre accesible en
  español: «Claro», «Oscuro» o «Sistema» (en escritorio visibles como texto; en móvil mediante
  nombre accesible, `title`/tooltip e icono `aria-hidden="true"`).
- **RF-17.** EL SISTEMA debe aplicar roving tabindex en el selector (solo la opción activa
  forma parte del orden de tabulación): las flechas del teclado mueven el foco entre opciones
  y seleccionan, Enter y Espacio seleccionan la opción enfocada, y la opción enfocada muestra
  un foco visible con contraste AA en ambos modos.
- **RF-18.** EL SISTEMA debe distinguir la opción seleccionada con al menos dos señales
  visuales (por ejemplo borde o fondo más marca o icono), no solo por color; CUANDO la
  preferencia es «Sistema», EL SISTEMA debe anunciar el modo efectivo (por ejemplo, texto o
  estado accesible «Modo activo: claro» o «Modo activo: oscuro»).

### Aplicación del tema, paleta y tokens

- **RF-19.** EL SISTEMA debe aplicar la paleta del modo activo a toda la interfaz: fondo de
  página, barra lateral, barra superior de móvil, panel lateral desplegable de móvil, el
  propio selector de tema, títulos de sección, tarjetas KPI (activas e inactivas), barra de
  búsqueda, selector de ubicación, interruptor de riesgo alto, botones de limpiar filtros y
  reintentar, tabla (cabecera, filas, alternancia, resaltado al pasar el puntero, bordes y
  paginación), mensajes de carga, error, inventario vacío y sin resultados, texto de
  respaldo de logos y ficha modal de detalle.
- **RF-20.** EL SISTEMA debe aplicar la paleta del modo activo a los elementos fuera del
  flujo principal (ficha modal `dialog`, drawer y panel desplegable del selector de
  ubicación), incluidos el disparador y el contenido del selector de ubicación, sus
  opciones, etiquetas de grupo, opción resaltada, indicador de selección, borde y fondo de
  portal. Debe eliminarse el forzado a claro del panel desplegable del selector de ubicación:
  debe seguir el modo activo en ambos modos.
- **RF-21.** EL SISTEMA debe definir la paleta centralizada de tokens semánticos de la lista
  cerrada de las Definiciones en un módulo puro sin `rx` que genere variables CSS, y aplicar
  esas variables en la raíz del documento (`html`/`:root`) para que toda la interfaz y los
  portales de Radix hereden el modo activo. Los componentes y páginas deben consumir estos
  tokens y no contener colores fijos de un solo modo, salvo los colores estándar NFPA del
  indicador. El nombre exacto del módulo y de las variables se concreta en el plan.
- **RF-22.** Los componentes reutilizables (`nfpa_badge`, `data_table_shell` y `marca`) deben
  consumir las variables CSS de la paleta como cadenas `var(--token, valor_de_reserva)`, sin
  importar el módulo de paleta, el estado, la lógica de consulta, los modelos ni las páginas
  del inventario; `marca` sigue importando únicamente `branding`. Esta es la única excepción
  permitida a la regla de tokenización y no relaja el aislamiento de RF-43 de la spec 002 ni
  la prueba `tests/test_componentes_aislamiento.py`, que debe seguir en verde.
- **RF-23.** En modo oscuro, EL SISTEMA debe usar una paleta neutra sobria tipo slate (fondos
  y superficies gris-azulado oscuro, texto claro) que cumpla la matriz de contraste AA de
  RNF-2 en ambos modos, ajustando el azul de acento actual para contraste AA sobre superficies
  oscuras. Los logos y textos institucionales configurados no cambian: en modo oscuro los
  logos se muestran sobre una placa/área segura de fondo claro neutro (`placa_logos_fondo`,
  solo detrás de los logos) para garantizar su visibilidad, mientras que en modo claro se
  mantienen como están. El texto de respaldo de un logo ausente o fallido usa los colores del
  modo activo con contraste AA.
- **RF-24.** EL SISTEMA debe tratar el indicador NFPA 704 en ambos modos así: (a) los cuadros
  de salud, inflamabilidad y reactividad con valor numérico presente mantienen fijos e
  invariantes sus colores estándar —azul para salud con texto blanco, rojo para inflamabilidad
  con texto blanco y amarillo para reactividad con texto oscuro—, con sus bordes fijos; (b) el
  cuadro de peligro específico con texto presente mantiene fondo blanco fijo, texto oscuro y
  borde fijo; (c) cualquier cuadro sin dato, incluido el de peligro específico ausente, usa
  los tokens neutros de ausencia (`nfpa_ausente_fondo`, `nfpa_ausente_texto`,
  `nfpa_ausente_borde`) con `—`, que se adaptan al modo activo. Se conservan en ambos modos
  la descripción accesible, el tooltip, el truncado del peligro específico a 4 caracteres
  más `…`, el texto completo accesible y el orden de los cuatro cuadros.

## Requisitos no funcionales

- **RNF-1.** El modo claro, el modo oscuro y el selector deben funcionar en la Raspberry Pi 4
  de 2 GB dentro de la red local, sin Docker, sin servicios externos, sin conexión a
  internet y sin añadir dependencias nuevas; la preferencia de tema se resuelve en el
  navegador.
- **RNF-2.** La interfaz debe cumplir WCAG AA en ambos modos con esta matriz mínima cerrada
  de pares a medir (texto normal ≥4.5:1; texto grande, componentes, bordes e indicadores de
  foco ≥3:1):

  | Par mínimo a medir | Ratio mínimo |
  |---|---:|
  | `texto_principal` sobre `fondo_pagina`, `superficie`, `superficie_alterna` y `superficie_hover` | 4.5:1 |
  | `texto_secundario` sobre `fondo_pagina`, `superficie`, `superficie_alterna` y `superficie_hover` | 4.5:1 |
  | `texto_sobre_acento` sobre `acento` | 4.5:1 |
  | `acento_fuerte` sobre `acento_suave` | 4.5:1 |
  | `texto_atenuado` (placeholder) sobre `superficie` | 4.5:1 |
  | Texto del selector activo e inactivo sobre su fondo (`superficie`, `acento_suave`) | 4.5:1 |
  | NFPA con dato fijo: texto claro sobre azul salud y rojo inflamabilidad; texto oscuro sobre amarillo reactividad y blanco peligro específico | 4.5:1 |
  | `nfpa_ausente_texto` sobre `nfpa_ausente_fondo` | 4.5:1 |
  | `estado_vacio_texto` sobre `estado_vacio_fondo` y `estado_error_texto` sobre `estado_error_fondo` | 4.5:1 |
  | `acento` y `borde_fuerte` frente a `fondo_pagina` y `superficie` | 3:1 |
  | `anillo_foco` frente a `fondo_pagina`, `superficie` y `acento_suave` | 3:1 |
  | Bordes de componentes, campos y portales (`borde_fuerte`, borde de portal) frente a `superficie` y `fondo_pagina` | 3:1 |
  | `nfpa_ausente_borde` frente a `superficie` | 3:1 |
  | `estado_vacio_borde` y `estado_error_borde` frente a `fondo_pagina` y `superficie` | 3:1 |
  | Bordes de los cuadros NFPA con dato fijo frente a `superficie` | 3:1 |

  Los valores concretos de la paleta se fijan en el plan y la evidencia mide los pares
  resueltos en navegador en ambos modos. Los controles deshabilitados quedan exentos de
  contraste como permite WCAG, pero deben distinguirse visualmente de los habilitados.
- **RNF-3.** La interfaz debe ser utilizable de 375 px a 1280 px de ancho en ambos modos, sin
  desplazamiento horizontal de la página en ninguna vista, incluido el modal abierto y la
  barra superior de móvil con el selector compacto; los anchos de 769 a 1279 px mantienen el
  layout de escritorio con el selector en la barra lateral.
- **RNF-4.** Las vistas de escritorio y móvil en modo claro y en modo oscuro no deben
  producir errores de consola JavaScript (`console.error` o excepciones no capturadas) ni
  respuestas 4xx/5xx con los assets entregados, también al alternar entre los tres estados
  del selector; no deben aparecer literales técnicos ni trazas en pantalla.
- **RNF-5.** Todo el texto visible, los nombres accesibles, las etiquetas del selector, los
  tooltips y los anuncios deben estar en español, incluidos «Claro», «Oscuro», «Sistema»,
  «Tema de la interfaz» y «Modo activo: claro»/«Modo activo: oscuro»; no deben aparecer
  literales técnicos ni valores nulos visibles.
- **RNF-6.** Se debe conservar la separación entre lógica pura e interfaz y el aislamiento de
  los componentes reutilizables (indicador NFPA, contenedor de tabla y marca): no pueden
  importar ni depender de los modelos del inventario, del estado de consulta, de la consulta,
  del módulo de paleta ni de las páginas; el tema llega a ellos mediante variables CSS
  `var(--token, reserva)` o primitivos, según la excepción de RF-22. La prueba
  `tests/test_componentes_aislamiento.py` debe seguir en verde sin relajarse.
- **RNF-7.** No debe haber regresión de los requisitos de las specs 001 y 002: los conteos,
  búsqueda, filtros, paginación, ficha, estados de consulta, carga, error y vacío,
  coherencia de ubicación y accesibilidad existentes deben seguir funcionando igual en ambos
  modos; `uv run pytest -q` debe estar en verde con al menos las 512 pruebas existentes más
  las nuevas.
- **RNF-8.** Pueden modificarse: `inventario_ibe/inventario_ibe.py` (si hace falta para
  aplicar el tema o su estructura), uno o varios módulos nuevos de tema/paleta en
  `inventario_ibe/`, `inventario_ibe/components/*.py`, `inventario_ibe/paginas/*.py`,
  `inventario_ibe/estado.py` únicamente para la integración del estado UI de tema (no para
  datos ni consulta), pruebas nuevas o existentes en `tests/` que no debiliten el aislamiento,
  `specs/003-modo-claro-oscuro/` y `MEMORY.md`. Está prohibido tocar `models.py`, `db.py`,
  `ingesta/*`, `persistencia.py`, `scripts/seed_excel.py`, `rxconfig.py`, `pyproject.toml`,
  `assets/`, `data/inventario.db` y el Excel original, y no se deben modificar el esquema ni
  los datos ni ejecutar escrituras en la base de datos; no se añaden dependencias nuevas.
- **RNF-9.** Toda lógica pura nueva —de forma obligatoria la resolución y validación de la
  preferencia de tema y la resolución de tokens si se extrae— debe tener pruebas
  automatizadas con `uv run pytest`, sin añadir dependencias y verificables sin renderizar
  componentes; ninguna tarea puede cerrarse con pruebas en rojo.
- **RNF-10.** El cambio de tema debe reflejarse en la interfaz en menos de 500 ms sin
  recargar la página ni volver a leer la base de datos, y no debe degradar los umbrales de
  rendimiento de la spec 002 (primera tabla visible en menos de 3 s, cambios de búsqueda,
  filtro o página en menos de 500 ms, debounce de 300 ms o menos).
- **RNF-11.** Debe existir evidencia de validación en
  `specs/003-modo-claro-oscuro/validacion-chrome-devtools.md` con claves `E-TEMA-01`,
  `E-TEMA-02`, … y capturas, para el modo claro y el modo oscuro en escritorio
  (viewport ≥1280×800) y móvil (375×812), que documente explícitamente: 0 errores JavaScript
  de consola; `document.documentElement.scrollWidth <= window.innerWidth` en todas las vistas
  (incluido el modal abierto); contraste AA de los pares de la matriz de RNF-2 medidos en
  ambos modos; foco visible; roles, `aria-checked`, roving tabindex, flechas, Enter/Espacio y
  anuncio del modo efectivo en «Sistema»; ubicación y aspecto del selector en escritorio y
  móvil; que solo una versión del selector es visible y accesible a la vez; objetivos táctiles
  ≥44×44 px en móvil; persistencia tras recargar y tras cerrar y reabrir en otra pestaña o
  sesión; cambio de preferencia del sistema con «Sistema» sin recargar; comportamiento ante
  valor inválido y ante almacenamiento bloqueado; primer pintado sin destello visible con
  preferencia oscura guardada; conservación de filtros, búsqueda, página y modal abierto sin
  releer la base de datos al cambiar de tema; ficha modal, drawer, desplegable de ubicación y
  NFPA en ambos modos; que la preferencia no viaja al servidor ni se escribe en la base de
  datos; y el resultado de `uv run pytest -q`. El documento debe declarar con honestidad las
  limitaciones del entorno de validación (por ejemplo, indisponibilidad del MCP
  `chrome-devtools` y uso de Chrome real mediante CDP, o viewport móvil emulado sin gestos
  táctiles).

## Casos límite

- **Primer acceso sin preferencia guardada:** el selector muestra «Sistema» seleccionado;
  con el sistema operativo en claro la interfaz se ve clara y con el sistema operativo en
  oscuro se ve oscura, sin paso previo de configuración.
- **Cambio de preferencia del sistema con la aplicación abierta:** con «Sistema» activo, si
  el navegador o sistema operativo pasa de claro a oscuro o viceversa, toda la interfaz se
  actualiza sin recargar, incluidos modal, drawer o desplegable abiertos; con «Claro» u
  «Oscuro» seleccionado el cambio del sistema no altera la interfaz.
- **Selección explícita frente al sistema:** elegir «Oscuro» con el sistema en claro muestra
  y mantiene el modo oscuro; elegir «Claro» con el sistema en oscuro muestra y mantiene el
  modo claro; volver a «Sistema» retoma la preferencia del sistema y anuncia el modo efectivo.
- **Recarga y reapertura:** tras elegir «Oscuro» y recargar o cerrar y reabrir el navegador
  (o abrir otra pestaña o sesión del mismo navegador), la interfaz vuelve en modo oscuro con
  «Oscuro» seleccionado; tras elegir «Sistema», al recargar se muestra «Sistema» seleccionado
  y se sigue la preferencia del sistema. Otro navegador o perfil distinto mantiene su propia
  preferencia; la preferencia no se envía al servidor ni se guarda en la base de datos.
- **Preferencia inválida o corrupta:** si el valor guardado no es uno de los tres estados, se
  ignora, el selector queda en «Sistema» y la interfaz funciona con normalidad sin errores
  visibles.
- **Almacenamiento local bloqueado o con fallo de lectura/escritura:** el selector sigue
  permitiendo elegir y el tema se aplica en memoria durante la sesión actual sin errores
  visibles; al recargar se comporta como en el primer acceso con «Sistema» seleccionado; al
  elegir una opción se intenta guardar la preferencia.
- **Primer pintado con preferencia oscura guardada:** al recargar no se percibe un destello
  visible de tema claro o mezclado antes de estabilizarse el modo oscuro; no queda texto
  oscuro sobre fondo oscuro ni texto claro sobre fondo claro.
- **Cambio de tema sin perder contexto:** cambiar entre claro, oscuro y sistema no altera la
  sección activa, la búsqueda, los filtros, la página, los resultados mostrados ni la ficha
  abierta; no se recarga la página ni se relanza la lectura del inventario. Si la ficha o el
  drawer están abiertos, se repintan con el modo nuevo sin cerrarse.
- **Selector detrás de un overlay:** con la ficha modal o el drawer abiertos, el selector de
  la barra lateral o de la barra superior no es clicable; no se exige duplicarlo dentro del
  modal ni del drawer, y el cambio de modo por preferencia del sistema en estado «Sistema»
  actualiza igualmente el overlay abierto.
- **Escritorio 1280×800:** la barra lateral muestra, en orden, logos, título, navegación y al
  pie el selector completo («Claro», «Oscuro», «Sistema») con el subtítulo institucional; el
  selector queda visible sin desplazarse; si la ventana tiene menos altura, la barra lateral
  hace scroll interno sin desplazar la página; la barra superior de móvil y su selector
  compacto permanecen ocultos.
- **Anchos intermedios 769–1279 px:** se mantiene el layout de escritorio, con el selector
  completo en la barra lateral y sin versión compacta visible.
- **Móvil 375×812:** la barra superior fija muestra logos, selector compacto de tres iconos
  (sol, luna, monitor) y botón «Menú» sin desbordar; su altura está definida y el contenido
  empieza por debajo sin quedar tapado; cada control del selector mide al menos 44×44 px y no
  hay desplazamiento horizontal; el drawer abierto no contiene el selector y se ve con la
  paleta del modo activo.
- **Una sola versión accesible del selector:** en cada ancho de ventana solo una versión
  (completa o compacta) es visible, está en el árbol de accesibilidad y participa en el orden
  de tabulación; la otra queda oculta para accesibilidad y teclado; no hay un tercer selector
  en el drawer.
- **Teclado y semántica del selector:** el grupo es `role="radiogroup"` con
  `aria-label="Tema de la interfaz"` y tres `role="radio"` con `aria-checked`; solo la opción
  activa está en el orden de tabulación; las flechas mueven el foco y seleccionan; Enter y
  Espacio seleccionan; el foco visible cumple contraste AA en ambos modos; los iconos del
  selector móvil llevan `aria-hidden="true"` y `title`/tooltip; la opción activa se distingue
  por al menos dos señales visuales; en «Sistema» se anuncia el modo efectivo.
- **Ficha modal en ambos modos:** al abrir una ficha en modo claro o en modo oscuro, el
  contenido, los bloques etiqueta/valor, la descripción, el botón «Cerrar», el fondo, el
  overlay y el borde usan los tokens del modo activo con contraste AA; en 375 px no hay
  desplazamiento horizontal; si la preferencia del sistema cambia con la ficha abierta en
  estado «Sistema», la ficha se actualiza sin cerrarse.
- **Desplegable de ubicación en ambos modos:** en modo claro se ve claro y en modo oscuro se
  ve oscuro; el disparador, el panel desplegable, las etiquetas de grupo, las opciones, la
  opción resaltada, el indicador de selección y el borde cumplen la matriz AA; ya no se fuerza
  a claro cuando el modo activo es oscuro.
- **Panel lateral de móvil en ambos modos:** al abrirlo en modo oscuro, el panel, su overlay,
  sus logos sobre placa, sus textos institucionales, los botones de sección y sus conteos
  usan la paleta oscura con contraste AA; el cierre con Escape, clic fuera o elección de
  sección y la devolución del foco al botón «Menú» se mantienen.
- **Logos en modo oscuro:** los assets y textos de marca no cambian; en modo oscuro ambos
  logos se ven sobre una placa de fondo claro neutro (`placa_logos_fondo`) situada solo
  detrás de ellos, tanto en la barra lateral, como en la barra superior de móvil y en el
  drawer; en modo claro los logos se muestran como hoy; si un logo falta o falla, su texto de
  respaldo usa los colores del modo activo con contraste AA.
- **NFPA con valores numéricos presentes en modo oscuro:** salud azul con texto blanco,
  inflamabilidad roja con texto blanco y reactividad amarilla con texto oscuro conservan sus
  colores y bordes fijos; no se invierten ni se atenúan por el modo oscuro.
- **NFPA con peligro específico presente:** el cuadro de peligro específico con texto
  (`OX`, `Corr…`, etc.) permanece blanco con texto oscuro y borde fijo en ambos modos.
- **NFPA sin dato en modo oscuro (incluido peligro específico ausente):** cualquier cuadro
  ausente —también el de peligro específico sin texto— usa `nfpa_ausente_fondo`,
  `nfpa_ausente_texto` y `nfpa_ausente_borde` adaptados al modo, con `—` legible; no se
  muestra el cuadro blanco fijo de peligro específico cuando no hay dato; se conservan
  descripción accesible, tooltip, truncado y orden.
- **NFPA parcial mixto:** un reactivo con salud 3 y el resto sin dato mantiene el cuadro azul
  con 3 y tres cuadros neutros adaptados al modo; no se confunde el cuadro de peligro
  específico con dato con un cuadro ausente.
- **Tabla y estados en modo oscuro:** cabecera, filas alternas, resaltado al pasar el puntero,
  bordes, paginación, mensajes de carga, error, inventario vacío y sin resultados, y estado
  vacío con «Limpiar filtros» son legibles con contraste AA; los botones de paginación
  deshabilitados se distinguen de los habilitados; las filas enfocadas con teclado muestran
  foco visible.
- **KPI activas e inactivas en ambos modos:** la tarjeta activa conserva al menos dos señales
  visuales (por ejemplo, borde y fondo) además de `aria-pressed`, y tanto la activa como las
  inactivas cumplen contraste AA en claro y en oscuro.
- **Estados de error y vacío en modo oscuro:** los avisos de error con botón «Reintentar»,
  los mensajes de inventario vacío, los estados sin resultados y el texto «Cargando el
  inventario…» usan la paleta activa con contraste AA y sin literales técnicos.
- **Contenidos largos en ambos modos:** nombres, fórmulas, títulos y observaciones largos
  siguen ajustándose o recortándose sin romper el diseño ni provocar desplazamiento
  horizontal a 375 px, en modo claro y en modo oscuro.
- **Navegador sin detección de preferencia de color:** en estado «Sistema» la interfaz se
  muestra en modo claro sin errores; el usuario puede elegir «Oscuro» manualmente.

## Fuera de alcance

- Crear, editar, descontar consumo o eliminar registros (CRUD y ajustes de stock), bitácora
  de cambios, responsable activo, desplegables extensibles e importación/exportación `.xlsx`:
  todo ello corresponde a la futura spec 004 y no forma parte de esta spec.
- Autenticación, autorización, roles o permisos en la aplicación.
- Personalización de colores por el usuario: elegir colores de acento, crear paletas propias,
  temas adicionales (alto contraste, sepia u otros) o configurar el tema desde una pantalla
  de administración.
- Cambio automático de tema por horario o ubicación (por ejemplo, al atardecer).
- Sincronización de la preferencia de tema entre navegadores, dispositivos o usuarios, o su
  almacenamiento en el servidor o en la base de datos.
- Cambio de logos, textos de marca o identidad institucional (se conservan) y recoloreado de
  los logos para el modo oscuro; en oscuro solo se añade la placa clara detrás de los logos.
- Rediseño estructural de la navegación, tipografía, disposición de la tabla, ficha o
  filtros más allá de la adaptación de colores al modo activo. Quedan explícitamente
  exceptuados de esta prohibición la adición del selector de tema y los ajustes mínimos de
  barra lateral y barra superior exigidos por esta spec (orden del pie de la barra lateral,
  altura y desplazamiento del contenido en móvil).
- Cambios en la lógica de consulta, filtros, búsqueda, orden, paginación, formatos, ficha o
  en los estados de consulta, carga, error y vacío de la spec 002 (la prohibición sobre
  «estados» no impide el estado UI necesario para el tema si el plan lo requiere), así como
  cambios en el esquema o en los datos.
- Añadir dependencias nuevas, tocar la configuración de plugins/red/puertos o añadir
  automatizaciones de pruebas de interfaz que requieran dependencias sin autorización
  explícita.
- Exportación a PDF, impresión, multi-idioma o funcionamiento sin conexión tipo aplicación
  instalable.

## Criterios de finalización

1. La interfaz ofrece un selector segmentado con tres opciones mutuamente excluyentes en
   orden «Claro», «Oscuro» y «Sistema»; en escritorio (>768 px, incluidos 769–1279 px) se
   muestra completo en el pie de la barra lateral, visible sin desplazarse a 1280×800; en
   móvil (≤768 px, incluido 375 px) se muestra compacto junto al botón «Menú»; existe
   exactamente una versión visible y accesible a la vez (la oculta fuera del árbol de
   accesibilidad y del orden de tabulación) y no se duplica en el drawer ni en el modal
   (RF-1, RF-12 a RF-15).
2. Por defecto se muestra «Sistema»; mientras está activo sigue la preferencia del navegador
   o sistema operativo y reacciona a sus cambios sin recargar; elegir «Claro» u «Oscuro»
   anula temporalmente esa preferencia hasta volver a «Sistema» (RF-2 a RF-5).
3. El cambio de tema se aplica de inmediato a toda la interfaz ya renderizada, incluidos los
   portales abiertos, el selector y el texto de respaldo de logos, sin recargar; conserva
   sección, búsqueda, filtros, página y modal abierto sin releer la base de datos (RF-6,
   RF-11, RF-19).
4. La preferencia se guarda por navegador y se restaura tras recargar y tras cerrar y
   reabrir el navegador o abrir otra pestaña/sesión; «Sistema» se guarda como tal; la
   preferencia no viaja al servidor ni se escribe en la base de datos; con preferencia oscura
   guardada no hay destello visible de tema claro/mezclado en el primer pintado; un valor
   inválido deja «Sistema» sin error y un almacenamiento bloqueado aplica el tema en memoria
   durante la sesión y vuelve a «Sistema» al recargar, sin errores visibles (RF-7 a RF-10).
5. La barra lateral de escritorio ordena logos, título, navegación y al pie selector de tema
   y subtítulo institucional, con scroll interno si falta altura sin desplazar la página; la
   barra superior de móvil tiene altura definida y el contenido se desplaza para no quedar
   tapado; a 375 px todo es visible sin desplazamiento horizontal y los controles del
   selector miden al menos 44×44 px (RF-12, RF-14, RNF-3).
6. El selector tiene `role="radiogroup"` con `aria-label="Tema de la interfaz"` y tres
   opciones `role="radio"` con `aria-checked` y nombres accesibles en español; en móvil los
   iconos llevan `aria-hidden="true"` y `title`/tooltip; el roving tabindex deja solo la
   opción activa en el orden de tabulación; las flechas mueven y seleccionan, Enter y Espacio
   seleccionan, el foco es visible con contraste AA, la opción activa se distingue por al
   menos dos señales visuales y en «Sistema» se anuncia el modo efectivo (RF-14, RF-16 a
   RF-18).
7. La paleta del modo activo se aplica a toda la interfaz y a los portales (ficha modal
   `dialog`, drawer y desplegable de ubicación sin el forzado a claro) mediante una paleta
   centralizada en un módulo puro sin `rx` que genera variables CSS aplicadas en la raíz del
   documento; los tokens cerrados de las Definiciones cubren todos los roles de la UI; los
   componentes reutilizables consumen `var(--token, reserva)` sin importar paleta, estado,
   consulta, modelos ni páginas (`marca` solo `branding`) y la prueba de aislamiento sigue en
   verde sin relajarse (RF-19 a RF-22, RNF-6).
8. El indicador NFPA 704 mantiene fijos sus colores estándar con dato (azul salud con texto
   blanco, rojo inflamabilidad con texto blanco, amarillo reactividad con texto oscuro y
   blanco de peligro específico con texto oscuro), y usa los neutros de ausencia adaptables
   (`nfpa_ausente_fondo`, `nfpa_ausente_texto`, `nfpa_ausente_borde`) en cualquier cuadro sin
   dato, incluido el peligro específico ausente, sin perder descripción accesible, tooltip,
   truncado ni orden (RF-24).
9. En modo oscuro la paleta es neutra sobria tipo slate con el azul de acento ajustado; los
   logos y textos de marca no cambian, los logos se muestran sobre una placa clara neutra
   solo detrás de ellos en oscuro y el texto de respaldo de logos usa la paleta activa con
   contraste AA (RF-23).
10. El contraste cumple la matriz mínima de RNF-2 en ambos modos, con foco visible y
    estados activos distinguibles por más de una señal visual; los controles deshabilitados
    se distinguen de los habilitados (RNF-2, RF-18).
11. Las vistas de escritorio y móvil en ambos modos no producen errores JavaScript de
    consola ni respuestas 4xx/5xx con los assets entregados, tampoco al alternar los tres
    estados; todo el texto visible y accesible está en español y sin literales técnicos
    (RNF-4, RNF-5).
12. No hay regresión de las specs 001 y 002 en ambos modos: todos sus requisitos se cumplen
    y `uv run pytest -q` está en verde con al menos las 512 pruebas existentes más las nuevas;
    toda lógica pura nueva (resolución y validación de preferencia y resolución de tokens si
    se extrae) tiene pruebas obligatorias; solo se modifican los archivos permitidos y no se
    tocan datos, esquema, archivos prohibidos ni dependencias (RNF-7 a RNF-9).
13. El cambio de tema se refleja en menos de 500 ms sin recargar ni releer la base de
    datos, sin degradar los umbrales de rendimiento de la spec 002, y funciona sin internet
    ni Docker en la Raspberry Pi 4 de 2 GB (RNF-1, RNF-10).
14. Existe la evidencia documentada con claves `E-TEMA-01`, … y capturas en
    `specs/003-modo-claro-oscuro/validacion-chrome-devtools.md` con todos los escenarios de
    RNF-11 (consola, `scrollWidth <= innerWidth`, contraste AA en ambos modos, foco y teclado,
    selector en escritorio y móvil, objetivos táctiles de 44 px, persistencia tras recargar y
    reabrir, cambio de preferencia del sistema sin recargar, valor inválido y almacenamiento
    bloqueado, primer pintado sin destello, conservación de estado sin releer la BD, portales
    y NFPA en ambos modos, preferencia fuera del servidor y de la BD y resultado de
    `uv run pytest -q`), con las limitaciones del entorno declaradas con honestidad (RNF-11).

## Dudas abiertas

No hay dudas abiertas.
