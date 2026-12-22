#!/usr/bin/env python3
"""Prove the objective rules on a running server with frozen bots. modetest.py dom|hp   (PORT selects the server)"""
import os, re, sys, time
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path[:0] = [R + '/tools']; import rcon
P = int(os.environ.get('PORT', 27015)); c = rcon.wait(port=P, limit=10); mode = sys.argv[1]; fails = 0
cfg = open(R + '/configs/maps/dm_perihelion.cfg').read(); num = lambda s: tuple(map(float, s.split()))
def zones(): return c.cmd('ph_zones')
def dom(): return {m[1]: dict(owner=int(m[2]), prog=float(m[4]), t=int(m[5]), ct=int(m[6])) for m in re.finditer(r'zone (\S+) owner (\d) capper (\d) prog ([\d.]+) in (\d+):(\d+)', zones())}
def head(): m = re.search(r'state (\d) time ([\d.]+) left ([-\d.]+) score (\d+):(\d+)', zones()); return int(m[1]), float(m[2]), float(m[3]), int(m[4]), int(m[5])
def check(name, got, lo, hi, unit=''):
    global fails; ok = lo <= got <= hi; fails += not ok; print(f"{'PASS' if ok else 'FAIL'}  {name}: {got:g}{unit} (expected {lo:g} to {hi:g})", flush=True)
def until(f, limit=20):
    t0 = head()[1]
    while (t := head()[1]) - t0 < limit:
        if f(): return head()[1] - t0
        time.sleep(.05)
    return float('inf')
c.cmd(f'sm_cvar bot_stop 0; ph_mode {mode}; ph_layout small; ph_bots 8; ph_dom_limit 200; ph_hp_limit 250; ph_hp_rotate {"14" if mode == "hp" else "60"}; ph_time 600'); t = time.time()
while time.time() - t < 25 and '4 v 4 (8 alive)' not in c.cmd('ph_kc'): time.sleep(.3)
c.cmd('ph_stats 0; ph_stats 1; ph_start'); t = time.time()
while time.time() - t < 10 and head()[0] != 2: time.sleep(.02)
c.cmd('sm_cvar bot_stop 1'); time.sleep(.2)
put = lambda team, n, p: c.cmd(f'pt_put {team} {n} {p[0]} {p[1]} {p[2]}')
if mode == 'dom':
    Z = {m[1]: num(m[2]) for m in re.finditer(r'"([ABC])" \{ "pos" "([^"]+)"', cfg)}
    put(3, 0, (0, 0, 0)); put(2, 1, Z['A']); check('one player captures a neutral zone', until(lambda: dom()['A']['owner'] == 2), 9.7, 10.4, ' s')
    put(2, 2, Z['B']); check('two players capture faster (x1.5)', until(lambda: dom()['B']['owner'] == 2), 6.4, 7.1, ' s')
    put(2, 4, Z['C']); check('four players hit the speed cap (x2)', until(lambda: dom()['C']['owner'] == 2), 4.7, 5.4, ' s')
    put(2, 1, Z['A']); put(3, 1, Z['A']); time.sleep(.3); d = dom()['A']; check('both teams are counted in the zone', d['t'] * 10 + d['ct'], 11, 11); time.sleep(3); e = dom()['A']
    check('contested: progress change over 3 s', abs(e['prog'] - d['prog']), 0, 0); check('contested: owner unchanged', e['owner'], 2, 2)
    put(2, 0, (0, 0, 0)); dt = until(lambda: dom()['A']['owner'] == 0); check('enemy neutralises an owned zone first', dt, 5.8, 6.4, ' s'); check('then captures it', until(lambda: dom()['A']['owner'] == 3), 9.7, 10.4, ' s')
    put(3, 0, (0, 0, 0)); s0 = head(); time.sleep(20.2); s1 = head(); n = (s1[1] - s0[1]) / 5
    check('score per 5 s holding two zones', (s1[3] - s0[3]) / n, 1.8, 2.2); check('score per 5 s holding one zone', (s1[4] - s0[4]) / n, .8, 1.2)
    lim = head()[3] + 2; c.cmd(f'ph_dom_limit {lim}'); check('match ends at the score limit', until(lambda: head()[0] == 3, 12), 0, 6, ' s'); check('winning score', head()[3], lim, lim + 1)
else:
    H = [(m[1], num(m[2])) for m in re.finditer(r'"name" "([^"]+)" "pos" "([^"]+)"', cfg)]
    act = lambda: (lambda m: (int(m[1]), m[2], int(m[3]), float(m[4])))(re.search(r'active (\d) (.+?) owner (\d) in \d+:\d+ radius \d+ moves in ([\d.-]+)', zones()))
    put(3, 0, (0, 0, 0)); put(2, 1, H[0][1]); time.sleep(.4); s0 = head(); time.sleep(5); s1 = head(); check('points per second while held', (s1[3] - s0[3]) / (s1[1] - s0[1]), .8, 1.2)
    put(3, 1, H[0][1]); time.sleep(.4); s0 = head(); time.sleep(3); s1 = head(); check('points while contested', s1[3] - s0[3] + s1[4] - s0[4], 0, 0)
    put(3, 0, (0, 0, 0)); put(2, 0, (0, 0, 0)); seen = [act()[1]]; at = []; t0 = head()[1]
    while len(seen) < 6 and head()[1] - t0 < 80:
        a = act()
        if a[1] != seen[-1]: seen.append(a[1]); at.append(head()[1])
        time.sleep(.05)
    order = [h[0] for h in H]; print('order seen:', ' > '.join(seen)); check('rotation follows the configured order', int(seen == (order + order)[order.index(seen[0]):][:len(seen)]), 1, 1)
    check('seconds between moves', (at[-1] - at[0]) / (len(at) - 1), 13.9, 14.1, ' s')
    i = act()[0]; put(3, 2, H[i][1]); time.sleep(.4); s0 = head(); time.sleep(4); s1 = head(); check('the other team scores too', (s1[4] - s0[4]) / (s1[1] - s0[1]), .7, 1.3)
    c.cmd(f'ph_hp_limit {head()[4] + 3}'); put(3, 2, H[act()[0]][1]); check('match ends at the score limit', until(lambda: head()[0] == 3, 12), 0, 8, ' s')
c.cmd('sm_cvar bot_stop 0; ph_dom_limit 200; ph_hp_limit 250; ph_hp_rotate 60'); print('failures:', fails); sys.exit(fails > 0)
