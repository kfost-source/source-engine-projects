#!/usr/bin/env python3
"""sweep.py [STEP]   does the client survive looking at everything?  A plain local game on the finished map: the player is put on nav mesh areas all over
the map, at least STEP units apart, and turned through eight directions on each. Prints every spot where the client died."""
import os, re, subprocess, sys, time
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, R + '/tools'); import navstat, rcon
STEP = float(sys.argv[1]) if len(sys.argv) > 1 else 150; CP = int(os.environ.get('CPORT', 27025)); MAP = 'dm_perihelion'; P = []
A = navstat.load(f'{R}/mapsrc/{MAP}.nav')
for a in A.values():
    q = a.c()
    if all((q[0] - p[0]) ** 2 + (q[1] - p[1]) ** 2 + (2 * (q[2] - p[2])) ** 2 > STEP ** 2 for p in P): P.append(q)
def up():
    subprocess.run([R + '/tools/client.sh', 'stop'], capture_output=True); subprocess.run([R + '/tools/client.sh', 'start', '+map', MAP], capture_output=True); time.sleep(8)
    c = rcon.wait(port=CP, limit=30); c.cmd('sv_cheats 1; bot_quota 0; jointeam 2; joinclass 1'); time.sleep(3); c.cmd('noclip; fps_max 0'); return c
c = up(); bad = []; n = 0; t = time.time()
for i, (x, y, z) in enumerate(P):
    for yaw in range(0, 360, 45):
        try:
            c.cmd(f'setpos {x:.0f} {y:.0f} {z + 4:.0f}; setang {(-8, 6)[yaw // 45 % 2]} {yaw} 0'); time.sleep(.09); n += 1
            if yaw == 315: assert c.cmd('getpos').strip()
        except (OSError, EOFError, AssertionError): bad.append((round(x), round(y), round(z), yaw)); print('CRASH near', bad[-1], flush=True); c = up(); break
print(f'{len(P)} places, {n} views, {time.time() - t:.0f} s: {len(bad)} crashes'); subprocess.run([R + '/tools/client.sh', 'stop'], capture_output=True); sys.exit(bool(bad))
