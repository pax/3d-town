"""Pin the inputs of the surroundings: pin.py <osm geojsonseq> <buildings.json of the town release> -> around.json, terrain.npz. Metres from the town centre.
Run ../cetatea-rasnov/extract.py first (osm.json); it drops the coast line (longer than 6 km) and the parks. Map: OSM, ODbL. House heights: OSM and EUBUCCO, ODbL. Terrain: GEDTM30, CC BY 4.0, the nodes of the town scene."""
import sys, json, numpy as np, shapely
from pyproj import Transformer
from shapely.geometry import shape
sys.path.insert(0, "../../pipeline")
from pipeline.terrain import load_terrain, Terrain
T = Transformer.from_crs(4326, 3844, always_xy=True); o = np.array(T.transform(28.65853, 44.17414)); box = shapely.box(-150, -950, 1000, 200); coast, parks, seen = [], [], set(); r = lambda g: np.round(np.array(g.coords)[:, :2], 1).tolist()
for l in open(sys.argv[1]):
    f = json.loads(l.strip("\x1e\n")); p = f["properties"]
    if (p["@id"], f["geometry"]["type"]) in seen or not (p.get("natural") == "coastline" or p.get("leisure") in ("park", "garden") or p.get("landuse") == "grass"): continue
    seen.add((p["@id"], f["geometry"]["type"])); g = shapely.transform(shape(f["geometry"]), lambda c: np.stack(T.transform(c[:, 0], c[:, 1]), 1) - o).intersection(box)
    for a in getattr(g, "geoms", [g]):
        if a.is_empty: continue
        if p.get("natural") == "coastline" and a.geom_type == "LineString": coast.append(r(a))
        if a.geom_type == "Polygon" and "natural" not in p: parks.append(r(a.exterior))
H = {b["osm"]: [b.get("eave_m"), b.get("height_m"), b.get("roof_shape")] for b in json.load(open(sys.argv[2]))["buildings"].values()}; W = json.load(open("osm.json"))["ways"]
json.dump(dict(coast=coast, parks=parks, heights={k: H[k] for k in W if k in H}), open("around.json", "w"), separators=(",", ":"))
S = "/Volumes/geana/NAS-devbox/3d-cities/sources/"; e = load_terrain("gedtm30", S + "gedtm30_constanta_window.tif", S + "Copernicus_DSM_COG_10_N44_00_E028_00_DEM.tif", *o, 750., 10.); t = Terrain(750., 10., e, 0.); z0 = float(t.height(0, 0)); h = Terrain(750., 10., e, z0).h
np.savez_compressed("terrain.npz", x0=-10., y0=-750., cell=10., h=h[:85, 74:].astype(np.float32)); print(len(coast), "coast lines", len(parks), "parks", len(H), "origin elevation", z0, h.shape, float(Terrain(750., 10., e, z0).height(400, -370)))
