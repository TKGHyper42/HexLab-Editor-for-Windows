"""Verify the actual packaged Windows binary and notices, not just requirements."""
from pathlib import Path
import hashlib
import json
import sys
import zipfile
from PyInstaller.archive.readers import CArchiveReader

def digest(path):
    h=hashlib.sha256()
    with path.open("rb") as f:
        for b in iter(lambda:f.read(1024*1024),b""):
            h.update(b)
    return h.hexdigest()

def audit(exe,archive):
    exe=Path(exe)
    archive=Path(archive)
    toc=CArchiveReader(str(exe)).toc
    names=sorted(n.replace("\\","/") for n in toc)
    libs=[n for n in names if n.lower().endswith((".dll",".pyd"))]
    assert any(Path(n).name.lower().startswith("python3") and n.lower().endswith(".dll") for n in libs), "Python DLL absent"
    assert any("tcl86" in n.lower() for n in libs), "Tcl runtime absent"
    assert any("tk86" in n.lower() for n in libs), "Tk runtime absent"
    assert not any("register_lab" in n.lower() or "hid_windows" in n.lower() for n in names), "Unexpected device-specific modules"
    with zipfile.ZipFile(archive) as z:
        assert z.testzip() is None, "ZIP CRC mismatch"
        members=z.namelist()
        assert all(not n.startswith(("/", "\\")) and ".." not in n.replace("\\","/").split("/") for n in members)
        def one(suffix):
            matches=[n for n in members if n.endswith("/"+suffix) or n==suffix]
            assert len(matches)==1, suffix
            return matches[0]
        assert hashlib.sha256(z.read(one("HexLab.exe"))).hexdigest()==digest(exe)
        for name in ("README.md","LICENSE","CHANGELOG.md","THIRD_PARTY_NOTICES.md","licenses/manifest.json"):
            assert z.getinfo(one(name)).file_size>0
        licenses=[n for n in members if "/licenses/" in n or n.startswith("licenses/")]
        for prefix in ("Python-LICENSE","TclTk-","pyinstaller-"):
            assert any(Path(n).name.startswith(prefix) and z.getinfo(n).file_size>0 for n in licenses), f"Missing {prefix}"
        manifest=json.loads(z.read(one("licenses/manifest.json")))
    return {"exe_sha256":digest(exe),"zip_sha256":digest(archive),"exe_bytes":exe.stat().st_size,"zip_bytes":archive.stat().st_size,"archive_entries":len(names),"native_modules":libs,"notice_files":licenses,"license_manifest":manifest,"scope":"Inventory and notice presence verified; not a legal opinion, malware certification, or vulnerability database scan."}

if __name__=="__main__":
    print(json.dumps(audit(sys.argv[1],sys.argv[2]),indent=2),flush=True)
