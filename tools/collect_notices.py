"""Collect available license files from the installed build toolchain."""
from pathlib import Path
import importlib.metadata as metadata
import json
import shutil
import sys

out = Path(sys.argv[1])
out.mkdir(exist_ok=False)
base = Path(sys.base_prefix)
manifest = []
def add(source, name):
    if source.is_file():
        target = out / name
        if not target.exists():
            shutil.copyfile(source, target)
            manifest.append(name)

for name in ("LICENSE.txt", "LICENSE", "LICENSE.rst"):
    add(base / name, "Python-" + name)
for root in (base / "tcl", base / "Lib" / "tkinter"):
    if root.is_dir():
        for p in root.rglob("*"):
            if p.is_file() and p.name.lower().startswith(("license", "copying")):
                add(p, "TclTk-" + "-".join(p.relative_to(root).parts))
for name in ("pyinstaller", "pyinstaller-hooks-contrib", "altgraph", "packaging",
             "pefile", "pywin32-ctypes", "setuptools"):
    try:
        dist = metadata.distribution(name)
    except metadata.PackageNotFoundError:
        continue
    for entry in dist.files or []:
        if entry.name.lower().startswith(("license", "copying", "notice")):
            add(Path(dist.locate_file(entry)), name + "-" + entry.name)
    manifest.append(name + " version " + dist.version)
(out / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
for prefix in ("Python-LICENSE", "TclTk-", "pyinstaller-"):
    if not any(x.startswith(prefix) for x in manifest):
        raise SystemExit(f"Required runtime notice missing: {prefix}")
