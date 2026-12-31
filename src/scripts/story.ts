// The story under the hero, played by the scroll (src/components/Story.astro):
// the camera goes down the front of a small company's building at dusk, rendered
// in Blender as a film of frames (public/story/<cut>/, docs/story.md). The scroll picks the frame; on
// each floor the agent's screen plays beside it with a line from what the agent
// holds, the clock and the lift's display tell the time and the floor, and at the
// end the camera pulls back and the owner's phone comes in.
//
// The beats below are mirrored in render/scene.py: change them in both and
// render again. Without scripts, under reduced motion or with Data Saver on,
// none of this runs and the section stays a plain block.

/** Scroll beats (share of the section): the hero, then each floor (travel, hold), then the wide shot. */
const HERO_END = 0.05, TRAVEL = 0.065, HOLD = 0.125, FINAL = [0.82, 0.92] as const;

/** Two cuts of the film: 16:9 for the side layout, 9:16 for the stacked one. */
type Cut = 'desktop' | 'mobile';
/** frames.json: each frame's scroll position, its size, and where each agent's spot is on it (0 to 1). */
// pace (render/pace.py): each frame's share of the scroll, so the film moves at one speed; without it, p itself.
interface Meta { p: number[]; pace?: number[]; svh?: number; w: number; h: number; spots: ([number, number] | null)[][] }
interface Film { meta: Meta | null; imgs: HTMLImageElement[]; ok: boolean[] }

const clamp = (v: number, a: number, b: number) => Math.min(b, Math.max(a, v));
const ramp = (p: number, a: number, b: number) => clamp((p - a) / (b - a), 0, 1);
const isSide = () => innerWidth >= 980 && innerWidth / innerHeight >= 1.2;

export function mountStory(section: HTMLElement) {
  const still = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const saveData = (navigator as Navigator & { connection?: { saveData?: boolean } }).connection?.saveData;
  if (still || saveData) return;

  const $ = <T extends Element>(sel: string) => section.querySelector<T>(sel)!;
  const $$ = <T extends Element>(sel: string) => [...section.querySelectorAll<T>(sel)];
  const stage = $<HTMLElement>('.stage'), canvas = $<HTMLCanvasElement>('.film'), ctx = canvas.getContext('2d')!;
  const hero = $<HTMLElement>('.hero'), heroBeats = $$<HTMLElement>('.beats p'), hud = $<HTMLElement>('.hud'), shade = $<HTMLElement>('.shade');
  const end = $<HTMLElement>('.end'), phone = $<HTMLElement>('.phone');
  const say = $$<HTMLElement>('.say p'), panels = $$<HTMLElement>('.panel'), spots = $$<HTMLElement>('.spot');
  const lines = $$<SVGLineElement>('.lines line'), ends = $$<SVGCircleElement>('.lines circle');
  const digits = $$<HTMLElement>('.dg i'), lift = $<HTMLElement>('.lift-n'), dept = $<HTMLElement>('.dept');
  const parts = panels.map((el) => ({
    at: [...el.querySelectorAll<HTMLElement>('[data-at]')],
    ty: [...el.querySelectorAll<HTMLElement>('[data-type]')],
    done: Number(el.dataset.done),
  }));
  const beats = panels.map((_, i) => {
    const s = HERO_END + i * (TRAVEL + HOLD);
    return { s, a: s + TRAVEL, e: s + TRAVEL + HOLD };
  });
  section.classList.add('live');

  // The film: a coarse pass first (every 8th frame), then every 2nd, then the
  // rest, six at a time, so the scroll works from the first second.
  const films: Partial<Record<Cut, Film>> = {};
  const cutNow = (): Cut => (isSide() ? 'desktop' : 'mobile');
  // ?casa shows the film in the new house (render/concepts.py --film), beside the current one, to compare;
  // ?casa&ia opens it with the owner's clip made by Gemini Omni (render/omni.py, render/splice.py), with
  // in-between frames (render/tween.py) so a steady scroll doesn't play as a slideshow.
  const q = new URLSearchParams(location.search);
  // &v= tries how the camera gets from one room to the next, for Álvaro to compare (2026-12-30):
  // agua: in-between frames (render/tween.py) at one steady pace; antes: the same pace without them;
  // original: the camera's own speed; corte: a quick fade through black instead of the flight;
  // fundido: the first room dissolves into the next.
  const v = q.get('v') ?? 'agua';
  const steady = v === 'agua' || v === 'antes';
  // ?grua: the crane camera Álvaro picked (2026-12-31: render/concepts.py --cam grua --start quieto --end arriba).
  const dir = q.has('grua') ? '/story/grua-ia-fino' : q.has('casa') ? (q.has('ia') ? (v === 'agua' ? '/story/casa-ia-x4' : '/story/casa-ia') : '/story/casa') : '/story';
  function load(cut: Cut) {
    if (films[cut]) return;
    const f: Film = (films[cut] = { meta: null, imgs: [], ok: [] });
    fetch(`${dir}/${cut}/frames.json`)
      .then((r) => r.json() as Promise<Meta>)
      .then((meta) => {
        f.meta = meta;
        // The paced film's own length of scroll (render/pace.py), over the stylesheet's.
        if (meta.svh && cut === cutNow()) { section.style.height = `${meta.svh}svh`; measure(); onScroll(); }
        const n = meta.p.length, pad = n > 1000 ? 4 : 3, seen = new Set<number>(), order: number[] = [];
        for (const step of [8, 2, 1]) for (let i = 0; i < n; i += step) if (!seen.has(i)) { seen.add(i); order.push(i); }
        let next = 0, busy = 0;
        const pump = () => {
          while (busy < 6 && next < order.length) {
            const i = order[next++], im = new Image();
            busy++;
            im.decoding = 'async';
            im.onload = () => { f.ok[i] = true; busy--; if (films[cutNow()] === f) { refresh(); } pump(); };
            im.onerror = () => { busy--; pump(); };
            im.src = `${dir}/${cut}/f${String(i).padStart(pad, '0')}.webp`;
            f.imgs[i] = im;
          }
        };
        pump();
      })
      .catch(() => { /* the poster stays: the story still plays over it */ });
  }
  const ready = () => { const f = films[cutNow()]; return f?.meta && f.ok[0] ? f : null; };

  /**
   * Draws the frame nearest to p, alone: two frames are never blended, so nothing shows in two places at
   * once (render/scene.py renders frames densely where things move). Returns where each agent's spot is on
   * the screen, as on that frame.
   */
  function drawFilm(f: Film, p: number, alpha = 1) {
    const { p: P, w, h, spots: at } = f.meta!;
    const W = innerWidth, H = innerHeight, dpr = Math.min(devicePixelRatio || 1, 2);
    if (canvas.width !== Math.round(W * dpr) || canvas.height !== Math.round(H * dpr)) {
      canvas.width = Math.round(W * dpr);
      canvas.height = Math.round(H * dpr);
    }
    let k = 0;
    while (k < P.length - 1 && p >= (P[k] + P[k + 1]) / 2) k++;
    const s = Math.max(W / w, H / h), ox = (W - w * s) / 2, oy = (H - h * s) / 2;
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    // The nearest frame that has loaded stands in for one still on its way.
    let a = k;
    for (let d = 0; d < P.length && !f.ok[a]; d++) a = f.ok[k - d] ? k - d : f.ok[k + d] ? k + d : a;
    ctx.globalAlpha = alpha;
    if (f.ok[a]) ctx.drawImage(f.imgs[a], ox, oy, w * s, h * s);
    ctx.globalAlpha = 1;
    return (i: number): [number, number] => {
      const [x, y] = at[a]?.[i] ?? [0.5, 0.5];
      return [ox + x * w * s, oy + y * h * s];
    };
  }

  // The clock rolls its digits and the lift's display changes when the floor does.
  let floorShown = -1;
  function setFloor(i: number) {
    floorShown = i;
    const el = panels[i], d = el.dataset.time!.replace(':', '');
    digits.forEach((c, j) => { c.style.translate = `0 ${-Number(d[j])}em`; });
    lift.textContent = el.dataset.lift!;
    dept.textContent = el.dataset.name!;
  }

  /** Plays one floor's screen up to sub (0 to 1): its pieces come in and its text types itself. */
  function play(i: number, sub: number) {
    const { at, ty, done } = parts[i];
    at.forEach((n) => n.classList.toggle('in', sub >= Number(n.dataset.at)));
    ty.forEach((n) => {
      const [a, b] = n.dataset.type!.split(' ').map(Number);
      const full = n.firstElementChild!.textContent!, now = n.lastElementChild!;
      const k = Math.round(full.length * ramp(sub, a, b));
      if (now.textContent!.length !== k) now.textContent = full.slice(0, k);
      now.classList.toggle('typing', k > 0 && k < full.length);
    });
    panels[i].classList.toggle('done', sub >= done);
  }

  // Layout: side (text left, screen right) on wide screens; stacked (text top, screen bottom) otherwise.
  let side = false, sizes: [number, number][] = [], panelX = 0;
  function measure() {
    const W = innerWidth;
    side = isSide();
    section.classList.toggle('side', side);
    const pad = side ? Math.max(32, (W - 1320) / 2) : 16;
    stage.style.setProperty('--pad', `${pad}px`);
    // Each screen measured with everything shown, so it never needs more room than this.
    panels.forEach((el) => el.classList.add('all'));
    sizes = panels.map((el) => [el.offsetWidth, el.offsetHeight]);
    panels.forEach((el) => el.classList.remove('all'));
    stage.style.setProperty('--say-top', `${hud.offsetTop + hud.offsetHeight + 10}px`);
    panelX = W - pad - 320;
  }

  /** How far through the section the scroll is, 0 to 1. */
  function progress() {
    const r = section.getBoundingClientRect();
    return clamp(-r.top / (section.offsetHeight - innerHeight), 0, 1);
  }

  /** The film's p at scroll share s, through the cut's pace. */
  function pAt(s: number) {
    const m = films[cutNow()]?.meta;
    if (!m?.pace || !steady) return s;
    const { pace, p } = m;
    let lo = 0, hi = pace.length - 1;
    while (hi - lo > 1) { const mid = (lo + hi) >> 1; if (pace[mid] <= s) lo = mid; else hi = mid; }
    const span = pace[hi] - pace[lo];
    return p[lo] + (span > 0 ? (s - pace[lo]) / span : 0) * (p[hi] - p[lo]);
  }

  function draw(p: number) {
    const W = innerWidth, H = innerHeight;
    const f = ready();
    section.classList.toggle('playing', !!f);
    // Until the first frame is in, the lines start from where the agents are in the render's layout.
    let spotAt = (_: number) => [W / 2, H / 2] as [number, number];
    const flight = (v === 'corte' || v === 'fundido') ? beats.find((b) => p > b.s && p < b.a) : undefined;
    if (f && flight) {
      const u = (p - flight.s) / (flight.a - flight.s);
      if (v === 'corte') {
        spotAt = drawFilm(f, u < 0.5 ? flight.s : flight.a);
        ctx.fillStyle = `rgba(0,0,0,${Math.min(1, (1 - Math.abs(2 * u - 1)) * 1.6)})`;
        ctx.fillRect(0, 0, W, H);
      } else {
        const e = u * u * (3 - 2 * u);
        drawFilm(f, flight.s);
        spotAt = drawFilm(f, flight.a, e);
      }
    } else if (f) spotAt = drawFilm(f, p);
    const wide = ramp(p, FINAL[0], FINAL[1]);

    // The hero stays through the opening and says what the film shows: the owner leaving, the dark house,
    // the agents appearing (render/concepts.py's timing); it goes as the camera sets off to the first agent.
    const h = 1 - ramp(p, HERO_END - 0.006, HERO_END + 0.006);
    hero.style.opacity = String(h);
    hero.style.visibility = h ? 'visible' : 'hidden';
    // The lights come on (p .03 to .04) with no line over them; then «…sigue trabajando.», on the lit house,
    // held longer by the scroll (render/pace.py SQUEEZE .040:.044) (Álvaro, 2026-12-31).
    const beat = p < 0.013 ? 0 : p < 0.029 ? 1 : p >= 0.0405 ? 2 : -1;
    heroBeats.forEach((el, i) => { el.style.opacity = i === beat ? '1' : '0'; });
    // The site's bar sits on the film without its band while the film plays.
    document.documentElement.classList.toggle('over-film', p < 1 && section.getBoundingClientRect().bottom > 80);

    const inside = Math.min(ramp(p, beats[0].a - 0.03, beats[0].a), 1 - ramp(p, FINAL[0], FINAL[0] + 0.025));
    hud.style.opacity = shade.style.opacity = String(inside);
    let cur = 0;
    beats.forEach((b, i) => { if (p >= b.s + TRAVEL / 2) cur = i; });
    if (cur !== floorShown) setFloor(cur);

    panels.forEach((el, i) => {
      const b = beats[i], [pw, ph] = sizes[i], [sx, sy] = spotAt(i);
      const leave = i === panels.length - 1 ? ramp(p, FINAL[0], FINAL[0] + 0.02) : ramp(p, b.e, b.e + 0.02);
      const on = f ? Math.min(ramp(p, b.a - 0.025, b.a), 1 - leave) : 0;
      let px: number, py: number, ax: number, ay: number;
      if (side) { px = panelX; py = clamp(sy - ph * 0.3, 84, H - ph - 28); ax = px; ay = clamp(sy, py + 28, py + ph - 28); }
      else { px = (W - pw) / 2; py = H - ph - 12; ax = clamp(sx, px + 28, px + pw - 28); ay = py; }
      el.style.opacity = String(on);
      el.style.transform = `translate3d(${px}px,${py + (1 - on) * 14}px,0)`;
      el.style.visibility = on ? 'visible' : 'hidden';
      if (on > 0) play(i, ramp(p, b.a - 0.005, b.e - 0.02));
      say[i].style.opacity = String(on);
      say[i].style.transform = `translateY(${(1 - on) * 10}px)`;
      // The line draws itself from the agent to its screen.
      const len = Math.hypot(ax - sx, ay - sy), ln = lines[i];
      ln.setAttribute('x1', String(sx)); ln.setAttribute('y1', String(sy));
      ln.setAttribute('x2', String(ax)); ln.setAttribute('y2', String(ay));
      ln.style.strokeDasharray = String(len);
      ln.style.strokeDashoffset = String(len * (1 - on));
      ln.style.opacity = String(on);
      ends[i].setAttribute('cx', String(ax)); ends[i].setAttribute('cy', String(ay));
      ends[i].style.opacity = String(on);
      // In the wide shot each agent keeps a tick with its time.
      const chip = side && f ? wide : 0;
      spots[i].style.transform = `translate3d(${sx}px,${sy}px,0)`;
      spots[i].style.opacity = String(Math.max(on, chip));
      (spots[i].firstElementChild as HTMLElement).style.opacity = String(chip);
    });

    end.style.opacity = String(ramp(p, FINAL[0] + 0.04, FINAL[1]));
    const ph = ramp(p, FINAL[0] + 0.06, FINAL[1] + 0.02);
    phone.style.opacity = String(ph);
    phone.style.transform = `translateX(${(1 - ph) * 60}px)`;
    phone.style.visibility = ph ? 'visible' : 'hidden';
  }

  // The scroll sets the target; the picture follows it with a little easing, the same at 60 Hz and 120 Hz.
  let target = 0, shown = 0, raf = 0, last = 0;
  const tick = (now: number) => {
    const dt = last ? Math.min(now - last, 100) : 16;
    last = now;
    shown += (target - shown) * (1 - Math.exp(-dt / 90));
    if (Math.abs(target - shown) < 0.00005) shown = target;
    draw(pAt(shown));
    if (shown === target) { raf = 0; last = 0; } else raf = requestAnimationFrame(tick);
  };
  const onScroll = () => { target = progress(); if (!raf) raf = requestAnimationFrame(tick); };
  const refresh = () => draw(pAt(shown));

  // The play button scrolls the section at one steady speed; any wheel, touch or key of the visitor's stops it.
  const playBtn = section.querySelector<HTMLButtonElement>('.play')!;
  // Speeds in screen heights per second, so a stretch of film made shorter (render/pace.py SQUEEZE) also plays
  // shorter: the opening (the owner leaves, the building lights up) calm, the agents faster (Álvaro, 2026-12-31).
  const SPEED = 0.214, SPEED_AGENTS = 0.333, OPENING_END = 0.05; // OPENING_END: render/scene.py HERO_END
  let playing = 0, from = 0, pos = 0;
  const setPlaying = (on: boolean) => {
    playBtn.setAttribute('aria-pressed', String(on));
    playBtn.setAttribute('aria-label', (on ? playBtn.dataset.pause : playBtn.dataset.play)!);
    if (!on) { cancelAnimationFrame(playing); playing = 0; }
  };
  const roll = (now: number) => {
    const top = section.offsetTop, span = section.offsetHeight - innerHeight;
    if (!from) from = now;
    // Its own position, not scrollY: the browser rounds scrollY, which would lose most of a step at 120 Hz.
    const opening = pAt(Math.max(0, pos - top) / span) < OPENING_END;
    pos += innerHeight * (opening ? SPEED : SPEED_AGENTS) * Math.min(now - from, 100) / 1000;
    from = now;
    // 'instant': the page's smooth scroll (Base.astro) would restart a glide on every step and never move.
    scrollTo({ top: Math.min(pos, top + span), behavior: 'instant' });
    if (pos >= top + span) { setPlaying(false); return; }
    playing = requestAnimationFrame(roll);
  };
  playBtn.addEventListener('click', () => {
    if (playing) { setPlaying(false); return; }
    const top = section.offsetTop, span = section.offsetHeight - innerHeight;
    if (scrollY < top || scrollY >= top + span - 2) scrollTo({ top, behavior: 'instant' });
    pos = scrollY;
    from = 0;
    setPlaying(true);
    playing = requestAnimationFrame(roll);
  });
  for (const e of ['wheel', 'touchstart', 'keydown'] as const)
    addEventListener(e, (ev) => { if (playing && !(e === 'keydown' && (ev.target as Element) === playBtn)) setPlaying(false); }, { passive: true });

  addEventListener('scroll', onScroll, { passive: true });
  addEventListener('resize', () => { measure(); load(cutNow()); refresh(); onScroll(); });
  measure();
  load(cutNow());
  setFloor(0);
  target = shown = progress();
  refresh();
  document.fonts?.ready.then(() => { measure(); refresh(); });
}
