#!/usr/bin/env python3
"""Killcam edge cases and a crowded match, seen by a real client: livetest.py edge | rules | crowd [minutes]
Needs tools/server.sh and tools/client.sh running.
  edge   the killer leaves during the replay, the match ends during the replay, replayed gunshots are heard
  rules  spawn protection and firing, fill mode, bots that join or change difficulty in mid-match
  crowd  50 bots plus the client: frame rate, killcams, respawns and server load"""
import os, re, statistics, subprocess, sys, time
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, R + '/tools'); import rcon
PORT = int(os.environ.get('PORT', 27015)); WHAT = sys.argv[1] if len(sys.argv) > 1 else 'edge'; MIN = float(sys.argv[2]) if len(sys.argv) > 2 else 6
IP = subprocess.run(['bash', '-c', f'. {R}/tools/env.sh; lan_ip'], capture_output=True, text=True).stdout.strip()
STATS = R + f'/../srv/css/cstrike/addons/sourcemod/logs/ph_stats_{PORT}.csv'; CLOG = R + '/../client/cstrike/console.log'
s = rcon.wait(port=PORT, limit=10); cl = rcon.wait(port=int(os.environ.get('CPORT', 27025)), limit=10); bad = 0
def check(n, ok, note=''):
    global bad; bad += not ok; print(('PASS  ' if ok else 'FAIL  ') + n + (f': {note}' if note != '' else ''), flush=True)
def until(f, limit=15, step=.05):
    t = time.time()
    while time.time() - t < limit:
        v = f()
        if v: return v
        time.sleep(step)
    return None
def human(): return {a: float(b) for a, b in re.findall(r'(\w+)=([-\d.]+)', s.cmd('pt_human'))}
def kc():
    t = s.cmd('ph_kc'); n = lambda p: int(re.search(p, t)[1])
    return {'run': n(r'running (\d+)'), 'ghosts': n(r'in use (\d+)'), 'served': n(r'served (\d+)'), 'state': n(r'state (\d+)'), 'rescues': n(r'rescues (\d+)'), 'edicts': n(r'edicts (\d+)')}
def alive(limit=12): return until(lambda: human().get('alive') == 1, limit)
def match(*a): r = subprocess.run([sys.executable, R + '/tools/match.py', *a], capture_output=True, text=True); assert r.returncode == 0, r.stdout + r.stderr
def join(): cl.cmd(f'connect {IP}:{PORT}'); until(human, 60); time.sleep(1.5); cl.cmd('jointeam 2; joinclass 1'); ok = alive(20); time.sleep(.6); s.cmd('pt_panels'); return bool(ok)
def delays(): return [float(l.split(',')[5]) for l in open(STATS, errors='replace') if l.count(',') > 5 and l.split(',')[1] == 'S' and l.split(',')[3] == '0' and float(l.split(',')[5]) > .01]
def clean(name):
    """Back to normal after a replay: no camera, no ghosts, own eyes."""
    h, k = human(), kc(); check(name, h.get('view') in (-1.0, 0.0, 1.0) and k['run'] == 0 and k['ghosts'] == 0, f"view entity {h.get('view'):.0f}, killcams running {k['run']}, ghosts in use {k['ghosts']}")
def edge():
    match('mode=tdm', 'layout=small', 'bots=11', 'ph_tdm_limit=5000'); check('client joins', join()); time.sleep(2)
    base = human(); print('   view entity while alive', base.get('view'))
    # the killer leaves half way through the replay
    n = len(delays()); r = s.cmd('pt_mass 1'); who = re.search(r'by (.+) in', r)[1]; on = until(lambda: kc()['run'], 1.0, .02); time.sleep(.9); s.cmd(f'bot_kick "{who}"'); time.sleep(.15); a = kc()
    check('killcam survives the killer leaving', bool(on), f"running before {on}, just after {a['run']}"); alive(6); time.sleep(.3); clean('clean after the killer left'); d = delays()[n:]; check('respawn still 3.0 s', bool(d) and abs(d[0] - 3) < .1, d)
    # gunshots are replayed. snd_showstart is a cheat variable, so cheats go on for this part only
    time.sleep(2); alive(); s.cmd('sv_cheats 1'); time.sleep(.5); cl.cmd('snd_showstart 1'); time.sleep(.3); s.cmd('bot_stop 1'); p0 = os.path.getsize(CLOG)
    print('  ', s.cmd('pt_stage ak47 500 0.8 0').strip()); until(lambda: human().get('alive') == 0, 15, .01); time.sleep(.05); p1 = os.path.getsize(CLOG); until(lambda: kc()['run'] == 0, 4, .02); p2 = os.path.getsize(CLOG)
    cl.cmd('snd_showstart 0'); s.cmd('bot_stop 0; pt_free; sv_cheats 0')
    with open(CLOG, errors='replace') as f: L = f.read()
    live, again = L[p0:p1].lower().count('ak47'), L[p1:p2].lower().count('ak47'); check('gunshots of the last seconds are heard again in the replay', live > 0 and again > 0, f'{live} rifle sounds before the death, {again} during the replay')
    # the match ends during the replay
    alive(8); time.sleep(2.5); s.cmd('pt_mass 1'); until(lambda: kc()['run'], 1.0, .02); time.sleep(.9); s.cmd('ph_end'); time.sleep(.2); k = kc(); check('match end stops the replay at once', k['state'] == 3 and k['run'] == 0 and k['ghosts'] == 0, k)
    until(lambda: kc()['state'] == 2, 60, .5); alive(20); time.sleep(.5); clean('clean in the next match')
def spawns(): return [l.strip().split(',') for l in open(STATS, errors='replace') if l.count(',') > 5 and l.split(',')[1] == 'S']
def bots(): m = re.search(r'teams (\d+) v (\d+) \((\d+) alive', s.cmd('ph_kc')); return int(m[1]) + int(m[2]), int(m[3]), abs(int(m[1]) - int(m[2]))
def rules():
    match('mode=tdm', 'layout=small', 'bots=11', 'ph_tdm_limit=5000'); check('client joins', join()); time.sleep(3)
    # protection: a killing blow right after the respawn does nothing, and one shot of one's own ends it
    def fresh(): alive(8); time.sleep(2); s.cmd('pt_mass 1'); until(lambda: human().get('alive') == 0, 2, .01); until(lambda: human().get('alive') == 1, 5, .01); time.sleep(.1)
    fresh(); s.cmd('pt_mass 1'); time.sleep(.1); a = human()['alive']; time.sleep(1.6); s.cmd('pt_mass 1'); time.sleep(.1); b = human()['alive']; check('protected just after a respawn, not after 1.8 s', a == 1 and b == 0, f'alive {a:.0f} then {b:.0f}')
    alive(8); fresh(); time.sleep(.3); cl.cmd('+attack'); time.sleep(.35); cl.cmd('-attack'); s.cmd('pt_mass 1'); time.sleep(.1); a = human()['alive']; check('firing ends the protection at once', a == 0, f'alive {a:.0f} at about 0.8 s'); alive(8)
    # fill mode
    s.cmd('ph_setbots 12 2 1'); n = until(lambda: bots()[0] == 12, 15) and bots(); check('fill mode: 12 places, 11 bots and the person', bool(n), bots()); cl.cmd('disconnect'); ok = until(lambda: not human() and bots()[0] == 12, 20); check('fill mode: a bot takes the place of the person who left', bool(ok), bots())
    join(); ok = until(lambda: bots()[0] == 12, 20); check('fill mode: and gives it back', bool(ok), bots()); s.cmd('ph_setbots 11 2 0'); until(lambda: bots()[0] == 12, 15)
    # bots joining a running match
    n = len(spawns()); t = time.time(); s.cmd('ph_setbots 49'); until(lambda: bots()[0] == 50, 30); time.sleep(3.5); L = spawns()[n:]; new = {p[2] for p in L} - {p[2] for p in spawns()[:n]}; d = [float(next(p for p in L if p[2] == c)[5]) for c in new]
    check('bots added in mid-match spawn within 3 s', len(new) >= 38 and max(d) < 3.05, f'{len(new)} new bots, {min(d):.2f} to {max(d):.2f} s after joining' if d else 'none'); check('all on even teams', bots()[2] <= 1, bots())
    for k in (0, 3, 2):
        s.cmd(f'ph_setbots 49 {k}'); time.sleep(1); ok = until(lambda: bots()[0] == 50 and bots()[1] >= 40, 30); check(f'difficulty {k}: all bots replaced and playing', bool(ok), bots())
    s.cmd('ph_setbots 0'); ok = until(lambda: bots()[0] == 1, 15); check('0 bots', bool(ok), bots())
def crowd():
    match('mode=tdm', 'layout=large', 'bots=50', 'ph_stats=1'); check('client joins 50 bots', join()); s.cmd('ph_perf'); cl.cmd('fps_max 300; stats'); n = len(delays()); t0 = time.time(); F = []; Q = []; E = []; dead = 0; K0 = kc()['served']
    while time.time() - t0 < MIN * 60:
        m = re.findall(r'[-\d.]+', cl.cmd('stats').splitlines()[-1]); h = human(); k = kc(); E.append(k['edicts'])
        if len(m) >= 6: (Q if k['run'] else F).append(float(m[5]))
        dead += h.get('alive') == 0; time.sleep(.45)
    st = s.cmd('ph_perf'); k = kc(); d = delays()[n:]; t = s.cmd('ph_kc'); tm = re.search(r'teams (\d+) v (\d+)', t)
    def show(n, v): v = sorted(v); print(f'   client fps {n}: {len(v)} samples, median {statistics.median(v):.0f}, lowest tenth under {v[len(v) // 10]:.0f}, lowest {v[0]:.0f}') if v else print('   no samples', n)
    show('while alive or waiting', F); show('during a killcam', Q)
    check('50 bots stay with a person connected', int(tm[1]) + int(tm[2]) == 51, tm[0]); check('person respawns on time', bool(d) and max(abs(x - 3) for x in d) < .1, f'{len(d)} respawns, {min(d):.3f} to {max(d):.3f} s' if d else 'none')
    check('killcams played', k['served'] > K0, f"{k['served'] - K0} for {len(d)} respawns"); check('no rescues', k['rescues'] == 0); print('   most entities', max(E)); print('  ', st.strip())
{'edge': edge, 'rules': rules, 'crowd': crowd}[WHAT](); print('failures:', bad)
