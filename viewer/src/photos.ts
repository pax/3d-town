// Brief P02, contract v2.34: historical photos (`photos.json`). The switch "Fotografii istorice", the place markers, the view cones,
// the photo card, the list of photos of a place and of a building. Every text of the catalogue goes in with `textContent`.
import type { Site } from './site';
import {
  BufferGeometry, CanvasTexture, Color, DoubleSide, Float32BufferAttribute, Group, LineBasicMaterial, LineSegments, Mesh, MeshBasicMaterial, Points, PointsMaterial,
  Vector2, Vector3, type OrthographicCamera, type PerspectiveCamera, type Scene,
} from 'three';
import { LineMaterial } from 'three/examples/jsm/lines/LineMaterial.js';
import { LineSegments2 } from 'three/examples/jsm/lines/LineSegments2.js';
import { LineSegmentsGeometry } from 'three/examples/jsm/lines/LineSegmentsGeometry.js';
import { safeHttp } from './layers';
import type { Manifest } from './types';

export interface PhotoDate { text: string; from: number | null; to: number | null; precision: string }
export interface PhotoCamera { xz: [number, number]; y: number; bearing?: number; bearing_from?: string; fov?: number; position: string }
export interface PhotoSubject { xz: [number, number]; y: number; fid?: number; place?: string; position: string; approx?: boolean }
export interface PhotoRec {
  id: string; title: string; date?: PhotoDate; author?: string; credit?: string; licence?: string; url?: string;
  places: string[]; camera?: PhotoCamera; subject?: PhotoSubject;
}
export interface PlaceRec {
  id: string; type: 'entity' | 'street'; title: string; alt?: string; built?: number; gone?: number; lost?: boolean;
  fid?: number; xz?: [number, number]; y?: number; position?: string; approx?: boolean; photos: string[];
}
export interface PhotosFile {
  schema: number; title: string; credit: string; licence: string; approval?: unknown;
  counts: { photos: number; camera: number; subject: number; both: number; street: number; unplaced: number; demo?: number };
  demo?: boolean; places: PlaceRec[]; photos: PhotoRec[];
}

/** The horizontal field of view that the viewer assumes when a photo has none, and the length of a view cone (metres; assumed, set by eye). */
export const DEFAULT_FOV = 50;
export const CONE_M = 40;
export const DEMO_LINE = 'Demonstrație: locurile și unghiurile în violet sunt inventate';
export const DEMO_TEXT = 'poziție demonstrativă (inventată)';
export const NO_IMAGE = 'Imaginea nu este încă disponibilă';
const COLOUR_REAL = '#9a5b13';
const COLOUR_DEMO = '#6f46c1';
/** Rows of the building card that show before "Arată toate". */
export const ROW_LIMIT = 6;

// ---- pure helpers ----

/** Oldest first; a photo without a date last; then by id. */
export function sortPhotos<T extends Pick<PhotoRec, 'id' | 'date'>>(list: T[]): T[] {
  const key = (p: T): number => (p.date && p.date.from !== null ? p.date.from : Infinity);
  return [...list].sort((a, b) => {
    const d = key(a) - key(b);
    return d === 0 || Number.isNaN(d) ? (a.id < b.id ? -1 : a.id > b.id ? 1 : 0) : d;
  });
}
export const dateText = (p: Pick<PhotoRec, 'date'>): string => (p.date && p.date.from !== null ? p.date.text : 'fără dată');

/** Ground direction of a bearing (0 = north, clockwise) in scene coordinates: x east, z south (contract v2.34). */
export const coneDir = (bearingDeg: number): [number, number] => {
  const b = (bearingDeg * Math.PI) / 180;
  return [Math.sin(b), -Math.cos(b)];
};
/** The arc of a view cone: `steps + 1` points at distance `len` from the apex, from bearing - fov/2 to bearing + fov/2. */
export function coneArc(apex: [number, number], bearingDeg: number, fovDeg: number, len: number, steps: number): [number, number][] {
  const out: [number, number][] = [];
  for (let i = 0; i <= steps; i++) {
    const d = coneDir(bearingDeg - fovDeg / 2 + (fovDeg * i) / steps);
    out.push([apex[0] + d[0] * len, apex[1] + d[1] * len]);
  }
  return out;
}
/** The bearing of a photo for the cone: its own, else none (a photo without a bearing and without a subject has a point only). */
export const bearingOf = (p: PhotoRec): number | null => (p.camera?.bearing !== undefined ? p.camera.bearing : null);
/** Does the photo hold an invented value (contract v2.34, demo positions). */
export const isDemo = (p: PhotoRec): boolean => p.camera?.position === 'demo' || p.camera?.bearing_from === 'demo' || p.subject?.position === 'demo';

/** The text of a place: "dispărut (1938)", "poziție aproximativă", "poziție demonstrativă (inventată)". Empty list for a plain standing place. */
export function placeNotes(p: Pick<PlaceRec, 'lost' | 'gone' | 'approx' | 'position'>): string[] {
  const out: string[] = [];
  if (p.lost) out.push(p.gone ? `dispărut (${p.gone})` : 'dispărut');
  if (p.position === 'demo') out.push(DEMO_TEXT);
  else if (p.approx) out.push('poziție aproximativă');
  return out;
}

/** A place marker: one for a building (`fid`), else for a place, else for a subject point. */
export interface Marker {
  key: string; xz: [number, number]; y: number; fid?: number;
  places: PlaceRec[]; photos: string[];
  lost: boolean; approx: boolean; demo: boolean; gone?: number; title: string;
}

/** The markers of a file. A photo stands at its subject and at each linked place that has a position; photos of one building share one marker. */
export function buildMarkers(file: PhotosFile): Marker[] {
  const place = new Map(file.places.map((p) => [p.id, p]));
  const out = new Map<string, Marker & { realSource: boolean; standing: boolean; allApprox: boolean }>();
  const add = (key: string, xz: [number, number], y: number, fid: number | undefined, pl: PlaceRec | undefined, photo: string, demo: boolean, approx: boolean): void => {
    let m = out.get(key);
    if (!m) {
      m = { key, xz, y, fid, places: [], photos: [], lost: false, approx: true, demo: true, title: '', realSource: false, standing: false, allApprox: true };
      out.set(key, m);
    }
    if (!m.photos.includes(photo)) m.photos.push(photo);
    if (pl && !m.places.includes(pl)) m.places.push(pl);
    if (!demo) m.realSource = true;
    if (!approx && !demo) m.allApprox = false;      // an invented value never makes a marker look confirmed
    if (pl?.lost) {
      m.lost = true;
      if (pl.gone && !m.gone) m.gone = pl.gone;
    } else if (pl) m.standing = true;
  };
  for (const p of file.photos) {
    if (p.subject) {
      const s = p.subject;
      const pl = s.place ? place.get(s.place) : undefined;
      const key = s.fid !== undefined ? `f${s.fid}` : s.place ? `p${s.place}` : `x${s.xz[0].toFixed(1)},${s.xz[1].toFixed(1)}`;
      add(key, s.xz, s.y, s.fid, pl, p.id, s.position === 'demo', !!s.approx);
    }
  }
  for (const pl of file.places) {      // a photo is also at each linked place that has a position, also when its subject is another building
    if (!pl.xz) continue;
    for (const id of pl.photos) add(pl.fid !== undefined ? `f${pl.fid}` : `p${pl.id}`, pl.xz, pl.y ?? 0, pl.fid, pl, id, pl.position === 'demo', !!pl.approx);
  }
  return [...out.values()].map((m) => ({
    key: m.key, xz: m.xz, y: m.y, fid: m.fid, places: m.places, photos: m.photos,
    lost: m.lost, approx: m.approx && m.allApprox && m.realSource, demo: !m.realSource, gone: m.gone,
    title: m.places[0]?.title ?? 'Fotografii la această clădire',
  })).sort((a, b) => a.photos.length - b.photos.length || (a.key < b.key ? -1 : 1));
}

/** The photos of the buildings `fids`: real ones, and those that are there only through an invented subject or place ("Exemplu demonstrativ"). Each list is sorted. */
export function photosOfBuilding(file: PhotosFile, fids: number[]): { real: PhotoRec[]; demo: PhotoRec[] } {
  const set = new Set(fids);
  const placeById = new Map(file.places.map((p) => [p.id, p]));
  const kind = new Map<string, 'real' | 'demo'>();      // a real route to the building wins over an invented one
  const mark = (id: string, k: 'real' | 'demo'): void => {
    if (kind.get(id) !== 'real') kind.set(id, k);
  };
  for (const p of file.photos) {
    if (p.subject?.fid === undefined || !set.has(p.subject.fid)) continue;
    const placeDemo = p.subject.place ? placeById.get(p.subject.place)?.position === 'demo' : false;
    mark(p.id, p.subject.position === 'demo' || placeDemo ? 'demo' : 'real');
  }
  for (const pl of file.places) {
    if (pl.fid === undefined || !set.has(pl.fid)) continue;
    for (const id of pl.photos) mark(id, pl.position === 'demo' ? 'demo' : 'real');
  }
  const pick = (k: 'real' | 'demo'): PhotoRec[] => sortPhotos(file.photos.filter((p) => kind.get(p.id) === k));
  return { real: pick('real'), demo: pick('demo') };
}

// ---- the layer ----

export interface PhotosOpts {
  scene: Scene;
  camera: () => PerspectiveCamera | OrthographicCamera;
  canvas: HTMLCanvasElement;
  manifest: Manifest;
  base: string;
  /** Terrain height under (x, z), `fallback` when none. */
  groundAt: (x: number, z: number, fallback: number) => number;
  requestRender: () => void;
  /** The switch or the open photo changed (for the link). */
  onChange: (s: { on: boolean; photo: string | null }) => void;
  /** Bring a ground point into the free map area, zooming in to `zoom` at least. `animate` false: jump (the link has no camera of its own). */
  focus: (x: number, y: number, z: number, zoom: number, animate: boolean) => void;
  /** Turn the view to `bearing` at the lowest tilt, with the centre at (cx, cz). */
  look: (bearing: number, cx: number, cz: number) => void;
  /** Open the card of a building. */
  selectBuilding: (fid: number) => void;
  /** The file has loaded (the card of the selected building shows its photos now). */
  onLoaded: () => void;
  /** Contract v2.72: what this site shows. */
  site: Promise<Site>;
}

function el<K extends keyof HTMLElementTagNameMap>(tag: K, text?: string, cls?: string): HTMLElementTagNameMap[K] {
  const e = document.createElement(tag);
  if (text !== undefined) e.textContent = text;
  if (cls) e.className = cls;
  return e;
}
function btn(text: string, cls: string, fn: () => void): HTMLButtonElement {
  const b = el('button', text, cls);
  b.type = 'button';
  b.addEventListener('click', fn);
  return b;
}

function dotTexture(): CanvasTexture {
  const c = document.createElement('canvas');
  c.width = c.height = 64;
  const g = c.getContext('2d')!;
  g.fillStyle = '#fff';
  g.beginPath();
  g.arc(32, 32, 28, 0, Math.PI * 2);
  g.fill();
  return new CanvasTexture(c);
}

const RINGS = 3;
const ARC = 8;
const LIFT = 1.2;
const DOT_HIT_PX = 14;

/** Cone style: the colour says real or invented; a derived bearing is lighter. */
const FAINT = { fill: 0.13, edge: 0.42 };
const STRONG = { fill: 0.55, edge: 1 };

export function createPhotos(o: PhotosOpts) {
  // Hidden for visitors (owner, 2026-12-24): the demo positions are invented. `?photos=1` in the address shows the layer, for the tests and for work on it; the placement tool (`?place=photos`) needs it too.
  const q = new URLSearchParams(location.search);
  const file = q.has('photos') || q.get('place') === 'photos' ? o.manifest.files.photos : undefined;
  let data: PhotosFile | null = null;
  let loading: Promise<void> | null = null;
  let on = false;
  let hidden = false;
  let openId: string | null = null;
  let wantId: string | null = null;      // a link asked for a photo before the file loaded
  let wantFocus = false;
  let hover: string | null = null;
  let markers: Marker[] = [];
  const markerEls = new Map<string, HTMLButtonElement>();
  let byId = new Map<string, PhotoRec>();
  let placeById = new Map<string, PlaceRec>();
  const root = new Group();
  root.name = 'photos';
  const strong = new Group();
  strong.name = 'photos-strong';
  root.add(strong);
  const faint = new Group();
  faint.name = 'photos-faint';
  root.add(faint);
  let box: HTMLElement | null = null;
  let banner: HTMLElement | null = null;
  const vec = new Vector3();
  const tex = dotTexture();
  const camPoints: { id: string; x: number; y: number; z: number }[] = [];
  let lastList: { title: string; ids: string[]; fid?: number; notes: string[] } | null = null;

  const colourOf = (p: PhotoRec): string => (isDemo(p) ? COLOUR_DEMO : COLOUR_REAL);
  const lightOf = (p: PhotoRec): boolean => p.camera?.bearing_from !== 'catalogue';

  // ---- cones ----
  /** The vertices (x, y, z) and the alpha of a cone: the apex, then `RINGS` arcs of `ARC + 1` points. The height follows the terrain. */
  function coneMesh(p: PhotoRec, bearing: number, look: { fill: number; edge: number }): { fill: number[]; edge: number[]; fillA: number[]; edgeA: number[] } | null {
    const c = p.camera;
    if (!c) return null;
    const fov = c.fov ?? DEFAULT_FOV;
    const h = (x: number, z: number): number => o.groundAt(x, z, c.y) + LIFT;
    const apex: [number, number, number] = [c.xz[0], h(c.xz[0], c.xz[1]), c.xz[1]];
    const pos: number[] = [...apex];
    const alpha: number[] = [look.fill];
    for (let r = 1; r <= RINGS; r++) {
      for (const [x, z] of coneArc(c.xz, bearing, fov, (CONE_M * r) / RINGS, ARC)) pos.push(x, h(x, z), z);
      for (let i = 0; i <= ARC; i++) alpha.push(look.fill * (1 - 0.8 * (r / RINGS)));
    }
    const tri: number[] = [];
    const triA: number[] = [];
    const at = (i: number): number[] => [pos[i * 3]!, pos[i * 3 + 1]!, pos[i * 3 + 2]!];
    const push = (a: number, b: number, d: number): void => {
      for (const i of [a, b, d]) {
        tri.push(...at(i));
        triA.push(alpha[i]!);
      }
    };
    const ring = (r: number, i: number): number => 1 + (r - 1) * (ARC + 1) + i;
    for (let i = 0; i < ARC; i++) push(0, ring(1, i), ring(1, i + 1));
    for (let r = 1; r < RINGS; r++) {
      for (let i = 0; i < ARC; i++) {
        push(ring(r, i), ring(r + 1, i), ring(r + 1, i + 1));
        push(ring(r, i), ring(r + 1, i + 1), ring(r, i + 1));
      }
    }
    const edge: number[] = [];
    const edgeA: number[] = [];
    const seg = (a: number, b: number, fa: number, fb: number): void => {
      edge.push(...at(a), ...at(b));
      edgeA.push(fa, fb);
    };
    seg(0, ring(RINGS, 0), look.edge, look.edge * 0.5);
    seg(0, ring(RINGS, ARC), look.edge, look.edge * 0.5);
    for (let i = 0; i < ARC; i++) seg(ring(RINGS, i), ring(RINGS, i + 1), look.edge * 0.5, look.edge * 0.5);
    return { fill: tri, edge, fillA: triA, edgeA };
  }
  const fillMat = (): MeshBasicMaterial => new MeshBasicMaterial({ vertexColors: true, transparent: true, depthTest: false, depthWrite: false, side: DoubleSide });
  const edgeMat = (): LineBasicMaterial => new LineBasicMaterial({ vertexColors: true, transparent: true, depthTest: false, depthWrite: false });

  /** Build the cone objects of `photos` with one look; the colour follows the photo (real or invented). */
  function coneGroup(photos: PhotoRec[], look: (p: PhotoRec) => { fill: number; edge: number }, name: string): Group {
    const g = new Group();
    g.name = name;
    const fill: number[] = [];
    const edge: number[] = [];
    const fc: number[] = [];
    const ec: number[] = [];
    for (const p of photos) {
      const b = bearingOf(p);
      if (b === null) continue;
      const l = look(p);
      const m = coneMesh(p, b, l);
      if (!m) continue;
      const { r, g: gg, b: bb } = new Color(colourOf(p));      // sRGB hex to the linear colour that a vertex colour holds
      fill.push(...m.fill);
      m.fillA.forEach((a) => fc.push(r, gg, bb, a));
      edge.push(...m.edge);
      m.edgeA.forEach((a) => ec.push(r, gg, bb, a));
    }
    const fg = new BufferGeometry();
    fg.setAttribute('position', new Float32BufferAttribute(fill, 3));
    fg.setAttribute('color', new Float32BufferAttribute(fc, 4));
    const eg = new BufferGeometry();
    eg.setAttribute('position', new Float32BufferAttribute(edge, 3));
    eg.setAttribute('color', new Float32BufferAttribute(ec, 4));
    const mesh = new Mesh(fg, fillMat());
    mesh.frustumCulled = false;
    mesh.renderOrder = 44;
    const lines = new LineSegments(eg, edgeMat());
    lines.frustumCulled = false;
    lines.renderOrder = 45;
    g.add(mesh, lines);
    return g;
  }
  /** The camera points of `photos` as dots: a white disc under a coloured one. */
  function dotGroup(photos: PhotoRec[], px: number, name: string): Group {
    const g = new Group();
    g.name = name;
    const pos: number[] = [];
    const col: number[] = [];
    for (const p of photos) {
      const c = p.camera;
      if (!c) continue;
      pos.push(c.xz[0], o.groundAt(c.xz[0], c.xz[1], c.y) + LIFT, c.xz[1]);
      const k = new Color(colourOf(p));
      col.push(k.r, k.g, k.b);
    }
    const mk = (size: number, colours: boolean, order: number): Points => {
      const geo = new BufferGeometry();
      geo.setAttribute('position', new Float32BufferAttribute(pos, 3));
      if (colours) geo.setAttribute('color', new Float32BufferAttribute(col, 3));
      const pt = new Points(geo, new PointsMaterial({ size, sizeAttenuation: false, map: tex, transparent: true, alphaTest: 0.4, depthTest: false, depthWrite: false, vertexColors: colours, color: colours ? 0xffffff : 0xffffff }));
      pt.frustumCulled = false;
      pt.renderOrder = order;
      return pt;
    };
    g.add(mk(px + 4, false, 46), mk(px, true, 47));
    return g;
  }
  /** The thin line from the camera point to the subject of a photo, 2 px wide. */
  function subjectLine(p: PhotoRec): LineSegments2 | null {
    if (!p.camera || !p.subject) return null;
    const c = p.camera;
    const s = p.subject;
    const geo = new LineSegmentsGeometry();
    geo.setPositions([c.xz[0], o.groundAt(c.xz[0], c.xz[1], c.y) + LIFT + 1, c.xz[1], s.xz[0], s.y + 1, s.xz[1]]);
    const mat = new LineMaterial({ color: colourOf(p), linewidth: 2, transparent: true, opacity: 0.9, depthTest: false, depthWrite: false });
    const size = new Vector2();
    const line = new LineSegments2(geo, mat);
    line.onBeforeRender = (r) => mat.resolution.copy(r.getSize(size));
    line.frustumCulled = false;
    line.renderOrder = 48;
    line.name = 'photo-line';
    return line;
  }

  function disposeGroup(g: Group): void {
    g.traverse((ch) => {
      const m = ch as unknown as { geometry?: { dispose(): void }; material?: { dispose(): void } };
      m.geometry?.dispose();
      m.material?.dispose();
    });
    g.clear();
  }
  /** The strong cone of the open photo and of the photo under the pointer. */
  function drawStrong(): void {
    strong.children.slice().forEach((c) => {
      strong.remove(c);
      disposeGroup(c as Group);
    });
    const ids = [openId, hover && hover !== openId ? hover : null].filter((x): x is string => !!x);
    const list = ids.map((id) => byId.get(id)).filter((p): p is PhotoRec => !!p);
    if (list.length) {
      strong.add(coneGroup(list, (p) => (p.id === openId ? STRONG : { fill: 0.4, edge: 0.9 }), 'strong-cones'));
      strong.add(dotGroup(list, 13, 'strong-dots'));
      const open = openId ? byId.get(openId) : undefined;
      const line = open ? subjectLine(open) : null;
      if (line) strong.add(line);
    }
    strong.visible = list.length > 0;
    o.requestRender();
  }
  function drawFaint(): void {
    faint.children.slice().forEach((c) => {
      faint.remove(c);
      disposeGroup(c as Group);
    });
    if (!data) return;
    const list = data.photos.filter((p) => p.camera);
    faint.add(coneGroup(list, (p) => (lightOf(p) ? FAINT : { fill: 0.2, edge: 0.6 }), 'faint-cones'));
    faint.add(dotGroup(list, 7, 'faint-dots'));
    camPoints.length = 0;
    for (const p of list) camPoints.push({ id: p.id, x: p.camera!.xz[0], y: o.groundAt(p.camera!.xz[0], p.camera!.xz[1], p.camera!.y) + LIFT, z: p.camera!.xz[1] });
  }

  // ---- place markers (DOM) ----
  function markerClass(m: Marker): string {
    return `pm ${m.lost ? 'pm-lost' : m.approx ? 'pm-approx' : 'pm-standing'}${m.demo ? ' pm-demo' : ''}`;
  }
  function buildMarkerEls(): void {
    if (!box) {
      box = el('div');
      box.id = 'photo-markers';
      document.body.append(box);
      window.addEventListener('resize', place);
    }
    box.replaceChildren();
    markerEls.clear();
    for (const m of markers) {
      const b = el('button', m.photos.length > 99 ? '99+' : String(m.photos.length), markerClass(m));
      b.type = 'button';
      b.dataset.key = m.key;
      const notes = [m.lost ? (m.gone ? `dispărut (${m.gone})` : 'dispărut') : '', m.demo ? 'poziție demonstrativă' : m.approx ? 'poziție aproximativă' : ''].filter(Boolean).join(', ');
      b.setAttribute('aria-label', `${m.photos.length} fotografii: ${m.title}${notes ? ` (${notes})` : ''}`);
      b.title = `${m.title} · ${m.photos.length} fotografii${notes ? ` · ${notes}` : ''}`;
      b.hidden = true;
      b.addEventListener('click', () => openMarker(m));
      markerEls.set(m.key, b);
      box.append(b);
    }
  }
  /** Put each marker at its place on the screen; hide it behind the camera or off the screen. */
  function place(): void {
    if (!markers.length) return;
    const rect = o.canvas.getBoundingClientRect();
    const cam = o.camera();
    cam.updateMatrixWorld();
    // A marker under the control column or the credit line is hidden: it would peek out from under them.
    const right = document.getElementById('controls')?.getBoundingClientRect().left ?? rect.right;
    const bottom = document.getElementById('credit-line')?.getBoundingClientRect().top ?? rect.bottom;
    for (const m of markers) {
      const e = markerEls.get(m.key);
      if (!e) continue;
      if (!on) {
        e.hidden = true;
        continue;
      }
      e.hidden = false;
      vec.set(m.xz[0], m.y + 2, m.xz[1]).project(cam);
      const x = rect.left + ((vec.x + 1) / 2) * rect.width;
      const y = rect.top + ((1 - vec.y) / 2) * rect.height;
      const out = vec.z > 1 || x < rect.left || x > right - 14 || y < rect.top || y > bottom - 12;
      e.style.visibility = out ? 'hidden' : 'visible';
      e.style.transform = `translate(${Math.round(x)}px, ${Math.round(y)}px) translate(-50%, -50%)`;
    }
  }
  function markOpen(): void {
    const open = openId ? byId.get(openId) : undefined;
    const keys = new Set(markers.filter((m) => open && m.photos.includes(open.id)).map((m) => m.key));
    markerEls.forEach((e, k) => e.classList.toggle('pm-open', keys.has(k)));
  }

  // ---- cards ----
  const card = (): HTMLElement => document.getElementById('photocard')!;
  function closeButton(): HTMLButtonElement {
    const c = btn('×', '', () => close());
    c.id = 'photocard-close';
    c.setAttribute('aria-label', 'Închide fișa');
    return c;
  }
  const row = (p: PhotoRec, fn: () => void): HTMLLIElement => {
    const li = el('li');
    const b = btn('', 'photo-row', fn);
    b.dataset.photo = p.id;
    b.append(el('span', p.title, 'pr-title'), el('small', dateText(p), 'pr-date'));
    li.append(b);
    return li;
  };
  /** The list of photos of a place or marker. */
  function showList(title: string, ids: string[], notes: string[], fid?: number, centre?: [number, number, number]): void {
    lastList = { title, ids, fid, notes };
    const c = card();
    const photos = sortPhotos(ids.map((i) => byId.get(i)).filter((p): p is PhotoRec => !!p));
    const body = el('div', undefined, 'photo-body');
    body.append(el('h2', title));
    for (const n of notes) body.append(el('p', n, 'photo-note'));
    if (fid !== undefined) body.append(btn('Fișa clădirii', 'photo-link', () => o.selectBuilding(fid)));
    body.append(el('p', `${photos.length} ${photos.length === 1 ? 'fotografie' : 'fotografii'}`, 'photo-count'));
    const ul = el('ul', undefined, 'photo-rows');
    for (const p of photos) ul.append(row(p, () => open(p.id, { from: 'list', animate: true })));
    body.append(ul);
    c.replaceChildren(closeButton(), body);
    c.hidden = false;
    c.dataset.mode = 'list';
    place();
    if (centre) o.focus(centre[0], centre[1], centre[2], 2, true);
  }
  function openMarker(m: Marker): void {
    openId = null;
    drawStrong();
    markOpen();
    o.onChange({ on, photo: null });
    const notes: string[] = [];
    if (m.lost) notes.push(m.gone ? `dispărut (${m.gone})` : 'dispărut');
    if (m.demo) notes.push(DEMO_TEXT);
    else if (m.approx) notes.push('poziție aproximativă');
    showList(m.title, m.photos, notes, m.fid, [m.xz[0], m.y, m.xz[1]]);
  }
  function openPlace(pl: PlaceRec): void {
    openId = null;
    drawStrong();
    markOpen();
    o.onChange({ on, photo: null });
    showList(pl.title, pl.photos, placeNotes(pl), pl.fid, pl.xz ? [pl.xz[0], pl.y ?? 0, pl.xz[1]] : undefined);
  }

  function showPhoto(p: PhotoRec, fromList: boolean): void {
    const c = card();
    const body = el('div', undefined, 'photo-body');
    if (fromList && lastList) {
      const l = lastList;
      body.append(btn('‹ Lista fotografiilor', 'photo-link photo-back', () => showList(l.title, l.ids, l.notes, l.fid)));
    }
    body.append(el('h2', p.title));
    body.append(el('p', dateText(p), 'photo-date'));
    body.append(el('div', NO_IMAGE, 'photo-image'));
    const dl = el('dl');
    const field = (k: string, v: string | undefined): void => {
      if (v) dl.append(el('dt', k), el('dd', v));
    };
    field('Autor', p.author);
    field('Credit', p.credit ?? data?.credit);
    field('Licență', p.licence ?? data?.licence);
    if (dl.children.length) body.append(dl);
    const places = p.places.map((id) => placeById.get(id)).filter((x): x is PlaceRec => !!x);
    if (places.length) {
      const ul = el('ul', undefined, 'photo-places');
      for (const pl of places) {
        const li = el('li');
        li.append(btn(pl.title, 'photo-link photo-place', () => openPlace(pl)));
        const n = placeNotes(pl).filter((t) => t !== DEMO_TEXT);
        if (n.length) li.append(el('small', ` ${n.join(', ')}`));
        ul.append(li);
      }
      body.append(el('h3', places.length === 1 ? 'Loc' : 'Locuri'), ul);
    }
    if (p.camera?.bearing !== undefined) body.append(btn('Privește în direcția fotografiei', 'photo-look', () => look(p)));
    const notes: string[] = [];
    if (p.camera?.position === 'demo' || p.camera?.bearing_from === 'demo') notes.push(`Punctul și direcția fotografului: ${DEMO_TEXT}.`);
    if (p.subject?.position === 'demo') notes.push(`Locul fotografiat: ${DEMO_TEXT}.`);
    else if (p.subject?.approx) notes.push('Locul fotografiat: poziție aproximativă.');
    for (const n of notes) body.append(el('p', n, `photo-note${n.includes('inventată') ? ' photo-demo' : ''}`));
    const href = safeHttp(p.url);
    if (href) {
      const a = el('a', 'Pagina fotografiei');
      a.href = href;
      a.target = '_blank';
      a.rel = 'noopener noreferrer';
      const para = el('p');
      para.append(a);
      body.append(para);
    }
    c.replaceChildren(closeButton(), body);
    c.hidden = false;
    c.dataset.mode = 'photo';
    c.dataset.photo = p.id;
    place();
  }
  function look(p: PhotoRec): void {
    const c = p.camera;
    if (!c || c.bearing === undefined) return;
    const d = coneDir(c.bearing);
    o.look(c.bearing, c.xz[0] + d[0] * 20, c.xz[1] + d[1] * 20);
  }

  /** Open a photo: its card, its strong cone, the line to its subject. An unknown id does nothing and returns false. */
  function open(id: string, opt: { from?: 'list'; animate?: boolean } = {}): boolean {
    const p = byId.get(id);
    if (!p) return false;
    openId = id;
    showPhoto(p, opt.from === 'list');
    drawStrong();
    markOpen();
    const pts = [p.camera && { x: p.camera.xz[0], z: p.camera.xz[1], y: p.camera.y }, p.subject && { x: p.subject.xz[0], z: p.subject.xz[1], y: p.subject.y }].filter(Boolean) as { x: number; y: number; z: number }[];
    if (pts.length && opt.animate !== undefined) {
      const mx = pts.reduce((a, q) => a + q.x, 0) / pts.length;
      const my = pts.reduce((a, q) => a + q.y, 0) / pts.length;
      const mz = pts.reduce((a, q) => a + q.z, 0) / pts.length;
      o.focus(mx, my, mz, 2.2, opt.animate);
    }
    o.onChange({ on, photo: id });
    return true;
  }
  function close(): void {
    const had = openId !== null;
    openId = null;
    lastList = null;
    card().hidden = true;
    place();
    drawStrong();
    markOpen();
    if (had) o.onChange({ on, photo: null });
    o.requestRender();
  }
  /** The card hides without a state change of the photo layer (a building card opens). */
  function closeCard(): void {
    if (card().hidden && openId === null) return;
    close();
  }

  // ---- building card ----
  /** "Fotografii istorice (n)" on the card of the buildings `fids`; the invented ones under "Exemplu demonstrativ". Also when the switch is off. */
  function showOnCard(cardEl: HTMLElement, fids: number[]): void {
    cardEl.querySelector('#card-photos')?.remove();
    if (!data) return;
    const { real, demo } = photosOfBuilding(data, fids);
    if (!real.length && !demo.length) return;
    const key = fids.join(',');
    if (key !== cardKey) {
      cardKey = key;
      cardAll = false;
    }
    const sec = el('section');
    sec.id = 'card-photos';
    const part = (heading: string, list: PhotoRec[], id: string): void => {
      if (!list.length) return;
      sec.append(el('h3', `${heading} (${list.length})`));
      const ul = el('ul', undefined, 'photo-rows');
      ul.id = id;
      const shown = cardAll ? list : list.slice(0, ROW_LIMIT);
      for (const p of shown) ul.append(row(p, () => open(p.id, { animate: true })));
      sec.append(ul);
    };
    part('Fotografii istorice', real, 'card-photos-real');
    part('Exemplu demonstrativ', demo, 'card-photos-demo');
    if (!cardAll && (real.length > ROW_LIMIT || demo.length > ROW_LIMIT)) {
      sec.append(btn(`Arată toate (${real.length + demo.length})`, 'within-more', () => {
        cardAll = true;
        showOnCard(cardEl, fids);
      }));
    }
    cardEl.append(sec);
  }
  let cardKey = '';
  let cardAll = false;

  // ---- menu ----
  function fillMenu(): void {
    const row = document.getElementById('photo-layer');
    if (!row || !data) return;
    row.hidden = false;
    const count = row.querySelector('.photo-n');
    if (count) count.textContent = ` ${data.counts.photos}`;
    const un = row.querySelector<HTMLElement>('.photo-unplaced');
    if (un) {
      un.hidden = data.counts.unplaced <= 0;
      un.textContent = `${data.counts.unplaced} fără loc cunoscut`;
    }
    const input = row.querySelector<HTMLInputElement>('input');
    if (input) input.checked = on;
  }
  function setBanner(): void {
    if (!banner) {
      banner = el('div', DEMO_LINE);
      banner.id = 'photo-demo';
      banner.setAttribute('role', 'status');
      document.body.append(banner);
    }
    banner.hidden = !(on && data?.demo);
  }

  function setOn(value: boolean, notify = true): void {
    if (on === value || (value && hidden)) return;
    on = value;
    faint.visible = on;
    place();
    setBanner();
    fillMenu();
    o.requestRender();
    if (notify) o.onChange({ on, photo: openId });
  }

  function load(): Promise<void> {
    if (!file || loading) return loading ?? Promise.resolve();
    loading = known.then(() => (hidden ? undefined : read()));
    return loading;
  }
  function read(): Promise<void> {
    return fetch(`${o.base}/${file!.path}?v=${encodeURIComponent(o.manifest.built)}`)
      .then((r) => (r.ok ? (r.json() as Promise<PhotosFile>) : Promise.reject(new Error(String(r.status)))))
      .then((j) => {
        if (!Array.isArray(j.photos) || !Array.isArray(j.places)) throw new Error('shape');
        data = j;
        byId = new Map(j.photos.map((p) => [p.id, p]));
        placeById = new Map(j.places.map((p) => [p.id, p]));
        markers = buildMarkers(j);
        o.scene.add(root);
        drawFaint();
        faint.visible = on;
        buildMarkerEls();
        place();
        markOpen();
        fillMenu();
        setBanner();
        if (wantId) {
          const id = wantId;
          wantId = null;
          open(id, wantFocus ? { animate: false } : {});
        }
        o.onLoaded();
        o.requestRender();
      })
      .catch((e) => console.warn('photos.json:', e));
  }

  // Contract v2.72: a site can hide the photos. A link that asks for them loses its keys.
  const known = o.site.then((s) => {
    if (!s.hide.has('photos')) return;
    hidden = true;
    if (!on && wantId === null) return;
    wantId = null;
    setOn(false, false);
    o.onChange({ on: false, photo: null });
  });

  // ---- pointer on the map ----
  function dotAt(clientX: number, clientY: number): string | null {
    if (!on || !camPoints.length) return null;
    const rect = o.canvas.getBoundingClientRect();
    const cam = o.camera();
    let best: string | null = null;
    let bestD = DOT_HIT_PX;
    for (const c of camPoints) {
      vec.set(c.x, c.y, c.z).project(cam);
      if (vec.z > 1) continue;
      const d = Math.hypot(rect.left + ((vec.x + 1) / 2) * rect.width - clientX, rect.top + ((1 - vec.y) / 2) * rect.height - clientY);
      if (d <= bestD) {
        bestD = d;
        best = c.id;
      }
    }
    return best;
  }
  let hoverFrame = 0;
  o.canvas.addEventListener('pointermove', (e) => {
    if (e.pointerType !== 'mouse' || e.buttons || !on) return;
    cancelAnimationFrame(hoverFrame);
    hoverFrame = requestAnimationFrame(() => {
      const id = dotAt(e.clientX, e.clientY);
      if (id !== hover) {
        hover = id;
        o.canvas.style.cursor = id ? 'pointer' : '';
        drawStrong();
      }
    });
  });

  return {
    has: !!file,
    /** The site hides the photos (contract v2.72); known when `known` has resolved. The credits still name them. */
    get hidden(): boolean { return hidden; },
    known,
    load,
    setOn,
    on: (): boolean => on,
    /** A link asked for this photo (`f=`). Before the load it waits; an unknown id is ignored after the load. `focus` false: the link has a camera of its own. */
    openLink(id: string | null | undefined, focus: boolean): void {
      if (!id) {
        if (openId !== null) close();
        wantId = null;
        return;
      }
      if (!data) {
        wantId = id;
        wantFocus = focus;
        return;
      }
      if (openId !== id) open(id, focus ? { animate: false } : {});
    },
    openedId: (): string | null => openId,
    isOpen: (): boolean => !card().hidden,
    close,
    closeCard,
    showOnCard,
    viewMoved: place,
    /** The photo whose camera point is within reach of a screen point (client px), or null. */
    cameraAt: dotAt,
    openPhoto: (id: string): boolean => open(id, { animate: true }),
    /** Client px of the camera point of photo `id`, or null (tests). */
    screenOfCamera(id: string): [number, number] | null {
      const c = camPoints.find((q) => q.id === id);
      if (!c) return null;
      const rect = o.canvas.getBoundingClientRect();
      vec.set(c.x, c.y, c.z).project(o.camera());
      return [rect.left + ((vec.x + 1) / 2) * rect.width, rect.top + ((1 - vec.y) / 2) * rect.height];
    },
    /** Tests. */
    get data(): PhotosFile | null { return data; },
    markers: (): Marker[] => markers,
    coneCount: (): number => (faint.children[0]?.children[0] as Mesh | undefined)?.geometry.getAttribute('position')?.count ?? 0,
    strongVisible: (): boolean => strong.visible,
  };
}
