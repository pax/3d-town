"""Pin the map data: extract.py <osm geojsonseq> <town lon> <town lat> <cx> <cy> <radius> <out.json>. Metres (EPSG:3844) from the town centre, x east, y north. OSM: ODbL."""
import sys, json, numpy as np, shapely
from pyproj import Transformer
from shapely.geometry import shape
seq, lon, lat, cx, cy, rad, dst = sys.argv[1], *map(float, sys.argv[2:7]), sys.argv[7]
T = Transformer.from_crs(4326, 3844, always_xy=True); o = np.array(T.transform(lon, lat)); out = {}
for l in open(seq):
    f = json.loads(l.strip("\x1e\n")); p = f["properties"]; g = shapely.transform(shape(f["geometry"]), lambda c: np.stack(T.transform(c[:, 0], c[:, 1]), 1) - o)
    k = "%s/%s" % (p["@type"], p["@id"]); tags = {a: b for a, b in p.items() if a[0] != "@"}
    if g.distance(shapely.Point(cx, cy)) > rad or g.length > 6000 or not any(a in tags for a in ("building", "barrier", "historic", "highway", "natural", "tourism", "aerialway", "railway", "landuse", "man_made")): continue
    ps = [a for a in getattr(g, "geoms", [g])]
    if k in out and ps[0].geom_type != "Polygon": continue
    r = lambda c: np.round(np.array(c)[:, :2], 2).tolist()
    out[k] = dict(tags=tags, geom=[dict(pts=r(a.exterior.coords if a.geom_type == "Polygon" else a.coords), holes=[r(h.coords) for h in a.interiors] if a.geom_type == "Polygon" else [], area=a.geom_type == "Polygon") for a in ps])
json.dump(dict(o=np.round(o, 2).tolist(), ways=out), open(dst, "w"), ensure_ascii=False, separators=(",", ":")); print(len(out), o)
