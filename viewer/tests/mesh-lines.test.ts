import { describe, expect, it } from 'vitest';
import { BoxGeometry, BufferAttribute, BufferGeometry, PlaneGeometry } from 'three';
import { edgesFrom, findEdges } from '../src/mesh-lines';

const of = (g: BufferGeometry, crease: boolean, scale = 1) => findEdges(g.getAttribute('position') as BufferAttribute, g.index, { crease, scale });

describe('mesh lines', () => {
  it('a box has 12 real edges, and 6 diagonals more with every edge', () => {
    const g = new BoxGeometry(2, 3, 4);      // 24 vertices: the corners are welded
    expect(of(g, true).count).toBe(12);
    expect(of(g, false).count).toBe(18);
    expect(of(g.toNonIndexed(), true).count).toBe(12);
  });
  it('upright faces can stay out', () => {
    const g = new BoxGeometry(2, 3, 4);
    expect(findEdges(g.getAttribute('position') as BufferAttribute, g.index, { crease: false, noWalls: true }).count).toBe(10);      // top and bottom, with one diagonal each
  });
  it('an open edge stays, an inner edge of a plane goes', () => {
    expect(of(new PlaneGeometry(10, 10, 2, 2), true).count).toBe(8);
    expect(of(new PlaneGeometry(10, 10, 2, 2), false).count).toBe(16);
  });
  it('the longest edges come first, with their length in metres', () => {
    const e = of(new BoxGeometry(2, 30, 400), true, 0.5);
    expect([0, 4, 8].map((i) => e.data[i * 8 + 3])).toEqual([200, 15, 1]);
    expect(edgesFrom(e, 50)).toBe(4);
    expect(edgesFrom(e, 5)).toBe(8);
    expect(edgesFrom(e, 0.1)).toBe(12);
    expect(edgesFrom(e, 1000)).toBe(0);
  });
  it('triangles without area and an empty mesh give nothing', () => {
    const g = new BufferGeometry().setAttribute('position', new BufferAttribute(new Float32Array([0, 0, 0, 1, 0, 0, 1, 0, 0]), 3));
    expect(of(g, false).count).toBe(0);
    expect(of(new BufferGeometry().setAttribute('position', new BufferAttribute(new Float32Array(0), 3)), false).count).toBe(0);
  });
});
