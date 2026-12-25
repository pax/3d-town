"""Landmarks of Arad, brief 150 (docs/specs/landmarks-ten-places.md section 39): parameter sets of the `composed` model.
The outlines in landmark_outlines_150.json are the OSM ones of 2026-12-25 in the local frame of each landmark."""
import json
from pathlib import Path

import pytest
from shapely import affinity
from shapely.geometry import Polygon

from pipeline import landmarks as lm

from test_landmarks import assert_closed_outward
from test_landmarks_sighisoara import steep

HERE = Path(__file__).parent
CONFIG = HERE.parents[1] / "towns/arad/overrides/landmarks.yaml"
KEYS = ["biserica_rosie", "catedrala_treimii"]
OUTLINES = json.loads((HERE / "landmark_outlines_150.json").read_text())


def outline(osm):
    """The outline in scene metres: the stored ring is in the local frame, so turn and move it back."""
    o = OUTLINES[osm]
    p = affinity.rotate(Polygon(o["ring"], o["holes"]), o["angle_deg"], origin=(0, 0))
    return affinity.translate(p, o["centroid"][0] - p.centroid.x, o["centroid"][1] - p.centroid.y)


@pytest.fixture(scope="module", params=KEYS)
def built(request):
    cfg = lm.load_landmarks(CONFIG)
    p = outline(cfg[request.param]["outline"])
    return request.param, cfg[request.param], lm.build_model(request.param, cfg, p, p, steep())


def test_the_file_has_the_models_of_both_briefs_and_no_other():
    cfg = lm.load_landmarks(CONFIG)
    assert sorted(k for k, v in cfg.items() if isinstance(v, dict) and "outline" in v) == sorted(KEYS + ["palatul_administrativ", "palatul_cultural"])


def test_height_and_triangle_budget(built):
    key, P, model = built
    assert model.max_h == pytest.approx(P["height_m"], abs=0.01)
    assert 600 <= model.triangles <= 5000, key      # the budget of one landmark (landmarks.md 1.3)


def test_solid_pieces_are_closed_and_point_outwards(built):
    """Painted openings are flat polygons; all other pieces are closed solids."""
    key, P, model = built
    for name, m, _ in model.local.items:
        if not name.startswith(("OP.", "CK.")):
            assert_closed_outward(m, f"{key}:{name}")


def test_each_model_replaces_its_own_outline(built):
    """Nothing stands twice: the outline is in `suppress`."""
    key, P, model = built
    assert P["suppress"] == [P["outline"]]


ARCADES = [f"sirul_sugalete_{i}" for i in range(1, 6)]
BISTRITA = HERE.parents[1] / "towns/bistrita/overrides/landmarks.yaml"


@pytest.mark.parametrize("key", ARCADES)
def test_an_arcade_replaces_nothing_and_is_a_light_ground_floor(key):
    cfg = lm.load_landmarks(BISTRITA)
    P = cfg[key]
    assert P["suppress"] == [] and P["area_outline"] is True      # the house keeps its walls and roof
    p = outline(P["outline"])
    model = lm.build_model(key, cfg, p, p, steep())
    assert model.max_h == pytest.approx(4.55, abs=0.01) and model.triangles < 300
    for name, m, _ in model.local.items:
        if not name.startswith("OP."):
            assert_closed_outward(m, f"{key}:{name}")
