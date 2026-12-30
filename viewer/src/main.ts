import { TOWNS } from 'virtual:atlas';
import {
  AmbientLight,
  Color,
  DirectionalLight,
  Group,
  HemisphereLight,
  Mesh,
  PCFShadowMap,
  Intersection,
  Raycaster,
  Scene,
  Vector2,
  Vector3,
  WebGLRenderer,
} from 'three';
import { TabletopCamera, type SceneExtent } from './camera';
import { PHOTO_START, keepPrefs, openingState, readPrefs } from './prefs';
import { ORTHO_SAT_DEFAULT, TILT_MIN, decodeHash, encodeHash, readKey, withKey, wrapDeg } from './hash';
import type { FriendsLayer } from './friends';
import { buildOsmIndex, linkReference, pickSelection, resolveLink } from './features';
import { KINDS, METHODS, PART_KIND, creditItems, formatHeight, groupCard, isEstimate, methodInfo, releaseNotice, shortName, sourceRows } from './labels';
import { createInfoCard } from './info';
import { createLayers, type LayerDef } from './layers';
import { createPhotos } from './photos';
import { loadSite } from './site';
import { createSearch } from './search';
import { createStreets } from './streets';
import { createTrailList } from './trail-list';
import { FIRST_VIEW_BYTES, FIRST_VIEW_IDLE_MS, LOAD_MPP, firstViewBudget, planScenes, planTiles } from './lod';
import { fxWindows } from './fx';
import { forestStats } from './forest-scatter';
import { SOURCE_COLOUR, TownMissing, buildHighlight, isShown, colourSource, fidOfHit, groundHeightAt, groundNear, loadTown, setAerial, setLook, setOverlay, loadOrtho, overviewHasCover, setOrthoLook, setRoadDetail, setWinterLook, heightOn, loadNeighbour, HILL_STRENGTH, LOOK, ORTHO_ROOF_TRIAL, terrainMeshes, type ColourSource, type Town } from './town';
import { Trails, TracksLayer, loadTrails, loadTracks } from './trails';
import { LAYERS, PROFILE_BOX, TRACK_KINDS, trackKindsIn, ROUTE_KINDS, profileIndexAt, profilePoint, profileSvg, routeProfile, type Profile, type Route, TERRAIN_NOTE, ROUTE_KEY, legendMarks, pisteLegend, markSvg, markSymbol, markText, osmUrl, sourceUrl, routeRows, stepRoute, type LineKind } from './routes';
import { sceneSides } from './types';
import { joinsOf, boxOf, createJoined, removeStill, takeArrival, type JoinedScene } from './joined';
import { loadProjects } from './projects';
import { relatedOf, frameOf, jumpView, jumpHash, type IndexEntry, type SceneFrame, type JumpView } from './related';
import type { AerialOff, Look, NamedView, Overlay, SourceCredit, ViewState } from './types';
import { buildPlaces, sceneHash, sceneLinks } from './atlas';
import { WIDE, shortName as shortPlaceName, placeName } from './places';
import './style.css';

/** Brief 117: how long (ms, from the change) the still waits for the complete picture. After it, the map without the photo and the outer tiles is enough. */
const ARRIVAL_WAIT_MS = 1500;
const ORTHO_FADE_MS = 700; // the ground photo comes in over this time

const DEBUG = new URLSearchParams(location.search).has('debug');
const log = (...a: unknown[]): void => {
  if (DEBUG) console.debug('[town]', ...a);
};
const $ = <T extends HTMLElement>(id: string): T => {
  const el = document.getElementById(id);
  if (!el) throw new Error(`#${id} lipsește`);
  return el as T;
};

function showMessage(title: string, text: string): void {
  $('loading').hidden = true;
  removeStill(0);
  $('message-title').textContent = title;
  $('message-text').textContent = text;
  $('message').hidden = false;
}

/** Named views (v2.24): the place picker lists them under "Vederi", above the towns. Idempotent: the menu and the camera are ready in either order. */
let namedViews: { views: NamedView[]; go: (v: NamedView) => void } | null = null;
function renderViews(): void {
  renderViewLinks();
  const menu = document.getElementById('town-menu');
  if (!menu || !namedViews) return;
  menu.querySelector('#town-views')?.remove();
  if (!namedViews.views.length) return;
  const { views, go } = namedViews;
  const li = document.createElement('section');
  li.id = 'town-views';
  const h = document.createElement('div');
  h.className = 'menu-head';
  h.textContent = 'Vederi';
  li.append(h);
  for (const v of views) {
    const b = document.createElement('button');
    b.type = 'button';
    b.textContent = v.name;
    b.dataset.view = v.id;
    b.addEventListener('click', () => {
      menu.hidden = true;
      document.getElementById('town-btn')?.setAttribute('aria-expanded', 'false');
      go(v);
    });
    li.append(b);
  }
  menu.insertBefore(li, menu.querySelector('#town-related, #town-head, #town-list'));
}

/** v2.70: the views with `link` stand first in the row under the title. Idempotent, like `renderViews`. */
function renderViewLinks(): void {
  document.querySelectorAll('#scene-links [data-view]').forEach((a) => a.remove());
  const views = namedViews?.views.filter((v) => v.link) ?? [];
  if (!views.length || !document.documentElement.dataset.ui) return;
  let nav = document.getElementById('scene-links');
  if (!nav) {
    nav = document.createElement('nav');
    nav.id = 'scene-links';
    document.getElementById('title')!.append(nav);
  }
  nav.setAttribute('aria-label', 'Vederi și alte scene');
  nav.prepend(...views.map((v) => {
    const a = document.createElement('a');
    const hash = new URLSearchParams(location.hash.slice(1));
    a.href = `#t=${hash.get('t') ?? ''}&b=${v.bearing}&p=${v.tilt}&z=${v.zoom}&c=${v.cx},${v.cz}`;
    a.textContent = v.name;
    a.dataset.view = v.id;
    a.addEventListener('click', (e) => {
      if (e.metaKey || e.ctrlKey || e.shiftKey || e.button) return;
      e.preventDefault();
      namedViews?.go(v);
    });
    return a;
  }));
}

/** Related scenes (brief 104): the place picker lists them under "În apropiere", between "Vederi" and the towns. `here` is set when the scene is loaded. */
let relatedState: { list: IndexEntry[]; root: string; id: () => string; here: (() => { frame: SceneFrame; view: JumpView } | null) | null } | null = null;
function renderRelated(): void {
  const menu = document.getElementById('town-menu');
  if (!menu || !relatedState) return;
  menu.querySelector('#town-related')?.remove();
  const { list, root, id } = relatedState;
  const rel = relatedOf(list, id());
  if (!rel.length) return;
  const li = document.createElement('section');
  li.id = 'town-related';
  const h = document.createElement('div');
  h.className = 'menu-head';
  h.textContent = 'În apropiere';
  li.append(h);
  for (const t of rel) {
    const b = document.createElement('button');
    b.type = 'button';
    b.textContent = t.id === WIDE ? shortPlaceName(t.id, t.name) : t.name;
    b.dataset.related = t.id;
    b.addEventListener('click', () => void jumpTo(root, t.id));
    li.append(b);
  }
  menu.insertBefore(li, menu.querySelector('#town-head, #town-list'));
}

/** Open another scene on the same ground point. This scene converts: it fetches the manifest of the other scene on the click. Any failure opens the home view. */
async function jumpTo(root: string, id: string): Promise<void> {
  let hash = jumpHash(id, null);
  try {
    const here = relatedState?.here?.();
    const res = await fetch(`${root}${id}/manifest.json`);
    const to = res.ok ? frameOf(await res.json()) : null;
    const v = here && to ? jumpView(here.frame, to, here.view) : null;
    if (v) hash = jumpHash(id, v);
  } catch {
    // broken or missing manifest: the home view
  }
  history.replaceState(null, '', `#${withKey(hash, readKey(location.hash))}`);
  location.reload();
}

/** Fill a card of the place picker. The picture loads when the picker is open and the card is near (`loading=lazy`: a hidden picker loads nothing). */
function placeCard(el: HTMLElement, name: string, thumb: string): void {
  const pic = document.createElement('span');
  pic.className = 'pic';
  const img = document.createElement('img');
  img.alt = '';
  img.loading = 'lazy';
  img.decoding = 'async';
  img.addEventListener('error', () => img.remove());
  img.src = thumb;
  const cut = document.createElement('span'); // trial
  cut.className = 'cut';
  cut.append(img);
  pic.append(cut);
  const text = document.createElement('span');
  text.textContent = name;
  el.append(pic, text);
}

/** The special projects, at the end of the picker. They are links: their page is not a part of the viewer. */
async function addProjects(menu: HTMLElement, townsRoot: string): Promise<void> {
  const { root, list } = await loadProjects(townsRoot);
  if (!list.length) return;
  const box = document.createElement('section');
  box.id = 'town-projects';
  const h = document.createElement('div');
  h.className = 'menu-head';
  h.textContent = 'Proiecte speciale';
  const ul = document.createElement('ul');
  ul.className = 'place-grid';
  for (const p of list) {
    const a = document.createElement('a');
    a.href = `${root}#${p.id}`;
    a.dataset.project = p.id;
    placeCard(a, p.name, root + p.thumb);
    const li = document.createElement('li');
    li.append(a);
    ul.append(li);
  }
  box.append(h, ul);
  menu.append(box);
}

/** Place picker on the town name: a window with a grid of pictures. `towns/index.json` is a list of `{id, name}`. A town change reloads the page at that town's home view. */
async function setupTownMenu(root: string, currentId: () => string): Promise<void> {
  let list: IndexEntry[];
  try {
    const res = await fetch(`${root}index.json`);
    if (!res.ok) return;
    const raw: unknown = await res.json();
    if (!Array.isArray(raw)) return;
    // A draft entry (`"draft": true`) shows only when its own scene is open: it is not yet approved for the menu.
    list = raw.filter((t): t is IndexEntry => typeof t?.id === 'string' && /^[A-Za-z0-9_-]+$/.test(t.id) && typeof t?.name === 'string' && (t.draft !== true || t.id === currentId()));
  } catch {
    return; // no menu: the viewer works with the one town in the link
  }
  if (list.length < 2) return;
  const btn = $<HTMLButtonElement>('town-btn');
  const menu = $('town-menu');
  btn.classList.add('has-menu');
  $('town-caret').hidden = false;
  const close = (): void => {
    menu.hidden = true;
    btn.setAttribute('aria-expanded', 'false');
  };
  $('town-all').addEventListener('click', () => {
    close();
    location.hash = ''; // a new history entry: back returns to the town
  });
  const grid = $('town-list');
  const head = document.createElement('div');
  head.id = 'town-head';
  head.textContent = 'Orașe și zone';
  grid.before(head);
  for (const t of list) {
    const li = document.createElement('li');
    const b = document.createElement('button');
    b.type = 'button';
    placeCard(b, t.name, `${root}${t.id}/thumb.webp`);
    b.dataset.town = t.id;
    b.addEventListener('click', () => {
      close();
      if (t.id === currentId()) return;
      history.replaceState(null, '', `#${withKey(`t=${t.id}`, readKey(location.hash))}`); // only the town: the new town starts at its home_camera
      location.reload();
    });
    li.append(b);
    grid.append(li);
  }
  relatedState = { list, root, id: currentId, here: relatedState?.here ?? null };
  renderRelated();
  renderViews();
  void addProjects(menu, root);
  if (document.documentElement.dataset.ui) { // trial: the picker is the same atlas as the start page
    const box = document.createElement('div');
    box.className = 'places';
    menu.append(box);
    btn.addEventListener('click', () => void (box.childElementCount || buildPlaces(box, root, list, currentId(), (id, near) => {
      close();
      go(id, near);
    })));
    const nav = document.getElementById('scene-links') ?? document.createElement('nav'); // the views can be there already
    nav.id = 'scene-links';
    if (!nav.childElementCount) nav.setAttribute('aria-label', 'Alte scene');
    const related = new Set([...relatedOf(list, currentId()).map((t) => t.id), ...joinsOf(list, currentId())]);
    let split = false;
    for (const l of sceneLinks(root, list, currentId())) {
      if (l.near && !split) { split = true; const s = document.createElement('span'); s.textContent = 'în apropiere'; nav.append(s); }
      const a = document.createElement('a');
      a.href = l.href;
      a.textContent = l.name;
      a.dataset.scene = l.key;
      if (!l.key.startsWith('m:')) a.addEventListener('click', (e) => {
        if (e.metaKey || e.ctrlKey || e.shiftKey || e.button) return;
        if (l.key === currentId()) return; // the link of the wide scene to itself: the hash moves the view
        e.preventDefault();
        go(l.key, related.has(l.key) && l.key !== WIDE);
      });
      nav.append(a);
    }
    if (nav.childElementCount) $('title').append(nav);
  }
  /** Open another scene: `near` keeps the ground point, else the view of its card. */
  function go(id: string, near: boolean): void {
    if (id === currentId()) return;
    if (near) return void jumpTo(root, id);
    history.replaceState(null, '', `#${withKey(sceneHash(id), readKey(location.hash))}`);
    location.reload();
  }
  const leave = (): void => {
    close();
    btn.focus();
  };
  btn.addEventListener('click', () => {
    for (const b of grid.querySelectorAll('button')) {
      if (b.dataset.town === currentId()) b.setAttribute('aria-current', 'true');
      else b.removeAttribute('aria-current');
    }
    menu.hidden = false;
    menu.scrollTop = 0;
    btn.setAttribute('aria-expanded', 'true');
    $('town-close').focus({ preventScroll: true });
  });
  $('town-close').addEventListener('click', leave);
  $('town-shade').addEventListener('click', leave);
  document.addEventListener('keydown', (e) => {
    if (menu.hidden) return;
    e.stopPropagation(); // the map does not move behind the window
    if (e.key === 'Escape') leave();
    if (e.key !== 'Tab') return;
    const all = [...menu.querySelectorAll<HTMLElement>('button, a')]; // Tab stays in the window
    const end = e.shiftKey ? all[0] : all[all.length - 1];
    if (document.activeElement !== end) return;
    e.preventDefault();
    (e.shiftKey ? all[all.length - 1] : all[0])!.focus();
  }, true);
}

async function start(): Promise<void> {
  const t0 = performance.now();
  const canvas = $<HTMLCanvasElement>('view');

  // ---- renderer ----
  let renderer: WebGLRenderer;
  try {
    renderer = new WebGLRenderer({ canvas, antialias: true, powerPreference: 'high-performance' });
  } catch (e) {
    log('webgl failed', e);
    showMessage('Nu putem afișa harta 3D', 'Browserul nu pornește WebGL. Încearcă alt browser sau activează accelerarea grafică.');
    return;
  }
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = PCFShadowMap;
  renderer.shadowMap.autoUpdate = false; // the scene is static: render the shadow map once

  // ---- town ----
  const initial = decodeHash(location.hash);
  const arrival = takeArrival(); // brief 117: this page is an automatic change of the open scene; a still covers the map
  const base = import.meta.env.BASE_URL.replace(/\/?$/, '/');
  const root = base + 'towns/';
  const site = loadSite(`${base}site.json`);      // contract v2.72: beside the manifest; only the layers wait for it
  let townId = initial.town ?? '';
  $('town-name').textContent = arrival?.name ?? townId;
  const menuReady = setupTownMenu(root, () => townId);
  let town: Town;
  let notice = '';
  try {
    town = await loadTown(`${root}${townId}`, '1');
  } catch (e) {
    log('load failed', townId, e);
    showMessage('Nu am putut încărca harta', e instanceof TownMissing ? e.message : `Orașul „${townId}” nu se încarcă. ${(e as Error).message}`);
    return;
  }
  let loadMs = performance.now() - t0;
  const m = town.manifest;
  Object.assign(initial, openingState(location.hash, m.default_layers, !!m.files.ortho, readPrefs()));      // the layers that the scene opens with, for a link that names none (contract v2.48)
  // An area scene (contract v2.31): the routes and the places. A failure here leaves the scene without lines; it does not stop the map.
  let trails: Trails | null = null;
  if (m.kind === 'area' && m.files.routes) {
    try {
      const tr = await loadTrails(`${root}${townId}`, { routes: m.files.routes, ...(m.files.places ? { places: m.files.places } : {}) }, `?v=${encodeURIComponent(m.built)}`);
      trails = new Trails(tr.data, tr.places, $('labels'));
      loadMs = performance.now() - t0;
    } catch (e) {
      console.error('routes:', e);
      notice = 'Traseele nu s-au putut încărca.';
    }
  }
  // The owner's own tracks (private release only): a heat layer, off until the owner turns it on. A failure leaves the scene without it.
  let tracks: TracksLayer | null = null;
  if (trails && m.files.tracks) {
    try {
      tracks = new TracksLayer(await loadTracks(`${root}${townId}`, m.files.tracks));
    } catch (e) {
      console.error('tracks:', e);
      notice = notice ?? 'Urmele nu s-au putut încărca.';
    }
  }
  document.title = `${placeName(townId, m.name)} 3D`;
  $('town-name').textContent = placeName(townId, m.name);

  // ---- scene ----
  const scene = new Scene();
  scene.background = new Color('#dfe6ea');
  scene.add(town.root);
  if (trails) scene.add(trails.group);
  if (tracks) scene.add(tracks.group);
  scene.add(new HemisphereLight(0xeaf2ff, 0x8a8f7a, 0.95));
  scene.add(new AmbientLight(0xffffff, 0.35));

  const R = town.sphere.radius;
  const c = town.sphere.center;
  const sun = new DirectionalLight(0xfff3dd, 3.0);
  const sunDir = new Vector3(-0.55, 0.85, 0.5).normalize();
  sun.position.copy(c).add(sunDir.clone().multiplyScalar(R * 2));
  sun.target.position.copy(c);
  sun.castShadow = true;
  const mapSize = Math.min(4096, renderer.capabilities.maxTextureSize);
  sun.shadow.mapSize.set(mapSize, mapSize);
  const sc = sun.shadow.camera;
  sc.left = -R * 1.05;
  sc.right = R * 1.05;
  sc.top = R * 1.05;
  sc.bottom = -R * 1.05;
  sc.near = 1;
  sc.far = R * 4.5;
  sun.shadow.bias = -0.0004;
  sun.shadow.normalBias = 0.35;
  sun.shadow.radius = 2.5;
  scene.add(sun, sun.target);

  // A tiled scene is too wide for one shadow map (a 2.5 km box on 4096 texels gives 0.6 m texels). The shadow box
  // follows the view: it covers what the screen shows, and is fitted again when the view has moved or changed zoom.
  const shadowFit = { cx: 0, cz: 0, half: 0 };
  function fitShadow(cx: number, cz: number, half: number): void {
    const ty = (area ? groundHeightAt(town, cx, cz, extent.targetY) : extent.targetY) ?? (town.bounds.min.y + town.bounds.max.y) / 2;
    const reach = half * 1.2 + 500; // the box also holds the relief and the tall buildings along the light
    const dist = half * 1.5 + 400;
    sun.target.position.set(cx, ty, cz);
    sun.position.set(cx, ty, cz).addScaledVector(sunDir, dist);
    sc.left = -half;
    sc.right = half;
    sc.top = half;
    sc.bottom = -half;
    sc.near = Math.max(1, dist - reach);
    sc.far = dist + reach;
    sc.updateProjectionMatrix();
    sun.target.updateMatrixWorld();
    Object.assign(shadowFit, { cx, cz, half });
    renderer.shadowMap.needsUpdate = true;
  }

  const osmIndex = buildOsmIndex(town.buildings);
  const groups = town.groups;
  // A link with a selection and no camera: centre the view on the building before any tile is requested.
  const linkHasCamera = initial.cx !== undefined;
  if (!linkHasCamera) {
    const linked = resolveLink(osmIndex, town.buildings, groups, initial);
    const at = linked === null ? undefined : town.buildings.get(linked.fid)?.centroid;
    if (at) {
      initial.cx = at[0];
      initial.cz = at[1];
    }
  }

  // The zoom 1 framing is the scene (schema 1) or one tile (schema 2). A tiled scene zooms out to show all of it.
  const [sceneW, sceneD] = sceneSides(m.size_m);
  const frame = m.tiles?.tile_m ?? Math.max(sceneW, sceneD);
  // An area scene zooms out further: at 0.7 the whole 7 km square filled 36 % of the screen width (measured), at 1.2 it fills about 60 %.
  const area = m.kind === 'area';
  const [homeX, homeZ] = m.home_camera.target ?? [0, 0]; // contract v2.31: the home view looks at this ground point
  const extent: SceneExtent = {
    panHalf: (sceneW + m.buffer_m) / 2,
    panHalfZ: (sceneD + m.buffer_m) / 2,
    sizeM: frame,
    // The whole scene fits at the lowest zoom: its depth on the short screen side, or its width on the long one (a landscape screen of 1.6 : 1). A square gives the old value.
    ...(m.tiles ? { zoomMin: ((area ? 1.2 : 0.7) * frame) / Math.max(sceneD, sceneW / 1.6), targetY: groundNear(town, initial.cx ?? homeX, initial.cz ?? homeZ, 300) } : {}),
    // An area scene has 1,000 m of relief: the orbit target follows the terrain under the view centre, also after a pan.
    ...(area ? { groundAt: (x: number, z: number) => groundHeightAt(town, x, z, joined?.groundAt(x, z) ?? extent.targetY) } : {}),
    minY: town.bounds.min.y,
    maxY: town.bounds.max.y + 60, // allow for tall buildings above the terrain
    radius: R + 60,
  };
  let joined: ReturnType<typeof createJoined> | null = null;      // the extent asks it, before it exists
  const cam = new TabletopCamera(extent);
  const hereFrame = frameOf(m); // brief 104: where a jump to a related scene starts
  const here = (): { frame: SceneFrame; view: JumpView } | null => (hereFrame ? { frame: hereFrame, view: cam.view } : null);
  if (relatedState) relatedState.here = here;
  else relatedState = { list: [], root, id: () => townId, here };

  // ---- state ----
  const infoCard = createInfoCard($('card'), `${root}${townId}`, town.manifest, () => ({ fid: state.selected, group: state.group ?? null }), town.buildings, groups, (fids) => layersCtl.addressFor(fids)); // brief 80, 92
  const layersCtl = createLayers({ // brief 81
    scene,
    camera: () => cam.camera,
    canvas,
    manifest: town.manifest,
    base: `${root}${townId}`,
    centre: () => ({ x: cam.view.cx, z: cam.view.cz }),
    requestRender: () => requestRender(),
    site,
    town: townId,
    root: base,
    onExtra: (added) => {
      addExtraCredits(added);
      showLayerUi();
    },
    onChange: (on) => {
      state.layers = [...on, ...(photosCtl.on() ? ['photos'] : [])];
      scheduleHash();
    },
    onLoaded: () => {
      if (state.selected !== null) {
        infoCard.show();      // brief 92: the address line can come from a layer feature
        layersCtl.showJoined($('card'), selectionFids() ?? []);
      }
    },
  });
  const photosCtl = createPhotos({ // brief P02, contract v2.34
    scene,
    camera: () => cam.camera,
    canvas,
    manifest: town.manifest,
    base: `${root}${townId}`,
    groundAt: (x, z, fallback) => groundHeightAt(town, x, z, fallback),
    requestRender: () => requestRender(),
    site,
    onChange: ({ on, photo }) => {
      state.layers = [...layersCtl.on(), ...(on ? ['photos'] : [])];
      state.photo = photo;
      scheduleHash();
    },
    focus: (x, y, z, zoom, animate) => focusPoint(x, y, z, zoom, animate),
    look: (bearing, cx, cz) => cam.animateTo({ bearing, tilt: TILT_MIN, cx, cz, zoom: Math.max(cam.view.zoom, 3) }, 700),
    selectBuilding: (fid) => {
      const sel = pickSelection(town.buildings, groups, null, fid);
      select(sel?.fid ?? fid, true, sel?.group ?? null);
    },
    onLoaded: () => {
      if (state.selected !== null) photosCtl.showOnCard($('card'), selectionFids() ?? []);
    },
  });
  // ---- street names (brief 143, contract v2.63) ----
  const streetHost = $('street-names');
  /** Screen boxes of the title, the controls and the open windows. Read again when one of them changes, not in each frame. */
  let uiBoxes: { x: number; y: number; w: number; h: number; angle: number }[] | null = null;
  const UI = '#town-btn, #scene-links, #controls, #look-names, #card, #route-card, #pincard, #photocard, #layers, #display, #search, #trail-list, #legend, #credit-line, #toast, #photo-demo, .join-pill';
  const readUi = (): NonNullable<typeof uiBoxes> => [...document.querySelectorAll(UI)].flatMap((el) => {
    const r = el.getBoundingClientRect();
    return r.width && r.height ? [{ x: r.x + r.width / 2, y: r.y + r.height / 2, w: r.width, h: r.height, angle: 0 }] : [];
  });
  const streets = createStreets({
    renderer,
    scene,
    host: streetHost,
    manifest: town.manifest,
    base: `${root}${townId}`,
    camera: () => cam.camera,
    size: () => [cam.width, cam.height],
    mpp: () => cam.metresPerPixel(),
    yRange: [town.bounds.min.y, town.bounds.max.y],
    ground: () => town.ground,
    terrain: () => terrainMeshes(town),
    obstacles: () => [...(uiBoxes ??= readUi()), ...(trails?.labelBoxes ?? [])],
    requestRender: () => requestRender(),
    log,
  });
  if (streets.has) {
    const changed = new MutationObserver(() => {
      uiBoxes = null;
      streets.soon();
    });
    for (const el of document.querySelectorAll(UI)) changed.observe(el, { attributes: true, attributeFilter: ['hidden', 'class'], childList: true });
    window.addEventListener('resize', () => {
      uiBoxes = null;
      streets.soon();
    });
    window.addEventListener('pointerdown', () => streets.unmark(), true);
  }
  const state: ViewState = {
    town: townId,
    bearing: initial.bearing ?? m.home_camera.bearing,
    tilt: initial.tilt ?? m.home_camera.tilt,
    zoom: initial.zoom ?? m.home_camera.zoom,
    cx: initial.cx ?? homeX,
    cz: initial.cz ?? homeZ,
    selected: null,
    group: null,
    overlay: initial.overlay ?? 'none',
    look: initial.look ?? 'normal',
    off: (initial.off ?? []).filter((k) => town.aerial.has[k]),
    layersOff: trails ? (initial.layersOff ?? []) : [],
    winter: !!trails && !!initial.winter,
    contours: !!trails && !!initial.contours,
    ortho: !!initial.ortho && !!m.files.ortho,
    fx: trails || m.files.ortho ? initial.fx : undefined,
    tracks: !!tracks && !!initial.tracks,
    route: null,
    layers: initial.layers,
    photo: initial.photo ?? null,
    streetsOn: !!m.files.streets && !!initial.streetsOn,
  };
  if (initial.layers?.length) layersCtl.setOn(initial.layers);
  for (const k of state.off ?? []) setAerial(town, k, false); // before the first tile joins the scene
  cam.view = { bearing: state.bearing, tilt: state.tilt, zoom: state.zoom, cx: state.cx, cz: state.cz };
  const resize = (): void => {
    // The credit line can wrap on a narrow screen: the card and the toast sit above it.
    document.documentElement.style.setProperty('--credit-h', `${$('credit-line').offsetHeight}px`);
    const w = window.innerWidth;
    const h = window.innerHeight;
    renderer.setSize(w, h, false);
    cam.resize(w, h);
    requestRender();
  };
  // An open card keeps its building in view when the window changes (a phone turns, a side panel opens), after the last resize event.
  // Not at start: a link with a camera keeps its camera.
  let revealTimer = 0;
  window.addEventListener('resize', () => {
    clearTimeout(revealTimer);
    revealTimer = window.setTimeout(() => {
      if (state.selected !== null && !$('card').hidden) revealAboveCard(state.selected, false);
    }, 200);
  });

  // The friends layer (brief 108): loads after the start, only for a link with the key.
  let friends: FriendsLayer | null = null;
  const neighbours: JoinedScene[] = [];
  let neighbourJoined: (n: JoinedScene) => void = () => {};

  // ---- render on demand ----
  let pending = false;
  let frames = 0;
  function requestRender(): void {
    if (pending) return;
    pending = true;
    requestAnimationFrame(() => {
      pending = false;
      trails?.update(cam.width, cam.height, cam.camera, cam.metresPerPixel());
      tracks?.update(cam.width, cam.height);
      friends?.update(cam.width, cam.height);
      joined?.frame();
      renderer.render(scene, cam.camera);
      trails?.updateLabels(cam.camera, cam.width, cam.height, cam.metresPerPixel());
      streets.frame();
      frames++;
      $('needle').style.transform = `rotate(${-cam.view.bearing}deg)`;
    });
  }

  // ---- hash sync ----
  let hashTimer = 0;
  const currentState = (): ViewState => ({
    ...state,
    // The link names the building by its OSM reference, if that reference leads back to the same fid.
    selectedOsm: state.group ?? linkReference(osmIndex, town.buildings, state.selected, groups),
    route: state.route ?? null,
    bearing: wrapDeg(cam.view.bearing),
    tilt: cam.view.tilt,
    zoom: cam.view.zoom,
    cx: cam.view.cx,
    cz: cam.view.cz,
  });
  const writeHash = (): void => {
    clearTimeout(hashTimer);
    hashTimer = 0;
    history.replaceState(null, '', `#${withKey(encodeHash(currentState(), true), readKey(location.hash))}`);
    updateLocate();
    joined?.changed();
  };
  const scheduleHash = (): void => {
    clearTimeout(hashTimer);
    hashTimer = window.setTimeout(writeHash, 200);
  };
  let refreshLegend: (() => void) | null = null;      // set when the layer menu exists: the legend follows the view
  let legendTimer = 0;
  cam.onChange = () => {
    if (refreshLegend) {
      clearTimeout(legendTimer);
      legendTimer = window.setTimeout(refreshLegend, 250);
    }
    requestRender();
    scheduleHash();
    scheduleSettle();
    streets.soon();
    joined?.moved();
    if (performance.now() - planAt.t > AHEAD_MS && joined?.sceneTiles().length) planNow();
    layersCtl.viewMoved();
    photosCtl.viewMoved();
  };

  // ---- tiles and shadow follow the view (schema 2) ----
  let settleTimer = 0;
  const scheduleSettle = (): void => {
    if (!town.tiles) return;
    clearTimeout(settleTimer);
    settleTimer = window.setTimeout(settleView, 180);
  };
  /** Ground area of the screen: the four corners on the ground plane, as a box and a radius round the view centre. */
  function viewGround(): { x0: number; z0: number; x1: number; z1: number; radius: number } {
    const corners = [[0, 0], [cam.width, 0], [0, cam.height], [cam.width, cam.height]].map(([px, py]) => cam.groundAt(px!, py!));
    const xs = corners.map((p) => p[0]);
    const zs = corners.map((p) => p[1]);
    const radius = Math.max(...corners.map((p) => Math.hypot(p[0] - cam.view.cx, p[1] - cam.view.cz)));
    return { x0: Math.min(...xs), z0: Math.min(...zs), x1: Math.max(...xs), z1: Math.max(...zs), radius };
  }
  /**
   * First view (brief 37): until the visitor touches the view, or `FIRST_VIEW_IDLE_MS` after the first tiles have loaded
   * (brief 51: not after the first frame, or a slow link would start the held-back tiles while the first ones still load), only the tiles
   * that the screen shows load, while they fit the 3 MB budget. `?fvb=<bytes>` sets the budget (debug; 0 = overview only).
   */
  const fvLimit = Number(new URLSearchParams(location.search).get('fvb') ?? FIRST_VIEW_BYTES);
  let firstView = !arrival; // a change of the open scene loads the whole view at once
  let firstViewTimer = 0;
  let firstViewLoaded = (): void => {};
  /** Resolves when the tiles of the first screen have loaded, or at the first input: the ground photo waits for it. */
  const firstViewDone = new Promise<void>((done) => (firstViewLoaded = done));
  /** Start the idle wait when the tiles of the first screen have loaded; poll while they load. */
  const armFirstView = (): void => {
    firstViewTimer = window.setTimeout(() => (settleTimer !== 0 || !town.tiles?.idle ? armFirstView() : (firstViewLoaded(), (firstViewTimer = window.setTimeout(endFirstView, FIRST_VIEW_IDLE_MS)))), 250);
  };
  let lateLoads: Promise<unknown> | null = null;
  let joinsIn: Promise<unknown> = Promise.resolve(); // the neighbours that the first view shows
  const endFirstView = (): void => {
    if (lateLoads) return;
    firstView = false;
    firstViewLoaded();
    clearTimeout(firstViewTimer);
    log('first view over');
    void infoCard.load();
    lateLoads = Promise.allSettled([layersCtl.load(), photosCtl.load(), (joinsIn = joined!.start())]);
    scheduleSettle(); // the tiles that the budget held back load now
  };
  for (const ev of ['pointerdown', 'wheel', 'keydown', 'touchstart'] as const) window.addEventListener(ev, endFirstView, { once: true, passive: true });
  /** The tile of the selected building: it loads and stays, so that the selection has its detailed faces. */
  const selectedTile = (): string | null => (state.selected === null ? null : (town.buildings.get(state.selected)?.tile ?? null));
  // Brief 122: with a joined scene loaded, the plan covers both scenes, also while the view moves, and reaches ahead of the pan.
  const AHEAD_MS = 250;
  const AHEAD_MAX_M = 500;
  let planAt = { t: 0, cx: state.cx, cz: state.cz };
  function planNow(g = viewGround()): void {
    const tiles = town.tiles!;
    const mpp = cam.metresPerPixel();
    const view = { x0: g.x0, z0: g.z0, x1: g.x1, z1: g.z1, cx: cam.view.cx, cz: cam.view.cz, mpp };
    const others = firstView ? [] : (joined?.sceneTiles() ?? []);
    const lead = (d: number): number => (others.length ? Math.max(-AHEAD_MAX_M, Math.min(AHEAD_MAX_M, d * 1.5)) : 0);
    const dx = lead(view.cx - planAt.cx);
    const dz = lead(view.cz - planAt.cz);
    planAt = { t: performance.now(), cx: view.cx, cz: view.cz };
    if (!others.length) {
      const plan = planTiles(tiles.boxes, view, selectedTile(), firstView && fvLimit >= 0 ? firstViewBudget(m, fvLimit) : undefined);
      log('settle', { mpp: +mpp.toFixed(2), load: plan.load.length, keep: plan.keep.size, ready: tiles.resident });
      tiles.update(plan, cam.view.cx, cam.view.cz);
      return;
    }
    const ahead = { x0: view.x0 + Math.min(0, dx), z0: view.z0 + Math.min(0, dz), x1: view.x1 + Math.max(0, dx), z1: view.z1 + Math.max(0, dz), cx: view.cx + dx / 2, cz: view.cz + dz / 2, mpp };
    const own = { tiles: tiles.boxes, ready: [...tiles.state].flatMap(([id, s]) => (s === 'ready' ? [id] : [])) };
    const plans = planScenes([own, ...others], ahead, selectedTile());
    log('settle', { mpp: +mpp.toFixed(2), load: plans.map((p) => p.load.length), keep: plans.map((p) => p.keep.size) });
    // the far tiles leave first, so that the budget holds at each moment
    plans.forEach((plan, i) => (i ? others[i - 1]!.loader : tiles).update(plan, view.cx, view.cz));
  }
  function settleView(): void {
    settleTimer = 0;
    if (trails) {
      trails.update(cam.width, cam.height, cam.camera, cam.metresPerPixel());
      tracks?.update(cam.width, cam.height);
      trails.refreshOcclusion(cam.camera, terrainMeshes(town));
      requestRender();
    }
    if (!town.tiles) return;
    const g = viewGround();
    planNow(g);
    const half = Math.min(1300, Math.max(420, g.radius * 1.1 + 100));
    const moved = Math.hypot(cam.view.cx - shadowFit.cx, cam.view.cz - shadowFit.cz) > 0.2 * shadowFit.half;
    if (moved || half > shadowFit.half * 1.05 || half < shadowFit.half * 0.7) {
      fitShadow(cam.view.cx, cam.view.cz, half);
      requestRender();
    }
  }
  /** A tile has joined or left the scene: draw it, light it, and show the selection on the faces that are visible now. */
  function onTilesChanged(): void {
    renderer.shadowMap.needsUpdate = true;
    if (trails) trails.refreshOcclusion(cam.camera, terrainMeshes(town));
    streets.soon();
    if (state.selected !== null) {
      const waited = highlight === null;
      if (setHighlight(selectionFids()) && waited) {
        if (revealed === state.selected) revealAboveCard(revealed);
        updateLocate();
      }
    }
    requestRender();
  }

  // ---- selection and card ----
  /** The building that the map made room for, until the user moves the map. */
  let revealed: number | null = null;
  let highlight: Group | null = null;
  /** The pieces of the selection: every piece of the selected group, or the one selected building. */
  const selectionFids = (): number[] | null => (state.group ? (groups.get(state.group)?.fids ?? null) : state.selected === null ? null : [state.selected]);
  /** Draw the highlight of the pieces `fid` (a list for a group) on the faces that are visible now. Return false when the building has none. */
  function setHighlight(fid: number | number[] | null): boolean {
    if (highlight) {
      scene.remove(highlight);
      highlight.children.forEach((ch) => (ch as unknown as { geometry: { dispose(): void } }).geometry.dispose());
      highlight = null;
    }
    if (fid === null) return true;
    highlight = buildHighlight(town, fid);
    if (highlight) scene.add(highlight);
    return highlight !== null;
  }
  /** Select one building, or a whole group (`group`: the OSM id of the outline; `fid` is then a piece of it). */
  function select(fid: number | null, reveal: boolean | 'jump' = false, group: string | null = null): void {
    if (fid !== null) clearRoute();
    // A small building is not in the overview: its faces come with its tile, and onTilesChanged() then draws the highlight.
    if (!setHighlight(fid !== null && group ? (groups.get(group)?.fids ?? fid) : fid) && !(fid !== null && town.tiles && town.buildings.get(fid)?.tile)) fid = null;
    if (fid === null) group = null;
    state.selected = fid;
    state.group = group;
    if (fid !== null) {
      $('pincard').hidden = true;
      photosCtl.closeCard();      // a building card and a photo card never stack
    }
    renderCard(fid, group);
    scheduleSettle(); // the tile of the selected building must be loaded
    revealed = reveal && fid !== null ? fid : null;
    if (reveal && fid !== null) revealAboveCard(fid, reveal !== 'jump');
    updateLocate();
    requestRender();
    scheduleHash();
  }

  /** Screen position (client px) of the roof point above a building centroid, or null. */
  /** The vertex of a shown face of the building nearest to the point (x, z) in plan, in world space; null when no face is shown. */
  function nearestVertex(at: [number, number], fid: number): Vector3 | null {
    let best: Vector3 | null = null;
    let bestD = Infinity;
    const v = new Vector3();
    for (const p of town.pick) {
      const faces = p.faces.get(fid);
      if (!faces || !isShown(p.mesh)) continue;
      const pos = p.mesh.geometry.getAttribute('position');
      const index = p.mesh.geometry.index;
      for (const f of faces) {
        for (let c = 0; c < 3; c++) {
          v.fromBufferAttribute(pos, index ? index.getX(f * 3 + c) : f * 3 + c).applyMatrix4(p.mesh.matrixWorld);
          const d = (v.x - at[0]) ** 2 + (v.z - at[1]) ** 2;
          if (d < bestD) { bestD = d; best = v.clone(); }
        }
      }
    }
    return best;
  }

  function screenOf(fid: number): [number, number] | null {
    const b = town.buildings.get(fid);
    if (!b?.centroid) return null;
    // A little off the centroid: the centroid of a gabled or hipped roof lies on the ridge, an edge that two triangles share, and a click there can miss both by a rounding error (brief T08).
    const down = (dx: number, dz: number): Intersection | undefined => new Raycaster(new Vector3(b.centroid![0] + dx, 2000, b.centroid![1] + dz), new Vector3(0, -1, 0)).intersectObjects(town.pickMeshes, false)[0];
    const point = (down(0.37, 0.23) ?? down(0, 0))?.point ?? nearestVertex(b.centroid, fid);      // a courtyard building: the centroid lies in the open middle
    if (!point) return null;
    const v = point.clone().project(cam.camera);
    const rect = canvas.getBoundingClientRect();
    return [rect.left + ((v.x + 1) / 2) * rect.width, rect.top + ((1 - v.y) / 2) * rect.height];
  }

  /**
   * The free map area (client px): the window minus the top bar, the controls, the credit line and the card
   * (a bottom sheet on the phone, a side card elsewhere).
   */
  const phoneLayout = window.matchMedia('(max-width: 600px)');
  function freeArea(): { left: number; right: number; top: number; bottom: number } {
    const tool = document.getElementById('place-panel');      // brief P03: the placement tool
    const card = tool && !tool.hidden ? tool : !$('photocard').hidden ? $('photocard') : $('card');      // the photo card sits over the building card
    const shown = !card.hidden;
    const rect = card.getBoundingClientRect();
    return {
      left: shown && !phoneLayout.matches ? rect.right + 8 : 0,
      right: $('controls').getBoundingClientRect().left - 8,
      top: Math.max($('town-btn').getBoundingClientRect().bottom, document.getElementById('scene-links')?.getBoundingClientRect().bottom ?? 0) + 4,
      bottom: shown && phoneLayout.matches ? rect.top : $('credit-line').getBoundingClientRect().top,
    };
  }
  const inFree = (p: [number, number], f: ReturnType<typeof freeArea>, pad = 0): boolean => p[0] >= f.left + pad && p[0] <= f.right - pad && p[1] >= f.top + pad && p[1] <= f.bottom - pad;
  /** Move the view, if needed, so that the building sits in the middle of the free map area. `animate` false: jump. */
  function revealAboveCard(fid: number, animate = true): void {
    const pos = screenOf(fid);
    if (!pos) return;
    const free = freeArea();
    if (inFree(pos, free, 24)) return;
    const tx = (free.left + free.right) / 2;
    const ty = (free.top + free.bottom) / 2;
    const from = { ...cam.view };
    // The roof is above the ground point and the view is in perspective: pan, measure again, pan again.
    for (let i = 0; i < 3; i++) {
      const p = screenOf(fid);
      if (!p || Math.hypot(tx - p[0], ty - p[1]) < 3) break;
      cam.panByPixels(tx - p[0], ty - p[1]);
    }
    if (!animate) return;
    const to = { ...cam.view };
    cam.set(from); // go back, then glide to the new centre
    cam.animateTo(to, 250);
  }
  /** The card offers "Arată clădirea" while the selected roof is outside the free map area. */
  function updateLocate(): void {
    const btn = $('card-locate');
    const pos = state.selected === null ? null : screenOf(state.selected);
    btn.hidden = pos === null || inFree(pos, freeArea());
  }
  /** Brief P02: bring the ground point (x, y, z) into the middle of the free map area, zooming in to `zoom` at least. */
  function focusPoint(x: number, y: number, z: number, zoom: number, animate: boolean): void {
    const from = { ...cam.view };
    cam.set({ zoom: Math.max(cam.view.zoom, zoom), cx: x, cz: z });
    const rect = canvas.getBoundingClientRect();
    const free = freeArea();
    const tx = (free.left + free.right) / 2;
    const ty = (free.top + free.bottom) / 2;
    for (let i = 0; i < 3; i++) {
      const v = new Vector3(x, y, z).project(cam.camera);
      const px = rect.left + ((v.x + 1) / 2) * rect.width;
      const py = rect.top + ((1 - v.y) / 2) * rect.height;
      if (Math.hypot(tx - px, ty - py) < 3) break;
      cam.panByPixels(tx - px, ty - py);
    }
    if (!animate) return;
    const to = { ...cam.view };
    cam.set(from);
    cam.animateTo(to, 450);
  }
  // On the phone the card grows when its details arrive (info.json): make room again, unless the user has moved the map since.
  new ResizeObserver(() => {
    if (phoneLayout.matches && revealed !== null && revealed === state.selected && !$('card').hidden) requestAnimationFrame(() => revealed !== null && revealAboveCard(revealed));
  }).observe($('card'));
  for (const type of ['pointerdown', 'wheel'] as const) canvas.addEventListener(type, () => (revealed = null), { capture: true, passive: true });
  $('card-locate').addEventListener('click', () => {
    if (state.selected !== null) revealAboveCard(state.selected);
  });

  function renderCard(fid: number | null, group: string | null = null): void {
    const card = $('card');
    infoCard.show();
    if (fid !== null) void infoCard.load();
    if (fid === null) {
      card.hidden = true;
      return;
    }
    const b = town.buildings.get(fid);
    card.hidden = false;
    if (!b) {
      $('card-title').textContent = 'Clădire fără date';
      $('card-kind').textContent = '';
      $('card-height').textContent = '';
      $('card-peak').hidden = true;
      $('card-back').hidden = true;
      $('card-method').hidden = true;
      $('card-note').textContent = 'Nu avem date pentru această clădire.';
      $('card-rows').replaceChildren();
      return;
    }
    const g = group ? groups.get(group) : undefined;
    const gc = g && group ? groupCard(group, g, town.buildings.get(g.main ?? g.top)) : null;
    const hb = g ? (town.buildings.get(g.main ?? g.top) ?? b) : b; // the building whose height the card shows
    const mi = methodInfo(hb.height_method);
    $('card-title').textContent = gc ? gc.title : (b.name ?? 'Clădire fără nume');
    $('card-kind').textContent = gc ? gc.kind : b.parent && groups.has(b.parent) ? PART_KIND : (KINDS[b.kind] ?? b.kind);
    $('card-height').textContent = gc ? gc.height : formatHeight(b.height_m);
    const peak = $('card-peak');
    peak.textContent = gc?.peak ?? '';
    peak.hidden = !gc?.peak;
    const back = $('card-back') as HTMLButtonElement;
    const own = !gc && b.parent && (groups.get(b.parent)?.fids.length ?? 0) > 1 ? b.parent : null; // a single piece of a group: a way back
    back.hidden = own === null;
    back.dataset.group = own ?? '';
    const badge = $('card-method');
    badge.hidden = false;
    badge.textContent = mi.label;
    badge.style.background = mi.colour;
    $('card-note').textContent = isEstimate(hb) ? 'Înălțimea este o estimare, nu o măsurătoare.' : 'Înălțime din sursa indicată mai jos.';
    const dl = $('card-rows');
    dl.replaceChildren();
    for (const r of gc ? gc.rows : sourceRows(b)) {
      const dt = document.createElement('dt');
      dt.textContent = r.label;
      const dd = document.createElement('dd');
      dd.textContent = r.value;
      if (r.hint) {
        const hint = document.createElement('small');
        hint.textContent = r.hint;
        dd.append(hint);
      }
      dl.append(dt, dd);
    }
    const shownFids = group ? (groups.get(group)?.fids ?? [fid]) : [fid];
    layersCtl.showJoined(card, shownFids);
    photosCtl.showOnCard(card, shownFids);
  }
  $('card-close').addEventListener('click', () => select(null));
  $('card-back').addEventListener('click', () => {
    const parent = ($('card-back') as HTMLButtonElement).dataset.group;
    const g = parent ? groups.get(parent) : undefined;
    if (parent && g && state.selected !== null) select(state.selected, false, parent);
  });

  // ---- routes: selection and card (area scene) ----
  let trailList: ReturnType<typeof createTrailList> | null = null;
  function clearRoute(): void {
    if (state.route === null) return;
    state.route = null;
    trails?.select(null);
    trailList?.mark(null);
    $('route-card').hidden = true;
  }
  /** Select a route by its key, or none. A route and a building are never selected together. */
  function selectRoute(key: string | null): void {
    if (!trails) return;
    const r = key ? trails.data.routes[key] : undefined;
    if (!key || !r) {
      clearRoute();
      requestRender();
      scheduleHash();
      return;
    }
    if (state.selected !== null) select(null);
    state.route = key;
    trails.select(key);
    trailList?.mark(key);
    renderRouteCard(key);
    requestRender();
    scheduleHash();
  }
  function renderRouteCard(key: string): void {
    const r = trails!.data.routes[key]!;
    $('route-card').hidden = false;
    $('route-title').textContent = r.name || (r.kind === 'hiking' ? 'Traseu fără nume' : r.kind === 'piste' ? 'Pârtie fără nume' : 'Instalație fără nume') + (r.ref ? ` ${r.ref}` : '');
    const sym = markSymbol(r.mark);
    $('route-mark').innerHTML = r.kind === 'hiking' || (r.kind === 'bike' && !r.source) ? markSvg(sym) : ''; // markSvg writes fixed colours and shapes only
    const kindText = r.kind === 'hiking' || (r.kind === 'bike' && !r.source) ? `${ROUTE_KINDS[r.kind]}, ${markText(r.mark)}` : (ROUTE_KINDS[r.kind] ?? r.kind);
    $('route-kind-text').textContent = kindText;
    const dl = $('route-rows');
    dl.replaceChildren();
    for (const row of routeRows(r)) {
      const dt = document.createElement('dt');
      dt.textContent = row.label;
      const dd = document.createElement('dd');
      dd.textContent = row.value;
      dl.append(dt, dd);
    }
    renderProfile(r);
    $('route-note').textContent = r.kind === 'lift' ? '' : `${TERRAIN_NOTE}.${r.source ? ` Traseu din ${r.source}, netezit; copie privată.` : ''}`;
    const a = $<HTMLAnchorElement>('route-osm');
    const href = ROUTE_KEY.test(key) ? osmUrl(key) : sourceUrl(r);
    a.hidden = !href;
    if (href) a.href = href;
    a.textContent = r.source ? `Vezi pe ${r.source}` : 'Vezi pe OpenStreetMap';
  }
  /** Frame the selected route (brief T05 item 5). The free area is the screen without the card: above the sheet on a phone, right of the card elsewhere.
   *  A route that is mostly outside it moves into it, and the view zooms out when the route is larger than the free area. */
  function frameRoute(key: string): void {
    const r = trails?.data.routes[key];
    if (!trails || !r) return;
    const pts: [number, number, number][] = [];
    for (const id of r.lines) {
      const l = trails.data.lines[String(id)];
      if (l) for (let i = 0; i + 2 < l.xyz.length; i += 3) pts.push([l.xyz[i]!, l.xyz[i + 1]!, l.xyz[i + 2]!]);
    }
    if (!pts.length) return;
    const rect = canvas.getBoundingClientRect();
    const cardRect = $('route-card').getBoundingClientRect();
    const phone = phoneLayout.matches;
    const list = $('trail-list');
    const listLeft = list.hidden ? rect.width - 54 : list.getBoundingClientRect().left - rect.left;      // the open table covers the right side
    const free = phone
      ? { l: 8, r: rect.width - 60, t: 56, b: Math.max(120, cardRect.top - rect.top - 12) }
      : { l: cardRect.right - rect.left + 16, r: listLeft - 16, t: 16, b: rect.height - 40 };
    const project = (): { x: number; y: number }[] =>
      pts.map(([x, y, z]) => {
        const v = new Vector3(x, y, z).project(cam.camera);
        return { x: ((v.x + 1) / 2) * rect.width, y: ((1 - v.y) / 2) * rect.height };
      });
    const bbox = (q: { x: number; y: number }[]) => ({
      x0: Math.min(...q.map((p) => p.x)), x1: Math.max(...q.map((p) => p.x)), y0: Math.min(...q.map((p) => p.y)), y1: Math.max(...q.map((p) => p.y)),
    });
    const q = project();
    const inside = q.filter((p) => p.x >= free.l && p.x <= free.r && p.y >= free.t && p.y <= free.b).length / q.length;
    if (inside >= (phone || !list.hidden ? 0.95 : 0.5)) return;
    const from = { ...cam.view };
    for (let pass = 0; pass < 2; pass++) {      // the ground height under the view centre changes with the pan, so the second pass corrects the first
      const b = bbox(project());
      const fit = Math.min((free.r - free.l) / Math.max(b.x1 - b.x0, 1), (free.b - free.t) / Math.max(b.y1 - b.y0, 1)) * 0.92;
      if (pass === 0 && fit < 1) cam.set({ zoom: cam.view.zoom * fit });
      const c = bbox(project());
      cam.panByPixels((free.l + free.r) / 2 - (c.x0 + c.x1) / 2, (free.t + free.b) / 2 - (c.y0 + c.y1) / 2);
    }
    const to = { ...cam.view };
    cam.set(from);
    cam.animateTo(to, 350);
  }
  /** The elevation profile of a route with a chain. A hover or a touch on it marks the point on the route in the scene. */
  let profile: Profile | null = null;
  function renderProfile(r: Route): void {
    const host = $('route-profile');
    profile = routeProfile(r, trails!.data.lines, m.origin?.elevation ?? 0);
    host.hidden = !profile;
    host.innerHTML = profile ? profileSvg(profile) : ''; // profileSvg writes numbers and fixed text only
    trails!.probe(null);
  }
  function probeAt(e: PointerEvent): void {
    const svg = $('route-profile').querySelector('svg');
    if (!profile || !svg) return;
    const rect = svg.getBoundingClientRect();
    const vx = ((e.clientX - rect.left) / rect.width) * PROFILE_BOX.w;
    const i = profileIndexAt(profile, (vx - PROFILE_BOX.l) / (PROFILE_BOX.w - PROFILE_BOX.l - PROFILE_BOX.r));
    const [px, py] = profilePoint(profile, i);
    const cur = svg.querySelector('#route-profile-cursor')!;
    cur.setAttribute('x1', String(px));
    cur.setAttribute('x2', String(px));
    cur.setAttribute('visibility', 'visible');
    const d = svg.querySelector('#route-profile-dot')!;
    d.setAttribute('cx', String(px));
    d.setAttribute('cy', String(py));
    d.setAttribute('visibility', 'visible');
    trails!.probe(profile.pts[i]!);
    requestRender();
  }
  function probeEnd(): void {
    $('route-profile').querySelectorAll('#route-profile-cursor, #route-profile-dot').forEach((el) => el.setAttribute('visibility', 'hidden'));
    trails?.probe(null);
    requestRender();
  }
  $('route-profile').addEventListener('pointermove', probeAt);
  $('route-profile').addEventListener('pointerdown', probeAt);
  $('route-profile').addEventListener('pointerleave', (e) => e.pointerType === 'mouse' && probeEnd()); // a touch keeps its mark until the route changes
  $('route-close').addEventListener('click', () => selectRoute(null));

  /** Select the building that a link names. An unknown reference gives no selection and a short notice. */
  function selectFromLink(h: Partial<ViewState>, first = false): boolean {
    if (trails && h.selectedOsm && trails.data.routes[h.selectedOsm]) {
      select(null);
      selectRoute(h.selectedOsm);
      return false;
    }
    clearRoute();
    const asked = !!h.selectedOsm || (h.selected !== undefined && h.selected !== null);
    const sel = resolveLink(osmIndex, town.buildings, groups, h);
    // A link without a camera centres the view on the building. A link with a camera keeps it (the card offers "Arată clădirea").
    const keep = first ? linkHasCamera : h.cx !== undefined;
    const at = sel && !keep && !first ? town.buildings.get(sel.fid)?.centroid : undefined;
    if (at) cam.set({ cx: at[0], cz: at[1] });
    select(sel?.fid ?? null, keep ? false : first ? 'jump' : true, sel?.group ?? null);
    return asked && sel === null;
  }
  const NOT_FOUND = 'Clădirea din link nu există în această ediție.';

  // ---- overlay and legend ----
  const legend = $('legend-list');
  function legendRow(colour: string, text: string, n: number): void {
    if (!n) return;
    const li = document.createElement('li');
    const sw = document.createElement('span');
    sw.className = 'sw';
    sw.style.background = colour;
    const label = document.createElement('span');
    label.textContent = text;
    const num = document.createElement('span');
    num.className = 'n';
    num.textContent = String(n);
    li.append(sw, label, num);
    legend.append(li);
  }
  function fillLegend(o: Overlay): void {
    legend.replaceChildren();
    $('legend-title').textContent = o === 'colour' ? 'Sursa culorii acoperișului' : 'Sursa înălțimii';
    if (o === 'colour') {
      const n: Record<ColourSource, number> = { photo: 0, neighbour: 0, reviewed: 0, palette: 0, other: 0 };
      for (const b of town.buildings.values()) n[colourSource(b)]++;
      const names: Record<ColourSource, string> = { photo: 'Din aerofoto', neighbour: 'După vecini', reviewed: 'Verificată după fotografii', palette: 'Din paletă', other: 'Alte clădiri' };
      for (const k of ['photo', 'neighbour', 'reviewed', 'palette', 'other'] as ColourSource[]) if (n[k]) legendRow(SOURCE_COLOUR[k], names[k], n[k]);
      return;
    }
    const counts = m.stats.by_height_method;
    const shown = [...METHODS, ...Object.keys(counts).filter((k) => !METHODS.some((x) => x.key === k)).map((k) => methodInfo(k))];
    for (const mi of shown) legendRow(mi.colour, mi.label, counts[mi.key] ?? 0);
  }
  const sourceBox = $<HTMLInputElement>('display').querySelector<HTMLInputElement>('[data-key="source"] input')!;
  function setOverlayState(o: Overlay): void {
    if (o === 'colour' && !town.aerial.has.roof) o = 'none';
    state.overlay = o;
    setOverlay(town, o);
    $('btn-overlay').setAttribute('aria-pressed', String(o === 'method'));
    sourceBox.checked = o === 'colour';
    fillLegend(o);
    $('legend').hidden = o === 'none';
    requestRender();
    scheduleHash();
  }
  $('btn-overlay').addEventListener('click', () => setOverlayState(state.overlay === 'method' ? 'none' : 'method'));

  // ---- looks (contract v2.51): one button, three states ----
  const LOOKS: [Look, string][] = [['normal', 'normal'], ['mesh', 'rețea'], ['clay', 'lut']];
  const lookNames = $('look-names');
  function applyLook(k: Look): void {
    state.look = k;
    const name = LOOKS.find((l) => l[0] === k)![1];
    const btn = $('btn-look');
    btn.setAttribute('aria-label', `Aspect: ${name}`);
    btn.setAttribute('aria-pressed', String(k !== 'normal'));
    for (const b of lookNames.children) b.setAttribute('aria-pressed', String((b as HTMLElement).dataset.look === k));
    setLook(town, k, requestRender);
    streetHost.dataset.look = k;
    joined?.setLook(k);
    requestRender();
    scheduleHash();
  }
  $('btn-look').addEventListener('click', () => {
    const next = LOOKS[(LOOKS.findIndex((l) => l[0] === state.look) + 1) % LOOKS.length]!;
    applyLook(next[0]);
    nameLooks(2500);
  });
  // The three names beside the button: on hover, on focus and for a moment after a click (a phone has no hover).
  let lookTimer = 0;
  function nameLooks(ms = 0): void {
    clearTimeout(lookTimer);
    const r = $('btn-look').getBoundingClientRect();
    lookNames.style.top = `${r.top + r.height / 2}px`;
    lookNames.style.right = `${window.innerWidth - r.left}px`;
    lookNames.hidden = false;
    if (ms) lookTimer = window.setTimeout(() => (lookNames.hidden = true), ms);
  }
  for (const el of [$('btn-look'), lookNames]) {
    el.addEventListener('pointerenter', (e) => { if (e.pointerType === 'mouse') nameLooks(); });
    el.addEventListener('pointerleave', (e) => { if (e.pointerType === 'mouse') nameLooks(400); });
    el.addEventListener('focusin', () => nameLooks());
    el.addEventListener('focusout', () => nameLooks(400));
  }
  lookNames.addEventListener('click', (e) => {
    const k = (e.target as HTMLElement).dataset.look as Look | undefined;
    if (!k) return;
    applyLook(k);
    nameLooks(2500);
  });

  // The settings go along to the next town (prefs.ts). Only an act of the visitor writes them, not a link that opens.
  const keep = (): void => void setTimeout(() => keepPrefs({
    look: state.look, overlay: state.overlay,
    ...(town.aerial.has.roof || town.aerial.has.trees || town.aerial.has.green ? { off: state.off } : {}),
    ...(trails ? { winter: !!state.winter, contours: !!state.contours } : {}),
    ...(m.files.ortho ? { ortho: !!state.ortho } : {}),
    ...(streets.has ? { streetsOn: !!state.streetsOn } : {}),
    fx: { ...(m.files.ortho ? { ortho: state.fx?.ortho, orthoSat: state.fx?.orthoSat } : {}), ...(trails ? { contours: state.fx?.contours, relief: state.fx?.relief } : {}) },
  }));
  for (const id of ['btn-look', 'look-names', 'btn-overlay']) $(id).addEventListener('click', keep);
  for (const id of ['display', 'layers']) for (const e of ['change', 'input']) $(id).addEventListener(e, keep);

  // ---- display menu: details from the aerial photo (contract v2.20) ----
  const displayMenu = $('display');
  const displayBtn = $('btn-display');
  const boxes = new Map<AerialOff, HTMLInputElement>();
  for (const k of ['roof', 'trees', 'green'] as AerialOff[]) {
    const row = displayMenu.querySelector<HTMLElement>(`[data-key="${k}"]`)!;
    const box = row.querySelector('input')!;
    const has = town.aerial.has[k];
    row.hidden = !has;
    if (k === 'roof') (row.nextElementSibling as HTMLElement).hidden = !has;
    box.checked = town.aerial.on[k];
    boxes.set(k, box);
    box.addEventListener('change', () => applyAerial(k, box.checked));
  }
  displayMenu.querySelector<HTMLElement>('[data-key="source"]')!.hidden = !town.aerial.has.roof;
  sourceBox.addEventListener('change', () => setOverlayState(sourceBox.checked ? 'colour' : 'none'));
  function applyAerial(k: AerialOff, on: boolean): void {
    setAerial(town, k, on);
    streets.soon(); // the hidden trees cover no street
    boxes.get(k)!.checked = on;
    state.off = (['roof', 'trees', 'green'] as AerialOff[]).filter((x) => town.aerial.has[x] && !town.aerial.on[x]);
    requestRender();
    scheduleHash();
  }
  if (town.aerial.has.roof || town.aerial.has.trees || town.aerial.has.green || (!trails && m.files.ortho)) {
    displayBtn.hidden = false;
    displayBtn.addEventListener('click', () => {
      displayMenu.hidden = !displayMenu.hidden;
      displayBtn.setAttribute('aria-expanded', String(!displayMenu.hidden));
    });
    document.addEventListener('pointerdown', (e) => {
      if (!displayMenu.hidden && !displayMenu.contains(e.target as Node) && !displayBtn.contains(e.target as Node)) {
        displayMenu.hidden = true;
        displayBtn.setAttribute('aria-expanded', 'false');
      }
    });
  }

  // ---- layer menu, winter look and legend (area scene) ----
  const layersMenu = $('layers');
  const layersBtn = $('btn-layers');
  const legendUl = $('trail-legend');
  const snowBase = town.bounds.min.y + 0.25 * (town.bounds.max.y - town.bounds.min.y); // the snow is complete from here (assumed: a quarter of the relief above the base)
  const layerBoxes = new Map<LineKind, HTMLInputElement>();
  const winterBox = layersMenu.querySelector<HTMLInputElement>('[data-key="winter"] input')!;
  const contoursRow = layersMenu.querySelector<HTMLElement>('[data-key="contours"]')!;
  const contoursBox = contoursRow.querySelector('input')!;
  const orthoRow = layersMenu.querySelector<HTMLElement>('[data-key="ortho"]')!;      // a town moves the three ortho rows to the display menu (brief 102)
  const orthoBox = orthoRow.querySelector('input')!;
  const reliefRow = layersMenu.querySelector<HTMLElement>('[data-key="relief"]')!;
  const reliefBox = reliefRow.querySelector('input')!;
  // Sliders of the far-view layers (brief T07 part E): percent. The value is kept when the layer is off.
  const fxLevel = { contours: initial.fx?.contours ?? 100, ortho: initial.fx?.ortho ?? PHOTO_START.ortho, relief: initial.fx?.relief || 100, orthoSat: initial.fx?.orthoSat ?? (initial.ortho ? ORTHO_SAT_DEFAULT : PHOTO_START.orthoSat) };   // relief 0 in a link = the layer is off; the slider keeps 100
  const orthoRoofBox = layersMenu.querySelector<HTMLInputElement>('[data-fx="orthoroof"] input')!;
  const fxRows = {
    contours: layersMenu.querySelector<HTMLElement>('[data-fx="contours"]')!,
    ortho: layersMenu.querySelector<HTMLElement>('[data-fx="ortho"]')!,
    relief: layersMenu.querySelector<HTMLElement>('[data-fx="relief"]')!,
    orthoSat: layersMenu.querySelector<HTMLElement>('[data-fx="orthosat"]')!,
    orthoroof: layersMenu.querySelector<HTMLElement>('[data-fx="orthoroof"]')!,
  };
  const fxSlider = (k: 'contours' | 'ortho' | 'relief' | 'orthoSat'): HTMLInputElement => fxRows[k].querySelector('input')!;
  const tracksRow = layersMenu.querySelector<HTMLElement>('[data-key="tracks"]')!;
  const tracksBox = tracksRow.querySelector('input')!;
  const tracksKinds = $('track-kinds');
  const tracksKindBoxes = new Map<string, HTMLInputElement>();
  function fillTrailLegend(): void {
    legendUl.replaceChildren();
    if (!trails) return;
    const onScreen = trails.routesOnScreen(cam.camera);      // only the routes that are in the view now
    const visible = (r: Route, key: string): boolean => trails!.on[r.kind] && onScreen.has(key);
    if (trails.on.hiking) {
      for (const k of legendMarks(trails.data.routes, visible)) {
        const li = document.createElement('li');
        const span = document.createElement('span');
        span.innerHTML = markSvg(k.symbol);
        li.append(span.firstElementChild!, k.text);
        legendUl.append(li);
      }
    }
    if (trails.on.piste) {
      for (const p of pisteLegend(trails.data.routes, visible)) {
        const li = document.createElement('li');
        const bar = document.createElement('span');
        bar.className = 'bar';
        bar.style.background = p.colour;
        li.append(bar, p.label);
        legendUl.append(li);
      }
    }
  }
  function syncLayerState(): void {
    if (!trails) {      // a town with the ground photo: only the photo is a link state
      if (m.files.ortho) {
        state.ortho = orthoBox.checked;
        state.fx = { ortho: fxLevel.ortho, orthoSat: fxLevel.orthoSat };
      }
      return;
    }
    state.layersOff = LAYERS.map((l) => l.key).filter((k) => !trails!.on[k]);
    state.winter = trails.winter;
    state.contours = contoursBox.checked;
    state.ortho = orthoBox.checked;
    state.fx = { contours: fxLevel.contours, ortho: fxLevel.ortho, relief: reliefBox.checked ? fxLevel.relief : 0, orthoSat: fxLevel.orthoSat, orthoRoof: !ORTHO_ROOF_TRIAL || orthoRoofBox.checked };
    state.tracks = !!tracks?.isOn();
  }
  /** The layer "Urmele mele" (own tracks): on or off, and the kinds shown. */
  function applyTracks(on: boolean): void {
    if (!tracks) return;
    tracks.setOn(on);
    tracksBox.checked = on;
    tracksKinds.hidden = !on || tracksKindBoxes.size < 2;
    syncLayerState();
    requestRender();
    scheduleHash();
  }
  function applyLayer(kind: LineKind, on: boolean): void {
    if (!trails) return;
    trails.setLayer(kind, on);
    layerBoxes.get(kind)!.checked = on;
    if (!on && state.route && trails.data.routes[state.route]?.kind === kind) selectRoute(null);
    fillTrailLegend();
    syncLayerState();
    requestRender();
    scheduleHash();
  }
  /** Put the slider values and the switches of the far-view layers into the shader uniforms, and show the sliders of the layers that are on. */
  let orthoReady = false;
  const orthoLook = (share = 1): void => setOrthoLook(orthoBox.checked && orthoReady ? (share * fxLevel.ortho) / 100 : 0, 1 - fxLevel.orthoSat / 100, orthoRoofBox.checked);
  let fadeRun = 0;
  /** The photo comes in over ORTHO_FADE_MS. Any later change of a layer ends the fade (`applyFx`). */
  function fadeInOrtho(): void {
    if (window.matchMedia('(prefers-reduced-motion: reduce)').matches || document.getElementById('join-still')) return;
    const run = ++fadeRun;
    let from = 0;      // the clock starts after the first frame, which sends the photo to the graphics card
    const step = (): void => {
      if (run !== fadeRun) return;
      const share = from ? Math.min(1, (performance.now() - from) / ORTHO_FADE_MS) : 0;
      orthoLook(share);
      requestRender();
      if (share < 1) requestAnimationFrame(() => { from ||= performance.now(); step(); });
    };
    step();
  }
  function applyFx(): void {
    streets.soon(); // the ground photo hides the trees
    if (trails) {
      LOOK.contours.value = contoursBox.checked ? fxLevel.contours / 100 : 0;
      LOOK.hill.value = reliefBox.checked ? (HILL_STRENGTH * fxLevel.relief) / 100 : 0;
    }
    fadeRun++;
    orthoLook();
    town.tiles?.setPhotos(orthoBox.checked && orthoReady);
    fxRows.contours.hidden = !contoursBox.checked;
    fxRows.relief.hidden = !reliefBox.checked;
    fxRows.ortho.hidden = fxRows.orthoSat.hidden = !orthoBox.checked;
    fxRows.orthoroof.hidden = !orthoBox.checked || !ORTHO_ROOF_TRIAL;
    for (const k of ['contours', 'ortho', 'relief', 'orthoSat'] as const) {
      fxSlider(k).value = String(fxLevel[k]);
      fxRows[k].querySelector('output')!.textContent = `${fxLevel[k]}%`;
      fxSlider(k).setAttribute('aria-valuetext', `${fxLevel[k]}%`);
    }
  }
  /** The layer "Curbe de nivel": contour lines in the terrain shader (brief T07). */
  function applyContours(on: boolean): void {
    if (!trails) return;
    contoursBox.checked = on;
    applyFx();
    syncLayerState();
    requestRender();
    scheduleHash();
  }
  /** The message "Se încarcă ortofotoplanul…" (index.html, style.css): it shows after 0.6 s, and not over the message of a scene change. */
  const photoWait = (on: boolean): void => void document.documentElement.classList.toggle('photo-wait', on);
  /** The layer "Ortofoto" (brief T07 part C): the ground photo, loaded on first use. */
  let orthoLoad: Promise<void> | null = null;
  async function applyOrtho(on: boolean): Promise<void> {
    const file = m.files.ortho;
    if (!file) return;
    orthoBox.checked = on;
    if (!on) {
      orthoReady = false;
      photoWait(false);
    }
    applyFx();
    syncLayerState();
    scheduleHash();
    if (on) {
      await firstViewDone;      // the map first, then the photo
      if (!orthoBox.checked) return;
      if (!orthoReady) photoWait(true);
      const [x0, y0, x1, y1] = file.box ?? [-sceneW / 2, -sceneD / 2, sceneW / 2, sceneD / 2]; // local box (y north): scene z = -north
      orthoLoad ??= loadOrtho(`${root}${townId}/${file.path}?v=${encodeURIComponent(m.built)}`, [x0!, -y1!, x1!, -y0!]);
      try {
        await orthoLoad;
        photoWait(false);
      } catch (e) {
        photoWait(false);
        console.error('ortho:', e);
        orthoLoad = null;
        orthoBox.checked = false;
        syncLayerState();
        scheduleHash();
        toast('Ortofotografia nu s-a putut încărca.', 4500);
        return;
      }
    }
    if (orthoBox.checked !== on) return; // the switch changed while the photo loaded
    const appears = on && !orthoReady;
    orthoReady = on;
    applyFx();
    if (appears) fadeInOrtho();
    joined?.frame();      // brief 120: a neighbour photo starts to load now, before the page reports that it is quiet
    syncLayerState();
    renderer.shadowMap.needsUpdate = true;      // the trees that the photo hides cast no shadow
    requestRender();
  }
  function applyWinter(on: boolean): void {
    streetHost.toggleAttribute('data-winter', on);
    if (!trails) return;
    trails.setWinter(on);
    setWinterLook(on, snowBase);
    scene.background = new Color(on ? '#e8eef3' : '#dfe6ea');
    document.documentElement.classList.toggle('winter', on);
    winterBox.checked = on;
    fillTrailLegend();
    syncLayerState();
    renderer.shadowMap.needsUpdate = true;
    requestRender();
    scheduleHash();
  }
  if (trails) {
    // The button exists only in an area scene: a town keeps its ten buttons.
    const want = { winter: !!state.winter, tracks: !!state.tracks, contours: !!state.contours, ortho: !!state.ortho };      // `syncLayerState` overwrites the state while the switches are applied
    $('trail-menu').hidden = false;
    layersMenu.setAttribute('aria-label', 'Straturi și iarnă');
    layersBtn.title = layersBtn.ariaLabel = 'Straturi și iarnă';
    layersBtn.innerHTML = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M3 18 9 8l4 6 3-4 5 8z" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round"/></svg>';
    const have = new Set(Object.values(trails.data.routes).map((r) => r.kind));
    for (const l of LAYERS) {
      const row = layersMenu.querySelector<HTMLElement>(`[data-layer="${l.key}"]`)!;
      row.hidden = !have.has(l.key);
      const box = row.querySelector('input')!;
      layerBoxes.set(l.key, box);
      box.addEventListener('change', () => applyLayer(l.key, box.checked));
    }
    winterBox.addEventListener('change', () => applyWinter(winterBox.checked));
    contoursRow.hidden = false;
    LOOK.elev.value = m.origin?.elevation ?? 0;
    contoursBox.addEventListener('change', () => applyContours(contoursBox.checked));
    orthoRow.hidden = !m.files.ortho;
    orthoBox.addEventListener('change', () => void applyOrtho(orthoBox.checked));
    reliefRow.hidden = false;
    reliefBox.checked = initial.fx?.relief !== 0;
    orthoRoofBox.checked = initial.fx?.orthoRoof !== false;
    const fxChanged = (): void => {
      applyFx();
      syncLayerState();
      requestRender();
      scheduleHash();
    };
    reliefBox.addEventListener('change', fxChanged);
    orthoRoofBox.addEventListener('change', fxChanged);
    for (const k of ['contours', 'ortho', 'relief', 'orthoSat'] as const) {
      fxSlider(k).addEventListener('input', () => {
        fxLevel[k] = Number(fxSlider(k).value);
        fxChanged();
      });
    }
    for (const k of state.layersOff ?? []) {
      trails.setLayer(k, false);
      layerBoxes.get(k)!.checked = false;
    }
    if (tracks) {
      tracksRow.hidden = false;
      tracksBox.addEventListener('change', () => applyTracks(tracksBox.checked));
      // A filter by kind, only when the file holds more than one kind.
      for (const k of trackKindsIn(tracks.data.tracks)) {
        const label = document.createElement('label');
        const box = document.createElement('input');
        box.type = 'checkbox';
        box.checked = true;
        label.append(box, `${k.label} (${k.n})`);
        box.addEventListener('change', () => {
          tracks!.setKinds(TRACK_KINDS.filter((t) => tracksKindBoxes.get(t.key)?.checked).map((t) => t.key));
          requestRender();
        });
        tracksKindBoxes.set(k.key, box);
        tracksKinds.append(label);
      }
      if (want.tracks) applyTracks(true);
    }
    setWinterLook(false, snowBase);
    applyFx();
    if (want.winter) applyWinter(true);
    if (want.contours) applyContours(true); // after the layer loop above: `syncLayerState` reads the layer switches
    if (want.ortho) void applyOrtho(true);
    fillTrailLegend();
    refreshLegend = () => {
      if (!layersMenu.hidden) fillTrailLegend();
      trailList?.refresh();
    };
  }
  if (!trails && m.files.ortho) {
    // A town with the ground photo (brief 102): the three rows move to the display menu. No contours, no hill shading; the drawn roads, plazas, rails and water stay (debug: `?orthoflat=1` puts the photo under them too).
    const head = document.createElement('h3');
    head.textContent = 'Ortofotografie';
    displayMenu.append(head, orthoRow, fxRows.ortho, fxRows.orthoSat);
    orthoRow.hidden = false;
    LOOK.hill.value = 0;
    LOOK.orthoFlat.value = new URLSearchParams(location.search).get('orthoflat') === '1' ? 1 : 0;
    orthoBox.addEventListener('change', () => void applyOrtho(orthoBox.checked));
    fxSlider('orthoSat').addEventListener('input', () => {
      fxLevel.orthoSat = Number(fxSlider('orthoSat').value);
      applyFx();
      syncLayerState();
      requestRender();
      scheduleHash();
    });
    fxSlider('ortho').addEventListener('input', () => {
      fxLevel.ortho = Number(fxSlider('ortho').value);
      applyFx();
      syncLayerState();
      requestRender();
      scheduleHash();
    });
    applyFx();
    if (initial.ortho) void applyOrtho(true);
  }
  if (m.roads?.style === 'detailed') {      // brief 107 (experiment): a switch "Drumuri" beside "Ortofoto", on by default (no link state)
    const roadsRow = document.createElement('label');
    roadsRow.dataset.key = 'roads-detail';
    roadsRow.innerHTML = '<input type="checkbox" checked /> Drumuri (marcaje, trotuare)';
    roadsRow.querySelector('input')!.addEventListener('change', (e) => { setRoadDetail((e.target as HTMLInputElement).checked); requestRender(); });
    orthoRow.after(roadsRow);
  }
  if (photosCtl.has) {      // brief P02: the switch row shows when photos.json has loaded; its count comes from the file
    const photoBox = $('photo-layer').querySelector<HTMLInputElement>('input')!;
    photoBox.addEventListener('change', () => photosCtl.setOn(photoBox.checked));
  }
  const streetBox = $('street-layer').querySelector('input')!;
  const applyStreets = (show: boolean): void => {
    state.streetsOn = show;
    streetBox.checked = show;
    streets.setOn(show);
    if (show) void streets.load();
  };
  if (streets.has) {
    $('street-layer').hidden = false;
    streetBox.checked = !!state.streetsOn;
    streets.setOn(!!state.streetsOn);
    streetBox.addEventListener('change', () => {
      applyStreets(streetBox.checked);
      scheduleHash();
    });
    // the file is no part of the first view
    void firstViewDone.then(() => (state.streetsOn ? streets.load() : undefined));
  }
  {      // no menu part, no button: `showLayerUi` decides; it runs again when the site and the layers are known
    layersBtn.addEventListener('click', () => {
      layersMenu.hidden = !layersMenu.hidden;
      layersBtn.setAttribute('aria-expanded', String(!layersMenu.hidden));
      if (!layersMenu.hidden) {
        if (trails) fillTrailLegend();
        if (layersCtl.has) void layersCtl.load();
        if (photosCtl.has) void photosCtl.load();
      }
    });
    document.addEventListener('pointerdown', (e) => {
      if (!layersMenu.hidden && !layersMenu.contains(e.target as Node) && !layersBtn.contains(e.target as Node)) {
        layersMenu.hidden = true;
        layersBtn.setAttribute('aria-expanded', 'false');
      }
    });
  }

  /** Show the "Straturi" part of the information layers and the menu button, only when they hold something (contract v2.72). */
  function showLayerUi(): void {
    $('info-layers').hidden = !layersCtl.has;
    layersBtn.hidden = !(trails || layersCtl.has || (photosCtl.has && !photosCtl.hidden) || streets.has);
    if (layersBtn.hidden) {
      layersMenu.hidden = true;
      layersBtn.setAttribute('aria-expanded', 'false');
    }
  }
  showLayerUi();
  void Promise.all([layersCtl.known, photosCtl.known]).then(showLayerUi);

  // ---- table of the bike trails (trails.md section 14) ----
  if (trails && Object.values(trails.data.routes).some((r) => r.kind === 'bike')) {
    trailList = createTrailList(trails.data.routes, (key) => {
      if (!trails!.on.bike) applyLayer('bike', true);
      selectRoute(key);
      frameRoute(key);
    }, () => trails!.routesOnScreen(cam.camera));
    trailList.mark(state.route ?? null);
  }

  // ---- credits ----
  const panel = $('panel');
  let page: Promise<void> | null = null; // the shared information page (experiments/scene/site/about.js), loaded at the first opening
  const openPanel = (): void => {
    panel.hidden = false;
    page ??= import(/* @vite-ignore */ new URL(`${root.replace(/towns\/$/, 'scene/')}about.js`, location.href).href)
      .then((x: { renderAbout: (box: HTMLElement, o: { own: HTMLElement }) => void }) => x.renderAbout($('panel-page'), { own: $('panel-own') }))
      .catch((e) => { page = null; console.warn('information page:', e); }); // the sources of this map stay visible
    $('panel-close').focus();
  };
  const link = (text: string, href: string): HTMLAnchorElement => {
    const a = document.createElement('a');
    a.href = href;
    a.target = '_blank';
    a.rel = 'noopener noreferrer';
    a.textContent = text;
    return a;
  };
  const safe = (u: string | undefined): u is string => !!u && /^https?:\/\//.test(u);
  const creditText = $('credit-text');
  const sources = photosCtl.has ? m.sources : m.sources.filter((x) => !x.name.startsWith('Fotografii istorice')); // the hidden layer (photos.ts) is not credited
  // layer sources: the panel and the pin card name them, not the footer
  creditItems(sources.filter((x) => !x.release?.startsWith('GISint '))).forEach((c, i) => {
    if (i) creditText.append(' · ');
    creditText.append(c.href && safe(c.href) ? link(c.text, c.href) : c.text);
  });
  creditText.append(' · ');
  const more = document.createElement('button');
  more.type = 'button';
  more.id = 'credit-more';
  more.textContent = 'Detalii';
  more.addEventListener('click', openPanel);
  creditText.append(more);

  const notice1 = releaseNotice(m);
  if (notice1) {
    const p = $('panel-licence');
    p.append(`${notice1}. `);
    if (safe(m.licence_url)) p.append(link('Textul licenței', m.licence_url));
    p.hidden = false;
  }
  $('panel-title').textContent = `Harta aceasta: ${m.name}`;
  const list = $('panel-sources');
  function addCredit(s: Pick<SourceCredit, 'name' | 'credit' | 'licence' | 'licence_url' | 'changes' | 'caveat' | 'url'>): void {
    const li = document.createElement('li');
    const strong = document.createElement('strong');
    strong.textContent = shortName(s.name);
    li.append(strong, `. ${s.credit}. `);
    if (s.licence) {
      li.append('Licență: ');
      // The manifest keeps the machine tokens of the deploy gate; the panel shows them in Romanian.
      const lic = s.licence.replace(/\bnone stated\b/g, 'nespecificată').replace(/\bpermission:/g, 'permisiune:');
      li.append(safe(s.licence_url) ? link(lic, s.licence_url) : lic);
      li.append('. ');
    }
    if (s.changes) li.append(`Modificări: ${s.changes.replace(/[.\s]+$/, '')}. `);
    if (s.caveat) li.append(`Rezervă: ${s.caveat.replace(/[.\s]+$/, '')}. `);
    if (safe(s.url)) li.append(link('Sursa datelor', s.url));
    list.append(li);
  }
  for (const s of sources) addCredit(s);
  /** Contract v2.72: the extra layers of this site, after the sources of the release. */
  function addExtraCredits(added: LayerDef[]): void {
    for (const l of added) addCredit({ name: l.title, credit: l.credit.replace(/[.\s]+$/, ''), licence: l.licence });
  }
  // Release names and file names: for readers who want the exact inputs. Kept apart from the credits.
  const tech = $('panel-tech');
  for (const s of sources) {
    if (!s.release) continue;
    const li = document.createElement('li');
    li.textContent = `${shortName(s.name)}: ${s.release}`;
    tech.append(li);
  }
  $('panel-tech-box').hidden = !tech.childElementCount;
  $('panel-build').textContent = `Ediția ${m.id}, construită la ${m.built}. ${m.stats.buildings} clădiri.`;
  $('btn-info').addEventListener('click', openPanel);
  $('panel-close').addEventListener('click', () => (panel.hidden = true));
  panel.addEventListener('click', (e) => {
    if (e.target === panel) panel.hidden = true;
  });

  // ---- buttons ----
  const home = m.home_camera;
  $('btn-compass').addEventListener('click', () => cam.animateTo({ bearing: 0 }));
  $('btn-home').addEventListener('click', () => cam.animateTo({ bearing: home.bearing, tilt: home.tilt, zoom: home.zoom, cx: homeX, cz: homeZ }));
  if (m.views?.length) {
    namedViews = { views: m.views, go: (v) => cam.animateTo({ bearing: v.bearing, tilt: v.tilt, zoom: v.zoom, cx: v.cx, cz: v.cz }) };
    renderViews();
  }
  $('btn-rot-left').addEventListener('click', () => cam.animateTo({ bearing: cam.view.bearing - 30 }, 300));
  $('btn-rot-right').addEventListener('click', () => cam.animateTo({ bearing: cam.view.bearing + 30 }, 300));
  $('btn-zoom-in').addEventListener('click', () => cam.animateTo({ zoom: cam.view.zoom * 1.4 }, 200));
  $('btn-zoom-out').addEventListener('click', () => cam.animateTo({ zoom: cam.view.zoom / 1.4 }, 200));

  let toastTimer = 0;
  const toast = (text: string, ms = 2200): void => {
    const el = $('toast');
    el.textContent = text;
    el.hidden = false;
    clearTimeout(toastTimer);
    toastTimer = window.setTimeout(() => (el.hidden = true), ms);
  };
  /** A toast that stays until the visitor acts or another toast replaces it. */
  const toastAction = (text: string, label: string, run: () => void): void => {
    const el = $('toast');
    clearTimeout(toastTimer);
    const btn = document.createElement('button');
    btn.type = 'button';
    btn.id = 'toast-action';
    btn.textContent = label;
    btn.addEventListener('click', () => {
      el.hidden = true;
      run();
    });
    el.replaceChildren(text, btn);
    el.hidden = false;
  };
  const shareLink = async (): Promise<void> => {
    writeHash();
    const link = new URL(location.href);
    const hash = encodeHash(currentState(), true); // never with the key of the friends layer
    const id = currentState().town;
    if ((TOWNS as { id: string; draft?: boolean }[]).some((t) => t.id === id && !t.draft)) link.pathname = new URL(`t/${id}/`, link).pathname; // a small page with the title and the picture for a chat; it opens this view
    link.hash = hash;
    const url = link.href;
    try {
      await navigator.clipboard.writeText(url);
      toast('Linkul a fost copiat.');
    } catch {
      const ta = document.createElement('textarea');
      ta.value = url;
      ta.style.position = 'fixed';
      ta.style.opacity = '0';
      document.body.append(ta);
      ta.select();
      const ok = document.execCommand('copy');
      ta.remove();
      toast(ok ? 'Linkul a fost copiat.' : 'Nu am putut copia. Copiază adresa din bara browserului.');
    }
  };
  $('btn-share').addEventListener('click', shareLink);
  $('card-share').addEventListener('click', shareLink);

  // ---- pointer input ----
  interface Ptr {
    x: number;
    y: number;
  }
  const pointers = new Map<number, Ptr>();
  let mode: 'pan' | 'rotate' = 'pan';
  let travel = 0;
  let multi = false;
  let downAt = 0;
  const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)');
  let samples: { t: number; x: number; y: number }[] = []; // recent single-pointer moves, for the glide speed
  let pinch: { dist: number; angle: number; my: number } | null = null;

  const pinchOf = (): { dist: number; angle: number; mx: number; my: number } => {
    const [a, b] = [...pointers.values()] as [Ptr, Ptr];
    return { dist: Math.hypot(b.x - a.x, b.y - a.y), angle: (Math.atan2(b.y - a.y, b.x - a.x) * 180) / Math.PI, mx: (a.x + b.x) / 2, my: (a.y + b.y) / 2 };
  };

  canvas.addEventListener('pointerdown', (e) => {
    canvas.setPointerCapture(e.pointerId);
    cam.stopAnimation();
    pointers.set(e.pointerId, { x: e.clientX, y: e.clientY });
    if (pointers.size === 1) {
      travel = 0;
      multi = false;
      samples = [];
      downAt = performance.now();
      mode = e.pointerType === 'mouse' && (e.button === 2 || e.shiftKey || e.ctrlKey) ? 'rotate' : 'pan';
    } else if (pointers.size === 2) {
      multi = true;
      const p = pinchOf();
      pinch = { dist: p.dist, angle: p.angle, my: p.my };
    }
  });
  canvas.addEventListener('pointermove', (e) => {
    const prev = pointers.get(e.pointerId);
    if (!prev) return;
    const dx = e.clientX - prev.x;
    const dy = e.clientY - prev.y;
    prev.x = e.clientX;
    prev.y = e.clientY;
    if (pointers.size === 1) {
      travel += Math.abs(dx) + Math.abs(dy);
      if (mode === 'pan') cam.panByPixels(dx, dy);
      else cam.rotateByPixels(dx, dy);
      // Event time stamps, not handler time: a slow frame must not change the measured speed.
      // A slow frame merges several moves into one event: read the merged ones, or the glide speed is lost.
      const merged = e.getCoalescedEvents?.() ?? [];
      for (const c of merged.length ? merged : [e]) samples.push({ t: c.timeStamp, x: c.clientX, y: c.clientY });
      while (samples.length > 2 && e.timeStamp - samples[0]!.t > 100) samples.shift();
    } else if (pointers.size === 2 && pinch) {
      const p = pinchOf();
      const rect = canvas.getBoundingClientRect();
      let dAngle = p.angle - pinch.angle;
      if (dAngle > 180) dAngle -= 360;
      if (dAngle < -180) dAngle += 360;
      cam.zoomAt(p.dist / pinch.dist, p.mx - rect.left, p.my - rect.top);
      cam.set({ bearing: cam.view.bearing - dAngle, tilt: cam.view.tilt + (p.my - pinch.my) * 0.25 });
      pinch = { dist: p.dist, angle: p.angle, my: p.my };
    }
  });
  const end = (e: PointerEvent): void => {
    if (!pointers.has(e.pointerId)) return;
    const wasSingle = pointers.size === 1;
    pointers.delete(e.pointerId);
    pinch = null;
    if (e.type === 'pointerup' && wasSingle && !multi && travel < 8 && performance.now() - downAt < 700) pickAt(e.clientX, e.clientY);
    if (e.type === 'pointerup' && wasSingle && !multi && travel >= 8 && !reducedMotion.matches) {
      // Glide on at the speed of the last moves, unless the finger rested for 100 ms before it lifted.
      const first = samples[0];
      const lastS = samples[samples.length - 1];
      if (first && lastS && lastS !== first && e.timeStamp - lastS.t < 100) {
        const dt = lastS.t - first.t;
        if (dt > 0) cam.startInertia(mode, (lastS.x - first.x) / dt, (lastS.y - first.y) / dt);
      }
    }
    samples = [];
    if (pointers.size === 1) mode = 'pan'; // continue as a pan from the remaining finger
  };
  canvas.addEventListener('pointerup', end);
  canvas.addEventListener('pointercancel', end);
  canvas.addEventListener('contextmenu', (e) => e.preventDefault());
  canvas.addEventListener(
    'wheel',
    (e) => {
      e.preventDefault();
      cam.stopAnimation();
      const unit = e.deltaMode === 1 ? 33 : 1;
      const rect = canvas.getBoundingClientRect();
      cam.zoomAt(Math.exp(-e.deltaY * unit * 0.0015), e.clientX - rect.left, e.clientY - rect.top);
    },
    { passive: false },
  );

  window.addEventListener('keydown', (e) => {
    if (e.metaKey || e.ctrlKey || e.altKey) return;
    if ((e.target as HTMLInputElement | null)?.type === 'range') return;      // a slider of the layer menu uses the arrow keys itself (brief T07 part E)
    const step = (0.6 * frame) / cam.view.zoom / 12;
    const k = e.key;
    let handled = true;
    if (k === 'ArrowLeft') cam.panByMetres(-step, 0);
    else if (k === 'ArrowRight') cam.panByMetres(step, 0);
    else if (k === 'ArrowUp') cam.panByMetres(0, step);
    else if (k === 'ArrowDown') cam.panByMetres(0, -step);
    else if (k === 'q' || k === 'Q') cam.set({ bearing: cam.view.bearing - 5 });
    else if (k === 'e' || k === 'E') cam.set({ bearing: cam.view.bearing + 5 });
    else if (k === '+' || k === '=') cam.zoomAt(1.1);
    else if (k === '-' || k === '_') cam.zoomAt(1 / 1.1);
    else if (k === 'PageUp') cam.set({ tilt: cam.view.tilt + 3 });
    else if (k === 'PageDown') cam.set({ tilt: cam.view.tilt - 3 });
    else if (k === 'Escape') {
      if (!panel.hidden) panel.hidden = true;
      else if (!$('photocard').hidden) photosCtl.close();
      else {
        select(null);
        selectRoute(null);
      }
    } else handled = false;
    if (handled) e.preventDefault();
  });

  // ---- picking ----
  const raycaster = new Raycaster();
  /** The building under a screen point and the distance of the hit along the ray. */
  function hitAt(clientX: number, clientY: number): { fid: number; distance: number } | null {
    const rect = canvas.getBoundingClientRect();
    const ndc = new Vector2(((clientX - rect.left) / rect.width) * 2 - 1, -(((clientY - rect.top) / rect.height) * 2 - 1));
    raycaster.setFromCamera(ndc, cam.camera);
    const hit = raycaster.intersectObjects(town.pickMeshes, false)[0];
    const fid = hit ? fidOfHit(town, hit.object, hit.faceIndex) : null;
    return hit && fid !== null ? { fid, distance: hit.distance } : null;
  }
  /** Brief 122: a building of a joined scene, nearer than the hit of the open scene. */
  function joinedHit(clientX: number, clientY: number, within: number): { id: string; fid: number } | null {
    const rect = canvas.getBoundingClientRect();
    raycaster.setFromCamera(new Vector2(((clientX - rect.left) / rect.width) * 2 - 1, -(((clientY - rect.top) / rect.height) * 2 - 1)), cam.camera);
    return joined?.hit(raycaster, within) ?? null;
  }
  const fidAt = (clientX: number, clientY: number): number | null => hitAt(clientX, clientY)?.fid ?? null;
  /** Brief P03: the nearest building or ground point under a screen position, with the OSM reference of the building (a group: the id of the group). */
  function placeHit(clientX: number, clientY: number): { x: number; y: number; z: number; osm?: string } | null {
    const rect = canvas.getBoundingClientRect();
    const ndc = new Vector2(((clientX - rect.left) / rect.width) * 2 - 1, -(((clientY - rect.top) / rect.height) * 2 - 1));
    raycaster.setFromCamera(ndc, cam.camera);
    const hit = raycaster.intersectObjects([...town.pickMeshes, ...terrainMeshes(town)], false)[0];
    if (!hit) return null;
    const fid = town.pickMeshes.includes(hit.object as Mesh) ? fidOfHit(town, hit.object, hit.faceIndex) : null;
    const sel = fid === null ? null : pickSelection(town.buildings, groups, null, fid);
    const osm = sel ? sel.group ?? town.buildings.get(sel.fid)?.osm ?? undefined : undefined;
    return { x: hit.point.x, y: hit.point.y, z: hit.point.z, ...(osm ? { osm } : {}) };
  }
  function pickAt(clientX: number, clientY: number): void {
    if (placer?.click(clientX, clientY)) return;      // brief P03: the placement tool uses the click
    const shot = photosCtl.cameraAt(clientX, clientY);      // the camera point of a historical photo
    if (shot && photosCtl.openPhoto(shot)) return;
    const pin = layersCtl.pinAt(clientX, clientY);
    if (pin) {
      if (pin.feature.fid !== undefined) {
        const sel = pickSelection(town.buildings, groups, state.selected === null ? null : { fid: state.selected, group: state.group ?? null }, pin.feature.fid);
        select(sel?.fid ?? null, true, sel?.group ?? null);
      } else {
        select(null);
        layersCtl.showPin($('pincard'), pin);
      }
      return;
    }
    if (friends && trails) {
      const r = canvas.getBoundingClientRect();
      const note = friends.describe(clientX - r.left, clientY - r.top, cam.camera, r.width, r.height, terrainMeshes(town), trails);
      if (note) toast(note, 3500);
    }
    const t = performance.now();
    const hit = hitAt(clientX, clientY);
    const there = joinedHit(clientX, clientY, hit?.distance ?? Infinity);
    if (there) {
      void joined!.visit(there, (file, fid) => {
        const buildings = new Map(Object.entries(file.buildings).map(([k, v]) => [Number(k), v]));
        const groupsThere = new Map(Object.entries(file.groups ?? {}));
        const sel = pickSelection(buildings, groupsThere, null, fid);
        return sel ? (sel.group ?? linkReference(buildOsmIndex(buildings), buildings, sel.fid, groupsThere)) : null;
      });
      return;
    }
    const fid = hit?.fid ?? null;
    log('pick', fid, `${(performance.now() - t).toFixed(2)} ms`);
    if (trails) {
      // The nearer hit wins; a line within 8 px wins over the terrain (trails.md section 9).
      const rect = canvas.getBoundingClientRect();
      const lh = trails.pick(clientX - rect.left, clientY - rect.top, cam.camera, rect.width, rect.height, terrainMeshes(town));
      if (lh) {
        const lineDepth = lh.point.clone().sub(raycaster.ray.origin).dot(raycaster.ray.direction);
        if (!hit || lineDepth <= hit.distance + 1) {
          selectRoute(stepRoute(lh.line.routes, state.route ?? null));
          if (state.route) frameRoute(state.route);
          return;
        }
      }
    }
    const sel = fid === null ? null : pickSelection(town.buildings, groups, state.selected === null ? null : { fid: state.selected, group: state.group ?? null }, fid);
    if (!sel) selectRoute(null);
    select(sel?.fid ?? null, true, sel?.group ?? null);
  }

  /** A searched street: the view goes to its middle and shows most of it; its line lies on the ground for a few seconds. */
  function openStreet(i: number): void {
    select(null);
    selectRoute(null);
    const { box: [x0, z0, x1, z1] } = streets.extent(i);
    const b = (cam.view.bearing * Math.PI) / 180;
    const across = Math.abs((x1 - x0) * Math.cos(b)) + Math.abs((z1 - z0) * Math.sin(b));
    const along = (Math.abs((x1 - x0) * Math.sin(b)) + Math.abs((z1 - z0) * Math.cos(b))) * Math.sin((cam.view.tilt * Math.PI) / 180);
    const free = freeArea();
    const mpp = Math.max(across / (0.8 * (free.right - free.left)), along / (0.7 * (free.bottom - free.top)), 300 / (free.bottom - free.top));
    cam.animateTo({ cx: (x0 + x1) / 2, cz: (z0 + z1) / 2, zoom: (cam.view.zoom * cam.metresPerPixel()) / mpp }, 700);
    streets.highlight(i);
  }

  const searchCtl = createSearch({ // brief 82
    streets: { load: () => streets.load(), list: () => streets.list(), open: openStreet },
    buildings: town.buildings,
    groups,
    info: infoCard,
    layers: layersCtl,
    views: m.views ?? [],
    openView: (i) => {
      select(null);
      const v = m.views![i]!;
      cam.animateTo({ bearing: v.bearing, tilt: v.tilt, zoom: v.zoom, cx: v.cx, cz: v.cz }, 700);
    },
    openBuilding: (fid, group, row) => {
      layersCtl.revealRow(row ?? null);      // brief 91: a `within` feature opens its row on the card
      const at = town.buildings.get(fid)?.centroid;
      if (at) cam.set({ cx: at[0], cz: at[1] });
      // a far view (a large area) shows only the overview: zoom in until the tile of the building loads (mpp is inversely proportional to zoom)
      if (at && town.manifest.tiles && cam.metresPerPixel() > LOAD_MPP * 0.8) cam.set({ zoom: (cam.view.zoom * cam.metresPerPixel()) / (LOAD_MPP * 0.8) });
      select(fid, true, group);
    },
    openPin: (hit) => {
      cam.set({ cx: hit.feature.xz[0], cz: hit.feature.xz[1] });
      select(null);
      layersCtl.showPin($('pincard'), hit);
    },
  });

  // ---- joined scenes (brief 117) ----
  joined = createJoined({
    root, id: townId, manifest: m, scene, renderer, cam, extent, requestRender, log,
    load: loadNeighbour,
    freeArea: () => {
      const free = freeArea();
      // the other cards and the message of a slow photo cover the map too
      for (const id of ['route-card', 'pincard', 'join-wait']) {
        const r = $(id).getBoundingClientRect();
        if (!r.height) continue;
        if (id === 'join-wait') free.top = Math.max(free.top, r.bottom);
        else if (phoneLayout.matches) free.bottom = Math.min(free.bottom, r.top);
        else free.left = Math.max(free.left, r.right + 8);
      }
      return free;
    },
    aerial: town.aerial,
    neighbourLoaded: (n) => {
      neighbours.push(n);
      neighbourJoined(n);
    },
    tilesChanged: () => {
      renderer.shadowMap.needsUpdate = true;
      requestRender();
    },
    // behind the still of a change, the plan does not wait: the still holds until these tiles are in
    replan: () => (arrival && document.getElementById('join-still') ? settleView() : scheduleSettle()),
    clearSelection: () => {
      select(null);
      selectRoute(null);
    },
    list: () => menuReady.then(() => relatedState?.list ?? []),
    state: currentState,
    view: () => {
      const g = viewGround();
      return [g.x0, g.z0, g.x1, g.z1];
    },
    // a change reloads the page: an open card, window or menu would be lost
    blocked: () => state.selected !== null || !!state.route || !!placer || ['pincard', 'photocard', 'panel', 'town-menu', 'layers', 'display', 'trail-list', 'search'].some((id) => document.getElementById(id)?.hidden === false),
    renderNow: () => {
      joined?.frame();
      renderer.render(scene, cam.camera);
    },
    groundHeight: (meshes, x, z) => heightOn(meshes, x, z, 10_000, NaN),
    // a second photo can take 100 to 180 MB of graphics memory: not on a touch device (no real phone was measured)
    photoOn: () => orthoReady && !window.matchMedia('(pointer: coarse)').matches,
  });

  // ---- go ----
  resize();
  window.addEventListener('resize', resize);
  window.addEventListener('hashchange', () => {
    const h = openingState(location.hash, m.default_layers, !!m.files.ortho, readPrefs());
    if (h.town && h.town !== townId) {
      location.reload();
      return;
    }
    endFirstView();
    layersCtl.setOn(h.layers ?? []);
    photosCtl.setOn(!!h.layers?.includes('photos'), false);
    if (streets.has) applyStreets(!!h.streetsOn);
    cam.set({ bearing: h.bearing ?? cam.view.bearing, tilt: h.tilt ?? cam.view.tilt, zoom: h.zoom ?? cam.view.zoom, cx: h.cx ?? cam.view.cx, cz: h.cz ?? cam.view.cz });
    setOverlayState(h.overlay ?? 'none');
    applyLook(h.look ?? 'normal');
    if (trails) {
      for (const l of LAYERS) if (layerBoxes.has(l.key)) applyLayer(l.key, !(h.layersOff ?? []).includes(l.key));
      applyWinter(!!h.winter);
      fxLevel.contours = h.fx?.contours ?? 100;
      fxLevel.ortho = h.fx?.ortho ?? 100;
      fxLevel.relief = h.fx?.relief || 100;
      reliefBox.checked = h.fx?.relief !== 0;
      fxLevel.orthoSat = h.fx?.orthoSat ?? ORTHO_SAT_DEFAULT;
      orthoRoofBox.checked = h.fx?.orthoRoof !== false;
      applyContours(!!h.contours);
      void applyOrtho(!!h.ortho && !!m.files.ortho);
      if (tracks) applyTracks(!!h.tracks);
    } else if (m.files.ortho) {
      fxLevel.ortho = h.fx?.ortho ?? 100;
      fxLevel.orthoSat = h.fx?.orthoSat ?? ORTHO_SAT_DEFAULT;
      void applyOrtho(!!h.ortho);
    }
    for (const k of ['roof', 'trees', 'green'] as AerialOff[]) if (town.aerial.has[k]) applyAerial(k, !(h.off ?? []).includes(k));
    if (selectFromLink(h)) toast(NOT_FOUND, 4500);
    photosCtl.openLink(h.photo, h.cx === undefined);
  });
  // Brief 122: take over a drag that started behind the still, before this page listened (index.html records it).
  const early = (window as unknown as { __early?: { id: number | null; x: number; y: number; dx: number; dy: number; on: (e: Event) => void } }).__early;
  if (early) {
    for (const t of ['pointerdown', 'pointermove', 'pointerup', 'pointercancel']) window.removeEventListener(t, early.on, true);
    if (early.dx || early.dy) cam.panByPixels(early.dx, early.dy);
    if (early.id !== null) {
      pointers.set(early.id, { x: early.x, y: early.y });
      travel = 99; // no click at its end
      multi = false;
      mode = 'pan';
      samples = [];
      try {
        canvas.setPointerCapture(early.id);
      } catch {
        pointers.delete(early.id); // the pointer is gone
      }
    }
    Object.assign(state, { cx: cam.view.cx, cz: cam.view.cz });
  }
  await joined.reach(state.cx, state.cz);
  if (town.tiles) {
    // First view: the overview is on screen already. Wait for the tile under the view centre and the tile of a linked
    // building; the other tiles stream in afterwards.
    const need = new Set<string>();
    const here = town.tiles.tileAt(state.cx, state.cz);
    if (here && cam.metresPerPixel() <= LOAD_MPP) need.add(here); // from afar the overview is the first view
    const linked = resolveLink(osmIndex, town.buildings, groups, initial);
    const linkedTile = linked === null ? null : town.buildings.get(linked.fid)?.tile;
    if (linkedTile) need.add(linkedTile);
    await town.tiles.ensure([...need]);
    town.tiles.onLoad = onTilesChanged;
    town.tiles.onPhoto = requestRender;
    town.tiles.onFail = (id) => {
      log('tile failed for good', id);
      toastAction('Unele detalii ale hărții nu s-au încărcat.', 'Reîncearcă', () => {
        town.tiles?.retryFailed();
        settleView();
      });
    };
    town.tiles.onUnload = onTilesChanged;
    fitShadow(state.cx, state.cz, 520);
  }
  setOverlayState(state.overlay);
  if (state.look !== 'normal') applyLook(state.look!);
  if (selectFromLink(initial, true)) notice = notice ? `${notice} ${NOT_FOUND}` : NOT_FOUND;
  if (initial.layers?.includes('photos')) photosCtl.setOn(true, false);
  photosCtl.openLink(initial.photo, !linkHasCamera);      // waits for photos.json
  renderer.shadowMap.needsUpdate = true;
  cam.set({}); // apply the restored view and write the hash
  renderer.render(scene, cam.camera);
  loadMs = performance.now() - t0;
  if (arrival) {
    endFirstView();
    settleView();
  } else if (town.tiles) {
    scheduleSettle(); // the tiles that the first screen shows load now (within the first-view budget)
    armFirstView();
  } else firstViewTimer = window.setTimeout(endFirstView, FIRST_VIEW_IDLE_MS); // schema 1: no tiles to wait for; info.json and layers.json load after the idle wait
  // The first render also draws the shadow map once. Later renders reuse it.
  const firstFrame = { calls: renderer.info.render.calls, triangles: renderer.info.render.triangles };
  $('loading').hidden = true;
  if (notice) toast(notice, 4500);

  // Brief P03: the placement tool of historical photos. `?place=photos` in the page address loads it; without it, no code of the tool loads.
  let placer: { click: (x: number, y: number) => boolean } | null = null;
  if (new URLSearchParams(location.search).get('place') === 'photos') {
    void (async () => {
      await photosCtl.load();
      const data = photosCtl.data;
      const og = m.origin;
      if (!data || og?.lon === undefined || og.lat === undefined || og.east === undefined || og.north === undefined) {
        toast('Această localitate nu are fotografii istorice pentru plasare.', 5000);
        return;
      }
      const mod = await import('./photo-place');
      const ctl = mod.createPlacer({
        scene, canvas, townId, origin: { lon: og.lon, lat: og.lat, east: og.east, north: og.north }, photos: data,
        pick: placeHit, groundAt: (x, z, f) => groundHeightAt(town, x, z, f), requestRender: () => requestRender(),
        focus: (x, y, z, zoom) => focusPoint(x, y, z, zoom, true),
        hideLayer: () => { photosCtl.setOn(false); photosCtl.close(); },
      });
      placer = ctl;
      (window as unknown as { __town: Record<string, unknown> }).__town.place = {
        ...ctl,
        screenOf: (x: number, z: number) => ctl.screenOf(x, z, cam.camera),
      };
    })();
  }

  const quiet = (): boolean => !pending && !streets.pending() && hashTimer === 0 && settleTimer === 0 && !cam.moving && (!town.tiles || town.tiles.idle) && joined!.idle;
  const info = (): { calls: number; triangles: number; loadMs: number; frames: number } => ({
    calls: renderer.info.render.calls,
    triangles: renderer.info.render.triangles,
    loadMs,
    frames,
  });
  // Test and debug hook. It reads state, except `select`.
  (window as unknown as { __town: unknown }).__town = {
    /** Brief 117: the joined scenes; `arrivalMs` is the time from the still of the page before to the same picture here. */
    join: joined,
    arrivalMs: null as number | null,
    info,
    firstFrame,
    state: currentState,
    select,
    streets: { shown: streets.shown, stats: streets.stats, marked: streets.marked, count: () => streets.list().length, choose: streets.choose, frame: streets.frame, cover: streets.cover },
    /** Time `n` picks (raycast and id lookup, no selection) at a screen point. Returns milliseconds for each. */
    timePicks(x: number, y: number, n: number): number[] {
      const out: number[] = [];
      for (let i = 0; i < n; i++) {
        const t = performance.now();
        fidAt(x, y);
        out.push(performance.now() - t);
      }
      return out;
    },
    /** Material side of every pickable mesh (0 = front only), for the culling test. */
    pickSides: (): number[] => town.pick.map((p) => (p.mesh.material as { side: number }).side),
    get sceneTriangles(): number {
      return town.stats.triangles;
    },
    get glbBytes(): number {
      return town.stats.bytes;
    },
    screenOf,
    /** Edges made for the looks so far, and the look that is on. */
    look3d: () => ({ look: town.look, edges: town.lineEdges }),
    /** The selected pieces, the triangles of the highlight, and the triangles that those pieces have on the meshes shown now (tests: they must be equal). */
    highlight: (): { fids: number[] | null; faces: number; expected: number } => {
      const fids = selectionFids();
      const faces = highlight ? highlight.children.reduce((n, ch) => n + ((ch as Mesh).geometry.getAttribute('position').count / 3), 0) : 0;
      const expected = (fids ?? []).reduce((n, f) => n + town.pick.filter((p) => town.pickMeshes.includes(p.mesh)).reduce((m, p) => m + (p.faces.get(f)?.length ?? 0), 0), 0);
      return { fids, faces, expected };
    },
    /** 1 while the wall shader draws the windows, 0 under the source overlay (tests). */
    fxWindows: (): number => fxWindows.value,
    /** The aerial switches: what the release has and what is on (tests). */
    aerial: (): Town['aerial'] => town.aerial,
    /** The information layers (brief 81): `layers`, `on()`, `shown(id)`, `screenOfPin(id)`, `set(id, on)` (tests). */
    layers: layersCtl,
    /** The historical photos (brief P02): `data`, `markers()`, `openedId()`, `on()`, `setOn(v)` (tests). */
    photos: photosCtl,
    /** The search (brief 82): `stats`, `entries()`, `query(q)` (tests). */
    search: searchCtl,
    /** The distinct vertex colours (sRGB hex) of building `fid` on every mesh that holds it (tests). */
    vertexColours(fid: number): string[] {
      const out = new Set<string>();
      for (const p of town.pick) {
        const c = p.mesh.geometry.getAttribute('color');
        for (let v = 0; v < p.feature.count; v++) {
          if (Math.round(p.feature.getX(v)) === fid) out.add(`#${new Color().setRGB(c.getX(v), c.getY(v), c.getZ(v)).getHexString()}`);
        }
      }
      return [...out];
    },
    /** The far-view switches and what the overview carries (area scene, tests): contour lines on, and the land cover texture on the overview terrain. */
    look: (): { contours: number; cover: boolean; ortho: number; orthoBw: number; hill: number; orthoLoaded: boolean; orthoRoof: number; lean: number[] } => ({ contours: LOOK.contours.value, cover: overviewHasCover(town), ortho: LOOK.ortho.value, orthoBw: LOOK.orthoBw.value, hill: LOOK.hill.value, orthoLoaded: !!orthoLoad, orthoRoof: LOOK.orthoRoof.value, lean: [LOOK.orthoLean.value.x, LOOK.orthoLean.value.y] }),
    setLean: (x: number, z: number): void => { LOOK.orthoLean.value.set(x, z); requestRender(); },
    /** Brief 105: the tile photos that are on the ground. */
    tilePhotos: (): { id: string; width: number; height: number }[] => town.tiles?.photoList() ?? [],
    /** Tile states (schema 2), or null. */
    tiles: (): Record<string, string> | null => (town.tiles ? Object.fromEntries(town.tiles.state) : null),
    /** Cost of the trees that the viewer made for the tiles loaded so far (scene contract v2.37). */
    forest: () => ({ ...forestStats }),
    /** True when the overview pieces of tile `id` are visible (schema 2), false after the tile has loaded. */
    overviewShown: (id: string): boolean | null => town.tiles?.overviewShown(id) ?? null,
    /** Layer names of the meshes that picking sees now. */
    pickLayers: (): string[] => town.pickMeshes.map((m) => m.name || m.parent?.name || ''),
    /** True when nothing is pending: no frame, hash write, tile settle, tile load or camera animation. */
    quiet,
    /** Resolve when `quiet` holds, polling every 25 ms. */
    async tilesIdle(): Promise<void> {
      while (!quiet()) await new Promise((r) => setTimeout(r, 25));
    },
    /** Renderer memory counters and the JS heap (bytes, Chromium only), for the measuring scripts. */
    memory: (): { geometries: number; textures: number; heap: number | null } => ({
      geometries: renderer.info.memory.geometries,
      textures: renderer.info.memory.textures,
      heap: (performance as unknown as { memory?: { usedJSHeapSize: number } }).memory?.usedJSHeapSize ?? null,
    }),
    /** Area scene (tests and measurements): layer states, the selected route, labels, line batches. */
    tracks: tracks
      ? {
          on: (): boolean => tracks!.isOn(),
          kinds: (): string[] => tracks!.kindsOn(),
          pieces: (): number => tracks!.data.tracks.length,
          segments: (): number => tracks!.segments,
          /** Objects in the layer: one batch, one draw call. */
          objects: (): number => tracks!.group.children.length,
          activities: (): number => tracks!.data.activities,
          kindRows: (): number => tracksKinds.querySelectorAll('input').length,
        }
      : null,
    trails: trails
      ? {
          layers: (): Record<string, boolean> => ({ ...trails!.on }),
          winter: (): boolean => trails!.winter,
          route: (): string | null => state.route ?? null,
          labels: (): string[] => trails!.labelsShown(),
          batches: (): { name: string; visible: boolean }[] => trails!.group.children.map((c) => ({ name: c.name, visible: c.visible })),
          lineIds: (): string[] => Object.keys(trails!.data.lines),
          /** The routes that have a vertex in the view now (the legend), and the legend rows that show. */
          onScreen: (): string[] => [...trails!.routesOnScreen(cam.camera)],
          legendRows: (): number => legendUl.children.length,
          /** Screen point (client px) of the middle vertex of line `id`, or null when it is off screen. */
          screenOfLine(id: number): [number, number] | null {
            const l = trails!.data.lines[String(id)];
            if (!l) return null;
            const rect = canvas.getBoundingClientRect();
            const i = Math.floor(l.xyz.length / 6) * 3;
            const v = new Vector3(l.xyz[i]!, l.xyz[i + 1]! + (l.kind === 'lift' ? 0 : 2), l.xyz[i + 2]!).project(cam.camera);
            const x = ((v.x + 1) / 2) * rect.width;
            const y = ((1 - v.y) / 2) * rect.height;
            return x > 0 && x < rect.width && y > 0 && y < rect.height ? [rect.left + x, rect.top + y] : null;
          },
          /** Line length on screen that the terrain hides, by the distance to the occluder (measurement for the report). */
          visibility: (step = 40, biasM?: number): Record<string, number> => trails!.visibilityStats(cam.camera, terrainMeshes(town), step, biasM),
        }
      : null,
    /** Make the tile loader ask for these tiles now (tests). */
    settle: settleView,
  };
  log('ready', info());
  if (arrival?.open) document.getElementById(arrival.open)?.click(); // brief 122: the visitor asked for it on the neighbour

  if (arrival) {
    // The still goes when this page shows the same picture: the neighbour, the layers, the tiles and the photo are in.
    // A slow connection does not wait for that: after ARRIVAL_WAIT_MS the first tile and the neighbour are enough, and the map can be used while the rest comes in.
    let gone = false;
    const fade = (why: string): void => {
      if (gone) return;
      gone = true;
      const ms = Date.now() - arrival.t0;
      (window as unknown as { __town: { arrivalMs: number } }).__town.arrivalMs = ms;
      log('arrived', why, ms);
      removeStill();
    };
    for (const ev of ['pointerdown', 'wheel', 'keydown'] as const) window.addEventListener(ev, () => fade('input'), { once: true, passive: true });
    if (early && (early.id !== null || early.dx || early.dy)) requestAnimationFrame(() => fade('input'));
    setTimeout(() => fade('timeout'), 10_000);
    void joinsIn.then(async () => {
      await new Promise((r) => setTimeout(r, Math.max(0, arrival.t0 + ARRIVAL_WAIT_MS - Date.now())));
      requestRender();
      requestAnimationFrame(() => requestAnimationFrame(() => fade('map')));
    });
    void Promise.resolve(lateLoads).then(async () => {
      const same = (): boolean => quiet() && (!state.ortho || (orthoReady && !town.tiles?.photosPending));
      while (!gone && !same()) await new Promise((r) => setTimeout(r, 30));
      requestRender();
      requestAnimationFrame(() => requestAnimationFrame(() => fade('quiet')));
    });
  }

  const key = trails ? readKey(location.hash) : null;
  if (key) {
    const url = (id: string): string => `${import.meta.env.BASE_URL.replace(/\/?$/, '/')}friends/${encodeURIComponent(id)}.bin`;
    void import('./friends').then(async (mod) => {
      const { outside } = await import('./friends-data');
      const layer = new mod.FriendsLayer();
      // The first scene with lines brings the layer and its menu rows.
      const show = (group: Parameters<typeof scene.add>[0]): void => {
        scene.add(group);
        requestRender();
        if (friends) return;
        friends = layer;
        layer.menu($('trail-menu').querySelector('[data-key="winter"]')!.previousElementSibling!, requestRender);
        // The marks and the graded trails use the same colours as the counts: they start off, unless the link says which layers it wants.
        if (!initial.layersOff && !initial.layers) for (const k of ['hiking', 'bike', 'piste']) {
          const box = $('trail-menu').querySelector<HTMLInputElement>(`[data-layer="${k}"] input`);
          if (box?.checked && !box.closest('label')!.hidden) box.click();
        }
        (window as unknown as { __town: Record<string, unknown> }).__town.friends = { // tests
          segments: (): number => layer.parts.reduce((n, p) => n + p.segments.length, 0),
          drawn: (): number => layer.parts.reduce((n, p) => n + p.group.children.reduce((k, m) => k + (m as unknown as { geometry: { instanceCount: number } }).geometry.instanceCount, 0), 0),
          visible: (): boolean => layer.on,
          scenes: (): number => layer.parts.length,
        };
      };
      // A joined area scene brings its own file, when it loads. Its lines stop at the box of the open scene.
      neighbourJoined = (n) => {
        if (!n.manifest.files.routes) return;
        void mod.loadSegments(url(n.id), key, n.id).then((segments) => {
          if (segments) show(layer.add(outside(segments, boxOf(m.size_m, -n.offset[0], -n.offset[2])), n.offset, n.ground));
        });
      };
      neighbours.forEach(neighbourJoined);
      const segments = await mod.loadSegments(url(townId), key, townId);
      if (segments) show(layer.add(segments));
    }).catch(() => console.debug('friends: layer not available'));
  }
}

start().catch((e: unknown) => {
  console.error(e);
  showMessage('Ceva nu a mers', e instanceof Error ? e.message : String(e));
});
