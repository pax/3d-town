// The atlas (trial, owner 2026-12-24): one page of cards for the start page and for the place picker. Towns, areas and monuments are mixed; a better model gets a larger card.
import { FACTS, PROJECTS } from 'virtual:atlas';
import { factsLine } from './landing';
import { readProjects } from './projects';
import { relatedOf, type IndexEntry } from './related';
import { MONUMENT_AT, headOf, linksOf, nearName, partsOf, placeName, shortName } from './places';
import { buildCountry, colourOnHover, type Pin } from './country';
import { words } from './search';

/** Order and size of the cards: `w` = 2 columns, `t` = 2 rows, `b` = 2 x 2. A place that is not in the list comes at the end with a small card. `m:` = monument. */
export const PLAN: [string, ''|'w'|'t'|'b'][] = [
  ['brasov', 'b'], ['sighisoara', 't'], ['constanta-port', 'b'], ['biertan', 'b'], ['iasi', 'w'], ['fagaras', 'b'], ['cluj', 't'], ['sibiu', 'b'], ['m:castelul-bran', 'b'],
  ['suceava', 'b'], ['hunedoara', 'b'], ['bucegi-sud', 'w'], ['rasnov', 'w'], ['oradea', ''], ['timisoara', 't'], ['onesti', 't'], ['fagaras-mountains', 'w'], ['craiova', ''], ['radauti', ''], ['miercurea-ciuc', ''],
  ['sinaia', 'b'], ['prejmer', 'b'], ['piatra-neamt', 't'], ['arad', 'b'], ['saschiz', 't'], ['curtea-de-arges', 'b'], ['bistrita', 't'], ['barlad', 'w'], ['galati', 'w'], ['braila', ''], ['targu-mures', ''], ['alba-iulia', 'w'], ['piatra-craiului', 'w'], ['viscri', 'w'], ['sfantu-gheorghe', ''], ['herculane', ''],
  ['ploiesti', ''], ['baia-mare', 't'], ['buzau', 'w'], ['yogyakarta', 'b'], ['m:castelul-cantacuzino', ''], ['m:cetatea-rupea', ''], ['m:biserica-prejmer', ''], ['m:scanari', ''],
];

/** The camera of the picture on the card: the scene opens with the same view (owner, 2026-12-24). Keep it equal to the picture in `public/atlas/`. */
const CAMERA: Record<string, string> = {
  'alba-iulia': 'b=110&p=24&z=6.4&c=-8,-172',
  'arad': 'b=118&p=24&z=5.6&c=-355,0',
  'baia-mare': 'b=20&p=22&z=5.4&c=290,-466',
  'buzau': 'b=340&p=23&z=5&c=252,-445',
  'barlad': 'b=290&p=23&z=3.6&c=207,-414',
  'biertan': 'b=20&p=26&z=5&c=0,95',
  'bistrita': 'b=50&p=24&z=4.4&c=-92,-20',
  'braila': 'b=20&p=24&z=5.5&c=-165,335',
  'brasov': 'b=20&p=24&z=3.2&c=-60,60',
  'brasov-mare': 'b=300&p=24&z=0.3&c=0,-1500',
  'brasov-mtb': 'b=180&p=30&z=0.45&c=0,-1000',
  'bucegi-nord': 'b=30&p=28&z=1.6&c=100,-5150', // Râșnov and the citadel
  'bucegi-sud': 'b=300&p=22&z=0.25&c=-152,-3233',
  'calbor': 'b=110&p=23&z=4&c=38,-44',
  'cluj': 'b=20&p=24&z=3.9&c=35,-80',
  'constanta': 'b=110&p=22&z=4.2&c=415,370',
  'constanta-port': 'b=270&p=24&z=3.4&c=-1080,-5000',
  'craiova': 'b=110&p=23&z=5&c=28,-139',
  'curtea-de-arges': 'b=55&p=26&z=6.4&c=5,-825',
  'fagaras': 'b=20&p=26&z=3.2&c=230,-5',
  'fagaras-combinat': 'b=20&p=23&z=2.5&c=0,0',
  'fagaras-mountains': 'b=160&p=22&z=0.25&c=-5500,-1500',
  'galati': 'b=20&p=22&z=3.6&c=633,427',
  'herculane': 'b=60&p=30&z=2.6&c=310,-380',
  'hunedoara': 'b=290&p=23&z=3.8&c=-602,254',
  'iasi': 'b=110&p=25&z=3.6&c=60,335',
  'mamaia': 'b=200&p=24&z=1&c=650,4900',
  'mandra': 'b=20&p=23&z=3&c=0,0',
  'miercurea-ciuc': 'b=110&p=24&z=4.4&c=-85,378',
  'onesti': 'b=110&p=22&z=5&c=199,690',
  'oradea': 'b=20&p=23&z=3.4&c=-70,-135',
  'petromidia': 'b=340&p=24&z=2.4&c=-50,650',
  'piatra-craiului': 'b=310&p=22&z=0.28&c=500,-1500',
  'piatra-neamt': 'b=340&p=24&z=6&c=45,255',
  'ploiesti': 'b=20&p=23&z=4.8&c=262,-130',
  'prejmer': 'b=20&p=32&z=5.4&c=106,48',
  'poiana-brasov': 'b=20&p=24&z=0.5&c=300,-200',
  'radauti': 'b=110&p=23&z=5&c=20,42',
  'rasnov': 'b=20&p=23&z=3.4&c=290,-175',
  'saschiz': 'b=20&p=22&z=5&c=-75,30',
  'sfantu-gheorghe': 'b=20&p=24&z=4.4&c=-110,611',
  'sibiu': 'b=300&p=25&z=3.5&c=-90,-90',
  'sighisoara': 'b=200&p=22&z=3.6&c=104,6',
  'sinaia': 'b=20&p=22&z=5.4&c=-142,-590',
  'sona': 'b=20&p=23&z=3&c=0,0',
  'suceava': 'b=150&p=23&z=4.6&c=737,-5',
  'targu-mures': 'b=20&p=23&z=4.6&c=-214,155',
  'timisoara': 'b=110&p=22&z=4&c=-398,692',
  'viscri': 'b=110&p=24&z=6&c=-405,52',
  'yogyakarta': 'b=180&p=24&z=4.6&c=-540,1550',
};

/** The hash of a scene, with the view of its card. */
export const sceneHash = (id: string): string => (CAMERA[id] ? `t=${id}&${CAMERA[id]}` : `t=${id}`);

/** The miniature of a place on the country map; the mountain areas share one. */
const ICON = (key: string): string => (['bucegi-sud', 'piatra-craiului', 'fagaras-mountains'].includes(key) ? 'munte' : key.replace(':', '-'));
/** Longitude and latitude of a place. */
const placeAt = (key: string): [number, number] | undefined => FACTS[key]?.at ?? MONUMENT_AT[key];
/** The country map shows Romania only: a place abroad (Yogyakarta) has a card and no pin. */
const inRomania = ([lon, lat]: [number, number]): boolean => lon > 20 && lon < 30.2 && lat > 43.4 && lat < 48.5;
const projectHref = (townsRoot: string, id: string): string => `${townsRoot.replace(/towns\/$/, 'scene/')}#${id}${id === 'scanari' ? '' : '&m=mesh'}`;

/** The cards, with the country map as the largest one. `host` is empty (the start page and the picker use the same page). */
export function buildPlaces(host: HTMLElement, townsRoot: string, towns: IndexEntry[], current: string | null, open?: (id: string, near: boolean) => void): void {
  const map = document.createElement('div'), cards = document.createElement('div'), find = document.createElement('input');
  map.className = 'country';
  cards.className = 'atlas';
  host.replaceChildren(cards);
  const refill = buildAtlas(cards, townsRoot, towns, current, open, map);
  const has = (id: string): boolean => towns.some((t) => t.id === id);
  const here = current && (headOf(current, has) ?? current);
  const rank = new Map(PLAN.map(([id], k) => [id, k]));
  const pins: Pin[] = [...towns.filter((t) => !headOf(t.id, has)).map((t) => ({ key: t.id, name: shortName(t.id, t.name), href: `#${sceneHash(t.id)}`, ...(open ? { open: () => open(t.id, false) } : {}) })),
    ...readProjects(PROJECTS).filter((p) => MONUMENT_AT[`m:${p.id}`]).map((p) => ({ key: `m:${p.id}`, name: shortName(`m:${p.id}`, p.name), href: projectHref(townsRoot, p.id) }))]
    .flatMap((p) => { const at = placeAt(p.key); return at && inRomania(at) ? [{ ...p, icon: ICON(p.key), lon: at[0], lat: at[1], rank: rank.get(p.key) ?? 999, note: '', current: p.key === here }] : []; });
  find.type = 'search';
  find.className = 'find';
  find.placeholder = 'Caută';
  find.setAttribute('aria-label', 'Caută un loc');
  const journal = document.createElement('a'); // what is new; the credit line at the end of the page has the same link
  journal.className = 'journal';
  const nav = document.createElement('nav'); // one row: special projects | changelog | search
  journal.href = 'jurnal/';
  journal.textContent = 'Changelog';
  const special = document.createElement('a'); // the monument pages (scene/)
  special.className = 'special';
  special.href = townsRoot.replace(/towns\/$/, 'scene/');
  special.textContent = 'Proiecte speciale';
  // The filter hides the cards and dims the pins that do not match. The map stays; Enter opens the first card.
  const shown = (): HTMLElement[] => [...cards.querySelectorAll<HTMLElement>('.card:not([hidden])')];
  const apply = (): void => {
    const q = words(find.value);
    for (const c of cards.querySelectorAll<HTMLElement>('.card')) c.hidden = !matches(q, `${c.dataset.names} ${c.querySelector('.text')?.textContent ?? ''}`);
    mark();
    refill();
  };
  const mark = (): void => {
    const keys = new Set(shown().map((c) => c.dataset.town ?? `m:${c.dataset.project}`));
    for (const p of map.querySelectorAll<HTMLElement>('.pin')) p.classList.toggle('dim', !(p.dataset.pins ?? p.dataset.pin ?? '').split(' ').some((k) => keys.has(k)));
    map.classList.toggle('none', !keys.size);
  };
  find.addEventListener('input', apply);
  find.addEventListener('keydown', (e) => {
    e.stopPropagation(); // the keys of the map behind the picker
    if (e.key === 'Enter') shown()[0]?.click();
    if (e.key !== 'Escape') return;
    if (!find.value) { find.blur(); return; }
    find.value = '';
    apply();
  });
  buildCountry(map, pins, () => {
    const typing = document.activeElement === find;
    nav.append(special, journal, find);
    map.append(nav);
    if (typing) find.focus({ preventScroll: true });
    mark();
  });
}

/** True when each word of the query starts a word of the text (without diacritics). */
export const matches = (query: readonly string[], text: string): boolean => { const w = words(text); return query.every((q) => w.some((t) => t.startsWith(q))); };

/** The small links under the title of a map: the other scenes of this place, then its neighbours. */
export function sceneLinks(townsRoot: string, towns: IndexEntry[], current: string): { key: string; name: string; href: string; near: boolean }[] {
  const names = new Map([...towns.map((t) => [t.id, t.name] as const), ...readProjects(PROJECTS).map((p) => [`m:${p.id}`, p.name] as const)]);
  const { same, near } = linksOf(current, [...names.keys()], placeAt);
  const row = (key: string, isNear: boolean) => ({ key, name: (isNear ? nearName : shortName)(key, names.get(key)!), href: key.startsWith('m:') ? projectHref(townsRoot, key.slice(2)) : `#${sceneHash(key)}`, near: isNear });
  return [...same.map((k) => row(k, false)), ...near.map((k) => row(k, true))];
}

interface Cell { r: number; x: number; w: number; h: number }
/** Places each card in the first free cells, in list order. A small card next to an empty cell grows into it. If a gap stays, the last large cards become small, one more each time, until the page is full. */
export function layout(sizes: readonly (readonly [number, number])[], n: number): Cell[] {
  const attempt = (size: readonly (readonly [number, number])[]): { pos: Cell[]; gaps: number } => {
    const at = new Map<string, number>(); // "row,column" -> card
    const pos = size.map(([w, h], k): Cell => {
      for (let r = 0; ; r++) for (let x = 0; x + w <= n; x++) {
        const cells = Array.from({ length: w * h }, (_, i) => `${r + Math.floor(i / w)},${x + (i % w)}`);
        if (cells.some((q) => at.has(q))) continue;
        for (const q of cells) at.set(q, k);
        return { r, x, w, h };
      }
    });
    const rows = Math.max(0, ...pos.map((p) => p.r + p.h));
    let gaps = 0;
    for (let r = 0; r < rows; r++) for (let x = 0; x < n; x++) {
      if (at.has(`${r},${x}`)) continue;
      gaps++;
      for (const [dr, dx] of [[0, -1], [0, 1], [-1, 0], [1, 0]] as const) {
        const k = at.get(`${r + dr},${x + dx}`);
        const p = k === undefined ? undefined : pos[k]!;
        if (!p || (dr ? p.w > 1 || p.h > 2 : p.h > 1 || p.w > 2)) continue;
        if (dr) p.h++; else p.w++;
        p.r = Math.min(p.r, r);
        p.x = Math.min(p.x, x);
        at.set(`${r},${x}`, k!);
        gaps--;
        break;
      }
    }
    return { pos, gaps };
  };
  let size = sizes, best = attempt(size);
  for (let k = sizes.length - 1; k > 0 && best.gaps; k--) {
    if (sizes[k]![0] * sizes[k]![1] === 1) continue;
    size = size.map((q, i) => (i === k ? [1, 1] as const : q));
    const now = attempt(size);
    if (now.gaps < best.gaps) best = now;
  }
  return best.pos;
}

/** Fill `box`. `current`: the open scene (picker), which gets a mark; its neighbours get one too. The cards stand at once; the pictures load near the screen. */
export function buildAtlas(box: HTMLElement, townsRoot: string, towns: IndexEntry[], current: string | null, open?: (id: string, near: boolean) => void, map?: HTMLElement): () => void {
  const fill = (): void => {
    const cards = ([...box.children] as HTMLElement[]).filter((c) => !c.hidden);
    const n = Number(box.style.getPropertyValue('--n')) || 1;
    const sizes = cards.map((c): [number, number] => (c === map ? [n < 4 ? n : n === 4 ? 3 : 4, n === 1 ? 1 : n < 5 ? 2 : 3] : [n > 1 && c.matches('.w, .b') ? 2 : 1, n > 1 && c.matches('.t, .b') ? 2 : 1]));
    layout(sizes, n).forEach((p, k) => { cards[k]!.style.gridArea = `${p.r + 1} / ${p.x + 1} / span ${p.h} / span ${p.w}`; });
  };
  // The card of the old start page: at least 280 px wide, 8 to 5. The number of columns follows the window, and the cards stretch to fill it.
  let width = 0;
  const measure = (): void => {
    const w = box.clientWidth;
    if (!w || w === width) return;
    width = w;
    const n = Math.max(1, Math.floor(w / 280));
    box.style.setProperty('--n', String(n));
    box.style.setProperty('--row', `${((w / n) * 5) / 8}px`);
    box.toggleAttribute('data-one', n === 1);
    box.style.gridTemplateRows = map && n === 1 ? `${w * 0.86}px` : ''; // one column: the map is a little taller than a card
    fill();
  };
  new ResizeObserver(() => requestAnimationFrame(measure)).observe(box);
  const root = townsRoot.replace(/towns\/$/, 'scene/');
  const list = readProjects(PROJECTS);
  const has = (id: string): boolean => towns.some((t) => t.id === id) || list.some((p) => `m:${p.id}` === id);
  const here = current && (headOf(current, has) ?? current); // an open part marks the card of its place
  const names = new Map([...towns.map((t) => [t.id, t.name] as const), ...list.map((p) => [`m:${p.id}`, p.name] as const)]);
  const near = new Set(current ? [...relatedOf(towns, current), ...towns.filter((t) => t.joins?.includes(current) || towns.find((c) => c.id === current)?.joins?.includes(t.id))].map((t) => t.id) : []);
  const rank = new Map(PLAN.map(([id], k) => [id, k]));
  const size = new Map(PLAN);
  const items = [...towns.map((t) => ({ key: t.id, name: placeName(t.id, t.name), town: t.id, href: `#${sceneHash(t.id)}`, old: `${townsRoot}${t.id}/thumb.webp`, place: '' })),
    ...list.map((p) => ({ key: `m:${p.id}`, name: p.name, town: '', href: projectHref(townsRoot, p.id), old: root + p.thumb, place: p.place === p.name ? 'monument' : `monument · ${p.place}` }))]
    .filter((it) => !headOf(it.key, has)) // the parts are links under the title of their place
    .sort((a, b) => (rank.get(a.key) ?? 999) - (rank.get(b.key) ?? 999));
  const seen = new IntersectionObserver((es) => { for (const e of es) if (e.isIntersecting) { seen.unobserve(e.target); load.get(e.target)?.(); } }, { rootMargin: '400px' });
  const load = new Map<Element, () => void>();
  box.replaceChildren(...(map ? [map] : []), ...items.map((it) => {
    const a = document.createElement('a');
    a.href = it.href;
    a.className = `card ${size.get(it.key) ?? ''}`;
    a.dataset.names = names.get(it.key)!; // the full name for the filter: the card says "Constanța", the scene "Constanța — Portul"
    if (it.town) a.dataset.town = it.town; else a.dataset.project = it.key.slice(2);
    const img = document.createElement('img');
    img.alt = '';
    img.decoding = 'async';
    const text = document.createElement('span');
    text.className = 'text';
    const name = document.createElement('b');
    name.textContent = it.name;
    const facts = document.createElement('small');
    facts.textContent = it.town ? factsLine(FACTS[it.town] ?? null) : it.place;
    text.append(name, facts);
    const parts = partsOf(it.key, has);
    if (parts.length) {
      a.dataset.parts = parts.join(' ');
      const more = document.createElement('small');
      more.className = 'parts';
      more.textContent = `cu ${parts.map((k) => shortName(k, names.get(k)!)).join(', ')}`;
      text.append(more);
    }
    a.append(img, text);
    const mark = it.town && it.town === here ? 'ești aici' : near.has(it.town) ? 'în apropiere' : '';
    if (mark) {
      a.dataset.mark = mark;
      if (it.town === here) a.setAttribute('aria-current', 'true');
    }
    load.set(a, () => {
      img.onerror = () => { img.onerror = () => img.remove(); img.src = it.old; };
      img.src = `${import.meta.env.BASE_URL}atlas/${it.key.replace(':', '-')}.avif`;
    });
    seen.observe(a);
    colourOnHover(a, img, `${import.meta.env.BASE_URL}atlas/${it.key.replace(':', '-')}-c.avif`);
    if (it.town && open) a.addEventListener('click', (e) => {
      if (e.metaKey || e.ctrlKey || e.shiftKey || e.button) return;
      e.preventDefault();
      open(it.town, near.has(it.town));
    });
    return a;
  }));
  measure();
  return fill;
}
