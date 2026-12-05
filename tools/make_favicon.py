from pathlib import Path
import struct
import zlib

def chunk(tag, data):
    return struct.pack('>I', len(data)) + tag + data + struct.pack('>I', zlib.crc32(tag + data) & 0xffffffff)

w = h = 16
raw = b''
for y in range(h):
    raw += b'\x00'
    for x in range(w):
        cx, cy = 7.5, 8.5
        if (x - cx) ** 2 + (y - cy) ** 2 <= 36:
            raw += bytes((34, 197, 94, 255))
        else:
            raw += bytes((15, 23, 42, 255))

png = b''.join([
    b'\x89PNG\r\n\x1a\n',
    chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 6, 0, 0, 0)),
    chunk(b'IDAT', zlib.compress(raw, 9)),
    chunk(b'IEND', b''),
])

ico = struct.pack('<HHH', 0, 1, 1)
ico += struct.pack('<BBBBHHII', 16, 16, 0, 0, 1, 32, len(png), 22)
ico += png
path = Path(__file__).resolve().parents[1] / 'public' / 'favicon.ico'
path.write_bytes(ico)
print('wrote', path, len(ico))
