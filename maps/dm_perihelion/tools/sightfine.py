#!/usr/bin/env python3
"""Fine check that no upper floor or roof can hit a spawn area: every 16 units on both ends, in batches.
sightfine.py [garden|yard] [x0 y0 x1 y1]      the box limits the targets. Needs the phtest plugin on the running map."""
import math, os, re, sys
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, R + '/tools'); import navstat, rcon
D = R + '/../../../srv/css/cstrike/addons/sourcemod/data/'; s = rcon.wait(port=int(os.environ.get('PORT', 27015)), limit=10)
BOX = {'garden': (-1000, -120, -656, 544), 'yard': (656, -544, 1000, 120)}
A = list(navstat.load(R + '/mapsrc/dm_perihelion.nav').values())
def pts(ok, step=16):
    out = {}
    for a in A:
        for x in range(math.ceil(a.x0 / step) * step, int(a.x1) + 1, step):
            for y in range(math.ceil(a.y0 / step) * step, int(a.y1) + 1, step):
                z = a.zat(x, y)
                if ok(x, y, z): out[(x, y, round(z))] = 1
    return list(out)
def lines(v, t):
    for n, L in (('los_a.txt', v), ('los_b.txt', t)): open(D + n, 'w').write(''.join('%.1f %.1f %.1f\n' % tuple(p) for p in L))
    s.cmd('pt_los los_a.txt los_b.txt los_o.txt'); return [tuple(map(int, l.split())) for l in open(D + 'los_o.txt')]
def eyes(core, memo={}):
    """Eyes of players on upper floors and the car roof: crouched, standing, and at the top of a jump where the ceiling allows one."""
    if not memo:
        U = pts(lambda x, y, z: core(x, y) and (z > 100 or (z > 45 and math.hypot(x, y) < 300 and y < 390))); free = set()
        for i in range(0, len(U), 400): b = U[i:i + 400]; free |= {b[p] for p, q in lines([(x, y, z + 64) for x, y, z in b], [(x, y, z + 126) for x, y, z in b]) if p == q}
        memo[0] = [(x, y, z + h) for x, y, z in U for h in ((46, 64, 118) if (x, y, z) in free else (46, 64))]; print(len(U), 'upper places,', len(free), 'with room to jump')
    return memo[0]
def check(name, box=None, quiet=False):
    x0, y0, x1, y1 = box or BOX[name]; core = lambda x, y: abs(x) < 1000 and abs(y) < 750
    V = eyes(core)
    T = [(x, y, z + h) for x, y, z in pts(lambda x, y, z: x0 < x < x1 and y0 < y < y1 and z < 40) for h in (12, 40, 62)]; O = []
    for i in range(0, len(T), 120): O += [(V[a], T[i + b]) for a, b in lines(V, T[i:i + 120])]
    if not quiet: print(f'{name}: {len(V)} x {len(T)} = {len(V) * len(T):,} lines, {len(O)} open')
    return O
if __name__ == '__main__':
    n = [a for a in sys.argv[1:] if a in BOX] or list(BOX); b = [float(a) for a in sys.argv[1:] if re.fullmatch(r'-?[\d.]+', a)]; bad = 0
    for k in n:
        O = check(k, b if len(b) == 4 else None); bad += len(O)
        for v, t in O[::max(1, len(O) // 6)]: print('   from', v, 'to', t)
    sys.exit(bool(bad))
