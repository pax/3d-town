import type { Overlay, ViewState } from './types';

export const TILT_MIN = 20;
export const TILT_MAX = 80;
export const ZOOM_MIN = 0.5;
export const ZOOM_MAX = 8;

const num = (s: string | null | undefined): number | null => {
  if (s === null || s === undefined || s.trim() === '') return null;
  const v = Number(s);
  return Number.isFinite(v) ? v : null;
};

/** Normalise an angle to [0, 360). */
export const wrapDeg = (a: number): number => ((a % 360) + 360) % 360;

const r = (v: number, d: number): string => String(Number(v.toFixed(d)));

/** Encode the state as `t=..&b=..&p=..&z=..&c=x,z&s=fid&o=overlay` (no leading `#`). */
export function encodeHash(s: ViewState): string {
  const parts = [
    `t=${encodeURIComponent(s.town)}`,
    `b=${r(wrapDeg(s.bearing), 1)}`,
    `p=${r(s.tilt, 1)}`,
    `z=${r(s.zoom, 3)}`,
    `c=${r(s.cx, 1)},${r(s.cz, 1)}`,
  ];
  if (s.selected !== null) parts.push(`s=${s.selected}`);
  if (s.overlay !== 'none') parts.push(`o=${s.overlay}`);
  return parts.join('&');
}

/** Decode a hash. Missing or invalid fields stay out of the result. */
export function decodeHash(hash: string): Partial<ViewState> {
  const out: Partial<ViewState> = {};
  const params = new URLSearchParams(hash.replace(/^#/, ''));
  const t = params.get('t');
  if (t && /^[A-Za-z0-9_-]+$/.test(t)) out.town = t;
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
      out.cx = cx;
      out.cz = cz;
    }
  }
  const s = num(params.get('s'));
  if (s !== null && Number.isInteger(s) && s >= 0) out.selected = s;
  const o = params.get('o');
  out.overlay = (o === 'method' ? 'method' : 'none') as Overlay;
  return out;
}
