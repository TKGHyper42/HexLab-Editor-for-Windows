# Architecture

## Register workspace

The original local register laboratory used a 256-byte buffer, previous and baseline snapshots, an address-to-byte staging map, and a fixed observed status query. This release reorganizes that workflow into a pure model (registers.py), Windows transport (hid_windows.py) and desktop view (register_lab.py). It is not a byte-identical copy of the original prototype or its later experimental workbenches.

The default view starts offline. Only an explicitly selected currently enumerated supported receiver can be opened. Responses must contain all 64 four-byte blocks; inconsistent duplicate blocks and incomplete snapshots are rejected. Passive DPI events are displayed separately. Staged edits are never sent to the receiver. Exports are new local files.

## File editor

core.py stores a logical document as immutable pieces referring to an ordinary file or bounded inserted byte buffers. A cumulative-offset index enables chunked reads and virtualized display. Editing changes the logical piece sequence; undo/redo keeps bounded immutable states.

The save path stages data in the destination directory, flushes it, checks source and destination fingerprints, copies a prior destination to an independent backup, then replaces or creates the target. Successful save rebases the document. The original is not intentionally overwritten on a failed staging operation. A completed or partial backup may remain if a save fails; these files are not automatically deleted. Concurrent changes between checks remain a limitation.

app.py renders only visible rows and runs long search, analysis, comparison and save operations on a worker with cooperative cancellation. The UI prevents other document edits while a task is active.

## Packaging

launcher.py is the executable entry point. package.ps1 runs tests, generates an original icon, builds an onedir executable, runs smoke tests and collects notices and SHA-256 output. GitHub Actions artifacts are private while the repository remains private.
