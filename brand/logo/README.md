# The logo

`ghostaff.svg` is Ghostaff's logo: the name in heavy Rubik, two eyes in the o, and the bar of the ff
running on into a tail. Álvaro chose it on 2026-12-31, «for now»; it was option S.

`options/` keeps the ones not used, for a later look:

- **P, the runner-up:** a tail under the G, another under the last f, sweeping back beneath the word.
- **M, N, O:** the G's tail alone, from longer to shorter. **Q:** P's second tail sweeping right.
  **R:** the logo plus the G's tail.

They take the colour of the text around them (`currentColor`). `draw.py` draws them all; its first lines say
how to run it. To change to another option, copy its file over `ghostaff.svg`, make `draw.py` write
that one there, and redo the name in `public/og.png` (the picture a shared link shows).
