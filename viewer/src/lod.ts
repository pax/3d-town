/**
 * Detail levels of a tiled release (schema 2). The camera is orthographic, so "distance" is the screen scale
 * (metres of ground for one CSS pixel) and the ground distance from the view centre.
 *
 * - Scale above `KEEP_MPP`: no tile is kept. The overview shows every tile.
 * - Scale up to `LOAD_MPP`: the tiles that meet the screen box (plus `LOAD_MARGIN_M`) load, the `MAX_DETAIL`
 *   nearest to the view centre only.
 * - A loaded tile stays while the scale is up to `KEEP_MPP` and it meets the screen box plus `KEEP_MARGIN_M`.
 * - At most `MAX_RESIDENT` tiles stay in memory: the farthest go first.
 * - The tile of the selected building always loads and stays.
 * `LOAD_MPP` < `KEEP_MPP` and `LOAD_MARGIN_M` < `KEEP_MARGIN_M` give a hysteresis: a tile does not flip at the edge.
 */
export const LOAD_MPP = 1.2;
export const KEEP_MPP = 1.6;
export const LOAD_MARGIN_M = 120;
export const KEEP_MARGIN_M = 200;
export const MAX_DETAIL = 12;
export const MAX_RESIDENT = 12;

export interface TileBox {
  id: string;
  /** Scene bounds [x0, z0, x1, z1]. */
  bounds: readonly [number, number, number, number];
}

export interface ViewBox {
  /** Ground box of the screen. */
  x0: number;
  z0: number;
  x1: number;
  z1: number;
  /** View centre. */
  cx: number;
  cz: number;
  /** Metres of ground for one CSS pixel. */
  mpp: number;
}

export interface TilePlan {
  /** Tiles to load, most urgent first. */
  load: string[];
  /** Tiles that may stay in memory. */
  keep: Set<string>;
}

function near(tiles: readonly TileBox[], v: ViewBox, margin: number): TileBox[] {
  const out: { t: TileBox; d: number }[] = [];
  for (const t of tiles) {
    const [a0, b0, a1, b1] = t.bounds;
    if (a1 <= v.x0 - margin || a0 >= v.x1 + margin || b1 <= v.z0 - margin || b0 >= v.z1 + margin) continue;
    out.push({ t, d: Math.hypot((a0 + a1) / 2 - v.cx, (b0 + b1) / 2 - v.cz) });
  }
  return out.sort((p, q) => p.d - q.d).map((o) => o.t);
}

/** Decide which tiles load and which may stay. `pinned`: the tile of the selected building, or null. */
export function planTiles(tiles: readonly TileBox[], v: ViewBox, pinned: string | null): TilePlan {
  const load: string[] = [];
  const keep = new Set<string>();
  if (v.mpp <= LOAD_MPP) for (const t of near(tiles, v, LOAD_MARGIN_M).slice(0, MAX_DETAIL)) load.push(t.id);
  if (v.mpp <= KEEP_MPP) for (const t of near(tiles, v, KEEP_MARGIN_M)) keep.add(t.id);
  for (const id of load) keep.add(id);
  if (pinned) {
    if (!load.includes(pinned)) load.unshift(pinned);
    keep.add(pinned);
  }
  return { load, keep };
}
