"""Windows-only transport for the original, observed read-status protocol.

No arbitrary report writes, profile changes, firmware operations, or automatic
device discovery connections. Only an explicitly selected supported interface.
"""
from __future__ import annotations
import ctypes as c
from ctypes import wintypes as w
import os
import time

from .registers import SnapshotAssembler, STATUS_REQUEST

MATCH = "vid_1ea7&pid_0066&mi_01&col01"
INVALID = c.c_void_p(-1).value
ERROR_NO_MORE_ITEMS = 259
ERROR_IO_PENDING = 997
ERROR_INSUFFICIENT_BUFFER = 122
WAIT_TIMEOUT = 258
WAIT_OBJECT_0 = 0
ULONG_PTR = c.c_size_t


class GUID(c.Structure):
    _fields_ = [("Data1", w.DWORD), ("Data2", w.WORD), ("Data3", w.WORD),
                ("Data4", c.c_ubyte * 8)]


class InterfaceData(c.Structure):
    _fields_ = [("cbSize", w.DWORD), ("InterfaceClassGuid", GUID),
                ("Flags", w.DWORD), ("Reserved", ULONG_PTR)]


class Overlapped(c.Structure):
    _fields_ = [("Internal", ULONG_PTR), ("InternalHigh", ULONG_PTR),
                ("Offset", w.DWORD), ("OffsetHigh", w.DWORD), ("hEvent", w.HANDLE)]


def _library(name):
    if os.name != "nt":
        raise OSError("Live HID reading is available on Windows only")
    return c.WinDLL(name, use_last_error=True)


def _declare(lib, name, result, *args):
    f = getattr(lib, name)
    f.restype, f.argtypes = result, list(args)
    return f


def enumerate_receivers() -> list[str]:
    setup, hid = _library("setupapi"), _library("hid")
    get_guid = _declare(hid, "HidD_GetHidGuid", None, c.POINTER(GUID))
    get_devs = _declare(setup, "SetupDiGetClassDevsW", w.HANDLE,
                        c.POINTER(GUID), w.LPCWSTR, w.HWND, w.DWORD)
    enum = _declare(setup, "SetupDiEnumDeviceInterfaces", w.BOOL,
                    w.HANDLE, c.c_void_p, c.POINTER(GUID), w.DWORD, c.POINTER(InterfaceData))
    detail = _declare(setup, "SetupDiGetDeviceInterfaceDetailW", w.BOOL,
                      w.HANDLE, c.POINTER(InterfaceData), c.c_void_p, w.DWORD,
                      c.POINTER(w.DWORD), c.c_void_p)
    destroy = _declare(setup, "SetupDiDestroyDeviceInfoList", w.BOOL, w.HANDLE)
    guid = GUID()
    get_guid(c.byref(guid))
    devs = get_devs(c.byref(guid), None, None, 0x12)
    if devs == INVALID:
        raise c.WinError(c.get_last_error())
    paths = []
    try:
        for i in range(10000):
            data = InterfaceData()
            data.cbSize = c.sizeof(data)
            if not enum(devs, None, c.byref(guid), i, c.byref(data)):
                error = c.get_last_error()
                if error == ERROR_NO_MORE_ITEMS:
                    break
                raise c.WinError(error)
            needed = w.DWORD()
            detail(devs, c.byref(data), None, 0, c.byref(needed), None)
            if c.get_last_error() != ERROR_INSUFFICIENT_BUFFER or not 8 <= needed.value <= 65536:
                continue
            buf = c.create_string_buffer(needed.value)
            c.cast(buf, c.POINTER(w.DWORD))[0] = 8 if c.sizeof(c.c_void_p) == 8 else 6
            if detail(devs, c.byref(data), buf, needed.value, None, None):
                path = c.wstring_at(c.addressof(buf)+4)
                if MATCH in path.lower():
                    paths.append(path)
    finally:
        destroy(devs)
    return paths


class Receiver:
    def __init__(self, path: str):
        if path not in enumerate_receivers():
            raise ValueError("Select a currently connected supported receiver")
        k = _library("kernel32")
        self.close_handle = _declare(k, "CloseHandle", w.BOOL, w.HANDLE)
        self.create_event = _declare(k, "CreateEventW", w.HANDLE,
                                     c.c_void_p, w.BOOL, w.BOOL, w.LPCWSTR)
        self.wait = _declare(k, "WaitForSingleObject", w.DWORD, w.HANDLE, w.DWORD)
        self.cancel_io = _declare(k, "CancelIoEx", w.BOOL, w.HANDLE, c.POINTER(Overlapped))
        self.result = _declare(k, "GetOverlappedResult", w.BOOL, w.HANDLE,
                               c.POINTER(Overlapped), c.POINTER(w.DWORD), w.BOOL)
        args = (w.HANDLE, c.c_void_p, w.DWORD, c.POINTER(w.DWORD), c.POINTER(Overlapped))
        self.read_file = _declare(k, "ReadFile", w.BOOL, *args)
        self.write_file = _declare(k, "WriteFile", w.BOOL, *args)
        create = _declare(k, "CreateFileW", w.HANDLE, w.LPCWSTR, w.DWORD, w.DWORD,
                          c.c_void_p, w.DWORD, w.DWORD, w.HANDLE)
        self.handle = create(path, 0xC0000000, 3, None, 3, 0x40000000, None)
        if self.handle == INVALID:
            self.handle = None
            raise OSError("Receiver could not be opened. Close other receiver tools and retry.")

    def close(self):
        if self.handle is not None:
            self.close_handle(self.handle)
            self.handle = None

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()

    def _transfer(self, function, buf, timeout_ms):
        event = self.create_event(None, True, False, None)
        if not event:
            raise c.WinError(c.get_last_error())
        ov = Overlapped()
        ov.hEvent = event
        count = w.DWORD()
        try:
            done = function(self.handle, buf, len(buf), c.byref(count), c.byref(ov))
            if not done:
                err = c.get_last_error()
                if err != ERROR_IO_PENDING:
                    raise c.WinError(err)
                state = self.wait(event, timeout_ms)
                if state != WAIT_OBJECT_0:
                    # Wait for cancellation completion before releasing memory used by the driver.
                    self.cancel_io(self.handle, c.byref(ov))
                    self.result(self.handle, c.byref(ov), c.byref(count), True)
                    if state == WAIT_TIMEOUT:
                        return None
                    raise OSError("HID wait failed")
                if not self.result(self.handle, c.byref(ov), c.byref(count), False):
                    raise c.WinError(c.get_last_error())
            return count.value
        finally:
            self.close_handle(event)

    def read(self, timeout_ms=100) -> bytes | None:
        buf = c.create_string_buffer(8)
        n = self._transfer(self.read_file, buf, timeout_ms)
        return None if n is None else buf.raw[:n]

    def snapshot(self, stopped, on_event=lambda _r: None):
        # Drain a bounded number of stale reports before sending a fresh request.
        for _ in range(128):
            if stopped():
                raise InterruptedError("Disconnected")
            report = self.read(10)
            if report is None:
                break
            if report[:4] == b"\xb5\x20\x00\x43":
                on_event(report)
        else:
            raise OSError("Receiver busy; no clean response window")
        buf = c.create_string_buffer(STATUS_REQUEST, len(STATUS_REQUEST))
        if self._transfer(self.write_file, buf, 500) != len(STATUS_REQUEST):
            raise OSError("Read-status request failed or timed out")
        assembler = SnapshotAssembler()
        deadline = time.monotonic() + 2.5
        while time.monotonic() < deadline and not stopped():
            report = self.read(100)
            if report is None:
                continue
            if report[:4] == b"\xb5\x20\x00\x43":
                on_event(report)
            data = assembler.feed(report)
            if data is not None:
                return data
        raise TimeoutError(f"Incomplete response: {len(assembler.blocks)} / 64 blocks")
