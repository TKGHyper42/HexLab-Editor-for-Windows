"""Create an original multi-resolution ICO with only the standard library."""
import struct
import sys
import zlib
from pathlib import Path

def chunk(tag, data):
    return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag+data))

def png(size):
    rows = []
    for y in range(size):
        row = bytearray([0])
        for x in range(size):
            u, v = (x+.5)/size, (y+.5)/size
            edge = min(u, v, 1-u, 1-v)
            base = (16, 16, 20, 255) if edge > .045 else (104, 30, 56, 255)
            h = (.23 < u < .35 or .65 < u < .77) and .23 < v < .77
            cross = .35 <= u <= .65 and .44 < v < .56
            dot = .80 < u < .89 and .80 < v < .89
            row.extend((242, 228, 235, 255) if h or cross else
                       (235, 65, 110, 255) if dot else base)
        rows.append(row)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB",size,size,8,6,0,0,0))
            + chunk(b"IDAT", zlib.compress(b"".join(rows),9)) + chunk(b"IEND",b""))

sizes = [16, 32, 48, 64, 128, 256]
images = [png(n) for n in sizes]
header = struct.pack("<HHH", 0, 1, len(sizes))
offset = 6 + 16*len(sizes)
entries = []
for n, data in zip(sizes, images):
    entries.append(struct.pack("<BBBBHHII", n%256,n%256,0,0,1,32,len(data),offset))
    offset += len(data)
Path(sys.argv[1]).write_bytes(header+b"".join(entries)+b"".join(images))
