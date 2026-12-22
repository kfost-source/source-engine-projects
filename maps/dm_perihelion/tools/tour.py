#!/usr/bin/env python3
"""Photograph fixed viewpoints with the test client.  tour.py SHEET [name-filter ...]
Needs sv_cheats 1 on the server. Viewpoints: eye position, yaw, pitch (down is positive)."""
import os, subprocess, sys, time
from PIL import Image, ImageDraw
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); S = R + '/../client/cstrike/screenshots/'
sys.path.insert(0, R + '/tools')
import rcon
V = {
 'over_sw': (-950, -1000, 700, 45, 32), 'over_ne': (950, 1000, 700, 225, 32), 'top': (0, -20, 1000, 90, 89),
 'plaza_w': (-600, -300, 0, 25, 2), 'plaza_e': (600, 290, 0, 205, 2), 'plaza_n': (60, 520, 110, 255, 10), 'plaza_s': (-200, -500, 64, 60, 4),
 'court': (-180, -140, 64, 130, 0), 'fore': (180, 150, 64, 290, 0), 'deck_w': (-600, 650, 64, 0, 0), 'deck_e': (960, 720, 112, 190, 4),
 'pool': (640, 560, 0, 180, -4), 'alley_e': (620, -660, 64, 180, 0), 'alley_c': (-200, -700, 64, 100, 0), 'alley_w': (-900, -500, 64, 0, 0),
 'garden': (-980, -90, 64, 60, 0), 'yard': (980, 90, 64, 240, 0),
 'lobby': (-440, -60, 64, 140, 0), 'laundry': (-420, 150, 64, 160, 0), 'guest1': (-610, 290, 64, 45, 0), 'flat': (-430, -90, 200, 130, 4), 'flat_out': (-520, -150, 200, 300, 14),
 'walkway': (-360, -40, 200, 80, 6), 'room3': (-180, 370, 200, 160, 4), 'dining': (490, 110, 64, 270, 0), 'kitchen': (600, -190, 64, 240, 0),
 'garage': (190, -370, 64, 310, -6), 'loft': (190, -540, 200, 20, 10), 'lounge': (600, -100, 200, 150, 4), 'store': (480, -540, 200, 70, 6), 'lounge_out': (400, 60, 200, 160, 14),
 'car_in': (90, -135, 10, 125, 0), 'car_top': (0, 0, 135, 125, 10),
 'ring_w': (-1640, 1240, 64, 280, 0), 'ring_n': (-960, 1270, 64, 345, 0), 'ring_e': (1660, -1250, 64, 110, 0), 'ring_s': (1040, -1260, 40, 172, 0),
}
def main():
    sheet, flt = sys.argv[1], sys.argv[2:]
    names = [n for n in V if not flt or any(f in n for f in flt)]
    c = rcon.wait(port=int(os.environ.get('CPORT', 27025)), limit=5)
    c.cmd('cl_drawhud 0; r_drawviewmodel 0; mat_queue_mode 2')
    want = os.environ.get('MAP', 'dm_perihelion'); sv = rcon.wait(port=27015, limit=5); got = sv.cmd('status')
    if f': {want} ' not in got or '1 humans' not in got: sys.exit(f'server is not on {want} with a client connected')
    ims = []
    for n in names:
        x, y, z, yaw, p = V[n]
        sv.cmd(f'pt_cam {x} {y} {z} {p} {yaw}'); time.sleep(0.45)
        g = c.cmd('getpos').split(';')[0].split()[1:]
        if len(g) != 3 or any(abs(float(a) - b) > t for a, b, t in zip(g, (x, y, z), (4, 4, 30))): sys.exit(f'{n}: camera is at {g}, not {x} {y} {z}')
        f = S + f'tour_{n}.jpg'
        if os.path.exists(f): os.remove(f)
        c.cmd(f'jpeg tour_{n} 90')
        for _ in range(60):
            if os.path.exists(f) and os.path.getsize(f): break
            time.sleep(0.05)
        time.sleep(0.12)
        im = Image.open(f).convert('RGB'); os.makedirs(R + '/build/shots/tour', exist_ok=True); im.save(R + f'/build/shots/tour/{n}.jpg', quality=90)
        im = im.resize((480, 270)); ImageDraw.Draw(im).text((6, 4), n, fill=(255, 255, 0)); ims.append(im)
    C = 4; s = Image.new('RGB', (C * 480, (len(ims) + C - 1) // C * 270))
    for i, im in enumerate(ims): s.paste(im, (i % C * 480, i // C * 270))
    s.save(R + f'/build/shots/{sheet}.jpg', quality=82); c.cmd('cl_drawhud 1; r_drawviewmodel 1'); print(len(ims), 'views', s.size)
main()
