#!/usr/bin/env python3
"""Test every drop and climb in a nav mesh with player-sized traces in the running map, and take out the ones nobody can make.
navlinks.py file.nav [--all] [--fix]   --all: level links too.      needs tools/server.sh running this map and the phtest plugin
The generator joins areas at a corner it once walked over. After merging, the bot is sent to the middle of the shared edge, where a floor, wall or rail may be in the way."""
import os, struct, sys
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, R + '/tools'); import navstat, rcon
f = [a for a in sys.argv[1:] if not a.startswith('--')][0]; A = navstat.load(f); D = R + '/../../../srv/css/cstrike/addons/sourcemod/data/'
s = rcon.wait(port=int(os.environ.get('PORT', 27015)), limit=20); L = []; T = []
for a in A.values():
    for b, d, at in zip(a.con, a.dirs, a.at):
        b = A[b]; ns = d in (0, 2); lo, hi = (max(a.x0, b.x0), min(a.x1, b.x1)) if ns else (max(a.y0, b.y0), min(a.y1, b.y1))
        sg = 1 if d in (1, 2) else -1; ea, eb = {0: (a.y0, b.y1), 1: (a.x1, b.x0), 2: (a.y1, b.y0), 3: (a.x0, b.x1)}[d]
        pt = lambda m, w: (m, w) if ns else (w, m); m = (lo + hi) / 2; za, zb = a.zat(*pt(m, ea)), b.zat(*pt(m, eb))
        if abs(za - zb) < 19 and '--all' not in sys.argv: continue
        P = []; n = max(1, min(9, int((hi - lo) // 12)))                    # places along the edge, and how far past it the drop may begin: the bot itself looks up to 75 units ahead
        for i in range(n):
            m = lo + (hi - lo) * (i + .5) / n; p = pt(m, ea - sg * min(20, abs(a.x1 - a.x0 if not ns else a.y1 - a.y0) / 2)); w = min(24, abs(b.x1 - b.x0 if not ns else b.y1 - b.y0) / 2)
            for past in ((w, w + 25, w + 50, w + 75) if za > zb else (w,)): q = pt(m, eb + sg * past); P.append((*p, a.zat(*p) + 1, *q, b.zat(*pt(m, eb + sg * w))))
        L.append((a, b, at, za - zb, len(T), n, P[0], len(P) // n)); T += P
open(D + 'links.txt', 'w').write('\n'.join(' '.join(f'{v:.1f}' for v in p) for p in T) + '\n'); print(s.cmd('pt_link links.txt links_out.txt').strip())
r = [tuple(map(float, l.split())) for l in open(D + 'links_out.txt')]; assert len(r) == len(T), (len(r), len(T))
res = []
for a, b, at, dz, i, n, p, k in L: res.append((sum(any(r[i + j * k + q][0] for q in range(k)) for j in range(n)) / n, a, b, at, dz, p))
bad = [x for x in res if x[0] < .5]; print(f'{len(L)} drops and climbs: {sum(x[0] == 0 for x in res)} impossible, {sum(0 < x[0] < .5 for x in res)} possible along less than half of the edge')
for ok, a, b, at, dz, p in sorted(bad, key=lambda x: -abs(x[4])): print(f'  {a.id:5d} -> {b.id:5d}  {"down" if dz > 0 else "up"} {abs(dz):3.0f} from ({p[0]:.0f}, {p[1]:.0f}, {p[2]:.0f}) to ({p[3]:.0f}, {p[4]:.0f}, {p[5]:.0f}), possible on {ok:.0%} of the edge')
# never cut a place off: put links back until everything that was reachable, both ways, still is
def whole(cut):
    F = {i: [b for b, at in zip(a.con, a.at) if at not in cut] for i, a in A.items()}; B = {i: [] for i in A}
    for i, L_ in F.items():
        for j in L_: B[j].append(i)
    def go(G, s0):
        S = {s0}; Q = [s0]
        while Q:
            for j in G[Q.pop()]:
                if j not in S: S.add(j); Q.append(j)
        return S
    s0 = navstat.at(A, 60, -640, 0).id; return go(F, s0), go(B, s0)
cut = {x[3] for x in bad}; F0, B0 = whole(set()); kept = 0
for x in sorted(bad, key=lambda x: -x[0]):
    F1, B1 = whole(cut)
    if F1 == F0 and B1 == B0: break
    F2, B2 = whole(cut - {x[3]})
    if len(F2) + len(B2) > len(F1) + len(B1): cut.discard(x[3]); kept += 1; print(f'  kept {x[1].id} -> {x[2].id}: the only way')
# places a bot can enter but never leave: remove the way in
F1, B1 = whole(cut); dead = {at for i, a in A.items() if i in B1 for b, at in zip(a.con, a.at) if b not in B1 and at not in cut}; ends = {b for i, a in A.items() if i in B1 for b in a.con if b not in B1}
if dead: print(f'dead ends: {len(dead)} links into', [tuple(map(round, A[b].c())) for b in ends]); cut |= dead
F1, B1 = whole(cut); print(f'reachable areas {len(F0)} before, {len(F1)} after; can get back {len(B0)} before, {len(B1)} after; {len(cut)} links to remove, {kept} kept')
if '--fix' in sys.argv and cut:
    B = bytearray(open(f, 'rb').read())
    for cnt, o in sorted(cut, key=lambda q: -q[1]): B[o:o + 4] = b''; struct.pack_into('<I', B, cnt, struct.unpack_from('<I', B, cnt)[0] - 1)
    open(f, 'wb').write(B); N = navstat.load(f); assert sum(len(a.con) for a in N.values()) == sum(len(a.con) for a in A.values()) - len(cut); print('removed', len(cut), 'links')
