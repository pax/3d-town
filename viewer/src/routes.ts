// Pure helpers for the routes of an area scene (scene contract v2.31, trails.md section 9). No Three.js import, so tests stay light.

export type LineKind = 'hiking' | 'bike' | 'piste' | 'lift';
/** The route layers of the layer menu, in menu order. */
export const LAYERS: { key: LineKind; label: string }[] = [
  { key: 'hiking', label: 'Trasee turistice' },
  { key: 'piste', label: 'Pârtii' },
  { key: 'lift', label: 'Instalații pe cablu' },
  { key: 'bike', label: 'Biciclete' },
];

export type TrackKind = 'ride' | 'hike' | 'run' | 'ski' | 'other';
/** The kinds of own tracks, in filter order (scene contract v2.31, trails.md section 12). */
export const TRACK_KINDS: { key: TrackKind; label: string }[] = [
  { key: 'ride', label: 'Bicicletă' },
  { key: 'hike', label: 'Drumeție' },
  { key: 'run', label: 'Alergare' },
  { key: 'ski', label: 'Schi' },
  { key: 'other', label: 'Altele' },
];
/** One piece of an own track: the kind, the year (null without a time stamp) and the draped line [x, y, z, ...]. */
export interface TrackRec {
  kind: TrackKind;
  year: number | null;
  xyz: number[];
}
export interface TracksFile {
  schema: number;
  private: boolean;
  source: string;
  activities: number;
  tracks: TrackRec[];
}
/** The colour of the heat layer: one hot colour; the opacity of each line is low, so that repeated passes add up. */
export const TRACK_COLOUR = '#ff4a12';
/** Opacity of one line, from the number of activities: few activities are drawn stronger, many are drawn lighter, so that a hundred passes do not all
 *  saturate. 5 activities: 0.49; 25: 0.22; 100 and more: 0.11 to 0.1 (trails.md section 11, T06). */
export const trackOpacity = (activities: number): number => Math.min(0.5, Math.max(0.1, 1.1 / Math.sqrt(Math.max(activities, 1))));
export const TRACK_WIDTH_PX = 2;

/** The kinds that occur in `tracks`, with the number of pieces, in filter order. */
export function trackKindsIn(tracks: readonly TrackRec[]): { key: TrackKind; label: string; n: number }[] {
  const n = new Map<string, number>();
  for (const t of tracks) n.set(t.kind, (n.get(t.kind) ?? 0) + 1);
  return TRACK_KINDS.filter((k) => n.has(k.key)).map((k) => ({ ...k, n: n.get(k.key)! }));
}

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
  /** Private MTB trails only (trails.md section 14): the source name and the line colour `#rrggbb`. */
  source?: string;
  url?: string;
  colour?: string;
  lift?: string;
  len_m: number;
  len_full_m?: number;
  min_m?: number;
  max_m?: number;
  climb_m?: number;
  descent_m?: number;
  /** The lines in walking order: [line id, 1 when walked from the last vertex to the first]. Absent when no chain covers 90 % of the route. */
  chain?: [number, number][];
  rise_m?: number;
  clearance_min_m?: number;
  lines: number[];
}

export interface RoutesFile {
  schema: number;
  lines: Record<string, RouteLine>;
  routes: Record<string, Route>;
}

export type PlaceKind = 'peak' | 'saddle' | 'hut' | 'shelter' | 'spring' | 'viewpoint' | 'cave' | 'station' | 'parking' | 'sight' | 'quarter';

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

/** The piste colours in the legend: the colour of each route of `routes` that `visible` accepts. */
export const pisteLegend = (routes: Record<string, Route>, visible: (r: Route, key: string) => boolean): { colour: string; label: string }[] => {
  const on = new Set(Object.entries(routes).filter(([k, r]) => r.kind === 'piste' && visible(r, k)).map(([, r]) => pisteColour(r.difficulty)));
  return PISTE_LEGEND.filter((p) => on.has(p.colour));
};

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
  if (r.kind === 'bike' && r.colour && /^#[0-9a-f]{6}$/.test(r.colour)) return r.colour;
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

const PLACE_RANK: Record<PlaceKind, number> = { peak: 0, sight: 0, hut: 1, quarter: 1, shelter: 2, saddle: 2, cave: 2, spring: 3, viewpoint: 3, station: 3, parking: 4 };
export const placeRank = (k: PlaceKind): number => PLACE_RANK[k] ?? 4;
/** Peaks, huts, sights and quarters show at every zoom. The other kinds show when the screen scale is at most this many metres for one pixel. */
export const NEAR_MPP = 3;
export const alwaysShown = (k: PlaceKind): boolean => k === 'peak' || k === 'hut' || k === 'sight' || k === 'quarter';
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
export const DIFFICULTIES: Record<string, string> = { novice: 'foarte ușoară', easy: 'ușoară', intermediate: 'medie', advanced: 'dificilă', expert: 'foarte dificilă', freeride: 'liberă (freeride)', access: 'drum sau legătură' };
export const TERRAIN_NOTE = 'Înălțimi din modelul de teren de 30 m';

export interface RouteRow {
  label: string;
  value: string;
}

/** The OSM page of a route key. The key matches `ROUTE_KEY`, so the link is safe. */
export const osmUrl = (key: string): string => `https://www.openstreetmap.org/${key}`;

/** The page of a private MTB trail at its source. Only a Trailforks trail address passes: a slug page, or `goto/trail/<id>`. */
export const sourceUrl = (r: Route): string | null => (r.url && /^https:\/\/www\.trailforks\.com\/(trails\/[a-z0-9-]+|goto\/trail\/\d+)\/?$/.test(r.url) ? r.url : null);

/** The rows of the route card. Only the fields that the route has. */
export function routeRows(r: Route): RouteRow[] {
  const rows: RouteRow[] = [];
  const len = r.len_full_m !== undefined && Math.round(r.len_full_m) !== Math.round(r.len_m) ? `${formatLen(r.len_m)} în zonă, ${formatLen(r.len_full_m)} în total` : formatLen(r.len_m);
  rows.push({ label: 'Lungime', value: len });
  if (r.kind === 'hiking' || r.kind === 'bike') {
    if (r.network) rows.push({ label: 'Rețea', value: r.network });
    if (r.difficulty) rows.push({ label: 'Dificultate', value: DIFFICULTIES[r.difficulty] ?? r.difficulty });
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
export function legendMarks(routes: Record<string, Route>, visible: (r: Route, key: string) => boolean): { key: string; symbol: MarkSymbol; text: string }[] {
  const seen = new Map<string, { key: string; symbol: MarkSymbol; text: string }>();
  for (const [key0, r] of Object.entries(routes)) {
    if (r.kind !== 'hiking' || !visible(r, key0)) continue;
    const symbol = markSymbol(r.mark);
    const key = `${symbol.shape}:${symbol.colour}`;
    if (!seen.has(key)) seen.set(key, { key, symbol, text: markText(r.mark) });
  }
  return [...seen.values()].sort((a, b) => a.text.localeCompare(b.text, 'ro'));
}

// ---- elevation profile of a route with a chain (brief T05 item 4) ----

export interface Profile {
  /** Distance along the route (map length, m) and height above sea level (m), one value for each vertex. */
  dist: number[];
  ele: number[];
  /** Scene point [x, y, z] of each vertex (y without the lift of the line). */
  pts: [number, number, number][];
  min: number;
  max: number;
}

/** The profile of a route from the vertices of its lines in chain order. Null when the route has no chain or fewer than two vertices.
 *  `elevation0`: height above sea level of scene y = 0. */
export function routeProfile(r: Route, lines: Record<string, RouteLine>, elevation0: number): Profile | null {
  if (!r.chain?.length) return null;
  const pts: [number, number, number][] = [];
  for (const [id, rev] of r.chain) {
    const l = lines[String(id)];
    if (!l) return null;
    const v: [number, number, number][] = [];
    for (let i = 0; i + 2 < l.xyz.length; i += 3) v.push([l.xyz[i]!, l.xyz[i + 1]!, l.xyz[i + 2]!]);
    if (rev) v.reverse();
    const last = pts[pts.length - 1];
    if (last && v.length && Math.hypot(v[0]![0] - last[0], v[0]![2] - last[2]) < 0.5) v.shift();      // a joint: the end of one line is the start of the next
    pts.push(...v);
  }
  if (pts.length < 2) return null;
  const dist = [0];
  for (let i = 1; i < pts.length; i++) dist.push(dist[i - 1]! + Math.hypot(pts[i]![0] - pts[i - 1]![0], pts[i]![2] - pts[i - 1]![2]));
  const ele = pts.map((p) => p[1] + elevation0);
  return { dist, ele, pts, min: Math.min(...ele), max: Math.max(...ele) };
}

/** Drawing area of the profile SVG (viewBox units). */
export const PROFILE_BOX = { w: 300, h: 92, l: 44, r: 8, t: 8, b: 20 };

/** The vertex whose distance is nearest to `frac` (0 to 1) of the profile width. */
export function profileIndexAt(p: Profile, frac: number): number {
  const want = Math.min(1, Math.max(0, frac)) * p.dist[p.dist.length - 1]!;
  let lo = 0;
  let hi = p.dist.length - 1;
  while (hi - lo > 1) {
    const mid = (lo + hi) >> 1;
    if (p.dist[mid]! <= want) lo = mid;
    else hi = mid;
  }
  return want - p.dist[lo]! <= p.dist[hi]! - want ? lo : hi;
}

/** The SVG of a profile: distance on x, height on y, minimum and maximum labelled. Numbers and fixed text only. */
export function profileSvg(p: Profile): string {
  const { w, h, l, r, t, b } = PROFILE_BOX;
  const total = p.dist[p.dist.length - 1]!;
  const span = Math.max(p.max - p.min, 1);
  const x = (d: number): number => l + (d / total) * (w - l - r);
  const y = (e: number): number => t + (1 - (e - p.min) / span) * (h - t - b);
  const step = Math.max(1, Math.floor(p.dist.length / 300));      // at most about 300 points
  const pts: string[] = [];
  for (let i = 0; i < p.dist.length; i += step) pts.push(`${x(p.dist[i]!).toFixed(1)},${y(p.ele[i]!).toFixed(1)}`);
  if ((p.dist.length - 1) % step) pts.push(`${x(total).toFixed(1)},${y(p.ele[p.ele.length - 1]!).toFixed(1)}`);
  const base = h - b;
  const iMin = p.ele.indexOf(p.min);
  const iMax = p.ele.indexOf(p.max);
  return `<svg id="route-profile-svg" viewBox="0 0 ${w} ${h}" role="img" aria-label="Profil de înălțime">` +
    `<line class="axis" x1="${l}" y1="${base}" x2="${w - r}" y2="${base}"/>` +
    `<polygon class="area" points="${l},${base} ${pts.join(' ')} ${x(total).toFixed(1)},${base}"/>` +
    `<polyline class="line" points="${pts.join(' ')}"/>` +
    `<circle class="ext" cx="${x(p.dist[iMax]!).toFixed(1)}" cy="${y(p.max).toFixed(1)}" r="2.5"/><circle class="ext" cx="${x(p.dist[iMin]!).toFixed(1)}" cy="${y(p.min).toFixed(1)}" r="2.5"/>` +
    `<text x="${l - 4}" y="${t + 8}" text-anchor="end">${formatMetres(p.max)}</text><text x="${l - 4}" y="${base}" text-anchor="end">${formatMetres(p.min)}</text>` +
    `<text x="${l}" y="${h - 5}">0</text><text x="${w - r}" y="${h - 5}" text-anchor="end">${formatLen(total)}</text>` +
    `<line id="route-profile-cursor" class="cursor" x1="0" y1="${t}" x2="0" y2="${base}" visibility="hidden"/><circle id="route-profile-dot" class="dot" r="3.5" visibility="hidden"/></svg>`;
}

/** SVG position (viewBox units) of vertex `i`. */
export function profilePoint(p: Profile, i: number): [number, number] {
  const { w, h, l, r, t, b } = PROFILE_BOX;
  const span = Math.max(p.max - p.min, 1);
  return [l + (p.dist[i]! / p.dist[p.dist.length - 1]!) * (w - l - r), t + (1 - (p.ele[i]! - p.min) / span) * (h - t - b)];
}
