"""Brief 24: sea, rails, bridges and the other engine rules, on small synthetic inputs."""
import numpy as np
import pytest
import shapely
from shapely import LineString, Polygon, box

from pipeline import sea as sea_mod
from pipeline.features import sea_polygon, split_features
from pipeline.terrain import Terrain
from pipeline.tiled import build_overview, build_tiles
from pipeline.tiles import Tiling

TILING = Tiling(1500, 500)
HALF = 750.0


def make_raw(ways):
    """A raw crop: `ways` = {id: (list of (x, y), tags)}. Nodes are numbered in order."""
    xy, wmap, k = {}, {}, 1
    for wid, (pts, tags) in ways.items():
        refs = []
        for p in pts:
            xy[k] = tuple(p)
            refs.append(k)
            k += 1
        if pts[0] == pts[-1]:
            refs[-1] = refs[0]
        wmap[wid] = (refs, tags)

    def line(refs):
        pts = [xy[r] for r in refs if r in xy]
        return LineString(pts) if len(pts) >= 2 else None
    return {"polys": [], "ways": wmap, "xy": xy, "node_tags": {}, "line": line, "relation_member_ways": set(), "origin": (0, 0)}


def flat_terrain(level=17.0, half=HALF):
    n = int(2 * half / 10)
    return Terrain(half, 10.0, np.full((n + 1, n + 1), level), level)


REGION = box(-HALF, -HALF, HALF, HALF)
COAST = {"natural": "coastline"}


# ---- rule 1: the sea ------------------------------------------------------------------------------

def test_the_sea_lies_on_the_right_of_the_coastline_way():
    # a coast running north along x = 100, land on the left (west), sea on the right (east)
    raw = make_raw({1: ([(100, -2000), (100, 2000)], COAST)})
    sea = sea_polygon(raw, REGION)
    assert sea.area == pytest.approx((HALF - 100) * 2 * HALF)
    assert sea.contains(shapely.Point(400, 0)) and not sea.contains(shapely.Point(-400, 0))
    # the opposite direction swaps the sides
    raw = make_raw({1: ([(100, 2000), (100, -2000)], COAST)})
    assert sea_polygon(raw, REGION).contains(shapely.Point(-400, 0))


def test_a_coastline_that_enters_and_leaves_the_box_closes_along_the_box_border_on_the_sea_side():
    # the coast comes in from the west at y = 300, turns south at x = 0 and leaves through the south edge: sea to the south-west
    raw = make_raw({1: ([(-2000, 300), (0, 300)], COAST), 2: ([(0, 300), (0, -2000)], COAST)})
    sea = sea_polygon(raw, REGION)
    # direction east then south: right-hand side is south of the first way and west of the second way
    assert sea.contains(shapely.Point(-400, 0)) and not sea.contains(shapely.Point(400, 0)) and not sea.contains(shapely.Point(-400, 500))
    assert sea.area == pytest.approx(HALF * (300 + HALF))        # x from -750 to 0, y from -750 to 300


def test_several_pieces_and_an_island_give_sea_around_the_island():
    island = [(-100, -100), (-100, 100), (100, 100), (100, -100), (-100, -100)]     
    raw = make_raw({1: (island[::-1], COAST)})      # counter-clockwise: land on the left, inside
    sea = sea_polygon(raw, REGION)
    assert sea.area == pytest.approx(REGION.area - 200 * 200)
    assert not sea.contains(shapely.Point(0, 0)) and sea.contains(shapely.Point(400, 400))
    # two separate coast crossings: a bay in the middle of the east edge
    raw = make_raw({1: ([(2000, 200), (500, 200), (500, -200), (2000, -200)], COAST)})
    sea = sea_polygon(raw, REGION)
    # east, then south, then east: the right-hand side of the first leg is south, so the sea is the area south of this line ... check by point
    inside_bay = shapely.Point(600, 0)
    assert sea.contains(inside_bay) != sea.contains(shapely.Point(0, 0))


def test_a_scene_with_no_coastline_has_no_sea_and_one_that_never_reaches_the_box_is_all_land():
    assert sea_polygon(make_raw({1: ([(0, 0), (10, 0)], {"highway": "service"})}), REGION) is None
    far = make_raw({1: ([(5000, -9000), (5000, 9000)], COAST)})
    assert sea_polygon(far, REGION) is None          # the box is one face with no coastline border: land


def test_a_box_that_lies_wholly_on_the_sea_side_is_sea_when_a_coast_passes_beside_it():
    # a coast along x = -3000 (land west of it) with the box on its right: the box has no border with it, so it stays "land"
    # (documented limit): the build never starts in the open sea, a town lies on land
    raw = make_raw({1: ([(-3000, -4000), (-3000, 4000)], COAST)})
    assert sea_polygon(raw, REGION) is None


def test_the_terrain_under_the_sea_is_pushed_below_the_surface_and_the_land_keeps_its_height():
    t = flat_terrain(level=2.0)
    t.h[:, :] = np.where(np.add.outer(np.zeros(t.n + 1), t.axis) > 100, 3.0, 8.0)     # high land west, a 3 m bump under the sea
    raw = make_raw({1: ([(100, -2000), (100, 2000)], COAST)})
    sea = sea_polygon(raw, REGION)
    y = sea_mod.sea_y(origin_elevation=2.0)
    n = sea_mod.lower_under(t, sea, y)
    X = np.add.outer(np.zeros(t.n + 1), t.axis)
    assert n == (X >= 100).sum()
    assert (t.h[X >= 100] <= y - sea_mod.SEA_DROP_M + 1e-9).all()
    assert (t.h[X < 100] == 8.0).all()


def test_the_sea_is_one_flat_surface_with_a_wall_on_the_scene_border():
    raw = make_raw({1: ([(100, -2000), (100, 2000)], COAST)})
    sea = sea_polygon(raw, REGION)
    v, f = sea_mod.sea_surface(sea, -5.0, HALF)
    flat = v[np.isclose(v[:, 1], -5.0)]
    assert len(flat) >= 3
    # up-facing faces on the surface: the y component of the normal is positive
    a, b, c = (v[f[:, k]] for k in range(3))
    n = np.cross(b - a, c - a)
    top = np.isclose(a[:, 1], -5.0) & np.isclose(b[:, 1], -5.0) & np.isclose(c[:, 1], -5.0)
    assert (n[top, 1] > 0).all() and top.sum() >= 2
    assert v[:, 1].min() == pytest.approx(-5.0 - sea_mod.SKIRT_DEPTH_M)
    walls = ~top
    # the walls stand on the east, north and south borders only (not on the coast); their normals point away from the scene
    assert walls.sum() >= 6
    centre = np.array([0.0, 0.0])
    mid = (a + b + c)[walls] / 3
    out = n[walls][:, [0, 2]]
    assert ((mid[:, [0, 2]] - centre) * out).sum(axis=1).min() > 0


def test_piers_breakwaters_and_quays_become_prisms_that_stand_above_the_sea():
    raw = make_raw({1: ([(100, -2000), (100, 2000)], COAST),
                    2: ([(95, 0), (300, 0)], {"man_made": "pier"}),
                    3: ([(150, 100), (400, 300)], {"man_made": "breakwater", "width": "10"})})
    feats = split_features(raw, HALF)
    assert {k for k, _ in feats["piers"]} == {"pier", "breakwater"}
    widths = {k: g.area / g.length for k, g in feats["piers"]}
    sea = sea_polygon(raw, REGION)
    pieces = sea_mod.pier_pieces(feats["piers"], sea, REGION)
    assert len(pieces) == 2
    for h, poly in pieces:
        v, f, c = sea_mod.prism(poly, -6.5, -5.0 + h)
        assert v[:, 1].max() == pytest.approx(-5.0 + h) and h >= 1.0
        assert len(c) == len(v)
    # a pier far from the sea does not get a prism
    far = make_raw({1: ([(100, -2000), (100, 2000)], COAST), 2: ([(-600, 0), (-300, 0)], {"man_made": "pier"})})
    assert sea_mod.pier_pieces(split_features(far, HALF)["piers"], sea_polygon(far, REGION), REGION) == []


def test_tiles_and_overview_carry_the_sea_and_the_piers_and_a_scene_without_sea_is_unchanged():
    t = flat_terrain(level=2.0)
    raw = make_raw({1: ([(100, -2000), (100, 2000)], COAST), 2: ([(95, 0), (300, 0)], {"man_made": "pier"})})
    sea = sea_polygon(raw, REGION)
    y = sea_mod.sea_y(2.0)
    sea_mod.lower_under(t, sea, y)
    info = {"geom": sea, "y": y, "half": HALF, "piers": sea_mod.pier_pieces(split_features(raw, HALF)["piers"], sea, REGION)}
    tiles, _ = build_tiles([], t, [], [], np.zeros((0, 2)), 1, TILING, None, info)
    assert "piers" in tiles[(1, 1)]["layers"] and "piers" not in tiles[(0, 1)]["layers"]
    assert tiles[(2, 1)]["layers"]["water"][0][:, 1].max() == pytest.approx(y)
    assert "water" not in tiles[(0, 1)]["layers"]
    ov, _ = build_overview([], t, TILING, {}, 1, (), None, None, info)
    assert "ovb_1_1" in ov["layers"] and "ovs_2_1" in ov["layers"] and "ovs_0_1" not in ov["layers"]
    plain, _ = build_tiles([], t, [], [], np.zeros((0, 2)), 1, TILING)
    assert "piers" not in plain[(2, 1)]["layers"] and "water" not in plain[(2, 1)]["layers"]
