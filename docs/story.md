# The story under the hero: the company's building

The home page opens on a small company's building on a neighbourhood corner at dusk, rendered in
Blender: a shop and its warehouse on the ground floor, two office floors above, the street and the
neighbourhood around it. The first scroll is the end of the working day, seen from across the street
with a long lens that widens as it goes: close on the building's street door (the portal on the right,
with its hall and stairs; the shop has its own glass door on the left of its window) as the owner, a
figure in a coat with a briefcase, opens it and steps out. He turns right and walks off along the
pavement, out of the shot, and the camera lets him go: it swings left and opens onto the whole building
while the rooms' lights go off, top floor first, and the agents appear in the dark rooms behind him, each with a violet flash that leaves its room dimly lit
(`owner_path`, `portal`, `lights_off` and `appear` in `render/scene.py`, inside the hero). He is built
from simple shapes on purpose: he reads as a silhouette, never as a particular person. The rooms are
real-sized: each office floor is three rooms 5.2 m deep behind its four windows, the agent's office one
window wide (`ROOM`), and the shop and the warehouse end 7 m in (`SHOP_BACK`). Each agent's room is
dressed as its place (`dress`), in one of three looks that change its furniture as well as its walls,
floor and light (`--look books=a,...`; the picked ones, `PICKED`, when not given): Contabilidad's desk and
files, Administración's post, phone and meeting corner, the shop's shelves, till, chalkboard and fruit,
the warehouse's racks and the stock count on a clipboard. The rooms beside them get desks, a meeting
room and a small office, and keep a night light once theirs goes off (`next_rooms`, `NEXT`).
Then scrolling takes the camera down its front. In each room a ghost from the app
is at work and its screen, glass over the film, shows the work beside it (Álvaro's picks, 2026-12-27):
Contabilidad has the month in numbers and the bank matched (second floor), Administración the day's
mail sorted, with what needs the owner (first floor), Marketing the offer waiting for a yes (the shop),
Compras the stock as bars and the order for what runs short (the warehouse). A room's lights come on when its agent is done. Then the camera pulls
back over the neighbourhood and Dirección's summary comes in on the owner's phone.

The setting is a small business, so that any small company sees itself in it: a shop, a warehouse
and an office cover a hardware shop, a distributor or a clinic. The sign says SUMINISTROS, with no
company name.

- `src/components/Story.astro`: the hero and the story's markup; the words are `story` in
  `src/i18n/strings.ts`.
- `src/scripts/story.ts` plays it. The section is tall and its stage sticks. The scroll picks the
  frame nearest to it and draws it alone on a canvas (two frames are never blended, or a moving thing
  would show twice), and moves the screens, lines, clock and
  phone. Frames load from coarse to fine (every 8th, then every 2nd, then the rest), so the scroll
  works from the first second; the nearest loaded frame stands in for one still on its way.
- Without scripts, under reduced motion or with Data Saver on, it is a plain block: the hero over
  the first frame, the four screens and the phone.

## The frames

`public/story/<cut>/`: `f000.webp` to `f298.webp` and `frames.json`, which gives each frame's scroll
position (`p`) and where each agent's spot is on it, so the line to its screen starts from what the
agent holds. Two cuts: `desktop`, 1920×1080, for the side layout (at least 980 px wide and wider than
6:5), and `mobile`, 900×1600, for the rest. `public/story/photo.webp` is the photo in Marketing's
screen.

## Rendering them again

`render/scene.py` builds the whole scene in Blender from code and renders it with Cycles: the
building, its rooms, the street, the neighbourhood, the light and the camera path. The camera follows
the page's scroll beats, so `HERO_END`, `TRAVEL`, `HOLD` and `FINAL` in `src/scripts/story.ts` and in
`render/scene.py` must match, and so must each agent's `done` (`Story.astro`) and `DONE_AT`, and the
agents' order (`floors` in `Story.astro`, `STORY` in `render/scene.py`). Change them in both, then
render again.

```sh
brew install --cask blender            # Blender 5.x (on Linux, any 5.x; it renders on an NVIDIA card with OptiX)
render/fetch.sh                         # models and textures from Poly Haven (CC0) into render/assets
# the ghosts are the app's 3D models: its checkout beside this one, or APP_DIR=/path/to/app
blender -b --factory-startup --python render/scene.py -- desktop --still .2 --scale .4 --samples 12   # a preview
blender -b --factory-startup --python render/scene.py -- desktop    # all frames, into render/out
blender -b --factory-startup --python render/scene.py -- mobile
blender -b --factory-startup --python render/scene.py -- desktop --photo
python3 render/export.py desktop && python3 render/export.py mobile # WebP into public/story (Pillow)
```

Frames already rendered are skipped (`--force` renders them again). `render/assets` and `render/out`
are not committed; `render/assets` may be a link to a folder kept elsewhere.

The signs use DIN Condensed from macOS; on Linux, Open Sans Condensed Bold. Render a whole cut on one
system, so the sign doesn't change font from one frame to the next.

Models and textures are CC0 from [Poly Haven](https://polyhaven.com); the list is in `render/fetch.sh`.
