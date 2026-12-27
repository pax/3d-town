"""Landmarks of Suceava and Târgu Mureș, brief 156 (docs/specs/landmarks-ten-places.md section 41): parameter sets of the
`composed` model. The outlines in landmark_outlines_156.json are the OSM ones of 2026-12-27 in the local frame of each landmark."""
import json
from pathlib import Path

import pytest
from shapely import affinity
from shapely.geometry import Polygon

from pipeline import landmarks as lm

from test_landmarks import assert_closed_outward
from test_landmarks_sighisoara import steep

HERE = Path(__file__).parent
TOWNS = {"suceava": ["biserica_sf_gheorghe_suceava", "palatul_administrativ_suceava"],
         "targu-mures": ["catedrala_inaltarea_tm", "prefectura_tm"]}
MODELS = [(t, k) for t, keys in TOWNS.items() for k in keys]
OUTLINES = json.loads((HERE / "landmark_outlines_156.json").read_text())


def cfg_of(town):
    return lm.load_landmarks(HERE.parents[1] / f"towns/{town}/overrides/landmarks.yaml")


def outline(osm):
    """The outline in scene metres: the stored ring is in the local frame, so turn and move it back."""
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
    cfg = cfg_of(town)
    assert set(TOWNS[town]) <= {k for k, v in cfg.items() if isinstance(v, dict) and "outline" in v}


def test_height_and_triangle_budget(built):
    key, P, model = built
    assert model.max_h == pytest.approx(P["height_m"], abs=0.01)
    assert 200 <= model.triangles <= 5000, key      # the budget of one landmark (landmarks.md 1.3)


def test_solid_pieces_are_closed_and_point_outwards(built):
    """Painted openings and the diamonds of the tiled roofs (`marks`) are flat polygons; all other pieces are closed solids."""
    key, P, model = built
    flat = {q["id"] for q in P["pieces"] if q["type"] == "marks"}
    for name, m, _ in model.local.items:
        if not name.startswith(("OP.", "CK.")) and name.split(".")[0] not in flat:
            assert_closed_outward(m, f"{key}:{name}")


def test_each_model_replaces_its_own_outline(built):
    """Nothing stands twice: the outline is in `suppress`."""
    key, P, model = built
    assert P["outline"] in P["suppress"]
