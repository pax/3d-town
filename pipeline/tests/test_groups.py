"""Brief 28: a building with parts is one group. `parent` on each piece, `groups` in buildings.json, no change of fids."""
import json

from shapely.geometry import box

from pipeline import landmarks as lm
from pipeline.build import _group_pieces, _make_items, _outline_pieces
from pipeline.export import _building_table, _buildings_json, _group_table
from pipeline.scene import Building
from test_landmarks import CFG, KEYS, YAML, terrain, town_buildings

HALF = 750.0


def synthetic():
    """A: a named outline fully covered by two parts, one of them unnamed. B: an unnamed outline, one part covers half of it.
    C: a part that lies on no outline (an orphan). D: a plain building. E: the same way as A, a second polygon (a multipolygon)."""
    feats = {
        "buildings": [("way/10", {"building": "yes", "name": "Teatrul"}, box(0, 0, 20, 10)),
                      ("way/20", {"building": "yes"}, box(100, 0, 120, 10)),
                      ("way/40", {"building": "yes", "name": "Casa"}, box(300, 0, 310, 10))],
        "parts": [("way/11", {"building:part": "yes", "name": "Sala"}, box(0, 0, 10, 10)),
                  ("way/12", {"building:part": "yes"}, box(10, 0, 20, 10)),
                  ("way/21", {"building:part": "yes"}, box(100, 0, 110, 10)),
                  ("way/31", {"building:part": "yes"}, box(500, 0, 510, 10))],
    }
    outlines, attached, orphans = _make_items(feats, HALF)
    for j, part in attached:
        part["parent"] = outlines[j]
    parts = [p for _, p in attached]
    for it in outlines + parts + orphans:
        it.update(height_m=10.0, levels=None, eave_hint=None, height_method="default", height_source={})
    parts[0]["height_m"] = 18.0
    final = _outline_pieces(outlines + orphans, parts)
    return final, parts, orphans


def records(final):
    return [Building(fid=k, osm=it["osm"], poly=it["poly"], name=it["tags"].get("name"), tags=it["tags"], height_m=it["height_m"],
                     parent=it.get("parent")) for k, it in enumerate(final, start=1)]


def test_covered_partly_covered_and_orphan():
    final, parts, orphans = synthetic()
    assert [o["osm"] for o in orphans] == ["way/31"]
    names = _group_pieces(final, parts)
    assert names == {"way/10": "Teatrul", "way/20": None}
    by_osm = {it["osm"]: it for it in final}
    # A is covered: no record has the osm of the outline, the two parts name it
    assert "way/10" not in by_osm and by_osm["way/11"]["parent"] == by_osm["way/12"]["parent"] == "way/10"
    # B keeps a remainder piece with its own osm, and its part names it
    assert by_osm["way/20"]["parent"] == "way/20" and by_osm["way/21"]["parent"] == "way/20"
    # the orphan part and the plain building have no parent
    assert "parent" not in by_osm["way/31"] and "parent" not in by_osm["way/40"]


def test_buildings_json_holds_parent_name_and_groups():
    final, parts, _ = synthetic()
    _group_pieces(final, parts)
    bs = records(final)
    for b in bs:      # the part takes the name of the outline: done where the records are made (build_town)
        if b.parent == "way/10" and not b.name:
            b.name = b.parent_name = "Teatrul"
        elif b.parent == "way/10":
            b.parent_name = "Teatrul"
        elif b.parent == "way/20":
            b.parent_name = None
    table = _building_table(bs)
    fid = {b.osm: str(b.fid) for b in bs}
    assert table[fid["way/12"]]["parent"] == "way/10" and table[fid["way/12"]]["name"] == "Teatrul"
    assert "parent" not in table[fid["way/40"]]
    groups = _group_table(bs)
    assert set(groups) == {"way/10", "way/20"}
    g = groups["way/10"]
    assert g["name"] == "Teatrul" and g["kind"] == "building" and g["height_m"] == 18.0
    assert g["fids"] == sorted(int(fid[o]) for o in ("way/11", "way/12")) and g["top"] == int(fid["way/11"])
    assert groups["way/20"]["name"] is None and len(groups["way/20"]["fids"]) == 2
    assert all(table[str(f)]["parent"] == "way/10" for f in g["fids"])
    assert json.loads(_buildings_json(table, bs))["groups"] == groups


def test_a_town_without_parts_writes_no_groups_table():
    b = Building(fid=1, osm="way/1", poly=box(0, 0, 5, 5))
    out = json.loads(_buildings_json(_building_table([b]), [b]))
    assert "groups" not in out and "parent" not in out["buildings"]["1"]


def test_a_landmark_keyed_by_a_parent_id_replaces_the_whole_group():
    key = KEYS[0]
    outline = CFG[key]["outline"]
    far = box(900, 900, 910, 910)      # outside the zone of the outline and not in `suppress`: only `parent` finds the pieces
    base, items = town_buildings()
    base = [b for b in base if b.osm != outline]      # the outline is covered by its parts: no record of its own
    bs = base + [Building(fid=5, osm="way/9001", poly=far, tags={"building": "yes"}, parent=outline),
                 Building(fid=6, osm="way/9002", poly=box(920, 900, 930, 910), tags={"building": "yes"}, parent=outline),
                 Building(fid=7, osm="way/9003", poly=box(940, 900, 950, 910), tags={"building": "yes"}, parent="way/777"),
                 Building(fid=8, osm="way/9004", poly=box(960, 900, 970, 910), tags={"building": "yes"})]
    out = lm.apply_landmarks(YAML, bs, items, terrain())
    left = {b.osm for b in out if b.model is None}
    assert {"way/9003", "way/9004"} <= left and not {"way/9001", "way/9002"} & left
    mine = next(b for b in out if b.osm == outline)
    assert mine.fid == 5 and mine.kind == "landmark" and mine.parent is None      # the model takes the lowest fid of the group
    assert outline not in _group_table(out)
