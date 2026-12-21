// Brief P03, contract v2.34: the placement tool for historical photos (`?place=photos`). A person sets the camera point and the subject of each
// photo on the 3D scene, and exports `photo-cameras.csv`. This file loads only with `?place=photos` (dynamic import in main.ts).
// The state is kept in WGS84 (lat, lng), so that a new release with another origin does not move it. Every text goes in with `textContent`.
import { BufferGeometry, type Camera, CanvasTexture, DoubleSide, Float32BufferAttribute, Group, Line, LineBasicMaterial, Mesh, MeshBasicMaterial, Points, PointsMaterial, Vector3, type Scene } from 'three';
import { CONE_M, DEFAULT_FOV, coneArc, dateText, sortPhotos, type PhotoRec, type PhotosFile } from './photos';

// ---- WGS84 <-> scene ----

export interface Origin { lon: number; lat: number; east: number; north: number }

/** EPSG:3844 (Pulkovo 1942(58) / Stereo 70): oblique stereographic, EPSG method 9809. Only the local slope of this function is used. */
const A = 6378245.0;
const F = 1 / 298.3;
const E2 = 2 * F - F * F;
const E = Math.sqrt(E2);
const LAT0 = (46 * Math.PI) / 180;
const LON0 = (25 * Math.PI) / 180;
const K0 = 0.9996;
const rad = (d: number): number => (d * Math.PI) / 180;
const deg = (r: number): number => (r * 180) / Math.PI;
function stereo70(lonDeg: number, latDeg: number): [number, number] {
  const s0 = Math.sin(LAT0);
  const rho0 = (A * (1 - E2)) / Math.pow(1 - E2 * s0 * s0, 1.5);
  const nu0 = A / Math.sqrt(1 - E2 * s0 * s0);
  const R = Math.sqrt(rho0 * nu0);
  const n = Math.sqrt(1 + (E2 * Math.pow(Math.cos(LAT0), 4)) / (1 - E2));
  const w1 = Math.pow(((1 + s0) / (1 - s0)) * Math.pow((1 - E * s0) / (1 + E * s0), E), n);
  const sinChi0 = (w1 - 1) / (w1 + 1);
  const c = ((n + s0) * (1 - sinChi0)) / ((n - s0) * (1 + sinChi0));
  const chi0 = Math.asin((c * w1 - 1) / (c * w1 + 1));
  const phi = rad(latDeg);
  const sp = Math.sin(phi);
  const w = c * Math.pow(((1 + sp) / (1 - sp)) * Math.pow((1 - E * sp) / (1 + E * sp), E), n);
  const chi = Math.asin((w - 1) / (w + 1));
  const dl = n * (rad(lonDeg) - LON0);
  const B = 1 + Math.sin(chi) * Math.sin(chi0) + Math.cos(chi) * Math.cos(chi0) * Math.cos(dl);
  return [
    500000 + (2 * R * K0 * Math.cos(chi) * Math.sin(dl)) / B,
    500000 + (2 * R * K0 * (Math.sin(chi) * Math.cos(chi0) - Math.cos(chi) * Math.sin(chi0) * Math.cos(dl))) / B,
  ];
}

export interface Projector {
  /** Scene (x, z) to WGS84. Scene x = east, z = -north, in metres from the origin. */
  toLatLng(x: number, z: number): { lat: number; lng: number };
  /** WGS84 to scene (x, z). */
  toScene(lat: number, lng: number): [number, number];
  /** Bearing from true north, degrees 0..360, of the line between two WGS84 points. */
  trueBearing(a: { lat: number; lng: number }, b: { lat: number; lng: number }): number;
}

/** A linear conversion around the origin of the scene. The 2 x 2 matrix is the numerical slope of the Stereo 70 projection at the origin, so the
 *  grid convergence (about 0.42 degrees at Brasov) and the scale are in it. The anchor is the origin of the manifest: it holds the datum shift. */
export function createProjector(o: Origin): Projector {
  const h = 1e-5;
  const [e1, n1] = stereo70(o.lon + h, o.lat);
  const [e2, n2] = stereo70(o.lon - h, o.lat);
  const [e3, n3] = stereo70(o.lon, o.lat + h);
  const [e4, n4] = stereo70(o.lon, o.lat - h);
  const a = (e1 - e2) / (2 * h); // dE / dlon
  const b = (e3 - e4) / (2 * h); // dE / dlat
  const c = (n1 - n2) / (2 * h); // dN / dlon
  const d = (n3 - n4) / (2 * h); // dN / dlat
  const det = a * d - b * c;
  return {
    toLatLng(x, z) {
      const dE = x;
      const dN = -z;
      return { lng: o.lon + (d * dE - b * dN) / det, lat: o.lat + (-c * dE + a * dN) / det };
    },
    toScene(lat, lng) {
      const dlon = lng - o.lon;
      const dlat = lat - o.lat;
      return [a * dlon + b * dlat, -(c * dlon + d * dlat)];
    },
    trueBearing(p, q) {
      // Metres per degree on the WGS84 ellipsoid: the east side uses the prime vertical radius, the north side the meridian radius.
      const phi = rad((p.lat + q.lat) / 2);
      const w = 1 - 0.00669437999014 * Math.sin(phi) ** 2;
      const east = (q.lng - p.lng) * (6378137 / Math.sqrt(w)) * Math.cos(phi);
      const north = (q.lat - p.lat) * ((6378137 * (1 - 0.00669437999014)) / Math.pow(w, 1.5));
      return (deg(Math.atan2(east, north)) + 360) % 360;
    },
  };
}

/** Bearing in the scene (0 = north of the grid, clockwise) from one scene point to another, degrees 0..360. */
export const sceneBearing = (a: [number, number], b: [number, number]): number => (deg(Math.atan2(b[0] - a[0], -(b[1] - a[1]))) + 360) % 360;

// ---- state and CSV ----

export interface Spot { lat: number; lng: number }
export interface SubjectSpot extends Spot { osm?: string }
/** What one person set for one photo. `gone`: the building no longer exists (the subject has a point only). `dir`: a direction set by hand (true north). */
export interface Entry { cam?: Spot; sub?: SubjectSpot; gone?: boolean; dir?: number }
export type Store = Record<string, Entry>;

export const CSV_HEAD = ['Cod inventariere', 'Lat (punct fotografiere)', 'Lng (punct fotografiere)', 'Direcție (grade)', 'Lat (subiect)', 'Lng (subiect)', 'OSM (subiect)'] as const;
const r7 = (v: number): string => String(Math.round(v * 1e7) / 1e7);
const r1 = (v: number): string => String(Math.round(v * 10) / 10);

/** The bearing that goes into the CSV: from the two points when both exist, else the one set by hand; none without a camera point. */
export function exportBearing(e: Entry, p: Projector): number | null {
  if (!e.cam) return null;
  if (e.sub) return Math.round(p.trueBearing(e.cam, e.sub) * 10) / 10 % 360;
  return e.dir !== undefined ? e.dir : null;
}

export const hasValue = (e: Entry | undefined): boolean => !!e && (!!e.cam || !!e.sub);

const cell = (v: string): string => (/[;"\n\r]/.test(v) ? `"${v.replace(/"/g, '""')}"` : v);
/** `photo-cameras.csv` as the contract says: UTF-8 with a BOM, separator `;`, decimal point, a photo that has a camera point or a subject. */
export function toCsv(store: Store, p: Projector): string {
  const rows = [CSV_HEAD.join(';')];
  for (const code of Object.keys(store).sort()) {
    const e = store[code]!;
    if (!hasValue(e)) continue;
    const b = exportBearing(e, p);
    rows.push([
      code,
      e.cam ? r7(e.cam.lat) : '', e.cam ? r7(e.cam.lng) : '', b === null ? '' : r1(b),
      e.sub ? r7(e.sub.lat) : '', e.sub ? r7(e.sub.lng) : '', e.sub?.osm && !e.gone ? e.sub.osm : '',
    ].map(cell).join(';'));
  }
  return `\uFEFF${rows.join('\r\n')}\r\n`;
}

/** Split CSV text into rows of cells. The separator is `;` or `,`: the one that the header line has more of. Quotes are respected. */
export function parseCsv(text: string): string[][] {
  const t = text.replace(/^\uFEFF/, '');
  const head = t.split(/\r?\n/, 1)[0] ?? '';
  const sep = (head.match(/;/g)?.length ?? 0) >= (head.match(/,/g)?.length ?? 0) ? ';' : ',';
  const rows: string[][] = [];
  let row: string[] = [];
  let cur = '';
  let q = false;
  for (let i = 0; i < t.length; i++) {
    const ch = t[i]!;
    if (q) {
      if (ch === '"') {
        if (t[i + 1] === '"') { cur += '"'; i++; } else q = false;
      } else cur += ch;
    } else if (ch === '"') q = true;
    else if (ch === sep) { row.push(cur); cur = ''; }
    else if (ch === '\n' || ch === '\r') {
      if (ch === '\r' && t[i + 1] === '\n') i++;
      row.push(cur);
      cur = '';
      if (row.some((c) => c.trim() !== '')) rows.push(row);
      row = [];
    } else cur += ch;
  }
  row.push(cur);
  if (row.some((c) => c.trim() !== '')) rows.push(row);
  return rows;
}

const num = (s: string | undefined): number | null => {
  if (s === undefined || s.trim() === '') return null;
  const v = Number(s.trim().replace(',', '.'));
  return Number.isFinite(v) ? v : null;
};

/** The entries of a `photo-cameras.csv`. Rows with an unknown code are kept in `unknown`; a bad number is dropped and counted in `bad`. */
export function fromCsv(text: string, known: Set<string>): { store: Store; unknown: string[]; bad: number } {
  const rows = parseCsv(text);
  const head = (rows[0] ?? []).map((h) => h.trim());
  const col = (name: string): number => head.indexOf(name);
  const ci = col(CSV_HEAD[0]);
  const store: Store = {};
  const unknown: string[] = [];
  let bad = 0;
  if (ci < 0) return { store, unknown, bad: rows.length };
  for (const r of rows.slice(1)) {
    const code = (r[ci] ?? '').trim();
    if (!code) continue;
    if (!known.has(code)) { unknown.push(code); continue; }
    const g = (k: number): string | undefined => (col(CSV_HEAD[k]!) < 0 ? undefined : r[col(CSV_HEAD[k]!)]);
    const e: Entry = {};
    const pair = (la: string | undefined, ln: string | undefined): Spot | null => {
      const a = num(la);
      const b = num(ln);
      if (a === null || b === null) { if ((la ?? '').trim() || (ln ?? '').trim()) bad++; return null; }
      return { lat: a, lng: b };
    };
    const cam = pair(g(1), g(2));
    if (cam) e.cam = cam;
    const sub = pair(g(4), g(5));
    if (sub) {
      const osm = (g(6) ?? '').trim();
      e.sub = osm ? { ...sub, osm } : sub;
      if (!osm) e.gone = true;
    }
    const d = num(g(3));
    if (d !== null && cam && !sub) e.dir = d;
    if (hasValue(e)) store[code] = e;
  }
  return { store, unknown, bad };
}

// ---- the list ----

export type Filter = 'all' | 'nocam' | 'nosub';
/** A real position that the release already has: from the catalogue or the local file of this tool, never the invented one (demo). A subject taken from a linked place does not count. */
export const releaseHasCamera = (p: PhotoRec): boolean => !!p.camera && p.camera.position !== 'demo';
export const releaseHasSubject = (p: PhotoRec): boolean => !!p.subject && p.subject.position !== 'demo' && !p.subject.place;
export function listPhotos(file: PhotosFile, store: Store, filter: Filter, text: string): PhotoRec[] {
  const q = text.trim().toLowerCase();
  return sortPhotos(file.photos).filter((p) => {
    if (filter === 'nocam' && (store[p.id]?.cam || releaseHasCamera(p))) return false;
    if (filter === 'nosub' && (store[p.id]?.sub || releaseHasSubject(p))) return false;
    return !q || p.id.toLowerCase().includes(q) || p.title.toLowerCase().includes(q);
  });
}

/** The photo after `sel` in the filtered list. `sel` itself may have left the list (it was just placed): the order of the whole list decides,
 *  so that a skipped photo does not come back before the end of the list. */
export function nextPhoto(file: PhotosFile, store: Store, filter: Filter, text: string, sel: string | null): PhotoRec | null {
  const rows = listPhotos(file, store, filter, text);
  const order = new Map(sortPhotos(file.photos).map((p, i) => [p.id, i] as const));
  const at = sel === null ? -1 : order.get(sel) ?? -1;
  return rows.find((p) => order.get(p.id)! > at) ?? rows[0] ?? null;
}

// ---- the tool ----

/** What a click on the scene gives: the point (scene metres), the OSM reference of the building under it (a group: the id of the group). */
export interface Hit { x: number; y: number; z: number; osm?: string }
export interface PlacerOpts {
  scene: Scene;
  canvas: HTMLCanvasElement;
  townId: string;
  origin: Origin;
  photos: PhotosFile;
  /** The nearest building or ground point under a screen position (client px), or null. */
  pick: (clientX: number, clientY: number) => Hit | null;
  groundAt: (x: number, z: number, fallback: number) => number;
  requestRender: () => void;
  focus: (x: number, y: number, z: number, zoom: number) => void;
  /** Called when the tool opens: the layer of the catalogue positions (with invented ones) goes off. */
  hideLayer: () => void;
}

type Mode = 'cam' | 'sub' | null;
const COL_CAM = '#0a7d6b';
const COL_SUB = '#c2410c';
const LIFT = 1.2;

function el<K extends keyof HTMLElementTagNameMap>(tag: K, text?: string, cls?: string): HTMLElementTagNameMap[K] {
  const e = document.createElement(tag);
  if (text !== undefined) e.textContent = text;
  if (cls) e.className = cls;
  return e;
}
function dot(): CanvasTexture {
  const c = document.createElement('canvas');
  c.width = c.height = 64;
  const g = c.getContext('2d')!;
  g.fillStyle = '#fff';
  g.beginPath();
  g.arc(32, 32, 28, 0, Math.PI * 2);
  g.fill();
  return new CanvasTexture(c);
}

export function createPlacer(o: PlacerOpts) {
  const key = `place-photos:${o.townId}`;
  const proj = createProjector(o.origin);
  const known = new Set(o.photos.photos.map((p) => p.id));
  const byId = new Map(o.photos.photos.map((p) => [p.id, p] as const));
  let store: Store = {};
  try {
    const raw = localStorage.getItem(key);
    if (raw) store = JSON.parse(raw) as Store;
  } catch { /* a blocked or broken store: start empty */ }
  let sel: string | null = null;
  let mode: Mode = null;
  let filter: Filter = 'all';
  let text = '';
  let note = '';
  const save = (): void => {
    try { localStorage.setItem(key, JSON.stringify(store)); } catch { /* no storage: the export still works */ }
  };

  // ---- drawing ----
  const root = new Group();
  root.name = 'photo-place';
  o.scene.add(root);
  const tex = dot();
  const toScene = (s: Spot): [number, number] => proj.toScene(s.lat, s.lng);
  const ground = (x: number, z: number): number => o.groundAt(x, z, 0);
  const sceneDir = (e: Entry): number | null => {
    if (!e.cam) return null;
    if (e.sub) return sceneBearing(toScene(e.cam), toScene(e.sub));
    return e.dir !== undefined ? e.dir : null;
  };
  function pointOf(x: number, y: number, z: number, colour: string, px: number): Points {
    const g = new BufferGeometry();
    g.setAttribute('position', new Float32BufferAttribute([x, y, z], 3));
    const p = new Points(g, new PointsMaterial({ size: px, sizeAttenuation: false, color: colour, map: tex, alphaTest: 0.4, transparent: true, depthTest: false }));
    p.renderOrder = 12;
    return p;
  }
  function drawOne(code: string, strong: boolean): Group | null {
    const e = store[code];
    if (!e || !hasValue(e)) return null;
    const g = new Group();
    g.name = code;
    let cx = 0, cz = 0;
    if (e.cam) {
      [cx, cz] = toScene(e.cam);
      const b = sceneDir(e);
      if (b !== null) {
        const arc = coneArc([cx, cz], b, DEFAULT_FOV, CONE_M, 14);
        const pos: number[] = [cx, ground(cx, cz) + LIFT, cz];
        for (const [x, z] of arc) pos.push(x, ground(x, z) + LIFT, z);
        const idx: number[] = [];
        for (let i = 1; i < arc.length; i++) idx.push(0, i, i + 1);
        const fill = new BufferGeometry();
        fill.setAttribute('position', new Float32BufferAttribute(pos, 3));
        fill.setIndex(idx);
        const m = new Mesh(fill, new MeshBasicMaterial({ color: COL_CAM, transparent: true, opacity: strong ? 0.5 : 0.14, depthTest: false, depthWrite: false, side: DoubleSide }));
        m.renderOrder = 10;
        g.add(m);
        const edge = new BufferGeometry();
        edge.setAttribute('position', new Float32BufferAttribute([...pos, cx, ground(cx, cz) + LIFT, cz], 3));
        const ln = new Line(edge, new LineBasicMaterial({ color: COL_CAM, transparent: true, opacity: strong ? 1 : 0.45, depthTest: false }));
        ln.renderOrder = 11;
        g.add(ln);
      }
      g.add(pointOf(cx, ground(cx, cz) + LIFT, cz, COL_CAM, strong ? 16 : 9));
    }
    if (e.sub) {
      const [sx, sz] = toScene(e.sub);
      g.add(pointOf(sx, ground(sx, sz) + LIFT, sz, COL_SUB, strong ? 16 : 9));
      if (e.cam && strong) {
        const lg = new BufferGeometry();
        lg.setAttribute('position', new Float32BufferAttribute([cx, ground(cx, cz) + LIFT, cz, sx, ground(sx, sz) + LIFT, sz], 3));
        const ln = new Line(lg, new LineBasicMaterial({ color: COL_SUB, depthTest: false, transparent: true }));
        ln.renderOrder = 11;
        g.add(ln);
      }
    }
    return g;
  }
  function dispose(g: Group): void {
    g.traverse((c) => {
      const m = c as Mesh;
      if (m.geometry) m.geometry.dispose();
      const mat = m.material as { dispose?: () => void } | undefined;
      mat?.dispose?.();
    });
  }
  function draw(): void {
    for (const c of [...root.children]) { root.remove(c); dispose(c as Group); }
    for (const code of Object.keys(store)) {
      if (code === sel) continue;
      const g = drawOne(code, false);
      if (g) root.add(g);
    }
    if (sel) {
      const g = drawOne(sel, true);
      if (g) root.add(g);
    }
    o.requestRender();
  }

  // ---- panel ----
  const panel = el('aside', undefined, 'pp');
  panel.id = 'place-panel';
  panel.setAttribute('aria-label', 'Plasarea fotografiilor');
  const head = el('div', undefined, 'pp-head');
  head.append(el('h2', 'Plasarea fotografiilor'));
  const counts = el('p', undefined, 'pp-counts');
  const tools = el('div', undefined, 'pp-tools');
  const select = el('select');
  select.setAttribute('aria-label', 'Filtru');
  for (const [v, t] of [['all', 'Toate fotografiile'], ['nocam', 'Fără punct de fotografiere'], ['nosub', 'Fără subiect']] as const) {
    const op = el('option', t);
    op.value = v;
    select.append(op);
  }
  const search = el('input');
  search.type = 'search';
  search.placeholder = 'Caută după cod sau titlu';
  search.setAttribute('aria-label', 'Caută');
  tools.append(select, search);
  const list = el('ul', undefined, 'pp-list');
  const detail = el('div', undefined, 'pp-detail');
  const foot = el('div', undefined, 'pp-foot');
  const bExport = el('button', 'Exportă CSV');
  const bLoad = el('button', 'Încarcă CSV');
  bExport.type = bLoad.type = 'button';
  const file = el('input');
  file.type = 'file';
  file.accept = '.csv,text/csv';
  file.hidden = true;
  const msg = el('p', undefined, 'pp-msg');
  msg.setAttribute('aria-live', 'polite');
  foot.append(bExport, bLoad, file);
  panel.append(head, counts, tools, list, detail, foot, msg);
  document.body.append(panel);

  const has = (p: PhotoRec, k: 'cam' | 'sub'): boolean => (k === 'cam' ? !!store[p.id]?.cam || releaseHasCamera(p) : !!store[p.id]?.sub || releaseHasSubject(p));
  function renderCounts(): void {
    const n = o.photos.photos.length;
    const c = o.photos.photos.filter((p) => has(p, 'cam')).length;
    const s = o.photos.photos.filter((p) => has(p, 'sub')).length;
    counts.textContent = `Punct de fotografiere: ${c} din ${n}. Subiect: ${s} din ${n}.`;
  }
  function renderList(): void {
    list.replaceChildren();
    const rows = listPhotos(o.photos, store, filter, text);
    for (const p of rows) {
      const li = el('li');
      const b = el('button', undefined, 'pp-row');
      b.type = 'button';
      b.dataset.code = p.id;
      if (p.id === sel) b.setAttribute('aria-current', 'true');
      const top = el('span', undefined, 'pp-rowtop');
      top.append(el('b', p.id), el('span', dateText(p)));
      const chips = el('span', undefined, 'pp-chips');
      chips.append(el('i', 'punct', has(p, 'cam') ? 'on' : ''), el('i', 'subiect', has(p, 'sub') ? 'on' : ''));
      top.append(chips);
      b.append(top, el('span', p.title, 'pp-title'));
      b.addEventListener('click', () => choose(p.id));
      li.append(b);
      list.append(li);
    }
    if (!rows.length) list.append(el('li', 'Nicio fotografie în această listă.', 'pp-empty'));
  }
  const hint = (): string => {
    if (note) return note;
    if (mode === 'cam') return 'Apasă pe hartă, în locul unde a stat fotograful.';
    if (mode === 'sub') return 'Apasă pe clădirea sau pe locul din fotografie.';
    return sel ? 'Alege ce vrei să pui pe hartă.' : 'Alege o fotografie din listă.';
  };
  function renderDetail(): void {
    detail.replaceChildren();
    if (!sel) { detail.append(el('p', hint(), 'pp-hint')); return; }
    const p = byId.get(sel)!;
    const e = store[sel] ?? {};
    detail.append(el('h3', `${p.id}`), el('p', p.title, 'pp-dtitle'));
    const block = (k: 'cam' | 'sub', title: string): void => {
      const box = el('div', undefined, `pp-block${mode === k ? ' armed' : ''}`);
      const ok = k === 'cam' ? !!e.cam : !!e.sub;
      const rel = k === 'cam' ? releaseHasCamera(p) : releaseHasSubject(p);
      box.append(el('b', `${title}: ${ok ? 'pus' : rel ? 'în catalog' : 'lipsește'}`));
      const row = el('div', undefined, 'pp-btns');
      const set = el('button', ok ? 'Pune din nou' : 'Alege pe hartă');
      set.type = 'button';
      set.dataset.act = `set-${k}`;
      set.addEventListener('click', () => { mode = mode === k ? null : k; note = ''; refresh(false); });
      const clear = el('button', 'Șterge');
      clear.type = 'button';
      clear.dataset.act = `clear-${k}`;
      clear.disabled = !ok;
      clear.addEventListener('click', () => {
        const cur = store[sel!] ?? {};
        delete cur[k];
        if (k === 'sub') delete cur.gone;
        if (!cur.cam) delete cur.dir;
        if (hasValue(cur)) store[sel!] = cur; else delete store[sel!];
        save();
        note = '';
        refresh(true);
      });
      row.append(set, clear);
      box.append(row);
      if (k === 'sub') {
        const lab = el('label', undefined, 'pp-check');
        const cb = el('input');
        cb.type = 'checkbox';
        cb.checked = !!e.gone;
        cb.dataset.act = 'gone';
        cb.addEventListener('change', () => {
          const cur = (store[sel!] ??= {});
          if (cb.checked) cur.gone = true; else delete cur.gone;
          save();
          refresh(false);
        });
        lab.append(cb, el('span', 'clădirea nu mai există (se salvează doar punctul)'));
        box.append(lab);
      }
      if (rel && !ok) box.append(el('small', 'Catalogul are deja această valoare; valoarea lui are prioritate.'));
      detail.append(box);
    };
    block('cam', '1. Punct de fotografiere');
    block('sub', '2. Subiect');
    if (e.cam) {
      const lab = el('label', undefined, 'pp-dir');
      lab.append(el('span', 'Direcție (grade față de nord): '));
      const inp = el('input');
      inp.type = 'number';
      inp.min = '0';
      inp.max = '360';
      inp.step = '1';
      inp.dataset.act = 'dir';
      if (e.sub) {
        inp.value = String(Math.round(exportBearing(e, proj) ?? 0));
        inp.disabled = true;
        lab.title = 'Direcția rezultă din cele două puncte.';
      } else inp.value = e.dir === undefined ? '' : String(e.dir);
      inp.addEventListener('change', () => {
        const v = Number(inp.value);
        const cur = (store[sel!] ??= {});
        if (inp.value.trim() === '' || !Number.isFinite(v) || v < 0 || v > 360) delete cur.dir; else cur.dir = Math.round((v % 360) * 10) / 10;
        save();
        refresh(false);
      });
      lab.append(inp);
      detail.append(lab);
    }
    detail.append(el('p', hint(), 'pp-hint'));
    const nx = el('button', 'Următoarea fotografie din listă');
    nx.type = 'button';
    nx.addEventListener('click', () => {
      const next = nextPhoto(o.photos, store, filter, text, sel);
      if (next) choose(next.id);
    });
    detail.append(nx);
  }
  function refresh(redraw: boolean): void {
    renderCounts();
    renderList();
    renderDetail();
    if (redraw) draw();
    panel.querySelector('[aria-current]')?.scrollIntoView?.({ block: 'nearest' });
  }
  function choose(code: string): void {
    sel = code;
    const e = store[code] ?? {};
    mode = !e.cam ? 'cam' : !e.sub ? 'sub' : null;
    note = '';
    refresh(true);
    const pts = [e.cam, e.sub].filter((q): q is Spot => !!q).map(toScene);
    if (pts.length) {      // the middle of the two points; one point alone: that point
      const x = pts.reduce((a, q) => a + q[0], 0) / pts.length;
      const z = pts.reduce((a, q) => a + q[1], 0) / pts.length;
      o.focus(x, ground(x, z), z, pts.length > 1 ? 1.6 : 2.2);
    }
  }
  /** A click on the scene. Returns true when the tool used it (the viewer then selects nothing). */
  function click(cx: number, cy: number): boolean {
    if (panel.hidden) return false;
    if (!sel || !mode) return false;
    const hit = o.pick(cx, cy);
    if (!hit) { note = 'Nu am găsit niciun punct acolo. Încearcă din nou.'; renderDetail(); return true; }
    const ll = proj.toLatLng(hit.x, hit.z);
    const cur = (store[sel] ??= {});
    if (mode === 'cam') {
      cur.cam = { lat: ll.lat, lng: ll.lng };
      note = 'Punctul de fotografiere este pus.';
      mode = cur.sub ? null : 'sub';
    } else {
      const gone = !!cur.gone;
      cur.sub = hit.osm && !gone ? { lat: ll.lat, lng: ll.lng, osm: hit.osm } : { lat: ll.lat, lng: ll.lng };
      note = hit.osm && !gone ? `Subiectul este pus (${hit.osm}).` : 'Subiectul este pus ca punct.';
      mode = null;
    }
    save();
    refresh(true);
    return true;
  }

  select.addEventListener('change', () => { filter = select.value as Filter; renderList(); });
  search.addEventListener('input', () => { text = search.value; renderList(); });
  bExport.addEventListener('click', () => {
    const csv = toCsv(store, proj);
    const n = Object.values(store).filter(hasValue).length;
    const a = el('a');
    a.href = URL.createObjectURL(new Blob([csv], { type: 'text/csv;charset=utf-8' }));
    a.download = 'photo-cameras.csv';
    document.body.append(a);
    a.click();
    a.remove();
    setTimeout(() => URL.revokeObjectURL(a.href), 4000);
    msg.textContent = n ? `Exportat: ${n} fotografii, în photo-cameras.csv.` : 'Nu este nimic de exportat.';
  });
  bLoad.addEventListener('click', () => file.click());
  file.addEventListener('change', async () => {
    const f = file.files?.[0];
    if (!f) return;
    const r = fromCsv(await f.text(), known);
    Object.assign(store, r.store);
    save();
    file.value = '';
    msg.textContent = `Încărcat: ${Object.keys(r.store).length} fotografii.${r.unknown.length ? ` Cod necunoscut: ${r.unknown.length}.` : ''}${r.bad ? ` Valori greșite: ${r.bad}.` : ''}`;
    refresh(true);
  });
  window.addEventListener('keydown', (ev) => {
    if (ev.key === 'Escape' && mode && !(ev.target instanceof HTMLInputElement)) { mode = null; note = ''; renderDetail(); }
  });

  o.hideLayer();
  refresh(true);

  return {
    click,
    /** Tests and e2e. */
    state: (): Store => JSON.parse(JSON.stringify(store)) as Store,
    csv: (): string => toCsv(store, proj),
    choose,
    projector: proj,
    mode: (): Mode => mode,
    drawn: (): string[] => root.children.map((c) => c.name),
    selected: (): string | null => sel,
    /** Client px of a scene point (x, z) on the ground. */
    screenOf(x: number, z: number, camera: Camera): [number, number] {
      const v = new Vector3(x, ground(x, z), z).project(camera);
      const r = o.canvas.getBoundingClientRect();
      return [r.left + ((v.x + 1) / 2) * r.width, r.top + ((1 - v.y) / 2) * r.height];
    },
    sceneOf: (s: Spot): [number, number] => toScene(s),
  };
}
