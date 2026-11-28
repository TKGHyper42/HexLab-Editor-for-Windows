# HexLab

**Editor hexadecimal general para Windows | 0.1.0 RC2**

[Español](#español) · [English](#english)

## Español

HexLab es un editor hexadecimal independiente, con interfaz oscura, para inspeccionar y editar archivos binarios de cualquier formato.

### Funciones

- Edición hexadecimal y ASCII, inserción, sobrescritura, borrado y Undo/Redo.
- Lectura por segmentos, filas virtualizadas, offsets de 64 bits.
- Búsqueda hexadecimal/UTF-8, reemplazo individual, navegación por offset.
- Selección de rangos, relleno, portapapeles hexadecimal sin pérdida, pegado de texto explícito, exportación y marcadores.
- Inspector de enteros y punto flotante, little endian y big endian.
- CRC32, MD5, SHA-1, SHA-256, entropía y comparación binaria.
- Solo lectura, guardado por etapas, detección de cambios externos y respaldo independiente.
- Vista de 8, 16 o 32 bytes por fila, desplazamiento horizontal y muestra sintética.

### Ejecutar

Windows 10/11 x64, Python 3.12 con Tk:

~~~powershell
python -m hexlab
python -m hexlab "C:\ruta\archivo.bin"
~~~

Para la distribución portátil, extrae todo el ZIP y abre HexLab.exe.

### Compilar y probar

~~~powershell
python -m unittest discover -s tests -v
$env:HEXLAB_GUI_TESTS = '1'
python -m unittest discover -s tests -v
python -m hexlab --smoke-test
python -m pip install -r requirements-build.txt
.\package.ps1
~~~

GitHub Actions prueba Windows y Linux y prepara el ZIP x64 con SHA-256 después de las comprobaciones. No publica versiones automáticamente.

### Limitaciones

Versión candidata, no certificada estable. Conserva respaldos de archivos importantes. Guardar puede requerir espacio adicional para temporales y copias; el historial se reinicia tras guardar. No se conservan todos los metadatos NTFS ni la asignación dispersa. La detección de cambios externos es de mejor esfuerzo, no un bloqueo exclusivo. La búsqueda es exacta. No admite edición directa de discos físicos ni memoria de procesos. El ejecutable no cuenta con firma Authenticode.

Consulta [arquitectura](docs/ARCHITECTURE.md), [seguridad](SECURITY.md), [contribución](CONTRIBUTING.md), [cambios](CHANGELOG.md), [avisos de terceros](THIRD_PARTY_NOTICES.md) y [criterios de lanzamiento](docs/RELEASE_CHECKLIST.md).

---

## English

HexLab is an independent dark-themed general-purpose hexadecimal editor for inspecting and editing arbitrary binary files.

### Features

- Hex and ASCII editing, insertion, overwrite, deletion and undo/redo.
- Segmented reads, virtualized rows and 64-bit offsets.
- Hex/UTF-8 search, single-match replacement and offset navigation.
- Range selection, fill, lossless hex clipboard, explicit text paste, export and bookmarks.
- Integer and floating-point inspector, little and big endian.
- CRC32, MD5, SHA-1, SHA-256, entropy and binary comparison.
- Read-only mode, staged saving, external-change checks and independent backups.
- 8, 16 or 32 bytes per row, horizontal scrolling and a synthetic sample document.

### Run

Windows 10/11 x64, Python 3.12 with Tk:

~~~powershell
python -m hexlab
python -m hexlab "C:\path\file.bin"
~~~

For the portable distribution, extract the complete ZIP and open HexLab.exe.

### Build and test

~~~powershell
python -m unittest discover -s tests -v
$env:HEXLAB_GUI_TESTS = '1'
python -m unittest discover -s tests -v
python -m hexlab --smoke-test
python -m pip install -r requirements-build.txt
.\package.ps1
~~~

GitHub Actions tests Windows and Linux and prepares the x64 ZIP and SHA-256 after checks pass. It does not publish releases automatically.

### Limitations

Release candidate, not certified stable. Keep independent backups. Saving may require extra disk space for staging and backups, and clears undo history. Not all NTFS metadata or sparse allocation is preserved. External modification detection is best-effort, not an exclusive lock. Search is exact. Direct raw-disk and process-memory editing are not supported. The executable is not Authenticode-signed.

See [architecture](docs/ARCHITECTURE.md), [security](SECURITY.md), [contributing](CONTRIBUTING.md), [changes](CHANGELOG.md), [third-party notices](THIRD_PARTY_NOTICES.md) and [release criteria](docs/RELEASE_CHECKLIST.md).
