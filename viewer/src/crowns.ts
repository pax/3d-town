/**
 * Crowns that differ (brief 147). The file holds one crown and, for each tree, a translation and a scale. The viewer makes the crown less regular and gives each
 * tree a turn, a height to width and a lightness from a hash of its position. No byte in the file changes, and the same tree looks the same on each visit.
 */
import { Color, InstancedMesh, Matrix4, Quaternion, Vector3 } from 'three';
import { hash32 } from './forest-scatter';

/** Radius of the six corners of the crown, as a share of the radius of the file: the lower ring, then the upper ring. */
const RING_LO = [1.12, 0.85, 1.02, 0.94, 1.14, 0.84];
const RING_HI = [0.9, 1.1, 0.86, 1.1, 0.92, 1.04];
/** The tip leans off the centre (share of the radius). */
const TIP = [0.22, -0.14] as const;

/** Change the unit crown (radius 1, height 1, `scene.tree_mesh`) in place: the six corners get different radii and the tip leans. */
export function irregularCrown(pos: { count: number; getX(i: number): number; getY(i: number): number; getZ(i: number): number; setX(i: number, x: number): unknown; setZ(i: number, z: number): unknown }): void {
  for (let i = 0; i < pos.count; i++) {
    const x = pos.getX(i), y = pos.getY(i), z = pos.getZ(i);
    if (Math.hypot(x, z) < 0.01) {
      if (y > 0.9) { pos.setX(i, TIP[0]); pos.setZ(i, TIP[1]); }
      continue;
    }
    const k = (Math.round(Math.atan2(-z, x) / (Math.PI / 3)) + 6) % 6;
    const f = (y < 0.5 ? RING_LO : RING_HI)[k]!;
    pos.setX(i, x * f);
    pos.setZ(i, z * f);
  }
}

/** The variation of the tree at x, z (metres): turn (radians), stretch of one horizontal axis against the other, height factor and lightness factor. */
export function crownLook(x: number, z: number): { turn: number; stretch: number; height: number; light: number; warm: number } {
  const a = Math.round(x * 10), b = Math.round(z * 10);
  const u = (k: number): number => hash32(a, b, k, 147) / 4294967296;
  return { turn: u(0) * 2 * Math.PI, stretch: 0.88 + 0.24 * u(1), height: 0.8 + 0.45 * u(2), light: 0.8 + 0.38 * u(3), warm: u(4) - 0.5 };
}

/** Vary the instanced crowns of one tile (the layer `aerial_trees`). Call once for each parsed mesh. */
export function varyCrowns(mesh: InstancedMesh): void {
  if (!mesh.isInstancedMesh) return;
  const g = mesh.geometry.clone();
  const pos = g.getAttribute('position');
  irregularCrown(pos);
  pos.needsUpdate = true;
  if (g.getAttribute('normal')) g.computeVertexNormals();
  g.boundingBox = g.boundingSphere = null;
  mesh.geometry.dispose();
  mesh.geometry = g;
  const m = new Matrix4(), p = new Vector3(), s = new Vector3(), q = new Quaternion(), up = new Vector3(0, 1, 0), c = new Color();
  for (let i = 0; i < mesh.count; i++) {
    mesh.getMatrixAt(i, m);
    m.decompose(p, q, s);
    const look = crownLook(p.x, p.z);
    s.set(s.x * look.stretch, s.y * look.height, s.z / look.stretch);
    mesh.setMatrixAt(i, m.compose(p, q.setFromAxisAngle(up, look.turn), s));
    mesh.setColorAt(i, c.setRGB(look.light * (1 + 0.18 * look.warm), look.light, look.light * (1 - 0.22 * look.warm)));
  }
  mesh.instanceMatrix.needsUpdate = true;
  if (mesh.instanceColor) mesh.instanceColor.needsUpdate = true;
  mesh.boundingBox = mesh.boundingSphere = null;
}
