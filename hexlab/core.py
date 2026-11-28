"""File-backed binary editor. All offsets and lengths are Python integers."""
from __future__ import annotations

from bisect import bisect_right
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Iterator
import collections
import hashlib
import math
import os
import re
import stat
import struct
import tempfile
import uuid
import zlib

CHUNK = 1024 * 1024
MAX_READ = 16 * CHUNK
MAX_EDIT = 16 * CHUNK
MAX_ADDED = 128 * CHUNK
MAX_PIECES = 100_000
MAX_SIZE = (1 << 63) - 1
HISTORY = 128


class ConflictError(OSError):
    """A file changed after opening or after overwrite confirmation."""


class CancelledError(Exception):
    pass


def check_cancel(cancel: Callable[[], bool] | None) -> None:
    if cancel is not None and cancel():
        raise CancelledError("Operation cancelled")


def checked_path(path: str | Path) -> Path:
    p = Path(os.path.abspath(os.fspath(path)))
    if os.name == "nt":
        s = str(p)
        # No raw disks, NT namespaces, UNC paths, named pipes or NTFS streams.
        if s.startswith("\\\\") or ":" in s[2:]:
            raise ValueError("Only ordinary files on local drives are supported")
        for part in p.parts[1:]:
            stem = part.split(".")[0].rstrip(" ").upper()
            if (stem in {"CON", "PRN", "AUX", "NUL", "CONIN$", "CONOUT$"}
                or re.fullmatch(r"(COM|LPT)[1-9¹²³]", stem)
                or part.endswith((" ", "."))):
                raise ValueError("Reserved Windows path")
    return p


def fingerprint(st: os.stat_result) -> tuple[int, ...]:
    return st.st_dev, st.st_ino, st.st_size, st.st_mtime_ns, st.st_ctime_ns


if os.name == "nt":
    import ctypes
    from ctypes import wintypes
    import msvcrt

    class _FileInformation(ctypes.Structure):
        _fields_ = [
            ("attributes", wintypes.DWORD),
            ("creation", wintypes.FILETIME),
            ("access", wintypes.FILETIME),
            ("write", wintypes.FILETIME),
            ("volume", wintypes.DWORD),
            ("size_high", wintypes.DWORD),
            ("size_low", wintypes.DWORD),
            ("links", wintypes.DWORD),
            ("index_high", wintypes.DWORD),
            ("index_low", wintypes.DWORD),
        ]

    _kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    _get_file_information = _kernel.GetFileInformationByHandle
    _get_file_information.argtypes = [wintypes.HANDLE, ctypes.POINTER(_FileInformation)]
    _get_file_information.restype = wintypes.BOOL
    _get_file_type = _kernel.GetFileType
    _get_file_type.argtypes = [wintypes.HANDLE]
    _get_file_type.restype = wintypes.DWORD


def handle_stamp(file) -> tuple[int, ...]:
    """Use the same metadata source for path and open-handle checks.

    On Windows, Python's stat and fstat can report different file identities
    and timestamps for the same unchanged file. Native handle information
    avoids this false conflict without discarding the file identity.
    """
    if os.name != "nt":
        return fingerprint(os.fstat(file.fileno()))
    handle = msvcrt.get_osfhandle(file.fileno())
    info = _FileInformation()
    if not _get_file_information(handle, ctypes.byref(info)):
        raise ctypes.WinError(ctypes.get_last_error())
    if _get_file_type(handle) != 1 or info.attributes & (0x10 | 0x400):
        raise ValueError("Only ordinary files are supported")
    return (
        int(info.volume),
        (int(info.index_high) << 32) | int(info.index_low),
        (int(info.size_high) << 32) | int(info.size_low),
        (int(info.write.dwHighDateTime) << 32) | int(info.write.dwLowDateTime),
        (int(info.creation.dwHighDateTime) << 32) | int(info.creation.dwLowDateTime),
    )


def file_stamp(path: Path) -> tuple[int, ...] | None:
    try:
        st = path.lstat()
    except FileNotFoundError:
        return None
    if not stat.S_ISREG(st.st_mode) or getattr(st, "st_file_attributes", 0) & 0x400:
        raise ValueError("Only ordinary files are supported; links and reparse points are rejected")
    if os.name == "nt":
        with path.open("rb") as file:
            return handle_stamp(file)
    return fingerprint(st)


@dataclass(frozen=True, eq=False)
class FileSource:
    path: Path
    stamp: tuple[int, ...]

    @classmethod
    def open(cls, path: str | Path) -> FileSource:
        p = checked_path(path)
        stamp = file_stamp(p)
        if stamp is None:
            raise FileNotFoundError(p)
        if stamp[2] > MAX_SIZE:
            raise ValueError("File exceeds the supported signed 64-bit length")
        # Verify that the selected object is readable and unchanged.
        with p.open("rb") as f:
            if handle_stamp(f) != stamp:
                raise ConflictError(f"File changed: {p}")
        return cls(p, stamp)

    def validate(self) -> None:
        if file_stamp(self.path) != self.stamp:
            raise ConflictError(f"File changed externally: {self.path}")

    def read(self, offset: int, size: int) -> bytes:
        self.validate()
        with self.path.open("rb") as f:
            if handle_stamp(f) != self.stamp:
                raise ConflictError(f"File changed: {self.path}")
            f.seek(offset)
            data = f.read(size)
            if handle_stamp(f) != self.stamp:
                raise ConflictError(f"File changed while reading: {self.path}")
        if len(data) != size:
            raise ConflictError("Unexpected end of source file")
        return data


@dataclass(frozen=True)
class Piece:
    source: bytes | FileSource
    start: int
    length: int


def coalesce(pieces: list[Piece]) -> tuple[Piece, ...]:
    out: list[Piece] = []
    for p in pieces:
        if not p.length:
            continue
        if out and out[-1].source is p.source and out[-1].start + out[-1].length == p.start:
            prev = out[-1]
            out[-1] = Piece(prev.source, prev.start, prev.length + p.length)
        else:
            out.append(p)
    return tuple(out)


class Document:
    def __init__(self, source: FileSource | None = None, readonly: bool = False):
        self.source = source
        self.readonly = readonly
        self.pieces: tuple[Piece, ...] = (
            (Piece(source, 0, source.stamp[2]),) if source and source.stamp[2] else ()
        )
        self.saved = self.pieces
        self._undo: list[tuple[Piece, ...]] = []
        self._redo: list[tuple[Piece, ...]] = []
        self._reindex()

    @classmethod
    def open(cls, path: str | Path, readonly: bool = False) -> Document:
        return cls(FileSource.open(path), readonly)

    @property
    def path(self) -> Path | None:
        return self.source.path if self.source else None

    @property
    def dirty(self) -> bool:
        return self.pieces is not self.saved

    def __len__(self) -> int:
        return self.ends[-1] if self.ends else 0

    def _reindex(self) -> None:
        total = 0
        self.ends: list[int] = []
        for p in self.pieces:
            total += p.length
            self.ends.append(total)

    def _range(self, offset: int, size: int) -> None:
        if offset < 0 or size < 0 or offset > len(self) or size > len(self) - offset:
            raise ValueError("Range outside document")

    def _slice(self, start: int, stop: int) -> list[Piece]:
        if start == stop:
            return []
        result = []
        i = bisect_right(self.ends, start)
        pos = start
        while pos < stop:
            piece = self.pieces[i]
            base = self.ends[i] - piece.length
            count = min(stop, self.ends[i]) - pos
            result.append(Piece(piece.source, piece.start + pos - base, count))
            pos += count
            i += 1
        return result

    def read(self, offset: int, size: int) -> bytes:
        self._range(offset, size)
        self.validate()
        if size > MAX_READ:
            raise ValueError("Use iter_chunks for reads larger than 16 MiB")
        parts = []
        for p in self._slice(offset, offset + size):
            if isinstance(p.source, FileSource):
                parts.append(p.source.read(p.start, p.length))
            else:
                parts.append(p.source[p.start:p.start + p.length])
        return b"".join(parts)

    def iter_chunks(self, offset: int = 0, size: int | None = None,
                    cancel: Callable[[], bool] | None = None) -> Iterator[bytes]:
        size = len(self) - offset if size is None else size
        self._range(offset, size)
        while size:
            check_cancel(cancel)
            n = min(CHUNK, size)
            yield self.read(offset, n)
            offset += n
            size -= n
        check_cancel(cancel)

    def validate(self) -> None:
        if self.source:
            self.source.validate()

    def splice(self, offset: int, remove: int, data: bytes) -> None:
        if self.readonly:
            raise PermissionError("Document is read-only")
        self._range(offset, remove)
        self.validate()
        if not isinstance(data, bytes):
            raise TypeError("Inserted data must be bytes")
        if len(data) > MAX_EDIT or len(self) - remove + len(data) > MAX_SIZE:
            raise ValueError("Edit exceeds size limit")
        if not remove and not data:
            return
        new = coalesce(self._slice(0, offset)
                       + ([Piece(data, 0, len(data))] if data else [])
                       + self._slice(offset + remove, len(self)))
        if len(new) > MAX_PIECES:
            raise ValueError("Too many fragments; save and reopen first")
        # Keep undo bounded by both state count and unique added buffers.
        history = (self._undo + [self.pieces])[-HISTORY:]
        buffers: dict[int, int] = {}
        for state in [new, self.saved, *history]:
            for piece in state:
                if isinstance(piece.source, bytes):
                    buffers[id(piece.source)] = len(piece.source)
        # Bound metadata as well as byte buffers: highly fragmented history
        # can otherwise retain millions of piece references.
        while history and sum(len(state) for state in history) + len(new) > 500_000:
            history.pop(0)
        if sum(buffers.values()) > MAX_ADDED:
            raise ValueError("Edit memory budget reached; save and reopen first")
        self._undo = history
        self._redo.clear()
        self.pieces = new
        self._reindex()

    def undo(self) -> bool:
        if self.readonly or not self._undo:
            return False
        self._redo.append(self.pieces)
        self.pieces = self._undo.pop()
        self._reindex()
        return True

    def redo(self) -> bool:
        if self.readonly or not self._redo:
            return False
        self._undo.append(self.pieces)
        self.pieces = self._redo.pop()
        self._reindex()
        return True

    def find(self, pattern: bytes, start: int = 0, backwards: bool = False,
             cancel: Callable[[], bool] | None = None) -> int:
        if not pattern or len(pattern) > CHUNK:
            raise ValueError("Search pattern must contain 1 byte to 1 MiB")
        self.validate()
        last = len(self) - len(pattern)
        if last < 0:
            return -1
        if backwards:
            hi = min(start, last) + 1
            while hi > 0:
                check_cancel(cancel)
                lo = max(0, hi - CHUNK)
                data = self.read(lo, hi - lo + len(pattern) - 1)
                i = data.rfind(pattern)
                if i >= 0:
                    self.validate()
                    return lo + i
                hi = lo
        else:
            lo = max(0, start)
            while lo <= last:
                check_cancel(cancel)
                hi = min(last + 1, lo + CHUNK)
                data = self.read(lo, hi - lo + len(pattern) - 1)
                i = data.find(pattern)
                if i >= 0:
                    self.validate()
                    return lo + i
                lo = hi
        self.validate()
        return -1

    def save(self, target: str | Path, expected: tuple[int, ...] | None,
             cancel: Callable[[], bool] | None = None) -> Path | None:
        """Stage, flush, verify source/target, then replace. Returns backup path.

        expected is the target fingerprint recorded before overwrite confirmation;
        None means that the target must not exist. Save rebases the piece table,
        and clears undo history only after the replacement succeeds.
        """
        if self.readonly:
            raise PermissionError("Document is read-only")
        dest = checked_path(target)
        if self.source and dest == self.source.path and expected != self.source.stamp:
            raise ConflictError("Original changed; use Save As with a new filename")
        self.validate()
        backup = write_transaction(dest, expected, self.iter_chunks(cancel=cancel),
                                   self.validate, cancel)
        fresh = FileSource.open(dest)
        self.source = fresh
        self.pieces = (Piece(fresh, 0, fresh.stamp[2]),) if fresh.stamp[2] else ()
        self.saved = self.pieces
        self._undo.clear()
        self._redo.clear()
        self._reindex()
        return backup

    def export(self, target: str | Path, offset: int, size: int,
               cancel: Callable[[], bool] | None = None) -> None:
        dest = checked_path(target)
        self.validate()
        write_transaction(dest, None, self.iter_chunks(offset, size, cancel),
                          self.validate, cancel)


def write_transaction(dest: Path, expected: tuple[int, ...] | None,
                      chunks: Iterator[bytes], validate: Callable[[], None],
                      cancel: Callable[[], bool] | None = None) -> Path | None:
    if file_stamp(dest) != expected:
        raise ConflictError("Destination changed since confirmation")
    fd, name = tempfile.mkstemp(prefix=".hexlab-", suffix=".tmp", dir=dest.parent)
    staging = Path(name)
    backup: Path | None = None
    try:
        with os.fdopen(fd, "wb") as out:
            for chunk in chunks:
                check_cancel(cancel)
                out.write(chunk)
            out.flush()
            os.fsync(out.fileno())
        validate()
        if file_stamp(dest) != expected:
            raise ConflictError("Destination changed during staging")
        if expected is not None:
            # Independent copy, not a hard link: backup must retain its own bytes.
            backup = dest.with_name(dest.name + ".hexlab-backup-" + uuid.uuid4().hex)
            src = FileSource.open(dest)
            if src.stamp != expected:
                raise ConflictError("Destination changed before backup")
            with backup.open("xb") as out:
                for offset in range(0, expected[2], CHUNK):
                    check_cancel(cancel)
                    out.write(src.read(offset, min(CHUNK, expected[2] - offset)))
                out.flush()
                os.fsync(out.fileno())
            src.validate()
        check_cancel(cancel)
        validate()
        if file_stamp(dest) != expected:
            raise ConflictError("Destination changed before replacement")
        if expected is None:
            if os.name == "nt":
                os.rename(staging, dest)  # Windows refuses to replace an existing name.
            else:
                os.link(staging, dest)  # Atomic no-overwrite creation on POSIX.
        else:
            os.replace(staging, dest)  # Same-directory replacement.
        return backup
    finally:
        # Only the staging file created by this function is removed.
        # Any completed or partial uniquely named backup remains available.
        try:
            staging.unlink(missing_ok=True)
        except OSError:
            pass


def parse_hex(text: str) -> bytes:
    compact = "".join(text.split())
    if not compact or len(compact) % 2 or not re.fullmatch(r"[0-9a-fA-F]+", compact):
        raise ValueError("Enter complete hexadecimal byte pairs, e.g. DE AD BE EF")
    if len(compact) > 2 * MAX_EDIT:
        raise ValueError("Hex input exceeds 16 MiB")
    return bytes.fromhex(compact)


def analyze(doc: Document, offset: int = 0, size: int | None = None,
            cancel: Callable[[], bool] | None = None) -> dict:
    size = len(doc) - offset if size is None else size
    doc.validate()
    sha = hashlib.sha256()
    md5 = hashlib.md5(usedforsecurity=False)
    sha1 = hashlib.sha1(usedforsecurity=False)
    crc = 0
    counts: collections.Counter[int] = collections.Counter()
    for data in doc.iter_chunks(offset, size, cancel):
        sha.update(data)
        md5.update(data)
        sha1.update(data)
        crc = zlib.crc32(data, crc)
        counts.update(data)
    doc.validate()
    entropy = -sum((n / size) * math.log2(n / size) for n in counts.values()) if size else 0.0
    return {"bytes": size, "SHA-256": sha.hexdigest(), "SHA-1": sha1.hexdigest(),
            "MD5": md5.hexdigest(), "CRC32": f"{crc:08X}", "entropy": entropy}


def compare(left: Document, right: Document,
            cancel: Callable[[], bool] | None = None) -> dict:
    left.validate()
    right.validate()
    common = min(len(left), len(right))
    first = None
    differences = abs(len(left) - len(right))
    for offset in range(0, common, CHUNK):
        check_cancel(cancel)
        n = min(CHUNK, common - offset)
        a, b = left.read(offset, n), right.read(offset, n)
        if a != b:
            for i, (x, y) in enumerate(zip(a, b)):
                if x != y:
                    differences += 1
                    if first is None:
                        first = offset + i
    if first is None and len(left) != len(right):
        first = common
    left.validate()
    right.validate()
    return {"left_bytes": len(left), "right_bytes": len(right),
            "different_bytes": differences, "first_difference": first}


def inspect(data: bytes, big_endian: bool = False) -> dict[str, str]:
    result = {}
    prefix = ">" if big_endian else "<"
    for name, code in (("UInt8", "B"), ("Int8", "b"), ("UInt16", "H"),
                       ("Int16", "h"), ("UInt32", "I"), ("Int32", "i"),
                       ("UInt64", "Q"), ("Int64", "q"), ("Float32", "f"),
                       ("Float64", "d")):
        n = struct.calcsize(prefix + code)
        result[name] = str(struct.unpack(prefix + code, data[:n])[0]) if len(data) >= n else "—"
    return result
