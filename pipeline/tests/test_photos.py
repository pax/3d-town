"""Brief P01, contract v2.34: photos.json (position rules, two positions per photo, the files and the gate). Synthetic data only."""
import hashlib
import json
import logging
import os
import shutil
import subprocess
from datetime import datetime, timezone
from pathlib import Path

import pytest

from pipeline import fetch, photos
from pipeline.photos import Demo, CAMERA_COLS, SUBJECT_COLS, Scene, build_photos, derived_bearing, photos_text

REPO = Path(__file__).resolve().parents[2]
HALF = 100.0


class Flat:
    """A plane that rises 0.1 m for each metre to the north (north = y of the scene)."""

    def height(self, x, y):
        return 0.1 * y


def to_local(lng, lat):                 # linear stand-in for the projection: 1 degree = 100 000 m
    return (lng - 25.0) * 100000.0, (lat - 45.0) * 100000.0


def ll(x, north):
    return {"lat": 45.0 + north / 100000.0, "lng": 25.0 + x / 100000.0}


BJ = {"buildings": {
    "1": {"osm": "way/1", "kind": "building", "height_m": 10.0, "centroid": [10.0, -20.0]},
    "2": {"osm": "way/2", "kind": "building", "height_m": 8.0, "centroid": [40.0, 30.0]},
    "3": {"osm": "way/9", "kind": "building", "height_m": 12.0, "centroid": [-50.0, -10.0]},      # a piece of group way/9 (the taller one)
    "4": {"osm": "way/9", "kind": "building", "height_m": 6.0, "centroid": [-60.0, -10.0]},       # the main piece (largest footprint)
    "5": {"osm": "way/5", "kind": "context", "height_m": 5.0, "centroid": [0.0, 0.0]}},
    "groups": {"way/9": {"name": None, "kind": "building", "height_m": 12.0, "top": 3, "main": 4, "main_height_m": 6.0, "fids": [3, 4]}}}


def scene():
    return Scene(BJ, Flat(), to_local, HALF)


def photo(code, **kw):
    return {"code": code, "description": f"Foto {code}", "date": {"raw": "1930", "from": 1930, "to": 1930, "precision": "year"}, "camera": None,
            "entityIds": [], "streetIds": [], "extra": {}, "oldName": "SECRET.jpg", "oldNameClean": "SECRET.jpg", "search": "secret", "flags": ["x"],
            "row": 7, **kw}


def ent(pid, **kw):
    return {"id": pid, "name": f"Name {pid}", "altNames": [], "built": None, "gone": None, "osm": "", "lat": None, "lng": None, **kw}


def run(inv, entities=(), streets=(), lp=None, lc=None, cfg=None):
    places = {"entities": list(entities), "streets": list(streets)}
    return build_photos(cfg or {"photos": {}}, inv, places, lp or {}, lc or {}, scene())


def place(doc, pid):
    return next(p for p in doc["places"] if p["id"] == pid)


def pho(doc, code):
    return next(p for p in doc["photos"] if p["id"] == code)


# ---- places ------------------------------------------------------------------------------------------------------------

def test_place_position_order():
    """Catalogue osm, catalogue point, local osm, local point; the first that resolves wins."""
    inv = [photo("a", entityIds=["E"])]
    both = {"osm": "way/2", "lat": 45.0001, "lng": 25.0001, "status": "checked"}
    e = lambda **kw: ent("E", **kw)
    doc, rep = run(inv, [e(osm="way/1", **ll(5, 5))], lp={"E": both})
    assert (place(doc, "E")["fid"], place(doc, "E")["position"]) == (1, "catalogue")
    assert any("local osm" in s for s in rep["replaced"]) and any("local lat" in s for s in rep["replaced"])      # the local values were not used
    doc, _ = run(inv, [e(**ll(5, 5))], lp={"E": both})
    p = place(doc, "E")
    assert p["xz"] == [5.0, -5.0] and "fid" not in p and p["position"] == "catalogue"
    doc, _ = run(inv, [e()], lp={"E": both})
    assert (place(doc, "E")["fid"], place(doc, "E")["position"]) == (2, "local")
    doc, _ = run(inv, [e()], lp={"E": {"lat": 45.0001, "lng": 25.0002}})
    assert place(doc, "E")["xz"] == [20.0, -10.0] and place(doc, "E")["position"] == "local"
    doc, _ = run(inv, [e(osm="way/404", **ll(5, 5))])                       # the reference is not in the release: the point follows
    assert "fid" not in place(doc, "E") and place(doc, "E")["xz"] == [5.0, -5.0]
    doc, _ = run(inv, [e()])
    assert "xz" not in place(doc, "E") and place(doc, "E")["photos"] == ["a"]       # no position: stays in the list


def test_approx_and_height():
    inv = [photo("a", entityIds=["E"], streetIds=["S"])]
    street = {"id": "S", "name": "Strada", "osm": [], **ll(0, 50), "historicalNames": []}
    doc, _ = run(inv, [ent("E")], [street], lp={"E": {"osm": "way/1", "status": "proposed"}})
    e, s = place(doc, "E"), place(doc, "S")
    assert e["approx"] is True                                  # a proposed local value
    assert e["y"] == 10.0 + 0.1 * 20.0                          # top of the building: ground at the centroid (north +20) plus 10 m
    assert s["approx"] is True and s["y"] == 5.0 and s["type"] == "street"       # a street: approximate; a point stands on the ground
    doc, _ = run(inv, [ent("E")], [street], lp={"E": {"osm": "way/1", "status": "checked"}})
    assert "approx" not in place(doc, "E")
    doc, _ = run(inv, [ent("E", osm="way/1")], [street])
    assert "approx" not in place(doc, "E")                       # the catalogue value


def test_lost_never_gets_a_fid():
    inv = [photo("a", entityIds=["G", "L"])]
    g = ent("G", gone=1950, osm="way/1", **ll(7, 7))
    doc, _ = run(inv, [g, ent("L", osm="way/2")], lp={"L": {"lost": True, "lat": 45.0002, "lng": 25.0}})
    pg, pl = place(doc, "G"), place(doc, "L")
    assert pg["lost"] and "fid" not in pg and pg["xz"] == [7.0, -7.0] and pg["gone"] == 1950    # the OSM building is another one: the point is used
    assert pl["lost"] and "fid" not in pl and pl["xz"] == [0.0, -20.0]
    assert "fid" not in pho(doc, "a")["subject"]                 # the subject came through a lost place
    doc, _ = run(inv, [ent("G", gone=1950, osm="way/1")])        # lost, only an OSM reference: no position
    assert "xz" not in place(doc, "G") and place(doc, "G")["lost"]


def test_group_gives_the_main_piece():
    doc, _ = run([photo("a", entityIds=["E"])], [ent("E", osm="way/9")])
    p = place(doc, "E")
    assert p["fid"] == 4 and p["xz"] == [-60.0, -10.0] and p["y"] == 6.0 + 0.1 * 10.0
    doc, _ = run([photo("a", entityIds=["E"])], [ent("E", osm="way/5")])        # a context volume is not a building to point at
    assert "fid" not in place(doc, "E")


def test_a_place_without_a_photo_is_left_out_and_a_street_has_a_title():
    inv = [photo("a", streetIds=["S2"])]
    street = {"id": "S2", "name": "", "osm": [], "lat": None, "lng": None, "historicalNames": [{"name": "Alt"}, {"name": "Gasse"}]}
    doc, _ = run(inv, [ent("E-UNUSED")], [street])
    assert [p["id"] for p in doc["places"]] == ["S2"]
    assert doc["places"][0]["title"] == "Gasse (nume actual necunoscut)"


# ---- photos ------------------------------------------------------------------------------------------------------------

def test_camera_and_subject_resolve_apart():
    cam = {**ll(-30, -30), "bearing": 90}
    inv = [photo("cam", camera=cam), photo("sub", extra={SUBJECT_COLS[2]: "way/2"}),
           photo("both", camera=cam, extra={SUBJECT_COLS[2]: "way/2"}), photo("none")]
    doc, _ = run(inv)
    assert "subject" not in pho(doc, "cam") and pho(doc, "cam")["camera"]["xz"] == [-30.0, 30.0]
    assert "camera" not in pho(doc, "sub") and pho(doc, "sub")["subject"]["fid"] == 2
    assert "camera" in pho(doc, "both") and "subject" in pho(doc, "both")
    assert "camera" not in pho(doc, "none") and "subject" not in pho(doc, "none")
    c = doc["counts"]
    assert (c["photos"], c["camera"], c["subject"], c["both"], c["street"], c["unplaced"]) == (4, 2, 2, 1, 0, 1)
    assert pho(doc, "cam")["camera"] == {"xz": [-30.0, 30.0], "y": -3.0, "bearing": 90.0, "bearing_from": "catalogue", "position": "catalogue"}
    # the camera never changes the subject and the subject never changes the camera
    assert pho(doc, "both")["subject"]["xz"] == [40.0, 30.0] and pho(doc, "both")["camera"]["xz"] == [-30.0, 30.0]


def test_catalogue_wins_over_local_for_the_camera_and_the_subject():
    inv = [photo("a", camera={**ll(10, 10), "bearing": 10}, extra={SUBJECT_COLS[2]: "way/1"})]
    loc = {"a": {CAMERA_COLS[1]: "45.0005", CAMERA_COLS[2]: "25.0005", CAMERA_COLS[3]: "200", SUBJECT_COLS[2]: "way/2"}}
    doc, rep = run(inv, lc=loc)
    p = pho(doc, "a")
    assert p["camera"]["xz"] == [10.0, -10.0] and p["camera"]["bearing"] == 10.0 and p["camera"]["position"] == "catalogue"
    assert p["subject"]["fid"] == 1
    assert any("local camera point" in s for s in rep["replaced"]) and any("local bearing" in s for s in rep["replaced"])
    inv = [photo("a")]                                              # no catalogue value: the local one is used
    doc, _ = run(inv, lc=loc)
    p = pho(doc, "a")
    assert p["camera"]["position"] == "local" and p["camera"]["bearing_from"] == "local" and p["camera"]["bearing"] == 200.0
    assert p["subject"] == {"xz": [40.0, 30.0], "y": 5.0, "fid": 2, "position": "local"}


def test_the_three_subject_columns_come_from_extra():
    pt = {SUBJECT_COLS[0]: "45.0001", SUBJECT_COLS[1]: "25.0001"}
    doc, _ = run([photo("pt", extra=pt), photo("osm", extra={SUBJECT_COLS[2]: "way/9"}),
                  photo("both", extra={**pt, SUBJECT_COLS[2]: "way/1"}), photo("miss", extra={**pt, SUBJECT_COLS[2]: "way/404"})])
    assert pho(doc, "pt")["subject"] == {"xz": [10.0, -10.0], "y": 1.0, "position": "catalogue"}
    assert pho(doc, "osm")["subject"]["fid"] == 4                                   # a group: the main piece
    assert pho(doc, "both")["subject"]["fid"] == 1                                   # OSM before the point
    assert "fid" not in pho(doc, "miss")["subject"]                                  # unknown OSM: the point


def test_the_subject_can_come_from_the_first_linked_entity_with_a_position():
    inv = [photo("a", entityIds=["NOPOS", "E1", "E2"], streetIds=["S"])]
    street = {"id": "S", "name": "S", "osm": [], **ll(0, 0), "historicalNames": []}
    doc, _ = run(inv, [ent("NOPOS"), ent("E1", osm="way/1"), ent("E2", osm="way/2")], [street])
    assert pho(doc, "a")["subject"]["place"] == "E1" and pho(doc, "a")["places"] == ["NOPOS", "E1", "E2", "S"]
    doc, _ = run([photo("a", streetIds=["S"])], [], [street])
    assert "subject" not in pho(doc, "a")                                            # a street is never a subject
    assert doc["counts"]["street"] == 1 and doc["counts"]["unplaced"] == 0


def test_derived_bearing_for_the_four_compass_directions():
    cam = (0.0, 0.0)
    assert derived_bearing(cam, (0, -10)) == 0.0          # north is -z
    assert derived_bearing(cam, (10, 0)) == 90.0
    assert derived_bearing(cam, (0, 10)) == 180.0
    assert derived_bearing(cam, (-10, 0)) == 270.0
    assert derived_bearing(cam, (0, 0.1)) is None          # the same point: no direction
    inv = [photo("a", camera=ll(0, 0), entityIds=["E"])]
    doc, _ = run(inv, [ent("E", **ll(0, 30))])                  # the subject lies to the north
    assert pho(doc, "a")["camera"]["bearing"] == 0.0 and pho(doc, "a")["camera"]["bearing_from"] == "subject"
    doc, _ = run([photo("a", camera=ll(0, 0))])
    assert "bearing" not in pho(doc, "a")["camera"] and "bearing_from" not in pho(doc, "a")["camera"]


def test_a_point_outside_the_box_is_dropped_and_logged():
    inv = [photo("a", camera=ll(500, 0), extra={SUBJECT_COLS[0]: "45.5", SUBJECT_COLS[1]: "25.5"}, entityIds=["E"])]
    doc, rep = run(inv, [ent("E", **ll(0, 500))])
    p = pho(doc, "a")
    assert "camera" not in p and "subject" not in p and "xz" not in place(doc, "E")
    assert sum("outside the town box" in s for s in rep["bad"]) == 3 and any(s.startswith("a:") for s in rep["bad"])
    assert doc["counts"]["unplaced"] == 1


def test_a_bad_value_is_skipped_with_the_photo_code():
    inv = [photo("p1", camera={"lat": "abc", "lng": 25.0, "bearing": 10}), photo("p2", camera={**ll(0, 0), "bearing": 400}),
           photo("p3", camera={**ll(0, 0), "bearing": 360}), photo("p4", camera={"lat": 95, "lng": 25}), photo("p5", camera={"lat": 45.0, "lng": None}),
           photo("ok", camera={**ll(1, 1), "bearing": 5})]
    doc, rep = run(inv)
    assert "camera" not in pho(doc, "p1") and "camera" not in pho(doc, "p4") and "camera" not in pho(doc, "p5")
    assert "bearing" not in pho(doc, "p2")["camera"] and pho(doc, "p3")["camera"]["bearing"] == 0.0     # 360 is allowed, stored as 0
    assert pho(doc, "ok")["camera"]["bearing"] == 5.0 and doc["counts"]["camera"] == 3
    text = " ".join(rep["bad"])
    assert all(c in text for c in ("p1", "p2", "p4", "p5"))
    doc, rep = run([photo("p", extra={SUBJECT_COLS[0]: "x", SUBJECT_COLS[1]: "25"})], lc={"p": {CAMERA_COLS[1]: "nan", CAMERA_COLS[2]: "25"}})
    assert any("p:" in s for s in rep["bad"]) and any("photo-cameras.csv p" in s for s in rep["bad"])


def test_unknown_ids_in_the_local_files_warn_and_do_not_fail(caplog):
    inv = [photo("a")]
    with caplog.at_level(logging.WARNING, logger="pipeline"):
        doc, rep = run(inv, lp={"E-NOPE": {"lat": 1, "lng": 1}}, lc={"zz": {CAMERA_COLS[1]: "45"}})
        photos.log_report(rep)
    assert doc["counts"]["photos"] == 1
    assert "photo-places.yaml: E-NOPE" in caplog.text and "photo-cameras.csv: zz" in caplog.text


def test_record_fields_titles_and_dates():
    inv = [photo("a", description="", addressHistoric="Str. Veche 3"), photo("b", description="", entityIds=["E"]), photo("c", description=""),
           photo("d", date={"raw": "", "from": None, "to": None, "precision": "unknown"}, author="Ana", source="X", sourceCanonical="Arhiva", license="CC BY",
                 sourceUrl="https://example.org/x"),
           photo("e", sourceUrl="javascript:alert(1)")]
    doc, _ = run(inv, [ent("E")])
    assert pho(doc, "a")["title"] == "Str. Veche 3" and pho(doc, "b")["title"] == "Name E" and pho(doc, "c")["title"] == "Fotografie fără descriere"
    d = pho(doc, "d")
    assert "date" not in d and d["author"] == "Ana" and d["credit"] == "Arhiva" and d["licence"] == "CC BY" and d["url"] == "https://example.org/x"
    assert pho(doc, "a")["date"] == {"text": "1930", "from": 1930, "to": 1930, "precision": "year"}
    assert "url" not in pho(doc, "e")
    assert [p["id"] for p in doc["photos"]] == sorted(p["id"] for p in doc["photos"])


def test_no_forbidden_field_in_the_output():
    inv = [photo("a", entityIds=["E"], camera={**ll(0, 0), "bearing": 4}, oldName="UNIQUE-OLD-NAME-1.jpg", oldNameClean="UNIQUE-CLEAN-2.jpg",
                 search="UNIQUE-SEARCH-3", flags=["UNIQUE-FLAG-4"], extra={"Alt": "UNIQUE-EXTRA-5"}, image={"file": "UNIQUE-IMAGE-6.jpg"}, row=99991,
                 unknownField="UNIQUE-UNKNOWN-7")]
    doc, _ = run(inv, [ent("E", osm="way/1", lmi="UNIQUE-LMI-8", description="UNIQUE-DESC-9", verification="UNIQUE-VER-10")])
    text = photos_text(doc)
    for s in ("UNIQUE-OLD", "UNIQUE-CLEAN", "UNIQUE-SEARCH", "UNIQUE-FLAG", "UNIQUE-EXTRA", "UNIQUE-IMAGE", "99991", "UNIQUE-UNKNOWN", "UNIQUE-LMI", "UNIQUE-DESC",
              "UNIQUE-VER", "oldName", "search", "flags", "extra", '"row"', '"image"'):
        assert s not in text, s
    assert set(pho(doc, "a")) <= {"id", "title", "date", "author", "credit", "licence", "url", "places", "camera", "subject"}
    assert set(place(doc, "E")) <= {"id", "type", "title", "alt", "built", "gone", "lost", "fid", "xz", "y", "position", "approx", "photos"}


def test_the_file_keeps_the_approval_and_is_deterministic():
    ap = {"by": "x", "date": "2026-12-21", "scope": "s", "note": "n"}
    inv = [photo("b", entityIds=["E"]), photo("a")]
    one, _ = run(inv, [ent("E", osm="way/1")], cfg={"photos": {"approval": ap}})
    two, _ = run(list(reversed(inv)), [ent("E", osm="way/1")], cfg={"photos": {"approval": ap}})
    assert one["approval"] == ap and "approval" not in run(inv, [ent("E")])[0]
    assert photos_text(one) == photos_text(two)
    assert list(one)[:3] == ["schema", "title", "credit"] and [p["id"] for p in one["photos"]] == ["a", "b"]


# ---- demo positions ----------------------------------------------------------------------------------------------------

def demo():
    from shapely.geometry import LineString, box
    return Demo([LineString([(-95, 0), (95, 0)])], [box(-10, -3, 10, 3)], [(1, 10.0, 20.0), (2, 40.0, -30.0)], HALF)


def run_demo(inv, entities=(), streets=(), lc=None):
    places = {"entities": list(entities), "streets": list(streets)}
    return build_photos({"photos": {"demo_positions": True}}, inv, places, {}, lc or {}, scene(), demo())[0]


def test_demo_real_values_win_and_every_invented_value_is_marked():
    real = photo("real", camera={**ll(-60, 10), "bearing": 33}, extra={SUBJECT_COLS[2]: "way/2"})
    inv = [real, photo("none"), photo("cam", camera=ll(5, 5)), photo("sub", extra={SUBJECT_COLS[2]: "way/1"}), photo("ent", entityIds=["E"])]
    ents = [ent("E")]
    plain, _ = run(inv, ents)
    doc = run_demo(inv, ents)
    assert doc["demo"] is True and "demo" not in plain
    assert pho(doc, "real") == pho(plain, "real") and pho(doc, "real")["camera"]["bearing_from"] == "catalogue"       # a real value wins
    for p in doc["photos"]:
        for k in ("camera", "subject"):
            before, after = pho(plain, p["id"]).get(k), p.get(k)
            if after is not None and after != before and not (k == "camera" and before):
                assert after["position"] == "demo", (p["id"], k)             # an invented value says so
            if k == "camera" and before and after:
                assert {x: v for x, v in after.items() if x not in ("bearing", "bearing_from")} == {x: v for x, v in before.items() if x not in ("bearing", "bearing_from")}
        if "camera" in p and p["camera"].get("bearing_from") == "demo":
            assert "bearing" in p["camera"]
    assert all("camera" in p and "subject" in p for p in doc["photos"])
    assert pho(doc, "cam")["camera"]["position"] == "catalogue" and pho(doc, "cam")["camera"]["bearing_from"] == "demo"      # a real camera, an invented bearing
    assert pho(doc, "sub")["subject"]["position"] == "catalogue" and pho(doc, "sub")["camera"]["position"] == "demo"
    c = doc["counts"]
    assert (c["camera"], c["subject"], c["both"], c["unplaced"]) == (2, 2, 1, 2) and c["demo"] == 4         # real counts; demo counts the photos with an invented value
    assert doc["counts"]["photos"] == 5


def test_demo_cameras_are_25_to_80_m_away_on_the_street_outside_buildings_and_inside_the_box():
    from shapely.geometry import Point, box
    inv = [photo(f"p{i:02d}", extra={SUBJECT_COLS[2]: "way/1" if i % 2 else "way/2"}) for i in range(40)] + [photo(f"u{i}") for i in range(20)]
    doc = run_demo(inv)
    for p in doc["photos"]:
        c, s = p["camera"], p["subject"]
        x, z = c["xz"]
        assert abs(x) <= HALF and abs(z) <= HALF and not box(-11.5, -4.5, 11.5, 4.5).contains(Point(x, -z))      # outline of 10 x 3 m plus 1.5 m
        assert abs(z) < 0.01                                                 # on the street (y = 0)
        d = ((s["xz"][0] - x) ** 2 + (s["xz"][1] - z) ** 2) ** 0.5
        if p["id"].startswith("p"):
            assert 25.0 <= d <= 80.0
        assert abs(((c["bearing"] - derived_bearing(c["xz"], s["xz"]) + 180) % 360) - 180) <= 8.06


def test_demo_is_stable_when_a_photo_is_added_and_between_runs():
    inv = [photo(f"p{i}") for i in range(10)]
    a = run_demo(inv)
    b = run_demo(inv + [photo("p-new"), photo("a-new")])
    assert photos_text(run_demo(inv)) == photos_text(a)
    for p in a["photos"]:
        assert pho(b, p["id"]) == p                                           # the new photos move no other photo


def test_demo_places_streets_and_lost_places():
    inv = [photo("st", streetIds=["S"]), photo("lost", entityIds=["L"])]
    street = {"id": "S", "name": "S", "osm": [], **ll(40, -30), "historicalNames": []}
    doc = run_demo(inv, [ent("L", gone=1900)], [street])
    lost = place(doc, "L")
    assert lost["position"] == "demo" and lost["lost"] and "fid" not in lost and lost["approx"] is True and abs(lost["xz"][1]) < 0.01
    assert pho(doc, "lost")["subject"]["position"] == "demo" and pho(doc, "lost")["subject"]["place"] == "L" and "fid" not in pho(doc, "lost")["subject"]
    assert pho(doc, "st")["subject"]["fid"] == 2 and pho(doc, "st")["subject"]["position"] == "demo"         # the named building near the street point
    assert doc["counts"]["street"] == 1 and doc["counts"]["unplaced"] == 1 and doc["counts"]["demo"] == 2     # real counts
    two = run_demo([photo("a", entityIds=["L"]), photo("b", entityIds=["L"])], [ent("L")])                   # not lost, no position: one demo building for all its photos
    assert place(two, "L")["position"] == "demo" and "fid" in place(two, "L")
    assert pho(two, "a")["subject"] == pho(two, "b")["subject"] and pho(two, "a")["subject"]["position"] == "demo"
    assert two["counts"]["subject"] == 0 and two["counts"]["unplaced"] == 2


# ---- files and commands ------------------------------------------------------------------------------------------------

@pytest.fixture
def sources(tmp_path, monkeypatch):
    monkeypatch.setattr(fetch, "SOURCES", tmp_path / "sources")
    monkeypatch.setattr(fetch, "LOCK", tmp_path / "lock.json")
    return tmp_path


def catalogue(root, n=1):
    root.mkdir(exist_ok=True)
    (root / "inventory.json").write_text(json.dumps([photo(f"p{i}") for i in range(n)]))
    (root / "places.json").write_text(json.dumps({"entities": [ent("E")], "streets": []}))
    return root


def test_pin_pins_both_files_and_a_new_catalogue_gets_a_new_stamp(sources):
    root = catalogue(sources / "pd")
    s1 = photos.pin_photos(root, now=datetime(2026, 12, 21, 10, 0, 0, tzinfo=timezone.utc))
    reg = json.loads((fetch.SOURCES / "SOURCES.json").read_text())
    assert s1 == "20261221T100000Z" and {k for k in reg if k.startswith("photos/")} == {f"photos/inventory.{s1}.json", f"photos/places.{s1}.json"}
    assert reg[f"photos/inventory.{s1}.json"]["sha256"] == hashlib.sha256((root / "inventory.json").read_bytes()).hexdigest()
    assert json.loads(fetch.LOCK.read_text()).keys() == reg.keys()              # the repository lock copy holds the pins
    assert photos.pin_photos(root, now=datetime(2026, 12, 21, 11, 0, 0, tzinfo=timezone.utc)) == s1       # same bytes: nothing new
    catalogue(root, n=2)
    s2 = photos.pin_photos(root, now=datetime(2026, 12, 21, 12, 0, 0, tzinfo=timezone.utc))
    assert s2 == "20261221T120000Z"
    inv, places, release, stamp = photos.pinned_catalogue()
    assert stamp == s2 and len(inv) == 2 and "inventory.json sha256" in release
    (fetch.SOURCES / "photos" / f"places.{s2}.json").write_text("{}")             # a changed pinned file is refused
    with pytest.raises(RuntimeError, match="does not match"):
        photos.pinned_catalogue()


def test_pinned_catalogue_without_a_pin_says_what_to_do(sources):
    with pytest.raises(RuntimeError, match="photos-pin"):
        photos.pinned_catalogue()


def test_read_local_files(tmp_path):
    ov = tmp_path / "overrides"
    ov.mkdir()
    (ov / "photo-places.yaml").write_text("E-A: {osm: way/1, status: proposed, note: x}\n")
    (ov / "photo-cameras.csv").write_text("Cod inventariere,Lat (punct fotografiere),Lng (punct fotografiere),Direcție (grade),Lat (subiect),Lng (subiect),OSM (subiect)\n"
                                          "c1,45.1,25.1,90,,,way/2\n,1,1,1,,,\n")
    lp, lc = photos.read_local(tmp_path)
    assert lp["E-A"]["osm"] == "way/1" and lc == {"c1": {CAMERA_COLS[0]: "c1", CAMERA_COLS[1]: "45.1", CAMERA_COLS[2]: "25.1", CAMERA_COLS[3]: "90", SUBJECT_COLS[2]: "way/2"}}
    assert photos.read_local(tmp_path / "none") == ({}, {})


def test_read_local_cameras_as_the_placement_tool_writes_them(tmp_path):
    """Brief P03: `;` separator, decimal point, UTF-8 with a BOM, CRLF, an apostrophe in the code; a comma file reads the same."""
    ov = tmp_path / "overrides"
    ov.mkdir()
    head = ";".join(["Cod inventariere", *CAMERA_COLS[1:], *SUBJECT_COLS])
    body = "1_SBT_0007_anii'70;45.64;25.59;120.5;45.641;25.591;way/9\r\n2_X;;;;45.6;25.5;\r\n"
    f = ov / "photo-cameras.csv"
    f.write_bytes(("\ufeff" + head + "\r\n" + body).encode("utf-8"))
    _, semi = photos.read_local(tmp_path)
    assert semi["1_SBT_0007_anii'70"][CAMERA_COLS[3]] == "120.5" and semi["1_SBT_0007_anii'70"][SUBJECT_COLS[2]] == "way/9"
    assert semi["2_X"] == {CAMERA_COLS[0]: "2_X", SUBJECT_COLS[0]: "45.6", SUBJECT_COLS[1]: "25.5"}
    f.write_text(f.read_text(encoding="utf-8-sig").replace(";", ","), encoding="utf-8")
    _, com = photos.read_local(tmp_path)
    assert com == semi


def fake_release(root, with_photos=None):
    root.mkdir(parents=True)
    data = b"glb"
    (root / "a.bin").write_bytes(data)
    m = {"schema": 2, "id": root.name, "name": "T", "built": "x", "size_m": 200, "buffer_m": 0,
         "origin": {"east": 0.0, "north": 0.0}, "files": {"overview": {"path": "a.bin", "bytes": 3, "sha256": hashlib.sha256(data).hexdigest(), "gzip_bytes": 3},
                                                          "buildings": {"path": "buildings.json", "bytes": 0, "sha256": "0"}},
         "sources": [{"name": "OpenStreetMap", "licence": "ODbL", "credit": "c"}, {"name": "GEDTM30", "licence": "CC", "credit": "c"}], "stats": {}}
    (root / "buildings.json").write_text(json.dumps(BJ))
    (root / "manifest.json").write_text(json.dumps(m, ensure_ascii=False, indent=2))
    return m


def test_run_writes_only_photos_and_the_manifest_entries_and_a_second_run_changes_no_byte(sources, monkeypatch, tmp_path):
    import yaml
    from pipeline import tracks
    root = catalogue(sources / "pd", n=3)
    photos.pin_photos(root)
    rel = tmp_path / "rel"
    fake_release(rel)
    town = tmp_path / "towns" / "t"
    (town / "overrides").mkdir(parents=True)
    (town / "town.yaml").write_text(yaml.safe_dump({"id": "t", "photos": {"source": "pixeldust", "approval": {"by": "b", "date": "d", "scope": "s", "note": "n"}}}))
    monkeypatch.setattr(tracks, "load_terrain_of", lambda y, m: (type("F", (), {"transform": staticmethod(lambda lng, lat: to_local(lng, lat))})(), 0, 0, HALF, Flat()))
    before = {p.name: p.read_bytes() for p in rel.iterdir() if p.is_file()}
    m1 = photos.run(town / "town.yaml", rel)
    after1 = {p.name: p.read_bytes() for p in rel.iterdir() if p.is_file()}
    assert set(after1) - set(before) == {"photos.json"}
    assert {k for k in before if before[k] != after1[k]} == {"manifest.json"}           # no other file changes
    f = m1["files"]["photos"]
    assert f["sha256"] == hashlib.sha256(after1["photos.json"]).hexdigest() and f["bytes"] == len(after1["photos.json"])
    assert m1["stats"]["photos"]["photos"] == 3 and [s["name"] for s in m1["sources"]].count(photos.SOURCE_NAME) == 1
    assert json.loads(after1["photos.json"])["approval"]["by"] == "b"
    photos.run(town / "town.yaml", rel)
    after2 = {p.name: p.read_bytes() for p in rel.iterdir() if p.is_file()}
    assert after2 == after1                                                              # a second run changes no byte
    assert [s["name"] for s in json.loads(after2["manifest.json"])["sources"]].count(photos.SOURCE_NAME) == 1


def test_build_and_the_photos_command_share_one_function():
    import inspect
    from pipeline import build
    assert "photos_mod.run(" in inspect.getsource(build.build_town)
    assert inspect.signature(photos.run).parameters.keys() == {"town_yaml", "out", "repo"}


def test_the_committed_fixture_matches_the_code():
    """The fixture photos.json equals what `write_fixture_photos` writes now (same bytes), on a copy of the fixture."""
    from pipeline.fixture import write_fixture_photos
    src = REPO / "viewer/public/towns/fixture-tiled"
    if not (src / "photos.json").exists():
        pytest.skip("no photos.json in the fixture")
    import tempfile
    with tempfile.TemporaryDirectory() as t:
        shutil.copytree(src, t + "/f")
        write_fixture_photos(t + "/f")
        assert (Path(t) / "f/photos.json").read_bytes() == (src / "photos.json").read_bytes()
        assert (Path(t) / "f/manifest.json").read_bytes() == (src / "manifest.json").read_bytes()
    doc = json.loads((src / "photos.json").read_text(encoding="utf-8"))
    ph = {p["id"]: p for p in doc["photos"]}
    assert "SECRET" not in json.dumps(doc) and "fov" in ph["P12_FOV"]["camera"]
    assert any(p.get("lost") for p in doc["places"]) and any(p.get("approx") and p["type"] == "street" for p in doc["places"])


@pytest.mark.skipif(shutil.which("rsync") is None, reason="rsync is not installed")
def test_deploy_refuses_photos_without_approval(tmp_path):
    for name, approval in (("noap", None), ("withap", {"by": "b", "date": "d", "scope": "s", "note": "n"})):
        rel = tmp_path / "towns" / name
        m = fake_release(rel)
        doc = {"schema": 1, "title": "t", "credit": "c", "licence": "l", "counts": {}, "places": [], "photos": []}
        if approval:
            doc["approval"] = approval
        data = photos_text(doc).encode()
        (rel / "photos.json").write_bytes(data)
        m["files"]["photos"] = {"path": "photos.json", "sha256": hashlib.sha256(data).hexdigest(), "bytes": len(data), "gzip_bytes": 1}
        m["files"]["buildings"] = {"path": "buildings.json", "bytes": (rel / "buildings.json").stat().st_size, "sha256": hashlib.sha256((rel / "buildings.json").read_bytes()).hexdigest()}
        (rel / "manifest.json").write_text(json.dumps(m))
    (tmp_path / "towns" / "index.json").write_text(json.dumps([{"id": "noap", "name": "N"}, {"id": "withap", "name": "W"}]))

    def deploy(town):
        env = {**os.environ, "TOWN3D_DEPLOY_ENV": str(tmp_path / "none"), "TOWN3D_DEPLOY_TARGET": str(tmp_path / "target"), "TOWN3D_TOWNS_DIR": str(tmp_path / "towns")}
        return subprocess.run([str(REPO / "scripts/deploy.sh"), "--towns-only", "--no-build", "--towns", town], env=env, capture_output=True, text=True)

    r = deploy("noap")
    assert r.returncode != 0 and "photos.json: no approval" in r.stdout
    r = deploy("withap")
    assert r.returncode == 0, r.stdout + r.stderr
