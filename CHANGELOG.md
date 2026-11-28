# Changelog

## 0.1.0-rc.2 (release candidate)

- Independent general-purpose hex/ASCII editor, without experimental hardware-specific modules.
- File-backed segmented storage, 64-bit offsets, bounded undo/redo, staged saving and backup.
- Search, replace, range fill, lossless clipboard, inspector, checksums, entropy and binary comparison.
- Persistent search bar, context menu, horizontal scrolling, compact inspector and sample document.
- Windows file-identity checks and regression tests.
- Original gold 0x hexagon icon, embedded in the window and executable.
- Single-file Windows x64 packaging with Python 3.12/3.13 and Tk 8.6.
- Spanish-first bilingual README and consolidated documentation.

### Validation

- Actions run 46118484988 (commit 4858b97): Linux/Windows core, Windows GUI and standalone executable packaging checks passed; artifact retention intentionally skipped.
- Local Windows 11 build (application source 59c7cac): Python 3.13.14/Tk 8.6; smoke test, embedded icon and version 0.1.0-rc.2 verified.
- Local executable: 11,513,673 bytes; SHA-256: 8b116bbe7d83f5312074f8c1d4f66e1e199025f21ba3ad4b3850494a48002c00.

Manual acceptance, performance measurements and final release approval remain pending.

### Stabilization work

- Fixed a selection-rendering defect, bounded fragmented edit history and checked source identity even for fully edited ranges.
- Expanded core and GUI integration tests, including save, compare, replace, export, cancellation and unsaved edits.
- Added reproducible 8 GiB logical sparse-file benchmark and packaged executable/ZIP license inventory audit to CI. Results must be verified before changing release status.
