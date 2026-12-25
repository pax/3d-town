// Brief 146: what lies over the ground on the screen. The drawn objects (not the flat layers) are rendered once more into a small
// target, one flat colour for each kind; the street names keep off them.
import { Color, DoubleSide, type Material, type Mesh, MeshBasicMaterial, type OrthographicCamera, type Plane, type Scene, WebGLRenderTarget, type WebGLRenderer } from 'three';

/** The kinds in the mask; 0 is free ground. */
export const KINDS = ['ground', 'building', 'landmark', 'tree', 'town wall', 'bridge or pier'] as const;

/** The kind of a drawn layer (node name), 0 for the terrain, -1 for a flat layer or an unknown node. */
export function kindOfNode(name: string): number {
  if (name === 'terrain' || name.startsWith('ovt_')) return 0;
  if (name === 'walls' || name === 'roofs' || name === 'context' || name.startsWith('ov_')) return 1;
  if (name.startsWith('landmarks') || name.startsWith('ovl_') || name.startsWith('ovu_')) return 2;
  if (name === 'trees' || name === 'forest_trees' || name === 'aerial_trees') return 3;
  if (name === 'walls_city' || name.startsWith('ovw_')) return 4;
  if (name === 'bridges' || name === 'piers' || name === 'breakwaters' || name.startsWith('ovb_')) return 5;
  return -1;
}

/** The mask of the screen: one byte for each pixel (the kind), rows from the top. `scale`: mask pixels for one screen pixel. */
export interface Mask { data: Uint8Array; w: number; h: number; scale: number }

const LAYER = 1;
const materials = new Map<string, MeshBasicMaterial>();
const planeIds = new WeakMap<Plane[], number>();
/** A joined scene is cut by clip planes: its mask material is cut by the same planes. */
function maskMaterial(kind: number, planes: Plane[] | null): MeshBasicMaterial {
  let id = 0;
  if (planes) {
    if (!planeIds.has(planes)) planeIds.set(planes, materials.size + 1);
    id = planeIds.get(planes)!;
  }
  const key = `${kind}:${id}`;
  let m = materials.get(key);
  if (!m) materials.set(key, (m = new MeshBasicMaterial({ color: new Color().setRGB(kind / 8, 0, 0), side: DoubleSide, fog: false, toneMapped: false, clippingPlanes: planes })));
  return m;
}

let target: WebGLRenderTarget | null = null;
let pixels = new Uint8Array(0);

export function renderMask(renderer: WebGLRenderer, scene: Scene, camera: OrthographicCamera, width: number, height: number, scale: number): Mask {
  const w = Math.max(1, Math.round(width * scale));
  const h = Math.max(1, Math.round(height * scale));
  target ??= new WebGLRenderTarget(w, h);
  if (target.width !== w || target.height !== h) target.setSize(w, h);

  const swapped: [Mesh, Material | Material[]][] = [];
  scene.traverseVisible((o) => {
    const mesh = o as Mesh;
    if (!mesh.isMesh) return;
    mesh.layers.disable(LAYER);
    const kind = kindOfNode(o.name || o.parent?.name || '');
    const own = mesh.material as Material;
    if (kind < 0 || !own.visible) return; // the ground photo hides the trees: they hide nothing then
    mesh.layers.enable(LAYER);
    swapped.push([mesh, mesh.material]);
    mesh.material = maskMaterial(kind, (own.clippingPlanes as Plane[] | null) ?? null);
  });

  const was = { layers: camera.layers.mask, target: renderer.getRenderTarget(), background: scene.background, clear: renderer.getClearColor(new Color()), alpha: renderer.getClearAlpha(), shadows: renderer.shadowMap.needsUpdate };
  camera.layers.set(LAYER);
  scene.background = null;
  renderer.shadowMap.needsUpdate = false; // the shadow map waits for the next picture: it must not be made from this layer
  renderer.setClearColor(0x000000, 0);
  renderer.setRenderTarget(target);
  renderer.render(scene, camera);
  if (pixels.length < w * h * 4) pixels = new Uint8Array(w * h * 4);
  renderer.readRenderTargetPixels(target, 0, 0, w, h, pixels);
  renderer.setRenderTarget(was.target);
  renderer.setClearColor(was.clear, was.alpha);
  renderer.shadowMap.needsUpdate = was.shadows;
  scene.background = was.background;
  camera.layers.mask = was.layers;
  for (const [mesh, material] of swapped) mesh.material = material;

  const data = new Uint8Array(w * h);
  for (let y = 0; y < h; y++) {
    const row = (h - 1 - y) * w * 4; // GL rows start at the bottom
    for (let x = 0; x < w; x++) data[y * w + x] = (pixels[row + 4 * x]! + 16) >> 5; // kind / 8 of 255
  }
  return { data, w, h, scale };
}
