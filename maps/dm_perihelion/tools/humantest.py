#!/usr/bin/env python3
"""Things only a real player can prove, done by the test client: humantest.py [respawns]
Needs tools/server.sh and tools/client.sh running. Loadout menu and memory, killcam skip, editor, votes, then timed respawns."""
import glob, os, re, statistics, subprocess, sys, time
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, R + '/tools'); import rcon
PORT = int(os.environ.get('PORT', 27015)); N = int(sys.argv[1]) if len(sys.argv) > 1 else 100          # 0 skips the loadout, editor and timed respawns
SM = R + '/../../../srv/css/cstrike/addons/sourcemod/'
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
match('mode=tdm', 'ph_tdm_limit=5000', 'ph_time=3000'); cl.cmd(f'connect {IP}:{PORT}'); check('client joins a running match and spawns', bool(join()))
if N:
  # loadout
  cl.cmd('sm_loadout'); time.sleep(.4)
  for k in (3, 2, 2): cl.cmd(f'menuselect {k}'); time.sleep(.4)
  want = ['galil', 'usp', 'knife', 'flashbang']; die(); time.sleep(3.4); w = weapons(); check('chosen loadout given at the next spawn', w == want, ' '.join(w))
  cl.cmd('disconnect'); until(lambda: not human(), 10); time.sleep(1); cl.cmd(f'connect {IP}:{PORT}'); join(); w = weapons(); check('loadout remembered after leaving and coming back', w == want, ' '.join(w))
# killcam skip
st = max(glob.glob(SM + f'logs/ph_stats_{PORT}.csv'), key=os.path.getmtime)
served = lambda: int(re.search(r'killcams served (\d+)', s.cmd('ph_kc'))[1])
def trace(sec, press=None):
    n0 = served(); print('   ', die().strip()[:90]); t = time.time(); L = []; down = False
    while time.time() - t < sec:
        h = human(); L.append((round(time.time() - t, 2), 'killcams running 0' not in s.cmd('ph_kc'), h.get('alive') == 1))
        if press and not down and time.time() - t > press: cl.cmd('+use'); down = True
        time.sleep(.08)
    if down: cl.cmd('-use')
    on = [a for a, v, l in L if v and not l]; return (on[0], on[-1]) if on else None, served() - n0
full, n1 = trace(3.3); until(lambda: human().get('alive') == 1, 6); time.sleep(3)
cut, n2 = trace(2.6, 1.0); check('killcam runs to the end by itself, and +use ends it early', bool(full and cut) and full[1] > 2.5 and cut[1] < 1.6, f'camera on from/to {full}, with +use at 1.0 s {cut}; killcams started {n1}, {n2}')
until(lambda: human().get('alive') == 1, 6); time.sleep(1.2)
def delays(): return [float(l.split(',')[5]) for l in open(st) if l.split(',')[1] == 'S' and l.split(',')[3] == '0' and float(l.split(',')[5]) > .01]      # 0 is the start of a match, not a respawn
d = delays()[-1:]; check('skipping does not shorten the respawn', bool(d) and abs(d[0] - 3) < .1, d)
if N:
  # editor
  cfgp = SM + 'configs/perihelion/dm_perihelion.cfg'; before = open(cfgp).read(); cnt = lambda x: len(re.findall(r'"area"\s+"core"', x[x.index('spawns'):x.index('patrol')])); s.cmd('pt_admin'); until(lambda: human().get('alive') == 1, 6)
  try:
      cl.cmd('ph_edit'); time.sleep(.4); cl.cmd('menuselect 1'); time.sleep(.4); cl.cmd('menuselect 9'); time.sleep(.4); cl.cmd('menuselect 5'); time.sleep(.6); a = open(cfgp).read()
      check('editor adds a spawn and saves', cnt(a) == cnt(before) + 1, f'{cnt(before)} then {cnt(a)} core spawns')
      cl.cmd('menuselect 0'); time.sleep(.2); cl.cmd('ph_edit'); time.sleep(.3); cl.cmd('menuselect 5'); time.sleep(.3); cl.cmd('menuselect 9'); time.sleep(.3); cl.cmd('menuselect 5'); time.sleep(.6); a = open(cfgp).read()
      check('editor deletes it again and saves', cnt(a) == cnt(before), f'{cnt(a)} core spawns'); cl.cmd('menuselect 0')
  finally: open(cfgp, 'w').write(before)
if N:
  # timed respawns
  n0 = len(delays()); t = time.time()
  while len(delays()) - n0 < N and time.time() - t < N * 9: die(); time.sleep(3.0)
  time.sleep(1.2); d = delays()[n0:]; check(f'{N} human respawns, each 3.0 s +- 0.1', len(d) >= N and max(abs(x - 3) for x in d) <= .1, f'{len(d)} respawns, {min(d):.3f} to {max(d):.3f} s, median {statistics.median(d):.3f}')
# votes
s.cmd('ph_tdm_limit 1'); die(); ok = until(lambda: 'state 3' in s.cmd('ph_kc'), 20); t = time.time(); seen = False
while time.time() - t < 40 and not re.search(r'state [012] ', s.cmd('ph_kc')):
    cl.cmd('menuselect 2'); time.sleep(.3); cl.cmd('menuselect 1'); time.sleep(.5)
k = until(lambda: (m := re.search(r'state 2 mode (\w+)', s.cmd('ph_kc'))) and m[1], 30); check('vote changes the mode for the next match', k == 'dom', k)
s.cmd('ph_dom_limit 1; ph_dom_rate 0.2'); t = time.time(); ok = until(lambda: 'state 3' in s.cmd('ph_kc'), 150); check('a Domination match ends at its limit', bool(ok), f'after {time.time() - t:.0f} s; ' + re.sub(r'\s+', ' ', s.cmd('ph_zones'))[:230]); t = time.time(); m0 = re.search(r'map     : (\S+)', s.cmd('status'))[1]
while time.time() - t < 40:
    try:
        if not 'state 3' in s.cmd('ph_kc'): break
        cl.cmd('menuselect 3'); time.sleep(.3); cl.cmd('menuselect 2'); time.sleep(.5)
    except Exception: break
reopen(); m1 = re.search(r'map     : (\S+)', s.cmd('status'))[1]; k = until(lambda: (m := re.search(r'state 2 mode (\w+)', s.cmd('ph_kc'))) and m[1], 60)
mv = re.search(r'"ph_mode" = "(\w+)"', s.cmd('ph_mode'))[1]; check('map vote loads another map; without zones there it plays Team Deathmatch and remembers the voted mode', m1 != m0 and k == 'tdm' and mv == 'hp', f'{m1}, playing {k}, voted {mv}')
s.cmd('ph_tdm_limit 75; ph_start tdm'); time.sleep(75); k = s.cmd('ph_kc'); a = re.search(r'score (\d+):(\d+)', k); check('play goes on there with the map\'s own spawn points', int(a[1]) + int(a[2]) > 0 and 'rescues 0' in k, f'score {a[1]}:{a[2]}')
print('failures:', bad)
