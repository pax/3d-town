// The view settings of the visitor (photo, look, display switches). They go along from town to town and to the next visit (owner, 2026-12-24).
// A link with `l=` is complete, because the viewer always writes that key: it wins over the settings.
import { decodeLink } from './hash';
import type { ViewState } from './types';

const KEY = 'ro3d-view';
/** The ground photo is on at opening, at this strength and saturation (percent). */
export const PHOTO_START = { ortho: 66, orthoSat: 66 } as const;
/** The look at opening: "Rețea" (owner, 2026-12-24). */
const LOOK_START = 'mesh';

export type Prefs = Pick<Partial<ViewState>, 'ortho' | 'look' | 'overlay' | 'off' | 'winter' | 'contours' | 'fx' | 'streetsOff'>;

export function readPrefs(): Prefs {
  try {
    const p: unknown = JSON.parse(localStorage.getItem(KEY) ?? '{}');
    return p && typeof p === 'object' ? (p as Prefs) : {};
  } catch {
    return {};
  }
}

/** Keep the settings that this scene has; the others stay as they were (a town has no winter). */
export function keepPrefs(p: Prefs): void {
  try {
    const old = readPrefs();
    localStorage.setItem(KEY, JSON.stringify({ ...old, ...p, fx: { ...old.fx, ...p.fx } }));
  } catch { /* no storage: the settings end with the page */ }
}

/** The state that a scene opens with: the link, then the settings of the visitor, then the start values. */
export function openingState(hash: string, defaults: readonly string[] | undefined, hasPhoto: boolean, prefs: Prefs): Partial<ViewState> {
  const h = decodeLink(hash, defaults);
  if (new URLSearchParams(hash.replace(/^#/, '')).has('l')) return h;
  const out: Partial<ViewState> = { ...h, look: h.look ?? prefs.look ?? LOOK_START, off: h.off ?? prefs.off, winter: h.winter ?? prefs.winter, contours: prefs.contours ?? h.contours, streetsOff: prefs.streetsOff, fx: { ...h.fx, ...prefs.fx } };
  if (!h.overlay || h.overlay === 'none') out.overlay = prefs.overlay ?? 'none';
  if (hasPhoto) {
    out.ortho = prefs.ortho ?? true;
    out.fx = { ...out.fx, ortho: prefs.fx?.ortho ?? PHOTO_START.ortho, orthoSat: prefs.fx?.orthoSat ?? PHOTO_START.orthoSat };
  }
  return out;
}
