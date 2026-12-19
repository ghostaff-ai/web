# The story under the hero: the tower

The home page opens on a glass office tower at dusk, rendered in Blender. Scrolling takes the camera
down it floor by floor. On each floor a ghost from the app is at work and its screen shows the work
beside it: Contabilidad files an invoice, Atención answers a customer, Marketing prepares an offer,
Compras asks for a delivery note. A floor's lights come on when its agent is done. Then the camera
pulls back over the city and Dirección's summary comes in on the owner's phone.

- `src/components/Story.astro`: the hero and the story's markup; the words are `story` in
  `src/i18n/strings.ts`.
- `src/scripts/story.ts` plays it. The section is tall and its stage sticks. The scroll picks the
  frame and draws it on a canvas, fading the next one in, and moves the screens, lines, clock and
  phone. Frames load from coarse to fine (every 8th, then every 2nd, then the rest), so the scroll
  works from the first second; the nearest loaded frame stands in for one still on its way.
- Without scripts, under reduced motion or with Data Saver on, it is a plain block: the hero over
  the first frame, the four screens and the phone.

## The frames

`public/tower/<cut>/`: `f000.webp` to `f154.webp` and `frames.json`, which gives each frame's scroll
position (`p`) and where each agent's spot is on it, so the line to its screen starts from what the
agent holds. Two cuts: `desktop`, 1920×1080, for the side layout (at least 980 px wide and wider than
6:5), and `mobile`, 900×1600, for the rest. About 9 MB and 6 MB. `public/tower/photo.webp` is the
Instagram draft's photo.

## Rendering them again

`render/scene.py` builds the whole scene in Blender from code and renders it with Cycles: the tower,
the city, the rooms, the light and the camera path. The camera follows the page's scroll beats, so
`HERO_END`, `TRAVEL`, `HOLD` and `FINAL` in `src/scripts/story.ts` and in `render/scene.py` must
match, and so must each floor's `done` (`Story.astro`) and `DONE_AT`. Change them in both, then render
again.

```sh
brew install --cask blender            # Blender 5.x
render/fetch.sh                         # models and textures from Poly Haven (CC0) into render/assets
# the ghosts are the app's 3D models: its checkout beside this one, or APP_DIR=/path/to/app
blender -b --factory-startup --python render/scene.py -- desktop --still .2 --scale .4   # a preview
blender -b --factory-startup --python render/scene.py -- desktop    # all frames, into render/out
blender -b --factory-startup --python render/scene.py -- mobile
blender -b --factory-startup --python render/scene.py -- desktop --photo
python3 render/export.py desktop && python3 render/export.py mobile # WebP into public/tower (Pillow)
```

On an M4 Pro a desktop frame takes about a minute at 48 samples. Frames already rendered are skipped
(`--force` renders them again). `render/assets` and `render/out` are not committed.

Models and textures are CC0 from [Poly Haven](https://polyhaven.com); the list is in `render/fetch.sh`.
