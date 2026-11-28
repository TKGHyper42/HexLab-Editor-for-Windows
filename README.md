<div align="center">

<h1>⬡ HexLab</h1>

<p><strong>Inspecciona. Edita. Comprende cada byte.</strong></p>
<p>Editor hexadecimal independiente para Windows</p>

[![Versión](https://img.shields.io/badge/versión-0.1.0_RC2-782c46?style=flat-square)](https://github.com/TKGHyper42/HexLab-Editor-for-Windows/releases)
![Windows](https://img.shields.io/badge/Windows-10%20%7C%2011%20x64-17171b?style=flat-square&logo=windows)
![Portable](https://img.shields.io/badge/portable-EXE-d4ac6e?style=flat-square)
[![Licencia](https://img.shields.io/badge/licencia-MIT-782c46?style=flat-square)](LICENSE)
[![Validación RC2](https://img.shields.io/badge/RC2-pruebas%20aprobadas-347350?style=flat-square)](https://github.com/TKGHyper42/HexLab-Editor-for-Windows/actions/runs/46118484988)

**[Descargas](https://github.com/TKGHyper42/HexLab-Editor-for-Windows/releases)** · [Español](#español) · [English](#english) · [Código fuente](hexlab/) · [Changelog](CHANGELOG.md)

</div>

---

## Español

**HexLab** es un editor de escritorio diseñado para explorar, modificar y analizar datos binarios de cualquier formato. Combina una interfaz oscura, un motor de edición respaldado por archivos y herramientas de inspección en una aplicación portátil.

Sin cuentas, telemetría, servicios externos ni permisos de administrador.

### Un vistazo a la edición binaria

~~~text
 OFFSET             HEXADECIMAL                                       ASCII
 ─────────────────────────────────────────────────────────────────────────────
 0000000000000000   48 65 78 4C 61 62 20 7C 20 42 69 6E 61 72 79 00   HexLab | Binary.
 0000000000000010   00 01 02 03 04 05 06 07 08 09 0A 0B 0C 0D 0E 0F   ................
 0000000000000020   DE AD BE EF 12 34 56 78 FF 00 AA 55 CA FE BA BE   .....4Vx...U....
 ─────────────────────────────────────────────────────────────────────────────
~~~

<sub>Ejemplo ilustrativo de datos binarios; no es una captura de la aplicación.</sub>

### Herramientas

| Módulo | Capacidades |
| :--- | :--- |
| **Editor binario** | Edición hexadecimal y ASCII, inserción, sobrescritura, eliminación, deshacer y rehacer. |
| **Navegación** | Offsets de 64 bits, búsqueda hexadecimal y UTF-8 en ambas direcciones, reemplazo individual y marcadores. |
| **Manipulación de datos** | Selección y relleno de rangos, portapapeles hexadecimal sin pérdida, pegado de texto y exportación. |
| **Inspector de datos** | Enteros con y sin signo, números de punto flotante, little endian y big endian. |
| **Análisis** | CRC32, MD5, SHA-1, SHA-256, entropía de Shannon y comparación binaria por offsets. |
| **Integridad** | Modo de solo lectura, guardado por etapas, detección de cambios externos y respaldo independiente. |
| **Espacio de trabajo** | Interfaz oscura, búsqueda permanente, menú contextual, desplazamiento horizontal y vertical, 8/16/32 bytes por fila y muestra sintética. |

### Descarga

> [!NOTE]
> **0.1.0 RC2** es una versión candidata a lanzamiento, no una versión estable certificada. Los archivos estarán disponibles en Releases cuando se publique la versión.

| Distribución | Contenido |
| :--- | :--- |
| **HexLab.exe** | Ejecutable autónomo, con icono integrado. |
| **HexLab-0.1.0-rc.2-windows-x64.zip** | Ejecutable, documentación y licencias de terceros. Recomendado. |

**[Ir a Releases](https://github.com/TKGHyper42/HexLab-Editor-for-Windows/releases)**

**Requisitos:** Windows 10/11 x64. Extrae el ZIP y ejecuta HexLab.exe. No necesitas instalar Python. Si utilizas el EXE separado, conserva las licencias y avisos incluidos en el ZIP junto a él. El ejecutable no cuenta con firma Authenticode.

### Arquitectura

~~~text
 HexLab
 ├── hexlab/                 Aplicación
 │   ├── core.py             Motor binario
 │   └── app.py              Interfaz y herramientas
 ├── tests/                  Pruebas del motor y de la interfaz
 ├── tools/                  Icono y recopilación de licencias
 ├── assets/                 Metadatos del ejecutable
 ├── .github/workflows/      Validación automatizada
 └── package.ps1             Compilación y empaquetado
~~~

El motor utiliza segmentos inmutables respaldados por archivos, buffers acotados e índices de offsets. La interfaz virtualiza las filas visibles y ejecuta las operaciones largas mediante tareas cancelables. No incluye módulos experimentales específicos de hardware ni código de otros editores.

### Desarrollo

<details>
<summary><strong>Compilar desde el código fuente</strong></summary>

Utiliza Python **3.12 o 3.13 x64 con Tk 8.6**. Python 3.14/Tk 9 no es compatible con la versión fijada de PyInstaller.

~~~powershell
python -m pip install -r requirements-build.txt
.\package.ps1
~~~

El script ejecuta las pruebas, genera el icono, compila el EXE autónomo, verifica el arranque y los metadatos y crea el ZIP con licencias y SHA-256 en artifacts/.

Para ejecutar directamente desde el código:

~~~powershell
python -m hexlab
python -m hexlab "C:\ruta\archivo.bin"
~~~

</details>

<details>
<summary><strong>Ejecutar las pruebas</strong></summary>

~~~powershell
python -m unittest discover -s tests -v
$env:HEXLAB_GUI_TESTS = '1'
python -m unittest discover -s tests -v
python -m hexlab --smoke-test
python -m tools.benchmark
~~~

Las pruebas de interfaz requieren un entorno gráfico. La retención de artefactos de GitHub Actions es opcional mediante upload_package, debido a la cuota de almacenamiento.

</details>

### Validación de RC2

| Comprobación | Resultado |
| :--- | :--- |
| Motor binario en Windows y Linux | Aprobado |
| Pruebas de interfaz en Windows | Aprobado |
| Empaquetado autónomo y prueba de arranque | Aprobado |
| Compilación local con Python 3.13.14 / Tk 8.6 | Aprobado |
| Aceptación manual integral y benchmarks | Pendiente |

[Evidencia de GitHub Actions](https://github.com/TKGHyper42/HexLab-Editor-for-Windows/actions/runs/46118484988) · [Historial de cambios](CHANGELOG.md)

<details>
<summary><strong>Limitaciones y seguridad de los archivos</strong></summary>

Conserva respaldos independientes de tus archivos importantes. El guardado requiere espacio para temporales y copias, reinicia el historial de edición y no conserva todos los metadatos NTFS ni la asignación dispersa. La detección de cambios externos no constituye un bloqueo exclusivo: existe una ventana de concurrencia entre comprobaciones.

La búsqueda es exacta, las ediciones tienen límites de memoria y la comparación utiliza offsets alineados. No se admite edición directa de discos físicos ni memoria de procesos.

Antes de una versión estable quedan pendientes la aceptación manual integral, las mediciones de rendimiento con archivos grandes y la revisión final de distribución y licencias.

</details>

---

## English

**Inspect. Edit. Understand every byte.**

HexLab is an independent desktop hexadecimal editor for exploring, modifying and analyzing binary data in any file format. It combines a dark workspace, a file-backed editing engine and inspection tools in a portable application.

No accounts, telemetry, external services or administrator privileges required.

### Features

| Module | Capabilities |
| :--- | :--- |
| **Binary editor** | Hex and ASCII editing, insertion, overwrite, deletion, undo and redo. |
| **Navigation** | 64-bit offsets, bidirectional hex and UTF-8 search, single-match replacement and bookmarks. |
| **Data manipulation** | Range selection and fill, lossless hex clipboard, text paste and export. |
| **Data inspector** | Signed/unsigned integers, floating-point values, little and big endian. |
| **Analysis** | CRC32, MD5, SHA-1, SHA-256, Shannon entropy and aligned binary comparison. |
| **Integrity** | Read-only mode, staged saving, external-change checks and independent backups. |
| **Workspace** | Dark UI, persistent search, context menu, horizontal and vertical scrolling, 8/16/32 bytes per row and a synthetic sample. |

### Download

> [!NOTE]
> **0.1.0 RC2** is a release candidate, not certified stable. Files will become available in Releases once the release is published.

| Distribution | Contents |
| :--- | :--- |
| **HexLab.exe** | Self-contained executable with embedded icon. |
| **HexLab-0.1.0-rc.2-windows-x64.zip** | Executable, documentation and third-party licenses. Recommended. |

**[Go to Releases](https://github.com/TKGHyper42/HexLab-Editor-for-Windows/releases)**

**Requirements:** Windows 10/11 x64. Extract the ZIP and launch HexLab.exe. No Python installation is needed. If using the standalone EXE, retain the licenses and notices from the ZIP alongside it. The executable is not Authenticode-signed.

### Architecture

The binary engine ([core.py](hexlab/core.py)) uses immutable file-backed pieces, bounded buffers and offset indexes. The interface ([app.py](hexlab/app.py)) renders visible rows and runs long operations in cancellable workers. No experimental hardware-specific modules or code from other editors are included.

### Development

<details>
<summary><strong>Build from source</strong></summary>

Use **Python 3.12 or 3.13 x64 with Tk 8.6**. Python 3.14/Tk 9 is incompatible with the pinned version of PyInstaller.

~~~powershell
python -m pip install -r requirements-build.txt
.\package.ps1
~~~

The script runs tests, generates the icon, builds the standalone EXE, checks startup and metadata, and creates the ZIP with licenses and SHA-256 in artifacts/.

Run directly from source:

~~~powershell
python -m hexlab
python -m hexlab "C:\path\file.bin"
~~~

</details>

<details>
<summary><strong>Run tests</strong></summary>

~~~powershell
python -m unittest discover -s tests -v
$env:HEXLAB_GUI_TESTS = '1'
python -m unittest discover -s tests -v
python -m hexlab --smoke-test
python -m tools.benchmark
~~~

GUI tests require a graphical environment. GitHub Actions artifact retention is optional via upload_package because of storage quota.

</details>

### RC2 validation

| Check | Result |
| :--- | :--- |
| Binary engine on Windows and Linux | Passed |
| Windows GUI tests | Passed |
| Standalone packaging and startup smoke test | Passed |
| Local Python 3.13.14 / Tk 8.6 build | Passed |
| Full manual acceptance and benchmarks | Pending |

[GitHub Actions evidence](https://github.com/TKGHyper42/HexLab-Editor-for-Windows/actions/runs/46118484988) · [Changelog](CHANGELOG.md)

<details>
<summary><strong>Limitations and file safety</strong></summary>

Keep independent backups of important files. Saving requires staging and backup space, clears edit history, and does not preserve all NTFS metadata or sparse allocation. External-change detection is not an exclusive lock; a concurrent-change window remains.

Search is exact, edits are memory-bounded, and comparison uses aligned offsets. Raw-disk and process-memory editing are not supported.

Full manual acceptance, large-file performance measurements and final distribution/license review remain pending before a stable release.

</details>

---

<div align="center">

**HexLab · Independent binary editor**

[MIT License](LICENSE) · [Contributing](CONTRIBUTING.md) · [Security](SECURITY.md) · [Third-party notices](THIRD_PARTY_NOTICES.md)

<sub>0x00 → 0xFF · Every byte counts.</sub>

</div>
