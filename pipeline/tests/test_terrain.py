"""Terrain v2 checks (docs/specs/terrain.md): grid, mesh, drape, source loader."""
import numpy as np
import pytest
import rasterio
from rasterio.transform import from_origin
import shapely
from shapely import Polygon, box

from pipeline import fetch
from pipeline.terrain import Terrain, load_terrain
from test_roofs import edge_counts, weld

N, CELL = 12, 10.0
HALF = N * CELL / 2


@pytest.fixture
def terrain():
    ax = -HALF + CELL * np.arange(N + 1)
    X, Y = np.meshgrid(ax, ax)
    elev = 600 + 0.1 * Y - 0.07 * X + 3 * np.sin(X / 17.0) * np.cos(Y / 13.0)
    return Terrain(HALF, CELL, elev, 600.0)


def test_nodes_are_multiples_of_the_cell_size(terrain):
    assert np.allclose(terrain.axis / CELL, np.round(terrain.axis / CELL))


def test_height_equals_the_mesh_triangle(terrain):
    """The height function is the barycentric height on the mesh triangle, split from the
    north-west to the south-east node (spec section 5.3 and 5.4)."""
    v, f, _ = terrain.mesh((1, 2, 3))
    n = (N + 1) ** 2
    tris = v[f[: 2 * N * N]]                 # terrain faces, before the skirt
    rng = np.random.default_rng(3)
    for _ in range(300):
        x, y = rng.uniform(-HALF + 0.01, HALF - 0.01, 2)
        t = [t for t in tris if shapely.Polygon(t[:, [0, 2]] * [1, -1]).contains(shapely.Point(x, y))]
        assert len(t) == 1
        a, b, c = t[0]
        # plane through the triangle: y_up as a function of (x, z = -north)
        A = np.array([[a[0], a[2], 1], [b[0], b[2], 1], [c[0], c[2], 1]])
        coef = np.linalg.solve(A, [a[1], b[1], c[1]])
        assert terrain.height(x, y) == pytest.approx(coef @ [x, -y, 1], abs=1e-9)
    # the diagonal of every cell joins the NW and the SE node: the NW node is shared by two triangles
    cell = terrain.triangles_xy()[[0, N * N]]
    assert {tuple(p) for p in cell[0]} & {tuple(p) for p in cell[1]} == {(-HALF + CELL, -HALF), (-HALF, -HALF + CELL)}
    assert len(v) == n + 16 * N


def test_mesh_is_closed_except_the_skirt_bottom_and_faces_up(terrain):
    v, f, c = terrain.mesh((178, 172, 150))
    wv, wf = weld(v, f)
    count = edge_counts(wf)
    floor = v[:, 1].min()
    open_edges = [e for e, k in count.items() if k != 2 and not (abs(wv[e[0], 1] - floor) < 1e-6 and abs(wv[e[1], 1] - floor) < 1e-6)]
    assert not open_edges                                         # T5
    nrm = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    nrm /= np.linalg.norm(nrm, axis=1, keepdims=True)
    top = np.arange(len(f)) < 2 * N * N
    assert (nrm[top][:, 1] > 0).all()
    skirt = nrm[~top]
    assert np.abs(skirt[:, 1]).max() < 1e-9
    centre = v[f[~top]].mean(axis=1)
    assert ((skirt[:, [0, 2]] * centre[:, [0, 2]]).sum(axis=1) > 0).all()     # the skirt faces outward
    assert v[:, 1].min() == pytest.approx(terrain.h.min() - 10.0)


def test_drape_lies_0_04_to_0_12_m_above_the_terrain_and_covers_the_polygon(terrain):
    poly = Polygon([(-40, -30), (35, -42), (50, 20), (0, 45), (-45, 10)]).difference(box(-10, -10, 8, 8))
    for dy in (0.05, 0.10):
        v, f = terrain.drape(poly, dy)
        d = v[:, 1] - terrain.height(v[:, 0], -v[:, 2])
        assert d.min() >= 0.04 and d.max() <= 0.12, (d.min(), d.max())     # T4
        a, b, c = (v[f[:, k]] for k in range(3))
        n = np.cross(b - a, c - a)
        assert (n[:, 1] > 0).all()
        plan = 0.5 * np.abs((b[:, 0] - a[:, 0]) * (c[:, 2] - a[:, 2]) - (c[:, 0] - a[:, 0]) * (b[:, 2] - a[:, 2]))
        assert plan.sum() == pytest.approx(poly.area, rel=0.005)


def test_outline_samples_follow_the_outline(terrain):
    p = box(0, 0, 9, 4)
    s = terrain.outline_samples(p)
    assert len(s) >= 4 + 3
    assert shapely.distance(shapely.points(s), p.exterior).max() < 1e-9


def write_raster(path, values, lon0=25.58, lat0=45.65, step=1 / 3600):
    with rasterio.open(path, "w", driver="GTiff", height=values.shape[0], width=values.shape[1], count=1, dtype="float32",
                       crs="EPSG:4326", transform=from_origin(lon0, lat0, step, step)) as dst:
        dst.write(values.astype("float32"), 1)


def test_loader_stops_when_the_two_sources_disagree(tmp_path):          # T1
    from pipeline.features import to_local_transformer
    _, e0, n0 = to_local_transformer(25.589, 45.642)
    base = 600 + np.add.outer(np.arange(60) * 0.5, np.arange(60) * 0.2)
    write_raster(tmp_path / "gedtm.tif", base)
    write_raster(tmp_path / "glo_ok.tif", base + 3)
    write_raster(tmp_path / "glo_bad.tif", base + 25)
    z = load_terrain("gedtm30", tmp_path / "gedtm.tif", tmp_path / "glo_ok.tif", e0, n0, 100.0, 10.0)
    assert z.shape == (21, 21) and 590 < z.min() and z.max() < 650
    # F19: the raster grows by 0.5 m per row going south and by 0.2 m per column going east. Grid row 0 is the
    # south edge and the last row is the north edge (the raster's first row); columns run east.
    assert z[0].mean() > z[-1].mean() + 2, "north-south flip"
    assert z[:, -1].mean() > z[:, 0].mean() + 0.5, "east-west flip"
    with pytest.raises(RuntimeError, match="T1"):
        load_terrain("gedtm30", tmp_path / "gedtm.tif", tmp_path / "glo_bad.tif", e0, n0, 100.0, 10.0)
    nodata = base.copy()
    nodata[5, 5] = 3.4028235e38
    write_raster(tmp_path / "gedtm_nd.tif", nodata)
    with pytest.raises(RuntimeError, match="T1"):
        load_terrain("gedtm30", tmp_path / "gedtm_nd.tif", tmp_path / "glo_ok.tif", e0, n0, 100.0, 10.0)
    with pytest.raises(ValueError):
        load_terrain("srtm", tmp_path / "gedtm.tif", tmp_path / "glo_ok.tif", e0, n0, 100.0, 10.0)


def test_glo30_fallback_removes_thin_peaks(tmp_path):
    from pipeline.features import to_local_transformer
    _, e0, n0 = to_local_transformer(25.589, 45.642)
    base = np.full((60, 60), 600.0)
    spiked = base.copy()
    spiked[30, 30] = 640.0                                   # one cell of canopy
    write_raster(tmp_path / "gedtm.tif", base)
    write_raster(tmp_path / "glo.tif", spiked)
    raw = load_terrain("gedtm30", tmp_path / "gedtm.tif", tmp_path / "glo.tif", e0, n0, 100.0, 10.0)
    opened = load_terrain("glo30", tmp_path / "gedtm.tif", tmp_path / "glo.tif", e0, n0, 100.0, 10.0)
    assert np.ptp(raw) < 1e-6 and np.ptp(opened) < 1e-6      # a 5 x 5 opening removes the peak, no blur


GEDTM = fetch.SOURCES / "gedtm30_brasov_window.tif"


@pytest.mark.skipif(not GEDTM.exists(), reason="pinned sources are not on this machine")
def test_pinned_window_is_recorded_and_both_sources_give_the_origin_elevation():
    import json
    from pipeline.features import to_local_transformer
    entry = json.loads((fetch.SOURCES / "SOURCES.json").read_text())[GEDTM.name]
    for key in ("url", "window_bounds_lonlat", "etag", "last_modified", "sha256", "date", "licence"):
        assert entry.get(key), key
    assert entry["sha256"] == fetch.sha256(GEDTM)
    _, e0, n0 = to_local_transformer(25.5890, 45.6420)
    dem = next(fetch.SOURCES.glob("Copernicus_DSM_COG_10_N45_00_E025_00_DEM.tif"))
    out = {}
    for source in ("gedtm30", "glo30"):
        z = load_terrain(source, GEDTM, dem, e0, n0, 420.0, 10.0)
        out[source] = float(Terrain(420.0, 10.0, z, 0.0).height(0.0, 0.0))
        assert 584 <= out[source] <= 590, out                  # T2
    print("origin elevation:", out)


def test_floor_levels_follow_the_rule():
    """Terrain.md section 11: z_floor = max(min(median, z_low + 2), min(z_high - 3, z_low + 5)). All values are scene Y."""
    n, half = 20, 100.0
    ax = -half + 10.0 * np.arange(n + 1)
    ramp = lambda k: Terrain(half, 10.0, np.tile(k * ax, (n + 1, 1)), 0.0)
    low, floor, high = ramp(0.1).floor_levels(box(0, 0, 10, 10))
    assert (low, high) == (pytest.approx(0.0, abs=1e-9), pytest.approx(1.0, abs=1e-9))
    assert 0.0 < floor <= 0.6                                  # the median, below the 2 m cap, nothing buried over 3 m
    low, floor, high = ramp(0.6).floor_levels(box(0, 0, 10, 10))
    assert high - low == pytest.approx(6.0) and floor == pytest.approx(high - 3.0)       # the uphill side sinks at most 3 m
    low, floor, high = ramp(1.0).floor_levels(box(0, 0, 10, 10))
    assert high - low == pytest.approx(10.0) and floor == pytest.approx(low + 5.0)       # the plinth cap of 5 m
    low, floor, high = ramp(2.0).floor_levels(box(0, 0, 10, 10))
    assert floor == pytest.approx(low + 5.0) and high - floor == pytest.approx(15.0)     # beyond the cap the burial stays


def test_a_t7_failure_is_a_warning_with_the_count(caplog):
    """M3: the build log says it when fewer than 98 % of the detailed buildings are within 3 m of burial."""
    import logging
    from pipeline.build import LAST_T7, t7_report
    from pipeline.scene import Building
    bs = [Building(fid=k, osm=f"way/{k}", poly=box(0, 0, 1, 1)) for k in range(1, 11)]
    bases = {b.fid: (0.0, 4.0 if b.fid <= 2 else 1.0, 0.0) for b in bs}
    with caplog.at_level(logging.WARNING, logger="pipeline"):
        t7_report(bs, bases)
    assert LAST_T7["over_3m"] == 2 and LAST_T7["share"] == pytest.approx(0.8)
    assert any("T7 FAILED" in r.message and "2 over 3 m" in r.message for r in caplog.records)
    caplog.clear()
    with caplog.at_level(logging.WARNING, logger="pipeline"):
        t7_report(bs, {b.fid: (0.0, 1.0, 0.0) for b in bs})
    assert not caplog.records
    caplog.clear()
    with caplog.at_level(logging.INFO, logger="pipeline"):      # an area scene: information, no warning
        t7_report(bs, bases, area=True)
    assert not any(r.levelno >= logging.WARNING for r in caplog.records) and any("information" in r.message for r in caplog.records)


# ---- area scene: T1 on open ground, terrain.cell_m (brief T02, docs/specs/trails.md section 3) -------------------------

def _area_rasters(tmp_path, canopy=22.0):
    """A 60 x 60 cell hillside. GLO-30 lies `canopy` m higher in the wooded west 60 %, 1 m higher elsewhere."""
    from pipeline.features import to_local_transformer
    from pyproj import Transformer
    _, e0, n0 = to_local_transformer(25.589, 45.642)
    base = 600 + np.add.outer(np.arange(60) * 0.5, np.arange(60) * 0.2)
    glo = base + 1.0
    glo[:, :36] += canopy - 1.0            # the west 60 % carries the canopy
    write_raster(tmp_path / "gedtm.tif", base)
    write_raster(tmp_path / "glo.tif", glo)
    # the west part of the raster as a polygon in local metres: columns 0..35 of the window that starts at lon 25.58
    x_split = Transformer.from_crs(4326, 3844, always_xy=True).transform(25.58 + 36 / 3600, 45.642)[0] - e0
    wood = box(-1e5, -1e5, x_split, 1e5)
    return e0, n0, wood


def test_t1_on_open_ground_ignores_the_canopy_under_the_wooded_polygons(tmp_path):
    e0, n0, wood = _area_rasters(tmp_path)
    with pytest.raises(RuntimeError, match="T1"):            # the town rule: all cells, the median shift passes 10 m
        load_terrain("gedtm30", tmp_path / "gedtm.tif", tmp_path / "glo.tif", e0, n0, 400.0, 10.0)
    z = load_terrain("gedtm30", tmp_path / "gedtm.tif", tmp_path / "glo.tif", e0, n0, 400.0, 10.0, open_ground=wood)
    assert z.shape == (81, 81)
    # open ground only: the difference is the 1 m of the open east
    from pipeline.terrain import t1_open_ground
    import rasterio
    with rasterio.open(tmp_path / "gedtm.tif") as a, rasterio.open(tmp_path / "glo.tif") as b:
        diff, used, limit, *_ = t1_open_ground(a.read(1).astype(float), a.transform, b.read(1).astype(float), b.transform, e0, n0, 400.0, "EPSG:3844", wood)
    assert diff == pytest.approx(-1.0, abs=0.01) and used >= 200 and limit == 10.0


def test_t1_on_open_ground_still_stops_a_wrong_source_and_falls_back_to_all_cells_when_there_is_no_open_ground(tmp_path, caplog):
    e0, n0, wood = _area_rasters(tmp_path)
    write_raster(tmp_path / "glo_bad.tif", 600 + np.add.outer(np.arange(60) * 0.5, np.arange(60) * 0.2) + 30)
    with pytest.raises(RuntimeError, match="T1"):
        load_terrain("gedtm30", tmp_path / "gedtm.tif", tmp_path / "glo_bad.tif", e0, n0, 400.0, 10.0, open_ground=wood)
    # all the square is wooded: fewer than 200 open cells, all cells are compared with the limit of 25 m (the shift stays inside 25 m: the fallback only needs to run)
    everything = box(-1e6, -1e6, 1e6, 1e6)
    with caplog.at_level("WARNING", logger="pipeline"):
        load_terrain("gedtm30", tmp_path / "gedtm.tif", tmp_path / "glo.tif", e0, n0, 400.0, 10.0, open_ground=everything)
    assert any("open-ground cells" in r.message for r in caplog.records)


def test_the_grid_step_is_free_and_the_nodes_follow_it(tmp_path):
    e0, n0, wood = _area_rasters(tmp_path)
    z10 = load_terrain("gedtm30", tmp_path / "gedtm.tif", tmp_path / "glo.tif", e0, n0, 400.0, 10.0, open_ground=wood)
    z20 = load_terrain("gedtm30", tmp_path / "gedtm.tif", tmp_path / "glo.tif", e0, n0, 400.0, 20.0, open_ground=wood)
    assert z10.shape == (81, 81) and z20.shape == (41, 41)
    assert np.allclose(z20, z10[::2, ::2], atol=0.01)                 # the same surface at every second node of the finer grid (a plane)
    t = Terrain(400.0, 20.0, z20, float(z20[20, 20]))
    assert t.n == 40 and np.allclose(t.axis / 20.0, np.round(t.axis / 20.0))
