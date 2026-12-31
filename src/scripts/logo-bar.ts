import parts from '../../brand/logo/parts.json';

/** The bar of the ff and the tail it runs on into, as SVG path data: `bartail` in brand/logo/draw.py, with
 *  `phase` (radians) making the wave travel. At 0, and at every whole turn, it is the still logo. */
export function bar(phase: number): string {
  const { barStart: start, barEnd, stemEnd } = parts;
  const swing = 30, half = 60, steps = 110;
  const end = barEnd + 300, turn = (3 * Math.PI) / (barEnd - start);
  const middle = (x: number) => {
    const out = Math.max(0, (x - stemEnd) / (end - stemEnd));
    return 303 - (swing + 34 * out) * Math.sin((x - start) * turn * (1 - 0.12 * out) + Math.PI - phase);
  };
  const top: string[] = [], bottom: string[] = [];
  for (let i = 0; i <= steps; i++) {
    const x = start + ((end - start) * i) / steps;
    const slope = (middle(x + 1) - middle(x - 1)) / 2, length = Math.hypot(1, slope);
    const h = half * Math.sin((Math.min(1, (end - x) / 470) * Math.PI) / 2);
    const dx = (slope / length) * h, dy = h / length;
    top.push(`${(x + dx).toFixed(1)} ${(middle(x) - dy).toFixed(1)}`);
    bottom.unshift(`${(x - dx).toFixed(1)} ${(middle(x) + dy).toFixed(1)}`);
  }
  const cap = `M${start - half} ${middle(start).toFixed(1)}a${half} ${half} 0 1 1 ${2 * half} 0a${half} ${half} 0 1 1 ${-2 * half} 0Z`;
  return `M${top.join('L')}L${bottom.join('L')}Z${cap}`;
}
