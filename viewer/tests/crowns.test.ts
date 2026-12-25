import { BufferAttribute, BufferGeometry, InstancedMesh, Matrix4, MeshBasicMaterial, Vector3 } from 'three';
import { describe, expect, it } from 'vitest';
import { crownLook, varyCrowns } from '../src/crowns';

/** A crown of two rings and two tips, as `scene.tree_mesh` with radius 1 and height 1. */
function proto(): BufferGeometry {
  const ring = (y: number, r: number) => [0, 1, 2, 3, 4, 5].flatMap((k) => [r * Math.cos((k * Math.PI) / 3), y, -r * Math.sin((k * Math.PI) / 3)]);
  const g = new BufferGeometry();
  g.setAttribute('position', new BufferAttribute(new Float32Array([0, 0.2, 0, ...ring(0.35, 0.8), ...ring(0.62, 1), 0, 1, 0]), 3));
  return g;
}

function crowns(): InstancedMesh {
  const mesh = new InstancedMesh(proto(), new MeshBasicMaterial(), 50);
  for (let i = 0; i < 50; i++) mesh.setMatrixAt(i, new Matrix4().makeScale(3, 7, 3).setPosition(i * 9, 100, -i * 4));
  varyCrowns(mesh);
  return mesh;
}

describe('varyCrowns', () => {
  it('keeps each tree in its place and gives the same result each time', () => {
    const a = crowns(), b = crowns(), m = new Matrix4(), p = new Vector3();
    for (let i = 0; i < 50; i++) {
      a.getMatrixAt(i, m);
      p.setFromMatrixPosition(m);
      expect([p.x, p.y, p.z]).toEqual([i * 9, 100, -i * 4]);
    }
    expect(a.instanceMatrix.array).toEqual(b.instanceMatrix.array);
    expect(a.instanceColor!.array).toEqual(b.instanceColor!.array);
  });

  it('gives the trees different heights and lightness, within limits', () => {
    const looks = Array.from({ length: 200 }, (_, i) => crownLook(i * 7.3, i * -3.1));
    const span = (k: 'height' | 'light' | 'stretch') => [Math.min(...looks.map((l) => l[k])), Math.max(...looks.map((l) => l[k]))];
    for (const [k, lo, hi] of [['height', 0.8, 1.25], ['light', 0.8, 1.18], ['stretch', 0.88, 1.12]] as const) {
      const [a, b] = span(k);
      expect(a).toBeGreaterThanOrEqual(lo);
      expect(b).toBeLessThanOrEqual(hi);
      expect(b! - a!).toBeGreaterThan(0.8 * (hi - lo));
    }
  });

  it('makes the six corners differ', () => {
    const pos = crowns().geometry.getAttribute('position');
    const radii = [7, 8, 9, 10, 11, 12].map((i) => Math.hypot(pos.getX(i), pos.getZ(i)).toFixed(2));
    expect(new Set(radii).size).toBeGreaterThan(3);
  });
});
