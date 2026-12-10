import numpy as np
import pytest
from shapely import Polygon, box
from shapely.affinity import rotate

from pipeline.roofs import build_roof, pick_shape

L_SHAPE = Polygon([(0, 0), (20, 0), (20, 10), (8, 10), (8, 18), (0, 18)])
COURT = box(0, 0, 30, 24).difference(box(10, 8, 20, 16))
CASES = [("rect", rotate(box(0, 0, 18, 9), 33)), ("square", box(0, 0, 12, 12)), ("L", L_SHAPE), ("court", COURT),
         ("long", rotate(box(0, 0, 40, 7), -70))]


@pytest.mark.parametrize("name,poly", CASES)
@pytest.mark.parametrize("shape", ["gabled", "hipped", "pyramidal", "flat"])
@pytest.mark.parametrize("height", [4.0, 9.0, 16.0, 30.0])
def test_roof_fits_inside_height_budget(name, poly, shape, height):
    roof = build_roof(poly, height, shape)
    assert roof.height_m <= height + 1e-6
    assert roof.triangles[:, :, 2].max() <= height + 1e-6          # ridge <= height_m
    assert roof.triangles[:, :, 2].min() >= roof.eave_m - 1e-6     # nothing below the eave
    # the roof covers the footprint: the projected triangle area equals the footprint area
    t = roof.triangles
    area = 0.5 * np.abs((t[:, 1, 0] - t[:, 0, 0]) * (t[:, 2, 1] - t[:, 0, 1]) - (t[:, 2, 0] - t[:, 0, 0]) * (t[:, 1, 1] - t[:, 0, 1]))
    assert area.sum() == pytest.approx(poly.area, rel=0.01)
    ring = roof.wall_ring(list(poly.exterior.coords))
    assert ring[:, 2].max() <= height + 1e-6


def test_pitched_roofs_get_a_ridge_above_the_eave():
    assert build_roof(rotate(box(0, 0, 18, 9), 33), 14.0, "gabled").shape == "gabled"
    hip = build_roof(box(0, 0, 12, 12), 14.0, "hipped")
    assert hip.height_m > hip.eave_m
    assert build_roof(L_SHAPE, 14.0, "pyramidal").shape == "pyramidal"


def test_floor_count_hint_adds_rise_above_the_wall():
    r = build_roof(box(0, 0, 18, 9), 15.0, "gabled", eave_hint=12.0)
    assert r.eave_m == 12.0 and r.height_m > 12.0


def test_auto_rules():
    assert pick_shape(box(0, 0, 40, 40)) == "flat"                      # over 1500 m2, no tag
    assert pick_shape(box(0, 0, 18, 9)) == "gabled"
    assert pick_shape(box(0, 0, 12, 12)) == "hipped"
    assert pick_shape(COURT) == "flat"
    assert pick_shape(box(0, 0, 40, 40), "gabled") == "gabled"          # a tag wins


def test_roof_faces_look_up_after_scene_conversion():
    from pipeline.scene import _roof_faces
    roof = build_roof(rotate(box(0, 0, 18, 9), 33), 14.0, "gabled")
    v, f = _roof_faces(roof.triangles, 0.0)
    tri = v[f]
    n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    assert (n[:, 1] > 0).all()
