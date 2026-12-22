#!/usr/bin/env python3
"""One-room map that proves vbsp/vvis/vrad work on this machine."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from vmf import *
m = Map(skyname='sky_dust')
W, F = 'concrete/concretewall011a', 'concrete/concretefloor011a'
m.add(slab(-256, -256, 256, 256, -16, 0, F), slab(-256, -256, 256, 256, 192, 208, W))
m.add(wall('x', -272, -256, -272, 272, -16, 208, W), wall('x', 256, 272, -272, 272, -16, 208, W))
m.add(wall('y', -272, -256, -256, 256, -16, 208, W), wall('y', 256, 272, -256, 256, -16, 208, W))
m.detail(cylinder(100, 100, 32, 0, 64, W), rotate([box(-20, -20, 0, 20, 20, 40, W)], (0, 0, 20), yaw=30)[0], ramp(-200, -200, -100, -100, 0, 0, 48, 'e', F))
m.ent('info_player_terrorist', (0, -100, 8), (0, 90, 0))
m.ent('info_player_counterterrorist', (0, 180, 8), (0, 270, 0))
m.ent('light', (0, 0, 160), _light='255 240 210 300')
print(m.write(sys.argv[1]))
