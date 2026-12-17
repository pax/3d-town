"""Landmarks of Cluj, Iasi and Timisoara (brief 32): the `ngon` primitive, a relation as outline, a group parent as outline,
and the four models of docs/specs/landmarks-new-towns.md."""
import json
from pathlib import Path

import numpy as np
import pytest
from shapely import affinity, contains_xy
from shapely.geometry import Polygon

from pipeline import landmarks as lm
from pipeline.scene import Building
from pipeline.terrain import Terrain

from test_landmarks import assert_closed_outward
from test_landmarks_sighisoara import steep

HERE = Path(__file__).parent
OUTLINES = json.loads((HERE / "landmark_outlines_new.json").read_text())
TOWNS = {"cluj": ["sf_mihail", "catedrala_ortodoxa_cluj"], "iasi": ["sf_maria_regina"], "timisoara": ["domul_timisoara"]}
CFGS = {t: lm.load_landmarks(HERE.parents[1] / f"towns/{t}/overrides/landmarks.yaml") for t in TOWNS}
KEYS = [(t, k) for t, ks in TOWNS.items() for k in ks]
BUDGET = 1500                  # one new landmark (spec 10)
BUDGET_LAYER = 10000


def poly(osm):
    return Polygon(OUTLINES[osm]["ring"])


def flat():
    ax = np.arange(-1000, 1001, 20.0)
    return Terrain(1000, 20, np.zeros((len(ax), len(ax))), 0.0)


@pytest.fixture(scope="module", params=KEYS, ids=[k for _, k in KEYS])
def built(request):
    town, key = request.param
    cfg = CFGS[town]
    P = cfg[key]
    return key, P, lm.build_model(key, cfg, poly(P["outline"]), poly(P["frame_part"]), steep())


# ---- ngon

def test_ngon_has_n_vertices_on_the_circle_from_the_start_angle():
    p = lm.ngon(1.0, -2.0, 3.0, 24, 7.5)
    assert p.shape == (24, 2)
    assert np.allclose(np.linalg.norm(p - [1.0, -2.0], axis=1), 3.0)
    assert np.degrees(np.arctan2(p[0, 1] + 2.0, p[0, 0] - 1.0)) == pytest.approx(7.5)
    assert np.degrees(np.arctan2(p[1, 1] + 2.0, p[1, 0] - 1.0)) == pytest.approx(22.5)


def test_ngon_default_starts_on_the_u_axis():
    assert np.allclose(lm.ngon(0, 0, 2.0, 16)[0], [2.0, 0.0])


@pytest.mark.parametrize("c, r", [((0.0, 0.0), 1.0), ((-9.65, 2.55), 0.7), ((4.5, 18.7), 4.6)])
def test_octagon_is_ngon_8_at_22_5_bit_for_bit(c, r):
    assert np.array_equal(lm.octagon(*c, r), lm.ngon(*c, r, 8, 22.5))


def test_ngon_stack_is_closed_and_a_zero_radius_makes_a_cone():
    parts = lm.Parts()
    lm._ngon_stack(parts, "s", (0.0, 0.0), 16, [(5.0, 0.0), (4.0, 2.0), (0.0, 5.0)], "#808080")
    assert [n for n, _, _ in parts.items] == ["s.0", "s.1"]
    assert len(parts.items[1][1]) == 16 + 14            # a cone: 16 side triangles and a cap of 14
    for n, m, _ in parts.items:
        assert_closed_outward(m, n)


def test_ngon_stack_with_n_8_equals_the_octagon_stack():
    a, b = lm.Parts(), lm.Parts()
    st = [(3.6, 29.2), (3.3, 30.4), (1.7, 31.6), (0.45, 32.1)]
    lm._stack(a, "x", (-24.2, -9.0), st, "#4A4E50")
    lm._ngon_stack(b, "x", (-24.2, -9.0), 8, st, "#4A4E50", 22.5)
    assert len(a.items) == len(b.items) and all(np.array_equal(x[1], y[1]) for x, y in zip(a.items, b.items))


# ---- the generator on a relation and on a group parent

def _hook(town, key, buildings, items):
    cfg = CFGS[town]
    path = HERE.parents[1] / f"towns/{town}/overrides/landmarks.yaml"
    return lm.apply_landmarks(path, buildings, items, flat())


def test_a_relation_outline_is_found_and_replaced():
    osm = "relation/12141980"
    other = Polygon([(0, 0), (10, 0), (10, 10), (0, 10)])
    bs = [Building(fid=1, osm="way/1", poly=other), Building(fid=2, osm=osm, poly=poly(osm))]
    out = _hook("cluj", "sf_mihail", bs, [("way/1", other), (osm, poly(osm))])
    by = {b.osm: b for b in out}
    assert set(by) == {"way/1", osm}
    assert (by[osm].kind, by[osm].fid, by[osm].height_m) == ("landmark", 2, 80.0)
    assert by[osm].model is not None and by[osm].model.triangles > 0


def test_a_group_parent_outline_replaces_the_whole_group():
    parent = "way/191194846"
    ids = [k for k in OUTLINES if k.startswith("way/14")]
    assert len(ids) == 9
    bs = [Building(fid=1, osm="way/1", poly=Polygon([(0, 0), (10, 0), (10, 10), (0, 10)]))]
    items = [("way/1", bs[0].poly), (parent, poly(parent))]
    for i, osm in enumerate(ids):                      # the parent is fully covered by its parts: no record of its own
        bs.append(Building(fid=2 + i, osm=osm, poly=poly(osm), parent=parent))
        items.append((osm, poly(osm)))
    out = _hook("timisoara", "domul_timisoara", bs, items)
    assert sorted(b.osm for b in out) == sorted(["way/1", parent])
    dom = next(b for b in out if b.osm == parent)
    assert (dom.kind, dom.fid, dom.parent) == ("landmark", 2, None)
    assert not any(b.parent == parent for b in out)


def test_a_group_parent_outline_replaces_parts_that_are_not_in_the_suppress_list():
    parent = "way/191194846"
    extra = Building(fid=2, osm="way/999", poly=poly("way/1485597108"), parent=parent)     # a part the YAML does not list
    out = _hook("timisoara", "domul_timisoara", [extra], [(parent, poly(parent)), ("way/999", extra.poly)])
    assert [b.osm for b in out] == [parent]


# ---- the four models

def test_model_is_closed_with_outward_normals(built):
    key, P, model = built
    for name, tris, _ in model.parts:
        if name.startswith(("OP.", "CK.")):       # painted openings (brief 52) are flat polygons
            continue
        assert_closed_outward(tris, f"{key}/{name}")


def test_highest_point_is_height_m(built):
    key, P, model = built
    assert model.max_h == pytest.approx(P["height_m"], abs=0.01)


def test_triangle_budget(built):
    key, P, model = built
    assert 0 < model.triangles <= BUDGET


def test_every_part_stands_on_the_outline(built):
    """The frame part is the outline, so every vertex of the model lies within it (spec 5.4 measures 0.02 m; 0.15 m here)."""
    key, P, model = built
    outline = poly(P["outline"]).buffer(0.15)
    for name, tris, _ in model.parts:
        east, north = tris[..., 0].ravel(), -tris[..., 2].ravel()
        assert contains_xy(outline, east, north).all(), f"{key}/{name} leaves the outline"


def test_wall_foot_is_below_the_lowest_terrain(built):
    key, P, model = built
    lowest = min(m[..., 1].min() for _, m, _ in model.parts)
    assert lowest <= model.base_y - 0.45


def test_floor_matches_the_spec(built):
    key, P, model = built
    assert model.floor == pytest.approx(P["floor_m"])


def test_guard_stops_a_changed_outline(built):
    key, P, _ = built
    town = next(t for t, k in KEYS if k == key)
    big = affinity.scale(poly(P["outline"]), 1.1, 1.1)
    with pytest.raises(lm.LandmarkError):
        lm.build_model(key, CFGS[town], big, poly(P["frame_part"]), steep())


def test_the_layer_of_each_town_stays_in_budget():
    for town, keys in TOWNS.items():
        total = sum(lm.build_model(k, CFGS[town], poly(CFGS[town][k]["outline"]), poly(CFGS[town][k]["frame_part"]), steep()).triangles for k in keys)
        assert total <= BUDGET_LAYER
