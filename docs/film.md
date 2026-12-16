# The story under the hero

A Monday in a company with Ghostaff, played by the scroll in three moments, each with its line at
the top (`story` in `src/i18n/strings.ts`):

1. **The work arrives.** The card comes in tilted back in 3D and stands up; notes pop up round it:
   an invoice, a booking request, the bank, a supplier, a post to publish.
2. **The agents do it.** The film plays with the scroll, forward and back: two of the app's ghosts,
   Finanzas and Secretaría, tidy the desk. Each note turns into what was done, with its time.
3. **The owner's phone.** The desk shrinks away and Dirección's summary comes in, with what was done
   and the one thing that needs a yes.

`src/scripts/story.ts` plays it: the section is tall, its stage sticks (CSS), and one GSAP timeline
scrubbed by the scroll moves everything. Without scripts or under reduced motion it is a plain block:
the picture, the notes and the phone. The examples are the same as in the agents block and are
marked «Ejemplo».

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
- Under reduced motion nothing moves: the story is a plain block.
