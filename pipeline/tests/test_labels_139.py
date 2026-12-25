"""Place labels from town.yaml (contract v2.60)."""
import pytest

from pipeline.trails import with_labels


class Flat:
    def height(self, x, y):
        return 7.0


OSM = [{"kind": "parking", "name": "P", "osm": "node/1", "xyz": [0, 0, 0]}, {"kind": "viewpoint", "name": "V", "osm": "node/2", "xyz": [0, 0, 0]}]


def test_labels_come_first_and_no_parking():
    out = with_labels(OSM, [{"kind": "sight", "name": "Tugu", "lon": 3, "lat": 4}], lambda a, b: (a, b), (10, 10), Flat())
    assert [p["osm"] for p in out] == ["label/01", "node/2"]
    assert out[0]["xyz"] == [3.0, 7.0, -4.0]


@pytest.mark.parametrize("bad", [{"kind": "shop", "lon": 0, "lat": 0}, {"kind": "sight", "lon": 11, "lat": 0}])
def test_a_wrong_label_stops_the_build(bad):
    with pytest.raises(ValueError):
        with_labels([], [bad | {"name": "X"}], lambda a, b: (a, b), (10, 10), Flat())
