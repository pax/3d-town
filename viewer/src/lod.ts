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
 * - First view (brief 37): while the visitor has not touched the view, only the tiles that meet the screen box load, nearest
 *   first, while their estimated transfer fits the budget `FIRST_VIEW_BYTES`. The rest load at the first interaction or after
 *   `FIRST_VIEW_IDLE_MS`.
 * `LOAD_MPP` < `KEEP_MPP` and `LOAD_MARGIN_M` < `KEEP_MARGIN_M` give a hysteresis: a tile does not flip at the edge.
 */
export const LOAD_MPP = 1.2;
export const KEEP_MPP = 1.6;
export const LOAD_MARGIN_M = 120;
export const KEEP_MARGIN_M = 200;
export const MAX_DETAIL = 12;
export const MAX_RESIDENT = 12;
/** Contract budget for the first view: compressed transfer in bytes, the viewer shell included. */
export const FIRST_VIEW_BYTES = 3_000_000;
/** Without an interaction, the tiles that the budget held back load this long after the first frame. */
export const FIRST_VIEW_IDLE_MS = 3000;
/** Gzip of the viewer shell (html, script, css), measured 171 KB, with a margin. */
const SHELL_BYTES = 190_000;
/** The manifest `gzip_bytes` come from a higher gzip level than a web server uses (measured 6 % smaller): add this margin. */
const GZIP_MARGIN = 1.08;
/** `buildings.json` has no `gzip_bytes`: measured 0.12 of its size, with a margin. */
const BUILDINGS_GZIP_RATIO = 0.15;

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

/** What is left of the first-view budget for tiles, and the estimated transfer of each tile. */
export interface FirstViewBudget {
  bytes: number;
  cost: ReadonlyMap<string, number>;
}

/** Budget for the tiles of a schema 2 manifest, after the overview and `buildings.json`. Estimates, in bytes. */
export function firstViewBudget(m: {
  files: { overview?: { bytes?: number; gzip_bytes?: number }; buildings: { bytes?: number }; routes?: { bytes?: number; gzip_bytes?: number }; places?: { bytes?: number; gzip_bytes?: number };
    overview_terrain?: { bytes?: number; gzip_bytes?: number }; overview_cover?: { bytes?: number; gzip_bytes?: number } };
  tiles?: { list: { id: string; bytes: number; gzip_bytes?: number }[] };
}, limit = FIRST_VIEW_BYTES): FirstViewBudget {
  const gz = (f: { bytes?: number; gzip_bytes?: number }): number => Math.ceil((f.gzip_bytes ?? (f.bytes ?? 0) * 0.4) * GZIP_MARGIN);
  // an area scene also loads `routes.json` and `places.json` before the first frame
  const spent = SHELL_BYTES + (m.files.overview ? gz(m.files.overview) : 0) + (m.files.routes ? gz(m.files.routes) : 0) + (m.files.places ? gz(m.files.places) : 0) + (m.files.overview_terrain ? gz(m.files.overview_terrain) : 0) + (m.files.overview_cover ? gz(m.files.overview_cover) : 0) + Math.ceil((m.files.buildings.bytes ?? 0) * BUILDINGS_GZIP_RATIO);
  const cost = new Map<string, number>();
  for (const t of m.tiles?.list ?? []) cost.set(t.id, gz(t));
  return { bytes: limit - spent, cost };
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
export function planTiles(tiles: readonly TileBox[], v: ViewBox, pinned: string | null, budget?: FirstViewBudget): TilePlan {
  const load: string[] = [];
  const keep = new Set<string>();
  if (v.mpp <= LOAD_MPP && !budget) for (const t of near(tiles, v, LOAD_MARGIN_M).slice(0, MAX_DETAIL)) load.push(t.id);
  else if (v.mpp <= LOAD_MPP && budget) {
    // First view: the tiles that the screen shows (no margin), nearest first, while they fit. The pinned tile loads anyway and is paid first.
    let left = budget.bytes - (pinned ? (budget.cost.get(pinned) ?? 0) : 0);
    for (const t of near(tiles, v, 0).slice(0, MAX_DETAIL)) {
      if (t.id === pinned) continue;
      const c = budget.cost.get(t.id) ?? 0;
      if (c > left) break;
      left -= c;
      load.push(t.id);
    }
  }
  if (v.mpp <= KEEP_MPP) for (const t of near(tiles, v, KEEP_MARGIN_M)) keep.add(t.id);
  for (const id of load) keep.add(id);
  if (pinned) {
    if (!load.includes(pinned)) load.unshift(pinned);
    keep.add(pinned);
  }
  return { load, keep };
}

/** The tiles of one scene, with their bounds in the frame of the open scene, and the tiles that are in memory. */
export interface SceneTiles {
  tiles: readonly TileBox[];
  ready: readonly string[];
}

/**
 * Brief 122: one plan for the open scene (the first entry) and its joined scenes, with the rules of `planTiles` and one
 * budget: at most `MAX_DETAIL` tiles load, and at most `MAX_RESIDENT` tiles stay, for all scenes together.
 */
export function planScenes(scenes: readonly SceneTiles[], v: ViewBox, pinned: string | null): TilePlan[] {
  const all = scenes.flatMap((s, i) => s.tiles.map((t) => ({ id: `${i}/${t.id}`, bounds: t.bounds })));
  const plan = planTiles(all, v, pinned === null ? null : `0/${pinned}`);
  const resident = new Set(scenes.flatMap((s, i) => s.ready.map((id) => `${i}/${id}`)));
  const wanted = new Set(plan.load);
  const room = MAX_RESIDENT - wanted.size;
  // the tiles that stay without being wanted now: the nearest first, while there is room
  near(all.filter((t) => resident.has(t.id) && plan.keep.has(t.id) && !wanted.has(t.id)), v, Infinity).slice(Math.max(0, room)).forEach((t) => plan.keep.delete(t.id));
  return scenes.map((_, i) => {
    const mine = (ids: Iterable<string>): string[] => [...ids].filter((id) => id.startsWith(`${i}/`)).map((id) => id.slice(id.indexOf('/') + 1));
    return { load: mine(plan.load), keep: new Set(mine(plan.keep)) };
  });
}
