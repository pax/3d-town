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

/** The land lies on a table: turned a little, leaning back `lean` degrees above the ground, with perspective. km on the plane -> plane of the picture, and how near the point is (1 = the middle). */
export function tilted(lean: number, turn = -9, distance = 1150): (x: number, y: number) => [number, number, number] {
  const e = (lean * Math.PI) / 180, t = (turn * Math.PI) / 180, cx = (X0 + X1) / 2, cy = (Y0 + Y1) / 2;
  return (x, y) => {
    const u = (x - cx) * Math.cos(t) - (y - cy) * Math.sin(t), v = (x - cx) * Math.sin(t) + (y - cy) * Math.cos(t);
    const near = distance / (distance - v * Math.cos(e));
    return [u * near, v * Math.sin(e) * near, near];
  };
}
const bounds = (see: ReturnType<typeof tilted>, path: string): [number, number, number, number] => {
  const p = [...path.matchAll(/(-?[\d.]+) (-?[\d.]+)/g)].map((m) => see(+m[1]!, +m[2]!));
  return [Math.min(...p.map((q) => q[0])), Math.min(...p.map((q) => q[1])), Math.max(...p.map((q) => q[0])), Math.max(...p.map((q) => q[1]))];
};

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

/** The table under the land: a mesh of triangles like the ground of the clay scenes, on the same tilted plane. Uneven, but the same each time. */
function mesh(put: (x: number, y: number) => [number, number, number], W: number, H: number): string {
  const step = 52, x0 = -900, y0 = -1300, nx = 54, ny = 34;
  const p = Array.from({ length: ny }, (_, j) => Array.from({ length: nx }, (_, i) => { const a = Math.sin(i * 12.9898 + j * 78.233) * 43758.5453, b = Math.sin(i * 39.346 + j * 11.135) * 24634.6345; return put(x0 + (i + (a - Math.floor(a)) * 0.62) * step, y0 + (j + (b - Math.floor(b)) * 0.62) * step); }));
  const seen = (q: readonly number[]): boolean => q[2]! > 0 && q[2]! < 4 && q[0]! > -200 && q[0]! < W + 200 && q[1]! > -200 && q[1]! < H + 200;
  let d = '';
  const line = (a: readonly number[], b: readonly number[]): void => { if (seen(a) && seen(b)) d += `M${a[0]!.toFixed(1)} ${a[1]!.toFixed(1)}L${b[0]!.toFixed(1)} ${b[1]!.toFixed(1)}`; };
  for (let j = 0; j < ny; j++) for (let i = 0; i < nx; i++) {
    const q = p[j]![i]!;
    if (i + 1 < nx) line(q, p[j]![i + 1]!);
    if (j + 1 < ny) line(q, p[j + 1]![i]!);
    if (i + 1 < nx && j + 1 < ny) { if ((i + j) % 2) line(q, p[j + 1]![i + 1]!); else line(p[j]![i + 1]!, p[j + 1]![i]!); }
  }
  return d;
}

/** `drawn` runs after each drawing: a new size of the box replaces its whole content. */
export function buildCountry(box: HTMLElement, pins: Pin[], drawn: () => void = () => {}): void {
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
    const small = W < 560, side = small ? 20 : 26, low = small ? 28 : 34;
    const size = Math.max(44, Math.min(112, W * 0.074)), top = size * 0.8;
    const see = tilted(small && H > W ? 58 : 40);
    const [x0, y0, x1, y1] = bounds(see, COUNTRY.land);
    const s = Math.min((W - 2 * side) / (x1 - x0), (H - top - low) / (y1 - y0));
    const ox = (W - (x1 - x0) * s) / 2 - x0 * s, oy = top + (H - top - low - (y1 - y0) * s) / 2 - y0 * s;
    const put = (x: number, y: number): [number, number, number] => { const [a, b, near] = see(x, y); return [ox + a * s, oy + b * s, near]; };
    const at = pins.map((p) => { const [x, y, near] = put(...toKm(p.lon, p.lat)); return { ...p, x, y, size: size * near }; });
    const draw1 = (d: string): string => d.replace(/(-?[\d.]+) (-?[\d.]+)/g, (_, x: string, y: string) => { const p = put(+x, +y); return `${p[0].toFixed(1)} ${p[1].toFixed(1)}`; });
    const land = draw1(COUNTRY.land);
    const thick = Math.round(Math.max(8, W * 0.018)); // the front side of the slab
    box.innerHTML = `<svg width="${W}" height="${H}" aria-hidden="true"><path class="sea" d="${mesh(put, W, H)}"/><g class="edge">${Array.from({ length: thick }, (_, i) => `<path transform="translate(0 ${thick - i})" d="${land}"/>`).join('')}</g><path class="land" d="${land}"/><path class="counties" d="${draw1(COUNTRY.counties)}"/></svg>`;
    const list = document.createElement('div');
    list.className = 'pin-list';
    list.hidden = true;
    for (const g of groupPins(at, small ? size * 1.4 : Math.max(70, size * 0.8), small ? size * 0.95 : Math.max(48, size * 0.62)).sort((a, b) => a[0]!.y - b[0]!.y)) {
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
          list.style.top = `${Math.max(8, Math.min(H - list.offsetHeight - 8, p.y + 24))}px`;
          list.querySelector('a')!.focus({ preventScroll: true });
        });
        el = b;
      }
      el.classList.add('pin');
      el.style.cssText = `left:${p.x}px;top:${p.y}px;--size:${p.size.toFixed(1)}px`;
      box.append(el);
    }
    box.append(list);
    drawn();
  };
  const shut = (): void => {
    const l = box.querySelector<HTMLElement>('.pin-list');
    if (l) l.hidden = true;
    for (const b of box.querySelectorAll('[aria-expanded=true]')) b.setAttribute('aria-expanded', 'false');
  };
  box.addEventListener('click', (e) => { if (!(e.target as Element).closest('.pin-list')) shut(); });
  box.addEventListener('keydown', (e) => { if (e.key === 'Escape' && !box.querySelector<HTMLElement>('.pin-list')!.hidden) { e.stopPropagation(); const b = box.querySelector<HTMLElement>('[aria-expanded=true]'); shut(); b?.focus(); } });
  new ResizeObserver(() => requestAnimationFrame(draw)).observe(box);
  draw();
}
