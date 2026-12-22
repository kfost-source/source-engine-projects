"""Tiny VMF (Valve Map Format) writer used to generate dm_dyeworks.

Everything is built from convex solids described by their face polygons; the
library orients the faces, picks texture axes and serialises to the text
format that vbsp consumes.
"""
import math

# ----------------------------------------------------------------- vectors
def vadd(a, b): return (a[0] + b[0], a[1] + b[1], a[2] + b[2])
def vsub(a, b): return (a[0] - b[0], a[1] - b[1], a[2] - b[2])
def vmul(a, s): return (a[0] * s, a[1] * s, a[2] * s)
def dot(a, b): return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]
def cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])
def vlen(a): return math.sqrt(dot(a, a))
def vnorm(a):
    l = vlen(a)
    return (a[0] / l, a[1] / l, a[2] / l) if l > 1e-12 else (0.0, 0.0, 0.0)
def lerp(a, b, t): return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t)


def fmt(x):
    """Compact number formatting (ints stay ints)."""
    r = round(x)
    if abs(x - r) < 1e-6:
        return str(int(r))
    s = ('%.5f' % x).rstrip('0').rstrip('.')
    return s if s not in ('-0', '') else '0'


def fv(v): return ' '.join(fmt(c) for c in v)


# ----------------------------------------------------------------- materials
class Tex:
    """A material plus how to map it."""
    def __init__(self, mat, scale=0.25, lm=16, align='world', shift=(0, 0), rot=0):
        self.mat, self.scale, self.lm, self.align, self.shift, self.rot = mat, scale, lm, align, shift, rot

    def but(self, **kw):
        d = dict(mat=self.mat, scale=self.scale, lm=self.lm, align=self.align, shift=self.shift, rot=self.rot)
        d.update(kw)
        return Tex(**d)


def as_tex(t):
    return t if isinstance(t, Tex) else Tex(t)


def faces(all=None, top=None, bottom=None, sides=None, n=None, s=None, e=None, w=None):
    """Build a per-face material picker from keyword arguments."""
    def pick(nrm):
        ax = max(range(3), key=lambda i: abs(nrm[i]))
        if ax == 2:
            r = top if nrm[2] > 0 else bottom
        elif ax == 0:
            r = (e if nrm[0] > 0 else w) or sides
        else:
            r = (n if nrm[1] > 0 else s) or sides
        return as_tex(r if r is not None else all)
    return pick


NODRAW = 'TOOLS/TOOLSNODRAW'


def resolve(mat, nrm):
    if callable(mat):
        return as_tex(mat(nrm))
    return as_tex(mat)


# ----------------------------------------------------------------- solids
class Side:
    __slots__ = ('poly', 'tex', 'u', 'v', 'disp', 'id', 'normal', 'tu', 'tv', 'sg')


class Solid:
    def __init__(self):
        self.sides = []
        self.id = 0

    def bounds(self):
        pts = [p for s in self.sides for p in s.poly]
        return (tuple(min(p[i] for p in pts) for i in range(3)), tuple(max(p[i] for p in pts) for i in range(3)))


def _axes(nrm, tex, hint=None):
    """Return (u, v) texture axis vectors for a face."""
    if tex.align == 'face':
        up = hint or (0, 0, 1)
        if abs(dot(vnorm(up), nrm)) > 0.999:
            up = (0, 1, 0) if abs(nrm[1]) < 0.9 else (1, 0, 0)
        u = vnorm(cross(up, nrm))
        v = vnorm(cross(u, nrm))  # points "down" the face
        # for floors/ceilings keep the conventional look
        if abs(nrm[2]) > 0.999 and hint is None:
            u, v = (1, 0, 0), (0, -1, 0)
    elif tex.align == 'along':
        # u runs along the hint direction projected into the plane
        d = vsub(hint, vmul(nrm, dot(hint, nrm)))
        if vlen(d) < 0.05:          # end cap: the hint is parallel to the normal
            d = cross(nrm, (0, 0, 1) if abs(nrm[2]) < 0.9 else (1, 0, 0))
        u = vnorm(d)
        v = vnorm(cross(u, nrm))
    else:
        ax = max(range(3), key=lambda i: abs(nrm[i]))
        if ax == 2:
            u, v = (1, 0, 0), (0, -1, 0)
        elif ax == 0:
            u, v = (0, 1, 0), (0, 0, -1)
        else:
            u, v = (1, 0, 0), (0, 0, -1)
    if tex.rot:
        a = math.radians(tex.rot)
        c, s = math.cos(a), math.sin(a)
        u, v = vadd(vmul(u, c), vmul(v, s)), vadd(vmul(v, c), vmul(u, -s))
    return u, v


def convex(polys, mat, hint=None, uvs=None):
    """Make a Solid from a list of face polygons (each a list of 3+ points).

    Winding does not matter: every face is oriented away from the centroid.
    `mat` is a material name, Tex, or callable(normal)->Tex/name.
    `uvs` optionally maps face index -> (u_axis4, v_axis4) explicit overrides.
    """
    allp = [p for poly in polys for p in poly]
    cen = tuple(sum(p[i] for p in allp) / len(allp) for i in range(3))
    sol = Solid()
    for fi, poly in enumerate(polys):
        poly = [tuple(float(c) for c in p) for p in poly]
        # robust normal (Newell)
        nx = ny = nz = 0.0
        for i in range(len(poly)):
            a, b = poly[i], poly[(i + 1) % len(poly)]
            nx += (a[1] - b[1]) * (a[2] + b[2])
            ny += (a[2] - b[2]) * (a[0] + b[0])
            nz += (a[0] - b[0]) * (a[1] + b[1])
        nrm = vnorm((nx, ny, nz))
        fc = tuple(sum(p[i] for p in poly) / len(poly) for i in range(3))
        if dot(nrm, vsub(fc, cen)) < 0:
            poly.reverse()
            nrm = vmul(nrm, -1)
        s = Side()
        s.poly, s.normal, s.disp, s.id = poly, nrm, None, 0
        s.tex = resolve(mat, nrm)
        s.u, s.v = _axes(nrm, s.tex, hint)
        if uvs and fi in uvs:
            s.u, s.v = uvs[fi]
        sol.sides.append(s)
    return sol


def side_facing(sol, normal):
    """The side of a solid whose outward normal best matches `normal`."""
    return max(sol.sides, key=lambda s: dot(s.normal, normal))


def box(mn, mx, mat, hint=None):
    x0, y0, z0 = mn
    x1, y1, z1 = mx
    assert x1 > x0 and y1 > y0 and z1 > z0, (mn, mx)
    return hexa([(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
                 (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], mat, hint)


def hexa(p, mat, hint=None):
    """Hexahedron from 8 corners: bottom ring p0..p3, top ring p4..p7 (same order)."""
    polys = [[p[0], p[1], p[2], p[3]], [p[4], p[5], p[6], p[7]],
             [p[0], p[1], p[5], p[4]], [p[1], p[2], p[6], p[5]],
             [p[2], p[3], p[7], p[6]], [p[3], p[0], p[4], p[7]]]
    return convex(polys, mat, hint)


def prism(poly2d, z0, z1, mat, top2d=None, wrap=False):
    """Extrude a convex 2D polygon from z0 to z1 (optionally to a different top polygon).

    wrap=True makes the side texture run continuously around the perimeter.
    """
    n = len(poly2d)
    top2d = top2d or poly2d
    bot = [(x, y, z0) for x, y in poly2d]
    top = [(x, y, z1) for x, y in top2d]
    polys = [bot, top]
    for i in range(n):
        j = (i + 1) % n
        polys.append([bot[i], bot[j], top[j], top[i]])
    sol = convex(polys, mat)
    if wrap:
        # orient perimeter consistently and accumulate arc length
        cum = 0.0
        for i in range(n):
            j = (i + 1) % n
            s = sol.sides[2 + i]
            a, b = bot[i], bot[j]
            d = vsub(b, a)
            L = vlen(d)
            u = vnorm(d)
            sc = s.tex.scale
            s.u = u
            s.v = (0, 0, -1)
            s.tex = s.tex.but(shift=(cum / sc - dot(a, u) / sc, s.tex.shift[1]))
            cum += L
    return sol


def ngon(cx, cy, r, n, rot=0.0):
    return [(cx + r * math.cos(rot + 2 * math.pi * i / n), cy + r * math.sin(rot + 2 * math.pi * i / n)) for i in range(n)]


def cylinder(c, r, z0, z1, mat, n=16, r_top=None, rot=None):
    """Vertical cylinder (n-gon prism) centred at c=(x,y)."""
    rot = math.pi / n if rot is None else rot
    return prism(ngon(c[0], c[1], r, n, rot), z0, z1, mat,
                 top2d=None if r_top is None else ngon(c[0], c[1], r_top, n, rot), wrap=True)


def beam(p0, p1, w, h, mat, up=(0, 0, 1), align='along'):
    """Box of cross-section w (sideways) x h (along `up`) running from p0 to p1."""
    d = vnorm(vsub(p1, p0))
    if abs(dot(d, vnorm(up))) > 0.999:
        up = (1, 0, 0)
    side = vnorm(cross(d, up))
    upv = vnorm(cross(side, d))
    a, b = vmul(side, w / 2.0), vmul(upv, h / 2.0)
    ring = lambda o: [vsub(vsub(o, a), b), vsub(vadd(o, a), b), vadd(vadd(o, a), b), vadd(vsub(o, a), b)]
    r0, r1 = ring(p0), ring(p1)
    polys = [r0, r1] + [[r0[i], r0[(i + 1) % 4], r1[(i + 1) % 4], r1[i]] for i in range(4)]
    t = as_tex(mat) if not callable(mat) else None
    if t is not None and align == 'along':
        t = t.but(align='along')
        return convex(polys, t, hint=d)
    return convex(polys, mat)


def pipe(p0, p1, r, mat, n=8):
    """Round pipe between two points (n-gon cross-section)."""
    d = vnorm(vsub(p1, p0))
    up = (0, 0, 1) if abs(d[2]) < 0.9 else (1, 0, 0)
    a = vnorm(cross(d, up))
    b = vnorm(cross(a, d))
    def ring(o):
        return [vadd(o, vadd(vmul(a, r * math.cos(2 * math.pi * (i + .5) / n)), vmul(b, r * math.sin(2 * math.pi * (i + .5) / n)))) for i in range(n)]
    r0, r1 = ring(p0), ring(p1)
    polys = [r0, r1] + [[r0[i], r0[(i + 1) % n], r1[(i + 1) % n], r1[i]] for i in range(n)]
    t = as_tex(mat).but(align='along')
    sol = convex(polys, t, hint=d)
    # wrap texture around the circumference
    seg = 2 * r * math.sin(math.pi / n)
    for i in range(n):
        s = sol.sides[2 + i]
        sc = s.tex.scale
        s.tex = s.tex.but(shift=(s.tex.shift[0], i * seg / sc - dot(r0[i], s.v) / sc))
    return sol


def displacement(x0, y0, x1, y1, z, power, hfunc, afunc, mat, lm=16, scale=0.25):
    """Flat brush whose top face is a displacement following hfunc(x,y) (height above z).

    afunc(x,y) -> 0..255 blend alpha.  Returns a Solid.
    """
    n = (1 << power) + 1
    sol = box((x0, y0, z - 16), (x1, y1, z), faces(all=NODRAW, top=Tex(mat, scale=scale, lm=lm)))
    top = [s for s in sol.sides if s.normal[2] > 0.5][0]
    rows = []
    for i in range(n):            # rows advance along +y
        row = []
        for j in range(n):        # columns advance along +x
            x = x0 + (x1 - x0) * j / (n - 1)
            y = y0 + (y1 - y0) * i / (n - 1)
            row.append((hfunc(x, y), afunc(x, y)))
        rows.append(row)
    top.disp = dict(power=power, start=(x0, y0, z), rows=rows)
    # the engine walks the face winding starting at `start`; make it explicit and CW seen from above
    top.poly = [(x0, y0, z), (x0, y1, z), (x1, y1, z), (x1, y0, z)]
    return sol


# ----------------------------------------------------------------- entities
class Entity:
    def __init__(self, classname, **kv):
        self.kv = {'classname': classname}
        self.kv.update(kv)
        self.solids = []
        self.outputs = []
        self.id = 0


class VMF:
    def __init__(self):
        self.world = []
        self.ents = []
        self._id = 1
        self._sid = 0
        self.worldkv = {}

    # -- building
    def add(self, solid, to=None):
        """Add a solid to the world, or to a brush entity."""
        if isinstance(solid, (list, tuple)):
            for s in solid:
                self.add(s, to)
            return solid
        self._id += 1
        solid.id = self._id
        for s in solid.sides:
            self._sid += 1
            s.id = self._sid
        (self.world if to is None else to.solids).append(solid)
        return solid

    def ent(self, classname, **kv):
        e = Entity(classname, **{k: (v if isinstance(v, str) else (fv(v) if isinstance(v, (tuple, list)) else fmt(v))) for k, v in kv.items()})
        self._id += 1
        e.id = self._id
        self.ents.append(e)
        return e

    def detail(self):
        return self.ent('func_detail')

    def prop(self, model, origin, yaw=0, pitch=0, roll=0, skin=0, solid=6, cls='prop_static', **kv):
        if not model.startswith('models/'):
            model = 'models/' + model
        if not model.endswith('.mdl'):
            model += '.mdl'
        d = dict(model=model, origin=origin, angles=(pitch, yaw, roll), skin=skin, solid=solid)
        if cls == 'prop_static':
            d.update(fademindist=-1, fademaxdist=0, fadescale=1, disableshadows=0, disablevertexlighting=0)
        d.update(kv)
        return self.ent(cls, **d)

    def overlay(self, material, sides, origin, normal, u_axis, w, h, order=0):
        """Projected decal (info_overlay) of size w x h centred at origin on the given Side(s).

        u_axis is the direction of the image's left-to-right; its top points along normal x u_axis.
        The basis has to stay right-handed (U x V = N) or vbsp drops the overlay, so the image is
        turned the right way up with the V texture range instead.
        """
        if not isinstance(sides, (list, tuple)):
            sides = [sides]
        n = vnorm(normal)
        u = vnorm(u_axis)
        v = vnorm(cross(n, u))
        hw, hh = w / 2.0, h / 2.0
        return self.ent('info_overlay', material=material, sides=' '.join(str(s.id) for s in sides), RenderOrder=order,
                        StartU=0, EndU=1, StartV=1, EndV=0, BasisOrigin=origin, BasisU=u, BasisV=v, BasisNormal=n,
                        uv0=(-hw, -hh, 0), uv1=(-hw, hh, 0), uv2=(hw, hh, 0), uv3=(hw, -hh, 0),
                        origin=origin, angles=(0, 0, 0))

    # -- writing
    def _side(self, s, ind):
        t = s.tex
        p = s.poly
        # choose three well-spread points: p[0], p[1] and the vertex giving the largest triangle
        a, b = p[0], p[1]
        best, c = -1, p[2]
        for q in p[2:]:
            ar = vlen(cross(vsub(b, a), vsub(q, a)))
            if ar > best:
                best, c = ar, q
        # VMF wants (p1-p2)x(p3-p2) to point outward
        nn = cross(vsub(a, b), vsub(c, b))
        if dot(nn, s.normal) < 0:
            a, c = c, a
        if s.disp:
            a, b, c = p[0], p[1], p[2]
            nn = cross(vsub(a, b), vsub(c, b))
            assert dot(nn, s.normal) > 0
        o = [f'{ind}side', f'{ind}{{',
             f'{ind}\t"id" "{s.id}"',
             f'{ind}\t"plane" "({fv(a)}) ({fv(b)}) ({fv(c)})"',
             f'{ind}\t"material" "{t.mat.upper()}"',
             f'{ind}\t"uaxis" "[{fv(s.u)} {fmt(t.shift[0])}] {fmt(t.scale)}"',
             f'{ind}\t"vaxis" "[{fv(s.v)} {fmt(t.shift[1])}] {fmt(t.scale)}"',
             f'{ind}\t"rotation" "0"',
             f'{ind}\t"lightmapscale" "{t.lm}"',
             f'{ind}\t"smoothing_groups" "{getattr(s, "sg", 0)}"']
        if s.disp:
            d = s.disp
            n = (1 << d['power']) + 1
            i2 = ind + '\t'
            o += [f'{i2}dispinfo', f'{i2}{{',
                  f'{i2}\t"power" "{d["power"]}"',
                  f'{i2}\t"startposition" "[{fv(d["start"])}]"',
                  f'{i2}\t"flags" "0"', f'{i2}\t"elevation" "0"', f'{i2}\t"subdiv" "0"']
            def block(name, rowfn, count=n):
                o.append(f'{i2}\t{name}')
                o.append(f'{i2}\t{{')
                for i in range(count):
                    o.append(f'{i2}\t\t"row{i}" "{rowfn(i)}"')
                o.append(f'{i2}\t}}')
            block('normals', lambda i: ' '.join('0 0 1' if h >= 0 else '0 0 -1' for h, a in d['rows'][i]))
            block('distances', lambda i: ' '.join(fmt(abs(h)) for h, a in d['rows'][i]))
            block('offsets', lambda i: ' '.join('0 0 0' for _ in range(n)))
            block('offset_normals', lambda i: ' '.join('0 0 1' for _ in range(n)))
            block('alphas', lambda i: ' '.join(fmt(max(0, min(255, a))) for h, a in d['rows'][i]))
            block('triangle_tags', lambda i: ' '.join('9' for _ in range(2 * (n - 1))), n - 1)
            o += [f'{i2}\tallowed_verts', f'{i2}\t{{', f'{i2}\t\t"10" "-1 -1 -1 -1 -1 -1 -1 -1 -1 -1"', f'{i2}\t}}', f'{i2}}}']
        o.append(f'{ind}}}')
        return o

    def _solid(self, sol, ind):
        o = [f'{ind}solid', f'{ind}{{', f'{ind}\t"id" "{sol.id}"']
        for s in sol.sides:
            o += self._side(s, ind + '\t')
        o.append(f'{ind}}}')
        return o

    def write(self, path):
        o = ['versioninfo', '{', '\t"editorversion" "400"', '\t"editorbuild" "8864"', '\t"mapversion" "1"',
             '\t"formatversion" "100"', '\t"prefab" "0"', '}',
             'world', '{', '\t"id" "1"', '\t"mapversion" "1"', '\t"classname" "worldspawn"']
        for k, v in self.worldkv.items():
            o.append(f'\t"{k}" "{v}"')
        for s in self.world:
            o += self._solid(s, '\t')
        o.append('}')
        for e in self.ents:
            o += ['entity', '{', f'\t"id" "{e.id}"']
            for k, v in e.kv.items():
                o.append(f'\t"{k}" "{v}"')
            if e.outputs:
                o += ['\tconnections', '\t{']
                for name, val in e.outputs:
                    o.append(f'\t\t"{name}" "{val}"')
                o.append('\t}')
            for s in e.solids:
                o += self._solid(s, '\t')
            o.append('}')
        with open(path, 'w') as f:
            f.write('\n'.join(o) + '\n')

    def all_solids(self):
        for s in self.world:
            yield None, s
        for e in self.ents:
            for s in e.solids:
                yield e, s
