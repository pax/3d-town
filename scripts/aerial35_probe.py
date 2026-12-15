"""Brief 35 feasibility probe on one EPSG:3844 sample: per OSM building (outline shrunk 0.75 m, shifted dx,dy):
pixel count, median Lab colour, and the dominant edge orientation inside the roof (structure tensor) compared with
the long axis of the outline (minimum rotated rectangle). Usage (PYTHONPATH=<worktree>/pipeline):
probe.py image.png bbox px crop.osm lon lat dx dy out.json"""
import json, sys
import numpy as np
import shapely
from PIL import Image
from scipy import ndimage
from shapely import affinity
from pipeline.features import read_osm, to_local_transformer
sys.path.insert(0, __import__("os").path.dirname(__file__))
from spike34_common import rgb2lab  # noqa: E402

img, bb, px, osm, lon, lat, dx, dy, out = sys.argv[1], [float(v) for v in sys.argv[2].split(",")], float(sys.argv[3]), sys.argv[4], float(sys.argv[5]), float(sys.argv[6]), float(sys.argv[7]), float(sys.argv[8]), sys.argv[9]
rgb = np.asarray(Image.open(img).convert("RGB"), float)
L = rgb.mean(-1)
gx, gy = ndimage.sobel(L, 1), -ndimage.sobel(L, 0)          # gy positive towards north
H, W = L.shape
_, e0, n0 = to_local_transformer(lon, lat)
rows = []
for oid, tg, geom, src in read_osm(osm, lon, lat)["polys"]:
    if "building" not in tg or geom.geom_type != "Polygon":
        continue
    g = affinity.translate(geom, e0 + dx, n0 + dy)
    if not shapely.contains_xy(shapely.box(bb[0] + 5, bb[1] + 5, bb[2] - 5, bb[3] - 5), *g.centroid.coords[0]):
        continue
    s = g.buffer(-0.75)
    if s.is_empty:
        continue
    x0, y0, x1, y1 = s.bounds
    c0, c1 = int((x0 - bb[0]) / px), int((x1 - bb[0]) / px) + 1
    r0, r1 = int((bb[3] - y1) / px), int((bb[3] - y0) / px) + 1
    c0, r0, c1, r1 = max(c0, 0), max(r0, 0), min(c1, W), min(r1, H)
    cc, rr = np.meshgrid(np.arange(c0, c1), np.arange(r0, r1))
    X, Y = bb[0] + (cc + 0.5) * px, bb[3] - (rr + 0.5) * px
    m = shapely.contains_xy(s, X, Y)
    n = int(m.sum())
    if n < 16:
        rows.append({"osm": oid, "px": n}); continue
    lab = np.median(rgb2lab(rgb[r0:r1, c0:c1][m]), 0)
    jx, jy = gx[r0:r1, c0:c1][m], gy[r0:r1, c0:c1][m]
    Jxx, Jyy, Jxy = (jx * jx).mean(), (jy * jy).mean(), (jx * jy).mean()
    theta = 0.5 * np.degrees(np.arctan2(2 * Jxy, Jxx - Jyy))   # dominant gradient direction
    coh = np.sqrt((Jxx - Jyy) ** 2 + 4 * Jxy ** 2) / (Jxx + Jyy + 1e-9)
    ridge = (theta + 90) % 180                                   # edges run across the gradient
    rect = shapely.minimum_rotated_rectangle(geom)
    c = np.asarray(rect.exterior.coords)[:3]
    e1, e2 = c[1] - c[0], c[2] - c[1]
    long = e1 if np.hypot(*e1) >= np.hypot(*e2) else e2
    ax = np.degrees(np.arctan2(long[1], long[0])) % 180
    elong = max(np.hypot(*e1), np.hypot(*e2)) / max(min(np.hypot(*e1), np.hypot(*e2)), 0.1)
    d = abs((ridge - ax + 90) % 180 - 90)
    rows.append({"osm": oid, "px": n, "lab": [round(v, 1) for v in lab], "coh": round(float(coh), 3),
                 "ridge_deg": round(float(ridge), 1), "axis_deg": round(float(ax), 1), "elong": round(float(elong), 2),
                 "diff_deg": round(float(d), 1), "roof_shape_tag": tg.get("roof:shape"), "roof_colour_tag": tg.get("roof:colour")})
json.dump(rows, open(out, "w"))
R = [r for r in rows if "lab" in r]
print(f"buildings {len(rows)}; with >= 16 px at {px} m: {len(R)}")
a = np.array([r["lab"] for r in R]); print("median L a b over roofs:", np.median(a, 0).round(1), "; a* p25/p75:", np.percentile(a[:, 1], [25, 75]).round(1))
cl = a[:, 1] >= 15; print(f"a* >= 15 (clay-like): {cl.mean():.1%}; a* < 8 (grey/dark): {(a[:,1] < 8).mean():.1%}")
for lo in (0.0, 0.2, 0.4):
    S = [r for r in R if r["coh"] >= lo and r["elong"] >= 1.3]
    if S:
        dd = np.array([r["diff_deg"] for r in S])
        print(f"coherence >= {lo}, elongation >= 1.3: n={len(S)}; ridge within 15 deg of long axis {np.mean(dd <= 15):.1%}, near 90 deg (>=75) {np.mean(dd >= 75):.1%}")
