#!/usr/bin/env python3
"""Brief 19, task B: overlay of the Urban Atlas raster (left) and our footprints coloured by height_m (right).
  $PY -I scripts/ua_overlay.py <town> <centre_east_3035> <centre_north_3035> <half_m> <out.png>
Without a centre, it takes the centre of the footprints."""
import json
import sys
from pathlib import Path

import numpy as np
import rasterio
import shapely
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import PatchCollection
from matplotlib.patches import Polygon as MPoly

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_urban_atlas as c

town, half, out = sys.argv[1], float(sys.argv[4]), sys.argv[5]
work = Path("/Volumes/geana/NAS-devbox/3d-cities/work/checks-19")
foot, _ = c.load_footprints(town, work)
bj = json.loads((work / "rel" / town / "buildings.json").read_text())["buildings"]
allg = shapely.union_all(list(foot.values()))
cx, cy = (float(sys.argv[2]), float(sys.argv[3])) if sys.argv[2] != "-" else allg.centroid.coords[0]
tif = next((work / "ua" / c.RASTERS[town]).rglob("*.tif"))
with rasterio.open(tif) as r:
    a = r.read(1).astype(float)
    b = r.bounds
a[a == 65535] = np.nan
fig, ax = plt.subplots(1, 2, figsize=(18, 9))
ext = [b.left, b.right, b.bottom, b.top]
for k in range(2):
    ax[k].set_xlim(cx - half, cx + half)
    ax[k].set_ylim(cy - half, cy + half)
    ax[k].set_aspect("equal")
im = ax[0].imshow(a, extent=ext, vmin=0, vmax=30, cmap="viridis")
fig.colorbar(im, ax=ax[0], shrink=0.6, label="raster m")
patches, vals = [], []
for b_ in bj.values():
    g = foot.get(b_.get("osm"))
    if g is None or b_["kind"] == "landmark":
        continue
    for p in getattr(g, "geoms", [g]):
        patches.append(MPoly(np.asarray(p.exterior.coords), closed=True))
        vals.append(b_["height_m"])
pc = PatchCollection(patches, cmap="viridis", edgecolor="k", linewidth=0.3)
pc.set_array(np.array(vals))
pc.set_clim(0, 30)
ax[1].add_collection(pc)
ax[0].add_collection(PatchCollection([MPoly(np.asarray(p.exterior.coords), closed=True) for g in foot.values()
                                      for p in getattr(g, "geoms", [g])], facecolor="none", edgecolor="r", linewidth=0.3))
ax[0].set_title(f"{town}: Urban Atlas BBH 2021 (footprints in red)")
ax[1].set_title("our footprints, colour = height_m")
fig.colorbar(pc, ax=ax[1], shrink=0.6, label="height_m")
fig.tight_layout()
fig.savefig(out, dpi=80)
