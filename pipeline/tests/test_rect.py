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
