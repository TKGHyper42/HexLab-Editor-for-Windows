# Release checklist

- [ ] Linux and Windows core tests pass.
- [ ] Windows GUI tests and packaged smoke test pass.
- [ ] Manual acceptance: editing, selection, scrolling, search, inspector, comparison, dialogs, resizing.
- [ ] Byte-for-byte save, recovery and cancellation with disposable files.
- [ ] Large-file benchmarks and memory measurements.
- [ ] Review runtime notices, source license and ZIP/SHA-256.
- [ ] Owner authorizes publication and visibility.

Current candidate: 0.1.0 RC2.

## Verified evidence

- Source 59c7cac: Windows and Linux core checks, Windows GUI checks and previous onedir package succeeded in Actions run 46117897161. Artifact upload failed due to account storage quota.
- Source 59c7cac: local Windows 11 one-file executable built with Python 3.13.14/Tk 8.6, 11,513,673 bytes, version 0.1.0-rc.2, embedded icon and executable smoke test verified. Python 3.14/Tk 9 packaging failed and was not distributed.
- Re-run CI for the current package script. Request artifact upload manually once storage is available; skipped upload does not mean an artifact exists.
