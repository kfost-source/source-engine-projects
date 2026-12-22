#!/usr/bin/env python3
"""dm_dyeworks - an original small Counter-Strike: Source map, generated as a .vmf.

A walled cloth-dyeing yard.  West = Terrorists, east = Counter-Terrorists.
  Boiling House (NW, two floors)   Drying Loft (SE, two floors)
  Colour Tower (centre, arcade below, room above) joined to both by first-floor bridges
  Red Court (NE) and Blue Court (SW): dye vats and hanging cloth
The plan has 180-degree rotational symmetry so neither team is favoured; `half(0)` builds the
north-west/north-east half and `half(1)` the rotated one in different colours and dressing.
"""
import json, math, os, random, sys
from vmflib import *
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, 'build'); NAME = 'dm_dyeworks'
os.makedirs(OUT, exist_ok=True)
rnd = random.Random(12)
m = VMF(); m.worldkv.update(skyname='sky_day02_02', maxpropscreenwidth='-1', comment='dm_dyeworks - generated')
D = lambda n, **k: Tex('dyeworks/' + n, **k)
SKY, CLIP, TRIG = 'tools/toolsskybox', 'tools/toolsplayerclip', 'tools/toolstrigger'
SAF, IND, LIME, ROSE, CLAY = (D('plaster_' + n) for n in ('saffron', 'indigo', 'lime', 'rose', 'clay'))
PAVE, EARTH, BRICK, ASH, RIM, ROOF = D('paving'), D('earth'), D('brickfloor'), D('ashlar'), D('rimstone'), D('rooftile')
PLK, PLK_R, TIM, TIM_R = D('planks'), D('planks', rot=90), D('timber'), D('timber', rot=90)
TEAL, RED = D('paint_teal'), D('paint_red')
WARM, COOL = D('tile_warm'), D('tile_cool')
UP, SL, ROOFZ = 144, 16, 272            # upper floor level, slab thickness, ceiling of the upper floor
X1, Y1, X0 = 1280, 768, 896             # half length, half width, inner face of the spawn screens
F = 1                                   # +1 normal, -1 rotated by 180 degrees
boxes, prev = [], []                    # solid boxes for the checks; preview shapes
cur = None                              # current func_detail

def group(): 
    global cur; cur = m.detail(); return cur
def rot(p): return (F * p[0], F * p[1]) + tuple(p[2:])
def rbox(a, b):
    a, b = rot(a), rot(b); return tuple(min(p, q) for p, q in zip(a, b)), tuple(max(p, q) for p, q in zip(a, b))
def B(x0, y0, z0, x1, y1, z1, mat, world=False, to=None, solid=True, tag='box'):
    a, b = rbox((x0, y0, z0), (x1, y1, z1)); s = box(a, b, mat)
    m.add(s, to if to is not None else (None if world else cur))
    if solid: boxes.append((a, b)); prev.append((tag, a, b, mat))
    return s
def poly(pts, z0, z1, mat, top=None, to=None):
    s = prism([rot(p) for p in pts], z0, z1, mat, top2d=top and [rot(p) for p in top]); m.add(s, to if to is not None else cur); return s
def H(p, mat): s = hexa([rot(q) for q in p], mat); m.add(s, cur); return s
def prop(model, x, y, z, yaw=0, solid=6, **k):
    p = rot((x, y, z)); prev.append(('prop', p, p, None)); return m.prop(model, p, yaw=(yaw + (180 if F < 0 else 0)) % 360, solid=solid, **k)
def ent(cls, x, y, z, **k): return m.ent(cls, origin=rot((x, y, z)), **k)
def light(x, y, z, bright=160, col='255 222 178', d50=150, d0=480):
    ent('light', x, y, z, _light=f'{col} {bright}', _lightHDR='-1 -1 -1 1', _lightscaleHDR=1, _fifty_percent_distance=d50, _zero_percent_distance=d0)
def clip(x0, y0, z0, x1, y1, z1):
    a, b = rbox((x0, y0, z0), (x1, y1, z1)); m.add(box(a, b, CLIP), clips)
clips = m.detail()

# ------------------------------------------------------------------ building blocks
def wall(ax, c0, c1, a0, a1, z0, z1, opens, mat, trim=None, world=True):
    """Wall slab. ax 'x' runs along x (c = y range), 'y' runs along y. opens: (a0, a1, z0, z1[, shutter colour, side])."""
    def W(p0, p1, q0, q1, mt=mat, w=world, e0=c0, e1=c1):
        return B(p0, e0, q0, p1, e1, q1, mt, w) if ax == 'x' else B(e0, p0, q0, e1, p1, q1, mt, w)
    cuts = sorted({a0, a1} | {v for o in opens for v in o[:2]})
    for p0, p1 in zip(cuts, cuts[1:]):
        z = z0
        for o in sorted((o for o in opens if o[0] <= p0 and o[1] >= p1), key=lambda o: o[2]):
            if o[2] > z: W(p0, p1, z, o[2])
            z = o[3]
        if z < z1: W(p0, p1, z, z1)
    if trim is None: return
    for o in opens:
        b0, b1, q0, q1 = o[:4]; e0, e1 = c0 - 3, c1 + 3
        if q1 < z1 - 4: W(b0 - 10, b1 + 10, q1, q1 + 10, TIM_R, False, e0, e1)
        for s0, s1 in ((b0 - 7, b0), (b1, b1 + 7)): W(s0, s1, q0, q1, TIM, False, e0, e1)
        if q0 > z0 + 8 or (q0 > UP + 8): W(b0 - 10, b1 + 10, q0 - 6, q0, TIM_R, False, c0 - 5, c1 + 5)
        if len(o) > 4:                                   # painted shutters, folded open against the outside
            w = (b1 - b0) / 2; e = (c1, c1 + 3) if o[5] > 0 else (c0 - 3, c0)
            W(b0 - 9 - w, b0 - 9, q0, q1, o[4], False, *e); W(b1 + 9, b1 + 9 + w, q0, q1, o[4], False, *e)

def stairs(x_bot, x_top, y0, y1, z_top, mat, z_bot=0):
    """Solid flight climbing from x_bot to x_top, with a smooth clip ramp on top."""
    n = (z_top - z_bot) // 8; run = (x_top - x_bot) / n
    for i in range(n):
        a, b = x_bot + run * i, x_bot + run * (i + 1)
        B(min(a, b), y0, z_bot, max(a, b), y1, z_bot + 8 * (i + 1), mat, tag='stair')
    a, b = x_bot - run, x_top - run                     # the ramp touches every step nose
    xs = [(a, z_bot), (b, z_top), (x_top, z_top), (x_top, z_bot)]
    f = [[rot((x, y, z)) for x, z in xs] for y in (y0, y1)]
    m.add(convex(f + [[f[0][i], f[0][(i + 1) % 4], f[1][(i + 1) % 4], f[1][i]] for i in range(4)], CLIP), clips)

def rail(x0, y0, x1, y1, z, infill=None, h=38):
    """Timber handrail along x or y, optionally with a solid plank or cloth infill."""
    ax = x1 - x0 >= y1 - y0; L = (x1 - x0) if ax else (y1 - y0); n = max(1, round(L / 56))
    def P(a0, a1, q0, q1, w, mt, **k):
        if ax: B(x0 + a0, y0 - w, q0, x0 + a1, y0 + w, q1, mt, **k)
        else: B(x0 - w, y0 + a0, q0, x0 + w, y0 + a1, q1, mt, **k)
    for i in range(n + 1): a = min(max(L * i / n, 2.5), L - 2.5); P(a - 2.5, a + 2.5, z, z + h - 4, 2.5, TIM)
    P(0, L, z + h - 4, z + h, 3.5, TIM_R)
    if infill: P(0, L, z + 3, z + h - 7, 1, infill)
    else: P(0, L, z + 16, z + 19, 1.5, TIM_R)

def cloth(ax, a0, a1, c, z0, z1, col, step=16, amp=2.5):
    """Pleated sheet: hides you, but bullets go through it."""
    n = max(1, round((a1 - a0) / step)); mt = D('cloth_' + col, lm=16); g = m.detail()
    for i in range(n):
        p, q = a0 + (a1 - a0) * i / n, a0 + (a1 - a0) * (i + 1) / n; d, e = (amp, -amp) if i % 2 else (-amp, amp)
        r4 = [(p, c + d - .75), (q, c + e - .75), (q, c + e + .75), (p, c + d + .75)]
        if ax == 'y': r4 = [(v, u) for u, v in r4]
        s = poly(r4, z0, z1, mt, to=g)
        for sd in s.sides:
            if abs(sd.normal[1 if ax == 'x' else 0]) > .5: sd.sg = 1 if F * sd.normal[1 if ax == 'x' else 0] > 0 else 2
    a, b = ((a0, c - amp, z0), (a1, c + amp, z1)) if ax == 'x' else ((c - amp, a0, z0), (c + amp, a1, z1))
    a, b = rbox(a, b); prev.append(('cloth', a, b, col))

def line(ax, a0, a1, c, cols, z0=20, z1=116):
    """Drying frame: posts, pole and one sheet per colour (None leaves a gap)."""
    group(); n = len(cols); w = (a1 - a0) / n
    def P(p0, p1, e, q0, q1, mt): 
        B(p0, c - e, q0, p1, c + e, q1, mt) if ax == 'x' else B(c - e, p0, q0, c + e, p1, q1, mt)
    for i in range(0, n + 1, max(1, n if n < 3 else 2)): P(a0 + w * i - 4, a0 + w * i + 4, 4, 0, z1 + 6, TIM)
    P(a0 - 10, a1 + 10, 3, z1 + 6, z1 + 12, TIM_R)
    for i, col in enumerate(cols):
        if col: cloth(ax, a0 + w * i + 6, a0 + w * (i + 1) - 6, c, z0 + (i % 2) * 6, z1 + 6, col)

def ring(cx, cy, r, n=8): return ngon(cx, cy, r, n, math.pi / n)
def vat(cx, cy, col, r=58, h=42, dye=34):
    """Octagonal stone vat. The dye is not solid: you wade in it."""
    g = group(); o, i = ring(cx, cy, r), ring(cx, cy, r - 11)
    for k in range(8):
        j = (k + 1) % 8; poly([o[k], o[j], i[j], i[k]], 0, h, RIM)
    poly(i, 0, 10, RIM)
    e = m.ent('func_illusionary', origin=rot((cx, cy, dye)), disableshadows=1)
    poly(ring(cx, cy, r - 10.5), dye - 1, dye, faces(all=NODRAW, top=D('dye_' + col, scale=.2)), to=e)
    a, b = rbox((cx - r * .9, cy - r * .9, 0), (cx + r * .9, cy + r * .9, h)); boxes.append((a, b)); prev.append(('vat', a, b, col))

def bales(x, y, cols, yaw=0):
    """Pyramid of wrapped cloth bales, 48 x 32 x 28 each."""
    group()
    for i, c in enumerate(cols):
        t = Tex('dyeworks/cloth_' + c, scale=.25); lx, ly, lz = [(0, 0, 0), (0, 34, 0), (0, 17, 28), (50, 8, 0), (0, 68, 0), (0, 51, 28)][i]; w, d = 48, 32
        if yaw: lx, ly, w, d = ly, lx, d, w
        B(x + lx, y + ly, lz, x + lx + w, y + ly + d, lz + 28, t)
        for k in (.25, .7):
            if yaw: B(x + lx - .5, y + ly + d * k, lz, x + lx + w + .5, y + ly + d * k + 3, lz + 28.5, TIM_R, solid=False)
            else: B(x + lx + w * k, y + ly - .5, lz, x + lx + w * k + 3, y + ly + d + .5, lz + 28.5, TIM, solid=False)

def sign(name, x, y, z, face, w=96, h=24):
    dx, dy = {'n': (0, 1), 's': (0, -1), 'e': (1, 0), 'w': (-1, 0)}[face]; nrm = (F * dx, F * dy, 0)
    a, b = rbox((x - w / 2 * abs(dy) - (dx < 0) * 2, y - w / 2 * abs(dx) - (dy < 0) * 2, z), (x + w / 2 * abs(dy) + (dx > 0) * 2, y + w / 2 * abs(dx) + (dy > 0) * 2, z + h))
    s = box(a, b, TIM); f = side_facing(s, nrm); u = cross((0, 0, 1), nrm); f.u, f.v = u, (0, 0, -1)
    lo = min(dot(p, u) for p in f.poly)
    f.tex = Tex('dyeworks/' + name); f.tu = (w / 512, -lo * 512 / w); f.tv = (h / 128, (z + h) * 128 / h); m.add(s, cur)
_old = VMF._side
def _side(self, s, ind):                       # signs need different horizontal and vertical scales
    o = _old(self, s, ind)
    if hasattr(s, 'tu'):
        o = [f'{ind}\t"uaxis" "[{fv(s.u)} {fmt(s.tu[1])}] {fmt(s.tu[0])}"' if '"uaxis"' in l else f'{ind}\t"vaxis" "[{fv(s.v)} {fmt(s.tv[1])}] {fmt(s.tv[0])}"' if '"vaxis"' in l else l for l in o]
    return o
VMF._side = _side

stains = []
def stain(col, x, y, s): stains.append((col, rot((x, y)), s))
def lantern(x, y, z, **k): prop('props/cs_italy/it_lantern1', x, y, z, solid=0); light(x, y, z - 14, **k)

# ------------------------------------------------------------------ one half of the map
def house(k):
    """Two-storey building in the north-west (k=0 Boiling House) or south-east (k=1 Drying Loft)."""
    mat, low, sh = (SAF, WARM, TEAL) if k == 0 else (IND, COOL, RED); T = TIM
    x0, x1, y0, y1 = -736, -224, 160, 672
    group()
    U0, U1 = UP + 36, UP + 100
    # west, east, south, north walls: ground openings then upper openings
    wall('y', x0, x0 + 16, y0, y1, 0, ROOFZ, [(400, 480, 0, 108), (240, 304, 40, 100), (240, 304, U0, U1, sh, -1), (496, 560, U0, U1, sh, -1)], mat, T)
    wall('y', x1 - 16, x1, y0, y1, 0, ROOFZ, [(464, 544, 0, 108), (344, 408, 40, 100), (208, 288, UP, UP + 108), (432, 496, U0, U1, sh, 1)], mat, T)
    wall('x', y0, y0 + 16, x0 + 16, x1 - 16, 0, ROOFZ, [(-560, -480, 0, 108), (-352, -288, 40, 100), (-656, -592, U0, U1, sh, -1), (-416, -352, U0, U1, sh, -1)], mat, T)
    wall('x', y1 - 16, y1, x0 + 16, x1 - 16, 0, ROOFZ, [(-336, -272, 40, 100), (-400, -336, U0, U1, sh, 1)], mat, T)
    # glazed tile band and timber string course around the outside
    for zz0, zz1, mt, ex in ((UP - 14, UP - 2, TIM_R, 4), (ROOFZ - 18, ROOFZ - 2, D('tile_warm' if k == 0 else 'tile_cool', scale=.125), 2)):
        B(x0 - ex, y0 - ex, zz0, x1 + ex, y0, zz1, mt, solid=False); B(x0 - ex, y1, zz0, x1 + ex, y1 + ex, zz1, mt, solid=False)
        B(x0 - ex, y0, zz0, x0, y1, zz1, mt, solid=False); B(x1, y0, zz0, x1 + ex, y1, zz1, mt, solid=False)
    # upper floor with stair hole (north side) and the hoist well over the boiler
    fl = faces(all=PLK, sides=TIM_R); X0i, X1i, Y0i, Y1i = x0 + 16, x1 - 16, y0 + 16, y1 - 16
    hx0, hx1, hy0, hy1 = -552, -424, 296, 424; sx0, sx1, sy0 = -664, -480, 576; Z0 = UP - SL
    group()
    B(X0i, Y0i, Z0, X1i, hy0, UP, fl); B(X0i, hy0, Z0, hx0, hy1, UP, fl); B(hx1, hy0, Z0, X1i, hy1, UP, fl)
    B(X0i, hy1, Z0, X1i, sy0, UP, fl); B(X0i, sy0, Z0, sx0, Y1i, UP, fl); B(sx1, sy0, Z0, X1i, Y1i, UP, fl)
    for yy in range(int(Y0i) + 40, int(sy0), 96):                                    # ceiling joists
        for a, b in (((X0i, hx0 - 6), (hx1 + 6, X1i)) if hy0 - 8 < yy < hy1 + 8 else ((X0i, X1i),)): B(a, yy - 4, Z0 - 8, b, yy + 4, Z0, TIM_R, solid=False)
    group()
    stairs(-448, sx0, sy0 + 4, Y1i, UP, faces(all=PLK, top=PLK_R))
    rail(sx0, sy0 - 3, sx1 + 3, sy0 - 3, UP); rail(sx1 + 3, sy0, sx1 + 3, Y1i, UP)
    rail(hx0, hy0 - 3, hx1, hy0 - 3, UP); rail(hx1 + 3, hy0, hx1 + 3, hy1, UP); rail(hx0, hy1 + 3, hx1, hy1 + 3, UP)   # open to the west: jump down
    # inner walls: a store room below, a partition above
    group(); pm = LIME
    wall('y', -392, -376, Y0i, 424, 0, Z0, [(248, 320, 0, 104)], pm, T, False)
    wall('y', -392, -376, Y0i, Y1i, UP, ROOFZ, [(456, 544, UP, UP + 104), (320, 392, UP, UP + 104)], pm, T, False)
    # roof, parapet
    B(x0, y0, ROOFZ, x1, y1, ROOFZ + 16, faces(all=mat, bottom=PLK, top=EARTH), True)
    for a in ((x0, y0, x1, y0 + 12), (x0, y1 - 12, x1, y1), (x0, y0 + 12, x0 + 12, y1 - 12), (x1 - 12, y0 + 12, x1, y1 - 12)): B(a[0], a[1], ROOFZ + 16, a[2], a[3], ROOFZ + 34, faces(all=mat, top=RIM))
    clip(x0 - 8, y0 - 8, ROOFZ + 16, x1 + 8, y1 + 8, 992)
    # dressing
    group()
    if k == 0:                                             # copper boiler on a brick hearth, chimney flue through the roof
        for r, a, b, t in ((56, 0, 22, BRICK), (48, 22, 62, Tex('metal/metalpipe005a', scale=.25)), (52, 56, 62, TIM_R)): poly(ring(-488, 360, r), a, b, t)
        a, b = rbox((-540, 308, 0), (-436, 412, 62)); boxes.append((a, b)); prev.append(('vat', a, b, 'madder'))
        poly(ring(-488, 360, 44), 62, 63, D('dye_madder', scale=.2))
        light(-488, 360, 100, 200, '255 150 84'); light(-560, 300, 20, 50, '255 110 40', 60, 160)
        ent('env_steam', -488, 360, 64, angles='-90 0 0', InitialState=1, SpreadSpeed=12, Speed=40, StartSize=8, EndSize=26, Rate=5, JetLength=110, rendercolor='120 104 96', renderamt=14, type=0, spawnflags=1)
        prop('props/cs_italy/it_mkt_shelf1', -254, 250, 0, 180); prop('props/cs_italy/it_mkt_table3', -352, 200, 0, 90); prop('props/de_inferno/hay_bail_stack', -290, 620, 0, 90)
        prop('props/de_dust/grainbasket01a', -690, 200, 0); prop('props/de_dust/grainbasket01a', -646, 206, 0, 40)
        prop('props/cs_italy/it_mkt_table2', -270, 600, UP, 0); prop('props/de_dust/grainbasket01a', -254, 370, UP); prop('props/cs_militia/crate_extrasmallmill', -690, 200, UP)
        prop('props/cs_militia/shelves_wood', -396 - 16, 230, UP, 180)
    else:                                                  # drying racks and the folding table
        B(-544, 304, 0, -432, 416, 30, faces(all=TIM, top=PLK)); prop('props/de_inferno/hay_bails', -500, 350, 30, 20)
        for i, c1 in enumerate(('indigo', 'woad', 'raw')): 
            t = Tex('dyeworks/cloth_' + c1); B(-540 + 36 * i, 310, 30, -510 + 36 * i, 350, 44, t); B(-540 + 36 * i, 368, 30, -510 + 36 * i, 410, 50, t)
        light(-488, 360, 100, 220, '255 214 160')
        prop('props/cs_italy/it_mkt_shelf1', -254, 250, 0, 180); prop('props/cs_militia/shelves_wood', -352, 194, 0, 90); prop('props/de_dust/du_crate_64x64', -282, 612, 32)
        prop('props/de_dust/grainbasket01a', -690, 210, 0); prop('props/de_piranesi/pi_bucket', -704, 340, 0)
        prop('props/cs_italy/it_mkt_table1', -270, 600, UP, 180); prop('props/de_dust/grainbasket01a', -254, 370, UP); prop('props/de_dust/grainbasket01b', -690, 200, UP)
        prop('props/cs_militia/shelves_wood', -396 - 16, 230, UP, 180)
        for x, c1 in ((-690, 'indigo'), (-620, 'raw'), (-560, 'woad')): cloth('y', 440, 540, x + 10, UP + 78, UP + 124, c1); group(); B(x + 7, 430, UP + 122, x + 13, 560, UP + 126, TIM_R, solid=False)
    group()
    for x, y, z in ((-660, 520, 112), (-300, 330, 112), (-300, 540, 112), (-640, 240, UP + 112), (-300, 300, UP + 112), (-300, 560, UP + 112), (-600, 520, UP + 112)): lantern(x, y, z, bright=230)
    prop('props/cs_italy/it_lantern2', -480, 686, 120, 90, solid=0); light(-480, 704, 116, 110)          # alley lamp
    sign('sign_boiling' if k == 0 else 'sign_drying', -520, y0 - 4, 120, 's'); sign('sign_boiling' if k == 0 else 'sign_drying', x1 + 4, 504, 120, 'e')

def bridge(k):
    """First-floor walk from the house round to the tower, with a flight down into the court."""
    fl = faces(all=PLK_R, sides=TIM_R, bottom=PLK); group(); Z0 = UP - SL; inf = D('cloth_saffron' if k == 0 else 'cloth_woad')
    B(-224, 208, Z0, 48, 288, UP, fl); B(-48, 144, Z0, 48, 208, UP, faces(all=PLK, sides=TIM_R))
    rail(-224, 285, 48, 285, UP, PLK); rail(-224, 211, -48, 211, UP, inf); rail(-45, 144, -45, 211, UP); rail(45, 144, 45, 208, UP, inf)
    for x, y in ((-140, 280), (-140, 216), (-40, 280), (40, 280)): B(x - 6, y - 6, 0, x + 6, y + 6, Z0, TIM); B(x - 9, y - 9, 0, x + 9, y + 9, 8, RIM)
    group(); stairs(264, 48, 212, 284, UP, faces(all=ASH, top=RIM))
    # sloping kerbs beside the flight
    for y0, y1 in ((204, 212), (284, 292)):
        H([(268, y0, 0), (268, y1, 0), (48, y1, 0), (48, y0, 0), (268, y0, 30), (268, y1, 30), (48, y1, UP + 34), (48, y0, UP + 34)], faces(all=ASH, top=RIM))
        a, b = rbox((48, y0, 0), (264, y1, 100)); boxes.append((a, b)); prev.append(('box', a, b, None))
    lantern(-90, 296, 112, bright=70)

def court(k):
    """North-east (Red) or south-west (Blue) court."""
    red = k == 0; A, B2, C = ('madder', 'saffron', 'rose') if red else ('indigo', 'woad', 'weld'); dy = ('madder', 'saffron', 'madder') if red else ('indigo', 'weld', 'woad')
    for x, y, c1 in ((392, 392, dy[0]), (548, 392, dy[1]), (392, 548, dy[1]), (704, 200, dy[2]), (560, 130, dy[0])): vat(x, y, c1)
    line('y', 330, 634, 250 - 26, (A, None, B2) if red else (A, B2, None)); line('x', 480, 800, 270, (B2, A, None, C) if red else (B2, None, A, C))
    line('y', 470, 700, 700, (C, A) if red else (C, B2))
    # drying shed against the north wall
    group()
    for x in (288, 432, 576): B(x - 6, 636, 0, x + 6, 648, 128, TIM)
    B(276, 632, 128, 588, 640, 138, TIM_R)
    H([(268, 624, 128), (596, 624, 128), (596, 768, 158), (268, 768, 158), (268, 624, 136), (596, 624, 136), (596, 768, 166), (268, 768, 166)], faces(all=PLK, top=ROOF))
    prop('props/cs_italy/it_mkt_table2', 350, 724, 0, 90); prop('props/cs_militia/shelves_wood', 500, 748, 0, 90); clip(260, 620, 166, 600, 776, 992)
    light(432, 690, 110, 70)
    # stub wall that breaks the long view behind the house
    group(); B(0, 656, 0, 20, 768, 176, faces(all=CLAY, top=RIM)); clip(0, 656, 176, 20, 768, 992)
    prop('props/de_dust/grainbasket01b', -20, 742, 0); prop('props/de_dust/grainbasket01a', 44, 738, 0, 60)
    # bales, crates and jars used as cover
    bales(90, 420, (A, 'raw', B2, C)); bales(790, 330, ('raw', A, C), 1)
    prop('props/de_dust/du_crate_64x64', -178, 610, 32, 8)
    prop('props/de_dust/grainbasket01b', 640, 480, 0); prop('props/de_dust/grainbasket01a', 470, 470, 0); prop('props/de_dust/grainbasket01b', 640, 330, 0)
    prop('props/de_inferno/bushgreensmall', 836, 740, 0); prop('props/de_inferno/pot_big', 188, 730, 0)
    for x, y, s, c1 in ((470, 460, 150, 0), (320, 450, 110, 0), (620, 260, 170, 0), (470, 320, 120, 1), (760, 420, 130, 0), (180, 340, 120, 1), (-120, 420, 130, 0), (80, 600, 120, 0)):
        stain((A, 'saffron')[c1] if red else ('indigo', 'saffron')[c1], x, y, s)
    group(); sign('sign_red' if red else 'sign_blue', 300, 767, 176, 's', 128, 32)

def lane(k):
    """West (k=0) or east (k=1) approach between spawn and tower."""
    group(); B(-816, -120, 0, -800, 120, ROOFZ, faces(all=CLAY, top=RIM), True); clip(-824, -128, ROOFZ, -792, 128, 992)
    cloth('y', -104, 104, -795, 120, 250, 'raw' if k else 'weld', 20, 3)
    A = ('madder', 'raw', 'saffron') if k == 0 else ('indigo', 'raw', 'woad')
    bales(-470, 20, A); prop('props/de_dust/du_crate_64x64', -330, -84, 32, 12); prop('props/cs_militia/crate_extrasmallmill', -332, -140, 0, 30); prop('props/de_dust/stoneblocks48', -610, -96, 0, 20)
    stain('madder' if k == 0 else 'indigo', -420, -20, 120)

def spawn(k):
    team = 't' if k == 0 else 'ct'; pl = ROSE if k == 0 else LIME; x0, x1 = -X1, -X0
    group()
    wall('y', x1, x1 + 16, -Y1, Y1, 0, ROOFZ, [(544, 656, 0, 120), (-656, -544, 0, 120), (-48, 48, 0, 112)], pl, TIM)
    for y in (-60, 48): B(-992, y, 0, x1, y + 12, 176, pl)               # porch: with the baffle outside it blocks every view in
    for s in (1, -1):                                                    # hall side walls, one door each
        a = (320, 336) if s > 0 else (-336, -320); wall('x', *a, x0, x1, 0, 176, [(x0 + 48, x0 + 144, 0, 108)], pl, TIM)
    B(x0, -336, 176, x1, 336, 192, faces(all=pl, bottom=PLK, top=ROOF), True); clip(x0, -344, 192, x1, 344, 992); clip(x1 - 8, -Y1, ROOFZ, x1 + 24, Y1, 992)
    for y in range(-240, 241, 120): B(x0, y - 5, 162, x1, y + 5, 176, TIM_R, solid=False)
    for y in (-200, 0, 200): lantern(-1090, y, 146, bright=260)
    c1 = ('madder', 'saffron', 'rose') if k == 0 else ('indigo', 'woad', 'raw')
    for i, y in enumerate((-200, 0, 200)): cloth('y', y - 60, y + 60, x0 + 8, 60, 160, c1[i])
    prop('props/cs_italy/it_mkt_table1', -930, 250, 0, 180); prop('props/cs_militia/shelves_wood', -916, -240, 0, 180)
    prop('props/cs_militia/wood_bench', -1010, 306, 0, 0); prop('props/cs_militia/wood_bench', -1010, -306, 0, 0)
    for s in (1, -1):                                                    # small side yards
        prop('props/de_inferno/pot_big', -940, s * 730 if s > 0 else -730, 0); prop('props/de_inferno/pot_big', -1236, s * 724, 0); prop('props/de_inferno/bushgreensmall', -930, s * 380, 0)
        prop('props/de_dust/du_crate_64x64', -1000, s * 372, 32, 5); light(-1090, s * 540, 150, 40)
    for y in (-180, -60, 60, 180):
        for x in (-1232, -1168, -1104, -1040): ent('info_player_terrorist' if F * -1 < 0 else 'info_player_counterterrorist', x, y, 4, angles=(0, 0 if F > 0 else 180, 0)); prev.append(('spawn_' + team, rot((x, y, 0)), rot((x, y, 0)), None))
    e = m.ent('func_buyzone', TeamNum=2 if F > 0 else 3); a, b = rbox((x0, -Y1, 0), (x1, Y1, 170)); m.add(box(a, b, TRIG), e)

def half(k):
    global F; F = -1 if k else 1
    spawn(k); lane(k); house(k); bridge(k); court(k)
    F = 1

# ------------------------------------------------------------------ shared centre, ground, edges
def tower():
    group(); O = 144; op = lambda s: [(-96, 96, 0, 108)] + s
    win = [(-104, -48, UP + 36, UP + 100, TEAL, 0), (48, 104, UP + 36, UP + 100, TEAL, 0)]
    for sg, sh in ((1, RED), (-1, TEAL)):
        c = (O - 16, O) if sg > 0 else (-O, -O + 16)
        wall('x', *c, -O, O, 0, ROOFZ, op([(-32, 32, UP, UP + 104)]), LIME, TIM)
        wall('y', *c, -O + 16, O - 16, 0, ROOFZ, op([(w[0], w[1], w[2], w[3]) for w in win]), LIME, TIM)
    for sx in (1, -1):                                                   # chunky corner piers under the arcade
        for sy in (1, -1): a = sorted((sx * 96, sx * 150)); b = sorted((sy * 96, sy * 150)); B(a[0], b[0], 0, a[1], b[1], 40, faces(all=ASH, top=RIM)); B(a[0], b[0], 40, sorted((sx * 96, sx * 146))[1] if sx > 0 else a[1], b[1], 44, RIM, solid=False)
    B(-48, -48, 0, 48, 48, UP - SL, BRICK, True); B(-32, -32, UP, 32, 32, ROOFZ, BRICK, True)
    B(-54, -54, 0, 54, 54, 10, RIM, solid=False)
    B(-O + 16, -O + 16, UP - SL, O - 16, O - 16, UP, faces(all=PLK, top=PLK), True)
    B(-O - 3, -O - 3, UP - SL - 2, O + 3, -O, UP - 2, D('tile_warm', scale=.125), solid=False); B(-O - 3, O, UP - SL - 2, O + 3, O + 3, UP - 2, D('tile_cool', scale=.125), solid=False)
    B(-O - 3, -O, UP - SL - 2, -O, O, UP - 2, D('tile_warm', scale=.125), solid=False); B(O, -O, UP - SL - 2, O + 3, O, UP - 2, D('tile_cool', scale=.125), solid=False)
    B(-O, -O, ROOFZ, O, O, ROOFZ + 8, PLK, True)
    group(); e = O + 18
    poly([(-e, -e), (e, -e), (e, e), (-e, e)], ROOFZ + 8, ROOFZ + 110, faces(all=ROOF, bottom=PLK), [(-30, -30), (30, -30), (30, 30), (-30, 30)])
    B(-24, -24, ROOFZ + 100, 24, 24, ROOFZ + 176, BRICK); B(-29, -29, ROOFZ + 164, 29, 29, ROOFZ + 172, RIM)
    clip(-e, -e, ROOFZ + 8, e, e, 992)
    m.ent('env_smokestack', origin=(0, 0, ROOFZ + 178), InitialState=1, BaseSpread=8, SpreadSpeed=9, Speed=34, StartSize=12, EndSize=54, Rate=7, JetLength=260, WindAngle=30, WindSpeed=16, twist=8, SmokeMaterial='particle/SmokeStack.vmt', rendercolor='190 176 168', renderamt=90)
    for x, y in ((90, 0), (-90, 0)): light(x, y, 108, 170); light(x, y, UP + 92, 230)
    prop('props/cs_italy/it_lantern1', 90, 0, UP + 114, solid=0); prop('props/cs_italy/it_lantern1', -90, 0, UP + 114, solid=0)
    for x, y, c1 in ((104, 104, 'madder'), (-104, -104, 'indigo')):       # pigment jars upstairs, out of the doorways
        prop('props/de_dust/grainbasket01b', x, y, UP); prop('props/de_dust/grainbasket01a', x - 32 * (1 if x > 0 else -1), y + 6 * (1 if y > 0 else -1), UP)
    group(); sign('sign_tower', -147, 0, 150, 'w'); sign('sign_tower', 147, 0, 150, 'e')

def ground():
    zones = [(-720, 176, -240, 656, BRICK), (240, -656, 720, -176, BRICK), (-1280, -336, -880, 336, PLK), (880, -336, 1280, 336, PLK), (-144, -144, 144, 144, BRICK),
             (-1280, -768, -880, 768, EARTH), (880, -768, 1280, 768, EARTH)]
    xs = sorted({-X1, X1} | {v for z in zones for v in (z[0], z[2])}); ys = sorted({-Y1, Y1} | {v for z in zones for v in (z[1], z[3])}); out = []
    for y0, y1 in zip(ys, ys[1:]):
        run = None
        for x0, x1 in zip(xs, xs[1:]):
            mt = next((z[4] for z in zones if z[0] <= x0 and x1 <= z[2] and z[1] <= y0 and y1 <= z[3]), PAVE)
            if run and run[2] is mt: run[1] = x1
            else: run = [x0, x1, mt]; out.append((run, y0, y1))
    return [m.add(box((r[0], y0, -16), (r[1], y1, 0), faces(all=NODRAW, top=r[2]))) for r, y0, y1 in out]

def edges():
    """Perimeter wall, unreachable houses behind it, sky."""
    group(); T = 16; f = faces(all=ASH, top=RIM); H1 = 288
    for a in ((-X1 - T, -Y1 - T, X1 + T, -Y1), (-X1 - T, Y1, X1 + T, Y1 + T), (-X1 - T, -Y1, -X1, Y1), (X1, -Y1, X1 + T, Y1)):
        B(a[0], a[1], -16, a[2], a[3], H1, f, True, tag='edge')
        clip(a[0], a[1], H1, a[2], a[3], 992)
    E, S = 256, 16; ox, oy = X1 + E, Y1 + E
    def block(x0, y0, x1, y1):
        h = rnd.choice((336, 376, 424, 472, 528)); mt = rnd.choice((SAF, IND, LIME, ROSE, CLAY, CLAY, LIME)); group()
        B(x0, y0, -16, x1, y1, h, faces(all=mt, top=ROOF), solid=False); B(x0 - 5, y0 - 5, h, x1 + 5, y1 + 5, h + 10, RIM, solid=False)
        inner = [('y', y0, -1)] if y0 > 0 and y0 >= Y1 else [('y', y1, 1)] if y1 <= -Y1 else [('x', x0, -1)] if x0 >= X1 else [('x', x1, 1)]
        for ax, c, s in inner:
            lo, hi = (x0, x1) if ax == 'y' else (y0, y1); n = max(1, int((hi - lo) // 100))
            for z in range(310, h - 70, 84):
                for i in range(n):
                    if rnd.random() < .22: continue
                    p = lo + (hi - lo) * (i + .5) / n; w = Tex('dyeworks/farwindow', scale=.375, align='face')
                    q0, q1 = (c, c + s * 2) if s > 0 else (c - 2, c)
                    a, b = ((p - 24, q0, z), (p + 24, q1, z + 60)) if ax == 'y' else ((q0, p - 24, z), (q1, p + 24, z + 60))
                    sol = box(a, b, w)
                    for sd in sol.sides:
                        if abs(sd.normal[2]) < .5: sd.tu = (48 / 128, -min(dot(pp, sd.u) for pp in sd.poly) * 128 / 48); sd.tv = (60 / 128, (z + 60) * 128 / 60)
                    m.add(sol, cur)
                    col = rnd.choice((TEAL, RED)); 
                    for t0 in (p - 40, p + 25): m.add(box(*(((t0, q0, z), (t0 + 15, q1, z + 60)) if ax == 'y' else ((q0, t0, z), (q1, t0 + 15, z + 60))), col), cur)
        if rnd.random() < .5: cx, cy = (x0 + x1) / 2 + rnd.uniform(-40, 40), (y0 + y1) / 2; B(cx - 16, cy - 16, h, cx + 16, cy + 16, h + 56, BRICK, solid=False)
    for s in (1, -1):
        x = -ox + 40
        while x < ox - 60:
            w = min(rnd.choice((224, 288, 336, 400)), ox - 40 - x)
            block(x, *( (Y1 + 40, x + w, oy - 40) if s > 0 else (-oy + 40, x + w, -Y1 - 40))) if w > 90 else None
            x += w + rnd.choice((12, 12, 60))
        y = -Y1 + 8
        while y < Y1 - 60:
            w = min(rnd.choice((224, 288, 336)), Y1 - 8 - y)
            block(*((X1 + 40, y, ox - 40, y + w) if s > 0 else (-ox + 40, y, -X1 - 40, y + w))) if w > 90 else None
            y += w + 12
    zt = 1008
    m.add(box((-ox, -oy, -32), (ox, oy, -16), NODRAW)); m.add(box((-ox, -oy, zt), (ox, oy, zt + S), SKY))
    for a in ((-ox - S, -oy - S, ox + S, -oy), (-ox - S, oy, ox + S, oy + S), (-ox - S, -oy, -ox, oy), (ox, -oy, ox + S, oy)): m.add(box((a[0], a[1], -32), (a[2], a[3], zt + S), SKY))
    clip(-X1, -Y1, 992, X1, Y1, 1008)

def env():
    pitch, yaw = -44, 118
    m.ent('light_environment', origin=(0, 0, 900), pitch=pitch, angles=(pitch, yaw, 0), _light='255 226 178 560', _ambient='168 188 218 230', _lightHDR='-1 -1 -1 1', _ambientHDR='-1 -1 -1 1', _lightscaleHDR=1, _ambientscaleHDR=1, SunSpreadAngle=2)
    m.ent('env_sun', origin=(0, 64, 900), angles=(0, yaw, 0), pitch=pitch, use_angles=1, rendercolor='255 232 190', size=16, overlaysize=-1, material='sprites/light_glow02_add_noz', overlaymaterial='sprites/light_glow02_add_noz', HDRColorScale=1, overlaycolor='0 0 0')
    m.ent('shadow_control', origin=(64, 0, 900), angles=(-pitch, yaw, 0), color='74 66 62', distance=75, disableallshadows=0)
    m.ent('env_fog_controller', origin=(-64, 0, 900), fogenable=1, fogstart=1200, fogend=9000, fogcolor='206 198 186', fogcolor2='206 198 186', fogblend=0, fogdir='1 0 0', farz=-1, use_angles=0, fogmaxdensity=.4, angles='0 0 0')
    m.ent('env_soundscape', origin=(0, 0, 500), soundscape='italy.outdoors', radius=-1, StartDisabled=0)
    for s in (1, -1):
        for z in (90, UP + 90): m.ent('env_soundscape', origin=(-480 * s, 400 * s, z), soundscape='italy.indoor', radius=250, StartDisabled=0)
        for c in ((-1100, 0, 70), (-1100, 540, 80), (-600, 0, 80), (-300, 480, 70), (-650, 460, 70), (-300, 400, UP + 64), (-620, 460, UP + 64), (470, 460, 90), (620, 200, 90), (-60, 440, 80)): m.ent('env_cubemap', origin=(c[0] * s, c[1] * s, c[2]), cubemapsize=0)
    m.ent('env_cubemap', origin=(0, 88, 70), cubemapsize=0); m.ent('env_cubemap', origin=(88, 0, UP + 64), cubemapsize=0)
    m.ent('info_map_parameters', origin=(0, -64, 900), bombradius=500, buying=0)
    m.ent('env_tonemap_controller', targetname='tonemap', origin=(0, 64, 932)); la = m.ent('logic_auto', origin=(0, 96, 932), spawnflags=1)
    la.outputs += [('OnMapSpawn', 'tonemap,SetAutoExposureMax,1.7,0,-1'), ('OnMapSpawn', 'tonemap,SetAutoExposureMin,0.7,0,-1'), ('OnMapSpawn', 'tonemap,SetBloomScale,0.3,0,-1')]

# ------------------------------------------------------------------ checks
def hit(p, q):
    """Does the segment p-q hit any solid box?"""
    d = vsub(q, p)
    for a, b in boxes:
        t0, t1 = 0., 1.
        for i in range(3):
            if abs(d[i]) < 1e-9:
                if p[i] <= a[i] or p[i] >= b[i]: t0 = 2; break
            else:
                u, v = (a[i] - p[i]) / d[i], (b[i] - p[i]) / d[i]
                if u > v: u, v = v, u
                t0, t1 = max(t0, u), min(t1, v)
                if t0 >= t1: break
        if t0 < t1: return True
    return False
def free(x, y, z, r=17, h=72): return not any(a[0] < x + r and b[0] > x - r and a[1] < y + r and b[1] > y - r and a[2] < z + h and b[2] > z + 1 for a, b in boxes)
def check():
    sp = [tuple(float(v) for v in e.kv['origin'].split()) for e in m.ents if e.kv['classname'].startswith('info_player')]
    bad = [p for p in sp if not free(p[0], p[1], 1)]; seen = {}
    for x in range(-864, 865, 32):
        for y in range(-752, 753, 32):
            for z in (0, UP):
                if not free(x, y, z) or (z and not any(a[0] <= x <= b[0] and a[1] <= y <= b[1] and b[2] == UP for a, b in boxes)): continue
                for s in sp:
                    if s[0] < 0 and x > -792 and not hit((x, y, z + 64), (s[0], s[1], 48)): seen.setdefault((x, y, z), []).append(s[:2])
    print(f'{len(sp)} spawns, {len(bad)} blocked; places in the field that can see a T spawn point: {len(seen)}')
    for k, v in list(seen.items())[::max(1, len(seen) // 12)]: print('   ', k, 'sees', v[:3])
    # longest open sightline between standing eyes at ground level
    pts = [(x, y, 64) for x in range(-864, 865, 64) for y in range(-752, 753, 47) if free(x, y, 0)]; best = max(((vlen(vsub(p, q)), p, q) for i, p in enumerate(pts) for q in pts[i + 1:] if vlen(vsub(p, q)) > 1050 and not hit(p, q)), default=None)
    print('longest sightline (ignoring cloth and props):', best)

def preview(path):
    from PIL import Image, ImageDraw
    k = .5; im = Image.new('RGB', (int(2 * X1 * k) + 40, 2 * (int(2 * Y1 * k) + 40)), (30, 30, 34)); d = ImageDraw.Draw(im); CC = dict(madder='#b02020', saffron='#e0a020', rose='#d05070', indigo='#2838a0', woad='#4088c0', weld='#90a030', raw='#d8c8a8')
    for lvl in (0, 1):
        T = lambda x, y: ((x + X1) * k + 20, (Y1 - y) * k + 20 + lvl * im.height // 2); d.rectangle((*T(-X1, Y1), *T(X1, -Y1)), fill='#8a7c68' if not lvl else '#3c3a38')
        for tag, a, b, c in prev:
            z0, z1 = (0, 128) if not lvl else (UP - 1, 272)
            if tag.startswith('spawn'): lvl or d.ellipse((T(a[0], a[1])[0] - 3, T(a[0], a[1])[1] - 3, T(a[0], a[1])[0] + 3, T(a[0], a[1])[1] + 3), fill='#ff9030' if tag == 'spawn_t' else '#40a0ff'); continue
            if a[2] >= z1 or (b[2] <= z0 and tag != 'prop') or (tag == 'prop' and (a[2] >= UP) != bool(lvl)): continue
            if tag == 'prop': d.rectangle((T(a[0], a[1])[0] - 4, T(a[0], a[1])[1] - 4, T(a[0], a[1])[0] + 4, T(a[0], a[1])[1] + 4), outline='#40d060'); continue
            col = CC[c] if tag in ('cloth', 'vat') else '#7090c0' if tag == 'stair' else ('#a08860' if b[2] <= UP + 1 else '#e8e0d0') if lvl else ('#606060' if a[2] > 72 else '#e8e0d0' if b[2] > 72 else '#c0a070')
            if not lvl and a[2] > 72 and tag == 'box' and b[0] - a[0] > 60 and b[1] - a[1] > 60: continue
            d.rectangle((*T(a[0], b[1]), *T(b[0], a[1])), fill=col)
    im.save(path)

def radar():
    """Draw the radar / overview plan straight from the geometry (2.75 units per pixel, 1024 px)."""
    from PIL import Image, ImageDraw
    sys.path.insert(0, os.path.join(HERE, 'tools')); import vtf
    S, sc = 2, 2.75; n = 1024 * S; im = Image.new('RGBA', (n, n), (0, 0, 0, 0)); d = ImageDraw.Draw(im); T = lambda x, y: ((x + 1408) / sc * S, (1408 - y) / sc * S)
    R4 = lambda a, b, **k: d.rectangle((*T(a[0], b[1]), *T(b[0], a[1])), **k); CC = dict(madder=(190, 40, 36), saffron=(224, 154, 34), rose=(210, 90, 112), indigo=(52, 66, 170), woad=(74, 142, 196), weld=(150, 166, 54), raw=(220, 206, 176))
    R4((-X1, -Y1), (X1, Y1), fill=(122, 110, 92, 235))
    for s, c in ((1, (150, 92, 84, 235)), (-1, (150, 146, 134, 235))): R4(*((-X1, -320), (-X0, 320)) if s > 0 else ((X0, -320), (X1, 320)), fill=c)
    R4((-736, 160), (-224, 672), fill=(176, 122, 62, 240)); R4((224, -672), (736, -160), fill=(84, 108, 146, 240)); R4((-144, -144), (144, 144), fill=(186, 176, 154, 240))
    for tag, a, b, c in sorted(prev, key=lambda p: p[2][2]):
        if tag == 'stair': R4(a, b, fill=(214, 206, 186, 255))
        elif tag in ('vat', 'cloth'): R4((a[0] - (2 if tag == 'cloth' else 0), a[1] - (2 if tag == 'cloth' else 0)), (b[0] + (2 if tag == 'cloth' else 0), b[1] + (2 if tag == 'cloth' else 0)), fill=CC[c] + (255,))
        elif tag in ('box', 'edge') and a[2] < 40 and b[2] > 90: R4(a, b, fill=(38, 32, 28, 255))
        elif tag == 'box' and a[2] < 40 and b[2] > 24: R4(a, b, fill=(86, 72, 56, 255))
        elif tag == 'box' and b[2] == UP and max(abs(a[0]), abs(b[0])) <= 224: R4(a, b, fill=(156, 122, 82, 255), outline=(60, 44, 30, 255), width=2)
    im = im.resize((1024, 1024), Image.LANCZOS); im.save(os.path.join(OUT, 'radar.png')); o = os.path.join(HERE, 'content/materials/overviews/')
    vtf.write(im, o + NAME + '_radar.vtf', True, True); vtf.write(im.resize((512, 512), Image.LANCZOS), o + NAME + '.vtf', True, True)
    for nm, extra in ((NAME, ''), (NAME + '_radar', '\t"$vertexcolor" "1"\n')):
        open(o + nm + '.vmt', 'w').write('"UnlitGeneric"\n{\n\t"$translucent" "1"\n\t"$basetexture" "overviews/' + nm + '"\n\t"$vertexalpha" "1"\n' + extra + '\t"$no_fullbright" "1"\n\t"$ignorez" "1"\n}\n')
    open(os.path.join(HERE, 'content/resource/overviews', NAME + '.txt'), 'w').write(f'"{NAME}"\n{{\n\t"material"\t"overviews/{NAME}"\n\t"pos_x"\t"-1408"\n\t"pos_y"\t"1408"\n\t"scale"\t"{sc}"\n\t"rotate"\t"0"\n\t"zoom"\t"1.0"\n}}\n')

gsides = ground(); half(0); half(1); tower(); edges(); env()
for col, (x, y), s in stains:
    sd = [t for g in gsides for t in g.sides if t.normal[2] > .5 and min(p[0] for p in t.poly) < x + s / 2 and max(p[0] for p in t.poly) > x - s / 2 and min(p[1] for p in t.poly) < y + s / 2 and max(p[1] for p in t.poly) > y - s / 2]
    a = rnd.uniform(0, 6.28); m.overlay('dyeworks/stain_' + col, sd, (x, y, 0), (0, 0, 1), (math.cos(a), math.sin(a), 0), s, s)
m.ents = [e for e in m.ents if e.solids or not (e.kv['classname'] == 'func_detail')]
m.write(os.path.join(OUT, NAME + '.vmf')); print(sum(1 for _ in m.all_solids()), 'solids,', len(m.ents), 'entities')
if '--check' in sys.argv: check(); preview(os.path.join(OUT, 'layout.png'))
if '--radar' in sys.argv: radar()
