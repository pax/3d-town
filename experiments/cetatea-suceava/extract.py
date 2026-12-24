"""Pin the map inputs of the surroundings: extract.py <OSM geojsonseq of the area> <GEDTM30 window .npz> -> around.json.
Metres (EPSG:3844) from O of build.py. OSM: ODbL. Terrain: GEDTM30 v1.2, CC BY 4.0. The area: osmium extract -b 26.245,47.632,26.295,47.658
of the pinned Romania file, then osmium export -f geojsonseq -a type,id. The window: the GEDTM30 cloud file, the same box and 0.001 degree more on the east."""
import json, os, sys, numpy as np, shapely
from pyproj import Transformer
from scipy.ndimage import map_coordinates
from shapely.geometry import shape
HERE = os.path.dirname(os.path.abspath(__file__)); O = np.array([595559., 683629.])
T, I = Transformer.from_crs(4326, 3844, always_xy=True), Transformer.from_crs(3844, 4326, always_xy=True)
FAR = 720.
roads, bld, wood, park = [], [], [], []
box = shapely.box(-FAR, -FAR, FAR, FAR)
for line in open(sys.argv[1]):
    f = json.loads(line.strip("\x1e\n")); p = f["properties"]
    if f["geometry"]["type"] == "Point": continue
    g = shapely.transform(shape(f["geometry"]), lambda c: np.stack(T.transform(c[:, 0], c[:, 1]), 1) - O)
    if not g.intersects(box): continue
    poly = g.geom_type in ("Polygon", "MultiPolygon"); r = lambda c: np.round(np.array(c), 1).tolist()
    if poly and (p.get("landuse") == "forest" or p.get("natural") == "wood" or p.get("leisure") == "park"):
        for q in getattr(shapely.make_valid(g).intersection(box).simplify(3), "geoms", [shapely.make_valid(g).intersection(box).simplify(3)]):
            if q.geom_type == "Polygon" and q.area > 50: (park if p.get("leisure") == "park" else wood).append([r(q.exterior.coords), *[r(h.coords) for h in q.interiors]])
    elif not poly and p.get("highway") and "tunnel" not in p and "bridge" not in p and p["highway"] != "steps":
        w = 3.2 if p["highway"] in ("primary", "secondary", "tertiary", "residential", "living_street", "unclassified") else 2.2 if p["highway"] in ("service", "track") else 1.1
        roads.append([w, r(g.simplify(.6).coords)])
    elif poly and "building" in p and p["@type"] == "way" and p["@id"] != 233236934 and not p.get("barrier"):
        q = max(getattr(g, "geoms", [g]), key=lambda a: a.area)
        if q.area > 20 and np.hypot(*np.mean(q.exterior.coords, 0)) > 82:
            try: h = float(p.get("height") or 3.0 * float(p["building:levels"]) + 2.0)
            except (KeyError, ValueError): h = None
            bld.append([r(q.simplify(.8).exterior.coords)[:-1], h])
d = np.load(sys.argv[2]); a, t = d["a"], d["t"]; g = np.arange(-FAR, FAR + 1, 12.); X, Y = np.meshgrid(g, g)
lo, la = I.transform(X + O[0], Y + O[1]); z = map_coordinates(a, [(np.asarray(la) - t[5]) / t[4] - .5, (np.asarray(lo) - t[2]) / t[0] - .5], order=1, mode="nearest")
json.dump(dict(wood=wood, park=park, roads=roads, buildings=bld, grid=[-FAR, 12.0, len(g)], dem=np.round(z, 1).tolist()), open(os.path.join(HERE, "around.json"), "w"), separators=(",", ":"))
print(len(roads), "roads", len(bld), "buildings", sum(b[1] is None for b in bld), "without height", len(wood), "woods", len(park), "parks, z", float(z.min()), float(z.max()))
