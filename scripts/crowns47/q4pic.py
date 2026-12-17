"""Question 4 picture: Sibiu hall window, photo and photo with yard green (yellow), crowns (magenta), footprints (cyan)."""
import json
from lib import *
rows, ctx = analyse("sibiu")
b = json.load(open(W + "../trees-46/dbgB/sibiu.json"))
green = shapely.from_wkt(b["green"])
cx, cy, half = 228, -207, 40
t0 = tile(ctx, cx, cy, 0.01, "photo", half=half, size=640)
t1 = tile(ctx, cx, cy, 0.01, "yard+crowns", half=half, size=640, polys=ctx["d"]["bpolys"])
from PIL import ImageDraw
dr = ImageDraw.Draw(t1); o = ctx["ortho"]
def P(x, y):
    c, r = o.to_px(x + ctx["d"]["e0"] + ctx["shift"][0], y + ctx["d"]["n0"] + ctx["shift"][1])
    c0, r0 = o.to_px(cx - half + ctx["d"]["e0"] + ctx["shift"][0], cy + half + ctx["d"]["n0"] + ctx["shift"][1])
    return ((c - c0) * 640 / (2 * half * 2), (r - r0) * 640 / (2 * half * 2))
for p in shapely.get_parts(green):
    if p.geom_type == "Polygon" and p.distance(shapely.Point(cx, cy)) < 60:
        dr.line([P(*q) for q in p.exterior.coords], fill=(255, 255, 0), width=2)
for r in rows:
    if r["status"] == "kept" and abs(r["x"] - cx) < half and abs(r["y"] - cy) < half:
        a = P(r["x"], r["y"]); k = r["r"] / 0.5 * 640 / (2 * half * 2)
        dr.ellipse([a[0] - k, a[1] - k, a[0] + k, a[1] + k], outline=(255, 0, 255), width=2)
W2 = Image.new("RGB", (1290, 640)); W2.paste(t0, (0, 0)); W2.paste(t1, (650, 0)); W2.save(W + "q4-hall.png")
