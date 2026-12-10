import {
  BufferAttribute,
  BufferGeometry,
  Box3,
  Color,
  DoubleSide,
  FrontSide,
  Group,
  Mesh,
  MeshBasicMaterial,
  MeshLambertMaterial,
  Object3D,
  Side,
  Sphere,
  Vector3,
} from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import type { Material } from 'three';
import { featureIdAtFace, groupFacesByFeature } from './features';
import { methodInfo } from './labels';
import type { Building, BuildingsFile, Manifest } from './types';

/** Layers whose faces can be picked (they carry `_FEATURE_ID`). The overview volumes `ov_<tile>` can be picked too. */
export const PICK_LAYERS = ['walls', 'roofs', 'context', 'landmarks'];
const isPickLayer = (name: string): boolean => PICK_LAYERS.includes(name) || name.startsWith('ov_');
/** Surface layers draped on the terrain: pulled towards the camera so that they do not flicker against it. */
const SURFACE_OFFSET: Record<string, number> = { green: -1, forest: -1, roads: -2, water: -2 };
/** Back-face culling for the building layers (roofs.md 5.6). Other layers (trees, surfaces) keep both sides. */
const SIDES: Record<string, Side> = { walls: FrontSide, roofs: FrontSide, context: FrontSide, landmarks: FrontSide };
const SHADOW_CASTERS = ['walls', 'roofs', 'context', 'landmarks', 'trees', 'forest_trees'];
/** Maximum number of tiles that load at the same time. */
const TILE_CONCURRENCY = 3;

interface PickMesh {
  mesh: Mesh;
  feature: BufferAttribute;
  faces: Map<number, number[]>;
  colourDefault: BufferAttribute;
  colourOverlay: BufferAttribute;
}

export interface Town {
  manifest: Manifest;
  buildings: Map<number, Building>;
  root: Group;
  /** Terrain bounds, or the scene bounds when the terrain node is missing. */
  bounds: Box3;
  sphere: Sphere;
  /** Every pickable mesh, also the hidden ones. */
  pick: PickMesh[];
  /** The pickable meshes that are visible now. The array changes in place when a tile loads. */
  pickMeshes: Mesh[];
  stats: { triangles: number; bytes: number };
  /** The terrain meshes of the first file (the overview terrain of a tiled release). */
  ground: Mesh[];
  /** Source colour overlay is on: new tiles get it too. */
  overlay: boolean;
  /** Tile streaming (schema 2), or null for a release of one file. */
  tiles: TileLoader | null;
}

/** The town has no release in this place. The dev server answers a missing file with `index.html` and HTTP 200. */
export class TownMissing extends Error {
  constructor() {
    super('Orașul nu este disponibil încă.');
  }
}

async function fetchJson<T>(url: string, isManifest = false): Promise<T> {
  const res = await fetch(url);
  const html = (res.headers.get('content-type') ?? '').includes('text/html');
  if (isManifest && (res.status === 404 || (res.ok && html))) throw new TownMissing();
  if (!res.ok || html) {
    console.error(`${url}: HTTP ${res.status}`);
    throw new Error('Datele orașului nu s-au putut încărca.');
  }
  try {
    return (await res.json()) as T;
  } catch {
    console.error(`${url}: nu este JSON valid`);
    throw new Error('Datele orașului nu sunt valide.');
  }
}

/** Read the `_FEATURE_ID` attribute. GLTFLoader lower-cases custom names, so it is `_feature_id`. */
export function featureAttribute(geometry: BufferGeometry): BufferAttribute | null {
  const a = geometry.getAttribute('_feature_id') ?? geometry.getAttribute('_FEATURE_ID');
  return (a as BufferAttribute | undefined) ?? null;
}

/** Fetch an ArrayBuffer. */
async function fetchBinary(url: string, label: string): Promise<ArrayBuffer> {
  const r = await fetch(url);
  if (!r.ok) {
    console.error(`${label}: HTTP ${r.status}`);
    throw new Error('Datele orașului nu s-au putut încărca.');
  }
  return r.arrayBuffer();
}

const materials = new Map<string, Material>();

/** One material for each kind of layer, shared by all tiles. */
function materialFor(name: string, hasColour: boolean): Material {
  const kind = name.startsWith('ovt_') ? 'terrain' : name.startsWith('ov_') ? 'ov' : name;
  const key = `${kind}:${hasColour}`;
  let mat = materials.get(key);
  if (mat) return mat;
  let m: MeshLambertMaterial;
  if (kind === 'terrain') m = new MeshLambertMaterial({ vertexColors: hasColour, side: FrontSide });
  // The overview volumes have no normals: the shader derives flat normals.
  else if (kind === 'ov') m = new MeshLambertMaterial({ vertexColors: hasColour, side: FrontSide, flatShading: true });
  else m = new MeshLambertMaterial({ vertexColors: hasColour, side: SIDES[kind] ?? DoubleSide });
  const offset = SURFACE_OFFSET[kind];
  if (offset !== undefined) {
    m.polygonOffset = true;
    m.polygonOffsetFactor = offset;
    m.polygonOffsetUnits = offset;
  }
  materials.set(key, m);
  return m;
}

/**
 * Take the meshes of a parsed glTF scene: materials, shadows, pick tables. Returns the meshes by layer name.
 * A mesh whose layer can be picked is added to `town.pick`; it joins `town.pickMeshes` while it is visible.
 */
function ingest(town: Town, root: Object3D, bfile: BuildingsFile): Map<string, Mesh[]> {
  const layers = new Map<string, Mesh[]>();
  root.traverse((o: Object3D) => {
    if ((o as Mesh).isMesh) {
      // The layer name is the node name. GLTFLoader may put the name on the mesh or on its parent.
      const name = o.name || o.parent?.name || '';
      const list = layers.get(name) ?? [];
      list.push(o as Mesh);
      layers.set(name, list);
    }
  });
  for (const [name, meshes] of layers) {
    for (const mesh of meshes) {
      const g = mesh.geometry;
      const count = (mesh as Mesh & { count?: number }).count ?? 1; // an InstancedMesh draws its geometry once for each instance
      town.stats.triangles += ((g.index ? g.index.count : g.getAttribute('position').count) / 3) * count;
      mesh.material = materialFor(name, !!g.getAttribute('color'));
      mesh.castShadow = SHADOW_CASTERS.includes(name);
      mesh.receiveShadow = name !== 'trees' && name !== 'forest_trees';
      mesh.matrixAutoUpdate = false;
      mesh.updateMatrix();
      if (isPickLayer(name)) {
        const feature = featureAttribute(g);
        const colour = g.getAttribute('color') as BufferAttribute | undefined;
        if (feature && colour) {
          const p = makePick(mesh, feature, colour, bfile);
          if (town.overlay) g.setAttribute('color', p.colourOverlay);
          town.pick.push(p);
        }
      }
    }
  }
  return layers;
}

function isShown(m: Object3D): boolean {
  for (let o: Object3D | null = m; o; o = o.parent) if (!o.visible) return false;
  return true;
}

/** Rebuild `town.pickMeshes` from the visible pickable meshes. */
export function refreshPick(town: Town): void {
  town.pickMeshes.length = 0;
  for (const p of town.pick) if (isShown(p.mesh)) town.pickMeshes.push(p.mesh);
}

/** Load one release folder: manifest, then the scene (schema 1: `scene.glb`; schema 2: `overview.glb`, tiles on demand) and `buildings.json`. */
export async function loadTown(base: string, version: string): Promise<Town> {
  const manifest = await fetchJson<Manifest>(`${base}/manifest.json?v=${version}`, true);
  if (manifest.schema !== 1 && manifest.schema !== 2) throw new Error('Această ediție a hărții nu este acceptată de viewer.');
  const tiled = manifest.schema === 2 && !!manifest.tiles;
  const sceneFile = tiled ? manifest.files.overview : manifest.files.scene;
  if (!sceneFile) throw new Error('Datele orașului nu sunt valide.');
  const q = `?v=${encodeURIComponent(manifest.built)}`;
  const [glb, bfile] = await Promise.all([
    fetchBinary(`${base}/${sceneFile.path}${q}`, sceneFile.path),
    fetchJson<BuildingsFile>(`${base}/${manifest.files.buildings.path}${q}`),
  ]);
  const gltf = await new GLTFLoader().parseAsync(glb, `${base}/`);
  const root = gltf.scene;

  const buildings = new Map<number, Building>();
  for (const [k, v] of Object.entries(bfile.buildings)) buildings.set(Number(k), v);
  const town: Town = {
    manifest,
    buildings,
    root,
    bounds: new Box3(),
    sphere: new Sphere(),
    pick: [],
    pickMeshes: [],
    stats: { triangles: 0, bytes: glb.byteLength },
    overlay: false,
    tiles: null,
    ground: [],
  };
  const layers = ingest(town, root, bfile);
  for (const [name, meshes] of layers) if (name === 'terrain' || name.startsWith('ovt_')) town.ground.push(...meshes);

  const bounds = town.bounds;
  if (tiled) {
    for (const [name, meshes] of layers) if (name.startsWith('ovt_')) for (const m of meshes) bounds.expandByObject(m);
    if (bounds.isEmpty()) bounds.setFromObject(root);
  } else {
    const terrain = layers.get('terrain')?.[0];
    if (terrain) bounds.setFromObject(terrain);
    else bounds.setFromObject(root);
  }
  bounds.getBoundingSphere(town.sphere);
  if (tiled) town.tiles = new TileLoader(town, base, q, layers, bfile);
  refreshPick(town);
  return town;
}

/** Mean height of the terrain nodes within `r` metres of (x, z), or 0 when there are none. The camera looks at this height. */
export function groundNear(town: Town, x: number, z: number, r: number): number {
  let sum = 0;
  let n = 0;
  for (const mesh of town.ground) {
    const pos = mesh.geometry.getAttribute('position');
    for (let i = 0; i < pos.count; i++) {
      if (Math.hypot(pos.getX(i) - x, pos.getZ(i) - z) <= r) {
        sum += pos.getY(i);
        n++;
      }
    }
  }
  return n ? sum / n : 0;
}

export type TileState = 'idle' | 'loading' | 'ready' | 'failed';
type TileRef = NonNullable<Manifest['tiles']>['list'][number];

/** Loads the detailed tiles of a release of schema 2 and swaps them for the overview pieces. */
export class TileLoader {
  readonly state = new Map<string, TileState>();
  private readonly promises = new Map<string, Promise<void>>();
  private queue: string[] = [];
  private active = 0;
  private readonly refs = new Map<string, TileRef>();
  /** Called after a tile has joined the scene. */
  onLoad: (id: string) => void = () => {};

  constructor(
    private town: Town,
    private base: string,
    private query: string,
    private overview: Map<string, Mesh[]>,
    private bfile: BuildingsFile,
  ) {
    for (const t of town.manifest.tiles?.list ?? []) {
      this.refs.set(t.id, t);
      this.state.set(t.id, 'idle');
    }
  }

  get ids(): string[] {
    return [...this.refs.keys()];
  }

  /** The tile that holds scene point (x, z), or null outside the scene. */
  tileAt(x: number, z: number): string | null {
    for (const [id, t] of this.refs) {
      const [x0, z0, x1, z1] = t.bounds;
      if (x >= x0 && x < x1 && z >= z0 && z < z1) return id;
    }
    return null;
  }

  /** Tiles whose area meets the box [x0, z0, x1, z1], nearest to (cx, cz) first. */
  intersecting(x0: number, z0: number, x1: number, z1: number, cx: number, cz: number): string[] {
    const out: { id: string; d: number }[] = [];
    for (const [id, t] of this.refs) {
      const [a0, b0, a1, b1] = t.bounds;
      if (a1 <= x0 || a0 >= x1 || b1 <= z0 || b0 >= z1) continue;
      out.push({ id, d: Math.hypot((a0 + a1) / 2 - cx, (b0 + b1) / 2 - cz) });
    }
    return out.sort((p, q) => p.d - q.d).map((t) => t.id);
  }

  get idle(): boolean {
    return this.active === 0 && this.queue.length === 0;
  }

  /** Replace the waiting queue by `ids` (in this order). Tiles that load now keep loading. */
  request(ids: string[]): void {
    this.queue = ids.filter((id) => this.state.get(id) === 'idle');
    this.pump();
  }

  /** Load these tiles now, outside the queue, and resolve when all are ready (or failed). */
  ensure(ids: string[]): Promise<void> {
    return Promise.all(ids.map((id) => this.start(id))).then(() => undefined);
  }

  private pump(): void {
    while (this.active < TILE_CONCURRENCY && this.queue.length) {
      const id = this.queue.shift()!;
      if (this.state.get(id) === 'idle') void this.start(id);
    }
  }

  private start(id: string): Promise<void> {
    const have = this.promises.get(id);
    if (have) return have;
    const ref = this.refs.get(id);
    if (!ref) return Promise.resolve();
    this.state.set(id, 'loading');
    this.active++;
    const job = this.load(id, ref.path)
      .then(() => {
        this.state.set(id, 'ready');
      })
      .catch((e: unknown) => {
        console.error(`tile ${id}:`, e);
        this.state.set(id, 'failed');
      })
      .finally(() => {
        this.active--;
        this.pump();
      });
    this.promises.set(id, job);
    return job;
  }

  private async load(id: string, path: string): Promise<void> {
    const glb = await fetchBinary(`${this.base}/${path}${this.query}`, path);
    const gltf = await new GLTFLoader().parseAsync(glb, `${this.base}/`);
    const group = gltf.scene;
    group.name = `tile_${id}`;
    this.town.stats.bytes += glb.byteLength;
    ingest(this.town, group, this.bfile);
    this.town.root.add(group);
    // the overview pieces of this tile give way to the detail
    for (const name of [`ov_${id}`, `ovt_${id}`]) for (const m of this.overview.get(name) ?? []) m.visible = false;
    refreshPick(this.town);
    this.onLoad(id);
  }
}

function makePick(mesh: Mesh, feature: BufferAttribute, colour: BufferAttribute, bfile: BuildingsFile): PickMesh {
  const g = mesh.geometry;
  const faces = groupFacesByFeature(feature, g.index);
  // Overlay colours: one per vertex, from the height method of the building (sRGB hex to linear).
  const overlay = new Float32Array(colour.count * colour.itemSize).fill(1);
  const cache = new Map<number, Color>();
  for (let v = 0; v < colour.count; v++) {
    const fid = Math.round(feature.getX(v));
    let c = cache.get(fid);
    if (!c) {
      const b = bfile.buildings[String(fid)];
      c = new Color(methodInfo(b?.height_method).colour);
      cache.set(fid, c);
    }
    overlay[v * colour.itemSize] = c.r;
    overlay[v * colour.itemSize + 1] = c.g;
    overlay[v * colour.itemSize + 2] = c.b;
  }
  return { mesh, feature, faces, colourDefault: colour, colourOverlay: new BufferAttribute(overlay, colour.itemSize) };
}

export function setOverlay(town: Town, on: boolean): void {
  town.overlay = on;
  for (const p of town.pick) {
    p.mesh.geometry.setAttribute('color', on ? p.colourOverlay : p.colourDefault);
  }
}

const pickIndex = new WeakMap<Town, { n: number; map: Map<Object3D, PickMesh> }>();
function pickOf(town: Town, mesh: Object3D): PickMesh | undefined {
  let ix = pickIndex.get(town);
  if (!ix || ix.n !== town.pick.length) {
    ix = { n: town.pick.length, map: new Map(town.pick.map((p) => [p.mesh, p])) };
    pickIndex.set(town, ix);
  }
  return ix.map.get(mesh);
}

/** The building id under a raycast hit (face on a pickable mesh), or null. */
export function fidOfHit(town: Town, mesh: Object3D, faceIndex: number | undefined | null): number | null {
  if (faceIndex === undefined || faceIndex === null) return null;
  const p = pickOf(town, mesh);
  return p ? featureIdAtFace(p.feature, p.mesh.geometry.index, faceIndex) : null;
}

const highlightMaterial = new MeshBasicMaterial({
  color: 0xffe066,
  transparent: true,
  opacity: 0.55,
  depthWrite: false,
  polygonOffset: true,
  polygonOffsetFactor: -2,
  polygonOffsetUnits: -2,
  side: DoubleSide,
  toneMapped: false,
});

/** A group with a copy of every face of building `fid`, drawn over the original geometry. */
export function buildHighlight(town: Town, fid: number): Group | null {
  const group = new Group();
  for (const p of town.pick) {
    const faces = p.faces.get(fid);
    if (!faces?.length || !isShown(p.mesh)) continue;
    const g = p.mesh.geometry;
    const pos = g.getAttribute('position');
    const index = g.index;
    const out = new Float32Array(faces.length * 9);
    let o = 0;
    for (const f of faces) {
      for (let c = 0; c < 3; c++) {
        const v = index ? index.getX(f * 3 + c) : f * 3 + c;
        out[o++] = pos.getX(v);
        out[o++] = pos.getY(v);
        out[o++] = pos.getZ(v);
      }
    }
    const hg = new BufferGeometry();
    hg.setAttribute('position', new BufferAttribute(out, 3));
    const m = new Mesh(hg, highlightMaterial);
    m.matrixAutoUpdate = false;
    m.matrix.copy(p.mesh.matrix);
    m.matrixWorld.copy(p.mesh.matrixWorld);
    m.renderOrder = 2;
    group.add(m);
  }
  return group.children.length ? group : null;
}

export function centroidOf(town: Town, fid: number): Vector3 | null {
  const b = town.buildings.get(fid);
  return b?.centroid ? new Vector3(b.centroid[0], 0, b.centroid[1]) : null;
}
