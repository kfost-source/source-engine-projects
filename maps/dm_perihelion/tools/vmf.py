"""Small VMF writer: convex solids, openings, displacements and entities.

Every solid is described by its face polygons. The library orients each face
outwards, picks texture axes and checks convexity, so a bad brush fails here
rather than as a silent "bad surface extents" in vbsp.
"""
import math

EPS = 1e-4


def add(a, b): return (a[0] + b[0], a[1] + b[1], a[2] + b[2])
def sub(a, b): return (a[0] - b[0], a[1] - b[1], a[2] - b[2])
def mul(a, s): return (a[0] * s, a[1] * s, a[2] * s)
def dot(a, b): return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]
def cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])
def norm(a):
    l = math.sqrt(dot(a, a))
    if l < 1e-9:
        raise ValueError('zero-length vector')
    return mul(a, 1.0 / l)


def num(x):
    r = round(x)
    if abs(x - r) < 1e-5:
        return str(int(r))
    return ('%.4f' % x).rstrip('0').rstrip('.')


def vec(v): return ' '.join(num(c) for c in v)


class Tex:
    """Material plus mapping. align: 'world' (seamless over neighbours) or 'face' (for tilted parts)."""
    __slots__ = ('mat', 'scale', 'lm', 'align', 'shift', 'rot')

    def __init__(self, mat, scale=0.25, lm=16, align='world', shift=(0, 0), rot=0):
        self.mat, self.lm, self.align, self.shift, self.rot = mat, lm, align, shift, rot
        self.scale = scale if isinstance(scale, tuple) else (scale, scale)

    def but(self, **kw):
        d = {k: getattr(self, k) for k in self.__slots__}
        d.update(kw)
        return Tex(**d)


def tex(t): return t if isinstance(t, Tex) else Tex(t)


NODRAW = Tex('tools/toolsnodraw')
CLIP = Tex('tools/toolsclip')
PLAYERCLIP = Tex('tools/toolsplayerclip')
SKIP = Tex('tools/toolsskip')
HINT = Tex('tools/toolshint')
AREAPORTAL = Tex('tools/toolsareaportal')
TRIGGER = Tex('tools/toolstrigger')
SKYBOX = Tex('tools/toolsskybox')
INVIS = Tex('tools/toolsinvisible')
BLOCKLIGHT = Tex('tools/toolsblocklight')


def mats(default, top=None, bottom=None, n=None, s=None, e=None, w=None, sides=None):
    """Material picker by facing. Any argument may be a material name or a Tex."""
    def pick(nr):
        if nr[2] > 0.7 and top is not None: return tex(top)
        if nr[2] < -0.7 and bottom is not None: return tex(bottom)
        if abs(nr[2]) <= 0.7:
            for m, d in ((n, (0, 1)), (s, (0, -1)), (e, (1, 0)), (w, (-1, 0))):
                if m is not None and nr[0] * d[0] + nr[1] * d[1] > 0.7:
                    return tex(m)
            if sides is not None: return tex(sides)
        return tex(default)
    return pick


def picker(m): return m if callable(m) else (lambda nr, t=tex(m): t)


class Face:
    __slots__ = ('pts', 'n', 'tex', 'disp', 'lock')

    def __init__(self, pts, n, t, disp=None, lock=None):
        self.pts, self.n, self.tex, self.disp, self.lock = pts, n, t, disp, lock

    def axes(self):
        t, n = self.tex, self.n
        if self.lock: return self.lock
        if t.align == 'world':
            ax = max(range(3), key=lambda i: abs(n[i]) + (0.001 if i == 2 else 0))
            u, v = {2: ((1, 0, 0), (0, -1, 0)), 0: ((0, 1, 0), (0, 0, -1)), 1: ((1, 0, 0), (0, 0, -1))}[ax]
            org = (0, 0, 0)
        else:
            up = (0, 0, 1) if abs(n[2]) < 0.95 else (0, 1, 0)
            u = norm(cross(up, n))
            v = mul(norm(cross(n, u)), -1)
            org = self.pts[0]
        if t.rot:
            c, s = math.cos(math.radians(t.rot)), math.sin(math.radians(t.rot))
            u, v = add(mul(u, c), mul(v, s)), add(mul(v, c), mul(u, -s))
        su = t.shift[0] - dot(org, u) / t.scale[0]
        sv = t.shift[1] - dot(org, v) / t.scale[1]
        return u, su, v, sv


class Solid:
    def __init__(self, polys, mat, disp=None):
        """polys: list of vertex loops. disp: {face index: Displacement}."""
        pk = picker(mat)
        allp = [p for poly in polys for p in poly]
        c = mul(tuple(sum(p[i] for p in allp) for i in range(3)), 1.0 / len(allp))
        self.faces = []
        for i, poly in enumerate(polys):
            n = norm(cross(sub(poly[1], poly[0]), sub(poly[2], poly[0])))
            if dot(n, sub(poly[0], c)) < 0:
                poly = poly[::-1]
                n = mul(n, -1)
            for p in allp:
                if dot(n, sub(p, poly[0])) > 0.05:
                    raise ValueError(f'solid is not convex near {vec(p)} (face normal {vec(n)})')
            self.faces.append(Face(poly, n, pk(n), (disp or {}).get(i)))
        self.lo = tuple(min(p[i] for p in allp) for i in range(3))
        self.hi = tuple(max(p[i] for p in allp) for i in range(3))
        if min(self.hi[i] - self.lo[i] for i in range(3)) < 0.5:
            raise ValueError(f'solid too thin: {self.lo} {self.hi}')

    def moved(self, f):
        s = Solid.__new__(Solid)
        s.faces = []
        for fc in self.faces:
            pts = [f(p) for p in fc.pts]
            n = norm(cross(sub(pts[1], pts[0]), sub(pts[2], pts[0])))
            u, su, v, sv = fc.axes(); o = f((0, 0, 0)); a, b = sub(f(u), o), sub(f(v), o)          # texture lock
            lk = (a, su + (dot(fc.pts[0], u) - dot(pts[0], a)) / fc.tex.scale[0], b, sv + (dot(fc.pts[0], v) - dot(pts[0], b)) / fc.tex.scale[1])
            s.faces.append(Face(pts, n, fc.tex, fc.disp, lk))
        allp = [p for fc in s.faces for p in fc.pts]
        s.lo = tuple(min(p[i] for p in allp) for i in range(3))
        s.hi = tuple(max(p[i] for p in allp) for i in range(3))
        return s


# ------------------------------------------------------------------ shapes
def box(x0, y0, z0, x1, y1, z1, mat):
    x0, x1 = sorted((x0, x1)); y0, y1 = sorted((y0, y1)); z0, z1 = sorted((z0, z1))
    a, b, c, d = (x0, y0), (x1, y0), (x1, y1), (x0, y1)
    return prism([a, b, c, d], z0, z1, mat)


def prism(poly, z0, z1, mat, top=None):
    """Vertical prism over a convex xy polygon. top: optional polygon for the upper ring (tapers)."""
    n = len(poly)
    lo = [(p[0], p[1], z0) for p in poly]
    hi = [(p[0], p[1], z1) for p in (top or poly)]
    return Solid([lo[::-1], hi] + [[lo[i], lo[(i + 1) % n], hi[(i + 1) % n], hi[i]] for i in range(n)], mat)


def ramp(x0, y0, x1, y1, z0, zlow, zhigh, direction, mat):
    """Wedge whose top rises from zlow to zhigh towards direction n/s/e/w; bottom at z0."""
    h = {'e': (zlow, zhigh, zhigh, zlow), 'w': (zhigh, zlow, zlow, zhigh),
         'n': (zlow, zlow, zhigh, zhigh), 's': (zhigh, zhigh, zlow, zlow)}[direction]
    base = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    lo = [(p[0], p[1], z0) for p in base]
    hi = [(p[0], p[1], h[i]) for i, p in enumerate(base)]
    polys = [lo[::-1]]
    keep = [i for i in range(4) if h[i] > z0 + EPS]
    if len(keep) == 4:
        polys.append(hi)
        polys += [[lo[i], lo[(i + 1) % 4], hi[(i + 1) % 4], hi[i]] for i in range(4)]
    else:
        polys.append([hi[i] if i in keep else lo[i] for i in range(4)])
        for i in range(4):
            j = (i + 1) % 4
            loop = [lo[i], lo[j]] + ([hi[j]] if j in keep else []) + ([hi[i]] if i in keep else [])
            if len(loop) > 2:
                polys.append(loop)
    return Solid(polys, mat)


def hull(poly_xz, y0, y1, mat, axis='y'):
    """Extrude a convex profile. axis 'y': profile is (x, z); axis 'x': profile is (y, z)."""
    def P(a, z, t): return (a, t, z) if axis == 'y' else (t, a, z)
    n = len(poly_xz)
    A = [P(p[0], p[1], y0) for p in poly_xz]
    B = [P(p[0], p[1], y1) for p in poly_xz]
    return Solid([A, B[::-1]] + [[A[i], A[(i + 1) % n], B[(i + 1) % n], B[i]] for i in range(n)], mat)


def ngon(cx, cy, r, n, start=0.0):
    return [(cx + r * math.cos(math.radians(start) + 2 * math.pi * i / n),
             cy + r * math.sin(math.radians(start) + 2 * math.pi * i / n)) for i in range(n)]


def cylinder(cx, cy, r, z0, z1, mat, n=12, start=None, r_top=None):
    st = 180.0 / n if start is None else start
    return prism(ngon(cx, cy, r, n, st), z0, z1, mat, ngon(cx, cy, r_top, n, st) if r_top else None)


def ring(cx, cy, r0, r1, z0, z1, mat, n=24, a0=0.0, a1=360.0):
    """Wall segment ring between radii r0<r1 from angle a0 to a1 (degrees)."""
    out = []
    for i in range(n):
        t0, t1 = (math.radians(a0 + (a1 - a0) * k / n) for k in (i, i + 1))
        out.append(prism([(cx + r0 * math.cos(t0), cy + r0 * math.sin(t0)), (cx + r1 * math.cos(t0), cy + r1 * math.sin(t0)),
                          (cx + r1 * math.cos(t1), cy + r1 * math.sin(t1)), (cx + r0 * math.cos(t1), cy + r0 * math.sin(t1))],
                         z0, z1, mat))
    return out


def tube(p0, p1, r, mat, n=8):
    """Round bar between two points."""
    d = norm(sub(p1, p0))
    u = norm(cross(d, (0, 0, 1) if abs(d[2]) < 0.9 else (1, 0, 0)))
    v = cross(d, u)
    ringp = [add(mul(u, r * math.cos(2 * math.pi * i / n)), mul(v, r * math.sin(2 * math.pi * i / n))) for i in range(n)]
    A, B = [add(p0, q) for q in ringp], [add(p1, q) for q in ringp]
    return Solid([A, B[::-1]] + [[A[i], A[(i + 1) % n], B[(i + 1) % n], B[i]] for i in range(n)], mat)


def wall(axis, at0, at1, a0, a1, z0, z1, mat, holes=()):
    """Straight wall with rectangular openings.

    axis 'x': the wall runs along x from a0 to a1 and is at0..at1 thick in y ('y' likewise).
    holes: (start, end, bottom, top) in wall coordinates.
    """
    cuts = sorted({a0, a1, *[min(max(h[i], a0), a1) for h in holes for i in (0, 1)]})
    out = []
    cols = []
    for lo, hi in zip(cuts, cuts[1:]):
        if hi - lo < EPS:
            continue
        spans = [(z0, z1)]
        for h in holes:
            if h[0] <= lo + EPS and h[1] >= hi - EPS:
                nxt = []
                for s in spans:
                    if h[2] > s[0] + EPS: nxt.append((s[0], min(s[1], h[2])))
                    if h[3] < s[1] - EPS: nxt.append((max(s[0], h[3]), s[1]))
                spans = [s for s in nxt if s[1] - s[0] > EPS]
        if cols and cols[-1][2] == spans and abs(cols[-1][1] - lo) < EPS:
            cols[-1][1] = hi
        else:
            cols.append([lo, hi, spans])
    for lo, hi, spans in cols:
        for s in spans:
            out.append(box(lo, at0, s[0], hi, at1, s[1], mat) if axis == 'x' else box(at0, lo, s[0], at1, hi, s[1], mat))
    return out


def slab(x0, y0, x1, y1, z0, z1, mat, holes=()):
    """Horizontal slab with rectangular (x0, y0, x1, y1) holes."""
    xs = sorted({x0, x1, *[min(max(h[i], x0), x1) for h in holes for i in (0, 2)]})
    out = []
    for lo, hi in zip(xs, xs[1:]):
        hs = [(h[1], h[3], z0 - 1, z1 + 1) for h in holes if h[0] <= lo + EPS and h[2] >= hi - EPS]
        for s in wall('y', lo, hi, y0, y1, z0, z1, mat, hs):
            out.append(s)
    return out


def rotate(solids, center, yaw=0.0, pitch=0.0, roll=0.0):
    """Rotate solids about a point: roll about x, then pitch about y, then yaw about z (degrees)."""
    cy, sy = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    cp, sp = math.cos(math.radians(pitch)), math.sin(math.radians(pitch))
    cr, sr = math.cos(math.radians(roll)), math.sin(math.radians(roll))

    def f(p):
        x, y, z = sub(p, center)
        y, z = y * cr - z * sr, y * sr + z * cr
        x, z = x * cp + z * sp, -x * sp + z * cp
        x, y = x * cy - y * sy, x * sy + y * cy
        return add((x, y, z), center)
    return [s.moved(f) for s in solids], f


def split(s, ax, at):
    """Cut a convex solid at an axis plane; returns the parts. Cut faces are nodraw."""
    if at <= s.lo[ax] + 0.01 or at >= s.hi[ax] - 0.01: return [s]
    out = []
    for sg in (1, -1):
        faces, cap = [], []
        for f in s.faces:
            pts, q = [], f.pts
            for i, p in enumerate(q):
                r = q[(i + 1) % len(q)]; a, b = (at - p[ax]) * sg, (at - r[ax]) * sg
                if a >= -EPS: pts.append(p)
                if (a > EPS and b < -EPS) or (a < -EPS and b > EPS): m = add(p, mul(sub(r, p), a / (a - b))); pts.append(m)
            u = []
            for p in pts:
                if not any(dot(sub(p, k), sub(p, k)) < 1e-6 for k in u): u.append(p)
            if len(u) >= 3 and not all(abs(p[ax] - at) < 1e-3 for p in u): faces.append(Face(u, f.n, f.tex, None, f.lock))
            for p in u:
                if abs(p[ax] - at) < 1e-3 and not any(dot(sub(p, k), sub(p, k)) < 1e-6 for k in cap): cap.append(p)
        n = tuple(sg if i == ax else 0 for i in range(3)); c = mul(tuple(sum(p[i] for p in cap) for i in range(3)), 1 / len(cap))
        o = [i for i in range(3) if i != ax]; cap.sort(key=lambda p: math.atan2(p[o[1]] - c[o[1]], p[o[0]] - c[o[0]]))
        if dot(norm(cross(sub(cap[1], cap[0]), sub(cap[2], cap[0]))), n) < 0: cap.reverse()
        k = Solid.__new__(Solid); k.faces = faces + [Face(cap, n, NODRAW)]
        ap = [p for f in k.faces for p in f.pts]; k.lo = tuple(min(p[i] for p in ap) for i in range(3)); k.hi = tuple(max(p[i] for p in ap) for i in range(3)); out.append(k)
    return out


def fitted(s, mat, px=(512, 512), keep=(), lm=16):
    """Stretch one texture over every face of a box (labels, crates, signs)."""
    for f in s.faces:
        if any(dot(f.n, k) > 0.9 for k in keep): continue
        f.tex = Tex(mat, 1, lm, 'face'); u, _, v, _ = f.axes()
        w, h = (max(dot(p, a) for p in f.pts) - min(dot(p, a) for p in f.pts) for a in (u, v))
        f.tex = Tex(mat, (w / px[0], h / px[1]), lm, 'face')
        # start the texture at the top left corner, not at whichever corner comes first
        o = f.pts[0]; f.tex.shift = ((dot(o, u) - min(dot(p, u) for p in f.pts)) / f.tex.scale[0], (dot(o, v) - min(dot(p, v) for p in f.pts)) / f.tex.scale[1])
    return s


# ------------------------------------------------------------- displacements
class Displacement:
    """Height field on a quad face. height(x, y, z) gives the offset along the face normal at that base point."""

    def __init__(self, height, power=3, alpha=None):
        self.height, self.power, self.alpha = height, power, alpha


def terrain(x0, y0, x1, y1, zbase, mat, height, power=3, thickness=16, alpha=None):
    """One displacement patch; keep neighbours on a shared grid so their edges sew."""
    lo, hi = zbase - thickness, zbase
    p = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    L = [(a, b, lo) for a, b in p]
    H = [(a, b, hi) for a, b in p]
    polys = [H, L[::-1]] + [[L[i], L[(i + 1) % 4], H[(i + 1) % 4], H[i]] for i in range(4)]
    pk = tex(mat)
    return Solid(polys, lambda n: pk if n[2] > 0.7 else NODRAW, {0: Displacement(height, power, alpha)})


# --------------------------------------------------------------------- map
class Entity:
    def __init__(self, cls, solids=None, outputs=None, **kv):
        self.cls, self.solids, self.outputs, self.kv = cls, solids or [], outputs or [], kv


class Map:
    def __init__(self, **world):
        self.world = dict(classname='worldspawn', mapversion='1', **world)
        self.solids, self.ents = [], []
        self._id = 0

    def add(self, *items):
        """Add world solids (nested lists allowed)."""
        for it in items:
            if isinstance(it, (list, tuple)):
                self.add(*it)
            else:
                self.solids.append(it)

    def ent(self, cls, origin=None, angles=None, solids=None, outputs=None, **kv):
        flat = []
        def walk(s):
            for i in s:
                walk(i) if isinstance(i, (list, tuple)) else flat.append(i)
        walk(solids or [])
        if origin is not None: kv['origin'] = vec(origin)
        if angles is not None: kv['angles'] = vec(angles)
        e = Entity(cls, flat, outputs, **{k: (v if isinstance(v, str) else vec(v) if isinstance(v, (tuple, list)) else num(v)) for k, v in kv.items()})
        self.ents.append(e)
        return e

    def detail(self, *solids): return self.ent('func_detail', solids=solids)

    def nid(self):
        self._id += 1
        return self._id

    def _solid(self, s, out, ind):
        t = '\t' * ind
        out.append(f'{t}solid\n{t}{{\n{t}\t"id" "{self.nid()}"\n')
        for f in s.faces:
            # Hammer wants plane points clockwise seen from outside
            a, b, c = f.pts[2], f.pts[1], f.pts[0]
            u, su, v, sv = f.axes()
            out.append(f'{t}\tside\n{t}\t{{\n{t}\t\t"id" "{self.nid()}"\n'
                       f'{t}\t\t"plane" "({vec(a)}) ({vec(b)}) ({vec(c)})"\n'
                       f'{t}\t\t"material" "{f.tex.mat.upper()}"\n'
                       f'{t}\t\t"uaxis" "[{vec(u)} {num(su % 4096)}] {num(f.tex.scale[0])}"\n'
                       f'{t}\t\t"vaxis" "[{vec(v)} {num(sv % 4096)}] {num(f.tex.scale[1])}"\n'
                       f'{t}\t\t"rotation" "0"\n{t}\t\t"lightmapscale" "{f.tex.lm}"\n{t}\t\t"smoothing_groups" "0"\n')
            if f.disp:
                self._disp(f, out, ind + 2)
            out.append(f'{t}\t}}\n')
        out.append(f'{t}}}\n')

    def _disp(self, f, out, ind):
        """Rows advance along corner 0 -> 1, columns along 0 -> 3, corners clockwise seen from outside (vbsp's order)."""
        t, d = '\t' * ind, f.disp
        n = (1 << d.power) + 1
        cw = f.pts[::-1]; sp = cw[0]
        lerp = lambda a, b, k: add(a, mul(sub(b, a), k))
        rows_d, rows_a = [], []
        for r in range(n):
            e0, e1 = lerp(cw[0], cw[1], r / (n - 1)), lerp(cw[3], cw[2], r / (n - 1))
            P = [lerp(e0, e1, c / (n - 1)) for c in range(n)]
            rows_d.append([d.height(*q) for q in P]); rows_a.append([d.alpha(*q) if d.alpha else 0 for q in P])
        nv = vec(f.n); neg = vec(mul(f.n, -1))
        out.append(f'{t}dispinfo\n{t}{{\n{t}\t"power" "{d.power}"\n{t}\t"startposition" "[{vec(sp)}]"\n'
                   f'{t}\t"elevation" "0"\n{t}\t"subdiv" "0"\n')
        out.append(f'{t}\tnormals\n{t}\t{{\n' + ''.join(
            f'{t}\t\t"row{r}" "{" ".join(nv if h >= 0 else neg for h in rows_d[r])}"\n' for r in range(n)) + f'{t}\t}}\n')
        out.append(f'{t}\tdistances\n{t}\t{{\n' + ''.join(
            f'{t}\t\t"row{r}" "{" ".join(num(abs(h)) for h in rows_d[r])}"\n' for r in range(n)) + f'{t}\t}}\n')
        out.append(f'{t}\talphas\n{t}\t{{\n' + ''.join(
            f'{t}\t\t"row{r}" "{" ".join(num(a) for a in rows_a[r])}"\n' for r in range(n)) + f'{t}\t}}\n')
        k = 1 << d.power
        out.append(f'{t}\ttriangle_tags\n{t}\t{{\n' + ''.join(
            f'{t}\t\t"row{r}" "{" ".join(["9"] * (2 * k))}"\n' for r in range(k)) + f'{t}\t}}\n')
        out.append(f'{t}\tallowed_verts\n{t}\t{{\n{t}\t\t"10" "{" ".join(["-1"] * 10)}"\n{t}\t}}\n{t}}}\n')

    def write(self, path):
        self._id = 0
        out = ['versioninfo\n{\n\t"editorversion" "400"\n\t"editorbuild" "8000"\n\t"mapversion" "1"\n\t"formatversion" "100"\n\t"prefab" "0"\n}\n'
               'visgroups\n{\n}\nviewsettings\n{\n\t"bSnapToGrid" "1"\n\t"bShowGrid" "1"\n\t"nGridSpacing" "16"\n}\n']
        out.append(f'world\n{{\n\t"id" "{self.nid()}"\n' + ''.join(f'\t"{k}" "{v}"\n' for k, v in self.world.items()))
        for s in self.solids:
            self._solid(s, out, 1)
        out.append('}\n')
        for e in self.ents:
            out.append(f'entity\n{{\n\t"id" "{self.nid()}"\n\t"classname" "{e.cls}"\n' + ''.join(f'\t"{k}" "{v}"\n' for k, v in e.kv.items()))
            if e.outputs:
                out.append('\tconnections\n\t{\n' + ''.join(f'\t\t"{o[0]}" "{o[1]}"\n' for o in e.outputs) + '\t}\n')
            for s in e.solids:
                self._solid(s, out, 1)
            out.append('}\n')
        out.append('cameras\n{\n\t"activecamera" "-1"\n}\n')
        with open(path, 'w') as f:
            f.write(''.join(out))
        return dict(world_solids=len(self.solids), entities=len(self.ents),
                    entity_solids=sum(len(e.solids) for e in self.ents))
