#!/usr/bin/env python3
"""pack.py MAP.vmf LIST.txt : bspzip file list of all authored content the map uses. Fails if a file is missing."""
import glob, os, re, subprocess, sys
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); W = os.environ.get('WORK') or os.path.abspath(R + '/../../..')
win = lambda p: 'P:' + os.path.abspath(p)[len(W):].replace('/', '\\')
used = {m.lower() for m in re.findall(r'"material" "([^"]+)"', open(sys.argv[1]).read())} | {'skybox/perihelion' + f for f in 'rt lf bk ft up dn'.split()}
out, bad = [], []
def add(inner, f): out.extend([inner, win(f)]) if os.path.exists(f) else bad.append(inner)
for m in sorted(m for m in used if 'perihelion' in m):
    add(f'materials/{m}.vmt', f'{R}/materials/{m}.vmt')
    t = re.search(r'"\$basetexture" "([^"]+)"', open(f'{R}/materials/{m}.vmt').read()) if os.path.exists(f'{R}/materials/{m}.vmt') else None
    if t: add(f'materials/{t[1]}.vtf', f'{R}/materials/{t[1]}.vtf')
add('scripts/soundscapes_dm_perihelion.txt', R + '/mapsrc/scripts/soundscapes_dm_perihelion.txt')
add('scripts/vscripts/ph_local.nut', R + '/build/map/ph_local.nut')
for f in glob.glob(R + '/materials/overviews/dm_perihelion*'): add('materials/overviews/' + os.path.basename(f), f)
for f in glob.glob(R + '/mapsrc/overviews/dm_perihelion.txt'): add('resource/overviews/dm_perihelion.txt', f)
if bad: sys.exit('missing content: ' + ' '.join(bad))
open(sys.argv[2], 'w').write('\r\n'.join(out) + '\r\n'); print(len(out) // 2, 'files to pack')
