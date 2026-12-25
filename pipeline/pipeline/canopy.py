"""Tree crowns from the Meta and WRI canopy height map (brief 142, scene contract v2.62), for places without a usable orthophoto.

town.yaml: `trees: {source: canopy_height, tile: "<quadkey>", shift_m: [east, north]}`. `shift_m` (default [0, 0]) moves the canopy onto the map. The tile (Web Mercator, about 1.2 m, one byte for one pixel: height in metres) lies
in `sources/canopy/<quadkey>.tif`. The build pins a window of it; the entry of the window names the tile, its size and its checksum. A rebuild with
a pinned window does not read the tile.

A crown is a point of the canopy. The local maxima of the smoothed canopy come first, by height; then the other canopy pixels fill the gaps in the order of a fixed hash, the least distance between two centres
grows with the height and with the canopy share around the point, and the radius comes from the canopy area that is nearest to the centre. The data
does not show single trees: the crowns are an estimate of where the canopy is, not a count of trees."""
from datetime import datetime, timezone
import logging
import hashlib
import math
import os

import numpy as np
from scipy import ndimage

from . import fetch

log = logging.getLogger("pipeline")

URL = "https://dataforgood-fb-data.s3.amazonaws.com/forests/v1/alsgedi_global_v6_float/chm/{tile}.tif"
LICENCE = "CC BY 4.0 (Meta and WRI, High Resolution Canopy Height)"
METHOD = "canopy_crowns/1"
H_MIN_M, H_MAX_M = 4.0, 16.0          # the height of a drawn crown
PX_M = 1.0
HEIGHT_MIN_M = 3.0                   # a lower pixel is no canopy
R_MIN_M, R_MAX_M = 1.5, 8.0
SEP_PER_HEIGHT, SEP_MIN_M, SEP_MAX_M = 0.6, 4.0, 9.0
CAP_PER_HA = 40                      # at most this many trees in a square of 100 m x 100 m
RADIUS_FACTOR = 1.15                 # a circle with the area of its canopy cell leaves gaps between neighbours; this closes them
AREA_MIN_M2 = 6.0                    # a smaller canopy cell is noise, not a tree
ROOF_REACH_M = 2.5                   # a crown may reach this far over a building outline
GIVEN_CLEAR = 1.5                    # no crown centre this many radii from a tree that OSM maps (a banyan stays one wide crown)


def ensure_window(town_id, tile, bounds, crs):
    """Pin the canopy heights for `bounds` (x_min, y_min, x_max, y_max in `crs`). Return (path, registry entry)."""
    import rasterio
    from rasterio.warp import transform_bounds
    from rasterio.windows import Window, from_bounds
    fetch.SOURCES.mkdir(parents=True, exist_ok=True)
    registry = fetch.SOURCES / "SOURCES.json"
    tag = hashlib.sha1(f"{tile}|{bounds}|{crs}".encode()).hexdigest()[:8]
    name = f"canopy_{town_id}_{tag}.tif"
    path = fetch.SOURCES / name
    if path.exists():
        with fetch.registry_lock(registry):
            entry = fetch._read(registry).get(name)
        if entry is None or entry["sha256"] != fetch.sha256(path):
            raise RuntimeError(f"{name} does not match SOURCES.json")
        return path, fetch.pin(registry, name, entry)
    full = fetch.SOURCES / "canopy" / f"{tile}.tif"
    if not full.exists():
        raise RuntimeError(f"put the canopy tile in {full} (from {URL.format(tile=tile)})")
    with rasterio.open(full) as src:
        b = transform_bounds(crs, src.crs, *bounds, densify_pts=21)
        if b[0] < src.bounds.left or b[1] < src.bounds.bottom or b[2] > src.bounds.right or b[3] > src.bounds.top:
            raise ValueError("the canopy tile does not cover the scene")
        w = from_bounds(*b, transform=src.transform)
        col, row = math.floor(w.col_off), math.floor(w.row_off)
        win = Window(col, row, math.ceil(w.col_off + w.width) - col, math.ceil(w.row_off + w.height) - row)
        data, transform, src_crs = src.read(1, window=win), src.window_transform(win), src.crs
    part = path.with_name(f"{name}.{os.getpid()}.part")
    try:
        with rasterio.open(part, "w", driver="GTiff", height=data.shape[0], width=data.shape[1], count=1, dtype="uint8", crs=src_crs,
                           transform=transform, compress="deflate", predictor=2, tiled=True) as dst:
            dst.write(data, 1)
        entry = {"url": URL.format(tile=tile), "date": datetime.now(timezone.utc).strftime("%Y-%m-%d"), "window_bounds": list(bounds), "crs": crs,
                 "sha256": fetch.sha256(part), "bytes": part.stat().st_size, "licence": LICENCE,
                 "tile": {"name": full.name, "bytes": full.stat().st_size, "sha256": fetch.sha256(full)}}
        with fetch.registry_lock(registry):
            os.replace(part, path)
            entry = fetch._merge(registry, name, entry)
    finally:
        part.unlink(missing_ok=True)
    return path, entry


def grid(path, e0, n0, hx, hy, crs, shift=(0.0, 0.0)):
    """The canopy height on the local grid of the scene: PX_M cells from -hx to hx and -hy to hy, row 0 in the north.
    `shift` (east, north) moves the canopy on the map: the value at a point comes from the raw canopy at the point minus the shift."""
    import rasterio
    from affine import Affine
    from rasterio.warp import Resampling, reproject
    w, h = int(round(2 * hx / PX_M)), int(round(2 * hy / PX_M))
    out = np.zeros((h, w), np.float32)
    with rasterio.open(path) as src:
        reproject(src.read(1).astype(np.float32), out, src_transform=src.transform, src_crs=src.crs,
                  dst_transform=Affine(PX_M, 0, e0 - hx - shift[0], 0, -PX_M, n0 + hy - shift[1]), dst_crs=crs, resampling=Resampling.bilinear)
    return out


def raster(geom, shape, hx, hy):
    """The pixels of the local grid whose centre lies in `geom` (shapely, local metres)."""
    from affine import Affine
    from rasterio.features import rasterize
    if geom is None or geom.is_empty:
        return np.zeros(shape, bool)
    return rasterize([(geom, 1)], out_shape=shape, transform=Affine(PX_M, 0, -hx, 0, -PX_M, hy), dtype="uint8").astype(bool)


def _disk(r):
    y, x = np.ogrid[-r:r + 1, -r:r + 1]
    return x * x + y * y <= r * r


def _block(blocked, row, col, disk):
    r = disk.shape[0] // 2
    h, w = blocked.shape
    r0, r1, c0, c1 = max(row - r, 0), min(row + r + 1, h), max(col - r, 0), min(col + r + 1, w)
    blocked[r0:r1, c0:c1] |= disk[r0 - row + r:r1 - row + r, c0 - col + r:c1 - col + r]


def _given_radius(canopy, row, col):
    """The radius of the canopy round a tree that OSM maps: the connected canopy within R_MAX_M of the point. None: no canopy at the point."""
    R = int(R_MAX_M / PX_M)
    h, w = canopy.shape
    r0, r1, c0, c1 = max(row - R, 0), min(row + R + 1, h), max(col - R, 0), min(col + R + 1, w)
    part = canopy[r0:r1, c0:c1] & _disk(R)[r0 - row + R:r1 - row + R, c0 - col + R:c1 - col + R]
    lab, _ = ndimage.label(part)
    near = lab[max(row - r0 - 2, 0):row - r0 + 3, max(col - c0 - 2, 0):col - c0 + 3]
    if not near.any():
        return None
    k = np.bincount(near[near > 0]).argmax()
    return float(np.clip(math.sqrt((lab == k).sum() * PX_M * PX_M / math.pi), R_MIN_M, R_MAX_M))


def _crown_height(sm, r):
    """The canopy height at the centre plus 1 m, at least 1.4 radii (a wide crown is not a flat disc)."""
    return round(float(np.clip(max(sm + 1.0, 1.4 * r), H_MIN_M, H_MAX_M)), 1)


def crowns(height, blocked_ground, building, hx, hy, given=()):
    """The crowns of the canopy grid `height` (see `grid`). `blocked_ground`: pixels where no centre may lie (buildings, roads, squares, water);
    `building`: the building pixels alone (they limit the radius). `given`: trees that exist already, [(x, y)] in local metres (OSM).
    Return (new [(x, y, r, h)], (r, h) of each given tree or None where the canopy shows none, stats)."""
    canopy = height >= HEIGHT_MIN_M
    seen = canopy & ~building
    free = canopy & ~blocked_ground
    sm = ndimage.gaussian_filter(height, 1.0 / PX_M)
    share = ndimage.uniform_filter(seen.astype(np.float32), int(round(100 / PX_M)))
    sep = np.clip(SEP_PER_HEIGHT * sm, SEP_MIN_M, SEP_MAX_M)
    sep = np.maximum(sep, 0.8 * np.sqrt(share * 1e4 / CAP_PER_HA))      # a dense stand takes few large crowns that touch
    H, W = height.shape
    blocked = np.zeros(height.shape, bool)
    cells = []                  # (row, col) of every centre: the given trees first, then the crowns
    used = np.zeros((int(math.ceil(H * PX_M / 100)), int(math.ceil(W * PX_M / 100))), np.int32)
    given_radius = []
    for x, y in given:
        row, col = int((hy - y) // PX_M), int((x + hx) // PX_M)
        if not (0 <= row < H and 0 <= col < W):
            given_radius.append(None)
            continue
        r = _given_radius(canopy, row, col)
        given_radius.append(None if r is None else (round(r, 1), _crown_height(sm[row, col], r)))
        _block(blocked, row, col, _disk(int(round((r * GIVEN_CLEAR if r else 3.0) / PX_M))))
        used[int(row * PX_M // 100), int(col * PX_M // 100)] += 1
        cells.append((row, col))
    n_given = len(cells)
    peak = free & (sm == ndimage.maximum_filter(sm, size=int(round(5 / PX_M)) | 1))
    disks = {}
    for mask in (peak, free & ~peak):       # the maxima first, then the rest of the canopy fills the gaps
        rr, cc = np.nonzero(mask)
        # equal heights (a flat stand) must not give rows of trees: a fixed hash of the pixel decides, and it alone orders the gap pixels
        mix = (rr.astype(np.uint64) * 2654435761 ^ cc.astype(np.uint64) * 40503) * 2246822519 % (1 << 32)
        order = np.lexsort((mix, -sm[rr, cc])) if mask is peak else np.argsort(mix, kind="stable")
        for i in order:
            row, col = int(rr[i]), int(cc[i])
            if blocked[row, col]:
                continue
            k = int(round(float(sep[row, col]) / PX_M))
            if k not in disks:
                disks[k] = _disk(k)
            _block(blocked, row, col, disks[k])
            cells.append((row, col))
    seeds = np.zeros(height.shape, np.int32)
    for n, (row, col) in enumerate(cells):
        seeds[row, col] = n + 1
    if not cells:
        return [], given_radius, {"method": METHOD, "canopy_share": round(float(canopy.mean()), 4), "crowns_found": 0}
    dist, (ir, ic) = ndimage.distance_transform_edt(seeds == 0, return_indices=True)
    owner = np.where(seen & (dist * PX_M <= R_MAX_M), seeds[ir, ic], 0)
    area = np.bincount(owner.ravel(), minlength=len(cells) + 1)[1:] * PX_M * PX_M
    edge = ndimage.distance_transform_edt(~building) * PX_M
    out = []
    for n in range(n_given, len(cells)):
        row, col = cells[n]
        if area[n] < AREA_MIN_M2:
            continue
        r = min(math.sqrt(area[n] / math.pi) * RADIUS_FACTOR, float(edge[row, col]) + ROOF_REACH_M, R_MAX_M)
        r = max(r, R_MIN_M)
        out.append((round((col + 0.5) * PX_M - hx, 2), round(hy - (row + 0.5) * PX_M, 2), round(r, 1), _crown_height(sm[row, col], r)))
    found = len(out)
    kept = []
    for t in sorted(out, key=lambda t: (-t[2], t[0], t[1])):       # the cap of each hectare: the smallest crowns go
        cell = (int((hy - t[1]) // 100), int((t[0] + hx) // 100))
        if used[cell] < CAP_PER_HA:
            used[cell] += 1
            kept.append(t)
    kept.sort()
    stats = {"method": METHOD, "canopy_share": round(float(canopy.mean()), 4), "crowns_found": found, "crowns_capped": found - len(kept),
             "osm_trees": len(given_radius), "osm_trees_in_canopy": sum(r is not None for r in given_radius)}
    return kept, given_radius, stats
