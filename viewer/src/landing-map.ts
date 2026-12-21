// Landing map (brief 96): projection and layout. Pure functions, no DOM. The same `project` places the outline and the dots.
// Layout in short: the map rectangle is the largest one that leaves at least n free card cells around it (a grid of cells). The n
// free cells nearest to the map take the cards. Cards go to cells by angle (best cyclic shift), then a swap pass lowers crossings,
// lines over cards, lines over dots and the total line length. No random number: the same input gives the same output.

export const COS_LAT = Math.cos((46 * Math.PI) / 180);

/** Equirectangular projection with the cosine of latitude 46 degrees. Unit: degrees of latitude; y grows to the south. */
export function project(lon: number, lat: number): [number, number] {
  return [lon * COS_LAT, -lat];
}

export interface Rect { x: number; y: number; w: number; h: number }
export interface MapDot { id: string; lon: number; lat: number }
export interface MapOptions {
  width: number; // container width, px
  cardW: number;
  cardH: number;
  gap: number;
  dots: MapDot[];
  bounds: [number, number][]; // extra lon/lat points that the map rectangle must hold (the outline corners)
  pad?: number; // inner padding of the map rectangle, px
  minDot?: number; // least distance between two dots, px
  rows?: number; // least number of card rows (the container height); more rows are added when the cards do not fit
}
export interface MapLayout {
  height: number;
  map: Rect;
  dots: { id: string; x: number; y: number }[];
  cards: { id: string; x: number; y: number }[]; // top left corner; size is cardW x cardH
  leaders: { id: string; x1: number; y1: number; x2: number; y2: number }[];
  /** Maps lon/lat to px in the container. */
  toPx: (lon: number, lat: number) => [number, number];
}

type P = [number, number];

const clamp = (v: number, a: number, b: number) => Math.max(a, Math.min(b, v));
const hit = (a: Rect, b: Rect) => a.x < b.x + b.w && b.x < a.x + a.w && a.y < b.y + b.h && b.y < a.y + a.h;

/** Segments p1-p2 and p3-p4 cross in their interiors. */
export function segCross(p1: P, p2: P, p3: P, p4: P): boolean {
  const o = (a: P, b: P, c: P) => (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]);
  const d1 = o(p3, p4, p1), d2 = o(p3, p4, p2), d3 = o(p1, p2, p3), d4 = o(p1, p2, p4);
  return d1 * d2 < 0 && d3 * d4 < 0;
}

/** The segment passes through the rectangle (Liang-Barsky). */
export function segHitsRect(a: P, b: P, r: Rect): boolean {
  let t0 = 0, t1 = 1;
  const dx = b[0] - a[0], dy = b[1] - a[1];
  const tests: [number, number][] = [[-dx, a[0] - r.x], [dx, r.x + r.w - a[0]], [-dy, a[1] - r.y], [dy, r.y + r.h - a[1]]];
  for (const [p, q] of tests) {
    if (p === 0) { if (q < 0) return false; continue; }
    const t = q / p;
    if (p < 0) { if (t > t1) return false; if (t > t0) t0 = t; } else { if (t < t0) return false; if (t < t1) t1 = t; }
  }
  return t0 < t1;
}

function distToSeg(p: P, a: P, b: P): number {
  const dx = b[0] - a[0], dy = b[1] - a[1];
  const l2 = dx * dx + dy * dy;
  const t = l2 === 0 ? 0 : clamp(((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / l2, 0, 1);
  return Math.hypot(p[0] - (a[0] + t * dx), p[1] - (a[1] + t * dy));
}

/** The point of the rectangle nearest to p. */
const nearest = (p: P, r: Rect): P => [clamp(p[0], r.x, r.x + r.w), clamp(p[1], r.y, r.y + r.h)];

/** Free card cells for a map rectangle: the grid cells that do not touch it. */
function freeCells(W: number, H: number, o: MapOptions, map: Rect): Rect[] {
  const { cardW: cw, cardH: ch, gap: g } = o;
  const cols = Math.max(1, Math.floor((W + g) / (cw + g)));
  const rows = Math.max(1, Math.floor((H + g) / (ch + g)));
  const x0 = (W - (cols * (cw + g) - g)) / 2;
  const keep: Rect = { x: map.x - 8, y: map.y - 8, w: map.w + 16, h: map.h + 16 };
  const cells: Rect[] = [];
  for (let r = 0; r < rows; r++) for (let c = 0; c < cols; c++) {
    const cell = { x: x0 + c * (cw + g), y: r * (ch + g), w: cw, h: ch };
    if (!hit(cell, keep)) cells.push(cell);
  }
  return cells;
}

export function layoutMap(o: MapOptions): MapLayout {
  const n = o.dots.length;
  const pad = o.pad ?? 8;
  const minDot = o.minDot ?? 10;
  const W = o.width;
  // Projected bounding box of the outline and the dots.
  const pts: P[] = [...o.bounds, ...o.dots.map((d): P => [d.lon, d.lat])].map(([lo, la]) => project(lo, la));
  const bx0 = Math.min(...pts.map((p) => p[0])), bx1 = Math.max(...pts.map((p) => p[0]));
  const by0 = Math.min(...pts.map((p) => p[1])), by1 = Math.max(...pts.map((p) => p[1]));
  const aspect = Math.max(1e-6, (bx1 - bx0) / Math.max(1e-6, by1 - by0));
  const rowH = o.cardH + o.gap;

  // The container height, then the largest map that leaves n free cells.
  let rows = Math.max(3, o.rows ?? Math.floor((W * 0.56 + o.gap) / rowH));
  let H = 0, map: Rect = { x: 0, y: 0, w: 0, h: 0 }, cells: Rect[] = [];
  for (let guard = 0; guard < 60; guard++, rows++) {
    H = rows * rowH - o.gap;
    let found = false;
    for (let mh = H; mh >= 80; mh -= 6) {
      const mw = mh * aspect;
      if (mw > W) continue;
      const m = { x: (W - mw) / 2, y: (H - mh) / 2, w: mw, h: mh };
      const c = freeCells(W, H, o, m);
      if (c.length >= n) { map = m; cells = c; found = true; break; }
    }
    if (found) break;
  }
  const scale = Math.min((map.w - 2 * pad) / (bx1 - bx0 || 1), (map.h - 2 * pad) / (by1 - by0 || 1));
  const ox = map.x + (map.w - (bx1 - bx0) * scale) / 2, oy = map.y + (map.h - (by1 - by0) * scale) / 2;
  const toPx = (lon: number, lat: number): P => { const [x, y] = project(lon, lat); return [ox + (x - bx0) * scale, oy + (y - by0) * scale]; };

  // Dots: the projected positions, with a small push between dots that are nearer than minDot (Mamaia and Constanta are 8 km apart).
  const dp: P[] = o.dots.map((d) => toPx(d.lon, d.lat));
  for (let it = 0; it < 12; it++) {
    for (let i = 0; i < n; i++) for (let j = i + 1; j < n; j++) {
      const dx = dp[j]![0] - dp[i]![0], dy = dp[j]![1] - dp[i]![1];
      const d = Math.hypot(dx, dy);
      if (d >= minDot) continue;
      const [ux, uy] = d < 1e-6 ? [1, 0] : [dx / d, dy / d];
      const push = (minDot - d) / 2;
      dp[i] = [dp[i]![0] - ux * push, dp[i]![1] - uy * push];
      dp[j] = [dp[j]![0] + ux * push, dp[j]![1] + uy * push];
    }
  }

  // The n free cells nearest to the map (normalised Chebyshev distance), then in order of angle round the map centre.
  const mc: P = [map.x + map.w / 2, map.y + map.h / 2];
  const key = (c: Rect) => Math.max(Math.abs(c.x + c.w / 2 - mc[0]) / (map.w / 2), Math.abs(c.y + c.h / 2 - mc[1]) / (map.h / 2));
  const slots = cells.map((c, i) => ({ c, i, k: key(c) })).sort((a, b) => a.k - b.k || a.i - b.i).slice(0, n).map((s) => s.c);
  const ang = (x: number, y: number, cx: number, cy: number) => Math.atan2(y - cy, x - cx);
  const slotOrder = slots.map((_s, i) => i).sort((a, b) => ang(slots[a]!.x + slots[a]!.w / 2, slots[a]!.y + slots[a]!.h / 2, mc[0], mc[1]) - ang(slots[b]!.x + slots[b]!.w / 2, slots[b]!.y + slots[b]!.h / 2, mc[0], mc[1]) || a - b);
  const dc: P = [dp.reduce((s, p) => s + p[0], 0) / (n || 1), dp.reduce((s, p) => s + p[1], 0) / (n || 1)];
  const dotOrder = dp.map((_p, i) => i).sort((a, b) => ang(dp[a]![0], dp[a]![1], dc[0], dc[1]) - ang(dp[b]![0], dp[b]![1], dc[0], dc[1]) || a - b);

  const end = (d: number, s: number): P => nearest(dp[d]!, slots[s]!);
  const total = (as: number[]): number => as.reduce((t, s, d) => t + Math.hypot(end(d, s)[0] - dp[d]![0], end(d, s)[1] - dp[d]![1]), 0);
  // Initial assignment: the cyclic shift with the least total length.
  let assign: number[] = new Array(n).fill(0);
  let bestLen = Infinity;
  for (let sh = 0; sh < n; sh++) {
    const as = new Array(n).fill(0);
    dotOrder.forEach((d, k) => { as[d] = slotOrder[(k + sh) % n]; });
    const l = total(as);
    if (l < bestLen - 1e-9) { bestLen = l; assign = as; }
  }
  // Swap pass.
  const cost = (as: number[]): number => {
    const seg = as.map((s, d): [P, P] => [dp[d]!, end(d, s)]);
    let c = total(as);
    for (let i = 0; i < n; i++) {
      for (let j = i + 1; j < n; j++) if (segCross(seg[i]![0], seg[i]![1], seg[j]![0], seg[j]![1])) c += 1000;
      for (let j = 0; j < n; j++) {
        if (j === i) continue;
        const r = slots[as[j]!]!;
        if (segHitsRect(seg[i]![0], seg[i]![1], { x: r.x + 1, y: r.y + 1, w: r.w - 2, h: r.h - 2 })) c += 1000;
        if (distToSeg(dp[j]!, seg[i]![0], seg[i]![1]) < 6) c += 300;
      }
    }
    return c;
  };
  let cur = cost(assign);
  for (let pass = 0; pass < 40; pass++) {
    let improved = false;
    for (let i = 0; i < n; i++) for (let j = i + 1; j < n; j++) {
      const t = assign.slice();
      const ti = t[i]!; t[i] = t[j]!; t[j] = ti;
      const c = cost(t);
      if (c < cur - 1e-9) { assign = t; cur = c; improved = true; }
    }
    if (!improved) break;
  }

  return {
    height: H,
    map,
    dots: o.dots.map((d, i) => ({ id: d.id, x: dp[i]![0], y: dp[i]![1] })),
    cards: o.dots.map((d, i) => ({ id: d.id, x: slots[assign[i]!]!.x, y: slots[assign[i]!]!.y })),
    leaders: o.dots.map((d, i) => { const e = end(i, assign[i]!); return { id: d.id, x1: dp[i]![0], y1: dp[i]![1], x2: e[0], y2: e[1] }; }),
    toPx,
  };
}

/** Place of a town from its manifest: the origin of the scene. */
export function placeOf(m: { origin?: { lon?: unknown; lat?: unknown } } | null): { lon: number; lat: number } | null {
  const lon = m?.origin?.lon, lat = m?.origin?.lat;
  return typeof lon === 'number' && typeof lat === 'number' && Number.isFinite(lon) && Number.isFinite(lat) ? { lon, lat } : null;
}

/** SVG path of the outline rings. */
export function outlinePath(rings: number[][][], toPx: (lon: number, lat: number) => [number, number]): string {
  return rings.map((r) => 'M' + r.map(([lo, la]) => toPx(lo!, la!).map((v) => v.toFixed(1)).join(',')).join('L') + 'Z').join('');
}
