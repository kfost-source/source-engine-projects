#!/usr/bin/env python3
"""After a final compile with the client running the map: bake reflections (HDR + LDR), then build the nav mesh for that exact .bsp."""
import os, shutil, subprocess, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from rcon import Rcon
from nav import conn
BSP = os.path.join(HERE, '../.work/client/cstrike/maps/dm_dyeworks.bsp'); t = time.time()
def load():
    r = conn(); r.cmd('map dm_dyeworks'); time.sleep(4)
    for _ in range(40):
        try:
            r = conn()
            if 'dm_dyeworks' in r.cmd('status', .5): break
        except Exception: pass
        time.sleep(1)
    r.cmd('sv_cheats 1; bot_quota 0; bot_kick; mp_freezetime 0; jointeam 2'); time.sleep(.5); r.cmd('joinclass 1'); time.sleep(3); return r
r = conn(); r.cmd('mat_specular 0')
for hdr in (2, 0):
    r.cmd(f'mat_hdr_level {hdr}'); r = load(); m0 = os.path.getmtime(BSP); r.cmd('buildcubemaps'); q = 0; last = None
    for _ in range(45):
        time.sleep(1); st = os.stat(BSP); cur = (st.st_size, st.st_mtime); q = q + 1 if cur == last and st.st_mtime > m0 else 0; last = cur
        if q >= 5: break
    print(f'cubemaps hdr {hdr}: written={os.path.getmtime(BSP) > m0} size={os.path.getsize(BSP)} at {time.time() - t:.0f}s', flush=True); r = conn()
# The engine crashes if it reloads a map it has just rewritten in this mode, so stop here and restart the client instead.
r.cmd('mat_specular 1; mat_hdr_level 2'); shutil.copy(BSP, os.path.join(HERE, '../build/dm_dyeworks.bsp'))
