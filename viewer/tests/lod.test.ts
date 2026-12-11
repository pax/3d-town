import { describe, expect, it } from 'vitest';
import { KEEP_MARGIN_M, KEEP_MPP, LOAD_MPP, MAX_DETAIL, planTiles, type TileBox, type ViewBox } from '../src/lod';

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
