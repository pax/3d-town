"""Roof v2 checks R1 to R7 (docs/specs/roofs.md section 7) on synthetic outlines."""
from collections import Counter
import os
import platform
import signal
import sys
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


def house(fid, poly, h=12.0, tags=None, kind="building", eave_hint=None):
    return SimpleNamespace(fid=fid, osm=f"way/{fid}", poly=poly, tags=tags or {}, kind=kind, height_m=h, eave_hint=eave_hint)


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


@pytest.mark.parametrize("at", [(0, 0), (4400, -5700), (-20000, 20000)])
@pytest.mark.parametrize("tags", [None, {"roof:shape": "gabled"}])
def test_a_roof_far_from_the_scene_origin_is_whole(at, tags):
    """The half-plane of the cut reached 3 km from the origin: 40 % of the cut roofs of the 15 km scenes lost faces."""
    x, y = at
    res = build([house(1, box(x, y, x + 24, y + 40), 12.0, *([tags] if tags else []))])[0]
    assert res.shape in ("skeleton_cut", "gabled") and check_result(res, 12.0, tags=bool(tags)) is None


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


def test_pool_restarts_a_dead_worker():
    """A worker that dies (here: SIGKILL, which writes no crash report) is replaced at the next job."""
    pool = SolverPool(timeout_s=30)
    try:
        assert pool.solve("a", box(0, 0, 10, 6))[0] == "ok"
        os.kill(pool.proc.pid, signal.SIGKILL)
        pool.proc.join(5)
        assert pool.solve("b", box(0, 0, 10, 6))[0] == "ok"
    finally:
        pool.close()


# A real CGAL segfault writes a macOS crash report, and the framework Python of the venv shows a "Python quit unexpectedly"
# dialog to the owner on each run (Zeus, 2026-12-18: 37 reports in 8 days). Opt in with RUN_CGAL_CRASH_TEST=1.
@pytest.mark.skipif(sys.platform != "darwin" or platform.machine() != "arm64" or not os.environ.get("RUN_CGAL_CRASH_TEST"),
                    reason="opt-in (RUN_CGAL_CRASH_TEST=1); the crash was measured on macOS arm64 with compas_cgal 0.10.0")
def test_worker_survives_a_solver_crash_on_touching_holes():
    """Measured on macOS arm64 with compas_cgal 0.10.0: CGAL kills the worker on this polygon (3 of 3 runs)."""
    p = box(0, 0, 40, 30).difference(box(5, 5, 15, 15)).difference(box(15, 15, 25, 25))
    pool = SolverPool(timeout_s=30)
    try:
        status, _ = pool.solve("raw", p)
        assert status == "crash" and pool.restarts == 1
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


@pytest.mark.parametrize("levels,poly", [(2, box(0, 0, 8, 9)), (3, box(0, 0, 8, 30)), (2, box(0, 0, 24, 40)), (4, rotate(box(0, 0, 14, 9), 25))])
def test_floor_count_house_keeps_its_wall_height(levels, poly):
    """F1 and F17: levels x 3 m is the wall. The roof rises above it within the 3 m allowance, and height_m follows the ridge."""
    eave = 3.0 * levels
    res = build([house(1, poly, eave + 3.0, eave_hint=eave)])[0]
    assert res.shape in {"skeleton", "skeleton_cut"}
    assert res.eave_m == pytest.approx(eave)
    z = np.concatenate([v[:, 2] for v, _ in res.roofs])
    assert z.min() >= eave - 0.01 and z.max() <= eave + 3.0 + 0.01
    assert res.height_m == pytest.approx(z.max(), abs=0.01) and res.height_m - res.eave_m <= 3.0 + 1e-6
    assert check_result(res, eave + 3.0, tags=True) is None


def test_floor_count_house_with_a_low_roof_reports_the_real_ridge():
    res = build([house(1, box(0, 0, 4.5, 12), 9.0, eave_hint=6.0)])[0]     # half depth 2.25 m: 50 degrees gives 2.7 m
    assert res.eave_m == pytest.approx(6.0) and res.height_m == pytest.approx(6.0 + 2.25 * np.tan(np.radians(50)), abs=0.01)
    assert res.pitch_deg == 50.0


def test_pitch_is_reported():
    res = build([house(1, box(0, 0, 8, 30), 8.0)])[0]        # lowered to 4 m over 4 m half depth
    assert res.pitch_deg == pytest.approx(45.0, abs=0.1)


def test_roof_shape_tag_uses_the_pitch_by_type():
    """F6: a roof:shape tag without roof:angle takes the pitch of its type (church 55, outbuilding 30)."""
    assert _classify(box(0, 0, 12, 12), {"roof:shape": "hipped", "building": "church"}, "building")["theta"] == 55.0
    assert _classify(box(0, 0, 5, 5), {"roof:shape": "hipped"}, "building")["theta"] == 30.0
    assert _classify(box(0, 0, 12, 12), {"roof:shape": "hipped"}, "building")["theta"] is None      # default 50
    assert _classify(box(0, 0, 12, 12), {"roof:shape": "hipped", "roof:angle": "25", "building": "church"}, "building")["theta"] == 25.0


def test_tower_rule_writes_its_own_shape():
    res = build([house(1, box(0, 0, 8, 8), 20.0, {"name": "Turnul Alb"})])[0]
    assert res.shape == "tower" and res.level == 0


def test_a_landmark_outline_makes_a_party_wall():
    """F9: the party-wall test sees the landmarks."""
    me, landmark = box(0, 0, 10, 8), box(10, -2, 25, 12)
    assert build([house(1, me, 12.0)], cfg={"stats": (st := {})})[0] and st["party_edges"] == 0
    build([house(1, me, 12.0)], cfg={"stats": (st := {}), "extra_outlines": [landmark]})
    assert st["party_edges"] == 1


def test_plinth_band_under_the_floor_on_a_slope():
    """Terrain.md section 10: the floor lies at the median of the outline (at most 2 m above the lowest sample);
    the walls reach 0.3 m below the lowest sample; a band of its own forms the plinth."""
    from pipeline.terrain import Terrain
    n, half = 20, 100.0
    ax = -half + 10.0 * np.arange(n + 1)
    elev = np.tile(0.2 * ax, (n + 1, 1))                  # rises 0.2 m per metre towards the east
    terrain = Terrain(half, 10.0, elev, 0.0)
    res = build([house(1, box(0, 0, 10, 10), 9.0)], terrain)[0]       # 2 m of relief under the outline
    assert res.z_high - res.z_low == pytest.approx(2.0, abs=0.01)
    assert res.z_floor - res.z_low == pytest.approx(1.0, abs=0.15)    # the median
    w = np.concatenate([v for v, _ in res.walls])
    assert w[:, 2].min() == pytest.approx(-(res.z_floor - res.z_low) - roofs.WALL_DROP_M)
    band = [f for v, f in res.walls if len(f) == 4]               # plinth and wall quads: two quads per edge
    assert band, "a plinth over PLINTH_BAND_MIN_M gets a band"
    steep = Terrain(half, 10.0, np.tile(1.0 * ax, (n + 1, 1)), 0.0)  # 10 m of relief: the floor rule (terrain.md 11) lifts it to the cap of 5 m
    res = build([house(1, box(0, 0, 10, 10), 9.0)], steep)[0]
    assert res.z_floor - res.z_low == pytest.approx(5.0)
    flat = build([house(1, box(0, 0, 10, 10), 9.0)], Terrain(half, 10.0, np.zeros((n + 1, n + 1)), 0.0))[0]
    assert flat.z_floor == flat.z_low


# ---- brief 27: roof cap for tall buildings -----------------------------------------------------

BLOCK = box(0, 0, 40, 14)


def rise(res):
    return res.height_m - res.eave_m


@pytest.mark.parametrize("tags, flat", [
    ({"building": "apartments"}, True),
    ({"building": "yes"}, True),
    ({}, True),                                                    # no building value counts as "yes"
    ({"building": "office"}, True),
    ({"building": "house"}, False),                                # a house is not in the list
    ({"building": "apartments", "building:levels": "4"}, False),   # a level tag: the floor-count rule decides
    ({"building": "apartments", "roof:shape": "hipped"}, False),   # a roof tag wins
    ({"building": "apartments", "roof:angle": "30"}, False),       # any roof:* tag
    ({"building": "yes", "historic": "building"}, False),          # a heritage building keeps the old rule
    ({"building": "yes", "wikidata": "Q1"}, False),
    ({"building": "yes", "ref:RO:lmi": "BV-II-m-B-11"}, False),   # the OSM key of the monument code is lower case (brief 41)
    ({"building": "yes", "ref:RO:LMI": "BV-II-m-B-11"}, False),
    ({"building": "church"}, False),
])
def test_a_tall_untagged_block_is_flat_and_keeps_its_total_height(tags, flat):
    h = roofs.TALL_BLOCK_MIN_H + 2.0
    res = build([house(1, BLOCK, h, tags)])[0]
    assert (res.shape == "flat") == flat, (tags, res.shape)
    if flat:
        assert res.height_m == h and res.reason == "tall block without roof or level tag"      # the walls rise to the total height
        assert check_result(res, h) is None


def test_the_tall_block_rule_skips_the_old_core_and_default_heights():
    a, b, c = house(1, box(0, 0, 30, 14), 20.0), house(2, box(0, 0, 30, 14), 20.0), house(3, box(0, 0, 30, 14), 20.0)
    b.keep_pitched = True                                         # town.yaml roofs: old core or listed id
    c.height_method = "default"                                   # a default height is no evidence of a tall block
    assert build([a])[0].shape == "flat"
    for item in (b, c):
        res = build([item])[0]
        assert res.shape != "flat" and check_result(res, 20.0) is None
        assert rise(res) <= roofs.RISE_CAP_M + 0.01                # pitched, with the capped rise


def test_the_tall_block_rule_starts_at_the_stated_height_and_skips_floor_count_walls():
    just_under = build([house(1, BLOCK, roofs.TALL_BLOCK_MIN_H - 0.1, {"building": "yes"})])[0]
    assert just_under.shape != "flat"
    hinted = build([house(1, BLOCK, 20.0, {"building": "yes"}, eave_hint=14.0)])[0]      # a reviewed eave: the roof stays
    assert hinted.shape != "flat" and hinted.eave_m == 14.0


def test_every_pitched_roof_rise_is_capped_but_a_church_a_tower_and_a_roof_height_tag_keep_the_old_limit():
    h = 24.0                                  # old budget min(12, 21.5) = 12 m
    cap = roofs.RISE_CAP_M
    house_ = build([house(1, BLOCK, h, {"building": "house"})])[0]
    assert rise(house_) == pytest.approx(cap, abs=0.01) and house_.eave_m == pytest.approx(h - cap, abs=0.01)
    assert check_result(house_, h) is None
    tagged = build([house(2, BLOCK, h, {"building": "apartments", "roof:shape": "hipped"})])[0]
    assert rise(tagged) <= cap + 0.01
    church = build([house(3, box(0, 0, 14, 40), h, {"building": "church"})])[0]
    assert rise(church) > cap + 1.0           # 55 degrees on a 7 m half width: about 10 m
    tower = build([house(4, box(0, 0, 14, 14), h, {"building": "tower"})])[0]
    assert tower.shape == "tower" and rise(tower) > cap + 1.0
    heritage = build([house(5, BLOCK, h, {"building": "house", "historic": "building"})])[0]
    assert rise(heritage) > cap + 1.0
    mapped = build([house(6, BLOCK, h, {"building": "house", "roof:shape": "gabled", "roof:height": "9"})])[0]
    assert rise(mapped) == pytest.approx(9.0, abs=0.01)       # a roof height from a mapper is a measurement


def test_the_rise_cap_does_not_change_a_roof_under_it():
    for h in (6.0, 9.0, 12.0):            # min(0.5 h, h - 2.5) is at most 6 m here: the old budget, unchanged
        res = build([house(1, BLOCK, h, {"building": "house"})])[0]
        assert rise(res) == pytest.approx(min(0.5 * h, h - 2.5), abs=0.01)


# ---- brief 27: large churches, round outlines ----------------------------------------------------

@pytest.mark.parametrize("kind", ["church", "cathedral", "chapel", "monastery", "synagogue", "mosque", "temple"])
def test_a_large_place_of_worship_is_not_flat(kind):
    big = box(0, 0, 60, 30)               # 1,800 m2
    assert _classify(big, {"building": kind}, "building")["type"] == "row"
    assert _classify(big, {"building": "yes"}, "building")["type"] == "flat"           # the area rule stays for other types
    assert _classify(big, {"building": "retail", "building:levels": "2"}, "building")["type"] == "flat"
    assert not is_flat(big, {"building": kind})


def regular_polygon(n, radius, cx=0.0, cy=0.0):
    ang = np.linspace(0, 2 * np.pi, n, endpoint=False)
    return Polygon([(cx + radius * np.cos(a), cy + radius * np.sin(a)) for a in ang])


def test_a_small_round_outline_gets_a_cone_and_a_large_one_a_flat_roof():
    small = regular_polygon(24, 6.0)                              # 108 m2
    res = build([house(1, small, 11.0, {"building": "yes"})])[0]
    assert res.shape == "cone" and res.level == 0
    assert check_result(res, 11.0) is None                        # closed, up-facing, ridge at the height
    apex = max(v[:, 2].max() for v, _ in res.roofs)
    assert apex == pytest.approx(res.height_m, abs=0.01)
    pts = np.concatenate([v for v, _ in res.roofs])
    top = pts[pts[:, 2] > apex - 1e-6][:, :2]
    assert len(np.unique(top.round(4), axis=0)) == 1              # one apex: no starburst
    assert len(res.roofs) == 24
    large = regular_polygon(24, 15.0)                             # 700 m2
    res = build([house(2, large, 11.0, {"building": "yes"})])[0]
    assert res.shape == "flat" and res.reason == "large round outline"
    assert check_result(res, 11.0) is None


def test_a_large_round_heritage_outline_keeps_a_low_cone():
    large = regular_polygon(24, 15.0)                             # 700 m2
    for tags in ({"building": "yes", "historic": "castle"}, {"building": "yes", "name": "Bastionul Funarilor"}):
        res = build([house(3, large, 16.0, tags)])[0]
        assert res.shape == "cone" and check_result(res, 16.0) is None
        assert rise(res) <= roofs.RISE_CAP_M + 0.01                # a low cone, not a spire


@pytest.mark.parametrize("poly", [regular_polygon(7, 6.0), box(0, 0, 12, 12), box(0, 0, 40, 6), L_SHAPE])
def test_other_outlines_are_not_round(poly):
    assert not roofs.round_outline(poly)


def test_a_round_outline_needs_eight_vertices_and_a_high_isoperimetric_ratio():
    assert roofs.round_outline(regular_polygon(8, 6.0))           # ratio 0.95
    assert not roofs.round_outline(regular_polygon(6, 6.0))       # ratio 0.91 but six vertices
    ellipse = Polygon([(10 * np.cos(a), 3 * np.sin(a)) for a in np.linspace(0, 2 * np.pi, 32, endpoint=False)])
    assert not roofs.round_outline(ellipse)                       # ratio 0.66: a long oval keeps the skeleton
    assert not roofs.round_outline(regular_polygon(24, 6.0).difference(regular_polygon(12, 2.0)))      # a ring has a hole


def test_a_round_tower_gets_a_cone_with_the_tower_pitch():
    res = build([house(1, regular_polygon(16, 3.0), 18.0, {"building": "tower"})])[0]
    assert res.shape == "cone" and check_result(res, 18.0) is None
    assert rise(res) == pytest.approx(np.sqrt(res.poly.area / np.pi) * np.tan(np.radians(60.0)), abs=0.01)      # pitch 60 on the mean radius, no cap


# brief 44: a trusted tile red or brown roof colour is no flat roof by area, levels or tall block
def with_colour(b, method="trusted", family="red"):
    b.aerial = SimpleNamespace(method=method, family=family)
    return b


@pytest.mark.parametrize("poly,h,tags,row", [(box(0, 0, 50, 40), 12.0, {"building": "yes"}, "area"),
                                              (box(0, 0, 30, 14), 14.0, {"building": "yes", "building:levels": "5"}, "levels"),
                                              (box(0, 0, 30, 14), 20.0, {"building": "yes"}, "tall_block")])
def test_a_tile_coloured_roof_is_not_flat_by_area_levels_or_tall_block(poly, h, tags, row):
    assert build([house(1, poly, h, tags)])[0].shape == "flat"
    res = build([with_colour(house(1, poly, h, tags), family="brown")])[0]
    assert res.shape != "flat" and res.aerial_tile == row and check_result(res, h) is None


@pytest.mark.parametrize("change", [dict(method="fallback_neighbour"), dict(method="fallback_palette"), dict(family="grey"), dict(family="light")])
def test_the_tile_hint_needs_a_trusted_red_or_brown_roof(change):
    res = build([with_colour(house(1, box(0, 0, 50, 40), 12.0, {"building": "yes"}), **change)])[0]
    assert res.shape == "flat" and res.aerial_tile == ""


@pytest.mark.parametrize("tags", [{"building": "industrial"}, {"building": "warehouse", "building:levels": "6"}, {"roof:shape": "flat"}])
def test_the_tile_hint_keeps_the_flat_types_and_the_flat_tag(tags):
    res = build([with_colour(house(1, box(0, 0, 50, 40), 12.0, tags))])[0]
    assert res.shape == "flat" and res.aerial_tile == ""


# brief 61: a deep plot between two party walls on its long sides gets the ridge along the plot, with eaves at the party walls
def _ridge_edge_dirs(res):
    top = np.concatenate([v for v, _ in res.roofs])
    ridge = top[top[:, 2] > top[:, 2].max() - 0.01]
    return np.ptp(ridge[:, 0]), np.ptp(ridge[:, 1])


def test_a_deep_plot_between_two_long_party_walls_has_its_ridge_along_the_plot():
    plot, left, right = box(0, 0, 6, 25), box(-10, 0, 0, 25), box(6, 0, 16, 25)
    res = build([house(1, plot, 12.0)], cfg={"extra_outlines": [left, right]})[0]
    assert res.shape == "skeleton" and check_result(res, 12.0) is None
    dx, dy = _ridge_edge_dirs(res)
    assert dy > 15 and dx < 0.5                     # ridge along the depth (y), no flat top across it
    w = np.concatenate([v for v, _ in res.walls])
    assert w[np.abs(w[:, 0]) < 1e-3][:, 2].max() == pytest.approx(res.eave_m, abs=0.01)      # eave on the party wall: no gable there


@pytest.mark.parametrize("name,plot,nb", [
    ("one long party wall only", box(0, 0, 6, 25), [box(-10, 0, 0, 25)]),
    ("short plot", box(0, 0, 6, 12), [box(-10, 0, 0, 12), box(6, 0, 16, 12)]),
    ("not deep", box(0, 0, 14, 25), [box(-10, 0, 0, 25), box(14, 0, 24, 25)]),
    ("party walls at the ends", box(0, 0, 6, 25), [box(0, -10, 6, 0), box(0, 25, 6, 35)])])
def test_the_deep_plot_rule_leaves_other_plots_alone(name, plot, nb):
    tree = roofs.STRtree([plot] + nb)
    edges = roofs.party_edges(plot, tree, [plot] + nb, 0)
    assert edges and roofs.deep_plot_edges(plot, edges) == edges


# brief 78: reviewed roof keys of the height override (roofs.md section 11)
def with_ov(b, **ov):
    b.roof_ov = ov
    return b


def test_override_shape_replaces_the_rule_table_shape():
    r6 = regular_polygon(16, 3.0)
    assert build([house(1, r6, 18.0, {"building": "tower"}, eave_hint=10.0)])[0].shape == "cone"
    res = build([with_ov(house(1, box(0, 0, 10, 10), 20.0, {"man_made": "tower"}, eave_hint=12.0), roof_shape="pyramid")])[0]
    assert res.shape == "pyramidal" and check_result(res, 20.0) is None
    assert build([house(1, box(0, 0, 10, 10), 20.0, {"man_made": "tower"}, eave_hint=12.0)])[0].shape == "tower"
    hip = build([with_ov(house(1, box(0, 0, 18, 9), 12.0, {}), roof_shape="hip")])[0]
    assert hip.shape == "hipped"
    gab = build([with_ov(house(1, box(0, 0, 18, 9), 12.0, {}), roof_shape="gable")])[0]
    assert gab.shape == "gabled"
    assert build([with_ov(house(1, box(0, 0, 18, 9), 12.0, {}), roof_shape="flat")])[0].shape == "flat"


def test_override_pitch_cap_lifts_the_tower_cap():
    poly = regular_polygon(16, 3.0)
    plain = build([house(1, poly, 30.0, {"building": "tower"}, eave_hint=18.0)])[0]
    assert plain.pitch_deg == pytest.approx(60.0, abs=0.2) and rise(plain) < 12.0       # the 60 degree cap lowers the spire
    tall = build([with_ov(house(1, poly, 30.0, {"building": "tower"}, eave_hint=18.0), roof_shape="cone", roof_pitch_max_deg=78.0)])[0]
    assert rise(tall) == pytest.approx(12.0, abs=0.01) and tall.eave_m == pytest.approx(18.0) and check_result(tall, 30.0) is None
    capped = build([with_ov(house(1, poly, 30.0, {"building": "tower"}, eave_hint=18.0), roof_shape="cone", roof_pitch_max_deg=65.0)])[0]
    assert capped.pitch_deg == pytest.approx(65.0, abs=0.2) and rise(capped) < 12.0       # lowered only above the cap


def test_override_values_are_checked_and_colour_family_is_set():
    from pipeline.heights import roof_override
    assert roof_override("way/1", {"height_m": 5}) is None
    for bad in ({"roof_shape": "dome"}, {"roof_pitch_max_deg": 85}, {"roof_pitch_max_deg": 10}, {"roof_colour": "red"}):
        with pytest.raises(ValueError):
            roof_override("way/1", bad)
    assert roof_override("way/1", {"roof_colour": "#B05238"}) == {"roof_colour": "#b05238"}


def test_override_colour_wins_over_aerial_and_palette():
    from pipeline import aerial
    from pipeline.scene import Building, building_roof_color, roof_color
    b = Building(fid=7, osm="way/7", poly=box(0, 0, 10, 10), roof_ov={"roof_colour": "#b05238"})
    b.aerial = aerial.RoofColour("trusted", "grey", 0.5, 100, 0.8)
    assert building_roof_color(b, 1, "gabled") == (176, 82, 56) == b.roof_rgb != roof_color(7, 1, "gabled")
    assert b.aerial.family == "red" and b.aerial.source() == {"method": "override"}
    assert b.roof_palette_rgb == roof_color(7, 1, "gabled")


def test_override_colour_only_keeps_the_rule_geometry_and_cap():
    poly = box(0, 0, 24, 14)
    plain = build([house(1, poly, 22.0, {}, eave_hint=10.0)])[0]
    colour = build([with_ov(house(1, poly, 22.0, {}, eave_hint=10.0), roof_colour="#cd8864")])[0]
    assert (colour.shape, colour.eave_m, colour.height_m, colour.pitch_deg) == (plain.shape, plain.eave_m, plain.height_m, plain.pitch_deg)
    assert rise(plain) == pytest.approx(roofs.RISE_CAP_M, abs=0.01)       # the generic cap binds
    lifted = build([with_ov(house(1, poly, 22.0, {}, eave_hint=10.0), roof_pitch_max_deg=70.0)])[0]
    assert rise(lifted) > roofs.RISE_CAP_M + 1.0


def test_override_pyramid_falls_back_to_the_rule_table_when_the_outline_has_no_apex_point():
    poly = Polygon([(0, 0), (3.5, -5.6), (6.8, -3.8), (13.0, 0.7), (10.1, 6.6), (9.0, 5.7), (4.6, 12.9), (0.1, 10.3), (-5.0, 7.3)])      # the gate tower of Corvin Castle (way/253868802)
    assert roofs._cone_pieces(poly) is None
    res = build([with_ov(house(1, poly, 34.0, {"man_made": "tower"}, eave_hint=22.0), roof_shape="pyramid", roof_pitch_max_deg=70.0)])[0]
    assert res.shape == "tower" and rise(res) == pytest.approx(12.0, abs=0.01) and check_result(res, 34.0) is None      # the cap of 70 degrees still lifts the tower cap


@pytest.mark.parametrize("name,poly,h,tags,plain_reason", [
    ("large outline", box(0, 0, 60, 30), 20.0, {}, "flat rule"),
    ("five levels", box(0, 0, 30, 12), 18.0, {"building:levels": "5"}, "flat rule"),
    ("tall block", box(0, 0, 30, 12), 22.0, {"building": "apartments"}, "tall block without roof or level tag")])
def test_override_pitched_shape_wins_over_the_flat_rules(name, poly, h, tags, plain_reason):
    plain = build([house(1, poly, h, dict(tags))])[0]
    assert plain.shape == "flat" and plain.reason == plain_reason
    for asked, shape in (("hip", "hipped"), ("gable", "gabled")):
        res = build([with_ov(house(1, poly, h, dict(tags)), roof_shape=asked)])[0]
        assert res.shape == shape and check_result(res, h) is None, (asked, res.shape, res.reason)
