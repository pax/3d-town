"""Aerial module 2 (brief 43, docs/specs/aerial-extractor.md 4.4 and 4.5): tree crowns and yard green from the pinned orthophoto.

Called by the build when `aerial: {trees: true}` or `aerial: {yard_green: true}` is set, after the roof colour stage (it needs the shift
that stage fitted). It reads pinned files only. With both switches off, nothing here runs.

The 0.5 m service is cool and low in chroma (pavement has G above R by 3 %), so the vegetation index is the green excess over red
relative to the luminance, with a blue test: a shadow is blue, a crown is not. A crown is a local maximum of the smoothed
distance to the non-vegetation (peaks at least 3 m apart); its radius is that distance. Yard green is the vegetation mask on the ground
that OSM maps as nothing (not building, road, square, water, green or forest).
"""
import logging
import os

import numpy as np
import shapely
from PIL import Image, ImageDraw
from scipy import ndimage

from .aerial import Ortho, PX_M

log = logging.getLogger("pipeline")

METHOD = "trees_green/1"
SIGMA_PX = 1.0              # smoothing of the image before the index: the service has 8 px JPEG blocks
VEG_INDEX = 0.09            # (G - R) / (luminance + 10): pavement 0.03, crown 0.1 to 0.2 (Sibiu samples), red roof negative
SHADOW_BLUE = 12.0          # B - G above this is shadow (blue cast): crowns have 0 to 10, building shadows 15 to 26 (Sibiu samples)
MIN_LUM = 12.0              # darker pixels carry no colour
CROWN_MIN_M, CROWN_MAX_M = 1.5, 8.0
TREE_SEPARATION_M = 3.0
OSM_TREE_NEAR_M = 3.0       # a detected crown within this distance of an OSM tree point: the tree exists already
OSM_MATCH_M = 3.0           # validation distance (spec 4.4)
LAWN_LUM = 125.0            # a blob whose mean luminance is above this is a lawn, not a crown (set on the Sibiu and Brasov crops)
GREEN_MIN_M2 = 25.0
GREEN_VERTEX_PER_M = 1.0    # at most one vertex per metre of outline
BUILDING_GROW_M = 0.5       # a crown over the eave stays a crown; the roof edge itself is not ground


def _parts(g):
    return [p for p in shapely.get_parts(g) if p.geom_type == "Polygon" and not p.is_empty] if g is not None and not g.is_empty else []


class Grid:
    """The crop of the orthophoto that covers the scene square: pixel <-> local metres with the shift of the roof stage."""

    def __init__(self, ortho, e0, n0, half, shift):
        self.ortho, self.e0, self.n0, self.shift = ortho, e0, n0, shift
        c0, r0 = ortho.to_px(e0 - half + shift[0], n0 + half + shift[1])
        c1, r1 = ortho.to_px(e0 + half + shift[0], n0 - half + shift[1])
        H, W = ortho.rgb.shape[:2]
        self.c0, self.r0 = max(int(np.floor(c0)), 0), max(int(np.floor(r0)), 0)
        self.c1, self.r1 = min(int(np.ceil(c1)), W), min(int(np.ceil(r1)), H)
        self.w, self.h = self.c1 - self.c0, self.r1 - self.r0
        self.rgb = ortho.rgb[self.r0:self.r1, self.c0:self.c1]

    def to_px(self, x, y):
        c, r = self.ortho.to_px(np.asarray(x) + self.e0 + self.shift[0], np.asarray(y) + self.n0 + self.shift[1])
        return c - self.c0, r - self.r0

    def to_local(self, col, row):
        c, r = np.asarray(col) + self.c0, np.asarray(row) + self.r0
        return self.ortho.xmin + c * self.ortho.px - self.e0 - self.shift[0], self.ortho.ymax - r * self.ortho.px - self.n0 - self.shift[1]

    def raster(self, geom):
        """Boolean mask of a geometry in local metres."""
        img = Image.new("L", (self.w, self.h), 0)
        d = ImageDraw.Draw(img)
        for p in _parts(geom):
            d.polygon(list(zip(*self.to_px(*np.asarray(p.exterior.coords).T))), fill=1)
            for ring in p.interiors:
                d.polygon(list(zip(*self.to_px(*np.asarray(ring.coords).T))), fill=0)
        return np.asarray(img, bool)


def vegetation(rgb):
    """Vegetation mask and luminance of an RGB crop (uint8)."""
    sm = ndimage.gaussian_filter(rgb.astype(np.float32), (SIGMA_PX, SIGMA_PX, 0))
    R, G, B = sm[..., 0], sm[..., 1], sm[..., 2]
    lum = sm @ np.array([0.299, 0.587, 0.114], np.float32)
    veg = ((G - R) / (lum + 10) > VEG_INDEX) & ((B - G) < SHADOW_BLUE) & (lum > MIN_LUM)
    return ndimage.binary_opening(veg, np.ones((3, 3), bool)), lum


def crowns(veg, lum):
    """Crown peaks of a vegetation mask: [(col, row, radius_m)] in pixels, strongest first, at least 3 m apart. A blob that is brighter
    than LAWN_LUM or wider than the largest crown is a lawn and gives none."""
    dt = ndimage.distance_transform_edt(veg) * PX_M
    sm = ndimage.gaussian_filter(dt, 1.0 / PX_M * 0.5)
    sep = int(round(TREE_SEPARATION_M / PX_M))
    peak = (sm == ndimage.maximum_filter(sm, size=2 * sep + 1)) & (dt >= CROWN_MIN_M)
    rr, cc = np.nonzero(peak)
    order = np.lexsort((cc, rr, -dt[rr, cc]))
    rr, cc = rr[order], cc[order]
    out, taken = [], []
    for r, c in zip(rr, cc):
        rad = float(dt[r, c])
        if rad > CROWN_MAX_M:
            continue
        if taken and np.min(np.hypot(np.array(taken)[:, 0] - c, np.array(taken)[:, 1] - r)) * PX_M < TREE_SEPARATION_M:
            continue
        k = int(np.ceil(rad / PX_M))
        y0, x0 = max(r - k, 0), max(c - k, 0)
        yy, xx = np.mgrid[y0:min(r + k + 1, lum.shape[0]), x0:min(c + k + 1, lum.shape[1])]
        disk = np.hypot(yy - r, xx - c) <= k
        if float(lum[yy, xx][disk].mean()) > LAWN_LUM:
            continue
        taken.append((c, r))
        out.append((int(c), int(r), rad))
    return out


def _runs_polygon(mask, grid):
    """Polygon (local metres) of a boolean mask: the union of its row runs."""
    boxes = []
    for r in range(mask.shape[0]):
        row = mask[r]
        if not row.any():
            continue
        d = np.diff(np.concatenate(([0], row.astype(np.int8), [0])))
        for a, b in zip(np.nonzero(d == 1)[0], np.nonzero(d == -1)[0]):
            boxes.append((a, r, b, r + 1))
    if not boxes:
        return shapely.Polygon()
    a = np.array(boxes, float)
    x0, y0 = grid.to_local(a[:, 0], a[:, 1])
    x1, y1 = grid.to_local(a[:, 2], a[:, 3])
    return shapely.union_all(shapely.box(np.minimum(x0, x1), np.minimum(y0, y1), np.maximum(x0, x1), np.maximum(y0, y1)))


def _simplify(g):
    """Simplify until the outline has at most GREEN_VERTEX_PER_M vertices per metre."""
    for tol in (0.5, 0.7, 1.0, 1.4, 2.0, 3.0):
        s = g.buffer(0.4).buffer(-0.4).simplify(tol)
        if not s.is_empty and shapely.get_num_coordinates(s) <= max(8, GREEN_VERTEX_PER_M * (s.length + 4)):
            return s
    return s


def extract(rgb_grid, masks, osm_trees, half, want_trees, want_green):
    """The work of one town. `masks`: dict of boolean arrays 'building', 'road' (road, square, water), 'mapped' (OSM green and forest),
    'forest'. `osm_trees`: [(x, y)] local. Return (new_trees [(x, y, r)], green geometry or None, stats dict)."""
    grid = rgb_grid
    veg, lum = vegetation(grid.rgb)
    stats = {"method": METHOD, "veg_share": round(float(veg.mean()), 4)}
    raw = crowns(veg, lum)
    local = np.array([grid.to_local(c + 0.5, r + 0.5) for c, r, _ in raw]).reshape(-1, 2)
    rad = np.array([x[2] for x in raw])
    out_trees = []
    if want_trees:
        ot = np.array(osm_trees, float).reshape(-1, 2)
        # validation of spec 4.4: the share of OSM tree points with a detected crown within 3 m
        near = np.zeros(len(ot), bool)
        if len(ot) and len(local):
            near = np.array([bool((np.hypot(*(local - p).T) <= OSM_MATCH_M).any()) for p in ot])
        stats.update(found=len(raw), osm_trees=len(ot), osm_trees_matched=int(near.sum()),
                     osm_match_share=round(float(near.mean()), 3) if len(ot) else None)
        keep = []
        for i in range(len(raw)):
            x, y = local[i]
            ci, ri = int(raw[i][0]), int(raw[i][1])
            if abs(x) >= half - 0.5 or abs(y) >= half - 0.5:
                continue
            if masks["building"][ri, ci] or masks["road"][ri, ci] or masks["forest"][ri, ci]:
                continue
            if len(ot) and (np.hypot(*(ot - [x, y]).T) <= OSM_TREE_NEAR_M).any():
                continue
            keep.append(i)
        out_trees = [(round(float(local[i][0]), 2), round(float(local[i][1]), 2), round(float(rad[i]), 1)) for i in keep]
        stats["kept"] = len(out_trees)
    green = None
    if want_green:
        free = ~(masks["building"] | masks["road"] | masks["mapped"] | masks["forest"])
        ground = free.copy()
        yard = ndimage.binary_opening(veg & free, np.ones((3, 3), bool))
        lab, n = ndimage.label(yard)
        sizes = ndimage.sum(yard, lab, range(1, n + 1)) if n else []
        ok = np.isin(lab, [i + 1 for i, s in enumerate(sizes) if s * PX_M * PX_M >= GREEN_MIN_M2])
        green = _runs_polygon(ok, grid)
        green = shapely.make_valid(_simplify(green)) if not green.is_empty else green
        box = shapely.box(-half, -half, half, half)
        green = green.intersection(box)
        stats.update(green_m2=round(float(green.area), 1), unmapped_ground_m2=round(float(ground.sum() * PX_M * PX_M), 1),
                     green_polygons=len(_parts(green)), green_vertices=int(shapely.get_num_coordinates(green)))
        stats["green_share_of_unmapped"] = round(stats["green_m2"] / max(stats["unmapped_ground_m2"], 1.0), 3)
    return out_trees, green, stats


def apply(cfg, town_id, e0, n0, half, buildings, geoms, osm_trees):
    """Run the module for one town. `geoms`: shapely geometries in local metres of 'road' (road, square, main road, water), 'mapped' (OSM
    green) and 'forest' (OSM wood). Return (new trees, green geometry or None, stats for `manifest.stats.aerial`)."""
    sw = cfg.get("aerial") or {}
    stats0 = cfg.get("_aerial")
    if not stats0:
        raise ValueError("aerial.trees and aerial.yard_green need aerial.roof_colour (they use its shift)")
    shift = tuple(stats0["shift_m"])
    ortho = Ortho(town_id)
    grid = Grid(ortho, e0, n0, half, shift)
    built = shapely.union_all([b.poly for b in buildings]).buffer(BUILDING_GROW_M) if buildings else shapely.Polygon()
    masks = {"building": grid.raster(built), "road": grid.raster(geoms["road"]), "mapped": grid.raster(geoms["mapped"]),
             "forest": grid.raster(geoms["forest"])}
    trees, green, stats = extract(grid, masks, osm_trees, half, bool(sw.get("trees")), bool(sw.get("yard_green")))
    log.info("aerial %s trees/green: %s", town_id, stats)
    if os.environ.get("AERIAL_DEBUG_DIR"):      # debug: the result as JSON, for the picture scripts
        import json
        with open(os.path.join(os.environ["AERIAL_DEBUG_DIR"], f"{town_id}.json"), "w") as f:
            json.dump({"shift": shift, "e0": e0, "n0": n0, "trees": trees, "osm_trees": [list(t) for t in osm_trees],
                       "green": shapely.to_wkt(green, 2) if green is not None else None, "stats": stats}, f)
    return trees, green, stats
