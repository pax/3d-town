// Brief 143: the choice of the street names, without the DOM and without three.js (contract v2.63).

export interface Street { name: string; class: 1 | 2 | 3; lines: number[][] }
export interface StreetsFile { schema: 1; streets: Street[] }

/** A class shows when the screen scale is at most this many metres for one pixel (chosen from pictures, brief 143). */
export const MAX_MPP: Record<Street['class'], number> = { 1: 7, 2: 3, 3: 1.3 };
/** The same name again only after this many pixels. */
export const REPEAT_PX = 400;
/** Free space between two names, and between a name and another object. */
export const GAP_PX = 10;
/** The street may leave the straight line under its name by this many pixels. */
export const BEND_PX = 3;
export const MAX_NAMES = 40;
/** A phone screen holds fewer names than a desktop. */
export const maxNames = (w: number, h: number): number => Math.max(8, Math.min(MAX_NAMES, Math.round((w * h) / 30000)));

/** A box on the screen: centre, size, angle in degrees. */
export interface Box { x: number; y: number; w: number; h: number; angle: number }

/** The band of the letters (x-height to capitals) as a share of the line height, which is 1.2 x the font size (brief 146). */
export const BAND = 0.58 * 1.2;
/** Limits of a name, as shares of its band: buildings, landmarks, walls and bridges; tree crowns. */
export const MAX_HARD = 0.1;
export const MAX_TREE = 0.35;
/** A piece of a building over the band may be about one letter long: this share of the font size. */
export const MAX_RUN = 0.7;
/** The choice reads a mask at half resolution: it keeps a margin under the limits. */
export const CHOICE: Limits = { hard: 0.07, tree: 0.32, run: 0.6, column: 0.15, mid: 0.3 };
/** `column`: a column of the band is part of a piece when more than this share of it lies under a building. */
export interface Limits { hard: number; tree: number; run: number; column: number; mid: number }
export const LIMITS: Limits = { hard: MAX_HARD, tree: MAX_TREE, run: MAX_RUN, column: 0.25, mid: 0.5 };
/** A building counts this much more than a tree in the choice between two places. */
const HARD_WEIGHT = 6;

/** What lies over the band of a name. `hard`, `tree`: shares of the band; `run`: the longest piece of a building (pixels along the text);
 *  `mid`: a building lies under the middle third of a word (more than half of the band's height there, not a graze at one edge). */
export interface Cover { hard: number; tree: number; run: number; mid: boolean }

/** The cover of a band (centre, text width, band height, angle), from a mask of the screen (`scale` mask pixels for one screen pixel).
 *  Mask values: 0 free ground, 1 building, 2 landmark, 3 tree, 4 town wall, 5 bridge or pier. `deck`: the street runs on a bridge, so the
 *  bridge is its ground. `words`: the start and the end of each word, from the start of the text. Samples outside the screen do not count. */
export function bandCover(mask: { data: ArrayLike<number>; w: number; h: number; scale: number }, box: Box, words: [number, number][] = [], deck = false, limits: Limits = LIMITS, stop?: Limits): Cover {
  const a = (box.angle * Math.PI) / 180;
  const cos = Math.cos(a), sin = Math.sin(a);
  const nu = Math.max(1, Math.round(box.w * mask.scale)), nv = Math.max(2, Math.round(box.h * mask.scale));
  let n = 0, hard = 0, tree = 0, run = 0, longest = 0, mid = false;
  for (let i = 0; i < nu; i++) {
    const u = ((i + 0.5) / nu - 0.5) * box.w;
    let column = 0, seen = 0;
    for (let j = 0; j < nv; j++) {
      const v = ((j + 0.5) / nv - 0.5) * box.h;
      const x = Math.floor((box.x + u * cos - v * sin) * mask.scale);
      const y = Math.floor((box.y + u * sin + v * cos) * mask.scale);
      if (x < 0 || y < 0 || x >= mask.w || y >= mask.h) continue;
      const k = mask.data[y * mask.w + x]!;
      seen++;
      if (k === 3) tree++;
      else if (k && !(deck && k === 5)) column++;
    }
    n += seen;
    hard += column;
    // far over the limits: no need to read the rest (the shares are then of the part that was read, over the limit)
    if (stop && (hard > stop.hard * nu * nv || tree > stop.tree * nu * nv)) return { hard: hard / (nu * nv), tree: tree / (nu * nv), run: 0, mid };
    // a column counts for a piece when more than a graze at one edge lies over it
    const covered = column > seen * limits.column;
    run = covered ? run + 1 : 0;
    longest = Math.max(longest, run);
    if (column > seen * limits.mid && words.some(([w0, w1]) => Math.abs(u + box.w / 2 - (w0 + w1) / 2) <= (w1 - w0) / 6)) mid = true;
  }
  return { hard: n ? hard / n : 0, tree: n ? tree / n : 0, run: (longest * box.w) / nu, mid };
}

/** True when a name of font size `px` may lie there. */
export const fits = (c: Cover, px: number, limits: Limits = LIMITS): boolean => c.hard <= limits.hard && c.tree <= limits.tree && c.run <= limits.run * px && !c.mid;
/** The order of the places that fit: the lowest first. */
export const coverScore = (c: Cover): number => c.hard * HARD_WEIGHT + c.tree;

/** The angle of the text for a street direction on the screen: never upside down. `prev`: the angle of the last frame; a street that is near
 *  the vertical keeps its reading direction until it is 5° past it. */
export function readable(dx: number, dy: number, prev?: number): number {
  let a = (Math.atan2(dy, dx) * 180) / Math.PI;
  if (a > 90) a -= 180;
  else if (a <= -90) a += 180;
  if (prev !== undefined && Math.abs(a - prev) > 180 - 10 && Math.abs(a) > 85) a -= Math.sign(a) * 180;
  return a;
}

/** True when two boxes meet (separating axes). `gap` is the free space that they need. */
export function overlaps(a: Box, b: Box, gap = 0): boolean {
  const axes = (c: Box): [number, number][] => {
    const r = (c.angle * Math.PI) / 180;
    return [[Math.cos(r), Math.sin(r)], [-Math.sin(r), Math.cos(r)]];
  };
  const reach = (c: Box, [ux, uy]: [number, number]): number => {
    const [[ax, ay], [bx, by]] = axes(c) as [[number, number], [number, number]];
    return (c.w / 2) * Math.abs(ax * ux + ay * uy) + (c.h / 2) * Math.abs(bx * ux + by * uy);
  };
  for (const axis of [...axes(a), ...axes(b)]) {
    const d = Math.abs((b.x - a.x) * axis[0] + (b.y - a.y) * axis[1]);
    if (d >= reach(a, axis) + reach(b, axis) + gap) return false;
  }
  return true;
}

/** Cumulative lengths of a polyline [x, y, x, y, …]. */
export function arcs(p: ArrayLike<number>): Float64Array {
  const out = new Float64Array(p.length / 2);
  for (let i = 1; i < out.length; i++) out[i] = out[i - 1]! + Math.hypot(p[2 * i]! - p[2 * i - 2]!, p[2 * i + 1]! - p[2 * i - 1]!);
  return out;
}

/** The segment and the fraction in it at the arc length `s`. */
export function locate(cum: ArrayLike<number>, s: number): [number, number] {
  let lo = 0;
  let hi = cum.length - 1;
  while (hi - lo > 1) {
    const m = (lo + hi) >> 1;
    if (cum[m]! <= s) lo = m;
    else hi = m;
  }
  const d = cum[hi]! - cum[lo]!;
  return [lo, d > 0 ? Math.min(1, Math.max(0, (s - cum[lo]!) / d)) : 0];
}

export function pointAt(p: ArrayLike<number>, cum: ArrayLike<number>, s: number): [number, number] {
  const [i, t] = locate(cum, s);
  return [p[2 * i]! + (p[2 * i + 2]! - p[2 * i]!) * t, p[2 * i + 1]! + (p[2 * i + 3]! - p[2 * i + 1]!) * t];
}

/** The straight part of a screen polyline that holds a text of length `w` centred at the arc length `s`: its two ends, or null when
 *  the line is too short there or bends more than `bend` pixels away from the chord. */
export function straightRun(p: ArrayLike<number>, cum: ArrayLike<number>, s: number, w: number, bend = BEND_PX): [[number, number], [number, number]] | null {
  const s0 = s - w / 2;
  const s1 = s + w / 2;
  const total = cum[cum.length - 1]!;
  if (s0 < 0 || s1 > total) return null;
  const a = pointAt(p, cum, s0);
  const b = pointAt(p, cum, s1);
  const dx = b[0] - a[0];
  const dy = b[1] - a[1];
  const chord = Math.hypot(dx, dy);
  if (chord < w * 0.97) return null;
  const [first] = locate(cum, s0);
  for (let i = first + 1; i < cum.length && cum[i]! < s1; i++) {
    if (Math.abs((p[2 * i]! - a[0]) * dy - (p[2 * i + 1]! - a[1]) * dx) / chord > bend) return null;
  }
  return [a, b];
}

/** Places to try along a visible stretch [s0, s1] of a line, the middle first. */
export function tries(s0: number, s1: number, w: number, max = 41): number[] {
  if (s1 - s0 < w) return [];
  const mid = (s0 + s1) / 2;
  const step = Math.max(16, w * 0.15);
  const half = (s1 - s0 - w) / 2;
  const out = [mid];
  for (let k = 1; out.length < max && k * step <= half + step; k++) {
    const d = Math.min(k * step, half);
    out.push(mid - d);
    if (out.length < max) out.push(mid + d);
    if (d === half) break;
  }
  return out;
}
