"""Brief 142: tree crowns from a canopy height grid (synthetic grids of 200 m x 200 m at 1 m)."""
import numpy as np

from pipeline import canopy

H = 100.0       # half side of the grid


def grid_with(*discs):
    """A height grid with discs (x, y, radius, height) in local metres."""
    y, x = np.mgrid[0:200, 0:200]
    lx, ly = x + 0.5 - H, H - (y + 0.5)
    g = np.zeros((200, 200), np.float32)
    for cx, cy, r, h in discs:
        g[np.hypot(lx - cx, ly - cy) <= r] = h
    return g


def run(height, building=None, given=()):
    building = np.zeros(height.shape, bool) if building is None else building
    return canopy.crowns(height, building, building, H, H, given)


def test_one_crown():
    new, _, _ = run(grid_with((10, 20, 4, 10)))
    assert len(new) == 1
    x, y, r, h = new[0]
    assert abs(x - 10) < 3 and abs(y - 20) < 3 and 3.5 <= r <= 5.5 and 4 <= h <= 16


def test_two_crowns_that_touch():
    new, _, _ = run(grid_with((-4, 0, 4, 9), (4, 0, 4, 9)))
    assert len(new) == 2
    (x0, y0, r0, _), (x1, y1, r1, _) = new
    assert np.hypot(x1 - x0, y1 - y0) <= r0 + r1 + 1


def test_no_crown_centre_on_a_building_and_none_on_low_canopy():
    height = grid_with((0, 0, 6, 10), (50, 50, 6, 2.5))
    building = canopy.raster(__import__("shapely").box(-10, -10, 10, 10), height.shape, H, H)
    new, _, _ = run(height, building)
    assert new == []


def test_dense_stand_is_filled_and_capped():
    height = np.full((200, 200), 14, np.float32)      # 4 ha of closed canopy
    new, _, stats = run(height)
    assert 60 <= len(new) <= 4 * canopy.CAP_PER_HA
    assert np.median([t[2] for t in new]) >= 5.0      # few large crowns, not one point for each pixel
    covered = np.zeros((200, 200), bool)
    for x, y, r, _ in new:
        covered |= grid_with((x, y, r, 1)) > 0
    assert covered.mean() > 0.7      # 40 crowns of 8 m in a hectare cover at most 80 %
    assert stats["canopy_share"] == 1.0


def test_given_tree_takes_the_canopy_radius_and_no_second_crown():
    height = grid_with((0, 0, 8, 12), (60, 0, 3, 6))
    new, given, stats = run(height, given=[(0.5, 0.5), (-60.0, 0.0)])
    assert given[0][0] >= 6.5 and given[1] is None
    assert all(np.hypot(x, y) > 3 for x, y, _, _ in new)
    assert stats["osm_trees_in_canopy"] == 1


def test_deterministic():
    height = grid_with((-4, 0, 4, 9), (4, 0, 4, 9), (30, 30, 12, 15))
    assert run(height) == run(height.copy())
