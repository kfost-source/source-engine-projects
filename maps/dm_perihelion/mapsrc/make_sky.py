#!/usr/bin/env python3
"""Golden hour sky with a second, very large, very faint planet. Writes materials/skybox/perihelion??.vtf/.vmt.  make_sky.py [test]"""
import math, os, sys
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H + '/../tools')
import vtf
from PIL import Image, ImageDraw
O = H + '/../materials/skybox'; os.makedirs(O, exist_ok=True); N = 256
SUN = (math.cos(math.radians(35)) * math.cos(math.radians(27)), math.sin(math.radians(35)) * math.cos(math.radians(27)), math.sin(math.radians(27)))
PL = (math.cos(math.radians(205)) * math.cos(math.radians(30)), math.sin(math.radians(205)) * math.cos(math.radians(30)), math.sin(math.radians(30)))
BANDS = [(-.2, (206, 140, 98)), (0, (255, 196, 132)), (.10, (255, 176, 118)), (.24, (240, 158, 134)), (.45, (150, 156, 176)), (.75, (72, 142, 172)), (1, (38, 104, 146))]
def lerp(a, b, t): return tuple(p + (q - p) * t for p, q in zip(a, b))
def hsh(i, j): return (math.sin(i * 127.1 + j * 311.7) * 43758.5453) % 1.0
def noise(x, y):
    i, j = math.floor(x), math.floor(y); u, v = x - i, y - j; u, v = u * u * (3 - 2 * u), v * v * (3 - 2 * v)
    return (hsh(i, j) * (1 - u) + hsh(i + 1, j) * u) * (1 - v) + (hsh(i, j + 1) * (1 - u) + hsh(i + 1, j + 1) * u) * v
def sky(d):
    x, y, z = d
    for (a, c), (b, e) in zip(BANDS, BANDS[1:]):
        if z <= b: col = lerp(c, e, max(0, (z - a) / (b - a))); break
    else: col = BANDS[-1][1]
    s = x * SUN[0] + y * SUN[1] + z * SUN[2]
    if s > 0: col = lerp(col, (255, 226, 160), .75 * s ** 24 + .25 * s ** 5)
    if s > .9994: return (255, 252, 236)
    p = x * PL[0] + y * PL[1] + z * PL[2]; R = .955                      # planet: a pale disc lit from the sun's side, with bands and a ring
    if p > R:
        q = math.sqrt(max(0, 1 - p * p)) / math.sqrt(1 - R * R); lit = .34 * min(1, (1 - q) * 9)
        up = (z - PL[2]) / math.sqrt(1 - R * R); col = lerp(col, (255, 214, 196) if math.sin(up * 9 + .8 * math.sin(up * 4)) > 0 else (240, 176, 160), lit)
    side = (-PL[1], PL[0]); sx = (x * side[0] + y * side[1]) / math.hypot(*side) / .2966; sy = (z - PL[2]) / .2966 + sx * .28
    e = math.hypot(sx, sy / .16)
    if p > .75 and 1.35 < e < 1.75 and not (p > R and sy > 0): col = lerp(col, (255, 226, 200), .30)
    if z > .02:                                                          # streaky high cloud
        u, v = x / (z + .18), y / (z + .18); n = .5 * noise(u * 1.3 + 7, v * 4 + 3) + .3 * noise(u * 3.1, v * 9) + .2 * noise(u * 7, v * 19)
        k = max(0, n - .56) * 2.6 * min(1, z * 5) * (1 - z * .6); col = lerp(col, (255, 222, 190) if s > -.2 else (246, 190, 180), min(.7, k))
    return col
# image x to the right, y down, seen from inside; checked in game with "make_sky.py test"
FACE = dict(rt=lambda a, b: (1, -a, b), lf=lambda a, b: (-1, a, b), bk=lambda a, b: (a, 1, b), ft=lambda a, b: (-a, -1, b), up=lambda a, b: (b, -a, 1) , dn=lambda a, b: (-b, -a, -1))
for k, fn in FACE.items():
    im = Image.new('RGB', (N, N)); px = []
    for j in range(N):
        for i in range(N):
            v = fn((i + .5) / N * 2 - 1, 1 - (j + .5) / N * 2); l = math.sqrt(sum(c * c for c in v)); px.append(tuple(max(0, min(255, int(c + .5))) for c in sky(tuple(c / l for c in v))))
    im.putdata(px); im = im.resize((512, 512), Image.BICUBIC)
    if 'test' in sys.argv: d = ImageDraw.Draw(im); d.rectangle((0, 0, 511, 511), outline=(255, 0, 0), width=6); d.text((256, 256), k, fill=(255, 0, 0), font_size=120, anchor='mm')
    vtf.write(f'{O}/perihelion{k}.vtf', im)
    open(f'{O}/perihelion{k}.vmt', 'w').write(f'"UnlitGeneric"\n{{\n\t"$basetexture" "skybox/perihelion{k}"\n\t"$nofog" "1"\n\t"$ignorez" "1"\n}}\n')
print('sky faces written')
