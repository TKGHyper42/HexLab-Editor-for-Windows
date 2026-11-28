import os
import unittest

@unittest.skipUnless(os.environ.get("HEXLAB_GUI_TESTS") == "1", "Requires GUI display")
class GuiTests(unittest.TestCase):
    def setUp(self):
        import tkinter as tk
        from hexlab.app import HexLab
        self.root = tk.Tk()
        self.root.withdraw()
        self.addCleanup(self.root.destroy)
        self.app = HexLab(self.root)
        self.root.update_idletasks()

    def test_editing_selection_and_undo(self):
        app = self.app
        app.edit(b"\x01\x02\x03")
        self.assertEqual(app.doc.read(0, 3), b"\x01\x02\x03")
        app.move(1)
        app.edit(b"\xFE")
        self.assertEqual(app.doc.read(0, 3), b"\x01\xFE\x03")
        app.select_all()
        self.assertEqual(app.selection(), (0, 3))
        app.delete()
        self.assertEqual(len(app.doc), 0)
        app.undo()
        self.assertEqual(app.doc.read(0, 3), b"\x01\xFE\x03")
        self.root.update_idletasks()

    def test_insert_and_inspector(self):
        app = self.app
        app.edit(b"\x01\x02")
        app.move(1)
        app.toggle_insert()
        app.edit(b"\x03")
        self.assertEqual(app.doc.read(0, 3), b"\x01\x03\x02")
        app.move(0)
        app.big.set(True)
        app.refresh()
        self.root.update_idletasks()
        self.assertEqual(app.values["UInt16"].get(), "259")
