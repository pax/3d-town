import { describe, expect, it } from 'vitest';
import { groupPins, toKm } from '../src/country';
import { PLAN, layout } from '../src/atlas';
import { headOf, km, linksOf, nearName, partsOf } from '../src/places';

const all = ['brasov', 'brasov-mtb', 'm:tampa', 'rasnov', 'sibiu', 'constanta-port', 'constanta'];
const has = (x: string): boolean => all.includes(x);
const at = (x: string): [number, number] | undefined => ({ brasov: [25.589, 45.642], 'brasov-mtb': [25.585, 45.605], rasnov: [25.4661, 45.5903], sibiu: [24.1518, 45.7967], 'constanta-port': [28.672, 44.126] } as Record<string, [number, number]>)[x];

describe('places', () => {
  it('gives a part its place, and a place no head', () => {
    expect([headOf('m:tampa', has), headOf('constanta', has), headOf('brasov', has), headOf('sibiu', has)]).toEqual(['brasov', 'constanta-port', null, null]);
  });
  it('keeps a part as its own place when the place is not in the list', () => { expect(headOf('m:tampa', () => false)).toBeNull(); });
  it('lists only the parts that exist', () => { expect(partsOf('brasov', has)).toEqual(['m:tampa', 'brasov-mtb']); });
  it('links a part to its place and siblings first, then to the near places', () => { expect(linksOf('brasov-mtb', all, at)).toEqual({ same: ['brasov', 'm:tampa'], near: ['rasnov'] }); });
  it('puts the detailed scenes of a near place after it', () => {
    expect(linksOf('rasnov', all, at).near).toEqual(['brasov', 'm:tampa']);
    expect(nearName('m:cetatea-rasnov', 'Cetatea Râșnov')).toBe('Cetatea Râșnov');
  });
  it('adds a monument without a town within 25 km, and it pushes no town out', () => {
    const list = [...all, 'm:castelul-bran', 'm:cetatea-rupea'];
    const spot = (x: string): [number, number] | undefined => (x === 'm:castelul-bran' ? [25.3672, 45.5149] : x === 'm:cetatea-rupea' ? [25.2124, 46.0374] : at(x));
    expect(linksOf('brasov', list, spot, 1).near).toEqual(['rasnov', 'm:castelul-bran']);
  });
  it('leaves out places that are far', () => { expect(linksOf('constanta-port', all, at)).toEqual({ same: ['constanta'], near: [] }); });
  it('measures Brașov to Sibiu', () => { expect(km([25.589, 45.642], [24.1518, 45.7967])).toBeCloseTo(113, -1); });
});

describe('the wide scene of Brașov (brief 136)', () => {
  const list = [...all, 'brasov-mare'];
  const spot = (x: string): [number, number] | undefined => at(x === 'brasov-mare' ? 'brasov-mtb' : x);
  it('is a part of the place', () => { expect(headOf('brasov-mare', (x) => list.includes(x))).toBe('brasov'); });
  it('keeps its own link and leaves out the place', () => { expect(linksOf('brasov-mare', list, spot).same).toEqual(['m:tampa', 'brasov-mare', 'brasov-mtb']); });
});

describe('country map', () => {
  it('matches Stereo 70 within 2 km (pyproj, EPSG:3844)', () => {
    for (const [lon, lat, x, y] of [[25.3672, 45.5149, 528.8, 446.2], [24.5214, 46.135, 463.1, 515.1]] as const) { const p = toKm(lon, lat); expect(Math.hypot(p[0] - x, -p[1] - y)).toBeLessThan(2); }
  });
  it('groups pins that would cover each other; the best rank leads', () => {
    const g = groupPins([{ x: 0, y: 0, rank: 5 }, { x: 10, y: 5, rank: 1 }, { x: 200, y: 0, rank: 3 }], 50, 40);
    expect(g.map((q) => q.map((p) => p.rank))).toEqual([[1, 5], [3]]);
  });
});

describe('cards', () => {
  it('leave no gap at any number of columns, with the map as the largest card', () => {
    for (let n = 2; n < 13; n++) {
      const sizes = [[n < 4 ? n : n === 4 ? 3 : 4, n < 5 ? 2 : 3] as const, ...PLAN.map(([, s]) => [s === 'w' || s === 'b' ? 2 : 1, s === 't' || s === 'b' ? 2 : 1] as const)];
      const pos = layout(sizes, n), rows = Math.max(...pos.map((p) => p.r + p.h));
      expect([n, pos.reduce((a, p) => a + p.w * p.h, 0)]).toEqual([n, rows * n]);
      expect([pos[0]!.r, pos[0]!.x]).toEqual([0, 0]);
    }
  });
});
