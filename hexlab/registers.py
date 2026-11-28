"""Pure model for the original HexLab 256-byte register workspace."""
from __future__ import annotations
from dataclasses import dataclass, field

SNAPSHOT_SIZE = 256
# Observed on the supported receiver; this is not a vendor protocol guarantee.
STATUS_REQUEST = bytes.fromhex("B5 05 00 00 00 00 00 00")
KNOWN_FIELDS = frozenset((0x5D, 0x96))


class SnapshotAssembler:
    """Assemble a complete response without accepting truncated or conflicting blocks."""
    def __init__(self):
        self.blocks: dict[int, bytes] = {}

    def feed(self, report: bytes) -> bytes | None:
        if (len(report) != 8 or report[:2] != b"\xb5\x05"
                or report[3] != 4 or report[2] % 4):
            return None
        offset, data = report[2], bytes(report[4:])
        if offset in self.blocks and self.blocks[offset] != data:
            raise ValueError("Conflicting response block; snapshot rejected")
        self.blocks[offset] = data
        if len(self.blocks) == 64:
            return b"".join(self.blocks[i] for i in range(0, SNAPSHOT_SIZE, 4))
        return None


@dataclass
class RegisterWorkspace:
    current: bytes | None = None
    previous: bytes | None = None
    baseline: bytes | None = None
    staged: dict[int, int] = field(default_factory=dict)
    snapshots: int = 0

    def load(self, data: bytes, *, reset: bool = False):
        if len(data) != SNAPSHOT_SIZE:
            raise ValueError("A register snapshot must contain exactly 256 bytes")
        if reset:
            self.previous = self.baseline = None
            self.staged.clear()
            self.snapshots = 0
        else:
            self.previous = self.current
        self.current = bytes(data)
        self.snapshots += 1

    def require(self) -> bytes:
        if self.current is None:
            raise ValueError("Read a receiver or import a snapshot first")
        return self.current

    def set_baseline(self):
        self.baseline = self.require()

    def clear_baseline(self):
        self.baseline = None

    def edit(self, offset: int, byte: int):
        self.require()
        if not 0 <= offset < SNAPSHOT_SIZE or not 0 <= byte <= 255:
            raise ValueError("Address and byte must be 00–FF")
        self.staged[offset] = byte

    def value(self, offset: int, edited=True) -> int:
        if not 0 <= offset < SNAPSHOT_SIZE:
            raise ValueError("Invalid register offset")
        original = self.require()[offset]
        return self.staged.get(offset, original) if edited else original

    def tag(self, offset: int) -> str:
        current = self.require()
        if offset in self.staged:
            return "edited"
        if self.baseline is not None and current[offset] != self.baseline[offset]:
            return "diff"
        if self.previous is not None and current[offset] != self.previous[offset]:
            return "changed"
        return "known" if offset in KNOWN_FIELDS else ""

    def export(self, edited=False) -> bytes:
        if not edited:
            return self.require()
        return bytes(self.value(i) for i in range(SNAPSHOT_SIZE))

    def metrics(self) -> tuple[str, str]:
        if self.current is None:
            return "—", "—"
        profile, battery = self.current[0x5D], self.current[0x96]
        return (f"{battery}%" if 1 <= battery <= 100 else "unknown",
                f"{profile+1} / 3" if profile <= 2 else "unknown")
