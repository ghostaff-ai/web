// The hero's film, played by the scroll: the card comes in tilted back in 3D,
// stands up and grows as the page goes down, and scrolling moves through the
// film's frames (public/film/<name>/0001.webp …), forward and back. The frames
// are cut with ffmpeg from a clip made in Higgsfield (docs/film.md).
//
// The section is tall and its stage sticks to the screen while it plays, so no
// library is needed: one passive scroll listener and one frame per animation
// frame. Under reduced motion none of this runs: the poster stands still.

const clamp = (n: number) => Math.min(1, Math.max(0, n));

export function mountScrollFilm(section: HTMLElement) {
  const card = section.querySelector<HTMLElement>('.film-card')!;
  const canvas = section.querySelector('canvas')!;
  const name = section.dataset.film!;
  const count = Number(section.dataset.frames);
  const ctx = canvas.getContext('2d')!;

  const frames: HTMLImageElement[] = [];
  for (let i = 1; i <= count; i++) {
    const img = new Image();
    img.decoding = 'async';
    img.src = `/film/${name}/${String(i).padStart(4, '0')}.webp`;
    frames.push(img);
  }

  let shown = -1;
  let wanted = 0;
  const draw = () => {
    // The nearest frame already loaded, so a fast scroll never shows a blank.
    let i = wanted;
    while (i > 0 && !frames[i].complete) i--;
    const img = frames[i];
    if (i === shown || !img.complete || !img.naturalWidth) return;
    shown = i;
    const { width: w, height: h } = canvas;
    const s = Math.max(w / img.naturalWidth, h / img.naturalHeight); // cover
    const iw = img.naturalWidth * s, ih = img.naturalHeight * s;
    ctx.drawImage(img, (w - iw) / 2, (h - ih) / 2, iw, ih);
  };

  const size = () => {
    canvas.width = Math.round(canvas.clientWidth * Math.min(devicePixelRatio, 2));
    canvas.height = Math.round(canvas.clientHeight * Math.min(devicePixelRatio, 2));
    shown = -1;
    draw();
  };

  // Progress runs from the section's top entering at the bottom of the screen
  // to its end leaving the stage: the first third stands the card up, the rest
  // plays the film.
  let queued = false;
  const update = () => {
    queued = false;
    const box = section.getBoundingClientRect();
    const run = box.height;
    const p = clamp((innerHeight - box.top) / run);
    const rise = clamp(p / 0.35);
    card.style.setProperty('--rise', rise.toFixed(4));
    wanted = Math.round(clamp((p - 0.3) / 0.65) * (count - 1));
    draw();
  };
  const queue = () => {
    if (queued) return;
    queued = true;
    requestAnimationFrame(update);
  };

  new ResizeObserver(size).observe(canvas);
  frames[0].addEventListener('load', () => { section.classList.add('playing'); size(); });
  for (const img of frames) img.addEventListener('load', queue);
  addEventListener('scroll', queue, { passive: true });
  addEventListener('resize', queue);
  update();
}
