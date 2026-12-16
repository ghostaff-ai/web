// The story under the hero, played by the scroll. Three moments, each with its
// line at the top:
//   1. Monday's work arrives: notes pop up round a messy desk.
//   2. The agents get on with it: the film plays (two of the app's ghosts tidy
//      the desk, frames in public/film/<name>/, docs/film.md) and each note
//      turns into what was done, with its time.
//   3. The owner's phone: the desk shrinks away and Dirección's summary comes in,
//      with what was done.
// The section is tall and its stage sticks (CSS); one GSAP timeline, scrubbed by
// the scroll, moves everything, forward and back. Under reduced motion nothing
// of this runs and the section stays a plain block.
import gsap from 'gsap';
import { ScrollTrigger } from 'gsap/ScrollTrigger';

gsap.registerPlugin(ScrollTrigger);

/** Draws the film's frames on a canvas, cover-fitted, nearest loaded frame first. */
function filmPlayer(section: HTMLElement) {
  const canvas = section.querySelector<HTMLCanvasElement>('.film-card canvas')!;
  const ctx = canvas.getContext('2d')!;
  const name = section.dataset.film!;
  const count = Number(section.dataset.frames);
  const frames = Array.from({ length: count }, (_, i) => {
    const img = new Image();
    img.decoding = 'async';
    img.src = `/film/${name}/${String(i + 1).padStart(4, '0')}.webp`;
    return img;
  });

  let wanted = 0;
  let shown = -1;
  const draw = () => {
    let i = wanted;
    while (i > 0 && !frames[i].complete) i--;
    const img = frames[i];
    if (i === shown || !img.complete || !img.naturalWidth) return;
    shown = i;
    const { width: w, height: h } = canvas;
    const s = Math.max(w / img.naturalWidth, h / img.naturalHeight);
    const iw = img.naturalWidth * s, ih = img.naturalHeight * s;
    ctx.drawImage(img, (w - iw) / 2, (h - ih) / 2, iw, ih);
  };
  const size = () => {
    canvas.width = Math.round(canvas.clientWidth * Math.min(devicePixelRatio, 2));
    canvas.height = Math.round(canvas.clientHeight * Math.min(devicePixelRatio, 2));
    shown = -1;
    draw();
  };
  const resize = new ResizeObserver(size);
  resize.observe(canvas);
  frames[0].addEventListener('load', () => { section.classList.add('playing'); size(); });
  for (const img of frames) img.addEventListener('load', draw);

  return {
    count,
    /** Shows the frame at `p`, 0 → 1. */
    seek(p: number) { wanted = Math.round(p * (count - 1)); draw(); },
    stop() { resize.disconnect(); },
  };
}

export function mountStory(section: HTMLElement) {
  const mm = gsap.matchMedia();
  mm.add('(prefers-reduced-motion: no-preference)', () => {
    section.classList.add('live');
    const film = filmPlayer(section);
    const beats = gsap.utils.toArray<HTMLElement>('.beat', section);
    const notes = gsap.utils.toArray<HTMLElement>('.note', section);
    const card = section.querySelector('.film-card')!;
    const phone = section.querySelector('.phone')!;
    const phoneDone = section.querySelectorAll('.phone-done li');
    const at = { frame: 0 };

    // Starting points: the first line shown, the card tilted back, the rest hidden.
    gsap.set(beats.slice(1), { autoAlpha: 0, y: 24 });
    gsap.set(card, { rotateX: 26, scale: 0.84 });
    gsap.set(notes, { autoAlpha: 0, scale: 0.85, y: 18 });
    gsap.set(section.querySelectorAll('.note .out'), { autoAlpha: 0 });
    gsap.set(phone, { autoAlpha: 0, scale: 0.9, y: 40 });
    gsap.set(phoneDone, { autoAlpha: 0, x: -12 });

    // One line leaves before the next comes, so they never sit on top of each other.
    const swap = (from: HTMLElement, to: HTMLElement) =>
      gsap.timeline()
        .to(from, { autoAlpha: 0, y: -24, duration: 0.35, ease: 'power2.in' })
        .to(to, { autoAlpha: 1, y: 0, duration: 0.45 });

    // Time is in "beats" of scroll, not seconds: the scrub maps it to the section.
    const tl = gsap.timeline({
      defaults: { ease: 'power2.out' },
      scrollTrigger: { trigger: section, start: 'top bottom', end: 'bottom bottom', scrub: 0.6 },
    });
    tl.to(card, { rotateX: 0, scale: 1, duration: 1.4, ease: 'none' }, 0)
      // 1. The work arrives.
      .to(notes, { autoAlpha: 1, scale: 1, y: 0, duration: 0.5, stagger: 0.35, ease: 'back.out(1.6)' }, 1.2)
      // 2. The agents do it: the film plays and the notes turn into what was done.
      .add(swap(beats[0], beats[1]), 3.4)
      .to(at, { frame: 1, duration: 4, ease: 'none', onUpdate: () => film.seek(at.frame) }, 3.6);
    notes.forEach((note, i) => {
      const t = 3.9 + i * 0.7;
      tl.to(note.querySelector('.in'), { autoAlpha: 0, duration: 0.3 }, t)
        .to(note.querySelector('.out'), { autoAlpha: 1, duration: 0.3 }, t + 0.15)
        .fromTo(note.querySelector('.tick'), { scale: 0 }, { scale: 1, duration: 0.3, ease: 'back.out(3)' }, t + 0.15)
        .to(note, { '--done': 1, duration: 0.3 }, t + 0.15);
    });
    // 3. The phone: the desk and the notes go, Dirección's summary comes in.
    tl.add(swap(beats[1], beats[2]), 8.2)
      .to(notes, { autoAlpha: 0, scale: 0.9, duration: 0.5, stagger: 0.06 }, 8.2)
      .to(card, { scale: 0.5, autoAlpha: 0, duration: 0.8, ease: 'power2.in' }, 8.3)
      .to(phone, { autoAlpha: 1, scale: 1, y: 0, duration: 0.8 }, 8.8)
      .to(phoneDone, { autoAlpha: 1, x: 0, duration: 0.3, stagger: 0.15 }, 9.3)
      .to({}, { duration: 1 }); // a moment to read it before the page moves on

    return () => {
      film.stop();
      section.classList.remove('live', 'playing');
    };
  });
}
