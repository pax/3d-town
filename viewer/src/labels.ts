import type { Building, Group, HeightSource } from './types';

export interface MethodInfo {
  key: string;
  label: string;
  colour: string; // sRGB hex, used for the overlay and the legend
}

/** Labels of `height_method` from the scene contract, in priority order. */
export const METHODS: MethodInfo[] = [
  { key: 'override', label: 'Estimată din fotografii', colour: '#2f9e6b' },
  { key: 'landmark_model', label: 'Model ilustrativ', colour: '#7a5cc4' },
  { key: 'osm_height', label: 'Înălțime cartografiată', colour: '#2d7fd1' },
  { key: 'osm_levels', label: 'Din numărul de etaje', colour: '#26a6b8' },
  { key: 'eubucco_estimate', label: 'Estimată', colour: '#e8962b' },
  { key: 'eubucco_area', label: 'Estimată pe suprafață', colour: '#9aa52f' },
  { key: 'open_buildings', label: 'Estimată din satelit', colour: '#b9772c' },
  { key: 'default', label: 'Implicită', colour: '#c9473d' },
];

const UNKNOWN: MethodInfo = { key: 'unknown', label: 'Necunoscută', colour: '#8c8c8c' };

export const methodInfo = (key: string | undefined): MethodInfo => METHODS.find((m) => m.key === key) ?? UNKNOWN;

/** Roof labels. Keys: the contract values of `roof_shape`, then common OSM `roof:shape` values. */
export const ROOFS: Record<string, string> = {
  skeleton: 'în mai multe ape',
  skeleton_cut: 'în mai multe ape, cu vârf plat',
  skeleton_single: 'în mai multe ape, formă simplă',
  gabled_fallback: 'în două ape',
  flat: 'terasă',
  landmark: 'formă specială (reper)',
  gabled: 'în două ape',
  hipped: 'în patru ape',
  'half-hipped': 'în patru ape, cu fruntar',
  pyramidal: 'piramidală',
  skillion: 'într-o apă',
  shed: 'într-o apă',
  mansard: 'mansardă',
  gambrel: 'mansardă în două ape',
  dome: 'cupolă',
  round: 'rotundă',
  cone: 'conică',
  onion: 'în formă de bulb',
  saltbox: 'asimetrică',
  double_saltbox: 'asimetrică, dublă',
  quadruple_saltbox: 'asimetrică, în patru părți',
};
export const roofLabel = (s: string | undefined): string | null => (s ? (Object.hasOwn(ROOFS, s) ? ROOFS[s]! : s) : null);

export const KINDS: Record<string, string> = { building: 'Clădire', landmark: 'Reper', context: 'Context (în afara zonei detaliate)' };

/** "≈ 13 m": no spurious decimals. Values under 10 m keep half-metre steps when needed. */
export function formatHeight(m: number): string {
  const r = m < 10 ? Math.round(m * 2) / 2 : Math.round(m);
  return `≈ ${String(r).replace('.', ',')} m`;
}

export interface CardRow {
  label: string;
  value: string;
  /** A one-line explanation under the value. */
  hint?: string;
}

/** Romanian labels of `height_source.dataset`. Pipeline strings (also file paths) never reach the visitor. */
export const DATASETS: Record<string, string> = {
  'EUBUCCO v0.2': 'EUBUCCO v0.2 (estimare statistică)',
  OpenStreetMap: 'OpenStreetMap',
  'Open Buildings 2.5D': 'Google Open Buildings 2.5D (estimare din imagini de satelit)',
  'local type median': 'Mediana clădirilor de același tip din zonă',
  'docs/specs/landmarks.md': 'Model ilustrativ de reper',
  'docs/specs/landmarks-sighisoara.md': 'Model ilustrativ de reper',
  'docs/specs/mesh-landmarks.md': 'Model măsurat din fotografii',
  'towns overrides': 'Fotografii și ortofoto, citite de noi (estimare)',
  'towns/fixture/overrides': 'Verificare manuală',
};

/** Label for a dataset. An unknown value that looks like a path or a key becomes a neutral label. */
export function datasetLabel(s: string): string {
  if (Object.hasOwn(DATASETS, s)) return DATASETS[s]!;
  return /[/\\]|_|\.[a-z]{2,4}$/i.test(s) ? 'Sursă internă' : s;
}

const fmt = (v: number, d = 1): string => String(Number(v.toFixed(d))).replace('.', ',');

/** Rows of the building card below the height line. */
export function sourceRows(b: Building): CardRow[] {
  const rows: CardRow[] = [];
  // `eubucco_area` (scene contract, brief 14) adds ids, covered and spread_m; a EUBUCCO-only building adds footprint
  const s = b.height_source as (HeightSource & { ids?: string[]; covered?: number; spread_m?: [number, number]; footprint?: string }) | undefined;
  if (s?.dataset) rows.push({ label: 'Sursă', value: datasetLabel(s.dataset) });
  if (s?.id && s.dataset?.startsWith('EUBUCCO')) rows.push({ label: 'Identificator', value: s.id });
  if (s?.ids?.length) rows.push({ label: 'Identificatori', value: s.ids.length <= 3 ? s.ids.join(', ') : `${s.ids.length} poligoane` });
  if (typeof s?.covered === 'number') rows.push({ label: 'Acoperire', value: `${Math.round(s.covered * 100)} %`, hint: 'Partea din conturul clădirii acoperită de poligoanele EUBUCCO.' });
  if (s?.spread_m) {
    rows.push({ label: 'Înălțimi folosite', value: `${Math.round(s.spread_m[0])}–${Math.round(s.spread_m[1])} m`, hint: 'Cea mai mică și cea mai mare înălțime dintre poligoanele care se suprapun.' });
  }
  if (s?.footprint) rows.push({ label: 'Contur', value: 'EUBUCCO, fără clădire în OSM' });
  if (typeof s?.iou === 'number') rows.push({ label: 'Potrivire (IoU)', value: fmt(s.iou, 3) });
  if (s?.interval_m) {
    // EUBUCCO bounds are the spread of 10 model runs. They are not the error of the height.
    rows.push({
      label: 'Dispersia modelului',
      value: `${Math.round(s.interval_m[0])}–${Math.round(s.interval_m[1])} m`,
      hint: 'Variația între rulările modelului. Nu este eroarea înălțimii.',
    });
  }
  if (typeof s?.n === 'number' && s.dataset === 'local type median') rows.push({ label: 'Eșantion', value: `${s.n} clădiri` });
  if (typeof b.eave_m === 'number' && b.roof_shape !== 'flat' && b.eave_m !== b.height_m) rows.push({ label: 'Până la streașină', value: formatHeight(b.eave_m) });
  if (b.height_method === 'osm_levels') {
    // contract v2.22: the height is a conversion, not a measurement (3 m a level, up to 3 m more for a pitched roof)
    const roof = !!s?.rule?.includes('roof');
    rows.push({ label: 'Înălțimea', value: 'Calculată din numărul de etaje: 3 m pe etaj', hint: roof ? 'La acoperișul în pante se adaugă până la 3 m.' : undefined });
  }
  if (typeof b.levels === 'number') rows.push({ label: 'Etaje', value: String(b.levels) });
  const roof = roofLabel(b.roof_shape);
  if (roof) rows.push({ label: 'Acoperiș', value: roof });
  if (b.roof_source) {
    // Never says "culoarea reală": the colour is a family tone moved toward the sample (contract v2.9).
    if (b.roof_source.method === 'override') {
      rows.push({ label: 'Culoarea acoperișului', value: 'verificată după fotografii', hint: 'Nuanța este aproximativă: mediana țiglei din fotografii publice, nu culoarea reală.' });
    } else {
      const own = b.roof_source.method.endsWith(':trusted');
      rows.push({ label: 'Culoarea acoperișului', value: own ? 'din ortofoto 2017–2020' : 'după acoperișurile vecine, din ortofoto 2017–2020', hint: 'Nuanța este aproximativă: familia de culoare citită din imagine, nu culoarea reală.' });
    }
  }
  if (typeof b.roof_pitch_deg === 'number' && b.roof_pitch_deg > 0) rows.push({ label: 'Panta acoperișului', value: `≈ ${Math.round(b.roof_pitch_deg)}°` });
  if (typeof b.floor_m === 'number' && b.floor_m > 0.5) rows.push({ label: 'Soclu', value: `≈ ${fmt(b.floor_m)} m` });
  if (b.osm) rows.push({ label: 'OSM', value: b.osm });
  return rows;
}

/** "3 părți", "20 de părți": the count of pieces of a building with parts. */
export function partsLabel(n: number): string {
  const r = n % 100;
  return `${n} ${r === 0 || r >= 20 ? 'de ' : ''}părți`;
}

/** The kind line of a piece that belongs to a group (a second click on a building with parts). */
export const PART_KIND = 'Parte a clădirii';

/** Rows that describe one piece (roof, floors, plinth). The card of a whole group leaves them out. */
const PIECE_ROWS = new Set(['Până la streașină', 'Etaje', 'Acoperiș', 'Culoarea acoperișului', 'Panta acoperișului', 'Soclu', 'OSM']);

/** The card of a group: the name of the outline, the height of its main piece (the largest footprint, with the source of that
 *  height), the top height as a second line when it differs, and the count of pieces. `shown`: the main piece (the tallest one in a release before v2.8). */
export function groupCard(parent: string, g: Group, shown: Building | undefined): { title: string; kind: string; height: string; peak: string | null; rows: CardRow[] } {
  const rows = shown ? sourceRows(shown).filter((r) => !PIECE_ROWS.has(r.label)) : [];
  rows.push({ label: 'Înălțimea', value: 'a părții celei mai mari', hint: 'Apasă încă o dată pe o parte pentru a o vedea singură.' });
  rows.push({ label: 'OSM', value: parent });
  const main = formatHeight(g.main_height_m ?? g.height_m);
  const top = formatHeight(g.height_m);
  return { title: g.name ?? 'Clădire fără nume', kind: `${KINDS[g.kind] ?? g.kind} · ${partsLabel(g.fids.length)}`, height: main, peak: top === main ? null : `vârf ${top}`, rows };
}

export interface CreditItem {
  text: string;
  href?: string;
}

const OSM_COPYRIGHT = 'https://www.openstreetmap.org/copyright';
const isOsm = (name: string): boolean => /openstreetmap/i.test(name);

/** "Copernicus DEM GLO-30" -> "Copernicus DEM": drop version and tile tokens. */
export function shortName(name: string): string {
  const words = name.split(/\s+/).filter((w) => !/^(v?\d[\w.-]*|GLO-\d+)$/i.test(w));
  return words.join(' ') || name;
}

/** OSM credit link. The `url` of the source is often a data download: use it only when it is on openstreetmap.org. */
export function osmLink(sources: { name: string; url?: string }[]): string {
  const url = sources.find((s) => isOsm(s.name))?.url;
  try {
    if (url && /(^|\.)openstreetmap\.org$/.test(new URL(url).hostname)) return url;
  } catch {
    /* fall through */
  }
  return OSM_COPYRIGHT;
}

/** The short credit line, built from the manifest: "© OpenStreetMap · EUBUCCO · ...". The "Detalii" button is added by the caller. */
export function creditItems(sources: { name: string; url?: string }[]): CreditItem[] {
  return sources.map((s) => (isOsm(s.name) ? { text: '© OpenStreetMap', href: osmLink(sources) } : { text: shortName(s.name) }));
}

/** "Conține date OpenStreetMap și EUBUCCO, disponibile sub ODbL 1.0": the sources under the licence of the release. Null for a release without licence. */
export function releaseNotice(m: { licence?: string; sources: { name: string; licence?: string }[] }): string | null {
  if (!m.licence) return null;
  const names = m.sources.filter((s) => s.licence === m.licence).map((s) => shortName(s.name));
  if (!names.length) return null;
  const list = names.length > 1 ? `${names.slice(0, -1).join(', ')} și ${names[names.length - 1]}` : names[0]!;
  return `Conține date ${list}, disponibile sub ${m.licence}`;
}

/** True when the height is an estimate that the visitor must see labelled as such. */
export const isEstimate = (b: Building): boolean => b.height_method === 'osm_levels' || b.height_method === 'eubucco_estimate' || b.height_method === 'eubucco_area' || b.height_method === 'open_buildings' || b.height_method === 'default' || b.height_method === 'landmark_model';
