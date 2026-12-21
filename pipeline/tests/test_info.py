"""Brief 80, contract v2.21: info.json."""
from shapely import box

from pipeline.info import build_info, info_text
from pipeline.scene import Building


def _b(fid, poly, osm, tags=None, parent=None):
    return Building(fid=fid, osm=osm, poly=poly, tags=tags or {}, parent=parent)


def test_address_tags_and_pois():
    big, small = box(0, 0, 20, 20), box(2, 2, 6, 6)
    bs = [_b(1, big, "way/1", {"addr:street": "Strada A", "addr:housenumber": "3", "wikipedia": "ro:X", "colour": "red", "building": "yes", "ref:RO:lmi": "BV-II-m-B-1"}),
          _b(2, small, "way/2", {"addr:place": "Sat", "addr:housenumber": "9"})]
    pts = {"node/5": ((3, 3), {"addr:street": "Strada B", "addr:housenumber": "1"}),      # inside both: the smaller footprint
           "node/4": ((10, 10), {"amenity": "cafe", "name": "Café", "addr:street": "Strada A", "addr:housenumber": "3", "website": "https://x.ro"}),
           "node/6": ((20.4, 10), {"entrance": "main"}),                                    # entrance without address: nothing
           "node/7": ((50, 50), {"amenity": "bank"})}                                       # outside every footprint
    info = build_info(bs, pts, {})["info"]
    assert info["1"]["tags"] == {"wikipedia": "ro:X", "ref:RO:LMI": "BV-II-m-B-1"}
    assert info["1"]["addr"] == [{"street": "Strada A", "housenumber": "3", "from": "building"}]     # the node address is a duplicate
    assert info["1"]["pois"] == [{"osm": "node/4", "name": "Café", "kind": "amenity=cafe", "addr": "Strada A 3", "website": "https://x.ro"}]
    assert info["2"]["addr"] == [{"street": "Sat", "housenumber": "9", "from": "building"}, {"street": "Strada B", "housenumber": "1", "from": "node/5"}]
    assert "pois" not in info["2"]


def test_piece_takes_the_outline_and_output_is_deterministic():
    bs = [_b(1, box(0, 0, 5, 5), "way/1", {"building:part": "yes"}, parent="way/9"), _b(2, box(5, 0, 9, 5), "way/9", {}, parent="way/9")]
    outline = {"way/9": {"addr:street": "S", "addr:housenumber": "1", "name:de": "Haus"}}
    a, b = build_info(bs, {}, outline), build_info(list(reversed(bs)), {}, outline)
    assert info_text(a) == info_text(b)
    assert set(a["info"]) == {"1", "2"} and a["info"]["1"]["tags"] == {"name:de": "Haus"}


def test_near_street_brief_92():
    from shapely import LineString
    bs = [_b(1, box(0, 0, 10, 10), "way/1", {}), _b(2, box(0, 100, 10, 110), "way/2", {}),
          _b(3, box(30, 0, 40, 10), "way/3", {"addr:street": "Strada A", "addr:housenumber": "3"})]
    roads = [("Strada Far", LineString([(-100, 40), (100, 40)])),       # 35 m from building 1
             ("Strada Near", LineString([(-100, 25), (100, 25)])),       # 20 m from building 1: the nearer named street wins
             (None, LineString([(-100, 12), (100, 12)])),                # unnamed, nearer still: never used
             ("", LineString([(-100, 11), (100, 11)]))]
    info = build_info(bs, {}, {}, roads)["info"]
    assert info["1"] == {"near_street": "Strada Near"}
    assert "2" not in info                                              # nothing within 60 m: no record, no field
    assert "near_street" not in info["3"]                               # an OSM address: no street line
    assert build_info(bs, {}, {}, roads)["info"] == build_info(list(reversed(bs)), {}, {}, list(reversed(roads)))["info"]
