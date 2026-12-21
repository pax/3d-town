import { describe, expect, it } from 'vitest';
import { decodeHash, encodeHash } from '../src/hash';
import { joinedTo, kindText, nearest, qualityText, safeHttp, withinRows, WITHIN_LIMIT, type LayerDef, type LayerFeature } from '../src/layers';

const f = (id: string, x: number, z: number, extra: Partial<LayerFeature> = {}): LayerFeature => ({ id, title: id, kind: 'k', coord_quality: 'exact', fields: {}, xz: [x, z], y: 0, ...extra });

describe('layers', () => {
  it('shows kind_label and never the English kind', () => {
    const l = { title: 'Monumente' };
    expect(kindText(f('1', 0, 0, { kind: 'monument', kind_label: 'Monument istoric' }), l)).toBe('Monumente · Monument istoric');
    expect(kindText(f('2', 0, 0, { kind: 'monument' }), l)).toBe('Monumente');
  });
  it('links only http and https', () => {
    expect(safeHttp('https://a.ro/x')).toBe('https://a.ro/x');
    expect(safeHttp('http://a.ro')).toBe('http://a.ro');
    expect(safeHttp('javascript:alert(1)')).toBeNull();
    expect(safeHttp('data:text/html,x')).toBeNull();
    expect(safeHttp(undefined)).toBeNull();
  });
  it('names the coordinate quality in words', () => {
    expect(qualityText({ coord_quality: 'approx' })).toBe('poziție aproximativă');
    expect(qualityText({ coord_quality: 'approx', precision_m: 120.4 })).toBe('poziție aproximativă (cam ±120 m)');
    expect(qualityText({ coord_quality: 'exact' })).toBe('poziție exactă');
  });
  it('keeps all pins of a small layer and the nearest of a large one', () => {
    const fs = [f('a', 100, 0), f('b', 1, 0), f('c', 10, 0)];
    expect(nearest(fs, 0, 0, 5)).toBe(fs);
    expect(nearest(fs, 0, 0, 2).map((x) => x.id)).toEqual(['b', 'c']);
  });
  it('lists the features joined to a building, by layer order', () => {
    const l = (id: string, features: LayerFeature[]): LayerDef => ({ id, title: id, licence: '', credit: '', separable: true, count: features.length, features });
    const rows = joinedTo([l('x', [f('1', 0, 0, { fid: 7 }), f('2', 0, 0)]), l('y', [f('3', 0, 0, { fid: 8 }), f('4', 0, 0, { fid: 7 })])], [7]);
    expect(rows.map((r) => `${r.layer.id}:${r.feature.id}`)).toEqual(['x:1', 'y:4']);
  });
  it('keeps within features out of the identity list and groups them by layer', () => {
    const l = (id: string, features: LayerFeature[]): LayerDef => ({ id, title: id, licence: '', credit: '', separable: true, count: features.length, features });
    const ls = [l('x', [f('1', 0, 0, { fid: 7, join: 'osm' }), f('2', 0, 0, { fid: 7, join: 'within' }), f('5', 0, 0, { fid: 9, join: 'within' })]),
      l('y', [f('3', 0, 0, { fid: 7, join: 'within' }), f('4', 0, 0, { fid: 8, join: 'within' })])];
    expect(joinedTo(ls, [7]).map((r) => r.feature.id)).toEqual(['1']);
    const w = withinRows(ls, [7], ['x', 'y'], false);
    expect(w.groups.map((g) => `${g.layer.id}:${g.rows.map((r) => r.id).join('+')}`)).toEqual(['x:2', 'y:3']);
    expect(w.total).toBe(2);
    expect(withinRows(ls, [7, 8, 9], ['y'], false).groups.map((g) => g.layer.id)).toEqual(['y']);      // a layer that is off shows no rows
    expect(withinRows(ls, [7], [], false).total).toBe(0);
  });
  it('shows at most 8 within rows, then all on request; the chosen row stays', () => {
    const feats = Array.from({ length: 12 }, (_, i) => f(`f${String(i).padStart(2, '0')}`, 0, 0, { fid: 1, join: 'within' }));
    const ls: LayerDef[] = [{ id: 'x', title: 'x', licence: '', credit: '', separable: true, count: 12, features: feats }];
    expect(WITHIN_LIMIT).toBe(8);
    const w = withinRows(ls, [1], ['x'], false);
    expect(w.total).toBe(12);
    expect(w.groups[0]!.rows.map((r) => r.id)).toEqual(feats.slice(0, 8).map((r) => r.id));
    expect(withinRows(ls, [1], ['x'], true).groups[0]!.rows).toHaveLength(12);
    const r = withinRows(ls, [1], ['x'], false, 'f11').groups[0]!.rows.map((x) => x.id);
    expect(r).toHaveLength(8);
    expect(r).toContain('f11');
  });
  it('writes and reads the link key l', () => {
    const s = { town: 't', bearing: 0, tilt: 50, zoom: 1, cx: 0, cz: 0, selected: null, overlay: 'none' as const, layers: ['lmi', 'osm-water'] };
    expect(encodeHash(s)).toContain('&l=lmi,osm-water');
    expect(decodeHash('t=t&l=lmi,osm-water,lmi,<x>').layers).toEqual(['lmi', 'osm-water']);
    expect(decodeHash('t=t').layers).toBeUndefined();
  });
});

describe('polygon layers (contract v2.27)', () => {
  it('writes the segments of the lines', async () => {
    const { lineSegments } = await import('../src/layers');
    const a = lineSegments([[[0, 1, 2], [3, 4, 5], [6, 7, 8]], [[1, 1, 1], [2, 2, 2]]]);
    expect(Array.from(a)).toEqual([0, 1, 2, 3, 4, 5, 3, 4, 5, 6, 7, 8, 1, 1, 1, 2, 2, 2]);
  });
  it('anchors a feature at its label, else its first vertex', async () => {
    const { anchorOf, aroundText } = await import('../src/layers');
    expect(anchorOf({ label: [1, 2, 3] })).toEqual({ xz: [1, 3], y: 2 });
    expect(anchorOf({ lines: [[[4, 5, 6], [7, 8, 9]]] })).toEqual({ xz: [4, 6], y: 5 });
    expect(anchorOf({})).toBeNull();
    expect(aroundText({ around: [{ id: '1', title: 'Municipiul Brașov' }] })).toBe('în: Municipiul Brașov');
    expect(aroundText({})).toBe('');
  });
});
