"""Landmarks of Yogyakarta, brief 159 part B (docs/specs/landmarks-ten-places.md section 35.3): the campus, the gates of Taman Sari,
the bastions and gates of the Kraton. The outlines in landmark_outlines_159b.json are the OSM ones of 2026-12-24 in the local frame of each landmark."""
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
CFG = HERE.parents[1] / "towns/yogyakarta/overrides/landmarks.yaml"
OUTLINES = json.loads((HERE / "landmark_outlines_159b.json").read_text())
BASTIONS = ["pojok_beteng_lor", "pojok_beteng_kulon", "pojok_beteng_lor_wetan", "pojok_beteng_wetan"]
GATES = ["plengkung_gading", "plengkung_wijilan"]
MODELS = ["grha_sabha_pramana", "masjid_kampus_ugm", "menara_masjid_kampus", "gapura_agung"]
EXTRA = {"masjid_kampus_ugm": ["way/265567219", "way/265567220"]}     # the covered walks to the pavilions
WALL = (237, 232, 220)


def outline(osm):
    """The outline in scene metres: the stored ring is in the local frame, so turn and move it back."""
    o = OUTLINES[osm]
    p = affinity.rotate(Polygon(o["ring"], o["holes"]), o["angle_deg"], origin=(0, 0))
    return affinity.translate(p, o["centroid"][0] - p.centroid.x, o["centroid"][1] - p.centroid.y)


def build(key):
    cfg = lm.load_landmarks(CFG)
    p = outline(cfg[key]["outline"])
    return cfg[key], lm.build_model(key, cfg, p, p, steep())


@pytest.fixture(scope="module", params=MODELS + BASTIONS + GATES)
def built(request):
    return (request.param, *build(request.param))


def test_height_and_triangle_budget(built):
    key, P, model = built
    assert model.max_h == pytest.approx(P["height_m"], abs=0.01)
    low, high = (50, 600) if key in BASTIONS else (50, 1000) if key in GATES else (600, 2500)
    assert low <= model.triangles <= high, key


def test_solid_pieces_are_closed_and_point_outwards(built):
    key, P, model = built
    for name, m, _ in model.local.items:
        if not name.startswith(("OP.", "CK.")):
            assert_closed_outward(m, f"{key}:{name}")


def test_each_model_replaces_its_own_outline(built):
    key, P, model = built
    assert sorted(P["suppress"]) == sorted([P["outline"], *EXTRA.get(key, [])])


@pytest.mark.parametrize("key", BASTIONS + GATES)
def test_bastions_and_gates_have_the_colour_of_the_wall(key):
    """The masonry is white. The deck, the cornices and the relief of the gables have their own tones (section 35.4)."""
    _, model = build(key)
    colours = {tuple(c) for n, _, c in model.local.items if n.startswith(("platform", "gate", "parapet", "turret")) or ".pil" in n or ".lobes" in n}
    assert colours == {WALL}


@pytest.mark.parametrize("key,axis", [("plengkung_gading", "v"), ("plengkung_wijilan", "u")])
def test_the_road_passes_through_a_gate(key, axis):
    """No triangle of the gate crosses a box 2.4 m wide and 2.5 m high in the middle of the passage, from end to end."""
    P, model = build(key)
    q = next(p for p in P["pieces"] if p["type"] == "archway")
    assert q["axis"] == axis
    mid = sum(q["open"]) / 2
    across = 0 if axis == "v" else 1                   # the local coordinate that runs across the road
    for name, m, _ in model.local.items:
        lo, hi = m.min(1), m.max(1)
        inside = (hi[:, across] > mid - 1.2) & (lo[:, across] < mid + 1.2) & (lo[:, 2] < 2.5) & (hi[:, 2] > 0.1)
        flat = np.ptp(m[..., across], axis=1) < 1e-6    # a side wall of the passage lies outside this band
        assert not (inside & ~flat).any(), name
