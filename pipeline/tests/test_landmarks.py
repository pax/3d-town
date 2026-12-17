import json
from pathlib import Path

import numpy as np
import pytest
import shapely
from shapely import affinity
from shapely.geometry import Polygon
import trimesh

from pipeline import landmarks as lm
from pipeline.scene import Building, build_scene
from pipeline.terrain import Terrain

HERE = Path(__file__).parent
YAML = HERE.parents[1] / "towns/brasov/overrides/landmarks.yaml"
OUTLINES = json.loads((HERE / "landmark_outlines.json").read_text())
CFG = lm.load_landmarks(YAML)
KEYS = [k for k in lm.MODELS if k in CFG]       # the Brasov landmarks (the Sighisoara ones have their own file)
NEW = KEYS[2:]
BUDGET = 5000                  # one landmark (spec 1.3)
BUDGET_NEW = 1500              # one new landmark (brief 12)
BUDGET_PART3 = {"biserica_petru_pavel": 600, "biserica_adormirea": 450, "casa_parohiala": 200}      # spec 21, brief 22
BUDGET_ALL = 6000              # the Brasov landmarks together (spec 7.5, spec 21)
BUDGET_LAYER = 10000
WALL = {"casa_sfatului": "C1", "biserica_neagra": "B1", "turnul_alb": "AL1", "turnul_negru": "NG1",
        "poarta_ecaterinei": "EC1", "bastionul_tesatorilor": "TS1", "biserica_sf_nicolae": "NI1", "poarta_schei": "SC1",
        "biserica_petru_pavel": "PP1", "biserica_adormirea": "AD1", "casa_parohiala": "body"}


def poly(osm):
    return Polygon(OUTLINES[osm]["ring"])


def terrain():
    n = 100
    ax = -1000 + 20 * np.arange(n + 1)
    X, _ = np.meshgrid(ax, ax)
    return Terrain(1000, 20, 600 + 0.03 * X, 600.0)


def mesh_of(tris):
    t = np.asarray(tris).reshape(-1, 3)
    m = trimesh.Trimesh(vertices=t, faces=np.arange(len(t)).reshape(-1, 3), process=False)
    m.merge_vertices()
    return m


def assert_closed_outward(tris, name=""):
    m = mesh_of(tris)
    assert m.is_watertight, f"{name}: not watertight"
    assert m.is_winding_consistent, f"{name}: inconsistent winding"
    assert m.volume > 0, f"{name}: normals point inward"


@pytest.fixture(scope="module", params=KEYS)
def built(request):
    P = CFG[request.param]
    model = lm.build_model(request.param, CFG, poly(P["outline"]), poly(P["frame_part"]), terrain())
    return request.param, P, model


# ---- primitives

PRIMS = {
    "prism": lambda: lm.prism([(0, 0), (4, 0), (4, 3), (1, 5), (0, 3)], 0, 2),
    "prism_hole": lambda: lm.prism(Polygon([(0, 0), (10, 0), (10, 10), (0, 10)], [[(3, 3), (3, 7), (7, 7), (7, 3)]]), 1, 3),
    "box": lambda: lm.box(0, 2, 0, 3, 0, 4),
    "frustum": lambda: lm.frustum([(0, 0), (4, 0), (4, 4), (0, 4)], 0, [(1, 1), (3, 1), (3, 3), (1, 3)], 5),
    "frustum_squinch": lambda: lm.frustum(*lm._rect_to_octagon((0, 10, 0, 10), (5, 5), 3)[:1], 0, lm._rect_to_octagon((0, 10, 0, 10), (5, 5), 3)[1], 4),
    "hip_u": lambda: lm.hip_roof((0, 20, 0, 8), 5, 9),
    "hip_v": lambda: lm.hip_roof((0, 8, 0, 20), 5, 9),
    "gable_u": lambda: lm.gable_roof((0, 20, 0, 8), 5, 9, "u"),
    "gable_v": lambda: lm.gable_roof((0, 8, 0, 20), 5, 9, "v"),
    "cone": lambda: lm.cone([(0, 0), (4, 0), (4, 4), (0, 4)], 0, (2, 2), 6),
    "cone_arc": lambda: lm.cone([(0, -3), (3, -2), (4, 0), (3, 2), (0, 3)], 0, (0, 0), 5),
    "octagon_prism": lambda: lm.prism(lm.octagon(1, 2, 3), 0, 4),
    "slab": lambda: lm.slab([(0, 0), (6, 0), (6, 3), (3, 5), (0, 3)], 1, 2),
    "panel": lambda: lm.panel(("v", -5.0, -1), (0, 3, 2, 5), 0.0, 0.05),
    "loft": lambda: lm.loft(LOFT_RINGS),
}
SQ = [(0, 0), (10, 0), (10, 10), (0, 10)]
IN = [(3, 3), (7, 3), (7, 7), (3, 7)]
LOFT_RINGS = [(SQ, 13.0), (IN, 9.5), (SQ, 9.5)]       # the ring roof of Bastionul Tesatorilor


@pytest.mark.parametrize("name", PRIMS)
def test_primitive_is_closed_with_outward_normals(name):
    assert_closed_outward(PRIMS[name](), name)


def test_octagon_vertex_at_22_5_degrees():
    o = lm.octagon(0, 0, 2.0)
    assert len(o) == 8
    assert np.degrees(np.arctan2(o[0, 1], o[0, 0])) == pytest.approx(22.5)
    assert np.allclose(np.linalg.norm(o, axis=1), 2.0)


def test_hip_roof_ridge_and_pitch():
    m = lm.hip_roof((-11.89, 11.89, -7.91, 9.41), 14.5, 21.0)
    ridge = m[m[..., 2] > 20.9][:, :2]
    assert ridge[:, 0].min() == pytest.approx(-3.23, abs=0.01) and ridge[:, 0].max() == pytest.approx(3.23, abs=0.01)
    assert np.allclose(ridge[:, 1], 0.75)


# ---- models

def test_models_are_closed_in_the_scene_frame(built):
    key, P, model = built
    for name, tris, _ in model.parts:
        if name.startswith(("OP.", "CK.")):       # painted openings are flat polygons (brief 52), not solids
            continue
        assert_closed_outward(tris, f"{key}/{name}")


def test_openings_are_flat_and_face_outwards(built):
    """Brief 52: every opening triangle is vertical, and the model has no opening below the wall foot or above its own top."""
    key, P, model = built
    ops = [(n, t) for n, t, _ in model.parts if n.startswith(("OP.", "CK."))]
    assert bool(ops) == bool(P.get("openings") or P.get("clocks"))
    for n, t in ops:
        nrm = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
        assert np.abs(nrm[:, 1]).max() < 1e-6 * np.abs(nrm).max(), f"{key}/{n}: not vertical"
        assert t[..., 1].min() >= model.base_y - 0.01


def test_triangle_budget(built):
    key, P, model = built
    assert 0 < model.triangles <= BUDGET_PART3.get(key, BUDGET_NEW if key in NEW else BUDGET)


def test_triangle_budget_of_the_eight_and_of_the_layer():
    total = 0
    for key in KEYS:
        P = CFG[key]
        total += lm.build_model(key, CFG, poly(P["outline"]), poly(P["frame_part"]), terrain()).triangles
    assert total <= BUDGET_ALL <= BUDGET_LAYER


def test_highest_point_is_height_m(built):
    key, P, model = built
    top = max(m[..., 1].max() for _, m, _ in model.parts) - model.base_y
    assert top == pytest.approx(P["height_m"], abs=0.01)
    assert model.max_h == pytest.approx(P["height_m"], abs=0.01)


def test_footprint_stays_in_outline_buffer(built):
    key, P, model = built
    out = poly(P["outline"])
    near, wide = out.buffer(1.5), out.buffer(2.5)        # buttresses stand 1.8 to 2.0 m outside the wall
    for name, tris, _ in model.parts:
        v = tris.reshape(-1, 3)
        # buttresses and bartizans stand 1.2 to 2.0 m out; the E and N parts of Sf. Nicolae reach 1.0 to 1.6 m past the
        # rounded OSM outline (spec 13.2 as written). The clock tower stands inside the 1.5 m zone since spec 17.2.
        zone = wide if name.startswith(("B6", "B8", "AL4", "AL5", "NI3", "NI4")) else near
        assert shapely.contains_xy(zone, v[:, 0], -v[:, 2]).all(), name


def test_wall_foot_is_below_the_lowest_terrain(built):
    key, P, model = built
    wall = [m for n, m, _ in model.parts if n == WALL[key]][0]
    assert wall[..., 1].min() == pytest.approx(model.base_y - CFG["foot_m"], abs=1e-6)


def test_model_sits_on_the_outline_centre(built):
    key, P, model = built
    c = poly(P["outline"]).centroid
    xs = np.concatenate([m[..., 0].ravel() for _, m, _ in model.parts])
    assert abs((xs.min() + xs.max()) / 2 - c.x) < 25 and xs.min() < c.x < xs.max()
    assert tuple(np.round([c.x, c.y], 2)) == pytest.approx(tuple(P["expect"]["centroid"]), abs=0.01)


# ---- guard

@pytest.mark.parametrize("key", KEYS)
def test_guard_fails_on_a_changed_outline(key):
    P = CFG[key]
    out, part = poly(P["outline"]), poly(P["frame_part"])
    lm.check_guard(P["name"], out, part, P["expect"], CFG["guard"])             # passes on the live numbers
    with pytest.raises(lm.LandmarkError, match="area"):
        lm.check_guard(P["name"], affinity.scale(out, 1.05, 1.05), part, P["expect"], CFG["guard"])
    with pytest.raises(lm.LandmarkError, match="angle"):
        lm.check_guard(P["name"], out, affinity.rotate(part, 3.0, origin="centroid"), P["expect"], CFG["guard"])


# ---- hook

def town_buildings():
    items = [(osm, poly(osm)) for osm in OUTLINES]
    bs = []
    for k, (osm, p) in enumerate(items, start=10):
        bs.append(Building(fid=k, osm=osm, poly=p, tags=OUTLINES[osm]["tags"]))
    far = Polygon([(100, 100), (110, 100), (110, 110), (100, 110)])
    bs.append(Building(fid=1, osm="way/1", poly=far, tags={"building": "yes"}))
    # an unlisted part inside the Black Church outline: the general rule removes it
    rp = poly("way/866090450").representative_point()
    bs.append(Building(fid=2, osm="way/2", poly=rp.buffer(1.0), tags={"building:part": "yes"}))
    return bs, items


def test_hook_suppresses_parts_and_writes_the_landmarks_layer():
    bs, items = town_buildings()
    out = lm.apply_landmarks(YAML, bs, items, terrain())
    by_osm = {b.osm: b for b in out}
    assert set(by_osm) == {"way/1"} | {CFG[k]["outline"] for k in KEYS}
    for key in KEYS:
        b = by_osm[CFG[key]["outline"]]
        assert (b.kind, b.height_method, b.roof_shape) == ("landmark", "landmark_model", "landmark")
        assert b.height_source == {"dataset": "docs/specs/landmarks.md", "id": key}
        assert b.height_m == CFG[key]["height_m"] and b.eave_m == CFG[key]["eave_m"]
    layers, _ = build_scene(out, terrain(), [], [], 1)
    assert 2 not in {b.fid for b in out}                  # the unlisted part, removed by the general rule
    for layer in ("walls", "roofs"):
        fids = set(layers[layer][3].astype(int))
        assert fids == {1}, f"{layer} holds {fids}"
    lf = layers["landmarks"][3].astype(int)
    assert set(lf) == {by_osm[CFG[k]["outline"]].fid for k in KEYS}
    v, f, c, _ = layers["landmarks"]
    assert len(f) == sum(b.model.triangles for b in out if b.model) and c.shape == (len(v), 4)


def test_every_suppressed_object_is_absent_from_the_other_layers():
    bs, items = town_buildings()
    out = lm.apply_landmarks(YAML, bs, items, terrain())
    left = {b.osm for b in out if b.model is None}
    assert left == {"way/1"}
    for key in KEYS:
        assert not set(CFG[key]["suppress"]) & left
    assert "way/1552524394" in CFG["biserica_neagra"]["suppress"]


def test_hook_without_a_landmarks_file_changes_nothing(tmp_path):
    bs, items = town_buildings()
    out = lm.apply_landmarks(tmp_path / "landmarks.yaml", bs, items, terrain())
    assert out == bs


def test_hook_fails_when_osm_changed():
    bs, items = town_buildings()
    items = [(o, affinity.scale(p, 1.1, 1.1) if o == "way/287371398" else p) for o, p in items]
    with pytest.raises(lm.LandmarkError):
        lm.apply_landmarks(YAML, bs, items, terrain())


# ---- Part 2 rules and primitives

def area2(t, cols):
    a, b, c = t[0][cols], t[1][cols], t[2][cols]
    return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])


def covers(tris, x, y):
    """True when some triangle of the mesh covers the point (x, y) seen from above."""
    from shapely import contains_xy
    return any(contains_xy(Polygon(t[:, :2]), x, y) for t in tris if abs(area2(t, [0, 1])) > 1e-9)


def test_loft_is_a_tube_with_an_open_courtyard():
    m = lm.loft(LOFT_RINGS)
    assert_closed_outward(m, "loft")
    assert len(m) == 3 * 4 * 2
    assert not covers(m, 5.0, 5.0)                     # nothing covers the middle of the courtyard
    assert covers(m, 1.5, 5.0)
    assert m[..., 2].max() == 13.0 and m[..., 2].min() == 9.5


def test_arch_has_a_round_head_and_stands_in_front_of_the_panel():
    parts = lm.Parts()
    lm.arch(parts, "A", ("v", -4.0, -1), 1.0, 4.0, 2.0, "#000000", "#ffffff", offset=0.1)
    names = {n: m for n, m, _ in parts.items}
    assert set(names) == {"A.dark", "A.spandrel"}
    for m in names.values():
        assert_closed_outward(m)
    sp = names["A.spandrel"]
    assert sp[..., 2].max() == pytest.approx(2.0 + 1.5 + 0.3)                    # default top = crown + 0.3
    assert sp[..., 1].min() == pytest.approx(-4.0 - 0.2) and sp[..., 1].max() == pytest.approx(-4.0 + 0.02)
    assert names["A.dark"][..., 2].max() == pytest.approx(3.5)                   # the panel reaches the crown
    assert names["A.dark"][..., 1].min() == pytest.approx(-4.0 - 0.15)           # spandrel stands 0.05 m in front
    pts = sp[..., [0, 2]].reshape(-1, 2)
    arc = pts[(pts[:, 1] > 2.0 + 1e-9) & (pts[:, 1] < 3.5 + 1e-9) & (np.abs(pts[:, 0] - 1.0) > 1e-9) & (np.abs(pts[:, 0] - 4.0) > 1e-9)]
    assert len(arc) > 0 and np.allclose(np.hypot(arc[:, 0] - 2.5, arc[:, 1] - 2.0), 1.5)
    assert len(sp) < 60


def test_arch_on_a_u_face_runs_along_v():
    parts = lm.Parts()
    lm.arch(parts, "A", ("u", 5.0, 1), -1.0, 1.0, 2.0, "#000000", "#ffffff")
    for _, m, _ in parts.items:
        assert_closed_outward(m)
        assert m[..., 1].min() >= -1.0 - 1e-9 and m[..., 1].max() <= 1.0 + 1e-9
        assert m[..., 0].min() >= 5.0 - 0.02 - 1e-9


@pytest.mark.parametrize("key", ["turnul_negru", "poarta_ecaterinei", "bastionul_tesatorilor"])
def test_axis_fold_survives_a_swap_of_the_long_side(key):
    P = CFG[key]
    out, part = poly(P["outline"]), poly(P["frame_part"])
    a = lm.check_guard(P["name"], out, part, P["expect"], CFG["guard"])
    assert a == pytest.approx(P["expect"]["angle_deg"], abs=1.0)
    for k in (1, -1, 2):          # the long side swapped: the raw angle lies 90 degrees (or 180) away from the spec
        e = {**P["expect"], "angle_deg": P["expect"]["angle_deg"] + 90 * k}
        got = lm.check_guard(P["name"], out, part, e, CFG["guard"])
        assert abs((got - e["angle_deg"] + 180) % 360 - 180) < 1.0
    plain = {k: v for k, v in P["expect"].items() if k != "axis_fold"}
    with pytest.raises(lm.LandmarkError, match="angle"):        # without the key, a 90 degree jump stops the build
        lm.check_guard(P["name"], out, part, {**plain, "angle_deg": plain["angle_deg"] + 90}, CFG["guard"])


def to_uv(out, a):
    c = out.centroid
    ca, sa = np.cos(np.radians(a)), np.sin(np.radians(a))
    return Polygon([((x - c.x) * ca + (y - c.y) * sa, -(x - c.x) * sa + (y - c.y) * ca) for x, y in out.exterior.coords])


def test_the_rings_of_the_yaml_follow_the_live_outlines():
    for key in ("turnul_negru", "turnul_alb"):
        P = CFG[key]
        out = poly(P["outline"])
        uv = to_uv(out, lm.check_guard(P["name"], out, out, P["expect"], CFG["guard"]))
        if key == "turnul_negru":
            assert uv.hausdorff_distance(Polygon(P["ring"])) < 0.1
        else:
            assert uv.contains(Polygon(P["inset_ring"]))
    R = CFG["bastionul_tesatorilor"]["rings"]
    assert all(len(r) == 11 for r in R.values())
    assert Polygon(R["S"]).contains(Polygon(R["M"])) and Polygon(R["M"]).contains(Polygon(R["C77"])) \
        and Polygon(R["C77"]).contains(Polygon(R["C"]))


def courtyard_cover(cfg, above_m=1.0):
    """Names of the bastion parts that cover the middle of the courtyard seen from above. A triangle counts when every
    vertex lies more than `above_m` above the base: the wall feet and the downward caps at the foot stay out."""
    P = cfg["bastionul_tesatorilor"]
    model = lm.build_model("bastionul_tesatorilor", cfg, poly(P["outline"]), poly(P["frame_part"]), terrain())
    a = np.radians(P["expect"]["angle_deg"])
    cx, cy = P["expect"]["centroid"]
    uc, vc = Polygon(P["rings"]["C"]).centroid.coords[0]                    # courtyard centre in the local frame
    x, y = cx + uc * np.cos(a) - vc * np.sin(a), cy + uc * np.sin(a) + vc * np.cos(a)
    out = []
    for name, tris, _ in model.parts:
        high = [t[:, [0, 2]] * [1, -1] for t, ok in zip(tris, (tris[..., 1] - model.base_y > above_m).all(axis=1)) if ok]
        if covers([np.c_[t, np.zeros(3)] for t in high], x, y):
            out.append(name)
    return out


def test_bastion_courtyard_stays_open():
    P = CFG["bastionul_tesatorilor"]
    assert courtyard_cover(CFG) == [], "a part covers the courtyard"
    for name, T in P["towers"].items():                                      # plain YAML corners (unverified layout)
        assert len(T["corner"]) == 2 and T["apex_h"] > T["h"] > P["eave_m"] and T["wall_color"]


def test_the_courtyard_test_fails_on_a_closed_courtyard():
    """M1 of the review of 2026-12-11: the old test looked only above 9.6 m and passed on the spec-literal closed model,
    whose caps lie at 7.0 and 8.2 m. The test must see them."""
    closed = {**CFG, "bastionul_tesatorilor": {**CFG["bastionul_tesatorilor"], "open_courtyard": False}}
    assert {"TS1", "TS2"} <= set(courtyard_cover(closed))


# ---- L6: the model stands in the frame of the spec (not mirrored, not turned by 90 degrees)

# (part, local u, local v): the middle of the part, in the frame of spec 1.1 (u along the long side, v to the left)
PLACED = {
    "casa_sfatului": [("T7.ball", 2.575, 7.905)],                       # the lantern, behind the wing (v > 0)
    "biserica_neagra": [("W6", -31.60, -7.60)],                         # the spire, west end and south of the axis
    "turnul_alb": [("AL5.0.wall", 0.0, -4.15), ("AL4.1.wall", 0.06, 5.53)],       # town-side bartizan -v, hill side +v
    "poarta_ecaterinei": [("EC2", 0.0, -4.72)],                          # the rusticated base stands on the west face (-v)
    "bastionul_tesatorilor": [("TS.S.roof", -19.68, -2.62), ("TS.E.roof", 16.1, -9.7)],
    "biserica_sf_nicolae": [("NI10.cone", -15.6, 2.5), ("NI13.roof", 20.2, 0.05)],     # the main spire north of the axis; the apse east
    "poarta_schei": [("SC4.0.0.dark", 0.2, -4.5), ("SC4.1.0.dark", 0.2, 4.55)],
    "biserica_petru_pavel": [("PP9", 20.30, -0.02), ("PP7", -12.625, 8.92), ("PP8", -12.16, -9.06)],   # tower at the street end; lean-tos N and S
    "biserica_adormirea": [("AD5", -12.695, 0.195), ("AD4", 6.5, 0.3)],                              # tower at the SW end; the transept roof
}


def local_centre(model, key, part):
    """Bounding box centre (u, v) of one part of the built model, back in the local frame."""
    P = CFG[key]
    out = poly(P["outline"])
    a = lm.check_guard(P["name"], out, poly(P["frame_part"]), P["expect"], CFG["guard"])
    c, ca, sa = out.centroid, np.cos(np.radians(a)), np.sin(np.radians(a))
    tris = next(m for n, m, _ in model.parts if n == part)
    e, n = tris[..., 0].ravel() - c.x, -tris[..., 2].ravel() - c.y
    u, v = e * ca + n * sa, -e * sa + n * ca
    return (u.min() + u.max()) / 2, (v.min() + v.max()) / 2


def test_a_known_part_stands_where_the_spec_frame_puts_it(built):
    key, P, model = built
    for part, u, v in PLACED.get(key, []):
        got = local_centre(model, key, part)
        assert got == pytest.approx((u, v), abs=0.35), f"{key}/{part}: {got}"


def test_the_black_tower_keeps_the_corner_of_its_measured_ring(built):
    key, P, model = built
    if key != "turnul_negru":
        pytest.skip("one model")
    out = poly(P["outline"])
    a = lm.check_guard(P["name"], out, out, P["expect"], CFG["guard"])
    c, ca, sa = out.centroid, np.cos(np.radians(a)), np.sin(np.radians(a))
    tris = next(m for n, m, _ in model.parts if n == "NG1")
    foot = tris[tris[..., 1] < model.base_y + 0.01].reshape(-1, 3)
    e, n = foot[:, 0] - c.x, -foot[:, 2] - c.y
    uv = np.column_stack([e * ca + n * sa, -e * sa + n * ca])
    for corner in P["ring"]:                      # the ring is not symmetric: a mirrored or turned model misses a corner
        assert np.min(np.hypot(*(uv - corner).T)) < 0.2, corner


# ---- amendments of spec 17 (review of 2026-12-11)

def bastion(**over):
    P = {**CFG["bastionul_tesatorilor"], **over}
    cfg = {**CFG, "bastionul_tesatorilor": P}
    return lm.build_model("bastionul_tesatorilor", cfg, poly(P["outline"]), poly(P["frame_part"]), terrain())


def part(model, name):
    return next(m for n, m, _ in model.parts if n == name)


def test_bastion_rise_zero_equals_no_rise_key():
    P = CFG["bastionul_tesatorilor"]
    a, b = bastion(rise=[0] * 11), bastion(rise=None)
    assert [n for n, _, _ in a.parts] == [n for n, _, _ in b.parts]
    for (n, ma, _), (_, mb, _) in zip(a.parts, b.parts):
        assert np.array_equal(ma, mb), n
    assert len(P["rise"]) == 11 and P["rise"][0] == 4.0 and sum(P["rise"][1:]) == 0


def test_bastion_rise_lifts_the_walls_and_the_ring_roof_at_the_east_corner_and_stays_open():
    P = CFG["bastionul_tesatorilor"]
    flat, risen = bastion(rise=[0] * 11), bastion()
    base = risen.base_y
    assert part(risen, "TS3")[..., 1].max() - base == pytest.approx(9.5 + 4.0)
    assert part(risen, "TS5")[..., 1].max() - base == pytest.approx(P["TS5"]["h_outer"] + 4.0)
    assert part(flat, "TS5")[..., 1].max() - base == pytest.approx(P["TS5"]["h_outer"])
    assert courtyard_cover(CFG) == []                       # the courtyard stays open with the rise
    # the E tower stands above the raised eave (17.0 m at its corner); the highest point stays 23.0 m
    assert P["towers"]["E"]["h"] > P["TS5"]["h_outer"] + P["rise"][0] and risen.max_h == pytest.approx(23.0)


def test_bastion_ring_roof_has_an_outer_slope_and_no_vertical_band():
    risen = bastion()
    roof = part(risen, "TS5")
    n = np.cross(roof[:, 1] - roof[:, 0], roof[:, 2] - roof[:, 0])
    n /= np.linalg.norm(n, axis=1, keepdims=True)
    vertical = np.abs(n[:, 1]) < 1e-6
    # every sloped face of the roof leans: the only vertical faces would be a band, and there are none
    assert not vertical.any()
    flat = bastion(TS5={**CFG["bastionul_tesatorilor"]["TS5"], "ridge_t": 0.0}, rise=[0] * 11)
    assert (np.abs(np.cross(part(flat, "TS5")[:, 1] - part(flat, "TS5")[:, 0], part(flat, "TS5")[:, 2] - part(flat, "TS5")[:, 0])[:, 1]) < 1e-9).any()


def test_the_towers_stand_proud_of_the_walls_and_the_clock_tower_of_casa_sfatului_clears_the_main_wall():
    T = CFG["bastionul_tesatorilor"]["towers"]
    # N tower face 0.1 m in front of the OSM projection (u 18.94): d reaches 7.28 from 11.76 (L4)
    assert T["N"]["corner"][0] + T["N"]["d"][1] == pytest.approx(19.04)
    c = CFG["casa_sfatului"]
    assert c["T1"]["v"][1] - c["C1"]["v"][1] >= 0.03 - 1e-9          # L3: the tower face 3 cm in front of the wall


def test_the_catherine_gate_turrets_stand_free_of_the_main_roof():
    """L10: no triangle of the main roof (EC5) lies inside a turret body: the roof is narrower than the inner turret edge."""
    P = CFG["poarta_ecaterinei"]
    inner = min(abs(c[0]) for c in P["EC8"]["centres"]) - P["EC8"]["r"]
    model = lm.build_model("poarta_ecaterinei", CFG, poly(P["outline"]), poly(P["frame_part"]), terrain())
    top = max(m[..., 2].max() for n, m, _ in model.local.items if n == "EC5")
    assert P["EC5"]["base"] / 2 <= inner + 0.25 and top >= P["EC8"]["h"][1]
    for n, m, _ in model.local.items:
        if n == "EC5":
            r = np.abs(m[..., :2]).max()                          # half the widest square of the main roof stage
            assert r <= P["EC5"]["base"] / 2 + 0.02            # the centre is (0, -0.01)


def test_the_clock_tower_of_sf_nicolae_stands_inside_the_outline():
    """17.2: NI5 to NI7 moved 1.2 m east, so that the box lies inside the 1.5 m zone of the outline."""
    P = CFG["biserica_sf_nicolae"]
    assert P["NI5"]["u"] == [-23.1, -18.1] and P["NI6"]["centre"] == [-20.6, 0.0]
    assert P["NI7"]["faces"][0]["coord"] == -23.1 and P["NI7"]["faces"][1]["along"] == -20.6


# ---- the BRASOV sign (brief 16) ----------------------------------------------------------------------------------

SIGN = {"node": "node/1", "name": "Litere", "text": "BRAȘOV", "facing": [0.0, 0.0], "letter_h": 5.0, "letter_w": 0.7,
        "gap": 0.35, "stroke": 0.2, "letter_depth": 0.6, "lift": 1.2, "post": 0.3, "colour": "#F4F2EC",
        "frame_colour": "#55575A"}


def test_the_sign_is_closed_faces_the_town_and_stands_on_its_node():
    t = terrain()
    model, foot = lm.sign_model(SIGN, t, (0.0, 600.0))        # the town is at the origin, south of the sign
    for name, tris, _ in model.parts:
        assert_closed_outward(tris, name)
    assert 6.0 < model.max_h < 7.5                            # lift + letter height + a little for the ground slope
    assert foot.distance(shapely.Point(0.0, 600.0)) < 0.5
    assert foot.bounds[2] - foot.bounds[0] > 25 and foot.bounds[3] - foot.bounds[1] < 1.0   # a long thin row along x
    names = {n.split(".")[0] for n, _, _ in model.parts}
    assert {"L0", "L5", "beam", "post0"} <= names


def test_the_reader_of_the_sign_reads_from_west_to_east_when_the_sign_faces_south():
    model, _ = lm.sign_model(SIGN, terrain(), (0.0, 600.0))
    mean_east = lambda p: np.mean([m[..., 0].mean() for n, m, _ in model.parts if n.startswith(p + ".")])
    assert mean_east("L0") < mean_east("L5")                  # B is west of V for a reader in the south, who looks north


def test_a_town_without_the_sign_key_builds_as_before(tmp_path):
    f = tmp_path / "l.yaml"
    f.write_text("{}\n")
    assert lm.add_sign(f, [], {}, terrain()) == []


# ---- Part 3 (brief 18): the wedge roof of the lean-tos

@pytest.mark.parametrize("side", ["-v", "+v", "-u", "+u"])
def test_wedge_is_closed_and_ends_in_a_wall_over_the_chosen_edge(side):
    m = lm._wedge((0, 10, 0, 6), 9.3, 12.6, side)
    assert_closed_outward(m, side)
    high = m[..., 2] > 12.5
    axis, coord = {"-v": (1, 0.0), "+v": (1, 6.0), "-u": (0, 0.0), "+u": (0, 10.0)}[side]
    assert high.any() and np.allclose(m[high][:, axis], coord)


# ---- the sign letters (brief 18): six distinct shapes

def _glyph(ch):
    return sorted(shapely.Polygon(s if not isinstance(s, Polygon) else s.exterior).wkt for s in lm._letter_shapes(ch, 0.78, 0.17))


def test_the_six_letters_have_six_different_shapes_and_the_marks_are_there():
    glyphs = {ch: _glyph(ch) for ch in "BRAȘOV"}
    assert len({tuple(g) for g in glyphs.values()}) == 6
    assert _glyph("Ș") != _glyph("S")
    below = [s for s in lm._letter_shapes("Ș", 0.78, 0.17) if shapely.Polygon(s).bounds[1] < -0.05]
    assert len(below) == 1                                         # the cedilla stands under the baseline
    leg = lm._letter_shapes("R", 0.78, 0.17)[2]                    # the diagonal leg: a parallelogram, not a rectangle
    assert len({round(x, 3) for x, _ in leg}) == 4
    a = lm._letter_shapes("A", 0.78, 0.17)
    assert len(a) == 3 and min(p[1] for p in a[2]) > 0.1           # two legs meeting at the top, and a crossbar above the feet
    with pytest.raises(ValueError):
        lm._letter_shapes("X", 0.78, 0.17)


def test_the_letters_lean_back_and_stay_closed():
    base = lm.sign_model(SIGN, terrain(), (0.0, 600.0))[0]
    lean = lm.sign_model({**SIGN, "lean_deg": 30}, terrain(), (0.0, 600.0))[0]
    assert lean.max_h == pytest.approx(base.max_h)                  # a shear keeps every height
    for name, tris, _ in lean.parts:
        assert_closed_outward(tris, name)
    b = [m for n, m, _ in base.parts if n == "L0.B.0"][0]
    l = [m for n, m, _ in lean.parts if n == "L0.B.0"][0]
    # the sign faces south (the reader looks north): scene z = -north, so the top moves to smaller z by 5 m * tan 30 = 2.9 m
    assert (b[..., 2].mean() - l[..., 2].mean()) == pytest.approx(2.9 / 2, abs=0.3)


def test_the_bastion_towers_stand_inside_the_outline_on_the_ring():
    """Brief 20: the scan puts the tall tower on the W/SW arc and the E tower 5 m further north. Each roof stays inside the
    outline (ring S) and outside the courtyard (ring C)."""
    R = CFG["bastionul_tesatorilor"]["rings"]
    model = lm.build_model("bastionul_tesatorilor", CFG, poly(CFG["bastionul_tesatorilor"]["outline"]),
                           poly(CFG["bastionul_tesatorilor"]["frame_part"]), terrain())
    for name in ("TS.S.roof", "TS.E.roof"):
        pts = np.concatenate([m[..., :2].reshape(-1, 2) for n, m, _ in model.local.items if n == name])
        hull = shapely.MultiPoint(pts).convex_hull
        assert Polygon(R["S"]).buffer(0.15).contains(hull), name      # the E roof stood 0.1 m over the simplified ring S in the spec too
        assert not Polygon(R["C"]).intersects(hull), name


def test_casa_sfatului_top_is_49_m_and_the_tower_head_keeps_its_order():
    """Brief 20: the scan gives 48.65 m +-1.6, Wikidata 49 m. Cornice (T1, T2) at 36.5 m, where the scan puts the roof eave; above it: roof, lantern, onion, spire."""
    P = CFG["casa_sfatului"]
    assert P["height_m"] == 49.0 and P["T1"]["h"][1] == 36.5 and P["T2"]["h"] == [36.5, 37.0]
    assert P["T3"]["h"][0] == 37.0 and P["T3"]["h"][1] == P["T5"]["h"][0] and P["T5"]["h"][1] == P["T6"]["stack"][0][1]
    assert P["T6"]["stack"][-1][1] == P["T7"]["h"][0] and P["T7"]["h"][1] == 49.0
    assert P["T4"]["h"][1] <= P["T3"]["h"][1]


def test_the_letters_of_the_sign_go_to_the_unlit_layer_and_the_rest_stays_lit():
    """Contract v2.4: `Model.arrays(unlit=True)` holds the letters, `unlit=False` the posts and the beam; no other landmark has unlit parts."""
    model, _ = lm.sign_model(SIGN, terrain(), (0.0, 600.0))
    lit, unlit, everything = model.arrays(unlit=False), model.arrays(unlit=True), model.arrays()
    assert model.has_unlit and len(lit[1]) + len(unlit[1]) == len(everything[1])
    assert len(unlit[1]) == sum(len(m) for n, m, _ in model.parts if n.startswith("L"))
    assert (unlit[2] == (0xF4, 0xF2, 0xEC)).all() and not (lit[2] == (0xF4, 0xF2, 0xEC)).all()      # letter colour; grey posts
    other = lm.build_model("turnul_negru", CFG, poly(CFG["turnul_negru"]["outline"]), poly(CFG["turnul_negru"]["frame_part"]), terrain())
    assert not other.has_unlit and len(other.arrays(unlit=False)[1]) == len(other.arrays()[1]) and other.arrays(unlit=True) is None
