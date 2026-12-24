"""Brief 131: a wider scene that holds a town (town.yaml `overrides`, `detail`)."""
from types import SimpleNamespace

from shapely.geometry import box

from pipeline import build
from pipeline.features import to_local_transformer


def test_overrides_dir():
    assert build.overrides_dir({}, "towns/a").as_posix() == "towns/a/overrides"
    assert build.overrides_dir({"overrides": "../b/overrides"}, "towns/a").as_posix() == "towns/a/../b/overrides"


def test_detail_box_and_filter():
    fwd, e0, n0 = to_local_transformer(25.585, 45.605)
    assert build.detail_box({}, fwd, e0, n0) is None
    det = build.detail_box({"detail": {"centre": {"lon": 25.589, "lat": 45.642}, "size_m": 2500}}, fwd, e0, n0)
    assert round(det["dx"]) == 282 and round(det["dy"]) == 4114 and det["half"] == 1250
    inside = SimpleNamespace(poly=box(280, 4110, 290, 4120))
    outside = SimpleNamespace(poly=box(0, 0, 10, 10))
    assert build.in_detail([inside, outside], det) == [inside]
    assert build.in_detail([inside, outside], None) == [inside, outside]
    moved = build._shifted_buildings([inside], -det["dx"], -det["dy"])
    assert moved[0].poly.centroid.x < 10 and inside.poly.centroid.x == 285
