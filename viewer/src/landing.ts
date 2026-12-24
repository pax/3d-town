// Index of towns: one card for each town of towns/index.json. It loads no GLB and no Three.js code.
import { TOWNS } from 'virtual:atlas';
import { loadProjects } from './projects';
import { relatedOf } from './related';
import { buildPlaces } from './atlas';
interface Entry { id: string; name: string; kind?: string; tag?: string; draft?: boolean; related?: string[] } // tag: the label of an area entry (default "zonă montană")
interface Facts { size_m?: number | number[]; stats?: { buildings?: number; selections?: number } }

const nf = new Intl.NumberFormat('ro-RO');

/** One line of facts from the manifest: the size of the area and the number of buildings. Only fields that exist. */
export function factsLine(m: Facts | null): string {
  if (!m) return '';
  const parts: string[] = [];
  const s = m.size_m;
  const sides = typeof s === 'number' ? [s, s] : Array.isArray(s) && s.length === 2 ? s : null; // a rectangle is [width, depth] (v2.38)
  if (sides && sides.every((v) => v > 0)) {
    const len = (v: number): string => (v >= 1000 ? `${nf.format(v / 1000)} km` : `${nf.format(v)} m`);
    parts.push(`${len(sides[0]!)} × ${len(sides[1]!)}`);
  }
  const n = m.stats?.selections ?? m.stats?.buildings; // `selections` (v2.22): what a visitor can select; rows include context and pieces
  if (typeof n === 'number' && n > 0) parts.push(`${nf.format(n)} clădiri`);
  return parts.join(' · ');
}

/** Call `load` once, when the element comes near the screen. */
function whenNear(el: Element, load: () => void): void {
  const seen = new IntersectionObserver((entries) => {
    if (!entries.some((e) => e.isIntersecting)) return;
    seen.disconnect();
    load();
  }, { rootMargin: '300px' });
  seen.observe(el);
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
  const listed = (raw: unknown): Entry[] => (Array.isArray(raw) ? raw : []).filter((t): t is Entry => typeof t?.id === 'string' && /^[A-Za-z0-9_-]+$/.test(t.id) && typeof t?.name === 'string' && t?.draft !== true); // a draft entry is not listed
  if (document.documentElement.dataset.ui) { // the atlas is the start page: it stands before any request
    const box = document.createElement('div');
    box.className = 'places';
    const built = listed(TOWNS);
    if (built.length) {
      list.replaceWith(box);
      buildPlaces(box, root, built, null);
      const now = listed(await json<unknown>(`${root}index.json`));      // the list on the host can be newer than this build
      if (now.length && JSON.stringify(now) !== JSON.stringify(built)) buildPlaces(box, root, now, null);
      return;
    }
  }
  const towns = listed(await json<unknown>(`${root}index.json`));
  if (towns.length === 0) {
    const li = document.createElement('li');
    li.className = 'empty';
    li.textContent = 'Lista orașelor nu este disponibilă acum.';
    list.append(li);
    return;
  }
  if (document.documentElement.dataset.ui) { // trial: the atlas is the start page
    const box = document.createElement('div');
    box.className = 'places';
    list.replaceWith(box);
    buildPlaces(box, root, towns, null);
    return;
  }
  for (const t of towns) {
    const li = document.createElement('li');
    const a = document.createElement('a');
    a.href = `#t=${t.id}`;
    a.dataset.town = t.id;
    const pic = document.createElement('span');
    pic.className = 'pic';
    const img = document.createElement('img');
    img.alt = '';
    img.decoding = 'async';
    img.addEventListener('error', () => img.remove()); // the placeholder (the background of .pic) stays
    pic.append(img);
    const name = document.createElement('span');
    name.className = 'name';
    name.textContent = t.name;
    const facts = document.createElement('span');
    facts.className = 'facts';
    // The manifests are 2 MB together: the cards do not wait for them (2026-12-23).
    whenNear(a, () => {
      img.src = `${root}${t.id}/thumb.webp`;
      void json<Facts>(`${root}${t.id}/manifest.json`).then((m) => { facts.textContent = factsLine(m); });
    });
    a.append(pic, name);
    if (t.kind === 'area') {
      const tag = document.createElement('span');
      tag.className = 'tag';
      tag.textContent = t.tag ?? 'zonă montană'; // an area that is not a mountain names itself in index.json (Mamaia: "litoral")
      a.append(tag);
    }
    a.append(facts);
    li.append(a);
    const rel = relatedOf(towns, t.id); // brief 104: "vezi și", outside the card link (no link inside a link)
    if (rel.length) {
      const p = document.createElement('p');
      p.className = 'see-also';
      p.append('vezi și: ');
      rel.forEach((r, k) => {
        if (k) p.append(', ');
        const ra = document.createElement('a');
        ra.href = `#t=${r.id}`;
        ra.textContent = r.name;
        p.append(ra);
      });
      li.append(p);
    }
    list.append(li);
  }
  await showProjects(root, list);
}

/** The special projects, after the towns. The heading opens their own page. */
async function showProjects(townsRoot: string, after: HTMLElement): Promise<void> {
  const { root, list } = await loadProjects(townsRoot);
  if (!list.length) return;
  const head = document.createElement('h2');
  const all = document.createElement('a');
  all.href = root;
  all.textContent = 'Proiecte speciale';
  head.append(all);
  const ul = document.createElement('ul');
  ul.id = 'landing-projects';
  ul.setAttribute('aria-label', 'Proiecte speciale');
  for (const p of list) {
    const a = document.createElement('a');
    a.href = `${root}#${p.id}`;
    a.dataset.project = p.id;
    const pic = document.createElement('span');
    pic.className = 'pic';
    const img = document.createElement('img');
    img.alt = '';
    img.decoding = 'async';
    img.addEventListener('error', () => img.remove());
    whenNear(a, () => { img.src = root + p.thumb; });
    pic.append(img);
    const name = document.createElement('span');
    name.className = 'name';
    name.textContent = p.name;
    const facts = document.createElement('span');
    facts.className = 'facts';
    facts.textContent = p.place;
    a.append(pic, name, facts);
    const li = document.createElement('li');
    li.append(a);
    ul.append(li);
  }
  after.after(head, ul);
}
