#!/usr/bin/env python3
"""Generate the bot navigation mesh in the running test client and copy it to build/."""
import os, shutil, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from rcon import Rcon
NAV = os.path.join(HERE, '../.work/client/cstrike/maps/dm_dyeworks.nav')
SEEDS = [s for a in ((-620, 480, 146), (-300, 440, 146), (0, 250, 146)) for s in (a, (-a[0], -a[1], a[2]))] + [(0, 90, 146), (0, -90, 146)]
def conn():
    for _ in range(60):
        try: return Rcon()
        except Exception: time.sleep(1)
    raise SystemExit('client not reachable')
if __name__ == '__main__':
    t = time.time(); r = conn(); old = os.path.getmtime(NAV) if os.path.exists(NAV) else 0
    r.cmd('sv_cheats 1; bot_quota 0; bot_kick; jointeam 2'); time.sleep(.4); r.cmd('joinclass 1'); time.sleep(2); r.cmd('god; noclip')
    for x, y, z in SEEDS:                       # the sampler does not cross the stair tops by itself
        r.cmd(f'setpos {x} {y} {z}; setang 80 0 0', .1); time.sleep(.35); print('seed', (x, y, z), r.cmd('nav_mark_walkable', .3).strip()[:90])
    r.cmd('nav_generate')
    while time.time() - t < 170 and not (os.path.exists(NAV) and os.path.getmtime(NAV) > old): time.sleep(1)
    s = -1
    while os.path.getsize(NAV) != s: s = os.path.getsize(NAV); time.sleep(2)
    shutil.copy(NAV, os.path.join(HERE, '../build/dm_dyeworks.nav')); print(f'nav {s} bytes in {time.time() - t:.0f}s')
