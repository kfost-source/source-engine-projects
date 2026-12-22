#!/usr/bin/env python3
"""Soak test on a running server: soak.py NAME MINUTES mode=dom [bots=50] [layout=large] [cvar=value...]
Matches follow each other as they would for players. Every minute it logs tick time, frame gaps, CPU, memory, edicts, handles, team sizes and rescues."""
import csv, os, re, subprocess, sys, time
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path[:0] = [R + '/tools']; import rcon
name, mins, args = sys.argv[1], float(sys.argv[2]), sys.argv[3:]; port = int(os.environ.get('PORT', 27015)); bots = int(dict(a.split('=') for a in args).get('bots', 50))
SRV = R + '/../../../srv/css'; pid = open(f'{SRV}/srcds_{port}.pid').read().strip(); out = f'{R}/build/soak'; os.makedirs(out, exist_ok=True)
probe = R + '/build/tickprobe'
if not os.path.exists(probe): subprocess.run(['gcc', '-O2', '-o', probe, R + '/tools/tickprobe.c'], check=True)
if not any(a.startswith('bots=') for a in args): args += ['bots=50']
if not any(a.startswith('layout=') for a in args): args += ['layout=large']
r = subprocess.run([sys.executable, R + '/tools/match.py', *args], capture_output=True, text=True); print(r.stdout.strip()); assert r.returncode == 0, r.stderr
c = rcon.wait(port=port, limit=10); c.cmd('ph_perf'); f = open(f'{out}/{name}.csv', 'w'); w = csv.writer(f)
w.writerow('minute mean p50 p95 p99 max main_cpu fps late22 late50 longest_gap rss_mb edicts handles t ct respawn_mean respawn_max rescues relocated matches'.split())
num = lambda p, s, d=0: float(m[1]) if (m := re.search(p, s)) else d
t0 = time.time(); k = 0
while time.time() - t0 < mins * 60:
    k += 1; end = t0 + k * 60
    p = subprocess.run([probe, pid, f'{max(5, end - time.time() - 2):.0f}'], capture_output=True, text=True).stdout
    kc, pf = c.cmd('ph_kc'), c.cmd('ph_perf'); hf = f'handles_{port}.txt'; c.cmd(f'sm_dump_handles {hf}'); time.sleep(.3); c.cmd('ph_perf')          # the dump itself stalls the server: keep it out of the figures
    h = -1
    for q in (f'{SRV}/cstrike/{hf}', f'{SRV}/{hf}', f'{SRV}/cstrike/addons/sourcemod/{hf}'):
        if os.path.exists(q): h = sum('perihelion' in l for l in open(q, errors='replace')); os.remove(q); break
    rss = int(re.search(r'VmRSS:\s+(\d+)', open(f'/proc/{pid}/status').read())[1]) / 1024; tm = re.search(r'teams (\d+) v (\d+)', kc)
    row = [k] + [num(x + r'=([\d.]+)', p) for x in ('mean', 'p50', 'p95', 'p99', 'max', 'main_thread')] + [num(r'= ([\d.]+) per second', pf), num(r'over 22 ms: (\d+)', pf), num(r'over 50 ms: (\d+)', pf), num(r'longest ([\d.]+)', pf), round(rss, 1), num(r'edicts (\d+)', kc), h, int(tm[1]), int(tm[2]), num(r'mean ([\d.]+) ms, max', pf), num(r'ms, max ([\d.]+)', pf), num(r'rescues (\d+)', kc), num(r'relocated (\d+)', kc), num(r'match (\d+)', kc)]
    w.writerow(row); f.flush()
f.close(); D = list(csv.DictReader(open(f'{out}/{name}.csv'))); g = lambda q: [float(d[q]) for d in D]
print(f"{name}: {len(D)} min, server {sum(g('fps')) / len(D):.2f} fps (lowest minute {min(g('fps')):.2f}); tick mean {sum(g('mean')) / len(D):.2f}, p99 worst minute {max(g('p99')):.2f}, peak {max(g('max')):.1f} ms; main thread {sum(g('main_cpu')) / len(D):.0f}% (peak {max(g('main_cpu')):.0f}%)")
print(f"  frame gaps over 50 ms: {sum(g('late50')):.0f}, longest {max(g('longest_gap')):.0f} ms; memory {D[0]['rss_mb']} -> {D[-1]['rss_mb']} MB; edicts {min(g('edicts')):.0f}-{max(g('edicts')):.0f} (first {D[0]['edicts']}, last {D[-1]['edicts']}); handles {min(g('handles')):.0f}-{max(g('handles')):.0f}; teams {D[-1]['t']} v {D[-1]['ct']}, smallest {min(min(g('t')), min(g('ct'))):.0f}; rescues {max(g('rescues')):.0f}, relocations {max(g('relocated')):.0f}")
