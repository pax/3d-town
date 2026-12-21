// Index of towns: one card for each town of towns/index.json. It loads no GLB and no Three.js code.
// From 900 px wide the cards sit round an outline of Romania, each joined by a thin line to its dot (brief 96, landing-map.ts).
import { layoutMap, outlinePath, placeOf, type MapDot } from './landing-map';
interface Entry { id: string; name: string; kind?: string; tag?: string } // tag: the label of an area entry (default "zonă montană")
interface Facts { size_m?: number; stats?: { buildings?: number; selections?: number }; origin?: { lon?: unknown; lat?: unknown } }

const nf = new Intl.NumberFormat('ro-RO');

/** One line of facts from the manifest: the size of the area and the number of buildings. Only fields that exist. */
export function factsLine(m: Facts | null): string {
  if (!m) return '';
  const parts: string[] = [];
  const s = m.size_m;
  if (typeof s === 'number' && s > 0) {
    const side = s >= 1000 ? `${nf.format(s / 1000)} km` : `${nf.format(s)} m`;
    parts.push(`${side} × ${side}`);
  }
  const n = m.stats?.selections ?? m.stats?.buildings; // `selections` (v2.22): what a visitor can select; rows include context and pieces
  if (typeof n === 'number' && n > 0) parts.push(`${nf.format(n)} clădiri`);
  return parts.join(' · ');
}

async function json<T>(url: string): Promise<T | null> {
  try {
    const res = await fetch(url);
    if (!res.ok) return null;
    return (await res.json()) as T;
  } catch {
    return null;
  }
}

export async function showLanding(root: string): Promise<void> {
  const list = document.getElementById('landing-list');
  if (!list) return;
  const raw = await json<unknown>(`${root}index.json`);
  const towns = (Array.isArray(raw) ? raw : []).filter((t): t is Entry => typeof t?.id === 'string' && /^[A-Za-z0-9_-]+$/.test(t.id) && typeof t?.name === 'string');
  if (towns.length === 0) {
    const li = document.createElement('li');
    li.className = 'empty';
    li.textContent = 'Lista orașelor nu este disponibilă acum.';
    list.append(li);
    return;
  }
  const items: Item[] = [];
  const manifests = await Promise.all(towns.map((t) => json<Facts>(`${root}${t.id}/manifest.json`)));
  towns.forEach((t, i) => {
    const li = document.createElement('li');
    const a = document.createElement('a');
    a.href = `#t=${t.id}`;
    a.dataset.town = t.id;
    const pic = document.createElement('span');
    pic.className = 'pic';
    const img = document.createElement('img');
    img.alt = '';
    img.loading = 'lazy';
    img.decoding = 'async';
    img.addEventListener('error', () => img.remove()); // the placeholder (the background of .pic) stays
    img.src = `${root}${t.id}/thumb.webp`;
    pic.append(img);
    const name = document.createElement('span');
    name.className = 'name';
    name.textContent = t.name;
    const facts = document.createElement('span');
    facts.className = 'facts';
    facts.textContent = factsLine(manifests[i] ?? null);
    a.append(pic, name);
    if (t.kind === 'area') {
      const tag = document.createElement('span');
      tag.className = 'tag';
      tag.textContent = t.tag ?? 'zonă montană'; // an area that is not a mountain names itself in index.json (Mamaia: "litoral")
      a.append(tag);
    }
    a.append(facts);
    li.append(a);
    list.append(li);
    items.push({ t, li, place: placeOf(manifests[i] ?? null) });
  });
  setupMap(list, items);
}

// ---- the map (brief 96) ----
const CARD_W = 144, CARD_H = 144, GAP = 10, WIDE = '(min-width: 900px)';
interface Item { t: Entry; li: HTMLElement; place: { lon: number; lat: number } | null }
const SVG = 'http://www.w3.org/2000/svg';
const svgEl = (name: string, attrs: Record<string, string> = {}): SVGElement => {
  const e = document.createElementNS(SVG, name);
  for (const [k, v] of Object.entries(attrs)) e.setAttribute(k, v);
  return e;
};

/** The map shows from 900 px wide. The outline file is fetched on the first wide layout only. */
function setupMap(list: HTMLElement, items: Item[]): void {
  const stage = list.parentElement;
  const landing = document.getElementById('landing');
  if (!stage || !landing || typeof matchMedia !== 'function') return;
  const mq = matchMedia(WIDE);
  let rings: number[][][] | null = null;
  let outlineAsked = false;
  let raf = 0;
  const own: Element[] = []; // nodes of the map: removed when the screen turns narrow
  const unplaced = document.createElement('ul'); // places without a position stay as cards below the map
  unplaced.id = 'landing-unplaced';
  unplaced.setAttribute('aria-label', 'Alte locuri');

  const clear = () => {
    own.splice(0).forEach((n) => n.remove());
    landing.classList.remove('map');
    stage.style.height = '';
    list.style.height = '';
    for (const it of items) { it.li.style.cssText = ''; list.append(it.li); }
    unplaced.remove();
  };

  const draw = () => {
    raf = 0;
    own.splice(0).forEach((n) => n.remove());
    if (!mq.matches) { clear(); return; }
    const placed = items.filter((it) => it.place);
    if (placed.length === 0) { clear(); return; }
    landing.classList.add('map'); // first: the map mode widens the page, then the width is measured
    const W = Math.floor(stage.clientWidth);
    if (W < 600) return;
    const dots: MapDot[] = placed.map((it) => ({ id: it.t.id, lon: it.place!.lon, lat: it.place!.lat }));
    const bounds: [number, number][] = rings ? rings.flat().map(([lo, la]) => [lo, la] as [number, number]) : [];
    const L = layoutMap({ width: W, cardW: CARD_W, cardH: CARD_H, gap: GAP, dots, bounds, rows: Math.max(4, Math.floor((window.innerHeight - 70 + GAP) / (CARD_H + GAP))) });
    stage.style.height = `${Math.ceil(L.height)}px`;
    const svg = svgEl('svg', { id: 'landing-svg', width: String(W), height: String(Math.ceil(L.height)), viewBox: `0 0 ${W} ${Math.ceil(L.height)}`, 'aria-hidden': 'true' });
    if (rings) svg.append(svgEl('path', { class: 'outline', d: outlinePath(rings, L.toPx) }));
    const byId = new Map(placed.map((it) => [it.t.id, it]));
    const lines = svgEl('g'), dotsG = svgEl('g'), labels = svgEl('g');
    for (const l of L.leaders) lines.append(svgEl('line', { class: 'leader', 'data-town': l.id, x1: l.x1.toFixed(1), y1: l.y1.toFixed(1), x2: l.x2.toFixed(1), y2: l.y2.toFixed(1) }));
    for (const d of L.dots) {
      const it = byId.get(d.id)!;
      const a = svgEl('a', { href: `#t=${d.id}`, tabindex: '-1', 'data-town': d.id });
      a.append(svgEl('circle', { class: it.t.kind === 'area' ? 'dot area' : 'dot', cx: d.x.toFixed(1), cy: d.y.toFixed(1), r: '5' }));
      a.append(svgEl('circle', { class: 'hit', cx: d.x.toFixed(1), cy: d.y.toFixed(1), r: '11' }));
      dotsG.append(a);
      if (!L.dots.some((o) => o !== d && Math.hypot(o.x - d.x, o.y - d.y) < 52)) { // a name beside the dot, only where there is room
        const tx = svgEl('text', { class: 'dot-name', 'data-town': d.id, x: (d.x + 9).toFixed(1), y: (d.y + 4).toFixed(1) });
        tx.textContent = it.t.name;
        labels.append(tx);
      }
    }
    svg.append(lines, labels, dotsG);
    stage.prepend(svg);
    own.push(svg);
    // Cards. The DOM order follows the map, clockwise from the top, so that Tab walks round the ring.
    const mcx = L.map.x + L.map.w / 2, mcy = L.map.y + L.map.h / 2;
    const clock = (c: { x: number; y: number }) => (Math.atan2(c.x + CARD_W / 2 - mcx, -(c.y + CARD_H / 2 - mcy)) + 2 * Math.PI) % (2 * Math.PI);
    for (const c of [...L.cards].sort((a, b) => clock(a) - clock(b))) list.append(byId.get(c.id)!.li);
    for (const c of L.cards) {
      const li = byId.get(c.id)!.li;
      li.style.cssText = `left:${c.x.toFixed(1)}px;top:${c.y.toFixed(1)}px;width:${CARD_W}px;height:${CARD_H}px`;
    }
    const rest = items.filter((it) => !it.place);
    if (rest.length) { rest.forEach((it) => { it.li.style.cssText = ''; unplaced.append(it.li); }); stage.after(unplaced); own.push(unplaced); }
  };

  // One delegated handler: a card or a dot lights the dot, the line, the name and the card of the same place.
  const hot = (e: Event, on: boolean) => {
    const el = (e.target as Element | null)?.closest?.('#landing-list li, #landing-svg a[data-town]');
    const id = el?.matches('li') ? el.querySelector('a')?.dataset.town : el?.getAttribute('data-town');
    if (!id) return;
    stage.querySelectorAll(`[data-town="${id}"]`).forEach((n) => n.closest('li')?.classList.toggle('hot', on) ?? n.classList.toggle('hot', on));
  };
  for (const [ev, on] of [['mouseover', true], ['mouseout', false], ['focusin', true], ['focusout', false]] as const) stage.addEventListener(ev, (e) => hot(e, on));
  const schedule = () => { if (!raf) raf = requestAnimationFrame(draw); };
  const start = async () => {
    if (mq.matches && !outlineAsked) {
      outlineAsked = true;
      const o = await json<{ rings?: number[][][] }>(new URL('landing-outline.json', document.baseURI).href);
      if (o && Array.isArray(o.rings)) rings = o.rings;
    }
    schedule();
  };
  mq.addEventListener('change', () => void start());
  window.addEventListener('resize', schedule);
  void start();
}
