import { describe, expect, it } from 'vitest';
import { buildOsmIndex, featureIdAtFace, groupFacesByFeature, linkReference, pickSelection, resolveLink, resolveSelection } from '../src/features';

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

describe('a building with parts is one group (brief 28)', () => {
  // way/10: the theatre, covered by parts 1 and 2 (no record of its own). way/20: a building with a remainder (3) and one part (4).
  // way/30: a plain building. 5: a group of one piece.
  const buildings = new Map<number, { osm?: string | null; kind: string; parent?: string }>([
    [1, { osm: 'way/11', kind: 'building', parent: 'way/10' }],
    [2, { osm: 'way/12', kind: 'building', parent: 'way/10' }],
    [3, { osm: 'way/20', kind: 'building', parent: 'way/20' }],
    [4, { osm: 'way/21', kind: 'building', parent: 'way/20' }],
    [5, { osm: 'way/30', kind: 'building' }],
    [6, { osm: 'way/41', kind: 'building', parent: 'way/40' }],
  ]);
  const groups = new Map([
    ['way/10', { fids: [1, 2], top: 2 }],
    ['way/20', { fids: [3, 4], top: 4 }],
    ['way/40', { fids: [6], top: 6 }],
  ]);
  const index = buildOsmIndex(buildings);

  it('a link to the outline id selects the group, with the tallest piece as its fid', () => {
    expect(resolveLink(index, buildings, groups, { selectedOsm: 'way/10' })).toEqual({ fid: 2, group: 'way/10' });
    // way/20 is also the osm of a remainder piece: the group wins
    expect(resolveLink(index, buildings, groups, { selectedOsm: 'way/20' })).toEqual({ fid: 4, group: 'way/20' });
  });

  it('a link to a part, a plain building or a fid selects one piece; an unknown id selects nothing', () => {
    expect(resolveLink(index, buildings, groups, { selectedOsm: 'way/12' })).toEqual({ fid: 2, group: null });
    expect(resolveLink(index, buildings, groups, { selectedOsm: 'way/30' })).toEqual({ fid: 5, group: null });
    expect(resolveLink(index, buildings, groups, { selected: 1 })).toEqual({ fid: 1, group: null });
    expect(resolveLink(index, buildings, groups, { selectedOsm: 'way/999' })).toBeNull();
    expect(resolveLink(index, buildings, groups, {})).toBeNull();
  });

  it('a group of one piece is a plain building', () => {
    expect(resolveLink(index, buildings, groups, { selectedOsm: 'way/40' })).toEqual({ fid: 6, group: null });
    expect(pickSelection(buildings, groups, null, 6)).toEqual({ fid: 6, group: null });
  });

  it('a release without groups and parents behaves as before', () => {
    const old = new Map([[1, { osm: 'way/10', kind: 'building' }]]);
    const none = new Map<string, { top: number; fids: number[] }>();
    expect(resolveLink(buildOsmIndex(old), old, none, { selectedOsm: 'way/10' })).toEqual({ fid: 1, group: null });
    expect(pickSelection(old, none, null, 1)).toEqual({ fid: 1, group: null });
  });

  it('the first click on a piece selects the group; the next click on a piece of it selects that piece', () => {
    const first = pickSelection(buildings, groups, null, 1);
    expect(first).toEqual({ fid: 1, group: 'way/10' });
    const second = pickSelection(buildings, groups, first, 2);
    expect(second).toEqual({ fid: 2, group: null });
    expect(pickSelection(buildings, groups, second, 1)).toEqual({ fid: 1, group: null }); // stays on pieces until the selection leaves the group
  });

  it('a click on another building or group leaves the group', () => {
    const first = pickSelection(buildings, groups, null, 1);
    expect(pickSelection(buildings, groups, first, 5)).toEqual({ fid: 5, group: null });
    expect(pickSelection(buildings, groups, first, 3)).toEqual({ fid: 3, group: 'way/20' });
    expect(pickSelection(buildings, groups, { fid: 5, group: null }, 4)).toEqual({ fid: 4, group: 'way/20' });
  });

  it('the link of a group is its outline id; the remainder piece with that id links by fid', () => {
    expect(linkReference(index, buildings, 3, groups)).toBeNull(); // way/20 names the group: the single remainder piece uses the fid
    expect(linkReference(index, buildings, 4, groups)).toBe('way/21');
    expect(linkReference(index, buildings, 5, groups)).toBe('way/30');
  });
});

describe('links to a footprint without an OSM building (contract v2.22)', () => {
  const before = new Map([
    [1, { osm: 'way/10', kind: 'building' }],
    [2, { osm: null, src: 'eub/abc-0', kind: 'building' }],
  ]);
  it('writes eub/<id> and reads it back through the same index', () => {
    const index = buildOsmIndex(before);
    expect(linkReference(index, before, 2)).toBe('eub/abc-0');
    expect(resolveSelection(index, before, { selectedOsm: 'eub/abc-0' })).toBe(2);
  });
  it('still selects the same footprint after a new outline moves its fid', () => {
    const after = new Map([
      [1, { osm: 'way/10', kind: 'building' }],
      [2, { osm: 'way/11', kind: 'building' }],
      [3, { osm: null, src: 'eub/abc-0', kind: 'building' }],
    ]);
    expect(resolveSelection(buildOsmIndex(after), after, { selectedOsm: 'eub/abc-0' })).toBe(3);
  });
  it('reads an old bare fid, and gives no selection for a fid that does not exist', () => {
    const index = buildOsmIndex(before);
    expect(resolveLink(index, before, new Map(), { selected: 2 })).toEqual({ fid: 2, group: null });
    expect(resolveLink(index, before, new Map(), { selected: 99 })).toBeNull();
    expect(resolveLink(index, before, new Map(), { selectedOsm: 'eub/zzz-9' })).toBeNull();
  });
  it('falls back to the fid for a release without src', () => {
    const old = new Map([[5, { osm: null, kind: 'building' }]]);
    expect(linkReference(buildOsmIndex(old), old, 5)).toBeNull();
  });
});
