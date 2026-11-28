"""Safe large-file benchmark: 8 GiB logical sparse file, bounded physical writes."""
import ctypes
import hashlib
import json
import os
from pathlib import Path
import platform
import sys
import tempfile
import time
import tracemalloc
from hexlab.core import Document, analyze, compare, CHUNK

def sparse(f):
    if os.name=="nt":
        import msvcrt
        from ctypes import wintypes
        fn=ctypes.WinDLL("kernel32",use_last_error=True).DeviceIoControl
        fn.argtypes=[wintypes.HANDLE,wintypes.DWORD,ctypes.c_void_p,wintypes.DWORD,ctypes.c_void_p,wintypes.DWORD,ctypes.POINTER(wintypes.DWORD),ctypes.c_void_p]
        fn.restype=wintypes.BOOL
        count=wintypes.DWORD()
        if not fn(msvcrt.get_osfhandle(f.fileno()),0x900C4,None,0,None,0,ctypes.byref(count),None):
            raise OSError("Sparse allocation unsupported; benchmark aborted before file growth")
    elif not sys.platform.startswith("linux"):
        raise OSError("Sparse benchmark supported only on Windows and Linux")

def run():
    result={"platform":platform.platform(),"python":platform.python_version(),"logical_bytes":8*(1<<30),"scan_bytes":256*CHUNK}
    with tempfile.TemporaryDirectory(prefix="hexlab-bench-") as d:
        p=Path(d)/"large.bin"
        size=result["logical_bytes"]
        marker=b"HEXLAB_64BIT_END!"
        with p.open("wb") as f:
            sparse(f)
            f.seek(size-len(marker))
            f.write(marker)
        tracemalloc.start()
        def measure(name,fn):
            t=time.perf_counter()
            value=fn()
            result[name+"_seconds"]=round(time.perf_counter()-t,6)
            return value
        doc=measure("open",lambda:Document.open(p))
        assert len(doc)==size
        def random_reads():
            for i in range(1000):
                offset=(i*7919*CHUNK)%(size-4096)
                assert len(doc.read(offset,4096))==4096
        measure("1000_random_4k_reads",random_reads)
        assert measure("forward_256m_search",lambda:doc.find(marker,size-256*CHUNK))==size-len(marker)
        assert measure("backward_search",lambda:doc.find(marker,size,True))==size-len(marker)
        def edit():
            doc.splice(size-len(marker),len(marker),b"END")
            assert doc.read(len(doc)-3,3)==b"END"
            assert doc.undo()
            assert doc.read(size-len(marker),len(marker))==marker
        measure("edit_undo",edit)
        # Hash and entropy over a bounded 16 MiB region rather than all 8 GiB.
        a=measure("analyze_16m",lambda:analyze(doc,0,16*CHUNK))
        assert a["SHA-256"]==hashlib.sha256(bytes(16*CHUNK)).hexdigest()
        out=Path(d)/"range.bin"
        measure("export_16m",lambda:doc.export(out,0,16*CHUNK))
        assert out.stat().st_size==16*CHUNK
        _,peak=tracemalloc.get_traced_memory()
        tracemalloc.stop()
        result["peak_python_traced_bytes"]=peak
        assert peak<64*CHUNK
    return result

if __name__=="__main__":
    print(json.dumps(run(),indent=2),flush=True)
