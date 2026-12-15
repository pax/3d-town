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
