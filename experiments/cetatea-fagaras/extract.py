"""Pin the map inputs: extract.py <OSM crop of the town (.osm)> <buildings.json of the town release> -> around.json.
Metres from O of build.py. Map: OpenStreetMap, ODbL. House heights: the town release (OSM and EUBUCCO v0.2, ODbL)."""
import json, os, sys, numpy as np, xml.etree.ElementTree as ET
from pyproj import Transformer
HERE = os.path.dirname(os.path.abspath(__file__)); O = np.array([498092., 482829.])
T = Transformer.from_crs(4326, 3844, always_xy=True); root = ET.parse(sys.argv[1]).getroot()
N = {n.get("id"): (float(n.get("lon")), float(n.get("lat"))) for n in root.findall("node")}
W = {w.get("id"): ([x.get("ref") for x in w.findall("nd")], {t.get("k"): t.get("v") for t in w.findall("tag")}) for w in root.findall("way")}


def xy(k): p = np.array([N[i] for i in W[k][0] if i in N]); return np.round(np.stack(T.transform(p[:, 0], p[:, 1]), 1) - O, 1)


rel = {b["osm"]: b for b in json.load(open(sys.argv[2]))["buildings"].values()}
FORT = {"74301876", "356294593", "270578616", "270578617", "270578618", "270578619", "270578620", "270578621", "270579469"}
roads, bld = [], []
for k, (nodes, tags) in W.items():
    if not nodes or nodes[0] not in N: continue
    p = xy(k)
    if not len(p) or np.hypot(*p.mean(0)) > 420: continue
    h = tags.get("highway")
    if h and np.abs(p.mean(0)).max() > 105 and h not in ("steps",):
        roads.append([3.4 if h in ("primary", "secondary", "tertiary", "residential", "living_street", "unclassified") else 1.4, p.tolist()])
    b = rel.get("way/" + k)
    if "building" in tags and k not in FORT and b and len(p) > 3:
        bld.append([p[:-1].tolist(), b.get("eave_m") or 4.0, b.get("height_m") or 7.0])
json.dump(dict(water=xy("363943176").tolist(), island=xy("1135727778").tolist(), walls=xy("74301876").tolist(),
               bridges=[xy("1135727776").tolist(), np.r_[xy("1135727779"), xy("1135727780")].tolist()], roads=roads, buildings=bld), open(os.path.join(HERE, "around.json"), "w"), separators=(",", ":"))
print(len(roads), "roads", len(bld), "buildings")
