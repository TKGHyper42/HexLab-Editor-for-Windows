import tempfile
from pathlib import Path
from unittest.mock import patch
import unittest
from hexlab.core import Document, ConflictError, CancelledError, CHUNK, file_stamp

class IntegrityTests(unittest.TestCase):
    def test_memory_only_edits_detect_source_change(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"file.bin"
            p.write_bytes(b"old")
            doc=Document.open(p)
            doc.splice(0,3,b"new")
            p.write_bytes(b"external")
            with self.assertRaises(ConflictError):
                doc.read(0,3)
            with self.assertRaises(ConflictError):
                doc.splice(0,1,b"x")
            self.assertEqual(p.read_bytes(),b"external")

    def test_cancel_after_staging_preserves_destination(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"file.bin"
            p.write_bytes(b"a"*(2*CHUNK))
            doc=Document.open(p)
            doc.splice(0,1,b"x")
            calls=0
            def cancel():
                nonlocal calls
                calls+=1
                return calls>=4
            with self.assertRaises(CancelledError):
                doc.save(p,file_stamp(p),cancel)
            self.assertEqual(p.read_bytes(),b"a"*(2*CHUNK))
            self.assertTrue(doc.dirty)
            self.assertFalse(list(Path(d).glob(".hexlab-*.tmp")))

    def test_new_destination_race_no_overwrite(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"target.bin"
            doc=Document()
            doc.splice(0,0,b"our bytes")
            def cancel():
                if not p.exists():
                    p.write_bytes(b"other process")
                return False
            with self.assertRaises(ConflictError):
                doc.save(p,None,cancel)
            self.assertEqual(p.read_bytes(),b"other process")
            self.assertTrue(doc.dirty)
