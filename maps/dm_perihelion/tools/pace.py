#!/usr/bin/env python3
"""Pace report from ph_stats telemetry.   pace.py file.csv [file.csv ...] [--small|--large] [--map out.png]"""
import collections, math, statistics as st, sys
from PIL import Image, ImageDraw
def lane(x, y, z):
    if z > 100 or (-640 < x < -400 and -120 < y < 560) or (-400 < x < -160 and 340 < y < 560) or math.hypot(x - 490, y + 30) < 176 or (440 < x < 640 and -576 < y < -130): return None   # indoors
    if abs(x) > 1000 or abs(y) > 750: return 'ring'
    if (x < -640 and -120 < y < 560) or (x > 640 and -560 < y < 120): return None                                                       # spawn areas
    if y > 400 or (y > 560) or (x > 640 and y > 330): return 'deck'
    if y < -400 or (x < -640 and y < -330) or (160 < x < 440 and y < -336): return 'alley'
    return 'plaza'
def analyse(files):
    R = collections.defaultdict(list); lanes = collections.Counter(); cells = collections.Counter(); kills = 0; team = {}; flips = []; mins = 0; res = []; D = []; S = []; I = []; seen = 0
    for f in files:
        t0 = t1 = None; side = {}; last = None; win = collections.defaultdict(list); cnt = {2: 0, 3: 0}
        for ln in open(f):
            p = ln.strip().split(',')
            try: t = float(p[0]); k = p[1]
            except (ValueError, IndexError): continue
            if k == 'M': t0 = t; last = t
            if t0 is None: continue
            t1 = t
            if k == 'S':
                c, bot, tm, dl, pt, x, y, z, vis, near, over = int(p[2]), int(p[3]), int(p[4]), float(p[5]), int(p[6]), *map(float, p[7:10]), int(p[10]), float(p[11]), int(p[12])
                team[c] = tm
                if dl > 0.6: R['delay'].append(dl); R['vis'].append(vis); R['near'].append(near); R['over'].append(over); S.append((x, y, z, tm))
                # flip: the side (projected on the lodge-diner axis) from which a team mostly spawns changes sign
                if dl > 0.6:
                    w = win[tm]; w.append((t, x * 0.93 - y * 0.37)); w[:] = [q for q in w if t - q[0] < 20]
                    if len(w) >= 3:
                        m = sum(q[1] for q in w) / len(w); s = 1 if m > 120 else -1 if m < -120 else 0
                        if s and side.get(tm) and s != side[tm]: flips.append((f, t - t0, tm))
                        if s: side[tm] = s
            elif k == 'F': R['first'].append(float(p[3]))
            elif k == 'D':
                R['life'].append(float(p[4])); kl = int(p[3])
                if kl and kl != int(p[2]): kills += 1; kx, ky, kz = map(float, p[8:11]); cells[(math.floor(kx / 128), math.floor(ky / 128), int(kz > 100))] += 1; D.append((kx, ky, kz, *map(float, p[5:8]))); R['range'].append(math.dist((kx, ky, kz), tuple(map(float, p[5:8])))); cnt[team.get(kl, 2)] += 1
            elif k == 'P': l = lane(*map(float, p[4:7])); lanes[l] += 1
            elif k == 'R': res.append(p)
            elif k == 'I': I.append(p)
            elif k == 'E': break
        if t0 is not None: mins += (t1 - t0) / 60; R['score'].append((cnt[2], cnt[3]))
    return R, lanes, cells, kills, flips, mins, res, D, S, I
def stays(files, radius=128, least=10):
    """Every time a player stayed inside a small circle for 10 s or more while not fighting, from the once-a-second track."""
    out = []; tot = 0; mv = []
    for f in files:
        tr = collections.defaultdict(list)
        def close(c):
            t = tr.pop(c, []); i = 0
            while i < len(t):
                j = i
                while j + 1 < len(t) and math.hypot(t[j + 1][1] - t[i][1], t[j + 1][2] - t[i][2]) < radius and not t[j + 1][3]: j += 1
                if t[j][0] - t[i][0] >= least: out.append((t[j][0] - t[i][0], round(t[i][1]), round(t[i][2])))
                i = j + 1
        for ln in open(f):
            p = ln.strip().split(',')
            if len(p) < 3: continue
            if p[1] == 'P':
                q = (float(p[0]), float(p[4]), float(p[5]), len(p) > 7 and p[7] == '1'); tot += 1
                if tr[p[2]]: mv.append(math.hypot(q[1] - tr[p[2]][-1][1], q[2] - tr[p[2]][-1][2]))
                tr[p[2]].append(q)
            elif p[1] in 'SD': close(p[2])
            elif p[1] == 'E': break
        for c in list(tr): close(c)
    return sorted(out, reverse=True), tot, mv
def main():
    a = sys.argv[1:]; mp = a[a.index('--map') + 1] if '--map' in a else None; files = [x for x in a if x.endswith('.csv')]
    R, lanes, cells, kills, flips, mins, res, D, S, I = analyse(files)
    q = lambda v, p: sorted(v)[min(len(v) - 1, int(len(v) * p))] if v else float('nan')
    print(f'{len(files)} matches, {mins:.1f} min, {kills} kills, scores {R["score"][:12]}')
    print(f'first sighting  median {q(R["first"], .5):5.2f} s   (p90 {q(R["first"], .9):.1f})   target < 5')
    print(f'life length     median {q(R["life"], .5):5.2f} s   (p25 {q(R["life"], .25):.1f}, p75 {q(R["life"], .75):.1f})   target 15-25')
    print(f'side flips      {len(flips)} = one per {mins * 60 / max(1, len(flips)):.0f} s (both teams counted: {mins * 120 / max(1, len(flips)):.0f} s per team)   target <= 90')
    top = cells.most_common(4); print('hot spots       ' + ', '.join(f'({c[0][0] * 128 + 64},{c[0][1] * 128 + 64}{" up" if c[0][2] else ""}) {100 * c[1] / max(1, kills):.1f}%' for c in top) + '   target max 12')
    tot = sum(lanes[l] for l in ('deck', 'plaza', 'alley')); print('lanes           ' + ', '.join(f'{l} {100 * lanes[l] / max(1, tot):.0f}%' for l in ('deck', 'plaza', 'alley')) + f'   target 25-45   (indoors/spawn {100 * lanes[None] / max(1, sum(lanes.values())):.0f}%, ring {100 * lanes["ring"] / max(1, sum(lanes.values())):.0f}%)')
    n = len(R['delay']); print(f'respawns        {n}, delay {min(R["delay"], default=0):.3f}-{max(R["delay"], default=0):.3f} s, in view {100 * sum(v == 2 for v in R["vis"]) / max(1, n):.1f}%, in line of sight {100 * sum(v > 0 for v in R["vis"]) / max(1, n):.1f}%, overlapping {sum(R["over"])}, rescues {len(res)}')
    print(f'kill range      median {q(R["range"], .5):.0f}, p10 {q(R["range"], .1):.0f}, p90 {q(R["range"], .9):.0f};  idle nudges {sum(p[-1] == "0" for p in I)}, relocations {sum(p[-1] == "1" for p in I)}, longest still {max((float(p[3]) for p in I), default=0):.1f} s')
    st_, tot, mv = stays(files); print(f'one-spot stays  {len(st_)} of 10 s or more ({100 * sum(x[0] for x in st_) / max(1, tot):.1f}% of player time), longest {[(round(a), x, y) for a, x, y in st_[:4]]};  median travel {q(mv, .5):.0f} units/s   target none over 10 s')
    if mp:
        W, H, k = 1050, 810, .5; big = '--large' in a
        if big: W, H = 1750, 1350
        im = Image.new('RGB', (int(2 * W * k), int(2 * H * k)), (24, 24, 28)); d = ImageDraw.Draw(im); T = lambda x, y: ((x + W) * k, (H - y) * k)
        for r in ((-640, -120, -400, 560), (-400, 340, -160, 560), (440, -576, 640, -130), (160, -576, 440, -336), (-1000, -750, 1000, 750), (-160, -400, 160, 400)): d.rectangle((*T(r[0], r[3]), *T(r[2], r[1])), outline=(90, 90, 100))
        d.ellipse((*T(314, 146), *T(666, -206)), outline=(90, 90, 100))
        for kx, ky, kz, vx, vy, vz in D: d.line((*T(kx, ky), *T(vx, vy)), fill=(70, 50, 40)); x, y = T(kx, ky); d.ellipse((x - 2, y - 2, x + 2, y + 2), fill=(255, 160, 40) if kz < 100 else (255, 60, 200))
        for x, y, z, tm in S: x, y = T(x, y); d.rectangle((x - 2, y - 2, x + 2, y + 2), fill=(70, 220, 200) if tm == 2 else (255, 96, 70))
        im.save(mp)
if __name__ == '__main__': main()
