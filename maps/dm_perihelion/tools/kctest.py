#!/usr/bin/env python3
"""Stage one kill against the live client and photograph the killcam.
   kctest.py NAME WEAPON DIST DELAY STRAFE [seconds after death ...]"""
import os, re, subprocess, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rcon import Rcon
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__))
WORK = os.path.dirname(os.path.dirname(HERE))
SH, OUT = os.path.join(WORK, 'client/cstrike/screenshots'), os.path.join(HERE, '../build/shots')
os.makedirs(OUT, exist_ok=True)
name, weapon, dist, delay, strafe = sys.argv[1:6]
if ',' in strafe: strafe = strafe.replace(',', ' ')          # 'strafe,die_after_throw'
at = [float(x) for x in sys.argv[6:]] or [0.15, 0.8, 1.5, 2.2, 2.5, 2.8, 3.3]
s, c = Rcon(27015), Rcon(27025)
st = lambda: s.cmd('pt_human')
for _ in range(60):
    if 'alive=1' in st(): break
    time.sleep(0.2)
c.cmd('cl_showfps 0; net_graph 0; con_drawnotify 0; hideconsole; gameui_hide')
s.cmd('pt_panels'); time.sleep(0.4)
print(s.cmd(f'pt_stage {weapon} {dist} {delay} {strafe}').strip())
t0 = time.time()
c.cmd(f'jpeg {name}_live 85')
while 'alive=1' in st():
    if time.time() - t0 > float(delay) + 12: sys.exit('human did not die')
    time.sleep(0.01)
td = time.time()
print('died', st().strip())
for i, a in enumerate(at):
    time.sleep(max(0, td + a - time.time()))
    c.cmd(f'jpeg {name}_{i} 85')
while 'alive=0' in st() and time.time() - td < 6: time.sleep(0.01)
print(f'alive again after {time.time() - td:.2f}s (measured from outside)')
time.sleep(0.5); s.cmd('pt_free')
files = [f'{name}_live'] + [f'{name}_{i}' for i in range(len(at))]
ims = []
for f in files:
    p = os.path.join(SH, f + '.jpg')
    if os.path.exists(p): ims.append(Image.open(p).resize((640, 360))); os.replace(p, os.path.join(OUT, f + '.jpg'))
W = 3; H = (len(ims) + W - 1) // W
sheet = Image.new('RGB', (640 * W, 360 * H))
for i, im in enumerate(ims): sheet.paste(im, (640 * (i % W), 360 * (i // W)))
sheet.save(os.path.join(OUT, f'{name}_sheet.jpg'), quality=82); print(f'build/shots/{name}_sheet.jpg')
