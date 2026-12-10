"""A tiny synthetic release for viewer tests. Everything here is invented: no real data."""
from pathlib import Path

import numpy as np
from pyproj import Transformer
from shapely import Polygon, LineString, box
from shapely.affinity import rotate, translate

from .export import write_release
from .scene import Building, build_scene
from .terrain import Terrain

TOWN = {"id": "fixture", "name": "Fixture (synthetic)", "size_m": 120, "buffer_m": 30,
        "home_camera": {"bearing": 30, "tilt": 50, "zoom": 1.0}}
LON, LAT = 25.589, 45.642


def _rect(cx, cy, w, d, angle=0):
    return rotate(box(cx - w / 2, cy - d / 2, cx + w / 2, cy + d / 2), angle, origin=(cx, cy))


def build_fixture(out_dir, seed=1):
    half, cell = TOWN["size_m"] / 2 + TOWN["buffer_m"], 3.0
    n = int(2 * half / cell)
    ax = -half + cell * np.arange(n + 1)
    X, Y = np.meshgrid(ax, ax)
    elev = 600 + 0.12 * Y + 1.5 * np.sin(X / 25.0)          # a slope towards the north
    centre = float(600 + 1.5 * np.sin(0))
    terrain = Terrain(half, cell, elev, centre)

    court = _rect(-20, -30, 30, 24).difference(_rect(-20, -30, 10, 8))
    l_shape = Polygon([(-5, -10), (15, -10), (15, 0), (5, 0), (5, 8), (-5, 8)])
    rows = [
        # fid, poly, kind, name, tags, height, levels, method, source
        (1, _rect(-30, 20, 14, 9, 8), "building", "Gabled house", {}, 11.5, 3, "osm_levels", {"dataset": "OpenStreetMap", "rule": "3 levels x 3 m + 2.5 m roof"}),
        (2, _rect(10, 28, 12, 12), "building", "Hipped house", {"roof:shape": "hipped"}, 13.2, None, "osm_height", {"dataset": "OpenStreetMap", "tag": "height=13.2"}),
        (3, l_shape, "building", None, {}, 14.1, None, "eubucco_estimate",
         {"dataset": "EUBUCCO v0.2", "id": "RO12_synthetic_0001", "iou": 0.91, "interval_m": [11.5, 16.8]}),
        (4, court, "building", "Courtyard block", {}, 15.0, None, "override", {"dataset": "towns/fixture/overrides", "note": "synthetic review"}),
        (5, _rect(32, -30, 8, 8), "landmark", "Synthetic tower", {"roof:shape": "pyramidal"}, 28.0, None, "landmark_model",
         {"dataset": "parametric", "note": "synthetic model"}),
        (6, _rect(45, 5, 8, 6), "building", None, {}, 8.0, None, "default", {"dataset": "default", "rule": "8 m, levels unknown"}),
        (7, _rect(-70, 10, 16, 12), "context", None, {}, 12.0, None, "eubucco_estimate",
         {"dataset": "EUBUCCO v0.2", "id": "RO12_synthetic_0002", "iou": 0.8, "interval_m": [9.0, 15.0]}),
        (8, _rect(70, -20, 20, 10), "context", None, {}, 9.0, None, "default", {"dataset": "default", "rule": "8 m, levels unknown"}),
        (9, _rect(10, 75, 14, 14), "context", None, {}, 16.0, None, "osm_height", {"dataset": "OpenStreetMap", "tag": "height=16"}),
    ]
    buildings = [Building(fid=r[0], osm=f"way/{9000 + r[0]}", poly=r[1], kind=r[2], name=r[3], tags=r[4],
                          height_m=r[5], levels=r[6], height_method=r[7], height_source=r[8]) for r in rows]
    road = LineString([(-90, -5), (90, -5)]).buffer(4, cap_style="flat")
    plaza = _rect(30, 45, 30, 20)
    green = _rect(-45, -10, 24, 18)
    surfaces = [("green", "green", green, 0.05), ("roads", "road", road, 0.10), ("roads", "plaza", plaza, 0.10)]
    trees = [(-45, -10), (-40, -14), (-50, -6), (25, 40), (35, 50)]
    layers, _ = build_scene(buildings, terrain, surfaces, trees, seed)

    e, nn = Transformer.from_crs(4326, 3844, always_xy=True).transform(LON, LAT)
    origin = {"lon": LON, "lat": LAT, "east": round(e, 2), "north": round(nn, 2), "elevation": centre}
    sources = [{"name": "Synthetic fixture", "release": "none", "licence": "CC0 (invented geometry)",
                "credit": "Synthetic data for viewer tests", "url": ""}]
    return write_release(out_dir, TOWN, origin, layers, buildings, sources, built="2026-01-01T00:00:00Z")
