"""Corvin Castle towers (brief 79, docs/specs/landmarks-hunedoara.md): guard, hull roof on a notched outline, closed mesh, budget, suppression."""
import json
from pathlib import Path

import numpy as np
import pytest
from shapely import affinity
from shapely.geometry import Polygon

from pipeline import fortified, landmarks as lm
from pipeline.scene import Building
from pipeline.terrain import Terrain

HERE = Path(__file__).parent
YAML = HERE.parents[1] / "towns/hunedoara/overrides/landmarks.yaml"
OUTLINES = json.loads((HERE / "landmark_outlines_hunedoara.json").read_text())
CFG = lm.load_landmarks(YAML)
POLYS = {k: Polygon(v["ring"]) for k, v in OUTLINES.items()}
GATE, NEB = "hunedoara_turnul_poarta", "hunedoara_turnul_neboisa"
BUDGET = 500           # spec 6: each tower under 500 triangles


def hill(slope=0.05):
    n = 200
    ax = -1000 + 10 * np.arange(n + 1)
    X, _ = np.meshgrid(ax, ax)
    return Terrain(1000, 10, 300 + slope * X, 300.0)


def build(key, polys=POLYS, t=None):
    return fortified.build_castle_tower(key, CFG, polys, t or hill())


def edges_closed(mesh):
    """Every edge of the triangle soup is shared by exactly two triangles (edges matched by rounded coordinates)."""
    cnt = {}
    for tri in np.round(mesh.reshape(-1, 3, 3), 4):
        for i in range(3):
            e = tuple(sorted((tuple(tri[i]), tuple(tri[(i + 1) % 3]))))
            cnt[e] = cnt.get(e, 0) + 1
    return cnt


def test_the_area_guard_stops_a_changed_outline():
    for key in (GATE, NEB):
        o = CFG[key]["outline"]
        build(key)
        with pytest.raises(lm.LandmarkError, match=o):
            build(key, {**POLYS, o: affinity.scale(POLYS[o], 1.05, 1.05, origin="centroid")})      # +10 % area


def test_the_notched_gate_outline_gets_one_apex_on_the_hull():
    model, _, _ = build(GATE)
    (_, roof), = [(n, m) for n, m, _ in model.parts if n == "tower.roof"]
    peak = roof[..., 1].max()
    tops = roof.reshape(-1, 3)[np.isclose(roof.reshape(-1, 3)[:, 1], peak)]
    assert len(np.unique(tops.round(4), axis=0)) == 1                    # one apex
    gal = POLYS[CFG[GATE]["outline"]].buffer(CFG[GATE]["overhang"], join_style="mitre")
    assert not gal.equals(gal.convex_hull)                              # the outline is notched
    def foot(mesh):
        pts = mesh.reshape(-1, 3)
        return Polygon(np.unique(pts[np.isclose(pts[:, 1], mesh[..., 1].min())][:, [0, 2]].round(4), axis=0) * [1, -1]).convex_hull
    side = CFG[GATE]["spire_side_m"]
    assert foot(roof).area == pytest.approx(side * side, rel=0.01)                                  # the spire stands on the square
    (_, skirt), = [(n, m) for n, m, _ in model.parts if n == "tower.skirt"]
    assert foot(skirt).area == pytest.approx(gal.convex_hull.minimum_rotated_rectangle.area, rel=0.01)   # the skirt covers the hull


def test_the_roof_mesh_is_closed_for_a_notched_outline_with_hull_and_for_a_plain_one():
    for key in (GATE, NEB):
        model, _, _ = build(key)
        roof = next(m for n, m, _ in model.parts if n == "tower.roof")
        assert set(edges_closed(roof).values()) == {2}


def test_the_default_roof_base_is_the_old_behaviour():
    parts_a, parts_b = lm.Parts(), lm.Parts()
    poly = POLYS[CFG[NEB]["outline"]]
    T = {"wall_h": 10.0, "gallery_top": 12.0, "overhang": 0.5, "roof_top": 20.0, "foot": 0.5}
    colors = CFG[NEB]["colors"]
    fortified.tower(parts_a, "t", poly, 0.0, T, colors)
    fortified.tower(parts_b, "t", poly, 0.0, {**T, "roof_base": "gal"}, colors)
    assert [(n, m.tobytes()) for n, m, _ in parts_a.items] == [(n, m.tobytes()) for n, m, _ in parts_b.items]


def test_heights_budget_and_determinism():
    for key in (GATE, NEB):
        P = CFG[key]
        a, _, _ = build(key)
        b, _, _ = build(key)
        assert a.triangles < BUDGET
        assert a.max_h == pytest.approx(P["roof_top"] + P["finial"], abs=0.01)
        assert P["height_m"] == pytest.approx(a.max_h, abs=0.01)
        assert [(n, m.tobytes()) for n, m, _ in a.parts] == [(n, m.tobytes()) for n, m, _ in b.parts]


def test_the_gate_tower_stands_above_the_gallery_and_the_neboisa_shaft_has_no_gallery():
    g, _, _ = build(GATE)
    gal = next(m for n, m, _ in g.parts if n == "tower.gallery")
    assert gal[..., 1].max() - g.base_y == pytest.approx(CFG[GATE]["gallery_top"], abs=0.01)
    n, _, _ = build(NEB)
    assert np.ptp(next(m for nm, m, _ in n.parts if nm == "tower.gallery")[..., 1]) < 0.02


def test_the_hook_replaces_the_two_outlines_with_one_landmark_record_each():
    items = list(POLYS.items())
    bs = [Building(fid=i + 1, osm=k, poly=p, tags={"building": "yes"}) for i, (k, p) in enumerate(POLYS.items())]
    bs.append(Building(fid=9, osm="way/1", poly=Polygon([(0, 0), (5, 0), (5, 5)]), tags={"building": "yes"}))
    out = lm.apply_landmarks(YAML, bs, items, hill())
    assert sorted(b.osm for b in out) == sorted(["way/1", *POLYS])
    for b in out:
        if b.osm in POLYS:
            assert (b.kind, b.height_method) == ("landmark", "landmark_model")
    assert next(b.fid for b in out if b.osm == "way/253868802") == 1
