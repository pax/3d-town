"""Brief 21, task 1: crop the 3D-GloBFP Romania shapefile to the four 10 km town windows.

No GDAL in the venv, so the shapefile is read by hand (shx offsets, shp polygon records, fixed-width dbf):
the file has 12.3 M polygons, fields FID and Height (WGS84 degrees). Output: work/evidence-21/out/<town>-globfp.pkl,
a list of {fid, h, geom (EPSG:3035)}.
"""
import math
import pickle
import struct
import sys
from pathlib import Path

import numpy as np
import shapely

sys.path.insert(0, str(Path(__file__).resolve().parent))
from he21_common import SRC, TOWNS, WORK, to3035

D = SRC / "3d-globfp" / "extracted"
CENTRES = {"brasov": (25.5890, 45.6420), "sibiu": (24.151778, 45.796690),
           "oradea": (21.928941, 47.054732), "sighisoara": (24.7919, 46.2193)}


def window(lon, lat, d=5200.0):
    dl = d / (111320 * math.cos(math.radians(lat)))
    da = d / 110540
    return lon - dl, lat - da, lon + dl, lat + da


def ring_polys(pts, parts):
    bounds = list(parts) + [len(pts)]
    ext, holes = [], []
    for a, b in zip(bounds[:-1], bounds[1:]):
        r = pts[a:b]
        if len(r) < 4:
            continue
        area2 = float(np.sum(r[:-1, 0] * r[1:, 1] - r[1:, 0] * r[:-1, 1]))
        (ext if area2 < 0 else holes).append(r)  # shapefile: exterior rings clockwise
    if not ext:
        return None
    g = shapely.union_all([shapely.Polygon(r).buffer(0) for r in ext])
    for r in holes:
        g = g.difference(shapely.Polygon(r).buffer(0))
    return g


def main():
    shx = np.fromfile(D / "Romania.shx", dtype=">i4", offset=100).reshape(-1, 2)
    off = shx[:, 0].astype(np.int64) * 2
    shp = np.memmap(D / "Romania.shp", dtype=np.uint8, mode="r")
    n = len(off)
    print("records", n, flush=True)
    bb = np.empty((n, 4))
    step = 500000
    for s in range(0, n, step):
        o = off[s:s + step]
        idx = (o + 12)[:, None] + np.arange(32)[None, :]
        bb[s:s + step] = np.ascontiguousarray(shp[idx]).view("<f8").reshape(-1, 4)
    dbf = open(D / "Romania.dbf", "rb")
    hl, rl = 97, 43
    for town in (sys.argv[1:] or TOWNS):
        x0, y0, x1, y1 = window(*CENTRES[town])
        sel = np.where((bb[:, 2] >= x0) & (bb[:, 0] <= x1) & (bb[:, 3] >= y0) & (bb[:, 1] <= y1))[0]
        out = []
        for i in sel:
            o = int(off[i]) + 8
            nparts, npts = struct.unpack("<ii", bytes(shp[o + 36:o + 44]))
            parts = np.frombuffer(bytes(shp[o + 44:o + 44 + 4 * nparts]), "<i4")
            pts = np.frombuffer(bytes(shp[o + 44 + 4 * nparts:o + 44 + 4 * nparts + 16 * npts]), "<f8").reshape(-1, 2)
            g = ring_polys(pts, parts)
            if g is None or g.is_empty:
                continue
            dbf.seek(hl + int(i) * rl)
            row = dbf.read(rl)
            out.append({"fid": int(row[1:19]), "h": float(row[19:43]), "geom": to3035(g)})
        print(town, "records", len(out), flush=True)
        with open(WORK / "out" / f"{town}-globfp.pkl", "wb") as f:
            pickle.dump(out, f)


if __name__ == "__main__":
    main()
