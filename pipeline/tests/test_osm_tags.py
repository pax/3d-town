"""`osm_tags` of town.yaml (brief 159)."""
import pytest

from pipeline.features import correct_tags


def test_replaces_and_removes_tags_of_an_area():
    tags = {"leisure": "park", "name": "Alun Alun Kidul"}
    raw = {"polys": [("way/1", tags, None, "way"), ("way/2", {"leisure": "park"}, None, "way")]}
    correct_tags(raw, {"way/1": {"leisure": None, "place": "square"}})
    assert raw["polys"][0][1] == {"name": "Alun Alun Kidul", "place": "square"}
    assert raw["polys"][1][1] == {"leisure": "park"}
    correct_tags(raw, None)


def test_an_unknown_id_stops_the_build():
    with pytest.raises(ValueError, match="way/9"):
        correct_tags({"polys": []}, {"way/9": {"place": "square"}})
