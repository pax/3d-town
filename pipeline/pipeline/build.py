"""Build one town: fetch, features, heights, terrain, scene, release."""
from collections import Counter
import copy
import hashlib
import json
import logging
from pathlib import Path
import time

import numpy as np
from pyproj import Transformer
import shapely
import shapely.affinity
from shapely import STRtree, box
from shapely.ops import transform, unary_union
import yaml

from . import fetch
from . import scene as scene_mod
from . import walls as walls_mod
from . import forest as forest_mod
from . import trails as trails_mod
from . import info as info_mod
from . import streets as streets_mod
from . import layers as layers_mod
from .export import write_release, write_tiled_release
from . import bridges as bridges_mod
from . import sea as sea_mod
from . import cranes as cranes_mod
from . import industry
from . import open_buildings
from . import roadlook as roadlook_mod
from .features import correct_tags, read_osm, repair, sea_polygon, split_features, to_local_transformer
from .landmarks import add_sign, apply_landmarks
from . import flatten as flatten_mod
from .meshes import add_meshes, load_meshes, patch_relief
from .heights import (FILL_SIMPLIFY_M, MAX_H, MIN_H, assign_heights, eubucco_only, load_eubucco, load_overrides,
                      match_eubucco, transfer_heights)
from .scene import Building, build_scene
from .terrain import Terrain, load_terrain
from . import tiled as tiled_mod
from .tiled import assign_tiles, build_overview, build_tiles
from .tiles import Tiling, halves

log = logging.getLogger("pipeline")
REPO = Path(__file__).resolve().parents[2]
CELL_M = 10.0
TERRAIN_EXTRA_M = 20.0     # terrain reaches this far beyond the context ring
MIN_PIECE_M2 = 8.0
MIN_TOWER_M2 = 2.0         # a small tower outline stays from this area (brief 24, rule 5)
TOWER_OVERLAP_MAX = 0.3   # a tower outline that lies more than this share inside a building is a part of that building: left out
# brief 113 (`eubucco_fill_roofs: pitched`): which fill outlines become a rectangle
FILL_RECT_MAX_M2 = 400.0
FILL_RECT_MIN_FILL = 0.80   # outline area over the area of its minimum rotated rectangle
FILL_RECT_MAX_CUT = 0.10    # share of the rectangle that other outlines and the scene edge may take


def _osm_sort_key(osm, seq, eub_id=""):
    if osm is None:     # a EUBUCCO-only building comes after all OSM objects, in the order of its EUBUCCO id
        return (2, 0, seq, str(eub_id))
    kind, num = osm.split("/")
    return (0 if kind == "way" else 1, int(num), seq)


def _make_items(feats, half_ctx):
    """Repair footprints, filter by the representative point, attach parts. Return outline items
    and part items (each a dict with osm, tags, poly)."""
    hcx, hcy = halves(half_ctx)
    clip = box(-hcx, -hcy, hcx, hcy)

    def pieces(raw, small_tower=False):
        out = []
        for oid, tags, geom in raw:
            for k, p in enumerate(repair(geom, MIN_TOWER_M2 if small_tower else 1.0)):
                p = shapely.make_valid(p.simplify(0.1, preserve_topology=True))
                for q in repair(p):
                    rp = q.representative_point()
                    if abs(rp.x) <= hcx and abs(rp.y) <= hcy:
                        # keep the footprint inside the terrain: no volumes beyond the apron
                        for r in repair(q.intersection(clip), MIN_TOWER_M2 if small_tower else MIN_PIECE_M2):
                            out.append({"osm": oid, "tags": {**tags, "building": "tower"} if small_tower else tags, "poly": r,
                                        **({"small_tower": True} if small_tower else {})})
        return out
    outlines, parts = pieces(feats["buildings"]), pieces(feats["parts"])
    towers = pieces(feats.get("towers", []), small_tower=True)
    if towers:
        solid = unary_union([o["poly"] for o in outlines + parts])
        towers = [t for t in towers if t["poly"].intersection(solid).area <= TOWER_OVERLAP_MAX * t["poly"].area]
        outlines += towers
    # a part belongs to the outline that holds at least half of its area
    tree = STRtree([o["poly"] for o in outlines])
    attached, orphans = [], []
    for part in parts:
        best, best_cover = None, 0.5
        for j in tree.query(part["poly"]):
            cover = outlines[j]["poly"].intersection(part["poly"]).area / part["poly"].area
            if cover >= best_cover:
                best, best_cover = j, cover
        (attached if best is not None else orphans).append((best, part))
    return outlines, attached, [p for _, p in orphans]


def _outline_pieces(outlines, part_items):
    """The records to draw: each outline minus its parts (the remainder; nothing when the parts cover it), then the parts."""
    covered = {}
    for part in part_items:
        covered.setdefault(id(part["parent"]), []).append(part["poly"])
    final = []
    for o in outlines:
        polys = covered.get(id(o))
        pieces = [o["poly"]]
        if polys:
            pieces = [q for q in repair(o["poly"].difference(unary_union(polys)), MIN_PIECE_M2)]
        for q in pieces:
            # the pieces of one outline share one kind: the outline decides, not each piece (brief 09: one way was
            # listed as context and as building). A single piece keeps its own point, as before.
            final.append({**o, "poly": q, **({"anchor": o["poly"]} if len(pieces) > 1 else {})})
    return final + part_items


def _group_pieces(final, part_items):
    """Brief 28. Every piece of an outline that has parts (its remainder, its parts, a second item of the same OSM object) gets
    `parent`: the OSM id of the outline. Records and fids stay as they are. A part's `parent` changes from the outline item to
    its OSM id. Return {parent OSM id: name of the outline or None}: a part without a name takes it."""
    parent_name = {p["parent"]["osm"]: p["parent"]["tags"].get("name") for p in part_items}
    part_ids = {id(p) for p in part_items}
    for it in final:
        if id(it) in part_ids:
            it["parent"] = it["parent"]["osm"]
        elif it["osm"] in parent_name:
            it["parent"] = it["osm"]
    return parent_name


def _fill_rectangle(poly, blockers, clip):
    """Brief 113: the clean outline of a compact fill outline, or None. The minimum rotated rectangle, scaled about its centre to
    the area of the outline, without what lies on `blockers` or outside `clip`."""
    if poly.interiors or poly.area > FILL_RECT_MAX_M2:
        return None
    mrr = poly.minimum_rotated_rectangle
    if poly.area < FILL_RECT_MIN_FILL * mrr.area:
        return None
    k = (poly.area / mrr.area) ** 0.5
    rect = shapely.affinity.scale(mrr, k, k, origin=mrr.centroid)
    near = np.array(blockers, dtype=object)
    near = near[shapely.intersects(near, rect)] if len(near) else near
    free = rect.difference(shapely.union_all(near)) if len(near) else rect
    pieces = repair(free.intersection(clip), MIN_PIECE_M2)
    best = max(pieces, key=lambda p: p.area, default=None)
    if best is None or rect.area - best.area > FILL_RECT_MAX_CUT * rect.area:
        return None
    return best


def _eubucco_fill(rows, osm_polys_3035, e0, n0, half_ctx, crs="EPSG:3844", pitched_blockers=None):
    """Items for EUBUCCO rows that overlap no OSM building (heights.eubucco_only). The outline is the
    machine outline, simplified; the roof is flat (rough outlines do not carry a roof model).
    `pitched_blockers` (brief 113): the OSM outlines and parts in local metres. With it, a compact outline becomes a rectangle
    without a `roof:shape` tag, so that the rules of roofs.md choose its roof. None: no change."""
    back = Transformer.from_crs(3035, crs, always_xy=True)
    hcx, hcy = halves(half_ctx)
    clip = box(-hcx, -hcy, hcx, hcy)
    items, n_rect = [], 0
    blockers = None if pitched_blockers is None else list(pitched_blockers)
    for j in eubucco_only(osm_polys_3035, rows):
        r = rows[j]
        g = shapely.transform(r["geom"], lambda c: np.column_stack(back.transform(c[:, 0], c[:, 1])) - [e0, n0])
        g = shapely.make_valid(g.simplify(FILL_SIMPLIFY_M, preserve_topology=True))
        for q in repair(g):
            rp = q.representative_point()
            if abs(rp.x) > hcx or abs(rp.y) > hcy:
                continue
            for k, piece in enumerate(repair(q.intersection(clip), MIN_PIECE_M2)):
                tags = {"building": "yes", "roof:shape": "flat"}
                if blockers is not None:
                    rect = _fill_rectangle(piece, blockers, clip)
                    if rect is not None:
                        piece, tags = rect, {"building": "yes"}
                        n_rect += 1
                    blockers.append(piece)
                items.append({
                    "osm": None, "eub_id": r["id"], "tags": tags, "poly": piece,
                    "levels": None, "eave_hint": None, "height_m": float(np.clip(r["height"], MIN_H, MAX_H)),
                    "height_method": "eubucco_estimate",
                    "height_source": {"dataset": "EUBUCCO v0.2", "id": r["id"], "interval_m": r["interval"],
                                      "source": r["source"], "footprint": "EUBUCCO, no OSM building"},
                    "source": {"dataset": "EUBUCCO v0.2", "id": r["id"]}})
    log.info("EUBUCCO fill: %d footprints added", len(items))
    if blockers is not None:
        log.info("EUBUCCO fill roofs: %d of %d outlines became rectangles", n_rect, len(items))
    return items


def _fill_skip(items, skip, water):
    """town.yaml `eubucco_fill_skip: {on_water: true, ids: {<EUBUCCO id>: note}}`: drop machine outlines that are no building. `on_water`: at least half
    of the outline lies on `water` (a list of polygons, None allowed): a ship that was moored when the source image was taken. `ids`: reviewed by eye.
    Only EUBUCCO fill items (`osm` None) can go. An id that matches nothing is an error."""
    unknown = set(skip) - {"on_water", "ids"}
    ids = {str(i) for i in skip.get("ids") or {}}
    missing = ids - {it.get("eub_id") for it in items if it["osm"] is None}
    if unknown or missing:
        raise ValueError(f"eubucco_fill_skip: unknown keys {sorted(unknown)}, ids not in the scene {sorted(missing)}")
    wet = unary_union([shapely.make_valid(w) for w in water if w is not None and not w.is_empty]) if skip.get("on_water") else None
    keep, n_wet, n_id = [], 0, 0
    for it in items:
        if it["osm"] is None and it.get("eub_id") in ids:
            n_id += 1
        elif it["osm"] is None and wet is not None and it["poly"].intersection(wet).area >= 0.5 * it["poly"].area:
            n_wet += 1
        else:
            keep.append(it)
    log.info("EUBUCCO fill skip: %d footprints on water, %d by id", n_wet, n_id)
    return keep


def _fill_heights(items, overrides):
    """Brief 151: a `heights.json` key that is an EUBUCCO id (no "/") gives the reviewed height of a fill outline, which has no OSM id. Only the
    height changes (`height_m` and an optional `note`): outline and roof rules stay. An id that matches no fill item is an error."""
    ov = {k: v for k, v in overrides.items() if "/" not in k}
    bad = {k for k, v in ov.items() if "height_m" not in v or set(v) - {"height_m", "note"}}
    missing = set(ov) - {it.get("eub_id") for it in items if it["osm"] is None}
    if bad or missing:
        raise ValueError(f"heights.json: fill entries with wrong keys {sorted(bad)}, ids not in the fill {sorted(missing)}")
    for it in items:
        if it["osm"] is None and it.get("eub_id") in ov:
            v = ov[it["eub_id"]]
            it.update(height_m=float(np.clip(v["height_m"], MIN_H, MAX_H)), height_method="override",
                      height_source={"dataset": "towns overrides", "id": it["eub_id"], "note": v.get("note", ""),
                                     "footprint": it["height_source"]["footprint"]})
    if ov:
        log.info("heights.json: %d fill outlines got a reviewed height", len(ov))


def overrides_dir(cfg, town_dir):
    """town.yaml `overrides` (brief 131): the overrides folder, relative to the town folder. A scene that holds another town reads its files."""
    return Path(town_dir) / cfg.get("overrides", "overrides")


def detail_box(cfg, fwd, e0, n0):
    """town.yaml `detail: {centre: {lon, lat}, size_m}` (brief 131): a square inside a wider scene that holds a town. The aerial stages (roof colour,
    trees, yard green, ground photo), the old core of `roofs` and the demo photo positions use this square. Return None without the key, else
    {dx, dy: the centre in local metres; half; size_m}."""
    d = cfg.get("detail")
    if not d:
        return None
    e, n = fwd.transform(d["centre"]["lon"], d["centre"]["lat"])
    return {"dx": e - e0, "dy": n - n0, "half": d["size_m"] / 2, "size_m": d["size_m"]}


def in_detail(buildings, det):
    """The buildings whose representative point lies in the detail square; all of them without one. The rule of `_make_items`."""
    if not det:
        return buildings
    out = []
    for b in buildings:
        c = b.poly.representative_point()
        if abs(c.x - det["dx"]) <= det["half"] and abs(c.y - det["dy"]) <= det["half"]:
            out.append(b)
    return out


def _shifted(g, dx, dy):
    return None if g is None else shapely.affinity.translate(g, dx, dy)


def _shifted_buildings(buildings, dx, dy):
    """Shallow copies with a moved outline: the originals stay."""
    out = []
    for b in buildings:
        c = copy.copy(b)
        c.poly = _shifted(b.poly, dx, dy)
        out.append(c)
    return out


AERIAL_EXPORT_HOOK = None       # set by `pipeline aerial-export` (aerial_export.hook); None in a normal build


def _flatten(cfg, elev, half, cell, items, feats, meshes, terrain_box):
    """Terrain.md section 13. The ground of a mesh relief and of a rampart is left as it is, and so are the water nodes."""
    wet = [g for g in feats["water"] if g is not None and not g.is_empty]
    keep = []
    for m in meshes:
        d = m["data"]
        if "relief_z" in d:
            x0, y0, step = d["relief_x0y0step"]
            ny, nx = d["relief_z"].shape
            dx, dy = m["shift"]
            keep.append(box(x0 + dx, y0 + dy, x0 + dx + step * (nx - 1), y0 + dy + step * (ny - 1)))
    if (cfg.get("walls") or {}).get("profile") == "rampart" and feats["walls"]:
        keep += walls_mod.wall_lines(feats["walls"], terrain_box, shapely.Polygon())
    ids = (cfg.get("terrain") or {}).get("flatten_also") or []      # brief 148, contract v2.64
    missing = sorted(set(ids) - {it["osm"] for it in items})
    if missing:
        raise ValueError(f"terrain.flatten_also: not in the scene: {missing}")
    return flatten_mod.flatten(elev, half, cell, [it["poly"] for it in items], water=shapely.make_valid(unary_union(wet)) if wet else None,
                               keep=unary_union(keep) if keep else None, box=terrain_box, also=[it["poly"] for it in items if it["osm"] in ids])


def osm_bbox(back, e0, n0, half_ctx):
    """The lon/lat box of the OSM crop of a scene (half sides with the buffer) and its short tag."""
    hcx, hcy = halves(half_ctx)
    corners = [back.transform(e0 + ax * (hcx + 60), n0 + ay * (hcy + 60)) for ax in (-1, 1) for ay in (-1, 1)]
    bbox = (min(c[0] for c in corners), min(c[1] for c in corners), max(c[0] for c in corners), max(c[1] for c in corners))
    # the crop name holds the bbox: a wider scene of the same town must not reuse a smaller crop
    return bbox, hashlib.sha1(",".join(f"{v:.5f}" for v in bbox).encode()).hexdigest()[:6]


def build_town(town_yaml, out_dir=None):
    """Build one town. town.yaml `sources_lock: <file name>` (optional) names the lock copy of this town's pins, in the folder of
    `sources.lock.json`: a town outside Romania keeps its pins apart from the Romanian ones (brief 42). Default: `sources.lock.json`."""
    cfg = yaml.safe_load(Path(town_yaml).read_text(encoding="utf-8"))
    lock = cfg.get("sources_lock")
    saved = fetch.LOCK
    if lock:
        fetch.LOCK = fetch.LOCK.with_name(lock)
    try:
        manifest = _build_town(town_yaml, out_dir, cfg)
        if cfg.get("photos") and not AERIAL_EXPORT_HOOK:       # (`aerial-export` writes no release, so it adds no photos) brief P01, contract v2.34: the same function as the `photos` command, so both give the same bytes
            from . import photos as photos_mod
            manifest = photos_mod.run(town_yaml, out_dir or REPO / "viewer/public/towns" / cfg["id"], REPO)
        return manifest
    finally:
        fetch.LOCK = saved


def _build_town(town_yaml, out_dir, cfg):
    t0 = time.time()
    town_dir = Path(town_yaml).resolve().parent
    tid, seed = cfg["id"], cfg.get("seed", 1)
    size, buf = cfg["size_m"], cfg["buffer_m"]
    if isinstance(size, list):       # a rectangle [width, depth] (scene contract v2.38, brief T09): an area scene only
        if len(size) != 2 or cfg.get("kind") != "area":
            raise ValueError("size_m may be a pair [width, depth] for an area scene only")
        size = tuple(float(v) for v in size)
    sx, sy = halves(size)
    half_det = (sx / 2, sy / 2) if sx != sy else sx / 2
    half_ctx = (sx / 2 + buf, sy / 2 + buf) if sx != sy else sx / 2 + buf
    # tile_m: tiled release (scene contract v2). forest: wooded ground and instanced trees.
    tiling = Tiling(size, cfg["tile_m"]) if cfg.get("tile_m") else None
    if tiling and buf:
        raise ValueError("a tiled scene has no context ring: set buffer_m to 0")
    use_forest = bool(cfg.get("forest", False))
    if use_forest and not tiling:
        raise ValueError("forest needs a tiled scene: set tile_m")
    kind = cfg.get("kind", "town")      # scene contract v2.31: `area` is a mountain scene (docs/specs/trails.md)
    if kind not in ("town", "area"):
        raise ValueError(f"kind must be town or area, not {kind!r}")
    if kind == "area" and not (tiling and use_forest):
        raise ValueError("kind area needs a tiled scene with forest: set tile_m and forest: true")
    cell_m = float((cfg.get("terrain") or {}).get("cell_m", CELL_M))
    if cell_m <= 0 or any(abs(v / 2 / cell_m - round(v / 2 / cell_m)) > 1e-9 for v in (sx, sy)):
        raise ValueError(f"terrain.cell_m {cell_m} must divide half the scene size {size}")
    lon0, lat0 = cfg["centre"]["lon"], cfg["centre"]["lat"]
    # town.yaml keys of brief 42 (docs/guide/porting-gaps.md); each default gives the behaviour of the Romanian towns
    crs = cfg.get("crs", "EPSG:3844")                                   # the metric grid of the scene (any projected CRS in metres)
    osm_url = (cfg.get("osm") or {}).get("url", fetch.OSM_URL)
    height_source = (cfg.get("heights") or {}).get("source", "eubucco")
    if height_source not in ("eubucco", "none", "open_buildings"):
        raise ValueError(f"heights.source must be eubucco, open_buildings or none, not {height_source!r}")
    if cfg.get("labels") and cfg.get("kind") != "area":
        raise ValueError("labels: only an area scene has place labels")
    if height_source == "eubucco" and not cfg.get("eubucco_region"):
        raise ValueError("heights.source eubucco needs `eubucco_region` (the NUTS 2 code); set heights: {source: none} outside the EUBUCCO area")
    if height_source != "eubucco" and (cfg.get("eubucco_fill") or cfg.get("eubucco_transfer")):
        raise ValueError("eubucco_fill and eubucco_transfer need heights.source eubucco")
    if "eubucco_fill_roofs" in cfg and (cfg["eubucco_fill_roofs"] != "pitched" or not cfg.get("eubucco_fill")):
        raise ValueError(f"eubucco_fill_roofs must be pitched and needs eubucco_fill: true, not {cfg['eubucco_fill_roofs']!r}")
    canopy_cfg = cfg.get("trees")      # contract v2.62: crowns from a canopy height map
    if canopy_cfg is not None:
        if canopy_cfg.get("source") != "canopy_height" or not canopy_cfg.get("tile"):
            raise ValueError(f"trees must be {{source: canopy_height, tile: ...}}, not {canopy_cfg!r}")
        if not tiling or (cfg.get("aerial") or {}).get("trees"):
            raise ValueError("trees.source canopy_height needs a tiled scene without aerial.trees")
    sea_level = float((cfg.get("sea") or {}).get("level_m", sea_mod.SEA_LEVEL_M))
    if crs != "EPSG:3844" and cfg.get("aerial") and "/" not in str(cfg["aerial"].get("source", "")):
        raise ValueError("the MApN service covers Romania in EPSG:3844: another crs needs `aerial.source: <provider>/<town>`")
    out_dir = Path(out_dir) if out_dir else REPO / "viewer/public/towns" / tid

    # 2. fetch
    pbf, osm_src = fetch.ensure(osm_url, fetch.LICENCES["osm"])
    eubs, eub_src = [], None
    if height_source == "eubucco":      # one region code, or a list for a scene on a region border (brief 134)
        regions = cfg["eubucco_region"] if isinstance(cfg["eubucco_region"], list) else [cfg["eubucco_region"]]
        eubs = [fetch.ensure(fetch.EUBUCCO_URL.format(r=r), fetch.LICENCES["eubucco"]) for r in regions]
        eub_src = [src for _, src in eubs] if isinstance(cfg["eubucco_region"], list) else eubs[0][1]
    fwd, e0, n0 = to_local_transformer(lon0, lat0, crs)
    back = Transformer.from_crs(crs, 4326, always_xy=True)
    # GLO-30: every tile that touches the terrain window (gap 4; one tile for all Romanian towns)
    extra = 0.0 if tiling else TERRAIN_EXTRA_M     # a tiled scene ends at its tile edge
    half_ter = half_ctx + extra if not isinstance(half_ctx, tuple) else tuple(h + extra for h in half_ctx)
    htx, hty = halves(half_ter)
    cst = [back.transform(e0 + ax * (htx + 150), n0 + ay * (hty + 150)) for ax in (-1, 1) for ay in (-1, 1)]
    dem, dem_src = fetch.ensure_dem_tiles(
        (min(c[0] for c in cst), min(c[1] for c in cst), max(c[0] for c in cst), max(c[1] for c in cst)))
    hcx, hcy = halves(half_ctx)
    bbox, box_tag = osm_bbox(back, e0, n0, half_ctx)
    crop = fetch.crop_osm(pbf, bbox, fetch.WORK / tid / f"crop-{osm_src['sha256'][:8]}-{box_tag}.osm")

    # 3. features
    raw = read_osm(crop, lon0, lat0, crs)
    correct_tags(raw, cfg.get("osm_tags"))
    # a thin city_wall polygon becomes a wall only when this town draws walls (tiled scene with `walls:`); otherwise it stays a building
    feats = split_features(raw, half_ctx, forest=use_forest, wall_polygons=bool(tiling and cfg.get("walls")), pistes=kind == "area",
                           wall_thin_m=float((cfg.get("walls") or {}).get("thin_max_m", walls_mod.THIN_MAX_M)))
    trails = trails_mod.collect(raw, half_ter) if kind == "area" else None      # routes, pistes, lifts, places (trails.md sections 5 to 8)
    outlines, attached, orphans = _make_items(feats, half_ctx)
    outlines += orphans
    log.info("buildings: %d outlines (%d orphan parts), %d attached parts", len(outlines), len(orphans), len(attached))

    # 4. heights
    to3035 = Transformer.from_crs(crs, 3035, always_xy=True)
    def p3035(poly):
        return shapely.transform(poly, lambda c: np.column_stack(to3035.transform(c[:, 0] + e0, c[:, 1] + n0)))
    corners35 = [to3035.transform(e0 + ax * (hcx + 100), n0 + ay * (hcy + 100)) for ax in (-1, 1) for ay in (-1, 1)]
    box35 = (min(c[0] for c in corners35), min(c[1] for c in corners35), max(c[0] for c in corners35), max(c[1] for c in corners35))
    if height_source == "eubucco":
        rows = [row for path, _ in eubs for row in load_eubucco(path, box35)]
        polys35 = [p3035(o["poly"]) for o in outlines]
        matches = match_eubucco(polys35, rows)
        log.info("EUBUCCO matches: %d of %d outlines; F11 check: %s", len(matches), len(outlines), match_eubucco.stats)
    else:       # heights.source none: no height file; the chain runs on overrides, OSM tags and defaults
        rows, polys35, matches = [], [], {}
        log.info("heights.source none: no EUBUCCO match")
    # eubucco_transfer: area-weighted height from the overlapping EUBUCCO polygons (brief 14). Off by default.
    transfers = transfer_heights(polys35, rows) if cfg.get("eubucco_transfer") else None
    if transfers is not None:
        log.info("EUBUCCO area transfer: %d outlines can take a height", sum(i not in matches for i in transfers))
    ov_dir = overrides_dir(cfg, town_dir)
    overrides = load_overrides(ov_dir)
    raster = None
    if height_source == "open_buildings":      # contract v2.59
        wx, wy = (int(np.ceil(v)) + 60 for v in halves(half_ctx))
        x, y = round(e0), round(n0)
        ob_path, cfg["_open_buildings"] = open_buildings.ensure_window(tid, cfg["heights"]["tile"], (x - wx, y - wy, x + wx, y + wy), crs)
        raster = open_buildings.heights(ob_path, [o["poly"] for o in outlines], e0, n0)
        log.info("Open Buildings: %d of %d outlines have a height", len(raster), len(outlines))
    assign_heights(outlines, matches, overrides, half_det=half_det, transfers=transfers, raster=raster,
                   tag_check=(cfg.get("heights") or {}).get("tag_check"))
    by_idx = {id(o): o for o in outlines}
    # parts: own tags first, else inherit from the parent outline
    part_items = []
    for j, part in attached:
        part["parent"] = outlines[j]
        part_items.append(part)
    pending = assign_heights(part_items, {}, overrides, finish=False, half_det=half_det)
    for part in pending:
        par = part["parent"]
        part.update(height_m=par["height_m"], eave_hint=par["eave_hint"], levels=par["levels"],
                    height_method=par["height_method"],
                    height_source={**par["height_source"], "inherited_from": par["osm"]})
        part["tags"] = {**part["tags"]}
    final = _outline_pieces(outlines, part_items)
    # groups (brief 28): every piece of an outline that has parts (the remainder, the parts, a second item of the same way) names
    # the outline in `parent`. Records and fids stay as they are; the viewer and `buildings.json` `groups` do the rest.
    parent_name = _group_pieces(final, part_items)
    bare = {o["osm"] for o in final if o.get("parent") == o["osm"]}      # outlines with a remainder piece
    shared = Counter(it["osm"] for it in final if it["osm"])
    log.info("groups: %d raw part features, %d part pieces, %d outlines with parts, %d fully covered (no remainder piece), %d orphan parts (%d touch an outline), "
             "%d osm ids on more than one record (%d records)", len(feats["parts"]), len(part_items), len(parent_name), len(parent_name) - len(bare),
             len(orphans), sum(any(o["poly"].intersection(p["poly"]).area > 0.01 for o in outlines if all(o is not q for q in orphans)) for p in orphans),
             sum(n > 1 for n in shared.values()), sum(n for n in shared.values() if n > 1))
    # eubucco_fill: EUBUCCO footprints that overlap no OSM building enter the scene (brief 14). Off by default.
    if cfg.get("eubucco_fill"):
        final += _eubucco_fill(rows, polys35 + [p3035(p["poly"]) for p in part_items], e0, n0, half_ctx, crs,
                               pitched_blockers=[o["poly"] for o in outlines + part_items] if "eubucco_fill_roofs" in cfg else None)
    _fill_heights(final, overrides)

    # 5. terrain (needed for the origin elevation): docs/specs/terrain.md
    terrain_src = (cfg.get("terrain") or {}).get("source", "gedtm30")
    gedtm_path = None
    if terrain_src == "gedtm30":
        cs = [back.transform(e0 + ax * (htx + 150), n0 + ay * (hty + 150)) for ax in (-1, 1) for ay in (-1, 1)]      # the scene, the buffer, 20 m and a margin for the resampling
        gedtm_path, gedtm_src = fetch.ensure_gedtm30(
            (cfg.get("terrain") or {}).get("window", tid), (min(c[0] for c in cs), min(c[1] for c in cs), max(c[0] for c in cs), max(c[1] for c in cs)))
    elif gedtm_path is None and terrain_src != "glo30":
        raise ValueError(f"terrain.source must be gedtm30 or glo30, not {terrain_src!r}")
    if terrain_src == "glo30":
        # the T1 check still needs a GEDTM30 window to compare with: use it when it is pinned
        pinned = fetch.SOURCES / f"gedtm30_{(cfg.get('terrain') or {}).get('window', tid)}_window.tif"
        gedtm_path = pinned if pinned.exists() else None
    # an area scene: T1 compares the two sources outside the wooded polygons (trails.md section 3); they are known from the features
    open_ground = None
    if kind == "area":
        parts = [g for g in feats["forest"] if g is not None and not g.is_empty]
        open_ground = shapely.make_valid(unary_union(parts)) if parts else shapely.Polygon()
    elev = load_terrain(terrain_src, gedtm_path, dem, e0, n0, half_ter, cell_m, crs, open_ground=open_ground)
    cfg["_meshes"] = meshes = load_meshes(ov_dir / "meshes.yaml", e0, n0, box(-htx, -hty, htx, hty))      # docs/specs/mesh-landmarks.md
    if (cfg.get("terrain") or {}).get("flatten"):      # brief 140, contract v2.61: no false hill under a large building
        elev = _flatten(cfg, elev, half_ter, cell_m, final, feats, meshes, box(-htx, -hty, htx, hty))
    elev = patch_relief(meshes, elev, htx, hty, cell_m)
    probe = Terrain(half_ter, cell_m, elev, 0.0)
    elevation0 = float(probe.height(0.0, 0.0))
    terrain = Terrain(half_ter, cell_m, elev, elevation0)
    terrain_box = box(-htx, -hty, htx, hty)
    sea = sea_setup(raw, feats, terrain, terrain_box, elevation0, sea_level)
    if cfg.get("eubucco_fill_skip"):
        final = _fill_skip(final, cfg["eubucco_fill_skip"], [*feats["water"], sea["geom"] if sea else None])

    # brief 116: the reviewed skyline objects and open basins; a basin and a replaced outline are no buildings
    cfg["_objects"] = industry.load_industry(ov_dir / "industry.yaml", halves(half_det))
    basins = industry.load_basins(ov_dir / "basins.yaml")
    if (cfg["_objects"] or basins) and not tiling:
        raise ValueError("industry.yaml and basins.yaml need a tiled scene (tile_m in town.yaml)")
    unknown = set(cfg.get("industry") or {}) - {"tanks"}
    if unknown:
        raise ValueError(f"town.yaml industry: unknown keys {sorted(unknown)}")
    final, cfg["_rims"] = industry.take_out(final, basins, cfg["_objects"])
    if cfg["_objects"] or basins:
        log.info("industry: objects %s, %d basins", dict(sorted(Counter(r["kind"] for r in cfg["_objects"]).items())), len(basins))

    # buildings -> contract records
    hdx, hdy = halves(half_det)
    final.sort(key=lambda it: _osm_sort_key(it["osm"], 0, it.get("eub_id", "")))
    buildings = []
    for k, it in enumerate(final, start=1):
        c = it.get("anchor", it["poly"]).representative_point()
        ctx = abs(c.x) > hdx or abs(c.y) > hdy
        buildings.append(Building(
            fid=k, osm=it["osm"], poly=it["poly"], kind="context" if ctx else "building",
            name=it["tags"].get("name") or parent_name.get(it.get("parent")), tags=it["tags"], height_m=it["height_m"], levels=it["levels"],
            eave_hint=it["eave_hint"], roof_ov=it.get("roof_ov"), height_method=it["height_method"], height_source=it["height_source"],
            source=it.get("source"), anchor=it.get("anchor"), parent=it.get("parent"),
            parent_name=parent_name.get(it.get("parent"))))

    # town.yaml `roofs`: inside `old_core_radius_m` of the centre, and for the OSM ids in `keep_pitched`, a tall untagged
    # building keeps a pitched roof (roofs.md section 10): an old core has no flat blocks of 18 m.
    roof_cfg = cfg.get("roofs") or {}
    core_r, keep = roof_cfg.get("old_core_radius_m"), set(roof_cfg.get("keep_pitched") or [])
    cfg["_detail"] = det = detail_box(cfg, fwd, e0, n0)
    ox, oy = (det["dx"], det["dy"]) if det else (0.0, 0.0)
    for b in buildings:
        c = b.poly.representative_point()
        b.keep_pitched = b.osm in keep or (core_r is not None and float(np.hypot(c.x - ox, c.y - oy)) <= core_r)

    # The aerial stages fit and rank on the buildings as they are before the landmark, sign and mesh replacements, so that a model
    # edit does not move the shift or recolour other roofs (project audit 2026-12-24, item 5). The results go to the finished buildings.
    stable = list(buildings)

    buildings = apply_landmarks(ov_dir / "landmarks.yaml", buildings,
                                [(o["osm"], o["poly"]) for o in outlines + part_items], terrain, lines=feats["lines"], walls=feats["barrier_walls"], origin=(ox, oy),
                                areas=((o, g) for o, _, g, _ in raw["polys"]))

    if cfg.get("overview_landmark_skip"):     # brief 159: [area m2, edge m]; the far view leaves out the small triangles of the models (windows, posts)
        for b in buildings:
            if b.model is not None:
                b.model.overview_skip = tuple(float(v) for v in cfg["overview_landmark_skip"])
    buildings = add_sign(ov_dir / "landmarks.yaml", buildings, feats["points"], terrain)
    buildings = add_meshes(meshes, buildings, elevation0)

    if (cfg.get("industry") or {}).get("tanks"):      # brief 116: round tanks get their own roof and colours
        for b in buildings:
            b.tank = b.model is None and b.kind == "building" and industry.is_tank(b.tags, b.poly)
        log.info("industry: %d tanks", sum(b.tank for b in buildings))

    # aerial stage (brief 36): roof colour from the pinned orthophoto. Off unless town.yaml sets `aerial: {roof_colour: true}`.
    if (cfg.get("aerial") or {}).get("roof_colour"):
        from . import aerial as aerial_mod
        sid, grade, near = aerial_mod.source_id(cfg), cfg["aerial"].get("grade"), in_detail(stable, det)
        if grade and grade.get("haze_map"):      # a file beside town.yaml, written by scripts/haze_map.py
            grade = {**grade, "haze_map": json.loads((ov_dir.parent / grade["haze_map"]).read_text())}
        if cfg["aerial"].get("roof_shift") == "field":      # contract v2.71: the field of the ground photo, for a scene where one shift does not fit
            aerial_mod.set_grade(sid, grade)
            cfg["_photo_field"] = _photo_field(aerial_mod, sid, near, e0, n0, cfg["size_m"])
        cfg["_aerial"] = aerial_mod.apply_roof_colour(in_detail(buildings, det), e0, n0, sid, grade=grade, stable=near, field=cfg.get("_photo_field"), clay_a=cfg["aerial"].get("clay_a"))
    if "eubucco_fill_roofs" in cfg:      # brief 113: an irregular fill outline loses the flat tag only under a trusted tile colour
        for b in buildings:
            if b.osm is None and b.source and b.aerial and b.aerial.method == "trusted" and b.aerial.family in ("red", "brown"):
                b.tags.pop("roof:shape", None)

    # surfaces
    def merged(key):
        g = unary_union([x for x in feats[key] if x is not None and not x.is_empty])
        return shapely.make_valid(g).intersection(terrain_box).simplify(0.2) if not g.is_empty else g
    plaza, road, water, green = (merged(k) for k in ("plaza", "road", "water", "green"))
    # bridges (brief 24): a way with a deck draws no ground surface under it. The decks come first: they need the water. A bridge
    # without a deck (shorter than 4 m inside the terrain box) stays a road on the ground.
    decks = bridges_mod.build_decks(feats["bridges"], terrain, water, feats["under"], terrain_box)
    deck_area = shapely.unary_union([d["footprint"] for d in decks]) if decks else shapely.Polygon()
    if cfg["_rims"]:       # brief 116: a basin holds water inside its rim; no other ground surface lies in it
        basin = shapely.unary_union([poly for poly, _ in cfg["_rims"]])
        water = water.difference(basin).union(shapely.unary_union([shapely.Polygon(industry.rim_inner(poly)) for poly, wet_ in cfg["_rims"] if wet_]))
        green, road, plaza = (g.difference(basin) for g in (green, road, plaza))
    if not deck_area.is_empty:
        plaza, road = plaza.difference(deck_area), road.difference(deck_area)
    if sea:     # a road or a path drawn over the sea (a pier mapped as a highway) lies under the sea surface: it leaves the ground layers
        plaza, road, green = (g.difference(sea["geom"]) for g in (plaza, road, green))
    # brief 154: a tree of the photo may stand on a plaza, but not on a carriageway, a track or a monument (the carriageways before the plaza cut)
    from .aerial_green import MONUMENT_CLEAR_M
    carriage = [g for g in (road, merged("main_road"), merged("rails"), merged("trams"), water) if not g.is_empty]
    carriage += [g.buffer(MONUMENT_CLEAR_M) for g in feats["monuments"]]
    crown_plaza = plaza.difference(shapely.union_all(carriage).buffer(0.5)) if carriage else plaza
    road = road.difference(plaza)
    main_road = merged("main_road").difference(plaza)
    if not deck_area.is_empty:
        main_road = main_road.difference(deck_area)
    if sea:
        main_road = main_road.difference(sea["geom"])
    # The sea comes from the coastline, not from a water polygon: without it the tree stage reads dark water as crowns (Constanța, 2026-12-21).
    wet = water if not sea else (sea["geom"] if water is None or water.is_empty else water.union(sea["geom"]))
    aerial_extra = aerial_green_step(cfg, (cfg.get("aerial") or {}).get("source") or tid, e0, n0, half_ctx, buildings, feats, plaza, road, main_road, wet, green, merged("forest"), crown_plaza)
    canopy_tint = None
    if canopy_cfg is not None:
        aerial_extra, canopy_tint = canopy_step(cfg, e0, n0, crs, half_ctx, buildings, feats, (road, plaza, main_road, wet))
    if AERIAL_EXPORT_HOOK:      # brief 95: `aerial-export` stops the build here and writes the aerial layers
        return AERIAL_EXPORT_HOOK(cfg, e0, n0, crs, osm_src, buildings, aerial_extra)
    surfaces = [("green", "green", green, 0.05), ("water", "water", water, 0.05),
                ("roads", "road", road, 0.10), ("roads", "plaza", plaza, 0.10)]
    look_stats = None
    if (cfg.get("roads") or {}).get("style") == "detailed":      # brief 107 (experiment): carriageway tones, pavement, markings
        if not tiling:
            log.warning("roads.style detailed needs a tiled scene: ignored")
        else:
            built_u = unary_union([b.poly for b in buildings]).buffer(0.3)
            other = unary_union([g for g in (plaza, water, deck_area, sea["geom"] if sea else None) if g is not None and not g.is_empty])
            parts, look_stats = roadlook_mod.build(feats["road_ways"], road, terrain_box, built_u, other, area=(kind == "area"))
            if kind == "area":      # the photo covers `roads`: the carriageways lie again in `roads_top`, which takes no photo
                surfaces += [("roads_top", k, parts[k], 0.11) for k in ("road_asphalt", "road_sett", "road_earth") if k in parts]
                mark_dy = 0.12
            else:
                i = surfaces.index(("roads", "road", road, 0.10))
                surfaces[i:i + 1] = [("roads", k, parts[k], 0.10) for k in ("road_asphalt", "road_sett", "road_earth") if k in parts]
                if "pavement" in parts:
                    surfaces.append(("roads_top", "pavement", parts["pavement"], 0.09))
                mark_dy = 0.12
            if "road_mark" in parts:
                surfaces.append(("road_marks", "road_mark", parts["road_mark"], mark_dy))
            cfg["_roads_detailed"] = True
            log.info("detailed roads: %s", look_stats)
    # trails (brief 29): narrow earth-toned strips on wooded and green ground, under the roads and squares (a crossing shows the road)
    trails_drawn = []
    for key, colour in (("trail_forest", "trail_forest"), ("trail_green", "trail_green")):
        trail = merged(key)
        if trail.is_empty:
            continue
        cut = [g for g in (road, plaza, water, deck_area, sea["geom"] if sea else None) if g is not None and not g.is_empty]
        if cut:
            trail = trail.difference(unary_union(cut))
        if not trail.is_empty:
            surfaces.append(("roads", colour, trail, 0.09))
            trails_drawn.append(trail)
    # rails (brief 24): railway land under everything, then the tracks on top of the roads (a level crossing: the strip lies over the
    # road, offsets 0.14 and 0.16 m against 0.10 m, and the viewer pulls the layer towards the camera as it does for roads)
    rail_land = merged("rail_land").difference(green)
    if not rail_land.is_empty:
        surfaces.append(("green", "rail_land", rail_land, 0.03))
    for key, dy in (("rails", 0.14), ("trams", 0.16), ("rail_lines", 0.17)):
        strips = merged(key) if key != "rail_lines" else (        # a band 0.3 m wide: a finer simplification than the 0.2 m of `merged`
            shapely.make_valid(unary_union(feats[key])).intersection(terrain_box).simplify(0.03) if feats[key] else shapely.Polygon())
        if not strips.is_empty:
            surfaces.append(("rails", {"trams": "tram", "rail_lines": "rail_line"}.get(key, "rail"), strips, dy))
    if decks:
        log.info("bridges: %d decks, kinds %s, largest deck grade %.0f %%, ramps %d (longest %.0f m), %d with water below, %d over a road or rail", len(decks),
                 dict(Counter(d["kind"] for d in decks)), 100 * max(d["plan"]["grade"] for d in decks),
                 sum(r > 0 for d in decks for r in d["plan"]["ramp_m"]), max(r for d in decks for r in d["plan"]["ramp_m"]),
                 sum(any(c[3] == "water" for c in d["plan"]["clear"]) for d in decks),
                 sum(any(c[3] in ("road", "rail") for c in d["plan"]["clear"]) for d in decks))
    # piste bands (trails.md section 6): drawn in the layer `pistes`, cut out of the wooded ground and the trees. Where a road, a square or water
    # crosses a band, the band leaves a gap: the two layers do not lie at the same height.
    bands = trails["bands"] if trails is not None and not trails["bands"].is_empty else None
    band_stats = {"area_m2": 0.0, "wooded_m2": 0.0, "trees_before": 0, "trees_removed": 0}
    if bands is not None:
        cut = [g for g in (road, plaza, water, deck_area, sea["geom"] if sea else None) if g is not None and not g.is_empty]
        band_draw = shapely.make_valid(bands.difference(unary_union(cut))) if cut else bands
        surfaces.append(("pistes", "piste", band_draw, 0.10))
        band_stats["area_m2"] = float(band_draw.area)
    wood, forest_points = None, np.zeros((0, 2))
    if use_forest:
        wood = merged("forest")
        if not wood.is_empty:
            green = shapely.make_valid(green.difference(wood))
            wood_all = wood
            if bands is not None:
                wood = shapely.make_valid(wood_all.difference(bands))
                band_stats["wooded_m2"] = float(wood_all.intersection(band_draw).area)
            surfaces[0] = ("green", "green", green, 0.05)
            surfaces.insert(1, ("forest", "forest", wood, 0.05))
            # trees only on bare wooded ground: not on roads, paths or buildings
            built = unary_union([b.poly for b in buildings]).buffer(2.0)
            free = shapely.make_valid(wood_all.difference(unary_union([road, plaza.buffer(0.5), water, built, *(t.buffer(1.0) for t in trails_drawn)])))
            if canopy_cfg is not None:      # v2.62: the canopy crowns stand for the wooded ground too; no forest cones
                pass
            elif kind == "area":      # trails.md section 4 and scene contract v2.37: the viewer scatters the trees; the reference rule gives the numbers (no tree is stored)
                zone = bands.buffer(trails_mod.TREE_MARGIN_M) if bands is not None else None
                forest_points, _sizes, removed = forest_mod.scatter_lattice(free, tiling, forest_mod.SPACING_M, seed, forest_mod.MAX_TILE_TREES, zone)
                band_stats.update(trees_before=len(forest_points) + removed, trees_removed=removed)
                cfg["_forest_rule"] = {"mode": "viewer", "spacing_m": forest_mod.SPACING_M, "seed": seed, "cap_per_tile": forest_mod.MAX_TILE_TREES}
            else:
                forest_points = forest_mod.scatter(free, forest_mod.SPACING_M, seed)
    outline_tags = {o["osm"]: o["tags"] for o in outlines + part_items if o["osm"]}
    cfg["_info"] = info_mod.build_info(buildings, feats["points"], outline_tags, feats["named_roads"])      # brief 80
    cfg["_streets"] = streets_mod.build_streets(raw, half_ctx)      # brief 143
    if cfg.get("layers"):       # brief 81: runs after the scene, because the roof stage sets the final `height_m`
        cfg["_layers_fn"] = lambda: layers_mod.build_layers(cfg, buildings, terrain, outline_tags, fwd, e0, n0)
    walls = wall_setup(cfg, feats, buildings, terrain_box)
    if trails is not None:      # lines on the terrain, routes, places, lift supports
        cfg["_trails"] = trail_data = trails_mod.build(trails, terrain, elevation0)
        trail_data["trees_removed"] = band_stats["trees_removed"]
        if cfg.get("labels"):      # contract v2.60
            trail_data["places"]["places"] = trails_mod.with_labels(
                trail_data["places"]["places"], cfg["labels"], lambda lon, lat: np.subtract(fwd.transform(lon, lat), (e0, n0)), trails["half"], terrain)
        log_trails(trail_data, band_stats, trails)
    if tiling:
        # an area: the bands also colour the coarse terrain of the overview, so that the edge of a slope has no dusty halo
        cover_green = shapely.make_valid(green.union(bands)) if bands is not None else green
        harbour_setup(cfg, town_dir, feats, buildings, sea, terrain_box)
        return _finish_tiled(cfg, tiling, buildings, terrain, surfaces, feats, forest_points, seed, t0, out_dir, (main_road, walls, sea, decks, aerial_extra, stable),
                             {"forest": wood, "green": cover_green, "water": water, **({"canopy": canopy_tint} if canopy_tint is not None else {})}, elevation0, lon0, lat0, e0, n0,
                             osm_src, eub_src, dem, dem_src, terrain_src, gedtm_src if terrain_src == "gedtm30" else None)
    if (cfg.get("sea") or {}).get("breakwater") or (overrides_dir(cfg, town_dir) / "cranes.yaml").exists():
        raise ValueError("cranes.yaml and sea.breakwater need a tiled scene (tile_m in town.yaml)")
    layers, bases = build_scene(buildings, terrain, surfaces, feats["trees"], seed, sea, decks, aerial_extra)
    if cfg.get("_layers_fn"):
        cfg["_layers"] = cfg["_layers_fn"]()

    # 7. export
    ortho = _ground_photo(cfg, stable, e0, n0)
    credit = _credits(cfg, osm_src, eub_src, dem, dem_src, terrain_src, gedtm_src if terrain_src == "gedtm30" else None, buildings)
    origin = {"lon": lon0, "lat": lat0, "east": round(e0, 2), "north": round(n0, 2), "elevation": round(elevation0, 2), "crs": crs}
    manifest = write_release(out_dir, cfg, origin, layers, buildings, credit, instances=(aerial_extra or {}).get("instances"), tint=(aerial_extra or {}).get("tint"), ortho=ortho)
    print_summary(manifest, buildings, layers, time.time() - t0, bases)
    return manifest


def log_trails(data, band_stats, coll):
    """The numbers of an area build for the log: lines, routes, lifts (clearance), places, bands, trees removed."""
    s, routes = data["stats"], data["routes"]["routes"]
    log.info("trails: %d lines, %.1f km; by kind %s; km by kind %s", s["lines"], s["line_km"], s["by_kind"], s["line_km_by_kind"])
    kinds = Counter(r["kind"] for r in routes.values())
    log.info("trails: %d routes %s; %d places %s; %d supports", len(routes), dict(kinds), len(data["places"]["places"]),
             dict(Counter(p["kind"] for p in data["places"]["places"])), len(data["supports"]))
    for it, lf in data["lifts"]:
        log.info("lift way/%d %s %r: %.0f m, %d pylon nodes + %d generated + %d added supports, longest span %.0f m, lowest clearance %.1f m at %.0f m, %d samples under the ground",
                 it["wid"], it["tags"]["aerialway"], it["tags"].get("name"), lf["len"], lf["n_pylon"], lf["n_generated"], lf["n_added"], lf["span_max"],
                 lf["clearance_min"], lf["clearance_at"], lf["samples_under"])
    b = band_stats
    log.info("piste bands: %.0f m2 drawn, %.1f %% of it was wooded ground; trees removed %d of %d", b["area_m2"],
             100 * b["wooded_m2"] / b["area_m2"] if b["area_m2"] else 0.0, b["trees_removed"], b["trees_before"])


def aerial_green_step(cfg, tid, e0, n0, half, buildings, feats, plaza, road, main_road, water, green, wood, crown_plaza):
    """Aerial module 2 (brief 43): trees and yard green from the pinned orthophoto, when `aerial: {trees, yard_green}` is on.
    Return None, or {"trees": [(x, y, crown radius)], "yard": geometry, "stats": dict}: the scene and tile code add them within the gzip budget."""
    sw = cfg.get("aerial") or {}
    if not (sw.get("trees") or sw.get("yard_green")):
        return None
    if sw.get("ground_tint") and not sw.get("yard_green"):
        raise ValueError("aerial.ground_tint needs aerial.yard_green")
    from . import aerial_green
    ground = {} if sw.get("ground_tint") else None
    geoms = {"road": unary_union([g for g in (road, plaza, main_road, water) if g is not None and not g.is_empty]),
             "mapped": green, "forest": wood, "plaza": crown_plaza,
             "no_crown": unary_union([g for g in (*feats.get("no_crown", []), water) if g is not None and not g.is_empty])}
    det, osm_trees, stage_cfg = cfg.get("_detail"), feats["trees"], cfg
    if det:      # brief 131: the stage works on a square about (0, 0): move the scene so that the detail centre lies there, and move the result back
        if ground is not None:
            raise ValueError("aerial.ground_tint does not work with `detail`")
        dx, dy, half = det["dx"], det["dy"], det["half"]
        geoms = {k: _shifted(g, -dx, -dy) for k, g in geoms.items()}
        osm_trees = [(x - dx, y - dy) for x, y in osm_trees]
        buildings = _shifted_buildings(in_detail(buildings, det), -dx, -dy)
        field = cfg["_aerial"].get("shift_field")
        if field:
            stage_cfg = {**cfg, "_aerial": {**cfg["_aerial"], "shift_field": {**field, "origin_m": [field["origin_m"][0] - dx, field["origin_m"][1] - dy]}}}
        e0, n0 = e0 + dx, n0 + dy
    plaza_trees = []
    trees, yard, stats = aerial_green.apply(stage_cfg, tid, e0, n0, half, buildings, geoms, osm_trees, ground, plaza_trees)
    if det:
        trees, plaza_trees = ([(round(x + det["dx"], 2), round(y + det["dy"], 2), r) for x, y, r in found] for found in (trees, plaza_trees))
        yard = _shifted(yard, det["dx"], det["dy"])
    cfg["_aerial"]["trees_green"] = stats
    out = {"trees": trees, "plaza_trees": plaza_trees, "yard": yard, "stats": stats}
    if ground is not None:      # brief 49: the ground classes of the tint, and their area in the manifest (`stats.aerial.ground_tint`)
        out["ground"] = ground
        out["ground_stats"] = cfg["_aerial"]["ground_tint"] = {"unclassified_m2": stats.get("ground_unclassified_m2")}
    return out


def canopy_step(cfg, e0, n0, crs, half, buildings, feats, ground):
    """Contract v2.62: the crowns of the canopy height map. `ground`: the road, square, main road and water geometries. No centre lies on them
    or on a building. Each OSM tree with canopy at its point takes the radius and height of the canopy (`feats["trees"]` changes). Return
    (the `aerial` dict of the tile code: {"trees", "yard", "stats"}, the canopy mask of the far view)."""
    from . import canopy
    hx, hy = halves(half)
    sw = cfg["trees"]
    wx, wy = int(np.ceil(hx)) + 60, int(np.ceil(hy)) + 60
    x, y = round(e0), round(n0)
    path, cfg["_canopy_source"] = canopy.ensure_window(cfg["id"], sw["tile"], (x - wx, y - wy, x + wx, y + wy), crs)
    shift = tuple(float(v) for v in sw.get("shift_m", (0.0, 0.0)))
    height = canopy.grid(path, e0, n0, hx, hy, crs, shift)
    building = canopy.raster(shapely.union_all([b.poly for b in buildings]), height.shape, hx, hy)
    blocked = building | canopy.raster(shapely.union_all([g for g in ground if g is not None and not g.is_empty]), height.shape, hx, hy)
    new, given, stats = canopy.crowns(height, blocked, building, hx, hy, feats["trees"])
    feats["trees"] = [t if g is None else (*t, *g) for t, g in zip(feats["trees"], given)]
    stats["shift_m"] = list(shift)
    cfg["_canopy"] = stats
    log.info("canopy trees: %s", stats)
    return {"trees": new, "yard": None, "stats": stats}, (height >= canopy.HEIGHT_MIN_M) & ~blocked


def eubucco_changes(buildings, fill_roofs=False):
    """The EUBUCCO `changes` text from the counts of the build (contract v2.22). A part with a count of 0 is left out.
    "The footprints are not used" appears only when the build added no EUBUCCO footprint."""
    matched = sum(b.height_method == "eubucco_estimate" and b.osm is not None for b in buildings)
    area = sum(b.height_method == "eubucco_area" for b in buildings)
    added = sum(b.osm is None and bool(b.source) for b in buildings)
    parts = [f"{label}: {n}" for label, n in (("înălțimi potrivite cu contururi OSM (IoU >= 0,65, unic)", matched),
                                             ("înălțimi preluate după suprafața de suprapunere", area),
                                             ("amprente adăugate fără clădire OSM", added)) if n]
    if not added:
        parts.append("amprentele nu sunt folosite")
    elif fill_roofs:      # contract v2.50
        parts.append("amprentele adăugate compacte devin dreptunghiuri cu aceeași suprafață")
    text = "; ".join(parts)
    return text[0].upper() + text[1:]


def _credits(cfg, osm_src, eub_src, dem, dem_src, terrain_src, gedtm_src, buildings=()):
    """The `sources` list of the manifest. `dem`, `dem_src`: the GLO-30 tiles (lists). `eub_src` is None without EUBUCCO.
    `buildings`: the records of the build; the EUBUCCO `changes` text is made from their counts (contract v2.22)."""
    odbl = "https://opendatacommons.org/licenses/odbl/1-0/"
    crs = cfg.get("crs", "EPSG:3844")
    osm_url = (cfg.get("osm") or {}).get("url", fetch.OSM_URL)
    extract = osm_url.rsplit("/", 1)[1].removesuffix(".osm.pbf")
    credit = [
        {"name": "OpenStreetMap", "release": f"Geofabrik {extract}, {osm_src['date']}, sha256 {osm_src['sha256'][:12]}",
         "licence": "ODbL 1.0", "licence_url": odbl, "credit": "© OpenStreetMap contributors",
         "url": "https://www.openstreetmap.org/copyright", "download": osm_url,
         "changes": "Decupat la oraș; amprente tăiate și simplificate (0,1 m); clădiri extrudate"},
    ]
    if eub_src is not None:
        pins = eub_src if isinstance(eub_src, list) else [eub_src]
        regions = cfg["eubucco_region"] if isinstance(eub_src, list) else [cfg["eubucco_region"]]
        credit.append(
            {"name": "EUBUCCO", "release": "v0.2 " + "; ".join(f"{r}, sha256 {x['sha256'][:12]}" for r, x in zip(regions, pins)),
             "licence": "ODbL 1.0", "licence_url": odbl, "credit": "EUBUCCO v0.2 (Milojevic-Dupont et al.)", "url": pins[0]["url"],
             "changes": eubucco_changes(buildings, "eubucco_fill_roofs" in cfg)})
    ob = cfg.get("_open_buildings")
    if ob:
        credit.append({"name": "Google Open Buildings 2.5D", "release": f"Temporal v1, {ob['url'].rsplit('/', 2)[1]}, window sha256 {ob['sha256'][:12]}",
                       "licence": "CC BY 4.0", "licence_url": "https://creativecommons.org/licenses/by/4.0/", "credit": "Google Open Buildings 2.5D Temporal, CC BY 4.0",
                       "url": "https://sites.research.google/gr/open-buildings/temporal/", "download": ob["url"],
                       "changes": "Decupat la oraș; înălțimea fiecărei clădiri este percentila 75 a pixelilor din conturul OpenStreetMap"})
    canopy_src = cfg.get("_canopy_source")
    if canopy_src:
        credit.append({"name": "Copaci estimați din satelit (Meta, WRI)", "release": f"High Resolution Canopy Height, tile {cfg['trees']['tile']}, window sha256 {canopy_src['sha256'][:12]}",
                       "licence": "CC BY 4.0", "licence_url": "https://creativecommons.org/licenses/by/4.0/",
                       "credit": "Meta and World Resources Institute (WRI), 2024, High Resolution Canopy Height Maps (CHM), CC BY 4.0. Source imagery for CHM © 2016 Maxar",
                       "url": "https://registry.opendata.aws/dataforgood-fb-forests/", "download": canopy_src["url"],
                       "changes": "Arborii sunt estimați din imagini satelitare: coroane calculate din înălțimea coronamentului (3 m sau mai mult), fără clădiri, drumuri și apă; nu sunt arbori numărați"})
    copernicus = {"name": "Copernicus DEM GLO-30", "release": ", ".join(f"{d.name}, sha256 {x['sha256'][:12]}" for d, x in zip(dem, dem_src)),
                  "licence": "Copernicus DEM licence",
                  "licence_url": "https://spacedata.copernicus.eu/collections/copernicus-digital-elevation-model",
                  "changes": (f"Reeșantionat pe o grilă de 10 m (deschidere gri 5 x 5, spline cubic, {crs})" if terrain_src == "glo30"
                              else "Folosit doar pentru a verifica GEDTM30 (testul T1); nicio înălțime din scenă nu vine din el"),
                  "credit": "produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA; all rights reserved",
                  "url": dem_src[0]["url"]}
    if terrain_src == "gedtm30":
        credit.append({"name": "GEDTM30", "release": f"v1.2, window sha256 {gedtm_src['sha256'][:12]}, ETag {gedtm_src['etag']}",
                       "licence": "CC BY 4.0", "licence_url": "https://creativecommons.org/licenses/by/4.0/",
                       "changes": f"Reeșantionat pe o grilă de 10 m (spline cubic, {crs})",
                       "credit": "GEDTM30 v1.2 — Ho, Hengl, Parente et al., OpenGeoHub (Open-Earth-Monitor), CC BY 4.0, doi:10.5281/zenodo.14900180",
                       "url": gedtm_src["url"]})
        if (cfg.get("terrain") or {}).get("flatten"):
            credit[-1]["changes"] += "; denivelări false sub clădiri mari netezite"
    credit.append(copernicus)
    if cfg.get("_aerial"):
        from .aerial import credit_entry
        credit.append(credit_entry(cfg["_aerial"]))
    elif cfg.get("_ortho"):     # brief T07: the ground photo alone (no roof stage)
        from .aerial import credit_entry
        credit.append(credit_entry(cfg["_ortho"]))
    for m in cfg.get("_meshes") or ():
        credit.extend(c for c in m["P"].get("credits") or () if c not in credit)
    if cfg.get("_layers"):
        credit.extend(cfg["_layers"]["sources"])
    return credit


def sea_setup(raw, feats, terrain, terrain_box, elevation0, level_m=sea_mod.SEA_LEVEL_M):
    """The sea of the scene (rule 1 of brief 24): None without a coastline that reaches the terrain box. Otherwise a dict with
    the polygon `geom`, the scene height `y` of the surface, `half` of the box and the pier prisms `piers`. Pushes the terrain
    under the sea below the surface (in place)."""
    geom = sea_polygon(raw, terrain_box)
    if geom is None:
        return None
    y = sea_mod.sea_y(elevation0, level_m)
    n = sea_mod.lower_under(terrain, geom, y)
    shore = sea_mod.shore_clamp(terrain, geom, y)
    piers = sea_mod.pier_pieces(feats["piers"], geom, terrain_box)
    log.info("sea: %.2f km2 (%.0f %% of the box), surface at %.2f m above the origin, %d terrain nodes lowered, %d shore nodes clamped, %d pier pieces",
             geom.area / 1e6, 100 * geom.area / terrain_box.area, y, n, shore, len(piers))
    return {"geom": geom, "y": y, "half": (terrain.hx, terrain.hy) if terrain.hx != terrain.hy else terrain.half, "piers": piers}


def harbour_setup(cfg, town_dir, feats, buildings, sea, terrain_box):
    """Brief 110, scene contract v2.49: the cranes of `overrides/cranes.yaml` (kept in `cfg["_cranes"]`) and, with `sea:
    {breakwater: body}`, sloped bodies in place of the flat prisms of the breakwaters (`sea["body"]`)."""
    half = (terrain_box.bounds[2], terrain_box.bounds[3])
    cfg["_cranes"] = cranes_mod.load_cranes(overrides_dir(cfg, town_dir) / "cranes.yaml", half)
    if cfg["_cranes"]:
        log.info("cranes: %s", dict(sorted(Counter(r["kind"] for r in cfg["_cranes"]).items())))
    shape = (cfg.get("sea") or {}).get("breakwater")
    if shape is None:
        return
    if shape != "body" or not sea:
        raise ValueError(f"sea.breakwater must be 'body' and needs a coastline, not {shape!r}")
    sea["body"] = sea_mod.body_pieces(feats["piers"], sea["geom"], terrain_box, [b.poly for b in buildings])
    sea["piers"] = sea_mod.pier_pieces([(k, g) for k, g in feats["piers"] if k != "breakwater"], sea["geom"], terrain_box)
    log.info("breakwater bodies: %d pieces, %.2f km2", len(sea["body"][0]), sum(p.area for p in sea["body"][0]) / 1e6)


def wall_setup(cfg, feats, buildings, terrain_box):
    """Town walls (`walls:` of town.yaml: height_m, thickness_m, colour). None when the key is missing or there are none.
    The lines run clipped to the terrain and cut where they pass through a building footprint."""
    wc = cfg.get("walls")
    if not wc or not feats["walls"]:
        return None
    rgb = tuple(int(wc["colour"].lstrip("#")[i:i + 2], 16) for i in (0, 2, 4)) if wc.get("colour") else scene_mod.PALETTE["wall_city"]
    blockers = unary_union([b.poly for b in buildings])
    lines, groups = [], {}
    overrides = wc.get("ways") or {}
    for item in feats["walls"]:
        ov = overrides.get(item[0], {})
        if ov.get("drop"):      # brief 136: a mapped wall that this scene does not draw
            continue
        key = (float(ov.get("height_m", wc["height_m"])), float(ov.get("thickness_m", wc["thickness_m"])))
        parts = walls_mod.wall_lines([item], terrain_box, blockers)
        lines += parts
        groups.setdefault(key, []).extend(parts)
    log.info("town walls: %d lines, %.0f m, default height %.1f m, thickness %.1f m; groups (height, thickness): %s", len(lines),
             sum(l.length for l in lines), wc["height_m"], wc["thickness_m"], {k: len(v) for k, v in sorted(groups.items())})
    out = {"lines": lines, "height_m": float(wc["height_m"]), "thickness_m": float(wc["thickness_m"]), "rgb": rgb,
           "groups": [(v, h, t) for (h, t), v in sorted(groups.items())]}
    if wc.get("profile", "wall") == "rampart":      # brief 90: earth rampart with a masonry face; the outer side is away from the centroid of the lines
        d = walls_mod.RAMPART_DEFAULTS
        earth = wc.get("earth_colour")
        out.update(profile="rampart", top_m=float(wc.get("top_m", d["top_m"])), slope_m=float(wc.get("slope_m", d["slope_m"])),
                   step_m=float(wc.get("step_m", walls_mod.RAMPART_STEP_M)),
                   earth_rgb=tuple(int(earth.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4)) if earth else scene_mod.PALETTE["green"],
                   centre=tuple(shapely.geometry.MultiLineString(lines).centroid.coords[0]))
        two = sum(1 for it in feats["walls"] if str(it[1].get("two_sided")) == "no")
        log.info("rampart: %d lines, centre (%.0f, %.0f), outer side away from it; two_sided=no on %d of %d ways",
                 len(lines), *out["centre"], two, len(feats["walls"]))
    elif wc.get("profile", "wall") != "wall":
        raise ValueError(f"walls.profile must be 'wall' or 'rampart', not {wc['profile']!r}")
    return out


def _town_ground_px(size_m):
    """Brief 102: metres for one pixel of the ground photo of a town: the image has at most 4096 px a side (0.5 m up to 2 km, 1 m up to 4 km)."""
    return 0.5 if max(size_m if isinstance(size_m, (list, tuple)) else [size_m]) <= 2000 else 1.0      # size_m may be a pair (a rectangle, v2.38)


def _photo_field(aerial_mod, source, buildings, e0, n0, size_m):
    outlines = [(shapely.Polygon(p.exterior).exterior, b.height_m) for b in buildings
                for p in ([b.poly] if b.poly.geom_type == "Polygon" else b.poly.geoms)]
    return aerial_mod.photo_field(aerial_mod.Ortho(source), outlines, e0, n0, size_m)


def _ground_photo(cfg, stable, e0, n0, overview=None, tiling=None, sea=None):
    """The ground photo (`aerial: {ground_photo: true}`): area scene (brief T07 part C) or town scene, schema 1 or 2 (brief 102). Return None without the switch."""
    ortho = None
    sw = cfg.get("aerial") or {}
    if sw.get("ground_photo"):      # brief T07 part C: a separate file; a build without the switch has no trace of it
        from . import aerial as aerial_mod
        import io
        import json
        from PIL import Image
        size_m, det = cfg["size_m"], cfg.get("_detail")
        if det:      # brief 131: the photo covers the detail square only; outside `files.ortho.box` the viewer shows the drawn ground
            if sea or sw.get("ground_tiles_px_m") is not None:
                raise ValueError("`detail` does not work with a sea or aerial.ground_tiles_px_m")
            stable = _shifted_buildings(in_detail(stable, det), -det["dx"], -det["dy"])
            e0, n0, size_m, overview = e0 + det["dx"], n0 + det["dy"], det["size_m"], None
        shift = (0.0, 0.0)
        groups = []
        mode = sw.get("ground_shift", True)
        if mode not in (True, False, "field"):
            raise ValueError(f"aerial.ground_shift must be true, false or field, not {mode!r}")
        field = None
        if mode:      # brief T07 part D: the image meets the OSM outlines (one mean shift of the trusted fits at three places)
            rings = [shapely.Polygon(p.exterior).exterior for b in stable      # the outlines before the landmarks
                     for p in ([b.poly] if b.poly.geom_type == "Polygon" else b.poly.geoms)]
            groups = aerial_mod.ground_shift(aerial_mod.Ortho(aerial_mod.source_id(cfg)), e0, n0, rings) if len(rings) >= 3 else []
            for g in groups:
                log.info("ortho shift check: %s", json.dumps(g))
            dx, dy, used = aerial_mod.ground_shift_mean(groups)
            shift = (dx, dy)
            log.info("ortho shift applied: east %+.2f north %+.2f m (mean of %d trusted fits)", dx, dy, used)
            if mode == "field":      # brief 109: a slow shift field replaces the one shift, which stays in `shift_m`
                field = cfg.get("_photo_field") or _photo_field(aerial_mod, aerial_mod.source_id(cfg), stable, e0, n0, size_m)
        open_water = None
        if sea:      # contract v2.53: a hole of the photo takes the sea colour beside it
            solid = [p for _, p in sea["piers"]] + list(sea["body"][0] if sea.get("body") else [])
            open_water = sea["geom"].difference(shapely.unary_union(solid)) if solid else sea["geom"]
        reference = np.asarray(Image.open(io.BytesIO(overview["cover"]["png"])).convert("RGBA")) if overview and overview.get("cover") else None
        ortho = aerial_mod.ground_photo(aerial_mod.source_id(cfg), e0, n0, size_m, px_m=float(sw.get("ground_px_m", aerial_mod.GROUND_PX_M if cfg.get("kind") == "area" else _town_ground_px(cfg["size_m"]))), shift=shift, reference=reference, grade_mode=sw.get("ground_grade", "palette"), field=field, sea=open_water, gain=sw.get("ground_gain"))
        cut = ortho.pop("cut", None)
        tile_px_m = sw.get("ground_tiles_px_m")
        if tile_px_m is not None:      # brief 105: a photo for each tile next to the whole-scene photo
            if cfg.get("kind") != "area" or tiling is None:
                raise ValueError("aerial.ground_tiles_px_m needs a scene of kind area with tiles")
            webp = aerial_mod.ground_tiles(aerial_mod.source_id(cfg), cut, tiling, float(tile_px_m))
            ortho["tiles"] = {"px_m": float(tile_px_m), "webp": webp}
            log.info("ortho tiles: %d of %d at %g m, %d bytes", len(webp), tiling.nx * tiling.ny, float(tile_px_m), sum(map(len, webp.values())))
        ortho["fits"] = [{k: g[k] for k in ("centre", "outlines", "dx", "dy", "points", "trusted")} for g in groups]
        if det:
            x0, y0, x1, y1 = ortho["box"]
            ortho["box"] = [round(x0 + det["dx"], 2), round(y0 + det["dy"], 2), round(x1 + det["dx"], 2), round(y1 + det["dy"], 2)]
            ortho["fits"] = [{**g, "centre": [round(g["centre"][0] + det["dx"]), round(g["centre"][1] + det["dy"])]} for g in ortho["fits"]]
        if cfg.get("_aerial"):      # the roof stage ran too: one credit entry names both uses
            cfg["_aerial"]["ground_photo"] = {"px_m": ortho["px_m"]}
        else:
            prov = aerial_mod.provider(aerial_mod.source_id(cfg))
            cfg["_ortho"] = {"dataset": prov.dataset, "image_date": prov.image_date, "fetched": ortho["date"], "pinned": ortho["pinned"], "ground_photo": {"px_m": ortho["px_m"]}}
        log.info("ortho.webp: %d x %d px, %d bytes; grade %s", *(ortho["size"] if isinstance(ortho["size"], list) else (ortho["size"], ortho["size"])), len(ortho["webp"]), json.dumps(ortho["grade"]))
    return ortho


def _finish_tiled(cfg, tiling, buildings, terrain, surfaces, feats, forest_points, seed, t0, out_dir, extra, cover,
                  elevation0, lon0, lat0, e0, n0, osm_src, eub_src, dem, dem_src, terrain_src, gedtm_src):
    """Tiles, overview and release of schema 2."""
    main_road, walls, sea, decks, aerial_extra, stable = extra
    trail_data = cfg.get("_trails")
    stored = np.zeros((0, 2)) if cfg.get("_forest_rule") else forest_points      # an area stores no tree (v2.37)
    tiles, bases = build_tiles(buildings, terrain, surfaces, feats["trees"], stored, seed, tiling, walls, sea, decks, aerial_extra,
                               lifts=trail_data["supports"] if trail_data else (), cranes=cfg.get("_cranes", ()), objects=cfg.get("_objects", ()), rims=cfg.get("_rims", ()))
    # an area has no forest cones in the overview: they are 20 times too thin to read as forest (trails.md section 2)
    if cfg.get("_layers_fn"):
        cfg["_layers"] = cfg["_layers_fn"]()
    overview, ov_stats = build_overview(buildings, terrain, tiling, cover, seed, surfaces, main_road, walls, sea, decks,
                                        None if cfg.get("kind") == "area" else forest_points, canopy=cover.get("canopy"), area=cfg.get("kind") == "area", cranes=cfg.get("_cranes", ()), objects=cfg.get("_objects", ()),
                                        **({"cover_mpp_m": float(cfg.get("cover_mpp", tiled_mod.COVER_MPP)), "min_area_m2": float(cfg.get("overview_min_area_m2", tiled_mod.OVERVIEW_MIN_AREA_M2)),
                                            "paths": bool(cfg.get("overview_paths"))}
                                           if cfg.get("kind") == "area" else {}))
    ortho = _ground_photo(cfg, stable, e0, n0, overview, tiling, sea)
    credit = _credits(cfg, osm_src, eub_src, dem, dem_src, terrain_src, gedtm_src, buildings)
    origin = {"lon": lon0, "lat": lat0, "east": round(e0, 2), "north": round(n0, 2), "elevation": round(elevation0, 2),
              "crs": cfg.get("crs", "EPSG:3844")}
    manifest = write_tiled_release(out_dir, cfg, tiling, origin, overview, tiles, buildings, credit, trails=trail_data, ortho=ortho)
    print_tiled_summary(manifest, buildings, bases, forest_points, ov_stats, time.time() - t0, origin)
    return manifest


T7_MIN_SHARE = 0.98
LAST_T7 = {}        # the numbers of the last summary, for tests (M3)


def t7_report(buildings, bases, area=False):
    """T7 (terrain.md sections 10 and 11): the share of the detailed buildings whose highest outline sample lies at
    most 3 m above the floor. Fills `LAST_T7`, warns in the log when the share is under 98 %, and returns the dict.
    An area scene (`area`) logs the share as information (trails.md section 3)."""
    det = {b.fid: b for b in buildings if b.fid in bases and b.kind != "context"}
    ctx = {b.fid: b for b in buildings if b.fid in bases and b.kind == "context"}
    bad = sorted(f for f in det if bases[f][1] > 3.0)
    share = 1 - len(bad) / max(len(det), 1)
    plinth = [b.floor_m for b in buildings if b.floor_m is not None]
    by_tile = Counter(det[f].tile for f in bad if det[f].tile)
    ring = Counter()
    for t, n in by_tile.items():
        i, j = map(int, t.split("_"))
        ring["centre" if (i, j) == (2, 2) else "inner" if max(abs(i - 2), abs(j - 2)) == 1 else "outer"] += n
    LAST_T7.clear()
    LAST_T7.update(detailed=len(det), over_3m=len(bad), share=share, context_over_3m=sum(bases[f][1] > 3.0 for f in ctx),
                   by_tile=dict(by_tile), by_ring=dict(ring), plinth_over_1m=sum(p > 1 for p in plinth),
                   plinth_over_3m=sum(p > 3 for p in plinth), plinth_max=max(plinth, default=0.0), plinth_n=len(plinth),
                   burial_max=max([bases[f][1] for f in det], default=0.0))
    if share < T7_MIN_SHARE and area:
        log.info("T7 (information, area scene): %.1f %% of the detailed buildings are within 3 m of burial (%d over 3 m)", 100 * share, len(bad))
    elif share < T7_MIN_SHARE:
        log.warning("T7 FAILED: %.1f %% of the detailed buildings are within 3 m of burial, the limit is 98 %% (%d over 3 m)",
                    100 * share, len(bad))
    return LAST_T7


def frame_note(origin):
    """The centre in the two frames that a reader meets, and the rule that links them (brief 24, rule 8). The scene frame
    (x east, z south) is the one of `buildings.json` `centroid` and of the viewer `c=` link parameter. The local frame
    (x east, y north) is the one of the pipeline and of Stereo 70 offsets: z = -y."""
    crs = origin.get("crs", "EPSG:3844")
    grid = "Stereo 70 (EPSG:3844)" if crs == "EPSG:3844" else crs
    return (f"centre: lon {origin['lon']}, lat {origin['lat']}; {grid} east {origin['east']}, north {origin['north']}, "
            f"elevation {origin['elevation']} m\n"
            f"frames: scene (x east, z south) = `centroid` of buildings.json = viewer `c=x,z`; local (x east, y north) = {'Stereo 70' if crs == 'EPSG:3844' else crs} offset "
            "from the centre; z = -y. The centre is x 0, z 0 in both. A point 100 m north of the centre is c=0,-100.")


def print_tiled_summary(manifest, buildings, bases, forest_points, ov_stats, seconds, origin=None):
    s = manifest["stats"]
    print("\n== build summary (tiled) ==")
    if origin:
        print(frame_note(origin))
    print(f"buildings: {s['buildings']}; by height_method: {dict(sorted(s['by_height_method'].items()))}")
    print("by roof_shape:", dict(sorted(s["by_roof_shape"].items())))
    t = manifest["tiles"]["list"]
    print(f"tiles: {len(t)} of {manifest['tiles']['tile_m']} m; files in bytes (gzip): overview "
          f"{manifest['files']['overview']['bytes']} ({manifest['files']['overview']['gzip_bytes']}), "
          f"buildings.json {manifest['files']['buildings']['bytes']}")
    for k in t:
        print(f"  tile {k['id']}: {k['buildings']:4d} buildings, {k['tree_instances']:5d} trees, {k['bytes']:8d} bytes ({k['gzip_bytes']} gzip)")
    print(f"tiles total: {sum(k['bytes'] for k in t)} bytes ({sum(k['gzip_bytes'] for k in t)} gzip)")
    print(f"overview: {ov_stats['buildings']} building volumes")
    if manifest.get("kind") == "area" and manifest.get("forest"):
        print(f"forest: {len(forest_points)} trees by the reference rule, none stored (the viewer scatters them), {len(forest_points) * forest_mod.TREE_TRIS} triangles; "
              f"cap {forest_mod.MAX_TILE_TREES} for each tile, one tree for {forest_mod.SPACING_M ** 2:.0f} m2")
    else:
        print(f"forest: {len(forest_points)} trees, {len(forest_points) * forest_mod.TREE_TRIS} triangles "
              f"(budget {forest_mod.MAX_TREE_TRIS}), one tree for {forest_mod.SPACING_M ** 2:.0f} m2")
    t7 = t7_report(buildings, bases, area=manifest.get("kind") == "area")
    print(f"T7: {100 * t7['share']:.1f} % of the buildings have a burial of at most 3 m (limit 98 %); over 3 m: {t7['over_3m']} "
          f"of {t7['detailed']}, max burial {t7['burial_max']:.2f} m; by ring {t7['by_ring']}; by tile {dict(sorted(t7['by_tile'].items()))}")
    for b in sorted((b for b in buildings if b.fid in bases and b.kind != "context" and bases[b.fid][1] > 3.0),
                    key=lambda b: -bases[b.fid][1]):
        print(f"  burial over 3 m: fid {b.fid}, OSM {b.osm}, tile {b.tile}, burial {bases[b.fid][1]:.2f} m")
    print(f"plinth over 1 m: {t7['plinth_over_1m']} of {t7['plinth_n']} buildings, over 3 m: {t7['plinth_over_3m']}, max {t7['plinth_max']:.2f} m")
    from .roofs import LAST_STATS
    print("roof solver:", {k: v for k, v in LAST_STATS.items() if k != "fit"}, "fit:", LAST_STATS.get("fit"))
    print(f"built in {seconds:.1f} s")


def print_summary(manifest, buildings, layers, seconds, bases=None):
    s = manifest["stats"]
    print("\n== build summary ==")
    print(f"buildings: {s['buildings']}  (building {sum(b.kind == 'building' for b in buildings)}, "
          f"context {sum(b.kind == 'context' for b in buildings)})")
    print("by height_method:", dict(sorted(s["by_height_method"].items())))
    print("by roof_shape:", dict(sorted(s["by_roof_shape"].items())))
    print("layers (vertices):", {k: len(v[0]) for k, v in layers.items()})
    print(f"scene.glb: {manifest['files']['scene']['bytes']} bytes; buildings.json: {manifest['files']['buildings']['bytes']} bytes")
    if bases:
        # F12: the detailed square and the context ring have separate numbers.
        # burial = highest outline sample minus the floor (T7); first rule = highest ground minus the lowest base.
        for kind in ("building", "context"):
            for label, idx in (("burial above the floor", 1), ("burial by the first rule (z_low)", 2)):
                v = np.array([bases[b.fid][idx] for b in buildings if b.kind == kind and b.fid in bases])
                if len(v):
                    print(f"{kind:9s} {label}: n {len(v)}, median {np.median(v):.2f} m, p95 {np.percentile(v, 95):.2f} m, "
                          f"max {v.max():.2f} m, over 3 m: {(v > 3).sum()}")
        t7 = t7_report(buildings, bases)
        det = {b.fid: b for b in buildings if b.kind == "building" and b.fid in bases}
        bad = sorted(f for f in det if bases[f][1] > 3.0)
        print(f"T7: {100 * t7['share']:.1f} % of the detailed buildings have a burial of at most 3 m (limit 98 %); over 3 m: "
              f"{[(f, det[f].osm, round(bases[f][1], 2)) for f in bad]}")
        print(f"plinth over 1 m: {t7['plinth_over_1m']} of {t7['plinth_n']} buildings, over 3 m: {t7['plinth_over_3m']}, max {t7['plinth_max']:.2f} m")
    from .roofs import LAST_STATS
    print("roof solver:", {k: v for k, v in LAST_STATS.items() if k != "fit"}, "fit:", LAST_STATS.get("fit"))
    print(f"built in {seconds:.1f} s")
