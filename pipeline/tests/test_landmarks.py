import json
from pathlib import Path

import numpy as np
import pytest
import shapely
from shapely import affinity
from shapely.geometry import Polygon
import trimesh

from pipeline import landmarks as lm
from pipeline.scene import Building, build_scene
from pipeline.terrain import Terrain

HERE = Path(__file__).parent
YAML = HERE.parents[1] / "towns/brasov/overrides/landmarks.yaml"
OUTLINES = json.loads((HERE / "landmark_outlines.json").read_text())
CFG = lm.load_landmarks(YAML)
BUDGET = 5000


def poly(osm):
    return Polygon(OUTLINES[osm]["ring"])


def terrain():
    n = 50
    ax = -250 + 10 * np.arange(n + 1)
    X, _ = np.meshgrid(ax, ax)
    return Terrain(250, 10, 600 + 0.03 * X, 600.0)


def mesh_of(tris):
    t = np.asarray(tris).reshape(-1, 3)
    m = trimesh.Trimesh(vertices=t, faces=np.arange(len(t)).reshape(-1, 3), process=False)
    m.merge_vertices()
    return m


def assert_closed_outward(tris, name=""):
    m = mesh_of(tris)
    assert m.is_watertight, f"{name}: not watertight"
    assert m.is_winding_consistent, f"{name}: inconsistent winding"
    assert m.volume > 0, f"{name}: normals point inward"


@pytest.fixture(scope="module", params=["casa_sfatului", "biserica_neagra"])
def built(request):
    P = CFG[request.param]
    model = lm.build_model(request.param, CFG, poly(P["outline"]), poly(P["frame_part"]), terrain())
    return request.param, P, model


# ---- primitives

PRIMS = {
    "prism": lambda: lm.prism([(0, 0), (4, 0), (4, 3), (1, 5), (0, 3)], 0, 2),
    "prism_hole": lambda: lm.prism(Polygon([(0, 0), (10, 0), (10, 10), (0, 10)], [[(3, 3), (3, 7), (7, 7), (7, 3)]]), 1, 3),
    "box": lambda: lm.box(0, 2, 0, 3, 0, 4),
    "frustum": lambda: lm.frustum([(0, 0), (4, 0), (4, 4), (0, 4)], 0, [(1, 1), (3, 1), (3, 3), (1, 3)], 5),
    "frustum_squinch": lambda: lm.frustum(*lm._rect_to_octagon((0, 10, 0, 10), (5, 5), 3)[:1], 0, lm._rect_to_octagon((0, 10, 0, 10), (5, 5), 3)[1], 4),
    "hip_u": lambda: lm.hip_roof((0, 20, 0, 8), 5, 9),
    "hip_v": lambda: lm.hip_roof((0, 8, 0, 20), 5, 9),
    "gable_u": lambda: lm.gable_roof((0, 20, 0, 8), 5, 9, "u"),
    "gable_v": lambda: lm.gable_roof((0, 8, 0, 20), 5, 9, "v"),
    "cone": lambda: lm.cone([(0, 0), (4, 0), (4, 4), (0, 4)], 0, (2, 2), 6),
    "cone_arc": lambda: lm.cone([(0, -3), (3, -2), (4, 0), (3, 2), (0, 3)], 0, (0, 0), 5),
    "octagon_prism": lambda: lm.prism(lm.octagon(1, 2, 3), 0, 4),
    "slab": lambda: lm.slab([(0, 0), (6, 0), (6, 3), (3, 5), (0, 3)], 1, 2),
    "panel": lambda: lm.panel(("v", -5.0, -1), (0, 3, 2, 5), 0.0, 0.05),
}


@pytest.mark.parametrize("name", PRIMS)
def test_primitive_is_closed_with_outward_normals(name):
    assert_closed_outward(PRIMS[name](), name)


def test_octagon_vertex_at_22_5_degrees():
    o = lm.octagon(0, 0, 2.0)
    assert len(o) == 8
    assert np.degrees(np.arctan2(o[0, 1], o[0, 0])) == pytest.approx(22.5)
    assert np.allclose(np.linalg.norm(o, axis=1), 2.0)


def test_hip_roof_ridge_and_pitch():
    m = lm.hip_roof((-11.89, 11.89, -7.91, 9.41), 14.5, 21.0)
    ridge = m[m[..., 2] > 20.9][:, :2]
    assert ridge[:, 0].min() == pytest.approx(-3.23, abs=0.01) and ridge[:, 0].max() == pytest.approx(3.23, abs=0.01)
    assert np.allclose(ridge[:, 1], 0.75)


# ---- models

def test_models_are_closed_in_the_scene_frame(built):
    key, P, model = built
    for name, tris, _ in model.parts:
        assert_closed_outward(tris, f"{key}/{name}")


def test_triangle_budget(built):
    key, P, model = built
    assert 0 < model.triangles <= BUDGET


def test_highest_point_is_height_m(built):
    key, P, model = built
    top = max(m[..., 1].max() for _, m, _ in model.parts) - model.base_y
    assert top == pytest.approx(P["height_m"], abs=0.01)
    assert model.max_h == pytest.approx(P["height_m"], abs=0.01)


def test_footprint_stays_in_outline_buffer(built):
    key, P, model = built
    out = poly(P["outline"])
    near, wide = out.buffer(1.5), out.buffer(2.5)        # buttresses stand 1.8 to 2.0 m outside the wall
    for name, tris, _ in model.parts:
        v = tris.reshape(-1, 3)
        zone = wide if name.startswith(("B6", "B8")) else near
        assert shapely.contains_xy(zone, v[:, 0], -v[:, 2]).all(), name


def test_wall_foot_is_below_the_lowest_terrain(built):
    key, P, model = built
    wall = [m for n, m, _ in model.parts if n in ("C1", "B1")][0]
    assert wall[..., 1].min() == pytest.approx(model.base_y - CFG["foot_m"], abs=1e-6)


def test_model_sits_on_the_outline_centre(built):
    key, P, model = built
    c = poly(P["outline"]).centroid
    xs = np.concatenate([m[..., 0].ravel() for _, m, _ in model.parts])
    assert abs((xs.min() + xs.max()) / 2 - c.x) < 25 and xs.min() < c.x < xs.max()
    assert tuple(np.round([c.x, c.y], 2)) == pytest.approx(tuple(P["expect"]["centroid"]), abs=0.01)


# ---- guard

@pytest.mark.parametrize("key", ["casa_sfatului", "biserica_neagra"])
def test_guard_fails_on_a_changed_outline(key):
    P = CFG[key]
    out, part = poly(P["outline"]), poly(P["frame_part"])
    lm.check_guard(P["name"], out, part, P["expect"], CFG["guard"])             # passes on the live numbers
    with pytest.raises(lm.LandmarkError, match="area"):
        lm.check_guard(P["name"], affinity.scale(out, 1.05, 1.05), part, P["expect"], CFG["guard"])
    with pytest.raises(lm.LandmarkError, match="angle"):
        lm.check_guard(P["name"], out, affinity.rotate(part, 3.0, origin="centroid"), P["expect"], CFG["guard"])


# ---- hook

def town_buildings():
    items = [(osm, poly(osm)) for osm in OUTLINES]
    bs = []
    for k, (osm, p) in enumerate(items, start=10):
        bs.append(Building(fid=k, osm=osm, poly=p, tags=OUTLINES[osm]["tags"]))
    far = Polygon([(100, 100), (110, 100), (110, 110), (100, 110)])
    bs.append(Building(fid=1, osm="way/1", poly=far, tags={"building": "yes"}))
    # an unlisted part inside the Black Church outline: the general rule removes it
    rp = poly("way/866090450").representative_point()
    bs.append(Building(fid=2, osm="way/2", poly=rp.buffer(1.0), tags={"building:part": "yes"}))
    return bs, items


def test_hook_suppresses_parts_and_writes_the_landmarks_layer():
    bs, items = town_buildings()
    out = lm.apply_landmarks(YAML, bs, items, terrain())
    by_osm = {b.osm: b for b in out}
    assert set(by_osm) == {"way/1", "way/287371398", "way/866090450"}
    for key, osm in (("casa_sfatului", "way/287371398"), ("biserica_neagra", "way/866090450")):
        b = by_osm[osm]
        assert (b.kind, b.height_method, b.roof_shape) == ("landmark", "landmark_model", "landmark")
        assert b.height_source == {"dataset": "docs/specs/landmarks.md", "id": key}
        assert b.height_m == CFG[key]["height_m"] and b.eave_m == CFG[key]["eave_m"]
    layers, _ = build_scene(out, terrain(), [], [], 1)
    assert 2 not in {b.fid for b in out}                  # the unlisted part, removed by the general rule
    for layer in ("walls", "roofs"):
        fids = set(layers[layer][3].astype(int))
        assert fids == {1}, f"{layer} holds {fids}"
    lf = layers["landmarks"][3].astype(int)
    assert set(lf) == {by_osm["way/287371398"].fid, by_osm["way/866090450"].fid}
    v, f, c, _ = layers["landmarks"]
    assert len(f) == sum(b.model.triangles for b in out if b.model) and c.shape == (len(v), 4)


def test_hook_without_a_landmarks_file_changes_nothing(tmp_path):
    bs, items = town_buildings()
    out = lm.apply_landmarks(tmp_path / "landmarks.yaml", bs, items, terrain())
    assert out == bs


def test_hook_fails_when_osm_changed():
    bs, items = town_buildings()
    items = [(o, affinity.scale(p, 1.1, 1.1) if o == "way/287371398" else p) for o, p in items]
    with pytest.raises(lm.LandmarkError):
        lm.apply_landmarks(YAML, bs, items, terrain())
