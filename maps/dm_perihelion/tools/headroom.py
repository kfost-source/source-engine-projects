#!/usr/bin/env python3
"""Places in the nav mesh where a standing player does not fit (32 x 32 x 72 hull), grouped. Needs the phtest plugin on the running map."""
import os, sys, collections
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, R + '/tools')
import rcon, navstat
D = R + '/../../../srv/css/cstrike/addons/sourcemod/data/'; P = []
for a in navstat.load(R + '/mapsrc/dm_perihelion.nav').values():
    x0, x1, y0, y1 = a.x0 + 12, a.x1 - 12, a.y0 + 12, a.y1 - 12; nx, ny = max(1, round((x1 - x0) / 24)), max(1, round((y1 - y0) / 24))
    for i in range(nx + 1):
        for j in range(ny + 1): x, y = x0 + (x1 - x0) * i / nx, y0 + (y1 - y0) * j / ny; P.append((x, y, a.zat(x, y)))
open(D + 'std_a.txt', 'w').write(''.join('%.1f %.1f %.1f\n' % p for p in P)); rcon.wait(port=int(os.environ.get('PORT', 27015)), limit=5).cmd('pt_stand std_a.txt std_o.txt')
O = [tuple(map(int, l.split())) for l in open(D + 'std_o.txt')]; g = collections.Counter(); e = {}
for r, x, y, z in O:
    if r < 2: k = (round(x / 96), round(y / 96), round(z / 64), r); g[k] += 1; e.setdefault(k, (x, y, z))
c = collections.Counter(o[0] for o in O); print(f'{len(O)} points: {c[2]} standing, {c[1]} crouching only, {c[0]} blocked')
for r, t in ((1, 'crouch only'), (0, 'blocked')): print(t + ':', ', '.join(f'{e[k]} x{n}' for k, n in g.most_common() if k[3] == r and n > 1))
