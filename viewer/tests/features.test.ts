import { describe, expect, it } from 'vitest';
import { buildOsmIndex, featureIdAtFace, groupFacesByFeature, linkReference, resolveSelection } from '../src/features';

const attr = (a: number[]) => ({ getX: (i: number) => a[i] as number, count: a.length });

describe('_FEATURE_ID lookup', () => {
  // two triangles of building 7, then one of building 12 (non-indexed: 3 vertices per face)
  const feature = attr([7, 7, 7, 7, 7, 7, 12, 12, 12]);

  it('reads the id of a face in a non-indexed mesh', () => {
    expect(featureIdAtFace(feature, null, 0)).toBe(7);
    expect(featureIdAtFace(feature, null, 1)).toBe(7);
    expect(featureIdAtFace(feature, null, 2)).toBe(12);
  });

  it('reads the id through an index buffer', () => {
    const index = attr([6, 7, 8, 0, 1, 2]);
    expect(featureIdAtFace(feature, index, 0)).toBe(12);
    expect(featureIdAtFace(feature, index, 1)).toBe(7);
  });

  it('rounds float ids and rejects faces outside the mesh', () => {
    expect(featureIdAtFace(attr([16.9999999, 17, 17]), null, 0)).toBe(17);
    expect(featureIdAtFace(feature, null, 3)).toBeNull();
  });

  it('groups faces by building', () => {
    const g = groupFacesByFeature(feature, null);
    expect(g.get(7)).toEqual([0, 1]);
    expect(g.get(12)).toEqual([2]);
    expect(g.size).toBe(2);
  });
});

describe('selection by OSM reference', () => {
  const buildings = new Map([
    [1, { osm: 'way/10', kind: 'building' }],
    [2, { osm: 'way/20', kind: 'building' }],
    [3, { osm: 'way/30', kind: 'context' }],
    [4, { osm: 'way/30', kind: 'building' }], // same way twice: the detailed one wins
    [5, { kind: 'building' }],
  ]);
  const index = buildOsmIndex(buildings);

  it('maps an OSM reference to its fid', () => {
    expect(index.get('way/10')).toBe(1);
    expect(index.get('way/30')).toBe(4);
    expect(index.size).toBe(3);
  });

  it('survives a rebuild that shifts every fid', () => {
    // After an OSM update the same ways have other fids. The link names the way, so it finds the same building.
    const shifted = new Map([
      [7, { osm: 'way/10', kind: 'building' }],
      [8, { osm: 'way/99', kind: 'building' }],
    ]);
    expect(resolveSelection(buildOsmIndex(shifted), shifted, { selectedOsm: 'way/10' })).toBe(7);
  });

  it('gives null (no selection) for a reference that is not in the release', () => {
    expect(resolveSelection(index, buildings, { selectedOsm: 'way/999' })).toBeNull();
  });

  it('reads a plain fid only when the release has it', () => {
    expect(resolveSelection(index, buildings, { selected: 2 })).toBe(2);
    expect(resolveSelection(index, buildings, { selected: 99 })).toBeNull();
    expect(resolveSelection(index, buildings, {})).toBeNull();
  });
});

describe('link of a building without an OSM object (EUBUCCO only)', () => {
  const buildings = new Map<number, { osm?: string | null; kind: string }>([
    [1, { osm: 'way/10', kind: 'building' }],
    [2, { osm: null, kind: 'building' }],
    [3, { osm: 'way/30', kind: 'context' }],
    [4, { osm: 'way/30', kind: 'building' }],
  ]);
  const index = buildOsmIndex(buildings);

  it('writes the OSM reference when it leads back to the same fid', () => {
    expect(linkReference(index, buildings, 1)).toBe('way/10');
    expect(linkReference(index, buildings, 4)).toBe('way/30');
  });

  it('writes no reference for osm null, so the link carries the fid, and the fid reads back', () => {
    expect(linkReference(index, buildings, 2)).toBeNull();
    expect(linkReference(index, buildings, 3)).toBeNull(); // the other piece of way/30
    expect(resolveSelection(index, buildings, { selected: 2 })).toBe(2);
    expect(index.has('null')).toBe(false);
  });

  it('has no reference when nothing is selected', () => {
    expect(linkReference(index, buildings, null)).toBeNull();
  });
});
