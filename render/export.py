"""Copies the rendered frames to the site as WebP, with frames.json and the photo in Marketing's screen:
python3 render/export.py <cut> [quality].
Needs Pillow. Writes public/story/<cut>/ (docs/story.md)."""
import json, os, shutil, sys
from PIL import Image
cut = sys.argv[1]; q = int(sys.argv[2]) if len(sys.argv) > 2 else 78
here = os.path.dirname(os.path.realpath(__file__))
src = os.path.join(here, 'out', cut)
dst = os.path.join(here, '..', 'public', 'story', cut)
os.makedirs(dst, exist_ok=True)
n = total = 0
frames = sorted(f for f in os.listdir(src) if f.startswith('f') and f.endswith('.png'))
pad = 4 if len(frames) > 1000 else 3  # as story.ts asks for them
for f in frames:
    out = os.path.join(dst, f'f{int(f[1:-4]):0{pad}d}.webp')
    if not os.path.exists(out) or os.path.getmtime(out) < os.path.getmtime(os.path.join(src, f)):
        Image.open(os.path.join(src, f)).convert('RGB').save(out, quality=q, method=6)
        n += 1
    total += os.path.getsize(out)
shutil.copy(os.path.join(src, 'frames.json'), os.path.join(dst, 'frames.json'))
# The photo in Marketing's screen (scene.py --photo), shared by both cuts.
photo = os.path.join(here, 'out', 'photo.png')
if os.path.exists(photo):
    Image.open(photo).convert('RGB').save(os.path.join(dst, '..', 'photo.webp'), quality=82, method=6)
print(cut, 'new', n, 'MB', round(total / 2**20, 1))
