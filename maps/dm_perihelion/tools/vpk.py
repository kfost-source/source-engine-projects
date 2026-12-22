#!/usr/bin/env python3
"""Read-only access to the stock VPKs.   vpk.py ls PATTERN | vpk.py x PATH OUTDIR"""
import fnmatch, os, struct, sys
ROOT = os.environ.get('CSS_CLIENT', os.path.expanduser('~/.steam/debian-installation/steamapps/common/Counter-Strike Source'))
PAKS = ['cstrike/cstrike_pak', 'hl2/hl2_textures', 'hl2/hl2_misc', 'hl2/hl2_sound_misc', 'platform/platform_misc']


class Vpk:
    def __init__(self, base):
        self.base, self.files = base, {}
        f = open(base + '_dir.vpk', 'rb')
        _, ver, tl = struct.unpack('<III', f.read(12)); self.data0 = 12 + tl
        if ver == 2: f.read(16); self.data0 += 16
        d, o = f.read(tl), 0
        def s():
            nonlocal o
            e = d.index(b'\0', o); r = d[o:e].decode('latin1'); o = e + 1
            return r
        while (ext := s()):
            while (pa := s()):
                while (n := s()):
                    _, pre, ai, eo, el, _ = struct.unpack_from('<IHHIIH', d, o); o += 18
                    self.files[((pa + '/' if pa != ' ' else '') + n + '.' + ext).lower()] = (d[o:o + pre], ai, eo, el)
                    o += pre

    def read(self, p):
        pd, ai, eo, el = self.files[p]
        if not el: return pd
        with open(self.base + ('_dir.vpk' if ai == 0x7fff else '_%03d.vpk' % ai), 'rb') as f:
            f.seek(self.data0 + eo if ai == 0x7fff else eo)
            return pd + f.read(el)


_v = None
def paks():
    global _v
    if _v is None: _v = [Vpk(os.path.join(ROOT, p)) for p in PAKS]
    return _v
def read(p):
    p = p.lower().replace('\\', '/')
    for v in paks():
        if p in v.files: return v.read(p)
    raise FileNotFoundError(p)
def exists(p): return any(p.lower() in v.files for v in paks())
def ls(pat): return sorted({f for v in paks() for f in v.files if fnmatch.fnmatch(f, pat.lower())})


if __name__ == '__main__':
    if sys.argv[1] == 'ls': print('\n'.join(ls(sys.argv[2])))
    else:
        for f in ls(sys.argv[2]):
            o = os.path.join(sys.argv[3], os.path.basename(f)); open(o, 'wb').write(read(f)); print(o)
