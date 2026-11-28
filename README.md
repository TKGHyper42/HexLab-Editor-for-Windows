# HexLab

**Editor hexadecimal general para Windows · 0.1.0 RC2**

[Español](#español) · [English](#english) · [Releases](https://github.com/TKGHyper42/HexLab-Editor-for-Windows/releases)

## Español

HexLab es un editor hexadecimal independiente de escritorio para inspeccionar, modificar y analizar archivos binarios. Interfaz oscura, icono propio y funcionamiento local, sin cuentas, telemetría ni privilegios de administrador.

### Funcionalidades

- Editor hexadecimal y ASCII con inserción, sobrescritura, eliminación y deshacer/rehacer.
- Lectura por bloques, filas virtualizadas y offsets de 64 bits.
- Búsqueda hexadecimal y UTF-8, anterior/siguiente, reemplazo individual y navegación por offset.
- Selección y relleno de rangos, portapapeles hexadecimal sin pérdida, pegado de texto, exportación y marcadores.
- Inspector de enteros y flotantes con little endian y big endian.
- CRC32, MD5, SHA-1, SHA-256, entropía de Shannon y comparación binaria por offsets.
- Modo de solo lectura, guardado por etapas, detección de cambios externos y respaldo independiente.
- Vista de 8, 16 o 32 bytes por fila, desplazamiento horizontal y vertical, menú contextual y muestra sintética.

### Descarga y uso

Windows 10/11 x64. Cuando la versión esté publicada, descarga el ZIP portátil desde [Releases](https://github.com/TKGHyper42/HexLab-Editor-for-Windows/releases), extráelo y abre **HexLab.exe**. También se incluye el EXE autónomo por separado; conserva las licencias y avisos del ZIP junto a él. No necesitas instalar Python.

La versión 0.1.0 RC2 es una candidata a lanzamiento, no una versión estable certificada. El ejecutable no tiene firma Authenticode.

### Compilar desde el código

Utiliza Python 3.12 o 3.13 x64 con Tk 8.6. Python 3.14/Tk 9 no es compatible con el empaquetador fijado en este proyecto.

~~~powershell
python -m pip install -r requirements-build.txt
.\package.ps1
~~~

El script ejecuta las pruebas, genera el icono, compila un EXE autónomo con PyInstaller, comprueba su arranque y metadatos y crea un ZIP con licencias y SHA-256 en artifacts/.

Para ejecutar desde el código:

~~~powershell
python -m hexlab
python -m hexlab "C:\ruta\archivo.bin"
~~~

### Arquitectura y validación

El motor binario (hexlab/core.py) utiliza segmentos inmutables respaldados por archivos y buffers acotados, índices de offsets y guardado con respaldo. La interfaz (hexlab/app.py) dibuja únicamente las filas visibles y ejecuta operaciones largas en tareas cancelables. No incluye código de otros editores ni módulos experimentales específicos de hardware.

Las pruebas de GitHub Actions verifican el motor en Linux y Windows, la interfaz en Windows y el arranque del EXE empaquetado. La ejecución [46118484988](https://github.com/TKGHyper42/HexLab-Editor-for-Windows/actions/runs/46118484988) completó las comprobaciones del paquete autónomo. La compilación local de RC2 con Python 3.13.14 y Tk 8.6 también superó la prueba de arranque. La retención del ZIP en Actions es opcional (upload_package) por la cuota de almacenamiento.

~~~powershell
python -m unittest discover -s tests -v
$env:HEXLAB_GUI_TESTS = '1'
python -m unittest discover -s tests -v
python -m hexlab --smoke-test
~~~

### Limitaciones

Conserva respaldos de archivos importantes. El guardado necesita espacio para temporales y copias y reinicia el historial de edición. No preserva todos los metadatos NTFS ni la asignación dispersa. La detección de cambios externos no es un bloqueo exclusivo; existe una ventana de concurrencia entre comprobaciones. La búsqueda es exacta, los cambios tienen límites de memoria y la comparación usa offsets alineados. No admite edición de discos físicos ni memoria de procesos.

Antes de una versión estable quedan pendientes la aceptación manual integral, las mediciones de rendimiento con archivos grandes y la revisión final de distribución y licencias.

Licencia [MIT](LICENSE) · [Cambios](CHANGELOG.md) · [Contribuir](CONTRIBUTING.md) · [Seguridad](SECURITY.md) · [Avisos de terceros](THIRD_PARTY_NOTICES.md)

---

## English

HexLab is an independent desktop hexadecimal editor for inspecting, modifying and analyzing binary files. Dark interface, original icon and local operation with no accounts, telemetry or administrator privileges.

### Features

- Hex and ASCII editor with insertion, overwrite, deletion and undo/redo.
- Chunked reads, virtualized rows and 64-bit offsets.
- Hex and UTF-8 search, previous/next match, single-match replacement and offset navigation.
- Range selection and fill, lossless hex clipboard, text paste, export and bookmarks.
- Signed/unsigned integer and floating-point inspector, little and big endian.
- CRC32, MD5, SHA-1, SHA-256, Shannon entropy and aligned binary comparison.
- Read-only mode, staged saving, external-change checks and independent backups.
- 8, 16 or 32 bytes per row, horizontal and vertical scrolling, context menu and synthetic sample.

### Download and run

Windows 10/11 x64. Once the release is published, download the portable ZIP from [Releases](https://github.com/TKGHyper42/HexLab-Editor-for-Windows/releases), extract it and open **HexLab.exe**. A standalone EXE is also provided separately; retain the licenses and notices in the ZIP alongside it. No Python installation is required.

Version 0.1.0 RC2 is a release candidate, not certified stable. The executable is not Authenticode-signed.

### Build from source

Use Python 3.12 or 3.13 x64 with Tk 8.6. Python 3.14/Tk 9 is incompatible with the pinned packaging tool.

~~~powershell
python -m pip install -r requirements-build.txt
.\package.ps1
~~~

The script runs tests, generates the icon, builds a self-contained EXE with PyInstaller, verifies startup and metadata, and creates a ZIP with licenses and SHA-256 in artifacts/.

Run from source:

~~~powershell
python -m hexlab
python -m hexlab "C:\path\file.bin"
~~~

### Architecture and validation

The binary engine (hexlab/core.py) uses immutable file-backed pieces, bounded buffers, offset indexes and staged saving with backups. The UI (hexlab/app.py) renders visible rows and runs long operations in cancellable workers. No other editor's code or experimental hardware-specific modules are included.

GitHub Actions checks the core on Linux and Windows, GUI behavior on Windows and the packaged executable's startup. Run [46118484988](https://github.com/TKGHyper42/HexLab-Editor-for-Windows/actions/runs/46118484988) passed standalone packaging checks. A local RC2 build using Python 3.13.14/Tk 8.6 also passed its smoke test. Actions ZIP retention is optional (upload_package) because of storage quota.

~~~powershell
python -m unittest discover -s tests -v
$env:HEXLAB_GUI_TESTS = '1'
python -m unittest discover -s tests -v
python -m hexlab --smoke-test
~~~

### Limitations

Keep independent backups. Saving needs staging and backup space and clears undo history. Not all NTFS metadata or sparse allocation is preserved. External-change detection is not an exclusive lock; a concurrent-change window remains. Search is exact, edits have memory limits, and comparison uses aligned offsets. Raw-disk and process-memory editing are not supported.

Full manual acceptance, large-file performance measurement and final distribution/license review remain pending before a stable release.

[MIT license](LICENSE) · [Changelog](CHANGELOG.md) · [Contributing](CONTRIBUTING.md) · [Security](SECURITY.md) · [Third-party notices](THIRD_PARTY_NOTICES.md)
