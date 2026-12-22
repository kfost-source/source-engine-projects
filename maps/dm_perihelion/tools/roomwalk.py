#!/usr/bin/env python3
"""A real player walks into and out of every room by every opening the bot map knows, under the game's own movement.
roomwalk.py [room ...]     Needs tools/server.sh and tools/client.sh running.
The client is steered by its own view angle and movement keys; it is only placed at the start of each walk."""
import math, os, re, subprocess, sys, time
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, R + '/tools'); import rcon, navstat as N
# floor box of each room: x0 y0 x1 y1, floor height, a point in the middle that is clear of furniture
G, U = 0, 136
ROOMS = {'lodge down: lobby': (-624, -104, -416, 172, G, (-500, 0)), 'lodge down: laundry': (-624, 172, -416, 308, G, (-520, 230)), 'lodge down: guest room 1': (-624, 308, -416, 544, G, (-520, 400)), 'lodge down: guest room 2': (-416, 356, -176, 544, G, (-280, 480)),
         "lodge up: manager's flat": (-624, -104, -416, 124, U, (-470, 20)), 'lodge up: guest room 3': (-624, 124, -416, 268, U, (-500, 200)), 'lodge up: guest room 4': (-624, 268, -416, 544, U, (-500, 400)), 'lodge up: guest room 5': (-416, 356, -176, 544, U, (-280, 480)),
         'diner down: dining room': (310, -190, 670, 150, G, (440, 40)), 'diner down: kitchen': (456, -560, 624, -190, G, (500, -340)), 'diner down: garage': (176, -560, 440, -352, G, (260, -430)),
         'diner up: lounge': (310, -190, 670, 150, U, (420, 30)), 'diner up: storeroom': (456, -560, 624, -190, U, (500, -240)), 'diner up: parts loft': (176, -560, 440, -352, U, (240, -520))}
# the ways up that the bot map does not use: standing points in order. 'rise' stands still until the floor has carried the player up
CLIMBS = {'ice machine and drinks machine to the lodge walkway': [(-254, 34, 0), (-262, 76, 0), (-300, 78, 52), (-300, 118, 98), (-352, 108, U)],
          'garage ladder to the parts loft and lounge catwalk': [(322, -160, 0), (326, -210, 0), 'ladder', (400, -210, U)],
          'car lift to the parts loft': [(350, -320, 0), (302, -416, 8), 'rise', (310, -520, U)]}
def cross(a, b, p, m=14):
    def one(l, h, v): g = min(m, (h - l) / 2); return min(max(v, l + g), h - g) if h >= l else (l + h) / 2
    x = one(max(a.x0, b.x0), min(a.x1, b.x1), p[0]); y = one(max(a.y0, b.y0), min(a.y1, b.y1), p[1]); return (x, y, b.zat(x, y))
N.cross = cross; A = N.load(R + '/mapsrc/dm_perihelion.nav')
IP = subprocess.run(['bash', '-c', f'. {R}/tools/env.sh; lan_ip'], capture_output=True, text=True).stdout.strip()
def openings(box):
    """Groups of links through the room's boundary, 90 units or more apart: (point, way, area inside, area outside)."""
    x0, y0, x1, y1, z, mid = box; ins = {i for i, a in A.items() if x0 <= a.c()[0] <= x1 and y0 <= a.c()[1] <= y1 and abs(a.c()[2] - z) < 40}
    L = {'in': [], 'out': []}
    for i, a in A.items():
        for j in a.con:
            if j not in A or (i in ins) == (j in ins): continue
            way = 'out' if i in ins else 'in'; p = cross(a, A[j], a.c()); inn, o = (i, j) if way == 'out' else (j, i)
            L[way].append((p, inn, o, min(A[o].x1 - A[o].x0, 60) * min(A[o].y1 - A[o].y0, 60) - 40 * abs(A[o].c()[2] - A[inn].c()[2])))
    out = {}
    for way, l in L.items():
        g = []
        for q in sorted(l, key=lambda q: -q[3]):
            if all(math.dist(q[0][:2], k[0][:2]) > 90 for k in g): g.append(q)
        out[way] = g
    return ins, out
def away(ins, o, way):
    """Areas outside, past the opening, that connect to it in the wanted direction: a near, a middling and a far one."""
    back = {}
    if way == 'in':
        for i, a in A.items():
            for j in a.con: back.setdefault(j, []).append(i)
    seen, Q, got = {o}, [o], []
    while Q and len(got) < 3 and len(seen) < 400:
        i = Q.pop(0); a = A[i]
        if min(a.x1 - a.x0, a.y1 - a.y0) >= 34 and math.dist(a.c()[:2], A[o].c()[:2]) >= (20, 70, 140)[len(got)]: got.append(i)
        for j in (back.get(i, []) if way == 'in' else a.con):
            if j in A and j not in seen and j not in ins: seen.add(j); Q.append(j)
    return got or [o], seen
def main():
    s = rcon.wait(port=int(os.environ.get('PORT', 27015)), limit=10); c = rcon.wait(port=int(os.environ.get('CPORT', 27025)), limit=10)
    def pos(): m = re.search(r'alive=1 .*pos=(\S+) (\S+) (\S+)', s.cmd('pt_human')); return m and tuple(map(float, m.groups()))
    r = subprocess.run([sys.executable, R + '/tools/match.py', 'mode=tdm', 'layout=large', 'bots=0'], capture_output=True, text=True)
    if not re.search('alive=', s.cmd('pt_human')): c.cmd(f'connect {IP}:27015'); time.sleep(10)
    t = time.time()
    while not pos() and time.time() - t < 30: c.cmd('jointeam 2; joinclass 1'); time.sleep(1.5)
    s.cmd('pt_panels; sv_cheats 1'); time.sleep(.5); c.cmd('hideconsole; gameui_hide')
    def landed(): a = pos(); time.sleep(.05); b = pos(); return a and b and abs(a[2] - b[2]) < .5
    def walk(pts, done=lambda p: False, tol=44):
        k, t, last, tm, jump = 1, time.time(), None, time.time(), 0
        c.cmd('+forward')
        try:
            while time.time() - t < 6 + sum(math.dist(a[:2], b[:2]) for a, b in zip(pts, pts[1:])) / 90:
                p = pos()
                if not p: return 'the player died'
                if done(p): return None
                while k < len(pts) and math.dist(p[:2], pts[k][:2]) < (24 if k < len(pts) - 1 else 34) and abs(p[2] - pts[k][2]) < tol and (tol > 20 or landed()): k += 1
                if k == len(pts): return None
                w = pts[k]; d = math.dist(p[:2], w[:2]); c.cmd(f'setang 0 {math.degrees(math.atan2(w[1] - p[1], w[0] - p[0])):.1f} 0')
                if last is None or math.dist(p, last) > 12: last, tm = p, time.time()
                if time.time() - tm > 5: return f'stuck at {tuple(map(round, p))} going to {tuple(map(round, w))}'
                if jump and time.time() - jump > .9: c.cmd('-jump; -duck'); jump = 0
                elif not jump and ((w[2] - p[2] > 20 and d < 70) or time.time() - tm > .6): c.cmd('+jump'); time.sleep(.05); c.cmd('+duck'); jump = time.time()
                time.sleep(.01)
            return f'too slow, at {tuple(map(round, pos() or (0, 0, 0)))}'
        finally: c.cmd('-forward; -jump; -duck')
    bad = 0; want = sys.argv[1:]
    for name, box in ROOMS.items():
        if want and not any(w in name for w in want): continue
        ins, op = openings(box); mid = (*box[5], box[4] + 2); res = {'in': [], 'out': []}; why = []
        for way in ('in', 'out'):
            for p, i, o, _ in op[way][:6]:
                fars, ok = away(ins, o, way); allow = ins | ok; at = tuple(map(round, p[:2])); err = 'no way in the bot map'
                x0, y0, x1, y1, z = box[:5]; inside = lambda q, m: x0 + m < q[0] < x1 - m and y0 + m < q[1] < y1 - m and abs(q[2] - z) < 60
                done = (lambda q: inside(q, 24)) if way == 'in' else (lambda q: not inside(q, -24))
                for far in fars:
                    f = A[far].c(); first = N.path(A, f, mid, avoid=lambda a: a.id not in allow) if way == 'in' else N.path(A, mid, f, avoid=lambda a: a.id not in allow)
                    if not first: continue
                    q = first[1][0]; c.cmd(f'setpos {q[0]:.0f} {q[1]:.0f} {q[2] + 6:.0f}'); time.sleep(.45); h = pos()
                    if h and done(h): err = 'started past the opening'; continue
                    err = walk(first[1], done)
                    if not err: break
                if err: why.append(f'{way} by {at}: {err}')
                else: res[way].append(at)
        good = len(res['in']) >= 2 and len(res['out']) >= 2; bad += not good
        print(('PASS  ' if good else 'FAIL  ') + f"{name}: walked in by {len(res['in'])} openings {res['in']}, out by {len(res['out'])} {res['out']}" + (('; not managed: ' + '; '.join(why)) if why else ''), flush=True)
    for name, pts in CLIMBS.items():
        if want and not any(w in name for w in want): continue
        why = None
        for go in range(3):                                                              # a crouch jump onto a machine can miss, as it can for anyone
            q = pts[0]; c.cmd(f'setpos {q[0]} {q[1]} {q[2] + 6}'); time.sleep(8 if 'rise' in pts else .5); why = None; at = q      # the lift needs time to come down again
            for w in pts[1:]:
                if w == 'ladder':
                    c.cmd('setang -80 0 0; +forward'); t = time.time()
                    while time.time() - t < 6 and (pos() or at)[2] < U - 12: time.sleep(.02)
                    c.cmd('setang 0 0 0'); time.sleep(.45); c.cmd('-forward'); at = pos() or at
                elif w == 'rise':
                    t = time.time()
                    while time.time() - t < 6 and (pos() or at)[2] < 115: time.sleep(.02)
                    at = pos() or at
                else: why = walk([at, w], tol=44 if pts[(pts.index(w) + 1) % len(pts)] == 'rise' else 8); at = pos() or at; time.sleep(.15)
                if why: break
            if not why and abs(at[2] - U) > 12: why = f'ended at {tuple(map(round, at))}'
            if not why: break
        bad += bool(why); print(('FAIL  ' if why else 'PASS  ') + name + (f': {why}' if why else f': up at {tuple(map(round, at))}, try {go + 1}'), flush=True)
    s.cmd('sv_cheats 0'); print('failing:', bad); sys.exit(bool(bad))
if __name__ == '__main__': main()
