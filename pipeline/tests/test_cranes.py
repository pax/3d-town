"""Brief 110 (contract v2.49): harbour cranes and sloped breakwater bodies."""
import numpy as np
import pytest
import shapely
from shapely.geometry import LineString, box

from pipeline import cranes as C
from pipeline import sea as S
from pipeline.scene import Layer
from pipeline.terrain import Terrain
from pipeline.tiles import Tiling


def rec(kind="portal", **kw):
    return {"kind": kind, "at": [10.0, 20.0], "bearing": 90, "colour": "yellow", **kw}


# ---- cranes -------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("kind,limit,top,length", [("sts", 300, 60, 89), ("portal", 150, 38, 34), ("gantry", 150, 35, 46), ("yard", 150, 23, 27)])
def test_each_kind_has_its_size_and_few_triangles(kind, limit, top, length):
    v, f, c = C.mesh(rec(kind), 1.0)
    assert len(f) <= limit and len(v) == len(c)
    assert v[:, 1].min() < 1.0 and v[:, 1].max() == pytest.approx(1.0 + top, abs=4)
    assert np.ptp(v[:, 0]) == pytest.approx(length, abs=6)      # bearing 90: the long side runs east


@pytest.mark.parametrize("kind", C.KINDS)
def test_orientation_follows_the_bearing_and_two_runs_agree(kind):
    north = C.mesh(rec(kind, bearing=0), 0.0)[0]
    east = C.mesh(rec(kind, bearing=90), 0.0)[0]
    a, n = north - [10, 0, -20], east - [10, 0, -20]
    assert np.allclose(n[:, 0], -a[:, 2]) and np.allclose(n[:, 2], a[:, 0])      # a quarter turn to the right
    assert all(np.array_equal(p, q) for p, q in zip(C.mesh(rec(kind), 0.0), C.mesh(rec(kind), 0.0)))


def test_the_boom_points_along_the_bearing_and_up_when_up():
    down, up = (C.mesh(rec("sts", bearing=270, boom=b), 0.0)[0] for b in ("down", "up"))
    assert down[:, 0].min() < 10 - 55 and up[:, 0].min() > 10 - 30
    assert up[:, 1].max() > down[:, 1].max() + 15


@pytest.mark.parametrize("far", [False, True])
@pytest.mark.parametrize("kind", C.KINDS)
def test_the_faces_point_outwards(kind, far):
    v, f, _ = C.mesh(rec(kind, bearing=33), 0.0, far)
    t = v[f].reshape(-1, 12, 3, 3)      # 12 triangles for each strut
    for strut in t:
        centre = strut.reshape(-1, 3).mean(0)
        normal = np.cross(strut[:, 1] - strut[:, 0], strut[:, 2] - strut[:, 0])
        assert (np.einsum("ij,ij->i", normal, strut.mean(1) - centre) > 0).all()


def test_a_crane_lands_in_one_tile_and_only_tall_ones_in_the_overview():
    terrain = Terrain((300.0, 300.0), 20.0, np.zeros((31, 31)), 0.0)
    tiling = Tiling(600.0, 200.0)
    layers = {}
    layer_of = lambda tid: layers.setdefault(tid, Layer(False))
    cranes = [rec("portal", at=[150.0, 0.0]), rec("yard", at=[-150.0, -250.0])]
    assert C.add_to(cranes, terrain, {"y": 0.0}, tiling, layer_of) == 2
    assert sorted(layers) == sorted(tiling.id(*tiling.index(*c["at"])) for c in cranes)
    assert layers[tiling.id(*tiling.index(150, 0))].arrays()[0][:, 1].min() == pytest.approx(C.QUAY_M - C.FOOT_M, abs=0.1)
    layers.clear()
    assert C.add_to(cranes, terrain, None, tiling, layer_of, far=True) == 1
    assert len(layers) == 1


def test_a_good_file_loads_and_an_absent_one_is_empty(tmp_path):
    assert C.load_cranes(tmp_path / "none.yaml") == []
    path = tmp_path / "cranes.yaml"
    path.write_text("cranes:\n  - {kind: sts, at: [1, 2], bearing: 270, boom: up, colour: blue, source: photo}\n")
    assert C.load_cranes(path, (100, 100))[0]["boom"] == "up"


@pytest.mark.parametrize("line,reason", [
    ("{kind: tower, at: [1, 2], bearing: 0, colour: blue}", "kind must be"),
    ("{kind: yard, at: [1], bearing: 0, colour: blue}", "at must be"),
    ("{kind: yard, at: [1, 900], bearing: 0, colour: blue}", "outside the scene"),
    ("{kind: yard, at: [1, 2], bearing: 360, colour: blue}", "bearing"),
    ("{kind: yard, at: [1, 2], bearing: 0, colour: green}", "colour"),
    ("{kind: yard, at: [1, 2], bearing: 0, colour: blue, boom: up}", "boom"),
    ("{kind: yard, at: [1, 2], bearing: 0, colour: blue, span: 3}", "unknown key"),
    ("{kind: yard, at: [1, 2], bearing: 0, colour: blue, height_m: 0}", "height_m"),
    ("{kind: yard, at: [1, 2], bearing: 0, colour: blue, reach_m: 4}", "gantry only"),
])
def test_a_bad_record_stops_the_build(tmp_path, line, reason):
    path = tmp_path / "cranes.yaml"
    path.write_text(f"cranes:\n  - {line}\n")
    with pytest.raises(ValueError, match=reason) as e:
        C.load_cranes(path, (100, 100))
    assert "crane 1" in str(e.value) and "cranes.yaml" in str(e.value)


# ---- breakwater bodies --------------------------------------------------------------------------------------------

SEA = box(-500, -500, 500, 500)
REGION = box(-500, -500, 500, 500)
CREST = S.BODY_FOOT_M + S.BODY_CREST_M


def body(*piers, buildings=()):
    pieces, road = S.body_pieces(list(piers), SEA, REGION, buildings)
    return pieces, road, *S.body_mesh(pieces, road, 0.0)


def heights_at(tris, x, north):
    """The heights of the up-facing triangles over one point."""
    out = []
    for t in tris:
        a, b, c = t[:, [0, 2]] * [1, -1]
        m = np.column_stack([b - a, c - a])
        if abs(np.linalg.det(m)) < 1e-6:
            continue
        u, v = np.linalg.solve(m, np.array([x, north]) - a)
        if u >= -1e-9 and v >= -1e-9 and u + v <= 1 + 1e-9:
            out.append((1 - u - v) * t[0, 1] + u * t[1, 1] + v * t[2, 1])
    return out


def closed_sides(tris):
    """Every edge of the surface has two triangles, except the open bottom edges under the sea."""
    edges = {}
    for t in np.round(tris, 2):
        for i in range(3):
            key = tuple(sorted((tuple(t[i]), tuple(t[(i + 1) % 3]))))
            edges[key] = edges.get(key, 0) + 1
    return [e for e, n in edges.items() if n == 1 and max(p[1] for p in e) > -S.PIER_DEPTH_M + 0.01]


def test_two_rock_strips_make_one_mole_with_the_road_between():
    strips = [("breakwater", box(-200, 8, 200, 22)), ("breakwater", box(-200, -22, 200, -8))]      # a road of 16 m
    pieces, road, tris, cols = body(*strips)
    assert len(pieces) == 1 and road.area == pytest.approx(400 * 16, rel=0.01)
    for north in (-14, -8, -4, 0, 4, 8, 14):      # no trench and no wall at the inner edge
        got = heights_at(tris, 3.3, north)      # two triangles when the point lies on their edge
        assert got and got == [pytest.approx(CREST)] * len(got)
    assert 0 < heights_at(tris, 3.3, 20)[0] < CREST
    assert (cols[(np.abs(tris[:, :, 2].mean(1)) < 7) & (tris[:, :, 1].min(1) > 5)] == S.CREST_ROAD).all()
    assert tris[:, :, 1].min() == -S.PIER_DEPTH_M


@pytest.mark.parametrize("name,geom,probe,expected", [
    ("ring", shapely.Point(0, 0).buffer(100).difference(shapely.Point(0, 0).buffer(70)), (85.0, 0.3), CREST),
    ("open way", LineString([(-100, 3), (100, 3)]).buffer(4, cap_style="flat"), (0.3, 3.0), None),
    ("narrow strip", box(-100, 0, 100, 3), (0.3, 1.5), None),
])
def test_a_body_is_closed_and_above_the_sea(name, geom, probe, expected):
    pieces, road, tris, cols = body(("breakwater", geom))
    assert len(pieces) == 1
    got = heights_at(tris, *probe)
    assert got and all(h > 0 for h in got)
    if expected:
        assert got == [pytest.approx(expected)] * len(got)
    else:
        assert got[0] < CREST      # a narrow strip is a lower ridge
    assert closed_sides(tris) == []


def test_quays_and_buildings_are_cut_out_and_a_body_far_from_the_sea_is_left_out():
    bw = ("breakwater", box(-100, -20, 100, 20))
    pieces, _, tris, _ = body(bw, ("quay", box(-100, 10, 100, 20)), buildings=[box(0, -5, 10, 5)])
    assert heights_at(tris, 3.3, 15.0) == [] and heights_at(tris, 5.0, 0.3) == []
    assert S.body_pieces([bw], box(400, 400, 500, 500), REGION)[0] == []


def test_the_triangles_go_to_the_tile_of_their_centre_and_weld_for_the_overview():
    tiling = Tiling(600.0, 200.0)
    _, _, tris, cols = body(("breakwater", box(-280, -10, 280, 10)))
    near = S.body_by_tile(tris, cols, tiling)
    assert sum(len(f) for _, f, _ in near.values()) == len(tris) and len(near) >= 3
    far = S.body_by_tile(tris, cols, tiling, weld=True)
    for tid, (v, f, c) in far.items():
        assert len(v) < len(near[tid][0]) and np.allclose(v[f], near[tid][0][near[tid][1]], atol=0.02)
