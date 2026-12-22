#!/usr/bin/env python3
"""Photograph the finished map for docs/screenshots/.  gallery.py [name ...]
Needs tools/server.sh and tools/client.sh running with the client on a team and alive. Bots are held still for the views."""
import os, sys, time
from PIL import Image
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, R + '/tools'); import rcon
from tour import V
G = {'lane_plaza': 'plaza_e', 'lane_plaza_from_deck': 'plaza_n', 'lane_deck': 'deck_w', 'lane_deck_pool': 'pool', 'lane_alley': 'alley_c', 'lane_alley_garage': 'alley_e', 'spawn_garden': 'garden', 'spawn_yard': 'yard',
     'lodge_down_lobby': 'lobby', 'lodge_down_laundry': 'laundry', 'lodge_down_guest_rooms': 'guest1', 'lodge_up_walkway': 'walkway', 'lodge_up_guest_room': 'room3', 'lodge_up_flat': 'flat',
     'diner_down_dining': 'dining', 'diner_down_kitchen': 'kitchen', 'diner_down_garage': 'garage', 'diner_up_lounge': 'lounge', 'diner_up_storeroom': 'store', 'diner_up_loft': 'loft',
     'ring_back_court': 'back_w', 'ring_truck_lot': 'truck', 'ring_maintenance_yard': 'yard_n', 'ring_wash': 'ring_s', 'monorail_inside': 'car_in', 'monorail_roof': 'car_top', 'overview': 'over_sw', 'plaza_from_catwalk': 'catwalk'}
S = R + '/../../../client/cstrike/screenshots/'; O = R + '/docs/screenshots/'; os.makedirs(O, exist_ok=True)
s = rcon.wait(port=int(os.environ.get('PORT', 27015)), limit=5); c = rcon.wait(port=int(os.environ.get('CPORT', 27025)), limit=5); want = sys.argv[1:] or list(G)
if 'alive=1' not in s.cmd('pt_human'): sys.exit('the client is not alive on this server')
s.cmd('sv_cheats 1; pt_panels'); time.sleep(1); c.cmd('cl_drawhud 0; r_drawviewmodel 0; hideconsole; gameui_hide')
for n in want:
    x, y, z, yaw, p = V[G[n]]; s.cmd(f'pt_cam {x} {y} {z} {p} {yaw}'); time.sleep(2.0); f = S + f'g_{n}.jpg'     # long enough for the light to settle on the new view
    if os.path.exists(f): os.remove(f)
    c.cmd(f'jpeg g_{n} 95'); t = time.time()
    while not (os.path.exists(f) and os.path.getsize(f)) and time.time() - t < 6: time.sleep(.05)
    time.sleep(.15); Image.open(f).convert('RGB').resize((1280, 720), Image.LANCZOS).save(O + n + '.jpg', quality=84)
c.cmd('cl_drawhud 1; r_drawviewmodel 1'); s.cmd('sv_cheats 0'); print(len(want), 'pictures')
