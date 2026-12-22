#!/usr/bin/env python3
"""propinfo.py PATTERN ... : stock props usable as prop_static, with their bounding boxes."""
import os, re, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import vpk
for p in sys.argv[1:]:
    for f in vpk.ls('models/' + p + '.mdl'):
        d = vpk.read(f)
        if d[:4] != b'IDST': continue
        h = struct.unpack_from('<18f', d, 80)                    # eye, illum, hull min/max, view min/max
        fl = struct.unpack_from('<I', d, 152)[0]
        phy = bool(vpk.ls(f[:-4] + '.phy'))
        lo, hi = h[6:9], h[9:12]
        if hi[0] - lo[0] < .1: lo, hi = h[12:15], h[15:18]
        print(('static ' if fl & 0x10 else '  --   ') + ('solid ' if phy else 'no-phy'), f[7:-4], ' '.join(f'{a:.0f}..{b:.0f}' for a, b in zip(lo, hi)))
