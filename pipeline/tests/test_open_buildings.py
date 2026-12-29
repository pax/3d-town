"""Heights from the Open Buildings raster (brief 135)."""
import numpy as np
import rasterio
from affine import Affine
from shapely.geometry import box

from pipeline import open_buildings
from pipeline.heights import assign_heights


def test_outline_takes_the_75th_percentile_and_a_tiny_one_nothing(tmp_path):
    h = np.full((40, 40), -99, "float32")
    h[10:20, 10:20] = 4.0
    h[10:20, 16:20] = 8.0      # 40 % of the house is higher
    path = tmp_path / "w.tif"
    with rasterio.open(path, "w", driver="GTiff", height=40, width=40, count=1, dtype="float32", crs="EPSG:32749", nodata=-99,
                       transform=Affine(1, 0, 1000, 0, -1, 2040)) as dst:
        dst.write(h, 1)
    house, yard, dot = box(-10, 0, 0, 10), box(5, 5, 15, 15), box(-9, 1, -7, 3)      # origin (1020, 2020)
    got = open_buildings.heights(path, [house, yard, dot], 1020, 2020)
    assert got == {0: 8.0}


def test_chain_puts_tags_before_the_raster():
    items = [{"osm": f"way/{i}", "tags": t, "poly": box(0, 0, 10, 10)} for i, t in enumerate(({"building": "yes"}, {"building": "yes", "height": "12"}, {"building": "yes"}))]
    assign_heights(items, {}, {}, raster={0: 5.5, 1: 5.5})
    assert [(i["height_method"], i["height_m"]) for i in items] == [("open_buildings", 5.5), ("osm_height", 12.0), ("default", 8.0)]


def test_tag_check_rejects_a_tag_of_about_twice_the_measured_height():
    """Brief 159: only with `tag_check`, only from 12 m, only when the raster is far lower."""
    tags = [{"height": "18", "building:levels": "2"}, {"height": "40", "building:levels": "7"}, {"height": "10"}, {"height": "15"}, {"height": "20"}]
    raster = {0: 7.0, 1: 14.0, 2: 5.0, 3: 11.0}          # the last one has no raster value: its tag stays
    def run(check):
        items = [{"osm": f"way/{i}", "tags": {"building": "yes", **t}, "poly": box(0, 0, 10, 10)} for i, t in enumerate(tags)]
        assign_heights(items, {}, {}, raster=raster, tag_check=check)
        return items
    assert [i["height_m"] for i in run(None)] == [18, 40, 10, 15, 20]
    got = run(0.65)
    assert [(i["height_method"], i["height_m"]) for i in got] == [("open_buildings", 7.0), ("osm_levels", 21.0), ("osm_height", 10.0), ("osm_height", 15.0), ("osm_height", 20.0)]
    assert "height=18 is rejected" in got[0]["height_source"]["rule"]
