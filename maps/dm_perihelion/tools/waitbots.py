#!/usr/bin/env python3
"""Wait until N bots are in the game (or the count stops growing). waitbots.py N [limit seconds]"""
import re, sys, time, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rcon import Rcon
r, want, lim, t0, best, tb = Rcon(), int(sys.argv[1]), float(sys.argv[2]) if len(sys.argv) > 2 else 30, time.time(), -1, time.time()
while True:
    n = int(re.search(r'(\d+) bots', r.cmd('status')).group(1))
    if n > best: best, tb = n, time.time()
    if n >= want or time.time() - t0 > lim or time.time() - tb > 6: break
    time.sleep(0.25)
print(f'{n} bots after {time.time() - t0:.1f}s'); sys.exit(n < want)
