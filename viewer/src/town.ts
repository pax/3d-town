import {
  BufferAttribute,
  BufferGeometry,
  Box3,
  Color,
  DoubleSide,
  FrontSide,
  Group,
  Intersection,
  Mesh,
  MeshBasicMaterial,
  MeshLambertMaterial,
  Object3D,
  Plane,
  Raycaster,
  ShaderChunk,
  Side,
  Sphere,
  DataTexture,
  LinearFilter,
  LinearMipmapLinearFilter,
  RedFormat,
  SRGBColorSpace,
  Texture,
  Vector3,
  Vector2,
  Vector4,
  type WebGLProgramParametersWithUniforms,
} from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import type { InstancedMesh, Material } from 'three';
import { FX_WIN, ensureWallAttribute, fxWindows, patchWallMaterial } from './fx';
import { featureIdAtFace, groupFacesByFeature } from './features';
import { methodInfo } from './labels';
import { varyCrowns } from './crowns';
import { addViewerForest } from './forest-scatter';
import { gridRelief, gridNormals, loadCoverTexture, loadImageTexture, overviewPiece, parseOverviewGrid } from './overview-terrain';
import { MAX_RESIDENT, type TileBox, type TilePlan } from './lod';
import { lineMaterial, meshLines } from './mesh-lines';
import { sceneSides, type AerialOff, type Building, type BuildingsFile, type Group as BuildingGroup, type Manifest, type Look, type Overlay } from './types';

/** Layers whose faces can be picked (they carry `_FEATURE_ID`). The overview volumes `ov_<tile>` can be picked too. */
export const PICK_LAYERS = ['walls', 'roofs', 'context', 'landmarks', 'landmarks_unlit'];
const isPickLayer = (name: string): boolean => PICK_LAYERS.includes(name) || name.startsWith('ov_') || name.startsWith('ovl_') || name.startsWith('ovu_');
/** Overview node prefixes of one tile: terrain, roads and water, landmark models, town walls, sea structures and bridge decks (`ovb_`), building volumes. All give way to the loaded tile. */
const OVERVIEW_PREFIXES = ['ovt_', 'ovs_', 'ovl_', 'ovu_', 'ovw_', 'ovb_', 'ov_'];
/** The kind of a layer: tile layers are their own kind; the overview pieces map to the material they share. */
function layerKind(name: string): string {
  if (name.startsWith('ovt_')) return 'terrain';
  if (name.startsWith('ovs_')) return 'ovs';
  if (name.startsWith('ovl_')) return 'landmarks';
  if (name.startsWith('ovu_')) return 'landmarks_unlit';
  if (name.startsWith('ov_') || name.startsWith('ovw_') || name.startsWith('ovb_')) return 'ov';
  return name;
}
/** Surface layers draped on the terrain: pulled towards the camera so that they do not flicker against it. */
const SURFACE_OFFSET: Record<string, number> = { green: -1, forest: -1, roads: -2, water: -2, rails: -3, ovs: -2, pistes: -2, roads_top: -2, road_marks: -3 };
/** Back-face culling for the building layers (roofs.md 5.6). Other layers (trees, surfaces) keep both sides. */
const SIDES: Record<string, Side> = { walls: FrontSide, roofs: FrontSide, context: FrontSide, landmarks: FrontSide, landmarks_unlit: FrontSide, walls_city: FrontSide };
const SHADOW_CASTERS = ['walls', 'roofs', 'context', 'landmarks', 'landmarks_unlit', 'walls_city', 'piers', 'breakwaters', 'bridges', 'trees', 'forest_trees', 'aerial_trees', 'ov'];
/** Maximum number of tiles that load at the same time. */
const TILE_CONCURRENCY = 3;

interface PickMesh {
  mesh: Mesh;
  feature: BufferAttribute;
  faces: Map<number, number[]>;
  colourDefault: BufferAttribute;
  colourOverlay: BufferAttribute;
  /** Colours with the palette roofs (v2.20), built when first needed. */
  colourPalette: BufferAttribute | null;
  /** Colours of the source-of-colour overlay, built when first needed. */
  colourSource: BufferAttribute | null;
}

/** The aerial details that this release has, and the switches (all on at the start). */
export interface AerialState {
  has: Record<AerialOff, boolean>;
  on: Record<AerialOff, boolean>;
}

export interface Town {
  manifest: Manifest;
  buildings: Map<number, Building>;
  /** Buildings with parts, by the OSM id of the outline (v2.7). Empty for a release without `groups`. */
  groups: Map<string, BuildingGroup>;
  root: Group;
  /** Terrain bounds, or the scene bounds when the terrain node is missing. */
  bounds: Box3;
  sphere: Sphere;
  /** Every pickable mesh, also the hidden ones. */
  pick: PickMesh[];
  /** `pick` by mesh. */
  pickByMesh: Map<Object3D, PickMesh>;
  /** The pickable meshes that are visible now. The array changes in place when a tile loads or unloads. */
  pickMeshes: Mesh[];
  stats: { triangles: number; bytes: number };
  /** The terrain meshes of the first file (the overview terrain of a tiled release). */
  ground: Mesh[];
  /** The overlay that is on: new tiles get it too. */
  overlay: Overlay;
  /** The look that is on: new tiles get it too (`setLook`). */
  look: Look;
  /** Edges made so far (tests and measurements). */
  lineEdges: number;
  /** The aerial switches (v2.20): new tiles follow them. */
  aerial: AerialState;
  /** The instanced aerial trees and the tinted terrain materials that are in the scene now. */
  aerialTrees: Set<Mesh>;
  tinted: Set<MeshLambertMaterial>;
  /** Tile streaming (schema 2), or null for a release of one file. */
  tiles: TileLoader | null;
  /** Brief 122: set for a joined scene. Its tiles get materials, a tile mask and photos of their own, and no pick tables. */
  skin?: Skin;
}

/** What a joined scene does in place of the shared materials of the open scene. */
export interface Skin {
  material(name: string, hasColour: boolean, tint: Texture | null): Material;
  photo(src: MeshLambertMaterial, name: string, photo: PhotoUniforms): MeshLambertMaterial | null;
  mask(tiles: { bounds: [number, number, number, number]; loaded: boolean }[]): void;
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
/** Brief 107 (experiment): the switch "Drumuri": the layers `roads_top` (pavements, or the carriageways over the photo) and `road_marks` show or hide. */
let roadDetailOn = true;
export function setRoadDetail(on: boolean): void {
  roadDetailOn = on;
  for (const [key, m] of materials) if (key.startsWith('roads_top:') || key.startsWith('road_marks:')) m.visible = on;
}

/** One material for each kind of layer, shared by all tiles. */
function materialFor(name: string, hasColour: boolean): Material {
  const kind = layerKind(name);
  const key = `${kind}:${hasColour}`;
  let mat = materials.get(key);
  if (mat) return mat;
  const m = plainMaterial(kind, hasColour);
  if (kind === 'roads_top' || kind === 'road_marks') m.visible = roadDetailOn;
  if (FX_WIN && kind === 'walls' && hasColour) patchWallMaterial(m);
  if (winterReady) patchWinter(m, kind, kind === 'forest' ? 'forest' : null);
  if (orthoRoofReady && (kind === 'roofs' || kind === 'ov')) patchOrthoRoof(m as MeshLambertMaterial);
  if (LOOK.ortho.value >= 0.7 && (kind === 'forest_trees' || kind === 'trees' || kind === 'aerial_trees')) m.visible = false; // the ground photo is on: the photo has its trees
  materials.set(key, m);
  return m;
}

/** The material of a kind of layer before the shader patches. */
function plainMaterial(kind: string, hasColour: boolean): MeshLambertMaterial | MeshBasicMaterial {
  let m: MeshLambertMaterial | MeshBasicMaterial;
  // Contract v2.4: `landmarks_unlit` is drawn without lighting, so that the white letters of the sign read white from afar.
  if (kind === 'landmarks_unlit') m = new MeshBasicMaterial({ vertexColors: hasColour, side: FrontSide });
  else if (kind === 'terrain') m = new MeshLambertMaterial({ vertexColors: hasColour, side: FrontSide });
  // Brief 107 (experiment): the markings are unlit, white, a little transparent; they write no depth, so that two lines never fight.
  else if (kind === 'road_marks') m = new MeshBasicMaterial({ vertexColors: hasColour, side: DoubleSide, transparent: true, opacity: 0.88, depthWrite: false });
  // The overview volumes have no normals: the shader derives flat normals.
  else if (kind === 'ov' || kind === 'ovs' || kind === 'lifts' || kind === 'breakwaters') m = new MeshLambertMaterial({ vertexColors: hasColour, side: FrontSide, flatShading: true }); // `lifts` and `breakwaters` carry no NORMAL
  else m = new MeshLambertMaterial({ vertexColors: hasColour, side: SIDES[kind] ?? DoubleSide });
  const offset = SURFACE_OFFSET[kind];
  if (offset !== undefined) {
    m.polygonOffset = true;
    m.polygonOffsetFactor = offset;
    m.polygonOffsetUnits = offset;
  }
  return m;
}

// ---- winter look and far view (area scene, trails.md sections 9 and 13): colour changes in the shader, no new download ----

/** Hill shading (brief T07): the largest change of the tone on a steep slope, as a fraction of the tone. The light comes from the north-west (a map convention). */
export const HILL_STRENGTH = 0.18;
/** Canopy grain (brief T07): one crown for each cell of `GRAIN.cell` metres, as the forest scatter of the pipeline (`forest.SPACING_M`), crown radius as `forest.sizes`. The tones are
 * multipliers of the wooded ground colour: the crowns are darker than the ground between them, as the tree cones are. `fade`: the pattern is complete from this many
 * pixels for one cell, and gone (the mean tone) under the first number. */
export const GRAIN = {
  cell: 14,
  rMin: 2.6,
  rMax: 3.8,
  /** The ground between the crowns. `gapTile`: in a loaded tile (the cones are meshes, and they cast shadows). `gap`: in the overview texture, where it also stands for the shadow of the cones: measured so that the mean tone equals the tile (report T07). */
  gapTile: [0.62, 0.7, 0.66],
  gap: [0.6, 0.68, 0.63],
  crowns: [[0.4, 0.46, 0.45], [0.45, 0.51, 0.5], [0.5, 0.56, 0.55]],
  fade: [1.5, 3.5],
};
/** The share of the ground that the crowns cover: mean disc area over the cell area (a little less for overlaps). */
const GRAIN_COVER = (Math.PI * ((GRAIN.rMax ** 3 - GRAIN.rMin ** 3) / (3 * (GRAIN.rMax - GRAIN.rMin)))) / (GRAIN.cell * GRAIN.cell) * 0.96;
/** The mean tone of the grain: what the ground shows where the cells are too small to see. */
export const GRAIN_MEAN = [0, 1, 2].map((k) => GRAIN_COVER * (GRAIN.crowns[0]![k]! + GRAIN.crowns[1]![k]! + GRAIN.crowns[2]![k]!) / 3 + (1 - GRAIN_COVER) * GRAIN.gap[k]!);


/** Uniforms shared by every patched material. `amount` is 0 (summer) or 1 (winter). The snow line is a scene height: ground below it keeps part of its colour.
 * `contours`: 0 or 1 (layer "Curbe de nivel"); `elev`: the height of the scene zero above the sea. */
export const WINTER = { amount: { value: 0 }, base: { value: 0 }, ramp: { value: 150 }, piste: { value: new Color('#84a070') } };
/** Brief 154 (debug): `?orthoplaza=0` keeps the plazas plain; `?orthoplaza=mesh` puts the photo on them in the look "Rețea" too. */
const PLAZA_PHOTO = new URLSearchParams(globalThis.location?.search ?? '').get('orthoplaza');
export const LOOK = {
  /** Strength of the contour lines, 0 (off) to 1 (brief T07 part E). */
  contours: { value: 0 },
  elev: { value: 0 },
  /** Strength of the hill shading: `HILL_STRENGTH` times the share of the layer "Relief" (0 to 2). */
  hill: { value: HILL_STRENGTH },
  /** The ground photo (brief T07 parts C and E): `ortho` the mix of the photo and the stylised ground, 0 (off) to 1; `orthoBw` 0 = colour, 1 = grey tones (1 minus the saturation); the texture, and its box (x0, z0, width, height) in scene metres. */
  ortho: { value: 0 },
  orthoBw: { value: 0 },
  /** Brief 102: the share of the photo on the drawn surfaces (roads, plazas, rails, water, overview surfaces). 1 = the photo is under them too (area scenes always); 0 = they stay drawn and the photo fills the gaps (the default of a town). */
  orthoFlat: { value: 1 },
  /** Brief 154: 1 = the pedestrian areas and plazas take the photo as the ground round them does, also where `orthoFlat` is 0; 0 in the look "Rețea". The shader knows them by their vertex colour (`PLAZA_COLOUR`). */
  orthoPlaza: { value: PLAZA_PHOTO === '0' ? 0 : 1 },
  orthoMap: { value: new DataTexture(new Uint8Array([128, 128, 128, 255]), 1, 1) as Texture },
  orthoBox: { value: new Vector4(0, 0, 1, 1) },
  /** Brief 103 (trial): the photo also on flat roofs. `orthoRoof` 1 = on; `orthoLean` = metres of shift in x and z for each metre of roof height (the photo is not a true orthophoto); zero = off. */
  orthoRoof: { value: 1 },
  orthoLean: { value: new Vector2(0, 0) },
  /** The tiles that are loaded (brief T07 part D item 1): R = metres to the nearest edge that borders a tile that is not loaded, as a share of `EDGE_FADE_M` (0 at the edge, 1 from `EDGE_FADE_M` inwards); box in scene metres. */
  loaded: { value: new DataTexture(new Uint8Array([255]), 1, 1, RedFormat) as Texture },
  loadedBox: { value: new Vector4(0, 0, 1, 1) },
};
/** The tree cones shrink to nothing, and the crown pattern of the overview comes in, over this distance from an edge of the loaded set. */
export const EDGE_FADE_M = 180;
/** With the photo fully on, the hill shading keeps this share of its strength: the photo has its own shadows. */
const ORTHO_HILL_SHARE = 0.5;
/** The colour of the pedestrian areas and plazas (`PALETTE["plaza"]` of the pipeline). */
const PLAZA_COLOUR = new Color('#d6cdb8');
/** The tone of the scene edge wall (a flat dark green, before the light): the texture does not stripe it, and the layers do not touch it. */
const SKIRT_TONE = [0.1, 0.14, 0.09];
let winterReady = false;
/** The ground photo also goes on flat roofs (brief 103): area scenes with a photo only; a town keeps its roof colours (brief 102). */
let orthoRoofReady = false;
/** Brief 103 is parked (owner, 2026-12-22: "still renders glitches"): no roof takes the photo and the menu has no switch, unless the page address has `?orthoroof=1`. */
export const ORTHO_ROOF_TRIAL = new URLSearchParams(globalThis.location?.search ?? '').get('orthoroof') === '1';
/** Brief 105 (trial): a photo for each detail tile (`files.ortho.tiles`). `?orthotiles=0` keeps the whole-scene photo only. */
export const ORTHO_TILES_TRIAL = new URLSearchParams(globalThis.location?.search ?? '').get('orthotiles') !== '0';
/** The photo that a material samples: the whole scene (the `LOOK` uniforms) or one tile. */
export type PhotoUniforms = { map: { value: Texture }; box: { value: Vector4 }; pad: { value: number } };
const scenePhoto: PhotoUniforms = { map: LOOK.orthoMap, box: LOOK.orthoBox, pad: { value: 0 } };
/** The margin of a tile box, as a share of the tile. With antialiasing, an edge pixel is shaded a little outside its triangle, so outside the box; without a margin, the drawn
 * ground shows as a dotted line at each tile border. A tile has no ground outside its square, and the texture clamps to its edge. */
const TILE_PAD = 0.1;
/** A tile material of a roof also keeps the scene photo: a building may reach over the tile square. */
const NO_TILE: PhotoUniforms = { map: LOOK.orthoMap, box: { value: new Vector4(1e9, 1e9, 1, 1) }, pad: { value: 0 } };
/** The scene is an area. A town with `files.ortho` gets the patched ground materials too (brief 102), but only the photo mix: no canopy grain, no skirt tone, no tree shrink. */
let areaScene = false;
/** An area scene with less height difference than this (metres, the overview grid) is flat: its ground grid is as quiet as that of a town (brief 147: Yogyakarta 76, the coast scenes 34 to 64; the mountain scenes 1,000 and more). */
const FLAT_RELIEF_M = 90;
let reliefScene = false;
const WINTER_KINDS = ['terrain', 'green', 'forest', 'forest_trees', 'trees', 'pistes', 'ovs', 'roads', 'water', 'rails', 'breakwaters'];
/** The kinds that lie on the ground: hill shading and contour lines go on them. */
const RELIEF_KINDS = ['terrain', 'green', 'forest', 'pistes', 'ovs', 'roads', 'water', 'rails', 'breakwaters'];      // `breakwaters` (v2.49): the photo of the rocks lies on the body

const v3 = (a: number[]): string => `vec3(${a.map((x) => x.toFixed(3)).join(',')})`;
/** Shape of the crowns in the overview (brief T07 part D item 1): a crown seen from above is a six-sided cone, light on the north-west side and in the tip, dark on the south-east side and at the rim; it casts a shadow to the south-east. */
export const CROWN = { tip: 0.5, lit: 0.3, shadow: 0.3, shadowComp: 1.02 };
const GRAIN_GLSL = `
float gh21(vec2 c) { return fract(sin(dot(c, vec2(127.1, 311.7))) * 43758.5453); }
// The tone of the canopy at a ground point p (metres): crown discs of the tree cones on the darker ground between them. mpp: metres of ground for one pixel.
// crowns: 1 = the pattern of the overview (crowns and their shadows), 0 = only the ground between the cones of a loaded tile; between the two near the edge of the loaded set.
vec3 forestGrain(vec2 p, float mpp, float crowns) {
  vec2 ci = floor(p / ${GRAIN.cell.toFixed(1)});
  float d1 = 1e9;
  vec2 best = ci;
  vec2 bpt = p;
  for (int j = -1; j <= 1; j++) for (int i = -1; i <= 1; i++) {
    vec2 c = ci + vec2(float(i), float(j));
    vec2 pt = (c + 0.5 + (vec2(gh21(c), gh21(c + 17.3)) - 0.5) * 0.8) * ${GRAIN.cell.toFixed(1)};
    float d = distance(p, pt);
    if (d < d1) { d1 = d; best = c; bpt = pt; }
  }
  float r = mix(${GRAIN.rMin.toFixed(2)}, ${GRAIN.rMax.toFixed(2)}, gh21(best + 3.1)) * 1.1;
  float t = gh21(best + 7.7);
  vec3 crown = t < 0.34 ? ${v3(GRAIN.crowns[0]!)} : t < 0.67 ? ${v3(GRAIN.crowns[1]!)} : ${v3(GRAIN.crowns[2]!)};
  vec2 o = (p - bpt) / r;
  float hx = 0.8660254 / cos(mod(atan(o.y, o.x) + gh21(best + 1.3) * 1.0472, 1.0472) - 0.5236);      // six sides, turned by a hash
  float len = min(length(o) / hx, 1.0);
  crown *= 1.0 + ${CROWN.tip.toFixed(3)} * ((1.0 - len) - 0.3333) + ${CROWN.lit.toFixed(3)} * dot(o, vec2(-0.7071, -0.7071));
  float w = max(mpp, 0.05);
  float inside = 1.0 - smoothstep(r - w, r + w, d1 / hx);
  float ds = distance(p, bpt + vec2(0.7071, 0.7071) * r * 0.85);
  float shade = (1.0 - smoothstep(r * 0.9 - w, r * 0.9 + w, ds)) * (1.0 - inside) * crowns;
  vec3 ground = mix(${v3(GRAIN.gapTile)}, ${v3(GRAIN.gap)}, crowns) * (1.0 - ${CROWN.shadow.toFixed(3)} * shade) * mix(1.0, ${CROWN.shadowComp.toFixed(3)}, crowns);
  vec3 tone = mix(ground, crown, inside * crowns);
  float amp = smoothstep(${GRAIN.fade[0]!.toFixed(2)}, ${GRAIN.fade[1]!.toFixed(2)}, ${GRAIN.cell.toFixed(1)} / mpp);
  return mix(${v3(GRAIN_MEAN)}, tone, amp);
}`;

/** `grain`: 'cover' (the overview terrain: the wooded share is the alpha of the texture), 'forest' (the wooded ground of a loaded tile: it is all wooded; the trees themselves are meshes, so only the ground between them), or null. */
function patchWinter(m: MeshLambertMaterial | MeshBasicMaterial, kind: string, grain: 'cover' | 'forest' | null = null, photoOf: PhotoUniforms = scenePhoto, mix: { value: number } = LOOK.ortho, mask: MaskUniforms = LOOK): void {
  if (!WINTER_KINDS.includes(kind)) return;
  if (!areaScene && (kind === 'forest_trees' || kind === 'trees')) return; // a town: the cones and trees keep their material; `setOrthoLook` hides them
  const mode = kind === 'pistes' ? 'band' : kind === 'ovs' ? 'ovs' : kind === 'trees' || kind === 'forest_trees' ? 'trees' : kind === 'roads' || kind === 'water' || kind === 'rails' ? 'flat' : 'ground';
  const relief = RELIEF_KINDS.includes(kind);
  const instanced = kind === 'forest_trees';
  m.customProgramCacheKey = () => `winter-${mode}-${grain ?? 'none'}${instanced ? '-fade' : ''}${kind === 'terrain' ? '-skirt' : ''}${areaScene ? '' : '-town'}`;
  m.onBeforeCompile = (sh: WebGLProgramParametersWithUniforms) => {
    sh.uniforms.uWinter = WINTER.amount;
    sh.uniforms.uSnowBase = WINTER.base;
    sh.uniforms.uSnowRamp = WINTER.ramp;
    sh.uniforms.uPiste = WINTER.piste;
    sh.uniforms.uContours = LOOK.contours;
    sh.uniforms.uElev = LOOK.elev;
    sh.uniforms.uHill = LOOK.hill;
    sh.uniforms.uOrtho = mix;
    sh.uniforms.uOrthoBw = LOOK.orthoBw;
    sh.uniforms.uOrthoFlat = LOOK.orthoFlat;
    sh.uniforms.uOrthoPlaza = LOOK.orthoPlaza;
    sh.uniforms.uPlaza = { value: PLAZA_COLOUR };
    sh.uniforms.uOrthoMap = photoOf.map;
    sh.uniforms.uOrthoBox = photoOf.box;
    sh.uniforms.uOrthoPad = photoOf.pad;
    sh.uniforms.uLoaded = mask.loaded;
    sh.uniforms.uLoadedBox = mask.loadedBox;
    // Tree cones (brief T07 parts D and E): they shrink where the loaded set ends (per cone, staggered by a hash) and when the photo comes in (40 to 70 %).
    const treeScale = mode === 'trees'
      ? `\n\tfloat tsc = 1.0 - smoothstep(0.4, 0.7, uOrtho);\n${instanced ? `#ifdef USE_INSTANCING
\tvec3 ip = (modelMatrix * instanceMatrix * vec4(0.0, 0.0, 0.0, 1.0)).xyz;
\tfloat ef = texture2D(uLoaded, (ip.xz - uLoadedBox.xy) / uLoadedBox.zw).r;
\tfloat th = fract(sin(dot(ip.xz, vec2(12.9898, 78.233))) * 43758.5453) * 0.5;
\ttsc *= smoothstep(th, th + 0.5, ef);
#endif\n` : ''}\ttransformed *= tsc;`
      : '';
    sh.vertexShader = `varying float vSnowY;\nvarying vec3 vWorld;\nuniform float uOrtho;\nuniform sampler2D uLoaded;\nuniform vec4 uLoadedBox;\n${sh.vertexShader}`
      .replace('#include <project_vertex>', '#include <project_vertex>\n\tvec4 wp4 = inverse(viewMatrix) * mvPosition;\n\tvWorld = wp4.xyz;\n\tvSnowY = wp4.y;')
      .replace('#include <begin_vertex>', `#include <begin_vertex>${treeScale}`);
    const body: Record<string, string> = {
      // The ground turns pale and loses colour; more above the snow line. Wooded ground (dark albedo) keeps most of its colour, so that the white bands read against it (brief T05 item 2).
      ground: `float snow = uWinter * mix(0.3, 1.0, smoothstep(uSnowBase, uSnowBase + uSnowRamp, vSnowY));
        float l = dot(diffuseColor.rgb, vec3(0.2126, 0.7152, 0.0722));
        float forest = 1.0 - smoothstep(0.18, 0.26, l);
        snow *= 1.0 - 0.7 * forest;
        diffuseColor.rgb = mix(mix(diffuseColor.rgb, vec3(l), 0.5 * snow), vec3(0.86, 0.9, 0.96), 0.45 * snow);`,
      // The trees keep a light tone (frost on the crowns).
      trees: `float snow = uWinter * mix(0.3, 1.0, smoothstep(uSnowBase, uSnowBase + uSnowRamp, vSnowY));
        diffuseColor.rgb = mix(diffuseColor.rgb, vec3(0.6, 0.68, 0.66), 0.2 * snow);`,
      band: 'diffuseColor.rgb = mix(diffuseColor.rgb, vec3(0.99, 0.995, 1.0), uWinter);',
      // The overview mesh holds roads, water and the piste bands in one colour attribute: only the colour of the bands turns white.
      ovs: `float isBand = 1.0 - step(0.035, distance(diffuseColor.rgb, uPiste));
        diffuseColor.rgb = mix(diffuseColor.rgb, vec3(0.99, 0.995, 1.0), uWinter * isBand);`,
      flat: '',
    };
    // Contour lines (brief T07 item 4, part D item 2): the world height gives the line, the screen derivative gives the width (about 1 px, 1.5 px for the lines every 250 m) and the fade where two
    // lines come closer. The lines every 50 m go first when the view is far (gone at 4 px between two lines, complete from 6 px); the lines every 250 m stay down to 3 px. The colour follows the ground: a
    // light tan line on dark ground (wooded), a dark brown line on light ground (meadow, snow). `uContours` is the strength.
    const contours = `if (uContours > 0.001) {
        float ch = vWorld.y + uElev;
        float cfw = max(fwidth(ch), 1e-4);
        float d50 = abs(fract(ch / 50.0 - 0.5) - 0.5) * 50.0;
        float d250 = abs(fract(ch / 250.0 - 0.5) - 0.5) * 250.0;
        float a50 = (1.0 - smoothstep(0.15, 0.6, d50 / cfw)) * smoothstep(4.0, 6.0, 50.0 / cfw);
        float a250 = (1.0 - smoothstep(0.3, 0.9, d250 / cfw)) * smoothstep(3.0, 5.0, 250.0 / cfw);
        float lg = dot(diffuseColor.rgb, vec3(0.2126, 0.7152, 0.0722));
        vec3 lineCol = mix(vec3(0.80, 0.74, 0.50), vec3(0.3, 0.17, 0.06), smoothstep(0.1, 0.22, lg));
        float ca = max(0.38 * a50, 0.75 * a250) * uContours;
        diffuseColor.rgb = mix(diffuseColor.rgb, lineCol, min(ca, 0.9));
      }`;
    const grainShare = grain === 'cover' ? 'wooded' : grain === 'forest' ? '1.0' : '0.0';
    const crownShare = grain === 'cover' ? '1.0' : '(1.0 - smoothstep(0.0, 0.8, texture2D(uLoaded, (vWorld.xz - uLoadedBox.xy) / uLoadedBox.zw).r))';
    // Hill shading from the north-west (brief T07 item 3), then the canopy grain, then the contour lines. After `normal_fragment_maps`, where the normal exists.
    // The ground photo (brief T07 parts C and E) mixes with the ground colour by `uOrtho`; the canopy grain gives way in the same share (the photo has its trees).
    // The scene edge wall (a wall of the terrain mesh) has one flat dark tone and no effect (brief T07 part D item 3).
    const effects = `{
        vec2 ouv = (vWorld.xz - uOrthoBox.xy) / uOrthoBox.zw;
        float oin = step(-uOrthoPad, min(ouv.x, ouv.y)) * step(max(ouv.x, ouv.y), 1.0 + uOrthoPad);      // outside the photo (the context ring of a town): the drawn ground
        vec3 photo = texture2D(uOrthoMap, ouv).rgb;
        photo = mix(photo, vec3(dot(photo, vec3(0.299, 0.587, 0.114))), uOrthoBw);
        ${mode === 'flat' || mode === 'ovs' ? 'float share = max(uOrthoFlat, uOrthoPlaza * (1.0 - step(0.035, distance(diffuseColor.rgb, uPlaza))));' : 'float share = 1.0;'}
        diffuseColor.rgb = mix(diffuseColor.rgb, photo, uOrtho * oin * share);
      }
      ${grain ? `{
        vec2 gdx = dFdx(vWorld.xz);
        vec2 gdy = dFdy(vWorld.xz);
        float gmpp = sqrt(max(dot(gdx, gdx), dot(gdy, gdy)));
        vec3 gt = forestGrain(vWorld.xz, gmpp, ${crownShare});
        float gsnow = 1.0 - 0.5 * uWinter;
        diffuseColor.rgb *= mix(vec3(1.0), mix(vec3(1.0), gt, gsnow), ${grainShare} * (1.0 - uOrtho));
      }` : ''}
      float hs = clamp((dot(nW, vec3(-0.5, 0.7071, -0.5)) - 0.7071) / 0.35, -1.0, 1.0);
      diffuseColor.rgb *= 1.0 + uHill * (1.0 - ${(1 - ORTHO_HILL_SHARE).toFixed(2)} * uOrtho) * hs;
      ${contours}`;
    const shade = `vec3 nW = inverseTransformDirection(normal, viewMatrix);
      ${kind === 'terrain' ? `if (nW.y < 0.25) { ${areaScene ? `diffuseColor.rgb = ${v3(SKIRT_TONE)};` : ''} } else {\n${effects}\n}` : effects}`;
    const pre = `varying float vSnowY;\nvarying vec3 vWorld;\nuniform float uWinter;\nuniform float uSnowBase;\nuniform float uSnowRamp;\nuniform vec3 uPiste;\nuniform float uContours;\nuniform float uElev;\nuniform float uHill;\nuniform float uOrtho;\nuniform float uOrthoBw;\nuniform float uOrthoFlat;\nuniform float uOrthoPlaza;\nuniform vec3 uPlaza;\nuniform sampler2D uOrthoMap;\nuniform vec4 uOrthoBox;\nuniform float uOrthoPad;\nuniform sampler2D uLoaded;\nuniform vec4 uLoadedBox;\n${grain ? GRAIN_GLSL : ''}\n`;
    let fs = `${pre}${sh.fragmentShader}`.replace('#include <color_fragment>', `#include <color_fragment>\n\t${grain === 'cover' ? 'float wooded = diffuseColor.a;\n\t' : ''}${body[mode]!}`);
    if (relief) fs = fs.replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>\n\t${shade}`);
    sh.fragmentShader = fs;
  };
}

/** Brief 103 (trial): a flat roof (world normal up) takes the ground photo with the share of the ground (`uOrtho`) when `uOrthoRoof` is 1. Walls and pitched roofs keep their colour.
 * The photo is sampled at x, z of the fragment plus `uOrthoLean` times its height above the scene zero (the harbour is flat at sea level; assumed). The overview volumes (`ov`) have
 * flat normals from the shader, so the same rule works there. */
function patchOrthoRoof(m: MeshLambertMaterial, tile: PhotoUniforms = NO_TILE): void {
  m.customProgramCacheKey = () => 'ortho-roof';
  m.onBeforeCompile = (sh: WebGLProgramParametersWithUniforms) => {
    sh.uniforms.uOrtho = LOOK.ortho;
    sh.uniforms.uOrthoBw = LOOK.orthoBw;
    sh.uniforms.uOrthoMap = LOOK.orthoMap;
    sh.uniforms.uOrthoBox = LOOK.orthoBox;
    sh.uniforms.uTileMap = tile.map;
    sh.uniforms.uTileBox = tile.box;
    sh.uniforms.uOrthoRoof = LOOK.orthoRoof;
    sh.uniforms.uOrthoLean = LOOK.orthoLean;
    sh.vertexShader = `varying vec3 vWorld;\n${sh.vertexShader}`.replace('#include <project_vertex>', '#include <project_vertex>\n\tvWorld = (inverse(viewMatrix) * mvPosition).xyz;');
    const pre = 'varying vec3 vWorld;\nuniform float uOrtho;\nuniform float uOrthoBw;\nuniform float uOrthoRoof;\nuniform vec2 uOrthoLean;\nuniform sampler2D uOrthoMap;\nuniform vec4 uOrthoBox;\nuniform sampler2D uTileMap;\nuniform vec4 uTileBox;\n';
    sh.fragmentShader = `${pre}${sh.fragmentShader}`.replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>
      if (uOrtho > 0.001 && uOrthoRoof > 0.5) {
        float flatRoof = smoothstep(0.96, 0.98, inverseTransformDirection(normal, viewMatrix).y);
        vec2 rp = vWorld.xz + uOrthoLean * vWorld.y;
        vec2 tuv = (rp - uTileBox.xy) / uTileBox.zw;
        vec3 photo = mix(texture2D(uOrthoMap, (rp - uOrthoBox.xy) / uOrthoBox.zw).rgb, texture2D(uTileMap, tuv).rgb, step(0.0, min(tuv.x, tuv.y)) * step(max(tuv.x, tuv.y), 1.0));
        photo = mix(photo, vec3(dot(photo, vec3(0.299, 0.587, 0.114))), uOrthoBw);
        diffuseColor.rgb = mix(diffuseColor.rgb, photo, uOrtho * flatRoof);
      }`);
  };
}

function photoTexture(tex: Texture): Texture {
  tex.colorSpace = SRGBColorSpace;
  tex.flipY = false; // row 0 of the image is the north edge, scene z = -north: v = (z - z0) / size
  tex.generateMipmaps = true;
  tex.minFilter = LinearMipmapLinearFilter;
  tex.anisotropy = 8;      // the wrap stays at the default: clamped edges
  tex.needsUpdate = true;
  return tex;
}

/** Brief 105: a copy of a shared tile material that samples the photo of one tile, or null when the material of this layer has no photo. The program is the same (same cache key). */
function photoMaterial(src: MeshLambertMaterial, name: string, photo: PhotoUniforms, mix: { value: number } = LOOK.ortho, mask: MaskUniforms = LOOK): MeshLambertMaterial | null {
  const kind = layerKind(name);
  const ground = winterReady && kind !== 'ovs' && RELIEF_KINDS.includes(kind);
  if (!ground && !(orthoRoofReady && kind === 'roofs')) return null;
  const data = src.userData;
  src.userData = {}; // `clone` copies userData through JSON; a tint texture must not go that way
  const m = src.clone();
  src.userData = data;
  m.userData = { ...data };
  m.map = src.map;
  m.clippingPlanes = src.clippingPlanes; // `clone` copies the planes: a joined scene moves its own
  if (ground) patchWinter(m, kind, kind === 'forest' ? 'forest' : null, photo, mix, mask);
  else patchOrthoRoof(m, photo);
  return m;
}

/** Load the ground photo (`files.ortho`) and make it the texture of the ground materials. It does not turn the layer on. */
export async function loadOrtho(url: string, box: readonly number[]): Promise<void> {
  const tex = photoTexture(await loadImageTexture(url));
  const [x0, z0, x1, z1] = box as [number, number, number, number];
  LOOK.orthoMap.value = tex;
  LOOK.orthoBox.value.set(x0, z0, x1 - x0, z1 - z0);
}

/** Set the mix of the ground photo (0 = off, 1 = all photo) and its grey-tone switch. The forest cones are not drawn when the photo is 70 % or more (they shrink between 40 and 70 %, in the shader). */
export function setOrthoLook(mix: number, bw = 0, roof = true): void {
  LOOK.orthoRoof.value = roof && ORTHO_ROOF_TRIAL ? 1 : 0;
  LOOK.ortho.value = mix;
  LOOK.orthoBw.value = bw;
  for (const key of ['forest_trees:true', 'forest_trees:false', 'trees:true', 'trees:false', 'aerial_trees:true', 'aerial_trees:false']) {
    const m = materials.get(key);
    if (m) m.visible = mix < 0.7;
  }
}

/** Fill the mask of the loaded tiles (`LOOK.loaded`): for each texel in a loaded tile, the distance to the nearest tile that is not loaded, as a share of `EDGE_FADE_M`. A scene edge is not an edge of the loaded set. */
const MASK_N = 256;
export type MaskUniforms = { loaded: { value: Texture }; loadedBox: { value: Vector4 } };
export function setLoadedMask(tiles: { bounds: [number, number, number, number]; loaded: boolean }[], into: MaskUniforms = LOOK): void {
  if (!tiles.length) return;
  let x0 = Infinity, z0 = Infinity, x1 = -Infinity, z1 = -Infinity;
  for (const t of tiles) {
    x0 = Math.min(x0, t.bounds[0]); z0 = Math.min(z0, t.bounds[1]); x1 = Math.max(x1, t.bounds[2]); z1 = Math.max(z1, t.bounds[3]);
  }
  const w = x1 - x0, h = z1 - z0;
  const data = new Uint8Array(MASK_N * MASK_N);
  const unloaded = tiles.filter((t) => !t.loaded);
  for (const t of tiles) {
    if (!t.loaded) continue;
    const near = unloaded.filter((u) => u.bounds[0] < t.bounds[2] + EDGE_FADE_M && u.bounds[2] > t.bounds[0] - EDGE_FADE_M && u.bounds[1] < t.bounds[3] + EDGE_FADE_M && u.bounds[3] > t.bounds[1] - EDGE_FADE_M);
    const i0 = Math.max(0, Math.floor(((t.bounds[0] - x0) / w) * MASK_N)), i1 = Math.min(MASK_N, Math.ceil(((t.bounds[2] - x0) / w) * MASK_N));
    const j0 = Math.max(0, Math.floor(((t.bounds[1] - z0) / h) * MASK_N)), j1 = Math.min(MASK_N, Math.ceil(((t.bounds[3] - z0) / h) * MASK_N));
    for (let j = j0; j < j1; j++) {
      const z = z0 + ((j + 0.5) / MASK_N) * h;
      for (let i = i0; i < i1; i++) {
        const x = x0 + ((i + 0.5) / MASK_N) * w;
        if (x < t.bounds[0] || x >= t.bounds[2] || z < t.bounds[1] || z >= t.bounds[3]) continue;
        let d = EDGE_FADE_M;
        for (const u of near) {
          const dx = Math.max(u.bounds[0] - x, 0, x - u.bounds[2]);
          const dz = Math.max(u.bounds[1] - z, 0, z - u.bounds[3]);
          d = Math.min(d, Math.hypot(dx, dz));
        }
        data[j * MASK_N + i] = Math.round((d / EDGE_FADE_M) * 255);
      }
    }
  }
  const tex = new DataTexture(data, MASK_N, MASK_N, RedFormat);
  tex.minFilter = tex.magFilter = LinearFilter;
  tex.generateMipmaps = false;
  tex.needsUpdate = true;
  into.loaded.value.dispose();
  into.loaded.value = tex;
  into.loadedBox.value.set(x0, z0, w, h);
}

/** Turn the winter look on or off, for every material at once. `base`: the scene height where the snow is complete. */
export function setWinterLook(on: boolean, base?: number): void {
  WINTER.amount.value = on ? 1 : 0;
  if (base !== undefined) WINTER.base.value = base;
}

/** True when the overview terrain carries the land cover texture (scene contract v2.35). */
export function overviewHasCover(town: Town): boolean {
  let found = false;
  town.root.traverse((o: Object3D) => {
    const mesh = o as Mesh;
    if (mesh.isMesh && (o.name || o.parent?.name || '').startsWith('ovt_') && (mesh.material as MeshLambertMaterial).map) found = true;
  });
  return found;
}

/** The terrain meshes that are drawn now: the overview pieces that no loaded tile has replaced, and the terrain of the loaded tiles. */
export function terrainMeshes(town: Town): Mesh[] {
  const out: Mesh[] = [];
  town.root.traverse((o: Object3D) => {
    const mesh = o as Mesh;
    if (!mesh.isMesh) return;
    const name = o.name || o.parent?.name || '';
    if ((name === 'terrain' || name.startsWith('ovt_')) && isShown(o)) out.push(mesh);
  });
  return out;
}

/** The terrain material of a tile with a yard tint: the shared terrain material and the tint texture of the tile (the colour is the vertex colour times the texture). */
function tintMaterial(map: Texture): Material {
  const m = (materialFor('terrain', true) as MeshLambertMaterial).clone();
  m.map = map;
  m.userData.tint = map;
  if (winterReady) patchWinter(m, 'terrain', null); // `clone` does not copy the shader patch (brief 102: a town tile with a yard tint)
  return m;
}

const coverMaterials = new WeakMap<Texture, Material>();

/** The material of the overview terrain of an area (scene contract v2.35): the terrain material and the land cover texture. The RGB is the ground colour; the alpha is the wooded share. All pieces share it. */
function coverMaterial(map: Texture): Material {
  let m = coverMaterials.get(map);
  if (m) return m;
  const base = new MeshLambertMaterial({ vertexColors: true, side: FrontSide, map });
  map.anisotropy = 8;
  if (winterReady) patchWinter(base, 'terrain', 'cover');
  m = base;
  coverMaterials.set(map, m);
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
      if (FX_WIN && name === 'walls') ensureWallAttribute(g);
      const tint = (mesh.material as MeshLambertMaterial | undefined)?.map ?? null; // contract v2.16: the yard tint of a terrain tile
      const cover = !!tint && name.startsWith('ovt_');
      const skin = town.skin;
      mesh.material = skin ? skin.material(name, !!g.getAttribute('color'), town.aerial.on.green ? tint : null) : cover ? coverMaterial(tint) : tint && layerKind(name) === 'terrain' ? tintMaterial(tint) : materialFor(name, !!g.getAttribute('color'));
      if (!skin && tint && !cover && layerKind(name) === 'terrain') {
        const tm = mesh.material as MeshLambertMaterial;
        town.tinted.add(tm);
        if (!town.aerial.on.green) tm.map = null;
      }
      if (name === 'aerial_trees') {
        varyCrowns(mesh as unknown as InstancedMesh);
        town.aerialTrees.add(mesh);
        mesh.visible = town.aerial.on.trees;
      }
      const kind = layerKind(name);
      mesh.castShadow = SHADOW_CASTERS.includes(kind);
      mesh.receiveShadow = kind !== 'trees' && kind !== 'forest_trees' && kind !== 'aerial_trees';
      mesh.matrixAutoUpdate = false;
      mesh.updateMatrix();
      if (!skin && isPickLayer(name)) {
        const feature = featureAttribute(g);
        const colour = g.getAttribute('color') as BufferAttribute | undefined;
        if (feature && colour) {
          const p = makePick(mesh, feature, colour, bfile);
          const a = activeColour(town, p);
          if (a !== colour) g.setAttribute('color', a);
          town.pick.push(p);
          town.pickByMesh.set(mesh, p);
        }
      }
    }
  }
  return layers;
}

export function isShown(m: Object3D): boolean {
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
  areaScene = manifest.kind === 'area';
  reliefScene = areaScene;
  winterReady = areaScene || !!manifest.files.ortho; // an area scene gets the winter shader; a town only when it has the ground photo (brief 102)
  orthoRoofReady = ORTHO_ROOF_TRIAL && areaScene && !!manifest.files.ortho;
  if (manifest.schema !== 1 && manifest.schema !== 2) throw new Error('Această ediție a hărții nu este acceptată de viewer.');
  const tiled = manifest.schema === 2 && !!manifest.tiles;
  const sceneFile = tiled ? manifest.files.overview : manifest.files.scene;
  if (!sceneFile) throw new Error('Datele orașului nu sunt valide.');
  const q = `?v=${encodeURIComponent(manifest.built)}`;
  // scene contract v2.36: an area overview has its terrain as a height grid and its land cover as a PNG next to the GLB
  const gridFile = tiled ? manifest.files.overview_terrain : undefined;
  const coverFile = gridFile ? manifest.files.overview_cover : undefined;
  const [glb, bfile, gridBytes, coverTex] = await Promise.all([
    fetchBinary(`${base}/${sceneFile.path}${q}`, sceneFile.path),
    fetchJson<BuildingsFile>(`${base}/${manifest.files.buildings.path}${q}`),
    gridFile ? fetchBinary(`${base}/${gridFile.path}${q}`, gridFile.path) : Promise.resolve(null),
    coverFile ? loadCoverTexture(`${base}/${coverFile.path}${q}`) : Promise.resolve(null),
  ]);
  const gltf = await new GLTFLoader().parseAsync(glb, `${base}/`);
  const root = gltf.scene;
  if (gridBytes && manifest.tiles) {
    const grid = parseOverviewGrid(gridBytes);
    reliefScene = areaScene && gridRelief(grid) >= FLAT_RELIEF_M;
    const normals = gridNormals(grid);
    for (const t of manifest.tiles.list) root.add(overviewPiece(grid, normals, t.id, t.bounds, coverTex));
  }

  const buildings = new Map<number, Building>();
  for (const [k, v] of Object.entries(bfile.buildings)) buildings.set(Number(k), v);
  const town: Town = {
    manifest,
    buildings,
    groups: new Map(Object.entries(bfile.groups ?? {})),
    root,
    bounds: new Box3(),
    sphere: new Sphere(),
    pick: [],
    pickByMesh: new Map(),
    pickMeshes: [],
    stats: { triangles: 0, bytes: glb.byteLength + (gridBytes?.byteLength ?? 0) + (coverFile?.bytes ?? 0) },
    overlay: 'none',
    look: 'normal',
    lineEdges: 0,
    aerial: aerialState(manifest, buildings),
    aerialTrees: new Set(),
    tinted: new Set(),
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

// ---- a joined scene (brief 117): the overview of a neighbour, drawn beside the open scene ----

export interface Neighbour {
  root: Group;
  /** The terrain meshes: the camera target follows them. */
  ground: Mesh[];
  /** Highest point, in the frame of the neighbour. */
  maxY: number;
  triangles: number;
  bytes: number;
  /** Brief 122: the detail tiles, drawn in place over the overview pieces. Null for a release without tiles. */
  tiles: TileLoader | null;
  setLook(look: Look): void;
  /** Move the clip planes (same order as at the load). */
  setClip(clip: readonly (readonly number[])[]): void;
  /** Brief 120: load the ground photo of this release (`files.ortho`) and draw it with the strength of the open scene. Call it after `root` has its position. A release without a photo has no function. */
  loadPhoto?: () => Promise<Texture>;
}

/**
 * Load the overview of another release, with a tile loader for its detail (brief 122): no pick tables, no `buildings.json`. It takes
 * nothing from the open scene that is shared: its materials are its own, with their own ground photo (off until `loadPhoto`) and their
 * own tile mask. The winter look, the contour lines and the hill shading follow the open scene. `clip`: planes [nx, ny, nz, constant];
 * a point behind all of them is not drawn (the box of the open scene wins).
 */
export async function loadNeighbour(base: string, manifest: Manifest, clip: readonly (readonly number[])[], aerial: AerialState): Promise<Neighbour> {
  const q = `?v=${encodeURIComponent(manifest.built)}`;
  const sceneFile = manifest.files.overview!;
  const gridFile = manifest.files.overview_terrain;
  const coverFile = gridFile ? manifest.files.overview_cover : undefined;
  const [glb, gridBytes, coverTex] = await Promise.all([
    fetchBinary(`${base}/${sceneFile.path}${q}`, sceneFile.path),
    gridFile ? fetchBinary(`${base}/${gridFile.path}${q}`, gridFile.path) : Promise.resolve(null),
    coverFile ? loadCoverTexture(`${base}/${coverFile.path}${q}`) : Promise.resolve(null),
  ]);
  const root = (await new GLTFLoader().parseAsync(glb, `${base}/`)).scene;
  if (gridBytes) {
    const grid = parseOverviewGrid(gridBytes);
    const normals = gridNormals(grid);
    for (const t of manifest.tiles!.list) root.add(overviewPiece(grid, normals, t.id, t.bounds, coverTex));
  }
  const planes = clip.map(([x, y, z, c]) => new Plane(new Vector3(x, y, z), c));
  const photo: PhotoUniforms = { map: { value: LOOK.orthoMap.value }, box: { value: new Vector4(0, 0, 1, 1) }, pad: { value: 0 } };
  const mask: MaskUniforms = { loaded: { value: new DataTexture(new Uint8Array([255]), 1, 1, RedFormat) }, loadedBox: { value: new Vector4(0, 0, 1, 1) } };
  mask.loaded.value.needsUpdate = true;
  let photoIn = false;
  const mix = { get value(): number { return photoIn ? LOOK.ortho.value : 0; } };      // the switch and the strength of the open scene
  const own = new Map<string, MeshLambertMaterial | MeshBasicMaterial>();
  let look: Look = 'normal';
  /** "Lut" gives the neighbour the same pale tones. The edge lines of "Rețea" and "Lut" are for the open scene only. */
  const tone = (m: MeshLambertMaterial | MeshBasicMaterial, kind: string): void => {
    if (!(m as MeshLambertMaterial).isMeshLambertMaterial) return;
    const t = look === 'clay' ? CLAY[kind] ?? CLAY['*']! : null;
    const glsl = t === 'OVS' ? '(diffuseColor.b > diffuseColor.r ? vec3(0.47, 0.57, 0.6) : vec3(0.76, 0.72, 0.65))' : t;
    if ((m.defines?.CLAY ?? null) === glsl) return;
    const { CLAY: _, ...rest } = m.defines ?? {};
    m.defines = glsl ? { ...rest, CLAY: glsl } : rest;
    m.needsUpdate = true;
  };
  const clipped = (m: MeshLambertMaterial | MeshBasicMaterial, kind: string, grain: 'cover' | 'forest' | null): void => {
    if (winterReady) patchWinter(m, kind, grain, photo, mix, mask);
    // Where the two overlap at the edge, the open scene wins the depth test. Depth only: a lower neighbour would show the skirt of the open scene as a line.
    m.polygonOffset = true;
    m.polygonOffsetUnits += 2; // no slope factor: it would move the depth by a pixel, and the skirt would win along the edge
    m.clippingPlanes = planes;
    m.clipIntersection = true;
    m.clipShadows = true;
  };
  const shared = (kind: string, hasColour: boolean): MeshLambertMaterial | MeshBasicMaterial => {
    const key = `${kind}:${hasColour}`;
    let m = own.get(key);
    if (!m) {
      m = plainMaterial(kind, hasColour);
      if (kind === 'roads_top' || kind === 'road_marks') m.visible = roadDetailOn;
      if (FX_WIN && kind === 'walls' && hasColour) patchWallMaterial(m);
      clipped(m, kind, kind === 'forest' ? 'forest' : null);
      tone(m, kind);
      own.set(key, m);
    }
    return m;
  };
  const coverMaterialOf = (map: Texture): MeshLambertMaterial => {
    let m = own.get('cover') as MeshLambertMaterial | undefined;
    if (!m) {
      map.anisotropy = 8;
      m = new MeshLambertMaterial({ vertexColors: true, side: FrontSide, map });
      clipped(m, 'terrain', 'cover');
      own.set('cover', m);
    }
    return m;
  };
  const ground: Mesh[] = [];
  const overview = new Map<string, Mesh[]>();
  let triangles = 0;
  root.updateMatrixWorld(true);
  const bounds = new Box3();
  root.traverse((o: Object3D) => {
    const mesh = o as Mesh;
    if (!mesh.isMesh) return;
    const name = o.name || o.parent?.name || '';
    const kind = layerKind(name);
    const g = mesh.geometry;
    triangles += (g.index ? g.index.count : g.getAttribute('position').count) / 3;
    const map = (mesh.material as MeshLambertMaterial | undefined)?.map ?? null;
    mesh.material = map && name.startsWith('ovt_') ? coverMaterialOf(map) : shared(kind, !!g.getAttribute('color'));
    mesh.castShadow = SHADOW_CASTERS.includes(kind);
    mesh.receiveShadow = true;
    mesh.matrixAutoUpdate = false;
    mesh.updateMatrix();
    bounds.expandByObject(mesh);
    overview.set(name, [...(overview.get(name) ?? []), mesh]);
    if (name === 'terrain' || name.startsWith('ovt_')) ground.push(mesh);
  });
  const skin: Skin = {
    material(name, hasColour, tint) {
      const kind = layerKind(name);
      if (!tint || kind !== 'terrain') return shared(kind, hasColour);
      // the yard tint of a terrain tile: a material of its own, freed with the tile
      const m = (shared('terrain', true) as MeshLambertMaterial).clone();
      m.map = tint;
      m.userData.tint = tint;
      m.clippingPlanes = planes;
      if (winterReady) patchWinter(m, 'terrain', null, photo, mix, mask);
      tone(m, 'terrain');
      return m;
    },
    photo: (src, name, uniforms) => photoMaterial(src, name, uniforms, mix, mask),
    // the mask is read at world positions: move its box with the scene
    mask(tiles) {
      setLoadedMask(tiles.map((t) => ({ ...t, bounds: [t.bounds[0] + root.position.x, t.bounds[1] + root.position.z, t.bounds[2] + root.position.x, t.bounds[3] + root.position.z] })), mask);
    },
  };
  let tiles: TileLoader | null = null;
  if (manifest.tiles) {
    const town = {
      manifest, root, skin, aerial, stats: { triangles: 0, bytes: 0 }, pick: [], pickByMesh: new Map(), pickMeshes: [], tinted: new Set(), aerialTrees: new Set(), look: 'normal', overlay: 'none',
    } as unknown as Town;
    tiles = new TileLoader(town, base, q, overview, { buildings: {} } as unknown as BuildingsFile);
  }
  const setLook = (next: Look): void => {
    look = next;
    for (const [key, m] of own) tone(m, key === 'cover' ? 'terrain' : key.split(':')[0]!);
  };
  const setClip = (next: readonly (readonly number[])[]): void => {
    planes.forEach((p, i) => (p.constant = next[i]![3]!));
    for (const [key, m] of own) if (key.startsWith('aerial_trees:')) m.visible = mix.value < 0.7; // the photo has its trees
  };
  const file = manifest.files.ortho;
  const loadPhoto = file && (async (): Promise<Texture> => {
    const [w, d] = sceneSides(manifest.size_m);
    const [x0, y0, x1, y1] = file.box ?? [-w / 2, -d / 2, w / 2, d / 2]; // local box (y north): scene z = -north
    const tex = photoTexture(await loadImageTexture(`${base}/${file.path}${q}`));
    photo.map.value = tex;
    photo.box.value.set(root.position.x + x0!, root.position.z - y1!, x1! - x0!, y1! - y0!);
    photoIn = true;
    return tex;
  });
  return { root: root as Group, ground, tiles, maxY: bounds.max.y, triangles, bytes: glb.byteLength + (gridBytes?.byteLength ?? 0) + (coverFile?.bytes ?? 0), setLook, setClip, loadPhoto };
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

const DOWN = new Vector3(0, -1, 0);

/** Height of the terrain under (x, z): a ray down onto the overview terrain (the coarse model, in the same place as the tiles within a few metres).
 * `fallback` when no terrain lies under the point. Used by an area scene to put the camera target on the ground. */
export function groundHeightAt(town: Town, x: number, z: number, fallback = 0): number {
  return heightOn(town.ground, x, z, town.bounds.max.y + 100, fallback);
}

/** The highest hit of a ray down onto `meshes` at (x, z), from height `from`; `fallback` when there is none. */
export function heightOn(meshes: readonly Mesh[], x: number, z: number, from: number, fallback: number): number {
  const ray = new Raycaster(new Vector3(x, from, z), DOWN);
  let best = -Infinity;
  const hits: Intersection[] = [];
  for (const mesh of meshes) {
    hits.length = 0;
    mesh.raycast(ray, hits);
    for (const h of hits) if (h.point.y > best) best = h.point.y;
  }
  return Number.isFinite(best) ? best : fallback;
}

export type TileState = 'idle' | 'loading' | 'ready' | 'failed';
/** Wait before the first, second and third new attempt for a tile that failed to load (ms). After the third retry fails, the tile is `failed`. */
export const TILE_RETRY_MS = [2000, 4000, 8000];
type TileRef = NonNullable<Manifest['tiles']>['list'][number];

/** Loads the detailed tiles of a release of schema 2, swaps them for the overview pieces, and unloads them again. */
export class TileLoader {
  readonly state = new Map<string, TileState>();
  private readonly promises = new Map<string, Promise<void>>();
  /** Failed attempts of each tile since its last success, and the pending retry timers. */
  private readonly attempts = new Map<string, number>();
  private readonly retryTimers = new Map<string, number>();
  private queue: string[] = [];
  private active = 0;
  private readonly refs = new Map<string, TileRef>();
  private readonly groups = new Map<string, { group: Object3D; triangles: number }>();
  /** Tiles that may stay in memory (`update`). A tile that finishes loading outside this set is dropped. */
  private keep = new Set<string>();
  /** Brief 105: the tile photos that are wanted (in load or shown), and the meshes whose material they replaced. */
  private readonly photos = new Map<string, { texture: Texture | null; swapped: { mesh: Mesh; shared: MeshLambertMaterial }[] }>();
  private photosOn = false;
  /** Called when a tile photo is on the ground. */
  onPhoto: () => void = () => {};
  /** Called after a tile has joined the scene. */
  onLoad: (id: string) => void = () => {};
  /** Called after tiles have left the scene. */
  onUnload: () => void = () => {};
  /** Called when a tile has failed its last attempt. The overview stays. */
  onFail: (id: string) => void = () => {};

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

  /** The tiles with their scene bounds. */
  get boxes(): TileBox[] {
    return [...this.refs.values()].map((t) => ({ id: t.id, bounds: t.bounds as [number, number, number, number] }));
  }

  /** The tile that holds scene point (x, z), or null outside the scene. */
  tileAt(x: number, z: number): string | null {
    for (const [id, t] of this.refs) {
      const [x0, z0, x1, z1] = t.bounds;
      if (x >= x0 && x < x1 && z >= z0 && z < z1) return id;
    }
    return null;
  }

  get idle(): boolean {
    return this.active === 0 && this.queue.length === 0;
  }

  /** Number of tiles in the scene now. */
  get resident(): number {
    let n = 0;
    for (const s of this.state.values()) if (s === 'ready') n++;
    return n;
  }

  /**
   * Apply a plan (`planTiles`): unload the tiles that may not stay, then unload the farthest tiles from (cx, cz)
   * while more than `MAX_RESIDENT` stay, then replace the waiting queue by `plan.load` in this order.
   */
  update(plan: TilePlan, cx: number, cz: number): void {
    this.keep = new Set(plan.keep);
    const gone: string[] = [];
    for (const [id, s] of this.state) if (s === 'ready' && !this.keep.has(id)) gone.push(id);
    const wanted = new Set(plan.load);
    const rest = [...this.state].filter(([id, s]) => s === 'ready' && !gone.includes(id) && !wanted.has(id)).map(([id]) => id);
    let over = this.resident - gone.length - MAX_RESIDENT;
    if (over > 0) {
      const dist = (id: string): number => {
        const b = this.refs.get(id)!.bounds;
        return Math.hypot((b[0] + b[2]) / 2 - cx, (b[1] + b[3]) / 2 - cz);
      };
      for (const id of rest.sort((a, b) => dist(b) - dist(a))) {
        if (over-- <= 0) break;
        gone.push(id);
      }
    }
    for (const id of gone) this.unload(id);
    if (gone.length) this.onUnload();
    this.queue = plan.load.filter((id) => this.state.get(id) === 'idle' && !this.retryTimers.has(id));
    this.pump();
  }

  /** Load these tiles now, outside the queue, and resolve when all are ready (or failed). They may stay until the next `update`. */
  ensure(ids: string[]): Promise<void> {
    for (const id of ids) this.keep.add(id);
    return Promise.all(ids.map((id) => this.start(id))).then(() => undefined);
  }

  /** Give every failed tile a fresh set of attempts. The caller runs `update` after this. */
  retryFailed(): void {
    for (const [id, s] of this.state) {
      if (s !== 'failed') continue;
      this.state.set(id, 'idle');
      this.attempts.delete(id);
    }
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
      .then((joined) => {
        this.state.set(id, joined ? 'ready' : 'idle');
        if (!joined) this.promises.delete(id);
        else this.attempts.delete(id);
      })
      .catch((e: unknown) => {
        console.error(`tile ${id}:`, e);
        this.promises.delete(id);
        const n = this.attempts.get(id) ?? 0;
        this.attempts.set(id, n + 1);
        const delay = TILE_RETRY_MS[n];
        if (delay === undefined) {
          this.state.set(id, 'failed');
          this.onFail(id);
          return;
        }
        this.state.set(id, 'idle');
        this.retryTimers.set(
          id,
          window.setTimeout(() => {
            this.retryTimers.delete(id);
            if (this.state.get(id) === 'idle' && this.keep.has(id)) {
              this.queue.push(id);
              this.pump();
            }
          }, delay),
        );
      })
      .finally(() => {
        this.active--;
        this.pump();
      });
    this.promises.set(id, job);
    return job;
  }

  /** Fetch and parse a tile and add it to the scene. Resolve false when the tile is no longer wanted. */
  private async load(id: string, path: string): Promise<boolean> {
    const glb = await fetchBinary(`${this.base}/${path}${this.query}`, path);
    this.town.stats.bytes += glb.byteLength;
    const gltf = await new GLTFLoader().parseAsync(glb, `${this.base}/`);
    const group = gltf.scene;
    if (!this.keep.has(id)) {
      disposeTree(group); // the view moved on while the tile loaded
      return false;
    }
    group.name = `tile_${id}`;
    if (this.town.manifest.forest?.mode === 'viewer') addViewerForest(group, this.refs.get(id)!.bounds, this.town.manifest.forest); // scene contract v2.37
    const before = this.town.stats.triangles;
    ingest(this.town, group, this.bfile);
    if (!this.town.skin) dress(this.town, group, () => this.onPhoto());
    this.groups.set(id, { group, triangles: this.town.stats.triangles - before });
    this.town.root.add(group);
    // the overview pieces of this tile give way to the detail
    this.setOverview(id, false);
    this.updateMask();
    refreshPick(this.town);
    if (this.photosOn) this.loadPhoto(id);
    this.onLoad(id);
    return true;
  }

  /** Brief 105: the layer "Ortofoto" is on or off. On: each loaded tile gets its photo. Off: the tile photos leave the memory. */
  setPhotos(on: boolean): void {
    on = on && ORTHO_TILES_TRIAL && !!this.town.manifest.files.ortho?.tiles;
    if (on === this.photosOn) return;
    this.photosOn = on;
    if (on) for (const id of this.groups.keys()) this.loadPhoto(id);
    else for (const id of [...this.photos.keys()]) this.dropPhoto(id);
  }

  /** A tile photo is still on its way. */
  get photosPending(): boolean {
    return [...this.photos.values()].some((p) => !p.texture);
  }

  /** The groups of the loaded tiles (a joined scene: the click test reads them). */
  get loaded(): Object3D[] {
    return [...this.groups.values()].map((g) => g.group);
  }

  /** The tiles whose photo is on the ground, and the pixels of each image. Tests and measurements read it. */
  photoList(): { id: string; width: number; height: number }[] {
    return [...this.photos].flatMap(([id, p]) => (p.texture ? [{ id, width: (p.texture.image as { width: number }).width, height: (p.texture.image as { height: number }).height }] : []));
  }

  /** Until the photo is ready, and when it fails, the tile samples the whole-scene photo. */
  private loadPhoto(id: string): void {
    const file = this.town.manifest.files.ortho?.tiles?.files[id];
    if (!file || this.photos.has(id)) return; // a tile without photo has no file
    const entry: { texture: Texture | null; swapped: { mesh: Mesh; shared: MeshLambertMaterial }[] } = { texture: null, swapped: [] };
    this.photos.set(id, entry);
    loadImageTexture(`${this.base}/${file.path}${this.query}`)
      .then((tex) => {
        if (this.photos.get(id) !== entry) {
          tex.dispose(); // the tile or the layer went away while the photo loaded
          return;
        }
        this.town.stats.bytes += file.bytes ?? 0;
        this.showPhoto(id, entry, photoTexture(tex));
        this.onPhoto();
      })
      .catch((e: unknown) => console.error(`ortho tile ${id}:`, e));
  }

  private showPhoto(id: string, entry: { texture: Texture | null; swapped: { mesh: Mesh; shared: MeshLambertMaterial }[] }, tex: Texture): void {
    const [x0, z0, x1, z1] = this.refs.get(id)!.bounds as [number, number, number, number];
    const at = this.town.root.position; // zero for the open scene
    const uniforms = { map: { value: tex }, box: { value: new Vector4(x0 + at.x, z0 + at.z, x1 - x0, z1 - z0) }, pad: { value: TILE_PAD } };
    entry.texture = tex;
    const copies = new Map<MeshLambertMaterial, MeshLambertMaterial | null>();
    this.groups.get(id)!.group.traverse((o) => {
      const mesh = o as Mesh;
      if (!mesh.isMesh) return;
      const shared = mesh.material as MeshLambertMaterial;
      let copy = copies.get(shared);
      if (copy === undefined) copies.set(shared, (copy = (this.town.skin?.photo ?? photoMaterial)(shared, o.name || o.parent?.name || '', uniforms)));
      if (!copy) return;
      mesh.material = copy;
      entry.swapped.push({ mesh, shared });
      if (this.town.tinted.delete(shared)) this.town.tinted.add(copy);
    });
    if (!this.town.skin) dress(this.town, this.groups.get(id)!.group, () => this.onPhoto());
  }

  private dropPhoto(id: string): void {
    const entry = this.photos.get(id);
    if (!entry) return;
    this.photos.delete(id);
    for (const { mesh, shared } of entry.swapped) {
      const copy = mesh.material as MeshLambertMaterial;
      if (this.town.tinted.delete(copy)) {
        shared.map = copy.map;
        this.town.tinted.add(shared);
      }
      mesh.material = shared;
      copy.dispose();
    }
    entry.texture?.dispose();
  }

  /** True when the overview pieces of tile `id` (`ov_`, `ovt_`, `ovs_`, `ovl_`) are all visible. Tests read it. */
  overviewShown(id: string): boolean {
    const meshes = OVERVIEW_PREFIXES.flatMap((p) => this.overview.get(`${p}${id}`) ?? []);
    return meshes.length > 0 && meshes.every((m) => m.visible);
  }

  private setOverview(id: string, visible: boolean): void {
    for (const p of OVERVIEW_PREFIXES) for (const m of this.overview.get(`${p}${id}`) ?? []) m.visible = visible;
  }

  /** Take a tile out of the scene, free its geometry, and show its overview pieces again. Materials are shared and stay. */
  private unload(id: string): void {
    const entry = this.groups.get(id);
    if (!entry) return;
    this.dropPhoto(id); // first: `disposeTree` must see the shared materials
    this.town.root.remove(entry.group);
    entry.group.traverse((o) => {
      const mesh = o as Mesh;
      if (mesh.isMesh) {
        this.town.aerialTrees.delete(mesh);
        const m = mesh.material as MeshLambertMaterial;
        if (this.town.tinted.has(m)) this.town.tinted.delete(m);
        const p = this.town.pickByMesh.get(mesh);
        if (p) {
          this.town.pickByMesh.delete(mesh);
          this.town.pick.splice(this.town.pick.indexOf(p), 1);
        }
      }
    });
    disposeTree(entry.group);
    this.town.stats.triangles -= entry.triangles;
    this.groups.delete(id);
    this.promises.delete(id);
    this.state.set(id, 'idle');
    this.setOverview(id, true);
    this.updateMask();
    refreshPick(this.town);
  }

  /** Tell the shaders which tiles are loaded: the cones and the crown pattern fade at an edge that borders a tile that is not loaded. */
  private updateMask(): void {
    const tiles = [...this.refs.values()].map((t) => ({ bounds: t.bounds as [number, number, number, number], loaded: this.groups.has(t.id) }));
    if (this.town.skin) this.town.skin.mask(tiles);
    else setLoadedMask(tiles);
  }
}

/** Free the GPU buffers of every mesh under `root`. An instanced mesh also frees its instance buffer. */
function disposeTree(root: Object3D): void {
  root.traverse((o) => {
    if (o.name === LINES) (o as Mesh).geometry.dispose();
    const mesh = o as Mesh;
    if (!mesh.isMesh) return;
    mesh.geometry.dispose();
    const tint = (mesh.material as MeshLambertMaterial).map;       // a tile tint texture belongs to the tile; the other materials are shared
    if (tint) {
      tint.dispose();
      (mesh.material as Material).dispose();
    }
    if ((mesh as Mesh & { isInstancedMesh?: boolean }).isInstancedMesh) (mesh as unknown as { dispose(): void }).dispose();
  });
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
  return { mesh, feature, faces, colourDefault: colour, colourOverlay: new BufferAttribute(overlay, colour.itemSize), colourPalette: null, colourSource: null };
}

/** Which aerial details the release has (v2.20): a palette colour on a record, aerial crowns, a yard tint texture. */
function aerialState(manifest: Manifest, buildings: Map<number, Building>): AerialState {
  const tg = manifest.stats.aerial?.trees_green;
  let roof = false;
  for (const b of buildings.values()) if (b.roof_palette) { roof = true; break; }
  return { has: { roof, trees: !!tg?.trees_kept, green: !!tg?.tint_png_bytes }, on: { roof: true, trees: true, green: true } };
}

/** How the roof colour of a building was chosen: photo, neighbours, reviewed (override, contract v2.28), palette (a generated building without a record colour), or other (landmark, context). */
export type ColourSource = 'photo' | 'neighbour' | 'reviewed' | 'palette' | 'other';
export const SOURCE_COLOUR: Record<ColourSource, string> = { photo: '#2d7fd1', neighbour: '#e8962b', reviewed: '#2a9d6f', palette: '#9aa3a9', other: '#e4e8ea' };
export function colourSource(b: Building | undefined): ColourSource {
  if (!b || b.kind !== 'building') return 'other';
  if (!b.roof_colour) return 'palette';
  if (b.roof_source?.method === 'override') return 'reviewed';
  return b.roof_source?.method.endsWith(':trusted') ? 'photo' : 'neighbour';
}

/** The colour attribute that a pickable mesh shows now: by overlay, else by the roof switch. */
function activeColour(town: Town, p: PickMesh): BufferAttribute {
  if (town.overlay === 'method') return p.colourOverlay;
  if (town.overlay === 'colour') return (p.colourSource ??= sourceColours(town, p));
  if (!town.aerial.on.roof) return (p.colourPalette ??= paletteColours(town, p));
  return p.colourDefault;
}

/** The vertex colours with the palette roof colour in place of the aerial one. A roof vertex is one that has exactly the aerial colour of its building
 *  (within one step of the 8-bit value): the tile layer `roofs` and the roof ring of an overview volume. Walls keep their colour. */
function paletteColours(town: Town, p: PickMesh): BufferAttribute {
  const src = p.colourDefault;
  const out = new BufferAttribute(src.array.slice(), src.itemSize, src.normalized);
  const pairs = new Map<number, [Color, Color] | null>();
  const tol = 1.5 / 255;
  for (let v = 0; v < src.count; v++) {
    const fid = Math.round(p.feature.getX(v));
    let pr = pairs.get(fid);
    if (pr === undefined) {
      const b = town.buildings.get(fid);
      pr = b?.roof_colour && b.roof_palette ? [new Color(b.roof_colour), new Color(b.roof_palette)] : null;
      pairs.set(fid, pr);
    }
    if (!pr) continue;
    const [photo, pal] = pr;
    if (Math.abs(src.getX(v) - photo.r) < tol && Math.abs(src.getY(v) - photo.g) < tol && Math.abs(src.getZ(v) - photo.b) < tol) out.setXYZ(v, pal.r, pal.g, pal.b);
  }
  return out;
}

/** One colour for every vertex of a building, by how its roof colour was chosen (the same idea as `colourOverlay`). */
function sourceColours(town: Town, p: PickMesh): BufferAttribute {
  const n = p.colourDefault.count;
  const size = p.colourDefault.itemSize;
  const out = new Float32Array(n * size).fill(1);
  const cache = new Map<number, Color>();
  for (let v = 0; v < n; v++) {
    const fid = Math.round(p.feature.getX(v));
    let c = cache.get(fid);
    if (!c) cache.set(fid, (c = new Color(SOURCE_COLOUR[colourSource(town.buildings.get(fid))])));
    out[v * size] = c.r;
    out[v * size + 1] = c.g;
    out[v * size + 2] = c.b;
  }
  return new BufferAttribute(out, size);
}

/** Apply the overlay or the roof switch to every pickable mesh in the scene. */
function recolour(town: Town): void {
  for (const p of town.pick) p.mesh.geometry.setAttribute('color', activeColour(town, p));
}

export function setOverlay(town: Town, o: Overlay): void {
  town.overlay = o;
  fxWindows.value = o !== 'none' ? 0 : 1; // the window pattern tints the source colours: off under an overlay
  recolour(town);
  if (town.look === 'clay') dress(town, town.root, () => {});
}

/** Turn one aerial switch on or off (v2.20). The switches change what is drawn, not what is downloaded. */
export function setAerial(town: Town, key: AerialOff, on: boolean): void {
  town.aerial.on[key] = on;
  if (key === 'roof') recolour(town);
  else if (key === 'trees') for (const m of town.aerialTrees) m.visible = on;
  else for (const m of town.tinted) {
    const tex = m.userData.tint as Texture | undefined;
    m.map = on ? tex ?? null : null;
    m.needsUpdate = true;
  }
}


// ---- looks (contract v2.51): "Rețea" = own colours and the edges, "Lut" = one pale tone and the edges. All from the geometry in memory, no download ----

const LINES = 'mesh-lines';
/** The layers that get lines. The ground shows its whole grid; the others only real edges, not the diagonals of a flat wall. */
const LINE_KINDS = ['terrain', 'walls', 'roofs', 'context', 'landmarks', 'walls_city', 'piers', 'bridges', 'ov'];
/** Clay tones (linear RGB) by layer; `*` for the rest. The unlit layers (letters, road marks) keep their colour. */
const CLAY: Record<string, string> = { '*': 'vec3(0.82, 0.77, 0.69)', terrain: 'vec3(0.68, 0.64, 0.56)', green: 'vec3(0.64, 0.63, 0.52)', forest: 'vec3(0.62, 0.61, 0.5)', roads: 'vec3(0.76, 0.72, 0.65)', roads_top: 'vec3(0.76, 0.72, 0.65)', ovs: 'OVS', water: 'vec3(0.47, 0.57, 0.6)', trees: 'vec3(0.72, 0.7, 0.6)', forest_trees: 'vec3(0.72, 0.7, 0.6)', aerial_trees: 'vec3(0.72, 0.7, 0.6)' };
ShaderChunk.lights_lambert_fragment = `#ifdef CLAY
\tdiffuseColor.rgb = CLAY;
#endif
${ShaderChunk.lights_lambert_fragment}`;
const linesMaterial = lineMaterial(0x2b211a, 0.5);
/** The grid of the ground is regular and everywhere: lighter, and only near. */
const groundLines = lineMaterial(0x2b211a, 0.3, [14, 34]);
/** The overview of a flat area has cells twice as large as a tile (20 m and 10 m): its grid comes in at twice the pixels, so that it is as quiet as the tiles (brief 147). */
const flatOverviewLines = lineMaterial(0x2b211a, 0.3, [28, 68]);
/** A mountain scene is about its relief: the grid shows from afar. */
const reliefLines = lineMaterial(0x2b211a, 0.4, [3, 9]);

/** Give the meshes under `root` the look of the town. The lines are made at the first use, a few meshes for each step, so that the page stays responsive; `done` runs after each step. */
function dress(town: Town, root: Object3D, done: () => void): void {
  const todo: { mesh: Mesh; kind: string; name: string }[] = [];
  root.traverse((o) => {
    const mesh = o as Mesh;
    if (o.name === LINES) o.visible = town.look !== 'normal';
    if (!mesh.isMesh) return;
    const name = mesh.name || mesh.parent?.name || '';
    const kind = layerKind(name);
    const m = mesh.material as Material & { defines?: Record<string, string>; isMeshLambertMaterial?: boolean };
    if (m.isMeshLambertMaterial) {
      // the overlays colour the buildings: these colours win
      const tone = town.look === 'clay' && !(town.overlay !== 'none' && isPickLayer(name)) ? CLAY[kind] ?? CLAY['*']! : null;
      const glsl = tone === 'OVS' ? '(diffuseColor.b > diffuseColor.r ? vec3(0.47, 0.57, 0.6) : vec3(0.76, 0.72, 0.65))' : tone;      // roads and water in one mesh
      if ((m.defines?.CLAY ?? null) !== glsl) {
        const { CLAY: _, ...rest } = m.defines ?? {};
        m.defines = glsl ? { ...rest, CLAY: glsl } : rest;
        m.needsUpdate = true;
      }
    }
    if (town.look !== 'normal' && LINE_KINDS.includes(kind) && !mesh.children.some((c) => c.name === LINES)) todo.push({ mesh, kind, name });
  });
  const step = (): void => {
    const t = performance.now();
    while (todo.length && performance.now() - t < 12) {
      if (town.look === 'normal') return;
      const { mesh, kind, name } = todo.shift()!;
      if (!mesh.parent || mesh.children.some((c) => c.name === LINES)) continue;
      const lines = meshLines(mesh, kind !== 'terrain' ? linesMaterial : reliefScene ? reliefLines : areaScene && name.startsWith('ovt_') ? flatOverviewLines : groundLines, { crease: kind !== 'terrain', noWalls: kind === 'terrain' });
      lines.matrixAutoUpdate = false;
      mesh.add(lines);
      lines.updateMatrixWorld(true);
      town.lineEdges += lines.geometry.getAttribute('position').count / 2;
    }
    done();
    if (todo.length) setTimeout(step);
  };
  if (todo.length) step();
  else done();
}

/** Turn a look on. The download, the picking and the shadows do not change. */
export function setLook(town: Town, look: Look, done: () => void): void {
  town.look = look;
  LOOK.orthoPlaza.value = PLAZA_PHOTO === '0' || (look === 'mesh' && PLAZA_PHOTO !== 'mesh') ? 0 : 1;
  dress(town, town.root, done);
}

/** The building id under a raycast hit (face on a pickable mesh), or null. */
export function fidOfHit(town: Town, mesh: Object3D, faceIndex: number | undefined | null): number | null {
  if (faceIndex === undefined || faceIndex === null) return null;
  const p = town.pickByMesh.get(mesh);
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

/** A group with a copy of every face of building `fid` (or of every piece of a group: a list), drawn over the original geometry. */
export function buildHighlight(town: Town, fid: number | number[]): Group | null {
  const group = new Group();
  const fids = Array.isArray(fid) ? fid : [fid];
  for (const p of town.pick) {
    const faces = fids.flatMap((f) => p.faces.get(f) ?? []);
    if (!faces.length || !isShown(p.mesh)) continue;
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
