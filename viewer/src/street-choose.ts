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

/** At most this share of a name's box may lie over a drawn object (brief 146). */
export const MAX_COVER = 0.02;

/** The share of a box that lies over a drawn object, from a mask of the screen (`scale` mask pixels for one screen pixel, 0 is free ground):
 *  samples over the whole box, its edges and corners too, at most one mask pixel apart. Samples outside the screen do not count. */
export function coverShare(mask: { data: ArrayLike<number>; w: number; h: number; scale: number }, box: Box): number {
  const a = (box.angle * Math.PI) / 180;
  const cos = Math.cos(a), sin = Math.sin(a);
  const nu = Math.ceil(box.w * mask.scale), nv = Math.ceil(box.h * mask.scale);
  let n = 0, hit = 0;
  for (let j = 0; j <= nv; j++) {
    const v = (j / nv - 0.5) * box.h;
    for (let i = 0; i <= nu; i++) {
      const u = (i / nu - 0.5) * box.w;
      const x = Math.floor((box.x + u * cos - v * sin) * mask.scale);
      const y = Math.floor((box.y + u * sin + v * cos) * mask.scale);
      if (x < 0 || y < 0 || x >= mask.w || y >= mask.h) continue;
      n++;
      if (mask.data[y * mask.w + x]) hit++;
    }
  }
  return n ? hit / n : 0;
}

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
export function tries(s0: number, s1: number, w: number, max = 25): number[] {
  if (s1 - s0 < w) return [];
  const mid = (s0 + s1) / 2;
  const step = Math.max(24, w * 0.25);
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
