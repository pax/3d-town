import { describe, expect, it } from 'vitest';
import { FIRST_VIEW_BYTES, KEEP_MARGIN_M, KEEP_MPP, LOAD_MPP, MAX_DETAIL, firstViewBudget, planScenes, planTiles, type TileBox, type ViewBox } from '../src/lod';

// 5 x 5 tiles of 500 m, ids "i_j", scene bounds from -1250 to 1250
const tiles: TileBox[] = [];
for (let j = 0; j < 5; j++) for (let i = 0; i < 5; i++) tiles.push({ id: `${i}_${j}`, bounds: [-1250 + i * 500, -1250 + j * 500, -750 + i * 500, -750 + j * 500] });
const view = (over: Partial<ViewBox> = {}): ViewBox => ({ x0: -300, z0: -300, x1: 300, z1: 300, cx: 0, cz: 0, mpp: 0.75, ...over });

describe('tile plan', () => {
  it('loads the tiles of the screen box at home scale, the centre tile first', () => {
    const p = planTiles(tiles, view(), null);
    expect(p.load[0]).toBe('2_2');
    expect(p.load.length).toBe(9); // 600 m box plus 120 m margin meets 3 x 3 tiles
    expect(p.load.every((id) => p.keep.has(id))).toBe(true);
  });
  it('loads nothing from afar: the overview shows every tile', () => {
    const p = planTiles(tiles, view({ x0: -1300, z0: -1300, x1: 1300, z1: 1300, mpp: 2.5 }), null);
    expect(p.load).toEqual([]);
    expect(p.keep.size).toBe(0);
  });
  it('caps the detail near the switch scale', () => {
    const p = planTiles(tiles, view({ x0: -1300, z0: -1300, x1: 1300, z1: 1300, mpp: LOAD_MPP }), null);
    expect(p.load.length).toBe(MAX_DETAIL);
    expect(p.load[0]).toBe('2_2');
  });
  it('keeps a tile between the load and keep scales, and loads none', () => {
    const mpp = (LOAD_MPP + KEEP_MPP) / 2;
    const p = planTiles(tiles, view({ mpp }), null);
    expect(p.load).toEqual([]);
    expect(p.keep.has('2_2')).toBe(true);
  });
  it('keeps a tile just outside the screen, drops a far one', () => {
    const p = planTiles(tiles, view({ x0: -100, z0: -100, x1: 100, z1: 100 }), null);
    expect(p.keep.has('2_2')).toBe(true);
    expect(p.keep.has('0_0')).toBe(false);
    expect(KEEP_MARGIN_M).toBeGreaterThan(0);
  });
  it('always loads and keeps the tile of the selected building', () => {
    const p = planTiles(tiles, view({ x0: -1300, z0: -1300, x1: 1300, z1: 1300, mpp: 2.5 }), '4_4');
    expect(p.load).toEqual(['4_4']);
    expect(p.keep.has('4_4')).toBe(true);
  });
});

describe('first view budget (brief 37)', () => {
  const cost = new Map(tiles.map((t) => [t.id, 400_000]));
  it('loads only the tiles of the screen box that fit, the centre tile first', () => {
    const p = planTiles(tiles, view(), null, { bytes: 1_000_000, cost });
    expect(p.load).toEqual(['2_2', expect.any(String)]); // 2 x 400 kB fit, the third does not
    expect(p.load.every((id) => p.keep.has(id))).toBe(true);
  });
  it('uses no margin: a tile outside the screen box does not load', () => {
    const p = planTiles(tiles, view({ x0: -100, z0: -100, x1: 100, z1: 100 }), null, { bytes: 10_000_000, cost });
    expect(p.load).toEqual(['2_2']);
  });
  it('pays the pinned tile first and loads it anyway', () => {
    const p = planTiles(tiles, view(), '4_4', { bytes: 500_000, cost });
    expect(p.load).toEqual(['4_4']); // 100 kB are left: no other tile fits
    expect(p.keep.has('4_4')).toBe(true);
  });
  it('loads nothing from afar, as without a budget', () => {
    expect(planTiles(tiles, view({ x0: -1300, z0: -1300, x1: 1300, z1: 1300, mpp: 2.5 }), null, { bytes: 9e9, cost }).load).toEqual([]);
  });
  it('computes what is left after the shell, the overview and buildings.json', () => {
    const b = firstViewBudget({ files: { overview: { bytes: 5e6, gzip_bytes: 1_000_000 }, buildings: { bytes: 1_000_000 } }, tiles: { list: [{ id: 'a', bytes: 1e6, gzip_bytes: 300_000 }] } });
    expect(b.bytes).toBe(FIRST_VIEW_BYTES - 190_000 - 1_080_000 - 150_000);
    expect(b.cost.get('a')).toBe(324_000);
  });
  it('counts routes.json and places.json of an area scene', () => {
    const b = firstViewBudget({ files: { overview: { bytes: 5e6, gzip_bytes: 1_000_000 }, buildings: { bytes: 1_000_000 }, routes: { gzip_bytes: 50_000 }, places: { gzip_bytes: 1_000 } }, tiles: { list: [] } });
    expect(b.bytes).toBe(FIRST_VIEW_BYTES - 190_000 - 1_080_000 - 54_000 - 1_080 - 150_000);
  });
});

describe('one plan for joined scenes (brief 122)', () => {
  const row = (z: number) => Array.from({ length: 10 }, (_, i) => ({ id: `${i}`, bounds: [i * 100, z, i * 100 + 100, z + 100] as const }));
  const view = { x0: 0, z0: 0, x1: 1000, z1: 200, cx: 500, cz: 100, mpp: 1 };
  it('loads and keeps at most 12 tiles for all scenes, the nearest first', () => {
    const [a, b] = planScenes([{ tiles: row(0), ready: [] }, { tiles: row(100), ready: [] }], view, null);
    expect(a!.load.length + b!.load.length).toBe(12);
    expect(a!.load).toContain('4');
    expect(b!.load).toContain('4');
    expect(a!.load).not.toContain('9');
  });
  it('drops the farthest tiles in memory when the wanted tiles need the room', () => {
    const [a, b] = planScenes([{ tiles: row(0), ready: row(0).map((t) => t.id) }, { tiles: row(100), ready: ['0', '9'] }], view, null);
    expect(new Set([...a!.keep, ...b!.load.map((id) => `b${id}`)]).size).toBeLessThanOrEqual(12);
    expect(b!.keep.has('0')).toBe(false);
  });
  it('gives the same plan as planTiles for one scene', () => {
    const [a] = planScenes([{ tiles: row(0), ready: [] }], view, '9');
    const one = planTiles(row(0), view, '9');
    expect(a!.load).toEqual(one.load);
    expect([...a!.keep].sort()).toEqual([...one.keep].sort());
  });
});
