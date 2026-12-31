// The logo in the top bar: when the page opens, and when the pointer reaches it, a breeze runs through its
// tail and the ghost in the o looks round at it. In between it only blinks. Still for reduced motion.
import { bar } from './logo-bar';

const BREEZE = 3.2, BLINK = 0.24, REST_MS = 6000;
const svg = document.querySelector<SVGSVGElement>('.brand svg')!;
const eyes = svg.querySelector('[data-eyes]')!, tail = svg.querySelector('[data-bar]')!;
const still = matchMedia('(prefers-reduced-motion: reduce)');

const ease = (from: number, to: number, t: number) => {
  const v = Math.min(1, Math.max(0, (t - from) / (to - from)));
  return v * v * (3 - 2 * v);
};
const lids = (t: number, at: number) => {
  const u = Math.abs(t - at) / 0.11;
  return u < 1 ? 1 - 0.94 * (1 - u * u) : 1;
};
/** 460 is the height of the eyes' centre, so they close towards it. */
const look = (side: number, open: number) =>
  eyes.setAttribute('transform', `translate(${62 * side} ${-10 * side + 460 * (1 - open)}) scale(1 ${open})`);

const breeze = (t: number) => {
  tail.setAttribute('d', bar(4 * Math.PI * ease(0, 2.8, t)));
  look(ease(0.4, 0.7, t) - ease(2.4, 2.7, t), lids(t, 0.42));
};
const blink = (t: number) => look(0, lids(t, BLINK / 2));

let playing = false, next = 0;
function play(move: (t: number) => void, seconds: number) {
  if (playing || still.matches) return;
  playing = true;
  clearTimeout(next);
  const start = performance.now();
  requestAnimationFrame(function frame(now) {
    const t = still.matches ? seconds : Math.min(seconds, Math.max(0, (now - start) / 1000));
    move(t);
    if (t < seconds) return void requestAnimationFrame(frame);
    playing = false;
    rest();
  });
}
function rest() {
  next = window.setTimeout(() => play(blink, BLINK), REST_MS);
}

still.addEventListener('change', () => { if (!still.matches && !playing) rest(); });
svg.parentElement!.addEventListener('pointerenter', () => play(breeze, BREEZE));
play(breeze, BREEZE);
