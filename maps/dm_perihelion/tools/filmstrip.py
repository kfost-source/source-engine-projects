#!/usr/bin/env python3
"""filmstrip.py OUT SECONDS COUNT [WIDTH] : COUNT client screenshots spread over SECONDS, as one contact sheet."""
import os, sys, time
from PIL import Image, ImageDraw
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); S = R + '/../../../client/cstrike/screenshots/'; sys.path.insert(0, R + '/tools'); import rcon
out, secs, n = sys.argv[1], float(sys.argv[2]), int(sys.argv[3]); W = int(sys.argv[4]) if len(sys.argv) > 4 else 640
c = rcon.wait(port=27025, limit=5); t0 = time.time(); T = []
for i in range(n): f = f'{S}strip_{i}.jpg'; os.path.exists(f) and os.remove(f)
for i in range(n):
    d = t0 + secs * i / max(1, n - 1) - time.time()
    if d > 0: time.sleep(d)
    T.append(time.time() - t0); c.cmd(f'jpeg strip_{i} 88')
time.sleep(.6); C = 3 if W >= 600 else 4; H = W * 9 // 16; s = Image.new('RGB', (C * W, (n + C - 1) // C * H))
for i in range(n):
    im = Image.open(f'{S}strip_{i}.jpg').convert('RGB').resize((W, H)); ImageDraw.Draw(im).text((8, 6), f'{T[i]:.1f} s', fill=(255, 255, 0)); s.paste(im, (i % C * W, i // C * H))
s.save(R + f'/build/shots/{out}.jpg', quality=84); print(s.size)
