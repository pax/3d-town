import { describe, expect, it } from 'vitest';
import { convertPoint, frameOf, insideBox, jumpHash, jumpView, relatedOf, type IndexEntry } from '../src/related';
import { decodeHash } from '../src/hash';

const list: IndexEntry[] = [
  { id: 'a', name: 'A', related: ['b', 'd', 'gone'] },
  { id: 'b', name: 'B' },
  { id: 'c', name: 'C', related: ['a'] },
  { id: 'd', name: 'D', draft: true },
  { id: 'e', name: 'E' },
];

describe('relatedOf', () => {
  it('follows the field of either entry, in list order', () => {
    expect(relatedOf(list, 'a').map((t) => t.id)).toEqual(['b', 'c']);
    expect(relatedOf(list, 'b').map((t) => t.id)).toEqual(['a']);
    expect(relatedOf(list, 'c').map((t) => t.id)).toEqual(['a']);
  });
  it('leaves out drafts and unknown ids; none gives an empty list', () => {
    expect(relatedOf(list, 'a').some((t) => t.id === 'd' || t.id === 'gone')).toBe(false);
    expect(relatedOf(list, 'e')).toEqual([]);
    expect(relatedOf(list, 'zzz')).toEqual([]);
  });
  it('a draft scene still sees its non-draft partner', () => {
    expect(relatedOf(list, 'd').map((t) => t.id)).toEqual(['a']);
  });
});

describe('convertPoint', () => {
  const A = { east: 1000, north: 5000 };
  const B = { east: 1300, north: 4200 };
  it('keeps the EPSG:3844 point (z = -north)', () => {
    // A point 100 m east and 50 m north of A: x = 100, z = -50.
    const [x, z] = convertPoint(A, B, 100, -50);
    expect(x).toBe(-200);
    expect(z).toBe(-(5050 - 4200));
  });
  it('gives back the start point in both directions', () => {
    const [x, z] = convertPoint(A, B, 123.4, -567.8);
    const [x2, z2] = convertPoint(B, A, x, z);
    expect(x2).toBeCloseTo(123.4, 9);
    expect(z2).toBeCloseTo(-567.8, 9);
  });
});

describe('insideBox', () => {
  it('square', () => {
    expect(insideBox(1500, 750, -750)).toBe(true);
    expect(insideBox(1500, 750.1, 0)).toBe(false);
  });
  it('rectangle [east, north]', () => {
    expect(insideBox([5000, 15000], 2500, 7500)).toBe(true);
    expect(insideBox([5000, 15000], 2501, 0)).toBe(false);
    expect(insideBox([5000, 15000], 0, -7501)).toBe(false);
  });
});

const man = (east: number, north: number, size: number | number[], tile?: number, kind?: string, zoom = 1) => ({
  origin: { east, north }, size_m: size, kind, ...(tile ? { tiles: { tile_m: tile } } : {}), home_camera: { bearing: 30, tilt: 50, zoom },
});

describe('frameOf and jumpView', () => {
  it('a broken manifest gives null', () => {
    expect(frameOf(null)).toBeNull();
    expect(frameOf({ origin: {}, size_m: 500 })).toBeNull();
    expect(frameOf({ ...man(0, 0, [1, 2, 3]) })).toBeNull();
  });
  const town = frameOf(man(0, 0, 1500, 500))!;
  const area = frameOf(man(100, 200, [5000, 15000], 1000, 'area', 0.1))!;
  it('area zoomMin follows the camera rule', () => {
    expect(area.zoomMin).toBeCloseTo((1.2 * 1000) / Math.max(15000, 5000 / 1.6), 9);
    expect(area.frame).toBe(1000);
  });
  it('keeps bearing, takes the home tilt, keeps the ground width, clamps the zoom', () => {
    const v = jumpView(town, area, { bearing: 77, tilt: 30, zoom: 4, cx: 10, cz: -20 })!;
    expect(v.bearing).toBe(77);
    expect(v.tilt).toBe(50);
    expect(v.zoom).toBeCloseTo(8, 9); // 4 * 1000 / 500 = 8 (the maximum)
    expect(v.cx).toBeCloseTo(-90, 9);
    expect(v.cz).toBeCloseTo(-(0 + 20 - 200) , 9);
    expect(jumpView(town, area, { bearing: 0, tilt: 50, zoom: 0.5, cx: 0, cz: 0 })!.zoom).toBeCloseTo(1, 9);
    expect(jumpView(town, area, { bearing: 0, tilt: 50, zoom: 0.01, cx: 0, cz: 0 })!.zoom).toBeCloseTo(area.zoomMin, 9);
  });
  it('outside the box gives null', () => {
    expect(jumpView(town, area, { bearing: 0, tilt: 50, zoom: 1, cx: 0, cz: -9000 })).toBeNull(); // 9 km north
  });
  it('the link round-trips', () => {
    const v = jumpView(town, area, { bearing: 77, tilt: 30, zoom: 1, cx: 10, cz: -20 })!;
    const d = decodeHash(jumpHash('x', v));
    expect(d.town).toBe('x');
    expect(d.cx).toBeCloseTo(v.cx, 0);
    expect(jumpHash('x', null)).toBe('t=x');
  });
});
