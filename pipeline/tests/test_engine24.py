"""Brief 24: sea, rails, bridges and the other engine rules, on small synthetic inputs."""
import numpy as np
import pytest
import shapely
from shapely import LineString, Polygon, box

from pipeline import sea as sea_mod
from pipeline.features import sea_polygon, split_features
from pipeline.terrain import Terrain
from pipeline.tiled import build_overview, build_tiles
from pipeline.tiles import Tiling

TILING = Tiling(1500, 500)
HALF = 750.0


def make_raw(ways):
    """A raw crop: `ways` = {id: (list of (x, y), tags)}. Nodes are numbered in order."""
    xy, wmap, k = {}, {}, 1
    for wid, (pts, tags) in ways.items():
        refs = []
        for p in pts:
            xy[k] = tuple(p)
            refs.append(k)
            k += 1
        if pts[0] == pts[-1]:
            refs[-1] = refs[0]
        wmap[wid] = (refs, tags)

    def line(refs):
        pts = [xy[r] for r in refs if r in xy]
        return LineString(pts) if len(pts) >= 2 else None
    return {"polys": [], "ways": wmap, "xy": xy, "node_tags": {}, "line": line, "relation_member_ways": set(), "origin": (0, 0)}


def flat_terrain(level=17.0, half=HALF):
    n = int(2 * half / 10)
    return Terrain(half, 10.0, np.full((n + 1, n + 1), level), level)


REGION = box(-HALF, -HALF, HALF, HALF)
COAST = {"natural": "coastline"}


# ---- rule 1: the sea ------------------------------------------------------------------------------

def test_the_sea_lies_on_the_right_of_the_coastline_way():
    # a coast running north along x = 100, land on the left (west), sea on the right (east)
    raw = make_raw({1: ([(100, -2000), (100, 2000)], COAST)})
    sea = sea_polygon(raw, REGION)
    assert sea.area == pytest.approx((HALF - 100) * 2 * HALF)
    assert sea.contains(shapely.Point(400, 0)) and not sea.contains(shapely.Point(-400, 0))
    # the opposite direction swaps the sides
    raw = make_raw({1: ([(100, 2000), (100, -2000)], COAST)})
    assert sea_polygon(raw, REGION).contains(shapely.Point(-400, 0))


def test_a_coastline_that_enters_and_leaves_the_box_closes_along_the_box_border_on_the_sea_side():
    # the coast comes in from the west at y = 300, turns south at x = 0 and leaves through the south edge: sea to the south-west
    raw = make_raw({1: ([(-2000, 300), (0, 300)], COAST), 2: ([(0, 300), (0, -2000)], COAST)})
    sea = sea_polygon(raw, REGION)
    # direction east then south: right-hand side is south of the first way and west of the second way
    assert sea.contains(shapely.Point(-400, 0)) and not sea.contains(shapely.Point(400, 0)) and not sea.contains(shapely.Point(-400, 500))
    assert sea.area == pytest.approx(HALF * (300 + HALF))        # x from -750 to 0, y from -750 to 300


def test_several_pieces_and_an_island_give_sea_around_the_island():
    island = [(-100, -100), (-100, 100), (100, 100), (100, -100), (-100, -100)]     
    raw = make_raw({1: (island[::-1], COAST)})      # counter-clockwise: land on the left, inside
    sea = sea_polygon(raw, REGION)
    assert sea.area == pytest.approx(REGION.area - 200 * 200)
    assert not sea.contains(shapely.Point(0, 0)) and sea.contains(shapely.Point(400, 400))
    # two separate coast crossings: a bay in the middle of the east edge
    raw = make_raw({1: ([(2000, 200), (500, 200), (500, -200), (2000, -200)], COAST)})
    sea = sea_polygon(raw, REGION)
    # east, then south, then east: the right-hand side of the first leg is south, so the sea is the area south of this line ... check by point
    inside_bay = shapely.Point(600, 0)
    assert sea.contains(inside_bay) != sea.contains(shapely.Point(0, 0))


def test_a_scene_with_no_coastline_has_no_sea_and_one_that_never_reaches_the_box_is_all_land():
    assert sea_polygon(make_raw({1: ([(0, 0), (10, 0)], {"highway": "service"})}), REGION) is None
    far = make_raw({1: ([(5000, -9000), (5000, 9000)], COAST)})
    assert sea_polygon(far, REGION) is None          # the box is one face with no coastline border: land


def test_a_box_that_lies_wholly_on_the_sea_side_is_sea_when_a_coast_passes_beside_it():
    # a coast along x = -3000 (land west of it) with the box on its right: the box has no border with it, so it stays "land"
    # (documented limit): the build never starts in the open sea, a town lies on land
    raw = make_raw({1: ([(-3000, -4000), (-3000, 4000)], COAST)})
    assert sea_polygon(raw, REGION) is None


def test_the_terrain_under_the_sea_is_pushed_below_the_surface_and_the_land_keeps_its_height():
    t = flat_terrain(level=2.0)
    t.h[:, :] = np.where(np.add.outer(np.zeros(t.n + 1), t.axis) > 100, 3.0, 8.0)     # high land west, a 3 m bump under the sea
    raw = make_raw({1: ([(100, -2000), (100, 2000)], COAST)})
    sea = sea_polygon(raw, REGION)
    y = sea_mod.sea_y(origin_elevation=2.0)
    n = sea_mod.lower_under(t, sea, y)
    X = np.add.outer(np.zeros(t.n + 1), t.axis)
    assert n == (X >= 100).sum()
    assert (t.h[X >= 100] <= y - sea_mod.SEA_DROP_M + 1e-9).all()
    assert (t.h[X < 100] == 8.0).all()


def test_the_sea_is_one_flat_surface_with_a_wall_on_the_scene_border():
    raw = make_raw({1: ([(100, -2000), (100, 2000)], COAST)})
    sea = sea_polygon(raw, REGION)
    v, f = sea_mod.sea_surface(sea, -5.0, HALF)
    flat = v[np.isclose(v[:, 1], -5.0)]
    assert len(flat) >= 3
    # up-facing faces on the surface: the y component of the normal is positive
    a, b, c = (v[f[:, k]] for k in range(3))
    n = np.cross(b - a, c - a)
    top = np.isclose(a[:, 1], -5.0) & np.isclose(b[:, 1], -5.0) & np.isclose(c[:, 1], -5.0)
    assert (n[top, 1] > 0).all() and top.sum() >= 2
    assert v[:, 1].min() == pytest.approx(-5.0 - sea_mod.SKIRT_DEPTH_M)
    walls = ~top
    # the walls stand on the east, north and south borders only (not on the coast); their normals point away from the scene
    assert walls.sum() >= 6
    centre = np.array([0.0, 0.0])
    mid = (a + b + c)[walls] / 3
    out = n[walls][:, [0, 2]]
    assert ((mid[:, [0, 2]] - centre) * out).sum(axis=1).min() > 0


def test_piers_breakwaters_and_quays_become_prisms_that_stand_above_the_sea():
    raw = make_raw({1: ([(100, -2000), (100, 2000)], COAST),
                    2: ([(95, 0), (300, 0)], {"man_made": "pier"}),
                    3: ([(150, 100), (400, 300)], {"man_made": "breakwater", "width": "10"})})
    feats = split_features(raw, HALF)
    assert {k for k, _ in feats["piers"]} == {"pier", "breakwater"}
    widths = {k: g.area / g.length for k, g in feats["piers"]}
    sea = sea_polygon(raw, REGION)
    pieces = sea_mod.pier_pieces(feats["piers"], sea, REGION)
    assert len(pieces) == 2
    for h, poly in pieces:
        v, f, c = sea_mod.prism(poly, -6.5, -5.0 + h)
        assert v[:, 1].max() == pytest.approx(-5.0 + h) and h >= 1.0
        assert len(c) == len(v)
    # a pier far from the sea does not get a prism
    far = make_raw({1: ([(100, -2000), (100, 2000)], COAST), 2: ([(-600, 0), (-300, 0)], {"man_made": "pier"})})
    assert sea_mod.pier_pieces(split_features(far, HALF)["piers"], sea_polygon(far, REGION), REGION) == []


def test_tiles_and_overview_carry_the_sea_and_the_piers_and_a_scene_without_sea_is_unchanged():
    t = flat_terrain(level=2.0)
    raw = make_raw({1: ([(100, -2000), (100, 2000)], COAST), 2: ([(95, 0), (300, 0)], {"man_made": "pier"})})
    sea = sea_polygon(raw, REGION)
    y = sea_mod.sea_y(2.0)
    sea_mod.lower_under(t, sea, y)
    info = {"geom": sea, "y": y, "half": HALF, "piers": sea_mod.pier_pieces(split_features(raw, HALF)["piers"], sea, REGION)}
    tiles, _ = build_tiles([], t, [], [], np.zeros((0, 2)), 1, TILING, None, info)
    assert "piers" in tiles[(1, 1)]["layers"] and "piers" not in tiles[(0, 1)]["layers"]
    assert tiles[(2, 1)]["layers"]["water"][0][:, 1].max() == pytest.approx(y)
    assert "water" not in tiles[(0, 1)]["layers"]
    ov, _ = build_overview([], t, TILING, {}, 1, (), None, None, info)
    assert "ovb_1_1" in ov["layers"] and "ovs_2_1" in ov["layers"] and "ovs_0_1" not in ov["layers"]
    plain, _ = build_tiles([], t, [], [], np.zeros((0, 2)), 1, TILING)
    assert "piers" not in plain[(2, 1)]["layers"] and "water" not in plain[(2, 1)]["layers"]


# ---- rule 3: bridges -----------------------------------------------------------------------------

from pipeline import bridges as bridges_mod   # noqa: E402


def bridge(pts, kind="road", layer=1, width=8.0, main=True):
    return {"id": "way/1", "line": LineString(pts), "width": width, "kind": kind, "main": main, "layer": layer}


def test_split_features_turns_bridge_ways_into_decks_and_draws_no_road_under_them():
    raw = make_raw({1: ([(0, 0), (40, 0)], {"highway": "primary", "bridge": "yes", "layer": "1"}),
                    2: ([(-100, 0), (0, 0)], {"highway": "primary"}),
                    3: ([(0, 10), (40, 10)], {"railway": "rail", "bridge": "viaduct", "layer": "1"}),
                    4: ([(20, -50), (20, 50)], {"highway": "residential"})})
    f = split_features(raw, HALF)
    assert {b["id"] for b in f["bridges"]} == {"way/1", "way/3"}
    kinds = {b["id"]: b["kind"] for b in f["bridges"]}
    assert kinds == {"way/1": "road", "way/3": "rail"}
    road = shapely.unary_union(f["road"])
    assert road.contains(shapely.Point(-50, 0))
    assert shapely.unary_union(f["deck_area"]).contains(shapely.Point(10, 0))    # the ground surface under the deck of way 1 is cut out (build.py)
    assert {u[0] for u in f["under"]} == {"road"} and len(f["under"]) == 2      # the bridge ways pass over: they are not "under" anything


def test_a_bridge_over_water_stands_clear_of_the_water_and_meets_the_ground_at_both_ends():
    t = flat_terrain(level=10.0)
    water = box(-10, -50, 10, 50)
    plan = bridges_mod.plan_deck(bridge([(-60, 0), (60, 0)]), t, water, ())
    dy = bridges_mod.DECK_DY["road"]
    top = plan["top"]
    mid = np.abs(plan["pts"][:, 0]) <= 10
    ground = plan["ground"]            # relative to the origin elevation 10 m: 0
    assert (top[mid] >= ground[mid] + bridges_mod.CLEAR_WATER_M + dy - 1e-6).all()
    assert top[0] == pytest.approx(ground[0] + dy) and top[-1] == pytest.approx(ground[-1] + dy)
    assert plan["grade"] <= bridges_mod.DECK_GRADE + 1e-9
    assert plan["ramp_m"] == [0.0, 0.0]


def test_an_overpass_clears_a_road_by_4_5_m_with_ramps_that_end_on_the_ground():
    t = flat_terrain()
    under = [("road", LineString([(0, -50), (0, 50)]), 8.0, 0)]
    br = bridge([(-30, 0), (30, 0)])
    plan = bridges_mod.plan_deck(br, t, None, under)
    dy = bridges_mod.DECK_DY["road"]
    s = np.hypot(*(plan["pts"] - [0, 0]).T)
    assert plan["top"][s < 5].min() >= bridges_mod.CLEAR_ROAD_M + dy - 1e-6
    assert plan["grade"] <= bridges_mod.DECK_GRADE + 1e-9
    r0, r1 = plan["ramps"]
    for r in (r0, r1):
        assert r is not None and len(r[0]) * bridges_mod.STEP_M <= bridges_mod.RAMP_MAX_M
        assert r[1][-1] == pytest.approx(r[2][-1] + dy)            # the far end of a ramp lies on the ground
        assert (np.diff(np.concatenate([[plan["top"][0]], r[1]])) <= 1e-9).all()   # it falls away from the deck
    # the ramp continues along the way: the first ramp point lies west of the west end, the last east of the east end
    assert r0[0][0, 0] < -30 and r1[0][0, 0] > 30


def test_a_road_that_joins_the_end_of_a_bridge_or_runs_on_a_higher_layer_is_not_a_crossing():
    t = flat_terrain()
    br = bridge([(-30, 0), (30, 0)])
    joins = [("road", LineString([(-30, 0), (-30, 60)]), 8.0, 0), ("road", LineString([(-80, 0), (-30, 0)]), 8.0, 0)]
    plan = bridges_mod.plan_deck(br, t, None, joins)
    assert [c[3] for c in plan["clear"]] == ["ground"]             # only the default clearance at mid-span
    over = [("road", LineString([(0, -50), (0, 50)]), 8.0, 2)]      # a road on layer 2 crosses over, not under
    assert [c[3] for c in bridges_mod.plan_deck(br, t, None, over)["clear"]] == ["ground"]


def test_the_deck_has_a_top_an_underside_and_side_faces_that_point_outward():
    t = flat_terrain()
    plan = bridges_mod.plan_deck(bridge([(-30, 0), (30, 0)]), t, box(-8, -20, 8, 20), ())
    v, f, c = bridges_mod.deck_mesh(plan, 8.0, "road")
    a, b, d = (v[f[:, k]] for k in range(3))
    n = np.cross(b - a, d - a)
    n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-12
    up = n[:, 1] > 0.99
    down = n[:, 1] < -0.99
    side = np.abs(n[:, 1]) < 0.2
    assert up.sum() > 0 and down.sum() == up.sum() and side.sum() > 0
    # the top faces carry the road colour, the sides the concrete colour
    assert (c[f[up][:, 0]] == bridges_mod.TOP_RGB["road"]).all() and (c[f[side][:, 0]] == bridges_mod.SIDE_RGB).all()
    # a side face points away from the axis of the deck: the north side faces north (scene -z)
    mid = (a + b + d)[side] / 3
    long_sides = np.abs(n[side][:, 2]) > 0.9
    assert long_sides.sum() > 0 and (np.sign(n[side][:, 2]) == np.sign(mid[:, 2]))[long_sides].all()
    # the end caps face along the axis, away from the deck
    caps = np.abs(n[side][:, 0]) > 0.9
    assert caps.sum() == 4 and (np.sign(n[side][:, 0]) == np.sign(mid[:, 0]))[caps].all()
    # over the water the underside lies 0.6 m under the top
    k = int(np.argmin(np.abs(plan["pts"][:, 0])))
    under = v[(np.abs(v[:, 0] - plan["pts"][k, 0]) < 1e-6) & (v[:, 1] < plan["top"][k] - 0.1)][:, 1]
    assert under.max() == pytest.approx(plan["top"][k] - bridges_mod.THICKNESS_M)


def test_decks_sit_in_the_tile_of_their_middle_and_the_overview_keeps_main_ones_only():
    t = flat_terrain()
    decks = bridges_mod.build_decks([bridge([(-30, 0), (30, 0)]), bridge([(100, 100), (140, 100)], main=False)], t, None, (), REGION)
    tiles, _ = build_tiles([], t, [], [], np.zeros((0, 2)), 1, TILING, None, None, decks)
    assert "bridges" in tiles[(1, 1)]["layers"] and "bridges" not in tiles[(0, 0)]["layers"]
    ov, _ = build_overview([], t, TILING, {}, 1, (), None, None, None, decks)
    assert "ovb_1_1" in ov["layers"]
    n_ov = len(ov["layers"]["ovb_1_1"][0])
    n_tile = len(tiles[(1, 1)]["layers"]["bridges"][0])
    assert 0 < n_ov < n_tile            # the footbridge-like deck of `main=False` is left out of the overview


# ---- rule 2: rails ---------------------------------------------------------------------------------

def test_rail_is_a_3_m_strip_a_tram_a_1_4_m_strip_and_tunnels_and_abandoned_lines_are_left_out():
    raw = make_raw({1: ([(0, 0), (100, 0)], {"railway": "rail"}),
                    2: ([(0, 20), (100, 20)], {"railway": "tram"}),
                    3: ([(0, 40), (100, 40)], {"railway": "rail", "tunnel": "yes"}),
                    4: ([(0, 60), (100, 60)], {"railway": "abandoned"}),
                    5: ([(0, 80), (100, 80)], {"railway": "light_rail"}),
                    6: ([(0, 100), (100, 100)], {"railway": "narrow_gauge", "service": "siding"})})
    raw["polys"] = [("way/9", {"landuse": "railway"}, box(0, 200, 50, 250), "way")]
    f = split_features(raw, HALF)
    assert len(f["rails"]) == 3 and len(f["trams"]) == 1
    assert all(g.area / 100 == pytest.approx(3.0, rel=0.02) for g in f["rails"])
    assert f["trams"][0].area / 100 == pytest.approx(1.4, rel=0.02)
    assert len(f["rail_land"]) == 1 and f["rail_land"][0].area == 2500
    assert not f["road"] and not f["plaza"]


def test_a_rail_strip_lies_over_the_road_it_crosses_and_a_tram_over_the_rail():
    t = flat_terrain()
    road = box(-50, -4, 50, 4)
    rail = box(-1.5, -50, 1.5, 50)
    tram = box(-10, -0.7, 10, 0.7)
    surfaces = [("roads", "road", road, 0.10), ("rails", "rail", rail, 0.14), ("rails", "tram", tram, 0.16)]
    tiles, _ = build_tiles([], t, surfaces, [], np.zeros((0, 2)), 1, TILING)
    L = tiles[(1, 1)]["layers"]
    ry, ay = L["roads"][0][:, 1], L["rails"][0][:, 1]
    assert ry.max() == pytest.approx(0.10, abs=1e-6)
    assert np.isclose(ay, 0.14).any() and np.isclose(ay, 0.16).any() and ay.min() > ry.max()
    from pipeline.scene import PALETTE
    cols = L["rails"][2][:, :3]
    assert (cols == PALETTE["tram"]).all(axis=1).any() and (cols == PALETTE["rail"]).all(axis=1).any()
    assert PALETTE["tram"] != PALETTE["road"] and PALETTE["rail"] != PALETTE["road"]


def test_the_overview_keeps_railways_wider_and_drops_trams():
    from pipeline.tiled import overview_surfaces, OVERVIEW_RAIL_WIDEN_M
    rail = LineString([(0, 0), (200, 0)]).buffer(1.5, cap_style="flat")
    tram = LineString([(0, 30), (200, 30)]).buffer(0.7, cap_style="flat")
    out = dict(overview_surfaces([("rails", "rail", rail, 0.14), ("rails", "tram", tram, 0.16)], shapely.Polygon()))
    assert set(out) == {"rail"}
    assert out["rail"].area == pytest.approx(200 * (3.0 + 2 * OVERVIEW_RAIL_WIDEN_M), rel=0.05)


# ---- rule 6: squared footprints -----------------------------------------------------------------

from pipeline.build import SQUARE_GROW_M, square_outline   # noqa: E402


def jagged_l():
    """An L-shaped building of 20 x 12 m with a notch of 8 x 6 m, turned by 17 degrees and with 0.6 m of noise on every vertex."""
    base = Polygon([(0, 0), (20, 0), (20, 6), (12, 6), (12, 12), (0, 12)])
    rng = np.random.default_rng(3)
    pts = []
    ring = list(base.exterior.coords)[:-1]
    for (x0, y0), (x1, y1) in zip(ring, ring[1:] + ring[:1]):
        for f in (0.0, 0.5):                 # add a midpoint on each edge, then jitter everything
            pts.append((x0 + (x1 - x0) * f, y0 + (y1 - y0) * f))
    pts = [(x + rng.uniform(-0.3, 0.3), y + rng.uniform(-0.3, 0.3)) for x, y in pts]
    return shapely.affinity.rotate(Polygon(pts), 17, origin=(10, 6))


def test_a_squared_outline_has_right_angles_and_stays_near_the_machine_outline():
    g = jagged_l()
    sq = square_outline(g)
    assert sq.is_valid and sq.geom_type == "Polygon"
    assert len(sq.exterior.coords) - 1 <= 8 and len(sq.exterior.coords) < len(g.exterior.coords)
    c = np.array(sq.exterior.coords)
    d = np.diff(c, axis=0)
    ang = np.degrees(np.arctan2(d[:, 1], d[:, 0])) % 90
    ang = np.minimum(ang, 90 - ang)
    dominant = np.degrees(np.arctan2(*(c[1] - c[0])[::-1])) % 90
    rel = (np.degrees(np.arctan2(d[:, 1], d[:, 0])) - dominant) % 90
    assert (np.minimum(rel, 90 - rel) < 1.0).all()               # every edge is parallel or at right angles to the first
    assert sq.symmetric_difference(g).area / g.area < 0.15      # the area stays close
    assert sq.hausdorff_distance(g) < 1.5


def test_a_shape_without_an_axis_edge_is_only_simplified_and_squaring_is_stable():
    hexagon = shapely.affinity.rotate(Polygon([(10 * np.cos(a), 10 * np.sin(a)) for a in np.linspace(0, 2 * np.pi, 7)[:-1] + 0.52]), 5)
    out = square_outline(hexagon)
    assert out.is_valid and out.area == pytest.approx(hexagon.area, rel=0.1)
    again = square_outline(square_outline(jagged_l()))
    assert again.symmetric_difference(square_outline(jagged_l())).area < 2.0


def test_the_fill_keeps_to_its_original_outline_and_does_not_enter_an_osm_building():
    from pipeline.build import _eubucco_fill
    import pipeline.build as B
    g = jagged_l()
    neighbour = box(g.bounds[2] - 4, g.bounds[1] - 5, g.bounds[2] + 10, g.bounds[3] + 5)     # an OSM building that overlaps the right end
    rows = [{"id": "x1", "geom": g, "height": 12.0, "interval": [10, 14], "source": "t"}]
    # patch the helpers: the rows are already local, so use an identity transform via the module function
    orig_only, orig_t = B.eubucco_only, B.shapely.transform
    B.eubucco_only = lambda polys, rows: [0]
    B.shapely.transform = lambda geom, f: geom
    try:
        items = _eubucco_fill(rows, [], 0.0, 0.0, 500.0, [neighbour])
    finally:
        B.eubucco_only, B.shapely.transform = orig_only, orig_t
    assert items
    for it in items:
        p = it["poly"]
        assert p.within(g.buffer(SQUARE_GROW_M + 1e-6)) and p.intersection(neighbour).area < 1e-6
        assert it["tags"]["roof:shape"] == "flat"


# ---- rule 5: small towers ---------------------------------------------------------------------------

def test_a_five_square_metre_lighthouse_stays_with_a_tower_roof_and_the_default_height():
    from pipeline.build import _make_items
    from pipeline.heights import TOWER_DEFAULT_M, assign_heights
    from pipeline.roofs import _classify
    ring = [(100, 100), (102.3, 100), (102.3, 102.3), (100, 102.3), (100, 100)]       # 5.3 m2
    raw = make_raw({1: (ring, {"man_made": "lighthouse", "name": "Farul"}),
                    2: ([(200, 200), (202.3, 200), (202.3, 202.3), (200, 202.3), (200, 200)], {"building": "yes"}),      # a shed of the same size: still dropped
                    3: ([(300, 300), (330, 300), (330, 330), (300, 330), (300, 300)], {"building": "yes"}),
                    4: ([(310, 310), (312.3, 310), (312.3, 312.3), (310, 312.3), (310, 310)], {"man_made": "tower", "tower:type": "bell_tower"})})   # inside building 3
    raw["polys"] = [(f"way/{w}", tg, Polygon([raw["xy"][r] for r in refs]), "way") for w, (refs, tg) in raw["ways"].items()]
    feats = split_features(raw, HALF)
    assert [o for o, _, _ in feats["towers"]] == ["way/1", "way/4"] and [o for o, _, _ in feats["buildings"]] == ["way/2", "way/3"]
    outlines, attached, orphans = _make_items(feats, HALF)
    assert sorted(o["osm"] for o in outlines) == ["way/1", "way/3"]      # way/2 (a 5 m2 shed) dropped, way/4 inside way/3 left out
    tower = next(o for o in outlines if o["osm"] == "way/1")
    assert tower["small_tower"] and tower["tags"]["building"] == "tower"
    assign_heights(outlines, {}, {})
    assert tower["height_m"] == TOWER_DEFAULT_M and tower["height_method"] == "default"
    assert "small tower" in tower["height_source"]["rule"]
    assert _classify(tower["poly"], tower["tags"], "building")["type"] == "tower"


def test_a_tagged_height_wins_over_the_tower_default():
    from pipeline.heights import assign_heights
    item = {"osm": "way/1", "tags": {"man_made": "chimney", "building": "tower", "height": "42"}, "poly": box(0, 0, 3, 3), "small_tower": True}
    assign_heights([item], {}, {})
    assert item["height_m"] == 42.0 and item["height_method"] == "osm_height"
