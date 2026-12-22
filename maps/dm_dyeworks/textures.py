#!/usr/bin/env python3
"""Paint every custom Dyeworks texture from scratch -> materials/dyeworks/*.vtf + *.vmt (PNG previews in build/tex)."""
import math, os, random, sys
from PIL import Image, ImageChops, ImageDraw, ImageEnhance, ImageFilter, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__))
OUT, PRE = os.path.join(HERE, 'materials/dyeworks'), os.path.join(HERE, 'build/tex')
os.makedirs(OUT, exist_ok=True); os.makedirs(PRE, exist_ok=True)
sys.path.insert(0, os.path.join(HERE, 'tools')); import vtf as writer

def vtf(img, name, alpha=False, clamp=False):
    img.save(f'{PRE}/{name}.png'); writer.write(img, f'{OUT}/{name}.vtf', alpha, clamp)

def vmt(name, surf, tex=None, shader='LightmappedGeneric', **kw):
    kv = {'$basetexture': 'dyeworks/' + (tex or name), '$surfaceprop': surf, **{k.replace('_', '$', 1): v for k, v in kw.items()}}
    with open(f'{OUT}/{name}.vmt', 'w') as f:
        f.write(f'"{shader}"\n{{\n' + ''.join(f'\t"{k}" "{v}"\n' for k, v in kv.items() if v is not None) + '}\n')

# ---------------------------------------------------------------- tileable noise
def noise(n, cells, seed, ycells=None):
    r = random.Random(seed); yc = ycells or cells
    s = Image.new('L', (cells, yc)); s.putdata([r.randrange(256) for _ in range(cells * yc)])
    t = Image.new('L', (cells * 3, yc * 3))
    for i in range(9): t.paste(s, (i % 3 * cells, i // 3 * yc))
    return t.resize((n * 3, n * 3), Image.BICUBIC).crop((n, n, 2 * n, 2 * n))
def fractal(n, cells, octs, seed):
    im = noise(n, cells, seed)
    for o in range(1, octs): im = Image.blend(im, noise(n, min(n, cells << o), seed + o), 0.36)
    return im
def curve(im, lo, hi):
    return im.point(lambda v: max(0, min(255, int((v - lo) * 255 / (hi - lo)))))
def tint(gray, dark, light):
    ch = [gray.point(lambda v, a=a, b=b: int(a + (b - a) * v / 255)) for a, b in zip(dark, light)]
    return Image.merge('RGB', ch)
def over(a, colour, mask): return Image.composite(Image.new('RGB', a.size, colour), a, mask)
def emboss(h, k=1.0):
    d = ImageChops.subtract(ImageChops.offset(h, 1, 1), h, 1, 128); return d.point(lambda v: max(0, min(255, int(128 + (v - 128) * k))))
def shade(img, rel):
    return ImageChops.overlay(img, Image.merge('RGB', [rel] * 3))

# ---------------------------------------------------------------- materials
N = 512
def plaster(name, dark, light, under, seed):
    g = fractal(N, 4, 5, seed); im = tint(curve(g, 60, 200), dark, light)
    drips = curve(noise(N, 40, seed + 9, 3), 150, 255).point(lambda v: v // 4)
    im = over(im, tuple(int(c * .6) for c in dark), drips)
    chips = curve(fractal(N, 5, 5, seed + 20), 168, 176); im2 = over(im, under, chips)
    edge = ImageChops.subtract(chips.filter(ImageFilter.MaxFilter(3)), chips).point(lambda v: v // 2)
    im2 = over(im2, tuple(int(c * .5) for c in under), edge)
    im2 = shade(im2, emboss(fractal(N, 32, 4, seed + 31), 1.3))
    vtf(im2, name); vmt(name, 'plaster')
plaster('plaster_saffron', (186, 118, 52), (222, 164, 84), (150, 124, 98), 100)
plaster('plaster_indigo', (72, 98, 138), (128, 158, 188), (178, 170, 154), 200)
plaster('plaster_lime', (196, 186, 164), (232, 226, 208), (164, 142, 116), 300)
plaster('plaster_rose', (164, 92, 80), (204, 138, 118), (160, 136, 112), 400)
plaster('plaster_clay', (156, 120, 88), (196, 160, 122), (128, 102, 80), 500)

def blocks(name, rows, cols, base, var, mortar, seed, jit, gap, surf, rough=1.0, offset=.5):
    """Jittered, wrap-around stone courses."""
    r = random.Random(seed); S = 2; n = N * S; col = Image.new('RGB', (n, n), mortar); hm = Image.new('L', (n, n), 0)
    dc, dh = ImageDraw.Draw(col), ImageDraw.Draw(hm); ch, cw = n / rows, n / cols; pt = {}
    def P(i, j, row):
        k = (i % cols, j % rows, row % rows)
        if k not in pt: pt[k] = (r.uniform(-jit, jit) * cw, r.uniform(-jit, jit) * ch)
        return pt[k]
    for row in range(rows):
        for c in range(cols):
            tone = r.uniform(-1, 1); f = [max(0, min(255, int(b + tone * v + r.uniform(-4, 4)))) for b, v in zip(base, var)]; hv = int(190 + 50 * r.random())
            off = (row % 2) * offset * cw; g = gap * S
            q = []
            for (di, dj, sx, sy) in ((0, 0, 1, 1), (1, 0, -1, 1), (1, 1, -1, -1), (0, 1, 1, -1)):
                jx, jy = P(c + di, row + dj, row); q.append(((c + di) * cw + off + jx + sx * g, (row + dj) * ch + jy * .5 + sy * g))
            for ox in (-n, 0, n):
                for oy in (-n, 0, n):
                    p = [(x + ox, y + oy) for x, y in q]
                    if max(a for a, _ in p) < 0 or min(a for a, _ in p) > n or max(b for _, b in p) < 0 or min(b for _, b in p) > n: continue
                    dc.polygon(p, fill=tuple(f)); dh.polygon(p, fill=hv)
    col = col.resize((N, N), Image.LANCZOS); hm = hm.resize((N, N), Image.LANCZOS).filter(ImageFilter.GaussianBlur(1.6))
    col = ImageChops.multiply(col, tint(curve(fractal(N, 8, 5, seed + 3), 20, 200), (170, 166, 160), (255, 255, 255)))
    hm = Image.blend(hm, fractal(N, 32, 4, seed + 5), .18 * rough)
    col = shade(col, emboss(hm, 1.5)); vtf(col, name); vmt(name, surf)
blocks('paving', 6, 5, (152, 138, 118), (20, 19, 17), (84, 74, 62), 610, .1, 2.2, 'concrete')
blocks('ashlar', 4, 3, (170, 146, 112), (18, 17, 15), (112, 92, 70), 620, .03, 1.6, 'concrete')
blocks('rimstone', 4, 2, (176, 168, 150), (14, 14, 13), (120, 110, 96), 630, .03, 1.4, 'concrete')
blocks('brickfloor', 12, 6, (146, 92, 70), (24, 16, 13), (92, 76, 64), 640, .03, 1.3, 'brick')
# packed earth
g = fractal(N, 6, 6, 700); e = tint(curve(g, 50, 210), (120, 96, 70), (170, 142, 106))
vtf(shade(e, emboss(fractal(N, 48, 4, 710), 1.6)), 'earth'); vmt('earth', 'dirt')

def planks(name, dark, light, count, seed, surf='wood', paint=None):
    r = random.Random(seed); w = N // count; im = Image.new('RGB', (N, N)); gap = Image.new('L', (N, N), 0); d = ImageDraw.Draw(gap)
    for i in range(count):
        gr = Image.blend(noise(N, 128, seed + i, 3), noise(N, 40, seed + 50 + i, 2), .5); k = r.uniform(.82, 1.08)
        c = tint(curve(gr, 40, 215), [int(v * k) for v in dark], [min(255, int(v * k)) for v in light])
        im.paste(c.crop((i * w, 0, i * w + w, N)), (i * w, 0)); d.rectangle((i * w, 0, i * w + 2, N), fill=255)
        y = r.randrange(N)
        d.line((i * w, y, i * w + w, y), fill=230, width=2)
        for yy in (y - 9, y + 9): d.ellipse((i * w + w // 2 - 2, yy - 2, i * w + w // 2 + 2, yy + 2), fill=200)
    if paint: im = Image.composite(im, shade(Image.new('RGB', (N, N), paint), emboss(noise(N, 128, seed, 4), .8)), curve(fractal(N, 10, 5, seed + 90), 150, 175))
    im = over(im, tuple(v // 3 for v in dark), gap.filter(ImageFilter.GaussianBlur(.7))); vtf(im, name); vmt(name, surf)
planks('planks', (92, 66, 44), (150, 114, 78), 8, 800)
planks('timber', (58, 40, 28), (104, 76, 52), 4, 820)
planks('paint_teal', (110, 86, 62), (150, 120, 88), 8, 840, paint=(44, 116, 116))
planks('paint_red', (110, 86, 62), (150, 120, 88), 8, 860, paint=(150, 52, 40))

# half-round roof tiles
im = Image.new('RGB', (N, N)); hm = Image.new('L', (N, N)); d, dh = ImageDraw.Draw(im), ImageDraw.Draw(hm); r = random.Random(9); tw, th = 32, 64
for row in range(N // th):
    for c in range(N // tw):
        k = r.uniform(.8, 1.12)
        for x in range(tw):
            s = math.sin(math.pi * (x + .5) / tw); b = .42 + .62 * s
            for y0, y1, z in ((0, th - 8, 1), (th - 8, th, .72)):
                d.line((c * tw + x, row * th + y0, c * tw + x, row * th + y1 - 1), fill=tuple(int(v * b * k * z) for v in (184, 100, 66)))
vtf(ImageChops.multiply(im, tint(curve(fractal(N, 8, 5, 910), 20, 190), (170, 165, 160), (255, 255, 255))), 'rooftile'); vmt('rooftile', 'tile')

# eight-point star glazed tile band
def star(name, bg, a, b, line):
    S = 4; T = 128 * S; t = Image.new('RGB', (T, T), bg); d = ImageDraw.Draw(t); c = T / 2
    def st(cx, cy, r1, r2, k, col, rot=0):
        d.polygon([(cx + (r1 if i % 2 == 0 else r2) * math.cos(math.pi * i / k + rot), cy + (r1 if i % 2 == 0 else r2) * math.sin(math.pi * i / k + rot)) for i in range(2 * k)], fill=col)
    for ox, oy in ((0, 0), (T, 0), (0, T), (T, T)): st(ox, oy, T * .30, T * .21, 8, line); st(ox, oy, T * .27, T * .19, 8, b)
    st(c, c, T * .46, T * .33, 8, line); st(c, c, T * .43, T * .31, 8, a); st(c, c, T * .22, T * .16, 8, line, math.pi / 8); st(c, c, T * .19, T * .14, 8, bg, math.pi / 8)
    d.rectangle((0, 0, T - 1, T - 1), outline=(70, 62, 54), width=5); t = t.resize((128, 128), Image.LANCZOS); im = Image.new('RGB', (256, 256)); r = random.Random(3)
    for i in range(4): im.paste(ImageEnhance.Brightness(t).enhance(r.uniform(.9, 1.08)), (i % 2 * 128, i // 2 * 128))
    im = ImageChops.multiply(im, tint(curve(fractal(256, 8, 4, 77), 20, 170), (190, 186, 178), (255, 255, 255)))
    vtf(im, name); vmt(name, 'tile', _envmap='env_cubemap', _envmaptint='[.10 .10 .10]')
star('tile_warm', (232, 218, 190), (178, 52, 38), (222, 158, 48), (70, 40, 34))
star('tile_cool', (232, 226, 208), (34, 62, 122), (52, 138, 140), (28, 34, 60))

# hanging cloth: one weave, tinted per colour
g = Image.new('L', (N, N)); px = g.load()
fold = [178 + 40 * math.sin(2 * math.pi * x * 4 / N) + 24 * math.sin(2 * math.pi * x * 7 / N + 1.1) for x in range(N)]
for y in range(N):
    for x in range(N): px[x, y] = int(max(0, min(255, fold[(x + int(5 * math.sin(2 * math.pi * y / N))) % N] + (7 if (x // 2 + y // 2) % 2 else -7))))
blot = curve(fractal(N, 5, 4, 1200), 30, 190)
for nm, c in dict(madder=(188, 34, 30), saffron=(236, 160, 24), rose=(214, 84, 110), indigo=(40, 52, 140), woad=(66, 134, 186), weld=(150, 166, 48), raw=(222, 208, 178)).items():
    im = ImageChops.multiply(tint(g, tuple(int(v * .45) for v in c), c), tint(blot, (196, 196, 196), (255, 255, 255)))
    vtf(im, 'cloth_' + nm); vmt('cloth_' + nm, 'cloth')

# liquid dye: calm surface with foam streaks; vmt gives it the reflections
for nm, c in dict(madder=(120, 10, 14), saffron=(198, 118, 6), indigo=(16, 22, 92), woad=(24, 92, 138), weld=(96, 112, 14)).items():
    im = tint(curve(fractal(256, 4, 4, 1300), 30, 220), tuple(int(v * .6) for v in c), c)
    im = over(im, tuple(min(255, int(v * 1.5 + 50)) for v in c), curve(fractal(256, 6, 5, 1350), 172, 200).point(lambda v: v // 2))
    vtf(im, 'dye_' + nm)
    vmt('dye_' + nm, 'slime', _bumpmap='dev/water_normal', _envmap='env_cubemap', _envmaptint='[.09 .09 .10]', _envmapcontrast='.5', _fresnelreflection='.4', Proxies=None)

# splash stains for the paving (overlays)
for nm, c in dict(madder=(120, 16, 18), indigo=(24, 32, 104), saffron=(196, 126, 20)).items():
    r = random.Random(nm); S = 256; a = Image.new('L', (S, S), 0); d = ImageDraw.Draw(a)
    for _ in range(46):
        an, q = r.uniform(0, 6.283), abs(r.gauss(0, .38)); rr = r.uniform(4, 34) * (1.1 - min(1, q)); x, y = S / 2 + math.cos(an) * q * S * .45, S / 2 + math.sin(an) * q * S * .45
        d.ellipse((x - rr, y - rr, x + rr, y + rr), fill=255)
    a = ImageChops.multiply(a.filter(ImageFilter.GaussianBlur(2.5)), curve(fractal(S, 6, 5, 1500), 20, 230))
    ImageDraw.Draw(a).rectangle((0, 0, S - 1, S - 1), outline=0, width=3)
    im = Image.new('RGBA', (S, S), c + (0,)); im.putalpha(a.point(lambda v: int(v * .72))); vtf(im, 'stain_' + nm, True, True)
    vmt('stain_' + nm, 'concrete', _translucent=1, _decal=1)

# painted signs
F = '/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf'
def sign(name, text, bg, fg, w=512, h=128):
    im = Image.new('RGB', (w, h), bg); d = ImageDraw.Draw(im); d.rectangle((6, 6, w - 7, h - 7), outline=fg, width=4); s = 90
    while d.textlength(text, ImageFont.truetype(F, s)) > w - 50: s -= 2
    d.text((w / 2, h / 2 - 2), text, font=ImageFont.truetype(F, s), fill=fg, anchor='mm')
    m = fractal(512, 10, 5, len(text) * 7).crop((0, 0, w, h)); im = over(im, tuple(int(v * .7) for v in bg), curve(m, 165, 190)); vtf(im, name, clamp=True); vmt(name, 'wood')
sign('sign_boiling', 'BOILING HOUSE', (128, 42, 32), (240, 214, 160)); sign('sign_drying', 'DRYING LOFT', (34, 58, 112), (232, 226, 204))
sign('sign_tower', 'COLOUR TOWER', (226, 214, 186), (92, 46, 36)); sign('sign_red', 'RED COURT', (226, 214, 186), (158, 36, 30)); sign('sign_blue', 'BLUE COURT', (226, 214, 186), (34, 54, 122))
# dark window for the unreachable backdrop houses
im = Image.new('RGB', (128, 192), (92, 70, 50)); d = ImageDraw.Draw(im); d.rectangle((10, 10, 117, 181), fill=(26, 28, 34))
for x in (62, ): d.rectangle((x, 10, x + 4, 181), fill=(92, 70, 50))
for y in (64, 122): d.rectangle((10, y, 117, y + 4), fill=(92, 70, 50))
vtf(im.resize((128, 128)), 'farwindow', clamp=True); vmt('farwindow', 'wood')
print(len(os.listdir(OUT)), 'files,', sum(os.path.getsize(os.path.join(OUT, f)) for f in os.listdir(OUT)) // 1024, 'KiB')
# contact sheet
fs = sorted(f for f in os.listdir(PRE) if f != 'sheet.png'); sh = Image.new('RGB', (8 * 170, (len(fs) + 7) // 8 * 170), (40, 40, 40))
for i, f in enumerate(fs):
    t = Image.open(f'{PRE}/{f}').convert('RGBA'); t.thumbnail((164, 164)); sh.paste(t, (i % 8 * 170, i // 8 * 170), t)
sh.save(f'{PRE}/sheet.png')
