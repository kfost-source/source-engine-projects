#!/usr/bin/env python3
"""Contact sheet of stock materials.   vtfview.py OUT.jpg PATTERN [PATTERN ...]   (patterns without materials/)"""
import io, re, struct, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vpk
from PIL import Image, ImageDraw
BPP = {0: 32, 1: 32, 2: 24, 3: 24, 4: 16, 5: 8, 8: 8, 11: 32, 12: 32, 13: 4, 14: 8, 15: 8, 16: 32, 19: 16, 20: 4, 22: 16, 24: 64}
def size(f, w, h):
    if f in (13, 20): return max(1, (w + 3) // 4) * max(1, (h + 3) // 4) * 8
    if f in (14, 15): return max(1, (w + 3) // 4) * max(1, (h + 3) // 4) * 16
    return w * h * BPP[f] // 8
def load(name, maxdim=256):
    d = vpk.read('materials/' + name + '.vtf')
    maj, mino, hs, w, h, fl, fr = struct.unpack_from('<IIIHHIH', d, 4)
    f, mips = struct.unpack_from('<IB', d, 52)
    lf, lw, lh = struct.unpack_from('<IBB', d, 57)
    o = hs + (size(lf, lw, lh) if lf < 100 and lw else 0)
    if mino >= 3:
        n = struct.unpack_from('<I', d, 68)[0]
        for i in range(n):
            t, off = struct.unpack_from('<II', d, 80 + 8 * i)
            if t & 0xffffff == 0x30: o = off
    faces = 6 if fl & 0x4000 else 1
    for m in range(mips - 1, -1, -1):
        mw, mh = max(1, w >> m), max(1, h >> m); s = size(f, mw, mh)
        if m == 0 or max(mw, mh) >= maxdim: break
        o += s * fr * faces
    b = d[o:o + s]
    if f in (13, 14, 15, 20):
        cc = {13: b'DXT1', 20: b'DXT1', 14: b'DXT3', 15: b'DXT5'}[f]
        dds = b'DDS ' + struct.pack('<7I44x', 124, 0x1007, mh, mw, 0, 0, 0) + struct.pack('<2I4s5I', 32, 4, cc, 0, 0, 0, 0, 0) + struct.pack('<5I', 0x1000, 0, 0, 0, 0)
        im = Image.open(io.BytesIO(dds + b)); im.load()
    elif f == 12: im = Image.frombytes('RGBA', (mw, mh), b, 'raw', 'BGRA')
    elif f == 16: im = Image.frombytes('RGB', (mw, mh), b, 'raw', 'BGRX')
    elif f == 3: im = Image.frombytes('RGB', (mw, mh), b, 'raw', 'BGR')
    elif f == 2: im = Image.frombytes('RGB', (mw, mh), b)
    elif f == 0: im = Image.frombytes('RGBA', (mw, mh), b)
    else: raise ValueError(f'format {f}')
    return im.convert('RGB'), (w, h)
def base(mat):
    t = vpk.read('materials/' + mat + '.vmt').decode('latin1')
    m = re.search(r'\$basetexture"?\s+"?([^"\s]+)', t, re.I)
    return (m[1].lower().replace('\\', '/') if m else mat), re.search(r'^\s*"?(\w+)', t)[1]
if __name__ == '__main__':
    out, pats = sys.argv[1], sys.argv[2:]
    L = [f[10:-4] for p in pats for f in vpk.ls('materials/' + p + '.vmt')]
    L = list(dict.fromkeys(L)); C, S = 10, 150; n = len(L)
    sh = Image.new('RGB', (C * S, ((n + C - 1) // C) * (S + 22)), (30, 30, 30)); dr = ImageDraw.Draw(sh)
    for i, m in enumerate(L):
        x, y = i % C * S, i // C * (S + 22)
        try:
            b, shd = base(m); im, sz = load(b, 128); sh.paste(im.resize((S - 4, S - 4)), (x, y))
        except Exception as e: shd = 'ERR'
        t = m.split('/')[-1]; dr.text((x + 1, y + S - 3), t[:24], fill=(255, 255, 255)); dr.text((x + 1, y + S + 7), m.rsplit('/', 1)[0][-14:] + ' ' + shd[:9], fill=(150, 200, 255))
    sh.save(out, quality=80); print(n, 'materials', sh.size)
