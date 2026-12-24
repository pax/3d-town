// The atlas (trial, owner 2026-12-24): one page of cards for the start page and for the place picker. Towns, areas and monuments are mixed; a better model gets a larger card.
import { FACTS, PROJECTS } from 'virtual:atlas';
import { factsLine } from './landing';
import { readProjects } from './projects';
import { relatedOf, type IndexEntry } from './related';

/** Order and size of the cards: `w` = 2 columns, `t` = 2 rows, `b` = 2 x 2. A place that is not in the list comes at the end with a small card. `m:` = monument. */
export const PLAN: [string, ''|'w'|'t'|'b'][] = [
  ['brasov', 'b'], ['sighisoara', 't'], ['m:cetatea-fagaras', 'b'], ['constanta-port', 'w'], ['m:biertan', 'b'], ['iasi', 'w'], ['m:cazino-constanta', 'w'], ['m:tampa', 't'],
  ['sibiu', 'b'], ['m:castelul-bran', 'b'], ['bucegi', 'w'], ['cluj', 't'], ['m:cetatea-rasnov', 'w'], ['hunedoara', 'b'], ['suceava', 'w'], ['m:cetatea-suceava', 'w'], ['oradea', ''], ['timisoara', ''], ['fagaras', 'w'], ['m:cetatuia-brasov', 'w'],
  ['onesti', 't'], ['fagaras-mountains', 'w'], ['constanta', ''], ['craiova', ''], ['radauti', ''], ['miercurea-ciuc', ''], ['sinaia', 'w'], ['barlad', 'w'], ['galati', 'w'], ['braila', ''],
  ['targu-mures', ''], ['alba-iulia', 'w'], ['piatra-craiului', 'w'], ['mamaia', ''], ['m:scanari', ''], ['rasnov', ''], ['viscri', 'w'], ['sfantu-gheorghe', ''], ['poiana-brasov', ''],
  ['brasov-trasee', ''], ['brasov-mtb', ''], ['petromidia', ''], ['herculane', ''], ['ploiesti', ''], ['baia-mare', 't'],
];

/** The camera of the picture on the card: the scene opens with the same view (owner, 2026-12-24). Keep it equal to the picture in `public/atlas/`. */
const CAMERA: Record<string, string> = {
  'alba-iulia': 'b=290&p=23&z=3&c=5,-130',
  'baia-mare': 'b=110&p=23&z=3.6&c=289,-458',
  'barlad': 'b=290&p=23&z=3.6&c=207,-414',
  'braila': 'b=110&p=23&z=5&c=117,140',
  'brasov': 'b=20&p=24&z=3.2&c=-60,60',
  'brasov-mtb': 'b=180&p=30&z=0.45&c=0,-1000',
  'brasov-trasee': 'b=300&p=24&z=0.3&c=0,-1500',
  'bucegi': 'b=300&p=22&z=0.25&c=800,-1500',
  'calbor': 'b=110&p=23&z=4&c=38,-44',
  'cluj': 'b=110&p=23&z=4&c=-17,-30',
  'constanta': 'b=110&p=22&z=4.2&c=415,370',
  'constanta-port': 'b=300&p=24&z=1.5&c=-1100,-5200',
  'craiova': 'b=110&p=23&z=5&c=28,-139',
  'fagaras': 'b=20&p=26&z=3.2&c=230,-5',
  'fagaras-combinat': 'b=20&p=23&z=2.5&c=0,0',
  'fagaras-mountains': 'b=160&p=22&z=0.25&c=-5500,-1500',
  'galati': 'b=20&p=22&z=3.6&c=633,427',
  'herculane': 'b=60&p=30&z=2.6&c=310,-380',
  'hunedoara': 'b=290&p=23&z=3.8&c=-602,254',
  'iasi': 'b=110&p=23&z=3.2&c=400,735',
  'mamaia': 'b=200&p=24&z=1&c=650,4900',
  'mandra': 'b=20&p=23&z=3&c=0,0',
  'miercurea-ciuc': 'b=110&p=24&z=4.4&c=-85,378',
  'onesti': 'b=110&p=22&z=5&c=199,690',
  'oradea': 'b=20&p=23&z=2.2&c=90,-20',
  'petromidia': 'b=340&p=24&z=2.4&c=-50,650',
  'piatra-craiului': 'b=310&p=22&z=0.28&c=500,-1500',
  'ploiesti': 'b=20&p=23&z=3&c=262,-125',
  'poiana-brasov': 'b=20&p=24&z=0.5&c=300,-200',
  'radauti': 'b=110&p=23&z=5&c=20,42',
  'rasnov': 'b=20&p=23&z=3.4&c=290,-175',
  'sfantu-gheorghe': 'b=20&p=24&z=4.4&c=-110,611',
  'sibiu': 'b=20&p=23&z=4.4&c=-130,-130',
  'sighisoara': 'b=200&p=22&z=3.6&c=104,6',
  'sinaia': 'b=20&p=22&z=3.6&c=-117,-580',
  'sona': 'b=20&p=23&z=3&c=0,0',
  'suceava': 'b=150&p=23&z=4.6&c=737,-5',
  'targu-mures': 'b=20&p=23&z=4.6&c=-214,155',
  'timisoara': 'b=200&p=22&z=4&c=-425,685',
  'viscri': 'b=20&p=23&z=5.5&c=-390,20',
};

/** The hash of a scene, with the view of its card. */
export const sceneHash = (id: string): string => (CAMERA[id] ? `t=${id}&${CAMERA[id]}` : `t=${id}`);

/** Fill `box`. `current`: the open scene (picker), which gets a mark; its neighbours get one too. The cards stand at once; the pictures load near the screen. */
export function buildAtlas(box: HTMLElement, townsRoot: string, towns: IndexEntry[], current: string | null, open?: (id: string, near: boolean) => void): void {
  /** Places each card in the first free cells, in list order. Then a small card next to an empty cell grows into it, so that no gap stays. */
  const fill = (): void => {
    const cards = [...box.children] as HTMLElement[];
    const n = Number(box.style.getPropertyValue('--n')) || 1;
    const at = new Map<string, number>(); // "row,column" -> card
    const pos = cards.map((c, k) => {
      const w = n > 1 && c.matches('.w, .b') ? 2 : 1;
      const h = n > 1 && c.matches('.t, .b') ? 2 : 1;
      for (let r = 0; ; r++) for (let x = 0; x + w <= n; x++) {
        const cells = Array.from({ length: w * h }, (_, i) => `${r + Math.floor(i / w)},${x + (i % w)}`);
        if (cells.some((q) => at.has(q))) continue;
        for (const q of cells) at.set(q, k);
        return { r, x, w, h };
      }
    });
    const rows = Math.max(0, ...pos.map((p) => p.r + p.h));
    for (let r = 0; r < rows; r++) for (let x = 0; x < n; x++) {
      if (at.has(`${r},${x}`)) continue;
      for (const [dr, dx] of [[0, -1], [0, 1], [-1, 0], [1, 0]] as const) {
        const k = at.get(`${r + dr},${x + dx}`);
        const p = k === undefined ? undefined : pos[k]!;
        if (!p || (dr ? p.w > 1 || p.h > 2 : p.h > 1 || p.w > 2)) continue;
        if (dr) p.h++; else p.w++;
        p.r = Math.min(p.r, r);
        p.x = Math.min(p.x, x);
        at.set(`${r},${x}`, k!);
        break;
      }
    }
    pos.forEach((p, k) => { cards[k]!.style.gridArea = `${p.r + 1} / ${p.x + 1} / span ${p.h} / span ${p.w}`; });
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
    fill();
  };
  new ResizeObserver(measure).observe(box);
  const root = townsRoot.replace(/towns\/$/, 'scene/');
  const list = readProjects(PROJECTS);
  const near = new Set(current ? [...relatedOf(towns, current), ...towns.filter((t) => t.joins?.includes(current) || towns.find((c) => c.id === current)?.joins?.includes(t.id))].map((t) => t.id) : []);
  const rank = new Map(PLAN.map(([id], k) => [id, k]));
  const size = new Map(PLAN);
  const items = [...towns.map((t) => ({ key: t.id, name: t.name, town: t.id, href: `#${sceneHash(t.id)}`, old: `${townsRoot}${t.id}/thumb.webp`, place: '' })),
    ...list.map((p) => ({ key: `m:${p.id}`, name: p.name, town: '', href: `${root}#${p.id}${p.id === 'scanari' ? '' : '&m=mesh'}`, old: root + p.thumb, place: p.place === p.name ? 'monument' : `monument · ${p.place}` }))]
    .sort((a, b) => (rank.get(a.key) ?? 999) - (rank.get(b.key) ?? 999));
  const seen = new IntersectionObserver((es) => { for (const e of es) if (e.isIntersecting) { seen.unobserve(e.target); load.get(e.target)?.(); } }, { rootMargin: '400px' });
  const load = new Map<Element, () => void>();
  box.replaceChildren(...items.map((it) => {
    const a = document.createElement('a');
    a.href = it.href;
    a.className = `card ${size.get(it.key) ?? ''}`;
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
    a.append(img, text);
    const mark = it.town && it.town === current ? 'ești aici' : near.has(it.town) ? 'în apropiere' : '';
    if (mark) {
      a.dataset.mark = mark;
      if (it.town === current) a.setAttribute('aria-current', 'true');
    }
    load.set(a, () => {
      img.onerror = () => { img.onerror = () => img.remove(); img.src = it.old; };
      img.src = `${import.meta.env.BASE_URL}atlas/${it.key.replace(':', '-')}.avif`;
    });
    seen.observe(a);
    if (it.town && open) a.addEventListener('click', (e) => {
      if (e.metaKey || e.ctrlKey || e.shiftKey || e.button) return;
      e.preventDefault();
      open(it.town, near.has(it.town));
    });
    return a;
  }));
  measure();
}
