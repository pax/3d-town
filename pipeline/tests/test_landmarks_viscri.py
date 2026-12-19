"""Viscri fortified church (brief 73, docs/specs/landmarks-viscri.md): frame guard, band roof, determinism, budget, suppression."""
import json
from pathlib import Path

import numpy as np
import pytest
from shapely import affinity
from shapely.geometry import Point, Polygon
from shapely.ops import unary_union

from pipeline import fortified, landmarks as lm
from pipeline.scene import Building
from pipeline.terrain import Terrain

HERE = Path(__file__).parent
YAML = HERE.parents[1] / "towns/viscri/overrides/landmarks.yaml"
OUTLINES = json.loads((HERE / "landmark_outlines_viscri.json").read_text())
CFG = lm.load_landmarks(YAML)
KEY = "viscri_biserica_fortificata"
P = CFG[KEY]
POLYS = {k: Polygon(v["ring"]) for k, v in OUTLINES.items()}
CHURCH = POLYS[P["outline"]]
BUDGET = 2000          # spec 7: about 2,000 triangles for the whole instance


def hill(slope_x=0.03, bump=0.0):
    """Ground around the church: a plane, and a bump of `bump` m that is highest inside the ring (the inner side lies above the outer side)."""
    n = 200
    ax = -1000 + 10 * np.arange(n + 1)
    X, Y = np.meshgrid(ax, ax)
    c = CHURCH.centroid
    return Terrain(1000, 10, 540 + slope_x * X + bump * np.exp(-((X - c.x) ** 2 + (Y - c.y) ** 2) / (2 * 18.0 ** 2)), 540.0)


@pytest.fixture(scope="module", params=[(0.03, 0.0), (0.0, 7.0), (0.06, 0.0)], ids=["plane", "mound", "steep"])
def built(request):
    t = hill(*request.param)
    model, zone, info = fortified.build_fortified(KEY, CFG, POLYS, CHURCH, t)
    return model, zone, info, t


def part(model, prefix):
    return [(n, m) for n, m, _ in model.parts if n.startswith(prefix)]


def test_the_frame_guard_stops_a_changed_church_outline():
    t = hill()
    with pytest.raises(lm.LandmarkError, match="OSM changed"):
        fortified.build_fortified(KEY, CFG, POLYS, affinity.scale(CHURCH, 1.05, 1.05, origin="centroid"), t)       # +10 % area
    with pytest.raises(lm.LandmarkError, match="frame angle"):
        fortified.build_fortified(KEY, CFG, POLYS, affinity.rotate(CHURCH, 3.0, origin="centroid"), t)
    bad = {**POLYS, P["ring"]["outline"]: affinity.scale(POLYS[P["ring"]["outline"]], 1.1, 1.1, origin="centroid")}
    with pytest.raises(lm.LandmarkError, match="ring outline"):
        fortified.build_fortified(KEY, CFG, bad, CHURCH, t)


def test_the_live_church_outline_passes_the_guard():
    assert lm.check_guard(P["name"], CHURCH, CHURCH, P["expect"], CFG["guard"]) == pytest.approx(P["expect"]["angle_deg"], abs=0.05)


def test_the_lean_to_never_slopes_outward(built):
    model, _, info, t = built
    court = unary_union([POLYS[P["ring"]["outline"]], POLYS[P["gate"]["outline"]]])
    court = Polygon(court.exterior) if court.geom_type == "Polygon" else court
    (_, roof), = part(model, "ring.roof")
    assert len(roof) > 20
    bad = 0
    for tri in roof:
        x, y, z = tri[:, 0], -tri[:, 2], tri[:, 1]                  # scene: (east, up, -north)
        a, b, c = np.column_stack([x, y, z])
        n = np.cross(b - a, c - a)
        assert n[2] > 0, "a roof triangle faces down"
        g = np.array([-n[0] / n[2], -n[1] / n[2]])
        cen = np.array([x.mean(), y.mean()])
        q = CHURCH.exterior.interpolate(CHURCH.exterior.project(Point(*cen)))
        to_church = np.array([q.x, q.y]) - cen
        if np.linalg.norm(g) > 1e-9 and g @ to_church / np.linalg.norm(to_church) > fortified.SLOPE_TOL * max(1.0, np.linalg.norm(g)):
            bad += 1
    assert bad == 0
    assert info["ring"]["outer_h"][0] >= P["ring"]["eave_h"] - 1e-3      # nowhere lower than the eave height over the terrain


def test_the_hall_roof_stays_inside_the_church_outline(built):
    model, _, info, _ = built
    (_, roof), = part(model, "hall.roof")
    xy = np.column_stack([roof[..., 0].ravel(), -roof[..., 2].ravel()])
    assert all(CHURCH.buffer(0.05).contains(Point(p)) for p in xy[::5])
    assert info["hall_ridge_m"] == pytest.approx(5.0 * np.tan(np.radians(P["hall"]["pitch_deg"])), abs=1.5)        # ridge over the eave: half the width times the pitch


def test_the_model_is_deterministic():
    t = hill()
    a, b = (fortified.build_fortified(KEY, CFG, POLYS, CHURCH, t)[0] for _ in range(2))
    assert [(n, m.tobytes()) for n, m, _ in a.parts] == [(n, m.tobytes()) for n, m, _ in b.parts]


def test_budget_height_and_parts(built):
    model, zone, info, _ = built
    assert model.triangles <= BUDGET
    names = {n.split(".")[0] for n, _, _ in model.parts}
    assert {"keep", "hall", "ring", "gate", "tower3", "tower4", "tower5", "tower6", "lowwall"} <= names
    assert len(part(model, "hall.buttress")) == P["hall"]["buttress"]["n"]
    keep = part(model, "keep.finial")[0][1]
    ground = min(m[..., 1].min() for n, m in part(model, "keep.walls"))
    assert keep[..., 1].max() - ground == pytest.approx(P["height_m"] + CFG["foot_m"], abs=0.01)       # the finial over the foot of the keep walls
    assert zone.contains(POLYS[P["gate"]["outline"]].representative_point())


def test_the_hook_suppresses_the_three_ways_and_the_buildings_inside_the_ring():
    ring = POLYS[P["ring"]["outline"]]
    items = [(k, p) for k, p in POLYS.items()]
    bs = [Building(fid=i + 1, osm=k, poly=p, tags=OUTLINES[k]["tags"]) for i, (k, p) in enumerate(POLYS.items())]
    inside = Polygon(ring.exterior).buffer(-1).representative_point()
    bs.append(Building(fid=4, osm="way/9", poly=inside.buffer(0.5), tags={"building": "yes"}))     # a shed in the courtyard
    far = Point(CHURCH.centroid.x + 60, CHURCH.centroid.y).buffer(2)
    bs.append(Building(fid=5, osm="way/10", poly=far, tags={"building": "yes"}))
    out = lm.apply_landmarks(YAML, bs, items, hill())
    assert sorted(b.osm for b in out) == ["way/10", P["outline"]]
    rec = next(b for b in out if b.osm == P["outline"])
    assert (rec.kind, rec.height_method, rec.height_m) == ("landmark", "landmark_model", P["height_m"])
