"""T01: compare candidate 6 km windows: length of hiking route and path inside, pistes and lifts fully inside, named peaks inside.
Usage: python -I window_pick.py CROP.osm"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import osmload
import numpy as np
from shapely import LineString, box, Point
from shapely.ops import unary_union
from pyproj import Transformer
nodes, nt, ways, rels = osmload.load(sys.argv[1])
fwd = Transformer.from_crs(4326, 3844, always_xy=True)
ids = list(nodes); a = np.array([nodes[i] for i in ids]); E, N = fwd.transform(a[:, 0], a[:, 1])
P = dict(zip(ids, zip(E, N)))
def line(w):
    pts = [P[n] for n in ways[w][0] if n in P]
    return LineString(pts) if len(pts) > 1 else None
hik = set(); 
for r, (tg, m) in rels.items():
    if tg.get("type") == "route" and tg.get("route") == "hiking" and tg.get("network") in ("lwn", "nwn", "rwn", None) and "E8" not in (tg.get("name") or ""):
        hik |= {x[1] for x in m if x[0] == "way"}
lifts = [line(w) for w, (r, t) in ways.items() if t.get("aerialway") in ("cable_car", "gondola", "chair_lift", "platter", "drag_lift") and line(w)]
pist = [line(w) for w, (r, t) in ways.items() if t.get("piste:type") and line(w)]
peaks = {tg["name"]: P[n] for n, tg in nt.items() if tg.get("natural") == "peak" and tg.get("name") and n in P}
paths = [line(w) for w, (r, t) in ways.items() if t.get("highway") in ("path", "track", "footway") and line(w)]
hl = [line(w) for w in hik if w in ways and line(w)]
e0, n0 = fwd.transform(25.558, 45.580)
print("peaks near (local to 25.558,45.580):", {k: (round(v[0] - e0), round(v[1] - n0)) for k, v in peaks.items() if abs(v[0] - e0) < 9000 and abs(v[1] - n0) < 9000})
for lon, lat in ((25.558, 45.580), (25.566, 45.580), (25.575, 45.575), (25.566, 45.572), (25.560, 45.585)):
    ce, cn = fwd.transform(lon, lat); W = box(ce - 3000, cn - 3000, ce + 3000, cn + 3000)
    f = lambda gs: sum(g.intersection(W).length for g in gs) / 1000
    full = lambda gs: sum(g.length for g in gs if g.intersects(W)) / 1000
    print(lon, lat, "hiking-way km in: %.1f (of %.1f touching)" % (f(hl), full(hl)), "paths+tracks km %.1f" % f(paths),
          "pistes whole inside: %d/%d" % (sum(W.contains(g) for g in pist), len(pist)), "lifts whole inside: %d/%d" % (sum(W.contains(g) for g in lifts), len(lifts)))
