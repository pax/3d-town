// Builds a small synthetic release that follows docs/specs/scene-contract.md (schema 1).
// Output: viewer/public/towns/fixture/{manifest.json, scene.glb, buildings.json}
// Run: pnpm fixture
import { createHash } from 'node:crypto';
import { gzipSync } from 'node:zlib';
import { mkdirSync, writeFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const outDir = join(dirname(fileURLToPath(import.meta.url)), '..', 'public', 'towns', 'fixture');
mkdirSync(outDir, { recursive: true });

const SIZE = 300; // detailed square
const BUFFER = 100; // context ring
const HALF = SIZE / 2 + BUFFER; // terrain half-extent
const STEP = 10;

// ---- helpers -------------------------------------------------------------
const srgb = (hex) => {
  const c = [(hex >> 16) & 255, (hex >> 8) & 255, hex & 255].map((v) => v / 255);
  return c.map((v) => (v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4));
};
function rng(seed) {
  let a = seed >>> 0;
  return () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}
const rand = rng(1);
const sub = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]];
const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
const dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
const norm = (a) => {
  const l = Math.hypot(...a) || 1;
  return [a[0] / l, a[1] / l, a[2] / l];
};

// Sloped terrain with gentle relief. Elevation at the origin is 0.
const terrainH = (x, z) => 0.03 * x - 0.02 * z + 3 * Math.sin(x / 60) * Math.cos(z / 70) - 0;
const terrainN = (x, z) => {
  const e = 1;
  const dx = (terrainH(x + e, z) - terrainH(x - e, z)) / (2 * e);
  const dz = (terrainH(x, z + e) - terrainH(x, z - e)) / (2 * e);
  return norm([-dx, 1, -dz]);
};

class Mesh {
  constructor(name, withFid) {
    this.name = name;
    this.withFid = withFid;
    this.pos = [];
    this.nrm = [];
    this.col = [];
    this.fid = [];
  }
  // Triangle. `hint` is a direction the face normal must point toward; the winding flips if needed.
  tri(a, b, c, color, fid = 0, hint = [0, 1, 0], normals = null) {
    let n = norm(cross(sub(b, a), sub(c, a)));
    if (dot(n, hint) < 0) {
      [b, c] = [c, b];
      if (normals) normals = [normals[0], normals[2], normals[1]];
      n = n.map((v) => -v);
    }
    for (const [i, p] of [a, b, c].entries()) {
      this.pos.push(...p);
      this.nrm.push(...(normals ? normals[i] : n));
      this.col.push(...color);
      this.fid.push(fid);
    }
  }
  quad(a, b, c, d, color, fid, hint) {
    this.tri(a, b, c, color, fid, hint);
    this.tri(a, c, d, color, fid, hint);
  }
  get tris() {
    return this.pos.length / 9;
  }
}

// ---- layers --------------------------------------------------------------
const terrain = new Mesh('terrain', false);
const roads = new Mesh('roads', false);
const water = new Mesh('water', false);
const green = new Mesh('green', false);
const walls = new Mesh('walls', true);
const roofs = new Mesh('roofs', true);
const context = new Mesh('context', true);
const landmarks = new Mesh('landmarks', true);
const trees = new Mesh('trees', false);

// Terrain: grid of quads with smooth normals and slight colour variation.
for (let x = -HALF; x < HALF; x += STEP) {
  for (let z = -HALF; z < HALF; z += STEP) {
    const p = (px, pz) => [px, terrainH(px, pz), pz];
    const n = (px, pz) => terrainN(px, pz);
    const t = 0.5 + 0.5 * Math.sin(x / 37) * Math.cos(z / 29);
    const base = [0x7c9a5a, 0x8aa463];
    const col = srgb(0x7c9a5a).map((v, i) => v + (srgb(0x95a96a)[i] - v) * t);
    const a = p(x, z), b = p(x, z + STEP), c = p(x + STEP, z + STEP), d = p(x + STEP, z);
    const na = n(x, z), nb = n(x, z + STEP), nc = n(x + STEP, z + STEP), nd = n(x + STEP, z);
    terrain.tri(a, b, d, col, 0, [0, 1, 0], [na, nb, nd]);
    terrain.tri(b, c, d, col, 0, [0, 1, 0], [nb, nc, nd]);
    void base;
  }
}

// Draped flat patch: a rect of cells at height terrain + lift.
function drapeRect(mesh, x0, z0, x1, z1, color, lift, cell = 4) {
  for (let x = x0; x < x1; x += cell) {
    for (let z = z0; z < z1; z += cell) {
      const xe = Math.min(x + cell, x1), ze = Math.min(z + cell, z1);
      const p = (px, pz) => [px, terrainH(px, pz) + lift, pz];
      mesh.quad(p(x, z), p(x, ze), p(xe, ze), p(xe, z), color, 0, [0, 1, 0]);
    }
  }
}
// Draped ribbon along a polyline function z = f(x) (or x = f(z) when swap).
function drapeRibbon(mesh, f, from, to, width, color, lift, swap = false) {
  const step = 4;
  const pt = (s, off) => {
    const e = 0.5;
    const c = f(s), c2 = f(s + e);
    const dx = swap ? c2 - c : e, dz = swap ? e : c2 - c;
    const l = Math.hypot(dx, dz);
    const nx = -dz / l, nz = dx / l;
    const px = (swap ? c : s) + nx * off, pz = (swap ? s : c) + nz * off;
    return [px, terrainH(px, pz) + lift, pz];
  };
  for (let s = from; s < to; s += step) {
    const s2 = Math.min(s + step, to);
    mesh.quad(pt(s, -width / 2), pt(s2, -width / 2), pt(s2, width / 2), pt(s, width / 2), color, 0, [0, 1, 0]);
  }
}

const roadCol = srgb(0x9a9890), plazaCol = srgb(0xb9b3a4);
drapeRibbon(roads, (x) => 30 + 8 * Math.sin(x / 50), -HALF, HALF, 8, roadCol, 0.08);
drapeRibbon(roads, (z) => -50 + 5 * Math.sin(z / 40), -HALF, HALF, 6, roadCol, 0.08, true);
drapeRect(roads, -30, -50, 40, -5, plazaCol, 0.1);
drapeRibbon(water, (x) => 150 + 10 * Math.sin(x / 40), -HALF, HALF, 14, srgb(0x4f86a8), 0.06);
drapeRect(green, -140, 40, -70, 100, srgb(0x5e8f4a), 0.05);

// Trees: cones on the green patch and along the street.
function tree(x, z) {
  const y = terrainH(x, z);
  const h = 6 + rand() * 3, r = 2 + rand();
  const top = [x, y + h, z];
  const n = 6;
  const ring = [...Array(n)].map((_, i) => [x + r * Math.cos((i / n) * Math.PI * 2), y + 1.5, z + r * Math.sin((i / n) * Math.PI * 2)]);
  const col = srgb(0x3f7a3a);
  for (let i = 0; i < n; i++) trees.tri(top, ring[i], ring[(i + 1) % n], col, 0, [(ring[i][0] + ring[(i + 1) % n][0]) / 2 - x, 1, (ring[i][2] + ring[(i + 1) % n][2]) / 2 - z]);
}
for (let i = 0; i < 12; i++) tree(-135 + rand() * 60, 45 + rand() * 50);

// ---- buildings -----------------------------------------------------------
// roof: gabled | hipped | flat. height_m is the ridge height above the base, eave_m the wall height.
const B = [
  { fid: 1, x: -90, z: -60, w: 24, d: 12, rot: 0, eave: 7.5, ridge: 12.8, roof: 'gabled', method: 'eubucco_estimate', name: 'Casa Roșie', pitch: 45, floor: 1.5, wall: 0xd8b48a, rf: 0xa8483a },
  { fid: 2, x: -20, z: -70, w: 20, d: 14, rot: 0, eave: 9.3, ridge: 14.0, roof: 'gabled', method: 'osm_height', pitch: 40, floor: 1.5, wall: 0xe3d3a6, rf: 0x9b4a3c },
  { fid: 3, x: 20, z: -75, w: 18, d: 12, rot: 0, eave: 6.0, ridge: 10.1, roof: 'gabled', method: 'osm_levels', levels: 2, wall: 0xc9d4b0, rf: 0x8a4a3e },
  { fid: 4, x: 60, z: -60, w: 26, d: 14, rot: 10, eave: 10.4, ridge: 16.2, roof: 'gabled', method: 'override', name: 'Hotel Central', wall: 0xe0c0a0, rf: 0x7a3c34 },
  { fid: 5, x: -100, z: -10, w: 16, d: 16, rot: 0, eave: 6.2, ridge: 10.0, roof: 'hipped', method: 'eubucco_estimate', wall: 0xcfc4b0, rf: 0xa05446 },
  { fid: 6, x: 30, z: 70, w: 22, d: 12, rot: 0, eave: 8.1, ridge: 12.4, roof: 'gabled', method: 'eubucco_estimate', wall: 0xd9c6a0, rf: 0x8d4538 },
  { fid: 7, x: -20, z: 70, w: 14, d: 14, rot: 0, eave: 8.0, ridge: 8.0, roof: 'flat', method: 'default', floor: 0.3, wall: 0xbfbab0, rf: 0x7d7a74 },
  { fid: 8, x: 90, z: 10, w: 20, d: 12, rot: 90, eave: 5.1, ridge: 8.9, roof: 'gabled', method: 'eubucco_estimate', wall: 0xe6d9b8, rf: 0xa6513f },
];
const CTX = [
  { fid: 9, x: -200, z: 60, w: 30, d: 20, rot: 0, h: 12, method: 'eubucco_estimate' },
  { fid: 10, x: 170, z: -150, w: 24, d: 18, rot: 20, h: 9, method: 'default' },
  { fid: 11, x: 190, z: 60, w: 18, d: 18, rot: 0, h: 14, method: 'eubucco_estimate' },
];
const LM = { fid: 12, x: 10, z: -30, w: 12, d: 12, rot: 0, eave: 30, ridge: 44, roof: 'hipped', method: 'landmark_model', name: 'Turnul Sfatului', wall: 0xd8cfc0, rf: 0x3f6b5a };

const meta = {};

function corners(b) {
  const r = (b.rot * Math.PI) / 180, c = Math.cos(r), s = Math.sin(r);
  return [[-b.w / 2, -b.d / 2], [b.w / 2, -b.d / 2], [b.w / 2, b.d / 2], [-b.w / 2, b.d / 2]].map(([lx, lz]) => [b.x + lx * c - lz * s, b.z + lx * s + lz * c]);
}

function building(b, wallMesh, roofMesh, flatTop) {
  const cs = corners(b);
  const base = Math.min(...cs.map(([x, z]) => terrainH(x, z))) - 0.3;
  const eave = flatTop ? b.h : b.eave;
  const ridge = flatTop ? b.h : b.ridge;
  const wallCol = srgb(flatTop ? 0xb4b4b0 : b.wall), roofCol = srgb(flatTop ? 0xa4a4a0 : b.rf);
  const centre = [b.x, base + eave / 2, b.z];
  const lo = cs.map(([x, z]) => [x, base, z]);
  const hi = cs.map(([x, z]) => [x, base + eave, z]);
  for (let i = 0; i < 4; i++) {
    const j = (i + 1) % 4;
    const mid = [(lo[i][0] + lo[j][0]) / 2, 0, (lo[i][2] + lo[j][2]) / 2];
    wallMesh.quad(lo[i], lo[j], hi[j], hi[i], wallCol, b.fid, [mid[0] - centre[0], 0, mid[2] - centre[2]]);
  }
  const rise = ridge - eave;
  const roofHint = (pts) => {
    const m = [0, 1, 2].map((k) => pts.reduce((a, p) => a + p[k], 0) / pts.length);
    return [m[0] - centre[0], m[1] - centre[1], m[2] - centre[2]];
  };
  if (flatTop || b.roof === 'flat' || rise <= 0.01) {
    roofMesh.quad(hi[0], hi[1], hi[2], hi[3], roofCol, b.fid, [0, 1, 0]);
    return;
  }
  const mid = (a, c, y) => [(a[0] + c[0]) / 2, y, (a[2] + c[2]) / 2];
  if (b.roof === 'gabled') {
    // ridge runs along local x: from the middle of edge 3-0 to the middle of edge 1-2
    const r0 = mid(hi[3], hi[0], base + ridge), r1 = mid(hi[1], hi[2], base + ridge);
    const q1 = [hi[0], hi[1], r1, r0], q2 = [hi[2], hi[3], r0, r1];
    roofMesh.quad(...q1, roofCol, b.fid, roofHint(q1));
    roofMesh.quad(...q2, roofCol, b.fid, roofHint(q2));
    const g1 = [hi[1], hi[2], r1], g2 = [hi[3], hi[0], r0];
    roofMesh.tri(...g1, wallCol, b.fid, roofHint(g1));
    roofMesh.tri(...g2, wallCol, b.fid, roofHint(g2));
  } else {
    // hipped: ridge shortened by half the depth at both ends (a pyramid when w == d)
    const r = (b.rot * Math.PI) / 180, c = Math.cos(r), s = Math.sin(r);
    const ex = Math.max(0, b.w / 2 - b.d / 2);
    const rp = (lx) => [b.x + lx * c, base + ridge, b.z + lx * s];
    const r0 = rp(-ex), r1 = rp(ex);
    const f = [[hi[0], hi[1], r1, r0], [hi[2], hi[3], r0, r1]];
    for (const q of f) roofMesh.quad(...q, roofCol, b.fid, roofHint(q));
    const e = [[hi[1], hi[2], r1], [hi[3], hi[0], r0]];
    for (const t of e) roofMesh.tri(...t, roofCol, b.fid, roofHint(t));
  }
}

const round1 = (v) => Math.round(v * 10) / 10;
const sources = {
  eubucco_estimate: (b) => ({ dataset: 'EUBUCCO v0.2', id: `RO12-${100000 + b.fid * 37}`, iou: round1(0.7 + (b.fid % 3) * 0.1), interval_m: [round1(b.ridge * 0.85), round1(b.ridge * 1.2)] }),
  osm_height: () => ({ dataset: 'OpenStreetMap', id: 'height tag' }),
  osm_levels: (b) => ({ dataset: 'OpenStreetMap', id: `building:levels=${b.levels}` }),
  override: () => ({ dataset: 'towns/fixture/overrides', id: 'review-2026-12-01' }),
  landmark_model: () => ({ dataset: 'Model parametric', id: 'turnul-sfatului' }),
  default: () => ({ dataset: 'Valoare implicită', id: '8 m' }),
};
for (const b of B) {
  building(b, walls, roofs, false);
  meta[b.fid] = {
    osm: `way/${5000000 + b.fid * 11}`,
    ...(b.name ? { name: b.name } : {}),
    kind: 'building',
    height_m: b.ridge,
    eave_m: b.eave,
    levels: b.levels ?? null,
    ...(b.pitch ? { roof_pitch_deg: b.pitch } : {}),
    ...(b.floor !== undefined ? { floor_m: b.floor } : {}),
    roof_shape: b.roof,
    height_method: b.method,
    height_source: sources[b.method](b),
    centroid: [b.x, b.z],
  };
}
for (const b of CTX) {
  building(b, context, context, true);
  meta[b.fid] = {
    osm: `way/${6000000 + b.fid * 13}`,
    kind: 'context',
    height_m: b.h,
    eave_m: b.h,
    levels: null,
    roof_shape: 'flat',
    height_method: b.method,
    height_source: b.method === 'default' ? sources.default() : sources.eubucco_estimate({ fid: b.fid, ridge: b.h }),
    centroid: [b.x, b.z],
  };
}
building(LM, landmarks, landmarks, false);
meta[LM.fid] = {
  osm: 'way/7000012', name: LM.name, kind: 'landmark', height_m: LM.ridge, eave_m: LM.eave, levels: null,
  roof_shape: 'hipped', height_method: 'landmark_model', height_source: sources.landmark_model(), centroid: [LM.x, LM.z],
};

// ---- GLB writer ----------------------------------------------------------
const layers = [terrain, roads, water, green, walls, roofs, context, landmarks, trees];
const bin = [];
let binLen = 0;
const bufferViews = [], accessors = [], meshes = [], nodes = [];
function addAccessor(data, type, count, comps, minmax) {
  const buf = Buffer.from(new Float32Array(data).buffer);
  const pad = (4 - (binLen % 4)) % 4;
  if (pad) { bin.push(Buffer.alloc(pad)); binLen += pad; }
  bufferViews.push({ buffer: 0, byteOffset: binLen, byteLength: buf.length, target: 34962 });
  bin.push(buf); binLen += buf.length;
  const acc = { bufferView: bufferViews.length - 1, componentType: 5126, count, type };
  if (minmax) {
    const mn = Array(comps).fill(Infinity), mx = Array(comps).fill(-Infinity);
    for (let i = 0; i < count; i++) for (let k = 0; k < comps; k++) { mn[k] = Math.min(mn[k], data[i * comps + k]); mx[k] = Math.max(mx[k], data[i * comps + k]); }
    acc.min = mn; acc.max = mx;
  }
  accessors.push(acc);
  return accessors.length - 1;
}
for (const m of layers) {
  const count = m.pos.length / 3;
  const attributes = {
    POSITION: addAccessor(m.pos, 'VEC3', count, 3, true),
    NORMAL: addAccessor(m.nrm, 'VEC3', count, 3, false),
    COLOR_0: addAccessor(m.col, 'VEC3', count, 3, false),
  };
  if (m.withFid) attributes._FEATURE_ID = addAccessor(m.fid, 'SCALAR', count, 1, false);
  meshes.push({ name: m.name, primitives: [{ attributes, mode: 4 }] });
  nodes.push({ name: m.name, mesh: meshes.length - 1 });
}
const json = {
  asset: { version: '2.0', generator: 'viewer/scripts/make-fixture.mjs' },
  scene: 0,
  scenes: [{ nodes: nodes.map((_, i) => i) }],
  nodes, meshes, accessors, bufferViews,
  buffers: [{ byteLength: binLen + ((4 - (binLen % 4)) % 4) }],
};
let jsonBuf = Buffer.from(JSON.stringify(json));
jsonBuf = Buffer.concat([jsonBuf, Buffer.alloc((4 - (jsonBuf.length % 4)) % 4, 0x20)]);
const binBuf = Buffer.concat([...bin, Buffer.alloc((4 - (binLen % 4)) % 4)]);
const total = 12 + 8 + jsonBuf.length + 8 + binBuf.length;
const head = Buffer.alloc(12); head.write('glTF', 0, 'latin1'); head.writeUInt32LE(2, 4); head.writeUInt32LE(total, 8);
const ch = (len, type) => { const h = Buffer.alloc(8); h.writeUInt32LE(len, 0); h.write(type, 4, 'latin1'); return h; };
const glb = Buffer.concat([head, ch(jsonBuf.length, 'JSON'), jsonBuf, ch(binBuf.length, 'BIN\0'), binBuf]);
writeFileSync(join(outDir, 'scene.glb'), glb);

const buildingsJson = Buffer.from(JSON.stringify({ schema: 1, buildings: meta }, null, 1));
writeFileSync(join(outDir, 'buildings.json'), buildingsJson);

// Brief 80 (contract v2.21): invented addresses, a POI and a wikipedia tag for three buildings.
const infoJson = Buffer.from(JSON.stringify({
  schema: 1,
  info: {
    1: { addr: [{ street: 'Strada Exemplu', housenumber: '12', postcode: '500001', city: 'Fixture', from: 'building' }] },
    12: { tags: { historic: 'tower', wikipedia: 'ro:Turnul Sfatului', start_date: '1450', website: 'https://example.org/turn' } },
    4: {
      addr: [{ street: 'Strada Exemplu', housenumber: '14', from: 'node/9100' }],
      pois: [{ osm: 'node/9100', name: 'Cafeneaua Sintetică', kind: 'amenity=cafe', addr: 'Strada Exemplu 14', opening_hours: 'Mo-Su 08:00-20:00' }],
    },
  },
}));
writeFileSync(join(outDir, 'info.json'), infoJson);

// Brief 143 (contract v2.63): invented street names.
const streetsJson = Buffer.from(JSON.stringify({
  schema: 1,
  streets: [
    { name: 'Bulevardul Sintetic', class: 1, lines: [[-140, 60, 140, 60]] },
    { name: 'Piața Republicii', class: 2, lines: [[-70, -140, -70, 140]] },
    { name: 'Strada Exemplu', class: 3, lines: [[-140, -20, 140, -20]] },
  ],
}));
writeFileSync(join(outDir, 'streets.json'), streetsJson);

const sha = (b) => createHash('sha256').update(b).digest('hex');
const byMethod = {};
for (const v of Object.values(meta)) byMethod[v.height_method] = (byMethod[v.height_method] ?? 0) + 1;
const manifest = {
  schema: 1,
  id: 'fixture',
  name: 'Fixture',
  built: '2026-12-10T20:00:00Z',
  origin: { lon: 25.589, lat: 45.642, east: 0, north: 0, elevation: 0, crs: 'EPSG:3844' },
  size_m: SIZE,
  buffer_m: BUFFER,
  home_camera: { bearing: 30, tilt: 50, zoom: 1.0 },
  files: {
    scene: { path: 'scene.glb', sha256: sha(glb), bytes: glb.length },
    buildings: { path: 'buildings.json', sha256: sha(buildingsJson), bytes: buildingsJson.length },
    info: { path: 'info.json', sha256: sha(infoJson), bytes: infoJson.length, gzip_bytes: gzipSync(infoJson).length },
    streets: { path: 'streets.json', sha256: sha(streetsJson), bytes: streetsJson.length, gzip_bytes: gzipSync(streetsJson).length },
  },
  licence: 'ODbL 1.0',
  licence_url: 'https://opendatacommons.org/licenses/odbl/1-0/',
  sources: [
    { name: 'OpenStreetMap', release: 'fixture', licence: 'ODbL 1.0', licence_url: 'https://opendatacommons.org/licenses/odbl/1-0/', credit: '© OpenStreetMap contributors', url: 'https://download.geofabrik.de/europe/romania-latest.osm.pbf' },
    { name: 'EUBUCCO', release: 'v0.2 RO12', licence: 'ODbL 1.0', licence_url: 'https://opendatacommons.org/licenses/odbl/1-0/', credit: 'EUBUCCO v0.2 (Milojevic-Dupont et al.)', url: 'https://docs.eubucco.com/' },
    { name: 'GEDTM30', release: 'v1.2', licence: 'CC BY 4.0', licence_url: 'https://creativecommons.org/licenses/by/4.0/', changes: 'reeșantionat la 10 m (spline cubic)', credit: 'GEDTM30 v1.2, OpenGeoHub', url: '' },
    { name: 'Copernicus DEM GLO-30', release: 'Copernicus_DSM_COG_10_N45_00_E025_00_DEM.tif', licence: 'Copernicus DEM licence', credit: 'produs cu Copernicus WorldDEM-30', url: '' },
    { name: 'Scenă sintetică', release: 'v1', licence: 'CC0', credit: 'Date sintetice pentru teste', url: '' },
  ],
  stats: { buildings: Object.keys(meta).length, by_height_method: byMethod },
};
writeFileSync(join(outDir, 'manifest.json'), JSON.stringify(manifest, null, 1));
console.log(`fixture: ${glb.length} bytes, ${layers.map((l) => `${l.name}=${l.tris}`).join(' ')}`);
