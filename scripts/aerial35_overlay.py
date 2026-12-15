"""Draw OSM building outlines (red, zero shift; yellow, shifted by dx,dy) on the central 200 m of an EPSG:3844 sample.
Usage (PYTHONPATH=<worktree>/pipeline): overlay.py image.png bbox px crop.osm lon lat dx dy out.png"""
import sys
from PIL import Image, ImageDraw
from pipeline.features import read_osm, to_local_transformer
img, bb, px, osm, lon, lat, dx, dy, out = sys.argv[1], [float(v) for v in sys.argv[2].split(",")], float(sys.argv[3]), sys.argv[4], float(sys.argv[5]), float(sys.argv[6]), float(sys.argv[7]), float(sys.argv[8]), sys.argv[9]
im = Image.open(img).convert("RGB")
d = ImageDraw.Draw(im)
_, e0, n0 = to_local_transformer(lon, lat)
for oid, tg, geom, src in read_osm(osm, lon, lat)["polys"]:
    if "building" not in tg:
        continue
    for ring in ([geom.exterior] if geom.geom_type == "Polygon" else [p.exterior for p in geom.geoms]):
        for sx, sy, col in ((0, 0, (255, 0, 0)), (dx, dy, (255, 255, 0))):
            pts = [((x + e0 + sx - bb[0]) / px, (bb[3] - (y + n0 + sy)) / px) for x, y in ring.coords]
            d.line(pts, fill=col, width=1)
w = im.size[0]
im.crop((int(w * 0.3), int(w * 0.3), int(w * 0.7), int(w * 0.7))).save(out)
