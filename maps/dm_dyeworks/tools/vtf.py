"""Minimal VTF 7.2 writer: full mip chain, DXT1 or DXT5."""
import struct
from PIL import Image

def c565(c): return (c[0] >> 3) << 11 | (c[1] >> 2) << 5 | c[2] >> 3
def u565(v): return ((v >> 11) * 255 // 31, (v >> 5 & 63) * 255 // 63, (v & 31) * 255 // 31)
def dxt(img, alpha):
    w, h = img.size; bw, bh = max(4, w), max(4, h)
    if (bw, bh) != (w, h): img = img.resize((bw, bh))
    px, out = img.convert('RGB').load(), bytearray()
    ap = img.getchannel('A').load() if alpha else None
    for by in range(0, bh, 4):
        for bx in range(0, bw, 4):
            if alpha:
                al = [ap[bx + i % 4, by + i // 4] for i in range(16)]; a0, a1 = max(al), min(al); bits = 0
                if a0 != a1:
                    tab = [a0, a1] + [((7 - i) * a0 + i * a1) // 7 for i in range(1, 7)]
                    for i, a in enumerate(al): bits |= min(range(8), key=lambda j: abs(a - tab[j])) << 3 * i
                out += bytes((a0, a1)) + bits.to_bytes(6, 'little')
            b = [px[bx + i % 4, by + i // 4] for i in range(16)]
            ax = [max(p[k] for p in b) - min(p[k] for p in b) for k in range(3)]
            pr = [p[0] * ax[0] + p[1] * ax[1] + p[2] * ax[2] for p in b]; lo, hi = min(pr), max(pr)
            c0, c1 = c565(b[pr.index(hi)]), c565(b[pr.index(lo)])
            if hi == lo or c0 == c1: out += struct.pack('<HHI', c0, c0, 0); continue
            flip = c0 < c1
            if flip: c0, c1 = c1, c0
            bits = 0
            for i, p in enumerate(pr):
                q = min(3, int((p - lo) * 4 / (hi - lo + 1e-6)))      # 0 = lo .. 3 = hi
                if flip: q = 3 - q
                bits |= (1, 3, 2, 0)[q] << 2 * i
            out += struct.pack('<HHI', c0, c1, bits)
    return bytes(out)

def write(img, path, alpha=False, clamp=False):
    img = img.convert('RGBA' if alpha else 'RGB')
    mips, m = [], img
    while True:
        mips.append(dxt(m, alpha))
        if m.size == (1, 1): break
        m = m.resize((max(1, m.width // 2), max(1, m.height // 2)), Image.BOX)
    av = img.convert('RGB').resize((1, 1), Image.BOX).getpixel((0, 0))
    hdr = struct.pack('<4sIII', b'VTF\0', 7, 2, 80) + struct.pack('<HHIHH4x', *img.size, (0x2000 if alpha else 0) | (0xC if clamp else 0), 1, 0)
    hdr += struct.pack('<3f4x', *[(c / 255) ** 2.2 for c in av]) + struct.pack('<fiBiBBH', 1.0, 15 if alpha else 13, len(mips), -1, 0, 0, 1)
    with open(path, 'wb') as f: f.write(hdr.ljust(80, b'\0') + b''.join(reversed(mips)))

