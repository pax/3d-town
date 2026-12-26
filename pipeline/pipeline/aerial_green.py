"""Aerial module 2 (brief 43, docs/specs/aerial-extractor.md 4.4 and 4.5): tree crowns and yard green from the pinned orthophoto.

Called by the build when `aerial: {trees: true}` or `aerial: {yard_green: true}` is set, after the roof colour stage (it needs the shift
that stage fitted). It reads pinned files only. With both switches off, nothing here runs.

The 0.5 m service is cool and low in chroma (pavement has G above R by 3 %), so the vegetation index is the green excess over red
relative to the luminance, with a blue test: a shadow is blue, a crown is not. A crown is a local maximum of the smoothed
distance to the non-vegetation (peaks at least 3 m apart); its radius is that distance. Yard green is the vegetation mask on the ground
that OSM maps as nothing (not building, road, square, water, green or forest).
"""
import logging
import math
import os

import numpy as np
import shapely
from PIL import Image, ImageDraw
from scipy import ndimage

from .aerial import Ortho, PX_M, ShiftField
from .scene import PALETTE

PALETTE_TREE, PALETTE_GREEN = PALETTE["tree"], PALETTE["green"]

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
NO_CROWN_BUFFER_M = 2.0     # brief 46 rule 1: no crown and no yard green within this distance of a pitch, track, pool, fountain or water
ROOF_INDEX = 0.13           # brief 46 rule 2: a disc whose mean vegetation index is below this and whose texture is below ROOF_TEXTURE is a roof
ROOF_TEXTURE = 9.0          # (Sibiu hall roof: index 0.09 to 0.12, texture 2.7 to 8.9; real crowns: median index 0.18, texture 11.4)
ROOF_OPEN_PX = 5            # yard green: a roof-like region must be at least this wide (2.5 m) to cut green
YARD_CLOSE_PX = 3           # brief 49 part A: the yard mask is closed with a disc of this radius (1.5 m: a gap up to 3 m wide closes) ...
YARD_HOLE_M2 = 60.0         # ... and a hole of at most this area inside it is filled. Only unmapped ground without a pitch zone or a roof gets green
GROUND_PALETTE = {"paved": (146, 146, 130), "bare": (156, 148, 118)}    # brief 49: no channel above the terrain base (158, 162, 134); between terrain and road
GROUND_CLASSES = ("paved", "bare")      # tint palette index 2 and 3 (0 white, 1 yard green)
GROUND_LUM_MIN = 70.0       # a darker pixel is deep shadow: unknown; so is a pixel with a blue cast (B - G above SHADOW_BLUE) and lum below GROUND_BLUE_LUM
GROUND_BLUE_LUM = 100.0
GROUND_SAT_PAVED = 0.16     # saturation (max - min) / (luminance + 10) below this, green excess (G - R) / (lum + 10) below 0.07 and (R - B) / (lum + 10) below 0.10: paved (sunlit asphalt has a blue cast)
GROUND_WARM_BARE = 0.10     # bare: (R - B) / (lum + 10) at least this, saturation at least 0.12, lum above 100, green excess between -0.06 and 0.12
GROUND_WINDOW_PX = 9        # smoothing: a class stays where at least GROUND_AGREE of the ground pixels in a 4.5 m window agree (a car park with cars is one surface)
GROUND_AGREE = 0.5
GROUND_HOLE_M2 = 100.0       # then the class map is closed like the yard mask (disc 1.5 m) and holes up to this area fill
GROUND_MIN_M2 = 20.0        # a patch of a class below this area goes
BUILDING_GROW_M = 0.5       # a crown over the eave stays a crown; the roof edge itself is not ground
MONUMENT_CLEAR_M = 4.0      # brief 154: no crown centre on a plaza within this distance of a mapped monument or memorial


def _parts(g):
    return [p for p in shapely.get_parts(g) if p.geom_type == "Polygon" and not p.is_empty] if g is not None and not g.is_empty else []


class Grid:
    """The crop of the orthophoto that covers the scene square: pixel <-> local metres with the shift of the roof stage."""

    def __init__(self, ortho, e0, n0, half, shift, field=None):
        self.ortho, self.e0, self.n0, self.shift = ortho, e0, n0, shift
        c0, r0 = ortho.to_px(e0 - half + shift[0], n0 + half + shift[1])
        c1, r1 = ortho.to_px(e0 + half + shift[0], n0 - half + shift[1])
        H, W = ortho.rgb.shape[:2]
        self.c0, self.r0 = max(int(np.floor(c0)), 0), max(int(np.floor(r0)), 0)
        self.c1, self.r1 = min(int(np.ceil(c1)), W), min(int(np.ceil(r1)), H)
        self.w, self.h = self.c1 - self.c0, self.r1 - self.r0
        self.rgb = ortho.rgb[self.r0:self.r1, self.c0:self.c1]
        if field is not None:       # brief 53: the crop is laid out with the scene shift; each pixel then reads the photo where the field puts it
            cols, rows = np.meshgrid(np.arange(self.c0, self.c1) + 0.5, np.arange(self.r0, self.r1) + 0.5)
            x, y = self.to_local(cols - self.c0, rows - self.r0)
            fx, fy = field.at(x, y)
            at = [rows - 0.5 - (fy - shift[1]) / ortho.px, cols - 0.5 + (fx - shift[0]) / ortho.px]
            self.rgb = np.stack([ndimage.map_coordinates(ortho.rgb[..., k].astype(np.float32), at, order=1, mode="nearest") for k in range(3)], -1)
            self.rgb = np.clip(np.rint(self.rgb), 0, 255).astype(np.uint8)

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


def roofness(rgb):
    """Vegetation index and texture of an RGB crop (uint8), for the roof test of brief 46. Texture: standard deviation of the luminance in a
    5 x 5 window (a crown has leaf texture, a roof is smooth). Return two float arrays."""
    sm = ndimage.gaussian_filter(rgb.astype(np.float32), (SIGMA_PX, SIGMA_PX, 0))
    lum = sm @ np.array([0.299, 0.587, 0.114], np.float32)
    index = (sm[..., 1] - sm[..., 0]) / (lum + 10)
    gray = rgb.astype(np.float32) @ np.array([0.299, 0.587, 0.114], np.float32)
    m = ndimage.uniform_filter(gray, 5)
    return index, np.sqrt(np.maximum(ndimage.uniform_filter(gray * gray, 5) - m * m, 0.0))


def close_yard(yard, allowed, hole_m2=None):
    """Brief 49 part A: close the small gaps of the yard mask so that a meadow reads as one surface. A morphological closing (disc of
    YARD_CLOSE_PX) and a fill of the holes of at most `hole_m2` (default YARD_HOLE_M2). The result grows only on `allowed` pixels (unmapped ground, no pitch zone, no roof)."""
    r = YARD_CLOSE_PX
    y, x = np.ogrid[-r:r + 1, -r:r + 1]
    closed = ndimage.binary_closing(np.pad(yard, r + 1), x * x + y * y <= r * r)[r + 1:-r - 1, r + 1:-r - 1] & allowed
    out = yard | closed
    lab, n = ndimage.label(~out)
    if n:
        sizes = ndimage.sum(~out, lab, range(1, n + 1))
        out |= np.isin(lab, [i + 1 for i, s in enumerate(sizes) if s * PX_M * PX_M <= (YARD_HOLE_M2 if hole_m2 is None else hole_m2)]) & allowed
    return out


def ground_classes(rgb, ground):
    """Brief 49 part B: paved and bare patches on `ground` (boolean mask of unmapped ground without yard green, crowns, roofs or pitch zones).
    Colour rules on the smoothed image; a pixel in deep shadow (lum below GROUND_LUM_MIN or blue cast) is unknown. The class maps are then
    smoothed (agreement of GROUND_AGREE in a window, opening, no patch below GROUND_MIN_M2). Return a list of boolean masks, one per GROUND_CLASSES."""
    sm = ndimage.gaussian_filter(rgb.astype(np.float32), (SIGMA_PX, SIGMA_PX, 0))
    R, G, B = sm[..., 0], sm[..., 1], sm[..., 2]
    lum = sm @ np.array([0.299, 0.587, 0.114], np.float32)
    sat = (sm.max(-1) - sm.min(-1)) / (lum + 10)
    warm, gex = (R - B) / (lum + 10), (G - R) / (lum + 10)
    ok = (lum >= GROUND_LUM_MIN) & (((B - G) < SHADOW_BLUE) | (lum >= GROUND_BLUE_LUM)) & ground
    paved = ok & (sat < GROUND_SAT_PAVED) & (gex < 0.07) & (warm < 0.10)
    bare = ok & ~paved & (warm >= GROUND_WARM_BARE) & (sat >= 0.12) & (gex > -0.06) & (gex < 0.12) & (lum > 100)
    den = ndimage.uniform_filter(ground.astype(np.float32), GROUND_WINDOW_PX)
    out = []
    for c in (paved, bare):
        f = ndimage.uniform_filter(c.astype(np.float32), GROUND_WINDOW_PX)
        k = c & (f >= GROUND_AGREE * np.maximum(den, 1e-3)) & (f >= 0.5 * GROUND_AGREE)
        k = close_yard(k, ground, GROUND_HOLE_M2)
        k = ndimage.binary_opening(k, np.ones((3, 3), bool))
        lab, n = ndimage.label(k)
        if n:
            sizes = ndimage.sum(k, lab, range(1, n + 1))
            k = np.isin(lab, [i + 1 for i, z in enumerate(sizes) if z * PX_M * PX_M >= GROUND_MIN_M2])
        out.append(k)
    return out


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
    for tol in (1.0, 1.4, 2.0, 3.0):
        s = g.buffer(0.4).buffer(-0.4).simplify(tol)
        if not s.is_empty and shapely.get_num_coordinates(s) <= max(8, GREEN_VERTEX_PER_M * (s.length + 4)):
            return s
    return s


def extract(rgb_grid, masks, osm_trees, half, want_trees, want_green, ground_out=None, plaza_out=None):
    """The work of one town. `masks`: dict of boolean arrays 'building', 'road' (road, square, water), 'mapped' (OSM green and forest),
    'forest'; optional 'plaza' (brief 154: the pixels of a square or pedestrian area where a crown may stand, part of 'road') with `plaza_out`, a list
    that gets the crowns on them: they pass the roof test on both parts (index at least ROOF_INDEX, texture at least ROOF_TEXTURE); 'no_crown' is a geometry (pitches, tracks, pools, fountains, water: brief 46 rule 1), not a mask. `osm_trees`: [(x, y)] local. `ground_out`: None, or a dict that gets the geometry of each class of GROUND_CLASSES (brief 49; needs `want_green`). Return (new_trees [(x, y, r)], green geometry or None, stats dict)."""
    grid = rgb_grid
    veg, lum = vegetation(grid.rgb)
    index, texture = roofness(grid.rgb)
    no_crown = grid.raster(masks["no_crown"].buffer(NO_CROWN_BUFFER_M)) if masks.get("no_crown") is not None and not masks["no_crown"].is_empty else np.zeros(veg.shape, bool)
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
        stats.update(trees_found=len(raw), osm_trees=len(ot), osm_trees_matched=int(near.sum()),
                     osm_match_share=round(float(near.mean()), 3) if len(ot) else None)
        keep, removed1, removed2 = [], 0, 0
        for i in range(len(raw)):
            x, y = local[i]
            ci, ri = int(raw[i][0]), int(raw[i][1])
            if abs(x) >= half - 0.5 or abs(y) >= half - 0.5:
                continue
            on_plaza = plaza_out is not None and "plaza" in masks and bool(masks["plaza"][ri, ci] and masks["road"][ri, ci])      # both: the outlines of two masks differ by a pixel
            if masks["building"][ri, ci] or (masks["road"][ri, ci] and not on_plaza) or masks["forest"][ri, ci]:
                continue
            if len(ot) and (np.hypot(*(ot - [x, y]).T) <= OSM_TREE_NEAR_M).any():
                continue
            if no_crown[ri, ci]:
                removed1 += 1
                continue
            k = int(np.ceil(rad[i] / PX_M))
            y0, x0 = max(ri - k, 0), max(ci - k, 0)
            yy, xx = np.mgrid[y0:min(ri + k + 1, veg.shape[0]), x0:min(ci + k + 1, veg.shape[1])]
            disk = np.hypot(yy - ri, xx - ci) <= k
            green_i, rough = float(index[yy, xx][disk].mean()), float(texture[yy, xx][disk].mean())
            if on_plaza:        # a wrong crown shows on a bare square: it must pass both parts
                if green_i >= ROOF_INDEX and rough >= ROOF_TEXTURE:
                    plaza_out.append((round(float(x), 2), round(float(y), 2), round(float(rad[i]), 1)))
                continue
            if green_i < ROOF_INDEX and rough < ROOF_TEXTURE:
                removed2 += 1
                continue
            keep.append(i)
        out_trees = [(round(float(local[i][0]), 2), round(float(local[i][1]), 2), round(float(rad[i]), 1)) for i in keep]
        if plaza_out is not None:
            stats["trees_plaza"] = len(plaza_out)
        stats["trees_candidates"] = len(out_trees)
        stats["trees_removed_no_crown_zone"], stats["trees_removed_roof"] = removed1, removed2
    green = None
    if want_green:
        free = ~(masks["building"] | masks["road"] | masks["mapped"] | masks["forest"])
        ground = free.copy()
        yard0 = ndimage.binary_opening(veg & free, np.ones((3, 3), bool))
        zone = yard0 & no_crown
        roofy = ndimage.binary_opening((index < ROOF_INDEX) & (texture < ROOF_TEXTURE), np.ones((ROOF_OPEN_PX, ROOF_OPEN_PX), bool))
        roof = yard0 & ~zone & ndimage.binary_dilation(roofy, np.ones((3, 3), bool))
        yard = yard0 & ~zone & ~roof
        stats["green_m2_before_closing"] = round(float(yard.sum() * PX_M * PX_M), 1)
        yard = close_yard(yard, free & ~zone & ~roof)
        stats["green_m2_removed_no_crown_zone"] = round(float(zone.sum() * PX_M * PX_M), 1)
        stats["green_m2_removed_roof"] = round(float(roof.sum() * PX_M * PX_M), 1)
        lab, n = ndimage.label(yard)
        sizes = ndimage.sum(yard, lab, range(1, n + 1)) if n else []
        ok = np.isin(lab, [i + 1 for i, s in enumerate(sizes) if s * PX_M * PX_M >= GREEN_MIN_M2])
        if ground_out is not None:
            crown_px = Image.new("L", (grid.w, grid.h), 0)
            dr = ImageDraw.Draw(crown_px)
            for c, r, rr_ in raw:
                dr.ellipse([c - rr_ / PX_M, r - rr_ / PX_M, c + rr_ / PX_M, r + rr_ / PX_M], fill=1)
            gmask = free & ~yard & ~veg & ~zone & ~roof & ~ndimage.binary_dilation(roofy, np.ones((3, 3), bool)) & ~no_crown & ~np.asarray(crown_px, bool)
            gmask &= ~ndimage.binary_dilation(ok, np.ones((3, 3), bool))
            for name, k in zip(GROUND_CLASSES, ground_classes(grid.rgb, gmask)):
                g = _runs_polygon(k, grid)
                g = shapely.make_valid(_simplify(g)) if not g.is_empty else g
                ground_out[name] = g.intersection(shapely.box(-half, -half, half, half))
            stats["ground_unclassified_m2"] = round(float(gmask.sum() * PX_M * PX_M), 1)
        green = _runs_polygon(ok, grid)
        green = shapely.make_valid(_simplify(green)) if not green.is_empty else green
        box = shapely.box(-half, -half, half, half)
        green = green.intersection(box)
        stats.update(green_m2=round(float(green.area), 1), unmapped_ground_m2=round(float(ground.sum() * PX_M * PX_M), 1),
                     green_polygons=len(_parts(green)), green_vertices=int(shapely.get_num_coordinates(green)))
        stats["green_share_of_unmapped"] = round(stats["green_m2"] / max(stats["unmapped_ground_m2"], 1.0), 3)
    return out_trees, green, stats


def apply(cfg, town_id, e0, n0, half, buildings, geoms, osm_trees, ground=None, plaza_out=None):
    """Run the module for one town. `geoms`: shapely geometries in local metres of 'road' (road, square, main road, water), 'mapped' (OSM
    green) and 'forest' (OSM wood); optional 'plaza' (brief 154: where a crown may stand on a square). Return (new trees, green geometry or None, stats for `manifest.stats.aerial`)."""
    sw = cfg.get("aerial") or {}
    stats0 = cfg.get("_aerial")
    if not stats0:
        raise ValueError("aerial.trees and aerial.yard_green need aerial.roof_colour (they use its shift)")
    shift = tuple(stats0["shift_m"])
    ortho = Ortho(town_id)
    grid = Grid(ortho, e0, n0, half, shift, ShiftField.from_stats(stats0.get("shift_field")))
    built = shapely.union_all([b.poly for b in buildings]).buffer(BUILDING_GROW_M) if buildings else shapely.Polygon()
    masks = {"building": grid.raster(built), "road": grid.raster(geoms["road"]), "mapped": grid.raster(geoms["mapped"]),
             "forest": grid.raster(geoms["forest"]), "no_crown": geoms.get("no_crown")}
    if geoms.get("plaza") is not None:
        masks["plaza"] = grid.raster(geoms["plaza"])
    trees, green, stats = extract(grid, masks, osm_trees, half, bool(sw.get("trees")), bool(sw.get("yard_green")), ground, plaza_out)
    if ground:      # simplified outlines can reach 1 to 2 m over an edge: cut the classes with the mapped surfaces and the buildings
        taken = shapely.union_all([built, geoms["road"], geoms["mapped"], geoms["forest"]])
        for k in ground:
            ground[k] = ground[k].difference(taken) if not ground[k].is_empty else ground[k]
    log.info("aerial %s trees/green: %s", town_id, stats)
    if os.environ.get("AERIAL_DEBUG_DIR"):      # debug: the result as JSON, for the picture scripts
        import json
        np.savez_compressed(os.path.join(os.environ["AERIAL_DEBUG_DIR"], f"{town_id}-masks.npz"), rgb=grid.rgb, c0=grid.c0, r0=grid.r0,
                            **{k: v for k, v in masks.items() if k != "no_crown"},
                            no_crown=grid.raster(masks["no_crown"].buffer(NO_CROWN_BUFFER_M)) if masks.get("no_crown") is not None and not masks["no_crown"].is_empty else np.zeros(grid.rgb.shape[:2], bool))
        with open(os.path.join(os.environ["AERIAL_DEBUG_DIR"], f"{town_id}.json"), "w") as f:
            json.dump({"shift": shift, "e0": e0, "n0": n0, "trees": trees, "osm_trees": [list(t) for t in osm_trees],
                       "green": shapely.to_wkt(green, 2) if green is not None else None, "stats": stats}, f)
    return trees, green, stats


# ---------------------------------------------------------------------------------------------------------------------
# Budget (brief 43): a tile (or the scene) may grow by at most BUDGET_SHARE in gzip bytes

BUDGET_SHARE = 0.08         # the contract allows 10 % growth of a tile; the estimate is 0.5 to 2 points low (measured on five towns)
GZ_LEVEL = 6                # the level of `export` for `gzip_bytes`


SNAP_M = 0.125              # brief 46: instance positions are snapped to 1/8 m (exact in float32: the low bytes are zero, so gzip shrinks them)


def _gz(glb_fn, layers, normals=None, instances=None, tint=None):
    """Gzip size of a file with these layers (Layer objects or arrays), instanced meshes and yard tint. `glb_fn(arrays, normals, instances[, tint])`."""
    import gzip
    arrays = {k: a for k, a in ((k, l.arrays() if hasattr(l, "arrays") else l) for k, l in layers.items()) if a is not None}
    if not (arrays or instances):
        return 0
    extra = (tint,) if tint else ()
    return len(gzip.compress(glb_fn(arrays, normals, instances or {}, *extra), GZ_LEVEL))


def _snap(a):
    return np.round(np.asarray(a, np.float64) / SNAP_M) * SNAP_M


def crown_instances(trees, terrain):
    """`trees`: [(x, y, crown radius)] in local metres, or [(x, y, radius, height)] (canopy crowns, v2.62). Return (translations, scales) of the unit crown (`tree_prototype`), float32 (N, 3)."""
    p = np.array(trees, float)
    p = p.reshape(-1, p.shape[1] if p.ndim == 2 else 3)
    gy = terrain.height(p[:, 0], p[:, 1]) if len(p) else np.zeros(0)
    h = p[:, 3] if p.shape[1] == 4 else np.round(np.clip(2.7 * p[:, 2], 4.0, 16.0), 1)
    return (np.column_stack([_snap(p[:, 0]), _snap(gy), -_snap(p[:, 1])]).astype(np.float32),
            np.column_stack([p[:, 2], h, p[:, 2]]).astype(np.float32))


def tree_prototype():
    """The crown of the `trees` layer for radius 1 and height 1 at the origin: (vertices, faces, colours)."""
    from .scene import tree_mesh
    v, f = tree_mesh(0.0, 0.0, 0.0, 1.0, 1.0)
    return v, f, np.tile(np.array(PALETTE_TREE, np.uint8), (len(v), 1))


TINT_PX_M = 1.0             # brief 48: one pixel of the yard tint texture is this many metres


def _ratio_rgb(colour=PALETTE_GREEN):
    """Texel of the yard tint: the colour that turns the terrain base colour into `PALETTE_GREEN` when the viewer multiplies the vertex colour
    by the texture. The multiplication runs in linear light, the PNG holds sRGB; the green is darker than the terrain in every channel."""
    def lin(c):
        c = np.asarray(c, float) / 255.0
        return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    r = np.clip(lin(colour) / lin(PALETTE["terrain"]), 0.0, 1.0)
    return tuple(int(round(255 * (12.92 * x if x <= 0.0031308 else 1.055 * x ** (1 / 2.4) - 0.055))) for x in r)


def render_tint(geom, box, ground=None):
    """The ground tint texture: a palette PNG (colour 0 white, colour 1 the ratio texel of the yard green) of the local `box` (x0, y0, x1, y1) at
    `TINT_PX_M`, set where `geom` covers the pixel centre. Row 0 is the north edge. `ground` (brief 49): None, or a dict {class name of
    GROUND_CLASSES: geometry}; the palette then has the colours 2 and 3 for the classes (the yard green is drawn over them). Return the PNG bytes."""
    import io
    from PIL import Image
    x0, y0, x1, y1 = box
    w, h = int(round((x1 - x0) / TINT_PX_M)), int(round((y1 - y0) / TINT_PX_M))
    xs = x0 + (np.arange(w) + 0.5) * TINT_PX_M
    ys = y1 - (np.arange(h) + 0.5) * TINT_PX_M
    X, Y = np.meshgrid(xs, ys)
    mask = np.zeros((h, w), np.uint8)
    layers = [(2 + i, ground[k]) for i, k in enumerate(GROUND_CLASSES) if ground and ground.get(k) is not None] + [(1, geom)]
    for idx, g in layers:
        if g is not None and not g.is_empty:
            shapely.prepare(g)
            mask[shapely.contains_xy(g, X.ravel(), Y.ravel()).reshape(h, w)] = idx
    im = Image.fromarray(mask, "P")
    im.putpalette([255, 255, 255, *_ratio_rgb(), *([c for k in GROUND_CLASSES for c in _ratio_rgb(GROUND_PALETTE[k])] if ground is not None else [])])
    out = io.BytesIO()
    im.save(out, "PNG", optimize=True)
    return out.getvalue()


def fit_layers(layers, terrain, aerial, glb_fn, box=None, normals=None, instances=None, tint=None):
    """Add the aerial trees and the yard green that lie in `box` (x0, y0, x1, y1; None: all) to one tile (or the scene), as many as the gzip
    budget of this tile allows. The crowns go to the instanced layer `aerial_trees` (brief 46): `instances` (the instanced layers that the
    tile has already, a dict) gets the new entry `aerial_trees`: (vertices, faces, colours, translations, scales). The yard green goes to a
    texture of the terrain (brief 48): `tint` (a dict) gets `png` and `box`, the file writer adds it to the terrain layer. `aerial`:
    {"trees": [(x, y, r)], "yard": geometry, "stats": dict}. `glb_fn(arrays, normals, instances[, tint])` writes the file. Items are ranked by
    crown or ground area per gzip byte; small crowns and small patches go first. Adds the counts to `aerial["stats"]`. The cost of a crown is
    measured on the instance buffer; the cost of a patch is its share (by outline length) of the PNG of all patches, plus once the cost of the
    texture coordinates; the real cost of the kept patches is measured at the end and patches go until the budget holds. The base size is that
    of the tile without the module, its instanced forest included."""
    st = aerial["stats"]
    instances = {} if instances is None else instances
    tint = {} if tint is None else tint
    inside = (lambda x, y: box[0] <= x < box[2] and box[1] <= y < box[3]) if box else (lambda x, y: True)
    trees = [t for t in aerial["trees"] if inside(t[0], t[1])]
    squares = [t for t in aerial.get("plaza_trees", ()) if inside(t[0], t[1])]     # brief 154: added after the budget choice, so that no other crown or patch changes
    yard = aerial["yard"]
    parts, kinds = [], []
    ground = aerial.get("ground")       # brief 49: None, or {class name: geometry}
    for kind, geom in (("green", yard), *((k, ground[k]) for k in GROUND_CLASSES if ground)):
        if geom is not None and not geom.is_empty:
            clipped = shapely.clip_by_rect(geom, *box) if box else geom
            ps = [g for g in _parts(clipped) if g.area >= 1.0]
            parts += ps
            kinds += [kind] * len(ps)
    gstats = aerial.get("ground_stats")

    def paint(idx):
        """The tint PNG of the patches `idx`."""
        cls = {k: shapely.union_all([parts[i] for i in idx if kinds[i] == k] or [shapely.Polygon()]) for k in ("green", *GROUND_CLASSES)}
        return render_tint(cls["green"], tbox, {k: cls[k] for k in GROUND_CLASSES} if ground is not None else None)

    st["trees_candidates_in_tiles"] = st.get("trees_candidates_in_tiles", 0) + len(trees)
    st["green_m2_candidates_in_tiles"] = round(st.get("green_m2_candidates_in_tiles", 0.0) + sum(g.area for g, k in zip(parts, kinds) if k == "green"), 1)
    if not trees and not parts and not squares:
        return
    base = _gz(glb_fn, layers, normals, instances)
    budget = BUDGET_SHARE * base
    order = sorted(range(len(trees)), key=lambda i: (-trees[i][2], trees[i][0], trees[i][1]))
    proto = tree_prototype()
    trans, scale = crown_instances([trees[i] for i in order], terrain)       # row k belongs to trees[order[k]]
    proto_cost = cost_tree = 0.0
    if trees:
        one = _gz(glb_fn, {}, None, {"aerial_trees": (*proto, trans[:1], scale[:1])})
        allt = _gz(glb_fn, {}, None, {"aerial_trees": (*proto, trans, scale)})
        cost_tree = max((allt - one) / (len(trees) - 1), 1.0) if len(trees) > 1 else 1.0
        proto_cost = max(one - cost_tree, 0.0)         # the prototype mesh, paid once for a tile that keeps a crown
    tbox = box
    if parts and tbox is None:       # a schema 1 scene: the texture covers the patches and a white border, a vertex outside reads the white edge
        x0, y0, x1, y1 = shapely.union_all(parts).bounds
        tbox = (math.floor(x0) - 2.0, math.floor(y0) - 2.0, math.ceil(x1) + 2.0, math.ceil(y1) + 2.0)
    fixed = 0.0
    cost_green = []
    if parts:
        terrain_only = {"terrain": layers["terrain"]}
        tnorm = {"terrain": normals["terrain"]} if normals and "terrain" in normals else None
        gz_terrain = _gz(glb_fn, terrain_only, tnorm)
        fixed = max(_gz(glb_fn, terrain_only, tnorm, None, {"png": paint([]), "box": tbox}) - gz_terrain, 0.0)
        png_all = len(paint(range(len(parts))))
        per = [max(g.length, 1.0) for g in parts]
        cost_green = [png_all * p / sum(per) for p in per]
    items = [(math.pi * trees[order[k]][2] ** 2 / cost_tree, "t", k, cost_tree) for k in range(len(order))]
    items += [(g.area / max(c, 1e-9), "g", k, c) for k, (g, c) in enumerate(zip(parts, cost_green))]
    items.sort(key=lambda it: (-it[0], it[1], it[2]))
    used, keep_t, keep_g = proto_cost if trees else 0.0, [], []
    for _, kind, i, c in items:
        extra = fixed if kind == "g" and not keep_g else 0.0
        if used + c + extra > budget:
            continue
        used += c + extra
        (keep_t if kind == "t" else keep_g).append(i)
    png = b""
    if keep_g:       # measure the real cost of the texture and drop the patches that rank last until the budget holds
        other = used - fixed - sum(cost_green[k] for k in keep_g)
        while keep_g:
            png = paint(keep_g)
            real = _gz(glb_fn, terrain_only, tnorm, None, {"png": png, "box": tbox}) - gz_terrain
            if other + real <= budget:
                break
            del keep_g[-max(1, len(keep_g) // 10):]
        used = other + (real if keep_g else 0.0)
    if keep_t or squares:
        k = np.array(sorted(keep_t), int)
        sq_trans, sq_scale = crown_instances(squares, terrain)
        instances["aerial_trees"] = (*(proto if trees else tree_prototype()), np.concatenate([trans[k], sq_trans]), np.concatenate([scale[k], sq_scale]))
    if squares:
        st["trees_plaza_kept"] = st.get("trees_plaza_kept", 0) + len(squares)
    if keep_g:
        tint["png"], tint["box"] = png, tbox
        st["tint_png_bytes"] = st.get("tint_png_bytes", 0) + len(png)
    st["trees_kept"] = st.get("trees_kept", 0) + len(keep_t)
    st["green_m2_kept"] = round(st.get("green_m2_kept", 0.0) + sum(parts[k].area for k in keep_g if kinds[k] == "green"), 1)
    if gstats is not None:
        for kind in GROUND_CLASSES:
            gstats[f"{kind}_m2_candidates"] = round(gstats.get(f"{kind}_m2_candidates", 0.0) + sum(g.area for g, k in zip(parts, kinds) if k == kind), 1)
            gstats[f"{kind}_m2_kept"] = round(gstats.get(f"{kind}_m2_kept", 0.0) + sum(parts[k].area for k in keep_g if kinds[k] == kind), 1)
    st["extra_gzip_estimate"] = st.get("extra_gzip_estimate", 0) + int(used)
    st["base_gzip_estimate"] = st.get("base_gzip_estimate", 0) + base
    if keep_t:
        st["min_kept_radius_m"] = round(min(st.get("min_kept_radius_m", 99.0), min(trees[order[i]][2] for i in keep_t)), 1)
