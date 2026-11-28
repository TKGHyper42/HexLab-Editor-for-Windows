# HexLab

[Español](#español) | [English](#english)

## Español

**Editor hexadecimal y laboratorio de registros para Windows** | 0.1.0 RC1

HexLab es una herramienta de escritorio independiente, con tema oscuro, para inspeccionar y editar datos binarios. El laboratorio de registros conserva el espacio de trabajo de 256 bytes del prototipo original, las diferencias identificadas por colores, las ediciones locales y la exportación de capturas de registros. El editor general de archivos cuenta con su propio espacio de trabajo.

**Versión candidata a lanzamiento (RC), todavía no certificada como estable.** Conserva copias de seguridad independientes de tus archivos importantes. El acceso directo al receptor sigue siendo experimental.

### Ejecución

En Windows 10/11 x64, con Python 3.12 y Tk instalados:

~~~powershell
python -m hexlab
python -m hexlab --file-editor
python -m hexlab --file-editor "C:\path\example.bin"
~~~

La ventana predeterminada es **Register Lab**. Utiliza **File editor** para abrir el editor general. No se conecta ningún dispositivo automáticamente.

#### Laboratorio de registros

- Importación de capturas de exactamente 256 bytes, inspección hexadecimal y ASCII, establecimiento de una referencia y resaltado de diferencias.
- Edición local de bytes y exportación de capturas originales o modificadas a archivos nuevos.
- En Windows, búsqueda, selección y conexión explícita a la interfaz compatible del receptor 1EA7:0066. La comunicación en tiempo real solo admite la solicitud fija de lectura de estado observada; no permite escribir configuraciones en los registros.
- Los indicadores de batería y DPI son interpretaciones experimentales de las observaciones del prototipo original, no una especificación HID universal.

#### Editor de archivos

- Almacenamiento segmentado respaldado por archivos, filas virtualizadas y desplazamientos de 64 bits.
- Edición hexadecimal y ASCII, inserción, sobrescritura, eliminación e historial limitado de deshacer y rehacer.
- Búsqueda hacia adelante y hacia atrás, reemplazo individual con confirmación y navegación.
- Sesiones de solo lectura, exportación de selecciones y marcadores de sesión.
- Inspector de enteros con y sin signo y números de punto flotante, compatible con ambos órdenes de bytes.
- CRC32, SHA-256, SHA-1, MD5 y entropía de Shannon; comparación binaria por desplazamientos alineados.
- Guardado mediante archivos temporales, detección de modificaciones externas y conservación de copias de seguridad independientes al reemplazar archivos.

El software no requiere un servidor, cuenta de usuario, servicio de telemetría ni privilegios de administrador.

### Compilación y pruebas

~~~powershell
python -m unittest discover -s tests -v
$env:HEXLAB_GUI_TESTS = '1'
python -m unittest discover -s tests -v
python -m hexlab --smoke-test
python -m pip install -r requirements-build.txt
.\package.ps1
~~~

El script de empaquetado genera una distribución portátil para Windows x64 con PyInstaller, ejecuta una prueba básica del ejecutable, recopila los avisos de licencia y crea un archivo ZIP con su suma de verificación SHA-256. Extrae todo el contenido del ZIP antes de abrir HexLab.exe. El ejecutable no cuenta con firma Authenticode.

El flujo privado de GitHub Actions compila y ejecuta pruebas en Linux y Windows, y genera un artefacto para Windows únicamente si se superan las comprobaciones configuradas. No se publica ninguna versión automáticamente.

### Alcance y limitaciones

- La comunicación HID en tiempo real se limita a la interfaz del receptor especificado. No admite transmisión arbitraria de comandos, actualización de firmware ni edición directa de discos físicos o memoria de procesos.
- El funcionamiento con hardware debe verificarse en el receptor físico compatible antes de declarar que su soporte es estable.
- El editor lee los archivos por bloques. El guardado de archivos grandes y sus copias de seguridad pueden requerir un espacio considerable en disco. No conserva todos los metadatos NTFS ni la asignación de archivos dispersos. El historial de deshacer se borra después de guardar correctamente.
- Los límites de memoria por edición y para el historial protegen la interfaz frente a asignaciones ilimitadas. La búsqueda es exacta, sin expresiones regulares ni comodines. La comparación binaria utiliza desplazamientos alineados.
- La detección de modificaciones externas se realiza dentro de las posibilidades del sistema; no garantiza el bloqueo de archivos entre procesos ni la protección frente a manipulaciones deliberadas del sistema de archivos.
- La compatibilidad de plataformas, la revisión de licencias y las pruebas manuales de interfaz y hardware se registran en la [lista de verificación para el lanzamiento](docs/RELEASE_CHECKLIST.md).

Consulta la [arquitectura](docs/ARCHITECTURE.md), la [política de seguridad](SECURITY.md), la [guía de contribución](CONTRIBUTING.md), el [historial de cambios](CHANGELOG.md) y los [avisos de terceros](THIRD_PARTY_NOTICES.md).

---

## English

**Windows hexadecimal editor and register laboratory** | 0.1.0 RC1

HexLab is an independent, dark-themed desktop tool for inspecting and editing binary data. The register laboratory preserves the original desktop prototype's 256-byte workspace, color-coded differences, local edits and snapshot export. The general file editor is a separate workspace.

**Release candidate, not a certified stable release.** Keep independent backups of important files. Live receiver access remains experimental.

### Run

On Windows 10/11 x64, with Python 3.12 and Tk installed:

```powershell
python -m hexlab
python -m hexlab --file-editor
python -m hexlab --file-editor "C:\path\example.bin"
```

The default window is Register Lab. Use **File editor** to open the general editor. No device is connected automatically.

#### Register Lab

- Import an exact 256-byte snapshot, inspect hex/ASCII, capture a baseline and highlight differences.
- Edit local byte values and export original or modified snapshots to new files.
- On Windows, explicitly find, select and connect the supported 1EA7:0066 receiver interface. The live transport accepts only the observed fixed read-status request; no register configuration writes are exposed.
- Battery and DPI labels are experimental interpretations of the original prototype's observations, not a universal HID specification.

#### File editor

- File-backed segmented storage, virtualized rows and 64-bit offsets.
- Hexadecimal and ASCII editing, insertion, overwrite, deletion and bounded undo/redo.
- Forward/backward search, confirmed single-match replacement and navigation.
- Read-only sessions, selection export and session bookmarks.
- Signed/unsigned integer and floating-point data inspector, both byte orders.
- CRC32, SHA-256, SHA-1, MD5 and Shannon entropy; aligned binary comparison.
- Staged saves, external-change checks and separately retained backups when replacing files.

The software does not require a server, account, telemetry service or administrator privileges.

### Build and tests

```powershell
python -m unittest discover -s tests -v
$env:HEXLAB_GUI_TESTS = '1'
python -m unittest discover -s tests -v
python -m hexlab --smoke-test
python -m pip install -r requirements-build.txt
.\package.ps1
```

The packaging script builds a portable Windows x64 directory with PyInstaller, runs its executable smoke test, collects notices and creates a ZIP and SHA-256 checksum. Extract the entire ZIP before opening HexLab.exe. The executable is not Authenticode-signed.

The private GitHub Actions workflow builds and tests on Linux and Windows, and produces a Windows artifact only after the configured checks pass. No release is published automatically.

### Scope and limitations

- Live HID is limited to the specified receiver interface. There is no arbitrary TX, firmware flashing, or raw disk/process-memory editing.
- Live hardware behavior must be tested on the physical supported receiver before declaring stable support.
- The file editor reads in chunks; large saves and backups can require substantial disk space. It does not preserve all NTFS metadata or sparse allocation. Undo is cleared after successful save.
- Per-edit and history memory budgets protect the UI from unlimited allocations. Search is exact, not regex/wildcard. Binary comparison uses aligned offsets.
- External modification detection is best-effort, not an interprocess file-locking or adversarial filesystem security guarantee.
- Platform support, licensing review, and manual visual and hardware acceptance are tracked in [the release checklist](docs/RELEASE_CHECKLIST.md).

See [architecture](docs/ARCHITECTURE.md), [security](SECURITY.md), [contributing](CONTRIBUTING.md), [changelog](CHANGELOG.md) and [third-party notices](THIRD_PARTY_NOTICES.md).
