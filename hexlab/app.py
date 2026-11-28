"""Virtualized desktop UI. No network access, plugins, or elevated privileges."""
from __future__ import annotations

import queue
import threading
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, simpledialog, font
from pathlib import Path
import sys

from . import __version__
from .core import (Document, CancelledError, MAX_READ, MAX_EDIT, analyze, compare,
                   inspect, parse_hex, checked_path, file_stamp)

BG = "#101014"
PANEL = "#1c1a20"
FG = "#ece6ea"
MUTED = "#a99ca5"
ACCENT = "#a92e52"
SELECT = "#62283d"
MONO = "Consolas" if sys.platform == "win32" else "DejaVu Sans Mono"


class HexLab:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.doc = Document()
        self.caret = 0
        self.anchor: int | None = None
        self.drag_start = 0
        self.top = 0
        self.bpr = 16
        self.insert = False
        self.column = "hex"
        self.nibble = ""
        self.pattern = b""
        self.big = tk.BooleanVar(value=False)
        self.busy = False
        self.cancel = threading.Event()
        self.results: queue.Queue = queue.Queue()
        self.bookmarks: set[int] = set()
        self.pending_render = False
        self.root.title("HexLab")
        self.root.configure(bg=BG)
        self.root.geometry("1180x680")
        self.root.minsize(960, 520)
        self.style()
        self.menu()
        self.layout()
        self.bindings()
        self.root.protocol("WM_DELETE_WINDOW", self.close)
        self.refresh()

    def style(self):
        s = ttk.Style(self.root)
        s.theme_use("clam")
        s.configure(".", background=PANEL, foreground=FG, fieldbackground=BG,
                    troughcolor=BG, bordercolor="#302a32", font=("Segoe UI", 10))
        s.configure("TButton", padding=(10, 6))
        s.map("TButton", background=[("active", ACCENT), ("pressed", SELECT)])
        s.configure("TCheckbutton", background=PANEL, foreground=FG)
        s.map("TCheckbutton", background=[("active", PANEL)])
        s.configure("Title.TLabel", font=("Segoe UI", 12, "bold"))
        s.configure("Muted.TLabel", foreground=MUTED)
        s.configure("Vertical.TScrollbar", background="#3b303a", troughcolor=BG,
                    arrowcolor=FG)
        self.root.option_add("*Menu.background", PANEL)
        self.root.option_add("*Menu.foreground", FG)
        self.root.option_add("*Menu.activeBackground", ACCENT)
        self.root.option_add("*Menu.activeForeground", FG)
        self.root.option_add("*Menu.tearOff", False)

    def menu(self):
        bar = tk.Menu(self.root)
        def section(name, items):
            m = tk.Menu(bar, tearoff=False)
            for label, callback, key in items:
                if label is None:
                    m.add_separator()
                else:
                    m.add_command(label=label, command=callback, accelerator=key)
            bar.add_cascade(label=name, menu=m)
        section("File", [
            ("New", self.new, "Ctrl+N"), ("Open...", self.open, "Ctrl+O"),
            ("Open read-only...", lambda: self.open(True), ""),
            ("Save", self.save, "Ctrl+S"), ("Save as...", lambda: self.save(True), "Ctrl+Shift+S"),
            ("Export selection...", self.export, ""), (None, None, ""),
            ("Exit", self.close, "Alt+F4")])
        section("Edit", [
            ("Undo", self.undo, "Ctrl+Z"), ("Redo", self.redo, "Ctrl+Y"),
            ("Copy", self.copy, "Ctrl+C"), ("Cut", self.cut, "Ctrl+X"),
            ("Paste", self.paste, "Ctrl+V"), ("Delete", self.delete, "Del"),
            ("Select all", self.select_all, "Ctrl+A"),
            ("Insert / overwrite", self.toggle_insert, "Ins")])
        section("Search", [
            ("Find hexadecimal...", lambda: self.find_dialog(False), "Ctrl+F"),
            ("Find text (UTF-8)...", lambda: self.find_dialog(True), ""),
            ("Find next", lambda: self.find_next(False), "F3"),
            ("Find previous", lambda: self.find_next(True), "Shift+F3"),
            ("Replace next (hex)...", self.replace_next, "Ctrl+H"),
            ("Go to offset...", self.goto, "Ctrl+G")])
        section("Tools", [
            ("Checksums and entropy", self.checksums, ""),
            ("Compare binary files...", self.compare_file, ""),
            ("Toggle bookmark", self.toggle_bookmark, "Ctrl+B"),
            ("Go to bookmark...", self.goto_bookmark, "")])
        section("View", [
            ("8 bytes per row", lambda: self.set_bpr(8), ""),
            ("16 bytes per row", lambda: self.set_bpr(16), ""),
            ("Larger font", lambda: self.zoom(1), "Ctrl++"),
            ("Smaller font", lambda: self.zoom(-1), "Ctrl+-")])
        section("Help", [("About HexLab", self.about, "")])
        self.root.configure(menu=bar)

    def layout(self):
        toolbar = ttk.Frame(self.root, padding=(10, 7))
        toolbar.pack(fill="x")
        ttk.Label(toolbar, text="HEXLAB", style="Title.TLabel").pack(side="left", padx=(0, 14))
        for label, command in (("New", self.new), ("Open", self.open), ("Save", self.save),
                               ("Undo", self.undo), ("Redo", self.redo),
                               ("Find", lambda: self.find_dialog(False)), ("Go to", self.goto)):
            ttk.Button(toolbar, text=label, command=command).pack(side="left", padx=2)
        self.mode_text = tk.StringVar()
        ttk.Label(toolbar, textvariable=self.mode_text, style="Muted.TLabel").pack(side="right")
        bottom = ttk.Frame(self.root, padding=(9, 6))
        bottom.pack(side="bottom", fill="x")
        self.status = tk.StringVar()
        self.hint = tk.StringVar(value="Ready")
        ttk.Label(bottom, textvariable=self.status).pack(side="left")
        self.cancel_button = ttk.Button(bottom, text="Cancel task", command=self.cancel.set, state="disabled")
        self.cancel_button.pack(side="right")
        ttk.Label(bottom, textvariable=self.hint, style="Muted.TLabel").pack(side="right", padx=8)

        frame = ttk.Frame(self.root)
        frame.pack(fill="both", expand=True, padx=8, pady=(0, 5))
        inspector = ttk.Frame(frame, padding=12, width=205)
        inspector.pack(side="right", fill="y", padx=(6, 0))
        inspector.pack_propagate(False)
        ttk.Label(inspector, text="DATA INSPECTOR", style="Title.TLabel").pack(anchor="w")
        ttk.Checkbutton(inspector, text="Big endian", variable=self.big, command=self.refresh).pack(anchor="w", pady=8)
        self.values = {}
        for name in inspect(b""):
            ttk.Label(inspector, text=name, style="Muted.TLabel").pack(anchor="w")
            var = tk.StringVar(value="—")
            self.values[name] = var
            value = ttk.Entry(inspector, textvariable=var, state="readonly", width=23)
            value.pack(fill="x", pady=(0, 3))
        editor = ttk.Frame(frame)
        editor.pack(side="left", fill="both", expand=True)
        self.f = font.Font(family=MONO, size=11)
        self.canvas = tk.Canvas(editor, bg=BG, highlightthickness=0, takefocus=True,
                                scrollregion=(0, 0, 1, 1))
        self.vscroll = ttk.Scrollbar(editor, orient="vertical", command=self.scroll)
        self.vscroll.pack(side="right", fill="y")
        self.canvas.pack(fill="both", expand=True)
        self.canvas.bind("<Configure>", lambda _e: self.schedule_render())
        self.canvas.bind("<Button-1>", self.click)
        self.canvas.bind("<B1-Motion>", self.drag)
        self.canvas.bind("<MouseWheel>", self.wheel)
        self.canvas.bind("<Button-4>", lambda e: self.scroll_rows(-3))
        self.canvas.bind("<Button-5>", lambda e: self.scroll_rows(3))
        self.canvas.bind("<KeyPress>", self.key)
        self.canvas.bind("<Tab>", self.switch_column)
        self.canvas.focus_set()

    def bindings(self):
        for seq, callback in (
            ("<Control-n>", self.new), ("<Control-o>", self.open),
            ("<Control-s>", self.save), ("<Control-Shift-S>", lambda: self.save(True)),
            ("<Control-z>", self.undo), ("<Control-y>", self.redo),
            ("<Control-c>", self.copy), ("<Control-x>", self.cut),
            ("<Control-v>", self.paste), ("<Control-a>", self.select_all),
            ("<Control-f>", lambda: self.find_dialog(False)), ("<Control-h>", self.replace_next),
            ("<Control-g>", self.goto), ("<Control-b>", self.toggle_bookmark),
            ("<F3>", lambda: self.find_next(False)), ("<Shift-F3>", lambda: self.find_next(True)),
            ("<Control-plus>", lambda: self.zoom(1)), ("<Control-minus>", lambda: self.zoom(-1)),
        ):
            self.root.bind(seq, lambda _e, fn=callback: (fn(), "break")[1])

    def ready(self):
        return not self.busy

    def show_error(self, exc):
        messagebox.showerror("HexLab", str(exc), parent=self.root)

    def guard(self, action):
        if not self.ready():
            return
        if not self.doc.dirty:
            action()
            return
        answer = messagebox.askyesnocancel("Unsaved changes", "Save changes before continuing?", parent=self.root)
        if answer is True:
            self.save(done=action)
        elif answer is False:
            action()

    def set_document(self, doc):
        self.doc = doc
        self.caret = self.top = 0
        self.anchor = None
        self.nibble = ""
        self.pattern = b""
        self.bookmarks.clear()
        self.hint.set("Ready")
        self.canvas.focus_set()
        self.refresh()

    def new(self):
        self.guard(lambda: self.set_document(Document()))

    def open(self, readonly=False):
        def action():
            path = filedialog.askopenfilename(parent=self.root)
            if path:
                try:
                    self.set_document(Document.open(path, readonly))
                except Exception as e:
                    self.show_error(e)
        self.guard(action)

    def close(self):
        if self.busy:
            if messagebox.askyesno("Operation running", "Request cancellation? Close again after the task finishes.",
                                   parent=self.root):
                self.cancel.set()
            return
        self.guard(self.root.destroy)

    def save(self, as_new=False, done=None):
        if not self.ready():
            return
        if self.doc.readonly:
            self.show_error("Read-only session. Export a selection to a new file instead.")
            return
        path = self.doc.path
        if as_new or path is None:
            value = filedialog.asksaveasfilename(parent=self.root, confirmoverwrite=True)
            if not value:
                return
            path = Path(value)
        try:
            path = checked_path(path)
            expected = file_stamp(path)
            if path != self.doc.path and expected is not None:
                if not messagebox.askyesno("Overwrite existing file?",
                        "HexLab will retain a separate backup. Continue?", parent=self.root):
                    return
            if path == self.doc.path and self.doc.source and expected != self.doc.source.stamp:
                raise OSError("Original file changed externally. Reload before editing.")
        except Exception as e:
            self.show_error(e)
            return
        def complete(backup):
            self.hint.set("Saved; undo history reset")
            self.refresh()
            if backup:
                messagebox.showinfo("File saved", f"Previous bytes retained at:\n{backup}", parent=self.root)
            if done:
                done()
        self.task("Saving", lambda: self.doc.save(path, expected, self.cancel.is_set), complete)

    def selection(self):
        if self.anchor is None or not len(self.doc):
            return self.caret, self.caret
        return min(self.anchor, self.caret), min(len(self.doc), max(self.anchor, self.caret) + 1)

    def export(self):
        if not self.ready():
            return
        lo, hi = self.selection()
        if hi == lo:
            self.show_error("Select bytes first.")
            return
        value = filedialog.asksaveasfilename(parent=self.root, confirmoverwrite=True)
        if not value:
            return
        self.task("Exporting", lambda: self.doc.export(value, lo, hi - lo, self.cancel.is_set),
                  lambda _: self.hint.set("Selection exported"))

    def task(self, name, work, done):
        if self.busy:
            return
        self.busy = True
        self.cancel.clear()
        self.hint.set(name + "…")
        self.cancel_button.configure(state="normal")
        def worker():
            try:
                self.results.put((True, work()))
            except Exception as exc:
                self.results.put((False, exc))
        def poll():
            try:
                ok, value = self.results.get_nowait()
            except queue.Empty:
                self.root.after(50, poll)
                return
            self.busy = False
            self.cancel_button.configure(state="disabled")
            if ok:
                self.hint.set("Ready")
                done(value)
            elif isinstance(value, CancelledError):
                self.hint.set("Cancelled")
            else:
                self.hint.set("Operation failed")
                self.show_error(value)
            # A completion callback may have closed the window.
            try:
                if self.root.winfo_exists():
                    self.refresh()
            except tk.TclError:
                pass
        threading.Thread(target=worker, daemon=True, name="hexlab-task").start()
        self.root.after(50, poll)

    def rows(self):
        return max(1, (self.canvas.winfo_height() - self.row_height() - 5) // self.row_height())

    def row_height(self):
        return self.f.metrics("linespace") + 5

    def total_rows(self):
        return len(self.doc) // self.bpr + 1

    def char_width(self):
        return self.f.measure("0")

    def columns(self):
        c = self.char_width()
        return 12 + 18 * c, 12 + (18 + 3 * self.bpr + 3) * c

    def schedule_render(self):
        if not self.pending_render:
            self.pending_render = True
            self.root.after_idle(self.render)

    def refresh(self):
        if self.busy:
            return
        self.caret = max(0, min(self.caret, len(self.doc)))
        if self.anchor is not None:
            self.anchor = min(self.anchor, len(self.doc))
        self.top = max(0, min(self.top, max(0, self.total_rows() - self.rows())))
        self.root.title(f"HexLab {__version__} — {self.doc.path.name if self.doc.path else 'Untitled'}"
                        + (" *" if self.doc.dirty else ""))
        self.mode_text.set("READ ONLY" if self.doc.readonly else ("INSERT" if self.insert else "OVERWRITE"))
        self.schedule_render()

    def render(self):
        self.pending_render = False
        if self.busy:
            return
        c, rh = self.char_width(), self.row_height()
        hx, ax = self.columns()
        total, visible = self.total_rows(), self.rows()
        self.top = max(0, min(self.top, max(0, total - visible)))
        self.vscroll.set(self.top / total, min(1, (self.top + visible) / total))
        cv = self.canvas
        cv.delete("all")
        cv.create_rectangle(0, 0, cv.winfo_width(), rh + 4, fill=PANEL, outline="")
        def text(x, y, value, color=FG):
            cv.create_text(x, y, text=value, anchor="nw", font=self.f, fill=color)
        text(12, 3, "OFFSET (HEX)", MUTED)
        text(hx, 3, " ".join(f"{n:02X}" for n in range(self.bpr)), MUTED)
        text(ax, 3, "ASCII", MUTED)
        start = self.top * self.bpr
        count = max(0, min(len(self.doc) - start, visible * self.bpr))
        try:
            data = self.doc.read(min(start, len(self.doc)), count)
            lo, hi = self.selection()
            for row in range(visible):
                offset = start + row * self.bpr
                if offset > len(self.doc):
                    break
                y = (row + 1) * rh + 4
                if row % 2:
                    cv.create_rectangle(0, y, cv.winfo_width(), y + rh, fill="#151319", outline="")
                text(12, y + 1, f"{offset:016X}", ACCENT if offset in self.bookmarks else MUTED)
                line = data[row*self.bpr:(row+1)*self.bpr]
                for i in range(min(self.bpr, len(line) + (offset + len(line) == len(self.doc)))):
                    pos = offset + i
                    x, xa = hx + 3*c*i, ax + c*i
                    if lo <= pos < hi:
                        for xx, width in ((x, 2*c), (xa, c)):
                            cv.create_rectangle(xx-1, y, xx+width, y+rh, fill=SELECT, outline="")
                    if pos == self.caret:
                        for xx, width in ((x, 2*c), (xa, c)):
                            cv.create_rectangle(xx-1, y, xx+width, y+rh, outline=ACCENT, width=2)
                    if i < len(line):
                        b = line[i]
                        val = self.nibble + "_" if pos == self.caret and self.nibble else f"{b:02X}"
                        text(x, y+1, val, FG)
                        text(xa, y+1, chr(b) if 32 <= b <= 126 else ".", FG if 32 <= b <= 126 else MUTED)
                    elif pos == self.caret and self.nibble:
                        text(x, y+1, self.nibble + "_")
            values = inspect(self.doc.read(self.caret, min(8, len(self.doc)-self.caret)), self.big.get())
            for name, var in self.values.items():
                var.set(values[name])
            self.status.set(f"Offset 0x{self.caret:016X}  |  {len(self.doc):,} bytes  |  Selection {hi-lo:,}  |  {self.column.upper()}")
        except Exception as e:
            for var in self.values.values():
                var.set("—")
            text(12, rh + 12, "Cannot read file; it may have changed externally.", ACCENT)
            self.hint.set(str(e))

    def scroll(self, action, value, units=None):
        if self.busy:
            return
        if action == "moveto":
            self.top = int(float(value) * self.total_rows())
        elif action == "scroll":
            self.top += int(value) * (self.rows() if units == "pages" else 1)
        self.refresh()

    def scroll_rows(self, delta):
        if not self.busy:
            self.top += delta
            self.refresh()
        return "break"

    def wheel(self, event):
        delta = event.delta
        return self.scroll_rows(-3 if delta > 0 else 3 if delta < 0 else 0)

    def visible_caret(self):
        row = self.caret // self.bpr
        if row < self.top:
            self.top = row
        if row >= self.top + self.rows():
            self.top = row - self.rows() + 1
        self.refresh()

    def position(self, x, y, dragging=False):
        rh, c = self.row_height(), self.char_width()
        row = (y - rh - 4) // rh
        if row < 0 or row >= self.rows():
            return None
        hx, ax = self.columns()
        if hx <= x < hx + 3*c*self.bpr:
            col, side = int((x-hx)//(3*c)), "hex"
        elif ax <= x < ax+c*self.bpr:
            col, side = int((x-ax)//c), "ascii"
        elif dragging:
            col, side = (0 if x < hx else self.bpr-1), self.column
        else:
            return None
        return min(len(self.doc), (self.top + row)*self.bpr + col), side

    def click(self, event):
        if self.busy:
            return "break"
        self.canvas.focus_set()
        pos = self.position(event.x, event.y)
        if pos:
            offset, self.column = pos
            self.nibble = ""
            if event.state & 1:
                if self.anchor is None:
                    self.anchor = self.caret
                self.drag_start = self.anchor
            else:
                self.anchor = None
                self.drag_start = offset
            self.caret = offset
            self.refresh()
        return "break"

    def drag(self, event):
        if not self.busy:
            pos = self.position(event.x, event.y, True)
            if pos:
                self.anchor = self.drag_start
                self.caret = pos[0]
                self.refresh()
        return "break"

    def move(self, target, select=False):
        if select:
            if self.anchor is None:
                self.anchor = self.caret
        else:
            self.anchor = None
        self.caret = max(0, min(target, len(self.doc)))
        self.nibble = ""
        self.visible_caret()

    def switch_column(self, _event=None):
        if not self.busy:
            self.column = "ascii" if self.column == "hex" else "hex"
            self.nibble = ""
            self.refresh()
        return "break"

    def key(self, event):
        if self.busy:
            return "break"
        # Let application shortcuts propagate; do not interpret Ctrl/Alt as byte input.
        if event.state & (4 | 8 | 0x20000):
            return
        name = event.keysym
        offsets = {"Left": -1, "Right": 1, "Up": -self.bpr, "Down": self.bpr,
                   "Prior": -self.rows()*self.bpr, "Next": self.rows()*self.bpr}
        if name in offsets:
            self.move(self.caret + offsets[name], bool(event.state & 1))
        elif name == "Home":
            self.move(self.caret - self.caret % self.bpr, bool(event.state & 1))
        elif name == "End":
            self.move(self.caret - self.caret % self.bpr + self.bpr - 1, bool(event.state & 1))
        elif name == "Insert":
            self.toggle_insert()
        elif name == "Delete":
            self.delete()
        elif name == "BackSpace":
            if self.nibble:
                self.nibble = ""
                self.refresh()
            else:
                self.delete(True)
        elif name == "Escape":
            self.anchor = None
            self.nibble = ""
            self.refresh()
        elif self.doc.readonly:
            return "break"
        elif self.column == "hex" and event.char and event.char in "0123456789abcdefABCDEF":
            self.nibble += event.char.upper()
            if len(self.nibble) == 2:
                data = bytes.fromhex(self.nibble)
                self.nibble = ""
                self.edit(data)
            else:
                self.refresh()
        elif self.column == "ascii" and event.char and len(event.char) == 1 and 32 <= ord(event.char) <= 126:
            self.edit(event.char.encode("ascii"))
        else:
            return
        return "break"

    def edit(self, data):
        if not self.ready():
            return
        lo, hi = self.selection()
        remove = hi-lo if hi > lo else (0 if self.insert else min(len(data), len(self.doc)-lo))
        try:
            self.doc.splice(lo, remove, data)
            self.bookmarks.clear()
            self.caret = lo + len(data)
            self.anchor = None
            self.nibble = ""
            self.visible_caret()
        except Exception as e:
            self.show_error(e)

    def delete(self, backwards=False):
        if not self.ready():
            return
        lo, hi = self.selection()
        if hi == lo:
            if backwards and lo:
                lo -= 1
            elif not backwards and hi < len(self.doc):
                hi += 1
        if hi > lo:
            try:
                self.doc.splice(lo, hi-lo, b"")
                self.bookmarks.clear()
                self.caret, self.anchor = lo, None
                self.nibble = ""
                self.visible_caret()
            except Exception as e:
                self.show_error(e)

    def select_all(self):
        if self.ready() and len(self.doc):
            self.anchor, self.caret = len(self.doc)-1, 0
            self.nibble = ""
            self.visible_caret()

    def copy(self):
        if not self.ready():
            return False
        lo, hi = self.selection()
        if hi == lo:
            hi = min(len(self.doc), lo+1)
        if hi == lo:
            return False
        try:
            if hi-lo > MAX_READ:
                raise ValueError("Clipboard limit is 16 MiB. Use Export selection for larger ranges.")
            data = self.doc.read(lo, hi-lo)
            # Always copy hex: lossless even for arbitrary binary selections.
            self.root.clipboard_clear()
            self.root.clipboard_append(data.hex(" ").upper())
            self.hint.set(f"Copied {len(data):,} bytes as hex")
            return True
        except Exception as e:
            self.show_error(e)
            return False

    def cut(self):
        if not self.ready() or self.doc.readonly:
            return
        if self.copy():
            self.delete()

    def paste(self):
        if not self.ready():
            return
        try:
            value = self.root.clipboard_get()
            data = parse_hex(value) if self.column == "hex" else value.encode("utf-8")
            if len(data) > MAX_EDIT:
                raise ValueError("Paste exceeds 16 MiB")
            if data:
                self.edit(data)
        except Exception as e:
            self.show_error(e)

    def undo(self):
        if self.ready() and self.doc.undo():
            self.anchor = None
            self.nibble = ""
            self.bookmarks.clear()
            self.refresh()

    def redo(self):
        if self.ready() and self.doc.redo():
            self.anchor = None
            self.nibble = ""
            self.bookmarks.clear()
            self.refresh()

    def toggle_insert(self):
        if self.ready():
            self.insert = not self.insert
            self.nibble = ""
            self.refresh()

    def goto(self):
        if not self.ready():
            return
        value = simpledialog.askstring("Go to offset", "Hexadecimal byte offset (0x optional):", parent=self.root)
        if value is not None:
            try:
                offset = int(value, 16)
                if not 0 <= offset <= len(self.doc):
                    raise ValueError("Offset is outside the document")
                self.move(offset)
            except Exception as e:
                self.show_error(e)

    def highlight_match(self, pos, size):
        self.caret = pos
        self.anchor = pos + size - 1
        self.nibble = ""
        self.visible_caret()

    def find_dialog(self, text_mode=False):
        if not self.ready():
            return
        value = simpledialog.askstring("Find", "Text (UTF-8):" if text_mode else "Hex bytes, e.g. DE AD BE EF:",
                                      parent=self.root)
        if value is not None:
            try:
                self.pattern = value.encode("utf-8") if text_mode else parse_hex(value)
                if not self.pattern:
                    raise ValueError("Empty search pattern")
                self.search(self.caret, False)
            except Exception as e:
                self.show_error(e)

    def find_next(self, backwards=False):
        if not self.ready():
            return
        if not self.pattern:
            self.find_dialog(False)
        else:
            self.search(self.caret + (-1 if backwards else 1), backwards)

    def search(self, start, backwards):
        pattern = self.pattern
        def result(pos):
            if pos < 0:
                self.hint.set("No match in this direction")
            else:
                self.highlight_match(pos, len(pattern))
                self.hint.set(f"Match at 0x{pos:X}")
        self.task("Searching", lambda: self.doc.find(pattern, start, backwards, self.cancel.is_set), result)

    def replace_next(self):
        if not self.ready() or self.doc.readonly:
            return
        find = simpledialog.askstring("Replace next", "Find hex bytes:", parent=self.root)
        if find is None:
            return
        replacement = simpledialog.askstring("Replace next", "Replacement hex (empty deletes match):", parent=self.root)
        if replacement is None:
            return
        try:
            pattern = parse_hex(find)
            data = parse_hex(replacement) if replacement.strip() else b""
        except Exception as e:
            self.show_error(e)
            return
        def result(pos):
            if pos < 0:
                self.hint.set("No match")
                return
            self.highlight_match(pos, len(pattern))
            if messagebox.askyesno("Replace match?", f"Replace {len(pattern)} bytes at 0x{pos:X} with {len(data)} bytes?",
                                   parent=self.root):
                self.edit(data)
        self.task("Searching", lambda: self.doc.find(pattern, self.caret, False, self.cancel.is_set), result)

    def report(self, title, values):
        text = "\n".join(f"{key}: {value}" for key, value in values.items())
        dialog = tk.Toplevel(self.root)
        dialog.title(title)
        dialog.configure(bg=PANEL)
        dialog.transient(self.root)
        box = tk.Text(dialog, height=max(6, len(values)+1), width=78, bg=BG, fg=FG,
                      font=self.f, relief="flat", padx=12, pady=12)
        box.pack(fill="both", expand=True, padx=8, pady=8)
        box.insert("1.0", text)
        box.configure(state="disabled")
        def copy_result():
            dialog.clipboard_clear()
            dialog.clipboard_append(text)
        ttk.Button(dialog, text="Copy results", command=copy_result).pack(pady=(0, 8))

    def checksums(self):
        if not self.ready():
            return
        lo, hi = self.selection()
        if hi == lo:
            lo, hi = 0, len(self.doc)
        self.task("Calculating checksums and entropy",
                  lambda: analyze(self.doc, lo, hi-lo, self.cancel.is_set),
                  lambda result: self.report("Analysis", result))

    def compare_file(self):
        if not self.ready():
            return
        value = filedialog.askopenfilename(parent=self.root)
        if not value:
            return
        def work():
            return compare(self.doc, Document.open(value, True), self.cancel.is_set)
        def result(values):
            first = values["first_difference"]
            if first is not None:
                self.move(first)
                values["first_difference"] = f"0x{first:X}"
            self.report("Binary comparison (aligned offsets)", values)
        self.task("Comparing", work, result)

    def toggle_bookmark(self):
        if not self.ready():
            return
        if self.caret in self.bookmarks:
            self.bookmarks.remove(self.caret)
        else:
            self.bookmarks.add(self.caret)
        self.hint.set(f"{len(self.bookmarks)} session bookmarks")
        self.refresh()

    def goto_bookmark(self):
        if not self.ready() or not self.bookmarks:
            return
        offsets = sorted(self.bookmarks)
        self.move(next((n for n in offsets if n > self.caret), offsets[0]))

    def set_bpr(self, n):
        if self.ready():
            self.bpr = n
            self.visible_caret()

    def zoom(self, delta):
        if self.ready():
            self.f.configure(size=max(9, min(18, int(self.f.cget("size")) + delta)))
            self.visible_caret()

    def about(self):
        messagebox.showinfo("HexLab", f"HexLab {__version__}\nIndependent binary editor for Windows.\n"
                            "Release candidate. No network access or raw-device editing.\n"
                            "Always keep backups of important files.", parent=self.root)


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    root = tk.Tk()
    if argv == ["--smoke-test"]:
        root.withdraw()
        app = HexLab(root)
        app.doc.splice(0, 0, b"\xDE\xAD\xBE\xEF")
        app.refresh()
        root.update_idletasks()
        assert app.doc.read(0, 4) == b"\xDE\xAD\xBE\xEF"
        root.destroy()
        return 0
    app = HexLab(root)
    if len(argv) == 1 and not argv[0].startswith("-"):
        try:
            app.set_document(Document.open(argv[0]))
        except Exception as exc:
            app.show_error(exc)
    root.mainloop()
    return 0
