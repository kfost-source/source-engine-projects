#!/usr/bin/env python3
"""Every custom material of dm_perihelion, painted from code (Pillow only). Writes materials/perihelion/."""
import math, os, random, sys
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H + '/../tools')
import vtf
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont, ImageEnhance
O = H + '/../materials/perihelion'; os.makedirs(O, exist_ok=True); SHEET = []
F = '/usr/share/fonts/truetype/'
def hx(c): return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))
C = {k: hx(v) for k, v in dict(teal='38b0a8', mint='bfe6d4', cream='f6ead0', coral='ee6f55', pink='f6b8b0', mustard='e9b13b', orange='f08a3c', plum='7a5a86', sand='dcb888', rust='b9623a', sky='8fd0e0',
     aqua='4cc3d6', navy='23395b', white='fbf6ea', brown='7a4f35', chrome='c9d2d8', dark='3a3540', red='d8402f', green='7fae6a').items()}
random.seed(7)
def cloud(n, cells, seed=0):                                        # tileable smooth noise, 0..255
    r = random.Random(seed * 977 + cells); s = Image.new('L', (cells, cells)); s.putdata([r.randrange(256) for _ in range(cells * cells)])
    t = Image.new('L', (cells * 3, cells * 3)); [t.paste(s, (x * cells, y * cells)) for x in range(3) for y in range(3)]
    return t.resize((n * 3, n * 3), Image.BICUBIC).crop((n, n, 2 * n, 2 * n))
def grain(n, amt): return Image.effect_noise((n, n), amt)
def shade(im, noise, k):                                            # multiply by 1 +- k around the noise mean
    lut = [max(0, min(255, int(128 + (i - 128) * k))) for i in range(256)]; g = noise.point(lut)
    return ImageChops.overlay(im, Image.merge('RGB', (g, g, g)))
def base(c, n=512, big=.35, mid=.25, fine=.5, seed=1):
    im = Image.new('RGB', (n, n), C[c] if isinstance(c, str) else c)
    return shade(shade(shade(im, cloud(n, 4, seed), big * .42), cloud(n, 24, seed + 1), mid * .5), grain(n, 26), fine)
def fade(im, seed, c='cream', cells=9, lo=165, amt=.55):            # sun-bleached patches
    m = cloud(im.width, cells, seed).point([0 if i < lo else int(min(255, (i - lo) * 4) * amt) for i in range(256)])
    return Image.composite(Image.new('RGB', im.size, C[c]), im, m)
def dirt(im, seed, c='brown', amt=.35, cells=7):
    m = ImageChops.multiply(cloud(im.width, cells, seed), cloud(im.width, cells * 5, seed + 3)).point([int(i * amt) for i in range(256)])
    return Image.composite(Image.new('RGB', im.size, C[c]), im, m)
def font(sz, bold=True, face=None):
    for p in ([face] if face else []) + [F + 'dejavu/DejaVuSans-Bold.ttf', F + 'liberation/LiberationSans-Bold.ttf']:
        if p and os.path.exists(p): return ImageFont.truetype(p, sz)
    return ImageFont.load_default(sz)
def save(name, im, surf='concrete', shader='LightmappedGeneric', alpha=False, **kv):
    vtf.write(f'{O}/{name}.vtf', im, alpha); SHEET.append((name, im.convert('RGB')))
    x = ''.join(f'\t"${k}" "{v}"\n' for k, v in kv.items())
    open(f'{O}/{name}.vmt', 'w').write(f'"{shader}"\n{{\n\t"$basetexture" "perihelion/{name}"\n\t"$surfaceprop" "{surf}"\n{x}}}\n')
SHINY = dict(envmap='env_cubemap')
def shiny(t): return dict(envmap='env_cubemap', envmaptint=f'[{t} {t} {t}]', envmapcontrast='.4', envmapsaturation='.8')
def star(d, x, y, r, c, pts=8, k=.28, w=0, rot=0):
    p = [(x + (r if i % 2 == 0 else r * k) * math.sin(math.pi * i / pts + rot), y - (r if i % 2 == 0 else r * k) * math.cos(math.pi * i / pts + rot)) for i in range(pts * 2)]; d.polygon(p, fill=c)
def wrap(n, fn, *xy):                                               # draw a motif so it tiles
    for dx in (-n, 0, n):
        for dy in (-n, 0, n): fn(xy[0] + dx, xy[1] + dy, *xy[2:])

# ---- painted walls
for n, c, s in (('stucco_teal', 'teal', 11), ('stucco_cream', 'cream', 12), ('stucco_coral', 'coral', 13), ('stucco_pink', 'pink', 14), ('stucco_mustard', 'mustard', 15), ('stucco_mint', 'mint', 16), ('stucco_plum', 'plum', 17), ('stucco_sand', 'sand', 18), ('stucco_orange', 'orange', 19)):
    save(n, dirt(fade(base(c, seed=s), s + 40, lo=185, amt=.25), s + 60, amt=.12), 'plaster')
def blockwall(c, s, w=128, h=64):
    im = dirt(fade(base(c, seed=s), s + 1, lo=185, amt=.22), s + 2, amt=.14); d = ImageDraw.Draw(im, 'RGBA')
    for r in range(512 // h):
        d.line((0, r * h, 512, r * h), fill=(40, 25, 25, 90), width=3); d.line((0, r * h + 3, 512, r * h + 3), fill=(255, 250, 235, 60), width=2)
        for k in range(512 // w + 1): x = k * w + (w // 2 if r % 2 else 0); d.line((x, r * h, x, r * h + h), fill=(40, 25, 25, 80), width=3)
    return im
save('block_adobe', blockwall('sand', 21), 'brick'); save('block_plum', blockwall('plum', 22), 'brick'); save('block_rose', blockwall('pink', 23), 'brick')
# ---- wallpapers and interior
im = base('mint', big=.15, mid=.1, fine=.25, seed=31); d = ImageDraw.Draw(im)
for i, (x, y) in enumerate([(64 + 128 * a + (64 if b % 2 else 0), 64 + 128 * b) for b in range(4) for a in range(4)]):
    wrap(512, lambda x, y, c=('teal', 'orange', 'mustard')[i % 3]: (star(d, x, y, 40, C[c], 8, .16), d.ellipse((x - 6, y - 6, x + 6, y + 6), fill=C['cream'])), x, y)
save('wall_starburst', im, 'plaster')
im = base('cream', big=.12, mid=.1, fine=.25, seed=33); d = ImageDraw.Draw(im)
for b in range(4):
    for a in range(4):
        x, y = 64 + 128 * a + (64 if b % 2 else 0), 64 + 128 * b
        wrap(512, lambda x, y, c=('coral', 'aqua', 'mustard')[(a + b) % 3]: (d.ellipse((x - 44, y - 20, x + 44, y + 20), outline=C[c], width=5), d.ellipse((x - 14, y - 14, x + 14, y + 14), fill=C[c]), d.ellipse((x + 30, y - 22, x + 44, y - 8), fill=C['navy'])), x, y)
save('wall_orbits', im, 'plaster')
im = base('orange', big=.2, seed=35, fine=.9); d = ImageDraw.Draw(im)
for b in range(4):
    for a in range(4):
        x, y = 128 * a + 64, 128 * b + 64
        for r, c in ((60, 'rust'), (46, 'mustard'), (32, 'brown'), (16, 'orange')): d.rounded_rectangle((x - r, y - r, x + r, y + r), r * .7, fill=C[c])
save('carpet_orbit', shade(im, grain(512, 60), .8), 'carpet')
im = base('teal', big=.2, seed=37, fine=.9); d = ImageDraw.Draw(im)
for b in range(8):
    for a in range(8): x, y = 64 * a + 32, 64 * b + 32; star(d, x, y, 24, C['navy' if (a + b) % 2 else 'mint'], 4, .3)
save('carpet_teal', shade(im, grain(512, 60), .8), 'carpet')
def terrazzo(c, chips, s, n=512, grid=0):
    im = base(c, n, .15, .1, .3, s); d = ImageDraw.Draw(im); r = random.Random(s)
    for _ in range(900):
        x, y, a, k = r.randrange(n), r.randrange(n), r.random() * 6.28, r.uniform(3, 9); col = C[r.choice(chips)]
        wrap(n, lambda x, y: d.polygon([(x + k * math.cos(a + t) * u, y + k * math.sin(a + t) * u) for t, u in ((0, 1), (1.4, .7), (2.9, 1.1), (4.4, .6))], fill=col), x, y)
    if grid:
        for k in range(0, n, grid): d.line((k, 0, k, n), fill=C['mustard'], width=4); d.line((0, k, n, k), fill=C['mustard'], width=4)
    return im
save('terrazzo_lobby', terrazzo('cream', ['teal', 'coral', 'mustard', 'dark'], 41, grid=256), 'tile', **shiny(.12))
save('terrazzo_deck', dirt(terrazzo('white', ['sky', 'sand', 'pink'], 42, grid=0), 43, 'sand', .5), 'concrete')
def tiles(n, k, cols, gap, grout, s, pick):
    im = Image.new('RGB', (n, n), C[grout]); d = ImageDraw.Draw(im); w = n // k; r = random.Random(s)
    for a in range(k):
        for b in range(k):
            c = C[cols[pick(a, b, r)]]; j = r.uniform(.93, 1.05); d.rectangle((a * w + gap, b * w + gap, a * w + w - gap - 1, b * w + w - gap - 1), fill=tuple(min(255, int(v * j)) for v in c))
            d.line((a * w + gap, b * w + gap, a * w + w - gap - 1, b * w + gap), fill=tuple(min(255, int(v * 1.12)) for v in c), width=2)
    return dirt(shade(im, cloud(n, 5, s), .3), s + 1, amt=.2)
save('checker_diner', tiles(512, 8, ['white', 'red'], 1, 'cream', 51, lambda a, b, r: (a + b) % 2), 'tile', **shiny(.18))
save('checker_kitchen', tiles(512, 8, ['white', 'aqua'], 1, 'cream', 52, lambda a, b, r: (a + b) % 2), 'tile', **shiny(.15))
save('tile_laundry', tiles(512, 16, ['sky', 'white'], 2, 'cream', 53, lambda a, b, r: int(b % 8 in (0, 1) and a % 2)), 'tile', **shiny(.1))
save('tile_pink', tiles(512, 16, ['pink', 'coral'], 2, 'white', 54, lambda a, b, r: int(b == 15)), 'tile', **shiny(.15))
save('tile_pool', tiles(512, 16, ['aqua', 'sky', 'teal'], 2, 'white', 55, lambda a, b, r: r.choice((0, 0, 0, 1, 1, 2))), 'tile', **shiny(.1))
im = tiles(512, 16, ['aqua', 'white', 'navy'], 2, 'white', 56, lambda a, b, r: 1 if (b + int(2 * math.sin(a * math.pi / 4))) % 8 in (3, 4) else 0); save('tile_pool_wave', im, 'tile', **shiny(.1))
im = base('white', big=.1, mid=.08, fine=.35, seed=61); d = ImageDraw.Draw(im, 'RGBA')
for k in range(0, 512, 128): d.line((k, 0, k, 512), fill=(90, 80, 70, 120), width=4); d.line((0, k, 512, k), fill=(90, 80, 70, 120), width=4)
for _ in range(700): x, y = random.randrange(512), random.randrange(512); d.ellipse((x, y, x + 3, y + 3), fill=(120, 110, 100, 120))
save('ceiling_panel', im, 'ceiling_tile')
im = base('brown', big=.25, mid=.2, fine=.4, seed=63); d = ImageDraw.Draw(im, 'RGBA')
for k in range(0, 512, 64):
    for q in range(26): x = k + random.randrange(64); y = random.randrange(512); d.line((x, y, x + random.randrange(-3, 4), y + random.randrange(60, 260)), fill=(60, 30, 15, 60), width=2)
    d.line((k, 0, k, 512), fill=(35, 18, 10, 220), width=5); d.line((k + 4, 0, k + 4, 512), fill=(220, 170, 120, 70), width=2)
save('panel_walnut', im, 'wood_panel')
# ---- ground
im = dirt(base('sand', big=.45, mid=.4, fine=.8, seed=71), 72, 'rust', .35, 5); im = shade(im, grain(512, 50), .5); save('sand', im, 'sand')
im = base((122, 111, 112), big=.12, mid=.2, fine=1.1, seed=73); im = shade(fade(im, 74, 'sand', 9, 200, .14), grain(512, 60), .55); save('asphalt', im, 'concrete')
im = base('cream', 1024, .3, .25, .5, 75); d = ImageDraw.Draw(im)
for a in range(2):
    for b in range(2):
        x, y = 256 + 512 * a, 256 + 512 * b
        for r, c in ((250, 'sand'), (222, 'cream'), (150, 'orange' if (a + b) % 2 else 'teal'), (128, 'cream')): d.ellipse((x - r, y - r, x + r, y + r), fill=C[c])
        star(d, x, y, 120, C['coral' if (a + b) % 2 else 'mustard'], 12, .45); d.ellipse((x - 30, y - 30, x + 30, y + 30), fill=C['cream'])
        star(d, 512 * a, 512 * b, 60, C['rust'], 4, .3); 
for k in range(0, 1025, 256): d.line((k, 0, k, 1024), fill=(150, 125, 100), width=5); d.line((0, k, 1024, k), fill=(150, 125, 100), width=5)
im = dirt(fade(shade(im, grain(1024, 40), .6), 76, 'sand', 9, 140, .7), 77, 'brown', .3); save('plaza_sunburst', im, 'concrete')
im = base('sand', big=.3, mid=.3, fine=.6, seed=78); d = ImageDraw.Draw(im, 'RGBA')
for k in range(0, 512, 128): d.line((k, 0, k, 512), fill=(110, 80, 60, 150), width=5); d.line((0, k, 512, k), fill=(110, 80, 60, 150), width=5)
save('paver_sand', im, 'concrete')
im = base((176, 160, 150), big=.35, mid=.3, fine=.7, seed=79); d = ImageDraw.Draw(im, 'RGBA')
d.line((0, 0, 512, 0), fill=(80, 70, 70, 160), width=6); d.line((0, 0, 0, 512), fill=(80, 70, 70, 160), width=6); save('concrete_warm', dirt(im, 80, 'brown', .14), 'concrete')
im = base((150, 146, 150), big=.35, mid=.35, fine=.7, seed=81); im = dirt(im, 82, 'dark', .45, 4); save('garage_floor', im, 'concrete', **shiny(.05))
# ---- metal, vinyl, cloth
def corr(c, s, k=32):
    im = base(c, big=.25, mid=.2, fine=.3, seed=s); g = Image.new('L', (512, 512)); d = ImageDraw.Draw(g)
    for x in range(512): d.line((x, 0, x, 512), fill=int(128 + 70 * math.sin(2 * math.pi * x / k)))
    return dirt(shade(im, g, .8), s + 1, 'rust', .5, 5)
save('corr_mustard', corr('mustard', 91), 'metal'); save('corr_coral', corr('coral', 92), 'metal'); save('corr_teal', corr('teal', 93), 'metal'); save('shutter', corr('cream', 94, 64).rotate(90), 'metal')
im = Image.new('RGB', (512, 512), C['chrome']); im = shade(im, grain(512, 60).resize((512, 8)).resize((512, 512)), .4); d = ImageDraw.Draw(im, 'RGBA')
for y in range(0, 512, 128): d.rectangle((0, y, 512, y + 10), fill=(120, 130, 140, 160)); d.rectangle((0, y + 10, 512, y + 16), fill=(255, 255, 255, 170))
save('chrome_band', im, 'metal', **shiny(.55)); save('chrome', shade(Image.new('RGB', (256, 256), C['chrome']), cloud(256, 4, 96), .25), 'metal', **shiny(.6))
for n, c in (('vinyl_red', 'red'), ('vinyl_teal', 'teal')):
    im = base(c, big=.15, mid=.1, fine=.25, seed=97); g = Image.new('L', (512, 512)); d = ImageDraw.Draw(g)
    for x in range(512): d.line((x, 0, x, 512), fill=int(170 * abs(math.sin(math.pi * x / 64)) ** .5 + 20))
    save(n, shade(im, g, .7), 'cloth', **shiny(.08))
for n, a, b in (('awning_teal', 'teal', 'white'), ('awning_red', 'red', 'white'), ('awning_orange', 'orange', 'cream')):
    im = Image.new('RGB', (512, 512), C[b]); d = ImageDraw.Draw(im); [d.rectangle((k, 0, k + 63, 512), fill=C[a]) for k in range(0, 512, 128)]
    save(n, dirt(fade(shade(im, grain(512, 40), .5), 98, 'sand', 6, 150, .4), 99, amt=.2), 'cloth')
save('trim_cream', base('white', 256, .2, .15, .3, 100), 'plaster'); save('trim_dark', base('dark', 256, .2, .15, .3, 101), 'metal'); save('trim_orange', base('orange', 256, .2, .15, .3, 102), 'metal'); save('trim_teal', base('teal', 256, .2, .15, .3, 103), 'metal')
im = Image.new('RGB', (512, 512), C['mustard']); d = ImageDraw.Draw(im); [d.polygon([(k, 0), (k + 64, 0), (k - 448, 512), (k - 512, 512)], fill=C['dark']) for k in range(0, 1200, 128)]
save('hazard', dirt(fade(im, 104, amt=.4), 105, amt=.4), 'metal')
im = Image.new('RGBA', (256, 256), (0, 0, 0, 0)); d = ImageDraw.Draw(im); cc = C['cream'] + (255,); d.rectangle((0, 0, 255, 255), fill=cc)
for x, y in ((0, 0), (256, 0), (0, 256), (256, 256)): d.ellipse((x - 100, y - 100, x + 100, y + 100), fill=(0, 0, 0, 0))
d.ellipse((92, 92, 164, 164), fill=(0, 0, 0, 0)); a = im.getchannel('A'); im = shade(im.convert('RGB'), grain(256, 40), .5); im.putalpha(a); save('breeze', im, 'concrete', alpha=True, alphatest='1', nocull='1')
im = Image.new('RGBA', (256, 256), (70, 66, 72, 0)); d = ImageDraw.Draw(im)
for k in range(-256, 512, 32): d.line((k, 0, k + 256, 256), fill=(150, 150, 150, 255), width=4); d.line((k + 256, 0, k, 256), fill=(130, 130, 134, 255), width=4)
save('chainlink', im, 'chainlink', alpha=True, alphatest='1', nocull='1')
im = Image.new('RGBA', (256, 256), (170, 215, 220, 60)); d = ImageDraw.Draw(im); d.polygon([(40, 0), (90, 0), (0, 130), (0, 60)], fill=(255, 255, 255, 80)); d.polygon([(200, 256), (256, 180), (256, 230), (235, 256)], fill=(255, 255, 255, 60)); save('glass', im, 'glass', alpha=True, translucent='1', **shiny(.35))
# ---- monorail livery, 512 px = 128 units tall
im = base('white', big=.15, mid=.12, fine=.3, seed=111); d = ImageDraw.Draw(im)
for y, h, c in ((250, 46, 'orange'), (302, 26, 'teal'), (334, 12, 'mustard')): d.rectangle((0, y, 512, y + h), fill=C[c])
for x in (0, 256): d.line((x, 0, x, 512), fill=(170, 160, 150), width=3)
save('rail_body', dirt(fade(im, 112, 'sand', 7, 165, .4), 113, amt=.35), 'metal', **shiny(.1)); save('rail_roof', dirt(base('teal', big=.2, seed=114, fine=.3), 115, amt=.3), 'metal', **shiny(.1))
im = base('orange', big=.2, seed=116, fine=.6); d = ImageDraw.Draw(im); [d.rectangle((0, y, 512, y + 6), fill=C['rust']) for y in range(0, 512, 32)]; save('rail_floor', im, 'metalgrate')
save('rail_inside', dirt(base('cream', big=.15, seed=117, fine=.3), 118, amt=.2), 'metal')
# ---- signs (self-lit)
def sign(name, w, h, bg, lines, stars=(), border=None, glow=True, light=1.0):
    im = Image.new('RGB', (w, h), C[bg]); d = ImageDraw.Draw(im)
    if border: d.rounded_rectangle((10, 10, w - 11, h - 11), 28, outline=C[border], width=9)
    for x, y, r, c in stars: star(d, x * w, y * h, r, C[c], 8, .2)
    for t, x, y, sz, c in lines:
        f = font(sz)
        while d.textlength(t, font=f) > w * .9: sz -= 2; f = font(sz)
        d.text((x * w + 4, y * h + 5), t, font=f, fill=tuple(v // 3 for v in C[bg]), anchor='mm'); d.text((x * w, y * h), t, font=f, fill=C[c], anchor='mm')
    if glow:
        im = im.convert('RGBA'); m = Image.new('L', (w, h), 60); q = ImageDraw.Draw(m)
        for t, x, y, sz, c in lines:
            f = font(sz)
            while q.textlength(t, font=f) > w * .9: sz -= 2; f = font(sz)
            q.text((x * w, y * h), t, font=f, fill=255, anchor='mm')
        for x, y, r, c in stars: star(q, x * w, y * h, r, 255, 8, .2)
        im.putalpha(m); save(name, im, 'metal', alpha=True, selfillum='1')
    else: save(name, im, 'metal')
sign('sign_lodge', 1024, 256, 'teal', [('PERIHELION', .54, .36, 118, 'cream'), ('MOTOR LODGE', .54, .76, 66, 'mustard')], [(.08, .5, 90, 'orange')], 'cream')
sign('sign_diner', 1024, 256, 'red', [('APOGEE DINER', .5, .42, 118, 'cream'), ('OPEN TILL THE SUN GOES OUT', .5, .8, 44, 'mustard')], [(.05, .2, 40, 'mustard'), (.95, .2, 40, 'mustard')], 'cream')
sign('sign_garage', 1024, 128, 'navy', [('COMET SERVICE', .5, .52, 88, 'mustard')], [(.07, .5, 50, 'coral'), (.93, .5, 50, 'coral')])
sign('sign_vacancy', 256, 256, 'plum', [('NO', .5, .3, 84, 'coral'), ('VACANCY', .5, .68, 56, 'mint')], border='cream'); sign('sign_ice', 256, 256, 'sky', [('ICE', .5, .5, 110, 'white')], border='navy')
sign('sign_laundry', 512, 128, 'navy', [('LAUNDRY', .5, .52, 80, 'sky')]); sign('sign_office', 512, 128, 'coral', [('RECEPTION', .5, .52, 74, 'cream')]); sign('sign_pool', 512, 128, 'aqua', [('POOL CLOSED', .5, .52, 68, 'white')], glow=False)
sign('sign_line', 1024, 128, 'navy', [('SOLAR LINE', .5, .52, 92, 'mustard')], [(.1, .5, 48, 'orange'), (.9, .5, 48, 'orange')]); sign('sign_stop', 512, 256, 'mustard', [('PERIHELION', .5, .36, 70, 'navy'), ('CHANGE HERE FOR', .5, .66, 34, 'navy'), ('EVERYWHERE ELSE', .5, .82, 34, 'navy')], glow=False)
sign('sign_menu', 512, 512, 'dark', [('TODAY', .5, .12, 60, 'mustard'), ('METEOR MELT  1.25', .5, .32, 40, 'cream'), ('RING OF ONIONS  .60', .5, .46, 40, 'cream'), ('DARK MATTER PIE  .75', .5, .60, 40, 'cream'), ('COFFEE  BOTTOMLESS', .5, .74, 40, 'cream'), ('NO CREDIT, NO COMETS', .5, .9, 34, 'coral')])
for l, bg in (('A', 'teal'), ('B', 'mustard'), ('C', 'coral')): sign('zone_' + l.lower(), 256, 256, bg, [(l, .5, .5, 200, 'white')], border='white')
for i in range(1, 7): sign(f'door_{i}', 256, 512, ('coral', 'mustard', 'orange', 'pink', 'coral', 'mustard')[i - 1], [(str(10 + i), .5, .22, 72, 'cream')], [(.5, .5, 60, 'cream')], 'cream', glow=False)
sign('gate', 1024, 512, 'mustard', [('ROAD CLOSED', .5, .4, 120, 'navy'), ('LINE UNDER REPAIR SINCE 1974', .5, .66, 52, 'navy')], border='navy', glow=False)
sign('poster_moon', 256, 512, 'navy', [('VISIT', .5, .1, 50, 'cream'), ('THE MOON', .5, .2, 50, 'mustard'), ('BRING A COAT', .5, .92, 32, 'cream')], [(.5, .55, 110, 'mustard')], 'mustard', glow=False)
sign('poster_sun', 256, 512, 'coral', [('SUN', .5, .1, 64, 'cream'), ('NEARER EVERY DAY', .5, .92, 28, 'cream')], [(.5, .5, 120, 'mustard')], 'cream', glow=False)
open(f'{O}/light_warm.vmt', 'w').write('"UnlitGeneric"\n{\n\t"$basetexture" "perihelion/light_warm"\n}\n'); vtf.write(f'{O}/light_warm.vtf', Image.new('RGB', (16, 16), (255, 240, 205))); vtf.write(f'{O}/light_cool.vtf', Image.new('RGB', (16, 16), (225, 246, 255))); open(f'{O}/light_cool.vmt', 'w').write('"UnlitGeneric"\n{\n\t"$basetexture" "perihelion/light_cool"\n}\n')
for n, c in (('neon_pink', (255, 90, 150)), ('neon_aqua', (90, 255, 240)), ('neon_gold', (255, 200, 80))): vtf.write(f'{O}/{n}.vtf', Image.new('RGB', (16, 16), c)); open(f'{O}/{n}.vmt', 'w').write(f'"UnlitGeneric"\n{{\n\t"$basetexture" "perihelion/{n}"\n}}\n')
# ---- fitted object faces (one texture per box face)
def frame(im, c, w, dk=.7):
    d = ImageDraw.Draw(im); n = im.width; col = C[c]
    for i in range(w): k = 1 - (i / w) * (1 - dk) * .5; d.rectangle((i, i, n - 1 - i, n - 1 - i), outline=tuple(int(v * k) for v in col))
    for q in ((0, 0), (n - w, 0), (0, n - w), (n - w, n - w)): d.ellipse((q[0] + w // 2 - 6, q[1] + w // 2 - 6, q[0] + w // 2 + 6, q[1] + w // 2 + 6), fill=C['chrome'])
    return im
for n, a, b, t in (('crate', 'sand', 'rust', 'SOLAR LINE'), ('crate_teal', 'mint', 'teal', 'COMET PARTS'), ('crate_red', 'cream', 'red', 'APOGEE FOODS')):
    im = base(a, big=.3, mid=.25, fine=.4, seed=len(n) * 7); d = ImageDraw.Draw(im)
    for y in range(0, 512, 86): d.rectangle((0, y, 512, y + 5), fill=tuple(v // 2 for v in C[a]))
    star(d, 256, 210, 96, C[b], 8, .3); d.ellipse((230, 184, 282, 236), fill=C[a]); f = font(50); d.text((256, 380), t, font=f, fill=C[b], anchor='mm')
    save(n, dirt(fade(frame(im, b, 46), 130, amt=.4), 131, amt=.35), 'wood')
im = base('white', big=.1, mid=.08, fine=.2, seed=133); d = ImageDraw.Draw(im); d.rectangle((0, 0, 511, 110), fill=C['sky']); d.rectangle((0, 0, 511, 511), outline=C['chrome'], width=10)
for x in (330, 390, 450): d.ellipse((x - 20, 35, x + 20, 75), fill=C['navy'])
d.ellipse((106, 150, 406, 450), fill=C['chrome']); d.ellipse((136, 180, 376, 420), fill=C['navy']); d.arc((150, 194, 362, 406), 200, 260, fill=C['sky'], width=14); save('washer', dirt(im, 134, amt=.2), 'metal')
def drawers(c, k, n, s, surf='wood', b='brown'):
    im = base(c, big=.2, mid=.2, fine=.35, seed=s); d = ImageDraw.Draw(im); h = 512 // n
    for r in range(n):
        for q in range(k):
            w = 512 // k; d.rounded_rectangle((q * w + 14, r * h + 12, q * w + w - 14, r * h + h - 12), 10, outline=C[b], width=8); d.rounded_rectangle((q * w + w // 2 - 34, r * h + h // 2 - 8, q * w + w // 2 + 34, r * h + h // 2 + 8), 8, fill=C['chrome'])
    return im
save('drawers', drawers('orange', 2, 3, 135), 'wood'); save('toolchest', dirt(drawers('red', 1, 5, 136, b='dark'), 137, amt=.3), 'metal'); save('cabinet', drawers('mint', 2, 1, 138, b='teal'), 'metal')
im = base('dark', 256, .2, .2, .5, 139); d = ImageDraw.Draw(im); [d.ellipse((x - 26, y - 26, x + 26, y + 26), fill=C['orange']) for x in (64, 192) for y in (64, 192)]; save('speaker', im, 'metal')
if len(sys.argv) > 1:
    K, S = 12, 124; s = Image.new('RGB', (K * S, (len(SHEET) + K - 1) // K * (S + 12)), (20, 20, 20)); d = ImageDraw.Draw(s)
    for i, (n, im) in enumerate(SHEET): x, y = i % K * S, i // K * (S + 12); im.thumbnail((S - 4, S - 4)); s.paste(im, (x, y)); d.text((x, y + S - 3), n, fill=(255, 255, 255))
    s.save(sys.argv[1], quality=85)
print(len(SHEET), 'materials')
