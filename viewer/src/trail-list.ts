// The table of all bike trails of an area scene (trails.md section 14): filter, sort, and a click that selects the trail on the map.
import { DIFFICULTIES, formatLen, formatMetres, routeColour, sourceUrl, type Route } from './routes';
import { fold } from './search';

export type SortKey = 'name' | 'difficulty' | 'len_m' | 'climb_m' | 'descent_m' | 'max_m';
export interface TrailRow { key: string; r: Route }
const GRADE_ORDER = ['novice', 'easy', 'intermediate', 'advanced', 'expert', 'freeride', 'access'];

export const COLUMNS: { key: SortKey; label: string }[] = [
  { key: 'name', label: 'Nume' },
  { key: 'difficulty', label: 'Dificultate' },
  { key: 'len_m', label: 'Lungime' },
  { key: 'climb_m', label: 'Urcare' },
  { key: 'descent_m', label: 'Coborâre' },
  { key: 'max_m', label: 'Alt. max.' },
];

/** The rows that hold every word of `query` in the name or the grade, and are in `only` when it is given, sorted. A row without a value for the sort column comes last in both directions. */
export function trailRows(routes: Record<string, Route>, query: string, sort: SortKey, dir: 1 | -1, only?: ReadonlySet<string>): TrailRow[] {
  const words = fold(query).split(/\s+/).filter(Boolean);
  const value = (r: Route): number | string | null => {
    if (sort === 'name') return r.name || null;
    if (sort === 'difficulty') return r.difficulty ? GRADE_ORDER.indexOf(r.difficulty) : null;
    return r[sort] ?? null;
  };
  const byName = (a: TrailRow, b: TrailRow): number => (a.r.name ?? '').localeCompare(b.r.name ?? '', 'ro') || a.key.localeCompare(b.key);
  return Object.entries(routes)
    .map(([key, r]) => ({ key, r }))
    .filter(({ key, r }) => r.kind === 'bike' && (!only || only.has(key)))
    .filter(({ r }) => { const text = fold(`${r.name ?? ''} ${DIFFICULTIES[r.difficulty ?? ''] ?? ''}`); return words.every((w) => text.includes(w)); })
    .sort((a, b) => {
      const x = value(a.r);
      const y = value(b.r);
      if (x === null || y === null) return x === y ? byName(a, b) : x === null ? 1 : -1;
      const c = typeof x === 'string' ? x.localeCompare(y as string, 'ro') : x - (y as number);
      return c * dir || byName(a, b);
    });
}

/** Fill `#trail-list` and wire its button. `inView`: the keys of the routes drawn in the view now. Return `mark`, which marks the row of the selected
 *  trail, and `refresh`, which the viewer calls when the view has settled (the filter "in view" follows the map). */
export function createTrailList(routes: Record<string, Route>, onPick: (key: string) => void, inView: () => ReadonlySet<string>): { mark: (key: string | null) => void; refresh: () => void } {
  const $ = <T extends HTMLElement>(id: string): T => document.getElementById(id) as T;
  const box = $('trail-list');
  const btn = $<HTMLButtonElement>('btn-trails');
  const input = $<HTMLInputElement>('trail-filter');
  const viewBox = $<HTMLInputElement>('trail-in-view');
  const body = box.querySelector('tbody')!;
  const head = box.querySelector('thead tr')!;
  let sort: SortKey = 'name';
  let dir: 1 | -1 = 1;
  let marked: string | null = null;

  const mark = (key: string | null): void => {
    marked = key;
    for (const tr of body.rows) tr.toggleAttribute('aria-current', tr.dataset.key === key);
  };
  const render = (): void => {
    const rows = trailRows(routes, input.value, sort, dir, viewBox.checked ? inView() : undefined);
    $('trail-count').textContent = `${rows.length} trasee, ${formatLen(rows.reduce((s, x) => s + x.r.len_m, 0))}`;
    body.replaceChildren(...rows.map(({ key, r }) => {
      const tr = document.createElement('tr');
      tr.dataset.key = key;
      const name = document.createElement('button');
      name.type = 'button';
      name.textContent = r.name || 'Traseu fără nume';
      const dot = document.createElement('span');
      dot.className = 'dot';
      dot.style.background = routeColour(r);
      const m = (v: number | undefined): string => (v === undefined ? '–' : formatMetres(v));
      const cells: (Node | string)[][] = [[name], [dot, DIFFICULTIES[r.difficulty ?? ''] ?? '–'], [formatLen(r.len_m)], [m(r.climb_m)], [m(r.descent_m)], [m(r.max_m)], []];
      const url = sourceUrl(r);
      if (url) {
        const a = document.createElement('a');
        a.href = url;
        a.target = '_blank';
        a.rel = 'noopener noreferrer';
        a.textContent = r.source ?? 'Link';
        cells[6]!.push(a);
      }
      for (const c of cells) tr.insertCell().append(...c);
      return tr;
    }));
    mark(marked);
    for (const th of head.children) {
      const on = (th as HTMLElement).dataset.key === sort;
      if (on) th.setAttribute('aria-sort', dir === 1 ? 'ascending' : 'descending');
      else th.removeAttribute('aria-sort');
    }
  };
  for (const c of COLUMNS) {
    const th = document.createElement('th');
    th.dataset.key = c.key;
    const b = document.createElement('button');
    b.type = 'button';
    b.textContent = c.label;
    b.addEventListener('click', () => {
      dir = sort === c.key ? (dir === 1 ? -1 : 1) : 1;
      sort = c.key;
      render();
    });
    th.append(b);
    head.append(th);
  }
  head.append(document.createElement('th'));

  const show = (on: boolean): void => {
    box.hidden = !on;
    btn.setAttribute('aria-expanded', String(on));
    if (on) render();
  };
  btn.hidden = false;
  btn.addEventListener('click', () => show(!!box.hidden));
  $('trail-list-close').addEventListener('click', () => show(false));
  box.addEventListener('keydown', (e) => {
    e.stopPropagation(); // the map shortcuts must not react to typing here
    if (e.key === 'Escape') { show(false); btn.focus(); }
  });
  input.addEventListener('input', render);
  viewBox.addEventListener('change', render);
  body.addEventListener('click', (e) => {
    const t = e.target as HTMLElement;
    const key = t.closest('tr')?.dataset.key;
    if (!key || t.closest('a')) return;
    if (window.matchMedia('(max-width: 900px)').matches) show(false); // no room for the table and the map together
    onPick(key);
  });
  return { mark, refresh: () => { if (!box.hidden && viewBox.checked) render(); } };
}
