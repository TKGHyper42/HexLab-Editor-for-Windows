import random
import unittest
from hexlab.registers import RegisterWorkspace, SnapshotAssembler, STATUS_REQUEST

class RegisterTests(unittest.TestCase):
    def test_snapshot_order_and_duplicate(self):
        source = bytes(range(256))
        blocks = [bytes([0xb5,5,i,4])+source[i:i+4] for i in range(0,256,4)]
        random.Random(47).shuffle(blocks)
        a = SnapshotAssembler()
        self.assertIsNone(a.feed(b"\xb5\x20\x00\x43"+bytes(4)))
        self.assertIsNone(a.feed(blocks[0]))
        for block in blocks[:-1]:
            self.assertIsNone(a.feed(block))
        self.assertEqual(a.feed(blocks[-1]),source)

    def test_conflicting_duplicates_and_invalid_reports(self):
        a = SnapshotAssembler()
        for report in (b"",b"\xb5\x05",bytes([0xb5,5,1,4,0,0,0,0]),
                       bytes([0xb5,5,4,3,0,0,0,0])):
            self.assertIsNone(a.feed(report))
        self.assertFalse(a.blocks)
        a.feed(bytes([0xb5,5,0,4,1,2,3,4]))
        with self.assertRaises(ValueError):
            a.feed(bytes([0xb5,5,0,4,9,2,3,4]))
        self.assertEqual(STATUS_REQUEST, bytes.fromhex("B5 05 00 00 00 00 00 00"))

    def test_local_edit_baseline_export(self):
        m = RegisterWorkspace()
        m.load(bytes(range(256)))
        m.set_baseline()
        changed = bytearray(m.current)
        changed[0] = 99
        m.load(bytes(changed))
        self.assertEqual(m.tag(0),"diff")
        self.assertEqual(m.tag(0x5d),"known")
        m.edit(0,42)
        self.assertEqual(m.tag(0),"edited")
        self.assertEqual(m.export()[0],99)
        self.assertEqual(m.export(True)[0],42)
        m.staged.clear()
        self.assertEqual(m.tag(0),"diff")
        m.clear_baseline()
        self.assertEqual(m.tag(0),"changed")
        m.load(bytes(256),reset=True)
        self.assertIsNone(m.previous)
        self.assertEqual(m.snapshots,1)

    def test_validation_and_metrics(self):
        m = RegisterWorkspace()
        with self.assertRaises(ValueError):
            m.export()
        with self.assertRaises(ValueError):
            m.load(bytes(255))
        data = bytearray(256)
        data[0x5d] = 1
        data[0x96] = 87
        m.load(bytes(data))
        self.assertEqual(m.metrics(),("87%","2 / 3"))
        for offset, value in ((-1,1),(256,0),(0,-1),(0,256)):
            with self.assertRaises(ValueError):
                m.edit(offset,value)
