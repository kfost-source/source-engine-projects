"""Everything that makes dm_perihelion look like a place: room finishes, signs, landmarks, guideway, props, sky and sound.
Nothing here changes where a player can stand; the tuned layout stays in generate.py."""
import math, os, struct
import generate as g
from vmf import *
from generate import R, P, M, prop, beam, lamp, ROOF, UCEIL, CEIL, FF, DECK, PLAZA, SKY, CX, CY, RX, RY, WALLH, DC, DR, CAR_POS, CAR_ANG

MATS = os.path.join(g.HERE, '..', 'materials', 'perihelion')
# x0 y0 z0 x1 y1 z1   wall, floor, ceiling.  First match wins.
ROOMS = [((-624, -104, 0, -416, 172, 130), 'wall_starburst', 'terrazzo_lobby', 'ceiling_panel'), ((-624, 172, 0, -416, 308, 130), 'tile_laundry', 'checker_kitchen', 'ceiling_panel'),
         ((-624, 308, 0, -416, 544, 130), 'stucco_pink', 'carpet_orbit', 'ceiling_panel'), ((-416, 356, 0, -176, 544, 130), 'panel_walnut', 'carpet_teal', 'ceiling_panel'),
         ((-624, -104, 130, -416, 124, 256), 'panel_walnut', 'carpet_orbit', 'ceiling_panel'), ((-624, 124, 130, -416, 268, 256), 'stucco_mint', 'carpet_teal', 'ceiling_panel'),
         ((-624, 268, 130, -416, 544, 256), 'stucco_pink', 'carpet_orbit', 'ceiling_panel'), ((-416, 356, 130, -176, 544, 256), 'wall_starburst', 'carpet_teal', 'ceiling_panel'),
         ((456, -560, 0, 624, -190, 130), 'tile_pink', 'checker_kitchen', 'ceiling_panel'), ((456, -560, 130, 624, -190, 256), 'stucco_mustard', 'concrete_warm', 'ceiling_panel'),
         ((310, -210, 0, 670, 150, 130), 'wall_orbits', 'checker_diner', 'ceiling_panel'), ((310, -210, 130, 670, 150, 256), 'stucco_plum', 'terrazzo_lobby', 'ceiling_panel'),
         ((176, -560, 0, 440, -352, 256), 'corr_mustard', 'garage_floor', 'corr_teal')]
CUTS = [((-640, -120, -400, 560), 1, (172, 308, 124, 268)), ((-640, -120, -160, 560), 2, (130,)), ((310, -580, 670, 150), 2, (130,))]
BACK = {'lodge_in': 'trim_cream', 'lodge_floor': 'terrazzo_deck', 'diner_in': 'trim_cream', 'diner_floor': 'terrazzo_deck'}
SCALE = {'panel_walnut': .25, 'stucco_pink': .5, 'stucco_mint': .5, 'stucco_plum': .5, 'stucco_mustard': .5, 'terrazzo_lobby': .25}


def paint():
    keys = {'perihelion/_' + k: k for k in BACK}; lodge, coral, must = P['lodge'].mat, P['diner'].mat, P['garage'].mat
    out = []
    for s in M.solids:
        parts = [s]
        if any(f.tex.mat in keys or f.tex.mat in (lodge, coral) for f in s.faces):
            for (x0, y0, x1, y1), ax, at in CUTS:
                if s.lo[0] >= x0 - 1 and s.hi[0] <= x1 + 1 and s.lo[1] >= y0 - 1 and s.hi[1] <= y1 + 1:
                    for a in at: parts = [q for r in parts for q in split(r, ax, a)]
        out += parts
    for s in out:
        for f in s.faces:
            m = f.tex.mat
            if m in keys:
                c = mul(tuple(sum(p[i] for p in f.pts) for i in range(3)), 1 / len(f.pts)); p = add(c, mul(f.n, 3)); t = None
                for b, w, fl, ce in ROOMS:
                    if all(b[i] <= p[i] <= b[i + 3] for i in range(3)): t = fl if f.n[2] > .7 else ce if f.n[2] < -.7 else w; break
                f.tex = R(t or BACK[keys[m]], SCALE.get(t, .25))
            elif m == lodge and s.lo[2] >= 129: f.tex = R('stucco_cream', .5)
            elif m == coral and s.lo[2] < 129 and abs(s.lo[0] + s.hi[0] - 2 * DC[0]) < 380 and s.hi[1] > -196: f.tex = R('chrome_band')
    M.solids[:] = out


def dims(m):
    with open(os.path.join(MATS, m + '.vtf'), 'rb') as f: return struct.unpack_from('<HH', f.read(24), 16)


def sign(m, x, y, z, w, h, face, t=3, both=False, back='trim_dark'):
    """Flat sign centred on x y z, facing n/s/e/w."""
    v = face in 'ns'; b = box(x - w / 2, y - t / 2, z - h / 2, x + w / 2, y + t / 2, z + h / 2, R(back)) if v else box(x - t / 2, y - w / 2, z - h / 2, x + t / 2, y + w / 2, z + h / 2, R(back))
    d = {'n': (0, 1, 0), 's': (0, -1, 0), 'e': (1, 0, 0), 'w': (-1, 0, 0)}[face]
    show = [d, mul(d, -1)] if both else [d]
    fitted(b, 'perihelion/' + m, dims(m), [f.n for f in b.faces if not any(dot(f.n, k) > .9 for k in show)], 8)
    M.detail(b)


def glow(x, y, z, c, p, r=300): M.ent('light', (x, y, z), _light=f'{c} {p}', _fifty_percent_distance=r / 3, _zero_percent_distance=r)


def burst(x, y, z, r, axis, m, n=8, t=5):
    for i in range(n):
        a = math.pi * i / n; q = r if i % 2 == 0 else r * .6; dx, dz = q * math.sin(a), q * math.cos(a)
        p0, p1 = ((x, y - dx, z - dz), (x, y + dx, z + dz)) if axis == 'x' else ((x - dx, y, z - dz), (x + dx, y, z + dz))
        M.detail(tube(p0, p1, t / 2, m, 6))


def landmarks():
    # lodge: roof sign with a starburst, visible over the car from the whole plaza
    sign('sign_lodge', -330, 60, ROOF + 48, 256, 64, 'e', 6, back='trim_orange')
    for y in (-50, 170): M.detail(box(-336, y - 4, ROOF, -330, y + 4, ROOF + 18, R('trim_dark')))
    burst(-334, 60, ROOF + 128, 52, 'x', R('neon_gold')); M.detail(cylinder(-334, 60, 5, ROOF + 78, ROOF + 128, R('trim_dark'), 8)); glow(-300, 60, ROOF + 110, '255 205 110', 260, 420)
    # diner: a ringed planet over the lounge
    cx, cy = DC; z = ROOF + 92; prof = [(0, 14), (12, 32), (28, 45), (46, 50), (64, 45), (80, 32), (92, 14)]
    M.detail([cylinder(cx, cy, r0, z - 46 + a, z - 46 + b, R('trim_orange' if i % 2 else 'stucco_coral'), 12, 15, r1) for i, ((a, r0), (b, r1)) in enumerate(zip(prof, prof[1:]))], cylinder(cx, cy, 8, ROOF, z - 44, R('trim_dark'), 8))
    M.detail(rotate(ring(cx, cy, 66, 88, z - 2, z + 2, R('neon_gold'), 20), (cx, cy, z), 30, 0, 20)[0])
    sign('sign_diner', cx - 158, cy, ROOF + 42, 224, 56, 'w', 6, back='chrome')
    for y in (cy - 80, cy + 80): M.detail(box(cx - 156, y - 4, ROOF, cx - 150, y + 4, ROOF + 16, R('trim_dark')))
    glow(cx - 200, cy, ROOF + 40, '255 90 70', 200, 360); glow(cx, cy, z + 70, '255 200 100', 160, 300)
    M.detail(ring(cx, cy, DR, DR + 5, CEIL - 6, CEIL + 2, R('neon_pink'), 24))
    for i in range(0, 24, 3): t = math.radians(i * 15); glow(cx + (DR + 20) * math.cos(t), cy + (DR + 20) * math.sin(t), CEIL - 8, '255 100 150', 50, 150)
    # garage
    sign('sign_garage', 262, -334.5, 176, 176, 22, 'n')


def signs():
    sign('sign_vacancy', -398.5, -76, 84, 48, 48, 'e'); sign('sign_office', -398.5, 0, 116, 56, 14, 'e', 2); sign('sign_laundry', -398.5, 222, 116, 56, 14, 'e', 2); sign('sign_laundry', -641.5, 222, 122, 80, 20, 'w')
    sign('sign_ice', -398.5, 110, 84, 40, 40, 'e'); glow(-380, -76, 84, '255 120 150', 60, 160)
    sign('zone_a', -350, 338.5, 74, 48, 48, 's'); sign('zone_b', -158.5, 120, -32, 48, 48, 'e'); sign('zone_c', 438.5, -224, 74, 44, 44, 'w')
    sign('sign_pool', 60, 746.5, DECK + 84, 128, 32, 's'); sign('sign_pool', 700, 428.5, 22, 100, 25, 's')
    sign('sign_menu', 454.5, -300, 84, 1, 1, 'w') if False else None
    sign('sign_menu', 457.5, -345, 78, 52, 52, 'e'); sign('poster_moon', -440, 313.5, 66, 32, 64, 'n'); sign('poster_sun', 457.5, -400, FF + 62, 32, 64, 'e'); sign('poster_moon', -500, 129.5, FF + 60, 30, 60, 'n')
    sign('poster_sun', -200, 357.5, 72, 28, 56, 'n'); sign('poster_moon', 177.5, -440, 66, 40, 80, 'e')
    # upstairs doors, folded back against the wall
    for i, y in enumerate((-8, 134)): sign(f'door_{i + 1}', -398.5, y, FF + 53, 58, 106, 'e')
    sign('door_4', -204, 338.5, FF + 53, 58, 106, 's')
    for x, y, f in ((-968, 543, 's'), (968, -543, 'n')): sign('sign_stop', x * .9, y, 130, 128, 64, f)
    for (s, a, b) in g.GATES:                                  # each gap in the core wall says where it leads
        m = (a + b) / 2; q = {'w': (-CX + 1, m, 'e'), 'e': (CX - 1, m, 'w'), 'n': (m, CY - 1, 's'), 's': (m, -CY + 1, 'n')}[s]
        sign('sign_line', q[0], q[1], 178, 160, 20, q[2])
    # toppled neon sign in the plaza: letters lie on its side
    f = rotate([], (100, 170, PLAZA), 12)[1]
    for sg, m in ((1, 'sign_stop'), (-1, 'sign_line')):
        w, h = (100, 50) if sg > 0 else (160, 20)
        b = box(100 - w / 2, 170 + sg * 11, PLAZA + 4, 100 + w / 2, 170 + sg * 13, PLAZA + 4 + h, R('trim_dark'))
        M.detail(fitted(b, 'perihelion/' + m, dims(m), [k.n for k in b.faces if dot(k.n, (0, sg, 0)) < .9]).moved(f))


def guideway():
    """The Solar Line crosses on the diagonal, over both buildings; the span above the plaza has collapsed."""
    a = math.radians(CAR_ANG[1]); d = (math.cos(a), math.sin(a)); at = lambda t, z: (d[0] * t, d[1] * t, z)
    c = R('concrete_warm', .25, 16, 'face'); top = 346
    M.detail(beam(at(345, top), at(1640, top), 40, 34, c), beam(at(-1700, top), at(-400, top), 40, 34, c))
    M.detail(beam(at(345, top + 6), at(1640, top + 6), 14, 6, R('trim_orange')), beam(at(-1700, top + 6), at(-400, top + 6), 14, 6, R('trim_orange')))
    M.detail(beam(at(262, top - 48), at(345, top), 40, 30, c), beam(at(-400, top), at(-322, top - 40), 40, 30, c))
    for t in (500, -560): x, y, _ = at(t, 0); M.detail(cylinder(x, y, 20, ROOF, top - 34, P['pylon'], 8, None, 26))
    for t in (1150, 1500, -1120, -1480):
        x, y, _ = at(t, 0); M.detail(cylinder(x, y, 26, -60, 40, P['pylon'], 8, None, 20), cylinder(x, y, 20, 40, 290, P['pylon'], 8), cylinder(x, y, 20, 290, top - 34, P['pylon'], 8, None, 40))
        if abs(y) > 1100: M.add(box(x - 34, min(y, math.copysign(RY, y)), -60, x + 34, max(y, math.copysign(RY, y)), g.SKY, g.CLIP))      # the gap to the cliff is just wide enough to drop into and get wedged
    for sg in (1, -1):                                          # tunnel mouths in the cliffs
        t = sg * RY / abs(d[1]); x, y, _ = at(t, 0); Y0, Y1 = (RY - 60, RY + 64) if sg > 0 else (-RY - 64, -RY + 60)
        M.add(box(x - 210, RY if sg > 0 else -RY - 64, 384, x + 210, RY + 64 if sg > 0 else -RY, 640, P['rock']))
        for q in ((x - 130, 300, x - 96, 500), (x + 96, 300, x + 130, 500), (x - 130, 500, x + 130, 530)): M.detail(box(q[0], Y0, q[1], q[2], Y1, q[3], R('trim_teal')))
        fy = RY - 6 if sg > 0 else -RY + 6; M.detail(box(x - 96, fy, 300, x + 96, fy + 4 * sg, 500, Tex('tools/toolsblack')))


def facades():
    M.detail([box(x - 5, CY - 7, 0, x + 5, CY, WALLH, R('stucco_teal' if x < 0 else 'stucco_coral')) for x in range(-880, 1000, 220) if not -615 < x < -395 and not 730 < x < 940 and not -260 < x])
    cop = R('trim_orange')
    for x0, y0, x1, y1 in ((-CX - 38, CY - 6, CX + 38, CY + 38), (-CX - 38, -CY - 38, CX + 38, -CY + 6), (-CX - 38, -CY + 6, -CX + 6, CY - 6), (CX - 6, -CY + 6, CX + 38, CY - 6)): M.detail(box(x0, y0, WALLH, x1, y1, WALLH + 10, cop))
    for x0, y0, x1, y1 in ((-CX, -138, -640, -118), (-CX, 542, -640, 562), (640, 118, CX, 138), (640, -562, CX, -542)): M.detail(box(x0, y0, 184, x1, y1, 192, R('trim_cream')))
    # painted bands: teal for the lodge half, coral for the diner half
    for x in (-CX, CX):
        t = R('stucco_teal' if x < 0 else 'stucco_coral', .5); sg = 1 if x < 0 else -1
        for y0, y1 in (((-CY, -402), (-206, 248), (444, CY)) if x < 0 else ((-CY, -444), (-248, 206), (402, CY))): M.detail(box(x, y0, 0, x + sg * 1.5, y1, 56, t))
    # awnings over the shop fronts
    for x0, y0, x1, y1, z, m, d in ((-318, -44, -290, 44, 118, 'awning_teal', 'e'), (170, -334, 300, -300, 122, 'awning_orange', 'n'), (184, -606, 296, -578, 112, 'awning_red', 's'), (642, -278, 672, -202, 114, 'awning_red', 'e')):
        M.detail(ramp(x0, y0, x1, y1, z - 2, z + 1, z + 12, {'e': 'w', 'n': 's', 's': 'n'}[d], R(m, .125)))
    # booths against the dining room windows
    cx, cy = DC
    for s in (3, 4, 7, 8, 9):
        a0, a1 = s * 15 + 1, s * 15 + 14
        M.detail(ring(cx, cy, 132, 156, 0, 17, R('vinyl_red', .125), 1, a0, a1), ring(cx, cy, 156, 163, 0, 34, R('vinyl_red', .125), 1, a0, a1))
    M.detail(cylinder(cx, cy, DR - 12, -1, 1, mats(R('trim_dark'), top=R('checker_diner')), 24, 0))
    for i in range(5): t = math.radians(160 + 25 * i); prop('props/cs_militia/barstool01', cx + 110 * math.cos(t), cy + 110 * math.sin(t), 0)
    # laundry folding table is a prop shelf; kitchen, lounge and rooms
    for a in (('props/cs_militia/stove01', 612, -520, 18, 180, 1), ('props_wasteland/kitchen_shelf002a', 612, -470, 0, 180, 0), ('props/cs_office/microwave', 500, -400, 38, 0, 0), ('props/cs_office/tv_plasma', -622, 90, FF + 48, 0, 0),
              ('props/cs_office/radio', -596, 500, FF + 24, 40, 0), ('props/cs_office/plant01', -190, 372, FF, 0, 0), ('props/cs_office/plant01', -606, -88, 0, 30, 0), ('props/cs_office/plant01', 372, 60, FF, 0, 0), ('props/cs_office/plant01', 640, 26, 0, 0, 0),
              ('props/cs_office/bookshelf1', -614, 420, FF, 0, 1), ('props/cs_office/file_cabinet1', 616, -200, FF, 180, 0), ('props/cs_office/phone', -494, -34, 40, 220, 0), ('props/cs_office/coffee_mug', 398, 20, 41, 0, 0), ('props/cs_office/coffee_mug', 440, -106, 41, 60, 0),
              ('props_vehicles/tire001c_car', 424, -540, 14, 90, 0), ('props_vehicles/tire001c_car', 424, -532, 42, 80, 0), ('props_c17/oildrum001', 192, -544, 0, 0, 1), ('props_c17/oildrum001', 192, -544, FF, 0, 1), ('props_c17/suitcase001a', -470, -62, 10, 25, 0),
              ('props_junk/trashdumpster01a', -962, -700, 27, 90, 1), ('props/cs_assault/acunit02', -118, -520, 110, 180, 0), ('props/cs_assault/acunit02', 162, -470, 120, 0, 0), ('props_c17/oildrum001', 180, -606, 0, 0, 1), ('props_c17/oildrum001', 978, -720, 0, 0, 1), ('props_c17/oildrum001', 978, -688, 0, 40, 1)):
        prop(*a)
    # cacti: garden, wash, ring
    for i, (x, y, z) in enumerate(((-975, 540 - 20, 0), (-978, 200, 0), (-976, -96, 0), (-690, 420, 36), (-664, 520, 0), (-690, 40, 36), (-980, 720, 0), (-985, -520, 0), (-1470, -940, 0), (-1440, 660, 0), (-1090, 1240, 0), (-900, -940, 0), (-20, -940, 0), (420, -1270, -48), (-700, -1240, 0), (1060, -1180, 0), (-1660, 540, 0), (-1660, -620, 0), (1660, 600, 0), (-1080, 640, 0))):
        prop('props/de_inferno/cactus' + ('' if i % 2 else '2'), x, y, z, i * 67)


def lights():
    for x, y, z, c, p in ((-360, 120, 112, '255 214 160', 90), (-360, 300, 112, '255 214 160', 90), (-240, 300, 112, '255 214 160', 90), (400, -250, 112, '255 170 120', 90), (170, 700, DECK + 88, '255 220 170', 50), (470, 706, DECK + 88, '255 220 170', 50), (740, 575, DECK + 88, '255 220 170', 50),
                          (-520, -150, 112, '255 214 160', 80), (150, 1100, 200, '225 240 255', 220), (-100, 1100, 200, '225 240 255', 180), (-900, 240, 130, '190 255 230', 60), (900, -240, 130, '255 190 150', 60)):
        M.ent('light', (x, y, z), _light=f'{c} {p}', _fifty_percent_distance='120', _zero_percent_distance='340')
    f = rotate([], CAR_POS, CAR_ANG[1], CAR_ANG[0], CAR_ANG[2])[1]
    for x in (-170, 0, 170): M.ent('light', f(add(CAR_POS, (x, 0, 92))), _light='255 190 110 60', _fifty_percent_distance='70', _zero_percent_distance='220')
    for x, y, z in ((-520, 40, 60), (-520, 240, 60), (-520, 430, 60), (-290, 450, 60), (-520, 20, FF + 60), (-520, 410, FF + 60), (540, -300, 60), (480, 40, 60), (520, 60, FF + 60), (540, -480, FF + 60), (270, -440, 60), (-240, 60, 60), (240, -120, 60),
                    (-60, -300, 0), (60, 310, 0), (0, 0, 20), (60, 640, DECK + 60), (560, 560, 0), (880, 580, DECK + 60), (-200, -640, 60), (420, -680, 60), (-860, -620, 60), (-860, 200, 60), (860, -200, 60), (-1300, 300, 80), (150, 1000, 80), (1380, 0, 80), (0, -1120, 20)): M.ent('env_cubemap', (x, y, z), cubemapsize='6')


def finale():
    """A righted, lit copy of the car waits in a sealed sky room; the plugin swaps it in when the match ends."""
    O = (1200, 0, 1500); b = [s.moved(lambda p: add(p, O)) for s in g.car_solids()]
    M.ent('func_brush', O, solids=b, targetname='ph_car_moving', StartDisabled='1', Solidity='1', vrad_brush_cast_shadows='0')
    x, y, z = O; q = (x - 420, y - 220, z - 120, x + 420, y + 220, z + 320); s = SKYBOX
    M.add(box(q[0] - 16, q[1] - 16, q[2] - 16, q[3] + 16, q[4] + 16, q[2], s), box(q[0] - 16, q[1] - 16, q[5], q[3] + 16, q[4] + 16, q[5] + 16, s), box(q[0] - 16, q[1], q[2], q[0], q[4], q[5], s), box(q[3], q[1], q[2], q[3] + 16, q[4], q[5], s),
          box(q[0] - 16, q[1] - 16, q[2], q[3] + 16, q[1], q[5], s), box(q[0] - 16, q[4], q[2], q[3] + 16, q[4] + 16, q[5], s))
    for dx in (-170, 0, 170): M.ent('light', (x + dx, y, z + 92), _light='255 205 130 300', _fifty_percent_distance='100', _zero_percent_distance='260')
    for sy in (-34, 34):
        M.ent('point_spotlight', (x + 254, y + sy, z + 30), (8, 0, 0), targetname='ph_car_beam', parentname='ph_car_moving', SpotlightLength='900', SpotlightWidth='70', rendercolor='255 236 190', renderamt='255', spawnflags='2', HDRColorScale='.7')
    M.ent('light_dynamic', (x + 250, y, z + 40), (10, 0, 0), targetname='ph_car_light', parentname='ph_car_moving', _light='255 230 180 400', brightness='5', distance='1100', _cone='34', _inner_cone='20', spotlight_radius='420', pitch='-10', spawnflags='1', style='0')
    M.ent('info_target', CAR_POS, CAR_ANG, targetname='ph_car_rest'); M.ent('info_target', (0, 0, 354), (0, CAR_ANG[1], 0), targetname='ph_car_rail'); M.ent('info_target', (690, 300, 236), (0, 205, 0), targetname='ph_finale_cam')
    M.ent('logic_relay', (0, 0, 320), targetname='ph_finale', outputs=[('OnTrigger', 'ph_car_beam,LightOn,,1.6,-1'), ('OnTrigger', 'ph_car_light,TurnOn,,1.6,-1')])


def sky():
    """3D skybox at 1/16: a flat pan, buttes on the horizon and the line running out to them."""
    ox, oy, oz = -700, 0, 1500; K = 16.0; A = 700; s = SKYBOX
    M.ent('sky_camera', (ox, oy, oz), scale='16', fogenable='1', fogcolor='236 176 120', fogcolor2='150 170 190', fogdir='1 0 0', fogblend='0', fogstart='3000', fogend='26000', fogmaxdensity='.55', use_angles='0')
    zb = oz - 8
    M.add(box(ox - A, oy - A, zb - 16, ox + A, oy + A, zb, R('sand', .125, 32)), box(ox - A - 16, oy - A - 16, zb - 32, ox + A + 16, oy + A + 16, zb - 16, s), box(ox - A - 16, oy - A - 16, oz + 400, ox + A + 16, oy + A + 16, oz + 416, s))
    M.add(box(ox - A - 16, oy - A, zb - 16, ox - A, oy + A, oz + 400, s), box(ox + A, oy - A, zb - 16, ox + A + 16, oy + A, oz + 400, s), box(ox - A - 16, oy - A - 16, zb - 16, ox + A + 16, oy - A, oz + 400, s), box(ox - A - 16, oy + A, zb - 16, ox + A + 16, oy + A + 16, oz + 400, s))
    rk = R('nature/rockwall009b', .12, 16)
    for a, r, w, h in ((8, 420, 60, 74), (47, 560, 110, 60), (78, 380, 38, 92), (112, 500, 90, 84), (141, 430, 50, 60), (166, 560, 120, 96), (201, 400, 44, 78), (229, 520, 100, 66), (262, 440, 56, 98), (291, 560, 96, 72), (322, 400, 48, 62), (345, 560, 80, 88)):
        x, y = ox + r * math.cos(math.radians(a)), oy + r * math.sin(math.radians(a))
        M.detail(prism(ngon(x, y, w * 1.5, 9, a), zb - 2, zb + h * .4, rk, ngon(x, y, w, 9, a)), prism(ngon(x, y, w * .86, 9, a), zb + h * .4, zb + h, rk, ngon(x, y, w * .74, 9, a)))
    d = (math.cos(math.radians(125)), math.sin(math.radians(125))); q = lambda t: (ox + d[0] * t, oy + d[1] * t, oz + 346 / K)
    for sg in (1, -1):
        M.detail(beam(q(sg * 120), q(sg * 640), 2.5, 2, R('trim_cream')))
        for t in range(150, 640, 60): x, y, _ = q(sg * t); M.detail(cylinder(x, y, 1.6, zb, oz + 346 / K - 2, R('trim_cream'), 6))
    M.ent('env_sun', (0, 0, 800), (0, 215, 0), pitch='-27', rendercolor='255 214 150', overlaycolor='255 170 90', size='22', overlaysize='70', use_angles='0', material='sprites/light_glow02_add_noz', overlaymaterial='sprites/light_glow02_add_noz', HDRColorScale='.6')


SOUND = [('plaza', 0, 0, 0, 520), ('deck', 380, 600, DECK + 40, 520), ('alley', 60, -650, 60, 560), ('alley', -700, -560, 60, 420), ('lodge', -520, 60, 60, 210), ('lodge', -400, 430, 60, 260), ('lodge', -500, 200, FF + 60, 330),
         ('diner', 490, -30, 60, 190), ('kitchen', 540, -380, 60, 200), ('lounge', 490, -30, FF + 60, 260), ('garage', 300, -450, 60, 170), ('garden', -840, 200, 60, 360), ('yard', 840, -200, 60, 360), ('ring', -1350, 200, 60, 900), ('ring', 150, 1050, 60, 700), ('ring', 1350, -100, 60, 900), ('ring', 0, -1050, 20, 1100)]


def sound():
    for n, x, y, z, r in SOUND: M.ent('env_soundscape', (x, y, z), soundscape='perihelion.' + n, radius=str(r))
    loop = lambda w, v, p=100, pos=None: '\t"playlooping"\n\t{\n\t\t"volume" "%s"\n\t\t"pitch" "%d"\n\t\t"wave" "%s"\n\t}\n' % (v, p, w)
    def rnd(waves, v, t, p='95,105'): return '\t"playrandom"\n\t{\n\t\t"time" "%s"\n\t\t"volume" "%s"\n\t\t"pitch" "%s"\n\t\t"position" "random"\n\t\t"soundlevel" "SNDLVL_70dB"\n\t\t"rndwave"\n\t\t{\n%s\t\t}\n\t}\n' % (t, v, p, ''.join(f'\t\t\t"wave" "{w}"\n' for w in waves))
    wind, chime = loop('ambient/wind/wasteland_wind.wav', '.22'), rnd(['ambient/levels/canals/windchime2.wav', 'ambient/levels/canals/windchime4.wav', 'ambient/levels/canals/windchime5.wav'], '.12,.25', '9,22')
    gust = rnd(['ambient/wind/wind_gust_2.wav', 'ambient/wind/wind_gust_8.wav', 'ambient/wind/wind_gust_10.wav'], '.10,.22', '12,28')
    S = dict(plaza=(1, wind + gust + loop('ambient/energy/electric_loop.wav', '.05', 80)), deck=(1, wind + gust + chime), alley=(1, loop('ambient/machines/city_ventpump_loop1.wav', '.16') + loop('ambient/wind/wasteland_wind.wav', '.10')),
             lodge=(2, loop('ambient/machines/air_conditioner_loop_1.wav', '.16') + loop('ambient/music/mirame_radio_thru_wall.wav', '.10')), diner=(2, loop('ambient/machines/60hzhum.wav', '.12') + loop('ambient/music/country_rock_am_radio_loop.wav', '.14')),
             kitchen=(2, loop('ambient/machines/60hzhum.wav', '.22') + loop('ambient/machines/city_ventpump_loop1.wav', '.10')), lounge=(2, loop('ambient/music/piano1.wav', '.12') + loop('ambient/machines/60hzhum.wav', '.08')),
             garage=(3, loop('ambient/machines/power_transformer_loop_1.wav', '.10') + loop('ambient/machines/lab_loop1.wav', '.10')), garden=(1, wind + chime + rnd(['ambient/animal/cricket_chirp_1.wav'], '.10,.2', '5,14')), yard=(1, wind + loop('ambient/machines/transformer_loop.wav', '.08')), ring=(1, loop('ambient/wind/wasteland_wind.wav', '.30') + gust))
    os.makedirs(g.HERE + '/scripts', exist_ok=True)
    with open(g.HERE + '/scripts/soundscapes_dm_perihelion.txt', 'w') as f: f.write('// Written by mapsrc/dress.py; every wave is stock content\n' + ''.join('"perihelion.%s"\n{\n\t"dsp" "%d"\n%s}\n' % (k, d, b) for k, (d, b) in S.items()))


def hints():
    """Horizontal hints at wall and roof height keep the sky above from joining every street to every other."""
    for z in (WALLH + 16,): M.add(box(-RX, -RY, z, RX, RY, z + 8, lambda n: HINT if n[2] < -.7 else SKIP))


def dress():
    paint()
    for f in (landmarks, signs, guideway, facades, lights, finale, sky, sound, hints): f()
    if g.FRAMES: M.ent('func_illusionary', solids=[s for s in g.FRAMES if s.lo[0] < 0], vrad_brush_cast_shadows='0', disableshadows='1'); M.ent('func_illusionary', solids=[s for s in g.FRAMES if s.lo[0] >= 0], vrad_brush_cast_shadows='0', disableshadows='1')
