"""Landmarks of brief 138 (docs/specs/landmarks-ten-places.md section 34): parameter sets of the `composed` model.
The outlines in landmark_outlines_138.json are the OSM ones of 2026-12-25 in the local frame of each landmark."""
import json
from pathlib import Path

import pytest
from shapely import affinity
from shapely.geometry import Polygon

from pipeline import landmarks as lm

from test_landmarks import assert_closed_outward
from test_landmarks_sighisoara import steep

HERE = Path(__file__).parent
OUTLINES = json.loads((HERE / "landmark_outlines_138.json").read_text())
KEYS = [("sibiu", k) for k in ("catedrala_ortodoxa_sibiu", "biserica_catolica_sibiu", "turn_catolic_sibiu", "palatul_brukenthal",
                               "turnul_pielarilor", "turnul_archebuzierilor", "turnul_dulgherilor")] + [("targu-mures", "bastionul_portii")]
KEYS += [("galati", k) for k in ("prefectura_galati", "biserica_catolica_galati", "biserica_sf_nicolae_galati")]
KEYS += [("braila", k) for k in ("biserica_sf_nicolae_braila", "castelul_de_apa")]
# the one record of the tower group that stands at this tower; the two tower parts of the Roman Catholic church
EXTRA = {"turnul_archebuzierilor": ["relation/2865515"], "biserica_catolica_galati": ["way/850576828", "way/850576829"]}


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
    """The four small towers have less than 600 triangles: there is nothing more to draw."""
    key, P, model = built
    assert model.max_h == pytest.approx(P["height_m"], abs=0.01)
    assert 200 <= model.triangles <= 2500, key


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
    key, P, model = built
    assert sorted(P["suppress"]) == sorted([P["outline"], *EXTRA.get(key, [])])
