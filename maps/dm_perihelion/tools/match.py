#!/usr/bin/env python3
"""Start a test match on the running server and wait until it is live.
match.py [mode=tdm] [layout=auto] [bots=12] [map=dm_perihelion] [reload=1] [cvar=value ...]"""
import os, subprocess, sys, time, re
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, R + '/tools')
import rcon
PORT = int(os.environ.get('PORT', 27015))
o = dict(a.split('=', 1) for a in sys.argv[1:]); g = lambda k, d: o.pop(k, d)
mode, layout, bots, mp, rl = g('mode', 'tdm'), g('layout', 'auto'), int(g('bots', '12')), g('map', 'dm_perihelion'), g('reload', '0')
import glob
smx = R + '/../../../srv/css/cstrike/addons/sourcemod/plugins/perihelion.smx'
if not os.path.exists(smx) or max(os.path.getmtime(f) for f in glob.glob(R + '/scripting/**/*.sp', recursive=True) + glob.glob(R + '/configs/maps/*')) > os.path.getmtime(smx): rl = '1'
if rl == '1':
    r = subprocess.run([R + '/tools/build_plugins.sh', R + '/scripting/perihelion.sp', R + '/scripting/dev/phtest.sp'], capture_output=True, text=True)
    if r.returncode: sys.exit(r.stdout + r.stderr)
s = rcon.wait(port=PORT, limit=10)
for f in os.listdir(R + '/../../../srv/css/cstrike/addons/sourcemod/logs') if PORT == 27015 else []:
    if f.startswith('errors_'): os.remove(R + '/../../../srv/css/cstrike/addons/sourcemod/logs/' + f)
if rl == '1' or f'map     : {mp} ' not in s.cmd('status'):
    if rl == '1': s.cmd('sm plugins unload perihelion; sm plugins unload phtest'); s.cmd('sm plugins load perihelion'); s.cmd('sm plugins load phtest')
    try: s.cmd(f'changelevel {mp}')
    except Exception: pass
    time.sleep(1.5); s = rcon.wait(port=PORT, limit=40)
s.cmd('sv_cheats 0; ' + '; '.join(f'{k} {v}' for k, v in o.items()) + f'; ph_mode {mode}; ph_layout {layout}; ph_bots {bots}')
t = time.time()
while time.time() - t < 25:
    st = s.cmd('ph_kc'); m = re.search(r'teams (\d+) v (\d+)', st)
    if m and int(m[1]) + int(m[2]) >= bots: break
    time.sleep(0.25)
else: sys.exit('bots did not join: ' + st)
s.cmd('ph_stats 0; ph_stats 1; ph_start'); t = time.time()
while time.time() - t < 10:
    st = s.cmd('ph_kc')
    if 'state 2' in st: print(st.strip().splitlines()[-1]); break
    time.sleep(0.1)
else: sys.exit('match did not start: ' + st)
