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

    def test_clipboard_lossless_in_ascii_mode(self):
        app = self.app
        app.edit(b"\xde\xad\xbe\xef")
        app.select_all()
        self.assertTrue(app.copy())
        app.move(4)
        app.column = "ascii"
        app.paste()
        self.assertEqual(app.doc.read(0, 8), b"\xde\xad\xbe\xef"*2)

    def test_backspace_at_zero(self):
        app = self.app
        app.edit(b"\x01\x02")
        app.move(0)
        app.delete(True)
        self.assertEqual(app.doc.read(0, 2), b"\x01\x02")

    def test_sample_is_unsaved_general_document(self):
        app = self.app
        app.sample()
        self.assertIsNone(app.doc.path)
        self.assertEqual(app.doc.read(0, 256), bytes(range(256)))
        self.assertTrue(app.doc.dirty)
        app.root.update_idletasks()

    def wait_task(self):
        import time
        end = time.monotonic() + 10
        while self.app.busy and time.monotonic() < end:
            self.root.update()
            time.sleep(.01)
        self.assertFalse(self.app.busy)
        self.root.update_idletasks()

    def test_search_replace_fill_export_save_and_compare(self):
        from unittest.mock import patch
        from tempfile import TemporaryDirectory
        from pathlib import Path
        from hexlab.core import Document
        app = self.app
        with TemporaryDirectory() as d:
            src = Path(d)/"source.bin"
            src.write_bytes(b"ABCDABCD")
            with patch("hexlab.app.filedialog.askopenfilename", return_value=str(src)):
                app.open()
            self.assertEqual(app.doc.path,src)
            app.search_text.set("41 42")
            app.quick_find(False)
            self.wait_task()
            self.assertEqual(app.selection(),(0,2))
            app.quick_find(False)
            self.wait_task()
            self.assertEqual(app.selection(),(4,6))
            app.quick_find(True)
            self.wait_task()
            self.assertEqual(app.selection(),(0,2))
            with patch("hexlab.app.simpledialog.askstring",side_effect=["41 42","58 59"]), patch("hexlab.app.messagebox.askyesno",return_value=True):
                app.replace_next()
                self.wait_task()
            self.assertEqual(app.doc.read(0,8),b"XYCDABCD")
            with patch("hexlab.app.simpledialog.askstring",return_value="2 2"):
                app.select_range()
            with patch("hexlab.app.simpledialog.askstring",return_value="30"):
                app.fill_range()
            self.assertEqual(app.doc.read(0,8),b"XY00ABCD")
            app.highlight_match(0,4)
            out = Path(d)/"export.bin"
            with patch("hexlab.app.filedialog.asksaveasfilename",return_value=str(out)):
                app.export()
                self.wait_task()
            self.assertEqual(out.read_bytes(),b"XY00")
            self.assertEqual(src.read_bytes(),b"ABCDABCD")
            app.move(0)
            with patch.object(app,"report") as report:
                app.checksums()
                self.wait_task()
                self.assertEqual(report.call_args.args[1]["bytes"],8)
                with patch("hexlab.app.filedialog.askopenfilename",return_value=str(src)):
                    app.compare_file()
                    self.wait_task()
                self.assertEqual(report.call_args.args[1]["different_bytes"],4)
            with patch("hexlab.app.messagebox.showinfo"):
                app.save()
                self.wait_task()
            self.assertEqual(src.read_bytes(),b"XY00ABCD")
            self.assertFalse(app.doc.dirty)
            self.assertEqual(next(Path(d).glob("source.bin.hexlab-backup-*")).read_bytes(),b"ABCDABCD")
            app.set_document(Document.open(src,True))
            app.edit(b"!")
            app.delete()
            self.assertEqual(app.doc.read(0,8),b"XY00ABCD")

    def test_selection_render_and_bookmarks(self):
        app=self.app
        self.root.deiconify()
        self.root.geometry("1180x680")
        app.edit(bytes(range(256))*8)
        app.move(1)
        app.toggle_bookmark()
        app.move(20)
        app.toggle_bookmark()
        app.goto_bookmark()
        self.assertEqual(app.caret,1)
        app.highlight_match(0,32)
        for n in (8,16,32):
            app.set_bpr(n)
            self.root.update()
            app.render()
            self.assertEqual(app.bpr,n)
            rectangles=[app.canvas.coords(i) for i in app.canvas.find_all() if app.canvas.type(i)=="rectangle"]
            self.assertTrue(any(c[2]-c[0]>=app.canvas.winfo_width() for c in rectangles if len(c)==4 and c[1]>app.row_height()))
        self.root.withdraw()

    def test_cancel_task_and_unsaved_guard(self):
        from unittest.mock import patch
        from hexlab.core import CancelledError
        import time
        app=self.app
        app.edit(b"abc")
        with patch("hexlab.app.messagebox.askyesnocancel",return_value=None):
            app.new()
        self.assertEqual(app.doc.read(0,3),b"abc")
        def work():
            while not app.cancel.is_set():
                time.sleep(.01)
            raise CancelledError()
        app.task("Test",work,lambda _: self.fail("Cancelled task completed"))
        app.cancel.set()
        self.wait_task()
        self.assertEqual(app.hint.get(),"Cancelled")
        self.assertEqual(app.doc.read(0,3),b"abc")
