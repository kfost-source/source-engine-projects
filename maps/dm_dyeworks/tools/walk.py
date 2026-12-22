#!/usr/bin/env python3
"""Drive a real player along routes (no noclip) and report where it ends up."""
import os, re, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from rcon import Rcon
R = {  # name: (x, y, z, yaw, seconds, test(x, y, z feet))
 'court stair N': (330, 248, 2, 180, 2.4, lambda x, y, z: z > 140), 'court stair S': (-330, -248, 2, 0, 2.4, lambda x, y, z: z > 140),
 'house stair N': (-420, 618, 2, 180, 1.9, lambda x, y, z: z > 140), 'house stair S': (420, -618, 2, 0, 1.9, lambda x, y, z: z > 140),
 'bridge to house N': (0, 248, 146, 180, 1.6, lambda x, y, z: z > 140 and x < -240), 'bridge to tower N': (0, 252, 146, 270, 1.0, lambda x, y, z: z > 140 and y < 125),
 'bridge to house S': (0, -248, 146, 0, 1.6, lambda x, y, z: z > 140 and x > 240), 'bridge to tower S': (0, -252, 146, 90, 1.0, lambda x, y, z: z > 140 and y > -125),
 'hoist drop N': (-620, 360, 146, 0, .7, lambda x, y, z: z < 100), 'hoist drop S': (620, -360, 146, 180, .7, lambda x, y, z: z < 100),
 'T centre door': (-1040, 0, 2, 0, 1.0, lambda x, y, z: x > -880), 'CT centre door': (1040, 0, 2, 180, 1.0, lambda x, y, z: x < 880),
 'T side door': (-1184, 250, 2, 90, .8, lambda x, y, z: y > 350), 'CT side door': (1184, -250, 2, 270, .8, lambda x, y, z: y < -350)}
if __name__ == '__main__':
    r = Rcon(); r.cmd('sv_cheats 1; mp_ignore_round_win_conditions 1; bot_quota 0; bot_kick; mp_limitteams 0; mp_autoteambalance 0; jointeam 2'); time.sleep(.4); r.cmd('joinclass 1; mp_restartgame 1'); time.sleep(5); bad = 0
    r.cmd('god; slot3')
    for n, (x, y, z, w, t, f) in R.items():
        for attempt in (1, 2, 3):              # a round restart can swallow a try: repeat before calling it a failure
          r.cmd(f'setpos {x} {y} {z}; setang 0 {w} 0', .1); time.sleep(.25); r.cmd('+forward', .02); time.sleep(t); r.cmd('-forward', .05)
          g = re.search(r'setpos (-?[\d.]+) (-?[\d.]+) (-?[\d.]+)', r.cmd('getpos', .15)); p = tuple(round(float(v)) for v in g.groups()) if g else None
          ok = bool(p) and f(p[0], p[1], p[2] - 64)
          if ok: break
        bad += not ok; print(f'{"ok  " if ok else "FAIL"} {n:20s} ends at', p and (p[0], p[1], p[2] - 64))
    sys.exit(bad > 0)
