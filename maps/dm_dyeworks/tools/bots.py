#!/usr/bin/env python3
"""Bot match: samples every bot's position for ~50 s and reports how the map is used.  bots.py [bots] [seconds]"""
import json, os, re, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from rcon import Rcon
LOG = os.path.join(HERE, '../.work/client/cstrike/console.log'); n, dur = int((sys.argv + [10])[1]) if len(sys.argv) > 1 else 10, float(sys.argv[2]) if len(sys.argv) > 2 else 50
r = Rcon()
r.cmd('sv_cheats 1; mp_ignore_round_win_conditions 0; mp_limitteams 0; mp_autoteambalance 0; mp_freezetime 0; mp_roundtime 3; mp_buytime 1; mp_startmoney 8000; bot_difficulty 2; bot_join_after_player 0; bot_chatter off; bot_quota_mode normal; spectate')
time.sleep(1); r.cmd(f'bot_quota {n}; mp_restartgame 1'); time.sleep(3); mark = os.path.getsize(LOG); t0 = time.time(); pts, last, still = [], {}, {}
def zone(x, y, z):
    if abs(x) > 880: return 'spawn'
    h = [k for k, s in (('Boiling House', 1), ('Drying Loft', -1)) if -736 < x * s < -224 and 160 < y * s < 672]
    if h: return h[0] + (' up' if z > 120 else ' down')
    if abs(x) < 144 and abs(y) < 144: return 'Tower ' + ('up' if z > 120 else 'down')
    if z > 120: return 'bridge'
    return 'Red Court' if y > 160 else 'Blue Court' if y < -160 else 'lanes'
while time.time() - t0 < dur:
    names = re.findall(r'"([^"]+)"\s+BOT', r.cmd('status', .15))
    for b in names:
        r.cmd(f'spec_mode 4; spec_player "{b}"', .02); time.sleep(.12); o = r.cmd('spec_pos', .08); g = re.search(r'(-?[\d.]+) (-?[\d.]+) (-?[\d.]+)', o.replace('spec_goto', ''))
        if g:
            p = tuple(float(v) for v in g.groups()); pts.append(p)
            if b in last and sum(abs(a - c) for a, c in zip(p, last[b])) < 6: still[b] = still.get(b, 0) + 1
            last[b] = p
c = {}
for p in pts: c[zone(p[0], p[1], p[2] - 64)] = c.get(zone(p[0], p[1], p[2] - 64), 0) + 1
time.sleep(.5); log = open(LOG, 'rb').read()[mark:].decode('latin1'); kills = len(re.findall(r' killed ', log))
print(f'{len(names)} bots, {len(pts)} samples, {kills} kills, rounds T {len(re.findall("Terrorists Win", log))} / all {len(re.findall(" Win!|Round Draw", log))}')
for k, v in sorted(c.items(), key=lambda a: -a[1]): print(f'  {k:20s}{100 * v / len(pts):5.1f}%')
print('samples without movement per bot:', sorted(still.values(), reverse=True)[:6], '| off the map:', sum(p[2] < 0 or p[2] > 420 for p in pts))
json.dump(pts, open(os.path.join(HERE, '../build/botpos.json'), 'w'))
