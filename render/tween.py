"""Adds in-between frames to an exported film so the scroll plays it smoothly.

The film has about 300 frames for the whole scroll: played at one steady speed that is 4 or 5 new pictures a
second, a slideshow. Blending two frames would show things in two places at once, so instead ffmpeg's motion
interpolation (minterpolate) draws each in-between picture with everything moved part of the way.

    uv run -q --with pillow python3 render/tween.py public/story/casa-ia/desktop public/story/casa-ia-x4/desktop [times]

Each new frame's p, pace and spots are interpolated linearly between its two source frames.
"""
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

src, out = Path(sys.argv[1]), Path(sys.argv[2])
times = int(sys.argv[3]) if len(sys.argv) > 3 else 4
meta = json.loads((src / 'frames.json').read_text())
n = len(meta['p'])

with tempfile.TemporaryDirectory() as tmp:
    t = Path(tmp)
    for i in range(n):  # ffmpeg's image2 wants an unbroken numbering from 0
        (t / f'i{i:04d}.webp').symlink_to((src / f'f{i:03d}.webp').resolve())
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    subprocess.run([
        'ffmpeg', '-v', 'error', '-y', '-framerate', '6', '-i', str(t / 'i%04d.webp'),
        '-vf', f'minterpolate=fps={6 * times}:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1:scd=none',
        '-c:v', 'libwebp', '-quality', '78', '-start_number', '0', str(out / 'f%04d.webp'),
    ], check=True)

frames = sorted(out.glob('f*.webp'))
m = min(len(frames), (n - 1) * times + 1)
for f in frames[m:]:
    f.unlink()


def lerp(a, b, u):
    return a + (b - a) * u


def at(seq, x):
    i = min(int(x), n - 2)
    return seq[i], seq[i + 1], x - i


new = {'w': meta['w'], 'h': meta['h'], 'p': [], 'spots': []}
if 'pace' in meta:
    new['pace'] = []
for j in range(m):
    x = j / times
    a, b, u = at(meta['p'], x)
    new['p'].append(round(lerp(a, b, u), 6))
    if 'pace' in meta:
        a, b, u = at(meta['pace'], x)
        new['pace'].append(round(lerp(a, b, u), 6))
    a, b, u = at(meta['spots'], x)
    new['spots'].append([[round(lerp(p[0], q[0], u), 4), round(lerp(p[1], q[1], u), 4)] for p, q in zip(a, b)])
(out / 'frames.json').write_text(json.dumps(new, separators=(',', ':')))
print(f'{n} frames -> {m}, {sum(f.stat().st_size for f in out.glob("*.webp")) / 1e6:.0f} MB')
