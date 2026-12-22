"""A scene that is a rectangle (scene contract v2.38, brief T09): the tiling, the terrain, the overview grid and the cover texture."""
import io
import json

import numpy as np
import pytest
from shapely import box

from pipeline.export import write_tiled_release
from pipeline.overview_grid import HEADER, pack, unpack
from pipeline.terrain import Terrain
from pipeline.tiled import COVER_MAX_PX, build_overview, build_tiles, cover_mpp
from pipeline.tiles import Tiling, halves

TILING = Tiling((1500, 500), 500)       # 3 x 1 tiles; x east -750 .. 750, y north -250 .. 250


def make_terrain(hx=750.0, hy=250.0, cell=10.0):
    ax, ay = -hx + cell * np.arange(int(2 * hx / cell) + 1), -hy + cell * np.arange(int(2 * hy / cell) + 1)
    X, Y = np.meshgrid(ax, ay)
    return Terrain((hx, hy), cell, 600 + 0.06 * Y - 0.04 * X + 4 * np.sin(X / 90.0) * np.cos(Y / 70.0), 600.0)


def test_halves_reads_a_number_or_a_pair():
    assert halves(100) == (100.0, 100.0) and halves([100, 40]) == (100.0, 40.0)


def test_a_rectangular_tiling_counts_tiles_on_each_side_and_has_no_single_n():
    assert (TILING.nx, TILING.ny, len(TILING.all())) == (3, 1, 3)
    assert TILING.bounds(0, 0) == [-750, -250, -250, 250] and TILING.bounds(2, 0) == [250, -250, 750, 250]
    assert TILING.index(-749, 0) == (0, 0) and TILING.index(10, 0) == (1, 0) and TILING.index(5000, 900) == (2, 0)      # outside: the nearest edge tile
    assert TILING.outer_sides(0, 0) == "SNW" and TILING.outer_sides(1, 0) == "SN" and TILING.outer_sides(2, 0) == "SEN"
    with pytest.raises(ValueError):
        TILING.n
    with pytest.raises(ValueError):
        TILING.half
    assert Tiling(1500, 500).n == 3 and Tiling(1500, 500).half == 750                    # a square keeps both
    for bad in ((1500, 400), (1500, 1000), (1000, 500)):
        with pytest.raises(ValueError):
            Tiling(bad, 500)


def test_a_rectangular_terrain_interpolates_and_meshes_on_its_own_grid():
    t = make_terrain()
    assert (t.nx, t.ny, t.h.shape) == (150, 50, (51, 151))
    with pytest.raises(ValueError):
        t.n
    x, y = np.array([-740.0, 0.0, 745.0]), np.array([-240.0, 3.0, 245.0])
    assert t.height(x, y) == pytest.approx(600 + 0.06 * y - 0.04 * x + 4 * np.sin(x / 90.0) * np.cos(y / 70.0) - 600, abs=0.5)
    v, f, c, n = t.tile_mesh(250, -250, 750, 250, (1, 2, 3), "SEN", inner="W")
    assert len(v) > 51 * 51      # the nodes of the tile plus the skirts
    assert v[:51 * 51, 0].min() == 250 and v[:51 * 51, 0].max() == 750 and v[:51 * 51, 2].min() == -250 and v[:51 * 51, 2].max() == 250
    mv, mf, _ = t.mesh((1, 2, 3))
    assert mf.max() < len(mv) and len(mv) == 151 * 51 + 8 * (150 + 50)
    # three tiles share the borders: the heights agree on the shared grid line
    a, b = t.tile_mesh(-750, -250, -250, 250, (1, 1, 1))[0], t.tile_mesh(-250, -250, 250, 250, (1, 1, 1))[0]
    assert np.allclose(a[a[:, 0] == -250][:, 1], b[b[:, 0] == -250][:, 1])


def test_the_overview_grid_of_a_rectangle_round_trips_and_a_square_keeps_its_header():
    t = make_terrain()
    ov, _ = build_overview([], t, TILING, {}, 1, area=True)
    g = ov["grid"]
    assert g["half"] == (750, 250) and g["cell"] == 20 and g["h"].shape == (26, 76) and np.array_equal(g["h"], t.h[::2, ::2])
    data = pack(g["h"], g["half"], g["cell"], g["skirt_bottom"])
    assert len(data) == HEADER.size + 2 * g["h"].size
    back = unpack(data)
    assert (back["n"], back["ny"], back["half"], back["half_y"]) == (75, 25, 750, 250) and back["h"].shape == (26, 76)
    assert np.abs(back["h"] - g["h"]).max() <= 0.05 + 1e-6
    sq = np.arange(16.0).reshape(4, 4)
    magic, n, reserved, *_ = HEADER.unpack_from(pack(sq, 30, 20, -5))
    assert (n, reserved) == (3, 0) and unpack(pack(sq, 30, 20, -5))["ny"] == 3        # a square writes 0 in the second field, as before


def test_the_cover_texture_of_a_rectangle_has_the_shape_of_the_rectangle_and_a_wide_scene_takes_a_coarser_pixel():
    from PIL import Image
    from pipeline.scene import PALETTE
    t = make_terrain()
    ov, _ = build_overview([], t, TILING, {"forest": box(300, -200, 700, 200)}, 1, area=True)
    tex = ov["cover"]
    im = np.asarray(Image.open(io.BytesIO(tex["png"])))
    assert im.shape == (125, 375, 4) and tex["size"] == [375, 125] and tex["box"] == (-750, -250, 750, 250)
    assert tuple(im[62, 300]) == (*PALETTE["forest"], 255) and im[62, 20, 3] == 0
    assert cover_mpp(15750, 4750) == 4.0 and cover_mpp(31500, 9500) == 8.0 and cover_mpp(16000, 5000) == 4.0
    assert 2 * 31500 / cover_mpp(31500, 9500) <= COVER_MAX_PX and 2 * 16000 / 4.0 <= COVER_MAX_PX + 1


def test_a_rectangular_release_writes_its_grid_and_all_its_tiles(tmp_path):
    t = make_terrain()
    tiles, _ = build_tiles([], t, [], [], np.zeros((0, 2)), 1, TILING)
    assert sorted(tiles) == [(0, 0), (1, 0), (2, 0)]
    ov, _ = build_overview([], t, TILING, {"forest": box(300, -200, 700, 200)}, 1, [("roads", "road", box(-700, 50, 700, 62), 0.1)], area=True)
    town = {"id": "rect", "name": "R", "kind": "area", "size_m": [1500, 500], "buffer_m": 0, "home_camera": {"bearing": 0, "tilt": 50, "zoom": 1}}
    m = write_tiled_release(tmp_path, town, TILING, {"lon": 25.0, "lat": 45.0, "east": 0, "north": 0, "elevation": 600}, ov, tiles, [], [], built="x")
    assert m["size_m"] == [1500, 500] and m["tiles"]["grid"] == [3, 1] and len(m["tiles"]["list"]) == 3
    assert m["tiles"]["list"][2]["bounds"] == [250, -250, 750, 250]
    assert m["files"]["overview_terrain"]["n"] == 75 and m["files"]["overview_terrain"]["ny"] == 25
    assert json.loads((tmp_path / "manifest.json").read_text())["files"]["overview_cover"]["size"] == [375, 125]


def _sea_case(hx, hy):
    """A coast along x = 100 (sea east of it) on a terrain of half sides (hx, hy), synthetic data of tests/test_engine24.py."""
    import shapely
    from pipeline.build import sea_setup
    from tests.test_engine24 import COAST, make_raw
    t = make_terrain(hx, hy)
    raw = make_raw({1: ([(100, -5000), (100, 5000)], COAST)})
    region = box(-hx, -hy, hx, hy)
    return t, sea_setup(raw, {"piers": []}, t, region, 600.0), region


def test_a_rectangular_scene_with_a_sea_builds_its_water_and_its_skirt():
    """Brief 101: `sea_setup` on a rectangle used the x axis for both axes and stopped with an IndexError."""
    import numpy as np
    t, sea, _ = _sea_case(750.0, 250.0)
    assert sea["half"] == (750.0, 250.0)
    X, Y = np.meshgrid(t.axis, t.axis_y)
    east = X > 100
    assert (t.h[east] < -0.99).all() and (t.h[X < 90] > -0.5).any()            # the sea nodes lie 1 m under the surface
    from pipeline.sea import sea_surface
    v, f = sea_surface(sea["geom"], sea["y"], sea["half"])
    sk = v[:, 1] < sea["y"] - 1       # the skirt hangs under the surface
    assert sk.any() and np.abs(v[sk, 2]).max() <= 250.0 + 1e-6 and np.abs(v[:, 0]).max() <= 750.0 + 1e-6
    # the skirt stands on the east edge (x = 750) and on the south and north edges of the sea, not on the (inner) coast
    assert (v[sk, 0] == 750.0).any() and (np.abs(v[sk, 2]) == 250.0).any()


def test_a_square_scene_with_a_sea_gives_the_same_terrain_and_skirt_as_before():
    """Brief 101: for a square the new code (second axis) gives the grid of the old code (the same axis twice), byte for byte."""
    import numpy as np
    import shapely
    from pipeline import sea as sea_mod
    t, sea, region = _sea_case(750.0, 750.0)
    ref = make_terrain(750.0, 750.0)
    X, Y = np.meshgrid(ref.axis, ref.axis)                    # the old grid
    inside = shapely.intersects_xy(sea["geom"], X.ravel(), Y.ravel()).reshape(X.shape)
    ref.h[inside] = np.minimum(ref.h[inside], sea["y"] - sea_mod.SEA_DROP_M)
    h = ref.h.ravel()                                         # the old shore clamp
    px, py = X.ravel(), Y.ravel()
    near = shapely.dwithin(sea["geom"], shapely.points(px, py), sea_mod.SHORE_BAND_M) & ~shapely.intersects_xy(sea["geom"], px, py)
    d = shapely.distance(sea["geom"], shapely.points(px[near], py[near]))
    lo = sea["y"] + sea_mod.SHORE_LIFT_M
    h[near] = np.clip(h[near], lo, lo + sea_mod.SHORE_SLOPE * d)
    assert t.h.tobytes() == h.reshape(ref.h.shape).tobytes()
    assert sea["half"] == 750.0
    assert sea_mod.edge_skirt(sea["geom"], sea["y"], 750.0)[0].tobytes() == sea_mod.edge_skirt(sea["geom"], sea["y"], (750.0, 750.0))[0].tobytes()


def test_cover_pixel_and_smallest_overview_building_are_set_by_two_keys_and_default_to_4_m_and_40_m2():
    """Brief 101: `cover_mpp` and `overview_min_area_m2` of town.yaml reach `build_overview` (area scenes). Defaults give the output of before."""
    from pipeline.tiled import COVER_MPP, OVERVIEW_MIN_AREA_M2, assign_tiles
    from tests.test_tiled import house
    assert (COVER_MPP, OVERVIEW_MIN_AREA_M2) == (4.0, 40.0)
    t = make_terrain()
    small, big = house(1, -600, 0, 10, 10), house(2, 0, 0, 14, 12)          # 100 m2 and 168 m2
    assign_tiles([small, big], TILING)

    def ov(**kw):
        out, _ = build_overview([small, big], t, TILING, {"forest": box(300, -200, 700, 200)}, 1, area=True, **kw)
        ids = {int(f) for n, (v, fa, c, fid) in out["layers"].items() if n.startswith("ov_") for f in np.unique(fid)}
        return out["cover"], ids
    cover, ids = ov()
    assert cover["mpp"] == 4.0 and cover["size"] == [375, 125] and ids == {1, 2}
    cover2, ids2 = ov(cover_mpp_m=8.0, min_area_m2=150.0)
    assert cover2["mpp"] == 8.0 and cover2["size"] == [188, 62] and ids2 == {2}         # a coarser pixel and no volume under 150 m2
    assert ov(cover_mpp_m=4.0, min_area_m2=40.0)[0]["png"] == cover["png"]


# ---- brief T10: the `tracks` clip, the `mtb` clip and the sliver fallback of `tiled._clip` on a rectangle ----

def test_the_tracks_clip_follows_a_rectangle_and_a_square_gives_the_same_pieces_as_a_pair():
    from pipeline.tracks import process_activity
    t = make_terrain()
    seg = [np.column_stack([np.linspace(-900, 900, 361), np.full(361, 100.0)]), np.column_stack([np.zeros(161), np.linspace(-400, 400, 161)])]       # one across, one along; 5 m steps
    wide = process_activity([seg[0]], (750.0, 250.0), t, trim_m=0)
    tall = process_activity([seg[1]], (750.0, 250.0), t, trim_m=0)
    assert len(wide) == 1 and wide[0][:, 0].min() < -740 and wide[0][:, 0].max() > 740 and wide[0][:, 0].min() >= -750.1       # all 1500 m of the width
    assert len(tall) == 1 and tall[0][:, 1].min() >= -250.1 and tall[0][:, 1].max() <= 250.1 and tall[0][:, 1].max() > 240      # cut at the depth, not at 750
    sq = process_activity(seg, 250.0, t, trim_m=0)
    pair = process_activity(seg, (250.0, 250.0), t, trim_m=0)
    assert [p.tolist() for p in sq] == [p.tolist() for p in pair]


def test_the_mtb_clip_follows_a_rectangle():
    from pipeline.mtb import add_trails

    class Flat:
        def height(self, x, y):
            return np.asarray(x) * 0.0
    fs = [{"properties": {"name": "A", "tf_id": 1}, "geometry": {"coordinates": [[-900, 100], [900, 100]]}},
          {"properties": {"name": "B", "tf_id": 2}, "geometry": {"coordinates": [[0, 100], [0, 600]]}}]
    routes = {"schema": 1, "lines": {}, "routes": {}}
    assert add_trails(routes, fs, lambda lon, lat: (lon, lat), (750.0, 250.0), Flat(), 0.0) == 2
    assert routes["routes"]["trailforks/1"]["len_m"] == 1500 and routes["routes"]["trailforks/2"]["len_m"] == 150     # 750 m each side; 250 - 100 m deep


def test_the_clip_of_a_sliver_falls_back_to_the_full_intersection(monkeypatch):
    import shapely
    from pipeline import tiled
    g = box(-10, -10, 30, 30)

    def boom(*a, **k):
        raise shapely.errors.GEOSException("Invalid number of points in LinearRing")
    monkeypatch.setattr(tiled.shapely, "clip_by_rect", boom)
    out = tiled._clip(g, 0, 0, 20, 20)
    assert out.equals(box(0, 0, 20, 20))
    bow = shapely.Polygon([(0, 0), (30, 30), (30, 0), (0, 30)])        # a bow tie: invalid, repaired before the cut
    out = tiled._clip(bow, 0, 0, 20, 20)
    assert out.is_valid and 0 < out.area < 400
