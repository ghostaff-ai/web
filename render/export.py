"""Copies the rendered frames to the site as WebP, with frames.json: python3 render/export.py <cut> [quality].
Needs Pillow. Writes public/tower/<cut>/ (docs/tower.md)."""
import json, os, shutil, sys
from PIL import Image
cut = sys.argv[1]; q = int(sys.argv[2]) if len(sys.argv) > 2 else 78
here = os.path.dirname(os.path.realpath(__file__))
src = os.path.join(here, 'out', cut)
dst = os.path.join(here, '..', 'public', 'tower', cut)
os.makedirs(dst, exist_ok=True)
n = total = 0
for f in sorted(os.listdir(src)):
    if not (f.startswith('f') and f.endswith('.png')): continue
    out = os.path.join(dst, f[:-4] + '.webp')
    if not os.path.exists(out) or os.path.getmtime(out) < os.path.getmtime(os.path.join(src, f)):
        Image.open(os.path.join(src, f)).convert('RGB').save(out, quality=q, method=6)
        n += 1
    total += os.path.getsize(out)
shutil.copy(os.path.join(src, 'frames.json'), os.path.join(dst, 'frames.json'))
print(cut, 'new', n, 'MB', round(total / 2**20, 1))
