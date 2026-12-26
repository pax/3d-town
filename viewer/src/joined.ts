// Brief 117: neighbour scenes that load as one place. All scenes share EPSG:3844, so a neighbour needs an offset only.
// Brief 136: a scene that holds the whole box of the open scene (nested) is only a place to go to: it is not loaded or drawn here.
// The pure functions are on top; `createJoined` draws the neighbours and changes the open scene (a reload behind a still picture).
import { Vector3, type Mesh, type Object3D, type Raycaster, type Scene, type WebGLRenderer } from 'three';
import type { Box, SceneExtent, TabletopCamera } from './camera';
import { ZOOM_MAX, decodeHash, encodeHash, readKey, withKey } from './hash';
import { placeName } from './places';
import { frameOf, type IndexEntry, type SceneFrame } from './related';
import type { Neighbour, loadNeighbour } from './town'; // types only: the unit tests load this file without a page
import { sceneSides, type BuildingsFile, type Look, type Manifest, type ViewState } from './types';

/** The view must come this near (metres) to the box of a neighbour before its overview loads. */
export const NEAR_M = 500;
/** The camera target must be this far (metres) outside the open scene before the neighbour becomes the open scene. */
export const HYSTERESIS_M = 150;
/** The camera target must come this near (metres) to a neighbour before the files of its page load early. */
export const WARM_M = 600;
/** The pill that points to a neighbour shows when the view comes this near (metres) to its box (brief 122). */
export const PILL_M = 1000;
/** A click on the pill glides to this far (metres) inside the neighbour. */
const GLIDE_INSIDE_M = 400;
/** The view must rest this long before a change of the open scene. */
const REST_MS = 2500;
/** A change that is due, and waits for a file or for the visitor, is looked at again after this time. */
const RETRY_MS = 200;
/** Nested scene (brief 136): the camera target can go this far (metres) past the edge of the open scene. */
const NEST_REACH_M = 400;
/** Nested scene: the rest before the change. Shorter, because the ground past the edge is empty. */
const NEST_REST_MS = 600;
/** Nested scene: this factor below the lowest zoom of the open scene is how far the visitor can zoom out. */
const NEST_ZOOM = 0.6;
const STILL_KEY = 'joined-still';
/** A still older than this is not the still of this load. */
const STILL_MAX_AGE_MS = 30_000;

const isVisible = (o: Object3D | null): boolean => !o || (o.visible && isVisible(o.parent));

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

/** True when the box `a` holds the whole box `b`. */
export function holds(a: Box, b: Box): boolean {
  return a[0] <= b[0] && a[1] <= b[1] && a[2] >= b[2] && a[3] >= b[3];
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

/** The point that a click on the pill glides to: the point of the neighbour nearest to (x, z), `GLIDE_INSIDE_M` inside it, and far enough outside the open scene for the change. */
export function glideTarget(open: Box, to: Box, x: number, z: number): [number, number] {
  const max = Math.min(to[2] - to[0], to[3] - to[1]) / 2;
  let p: [number, number] = [x, z];
  for (let m = GLIDE_INSIDE_M; ; m += 200) {
    const [x0, z0, x1, z1] = shrink(to, Math.min(m, max));
    p = [Math.min(Math.max(x, x0), x1), Math.min(Math.max(z, z0), z1)];
    if (outsideBy(open, p[0], p[1]) > HYSTERESIS_M || m >= max) return p;
  }
}

/** The direction on screen (x right, y down, any length) of the ground vector (dx, dz). */
export function screenDirection(dx: number, dz: number, bearing: number, tilt: number): [number, number] {
  const b = (bearing * Math.PI) / 180;
  return [dx * Math.cos(b) + dz * Math.sin(b), -(dx * Math.sin(b) - dz * Math.cos(b)) * Math.sin((tilt * Math.PI) / 180)];
}

/** Top left corner of a label of size w x h on the edge of the area, in the direction (dx, dy) from its middle. */
export function onEdge(area: { left: number; top: number; right: number; bottom: number }, w: number, h: number, dx: number, dy: number): [number, number] {
  const hx = Math.max(0, (area.right - area.left - w) / 2);
  const hy = Math.max(0, (area.bottom - area.top - h) / 2);
  const k = Math.min(dx ? hx / Math.abs(dx) : Infinity, dy ? hy / Math.abs(dy) : Infinity);
  const t = Number.isFinite(k) ? k : 0;
  return [(area.left + area.right - w) / 2 + dx * t, (area.top + area.bottom - h) / 2 + dy * t];
}

/**
 * The files that the page of a neighbour reads before its first picture and that the join has not read yet, for a target at (x, z) in the frame
 * of the neighbour. The tile under the target goes along only when the target is inside the scene: before that, another tile can become the first one.
 */
export function warmFiles(m: Manifest, x: number, z: number, overview = false): string[] {
  const tile = m.tiles?.list.find(({ bounds: [x0, z0, x1, z1] }) => x >= x0 && x < x1 && z >= z0 && z < z1);
  const far = overview ? [m.files.overview, m.files.overview_terrain, m.files.overview_cover] : [];
  return [m.files.buildings, m.files.routes, m.files.places, ...far, tile].flatMap((f) => (f ? [f.path] : []));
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
export function takeArrival(): { t0: number; name: string; open?: string } | null {
  try {
    const raw = sessionStorage.getItem(STILL_KEY);
    if (!raw) return null;
    sessionStorage.removeItem(STILL_KEY);
    const s = JSON.parse(raw) as { hash: string; t0: number; name: string; open?: string };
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

/** A loaded neighbour: what a layer of its own needs. */
export interface JoinedScene {
  id: string;
  manifest: Manifest;
  /** Where its zero lies in the open scene. */
  offset: [number, number, number];
  ground: Mesh[];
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
  /** The part of the window that no control, card or credit line covers (client px). */
  freeArea: () => { left: number; top: number; right: number; bottom: number };
  /** A tile of a neighbour has joined or left the scene. */
  tilesChanged: () => void;
  /** The overview of a neighbour has joined the scene (brief 152). */
  neighbourLoaded?: (n: JoinedScene) => void;
  /** The tile plan is out of date: a neighbour can load tiles now. */
  replan: () => void;
  /** The aerial switches of the open scene: the tiles of a neighbour follow them. */
  aerial: Parameters<typeof loadNeighbour>[3];
  /** Close the open card: it blocks the change, and the visitor asked to go. */
  clearSelection: () => void;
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
  /** The scene holds the whole open scene (brief 136). */
  outer: boolean;
  state: 'idle' | 'loading' | 'ready' | 'failed';
  scene: Neighbour | null;
  photo: 'none' | 'loading' | 'ready' | 'failed';
  /** Files that were asked for early. */
  warm: Set<string>;
  job: Promise<void> | null;
  /** Early file requests that are not done. */
  warming: number;
  pill: HTMLButtonElement | null;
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
  /** The lowest zoom of the open scene by itself. A nested scene lets the camera go below it, and that asks for the change. */
  let floor = 0;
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
        const box = boxOf(manifest.size_m, offset[0], offset[2]);
        if (holds(own, box)) continue; // a scene inside this one: the open scene shows all of it
        const outer = holds(box, own);
        others.push({ id, frame, manifest, offset, box, outer, state: outer ? 'ready' : 'idle', scene: null, photo: 'none', warm: new Set(), job: null, warming: 0, pill: null });
        if (outer) reachPast(frame);
      } catch (e) {
        dep.log('join manifest', id, e);
      }
    }
  }

  /** A nested scene: the camera may pass the edge and the lowest zoom of the open scene. */
  function reachPast(to: SceneFrame): void {
    const e = dep.extent;
    (e.extra ??= []).push(shrink(own, -NEST_REACH_M));
    e.radius = Math.max(e.radius, Math.hypot(Math.max(-own[0], own[2]) + NEST_REACH_M, Math.max(-own[1], own[3]) + NEST_REACH_M) + 60);
    floor = e.zoomMin ?? 0;
    if (floor && here) e.zoomMin = Math.max(floor * NEST_ZOOM, (to.zoomMin * here.frame) / to.frame);
    dep.cam.resize(dep.cam.width, dep.cam.height);
  }

  function load(o: Other): Promise<void> {
    if (o.outer) return Promise.resolve();
    return (o.job ??= loadNow(o));
  }

  async function loadNow(o: Other): Promise<void> {
    o.state = 'loading';
    pending++;
    try {
      const n = await dep.load(`${dep.root}${o.id}`, o.manifest, clipOutside(own), dep.aerial);
      n.root.position.set(...o.offset);
      n.root.name = `join_${o.id}`;
      n.setLook(look);
      dep.renderer.localClippingEnabled = true;
      dep.scene.add(n.root);
      n.root.updateMatrixWorld(true);
      o.scene = n;
      o.state = 'ready';
      widen(o);
      dep.neighbourLoaded?.({ id: o.id, manifest: o.manifest, offset: o.offset, ground: n.ground });
      pills();
      if (n.tiles) {
        n.tiles.onLoad = n.tiles.onUnload = dep.tilesChanged;
        n.tiles.onPhoto = dep.requestRender;
        dep.replan();
      }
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
      // brief 122: send it to the graphics card now. The tiles hide the pieces that show it, so the first draw could come in the middle of a pan.
      const tex = await o.scene!.loadPhoto!();
      // Behind the still of a change the upload would only hold the still longer: after it.
      const send = (): void => void (document.getElementById('join-still') ? setTimeout(send, 500) : dep.renderer.initTexture(tex));
      send();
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
    // a nested scene holds every point: its files load early only near the edge or the lowest zoom
    const near = o.outer ? outsideBy(shrink(own, WARM_M), v.cx, v.cz) > 0 || v.zoom < floor * 1.3 : outsideBy(o.box, v.cx, v.cz) <= WARM_M;
    if (o.state !== 'ready' || !near) return;
    if ((navigator as { connection?: { saveData?: boolean } }).connection?.saveData) return;
    for (const path of warmFiles(o.manifest, v.cx - o.offset[0], v.cz - o.offset[2], o.outer)) {
      if (o.warm.has(path)) continue;
      o.warm.add(path);
      o.warming++;
      fetch(`${dep.root}${o.id}/${path}?v=${encodeURIComponent(o.manifest.built)}`, { priority: 'low' } as RequestInit)
        .then((r) => r.arrayBuffer())
        .catch((e: unknown) => dep.log('warm', path, e))
        .finally(() => o.warming--);
    }
  }

  function makePill(o: Other): HTMLButtonElement {
    const b = document.createElement('button');
    b.type = 'button';
    b.className = 'join-pill';
    b.dataset.join = o.id;
    b.setAttribute('aria-label', `Mergi la ${placeName(o.id, o.manifest.name)}`);
    b.innerHTML = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 3 20 20l-8-4-8 4z" fill="currentColor"/></svg><span></span><i aria-hidden="true"></i>';
    b.querySelector('span')!.textContent = placeName(o.id, o.manifest.name);
    b.addEventListener('click', () => void go(o));
    document.body.append(b);
    return b;
  }

  /** Brief 122: one pill for each neighbour near the view that is not under the view centre, at the screen edge in its direction. */
  function pills(): void {
    const view = dep.view();
    const v = dep.cam.view;
    const away = outsideBy(own, v.cx, v.cz) > 0;
    let area: ReturnType<JoinedDeps['freeArea']> | null = null;
    for (const o of others) {
      const show = !o.outer && o.state !== 'failed' && boxesTouch(view, o.box, PILL_M) && !(away && outsideBy(o.box, v.cx, v.cz) === 0);
      if (!show) {
        if (o.pill) o.pill.hidden = true;
        continue;
      }
      const b = (o.pill ??= makePill(o));
      b.hidden = false;
      const { state } = o;
      if (b.dataset.state !== state) {
        b.dataset.state = state;
        b.setAttribute('aria-busy', String(state === 'loading'));
      }
      const [tx, tz] = glideTarget(own, o.box, v.cx, v.cz);
      const [dx, dy] = screenDirection(tx - v.cx, tz - v.cz, v.bearing, v.tilt);
      (b.firstElementChild as SVGElement).style.rotate = `${Math.round((Math.atan2(dx, -dy) * 180) / Math.PI)}deg`;
      if (!area) {
        const free = dep.freeArea();
        area = { left: free.left + 8, top: free.top + 4, right: free.right, bottom: free.bottom - 8 };
      }
      const [left, top] = onEdge(area, b.offsetWidth, b.offsetHeight, dx, dy);
      b.style.translate = `${Math.round(left)}px ${Math.round(top)}px`;
    }
  }

  /** A click on a pill: load the neighbour, then glide into it. The normal change follows. A move of the visitor during the load cancels the glide. */
  async function go(o: Other): Promise<void> {
    dep.clearSelection();
    const from = { ...dep.cam.view };
    const job = load(o);
    pills();
    await job;
    const v = dep.cam.view;
    if (o.state !== 'ready' || v.cx !== from.cx || v.cz !== from.cz) return pills();
    const [cx, cz] = glideTarget(own, o.box, v.cx, v.cz);
    // the other scene may not show a view this wide: zoom in until it can, or no change would follow
    const zoom = here ? Math.max(v.zoom, (o.frame.zoomMin * here.frame) / o.frame.frame) : v.zoom;
    if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) dep.cam.set({ cx, cz, zoom });
    else dep.cam.animateTo({ cx, cz, zoom }, 800);
  }

  /** Load what the view comes near, then look for a change of the open scene. */
  function consider(): void {
    const view = dep.view();
    for (const o of others) if (o.state === 'idle' && boxesTouch(view, o.box, NEAR_M)) void load(o).then(() => warm(o));
    others.forEach(warm);
    pills();
    clearTimeout(timer);
    timer = window.setTimeout(change, due()?.outer ? NEST_REST_MS : REST_MS);
    sayWait();
  }

  /** Past the edge of a nested scene there is only empty ground: say that the wide scene is on its way, unless an open card holds the change. */
  function sayWait(): void {
    if (others.some((o) => o.outer)) document.documentElement.classList.toggle('joining', !!due()?.outer && !dep.blocked());
  }

  /** The neighbour that must become the open scene for this view, when both can show the same ground width. */
  function due(): Other | null {
    const v = dep.cam.view;
    const ready = others.filter((o) => o.state === 'ready').sort((a, b) => Number(a.outer) - Number(b.outer));
    // past the edge, or (nested scene) a zoom out past the box
    const to = switchTo(own, ready, v.cx, v.cz) ?? (v.zoom < floor * 0.97 ? ready.find((o) => o.outer) : undefined);
    return to && here && keptZoom(here, to.frame, v.zoom) !== null ? to : null;
  }

  /** The view has rested: change the open scene, when the next page finds its files in the cache. */
  function change(): void {
    const to = due();
    if (leaving || !to) return;
    const tiles = to.scene?.tiles;
    if (pointers > 0 || dep.cam.moving || dep.blocked() || to.warming > 0 || (tiles && !tiles.idle)) {
      timer = window.setTimeout(change, RETRY_MS);
      sayWait();
      return;
    }
    changeTo(to);
  }

  /** Make `to` the open scene: a reload behind a still picture of this view. `ref`: a building of `to` to select; `open`: a button to press there. */
  function changeTo(to: Other, ref: string | null = null, open?: string): void {
    if (leaving || !here) return;
    leaving = true;
    clearTimeout(timer);
    const v = dep.cam.view;
    // the other scene may not show a view this wide (only a visit asks for it then)
    const zoom = keptZoom(here, to.frame, v.zoom) ?? to.frame.zoomMin;
    const at = { zoom, cx: v.cx - to.offset[0], cz: v.cz - to.offset[2] };
    const next = switchHash(dep.state(), to.id, at, !!dep.manifest.files.ortho, to.manifest.default_layers);
    const hash = `#${withKey(ref ? `${next}&s=${ref}` : next, readKey(location.hash))}`;
    const t0 = Date.now();
    try {
      dep.renderNow();
      const img = dep.renderer.domElement.toDataURL('image/jpeg', 0.92);
      sessionStorage.setItem(STILL_KEY, JSON.stringify({ hash, t0, name: placeName(to.id, to.manifest.name), img, open }));
    } catch (e) {
      dep.log('no still', e); // no storage or a full one: the change has no still
    }
    history.replaceState(null, '', hash); // no history entry for an automatic change
    location.reload();
  }

  // Search, the layers and the trail list belong to the open scene: over a neighbour they change the scene first.
  const needScene = (ev: Event, button: string): void => {
    const v = dep.cam.view;
    const to = switchTo(own, others.filter((o) => o.state === 'ready'), v.cx, v.cz);
    if (!to) return;
    ev.preventDefault();
    ev.stopImmediatePropagation();
    changeTo(to, null, button);
  };
  window.addEventListener('click', (e) => {
    const b = (e.target as Element | null)?.closest?.('#btn-search, #btn-layers, #btn-trails, #search.bar input');
    if (b) needScene(e, b.id === 'search-input' ? 'btn-search' : b.id); // brief 153: the field of the bar is as the button
  }, true);
  window.addEventListener('keydown', (e) => {
    if (e.key === '/' && !e.metaKey && !e.ctrlKey && !e.altKey && !(e.target as Element | null)?.closest?.('input')) needScene(e, 'btn-search');
  }, true);

  /** The tile loaders of the loaded neighbours. */
  const loaders = () => others.flatMap((o) => (o.scene?.tiles ? [{ o, tiles: o.scene.tiles }] : []));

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
      if (!others.length) return;
      pills();
      if (!others.some((o) => o.scene)) return;
      const clip = clipOutside(shrink(own, seamInset(dep.cam.metresPerPixel(), dep.cam.view.tilt)));
      for (const o of others) {
        o.scene?.setClip(clip);
        o.scene?.tiles?.setPhotos(dep.photoOn());
      }
      if (!dep.photoOn()) return;
      const view = dep.view();
      for (const o of others) if (o.photo === 'none' && o.scene?.loadPhoto && boxesTouch(view, o.box, NEAR_M)) void loadPhoto(o);
    },
    /** The tiles of each loaded neighbour, with their bounds in the frame of the open scene. A tile under the open scene is left out. */
    sceneTiles() {
      return loaders().map(({ o, tiles }) => {
        const boxes = tiles.boxes.map((t) => ({ id: t.id, bounds: [t.bounds[0] + o.offset[0], t.bounds[1] + o.offset[2], t.bounds[2] + o.offset[0], t.bounds[3] + o.offset[2]] as const }));
        return {
          loader: tiles,
          tiles: boxes.filter(({ bounds: b }) => b[0] < own[0] || b[1] < own[1] || b[2] > own[2] || b[3] > own[3]),
          ready: [...tiles.state].flatMap(([id, st]) => (st === 'ready' ? [id] : [])),
        };
      });
    },
    /** The building of a neighbour under a ray, nearer than `within`: its scene and feature id. */
    hit(ray: Raycaster, within: number): { id: string; fid: number } | null {
      let best: { id: string; fid: number } | null = null;
      for (const o of others) {
        if (!o.scene?.root.visible) continue;
        for (const h of ray.intersectObject(o.scene.root, true)) {
          const g = (h.object as Mesh).geometry;
          const feature = g && (g.getAttribute('_feature_id') ?? g.getAttribute('_FEATURE_ID'));
          if (h.distance >= within) break;
          // the raycaster sees hidden pieces and the part that the open scene covers
          if (!feature || h.faceIndex == null || !isVisible(h.object) || outsideBy(own, h.point.x, h.point.z) === 0) continue;
          best = { id: o.id, fid: Math.round(feature.getX(g.index ? g.index.getX(h.faceIndex * 3) : h.faceIndex * 3)) };
          within = h.distance;
          break;
        }
      }
      return best;
    },
    /** The visitor clicked a building of a neighbour: change now, and select it there. `ref` turns its feature id into the reference of a link. */
    async visit(hit: { id: string; fid: number }, ref: (file: BuildingsFile, fid: number) => string | null): Promise<void> {
      const o = others.find((x) => x.id === hit.id);
      if (!o) return;
      let name: string | null = null;
      try {
        const res = await fetch(`${dep.root}${o.id}/${o.manifest.files.buildings.path}?v=${encodeURIComponent(o.manifest.built)}`);
        name = ref((await res.json()) as BuildingsFile, hit.fid);
      } catch (e) {
        dep.log('visit', e);
      }
      changeTo(o, name);
    },
    setLook(k: Look): void {
      look = k;
      for (const o of others) o.scene?.setLook(k);
    },
    get idle(): boolean {
      return pending === 0 && loaders().every(({ tiles }) => tiles.idle && !tiles.photosPending);
    },
    /** Tests and measurements. */
    info: () => ({
      others: others.map((o) => ({
        id: o.id, state: o.state, photo: o.photo, offset: o.offset, box: o.box, triangles: o.scene?.triangles ?? 0, bytes: o.scene?.bytes ?? 0,
        tiles: o.scene?.tiles ? { ready: [...o.scene.tiles.state].filter(([, s]) => s === 'ready').map(([id]) => id), idle: o.scene.tiles.idle, photos: o.scene.tiles.photoList().length } : null,
      })),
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
