// Brief 82: search by address and name. The index is built in the browser from files that the viewer loads anyway
// (`buildings.json`, `info.json`, `layers.json`). Every text goes in with `textContent`.
import type { Building, Group } from './types';
import { addressLine, formatAddr, poiKind, type InfoMap } from './info';
import type { LayerDef, LayerFeature } from './layers';

export type Kind = 'name' | 'street' | 'addr' | 'poi' | 'layer';
export type Target = { fid: number; group: string | null; row?: string } | { pin: { layer: LayerDef; feature: LayerFeature } } | { view: number } | { street: number };
export interface Entry { text: string; sub: string; kind: Kind; norm: string; words: string[]; target: Target }

export const MAX_RESULTS = 8;
const KIND_RANK: Record<Kind, number> = { name: 1, street: 1.5, addr: 2, poi: 3, layer: 4 };
/** The type word of a street name: "republicii" is the whole name of "Strada Republicii". */
const STREET_TYPES = new Set(['strada', 'str', 'piata', 'piateta', 'bulevardul', 'bdul', 'aleea', 'calea', 'soseaua', 'splaiul', 'drumul', 'intrarea', 'jalan']);

/** Lower case, no diacritics: "Piața", "Piaţa" and "piata" all give "piata". */
export const fold = (s: string): string => s.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase();

/** The words of a text, folded. A word is a run of letters and digits. */
export const words = (s: string): string[] => fold(s).split(/[^\p{L}\p{N}]+/u).filter(Boolean);

/** Every query word is a prefix of an entry word. A query word that starts with a digit (a house number) must equal an entry word. */
export function matches(q: string[], e: string[]): boolean {
  return q.every((w) => e.some((x) => (/^\d/.test(w) ? x === w : x.startsWith(w))));
}

export function makeEntry(text: string, sub: string, kind: Kind, target: Target): Entry {
  const w = words(text);
  return { text, sub, kind, norm: w.join(' '), words: w, target };
}

/** The best results for `query`, at most `limit`. Exact match first, then name, address, POI, layer feature; the typed words at the start, then a shorter text first. */
export function search(entries: Entry[], query: string, limit = MAX_RESULTS): Entry[] {
  const q = words(query);
  if (!q.length) return [];
  const qn = q.join(' ');
  const hits: { e: Entry; rank: number }[] = [];
  for (const e of entries) {
    if (!matches(q, e.words)) continue;
    const bare = e.kind === 'street' && STREET_TYPES.has(e.words[0]!) && e.words.slice(1).join(' ') === qn;
    hits.push({ e, rank: e.norm === qn ? 0 : bare ? 0.5 : KIND_RANK[e.kind] });
  }
  // the typed words in their order come first: "Piața Dacia 2, 120040 Buzău" before "Piața Dacia Bl.2, Buzău"
  const starts = (e: Entry): number => Number(`${e.norm} `.startsWith(/\d$/.test(qn) ? `${qn} ` : qn));
  hits.sort((a, b) => a.rank - b.rank || KIND_RANK[a.e.kind] - KIND_RANK[b.e.kind] || starts(b.e) - starts(a.e) || a.e.text.length - b.e.text.length || a.e.text.localeCompare(b.e.text, 'ro') || a.e.sub.localeCompare(b.e.sub, 'ro', { numeric: true }));
  // Every exact match stays reachable (12 buildings called "Bloc C1"): the list scrolls.
  return hits.slice(0, Math.max(limit, hits.filter((h) => h.rank === 0).length)).map((h) => h.e);
}

/** The target for a building: a piece of a group selects the group, as a click does. */
export function targetOf(fid: number, buildings: Map<number, Building>, groups: Map<string, Group>): Target | null {
  const b = buildings.get(fid);
  if (!b) return null;
  const g = b.parent ? groups.get(b.parent) : undefined;
  return g && b.parent ? { fid: g.main ?? g.top, group: b.parent } : { fid, group: null };
}
/** Where a building lies, for names that are the same: "350 m NE de centrul hărții". x is east, z is south. */
export function whereOnMap([x, z]: [number, number]): string {
  const d = Math.hypot(x, z);
  if (d < 25) return 'în centrul hărții';
  const dir = ['N', 'NE', 'E', 'SE', 'S', 'SV', 'V', 'NV'][Math.round(Math.atan2(x, -z) / (Math.PI / 4) + 8) % 8]!;
  return `${d < 1000 ? `${Math.round(d / 10) * 10} m` : `${(d / 1000).toFixed(1).replace('.', ',')} km`} ${dir} de centrul hărții`;
}
/** Names that read the same, with the same second line, get their place on the map. */
function tellApart(entries: Entry[], buildings: Map<number, Building>): void {
  const same = new Map<string, Entry[]>();
  for (const e of entries) if (e.kind === 'name') same.set(`${e.norm}|${e.sub}`, [...(same.get(`${e.norm}|${e.sub}`) ?? []), e]);
  for (const list of same.values()) {
    if (list.length < 2) continue;
    for (const e of list) {
      const at = 'fid' in e.target ? buildings.get(e.target.fid)?.centroid : undefined;
      if (at) e.sub = e.sub === 'Nume' ? whereOnMap(at) : `${e.sub} · ${whereOnMap(at)}`;
    }
  }
}
const key = (t: Target): string => ('street' in t ? `s${t.street}` : 'view' in t ? `v${t.view}` : 'pin' in t ? `p${t.pin.feature.id}` : `${t.fid}|${t.group ?? ''}`);

/** Names, addresses and POI names. `info` null: names only. */
export function buildIndex(buildings: Map<number, Building>, groups: Map<string, Group>, info: InfoMap | null): Entry[] {
  const out: Entry[] = [];
  const seen = new Set<string>();
  const add = (text: string | undefined, sub: string, kind: Kind, t: Target | null): void => {
    if (!text || !t) return;
    const k = `${kind}|${text}|${key(t)}`;
    if (seen.has(k)) return;
    seen.add(k);
    out.push(makeEntry(text, sub, kind, t));
  };
  const place = (fid: number): string => addressLine(info?.get(fid) ?? null, null) ?? 'Nume';
  for (const [fid, b] of buildings) add(b.name, place(fid), 'name', targetOf(fid, buildings, groups));
  for (const [gid, g] of groups) add(g.name ?? undefined, place(g.main ?? g.top), 'name', { fid: g.main ?? g.top, group: gid });
  if (info) {
    for (const [fid, rec] of info) {
      const t = targetOf(fid, buildings, groups);
      const name = buildings.get(fid)?.name ?? (buildings.get(fid)?.parent ? groups.get(buildings.get(fid)!.parent!)?.name : null) ?? '';
      for (const a of rec.addr ?? []) add(formatAddr(a), name || 'Adresă', 'addr', t);
      for (const p of rec.pois ?? []) add(p.name, [poiKind(p.kind), p.addr].filter(Boolean).join(' · ') || 'Punct de interes', 'poi', t);
    }
  }
  tellApart(out, buildings);
  return out;
}

/** The features of the layers that are on. A feature with a building opens the building; the others open the pin card. */
export function layerEntries(defs: LayerDef[], on: string[], buildings: Map<number, Building>, groups: Map<string, Group>): Entry[] {
  const out: Entry[] = [];
  for (const def of defs) {
    if (!on.includes(def.id)) continue;
    for (const f of def.features) {
      const bt = f.fid !== undefined ? targetOf(f.fid, buildings, groups) : null;
      const t = (bt && f.join === 'within' ? { ...bt, row: f.id } : bt) ?? { pin: { layer: def, feature: f } };      // v2.30: the card opens with this row
      out.push(makeEntry(f.title, def.title, 'layer', t));
    }
  }
  return out;
}

/** The streets (contract v2.63). Streets with the same name (two villages of an area) get their place on the map. */
export function streetEntries(streets: { name: string; lines: number[][] }[]): Entry[] {
  const count = new Map<string, number>();
  for (const s of streets) count.set(s.name, (count.get(s.name) ?? 0) + 1);
  return streets.map((s, i) => {
    const line = s.lines.reduce((a, l) => (l.length > a.length ? l : a));
    const mid = 2 * Math.floor(line.length / 4);
    return makeEntry(s.name, count.get(s.name)! > 1 ? `Stradă · ${whereOnMap([line[mid]!, line[mid + 1]!])}` : 'Stradă', 'street', { street: i });
  });
}

/** What the empty field offers: the landmark models, the tallest first, then the viewpoints of the town that are no landmark. */
export function suggestions(buildings: Map<number, Building>, groups: Map<string, Group>, views: { name: string }[]): Entry[] {
  const seen = new Set<string>();
  const marks = [...buildings].filter(([, b]) => b.kind === 'landmark' && b.name).sort((a, b) => b[1].height_m - a[1].height_m)
    .filter(([, b]) => !seen.has(fold(b.name!)) && seen.add(fold(b.name!)))
    .map(([fid, b]) => makeEntry(b.name!, 'Reper', 'name', targetOf(fid, buildings, groups)!));
  return [...marks, ...views.flatMap((v, i) => (seen.has(fold(v.name)) ? [] : [makeEntry(v.name, 'Vedere', 'layer', { view: i })]))];
}

/** Brief 153, a trial: a search field that is always visible. 1 = under the title, 2 = at the bottom centre, 0 = off. `asked` is `?bara=`, `kept` the value of the session. */
export function barVariant(asked: string | null, kept: string | null): 0 | 1 | 2 {
  const v = asked ?? kept;
  return v === '1' ? 1 : v === '2' ? 2 : 0;
}
function readBar(): 0 | 1 | 2 {
  const asked = new URLSearchParams(location.search).get('bara');
  let kept: string | null = null;
  try {
    kept = sessionStorage.getItem('bara');
    if (asked !== null) sessionStorage.setItem('bara', asked);
  } catch { /* no storage: the address alone decides */ }
  return barVariant(asked, kept);
}
/** At this width or less, no bar shows: the button stays. */
const PHONE = '(max-width: 700px)';

interface Opts {
  views: { name: string }[];
  openView: (i: number) => void;
  buildings: Map<number, Building>;
  groups: Map<string, Group>;
  info: { load: () => Promise<void>; map: () => InfoMap | null };
  layers: { load: () => Promise<void>; layers: LayerDef[]; on: () => string[] };
  openBuilding: (fid: number, group: string | null, row?: string) => void;
  openPin: (hit: { layer: LayerDef; feature: LayerFeature }) => void;
  streets: { load: () => Promise<void>; list: () => { name: string; lines: number[][] }[]; open: (i: number) => void };
}

const ICON = '<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="10.5" cy="10.5" r="6" fill="none" stroke="currentColor" stroke-width="2"/><path d="m15 15 5.5 5.5" stroke="currentColor" stroke-width="2.4" stroke-linecap="round"/></svg>';

export function createSearch(o: Opts) {
  let base: Entry[] = buildIndex(o.buildings, o.groups, null);
  let withInfo = false;
  let layerKey = '';
  let layerPart: Entry[] = [];
  let streetPart: Entry[] = [];
  const offers = suggestions(o.buildings, o.groups, o.views);
  const viewPart = offers.filter((e) => 'view' in e.target);
  const stats = { entries: base.length, buildMs: 0, lastSearchMs: 0 };

  /** Build the index again from what has loaded. Cheap to skip: it runs only when info or the layer switches changed. */
  function rebuild(): void {
    const info = o.info.map();
    const on = o.layers.on();
    const k = `${o.layers.layers.length}:${on.join(',')}`;
    if (!streetPart.length && o.streets.list().length) streetPart = streetEntries(o.streets.list());
    stats.entries = base.length + layerPart.length + streetPart.length;
    if (!(info && !withInfo) && k === layerKey) return;
    const t = performance.now();
    if (info && !withInfo) {
      base = buildIndex(o.buildings, o.groups, info);
      withInfo = true;
    }
    if (k !== layerKey) {
      layerKey = k;
      layerPart = layerEntries(o.layers.layers, on, o.buildings, o.groups);
    }
    stats.buildMs = performance.now() - t;
    stats.entries = base.length + layerPart.length + streetPart.length;
  }

  // ---- DOM ----
  const btn = document.createElement('button');
  btn.id = 'btn-search';
  btn.type = 'button';
  btn.setAttribute('aria-label', 'Caută');
  btn.setAttribute('aria-expanded', 'false');
  btn.setAttribute('aria-controls', 'search');
  btn.title = 'Caută (/)';
  btn.innerHTML = ICON; // a constant, no data
  const controls = document.getElementById('controls')!;
  controls.insertBefore(btn, document.getElementById('btn-share'));

  const box = document.createElement('section');
  box.id = 'search';
  box.hidden = true;
  box.setAttribute('aria-label', 'Căutare');
  const input = document.createElement('input');
  input.type = 'search';
  input.id = 'search-input';
  input.placeholder = 'Caută o adresă sau un nume';
  input.autocomplete = 'off';
  input.spellcheck = false;
  input.setAttribute('role', 'combobox');
  input.setAttribute('aria-controls', 'search-list');
  input.setAttribute('aria-expanded', 'false');
  input.setAttribute('aria-label', 'Caută o adresă sau un nume');
  const list = document.createElement('ul');
  list.id = 'search-list';
  list.setAttribute('role', 'listbox');
  list.hidden = true;
  box.append(input, list);
  list.addEventListener('mousedown', (ev) => ev.preventDefault()); // the scroll bar of the list keeps the focus in the field (brief 153)
  document.body.append(box);

  // ---- the bar (brief 153): the same box, field and list; it is never hidden, the list shows while the field has the focus ----
  const variant = readBar();
  const phone = variant ? window.matchMedia(PHONE) : null;
  let bar = false;

  let shown: Entry[] = [];
  let active = -1;

  function render(keep = false): void {
    const was = keep ? shown[active] : undefined; // optional data has arrived: the marked result stays marked
    rebuild(); // a layer switch can change while the field is open; rebuild() returns at once when nothing changed
    list.replaceChildren();
    const q = input.value.trim();
    shown = q ? search([...base, ...streetPart, ...layerPart, ...viewPart], q) : offers;
    if (q || shown.length) {
      if (!shown.length) {
        const li = document.createElement('li');
        li.className = 'none';
        li.textContent = 'Nimic găsit';
        list.append(li);
      }
      shown.forEach((e, i) => {
        const li = document.createElement('li');
        li.setAttribute('role', 'option');
        li.id = `search-opt-${i}`;
        const t = document.createElement('span');
        t.textContent = e.text;
        const s = document.createElement('small');
        s.textContent = e.sub;
        li.append(t, s);
        li.addEventListener('mousedown', (ev) => ev.preventDefault()); // keep the focus in the field
        li.addEventListener('click', () => choose(i));
        list.append(li);
      });
    }
    list.hidden = !q && !shown.length;
    input.setAttribute('aria-expanded', String(!list.hidden));
    const again = was ? shown.findIndex((e) => e.kind === was.kind && key(e.target) === key(was.target)) : -1;
    setActive(q && shown.length ? Math.max(again, 0) : again); // Enter in the empty field opens nothing
  }
  function setActive(i: number): void {
    active = i;
    [...list.children].forEach((li, k) => li.classList.toggle('active', k === i && shown.length > 0));
    if (i >= 0) {
      input.setAttribute('aria-activedescendant', `search-opt-${i}`);
      list.children[i]?.scrollIntoView?.({ block: 'nearest' });
    } else input.removeAttribute('aria-activedescendant');
  }
  function choose(i: number): void {
    const e = shown[i];
    if (!e) return;
    close();
    if ('street' in e.target) o.streets.open(e.target.street);
    else if ('view' in e.target) o.openView(e.target.view);
    else if ('pin' in e.target) o.openPin(e.target.pin);
    else o.openBuilding(e.target.fid, e.target.group, e.target.row);
  }

  function open(): void {
    if (bar && document.activeElement !== input) {
      input.focus(); // the focus event comes back here
      return;
    }
    box.hidden = false;
    btn.setAttribute('aria-expanded', 'true');
    input.focus();
    input.select();
    // The first open loads info and layers (they are not part of the first view). Names work at once.
    void Promise.all([o.info.load(), o.layers.load(), o.streets.load()]).then(() => {
      rebuild();
      if (!box.hidden && (!bar || document.activeElement === input)) render(true);
    });
    render();
  }
  function close(): void {
    if (bar) {
      list.hidden = true;
      input.setAttribute('aria-expanded', 'false');
      input.removeAttribute('aria-activedescendant');
    } else box.hidden = true;
    btn.setAttribute('aria-expanded', 'false');
    input.blur();
  }

  /** Change between the bar and the button's box (the width of the window decides). */
  function place(): void {
    bar = !phone!.matches;
    input.blur();
    box.classList.toggle('bar', bar);
    btn.hidden = bar;
    if (bar) document.documentElement.dataset.bara = String(variant);
    else delete document.documentElement.dataset.bara;
    // line 1 is part of the title block, so that it follows the name and the links
    (bar && variant === 1 ? document.getElementById('title')! : document.body).append(box);
    const hint = bar ? 'Caută o stradă sau un loc' : 'Caută o adresă sau un nume';
    input.placeholder = hint;
    input.setAttribute('aria-label', hint);
    if (bar) box.setAttribute('role', 'search');
    else box.removeAttribute('role');
    box.hidden = !bar;
    list.hidden = true;
    input.setAttribute('aria-expanded', 'false');
  }
  if (phone) {
    place();
    phone.addEventListener('change', place);
    input.addEventListener('focus', () => { if (bar) open(); });
    input.addEventListener('blur', () => { if (bar) close(); });
    input.addEventListener('click', () => { if (bar && list.hidden) render(); });
    // the cards sit under the title block: it is taller with the field and with the links
    const title = document.getElementById('title')!;
    new ResizeObserver(() => document.documentElement.style.setProperty('--title-bottom', `${Math.round(title.getBoundingClientRect().bottom)}px`)).observe(title);
  }

  btn.addEventListener('click', () => (bar || box.hidden ? open() : close())); // the bar hides the button; joined.ts still clicks it (brief 153)
  input.addEventListener('input', () => {
    const t = performance.now();
    render();
    stats.lastSearchMs = performance.now() - t;
  });
  input.addEventListener('keydown', (ev) => {
    ev.stopPropagation(); // the map keys (Q, E, +, arrows) must not move the view while the visitor types
    if (ev.key === 'Escape') {
      ev.preventDefault();
      close();
    } else if (ev.key === 'ArrowDown' || ev.key === 'ArrowUp') {
      ev.preventDefault();
      if (shown.length) setActive(active < 0 ? (ev.key === 'ArrowDown' ? 0 : shown.length - 1) : (active + (ev.key === 'ArrowDown' ? 1 : -1) + shown.length) % shown.length);
    } else if (ev.key === 'Enter') {
      ev.preventDefault();
      if (input.value.trim() || active >= 0) choose(Math.max(active, 0));
    }
  });
  window.addEventListener('keydown', (ev) => {
    if (ev.key !== '/' || ev.metaKey || ev.ctrlKey || ev.altKey) return;
    const t = ev.target as HTMLElement | null;
    if (t && (t.tagName === 'INPUT' || t.tagName === 'TEXTAREA' || t.isContentEditable)) return;
    if (bar && document.getElementById('panel')?.hidden === false) return; // the field lies under the information page
    ev.preventDefault();
    open();
  });
  document.addEventListener('pointerdown', (ev) => {
    if (!box.hidden && !box.contains(ev.target as Node) && !btn.contains(ev.target as Node) && (!bar || document.activeElement === input)) close();
  });
  // The list must fit above the keyboard: use the visible height, not the layout height.
  const vv = window.visualViewport;
  const fit = (): void => document.documentElement.style.setProperty('--vvh', `${vv?.height ?? window.innerHeight}px`);
  vv?.addEventListener('resize', fit);
  fit();

  return {
    open, close, stats,
    /** For tests: the entries now and one search. */
    entries: (): Entry[] => [...base, ...streetPart, ...layerPart],
    query: (q: string): Entry[] => search([...base, ...streetPart, ...layerPart], q),
  };
}
