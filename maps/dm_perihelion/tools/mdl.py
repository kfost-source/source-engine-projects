#!/usr/bin/env python3
"""Summarise a stock model: bounds, skins, sequences, pose parameters, attachments.  mdl.py MODEL [seq filter]"""
import struct, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vpk
def cstr(d, o): return d[o:d.index(b'\0', o)].decode('latin1')
def load(p):
    d = vpk.read(p); I = lambda o: struct.unpack_from('<i', d, o)[0]; V = lambda o: tuple(round(x, 1) for x in struct.unpack_from('<3f', d, o))
    r = dict(name=d[12:76].split(b'\0')[0].decode(), hull=(V(104), V(116)), flags=I(152), bones=I(156), mass=0)
    n, o = I(188), I(192); r['seqs'] = []
    for i in range(n):
        s = o + 212 * i
        r['seqs'].append(dict(i=i, name=cstr(d, s + I(s + 4)), act=cstr(d, s + I(s + 8)), flags=I(s + 12), groups=(I(s + 68), I(s + 72)), params=(I(s + 76), I(s + 80)),
                              autolayers=I(s + 152)))
    n, o = I(204), I(208); r['tex'] = [cstr(d, o + 64 * i + I(o + 64 * i)) for i in range(n)]
    r['skins'] = I(224); n, o = I(240), I(244); r['attach'] = [cstr(d, o + 92 * i + I(o + 92 * i)) for i in range(n)]
    n, o = I(300), I(304); r['pose'] = [(cstr(d, o + 20 * i + I(o + 20 * i)),) + struct.unpack_from('<2f', d, o + 20 * i + 8) for i in range(n)]
    r['surfaceprop'] = cstr(d, I(308)) if I(308) else ''
    n, o = I(336), I(340); r['include'] = [cstr(d, o + 8 * i + I(o + 8 * i + 4)) for i in range(n)]
    r['mass'] = round(struct.unpack_from('<f', d, 328)[0], 1)
    return r
if __name__ == '__main__':
    r = load(sys.argv[1]); f = sys.argv[2].lower() if len(sys.argv) > 2 else ''
    for k in r:
        if k != 'seqs': print(k, r[k])
    for s in r['seqs']:
        if f in s['name'].lower(): print(s['i'], s['name'], s['act'], 'flags=%x' % s['flags'], 'blend', s['groups'], 'pose', s['params'], 'autolayers', s['autolayers'])
