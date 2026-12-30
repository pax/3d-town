// Brief 81, contract v2.23: information layers (`layers.json`): the "Straturi" menu, the pins, the pin card, the joined features on the building card.
// Every text goes in with `textContent`. A link comes only from `safeHttp`.
import { CanvasTexture, Float32BufferAttribute, BufferGeometry, Points, PointsMaterial, Vector2, Vector3, type PerspectiveCamera, type OrthographicCamera, type Scene } from 'three';
import { LineMaterial } from 'three/examples/jsm/lines/LineMaterial.js';
import { LineSegments2 } from 'three/examples/jsm/lines/LineSegments2.js';
import { LineSegmentsGeometry } from 'three/examples/jsm/lines/LineSegmentsGeometry.js';
import { extraUrls, loadExtras, mergeLayers, type Site } from './site';
import type { Manifest } from './types';

export interface LayerFeature {
  id: string;
  title: string;
  kind: string;
  /** Romanian label (contract v2.25). The English `kind` slug is never shown. */
  kind_label?: string;
  coord_quality: 'exact' | 'approx' | 'geocoded';
  precision_m?: number;
  fields: Record<string, string>;
  url?: string;
  lmi?: string;
  osm?: string;
  /** Scene position of the pin; for a joined feature the representative point of the building. */
  xz: [number, number];
  /** The source point of a joined feature. Not used for drawing. */
  src_xz?: [number, number];
  y: number;
  fid?: number;
  join?: 'osm' | 'lmi' | 'inside' | 'within';
  /** Polygon layers (contract v2.27): the boundary lines inside the town box, each a list of [x, y, z] in scene metres. */
  lines?: [number, number, number][][];
  /** Polygon layers: the place of the text tag, [x, y, z]. */
  label?: [number, number, number];
}
/** A layer that holds polygons (`geometry: "polygon"`, contract v2.27): the features have `lines` and an optional `label`, no point. */
export interface LayerDef {
  id: string; title: string; licence: string; credit: string; separable: boolean; count: number; features: LayerFeature[];
  geometry?: 'polygon';
  /** Polygons that hold the whole town box and have no line in it (the town's own UAT). */
  around?: { id: string; title: string; kind_label?: string }[];
}

/** The line of the layer switch for `around` ("în: Municipiul Brașov"), or ''. */
export const aroundText = (def: Pick<LayerDef, 'around'>): string => (def.around?.length ? `în: ${def.around.map((a) => a.title).join(', ')}` : '');

/** The two end points of each segment of the lines of a polygon feature, as a flat position array. */
export function lineSegments(lines: [number, number, number][][]): Float32Array {
  const n = lines.reduce((a, l) => a + Math.max(0, l.length - 1), 0);
  const out = new Float32Array(n * 6);
  let i = 0;
  for (const l of lines) {
    for (let k = 0; k + 1 < l.length; k++) {
      out.set(l[k]!, i);
      out.set(l[k + 1]!, i + 3);
      i += 6;
    }
  }
  return out;
}

/** Scene position that a polygon feature has for the search and the camera: its label, else its first vertex. */
export function anchorOf(f: Pick<LayerFeature, 'label' | 'lines'>): { xz: [number, number]; y: number } | null {
  const p = f.label ?? f.lines?.[0]?.[0];
  return p ? { xz: [p[0], p[2]], y: p[1] } : null;
}

/** One colour for each layer, by its place in `layers.json`. */
export const LAYER_COLOURS = ['#c9473d', '#2d7fd1', '#2f9e6b', '#e8962b', '#8a4fbf', '#14919b', '#b5578a', '#6b7a1f', '#a65e2e', '#c9a400', '#44546a', '#3a3fa8', '#d02fa5'];      // brief 93: 13, for the 12 layers of a town
/** A layer with more pins than this shows only the pins nearest to the view centre (measured in the report of brief 81). */
export const PIN_LIMIT = 200;
const PIN_PX = 18;
const HIT_PX = 14;
const LINE_PX = 3;

/** `u` when it is an http or https URL, else null. */
export const safeHttp = (u: string | undefined | null): string | null => (u && /^https?:\/\/[^\s]+$/i.test(u) ? u : null);

export function qualityText(f: Pick<LayerFeature, 'coord_quality' | 'precision_m'>): string {
  const base = f.coord_quality === 'exact' ? 'poziție exactă' : f.coord_quality === 'approx' ? 'poziție aproximativă' : 'poziție din adresă sau nume';
  return f.precision_m ? `${base} (cam ±${Math.round(f.precision_m)} m)` : base;
}

/** The `limit` features nearest to (cx, cz) on the ground, nearest first. All of them when there are few. */
export function nearest(features: LayerFeature[], cx: number, cz: number, limit: number): LayerFeature[] {
  if (features.length <= limit) return features;
  return features
    .map((f) => ({ f, d: (f.xz[0] - cx) ** 2 + (f.xz[1] - cz) ** 2 }))
    .sort((a, b) => a.d - b.d)
    .slice(0, limit)
    .map((e) => e.f);
}

/** Layer ids of a link that the release has, in link order. */
export const knownLayers = (ids: string[] | undefined, have: LayerDef[]): string[] => (ids ?? []).filter((id) => have.some((l) => l.id === id));

/** The features joined to the buildings `fids` by identity (`osm`, `lmi`, `inside`), by layer order then id. */
export function joinedTo(layers: LayerDef[], fids: number[]): { layer: LayerDef; feature: LayerFeature }[] {
  const set = new Set(fids);
  const out: { layer: LayerDef; feature: LayerFeature }[] = [];
  for (const layer of layers) for (const feature of layer.features) if (feature.fid !== undefined && feature.join !== 'within' && set.has(feature.fid)) out.push({ layer, feature });
  return out;
}

/**
 * The address text of a layer field, or null (brief 92). It counts only with a street (or a village) name and a house number in the first
 * part before a comma: "Str. Mureşenilor 25", "Piaţa Sfatului 15-16", "Str Bariţiu nr.26, Brașov", "Viscri 163, Bunești".
 * A town alone ("Brașov"), a street without number, a number alone ("52") and a postcode alone do not count.
 * A street named after a date ("Strada 1 Decembrie 1918") does not count: the year is no house number.
 */
export function validAddress(raw: string | undefined): string | null {
  const text = (raw ?? '').replace(/["„”“]/g, '').replace(/\s+/g, ' ').trim();
  const first = text.split(',')[0]!.trim();
  const m = /^(.*?\p{L}.*?)\s+(?:nr\.?\s*)?(\d+[A-Za-z]?(?:\s*[-/]\s*\d+[A-Za-z]?)?)$/u.exec(first);
  if (!m || !/\p{L}{3}/u.test(m[1]!)) return null;
  // A street named after a date ("Strada 1 Decembrie 1918", "Bd. 21 Decembrie 1989") has a year, not a house number.
  if (/^(1[5-9]|20)\d\d$/.test(m[2]!) && /\b(ianuarie|februarie|martie|aprilie|mai|iunie|iulie|august|septembrie|octombrie|noiembrie|decembrie)$/iu.test(m[1]!)) return null;
  return text;
}

/** Short layer names for "adresă din ..." (brief 92). Another layer uses its title. */
const SHORT_LAYER: Record<string, string> = { lmi: 'LMI', 'overture-places': 'Overture Maps' };
/** The source of an address is chosen in this layer order; others follow in file order. */
const ADDRESS_FIRST = ['lmi', 'overture-places'];

/**
 * The address of a layer feature joined to one of the buildings `fids` (brief 92). Identity joins (`osm`, `lmi`, `inside`) come before
 * `within` (marked approximate); in each class the layer order is LMI, Overture Maps, the rest. The layer switches do not matter.
 */
export function layerAddress(layers: LayerDef[], fids: number[]): { text: string; source: string; approx: boolean } | null {
  const set = new Set(fids);
  const rank = (l: LayerDef): number => { const i = ADDRESS_FIRST.indexOf(l.id); return i < 0 ? ADDRESS_FIRST.length : i; };
  const ordered = layers.map((l, i) => ({ l, i })).sort((a, b) => rank(a.l) - rank(b.l) || a.i - b.i).map((x) => x.l);
  for (const approx of [false, true]) {
    for (const layer of ordered) {
      for (const f of layer.features) {
        if (f.fid === undefined || !set.has(f.fid) || (f.join === 'within') !== approx) continue;
        const text = validAddress(f.fields['Adresă']);
        if (text) return { text, source: SHORT_LAYER[layer.id] ?? layer.title, approx };
      }
    }
  }
  return null;
}

/** Rows that one building card shows before "Arată toate" (contract v2.30). */
export const WITHIN_LIMIT = 8;

/**
 * The `within` features (a point in the outline, contract v2.30) of the buildings `fids`, for layers that are on, grouped by layer.
 * `total` counts all of them; with `all` false at most `limit` rows are kept, in layer order then id (the row `reveal` is always kept).
 */
export function withinRows(layers: LayerDef[], fids: number[], on: string[], all: boolean, reveal: string | null = null, limit = WITHIN_LIMIT): { groups: { layer: LayerDef; rows: LayerFeature[] }[]; total: number } {
  const set = new Set(fids);
  const groups: { layer: LayerDef; rows: LayerFeature[] }[] = [];
  let total = 0;
  for (const layer of layers) {
    if (!on.includes(layer.id)) continue;
    const rows = layer.features.filter((f) => f.join === 'within' && f.fid !== undefined && set.has(f.fid));
    if (rows.length) groups.push({ layer, rows });
    total += rows.length;
  }
  if (all || total <= limit) return { groups, total };
  const hasReveal = reveal !== null && groups.some((g) => g.rows.some((f) => f.id === reveal));
  let left = limit - (hasReveal ? 1 : 0);
  const kept = groups
    .map((g) => ({ layer: g.layer, rows: g.rows.filter((f) => (f.id === reveal ? hasReveal : left-- > 0)) }))
    .filter((g) => g.rows.length);
  return { groups: kept, total };
}

function el<K extends keyof HTMLElementTagNameMap>(tag: K, text?: string): HTMLElementTagNameMap[K] {
  const e = document.createElement(tag);
  if (text !== undefined) e.textContent = text;
  return e;
}

/** Layer title and the Romanian label; without a label, the layer title only (contract v2.25). */
export const kindText = (f: Pick<LayerFeature, 'kind_label'>, layer: Pick<LayerDef, 'title'>): string => (f.kind_label ? `${layer.title} · ${f.kind_label}` : layer.title);

/** Fields of the LMI register that the cards do not show (owner, 2026-12-24). The data file keeps them, and the address line of a building still uses `Adresă`. */
const LMI_HIDDEN = new Set(['Adresă', 'Datare', 'Grupa', 'Categorie', 'Tip', 'Destinație']);

/** The title, kind, fields, quality and link of one feature, as DOM. `withTitle` false: the caller made the title. */
export function featureBody(f: LayerFeature, layer: LayerDef, big: boolean): HTMLElement {
  const box = el('div');
  box.className = 'feat';
  const head = el(big ? 'h2' : 'strong', f.title);
  box.append(head);
  const addr = big && layer.id !== 'lmi' ? validAddress(f.fields['Adresă']) : null;      // brief 92: a pin card shows a valid address under the title
  if (addr) {
    const p = el('p', addr);
    p.id = 'pin-addr';
    box.append(p);
  }
  box.append(el('p', kindText(f, layer)));
  const dl = el('dl');
  for (const [k, v] of Object.entries(f.fields)) if (!(addr && k === 'Adresă') && !(layer.id === 'lmi' && LMI_HIDDEN.has(k))) dl.append(el('dt', k), el('dd', v));
  if (dl.children.length) box.append(dl);
  if (!f.lines) box.append(el('p', qualityText(f)));      // a polygon has no point quality
  const href = safeHttp(f.url);
  if (href) {
    const a = el('a', 'Mai multe informații');
    a.href = href;
    a.target = '_blank';
    a.rel = 'noopener noreferrer';
    const p = el('p');
    p.append(a);
    box.append(p);
  }
  if (big) {
    const c = el('p', layer.credit);
    c.className = 'credit';
    box.append(c);
  }
  return box;
}

function pinTexture(hollow: boolean): CanvasTexture {
  const c = document.createElement('canvas');
  c.width = c.height = 64;
  const g = c.getContext('2d')!;
  g.beginPath();
  g.arc(32, 32, 25, 0, Math.PI * 2);
  if (hollow) {
    g.lineWidth = 12;
    g.strokeStyle = '#fff';
    g.stroke();
  } else {
    g.fillStyle = '#fff';
    g.fill();
  }
  const t = new CanvasTexture(c);
  return t;
}

interface Opts {
  scene: Scene;
  camera: () => PerspectiveCamera | OrthographicCamera;
  canvas: HTMLCanvasElement;
  manifest: Manifest;
  base: string;
  /** The view centre on the ground (scene x, z). */
  centre: () => { x: number; z: number };
  requestRender: () => void;
  /** The layers that are on changed (for the link). */
  onChange: (on: string[]) => void;
  /** The layers have loaded (the card of the selected building can show joined features now). */
  onLoaded: () => void;
  /** Contract v2.72: what this site shows. The layers wait for it; the first view does not. */
  site: Promise<Site>;
  town: string;
  /** The root of the viewer: the extra layer files lie under it. */
  root: string;
  /** The extra layers that the scene shows, once, for the credit list. */
  onExtra: (added: LayerDef[]) => void;
}

interface Group {
  def: LayerDef;
  colour: string;
  on: boolean;
  solid: Points;
  hollow: Points;
  shown: LayerFeature[];
  /** Polygon layer: the boundary lines (always loaded) and the text tags. */
  lines?: LineSegments2;
  tags: { el: HTMLElement; f: LayerFeature }[];
}

export function createLayers(o: Opts) {
  const file = o.manifest.files.layers;
  let layers: LayerDef[] = [];
  const groups: Group[] = [];
  let loading: Promise<void> | null = null;
  let loaded = false;
  let site: Site | null = null;
  let extras: string[] = [];
  let rows = 0;      // the menu rows, after the load
  const known = o.site.then((s) => {
    site = s;
    extras = extraUrls(s, o.root, o.town);
  });
  const pending = new Set<string>(); // layers that a link asked for before the file loaded
  let timer = 0;
  const textures = [pinTexture(false), pinTexture(true)];
  const vec = new Vector3();
  let tagBox: HTMLElement | null = null;

  function material(colour: string, hollow: boolean): PointsMaterial {
    return new PointsMaterial({ color: colour, size: PIN_PX, sizeAttenuation: false, map: textures[hollow ? 1 : 0]!, transparent: true, alphaTest: 0.35, depthTest: false, depthWrite: false });
  }
  function makePoints(colour: string, hollow: boolean): Points {
    const p = new Points(new BufferGeometry(), material(colour, hollow));
    p.frustumCulled = false;
    p.renderOrder = 50;
    p.visible = false;
    p.name = hollow ? 'pins-hollow' : 'pins-solid';
    return p;
  }

  /** Recompute the pins that are drawn: all of a small layer, the nearest `PIN_LIMIT` of a large one. */
  function refresh(): void {
    const c = o.centre();
    for (const g of groups) {
      if (g.lines) {
        g.lines.visible = g.on;
        g.tags.forEach((t) => (t.el.hidden = !g.on));
        continue;
      }
      g.solid.visible = g.hollow.visible = g.on;
      if (!g.on) {
        g.shown = [];
        continue;
      }
      // v2.30: no circle on a building in a town; an area scene keeps it, because a hut or a shelter is a few pixels wide there
      g.shown = nearest(o.manifest.kind === 'area' ? g.def.features : g.def.features.filter((f) => f.fid === undefined), c.x, c.z, PIN_LIMIT);
      for (const [pts, hollow] of [[g.solid, false], [g.hollow, true]] as const) {
        const list = g.shown.filter((f) => (f.coord_quality === 'exact') !== hollow);
        const pos = new Float32Array(list.length * 3);
        list.forEach((f, i) => pos.set([f.xz[0], f.y + 1, f.xz[1]], i * 3));
        pts.geometry.setAttribute('position', new Float32BufferAttribute(pos, 3));
        pts.geometry.setDrawRange(0, list.length);
      }
    }
    placeTags();
    o.requestRender();
  }

  /** Put each text tag of a polygon layer that is on at its place on the screen; hide it behind the camera or off the screen. */
  function placeTags(): void {
    if (!groups.some((g) => g.on && g.tags.length)) return;
    const rect = o.canvas.getBoundingClientRect();
    const cam = o.camera();
    cam.updateMatrixWorld();
    for (const g of groups) {
      if (!g.on) continue;
      for (const t of g.tags) {
        const a = anchorOf(t.f)!;
        vec.set(a.xz[0], a.y, a.xz[1]).project(cam);
        const x = rect.left + ((vec.x + 1) / 2) * rect.width;
        const y = rect.top + ((1 - vec.y) / 2) * rect.height;
        const out = vec.z > 1 || x < rect.left || x > rect.right || y < rect.top || y > rect.bottom;
        t.el.style.visibility = out ? 'hidden' : 'visible';
        t.el.style.transform = `translate(${Math.round(x)}px, ${Math.round(y)}px) translate(-50%, -50%)`;
      }
    }
  }
  const on = (): string[] => groups.filter((g) => g.on).map((g) => g.def.id);

  function set(id: string, value: boolean): void {
    const g = groups.find((x) => x.def.id === id);
    if (!g || g.on === value) return;
    g.on = value;
    const box = document.querySelector<HTMLInputElement>(`#layers input[data-layer="${CSS.escape(id)}"]`);
    if (box) box.checked = value;
    refresh();
    o.onChange(on());
    o.onLoaded();      // the `within` rows of the building card follow the switches
  }
  /** Set all layers at once, from a link. Ids that the release lacks are ignored. Before the load, the ids wait. */
  function setOn(ids: string[]): void {
    if (!loaded) {
      ids.forEach((i) => pending.add(i));
      return;
    }
    for (const g of groups) {
      const want = ids.includes(g.def.id);
      if (g.on !== want) {
        g.on = want;
        const box = document.querySelector<HTMLInputElement>(`#layers input[data-layer="${CSS.escape(g.def.id)}"]`);
        if (box) box.checked = want;
      }
    }
    refresh();
    o.onLoaded();
  }

  function buildMenu(): void {
    const menu = document.getElementById('layers')!;
    const list = menu.querySelector('#layers-list')!;
    list.replaceChildren();
    groups.forEach((g) => {
      if (!g.def.count && !aroundText(g.def)) return;      // brief 93: a layer with nothing in this town has no menu row (a polygon layer with an "around" line keeps it)
      const label = el('label');
      const box = el('input');
      box.type = 'checkbox';
      box.dataset.layer = g.def.id;
      box.checked = g.on;
      box.addEventListener('change', () => set(g.def.id, box.checked));
      const sw = el('span');
      sw.className = 'swatch';
      sw.style.background = g.colour;
      const name = el('span', g.def.title);
      const n = el('small', g.def.geometry === 'polygon' && !g.def.count ? '' : ` ${g.def.count}`);
      name.append(n);
      const around = aroundText(g.def);
      if (around) {
        const a = el('small', around);
        a.className = 'around';
        a.style.display = 'block';
        name.append(a);
      }
      label.append(box, sw, name);
      list.append(label);
    });
    rows = list.children.length;
  }

  /** Contract v2.27: the lines of a polygon layer are one `LineSegments`; each `label` is a DOM text tag. */
  function polygonGroup(g: Group): void {
    const all = g.def.features.flatMap((f) => f.lines ?? []);
    const geo = new LineSegmentsGeometry();
    geo.setPositions(lineSegments(all));
    // Anti-flicker: the build lifts each vertex 1.5 m above the terrain, so the depth test stays on (the lines sit under the roofs)
    // and no depth offset is needed; `depthWrite` is off so that two lines never cut each other.
    // A WebGL line is 1 px wide and hard to see: `LineSegments2` draws a line 3 px wide.
    const mat = new LineMaterial({ color: g.colour, linewidth: LINE_PX, depthWrite: false, transparent: true, opacity: 0.95 });
    const size = new Vector2();
    g.lines = new LineSegments2(geo, mat);
    g.lines.onBeforeRender = (r) => mat.resolution.copy(r.getSize(size));
    g.lines.frustumCulled = false;
    g.lines.renderOrder = 40;
    g.lines.visible = false;
    g.lines.name = `lines-${g.def.id}`;
    o.scene.add(g.lines);
    if (!tagBox) {
      tagBox = document.createElement('div');
      tagBox.id = 'layer-tags';
      tagBox.style.cssText = 'position:fixed;left:0;top:0;width:0;height:0;pointer-events:none;z-index:5';
      document.body.append(tagBox);
      window.addEventListener('resize', placeTags);
    }
    for (const f of g.def.features) {
      const a = anchorOf(f);
      if (a) {      // the search and the camera read xz and y of a feature
        f.xz = a.xz;
        f.y = a.y;
      }
      if (!f.label) continue;
      const e = el('span', f.title);
      e.className = 'layer-tag';
      e.hidden = true;
      e.style.cssText = `position:absolute;left:0;top:0;white-space:nowrap;font:600 11px/1.2 system-ui,sans-serif;color:${g.colour};background:rgba(255,255,255,.82);padding:1px 5px;border-radius:8px;border:1px solid ${g.colour};`;
      tagBox.append(e);
      g.tags.push({ el: e, f });
    }
  }

  /** The release layers and the extra layers of this site (contract v2.72). A file that fails leaves the others. */
  async function loadAll(): Promise<void> {
    await known;
    if (!file && !extras.length) return;
    const own = !file ? Promise.resolve<LayerDef[]>([]) : fetch(`${o.base}/${file.path}?v=${encodeURIComponent(o.manifest.built)}`)
      .then((r) => (r.ok ? (r.json() as Promise<{ layers: LayerDef[] }>) : Promise.reject(new Error(String(r.status)))))
      .then((j) => j.layers)
      .catch((e) => {
        console.warn('layers.json:', e);
        return [];
      });
    const [release, files] = await Promise.all([own, loadExtras(extras, o.town)]);
    const merged = mergeLayers(release, site!.hide, files, o.manifest.built);
    if (merged.stale) console.warn('extra layers: made for another build of this release; their features are not joined to buildings');
    layers = merged.layers.map((x) => x.def);
    loaded = true;
    for (const { def, colour: n } of merged.layers) {
      const colour = LAYER_COLOURS[n % LAYER_COLOURS.length]!;
      const g: Group = { def, colour, on: pending.has(def.id), solid: makePoints(colour, false), hollow: makePoints(colour, true), shown: [], tags: [] };
      groups.push(g);
      if (def.geometry === 'polygon') {
        polygonGroup(g);
        continue;
      }
      o.scene.add(g.solid, g.hollow);
    }
    buildMenu();
    o.onExtra(merged.added);
    refresh();
    o.onLoaded();
  }
  function load(): Promise<void> {
    loading ??= loadAll()
      .then(() => {
        // a link key of a hidden layer goes away
        if (on().length || site!.hide.size) o.onChange(on());
      })
      .catch((e) => console.warn('layers:', e));
    return loading;
  }

  /** Called when the camera has moved: a large layer picks its nearest pins again. */
  function viewMoved(): void {
    placeTags();
    if (!groups.some((g) => g.on && g.def.features.length > PIN_LIMIT)) return;
    clearTimeout(timer);
    timer = window.setTimeout(refresh, 150);
  }

  /** The nearest visible pin within `HIT_PX` of a screen point (client px), or null. */
  function pinAt(clientX: number, clientY: number): { layer: LayerDef; feature: LayerFeature } | null {
    const rect = o.canvas.getBoundingClientRect();
    const cam = o.camera();
    let best: { layer: LayerDef; feature: LayerFeature } | null = null;
    let bestD = HIT_PX;
    for (const g of groups) {
      if (!g.on || g.lines) continue;
      for (const f of g.shown) {
        vec.set(f.xz[0], f.y + 1, f.xz[1]).project(cam);
        if (vec.z > 1) continue;
        const d = Math.hypot(rect.left + ((vec.x + 1) / 2) * rect.width - clientX, rect.top + ((1 - vec.y) / 2) * rect.height - clientY);
        if (d <= bestD) {
          bestD = d;
          best = { layer: g.def, feature: f };
        }
      }
    }
    if (best) return best;
    for (const g of groups) {      // a text tag of a polygon layer: a click inside its box
      if (!g.on) continue;
      for (const t of g.tags) {
        if (t.el.style.visibility === 'hidden') continue;
        const r = t.el.getBoundingClientRect();
        if (clientX >= r.left - 3 && clientX <= r.right + 3 && clientY >= r.top - 3 && clientY <= r.bottom + 3) return { layer: g.def, feature: t.f };
      }
    }
    return null;
  }
  /** Client px of a pin, or null (tests). */
  function screenOfPin(id: string): [number, number] | null {
    const f = layers.flatMap((l) => l.features).find((x) => x.id === id);
    if (!f || !f.xz) return null;
    const rect = o.canvas.getBoundingClientRect();
    vec.set(f.xz[0], f.y + 1, f.xz[1]).project(o.camera());
    return [rect.left + ((vec.x + 1) / 2) * rect.width, rect.top + ((1 - vec.y) / 2) * rect.height];
  }

  /** The row of a `within` feature that the search chose: it shows, open, on the next card. */
  let reveal: string | null = null;
  let showAll = false;
  let fresh = false;
  let lastKey = '';

  /** The "Straturi" parts of the building card: the features joined to `fids` by identity, then the `within` rows (contract v2.30). */
  function showJoined(card: HTMLElement, fids: number[]): void {
    card.querySelector('#card-layers')?.remove();
    card.querySelector('#card-within')?.remove();
    const key = fids.join(',');
    if (key !== lastKey) {      // another building: the short list again, and the chosen row only when the search has just set it
      if (!fresh) reveal = null;
      showAll = false;
      lastKey = key;
      fresh = false;
    }
    const rows = joinedTo(layers, fids);
    if (rows.length) {
      const d = el('details');
      d.id = 'card-layers';
      d.open = true;
      d.append(el('summary', 'Straturi de informații'));
      for (const r of rows) d.append(featureBody(r.feature, r.layer, false));
      card.append(d);
    }
    const w = withinRows(layers, fids, on(), showAll, reveal);
    if (!w.total) return;
    const part = el('section');
    part.id = 'card-within';
    part.append(el('h3', 'În această clădire (poziție aproximativă)'));
    for (const g of w.groups) {
      part.append(el('h4', g.layer.title));
      const ul = el('ul');
      for (const f of g.rows) {
        const li = el('li');
        const b = el('button', f.title);
        b.type = 'button';
        b.className = 'within-row';
        b.dataset.feature = f.id;
        b.setAttribute('aria-expanded', 'false');
        const kind = el('small', f.kind_label ?? '');
        const open = (): void => {
          const body = li.querySelector('.feat');
          if (body) {
            body.remove();
            b.setAttribute('aria-expanded', 'false');
            return;
          }
          li.append(featureBody(f, g.layer, false));
          const c = el('p', g.layer.credit);
          c.className = 'credit';
          li.lastElementChild!.append(c);
          b.setAttribute('aria-expanded', 'true');
        };
        b.addEventListener('click', open);
        li.append(b, ' ', kind);
        ul.append(li);
        if (f.id === reveal) open();
      }
      part.append(ul);
    }
    const shown = w.groups.reduce((a, g) => a + g.rows.length, 0);
    if (shown < w.total) {
      const more = el('button', `Arată toate (${w.total})`);
      more.type = 'button';
      more.className = 'within-more';
      more.addEventListener('click', () => {
        showAll = true;
        showJoined(card, fids);
      });
      part.append(more);
    }
    card.append(part);
  }

  function showPin(card: HTMLElement, hit: { layer: LayerDef; feature: LayerFeature }): void {
    const close = el('button', '×');
    close.type = 'button';
    close.id = 'pincard-close';
    close.setAttribute('aria-label', 'Închide fișa');
    close.addEventListener('click', () => (card.hidden = true));
    card.replaceChildren(close, featureBody(hit.feature, hit.layer, true));
    card.hidden = false;
  }

  return {
    /** Search chose a `within` feature: its row opens on the next building card (null: none). */
    revealRow: (id: string | null): void => {
      reveal = id;
      fresh = true;
      lastKey = '';
    },
    addressFor: (fids: number[]) => layerAddress(layers, fids),
    load, set, setOn, on, viewMoved, pinAt, showJoined, showPin, screenOfPin,
    /** The scene has a "Straturi" part for information layers. It can change when `site.json` and the layers arrive. */
    get has(): boolean {
      if (loaded && !rows && (site!.hide.size || !file)) return false;      // all layers hidden and no extra layer
      return !!file || extras.length > 0;
    },
    /** Resolves when the site is known: `has` counts the extra layers from then on. */
    known,
    get layers(): LayerDef[] { return layers; },
    shown: (id: string): number => groups.find((g) => g.def.id === id)?.shown.length ?? 0,
    refresh,
    /** Tests: is the feature `id` drawn as a pin now. */
    pinShown: (id: string): boolean => groups.some((g) => g.shown.some((f) => f.id === id)),
    /** Polygon layers (tests): the number of line segments and of visible text tags of a layer. */
    lineSegmentCount: (id: string): number => groups.find((g) => g.def.id === id)?.lines?.geometry.getAttribute('instanceStart')?.count ?? 0,
    tagCount: (id: string): number => groups.find((g) => g.def.id === id)?.tags.filter((t) => t.el.style.visibility !== 'hidden' && !t.el.hidden).length ?? 0,
  };
}
