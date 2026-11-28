"""Original HexLab icon: a gold 0x monogram in a burgundy hexagonal bezel."""
import math
import struct
import sys
import zlib
from pathlib import Path

def chunk(tag, data):
    return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data))

def segment(x, y, ax, ay, bx, by):
    dx, dy = bx-ax, by-ay
    t = max(0., min(1., ((x-ax)*dx+(y-ay)*dy)/(dx*dx+dy*dy)))
    return math.hypot(x-ax-t*dx, y-ay-t*dy)

def pixel(x,y):
    x,y=x-.5,y-.5
    d=max(abs(x),abs(.5*x+.8660254*y),abs(.5*x-.8660254*y))
    if d>.455:
        return (0,0,0,0)
    if d>.421:
        return (229,184,113,255)
    if d>.365:
        t=(y+.5)
        return (int(117-43*t),int(34-14*t),int(57-15*t),255)
    t=max(0.,min(1.,(y+.35)/.7))
    base=(int(33-20*t),int(29-17*t),int(37-22*t),255)
    # A zero and two diagonal strokes: readable at 16 px.
    u,v=x+.145,y
    z=abs(math.hypot(u/.103,v/.176)-1)*.103
    cross=min(segment(x,y,.04,-.11,.235,.11),segment(x,y,.04,.11,.235,-.11))
    if z<.031 or cross<.033:
        return (248,216,153,255)
    return base

def png(size):
    rows=[]
    samples=2 if size>=64 else 4
    for y in range(size):
        row=bytearray([0])
        for x in range(size):
            pixels=[pixel((x+(i+.5)/samples)/size,(y+(j+.5)/samples)/size)
                    for i in range(samples) for j in range(samples)]
            alpha=sum(p[3] for p in pixels)
            if alpha:
                row.extend([round(sum(p[k]*p[3] for p in pixels)/alpha) for k in range(3)]
                           + [round(alpha/len(pixels))])
            else:
                row.extend((0,0,0,0))
        rows.append(row)
    return (b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",struct.pack(">IIBBBBB",size,size,8,6,0,0,0))
            +chunk(b"IDAT",zlib.compress(b"".join(rows),9))+chunk(b"IEND",b""))

sizes=[16,24,32,48,64,128,256]
images=[png(n) for n in sizes]
offset=6+16*len(sizes)
entries=[]
for n,data in zip(sizes,images):
    entries.append(struct.pack("<BBBBHHII",n%256,n%256,0,0,1,32,len(data),offset))
    offset+=len(data)
Path(sys.argv[1]).write_bytes(struct.pack("<HHH",0,1,len(sizes))+b"".join(entries)+b"".join(images))
