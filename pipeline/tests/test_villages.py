"""Brief 144: the ready meshes of the fortified churches of Biertan, Prejmer and Saschiz (docs/specs/mesh-landmarks.md)."""
from pathlib import Path

import numpy as np
import pytest
from shapely.geometry import Point

from pipeline.meshes import OVERVIEW_SKIP, load_meshes

TOWNS = Path(__file__).resolve().parents[2] / "towns"
# town: (mesh key, highest point of the record in metres, a point of the model that the site must hold, triangle limit)
CASES = {"biertan": ("biserica-biertan", 37, (0, 0), 30000),
         "prejmer": ("cetatea-prejmer", 43, (0, 0), 10000),
         "saschiz": ("biserica-saschiz", 50, (17, 25), 6000)}


@pytest.mark.parametrize("town", CASES)
def test_mesh(town):
    key, height, inside, limit = CASES[town]
    [m] = load_meshes(TOWNS / town / "overrides" / "meshes.yaml", 0.0, 0.0)
    assert m["key"] == key and m["P"]["height_m"] == height
    d = m["data"]
    assert np.isfinite(d["tri"]).all() and 0 < len(d["tri"]) <= limit
    assert m["site"].is_valid and m["site"].contains(Point(m["P"]["east"] + inside[0], m["P"]["north"] + inside[1]))
    tri = d.get("overview_tri")
    if tri is None:      # the default rule drops the small triangles
        t = d["tri"]
        area = np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1) / 2
        tri = t[(area >= OVERVIEW_SKIP[0]) | (np.linalg.norm(t - np.roll(t, 1, 1), axis=2).max(1) >= OVERVIEW_SKIP[1])]
    assert len(tri) < 45000
