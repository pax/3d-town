"""Brief 81, contract v2.23: layers.json (file choice and joins)."""
from shapely import Point, box

from pipeline.layers import JOIN_MODE, join_all, layers_text, licence_url, pick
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
    # e: approx point in building 1 -> within (v2.30); f: geocoded point in building 2 -> within
    assert [(x.get("fid"), x.get("join")) for x in (a, b, c, d, e, f)] == [(1, "osm"), (3, "lmi"), (5, "osm"), (1, "inside"), (1, "within"), (2, "within")]
    assert n == {"osm": 2, "lmi": 1, "inside": 1, "within": 2, "free": 0}


def test_text_keeps_field_order():
    t = layers_text({"layers": [{"fields": {"b": "1", "a": "2"}}]})
    assert t.index('"b"') < t.index('"a"')


def test_inside_skips_a_building_with_another_lmi_code():
    church = _b(1, box(0, 0, 10, 10), "way/1", {"ref:RO:LMI": "BV-II-m-A-1"})
    plain = _b(2, box(30, 0, 40, 10), "way/2")
    a = _f(osm="node/7", lmi="BV-II-m-A-2", coord_quality="exact", p=Point(5, 5))       # another code: not `inside`; located in the outline: within
    b = _f(osm="node/7", lmi="BV-II-m-A-1", coord_quality="exact", p=Point(5, 5))       # same code: joins
    c = _f(osm="node/8", coord_quality="exact", p=Point(35, 5))                           # no code on the building: joins
    join_all([a, b, c], [church, plain], {})
    assert [x.get("join") for x in (a, b, c)] == ["within", "lmi", "inside"]      # a: another code, so not `inside`, but located in the outline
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
    assert [(x.get("fid"), x.get("join")) for x in (a, b)] == [(1, "within"), (2, "inside")]      # a is located in the church, not the church


def test_within_is_location_not_identity():
    church = _b(1, box(0, 0, 10, 10), "way/1")
    church.name = "Biserica Neagră"
    inner = _b(2, box(2, 2, 4, 4), "way/2")                                   # a smaller outline covers the point: it wins
    ctx = _b(3, box(30, 0, 40, 10), "way/3")
    ctx.kind = "context"
    a = _f(osm="node/7", lmi="BV-II-m-A-1142", title="Casa Parohiala Evanghelica", coord_quality="exact", p=Point(8, 8))   # name guard refuses inside
    b = _f(p=Point(3, 3))
    c = _f(p=Point(35, 5))                                                    # only a context volume covers it: free
    d = _f(p=Point(50, 50))
    n = join_all([a, b, c, d], [church, inner, ctx], {})
    assert [(x.get("fid"), x.get("join")) for x in (a, b, c, d)] == [(1, "within"), (2, "within"), (None, None), (None, None)]
    assert n["within"] == 2 and n["free"] == 2 and n["inside"] == 0
    assert church.name == "Biserica Neagră" and not church.tags              # the building keeps its identity


def test_within_needs_a_precise_point():
    b = _b(1, box(0, 0, 10, 10), "way/1")
    a, c, d, e = _f(p=Point(5, 5), precision_m=450), _f(p=Point(5, 5), precision_m=20), _f(p=Point(5, 5)), _f(p=Point(5, 5), precision_m=None)
    join_all([a, c, d, e], [b], {})
    assert [x.get("join") for x in (a, c, d, e)] == [None, "within", "within", "within"]


def test_within_takes_a_point_by_the_facade_to_the_nearest_building():
    a, b = _b(1, box(0, 0, 10, 10), "way/1"), _b(2, box(14, 0, 24, 10), "way/2")
    ctx = _b(3, box(-12, 0, -2, 10), "way/3")
    ctx.kind = "context"
    near_a, near_b, far, by_ctx, vague = _f(p=Point(11.5, 5)), _f(p=Point(12.5, 5)), _f(p=Point(5, 16)), _f(p=Point(-1.5, 5)), _f(p=Point(11, 5), precision_m=450)
    join_all([near_a, near_b, far, by_ctx, vague], [a, b, ctx], {})
    # 1.5 m from a; 1.5 m from b; 6 m away: free; 0.5 m from a context volume but 1.5 m from a: a; a vague point: free
    assert [(x.get("fid"), x.get("join")) for x in (near_a, near_b, far, by_ctx, vague)] == [(1, "within"), (2, "within"), (None, None), (1, "within"), (None, None)]


def test_within_tie_takes_the_lowest_fid():
    a, b = _b(9, box(0, 0, 10, 10), "way/9"), _b(4, box(0, 0, 10, 10), "way/4")
    f = _f(p=Point(5, 5))
    join_all([f], [a, b], {})
    assert (f["fid"], f["join"]) == (4, "within")


# ---- brief 84, contract v2.27: polygon layers ----
import numpy as np
import pytest
from shapely import box as _box

from pipeline.layers import polygon_layer, polygon_record


class _Flat:
    half = 100.0
    cell = 10.0

    def height(self, x, y):
        return np.full(np.shape(x), 10.0) + 0.1 * np.asarray(x)


class _Id:
    def transform(self, x, y):
        return np.asarray(x), np.asarray(y)


def _g(fid, ring):
    return {"id": fid, "properties": {"title": fid, "kind": "k", "fields": {"a": "b"}},
            "geometry": {"type": "Polygon", "coordinates": [ring]}}


def test_polygon_boundary_is_clipped_draped_and_labelled():
    g = _g("a", [(-50, -500), (50, -500), (50, 500), (-50, 500), (-50, -500)])        # a strip that crosses the box (half 100)
    r = polygon_record(g, _box(-50, -500, 50, 500), _Flat(), 100.0, 2.0)
    assert r[0] == "lines"
    rec = r[1]
    assert len(rec["lines"]) == 2                                # the two long sides; the box edge is not a boundary
    for ln in rec["lines"]:
        assert all(abs(p[0]) == 50 and abs(p[2]) <= 100 for p in ln)
        assert all(abs(b[2] - a[2]) <= 5.0001 for a, b in zip(ln, ln[1:]))               # sampled every 5 m or less
        assert all(abs(p[1] - (10 + 0.1 * p[0] + 1.5)) < 0.01 for p in ln)                # terrain + 1.5 m
    assert rec["label"][0] == 0.0 and rec["label"][2] == 0.0


def test_polygon_around_and_outside():
    big = _box(-1000, -1000, 1000, 1000)
    assert polygon_record(_g("o", [(0, 0)]), big, _Flat(), 100.0, 2.0)[0] == "around"
    assert polygon_record(_g("o", [(0, 0)]), _box(500, 500, 600, 600), _Flat(), 100.0, 2.0) is None


def test_polygon_label_needs_30_m_from_the_edge():
    g = _g("e", [(80, -10), (400, -10), (400, 10), (80, 10), (80, -10)])
    rec = polygon_record(g, _box(80, -10, 400, 10), _Flat(), 100.0, 2.0)[1]
    assert "label" not in rec                                    # the clipped part is a thin strip; its centre lies at x = 90
    assert rec["lines"]


def test_polygon_layer_collects_and_sorts():
    geoms = {"b": _g("b", [(-10, -10), (10, -10), (10, 10), (-10, 10), (-10, -10)]), "a": _g("a", [(-500, -500), (500, -500), (500, 500), (-500, 500), (-500, -500)])}
    recs, around, st = polygon_layer("x", geoms, _Flat(), 100.0, _Id(), 0.0, 0.0)
    assert [r["id"] for r in recs] == ["b"] and [a["id"] for a in around] == ["a"]
    assert st["around"] == 1 and st["vertices"] > 4 and st["simplify_m"] == 2.0


def test_the_sample_step_grows_to_half_the_cell_only_over_budget_and_on_a_coarse_mesh(monkeypatch):
    """Brief T10: the step is 5 m; over the budget at the fallback tolerance it becomes half the terrain cell (20 m mesh: 10 m; 10 m mesh: no change)."""
    from pipeline import layers
    geoms = {"a": _g("a", [(-90, -90), (90, -90), (90, 90), (-90, 90), (-90, -90)])}

    class Cell20(_Flat):
        cell = 20.0
    ok = polygon_layer("x", geoms, Cell20(), 100.0, _Id(), 0.0, 0.0)[2]
    assert ok["sample_m"] == 5.0 and ok["simplify_m"] == 2.0                  # under the budget: nothing changes
    monkeypatch.setattr(layers, "LINE_BUDGET_GZIP", 100)
    coarse = polygon_layer("x", geoms, Cell20(), 100.0, _Id(), 0.0, 0.0)[2]
    fine = polygon_layer("x", geoms, _Flat(), 100.0, _Id(), 0.0, 0.0)[2]
    assert (coarse["sample_m"], coarse["simplify_m"]) == (10.0, 5.0) and coarse["vertices"] < ok["vertices"] * 0.6
    assert fine["sample_m"] == 5.0 and fine["vertices"] == ok["vertices"]     # a 10 m mesh keeps 5 m


def test_changes_text_names_only_the_rules_that_apply():
    from pipeline.layers import point_changes, polygon_changes
    assert point_changes([{"coord_quality": "approx"}]) == "Puncte proiectate pe grila scenei"
    assert point_changes([{"coord_quality": "exact", "lmi": "BV-1"}]) == "Puncte proiectate pe grila scenei și legate de clădiri (cod LMI, poziția punctelor exacte)"
    assert point_changes([{"coord_quality": "approx", "osm": "way/1"}, {"coord_quality": "approx", "lmi": "X"}]).endswith("(referință OSM, cod LMI)")
    assert polygon_changes(2.0) == "Contururi decupate la oraș, simplificate la 2 m și așezate pe teren"
    assert polygon_changes(5.0).endswith("la 5 m și așezate pe teren")


def test_join_mode_table():
    assert JOIN_MODE == {"stops": "none", "permits": "place", "schools": "place"}
    assert JOIN_MODE.get("rail-stations", "identity") == "identity" and JOIN_MODE.get("unknown-layer", "identity") == "identity"


def test_mode_none_keeps_a_stop_free():
    bs = [_b(1, box(0, 0, 10, 10), "way/1")]
    a = _f(osm="way/1", coord_quality="exact", p=Point(5, 5))       # in the outline, with an osm match
    b = _f(coord_quality="exact", p=Point(11, 5))                    # 1 m from the facade: the 5 m rule must not apply
    n = join_all([a, b], bs, {}, "none")
    assert "fid" not in a and "fid" not in b and n["free"] == 2 and n["within"] == 0
    assert join_all([_f(coord_quality="exact", p=Point(11, 5))], bs, {})["within"] == 1      # identity: joined


def test_mode_place_writes_within_and_keeps_the_building():
    bs = [_b(1, box(0, 0, 10, 10), "way/1", {"name": "Casa X"}), _b(2, box(20, 0, 30, 10), "way/2", {"ref:RO:LMI": "BV-1"})]
    a = _f(osm="way/1", coord_quality="geocoded", precision_m=400, p=Point(500, 500))     # an osm match is kept with a large precision
    b = _f(lmi="BV-1", p=Point(500, 500))
    c = _f(osm="node/7", coord_quality="exact", p=Point(5, 5))                              # inside -> within
    d = _f(coord_quality="geocoded", precision_m=400, p=Point(25, 5))                        # by position: the precision limit applies
    e = _f(coord_quality="geocoded", precision_m=100, p=Point(500, 500))
    n = join_all([a, b, c, d, e], bs, {}, "place")
    assert [(x.get("fid"), x.get("join")) for x in (a, b, c, d, e)] == [(1, "within"), (2, "within"), (1, "within"), (None, None), (None, None)]
    assert n == {"osm": 0, "lmi": 0, "inside": 0, "within": 3, "free": 2}
    assert bs[0].tags == {"name": "Casa X"}


def test_pick_ignores_a_file_set_with_no_cover():
    assert pick([_c("alba-iulia", [23.0, 46.0, 23.1, 46.1])], "town", BOX) == ([], 0.0)
