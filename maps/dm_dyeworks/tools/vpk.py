#!/usr/bin/env python3
"""Read-only access to the stock CS:S archives.  vpk.py ls REGEX | mdl REGEX | cat PATH"""
import os, re, struct, sys
ROOT = os.path.expanduser('~/.steam/debian-installation/steamapps/common/Counter-Strike Source')
PAKS = ['cstrike/cstrike_pak', 'hl2/hl2_textures', 'hl2/hl2_misc']
class Vpk:
    def __init__(s, base):
        s.base, s.files = base, {}
        with open(base + '_dir.vpk', 'rb') as f:
            _, ver, tl = struct.unpack('<3I', f.read(12)); s.data0 = 12 + tl
            if ver == 2: f.read(16); s.data0 += 16
            d = f.read(tl)
        o = 0
        def z():
            nonlocal o
            e = d.index(b'\0', o); r = d[o:e].decode('latin1'); o = e + 1; return r
        while (ext := z()):
            while (pa := z()):
                while (n := z()):
                    _, pre, ai, eo, el, _ = struct.unpack_from('<IHHIIH', d, o); o += 18
                    s.files[f'{pa}/{n}.{ext}'.lower()] = (d[o:o + pre], ai, eo, el); o += pre
    def read(s, p):
        pre, ai, eo, el = s.files[p]
        if not el: return pre
        with open(s.base + ('_dir.vpk' if ai == 0x7fff else '_%03d.vpk' % ai), 'rb') as f:
            f.seek(s.data0 + eo if ai == 0x7fff else eo); return pre + f.read(el)
V = [Vpk(os.path.join(ROOT, p)) for p in PAKS]
def read(p):
    for v in V:
        if p.lower() in v.files: return v.read(p.lower())
    raise FileNotFoundError(p)
def exists(p): return any(p.lower() in v.files for v in V)
def ls(rx): return sorted({f for v in V for f in v.files if re.search(rx, f)})
def mdl(p):
    d = read(p); return struct.unpack_from('<6f', d, 104), bool(struct.unpack_from('<I', d, 152)[0] & 16)
if __name__ == '__main__':
    c, a = sys.argv[1:3]
    if c == 'ls': print('\n'.join(ls(a)))
    elif c == 'cat': sys.stdout.buffer.write(read(a))
    else:
        for f in ls(a):
            if f.endswith('.mdl') and not re.search(r'gib|chunk|damage|_p\d|shard', f):
                b, st = mdl(f); print('STATIC ' if st else 'dynamic', f[7:-4], [round(v) for v in b])
