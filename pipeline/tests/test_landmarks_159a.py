"""Landmarks of Yogyakarta, brief 159 part A (docs/specs/landmarks-ten-places.md section 35.2): the Titik Nol corner, Pasar Prawirotaman, Gramedia Sudirman.
The outlines in landmark_outlines_159a.json are the OSM ones of 2026-12-24 in the local frame of each landmark."""
import json
from pathlib import Path

import pytest
import shapely
from shapely import affinity
from shapely.geometry import Polygon

from pipeline import landmarks as lm

from test_landmarks import assert_closed_outward
from test_landmarks_sighisoara import steep

HERE = Path(__file__).parent
CFG = HERE.parents[1] / "towns/yogyakarta/overrides/landmarks.yaml"
OUTLINES = json.loads((HERE / "landmark_outlines_159a.json").read_text())
KEYS = ["bni_titik_nol", "javasche_bank", "kantor_pos", "pasar_prawirotaman", "gramedia_sudirman"]


def outline(osm):
    """The outline in scene metres: the stored ring is in the local frame, so turn and move it back."""
    o = OUTLINES[osm]
    p = affinity.rotate(Polygon(o["ring"], o["holes"]), o["angle_deg"], origin=(0, 0))
    return affinity.translate(p, o["centroid"][0] - p.centroid.x, o["centroid"][1] - p.centroid.y)


@pytest.fixture(scope="module", params=KEYS)
def built(request):
    cfg = lm.load_landmarks(CFG)
    p = outline(cfg[request.param]["outline"])
    return request.param, cfg[request.param], lm.build_model(request.param, cfg, p, p, steep())


def test_height_and_triangle_budget(built):
    key, P, model = built
    assert model.max_h == pytest.approx(P["height_m"], abs=0.01)
    assert 600 <= model.triangles <= 2500, key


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


def test_the_model_stays_on_its_plot(built):
    """No wall leaves the OSM outline by more than the eaves and the porches (3 m)."""
    key, P, model = built
    zone = outline(P["outline"]).buffer(3.0)
    for name, m, _ in model.parts:
        assert shapely.contains_xy(zone, m[..., 0].ravel(), -m[..., 2].ravel()).all(), f"{key}:{name}"
