# Architecture

core.py implements file-backed immutable pieces, cumulative offsets, bounded history and chunked reads. Saves use staged replacement, native Windows file identity checks and independent backups. Concurrent changes between checks remain a limitation.

app.py is the general editor. Only visible rows are rendered. Search, analysis, comparison and saves run in cancellable workers. The entry points are hexlab/__main__.py and launcher.py. package.ps1 builds, tests and packages the portable executable and collects notices.
