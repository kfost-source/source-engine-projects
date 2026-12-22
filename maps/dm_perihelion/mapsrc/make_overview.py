#!/usr/bin/env python3
"""Draw the radar overview from the generator's geometry: a cut at chest height, so walls, doors and cover read clearly.
make_overview.py [PREVIEW.png]   writes materials/overviews/dm_perihelion*.{vtf,vmt} and mapsrc/overviews/dm_perihelion.txt"""
import math, os, sys
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); prev = sys.argv[1] if len(sys.argv) > 1 else None; sys.argv = sys.argv[:1]
sys.path[:0] = [R + '/tools', R + '/mapsrc']
from PIL import Image, ImageDraw, ImageFont
import generate as g, vtf
SCALE, SS = 3.4, 4; X0, Y0 = -512 * SCALE, 512 * SCALE; N = 1024 * SS
T = lambda p: ((p[0] - X0) / SCALE * SS, (Y0 - p[1]) / SCALE * SS)
CUT = 60                                                              # above the ground floor
FLOOR = {'paver': (178, 150, 116), 'asphalt': (112, 104, 112), 'yard': (150, 136, 128), 'garden': (168, 140, 92)}
def hull(pts):
    pts = sorted(set((round(x, 2), round(y, 2)) for x, y in pts))
    if len(pts) < 3: return None
    def half(P):
        h = []
        for p in P:
            while len(h) > 1 and (h[-1][0] - h[-2][0]) * (p[1] - h[-2][1]) - (h[-1][1] - h[-2][1]) * (p[0] - h[-2][0]) <= 0: h.pop()
            h.append(p)
        return h[:-1]
    h = half(pts) + half(pts[::-1]); return h if len(h) > 2 else None
skip = ('tools/',); floors, cuts = [], []
ents = [e for e in g.M.ents if e.solids and e.kv.get('targetname', '') not in ('ph_gate', 'ph_gate_nav', 'ph_car_moving')]
for s in g.M.solids + [q for e in ents for q in e.solids]:
    P = [p for f in s.faces for p in f.pts]; lo, hi = min(p[2] for p in P), max(p[2] for p in P); cx, cy = sum(p[0] for p in P) / len(P), sum(p[1] for p in P) / len(P)
    if hi > 1000 or lo > 128 or abs(cx) > 1900 or abs(cy) > 1500: continue
    mats = {f.tex.mat.lower() for f in s.faces}
    if all(m.startswith('tools/') for m in mats): continue
    h = hull([p[:2] for p in P])
    if not h: continue
    in_core = abs(cx) < 1040 and abs(cy) < 790
    if lo < CUT < hi: cuts.append((hi, h, 'cliff' if any('rockwall' in m for m in mats) else 'wall' if hi > 118 else 'cover'))
    else:
        for f in s.faces:
            if f.n[2] > .5 and not f.tex.mat.lower().startswith('tools/'): z = sum(p[2] for p in f.pts) / len(f.pts); floors.append((z, [p[:2] for p in f.pts], f.tex.mat.lower()))
im = Image.new('RGBA', (N, N), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
def tone(m, z):
    b = (166, 146, 118)
    if 'asphalt' in m: b = (120, 112, 118)
    elif 'pool' in m: b = (70, 160, 176)
    elif 'sunburst' in m or 'terrazzo' in m: b = (196, 176, 146)
    elif 'checker' in m or 'carpet' in m or 'tile' in m or 'shag' in m: b = (128, 172, 160) if 'pool' not in m else b
    k = 1 + max(-64, min(64, z)) / 64 * .28; return tuple(max(0, min(255, int(c * k))) for c in b) + (255,)
for z, h, m in sorted(floors, key=lambda q: q[0]):
    if z <= CUT: d.polygon([T(p) for p in h], fill=tone(m, z))
for hi, h, k in sorted(cuts, key=lambda q: q[0]): d.polygon([T(p) for p in h], fill={'wall': (52, 40, 60, 255), 'cliff': (92, 66, 52, 255), 'cover': (226, 196, 150, 255)}[k])
car = [T(p) for p in hull([p[:2] for e in g.M.ents if e.kv.get('targetname') == 'ph_car_fallen' for q in e.solids for f in q.faces for p in f.pts])]
d.polygon(car, fill=(236, 122, 52, 255), outline=(255, 236, 200, 255), width=6)
# building tints over the rooms, so each side is recognisable at a glance
over = Image.new('RGBA', (N, N), (0, 0, 0, 0)); o = ImageDraw.Draw(over)
for r, c in (((-640, -120, -400, 560), (40, 190, 170, 70)), ((-400, 340, -160, 560), (40, 190, 170, 70)), ((440, -576, 640, -130), (240, 80, 70, 70)), ((160, -576, 440, -336), (244, 180, 50, 80))): o.rectangle((*T((r[0], r[3])), *T((r[2], r[1]))), fill=c)
o.ellipse((*T((314, 146)), *T((666, -206))), fill=(240, 80, 70, 70)); im = Image.alpha_composite(im, over); d = ImageDraw.Draw(im)
im = im.resize((1024, 1024), Image.LANCZOS)
if prev: b = Image.new('RGBA', im.size, (30, 30, 36, 255)); b.alpha_composite(im); b.convert('RGB').save(prev)
for suf, a in (('', 1), ('_radar', .82)):
    q = im.copy(); q.putalpha(q.getchannel('A').point(lambda v: int(v * a))); n = 'dm_perihelion' + suf
    vtf.write(f'{R}/materials/overviews/{n}.vtf', q, alpha=True)
    open(f'{R}/materials/overviews/{n}.vmt', 'w').write('"UnlitGeneric"\n{\n\t"$translucent" "1"\n\t"$basetexture" "overviews/%s"\n\t"$vertexalpha" "1"\n%s\t"$no_fullbright" "1"\n\t"$ignorez" "1"\n}\n' % (n, '\t"$vertexcolor" "1"\n' if suf else ''))
open(R + '/mapsrc/overviews/dm_perihelion.txt', 'w').write('// Radar overview for dm_perihelion, written by mapsrc/make_overview.py\n\n"dm_perihelion"\n{\n\t"material"\t"overviews/dm_perihelion"\n\t"pos_x"\t\t"%d"\n\t"pos_y"\t\t"%d"\n\t"scale"\t\t"%s"\n\t"rotate"\t"0"\n\t"zoom"\t\t"1.0"\n}\n' % (X0, Y0, SCALE))
