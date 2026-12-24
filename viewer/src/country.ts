// The country map: one miniature landmark for each place, on a tilted slab. Places that are too close share one pin with a list (owner, 2026-12-24).
import COUNTRY from './country.json';

export interface Pin { key: string; name: string; href: string; icon: string; lon: number; lat: number; rank: number; note: string; current: boolean; open?: () => void }

/** Longitude and latitude to km in Stereo 70 (EPSG:3844) on a sphere, y to the south. The error is below 2 km in Romania: enough for a pin. */
export function toKm(lon: number, lat: number): [number, number] {
  const r = Math.PI / 180, p0 = 46 * r, p = lat * r, l = (lon - 25) * r;
  const k = (2 * 6378.96 * 0.99975) / (1 + Math.sin(p0) * Math.sin(p) + Math.cos(p0) * Math.cos(p) * Math.cos(l));
  return [500 + k * Math.cos(p) * Math.sin(l), -(500 + k * (Math.cos(p0) * Math.sin(p) - Math.sin(p0) * Math.cos(p) * Math.cos(l)))];
}

/** Pins that would cover each other go into one group; the pin with the lowest rank leads. */
export function groupPins<T extends { x: number; y: number; rank: number }>(pins: readonly T[], w: number, h: number): T[][] {
  const groups: T[][] = [];
  for (const p of [...pins].sort((a, b) => a.rank - b.rank)) {
    let best: T[] | null = null, d = 1;
    for (const g of groups) { const q = Math.max(Math.abs(g[0]!.x - p.x) / w, Math.abs(g[0]!.y - p.y) / h); if (q < d) { d = q; best = g; } }
    if (best) best.push(p); else groups.push([p]);
  }
  return groups;
}

const [X0, Y0, X1, Y1] = COUNTRY.box as [number, number, number, number];

/** The colour picture of a card or a pin comes on the first hover, and fades in over the clay one. */
export function colourOnHover(a: HTMLElement, img: HTMLImageElement, src: string): void {
  const on = (): void => {
    if (a.querySelector('.col')) return;
    const c = new Image();
    c.className = 'col';
    c.alt = '';
    c.onload = () => c.classList.add('in');
    c.onerror = () => c.remove();
    img.after(c);
    c.src = src;
  };
  a.addEventListener('pointerenter', (e) => { if (e.pointerType !== 'touch') on(); });
  a.addEventListener('focus', () => { if (a.matches(':focus-visible')) on(); });
}

export function buildCountry(box: HTMLElement, pins: Pin[]): void {
  const base = `${import.meta.env.BASE_URL}atlas/icons/`;
  const link = (p: Pin, text: string): HTMLAnchorElement => {
    const a = document.createElement('a');
    a.href = p.href;
    a.dataset.pin = p.key;
    if (p.current) a.setAttribute('aria-current', 'true');
    const pic = document.createElement('span');
    pic.className = 'mini';
    const img = new Image();
    img.alt = '';
    img.decoding = 'async';
    img.onerror = () => img.remove();
    img.src = `${base}${p.icon}.avif`;
    pic.append(img);
    const b = document.createElement('b');
    b.textContent = text;
    a.append(pic, b);
    colourOnHover(a, img, `${base}${p.icon}-c.avif`);
    if (p.open) a.addEventListener('click', (e) => { if (e.metaKey || e.ctrlKey || e.shiftKey || e.button) return; e.preventDefault(); p.open!(); });
    return a;
  };
  let was = '';
  const draw = (): void => {
    const W = box.clientWidth, H = box.clientHeight;
    if (!W || !H || was === `${W},${H}`) return;
    was = `${W},${H}`;
    const small = W < 700, side = small ? 14 : 60, top = small ? 64 : 92, low = small ? 34 : 46;
    const s = Math.min((W - 2 * side) / (X1 - X0), (H - top - low) / ((Y1 - Y0) * 0.6));
    const tilt = Math.min(1, Math.max(0.6, (H - top - low) / ((Y1 - Y0) * s)), small ? 0.95 : 0.78);
    const ox = (W - (X1 - X0) * s) / 2, oy = top + (H - top - low - (Y1 - Y0) * s * tilt) / 2;
    const size = Math.max(46, Math.min(112, W * 0.068));
    const at = pins.map((p) => { const [x, y] = toKm(p.lon, p.lat); return { ...p, x: ox + (x - X0) * s, y: oy + (y - Y0) * s * tilt }; });
    const m = `matrix(${s} 0 0 ${s * tilt} ${ox - X0 * s} ${oy - Y0 * s * tilt})`;
    const thick = small ? 7 : 13;
    box.innerHTML = `<svg width="${W}" height="${H}" aria-hidden="true"><g class="edge">${Array.from({ length: thick }, (_, i) => `<path transform="translate(0 ${thick - i}) ${m}" d="${COUNTRY.land}"/>`).join('')}</g><path class="land" transform="${m}" d="${COUNTRY.land}"/><path class="counties" transform="${m}" d="${COUNTRY.counties}"/></svg>`;
    const list = document.createElement('div');
    list.className = 'pin-list';
    list.hidden = true;
    for (const g of groupPins(at, small ? size * 1.25 : Math.max(68, size * 0.72), small ? size * 0.9 : Math.max(52, size * 0.6)).sort((a, b) => a[0]!.y - b[0]!.y)) {
      const p = g[0]!;
      let el: HTMLElement = link(p, p.name);
      if (g.length > 1) { // a button that opens the list
        const b = document.createElement('button');
        b.type = 'button';
        b.append(...el.childNodes);
        b.dataset.pins = g.map((q) => q.key).join(' ');
        b.setAttribute('aria-expanded', 'false');
        const n = document.createElement('i');
        n.textContent = `+${g.length - 1}`;
        b.querySelector('b')!.append(n);
        const im = b.querySelector('img');
        if (im) colourOnHover(b, im, `${base}${p.icon}-c.avif`);
        if (g.some((q) => q.current)) b.setAttribute('aria-current', 'true');
        b.addEventListener('click', (e) => {
          e.stopPropagation();
          const again = b.getAttribute('aria-expanded') === 'true';
          shut();
          if (again) return;
          b.setAttribute('aria-expanded', 'true');
          list.replaceChildren(...g.map((q) => link(q, q.name)));
          list.hidden = false;
          list.style.left = `${Math.max(8, Math.min(W - list.offsetWidth - 8, p.x - list.offsetWidth / 2))}px`;
          list.style.top = `${Math.max(8, Math.min(H - list.offsetHeight - 8, p.y + 26))}px`;
          list.querySelector('a')!.focus({ preventScroll: true });
        });
        el = b;
      }
      el.classList.add('pin');
      el.style.cssText = `left:${p.x}px;top:${p.y}px;--size:${size}px`;
      box.append(el);
    }
    box.append(list);
  };
  const shut = (): void => {
    const l = box.querySelector<HTMLElement>('.pin-list');
    if (l) l.hidden = true;
    for (const b of box.querySelectorAll('[aria-expanded=true]')) b.setAttribute('aria-expanded', 'false');
  };
  box.addEventListener('click', (e) => { if (!(e.target as Element).closest('.pin-list')) shut(); });
  box.addEventListener('keydown', (e) => { if (e.key === 'Escape' && !box.querySelector<HTMLElement>('.pin-list')!.hidden) { e.stopPropagation(); const b = box.querySelector<HTMLElement>('[aria-expanded=true]'); shut(); b?.focus(); } });
  new ResizeObserver(draw).observe(box);
  draw();
}
