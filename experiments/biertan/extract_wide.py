"""Pin the surroundings of Biertan: extract_wide.py <osm geojsonseq> <dem.npz> -> wide.npz + wide.json (OSM: ODbL; terrain: GEDTM30 v1.2, CC BY 4.0). Metres from the church centre."""
import sys, json, numpy as np, shapely
from pyproj import Transformer
from shapely.geometry import shape
from shapely.ops import transform
o = json.load(open("osm.json"))["o"]; T = Transformer.from_crs(4326, 3844, always_xy=True); loc = lambda x, y: tuple(np.array(T.transform(x, y)) - np.array(o)[:, None]) if np.ndim(x) else tuple(np.array(T.transform(x, y)) - o)
out = dict(buildings=[], roads=[], forest=[], vineyard=[], water=[])
R = lambda c: [[round(a, 1), round(b, 1)] for a, b in np.array(c)[:, :2]]
for l in open(sys.argv[1]):
    f = json.loads(l.strip("\x1e\n")); p = f["properties"]; g = transform(loc, shape(f["geometry"]))
    if g.distance(shapely.Point(0, 0)) > 1750: continue
    ps = [a for a in getattr(g, "geoms", [g]) if a.geom_type == "Polygon"]
    if "building" in p: out["buildings"] += [R(a.exterior.coords) for a in ps]
    elif p.get("landuse") in ("forest", "vineyard", "orchard") or p.get("natural") in ("wood", "scrub"): out["forest" if p.get("landuse") == "forest" or p.get("natural") else "vineyard"] += [R(a.simplify(4).exterior.coords) for a in ps]
    elif "highway" in p and g.geom_type == "LineString": out["roads"].append([p["highway"], R(g.simplify(1).coords)])
    elif "waterway" in p and g.geom_type == "LineString": out["water"].append(R(g.simplify(1).coords))
d = np.load(sys.argv[2]); a, t = d["a"], d["t"]; r, c = np.mgrid[:a.shape[0], :a.shape[1]]; x, y = T.transform(t[2] + (c + .5) * t[0], t[5] + (r + .5) * t[4])
np.savez_compressed("wide.npz", x=np.float32(x - o[0]), y=np.float32(y - o[1]), z=np.float32(a * .1 if a.max() > 2000 else a)); json.dump(out, open("wide.json", "w"), separators=(",", ":"))
print({k: len(v) for k, v in out.items()}, a.min(), a.max())
