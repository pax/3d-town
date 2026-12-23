/** Lines on the edges of a mesh (the looks "Rețea" and "Lut"). The monument pages use this file too: `experiments/monument_kit/edges.mjs` writes it to `site/edges.js`. No import except three. */
import { InterleavedBuffer, InterleavedBufferAttribute, BufferGeometry, LineSegments, ShaderMaterial, type BufferAttribute, type Camera, type Mesh, type WebGLRenderer } from 'three';

export interface EdgeOptions {
  /** true: leave out an edge between two faces of one plane (the diagonal of a wall). false: every edge. */
  crease: boolean;
  /** true: leave out upright faces (the hidden walls at the edges of a terrain tile). */
  noWalls?: boolean;
  /** Metres for one unit of the geometry. */
  scale?: number;
  /** Vertices closer than this (metres) are one vertex. */
  weld?: number;
}

/** Edges as pairs of points, the longest first: `data` = x, y, z, length (metres) for each end; `lengths[i]`: the smallest length in bucket i, `ends[i]`: the edges up to and with bucket i. */
export interface Edges { data: Float32Array; lengths: Float32Array; ends: Uint32Array; count: number }

const FLAT = 0.9995; // cosine: faces with a smaller angle (1.8 degrees) are one plane
const BUCKETS = 128;
const PER_OCTAVE = 6;
const bucketOf = (len: number): number => Math.min(BUCKETS - 1, Math.max(0, Math.floor((14 - Math.log2(Math.max(len, 1e-6))) * PER_OCTAVE)));
const tableSize = (n: number): number => { let s = 16; while (s < n * 2) s *= 2; return s; };

export function findEdges(pos: BufferAttribute | InterleavedBufferAttribute, index: BufferAttribute | null, o: EdgeOptions): Edges {
  const scale = o.scale ?? 1;
  const q = scale / (o.weld ?? 0.01);
  const n = pos.count;
  const xyz = new Float32Array(n * 3);
  const iq = new Int32Array(n * 3);
  for (let i = 0; i < n; i++) {
    iq[i * 3] = Math.round((xyz[i * 3] = pos.getX(i)) * q);
    iq[i * 3 + 1] = Math.round((xyz[i * 3 + 1] = pos.getY(i)) * q);
    iq[i * 3 + 2] = Math.round((xyz[i * 3 + 2] = pos.getZ(i)) * q);
  }
  // vertices at one place get one id (hash table with open addressing)
  const id = new Int32Array(n);
  let mask = tableSize(n) - 1;
  let table = new Int32Array(mask + 1).fill(-1);
  for (let i = 0; i < n; i++) {
    const x = iq[i * 3]!, y = iq[i * 3 + 1]!, z = iq[i * 3 + 2]!;
    let h = Math.imul(x, 73856093) ^ Math.imul(y, 19349663) ^ Math.imul(z, 83492791);
    h = (h ^ (h >>> 15)) & mask;
    for (;;) {
      const j = table[h]!;
      if (j < 0) { table[h] = i; id[i] = i; break; }
      if (iq[j * 3] === x && iq[j * 3 + 1] === y && iq[j * 3 + 2] === z) { id[i] = j; break; }
      h = (h + 1) & mask;
    }
  }
  const tris = Math.floor((index ? index.count : n) / 3);
  mask = tableSize(tris * 3) - 1;
  table = new Int32Array(mask + 1).fill(-1);
  const ends = new Int32Array(tris * 6);
  const normal = new Float32Array(tris * 9); // the normal of the first face of each edge
  const state = new Uint8Array(tris * 3); // 0: one face, 1: only faces of one plane, 2: a real edge
  let count = 0;
  const v = [0, 0, 0];
  for (let t = 0; t < tris; t++) {
    for (let c = 0; c < 3; c++) v[c] = id[index ? index.getX(t * 3 + c) : t * 3 + c]!;
    const a = v[0]! * 3, b = v[1]! * 3, d = v[2]! * 3;
    const ux = xyz[b]! - xyz[a]!, uy = xyz[b + 1]! - xyz[a + 1]!, uz = xyz[b + 2]! - xyz[a + 2]!;
    const wx = xyz[d]! - xyz[a]!, wy = xyz[d + 1]! - xyz[a + 1]!, wz = xyz[d + 2]! - xyz[a + 2]!;
    let nx = uy * wz - uz * wy, ny = uz * wx - ux * wz, nz = ux * wy - uy * wx;
    const l = Math.hypot(nx, ny, nz);
    if (a === b || b === d || a === d || !(l > 0)) continue;
    nx /= l; ny /= l; nz /= l;
    if (o.noWalls && Math.abs(ny) < 0.02) continue;
    for (let c = 0; c < 3; c++) {
      const p = Math.min(v[c]!, v[(c + 1) % 3]!), r = Math.max(v[c]!, v[(c + 1) % 3]!);
      let h = Math.imul(p, 73856093) ^ Math.imul(r, 19349663);
      h = (h ^ (h >>> 15)) & mask;
      for (;;) {
        const e = table[h]!;
        if (e < 0) {
          table[h] = count;
          ends[count * 2] = p; ends[count * 2 + 1] = r;
          normal[count * 3] = nx; normal[count * 3 + 1] = ny; normal[count * 3 + 2] = nz;
          count++;
          break;
        }
        if (ends[e * 2] === p && ends[e * 2 + 1] === r) {
          const dot = Math.abs(normal[e * 3]! * nx + normal[e * 3 + 1]! * ny + normal[e * 3 + 2]! * nz);
          if (dot < FLAT) state[e] = 2;
          else if (state[e] === 0) state[e] = 1;
          break;
        }
        h = (h + 1) & mask;
      }
    }
  }
  // sort by length (buckets of a sixth of an octave), the longest first
  const len = new Float32Array(count);
  const bucket = new Uint8Array(count);
  const size = new Uint32Array(BUCKETS);
  for (let e = 0; e < count; e++) {
    if (o.crease && state[e] === 1) { bucket[e] = 255; continue; }
    const p = ends[e * 2]! * 3, r = ends[e * 2 + 1]! * 3;
    len[e] = Math.hypot(xyz[p]! - xyz[r]!, xyz[p + 1]! - xyz[r + 1]!, xyz[p + 2]! - xyz[r + 2]!) * scale;
    size[(bucket[e] = bucketOf(len[e]!))]!++;
  }
  const cum = new Uint32Array(BUCKETS);
  const next = new Uint32Array(BUCKETS);
  const lengths = new Float32Array(BUCKETS);
  let total = 0;
  for (let i = 0; i < BUCKETS; i++) {
    next[i] = total;
    cum[i] = total += size[i]!;
    lengths[i] = 2 ** (14 - (i + 1) / PER_OCTAVE);
  }
  const data = new Float32Array(total * 8);
  for (let e = 0; e < count; e++) {
    if (bucket[e] === 255) continue;
    let k = next[bucket[e]!]!++ * 8;
    for (let c = 0; c < 2; c++) {
      const p = ends[e * 2 + c]! * 3;
      data[k++] = xyz[p]!; data[k++] = xyz[p + 1]!; data[k++] = xyz[p + 2]!; data[k++] = len[e]!;
    }
  }
  return { data, lengths, ends: cum, count: total };
}

/** The number of edges with a length of `min` metres or more (up to one bucket too many). */
export function edgesFrom(e: Pick<Edges, 'lengths' | 'ends'>, min: number): number {
  let i = 0;
  while (i < BUCKETS - 1 && e.lengths[i]! > min) i++;
  return e.ends[i]!;
}

/** An edge comes in when it is longer than FADE[0] pixels on the screen and is complete at FADE[1]: far away, a dense mesh does not turn grey. */
export const FADE: readonly [number, number] = [5, 16];

export function lineMaterial(colour = 0x2b211a, opacity = 0.6, fade = FADE): ShaderMaterial {
  return new ShaderMaterial({
    userData: { fade },
    transparent: true,
    depthWrite: false,
    uniforms: { uH: { value: 1000 }, uFade: { value: [fade[0], fade[1]] }, uCol: { value: [16, 8, 0].map((s) => ((colour >> s) & 255) / 255) }, uAlpha: { value: opacity } },
    // `ppm`: pixels for one metre. The line moves a little towards the camera (along the view ray: it does not shift on the screen), so that the faces do not cut it.
    vertexShader: `attribute float len; uniform float uH; uniform vec2 uFade; varying float vA;
void main() {
  vec4 mv = modelViewMatrix * vec4(position, 1.0);
  bool ortho = projectionMatrix[2][3] == 0.0;
  float ppm = projectionMatrix[1][1] * 0.5 * uH / (ortho ? 1.0 : max(-mv.z, 0.01));
  vA = smoothstep(uFade.x, uFade.y, len * ppm);
  float pull = 0.04 + 1.5 / ppm;
  if (ortho) mv.z += pull; else mv.xyz *= 1.0 - min(pull / max(-mv.z, 0.01), 0.5);
  gl_Position = projectionMatrix * mv;
}`,
    fragmentShader: `uniform vec3 uCol; uniform float uAlpha; varying float vA;
void main() { if (vA < 0.01) discard; gl_FragColor = vec4(uCol, uAlpha * vA); }`,
  });
}

/** The lines of a mesh as its child: they hide, move and go away with it. Call `dispose` of the geometry with the mesh. */
export function meshLines(mesh: Mesh, material: ShaderMaterial, o: EdgeOptions): LineSegments {
  const g = mesh.geometry;
  const e = findEdges(g.getAttribute('position') as BufferAttribute, g.index, o);
  const buf = new InterleavedBuffer(e.data, 4);
  const lg = new BufferGeometry();
  lg.setAttribute('position', new InterleavedBufferAttribute(buf, 3, 0));
  lg.setAttribute('len', new InterleavedBufferAttribute(buf, 1, 3));
  if (!g.boundingSphere) g.computeBoundingSphere();
  lg.boundingSphere = g.boundingSphere;
  const fade = material.userData.fade as readonly [number, number];
  const lines = new LineSegments(lg, material);
  lines.name = 'mesh-lines';
  lines.renderOrder = 1;
  lines.raycast = () => {};
  // Draw only the edges that are long enough to see.
  lines.onBeforeRender = (r: unknown, _s: unknown, camera: Camera) => {
    const renderer = r as WebGLRenderer;
    const h = renderer.domElement.height;
    const dpr = renderer.getPixelRatio();
    material.uniforms.uH!.value = h;
    material.uniforms.uFade!.value = [fade[0] * dpr, fade[1] * dpr];
    material.uniformsNeedUpdate = true;
    const p = camera.projectionMatrix.elements;
    let ppm = p[5]! * 0.5 * h;
    if (p[11] !== 0) {
      const s = lg.boundingSphere!.clone().applyMatrix4(lines.matrixWorld);
      ppm /= Math.max(0.5, Math.hypot(camera.matrixWorld.elements[12]! - s.center.x, camera.matrixWorld.elements[13]! - s.center.y, camera.matrixWorld.elements[14]! - s.center.z) - s.radius);
    }
    lg.setDrawRange(0, 2 * edgesFrom(e, (fade[0] * dpr) / ppm));
  };
  return lines;
}
