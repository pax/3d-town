// Brief 104: related scenes ("the same place, in the other scene"). Pure functions; main.ts holds the menu and the click.
import { sceneSides } from './types';
import { ZOOM_MAX, ZOOM_MIN_DEFAULT, encodeHash } from './hash';

export interface IndexEntry {
  id: string;
  name: string;
  draft?: boolean;
  related?: string[];
  /** Brief 117: neighbour scenes that load as one place. */
  joins?: string[];
}

/** The facts of a scene that a jump needs: from its manifest. */
export interface SceneFrame {
  east: number;
  north: number;
  size_m: number | readonly number[];
  /** Metres that the zoom 1 framing shows (the tile side, or the longer scene side). */
  frame: number;
  zoomMin: number;
  home: { bearing: number; tilt: number; zoom: number };
}

/** The related scenes of `id`: the link counts in both directions. A draft or an unknown id is left out. Order of the list. */
export function relatedOf(list: readonly IndexEntry[], id: string): IndexEntry[] {
  const me = list.find((t) => t.id === id);
  const named = new Set(me?.related ?? []);
  return list.filter((t) => t.id !== id && !t.draft && (named.has(t.id) || (t.related ?? []).includes(id)));
}

/** A point in scene A (x east, z = -north, from the origin of A) as a point in scene B. EPSG:3844 east/north in metres. */
export function convertPoint(from: { east: number; north: number }, to: { east: number; north: number }, x: number, z: number): [number, number] {
  return [from.east + x - to.east, -(from.north - z - to.north)];
}

/** The ground point (scene x, z) lies inside the scene box: centred on the origin, `size_m` is a side or [east, north]. */
export function insideBox(size: number | readonly number[], x: number, z: number): boolean {
  const [w, d] = sceneSides(size);
  return Math.abs(x) <= w / 2 && Math.abs(z) <= d / 2;
}

/** Read the facts from a manifest. Returns null when a needed field is missing (a broken manifest). */
export function frameOf(m: unknown): SceneFrame | null {
  const o = m as { origin?: { east?: unknown; north?: unknown }; size_m?: unknown; tiles?: { tile_m?: unknown }; kind?: unknown; home_camera?: { bearing?: unknown; tilt?: unknown; zoom?: unknown } } | null;
  const east = o?.origin?.east;
  const north = o?.origin?.north;
  const size = o?.size_m;
  const h = o?.home_camera;
  const okSize = typeof size === 'number' || (Array.isArray(size) && size.length === 2 && size.every((v) => typeof v === 'number'));
  if (typeof east !== 'number' || typeof north !== 'number' || !okSize || typeof h?.bearing !== 'number' || typeof h.tilt !== 'number' || typeof h.zoom !== 'number') return null;
  const [w, d] = sceneSides(size as number | number[]);
  const tile = typeof o?.tiles?.tile_m === 'number' ? o.tiles.tile_m : undefined;
  const frame = tile ?? Math.max(w, d);
  // The same rule as the camera extent in main.ts: a tiled scene zooms out until the whole scene fits.
  const zoomMin = tile ? ((o?.kind === 'area' ? 1.2 : 0.7) * frame) / Math.max(d, w / 1.6) : ZOOM_MIN_DEFAULT;
  return { east, north, size_m: size as number | number[], frame, zoomMin, home: { bearing: h.bearing, tilt: h.tilt, zoom: h.zoom } };
}

export interface JumpView {
  bearing: number;
  tilt: number;
  zoom: number;
  cx: number;
  cz: number;
}

/**
 * The view of the other scene for a jump, or null when the point is outside its box (the caller opens the home view).
 * Bearing stays. Tilt is the home tilt of the target. The zoom keeps the ground width on screen: the width is frame / zoom.
 */
export function jumpView(from: SceneFrame, to: SceneFrame, view: JumpView): JumpView | null {
  const [cx, cz] = convertPoint(from, to, view.cx, view.cz);
  if (!insideBox(to.size_m, cx, cz)) return null;
  const zoom = Math.min(ZOOM_MAX, Math.max(to.zoomMin, (view.zoom * to.frame) / from.frame));
  return { bearing: view.bearing, tilt: to.home.tilt, zoom, cx, cz };
}

/** The link of a jump (no leading `#`). */
export function jumpHash(town: string, v: JumpView | null): string {
  if (!v) return `t=${encodeURIComponent(town)}`;
  return encodeHash({ town, bearing: v.bearing, tilt: v.tilt, zoom: v.zoom, cx: v.cx, cz: v.cz, selected: null, overlay: 'none', route: null });
}
