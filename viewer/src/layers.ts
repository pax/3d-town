// Brief 81, contract v2.23: information layers (`layers.json`): the "Straturi" menu, the pins, the pin card, the joined features on the building card.
// Every text goes in with `textContent`. A link comes only from `safeHttp`.
import { CanvasTexture, Float32BufferAttribute, BufferGeometry, Points, PointsMaterial, Vector3, type PerspectiveCamera, type OrthographicCamera, type Scene } from 'three';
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
  join?: 'osm' | 'lmi' | 'inside';
}
export interface LayerDef { id: string; title: string; licence: string; credit: string; separable: boolean; count: number; features: LayerFeature[] }

/** One colour for each layer, by its place in `layers.json`. */
export const LAYER_COLOURS = ['#c9473d', '#2d7fd1', '#2f9e6b', '#e8962b', '#8a4fbf', '#14919b', '#b5578a', '#6b7a1f'];
/** A layer with more pins than this shows only the pins nearest to the view centre (measured in the report of brief 81). */
export const PIN_LIMIT = 200;
const PIN_PX = 18;
const HIT_PX = 14;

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

/** The features joined to the buildings `fids`, by layer order then id. */
export function joinedTo(layers: LayerDef[], fids: number[]): { layer: LayerDef; feature: LayerFeature }[] {
  const set = new Set(fids);
  const out: { layer: LayerDef; feature: LayerFeature }[] = [];
  for (const layer of layers) for (const feature of layer.features) if (feature.fid !== undefined && set.has(feature.fid)) out.push({ layer, feature });
  return out;
}

function el<K extends keyof HTMLElementTagNameMap>(tag: K, text?: string): HTMLElementTagNameMap[K] {
  const e = document.createElement(tag);
  if (text !== undefined) e.textContent = text;
  return e;
}

/** Layer title and the Romanian label; without a label, the layer title only (contract v2.25). */
export const kindText = (f: Pick<LayerFeature, 'kind_label'>, layer: Pick<LayerDef, 'title'>): string => (f.kind_label ? `${layer.title} · ${f.kind_label}` : layer.title);

/** The title, kind, fields, quality and link of one feature, as DOM. `withTitle` false: the caller made the title. */
export function featureBody(f: LayerFeature, layer: LayerDef, big: boolean): HTMLElement {
  const box = el('div');
  box.className = 'feat';
  const head = el(big ? 'h2' : 'strong', f.title);
  box.append(head, el('p', kindText(f, layer)));
  const dl = el('dl');
  for (const [k, v] of Object.entries(f.fields)) dl.append(el('dt', k), el('dd', v));
  if (dl.children.length) box.append(dl);
  box.append(el('p', qualityText(f)));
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
}

interface Group {
  def: LayerDef;
  colour: string;
  on: boolean;
  solid: Points;
  hollow: Points;
  shown: LayerFeature[];
}

export function createLayers(o: Opts) {
  const file = o.manifest.files.layers;
  let layers: LayerDef[] = [];
  const groups: Group[] = [];
  let loading: Promise<void> | null = null;
  const pending = new Set<string>(); // layers that a link asked for before the file loaded
  let timer = 0;
  const textures = [pinTexture(false), pinTexture(true)];
  const vec = new Vector3();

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
      g.solid.visible = g.hollow.visible = g.on;
      if (!g.on) {
        g.shown = [];
        continue;
      }
      g.shown = nearest(g.def.features, c.x, c.z, PIN_LIMIT);
      for (const [pts, hollow] of [[g.solid, false], [g.hollow, true]] as const) {
        const list = g.shown.filter((f) => (f.coord_quality === 'exact') !== hollow);
        const pos = new Float32Array(list.length * 3);
        list.forEach((f, i) => pos.set([f.xz[0], f.y + 1, f.xz[1]], i * 3));
        pts.geometry.setAttribute('position', new Float32BufferAttribute(pos, 3));
        pts.geometry.setDrawRange(0, list.length);
      }
    }
    o.requestRender();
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
  }
  /** Set all layers at once, from a link. Ids that the release lacks are ignored. Before the load, the ids wait. */
  function setOn(ids: string[]): void {
    if (!layers.length) {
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
  }

  function buildMenu(): void {
    const menu = document.getElementById('layers')!;
    const list = menu.querySelector('#layers-list')!;
    list.replaceChildren();
    groups.forEach((g) => {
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
      const n = el('small', ` ${g.def.count}`);
      name.append(n);
      label.append(box, sw, name);
      list.append(label);
    });
  }

  function load(): Promise<void> {
    if (!file || loading) return loading ?? Promise.resolve();
    loading = fetch(`${o.base}/${file.path}?v=${encodeURIComponent(o.manifest.built)}`)
      .then((r) => (r.ok ? (r.json() as Promise<{ layers: LayerDef[] }>) : Promise.reject(new Error(String(r.status)))))
      .then((j) => {
        layers = j.layers;
        layers.forEach((def, i) => {
          const colour = LAYER_COLOURS[i % LAYER_COLOURS.length]!;
          const g: Group = { def, colour, on: pending.has(def.id), solid: makePoints(colour, false), hollow: makePoints(colour, true), shown: [] };
          groups.push(g);
          o.scene.add(g.solid, g.hollow);
        });
        buildMenu();
        refresh();
        o.onLoaded();
        if (on().length) o.onChange(on());
      })
      .catch((e) => console.warn('layers.json:', e));
    return loading;
  }

  /** Called when the camera has moved: a large layer picks its nearest pins again. */
  function viewMoved(): void {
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
      if (!g.on) continue;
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
    return best;
  }
  /** Client px of a pin, or null (tests). */
  function screenOfPin(id: string): [number, number] | null {
    const f = layers.flatMap((l) => l.features).find((x) => x.id === id);
    if (!f) return null;
    const rect = o.canvas.getBoundingClientRect();
    vec.set(f.xz[0], f.y + 1, f.xz[1]).project(o.camera());
    return [rect.left + ((vec.x + 1) / 2) * rect.width, rect.top + ((1 - vec.y) / 2) * rect.height];
  }

  /** The "Straturi" part of the building card: the features joined to `fids`. */
  function showJoined(card: HTMLElement, fids: number[]): void {
    card.querySelector('#card-layers')?.remove();
    const rows = joinedTo(layers, fids);
    if (!rows.length) return;
    const d = el('details');
    d.id = 'card-layers';
    d.open = true;
    d.append(el('summary', 'Straturi de informații'));
    for (const r of rows) d.append(featureBody(r.feature, r.layer, false));
    card.append(d);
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
    load, set, setOn, on, viewMoved, pinAt, showJoined, showPin, screenOfPin,
    has: !!file,
    get layers(): LayerDef[] { return layers; },
    shown: (id: string): number => groups.find((g) => g.def.id === id)?.shown.length ?? 0,
    refresh,
  };
}
