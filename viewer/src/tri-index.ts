// Brief 143: the triangles of a mesh in ground cells, for many rays on one mesh. `Raycaster` tests every triangle for every ray;
// the street names need some hundred rays on meshes of 100,000 triangles.
import { Box3, type Mesh, Vector3 } from 'three';

const CELL = 12; // metres

export class TriIndex {
  readonly box = new Box3();
  private readonly pos: Float32Array; // 9 numbers for each triangle, world coordinates
  private readonly start: Uint32Array;
  private readonly items: Uint32Array;
  private readonly nx: number;
  private readonly nz: number;

  constructor(mesh: Mesh) {
    const attr = mesh.geometry.getAttribute('position');
    const index = mesh.geometry.getIndex();
    const n = (index ? index.count : attr.count) / 3;
    this.pos = new Float32Array(n * 9);
    mesh.updateWorldMatrix(true, false);
    const v = new Vector3();
    for (let i = 0; i < n * 3; i++) {
      v.fromBufferAttribute(attr, index ? index.getX(i) : i).applyMatrix4(mesh.matrixWorld);
      v.toArray(this.pos, i * 3);
      this.box.expandByPoint(v);
    }
    this.nx = n ? Math.floor((this.box.max.x - this.box.min.x) / CELL) + 1 : 0;
    this.nz = n ? Math.floor((this.box.max.z - this.box.min.z) / CELL) + 1 : 0;
    const count = new Uint32Array(this.nx * this.nz + 1);
    const each = (t: number, f: (cell: number) => void): void => {
      const p = this.pos;
      const o = t * 9;
      const x0 = this.cx(Math.min(p[o]!, p[o + 3]!, p[o + 6]!));
      const x1 = this.cx(Math.max(p[o]!, p[o + 3]!, p[o + 6]!));
      const z0 = this.cz(Math.min(p[o + 2]!, p[o + 5]!, p[o + 8]!));
      const z1 = this.cz(Math.max(p[o + 2]!, p[o + 5]!, p[o + 8]!));
      for (let z = z0; z <= z1; z++) for (let x = x0; x <= x1; x++) f(z * this.nx + x);
    };
    for (let t = 0; t < n; t++) each(t, (c) => count[c + 1]!++);
    for (let i = 1; i < count.length; i++) count[i]! += count[i - 1]!;
    this.start = count;
    this.items = new Uint32Array(count[count.length - 1]!);
    const at = count.slice();
    for (let t = 0; t < n; t++) each(t, (c) => (this.items[at[c]!++] = t));
  }

  private cx(x: number): number {
    return Math.min(this.nx - 1, Math.max(0, Math.floor((x - this.box.min.x) / CELL)));
  }
  private cz(z: number): number {
    return Math.min(this.nz - 1, Math.max(0, Math.floor((z - this.box.min.z) / CELL)));
  }

  /** The highest surface at (x, z), or -Infinity. */
  heightAt(x: number, z: number): number {
    let best = -Infinity;
    if (!this.nx || x < this.box.min.x || x > this.box.max.x || z < this.box.min.z || z > this.box.max.z) return best;
    const p = this.pos;
    const c = this.cz(z) * this.nx + this.cx(x);
    for (let k = this.start[c]!; k < this.start[c + 1]!; k++) {
      const o = this.items[k]! * 9;
      const ax = p[o]!, az = p[o + 2]!;
      const ux = p[o + 3]! - ax, uz = p[o + 5]! - az;
      const vx = p[o + 6]! - ax, vz = p[o + 8]! - az;
      const det = ux * vz - uz * vx;
      if (Math.abs(det) < 1e-6) continue; // a wall has no ground area
      const a = ((x - ax) * vz - (z - az) * vx) / det;
      const b = (ux * (z - az) - uz * (x - ax)) / det;
      if (a < -1e-4 || b < -1e-4 || a + b > 1.0001) continue;
      const y = p[o + 1]! + a * (p[o + 4]! - p[o + 1]!) + b * (p[o + 7]! - p[o + 1]!);
      if (y > best) best = y;
    }
    return best;
  }

  /** True when the ray from `o` along `d` meets a triangle before `far` metres. `d` has length 1. */
  blocks(o: Vector3, d: Vector3, far: number): boolean {
    if (!this.nx) return false;
    const x1 = o.x + d.x * far, z1 = o.z + d.z * far;
    if (Math.max(o.x, x1) < this.box.min.x || Math.min(o.x, x1) > this.box.max.x || Math.max(o.z, z1) < this.box.min.z || Math.min(o.z, z1) > this.box.max.z) return false;
    const steps = Math.ceil((far * Math.hypot(d.x, d.z)) / (CELL / 2)) + 1;
    let last = -1;
    for (let s = 0; s <= steps; s++) {
      const x = o.x + ((x1 - o.x) * s) / steps, z = o.z + ((z1 - o.z) * s) / steps;
      if (x < this.box.min.x || x > this.box.max.x || z < this.box.min.z || z > this.box.max.z) continue;
      const c = this.cz(z) * this.nx + this.cx(x);
      if (c === last) continue;
      last = c;
      for (let k = this.start[c]!; k < this.start[c + 1]!; k++) if (this.hit(this.items[k]! * 9, o, d, far)) return true;
    }
    return false;
  }

  /** Möller–Trumbore, both sides. */
  private hit(i: number, o: Vector3, d: Vector3, far: number): boolean {
    const p = this.pos;
    const ax = p[i]!, ay = p[i + 1]!, az = p[i + 2]!;
    const e1x = p[i + 3]! - ax, e1y = p[i + 4]! - ay, e1z = p[i + 5]! - az;
    const e2x = p[i + 6]! - ax, e2y = p[i + 7]! - ay, e2z = p[i + 8]! - az;
    const px = d.y * e2z - d.z * e2y, py = d.z * e2x - d.x * e2z, pz = d.x * e2y - d.y * e2x;
    const det = e1x * px + e1y * py + e1z * pz;
    if (Math.abs(det) < 1e-8) return false;
    const tx = o.x - ax, ty = o.y - ay, tz = o.z - az;
    const u = (tx * px + ty * py + tz * pz) / det;
    if (u < 0 || u > 1) return false;
    const qx = ty * e1z - tz * e1y, qy = tz * e1x - tx * e1z, qz = tx * e1y - ty * e1x;
    const v = (d.x * qx + d.y * qy + d.z * qz) / det;
    if (v < 0 || u + v > 1) return false;
    const t = (e2x * qx + e2y * qy + e2z * qz) / det;
    return t > 0 && t < far;
  }
}
