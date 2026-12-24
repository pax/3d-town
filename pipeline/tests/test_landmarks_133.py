"""Landmarks of brief 133 (docs/specs/landmarks-ten-places.md section 21): parameter sets of the `composed` model.
The outlines in landmark_outlines_133.json are the OSM ones of 2026-12-24 in the local frame of each landmark."""
import json
from pathlib import Path

import pytest
from shapely import affinity
from shapely.geometry import Polygon

from pipeline import landmarks as lm

from test_landmarks import assert_closed_outward
from test_landmarks_sighisoara import steep

HERE = Path(__file__).parent
OUTLINES = json.loads((HERE / "landmark_outlines_133.json").read_text())
KEYS = [("oradea", "primaria"), ("oradea", "vulturul_negru"), ("oradea", "teatru"), ("oradea", "biserica_luna"),
        ("timisoara", "catedrala_mitropolitana"), ("timisoara", "teatrul_national"),
        ("baia-mare", "turnul_stefan"), ("ploiesti", "halele_centrale"), ("ploiesti", "palatul_culturii")]
EXTRA = {"primaria": ["way/1207602388"], "halele_centrale": ["way/952600267"]}      # parts and separate outlines that the model includes


def outline(osm):
    """The outline in scene metres: the stored ring is in the local frame, so turn and move it back."""
    o = OUTLINES[osm]
    p = affinity.rotate(Polygon(o["ring"], o["holes"]), o["angle_deg"], origin=(0, 0))
    return affinity.translate(p, o["centroid"][0] - p.centroid.x, o["centroid"][1] - p.centroid.y)


@pytest.fixture(scope="module", params=KEYS, ids=[k for _, k in KEYS])
def built(request):
    town, key = request.param
    cfg = lm.load_landmarks(HERE.parents[1] / f"towns/{town}/overrides/landmarks.yaml")
    p = outline(cfg[key]["outline"])
    return key, cfg[key], lm.build_model(key, cfg, p, p, steep())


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


def test_each_model_starts_at_the_foot(built):
    key, P, model = built
    low = min(m[..., 2].min() for _, m, _ in model.local.items)
    assert low == pytest.approx(-0.5 - model.floor, abs=1e-9), key


def test_each_model_replaces_its_own_outline(built):
    """Nothing stands twice: the outline and the included outlines are in `suppress`."""
    key, P, model = built
    assert sorted(P["suppress"]) == sorted([P["outline"], *EXTRA.get(key, [])])
