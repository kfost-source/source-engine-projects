#!/usr/bin/env python3
"""Screenshots from the running test client.  shots.py PREFIX [view ...]   -> build/shots/"""
import os, shutil, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from rcon import Rcon
G, OUT = os.path.join(HERE, '../.work/client/cstrike/screenshots'), os.path.join(HERE, '../build/shots')
V = dict(over_sw=(-1150, -700, 620, 28, 32), over_ne=(1150, 700, 620, 28, 212), red=(160, 700, 90, 6, -40), red2=(840, 560, 84, 4, 205), blue=(-160, -700, 90, 6, 140), blue2=(-840, -560, 84, 4, 25),
         tspawn=(-1240, -240, 64, 2, 40), ctspawn=(1240, 240, 64, 2, 220), yard=(-1240, 380, 70, 0, 40), lane=(-740, 100, 64, 0, -8), tower_in=(-120, -88, 64, 0, 40), tower_up=(-110, 100, 208, 6, -50),
         boil_g=(-700, 440, 64, 2, -20), boil_u=(-700, 300, 208, 12, 10), loft_g=(700, -440, 64, 2, 160), loft_u=(700, -300, 208, 6, 200), bridge=(-190, 250, 208, 8, 0), stair=(330, 250, 70, -6, 180),
         alley=(-840, 720, 70, 2, 0), store=(-260, 440, 64, 6, 230), window=(-690, 512, 208, 6, 185), north=(-150, 700, 64, 0, -70))
def shoot(r, name, view, q=90):
    x, y, z, p, w = view; r.cmd(f'setpos {x} {y} {z - 64}; setang {p} {w} 0', .1); time.sleep(.45); r.cmd(f'jpeg {name} {q}', .1)
    src = f'{G}/{name}.jpg'
    for _ in range(20):
        time.sleep(.1)
        if os.path.exists(src): time.sleep(.1); shutil.move(src, f'{OUT}/{name}.jpg'); return
    print('missing', name)
def join(r):
    r.cmd('sv_cheats 1; mp_limitteams 0; mp_autoteambalance 0; mp_freezetime 0; mp_roundtime 9; mp_ignore_round_win_conditions 1; bot_quota 0; bot_kick'); r.cmd('jointeam 2'); time.sleep(.4); r.cmd('joinclass 1'); time.sleep(2.5)
    r.cmd('cl_drawhud 0; r_drawviewmodel 0; crosshair 0; net_graph 0; cl_showfps 0; developer 0; con_notifytime 0'); r.cmd('god'); r.cmd('noclip')
if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True); r = Rcon(); join(r)
    for n in sys.argv[2:] or V: shoot(r, f'{sys.argv[1]}_{n}', V[n])
    from PIL import Image
    ns = [n for n in (sys.argv[2:] or V) if os.path.exists(f'{OUT}/{sys.argv[1]}_{n}.jpg')]
    for s in range(0, len(ns), 6):
        sh = Image.new('RGB', (1440, 405 * ((len(ns[s:s + 6]) + 1) // 2)))
        for i, n in enumerate(ns[s:s + 6]): sh.paste(Image.open(f'{OUT}/{sys.argv[1]}_{n}.jpg').resize((720, 405)), (i % 2 * 720, i // 2 * 405))
        sh.save(f'{OUT}/sheet_{sys.argv[1]}_{s // 6}.jpg', quality=88)
    print('done', len(ns))
