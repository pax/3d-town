"""Brief 116 (contract v2.53): the tank look, the open basins and the skyline objects."""
import numpy as np
import pytest
import shapely
from shapely.geometry import Point, box

from pipeline import industry as I
from pipeline import roofs
from pipeline.scene import Building, Layer, building_roof_color, building_wall_color, roof_color
from pipeline.terrain import Terrain
from pipeline.tiles import Tiling


def rec(kind="chimney", **kw):
    base = {"chimney": {"height_m": 100, "diameter_m": 10}, "flare": {"height_m": 30, "diameter_m": 1.2},
            "cooling_tower": {"height_m": 32, "diameter_m": 36}, "sphere": {"height_m": 17.5, "diameter_m": 16},
            "vessel": {"height_m": 5, "diameter_m": 4}}[kind]
    return {"kind": kind, "at": [10.0, 20.0], "colour": "grey", "source": "photo", **base, **kw}


UPRIGHT, LYING = rec("vessel"), rec("vessel", length_m=20, bearing=90)


@pytest.mark.parametrize("r,limit,width", [(rec("chimney"), 150, 10), (rec("chimney", bands=7), 150, 10), (rec("flare"), 150, 14),
                                           (rec("cooling_tower"), 300, 36), (rec("sphere"), 300, 16), (UPRIGHT, 150, 4), (LYING, 150, 20)])
def test_each_kind_has_its_size_few_triangles_and_two_runs_agree(r, limit, width):
    v, f, c = I.mesh(r, 2.0)
    assert len(f) <= limit and len(v) == len(c) and f.max() < len(v)
    assert np.ptp(v[:, 0]) == pytest.approx(width, rel=0.2)
    assert v[:, 1].max() == pytest.approx(2.0 + r["height_m"], abs=2.6)      # the burner tip stands 2.5 m above the flare
    assert v[:, 1].min() < 2.0
    assert all(np.array_equal(p, q) for p, q in zip((v, f, c), I.mesh(r, 2.0)))


@pytest.mark.parametrize("r", [rec("chimney"), rec("sphere"), UPRIGHT, LYING, rec("vessel", length_m=20, bearing=33)])
def test_the_shell_faces_point_outwards(r):
    m = I._model(r)
    v, f = m.v[0], m.f[0]                                  # the first part is the shell
    t = v[f]
    normal = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
    out = t.mean(1) - v.mean(0)
    if r["kind"] == "chimney" or "length_m" not in r and r["kind"] == "vessel":
        out[:, 2] = np.maximum(out[:, 2], 0)
    assert (np.einsum("ij,ij->i", normal, out) > 0).all()


def test_a_horizontal_vessel_follows_its_bearing():
    north, east = (I.mesh(rec("vessel", length_m=20, bearing=b), 0.0)[0] for b in (0, 90))
    assert np.ptp(north[:, 2]) == pytest.approx(20, abs=0.5) and np.ptp(east[:, 0]) == pytest.approx(20, abs=0.5)


def test_bands_are_red_at_the_top_and_white_below():
    v, _, c = I.mesh(rec("chimney", bands=4), 0.0)
    colour_at = lambda h: {tuple(x) for x in c[np.isclose(v[:, 1], h)]}
    assert I.BAND_RED in colour_at(100) and I.BAND_WHITE in colour_at(75)


def test_one_tile_for_each_object_and_only_tall_ones_in_the_overview():
    terrain = Terrain((300.0, 300.0), 20.0, np.zeros((31, 31)), 0.0)
    tiling = Tiling(600.0, 200.0)
    layers = {}
    layer_of = lambda tid: layers.setdefault(tid, Layer(False))
    objects = [rec("chimney", at=[150.0, 0.0]), rec("sphere", at=[-150.0, -250.0])]
    assert I.add_to(objects, terrain, tiling, layer_of) == 2
    assert sorted(layers) == sorted(tiling.id(*tiling.index(*o["at"])) for o in objects)
    layers.clear()
    assert I.add_to(objects, terrain, tiling, layer_of, far=True) == 1
    assert list(layers) == [tiling.id(*tiling.index(150, 0))]


def test_a_good_file_loads_and_an_absent_one_is_empty(tmp_path):
    assert I.load_industry(tmp_path / "no.yaml") == [] and I.load_basins(tmp_path / "no.yaml") == {}
    path = tmp_path / "industry.yaml"
    path.write_text("objects:\n  - {kind: vessel, at: [1, 2], height_m: 5, diameter_m: 3, colour: white, source: photo}\n")
    assert I.load_industry(path, (100, 100))[0]["kind"] == "vessel"


@pytest.mark.parametrize("change,reason", [
    ({"kind": "column"}, "kind must be"), ({"at": [1]}, "at must be"), ({"at": [1, 900]}, "outside the scene"),
    ({"height_m": 0}, "height_m"), ({"diameter_m": None}, "diameter_m"), ({"colour": "green"}, "colour"), ({"source": ""}, "source"),
    ({"bands": 9}, "bands"), ({"bearing": 90}, "vessel only"), ({"kind": "vessel", "bearing": 90}, "length_m"),
    ({"kind": "sphere", "height_m": 5, "diameter_m": 16}, "at least diameter_m"), ({"nope": 1}, "unknown key")])
def test_a_bad_record_stops_with_a_clear_message(tmp_path, change, reason):
    path = tmp_path / "industry.yaml"
    path.write_text("objects:\n  - " + __import__("json").dumps({**rec("chimney"), **change}) + "\n")
    with pytest.raises(ValueError, match=reason):
        I.load_industry(path, (100, 100))


def test_a_basin_and_a_replaced_outline_leave_the_buildings():
    items = [{"osm": f"way/{k}", "poly": Point(k * 100, 0).buffer(20)} for k in (1, 2, 3)]
    keep, rims = I.take_out(items, {"way/1": True}, [rec("cooling_tower", osm="way/2"), rec("chimney", osm="node/9")])
    assert [it["osm"] for it in keep] == ["way/3"] and [w for _, w in rims] == [True]
    with pytest.raises(ValueError, match="not in the scene"):
        I.take_out(items, {"way/7": False}, [])


def test_the_rim_is_low_and_follows_the_outline():
    terrain = Terrain((100.0, 100.0), 20.0, np.zeros((11, 11)), 0.0)
    v, f, c = I.rim_mesh(Point(0, 0).buffer(22, 6), terrain)
    assert v[:, 1].max() == pytest.approx(I.RIM_UP_M) and np.ptp(v[:, 0]) == pytest.approx(44, abs=0.5) and len(v) == len(c)


@pytest.mark.parametrize("tags,poly,tank", [
    ({"man_made": "storage_tank"}, Point(0, 0).buffer(10, 6), True), ({"man_made": "silo"}, Point(0, 0).buffer(4, 4), True),
    ({"man_made": "storage_tank"}, box(0, 0, 10, 10), False), ({"man_made": "chimney"}, Point(0, 0).buffer(10, 6), False),
    ({}, Point(0, 0).buffer(10, 6), False)])
def test_the_shape_and_the_tag_decide_what_is_a_tank(tags, poly, tank):
    assert I.is_tank(tags, poly) is tank


@pytest.mark.parametrize("radius,shape", [(8, "cone"), (25, "flat")])
def test_a_tank_has_a_low_cone_or_a_flat_top_and_light_colours(radius, shape):
    b = Building(fid=1, osm="way/1", poly=Point(0, 0).buffer(radius, 6), tags={"man_made": "storage_tank", "building": "yes"}, height_m=12.0, tank=True)
    res = roofs.build([b])[0]
    assert res.shape == shape and res.height_m == pytest.approx(12.0) and 12.0 - res.eave_m <= I.TANK_RISE_M + 1e-9
    for rgb in (building_roof_color(b, 1, res.shape), building_wall_color(b, 1)):
        assert min(rgb) >= 180 and max(rgb) - min(rgb) < 15
    b.tank = False
    assert building_roof_color(b, 1, "flat") == roof_color(1, 1, "flat")
