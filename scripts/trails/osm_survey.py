"""T01 part A: survey of the OSM content of a square window (trails, bike trails, pistes, lifts, mountain features).
Usage: python -I osm_survey.py CROP.osm LON LAT HALF_M OUT.json
CROP.osm comes from: osmium extract --bbox=... --strategy=smart -S types=multipolygon,route,site -f osm   (route relations complete).
Standard library plus shapely and pyproj (both in the pipeline environment). Window: a square in EPSG:3844, axis-aligned, centred on LON LAT.
"""
import collections, json, sys, math
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import osmload
import numpy as np
import shapely
from shapely import LineString, Polygon, box
from shapely.ops import polygonize, unary_union
from pyproj import Transformer

crop, lon0, lat0, half, out = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]), float(sys.argv[4]), sys.argv[5]
fwd = Transformer.from_crs(4326, 3844, always_xy=True)
e0, n0 = fwd.transform(lon0, lat0)
nodes, nt, ways, rels = osmload.load(crop)
xy = {}
ids = list(nodes)
arr = np.array([nodes[i] for i in ids])
E, N = fwd.transform(arr[:, 0], arr[:, 1])
for i, x, y in zip(ids, E, N):
    xy[i] = (x - e0, y - n0)
W = box(-half, -half, half, half)
shapely.prepare(W)


def line(wid):
    pts = [xy[n] for n in ways[wid][0] if n in xy]
    return LineString(pts) if len(pts) >= 2 else None


L = {w: line(w) for w in ways}
L = {w: g for w, g in L.items() if g is not None}


def km(g):
    return g.length / 1000.0


def inside_km(g):
    return km(g.intersection(W)) if g is not None else 0.0


def pct(a, b):
    return round(100.0 * a / b, 1) if b else None


R = {}
# ---------- 1. route relations
ROUTES = ("hiking", "foot", "mtb", "bicycle", "piste", "ski")
rt = {}
for rid, (tg, mem) in rels.items():
    if tg.get("type") != "route" or tg.get("route") not in ROUTES:
        continue
    wl = [m[1] for m in mem if m[0] == "way" and m[1] in L]
    sub = [m for m in mem if m[0] == "relation"]
    geom = unary_union([L[w] for w in wl]) if wl else None
    if geom is None:
        continue
    inw = geom.intersects(W)
    rt[rid] = dict(tags=tg, ways=wl, geom=geom, inside=inw, subrels=len(sub))
route_out = {}
for kind in ROUTES:
    rs = {r: v for r, v in rt.items() if v["tags"]["route"] == kind and v["inside"]}
    rows = []
    for r, v in sorted(rs.items(), key=lambda kv: -inside_km(kv[1]["geom"])):
        tg = v["tags"]
        rows.append(dict(id=r, name=tg.get("name"), ref=tg.get("ref"), osmc=tg.get("osmc:symbol"), network=tg.get("network"),
                         colour=tg.get("colour"), piste_type=tg.get("piste:type"), diff=tg.get("piste:difficulty"),
                         inside_km=round(inside_km(v["geom"]), 2), full_km=round(km(v["geom"]), 2), n_ways=len(v["ways"]), subrels=v["subrels"],
                         bbox=[round(x, 0) for x in v["geom"].bounds]))
    n = len(rows)
    route_out[kind] = dict(count=n, with_name=sum(bool(x["name"]) for x in rows), with_ref=sum(bool(x["ref"]) for x in rows),
                           with_osmc=sum(bool(x["osmc"]) for x in rows), with_network=sum(bool(x["network"]) for x in rows),
                           inside_km=round(sum(x["inside_km"] for x in rows), 1), full_km=round(sum(x["full_km"] for x in rows), 1), rows=rows)
R["routes"] = route_out
# union lengths: a way is in several relations; count unique way length
route_ways = {k: set() for k in ROUTES}
for r, v in rt.items():
    if v["inside"]:
        route_ways[v["tags"]["route"]].update(v["ways"])
R["route_unique_way_km_inside"] = {k: round(sum(inside_km(L[w]) for w in s), 1) for k, s in route_ways.items()}
any_foot_bike = set().union(*(route_ways[k] for k in ("hiking", "foot", "mtb", "bicycle")))
any_route = any_foot_bike | route_ways["piste"] | route_ways["ski"]
# ---------- 2. ways
PATHS = ("path", "footway", "track", "steps", "cycleway")
ATTR = ("sac_scale", "mtb:scale", "mtb:scale:uphill", "trail_visibility", "surface", "bicycle", "foot", "tracktype", "smoothness", "width", "name", "ref")
paths = {k: [] for k in PATHS}
for w, g in L.items():
    hw = ways[w][1].get("highway")
    if hw in paths and g.intersects(W):
        paths[hw].append(w)
way_out = {}
for k, ws in paths.items():
    tot = sum(inside_km(L[w]) for w in ws)
    row = dict(count=len(ws), km=round(tot, 1))
    for a in ATTR:
        row["with_" + a] = pct(sum(inside_km(L[w]) for w in ws if a in ways[w][1]), tot)
    row["km_not_in_foot_bike_route"] = round(sum(inside_km(L[w]) for w in ws if w not in any_foot_bike), 1)
    row["km_not_in_any_route"] = round(sum(inside_km(L[w]) for w in ws if w not in any_route), 1)
    way_out[k] = row
R["ways"] = way_out
allp = [w for ws in paths.values() for w in ws]
R["paths_total_km"] = round(sum(inside_km(L[w]) for w in allp), 1)
R["paths_not_in_foot_bike_route_km"] = round(sum(inside_km(L[w]) for w in allp if w not in any_foot_bike), 1)
R["paths_not_in_any_route_km"] = round(sum(inside_km(L[w]) for w in allp if w not in any_route), 1)
for a in ("sac_scale", "mtb:scale", "surface", "trail_visibility", "bicycle"):
    c = collections.Counter()
    for w in allp:
        v = ways[w][1].get(a)
        if v:
            c[v] += inside_km(L[w])
    R["val_" + a] = {k: round(v, 1) for k, v in c.most_common(12)}
# other roads for context
c = collections.Counter()
for w, g in L.items():
    hw = ways[w][1].get("highway")
    if hw and hw not in PATHS and g.intersects(W):
        c[hw] += inside_km(g)
R["other_highway_km"] = {k: round(v, 1) for k, v in c.most_common()}

# ---------- polygons helper (closed ways and multipolygon relations)
def polys_for(pred):
    out = []
    used = set()
    for rid, (tg, mem) in rels.items():
        if tg.get("type") == "multipolygon" and pred(tg):
            outers = [L[m[1]] for m in mem if m[0] == "way" and m[2] in ("outer", "") and m[1] in L]
            inners = [L[m[1]] for m in mem if m[0] == "way" and m[2] == "inner" and m[1] in L]
            for m in mem:
                if m[0] == "way":
                    used.add(m[1])
            if not outers:
                continue
            o = unary_union(list(polygonize(unary_union(outers))))
            if inners:
                o = o.difference(unary_union(list(polygonize(unary_union(inners)))))
            if not o.is_empty:
                out.append((f"r{rid}", tg, o))
    for w, (refs, tg) in ways.items():
        if pred(tg) and w in L and refs[0] == refs[-1] and len(refs) >= 4 and w not in used:
            out.append((f"w{w}", tg, Polygon(L[w].coords)))
    return [(i, t, shapely.make_valid(g)) for i, t, g in out]

def is_forest(tg):
    return tg.get("natural") == "wood" or tg.get("landuse") == "forest"
forest = [(i, t, g) for i, t, g in polys_for(is_forest)]
forest_u = unary_union([g for _, _, g in forest]).intersection(W)
R["forest_share_of_window_pct"] = pct(forest_u.area, W.area)
R["forest_polygons_touching_window"] = sum(g.intersects(W) for _, _, g in forest)
# other land cover
for key, pred in (("scrub", lambda t: t.get("natural") == "scrub"), ("grassland_meadow", lambda t: t.get("natural") in ("grassland", "heath") or t.get("landuse") in ("meadow", "grass")),
                  ("bare_rock_scree", lambda t: t.get("natural") in ("bare_rock", "scree")), ("water_area", lambda t: t.get("natural") == "water")):
    u = unary_union([g for _, _, g in polys_for(pred)]).intersection(W)
    R[key + "_share_pct"] = pct(u.area, W.area)

# ---------- 3. pistes
pl = []   # (id, kind, tags, geom)
for w, (refs, tg) in ways.items():
    if "piste:type" in tg and w in L:
        closed = refs[0] == refs[-1] and len(refs) >= 4
        area = closed and (tg.get("area") == "yes" or tg.get("piste:type") and tg.get("area") != "no" and False)
        pl.append((w, "area" if area else "line", tg, Polygon(L[w].coords) if area else L[w]))
for rid, (tg, mem) in rels.items():
    if tg.get("type") == "multipolygon" and "piste:type" in tg:
        for i, t, g in polys_for(lambda x, tg=tg: x is tg):
            pl.append((i, "area", tg, g))
pl = [p for p in pl if p[3].intersects(W)]
pc = collections.Counter(); diff = collections.Counter(); shape = collections.Counter(); names = set()
pk = collections.defaultdict(float)
for i, kind, tg, g in pl:
    pt = tg.get("piste:type")
    pc[pt] += 1; diff[(pt, tg.get("piste:difficulty"))] += 1; shape[(pt, kind)] += 1
    if kind == "line":
        pk[pt] += inside_km(g)
    if tg.get("piste:name") or tg.get("name"):
        names.add((pt, tg.get("piste:name") or tg.get("name"), tg.get("piste:ref") or tg.get("ref"), tg.get("piste:difficulty")))
R["pistes"] = dict(by_type=dict(pc), by_type_difficulty={f"{a}|{b}": v for (a, b), v in diff.items()}, by_type_shape={f"{a}|{b}": v for (a, b), v in shape.items()},
                   line_km_by_type={k: round(v, 1) for k, v in pk.items()}, named=sorted(map(str, names)),
                   with_piste_name=sum(1 for _, _, t, _ in pl if t.get("piste:name")), with_name=sum(1 for _, _, t, _ in pl if t.get("name")),
                   with_ref=sum(1 for _, _, t, _ in pl if t.get("piste:ref") or t.get("ref")), total=len(pl),
                   grooming=dict(collections.Counter(t.get("piste:grooming") for _, _, t, _ in pl)),
                   lit=dict(collections.Counter(t.get("lit") for _, _, t, _ in pl)))
# areas: widths
widths = []
for i, kind, tg, g in pl:
    if kind == "area" and g.geom_type in ("Polygon", "MultiPolygon"):
        widths.append((i, tg.get("piste:type"), g.area, 2 * g.area / g.length if g.length else 0))
R["pistes"]["area_count"] = len(widths)
if widths:
    w2 = [x[3] for x in widths]
    R["pistes"]["area_width_m_2A_over_P"] = dict(min=round(min(w2), 1), median=round(float(np.median(w2)), 1), max=round(max(w2), 1))
    R["pistes"]["area_total_ha"] = round(sum(x[2] for x in widths) / 1e4, 1)
# are pistes inside forest polygons?
dl = [(i, g) for i, kind, tg, g in pl if kind == "line" and tg.get("piste:type") == "downhill"]
tot = sum(inside_km(g) for _, g in dl)
infor = sum(km(g.intersection(W).intersection(forest_u)) for _, g in dl)
R["pistes"]["downhill_line_km"] = round(tot, 1)
R["pistes"]["downhill_line_km_inside_forest_polygons"] = round(infor, 1)
R["pistes"]["downhill_line_share_in_forest_pct"] = pct(infor, tot)
dla = [g for i, kind, tg, g in pl if kind == "area" and tg.get("piste:type") == "downhill"]
if dla:
    ua = unary_union(dla).intersection(W)
    R["pistes"]["downhill_area_share_in_forest_pct"] = pct(ua.intersection(forest_u).area, ua.area)
# a 25 m-wide band round each downhill line (assumed slope width): share in forest
if dl:
    band = unary_union([g.buffer(12.5) for _, g in dl]).intersection(W)
    R["pistes"]["downhill_band25_area_ha"] = round(band.area / 1e4, 1)
    R["pistes"]["downhill_band25_share_in_forest_pct"] = pct(band.intersection(forest_u).area, band.area)
# route relations of pistes vs way tags
R["pistes"]["piste_route_relations"] = [dict(r["rows"][i]) for r in [route_out["piste"]] for i in range(len(r["rows"]))]

# ---------- 4. aerialways
aw = collections.defaultdict(list)
for w, (refs, tg) in ways.items():
    a = tg.get("aerialway")
    if a and a not in ("station", "pylon") and w in L and L[w].intersects(W):
        aw[a].append((w, tg.get("name") or tg.get("ref"), round(inside_km(L[w]), 2), round(km(L[w]), 2), tg.get("aerialway:capacity"), tg.get("aerialway:occupancy"),
                      tg.get("aerialway:bubble"), tg.get("aerialway:heating"), tg.get("ele"), tg.get("opening_hours"), len(refs)))
R["aerialways"] = {k: dict(count=len(v), inside_km=round(sum(x[2] for x in v), 2), items=v) for k, v in aw.items()}
st_ways = [w for w, (r, tg) in ways.items() if tg.get("aerialway") == "station" and w in L and L[w].intersects(W)]
st_nodes = [n for n, tg in nt.items() if tg.get("aerialway") == "station" and n in xy and W.contains(shapely.Point(xy[n]))]
pyl = [n for n, tg in nt.items() if tg.get("aerialway") == "pylon" and n in xy and W.contains(shapely.Point(xy[n]))]
R["aerialway_stations_ways"] = len(st_ways); R["aerialway_stations_nodes"] = len(st_nodes); R["aerialway_pylon_nodes"] = len(pyl)
R["aerialway_pylon_nodes_with_ele"] = sum("ele" in nt[n] for n in pyl)
# pylon as a node of the lift line itself
pyl_in_lines = sum(1 for k, v in aw.items() for w, *_ in v for n in ways[w][0] if n in nt and nt[n].get("aerialway") == "pylon")
R["aerialway_pylon_nodes_on_lift_lines"] = pyl_in_lines
R["aerialway_all_nodes_on_lift_lines"] = sum(len(ways[w][0]) for v in aw.values() for w, *_ in v)
# ---------- 5. other content
def pt_in(n):
    return n in xy and W.contains(shapely.Point(xy[n]))
nodecount = collections.Counter(); named = collections.defaultdict(list)
for n, tg in nt.items():
    if not pt_in(n):
        continue
    for key in (("natural", "peak"), ("natural", "saddle"), ("tourism", "alpine_hut"), ("tourism", "wilderness_hut"), ("amenity", "shelter"), ("natural", "spring"),
                ("amenity", "drinking_water"), ("tourism", "viewpoint"), ("information", "guidepost"), ("tourism", "information"), ("natural", "cave_entrance"),
                ("natural", "rock"), ("natural", "stone"), ("amenity", "parking"), ("tourism", "picnic_site"), ("leisure", "picnic_table"), ("amenity", "bicycle_rental"),
                ("tourism", "hotel"), ("tourism", "chalet"), ("amenity", "restaurant"), ("man_made", "cross"), ("historic", "memorial"), ("mountain_pass", "yes")):
        if tg.get(key[0]) == key[1]:
            nodecount["%s=%s" % key] += 1
            if tg.get("name") and key in (("natural", "peak"), ("natural", "saddle"), ("tourism", "alpine_hut"), ("tourism", "wilderness_hut"), ("amenity", "shelter"), ("tourism", "viewpoint"), ("natural", "spring")):
                named["%s=%s" % key].append((tg["name"], tg.get("ele")))
for w, (refs, tg) in ways.items():
    if w in L and L[w].intersects(W):
        for key in (("tourism", "alpine_hut"), ("tourism", "wilderness_hut"), ("amenity", "shelter"), ("amenity", "parking"), ("tourism", "viewpoint")):
            if tg.get(key[0]) == key[1]:
                nodecount["way:%s=%s" % key] += 1
                if tg.get("name"):
                    named["%s=%s" % key].append((tg["name"], tg.get("ele")))
R["nodes_in_window"] = dict(nodecount); R["named_nodes"] = {k: v[:40] for k, v in named.items()}
lin = collections.defaultdict(float); lcount = collections.Counter()
for w, (refs, tg) in ways.items():
    if w in L and L[w].intersects(W):
        for key, label in ((("natural", "cliff"), "cliff"), (("waterway", "stream"), "stream"), (("waterway", "river"), "river"), (("waterway", "ditch"), "ditch"),
                           (("natural", "ridge"), "ridge"), (("barrier", "fence"), "fence"), (("man_made", "cable"), "cable")):
            if tg.get(key[0]) == key[1]:
                lin[label] += inside_km(L[w]); lcount[label] += 1
R["lines_in_window_km"] = {k: dict(km=round(v, 1), n=lcount[k]) for k, v in lin.items()}
R["cliff_with_ele_or_height"] = None
# ---------- 6. buildings
bl = polys_for(lambda t: "building" in t and t.get("building") != "no")
bl = [b for b in bl if b[2].intersects(W)]
R["buildings"] = dict(count=len(bl), with_height=sum("height" in t for _, t, _ in bl), with_levels=sum("building:levels" in t for _, t, _ in bl),
                      with_name=sum("name" in t for _, t, _ in bl), kinds=dict(collections.Counter(t.get("building") for _, t, _ in bl).most_common(8)),
                      footprint_ha=round(sum(g.intersection(W).area for _, _, g in bl) / 1e4, 1))
# buildings by 1 km cell inside window? (a density map for the report)
cells = collections.Counter()
for _, _, g in bl:
    c = g.centroid
    cells[(int((c.x + half) // 1000), int((c.y + half) // 1000))] += 1
R["buildings_per_1km_cell_row_north_to_south"] = [[cells.get((i, j), 0) for i in range(int(2 * half // 1000))] for j in reversed(range(int(2 * half // 1000)))]
# ---------- extents: where do the things stop
def ext(geoms):
    g = unary_union(geoms)
    return [round(x) for x in g.bounds]
R["extent_local_m"] = dict(
    pistes_lifts=ext([p[3] for p in pl] + [L[w] for v in aw.values() for w, *_ in v]),
    hiking_routes_touching_window=ext([v["geom"] for v in rt.values() if v["inside"] and v["tags"]["route"] == "hiking"]),
    mtb_bicycle_routes_touching_window=ext([v["geom"] for v in rt.values() if v["inside"] and v["tags"]["route"] in ("mtb", "bicycle")] or [Polygon([(0, 0), (1, 0), (1, 1)])]))
R["window"] = dict(centre_lonlat=[lon0, lat0], half_m=half, crs="EPSG:3844", e0=e0, n0=n0)
R["osm_nodes_loaded"] = len(nodes)
json.dump(R, open(out, "w"), ensure_ascii=False, indent=1, default=str)
print("done", out)
