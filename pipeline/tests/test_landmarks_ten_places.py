"""Landmarks of brief 118 (docs/specs/landmarks-ten-places.md): the `composed` model and its parameter sets.
The outlines in landmark_outlines_ten.json are the live ones of 2026-12-10 in the local frame of each landmark."""
import json
from pathlib import Path

import numpy as np
import pytest
from shapely import affinity
from shapely.geometry import Polygon

from pipeline import landmarks as lm

from test_landmarks import assert_closed_outward
from test_landmarks_sighisoara import steep

HERE = Path(__file__).parent
OUTLINES = json.loads((HERE / "landmark_outlines_ten.json").read_text())
KEYS = [("iasi", "palat_culturii"), ("targu-mures", "palat_culturii_tm"), ("sibiu", "catedrala_evanghelica"), ("sibiu", "turnul_sfatului"), ("iasi", "turnul_goliei")]
BUDGET = 5000                  # one landmark (landmarks.md 1.3)
BUDGET_TOWN = 8000             # the models of this brief in one town


def config(town):
    return lm.load_landmarks(HERE.parents[1] / f"towns/{town}/overrides/landmarks.yaml")


def outline(osm):
    """The outline in scene metres: the stored ring is in the local frame, so turn and move it back."""
    o = OUTLINES[osm]
    p = Polygon(o["ring"], o["holes"])
    p = affinity.rotate(p, o["angle_deg"], origin=(0, 0))
    return affinity.translate(p, o["centroid"][0] - p.centroid.x, o["centroid"][1] - p.centroid.y)


def build(town, key):
    cfg = config(town)
    p = outline(cfg[key]["outline"])
    return cfg[key], lm.build_model(key, cfg, p, p, steep())


@pytest.fixture(scope="module", params=KEYS, ids=[k for _, k in KEYS])
def built(request):
    return (request.param[1], *build(*request.param))


def test_height_and_triangle_budget(built):
    key, P, model = built
    assert model.max_h == pytest.approx(P["height_m"], abs=0.01)
    assert model.triangles <= BUDGET, key


def test_town_budget():
    total = {}
    for town, key in KEYS:
        total[town] = total.get(town, 0) + build(town, key)[1].triangles
    assert all(v <= BUDGET_TOWN for v in total.values()), total


def test_solid_pieces_are_closed_and_point_outwards(built):
    """Painted pieces (openings, clocks, `marks`) are flat polygons; all other pieces are closed solids."""
    key, P, model = built
    painted = {str(q.get("id", k)) for k, q in enumerate(P["pieces"]) if q["type"] == "marks"}
    for name, m, _ in model.local.items:
        base = name.rsplit(".", 2)[0]
        if name.startswith(("OP.", "CK.")) or base in painted:
            continue
        assert_closed_outward(m, f"{key}:{name}")


def test_each_solid_starts_at_the_foot_or_above_ground(built):
    key, P, model = built
    low = min(m[..., 2].min() for _, m, _ in model.local.items)
    assert low == pytest.approx(-0.5 - model.floor, abs=1e-9), key


@pytest.mark.parametrize("axis", ["u", "v"])
def test_archway_is_closed_and_has_a_passage(axis):
    q = {"u": [0.0, 10.0], "v": [0.0, 12.0], "h": [0, 9.0], "open": [3.0, 7.0], "spring": 4.0, "axis": axis}
    m = lm._archway(q, -0.5)
    assert_closed_outward(m, axis)
    lo, hi = m.reshape(-1, 3).min(0), m.reshape(-1, 3).max(0)
    assert np.allclose(lo, [0, 0, -0.5]) and np.allclose(hi, [10, 12, 9.0])
    along = 0 if axis == "v" else 1                 # the coordinate along the face
    inside = m.reshape(-1, 3)
    mid = inside[(inside[:, along] > 3.05) & (inside[:, along] < 6.95)]
    assert mid[:, 2].min() > 4.0                    # no vertex in the passage below the springing height


def test_slope_marks_stand_above_their_face():
    quad = [(0, 0, 0), (10, 0, 0), (10, 4, 4), (0, 4, 4)]
    m = lm._slope_marks(quad, 3, 2, 0.6)
    assert len(m) == 12
    n = np.cross(m[:, 1] - m[:, 0], m[:, 2] - m[:, 0])
    assert (n[:, 2] > 0).all()
    assert ((m[..., 2] - m[..., 1]) > 0).all()      # above the plane h = v


def test_unknown_piece_type_stops_the_build():
    with pytest.raises(lm.LandmarkError):
        lm.composed({"name": "x", "foot": 0.5, "pieces": [{"type": "nope", "color": "#000000"}]}, None)
