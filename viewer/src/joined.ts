// Brief 117: neighbour scenes that load as one place. All scenes share EPSG:3844, so a neighbour needs an offset only.
// The pure functions are on top; `createJoined` draws the neighbours and changes the open scene (a reload behind a still picture).
import { Vector3, type Scene, type WebGLRenderer } from 'three';
import type { Box, SceneExtent, TabletopCamera } from './camera';
import { ZOOM_MAX, decodeHash, encodeHash, readKey, withKey } from './hash';
import { frameOf, type IndexEntry, type SceneFrame } from './related';
import type { Neighbour, loadNeighbour } from './town'; // types only: the unit tests load this file without a page
import { sceneSides, type Look, type Manifest, type ViewState } from './types';

/** The view must come this near (metres) to the box of a neighbour before its overview loads. */
export const NEAR_M = 500;
/** The camera target must be this far (metres) outside the open scene before the neighbour becomes the open scene. */
export const HYSTERESIS_M = 150;
/** The camera target must come this near (metres) to a neighbour before the files of its page load early. */
export const WARM_M = 600;
/** The view must rest this long before a change of the open scene. */
const REST_MS = 450;
const STILL_KEY = 'joined-still';
/** A still older than this is not the still of this load. */
const STILL_MAX_AGE_MS = 30_000;

type Origin = { east: number; north: number; elevation?: number };

/** The scenes that join `id`: the link counts in both directions. A draft or an unknown id is left out. Order of the list. */
export function joinsOf(list: readonly IndexEntry[], id: string): string[] {
  const named = new Set(list.find((t) => t.id === id)?.joins ?? []);
  return list.filter((t) => t.id !== id && !t.draft && (named.has(t.id) || (t.joins ?? []).includes(id))).map((t) => t.id);
}

/** Where the zero of scene `other` lies in scene `open`: x east, y up, z south (metres). */
export function offsetOf(open: Origin, other: Origin): [number, number, number] {
  return [other.east - open.east, (other.elevation ?? 0) - (open.elevation ?? 0), open.north - other.north];
}

/** The ground box of a scene of size `size`, moved by (dx, dz). */
export function boxOf(size: number | readonly number[], dx = 0, dz = 0): Box {
  const [w, d] = sceneSides(size);
  return [dx - w / 2, dz - d / 2, dx + w / 2, dz + d / 2];
}

/** The box without a margin of `m` metres on each side. */
export function shrink([x0, z0, x1, z1]: Box, m: number): Box {
  return [x0 + m, z0 + m, x1 - m, z1 - m];
}

/**
 * How far (metres) the neighbour runs under the open scene: about two pixels of ground. The clip is a `discard` for each pixel,
 * not for each antialiasing sample: a clip exactly on the edge leaves a hairline of background.
 */
export function seamInset(metresPerPixel: number, tiltDeg: number): number {
  return Math.max(2, (2 * metresPerPixel) / Math.sin((tiltDeg * Math.PI) / 180));
}

/** Four planes [nx, ny, nz, constant] for `clipIntersection`: a point is cut only when it is on the negative side of all four, that is inside `box`. */
export function clipOutside([x0, z0, x1, z1]: Box): [number, number, number, number][] {
  return [[-1, 0, 0, x0], [1, 0, 0, -x1], [0, 0, -1, z0], [0, 0, 1, -z1]];
}

/** How far (metres) the point (x, z) lies outside the box. 0 inside. */
export function outsideBy([x0, z0, x1, z1]: Box, x: number, z: number): number {
  return Math.hypot(Math.max(x0 - x, 0, x - x1), Math.max(z0 - z, 0, z - z1));
}

export function boxesTouch(a: Box, b: Box, margin = 0): boolean {
  return a[0] - margin <= b[2] && a[2] + margin >= b[0] && a[1] - margin <= b[3] && a[3] + margin >= b[1];
}

/** The neighbour that must become the open scene for the camera target (x, z), or null. The open scene wins until the target is `HYSTERESIS_M` outside it. */
export function switchTo<T extends { box: Box }>(open: Box, others: readonly T[], x: number, z: number): T | null {
  if (outsideBy(open, x, z) <= HYSTERESIS_M) return null;
  return others.find((o) => outsideBy(o.box, x, z) === 0) ?? null;
}

/**
 * The files that the page of a neighbour reads before its first picture and that the join has not read yet, for a target at (x, z) in the frame
 * of the neighbour. The tile under the target goes along only when the target is inside the scene: before that, another tile can become the first one.
 */
export function warmFiles(m: Manifest, x: number, z: number): string[] {
  const tile = m.tiles?.list.find(({ bounds: [x0, z0, x1, z1] }) => x >= x0 && x < x1 && z >= z0 && z < z1);
  return [m.files.buildings, m.files.routes, m.files.places, tile].flatMap((f) => (f ? [f.path] : []));
}

/** The zoom that keeps the ground width on screen, or null when the other scene cannot show that width. */
export function keptZoom(from: SceneFrame, to: SceneFrame, zoom: number): number | null {
  const z = (zoom * to.frame) / from.frame;
  return z >= to.zoomMin * 0.999 && z <= ZOOM_MAX * 1.001 ? z : null;
}

/**
 * The link of the other scene for the same view. Looks, layers and overlays go along. A switch that the open scene does
 * not have (the ground photo) takes the value of `default_layers` of the other scene. A selection does not go along.
 */
export function switchHash(s: ViewState, id: string, at: { zoom: number; cx: number; cz: number }, hasPhoto: boolean, defaults: readonly string[] = []): string {
  const next: ViewState = { ...s, ...at, town: id, selected: null, selectedOsm: null, group: null, route: null, photo: null };
  const d = decodeHash(`l=${defaults.join(',')}`);
  if (!hasPhoto && d.ortho) {
    next.ortho = true;
    next.fx = { ...next.fx, ortho: d.fx?.ortho, orthoSat: d.fx?.orthoSat };
  }
  return encodeHash(next, hasPhoto || defaults.length > 0);
}

/** The still picture that the page before this one left (index.html shows it before the first paint). Read once. */
export function takeArrival(): { t0: number; name: string } | null {
  try {
    const raw = sessionStorage.getItem(STILL_KEY);
    if (!raw) return null;
    sessionStorage.removeItem(STILL_KEY);
    const s = JSON.parse(raw) as { hash: string; t0: number; name: string };
    if (s.hash === location.hash && Date.now() - s.t0 < STILL_MAX_AGE_MS && document.getElementById('join-still')) return s;
  } catch {
    // no storage: no still
  }
  removeStill(0);
  return null;
}

export function removeStill(ms = 220): void {
  const el = document.getElementById('join-still');
  document.documentElement.classList.remove('joining');
  if (!el) return;
  el.style.opacity = '0';
  setTimeout(() => el.remove(), ms);
}

export interface JoinedDeps {
  root: string;
  id: string;
  manifest: Manifest;
  /** The entries of `towns/index.json`, when the place picker has read them. */
  list: () => Promise<readonly IndexEntry[]>;
  scene: Scene;
  renderer: WebGLRenderer;
  cam: TabletopCamera;
  extent: SceneExtent;
  state: () => ViewState;
  /** The ground that the screen shows (scene x and z). */
  view: () => Box;
  /** A card, a selection or an open window: the open scene does not change. */
  blocked: () => boolean;
  /** The ground photo of the open scene is on the ground (brief 120). False before the first view and when the visitor turned it off. */
  photoOn: () => boolean;
  requestRender: () => void;
  /** `loadNeighbour` of town.ts. */
  load: typeof loadNeighbour;
  /** Draw now: the still is read from the canvas in the same task. */
  renderNow: () => void;
  groundHeight: (meshes: Neighbour['ground'], x: number, z: number) => number;
  log: (...a: unknown[]) => void;
}

interface Other {
  id: string;
  frame: SceneFrame;
  manifest: Manifest;
  box: Box;
  offset: [number, number, number];
  state: 'idle' | 'loading' | 'ready' | 'failed';
  scene: Neighbour | null;
  photo: 'none' | 'loading' | 'ready' | 'failed';
  /** Files that were asked for early. */
  warm: Set<string>;
}

export function createJoined(dep: JoinedDeps) {
  const own = boxOf(dep.manifest.size_m);
  const here = frameOf(dep.manifest);
  const others: Other[] = [];
  let known: Promise<void> | null = null;
  let pending = 0;
  let timer = 0;
  let leaving = false;
  let pointers = 0;
  let look: Look = dep.state().look ?? 'normal';
  window.addEventListener('pointerdown', () => pointers++, true);
  for (const ev of ['pointerup', 'pointercancel'] as const) window.addEventListener(ev, () => (pointers = Math.max(0, pointers - 1)), true);
  window.addEventListener('pageshow', (e) => e.persisted && (leaving = false));

  /** The manifests of the joined scenes. A failure leaves the scene out: the page behaves as without the join. */
  async function readManifests(): Promise<void> {
    const me = dep.manifest.origin;
    if (!me || me.east === undefined || me.north === undefined || !here) return;
    const ids = joinsOf(await dep.list(), dep.id);
    for (const id of ids) {
      try {
        const res = await fetch(`${dep.root}${id}/manifest.json?v=1`);
        if (!res.ok) continue;
        const manifest = (await res.json()) as Manifest;
        const frame = frameOf(manifest);
        if (!frame || manifest.schema !== 2 || !manifest.tiles || !manifest.files.overview) continue;
        const offset = offsetOf({ ...me, east: me.east, north: me.north }, { ...manifest.origin!, east: frame.east, north: frame.north });
        others.push({ id, frame, manifest, offset, box: boxOf(manifest.size_m, offset[0], offset[2]), state: 'idle', scene: null, photo: 'none', warm: new Set() });
      } catch (e) {
        dep.log('join manifest', id, e);
      }
    }
  }

  async function load(o: Other): Promise<void> {
    if (o.state !== 'idle') return;
    o.state = 'loading';
    pending++;
    try {
      const n = await dep.load(`${dep.root}${o.id}`, o.manifest, clipOutside(own));
      n.root.position.set(...o.offset);
      n.root.name = `join_${o.id}`;
      n.setLook(look);
      dep.renderer.localClippingEnabled = true;
      dep.scene.add(n.root);
      n.root.updateMatrixWorld(true);
      o.scene = n;
      o.state = 'ready';
      widen(o);
      dep.renderer.shadowMap.needsUpdate = true;
      dep.requestRender();
      dep.log('join ready', o.id, o.offset);
    } catch (e) {
      o.state = 'failed';
      dep.log('join failed', o.id, e);
    } finally {
      pending--;
    }
  }

  /** Brief 120: the ground photo of a loaded neighbour that the view comes near. A failure leaves the neighbour as it is. */
  async function loadPhoto(o: Other): Promise<void> {
    o.photo = 'loading';
    pending++;
    try {
      await o.scene!.loadPhoto!();
      o.photo = 'ready';
      dep.requestRender();
    } catch (e) {
      o.photo = 'failed';
      dep.log('join photo failed', o.id, e);
    } finally {
      pending--;
    }
  }

  /** The camera may reach the box of this neighbour, and its near and far planes hold it. */
  function widen(o: Other): void {
    const e = dep.extent;
    (e.extra ??= []).push(o.box);
    const [x0, z0, x1, z1] = o.box;
    const far = Math.hypot(Math.max(Math.abs(x0), Math.abs(x1)), Math.max(Math.abs(z0), Math.abs(z1))) + 60;
    e.radius = Math.max(e.radius, far);
    e.maxY = Math.max(e.maxY, o.offset[1] + o.scene!.maxY + 60);
    dep.cam.resize(dep.cam.width, dep.cam.height); // apply the new planes; the view does not change, so the link is not written
  }

  /** Read the files of the next page into the browser cache, with the same addresses. A failure or a browser without a cache costs nothing: the page reads them again. */
  function warm(o: Other): void {
    const v = dep.cam.view;
    if (o.state !== 'ready' || outsideBy(o.box, v.cx, v.cz) > WARM_M) return;
    if ((navigator as { connection?: { saveData?: boolean } }).connection?.saveData) return;
    for (const path of warmFiles(o.manifest, v.cx - o.offset[0], v.cz - o.offset[2])) {
      if (o.warm.has(path)) continue;
      o.warm.add(path);
      fetch(`${dep.root}${o.id}/${path}?v=${encodeURIComponent(o.manifest.built)}`, { priority: 'low' } as RequestInit).then((r) => r.arrayBuffer()).catch((e: unknown) => dep.log('warm', path, e));
    }
  }

  /** Load what the view comes near, then look for a change of the open scene. */
  function consider(): void {
    const view = dep.view();
    for (const o of others) if (o.state === 'idle' && boxesTouch(view, o.box, NEAR_M)) void load(o).then(() => warm(o));
    others.forEach(warm);
    clearTimeout(timer);
    timer = window.setTimeout(change, REST_MS);
  }

  function change(): void {
    if (leaving || !here) return;
    const v = dep.cam.view;
    const to = switchTo(own, others.filter((o) => o.state === 'ready'), v.cx, v.cz);
    if (!to) return;
    const zoom = keptZoom(here, to.frame, v.zoom);
    if (zoom === null) return; // a view wider than the other scene allows: it stays
    if (pointers > 0 || dep.cam.moving || dep.blocked()) {
      timer = window.setTimeout(change, REST_MS);
      return;
    }
    leaving = true;
    const at = { zoom, cx: v.cx - to.offset[0], cz: v.cz - to.offset[2] };
    const hash = `#${withKey(switchHash(dep.state(), to.id, at, !!dep.manifest.files.ortho, to.manifest.default_layers), readKey(location.hash))}`;
    const t0 = Date.now();
    try {
      dep.renderNow();
      const img = dep.renderer.domElement.toDataURL('image/jpeg', 0.92);
      sessionStorage.setItem(STILL_KEY, JSON.stringify({ hash, t0, name: to.manifest.name, img }));
    } catch (e) {
      dep.log('no still', e); // no storage or a full one: the change has no still
    }
    history.replaceState(null, '', hash); // no history entry for an automatic change
    location.reload();
  }

  return {
    /** After the first view: read the neighbours, then load what the view needs. Resolves when those loads end. */
    async start(): Promise<void> {
      pending++;
      try {
        await (known ??= readManifests());
      } finally {
        pending--;
      }
      const view = dep.view();
      await Promise.all(others.filter((o) => boxesTouch(view, o.box, NEAR_M)).map(load));
      if (others.length) consider();
    },
    /** A link whose camera looks outside the open scene: the neighbours load before the first frame, or the camera limits would move the view. */
    async reach(x: number, z: number): Promise<void> {
      if (outsideBy(own, x, z) === 0) return;
      await (known ??= readManifests());
      await Promise.all(others.filter((o) => outsideBy(o.box, x, z) === 0).map(load));
    },
    /** The camera moves: no change of the open scene until it rests (`changed` arms the wait again). */
    moved(): void {
      clearTimeout(timer);
    },
    /** The view or the state changed. */
    changed(): void {
      if (others.length) consider();
    },
    /** Height of the neighbour ground under a point outside the open scene, or undefined. */
    groundAt(x: number, z: number): number | undefined {
      if (outsideBy(own, x, z) === 0) return undefined;
      const o = others.find((n) => n.scene && outsideBy(n.box, x, z) === 0);
      if (!o) return undefined;
      const h = dep.groundHeight(o.scene!.ground, x, z);
      return Number.isFinite(h) ? h : undefined;
    },
    /** Before each frame: the margin under the open scene follows the zoom. */
    frame(): void {
      if (!others.some((o) => o.scene)) return;
      const clip = clipOutside(shrink(own, seamInset(dep.cam.metresPerPixel(), dep.cam.view.tilt)));
      for (const o of others) o.scene?.setClip(clip);
      if (!dep.photoOn()) return;
      const view = dep.view();
      for (const o of others) if (o.photo === 'none' && o.scene?.loadPhoto && boxesTouch(view, o.box, NEAR_M)) void loadPhoto(o);
    },
    setLook(k: Look): void {
      look = k;
      for (const o of others) o.scene?.setLook(k);
    },
    get idle(): boolean {
      return pending === 0;
    },
    /** Tests and measurements. */
    info: () => ({
      others: others.map((o) => ({ id: o.id, state: o.state, photo: o.photo, offset: o.offset, box: o.box, triangles: o.scene?.triangles ?? 0, bytes: o.scene?.bytes ?? 0 })),
      own,
    }),
    /** Show or hide the neighbours (measurements and pictures). */
    show(on: boolean): void {
      for (const o of others) if (o.scene) o.scene.root.visible = on;
      dep.requestRender();
    },
    /** Screen position (client px) of a scene point. Tests. */
    project(x: number, y: number, z: number): [number, number] {
      const p = new Vector3(x, y, z).project(dep.cam.camera);
      return [((p.x + 1) / 2) * dep.cam.width, ((1 - p.y) / 2) * dep.cam.height];
    },
  };
}
