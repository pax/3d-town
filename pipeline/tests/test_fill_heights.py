"""Brief 151: `heights.json` reaches a fill outline by its EUBUCCO id (it has no OSM id)."""
import pytest

from pipeline.build import _fill_heights


def items():
    src = {"dataset": "EUBUCCO v0.2", "id": "a-0", "footprint": "EUBUCCO, no OSM building"}
    return [{"osm": None, "eub_id": "a-0", "height_m": 18.0, "height_method": "eubucco_estimate", "height_source": dict(src)},
            {"osm": None, "eub_id": "a-0", "height_m": 18.0, "height_method": "eubucco_estimate", "height_source": dict(src)},
            {"osm": "way/1", "height_m": 9.0, "height_method": "default", "height_source": {}},
            {"osm": None, "eub_id": "b-0", "height_m": 12.0, "height_method": "eubucco_estimate", "height_source": dict(src)}]


def test_fill_height():
    its = items()
    _fill_heights(its, {"a-0": {"height_m": 5, "note": "small houses"}, "way/1": {"height_m": 30}})
    assert [i["height_m"] for i in its] == [5.0, 5.0, 9.0, 12.0]      # every piece of one id; an OSM key is the height chain's
    assert its[0]["height_method"] == "override"
    assert its[0]["height_source"] == {"dataset": "towns overrides", "id": "a-0", "note": "small houses", "footprint": "EUBUCCO, no OSM building"}


@pytest.mark.parametrize("ov", [{"c-0": {"height_m": 5}}, {"a-0": {"note": "x"}}, {"a-0": {"height_m": 5, "roof_shape": "flat"}}])
def test_fill_height_bad_entry(ov):
    with pytest.raises(ValueError):
        _fill_heights(items(), ov)
