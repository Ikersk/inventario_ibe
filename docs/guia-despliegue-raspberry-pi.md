# Guía de despliegue en Raspberry Pi 4 — Inventario IBE (UCV)

Guía operativa para instalar y dejar en servicio el **Inventario del Laboratorio de
Biofísica (IBE - UCV)** en una Raspberry Pi 4 en la red local del laboratorio. Está
pensada para copiar y pegar los comandos, sustituyendo los marcadores `<USUARIO>`,
`<IP_PI>` y `<RUTA>` por los valores reales.

---

## 1. Objetivo, alcance y requisitos

**Objetivo.** Servir la aplicación web del inventario (consulta, gestión, historial y
exportación `.xlsx`) de forma permanente en la Raspberry Pi 4, accesible desde los equipos
y móviles de la red local del laboratorio, con arranque automático y reinicio tras fallo
o corte de luz.

**Alcance de esta guía.**

- Preparación del paquete en el PC de desarrollo y transferencia a la Pi.
- Instalación de dependencias, base de datos y primer arranque.
- Servicio `systemd` definitivo, red local, verificación, backups, actualización y
  rollback.
- Estado del arte real de esta versión (spec 008): lo que funciona y lo que queda
  pendiente.

**Requisitos.**

| Elemento | Requisito |
|---|---|
| Hardware | **Raspberry Pi 4, ARM64, 2 GB de RAM** |
| Sistema | **Debian 13 (Raspberry Pi OS 64 bits)** |
| Internet | La Pi **sí tiene acceso a internet** (descarga de `uv`, Python 3.13, dependencias y `bun`/paquetes frontend). No hace falta paquete offline. |
| Red | LAN del laboratorio con acceso a la Pi; los clientes usan un navegador moderno (PC, laptop o móvil). |
| Software | Python 3.13, Reflex 0.12, SQLite WAL, SQLAlchemy 2.0, `uv`. **Sin Docker** (prohibido por la constitución del proyecto y por los 2 GB de RAM). |
| Puertos | `3000/tcp` por defecto (o `80/tcp` si se elige la variante del apartado 4). |
| Datos | `data/inventario lab biofisica ibe.xlsx` (original, **nunca se modifica**) y `data/inventario.db` (BD real, fuera de git). |

**Repo y rama de referencia.**

- Repositorio: `https://github.com/Ikersk/inventario_ibe.git`
- Rama a desplegar: `test`
- Commit último verificado (spec 008): `c4b86c4` — «spec 008: ajustes de historial, etiqueta y título»
- La spec 008 **no añade dependencias ni cambios de esquema** respecto a las specs 001–007.

**Datos de referencia (no tocar el Excel).**

- Excel original: `data/inventario lab biofisica ibe.xlsx`
  SHA-256 `1618286eff75a6b585524dc86a038c9cb01d154900317fa912dca78cf8f12c39`
- BD real de referencia (PC de desarrollo): `data/inventario.db`, 493 reactivos y
  79 materiales bibliográficos, SHA-256
  `f4aa23a67f90ea546b0c8a7e8b30a62bcf81f6dae7ff0bd48e1ef9612b4253e9`.
- `scripts/seed_excel.py` crea/carga la BD desde el Excel y **sustituye por completo las
  tablas de inventario** (`reactivo` y `material_bibliografico`). Contra una BD con datos
  exige **autorización explícita** antes de ejecutarlo.

---

## 2. Preparación en el PC de desarrollo

Todos los comandos se ejecutan en la raíz del proyecto en el PC de desarrollo.

### 2.1. Comprobar rama, commit y estado

```bash
git fetch origin
git checkout test
git pull --ff-only origin test
git log --oneline -1          # debe ser c4b86c4 (o el commit acordado)
git status --short            # sin cambios sin commitear que no se vayan a desplegar
```

### 2.2. Comprobar la suite de pruebas (recomendado)

```bash
uv sync
uv run pytest -q
```

Resultado esperado: todas las pruebas en verde (**1297 passed** en el commit `c4b86c4`).
Las pruebas usan bases temporales y **no tocan** `data/inventario.db`.

### 2.3. Compilar el frontend de producción en el PC de desarrollo

Según `AGENTS.md`, el build de producción se compila en el PC de desarrollo (no en la
Pi):

```bash
uv run reflex export
```

- Genera `frontend.zip` y `backend.zip` **en la raíz del proyecto** por defecto
  (`--zip-dest-dir` permite elegir otra carpeta, p. ej. fuera del repo). No los commitees:
  no están en `.gitignore` y son artefactos de build; bórralos o muévelos a
  `/tmp/opencode/` cuando termines.
- El `backend.zip` incluye la app sin `.venv` ni `.db` por defecto; el `frontend.zip`
  contiene el build estático de `.web/build/client`.

> **Aviso honesto (Reflex 0.12, verificado):** aunque se ejecute `reflex export` en el PC,
> al arrancar `uv run reflex run --env prod --single-port` en la Pi, Reflex **recompila el
> frontend en la máquina donde arranca** (usa su propio `bun`, que descarga/instala la
> primera vez y necesita internet). Por eso `frontend.zip`/`backend.zip` **no evitan** la
> compilación en la Pi en el flujo actual. El apartado 11 recoge como pendiente definir
> cómo servir el build precompilado sin recompilar; no hay un comando verificado para eso
> todavía. Como mitigación para los 2 GB de RAM de la Pi, activa swap (apartados 2.5
> y 4).

### 2.4. Empaquetar el repo para transferirlo

`git archive` empaqueta solo archivos versionados del commit indicado (incluye el Excel
original; excluye `.venv`, `.web`, `.states`, `data/inventario.db` y cualquier `.db` por
estar ignorados). Es el método principal:

```bash
git archive --format=tar.gz --prefix=inventario_ibe/ \
  -o /tmp/opencode/inventario_ibe.tar.gz test
sha256sum /tmp/opencode/inventario_ibe.tar.gz
```

Alternativa si el repo en `test` es accesible desde la Pi y se prefiere clonar (requiere
internet y permisos de lectura en GitHub; no ejecutar ambos métodos a la vez):

```bash
# Solo en la Pi, en lugar de transferir el tar.gz:
git clone -b test https://github.com/Ikersk/inventario_ibe.git inventario_ibe
```

### 2.5. Swap opcional si se prevé que la Pi compile

La Pi de 2 GB puede quedarse sin memoria durante la **primera compilación de producción**
(`Creating Production Build`). Se recomienda activar **1–2 GB de swap** en la Pi antes del
primer arranque (comandos en el apartado 3.6).

### 2.6. Transferir a la Pi

Por `scp`:

```bash
scp /tmp/opencode/inventario_ibe.tar.gz <USUARIO>@<IP_PI>:/home/<USUARIO>/
```

Por `rsync` (equivalente, reanudable):

```bash
rsync -avh --progress /tmp/opencode/inventario_ibe.tar.gz <USUARIO>@<IP_PI>:/home/<USUARIO>/
```

Por USB: copia `inventario_ibe.tar.gz` a un pendrive montado en la Pi y luego trabaja
desde ahí con el mismo `tar -xzf`.

Si vas a reutilizar la BD ya cargada del PC en lugar de regenerarla con
`seed_excel.py`, transfiere también una copia consistente (ver apartado 7.1):

```bash
scp /tmp/opencode/inventario.db <USUARIO>@<IP_PI>:/home/<USUARIO>/inventario.db
```

---

## 3. Instalación en la Pi paso a paso

Entra por SSH con un usuario normal (no `root`):

```bash
ssh <USUARIO>@<IP_PI>
```

### 3.1. Actualizar el sistema e instalar utilidades básicas

```bash
sudo apt update
sudo apt full-upgrade -y
sudo apt install -y curl ca-certificates git sqlite3
```

`sqlite3` se usa para consultas de verificación y para backups consistentes de la BD
(apartado 7.1). Si `apt full-upgrade` instala un kernel nuevo, reinicia antes de seguir:

```bash
sudo reboot
```

### 3.2. Instalar `uv`

Script oficial de Astral (instala en `/home/<USUARIO>/.local/bin/uv`):

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
export PATH="$HOME/.local/bin:$PATH"
uv --version
```

Para que el `PATH` quede en sesiones nuevas, añade la línea a `~/.bashrc` si el instalador
no lo hizo:

```bash
grep -q '.local/bin' ~/.bashrc || echo 'export PATH="$HOME/.local/bin:$PATH"' >> ~/.bashrc
```

Anota la ruta real de `uv` (servirá para el servicio `systemd`):

```bash
which uv
```

### 3.3. Descomprimir el proyecto

Si transferiste el tar.gz:

```bash
cd /home/<USUARIO>
tar -xzf inventario_ibe.tar.gz
cd inventario_ibe
```

(Si elegiste `git clone`, ya tienes el directorio `inventario_ibe`; entra en él.)

Coloca la BD transferida, si aplica, **antes** de continuar:

```bash
# Solo si vas a reutilizar la BD del PC (sustituye <RUTA> por la ruta real del archivo):
cp /home/<USUARIO>/inventario.db /home/<USUARIO>/inventario_ibe/data/inventario.db
```

### 3.4. Verificar la huella del Excel

```bash
cd /home/<USUARIO>/inventario_ibe
sha256sum "data/inventario lab biofisica ibe.xlsx"
```

Debe coincidir exactamente con:

```text
1618286eff75a6b585524dc86a038c9cb01d154900317fa912dca78cf8f12c39  data/inventario lab biofisica ibe.xlsx
```

Si no coincide, **para**: el archivo está corrupto o se ha modificado.

### 3.5. Instalar dependencias Python

```bash
uv sync --frozen
```

Usa `uv.lock` y crea `.venv` con Python 3.13 (si la Pi no lo tiene, `uv` lo descarga;
requiere internet). Opcionalmente, validar con las pruebas:

```bash
uv run pytest -q
```

### 3.6. Activar swap (recomendado en 2 GB, necesario antes del primer build prod)

Comprueba el estado actual:

```bash
free -h
swapon --show
```

En Raspberry Pi OS/Debian el swap se gestiona con `dphys-swapfile`. Para dejar 2 GB:

```bash
sudo dphys-swapfile swapoff
sudo sed -i 's/^CONF_SWAPSIZE=.*/CONF_SWAPSIZE=2048/' /etc/dphys-swapfile
sudo dphys-swapfile setup
sudo dphys-swapfile swapon
free -h
```

Si `CONF_SWAPSIZE` no aparece en `/etc/dphys-swapfile`, revisa el archivo con
`grep CONF_SWAPSIZE /etc/dphys-swapfile` y ajústalo al valor que corresponda en tu
imagen; el objetivo es tener 1–2 GB de swap activos (`swapon --show`).

### 3.7. Crear o restaurar la base de datos

Elige **una** de las dos opciones:

**Opción A — crear la BD desde el Excel (instalación limpia).** Ejecuta el script de carga
solo si estás autorizado a sustituir el inventario (en una instalación nueva no hay datos
previos, pero el script es destructivo por diseño):

```bash
uv run python scripts/seed_excel.py
```

- Crea `data/inventario.db` si no existe y carga el inventario de forma atómica.
- Si ya existían inventario o datos gestionados, **detente** y pide autorización
  explícita antes de ejecutarlo.
- El informe impreso muestra las huellas del libro y los conteos guardados.

**Opción B — restaurar la BD transferida del PC.** Si copiaste
`data/inventario.db` en el paso 3.3, comprueba su huella (debe ser la de referencia si
la copia es byte a byte) y los conteos:

```bash
sha256sum data/inventario.db
# Esperado: f4aa23a67f90ea546b0c8a7e8b30a62bcf81f6dae7ff0bd48e1ef9612b4253e9
sqlite3 data/inventario.db \
  "SELECT (SELECT COUNT(*) FROM reactivo) AS reactivos,
          (SELECT COUNT(*) FROM material_bibliografico) AS bibliografia;"
```

> Una BD regenerada con `seed_excel.py` puede no ser idéntica byte a byte a la del PC
> (orden de páginas/metadatos de SQLite), pero los conteos deben ser **493 reactivos y 79
> materiales bibliográficos**. Lo que sí debe permanecer intacta siempre es la huella del
> Excel.

Verifica los conteos por cualquiera de las dos opciones:

```bash
sqlite3 data/inventario.db \
  "SELECT (SELECT COUNT(*) FROM reactivo) AS reactivos,
          (SELECT COUNT(*) FROM material_bibliografico) AS bibliografia;"
```

Esperado: `493|79`.

### 3.8. Primer arranque manual (antes de `systemd`)

```bash
uv run reflex run --env prod --single-port --frontend-port 3000
```

- `--single-port` **solo es válido con `--env prod`**; sirve frontend y backend en
  `0.0.0.0:3000`.
- `--env prod` usa `data/inventario.db` (salvo que se fije `INVENTARIO_BD`). No uses
  nunca `reflex run` en modo dev/preview en la Pi (usaría `data/.dev/inventario.db` y
  consumiría más RAM).
- La primera vez verás la compilación de producción (`Creating Production Build`). En la
  Pi tarda bastante y usa `bun` (Reflex lo descarga si falta, necesita internet) y swap.
  No interrumpas el proceso durante el build.
- Cuando termine, en otra terminal:

```bash
curl -I http://127.0.0.1:3000
```

Debe responder `200 OK`. Prueba también la interfaz y las exportaciones desde otro equipo
de la red con `http://<IP_PI>:3000` (apartado 6). Después detén el proceso con
`Ctrl+C` para configurar el servicio `systemd`.

---

## 4. Servicio `systemd` definitivo

Crea `/etc/systemd/system/inventario-ibe.service` (sustituye `<USUARIO>` por el usuario
real; si `which uv` dio otra ruta, cámbiala en `ExecStart`):

```bash
sudo tee /etc/systemd/system/inventario-ibe.service > /dev/null <<EOF
[Unit]
Description=Inventario Laboratorio de Biofisica (IBE-UCV)
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
User=<USUARIO>
WorkingDirectory=/home/<USUARIO>/inventario_ibe
Environment=HOME=/home/<USUARIO>
Environment=PATH=/home/<USUARIO>/.local/bin:/usr/local/bin:/usr/bin:/bin
ExecStart=/home/<USUARIO>/.local/bin/uv run reflex run --env prod --single-port --frontend-port 3000
Restart=on-failure
RestartSec=5

[Install]
WantedBy=multi-user.target
EOF
```

Notas:

- `WorkingDirectory` es la raíz del proyecto (`/home/<USUARIO>/inventario_ibe`), donde
  están `rxconfig.py`, `pyproject.toml` y `data/`.
- No hace falta fijar `INVENTARIO_BD`: en `--env prod` la ruta por defecto es
  `data/inventario.db` (o la de `INVENTARIO_BD` si se define en el servicio).
- Si `uv` está en `/usr/local/bin/uv` u otra ruta, ajusta `ExecStart` y `PATH`.
- `Restart=on-failure` y `RestartSec=5` reinician el servicio si falla.

Activar y comprobar:

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now inventario-ibe.service
sudo systemctl status inventario-ibe.service --no-pager
```

Ver logs en directo:

```bash
journalctl -u inventario-ibe.service -f
```

Si el servicio arranca antes de que la compilación del frontend esté lista, el primer
arranque puede tardar varios minutos en la Pi; comprueba el progreso con `journalctl` y
`curl -I http://127.0.0.1:3000`.

### Variante opcional: servir en el puerto 80 (`http://<IP_PI>` sin puerto)

Si prefieres `http://<IP_PI>` sin `:3000`, cambia `--frontend-port 3000` por
`--frontend-port 80` y añade la capability para enlazar un puerto privilegiado (<1024)
sin ejecutar el servicio como `root`:

```ini
[Service]
# ... resto igual que arriba, con --frontend-port 80 ...
AmbientCapabilities=CAP_NET_BIND_SERVICE
```

Aplica de nuevo `sudo systemctl daemon-reload` y
`sudo systemctl restart inventario-ibe.service`. El puerto 80 también deberá estar libre
(comprueba `ss -ltnp | grep ':80 '`). No hay más cambios necesarios en la app.

---

## 5. Red del laboratorio

### 5.1. IP fija recomendada

La Pi debe tener una IP estable para que los marcadores y accesos del laboratorio no
cambien tras reiniciar:

1. Consulta la MAC de la interfaz de red de la Pi (`ip link` o `ip a`).
2. **Reserva la IP en el router** del laboratorio (reserva DHCP por MAC), p. ej.
   `192.168.1.50`. Es la opción recomendada.
3. Comprueba la IP asignada en la Pi: `hostname -I`.

No hace falta configurar la IP estática en el propio sistema operativo si el router
permite reserva DHCP; evita conflictos y es más fácil de mantener.

### 5.2. Acceso

```text
http://<IP_PI>:3000
```

(o `http://<IP_PI>` si se eligió el puerto 80). Verifica desde la propia Pi:

```bash
curl -I http://<IP_PI>:3000
```

### 5.3. Firewall de la Pi

Debian/Raspberry Pi OS no suele traer `ufw` activo. Compruébalo:

```bash
sudo ufw status
```

- Si responde `Status: inactive` (lo habitual), no hay que abrir nada.
- Si estuviera activo, permite el puerto elegido:

```bash
sudo ufw allow 3000/tcp
# o, si se usa el puerto 80:
sudo ufw allow 80/tcp
```

### 5.4. No hacen falta `portproxy` ni reglas de Windows

A diferencia de la prueba en laptop Windows + WSL2 (donde el servidor vive en una WSL con
IP cambiante y hacía falta `netsh interface portproxy` y reglas de firewall de Windows),
en la Raspberry Pi la app se sirve directamente en la interfaz de red de la Pi. Los
clientes del laboratorio solo necesitan conectarse a `http://<IP_PI>:3000` en la misma
LAN. No configures `portproxy`, ni reglas de firewall de Windows, ni redirecciones
adicionales. Si un cliente no conecta, revisa primero que esté en la misma red/Wi-Fi (y
que el router no tenga aislamiento entre clientes inalámbricos).

---

## 6. Verificación tras el despliegue

### 6.1. Comprobaciones de servicio y datos

```bash
# Servicio activo y habilitado al arranque
systemctl is-active inventario-ibe.service     # active
systemctl is-enabled inventario-ibe.service    # enabled

# Responde localmente
curl -I http://127.0.0.1:3000                  # HTTP/1.1 200 OK

# Logs sin trazas de error
journalctl -u inventario-ibe.service -n 100 --no-pager

# Conteos
sqlite3 data/inventario.db \
  "SELECT (SELECT COUNT(*) FROM reactivo) AS reactivos,
          (SELECT COUNT(*) FROM material_bibliografico) AS bibliografia;"   # 493|79

# Huella del Excel intacta
sha256sum "data/inventario lab biofisica ibe.xlsx"   # 1618286e…

# Contenido de data/ tras detener el servicio limpiamente (ver nota)
ls -la data/
```

En `data/` deben estar **solo** `inventario.db` y `inventario lab biofisica ibe.xlsx`
(no debe existir `data/.dev` en la Pi: eso es solo del modo desarrollo). Mientras el
servicio está en marcha pueden aparecer `inventario.db-wal` e `inventario.db-shm`, que es
normal en SQLite WAL; tras una parada limpia no deberían quedar restos. **No borres
`-wal`/`-shm` con el servicio en marcha** ni manipules el `.xlsx` original.

### 6.2. Comprobaciones funcionales (spec 008) desde otro PC y desde móvil

Abre `http://<IP_PI>:3000` desde un PC y desde un móvil de la red:

- **Inicio y conteos:** el título «Inventario del Laboratorio de Biofísica» aparece
  destacado (barra lateral en escritorio, cajón en móvil); las tarjetas muestran
  «Total 493» en Reactivos y «Total 79» en Biblioteca (los totales reales del
  laboratorio). Tema claro y oscuro operativos.
- **Filtros:** filtrar por zona/categoría, búsqueda, «Limpiar filtros» y paginación; la
  tabla responde y no hay scroll horizontal en móvil (375 px).
- **Historial y limpieza:** la vista Historial muestra las entradas; «Limpiar historial»
  está deshabilitado si la bitácora está vacía; con entradas pide responsable activo,
  muestra el conteo, avisa de que es irreversible y, al confirmar, registra una entrada
  «limpieza de historial» («Todas las entradas», «N entradas eliminadas del
  historial»). Prueba solo con autorización: **la limpieza borra entradas reales**.
- **Exportación `.xlsx`:** descarga desde otro equipo usando la IP de red (no solo
  `localhost`), tanto del inventario como del historial; el archivo se descarga
  correctamente.
- **Móvil:** sin scroll horizontal, botones táctiles de 44 px y diálogo usable.

### 6.3. Comprobación de reinicio

```bash
sudo reboot
```

Espera a que la Pi vuelva, reconecta por SSH y verifica:

```bash
systemctl is-active inventario-ibe.service
curl -I http://127.0.0.1:3000
curl -I http://<IP_PI>:3000
journalctl -u inventario-ibe.service -b --no-pager | tail -40
```

La web debe responder de nuevo sin intervención manual. Repite la prueba de acceso
desde el móvil o desde otro PC de la red.

---

## 7. Operación

### 7.1. Backups seguros de la BD SQLite (WAL)

Con SQLite en modo WAL y el servicio en marcha, **no copies solo `data/inventario.db`**:
puede estar a medio escribir y perder cambios del `-wal`. Usa una copia consistente:

**Con `sqlite3` (API de backup):**

```bash
mkdir -p /home/<USUARIO>/backups
sqlite3 /home/<USUARIO>/inventario_ibe/data/inventario.db \
  ".backup '/home/<USUARIO>/backups/inventario-$(date +%F-%H%M).db'"
```

Opcionalmente detén el servicio para una copia en frío (`sudo systemctl stop`, copia
`data/inventario.db` y vuelve a arrancar), pero `.backup` funciona con el servicio activo
y es preferible para no cortar el laboratorio.

**Con Python (misma API, si no quieres depender de la CLI):**

```bash
uv run python - <<'PY'
import sqlite3
from datetime import datetime
from pathlib import Path

origen = sqlite3.connect("data/inventario.db")
destino_path = Path("backups") / f"inventario-{datetime.now():%Y%m%d-%H%M%S}.db"
destino_path.parent.mkdir(exist_ok=True)
destino = sqlite3.connect(destino_path)
with destino:
    origen.backup(destino)
destino.close()
origen.close()
print(destino_path)
PY
```

Recomendaciones:

- Guarda los backups **fuera** de `data/` (p. ej. `/home/<USUARIO>/backups/` o un USB) y
  rota/elimina los antiguos con una política simple.
- Verifica un backup restaurándolo en una ruta temporal sin tocar la BD real (con
  `sqlite3 <backup> "SELECT COUNT(*) FROM reactivo;"` → 493).
- **Nunca modifiques ni borres** `data/inventario lab biofisica ibe.xlsx`; no forma parte
  de los backups de la BD porque es la fuente original versionada en git.
- Este apartado describe el backup **manual/puntual**. Para automatizar el backup diario,
  rotación, copia externa, restauración y política recomendada, ver el apartado 7.2.

### 7.2. Backups automatizados

Esta sección automatiza lo anterior con un script y un temporizador de `systemd`:
backup diario consistente con el servicio en marcha, verificación antes de publicar,
rotación por retención y copia opcional fuera de la Pi. **Nunca copies el `.db` con `cp`
mientras la app escribe** (puede estar a medio escribir o perder cambios del `-wal`): el
script usa siempre la API `sqlite3.Connection.backup`. Los backups se guardan **fuera de
`data/`** (por defecto `/home/<USUARIO>/backups/`), nunca dentro del directorio de la app.

#### 7.2.1. Script `/usr/local/sbin/backup-inventario`

Instala `rsync` si vas a usar copia externa por SSH (`sudo apt install -y rsync`) y crea
el script con `sudo tee` (los marcadores `<USUARIO>`, `<USUARIO_PC>` e `<IP_PC_DEV>` se
sustituyen después; si el servicio `systemd` se configuró con otro usuario, ajústalo):

```bash
sudo tee /usr/local/sbin/backup-inventario > /dev/null <<'EOF'
#!/usr/bin/env bash
# /usr/local/sbin/backup-inventario
# Backup consistente de la BD del Inventario IBE (UCV).
# Se ejecuta por inventario-backup.service (también válido a mano con sudo).
set -euo pipefail

# ---- Configuración (ajustar antes de instalar) ----
APP_DIR="/home/<USUARIO>/inventario_ibe"
DB="${APP_DIR}/data/inventario.db"
DEST="/home/<USUARIO>/backups"
RETENCION=14              # se conservan las N copias más recientes
CONTEOS_ESPERADOS=""      # p. ej. "493 79" para exigirlos; vacío = solo comprobar > 0
# Destino externo opcional (vacío = sin copia externa):
#   USB montado: "/mnt/usb-backup/inventario"
#   SSH al PC:   "<USUARIO_PC>@<IP_PC_DEV>:/home/<USUARIO_PC>/backups-ibe/"
EXTERNO=""
# ----------------------------------------------------

PYTHON="/usr/bin/python3"
umask 077

if [[ ! -f "${DB}" ]]; then
  echo "ERROR: no existe la BD ${DB}" >&2
  exit 1
fi

mkdir -p "${DEST}"
chmod 700 "${DEST}"

FECHA="$(date +%Y%m%d-%H%M%S)"
FINAL="${DEST}/inventario-${FECHA}.db"
TMP="${FINAL}.tmp"

limpiar() { rm -f -- "${TMP}"; }
trap limpiar EXIT

# 1) Copia consistente con la API de backup de SQLite (segura con el servicio activo).
#    Nunca se copia el .db con cp: la app puede estar escribiendo en el -wal.
"${PYTHON}" - "${DB}" "${TMP}" "${CONTEOS_ESPERADOS}" <<'PY'
import sqlite3
import sys
from pathlib import Path

origen_path, tmp_path, esperados = sys.argv[1], sys.argv[2], sys.argv[3].split()
tmp = Path(tmp_path)
tmp.unlink(missing_ok=True)

origen = sqlite3.connect(origen_path, timeout=30)
try:
    destino = sqlite3.connect(tmp)
    try:
        with destino:
            origen.backup(destino)
    finally:
        destino.close()
finally:
    origen.close()

# 2) Verificación del backup recién creado antes de publicarlo (nunca de la BD real).
verif = sqlite3.connect(f"file:{tmp}?mode=ro", uri=True)
try:
    integridad = verif.execute("PRAGMA integrity_check").fetchone()[0]
    reactivos = verif.execute("SELECT COUNT(*) FROM reactivo").fetchone()[0]
    biblio = verif.execute("SELECT COUNT(*) FROM material_bibliografico").fetchone()[0]
finally:
    verif.close()

if integridad != "ok":
    sys.exit(f"ERROR: integrity_check devolvió {integridad!r}")
if reactivos <= 0 or biblio <= 0:
    sys.exit(f"ERROR: conteos vacíos reactivo={reactivos} material_bibliografico={biblio}")
if esperados and [str(reactivos), str(biblio)] != esperados:
    sys.exit(
        f"ERROR: conteos {reactivos}/{biblio} distintos de los esperados "
        f"{'/'.join(esperados)}"
    )
print(f"verificado: integrity_check=ok reactivo={reactivos} material_bibliografico={biblio}")
PY

# 3) Permisos y publicación atómica (mv dentro del mismo sistema de archivos).
chmod 600 "${TMP}"
mv -f -- "${TMP}" "${FINAL}"
echo "backup publicado: ${FINAL}"

# 4) Rotación: conservar las RETENCION copias más recientes.
mapfile -t COPIAS < <(ls -1t -- "${DEST}"/inventario-*.db 2>/dev/null || true)
if (( ${#COPIAS[@]} > RETENCION )); then
  for vieja in "${COPIAS[@]:RETENCION}"; do
    rm -f -- "${vieja}"
    echo "rotada (eliminada): ${vieja}"
  done
fi

# 5) Copia externa opcional (USB montado o rsync por SSH).
if [[ -n "${EXTERNO}" ]]; then
  if ! command -v rsync >/dev/null 2>&1; then
    echo "ERROR: EXTERNO definido pero rsync no está instalado" >&2
    exit 1
  fi
  rsync -a --chmod=F600 -- "${FINAL}" "${EXTERNO%/}/"
  echo "copia externa actualizada en ${EXTERNO}"
fi
EOF
sudo chmod 750 /usr/local/sbin/backup-inventario
```

Comprueba el script antes de programarlo (sustituye `<USUARIO>` en el archivo o deja que
la línea `sed` lo rellene con el usuario actual):

```bash
sudo sed -i "s/<USUARIO>/${USER}/g" /usr/local/sbin/backup-inventario
sudo /usr/local/sbin/backup-inventario
ls -la /home/<USUARIO>/backups/
sqlite3 "$(ls -1t /home/<USUARIO>/backups/inventario-*.db | head -1)" \
  "PRAGMA integrity_check;
   SELECT (SELECT COUNT(*) FROM reactivo) AS reactivos,
          (SELECT COUNT(*) FROM material_bibliografico) AS bibliografia;"
```

Debe terminar con `verificado: integrity_check=ok` y publicar un archivo con permisos
`-rw-------` (`600`). Los conteos de referencia son `493|79`; si quieres que el script
falle cuando no coincidan, define `CONTEOS_ESPERADOS="493 79"` en la cabecera (útil
mientras no se añadan registros desde la app).

#### 7.2.2. Unidades `systemd` (temporizador diario)

```bash
sudo tee /etc/systemd/system/inventario-backup.service > /dev/null <<'EOF'
[Unit]
Description=Backup consistente de la BD del Inventario IBE (UCV)
After=inventario-ibe.service

[Service]
Type=oneshot
User=<USUARIO>
Group=<USUARIO>
Environment=HOME=/home/<USUARIO>
ExecStart=/usr/local/sbin/backup-inventario
EOF

sudo tee /etc/systemd/system/inventario-backup.timer > /dev/null <<'EOF'
[Unit]
Description=Backup diario del Inventario IBE (UCV)

[Timer]
OnCalendar=*-*-* 03:00:00
OnBootSec=10min
Persistent=true
Unit=inventario-backup.service

[Install]
WantedBy=timers.target
EOF

sudo sed -i "s/<USUARIO>/${USER}/g" \
  /etc/systemd/system/inventario-backup.service \
  /etc/systemd/system/inventario-backup.timer
```

Activar, comprobar y ejecutar a mano una vez:

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now inventario-backup.timer
sudo systemctl list-timers --all inventario-backup.timer
systemd-analyze calendar "*-*-* 03:00:00"

# Ejecución forzada inmediata y revisión del resultado:
sudo systemctl start inventario-backup.service
sudo systemctl status inventario-backup.service --no-pager
journalctl -u inventario-backup.service -n 50 --no-pager
```

- `OnCalendar=*-*-* 03:00:00` ejecuta el backup cada día a las 03:00 hora local.
- `OnBootSec=10min` lanza una pasada si la Pi se enciende sin haber hecho el backup
  diario; `Persistent=true` recupera la ejecución perdida si la Pi estaba apagada a las
  03:00 (corte de luz). Sin `Persistent=true` un apagón a esa hora puede saltarse días.
- Tras las pruebas, el servicio de backup queda inactivo (`Type=oneshot`), lo normal; lo
  que debe estar `active (waiting)` es el temporizador:
  `systemctl is-active inventario-backup.timer`.

**Alternativa con `cron`** (solo si prefieres no usar `systemd`; no actives las dos):

```bash
crontab -e
# Añade (en la zona horaria de la Pi; usa rutas absolutas):
0 3 * * * /usr/local/sbin/backup-inventario >> /home/<USUARIO>/backups/backup.log 2>&1
```

`cron` no recupera ejecuciones perdidas tras un apagón como `Persistent=true`; el
temporizador `systemd` es la opción recomendada.

#### 7.2.3. Copia fuera de la Pi (USB o `rsync` por SSH)

Un backup guardado solo en la SD de la Pi **no protege** contra el fallo de esa tarjeta,
que es uno de los fallos más frecuentes en una Raspberry Pi. Mantén al menos una copia
periódica fuera de la Pi:

**Opción A — USB montado en la Pi.** Formatea el USB en `ext4` (conserva permisos) y
móntalo en `/mnt/usb-backup`:

```bash
sudo mkdir -p /mnt/usb-backup
sudo mount /dev/sdX1 /mnt/usb-backup        # sustituye sdX1 por el dispositivo real (lsblk)
mkdir -p /mnt/usb-backup/inventario
```

Para montarlo automáticamente tras reiniciar, añade a `/etc/fstab` una línea con el UUID
del USB (`sudo blkid`):

```text
UUID=<UUID_DEL_USB>  /mnt/usb-backup  ext4  defaults,nofail,noatime  0  2
```

Y en el script (`sudo nano /usr/local/sbin/backup-inventario`):

```bash
EXTERNO="/mnt/usb-backup/inventario"
```

Con FAT/exFAT los permisos se ignoran y `rsync --chmod` puede avisar; usa `ext4` si
puedes.

**Opción B — `rsync` por SSH al PC de desarrollo.** Cada noche el script envía la copia
al PC, que debe tener `rsync` y servidor SSH (`sudo apt install -y rsync openssh-server`
en el PC). En la Pi, genera una clave si no existe y autorízala en el PC:

```bash
# En la Pi:
ssh-keygen -t ed25519 -C "backup-ibe-pi" -f /home/<USUARIO>/.ssh/id_ed25519
ssh-copy-id -i /home/<USUARIO>/.ssh/id_ed25519.pub <USUARIO_PC>@<IP_PC_DEV>

# Acepta la huella del PC una vez de forma interactiva y prueba sin contraseña:
ssh <USUARIO_PC>@<IP_PC_DEV> 'mkdir -p ~/backups-ibe && ls -la ~/backups-ibe'
```

El primer `ssh` (y `ssh-copy-id`) guarda la huella del PC en `~/.ssh/known_hosts`; hazlo
antes de programar el temporizador porque `systemd` no puede responder preguntas. En el
script (`sudo nano /usr/local/sbin/backup-inventario`):

```bash
EXTERNO="<USUARIO_PC>@<IP_PC_DEV>:/home/<USUARIO_PC>/backups-ibe/"
```

Prueba manual y revisa que el archivo llega al PC:

```bash
sudo /usr/local/sbin/backup-inventario
ls -la /home/<USUARIO_PC>/backups-ibe/
```

(En el PC: `ls -la ~/backups-ibe/`, debería aparecer el `inventario-<fecha>.db`.) Si
necesitas `sudo` para escribir en el destino remoto, elige una carpeta del usuario
remoto accesible sin sudo, como el ejemplo. El `rsync` va al final del script: si falla,
el backup local ya está publicado y el servicio queda en fallo para que lo veas en
`journalctl`; revisa conectividad y clave SSH.

#### 7.2.4. Backup puntual antes de operaciones delicadas

Además del diario, haz siempre un backup **puntual** antes de actualizar el código
(apartado 7.3), de ejecutar `scripts/seed_excel.py` (que **sustituye por completo**
`reactivo` y `material_bibliografico` y solo se ejecuta con autorización explícita) o de
cualquier operación manual delicada:

```bash
mkdir -p /home/<USUARIO>/backups/manuales
RESP="/home/<USUARIO>/backups/manuales/pre-operacion-$(date +%F-%H%M).db"
sqlite3 /home/<USUARIO>/inventario_ibe/data/inventario.db ".backup '${RESP}'"
chmod 600 "${RESP}"
sqlite3 "${RESP}" \
  "PRAGMA integrity_check;
   SELECT (SELECT COUNT(*) FROM reactivo) AS reactivos,
          (SELECT COUNT(*) FROM material_bibliografico) AS bibliografia;"
```

Usa `.backup` (no `cp`) porque funciona con el servicio activo y con el WAL. La carpeta
`backups/manuales/` **no** entra en la rotación automática; bórrala a mano cuando
acumules copias antiguas.

#### 7.2.5. Restauración y prueba de un backup

**Restauración** (se pierden los cambios posteriores al backup; si quieres conservar el
estado actual, haz antes un backup puntual como en 7.2.4):

```bash
# 1) Elegir y verificar el backup ANTES de tocar la BD real:
ls -la /home/<USUARIO>/backups/
sqlite3 /home/<USUARIO>/backups/<BACKUP>.db \
  "PRAGMA integrity_check;
   SELECT (SELECT COUNT(*) FROM reactivo) AS reactivos,
          (SELECT COUNT(*) FROM material_bibliografico) AS bibliografia;"

# 2) Parar el servicio (no debe haber conexiones abiertas a la BD):
sudo systemctl stop inventario-ibe.service

# 3) Copiar el backup sobre la BD real:
cp /home/<USUARIO>/backups/<BACKUP>.db /home/<USUARIO>/inventario_ibe/data/inventario.db

# 4) Borrar restos del WAL/SHM antiguos (con el servicio detenido):
rm -f /home/<USUARIO>/inventario_ibe/data/inventario.db-wal \
      /home/<USUARIO>/inventario_ibe/data/inventario.db-shm

# 5) Arrancar y verificar:
sudo systemctl start inventario-ibe.service
curl -I http://127.0.0.1:3000
sqlite3 /home/<USUARIO>/inventario_ibe/data/inventario.db \
  "SELECT (SELECT COUNT(*) FROM reactivo) AS reactivos,
          (SELECT COUNT(*) FROM material_bibliografico) AS bibliografia;"
```

Esperado: servicio `active`, `200 OK` y conteos `493|79` (salvo cambios legítimos
posteriores al backup). Revisa `journalctl -u inventario-ibe.service -n 50 --no-pager`.
Si el backup está corrupto o no pasa `integrity_check`, **no** lo restaures: prueba con
otro backup o con el de la copia externa.

**Comprobación periódica de integridad del backup** en una ruta temporal (sin tocar la
BD real; hazlo al menos una vez al mes):

```bash
TMPD="$(mktemp -d)"
cp /home/<USUARIO>/backups/<BACKUP>.db "${TMPD}/comprobar.db"
sqlite3 "${TMPD}/comprobar.db" \
  "PRAGMA integrity_check;
   SELECT (SELECT COUNT(*) FROM reactivo) AS reactivos,
          (SELECT COUNT(*) FROM material_bibliografico) AS bibliografia;"
rm -rf "${TMPD}"
```

Esperado: `ok` y `493|79`. Un backup que nunca se ha probado a restaurar no es un backup
fiable; valida también que la copia externa (USB/PC) contiene archivos recientes.

#### 7.2.6. Política recomendada

- **Frecuencia:** backup automático diario (03:00) con `inventario-backup.timer`.
- **Retención:** **14 copias** diarias (`RETENCION=14`), más los backups puntuales de
  `backups/manuales/` antes de actualizaciones o de `seed_excel.py`.
- **Copia externa:** al menos una copia fuera de la SD de la Pi (USB o `rsync` al PC de
  desarrollo, apartado 7.2.3). Un backup solo en la misma SD no protege del fallo de la
  tarjeta.
- **Verificación:** `integrity_check` y conteos en cada ejecución del script antes de
  publicar la copia; prueba de restauración/restauración en ruta temporal periódica
  (7.2.5).
- **Excel original:** `data/inventario lab biofisica ibe.xlsx` **no necesita backup
  propio** porque está versionado en git y nunca se modifica, pero conserva y comprueba su
  SHA-256 (`1618286eff75a6b585524dc86a038c9cb01d154900317fa912dca78cf8f12c39`). Los
  backups de la BD guardan solo `inventario.db`.
- **Fuera de `data/`:** los backups viven en `/home/<USUARIO>/backups/` (o USB) para no
  mezclarlos con la BD activa ni con el paquete de la app.

### 7.3. Actualizaciones

```bash
cd /home/<USUARIO>/inventario_ibe

# 1) Backup consistente de la BD antes de actualizar (apartados 7.1 y 7.2.4)
sqlite3 data/inventario.db ".backup '/home/<USUARIO>/backups/pre-actualizacion-$(date +%F).db'"

# 2) Traer el código nuevo
git fetch origin
git checkout test
git pull --ff-only origin test

# 3) Dependencias (sin cambios en 001–008; --frozen respeta uv.lock)
uv sync --frozen

# 4) Si cambia el código, reiniciar el servicio
sudo systemctl restart inventario-ibe.service
sudo systemctl status inventario-ibe.service --no-pager
journalctl -u inventario-ibe.service -n 50 --no-pager
```

- Para las specs **001–008 no hay migración de esquema** (`db.py` es idempotente: solo
  migra esquemas heredados muy antiguos y aplica la migración de la spec 004 una vez).
  Un `git pull` + `uv sync --frozen` + reinicio es suficiente.
- **`scripts/seed_excel.py` no forma parte de una actualización normal**: sustituye las
  tablas de inventario y solo se ejecuta con **autorización explícita** y tras backup.
- `--env prod` recompila el frontend en la Pi al reiniciar (ver apartados 2.3 y 11); en
  un reinicio normal el servicio tarda más que un simple reinicio de proceso. Mantén el
  swap activado.

### 7.4. Rollback

Si una actualización falla:

1. **Volver al commit anterior:**

   ```bash
   cd /home/<USUARIO>/inventario_ibe
   git log --oneline -5                     # localizar el commit bueno (p. ej. c4b86c4)
   git checkout <COMMIT_ANTERIOR>
   uv sync --frozen
   sudo systemctl restart inventario-ibe.service
   ```

   (Anota el commit y usa `git checkout test` para volver a la rama cuando se corrija.)

2. **Restaurar la BD desde un backup** si los datos se dañaron o se quiere volver al
   estado previo (se pierden los cambios posteriores al backup):

   ```bash
   sudo systemctl stop inventario-ibe.service
   cp /home/<USUARIO>/backups/<BACKUP>.db /home/<USUARIO>/inventario_ibe/data/inventario.db
   rm -f /home/<USUARIO>/inventario_ibe/data/inventario.db-wal \
         /home/<USUARIO>/inventario_ibe/data/inventario.db-shm
   sudo systemctl start inventario-ibe.service
   curl -I http://127.0.0.1:3000
   ```

   Verifica los conteos (493/79) y los logs tras el rollback. El procedimiento completo
   de restauración y comprobación previa del backup está en el apartado 7.2.5.

---

## 9. Rendimiento y 2 GB de RAM

- **Usa siempre `--env prod` en la Pi** (nunca `reflex run` en dev/preview): dev usa Vite
  y hot reload, consume más memoria y aísla la BD en `data/.dev/inventario.db` en lugar
  de la BD real. El servicio `systemd` del apartado 4 ya fija `--env prod --single-port`.
- **Swap:** con 2 GB, activa 1–2 GB de swap (apartado 3.6). Especialmente importante en
  el primer arranque/compilación de producción y tras actualizaciones.
- **Medidas de referencia (NO son de la Pi):** en el PC de desarrollo x86_64, build de
  producción y Chrome real vía CDP (spec 008), la vista del historial con 5.000 entradas
  tuvo mediana **166 ms** (cota < 3 s), la limpieza confirmada **36 ms** (cota < 500 ms),
  RSS del servidor **~148 MB** (~150 MiB) y heap JS **12,75 MB**. En la Raspberry Pi 4
  ARM64 los tiempos de CPU serán mayores, pero el consumo de memoria (~150 MB de servidor
  más navegador cliente) queda dentro de los 2 GB; la medición definitiva en la Pi está
  pendiente (apartado 11).
- **Medir consumo real en la Pi:**

  ```bash
  free -m
  systemctl show -p MemoryCurrent --value inventario-ibe.service
  ps -eo pid,rss,cmd --sort=-rss | head -15
  ```

  Comprueba que no se dispara el OOM killer:

  ```bash
  journalctl -k | grep -i -E 'oom|killed process' | tail
  ```

- **Reinicios:** si el servicio falla repetidamente, revisa logs (`journalctl`) y memoria
  (`free -h`) antes de forzar más arranques; `Restart=on-failure` con `RestartSec=5`
  evita bucles demasiado rápidos.

---

## 10. Qué cambia respecto a la prueba en laptop Windows + WSL2

La validación de la spec 008 se hizo en WSL2 (x86_64) con Chrome real en Windows y una
laptop como servidor. En la Raspberry Pi cambia lo siguiente:

- **Sin `portproxy` ni firewall de Windows:** la Pi sirve directamente en su IP de LAN;
  no hay redirección de puertos ni reglas de Windows. Ver apartado 5.4.
- **Sin IP cambiante de WSL:** la IP de la Pi es la de su interfaz física en la LAN; se
  recomienda reserva DHCP en el router para que sea fija entre reinicios.
- **Arranque real con `systemd`:** al encender la Pi (o tras un corte de luz), el
  servicio arranca solo y reinicia ante fallos (`enable --now`, `Restart=on-failure`). En
  WSL no hay un arranque equivalente.
- **Arquitectura ARM64:** los binarios (Python 3.13, dependencias de `uv`, `bun`, paquetes
  frontend) se descargan para ARM64 en la Pi; no se copia el `.venv` del PC.
- **Cuello de botella de CPU y RAM:** la Pi 4 de 2 GB compila el frontend más despacio
  (por eso el swap y la paciencia en el primer arranque). Las cifras de rendimiento del
  PC no se extrapolan literalmente a la Pi.
- **Pendiente del frontend precompilado:** en el flujo WSL/PC se probó el build de
  producción, pero `reflex run --env prod` recompila en la máquina donde arranca; en la
  Pi eso ocurre igual y está declarado como pendiente en el apartado 11.
- **Validación física pendiente:** la vista móvil de la validación fue emulación
  `mobile=false`, no un móvil real, y las mediciones no se hicieron en la Pi física.

---

## 11. Pendientes conocidos (declarados con honestidad)

1. **Servir el build precompilado sin recompilar en la Pi.** En Reflex 0.12, `uv run
   reflex run --env prod --single-port` ejecuta la compilación de producción en la
   máquina donde arranca, aunque `uv run reflex export` se haya ejecutado antes en el PC
   de desarrollo. Hoy la mitigación es activar swap en la Pi para el arranque/build. Queda
   **pendiente definir y verificar** cómo servir el build precompilado (los
   `frontend.zip`/`backend.zip` de `reflex export`) sin recompilar; esta guía no incluye
   comandos no verificados para ello.
2. **Validación en la Raspberry Pi 4 física.** Las cifras de rendimiento (RNF-2) y la
   revisión visual documentadas en la spec 008 se obtuvieron en un PC x86_64/WSL2, no en
   la Pi ni con su build ARM64. Falta repetir en la Pi las comprobaciones del apartado 6
   (conteos, exportaciones por IP, móvil real, reinicio) y anotar tiempos/memoria reales.
3. **Despliegue sin internet en el futuro.** La Pi tiene internet hoy, por lo que no se
   prepara paquete offline. Si en el futuro el laboratorio pierde la conexión, habrá que
   definir un bundle offline (ruedas Python, `bun` y paquetes frontend para ARM64) que
   permita `uv sync` y la compilación de producción sin red.
