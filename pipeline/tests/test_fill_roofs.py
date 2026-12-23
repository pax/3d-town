"""town.yaml `eubucco_fill_roofs: pitched` (contract v2.49): a compact fill outline becomes a rectangle and gets no flat tag."""
import numpy as np
import pytest
import shapely
from pyproj import Transformer
from shapely.geometry import Polygon, box

from pipeline.build import _build_town, _eubucco_fill, _fill_rectangle

E0, N0 = 500000.0, 500000.0
CLIP = box(-100, -100, 100, 100)
# a jagged house outline: 10 x 6 m with a small notch on each long side (area over 0.8 of its rectangle)
JAGGED = Polygon([(0, 0), (4, 0), (4, 0.8), (6, 0.8), (6, 0), (10, 0), (10, 6), (6, 6), (6, 5.2), (4, 5.2), (4, 6), (0, 6)])
ELL = Polygon([(0, 0), (20, 0), (20, 6), (6, 6), (6, 20), (0, 20)])


def test_compact_outline_becomes_a_rectangle_of_the_same_area():
    r = _fill_rectangle(JAGGED, [], CLIP)
    assert len(r.exterior.coords) == 5
    assert r.area == pytest.approx(JAGGED.area)
    assert r.centroid.distance(box(0, 0, 10, 6).centroid) < 1e-6


@pytest.mark.parametrize("poly", [ELL, box(0, 0, 30, 20), Polygon(box(0, 0, 10, 10).exterior, [box(4, 4, 6, 6).exterior])])
def test_an_ell_a_large_outline_and_a_hole_stay(poly):
    assert _fill_rectangle(poly, [], CLIP) is None


def test_overlap_cut():
    small = _fill_rectangle(JAGGED, [box(9.5, 0, 15, 6)], CLIP)       # under 10 % of the rectangle: cut away
    assert small.intersection(box(9.5, 0, 15, 6)).area < 1e-6 and 0.9 * JAGGED.area <= small.area < JAGGED.area
    assert _fill_rectangle(JAGGED, [box(7, 0, 15, 6)], CLIP) is None  # over 10 %: keep the outline


def items(pitched, polys, blockers=()):
    back = Transformer.from_crs(3844, 3035, always_xy=True)
    to35 = lambda g: shapely.transform(g, lambda c: np.column_stack(back.transform(c[:, 0] + E0, c[:, 1] + N0)))
    rows = [{"geom": to35(p), "height": 6.0, "id": str(i), "interval": None, "source": "x"} for i, p in enumerate(polys)]
    return _eubucco_fill(rows, [to35(b) for b in blockers], E0, N0, 100.0, pitched_blockers=list(blockers) if pitched else None)


def test_key_off_gives_the_old_items():
    out = items(False, [JAGGED])
    assert out[0]["tags"] == {"building": "yes", "roof:shape": "flat"}
    assert len(out[0]["poly"].exterior.coords) > 5


def test_key_on_tags_and_earlier_fill_outlines():
    second = shapely.affinity.translate(JAGGED, 9.6, 0)      # overlaps the first one by a little
    out = items(True, [JAGGED, second, shapely.affinity.translate(ELL, 40, 0)])
    assert [it["tags"].get("roof:shape") for it in out] == [None, None, "flat"]
    assert out[0]["poly"].intersection(out[1]["poly"]).area < 1e-6
    assert [it["eub_id"] for it in out] == ["0", "1", "2"]


@pytest.mark.parametrize("cfg", [{"eubucco_fill_roofs": "gabled", "eubucco_fill": True}, {"eubucco_fill_roofs": "pitched"},
                                 {"eubucco_fill_roofs": None, "eubucco_fill": True}])
def test_a_wrong_value_is_an_error(cfg, tmp_path):
    town = {"id": "x", "centre": {"lon": 25.0, "lat": 45.8}, "size_m": 500, "buffer_m": 0, "eubucco_region": "RO12", **cfg}
    with pytest.raises(ValueError, match="eubucco_fill_roofs"):
        _build_town(tmp_path / "town.yaml", tmp_path / "out", town)
