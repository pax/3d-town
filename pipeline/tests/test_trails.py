"""Area scenes (brief T03): routes, lines, chains, piste bands, lift cables, places, determinism. Synthetic data; no build."""
import gzip
import json

import numpy as np
import pytest
from shapely import LineString, Point, Polygon, box

from pipeline import trails
from pipeline.export import write_tiled_release
from pipeline.features import read_osm, split_features
from pipeline.fixture import area_raw, build_area_fixture, build_tiled_fixture
from pipeline.terrain import Terrain


def slope_terrain(grade=0.1, half=400.0, cell=10.0, dip=None):
    """Height rises to the north by `grade` metres per metre. `dip(x, y)` adds a function of position."""
    n = int(2 * half / cell)
    ax = -half + cell * np.arange(n + 1)
    X, Y = np.meshgrid(ax, ax)
    elev = 1000 + grade * Y + (dip(X, Y) if dip else 0.0)
    return Terrain(half, cell, elev, 1000.0)


def raw_of(points, ways, routes=(), node_tags=None, polys=()):
    return {"xy": points, "ways": ways, "node_tags": node_tags or {}, "polys": list(polys),
            "route_relations": [(rid, tg, [("way", w, "") for w in mem]) for rid, tg, mem in routes]}


def hiking(name="r"):
    return {"type": "route", "route": "hiking", "name": name, "osmc:symbol": "red:white:red_cross"}


# ---- osmc:symbol ---------------------------------------------------------------------------------

@pytest.mark.parametrize("symbol, colour, shape", [
    ("red:white:red_cross", "red", "cross"),
    ("blue:white:blue_bar", "blue", "stripe"),
    ("blue:white:blue_stripe", "blue", "stripe"),
    ("yellow:white:yellow_triangle_turned", "yellow", "triangle"),
    ("red:white:red_dot", "red", "dot"),
    ("orange:orange_circle::T:orange", "orange", "circle"),       # Via Transilvanica: the symbol sits in the background field
    ("red:white:red_cross:text:black", "red", "cross"),
    ("blue", "blue", None),
])
def test_osmc_symbol_parses_colour_and_shape(symbol, colour, shape):
    m = trails.parse_osmc(symbol)
    assert (m["colour"], m["shape"], m["osmc"]) == (colour, shape, symbol)


def test_an_empty_osmc_symbol_has_no_mark():
    assert trails.parse_osmc(None) is None and trails.parse_osmc("  ") is None


# ---- reading the relations -----------------------------------------------------------------------

def test_read_osm_keeps_route_relations_with_members_that_the_crop_lacks(tmp_path):
    osm = tmp_path / "c.osm"
    osm.write_text("""<?xml version='1.0'?><osm version='0.6'>
<node id='1' lat='45.58' lon='25.558'/><node id='2' lat='45.581' lon='25.558'/>
<way id='10'><nd ref='1'/><nd ref='2'/><tag k='highway' v='path'/></way>
<relation id='5'><member type='way' ref='10' role=''/><member type='way' ref='99' role=''/><tag k='type' v='route'/><tag k='route' v='hiking'/></relation>
</osm>""", encoding="utf-8")
    raw = read_osm(osm, 25.558, 45.58)
    assert raw["route_relations"] == [(5, {"type": "route", "route": "hiking"}, [("way", 10, ""), ("way", 99, "")])]


# ---- lines: cut where the route set changes, shared once, clipped to the scene ----------------------

def test_a_shared_way_is_one_line_with_both_routes_and_a_missing_member_is_skipped():
    pts = {1: (-100, -50), 2: (-50, 0), 3: (0, 50), 4: (50, 100)}
    ways = {10: ([1, 2], {}), 11: ([2, 3], {}), 12: ([3, 4], {})}
    raw = raw_of(pts, ways, [(1, hiking("a"), [10, 11, 77]), (2, hiking("b"), [11, 12])])
    out = trails.build(trails.collect(raw, 200.0), slope_terrain(), 1000.0)
    lines = out["routes"]["lines"]
    assert [l["osm"] for l in lines.values()] == ["way/10", "way/11", "way/12"]
    assert [l["routes"] for l in lines.values()] == [["relation/1"], ["relation/1", "relation/2"], ["relation/2"]]
    a, b = out["routes"]["routes"]["relation/1"], out["routes"]["routes"]["relation/2"]
    assert a["lines"] == [0, 1] and b["lines"] == [1, 2]
    assert "len_full_m" not in a and b["len_full_m"] == round(2 * np.hypot(50, 50))      # relation 1 lacks a member way: no full length


def test_a_way_is_cut_at_the_scene_edge_and_keeps_its_direction():
    pts = {1: (-300, 0), 2: (0, 0), 3: (0, 300), 4: (100, 300), 5: (100, 0), 6: (300, 0)}
    # the way leaves the square at the north edge and comes back: two pieces, in order, both from west/north to east/south
    ways = {10: ([1, 2, 3, 4, 5, 6], {})}
    out = trails.build(trails.collect(raw_of(pts, ways, [(1, hiking(), [10])]), 200.0), slope_terrain(), 1000.0)
    lines = list(out["routes"]["lines"].values())
    assert len(lines) == 2
    first, second = (np.array(l["xyz"]).reshape(-1, 3) for l in lines)
    assert first[0, 0] == pytest.approx(-200.0) and first[-1, 2] == pytest.approx(-200.0)       # from the west edge to the north edge (z = -north)
    assert second[0, 2] == pytest.approx(-200.0) and second[-1, 0] == pytest.approx(200.0)
    assert lines[0]["len_m"] == pytest.approx(400.0, abs=0.2) and lines[1]["len_m"] == pytest.approx(300.0, abs=0.2)
    assert out["routes"]["routes"]["relation/1"]["len_m"] == round(sum(l["len_m"] for l in lines))


def test_a_line_is_sampled_every_ten_metres_then_simplified_and_rounded_to_a_tenth():
    pts = {1: (-100, 0), 2: (100, 0)}
    flat = slope_terrain(grade=0.0)
    out = trails.build(trails.collect(raw_of(pts, {10: ([1, 2], {})}, [(1, hiking(), [10])]), 200.0), flat, 1000.0)
    xyz = np.array(out["routes"]["lines"]["0"]["xyz"]).reshape(-1, 3)
    assert len(xyz) == 2                                                      # a straight flat line: the samples drop out (0.5 m tolerance)
    bumpy = slope_terrain(grade=0.0, dip=lambda X, Y: 6.0 * np.sin(X / 7.0))
    out = trails.build(trails.collect(raw_of(pts, {10: ([1, 2], {})}, [(1, hiking(), [10])]), 200.0), bumpy, 1000.0)
    xyz = np.array(out["routes"]["lines"]["0"]["xyz"]).reshape(-1, 3)
    assert len(xyz) > 15 and np.all(np.diff(xyz[:, 0]) <= 20.0 + 1e-6)      # a ridge of 6 m keeps the samples; one on the zero crossing may drop
    assert np.allclose(xyz * 10, np.round(xyz * 10))                          # 0.1 m


# ---- chain, climb and descent ----------------------------------------------------------------------

def test_chain_climb_and_descent_on_a_slope():
    # three ways walk north, 100 m each, up a grade of 10 %; the middle way is stored in the other direction
    pts = {1: (0, -150), 2: (0, -50), 3: (0, 50), 4: (0, 150)}
    ways = {10: ([1, 2], {}), 11: ([3, 2], {}), 12: ([3, 4], {})}
    out = trails.build(trails.collect(raw_of(pts, ways, [(1, hiking(), [10, 11, 12])]), 200.0), slope_terrain(0.1), 1000.0)
    r = out["routes"]["routes"]["relation/1"]
    assert r["chain"] == [[0, 0], [1, 1], [2, 0]]
    assert r["climb_m"] == pytest.approx(30, abs=1) and r["descent_m"] == 0
    assert r["min_m"] == 985 and r["max_m"] == 1015 and r["len_m"] == 300


def test_climb_and_descent_over_a_ridge_and_the_other_direction():
    pts = {1: (0, -100), 2: (0, 100), 3: (50, -100)}
    ways = {10: ([1, 2], {}), 11: ([2, 3], {})}
    out = trails.build(trails.collect(raw_of(pts, ways, [(1, hiking(), [10, 11])]), 200.0), slope_terrain(0.1), 1000.0)
    r = out["routes"]["routes"]["relation/1"]
    assert r["chain"] == [[0, 0], [1, 0]]
    assert r["climb_m"] == pytest.approx(20, abs=3) and r["descent_m"] == pytest.approx(20, abs=3)
    # the same route with the member order reversed starts at the other end
    out = trails.build(trails.collect(raw_of(pts, ways, [(1, hiking(), [11, 10])]), 200.0), slope_terrain(0.1), 1000.0)
    assert out["routes"]["routes"]["relation/1"]["chain"] == [[1, 1], [0, 1]]


def test_no_chain_when_the_lines_are_in_separate_pieces():
    pts = {1: (-150, -150), 2: (-100, -150), 3: (100, 100), 4: (150, 100)}
    ways = {10: ([1, 2], {}), 11: ([3, 4], {})}
    out = trails.build(trails.collect(raw_of(pts, ways, [(1, hiking(), [10, 11])]), 200.0), slope_terrain(), 1000.0)
    r = out["routes"]["routes"]["relation/1"]
    assert "chain" not in r and "climb_m" not in r and r["lines"] == [0, 1]


def test_chain_of_a_loop_and_a_branch():
    loop = [{"id": i, "a": a, "b": b, "len": 100.0, "rank": i} for i, (a, b) in enumerate([((0, 0), (1, 0)), ((1, 0), (1, 1)), ((1, 1), (0, 0))])]
    assert trails.chain_of(loop, 300.0) == [[0, 0], [1, 0], [2, 0]]
    # a T with three arms of 100 m: no Euler trail; the longest path covers 200 of 300 m, under 90 %
    star = [{"id": i, "a": (0, 0), "b": b, "len": 100.0, "rank": i} for i, b in enumerate([(1, 0), (0, 1), (-1, 0)])]
    assert trails.chain_of(star, 300.0) is None
    # a spur of 5 m on a route of 205 m: the longest path covers 98 %
    spur = [{"id": 0, "a": (0, 0), "b": (1, 0), "len": 100.0, "rank": 0}, {"id": 1, "a": (1, 0), "b": (2, 0), "len": 100.0, "rank": 1},
            {"id": 2, "a": (1, 0), "b": (1, 1), "len": 5.0, "rank": 2}]
    assert trails.chain_of(spur, 205.0) == [[0, 0], [1, 0]]


# ---- pistes: bands, no earth strip, trees ---------------------------------------------------------

def test_piste_bands_have_the_width_of_the_type_and_a_piste_area_replaces_nothing_it_joins():
    pts = {1: (-100, 0), 2: (100, 0), 3: (0, -100), 4: (0, 100)}
    ways = {10: ([1, 2], {"piste:type": "downhill"}), 11: ([3, 4], {"piste:type": "connection"}), 12: ([1, 4], {"highway": "path"})}
    coll = trails.collect(raw_of(pts, ways), 200.0)
    bands = coll["bands"]
    assert bands.contains(Point(50, 14.0)) and not bands.contains(Point(50, 16.0))          # downhill: half width 15 m
    assert bands.contains(Point(4.0, 60)) and not bands.contains(Point(6.0, 60))            # connection: half width 5 m
    assert not bands.contains(Point(-50, 50))                                               # a plain path has no band
    area = Polygon([(100, 100), (140, 100), (140, 140), (100, 140)])
    coll = trails.collect(raw_of(pts, ways, polys=[("way/9", {"piste:type": "downhill", "area": "yes"}, area, "way")]), 200.0)
    assert coll["bands"].contains(Point(120, 120))


def test_a_ski_relation_groups_its_ways_and_a_member_without_piste_type_has_a_line_but_no_band():
    pts = {1: (-100, 0), 2: (0, 0), 3: (100, 0)}
    ways = {10: ([1, 2], {"piste:type": "downhill", "piste:difficulty": "advanced"}), 11: ([2, 3], {"highway": "track"}), 12: ([1, 3], {"piste:type": "downhill"})}
    ski = {"type": "route", "route": "ski", "name": "Run", "ref": "7", "piste:difficulty": "intermediate"}
    raw = raw_of(pts, ways, [(3, ski, [10, 11])])
    coll = trails.collect(raw, 200.0)
    out = trails.build(coll, slope_terrain(), 1000.0)
    routes = out["routes"]["routes"]
    assert routes["relation/3"]["kind"] == "piste" and routes["relation/3"]["difficulty"] == "intermediate" and routes["relation/3"]["ref"] == "7"
    assert routes["relation/3"]["lines"] == [0, 1] and routes["way/12"]["lines"] == [2] and routes["way/12"]["difficulty"] is None
    assert coll["bands"].contains(Point(-50, 10)) and not coll["bands"].contains(Point(50, 0.0 + 30.0))      # way 11 (a track) has no band of its own


def test_a_way_with_piste_type_draws_no_earth_strip_in_an_area_but_does_in_a_town():
    pts = {1: (-50, 0), 2: (50, 0), 3: (-50, 20), 4: (50, 20)}
    ways = {10: ([1, 2], {"highway": "track", "piste:type": "downhill"}), 11: ([3, 4], {"highway": "track"})}
    wood = Polygon([(-80, -40), (80, -40), (80, 60), (-80, 60)])
    raw = {"polys": [("way/1", {"natural": "wood"}, wood, "way")], "ways": ways, "xy": pts, "node_tags": {},
           "line": lambda refs: LineString([pts[r] for r in refs])}
    town = split_features(raw, 100.0, forest=True)
    area = split_features(raw, 100.0, forest=True, pistes=True)
    assert len(town["trail_forest"]) == 2 and len(area["trail_forest"]) == 1
    assert area["trail_forest"][0].contains(Point(0, 20)) and not area["trail_forest"][0].intersects(Point(0, 0))


def test_trees_near_a_band_are_removed_and_counted():
    bands = LineString([(-100, 0), (100, 0)]).buffer(15, cap_style="flat")
    pts = np.array([[0.0, 0.0], [0.0, 16.0], [0.0, 17.5], [0.0, 18.5], [0.0, -30.0]])
    kept, removed = trails.cut_trees(pts, bands)
    assert removed == 2 and kept.tolist() == [[0.0, 17.5], [0.0, 18.5], [0.0, -30.0]]      # 15 m of band and 2 m of margin
    assert trails.cut_trees(pts, None)[1] == 0 and trails.cut_trees(pts, Polygon())[1] == 0


# ---- lifts -----------------------------------------------------------------------------------------

def lift_raw(kind="chair_lift", n_mid=2, length=300.0, pylons=True):
    pts = {1: (0.0, -length / 2), 99: (0.0, length / 2)}
    refs, tags = [1], {}
    for k in range(n_mid):
        pts[10 + k] = (0.0, -length / 2 + length * (k + 1) / (n_mid + 1))
        refs.append(10 + k)
        if pylons:
            tags[10 + k] = {"aerialway": "pylon"}
    refs.append(99)
    return raw_of(pts, {50: (refs, {"aerialway": kind, "name": "L"})}, node_tags=tags)


def test_cable_heights_stations_at_4_m_pylons_at_their_height_straight_between():
    terr = slope_terrain(0.1)
    out = trails.build(trails.collect(lift_raw("chair_lift"), 200.0), terr, 1000.0)
    xyz = np.array(out["routes"]["routes"] and out["routes"]["lines"]["0"]["xyz"]).reshape(-1, 3)
    ground = terr.height(xyz[:, 0], -xyz[:, 2])
    assert (xyz[:, 1] - ground).round(1).tolist() == [4.0, 10.0, 10.0, 4.0]
    rec = out["routes"]["routes"]["way/50"]
    assert rec["kind"] == "lift" and rec["lift"] == "chair_lift" and rec["rise_m"] == 30 and rec["len_m"] == 300
    assert rec["clearance_min_m"] == pytest.approx(4.0, abs=0.1)          # straight cable over a straight slope: the stations are the lowest
    out = trails.build(trails.collect(lift_raw("gondola"), 200.0), terr, 1000.0)
    xyz = np.array(out["routes"]["lines"]["0"]["xyz"]).reshape(-1, 3)
    assert (xyz[1, 1] - terr.height(xyz[1, 0], -xyz[1, 2])) == pytest.approx(12.0, abs=0.05)
    assert [round(s[2], 1) for s in out["supports"]] == [0.8, 0.8] and [s[0] for s in out["supports"]] == [0.0, 0.0]


def test_a_cable_over_a_ridge_gets_added_supports_until_it_clears_3_m_or_the_span_is_short():
    ridge = slope_terrain(0.0, dip=lambda X, Y: 30.0 * np.exp(-(Y / 40.0) ** 2))          # a ridge of 30 m between the two stations
    out = trails.build(trails.collect(lift_raw("chair_lift", n_mid=0, length=200.0, pylons=False), 200.0), ridge, 1000.0)
    rec, lf = out["routes"]["routes"]["way/50"], out["lifts"][0][1]
    # 200 m: n = round(200 / 150) = 1, no generated support. The straight cable of 200 m cuts the ridge; supports are added at the lowest point.
    assert lf["n_generated"] == 0 and lf["n_added"] >= 1 and len(out["supports"]) == lf["n_added"]
    assert out["stats"]["supports_added"] == lf["n_added"]
    assert lf["samples_under"] == 0 and rec["clearance_min_m"] >= 3.0 - 0.01 or lf["span_max"] < 60.0 + 1e-6
    # 300 m: n = 2, one generated support in the middle (on the ridge), 10 m high; the two spans of 150 m are tested too
    out = trails.build(trails.collect(lift_raw("chair_lift", n_mid=0, length=300.0, pylons=False), 200.0), ridge, 1000.0)
    xyz = np.array(out["routes"]["lines"]["0"]["xyz"]).reshape(-1, 3)
    assert len(xyz) >= 3 and out["lifts"][0][1]["n_generated"] == 1
    assert out["supports"][0][4] == pytest.approx(out["supports"][0][3] + 10.0)


def test_a_short_span_gets_no_added_support_and_a_clear_cable_none():
    ridge = slope_terrain(0.0, dip=lambda X, Y: 30.0 * np.exp(-(Y / 5.0) ** 2))          # a thin ridge, but the span is 50 m
    out = trails.build(trails.collect(lift_raw("chair_lift", n_mid=0, length=50.0, pylons=False), 200.0), ridge, 1000.0)
    assert out["supports"] == [] and out["stats"]["supports_added"] == 0 and out["routes"]["routes"]["way/50"]["clearance_min_m"] < 3.0
    out = trails.build(trails.collect(lift_raw("chair_lift"), 200.0), slope_terrain(0.1), 1000.0)
    assert out["stats"]["supports_added"] == 0


def test_a_surface_lift_gets_a_support_every_60_m_of_5_m():
    out = trails.build(trails.collect(lift_raw("platter", n_mid=0, length=300.0, pylons=False), 200.0), slope_terrain(0.0), 1000.0)
    sup = out["supports"]
    assert len(sup) == 4 and [round(s[2], 1) for s in sup] == [0.4] * 4
    assert [round(s[4] - s[3], 1) for s in sup] == [5.0] * 4
    assert sorted(round(s[1], 1) for s in sup) == [-90.0, -30.0, 30.0, 90.0]


# ---- places ----------------------------------------------------------------------------------------

def test_places_named_inside_the_scene_a_station_way_and_its_node_merged():
    pts = {1: (10.0, 10.0), 2: (12.0, 11.0), 3: (500.0, 0.0), 4: (-40.0, 5.0), 5: (30.0, -20.0)}
    tags = {1: {"natural": "peak", "name": "Vârf", "ele": "1799"}, 2: {"natural": "peak"}, 3: {"natural": "peak", "name": "Far", "ele": "900"},
            4: {"aerialway": "station", "name": "Gara"}, 5: {"natural": "spring", "name": "Izvor", "ele": "812.5"}}
    way = ("way/7", {"aerialway": "station", "name": "Gara"}, box(-42, 3, -38, 7), "way")
    out = trails.build(trails.collect(raw_of(pts, {}, node_tags=tags, polys=[way]), 200.0), slope_terrain(), 1000.0)
    places = out["places"]["places"]
    assert [(p["kind"], p["name"], p["osm"]) for p in places] == [("peak", "Vârf", "node/1"), ("spring", "Izvor", "node/5"), ("station", "Gara", "node/4")]
    assert places[0]["ele_m"] == 1799 and places[1]["ele_m"] == 812.5
    assert places[0]["xyz"] == [10.0, 1.0, -10.0]                   # x, terrain height over the origin, -north


# ---- output ----------------------------------------------------------------------------------------

def test_the_output_does_not_depend_on_the_order_of_the_crop():
    r = area_raw()
    a = trails.build(trails.collect(r, 180.0), slope_terrain(0.25, half=180.0), 1000.0)
    shuffled = dict(r, ways=dict(reversed(list(r["ways"].items()))), route_relations=list(reversed(r["route_relations"])),
                    node_tags=dict(reversed(list(r["node_tags"].items()))))
    b = trails.build(trails.collect(shuffled, 180.0), slope_terrain(0.25, half=180.0), 1000.0)
    assert json.dumps(a["routes"]) == json.dumps(b["routes"]) and json.dumps(a["places"]) == json.dumps(b["places"])
    assert json.dumps(a["routes"]) == json.dumps(trails.build(trails.collect(r, 180.0), slope_terrain(0.25, half=180.0), 1000.0)["routes"])


def test_the_area_fixture_has_the_objects_of_the_brief_and_writes_the_same_bytes_twice(tmp_path):
    m1, m2 = build_area_fixture(tmp_path / "a"), build_area_fixture(tmp_path / "b")
    for name in ("overview.glb", "routes.json", "places.json", "buildings.json", "tiles/0_0.glb", "tiles/1_1.glb", "tiles/0_2.glb"):
        assert (tmp_path / "a" / name).read_bytes() == (tmp_path / "b" / name).read_bytes(), name
    assert m1 == m2
    routes = json.loads((tmp_path / "a" / "routes.json").read_text(encoding="utf-8"))
    kinds = [l["kind"] for l in routes["lines"].values()]
    assert kinds.count("hiking") == 3 and kinds.count("piste") == 1 and kinds.count("lift") == 1
    assert sum(len(l["routes"]) == 2 for l in routes["lines"].values()) == 1                      # one shared line
    assert len(json.loads((tmp_path / "a" / "places.json").read_text(encoding="utf-8"))["places"]) == 3
    f = m1["files"]
    for k in ("routes", "places"):
        raw = (tmp_path / "a" / f"{k}.json").read_bytes()
        assert f[k]["bytes"] == len(raw) and f[k]["gzip_bytes"] == len(gzip.compress(raw, 6)) and f[k]["path"] == f"{k}.json"
    assert m1["kind"] == "area" and m1["stats"]["routes"]["by_kind"] == {"hiking": 3, "bike": 0, "piste": 1, "lift": 1}
    assert m1["stats"]["routes"]["trees"] > 0                                                      # the wood lies under the piste: the band removes trees


def test_a_town_release_writes_no_routes_places_or_area_layers(tmp_path):
    m = build_tiled_fixture(tmp_path)
    assert "routes" not in m["files"] and "places" not in m["files"] and "routes" not in m["stats"] and "kind" not in m
    assert not (tmp_path / "routes.json").exists()
    import trimesh
    for t in m["tiles"]["list"]:
        names = set(trimesh.load(tmp_path / t["path"]).geometry)
        assert not names & {"pistes", "lifts"}


def test_the_piste_band_and_the_lift_supports_are_in_the_tile_layers(tmp_path):
    import trimesh
    m = build_area_fixture(tmp_path)
    layers = {}
    for t in m["tiles"]["list"]:
        for name, g in trimesh.load(tmp_path / t["path"]).geometry.items():
            layers.setdefault(name, []).append((t["id"], g))
    assert "pistes" in layers and "lifts" in layers
    supports = trails.build(trails.collect(area_raw(), 180.0), slope_terrain(half=180.0), 0.0)["supports"]
    assert sum(len(g.faces) for _t, g in layers["lifts"]) == 10 * len(supports) == 20          # a top (2 triangles) and four sides (8) for each of the 2 pylons
    ov = trimesh.load(tmp_path / "overview.glb")
    assert any(n.startswith("ovs_") for n in ov.geometry)
    # the wood does not cover the band: no forest triangle centre lies inside the band (the band in tile 0_2 is the one that crosses the wood)
    coll = trails.collect(area_raw(), 180.0)
    for tid, g in layers["forest"]:
        c = np.asarray(g.vertices)[np.asarray(g.faces)].mean(axis=1)
        inside = [coll["bands"].contains(Point(x, -z)) for x, _y, z in c]
        assert not any(inside), tid
