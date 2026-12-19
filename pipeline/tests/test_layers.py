"""Brief 81, contract v2.23: layers.json (file choice and joins)."""
from shapely import Point, box

from pipeline.layers import join_all, layers_text, licence_url, pick
from pipeline.scene import Building

BOX = (25.0, 45.0, 25.1, 45.1)


def _c(extent, bbox):
    return {"extent": extent, "bbox": bbox}


def test_pick_order_and_coverage():
    ro, sample = _c("ro", [20, 43, 30, 48]), _c("sample", [25.0, 45.0, 25.05, 45.1])
    assert pick([ro, sample], "town", BOX)[0] == [ro]                       # `ro` before a sample box
    town = _c("town", [24.99, 44.99, 25.11, 45.11])
    assert pick([ro, town], "town", BOX)[0] == [town]                       # the town id first
    bv, ab = _c("bv", [25.0, 45.0, 25.1, 45.05]), _c("ab", [25.0, 45.05, 25.1, 45.1])
    files, cov = pick([bv, ab, _c("cj", [10, 10, 11, 11])], "town", BOX)    # counties that touch the box, together
    assert files == [bv, ab] and cov > 0.999
    files, cov = pick([sample], "town", BOX)                                 # no full cover: the largest part
    assert files == [sample] and 0.49 < cov < 0.51
    assert pick([], "town", BOX) == ([], 0.0)


def _b(fid, poly, osm, tags=None, parent=None):
    return Building(fid=fid, osm=osm, poly=poly, tags=tags or {}, parent=parent, height_m=10.0)


def _f(**kw):
    return {"coord_quality": "approx", "p": Point(50, 50), **kw}


def test_join_rules():
    bs = [_b(1, box(0, 0, 10, 10), "way/1"), _b(2, box(20, 0, 30, 10), "way/2", {"ref:ro:lmi": "BV-1"}),
          _b(3, box(40, 0, 70, 10), "way/3", {"ref:RO:LMI": "BV-1"}),            # same code, larger footprint: wins
          _b(4, box(0, 20, 5, 25), "way/4", parent="way/9"), _b(5, box(5, 20, 12, 25), "way/5", parent="way/9")]
    a = _f(osm="way/1")
    b = _f(lmi="BV-1")
    c = _f(osm="way/9")                                                      # the group: its largest piece
    d = _f(osm="node/7", lmi="X", coord_quality="exact", p=Point(5, 5))        # inside, exact
    e = _f(osm="node/7", lmi="X", p=Point(5, 5))                              # inside, approx: never joined by position
    f = _f(osm="node/8", coord_quality="geocoded", p=Point(25, 5))
    n = join_all([a, b, c, d, e, f], bs, {})
    assert [(x.get("fid"), x.get("join")) for x in (a, b, c, d, e, f)] == [(1, "osm"), (3, "lmi"), (5, "osm"), (1, "inside"), (None, None), (None, None)]
    assert n == {"osm": 2, "lmi": 1, "inside": 1, "free": 2}


def test_text_keeps_field_order():
    t = layers_text({"layers": [{"fields": {"b": "1", "a": "2"}}]})
    assert t.index('"b"') < t.index('"a"')


def test_inside_skips_a_building_with_another_lmi_code():
    church = _b(1, box(0, 0, 10, 10), "way/1", {"ref:RO:LMI": "BV-II-m-A-1"})
    plain = _b(2, box(30, 0, 40, 10), "way/2")
    a = _f(osm="node/7", lmi="BV-II-m-A-2", coord_quality="exact", p=Point(5, 5))       # another code: free pin
    b = _f(osm="node/7", lmi="BV-II-m-A-1", coord_quality="exact", p=Point(5, 5))       # same code: joins
    c = _f(osm="node/8", coord_quality="exact", p=Point(35, 5))                           # no code on the building: joins
    join_all([a, b, c], [church, plain], {})
    assert [x.get("fid") for x in (a, b, c)] == [None, 1, 2]
    assert b["rp"] == (5.0, 5.0)


def test_licence_url():
    assert licence_url("ODbL 1.0") == "https://opendatacommons.org/licenses/odbl/1-0/"
    assert licence_url("CC BY-SA 4.0").endswith("by-sa/4.0/")
    assert licence_url("CC BY 4.0; ODbL 1.0").endswith("by/4.0/")
    assert licence_url("none stated") is None


def test_inside_skips_a_named_building_with_another_name():
    church = _b(1, box(0, 0, 10, 10), "way/1")
    church.name = "Biserica Neagră"
    palace = _b(2, box(30, 0, 40, 10), "way/2")
    palace.name = "Palatul Brukenthal"
    a = _f(osm="node/7", lmi="BV-II-m-A-1142", title="Casa Parohiala Evanghelica. Colecția Muzeală de Argintarie",
           coord_quality="exact", p=Point(5, 5))                                          # Brașov: the parish-house node in the Black Church
    b = _f(osm="node/8", title="Palatul Brukenthal", coord_quality="exact", p=Point(35, 5))  # a distinctive word in common: joins
    join_all([a, b], [church, palace], {})
    assert [x.get("fid") for x in (a, b)] == [None, 2]
