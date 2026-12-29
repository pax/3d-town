"""The haze map of a pinned orthophoto (contract v2.71, `aerial.grade.haze_map`): the main roads are the grey reference.
`uv run python ../scripts/haze_map.py ../towns/<id>/town.yaml <crop.osm>` (in pipeline/) writes towns/<id>/overrides/haze.json from `aerial.grade.haze` and `gain`.
Each cell holds the colour cast of the road edges round it (weighted median of the chroma, Gaussian of SIGMA_M), in levels of the image as fetched."""
import json
import sys
from pathlib import Path

import numpy as np
import shapely
import yaml

from pipeline import aerial, fetch
from pipeline.features import read_osm, split_features, to_local_transformer

SIGMA_M, CELL_M = 1000.0, 500.0


def main(town, crop):
    cfg = yaml.safe_load(Path(town).read_text())
    if cfg.get("sources_lock"):
        fetch.LOCK = fetch.LOCK.with_name(cfg["sources_lock"])      # the pins of this town stay in its own lock, as in a build
    crs, c = cfg["crs"], cfg["centre"]
    _, e0, n0 = to_local_transformer(c["lon"], c["lat"], crs)
    half = [s / 2 for s in cfg["size_m"]]
    roads = split_features(read_osm(Path(crop), c["lon"], c["lat"], crs), half, forest=True, wall_polygons=False, pistes=True)["main_road"]
    ortho = aerial.Ortho(aerial.source_id(cfg))          # no grade is set: the pixels as fetched
    haze, gain = (np.array(cfg["aerial"]["grade"][k], float) for k in ("haze", "gain"))
    P = np.vstack([shapely.get_coordinates(shapely.line_interpolate_point(m.exterior, np.arange(0, m.length, 10))) for m in roads if m.area > 200]) + [e0, n0]
    col, row = (v.astype(int) for v in ortho.to_px(P[:, 0], P[:, 1]))
    H, W = ortho.rgb.shape[:2]
    k = (col >= 0) & (row >= 0) & (col < W) & (row < H)
    P, v = P[k], (ortho.rgb[row[k], col[k]] - haze) * gain
    k = (v.mean(1) > 70) & (v.mean(1) < 150)             # asphalt: no shade, no car, no paint
    P, chroma = P[k], (v - v.mean(1, keepdims=True))[k]
    nx, ny = round((ortho.xmax - ortho.xmin) / CELL_M), round((ortho.ymax - ortho.ymin) / CELL_M)
    grid = np.zeros((ny, nx, 3))
    for r in range(ny):                                  # row 0 is the north, as in the image
        for q in range(nx):
            x, y = ortho.xmin + (q + 0.5) * (ortho.xmax - ortho.xmin) / nx, ortho.ymax - (r + 0.5) * (ortho.ymax - ortho.ymin) / ny
            w = np.exp(-((P[:, 0] - x) ** 2 + (P[:, 1] - y) ** 2) / (2 * SIGMA_M ** 2))
            for n in range(3):
                o = np.argsort(chroma[:, n])
                cum = np.cumsum(w[o])
                grid[r, q, n] = chroma[o, n][np.searchsorted(cum, cum[-1] / 2)] / gain[n]
    out = Path(town).parent / "overrides" / "haze.json"
    out.write_text(json.dumps({"note": "scripts/haze_map.py: add to aerial.grade.haze; rows from the north over the pinned window", "road_points": len(P),
                               "grid": grid.round(2).tolist()}) + "\n")
    print(out, grid.shape, "min", grid.min((0, 1)).round(2), "max", grid.max((0, 1)).round(2), len(P), "road points")


main(*sys.argv[1:])
