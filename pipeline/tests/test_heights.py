from shapely import box

from pipeline.features import parse_levels, parse_number
from pipeline.heights import assign_heights, eubucco_only, match_eubucco, transfer_heights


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


def row(id_, geom, h, interval=None):
    return {"id": id_, "geom": geom, "height": h, "source": "estimated", "interval": interval}


def test_transfer_building_split_in_two_eubucco_polygons():
    """One OSM outline, two EUBUCCO halves of 10 and 20 m (areas 60 and 40): the weighted mean is 14 m."""
    outline = box(0, 0, 10, 10)
    rows = [row("A", box(0, 0, 6, 10), 10.0), row("B", box(6, 0, 10, 10), 20.0)]
    assert match_eubucco([outline], rows) == {}                        # no one-to-one match: IoU 0.6 and 0.4
    t = transfer_heights([outline], rows)[0]
    assert abs(t["height"] - 14.0) < 1e-9 and t["ids"] == ["A", "B"]
    assert t["covered"] == 1.0 and t["spread_m"] == [10.0, 20.0]


def test_transfer_takes_nothing_across_a_courtyard_or_from_a_neighbour():
    """The outline is a ring around a courtyard. A tall EUBUCCO polygon fills the courtyard and one stands next door."""
    ring = box(0, 0, 20, 20).difference(box(6, 6, 14, 14))
    rows = [row("court", box(6, 6, 14, 14), 40.0), row("next", box(20, 0, 40, 20), 30.0)]
    assert transfer_heights([ring], rows) == {}                        # nothing overlaps the ring
    rows.append(row("own", box(0, 0, 20, 20), 9.0))                   # a polygon over the whole block
    t = transfer_heights([ring], rows)[0]
    assert t["ids"] == ["own"] and t["height"] == 9.0                 # courtyard and neighbour do not count


def test_transfer_needs_half_of_the_outline_covered():
    outline = box(0, 0, 10, 10)
    assert transfer_heights([outline], [row("A", box(0, 0, 4, 10), 12.0)]) == {}          # 40 %
    t = transfer_heights([outline], [row("A", box(0, 0, 5, 10), 12.0)])[0]                # 50 %
    assert t["height"] == 12.0 and abs(t["covered"] - 0.5) < 1e-9
    # overlapping rows count once in the covered share
    assert transfer_heights([outline], [row("A", box(0, 0, 4, 10), 12.0), row("B", box(0, 0, 4, 10), 14.0)]) == {}
    # a row without a height gives nothing
    assert transfer_heights([outline], [row("A", outline, None)]) == {}


def test_transfer_ignores_a_merged_block_polygon():
    """A EUBUCCO polygon over a whole block (here 10 times the outline) gives its height to no single building."""
    outline = box(0, 0, 10, 10)
    block = row("block", box(0, 0, 100, 10), 30.0)                      # outline area 100, block area 1000
    assert transfer_heights([outline], [block]) == {}
    assert transfer_heights([outline], [block], max_row_ratio=20)[0]["height"] == 30.0
    near = row("near", box(0, 0, 14, 14), 12.0)                         # 1.96 times: still a match of sizes
    assert transfer_heights([outline], [near])[0]["height"] == 12.0


def test_chain_puts_area_transfer_between_match_and_default():
    transfers = {0: {"height": 11.0, "ids": ["A"], "covered": 0.8, "spread_m": [10.0, 12.0], "interval": None},
                 1: {"height": 11.0, "ids": ["A"], "covered": 0.8, "spread_m": [10.0, 12.0], "interval": None},
                 2: {"height": 11.0, "ids": ["A"], "covered": 0.8, "spread_m": [10.0, 12.0], "interval": None}}
    match = {"height": 14.0, "id": "X", "iou": 0.9, "interval": None, "source": "estimated"}
    items = [item("way/1", {}), item("way/2", {}), item("way/3", {"height": "20"}), item("way/4", {})]
    assign_heights(items, {1: match}, {}, transfers=transfers)
    assert [i["height_method"] for i in items] == ["eubucco_area", "eubucco_estimate", "osm_height", "default"]
    src = items[0]["height_source"]
    assert items[0]["height_m"] == 11.0 and src["ids"] == ["A"] and src["covered"] == 0.8 and src["spread_m"] == [10.0, 12.0]
    plain = [item("way/1", {})]
    assign_heights(plain, {}, {}, transfers=None)                      # the rule is off: the default stays
    assert plain[0]["height_method"] == "default"


def test_eubucco_only_rows():
    osm = [box(0, 0, 10, 10)]
    rows = [row("same", box(0, 0, 10, 10), 9.0),                       # an OSM building is there
            row("edge", box(9.5, 0, 19.5, 10), 9.0),                   # 5 % overlap: new
            row("new", box(50, 0, 60, 10), 12.0),
            row("nohgt", box(70, 0, 80, 10), None),
            row("tiny", box(90, 0, 93, 3), 5.0)]                       # 9 m2: noise
    assert [rows[j]["id"] for j in eubucco_only(osm, rows)] == ["edge", "new"]


def test_roof_only_override_leaves_the_height_chain_alone():
    match = {"height": 14.0, "id": "RO12_1", "iou": 0.9, "interval": [10.0, 18.0], "source": "estimated"}
    it = item("way/1", {})
    assign_heights([it], {0: match}, {"way/1": {"roof_shape": "cone", "roof_colour": "#CD8864"}})
    assert (it["height_method"], it["height_m"]) == ("eubucco_estimate", 14.0)
    assert it["roof_ov"] == {"roof_shape": "cone", "roof_colour": "#cd8864"}
    plain = item("way/2", {})
    assign_heights([plain], {0: match}, {})
    assert "roof_ov" not in plain
