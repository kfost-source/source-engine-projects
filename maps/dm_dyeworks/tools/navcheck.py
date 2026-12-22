#!/usr/bin/env python3
"""Parse the .nav file: list areas per floor and check that every storey is reachable from both spawns (and back)."""
import os, struct, sys
P = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), '../build/dm_dyeworks.nav')
d = open(P, 'rb').read(); o = 0
def u(f):
    global o
    v = struct.unpack_from('<' + f, d, o); o += struct.calcsize('<' + f); return v if len(v) > 1 else v[0]
def skip(k, f):            # read a count, then skip that many k-byte records
    global o
    c = u(f); o += k * c
magic, ver = u('II'); sub = u('I'); size = u('I'); an = u('B')
for _ in range(u('H')): skip(1, 'H')
u('B'); n = u('I'); A = {}
def area():
    global o
    i, fl = u('II'); a = u('6f'); u('2f'); c = []
    for _ in range(4): c += [u('I') for _ in range(u('I'))]
    skip(17, 'B')
    for _ in range(u('I')): o += 10; skip(5, 'B')
    u('H')
    for _ in range(2): skip(4, 'I')
    o += 24; skip(5, 'I'); o += 4
    A[i] = (a, c, fl)
start = o; ok = False
for extra in (True, False):
    o = start; A.clear()
    try:
        for _ in range(n):
            area()
            if extra: skip(14, 'B')
        if u('I') == 0 and o == len(d): ok = True; break
    except struct.error: pass
print(f'nav v{ver}.{sub} bsp size {size} analysed {an}: {len(A)} of {n} areas parsed,', 'clean' if ok else 'PARSE MISMATCH')
def reach(s, g):
    seen, q = set(s), list(s)
    while q:
        for x in g.get(q.pop(), ()):
            if x not in seen: seen.add(x); q.append(x)
    return seen
g = {i: a[1] for i, a in A.items()}; rg = {}
for i, c in g.items():
    for x in c: rg.setdefault(x, []).append(i)
C = lambda i: tuple((A[i][0][k] + A[i][0][k + 3]) / 2 for k in range(3))
t, ct = [i for i in A if C(i)[0] < -1050], [i for i in A if C(i)[0] > 1050]
up = [i for i in A if C(i)[2] > 130]
rooms = {'Boiling House up': lambda x, y: -736 < x < -224 and y > 160, 'Tower up': lambda x, y: abs(x) < 144 and abs(y) < 144, 'Drying Loft up': lambda x, y: 224 < x < 736 and y < -160, 'bridges': lambda x, y: abs(x) < 224 and 144 < abs(y) < 290}
ft, fc, back = reach(t[:1], g), reach(ct[:1], g), reach(t[:1], rg); bad = 0
for k, f in rooms.items():
    r = [i for i in up if f(*C(i)[:2])]; res = [sum(i in s for i in r) for s in (ft, fc, back)]; bad += not r or min(res[:2]) < len(r)
    print(f'  {k:18s}{len(r):4d} areas, reachable from T {res[0]}, from CT {res[1]}, back out {res[2]}')
print('spawns linked:', ct[0] in ft and t[0] in fc, '| unreachable from T:', len(A) - len(ft), [tuple(round(v) for v in C(i)) for i in A if i not in ft][:8]); sys.exit(bad > 0 or not ok)
