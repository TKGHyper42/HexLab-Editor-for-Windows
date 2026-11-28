# Contributing

Use a feature branch and a focused pull request. Run the test suite and describe the change, expected behavior and limitations. Prefer deterministic synthetic fixtures, especially for file corruption and HID parsing.

Do not commit private dumps, machine-specific paths, device-instance identifiers, generated binaries or credentials. New hardware transports must be opt-in and reviewed for side effects. Do not add unknown commands or register writes.

For release candidates, run Windows GUI smoke tests and packaging in addition to unit tests. Preserve the original bytes during failed or cancelled saves. Add regression tests for every data-integrity fix.

The repository owner controls merging, release publication and visibility.
