#!/usr/bin/env python3
"""Line-of-sight report on the running map: spawn area shielding, spawn-to-spawn, longest sightlines, share of engagement distances.
Points come from the nav mesh, so only places a player can stand are tested. Needs the phtest plugin."""
import math, os, sys, collections
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, R + '/tools'); sys.path.insert(0, R + '/mapsrc'); sys.argv = sys.argv[:1] + sys.argv[1:]
import rcon, navstat, generate as g
D = R + '/../../../srv/css/cstrike/addons/sourcemod/data/'
A = list(navstat.load(R + '/mapsrc/dm_perihelion.nav').values())
def grid(a, step=48):                                         # points inside a nav area
    nx, ny = max(1, round((a.x1 - a.x0) / step)), max(1, round((a.y1 - a.y0) / step)); z = a.c()[2]
    return [(a.x0 + (a.x1 - a.x0) * (i + .5) / nx, a.y0 + (a.y1 - a.y0) * (j + .5) / ny, a.z(a.x0 + (a.x1 - a.x0) * (i + .5) / nx, a.y0 + (a.y1 - a.y0) * (j + .5) / ny) if hasattr(a, 'z') and callable(a.z) else z) for i in range(nx) for j in range(ny)]
P = [p for a in A for p in grid(a)]
def los(v, t, name):
    for n, L in (('los_a.txt', v), ('los_b.txt', t)): open(D + n, 'w').write(''.join('%.1f %.1f %.1f\n' % tuple(p) for p in L))
    print(name + ':', rcon.wait(port=int(os.environ.get('PORT', 27015)), limit=5).cmd('pt_los los_a.txt los_b.txt los_o.txt').strip())
    return [tuple(map(int, l.split())) for l in open(D + 'los_o.txt')]
eye = lambda p, h=64: (p[0], p[1], p[2] + h)
inside = {'garden': lambda x, y: -1000 < x < -656 and -120 < y < 544, 'yard': lambda x, y: 656 < x < 1000 and -544 < y < 120}
core = lambda p: abs(p[0]) < 1000 and abs(p[1]) < 750
upper = [p for p in P if core(p) and (p[2] > 100 or (p[2] > 45 and math.hypot(p[0], p[1]) < 300 and p[1] < 390))]; bad = 0
print(len(P), 'standing points,', len(upper), 'on upper floors or the car roof')
for k, f in inside.items():
    T = [p for p in P if f(p[0], p[1]) and p[2] < 40]; V = [eye(p, h) for p in upper for h in (46, 64, 118)]     # crouched, standing, top of a jump
    o = los(V, [eye(p, h) for p in T for h in (12, 40, 62)], k + ' from upper floors'); bad += len(o)
    c = collections.Counter(tuple(round(q) for q in V[i]) for i, j in o)
    for q, n in c.most_common(6): print('   exposed from', q, n, 'lines, e.g. to', tuple(round(v) for v in eye(T[next(j for i, j in o if tuple(round(w) for w in V[i]) == q) // 3], 0)))
    if k == 'garden': ga = T
print('spawn area to spawn area:', len(los([eye(p) for p in ga], [eye(p) for p in T], 'garden to yard')), 'open')
S = [p for p in P if core(p)][::3]; o = los([eye(p) for p in S], [eye(p) for p in S], 'core sightlines'); d = [math.dist(S[i], S[j]) for i, j in o if i < j]
d.sort(); q = lambda f: d[int(len(d) * f)]
print(f'sightline lengths: median {q(.5):.0f}, p90 {q(.9):.0f}, p99 {q(.99):.0f}; {100 * sum(300 <= x <= 900 for x in d) / len(d):.0f}% are 300-900')
for i, j in sorted((p for p in o if p[0] < p[1]), key=lambda p: -math.dist(S[p[0]], S[p[1]]))[:400:80]: print(f'   {math.dist(S[i], S[j]):.0f}: {tuple(round(v) for v in S[i])} to {tuple(round(v) for v in S[j])}')
