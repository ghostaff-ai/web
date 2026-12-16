# The hero's film

Under the hero, a five-second clip the scroll plays: two of the app's ghosts, Finanzas and Secretaría,
tidying a small office desk, the invoices going from a messy pile into the trays. The card comes in
tilted back in 3D and stands up as the page goes down; the stage then sticks while scrolling moves
through the frames, forward and back. `src/scripts/scroll-film.ts` plays it; there is no library.

## How it was made (2026-12-16)

- Key frame: Higgsfield, `nano_banana_3`, 16:9 2k, with the app's pictures `public/ghosts/finanzas.png`
  and `secretaria.png` as references, so the ghosts are the app's and not new characters.
- Clip: Higgsfield, `kling3_0_turbo`, 5 s from that key frame, 1280×720, 24 fps. No watermark.
- Frames: every other frame cut to WebP, 61 frames, about 3 MB:

  ```sh
  ffmpeg -i clip.mp4 -an -vf "select='not(mod(n\,2))'" -fps_mode vfr \
    -c:v libwebp -quality 70 -compression_level 6 public/film/desk/%04d.webp
  ```

  If the count changes, change `FILM_FRAMES` in `src/components/Home.astro`.

## Rules

- Upload only our own ghost pictures to Higgsfield, nothing private: it may train on what we upload
  and make.
- The footer says the scenes are made with AI (`footer.ai` in `src/i18n/strings.ts`).
- Under reduced motion the film does not play or tilt: its first frame stands still.
