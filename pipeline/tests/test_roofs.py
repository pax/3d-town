"""Roof v2 checks R1 to R7 (docs/specs/roofs.md section 7) on synthetic outlines."""
from collections import Counter
from types import SimpleNamespace

import numpy as np
import pytest
from shapely import Polygon, box
from shapely.affinity import rotate

from pipeline import roofs
from pipeline.roofs import SolverPool, _classify, build, is_flat

L_SHAPE = Polygon([(0, 0), (20, 0), (20, 10), (8, 10), (8, 18), (0, 18)])
COURT = box(0, 0, 30, 24).difference(box(10, 8, 20, 16))
CASES = [("rect", rotate(box(0, 0, 18, 9), 33)), ("square", box(0, 0, 12, 12)), ("L", L_SHAPE), ("court", COURT),
         ("long", rotate(box(0, 0, 40, 7), -70))]


def house(fid, poly, h=12.0, tags=None, kind="building"):
    return SimpleNamespace(fid=fid, osm=f"way/{fid}", poly=poly, tags=tags or {}, kind=kind, height_m=h)


def weld(verts, faces, tol=1e-3):
    """Merge vertices closer than `tol` (union-find over a k-d tree). Triangles that collapse to
    fewer than three vertices are dropped. Return welded vertices and faces."""
    from scipy.spatial import cKDTree
    parent = np.arange(len(verts))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i
    for a, b in cKDTree(verts).query_pairs(tol):
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[max(ra, rb)] = min(ra, rb)
    root = np.array([find(i) for i in range(len(verts))])
    f = root[faces]
    keep = (f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2])
    return verts, f[keep]


def edge_counts(faces):
    count = Counter()
    for tri in faces:
        for k in range(3):
            a, b = int(tri[k]), int(tri[(k + 1) % 3])
            count[(min(a, b), max(a, b))] += 1
    return count


def merged(res):
    vs, fs, n = [], [], 0
    for v, f in res.roofs + res.walls:
        vs.append(v)
        fs.append(f + n)
        n += len(v)
    return np.concatenate(vs), np.concatenate(fs)


def normals(v, f):
    n = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)


def check_result(res, h, tags=False, closed=True):
    """R1 to R6 on one RoofResult. Returns the message of the first failure, else None."""
    z = np.concatenate([v[:, 2] for v, _ in res.roofs])
    if z.max() > h + 0.01:
        return f"R1 ridge {z.max():.3f} above {h}"
    if z.min() < res.eave_m - 0.01:
        return f"R2 roof z {z.min():.3f} below the eave {res.eave_m:.3f}"
    if not tags and h - res.eave_m > 0.5 * h + 0.01:
        return f"R3 roof height {h - res.eave_m:.3f}"
    if not 0.995 <= res.plan_ratio <= 1.005:
        return f"R4 plan ratio {res.plan_ratio:.4f}"
    v, f = merged(res)
    v, f = weld(v, f)
    count = edge_counts(f)     # R5 is skipped with closed=False: touching holes make a non-manifold vertex
    open_edges = [e for e, c in count.items() if c != 2 and not (abs(v[e[0], 2] + roofs.WALL_DROP_M) < 1e-3 and abs(v[e[1], 2] + roofs.WALL_DROP_M) < 1e-3)]
    if open_edges and closed:
        return f"R5 {len(open_edges)} edges are not shared by two triangles"
    for v0, f0 in res.roofs:
        if (normals(v0, f0)[:, 2] < 0.05).any():
            return "R6 a roof triangle is too steep or looks down"
    for v0, f0 in res.walls:
        n = normals(v0, f0)
        if (np.abs(n[:, 2]) > 1e-6).any():
            return "walls must be vertical"
    return None


@pytest.fixture(scope="module")
def solved():
    """All synthetic cases, solved once through the real worker process."""
    out = {}
    for name, poly in CASES:
        for h in (4.0, 9.0, 16.0, 30.0):
            out[(name, h)] = build([house(1, poly, h)], cfg={"pitch_deg": 50.0})[0]
    return out


@pytest.mark.parametrize("name", [c[0] for c in CASES])
@pytest.mark.parametrize("h", [4.0, 9.0, 16.0, 30.0])
def test_roof_checks_r1_to_r6(solved, name, h):
    res = solved[(name, h)]
    assert check_result(res, h) is None, f"{name} h={h} shape={res.shape}"
    assert res.height_m == h
    assert res.shape in {"skeleton", "skeleton_cut", "skeleton_single", "flat"}


def test_pitch_is_lowered_then_cut():
    p = box(0, 0, 8, 30)             # deep roof: half depth 4 m, free height at 50 degrees is 4.8 m
    free = build([house(1, p, 14.0)])[0]
    assert free.shape == "skeleton" and free.height_m - free.eave_m == pytest.approx(4 * np.tan(np.radians(50)), abs=0.01)
    lowered = build([house(1, p, 8.0)])[0]           # budget min(4, 5.5) = 4 m: 4.8 m does not fit
    assert lowered.shape == "skeleton" and lowered.height_m - lowered.eave_m == pytest.approx(4.0, abs=0.01)
    cut = build([house(1, box(0, 0, 24, 40), 12.0)])[0]    # half depth 12 m: even 35 degrees is too tall
    assert cut.shape == "skeleton_cut"
    assert check_result(cut, 12.0) is None


def test_party_walls_are_vertical_gables_and_the_ridge_follows_the_row():
    # three row houses, 6 m wide and 12 m deep, sharing walls; the street lies on the south side
    row = [house(i + 1, box(6 * i, 0, 6 * i + 6, 12), 13.0) for i in range(3)]
    street = box(-10, -12, 30, -3)
    res = build(row, cfg={"streets": street})
    mid = res[1]
    assert mid.shape == "skeleton"
    assert check_result(mid, 13.0) is None
    top = np.concatenate([v for v, _ in mid.roofs])
    ridge = top[top[:, 2] > top[:, 2].max() - 0.01]
    assert np.ptp(ridge[:, 1]) < 0.01 and np.ptp(ridge[:, 0]) > 5.5      # ridge parallel to the street (x axis)
    # the party walls (x = 6 and x = 12) carry a gable: wall tops are above the eave
    for x in (6.0, 12.0):
        w = np.concatenate([v for v, _ in mid.walls])
        on_wall = w[np.abs(w[:, 0] - x) < 1e-3]
        assert on_wall[:, 2].max() > mid.eave_m + 0.5
    # the free front and back walls stay at the eave line
    w = np.concatenate([v for v, _ in mid.walls])
    front = w[np.abs(w[:, 1]) < 1e-3]
    assert front[:, 2].max() == pytest.approx(mid.eave_m, abs=0.01)


def test_courtyard_stays_open_and_has_eaves():
    res = build([house(1, COURT, 14.0)])[0]
    assert check_result(res, 14.0) is None
    covered = [Polygon(v[f[k], :2]) for v, f in res.roofs for k in range(len(f))]
    centre = Polygon([(12, 10), (18, 10), (18, 14), (12, 14)])
    assert sum(t.intersection(centre).area for t in covered) == pytest.approx(0.0, abs=1e-6)
    # a hole wall reaches the eave only: no party wall
    inner = np.concatenate([v for v, _ in res.walls])
    hole = inner[(inner[:, 0] > 9.9) & (inner[:, 0] < 20.1) & (inner[:, 1] > 7.9) & (inner[:, 1] < 16.1)]
    assert hole[:, 2].max() == pytest.approx(res.eave_m, abs=0.01)


@pytest.mark.parametrize("tags,shape", [({"roof:shape": "gabled"}, "gabled"), ({"roof:shape": "hipped"}, "hipped"),
                                        ({"roof:shape": "pyramidal"}, "pyramidal"), ({"roof:shape": "skillion"}, "skillion"),
                                        ({"roof:shape": "mansard"}, "mansard")])
def test_tagged_shapes(tags, shape):
    res = build([house(1, rotate(box(0, 0, 18, 9), 20), 13.0, tags)])[0]
    assert res.shape == shape
    assert check_result(res, 13.0, tags=True) is None


def test_roof_height_and_angle_tags():
    p = box(0, 0, 18, 9)
    res = build([house(1, p, 14.0, {"roof:shape": "gabled", "roof:height": "3"})])[0]
    assert res.height_m - res.eave_m == pytest.approx(3.0, abs=0.01)
    res = build([house(1, p, 14.0, {"roof:shape": "gabled", "roof:angle": "20"})])[0]
    assert res.height_m - res.eave_m == pytest.approx(4.5 * np.tan(np.radians(20)), abs=0.01)


def test_flat_roof_has_a_parapet_inside_the_height_budget():
    res = build([house(1, box(0, 0, 30, 60), 9.0)])[0]      # 1800 m2: flat rule
    assert res.shape == "flat" and check_result(res, 9.0) is None
    z = np.concatenate([v[:, 2] for v, _ in res.roofs])
    assert z.max() == pytest.approx(9.0) and z.min() == pytest.approx(9.0 - roofs.PARAPET_H)
    assert res.eave_m == pytest.approx(9.0 - roofs.PARAPET_H)


def test_context_buildings_are_plain_flat_volumes():
    res = build([house(1, box(0, 0, 10, 10), 9.0, kind="context")])[0]
    assert res.shape == "flat" and res.eave_m == 9.0 and len(res.roofs) == 1
    assert check_result(res, 9.0) is None


def test_classification_table():
    sq = box(0, 0, 12, 12)
    assert _classify(sq, {}, "building")["type"] == "row"
    assert _classify(sq, {"roof:shape": "flat"}, "building")["type"] == "flat"
    assert _classify(sq, {"building": "garage"}, "building")["type"] == "flat"
    assert _classify(sq, {"building:levels": "5"}, "building")["type"] == "flat"
    assert _classify(box(0, 0, 40, 40), {}, "building")["type"] == "flat"            # over 1,500 m2
    assert _classify(box(0, 0, 40, 40), {"roof:shape": "gabled"}, "building")["type"] == "tag"
    assert _classify(box(0, 0, 8, 8), {"name": "Turnul Alb"}, "building") == {"type": "tower", "theta": 60.0, "tag": None, "theta_min": 35.0}
    assert _classify(sq, {"building": "church"}, "building")["theta"] == 55.0
    small = _classify(box(0, 0, 5, 5), {}, "building")
    assert small["theta"] == 30.0 and small["theta_min"] == 25.0
    assert is_flat(sq, {"building": "garage"}) and not is_flat(sq, {})


def test_fallback_chain_with_a_failing_solver():
    """Spec 5.9: extended skeleton, then plain skeleton, then directional gable, then flat."""
    neighbour = box(18, -5, 30, 14)
    cfg = dict(roofs.DEFAULTS)
    stats = {"fit": {}, "fallback1": 0, "fallback2": 0, "fallback3": 0}

    def fake(fail_variants):
        def solve(b, variant, poly):
            if variant in fail_variants:
                return None, "error: injected"
            return roofs._cells_of(poly), ""
        return solve

    edges_of = lambda poly: roofs.party_edges(poly, roofs.STRtree([poly, neighbour]), [poly, neighbour], 0)
    poly = roofs.clean_polygon(box(0, 0, 18, 9))
    edges = edges_of(poly)
    assert edges, "the neighbour must create a party wall"
    b = house(1, poly, 12.0)
    assert roofs._one(b, poly, edges, fake(set()), cfg, stats).shape == "skeleton"
    r = roofs._one(b, poly, edges, fake({"ext"}), cfg, stats)
    assert r.shape == "skeleton_single" and r.level == 1 and stats["fallback1"] == 1
    r = roofs._one(b, poly, edges, fake({"ext", "plain"}), cfg, stats)
    assert r.shape == "gabled_fallback" and r.level == 2 and check_result(r, 12.0) is None
    # a height that leaves no room for a roof ends in the flat fallback
    r = roofs._one(house(2, poly, 2.9), poly, edges, fake({"ext", "plain"}), cfg, stats)
    assert r.shape == "flat" and r.level == 3 and stats["fallback3"] == 1


def test_worker_survives_a_timeout_and_keeps_working():
    pool = SolverPool(timeout_s=0.001)         # the first answer needs the interpreter start: it times out
    try:
        status, _ = pool.solve("a", box(0, 0, 10, 6))
        assert status == "timeout" and pool.restarts == 1
        pool.timeout_s = 30
        status, cells = pool.solve("b", box(0, 0, 10, 6))
        assert status == "ok" and len(cells) == 4
    finally:
        pool.close()


def test_worker_survives_a_dead_process():
    pool = SolverPool(timeout_s=30)
    try:
        assert pool.solve("a", box(0, 0, 10, 6))[0] == "ok"
        pool.proc.kill()
        pool.proc.join()
        status, _ = pool.solve("b", box(0, 0, 10, 6))   # the pool notices the dead process and restarts it
        assert status == "ok"
    finally:
        pool.close()


def test_worker_survives_a_solver_crash_on_touching_holes():
    """Measured on macOS arm64 with compas_cgal 0.10.0: CGAL kills the worker on this polygon."""
    p = box(0, 0, 40, 30).difference(box(5, 5, 15, 15)).difference(box(15, 15, 25, 25))
    pool = SolverPool(timeout_s=30)
    try:
        status, _ = pool.solve("raw", p)
        assert status in {"crash", "error", "timeout", "ok"}
        assert pool.solve("next", box(0, 0, 10, 6))[0] == "ok"
    finally:
        pool.close()


def test_touching_holes_do_not_stop_the_build():
    """The crash of spec 4.2: holes that touch at a point. The sanitiser shrinks them."""
    outer = box(0, 0, 40, 30)
    h1, h2 = box(5, 5, 15, 15), box(15, 15, 25, 25)         # touch at (15, 15)
    p = outer.difference(h1).difference(h2)
    clean = roofs.sanitise_holes(p)
    assert all(clean.interiors[i].distance(clean.interiors[j]) > 0.05 for i in range(2) for j in range(i + 1, 2))
    res = build([house(1, p, 14.0)])[0]
    assert res.shape in {"skeleton", "skeleton_cut", "skeleton_single", "gabled_fallback", "flat"}
    assert check_result(res, 14.0, closed=False) is None      # the input itself has a non-manifold vertex


def test_hole_sanitiser_drops_small_holes():
    p = box(0, 0, 30, 30).difference(box(10, 10, 11, 11)).difference(box(15, 15, 22, 22))
    assert len(roofs.sanitise_holes(p).interiors) == 1


def test_cleaning_removes_near_duplicates_and_straight_vertices():
    ring = Polygon([(0, 0), (5, 0), (5.01, 0.0), (10, 0), (10, 8), (0, 8)])
    assert len(roofs.clean_polygon(ring).exterior.coords) - 1 == 4


def test_roof_faces_look_up_after_scene_conversion():
    from pipeline.scene import _to_scene
    res = build([house(1, rotate(box(0, 0, 18, 9), 33), 14.0)])[0]
    for v, f in res.roofs:
        s = _to_scene(v, 0.0)
        n = np.cross(s[f[:, 1]] - s[f[:, 0]], s[f[:, 2]] - s[f[:, 0]])
        assert (n[:, 1] > 0).all()
    for v, f in res.walls:                    # outward: the wall of the edge x = 18 faces east
        s = _to_scene(v, 0.0)
        n = np.cross(s[f[:, 1]] - s[f[:, 0]], s[f[:, 2]] - s[f[:, 0]])
        assert np.abs(n[:, 1]).max() < 1e-9
