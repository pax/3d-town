"""Brief 42: the porting keys of town.yaml (`crs`, `osm.url`, `heights.source`, `sea.level_m`) and the GLO-30 mosaic."""
import json

import numpy as np
import pytest
import rasterio
from rasterio.transform import from_origin
import yaml

from pipeline import fetch
from pipeline.features import to_local_transformer
from pipeline.terrain import load_terrain, read_window

LUX = (6.1296, 49.6116)          # Luxembourg city, old town
UTM32 = "EPSG:32632"


def write_raster(path, values, lon0, lat0, step=1 / 3600):
    with rasterio.open(path, "w", driver="GTiff", height=values.shape[0], width=values.shape[1], count=1, dtype="float32",
                       crs="EPSG:4326", transform=from_origin(lon0, lat0, step, step)) as dst:
        dst.write(values.astype("float32"), 1)


def test_the_default_grid_is_stereo_70_and_a_crs_changes_it():
    from pyproj import Transformer
    _, e_ro, n_ro = to_local_transformer(25.589, 45.642)
    assert (e_ro, n_ro) == Transformer.from_crs(4326, 3844, always_xy=True).transform(25.589, 45.642)
    fwd, e, n = to_local_transformer(*LUX, UTM32)
    assert 290_000 < e < 296_000 and 5_495_000 < n < 5_505_000          # UTM 32 N around Luxembourg (central meridian 9 E)
    x, y = fwd.transform(LUX[0] + 0.001, LUX[1])
    assert 70 < x - e < 75 and abs(y - n) < 5                           # 0.001 deg of longitude is 72 m at 49.6 N


def test_dem_urls_name_each_tile_that_the_window_touches():
    inside = fetch.dem_urls((25.2, 45.2, 25.8, 45.8))
    assert inside == [fetch.dem_url(25.5, 45.5)] and "N45_00_E025" in inside[0]
    four = fetch.dem_urls((5.9, 48.9, 6.1, 49.1))
    assert len(four) == 4 and sum("N48" in u for u in four) == 2 and sum("E005" in u for u in four) == 2
    assert fetch.dem_urls((-0.1, 50.9, 0.1, 51.1))[0].count("W001") == 2       # the tile west of Greenwich (lon -1 to 0)


def test_two_tiles_make_one_mosaic_without_a_seam(tmp_path):
    cols = 40
    west = np.add.outer(np.zeros(40), np.arange(cols) * 1.0)               # 0 .. 39 going east
    east = np.add.outer(np.zeros(40), np.arange(cols, 2 * cols) * 1.0)     # 40 .. 79
    write_raster(tmp_path / "w.tif", west, 5.0 - 40 / 3600, 49.1)
    write_raster(tmp_path / "e.tif", east, 5.0, 49.1)
    bounds = (5.0 - 10 / 3600, 49.1 - 20 / 3600, 5.0 + 10 / 3600, 49.1 - 5 / 3600)
    arr, _ = read_window([tmp_path / "w.tif", tmp_path / "e.tif"], bounds)
    assert arr.shape[1] == 20 and np.allclose(np.diff(arr[0]), 1.0), arr[0]         # values 30..49: no jump on the border
    one, _ = read_window([tmp_path / "w.tif"], (5.0 - 30 / 3600, 49.1 - 20 / 3600, 5.0 - 10 / 3600, 49.1 - 5 / 3600))
    same, _ = read_window(tmp_path / "w.tif", (5.0 - 30 / 3600, 49.1 - 20 / 3600, 5.0 - 10 / 3600, 49.1 - 5 / 3600))
    assert np.array_equal(one, same)                                        # a list of one tile reads as the file does


def test_the_loader_works_in_a_utm_grid_without_a_gedtm_window(tmp_path):
    _, e0, n0 = to_local_transformer(*LUX, UTM32)
    base = 300 + np.add.outer(np.arange(400) * 0.02, np.arange(400) * 0.01)
    write_raster(tmp_path / "glo.tif", base, LUX[0] - 0.05, LUX[1] + 0.05)
    z = load_terrain("glo30", None, [tmp_path / "glo.tif"], e0, n0, 100.0, 10.0, UTM32)
    assert z.shape == (21, 21) and 300 < z.min() and z.max() < 320
    assert z[0].mean() > z[-1].mean(), "row 0 is the south edge, and the raster grows to the south"
    with pytest.raises(ValueError):
        load_terrain("gedtm30", None, [tmp_path / "glo.tif"], e0, n0, 100.0, 10.0, UTM32)


def test_sea_level_key_moves_the_surface():
    from pipeline import sea
    assert sea.sea_y(2.0) == sea.SEA_LEVEL_M - 2.0
    assert sea.sea_y(2.0, 0.5) == pytest.approx(-1.5)


OSM = """<?xml version='1.0' encoding='UTF-8'?>
<osm version="0.6">
{nodes}
{ways}
</osm>
"""


def lux_crop(path):
    """Four building ways around the centre, in lon/lat. 0.0001 deg of latitude is 11.1 m, of longitude 7.2 m."""
    nodes, ways, nid = [], [], 1
    for k, (dx, dy, tags) in enumerate([(-0.0008, 0.0, {"building": "yes", "building:levels": "3"}),
                                        (0.0, 0.0, {"building": "yes", "height": "12"}),
                                        (0.0008, 0.0, {"building": "yes"}),
                                        (0.0, 0.0005, {"building": "yes", "name": "Hall"})]):
        refs = []
        for cx, cy in [(0, 0), (0.0004, 0), (0.0004, 0.0003), (0, 0.0003), (0, 0)]:
            if cx == 0 and cy == 0 and refs:
                refs.append(refs[0])
                continue
            nodes.append(f'<node id="{nid}" lat="{LUX[1] + dy + cy}" lon="{LUX[0] + dx + cx}"/>')
            refs.append(nid)
            nid += 1
        nds = "".join(f'<nd ref="{r}"/>' for r in refs)
        tg = "".join(f'<tag k="{a}" v="{b}"/>' for a, b in tags.items())
        ways.append(f'<way id="{100 + k}">{nds}{tg}</way>')
    path.write_text(OSM.format(nodes="\n".join(nodes), ways="\n".join(ways)))


@pytest.fixture
def luxembourg(tmp_path, monkeypatch):
    """A town outside Romania on synthetic sources: UTM grid, own OSM url, no EUBUCCO, one fake GLO-30 tile."""
    from pipeline import build
    crop = tmp_path / "crop.osm"
    lux_crop(crop)
    dem = tmp_path / "Copernicus_DSM_COG_10_N49_00_E006_00_DEM.tif"
    write_raster(dem, 300 + np.add.outer(np.arange(3600) * 0.001, np.arange(3600) * 0.001), 6.0, 50.0)
    asked = []
    pin = {"url": "https://example.org/x", "date": "2026-01-01", "sha256": "ab" * 32, "bytes": 1, "licence": "x"}

    def ensure(url, licence):
        asked.append(url)
        return tmp_path / url.rsplit("/", 1)[1], dict(pin, url=url)
    monkeypatch.setattr(fetch, "ensure", ensure)
    monkeypatch.setattr(fetch, "ensure_dem_tiles", lambda bounds: ([dem], [dict(pin, url="https://example.org/dem.tif")]))
    monkeypatch.setattr(fetch, "crop_osm", lambda pbf, bbox, out: crop)
    cfg = {"id": "lux-test", "name": "Luxembourg test", "centre": {"lon": LUX[0], "lat": LUX[1]}, "size_m": 100, "buffer_m": 40,
           "seed": 1, "home_camera": {"bearing": 30, "tilt": 50, "zoom": 1.0}, "terrain": {"source": "glo30"},
           "crs": UTM32, "osm": {"url": "https://download.geofabrik.de/europe/luxembourg-latest.osm.pbf"},
           "heights": {"source": "none"}}
    town = tmp_path / "town" / "town.yaml"
    town.parent.mkdir()
    town.write_text(yaml.safe_dump(cfg))
    return build, town, cfg, asked


def test_a_town_outside_romania_builds_with_its_own_grid_extract_and_no_eubucco(luxembourg, tmp_path):
    build, town, cfg, asked = luxembourg
    manifest = build.build_town(town, tmp_path / "out")
    assert manifest["origin"]["crs"] == UTM32 and 290_000 < manifest["origin"]["east"] < 296_000
    assert asked == ["https://download.geofabrik.de/europe/luxembourg-latest.osm.pbf"]        # no EUBUCCO file asked
    names = [s["name"] for s in manifest["sources"]]
    assert "EUBUCCO" not in names and names[0] == "OpenStreetMap" and "Copernicus DEM GLO-30" in names
    osm = manifest["sources"][0]
    assert "luxembourg-latest" in osm["release"] and osm["download"].endswith("luxembourg-latest.osm.pbf")
    assert UTM32 in manifest["sources"][-1]["changes"]
    methods = manifest["stats"]["by_height_method"]
    assert manifest["stats"]["buildings"] == 4 and not any(k.startswith("eubucco") for k in methods)
    assert methods.get("osm_levels") == 1 and methods.get("osm_height") == 1 and methods.get("default") == 2, methods


def test_heights_source_values_and_conflicts_are_checked(luxembourg, tmp_path):
    build, town, cfg, asked = luxembourg
    for patch, match in [({"heights": {"source": "osm"}}, "heights.source"),
                         ({"heights": {"source": "eubucco"}}, "eubucco_region"),
                         ({"eubucco_fill": True}, "eubucco_fill"),
                         ({"aerial": {"roof_colour": True}}, "EPSG:3844")]:
        town.write_text(yaml.safe_dump({**cfg, **patch}))
        with pytest.raises(ValueError, match=match):
            build.build_town(town, tmp_path / "bad")
    assert asked == []


def test_without_keys_the_build_asks_for_romania_and_eubucco(tmp_path, monkeypatch):
    """Defaults: the Romania extract, the EUBUCCO region file, EPSG:3844. Stops at the first fetch."""
    from pipeline import build
    asked = []

    class Stop(Exception):
        pass

    def ensure(url, licence):
        asked.append(url)
        if len(asked) == 2:
            raise Stop
        return tmp_path / "x", {"sha256": "0" * 64, "date": "2026-01-01"}
    monkeypatch.setattr(fetch, "ensure", ensure)
    town = tmp_path / "town.yaml"
    town.write_text(yaml.safe_dump({"id": "t", "name": "T", "centre": {"lon": 25.6, "lat": 45.6}, "size_m": 100, "buffer_m": 0,
                                    "eubucco_region": "RO12", "home_camera": {}}))
    with pytest.raises(Stop):
        build.build_town(town, tmp_path / "o")
    assert asked == [fetch.OSM_URL, fetch.EUBUCCO_URL.format(r="RO12")]


def test_frame_note_names_the_grid():
    from pipeline.build import frame_note
    origin = {"lon": 1, "lat": 2, "east": 3, "north": 4, "elevation": 5}
    assert "Stereo 70 (EPSG:3844)" in frame_note(origin)
    assert "EPSG:32632 east" in frame_note({**origin, "crs": UTM32}) and "Stereo" not in frame_note({**origin, "crs": UTM32})
