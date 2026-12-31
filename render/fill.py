"""More frames only where the film still jumps (Álvaro, 2026-12-31: «i still see some jumps … at least try, and
evaluate compared to the extra weight»). Two steps, around a Blender run with --plist:

  python3 render/fill.py plan <dir> <from> <plist.json>   steps from frame <from> on whose picture changes by more
                                                          than LIMIT get one or two in-between scroll positions
  python3 render/fill.py merge <dir>                      <dir> and <dir>-extra, in scroll order, into <parent>-fino/<cut>
<dir> is under render/out (e.g. cams/grua-quieto-arriba/desktop). Frames are hard links. Needs Pillow and numpy.
"""
import json, os, shutil, sys

import numpy as np
from PIL import Image

LIMIT = 8  # mean grey change per step, 0–255, at 160x90: about where a step reads as a jump
here = os.path.dirname(os.path.realpath(__file__))
mode, d = sys.argv[1], os.path.join(here, 'out', sys.argv[2])
meta = json.load(open(os.path.join(d, 'frames.json')))

def grey(path):
    return np.asarray(Image.open(path).convert('L').resize((160, 90)), dtype=float)

if mode == 'plan':
    start, ps, prev = int(sys.argv[3]), [], None
    for i in range(start, len(meta['p'])):
        im = grey(os.path.join(d, f'f{i:03d}.png'))
        if prev is not None:
            change = abs(im - prev).mean()
            parts = 1 + (change > LIMIT) + (change > 2 * LIMIT)
            a, b = meta['p'][i - 1], meta['p'][i]
            ps += [round(a + (b - a) * k / parts, 6) for k in range(1, parts)]
        prev = im
    json.dump(ps, open(sys.argv[4], 'w'))
    print(f'{len(ps)} in-between frames for {len(meta["p"]) - start} steps')
elif mode == 'merge':
    extra = json.load(open(d + '-extra/frames.json'))
    frames = [(p, os.path.join(d, f'f{i:03d}.png'), meta['spots'][i]) for i, p in enumerate(meta['p'])]
    frames += [(p, os.path.join(d + '-extra', f'f{i:03d}.png'), extra['spots'][i]) for i, p in enumerate(extra['p'])]
    frames.sort(key=lambda f: f[0])
    dst = os.path.dirname(d) + '-fino/' + os.path.basename(d); shutil.rmtree(dst, ignore_errors=True); os.makedirs(dst)
    for n, (_, src, _) in enumerate(frames):
        os.link(src, os.path.join(dst, f'f{n:03d}.png'))
    out = {**meta, 'p': [f[0] for f in frames], 'spots': [f[2] for f in frames]}
    json.dump(out, open(os.path.join(dst, 'frames.json'), 'w'))
    print(f'{len(frames)} frames in {dst}')
