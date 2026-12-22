#!/usr/bin/env python3
"""dm_perihelion generator:  generate.py OUT.vmf [--grey]

Axes: +x east, +y north. The core is 2000 x 1500 around the origin, the ring 3400 x 2600.
Lodge NW, diner/garage SE, pool deck NE (raised), service alley SW, sunken plaza between them.
All dimensions live in this file; change one, rebuild, and everything that touches it follows.
"""
import math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'tools'))
from vmf import *

GREY = '--grey' in sys.argv

# ------------------------------------------------------------------ levels
BASE = -160            # underside of the ground
PLAZA, DECK = -64, 48
FF = 136               # floor to floor
SLAB = 12
CEIL = FF - SLAB       # ground floor ceiling
UCEIL = FF + 120       # upper floor ceiling
ROOF = UCEIL + 16
SKY = 1024
DOOR = 108             # door head height
CX, CY = 1000, 750     # core half size
RX, RY = 1700, 1300    # ring half size
WALLH = 208            # core boundary wall

# ----------------------------------------------------------------- palette
GREY_LM = dict(ground=32, cliff=64)
KEYS = 'ground plaza deck side lodge lodge_in lodge_floor diner diner_in diner_floor garage roof core_wall block cover step car pylon gate cliff pool'.split()


FLOORS = {'terrazzo_lobby': (-624, -104, -416, 172), 'checker_kitchen': (-624, 172, -416, 308), 'carpet_orbit': (-624, 308, -416, 544), 'carpet_teal': (-416, 356, -176, 544), 'garage_floor': (176, -560, 440, -352)}


def R(m, s=.25, lm=16, align='world', **k): return Tex(m if '/' in m else 'perihelion/' + m, s, lm, align, **k)


if GREY:
    P = {k: Tex('perihelion/grey/' + k, 0.25, GREY_LM.get(k, 16), 'face' if k in ('car', 'pylon') else 'world') for k in KEYS}
    P.update({k: P['ground'] for k in FLOORS}, paver=P['ground'], asphalt=P['ground'], yard=P['ground'], garden=P['ground'], cabin=P['block'], rock=P['cliff'])
else:                                                     # lodge_*, diner* are resolved room by room in paint()
    P = dict(ground=R('sand', .5, 32), paver=R('paver_sand'), asphalt=R('asphalt', .5, 32), yard=R('concrete_warm', .25), garden=R('sand', .25), plaza=R('plaza_sunburst', .25), deck=R('terrazzo_deck'),
             side=R('concrete_warm'), lodge=R('stucco_teal', .5), diner=R('stucco_coral', .5), garage=R('corr_mustard'), roof=R('stucco_sand', .5, 32), core_wall=R('block_adobe'), block=R('block_plum'),
             cabin=R('stucco_pink', .5), cover=R('stucco_orange'), step=R('trim_cream'), car=R('rail_body', shift=(0, -86)), pylon=R('concrete_warm'), gate=R('gate'), cliff=R('nature/rockwall009b', .5, 32), rock=R('nature/rockwall009b', .4, 32),
             pool=R('tile_pool'), **{k: R(k) for k in FLOORS}, **{k: R('_' + k) for k in ('lodge_in', 'lodge_floor', 'diner_in', 'diner_floor')})

M = Map(skyname='perihelion', maxpropscreenwidth='-1', detailvbsp='detail.vbsp', detailmaterial='detail/detailsprites')


# ----------------------------------------------------------------- helpers
class Ground:
    """Paint rectangles of floor height; later ones win. Builds one sealed set of columns."""
    def __init__(self): self.r = []
    def rect(self, x0, y0, x1, y1, z, mat): self.r.append((min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1), z, mat))
    def at(self, x, y):
        for r in reversed(self.r):
            if r[0] <= x <= r[2] and r[1] <= y <= r[3]: return r[4]
        return None
    def build(self, side):
        xs = sorted({v for r in self.r for v in (r[0], r[2])}); ys = sorted({v for r in self.r for v in (r[1], r[3])})
        g = {}
        for i in range(len(xs) - 1):
            for j in range(len(ys) - 1):
                mx, my = (xs[i] + xs[i + 1]) / 2, (ys[j] + ys[j + 1]) / 2
                for r in reversed(self.r):
                    if r[0] < mx < r[2] and r[1] < my < r[3]: g[i, j] = (r[4], r[5]); break
        out, done = [], set()
        for (i, j), k in sorted(g.items()):
            if (i, j) in done: continue
            a = i
            while g.get((a + 1, j)) == k and (a + 1, j) not in done: a += 1
            b = j
            while all(g.get((q, b + 1)) == k and (q, b + 1) not in done for q in range(i, a + 1)): b += 1
            done |= {(p, q) for p in range(i, a + 1) for q in range(j, b + 1)}
            out.append(box(xs[i], ys[j], BASE, xs[a + 1], ys[b + 1], k[0], mats(side if GREY or k[1] != 'ground' else P['rock'], top=P[k[1]], bottom=NODRAW)))
        return out


def stairs(x0, y0, x1, y1, zlo, zhi, d, mat, rise=8, solid=True):
    """Steps rising towards d; the last tread is level with zhi. A clip wedge smooths movement and nav."""
    n = max(1, round((zhi - zlo) / rise)); h = (zhi - zlo) / n
    ax = 0 if d in 'ew' else 1
    a, b = (x0, x1) if ax == 0 else (y0, y1)
    if d in 'ws': a, b = b, a
    s = (b - a) / n
    out = []
    for i in range(n):
        lo, hi = a + s * i, a + s * (i + 1)
        zb = zlo if solid else max(zlo, zlo + h * i - 12)
        out.append(box(lo, y0, zb, hi, y1, zlo + h * (i + 1), mat) if ax == 0 else box(x0, lo, zb, x1, hi, zlo + h * (i + 1), mat))
    M.detail(out)
    c0, c1 = sorted((a - s, b - s))
    M.add(ramp(*((c0, y0, c1, y1) if ax == 0 else (x0, c0, x1, c1)), zlo, zlo, zhi, d, CLIP))


def ring_wall(cx, cy, r0, r1, z0, z1, mat, n, holes, inner=None):
    out = []
    for i in range(n):
        spans = [(z0, z1)]
        for lo, hi in holes.get(i, ()):
            spans = [q for s in spans for q in ((s[0], min(s[1], lo)), (max(s[0], hi), s[1])) if q[1] - q[0] > 0.5]
        t0, t1 = (math.radians(360.0 * k / n) for k in (i, i + 1))
        q = [(cx + r * math.cos(t), cy + r * math.sin(t)) for r, t in ((r0, t0), (r1, t0), (r1, t1), (r0, t1))]
        tm = math.radians(360.0 * (i + .5) / n)
        pk = mat if inner is None else (lambda nr, tm=tm: inner if nr[0] * math.cos(tm) + nr[1] * math.sin(tm) < -.7 else mat)
        out += [prism(q, lo, hi, pk) for lo, hi in spans]
    return out


def beam(p0, p1, w, h, mat):
    """Square beam between two points: w wide, h deep, top face runs through p0-p1."""
    d = norm(sub(p1, p0)); u = norm(cross((0, 0, 1), d)); v = cross(d, u)
    q = [add(mul(u, a), mul(v, b)) for a, b in ((-w / 2, -h), (w / 2, -h), (w / 2, 0), (-w / 2, 0))]
    A, B = [add(p0, k) for k in q], [add(p1, k) for k in q]
    return Solid([A, B[::-1]] + [[A[i], A[(i + 1) % 4], B[(i + 1) % 4], B[i]] for i in range(4)], mat)


def rail(x0, y0, x1, y1, z, h=38, mat=None):
    if not GREY: mat = mat or R('tile_pool_wave' if z == DECK else 'stucco_mint' if x0 < 0 else 'stucco_orange', .5 if z != DECK else .125)
    M.detail(box(x0, y0, z, x1, y1, z + h, mat or P['side']))
    if not GREY and h == 38: M.detail(box(x0 - 1, y0 - 1, z + h, x1 + 1, y1 + 1, z + h + 3, R('trim_cream')))


KIND = {(-860, -520): 'crate', (-780, -565): 'crate', (-300, 80): 'ice', (-300, 118): 'vending', (-600, 520): 'bed', (-440, 530): 'drawers', (-350, 530): 'bed', (-604, 285): 'washer', (-440, 286): 'washer', (-500, 101): 'sofa', (-596, 230): 'bed', (-600, 500): 'bed',
        (-200, 520): 'drawers', (210, -455): 'toolchest', (400, -470): 'toolchest', (500, -420): 'counter', (480, -540): 'cabinet', (474, -300): 'crate', (490, -30): 'round', (150, 1090): 'stock', (-560, 1000): 'stock', (860, 1080): 'stock',
        (1250, 1050): 'stock', (-1330, 160): 'car', (-1250, -120): 'car', (-1200, 860): 'car', (-1400, -600): 'crate', (1436, 180): 'truck', (1300, -350): 'truck', (1220, -900): 'truck', (1250, 620): 'crate', (1600, -150): 'crate',
        (-800, -1130): 'rock', (-150, -1120): 'rock', (520, -1140): 'rock', (620, -880): 'rock', (-1250, -870): 'rock', (-480, -870): 'rock', (100, -880): 'rock', (200, 560): 'lounger', (860, 560): 'booth', (-820, -300): 'kiosk', (820, 285): 'kiosk', (-723, 222): 'screen', (-310, 205): 'screen', (723, -250): 'screen', (715, 218): 'screen', (657, 175): 'screen', (716, 354): 'booth', (560, -201): "screen", (679, -200): 'screen', (-706, -368): 'booth', (-715, -218): 'screen', (-60, 600): 'planter'}
CARS = [('car001a_hatchback', 28), ('car002a', 24), ('car003a', 23), ('car004a', 25), ('car005a', 26)]
PROPS = []


def prop(model, x, y, z, yaw=0, solid=0, **kv):
    if GREY: return
    PROPS.append(M.ent('prop_static', (x, y, z), (0, yaw, 0), model=f'models/{model}.mdl', solid='6' if solid else '0', skin='0', fademindist='-1', fadescale='1', **kv))


def cover(x, y, z, lx, ly, h, yaw=0, mat=None, kind=None):
    B = lambda a, b, c, d, e, f, m: box(x + a, y + b, z + c, x + d, y + e, z + f, m)
    X, Y = lx / 2, ly / 2; pr = []
    if GREY or mat: s = [B(-X, -Y, 0, X, Y, h, mat or P['cover'])]
    else:
        core = abs(x) < CX and abs(y) < CY
        kind = kind or KIND.get((x, y)) or ('planter' if z in (PLAZA, DECK) or (core and x < -640) or (core and y > -330 and x < 640) else 'crate')
        k = int(abs(x * 7 + y * 3)) % 3; rnd = ('crate', 'crate_teal', 'crate_red')
        if kind == 'crate':
            nx, ny = max(1, round(lx / h)), max(1, round(ly / h))
            s = [fitted(B(-X + lx * i / nx, -Y + ly * j / ny, 0, -X + lx * (i + 1) / nx, -Y + ly * (j + 1) / ny, h, 'x'), 'perihelion/' + rnd[(k + i + j) % 3]) for i in range(nx) for j in range(ny)]
        elif kind == 'planter':
            c = R(('stucco_teal', 'stucco_coral', 'stucco_mustard')[k] if z == PLAZA else 'stucco_mint' if x < 0 else 'stucco_orange')
            s = [B(-X + 3, -Y + 3, 0, X - 3, Y - 3, h - 8, c), B(-X, -Y, h - 8, X, Y, h, mats(R('trim_cream'), top=R('sand')))]
            if max(lx, ly) >= 90: pr = [('props/de_inferno/cactus2', (X - 14) * (lx >= ly), (Y - 14) * (ly > lx), h, 40)]
        elif kind == 'bed':
            t = .55 * h; ax = lx >= ly
            s = [B(-X, -Y, 0, X, Y, t, R('panel_walnut')), B(-X + 1, -Y + 1, t, X - 1, Y - 1, h, R('awning_orange', .125)), B(-X + 3, -Y + 3, h, -X + 14 if ax else X - 3, Y - 3 if ax else -Y + 14, h + 5, R('trim_cream'))]
        elif kind == 'sofa': s = [B(-X, -Y, 0, X - 10, Y, h * .5, R('vinyl_teal')), B(X - 10, -Y, 0, X, Y, h, R('vinyl_teal')), B(-X, -Y, h * .5, X - 10, -Y + 8, h * .75, R('trim_dark')), B(-X, Y - 8, h * .5, X - 10, Y, h * .75, R('trim_dark'))]
        elif kind in ('washer', 'drawers', 'toolchest', 'cabinet'):
            base = R({'washer': 'trim_cream', 'drawers': 'stucco_orange', 'toolchest': 'stucco_coral', 'cabinet': 'stucco_mint'}[kind])
            w = {'washer': 28, 'drawers': 44, 'toolchest': 45, 'cabinet': 40}[kind]; ax = lx >= ly; n = max(1, round(max(lx, ly) / w)); s = []
            for i in range(n):
                a, b = i / n, (i + 1) / n
                q = B(-X + lx * a, -Y, 0, -X + lx * b, Y, h, base) if ax else B(-X, -Y + ly * a, 0, X, -Y + ly * b, h, base)
                s.append(fitted(q, 'perihelion/' + kind, keep=[(0, 0, 1), (0, 0, -1)] + ([(1, 0, 0), (-1, 0, 0)] if ax else [(0, 1, 0), (0, -1, 0)])))
        elif kind == 'counter': s = [B(-X + 2, -Y + 2, 0, X - 2, Y - 2, h - 4, R('chrome_band')), B(-X, -Y, h - 4, X, Y, h, R('trim_cream'))]
        elif kind == 'round': s = [cylinder(x, y, 36, z, z + 18, R('vinyl_red'), 12), cylinder(x, y, 18, z + 18, z + h + 8, R('trim_cream'), 12)]; yaw = 0
        elif kind == 'ice': s = [fitted(B(-X, -Y, 0, X, Y, h, R('chrome')), 'perihelion/sign_ice', (256, 256), [(0, 0, 1)])]
        elif kind == 'vending': s = [fitted(B(-X, -Y, 0, X, Y, h, R('vinyl_red')), 'perihelion/poster_sun', (256, 512), [(0, 0, 1), (0, 1, 0), (0, -1, 0)])]
        elif kind == 'booth': s = [fitted(B(-X, -Y, 0, X, Y, h - 8, R('stucco_teal')), 'perihelion/poster_moon', (256, 512), [(0, 0, 1)]), B(-X - 3, -Y - 3, h - 8, X + 3, Y + 3, h, R('trim_orange'))]
        elif kind == 'kiosk':
            c = R('stucco_teal' if x < 0 else 'stucco_coral'); s = [B(-X, -Y, 0, X, Y, h - 12, c), B(-X - 6, -Y - 6, h - 12, X + 6, Y + 6, h - 4, R('trim_cream')), B(-X, -Y, h - 4, X, Y, h, R('trim_orange'))]
            for sg in (-1, 1): q = B(-X + 5, sg * Y, 62, X - 5, sg * (Y + 1.5), 102, R('trim_dark')); s.append(fitted(q, 'perihelion/sign_stop', (512, 256), [(0, 0, 1), (0, 0, -1), (1, 0, 0), (-1, 0, 0)]))
        elif kind == 'screen': tx, ty = (2, Y) if ly > lx else (X, 2); s = [B(-X, -Y, 0, X, Y, 10, R('trim_cream')), B(-tx, -ty, 10, tx, ty, h - 8, R('tile_pool_wave', .125)), B(-X, -Y, h - 8, X, Y, h, R('trim_cream'))]
        elif kind == 'lounger': s = [B(-X, -Y, 0, X, Y, 14, R('trim_cream')), B(-X + 2, -Y + 2, 14, X - 2, Y - 2, 20, R('awning_teal', .125)), B(-X, Y - 12, 14, X, Y, h, R('awning_teal', .125))]
        elif kind == 'rock':
            q = lambda a: [(x - X * a, y - Y * .5 * a), (x - X * .5 * a, y - Y * a), (x + X * .6 * a, y - Y * a), (x + X * a, y - Y * .4 * a), (x + X * a, y + Y * .6 * a), (x + X * .5 * a, y + Y * a), (x - X * .6 * a, y + Y * a), (x - X * a, y + Y * .4 * a)]
            s = [prism(q(1), z - 12, z + h, R('nature/rockwall009b', .3, 16), q(.72))]
        elif kind == 'truck':
            c = R(('corr_teal', 'corr_coral', 'corr_mustard')[k]); ax = lx >= ly
            s = [B(-X + 6, -Y + 6, 0, X - 6, Y - 6, 30, R('trim_dark')), B(-X, -Y, 30, X, Y, h, mats(c, top=R('trim_cream')))]
            for sg in (-1, 1):
                q = B(-80, sg * Y, 48, 80, sg * (Y + 2), 88, R('trim_cream')) if ax else B(sg * X, -80, 48, sg * (X + 2), 80, 88, R('trim_cream'))
                s.append(fitted(q, 'perihelion/sign_diner', (1024, 256), [(0, 0, 1), (0, 0, -1)] + ([(1, 0, 0), (-1, 0, 0)] if ax else [(0, 1, 0), (0, -1, 0)])))
            for t in (-.36, -.24, .3):
                for sg in (-1, 1):
                    c0 = (x + lx * t, y + sg * (Y - 5), z + 17) if ax else (x + sg * (X - 5), y + ly * t, z + 17); c1 = add(c0, (0, sg * 5, 0) if ax else (sg * 5, 0, 0))
                    s.append(tube(c0, c1, 17, R('trim_dark'), 10))
        elif kind == 'stock': s = [B(-X + 4, -Y + 4, 0, X - 4, Y - 4, 16, R('trim_dark')), B(-X, -Y, 16, X, Y, h, mats(R('rail_body', .25, shift=(0, int(h * 4) - 512 + 200)), top=R('rail_roof')))]
        elif kind == 'car':
            mdl, dz = CARS[int(abs(x + y)) % len(CARS)]; prop('props_vehicles/' + mdl, x, y, z + dz, yaw + (90 if ly > lx else 0), 1, disablevertexlighting='1'); return          # vrad writes an empty light file for the hatchback, which crashes the client
    f = lambda p: p
    if yaw: s, f = rotate(s, (x, y, z), yaw)
    M.detail(s)
    for m, a, b, c, r in pr: q = f((x + a, y + b, z + c)); prop(m, *q, r + yaw)


def lamp(x, y, z, color='255 214 160', power=220, fifty=140, zero=420):
    M.ent('light', (x, y, z), _light=f'{color} {power}', _fifty_percent_distance=fifty, _zero_percent_distance=zero)
    if GREY: return
    t = CEIL if z < CEIL else UCEIL; m = R('light_cool' if color.startswith('2') and '255' in color[4:] and color[:3] != '255' else 'light_warm')
    M.detail(cylinder(x, y, 17, t - 5, t, R('chrome'), 8), cylinder(x, y, 14, t - 7, t - 5, mats(R('chrome'), bottom=m), 8))


FRAMES, FRAME_TEX = [], None
_wall = wall


def wall(axis, at0, at1, a0, a1, z0, z1, mat, holes=()):
    """Library wall plus a trim frame around every opening while FRAME_TEX is set."""
    if FRAME_TEX and not GREY:
        lo, hi = at0 - 1.5, at1 + 1.5; t = R(FRAME_TEX)
        for h0, h1, zb, zt in holes:
            if h1 - h0 < 8: continue
            sill = zb % FF > 2 and zb != DECK
            for q in ((h0 - 5, zb - (5 if sill else 0), h0, zt + 5), (h1, zb - (5 if sill else 0), h1 + 5, zt + 5), (h0, zt, h1, zt + 5)) + (((h0, zb - 5, h1, zb),) if sill else ()):
                if q[0] >= a0 and q[2] <= a1: FRAMES.append(box(q[0], lo, q[1], q[2], hi, q[3], t) if axis == 'x' else box(lo, q[0], q[1], hi, q[2], q[3], t))
    return _wall(axis, at0, at1, a0, a1, z0, z1, mat, holes)


# ------------------------------------------------------------------ ground
G = Ground()
G.rect(-RX, -RY, RX, RY, 0, 'ground')
G.rect(-CX, -CY, CX, CY, 0, 'ground')
# finishes: courtyard, forecourt, alley, gardens, ring sections
G.rect(-400, -184, -160, 340, 0, 'paver'); G.rect(160, -336, 440, 184, 0, 'yard'); G.rect(-CX, -CY, CX, -400, 0, 'asphalt'); G.rect(640, -544, CX, 120, 0, 'yard'); G.rect(-CX, -120, -640, 544, 0, 'garden')
G.rect(1032, -1300, RX, 1300, 0, 'asphalt'); G.rect(-300, 782, 1032, 1300, 0, 'yard'); G.rect(-1700, -520, -1032, 1300, 0, 'paver')
for k, q in FLOORS.items(): G.rect(*q, 0, k)
G.rect(456, -560, 624, -190, 0, 'checker_kitchen')
# sunken plaza: centre plus two offset arms
G.rect(-160, -400, 160, 400, PLAZA, 'plaza')
G.rect(-640, -400, -160, -184, PLAZA, 'plaza')
G.rect(160, 184, 640, 400, PLAZA, 'plaza')
# pool deck
G.rect(-250, 560, -160, CY, DECK, 'deck')
G.rect(-160, 400, 640, CY, DECK, 'deck')
G.rect(640, 430, CX, CY, DECK, 'deck')
G.rect(0, 400, 128, 540, PLAZA, 'plaza')                 # stair cut between plaza and deck
POOL = (260, 480, 660, 650)
G.rect(260, 480, 460, 650, 0, 'pool')                    # shallow end
G.rect(460, 480, 660, 650, PLAZA, 'pool')                # deep end
G.rect(520, 400, 620, 480, PLAZA, 'pool')                # breach to the plaza arm
# desert wash
G.rect(-1700, -1300, 1100, -782, 0, 'ground'); G.rect(-1500, -1220, 1100, -960, -48, 'ground')


def plaza_steps():
    st = P['step']
    stairs(-160, -116, -96, 0, PLAZA, 0, 'w', st)        # lodge courtyard
    stairs(96, 0, 160, 116, PLAZA, 0, 'e', st)        # garage forecourt
    stairs(-400, -264, -280, -184, PLAZA, 0, 'n', st)    # lodge front
    stairs(280, 184, 400, 264, PLAZA, 0, 's', st)        # diner front
    stairs(-640, -380, -560, -220, PLAZA, 0, 'w', st)    # west apron
    stairs(560, 220, 640, 380, PLAZA, 0, 'e', st)        # east apron
    stairs(-280, -400, -160, -320, PLAZA, 0, 's', st)    # alley corner
    stairs(-520, -400, -400, -320, PLAZA, 0, 's', st)    # alley mid gap
    stairs(0, 400, 128, 540, PLAZA, DECK, 'n', st)       # pool deck
    stairs(168, 288, 248, 400, PLAZA, DECK, 'n', st)     # plaza arm straight up to the deck
    stairs(260, 520, 320, 610, 0, DECK, 'w', st)         # shallow end of the pool
    M.add(ramp(460, 480, 540, 650, PLAZA, PLAZA, 0, 'w', P['pool']))
    M.add(ramp(-400, 560, -250, CY, 0, 0, DECK, 'e', P['deck']))
    M.add(ramp(760, 330, 900, 430, 0, 0, DECK, 'n', P['deck']))
    # ring side
    M.add(ramp(740, 782, 932, 900, 0, 0, DECK, 's', P['ground']))
    for x0, x1 in ((-1300, -1000), (-300, 0), (500, 800)):
        M.add(ramp(x0, -1060, x1, -960, -48, -48, 0, 'n', P['ground']))
    M.add(ramp(-1500, -1220, -1350, -1080, -48, -48, 0, 'w', P['ground']))
    M.add(ramp(950, -1220, 1100, -960, -48, -48, 0, 'e', P['ground']))


# ------------------------------------------------------------------- lodge
def lodge():
    global FRAME_TEX; FRAME_TEX = 'trim_orange'
    w, wi, fl = P['lodge'], P['lodge_in'], P['lodge_floor']
    ext = lambda **k: mats(wi, **k)
    X0, X1, Y0, Y1 = -640, -400, -120, 560       # west wing
    NX, NY = -160, 340                           # east end and south face of the north wing
    # west wing shell, both storeys in one wall so holes line up
    M.add(wall('y', X0, X0 + 16, Y0, Y1, 0, UCEIL, ext(w=w), [(190, 254, 0, DOOR)]))
    M.add(wall('x', Y0, Y0 + 16, X0 + 16, X1 - 16, 0, UCEIL, ext(s=w),
               [(-560, -464, 0, DOOR), (-560, -480, FF, FF + DOOR)]))
    M.add(wall('x', Y1 - 16, Y1, X0 + 16, NX - 16, 0, UCEIL, ext(n=w),
               [(-560, -480, 36, 104), (-560, -480, FF + 32, FF + 104), (-320, -240, 60, 112), (-320, -240, FF + 32, FF + 104)]))
    M.add(wall('y', X1 - 16, X1, Y0, Y1 - 16, 0, UCEIL, ext(e=w),
               [(-40, 40, 0, DOOR), (190, 254, 0, DOOR), (400, 500, 0, 100),
                (24, 88, FF, FF + DOOR), (166, 230, FF, FF + DOOR), (274, 338, FF, FF + DOOR), (420, 500, FF, FF + 96)]))
    # north wing shell
    M.add(wall('x', NY, NY + 16, X1, NX, 0, UCEIL, ext(s=w),
               [(-300, -236, 0, DOOR), (-300, -236, FF, FF + DOOR), (-220, -184, 40, 104), (-370, -326, FF + 36, FF + 100)]))
    M.add(wall('y', NX - 16, NX, NY + 16, Y1, 0, UCEIL, ext(e=w), [(462, 526, DECK, CEIL)]))
    # partitions
    M.add(wall('x', 168, 176, X0 + 16, X1 - 16, 0, CEIL, wi, [(-500, -436, 0, DOOR)]))      # lobby | laundry
    M.add(wall('x', 304, 312, X0 + 16, X1 - 16, 0, CEIL, wi, [(-540, -476, 0, DOOR)]))      # laundry | guest room 1
    M.add(wall('x', 120, 128, X0 + 16, X1 - 16, FF, UCEIL, wi))                             # flat | guest room 3
    M.add(wall('x', 264, 272, X0 + 16, X1 - 16, FF, UCEIL, wi, [(-600, -520, FF, FF + 92)]))
    # slabs. The lobby stair needs an opening above its upper half
    fm = mats(P['side'] if GREY else R('trim_cream'), top=fl, bottom=wi)
    M.add(slab(X0 + 16, Y0 + 16, X1 - 16, Y1 - 16, CEIL, FF, fm, [(X0 + 16, -54, -552, 96)]))     # opening long enough to climb without crouching
    M.add(slab(X1, NY + 16, NX - 16, Y1 - 16, CEIL, FF, fm))
    rm = mats(w if GREY else R('trim_orange'), top=P['roof'], bottom=wi)
    M.add(box(X0, Y0, UCEIL, X1 + 80, Y1, ROOF, rm), box(X1 + 80, NY - 80, UCEIL, NX, Y1, ROOF, rm))
    stairs(X0 + 16, -54, -552, 116, 0, FF, 's', P['step'])
    rail(-552, -40, -548, 96, FF)
    rail(X0 + 16, 96, -548, 100, FF)
    # step under the raised-deck door of guest room 2
    stairs(-236, 462, -176, 526, 0, DECK, 'e', P['step'])
    # exterior walkway with parapets; gaps at the ice machine climb and the stair landing
    M.add(slab(X1, -60, X1 + 80, NY, CEIL, FF, fm), box(X1 + 80, NY - 80, CEIL, NX + 64, NY, FF, fm))
    rail(X1 + 76, -60, X1 + 80, 60, FF); rail(X1 + 76, 132, X1 + 80, NY - 80, FF)
    rail(X1, -60, X1 + 76, -56, FF); rail(X1 + 80, NY - 80, NX + 64, NY - 76, FF); rail(NX + 60, NY - 76, NX + 64, NY, FF)
    for x, y in ((-324, -56), (-324, 160), (-324, 264), (-168, 264), (-100, 264)):
        M.detail(box(x - 4, y - 4, 0 if x < -160 else PLAZA, x + 4, y + 4, CEIL, P['side']))
    stairs(NX, NY, NX + 64, 450, DECK, FF, 's', P['step'])
    M.add(box(NX, NY, PLAZA, NX + 64, 400, DECK, P['side']))
    rail(NX + 60, NY, NX + 64, 400, FF - 30, 68)
    # manager's balcony: the upper power position. Its west screen hides the spawn garden
    M.add(box(-608, -184, CEIL, -440, Y0, FF, fm))
    M.add(box(-608, -184, FF, -600, Y0, UCEIL, w))
    rail(-600, -184, -440, -178, FF, 40); rail(-446, -178, -440, -150, FF, 40)
    for x in (-600, -448): M.detail(box(x - 4, -180, 0, x + 4, -172, CEIL, P['side']))
    # ice machine alcove climb: 56, 104, walkway 136
    cover(-300, 80, 0, 40, 56, 52); cover(-300, 118, 0, 40, 28, 98)
    # curved reception desk
    M.detail(ring(-430, -78, 60, 76, 0, 40, P['cover'] if GREY else mats(R('panel_walnut'), top=R('trim_cream')), 6, 90, 180))
    # furniture stand-ins
    cover(-600, 520, 0, 36, 40, 24); cover(-440, 300 + 230, 0, 40, 28, 40); cover(-350, 530, 0, 90, 28, 24)
    cover(-604, 285, 0, 40, 34, 40); cover(-440, 286, 0, 44, 32, 40)
    cover(-500, 101, FF, 36, 70, 36, 90); cover(-596, 230, FF, 40, 60, 24); cover(-600, 500, FF, 40, 80, 24); cover(-200, 520, FF, 44, 40, 24)
    M.add(box(X0, Y0, ROOF, X1 + 80, Y1, SKY, CLIP), box(X1 + 80, NY - 80, ROOF, NX, Y1, SKY, CLIP))
    for x, y in ((-520, 0), (-520, 196), (-520, 410), (-280, 450)):
        lamp(x, y, CEIL - 12); lamp(x, y, UCEIL - 14)


# ------------------------------------------------------------ diner, garage
DC, DR = (490, -30), 176


def diner():
    global FRAME_TEX; FRAME_TEX = 'chrome'
    w, wi, fl = P['diner'], P['diner_in'], P['diner_floor']
    cx, cy = DC
    fm = mats(P['side'] if GREY else R('trim_cream'), top=fl, bottom=wi)
    door = (0, DOOR); udoor = (FF, FF + DOOR); win = (36, 100); uwin = (FF + 36, FF + 104)
    g = {11: [door], 12: [door], 5: [door], 6: [door], 17: [door], 18: [door], 19: [(40, 96)]}
    for s in (3, 4, 7, 8, 9, 10, 13, 14, 15): g[s] = [win]
    u = {15: [udoor], 16: [udoor], 19: [udoor], 20: [udoor], 8: [(FF + 20, FF + 108)], 9: [(FF + 20, FF + 108)]}
    for s in (6, 7, 10, 11, 12, 13): u[s] = [uwin]
    hs = {k: g.get(k, []) + u.get(k, []) for k in range(24)}
    M.add(ring_wall(cx, cy, DR - 12, DR, 0, UCEIL, w, 24, hs, wi))
    M.add(cylinder(cx, cy, DR - 11, CEIL, FF, fm, 24, 0))
    M.add(cylinder(cx, cy, DR + 8, UCEIL, ROOF, mats(w if GREY else R('chrome'), top=P['roof'], bottom=wi), 24, 0))
    # kitchen (storeroom above)
    gw = P['garage']
    KX0, KX1, KY0, KY1 = 440, 640, -576, -336
    M.add(wall('y', KX1 - 16, KX1, KY0, -128, 0, UCEIL, mats(wi, e=w), [(-272, -208, 0, DOOR)]))
    M.add(wall('y', KX0, KX0 + 16, KY0, -198, 0, UCEIL, mats(wi, w=w),
               [(-316, -252, 0, DOOR), (-440, -376, 0, DOOR), (-544, -480, FF, FF + DOOR)]))
    M.add(wall('x', KY0, KY0 + 16, KX0 + 16, KX1 - 16, 0, UCEIL, mats(wi, s=w), [(-0, -0, 0, 0)]))
    M.add(slab(KX0 + 16, KY0 + 16, KX1 - 16, -186, CEIL, FF, fm, [(560, -492, KX1 - 16, -342)]))
    M.add(box(570, -186, CEIL, KX1 - 16, -160, FF, fm))
    M.add(box(KX0, KY0, UCEIL, KX1, -190, ROOF, mats(w, top=P['roof'], bottom=wi)))
    M.add(box(570, -190, UCEIL, KX1, -128, ROOF, mats(w, top=P['roof'], bottom=wi)))
    stairs(560, -492, KX1 - 16, -322, 0, FF, 's', P['step'])
    rail(556, -476, 560, -342, FF); rail(556, -342, KX1 - 16, -338, FF)
    # garage: full height, loft along the south and east walls
    GX0, GX1 = 160, 440
    M.add(wall('y', GX0, GX0 + 16, KY0, KY1, 0, UCEIL, mats(gw), [(-552, -484, FF + 30, FF + 96)]))
    M.add(wall('x', KY1 - 16, KY1, GX0 + 16, GX1, 0, UCEIL, mats(gw),
               [(186, 292, 0, 116), (316, 422, 0, 116), (366, 430, FF, FF + DOOR)]))
    M.add(wall('x', KY0, KY0 + 16, GX0 + 16, GX1, 0, UCEIL, mats(gw), [(190, 290, 0, 104), (366, 430, 0, DOOR)]))
    M.add(box(GX0, KY0, UCEIL, GX1, KY1, ROOF, mats(gw, top=P['roof'])))
    M.add(box(GX0 + 16, KY0 + 16, CEIL, GX1, -480, FF, fm), box(360, -480, CEIL, GX1, KY1 - 16, FF, fm))
    rail(GX0 + 16, -484, 272, -480, FF); rail(360, -384, 364, KY1 - 16, FF)
    # ladder up to the loft edge, through a gap in the catwalk's parapet
    lm_ = P['step'] if GREY else R('hazard')
    M.detail(*[box(355, y, 0, 359, y + 3, FF, lm_) for y in (-226, -197)], *[box(356, -223, z, 358, -197, z + 2, lm_) for z in range(10, FF - 6, 14)])
    M.add(box(351, -226, 0, 360, -194, FF + 4, 'TOOLS/TOOLSINVISIBLELADDER'))
    # catwalk from the loft to the lounge
    M.add(box(366, KY1, CEIL, KX0, -176, FF, fm)); rail(366, KY1, 370, -238, FF)
    # breakable shutter to the alley and the two-stage lift
    M.ent('func_breakable', solids=[box(190, KY0 + 4, 0, 290, KY0 + 12, 104, P['gate'] if GREY else R('shutter'))], targetname='ph_shutter', health='60', material='2', spawnflags='0')
    # 30 clear of the loft on both sides and of the wall: enough for a rider's head to pass, too narrow to fall through
    lift = M.ent('func_door', solids=[box(274, -450, 1, 330, -382, 8, P['step'] if GREY else R('hazard'))], targetname='ph_lift', movedir='-90 0 0', speed='70', wait='4', lip='-121', forceclosed='1',
                 spawnflags=str(1024 + 256), dmg='0', noise1='')
    # climbing crates by the lounge drop
    M.detail(ring(cx, cy, 80, 96, 0, 40, P['cover'] if GREY else mats(R('chrome_band'), top=R('vinyl_red')), 8, 150, 270))
    cover(210, -455, 0, 48, 90, 48); cover(400, -470, 0, 40, 30, 40); cover(500, -420, 0, 40, 90, 38); cover(480, -540, FF, 40, 24, 48); cover(560, -202, 0, 10, 78, 118)
    cover(474, -300, FF, 36, 60, 48); cover(cx, cy, FF, 70, 70, 30, 45)
    M.add(cylinder(cx, cy, DR + 8, ROOF, SKY, CLIP, 24, 0), box(GX0, KY0, ROOF, KX1, KY1, SKY, CLIP), box(KX0, KY1, ROOF, KX1, -128, SKY, CLIP))
    for x, y in ((540, -230), (500, -470), (cx, cy)): lamp(x, y, CEIL - 12, '220 236 255'); lamp(x, y, UCEIL - 14, '255 190 170')
    lamp(240, -440, UCEIL - 20, '220 236 255'); lamp(300, -520, CEIL - 10, '220 236 255', 150)


# -------------------------------------------------------- monorail and plaza
CAR_POS, CAR_ANG = (0, 0, -44), (3.0, 125.0, -4.0)       # pitch, yaw, roll


def car_solids():
    m = P['car']
    L, W = 250, 56
    fl, ce = (m, m) if GREY else (mats(m, top=R('rail_floor')), mats(m, bottom=R('trim_cream')))
    out = [box(-L, -W, 0, L, W, 8, fl), box(-L, -W, 104, L, W, 112, ce)]
    wins = [(a, a + 72, 48, 90) for a in (-222, -132, 60, 150)]
    for s in (-1, 1):
        out += wall('x', s * W, s * (W - 6), -L, L, 8, 104, m, [(-44, 44, 8, 100)] + wins)
    for s in (-1, 1):
        out += wall('y', s * L, s * (L - 6), -W + 6, W - 6, 8, 104, m, [(-34, 34, 8, 98)])
    return out


def monorail():
    global FRAME_TEX; FRAME_TEX = None
    r, f = rotate([s.moved(lambda p: add(p, CAR_POS)) for s in car_solids()], CAR_POS, CAR_ANG[1], CAR_ANG[0], CAR_ANG[2])
    M.ent('func_brush', CAR_POS, solids=r, targetname='ph_car_fallen', vrad_brush_cast_shadows='1', Solidity='0', disableshadows='0')
    at = lambda x, y, z=0: f(add((x, y, z), CAR_POS))
    if not GREY:
        for x in (-140, 140): M.ent('light', at(x, 0, 90), _light='255 206 150 70')                      # emergency lamps, still on
    # rubble ramps up to the raised end and the two side doors
    for (x, y), (ox, oy), wd in (((-250, 0), (-330, 0), 84), ((250, 0), (320, 0), 84), ((0, 56), (0, 116), 84), ((0, -56), (0, -116), 84)):
        a, b = at(x, y, 8), at(ox, oy)
        if a[2] - PLAZA > 6:
            M.detail(beam((b[0], b[1], PLAZA + 1), (a[0], a[1], a[2] - 1), wd, max(12, a[2] - PLAZA), P['pylon']))
    # fallen pylon leans on the roof and doubles as the way up
    e = at(-110, 30, 114); g = at(-110, 30 + 290, 0)
    M.detail(beam((g[0], g[1], PLAZA), e, 80, 30, P['pylon']))
    # toppled neon sign
    cover(100, 170, PLAZA, 170, 22, 58, 12, *([] if GREY else [mats(R('trim_dark'), n=R('trim_dark'))]))
    # plaza cover
    cover(-300, -330, PLAZA, 90, 36, 44, 20); cover(370, 345, PLAZA, 90, 36, 44, -10)
    cover(-60, 300, PLAZA, 56, 56, 48); cover(70, -300, PLAZA, 56, 56, 48)
    cover(-470, -280, PLAZA, 40, 96, 48); cover(470, 290, PLAZA, 40, 96, 48)


def open_areas():
    global FRAME_TEX; FRAME_TEX = 'trim_teal'
    # lodge courtyard and garage forecourt
    cover(-310, 205, 0, 10, 90, 134)
    cover(-250, 230, 0, 96, 40, 40); cover(-250, -40, 0, 40, 110, 44); cover(-215, 90, 0, 40, 40, 44)
    cover(250, -240, 0, 110, 40, 44); cover(236, 40, 0, 40, 110, 44); cover(220, -90, 0, 36, 64, 60)
    rail(-168, 200, -160, 262, 0, 36); rail(-168, 20, -160, 140, 0, 36)
    rail(160, -300, 168, -200, 0, 36); rail(160, -140, 168, -20, 0, 36)
    # pool deck: cabanas break the long sightline, parapet towards the plaza
    for x, y, d in ((170, 700, 1), (740, 575, 1), (470, 706, 1)):
        M.detail(box(x - 56, y - 44, DECK, x - 50, y + 44, DECK + 96, P['block'] if GREY else R('awning_teal' if x < 400 else 'awning_orange', .125)), box(x + 50, y - 44, DECK, x + 56, y + 44, DECK + 96, P['block'] if GREY else R('awning_teal' if x < 400 else 'awning_orange', .125)),
                 box(x - 60, y - 48, DECK + 96, x + 60, y + 48, DECK + 102, P['roof'] if GREY else R('awning_teal' if x < 400 else 'awning_orange')))
    rail(-90, 400, -8, 408, DECK, 36); rail(136, 400, 164, 408, DECK, 36); rail(252, 400, 300, 408, DECK, 36); rail(380, 400, 512, 408, DECK, 36); rail(640, 430, 750, 438, DECK, 36)
    cover(-60, 600, DECK, 40, 90, 44); cover(200, 560, DECK, 40, 60, 40); cover(860, 542, DECK, 60, 80, 104, kind='booth')
    cover(900, 690, DECK, 64, 64, 116, kind='kiosk')      # too tall to stand on: from up there one saw the whole plaza and into the yard
    # service alley
    b = mats(P['block'], top=P['roof'])
    M.add(box(-120, -576, 0, 160, -400, 168, b), box(-700, -CY, 0, -280, -576, 168, b))
    M.add(box(-160, -432, 0, -120, -400, 168, b))
    M.add(wall('x', -432, -400, -640, -160, 0, 120, b, [(-280, -160, 0, 120), (-520, -400, 0, 120)]))
    M.add(box(-120, -576, 168, 160, -400, SKY, CLIP), box(-700, -CY, 168, -280, -576, SKY, CLIP))
    cover(60, -716, 0, 64, 48, 56); cover(-60, -610, 0, 48, 48, 44)
    cover(-340, -470, 0, 48, 40, 48); cover(-620, -548, 0, 64, 40, 56); cover(-620, -548, 56, 64, 40, 56); cover(-860, -520, 0, 56, 56, 56); cover(-860, -520, 56, 56, 56, 56); cover(-780, -565, 0, 56, 112, 56); cover(-780, -565, 56, 56, 112, 56); cover(500, -700, 0, 64, 64, 56)
    # aprons
    cover(-820, -315, 0, 90, 104, 128, 25); cover(820, 285, 0, 90, 70, 128, 25)


def spawn_areas():
    global FRAME_TEX; FRAME_TEX = 'trim_cream'
    cw = P['core_wall']
    # cactus garden
    M.add(wall('x', -136, -120, -CX, -640, 0, 184, cw, [(-770, -660, 0, 96)]), box(-656, -152, 0, -640, -136, 184, cw))        # the fin stops a line from the diner's upper floor past the corner
    M.add(wall('x', 544, 560, -CX, -640, 0, 184, cw, [(-960, -800, 0, 108)]))
    M.detail(box(-1000, 60, 140, -800, 420, 146, P['roof'] if GREY else R('awning_teal')), [box(x - 4, y - 4, 0, x + 4, y + 4, 140, P['side']) for x in (-804,) for y in (66, 414)])
    cover(-723, 222, 0, 10, 132, 124)                        # each screen stands 77 off its door, so two players can pass; screens the laundry door: its two doors line up with the diner
    cover(-690, 420, 0, 50, 50, 36); cover(-690, 40, 0, 50, 90, 36)
    # delivery yard
    M.add(wall('x', 120, 136, 640, CX, 0, 184, cw, [(660, 770, 0, 96)]))
    M.add(wall('x', -560, -544, 640, CX, 0, 184, cw, [(800, 960, 0, 108)]))
    M.detail(box(766, -420, 140, 1000, -60, 146, P['roof'] if GREY else R('awning_red')), [box(800, -70, 0, 808, -62, 140, P['side'])] + [box(767, y - 4, 120, 775, y + 4, 140, P['side']) for y in (-340, -184)])          # rests on the screen: a post at the corner left bots a 62 wide gap
    cover(771, -262, 0, 10, 172, 120); cover(703, -200, 0, 126, 8, 112); cover(-706, -368, 0, 40, 40, 128); cover(715, 218, 0, 132, 10, 112); cover(657, 175, 0, 10, 78, 112); cover(716, 354, 0, 40, 40, 128); cover(-715, -218, 0, 132, 10, 112)
    M.add(box(632, 56, 0, 656, 136, 184, cw))                 # closes the sliver between the round wall and the yard
    cover(766, -497, 0, 64, 64, 64); cover(700, -497, 0, 64, 48, 48)          # pushed to the wall: traffic both ways squeezes past the screen here


# ------------------------------------------------------ boundary, ring, gates
GATES = [('w', 250, 442), ('w', -400, -208), ('e', -442, -250), ('e', 208, 400), ('n', -600, -408), ('n', 740, 932), ('s', 200, 392), ('s', -932, -740)]


def boundary():
    global FRAME_TEX; FRAME_TEX = None
    cw, T = P['core_wall'], 32
    hole = lambda side: [(a, b, -100, 150) for s, a, b in GATES if s == side]
    M.add(wall('y', -CX - T, -CX, -CY - T, CY + T, 0, WALLH, cw, hole('w')), wall('y', CX, CX + T, -CY - T, CY + T, 0, WALLH, cw, hole('e')))
    M.add(wall('x', CY, CY + T, -CX, CX, 0, WALLH, cw, hole('n')), wall('x', -CY - T, -CY, -CX, CX, 0, WALLH, cw, hole('s')))
    M.add(box(-CX - T, -CY - T, WALLH, -CX, CY + T, SKY, CLIP), box(CX, -CY - T, WALLH, CX + T, CY + T, SKY, CLIP))
    M.add(box(-CX, CY, WALLH, CX, CY + T, SKY, CLIP), box(-CX, -CY - T, WALLH, CX, -CY, SKY, CLIP))
    M.add(box(740, CY, 0, 932, CY + T, DECK, P['deck']))
    for i, (s, a, b) in enumerate(GATES):
        z = DECK if (s, a) == ('n', 740) else 0
        r = {'w': (-CX - 24, a, -CX - 8, b), 'e': (CX + 8, a, CX + 24, b), 'n': (a, CY + 8, b, CY + 24), 's': (a, -CY - 24, b, -CY - 8)}[s]
        gb = box(r[0], r[1], z, r[2], r[3], 150, P['gate'])
        if not GREY: fitted(gb, 'perihelion/gate', (1024, 512), [(0, 0, 1), (0, 0, -1)] + ([(0, 1, 0), (0, -1, 0)] if s in 'we' else [(1, 0, 0), (-1, 0, 0)]))
        M.ent('func_brush', solids=[gb], targetname='ph_gate', Solidity='0', vrad_brush_cast_shadows='0')
        # a raised gate track: it splits the nav mesh here, so blocking the gate blocks nothing else
        t = (r[0] - 16, r[1], r[2] + 16, r[3]) if s in 'we' else (r[0], r[1] - 16, r[2], r[3] + 16)
        M.add(box(t[0], t[1], z - 8 if z else 0, t[2], t[3], z + 8, P['side']))
        q = ((r[0] + r[2]) / 2 - 4, r[1] + 8, (r[0] + r[2]) / 2 + 4, r[3] - 8) if s in 'we' else (r[0] + 8, (r[1] + r[3]) / 2 - 4, r[2] - 8, (r[1] + r[3]) / 2 + 4)
        # -2 is TEAM_ANY in this build; with -1 the engine drops the block at its re-test a few seconds into the round
        M.ent('func_nav_blocker', solids=[box(q[0], q[1], z, q[2], q[3], z + 60, TRIGGER)], targetname='ph_gate_nav', teamToBlock='-2', StartDisabled='0')      # gates start shut, so bots keep out of the ring without the plugin too
    # outer edge
    c = P['cliff']
    back = 40 if not GREY else 0                              # displaced rock face in front of a sealing slab
    M.add(box(-RX - 64, -RY - 64, 0, -RX - back, RY + 64, 384, c), box(RX + back, -RY - 64, 0, RX + 64, RY + 64, 384, c))
    M.add(box(-RX - back, RY + back, 0, RX + back, RY + 64, 384, c), box(-RX - back, -RY - 64, 0, RX + back, -RY - back, 384, c))
    if not GREY:
        hsh = lambda i, j, k: ((math.sin(i * 127.1 + j * 311.7 + k * 74.7) * 43758.5453) % 1.0)
        def noise(x, y, z):
            i, j, k = math.floor(x), math.floor(y), math.floor(z); f = [t * t * (3 - 2 * t) for t in (x - i, y - j, z - k)]; t = 0
            for a in (0, 1):
                for b in (0, 1):
                    for e in (0, 1): t += hsh(i + a, j + b, k + e) * (f[0] if a else 1 - f[0]) * (f[1] if b else 1 - f[1]) * (f[2] if e else 1 - f[2])
            return t
        def rough(x, y, z):
            u = max(0, min(1, z / 384)); n = .65 * noise(x / 210, y / 210, z / 120) + .35 * noise(x / 80, y / 80, z / 60)
            k = max(0, min(1, (z - 90) / 90)); return 0 if u >= 1 else (3 + (17 + 62 * k) * n + (5 + 18 * k) * (.5 + .5 * math.sin(z / 26))) * (1 - u ** 3)
        def panel(x0, y0, x1, y1, face):                      # one displaced side of a slab; the rest is hidden
            bx = box(x0, y0, 0, x1, y1, 384, NODRAW)
            for q in bx.faces:
                if dot(q.n, face) > .9: q.tex, q.disp = c, Displacement(rough, 3)
            M.add(bx)
        n = 9
        for i in range(n):
            a, b = -RX + 2 * RX * i / n, -RX + 2 * RX * (i + 1) / n
            panel(a, RY, b, RY + back, (0, -1, 0)); panel(a, -RY - back, b, -RY, (0, 1, 0))
        for i in range(7):
            a, b = -RY + 2 * RY * i / 7, -RY + 2 * RY * (i + 1) / 7
            panel(-RX - back, a, -RX, b, (1, 0, 0)); panel(RX, a, RX + back, b, (-1, 0, 0))
    s = SKYBOX
    a, b = RX + 64, RY + 64
    M.add(box(-a - 16, -b - 16, BASE, -a, b + 16, SKY, s), box(a, -b - 16, BASE, a + 16, b + 16, SKY, s),
          box(-a, b, BASE, a, b + 16, SKY, s), box(-a, -b - 16, BASE, a, -b, SKY, s), box(-a - 16, -b - 16, SKY, a + 16, b + 16, SKY + 16, s))
    M.add(box(-a, -b, BASE - 16, a, b, BASE, NODRAW))


def ring_areas():
    global FRAME_TEX; FRAME_TEX = None
    b = mats(P['cabin'], top=P['roof'])
    def spur(x0, y0, x1, y1, h):                              # a rock outcrop filling the rectangle at its foot
        if GREY: return block(x0, y0, x1, y1, h)
        cx, cy, X, Y = (x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) / 2, (y1 - y0) / 2
        q = lambda a: [(cx + X * i * a, cy + Y * j * a) for i, j in ((-1, -.72), (-.72, -1), (.78, -1), (1, -.7), (1, .74), (.7, 1), (-.76, 1), (-1, .7))]
        M.add(prism(q(1), -60, h * .55, P['rock'], q(.94)), prism(q(.94), h * .55, h, P['rock'], q(.7)), box(x0, y0, h * .55, x1, y1, SKY, CLIP))
    def block(x0, y0, x1, y1, h, clip=True):
        M.add(box(x0, y0, -60, x1, y1, h, b))
        if not GREY: M.detail(box(x0 - 6, y0 - 6, h, x1 + 6, y1 + 6, h + 8, R('trim_orange')), box(x0 - 2, y0 - 2, 0, x1 + 2, y1 + 2, 14, R('stucco_plum')))
        if clip: M.add(box(x0, y0, h, x1, y1, SKY, CLIP))
    # west: motel back court, cabins and parked cars
    block(-1700, 700, -1480, 1000, 150); block(-1700, 200, -1500, 460, 150); block(-1340, 480, -1200, 620, 150); block(-1700, -500, -1520, -240, 150)
    cover(-1330, 160, 0, 80, 180, 56); cover(-1250, -120, 0, 180, 80, 56, 20); cover(-1200, 860, 0, 80, 180, 56, -15); cover(-1400, -600, 0, 96, 96, 64)
    # north: maintenance yard with an open shed and rail stock
    M.add(wall('x', 1240, 1256, -200, 500, 0, 220, P['block']), wall('y', -200, -184, 960, 1240, 0, 220, P['block'], [(1010, 1170, 0, 160)]),
          wall('y', 484, 500, 960, 1240, 0, 220, P['block'], [(1010, 1170, 0, 160)]), box(-200, 960, 220, 500, 1256, 236, P['roof']))
    M.add(box(-200, 960, 236, 500, 1256, SKY, CLIP))
    cover(150, 1090, 0, 300, 70, 90); cover(-560, 1000, 0, 260, 60, 60, 8); cover(860, 1080, 0, 220, 70, 72, -10); cover(-900, 1120, 0, 120, 120, 80); cover(1250, 1050, 0, 90, 200, 72)
    # east: truck lot
    block(1500, 200, 1700, 520, 150)
    cover(1436, 180, 0, 110, 320, 110, 3); cover(1300, -350, 0, 110, 300, 110); cover(1220, -900, 0, 300, 110, 110, 5); cover(1250, 620, 0, 120, 90, 60); cover(1600, -150, 0, 64, 64, 64)
    # south: desert wash, boulders and a culvert
    # rock spurs reach in from alternate sides, so the wash and the lot have no end-to-end sightline
    spur(-640, -1300, -440, -1010, 200); spur(180, -1300, 360, -1040, 200); spur(-240, -960, -60, -782, 170); spur(-1180, -1000, -1032, -782, 170); spur(760, -960, 900, -782, 170)
    spur(1240, -640, 1420, -500, 190); spur(1170, 60, 1242, 330, 170); spur(1500, -260, 1700, -60, 170)
    cover(-800, -1130, -48, 140, 110, 84, 25); cover(-150, -1120, -48, 160, 90, 84, -12); cover(520, -1140, -48, 120, 120, 84, 40); cover(620, -880, 0, 110, 90, 64)
    cover(-1250, -870, 0, 120, 100, 70, 15); cover(-480, -870, 0, 160, 60, 60); cover(100, -880, 0, 60, 80, 60)


# --------------------------------------------------------- spawns, objectives
CORE_SPAWNS = [  # x, y, yaw
    # lodge side
    (-940, 0, 0), (-860, 60, 0), (-740, 120, 0), (-920, 470, 90), (-720, 500, 0), (-900, 660, 0), (-700, 660, 0), (-960, -300, 0), (-900, -200, 0),
    (-590, 350, 0), (-480, 470, 0), (-330, 450, 270), (-470, 60, 0), (-560, 240, 0), (-470, 215, 0),
    # upper lodge
    (-470, 60, 0, FF), (-460, 200, 0, FF), (-480, 420, 0, FF), (-280, 460, 270, FF),
    # diner side
    (940, 0, 180), (860, -60, 180), (740, -120, 180), (920, -470, 270), (720, -500, 180), (900, -660, 180), (700, -660, 180), (960, 300, 180), (900, 200, 180),
    (500, -140, 90), (560, 40, 180), (510, -340, 180), (390, -400, 90), (220, -390, 90), (500, -510, 90),
    # upper diner
    (430, 40, 135, FF), (560, -60, 135, FF), (500, -250, 180, FF), (230, -520, 90, FF),
    # deck
    (-60, 690, 0, DECK), (330, 690, 180, DECK), (600, 700, 180, DECK), (940, 500, 180, DECK), (820, 480, 180, DECK), (400, 560, 180, 0), (-110, 480, 0, DECK), (180, 480, 0, DECK), (720, 480, 180, DECK), (-300, 660, 0, 32),
    # alley
    (60, -640, 180), (-200, -690, 90), (-440, -520, 0), (-700, -500, 0), (-940, -680, 45), (-820, -640, 45), (330, -660, 180),
]
RING_SPAWNS = [(x, y, 0 if x < 0 else 180) for x, y in (
    [(-1100, y) for y in (-560, -100, 60, 560, 720, 1000)] + [(-1420, y) for y in (-760, -380, -60, 100, 320, 760, 1100)] + [(-1600, y) for y in (-900, -100, 100, 580, 1100)]
    + [(1100, y) for y in (-760, -560, -60, 100, 460, 760)] + [(1620, y) for y in (-1100, -760, 20, 640, 900, 1150)]
    + [(1650, -340)] + [(1250, y) for y in (-1150, -720, 400, 840, 1220)] + [(1150, -300)])]
RING_SPAWNS += [(x, y, 270) for x, y in ((-700, 880), (-340, 1180), (-300, 880), (0, 1010), (330, 1010), (640, 1180), (640, 900), (1000, 1200))]
RING_SPAWNS += [(x, y, 90) for x, y in ((-1000, -880), (-650, -870), (-330, -870), (300, -870), (480, -880))]
RING_SPAWNS += [(x, y, 90, -48) for x, y in ((-1050, -1150), (-360, -1150), (60, -1150), (640, -1150))]
PATROL = [  # bots are sent here between fights; the mix sets how the lanes share traffic
    (-180, 650, DECK), (60, 640, DECK), (480, 700, DECK), (150, 700, DECK), (330, 690, DECK), (600, 700, DECK), (860, 480, DECK), (900, 620, DECK), (180, 480, DECK), (720, 480, DECK), (400, 560, 0), (560, 560, PLAZA), (-100, 480, DECK), (-60, 540, DECK), (250, 690, DECK), (400, 690, DECK), (800, 690, DECK), (940, 700, DECK), (690, 470, DECK), (-300, 660, 32), (820, 380, 24),
    (-100, -330, PLAZA), (-110, 130, PLAZA), (-280, 110, 0), (270, -150, 0),
    (-200, -650, 0), (60, -660, 0), (-600, -500, 0), (160, -620, 0), (-420, -560, 0), (520, -650, 0), (-800, -520, 0), (-60, -560, 0), (-880, -640, 0), (330, -660, 0), (-320, -600, 0), (430, -600, 0), (680, -640, 0), (-700, -620, 0),
    (-470, 60, FF), (490, 20, FF), (250, -400, 0), (-280, 450, 0)]
START_T = [(-960 + 72 * i, -70 + 78 * j, 0) for j in range(8) for i in range(4)]
START_CT = [(960 - 72 * i, 70 - 78 * j, 180) for j in range(8) for i in range(4)]
DOM = [('A', -280, 110, 0, 130), ('B', -150, -90, PLAZA, 150), ('C', 270, -150, 0, 130)]
HARD = [('Monorail', 0, 0, PLAZA), ('Diner', DC[0], DC[1], 0), ('Pool deck', 60, 640, DECK), ('Lodge lobby', -520, 0, 0), ('Service alley', -200, -560, 0)]


def entities():
    for cls, L in (('info_player_terrorist', START_T), ('info_player_counterterrorist', START_CT)):
        for x, y, a in L: M.ent(cls, (x, y, 2), (0, a, 0))
    # for a plain local game without the plugin, which removes these
    M.ent('logic_script', (0, 0, 320), targetname='ph_local', vscripts='ph_local', thinkfunction='PH_Think')
    for t in '23': M.ent('func_buyzone', solids=[box(-1016, -766, -100, 1016, 766, 330, TRIGGER)], TeamNum=t)      # a zone serves one team only; players respawn all over, so both cover the whole core
    M.ent('light_environment', (0, 0, 700), (0, 215, 0), pitch='-27', _light='255 190 122 760', _ambient='156 162 198 340',
          _lightHDR='-1 -1 -1 1', _lightscaleHDR='1', _ambientHDR='-1 -1 -1 1', _AmbientScaleHDR='1', SunSpreadAngle='2')
    M.ent('shadow_control', (0, 0, 690), (24, 215, 0), color='92 88 104', distance='90')
    M.ent('env_tonemap_controller', (0, 0, 680), targetname='tonemap')
    tone = [('SetAutoExposureMin', '0.4'), ('SetAutoExposureMax', '0.85'), ('SetBloomScale', '0.15')]                 # the defaults (0.5 to 2, full glow) burn sunlit walls out to white
    M.ent('logic_auto', (0, 0, 660), spawnflags='0', outputs=[(o, f'tonemap,{i},{v},{t},-1') for o, t in (('OnMapSpawn', 0), ('OnMultiNewRound', .1)) for i, v in tone])
    M.ent('info_target', (0, 0, 300), targetname='ph_centre')


def local_script(path):
    """The map's own respawn script for a plain local game, with the core spawn points filled in."""
    s = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'ph_local.nut')).read(); assert s.count('/*POINTS*/') == 1
    open(path, 'w').write(s.replace('/*POINTS*/', ', '.join(f'[{p[0]}, {p[1]}, {(p[3] if len(p) > 3 else 0) + 2}, {p[2]}]' for p in CORE_SPAWNS)))
def spawn_config(path):
    with open(path, 'w') as f:
        f.write('// Written by mapsrc/generate.py. The in-game editor (ph_edit) saves over it.\n"perihelion"\n{\n\t"core" { "mins" "-1016 -766 0" "maxs" "1016 766 0" }        // ground that stays open in small matches\n\t"spawns"\n\t{\n')
        n = 0
        for tag, L in (('core', CORE_SPAWNS), ('ring', RING_SPAWNS)):
            for s in L:
                z = s[3] if len(s) > 3 else 0
                n += 1
                side = 0 if tag == 'core' or abs(s[0]) < 1040 else 2 if s[0] < 0 else 3       # ring points a team may start from
                f.write(f'\t\t"{n}" {{ "pos" "{s[0]} {s[1]} {z + 2}" "yaw" "{s[2]}" "area" "{tag}" "team" "{side}" }}\n')
        for tag, L in ((2, START_T), (3, START_CT)):
            for x, y, a in L:
                n += 1
                f.write(f'\t\t"{n}" {{ "pos" "{x} {y} 2" "yaw" "{a}" "area" "start" "team" "{tag}" }}\n')
        f.write('\t}\n\t"patrol"\n\t{\n')
        for i, (x, y, z, a) in enumerate([(*p, 'core') for p in PATROL] + [(q[0], q[1], q[3] if len(q) > 3 else 0, 'ring') for q in RING_SPAWNS[::2]]): f.write(f'\t\t"{i + 1}" {{ "pos" "{x} {y} {z}" "area" "{a}" }}\n')
        f.write('\t}\n\t"domination"\n\t{\n')
        for k, x, y, z, r in DOM: f.write(f'\t\t"{k}" {{ "pos" "{x} {y} {z}" "radius" "{r}" "height" "110" }}\n')
        f.write('\t}\n\t"hardpoint"\n\t{\n')
        for i, (k, x, y, z) in enumerate(HARD): f.write(f'\t\t"{i + 1}" {{ "name" "{k}" "pos" "{x} {y} {z}" "radius" "150" "height" "110" }}\n')
        f.write('\t}\n}\n')
    return n


M.add(G.build(P['side'] if GREY else R('block_rose')))
for f in (plaza_steps, lodge, diner, monorail, open_areas, spawn_areas, boundary, ring_areas, entities): f()
if not GREY:
    sys.modules['generate'] = sys.modules[__name__]
    import dress
    dress.dress()
if __name__ == '__main__':
    out = [a for a in sys.argv[1:] if not a.startswith('--')][0]
    print(M.write(out), 'spawn points:', spawn_config(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'configs', 'maps', 'dm_perihelion.cfg')))
    local_script(os.path.join(os.path.dirname(os.path.abspath(out)), 'ph_local.nut'))
