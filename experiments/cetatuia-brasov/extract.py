"""Pin the map data: extract.py <osm geojsonseq> <GEDTM30 window.tif> <Brașov release buildings.json> -> osm.json (the fortress), wide.json + wide.npz (surroundings).
Heights of the city: the Brașov release (OSM tags and EUBUCCO v0.2, both ODbL). OSM: ODbL. Terrain: GEDTM30 v1.2, CC BY 4.0. Metres (EPSG:3844), x east, y north, from the centre of the wall ring way/29603043."""
import sys, json, numpy as np, rasterio, shapely
from pyproj import Transformer
from shapely.geometry import shape
T = Transformer.from_crs(4326, 3844, always_xy=True); F = [json.loads(l.strip("\x1e\n")) for l in open(sys.argv[1])]
xy = lambda g: shapely.transform(g, lambda c: np.stack(T.transform(c[:, 0], c[:, 1]), 1))
ring = next(xy(shape(f["geometry"])) for f in F if f["properties"]["@id"] == 29603043 and f["geometry"]["type"] != "LineString"); o = np.round(np.array(ring.centroid.coords[0]), 2)
R = lambda c, k=1: np.round(np.array(c)[:, :2], k).tolist()
BLD = {b["osm"]: b for b in json.load(open(sys.argv[3]))["buildings"].values()}
out, near, seen = dict(buildings=[], roads=[], forest=[], grass=[], water=[]), [], set()
for f in F:
    p = f["properties"]; g = shapely.transform(xy(shape(f["geometry"])), lambda c: c - o); d = g.distance(shapely.Point(0, 0)); key = (p["@type"], p["@id"], g.geom_type)
    if d > 1750 or key in seen: continue
    seen.add(key); ps = [a for a in getattr(g, "geoms", [g]) if a.geom_type == "Polygon"]; tags = {k: v for k, v in p.items() if k[0] != "@"}
    if d < 140 and g.geom_type != "Point" and g.area < 2e4 and ("building" in p or "highway" in p or "barrier" in p or "place" in p):
        for a in ps or ([] if "building" in p or "barrier" in p else [g]): near.append(dict(id="%s/%s" % (p["@type"], p["@id"]), tags=tags, pts=R(a.exterior.coords if ps else a.coords, 2), holes=[R(h.coords, 2) for h in a.interiors] if ps else []))
    if ps and "building" in p: b = BLD.get("%s/%s" % (p["@type"], p["@id"]), {}); out["buildings"] += [[R(a.simplify(.3).exterior.coords), b.get("eave_m"), b.get("height_m"), b.get("roof_shape"), b.get("roof_colour")] for a in ps]
    elif ps and (p.get("landuse") == "forest" or p.get("natural") in ("wood", "scrub")): out["forest"] += [[R(c.coords) for c in (a.simplify(3).exterior, *a.simplify(3).interiors)] for a in ps]
    elif ps and p.get("landuse") == "grass" and d < 300: out["grass"] += [R(a.simplify(1).exterior.coords) for a in ps]
    elif "highway" in p and g.geom_type == "LineString": out["roads"].append([p["highway"], R(g.simplify(1).coords)])
    elif "waterway" in p and g.geom_type == "LineString": out["water"].append(R(g.simplify(1).coords))
json.dump(dict(o=o.tolist(), ways=near), open("osm.json", "w"), indent=0, ensure_ascii=False); json.dump(out, open("wide.json", "w"), separators=(",", ":"))
with rasterio.open(sys.argv[2]) as r:
    a, t = r.read(1).astype(float), r.transform; i, j = np.mgrid[:a.shape[0], :a.shape[1]]; x, y = T.transform(t.c + (j + .5) * t.a, t.f + (i + .5) * t.e); x, y = x - o[0], y - o[1]; z = a * .1 if a.max() > 3000 else a; k = np.hypot(x, y) < 1900
np.savez_compressed("wide.npz", x=np.float32(x[k]), y=np.float32(y[k]), z=np.float32(z[k])); print(o, len(near), {k: len(v) for k, v in out.items()}, "terrain", z[k].min(), z[k].max(), "extent", x[k].min(), x[k].max(), y[k].min(), y[k].max())
