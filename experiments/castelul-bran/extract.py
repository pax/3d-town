"""extract.py <osm geojsonseq> <out.json>: the map data around Castelul Bran, in metres (EPSG:3844) from O, x east, y north. OSM: ODbL."""
import json, sys, numpy as np, shapely
from shapely.geometry import shape
from pyproj import Transformer

T = Transformer.from_crs(4326, 3844, always_xy=True)
O = np.round(np.array(T.transform(25.36718, 45.51495)))
out = {}
for l in open(sys.argv[1]):
    f = json.loads(l.strip("\x1e\n")); p = f["properties"]
    g = shapely.transform(shape(f["geometry"]), lambda c: np.stack(T.transform(c[:, 0], c[:, 1]), 1) - O)
    k = "%s/%s" % (p["@type"], p["@id"]); tags = {a: b for a, b in p.items() if a[0] != "@" and a in ("building", "building:part", "height", "roof:height", "highway", "natural", "landuse", "leisure", "amenity", "barrier", "waterway", "water", "man_made", "bridge", "name", "entrance")}
    if not tags or g.distance(shapely.Point(0, 0)) > 650: continue
    if k in out and g.geom_type not in ("Polygon", "MultiPolygon"): continue
    r = lambda c: np.round(np.array(c)[:, :2], 2).tolist()
    gs = [dict(area=a.geom_type == "Polygon", pts=r(a.exterior.coords if a.geom_type == "Polygon" else a.coords), holes=[r(h.coords) for h in a.interiors] if a.geom_type == "Polygon" else []) for a in getattr(g, "geoms", [g])]
    out[k] = dict(tags=tags, geom=gs)
json.dump(dict(o=O.tolist(), ways=out), open(sys.argv[2], "w"), ensure_ascii=False, separators=(",", ":")); print(len(out), O)
