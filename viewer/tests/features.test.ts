import { describe, expect, it } from 'vitest';
import { featureIdAtFace, groupFacesByFeature } from '../src/features';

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
