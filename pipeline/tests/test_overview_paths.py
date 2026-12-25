"""Brief 147: `overview_paths` keeps the footways in the overview."""
from shapely.geometry import LineString, box
from shapely.ops import unary_union

from pipeline.tiled import overview_surfaces


def _plaza():
    square = box(0, 0, 50, 50)
    footway = LineString([(50, 25), (150, 25)]).buffer(1.0, cap_style="flat")
    stub = LineString([(0, 100), (8, 100)]).buffer(1.0, cap_style="flat")
    return [("roads", "plaza", unary_union([square, footway, stub]), 0.1)]


def _area(flat):
    return unary_union([g for k, g in flat if k == "plaza"])


def test_without_the_key_a_footway_drops_out():
    got = _area(overview_surfaces(_plaza()))
    assert not got.intersects(box(100, 24, 101, 26))


def test_with_the_key_a_footway_stays_wider_and_a_stub_does_not():
    got = _area(overview_surfaces(_plaza(), paths=True))
    assert got.contains(box(100, 23.7, 101, 26.3))
    assert not got.intersects(box(0, 98, 8, 102))
