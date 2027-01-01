# Validación de interfaz con Chrome DevTools — Spec 008 (T9)

Fecha: 2027-01-01 (T9, validación final)
Alcance: RF-1 a RF-18, RNF-1 a RNF-10, criterios de finalización 1 a 11 en lo visual y lo
medible.
Claves cubiertas: `E-AJT-01` a `E-AJT-08`.
Capturas: `specs/008-ajustes-historial-etiqueta-titulo/capturas/` — **33 PNG** con prefijo
`E-AJT-*` (una por escena real; sin duplicados byte a byte tras la revisión).

## Entorno, build y método

- **MCP `chrome-devtools`:** se comprobó de nuevo en esta sesión; `list_pages` falla con
  `Protocol error (Target.setDiscoverTargets): Target closed`, por lo que **no es
  operativo** en este entorno (coherente con lo documentado en las specs 002–007). Se usó el
  procedimiento alternativo documentado: **Chrome real vía CDP**.
- **Copia aislada:** proyecto copiado en `/tmp/opencode/spec008-validation/app` (sin `.git`,
  `.venv`, `.web`, `.states`, `data`, `tests`, `specs`, `docs`, `scripts`), invocando el
  `.venv` del proyecto con `PYTHONPATH` apuntando a la copia. La BD de trabajo fue
  `data/.dev/inventario.db` de **la copia**, creada copiando byte a byte
  `data/inventario.db` real (solo lectura) y migrando únicamente esa copia con
  `db.init_db()`. La BD real y el `.xlsx` original **no se abrieron en escritura** en ningún
  momento.
- **Datos de prueba (solo en la copia):** la copia partió de 493 reactivos, 79 materiales,
  0 responsables y 0 entradas de bitácora. Se añadieron en la copia un reactivo con zona
  real «Total» y un material con categoría real «Total» (la copia queda con **494 reactivos
  y 80 materiales**, solo como dato de prueba), los responsables «Ana Pérez» y «Beto», y
  entradas de bitácora sintéticas (3 iniciales, luego 1, y vaciados/altas directas en la
  copia para simular otra sesión). Todo esto es exclusivo de la copia; la BD real y el
  `.xlsx` quedaron intactos.
- **Aplicación:** `reflex run --env prod --single-port --frontend-port 3031
  --backend-port 3031` desde la copia con `INVENTARIO_BD` apuntando a su
  `data/.dev/inventario.db` (Reflex 0.12.0, Python 3.13.14). No se usó ni se detuvo el
  servidor de desarrollo del usuario que ya estaba en marcha (puertos 3000/8000 y su
  `data/.dev` del proyecto, ajenos a esta validación).
- **Navegador y CDP:** **Google Chrome 159.0.8154.113** real en Windows,
  `--headless=new --remote-debugging-port=9222` con perfil temporal
  `C:\Windows\Temp\spec008-chrome`, controlado por CDP desde **Node v24.15.0** de Windows:
  `Runtime.evaluate`, `Page.captureScreenshot`, `Page.navigate`, `Page.reload`,
  `Emulation.setDeviceMetricsOverride`, `Input.dispatchMouseEvent`,
  `Input.dispatchKeyEvent`, `Input.insertText`, `Runtime.consoleAPICalled`,
  `Runtime.exceptionThrown`, `Log.entryAdded`, `Network.responseReceived` y
  `Accessibility.getFullAXTree`. No se usó el MCP ni se inventaron observaciones suyas.
- **Viewports y modos:** escritorio **1280×800** y móvil **375×812**,
  `deviceScaleFactor=1`, `mobile=false` (emulación de viewport, sin dispositivo táctil
  real). Claro y oscuro reales con el botón sol/luna (`html.light` / `html.dark`),
  comprobados en escritorio y móvil. El perfil de Chrome arrancó en oscuro por la
  preferencia del sistema y se cambió con el botón del tema.
- **Limitaciones declaradas:** (1) el MCP `chrome-devtools` no está operativo; se usó
  Chrome real vía CDP; (2) la vista móvil es emulación `mobile=false`, sin táctil ni
  dispositivo físico real; (3) las mediciones se hicieron en **WSL2 + Chrome Windows
  headless**, **no** en la Raspberry Pi 4 física ni con su build ARM64; (4) la revisión es
  por mediciones DOM/CSS, árbol de accesibilidad, foco/teclado y capturas, no una
  inspección píxel a píxel por una persona; (5) la copia contiene los datos de prueba y las
  mutaciones de los flujos (reactivo/material «Total», responsables y entradas de bitácora);
  (6) los flujos de «otra sesión» (RF-15 y RF-16) se reprodujeron insertando/borrando filas
  directamente en la BD de la copia mientras el diálogo estaba abierto, no con una segunda
  pestaña real de la interfaz: el efecto sobre la BD es el mismo y la confirmación lee la
  BD vigente en su transacción; (7) en T9 la medición de rendimiento con 5.000 entradas
  (RNF-2) y la exportación `.xlsx` se cubrieron en T8 y no se repitieron en T9; la medición
  de RNF-2 se repitió después en build de producción y Chrome real vía CDP (ver sección
  «Rendimiento RNF-2»); (8) las capturas de
  escritorio muestran el viewport en su posición superior salvo que el flujo desplazara el
  control; (9) la copia de trabajo se eliminó al terminar.

## Rendimiento RNF-2 (5.000 entradas)

### Medición de T8 (capa Python, sin navegador)

Registrada en la matriz `tests/test_trazabilidad_008.py` (RNF-2), sobre una base
temporal con 5.000 entradas sintéticas: `_leer_historial` mediana **24,7 ms**; vista con
carga, sincronización de estado, derivados y árbol de componentes mediana **47,2 ms**
(cota < 3 s); limpieza con confirmación, recarga, estado y árbol mediana **11,6 ms**
(cota < 500 ms); memoria pico del proceso **119,2 MB** (cota 2 GB). El script original de
T8 no se conservó en el repositorio; el siguiente equivalente es reproducible (base
temporal en `tmp_path`-like; nunca `data/inventario.db`) y al re-ejecutarlo en la
corrección dio lectura **21,9 ms**, vista **30,9 ms**, limpieza **1,8 ms** y pico
**109,8 MB**:

```python
import os, resource, statistics, tempfile, time
from datetime import datetime, timedelta
from pathlib import Path
from sqlalchemy import delete, select

carpeta = tempfile.TemporaryDirectory(prefix="rnf2-")
ruta = Path(carpeta.name) / "inventario.db"
os.environ["INVENTARIO_BD"] = str(ruta)
os.environ.setdefault("PYTEST_CURRENT_TEST", "medicion-rnf2")
from inventario_ibe import db
from inventario_ibe.estado import EstadoConsulta, _leer_historial
from inventario_ibe.models import HistorialCambio, Responsable

db.init_db(ruta)
motor = db.crear_motor(ruta)
base = datetime(2026, 12, 1)
with db.fabrica_sesiones(motor)() as s:
    s.add(Responsable(nombre="Ana Pérez"))
    s.bulk_save_objects([
        HistorialCambio(fecha_hora=base + timedelta(seconds=i), responsable="Ana Pérez",
                        tipo_accion="edición", tipo_registro="reactivo",
                        nombre_registro=f"Reactivo {i}", impacto=f"Impacto {i}")
        for i in range(5000)
    ])
    s.commit()
s = EstadoConsulta(); s.cargar_inventario()
def mediana(fn, veces):
    t = []
    for _ in range(veces):
        a = time.perf_counter(); fn(); t.append((time.perf_counter() - a) * 1000)
    return round(statistics.median(t), 1)
lectura = mediana(_leer_historial, 20)
def vista():
    s.cargar_inventario(); _ = (s.historial_filas_vista, s.resumen_historial,
                                s.pagina_historial, s.total_paginas_historial)
vista_ms = mediana(vista, 15)
# Limpieza: sembrar de nuevo 5000 entradas, abrir el diálogo y confirmar
def sembrar():
    with db.fabrica_sesiones(motor)() as sesion:
        sesion.execute(delete(HistorialCambio))
        sesion.bulk_save_objects([
            HistorialCambio(fecha_hora=base + timedelta(seconds=i),
                            responsable="Ana Pérez", tipo_accion="edición",
                            tipo_registro="reactivo", nombre_registro=f"Reactivo {i}",
                            impacto=f"Impacto {i}") for i in range(5000)
        ])
        sesion.commit()
tiempos = []
for _ in range(3):
    sembrar(); s.cargar_inventario()
    s.seleccionar_responsable("Ana Pérez"); s.abrir_limpieza_historial()
    a = time.perf_counter(); s.confirmar_limpieza_historial()
    _ = (s.historial_filas_vista, s.resumen_historial)
    tiempos.append((time.perf_counter() - a) * 1000)
limpieza_ms = round(statistics.median(tiempos), 1)
pico_mb = round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024, 1)
print(lectura, vista_ms, limpieza_ms, pico_mb)
motor.dispose(); carpeta.cleanup()
```

### Medición en build de producción con Chrome real (corrección posterior)

Sí se pudo repetir la medición con build de producción en Chrome real vía CDP:

- **Entorno:** WSL2 x86_64 (`Linux IkerPC 6.18.58.1-microsoft-standard-WSL2`), Python
  3.13.14, Reflex 0.12.0; Chrome real Windows **159.0.8154.113** headless
  (`--headless=new --remote-debugging-port=9223`) y Node Windows **v24.15.0**. El build de
  producción (`Creating Production Build` completado por `reflex run --env prod
  --single-port --frontend-port 3032 --backend-port 3032`) se ejecutó en una copia aislada
  `/tmp/opencode/spec008-rnf2/app` (sin `.git`, `.venv`, `.web` ni datos reales), con una
  copia byte a byte de la BD real en su `data/.dev/inventario.db` y 5.000 entradas
  sintéticas más el responsable «Ana Pérez» solo en la copia. No se tocaron la BD real, el
  `.xlsx` original, el `reflex run` del usuario (3000/8000) ni su `data/.dev`; puerto 3032
  propio.
- **Método reproducible:** CDP (`Page.navigate`, `Runtime.evaluate`,
  `Emulation.setDeviceMetricsOverride` 1280×800, `Network.setCacheDisabled`,
  `Input.dispatchMouseEvent` para clic real), tres repeticiones. Para la **vista** se
  cronometra desde `Page.navigate` hasta que la tabla muestra 25 filas, «Mostrando 1–25 de
  5000» y «Página 1 de 200» (incluye lectura de las 5000 entradas, sincronización del
  estado y renderizado). Para la **limpieza** se abre «Limpiar historial», se pulsa
  «Limpiar historial (confirmar)» y se cronometra hasta ver 1 fila, «Mostrando 1–1 de 1» y
  el anuncio «5000 entradas eliminadas del historial».
- **Cifras medidas:** carga de datos del historial (contador 5000 en navegación)
  158 / 146 / 160 ms (mediana **158 ms**); navegación + lectura + sincronización + render de
  la vista del historial 296 / 165 / 166 ms (mediana **166 ms**, cota **< 3 s**); limpieza
  confirmada (diálogo abierto → confirmar → `DELETE`+`INSERT` → recarga → fila única y
  anuncio) 32 / 43 / 36 ms (mediana **36 ms**, cota **< 500 ms**); 0 errores de consola,
  0 excepciones, 0 errores de log y 0 respuestas 4xx/5xx. Memoria: RSS del servidor de la
  copia 147.984 kB (VmHWM 154.368 kB, ~150 MiB) y heap JS usado 12,75 MB (límite registrado
  4.395 MB), muy por debajo de **2 GB**.
- **Higiene:** servidor de la copia y Chrome headless propios detenidos; copia aislada,
  perfil de Chrome y scripts CDP temporales eliminados; sin WAL/SHM ni temporales propios;
  huellas de la BD real (`f4aa23a6…`) y del Excel (`1618286e…`) verificadas intactas.

## Defectos detectados y corregidos durante la validación

1. **El foco no llegaba al título de la sección tras RF-15 (RF-15, RF-10, RNF-4).** Al
   confirmar la limpieza cuando otra sesión había dejado la bitácora vacía, el diálogo se
   cerraba correctamente, pero `document.activeElement` quedaba en `BODY` en lugar del
   `h1#historial-titulo`: el `h1` no llevaba `tabindex="-1"` y `el.focus()` no tiene efecto
   sobre un encabezado no enfocable. Se corrigió en
   `inventario_ibe/components/layout.py` (`titulo_seccion` añade `tab_index=-1` cuando se
   pasa `id_elemento`) y se amplió la aserción de
   `tests/test_pulido_interfaz.py::test_titulo_seccion_acepta_id_elemento_sin_cambiar_su_llamada_por_defecto`
   para exigir que el título con `id` pueda recibir foco. Revalidado en Chrome: escritorio
   `activeElement` = `H1#historial-titulo` y móvil 375 `H1#historial-titulo` (detalle en
   `E-AJT-06`). Sin cambios de esquema, lógica de negocio ni dependencias; `uv run pytest
   -q` sigue en **1293 passed**.
2. No se detectó ningún otro defecto en los flujos validados.

## Registro transversal: los ceros (todas las sesiones CDP de T9)

Medido en las 7 sesiones CDP de esta validación (tarjetas/título, botón, diálogo,
confirmación, cambios entre sesiones, contraste y capturas extra):

- **0 errores de consola/excepciones/log/red:** `Runtime.consoleAPICalled` tipo error = **0**;
  `Runtime.exceptionThrown` = **0**; `Log.entryAdded` nivel error = **0**;
  `Network.responseReceived` 4xx/5xx = **0**.
- **0 desplazamiento horizontal:** `document.documentElement.scrollWidth <= window.innerWidth`
  en todos los estados medidos: escritorio `1265/1280` o `1280/1280`; móvil `360/375` o
  `375/375` (también con diálogo y cajón abiertos). Ninguna medición superó `innerWidth`.
- **0 diálogos anidados:** máximo observado **1** modal (`alertdialog`) a la vez; el aviso
  de responsable se muestra dentro del propio diálogo de limpieza, sin abrir el popover
  (`popovers=0`).

## Evidencias por clave

### E-AJT-01 — Tarjeta «Total» en Reactivos y Biblioteca, y colisión con un valor real «Total»

- **Reactivos, escritorio claro (1280×800):** primera tarjeta visible **«Total 494»**
  (`aria-pressed="true"`, sin `aria-label` adicional, icono `flask-conical`); tarjetas
  «Estantes 198» (`package`), «Nevera 263» (`snowflake`), «Mesón 3 central 32» (`table`); y
  una tarjeta propia para la **zona real «Total»** con texto «Total 1», sin icono
  (`svg=false`) y `aria-label="Zona: Total, 1 reactivos"` (nombre accesible distinto del de
  la tarjeta «Total»). Al pulsar la tarjeta de la zona real: `aria-pressed="true"` solo en
  ella, la tarjeta «Total 494» queda `false`, la tabla muestra **1 fila** y aparece
  «Limpiar filtros de Reactivos» (nombre accesible visible), lo que confirma que es un
  filtro activo. Al pulsar la tarjeta «Total»: vuelve `aria-pressed="true"` a «Total 494»,
  la zona real queda inactiva, desaparece «Limpiar filtros» y no se filtra por el texto
  «Total». `scrollWidth/innerWidth = 1280/1280` con el filtro (y `1265/1280` sin él).
- **Biblioteca, escritorio claro:** primera tarjeta **«Total 80»** (`book-open`, sin
  `aria-label`); categorías reales sin icono; la **categoría real «Total»** muestra «Total
  1», sin icono y `aria-label="Categoría: Total, 1 materiales bibliográficos"`. Al pulsarla:
  tarjeta activa, **1 fila** y «Limpiar filtros de Biblioteca» visible; al pulsar «Total»
  vuelve a la tarjeta sin filtro y desaparece la acción.
- **Móvil (375×812) y oscuro:** las mismas tarjetas y nombres accesibles en claro y oscuro,
  en ambas secciones; `scrollWidth/innerWidth = 375/375`; sin errores. En oscuro las
  tarjetas inactivas usan el texto principal del tema y la activa el acento suave/fuerte
  (contraste en `E-AJT-07`).
- **Árbol de accesibilidad:** botones `Total 494`, `Zona: Total, 1 reactivos` (Reactivos) y
  `Total 80`, `Categoría: Total, 1 materiales bibliográficos` (Biblioteca), con
  `ignored=false`.
- Capturas (10): `E-AJT-01-reactivos-escritorio-claro.png`,
  `E-AJT-01-reactivos-escritorio-oscuro.png`,
  `E-AJT-01-reactivos-filtro-total-escritorio-claro.png`,
  `E-AJT-01-biblioteca-escritorio-claro.png`,
  `E-AJT-01-biblioteca-escritorio-oscuro.png`,
  `E-AJT-01-biblioteca-filtro-total-escritorio-claro.png`,
  `E-AJT-01-reactivos-movil-claro.png`, `E-AJT-01-reactivos-movil-oscuro.png`,
  `E-AJT-01-biblioteca-movil-claro.png`, `E-AJT-01-biblioteca-movil-oscuro.png`.

### E-AJT-02 — Título de la aplicación destacado en barra lateral y cajón móvil

- **Barra lateral de escritorio (1280×800), claro y oscuro:** el párrafo del título conserva
  el texto único «Inventario del Laboratorio de Biofísica» y mide **22 px / peso 600 /
  interletra −0,44 px (= −0,02 em) / altura de línea 26,4 px (= 1,2)**, color
  `rgb(15, 23, 42)` en claro y `rgb(248, 250, 252)` en oscuro; ocupa 239 px de ancho y 91 px
  de alto (**3 líneas**, sin recorte). La barra mide 240×800; `scrollHeight = clientHeight =
  800` (**diferencia 0 px**) y no hay contenedores con scroll vertical interno. Los dos
  logos miden 48×48 px (`top=16, bottom=64`), los **cuatro** botones de navegación quedan
  entre `top=167` y `bottom=347`, y el pie (chip del responsable) queda visible en
  `top=721, bottom=757`; `allFooterVisible=true`.
- **Cajón móvil (375×812), claro y oscuro:** el título del panel (`h2`) mide **22 px / 600 /
  −0,44 px / 26,4 px**, en 2 líneas (263×61 px) dentro de un cajón de 288×812;
  `titleInTopbar=false` y **1 sola ocurrencia visible** del título (solo en el cajón). El
  panel expone el título como nombre accesible
  (`aria-labelledby` → «Inventario del Laboratorio de Biofísica») y el subtítulo
  institucional como descripción accesible (`aria-describedby` → «IBE · Facultad de
  Ciencias · UCV»); conserva los **cuatro** botones de navegación. `scrollWidth/innerWidth =
  375/375`.
- Capturas (2): `E-AJT-02-drawer-movil-claro.png`,
  `E-AJT-02-drawer-movil-oscuro.png`. La barra lateral de escritorio con el título se ve
  en `E-AJT-01-biblioteca-escritorio-claro.png` y
  `E-AJT-01-biblioteca-escritorio-oscuro.png` (misma escena; sin archivo duplicado).

### E-AJT-03 — Botón «Limpiar historial»: visible, secundario, deshabilitado con bitácora vacía y habilitado con entradas

- **Historial vacío (escritorio claro y oscuro):** la barra de acciones contiene exactamente
  «Exportar .xlsx» y «Limpiar historial»; **0** botones primarios visibles. El botón
  «Limpiar historial» es visible, tiene `aria-label="Limpiar historial de cambios"`, icono
  `trash-2` con `aria-hidden="true"`, y está **deshabilitado** (`disabled=true`, 36 px de
  alto en escritorio). El clic sobre el botón deshabilitado no abre ningún diálogo
  (`alertdialog=0`). La vista muestra el estado vacío «No hay movimientos registrados en el
  historial.», 0 filas y el contador de navegación «Historial de Cambios 0».
- **Con 3 entradas (escritorio claro y oscuro):** el botón está **habilitado**, conserva
  texto, `aria-label` e icono oculto; 3 filas, resumen «Mostrando 1–3 de 3» y contador de
  la sección en 3. Sigue sin haber botón primario en la barra del historial.
- **Móvil (375×812):** el botón mide **44 px** de alto en vacío (claro, deshabilitado) y con
  entradas (claro y oscuro, habilitado); `scrollWidth/innerWidth = 375/375`.
- Capturas (7): `E-AJT-03-historial-vacio-escritorio-claro.png`,
  `E-AJT-03-historial-vacio-escritorio-oscuro.png`,
  `E-AJT-03-historial-vacio-movil-claro.png`,
  `E-AJT-03-historial-con-entradas-escritorio-claro.png`,
  `E-AJT-03-historial-con-entradas-escritorio-oscuro.png`,
  `E-AJT-03-historial-con-entradas-movil-claro.png`,
  `E-AJT-03-historial-con-entradas-movil-oscuro.png`.

### E-AJT-04 — Diálogo de limpieza: conteo, irreversibilidad, foco atrapado y devuelto, cancelar/Escape

- **Contenido (escritorio 1280×800 claro, con 3 entradas y responsable activo):** un único
  `alertdialog` con `aria-modal="true"` y `aria-label="Limpiar el historial de cambios"`;
  caja de 480×330,6 px centrada (left 400). Título «Limpiar el historial de cambios»
  (22 px / 600 / −0,44 px). Descripción observada en T9 (cita histórica; texto ajustado
  después, ver nota de correcciones posteriores): «Se eliminarán 3 entradas del historial.
  Esta acción es irreversible y las entradas borradas no se podrán recuperar.» En el código
  vigente la descripción es «Se eliminarán 3 entradas del historial.» y la irreversibilidad
  aparece una sola vez en el aviso. Tres avisos adicionales: «La limpieza es irreversible:
  las entradas borradas no se podrán recuperar.», «El inventario de reactivos y materiales
  bibliográficos no se modifica.» y «Se registrará una entrada nueva en el historial con el
  responsable y el número de entradas eliminadas.». Sin alerta de responsable (`alert=null`).
  Botones: «Cancelar»
  (`aria-label="Cancelar limpieza del historial"`, 39 px) y «Limpiar historial»
  (`aria-label="Limpiar historial (confirmar)"`, 39 px, tratamiento de peligro:
  fondo `rgb(185, 28, 28)`, texto blanco). Sin popovers y sin diálogos anidados
  (`allDialogs=1`).
- **Foco:** al abrir, el foco inicial queda dentro del diálogo (botón «Cancelar»). Tras
  **8 Tab y 3 Shift+Tab**, el `activeElement` permanece siempre dentro del diálogo
  (alternando los dos botones): `focoAtrapado=true` (11/11 mediciones). Al **Cancelar** el
  diálogo se cierra, no cambia ninguna fila (siguen 3, «Mostrando 1–3 de 3») y el foco
  vuelve a `#boton-limpiar-historial` (`aria-label="Limpiar historial de cambios"`). Con
  **Escape** ocurre lo mismo: 3 filas intactas y foco devuelto al botón.
- **Oscuro y móvil:** en oscuro el diálogo mantiene estructura y foco (fondo
  `rgb(30, 41, 59)`, texto `rgb(248, 250, 252)`; botón de confirmación fondo
  `rgb(248, 113, 113)`). En **375×812** claro el diálogo mide 345 px de ancho
  (`left=16, right=361`, dentro de 375) y 374,8 px de alto; los dos botones miden **44 px**
  de alto; foco atrapado en 4/4 Tab y devuelto al botón tras Escape; 3 filas intactas;
  `scroll 375/375`. En móvil oscuro: diálogo 345×374,8, fondo `rgb(30, 41, 59)`, botones de
  44 px, `scroll 375/375`.
- Capturas (4): `E-AJT-04-dialogo-limpiar-escritorio-claro.png`,
  `E-AJT-04-dialogo-limpiar-escritorio-oscuro.png`,
  `E-AJT-04-dialogo-limpiar-movil-claro.png`,
  `E-AJT-04-dialogo-limpiar-movil-oscuro.png`.

### E-AJT-05 — Responsable activo requerido en el diálogo y confirmación con vaciado

- **Sin responsable activo (chip «Sin responsable», escritorio claro):** el diálogo se abre
  sin exigir responsable y muestra en su interior el aviso literal con `role="alert"`:
  «Selecciona un responsable para realizar cambios.». No se abre el popover
  (`popovers=0`) ni otro modal (`allDialogs=1`); el foco inicial sigue dentro del diálogo.
- **Confirmar sin responsable:** el diálogo permanece abierto con el mismo aviso; la vista
  de fondo conserva 3 filas y «Mostrando 1–3 de 3» (no se borra ni se escribe nada). Al
  cancelar, el diálogo se cierra, las 3 filas siguen intactas y el foco vuelve a
  `#boton-limpiar-historial`.
- **Flujo cerrar → elegir responsable → reabrir → confirmar:** al elegir «Ana Pérez» en el
  popover del chip, el chip expone «Responsable activo: Ana Pérez» y
  `localStorage.responsable_activo = "Ana Pérez"`. Al reabrir el diálogo ya no hay aviso
  (`alert=null`). Al confirmar:
  - el diálogo se cierra y el foco vuelve a `#boton-limpiar-historial`;
  - la vista muestra **1 fila**: `01/01/2027 16:17:18 Ana Pérez limpieza de historial
    Historial: Todas las entradas 3 entradas eliminadas del historial`; resumen
    «Mostrando 1–1 de 1»; «Anterior» y «Siguiente» deshabilitados; contador de la sección
    «Historial de Cambios 1»; botón «Limpiar historial» habilitado (hay 1 entrada);
  - región de estado de la propia vista con `role="status"` y `aria-live="polite"` que
    anuncia «3 entradas eliminadas del historial»;
  - en la BD de la copia queda exactamente 1 entrada con `tipo_accion="limpieza de
    historial"`, `tipo_registro="historial"`, `nombre_registro="Todas las entradas"`,
    `impacto="3 entradas eliminadas del historial"`, responsable «Ana Pérez»;
  - inventario y responsables de la copia intactos (494 reactivos, 80 materiales, 2
    responsables).
- **Oscuro y móvil:** tras limpiar, en oscuro se mantiene la fila y el anuncio; en móvil
  (375×812) la fila, el resumen, la paginación deshabilitada y el contador en 1 se muestran
  igual, con `scroll 375/375` y botón de 44 px.
- Capturas (4): `E-AJT-05-dialogo-sin-responsable-escritorio-claro.png` (sirve también
  para «confirmar sin responsable», que muestra el mismo diálogo con el mismo aviso),
  `E-AJT-05-historial-tras-limpiar-escritorio-claro.png`,
  `E-AJT-05-historial-tras-limpiar-escritorio-oscuro.png`,
  `E-AJT-05-historial-tras-limpiar-movil-claro.png`. El diálogo con responsable activo se
  ve en `E-AJT-04-dialogo-limpiar-escritorio-claro.png` (misma escena; sin duplicado).

### E-AJT-06 — Cambios entre sesiones (RF-16), vaciado externo (RF-15) y foco al título

- **Singular:** con 1 entrada en la bitácora, el diálogo mostraba en T9 (cita histórica;
  texto ajustado después, ver nota de correcciones posteriores) «Se eliminará 1 entrada del
  historial. Esta acción es irreversible y las entradas borradas no se podrán recuperar.».
  En el código vigente la descripción es «Se eliminará 1 entrada del historial.» y la
  irreversibilidad aparece una sola vez en el aviso del diálogo.
- **El historial cambió entre abrir y confirmar:** con el diálogo abierto indicando 1
  entrada, se añadió 1 fila en la BD de la copia (simulación de otra sesión). Al confirmar:
  no se borra ni se escribe nada; el diálogo sigue abierto con la alerta literal
  `role="alert"` «El historial cambió. Vuelve a intentarlo.»; la descripción del conteo se
  actualiza a «Se eliminarán 2 entradas del historial. …»; la vista de fondo se refresca a
  2 filas («Mostrando 1–2 de 2»); el foco sigue dentro del diálogo. Una segunda
  confirmación con el conteo actualizado procede: queda **1 fila** con «limpieza de
  historial», impacto «2 entradas eliminadas del historial», resumen «Mostrando 1–1 de 1»,
  contador de la sección en 1, anuncio «2 entradas eliminadas del historial» en la región
  de estado y foco de vuelta al botón «Limpiar historial».
- **Confirmar cuando la bitácora quedó vacía desde otra sesión (RF-15):** con 1 entrada y el
  diálogo abierto («Se eliminará 1 entrada del historial…»), se vació la bitácora de la
  copia (simulación de otra sesión). Al confirmar: no se borra ni se registra nada, el
  diálogo se cierra, la vista queda en su estado vacío «No hay movimientos registrados en
  el historial.» (0 filas, «0 resultados»), botón «Limpiar historial» **deshabilitado**,
  contador de navegación en 0, y la región de estado anuncia «El historial ya está
  vacío.» (`role="status"`, `aria-live="polite"`). El foco pasa a `H1#historial-titulo`
  (escritorio y móvil; ver «Defectos detectados y corregidos»). En móvil, además,
  `scroll 375/375` y botón de 44 px deshabilitado.
- Capturas (6): `E-AJT-06-dialogo-una-entrada-escritorio-claro.png`,
  `E-AJT-06-aviso-historial-cambiado-escritorio-claro.png`,
  `E-AJT-06-tras-confirmar-cambio-escritorio-claro.png`,
  `E-AJT-06-historial-ya-vacio-escritorio-claro.png`,
  `E-AJT-06-historial-ya-vacio-escritorio-oscuro.png`,
  `E-AJT-06-historial-ya-vacio-movil-claro.png`.

### E-AJT-07 — Contraste AA de los textos y controles nuevos, y accesibilidad

Contraste WCAG 2.1 calculado con los colores computados reales de Chrome (umbral 4,5:1 en
texto y 3:1 en componentes/bordes). Todos los pares medidos cumplen:

| Elemento | Claro (texto / borde) | Oscuro (texto / borde) |
|---|---|---|
| Tarjeta «Total» activa (texto/fondo · borde) | **6,97:1** · 6,55:1 | **6,25:1** · 5,85:1 |
| Tarjeta «Total» inactiva (incl. zona/categoría real) | **17,06:1** · 5,67:1 | **12,24:1** · 5,00:1 |
| Título de la app en barra lateral | **17,06:1** | **13,98:1** |
| Título de la app en cajón móvil | **17,06:1** | **13,98:1** |
| Título del diálogo sobre su superficie | **17,06:1** | **13,98:1** |
| Descripción y avisos del diálogo | **7,24:1** | **9,85:1** |
| Aviso de responsable (texto/fondo · borde) | **8,20:1** · 6,18:1 | **13,22:1** · 5,29:1 |
| Botón «Cancelar» (texto · borde) | **17,06:1** · 5,67:1 | **13,98:1** · 5,71:1 |
| Botón confirmar (peligro, texto/fondo) | **6,47:1** | **5,04:1** |
| Botón «Limpiar historial» deshabilitado (calculado con `opacity: 0.45`) | **17,06:1** · 5,42:1 | **13,98:1** · 6,96:1 |
| Anuncio de la región de estado | **16,30:1** | **17,06:1** |

- El estado deshabilitado del botón «Limpiar historial» es perceptible y accesible: atributo
  `disabled`, opacidad 0,45 y texto/aria-label conservados (los controles deshabilitados
  están exentos del mínimo de contraste, y aun así los colores base cumplen).
- **Nombres accesibles (árbol AX):** `Limpiar historial de cambios` (botón de la barra y
  tras cerrar el diálogo), `Limpiar el historial de cambios` (`alertdialog`), `Cancelar
  limpieza del historial`, `Limpiar historial (confirmar)`, `Total 494`, `Zona: Total, 1
  reactivos`, `Total 80`, `Categoría: Total, 1 materiales bibliográficos`; todos con
  `ignored=false`, únicos y en español. El icono de papelera tiene `aria-hidden="true"`.
- **Accesibilidad operativa:** operación con teclado comprobada (Tab/Shift+Tab atrapados en
  el diálogo, Escape cierra y devuelve foco, `Enter`/clic reales por CDP), foco visible del
  patrón existente; avisos `role="alert"` dentro del diálogo y anuncios en región
  `role="status"` + `aria-live="polite"`; la acción destructiva no se comunica solo con
  color (texto explícito de irreversibilidad y botón de peligro con nombre accesible).
- Capturas de soporte: las de `E-AJT-01`, `E-AJT-04`, `E-AJT-05` y `E-AJT-06`.

### E-AJT-08 — Cierres: ceros, integridad, suite y limpieza

- **Ceros:** en las 7 sesiones CDP, 0 errores de consola, 0 excepciones, 0 errores de log y
  0 respuestas 4xx/5xx; en todos los estados medidos `scrollWidth <= innerWidth`
  (`1265/1280`, `1280/1280`, `360/375` o `375/375`).
- **Áreas táctiles nuevas:** botón «Limpiar historial» y botones del diálogo miden **44 px**
  de alto en móvil (375×812); en escritorio, 36/39 px dentro del sistema existente.
- **Integridad (solo lectura, intacta al cierre de la validación):**
  - `data/inventario.db` SHA-256
    `f4aa23a67f90ea546b0c8a7e8b30a62bcf81f6dae7ff0bd48e1ef9612b4253e9` (493 reactivos y 79
    materiales, sin tocar);
  - `data/inventario lab biofisica ibe.xlsx` SHA-256
    `1618286eff75a6b585524dc86a038c9cb01d154900317fa912dca78cf8f12c39`;
  - `pyproject.toml` SHA-256
    `7e61f1a5b82b8a0aaf8f20801d54d1fb712d432e05702947634cb076da1149c8` (sin dependencias
    nuevas);
  - sin cambios de esquema (`db.py` sin cambios; `models.py` solo el docstring/comentario
    de la bitácora de la spec 008);
  - la limpieza en la copia no alteró los conteos de la copia (494 reactivos, 80
    materiales) ni los responsables («Ana Pérez», «Beto»).
- **Suite:** `uv run pytest -q` → **1293 passed** en ~25 s en T9 (ejecuciones finales:
  25,35 s, 25,44 s; verde tras la corrección de foco de `E-AJT-06`; incluye la matriz de
  trazabilidad 008 y la comprobación de esta evidencia con sus capturas); tras las
  correcciones de la revisión `@reviewer`, **1297 passed** en 25,43 s.
- **Limpieza realizada:** servidor de la copia (puerto 3031) detenido; Chrome headless del
  perfil temporal `spec008-chrome` cerrado; eliminados la copia aislada
  `/tmp/opencode/spec008-validation`, el perfil temporal de Chrome, los scripts/JSON/salida
  temporales de Windows (`C:\Windows\Temp\spec008-cdp`) y los temporales propios. **No** se
  tocaron el servidor de desarrollo del usuario (`uv run reflex run` en 3000/8000) ni su
  `data/.dev` preexistente. `data/` del proyecto conserva `inventario.db`, el `.xlsx`
  original y el `data/.dev` ajeno a esta validación; no quedaron WAL/SHM nuevos ni
  `E-AJT` temporales fuera de `specs/`.

## Nota de correcciones posteriores a la validación (revisión @reviewer)

Tras la validación aprobada se aplicaron correcciones solicitadas por @reviewer sin
cambios de esquema ni dependencias:

- **RNF-2:** se documentó la medición T8 y se repitió con build de producción y Chrome
  real vía CDP (sección «Rendimiento RNF-2»): vista 166 ms y limpieza 36 ms de mediana.
- **Texto del diálogo (RF-10):** se eliminó la repetición de la irreversibilidad; el
  mensaje del diálogo queda «Se eliminarán N entradas del historial.» y la advertencia
  «La limpieza es irreversible: las entradas borradas no se podrán recuperar.» aparece una
  sola vez en el contenido. Las capturas de `E-AJT-04` y `E-AJT-06` son de T9 y muestran
  la frase anterior en la descripción; la verificación estructural y de estado actualizada
  exige que la irreversibilidad aparezca exactamente una vez en el diálogo.
- **Capturas:** se eliminaron los 4 PNG duplicados byte a byte y las referencias se
  actualizaron a la captura única de cada escena (33 PNG en total, sin duplicados).
- **Lógica pura (RNF-6):** `puede_limpiar_historial` y `mensaje_limpieza_historial` se
  extrajeron a `gestion/bitacora.py` sin `reflex`; `estado.py` los consume conservando
  sus nombres públicos y sin `.commit(`.
- **Exportación tras limpiar (RF-18):** nueva prueba
  `test_exportacion.py::test_exportar_historial_tras_limpiar_incluye_la_entrada_de_limpieza`
  que verifica las seis columnas y la fila de limpieza (singular y plural) en `tmp_path`.
