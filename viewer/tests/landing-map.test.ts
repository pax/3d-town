import { describe, expect, it } from 'vitest';
import { COS_LAT, layoutMap, outlinePath, placeOf, project, segCross, type MapDot } from '../src/landing-map';

// Origins of the 16 places of index.json (manifest.json, origin).
const REAL: MapDot[] = [
  ['brasov', 25.589, 45.642], ['sibiu', 24.151778, 45.79669], ['oradea', 21.928941, 47.054732], ['sighisoara', 24.7919, 46.2193],
  ['cluj', 23.5898, 46.76979], ['constanta', 28.65853, 44.17414], ['mamaia', 28.62696, 44.24929], ['iasi', 27.58029, 47.16645],
  ['timisoara', 21.22924, 45.75707], ['ploiesti', 26.01824, 44.9424], ['rasnov', 25.4661, 45.5903], ['hunedoara', 22.896, 45.7517],
  ['alba-iulia', 23.5699, 46.0667], ['fagaras', 24.9709, 45.845], ['viscri', 25.094, 46.0554], ['poiana-brasov', 25.558, 45.58],
].map(([id, lon, lat]) => ({ id: id as string, lon: lon as number, lat: lat as number }));
const BOUNDS: [number, number][] = [[20.26, 43.62], [29.72, 48.27]];

function synthetic(n: number): MapDot[] { // a fixed generator: the same list in each run
  let s = 12345;
  const rnd = () => (s = (s * 1103515245 + 12345) % 2147483648) / 2147483648;
  return Array.from({ length: n }, (_, i) => ({ id: `s${i}`, lon: 20.3 + rnd() * 9.4, lat: 43.7 + rnd() * 4.5 }));
}
const run = (dots: MapDot[], width = 1240) => layoutMap({ width, cardW: 132, cardH: 128, gap: 10, dots, bounds: BOUNDS });

describe('project', () => {
  it('shrinks longitude by the cosine of 46 degrees and puts north up', () => {
    const [x0, y0] = project(20, 45), [x1, y1] = project(21, 46);
    expect(x1 - x0).toBeCloseTo(COS_LAT, 10);
    expect(y1 - y0).toBeCloseTo(-1, 10);
  });
});

describe('layoutMap', () => {
  const overlap = (a: { x: number; y: number }, b: { x: number; y: number }) => Math.abs(a.x - b.x) < 132 && Math.abs(a.y - b.y) < 128;
  for (const [name, dots, width] of [['16 real places', REAL, 1240], ['16 real places at 1024', REAL, 990], ['30 synthetic places', synthetic(30), 1240], ['30 synthetic places at 1360', synthetic(30), 1360]] as const) {
    it(`${name}: no card overlaps another, none covers a dot, all lie inside the container`, () => {
      const L = run(dots, width);
      expect(L.cards).toHaveLength(dots.length);
      for (let i = 0; i < L.cards.length; i++) {
        const c = L.cards[i]!;
        expect(c.x).toBeGreaterThanOrEqual(0);
        expect(c.x + 132).toBeLessThanOrEqual(width + 0.5);
        expect(c.y + 128).toBeLessThanOrEqual(L.height + 0.5);
        for (let j = i + 1; j < L.cards.length; j++) expect(overlap(c, L.cards[j]!)).toBe(false);
        for (const d of L.dots) expect(d.x >= c.x && d.x <= c.x + 132 && d.y >= c.y && d.y <= c.y + 128).toBe(false);
      }
    });
  }
  it('is stable: two runs give the same layout', () => {
    expect(JSON.stringify(run(REAL, 1240), (k, v) => (k === 'toPx' ? undefined : v))).toBe(JSON.stringify(run(REAL, 1240), (k, v) => (k === 'toPx' ? undefined : v)));
  });
  it('keeps the dots of Mamaia and Constanta apart and the 16 leader lines uncrossed', () => {
    const L = run(REAL, 1240);
    const m = L.dots.find((d) => d.id === 'mamaia')!, c = L.dots.find((d) => d.id === 'constanta')!;
    expect(Math.hypot(m.x - c.x, m.y - c.y)).toBeGreaterThanOrEqual(9.9);
    let crossings = 0;
    for (let i = 0; i < L.leaders.length; i++) for (let j = i + 1; j < L.leaders.length; j++) {
      const a = L.leaders[i]!, b = L.leaders[j]!;
      if (segCross([a.x1, a.y1], [a.x2, a.y2], [b.x1, b.y1], [b.x2, b.y2])) crossings++;
    }
    expect(crossings).toBe(0);
  });
  it('handles one place and none', () => {
    expect(run([REAL[0]!]).cards).toHaveLength(1);
    expect(run([]).cards).toHaveLength(0);
  });
});

describe('placeOf and outlinePath', () => {
  it('reads the origin and refuses a manifest without it', () => {
    expect(placeOf({ origin: { lon: 25.5, lat: 45.6 } })).toEqual({ lon: 25.5, lat: 45.6 });
    expect(placeOf({})).toBeNull();
    expect(placeOf(null)).toBeNull();
    expect(placeOf({ origin: { lon: 'x', lat: 1 } })).toBeNull();
  });
  it('writes one closed subpath for each ring', () => {
    expect(outlinePath([[[0, 0], [1, 0], [1, 1]]], (a, b) => [a, b])).toBe('M0.0,0.0L1.0,0.0L1.0,1.0Z');
  });
});
