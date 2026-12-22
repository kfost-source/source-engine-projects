#!/usr/bin/env python3
"""Write VTF 7.2 textures from Pillow images (DXT1, or DXT5 when alpha=True), with mipmaps."""
import io, struct
from PIL import Image
def dxt(im, fmt):
    b = io.BytesIO(); im.save(b, 'DDS', pixel_format=fmt); d = b.getvalue()[128:]
    w, h = im.size; n = max(1, (w + 3) // 4) * max(1, (h + 3) // 4) * (8 if fmt == 'DXT1' else 16)
    assert len(d) >= n, (fmt, im.size, len(d)); return d[:n]
def write(path, im, alpha=False, flags=0, nomip=False):
    im = im.convert('RGBA'); w, h = im.size
    assert not (w & (w - 1) or h & (h - 1)), 'power of two only'
    fmt, code = ('DXT5', 15) if alpha else ('DXT1', 13)
    if not alpha: im.putalpha(255)
    mips = [im]
    while not nomip and max(mips[-1].size) > 1:
        a, b = mips[-1].size; mips.append(mips[-1].resize((max(1, a // 2), max(1, b // 2)), Image.BOX))
    low = im.resize((16, 16) if w == h else (16, max(1, 16 * h // w)) if w > h else (max(1, 16 * w // h), 16), Image.BOX); low.putalpha(255)
    px = im.convert('RGB').resize((1, 1), Image.BOX).getpixel((0, 0))
    if alpha: flags |= 0x2000
    if nomip: flags |= 0x300
    hd = b'VTF\0' + struct.pack('<IIIHHIHH4x3f4xfIBIBB', 7, 2, 80, w, h, flags, 1, 0, *[(c / 255) ** 2.2 for c in px], 1.0, code, len(mips), 13, *low.size) + struct.pack('<H', 1)
    hd = hd.ljust(80, b'\0')
    with open(path, 'wb') as f: f.write(hd + dxt(low, 'DXT1') + b''.join(dxt(m, fmt) for m in reversed(mips)))
