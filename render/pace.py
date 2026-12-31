"""Paces the scroll so the film moves at one speed: python3 render/pace.py <cut dir under render/out> [like dir].

Measures how much the picture changes between frames and gives each step of the scroll at least its share of p
(so holds, where the panels type, keep their length) and more where the camera moves fast, so no move takes
more than the median change per unit of scroll. Writes `pace` (each frame's scroll position, 0 to 1) into
frames.json, and prints how tall the section must be for that, in svh (Story.astro). Then render/export.py.
The camera eases in and out of every key, so without this it goes and stops in waves and whips between rooms,
which made Álvaro dizzy (2026-12-30). Needs Pillow and numpy.
"""
import json, os, sys

import numpy as np
from PIL import Image

HOLD_SVH = 900  # svh of scroll per unit of p where the picture is still: the section's former pace

d = os.path.join(os.path.dirname(os.path.realpath(__file__)), 'out', sys.argv[1])
meta = json.load(open(os.path.join(d, 'frames.json')))
p = np.array(meta['p'])
im = [np.asarray(Image.open(os.path.join(d, f'f{i:03d}.png')).convert('L').resize((160, 90)), dtype=float)
      for i in range(len(p))]
change = np.array([np.abs(b - a).mean() for a, b in zip(im, im[1:])])
change = np.convolve(change, np.ones(5) / 5, 'same')    # one step's noise is not a move
dp = np.diff(p)
speed = np.median(change / dp)
w = np.maximum(dp, change / speed)
# SQUEEZE=a:b:k: the scroll between p=a and p=b times k. The zoom from the whole building into the first agent
# (p .044 to .115 with --start quieto) is the biggest change of picture, so at one speed it lasted the longest;
# Álvaro wanted it faster (2026-12-31: SQUEEZE=.044:.115:.5).
for part in filter(None, os.environ.get('SQUEEZE', '').split(',')):
    a, b, k = (float(x) for x in part.split(':'))
    w[(p[1:] > a) & (p[:-1] < b)] *= k
meta['pace'] = [round(x, 5) for x in np.concatenate([[0], np.cumsum(w)]) / w.sum()]
meta['svh'] = round(100 + HOLD_SVH * w.sum())  # story.ts sets the section's height from it
# [like dir]: take that film's pace instead, by scroll position. The same film with in-between frames
# (render/fill.py) then moves at exactly the same speed; measured on its own, its median step is a move, not a hold.
if len(sys.argv) > 2:
    like = json.load(open(os.path.join(os.path.dirname(d), '..', sys.argv[2], os.path.basename(d), 'frames.json')))
    meta['pace'] = [round(x, 5) for x in np.interp(p, like['p'], like['pace'])]
    meta['svh'] = like['svh']
json.dump(meta, open(os.path.join(d, 'frames.json'), 'w'))
print(sys.argv[1], 'section', meta['svh'], 'svh')
