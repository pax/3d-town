import type { Building } from './types';

export interface MethodInfo {
  key: string;
  label: string;
  colour: string; // sRGB hex, used for the overlay and the legend
}

/** Labels of `height_method` from the scene contract, in priority order. */
export const METHODS: MethodInfo[] = [
  { key: 'override', label: 'Verificată', colour: '#2f9e6b' },
  { key: 'landmark_model', label: 'Model ilustrativ', colour: '#7a5cc4' },
  { key: 'osm_height', label: 'Înălțime cartografiată', colour: '#2d7fd1' },
  { key: 'osm_levels', label: 'Din numărul de etaje', colour: '#26a6b8' },
  { key: 'eubucco_estimate', label: 'Estimată', colour: '#e8962b' },
  { key: 'default', label: 'Implicită', colour: '#c9473d' },
];

const UNKNOWN: MethodInfo = { key: 'unknown', label: 'Necunoscută', colour: '#8c8c8c' };

export const methodInfo = (key: string | undefined): MethodInfo => METHODS.find((m) => m.key === key) ?? UNKNOWN;

const ROOFS: Record<string, string> = {
  gabled: 'în două ape',
  hipped: 'în patru ape',
  flat: 'terasă',
  pyramidal: 'piramidală',
  mansard: 'mansardă',
  shed: 'într-o apă',
};
export const roofLabel = (s: string | undefined): string | null => (s ? (ROOFS[s] ?? s) : null);

export const KINDS: Record<string, string> = { building: 'Clădire', landmark: 'Reper', context: 'Context (în afara zonei detaliate)' };

/** "≈ 13 m": no spurious decimals. Values under 10 m keep half-metre steps when needed. */
export function formatHeight(m: number): string {
  const r = m < 10 ? Math.round(m * 2) / 2 : Math.round(m);
  return `≈ ${String(r).replace('.', ',')} m`;
}

export interface CardRow {
  label: string;
  value: string;
}

/** Rows of the building card below the height line. */
export function sourceRows(b: Building): CardRow[] {
  const rows: CardRow[] = [];
  const s = b.height_source;
  if (s?.dataset) rows.push({ label: 'Sursă', value: s.dataset });
  if (s?.id) rows.push({ label: 'Identificator', value: s.id });
  if (typeof s?.iou === 'number') rows.push({ label: 'Potrivire (IoU)', value: String(s.iou).replace('.', ',') });
  if (s?.interval_m) rows.push({ label: 'Interval', value: `${Math.round(s.interval_m[0])}–${Math.round(s.interval_m[1])} m` });
  if (typeof b.eave_m === 'number' && b.eave_m !== b.height_m) rows.push({ label: 'Până la streașină', value: formatHeight(b.eave_m) });
  if (typeof b.levels === 'number') rows.push({ label: 'Etaje', value: String(b.levels) });
  const roof = roofLabel(b.roof_shape);
  if (roof) rows.push({ label: 'Acoperiș', value: roof });
  if (b.osm) rows.push({ label: 'OSM', value: b.osm });
  return rows;
}

/** True when the height is an estimate that the visitor must see labelled as such. */
export const isEstimate = (b: Building): boolean => b.height_method === 'eubucco_estimate' || b.height_method === 'default' || b.height_method === 'landmark_model';
