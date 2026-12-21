import json
from types import SimpleNamespace

import shapely
from pyproj import Transformer

from pipeline import aerial_export as ax
from pipeline.aerial import RoofColour

FWD = Transformer.from_crs(3844, 4326, always_xy=True)
E0, N0 = 546000.0, 460500.0


def _green():
    big = shapely.box(0, 0, 10, 10)          # 100 m2
    small = shapely.box(30, 0, 34, 4)        # 16 m2: dropped
    return shapely.MultiPolygon([big, small])


def _buildings():
    def b(fid, osm, method):
        return SimpleNamespace(fid=fid, osm=osm, poly=shapely.box(fid * 20, 0, fid * 20 + 10, 10), aerial=RoofColour(method, "red", 0.5, 80, 0.9))
    return [b(1, "way/11", "trusted"), b(2, "way/12", "fallback_neighbour"), b(3, None, "trusted"), b(4, "relation/13", "trusted")]


def _decimals_ok(obj):
    def walk(c):
        return [c] if isinstance(c, float) else [v for x in c for v in walk(x)]
    return all(len(repr(v).split(".")[-1]) <= 6 for v in walk(obj["geometry"]["coordinates"]))


def _check(feats):
    for f in feats:
        g = shapely.from_geojson(json.dumps(f["geometry"]))
        assert g.is_valid and f["id"]
        p = f["properties"]
        for k in ("title", "kind", "coord_quality", "fields", "src"):
            assert k in p
        assert all(isinstance(v, str) for v in p["fields"].values())
        assert _decimals_ok(f)


def test_green_drops_small_and_is_stable():
    a = ax.green_features(_green(), FWD, E0, N0, "2017-2020")
    b = ax.green_features(_green(), FWD, E0, N0, "2017-2020")
    assert len(a) == 1 and [f["id"] for f in a] == [f["id"] for f in b]
    assert a[0]["properties"]["fields"]["Suprafață"] == "100 m²" and a[0]["properties"]["kind_label"] == "Verde nemapat"
    _check(a)


def test_roof_skips_untrusted_and_without_osm():
    f = ax.roof_features(_buildings(), FWD, E0, N0, "2017-2020")
    assert [x["id"] for x in f] == ["osm:way/11", "osm:relation/13"]
    assert f[0]["properties"]["osm"] == "way/11" and f[0]["properties"]["fields"]["Culoarea acoperișului"] == "roșu"
    assert f[0]["properties"]["fields"]["Cod culoare"].startswith("#")
    _check(f)


def test_trees_stable_ids_and_fields():
    trees = [(5.0, 5.0, 3.0), (12.34567, 8.0, 2.4)]
    a, b = ax.tree_features(trees, FWD, E0, N0, "2017-2020"), ax.tree_features(trees[::-1], FWD, E0, N0, "2017-2020")
    assert [f["id"] for f in a] == [f["id"] for f in b] and len({f["id"] for f in a}) == 2
    assert a[0]["properties"]["fields"]["Diametrul coroanei"] in ("5 m", "6 m")
    _check(a)


def test_write_layer_meta(tmp_path):
    feats = ax.tree_features([(5.0, 5.0, 3.0)], FWD, E0, N0, "2017-2020")
    gj, meta = ax.write_layer(tmp_path, "aerial-trees", "t", "20261221", feats, {"title": "x"})
    assert gj.name == "aerial-trees.t.20261221.geojson" and meta["count"] == 1 and len(meta["sha256"]) == 64
    assert json.loads(gj.read_text())["type"] == "FeatureCollection"
    assert json.loads((tmp_path / "aerial-trees.t.20261221.meta.json").read_text())["bbox"] is not None
