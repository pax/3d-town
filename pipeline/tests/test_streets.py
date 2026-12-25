"""Brief 143, contract v2.63: streets.json."""
import json

from shapely import LineString

from pipeline.features import is_named_street
from pipeline.streets import build_streets, write_streets


def raw(ways):
    """`ways`: {id: (points in local metres, tags)}. The refs of a way are its points."""
    return {"ways": {i: (pts, tg) for i, (pts, tg) in ways.items()}, "line": lambda refs: LineString(refs)}


def way(pts, highway="residential", name="Strada Lungă", **tags):
    return pts, {"highway": highway, "name": name, **tags}


def test_filter():
    assert is_named_street({"highway": "residential", "name": "A"})
    assert not is_named_street({"highway": "residential"})
    for bad in ({"highway": "footway"}, {"highway": "path"}, {"highway": "residential", "tunnel": "yes"},
                {"highway": "residential", "layer": "-1"}, {"highway": "pedestrian", "area": "yes"}):
        assert not is_named_street({"name": "A", **bad}), bad


def test_pieces_join_and_coordinates():
    doc = build_streets(raw({2: way([(10.4, 5.2), (50, 5)]), 1: way([(-40, 5), (10.4, 5.2)])}), 100)
    assert doc == {"schema": 1, "streets": [{"name": "Strada Lungă", "class": 3, "lines": [[-40, -5, 50, -5]]}]}      # z = -y


def test_class_is_the_longest_and_clip():
    doc = build_streets(raw({1: way([(-300, 0), (0, 0)], "primary"), 2: way([(0, 0), (20, 0)], "tertiary")}), 100)
    (s,) = doc["streets"]
    assert s["class"] == 1
    assert s["lines"] == [[-100, 0, 20, 0]]      # clipped to the scene


def test_rectangle_and_outside():
    doc = build_streets(raw({1: way([(0, -80), (0, 80)]), 2: way([(500, 500), (600, 500)], name="Departe")}), (30, 100))
    assert [s["name"] for s in doc["streets"]] == ["Strada Lungă"]
    assert doc["streets"][0]["lines"] == [[0, -80, 0, 80]]


def test_parts_far_apart_are_two_streets():
    ways = {1: way([(-900, 0), (-800, 0)]), 2: way([(800, 0), (900, 0)]), 3: way([(-700, 0), (-600, 0)])}
    doc = build_streets(raw(ways), 1000)
    assert [len(s["lines"]) for s in doc["streets"]] == [2, 1]


def test_order_of_ways_does_not_matter(tmp_path):
    a = {1: way([(0, 0), (30, 0)]), 2: way([(30, 0), (30, 40)]), 3: way([(-5, 9), (-5, 60)], name="Alee")}
    one = write_streets(tmp_path, build_streets(raw(a), 100))
    two = write_streets(tmp_path, build_streets(raw(dict(reversed(a.items()))), 100))
    assert one == two
    assert [s["name"] for s in json.loads((tmp_path / "streets.json").read_text(encoding="utf-8"))["streets"]] == ["Alee", "Strada Lungă"]
