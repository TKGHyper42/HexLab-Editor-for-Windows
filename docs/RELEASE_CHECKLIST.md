# Release checklist

The candidate must not be marked stable solely because it builds.

- [ ] All Linux and Windows unit checks pass.
- [ ] GUI behavior tests and packaged executable smoke tests pass.
- [ ] Manually verify default register view, branding, dark theme, resizing, selection, file editor and dialogs on Windows 10/11.
- [ ] Verify snapshot import, baseline differences and local edit export byte-for-byte.
- [ ] On the supported physical receiver, verify enumeration, explicit connect, complete snapshots, timeout/disconnect and no register configuration changes.
- [ ] Verify save, Save As, overwrite confirmation, backup recovery, external modification and cancellation with disposable files.
- [ ] Measure memory and responsiveness with large sparse files and record actual results; do not infer performance from architecture.
- [ ] Review dependencies, collected notices, source license and distribution rights.
- [ ] Review portable ZIP contents and SHA-256. No personal files, device-instance identifiers, vendor binaries or credentials.
- [ ] Owner approves final version, tag, release notes, publication and repository visibility.

Current label: 0.1.0 RC1. Hardware, manual acceptance and build results require evidence before stable publication.
