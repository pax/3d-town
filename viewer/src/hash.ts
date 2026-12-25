import type { AerialOff, Overlay, ViewState } from './types';
import { LAYERS, type LineKind } from './routes';

export const TILT_MIN = 20;
export const TILT_MAX = 80;
export const ZOOM_MIN = 0.02;     // the lowest zoom a link can ask for (a rectangular scene of 63 km needs 0.03, v2.38); each scene sets its own limit (SceneExtent.zoomMin)
export const ZOOM_MIN_DEFAULT = 0.5;
export const ZOOM_MAX = 8;

const num = (s: string | null | undefined): number | null => {
  if (s === null || s === undefined || s.trim() === '') return null;
  const v = Number(s);
  return Number.isFinite(v) ? v : null;
};

/** Normalise an angle to [0, 360). */
export const wrapDeg = (a: number): number => ((a % 360) + 360) % 360;

const r = (v: number, d: number): string => String(Number(v.toFixed(d)));

const AERIAL_OFF: AerialOff[] = ['roof', 'trees', 'green'];

/** A link reference: an OSM reference such as `way/123456`, or `eub/<EUBUCCO id>` for a footprint without an OSM building (contract v2.22). */
/** Switches of the far view that the link `l=` carries as tokens, next to the information layers (they are on when named). */
export const FAR_TOKENS = ['contours', 'ortho', 'orthosat', 'orthobw', 'orthoroof', 'relief', 'streets'] as const;      // `orthobw` is read only (old links: saturation 0)
/** The default saturation (percent) of the ground photo (brief 106). 100 = the colour photo; the link writes `orthosat:NN` only when the value differs. */
export const ORTHO_SAT_DEFAULT = 100;
/** The default strength (percent) of a far-view effect. A token without a value means this. Ranges: `FX_MAX`. */
export const FX_DEFAULT = 100;
export const FX_MAX = { contours: 100, ortho: 100, relief: 200 } as const;
const fxPct = (v: number | undefined, max: number): number => Math.min(max, Math.max(0, Math.round(v ?? FX_DEFAULT)));

export const OSM_REF = /^((node|way|relation)\/\d+|trailforks\/x?\d+|eub\/[A-Za-z0-9_.-]+)$/;

/** `f=` value of a link. Encoded: a photo code can hold an apostrophe or a space (contract v2.34). */
export const encodePhotoId = (id: string): string => encodeURIComponent(id).replace(/'/g, '%27');

/** The key of the friends layer in a link (`h=`, contract v2.44). It is not part of the view state: only the address bar holds it. */
export function readKey(hash: string): string | null {
  const h = new URLSearchParams(hash.replace(/^#/, '')).get('h');
  return h && /^[A-Za-z0-9_-]{1,100}$/.test(h) ? h : null;
}

/** `hash` (no leading `#`) with the key `key`, or without a key for null. */
export function withKey(hash: string, key: string | null): string {
  const parts = hash.split('&').filter((p) => p !== '' && !p.startsWith('h='));
  if (key) parts.push(`h=${key}`);
  return parts.join('&');
}

/** `decodeHash`, with the layers of the scene (`default_layers` of the manifest, contract v2.48) for a link without `l=`. */
export function decodeLink(hash: string, defaults: readonly string[] = []): Partial<ViewState> {
  const h = decodeHash(hash);
  if (!defaults.length || new URLSearchParams(hash.replace(/^#/, '')).has('l')) return h;
  const { overlay: _, ...layers } = decodeHash(`l=${defaults.join(',')}`);
  return { ...h, ...layers };
}

/** Encode the state as `t=..&b=..&p=..&z=..&c=x,z&s=osm-or-fid&o=overlay&x=switches-off&l=layers&f=photo` (no leading `#`). The OSM reference wins: a `fid` shifts when the OSM input changes. `keepEmpty`: write `l=` also without a layer, so that a scene with default layers can open without them. */
export function encodeHash(s: ViewState, keepEmpty = false): string {
  const parts = [
    `t=${encodeURIComponent(s.town)}`,
    `b=${r(wrapDeg(s.bearing), 1)}`,
    `p=${r(s.tilt, 1)}`,
    `z=${r(s.zoom, 3)}`,
    `c=${r(s.cx, 1)},${r(s.cz, 1)}`,
  ];
  if (s.route) parts.push(`s=${s.route}`);
  else if (s.selectedOsm) parts.push(`s=${s.selectedOsm}`);
  else if (s.selected !== null) parts.push(`s=${s.selected}`);
  if (s.overlay !== 'none') parts.push(`o=${s.overlay}`);
  if (s.off?.length) parts.push(`x=${s.off.join(',')}`);
  const fx = s.fx ?? {};
  const tok = (name: string, v: number | undefined, max: number): string => (fxPct(v, max) === FX_DEFAULT ? name : `${name}:${fxPct(v, max)}`);
  const far = [
    ...(s.contours ? [tok('contours', fx.contours, FX_MAX.contours)] : []),
    ...(s.ortho ? [tok('ortho', fx.ortho, FX_MAX.ortho)] : []),
    ...(s.ortho && fx.orthoSat !== undefined && fxPct(fx.orthoSat, 100) !== ORTHO_SAT_DEFAULT ? [`orthosat:${fxPct(fx.orthoSat, 100)}`] : []),
    ...(s.ortho && fx.orthoRoof === false ? ['orthoroof:0'] : []),   // brief 103: on by default; only the off state is written
    ...(fx.relief !== undefined && fxPct(fx.relief, FX_MAX.relief) !== FX_DEFAULT ? [`relief:${fxPct(fx.relief, FX_MAX.relief)}`] : []),   // on by default: only a change is written (0 = off)
    ...(s.streetsOn ? ['streets'] : []),   // v2.63: off by default; only the on state is written
  ];
  const ls = [...(s.layersOff ?? []), ...(s.layers ?? []), ...far]; // route kinds that are off (area scene), information layers and far-view switches that are on: disjoint ids, one key
  if (ls.length || keepEmpty) parts.push(`l=${ls.join(',')}`);
  if (s.photo) parts.push(`f=${encodePhotoId(s.photo)}`);
  if (s.look && s.look !== 'normal') parts.push(`m=${s.look}`);
  if (s.winter) parts.push('w=1');
  if (s.tracks) parts.push('k=1');
  return parts.join('&');
}

/** Other names of a town in a link, without accents and in small letters (owner, 2026-12-24: `#t=csíkszereda`, or `#csíkszereda` alone). */
const ALIAS: Record<string, string> = { csikszereda: 'miercurea-ciuc', 'brasov-trasee': 'brasov-mare' };
/** Brief 136: a bare link to the old trail scene keeps its home view. Both scenes have one origin and one tile size. */
const OLD_HOME: Record<string, Partial<ViewState>> = { 'brasov-trasee': { bearing: 180, tilt: 35, zoom: 0.14, cx: 0, cz: 0 } };
const alias = (t: string): string | undefined => ALIAS[t.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase()];

/** Decode a hash. Missing or invalid fields stay out of the result. */
export function decodeHash(hash: string): Partial<ViewState> {
  const out: Partial<ViewState> = {};
  const params = new URLSearchParams(hash.replace(/^#/, ''));
  const first = params.keys().next().value;
  const t = params.get('t') ?? (first && params.get(first) === '' && alias(first) ? first : null);
  const other = t && alias(t);
  if (other) out.town = other;
  else if (t && /^[A-Za-z0-9_-]+$/.test(t)) out.town = t;
  if (t && OLD_HOME[t] && [...params.keys()].every((k) => k === 't' || k === 'k')) Object.assign(out, OLD_HOME[t]);
  // Brief 134: the southern half of the wider Bucegi replaces `bucegi`. The friends layer (`k`) is packed for the old scene only.
  const oldBucegi = t === 'bucegi' && !params.has('k');
  if (oldBucegi) out.town = 'bucegi-sud';
  const b = num(params.get('b'));
  if (b !== null) out.bearing = wrapDeg(b);
  const p = num(params.get('p'));
  if (p !== null) out.tilt = Math.min(TILT_MAX, Math.max(TILT_MIN, p));
  const z = num(params.get('z'));
  if (z !== null) out.zoom = Math.min(ZOOM_MAX, Math.max(ZOOM_MIN, z));
  const c = params.get('c')?.split(',');
  if (c && c.length === 2) {
    const cx = num(c[0]);
    const cz = num(c[1]);
    if (cx !== null && cz !== null) {
      out.cx = cx - (oldBucegi ? 952 : 0); // the centre of the new scene lies 952 m east and 1733 m south
      out.cz = cz - (oldBucegi ? 1733 : 0);
    }
  }
  const sRaw = params.get('s')?.trim() ?? '';
  if (OSM_REF.test(sRaw)) out.selectedOsm = sRaw;
  else {
    const s = num(sRaw);
    if (s !== null && Number.isInteger(s) && s >= 0) out.selected = s;
  }
  const o = params.get('o');
  out.overlay = (o === 'method' || o === 'colour' ? o : 'none') as Overlay;
  const off = (params.get('x') ?? '').split(',').filter((v, i, a): v is AerialOff => AERIAL_OFF.includes(v as AerialOff) && a.indexOf(v) === i);
  if (off.length) out.off = off;
  const layerKeys = LAYERS.map((l) => l.key);
  // A token is `id` or `id:percent` (brief T07 part E). The value counts for the far-view tokens only; a token without a value means 100.
  const raw = (params.get('l') ?? '').split(',').filter((v) => /^[a-z0-9-]{1,40}(:\d{1,3})?$/.test(v));
  const value = new Map<string, number | undefined>();
  for (const t of raw) {
    const [id, v] = t.split(':') as [string, string | undefined];
    if (!value.has(id)) value.set(id, v === undefined ? undefined : Number(v));
  }
  const l = [...value.keys()];
  const layersOff = l.filter((v): v is LineKind => layerKeys.includes(v as LineKind));
  if (layersOff.length) out.layersOff = layersOff;
  const fx: NonNullable<ViewState['fx']> = {};
  const pick = (id: 'contours' | 'ortho' | 'relief'): number | undefined => (value.has(id) ? fxPct(value.get(id), FX_MAX[id]) : undefined);
  if (l.includes('contours')) {
    out.contours = true;
    fx.contours = pick('contours');
  }
  if (l.includes('ortho')) {
    out.ortho = true;
    fx.ortho = pick('ortho');
  }
  if (l.includes('orthosat') && value.get('orthosat') !== undefined) fx.orthoSat = fxPct(value.get('orthosat'), 100);
  else if (l.includes('orthobw')) fx.orthoSat = 0;      // an old link: the grey switch
  if (l.includes('orthoroof') && value.get('orthoroof') === 0) fx.orthoRoof = false;
  if (l.includes('relief')) fx.relief = pick('relief');
  if (value.has('streets') && value.get('streets') !== 0) out.streetsOn = true;
  if (Object.keys(fx).length) out.fx = fx;
  const info = l.filter((v) => !layerKeys.includes(v as LineKind) && !(FAR_TOKENS as readonly string[]).includes(v));
  if (info.length) out.layers = info;
  const f = params.get('f');
  if (f && f.length <= 200 && !/[\u0000-\u001f]/.test(f)) out.photo = f;      // contract v2.34: an unknown id is ignored when the link opens
  const m = params.get('m');
  if (m === 'mesh' || m === 'clay') out.look = m;
  if (params.get('w') === '1') out.winter = true;
  if (params.get('k') === '1') out.tracks = true;
  return out;
}
