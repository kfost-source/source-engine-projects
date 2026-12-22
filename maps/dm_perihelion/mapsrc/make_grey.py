#!/usr/bin/env python3
"""Greybox materials: one flat colour per zone with a 64 unit grid."""
import os, sys
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H + '/../tools')
import vtf
from PIL import Image, ImageDraw
C = dict(ground='a08a66', plaza='c8b48c', deck='b8d4dc', side='8c8478', lodge='4fa8a0', lodge_in='bfe0d6', lodge_floor='7a9a90', diner='e0705a', diner_in='f4d8c8', diner_floor='a86858',
         garage='d8b040', roof='6a6460', core_wall='b09878', block='7c6c94', cover='e89030', step='e8e8e0', car='90a4c4', pylon='586478', gate='d03030', cliff='94583c', pool='3c90c8')
O = H + '/../materials/perihelion/grey'; os.makedirs(O, exist_ok=True)
for n, c in C.items():
    rgb = tuple(int(c[i:i + 2], 16) for i in (0, 2, 4)); im = Image.new('RGB', (256, 256), rgb); d = ImageDraw.Draw(im)
    dk = tuple(int(v * 0.72) for v in rgb); md = tuple(int(v * 0.88) for v in rgb)
    for k in range(0, 256, 64): d.line((k, 0, k, 255), fill=md, width=1); d.line((0, k, 255, k), fill=md, width=1)
    d.rectangle((0, 0, 255, 255), outline=dk, width=2)
    vtf.write(f'{O}/{n}.vtf', im); open(f'{O}/{n}.vmt', 'w').write(f'"LightmappedGeneric"\n{{\n\t"$basetexture" "perihelion/grey/{n}"\n\t"$surfaceprop" "concrete"\n}}\n')
