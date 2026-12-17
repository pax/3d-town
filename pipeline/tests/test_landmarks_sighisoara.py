"""Sighisoara landmarks (brief 18): level floor, line anchor, shared wall tower, and the four landmarks of the spec."""
import json
from pathlib import Path

import numpy as np
import pytest
import shapely
import trimesh
from shapely import affinity
from shapely.geometry import LineString, Polygon

from pipeline import landmarks as lm
from pipeline.scene import Building
from pipeline.terrain import Terrain

from test_landmarks import assert_closed_outward, terrain

HERE = Path(__file__).parent
YAML = HERE.parents[1] / "towns/sighisoara/overrides/landmarks.yaml"
OUTLINES = json.loads((HERE / "landmark_outlines_sighisoara.json").read_text())
CFG = lm.load_landmarks(YAML)
KEYS = [k for k, v in CFG.items() if isinstance(v, dict) and "outline" in v and v.get("anchor") != "line"]
TOWERS = [k for k in KEYS if CFG[k].get("model") == "wall_tower"]
FOUR = ["turnul_cu_ceas", "biserica_din_deal", "biserica_manastirii", "scara_acoperita"]
BUDGET = {"turnul_cu_ceas": 1200, "biserica_din_deal": 800, "biserica_manastirii": 400, "scara_acoperita": 300}   # spec 8
BUDGET_TOWER = 300            # assumed: the spec estimates about 150 for a shared model
BUDGET_LAYER = 10000          # landmarks.md 7.5
WALL = {"turnul_cu_ceas": "CT1", "biserica_din_deal": "DE1", "biserica_manastirii": "MA1"}


def poly(osm):
    return Polygon(OUTLINES[osm]["ring"])


def line():
    return LineString(OUTLINES["way/19545147"]["line"])


def steep(slope=0.12):
    """Ground that rises to the east: 0.12 gives about 3.6 m over a 30 m outline."""
    n = 100
    ax = -1000 + 20 * np.arange(n + 1)
    X, _ = np.meshgrid(ax, ax)
    return Terrain(1000, 20, 380 + slope * X, 380.0)


def key_wall(key):
    return WALL.get(key, "body")


@pytest.fixture(scope="module", params=KEYS)
def built(request):
    P = CFG[request.param]
    t = steep()
    return request.param, P, lm.build_model(request.param, CFG, poly(P["outline"]), poly(P["frame_part"]), t), t


@pytest.fixture(scope="module")
def scara():
    t = steep(-0.25)                                  # rises to the west, the way the stairs climb (bearing 204 degrees)
    return CFG["scara_acoperita"], lm.build_line_model("scara_acoperita", CFG, line(), t), t


# ---- the models

def test_the_yaml_lists_the_four_landmarks_and_eight_towers():
    assert {"turnul_cu_ceas", "biserica_din_deal", "biserica_manastirii"} <= set(KEYS)
    assert CFG["scara_acoperita"]["anchor"] == "line"
    assert len(TOWERS) == 8


def test_models_are_closed_with_outward_normals(built):
    key, P, model, _ = built
    for name, tris, _c in model.parts:
        if name.startswith(("OP.", "CK.")):       # painted openings (brief 52) are flat polygons
            continue
        assert_closed_outward(tris, f"{key}/{name}")


def test_triangle_budgets(built):
    key, P, model, _ = built
    assert 0 < model.triangles <= (BUDGET_TOWER if key in TOWERS else BUDGET[key])


def test_highest_point_is_height_m_above_the_floor(built):
    key, P, model, t = built
    top = max(m[..., 1].max() for _, m, _c in model.parts)
    assert top - model.base_y - model.floor == pytest.approx(P["height_m"], abs=0.01)
    assert model.max_h == pytest.approx(P["height_m"], abs=0.01)


def test_footprint_stays_in_the_outline_buffer(built):
    key, P, model, _ = built
    out = poly(P["outline"])
    zone = out.buffer(1.5)
    for name, tris, _c in model.parts:
        v = tris.reshape(-1, 3)
        assert shapely.contains_xy(zone, v[:, 0], -v[:, 2]).all(), f"{key}/{name}"


def test_the_walls_reach_the_lowest_ground_whatever_the_floor(built):
    """With a floor at 6.7 m the wall still starts at z_base - foot_m (spec 2.2: nothing floats, a plinth shows downhill)."""
    key, P, model, _ = built
    wall = [m for n, m, _c in model.parts if n == key_wall(key)][0]
    assert wall[..., 1].min() == pytest.approx(model.base_y - CFG["foot_m"], abs=1e-6)


def test_floor_values(built):
    key, P, model, t = built
    f = P.get("floor_m", 0.0)
    if f == "centroid":
        c = poly(P["outline"]).centroid
        low, _ = lm.building_base(poly(P["outline"]), t)
        assert model.floor == pytest.approx(float(t.height(c.x, c.y)) - low, abs=0.06)
    else:
        assert model.floor == f
    assert model.floor >= 0


def test_the_clock_tower_stands_on_a_level_floor_of_6_7_m(built):
    key, P, model, _ = built
    if key != "turnul_cu_ceas":
        pytest.skip("one model")
    assert model.floor == 6.7
    dial = [m for n, m, _c in model.parts if n.startswith("CK.") and n.endswith(".disc")]
    assert len(dial) == 2
    for m in dial:                                              # centre at 28.2 m above the floor
        assert (m[..., 1].min() + m[..., 1].max()) / 2 == pytest.approx(model.base_y + 6.7 + 28.2, abs=0.01)


def test_the_clock_tower_spire_leads_to_a_ball_at_64_m(built):
    key, P, model, _ = built
    if key != "turnul_cu_ceas":
        pytest.skip("one model")
    names = {n for n, _, _c in model.parts}
    assert {"CT14.ball", "CT14.post", "CT14.bar"} <= names
    assert len([n for n in names if n.startswith("CT15.") and n.endswith("spike")]) == 4
    assert len([n for n in names if n.startswith("CT17.")]) == 3
    assert model.max_h == pytest.approx(64.0)


PLACED = {
    "turnul_cu_ceas": [("CT6", -6.65, -2.35), ("CT15.0.drum", -9.65, 2.55), ("CT15.2.drum", -3.65, -7.25)],      # gallery; two turrets
    "biserica_din_deal": [("DE6", -17.9, 0.0), ("DE11", 15.4, -7.95), ("DE5", 28.0, -0.38)],                       # tower W, lean-to S, apse E
    "biserica_manastirii": [("MA7", 8.55, 6.95), ("MA6", 22.55, -3.82)],                                          # slim tower N of the choir; sacristy
}


def local_centre(model, key, part):
    P = CFG[key]
    out = poly(P["outline"])
    a = lm.check_guard(P["name"], out, poly(P["frame_part"]), P["expect"], CFG["guard"])
    c, ca, sa = out.centroid, np.cos(np.radians(a)), np.sin(np.radians(a))
    tris = next(m for n, m, _c in model.parts if n == part)
    e, n = tris[..., 0].ravel() - c.x, -tris[..., 2].ravel() - c.y
    u, v = e * ca + n * sa, -e * sa + n * ca
    return (u.min() + u.max()) / 2, (v.min() + v.max()) / 2


def test_known_parts_stand_where_the_spec_frame_puts_them(built):
    key, P, model, _ = built
    for part, u, v in PLACED.get(key, []):
        assert local_centre(model, key, part) == pytest.approx((u, v), abs=0.5), f"{key}/{part}"


# ---- guard

@pytest.mark.parametrize("key", KEYS)
def test_guard_fails_on_a_changed_outline(key):
    P = CFG[key]
    out, part = poly(P["outline"]), poly(P["frame_part"])
    lm.check_guard(P["name"], out, part, P["expect"], CFG["guard"])
    with pytest.raises(lm.LandmarkError, match="area"):
        lm.check_guard(P["name"], affinity.scale(out, 1.05, 1.05), part, P["expect"], CFG["guard"])
    turn = 25.0 if key in TOWERS else 3.0
    if P["expect"].get("axis_fold"):
        turn = 45.0          # a turn of 90 degrees is folded away; 45 is the farthest angle
    with pytest.raises(lm.LandmarkError, match="angle"):
        lm.check_guard(P["name"], out, affinity.rotate(part, turn, origin="centroid"), P["expect"], CFG["guard"])


def test_the_towers_carry_their_own_angle_tolerance():
    assert all(CFG[k]["expect"]["angle_tol_deg"] == 10 for k in TOWERS)
    assert "angle_tol_deg" not in CFG["turnul_cu_ceas"]["expect"]


# ---- the line anchor (the covered stairs)

def test_the_scara_follows_the_terrain_profile_and_stays_closed(scara):
    """Brief 22: every part is a closed, manifold solid (no zero-thickness ridge edge); the gallery is two low walls, a gable roof
    and posts, built on every second profile station."""
    P, model, t = scara
    for name, tris, _c in model.parts:
        if name.startswith(("OP.", "CK.")):       # painted openings (brief 52) are flat polygons
            continue
        assert_closed_outward(tris, f"scara/{name}")
    names = {n.split(".")[0] for n, _, _c in model.parts}
    assert names == {"SA1", "SA2", "SA3"}
    assert sum(1 for n, _, _c in model.parts if n.startswith("SA3")) == 12      # six stations, two sides
    assert model.triangles <= 300
    # the wall foot lies 1.0 m under the ground, the roof ridge 4.0 m over it, the posts reach the eave (2.4 m), at stations 0, 2, ... 10
    (x0, y0), (x1, y1) = line().coords[0], line().coords[-1]
    d = np.array([x1 - x0, y1 - y0]) / line().length
    wall = next(m for n, m, _c in model.parts if n == "SA1.left")
    roof = next(m for n, m, _c in model.parts if n == "SA2")
    post = np.concatenate([m for n, m, _c in model.parts if n.startswith("SA3")])
    along = lambda m: (m[..., 0] - x0) * d[0] + (-m[..., 2] - y0) * d[1]
    for i in range(0, 11, 2):
        u = line().length * i / 10
        ground = float(t.height(x0 + u * d[0], y0 + u * d[1]))
        near = wall[np.abs(along(wall) - u) < 0.01]
        assert near[:, 1].min() == pytest.approx(ground - 1.0, abs=0.01)
        near = roof[np.abs(along(roof) - u) < 0.01]
        assert near[:, 1].max() == pytest.approx(ground + 4.0, abs=0.01)
        near = post[np.abs(along(post) - u) < 0.2]
        assert near[:, 1].max() == pytest.approx(ground + 2.4, abs=0.01)


def test_the_scara_frame_starts_at_the_first_node_and_climbs(scara):
    P, model, t = scara
    assert model.base_y == pytest.approx(float(t.height(*line().coords[0])))
    top = max(m[..., 1].max() for _, m, _c in model.parts) - model.base_y
    assert top == pytest.approx(model.max_h)
    rise = 0.25 * (line().coords[0][0] - line().coords[-1][0])      # the test ground rises 0.25 m per metre to the west
    assert model.max_h == pytest.approx(rise + 4.0, abs=0.6)       # 4.0 m above the highest ground (the top of the stairs)


def test_the_scara_guard_stops_on_a_moved_or_turned_line():
    P = CFG["scara_acoperita"]
    lm.check_line_guard(P["name"], line(), P["expect"])
    with pytest.raises(lm.LandmarkError, match="length"):
        lm.check_line_guard(P["name"], LineString([line().coords[0], (line().coords[0][0] + 20, line().coords[0][1] - 55)]), P["expect"])
    longer = affinity.scale(line(), 1.05, 1.05, origin=line().coords[0])
    with pytest.raises(lm.LandmarkError, match="length"):
        lm.check_line_guard(P["name"], longer, P["expect"])
    with pytest.raises(lm.LandmarkError, match="bearing"):
        lm.check_line_guard(P["name"], affinity.rotate(line(), 3.0, origin=line().coords[0]), P["expect"])
    with pytest.raises(lm.LandmarkError, match="first node"):
        lm.check_line_guard(P["name"], affinity.translate(line(), 5.0, 0.0), P["expect"])


def test_the_angle_of_the_line_is_not_folded():
    """Spec 6.1: the direction matters. The reversed line (first node at the top) fails the bearing guard."""
    P = CFG["scara_acoperita"]
    rev = LineString(list(line().coords)[::-1])
    with pytest.raises(lm.LandmarkError, match="bearing"):
        lm.check_line_guard(P["name"], rev, {**P["expect"], "start": list(rev.coords[0])})


# ---- hook

def town_buildings():
    items = [(osm, poly(osm)) for osm in OUTLINES if osm != "way/19545147"]
    bs = [Building(fid=k, osm=osm, poly=p, tags={"building": "yes"}) for k, (osm, p) in enumerate(items, start=10)]
    bs.append(Building(fid=1, osm="way/1", poly=Polygon([(300, 300), (310, 300), (310, 310), (300, 310)]), tags={"building": "yes"}))
    return bs, items


def test_the_hook_builds_all_twelve_and_records_floor_and_line():
    bs, items = town_buildings()
    out = lm.apply_landmarks(YAML, bs, items, steep(), lines={"way/19545147": line()})
    by_osm = {b.osm: b for b in out}
    assert set(by_osm) == {"way/1", "way/19545147"} | {CFG[k]["outline"] for k in KEYS}
    for k in KEYS:
        b = by_osm[CFG[k]["outline"]]
        assert (b.kind, b.height_method, b.roof_shape) == ("landmark", "landmark_model", "landmark")
        assert b.height_m == CFG[k]["height_m"] and b.eave_m == CFG[k]["eave_m"]
        assert b.floor_m == (b.model.floor or None)
    assert by_osm["way/264048674"].floor_m == 6.7 and by_osm["way/264045160"].floor_m is None
    s = by_osm["way/19545147"]
    assert (s.kind, s.height_m, s.eave_m) == ("landmark", 4.0, 2.4)
    assert s.fid not in {b.fid for b in bs}                       # a new record: nothing is suppressed
    assert s.poly.area == pytest.approx(line().length * 3.5, rel=0.01)
    assert len(out) == len(bs) + 1                                # every other record stays: 12 replace 11, the line is added


def test_a_line_outside_the_scene_is_skipped_and_a_town_without_lines_builds():
    bs, items = town_buildings()
    out = lm.apply_landmarks(YAML, bs, items, steep(), lines={})
    assert "way/19545147" not in {b.osm for b in out}
    out = lm.apply_landmarks(YAML, bs, items, steep())
    assert "way/19545147" not in {b.osm for b in out}


# ---- floor_m (the extension)

def test_floor_of_reads_a_number_a_centroid_and_defaults_to_zero():
    t = steep()
    out = poly("way/264048674")
    low, _ = lm.building_base(out, t)
    assert lm.floor_of({}, out, t, low) == 0.0
    assert lm.floor_of({"floor_m": 6.7}, out, t, low) == 6.7
    c = out.centroid
    assert lm.floor_of({"floor_m": "centroid"}, out, t, low) == pytest.approx(float(t.height(c.x, c.y)) - low, abs=0.06)


def test_floor_lifts_the_model_and_keeps_the_foot():
    """The same model with and without a floor: every part above the foot is `floor_m` higher; the lowest vertex is unchanged."""
    t = steep()
    P0 = {**CFG, "turnul_croitorilor": {**CFG["turnul_croitorilor"]}}
    P6 = {**CFG, "turnul_croitorilor": {**CFG["turnul_croitorilor"], "floor_m": 5.0}}
    args = (poly("way/264045160"), poly("way/264045160"), t)
    m0 = lm.build_model("turnul_croitorilor", P0, *args)
    m6 = lm.build_model("turnul_croitorilor", P6, *args)
    roof0 = next(m for n, m, _c in m0.parts if n == "roof")
    roof6 = next(m for n, m, _c in m6.parts if n == "roof")
    assert (roof6[..., 1] - roof0[..., 1]).min() == pytest.approx(5.0)
    body0 = next(m for n, m, _c in m0.parts if n == "body")
    body6 = next(m for n, m, _c in m6.parts if n == "body")
    assert body6[..., 1].min() == pytest.approx(body0[..., 1].min())
    assert body6[..., 1].max() - body0[..., 1].max() == pytest.approx(5.0)
    assert m6.max_h == pytest.approx(m0.max_h)                    # heights are above the floor


def test_a_landmark_without_floor_m_is_not_lifted():
    t = steep()
    model = lm.build_model("turnul_cizmarilor", CFG, poly("way/223840501"), poly("way/223840501"), t)
    assert model.floor == 0.0


# ---- the wall tower

def tower(**over):
    P = {**CFG["turnul_franghierilor"], **over}
    return lm.build_model("turnul_franghierilor", {**CFG, "turnul_franghierilor": P}, poly(P["outline"]), poly(P["frame_part"]), terrain())


def test_one_function_serves_eight_entries():
    assert {CFG[k]["model"] for k in TOWERS} == {"wall_tower"}
    assert "turnul_franghierilor" not in lm.MODELS               # the YAML key is not a model name


@pytest.mark.parametrize("kind,extra", [("hip", {"ridge": 10.5}), ("pyramid", {"apex_h": 10.5}), ("cone", {"apex_h": 10.5}),
                                        ("cone_hull", {"apex_h": 10.5}), ("mono", {"ridge": 9.5, "high_side": "+v"})])
def test_every_roof_kind_is_closed_and_ends_at_its_height(kind, extra):
    P = {"body": {"h": 7.0, "color": "#CBBF9E"}, "roof": {"kind": kind, "eave": 7.0, "color": "#8E4C34", **extra},
         "height_m": extra.get("apex_h", extra.get("ridge")), "eave_m": 7.0}
    m = tower(**P)
    for name, tris, _c in m.parts:
        if name.startswith(("OP.", "CK.")):       # painted openings (brief 52) are flat polygons
            continue
        assert_closed_outward(tris, f"{kind}/{name}")
    assert m.max_h == pytest.approx(P["height_m"])


def test_the_mono_pitch_roof_is_high_over_the_chosen_edge():
    P = {"body": {"h": 7.0, "color": "#CBBF9E"}, "roof": {"kind": "mono", "eave": 7.0, "ridge": 9.5, "color": "#8E4C34", "high_side": "-v"},
         "height_m": 9.5}
    m = tower(**P)
    roof = next(t for n, t, _c in m.parts if n == "roof")
    # in scene metres the high edge sits on the -v side: its vertices are at the minimum v of the roof
    hi = roof[roof[..., 1] > m.base_y + 9.4]
    lo = roof[roof[..., 1] < m.base_y + 7.1]
    assert len(hi) and len(lo)
    c = poly("way/264050905").centroid
    a = lm.check_guard("t", poly("way/264050905"), poly("way/264050905"), CFG["turnul_franghierilor"]["expect"], CFG["guard"])
    ca, sa = np.cos(np.radians(a)), np.sin(np.radians(a))
    v = lambda p: -(p[:, 0] - c.x) * sa + (-p[:, 2] - c.y) * ca
    assert v(hi).mean() < v(lo).mean()


def test_the_corbelled_top_and_the_turrets_and_arches():
    cos = built_tower("turnul_cositorarilor")           # brief 22: a square corbelled top storey and a four-sided roof (was an octagon)
    assert {n for n, _, _c in cos.parts} == {"body", "corbel", "roof"} and cos.max_h == 25.0
    ciz = built_tower("turnul_cizmarilor")
    assert len([n for n, _, _c in ciz.parts if n.startswith("turret") and n.endswith(".roof")]) == 2
    cro = built_tower("turnul_croitorilor")
    assert len([n for n, _, _c in cro.parts if n.startswith("arch") and n.endswith(".spandrel")]) == 2
    coj = built_tower("turnul_cojocarilor")
    assert "corbel" in {n for n, _, _c in coj.parts}


def built_tower(key):
    P = CFG[key]
    return lm.build_model(key, CFG, poly(P["outline"]), poly(P["frame_part"]), steep())


def test_the_budget_of_the_layer():
    t = steep()
    total = 0
    for key in KEYS:
        P = CFG[key]
        total += lm.build_model(key, CFG, poly(P["outline"]), poly(P["frame_part"]), t).triangles
    total += lm.build_line_model("scara_acoperita", CFG, line(), t).triangles
    four = sum(lm.build_model(k, CFG, poly(CFG[k]["outline"]), poly(CFG[k]["frame_part"]), t).triangles for k in FOUR[:3])
    four += lm.build_line_model("scara_acoperita", CFG, line(), t).triangles
    assert four <= 2600 and total <= BUDGET_LAYER                  # spec 8: four landmarks 2,600; layer 10,000


# ---- plumbing: the OSM steps lines reach the hook

def test_split_features_keeps_steps_lines_for_landmarks():
    from pipeline.features import split_features
    xy = {1: (0.0, 0.0), 2: (10.0, 0.0), 3: (20.0, 5.0)}
    raw = {"polys": [], "ways": {7: ([1, 2], {"highway": "steps"}), 8: ([2, 3], {"highway": "residential"})},
           "xy": xy, "node_tags": {}, "line": lambda refs: LineString([xy[r] for r in refs])}
    out = split_features(raw, 100.0)
    assert list(out["lines"]) == ["way/7"] and out["lines"]["way/7"].length == 10.0
    assert len(out["plaza"]) == 1 and len(out["road"]) == 1       # the steps are still drawn as a path, as before
