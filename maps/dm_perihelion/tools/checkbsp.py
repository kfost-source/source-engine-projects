#!/usr/bin/env python3
"""checkbsp.py MAP.bsp   refuse a map whose props carry baked light files without any mesh in them.
vrad writes such files for some stock models, and the 64-bit client can crash when it draws the prop. Give those props disablevertexlighting."""
import io, struct, sys, zipfile
b = open(sys.argv[1], 'rb').read(); lump = lambda i: struct.unpack('<ii', b[8 + i * 16:16 + i * 16])
o, l = lump(40); z = zipfile.ZipFile(io.BytesIO(b[o:o + l])); empty = {int(''.join(c for c in n if c.isdigit())) for n in z.namelist() if n.endswith('.vhv') and struct.unpack('<I', z.read(n)[20:24])[0] == 0}
o, l = lump(35); bad = set()
for i in range(struct.unpack('<i', b[o:o + 4])[0]):
    gid, _, ver, p, ln = struct.unpack('<iHHii', b[o + 4 + i * 16:o + 20 + i * 16])
    if gid != 0x73707270: continue
    end = p + ln; nd = struct.unpack('<i', b[p:p + 4])[0]; names = [b[p + 4 + k * 128:p + 132 + k * 128].split(b'\0')[0].decode() for k in range(nd)]; p += 4 + nd * 128
    p += 4 + struct.unpack('<i', b[p:p + 4])[0] * 2; ns = struct.unpack('<i', b[p:p + 4])[0]; p += 4; size = (end - p) // max(ns, 1)
    assert ns == 0 or (ver, size) == (10, 72), f'unknown static prop format {ver}/{size}'
    for k in empty:
        q = p + k * size
        if not struct.unpack('<I', b[q + 64:q + 68])[0] & 0x40: bad.add(names[struct.unpack('<H', b[q + 24:q + 26])[0]])      # 0x40: baked light switched off, file unused
if bad: sys.exit('props with empty light files, these can crash the game: ' + ', '.join(sorted(bad)))
print('prop light files ok')
