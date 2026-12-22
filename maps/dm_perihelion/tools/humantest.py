#!/usr/bin/env python3
"""Things only a real player can prove, done by the test client: humantest.py [respawns]
Needs tools/server.sh and tools/client.sh running. Loadout menu and memory, killcam skip, editor, votes, then timed respawns."""
import glob, os, re, statistics, subprocess, sys, time
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, R + '/tools'); import rcon
PORT = int(os.environ.get('PORT', 27015)); N = int(sys.argv[1]) if len(sys.argv) > 1 else 100; SM = R + '/../srv/css/cstrike/addons/sourcemod/'
IP = subprocess.run(['bash', '-c', f'. {R}/tools/env.sh; lan_ip'], capture_output=True, text=True).stdout.strip()
s = rcon.wait(port=PORT, limit=10); cl = rcon.wait(port=int(os.environ.get('CPORT', 27025)), limit=10); bad = 0
def check(n, ok, note=''):
    global bad; bad += not ok; print(('PASS  ' if ok else 'FAIL  ') + n + (f': {note}' if note != '' else ''), flush=True)
def until(f, limit=15):
    t = time.time()
    while time.time() - t < limit:
        v = f()
        if v: return v
        time.sleep(.1)
    return None
def human(): m = re.findall(r'(\w+)=([-\d.]+)', s.cmd('pt_human')); return {a: float(b) for a, b in m}
def weapons(): m = re.search(r'weapons(.*)', s.cmd('pt_human')); return m[1].split() if m else []
def reopen(limit=60):
    global s; time.sleep(2); s = rcon.wait(port=PORT, limit=limit)
def join():
    until(lambda: human(), 60); time.sleep(1.5); cl.cmd('jointeam 2; joinclass 1'); ok = until(lambda: human().get('alive') == 1, 15); time.sleep(.6); s.cmd('pt_panels'); return ok
def match(*a): r = subprocess.run([sys.executable, R + '/tools/match.py', 'bots=11', 'layout=small', *a], capture_output=True, text=True); assert r.returncode == 0, r.stdout + r.stderr
def die(): until(lambda: human().get('alive') == 1, 8); time.sleep(.25); return s.cmd('pt_mass 1')
match('mode=tdm', 'ph_tdm_limit=5000'); cl.cmd(f'connect {IP}:{PORT}'); check('client joins a running match and spawns', bool(join()))
# loadout
cl.cmd('sm_loadout'); time.sleep(.4)
for k in (3, 2, 2): cl.cmd(f'menuselect {k}'); time.sleep(.4)
want = ['galil', 'usp', 'knife', 'flashbang']; die(); time.sleep(3.4); w = weapons(); check('chosen loadout given at the next spawn', w == want, ' '.join(w))
cl.cmd('disconnect'); until(lambda: not human(), 10); time.sleep(1); cl.cmd(f'connect {IP}:{PORT}'); join(); w = weapons(); check('loadout remembered after leaving and coming back', w == want, ' '.join(w))
# killcam skip
st = max(glob.glob(SM + f'logs/ph_stats_{PORT}.csv'), key=os.path.getmtime); die(); time.sleep(.9); v0 = human(); cl.cmd('+use'); time.sleep(.25); cl.cmd('-use'); v1 = human()
check('killcam running, then skipped with +use', v0.get('view', -1) > 0 and v1.get('view', -1) <= 0 and v1['alive'] == 0, f"view entity {v0.get('view'):.0f} then {v1.get('view'):.0f}, alive {v1['alive']:.0f}")
until(lambda: human().get('alive') == 1, 6); time.sleep(1.2)
def delays(): return [float(l.split(',')[5]) for l in open(st) if l.split(',')[1] == 'S' and l.split(',')[3] == '0']
d = delays()[-1:]; check('skipping does not shorten the respawn', bool(d) and abs(d[0] - 3) < .1, d)
# editor
cfgp = SM + 'configs/perihelion/dm_perihelion.cfg'; before = open(cfgp).read(); cnt = lambda x: len(re.findall(r'"area"\s+"core"', x[x.index('spawns'):x.index('patrol')])); s.cmd('pt_admin'); until(lambda: human().get('alive') == 1, 6)
try:
    cl.cmd('ph_edit'); time.sleep(.4); cl.cmd('menuselect 1'); time.sleep(.4); cl.cmd('menuselect 9'); time.sleep(.4); cl.cmd('menuselect 5'); time.sleep(.6); a = open(cfgp).read()
    check('editor adds a spawn and saves', cnt(a) == cnt(before) + 1, f'{cnt(before)} then {cnt(a)} core spawns')
    cl.cmd('menuselect 0'); time.sleep(.2); cl.cmd('ph_edit'); time.sleep(.3); cl.cmd('menuselect 5'); time.sleep(.3); cl.cmd('menuselect 9'); time.sleep(.3); cl.cmd('menuselect 5'); time.sleep(.6); a = open(cfgp).read()
    check('editor deletes it again and saves', cnt(a) == cnt(before), f'{cnt(a)} core spawns'); cl.cmd('menuselect 0')
finally: open(cfgp, 'w').write(before)
# timed respawns
n0 = len(delays()); t = time.time()
while len(delays()) - n0 < N and time.time() - t < N * 6: die(); time.sleep(3.0)
time.sleep(1.2); d = delays()[n0:]; check(f'{N} human respawns, each 3.0 s +- 0.1', len(d) >= N and max(abs(x - 3) for x in d) <= .1, f'{len(d)} respawns, {min(d):.3f} to {max(d):.3f} s, median {statistics.median(d):.3f}')
# votes
s.cmd('ph_tdm_limit 1'); die(); ok = until(lambda: 'state 3' in s.cmd('ph_kc'), 20); t = time.time(); seen = False
while time.time() - t < 40 and not re.search(r'state [012] ', s.cmd('ph_kc')):
    cl.cmd('menuselect 2'); time.sleep(.3); cl.cmd('menuselect 1'); time.sleep(.5)
k = until(lambda: (m := re.search(r'state 2 mode (\w+)', s.cmd('ph_kc'))) and m[1], 30); check('vote changes the mode for the next match', k == 'dom', k)
s.cmd('ph_dom_limit 1; ph_dom_rate 0.2'); until(lambda: 'state 3' in s.cmd('ph_kc'), 60); t = time.time(); m0 = re.search(r'map     : (\S+)', s.cmd('status'))[1]
while time.time() - t < 40:
    try:
        if not 'state 3' in s.cmd('ph_kc'): break
        cl.cmd('menuselect 3'); time.sleep(.3); cl.cmd('menuselect 2'); time.sleep(.5)
    except Exception: break
reopen(); m1 = re.search(r'map     : (\S+)', s.cmd('status'))[1]; k = until(lambda: (m := re.search(r'state 2 mode (\w+)', s.cmd('ph_kc'))) and m[1], 60)
check('map vote loads another map and keeps the voted mode', m1 != m0 and k == 'hp', f'{m1}, {k}'); time.sleep(12); print('   there:', s.cmd('ph_kc').strip().splitlines()[-2][:170])
print('failures:', bad)
