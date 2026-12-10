from shapely import box

from pipeline.features import parse_levels, parse_number
from pipeline.heights import assign_heights, match_eubucco


def item(osm, tags, poly=None):
    return {"osm": osm, "tags": tags, "poly": poly or box(0, 0, 10, 8)}


def test_parse_units():
    assert parse_number("12") == 12
    assert parse_number("12,5 m") == 12.5
    assert abs(parse_number("40 ft") - 12.192) < 1e-6
    assert abs(parse_number("40'") - 12.192) < 1e-6
    assert parse_number("tall") is None
    assert parse_number("12 stories") is None
    assert parse_levels("3;4") == 4


def test_chain_priority_and_provenance():
    match = {"height": 14.0, "id": "RO12_1", "iou": 0.9, "interval": [10.0, 18.0], "source": "estimated"}
    items = [
        item("way/1", {"height": "20", "building:levels": "3"}),   # override beats everything
        item("way/2", {"height": "20 m", "building:levels": "3"}),  # osm_height beats levels
        item("way/3", {"building:levels": "4", "roof:shape": "flat"}),
        item("way/4", {"building:levels": "4"}),                    # pitched: eave 12 + roof allowance
        item("way/5", {}),                                          # matched
        item("way/6", {}),                                          # default
    ]
    matches = {0: match, 1: match, 2: match, 3: match, 4: match}
    assign_heights(items, matches, {"way/1": {"height_m": 33.0, "note": "reviewed"}})
    got = [(i["height_method"], i["height_m"]) for i in items]
    assert got[0] == ("override", 33.0)
    assert got[1] == ("osm_height", 20.0)
    assert got[2] == ("osm_levels", 12.0)
    assert got[3][0] == "osm_levels" and got[3][1] == 15.0 and items[3]["eave_hint"] == 12.0
    assert got[4] == ("eubucco_estimate", 14.0)
    assert items[4]["height_source"]["iou"] == 0.9 and items[4]["height_source"]["id"] == "RO12_1"
    # five known heights of type "yes" exist, so the type median (15 m) replaces the 8 m default
    assert got[5] == ("default", 15.0) and items[5]["height_source"]["dataset"] == "local type median"


def test_default_is_8_m_without_enough_samples():
    items = [item("way/1", {"height": "20"}), item("way/2", {})]
    assign_heights(items, {}, {})
    assert (items[1]["height_method"], items[1]["height_m"]) == ("default", 8.0)


def test_default_uses_local_type_median_when_enough_samples():
    items = [item(f"way/{i}", {"height": str(10 + i)}) for i in range(5)] + [item("way/99", {})]
    assign_heights(items, {}, {})
    assert items[-1]["height_method"] == "default"
    assert items[-1]["height_m"] == 12.0 and items[-1]["height_source"]["dataset"] == "local type median"


def test_match_is_unique_in_both_directions():
    rows = [{"geom": box(0, 0, 10, 10), "height": 9.0}, {"geom": box(100, 0, 110, 10), "height": 9.0},
            {"geom": box(200, 0, 210, 10), "height": 9.0}]
    polys = [box(0, 0, 10, 10),            # clean 1:1
             box(100, 0, 105, 10),         # IoU 0.5: no match
             box(200, 0, 210, 10), box(200, 0, 210, 10.2)]   # two OSM polygons hit one row: no match
    m = match_eubucco(polys, rows)
    assert list(m) == [0] and m[0]["iou"] == 1.0


def test_a_row_without_height_still_breaks_uniqueness():
    """F11: an outline that overlaps two EUBUCCO rows, one of them without a height, is not a unique match."""
    rows = [{"geom": box(0, 0, 10, 10), "height": 9.0}, {"geom": box(0, 0.2, 10, 10.2), "height": None},
            {"geom": box(100, 0, 110, 10), "height": None}]
    polys = [box(0, 0, 10, 10), box(100, 0, 110, 10)]
    assert match_eubucco(polys, rows) == {}          # both outlines: no height to give
    assert match_eubucco.stats == {"matched": 0, "matched_by_old_rule": 1, "lost_to_height_less_rows": 1}


def test_context_buildings_get_no_roof_allowance():
    """F5: a context volume is drawn flat, so levels x 3 m is its height; a detailed house keeps the allowance."""
    inside, outside = item("way/1", {"building:levels": "2"}), item("way/2", {"building:levels": "2"}, box(300, 0, 310, 8))
    assign_heights([inside, outside], {}, {}, half_det=250.0)
    assert inside["height_m"] == 9.0 and inside["eave_hint"] == 6.0
    assert outside["height_m"] == 6.0 and outside["eave_hint"] is None
