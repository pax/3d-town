"""Building heights from Google Open Buildings 2.5D Temporal (brief 135): a raster of 4 m effective resolution, for places without EUBUCCO.

town.yaml: `heights: {source: open_buildings, tile: "<S2 cell>_<year>_06_30/<file>.tif"}`. The tile must have the `crs` of the town. The build pins a
window of it at 1 m, like the GEDTM30 window. An outline takes the 75th percentile of the pixels inside it: the edge pixels of a small
house mix the roof with the yard."""
from datetime import datetime, timezone
import hashlib
import logging
import os

import numpy as np

from . import fetch

log = logging.getLogger("pipeline")
URL = "https://storage.googleapis.com/open-buildings-temporal-data/v1/geotiffs/"
LICENCE = "CC BY 4.0 (Google Open Buildings 2.5D Temporal v1)"
DATASET = "Open Buildings 2.5D"
PERCENTILE, MIN_PIXELS = 75, 6
RULE = f"percentile {PERCENTILE} of the 1 m pixels inside the outline"


def ensure_window(town_id, tile, bounds, crs):
    """Pin the building_height band for `bounds` (x_min, y_min, x_max, y_max in `crs`, whole metres). Return (path, registry entry)."""
    import rasterio
    from rasterio.windows import from_bounds
    fetch.SOURCES.mkdir(parents=True, exist_ok=True)
    registry = fetch.SOURCES / "SOURCES.json"
    tag = hashlib.sha1(f"{tile}|{bounds}".encode()).hexdigest()[:8]
    name = f"openbuildings_{town_id}_{tag}.tif"
    path = fetch.SOURCES / name
    if path.exists():
        with fetch.registry_lock(registry):
            entry = fetch._read(registry).get(name)
        if entry is None or entry["sha256"] != fetch.sha256(path):
            raise RuntimeError(f"{name} does not match SOURCES.json")
        return path, fetch.pin(registry, name, entry)
    url = URL + tile
    log.info("read the Open Buildings window %s", bounds)
    with rasterio.Env(GDAL_HTTP_TIMEOUT=60, GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR"):
        with rasterio.open(url) as src:
            if src.crs.to_string() != crs:
                raise ValueError(f"the Open Buildings tile has {src.crs}, the town has {crs}")
            level = src.overviews(2).index(2)      # 1 m of 0.5 m; the list of this dataset runs from coarse to fine
            band = src.descriptions.index("building_height") + 1
        with rasterio.open(url, overview_level=level) as src:
            b = src.bounds
            if bounds[0] < b.left or bounds[1] < b.bottom or bounds[2] > b.right or bounds[3] > b.top:
                raise ValueError("the Open Buildings tile does not cover the scene")
            win = from_bounds(*bounds, transform=src.transform).round_offsets().round_lengths()
            data, transform = src.read(band, window=win), src.window_transform(win)
    part = path.with_name(f"{name}.{os.getpid()}.part")
    try:
        with rasterio.open(part, "w", driver="GTiff", height=data.shape[0], width=data.shape[1], count=1, dtype="float32", crs=crs,
                           transform=transform, compress="deflate", predictor=3, tiled=True, nodata=-99) as dst:
            dst.write(data.astype("float32"), 1)
        entry = {"url": url, "date": datetime.now(timezone.utc).strftime("%Y-%m-%d"), "window_bounds": list(bounds), "crs": crs,
                 "sha256": fetch.sha256(part), "bytes": part.stat().st_size, "licence": LICENCE}
        with fetch.registry_lock(registry):
            os.replace(part, path)
            entry = fetch._merge(registry, name, entry)
    finally:
        part.unlink(missing_ok=True)
    return path, entry


def heights(path, polys, e0, n0):
    """{index: height} for the outlines `polys` (local metres, origin e0, n0). An outline with fewer than MIN_PIXELS built pixels has none."""
    import rasterio
    from rasterio.features import rasterize
    from affine import Affine
    with rasterio.open(path) as src:
        h, t = src.read(1), src.transform
    local = Affine(t.a, t.b, t.c - e0, t.d, t.e, t.f - n0)
    shapes = [(g, i + 1) for i, g in enumerate(polys) if g is not None and not g.is_empty]
    if not shapes:
        return {}
    label = rasterize(shapes, out_shape=h.shape, transform=local, dtype="int32")
    ok = (label > 0) & (h > 0) & np.isfinite(h)
    lab, val = label[ok], h[ok]
    order = np.argsort(lab, kind="stable")
    ids, start = np.unique(lab[order], return_index=True)
    out = {}
    for i, v in zip(ids, np.split(val[order], start[1:])):
        if len(v) >= MIN_PIXELS:
            out[int(i) - 1] = round(float(np.percentile(v, PERCENTILE)), 1)
    return out
