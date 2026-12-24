"""Landmarks of brief 124 (docs/specs/landmarks-ten-places.md section 10): the `frustum` piece and seven parameter sets.
The outlines in landmark_outlines_124.json are the pinned OSM ones in the local frame of each landmark."""
import json
from pathlib import Path

import pytest
from shapely import affinity
from shapely.geometry import Polygon

from pipeline import landmarks as lm

from test_landmarks import assert_closed_outward
from test_landmarks_sighisoara import steep

HERE = Path(__file__).parent
OUTLINES = json.loads((HERE / "landmark_outlines_124.json").read_text())
KEYS = [("galati", "palatul_navigatiei"), ("galati", "biserica_precista"), ("braila", "biserica_greaca"), ("braila", "teatrul_filotti"),
        ("sfantu-gheorghe", "vartemplom"), ("sfantu-gheorghe", "muzeul_secuiesc"), ("miercurea-ciuc", "castelul_miko")]


def build(town, key):
    cfg = lm.load_landmarks(HERE.parents[1] / f"towns/{town}/overrides/landmarks.yaml")
    o = OUTLINES[cfg[key]["outline"]]
    p = Polygon(o["ring"], o["holes"])                                  # turn and move the local ring back to scene metres
    p = affinity.rotate(p, o["angle_deg"], origin=(0, 0))
    p = affinity.translate(p, o["centroid"][0] - p.centroid.x, o["centroid"][1] - p.centroid.y)
    return cfg[key], lm.build_model(key, cfg, p, p, steep())


@pytest.fixture(scope="module", params=KEYS, ids=[k for _, k in KEYS])
def built(request):
    return (request.param[1], *build(*request.param))


def test_height_triangles_and_suppression(built):
    key, P, model = built
    assert model.max_h == pytest.approx(P["height_m"], abs=0.01)
    assert 600 <= model.triangles <= 2500, key                          # brief 124
    assert P["outline"] in P["suppress"]                                # the old block goes away


def test_solid_pieces_are_closed_and_point_outwards(built):
    key, _, model = built
    for name, m, _ in model.local.items:
        if not name.startswith(("OP.", "CK.")):
            assert_closed_outward(m, f"{key}:{name}")


def test_each_model_starts_at_the_foot(built):
    key, _, model = built
    assert min(m[..., 2].min() for _, m, _ in model.local.items) == pytest.approx(-0.5 - model.floor, abs=1e-9), key


def test_vartemplom_takes_the_bell_tower_too():
    assert build("sfantu-gheorghe", "vartemplom")[0]["suppress"] == ["way/143059483", "way/144133252"]


def test_frustum_piece_is_closed():
    ring = [[0, 0], [20, 0], [26, 8], [10, 14], [0, 10]]
    top = [[3, 3], [18, 3], [21, 7], [10, 10], [3, 8]]
    P = {"name": "x", "foot": 0.5, "pieces": [{"type": "frustum", "color": "#000000", "ring": ring, "top": top, "h": [10.0, 14.0]}]}
    (_, m, _), = lm.composed(P, None).items
    assert_closed_outward(m, "frustum")
    assert m[..., 2].min() == 10.0 and m[..., 2].max() == 14.0
