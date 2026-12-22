#!/usr/bin/env python3
"""Write configs/perihelion.cfg from the CreateConVar calls, so names, defaults and descriptions always match the plugin.
make_cfg.py --table prints the same list as a Markdown table for the README."""
import glob, os, re, sys
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); L = []
for f in [R + '/scripting/perihelion.sp'] + sorted(glob.glob(R + '/scripting/perihelion/*.sp')):
    for l in open(f):
        for m in re.finditer(r'CreateConVar\("(ph_\w+)", "([^"]*)", "((?:[^"\\]|\\.)*)"([^;]*);', l):
            if 'DONTRECORD' not in m[4]: L.append((os.path.basename(f)[:-3], m[1], m[2], m[3]))
if '--table' in sys.argv: print('| Cvar | Default | Meaning |\n|---|---|---|'); [print(f'| `{n}` | {d} | {t} |'.replace('|t', '| t')) for _, n, d, t in L]
else:
    out = ['// Settings for the perihelion plugin. Run once when the server starts; changes made later stay until it stops.', '// Written by tools/make_cfg.py from the plugin source.']; last = ''
    for f, n, d, t in L:
        if f != last: out.append('\n// ---- ' + f); last = f
        out += [f'// {t}', f'{n} "{d}"']
    open(R + '/configs/perihelion.cfg', 'w').write('\n'.join(out) + '\n'); print(len(L), 'cvars')
