#!/usr/bin/env python3
"""stack.py OUT WIDTH sheet1 sheet2 ... : put contact sheets under each other."""
import sys
from PIL import Image
o, w, n = sys.argv[1], int(sys.argv[2]), sys.argv[3:]
ims = [Image.open(f'build/shots/{x}.jpg') for x in n]
ims = [i.resize((w, i.height * w // i.width)) for i in ims]
s = Image.new('RGB', (w, sum(i.height for i in ims))); y = 0
for i in ims: s.paste(i, (0, y)); y += i.height
s.save(f'build/shots/{o}.jpg', quality=85)
