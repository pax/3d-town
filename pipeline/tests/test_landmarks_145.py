"""Landmarks of Arad and Piatra-Neamț, brief 145 (docs/specs/landmarks-ten-places.md section 37): parameter sets of the `composed` model.
The outlines in landmark_outlines_145.json are the OSM ones of 2026-12-25 in the local frame of each landmark."""
import json
from pathlib import Path

import pytest
from shapely import affinity
from shapely.geometry import Polygon, box

from pipeline import landmarks as lm

from test_landmarks import assert_closed_outward
from test_landmarks_sighisoara import steep

HERE = Path(__file__).parent
TOWNS = HERE.parents[1] / "towns"
OUTLINES = json.loads((HERE / "landmark_outlines_145.json").read_text())
KEYS = {"palatul_administrativ": "arad", "palatul_cultural": "arad", "turnul_stefan": "piatra-neamt", "biserica_sf_ioan": "piatra-neamt"}

def config(key):
    return lm.load_landmarks(TOWNS / KEYS[key] / "overrides/landmarks.yaml")


def outline(osm):
    """The outline in scene metres: the stored ring is in the local frame, so turn and move it back."""
    o = OUTLINES[osm]
    p = affinity.rotate(Polygon(o["ring"], o["holes"]), o["angle_deg"], origin=(0, 0))
    return affinity.translate(p, o["centroid"][0] - p.centroid.x, o["centroid"][1] - p.centroid.y)


@pytest.fixture(scope="module", params=KEYS)
def built(request):
    cfg = config(request.param)
    p = outline(cfg[request.param]["outline"])
    return request.param, cfg[request.param], lm.build_model(request.param, cfg, p, p, steep())


@pytest.mark.parametrize("town", sorted(set(KEYS.values())))
def test_the_file_has_these_models(town):
    cfg = lm.load_landmarks(TOWNS / town / "overrides/landmarks.yaml")
    assert {k for k, t in KEYS.items() if t == town} <= {k for k, v in cfg.items() if isinstance(v, dict) and "outline" in v}      # brief 150 adds two in Arad


def test_height_and_triangle_budget(built):
    key, P, model = built
    assert model.max_h == pytest.approx(P["height_m"], abs=0.01)
    assert 600 <= model.triangles <= 3000, key


def test_solid_pieces_are_closed_and_point_outwards(built):
    """Painted openings are flat polygons; all other pieces are closed solids."""
    key, P, model = built
    for name, m, _ in model.local.items:
        if not name.startswith(("OP.", "CK.")):
            assert_closed_outward(m, f"{key}:{name}")


def test_each_model_replaces_its_own_outline(built):
    """Nothing stands twice: the outline and the included outlines are in `suppress`."""
    key, P, model = built
    assert sorted(P["suppress"]) == [P["outline"]]
