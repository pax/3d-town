"""Read an OSM XML crop into projected, repaired shapely features (local metres; EPSG:3844 unless town.yaml sets `crs`)."""
import logging
import re
import xml.etree.ElementTree as ET

import numpy as np
from pyproj import Transformer
import shapely
from shapely import LineString, MultiPolygon, Polygon, Point
from shapely.ops import polygonize, unary_union

from . import walls as walls_mod
from .tiles import halves

log = logging.getLogger("pipeline")

ROAD_WIDTH = {"motorway": 12, "trunk": 10, "primary": 9, "secondary": 8, "tertiary": 7, "unclassified": 6,
              "residential": 6, "living_street": 5, "service": 3.5, "pedestrian": 5, "footway": 2,
              "path": 2, "cycleway": 2.5, "steps": 2, "track": 3, "motorway_link": 6, "trunk_link": 6,
              "primary_link": 6, "secondary_link": 5, "tertiary_link": 5}
MAIN_ROADS = {"motorway", "trunk", "primary", "secondary", "tertiary", "motorway_link", "trunk_link", "primary_link",
              "secondary_link", "tertiary_link"}      # the overview draws these (brief 16: by class, not by width)
PIER_KINDS = ("pier", "breakwater", "groyne", "quay")     # man_made values drawn on the sea (brief 24)
PIER_WIDTH = {"pier": 4.0, "breakwater": 8.0, "groyne": 3.0, "quay": 2.5}     # metres, a way without a width tag (assumed)
RAIL_GAUGE_M, RAIL_LINE_W_M = 1.5, 0.3     # two rail lines at 1.5 m centre to centre, 0.3 m wide each (brief 29; the real gauge is 1.435 m, widened to show from above)
RAIL_WIDTH = {"rail": 3.0, "light_rail": 3.0, "narrow_gauge": 3.0, "tram": 1.4}    # one ballast strip per track; a tram is one thin strip (brief 24)
BRIDGE_WIDTH = {"rail": 4.5, "light_rail": 4.5, "narrow_gauge": 4.5, "tram": 4.5}   # a rail deck carries the track and a margin
SMALL_TOWER_VALUES = ("lighthouse", "tower", "chimney")      # man_made values of a free-standing tower outline (brief 24, rule 5)
WALL_TAGS = ({"barrier": {"city_wall"}, "historic": {"citywalls", "castle_wall"}})    # town walls: lines, not buildings
PLAZA_ROADS = {"pedestrian", "footway", "path", "steps", "cycleway"}
# Trails (brief 29): a path, footway, track or steps line that runs through wooded or green ground is drawn narrow, in an earth tone.
NO_STREET = {"footway", "path", "steps", "cycleway", "track"}      # brief 92: a way of these classes is no street name for the card
TRAIL_KINDS = {"path", "footway", "steps", "track"}
TRAIL_WIDTH_M = {"path": 1.2, "footway": 1.2, "steps": 1.2, "track": 2.0}     # a track keeps a wider strip: a vehicle uses it (assumed)
TRAIL_SHARE = 0.5               # a line is a trail when at least this share of its length lies inside the wooded (or green) ground
UNPAVED = {"ground", "dirt", "earth", "grass", "gravel", "fine_gravel", "compacted", "unpaved", "mud", "sand", "woodchips", "pebblestone", "grass_paver"}
WATER_LINE = {"river": 8, "stream": 2.5, "canal": 6, "drain": 2}
NO_CROWN_LEISURE = {"pitch", "track", "swimming_pool"}      # brief 46: the aerial stage draws no crown or yard green here (a node fountain: below)
FOUNTAIN_POINT_M = 2.0          # a fountain mapped as a node: a disc of this radius
GREEN = {"leisure": {"park", "garden", "playground", "recreation_ground", "common"},
         "landuse": {"grass", "forest", "meadow", "village_green", "recreation_ground", "orchard", "cemetery"},
         "natural": {"wood", "scrub", "grassland", "heath"}}


def _is_bridge(tg):
    return tg.get("bridge") not in (None, "no")


def to_local_transformer(centre_lon, centre_lat, crs="EPSG:3844"):
    """The projection from lon/lat to the metric grid `crs` of the scene (town.yaml `crs`), and the centre in that grid."""
    fwd = Transformer.from_crs(4326, crs, always_xy=True)
    e0, n0 = fwd.transform(centre_lon, centre_lat)
    return fwd, e0, n0


def parse_number(text):
    """First number in a tag value such as '12', '12,5 m', '40 ft', "40'". Return metres or None."""
    if text is None:
        return None
    m = re.match(r"\s*(-?\d+(?:[.,]\d+)?)\s*([a-zA-Z'\"]*)", str(text))
    if not m:
        return None
    value = float(m.group(1).replace(",", "."))
    unit = m.group(2).lower()
    if unit in ("ft", "feet", "'", "foot"):
        value *= 0.3048
    elif unit in ("in", '"'):
        value *= 0.0254
    elif unit not in ("", "m", "meter", "meters", "metre", "metres"):
        return None
    return value


def parse_levels(text):
    """building:levels: first integer-like value; for '3;4' take the larger."""
    if text is None:
        return None
    nums = [float(x.replace(",", ".")) for x in re.findall(r"\d+(?:[.,]\d+)?", str(text))]
    return max(nums) if nums else None


def repair(geom, min_area=1.0):
    """Return a list of valid Polygons (invalid rings repaired, tiny pieces dropped)."""
    if geom is None or geom.is_empty:
        return []
    if not geom.is_valid:
        geom = shapely.make_valid(geom)
    polys = []
    for g in getattr(geom, "geoms", [geom]):
        if g.geom_type == "Polygon":
            polys.append(g)
        elif g.geom_type == "MultiPolygon":
            polys.extend(g.geoms)
        elif g.geom_type == "GeometryCollection":
            polys.extend(p for p in g.geoms if p.geom_type == "Polygon")
    return [p for p in polys if p.area >= min_area]


def read_osm(path, centre_lon, centre_lat, crs="EPSG:3844"):
    """Parse the crop. Return a dict of raw features in local metres (the grid `crs`, origin at the centre)."""
    fwd, e0, n0 = to_local_transformer(centre_lon, centre_lat, crs)
    tree = ET.parse(path)
    root = tree.getroot()
    ids, lon, lat, node_tags = [], [], [], {}
    for n in root.iterfind("node"):
        ids.append(int(n.get("id")))
        lon.append(float(n.get("lon")))
        lat.append(float(n.get("lat")))
        tg = {t.get("k"): t.get("v") for t in n.iterfind("tag")}
        if tg:
            node_tags[ids[-1]] = tg
    e, nn = fwd.transform(np.array(lon), np.array(lat))
    xy = {i: (x - e0, y - n0) for i, x, y in zip(ids, e, nn)}
    ways = {}
    for w in root.iterfind("way"):
        ways[int(w.get("id"))] = ([int(r.get("ref")) for r in w.iterfind("nd")],
                                  {t.get("k"): t.get("v") for t in w.iterfind("tag")})
    relations, route_relations = [], []
    for r in root.iterfind("relation"):
        tg = {t.get("k"): t.get("v") for t in r.iterfind("tag")}
        if tg.get("type") in ("multipolygon", "boundary"):
            relations.append((int(r.get("id")), tg,
                              [(m.get("role"), int(m.get("ref"))) for m in r.iterfind("member") if m.get("type") == "way"]))
        elif tg.get("type") == "route":     # area scenes read them (trails.py); a member that the crop does not hold stays in the list
            route_relations.append((int(r.get("id")), tg, [(m.get("type"), int(m.get("ref")), m.get("role")) for m in r.iterfind("member")]))
    log.info("OSM crop: %d nodes, %d ways, %d multipolygon relations", len(ids), len(ways), len(relations))

    def line(refs):
        pts = [xy[r] for r in refs if r in xy]
        return LineString(pts) if len(pts) >= 2 else None

    def ring_poly(refs):
        pts = [xy[r] for r in refs if r in xy]
        return Polygon(pts) if len(pts) >= 4 and refs[0] == refs[-1] else None

    polys = []     # (osm id, tags, Polygon, source)
    relation_member_ways = set()
    for rid, tg, members in relations:
        for role, wid in members:
            relation_member_ways.add(wid)
        outers = [line(ways[w][0]) for role, w in members if role in ("outer", "") and w in ways]
        inners = [line(ways[w][0]) for role, w in members if role == "inner" and w in ways]
        outers, inners = [g for g in outers if g], [g for g in inners if g]
        if not outers:
            continue
        outer = unary_union(list(polygonize(unary_union(outers))))
        if outer.is_empty:
            continue
        inner = unary_union(list(polygonize(unary_union(inners)))) if inners else None
        geom = outer.difference(inner) if inner is not None and not inner.is_empty else outer
        polys.append((f"relation/{rid}", tg, geom, "relation"))
    # closed ways. A way that belongs to a building relation as outer is not a building by itself
    # when the relation carries the building tag.
    building_relations = {w for rid, tg, members in relations if tg.get("building") for _, w in members}
    for wid, (refs, tg) in ways.items():
        if wid in building_relations:
            continue
        p = ring_poly(refs)
        if p is not None:
            polys.append((f"way/{wid}", tg, p, "way"))
    return {"polys": polys, "ways": ways, "xy": xy, "node_tags": node_tags, "line": line,
            "relation_member_ways": relation_member_ways, "origin": (e0, n0), "route_relations": route_relations}


def is_road(tg):
    """A highway way that the scene draws on the ground or on a deck: no area, no tunnel, not below the ground."""
    return tg.get("highway") in ROAD_WIDTH and tg.get("area") != "yes" and tg.get("tunnel") not in ("yes", "building_passage", "culvert") \
        and (tg.get("layer") or "0").lstrip("-").isdigit() and int(tg.get("layer") or 0) >= 0


def is_named_street(tg):
    """A road with a name that is a street for the card and for the map (briefs 92 and 143): not a path or steps."""
    return bool(tg.get("name")) and is_road(tg) and tg["highway"] not in NO_STREET


def correct_tags(raw, changes):
    """`osm_tags` of town.yaml (brief 159): {osm id: {key: value}} replaces tags of a closed way or a relation before the features are sorted; None removes a key.
    For a fact that OSM lacks or has wrong. An id that is not in the crop stops the build."""
    for oid, new in (changes or {}).items():
        hit = [tg for o, tg, _g, _s in raw["polys"] if o == oid]
        if not hit:
            raise ValueError(f"town.yaml osm_tags: {oid} is no area in the OSM crop")
        for tg in hit:
            tg.update(new)
            for k in [k for k, v in new.items() if v is None]:
                del tg[k]


def split_features(raw, half, forest=False, wall_polygons=False, pistes=False, wall_thin_m=walls_mod.THIN_MAX_M):
    """Classify the parsed OSM data. Return buildings, parts and surfaces in local metres. With `forest`, wooded
    ground (natural=wood, landuse=forest) goes to its own list `forest` and not to `green`. With `wall_polygons`, a thin closed
    polygon with `barrier=city_wall` and a building tag (mean width 2 A / P of 4 m or less) becomes a wall; the caller sets it
    only for a town that draws walls (tiled, with `walls:`). Without it, and for a wider polygon, the polygon stays a building.
    With `pistes` (an area scene), a path, footway, steps or track line that carries `piste:type` draws no earth strip: the piste band is its ground (trails.md section 6)."""
    out = {"buildings": [], "parts": [], "plaza": [], "road": [], "main_road": [], "water": [], "green": [], "forest": [], "trees": [],
           "walls": [], "named_roads": [], "points": {}, "lines": {}, "piers": [], "rails": [], "rail_lines": [], "trams": [], "rail_land": [],
           "bridges": [], "under": [], "road_ways": [], "towers": [], "trail_forest": [], "trail_green": [], "no_crown": [], "monuments": [], "barrier_walls": {}}
    cands = []      # path, footway, track and steps lines on the ground: sorted into trails or plain ways after the loop (brief 29)
    hx, hy = halves(half)
    for oid, tg, geom, src in raw["polys"]:
        b = tg.get("building")
        if tg.get("leisure") in NO_CROWN_LEISURE or tg.get("amenity") == "fountain":     # brief 46: no aerial crown or yard green on it
            out["no_crown"].append(geom)
        if _monument(tg):
            out["monuments"].append(geom)
        if tg.get("building:part") and tg["building:part"] != "no":
            out["parts"].append((oid, tg, geom))
        elif b and tg.get("barrier") == "city_wall" and geom.geom_type == "Polygon" and wall_polygons and walls_mod.is_thin(geom, wall_thin_m):
            # a wall drawn as a thin closed polygon with building=yes (Sighisoara way/264049593, 63 m long on a 28 m slope):
            # a building floor cannot follow the slope (burial 23 m), so it is a wall along its outline (brief 20)
            out["walls"].append((oid, tg, walls_mod.centreline(LineString(geom.exterior.coords), wall_thin_m)))
        elif b and 0 < (parse_number(tg.get("height")) or 0) < 1 and not tg.get("building:levels"):
            log.info("%s: height=%s, a curb or a basin, not a building", oid, tg["height"])      # 1 and 2 stay: they often mean floors
        elif b and b not in ("no", "roof", "disused"):
            out["buildings"].append((oid, tg, geom))
        elif (tg.get("man_made") in SMALL_TOWER_VALUES or tg.get("tower:type")) and geom.geom_type in ("Polygon", "MultiPolygon") \
                and not tg.get("barrier") and tg.get("tunnel") is None:
            out["towers"].append((oid, tg, geom))       # a lighthouse, tower or chimney drawn as an outline without a building tag
        elif tg.get("place") == "square" or tg.get("area:highway") or (
                tg.get("highway") in PLAZA_ROADS | {"pedestrian"} and tg.get("area") == "yes"):
            kind = tg.get("area:highway")
            street = kind is not None and kind not in PLAZA_ROADS | {"pedestrian"}
            out["road" if street else "plaza"].append(geom)
        elif tg.get("landuse") == "railway":
            out["rail_land"].append(geom)
        elif tg.get("man_made") in PIER_KINDS and geom.geom_type in ("Polygon", "MultiPolygon"):
            out["piers"].append((tg["man_made"], geom))
        elif tg.get("natural") == "water" or tg.get("waterway") == "riverbank" or tg.get("landuse") == "reservoir":
            out["water"].append(geom)
        elif forest and (tg.get("natural") == "wood" or tg.get("landuse") == "forest"):
            out["forest"].append(geom)
        elif any(tg.get(k) in v for k, v in GREEN.items()):
            out["green"].append(geom)
    # linear features
    line = raw["line"]
    for wid, (refs, tg) in raw["ways"].items():
        hw = tg.get("highway")
        if tg.get("man_made") in PIER_KINDS and refs[0] != refs[-1]:       # an open way: a strip along it (a ring is a polygon, above)
            ln = line(refs)
            if ln is not None:
                width = parse_number(tg.get("width")) or PIER_WIDTH[tg["man_made"]]
                out["piers"].append((tg["man_made"], ln.buffer(width / 2, cap_style="flat", join_style="round")))
        if tg.get("barrier") == "wall":     # brief 75: open lines and closed rings, for the low wall of a landmark; nothing else reads them
            ln = line(refs)
            if ln is not None:
                out["barrier_walls"][f"way/{wid}"] = ln
        if hw == "steps":       # a landmark can stand on a line (brief 18: the covered stairs of Sighisoara)
            ln = line(refs)
            if ln is not None:
                out["lines"][f"way/{wid}"] = ln
        if is_road(tg):
            ln = line(refs)
            if ln is None:
                continue
            width = parse_number(tg.get("width")) or (
                ROAD_WIDTH[hw] if not tg.get("lanes") or hw in PLAZA_ROADS else max(ROAD_WIDTH[hw], 3.0 * (parse_levels(tg["lanes"]) or 2)))
            if _is_bridge(tg):      # a deck (bridges.py), not a surface on the ground
                out["bridges"].append({"id": f"way/{wid}", "line": ln, "width": width, "kind": "road", "main": hw in MAIN_ROADS,
                                       "layer": int(tg.get("layer") or 1)})
                # the ground surface under a deck is cut out in build.py, after the merge: the surfaces elsewhere stay as they were
            else:
                out["under"].append(("road", ln, width, int(tg.get("layer") or 0)))
            if is_named_street(tg):      # brief 92: a named street for the card ("lângă ..."), not a path or steps
                out["named_roads"].append((tg["name"], ln))
            area = ln.buffer(width / 2, cap_style="flat", join_style="round")
            if hw in TRAIL_KINDS and not _is_bridge(tg):
                if not (pistes and tg.get("piste:type")):
                    cands.append((ln, hw, tg.get("surface"), area))
            else:
                (out["plaza"] if hw in PLAZA_ROADS else out["road"]).append(area)
                if hw not in PLAZA_ROADS:      # brief 107: the class and tags of a carriageway, for the detailed road look (the merged geometry stays as it was)
                    out["road_ways"].append({"id": f"way/{wid}", "line": ln, "hw": hw, "width": width, "lanes": parse_levels(tg["lanes"]) if tg.get("lanes") else None,
                                             "oneway": tg.get("oneway"), "surface": tg.get("surface"), "sidewalk": tg.get("sidewalk"),
                                             "sidewalk_both": tg.get("sidewalk:both"), "lane_markings": tg.get("lane_markings")})
            if hw in MAIN_ROADS:
                out["main_road"].append(area)
        elif tg.get("railway") in RAIL_WIDTH and tg.get("tunnel") not in ("yes", "culvert", "building_passage") \
                and (tg.get("layer") or "0").lstrip("-").isdigit() and int(tg.get("layer") or 0) >= 0:
            ln = line(refs)
            if ln is None:
                continue
            rk = tg["railway"]
            if _is_bridge(tg):
                out["bridges"].append({"id": f"way/{wid}", "line": ln, "width": BRIDGE_WIDTH[rk], "kind": "tram" if rk == "tram" else "rail",
                                       "main": rk != "tram", "layer": int(tg.get("layer") or 1)})
                continue
            out["under"].append(("rail", ln, RAIL_WIDTH[rk], int(tg.get("layer") or 0)))
            out["trams" if rk == "tram" else "rails"].append(ln.buffer(RAIL_WIDTH[rk] / 2, cap_style="flat", join_style="round"))
            if rk != "tram":        # two thin rail lines on the ballast strip (brief 29): the band between two buffers of the centreline
                out["rail_lines"].append(rail_lines(ln))
        elif not tg.get("building") and not tg.get("building:part") and any(tg.get(k) in v for k, v in WALL_TAGS.items()):
            ln = line(refs)
            if ln is not None:
                out["walls"].append((f"way/{wid}", tg, walls_mod.centreline(ln)))
        elif tg.get("waterway") in WATER_LINE and tg.get("tunnel") not in ("yes", "culvert"):
            ln = line(refs)
            if ln is not None:
                out["water"].append(ln.buffer(WATER_LINE[tg["waterway"]] / 2, cap_style="flat"))
    sort_trails(out, cands)
    out["points"] = {f"node/{nid}": (raw["xy"][nid], tg) for nid, tg in raw["node_tags"].items() if nid in raw["xy"]}
    for nid, tg in raw["node_tags"].items():
        if tg.get("amenity") == "fountain" and nid in raw["xy"]:
            out["no_crown"].append(Point(*raw["xy"][nid]).buffer(FOUNTAIN_POINT_M))
        if _monument(tg) and nid in raw["xy"]:
            out["monuments"].append(Point(*raw["xy"][nid]))
        if tg.get("natural") == "tree":
            x, y = raw["xy"][nid]
            if abs(x) <= hx and abs(y) <= hy:
                out["trees"].append((x, y))
    return out


def _monument(tg):
    """Brief 154: a monument, memorial, statue or obelisk: no crown of the photo on a plaza near it."""
    return tg.get("historic") in ("monument", "memorial") or tg.get("tourism") == "artwork" or tg.get("man_made") == "obelisk"


def rail_lines(ln):
    """The two rail lines of a track along `ln`: a band RAIL_LINE_W_M wide at RAIL_GAUGE_M / 2 on each side of the centreline."""
    r = RAIL_GAUGE_M / 2
    return ln.buffer(r + RAIL_LINE_W_M / 2, cap_style="flat", join_style="round").difference(ln.buffer(r - RAIL_LINE_W_M / 2, cap_style="flat", join_style="round"))


def sort_trails(out, cands):
    """Brief 29, rule T. A line of `cands` (line, highway, surface, plain strip) is a forest trail when at least TRAIL_SHARE of its
    length lies in `out["forest"]`, whatever its surface. It is a green trail when that share lies in `out["green"]` and the way is
    not paved: a surface of `UNPAVED`, or no surface tag on a path, steps or track (a footway without a surface tag stays plain: it is paved by default in a park). A paved
    footway in a park, and every way outside wooded or green ground, keep the plain strip (plaza or road list). The trail strip
    is TRAIL_WIDTH_M wide and goes to `trail_forest` or `trail_green`; the tone is set in the scene (`scene.PALETTE`)."""
    forest = shapely.unary_union(out["forest"]) if out["forest"] else None
    green = shapely.unary_union(out["green"]) if out["green"] else None
    for g in (forest, green):
        if g is not None:
            shapely.prepare(g)

    def share(g, ln):
        return 0.0 if g is None or ln.length <= 0 else g.intersection(ln).length / ln.length
    for ln, hw, surface, area in cands:
        width = TRAIL_WIDTH_M[hw]
        strip = ln.buffer(width / 2, cap_style="flat", join_style="round")
        if share(forest, ln) >= TRAIL_SHARE:
            out["trail_forest"].append(strip)
        elif share(green, ln) >= TRAIL_SHARE and (surface in UNPAVED or (surface is None and hw != "footway")):
            out["trail_green"].append(strip)
        else:
            (out["plaza"] if hw in PLAZA_ROADS else out["road"]).append(area)


def sea_polygon(raw, region, offset_m=0.5):
    """Sea inside `region` (a shapely box, local metres) from the `natural=coastline` ways of the crop (brief 24, rule 1).
    OSM keeps land on the left of a coastline way, so the sea lies on its right. The coastline pieces and the box edge cut the
    box into faces; a face is sea when more coastline length has it on the right than on the left (a probe point `offset_m`
    to each side of every segment). A face with no coastline segment on its border is land. Return a (Multi)Polygon, or
    None when the crop holds no coastline way that reaches the box."""
    lines = [ln for refs, tg in raw["ways"].values() if tg.get("natural") == "coastline" for ln in [raw["line"](refs)] if ln is not None]
    if not lines:
        return None
    big = region.buffer(100)
    pieces = [p for ln in lines for p in shapely.get_parts(ln.intersection(big)) if p.geom_type == "LineString" and p.length > 0]
    if not pieces:
        return None
    faces = [f for f in polygonize(unary_union([region.boundary, *pieces])) if region.contains(f.representative_point())]
    if not faces:
        return None
    tree = shapely.STRtree(faces)
    sea, land = np.zeros(len(faces)), np.zeros(len(faces))
    for p in pieces:
        c = np.array(p.coords)
        for a, b in zip(c[:-1], c[1:]):
            d = b - a
            n = np.hypot(*d)
            if n < 1e-6:
                continue
            m = (a + b) / 2
            if not region.contains(shapely.Point(m)):
                continue
            right = np.array([d[1], -d[0]]) / n
            for sign, acc in ((1, sea), (-1, land)):
                q = shapely.Point(m + sign * offset_m * right)
                for j in tree.query(q, predicate="intersects"):
                    acc[j] += n
    keep = [f for f, s, l in zip(faces, sea, land) if s > l]
    if not keep:
        return None
    return unary_union(keep).intersection(region)
