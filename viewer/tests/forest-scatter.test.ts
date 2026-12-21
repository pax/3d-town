import { describe, expect, it } from 'vitest';
import { GOLDEN_HASH, hash32, scatterTile, type ForestRule, type Tris } from '../src/forest-scatter';

const RULE: ForestRule = { mode: 'viewer', spacing_m: 14, seed: 1, cap_per_tile: 6000 };

/** A flat rectangle (x0..x1, z0..z1) at height y as two triangles. */
const rect = (x0: number, z0: number, x1: number, z1: number, y = 100): Tris => ({ pos: [x0, y, z0, x1, y, z0, x1, y, z1, x0, y, z0, x1, y, z1, x0, y, z1], index: null });
const empty = { roads: [], water: [], pistes: [], buildings: [] };

describe('forest scatter rule (scene contract v2.37)', () => {
  it('has the same hash as the pipeline', () => {
    for (const [a, b, k, seed, want] of GOLDEN_HASH) expect(hash32(a, b, k, seed)).toBe(want);
  });

  it('puts trees on the wooded ground only, on the ground, in the size ranges', () => {
    const s = scatterTile([0, 0, 200, 200], { forest: [rect(0, 0, 100, 200, 120)], ...empty }, RULE);
    expect(s.count).toBeGreaterThan(85);
    expect(s.count).toBeLessThan(115); // 100 m x 200 m at one tree for 14 m x 14 m: 102
    for (let n = 0; n < s.count; n++) {
      expect(s.trans[3 * n]!).toBeLessThan(100);
      expect(s.trans[3 * n + 1]!).toBeCloseTo(120 - 0.35, 4);
      expect(s.scale[3 * n]!).toBeGreaterThanOrEqual(2.6);
      expect(s.scale[3 * n]!).toBeLessThanOrEqual(3.8);
      expect(s.scale[3 * n + 1]!).toBeGreaterThanOrEqual(7);
      expect(s.scale[3 * n + 1]!).toBeLessThanOrEqual(12);
    }
  });

  it('leaves out the ground that a piste band, a road, water and a building cover, with their margin', () => {
    const wood = { forest: [rect(0, 0, 200, 200)] };
    const all = scatterTile([0, 0, 200, 200], { ...wood, ...empty }, RULE);
    const cut = scatterTile([0, 0, 200, 200], { ...wood, ...empty, pistes: [rect(90, 0, 110, 200)], roads: [rect(0, 40, 200, 44)], water: [rect(150, 150, 190, 190)], buildings: [rect(20, 100, 40, 120)] }, RULE);
    expect(cut.count).toBeLessThan(all.count);
    for (let n = 0; n < cut.count; n++) {
      const x = cut.trans[3 * n]!, z = cut.trans[3 * n + 2]!;
      expect(x < 88 || x > 112).toBe(true); // a band of 20 m and a margin of 2 m
      expect(z < 38 || z > 46).toBe(true);
      expect(x < 150 || x > 190 || z < 150 || z > 190).toBe(true);
      expect(x < 18 || x > 42 || z < 98 || z > 122).toBe(true);
    }
  });

  it('does not depend on the tiling: two tiles hold what one tile holds, and no tree stands twice', () => {
    const wood = { forest: [rect(0, 0, 200, 200)], ...empty };
    const whole = scatterTile([0, 0, 200, 200], wood, RULE);
    const left = scatterTile([0, 0, 100, 200], wood, RULE), right = scatterTile([100, 0, 200, 200], wood, RULE);
    expect(left.count + right.count).toBe(whole.count);
    const key = (s: { trans: Float32Array; count: number }): string[] => Array.from({ length: s.count }, (_, n) => `${s.trans[3 * n]},${s.trans[3 * n + 2]}`).sort();
    expect([...key(left), ...key(right)].sort()).toEqual(key(whole));
  });

  it('keeps at most the cap, the lowest ranks, and builds the same trees twice', () => {
    const wood = { forest: [rect(0, 0, 400, 400)], ...empty };
    const free = scatterTile([0, 0, 400, 400], wood, RULE);
    const capped = scatterTile([0, 0, 400, 400], wood, { ...RULE, cap_per_tile: 100 });
    expect(free.count).toBeGreaterThan(500);
    expect(capped.count).toBe(100);
    const again = scatterTile([0, 0, 400, 400], wood, { ...RULE, cap_per_tile: 100 });
    expect(Array.from(again.trans)).toEqual(Array.from(capped.trans));
    const set = new Set(Array.from({ length: free.count }, (_, n) => `${free.trans[3 * n]},${free.trans[3 * n + 2]}`));
    for (let n = 0; n < capped.count; n++) expect(set.has(`${capped.trans[3 * n]},${capped.trans[3 * n + 2]}`)).toBe(true);
  });

  it('puts a tree on the slope: the height follows the triangle of the forest layer', () => {
    const slope: Tris = { pos: [0, 0, 0, 100, 50, 0, 100, 50, 100, 0, 0, 0, 100, 50, 100, 0, 0, 100], index: null }; // y = x / 2
    const s = scatterTile([0, 0, 100, 100], { forest: [slope], ...empty }, RULE);
    expect(s.count).toBeGreaterThan(10);
    for (let n = 0; n < s.count; n++) expect(s.trans[3 * n + 1]!).toBeCloseTo(s.trans[3 * n]! / 2 - 0.35, 3);
  });
});
