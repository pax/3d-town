"""Wall coordinates and building class for the window shader (brief 39, contract v2.11)."""
from types import SimpleNamespace

import numpy as np
from shapely import box

from pipeline import facades, roofs
from pipeline.roofs import build


def bld(fid, poly, h=12.0, tags=None, levels=None, keep_pitched=False):
    return SimpleNamespace(fid=fid, osm=f"way/{fid}", poly=poly, tags=tags or {}, kind="building", height_m=h, eave_hint=None, levels=levels, keep_pitched=keep_pitched)


def walls_of(b):
    res = build([b], None, {})[0]
    return res, facades.wall_attr(b, res)[0]


def test_a_straight_facade_is_one_run_and_u_runs_from_zero_to_its_length():
    b = bld(1, box(0, 0, 20, 8))
    res, attr = walls_of(b)
    assert len(attr) == len(res.walls) == 4
    for (v, _f), a, meta in zip(res.walls, attr, res.wall_meta):
        p, q, u0, run, party = meta
        length = float(np.hypot(q[0] - p[0], q[1] - p[1]))
        assert run == length and u0 == 0.0 and not party        # a rectangle: four corners, four runs
        assert (a[:, 1] == round(length * 16)).all()
        d = np.array([q[0] - p[0], -(q[1] - p[1])]) / length
        c = a[:, 0] / 16.0 - 2048.0
        u = v[:, 0] * d[0] - v[:, 1] * d[1] + c                 # the wall coordinate of each vertex: 0 at the start of the run, its length at the end
        assert abs(u.min()) < 0.05 and abs(u.max() - length) < 0.05
        assert ((a[:, 2] / 64.0 - 32.0) == np.round(v[:, 2] * 64) / 64).all()      # z carries the height above the floor


def test_edges_that_bend_little_join_into_one_run():
    from shapely import Polygon
    ring = Polygon([(0, 0), (10, 0.3), (20, 0), (20, 8), (0, 8)])       # a 1.7 degree bend at (10, 0.3)
    res, attr = walls_of(bld(2, ring))
    long = sorted((m[2], m[3]) for m in res.wall_meta if m[3] > 20.005)
    assert len(long) == 2 and long[0][0] == 0.0 and abs(long[1][0] - 10.0) < 0.1 and abs(long[0][1] - 20.0) < 0.1 and long[0][1] == long[1][1]


def test_a_shared_wall_is_marked_party():
    a, c = bld(3, box(0, 0, 10, 8)), bld(4, box(10, 0, 20, 8))
    res = build([a, c], None, {})
    flags = [m[4] for m in res[0].wall_meta]
    assert sum(flags) == 1 and res[0].wall_meta[flags.index(True)][0][0] == 10.0      # the edge x = 10


def test_classes():
    def cls(tags, area_side=12.0, h=9.0, **kw):
        b = bld(5, box(0, 0, area_side, area_side), h=h, tags=tags, **kw)
        res = build([b], None, {})[0]
        return facades.facade_class(b, res)
    assert cls({"building": "house"})[0] == facades.HOUSE
    assert cls({"building": "garage"})[0] == facades.NONE
    assert cls({"building": "yes"}, area_side=4.0)[0] == facades.NONE           # under 30 m2
    assert cls({"building": "yes"}, h=3.0)[0] == facades.NONE                    # under 3.5 m to the eave
    assert cls({"building": "industrial"}, area_side=30.0)[0] == facades.HALL
    assert cls({"building": "apartments", "building:levels": "8"}, h=26.0, levels=8)[0] == facades.GRID
    assert cls({"building": "yes"}, keep_pitched=True)[0] == facades.OLD
    assert cls({"building": "yes", "shop": "clothes"})[1] is True


def test_word_round_trip():
    w = facades.wall_word(facades.GRID, True, True, 27.5)
    assert w & 511 == 110 and (w >> 9) & 7 == facades.GRID and (w >> 12) & 1 and (w >> 13) & 1
