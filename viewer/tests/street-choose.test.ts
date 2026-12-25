import { describe, expect, it } from 'vitest';
import { MAX_COVER, MAX_NAMES, arcs, coverShare, maxNames, overlaps, pointAt, readable, straightRun, tries, type Box } from '../src/street-choose';
import { search, streetEntries, makeEntry } from '../src/search';
import { kindOfNode } from '../src/street-mask';

const box = (x: number, y: number, angle = 0, w = 100, h = 16): Box => ({ x, y, w, h, angle });

describe('the direction of a street name', () => {
  it('is never upside down', () => {
    expect(readable(10, 0)).toBeCloseTo(0);
    expect(readable(-10, 0)).toBeCloseTo(0);
    expect(readable(10, 10)).toBeCloseTo(45);
    expect(readable(-10, -10)).toBeCloseTo(45);
    expect(readable(-10, 10)).toBeCloseTo(-45);
    for (let d = 0; d < 360; d++) expect(Math.abs(readable(Math.cos((d * Math.PI) / 180), Math.sin((d * Math.PI) / 180)))).toBeLessThanOrEqual(90);
  });
  it('does not turn over at once when the street passes the vertical', () => {
    const at = (deg: number, prev?: number): number => readable(Math.cos((deg * Math.PI) / 180), Math.sin((deg * Math.PI) / 180), prev);
    expect(at(92, 89)).toBeCloseTo(92);
    expect(at(97, 89)).toBeCloseTo(-83);
  });
});

describe('the boxes of the names', () => {
  it('finds two boxes that meet, also at an angle', () => {
    expect(overlaps(box(0, 0), box(50, 5))).toBe(true);
    expect(overlaps(box(0, 0), box(0, 30))).toBe(false);
    expect(overlaps(box(0, 0), box(0, 22), 10)).toBe(true);
    expect(overlaps(box(0, 0, 90), box(20, 40))).toBe(true);
    expect(overlaps(box(0, 0, 90), box(70, 40))).toBe(false); // the upright box ends at x = 8
    expect(overlaps(box(0, 0, 45), box(0, 40, 45))).toBe(false); // parallel, side by side
    expect(overlaps(box(0, 0, 45), box(0, 0, -45))).toBe(true);
  });
  it('allows fewer names on a phone', () => {
    expect(maxNames(1920, 1080)).toBe(MAX_NAMES);
    expect(maxNames(390, 844)).toBeLessThan(maxNames(1280, 800));
    expect(maxNames(100, 100)).toBe(8);
  });
});

describe('the straight part under a name', () => {
  const line = [0, 0, 100, 0, 200, 1, 300, 80];
  const cum = arcs(line);
  it('takes a straight stretch and refuses a bend or a short line', () => {
    const run = straightRun(line, cum, 100, 150)!;
    expect(run[0][0]).toBeCloseTo(25, 0);
    expect(run[1][0]).toBeCloseTo(175, 0);
    expect(straightRun(line, cum, 200, 120)).toBeNull(); // the corner at x = 200
    expect(straightRun(line, cum, 30, 100)).toBeNull(); // past the start
    expect(straightRun([0, 0, 40, 0], arcs([0, 0, 40, 0]), 20, 60)).toBeNull();
  });
  it('tries the middle first, inside the stretch', () => {
    const t = tries(0, 500, 100);
    expect(t[0]).toBe(250);
    expect(t.length).toBeGreaterThan(3);
    for (const s of t) expect(s >= 50 && s <= 450).toBe(true);
    expect(tries(0, 80, 100)).toEqual([]);
    expect(pointAt(line, cum, 50)).toEqual([50, 0]);
  });
});

describe('streets in the search', () => {
  const streets = [{ name: 'Strada Republicii', lines: [[0, 0, 100, 0]] }, { name: 'Strada Lungă', lines: [[0, 3000, 100, 3000]] }, { name: 'Strada Lungă', lines: [[0, -3000, 100, -3000]] }];
  const entries = [...streetEntries(streets), makeEntry('Strada Republicii 12', 'Adresă', 'addr', { view: 0 }), makeEntry('Hotel Republicii', 'Nume', 'name', { view: 1 })];
  it('puts a street before its addresses, also without the type word', () => {
    expect(search(entries, 'republicii').map((e) => e.text)).toEqual(['Strada Republicii', 'Hotel Republicii', 'Strada Republicii 12']);
    expect(search(entries, 'strada repub')[0]!.sub).toBe('Stradă');
  });
  it('tells two streets of one name apart by their place', () => {
    const subs = search(entries, 'lunga').map((e) => e.sub);
    expect(subs).toHaveLength(2);
    expect(subs.every((s) => s.startsWith('Stradă · ') && s.includes('km'))).toBe(true);
    expect(new Set(subs).size).toBe(2);
  });
});

describe('a name keeps off the drawn objects (brief 146)', () => {
  /** A screen of 200 x 100 at half resolution with one object in the rectangle [x0, x1) x [y0, y1) of the screen. */
  const mask = (x0: number, y0: number, x1: number, y1: number) => {
    const data = new Uint8Array(100 * 50);
    for (let y = y0 / 2; y < y1 / 2; y++) for (let x = x0 / 2; x < x1 / 2; x++) data[y * 100 + x] = 1;
    return { data, w: 100, h: 50, scale: 0.5 };
  };
  it('is free when no object lies under its box', () => {
    expect(coverShare(mask(0, 0, 200, 40), box(100, 50))).toBe(0);
  });
  it('sees an object at an edge or a corner of the box, not only on the centre line', () => {
    expect(coverShare(mask(0, 0, 200, 46), box(100, 50))).toBeGreaterThan(MAX_COVER); // the top quarter
    expect(coverShare(mask(140, 54, 200, 100), box(100, 50))).toBeGreaterThan(MAX_COVER); // the lower right corner
  });
  it('follows the angle of the box', () => {
    expect(coverShare(mask(130, 46, 160, 54), box(100, 50))).toBeGreaterThan(MAX_COVER);
    expect(coverShare(mask(130, 46, 160, 54), box(100, 50, 90))).toBe(0);
  });
  it('counts only the part of the box on the screen', () => {
    expect(coverShare(mask(0, 0, 60, 100), box(0, 50))).toBe(1);
    expect(coverShare(mask(0, 0, 0, 0), box(-500, 50))).toBe(0);
  });
  it('knows the drawn layers, and lets the flat ones be', () => {
    expect(['walls', 'roofs', 'ov_0_0', 'ovl_0_0', 'aerial_trees', 'forest_trees', 'walls_city', 'bridges', 'ovb_1_1'].map(kindOfNode)).toEqual([1, 1, 1, 2, 3, 3, 4, 5, 5]);
    expect(kindOfNode('terrain')).toBe(0);
    for (const n of ['roads', 'green', 'water', 'ovs_0_0', 'forest', 'rails', '']) expect(kindOfNode(n)).toBe(-1);
  });
});
