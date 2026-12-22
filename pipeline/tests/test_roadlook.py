"""Brief 107: the marking rule table, the dash cutter and the junction rule of the detailed road look."""
from shapely.geometry import LineString

from pipeline import roadlook as rl


def way(hw, **kw):
    return {"id": "way/1", "line": LineString([(0, 0), (100, 0)]), "hw": hw, "width": 6, "lanes": None, "oneway": None,
            "surface": None, "sidewalk": None, "sidewalk_both": None, "lane_markings": None, **kw}


def test_rule_table():
    assert rl.marking_kind(way("primary")) == "solid"
    assert rl.marking_kind(way("trunk")) == "double"
    assert rl.marking_kind(way("motorway")) == "double"
    assert rl.marking_kind(way("secondary")) == "dashed"
    assert rl.marking_kind(way("tertiary")) == "dashed"
    assert rl.marking_kind(way("residential")) is None            # no `lanes` tag: no line
    assert rl.marking_kind(way("residential", lanes=2)) == "dashed"
    assert rl.marking_kind(way("unclassified", lanes=2)) == "dashed"
    assert rl.marking_kind(way("residential", lanes=1)) is None
    assert rl.marking_kind(way("residential", lanes=4)) == "double"
    assert rl.marking_kind(way("secondary", lanes=4)) == "double"


def test_oneway_and_exclusions():
    assert rl.marking_kind(way("secondary", oneway="yes", lanes=2)) == "lanes"
    assert rl.marking_kind(way("secondary", oneway="yes")) is None
    assert rl.marking_kind(way("secondary", oneway="yes", lanes=1)) is None
    for hw in ("service", "living_street", "pedestrian", "primary_link"):
        assert rl.marking_kind(way(hw, lanes=2)) is None
    assert rl.marking_kind(way("primary", surface="sett")) is None
    assert rl.marking_kind(way("primary", surface="gravel")) is None
    assert rl.marking_kind(way("primary", surface="asphalt")) == "solid"
    assert rl.marking_kind(way("primary", lane_markings="no")) is None


def test_surface_class():
    assert rl.surface_class(way("residential", surface="cobblestone")) == "stone"
    assert rl.surface_class(way("residential", surface="compacted")) == "earth"
    assert rl.surface_class(way("track")) == "earth"
    assert rl.surface_class(way("residential")) == "asphalt"


def test_dashes():
    d = rl.dashes(0, 30)
    assert d == [(0, 3), (9, 12), (18, 21), (27, 30)]
    assert rl.dashes(0, 10) == [(0, 3)]            # the next dash would start at 9: 1 m, under the minimum
    assert rl.dashes(0, 11) == [(0, 3), (9, 11)]
    assert rl.dashes(0, 1) == []


def test_intervals_stop_before_junctions():
    assert rl.intervals(100, [0.0]) == [(8.0, 100)]
    assert rl.intervals(100, [0.0, 100.0]) == [(8.0, 92.0)]
    assert rl.intervals(100, [50.0]) == [(0.0, 42.0), (58.0, 100)]
    assert rl.intervals(10, [0.0, 10.0]) == []


def test_junction_cuts_and_continuation():
    a = way("residential", line=LineString([(0, 0), (50, 0)]))
    b = way("residential", line=LineString([(50, 0), (100, 0)]))       # the same street, cut in two: no junction
    assert rl.junction_cuts([a, b]) == [[], []]
    c = way("residential", line=LineString([(50, 0), (50, 40)]))      # a side street: a junction
    cuts = rl.junction_cuts([a, b, c])
    assert cuts[0] == [50.0] and cuts[1] == [0.0] and cuts[2] == [0.0]


def test_marks_inside_the_road_and_clear_of_a_junction():
    w = way("secondary")
    marks = rl.way_marks(w, [0.0, 100.0])
    assert marks and all(m.bounds[0] >= 8 - 1e-6 and m.bounds[2] <= 92 + 1e-6 for m in marks)
    assert all(abs(m.bounds[1]) <= rl.LINE_W_M and m.bounds[3] <= rl.LINE_W_M for m in marks)
    double = rl.way_marks(way("trunk"), [])
    assert len(double) == 2
