# HexLab

**Windows hexadecimal editor and register laboratory** | 0.1.0 RC1

HexLab is an independent, dark-themed desktop tool for inspecting and editing binary data. The register laboratory preserves the original desktop prototype's 256-byte workspace, color-coded differences, local edits and snapshot export. The general file editor is a separate workspace.

**Release candidate, not a certified stable release.** Keep independent backups of important files. Live receiver access remains experimental.

## Run

On Windows 10/11 x64, with Python 3.12 and Tk installed:

```powershell
python -m hexlab
python -m hexlab --file-editor
python -m hexlab --file-editor "C:\path\example.bin"
```

The default window is Register Lab. Use **File editor** to open the general editor. No device is connected automatically.

### Register Lab

- Import an exact 256-byte snapshot, inspect hex/ASCII, capture a baseline and highlight differences.
- Edit local byte values and export original or modified snapshots to new files.
- On Windows, explicitly find, select and connect the supported 1EA7:0066 receiver interface. The live transport accepts only the observed fixed read-status request; no register configuration writes are exposed.
- Battery and DPI labels are experimental interpretations of the original prototype's observations, not a universal HID specification.

### File editor

- File-backed segmented storage, virtualized rows and 64-bit offsets.
- Hexadecimal and ASCII editing, insertion, overwrite, deletion and bounded undo/redo.
- Forward/backward search, confirmed single-match replacement and navigation.
- Read-only sessions, selection export and session bookmarks.
- Signed/unsigned integer and floating-point data inspector, both byte orders.
- CRC32, SHA-256, SHA-1, MD5 and Shannon entropy; aligned binary comparison.
- Staged saves, external-change checks and separately retained backups when replacing files.

The software does not require a server, account, telemetry service or administrator privileges.

## Build and tests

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

## Scope and limitations

- Live HID is limited to the specified receiver interface. There is no arbitrary TX, firmware flashing, or raw disk/process-memory editing.
- Live hardware behavior must be tested on the physical supported receiver before declaring stable support.
- The file editor reads in chunks; large saves and backups can require substantial disk space. It does not preserve all NTFS metadata or sparse allocation. Undo is cleared after successful save.
- Per-edit and history memory budgets protect the UI from unlimited allocations. Search is exact, not regex/wildcard. Binary comparison uses aligned offsets.
- External modification detection is best-effort, not an interprocess file-locking or adversarial filesystem security guarantee.
- Platform support, licensing review, and manual visual and hardware acceptance are tracked in [the release checklist](docs/RELEASE_CHECKLIST.md).

See [architecture](docs/ARCHITECTURE.md), [security](SECURITY.md), [contributing](CONTRIBUTING.md), [changelog](CHANGELOG.md) and [third-party notices](THIRD_PARTY_NOTICES.md).
