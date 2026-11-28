# Changelog

## 0.1.0-rc.2 (unreleased)

- General-purpose editor is the only application; experimental device modules removed.
- Preserve latest validated core, Windows file-identity fix and packaging path correction.
- Add persistent search bar, range and fill tools, horizontal scrolling, compact inspector, context menu and synthetic sample.
- Correct lossless clipboard paste and backspace at offset zero; add regression tests.
- Spanish-first bilingual README and independent branding.

- Add original multi-resolution gold 0x icon to the executable and window.
- Package as a single self-contained Windows x64 executable; require Python 3.12/3.13 and Tk 8.6 at build time.
- Validate executable metadata and icon; make CI artifact retention opt-in because the GitHub storage quota was exhausted.

Local RC2 one-file smoke test passed on Windows 11 with Python 3.13.14/Tk 8.6 (source 59c7cac). New CI packaging validation and release acceptance remain pending.
