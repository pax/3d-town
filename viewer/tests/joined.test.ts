import { describe, expect, it } from 'vitest';
import { TabletopCamera, type SceneExtent } from '../src/camera';
import { decodeHash } from '../src/hash';
import { HYSTERESIS_M, boxOf, boxesTouch, clipOutside, glideTarget, holds, joinsOf, keptZoom, offsetOf, onEdge, outsideBy, screenDirection, seamInset, shrink, switchHash, switchTo, warmFiles } from '../src/joined';
import type { Manifest, ViewState } from '../src/types';

const port = { east: 793999.88, north: 298500.43, elevation: 0 };
const mamaia = { east: 789999.98, north: 313299.96, elevation: 0 };
const petro = { east: 791000.03, north: 323300.02, elevation: 2.69 };

describe('joinsOf', () => {
  const list = [
    { id: 'port', name: 'Port' },
    { id: 'mamaia', name: 'Mamaia', joins: ['port', 'petro', 'nothere'] },
    { id: 'petro', name: 'Petro' },
    { id: 'secret', name: 'Secret', draft: true, joins: ['mamaia'] },
  ];
  it('counts the link in both directions, in the order of the list', () => {
    expect(joinsOf(list, 'mamaia')).toEqual(['port', 'petro']);
    expect(joinsOf(list, 'port')).toEqual(['mamaia']);
    expect(joinsOf(list, 'petro')).toEqual(['mamaia']);
  });
  it('leaves out drafts and unknown ids; a scene without joins gets nothing', () => {
    expect(joinsOf(list, 'other')).toEqual([]);
    expect(joinsOf([{ id: 'a', name: 'A' }, { id: 'b', name: 'B' }], 'a')).toEqual([]);
  });
});

describe('offsets', () => {
  it('gives x east, y up and z south, and the reverse offset is the negative', () => {
    const [x, y, z] = offsetOf(mamaia, petro);
    expect([x, y, z].map((v) => +v.toFixed(2))).toEqual([1000.05, 2.69, -10000.06]);
    expect(offsetOf(petro, mamaia).map((v) => +v.toFixed(2))).toEqual([-1000.05, -2.69, 10000.06]);
    const south = offsetOf(mamaia, port);
    expect(south[2]).toBeGreaterThan(0); // the port lies south: +z
    expect(offsetOf({ east: 0, north: 0 }, { east: 1, north: 2 })).toEqual([1, 0, -2]);
  });
});

describe('boxes', () => {
  const own = boxOf([5000, 15000]);
  it('centres a size on the offset', () => {
    expect(own).toEqual([-2500, -7500, 2500, 7500]);
    expect(boxOf(1000, 10, -20)).toEqual([-490, -520, 510, 480]);
  });
  it('clips the inside of the open box only', () => {
    const cut = (x: number, z: number): boolean => clipOutside(own).every(([nx, , nz, c]) => nx * x + nz * z + c < 0);
    expect(cut(0, 0)).toBe(true);
    expect(cut(2499, 7499)).toBe(true);
    for (const [x, z] of [[2501, 0], [-2501, 0], [0, 7501], [0, -7501], [3000, 9000]] as const) expect(cut(x, z)).toBe(false);
  });
  it('runs the neighbour about two pixels of ground under the open scene', () => {
    expect(seamInset(0.3, 90)).toBe(2);
    expect(seamInset(10, 90)).toBeCloseTo(20);
    expect(seamInset(10, 30)).toBeCloseTo(40);
    expect(shrink(own, 20)).toEqual([-2480, -7480, 2480, 7480]);
  });
  it('measures the distance outside and the contact', () => {
    expect(outsideBy(own, 0, 0)).toBe(0);
    expect(outsideBy(own, 0, 7700)).toBe(200);
    expect(outsideBy(own, 2800, 7900)).toBe(500);
    expect(boxesTouch(own, [0, 7600, 10, 9000])).toBe(false);
    expect(boxesTouch(own, [0, 7600, 10, 9000], 100)).toBe(true);
  });
});

describe('switchTo', () => {
  const own = boxOf([5000, 15000]);
  const south = { id: 'port', box: [-500, 7299, 8500, 22299] as [number, number, number, number] };
  it('keeps the open scene until the target is far enough outside it', () => {
    expect(switchTo(own, [south], 900, 7400)).toBeNull(); // in the overlap: the open scene wins
    expect(switchTo(own, [south], 900, 7500 + HYSTERESIS_M)).toBeNull();
    expect(switchTo(own, [south], 900, 7501 + HYSTERESIS_M)?.id).toBe('port');
  });
  it('takes only a neighbour that holds the target', () => {
    expect(switchTo(own, [south], -2000, 8000)).toBeNull();
  });
  it('does not flip back: the new open scene holds the target', () => {
    const off = offsetOf(mamaia, port);
    const inPort = [900 - off[0], 7700 - off[2]] as const;
    const portBox = boxOf([9000, 15000]);
    const back = { id: 'mamaia', box: boxOf([5000, 15000], -off[0], -off[2]) };
    expect(switchTo(portBox, [back], ...inPort)).toBeNull();
  });
});

describe('keptZoom', () => {
  const f = (frame: number, zoomMin: number) => ({ east: 0, north: 0, size_m: 1, frame, zoomMin, home: { bearing: 0, tilt: 45, zoom: 1 } });
  it('keeps the ground width, or says that the other scene cannot show it', () => {
    expect(keptZoom(f(500, 0.1), f(1000, 0.1), 1)).toBe(2);
    expect(keptZoom(f(500, 0.03), f(500, 0.12), 0.05)).toBeNull();
    expect(keptZoom(f(500, 0.03), f(2000, 0.12), 3)).toBeNull();
  });
});

describe('switchHash', () => {
  const state: ViewState = { town: 'mamaia', bearing: 30, tilt: 40, zoom: 1, cx: 0, cz: 0, selected: 5, group: null, overlay: 'method', look: 'clay', winter: true, route: null, layers: ['photos'] };
  const at = { zoom: 2, cx: 10, cz: -20 };
  it('takes looks, layers and overlays along, and no selection', () => {
    const h = decodeHash(switchHash(state, 'port', at, false));
    expect(h).toMatchObject({ town: 'port', bearing: 30, tilt: 40, zoom: 2, cx: 10, cz: -20, overlay: 'method', look: 'clay', winter: true, layers: ['photos'] });
    expect(h.selected).toBeUndefined();
  });
  it('takes the ground photo of the other scene when this one has none', () => {
    const d = ['bike', 'ortho:70', 'orthosat:35', 'relief:0'];
    expect(decodeHash(switchHash(state, 'port', at, false, d))).toMatchObject({ ortho: true, fx: { ortho: 70, orthoSat: 35 } });
    expect(decodeHash(switchHash(state, 'port', at, false, d)).layersOff).toBeUndefined(); // the routes are a switch that this scene has
    expect(decodeHash(switchHash(state, 'port', at, true, d)).ortho).toBeUndefined(); // the visitor turned it off
  });
  it('writes an empty l= so that the defaults do not come back', () => {
    expect(switchHash({ ...state, layers: undefined }, 'port', at, true, ['ortho:70'])).toContain('&l=');
  });
});

describe('camera limits with a joined box', () => {
  const ext: SceneExtent = { panHalf: 100, sizeM: 200, minY: 0, maxY: 10, radius: 200 };
  it('lets the target cross into the box and nowhere else', () => {
    const cam = new TabletopCamera(ext);
    cam.set({ cx: 0, cz: 300 });
    expect(cam.view.cz).toBe(100);
    ext.extra = [[-50, 100, 400, 500]];
    cam.set({ cx: 0, cz: 300 });
    expect([cam.view.cx, cam.view.cz]).toEqual([0, 300]);
    cam.set({ cx: 300, cz: 0 });
    expect([cam.view.cx, cam.view.cz]).toEqual([300, 100]);
    cam.set({ cx: -200, cz: 0 });
    expect([cam.view.cx, cam.view.cz]).toEqual([-100, 0]);
  });
});

describe('files that load early', () => {
  const tile = (id: string, x: number) => ({ id, i: 0, j: 0, bounds: [x, 0, x + 500, 500] as [number, number, number, number], path: `tiles/${id}.glb`, bytes: 1 });
  const m = { files: { buildings: { path: 'buildings.json' }, routes: { path: 'routes.json' } }, tiles: { tile_m: 500, grid: [2, 1], list: [tile('a', -500), tile('b', 0)] } } as unknown as Manifest;
  it('takes the data files, and the tile under the target', () => {
    expect(warmFiles(m, 10, 10)).toEqual(['buildings.json', 'routes.json', 'tiles/b.glb']);
  });
  it('takes no tile while the target is outside the scene', () => {
    expect(warmFiles(m, 10, -300)).toEqual(['buildings.json', 'routes.json']);
  });
});

describe('a nested scene (brief 136)', () => {
  const small = boxOf(2500);
  const wide = boxOf(13000, -282, 4114);
  it('holds the small box, and not the other way', () => { expect([holds(wide, small), holds(small, wide), holds(small, boxOf(2500, 2500, 0))]).toEqual([true, false, false]); });
  it('loads its overview files early too, because it was not drawn here', () => {
    const m = { files: { buildings: { path: 'b.json' }, overview: { path: 'overview.glb' } }, tiles: { list: [] } } as unknown as Manifest;
    expect(warmFiles(m, 0, 0, true)).toEqual(['b.json', 'overview.glb']);
  });
});

describe('the pill (brief 122)', () => {
  const open = boxOf([5000, 15000]);
  const north = boxOf([7000, 5000], 1000, -10000); // touches the north edge
  const south = boxOf([9000, 15000], 3999.9, 14799.5); // 200 m of overlap

  it('glides 400 m into the neighbour, at the point nearest to the view', () => {
    expect(glideTarget(open, north, 200, -7000)).toEqual([200, -7900]);
    expect(glideTarget(open, south, -2000, 7000)).toEqual([expect.closeTo(-100, 0), 7699.5]);
    expect(outsideBy(open, ...glideTarget(open, south, 0, 0))).toBeGreaterThan(HYSTERESIS_M);
  });
  it('goes deeper when 400 m inside is still in the open scene', () => {
    const overlap = boxOf(1000, 0, -700); // 300 m of it lie in the open square
    const small = boxOf(1000);
    expect(outsideBy(small, ...glideTarget(small, overlap, 0, -450))).toBeGreaterThan(HYSTERESIS_M);
  });
  it('turns the direction with the bearing and flattens it with the tilt', () => {
    const at = (dx: number, dz: number, b: number, t: number): number[] => screenDirection(dx, dz, b, t).map((v) => Math.round(v * 100) / 100 + 0);
    expect(at(0, -100, 0, 90)).toEqual([0, -100]); // north is up
    expect(at(0, -100, 90, 90)).toEqual([-100, 0]); // looking east, north is left
    expect(at(100, 0, 0, 90)).toEqual([100, 0]);
    expect(at(0, 100, 0, 30)).toEqual([0, 50]);
  });
  it('puts the label on the edge of the free area', () => {
    const area = { left: 0, top: 0, right: 400, bottom: 800 };
    expect(onEdge(area, 100, 40, 0, -1)).toEqual([150, 0]);
    expect(onEdge(area, 100, 40, 1, 0)).toEqual([300, 380]);
    expect(onEdge(area, 100, 40, -1, 1)).toEqual([0, 530]);
    expect(onEdge(area, 100, 40, 0, 0)).toEqual([150, 380]);
  });
});
