#!/usr/bin/env python3
"""Read a CS:S .nav file and check the layout: reachability, travel times, room coverage.
navstat.py file.nav            report
As a module: load(path) -> {id: Area}, path_time(areas, a, b)"""
import heapq, math, struct, sys
class Area:
    __slots__ = ('id', 'flags', 'x0', 'y0', 'z', 'x1', 'y1', 'z1', 'ne', 'sw', 'con', 'dirs', 'at', 'spots', 'lad')
    def c(s): return ((s.x0 + s.x1) / 2, (s.y0 + s.y1) / 2, (s.z + s.z1 + s.ne + s.sw) / 4)
    def zat(s, x, y):
        u = (x - s.x0) / max(1e-6, s.x1 - s.x0); v = (y - s.y0) / max(1e-6, s.y1 - s.y0)
        return (s.z * (1 - u) + s.ne * u) * (1 - v) + (s.sw * (1 - u) + s.z1 * u) * v
class R:
    def __init__(s, b): s.b, s.o = b, 0
    def __call__(s, f):
        v = struct.unpack_from('<' + f, s.b, s.o); s.o += struct.calcsize('<' + f); return v if len(v) > 1 else v[0]
def load(p, info=None):
    r = R(open(p, 'rb').read()); magic, ver = r('II'); assert magic == 0xFEEDFACE
    sub = r('I') if ver >= 10 else 0; size = r('I'); ana = r('B') if ver >= 14 else 0
    for _ in range(r('H')): n = r('H'); r.o += n
    if ver >= 12: r('B')
    n = r('I'); A = {}
    for _ in range(n):
        a = Area(); a.id = r('I'); a.flags = r('B') if ver <= 8 else r('H') if ver < 13 else r('I')
        a.x0, a.y0, a.z, a.x1, a.y1, a.z1, a.ne, a.sw = r('8f'); a.con = []; a.dirs = []; a.at = []      # dirs: 0 north (-y), 1 east (+x), 2 south (+y), 3 west (-x); at: where the count and the link sit in the file
        for d in range(4):
            o = r.o
            for _ in range(r('I')): a.at.append((o, r.o)); a.con.append(r('I')); a.dirs.append(d)
        a.spots = []
        for _ in range(r('B')): q = r('I3fB'); a.spots.append(q[1:])
        if ver < 15: k = r('B'); r.o += 14 * k
        for _ in range(r('I')): r.o += 10; k = r('B'); r.o += 5 * k
        r('H'); a.lad = []
        for _ in range(2):
            for _ in range(r('I')): a.lad.append(r('I'))
        r('2f')
        if ver >= 11: r('4f')
        if ver >= 16:
            k = r('I'); r.o += 5 * k; r('I')
        if sub: k = r('B'); r.o += 14 * k                 # CS:S keeps approach areas as game data
        A[a.id] = a
    if info is not None: info.update(ver=ver, sub=sub, size=size, analyzed=ana, areas=n, left=len(r.b) - r.o)
    return A
def at(A, x, y, z):
    best = None
    for a in A.values():
        dx, dy = max(a.x0 - x, 0, x - a.x1), max(a.y0 - y, 0, y - a.y1); q = math.hypot(dx, dy)
        dz = abs(a.zat(min(max(x, a.x0), a.x1), min(max(y, a.y0), a.y1)) - z)
        if dz < 40 and q < 60 and (best is None or q + dz * .2 < best[0]): best = (q + dz * .2, a)
    return best and best[1]
def cross(a, b, p):
    x = min(max(p[0], max(a.x0, b.x0)), min(a.x1, b.x1)) if min(a.x1, b.x1) >= max(a.x0, b.x0) else (max(a.x0, b.x0) + min(a.x1, b.x1)) / 2
    y = min(max(p[1], max(a.y0, b.y0)), min(a.y1, b.y1)) if min(a.y1, b.y1) >= max(a.y0, b.y0) else (max(a.y0, b.y0) + min(a.y1, b.y1)) / 2
    return (x, y, b.zat(x, y))
def path(A, s, t, goal=None, avoid=lambda a: False, drop=9999, jump=66):
    """Shortest walk from point s to point t. Returns (length, [points]) or None."""
    a, b = at(A, *s), at(A, *t)
    if not a or not b: return None
    D = {a.id: 0}; P = {a.id: s}; prev = {}; H = [(0, a.id)]
    while H:
        d, i = heapq.heappop(H)
        if d > D[i]: continue
        if i == b.id: break
        for j in A[i].con:
            if j not in A or avoid(A[j]): continue
            p = cross(A[i], A[j], P[i]); up = p[2] - P[i][2] - 0
            q = d + math.dist(P[i][:2], p[:2]) + (20 if up > 24 else 0)
            if q < D.get(j, 1e9): D[j] = q; P[j] = p; prev[j] = i; heapq.heappush(H, (q, j))
    if b.id not in D: return None
    pts = [t]; i = b.id
    while i in prev: pts.append(P[i]); i = prev[i]
    pts = pts[::-1]; return D[b.id] + math.dist(P[b.id][:2], t[:2]), [s] + pts
def reach(A, i, avoid=lambda a: False):
    S = {i}; Q = [i]
    while Q:
        for j in A[Q.pop()].con:
            if j in A and j not in S and not avoid(A[j]): S.add(j); Q.append(j)
    return S
GATES = [(-1016, 346, 0), (-1016, -304, 0), (1016, -346, 0), (1016, 304, 0), (-504, 766, 0), (836, 766, 48), (296, -766, 0), (-836, -766, 0)]
CORE = lambda a: any(a.x0 < x < a.x1 and a.y0 < y < a.y1 and abs(a.c()[2] - z) < 40 for x, y, z in GATES) or any(a.x0 < x < a.x1 and a.y0 < y < a.y1 for x, y in ((1016, 304),)) or max(abs(a.c()[0]) - 1016, abs(a.c()[1]) - 766) > 0   # small layout
ROOMS = {'lobby': (-500, 0, 0), 'laundry': (-520, 230, 0), 'guest 1': (-520, 400, 0), 'guest 2': (-280, 480, 0), "manager's flat": (-470, 20, 136), 'guest 3': (-500, 200, 136), 'guest 4': (-500, 400, 136), 'guest 5': (-280, 480, 136),
  'walkway': (-360, 120, 136), 'balcony': (-520, -150, 136), 'dining': (440, 40, 0), 'kitchen': (500, -340, 0), 'garage': (260, -430, 0), 'lounge': (420, 30, 136), 'storeroom': (500, -240, 136), 'loft': (240, -520, 136), 'catwalk': (400, -280, 136),
  'car': (0, 0, -36), 'car roof': (60, -90, 60), 'pool deep': (600, 600, -64), 'pool shallow': (380, 560, 0), 'deck': (700, 500, 48), 'alley east': (300, -660, 0), 'alley west': (-500, -500, 0), 'garden': (-820, 300, 0), 'yard': (820, -300, 0)}
RINGS = {'back court': (-1400, 0, 0), 'maintenance': (400, 850, 0), 'truck lot': (1150, -300, 0), 'wash': (-300, -1100, -48)}
def lanes(A):
    """Shortest walk from every floor area of a lane into each other lane, and the separate places where lanes touch."""
    import statistics, pace
    core = [A[i] for i in reach(A, at(A, -850, 200, 2).id, CORE)]; L = {a.id: pace.lane(*a.c()) for a in core}; big = [a for a in core if (a.x1 - a.x0) * (a.y1 - a.y0) > 2000]
    for f in ('deck', 'plaza', 'alley'):
        for t in ('deck', 'plaza', 'alley'):
            if f == t: continue
            r = []
            for a in big:
                if L[a.id] != f: continue
                c = a.c(); D = {a.id: 0}; P = {a.id: c}; H = [(0, a.id)]
                while H:
                    d, i = heapq.heappop(H)
                    if L.get(i) == t: r.append((d / 250, c)); break
                    if d > D[i]: continue
                    for j in A[i].con:
                        if j not in L: continue
                        q = cross(A[i], A[j], P[i]); e = d + math.dist(P[i][:2], q[:2])
                        if e < D.get(j, 1e9): D[j] = e; P[j] = q; heapq.heappush(H, (e, j))
            w = max(r); print(f'{f:6s} to {t:6s} median {statistics.median(x[0] for x in r):.2f} s, 90% {sorted(x[0] for x in r)[int(len(r) * .9)]:.2f} s, longest {w[0]:.2f} s from {tuple(map(round, w[1]))}')
def main():
    I = {}; A = load(sys.argv[1], I); print(I)
    if sys.argv[2:3] == ['lanes']: return lanes(A)
    T, C = (-850, 200, 2), (850, -200, 2)
    big = at(A, *T); assert big
    full, core = reach(A, big.id), reach(A, big.id, CORE); back = [a.id for a in A.values() if a.id in full and big.id not in reach(A, a.id)] if len(A) < 6000 else []
    for x, y, z in GATES:
        g = [a for a in A.values() if a.x0 < x + 4 and a.x1 > x - 4 and a.y0 < y + 80 and a.y1 > y - 80 and abs(a.c()[2] - z) < 30] if abs(x) == 1016 else [a for a in A.values() if a.y0 < y + 4 and a.y1 > y - 4 and a.x0 < x + 80 and a.x1 > x - 80 and abs(a.c()[2] - z) < 30]
        print('gate', (x, y), 'areas', len(g), 'deepest', round(max([(a.x1 - a.x0) if abs(x) == 1016 else (a.y1 - a.y0) for a in g], default=0)))
    print(f'reachable from the garden: {len(full)}/{len(A)} areas, small layout {len(core)}; one-way traps {len(back)}', [tuple(map(round, A[i].c())) for i in back[:8]])
    lost = [a for a in A.values() if a.id not in full]; lost.sort(key=lambda a: -(a.x1 - a.x0) * (a.y1 - a.y0)); print('unreachable, largest:', [tuple(map(round, a.c())) for a in lost[:8]])
    sp = 250.0
    for nm, tgt in (('centre west', (-130, 0, -64)), ('centre east', (130, 0, -64)), ('car middle', (0, 0, -36))):
        G = {i: A[i] for i in full}; a, b = path(G, T, tgt, avoid=CORE), path(G, C, tgt, avoid=CORE); print(f'{nm:12s} lodge {a and round(a[0] / sp, 2)} s, diner {b and round(b[0] / sp, 2)} s')
    if len(sys.argv) > 7:
        v = list(map(float, sys.argv[2:8])); q = path(A, v[:3], v[3:], avoid=CORE); print(q and (round(q[0] / sp, 2), [tuple(map(round, k)) for k in q[1]])); return
    for k, v in list(ROOMS.items()) + list(RINGS.items()):
        av = (lambda a: False) if k in RINGS else CORE
        r = [path(A, s, v, avoid=av) for s in (T, C)]; o = path(A, v, T, avoid=av)
        print(f'{k:16s}', 'NO AREA' if not at(A, *v) else ' '.join(f'{x[0] / sp:5.1f}' if x else ' none' for x in r + [o]))
if __name__ == '__main__': main()
