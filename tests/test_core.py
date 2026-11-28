import hashlib
import os
from pathlib import Path
import random
import tempfile
import unittest
from unittest.mock import patch
import tracemalloc
import zlib
from hexlab.core import (CHUNK, Document, ConflictError, CancelledError, file_stamp,
                         analyze, compare, inspect, parse_hex)

class DocumentTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)

    def source(self, name, data):
        p = self.root / name
        p.write_bytes(data)
        return p

    def test_unchanged_file_has_consistent_handle_identity(self):
        from hexlab.core import handle_stamp
        path = self.source("identity.bin", b"unchanged")
        stamp = file_stamp(path)
        with path.open("rb") as opened:
            self.assertEqual(stamp, handle_stamp(opened))
        doc = Document.open(path)
        for _ in range(5):
            doc.validate()
            self.assertEqual(doc.read(0, len(doc)), b"unchanged")
            self.assertEqual(stamp, file_stamp(path))

    def test_replaced_file_with_same_size_and_mtime_is_rejected(self):
        path = self.source("identity.bin", b"original")
        doc = Document.open(path)
        before = path.stat()
        replacement = self.source("replacement.bin", b"modified")
        os.utime(replacement, ns=(before.st_atime_ns, before.st_mtime_ns))
        os.replace(replacement, path)
        with self.assertRaises(ConflictError):
            doc.validate()
        self.assertEqual(path.read_bytes(), b"modified")

    def test_empty_document_and_noop(self):
        doc = Document()
        self.assertEqual(doc.read(0, 0), b"")
        doc.splice(0, 0, b"")
        self.assertFalse(doc.dirty)

    def test_insert_overwrite_delete_and_history(self):
        doc = Document.open(self.source("a.bin", b"012345"))
        doc.splice(2, 2, b"XYZ")
        self.assertEqual(doc.read(0, len(doc)), b"01XYZ45")
        doc.splice(0, 1, b"")
        self.assertEqual(doc.read(0, len(doc)), b"1XYZ45")
        self.assertTrue(doc.undo())
        self.assertEqual(doc.read(0, len(doc)), b"01XYZ45")
        self.assertTrue(doc.undo())
        self.assertFalse(doc.dirty)
        self.assertTrue(doc.redo())
        doc.splice(len(doc), 0, b"!")
        self.assertFalse(doc.redo())

    def test_randomized_edits_against_bytearray(self):
        rng = random.Random(27112026)
        original = rng.randbytes(2048)
        reference = bytearray(original)
        doc = Document.open(self.source("fuzz.bin", original))
        for _ in range(1200):
            start = rng.randrange(len(reference)+1)
            remove = rng.randrange(min(20, len(reference)-start)+1)
            data = rng.randbytes(rng.randrange(20))
            doc.splice(start, remove, data)
            reference[start:start+remove] = data
            self.assertEqual(doc.read(0, len(doc)), reference)

    def test_randomized_undo_redo(self):
        rng = random.Random(47)
        doc = Document()
        states = [b""]
        for _ in range(64):
            old = states[-1]
            pos = rng.randrange(len(old)+1)
            n = rng.randrange(min(9, len(old)-pos)+1)
            data = rng.randbytes(rng.randrange(1, 12))
            doc.splice(pos, n, data)
            states.append(old[:pos]+data+old[pos+n:])
        for expected in reversed(states[:-1]):
            self.assertTrue(doc.undo())
            self.assertEqual(doc.read(0, len(doc)), expected)
        self.assertFalse(doc.undo())
        for expected in states[1:]:
            self.assertTrue(doc.redo())
            self.assertEqual(doc.read(0, len(doc)), expected)

    def test_range_rejection(self):
        doc = Document()
        for offset, size in [(-1, 0), (0, -1), (1, 0), (0, 1)]:
            with self.assertRaises(ValueError):
                doc.read(offset, size)
            with self.assertRaises(ValueError):
                doc.splice(offset, size, b"a")

    def test_read_only(self):
        p = self.source("readonly.bin", b"123")
        doc = Document.open(p, True)
        with self.assertRaises(PermissionError):
            doc.splice(0, 1, b"x")
        with self.assertRaises(PermissionError):
            doc.save(p, file_stamp(p))
        doc.export(self.root/"export.bin", 1, 2)
        self.assertEqual((self.root/"export.bin").read_bytes(), b"23")
        self.assertEqual(p.read_bytes(), b"123")

    def test_save_replaces_and_preserves_backup(self):
        p = self.source("original.bin", b"012345")
        doc = Document.open(p)
        doc.splice(2, 2, b"xyzz")
        backup = doc.save(p, file_stamp(p))
        self.assertIsNotNone(backup)
        self.assertEqual(backup.read_bytes(), b"012345")
        self.assertEqual(p.read_bytes(), b"01xyzz45")
        self.assertFalse(doc.dirty)
        self.assertFalse(doc.undo())
        self.assertEqual(doc.read(0, len(doc)), p.read_bytes())

    def test_new_save_and_empty_save(self):
        doc = Document()
        p = self.root/"new.bin"
        self.assertIsNone(doc.save(p, None))
        self.assertEqual(p.read_bytes(), b"")
        doc.splice(0, 0, b"hello")
        q = self.root/"second.bin"
        self.assertIsNone(doc.save(q, None))
        self.assertEqual(q.read_bytes(), b"hello")
        self.assertEqual(p.read_bytes(), b"")

    def test_external_modification_rejected(self):
        p = self.source("changed.bin", b"abc")
        doc = Document.open(p)
        doc.splice(1, 1, b"Z")
        p.write_bytes(b"external change")
        with self.assertRaises(ConflictError):
            doc.read(0, 1)
        with self.assertRaises(ConflictError):
            doc.save(p, file_stamp(p))
        self.assertEqual(p.read_bytes(), b"external change")
        self.assertTrue(doc.dirty)

    def test_confirmed_target_changed(self):
        p = self.source("target.bin", b"old")
        stamp = file_stamp(p)
        p.write_bytes(b"changed target")
        doc = Document()
        doc.splice(0, 0, b"new")
        with self.assertRaises(ConflictError):
            doc.save(p, stamp)
        self.assertEqual(p.read_bytes(), b"changed target")

    def test_no_overwrite_export(self):
        p = self.source("existing.bin", b"existing")
        doc = Document()
        doc.splice(0, 0, b"other")
        with self.assertRaises(ConflictError):
            doc.export(p, 0, len(doc))
        self.assertEqual(p.read_bytes(), b"existing")

    def test_replacement_failure_preserves_original(self):
        p = self.source("blocked.bin", b"original")
        doc = Document.open(p)
        doc.splice(0, 8, b"modified")
        with patch("hexlab.core.os.replace", side_effect=PermissionError("locked")):
            with self.assertRaises(PermissionError):
                doc.save(p, file_stamp(p))
        self.assertEqual(p.read_bytes(), b"original")
        self.assertTrue(doc.dirty)
        self.assertEqual(list(self.root.glob(".hexlab-*.tmp")), [])

    def test_cancel_save_does_not_modify(self):
        p = self.source("cancel.bin", b"old")
        doc = Document.open(p)
        doc.splice(0, 0, b"new")
        with self.assertRaises(CancelledError):
            doc.save(p, file_stamp(p), lambda: True)
        self.assertEqual(p.read_bytes(), b"old")
        self.assertTrue(doc.dirty)

    def test_search_crosses_chunk_and_piece_boundaries(self):
        data = b"\0" * (CHUNK-2) + b"ABCD" + b"\0"*31 + b"ABCD"
        doc = Document.open(self.source("search.bin", data))
        doc.splice(CHUNK-1, 1, b"B")
        self.assertEqual(doc.find(b"ABCD"), CHUNK-2)
        self.assertEqual(doc.find(b"ABCD", CHUNK-1), CHUNK+33)
        self.assertEqual(doc.find(b"ABCD", len(doc), True), CHUNK+33)
        self.assertEqual(doc.find(b"ABCD", CHUNK, True), CHUNK-2)
        self.assertEqual(doc.find(b"ZZZZ"), -1)

    def test_search_end_and_cancel(self):
        doc = Document.open(self.source("end.bin", b"aaaa"))
        self.assertEqual(doc.find(b"aa", 2), 2)
        self.assertEqual(doc.find(b"aa", 4), -1)
        self.assertEqual(doc.find(b"aa", -1, True), -1)
        with self.assertRaises(CancelledError):
            doc.find(b"x", cancel=lambda: True)
        with self.assertRaises(ValueError):
            doc.find(b"")

    def test_checksums_entropy_and_inspector(self):
        doc = Document.open(self.source("all.bin", bytes(range(256))))
        result = analyze(doc)
        self.assertEqual(result["SHA-256"], hashlib.sha256(bytes(range(256))).hexdigest())
        self.assertEqual(result["CRC32"], f"{zlib.crc32(bytes(range(256))):08X}")
        self.assertAlmostEqual(result["entropy"], 8.0)
        self.assertEqual(analyze(Document())["entropy"], 0)
        self.assertEqual(inspect(b"\x01\x02")["UInt16"], "513")
        self.assertEqual(inspect(b"\x01\x02", True)["UInt16"], "258")
        self.assertEqual(inspect(b"")["Float64"], "—")
        self.assertEqual(parse_hex("DE ad\nBE EF"), b"\xde\xad\xbe\xef")
        for bad in ("", "0", "GG", "0x01", "A:B"):
            with self.assertRaises(ValueError):
                parse_hex(bad)

    def test_compare_length_and_offsets(self):
        a = Document.open(self.source("a.bin", b"ABCD"))
        b = Document.open(self.source("b.bin", b"AXCDEF"))
        self.assertEqual(compare(a, b), {"left_bytes": 4, "right_bytes": 6,
                                        "different_bytes": 3, "first_difference": 1})
        self.assertEqual(compare(a, a)["different_bytes"], 0)
        self.assertIsNone(compare(a, a)["first_difference"])

    def test_large_sparse_file(self):
        p = self.root/"sparse.bin"
        size = 128 * (1 << 30) + 17
        with p.open("wb") as f:
            if os.name == "nt":
                import ctypes
                import msvcrt
                from ctypes import wintypes
                control = ctypes.WinDLL("kernel32", use_last_error=True).DeviceIoControl
                control.argtypes = [wintypes.HANDLE, wintypes.DWORD, ctypes.c_void_p,
                                    wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD,
                                    ctypes.POINTER(wintypes.DWORD), ctypes.c_void_p]
                control.restype = wintypes.BOOL
                returned = wintypes.DWORD()
                if not control(msvcrt.get_osfhandle(f.fileno()), 0x900C4, None, 0,
                               None, 0, ctypes.byref(returned), None):
                    self.skipTest("Filesystem does not support sparse files")
            elif not os.path.exists("/proc/self"):
                self.skipTest("Sparse test restricted to Windows and Linux")
            f.seek((1 << 32) + 7)
            f.write(b"64BIT")
            f.seek(size-4)
            f.write(b"TAIL")
        tracemalloc.start()
        try:
            doc = Document.open(p)
            self.assertEqual(len(doc), size)
            self.assertEqual(doc.read((1 << 32) + 7, 5), b"64BIT")
            self.assertEqual(doc.read(size-4, 4), b"TAIL")
            doc.splice(size-4, 4, b"END")
            self.assertEqual(len(doc), size-1)
            self.assertEqual(doc.read(len(doc)-3, 3), b"END")
            self.assertTrue(doc.undo())
            self.assertEqual(doc.read(len(doc)-4, 4), b"TAIL")
            _, peak = tracemalloc.get_traced_memory()
            self.assertLess(peak, 16 * CHUNK)
        finally:
            tracemalloc.stop()

if __name__ == "__main__":
    unittest.main()
