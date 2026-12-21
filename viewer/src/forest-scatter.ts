/**
 * Forest trees made in the viewer (scene contract v2.37, brief T08 part B). An area tile has no tree in its file: the viewer scatters them from the
 * layers of the tile and the rule of `manifest.forest`. `pipeline/pipeline/forest.py` (`lattice`, `scatter_lattice`) is the reference of this rule on exact
 * polygons; `hash32` and the ranges below must stay equal to it.
 */
import { BufferAttribute, BufferGeometry, InstancedMesh, MeshBasicMaterial, type Mesh, type Object3D } from 'three';

export interface ForestRule {
  mode: 'viewer';
  spacing_m: number;
  seed: number;
  cap_per_tile: number;
}

/** (a, b, k, seed) -> value: the same numbers are in `forest.GOLDEN_HASH`. */
export const GOLDEN_HASH: [number, number, number, number, number][] = [
  [0, 0, 0, 1, 0x65b9b98e],
  [-3, 7, 2, 1, 0xe3c55dc6],
  [123, -456, 4, 42, 0xa7787076],
];

/** The hash of the scatter rule: two lattice indices, a salt (0 x, 1 z, 2 rank, 3 radius, 4 height) and the seed; every step wraps to 32 bits. */
export function hash32(a: number, b: number, k: number, seed: number): number {
  let h = seed ^ 0x9e3779b9;
  h = Math.imul(h ^ a, 0x85ebca6b);
  h ^= h >>> 13;
  h = Math.imul(h ^ b, 0xc2b2ae35);
  h ^= h >>> 16;
  h = Math.imul(h ^ k, 0x27d4eb2f);
  h ^= h >>> 15;
  h = Math.imul(h, 0x165667b1);
  h ^= h >>> 13;
  return h >>> 0;
}

const JITTER = 0.4;
const RADIUS = [2.6, 3.8] as const;
const HEIGHT = [7.0, 12.0] as const;
/** The cone base sits this far under the layer `forest`, which lies 0.05 m over the terrain: 0.3 m under the terrain, as the pipeline put it. */
const DROP_FROM_FOREST_LAYER_M = 0.35;
/** The size of a cell of the masks (metres) and the window, in cells, in which a mask cell stops a tree: band and building 2 m, road and trail 1 m, water 0. The window is a square, centre cell to centre cell, so it is one cell wider than the margin. */
const CELL_M = 1;
const WINDOW = { road: 2, water: 0, piste: 3, building: 3 } as const;
const BIT = { road: 1, water: 2, piste: 4, building: 8 } as const;

/** Triangles of a layer: positions (x, y, z, ...) and an optional index (the vertices in groups of three). */
export interface Tris {
  pos: ArrayLike<number>;
  index: ArrayLike<number> | null;
}
export interface TileLayers {
  forest: Tris[];
  roads: Tris[];
  water: Tris[];
  pistes: Tris[];
  buildings: Tris[];
}

let maskBuf = new Uint8Array(0);
let idBuf = new Int32Array(0);

/** Call `f(ax, ay, az, bx, by, bz, cx, cy, cz)` for each triangle. */
function eachTri(t: Tris, f: (ax: number, ay: number, az: number, bx: number, by: number, bz: number, cx: number, cy: number, cz: number) => void): void {
  const p = t.pos;
  const n = t.index ? t.index.length : Math.floor(p.length / 3);
  for (let k = 0; k < n; k += 3) {
    const a = 3 * (t.index ? t.index[k]! : k), b = 3 * (t.index ? t.index[k + 1]! : k + 1), c = 3 * (t.index ? t.index[k + 2]! : k + 2);
    f(p[a]!, p[a + 1]!, p[a + 2]!, p[b]!, p[b + 1]!, p[b + 2]!, p[c]!, p[c + 1]!, p[c + 2]!);
  }
}

/**
 * Set the cells of a W x H grid (origin x0, z0, cells of CELL_M) whose centre lies in the triangle (x and z of its corners), row by row:
 * `ids[cell] = id` (`ids` is an Int32Array) or, when `ids` is null, `mask[cell] |= bit`.
 */
function fillTri(x0: number, z0: number, w: number, h: number, ax: number, az: number, bx: number, bz: number, cx: number, cz: number, ids: Int32Array | null, id: number, mask: Uint8Array, bit: number): void {
  const j0 = Math.max(0, Math.ceil((Math.min(az, bz, cz) - z0) / CELL_M - 0.5)), j1 = Math.min(h - 1, Math.floor((Math.max(az, bz, cz) - z0) / CELL_M - 0.5));
  for (let j = j0; j <= j1; j++) {
    const pz = z0 + (j + 0.5) * CELL_M;
    let lo = Infinity, hi = -Infinity;
    // the three edges; an edge counts for the rows from its lower end up to, not including, its upper end
    if ((az <= pz && pz < bz) || (bz <= pz && pz < az)) { const x = ax + ((pz - az) / (bz - az)) * (bx - ax); if (x < lo) lo = x; if (x > hi) hi = x; }
    if ((bz <= pz && pz < cz) || (cz <= pz && pz < bz)) { const x = bx + ((pz - bz) / (cz - bz)) * (cx - bx); if (x < lo) lo = x; if (x > hi) hi = x; }
    if ((cz <= pz && pz < az) || (az <= pz && pz < cz)) { const x = cx + ((pz - cz) / (az - cz)) * (ax - cx); if (x < lo) lo = x; if (x > hi) hi = x; }
    if (lo > hi) continue;
    const i0 = Math.max(0, Math.ceil((lo - x0) / CELL_M - 0.5)), i1 = Math.min(w - 1, Math.floor((hi - x0) / CELL_M - 0.5));
    const row = j * w;
    if (ids) for (let i = i0; i <= i1; i++) ids[row + i] = id;
    else for (let i = i0; i <= i1; i++) mask[row + i] = mask[row + i]! | bit;
  }
}

/** True when a cell with one of `bits` lies within `r` cells (a square window) of cell (i, j). */
function near(mask: Uint8Array, w: number, h: number, i: number, j: number, r: number, bits: number): boolean {
  for (let dj = -r; dj <= r; dj++) {
    const jj = j + dj;
    if (jj < 0 || jj >= h) continue;
    for (let di = -r; di <= r; di++) {
      const ii = i + di;
      if (ii >= 0 && ii < w && (mask[jj * w + ii]! & bits) !== 0) return true;
    }
  }
  return false;
}

export interface Scatter {
  /** Per tree: x, y, z of the base (scene metres). */
  trans: Float32Array;
  /** Per tree: x and z scale (the crown radius) and y scale (the height). */
  scale: Float32Array;
  count: number;
  /** Candidates that fell on wooded ground, before the exclusions and the cap. */
  wooded: number;
}

/**
 * The trees of the tile with scene bounds [x0, z0, x1, z1]. The lattice has one node for each `spacing_m` x `spacing_m` of the scene, anchored at the origin, so the trees do not depend on the tiling.
 * A tree stands on the wooded ground (a triangle of the layer `forest`), not within a margin of a piste band, a road or trail, water or a building (the cells of 1 m that the other
 * layers cover), and the tile keeps at most `cap_per_tile` trees (the lowest ranks stay).
 */
export function scatterTile(bounds: readonly number[], layers: TileLayers, rule: ForestRule): Scatter {
  const [x0, z0, x1, z1] = bounds as [number, number, number, number];
  const w = Math.ceil((x1 - x0) / CELL_M), h = Math.ceil((z1 - z0) / CELL_M);
  if (idBuf.length < w * h) {
    idBuf = new Int32Array(w * h);
    maskBuf = new Uint8Array(w * h);
  }
  const ids = idBuf.subarray(0, w * h), mask = maskBuf.subarray(0, w * h);
  ids.fill(-1);
  mask.fill(0);
  // the wooded ground: for each cell the triangle of the layer `forest` that holds its centre (and the corners of it, for the height)
  const corners: number[] = [];
  for (const t of layers.forest) {
    eachTri(t, (ax, ay, az, bx, by, bz, cx, cy, cz) => {
      const id = corners.length / 9;
      fillTri(x0, z0, w, h, ax, az, bx, bz, cx, cz, ids, id, mask, 0);
      corners.push(ax, ay, az, bx, by, bz, cx, cy, cz);
    });
  }
  if (!corners.length) return { trans: new Float32Array(0), scale: new Float32Array(0), count: 0, wooded: 0 };
  for (const [list, bit] of [[layers.roads, BIT.road], [layers.water, BIT.water], [layers.pistes, BIT.piste], [layers.buildings, BIT.building]] as const) {
    for (const t of list) eachTri(t, (ax, _ay, az, bx, _by, bz, cx, _cy, cz) => fillTri(x0, z0, w, h, ax, az, bx, bz, cx, cz, null, 0, mask, bit));
  }
  const s = rule.spacing_m, seed = rule.seed;
  const cand: { x: number; z: number; rank: number; r: number; hgt: number; tri: number }[] = [];
  let wooded = 0;
  for (let b = Math.floor(z0 / s) - 1; b <= Math.ceil(z1 / s) + 1; b++) {
    for (let a = Math.floor(x0 / s) - 1; a <= Math.ceil(x1 / s) + 1; a++) {
      const x = (a + (hash32(a, b, 0, seed) / 4294967296 - 0.5) * 2 * JITTER) * s;
      const z = (b + (hash32(a, b, 1, seed) / 4294967296 - 0.5) * 2 * JITTER) * s;
      if (x < x0 || x >= x1 || z < z0 || z >= z1) continue; // the tile holds a point with x0 <= x < x1 and z0 <= z < z1 (`Tiling.index`: a border belongs to the tile east or south of it)
      const i = Math.min(w - 1, Math.floor((x - x0) / CELL_M)), j = Math.min(h - 1, Math.floor((z - z0) / CELL_M));
      const id = ids[j * w + i]!;
      if (id < 0) continue;
      wooded++;
      if ((mask[j * w + i]! & BIT.water) !== 0 || near(mask, w, h, i, j, WINDOW.road, BIT.road) || near(mask, w, h, i, j, WINDOW.piste, BIT.piste) || near(mask, w, h, i, j, WINDOW.building, BIT.building)) continue;
      const u = (k: number): number => hash32(a, b, k, seed) / 4294967296;
      cand.push({ x, z, rank: u(2), r: RADIUS[0] + u(3) * (RADIUS[1] - RADIUS[0]), hgt: HEIGHT[0] + u(4) * (HEIGHT[1] - HEIGHT[0]), tri: id });
    }
  }
  let keep = cand;
  if (cand.length > rule.cap_per_tile) keep = [...cand].sort((p, q) => p.rank - q.rank).slice(0, rule.cap_per_tile);
  const trans = new Float32Array(3 * keep.length), scale = new Float32Array(3 * keep.length);
  keep.forEach((c, n) => {
    const o = 9 * c.tri;
    const ax = corners[o]!, ay = corners[o + 1]!, az = corners[o + 2]!, bx = corners[o + 3]!, by = corners[o + 4]!, bz = corners[o + 5]!, cx = corners[o + 6]!, cy = corners[o + 7]!, cz = corners[o + 8]!;
    const det = (bz - cz) * (ax - cx) + (cx - bx) * (az - cz);
    const l1 = ((bz - cz) * (c.x - cx) + (cx - bx) * (c.z - cz)) / det, l2 = ((cz - az) * (c.x - cx) + (ax - cx) * (c.z - cz)) / det;
    trans[3 * n] = c.x;
    trans[3 * n + 1] = l1 * ay + l2 * by + (1 - l1 - l2) * cy - DROP_FROM_FOREST_LAYER_M;
    trans[3 * n + 2] = c.z;
    scale[3 * n] = c.r;
    scale[3 * n + 1] = c.hgt;
    scale[3 * n + 2] = c.r;
  });
  return { trans, scale, count: keep.length, wooded };
}

const lin = (c: number): number => {
  const x = c / 255;
  return Math.round(255 * (x <= 0.04045 ? x / 12.92 : ((x + 0.055) / 1.055) ** 2.4));
};
const BASE = [52, 88, 56].map(lin);
const TIP = [84, 122, 76].map(lin);

/** The prototype tree: a six-sided cone of radius 1 and height 1 without a base, flat shaded, base ring at y = 0 (`forest.prototype`). */
function protoGeometry(): BufferGeometry {
  const pos: number[] = [], col: number[] = [];
  for (let k = 0; k < 6; k++) {
    const a0 = (k / 6) * 2 * Math.PI, a1 = ((k + 1) / 6) * 2 * Math.PI;
    pos.push(Math.cos(a0), 0, Math.sin(a0), 0, 1, 0, Math.cos(a1), 0, Math.sin(a1)); // counter-clockwise seen from outside
    col.push(...BASE, ...TIP, ...BASE);
  }
  const g = new BufferGeometry();
  g.setAttribute('position', new BufferAttribute(new Float32Array(pos), 3));
  g.setAttribute('color', new BufferAttribute(new Uint8Array(col), 3, true));
  g.computeVertexNormals();
  return g;
}

/** The node `forest_trees` of a tile: the instances of one prototype, each with a translation and a scale (what `EXT_mesh_gpu_instancing` gave before v2.37). `ingest` gives it its material. */
export function forestTrees(s: Scatter): InstancedMesh {
  const mesh = new InstancedMesh(protoGeometry(), new MeshBasicMaterial(), s.count);
  const m = mesh.instanceMatrix.array as Float32Array;
  for (let n = 0; n < s.count; n++) {
    m.fill(0, 16 * n, 16 * n + 16);
    m[16 * n] = s.scale[3 * n]!;
    m[16 * n + 5] = s.scale[3 * n + 1]!;
    m[16 * n + 10] = s.scale[3 * n + 2]!;
    m[16 * n + 12] = s.trans[3 * n]!;
    m[16 * n + 13] = s.trans[3 * n + 1]!;
    m[16 * n + 14] = s.trans[3 * n + 2]!;
    m[16 * n + 15] = 1;
  }
  mesh.instanceMatrix.needsUpdate = true;
  mesh.name = 'forest_trees';
  return mesh;
}

/** What the scatter cost since the page opened (tests and the report read it through `window.__town.forest()`). */
export const forestStats = { tiles: 0, trees: 0, totalMs: 0, maxMs: 0, maxMsTrees: 0 };

const BUILDING_LAYERS = ['roofs', 'walls', 'landmarks', 'landmarks_unlit'];

/** Scatter the trees of a loaded tile (`group`, the parsed glTF scene) and add the node `forest_trees` to it. Call before `ingest`. */
export function addViewerForest(group: Object3D, bounds: readonly number[], rule: ForestRule): void {
  const t0 = performance.now();
  const layers: TileLayers = { forest: [], roads: [], water: [], pistes: [], buildings: [] };
  group.traverse((o: Object3D) => {
    const mesh = o as Mesh;
    if (!mesh.isMesh) return;
    const name = o.name || o.parent?.name || '';
    const target = name === 'forest' || name === 'roads' || name === 'water' || name === 'pistes' ? layers[name] : BUILDING_LAYERS.includes(name) ? layers.buildings : null;
    const pos = mesh.geometry.getAttribute('position') as BufferAttribute | undefined;
    if (target && pos) target.push({ pos: pos.array, index: mesh.geometry.index ? mesh.geometry.index.array : null });
  });
  const s = scatterTile(bounds, layers, rule);
  if (s.count) group.add(forestTrees(s));
  const ms = performance.now() - t0;
  forestStats.tiles++;
  forestStats.trees += s.count;
  forestStats.totalMs += ms;
  if (ms > forestStats.maxMs) {
    forestStats.maxMs = ms;
    forestStats.maxMsTrees = s.count;
  }
}
