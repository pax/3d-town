"""Spike 34: georeference check. For five windows, shift the OSM building outlines over a grid and keep the shift with the
strongest ortho gradient along the outlines. Prints JSON."""
import json, sys, shapely
import numpy as np
from scipy.ndimage import gaussian_filter, map_coordinates, sobel
sys.path.insert(0, __file__.rsplit("/", 1)[0])
from spike34_common import *

img = load_ortho().astype(float)
gray = img @ [0.299, 0.587, 0.114]
g = gaussian_filter(gray, 0.7)
grad = np.hypot(sobel(g, 0), sobel(g, 1))
polys, bj, raw = load_polys()
# outline points every 1 m
pts = {}
for fid, geom in polys.items():
    parts = shapely.get_parts(geom)
    P = []
    for p in parts:
        if p.geom_type != "Polygon": continue
        L = p.exterior.length
        P += [p.exterior.interpolate(d).coords[0] for d in np.arange(0, L, 1.0)]
    pts[fid] = np.array(P)
windows = {"centre": (0, 0), "NW": (-700, 700), "NE": (700, 700), "SW": (-700, -700), "SE": (500, -150)}
res = {}
shifts = np.arange(-7, 7.01, 0.5)
for name, (cx, cy) in windows.items():
    sel = [p for f, p in pts.items() if len(p) and abs(polys[f].centroid.x - cx) < 250 and abs(polys[f].centroid.y - cy) < 250]
    if not sel:
        res[name] = None; continue
    A = np.vstack(sel)
    score = np.zeros((len(shifts), len(shifts)))
    for i, dy in enumerate(shifts):
        for j, dx in enumerate(shifts):
            c, r = local_to_px(A[:, 0], A[:, 1], dx, dy)
            score[i, j] = map_coordinates(grad, [r - 0.5, c - 0.5], order=1, mode="nearest").mean()
    i, j = np.unravel_index(score.argmax(), score.shape)
    # sub-grid: parabola on the 3x3 around the max
    def sub(v, k):
        if 0 < k < len(v) - 1:
            d = v[k - 1] - 2 * v[k] + v[k + 1]
            return (v[k - 1] - v[k + 1]) / (2 * d) if d else 0
        return 0
    sx, sy = shifts[j] + sub(score[i], j), shifts[i] + sub(score[:, j], i)
    res[name] = {"n_buildings": len(sel), "n_points": len(A), "best_dx_east_m": round(float(sx), 2), "best_dy_north_m": round(float(sy), 2),
                 "score_best": round(float(score.max()), 2), "score_at_0": round(float(score[len(shifts)//2, len(shifts)//2]), 2)}
    # the OSM outline sits at +shift relative to where the image edge is: the image content is displaced by (dx,dy)
print(json.dumps(res, indent=1))
