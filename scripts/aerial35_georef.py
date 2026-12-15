"""Fit the shift between OSM building outlines and an image sample in EPSG:3844 (same method as brief 34: strongest mean
image gradient along the outlines over a grid of shifts). Usage (PYTHONPATH=<worktree>/pipeline):
georef.py image.png xmin,ymin,xmax,ymax px_m crop.osm lon lat"""
import sys
import numpy as np
import shapely
from PIL import Image
from scipy import ndimage
from pipeline.features import read_osm, to_local_transformer

img, bb, px, osm, lon, lat = sys.argv[1], [float(v) for v in sys.argv[2].split(",")], float(sys.argv[3]), sys.argv[4], float(sys.argv[5]), float(sys.argv[6])
a = np.asarray(Image.open(img).convert("L"), float)
g = np.hypot(ndimage.sobel(a, 0), ndimage.sobel(a, 1))
_, e0, n0 = to_local_transformer(lon, lat)
raw = read_osm(osm, lon, lat)
pts = []
nb = 0
for oid, tg, geom, src in raw["polys"]:
    if "building" not in tg:
        continue
    for ring in ([geom.exterior] if geom.geom_type == "Polygon" else [p.exterior for p in geom.geoms]):
        L = ring.length
        d = np.arange(0, L, 0.5)
        p = shapely.get_coordinates(shapely.line_interpolate_point(ring, d))
        X, Y = p[:, 0] + e0, p[:, 1] + n0
        m = (X > bb[0] + 10) & (X < bb[2] - 10) & (Y > bb[1] + 10) & (Y < bb[3] - 10)
        if m.mean() > 0.9:
            pts.append(np.c_[X[m], Y[m]]); nb += 1
P = np.vstack(pts)
best = None
res = {}
for dx in np.arange(-10, 10.01, 0.5):
    for dy in np.arange(-10, 10.01, 0.5):
        c = (P[:, 0] + dx - bb[0]) / px - 0.5
        r = (bb[3] - (P[:, 1] + dy)) / px - 0.5
        v = ndimage.map_coordinates(g, [r, c], order=1).mean()
        res[(dx, dy)] = v
        if best is None or v > best[0]:
            best = (v, dx, dy)
v0 = res[(0.0, 0.0)]
print(f"{img}: {nb} buildings, {len(P)} outline points; best shift east {best[1]:+.2f} m north {best[2]:+.2f} m; "
      f"gradient {best[0]:.1f} vs {v0:.1f} at zero shift (ratio {best[0]/v0:.3f})")
