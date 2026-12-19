// Pure helpers for the routes of an area scene (scene contract vA.1, trails.md section 9). No Three.js import, so tests stay light.

export type LineKind = 'hiking' | 'bike' | 'piste' | 'lift';
/** The route layers of the layer menu, in menu order. */
export const LAYERS: { key: LineKind; label: string }[] = [
  { key: 'hiking', label: 'Trasee turistice' },
  { key: 'piste', label: 'Pârtii' },
  { key: 'lift', label: 'Instalații pe cablu' },
  { key: 'bike', label: 'Biciclete' },
];

export interface Mark {
  colour: string;
  shape: string;
  osmc?: string;
}

export interface RouteLine {
  kind: LineKind;
  osm: string;
  /** Scene coordinates [x, y, z, x, y, z, ...] in metres. */
  xyz: number[];
  len_m: number;
  /** Route keys in display order. */
  routes: string[];
}

export interface Route {
  kind: LineKind;
  name?: string | null;
  ref?: string | null;
  network?: string | null;
  mark?: Mark;
  difficulty?: string | null;
  lift?: string;
  len_m: number;
  len_full_m?: number;
  min_m?: number;
  max_m?: number;
  climb_m?: number;
  descent_m?: number;
  rise_m?: number;
  clearance_min_m?: number;
  lines: number[];
}

export interface RoutesFile {
  schema: number;
  lines: Record<string, RouteLine>;
  routes: Record<string, Route>;
}

export type PlaceKind = 'peak' | 'saddle' | 'hut' | 'shelter' | 'spring' | 'viewpoint' | 'cave' | 'station' | 'parking';

export interface Place {
  kind: PlaceKind;
  name: string;
  osm: string;
  ele_m?: number;
  xyz: [number, number, number];
}

/** A route key: the OSM reference of a relation or of a way. */
export const ROUTE_KEY = /^(way|relation)\/\d+$/;

// ---- colours ----

const MARK_COLOURS: Record<string, string> = {
  red: '#d62828',
  blue: '#1f5fbf',
  yellow: '#f2c200',
  green: '#2a9d4b',
  orange: '#f07f13',
  white: '#ffffff',
  black: '#222222',
  brown: '#7a4a21',
  purple: '#7b3fa0',
  gray: '#8a949b',
  grey: '#8a949b',
};
/** A route without a mark (E8) and a mark colour that this table does not know. */
export const NO_MARK_COLOUR = '#6b4e9b';

export const markColour = (mark: Mark | undefined): string => (mark ? (MARK_COLOURS[mark.colour] ?? NO_MARK_COLOUR) : NO_MARK_COLOUR);

/** European colour code of a piste (trails.md section 5.3). A piste without a grade is grey. */
export function pisteColour(difficulty: string | null | undefined): string {
  if (difficulty === 'novice' || difficulty === 'easy') return '#1f7fd6';
  if (difficulty === 'intermediate') return '#d62828';
  if (difficulty === 'advanced' || difficulty === 'expert' || difficulty === 'freeride') return '#222222';
  return '#7d8890';
}

export const PISTE_LEGEND: { colour: string; label: string }[] = [
  { colour: pisteColour('easy'), label: 'Pârtie ușoară' },
  { colour: pisteColour('intermediate'), label: 'Pârtie medie' },
  { colour: pisteColour('advanced'), label: 'Pârtie dificilă' },
];

export const LIFT_COLOUR = '#3b444b';

/** Line colour of a route. */
export function routeColour(r: Route): string {
  if (r.kind === 'piste') return pisteColour(r.difficulty);
  if (r.kind === 'lift') return LIFT_COLOUR;
  return markColour(r.mark);
}

// ---- mark symbol ----

export type MarkShape = 'stripe' | 'cross' | 'triangle' | 'dot' | 'circle' | 'none';
export interface MarkSymbol {
  shape: MarkShape;
  colour: string;
}

/** The symbol that the card draws for an `osmc:symbol` mark. `bar` is OSMC for a stripe. An unknown shape falls back to a dot. */
export function markSymbol(mark: Mark | undefined): MarkSymbol {
  if (!mark) return { shape: 'none', colour: NO_MARK_COLOUR };
  const s = (mark.shape ?? '').toLowerCase();
  const shape: MarkShape = s === 'stripe' || s === 'bar' ? 'stripe' : s === 'cross' || s === 'triangle' || s === 'dot' || s === 'circle' ? s : 'dot';
  return { shape, colour: markColour(mark) };
}

/** SVG markup of a mark symbol on a white tile (no image file). The colour comes from a fixed table, never from the data. */
export function markSvg(sym: MarkSymbol): string {
  const c = sym.colour;
  let body = '';
  if (sym.shape === 'stripe') body = `<rect x="3" y="8.5" width="18" height="7" fill="${c}"/>`;
  else if (sym.shape === 'cross') body = `<path d="M5 5l14 14M19 5L5 19" stroke="${c}" stroke-width="4.2" fill="none"/>`;
  else if (sym.shape === 'triangle') body = `<path d="M12 4 21 19H3z" fill="${c}"/>`;
  else if (sym.shape === 'dot') body = `<circle cx="12" cy="12" r="7" fill="${c}"/>`;
  else if (sym.shape === 'circle') body = `<circle cx="12" cy="12" r="6.5" fill="none" stroke="${c}" stroke-width="3.2"/>`;
  else body = '<path d="M7 12h10" stroke="#8a949b" stroke-width="2"/>';
  return `<svg viewBox="0 0 24 24" width="28" height="28" aria-hidden="true"><rect x="0.5" y="0.5" width="23" height="23" rx="3" fill="#fff" stroke="#c9d0d4"/>${body}</svg>`;
}

export const SHAPE_NAMES: Record<MarkShape, string> = { stripe: 'bandă', cross: 'cruce', triangle: 'triunghi', dot: 'punct', circle: 'cerc', none: 'fără marcaj' };
const COLOUR_NAMES: Record<string, string> = { red: 'roșu', blue: 'albastru', yellow: 'galben', green: 'verde', orange: 'portocaliu', white: 'alb', black: 'negru', brown: 'maro', purple: 'violet' };

/** "bandă albastră"-style text for the mark (the card shows it next to the symbol). */
export function markText(mark: Mark | undefined): string {
  const sym = markSymbol(mark);
  if (sym.shape === 'none' || !mark) return 'fără marcaj';
  return `${SHAPE_NAMES[sym.shape]}, ${COLOUR_NAMES[mark.colour] ?? mark.colour}`;
}

// ---- selection on a shared line ----

/** Route to select when a click hits a line that carries `keys` (display order). `current`: the selected route.
 *  A click on a line that does not carry the selection gives the first route. A click on a line that does gives the next one, then the first again. */
export function stepRoute(keys: readonly string[], current: string | null): string | null {
  if (keys.length === 0) return null;
  const i = current === null ? -1 : keys.indexOf(current);
  return i < 0 ? keys[0]! : keys[(i + 1) % keys.length]!;
}

/** Squared distance from point p to segment ab (any 2D unit). */
export function distToSegment2(px: number, py: number, ax: number, ay: number, bx: number, by: number): number {
  const dx = bx - ax;
  const dy = by - ay;
  const l2 = dx * dx + dy * dy;
  const t = l2 === 0 ? 0 : Math.max(0, Math.min(1, ((px - ax) * dx + (py - ay) * dy) / l2));
  const qx = ax + t * dx - px;
  const qy = ay + t * dy - py;
  return qx * qx + qy * qy;
}

// ---- labels ----

export interface LabelCandidate {
  id: string;
  kind: PlaceKind;
  /** Screen position of the label centre (px) and its size. */
  x: number;
  y: number;
  w: number;
  h: number;
  /** Elevation: a higher peak wins over a lower one. */
  ele?: number;
}

const PLACE_RANK: Record<PlaceKind, number> = { peak: 0, hut: 1, shelter: 2, saddle: 2, cave: 2, spring: 3, viewpoint: 3, station: 3, parking: 4 };
export const placeRank = (k: PlaceKind): number => PLACE_RANK[k] ?? 4;
/** Peaks and huts show at every zoom. The other kinds show when the screen scale is at most this many metres for one pixel. */
export const NEAR_MPP = 3;
export const alwaysShown = (k: PlaceKind): boolean => k === 'peak' || k === 'hut';
export const MAX_LABELS = 24;
export const LABEL_MARGIN_PX = 3;     // free space around the text of a label
export const LABEL_GAP_PX = 2;        // the anchor lies this far under the box (trails.ts)
const MARKER_PX = 8;                // the marker dot with its white ring
interface Box { x: number; y: number; w: number; h: number }

/** The labels to draw: peak before hut before the rest (a higher peak first), no overlap, at most `max`. */
export function chooseLabels(cands: readonly LabelCandidate[], max = MAX_LABELS): LabelCandidate[] {
  const order = [...cands].sort((a, b) => placeRank(a.kind) - placeRank(b.kind) || (b.ele ?? -1) - (a.ele ?? -1) || a.id.localeCompare(b.id));
  const out: LabelCandidate[] = [];
  // A label is a text box with a margin, and a marker dot under it. Neither may meet the text or the marker of a label that is already placed.
  const boxes = (c: LabelCandidate): Box[] => {
    const ay = c.y + c.h / 2 + LABEL_GAP_PX;       // the anchor: where the marker sits
    return [{ x: c.x, y: c.y, w: c.w + 2 * LABEL_MARGIN_PX, h: c.h + 2 * LABEL_MARGIN_PX }, { x: c.x, y: ay, w: MARKER_PX, h: MARKER_PX }];
  };
  const placed: Box[][] = [];
  for (const c of order) {
    if (out.length >= max) break;
    const mine = boxes(c);
    const clash = placed.some((o) => o.some((a) => mine.some((b) => Math.abs(a.x - b.x) * 2 < a.w + b.w && Math.abs(a.y - b.y) * 2 < a.h + b.h)));
    if (!clash) {
      out.push(c);
      placed.push(mine);
    }
  }
  return out;
}

// ---- card text ----

const nf = new Intl.NumberFormat('ro-RO');
export const formatLen = (m: number): string => (m >= 1000 ? `${nf.format(Math.round(m / 10) / 100)} km` : `${nf.format(Math.round(m))} m`);
const nfPlain = new Intl.NumberFormat('ro-RO', { useGrouping: false });
/** Heights and rises: no thousands separator ("1015 m"), as on a mountain sign. */
export const formatMetres = (m: number): string => `${nfPlain.format(Math.round(m))} m`;

export const ROUTE_KINDS: Record<string, string> = { hiking: 'Traseu turistic', bike: 'Traseu pentru biciclete', piste: 'Pârtie de schi', lift: 'Instalație pe cablu' };
export const LIFT_KINDS: Record<string, string> = {
  cable_car: 'telecabină cu cabine mari',
  gondola: 'telegondolă',
  mixed_lift: 'instalație mixtă',
  chair_lift: 'telescaun',
  drag_lift: 'teleschi',
  't-bar': 'teleschi cu bară în T',
  'j-bar': 'teleschi cu bară în J',
  platter: 'teleschi cu taler',
  rope_tow: 'teleschi cu coardă',
  magic_carpet: 'covor rulant',
};
export const DIFFICULTIES: Record<string, string> = { novice: 'foarte ușoară', easy: 'ușoară', intermediate: 'medie', advanced: 'dificilă', expert: 'foarte dificilă', freeride: 'liberă (freeride)' };
export const TERRAIN_NOTE = 'Înălțimi din modelul de teren de 30 m';

export interface RouteRow {
  label: string;
  value: string;
}

/** The OSM page of a route key. The key matches `ROUTE_KEY`, so the link is safe. */
export const osmUrl = (key: string): string => `https://www.openstreetmap.org/${key}`;

/** The rows of the route card. Only the fields that the route has. */
export function routeRows(r: Route): RouteRow[] {
  const rows: RouteRow[] = [];
  const len = r.len_full_m !== undefined && Math.round(r.len_full_m) !== Math.round(r.len_m) ? `${formatLen(r.len_m)} în zonă, ${formatLen(r.len_full_m)} în total` : formatLen(r.len_m);
  rows.push({ label: 'Lungime', value: len });
  if (r.kind === 'hiking' || r.kind === 'bike') {
    if (r.network) rows.push({ label: 'Rețea', value: r.network });
  }
  if (r.kind === 'piste') rows.push({ label: 'Dificultate', value: r.difficulty ? (DIFFICULTIES[r.difficulty] ?? r.difficulty) : 'nemarcată' });
  if (r.kind === 'lift') {
    rows.push({ label: 'Tip', value: LIFT_KINDS[r.lift ?? ''] ?? r.lift ?? 'necunoscut' });
    if (r.rise_m !== undefined) rows.push({ label: 'Diferență de nivel', value: formatMetres(r.rise_m) });
  } else {
    if (r.min_m !== undefined) rows.push({ label: 'Punctul cel mai jos', value: formatMetres(r.min_m) });
    if (r.max_m !== undefined) rows.push({ label: 'Punctul cel mai înalt', value: formatMetres(r.max_m) });
  }
  if (r.climb_m !== undefined) rows.push({ label: 'Urcare', value: formatMetres(r.climb_m) });
  if (r.descent_m !== undefined) rows.push({ label: 'Coborâre', value: formatMetres(r.descent_m) });
  return rows;
}

/** The marks of the hiking routes that are on, without repeats, for the legend. */
export function legendMarks(routes: Record<string, Route>, visible: (r: Route) => boolean): { key: string; symbol: MarkSymbol; text: string }[] {
  const seen = new Map<string, { key: string; symbol: MarkSymbol; text: string }>();
  for (const r of Object.values(routes)) {
    if (r.kind !== 'hiking' || !visible(r)) continue;
    const symbol = markSymbol(r.mark);
    const key = `${symbol.shape}:${symbol.colour}`;
    if (!seen.has(key)) seen.set(key, { key, symbol, text: markText(r.mark) });
  }
  return [...seen.values()].sort((a, b) => a.text.localeCompare(b.text, 'ro'));
}
