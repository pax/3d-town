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
import { featureIdAtFace, groupFacesByFeature } from './features';
import { methodInfo } from './labels';
import type { Building, BuildingsFile, Manifest } from './types';

/** Layers whose faces can be picked (they carry `_FEATURE_ID`). */
export const PICK_LAYERS = ['walls', 'roofs', 'context', 'landmarks'];
/** Surface layers draped on the terrain: pulled towards the camera so that they do not flicker against it. */
const SURFACE_OFFSET: Record<string, number> = { green: -1, roads: -2, water: -2 };
/** Back-face culling for the building layers (roofs.md 5.6). Other layers (trees, surfaces) keep both sides. */
const SIDES: Record<string, Side> = { walls: FrontSide, roofs: FrontSide, context: FrontSide, landmarks: FrontSide };
const SHADOW_CASTERS = ['walls', 'roofs', 'context', 'landmarks', 'trees'];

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
  pick: PickMesh[];
  pickMeshes: Mesh[];
  stats: { triangles: number; bytes: number };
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

/** Load one release folder: manifest, then scene.glb and buildings.json. */
export async function loadTown(base: string, version: string): Promise<Town> {
  const manifest = await fetchJson<Manifest>(`${base}/manifest.json?v=${version}`, true);
  if (manifest.schema !== 1) throw new Error('Această ediție a hărții nu este acceptată de viewer.');
  const q = `?v=${encodeURIComponent(manifest.built)}`;
  const [glb, bfile] = await Promise.all([
    fetch(`${base}/${manifest.files.scene.path}${q}`).then((r) => {
      if (!r.ok) {
        console.error(`${manifest.files.scene.path}: HTTP ${r.status}`);
        throw new Error('Datele orașului nu s-au putut încărca.');
      }
      return r.arrayBuffer();
    }),
    fetchJson<BuildingsFile>(`${base}/${manifest.files.buildings.path}${q}`),
  ]);
  const gltf = await new GLTFLoader().parseAsync(glb, `${base}/`);
  const root = gltf.scene;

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

  const pick: PickMesh[] = [];
  let triangles = 0;
  for (const [name, meshes] of layers) {
    for (const mesh of meshes) {
      const g = mesh.geometry;
      triangles += (g.index ? g.index.count : g.getAttribute('position').count) / 3;
      const hasColour = !!g.getAttribute('color');
      const mat =
        name === 'terrain'
          ? new MeshLambertMaterial({ vertexColors: hasColour, side: FrontSide })
          : new MeshLambertMaterial({ vertexColors: hasColour, side: SIDES[name] ?? DoubleSide });
      const offset = SURFACE_OFFSET[name];
      if (offset !== undefined) {
        mat.polygonOffset = true;
        mat.polygonOffsetFactor = offset;
        mat.polygonOffsetUnits = offset;
      }
      (mesh.material as { dispose?: () => void }).dispose?.();
      mesh.material = mat;
      mesh.castShadow = SHADOW_CASTERS.includes(name);
      mesh.receiveShadow = name !== 'trees';
      mesh.matrixAutoUpdate = false;
      mesh.updateMatrix();
      if (PICK_LAYERS.includes(name)) {
        const feature = featureAttribute(g);
        const colour = g.getAttribute('color') as BufferAttribute | undefined;
        if (feature && colour) pick.push(makePick(mesh, feature, colour, bfile));
      }
    }
  }

  const terrain = layers.get('terrain')?.[0];
  const bounds = new Box3();
  if (terrain) bounds.setFromObject(terrain);
  else bounds.setFromObject(root);
  const sphere = bounds.getBoundingSphere(new Sphere());

  const buildings = new Map<number, Building>();
  for (const [k, v] of Object.entries(bfile.buildings)) buildings.set(Number(k), v);

  return {
    manifest,
    buildings,
    root,
    bounds,
    sphere,
    pick,
    pickMeshes: pick.map((p) => p.mesh),
    stats: { triangles, bytes: glb.byteLength },
  };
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
  for (const p of town.pick) {
    p.mesh.geometry.setAttribute('color', on ? p.colourOverlay : p.colourDefault);
  }
}

/** The building id under a raycast hit (face on a pickable mesh), or null. */
export function fidOfHit(town: Town, mesh: Object3D, faceIndex: number | undefined | null): number | null {
  if (faceIndex === undefined || faceIndex === null) return null;
  const p = town.pick.find((x) => x.mesh === mesh);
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
    if (!faces?.length) continue;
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
