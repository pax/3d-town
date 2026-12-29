"""Landmarks of Yogyakarta, brief 139 (docs/specs/landmarks-ten-places.md section 35): parameter sets of the `composed` model.
The outlines in landmark_outlines_139.json are the OSM ones of 2026-12-24 in the local frame of each landmark."""
import json
from pathlib import Path

import pytest
from shapely import affinity
from shapely.geometry import Polygon, box

from pipeline import landmarks as lm

from test_landmarks import assert_closed_outward
from test_landmarks_sighisoara import steep

HERE = Path(__file__).parent
CFG = HERE.parents[1] / "towns/yogyakarta/overrides/landmarks.yaml"
OUTLINES = {**json.loads((HERE / "landmark_outlines_139.json").read_text()), **json.loads((HERE / "landmark_outlines_147.json").read_text())}
KEYS = ["tugu_pal_putih", "bangsal_pagelaran", "taman_sari", "benteng_vredeburg", "balairung_ugm", "masjid_gedhe", "stasiun_yogyakarta",
        "bangsal_kencana", "bangsal_siti_hinggil", "gedung_agung"]        # the last three: brief 147
EXTRA = {"taman_sari": ["way/610107730"], "benteng_vredeburg": ["way/1266553553"], "masjid_gedhe": ["way/1086011409"]}
SMALL = {"tugu_pal_putih": 400, "bangsal_kencana": 300, "bangsal_siti_hinggil": 200, "gedung_agung": 300}        # a small monument or an open pavilion needs fewer than 600 triangles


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


def test_the_file_has_these_models():
    cfg = lm.load_landmarks(CFG)      # brief 159 adds more; its own tests hold their keys
    assert set(KEYS) <= {k for k, v in cfg.items() if isinstance(v, dict) and "outline" in v}


def test_height_and_triangle_budget(built):
    key, P, model = built
    assert model.max_h == pytest.approx(P["height_m"], abs=0.01)
    assert SMALL.get(key, 600) <= model.triangles <= 3000, key


def test_solid_pieces_are_closed_and_point_outwards(built):
    """Painted openings are flat polygons; all other pieces are closed solids."""
    key, P, model = built
    for name, m, _ in model.local.items:
        if not name.startswith(("OP.", "CK.")):
            assert_closed_outward(m, f"{key}:{name}")


def test_each_model_replaces_its_own_outline(built):
    """Nothing stands twice: the outline and the included outlines are in `suppress`."""
    key, P, model = built
    assert sorted(P["suppress"]) == sorted([P["outline"], *EXTRA.get(key, [])])


def test_an_area_outline_is_found_among_the_areas(tmp_path):
    """Brief 139: `area_outline: true` takes an outline that is no building from `areas`. Without the flag the entry is skipped."""
    cfg = lm.load_landmarks(CFG)
    P = cfg["tugu_pal_putih"]
    area = outline(P["outline"])
    other = ("way/1", box(0, 0, 1, 1))
    built = lm.apply_landmarks(CFG, [], [other], steep(), areas=[(P["outline"], area)])
    assert [b.osm for b in built] == [P["outline"]]
    assert built[0].open_ground        # the outline does not count as a neighbour for the party walls
    assert lm.apply_landmarks(CFG, [], [other], steep()) == []


def test_the_overview_can_leave_out_small_triangles(built):
    """Brief 159, `overview_landmark_skip`: the far view gets lighter, the height and the tile model stay."""
    key, P, model = built
    whole = model.arrays()
    model.overview_skip = (2.0, 5.0)
    far, near = model.arrays(overview=True), model.arrays()
    model.overview_skip = None
    assert len(near[1]) == len(whole[1]) and 0 < len(far[1]) <= len(whole[1])
