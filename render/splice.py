"""Puts a generated clip (render/omni.py) in place of the film's first frames:
python3 render/splice.py <cut> <clip.mp4> <until> [step] [skip].

The clip runs from render/out/casa/<cut>/f000 to f<until>, so its frames take the scroll from p=0 up to that frame's p,
and the render goes on from there. The clip's first <skip> frames are left out: they are still the render's
Blender figure, which the model turns into a person only after a few frames. Writes render/out/casa-ia/<cut>/ (the render's later frames are hard links);
then `render/export.py casa-ia/<cut>` and `/?casa&ia`. Needs Pillow and ffmpeg.
"""
import json, os, shutil, subprocess, sys, tempfile

from PIL import Image

cut, clip, until = sys.argv[1], sys.argv[2], int(sys.argv[3])
step = int(sys.argv[4]) if len(sys.argv) > 4 else 2
skip = int(sys.argv[5]) if len(sys.argv) > 5 else 0
here = os.path.dirname(os.path.realpath(__file__))
# SPLICE_FROM / SPLICE_TO: other film directories under render/out (default casa and casa-ia).
src = os.path.join(here, 'out', os.environ.get('SPLICE_FROM', 'casa'), cut)
dst = os.path.join(here, 'out', os.environ.get('SPLICE_TO', 'casa-ia'), cut)
shutil.rmtree(dst, ignore_errors=True); os.makedirs(dst)
meta = json.load(open(os.path.join(src, 'frames.json')))
W, H = meta['w'], meta['h']

with tempfile.TemporaryDirectory() as tmp:
    subprocess.run(['ffmpeg', '-v', 'error', '-i', clip, os.path.join(tmp, 'v%04d.png')], check=True)
    shots = sorted(os.listdir(tmp))[skip:][::step]
    # The clip's own last frame stands where the render's f<until> starts, so it is dropped.
    shots = shots[:-1] if len(shots) > 1 else shots
    p_end = meta['p'][until]
    ps, spots, n = [], [], 0
    for k, s in enumerate(shots):
        im = Image.open(os.path.join(tmp, s)).convert('RGB')
        # Fill the cut's frame, cropping the clip's extra width or height.
        sc = max(W / im.width, H / im.height)
        im = im.resize((round(im.width * sc), round(im.height * sc)), Image.LANCZOS)
        x, y = (im.width - W) // 2, (im.height - H) // 2
        im.crop((x, y, x + W, y + H)).save(os.path.join(dst, f'f{n:03d}.png'))
        ps.append(round(p_end * k / len(shots), 5)); spots.append(meta['spots'][0]); n += 1
for i in range(until, len(meta['p'])):
    os.link(os.path.join(src, f'f{i:03d}.png'), os.path.join(dst, f'f{n:03d}.png'))
    ps.append(meta['p'][i]); spots.append(meta['spots'][i]); n += 1
json.dump({**meta, 'p': ps, 'spots': spots}, open(os.path.join(dst, 'frames.json'), 'w'))
print(cut, len(shots), 'clip frames +', len(meta['p']) - until, 'render frames')
