# Spec 002 — Consulta, búsqueda y filtros del inventario

Estado: implementada

## Contexto y objetivo

La spec 001 dejó el inventario del Laboratorio de Biofísica (IBE - UCV) cargado en el
sistema: 493 reactivos y muestras repartidos en Estantes (198), Nevera (263) y Mesón 3
central (32), y 79 registros bibliográficos. Esos datos ya están persistidos, pero no
existe ninguna forma de consultarlos: el laboratorio sigue necesitando abrir el libro de
cálculo original o pedir a alguien que busque por él.

El objetivo de esta spec es **construir la interfaz web de consulta del inventario en la
red local**, de solo lectura, pensada para escritorio y móvil, que permita al personal del
laboratorio localizar un reactivo o un material bibliográfico, conocer su ubicación, stock
y riesgo, y ver su ficha completa sin abrir el Excel. La interfaz debe presentarse con
identidad institucional de la UCV y de la Facultad de Ciencias, y debe componerse de
piezas visuales reutilizables que Farmacia (USM) pueda aprovechar en su propio sistema.

Toda la información mostrada debe provenir del inventario vigente, sin valores fijos ni
duplicados en código: si el administrador recarga el libro por consola, la consulta
refleja los datos y conteos nuevos sin cambios de código. Esta spec no modifica los datos
ni añade escrituras: solo lee y presenta.

## Usuarios

- **Personal del laboratorio.** Docentes, investigadores, estudiantes y técnicos que
  consultan el inventario desde un navegador de la red local, en escritorio o en teléfono
  móvil. No necesitan conocimientos técnicos ni iniciar sesión; buscan una sustancia o un
  libro y quieren ver dónde está y qué riesgo tiene.
- **Administrador del laboratorio.** Consulta el inventario y mantiene el despliegue y la
  identidad institucional; al clonar el proyecto debe poder sustituir los logos y textos
  de marca sin tocar la lógica.
- **Desarrollador de Farmacia (USM) (usuario indirecto).** No usa esta aplicación, pero
  reutilizará el indicador NFPA y el contenedor de tabla en otro sistema sin arrastrar la
  lógica del inventario del laboratorio.

## Historias de usuario

- HU-1. Como personal del laboratorio, quiero ver de un vistazo cuántos reactivos hay en
  total y por zona, y cuántos materiales bibliográficos hay, para dimensionar el
  inventario sin abrir el Excel.
- HU-2. Como personal del laboratorio, quiero usar las tarjetas de conteo como filtros
  rápidos para pasar de «todos» a una zona o categoría con un clic.
- HU-3. Como personal del laboratorio, quiero buscar mientras escribo por nombre, fórmula o
  etiqueta para encontrar una sustancia por cualquiera de los datos que conozco.
- HU-4. Como personal del laboratorio, quiero combinar búsqueda, ubicación física y riesgo
  alto NFPA para acotar resultados y priorizar lo peligroso.
- HU-5. Como personal del laboratorio, quiero recorrer los resultados en páginas de 25 en
  orden alfabético para encontrar nombres sin perder el contexto.
- HU-6. Como personal del laboratorio, quiero abrir la ficha completa de un reactivo con
  un clic en su fila para ver todos sus datos normalizados, incluidas concentración,
  recipiente, marca, estado físico y observaciones.
- HU-7. Como personal del laboratorio, quiero consultar la biblioteca y filtrar por
  categoría para localizar un libro o revista por título, autor o código.
- HU-8. Como personal del laboratorio, quiero usar la interfaz desde un teléfono de 375 px
  con un menú desplegable y sin desplazamiento horizontal para consultar en el laboratorio
  sin depender del ordenador.
- HU-9. Como administrador del laboratorio, quiero que los logos de la UCV y de la
  Facultad de Ciencias y los textos institucionales sean fáciles de sustituir al clonar el
  proyecto para adaptar la instalación sin tocar componentes.
- HU-10. Como desarrollador de Farmacia (USM), quiero disponer del indicador NFPA y del
  contenedor de tabla como componentes reutilizables para no rehacerlos en mi sistema.
- HU-11. Como personal del laboratorio, quiero que los conteos y resultados reflejen
  siempre el inventario vigente aunque el administrador lo recargue, para confiar en lo que
  veo.

## Definiciones

- **Conjunto de consulta:** cada uno de los dos bloques navegables del inventario:
  «Reactivos y Muestras» y «Biblioteca».
- **Conteos globales:** los conteos de las tarjetas KPI, de las tarjetas de categoría de
  Biblioteca y de los contadores del sidebar son totales del inventario vigente y no se
  ven afectados por búsquedas ni filtros; solo la tabla, el resumen de resultados y la
  paginación reflejan los filtros activos.
- **Tarjeta KPI:** tarjeta resumen que muestra un conteo y actúa como filtro rápido al
  hacer clic. En «Reactivos y Muestras» son «Total de reactivos», «Estantes», «Nevera» y
  «Mesón 3 central»; en «Biblioteca» son «Total de Biblioteca» y una tarjeta por cada
  categoría presente en la BD vigente.
- **Tarjeta activa:** tarjeta KPI seleccionada que restringe la tabla. Solo puede haber
  una tarjeta activa por conjunto; por defecto lo está «Total de reactivos» en Reactivos y
  «Total de Biblioteca» en Biblioteca.
- **Filtro rápido:** filtro aplicado desde una tarjeta KPI.
- **Filtro combinado:** todos los filtros activos de una sección se aplican a la vez
  (conjunción): zona o categoría, texto de búsqueda, ubicación física y riesgo alto NFPA,
  manteniendo la coherencia entre zona y ubicación definida en RF-13.
- **Búsqueda en tiempo real:** la tabla se actualiza al cambiar el texto, sin pulsar un
  botón ni Enter, con un debounce de 300 ms o menos.
- **Normalización para búsqueda:** transformación determinista aplicada a la consulta y al
  texto de cada campo: normalización Unicode NFKD, eliminación de las marcas diacríticas
  combinantes (las tildes y la `ñ` se pliegan a la letra base: `á`→`a`, `ñ`→`n`), paso a
  minúsculas, recorte de espacios en los extremos y colapso de espacios internos
  consecutivos en uno solo.
- **Coincidencia parcial:** el texto de la consulta normalizada aparece como subcadena en
  el campo normalizado. Un texto vacío o solo con espacios no restringe.
- **Ubicación física:** ubicación concreta registrada de un reactivo dentro de su zona
  (tramo, repisa, nevera, mesón). El selector único lista todas las ubicaciones no vacías
  de la BD vigente agrupadas por zona; si la ubicación coincide con el nombre de su zona se
  etiqueta dentro del grupo para no duplicar visualmente el nombre de la zona (grupo
  «Mesón 3 central» con opción «Mesón 3 central (mesón)»).
- **Riesgo alto NFPA 704:** filtro identificado por la etiqueta «Riesgo alto NFPA 704»; un
  reactivo tiene riesgo alto cuando alguno de sus niveles numéricos de salud, inflamabilidad
  o reactividad es 3 o 4. Los niveles ausentes no cuentan como riesgo alto y el peligro
  específico no se evalúa para este filtro.
- **Indicador NFPA 704 (`nfpa_badge`):** componente visual compacto de cuatro cuadros en
  orden salud (azul), inflamabilidad (rojo), reactividad (amarillo) y peligro específico
  (blanco). Cada cuadro muestra su nivel numérico de 0 a 4 o `—` sobre fondo gris neutro
  cuando el dato correspondiente está ausente. El cuadro de peligro específico muestra
  `—` si está ausente, el texto completo si tiene 4 caracteres o menos, o sus primeros 4
  caracteres seguidos de `…` si tiene más de 4 (RF-35).
- **Peligro específico:** texto de `nfpa_especifico` (por ejemplo, corrosivo u oxidante);
  no es un nivel numérico.
- **Stock:** cantidad y unidad del reactivo y/o su número de envases. Se muestra con el
  formato exacto de RF-31; no se inventan ni se convierten valores.
- **Etiqueta:** dato de etiqueta del reactivo (por ejemplo, `A1-1`, `M10`).
- **Código:** dato de código del material bibliográfico.
- **Valores ausentes:** en la tabla y en el indicador NFPA se muestra `—`; en la ficha de
  detalle se muestra `Sin dato`.
- **Ficha de detalle:** ventana modal que muestra todos los datos normalizados de un
  registro, agrupados en 16 bloques en Reactivos según RF-39 y en 5 campos en Biblioteca
  según RF-40.
- **Orden alfabético:** orden ascendente calculado con la normalización para búsqueda sobre
  el nombre (Reactivos) o el título (Biblioteca), comparado por code point Unicode de los
  caracteres plegados (dígitos y símbolos antes que letras); los empates se resuelven por
  `id` ascendente. Ejemplos: `2-Propanol` va antes que `Ácido`; `Ácido` y `acido` empatan y
  se ordenan por `id`; `Ñandú` se ordena como `nandu`.
- **Página:** bloque de 25 filas de la tabla.
- **Móvil (375 px):** vista con ancho de ventana de 375 píxeles CSS; «escritorio» es la
  vista ancha con barra lateral fija.
- **Drawer:** panel lateral desplegable de móvil que se abre desde un botón de menú de la
  barra superior fija.
- **Contenedor de tabla (`data_table_shell`):** componente reutilizable que presenta
  cabecera, filas, estado vacío y paginación, parametrizado por columnas, datos y
  acciones.
- **Identidad institucional configurable:** logos y textos de institución centralizados en
  el módulo de configuración de marca (`branding.py`), que define por defecto las rutas
  `/logo_ucv.png` y `/logo_ciencias.webp`, sustituible al clonar el proyecto.
- **Estructura visual modular:** disposición de la pantalla definida en esta spec: barra
  lateral izquierda con los logos institucionales y la navegación entre «Reactivos y
  Muestras» y «Biblioteca» (en móvil, barra superior fija con logos y panel desplegable);
  fila superior de tarjetas KPI; barra de búsqueda y filtros; tabla paginada; y ficha modal
  de detalle.
- **Estado de préstamo:** valor canónico almacenado en BD (`disponible`, `prestado`); en la
  interfaz se muestra capitalizado como «Disponible» o «Prestado» sin modificar el valor
  almacenado.
- **Excepción aprobada de nombres:** se mantienen `branding.py`, `nfpa_badge` y
  `data_table_shell` en `components/` por petición explícita del usuario; el detalle de
  ubicación y estructura de archivos se concreta en el plan.

## Requisitos funcionales

### Identidad institucional, navegación y estado inicial

- **RF-1.** EL SISTEMA debe mostrar el logo de la UCV (`/logo_ucv.png`) y el de la
  Facultad de Ciencias (`/logo_ciencias.webp`) en la cabecera de la barra lateral en
  escritorio y en una barra superior fija en móvil, en todas las secciones.
- **RF-2.** EL SISTEMA debe centralizar en el módulo `branding.py` las rutas de ambos logos
  y los textos institucionales, de modo que al clonar el proyecto baste sustituir esos
  valores para cambiar la identidad sin modificar componentes ni lógica.
- **RF-3.** SI un logo configurado no existe o no puede mostrarse, ENTONCES EL SISTEMA
  debe mostrar en su lugar un texto alternativo institucional legible y no un icono de
  imagen rota. La verificación de este fallback se realiza sin dejar modificada la
  configuración final (prueba unitaria de la función de marca o prueba temporal revertida).
- **RF-4.** EL SISTEMA debe incluir texto alternativo accesible en cada logo con el nombre
  de la institución y mantener todo el texto de interfaz en español.
- **RF-5.** EL SISTEMA debe ofrecer una barra lateral de navegación en escritorio con dos
  secciones, «Reactivos y Muestras» y «Biblioteca», mostrando en cada una el total global de
  registros del conjunto y resaltando visualmente la sección activa.
- **RF-6.** CUANDO el usuario cambia de sección, EL SISTEMA debe conservar los filtros
  propios de cada sección (texto de búsqueda, tarjeta KPI activa y, en «Reactivos y
  Muestras», ubicación y riesgo alto NFPA), restablecer a la página 1 la sección que se
  muestra y no modificar los filtros de la otra sección.
- **RF-7.** MIENTRAS el ancho de ventana es estrecho (768 px o menos, incluido 375 px), EL
  SISTEMA debe ocultar la barra lateral fija y mostrar una barra superior fija con los
  logos institucionales y un botón de menú accesible; CUANDO se activa ese botón, EL
  SISTEMA debe abrir un panel lateral desplegable (drawer) con «Reactivos y Muestras» y
  «Biblioteca» y sus conteos globales; el drawer debe cerrarse al pulsar Escape, al hacer
  clic fuera de él o al elegir una sección, devolviendo el foco al botón de menú.
- **RF-8.** CUANDO se abra la aplicación, EL SISTEMA debe mostrar «Reactivos y Muestras»
  con la tarjeta «Total de reactivos» activa, sin búsqueda ni filtros, en la página 1 y
  ordenado alfabéticamente por Nombre.
- **RF-9.** CUANDO se accede por primera vez a «Biblioteca», EL SISTEMA debe mostrarla con
  la tarjeta «Total de Biblioteca» activa, sin búsqueda ni filtro de categoría, en la
  página 1 y ordenada alfabéticamente por Título.

### Tarjetas KPI y conteos

- **RF-10.** EL SISTEMA debe mostrar en «Reactivos y Muestras» una fila de cuatro tarjetas
  KPI clicables con conteos calculados en vivo desde el inventario vigente: «Total de
  reactivos», «Estantes», «Nevera» y «Mesón 3 central».
- **RF-11.** CUANDO el usuario hace clic en una tarjeta de zona («Estantes», «Nevera» o
  «Mesón 3 central»), EL SISTEMA debe restringir la tabla a esa zona, marcar esa tarjeta
  como activa y dejar inactiva «Total de reactivos».
- **RF-12.** CUANDO el usuario hace clic en «Total de reactivos» o en la tarjeta de zona
  que ya está activa, EL SISTEMA debe quitar el filtro de zona y marcar «Total de
  reactivos» como activa.
- **RF-13.** EL SISTEMA debe mantener coherentes la zona activa y la ubicación
  seleccionada: CUANDO el usuario elige una ubicación en el selector, EL SISTEMA debe
  restringir la tabla a esa ubicación y activar automáticamente la tarjeta KPI de la zona a
  la que pertenece (si estaba activa «Total de reactivos», pasa a la tarjeta de esa zona);
  CUANDO elige «Todas las ubicaciones», EL SISTEMA debe quitar el filtro de ubicación sin
  cambiar la tarjeta KPI activa; CUANDO selecciona una tarjeta KPI (de zona o «Total de
  reactivos») mientras hay una ubicación elegida, EL SISTEMA debe restablecer el selector a
  «Todas las ubicaciones».
- **RF-14.** EL SISTEMA debe ofrecer en «Reactivos y Muestras» un único selector
  desplegable de ubicación física con la opción «Todas las ubicaciones» y todas las
  ubicaciones no vacías presentes en el inventario vigente, agrupadas visualmente por zona;
  las opciones no se recortan según la tarjeta KPI activa; la ubicación que coincide con su
  zona se etiqueta dentro de su grupo para no duplicar el nombre de la zona (grupo «Mesón 3
  central» con opción «Mesón 3 central (mesón)»).
- **RF-15.** EL SISTEMA debe marcar la tarjeta activa con al menos dos señales visuales
  (por ejemplo, borde y color) y un estado accesible, de modo que la condición de activa no
  dependa solo del color.
- **RF-16.** EL SISTEMA debe mostrar en «Biblioteca» una fila de tarjetas KPI clicables
  compuesta por «Total de Biblioteca» y una tarjeta por cada categoría presente en la BD
  vigente (hoy 10 categorías canónicas: Biología celular, Bioquímica, Diccionario y
  lenguaje, Fisicoquímica, Fisiología y biofísica, Genética, Medicina, Microbiología,
  Química y Revista científica), cada una con su conteo calculado en vivo; las tarjetas de
  categoría se generan dinámicamente; las categorías nulas o ausentes no generan tarjeta y
  sus registros solo son accesibles cuando no hay filtro de categoría («Total de
  Biblioteca» activa).
- **RF-17.** CUANDO el usuario hace clic en una tarjeta de categoría de Biblioteca, EL
  SISTEMA debe filtrar la tabla por esa categoría y marcarla activa; CUANDO hace clic en
  «Total de Biblioteca» o en la categoría ya activa, EL SISTEMA debe quitar el filtro de
  categoría y marcar «Total de Biblioteca» como activa.
- **RF-18.** EL SISTEMA debe tratar los conteos de las tarjetas KPI, las tarjetas de
  categoría y los contadores del sidebar como totales globales del inventario vigente que
  no cambian con la búsqueda, la ubicación, el riesgo alto, el filtro de categoría ni los
  filtros de la otra sección; solo la tabla, el resumen de resultados y la paginación deben
  reflejar los filtros activos.

### Búsqueda y filtros combinados

- **RF-19.** EL SISTEMA debe ofrecer en «Reactivos y Muestras» una barra de búsqueda en
  tiempo real que filtre por coincidencia parcial en el nombre, la fórmula química y la
  etiqueta, aplicando la normalización para búsqueda de las Definiciones (NFKD, sin
  mayúsculas, sin tildes, `ñ`→`n`, recorte y colapso de espacios) tanto a la consulta como
  al texto de cada campo.
- **RF-20.** SI el texto de búsqueda de una sección está vacío o solo contiene espacios,
  ENTONCES EL SISTEMA no debe aplicar restricción por búsqueda en esa sección.
- **RF-21.** EL SISTEMA debe ofrecer en «Biblioteca» una barra de búsqueda en tiempo real
  por título, autor y código, con las mismas reglas de normalización, coincidencia parcial
  y texto vacío que en «Reactivos y Muestras».
- **RF-22.** EL SISTEMA debe ofrecer en «Reactivos y Muestras» un interruptor «Riesgo alto
  NFPA 704» cuyo estado se anuncie con `aria-checked`; CUANDO el interruptor está
  activado, EL SISTEMA debe mostrar solo los reactivos con al menos uno de los niveles de
  salud, inflamabilidad o reactividad igual a 3 o 4; CUANDO está desactivado, no debe
  aplicar restricción por riesgo; los niveles ausentes no cuentan como riesgo alto y el
  peligro específico no se evalúa para este filtro.
- **RF-23.** EL SISTEMA debe combinar todos los filtros activos de una sección con
  conjunción: tarjeta KPI de zona o categoría, texto de búsqueda, ubicación física y riesgo
  alto NFPA; el total de resultados, la paginación y el resumen «Mostrando X–Y de Z» deben
  reflejar la combinación, mientras los conteos globales permanecen según RF-18.
- **RF-24.** EL SISTEMA no debe mostrar en «Biblioteca» el selector de ubicación física ni
  el interruptor de riesgo alto NFPA, porque no aplican a ese conjunto.
- **RF-25.** SI la combinación de filtros de una sección no produce resultados, ENTONCES
  EL SISTEMA debe mostrar «0 resultados», un mensaje en español en el área de la tabla sin
  filas obsoletas y una acción «Limpiar filtros» que restablezca la tarjeta KPI a «Total de
  reactivos» o «Total de Biblioteca» según la sección, vacíe la búsqueda, ponga el selector
  de ubicación en «Todas las ubicaciones», apague el interruptor de riesgo alto (si aplica)
  y vuelva a la página 1; las tarjetas KPI conservan los totales globales.

### Tabla, columnas, formatos y paginación

- **RF-26.** EL SISTEMA debe mostrar los resultados en una tabla paginada de 25 filas por
  página y no debe renderizar más de 25 filas de datos a la vez.
- **RF-27.** EL SISTEMA debe mostrar los resultados en orden alfabético ascendente: por
  Nombre en «Reactivos y Muestras» y por Título en «Biblioteca», con la normalización de
  orden definida (NFKD, minúsculas, sin tildes, `ñ`→`n`, espacios recortados y colapsados),
  orden lexicográfico por code point de los caracteres plegados y empate determinista por
  `id` ascendente.
- **RF-28.** CUANDO cambie la búsqueda, algún filtro o la sección, EL SISTEMA debe
  restablecer la tabla a la página 1; EL SISTEMA debe ofrecer controles de página anterior y
  siguiente, deshabilitados en los extremos (primera y última página), indicar la página
  actual y mostrar un resumen «Mostrando X–Y de Z» (o «0 resultados» si no hay
  coincidencias); SI no hay resultados, los controles de página quedan deshabilitados.
- **RF-29.** SI la página actual queda fuera de rango tras una recarga o un cambio de
  datos, ENTONCES EL SISTEMA debe ajustar la página a la última página válida (o a la
  página 1 si no hay resultados), sin mostrar una página vacía.
- **RF-30.** EL SISTEMA debe mostrar la tabla de «Reactivos y Muestras» con cinco columnas,
  en este orden: (1) Nombre, con la etiqueta como texto secundario cuando exista;
  (2) Fórmula, en tipografía monoespaciada; (3) Zona y ubicación; (4) Stock; (5) Indicador
  NFPA 704.
- **RF-31.** EL SISTEMA debe mostrar el Stock con este formato exacto: si existen cantidad
  y unidad, `cantidad unidad` (p. ej. `500 ml`); si existe cantidad sin unidad, solo el
  número; si existe unidad sin cantidad, solo la unidad; los envases se muestran como
  `1 envase` o `N envases` (p. ej. `2 envases`); si existen bloque de cantidad/unidad y
  envases, se separan con ` · ` (p. ej. `500 ml · 2 envases`); si no existe ningún dato de
  stock, se muestra `—`.
- **RF-32.** EL SISTEMA debe mostrar Zona y Ubicación como `Zona · Ubicación` cuando la
  ubicación existe y es distinta de la zona (comparación normalizada de espacios y
  mayúsculas); si la ubicación está ausente o coincide con la zona (caso de Mesón 3
  central), se muestra solo la zona; si solo existe ubicación, se muestra la ubicación;
  nunca se muestra un separador `·` con un lado vacío y, si faltan ambos, se muestra `—`.
- **RF-33.** EL SISTEMA debe mostrar los números (cantidad, concentración y envases) como
  decimal sin notación científica, sin separador de miles, sin ceros decimales innecesarios
  y sin `.0` en enteros (p. ej. `500.0` → `500`, `1.5` → `1.5`, `1e3` → `1000`,
  `1500.0` → `1500`), sin redondear ni alterar el valor almacenado.
- **RF-34.** EL SISTEMA debe mostrar los valores ausentes como `—` en la tabla y en el
  indicador NFPA, y como `Sin dato` en la ficha de detalle; nunca debe mostrar `None`,
  `Null`, cadenas vacías ni literales técnicos.
- **RF-35.** EL SISTEMA debe mostrar en cada fila de «Reactivos y Muestras» el indicador
  NFPA 704 (`nfpa_badge`) con cuatro cuadros en orden salud (azul), inflamabilidad (rojo),
  reactividad (amarillo) y peligro específico (blanco); cada cuadro debe mostrar su nivel
  0–4 o `—` sobre fondo gris neutro si el valor está ausente; el cuadro de peligro
  específico debe mostrar `—` si `nfpa_especifico` está ausente o vacío, el texto completo
  si tiene 4 caracteres o menos, y los primeros 4 caracteres seguidos de `…` si tiene más
  de 4, con el texto completo disponible en tooltip, en `aria-label` y en la ficha de
  detalle.
- **RF-36.** EL SISTEMA debe incluir en el indicador NFPA una descripción accesible que
  nombre cada uno de los cuatro campos con su valor o «sin dato» (salud, inflamabilidad,
  reactividad, peligro específico).
- **RF-37.** MIENTRAS el ancho de ventana es de 375 px, EL SISTEMA no debe provocar
  desplazamiento horizontal: en «Reactivos y Muestras» deben permanecer visibles al menos
  Nombre (con etiqueta) y el indicador NFPA 704, quedando Fórmula, Zona/Ubicación y Stock
  accesibles en la ficha; en «Biblioteca» deben permanecer visibles al menos Título y
  Estado de préstamo, quedando Autor, Categoría y Código accesibles en la ficha; las demás
  columnas pueden reubicarse u ocultarse.

### Ficha de detalle

- **RF-38.** CUANDO el usuario hace clic en una fila o la activa con teclado (Enter o
  Espacio), EL SISTEMA debe abrir una ficha de detalle modal; las filas deben ser
  enfocables con teclado, tener un nombre accesible (por ejemplo, «Abrir detalle de <nombre
  o título>») y activarse con Enter y Espacio sin desplazar la página.
- **RF-39.** EL SISTEMA debe mostrar en la ficha de detalle de un reactivo los 16 bloques
  siguientes, en este orden exacto, con todos los datos normalizados y etiquetas en
  español: (1) Nombre; (2) Fórmula; (3) Zona; (4) Ubicación; (5) Categoría; (6) Marca;
  (7) Etiqueta; (8) Estado físico; (9) Cantidad; (10) Unidad; (11) Concentración (valor y
  unidad); (12) Recipiente; (13) Número de envases; (14) NFPA 704 (salud, inflamabilidad y
  reactividad); (15) Peligro específico; (16) Observaciones. Esta agrupación cubre los 19
  campos normalizados del reactivo (concentración valor+unidad como bloque y niveles NFPA
  como bloque) sin ocultar ningún dato normalizado; el identificador interno no se
  muestra. Los campos ausentes se muestran como `Sin dato`; la concentración se muestra
  como `valor unidad` (p. ej. `2.5 mM`) si existen ambos, solo el valor si falta la unidad,
  solo la unidad si falta el valor (p. ej. `Puro`), o `Sin dato` si faltan ambos; los
  niveles NFPA se muestran cada uno con su etiqueta y valor o `Sin dato`; el peligro
  específico se muestra con su texto completo o `Sin dato`.
- **RF-40.** EL SISTEMA debe mostrar en la ficha de detalle de un material bibliográfico,
  en este orden, Título, Autor, Categoría, Código y Estado de préstamo, con `Sin dato` en
  los campos ausentes; el estado de préstamo se muestra capitalizado y legible como
  «Disponible» o «Prestado» según el valor canónico almacenado (`disponible` o `prestado`),
  sin modificar el valor almacenado.
- **RF-41.** EL SISTEMA debe implementar la ficha modal con `role="dialog"`,
  `aria-modal="true"` y `aria-label` con el nombre o título del registro; el foco inicial
  debe situarse dentro del diálogo y el foco debe quedar atrapado en su interior mientras
  está abierto.
- **RF-42.** EL SISTEMA debe cerrar la ficha de detalle con un botón de cierre, con la
  tecla Escape y al hacer clic fuera de ella, devolviendo el foco a la fila que la abrió;
  en 375 px la ficha debe ser legible, desplazarse verticalmente si hace falta y no
  provocar desplazamiento horizontal.

### Reutilización, lógica separada y estados

- **RF-43.** EL SISTEMA debe exponer el indicador NFPA (`nfpa_badge`) y el contenedor de
  tabla (`data_table_shell`) como componentes reutilizables en `components/`,
  parametrizados por datos y sin dependencia de la pantalla de consulta ni de los modelos
  del inventario, para que Farmacia (USM) pueda usarlos en otro sistema.
- **RF-44.** EL SISTEMA debe concentrar en funciones puras, separadas de la interfaz y
  verificables sin renderizar componentes, la lógica de normalización de búsqueda y orden,
  filtrado, orden alfabético, paginación, formateo (números, stock, zona/ubicación,
  concentración, NFPA específico y estado de préstamo), cálculo de agregados KPI,
  predicado de riesgo alto NFPA y restablecimiento de filtros.
- **RF-45.** EL SISTEMA debe calcular conteos, resultados y tarjetas a partir del
  inventario vigente en cada carga de la vista, sin valores fijos; SI el administrador
  recarga el inventario por consola, ENTONCES la interfaz debe reflejar los datos y
  conteos nuevos al actualizarse la vista.
- **RF-46.** SI el inventario está vacío en una sección, ENTONCES EL SISTEMA debe mostrar
  en esa sección sus tarjetas KPI en 0 y un mensaje en español de inventario sin registros,
  sin errores, mientras la otra sección sigue funcionando con normalidad si tiene datos.
- **RF-47.** SI falla la lectura de los datos, ENTONCES EL SISTEMA debe mostrar en la vista
  afectada un mensaje de error en español comprensible, sin traza técnica ni detalles
  internos, con un botón «Reintentar» para volver a cargar; los contadores del sidebar y
  las tarjetas KPI deben mostrar `—` en lugar de 0 o valores parciales, sin aparentar datos
  válidos.
- **RF-48.** EL SISTEMA debe mantener la condición de solo lectura: ninguna interacción de
  consulta (búsqueda, filtros, paginación, apertura o cierre de ficha, cambio de sección)
  puede crear, modificar ni eliminar registros del inventario.

## Requisitos no funcionales

- **RNF-1.** La interfaz debe funcionar en la Raspberry Pi 4 de 2 GB dentro de la red
  local, sin Docker ni servicios externos, y sin requerir conexión a internet.
- **RNF-2.** La medición de rendimiento se realiza en la Raspberry Pi 4 de 2 GB (o entorno
  equivalente documentado) con la aplicación ya iniciada y build de producción, sobre el
  inventario completo (572 registros: 493 reactivos y 79 bibliográficos): la primera tabla
  de cada sección debe estar visible en menos de 3 segundos; un cambio de búsqueda, filtro
  o página debe reflejarse en menos de 500 ms; la búsqueda en tiempo real debe aplicar un
  debounce de 300 ms o menos.
- **RNF-3.** La interfaz debe ser utilizable de 375 px a 1280 px de ancho, sin
  desplazamiento horizontal de la página en ninguna vista; en 375 px se aplican las columnas
  mínimas visibles de RF-37 y la ficha de RF-42 no debe provocar desplazamiento horizontal.
- **RNF-4.** La interfaz debe cumplir WCAG AA: contraste de al menos 4.5:1 en texto normal
  y al menos 3:1 en texto grande y componentes de interfaz; navegación completa con
  teclado, foco visible, nombres accesibles en botones, tarjetas, interruptor y ficha
  modal; estado del interruptor anunciado con `aria-checked`; y áreas táctiles de al menos
  44 píxeles en móvil.
- **RNF-5.** Todo el texto visible (etiquetas, mensajes, estados vacíos, errores y textos
  alternativos) debe estar en español; no deben aparecer literales técnicos ni trazas en
  pantalla.
- **RNF-6.** Las vistas de escritorio y móvil (375 px) no deben producir errores de
  consola, entendidos como errores JavaScript no capturados (`console.error` o excepciones
  no capturadas); las peticiones 404 de assets se reportan aparte y no deben aparecer en la
  validación con los assets entregados (`/logo_ucv.png` y `/logo_ciencias.webp`). El
  fallback por logo ausente se verifica sin dejar modificada la configuración final
  (prueba unitaria o prueba temporal revertida).
- **RNF-7.** La identidad institucional (logos y textos) debe poder sustituirse cambiando
  solo el módulo de configuración de marca (`branding.py`), sin editar componentes ni
  lógica, y sin volver a escribir pruebas.
- **RNF-8.** (a) Toda la lógica pura de RF-44 debe tener pruebas automatizadas con
  `uv run pytest`, sin añadir dependencias nuevas, con al menos una prueba por regla y
  todas en verde; ninguna tarea puede cerrarse con pruebas en rojo. (b) Debe existir una
  matriz de trazabilidad RF ↔ prueba automatizada o verificación documentada en navegador
  con el MCP `chrome-devtools` (capturas/evidencia) para los RF de interfaz; no se exige
  `pytest` para RF puramente visuales si no hay herramienta de UI, y cualquier
  automatización de pruebas de interfaz futura que añada dependencias requerirá autorización
  explícita.
- **RNF-9.** La interfaz debe desarrollarse siguiendo la skill `frontend-design` como guía
  estética y verificarse estructuralmente contra los requisitos; se valida con el MCP
  `chrome-devtools` en escritorio (viewport ≥1280×800) y móvil (375×812), comprobando 0
  errores JavaScript en consola, `document.documentElement.scrollWidth <= window.innerWidth`
  en ambas vistas y con el modal abierto, y guardando capturas/evidencia.
- **RNF-10.** La consulta no debe requerir cambios en los datos almacenados ni en su
  esquema, y debe seguir funcionando con el inventario cargado por la spec 001.

## Casos límite

- **Búsqueda normalizada:** `acido`, `Ácido` y `ACIDO` encuentran el mismo conjunto;
  `nino` y `niño` se pliegan igual por `ñ`→`n`; una consulta como `"  acido   clor "` se
  recorta y colapsa a `"acido clor"`; la coincidencia es parcial sobre el campo
  normalizado; una cadena vacía o de solo espacios no filtra.
- **Búsqueda por fórmula o etiqueta:** se encuentra un reactivo tanto por un fragmento de
  su fórmula como por su etiqueta (`A1-1`, `M10`), aunque el otro campo esté vacío; en
  Biblioteca se busca por título, autor y código.
- **Orden alfabético con plegado:** `2-Propanol` va antes que `Ácido`; `Ácido` va antes que
  `Agua`; `Ñandú` se ordena como `nandu`; `Ácido` y `acido` empatan y se ordenan por `id`
  ascendente; en Biblioteca se aplica el mismo criterio sobre el título con empate por
  `id` ascendente.
- **Reactivo sin fórmula, sin etiqueta o sin ubicación:** en la tabla se muestra `—` y en
  la ficha `Sin dato`; no se muestran `None` ni etiquetas vacías sueltas. La ubicación
  ausente no aparece en el selector de ubicaciones.
- **Formatos de Stock:** `500 ml · 2 envases` con cantidad, unidad y envases; `500 ml` si
  solo hay cantidad y unidad; `500` si hay cantidad sin unidad; `ml` si hay unidad sin
  cantidad; `2 envases` (o `1 envase`) si solo hay envases; `—` si no hay ningún dato.
- **Formatos de Zona/Ubicación:** `Estantes · Tramo 1, Repisa 2` cuando ubicación y zona
  difieren; `Mesón 3 central` cuando la ubicación coincide con la zona; solo la zona si la
  ubicación está ausente; `—` si faltan ambas; nunca aparece un `·` con un lado vacío.
- **Formatos numéricos:** `500.0` → `500`, `1.5` → `1.5`, `1500.0` → `1500`, `1e3` →
  `1000`; nunca se usa separador de miles ni notación científica; el valor almacenado no
  se modifica.
- **Concentración en la ficha:** con valor y unidad se muestra `2.5 mM`; solo valor
  `2.5`; solo unidad `Puro` o `mM`; ambos ausentes `Sin dato`; no se inventa un valor
  numérico.
- **NFPA parcial o ausente:** un reactivo con salud 3 y el resto sin dato muestra un cuadro
  azul con 3 y tres cuadros grises con `—`; un reactivo sin ningún nivel NFPA muestra los
  cuatro cuadros grises con `—` y no cuenta como riesgo alto.
- **Riesgo alto en el límite:** niveles 3 y 4 activan el filtro; niveles 0, 1 y 2 no; los
  niveles ausentes no cuentan; el peligro específico textual no activa el filtro por sí
  solo.
- **Peligro específico en tabla y ficha:** `OX` (4 caracteres o menos) se muestra `OX`;
  `Corrosivo` (más de 4) se muestra `Corr…` en el cuadro blanco, con el texto completo
  `Corrosivo` en tooltip y `aria-label` y en la ficha; ausente o vacío se muestra `—` gris.
- **Categorías de Biblioteca (hoy 10) y categorías nulas o nuevas:** se muestran las 10
  tarjetas de categoría vigentes más «Total de Biblioteca»; las categorías nulas o ausentes
  no generan tarjeta y sus registros solo aparecen con «Total de Biblioteca» activa (la
  búsqueda sigue aplicando); una categoría nueva aparece como tarjeta adicional sin
  cambios de código; los conteos de las tarjetas no cambian con los filtros.
- **Zona con conteo 0:** si el inventario no tuviera registros en una zona, su tarjeta
  muestra 0 y al activarla aparece el estado vacío; el resto de la interfaz sigue operativa.
- **Ubicaciones agrupadas por zona y coherencia con la zona:** el único selector lista
  todas las ubicaciones no vacías de la BD vigente agrupadas visualmente por zona, sin
  recortarse por la tarjeta activa, con la opción «Todas las ubicaciones»; la ubicación de
  Mesón 3 central aparece en su grupo como «Mesón 3 central (mesón)». Al elegir una
  ubicación se restringe la tabla y se activa la tarjeta KPI de su zona (de «Total de
  reactivos» a la tarjeta de zona); al elegir «Todas las ubicaciones» se quita el filtro de
  ubicación sin cambiar la tarjeta activa; al seleccionar una tarjeta KPI (de zona o
  «Total de reactivos») el selector vuelve a «Todas las ubicaciones».
- **Conteos globales frente a filtros:** escribir una búsqueda o aplicar ubicación, riesgo
  o una tarjeta de categoría modifica solo la tabla, el resumen de resultados y la
  paginación; las tarjetas KPI, las tarjetas de categoría y los contadores del sidebar
  mantienen los totales globales del inventario (con la base cargada: 493 reactivos, 198
  Estantes, 263 Nevera, 32 Mesón 3 central y 79 de Biblioteca).
- **Conteos distintos de los de referencia:** las tarjetas muestran los conteos reales del
  inventario vigente (no 493/198/263/32/79 fijos); los valores de referencia solo sirven
  de comprobación en la carga.
- **Nombres duplicados:** los registros duplicados se muestran como filas independientes,
  ordenadas por `id` ascendente en caso de empate, y cada una abre su propia ficha con sus
  datos completos.
- **Nombres, fórmulas u observaciones muy largos:** en la tabla se ajustan o recortan sin
  romper el diseño ni provocar desplazamiento horizontal; en la ficha se ven completos con
  desplazamiento vertical si hace falta.
- **Estado por sección al cambiar:** la búsqueda, la tarjeta KPI activa, la ubicación y el
  riesgo alto se conservan al cambiar de sección; la sección mostrada vuelve a la página 1;
  los filtros de una sección no contaminan a la otra; los estados iniciales son «Total de
  reactivos» y «Total de Biblioteca» activas, sin filtros, página 1 y orden Nombre/Título.
- **Sin resultados y limpiar filtros:** con 0 coincidencias se muestra «0 resultados», el
  mensaje de vacío en español y la acción «Limpiar filtros», sin filas obsoletas; limpiar
  deja la tarjeta KPI en «Total de reactivos» o «Total de Biblioteca», la búsqueda vacía,
  «Todas las ubicaciones», el interruptor de riesgo apagado y la página 1, y restaura las
  filas; las tarjetas KPI mantienen los totales globales.
- **Página fuera de rango:** al aplicar un filtro que reduce los resultados se vuelve a la
  página 1; la última página puede tener menos de 25 filas (por ejemplo, 18 de 493 en la
  página 20); tras una recarga o cambio de datos, si la página actual excede el total de
  páginas se ajusta a la última página válida (o a la página 1 si no hay resultados); nunca
  se muestra una página vacía por estar fuera de rango.
- **Paginación en extremos:** los botones «Anterior» y «Siguiente» están deshabilitados en
  la primera y en la última página respectivamente; con 0 resultados ambos quedan
  deshabilitados; el resumen muestra «Mostrando X–Y de Z» o «0 resultados».
- **Primera carga sin filtros:** «Reactivos y Muestras» con «Total de reactivos» activa
  muestra las 25 primeras filas en orden alfabético y «Mostrando 1–25 de 493»; la primera
  vez que se abre «Biblioteca» con «Total de Biblioteca» activa muestra «Mostrando 1–25 de
  79» en orden alfabético por Título.
- **Biblioteca sin ubicación ni NFPA:** en esa sección no aparecen el selector de ubicación
  ni el interruptor de riesgo alto, y la ficha bibliográfica no inventa campos de reactivo.
- **Estado de préstamo en la ficha:** el valor canónico `disponible` se muestra
  «Disponible» y `prestado` se muestra «Prestado», sin modificar el valor almacenado; un
  valor ausente se muestra `Sin dato`.
- **Ficha de reactivo con los 16 bloques:** se muestran todos los datos normalizados en el
  orden de RF-39, incluidos concentración valor+unidad, recipiente, marca, etiqueta,
  estado físico, observaciones y los cuatro campos NFPA; ningún dato normalizado queda
  oculto y el identificador interno no se muestra.
- **Modal accesible y con teclado:** las filas se activan con Enter y Espacio sin
  desplazar la página; el diálogo tiene `role="dialog"`, `aria-modal="true"` y
  `aria-label` con el nombre o título; el foco inicial entra en el diálogo y queda atrapado;
  Escape, clic fuera y el botón de cierre lo cierran y devuelven el foco a la fila origen.
- **Movimiento de ventana entre escritorio y móvil:** por debajo de 768 px la barra lateral
  se convierte en barra superior fija con logos y botón de menú que abre el drawer; el
  drawer se cierra con Escape, clic fuera o al elegir sección; la tabla se adapta sin scroll
  horizontal; al ensanchar vuelve la barra lateral fija.
- **Tabla en 375 px:** en Reactivos permanecen visibles al menos Nombre (con etiqueta) y
  el indicador NFPA 704, y el resto de columnas se consulta en la ficha; en Biblioteca
  permanecen visibles al menos Título y Estado de préstamo, y Autor, Categoría y Código se
  consultan en la ficha; no hay scroll horizontal de la página.
- **Logo ausente o ruta incorrecta:** se muestra el texto alternativo institucional sin
  icono roto; la prueba del fallback no deja modificada la configuración final (prueba
  unitaria o temporal revertida); los assets entregados deben estar accesibles en
  `/logo_ucv.png` y `/logo_ciencias.webp`; las peticiones 404 de assets se reportan aparte
  de los errores JavaScript de consola.
- **Inventario vacío:** con inventario vacío se muestran KPI en 0 y mensajes en español de
  inventario sin registros; si solo una sección está vacía, la otra funciona igual y la
  vacía muestra su estado vacío, sin errores.
- **Fallo de lectura de la base de datos:** se muestra un mensaje de error en español en la
  vista afectada, sin traza ni detalles internos, con botón «Reintentar»; los contadores
  del sidebar y las tarjetas KPI muestran `—` en lugar de 0 o valores parciales, sin
  aparentar datos válidos.
- **Ficha abierta en móvil:** la ficha ocupa la altura disponible, se desplaza en vertical
  y se cierra con su botón, Escape o clic fuera; no provoca desplazamiento horizontal.

## Fuera de alcance

- Crear, editar, descontar consumo o eliminar registros (CRUD y ajustes de stock).
- Selector de responsable activo y bitácora de cambios (`HistorialCambio`).
- Desplegables extensibles (`extensible_select`) y gestión de catálogos abiertos.
- Importación o exportación de archivos `.xlsx`.
- Autenticación, autorización, roles o permisos en la aplicación.
- Ordenación configurable por el usuario mediante clic en cabeceras.
- Filtros adicionales por marca, categoría de reactivo, estado físico, concentración,
  recipiente u observaciones.
- Búsqueda en observaciones, marca u otros campos no listados en RF-19 y RF-21.
- Gestión de préstamos de biblioteca ni cambio de `estado_prestamo`.
- Exportación a PDF, impresión o compartir enlaces.
- Pantalla de administración para subir logos o editar la marca desde la interfaz.
- Modo oscuro, multi-idioma y funcionamiento sin conexión tipo aplicación instalable.
- Cambios en la normalización, tipos o esquema de los datos de la spec 001.
- Automatización de pruebas de interfaz con herramientas que añadan dependencias nuevas
  sin autorización explícita.
- Cualquier pantalla o función planificada para la Spec 003.

## Criterios de finalización

1. La aplicación muestra los logos de la UCV (`/logo_ucv.png`) y de la Facultad de
   Ciencias (`/logo_ciencias.webp`) en la cabecera de la barra lateral en escritorio y en
   la barra superior fija en móvil; sustituir las constantes de `branding.py` cambia los
   logos y textos sin tocar componentes; un logo ausente cae a texto alternativo y su
   fallback se verificó sin dejar modificada la configuración final; las peticiones 404 de
   assets se reportan aparte de los errores JavaScript de consola (RF-1 a RF-4, RNF-6,
   RNF-7).
2. La navegación alterna entre «Reactivos y Muestras» y «Biblioteca» mostrando sus conteos
   globales reales (493 y 79 con la base cargada), resalta la sección activa, conserva los
   filtros propios de cada sección y vuelve a la página 1 al cambiar; en móvil usa barra
   superior fija con logos, drawer que se cierra con Escape, clic fuera o elección de
   sección, y foco devuelto al botón de menú; los estados iniciales de ambas secciones son
   «Total de reactivos»/«Total de Biblioteca», sin filtros, página 1 y orden alfabético
   (RF-5 a RF-9).
3. Las cuatro tarjetas KPI de reactivos muestran 493, 198, 263 y 32 con la base cargada,
   son clicables, filtran por zona, marcan la activa con dos señales y estado accesible, y
   mantienen la coherencia zona-ubicación de RF-13; el selector de ubicación lista todas
   las ubicaciones agrupadas por zona con «Mesón 3 central (mesón)» y «Todas las
   ubicaciones», sin recortarse por la tarjeta activa (RF-10 a RF-15).
4. Biblioteca muestra la tarjeta «Total de Biblioteca» (79) y una tarjeta clicable por cada
   categoría presente en la BD vigente (hoy 10) con su conteo, generadas dinámicamente; las
   categorías nulas o ausentes no generan tarjeta y sus registros solo aparecen con «Total
   de Biblioteca» activa; las tarjetas KPI, las de categoría y los contadores del sidebar
   conservan los totales globales aunque haya filtros (RF-16 a RF-18).
5. La búsqueda en reactivos filtra en tiempo real por nombre, fórmula y etiqueta, y la de
   Biblioteca por título, autor y código, con normalización NFKD, minúsculas, tildes
   plegadas, `ñ`→`n` y espacios recortados y colapsados; `acido`, `Ácido` y `ACIDO`
   coinciden, `nino` y `niño` se pliegan igual, la coincidencia es parcial y una consulta
   vacía o de solo espacios no filtra (RF-19 a RF-21).
6. El selector de ubicación, el interruptor «Riesgo alto NFPA 704» (estado anunciado con
   `aria-checked`; niveles 3 o 4 en salud, inflamabilidad o reactividad; ausentes y
   peligro específico no cuentan) y la tarjeta KPI activa se combinan por conjunción con la
   búsqueda; Biblioteca no muestra controles de ubicación ni de riesgo (RF-13, RF-14,
   RF-22 a RF-24).
7. Sin resultados se muestra «0 resultados», el mensaje de vacío en español y la acción
   «Limpiar filtros», que deja la tarjeta KPI en Total, la búsqueda vacía, «Todas las
   ubicaciones», el interruptor apagado y la página 1; no quedan filas obsoletas y las KPI
   conservan los totales globales (RF-25).
8. La tabla pagina de 25 en 25 en orden alfabético con plegado NFKD, `ñ`→`n`, orden por
   code point y empate por `id` ascendente; nunca renderiza más de 25 filas; al filtrar o
   cambiar de sección vuelve a la página 1; los controles se deshabilitan en los extremos;
   muestra página actual y «Mostrando X–Y de Z» (o «0 resultados»); una página fuera de
   rango tras recarga o cambio de datos se ajusta a la última válida (RF-26 a RF-29).
9. Las tablas muestran las columnas especificadas para Reactivos y Biblioteca; el Stock usa
   los formatos exactos (`500 ml · 2 envases`, `500 ml`, `2 envases`, `—`, entre otros); la
   Zona/Ubicación usa `Zona · Ubicación` solo cuando procede; los números no llevan
   separador de miles, ni notación científica, ni ceros innecesarios (`500`, `1.5`), sin
   redondear el valor almacenado; los ausentes se muestran `—` en tabla y `Sin dato` en
   ficha, sin literales técnicos (RF-30 a RF-34).
10. El indicador NFPA muestra los cuatro cuadros en orden y color correctos, con `—` gris
    para datos ausentes; el peligro específico muestra el texto completo si tiene 4
    caracteres o menos, los primeros 4 más `…` si tiene más de 4, o `—` si falta, con el
    texto completo en tooltip, `aria-label` y ficha; la descripción accesible nombra los
    cuatro campos con su valor o «sin dato» (RF-35, RF-36).
11. Al pulsar o activar con teclado (Enter o Espacio, sin desplazar la página) una fila se
    abre la ficha modal: en Reactivos muestra los 16 bloques en el orden de RF-39 con todos
    los datos normalizados, sin ocultar ninguno y sin el identificador interno; en
    Biblioteca muestra Título, Autor, Categoría, Código y Estado de préstamo, visible como
    «Disponible»/«Prestado»; la modal tiene `role="dialog"`, `aria-modal="true"` y
    `aria-label` con el nombre o título, foco inicial dentro, foco atrapado, cierre con
    botón, Escape o clic fuera, devolución del foco a la fila origen y en 375 px se desplaza
    en vertical sin scroll horizontal (RF-38 a RF-42).
12. El indicador NFPA (`nfpa_badge`) y el contenedor de tabla (`data_table_shell`) existen
    como componentes reutilizables en `components/`, parametrizados y sin dependencia de la
    pantalla de consulta ni de los modelos del inventario (RF-43).
13. (a) Toda la lógica pura de RF-44 (normalización, filtrado, orden, paginación, formatos,
    agregados KPI, riesgo alto NFPA y restablecimiento) tiene pruebas con `uv run pytest`,
    sin dependencias nuevas, todas en verde. (b) Existe una matriz de trazabilidad RF ↔
    prueba automatizada o verificación documentada en navegador con el MCP
    `chrome-devtools` (capturas/evidencia) para los RF de interfaz; no se exige `pytest`
    para RF puramente visuales si no hay herramienta de UI; cualquier automatización de
    pruebas de interfaz futura que añada dependencias requerirá autorización explícita
    (RF-44, RNF-8).
14. Los conteos y resultados se calculan desde el inventario vigente y se actualizan al
    recargarlo, sin valores fijos; con inventario vacío en una sección se muestran KPI en 0
    y mensajes de vacío mientras la otra sigue operativa; ante fallo de lectura se muestra
    un mensaje en español sin trazas con botón «Reintentar» y sidebar/KPI con `—` (RF-45 a
    RF-47).
15. La consulta es de solo lectura: ninguna interacción crea, modifica ni elimina registros
    (RF-48).
16. La interfaz se ve correctamente de 375 a 1280 px sin desplazamiento horizontal; en
    375 px Reactivos mantiene al menos Nombre y NFPA y Biblioteca al menos Título y Estado
    de préstamo, con el resto en la ficha; cumple WCAG AA (≥4.5:1 en texto normal, ≥3:1 en
    texto grande y componentes), teclado, foco visible, nombres accesibles, `aria-checked`
    y áreas táctiles de 44 píxeles; se aplicó la skill `frontend-design` como guía estética
    y se validó estructuralmente con el MCP `chrome-devtools` en escritorio (≥1280×800) y
    móvil (375×812): 0 errores JavaScript en consola, `document.documentElement.scrollWidth
    <= window.innerWidth` en ambas vistas y con el modal abierto, con capturas/evidencia
    (RF-37, RF-41, RF-42, RNF-3, RNF-4, RNF-6, RNF-9).
17. La medición en la Raspberry Pi 4 (o entorno equivalente documentado) con build de
    producción y 572 registros da: primera tabla de cada sección visible en menos de 3
    segundos, cada cambio de búsqueda/filtro/página reflejado en menos de 500 ms, búsqueda
    en tiempo real con debounce de 300 ms o menos; la interfaz no requiere internet ni
    Docker y no cambia el esquema ni los datos (RNF-1, RNF-2, RNF-10).
18. Todo el texto visible está en español y no aparecen literales técnicos ni trazas
    (RNF-5).

## Dudas abiertas

No hay dudas abiertas.





