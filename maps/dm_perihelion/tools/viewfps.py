#!/usr/bin/env python3
"""Client frame rate from every tour viewpoint during a 50-bot match.  viewfps.py [seconds per view]
Needs tools/server.sh and tools/client.sh running. Uses the client's own frame counter with the limit raised to 300."""
import os, re, statistics, subprocess, sys, time
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, R + '/tools'); import rcon
from tour import V
T = float(sys.argv[1]) if len(sys.argv) > 1 else 2.5; IP = subprocess.run(['bash', '-c', f'. {R}/tools/env.sh; lan_ip'], capture_output=True, text=True).stdout.strip()
r = subprocess.run([sys.executable, R + '/tools/match.py', 'mode=tdm', 'layout=large', 'bots=50', 'ph_tdm_limit_large=5000'], capture_output=True, text=True); assert r.returncode == 0, r.stdout + r.stderr
s = rcon.wait(port=27015, limit=10); c = rcon.wait(port=27025, limit=10)
if 'alive' not in s.cmd('pt_human'): c.cmd(f'connect {IP}:27015'); time.sleep(9)
t = time.time()
while 'alive=1' not in s.cmd('pt_human') and time.time() - t < 30: c.cmd('jointeam 2; joinclass 1'); time.sleep(1.5)
s.cmd('pt_panels; sv_cheats 1'); c.cmd('fps_max 300; cl_drawhud 1; r_drawviewmodel 1'); time.sleep(1); O = []
for n, (x, y, z, yaw, p) in V.items():
    if n in ('blackrect', 'blackrect2', 'slab', 'slab2', 'top', 'over_sw', 'over_ne'): continue            # not places a player can be
    while 'alive=1' not in s.cmd('pt_human'): time.sleep(.2)
    s.cmd(f'pt_cam {x} {y} {z} {p} {yaw}'); time.sleep(1.2); F = []; t = time.time()
    while time.time() - t < T:
        m = re.findall(r'[-\d.]+', (c.cmd('stats').splitlines() or [''])[-1]); F += [float(m[5])] if len(m) > 5 else []; time.sleep(.12)
    O.append((statistics.median(F), min(F), n))
O.sort(); print('  '.join(f'{n} {a:.0f} (low {b:.0f})' for a, b, n in O)); a = [x[0] for x in O]; print(f'{len(a)} views: median {statistics.median(a):.0f}, slowest view {a[0]:.0f} fps ({O[0][2]})')
s.cmd('sv_cheats 0'); c.cmd('kill')
