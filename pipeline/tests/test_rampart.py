"""Rampart profile of the town walls (brief 90)."""
import numpy as np
import pytest
from shapely import LineString, box

from pipeline import walls
from pipeline.terrain import Terrain

FACE, EARTH = (156, 139, 118), (132, 160, 112)


def flat_terrain(half=750.0):
    n = int(2 * half / 10)
    return Terrain(half, 10.0, np.full((n + 1, n + 1), 600.0), 600.0)


def square(side=100.0, ccw=True):
    h = side / 2
    pts = [(-h, -h), (h, -h), (h, h), (-h, h), (-h, -h)]
    return LineString(pts if ccw else pts[::-1])


def mesh(line, **kw):
    a = dict(height_m=8.0, top_m=6.0, slope_m=10.0, face_rgb=FACE, earth_rgb=EARTH, centre=(0.0, 0.0))
    a.update(kw)
    return walls.rampart_mesh([line], flat_terrain(), a.pop("height_m"), a.pop("top_m"), a.pop("slope_m"), a.pop("face_rgb"), a.pop("earth_rgb"),
                              a.pop("centre"), **a)


def boundary_edges(v, f):
    """Edges that belong to one face only, after welding equal vertices."""
    key = {}
    ids = np.array([key.setdefault(tuple(np.round(p, 4)), len(key)) for p in v])
    count = {}
    for tri in ids[f]:
        for a, b in ((0, 1), (1, 2), (2, 0)):
            e = tuple(sorted((int(tri[a]), int(tri[b]))))
            count[e] = count.get(e, 0) + 1
    inv = {i: k for k, i in key.items()}
    return [(inv[a], inv[b]) for (a, b), n in count.items() if n == 1], count


@pytest.mark.parametrize("ccw", [True, False])
def test_a_square_fort_has_the_face_outside_the_top_flat_and_the_slope_inside(ccw):
    v, f, c = mesh(square(ccw=ccw))
    assert len(c) == len(v) and v[:, 1].max() == pytest.approx(8.0)
    tri = v[f]
    n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    n /= np.linalg.norm(n, axis=1, keepdims=True)
    mid = tri.mean(axis=1)
    radial = np.column_stack([mid[:, 0], -mid[:, 2]])                   # local (x, north) of each face centre
    face = np.abs(n[:, 1]) < 1e-6                                       # vertical faces: only the masonry face
    assert face.any()
    nxy = np.column_stack([n[face, 0], -n[face, 2]])
    assert (np.einsum("ij,ij->i", nxy, radial[face]) > 0).all(), "the masonry face looks into the fort"
    assert np.allclose(tri[face][..., 1].max(axis=1), 8.0)
    assert (c[f[face][:, 0]] == FACE).all()
    top = n[:, 1] > 0.99
    assert top.any() and np.allclose(tri[top][..., 1], 8.0)
    # the top is 6 m wide: the face line is at 50 m from the centre, the inner edge at 44 m (Chebyshev distance); near a corner the
    # inner points of a side lie between the two (the strips overlap there in one plane)
    d = np.maximum(np.abs(tri[top][..., 0]), np.abs(tri[top][..., 2]))
    assert d.min() == pytest.approx(44.0) and d.max() == pytest.approx(50.0) and (np.round(d, 3) >= 44.0).all()
    assert np.isclose(d, 44.0).sum() > 20
    slope = (n[:, 1] > 0.1) & (n[:, 1] < 0.99)
    assert slope.any() and (c[f[slope][:, 0]] == EARTH).all()
    assert tri[slope][..., 1].min() == pytest.approx(-walls.SINK_M)


def test_a_closed_rampart_is_watertight_except_at_the_ground():
    v, f, _ = mesh(square())
    edges, count = boundary_edges(v, f)
    assert edges, "the bottom is open by design"
    assert all(a[1] == pytest.approx(-walls.SINK_M) and b[1] == pytest.approx(-walls.SINK_M) for a, b in edges)
    assert max(count.values()) <= 2


def test_an_open_line_gets_end_caps_and_a_cut_end_stays_open():
    line = LineString([(-40, -30), (40, -30), (40, 30)])
    v, f, _ = mesh(line)
    edges, _ = boundary_edges(v, f)
    assert all(a[1] == pytest.approx(-walls.SINK_M) and b[1] == pytest.approx(-walls.SINK_M) for a, b in edges)
    v2, f2, _ = walls.rampart_mesh([LineString([(-20, -30), (20, -30)])], flat_terrain(), 8.0, 6.0, 10.0, FACE, EARTH, (0, 0), caps_of=[line])
    edges2, _ = boundary_edges(v2, f2)
    assert any(a[1] > 0 for a, _b in edges2), "a cut end must stay open"


def test_the_outer_side_follows_the_centroid_not_the_direction_of_the_line():
    east = LineString([(-40, -30), (40, -30)])
    west = LineString([(40, -30), (-40, -30)])
    for ln in (east, west):                                             # the line lies south of the centre: outward is south
        v, f, c = mesh(ln, centre=(0.0, 0.0))
        face = c[:, 0] == FACE[0]
        assert np.allclose(v[face][:, 2], 30.0)                         # scene z = -north: the face stands at north = -30
        assert v[~face][:, 2].min() < 30.0 and v[~face][:, 2].max() <= 30.0 + 1e-6
    assert walls.outer_sign(east, (0, 0)) == -walls.outer_sign(west, (0, 0))


def test_a_cut_piece_keeps_the_side_of_its_parent():
    parent = square()
    piece = LineString([(-50, 20), (-50, -20)])                          # runs against the parent direction (south on the west side, ccw goes south there)
    v, f, c = walls.rampart_mesh([piece], flat_terrain(), 8.0, 6.0, 10.0, FACE, EARTH, (0, 0), caps_of=[parent])
    assert (c[:, 0] == FACE[0]).any()
    face = c[:, 0] == FACE[0]
    assert np.allclose(v[face][:, 0], -50.0)
    assert v[~face][:, 0].max() > -50.0 + 5                              # the earth lies east of the west wall, inside the fort


def test_a_tile_mesh_without_profile_is_the_plain_ribbon():
    line = LineString([(0, 0), (60, 0)])
    w = {"lines": [line], "height_m": 7.0, "thickness_m": 2.0, "rgb": (1, 2, 3), "groups": [([line], 7.0, 2.0)]}
    v, f, c = walls.tile_mesh(w, flat_terrain(), box(-100, -100, 100, 100))
    v0, f0, c0 = walls.wall_mesh([line], flat_terrain(), 7.0, 2.0, (1, 2, 3), [line])
    assert np.array_equal(v, v0) and np.array_equal(f, f0) and np.array_equal(c, c0)
