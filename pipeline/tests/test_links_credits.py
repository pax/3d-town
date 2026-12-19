"""Brief 70 (contract v2.22): `src` link key, `stats.selections`, credit text from counts."""
import json
from pathlib import Path

from shapely.geometry import box

from pipeline.build import eubucco_changes
from pipeline.export import _building_table, _buildings_json, selection_count
from pipeline.scene import Building


def eub(fid, eid, x=0.0):
    return Building(fid=fid, osm=None, poly=box(x, 0, x + 10, 10), height_m=9.0, height_method="eubucco_estimate",
                    source={"dataset": "EUBUCCO v0.2", "id": eid})


def osm(fid, ref, x=100.0, **kw):
    return Building(fid=fid, osm=ref, poly=box(x, 0, x + 10, 10), height_m=9.0, **kw)


def test_src_only_on_eubucco_only_records():
    table = _building_table([osm(1, "way/5"), eub(2, "abc-0")])
    assert "src" not in table["1"] and table["2"]["src"] == "eub/abc-0"


def test_src_survives_an_inserted_outline():
    before = _building_table([osm(1, "way/5"), eub(2, "abc-0"), eub(3, "abd-1", 20)])
    after = _building_table([osm(1, "way/5"), osm(2, "way/6", 50), eub(3, "abc-0"), eub(4, "abd-1", 20)])
    by_src = lambda t: {r["src"]: k for k, r in t.items() if "src" in r}
    a, b = by_src(before), by_src(after)
    assert set(a) == set(b) == {"eub/abc-0", "eub/abd-1"}
    assert a["eub/abc-0"] == "2" and b["eub/abc-0"] == "3"      # the fid moved, the key stayed


def test_selections_counts_groups_and_loose_buildings():
    bs = [osm(1, "way/1"), osm(2, "way/2", parent="way/9"), osm(3, "way/3", parent="way/9"),     # one group
          osm(4, "way/4", kind="context"), osm(5, "way/5", kind="landmark"),                      # a landmark counts
          osm(6, "way/6", parent="way/8", kind="context"), eub(7, "x-0")]                         # a context group; one loose
    assert selection_count(bs) == 4
    assert json.loads(_buildings_json(_building_table(bs), bs))["schema"] == 1


def test_selections_reproduce_the_sibiu_audit():
    """Sibiu: 1,077 rows, 310 selections in the detailed square (audit 2026-12-18, finding 5). Needs the local release."""
    path = Path("/Users/pax/xdev/l/3d-town/viewer/public/towns/sibiu/buildings.json")
    if not path.exists():
        return
    d = json.loads(path.read_text())
    groups, recs = d.get("groups", {}), d["buildings"]
    n = sum(g["kind"] != "context" for g in groups.values()) + sum("parent" not in r and r["kind"] != "context" for r in recs.values())
    assert len(recs) == 1077 and n == 310


def test_credit_text_fill_off():
    bs = [osm(1, "way/1", height_method="eubucco_estimate"), osm(2, "way/2", height_method="eubucco_estimate"),
          osm(3, "way/3", height_method="eubucco_area"), osm(4, "way/4")]
    t = eubucco_changes(bs)
    assert t.startswith("Înălțimi potrivite cu contururi OSM (IoU >= 0,65, unic): 2")
    assert "înălțimi preluate după suprafața de suprapunere: 1" in t
    assert "amprente adăugate" not in t and t.endswith("amprentele nu sunt folosite")


def test_credit_text_fill_on_and_zero_parts_left_out():
    bs = [eub(1, "a-0"), eub(2, "b-0", 20)]
    t = eubucco_changes(bs)
    assert "mprente adăugate fără clădire OSM: 2" in t
    assert "nu sunt folosite" not in t and "preluate" not in t and "potrivite" not in t
