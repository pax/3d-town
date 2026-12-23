"""town.yaml `eubucco_fill_skip` (contract v2.46): machine outlines on water are ships, not buildings."""
import pytest
from shapely.geometry import box

from pipeline.build import _fill_skip


def items():
    fill = lambda eid, poly: {"osm": None, "eub_id": eid, "poly": poly}
    return [{"osm": "way/1", "poly": box(1, 1, 5, 5)},          # an OSM building on the water stays
            fill("wet", box(-3, 0, 7, 4)),                      # 70 % on the water
            fill("quay", box(-7, 0, 3, 4)),                     # 30 %
            fill("dock", box(-50, 0, -40, 4))]


SEA = [None, box(0, 0, 100, 100)]


def test_drops_fill_on_water_and_named_ids_only():
    left = lambda skip: [it.get("eub_id") or it["osm"] for it in _fill_skip(items(), skip, SEA)]
    assert left({"on_water": True}) == ["way/1", "quay", "dock"]
    assert left({"ids": {"dock": "ship"}}) == ["way/1", "wet", "quay"]
    assert left({"on_water": True, "ids": {"dock": "ship", "wet": "ship"}}) == ["way/1", "quay"]


@pytest.mark.parametrize("skip", [{"ids": {"gone": "x"}}, {"on_watr": True}])
def test_a_wrong_key_or_id_is_an_error(skip):
    with pytest.raises(ValueError):
        _fill_skip(items(), skip, SEA)
