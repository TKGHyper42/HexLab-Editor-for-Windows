"""The original HexLab register-grid workflow, hardened for offline use."""
from __future__ import annotations
import os
from pathlib import Path
import queue
import threading
import time
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

from . import __version__
from .registers import RegisterWorkspace
from .core import Document, checked_path, file_stamp

BG, TEXT, GOLD = "#151515", "#ededed", "#e6bd78"
TAGS = (("edited","#d688ea"), ("diff","#ff8c78"), ("changed","#f2cb69"), ("known","#78d8a4"))


class RegisterLab:
    def __init__(self, root):
        self.root = root
        self.model = RegisterWorkspace()
        self.stop = threading.Event()
        self.requests = queue.Queue(maxsize=1)
        self.events = queue.Queue(maxsize=256)
        self.worker = None
        self.ready = self.busy = False
        self.closing = False
        self.paths = []
        root.title(f"HexLab {__version__} | Register Lab")
        root.geometry("1040x700")
        root.minsize(780, 610)
        root.configure(bg=BG)
        style = ttk.Style(root)
        style.theme_use("clam")
        style.configure(".", background=BG, foreground=TEXT, fieldbackground="#282828",
                        troughcolor="#101010")
        style.configure("TButton", background="#54212c", foreground="#ffffff", padding=5)
        style.map("TButton", background=[("active","#713443")])
        style.configure("TCombobox", fieldbackground="#282828", foreground=TEXT)
        style.map("TCombobox", fieldbackground=[("readonly","#282828")], foreground=[("readonly",TEXT)])
        f = ttk.Frame(root, padding=14)
        f.pack(fill="both", expand=True)
        header = ttk.Frame(f)
        header.pack(fill="x")
        ttk.Label(header, text="HEXLAB  /  REGISTER LAB", font=("Segoe UI",20,"bold"),
                  foreground=GOLD).pack(side="left")
        ttk.Button(header, text="File editor", command=self.open_editor).pack(side="right")
        ttk.Label(f, text="256-byte snapshots | Local edits only | No hardware register writes").pack(anchor="w", pady=(2,8))
        self.metrics = tk.StringVar(value="Battery — | DPI —")
        ttk.Label(f, textvariable=self.metrics, font=("Segoe UI",14,"bold"), foreground=GOLD).pack(anchor="w")
        self.status = tk.StringVar(value="Offline. Import a snapshot or select a supported receiver.")
        ttk.Label(f, textvariable=self.status, wraplength=900).pack(anchor="w", pady=4)
        connection = ttk.Frame(f)
        connection.pack(fill="x", pady=4)
        self.devices = ttk.Combobox(connection, state="readonly", width=29)
        self.devices.pack(side="left")
        self.scan_button = ttk.Button(connection, text="Find receivers", command=self.scan)
        self.scan_button.pack(side="left", padx=2)
        self.connect_button = ttk.Button(connection, text="Connect", command=self.connect)
        self.connect_button.pack(side="left", padx=2)
        ttk.Button(connection, text="Import .bin", command=self.import_file).pack(side="left", padx=2)
        if os.name != "nt":
            self.scan_button.configure(state="disabled")
            self.connect_button.configure(state="disabled")

        bar = ttk.Frame(f)
        bar.pack(fill="x", pady=4)
        for title, func in (
                ("Read registers", self.query), ("Read DPI", self.query),
                ("Read battery", self.query), ("Set baseline", self.baseline),
                ("Clear baseline", self.clear_baseline)):
            ttk.Button(bar, text=title, command=func).pack(side="left", padx=2)
        self.live = tk.BooleanVar(value=False)
        self.interval = tk.StringVar(value="2")
        ttk.Checkbutton(bar, text="Live", variable=self.live, command=self.query_if_live).pack(side="left", padx=4)
        ttk.Entry(bar, textvariable=self.interval, width=4).pack(side="left")
        ttk.Label(bar, text="s").pack(side="left")
        area = ttk.Frame(f)
        area.pack(fill="both", expand=True, pady=6)
        self.grid = tk.Text(area, height=18, width=78, bg="#101010", fg=TEXT,
                            font=("Consolas",13), wrap="none", padx=8, pady=8,
                            highlightthickness=0)
        ys = ttk.Scrollbar(area, orient="vertical", command=self.grid.yview)
        xs = ttk.Scrollbar(area, orient="horizontal", command=self.grid.xview)
        self.grid.configure(yscrollcommand=ys.set, xscrollcommand=xs.set)
        ys.pack(side="right", fill="y")
        xs.pack(side="bottom", fill="x")
        self.grid.pack(fill="both", expand=True)
        for tag, color in TAGS:
            self.grid.tag_config(tag, foreground=color)
        self.grid.bind("<Button-1>", self.select_byte)
        ttk.Label(f, text="Green: known fields | Yellow: changed | Coral: baseline diff | Purple: local edit").pack(anchor="w")
        editbar = ttk.Frame(f)
        editbar.pack(fill="x", pady=8)
        self.addr, self.byte = tk.StringVar(value="5D"), tk.StringVar(value="00")
        for title, var in (("Address HEX",self.addr), ("Byte HEX",self.byte)):
            ttk.Label(editbar, text=title).pack(side="left")
            ttk.Entry(editbar, textvariable=var, width=6).pack(side="left", padx=3)
        for title, func in (("Edit local byte",self.edit), ("Undo local edits",self.reset),
                            ("Export actual .bin",lambda:self.save(False)),
                            ("Export edited .bin",lambda:self.save(True))):
            ttk.Button(editbar, text=title, command=func).pack(side="left", padx=2)
        self.event_text = tk.StringVar(value="DPI event: waiting")
        ttk.Label(f, textvariable=self.event_text).pack(anchor="w")
        ttk.Label(f, text="Live read is experimental and limited to the observed 1EA7:0066 interface.").pack(anchor="w")
        self.render()
        root.protocol("WM_DELETE_WINDOW", self.close)
        self.pump_id = root.after(80, self.pump)
        self.tick_id = root.after(2000, self.tick)

    def error(self, exc):
        messagebox.showerror("HexLab", str(exc), parent=self.root)

    def scan(self):
        if self.worker is not None:
            return
        try:
            from .hid_windows import enumerate_receivers
            self.paths = enumerate_receivers()
            self.devices.configure(values=[f"Supported receiver {i+1}" for i in range(len(self.paths))])
            self.devices.set("")
            if self.paths:
                self.devices.current(0)
            self.status.set(f"{len(self.paths)} supported receiver(s) found. Select and connect explicitly.")
        except Exception as exc:
            self.error(exc)

    def connect(self):
        if self.worker is not None:
            self.disconnect()
            return
        index = self.devices.current()
        if not 0 <= index < len(self.paths):
            self.status.set("Find and select a supported receiver first.")
            return
        if self.model.staged and not messagebox.askyesno("Local edits",
                "Connecting replaces the offline workspace on the next successful read. Discard staged edits?",
                parent=self.root):
            return
        self.model.staged.clear()
        self.render()
        self.stop.clear()
        self.requests = queue.Queue(maxsize=1)
        self.ready = False
        path = self.paths[index]
        self.status.set("Opening selected receiver…")
        self.scan_button.configure(state="disabled")
        self.connect_button.configure(text="Disconnect")
        self.devices.configure(state="disabled")
        self.worker = threading.Thread(target=self.run_receiver, args=(path,), daemon=True,
                                       name="hexlab-receiver")
        self.worker.start()

    def emit(self, kind, value):
        if kind == "event":
            try:
                self.events.put_nowait((kind,value))
            except queue.Full:
                pass
        else:
            # Critical results cannot be lost behind a burst of passive reports.
            while not self.stop.is_set():
                try:
                    self.events.put((kind,value), timeout=.1)
                    break
                except queue.Full:
                    continue

    def run_receiver(self, path):
        try:
            from .hid_windows import Receiver
            with Receiver(path) as device:
                self.emit("ready", "Connected. Only the fixed observed read-status query is enabled.")
                while not self.stop.is_set():
                    try:
                        self.requests.get_nowait()
                    except queue.Empty:
                        report = device.read(100)
                        if report and report[:4] == b"\xb5\x20\x00\x43":
                            self.emit("event", report.hex(" ").upper())
                        continue
                    try:
                        result = device.snapshot(self.stop.is_set,
                            lambda report:self.emit("event",report.hex(" ").upper()))
                        self.emit("data", result)
                    except (TimeoutError, ValueError) as exc:
                        self.emit("query_error", str(exc))
        except Exception as exc:
            self.emit("error", f"Receiver unavailable ({type(exc).__name__}). Reconnect and retry.")
        finally:
            self.stop.set()

    def disconnect(self):
        self.live.set(False)
        self.stop.set()
        self.ready = self.busy = False
        self.status.set("Disconnecting…")

    def query(self):
        if not self.ready:
            self.status.set("Connect a supported receiver first, or import a snapshot.")
            return
        if self.busy:
            return
        try:
            self.requests.put_nowait(True)
            self.busy = True
            self.status.set("Reading 256-byte snapshot…")
        except queue.Full:
            pass

    def query_if_live(self):
        if self.live.get():
            self.query()

    def tick(self):
        if self.live.get() and self.ready:
            self.query()
        try:
            ms = max(1000, min(30000, int(float(self.interval.get())*1000)))
        except (ValueError, OverflowError):
            ms = 2000
        self.tick_id = self.root.after(ms,self.tick)

    def pump(self):
        for _ in range(64):
            try:
                typ, value = self.events.get_nowait()
            except queue.Empty:
                break
            if typ == "ready" and not self.stop.is_set():
                self.ready = True
                self.status.set(value)
            elif typ == "data" and not self.stop.is_set():
                self.model.load(value, reset=False)
                self.busy = False
                self.render()
                self.status.set("Last read " + time.strftime("%H:%M:%S") + " | 64/64 reports | 256 bytes")
            elif typ == "event":
                self.event_text.set("DPI event: " + value)
            elif typ in ("query_error","error"):
                self.busy = False
                self.status.set(value)
        if self.worker is not None and not self.worker.is_alive():
            self.worker = None
            self.ready = self.busy = False
            self.live.set(False)
            self.scan_button.configure(state="normal")
            self.connect_button.configure(text="Connect")
            self.devices.configure(state="readonly")
            if self.status.get().startswith("Disconnecting"):
                self.status.set("Disconnected. Snapshot retained.")
        if self.closing and self.worker is None:
            self.root.after_cancel(self.tick_id)
            self.root.destroy()
            return
        self.pump_id = self.root.after(80,self.pump)

    def render(self):
        self.grid.configure(state="normal")
        self.grid.delete("1.0","end")
        self.grid.insert("end","ADDR  "+" ".join(f"{i:02X}" for i in range(16))+"   ASCII\n")
        if self.model.current is not None:
            for a in range(0,256,16):
                self.grid.insert("end",f"{a:04X}  ")
                for j in range(a,a+16):
                    self.grid.insert("end",f"{self.model.value(j):02X}",self.model.tag(j))
                    self.grid.insert("end"," ")
                self.grid.insert("end","  "+"".join(chr(self.model.value(j)) if 32<=self.model.value(j)<=126 else "."
                                    for j in range(a,a+16))+"\n")
        self.grid.configure(state="disabled")
        battery, dpi = self.model.metrics()
        self.metrics.set(f"Battery: {battery} | DPI profile: {dpi} | Snapshots: {self.model.snapshots}")

    def baseline(self):
        try:
            self.model.set_baseline()
            self.render()
            self.status.set("Baseline captured.")
        except ValueError as exc:
            self.error(exc)

    def clear_baseline(self):
        self.model.clear_baseline()
        self.render()

    def edit(self):
        try:
            self.model.edit(int(self.addr.get(),16),int(self.byte.get(),16))
            self.render()
            self.status.set("Local edit only. No hardware write.")
        except ValueError as exc:
            self.error(exc)

    def reset(self):
        self.model.staged.clear()
        self.render()
        self.status.set("Local edits discarded.")

    def select_byte(self, event):
        if self.model.current is None:
            return
        line, col = map(int,self.grid.index(f"@{event.x},{event.y}").split("."))
        if 2<=line<=17 and 6<=col<54:
            address=(line-2)*16+(col-6)//3
            self.addr.set(f"{address:02X}")
            self.byte.set(f"{self.model.value(address):02X}")

    def import_file(self):
        if self.worker is not None:
            self.status.set("Disconnect before replacing the workspace.")
            return
        if self.model.staged and not messagebox.askyesno("Local edits","Discard staged edits?",parent=self.root):
            return
        path = filedialog.askopenfilename(parent=self.root,filetypes=[("Binary files","*.bin"),("All files","*")])
        if path:
            try:
                doc = Document.open(path, True)
                if len(doc) != 256:
                    raise ValueError("Choose a 256-byte binary snapshot.")
                self.model.load(doc.read(0,256),reset=True)
                self.render()
                self.status.set("Imported snapshot. Offline workspace.")
            except Exception as exc:
                self.error(exc)

    def save(self, edited):
        try:
            data = self.model.export(edited)
            value = filedialog.asksaveasfilename(parent=self.root,defaultextension=".bin",
                                                 filetypes=[("Binary dump","*.bin")])
            if not value:
                return
            path = checked_path(value)
            if file_stamp(path) is not None:
                raise FileExistsError("Choose a new filename. Snapshot exports never overwrite.")
            doc = Document()
            doc.splice(0,0,data)
            doc.save(path,None)
            self.status.set(f"Exported {len(data)} bytes.")
        except Exception as exc:
            self.error(exc)

    def open_editor(self):
        from .app import HexLab
        HexLab(tk.Toplevel(self.root))

    def close(self):
        if self.closing:
            return
        if self.model.staged and not messagebox.askyesno("Local edits",
                "Close and discard unsaved staged changes?",parent=self.root):
            return
        # Let file-editor child windows handle their own unsaved-change prompts.
        children = [w for w in self.root.winfo_children() if isinstance(w,tk.Toplevel)]
        if children:
            self.status.set("Close the file editor windows before exiting.")
            return
        self.closing = True
        self.disconnect()
        if self.worker is None:
            self.root.after_cancel(self.pump_id)
            self.root.after_cancel(self.tick_id)
            self.root.destroy()
