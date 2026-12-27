"""Landmarks of Baia Mare and Miercurea Ciuc, brief 155 (docs/specs/landmarks-ten-places.md section 40): parameter sets of the
`composed` model. The outlines in landmark_outlines_155.json are the OSM ones of the pinned extract in each landmark frame."""
import json
from pathlib import Path

import pytest
from shapely import affinity
from shapely.geometry import Polygon

from pipeline import landmarks as lm

from test_landmarks import assert_closed_outward
from test_landmarks_sighisoara import steep

HERE = Path(__file__).parent
TOWNS = {"baia-mare": ["biserica_sfanta_treime_bm"], "miercurea-ciuc": ["palatul_justitiei_mc", "primaria_mc"]}
MODELS = [(t, k) for t, keys in TOWNS.items() for k in keys]
OUTLINES = json.loads((HERE / "landmark_outlines_155.json").read_text())


def cfg_of(town):
    return lm.load_landmarks(HERE.parents[1] / f"towns/{town}/overrides/landmarks.yaml")


def outline(osm):
    """The outline in scene metres: the stored rings are in the local frame, so turn and move them back."""
    o = OUTLINES[osm]
    p = affinity.rotate(Polygon(o["ring"], o["holes"]), o["angle_deg"], origin=(0, 0))
    return affinity.translate(p, o["centroid"][0] - p.centroid.x, o["centroid"][1] - p.centroid.y)


@pytest.fixture(scope="module", params=MODELS, ids=lambda p: p[1])
def built(request):
    town, key = request.param
    cfg = cfg_of(town)
    p = outline(cfg[key]["outline"])
    return key, cfg[key], lm.build_model(key, cfg, p, outline(cfg[key]["frame_part"]), steep())


@pytest.mark.parametrize("town", TOWNS)
def test_the_file_has_these_models(town):
    assert set(TOWNS[town]) <= set(cfg_of(town))


def test_height_and_triangle_budget(built):
    key, P, model = built
    assert model.max_h == pytest.approx(P["height_m"], abs=0.01)
    assert 200 <= model.triangles <= 5000, key      # the budget of one landmark (landmarks.md 1.3)


@pytest.mark.parametrize("town", TOWNS)
def test_the_new_models_of_a_town_keep_to_8000_triangles(town):
    cfg = cfg_of(town)
    total = 0
    for key in TOWNS[town]:
        p = outline(cfg[key]["outline"])
        total += lm.build_model(key, cfg, p, outline(cfg[key]["frame_part"]), steep()).triangles
    assert total <= 8000


def test_solid_pieces_are_closed_and_point_outwards(built):
    """Painted openings are flat polygons; all other pieces are closed solids."""
    key, P, model = built
    for name, m, _ in model.local.items:
        if not name.startswith(("OP.", "CK.")):
            assert_closed_outward(m, f"{key}:{name}")


def test_each_model_replaces_its_own_outline(built):
    """Nothing stands twice: the outline is in `suppress`."""
    key, P, model = built
    assert P["outline"] in P["suppress"]
