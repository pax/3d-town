"""Brief 29: footpaths, rails, waterline, group fields, on small synthetic inputs."""
import numpy as np
import shapely
from shapely import LineString, box

from test_engine24 import HALF, flat_terrain, make_raw
from pipeline.features import split_features


def raw_with(ways, polys=()):
    raw = make_raw(ways)
    raw["polys"] = list(polys)
    return raw


WOOD = box(-100, -100, 100, 100)
POLY_WOOD = ("way/9", {"natural": "wood"}, WOOD, None)
PARK = ("way/8", {"leisure": "park"}, box(300, -100, 500, 100), None)


def test_forest_footway_is_a_narrow_trail_whatever_its_surface():
    raw = raw_with({1: ([(-50, 0), (50, 0)], {"highway": "footway", "surface": "paving_stones"})}, [POLY_WOOD])
    f = split_features(raw, HALF, forest=True)
    assert len(f["trail_forest"]) == 1 and not f["plaza"]
    assert abs(f["trail_forest"][0].area - 100 * 1.2) < 1.0


def test_track_in_forest_keeps_two_metres():
    raw = raw_with({1: ([(-50, 0), (50, 0)], {"highway": "track"})}, [POLY_WOOD])
    f = split_features(raw, HALF, forest=True)
    assert abs(f["trail_forest"][0].area - 100 * 2.0) < 1.0


def test_paved_park_footway_and_a_street_footway_keep_their_look():
    raw = raw_with({1: ([(350, 0), (450, 0)], {"highway": "footway", "surface": "asphalt"}),
                    2: ([(320, 20), (480, 20)], {"highway": "footway"}),            # no surface: paved by default in a park
                    3: ([(-600, 0), (-500, 0)], {"highway": "footway"})}, [PARK])      # on no green ground
    f = split_features(raw, HALF, forest=True)
    assert not f["trail_green"] and not f["trail_forest"]
    assert len(f["plaza"]) == 3


def test_unpaved_path_in_a_park_is_a_green_trail():
    raw = raw_with({1: ([(350, 0), (450, 0)], {"highway": "path", "surface": "ground"}),
                    2: ([(350, 30), (450, 30)], {"highway": "path"}),
                    3: ([(350, -30), (450, -30)], {"highway": "path", "surface": "sett"})}, [PARK])
    f = split_features(raw, HALF, forest=True)
    assert len(f["trail_green"]) == 2 and len(f["plaza"]) == 1


def test_a_line_mostly_outside_the_wood_stays_plain():
    raw = raw_with({1: ([(80, 0), (400, 0)], {"highway": "path"})}, [POLY_WOOD])      # 20 m inside, 300 m outside
    f = split_features(raw, HALF, forest=True)
    assert not f["trail_forest"] and len(f["plaza"]) == 1


def test_a_bridge_path_is_not_a_trail():
    raw = raw_with({1: ([(-50, 0), (50, 0)], {"highway": "footway", "bridge": "yes"})}, [POLY_WOOD])
    f = split_features(raw, HALF, forest=True)
    assert not f["trail_forest"] and len(f["bridges"]) == 1


def test_a_rail_track_has_two_thin_lines_and_a_tram_has_none():
    raw = raw_with({1: ([(0, 0), (100, 0)], {"railway": "rail"}),
                    2: ([(0, 50), (100, 50)], {"railway": "tram"})})
    f = split_features(raw, HALF)
    assert len(f["rail_lines"]) == 1 and len(f["rails"]) == 1 and len(f["trams"]) == 1
    lines = f["rail_lines"][0]
    assert abs(lines.area - 2 * 0.3 * 100) < 1.0                      # two bands 0.3 m wide, 100 m long
    assert lines.bounds[1] < -0.8 and lines.bounds[3] > 0.8           # at 0.75 m on each side of the centreline
    assert not lines.intersects(shapely.LineString([(0, 0), (100, 0)]))
    assert f["rails"][0].contains(lines.buffer(-0.01))                # the lines lie on the 3 m ballast strip


def test_a_rail_bridge_has_no_rail_lines_on_the_ground():
    f = split_features(raw_with({1: ([(0, 0), (100, 0)], {"railway": "rail", "bridge": "yes"})}), HALF)
    assert not f["rail_lines"] and len(f["bridges"]) == 1


def test_shore_clamp_keeps_the_land_near_the_coast_low_and_leaves_the_rest():
    from pipeline import sea as sea_mod
    t = flat_terrain(level=17.0)
    t.h[:] = 3.0                                        # land 3 m above the origin everywhere
    sea = box(-HALF, -HALF, 0.0, HALF)                  # the west half is sea, the coastline runs along x = 0
    y = 0.0
    sea_mod.lower_under(t, sea, y)
    n = sea_mod.shore_clamp(t, sea, y)
    X, _ = np.meshgrid(t.axis, t.axis)
    assert n > 0
    assert (t.h[X < 0] < 0).all()                       # the sea nodes stay under the surface
    d = X                                               # distance of a land node from the coastline
    near = (X > 0) & (X <= sea_mod.SHORE_BAND_M)
    assert (t.h[near] <= y + sea_mod.SHORE_LIFT_M + sea_mod.SHORE_SLOPE * d[near] + 1e-9).all()
    assert (t.h[near] >= y + sea_mod.SHORE_LIFT_M - 1e-9).all()
    assert (t.h[X > sea_mod.SHORE_BAND_M] == 3.0).all()     # further inland nothing changes


def test_shore_clamp_raises_a_land_node_that_lies_below_the_sea():
    from pipeline import sea as sea_mod
    t = flat_terrain(level=17.0)
    t.h[:] = -2.0
    sea = box(-HALF, -HALF, 0.0, HALF)
    sea_mod.lower_under(t, sea, 0.0)
    sea_mod.shore_clamp(t, sea, 0.0)
    X, _ = np.meshgrid(t.axis, t.axis)
    assert (t.h[(X > 0) & (X <= 15)] >= 0.05 - 1e-9).all()
    assert (t.h[X > 15] == -2.0).all()


def test_shore_clamp_with_no_sea_changes_nothing():
    from pipeline import sea as sea_mod
    t = flat_terrain(level=17.0)
    before = t.h.copy()
    assert sea_mod.shore_clamp(t, None, 0.0) == 0
    assert (t.h == before).all()


def test_a_group_names_the_piece_with_the_largest_footprint_as_main():
    from pipeline.export import _group_table
    from pipeline.scene import Building
    big = Building(fid=7, osm="way/1", poly=box(0, 0, 20, 10), height_m=21.0, parent="way/9", parent_name="Teatrul")
    tower = Building(fid=3, osm="way/2", poly=box(20, 0, 24, 4), height_m=34.0, parent="way/9", parent_name="Teatrul")
    g = _group_table([big, tower])["way/9"]
    assert g["top"] == 3 and g["height_m"] == 34.0           # the tallest piece, as before
    assert g["main"] == 7 and g["main_height_m"] == 21.0     # the largest footprint


def test_main_ties_go_to_the_lowest_fid():
    from pipeline.export import _group_table
    from pipeline.scene import Building
    a = Building(fid=5, osm="way/1", poly=box(0, 0, 10, 10), height_m=9.0, parent="way/9")
    b = Building(fid=2, osm="way/2", poly=box(10, 0, 20, 10), height_m=12.0, parent="way/9")
    assert _group_table([a, b])["way/9"]["main"] == 2


def test_overview_forest_tone_is_darker_mottled_and_a_function_of_the_position():
    from pipeline import tiled
    x, y = np.meshgrid(np.arange(0, 600, 20.0), np.arange(0, 600, 20.0))
    k = tiled.forest_tone(x.ravel(), y.ravel(), 1)
    assert (k < 1.0).mean() > 0.9 and k.min() > 0.75 and k.max() < 1.05
    assert k.std() > 0.02                                                   # mottled, not flat
    assert (tiled.forest_tone(x.ravel(), y.ravel(), 1) == k).all()          # same input, same tone


def test_overview_trees_take_every_nth_forest_point_and_stay_in_their_tile():
    from pipeline import tiled
    from pipeline.tiles import Tiling
    til = Tiling(1500, 500)
    rng = np.random.default_rng(3)
    pts = rng.uniform(-700, 700, size=(400, 2))
    coarse = flat_terrain(level=5.0)
    out = tiled.overview_trees(pts, coarse, 1, til)
    n = sum(len(v[1]) // 6 for v in out.values())
    assert n == len(range(0, 400, tiled.OVERVIEW_TREE_EVERY))                # 6 triangles each
    for (i, j), (v, f, c) in out.items():
        assert len(c) == len(v) and f.max() < len(v)
        x0, y0, x1, y1 = til.local_box(i, j)
        assert (v[:, 0] > x0 - 6).all() and (v[:, 0] < x1 + 6).all()         # a cone may reach over the edge by its radius
    assert tiled.overview_trees(None, coarse, 1, til) == {} and tiled.overview_trees(np.zeros((0, 2)), coarse, 1, til) == {}


def test_outline_with_a_height_under_1_m_is_no_building():
    """The fountain of Peles (height=0.4) stood as a drum of 11.5 m. Heights of 1 and 2 stay: they often mean floors."""
    def poly(i, **tags):
        return (f"way/{i}", {"building": "yes", **tags}, box(10 * i, 0, 10 * i + 8, 8), None)
    f = split_features(raw_with({}, [poly(1, height="0.4"), poly(2, height="1"), poly(3), poly(4, height="0.5", **{"building:levels": "2"})]), HALF)
    assert [b[0] for b in f["buildings"]] == ["way/2", "way/3", "way/4"]
